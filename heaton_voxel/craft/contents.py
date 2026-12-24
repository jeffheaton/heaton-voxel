"""What a block or an entity holds, as values with no world in them: a stack
of items (:class:`Stack`), what a firework rocket carries
(:class:`Fireworks`, its stars :class:`Star`), a book a lectern holds
(:class:`Book`), what one block entity holds (:class:`Contents`), and an
item frame, a minecart, a painting, a villager or an animal in a cell
(:class:`Occupant`, with :class:`Placed` for one read back).

Each value is immutable, hashable and picklable, and built by constructors
named by what it holds::

    Stack("iron_ingot", 64)
    Stack("stick").named("Filter")
    Stack("firework_rocket", 16, fireworks=Fireworks(
        flight=2, stars=(Star("large_ball", ("red", "white")),)))
    Contents.hopper([Stack("iron_ingot", 64)], cooldown=0)
    Contents.furnace(input=Stack("raw_iron", 8), fuel=Stack("coal", 2))
    Contents.comparator(5)
    Contents.lectern(Book(15, title="Key"), page=7)
    Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
    Occupant.minecart("hopper", [Stack("iron_ingot", 64)])
    Occupant.painting("kebab", on="south")
    Occupant.villager("snow")
    Occupant.chicken(age=-24000)
    Occupant.sheep("red", sheared=True)

**Written as the game stores it.** ``nbt(data_version)`` is the game's own
empty block entity or entity of the value's kind at that DataVersion, read
from the game by ``tools/probe_contents.py`` into
:mod:`~heaton_voxel.craft.contents_facts`, with the value's intent laid over
it, less the position a paste supplies. The game adds more than a position
when it saves a block entity -- ``components:{}``, ``Items:[]``,
``speed_multiplier`` -- and 26.2 and 26.3 type a furnace's times
differently, so a pasted block entity holds every key the game would store
there, each of its type, and a save by the game changes none of them.
``canonical()`` is the intent alone, as SNBT: the version-free text a
circuit's layout digests.

**The game keeps what it reads and nothing else, without a word.** Given a
block entity, it drops a key it does not read, a stack of an item it lacks
and a slot past its container, and keeps a stack past its size (the
witnesses in ``fixtures/contents.json``). So these values refuse first: a
kind or a component no case read from the game, an item the game lacks, a
slot past the container, a stack past its size, and a DataVersion nothing
was read at. An item, entity, block entity or component id the item
registry holds is taken with no call; any other goes to the item checks
(:mod:`~heaton_voxel.craft.iteminfo`, imported inside the one function that
asks them), whose refusal passes through unchanged, so every refusal of an
id is in their words. A stack here holds no more than its size, though the
game keeps 64 ender pearls in one slot: no player makes that stack, and a
sorter counted for stacks of 16 would misread it.

**A lectern holds a book** (:meth:`Contents.lectern`, :class:`Book`): a
written book whose pages are its own numbers, written ``resolved`` as the
game leaves one, open at a page the game would not move as it loads it
(``LecternBlockEntity.loadAdditional`` clamps ``Page`` to the book; javap,
26.3), or a writable one. What it reads is
``LecternBlockEntity.getRedstoneSignal``'s float32 arithmetic.

**A rocket carries its fireworks** (:class:`Fireworks`, :class:`Star`): a
flight of 1 to 3 and its stars, each a shape, the dyes' colors it bursts
in and fades to, and whether it trails and twinkles -- every flight, shape
and color the probe's cases read at every game, and nothing else. A stack
writes the ``minecraft:fireworks`` component as the game's codec writes
it, only where it differs from the rocket item's own default, flight 1
and no star.

**What a comparator reads** is the static model's arithmetic, the game's
own float32 ``getRedstoneSignalFromContainer``
(:func:`~heaton_voxel.craft.redstone.container_strength` and
:func:`~heaton_voxel.craft.redstone.least_count`):
:func:`container_signal` is that over ``(slot, Stack)`` pairs,
:meth:`Stack.for_signal` the fewest stacks that read a level, and each
value's ``signal()`` its reading.

**Read back as the game rewrites it.** :meth:`Contents.read` and
:meth:`Occupant.read` take a block entity or an entity as stored. A frame's
yaw and pitch come from its ``Facing`` alone, since the game sets them from
it on load (``ItemFrame.readAdditionalSaveData``, javap, 26.3); a
painting's ``Pos``, ``Rotation`` and ``Motion`` are play state, its place
and its yaw set from its ``block_pos`` and ``facing`` as it loads
(``Painting.readAdditionalSaveData``, ``HangingEntity.setDirection``); a cart's
motion, whether it is on the ground, how far it has fallen, where in its
cell it stands, which way it faces and whether the game has turned it
round are play state, held to their types and not compared, and so is what
a furnace, a smoker or a blast furnace keeps of what it has burned, which
its ticker never sets back (``AbstractFurnaceBlockEntity.serverTick``,
javap, 26.3 and 26.2), the wear of the shears in a dispenser, which
each sheep it shears adds to (``ShearDispenseBehavior``, javap, 26.4.1),
and the bees a hive holds and the flower they last fed at
(``BeehiveBlockEntity``, javap, 26.4.1). Any other difference from what
the value would write reads raw: kept as stored with its DataVersion, never
refused, never dropped and never converted.

**A villager is written unemployed** (:meth:`Occupant.villager`): of a type
the game has, level 1 with no profession, and able to pick up what lies
round it, as a villager the game makes is. What the game moves once it has
one -- its profession and level, what it offers and has learned, its
memories, inventory, health, and where in its cell it stands and looks --
is play when it is read back. A profession is named by its word
(:data:`PROFESSIONS`, the workstation each takes in :data:`JOB_SITES`), its
id joined by :func:`profession_id`, so no hand-written file spells one.

**A cart on a rail** stands a sixteenth over its cell's floor, off the
ground (``Occupant.nbt(..., on_rail=True)``), where the game leaves one: a
cart written on its floor over a rail is moved there at its first tick.

**An animal is written as a fixed point** (:meth:`Occupant.chicken`,
:meth:`Occupant.cow`, :meth:`Occupant.sheep`, the kinds of
:data:`LIVESTOCK`): its ``Age`` always, and what the game would otherwise
draw as it makes one -- a chicken's ``EggLayTime`` and a chicken's and a
cow's ``variant`` -- so the one written is the one loaded, and its
``CanPickUpLoot`` as the game makes each, false. ``Chicken.<init>`` draws
``EggLayTime`` as ``nextInt(6000) + 6000`` and ``readAdditionalSaveData``
takes a stored one only where it is present (javap, 26.4.1), so a chicken
stored with none saves another value each time it is loaded: which is why
every chicken here is written with one, and why no witness shows the draw
(a witness shows an exact value). A chicken or a cow stored with no
``variant`` loads as the temperate (``VariantUtils.getDefaultOrAny``), the
witness ``w.chicken_variant``. The ``sound_variant`` the game saves of a
chicken and a cow, ``classic`` where it loads one with none, is the
game's own empty entity's, never written. What it does once it stands in
a world -- where in its cell it stands and looks, how it moves, its age
and when it lays, its health, fire and love, whether a sheep is shorn --
is play when it is read back; its kind, its variant and its color are
compared. Nothing here lays one in a machine: a scenario spawns one from
:meth:`Occupant.summon`, its id and intent with no place.

Nothing here writes a world or imports ``craft.build``, so the parts, the
writer and the scenarios all build on it.
"""

from __future__ import annotations

import math
import sys
from collections.abc import Mapping
from types import MappingProxyType
from typing import NamedTuple

from ..nbt import (
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_FLOAT,
    TAG_INT,
    NBTError,
    TagByte,
    TagByteArray,
    TagCompound,
    TagDouble,
    TagFloat,
    TagInt,
    TagIntArray,
    TagList,
    TagLongArray,
    TagShort,
    TagString,
    decode,
    encode,
)
from ..snbt import to_snbt
from .block_facts import FACES, block_entity_of
from .contents_facts import __name__ as _FACTS_NAME
from .errors import IllegalItem, Refused
from .item_registry import (
    DATA_VERSION,
    TRANSIENT_COMPONENTS,
    UNSAVED_ENTITIES,
    ids,
    lacks,
    max_stack_size,
)
from .redstone import OPPOSITE, STEP, _f32, container_strength, least_count

__all__ = ["ANIMAL_VARIANTS", "BOOK_PAGES", "Book", "CONTAINERS",
           "COMPONENTS", "Contents", "ENTITY_KINDS", "FACINGS",
           "FIREWORK_COLORS", "FIREWORK_FLIGHTS",
           "FIREWORK_SHAPES", "Fireworks", "JOB_SITES",
           "KINDS", "LIVESTOCK", "MINECART_KINDS", "Occupant",
           "PAINTING_VARIANTS", "PROFESSIONS", "Placed", "ROCKET_STARS",
           "SHEEP_COLORS", "Stack", "Star",
           "container_signal", "entity_version_fault", "kind_of", "noun",
           "profession_id", "version_fault"]

#: The generated contents table, which every value reads unless it is
#: handed one ``tools/probe_contents.py`` composed in memory (``facts=``).
_FACTS = sys.modules[_FACTS_NAME]

# --------------------------------------------------------------------------
# The kinds
# --------------------------------------------------------------------------

#: Every block entity type a block of the parts vocabulary holds, each with
#: an empty case read from the game: the comparator, hopper, dropper,
#: dispenser, chest, trapped chest, barrel, the three furnaces, the crafter,
#: lectern, chiseled bookshelf, bell, daylight detector, the heads a note
#: block reads (``minecraft:skull``), the beehive and the brewing stand. A
#: block holding any other type is refused, naming the probe to rerun once
#: a rule needs it.
KINDS = ("minecraft:barrel", "minecraft:beehive", "minecraft:bell",
         "minecraft:blast_furnace", "minecraft:brewing_stand", "minecraft:chest",
         "minecraft:chiseled_bookshelf", "minecraft:comparator", "minecraft:crafter",
         "minecraft:daylight_detector", "minecraft:dispenser", "minecraft:dropper",
         "minecraft:furnace", "minecraft:hopper", "minecraft:lectern",
         "minecraft:skull", "minecraft:smoker", "minecraft:trapped_chest")

#: The kinds whose items a value lays; every other kind is written empty.
CONTAINERS = ("minecraft:barrel", "minecraft:blast_furnace", "minecraft:brewing_stand",
              "minecraft:chest", "minecraft:dispenser", "minecraft:dropper",
              "minecraft:furnace", "minecraft:hopper", "minecraft:smoker",
              "minecraft:trapped_chest")

#: The entity types an :class:`Occupant` is: the two item frames, the
#: plain, chest and hopper minecarts, the painting, the villager, and the
#: chicken, the cow and the sheep (:data:`LIVESTOCK`), in the order of
#: their ids.
ENTITY_KINDS = ("minecraft:chest_minecart", "minecraft:chicken", "minecraft:cow",
                "minecraft:glow_item_frame", "minecraft:hopper_minecart",
                "minecraft:item_frame", "minecraft:minecart", "minecraft:painting",
                "minecraft:sheep", "minecraft:villager")

#: The animals an :class:`Occupant` is, by id: the chicken, the cow and the
#: sheep, which a rule's scenario spawns and the owner brings
#: (:meth:`Occupant.chicken`, :meth:`Occupant.cow`, :meth:`Occupant.sheep`).
#: No part lays one.
LIVESTOCK = ("minecraft:chicken", "minecraft:cow", "minecraft:sheep")

#: The item components a value here writes: a stack's name, a rocket's
#: flight and stars (:class:`Fireworks`), and a book's content, written or
#: writable (:class:`Book`).
COMPONENTS = ("minecraft:custom_name", "minecraft:fireworks",
              "minecraft:writable_book_content", "minecraft:written_book_content")

#: The components a :class:`Stack` carries: its name, and a rocket's
#: :class:`Fireworks`. A book's content is a :class:`Book`'s to write.
_STACK_COMPONENTS = ("minecraft:custom_name", "minecraft:fireworks")

#: The one component the contents table has read since its first run: a
#: stack carrying any other is refused at ``nbt`` until
#: ``contents_facts.COMPONENTS`` names it.
_FIRST_READ = ("minecraft:custom_name",)

#: The flights a rocket is written at: the three the game's crafting makes
#: and the probe's cases read (``fixtures/contents_cases.py``). The codec
#: holds an unsigned byte, 0 to 255, and wraps a number past it to a byte
#: as it loads one.
FIREWORK_FLIGHTS = (1, 2, 3)

#: The shapes a star bursts in, as the codec names them, in the order of
#: ``FireworkExplosion.Shape`` (javap, 26.2, 26.3 and 26.4).
FIREWORK_SHAPES = ("small_ball", "large_ball", "star", "creeper", "burst")

#: The color each dye gives a star, as an RGB int, by the dye's name in
#: ``DyeColor`` order: ``DyeColor.getFireworkColor`` in 26.2 and 26.3, and
#: in 26.4, where the dye no longer holds it, ``FireworkExplosion``'s
#: ``DEFAULT_COLOR_TINTS``, the same sixteen in the same order (javap, all
#: three). A star's colors and fade are among these alone: the codec takes
#: any int, and no other was read.
FIREWORK_COLORS = MappingProxyType({
    "white": 15790320, "orange": 15435844, "magenta": 12801229,
    "light_blue": 6719955, "yellow": 14602026, "lime": 4312372,
    "pink": 14188952, "gray": 4408131, "light_gray": 11250603,
    "cyan": 2651799, "purple": 8073150, "blue": 2437522, "brown": 5320730,
    "green": 3887386, "red": 11743532, "black": 1973019})

#: The most stars a rocket carries: the codec's own cap
#: (``Fireworks.CODEC``'s ``sizeLimitedListOf(256)``, javap, all three).
ROCKET_STARS = 256

_FIREWORKS = "minecraft:fireworks"
_ROCKET = "minecraft:firework_rocket"
_DYE_OF = MappingProxyType({rgb: name for name, rgb in FIREWORK_COLORS.items()})

#: The most pages a book holds: a writable book's own cap
#: (``WritableBookContent.MAX_PAGES``, 100, javap, 26.3), which signing
#: carries into the written book it makes.
BOOK_PAGES = 100

#: The most UTF-16 units a written book's title holds
#: (``WrittenBookContent``'s title codec, ``Codec.string(0, 32)``, javap,
#: 26.3).
_TITLE_MOST = 32

#: The six sides of a cell, in the game's ``Direction`` order, whose index
#: is the ``Facing`` byte a frame stores (``Direction.LEGACY_ID_CODEC``,
#: javap, 26.3): :data:`~heaton_voxel.craft.block_facts.FACES` itself.
FACINGS: tuple[str, ...] = FACES

#: The minecarts an occupant is, by the word ``Occupant.minecart`` takes.
MINECART_KINDS = ("plain", "chest", "hopper")

_NAMESPACE = "minecraft"

#: Each profession a villager takes from a job site, by its word, with the
#: workstation whose job site it is: thirteen rows, read off the 26.4 jar
#: (``VillagerProfession``'s keys and ``heldJobSite``, ``PoiTypes``' blocks;
#: javap), in the game's order. The nitwit, which takes none, is not here.
#: A leatherworker's job site is any of the four cauldrons, empty or
#: holding water, lava or powder snow; the empty one is named.
JOB_SITES = MappingProxyType({
    "armorer": "minecraft:blast_furnace",
    "butcher": "minecraft:smoker",
    "cartographer": "minecraft:cartography_table",
    "cleric": "minecraft:brewing_stand",
    "farmer": "minecraft:composter",
    "fisherman": "minecraft:barrel",
    "fletcher": "minecraft:fletching_table",
    "leatherworker": "minecraft:cauldron",
    "librarian": "minecraft:lectern",
    "mason": "minecraft:stonecutter",
    "shepherd": "minecraft:loom",
    "toolsmith": "minecraft:smithing_table",
    "weaponsmith": "minecraft:grindstone",
})

#: The professions a villager here holds, by their words: ``none``, the
#: profession a villager is written with and holds until it takes a job
#: site, then the thirteen of :data:`JOB_SITES`.
PROFESSIONS = ("none", *JOB_SITES)


def profession_id(word) -> str:
    """The id of the profession ``word`` names, one of :data:`PROFESSIONS`:
    the game's namespace joined to the word, which is how every hand-written
    file here makes one, so none spells a profession's id whole. Refused
    (``NBTError``): a word that is no profession here, a whole id among
    them, which is asked for by its word (``TypeError`` for no text)."""
    if not isinstance(word, str):
        raise TypeError(f"a profession is named by its word, not {word!r}")
    if word not in PROFESSIONS:
        raise NBTError(f"a profession is named by its word, one of "
                       f"{', '.join(PROFESSIONS)}, not {word!r}")
    return f"{_NAMESPACE}:{word}"


#: The types a villager is, by id: every type the game gives a villager,
#: ``biomes.VILLAGER_KINDS``, which this cannot import (contents stands on
#: the generated tables alone) and the tests hold it to. The game reads a
#: type it lacks as plains without a word (a case of
#: ``fixtures/contents_cases.py`` shows it), so no other is written.
_VILLAGER_KINDS = tuple(f"{_NAMESPACE}:{word}" for word in (
    "desert", "jungle", "plains", "savanna", "snow", "swamp", "taiga"))

_VILLAGER = "minecraft:villager"

_CHICKEN, _COW, _SHEEP = LIVESTOCK

#: The variants a chicken and a cow are, by id: each kind's own three, the
#: same three names (``data/minecraft/chicken_variant/`` and
#: ``cow_variant/`` of the 26.4.1 jar, read 2026-12-23), in the order of
#: their names. One made, and one loaded with none stored, is the temperate
#: (``defineSynchedData``'s ``VariantUtils.getDefaultOrAny`` of
#: ``TEMPERATE``, ``Chicken`` and ``Cow``, javap 26.4.1); a natural spawn
#: draws one by its biome (``finalizeSpawn``), which is why a value writes
#: its variant always.
ANIMAL_VARIANTS = tuple(f"{_NAMESPACE}:{word}" for word in ("cold", "temperate",
                                                           "warm"))

#: The colors a sheep's wool is, by the dye's name, in ``DyeColor`` order,
#: whose index is the ``Color`` byte the game saves
#: (``Sheep.addAdditionalSaveData``, through ``DyeColor.LEGACY_ID_CODEC``,
#: javap 26.4.1): the sixteen of :data:`FIREWORK_COLORS`, in its order. One
#: made, and one loaded with none stored, is white (``Sheep.DEFAULT_COLOR``).
SHEEP_COLORS = tuple(FIREWORK_COLORS)

#: How long a chicken waits to lay, as the game draws it, the least and the
#: most: ``nextInt(6000) + 6000``, in ``Chicken.<init>`` and again after
#: each egg (``Chicken.aiStep``, javap 26.4.1). A value is written at any
#: wait of 1 or more, a tick being 1, which lays at the chicken's next tick.
_LAY_DRAW = (6000, 11999)

#: An animal's ``Age`` grown, which every constructor takes by default.
_GROWN = 0

#: The variant a chicken and a cow are made and loaded with by default.
_TEMPERATE = f"{_NAMESPACE}:temperate"

#: How far over its cell's floor a cart on a rail stands, where the game
#: leaves one at its first tick (``OldMinecartBehavior``; a cart written on
#: its floor over a rail with ``OnGround:1b`` is rewritten so at tick 1,
#: and one written so is unchanged, in the group's development runs).
_ON_RAIL = 0.0625
_HOPPER = "minecraft:hopper"
_COMPARATOR = "minecraft:comparator"
_BREWING_STAND = "minecraft:brewing_stand"
_FURNACES = ("minecraft:furnace", "minecraft:smoker", "minecraft:blast_furnace")
_CUSTOM_NAME = "minecraft:custom_name"
_FRAME = "minecraft:item_frame"
_GLOW_FRAME = "minecraft:glow_item_frame"
_FRAMES = (_FRAME, _GLOW_FRAME)
_PAINTING = "minecraft:painting"

#: The entities that hang on a side of their cell, by a ``block_pos``
#: (``BlockAttachedEntity``): the two item frames and the painting.
_HANGING = (*_FRAMES, _PAINTING)

#: The painting variants a value hangs, each one block square
#: (``width`` and ``height`` 1 in the 26.3 jar's
#: ``data/minecraft/painting_variant/``, read 2026-12-03), in the order of
#: their names. A structure places an even-sized painting a block off: its
#: placement resets the painting's block from its ``Pos``
#: (``StructureTemplate.placeEntities``, ``Painting.snapTo``, javap 26.3),
#: and the center of an even side lies on a cell's edge. The bench places
#: by structure, so no other variant has been, or can be, run.
PAINTING_VARIANTS = tuple(f"minecraft:{path}" for path in (
    "alban", "aztec", "aztec2", "bomb", "kebab", "meditative", "plant",
    "wasteland"))

#: The sides of its cell a painting hangs on: the four of the compass,
#: since the game turns a painting only about the vertical
#: (``HangingEntity.setDirection`` refuses a vertical one, javap 26.3).
_PAINTING_SIDES = ("north", "south", "west", "east")

#: A painting's stored ``facing`` byte by the way it faces
#: (``Direction.LEGACY_ID_CODEC_2D``, a byte of ``get2DDataValue``: south
#: 0, west 1, north 2, east 3; javap 26.3).
_FACING_2D = ("south", "west", "north", "east")
_LECTERN = "minecraft:lectern"
_WRITTEN_BOOK = "minecraft:written_book"
_WRITABLE_BOOK = "minecraft:writable_book"
_WRITTEN_CONTENT = "minecraft:written_book_content"
_WRITABLE_CONTENT = "minecraft:writable_book_content"

#: What a lectern's block entity writes beyond its empty one where it holds
#: a book, each with its tag type: the book, and the page it is open at,
#: which the game writes beside every book, page 0 too
#: (``LecternBlockEntity.saveAdditional``, javap, 26.3). Kept apart from
#: :data:`_INTENT`, whose keys a kind's empty block entity holds at their
#: defaults: an empty lectern holds neither.
_LECTERN_INTENT = MappingProxyType({"Book": TagCompound, "Page": TagInt})

#: Each minecart's entity type by its word, and back.
_CART = MappingProxyType({"plain": "minecraft:minecart",
                          "chest": "minecraft:chest_minecart",
                          "hopper": "minecraft:hopper_minecart"})
_CART_WORD = MappingProxyType({kind: word for word, kind in _CART.items()})

#: The containers named by a constructor of their own, by that name.
_NAMED = MappingProxyType({"minecraft:barrel": "barrel", "minecraft:chest": "chest",
                           "minecraft:dispenser": "dispenser",
                           "minecraft:dropper": "dropper",
                           "minecraft:trapped_chest": "trapped_chest"})

#: One block holding each kind: the kind's own block, but the skeleton
#: skull for the heads' ``minecraft:skull``.
_KIND_BLOCK = MappingProxyType({
    kind: "minecraft:skeleton_skull" if kind == "minecraft:skull" else kind
    for kind in KINDS})


def _slots_held(block: str) -> int | None:
    """The slots of the block entity ``block`` holds, by the generated
    facts; None for one that is no container."""
    found = block_entity_of(block)
    if found is None or found[1] is None or found[1] < 0:
        return None
    return found[1]


#: Each kind's slots, read off the jar through the generated facts
#: (``block_entity_of``): None for a kind that is no container.
_SLOTS = MappingProxyType({kind: _slots_held(block)
                           for kind, block in _KIND_BLOCK.items()})

#: The kinds that hold items in the game and are written empty here: their
#: comparator reads 0 (``CrafterBlockEntity.getRedstoneSignal`` and
#: ``ChiseledBookShelfBlock.getAnalogOutputSignal``, javap, 26.3).
_READ_EMPTY = ("minecraft:chiseled_bookshelf", "minecraft:crafter")

#: The kinds outside :data:`CONTAINERS` that hold items in the game, which
#: no container constructor lays: a crafter's nine slots and a chiseled
#: bookshelf's six (containers to the game, ``block_entity_of``), which no
#: contents case lays at all, and a lectern's book, which its block entity
#: saves as ``Book`` through the stack codec without being a container
#: (``LecternBlockEntity.saveAdditional``) and :meth:`Contents.lectern`
#: lays, so :meth:`Contents.container` points there. No other kind outside
#: the containers saves a stack (javap, 26.3 and 26.2).
_HOLDS_UNLAID = ("minecraft:chiseled_bookshelf", "minecraft:crafter",
                 "minecraft:lectern")

#: The keys a block entity's intent writes, each with its tag type, and the
#: game's own value for each: an intent equal to it is no intent.
_INTENT = MappingProxyType({"Items": TagList, "TransferCooldown": TagInt,
                            "OutputSignal": TagInt})
_DEFAULTS = MappingProxyType({"Items": [], "TransferCooldown": -1,
                              "OutputSignal": 0})

#: Each kind's intent keys.
_INTENT_KEYS = MappingProxyType({
    kind: (("Items", "TransferCooldown") if kind == _HOPPER
           else ("Items",) if kind in CONTAINERS
           else ("OutputSignal",) if kind == _COMPARATOR else ())
    for kind in KINDS})

#: What a furnace, a smoker or a blast furnace keeps of what it has burned,
#: which its block entity sets as it works and nothing it does at rest sets
#: back (``AbstractFurnaceBlockEntity``, javap, 26.3 and 26.2): the burn
#: time of the fuel it last lit (``lit_total_time``) and, in 26.3, the
#: speed that fuel gives its block (``speed_multiplier``), each set as it
#: lights (``serverTick``); the cook time of the item in its input slot
#: (``cooking_total_time``), set as an item comes into the slot
#: (``setItem``) and as each one is done; and each recipe it has used, with
#: how often (``RecipesUsed``, through ``setRecipeUsed``, which only a
#: player taking its output clears). One the game has burned anything in
#: keeps them however long it has stood unlit since, so they are play
#: state: each held to the type the game's own empty block entity holds
#: there at its DataVersion -- 26.2 stores the times as shorts and keeps no
#: speed, and ``RecipesUsed`` is a compound of ints -- and none compared.
#: What is left to count down, ``lit_time_remaining`` and
#: ``cooking_time_spent``, is compared, so one still burning or cooking
#: reads raw.
_BURN_RECORD = ("RecipesUsed", "cooking_total_time", "lit_total_time",
                "speed_multiplier")

_HIVE = "minecraft:beehive"

#: What a beehive or a bee nest keeps of the bees that live in it, which
#: come and go as they work: each bee at home (``bees``, a list of
#: compounds, ``Occupant.LIST_CODEC``) and the flower they last fed at
#: (``flower_pos``, an int array of three, ``BlockPos.CODEC``), which its
#: block entity saves only once it has one (``storeNullable``;
#: ``BeehiveBlockEntity.saveAdditional``, javap, 26.2, 26.3, 26.4 and
#: 26.4.1). Both are play state: each held to that type and never compared,
#: so a hive bees have moved into reads as the empty one it was laid as.
_HIVE_RECORD = ("bees", "flower_pos")

_DISPENSER = "minecraft:dispenser"

#: The tools a dispenser wears as it works, each with the uses it takes
#: before it breaks: shears, which ``ShearDispenseBehavior`` damages by 1 at
#: each sheep it shears (``hurtAndBreak(1, ...)``) and which take 238
#: (``Items``: ``durability(238)``; javap, 26.4.1). The wear is stored as
#: the stack's ``minecraft:damage``, an int, as the game read back a shear
#: station's dispenser in ``fixtures/machines/seeded/herds.json``
#: (``{Slot:0b,components:{"minecraft:damage":1},count:1,
#: id:"minecraft:shears"}``). It is play state: a stack of one of these in
#: a dispenser carrying ``minecraft:damage`` alone, an int from 1 to one
#: under its uses, reads as the tool it is, its wear never compared, and
#: any other stack carrying it -- in a dispenser or anywhere else -- reads
#: raw, as before.
_DISPENSER_WEARS = MappingProxyType({"minecraft:shears": 238})
_DAMAGE = "minecraft:damage"

def _villager_data(villager_type: str) -> TagCompound:
    """A villager's ``VillagerData`` as it is written: level 1, profession
    none, of ``villager_type``, keys in the order ``to_snbt`` writes them."""
    return TagCompound((("level", TagInt(1)),
                        ("profession", TagString(profession_id("none"))),
                        ("type", TagString(villager_type))))


#: The keys an occupant's intent writes, with their tag types, and the
#: game's own value for each (an empty frame writes no ``Item``). A
#: painting's ``variant`` has none: every painting holds one, which its
#: intent writes always (:data:`_ALWAYS_INTENT`), as a villager's
#: ``CanPickUpLoot`` and ``VillagerData`` are.
_ENTITY_INTENT = MappingProxyType({"Item": TagCompound, "ItemRotation": TagByte,
                                   "Fixed": TagByte, "Invisible": TagByte,
                                   "Items": TagList, "Enabled": TagByte,
                                   "variant": TagString, "CanPickUpLoot": TagByte,
                                   "VillagerData": TagCompound, "Age": TagInt,
                                   "EggLayTime": TagInt, "Color": TagByte,
                                   "Sheared": TagByte})
_ENTITY_DEFAULTS = MappingProxyType({"ItemRotation": 0, "Fixed": 0,
                                     "Invisible": 0, "Items": [], "Enabled": 1})

#: The intent keys each entity kind writes in every value of it, which its
#: template therefore lacks as it lacks its placement: a painting's
#: ``variant``, which ``Painting.addAdditionalSaveData`` saves whatever the
#: painting is (``VariantUtils.writeVariant``, javap 26.3), so no painting
#: is empty of it; and a villager's ``CanPickUpLoot``, written ``1b`` as a
#: villager the game makes holds it (``Villager``'s constructor, javap
#: 26.4), where one loaded without it holds ``0b`` and picks nothing up
#: (``Mob.readAdditionalSaveData``; the witness ``w.villager_loot``), and
#: its ``VillagerData``, its type with level 1 and no profession: a
#: villager loaded without one saves ``VillagerDataFinalized:0b``, and
#: ``1b`` once loaded and saved again, so only one given its data is a
#: fixed point (the contents probe's development run of 2026-12-14). The
#: probe reads a kind's template off a case whose intent holds these alone,
#: less these and its placement. An animal writes all it holds: its
#: ``Age``, ``CanPickUpLoot`` (``0b``, as the game makes a chicken, a cow
#: and a sheep: none sets it, ``Mob``'s field false), a chicken's
#: ``EggLayTime`` and a chicken's and a cow's ``variant``, which the game
#: draws as it makes one, and a sheep's ``Color`` and ``Sheared``.
_ALWAYS_INTENT = MappingProxyType({
    kind: (("variant",) if kind == _PAINTING
           else ("CanPickUpLoot", "VillagerData") if kind == _VILLAGER
           else ("Age", "CanPickUpLoot", "EggLayTime", "variant") if kind == _CHICKEN
           else ("Age", "CanPickUpLoot", "variant") if kind == _COW
           else ("Age", "CanPickUpLoot", "Color", "Sheared") if kind == _SHEEP
           else ())
    for kind in ENTITY_KINDS})

#: The keys each entity kind's placement writes, which its template lacks:
#: a frame's ``Facing`` and a painting's ``facing`` (a byte of the
#: game's 3D and 2D orders), and for both the ``Pos``, ``Rotation`` and
#: ``block_pos`` the game computes from that facing and their cell; a
#: cart's ``OnGround`` and ``Pos``; a villager's and an animal's ``Pos``
#: and ``Rotation``, which it is written looking south at (the game's own
#: empty villager looks so); and every kind's ``UUID``.
_PLACEMENT = MappingProxyType({
    kind: (("Facing", "Pos", "Rotation", "UUID", "block_pos")
           if kind in _FRAMES
           else ("Pos", "Rotation", "UUID", "block_pos", "facing")
           if kind == _PAINTING
           else ("Pos", "Rotation", "UUID") if kind == _VILLAGER or kind in LIVESTOCK
           else ("OnGround", "Pos", "UUID"))
    for kind in ENTITY_KINDS})

#: What a villager holds that the game moves once it stands in a world,
#: by the keys ``Entity``, ``LivingEntity``, ``Mob``, ``AgeableMob``,
#: ``AbstractVillager`` and ``Villager`` save (``addAdditionalSaveData``,
#: javap 26.4): where it stands in its cell and looks, how it moves, its
#: air, fire, frost and portal time; its health, hurts, effects,
#: attributes and what hurt it last, the bed it sleeps in, what its hands
#: hold; its age; its brain's memories (its job site among them), its food,
#: inventory and offers, its experience, its gossip and its restocks; and
#: of its ``VillagerData`` the profession and level it takes, its type
#: compared. Each is play when it is read back: never compared, whatever
#: it holds, present or not, but that a baby or a dying villager is another
#: (:data:`_VILLAGER_BOUNDS`).
_VILLAGER_PLAY = ("AbsorptionAmount", "Age", "AgeLocked", "Air", "Brain",
                  "DeathTime", "FallFlying", "Fire", "FoodLevel", "ForcedAge",
                  "Gossips", "Health", "HurtTime", "Inventory",
                  "LastGossipDecay", "LastRestock", "Motion", "Offers",
                  "OnGround", "PortalCooldown", "Pos", "RestocksToday",
                  "Rotation", "TicksFrozen", "VillagerData", "Xp",
                  "active_effects", "attributes", "current_explosion_impact_pos",
                  "current_impulse_context_reset_grace_time", "drop_chances",
                  "equipment", "fall_distance", "invulnerable_time",
                  "last_hurt_by_mob", "last_hurt_by_player",
                  "last_hurt_by_player_memory_time", "sleeping_pos",
                  "ticks_since_last_hurt_by_mob")

#: The play keys of :data:`_VILLAGER_PLAY` the game moves only so far for
#: the villager written: each key, the tag type the game saves it in, and
#: what of it is another villager -- a baby, or one dying
#: (:func:`_villager_read`).
_VILLAGER_BOUNDS = (("Age", TagInt, lambda v: int(v) < 0),
                    ("DeathTime", TagShort, lambda v: int(v) > 0),
                    ("Health", TagFloat, lambda v: not float(v) > 0.0))

#: What an animal holds that the game moves once it stands in a world, by
#: the keys ``Entity``, ``LivingEntity``, ``Mob``, ``AgeableMob``,
#: ``Animal``, ``Chicken``, ``Cow`` and ``Sheep`` save
#: (``addAdditionalSaveData``, javap 26.4.1): where it stands in its cell
#: and looks, how it moves, its air, fire, frost and portal time; its
#: health, hurts, effects, attributes and what hurt it last, what its hands
#: hold; its age, which grows a baby and counts down a parent's wait to
#: breed again (``AgeableMob.aiStep``), and the love a parent is in
#: (``InLove``, ``LoveCause``); a chicken's wait to lay, which counts down
#: and is drawn again at each egg; whether a sheep is shorn, which its bite
#: undoes; and what a natural spawn draws besides its variant -- a
#: chicken's and a cow's sound and a mob's handedness (``finalizeSpawn``).
#: Each is play when it is read back: an animal reads as the one its kind,
#: variant and color describe, with the age, the wait and the wool it now
#: has, whatever else of these it holds, present or not, but that a dying
#: one is another (:data:`_LIVESTOCK_BOUNDS`).
_LIVESTOCK_PLAY = ("AbsorptionAmount", "Age", "AgeLocked", "Air", "Brain",
                   "DeathTime", "EggLayTime", "FallFlying", "Fire", "ForcedAge",
                   "Health", "HurtTime", "InLove", "LeftHanded", "LoveCause",
                   "Motion", "OnGround", "PortalCooldown", "Pos", "Rotation",
                   "Sheared", "TicksFrozen", "active_effects", "attributes",
                   "current_explosion_impact_pos",
                   "current_impulse_context_reset_grace_time", "drop_chances",
                   "equipment", "fall_distance", "invulnerable_time",
                   "last_hurt_by_mob", "last_hurt_by_player",
                   "last_hurt_by_player_memory_time", "sleeping_pos",
                   "sound_variant", "ticks_since_last_hurt_by_mob")

#: The play keys of :data:`_LIVESTOCK_PLAY` past which an animal is another,
#: one dying, as :data:`_VILLAGER_BOUNDS` holds a villager's.
_LIVESTOCK_BOUNDS = _VILLAGER_BOUNDS[1:]

#: A container cart's slots, by its word.
_CART_SLOTS = MappingProxyType({"chest": 27, "hopper": 5})

#: A cart's play state: held to its type when read back, never compared.
#: Where in its cell it stands (its ``Pos``) is play state too. Its
#: ``Rotation`` is the game's to set and no value's: every tick sets its
#: pitch to 0 and keeps its yaw within a turn, the yaw following the cart's
#: motion whenever it moves (``OldMinecartBehavior.tick``), and a structure
#: the game places turned turns the yaw with it
#: (``StructureTemplate.placeEntities``, through ``Entity.rotate`` and
#: ``Entity.mirror``, which no minecart overrides; javap, 26.3), as the
#: lower tier's turns do. Its ``FlippedRotation`` goes with the yaw and is
#: as much the game's: ``AbstractMinecart`` saves and loads it beside the
#: yaw, ``getMotionDirection`` reads the two together (where a rider is
#: set down), and ``OldMinecartBehavior.tick`` flips it, turning the yaw
#: back half a turn, whenever the yaw turns 170 degrees or more in one
#: tick: a moving cart that reverses, which so keeps its yaw and changes
#: this alone. No turn moves it, the game's or the lower tier's, and a cart
#: that does not move keeps the ``0b`` it was written at, since a tick
#: measures the turn from the yaw it began with (``Entity.commonTick``;
#: javap, 26.3).
_PLAY_STATE = ("FlippedRotation", "Motion", "OnGround", "Rotation",
               "fall_distance")

#: What a stored block entity holds that a paste supplies: its position.
_POSITION = ("keepPacked", "x", "y", "z")

#: How far a frame's center stands from its cell's center toward the block
#: it hangs on (``ItemFrame`` and ``HangingEntity.recalculateBoundingBox``,
#: javap, 26.3), and a painting's (``Painting.calculateBoundingBox``).
_HUNG = 0.46875

#: A frame's yaw by the way it faces (``Direction.get2DDataValue() * 90``),
#: and its pitch facing up or down (``ItemFrame.setDirection``, javap, 26.3);
#: a painting's yaw the same (``HangingEntity.setDirection``).
_YAW = MappingProxyType({"south": 0.0, "west": 90.0, "north": 180.0,
                         "east": 270.0})
_PITCH = MappingProxyType({"up": -90.0, "down": 90.0})

#: The entity types and components the game never saves, which the item
#: checks refuse and no fast path may take.
_NEVER_SAVED = MappingProxyType({"entity": UNSAVED_ENTITIES,
                                 "component": TRANSIENT_COMPONENTS})

#: The characters SNBT writes as they stand that no canonical text holds:
#: DEL, the C1 controls and the line and paragraph separators (the lone
#: surrogates are refused apart, by range). ``to_snbt`` escapes every C0
#: control, so a name may hold those.
_UNWRITTEN = frozenset(chr(code) for code in (0x7F, *range(0x80, 0xA0),
                                               0x2028, 0x2029))

_INT32 = (-2 ** 31, 2 ** 31 - 1)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _facts(facts):
    """The contents table a call reads: ``facts``, or the generated one."""
    return _FACTS if facts is None else facts


def _java_order(key: str) -> bytes:
    """Java's ``String.compareTo`` order, the order ``to_snbt`` writes a
    compound's keys in: UTF-16 code units."""
    return key.encode("utf-16-be", "surrogatepass")


def _compound(pairs) -> TagCompound:
    """A ``TagCompound`` of ``pairs``, its keys in the order ``to_snbt``
    writes them."""
    return TagCompound(sorted(pairs, key=lambda pair: _java_order(pair[0])))


def _copied(tag):
    """A copy of ``tag`` that shares nothing a caller can change."""
    if isinstance(tag, TagCompound):
        return TagCompound((key, _copied(value)) for key, value in tag.items())
    if isinstance(tag, TagList):
        return TagList([_copied(item) for item in tag], tag.element_type)
    if isinstance(tag, (TagByteArray, TagIntArray, TagLongArray)):
        return type(tag)(tag)
    return tag


def _refused(message: str) -> Refused:
    """A refusal whose one fault is its message."""
    return Refused(message, [message])


def _listed(parts) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    parts = list(parts)
    if len(parts) < 2:
        return "".join(parts)
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def _whole(name, what: str) -> str:
    """``name`` as a whole id, the game's way: minecraft's where it has no
    namespace, or nothing before its colon."""
    if not isinstance(name, str):
        raise TypeError(f"{what} is named by its id, not {name!r}")
    namespace, colon, path = name.partition(":")
    if not colon:
        return f"{_NAMESPACE}:{name}"
    return name if namespace else f"{_NAMESPACE}:{path}"


def _checked(name, kind: str, data_version: int | None = None) -> str:
    """The whole id ``name`` names among ``kind``, an id the item registry
    holds (at ``data_version`` where it is given) taken with no call, and
    any other handed to the item checks, imported here alone: their
    refusal, ``IllegalItem`` or the plain ``Refused`` of a DataVersion the
    registry was not read at, passes through unchanged, and an id they
    take comes back as they spell it."""
    if isinstance(name, str):
        whole = name if ":" in name else f"{_NAMESPACE}:{name}"
        if whole in ids(kind) and whole not in _NEVER_SAVED.get(kind, ()):
            if data_version is None or data_version == DATA_VERSION:
                return str(whole)
            lacking = lacks(data_version, kind)
            if lacking is not None and whole not in lacking:
                return str(whole)
    from .iteminfo import check_id
    return check_id(name, kind, data_version=data_version)


def _missing(names, data_version) -> tuple:
    """``str()`` of each ``IllegalItem`` the item checks raise for
    ``names``, ``(id, kind)`` pairs, in their order and each id once."""
    faults, seen = [], set()
    for name, kind in names:
        if (name, kind) in seen:
            continue
        seen.add((name, kind))
        try:
            _checked(name, kind, data_version)
        except IllegalItem as refusal:
            faults.append(str(refusal))
    return tuple(faults)


def _data_version(data_version) -> int:
    """``data_version`` if it is a whole number, else a refusal naming it."""
    if isinstance(data_version, bool) or not isinstance(data_version, int):
        raise TypeError(f"a DataVersion is a whole number, not {data_version!r}")
    return data_version


def _unread(what: str, versions, facts, server: bool) -> str:
    """The clause naming where ``what`` was read from the game, which a
    version check completes."""
    if not versions:
        where = "the game's test server" if server else "the game"
        return (f"what {what} holds has not been read from {where} yet "
                f"(tools/probe_contents.py reads it)")
    games = dict(facts.GAMES)
    listed = _listed(f"{version} ({games[version]})" if version in games
                     else str(version) for version in versions)
    clause = f"what {what} holds was read from the game only at DataVersion {listed}"
    return f"{clause}, inside its test server" if server else clause


def version_fault(data_version, what: str, *, facts=None) -> str | None:
    """None where a block entity's contents were read from the game at
    ``data_version`` (``contents_facts.PROBED_VERSIONS``); otherwise the
    clause a writer completes, naming where they were read::

        version_fault(4671, "a hopper")
        # 'what a hopper holds was read from the game only at DataVersion
        #  4903 (26.2) and 5023 (26.3)'

    which a writer prefixes with the chunk: ``chunk (8, -2) is at
    DataVersion 4671, and what a hopper holds ...``. It never suggests
    loading the chunk in the game, which converts it one way."""
    facts = _facts(facts)
    if data_version in facts.PROBED_VERSIONS:
        return None
    return _unread(what, facts.PROBED_VERSIONS, facts, False)


def entity_version_fault(data_version, what: str, *, facts=None) -> str | None:
    """None where an entity was read from the game's test server at
    ``data_version`` (``contents_facts.ENTITY_VERSIONS``); otherwise the
    clause a writer completes::

        entity_version_fault(4903, "an item frame")
        # 'what an item frame holds was read from the game only at
        #  DataVersion 5023 (26.3), inside its test server'

    None as the DataVersion, an entity chunk that names none, is a fault
    too."""
    facts = _facts(facts)
    if data_version is not None and data_version in facts.ENTITY_VERSIONS:
        return None
    return _unread(what, facts.ENTITY_VERSIONS, facts, True)


def kind_of(block) -> str | None:
    """The block entity type ``block`` holds, by the generated facts
    (``block_entity_of``), or None for a block that holds none and for an
    id the game has no block by. A bare name is minecraft's. A copper chest
    holds a ``minecraft:chest``, a bee nest a ``minecraft:beehive`` and
    every head a ``minecraft:skull``."""
    found = block_entity_of(_whole(block, "a block"))
    return None if found is None else found[0]


def noun(kind) -> str:
    """``kind`` in words: its id's path with underscores read as spaces,
    after ``an`` where it begins with a vowel letter and ``a`` otherwise --
    ``"a hopper"``, ``"an item frame"``, ``"a blast furnace"``."""
    if not isinstance(kind, str):
        raise TypeError(f"a kind is named by its id, not {kind!r}")
    words = kind.rpartition(":")[2].replace("_", " ")
    article = "an" if words[:1] in ("a", "e", "i", "o", "u") else "a"
    return f"{article} {words}"


def _stack_most(item: str) -> int:
    """How many of ``item`` one stack holds here: its item's default
    ``max_stack_size``, and never past the codec's 99."""
    return min(99, max_stack_size(item))


def _name_text(value) -> str:
    """``value`` as a stack's name, or the refusal of it."""
    if not isinstance(value, str):
        raise TypeError(f"minecraft:custom_name is text, not {value!r}")
    for ch in value:
        if ch in _UNWRITTEN or 0xD800 <= ord(ch) <= 0xDFFF:
            raise NBTError(
                f"minecraft:custom_name {value!r} holds U+{ord(ch):04X}, which "
                f"SNBT writes as it stands, so its canonical text would not be "
                f"one line of printable text: a name holds no DEL, C1 control, "
                f"line or paragraph separator or lone surrogate")
    return str(value)


def _component(name) -> str:
    """The whole id of a component a stack may carry, or its refusal: the
    item checks' for an id the game does not save, this module's for one
    no contents case carries, and for a book's content, which a
    :class:`Book` writes and a stack does not carry."""
    if isinstance(name, str):
        whole = name if ":" in name else f"{_NAMESPACE}:{name}"
        if whole in _STACK_COMPONENTS:
            return whole
    whole = _checked(name, "component")
    if whole in COMPONENTS and whole not in _STACK_COMPONENTS:
        raise NBTError(f"{whole} is a book's content, which Book writes: a "
                       f"Stack carries {_listed(_STACK_COMPONENTS)} alone")
    if whole not in COMPONENTS:
        raise NBTError(f"{whole} is a component no contents case carries, so "
                       f"nothing here writes it until tools/probe_contents.py "
                       f"reads one from the game")
    return whole


def _components(components) -> tuple:
    """``components``, None or ``{id: value}``, as ``((id, value), ...)`` in
    id order, each held as :class:`Stack` documents: a name as text, a
    rocket's ``minecraft:fireworks`` as a :class:`Fireworks`."""
    if components is None:
        return ()
    if not isinstance(components, Mapping):
        raise TypeError(f"components are a mapping of a component's id to its "
                        f"value, as {{'custom_name': 'Filter'}}, not "
                        f"{components!r}")
    held: dict = {}
    for name, value in components.items():
        whole = _component(name)
        if whole in held:
            raise NBTError(f"{whole} is given twice")
        if whole == _FIREWORKS:
            if not isinstance(value, Fireworks):
                raise TypeError(f"{_FIREWORKS} is a Fireworks value, as "
                                f"Fireworks(flight=2), not {value!r}")
            held[whole] = value
        else:
            held[whole] = _name_text(value)
    return tuple(sorted(held.items(), key=lambda pair: pair[0]))


def _component_tag(value):
    """A component's value as a stack's ``components`` holds it."""
    return value._tag() if isinstance(value, Fireworks) else TagString(value)


def _unread_component(stacks, facts):
    """The first ``(stack, component)`` among ``stacks`` whose component
    the contents table has not read (``contents_facts.COMPONENTS``), but
    for those of :data:`_FIRST_READ`; None where there is none."""
    read = getattr(facts, "COMPONENTS", ())
    for stack in stacks:
        for name, _ in stack.components:
            if name not in _FIRST_READ and name not in read:
                return stack, name
    return None


def _unread_refusal(what: str, data_version, found) -> Refused:
    """The refusal of ``what`` holding a stack whose component is unread."""
    stack, name = found
    return _refused(f"{what} holding {stack.describe()} cannot be stored at "
                    f"DataVersion {data_version}: what {name} holds has not been "
                    f"read from the game yet (tools/probe_contents.py reads it)")


def _not_stacks(value) -> TypeError:
    """The refusal of something given where stacks go."""
    if isinstance(value, Stack):
        return TypeError(f"items are Stack values in a list or a mapping "
                         f"{{slot: Stack}}, as [Stack(\"iron_ingot\", 64)], "
                         f"not one Stack: {value!r}")
    return TypeError(f"items are Stack values, as Stack(\"iron_ingot\", 64), "
                     f"not {value!r}")


def _entries(items) -> list:
    """``items``, a list or tuple of :class:`Stack` or None (slots 0, 1,
    ...) or a mapping ``{slot: Stack}``, as ``[(slot, Stack), ...]``; held
    to its types alone."""
    if isinstance(items, Mapping):
        entries = []
        for slot, stack in items.items():
            if isinstance(slot, bool) or not isinstance(slot, int):
                raise TypeError(f"a slot is a whole number, not {slot!r}")
            if not isinstance(stack, Stack):
                raise _not_stacks(stack)
            entries.append((int(slot), stack))
        return entries
    if isinstance(items, (list, tuple)):
        entries = []
        for slot, stack in enumerate(items):
            if stack is None:
                continue
            if not isinstance(stack, Stack):
                raise _not_stacks(stack)
            entries.append((slot, stack))
        return entries
    raise _not_stacks(items)


def _laid(entries, slots: int, what: str) -> tuple:
    """``entries`` laid in a container of ``slots`` slots called ``what``,
    as ``((slot, Stack), ...)`` in slot order."""
    if len(entries) > slots:
        raise NBTError(f"{what} has {slots} slots, and {len(entries)} stacks "
                       f"were given")
    for slot, _ in entries:
        if not 0 <= slot < slots:
            raise NBTError(f"{what} has {slots} slots, 0..{slots - 1}, not {slot}")
    return tuple(sorted(entries, key=lambda entry: entry[0]))


def _slot_tag(slot: int, stack: "Stack") -> TagCompound:
    """One entry of an ``Items`` list: ``Slot`` beside the stack's keys
    (``ItemStackWithSlot.CODEC``, javap, 26.3 and 26.2)."""
    return _compound([("Slot", TagByte(slot)), *stack._tag().items()])


def _items_tag(items) -> TagList:
    """An ``Items`` list of ``((slot, Stack), ...)``, in slot order."""
    return TagList([_slot_tag(slot, stack) for slot, stack in items], TAG_COMPOUND)


def _items_repr(items) -> str:
    """``{0: Stack(...), ...}``, as a constructor call spells the items."""
    return "{" + ", ".join(f"{slot}: {stack!r}" for slot, stack in items) + "}"


def _held(items) -> list:
    """The ``(id, kind)`` pairs a value's stacks name: each item in slot
    order, then each component."""
    names = [(stack.item, "item") for _, stack in items]
    names += [(name, "component") for _, stack in items
              for name, _ in stack.components]
    return names


def _read_items(value) -> dict:
    """An ``Items`` list as ``{slot: Stack}``, or an NBTError where it is
    one no value here writes."""
    if not isinstance(value, TagList):
        raise NBTError(f"'Items' is a list, not {type(value).__name__}")
    held: dict[int, Stack] = {}
    for entry in value:
        if not isinstance(entry, TagCompound):
            raise NBTError(f"an 'Items' entry is a compound, not "
                           f"{type(entry).__name__}")
        slot = entry.get("Slot")
        if not isinstance(slot, TagByte):
            raise NBTError(f"an 'Items' entry names its slot as a byte, not "
                           f"{slot!r}")
        if int(slot) in held:
            raise NBTError(f"two 'Items' entries name slot {int(slot)}")
        held[int(slot)] = Stack.read(entry)
    return held


def _cell(cell) -> tuple[int, int, int]:
    """``cell`` as three 32-bit ints, the range of a ``block_pos``, or an
    NBTError naming it."""
    try:
        x, y, z = cell
    except (TypeError, ValueError):
        raise NBTError(f"a cell is (x, y, z), not {cell!r}") from None
    for value in (x, y, z):
        if isinstance(value, bool) or not isinstance(value, int) \
                or not _INT32[0] <= value <= _INT32[1]:
            raise NBTError(f"a cell is three whole numbers, each a 32-bit int, "
                           f"not {cell!r}")
    return int(x), int(y), int(z)


def _uuid(uuid) -> tuple[int, int, int, int]:
    """``uuid`` as four 32-bit ints, or the refusal of it."""
    try:
        words = tuple(uuid)
    except TypeError:
        words = ()
    if len(words) != 4 or any(
            isinstance(word, bool) or not isinstance(word, int)
            or not _INT32[0] <= word <= _INT32[1] for word in words):
        raise NBTError(f"a uuid is four whole numbers, each a 32-bit int, not "
                       f"{uuid!r}")
    return tuple(int(word) for word in words)


# --------------------------------------------------------------------------
# The container arithmetic
# --------------------------------------------------------------------------


def container_signal(items, slots) -> int:
    """What a comparator reads of a container of ``slots`` slots holding
    ``items``, ``(slot, Stack)`` pairs in any order: the static model's
    :func:`~heaton_voxel.craft.redstone.container_strength` over each
    stack's count and size in slot order, the game's own float32
    arithmetic, its refusals of ``slots`` and of too many stacks included.

    Refused besides: an entry that is no ``(slot, Stack)`` pair or a slot
    that is no whole number (``TypeError``); two stacks at one slot, and a
    slot past the container (``NBTError``)."""
    try:
        entries = list(items)
    except TypeError:
        raise TypeError(f"items are (slot, Stack) pairs, as (0, "
                        f"Stack(\"iron_ingot\", 64)), not {items!r}") from None
    held: dict[int, Stack] = {}
    for entry in entries:
        if not (isinstance(entry, (tuple, list)) and len(entry) == 2
                and isinstance(entry[1], Stack)):
            raise TypeError(f"items are (slot, Stack) pairs, as (0, "
                            f"Stack(\"iron_ingot\", 64)), not {entry!r}")
        slot, stack = entry
        if isinstance(slot, bool) or not isinstance(slot, int):
            raise TypeError(f"a slot is a whole number, not {slot!r}")
        if slot in held:
            raise NBTError(f"slot {slot} holds one stack, and two were given")
        held[slot] = stack
    order = sorted(held)
    level = container_strength(
        [(held[slot].count, held[slot].max_size) for slot in order], slots)
    for slot in order:
        if not 0 <= slot < slots:
            raise NBTError(f"a container of {slots} slots has slots "
                           f"0..{slots - 1}, not {slot}")
    return level


# --------------------------------------------------------------------------
# Stack
# --------------------------------------------------------------------------


class Stack:
    """A stack of one item: ``Stack("iron_ingot", 64)``,
    ``Stack("stick").named("Filter")``.

    ``item`` is the item's id, a bare name minecraft's, held to the item
    registry (any id it does not hold goes to the item checks, whose
    ``IllegalItem`` passes through unchanged: an item the game lacks, the
    empty stack's air, a block named as an item); ``count`` is 1 to the
    item's stack size; ``components`` is None or ``{id: value}``, its
    components ``minecraft:custom_name``, the stack's name, as text, and
    ``minecraft:fireworks``, a :class:`Fireworks`; and ``fireworks``, the
    same as that component, is what a ``minecraft:firework_rocket``
    carries and no other item: ``Stack("firework_rocket", 16,
    fireworks=Fireworks(flight=2))``. A rocket's :attr:`fireworks` is
    always a value, ``Fireworks()`` where none was given, and the stack
    writes the component only where it differs from that, the rocket
    item's own default, as the game's stack codec writes a stack.

    Immutable and hashable: two stacks are equal when their item, count and
    components are. A copy is the stack itself, and a pickle rebuilds it
    through its constructor.

    Refused: a count that is no whole number (``TypeError``), below 1 or
    past the item's stack size; a component the game lacks or never saves
    (the item checks' words), and one no contents case carries; a name that
    is no text (``TypeError``), and one holding a character SNBT writes as
    it stands that no canonical text holds -- DEL, a C1 control, the line
    or paragraph separator, a lone surrogate; fireworks that are no
    :class:`Fireworks` (``TypeError``), given both ways, or given to any
    item but a firework rocket.
    """

    __slots__ = ("item", "count", "components", "_key")

    def __init__(self, item, count=1, *, components=None, fireworks=None):
        whole = _checked(item, "item")
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError(f"a stack's count is a whole number, not {count!r}")
        if count < 1:
            raise NBTError(f"a stack holds at least one item, not {count}: "
                           f"leave the slot out")
        most = _stack_most(whole)
        if count > most:
            raise NBTError(f"a stack of {whole} is at most {most}, not {count}")
        held = _components(components)
        if fireworks is not None:
            if not isinstance(fireworks, Fireworks):
                raise TypeError(f"fireworks= is a Fireworks value, as "
                                f"Fireworks(flight=2), not {fireworks!r}")
            if any(name == _FIREWORKS for name, _ in held):
                raise NBTError(f"{_FIREWORKS} is given twice: as fireworks= and "
                               f"in components")
            held = tuple(sorted(held + ((_FIREWORKS, fireworks),),
                                key=lambda pair: pair[0]))
        if any(name == _FIREWORKS for name, _ in held):
            if whole != _ROCKET:
                raise NBTError(f"fireworks= is what a {_ROCKET} carries, and no "
                               f"other item: not {whole}")
            held = tuple(pair for pair in held
                         if not (pair[0] == _FIREWORKS and pair[1] == Fireworks()))
        set_ = object.__setattr__
        set_(self, "item", whole)
        set_(self, "count", int(count))
        set_(self, "components", held)
        set_(self, "_key", (whole, int(count), held))

    def __setattr__(self, name, value):
        raise AttributeError("a Stack is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Stack is immutable")

    def __copy__(self) -> "Stack":
        return self

    def __deepcopy__(self, memo) -> "Stack":
        return self

    def __reduce__(self):
        return _rebuilt_stack, (self.item, self.count, self.components)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Stack):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Stack, self._key))

    def __repr__(self) -> str:
        count = f", {self.count}" if self.count != 1 else ""
        name = self.name
        named = f".named({name!r})" if name is not None else ""
        carried = dict(self.components).get(_FIREWORKS)
        fireworks = f", fireworks={carried!r}" if carried is not None else ""
        return f"Stack({self.item!r}{count}{fireworks}){named}"

    @property
    def name(self) -> str | None:
        """The stack's name (``minecraft:custom_name``), or None."""
        return dict(self.components).get(_CUSTOM_NAME)

    @property
    def fireworks(self) -> "Fireworks | None":
        """What a firework rocket carries (``minecraft:fireworks``),
        ``Fireworks()`` where it carries the item's own default; None for
        any other item."""
        if self.item != _ROCKET:
            return None
        return dict(self.components).get(_FIREWORKS, Fireworks())

    @property
    def max_size(self) -> int:
        """How many of its item one stack holds: the item's default
        ``max_stack_size`` (1, 16 or 64 in 26.3), the size a comparator
        divides its count by."""
        return _stack_most(self.item)

    def named(self, text) -> "Stack":
        """The same stack, named ``text`` (its ``minecraft:custom_name``)."""
        return Stack(self.item, self.count,
                     components={**dict(self.components), _CUSTOM_NAME: text})

    def with_count(self, count) -> "Stack":
        """The same stack holding ``count``."""
        return Stack(self.item, count, components=dict(self.components))

    def describe(self) -> str:
        """The stack in words, its item without ``minecraft:``:
        ``"64 iron_ingot"``, ``"1 stick named 'Filter'"``, ``"16
        firework_rocket of flight 2, no star"``."""
        text = f"{self.count} {self.item.partition(':')[2]}"
        fireworks = self.fireworks
        if fireworks is not None:
            text += f" of {fireworks.describe()}"
        name = self.name
        return f"{text} named {name!r}" if name is not None else text

    def _tag(self) -> TagCompound:
        """The stack's compound, as the game's stack codec writes it at
        both probed versions: ``components`` only where there are some,
        ``count`` always (``optionalAlwaysPresentFieldOf``, javap, 26.3 and
        26.2), ``id``."""
        pairs = [("count", TagInt(self.count)), ("id", TagString(self.item))]
        if self.components:
            pairs.append(("components", _compound(
                (name, _component_tag(value)) for name, value in self.components)))
        return _compound(pairs)

    def canonical(self) -> str:
        """The stack as SNBT, the same at every DataVersion read:
        ``{count:64,id:"minecraft:..."}``."""
        return to_snbt(self._tag())

    def nbt(self, data_version, *, facts=None) -> TagCompound:
        """The stack as the game stores it at ``data_version``. Refused
        (``Refused``): a DataVersion no stack was read from the game at,
        an item or a component that version's game lacks (the item checks'
        words), and a component the contents table has not read."""
        facts = _facts(facts)
        if data_version not in facts.PROBED_VERSIONS:
            raise _refused(f"a stack cannot be stored at DataVersion "
                           f"{data_version}: "
                           f"{version_fault(data_version, 'a stack', facts=facts)}")
        for name, kind in [(self.item, "item")] + [
                (component, "component") for component, _ in self.components]:
            _checked(name, kind, data_version)
        unread = _unread_component((self,), facts)
        if unread is not None:
            raise _unread_refusal("a stack", data_version, unread)
        return self._tag()

    @classmethod
    def read(cls, tag) -> "Stack":
        """The stack a stored compound holds: ``id``, ``count`` an int tag,
        and ``components`` holding only ``minecraft:custom_name`` as text
        and a rocket's ``minecraft:fireworks`` as :meth:`Fireworks.read`
        reads it; a ``Slot`` beside them is the container's, and set aside.
        Anything else is an ``NBTError`` naming it, which a container reads
        as raw: among it a rocket stored carrying its item's own default,
        which the game leaves out."""
        if not isinstance(tag, TagCompound):
            raise NBTError(f"a stack is a compound, not {type(tag).__name__}")
        for key in tag:
            if key not in ("Slot", "components", "count", "id"):
                raise NBTError(f"a stack holds 'id', 'count' and 'components', "
                               f"and this one holds {key!r}")
        item = tag.get("id")
        if not isinstance(item, TagString):
            raise NBTError(f"a stack names its item in 'id', not {item!r}")
        count = tag.get("count")
        if not isinstance(count, TagInt):
            raise NBTError(f"a stack's 'count' is an int tag, not {count!r}")
        components = tag.get("components")
        named = None
        if components is not None:
            if not isinstance(components, TagCompound):
                raise NBTError(f"a stack's 'components' is a compound, not "
                               f"{type(components).__name__}")
            named = {}
            for key, value in components.items():
                if key not in _STACK_COMPONENTS:
                    raise NBTError(f"a stack read here carries "
                                   f"{_listed(_STACK_COMPONENTS)} alone, and this "
                                   f"one carries {key!r}")
                if key == _FIREWORKS:
                    named[key] = Fireworks.read(value)
                    continue
                if not isinstance(value, TagString):
                    raise NBTError(f"{key} is text, not {value!r}")
                named[key] = str(value)
        stack = cls(str(item), int(count), components=named)
        if named and _FIREWORKS in named and _FIREWORKS not in dict(stack.components):
            raise NBTError(f"a {_ROCKET} stored carrying {_FIREWORKS} at its item's "
                           f"own default, which the game's stack codec leaves out")
        return stack

    @classmethod
    def for_signal(cls, item, level, *, slots) -> tuple:
        """The fewest stacks of ``item`` -- an id, or a :class:`Stack` whose
        components are kept and whose count is not -- a comparator reads as
        ``level`` of a container of ``slots`` slots, to lay in slots 0, 1,
        ... in order: the least total the static model's
        :func:`~heaton_voxel.craft.redstone.least_count` gives for the
        item's stack size, as full stacks from slot 0 and the rest last;
        ``()`` for level 0. ``Stack.for_signal("iron_ingot", 2, slots=5)``
        is one stack of 23.

        Refused as ``least_count`` refuses, in its words: a level outside
        0..15, ``slots`` no container's size, and a level no count of the
        item reads, naming the levels every count does."""
        stack = item if isinstance(item, Stack) else cls(item)
        size = stack.max_size
        full, left = divmod(least_count(level, slots=slots, stack=size), size)
        stacks = [stack.with_count(size)] * full
        if left:
            stacks.append(stack.with_count(left))
        return tuple(stacks)


def _rebuilt_stack(item, count, components) -> Stack:
    """A stack rebuilt through its constructor, which is how one
    unpickles."""
    return Stack(item, count, components=dict(components))


# --------------------------------------------------------------------------
# Book
# --------------------------------------------------------------------------


def _book_text(value, what: str, most: int | None = None) -> str:
    """``value`` as a book's ``what`` -- its title or its author -- or the
    refusal of it: text, at most ``most`` UTF-16 units where that is given,
    holding no character SNBT writes as it stands that no canonical text
    holds."""
    if not isinstance(value, str):
        raise TypeError(f"a book's {what} is text, not {value!r}")
    for ch in value:
        if ch in _UNWRITTEN or 0xD800 <= ord(ch) <= 0xDFFF:
            raise NBTError(
                f"a book's {what} {value!r} holds U+{ord(ch):04X}, which SNBT "
                f"writes as it stands, so its canonical text would not be one "
                f"line of printable text")
    if most is not None and len(value.encode("utf-16-le", "surrogatepass")) // 2 > most:
        raise NBTError(f"a book's {what} is at most {most} characters, which the "
                       f"game's codec refuses past, not {value!r}")
    return str(value)


def _book_pages(pages) -> int:
    """``pages`` as a book's page count, or the refusal of it."""
    if isinstance(pages, bool) or not isinstance(pages, int):
        raise TypeError(f"a book's pages are a whole number of them, not {pages!r}")
    if not 1 <= pages <= BOOK_PAGES:
        raise NBTError(f"a book holds 1 to {BOOK_PAGES} pages, not {pages}: a "
                       f"book of none has no page to open at (the game reads "
                       f"it 15, as a book of one page), and a writable book "
                       f"holds {BOOK_PAGES} at most")
    return int(pages)


def _page_list(pages: int) -> TagList:
    """A book's ``pages``: each page its own number as the game's header
    shows it, 1 to ``pages``, as the game's ``Filterable`` codec writes a
    page with no filtered text (``{raw: ...}``, javap, 26.3)."""
    return TagList([_compound([("raw", TagString(str(number)))])
                    for number in range(1, pages + 1)], TAG_COMPOUND)


def _read_pages(value) -> int:
    """How many pages a stored ``pages`` list holds, where each is its own
    number from 1 as :func:`_page_list` writes them; an NBTError
    otherwise."""
    if not isinstance(value, TagList):
        raise NBTError(f"a book's 'pages' is a list, not {type(value).__name__}")
    for number, page in enumerate(value, 1):
        if not (isinstance(page, TagCompound) and list(page) == ["raw"]
                and isinstance(page["raw"], TagString)
                and str(page["raw"]) == str(number)):
            raise NBTError(f"a book read here holds its own page numbers, "
                           f"{{raw:\"1\"}} and on, and its page {number} holds "
                           f"{to_snbt(page) if isinstance(page, TagCompound) else page!r}")
    return len(value)


def _lectern_signal(page: int, pages: int) -> int:
    """What a comparator reads of a lectern holding a book of ``pages``
    pages open at ``page``, its state ``has_book=true``:
    ``LecternBlockEntity.getRedstoneSignal`` (javap, 26.3), ``floor(14 f) +
    1`` where ``f`` is ``page / (pages - 1)`` -- 1.0 for a book of one page
    -- every operation in float32 as the game's ``float``, through
    ``redstone._f32``, the one rounding ``container_strength`` uses
    (``analog`` keeps none of its own and calls that function, and this
    module imports nothing of ``craft.build``). A book of 15
    pages reads page ``p`` as ``p + 1``; from 16 pages on, two pages share a
    reading. The arguments are held to a book as :meth:`Contents.lectern`
    holds them."""
    pages = _book_pages(pages)
    if isinstance(page, bool) or not isinstance(page, int):
        raise TypeError(f"a page is a whole number, not {page!r}")
    if not 0 <= page < pages:
        raise NBTError(_past_book(page, pages))
    share = _f32(_f32(float(page)) / _f32(float(pages) - 1.0)) if pages > 1 else 1.0
    return math.floor(_f32(share * 14.0)) + 1


def _past_book(page: int, pages: int) -> str:
    """The refusal of a lectern open at ``page`` of a book of ``pages``."""
    return (f"a book of {pages} pages is open at a page 0..{pages - 1}, not "
            f"{page}: the game moves a page past the book to the nearest it "
            f"holds as it loads the lectern")


class Book:
    """A book a lectern holds: ``Book(15, title="Key")``, a written book of
    15 pages, or ``Book.writable(15)``, a book and quill of 15.

    Its text is fixed: each page holds its own number as the game's header
    shows it, ``"1"`` to ``"15"``, one page above the ``page`` a lectern
    counts from 0. So a book is said by how many pages it holds and, where
    it is written, its ``title`` and ``author``. A written book is
    ``minecraft:written_book`` holding ``minecraft:written_book_content``
    written ``resolved``, as the game leaves every book a lectern is given
    in play (``LecternBlockEntity.resolveBook``, javap, 26.3), and at
    generation 0, the original, which the game's codec leaves out of what
    it saves; a writable one is ``minecraft:writable_book`` holding
    ``minecraft:writable_book_content``. One book a stack, as a lectern
    holds it.

    Immutable and hashable: two books are equal when their kind, pages,
    title and author are. A pickle rebuilds one through its constructor.

    Refused: pages that are no whole number (``TypeError``), and fewer than
    1 or more than :data:`BOOK_PAGES`; a title or author that is no text
    (``TypeError``), a title past 32 UTF-16 units, the game codec's own
    cap, and either holding a character SNBT writes as it stands that no
    canonical text holds.
    """

    __slots__ = ("pages", "title", "author", "_key")

    def __init__(self, pages, *, title="Book", author="Heaton Voxel"):
        held = _book_pages(pages)
        title = _book_text(title, "title", _TITLE_MOST)
        author = _book_text(author, "author")
        set_ = object.__setattr__
        set_(self, "pages", held)
        set_(self, "title", title)
        set_(self, "author", author)
        set_(self, "_key", (False, held, title, author))

    @classmethod
    def writable(cls, pages) -> "Book":
        """A book and quill of ``pages`` pages, each its own number: no
        title and no author (both None)."""
        held = _book_pages(pages)
        book = object.__new__(cls)
        set_ = object.__setattr__
        set_(book, "pages", held)
        set_(book, "title", None)
        set_(book, "author", None)
        set_(book, "_key", (True, held, None, None))
        return book

    def __setattr__(self, name, value):
        raise AttributeError("a Book is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Book is immutable")

    def __copy__(self) -> "Book":
        return self

    def __deepcopy__(self, memo) -> "Book":
        return self

    def __reduce__(self):
        return _rebuilt_book, (self._key,)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Book):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Book, self._key))

    def __repr__(self) -> str:
        if self.is_writable:
            return f"Book.writable({self.pages})"
        return f"Book({self.pages}, title={self.title!r}, author={self.author!r})"

    @property
    def is_writable(self) -> bool:
        """Whether it is a book and quill rather than a written book."""
        return self._key[0]

    @property
    def item(self) -> str:
        """Its item: ``minecraft:written_book`` or
        ``minecraft:writable_book``."""
        return _WRITABLE_BOOK if self.is_writable else _WRITTEN_BOOK

    @property
    def component(self) -> str:
        """The component its pages are in: ``minecraft:written_book_content``
        or ``minecraft:writable_book_content``."""
        return _WRITABLE_CONTENT if self.is_writable else _WRITTEN_CONTENT

    def describe(self) -> str:
        """In words: ``"a written book of 15 pages titled 'Key'"``, ``"a
        writable book of 15 pages"``."""
        if self.is_writable:
            return f"a writable book of {self.pages} pages"
        return (f"a written book of {self.pages} pages titled {self.title!r} by "
                f"{self.author!r}")

    def _tag(self) -> TagCompound:
        """The book as a stack of one, as the game's stack codec writes it:
        its content under ``components``, ``count`` 1, ``id``."""
        pages = _page_list(self.pages)
        if self.is_writable:
            content = _compound([("pages", pages)])
        else:
            content = _compound([
                ("author", TagString(self.author)), ("pages", pages),
                ("resolved", TagByte(1)),
                ("title", _compound([("raw", TagString(self.title))]))])
        return _compound([("components", _compound([(self.component, content)])),
                          ("count", TagInt(1)), ("id", TagString(self.item))])

    def canonical(self) -> str:
        """The book as SNBT, the same at every DataVersion read."""
        return to_snbt(self._tag())

    @classmethod
    def read(cls, tag) -> "Book":
        """The book a stored stack holds, where it is one this class writes:
        a stack of one written or writable book, its pages its own numbers,
        a written book resolved and at generation 0. Anything else is an
        ``NBTError`` naming it, which a lectern reads as raw."""
        if not isinstance(tag, TagCompound):
            raise NBTError(f"a book is a compound, not {type(tag).__name__}")
        if sorted(tag) != ["components", "count", "id"]:
            raise NBTError(f"a book read here holds 'components', 'count' and "
                           f"'id', and this one holds {sorted(tag)}")
        item, count, components = tag["id"], tag["count"], tag["components"]
        if not isinstance(item, TagString) or str(item) not in (_WRITTEN_BOOK,
                                                               _WRITABLE_BOOK):
            raise NBTError(f"a book read here is a {_WRITTEN_BOOK} or a "
                           f"{_WRITABLE_BOOK}, not {item!r}")
        if not isinstance(count, TagInt) or int(count) != 1:
            raise NBTError(f"a lectern holds one book, and this stack holds "
                           f"{count!r}")
        writable = str(item) == _WRITABLE_BOOK
        component = _WRITABLE_CONTENT if writable else _WRITTEN_CONTENT
        if not isinstance(components, TagCompound) or list(components) != [component]:
            raise NBTError(f"a {item} read here carries {component} alone, and "
                           f"this one carries {components!r}")
        content = components[component]
        if not isinstance(content, TagCompound):
            raise NBTError(f"{component} is a compound, not "
                           f"{type(content).__name__}")
        if writable:
            if list(content) != ["pages"]:
                raise NBTError(f"a writable book read here holds 'pages' alone, "
                               f"and this one holds {sorted(content)}")
            return cls.writable(_read_pages(content["pages"]))
        if "resolved" not in content:
            raise NBTError("a written book a lectern holds is resolved, as the "
                           "game leaves one, and this one is not")
        if sorted(content) != ["author", "pages", "resolved", "title"]:
            raise NBTError(f"a written book read here holds 'author', 'pages', "
                           f"'resolved' and 'title', at generation 0, and this "
                           f"one holds {sorted(content)}")
        resolved, title, author = (content["resolved"], content["title"],
                                   content["author"])
        if not (isinstance(resolved, TagByte) and int(resolved) == 1):
            raise NBTError(f"a written book a lectern holds is resolved, as the "
                           f"game leaves one, and this one's 'resolved' is "
                           f"{resolved!r}")
        if not (isinstance(title, TagCompound) and list(title) == ["raw"]
                and isinstance(title["raw"], TagString)):
            raise NBTError(f"a written book's title read here is {{raw: text}}, "
                           f"not {to_snbt(title) if isinstance(title, TagCompound) else title!r}")
        if not isinstance(author, TagString):
            raise NBTError(f"a written book's author is text, not {author!r}")
        return cls(_read_pages(content["pages"]), title=str(title["raw"]),
                   author=str(author))


def _rebuilt_book(key) -> Book:
    """A book rebuilt through its constructor, which is how one unpickles."""
    writable, pages, title, author = key
    return Book.writable(pages) if writable else Book(pages, title=title,
                                                      author=author)


# --------------------------------------------------------------------------
# Fireworks
# --------------------------------------------------------------------------


def _flag(value, what: str) -> bool:
    """``value`` as a star's ``what`` flag, or the refusal of it."""
    if not isinstance(value, bool):
        raise TypeError(f"a star's {what} is True or False, not {value!r}")
    return value


def _rgb(color, what: str) -> int:
    """One of a star's ``what`` -- a dye's name or its RGB int -- as the
    int, or the refusal of it."""
    if isinstance(color, str):
        name = color.partition(":")[2] if color.startswith("minecraft:") else color
        if name in FIREWORK_COLORS:
            return FIREWORK_COLORS[name]
        raise NBTError(f"a star's {what} are dyes' colors, {_listed(FIREWORK_COLORS)}, "
                       f"or their RGB ints, not {color!r}: the probe read no other")
    if isinstance(color, bool) or not isinstance(color, int):
        raise TypeError(f"a star's {what} are dyes' names or RGB ints, not {color!r}")
    if color not in _DYE_OF:
        raise NBTError(f"a star's {what} are the sixteen dyes' colors, and "
                       f"{color} (0x{color & 0xFFFFFFFF:06X}) is none of them: "
                       f"the codec takes any int, and the probe read no other")
    return int(color)


def _rgbs(colors, what: str) -> tuple:
    """``colors``, a list or tuple of dyes' names or RGB ints, as a tuple
    of ints, or the refusal of it."""
    if isinstance(colors, (str, int)) or not isinstance(colors, (list, tuple)):
        raise TypeError(f"a star's {what} are a list or tuple of colors, as "
                        f"('red', 'blue'), not {colors!r}")
    return tuple(_rgb(color, what) for color in colors)


def _int_list(colors) -> TagList:
    """Colors as the codec writes them: a list of int tags, never an int
    array (``Codec.INT.listOf()``, as every game read saves it)."""
    return TagList([TagInt(color) for color in colors], TAG_INT)


def _read_colors(value, what: str) -> tuple:
    """A stored star's ``what``, a list of ints, as a tuple of ints; an
    NBTError otherwise."""
    if not isinstance(value, TagList) or not all(
            isinstance(color, TagInt) for color in value):
        raise NBTError(f"a star's '{what}' read here is a list of ints, not "
                       f"{value!r}")
    return tuple(int(color) for color in value)


class Star:
    """One star a rocket bursts into: ``Star("large_ball", ("red",
    "blue"), fade=("white",), trail=True, twinkle=True)``.

    ``shape`` is one of :data:`FIREWORK_SHAPES`; ``colors`` one or more
    dyes' colors, each a dye's name or its RGB int (:data:`FIREWORK_COLORS`),
    held as the ints; ``fade`` none or more of the same, the colors it
    fades to; ``trail`` and ``twinkle`` whether it trails and twinkles.
    Written as ``FireworkExplosion.CODEC`` writes one: ``shape``,
    ``colors`` and ``fade_colors`` lists of ints, ``has_trail`` and
    ``has_twinkle`` bytes, each key left out at the codec's own default
    (``optionalFieldOf``: an empty list, false) -- the form the probe's
    cases hold to every game read.

    Immutable and hashable: two stars are equal when their shape, colors,
    fade and flags are. A pickle rebuilds one through its constructor.

    Refused: a shape that is no name of the codec's; colors that are no
    list or tuple, or none at all (``TypeError`` for the first); a color
    that is no dye's name or RGB int, since the codec takes any int and
    the probe read no other; flags that are not ``True`` or ``False``
    (``TypeError``).
    """

    __slots__ = ("shape", "colors", "fade", "trail", "twinkle", "_key")

    def __init__(self, shape, colors, fade=(), trail=False, twinkle=False):
        if not isinstance(shape, str):
            raise TypeError(f"a star's shape is named, as 'large_ball', not {shape!r}")
        if shape not in FIREWORK_SHAPES:
            raise NBTError(f"a star bursts in a {_listed(FIREWORK_SHAPES)}, not "
                           f"{shape!r}")
        held = _rgbs(colors, "colors")
        if not held:
            raise NBTError("a star has at least one color, as every star the "
                           "game crafts does: the probe read none without")
        faded = _rgbs(fade, "fade")
        trail = _flag(trail, "trail")
        twinkle = _flag(twinkle, "twinkle")
        set_ = object.__setattr__
        set_(self, "shape", shape)
        set_(self, "colors", held)
        set_(self, "fade", faded)
        set_(self, "trail", trail)
        set_(self, "twinkle", twinkle)
        set_(self, "_key", (shape, held, faded, trail, twinkle))

    def __setattr__(self, name, value):
        raise AttributeError("a Star is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Star is immutable")

    def __copy__(self) -> "Star":
        return self

    def __deepcopy__(self, memo) -> "Star":
        return self

    def __reduce__(self):
        return _rebuilt_star, self._key

    def __eq__(self, other) -> bool:
        if not isinstance(other, Star):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Star, self._key))

    def __repr__(self) -> str:
        names = tuple(_DYE_OF[color] for color in self.colors)
        text = f"Star({self.shape!r}, {names!r}"
        if self.fade:
            text += f", fade={tuple(_DYE_OF[color] for color in self.fade)!r}"
        if self.trail:
            text += ", trail=True"
        if self.twinkle:
            text += ", twinkle=True"
        return text + ")"

    def describe(self) -> str:
        """In words: ``"a large_ball of red and blue fading to white, with
        a trail and a twinkle"``."""
        text = (f"a {self.shape} of "
                f"{_listed(_DYE_OF[color] for color in self.colors)}")
        if self.fade:
            text += f" fading to {_listed(_DYE_OF[color] for color in self.fade)}"
        flags = [word for word, held in (("a trail", self.trail),
                                         ("a twinkle", self.twinkle)) if held]
        return f"{text}, with {_listed(flags)}" if flags else text

    def _tag(self) -> TagCompound:
        """The star as the codec writes it, each key left out at its
        default."""
        pairs = [("shape", TagString(self.shape)),
                 ("colors", _int_list(self.colors))]
        if self.fade:
            pairs.append(("fade_colors", _int_list(self.fade)))
        if self.trail:
            pairs.append(("has_trail", TagByte(1)))
        if self.twinkle:
            pairs.append(("has_twinkle", TagByte(1)))
        return _compound(pairs)

    def canonical(self) -> str:
        """The star as SNBT, the same at every DataVersion read."""
        return to_snbt(self._tag())

    @classmethod
    def read(cls, tag) -> "Star":
        """The star a stored compound holds, where it is one this class
        writes: each key the codec writes, of its type, a flag at 1 where
        it is there. Anything else is an ``NBTError`` naming it."""
        if not isinstance(tag, TagCompound):
            raise NBTError(f"a star is a compound, not {type(tag).__name__}")
        known = ("colors", "fade_colors", "has_trail", "has_twinkle", "shape")
        for key in tag:
            if key not in known:
                raise NBTError(f"a star read here holds {_listed(known)}, and this "
                               f"one holds {key!r}")
        shape = tag.get("shape")
        if not isinstance(shape, TagString):
            raise NBTError(f"a star names its shape in 'shape', not {shape!r}")
        if "colors" not in tag:
            raise NBTError("a star read here has its colors, and this one has none")
        flags = {}
        for key in ("has_trail", "has_twinkle"):
            if key in tag:
                if not (isinstance(tag[key], TagByte) and int(tag[key]) == 1):
                    raise NBTError(f"a star read here holds '{key}' as 1b where it "
                                   f"holds it at all, and this one holds "
                                   f"{tag[key]!r}")
                flags[key] = True
        fade = tag.get("fade_colors")
        fade = () if fade is None else _read_colors(fade, "fade_colors")
        if "fade_colors" in tag and not fade:
            raise NBTError("a star read here leaves 'fade_colors' out where it "
                           "fades to nothing, as the codec writes it")
        return cls(str(shape), _read_colors(tag["colors"], "colors"),
                   fade=fade,
                   trail=flags.get("has_trail", False),
                   twinkle=flags.get("has_twinkle", False))


def _rebuilt_star(shape, colors, fade, trail, twinkle) -> Star:
    """A star rebuilt through its constructor, which is how one unpickles."""
    return Star(shape, colors, fade=fade, trail=trail, twinkle=twinkle)


def _flight(flight) -> int:
    """``flight`` as a rocket's flight, or the refusal of it."""
    if isinstance(flight, bool) or not isinstance(flight, int):
        raise TypeError(f"a rocket's flight is a whole number, not {flight!r}")
    if flight not in FIREWORK_FLIGHTS:
        raise NBTError(f"a rocket's flight is 1 to 3, the flights the probe read, "
                       f"not {flight}: the codec holds a byte and wraps a "
                       f"number past it as it loads one")
    return int(flight)


class Fireworks:
    """What a firework rocket carries, its ``minecraft:fireworks``
    component: ``Fireworks(flight=2, stars=(Star("large_ball", ("red",)),))``.

    ``flight`` is one of :data:`FIREWORK_FLIGHTS`, how long it climbs
    before it bursts (``FireworkRocketEntity``'s lifetime, ``10 (1 +
    flight)`` ticks and a little more at random); ``stars`` none or more
    :class:`Star` values in order, at most :data:`ROCKET_STARS`. A rocket
    with no star bursts with no light and harms nothing. ``Fireworks()``,
    flight 1 and no star, is the rocket item's own default, which a stack
    leaves out of what it writes, as the game's stack codec writes only
    what differs from its item's defaults (``Items.FIREWORK_ROCKET``,
    javap, all three games). Written as ``Fireworks.CODEC`` writes one:
    ``flight_duration`` a byte, and ``explosions`` the stars, left out
    where there are none.

    Immutable and hashable: two are equal when their flight and stars are.
    A pickle rebuilds one through its constructor.

    Refused: a flight that is no whole number (``TypeError``), or not 1
    to 3; stars that are no list or tuple of :class:`Star` values
    (``TypeError``), and more than :data:`ROCKET_STARS`.
    """

    __slots__ = ("flight", "stars", "_key")

    def __init__(self, flight=1, stars=()):
        held = _flight(flight)
        if isinstance(stars, Star) or not isinstance(stars, (list, tuple)):
            raise TypeError(f"a rocket's stars are a list or tuple of Star values, "
                            f"as (Star('small_ball', ('red',)),), not {stars!r}")
        for star in stars:
            if not isinstance(star, Star):
                raise TypeError(f"a rocket's stars are Star values, not {star!r}")
        if len(stars) > ROCKET_STARS:
            raise NBTError(f"a rocket carries at most {ROCKET_STARS} stars, which "
                           f"the codec refuses past, not {len(stars)}")
        set_ = object.__setattr__
        set_(self, "flight", held)
        set_(self, "stars", tuple(stars))
        set_(self, "_key", (held, tuple(stars)))

    def __setattr__(self, name, value):
        raise AttributeError("a Fireworks is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Fireworks is immutable")

    def __copy__(self) -> "Fireworks":
        return self

    def __deepcopy__(self, memo) -> "Fireworks":
        return self

    def __reduce__(self):
        return _rebuilt_fireworks, self._key

    def __eq__(self, other) -> bool:
        if not isinstance(other, Fireworks):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Fireworks, self._key))

    def __repr__(self) -> str:
        if not self.stars:
            return f"Fireworks(flight={self.flight})"
        return f"Fireworks(flight={self.flight}, stars={self.stars!r})"

    def describe(self) -> str:
        """In words: ``"flight 2, no star"``, ``"flight 1, 1 star: a
        small_ball of red"``."""
        if not self.stars:
            return f"flight {self.flight}, no star"
        count = len(self.stars)
        return (f"flight {self.flight}, {count} star{'' if count == 1 else 's'}: "
                f"{'; '.join(star.describe() for star in self.stars)}")

    def _tag(self) -> TagCompound:
        """The component as the codec writes it: ``explosions`` where there
        are stars, ``flight_duration`` a byte."""
        pairs = [("flight_duration", TagByte(self.flight))]
        if self.stars:
            pairs.append(("explosions", TagList([star._tag() for star in self.stars],
                                                TAG_COMPOUND)))
        return _compound(pairs)

    def canonical(self) -> str:
        """The component as SNBT, the same at every DataVersion read:
        ``{flight_duration:2b}``."""
        return to_snbt(self._tag())

    @classmethod
    def read(cls, tag) -> "Fireworks":
        """The component a stored compound holds, where it is one this
        class writes: ``flight_duration`` a byte, ``explosions`` a list of
        stars where there are any. Anything else is an ``NBTError`` naming
        it, which a container reads as raw."""
        if not isinstance(tag, TagCompound):
            raise NBTError(f"{_FIREWORKS} is a compound, not {type(tag).__name__}")
        for key in tag:
            if key not in ("explosions", "flight_duration"):
                raise NBTError(f"{_FIREWORKS} read here holds 'explosions' and "
                               f"'flight_duration', and this one holds {key!r}")
        flight = tag.get("flight_duration")
        if not isinstance(flight, TagByte):
            raise NBTError(f"a rocket's 'flight_duration' read here is a byte, not "
                           f"{flight!r}")
        stars = tag.get("explosions")
        if stars is None:
            return cls(int(flight) & 0xFF)
        if not isinstance(stars, TagList) or len(stars) == 0:
            raise NBTError("a rocket's 'explosions' read here is a list of its "
                           "stars, left out where there are none")
        return cls(int(flight) & 0xFF, tuple(Star.read(star) for star in stars))


def _rebuilt_fireworks(flight, stars) -> Fireworks:
    """Fireworks rebuilt through its constructor, which is how one
    unpickles."""
    return Fireworks(flight, stars)


# --------------------------------------------------------------------------
# Contents
# --------------------------------------------------------------------------


def _held_kind(name) -> str:
    """The kind ``name`` -- a kind of :data:`KINDS`, or a block holding one
    -- names, or the refusal of it."""
    whole = _whole(name, "a block or a block entity type")
    if whole in KINDS:
        return whole
    kind = kind_of(whole)
    if kind is None:
        raise NBTError(f"{whole} holds no block entity")
    if kind not in KINDS:
        raise NBTError(f"{whole} holds a {kind} block entity, which no contents "
                       f"case reads from the game, so nothing here writes it: "
                       f"add it to contents.KINDS and rerun "
                       f"tools/probe_contents.py")
    return kind


def _container_kind(name) -> str:
    """The kind of :data:`CONTAINERS` ``name`` -- such a kind, or a block
    holding one -- names, or the refusal of it."""
    whole = _whole(name, "a container")
    kind = whole if whole in KINDS else _held_kind(whole)
    if kind in CONTAINERS:
        return kind
    if kind == _LECTERN:
        raise NBTError(f"{noun(kind)} holds a book, which Contents.lectern "
                       f"writes")
    if kind in _HOLDS_UNLAID:
        raise NBTError(f"{noun(kind)} holds items, and no contents case lays "
                       f"any in one, so nothing here writes them")
    raise NBTError(f"{noun(kind)} holds no items")


def _made_contents(kind: str, items: tuple, fields: dict) -> "Contents":
    """A typed value of ``kind``: ``items`` laid, ``fields`` the intent
    besides them, each differing from the game's own."""
    value = object.__new__(Contents)
    set_ = object.__setattr__
    set_(value, "kind", kind)
    set_(value, "_items", items)
    set_(value, "_fields", tuple(sorted(fields.items())))
    set_(value, "_raw", None)
    set_(value, "_raw_version", None)
    set_(value, "_key", ("typed", kind, to_snbt(value.intent())))
    return value


def _raw_contents(kind: str, stored: TagCompound, data_version) -> "Contents":
    """A block entity kept as ``stored`` at ``data_version``: what no case
    here reads."""
    value = object.__new__(Contents)
    set_ = object.__setattr__
    stored = _copied(stored)
    set_(value, "kind", kind)
    set_(value, "_items", ())
    set_(value, "_fields", ())
    set_(value, "_raw", stored)
    set_(value, "_raw_version", data_version)
    set_(value, "_key", ("raw", kind, to_snbt(stored), data_version))
    return value


def _burn_kept(found, template) -> bool:
    """Whether ``found``, a key of :data:`_BURN_RECORD` as stored, is of the
    type the game's own empty block entity holds there (``template``): the
    same tag type, and for ``RecipesUsed`` a compound whose every count is
    an int, as the game saves each."""
    if type(found) is not type(template):
        return False
    if isinstance(found, TagCompound):
        return all(type(count) is TagInt for count in found.values())
    return True


def _hive_kept(key: str, found) -> bool:
    """Whether ``found``, the ``key`` of :data:`_HIVE_RECORD` a hive
    stores, is of the type the game saves there: for ``bees`` a list of
    compounds, an empty one among them, and for ``flower_pos`` an int array
    of three."""
    if key == "bees":
        return isinstance(found, TagList) and all(
            isinstance(bee, TagCompound) for bee in found)
    return isinstance(found, TagIntArray) and len(found) == 3


def _typed_contents(stored: TagCompound, kind: str, data_version: int,
                    facts) -> "Contents | None":
    """The typed value ``stored`` holds at ``data_version``, or None where
    the game's own empty block entity overlaid with that value's intent is
    not ``stored`` exactly, but for what a furnace keeps of what it has
    burned (:data:`_BURN_RECORD`) and a hive of its bees
    (:data:`_HIVE_RECORD`), each taken as stored where it is of its type
    and never compared."""
    if kind not in KINDS or data_version not in facts.PROBED_VERSIONS:
        return None
    if kind == _DISPENSER:
        stored = _unworn(stored)
    keys = _INTENT_KEYS[kind]
    try:
        if kind == _LECTERN and "Book" in stored:
            page = stored.get("Page")
            if not isinstance(page, TagInt):
                return None
            made = Contents.lectern(Book.read(stored["Book"]), int(page))
            written = made.nbt(data_version, facts=facts)
            return made if to_snbt(written) == to_snbt(stored) else None
        items = (_read_items(stored["Items"])
                 if "Items" in keys and "Items" in stored else {})
        fields = {}
        for key in ("TransferCooldown", "OutputSignal"):
            if key in keys and key in stored:
                if not isinstance(stored[key], TagInt):
                    return None
                fields[key] = int(stored[key])
        if kind == _HOPPER:
            made = Contents.hopper(items, cooldown=fields.get("TransferCooldown"))
        elif kind in CONTAINERS:
            made = Contents.container(kind, items)
        elif kind == _COMPARATOR:
            made = Contents.comparator(fields.get("OutputSignal", 0))
        else:
            made = Contents.empty(kind)
        written = made.nbt(data_version, facts=facts)
    except NBTError:
        return None
    if kind in _FURNACES:
        for key in _BURN_RECORD:
            if key in written and key in stored and _burn_kept(stored[key],
                                                               written[key]):
                written[key] = stored[key]
    if kind == _HIVE:
        for key in _HIVE_RECORD:
            if key in stored and _hive_kept(key, stored[key]):
                written[key] = stored[key]
    return made if to_snbt(written) == to_snbt(stored) else None


def _unworn(stored: TagCompound) -> TagCompound:
    """``stored``, a dispenser's block entity, with the wear of each tool it
    wears as it works (:data:`_DISPENSER_WEARS`) set aside: a stack of one
    whose ``components`` hold ``minecraft:damage`` alone, an int from 1 to
    one under the tool's uses, given back without them. Anything else is
    left as stored, to read typed or raw as it reads."""
    items = stored.get("Items")
    if not isinstance(items, TagList):
        return stored
    entries = []
    changed = False
    for entry in items:
        if isinstance(entry, TagCompound):
            uses = _DISPENSER_WEARS.get(str(entry.get("id", "")))
            components = entry.get("components")
            if (uses is not None and isinstance(components, TagCompound)
                    and list(components) == [_DAMAGE]
                    and type(components[_DAMAGE]) is TagInt
                    and 1 <= int(components[_DAMAGE]) < uses):
                entry = TagCompound((key, value) for key, value
                                    in entry.items() if key != "components")
                changed = True
        entries.append(entry)
    if not changed:
        return stored
    return TagCompound((key, TagList(entries) if key == "Items" else value)
                       for key, value in stored.items())


class Contents:
    """What one block entity holds: ``Contents.hopper([Stack("iron_ingot",
    64)], cooldown=0)``, ``Contents.comparator(5)``,
    ``Contents.empty("minecraft:bell")``.

    Its ``kind`` is a block entity type of :data:`KINDS`; a container's
    ``items`` are ``((slot, Stack), ...)`` in slot order; a hopper's
    ``cooldown`` is its ``TransferCooldown`` (None at the game's own -1),
    a comparator's ``output`` its ``OutputSignal``, and a lectern's
    ``book`` and ``page`` the :class:`Book` it holds and the page it is
    open at. What the value
    writes beyond the game's own empty block entity is its
    :meth:`intent`; a value read back that no case here reads is
    :attr:`raw`, kept as stored.

    ``items`` is a list or tuple of :class:`Stack` or None (slots 0, 1,
    ...) or a mapping ``{slot: Stack}``. A hopper written at
    ``cooldown=0`` holds what every idle hopper holds once the game has
    ticked it (``HopperBlockEntity.pushItemsTick``, javap, 26.3), while
    ``Contents.hopper()`` is the game's fresh one.

    Immutable and hashable: two typed values are equal when their kind and
    canonical text are, two raw ones when their kind, stored text and
    DataVersion are. A copy is the value itself. A pickle rebuilds a typed
    value through its constructor, and a raw one from the binary NBT of
    what it stored, so every tag comes back as it was read, a NaN, an empty
    list's element type and an array among them; pickling a raw value that
    holds what no NBT file can (a list of mixed types, a number past its
    tag's range) is refused, naming it.

    Refused (``NBTError`` unless said): items that are no Stack values, or
    a slot that is no whole number (``TypeError``); a slot past the
    container, or more stacks than slots; bottles that are no list or tuple
    (``TypeError``), or more than three of them; a name holding no block
    entity, or one whose kind no contents case reads; a container of a kind
    that holds no items, or whose items no contents case lays; a furnace of
    another kind; a comparator's output outside 0..15; a hopper's cooldown
    that is no whole number of ticks.
    """

    __slots__ = ("kind", "_items", "_fields", "_raw", "_raw_version", "_key")

    def __init__(self, *args, **kwargs):
        raise TypeError("contents are made by what they hold: Contents.empty, "
                        "Contents.container, Contents.hopper, Contents.chest, "
                        "Contents.trapped_chest, Contents.barrel, "
                        "Contents.dropper, Contents.dispenser, "
                        "Contents.furnace, Contents.brewing_stand, "
                        "Contents.comparator or Contents.lectern, and read "
                        "back by Contents.read")

    def __setattr__(self, name, value):
        raise AttributeError("a Contents is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Contents is immutable")

    def __copy__(self) -> "Contents":
        return self

    def __deepcopy__(self, memo) -> "Contents":
        return self

    def __reduce__(self):
        if self._raw is not None:
            return _rebuilt_raw_contents, (self.kind, encode(self._raw),
                                           self._raw_version)
        return _rebuilt_contents, (self.kind, self._items, self._fields)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Contents):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Contents, self._key))

    def __repr__(self) -> str:
        kind = self.kind
        if self._raw is not None:
            return (f"<Contents read as stored at DataVersion "
                    f"{self._raw_version}: {to_snbt(self._raw)}>")
        items = dict(self._items)
        if kind == _HOPPER:
            shown = [f"items={_items_repr(self._items)}"] if items else []
            if self.cooldown is not None:
                shown.append(f"cooldown={self.cooldown}")
            return f"Contents.hopper({', '.join(shown)})"
        if kind == _COMPARATOR:
            return (f"Contents.comparator({self.output})" if self.output
                    else "Contents.comparator()")
        if kind in _FURNACES:
            shown = [f"{role}={items[slot]!r}" for slot, role
                     in enumerate(("input", "fuel", "output")) if slot in items]
            if kind != "minecraft:furnace":
                shown.append(f"kind={kind!r}")
            return f"Contents.furnace({', '.join(shown)})"
        if kind == _BREWING_STAND:
            bottles = [items.get(slot) for slot in range(3)]
            while bottles and bottles[-1] is None:
                bottles.pop()
            shown = [f"bottles={tuple(bottles)!r}"] if bottles else []
            if 3 in items:
                shown.append(f"ingredient={items[3]!r}")
            if 4 in items:
                shown.append(f"fuel={items[4]!r}")
            return f"Contents.brewing_stand({', '.join(shown)})"
        if kind in _NAMED:
            shown = f"items={_items_repr(self._items)}" if items else ""
            return f"Contents.{_NAMED[kind]}({shown})"
        if self.book is not None:
            return f"Contents.lectern({self.book!r}, page={self.page})"
        return f"Contents.empty({kind!r})"

    # -- the constructors ----------------------------------------------------

    @classmethod
    def empty(cls, name) -> "Contents":
        """The empty block entity of ``name``, a kind of :data:`KINDS` or a
        block holding one (a bare name minecraft's): the game's own, with no
        intent. A copper chest's is a chest's.

        Refused: a name holding no block entity, and a block whose kind no
        contents case reads, naming the probe to rerun."""
        return _made_contents(_held_kind(name), (), {})

    @classmethod
    def container(cls, kind, items=()) -> "Contents":
        """A container of ``kind`` -- one of :data:`CONTAINERS`, or a block
        holding one -- with ``items`` laid in its slots."""
        kind = _container_kind(kind)
        return _made_contents(kind, _laid(_entries(items), _SLOTS[kind],
                                          noun(kind)), {})

    @classmethod
    def hopper(cls, items=(), *, cooldown=None) -> "Contents":
        """A hopper holding ``items``, its ``TransferCooldown`` ``cooldown``
        game ticks, None (or -1) for the game's own -1. A machine's hopper
        is written at 0, what an idle hopper holds once the game has ticked
        it."""
        if cooldown is not None and (
                isinstance(cooldown, bool) or not isinstance(cooldown, int)
                or not _INT32[0] <= cooldown <= _INT32[1]):
            raise NBTError(f"a hopper's cooldown is a whole number of game "
                           f"ticks, not {cooldown!r}")
        laid = _laid(_entries(items), _SLOTS[_HOPPER], noun(_HOPPER))
        fields = ({} if cooldown is None or cooldown == _DEFAULTS["TransferCooldown"]
                  else {"TransferCooldown": int(cooldown)})
        return _made_contents(_HOPPER, laid, fields)

    @classmethod
    def chest(cls, items=()) -> "Contents":
        """A chest holding ``items``."""
        return cls.container("minecraft:chest", items)

    @classmethod
    def trapped_chest(cls, items=()) -> "Contents":
        """A trapped chest holding ``items``."""
        return cls.container("minecraft:trapped_chest", items)

    @classmethod
    def barrel(cls, items=()) -> "Contents":
        """A barrel holding ``items``."""
        return cls.container("minecraft:barrel", items)

    @classmethod
    def dropper(cls, items=()) -> "Contents":
        """A dropper holding ``items``."""
        return cls.container("minecraft:dropper", items)

    @classmethod
    def dispenser(cls, items=()) -> "Contents":
        """A dispenser holding ``items``."""
        return cls.container("minecraft:dispenser", items)

    @classmethod
    def furnace(cls, *, input=None, fuel=None, output=None,
                kind="minecraft:furnace") -> "Contents":
        """A furnace, smoker or blast furnace (``kind``) holding ``input``
        in slot 0, ``fuel`` in slot 1 and ``output`` in slot 2, each a
        :class:`Stack` or None."""
        whole = _whole(kind, "a furnace's kind") if isinstance(kind, str) else None
        if whole not in _FURNACES:
            raise NBTError(f"a furnace's kind is minecraft:furnace, "
                           f"minecraft:smoker or minecraft:blast_furnace, not "
                           f"{kind!r}")
        laid = _laid(_entries([input, fuel, output]), _SLOTS[whole], noun(whole))
        return _made_contents(whole, laid, {})

    @classmethod
    def brewing_stand(cls, *, bottles=(), ingredient=None, fuel=None) -> "Contents":
        """A brewing stand holding up to three ``bottles`` in slots 0 to 2
        (a list or tuple of :class:`Stack` or None), its ``ingredient`` in
        slot 3 and its ``fuel`` in slot 4."""
        if not isinstance(bottles, (list, tuple)):
            raise TypeError(f"bottles are a list or tuple of up to three Stack "
                            f"values or None, not {bottles!r}")
        if len(bottles) > 3:
            raise NBTError(f"a brewing stand holds three bottles, not "
                           f"{len(bottles)}")
        given = list(bottles) + [None] * (3 - len(bottles)) + [ingredient, fuel]
        laid = _laid(_entries(given), _SLOTS[_BREWING_STAND], noun(_BREWING_STAND))
        return _made_contents(_BREWING_STAND, laid, {})

    @classmethod
    def comparator(cls, output=0) -> "Contents":
        """A comparator whose block entity holds ``output``, the signal it
        gives, 0 to 15."""
        if isinstance(output, bool) or not isinstance(output, int) \
                or not 0 <= output <= 15:
            raise NBTError(f"a comparator outputs 0..15, not {output!r}")
        return _made_contents(_COMPARATOR, (),
                              {"OutputSignal": int(output)} if output else {})

    @classmethod
    def lectern(cls, book, page=0) -> "Contents":
        """A lectern holding ``book``, a :class:`Book`, open at ``page``,
        counted from 0 to one under its pages: ``Book`` and ``Page`` as the
        game saves them (``LecternBlockEntity.saveAdditional``, javap,
        26.3). ``Contents.empty("minecraft:lectern")`` is the lectern with
        no book. Its block's ``has_book`` is the part's to hold to it.

        Refused: a book that is no :class:`Book`, a page that is no whole
        number (``TypeError``); a page below 0 or past the book, which the
        game would move as it loads the lectern (``Page`` clamped to the
        book, ``loadAdditional``), so that what stood would not be what was
        written."""
        if not isinstance(book, Book):
            raise TypeError(f"a lectern holds a Book, as Book(15, title=\"Key\"), "
                            f"not {book!r}")
        if isinstance(page, bool) or not isinstance(page, int):
            raise TypeError(f"a lectern's page is a whole number, not {page!r}")
        if not 0 <= page < book.pages:
            raise NBTError(_past_book(page, book.pages))
        return _made_contents(_LECTERN, (), {"Book": book, "Page": int(page)})

    # -- what it holds -------------------------------------------------------

    @property
    def items(self) -> tuple:
        """``((slot, Stack), ...)`` in slot order; ``()`` for a raw value."""
        return self._items

    @property
    def slots(self) -> int | None:
        """How many slots its kind has; None for a kind that is no
        container, and for a raw value's kind outside :data:`KINDS`."""
        return _SLOTS.get(self.kind)

    @property
    def cooldown(self) -> int | None:
        """A hopper's ``TransferCooldown``; None at the game's own -1, for
        any other kind and for a raw value."""
        if self.kind != _HOPPER or self._raw is not None:
            return None
        return dict(self._fields).get("TransferCooldown")

    @property
    def output(self) -> int | None:
        """A comparator's ``OutputSignal``; None for any other kind and for
        a raw value."""
        if self.kind != _COMPARATOR or self._raw is not None:
            return None
        return dict(self._fields).get("OutputSignal", 0)

    @property
    def book(self) -> Book | None:
        """The :class:`Book` a lectern holds; None for a lectern with no
        book, for any other kind and for a raw value."""
        if self.kind != _LECTERN or self._raw is not None:
            return None
        return dict(self._fields).get("Book")

    @property
    def page(self) -> int | None:
        """The page a lectern's book is open at, from 0; None where
        :attr:`book` is."""
        if self.book is None:
            return None
        return dict(self._fields)["Page"]

    @property
    def raw(self) -> bool:
        """Whether this is a block entity read back as stored, which no
        case here reads."""
        return self._raw is not None

    def count(self, item=None) -> int:
        """How many items it holds, of ``item`` (an id, a bare name
        minecraft's, held by the item checks) or of every item. Refused for
        a raw value, whose stacks are not read: an uncounted container is
        not an empty one."""
        if self._raw is not None:
            raise NBTError(f"a {self.kind} block entity as stored at "
                           f"DataVersion {self._raw_version} is read by no "
                           f"case here, so what it holds is not counted")
        if item is None:
            return sum(stack.count for _, stack in self._items)
        whole = _checked(item, "item")
        return sum(stack.count for _, stack in self._items if stack.item == whole)

    def intent(self) -> TagCompound:
        """What it writes beyond the game's own empty block entity: each
        intent key whose value differs from the game's own, keys in the
        order ``to_snbt`` writes them, ``Items`` a list of ``{Slot, ...}``
        in slot order. A raw value's is what it stored, less its ``id``."""
        if self._raw is not None:
            return _compound((key, _copied(value)) for key, value
                             in self._raw.items() if key != "id")
        if self.kind == _LECTERN:
            book = self.book
            return _compound([] if book is None else [
                ("Book", book._tag()), ("Page", TagInt(self.page))])
        pairs = [(key, TagInt(value)) for key, value in self._fields]
        if self._items:
            pairs.append(("Items", _items_tag(self._items)))
        return _compound(pairs)

    def tag(self) -> TagCompound:
        """``{id: kind}`` laid with :meth:`intent`: the block entity a plan
        carries before a DataVersion renders it, which the static model
        reads as the game reads a block entity holding only those keys. A
        raw value's is what it stored, less its position."""
        if self._raw is not None:
            return _copied(self._raw)
        return _compound([("id", TagString(self.kind)), *self.intent().items()])

    def canonical(self) -> str:
        """The intent as SNBT, the same at every DataVersion: ``{}`` for an
        empty value, ``{OutputSignal:5}`` for a comparator. A raw value's is
        ``raw `` and what it stored."""
        text = self._key[2]
        return f"raw {text}" if self._raw is not None else text

    def describe(self) -> str:
        """In words: ``"64 iron_ingot in slot 0, cooldown 0"``, ``"empty"``,
        ``"output 5"``."""
        if self._raw is not None:
            return (f"a {self.kind} block entity as stored at DataVersion "
                    f"{self._raw_version}, which no case here reads")
        if self.kind == _COMPARATOR:
            return f"output {self.output}"
        if self.book is not None:
            return f"{self.book.describe()}, at page {self.page}"
        text = ", ".join(f"{stack.describe()} in slot {slot}"
                         for slot, stack in self._items) or "empty"
        if self.cooldown is not None:
            text += f", cooldown {self.cooldown}"
        return text

    def missing(self, data_version) -> tuple:
        """The item checks' refusal of each id the value names that the
        game of ``data_version`` lacks -- its kind, each stack's item in
        slot order, each component -- as text, each once; ``()`` where
        none. A DataVersion the item registry was not read at is their
        plain ``Refused``, raised."""
        return _missing(self._names(), data_version)

    def _names(self) -> list:
        """The ``(id, kind)`` pairs the value names: its kind, each stack's
        item in slot order, each component, and a lectern's book's item and
        component."""
        names = [(self.kind, "block_entity")]
        if self._raw is None:
            names += _held(self._items)
            if self.book is not None:
                names += [(self.book.item, "item"), (self.book.component, "component")]
        return names

    def nbt(self, data_version, *, facts=None) -> TagCompound:
        """The block entity as the game stores it at ``data_version``, less
        the position a paste supplies (``x``, ``y``, ``z``,
        ``keepPacked``): the game's own empty block entity of its kind at
        that version, each intent key laid over it, keys in the order
        ``to_snbt`` writes them. A raw value gives back what it stored, at
        its own DataVersion alone.

        Refused (``Refused``): a DataVersion no block entity was read from
        the game at; an id that version's game lacks (the item checks'
        words); a component the contents table has not read -- a book's, a
        rocket's -- which a value holding it waits on the probe for; a raw
        value at any DataVersion but its own."""
        if self._raw is not None:
            if data_version != self._raw_version:
                raise _refused(
                    f"a {self.kind} block entity read at DataVersion "
                    f"{self._raw_version} is stored only at that DataVersion: "
                    f"nothing here converts one")
            return _copied(self._raw)
        facts = _facts(facts)
        what = noun(self.kind)
        if data_version not in facts.PROBED_VERSIONS:
            raise _refused(f"{what} cannot be stored at DataVersion "
                           f"{data_version}: "
                           f"{version_fault(data_version, what, facts=facts)}")
        for name, kind in self._names():
            _checked(name, kind, data_version)
        if self.book is not None and self.book.component not in getattr(
                facts, "COMPONENTS", ()):
            raise _refused(f"{what} holding {self.book.describe()} cannot be "
                           f"stored at DataVersion {data_version}: what "
                           f"{self.book.component} holds has not been read from "
                           f"the game yet (tools/probe_contents.py reads it)")
        unread = _unread_component((stack for _, stack in self._items), facts)
        if unread is not None:
            raise _unread_refusal(what, data_version, unread)
        written = facts.empty(self.kind, data_version)
        if written is None:
            raise _refused(f"{what} cannot be stored at DataVersion "
                           f"{data_version}: no {self.kind} block entity was "
                           f"read from the game at DataVersion {data_version}")
        written.update(self.intent())
        return _compound(written.items())

    def signal(self) -> int | None:
        """What a comparator reads of it, by the game's arithmetic
        (:func:`container_signal`): a container's fill; 0 for an empty
        crafter or chiseled bookshelf; for a lectern holding a book, its
        page by the game's float32 arithmetic (``floor(14 f) + 1``, ``f``
        the page over one under the pages; a 15-page book reads page ``p``
        as ``p + 1``), which its block gives only where its state is
        ``has_book=true``; None for a kind no comparator reads that way -- a
        comparator, a lectern with no book (whose block reads ``has_book``
        first), a bell, a daylight detector, a beehive, a head -- and for a
        raw value. A chest's is one block's: a double chest is the world's
        to pair."""
        if self._raw is not None:
            return None
        if self.book is not None:
            return _lectern_signal(self.page, self.book.pages)
        if self.kind in CONTAINERS:
            return container_signal(self._items, _SLOTS[self.kind])
        if self.kind in _READ_EMPTY:
            return 0
        return None

    @classmethod
    def read(cls, tag, data_version, *, facts=None) -> "Contents":
        """The value a stored block entity holds at ``data_version``, its
        position (``x``, ``y``, ``z``, ``keepPacked``) set aside: typed
        where its kind is one of :data:`KINDS`, the DataVersion was read
        from the game, and the game's own empty block entity overlaid with
        what it holds is the tag exactly; otherwise raw, kept as stored with
        its DataVersion -- never refused, so a world's jukebox inside a box
        is kept rather than dropped.

        But for what a furnace, a smoker or a blast furnace keeps of what
        it has burned, which it sets as it works and nothing it does at
        rest sets back: the burn time of the fuel it last lit, the speed
        that fuel gives it, the cook time of the item in its input slot and
        the recipes it has used (``lit_total_time``, ``speed_multiplier``,
        ``cooking_total_time``, ``RecipesUsed``;
        ``AbstractFurnaceBlockEntity``, javap, 26.3 and 26.2).
        Each is play state, held to the type the game's own empty block
        entity holds there at the DataVersion and not compared, so a
        furnace the game has played and left at rest reads as what it
        holds. What it has left to count down is compared: one still
        burning or cooking reads raw.

        And but for the wear of a tool a dispenser wears as it works, which
        its work sets and nothing sets back: shears it has sheared with
        carry ``minecraft:damage`` (``ShearDispenseBehavior``, javap,
        26.4.1), which reads as play, never compared, so a shear station's
        dispenser holding a worn pair reads as holding the shears it was
        laid with (:data:`_DISPENSER_WEARS`). The same stack anywhere else,
        or carrying anything beside its damage, reads raw.

        And but for the bees of a beehive or a bee nest, which come and go
        as they work: those at home and the flower they last fed at
        (``bees``, ``flower_pos``; ``BeehiveBlockEntity``, javap, 26.4.1).
        Each is play state, held to its type and not compared, so a hive
        bees live in reads as the empty hive it was laid as, equal to it,
        and writes back that empty hive, never the bees: whoever keeps a
        hive that stands leaves its block entity alone. A hive storing
        anything else reads raw, its bees kept with the rest.

        Refused: a tag that is no compound, or that names no type in
        ``id``; a DataVersion that is no whole number (``TypeError``)."""
        data_version = _data_version(data_version)
        if not isinstance(tag, TagCompound):
            raise NBTError(f"a block entity is a compound, not "
                           f"{type(tag).__name__}")
        kind = tag.get("id")
        if not isinstance(kind, str) or not kind:
            raise NBTError("a block entity names its type in 'id', and this "
                           "one names none")
        stored = TagCompound((key, value) for key, value in tag.items()
                             if key not in _POSITION)
        made = _typed_contents(stored, str(kind), data_version, _facts(facts))
        if made is not None:
            return made
        return _raw_contents(str(kind), stored, data_version)


def _rebuilt_contents(kind, items, fields) -> Contents:
    """A typed value rebuilt through its constructor, which is how one
    unpickles."""
    items, fields = dict(items), dict(fields)
    if kind == _HOPPER:
        return Contents.hopper(items, cooldown=fields.get("TransferCooldown"))
    if kind == _COMPARATOR:
        return Contents.comparator(fields.get("OutputSignal", 0))
    if kind in CONTAINERS:
        return Contents.container(kind, items)
    if kind == _LECTERN and "Book" in fields:
        return Contents.lectern(fields["Book"], fields["Page"])
    return Contents.empty(kind)


def _rebuilt_raw_contents(kind, data, data_version) -> Contents:
    """A raw value rebuilt from the binary NBT of what it stored, which
    gives back every tag as it was read: SNBT text would turn a NaN into a
    string and lose an empty list's element type."""
    return _raw_contents(kind, decode(data)[1], data_version)


# --------------------------------------------------------------------------
# Occupant and Placed
# --------------------------------------------------------------------------


def _hung_on(on) -> str:
    """``on`` if it is a side a frame hangs on, else the refusal of it."""
    if not isinstance(on, str) or on not in FACINGS:
        raise NBTError(f"an item frame hangs on a side of its cell: on= is one "
                       f"of {', '.join(FACINGS)}, not {on!r}")
    return str(on)


def _painting_on(on) -> str:
    """``on`` if it is a side a painting hangs on, else the refusal of it."""
    if not isinstance(on, str) or on not in _PAINTING_SIDES:
        raise NBTError(f"a painting hangs on a side of its cell the compass "
                       f"names: on= is one of {', '.join(_PAINTING_SIDES)}, "
                       f"not {on!r}")
    return str(on)


def _painting_variant(variant) -> str:
    """``variant`` as one of :data:`PAINTING_VARIANTS`, a bare name taken as
    minecraft's, else the refusal of it."""
    if not isinstance(variant, str):
        raise TypeError(f"a painting's variant is named by its id, not "
                        f"{variant!r}")
    whole = variant if ":" in variant else f"{_NAMESPACE}:{variant}"
    if whole not in PAINTING_VARIANTS:
        raise NBTError(
            f"a painting here is one block square: its variant is one of "
            f"{', '.join(PAINTING_VARIANTS)}, not {variant!r} -- a structure "
            f"places a painting with an even side a block off its "
            f"block_pos, which the game's bench places by, and no other "
            f"variant has been run")
    return whole


def _villager_kind(villager_type) -> str:
    """``villager_type`` as one of the types a villager is, by id, a bare
    name taken as minecraft's, else the refusal of it."""
    if not isinstance(villager_type, str):
        raise TypeError(f"a villager's type is named by its id, not "
                        f"{villager_type!r}")
    whole = (villager_type if ":" in villager_type
             else f"{_NAMESPACE}:{villager_type}")
    if whole not in _VILLAGER_KINDS:
        raise NBTError(
            f"a villager's type is one of {', '.join(_VILLAGER_KINDS)}, not "
            f"{villager_type!r} -- the game reads a type it lacks as plains, "
            f"and says nothing")
    return whole


def _age_of(age, what: str) -> int:
    """``age`` as an animal's ``Age``: a whole number, each a 32-bit int --
    below 0 a baby that many ticks from grown, 0 grown, and above 0 a
    parent that many ticks from breeding again (``AgeableMob``, javap
    26.4.1) -- else the refusal of it."""
    if isinstance(age, bool) or not isinstance(age, int):
        raise TypeError(f"{what}'s age is a whole number of ticks, not {age!r}")
    if not _INT32[0] <= age <= _INT32[1]:
        raise NBTError(f"{what}'s age is a 32-bit int, as the game saves Age, "
                       f"not {age}")
    return int(age)


def _lays_in_of(lays_in) -> int:
    """``lays_in`` as a chicken's ``EggLayTime``: the ticks until it lays, a
    whole number from 1 to the most a 32-bit int holds, else the refusal of
    it. The game draws it from 6000 to 11999 (:data:`_LAY_DRAW`)."""
    if isinstance(lays_in, bool) or not isinstance(lays_in, int):
        raise TypeError(f"a chicken lays in a whole number of ticks, not {lays_in!r}")
    if not 1 <= lays_in <= _INT32[1]:
        raise NBTError(f"a chicken lays in 1 tick or more, a 32-bit int, as the "
                       f"game saves EggLayTime, not {lays_in} -- the game draws it "
                       f"from {_LAY_DRAW[0]} to {_LAY_DRAW[1]}")
    return int(lays_in)


def _animal_variant(variant, what: str) -> str:
    """``variant`` as one of :data:`ANIMAL_VARIANTS`, a bare name taken as
    minecraft's, else the refusal of it."""
    if not isinstance(variant, str):
        raise TypeError(f"{what}'s variant is named by its id, not {variant!r}")
    whole = variant if ":" in variant else f"{_NAMESPACE}:{variant}"
    if whole not in ANIMAL_VARIANTS:
        raise NBTError(f"{what}'s variant is one of {', '.join(ANIMAL_VARIANTS)}, "
                       f"not {variant!r}")
    return whole


def _sheep_color(color) -> str:
    """``color`` as one of :data:`SHEEP_COLORS`, by the dye's name, else the
    refusal of it."""
    if not isinstance(color, str):
        raise TypeError(f"a sheep's color is named by its dye, not {color!r}")
    if color not in SHEEP_COLORS:
        raise NBTError(f"a sheep's color is one of {', '.join(SHEEP_COLORS)}, by "
                       f"the dye's name, not {color!r}")
    return str(color)


def _rail_flag(on_rail, occupant) -> bool:
    """``on_rail`` if it is a bool that ``occupant`` takes: true only for a
    minecart; a raw occupant takes either, keeping its own placement."""
    if not isinstance(on_rail, bool):
        raise TypeError(f"on_rail is True or False, not {on_rail!r}")
    if on_rail and occupant._raw is None and occupant.kind not in _CART_WORD:
        raise NBTError(f"only a minecart stands on a rail: on_rail= is for a "
                       f"minecart, not {noun(occupant.kind)}")
    return on_rail


def _hung_side(on: str) -> str:
    """The block a frame hung on its cell's ``on`` side hangs on, in words:
    ``the block below it`` or ``above it`` for ``down`` and ``up``, and
    ``the block to its north`` for a side of the compass."""
    if on == "down":
        return "the block below it"
    if on == "up":
        return "the block above it"
    return f"the block to its {on}"


def _made_occupant(kind: str, *, on=None, item=None, rotation=0, fixed=False,
                   invisible=False, items=(), enabled=None,
                   variant=None, villager_type=None, mob=None) -> "Occupant":
    """A typed occupant of ``kind``: an animal's ``mob`` its ``(age,
    lays_in, variant, color, sheared)``, None where its kind holds none."""
    value = object.__new__(Occupant)
    set_ = object.__setattr__
    for slot, given in (("kind", kind), ("_on", on), ("_item", item),
                        ("_rotation", rotation), ("_fixed", fixed),
                        ("_invisible", invisible), ("_items", items),
                        ("_enabled", enabled), ("_variant", variant),
                        ("_type", villager_type), ("_mob", mob), ("_raw", None),
                        ("_raw_version", None), ("_raw_cell", None)):
        set_(value, slot, given)
    set_(value, "_key", ("typed", kind, on, to_snbt(value.intent())))
    return value


def _stored_uuid(tag: TagCompound):
    """The ``UUID`` an entity holds, as four ints; None where it holds none,
    or one of another shape."""
    stored = tag.get("UUID")
    if isinstance(stored, TagIntArray) and len(stored) == 4:
        return tuple(int(word) for word in stored)
    return None


def _raw_occupant(kind: str, tag: TagCompound, data_version,
                  cell) -> "Occupant":
    """An entity kept as stored at ``data_version``, where it was read: what
    no case here reads. A ``UUID`` of four ints is set aside, since
    :class:`Placed` carries it and a paste gives every entity a fresh one;
    one of any other shape is kept as it was stored."""
    value = object.__new__(Occupant)
    set_ = object.__setattr__
    carried = _stored_uuid(tag) is not None
    stored = TagCompound((key, _copied(given)) for key, given in tag.items()
                         if not (key == "UUID" and carried))
    for slot, given in (("kind", kind), ("_on", None), ("_item", None),
                        ("_rotation", 0), ("_fixed", False),
                        ("_invisible", False), ("_items", ()),
                        ("_enabled", None), ("_variant", None),
                        ("_type", None), ("_mob", None), ("_raw", stored),
                        ("_raw_version", data_version), ("_raw_cell", cell)):
        set_(value, slot, given)
    set_(value, "_key", ("raw", kind, to_snbt(stored), data_version))
    return value


def _anchor(tag: TagCompound, kind: str) -> tuple[int, int, int]:
    """The cell an entity stands at: a frame's or a painting's
    ``block_pos``, otherwise the floor of its ``Pos``; an NBTError where it
    holds neither, or where a floor of its ``Pos`` is past the 32-bit range
    every cell is in."""
    if kind in _HANGING:
        block = tag.get("block_pos")
        if isinstance(block, TagIntArray) and len(block) == 3:
            return int(block[0]), int(block[1]), int(block[2])
    pos = tag.get("Pos")
    if isinstance(pos, TagList) and len(pos) == 3 and all(
            isinstance(axis, (TagDouble, TagFloat)) and math.isfinite(axis)
            for axis in pos):
        x, y, z = (math.floor(axis) for axis in pos)
        if all(_INT32[0] <= value <= _INT32[1] for value in (x, y, z)):
            return x, y, z
    raise NBTError(f"a {kind} entity stands in the cell its 'Pos' falls in, "
                   f"three finite numbers whose floors are 32-bit ints, and "
                   f"this one's 'Pos' is {pos!r}")


def _byte_flag(tag: TagCompound, key: str, default: int):
    """A byte key's value as an int, its default where absent, and None
    where it is no byte."""
    value = tag.get(key, TagByte(default))
    return int(value) if isinstance(value, TagByte) else None


def _angles(value) -> bool:
    """Whether ``value`` is a ``Rotation`` as the game saves one on every
    entity: a list of two floats, the yaw and the pitch."""
    return (isinstance(value, TagList) and len(value) == 2
            and all(isinstance(angle, TagFloat) for angle in value))


def _frame_read(tag: TagCompound, kind: str):
    """The frame a stored entity holds, and the keys whose stored values
    are not compared, or ``(None, ())`` where it is none a value here
    writes. ``Rotation`` is always such a key, since the game sets it from
    ``Facing`` as it loads the frame. ``Pos`` is one too wherever the game
    takes the frame's ``block_pos`` (:func:`_takes_block_pos`), since it
    then sets ``Pos`` from ``block_pos`` and ``Facing``
    (:meth:`Occupant.read` says how). Where it would not take the
    ``block_pos``, ``Pos`` is compared, so such a frame reads raw: what the
    game makes of it is not followed."""
    facing = tag.get("Facing")
    if not (isinstance(facing, TagByte) and 0 <= facing < len(FACINGS)
            and _angles(tag.get("Rotation"))):
        return None, ()
    item = tag.get("Item")
    stack = None if item is None else Stack.read(item)
    turned = _byte_flag(tag, "ItemRotation", 0)
    fixed = _byte_flag(tag, "Fixed", 0)
    invisible = _byte_flag(tag, "Invisible", 0)
    if turned is None or fixed is None or invisible is None:
        return None, ()
    frame = Occupant.item_frame(stack, on=OPPOSITE[FACINGS[int(facing)]],
                                rotation=turned, glow=kind == _GLOW_FRAME,
                                fixed=bool(fixed), invisible=bool(invisible))
    return frame, (("Rotation", "Pos") if _takes_block_pos(tag) else ("Rotation",))


def _painting_read(tag: TagCompound, kind: str):
    """The painting a stored entity holds, and the keys whose stored values
    are not compared, or ``(None, ())`` where it is none a value here
    writes: one whose ``facing`` is a byte 0 to 3 and whose ``variant`` is
    one of :data:`PAINTING_VARIANTS`, with a ``Rotation`` of two floats and
    a ``Motion`` of three doubles. ``Rotation`` and ``Motion`` are never
    compared: the game sets the yaw from ``facing`` as it loads a painting
    (``HangingEntity.setDirection``), and a painting is no entity that
    moves, so what it stores of either is play. ``Pos`` is not compared
    wherever the game takes the painting's ``block_pos``
    (:func:`_takes_block_pos`), since it then sets ``Pos`` from
    ``block_pos`` and ``facing`` (``Painting.readAdditionalSaveData``,
    through ``setDirection`` and ``recalculateBoundingBox``, javap, 26.3);
    elsewhere it is, so such a painting reads raw."""
    facing, variant = tag.get("facing"), tag.get("variant")
    motion = tag.get("Motion")
    if not (isinstance(facing, TagByte) and 0 <= facing < len(_FACING_2D)
            and isinstance(variant, TagString)
            and str(variant) in PAINTING_VARIANTS
            and _angles(tag.get("Rotation"))
            and isinstance(motion, TagList) and len(motion) == 3
            and all(isinstance(axis, TagDouble) for axis in motion)):
        return None, ()
    painting = Occupant.painting(str(variant),
                                 on=OPPOSITE[_FACING_2D[int(facing)]])
    return painting, (("Rotation", "Motion", "Pos") if _takes_block_pos(tag)
                      else ("Rotation", "Motion"))


def _takes_block_pos(tag: TagCompound) -> bool:
    """Whether the game takes a stored frame's or painting's ``block_pos``
    as it loads it: ``block_pos`` three ints, ``Pos`` three finite
    doubles, and the squared distance between ``block_pos`` and the cell the clamped
    ``Pos`` falls in under 256.

    ``Entity.load`` reads ``Pos``, clamps it -- x and z to
    +/-3.0000512E7, y to +/-2.0E7, each by ``Mth.clamp`` -- and sets it
    raw; ``BlockAttachedEntity.readAdditionalSaveData`` then takes
    ``block_pos`` only where ``blockPos.closerThan(blockPosition(),
    16.0)``, which is ``Vec3i.distSqr`` under ``Mth.square(16.0)``, and
    otherwise logs ``Block-attached entity at invalid position`` and
    returns without taking it; ``ItemFrame.readAdditionalSaveData`` then
    calls ``setDirection``, whose ``recalculateBoundingBox`` sets ``Pos``
    from the frame's cell and facing (javap, 26.3). What the game makes of
    a frame whose ``block_pos`` it refused is not followed here: this
    answers false of it, so that frame reads raw. So it does of a ``Pos``
    that does not read here -- absent, of floats, of another length, not
    finite."""
    block = tag.get("block_pos")
    pos = tag.get("Pos")
    if not (isinstance(block, TagIntArray) and len(block) == 3
            and isinstance(pos, TagList) and len(pos) == 3
            and all(isinstance(axis, TagDouble) and math.isfinite(axis)
                    for axis in pos)):
        return False
    cell = [math.floor(max(-limit, min(limit, float(axis))))
            for axis, limit in zip(pos, _POS_CLAMP)]
    return sum((int(at) - value) ** 2 for at, value in zip(block, cell)) < 256


# The bounds ``Entity.load`` clamps a stored ``Pos`` to, axis by axis
# (javap, 26.3): every floor of a clamped axis is a 32-bit int.
_POS_CLAMP = (3.0000512e7, 2.0e7, 3.0000512e7)


def _cart_read(tag: TagCompound, kind: str):
    """The cart a stored entity holds, and the keys that are its play
    state, or ``(None, ())`` where it is none a value here writes."""
    motion, pos = tag.get("Motion"), tag.get("Pos")
    if not (isinstance(motion, TagList) and len(motion) == 3
            and all(isinstance(axis, TagDouble) for axis in motion)
            and isinstance(pos, TagList) and len(pos) == 3
            and all(isinstance(axis, TagDouble) for axis in pos)
            and isinstance(tag.get("OnGround"), TagByte)
            and isinstance(tag.get("FlippedRotation"), TagByte)
            and isinstance(tag.get("fall_distance"), TagDouble)
            and _angles(tag.get("Rotation"))):
        return None, ()
    word = _CART_WORD[kind]
    items = _read_items(tag["Items"]) if word != "plain" and "Items" in tag else {}
    enabled = True
    if word == "hopper":
        flag = _byte_flag(tag, "Enabled", 1)
        if flag is None:
            return None, ()
        enabled = bool(flag)
    return Occupant.minecart(word, items, enabled=enabled), (*_PLAY_STATE, "Pos")


def _villager_read(tag: TagCompound, kind: str):
    """The villager a stored entity holds, and the keys that are its play
    (:data:`_VILLAGER_PLAY`), or ``(None, ())`` where it is none a value
    here writes: one whose ``VillagerData`` is a compound naming a type of
    :data:`_VILLAGER_KINDS` as text. Its type is compared, as the villager
    made of it writes it; the rest of its ``VillagerData``, the profession
    and level it has taken, is play with the rest.

    Its age and health are play only as far as the game moves a villager
    written grown and whole: a baby (``Age`` below 0), which no villager
    written at age 0 becomes and which takes no profession, and a dying
    one (``Health`` at 0 or under, or ``DeathTime`` past 0) are other
    villagers, and read raw, as does one whose age, health or death time
    is stored in another type than the game saves it in."""
    for key, kind_of, gone in _VILLAGER_BOUNDS:
        value = tag.get(key)
        if value is None:
            continue
        if type(value) is not kind_of or gone(value):
            return None, ()
    data = tag.get("VillagerData")
    if not isinstance(data, TagCompound):
        return None, ()
    found = data.get("type")
    if not isinstance(found, TagString) or str(found) not in _VILLAGER_KINDS:
        return None, ()
    return Occupant.villager(str(found)), _VILLAGER_PLAY


def _livestock_read(tag: TagCompound, kind: str):
    """The animal a stored entity holds, and the keys that are its play
    (:data:`_LIVESTOCK_PLAY`), or ``(None, ())`` where it is none a value
    here writes: a chicken or a cow whose ``variant`` is one of
    :data:`ANIMAL_VARIANTS` as text, a sheep whose ``Color`` is a byte of
    one of :data:`SHEEP_COLORS`. Its kind, its variant and its color are
    compared, and so is all else its kind's own empty entity holds -- its
    ``CanPickUpLoot``, a chicken's ``IsChickenJockey`` -- as the animal made
    of it writes them; it is made with the age, the wait to lay and the
    wool it stored, each of the type the game saves it in (an ``Age`` and
    an ``EggLayTime`` ints, ``Sheared`` a byte 0 or 1) and the wait 1 or
    more, a grown animal's, the least wait and unshorn where it stored
    none, so it reads as the animal it now is. One dying (``Health`` at 0
    or under, or ``DeathTime`` past 0), or holding any of these otherwise,
    is no animal a value writes, and reads raw. So does one the bench
    spawns with no free will, since the driver stores it ``Invulnerable:1b``
    where its kind's empty entity holds ``0b`` (``seeded/floods.json``'s
    rider): a seeded or standing check finds such an animal by its id
    (``--entity-in``, ``--entity-at``), never as a typed occupant."""
    for key, kind_of, gone in _LIVESTOCK_BOUNDS:
        value = tag.get(key)
        if value is None:
            continue
        if type(value) is not kind_of or gone(value):
            return None, ()
    age = tag.get("Age", TagInt(_GROWN))
    if type(age) is not TagInt:
        return None, ()
    if kind == _SHEEP:
        color, sheared = tag.get("Color"), tag.get("Sheared", TagByte(0))
        if not (type(color) is TagByte and 0 <= int(color) < len(SHEEP_COLORS)
                and type(sheared) is TagByte and int(sheared) in (0, 1)):
            return None, ()
        return (Occupant.sheep(SHEEP_COLORS[int(color)], sheared=bool(int(sheared)),
                               age=int(age)), _LIVESTOCK_PLAY)
    variant = tag.get("variant")
    if not isinstance(variant, TagString) or str(variant) not in ANIMAL_VARIANTS:
        return None, ()
    if kind == _COW:
        return Occupant.cow(age=int(age), variant=str(variant)), _LIVESTOCK_PLAY
    lays_in = tag.get("EggLayTime", TagInt(_LAY_DRAW[0]))
    if type(lays_in) is not TagInt or int(lays_in) < 1:
        return None, ()
    return (Occupant.chicken(age=int(age), lays_in=int(lays_in), variant=str(variant)),
            _LIVESTOCK_PLAY)


def _typed_occupant(tag: TagCompound, kind: str, data_version: int, facts,
                    cell, uuid) -> "Occupant | None":
    """The typed occupant a stored entity holds, or None where what that
    occupant writes at ``cell`` is not the tag, but for the keys its reader
    leaves uncompared (:func:`_frame_read`, :func:`_painting_read`,
    :func:`_cart_read`, :func:`_villager_read`, :func:`_livestock_read`):
    each such key is taken as the occupant writes it, and one it does not
    write -- what a villager gains in play, its offers or its memories -- as
    absent."""
    if kind not in ENTITY_KINDS or data_version not in facts.ENTITY_VERSIONS:
        return None
    reader = (_frame_read if kind in _FRAMES
              else _painting_read if kind == _PAINTING
              else _villager_read if kind == _VILLAGER
              else _livestock_read if kind in LIVESTOCK else _cart_read)
    try:
        made, rewritten = reader(tag, kind)
        if made is None:
            return None
        written = made.nbt(data_version, cell=cell, uuid=uuid, facts=facts)
    except NBTError:
        return None
    seen = TagCompound(tag)
    for key in rewritten:
        if key in written:
            seen[key] = written[key]
        else:
            seen.pop(key, None)
    return made if to_snbt(seen) == to_snbt(written) else None


class Occupant:
    """An item frame, a minecart, a painting, a villager or an animal in a
    cell, by what it is: ``Occupant.item_frame(Stack("iron_ingot"),
    on="north", rotation=3)``, ``Occupant.minecart("hopper",
    [Stack("iron_ingot", 64)])``, ``Occupant.painting("kebab",
    on="south")``, ``Occupant.villager("snow")``,
    ``Occupant.chicken(age=-24000)``, ``Occupant.cow(variant="warm")``,
    ``Occupant.sheep("red", sheared=True)``.

    A frame hangs on the block on its ``on`` side, one of :data:`FACINGS`,
    so it faces ``facing``, the side opposite; it holds one ``item`` or
    none, turned in eighths (``rotation``), and may be ``fixed`` or
    ``invisible``. A painting hangs the same way on a side of the compass,
    showing one ``variant`` of :data:`PAINTING_VARIANTS`, and holds nothing.
    A cart -- ``"plain"``, ``"chest"`` or ``"hopper"`` --
    stands in its cell (``on`` and ``facing`` None, ``hangs`` false); a
    chest or hopper cart holds ``items`` as a container does, and a hopper
    cart may be disabled; it is placed on its cell's floor, or on a rail
    in its cell (``on_rail=``). A villager stands in its cell too, of one
    ``villager_type``, written unemployed and holding nothing. A chicken, a
    cow and a sheep (:data:`LIVESTOCK`) stand in their cell too, each of an
    age, a chicken laying in so many ticks and of a variant, a cow of a
    variant (:data:`ANIMAL_VARIANTS`), and a sheep of a color
    (:data:`SHEEP_COLORS`), shorn or not; nothing lays one in a machine,
    and :meth:`summon` is what a scenario spawns one from. A value read
    back that no case here reads is :attr:`raw`, kept as stored.

    Immutable and hashable: two typed occupants are equal when their kind,
    their ``on`` and their canonical text are, two raw ones when their
    kind, stored text and DataVersion are. A copy is the occupant itself.
    A pickle rebuilds a typed occupant through its constructor, and a raw
    one from the binary NBT of what it stored, every tag as it was read;
    pickling a raw occupant that holds what no NBT file can is refused,
    naming it.

    Refused (``NBTError`` unless said): a frame's item that is no Stack
    (``TypeError``) or holds more than one; a side that is none of
    :data:`FACINGS`, or for a painting none of the compass's; a painting's
    variant that is no id (``TypeError``) or none of
    :data:`PAINTING_VARIANTS`; a rotation outside 0..7; a flag that is no bool
    (``TypeError``); a cart of another kind; items in a plain cart, and a
    cart other than a hopper cart disabled; items as a container refuses
    them; a villager's type that is no id (``TypeError``) or none the game
    gives a villager; an animal's age that is no whole number
    (``TypeError``) or no 32-bit int, a chicken's wait to lay that is no
    whole number (``TypeError``) or under 1, a chicken's or a cow's variant
    that is no id (``TypeError``) or none of :data:`ANIMAL_VARIANTS`, a
    sheep's color that is no text (``TypeError``) or none of
    :data:`SHEEP_COLORS`, and ``sheared`` that is no bool (``TypeError``);
    a cell that is no three 32-bit ints, and a ``uuid`` that is no four;
    ``on_rail`` for anything but a minecart.
    """

    __slots__ = ("kind", "_on", "_item", "_rotation", "_fixed", "_invisible",
                 "_items", "_enabled", "_variant", "_type", "_mob", "_raw",
                 "_raw_version", "_raw_cell", "_key")

    def __init__(self, *args, **kwargs):
        raise TypeError("an occupant is made by what it is: "
                        "Occupant.item_frame, Occupant.minecart, "
                        "Occupant.painting, Occupant.villager, "
                        "Occupant.chicken, Occupant.cow or Occupant.sheep, "
                        "and read back by Occupant.read")

    def __setattr__(self, name, value):
        raise AttributeError("an Occupant is immutable")

    def __delattr__(self, name):
        raise AttributeError("an Occupant is immutable")

    def __copy__(self) -> "Occupant":
        return self

    def __deepcopy__(self, memo) -> "Occupant":
        return self

    def __reduce__(self):
        if self._raw is not None:
            return _rebuilt_raw_occupant, (self.kind, encode(self._raw),
                                           self._raw_version, self._raw_cell)
        return _rebuilt_occupant, (self.kind, self._on, self._item,
                                   self._rotation, self._fixed,
                                   self._invisible, self._items, self._enabled,
                                   self._variant, self._type, self._mob)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Occupant):
            return NotImplemented
        return self._key == other._key

    def __hash__(self) -> int:
        return hash((Occupant, self._key))

    def __repr__(self) -> str:
        if self._raw is not None:
            return (f"<Occupant read as stored at DataVersion "
                    f"{self._raw_version}: {self.kind} at {self._raw_cell}>")
        if self.kind in _FRAMES:
            shown = [repr(self._item)] if self._item is not None else []
            shown.append(f"on={self._on!r}")
            if self._rotation:
                shown.append(f"rotation={self._rotation}")
            if self.kind == _GLOW_FRAME:
                shown.append("glow=True")
            if self._fixed:
                shown.append("fixed=True")
            if self._invisible:
                shown.append("invisible=True")
            return f"Occupant.item_frame({', '.join(shown)})"
        if self.kind == _PAINTING:
            return f"Occupant.painting({self._variant!r}, on={self._on!r})"
        if self.kind == _VILLAGER:
            return f"Occupant.villager({self._type!r})"
        if self.kind in LIVESTOCK:
            age, lays_in, variant, color, sheared = self._mob
            shown = [repr(color)] if self.kind == _SHEEP else []
            if sheared:
                shown.append("sheared=True")
            if age != _GROWN:
                shown.append(f"age={age}")
            if lays_in is not None and lays_in != _LAY_DRAW[0]:
                shown.append(f"lays_in={lays_in}")
            if variant is not None and variant != _TEMPERATE:
                shown.append(f"variant={variant!r}")
            return f"Occupant.{self.kind.partition(':')[2]}({', '.join(shown)})"
        word = _CART_WORD[self.kind]
        shown = [repr(word)] if word != "plain" else []
        if self._items:
            shown.append(f"items={_items_repr(self._items)}")
        if self._enabled is False:
            shown.append("enabled=False")
        return f"Occupant.minecart({', '.join(shown)})"

    # -- the constructors ----------------------------------------------------

    @classmethod
    def item_frame(cls, item=None, *, on, rotation=0, glow=False, fixed=False,
                   invisible=False) -> "Occupant":
        """An item frame hung on the block on its cell's ``on`` side,
        holding ``item`` (a :class:`Stack` of one, or None), turned
        ``rotation`` eighths, 0 to 7; a glow item frame with ``glow``."""
        if item is not None:
            if not isinstance(item, Stack):
                raise TypeError(f"an item frame holds a Stack, as "
                                f"Stack(\"iron_ingot\"), not {item!r}")
            if item.count != 1:
                raise NBTError(f"an item frame holds one item, not {item.count}")
        on = _hung_on(on)
        if isinstance(rotation, bool) or not isinstance(rotation, int) \
                or not 0 <= rotation <= 7:
            raise NBTError(f"an item frame turns its item in eighths, 0..7, not "
                           f"{rotation!r}")
        for word, flag in (("glow", glow), ("fixed", fixed),
                           ("invisible", invisible)):
            if not isinstance(flag, bool):
                raise TypeError(f"{word} is True or False, not {flag!r}")
        return _made_occupant(_GLOW_FRAME if glow else _FRAME, on=on, item=item,
                              rotation=int(rotation), fixed=fixed,
                              invisible=invisible)

    @classmethod
    def minecart(cls, kind="plain", items=(), *, enabled=True) -> "Occupant":
        """A minecart of ``kind``, ``"plain"``, ``"chest"`` or ``"hopper"``,
        standing in its cell; a chest or hopper cart holding ``items`` as a
        container does, and a hopper cart ``enabled`` or not."""
        if not isinstance(kind, str) or kind not in MINECART_KINDS:
            raise NBTError(f"a minecart is 'plain', 'chest' or 'hopper', not "
                           f"{kind!r}")
        if not isinstance(enabled, bool):
            raise TypeError(f"enabled is True or False, not {enabled!r}")
        entries = _entries(items)
        if kind == "plain" and entries:
            raise NBTError("a plain minecart holds no items")
        if kind != "hopper" and not enabled:
            raise NBTError("only a hopper minecart is enabled or not")
        laid = (_laid(entries, _CART_SLOTS[kind], noun(_CART[kind]))
                if kind != "plain" else ())
        return _made_occupant(_CART[kind], items=laid,
                              enabled=enabled if kind == "hopper" else None)

    @classmethod
    def painting(cls, variant, *, on) -> "Occupant":
        """A painting hung on the block on its cell's ``on`` side, one of
        north, south, west and east, so facing the side opposite, showing
        ``variant``: one of :data:`PAINTING_VARIANTS`, the paintings one
        block square, by id or by bare name (``"kebab"``). Its block_pos is
        its own cell; what keeps it hung is the writer's to judge."""
        return _made_occupant(_PAINTING, on=_painting_on(on),
                              variant=_painting_variant(variant))

    @classmethod
    def villager(cls, type="plains") -> "Occupant":  # noqa: A002 -- the game's word
        """A villager standing in its cell, of ``type``: one of the seven
        types the game gives a villager -- ``desert``, ``jungle``,
        ``plains``, ``savanna``, ``snow``, ``swamp`` and ``taiga``, by id
        or by bare name. It is written as the game's own empty villager
        with its ``VillagerData`` -- its type, level 1 and no profession
        (:func:`profession_id` of ``none``) -- at its cell's center on its
        floor, looking south, and a villager is written with
        CanPickUpLoot:1b, as the game makes one: one loaded without it picks
        nothing up. It takes the profession of
        the first job site it reaches (:data:`JOB_SITES`), which is play.
        A type the game lacks is refused before anything is written, since
        the game would read it as plains without a word."""
        return _made_occupant(_VILLAGER, villager_type=_villager_kind(type))

    @classmethod
    def chicken(cls, age=_GROWN, lays_in=_LAY_DRAW[0],
                variant="temperate") -> "Occupant":
        """A chicken standing in its cell, ``age`` ticks old as the game
        counts it -- 0 grown, -24000 a chick a hatched egg makes, below 0 a
        baby that many ticks from grown -- laying in ``lays_in`` ticks, 1 or
        more (the game draws 6000 to 11999; a baby never lays and its wait
        stands), of ``variant``, one of :data:`ANIMAL_VARIANTS` by id or by
        bare name. Written always with its ``Age``, ``EggLayTime`` and
        ``variant``, which the game would otherwise draw or default as it
        loads one, and ``CanPickUpLoot:0b``, as the game makes one; at its
        cell's center on its floor, looking south; a chicken and a cow are
        written with their variant, which the game sets to the temperate as
        it loads one stored with none (the witness ``w.chicken_variant``)."""
        return _made_occupant(_CHICKEN, mob=(_age_of(age, "a chicken"),
                                             _lays_in_of(lays_in),
                                             _animal_variant(variant, "a chicken"),
                                             None, None))

    @classmethod
    def cow(cls, age=_GROWN, variant="temperate") -> "Occupant":
        """A cow standing in its cell, ``age`` ticks old as the game counts
        it (as :meth:`chicken`'s), of ``variant``, one of
        :data:`ANIMAL_VARIANTS` by id or by bare name, written always with
        its ``Age`` and ``variant`` and ``CanPickUpLoot:0b``, since a chicken
        and a cow are written with their variant, which the game sets to the
        temperate as it loads one stored with none (the witness
        ``w.chicken_variant``)."""
        return _made_occupant(_COW, mob=(_age_of(age, "a cow"), None,
                                         _animal_variant(variant, "a cow"),
                                         None, None))

    @classmethod
    def sheep(cls, color="white", sheared=False, age=_GROWN) -> "Occupant":
        """A sheep standing in its cell, of ``color``'s wool, one of
        :data:`SHEEP_COLORS` by the dye's name, ``sheared`` or not, ``age``
        ticks old as the game counts it (as :meth:`chicken`'s), written
        always with its ``Age``, ``Color`` and ``Sheared`` and
        ``CanPickUpLoot:0b``. A shorn sheep grows its wool back as it eats
        grass, which is play."""
        if not isinstance(sheared, bool):
            raise TypeError(f"sheared is True or False, not {sheared!r}")
        return _made_occupant(_SHEEP, mob=(_age_of(age, "a sheep"), None, None,
                                           _sheep_color(color), sheared))

    # -- what it is ----------------------------------------------------------

    @property
    def on(self) -> str | None:
        """The side of its cell whose block a frame or a painting hangs on;
        None for a cart and for a raw occupant."""
        return self._on

    @property
    def facing(self) -> str | None:
        """The way a frame or a painting faces, the side opposite
        :attr:`on`; None for a cart and for a raw occupant."""
        return OPPOSITE[self._on] if self._on is not None else None

    @property
    def hangs(self) -> bool:
        """Whether it hangs on a side of its cell (a frame or a painting),
        rather than standing in it (a cart or a villager)."""
        return self._on is not None

    @property
    def variant(self) -> str | None:
        """The variant a painting shows, as its id; None for any other
        occupant."""
        return self._variant

    @property
    def villager_type(self) -> str | None:
        """A villager's type, as its id; None for any other occupant and
        for a raw one."""
        return self._type

    def _animal(self, index: int):
        """One of an animal's ``(age, lays_in, variant, color, sheared)``;
        None for any other occupant and for a raw one."""
        return None if self._mob is None else self._mob[index]

    @property
    def age(self) -> int | None:
        """An animal's age in ticks, as the game counts ``Age``: below 0 a
        baby; None for any other occupant and for a raw one."""
        return self._animal(0)

    @property
    def lays_in(self) -> int | None:
        """How many ticks a chicken waits to lay; None for any other
        occupant and for a raw one."""
        return self._animal(1)

    @property
    def animal_variant(self) -> str | None:
        """A chicken's or a cow's variant, as its id; None for any other
        occupant, a painting among them (whose is :attr:`variant`), and for
        a raw one."""
        return self._animal(2)

    @property
    def color(self) -> str | None:
        """A sheep's color, by the dye's name; None for any other occupant
        and for a raw one."""
        return self._animal(3)

    @property
    def sheared(self) -> bool | None:
        """Whether a sheep is shorn; None for any other occupant and for a
        raw one."""
        return self._animal(4)

    @property
    def item(self):
        """The stack a frame holds, or None."""
        return self._item

    @property
    def rotation(self) -> int:
        """How many eighths a frame turns its item; 0 for a cart."""
        return self._rotation

    @property
    def fixed(self) -> bool:
        """Whether a frame is fixed."""
        return self._fixed

    @property
    def invisible(self) -> bool:
        """Whether a frame is invisible."""
        return self._invisible

    @property
    def items(self) -> tuple:
        """A cart's ``((slot, Stack), ...)`` in slot order; ``()`` for a
        frame, whose one stack is :attr:`item`."""
        return self._items

    @property
    def enabled(self) -> bool | None:
        """Whether a hopper cart is enabled; None for any other occupant."""
        return self._enabled

    @property
    def slots(self) -> int | None:
        """How many slots a chest or hopper cart has; None otherwise."""
        if self._raw is not None or self.kind not in _CART_WORD:
            return None
        return _CART_SLOTS.get(_CART_WORD[self.kind])

    @property
    def raw(self) -> bool:
        """Whether this is an entity read back as stored, which no case
        here reads."""
        return self._raw is not None

    def with_on(self, on) -> "Occupant":
        """The same frame or painting hung on its cell's ``on`` side; a
        cart, a villager or an animal takes only None, and is itself."""
        if self._raw is not None:
            raise NBTError(f"a {self.kind} entity as stored at DataVersion "
                           f"{self._raw_version} hangs as it was read: nothing "
                           f"here turns one")
        if self.kind == _PAINTING:
            return _made_occupant(_PAINTING, on=_painting_on(on),
                                  variant=self._variant)
        if self.kind not in _FRAMES:
            if on is not None:
                what = ("a villager" if self.kind == _VILLAGER
                        else noun(self.kind) if self.kind in LIVESTOCK
                        else "a minecart")
                raise NBTError(f"{what} stands in its cell and takes no on=")
            return self
        return _made_occupant(self.kind, on=_hung_on(on), item=self._item,
                              rotation=self._rotation, fixed=self._fixed,
                              invisible=self._invisible)

    def _stacks(self) -> tuple:
        """Every stack it holds, ``((slot, Stack), ...)``."""
        if self._item is not None:
            return ((0, self._item),)
        return self._items

    def count(self, item=None) -> int:
        """How many items it holds, of ``item`` or of every item. Refused
        for a raw occupant, whose stacks are not read."""
        if self._raw is not None:
            raise NBTError(f"a {self.kind} entity as stored at DataVersion "
                           f"{self._raw_version} is read by no case here, so "
                           f"what it holds is not counted")
        stacks = self._stacks()
        if item is None:
            return sum(stack.count for _, stack in stacks)
        whole = _checked(item, "item")
        return sum(stack.count for _, stack in stacks if stack.item == whole)

    def intent(self) -> TagCompound:
        """What it writes beyond the game's own empty entity of its kind and
        its placement: a frame's ``Item``, ``ItemRotation``, ``Fixed`` and
        ``Invisible``, and a cart's ``Items`` and ``Enabled``, each only
        where it differs from the game's own, and a painting's ``variant``
        and a villager's ``CanPickUpLoot`` and ``VillagerData`` (its type,
        level 1 and no profession), always, as an animal's ``Age`` and
        ``CanPickUpLoot`` are, a chicken's ``EggLayTime`` and ``variant``,
        a cow's ``variant`` and a sheep's ``Color`` and ``Sheared``. A raw
        occupant's is what it stored, less its ``id``."""
        if self._raw is not None:
            return _compound((key, _copied(value)) for key, value
                             in self._raw.items() if key != "id")
        pairs = []
        if self.kind in _FRAMES:
            if self._item is not None:
                pairs.append(("Item", self._item._tag()))
            if self._rotation:
                pairs.append(("ItemRotation", TagByte(self._rotation)))
            if self._fixed:
                pairs.append(("Fixed", TagByte(1)))
            if self._invisible:
                pairs.append(("Invisible", TagByte(1)))
        elif self.kind == _PAINTING:
            pairs.append(("variant", TagString(self._variant)))
        elif self.kind == _VILLAGER:
            pairs += [("CanPickUpLoot", TagByte(1)),
                      ("VillagerData", _villager_data(self._type))]
        elif self.kind in LIVESTOCK:
            age, lays_in, variant, color, sheared = self._mob
            pairs += [("Age", TagInt(age)), ("CanPickUpLoot", TagByte(0))]
            if lays_in is not None:
                pairs.append(("EggLayTime", TagInt(lays_in)))
            if variant is not None:
                pairs.append(("variant", TagString(variant)))
            if color is not None:
                pairs += [("Color", TagByte(SHEEP_COLORS.index(color))),
                          ("Sheared", TagByte(1 if sheared else 0))]
        else:
            if self._items:
                pairs.append(("Items", _items_tag(self._items)))
            if self._enabled is False:
                pairs.append(("Enabled", TagByte(0)))
        return _compound(pairs)

    def canonical(self) -> str:
        """The intent as SNBT: ``{}`` for an empty frame or a plain cart,
        a painting's variant (its ``on`` is a layout line's own word, as a
        frame's is), and a villager's ``CanPickUpLoot`` and
        ``VillagerData``, which name its type, and an animal's whole intent.
        A raw occupant's is ``raw `` and what it stored."""
        text = self._key[3] if self._raw is None else self._key[2]
        return f"raw {text}" if self._raw is not None else text

    def summon(self) -> str:
        """The SNBT a scenario's ``Spawn`` or a seeded run's ``--then
        spawn`` makes the entity from: its kind as ``id`` and its
        :meth:`intent`, with no place, since the spawn sets that, keys in
        the order ``to_snbt`` writes them -- ``Occupant.chicken().summon()``
        is ``{Age:0,CanPickUpLoot:0b,EggLayTime:6000,id:...,variant:...}``,
        the chicken's id and the temperate variant's whole -- so no rule
        file spells a save key. Refused (``NBTError``): a
        frame or a painting, which hang by their placement; a raw
        occupant, which keeps what it was read with."""
        if self._raw is not None:
            raise NBTError(f"a {self.kind} entity as stored at DataVersion "
                           f"{self._raw_version} is summoned by nothing here: a "
                           f"summon is a value's own intent")
        if self.hangs:
            raise NBTError(f"{noun(self.kind)} hangs by its placement, which a "
                           f"summon leaves out: it is placed, never summoned")
        return to_snbt(_compound([("id", TagString(self.kind)),
                                  *self.intent().items()]))

    def describe(self) -> str:
        """In words: ``"item frame hung on the block to its north, holding
        1 iron_ingot, turned 3"``, ``"item frame hung on the block below
        it, empty"``, ``"hopper minecart, empty, disabled"``, a
        painting as ``"painting of <variant> hung on the block to its
        south"``, its variant's whole id, and a villager as ``"villager of
        type <type>, unemployed"``, its type's whole id. A frame on a floor
        hangs on the block below it and one on a ceiling on the block above
        it, as the parts say it."""
        if self._raw is not None:
            return (f"a {self.kind} as stored at DataVersion "
                    f"{self._raw_version}, which no case here reads")
        if self.kind in _FRAMES:
            glow = "glow " if self.kind == _GLOW_FRAME else ""
            text = f"{glow}item frame hung on {_hung_side(self._on)}"
            text += (f", holding {self._item.describe()}" if self._item is not None
                     else ", empty")
            if self._rotation:
                text += f", turned {self._rotation}"
            if self._fixed:
                text += ", fixed"
            if self._invisible:
                text += ", invisible"
            return text
        if self.kind == _PAINTING:
            return (f"painting of {self._variant} hung on "
                    f"{_hung_side(self._on)}")
        if self.kind == _VILLAGER:
            return f"villager of type {self._type}, unemployed"
        if self.kind in LIVESTOCK:
            age, lays_in, variant, color, sheared = self._mob
            text = (f"sheep of color {color}" if self.kind == _SHEEP
                    else f"{self.kind.partition(':')[2]} of variant {variant}")
            text += (", grown" if age == _GROWN
                     else f", a baby {-age} ticks from grown" if age < 0
                     else f", grown, {age} ticks from breeding again")
            if lays_in is not None:
                text += f", laying in {lays_in} ticks"
            if sheared:
                text += ", shorn"
            return text
        word = _CART_WORD[self.kind]
        text = "minecart" if word == "plain" else f"{word} minecart"
        if self._items:
            text += ", holding " + ", ".join(
                f"{stack.describe()} in slot {slot}" for slot, stack in self._items)
        elif word != "plain":
            text += ", empty"
        if self._enabled is False:
            text += ", disabled"
        return text

    def missing(self, data_version) -> tuple:
        """The item checks' refusal of each id the occupant names that the
        game of ``data_version`` lacks -- its entity type, each stack's item
        in slot order, each component -- as text, each once; ``()`` where
        none. A DataVersion the item registry was not read at is their
        plain ``Refused``, raised."""
        names = [(self.kind, "entity")]
        if self._raw is None:
            names += _held(self._stacks())
        return _missing(names, data_version)

    def placement(self, cell, *, uuid=None, on_rail=False) -> TagCompound:
        """The keys that place it at ``cell``, as the game computes them:

        * a frame: ``block_pos`` the cell; ``Pos`` 0.46875 from the cell's
          center toward the block it hangs on; ``Facing`` the way it faces
          as a byte (down 0, up 1, north 2, south 3, west 4, east 5); and
          ``Rotation`` ``[yaw, pitch]``, the yaw 0 facing south, 90 west,
          180 north and 270 east, the pitch -90 facing up and 90 down, as
          the game sets them on load (``ItemFrame.setDirection``, javap,
          26.3);
        * a painting: ``block_pos`` the cell; ``Pos`` its box's center, which
          for a painting one block square is its cell's center moved
          0.46875 toward the block it hangs on
          (``Painting.calculateBoundingBox``, whose offset for an odd side
          is 0, and ``HangingEntity.recalculateBoundingBox``); ``facing``
          the way it faces as a byte of the 2D order (south 0, west 1,
          north 2, east 3, ``Direction.LEGACY_ID_CODEC_2D``); and
          ``Rotation`` ``[yaw, 0]``, the yaw as a frame's
          (``HangingEntity.setDirection``, which sets no pitch, so the
          game's own empty painting's 0 stands; javap, 26.3);
        * a cart: where it comes to rest off rails, ``Pos`` at the middle of
          its cell's floor and ``OnGround`` true, over a block whose top
          reaches the top of its cell; with ``on_rail``, on a rail in its
          cell, ``Pos`` a sixteenth higher, 0.0625 over the floor, and
          ``OnGround`` false, as the game leaves a cart on a rail
          (``OldMinecartBehavior``, javap 26.4, and the group's development
          runs: a cart written on its floor over a rail is moved there at
          its first tick, one written there is left as it is);
        * a villager or an animal: ``Pos`` at the middle of its cell's
          floor, as it stands over a block whose top reaches the top of its
          cell, and ``Rotation`` ``[0, 0]``, looking south as the game's own
          empty villager does;
        * ``UUID``, four ints, only where ``uuid`` is given: a placeholder
          the paste replaces with a fresh identity.

        ``Pos`` and ``block_pos`` are in whatever frame ``cell`` is given in.
        Refused: a cell that is no three whole numbers in the 32-bit range a
        ``block_pos`` holds; a ``uuid`` that is no four 32-bit ints;
        ``on_rail`` that is no bool (``TypeError``), or true for anything
        but a minecart; a raw occupant, which keeps the placement it was
        read with."""
        on_rail = _rail_flag(on_rail, self)
        if self._raw is not None:
            raise NBTError(f"a {self.kind} entity as stored at DataVersion "
                           f"{self._raw_version} keeps the placement it was "
                           f"read with: nothing here places one anew")
        x, y, z = _cell(cell)
        pairs = []
        if self.kind in _FRAMES:
            facing = OPPOSITE[self._on]
            dx, dy, dz = STEP[self._on]
            pairs += [
                ("Facing", TagByte(FACINGS.index(facing))),
                ("Pos", TagList([TagDouble(x + 0.5 + _HUNG * dx),
                                 TagDouble(y + 0.5 + _HUNG * dy),
                                 TagDouble(z + 0.5 + _HUNG * dz)], TAG_DOUBLE)),
                ("Rotation", TagList([TagFloat(_YAW.get(facing, 0.0)),
                                      TagFloat(_PITCH.get(facing, 0.0))],
                                     TAG_FLOAT)),
                ("block_pos", TagIntArray([x, y, z])),
            ]
        elif self.kind == _PAINTING:
            facing = OPPOSITE[self._on]
            dx, dy, dz = STEP[self._on]
            pairs += [
                ("Pos", TagList([TagDouble(x + 0.5 + _HUNG * dx),
                                 TagDouble(y + 0.5 + _HUNG * dy),
                                 TagDouble(z + 0.5 + _HUNG * dz)], TAG_DOUBLE)),
                ("Rotation", TagList([TagFloat(_YAW[facing]), TagFloat(0.0)],
                                     TAG_FLOAT)),
                ("block_pos", TagIntArray([x, y, z])),
                ("facing", TagByte(_FACING_2D.index(facing))),
            ]
        elif self.kind == _VILLAGER or self.kind in LIVESTOCK:
            pairs += [
                ("Pos", TagList([TagDouble(x + 0.5), TagDouble(float(y)),
                                 TagDouble(z + 0.5)], TAG_DOUBLE)),
                ("Rotation", TagList([TagFloat(0.0), TagFloat(0.0)], TAG_FLOAT)),
            ]
        else:
            pairs += [
                ("OnGround", TagByte(0 if on_rail else 1)),
                ("Pos", TagList([TagDouble(x + 0.5),
                                 TagDouble(y + _ON_RAIL if on_rail else float(y)),
                                 TagDouble(z + 0.5)], TAG_DOUBLE)),
            ]
        if uuid is not None:
            pairs.append(("UUID", TagIntArray(_uuid(uuid))))
        return _compound(pairs)

    def nbt(self, data_version, *, cell, uuid=None, facts=None,
            on_rail=False) -> TagCompound:
        """The entity as the game stores it at ``data_version``, placed at
        ``cell`` -- a minecart on a rail there with ``on_rail``
        (:meth:`placement`) -- : the game's own empty entity of its kind at
        that version, with :meth:`placement` and :meth:`intent` laid over
        it, keys in the order ``to_snbt`` writes them. A raw occupant gives
        back what it stored, at its own DataVersion and cell alone, with
        ``uuid`` as its ``UUID`` where one is given (a ``UUID`` of four ints
        it was read with is :class:`Placed`'s, and not stored), whatever
        ``on_rail`` says, since it keeps the placement it was read with.

        Refused (``Refused``): a DataVersion no entity was read from the
        game at, inside its test server; an id that version's game lacks
        (the item checks' words); a raw occupant at another DataVersion or
        cell; and what :meth:`placement` refuses."""
        on_rail = _rail_flag(on_rail, self)
        if self._raw is not None:
            if data_version != self._raw_version:
                raise _refused(
                    f"a {self.kind} entity read at DataVersion "
                    f"{self._raw_version} is stored only at that DataVersion: "
                    f"nothing here converts one")
            at = _cell(cell)
            if at != self._raw_cell:
                raise _refused(
                    f"a {self.kind} entity as stored stands where it was read, "
                    f"at {self._raw_cell}: nothing here moves one to {at}")
            written = _copied(self._raw)
            if uuid is not None:
                written["UUID"] = TagIntArray(_uuid(uuid))
            return _compound(written.items())
        facts = _facts(facts)
        what = noun(self.kind)
        if data_version is None or data_version not in facts.ENTITY_VERSIONS:
            raise _refused(
                f"{what} cannot be stored at DataVersion {data_version}: "
                f"{entity_version_fault(data_version, what, facts=facts)}")
        placed = self.placement(cell, uuid=uuid, on_rail=on_rail)
        for name, kind in [(self.kind, "entity")] + _held(self._stacks()):
            _checked(name, kind, data_version)
        unread = _unread_component((stack for _, stack in self._stacks()), facts)
        if unread is not None:
            raise _unread_refusal(what, data_version, unread)
        written = facts.entity_empty(self.kind, data_version)
        if written is None:
            raise _refused(f"{what} cannot be stored at DataVersion "
                           f"{data_version}: no {self.kind} entity was read "
                           f"from the game at DataVersion {data_version}")
        written.update(placed)
        written.update(self.intent())
        return _compound(written.items())

    def signal(self) -> int | None:
        """What a comparator reads of it: a frame through the block it hangs
        on, 0 empty and otherwise its rotation and one
        (``ItemFrame.getAnalogOutput``, javap, 26.3); a chest or hopper
        cart its fill, by the game's arithmetic (:func:`container_signal`);
        None for a plain cart, a painting, a villager and an animal, which
        no comparator reads (``ComparatorBlock.getItemFrame`` asks for item
        frames alone), and a raw occupant."""
        if self._raw is not None or self.kind in (_PAINTING, _VILLAGER, *LIVESTOCK):
            return None
        if self.kind in _FRAMES:
            return 0 if self._item is None else self._rotation % 8 + 1
        slots = self.slots
        return None if slots is None else container_signal(self._items, slots)

    @classmethod
    def read(cls, tag, data_version, *, facts=None) -> "Placed":
        """The occupant a stored entity holds at ``data_version``, where it
        stands, as a :class:`Placed`: its cell a frame's or a painting's
        ``block_pos`` and otherwise the floor of its ``Pos``, and its
        ``UUID`` where it holds four ints (a ``UUID`` of any other shape is none a value writes, so
        the entity reads raw with it kept as stored).

        Typed where its kind is one of :data:`ENTITY_KINDS`, the
        DataVersion was read from the game's test server, and what that
        occupant writes at that cell is the tag, but for keys the game
        rewrites that are not compared: a frame's ``Rotation`` (two
        floats, whose values the game sets from ``Facing`` on load), a
        painting's ``Rotation`` and ``Motion`` (two floats and three
        doubles: the game sets the yaw from ``facing`` on load, and a
        painting moves not at all, :func:`_painting_read`) and a
        cart's ``Motion``, ``OnGround``, ``fall_distance``, ``Rotation``
        (two floats: the game sets the pitch at every tick, and the yaw
        from the cart's motion and with a structure it places turned,
        ``OldMinecartBehavior.tick`` and
        ``StructureTemplate.placeEntities``, javap, 26.3),
        ``FlippedRotation`` (a byte, which the game flips with the yaw as
        a moving cart reverses) and where in its cell its ``Pos`` stands,
        each of its type -- so a cart on a rail, a sixteenth up and off the
        ground, reads as the cart it is -- and every key of a villager's
        play (:data:`_VILLAGER_PLAY`), whatever it holds or whether it is
        there: the profession and level it has taken, what it offers, its
        memories, experience, gossip, inventory, health, and where in its
        cell it stands and looks, its type alone of its ``VillagerData``
        compared. A villager of a type the game does not give one, one
        that picks nothing up, a baby (``Age`` below 0) or one dying
        (``Health`` at 0 or ``DeathTime`` past 0) is no villager a value
        writes, and a zombie villager is another kind. An animal reads as
        the one its kind, variant and color describe, with the age, the
        wait to lay and the wool it stored (:func:`_livestock_read`), every
        other key of its play (:data:`_LIVESTOCK_PLAY`) not compared; a
        dying one, one that picks things up, or a chicken jockey is no
        animal a value writes. Otherwise raw, kept
        as stored with its DataVersion and cell, so a cart that rolled to
        another cell reads where it now stands.

        The game rewrites a frame's ``Pos`` as well, and a painting's, by
        the same rule (``BlockAttachedEntity``, then
        ``Painting.readAdditionalSaveData``'s ``setDirection``). Loading a
        frame, it keeps its ``block_pos`` where that lies within 16 blocks of the
        cell the stored ``Pos`` falls in once ``Entity.load`` has clamped
        it -- the squared distance between the two cells under 256
        (``BlockAttachedEntity.readAdditionalSaveData``) -- and then sets
        its ``Pos`` from ``block_pos`` and ``Facing``
        (``ItemFrame.setDirection``, through
        ``HangingEntity.recalculateBoundingBox``, javap, 26.3), so wherever
        that holds the ``Pos`` stored is not kept, and it is not compared:
        the frame reads as the frame its other keys describe, at its
        ``block_pos``. A frame whose ``block_pos`` is 16 or more from its
        clamped ``Pos``, or whose ``Pos`` is not three finite doubles,
        reads raw,
        since what the game makes of it is not followed here.

        No value holds a yaw, so the lower tier's turns
        (``Schematic.rotated``, ``Schematic.flipped``), which take an
        entity's yaw with the layout and wrap it into [-180, 180), leave
        the frame or the cart they turn reading as that occupant turned,
        whatever yaw they stored.

        Refused: a tag that is no compound, names no type in ``id``, or
        stands in no cell (a frame or a painting with no ``block_pos`` and
        no ``Pos``, or another entity with no ``Pos`` of three finite numbers, or a ``Pos``
        whose floor is past the 32-bit range every cell is in); a
        DataVersion that is no whole number (``TypeError``)."""
        data_version = _data_version(data_version)
        if not isinstance(tag, TagCompound):
            raise NBTError(f"an entity is a compound, not {type(tag).__name__}")
        kind = tag.get("id")
        if not isinstance(kind, str) or not kind:
            raise NBTError("an entity names its type in 'id', and this one "
                           "names none")
        kind = str(kind)
        cell = _anchor(tag, kind)
        uuid = _stored_uuid(tag)
        made = _typed_occupant(tag, kind, data_version, _facts(facts), cell, uuid)
        if made is None:
            made = _raw_occupant(kind, tag, data_version, cell)
        return Placed(made, cell, uuid)


def _rebuilt_occupant(kind, on, item, rotation, fixed, invisible, items,
                      enabled, variant=None, villager_type=None,
                      mob=None) -> Occupant:
    """A typed occupant rebuilt through its constructor, which is how one
    unpickles."""
    if kind in LIVESTOCK:
        age, lays_in, animal, color, sheared = mob
        if kind == _CHICKEN:
            return Occupant.chicken(age=age, lays_in=lays_in, variant=animal)
        if kind == _COW:
            return Occupant.cow(age=age, variant=animal)
        return Occupant.sheep(color, sheared=sheared, age=age)
    if kind == _PAINTING:
        return Occupant.painting(variant, on=on)
    if kind == _VILLAGER:
        return Occupant.villager(villager_type)
    if kind in _FRAMES:
        return Occupant.item_frame(item, on=on, rotation=rotation,
                                   glow=kind == _GLOW_FRAME, fixed=fixed,
                                   invisible=invisible)
    return Occupant.minecart(_CART_WORD[kind], dict(items),
                             enabled=True if enabled is None else enabled)


def _rebuilt_raw_occupant(kind, data, data_version, cell) -> Occupant:
    """A raw occupant rebuilt from the binary NBT of what it stored, every
    tag as it was read."""
    return _raw_occupant(kind, decode(data)[1], data_version, cell)


class Placed(NamedTuple):
    """An occupant read back, where it stands: ``cell`` a frame's or a
    painting's ``block_pos`` and otherwise the floor of its ``Pos``, ``uuid`` its
    ``UUID`` as four ints, or None where it holds none."""

    occupant: Occupant
    cell: tuple
    uuid: tuple | None
