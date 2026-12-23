"""Tests for heaton_voxel.craft.contents: stacks, what a block entity holds,
the book a lectern holds, and the item frames, minecarts and paintings in a
cell.

Two halves. In the first, every value is built in the test. The oracles are
the game's own: what a comparator reads is the static model's arithmetic
(``craft.redstone.container_strength`` and ``least_count``, which
``tests/test_redstone.py`` holds to the game's answers), a stack's size and
which ids the game has are the generated item registry's, and where a frame
stands and which way it turns is what ``ItemFrame.setDirection`` and
``HangingEntity.recalculateBoundingBox`` compute (javap, 26.3). The
contents tables those tests hand the values (``facts=``) are composed here,
as ``tools/probe_contents.py`` composes one in memory: empty block entities
and entities shaped as the game saves them, written as test input to
exercise the overlay, the version checks and the reading back.

The second half, the vendored one, holds the values to
``fixtures/contents.json`` -- what ``tools/probe_contents.py`` read from the
game at every DataVersion it reads block entities at (26.2 and 26.3), and
from the newest game's test server for the entities -- and to the
``contents_facts`` table it generated beside it. Every case is the
corpus's (``fixtures/contents_cases.py``), so what the game was given is
what the code writes, and every value's ``nbt`` is held to the game's own
save as ``to_snbt`` text: a lost ``components:{}``, a stack out of slot
order or a short written as an int fails the case that names it
(``CorpusTests``, ``EntityCorpusTests``). The generated table is the
fixture's, and names the driver the machine verdicts name
(``FactsTests``); each witness shows what the game does with what
no value here builds, beside the refusal it backs (``WitnessTests``);
every kind a value writes was read empty from every game, and every other
block entity type the game has is refused (``CoverageTests``); every row of
the comparator sweep reads as the game read it (``ArithmeticTests``); what
the game saved reads back as its case, and what it would not have saved so
reads raw (``ReadTests``); and an id the game lacks is the item checks'
refusal, passed through in their words (``StackTests``).

Where a test pins one of this library's own texts -- ``canonical()``,
``describe()``, a refusal's words -- its docstring says so: those are this
code's, not the game's.
"""

from __future__ import annotations

import contextlib
import copy
import functools
import importlib
import math
import os
import pickle
import sys
import types
import unittest
from unittest import mock

from fixtures import contents_cases
from fixtures.items import item_fixture
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import (
    block_registry,
    contents,
    contents_facts,
    item_registry,
    iteminfo,
    redstone,
)
from heaton_voxel.craft._plan import stored_items
from heaton_voxel.craft.biomes import VILLAGER_KINDS
from heaton_voxel.craft.block_facts import FACES, block_entity_of
from heaton_voxel.craft.build.machines import Part, proven
from heaton_voxel.craft.contents import (
    ANIMAL_VARIANTS,
    COMPONENTS,
    CONTAINERS,
    ENTITY_KINDS,
    FACINGS,
    PAINTING_VARIANTS,
    KINDS,
    LIVESTOCK,
    MINECART_KINDS,
    SHEEP_COLORS,
    Book,
    Contents,
    Fireworks,
    Occupant,
    Placed,
    Stack,
    Star,
    container_signal,
    entity_version_fault,
    kind_of,
    noun,
    version_fault,
)
from heaton_voxel.craft.errors import IllegalItem, Refused
from heaton_voxel.nbt import (
    TAG_DOUBLE,
    TAG_FLOAT,
    TAG_INT,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagFloat,
    TagInt,
    TagIntArray,
    TagList,
    TagShort,
    TagString,
    encode,
)
from heaton_voxel.schem import Schematic
from heaton_voxel.snbt import parse_snbt, to_snbt

GAMES = ((4903, "26.2"), (5023, "26.3"))


def _empties() -> dict:
    """``{(kind, DataVersion): SNBT}``: an empty block entity of every kind
    at both versions, shaped as the game saves one -- test input."""
    shapes = {
        "minecraft:beehive": "{bees:[],components:{},id:\"%s\"}",
        "minecraft:chiseled_bookshelf":
            "{Items:[],components:{},id:\"%s\",last_interacted_slot:-1}",
        "minecraft:comparator": "{OutputSignal:0,components:{},id:\"%s\"}",
        "minecraft:crafter": ("{Items:[],components:{},crafting_ticks_remaining:0,"
                              "disabled_slots:[I;],id:\"%s\",triggered:0}"),
        "minecraft:hopper": "{Items:[],TransferCooldown:-1,components:{},id:\"%s\"}",
    }
    furnace = {4903: ("{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,"
                      "cooking_total_time:0s,id:\"%s\",lit_time_remaining:0s,"
                      "lit_total_time:0s}"),
               5023: ("{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,"
                      "cooking_total_time:0,id:\"%s\",lit_time_remaining:0,"
                      "lit_total_time:0,speed_multiplier:1.0f}")}
    brewing = {4903: "{BrewTime:0s,Fuel:0b,Items:[],components:{},id:\"%s\"}",
               5023: ("{BrewTime:0,Fuel:0,Items:[],components:{},id:\"%s\","
                      "speed_multiplier:1.0f,total_brew_time:400,total_fuel:20}")}
    table = {}
    for kind in KINDS:
        for version, _ in GAMES:
            if kind in ("minecraft:furnace", "minecraft:smoker", "minecraft:blast_furnace"):
                shape = furnace[version]
            elif kind == "minecraft:brewing_stand":
                shape = brewing[version]
            elif kind in shapes:
                shape = shapes[kind]
            elif kind in CONTAINERS:
                shape = "{Items:[],components:{},id:\"%s\"}"
            else:
                shape = "{components:{},id:\"%s\"}"
            table[(kind, version)] = shape % kind
    return table


def _entity_empties() -> dict:
    """``{(kind, DataVersion): SNBT}``: an empty entity of every kind at
    5023, less its placement keys -- and a painting less its ``variant``,
    which every painting holds, a villager less its ``CanPickUpLoot``
    and ``VillagerData``, which every villager is written with, and an
    animal less its ``Age`` and ``CanPickUpLoot``, a chicken's
    ``EggLayTime`` and ``variant``, a cow's ``variant`` and a sheep's
    ``Color`` and ``Sheared``, which every one is written with
    (``contents._ALWAYS_INTENT``) -- shaped as the game saves one, an
    animal as 26.4.1's test server saved it (the templates of
    ``tests/test_contents_livestock.py``) -- test input."""
    frame = ("{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:0b,"
             "ItemDropChance:1.0f,ItemRotation:0b,Motion:[0.0d,0.0d,0.0d],"
             "OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:\"%s\"}")
    cart = ("{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,"
            "Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,"
            "Rotation:[0.0f,0.0f],fall_distance:0.0d,id:\"%s\"%s}")
    painting = ("{Air:300s,Fire:0s,Invulnerable:0b,Motion:[0.0d,0.0d,0.0d],"
                "OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:\"%s\"}")
    villager = ("{AbsorptionAmount:0.0f,Age:0,AgeLocked:0b,Air:300s,"
                "Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,FoodLevel:0b,"
                "ForcedAge:0,Gossips:[],Health:20.0f,HurtTime:0s,Inventory:[],"
                "Invulnerable:0b,LastGossipDecay:0L,LastRestock:0L,LeftHanded:0b,"
                "Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,"
                "PortalCooldown:0,RestocksToday:0,VillagerDataFinalized:1b,Xp:0,"
                "attributes:[],current_impulse_context_reset_grace_time:0,"
                "fall_distance:0.0d,id:\"minecraft:villager\"}")
    animal = ("{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},"
              "DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:%s,HurtTime:0s,"
              "InLove:0,Invulnerable:0b,%sLeftHanded:0b,Motion:[0.0d,0.0d,0.0d],"
              "OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],"
              "current_impulse_context_reset_grace_time:0,fall_distance:0.0d,"
              "id:\"%s\"%s}")
    classic = ",sound_variant:\"minecraft:classic\""
    return {
        ("minecraft:item_frame", 5023): frame % "minecraft:item_frame",
        ("minecraft:glow_item_frame", 5023): frame % "minecraft:glow_item_frame",
        ("minecraft:minecart", 5023): cart % ("minecraft:minecart", ""),
        ("minecraft:chest_minecart", 5023): cart % ("minecraft:chest_minecart",
                                                    ",Items:[]"),
        ("minecraft:hopper_minecart", 5023): cart % ("minecraft:hopper_minecart",
                                                     ",Enabled:1b,Items:[]"),
        ("minecraft:painting", 5023): painting % "minecraft:painting",
        ("minecraft:villager", 5023): villager,
        ("minecraft:chicken", 5023): animal % ("4.0f", "IsChickenJockey:0b,",
                                               "minecraft:chicken", classic),
        ("minecraft:cow", 5023): animal % ("10.0f", "", "minecraft:cow", classic),
        ("minecraft:sheep", 5023): animal % ("8.0f", "", "minecraft:sheep", ""),
    }


EMPTY = _empties()
ENTITY_EMPTY = _entity_empties()


def composed(*, games=GAMES, entity_versions=(5023,), empty=None,
             entity_empty=None):
    """A contents table composed in the test, as the probe composes one in
    memory and hands it to the values as ``facts=``."""
    module = types.ModuleType("composed_contents_facts")
    module.GAMES = tuple(games)
    module.PROBED_VERSIONS = tuple(version for version, _ in games)
    module.NEWEST = module.PROBED_VERSIONS[-1] if games else None
    module.ENTITY_VERSIONS = tuple(entity_versions)
    tables = {"empty": EMPTY if empty is None else empty,
              "entity": ENTITY_EMPTY if entity_empty is None else entity_empty}

    def template(table, kind, data_version):
        text = tables[table].get((kind, data_version))
        return None if text is None else parse_snbt(text)

    module.empty = lambda kind, data_version: template("empty", kind, data_version)
    module.entity_empty = lambda kind, data_version: template("entity", kind,
                                                              data_version)
    return module


FACTS = composed()
#: A table that has read nothing, as the stand-in stands before the probe's
#: first run.
NOTHING = composed(games=(), entity_versions=(), empty={}, entity_empty={})

#: Names the values' repr spells, for eval.
NAMES = {"Stack": Stack, "Contents": Contents, "Occupant": Occupant}


def raised(call):
    """The exception ``call`` raises, or a failure that it raised none."""
    try:
        call()
    except Exception as error:  # noqa: BLE001 - the error is what is asked
        return error
    raise AssertionError(f"{call} raised nothing")


@contextlib.contextmanager
def lacking_more(extra):
    """What 26.2 (DataVersion 4903) lacks, as both the values' fast path and
    the item checks read it, with ``extra``, ``{kind: ids}``, lacking too:
    test input, so a block entity type, an entity type and a component can
    be lacking where the real 26.2 lacks none of the values' own."""
    real = item_registry.lacks

    def lacks(data_version, kind):
        found = real(data_version, kind)
        if found is None or data_version != 4903:
            return found
        return found | frozenset(extra.get(kind, ()))

    with mock.patch.object(contents, "lacks", lacks), \
            mock.patch.object(iteminfo, "lacks", lacks):
        yield


def lacking_words(name, kind, data_version=4903):
    """The item checks' refusal of ``name`` at ``data_version``, as text."""
    return str(raised(lambda: iteminfo.check_id(name, kind, data_version=data_version)))


# --------------------------------------------------------------------------
# The vendored half: what the game answered, in fixtures/contents.json
# --------------------------------------------------------------------------

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: The minecart word ``Occupant.minecart`` takes, by the cart's entity type.
CARTS = {"minecraft:minecart": "plain", "minecraft:chest_minecart": "chest",
         "minecraft:hopper_minecart": "hopper"}

#: What a path names where nothing stands at it.
ABSENT = object()


def vendored():
    """``fixtures/contents.json`` as ``contents_cases.read_contents`` reads
    it, memoized by the file's bytes: what ``tools/probe_contents.py`` read
    from the game."""
    return contents_cases.read_contents()


#: What a chunk stores beside a block entity the game saved, which the
#: fixture holds less: its position and ``keepPacked``, which
#: ``Contents.read`` sets aside.
POSITION = "{keepPacked:0b,x:7,y:-60,z:3}"


def laid_over(tag: TagCompound, case) -> TagCompound:
    """``tag`` with what entity ``case`` lays over what it writes
    (``EntityCase.laid``: what the game moves in play, given to show it
    comes back) laid over it, as the case gave it to the game."""
    if case.laid is not None:
        tag.update(parse_snbt(case.laid))
    return tag


def stored(text: str) -> TagCompound:
    """A block entity the game saved, as a chunk stores it: its text with
    :data:`POSITION` laid over it."""
    tag = parse_snbt(text)
    tag.update(parse_snbt(POSITION))
    return tag


def at(tag, path: str):
    """What ``tag`` holds at ``path`` -- its steps joined by ``/``, a list's
    index a number, as a witness names a path -- or :data:`ABSENT`."""
    for step in path.split("/"):
        if isinstance(tag, TagCompound) and step in tag:
            tag = tag[step]
        elif isinstance(tag, TagList) and step.isdigit() and int(step) < len(tag):
            tag = tag[int(step)]
        else:
            return ABSENT
    return tag


def without(tag, path: str):
    """A copy of ``tag`` with what it holds at ``path`` taken out."""
    copied = parse_snbt(to_snbt(tag))
    *steps, last = path.split("/")
    parent = at(copied, "/".join(steps)) if steps else copied
    if isinstance(parent, TagList):
        del parent[int(last)]
    else:
        del parent[last]
    return copied


def uncontained(given, found, path: str = "") -> list:
    """Each path at which ``found`` does not hold what ``given`` holds,
    compared down every compound and list, each value by its ``to_snbt``
    text: a key or an entry dropped, or a value changed or retyped."""
    where = path or "the whole"
    if isinstance(given, (TagCompound, TagList)):
        if type(found) is not type(given):
            return [where]
        if isinstance(given, TagCompound):
            steps = [(key, value, found.get(key, ABSENT)) for key, value in given.items()]
        else:
            steps = [(str(index), value, found[index] if index < len(found) else ABSENT)
                     for index, value in enumerate(given)]
        lost = []
        for step, value, there in steps:
            inner = f"{path}/{step}" if path else step
            lost += [inner] if there is ABSENT else uncontained(value, there, inner)
        return lost
    return [] if to_snbt(given) == to_snbt(found) else [where]


def listed(parts) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    parts = [str(part) for part in parts]
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"


def spelled(given: str):
    """What the constructors make of a witness's hand-written ``given``.

    What each constructor takes is read off it -- a container's stacks by
    slot, each with its name and a rocket's flight and stars, read as
    numbers and handed to ``Fireworks`` and ``Star``; a hopper's cooldown
    and a comparator's
    output; a lectern's book (``Book.read``) and the page it is open at; a
    frame's item, the side its ``Facing`` hangs it on, its turn and its two
    flags; a painting's variant and the side its ``facing``, a byte of the
    game's 2D order, hangs it on; a cart's stacks, whether it is enabled
    and whether it stands on a rail, off the ground; a villager's type --
    and the
    value is built through them, so what they refuse is raised in their
    words. Which keys that spells is the library's to say: what the value
    writes -- a block entity's ``tag()``, or an entity's ``id``, its
    placement at the cell it stands in with its ``UUID`` and its intent, as
    a case gives the game one -- must hold every key and value given
    (:func:`uncontained`). What it does not hold no constructor spells, and
    is an ``AssertionError`` naming it, never a value."""
    tag = parse_snbt(given)
    kind = str(tag["id"])

    def star(entry):
        return Star(str(entry["shape"]), tuple(int(color) for color in entry["colors"]),
                    fade=tuple(int(color) for color in entry.get("fade_colors", ())),
                    trail=bool(int(entry.get("has_trail", TagByte(0)))),
                    twinkle=bool(int(entry.get("has_twinkle", TagByte(0)))))

    def component(name, value):
        if name == "minecraft:fireworks":
            return Fireworks(int(value.get("flight_duration", TagByte(0))),
                             tuple(star(entry) for entry in value.get("explosions", ())))
        return str(value)

    def stack(entry):
        names = entry.get("components")
        return Stack(str(entry["id"]), int(entry["count"]),
                     components=None if names is None
                     else {str(name): component(str(name), value)
                           for name, value in names.items()})

    stacks = {}
    for entry in tag.get("Items", ()):
        slot = int(entry["Slot"])
        if slot in stacks:
            raise AssertionError(f"no constructor spells two stacks at slot {slot}")
        stacks[slot] = stack(entry)
    on_rail = False
    if kind in CARTS:
        value = Occupant.minecart(CARTS[kind], stacks,
                                  enabled=bool(int(tag.get("Enabled", TagByte(1)))))
        cell = tuple(math.floor(axis) for axis in tag["Pos"])
        on_rail = to_snbt(tag.get("OnGround", TagByte(1))) == "0b"
    elif kind == "minecraft:villager":
        data = tag.get("VillagerData")
        value = (Occupant.villager() if data is None
                 else Occupant.villager(str(data["type"])))
        cell = tuple(math.floor(axis) for axis in tag["Pos"])
    elif kind in LIVESTOCK:
        age = int(tag.get("Age", TagInt(0)))
        if kind == "minecraft:sheep":
            value = Occupant.sheep(SHEEP_COLORS[int(tag.get("Color", TagByte(0)))],
                                   sheared=bool(int(tag.get("Sheared", TagByte(0)))),
                                   age=age)
        else:
            variant = str(tag.get("variant", TagString("minecraft:temperate")))
            value = (Occupant.cow(age=age, variant=variant) if kind == "minecraft:cow"
                     else Occupant.chicken(age=age, variant=variant,
                                           lays_in=int(tag["EggLayTime"])))
        cell = tuple(math.floor(axis) for axis in tag["Pos"])
    elif kind in ("minecraft:item_frame", "minecraft:glow_item_frame"):
        item = tag.get("Item")
        value = Occupant.item_frame(
            None if item is None else stack(item),
            on=redstone.OPPOSITE[FACINGS[int(tag["Facing"])]],
            rotation=int(tag.get("ItemRotation", TagByte(0))),
            glow=kind == "minecraft:glow_item_frame",
            fixed=bool(int(tag.get("Fixed", TagByte(0)))),
            invisible=bool(int(tag.get("Invisible", TagByte(0)))))
        cell = tuple(int(axis) for axis in tag["block_pos"])
    elif kind == "minecraft:painting":
        value = Occupant.painting(
            str(tag["variant"]),
            on=redstone.OPPOSITE[contents._FACING_2D[int(tag["facing"])]])
        cell = tuple(int(axis) for axis in tag["block_pos"])
    elif kind == "minecraft:lectern" and "Book" in tag:
        value = Contents.lectern(Book.read(tag["Book"]), int(tag.get("Page", TagInt(0))))
    elif kind == "minecraft:hopper":
        cooldown = tag.get("TransferCooldown")
        value = Contents.hopper(stacks, cooldown=None if cooldown is None else int(cooldown))
    elif kind == "minecraft:comparator":
        value = Contents.comparator(int(tag.get("OutputSignal", TagInt(0))))
    elif kind in CONTAINERS or stacks:
        value = Contents.container(kind, stacks)
    else:
        value = Contents.empty(kind)
    if value.kind in ENTITY_KINDS:
        uuid = tag.get("UUID")
        written = TagCompound([
            ("id", TagString(value.kind)),
            *value.placement(cell, uuid=None if uuid is None
                             else tuple(int(word) for word in uuid),
                             on_rail=on_rail).items(),
            *value.intent().items()])
    else:
        written = value.tag()
    unspelled = uncontained(tag, written)
    if unspelled:
        raise AssertionError(f"no constructor spells {', '.join(unspelled)} of {kind}")
    return value


@functools.lru_cache(maxsize=None)
def probe():
    """``tools/probe_contents.py``, loaded by name as its own tests load it:
    it imports its sibling tools by bare name, so ``tools/`` is on the path
    for the import alone."""
    tools = os.path.join(_ROOT, "tools")
    sys.path.insert(0, tools)
    try:
        return importlib.import_module("probe_contents")
    finally:
        sys.path.remove(tools)


class TableTests(unittest.TestCase):
    """The kinds, the containers, the entity kinds and the component, each
    a choice held to the game's registries and the generated facts."""

    def test_every_kind_is_a_block_entity_type_the_game_has(self):
        self.assertEqual(len(KINDS), 18)
        self.assertEqual(list(KINDS), sorted(KINDS))
        self.assertLessEqual(set(KINDS), item_registry.BLOCK_ENTITY_IDS)
        self.assertEqual([kind for kind in KINDS if kind in CONTAINERS],
                         list(CONTAINERS))

    def test_each_kind_has_a_block_that_holds_it(self):
        for kind, block in contents._KIND_BLOCK.items():
            with self.subTest(kind=kind):
                self.assertEqual(kind_of(block), kind)

    def test_a_kinds_slots_are_the_generated_facts(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                slots = block_entity_of(contents._KIND_BLOCK[kind])[1]
                self.assertEqual(Contents.empty(kind).slots,
                                 None if slots < 0 else slots)
        self.assertEqual({kind: contents._SLOTS[kind] for kind in CONTAINERS},
                         {"minecraft:barrel": 27, "minecraft:blast_furnace": 3,
                          "minecraft:brewing_stand": 5, "minecraft:chest": 27,
                          "minecraft:dispenser": 9, "minecraft:dropper": 9,
                          "minecraft:furnace": 3, "minecraft:hopper": 5,
                          "minecraft:smoker": 3, "minecraft:trapped_chest": 27})

    def test_the_kinds_outside_the_containers_that_hold_items_are_named(self):
        """A crafter and a chiseled bookshelf are containers to the game (the
        generated facts give them slots), and a lectern holds its book, which
        ``LecternBlockEntity.saveAdditional`` stores as ``Book`` through the
        stack codec, while no other kind outside the containers saves a
        stack (javap, 26.3 and 26.2); every kind a comparator reads as 0
        empty is one of them."""
        slotted = {kind for kind in KINDS
                   if kind not in CONTAINERS and contents._SLOTS[kind] is not None}
        self.assertEqual(slotted, {"minecraft:chiseled_bookshelf", "minecraft:crafter"})
        self.assertEqual(list(contents._HOLDS_UNLAID),
                         sorted(slotted | {"minecraft:lectern"}))
        self.assertLessEqual(set(contents._READ_EMPTY), set(contents._HOLDS_UNLAID))

    def test_the_entities_and_the_component_are_ones_the_game_saves(self):
        self.assertEqual(list(ENTITY_KINDS), sorted(ENTITY_KINDS))
        self.assertLessEqual(set(ENTITY_KINDS),
                             item_registry.ENTITY_IDS - item_registry.UNSAVED_ENTITIES)
        self.assertLessEqual(set(COMPONENTS), item_registry.COMPONENT_IDS
                             - item_registry.TRANSIENT_COMPONENTS)
        self.assertEqual(sorted(set(contents._CART.values())
                                | {"minecraft:item_frame", "minecraft:glow_item_frame",
                                   "minecraft:painting", "minecraft:villager",
                                   "minecraft:chicken", "minecraft:cow",
                                   "minecraft:sheep"}),
                         list(ENTITY_KINDS))
        self.assertEqual(MINECART_KINDS, ("plain", "chest", "hopper"))
        self.assertEqual(LIVESTOCK, ("minecraft:chicken", "minecraft:cow",
                                     "minecraft:sheep"))

    def test_the_contents_table_spells_the_same_tuples(self):
        """The stand-in, and every composition after it, writes the three
        tuples out as this module does."""
        self.assertEqual(contents_facts.KINDS, KINDS)
        self.assertEqual(contents_facts.ENTITY_KINDS, ENTITY_KINDS)
        self.assertEqual(contents_facts.COMPONENTS, COMPONENTS)
        self.assertEqual(contents_facts.SAVE_ADDS, ("x", "y", "z"))

    def test_the_contents_table_answers_only_what_it_read(self):
        """For every DataVersion it names, an empty block entity of every
        kind, its id the kind's; for one it does not name, nothing."""
        for version in contents_facts.PROBED_VERSIONS:
            for kind in KINDS:
                found = contents_facts.empty(kind, version)
                self.assertEqual(found["id"], kind)
                found["id"] = "changed"
                self.assertEqual(contents_facts.empty(kind, version)["id"], kind,
                                 "each call gives a fresh copy")
        unread = max(contents_facts.PROBED_VERSIONS, default=5023) + 1000
        for kind in KINDS:
            self.assertIsNone(contents_facts.empty(kind, unread))
            self.assertFalse(contents_facts.carried(kind, unread))
        for kind in ENTITY_KINDS:
            self.assertIsNone(contents_facts.entity_empty(kind, unread))

    def test_the_intent_and_placement_tables_are_what_the_values_write(self):
        """The tables the probe holds to the game's templates -- each intent
        key's tag type, its value at the game's own default, each entity
        kind's placement keys -- are the keys and types the values write."""
        written = {}
        for value in (Contents.hopper([Stack("stick")], cooldown=0),
                      Contents.comparator(5)):
            written.update(value.intent())
        self.assertEqual(sorted(written), sorted(contents._INTENT))
        for key, tag in written.items():
            self.assertIsInstance(tag, contents._INTENT[key])
        self.assertEqual(len(Contents.hopper(
            cooldown=contents._DEFAULTS["TransferCooldown"]).intent()), 0)
        self.assertEqual(len(Contents.comparator(
            contents._DEFAULTS["OutputSignal"]).intent()), 0)
        written = {}
        for occupant in (Occupant.item_frame(Stack("stick"), on="up", rotation=1,
                                             fixed=True, invisible=True),
                         Occupant.minecart("hopper", [Stack("stick")], enabled=False),
                         Occupant.painting("kebab", on="east"),
                         Occupant.villager("snow"),
                         Occupant.chicken(age=-24000, lays_in=7000, variant="cold"),
                         Occupant.cow(variant="warm"),
                         Occupant.sheep("black", sheared=True)):
            written.update(occupant.intent())
        self.assertEqual(sorted(written), sorted(contents._ENTITY_INTENT))
        for key, tag in written.items():
            self.assertIsInstance(tag, contents._ENTITY_INTENT[key])
        self.assertEqual(len(Occupant.item_frame(on="up").intent()), 0)
        self.assertEqual(len(Occupant.minecart("hopper").intent()), 0)
        for variant in PAINTING_VARIANTS:
            with self.subTest(variant=variant):
                self.assertEqual(list(Occupant.painting(variant, on="north").intent()),
                                 list(contents._ALWAYS_INTENT["minecraft:painting"]))
        for villager_type in sorted(VILLAGER_KINDS):
            with self.subTest(villager_type=villager_type):
                self.assertEqual(list(Occupant.villager(villager_type).intent()),
                                 list(contents._ALWAYS_INTENT["minecraft:villager"]))
        for occupant in (Occupant.chicken(), Occupant.chicken(age=-24000),
                         Occupant.cow(), Occupant.cow(age=-100),
                         Occupant.sheep(), Occupant.sheep("black", sheared=True)):
            with self.subTest(occupant=occupant):
                self.assertEqual(sorted(occupant.intent()),
                                 sorted(contents._ALWAYS_INTENT[occupant.kind]))
        self.assertEqual({kind: keys for kind, keys in contents._ALWAYS_INTENT.items()
                          if keys}, {"minecraft:chicken": ("Age", "CanPickUpLoot",
                                                           "EggLayTime", "variant"),
                                     "minecraft:cow": ("Age", "CanPickUpLoot",
                                                       "variant"),
                                     "minecraft:painting": ("variant",),
                                     "minecraft:sheep": ("Age", "CanPickUpLoot",
                                                         "Color", "Sheared"),
                                     "minecraft:villager": ("CanPickUpLoot",
                                                            "VillagerData")})
        occupants = (Occupant.item_frame(on="up"), Occupant.item_frame(on="up", glow=True),
                     Occupant.minecart(), Occupant.minecart("chest"),
                     Occupant.minecart("hopper"), Occupant.painting("kebab", on="east"),
                     Occupant.villager(), Occupant.chicken(), Occupant.cow(),
                     Occupant.sheep())
        self.assertEqual(sorted(occupant.kind for occupant in occupants),
                         list(ENTITY_KINDS))
        for occupant in occupants:
            with self.subTest(kind=occupant.kind):
                self.assertEqual(sorted(occupant.placement((0, 0, 0), uuid=(1, 2, 3, 4))),
                                 sorted(contents._PLACEMENT[occupant.kind]))

    def test_facings_are_the_games_direction_order(self):
        self.assertIs(FACINGS, FACES)
        self.assertEqual(FACINGS, ("down", "up", "north", "south", "west", "east"))

    def test_noun_reads_the_id_as_words(self):
        """This library's own words."""
        self.assertEqual(noun("minecraft:hopper"), "a hopper")
        self.assertEqual(noun("minecraft:item_frame"), "an item frame")
        self.assertEqual(noun("minecraft:blast_furnace"), "a blast furnace")
        self.assertEqual(noun("minecraft:hopper_minecart"), "a hopper minecart")
        with self.assertRaises(TypeError):
            noun(5)

    def test_kind_of_is_the_generated_facts(self):
        self.assertEqual(kind_of("minecraft:copper_chest"), "minecraft:chest")
        self.assertEqual(kind_of("minecraft:bee_nest"), "minecraft:beehive")
        self.assertEqual(kind_of("minecraft:wither_skeleton_skull"), "minecraft:skull")
        self.assertEqual(kind_of("hopper"), "minecraft:hopper")
        self.assertIsNone(kind_of("minecraft:stone"))
        self.assertIsNone(kind_of("minecraft:hoper"))
        with self.assertRaises(TypeError):
            kind_of(None)


class StackTests(unittest.TestCase):
    """A stack's item, count and name. The refusal words pinned here are
    this library's own; an id's refusal is the item checks', passed
    through."""

    def test_an_id_the_registry_holds_is_taken_with_no_call(self):
        with mock.patch.object(iteminfo, "check_id",
                               side_effect=AssertionError("asked")):
            stack = Stack("iron_ingot", 64)
            self.assertEqual(stack.item, "minecraft:iron_ingot")
            Stack("minecraft:stick").named("Filter").with_count(3)
            Stack.for_signal("iron_ingot", 3, slots=5)
            Contents.hopper([stack], cooldown=0)
            Occupant.minecart("hopper", [stack])
            Occupant.item_frame(Stack("stick"), on="north")
            self.assertEqual(Contents.chest([stack]).count("iron_ingot"), 64)

    def test_any_other_id_goes_to_the_item_checks_and_is_kept_as_they_spell_it(self):
        with mock.patch.object(iteminfo, "check_id",
                               wraps=iteminfo.check_id) as asked:
            stack = Stack(":stick", 2)
        asked.assert_called_once_with(":stick", "item", data_version=None)
        self.assertEqual(stack.item, "minecraft:stick")
        self.assertEqual(stack, Stack("stick", 2))
        self.assertEqual(stack.canonical(), Stack("stick", 2).canonical())

    def test_an_item_the_game_lacks_is_the_item_checks_refusal(self):
        for name in ("minecraft:iron", "minecraft:air", "Minecraft:Stick",
                     "minecraft:redstone_wire", 5):
            with self.subTest(name=name):
                ours = raised(lambda: Stack(name))
                theirs = raised(lambda: iteminfo.check_item(name))
                self.assertIs(type(ours), type(theirs))
                self.assertEqual(str(ours), str(theirs))

    def test_a_count_is_a_whole_number_up_to_the_stack_size(self):
        for count in (1.5, "64", True, None):
            with self.subTest(count=count):
                error = raised(lambda: Stack("iron_ingot", count))
                self.assertIsInstance(error, TypeError)
                self.assertEqual(str(error),
                                 f"a stack's count is a whole number, not {count!r}")
        for count in (0, -1):
            with self.subTest(count=count):
                error = raised(lambda: Stack("iron_ingot", count))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a stack holds at least one item, "
                                             f"not {count}: leave the slot out")
        for item, most in (("iron_ingot", 64), ("ender_pearl", 16),
                           ("iron_sword", 1)):
            with self.subTest(item=item):
                self.assertEqual(Stack(item, most).count, most)
                self.assertEqual(Stack(item).max_size, most)
                error = raised(lambda: Stack(item, most + 1))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a stack of minecraft:{item} is at "
                                             f"most {most}, not {most + 1}")

    def test_a_component_no_case_carries_is_refused(self):
        for name in ("minecraft:lore", "lore"):
            with self.subTest(name=name):
                error = raised(lambda: Stack("stick", components={name: "x"}))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), "minecraft:lore is a component no "
                                 "contents case carries, so nothing here writes "
                                 "it until tools/probe_contents.py reads one "
                                 "from the game")
        for name in ("minecraft:creative_slot_lock", "minecraft:no_such_component"):
            with self.subTest(name=name):
                ours = raised(lambda: Stack("stick", components={name: "x"}))
                self.assertIsInstance(ours, IllegalItem)
                self.assertEqual(str(ours),
                                 str(raised(lambda: iteminfo.check_component(name))))
        error = raised(lambda: Stack("stick", components=["minecraft:custom_name"]))
        self.assertIsInstance(error, TypeError)

    def test_a_name_is_text(self):
        for value in (5, None, b"Filter"):
            with self.subTest(value=value):
                error = raised(lambda: Stack("stick").named(value))
                self.assertIsInstance(error, TypeError)
                self.assertEqual(str(error),
                                 f"minecraft:custom_name is text, not {value!r}")
        error = raised(lambda: Stack("stick", components={"custom_name": 7}))
        self.assertIsInstance(error, TypeError)

    def test_a_name_its_canonical_text_cannot_keep_on_one_line_is_refused(self):
        """SNBT escapes every C0 control and writes DEL, the C1 controls, the
        line and paragraph separators and lone surrogates as they stand, so
        those would break the one line a canonical text is."""
        for ch in ("\x7f", "\x85", "\x9f", " ", " ", "\ud800", "\udfff"):
            with self.subTest(code=hex(ord(ch))):
                name = f"Key{ch}"
                error = raised(lambda: Stack("stick").named(name))
                self.assertIsInstance(error, NBTError)
                self.assertTrue(str(error).startswith(
                    f"minecraft:custom_name {name!r} holds U+{ord(ch):04X}, "),
                    str(error))
        for name in ("tab\there", "two\nlines", "Filtre é ☃", 'say "hi" \\ there'):
            with self.subTest(name=name):
                text = Stack("stick").named(name).canonical()
                self.assertEqual(text.splitlines(), [text])
                self.assertEqual(parse_snbt(text)["components"]
                                 ["minecraft:custom_name"], name)

    def test_a_bare_name_is_minecrafts_and_named_sets_the_name(self):
        stack = Stack("stick")
        self.assertEqual((stack.item, stack.count, stack.components, stack.name),
                         ("minecraft:stick", 1, (), None))
        named = stack.named("Filter")
        self.assertEqual(named.name, "Filter")
        self.assertEqual(named.components, (("minecraft:custom_name", "Filter"),))
        self.assertEqual(named.with_count(5).name, "Filter")
        self.assertEqual(named.with_count(5).count, 5)
        self.assertEqual(named.named("Key").name, "Key")
        self.assertEqual(Stack("stick", components={"custom_name": "Filter"}), named)
        error = raised(lambda: Stack("stick", components={
            "custom_name": "a", "minecraft:custom_name": "b"}))
        self.assertIsInstance(error, NBTError)

    def test_a_stack_is_an_immutable_value(self):
        stack = Stack("paper", 3).named("Filtre é ☃")
        self.assertEqual(stack, Stack("minecraft:paper", 3).named("Filtre é ☃"))
        self.assertEqual(hash(stack), hash(Stack("paper", 3).named("Filtre é ☃")))
        self.assertNotEqual(stack, Stack("paper", 3))
        self.assertNotEqual(stack, Stack("paper", 2).named("Filtre é ☃"))
        self.assertEqual(pickle.loads(pickle.dumps(stack)), stack)
        self.assertIs(copy.copy(stack), stack)
        self.assertIs(copy.deepcopy(stack), stack)
        with self.assertRaises(AttributeError):
            stack.count = 4
        with self.assertRaises(AttributeError):
            del stack.item

    def test_repr_rebuilds_the_stack(self):
        """This library's own text, held to rebuild the value."""
        self.assertEqual(repr(Stack("iron_ingot", 64)),
                         "Stack('minecraft:iron_ingot', 64)")
        self.assertEqual(repr(Stack("stick").named("Filter")),
                         "Stack('minecraft:stick').named('Filter')")
        for stack in (Stack("iron_ingot", 64), Stack("stick").named("Filter"),
                      Stack("paper", 3).named('say "hi" \\ there')):
            self.assertEqual(eval(repr(stack), NAMES), stack)

    def test_describe_and_canonical(self):
        """This library's own texts."""
        self.assertEqual(Stack("iron_ingot", 64).describe(), "64 iron_ingot")
        self.assertEqual(Stack("stick").named("Filter").describe(),
                         "1 stick named 'Filter'")
        self.assertEqual(Stack("iron_ingot", 64).canonical(),
                         '{count:64,id:"minecraft:iron_ingot"}')
        self.assertEqual(Stack("stick").named("Filter").canonical(),
                         '{components:{"minecraft:custom_name":"Filter"},count:1,'
                         'id:"minecraft:stick"}')

    def test_read_takes_back_what_nbt_writes(self):
        for stack in (Stack("iron_ingot", 64), Stack("ender_pearl", 16),
                      Stack("stick").named("Key"), Stack("water_bucket")):
            for version, _ in GAMES:
                with self.subTest(stack=stack, version=version):
                    written = stack.nbt(version, facts=FACTS)
                    self.assertIsInstance(written["count"], TagInt)
                    self.assertEqual(Stack.read(written), stack)
                    written["Slot"] = TagByte(3)
                    self.assertEqual(Stack.read(written), stack)

    def test_read_refuses_what_no_stack_here_writes(self):
        for text in ('{count:1b,id:"minecraft:stick"}',
                     '{id:"minecraft:stick"}',
                     '{count:1,id:"minecraft:stick",tag:{}}',
                     '{count:1,components:{"minecraft:lore":["x"]},id:"minecraft:stick"}',
                     '{count:1,components:{"minecraft:custom_name":{text:"x"}},'
                     'id:"minecraft:stick"}',
                     '{count:65,id:"minecraft:stick"}',
                     '{count:1,id:"minecraft:iron"}',
                     '{count:1,id:5}'):
            with self.subTest(text=text):
                with self.assertRaises(NBTError):
                    Stack.read(parse_snbt(text))
        with self.assertRaises(NBTError):
            Stack.read(TagList([]))

    # -- an id refused: the item checks' refusal, passed through unchanged ----

    def assertRefusedAs(self, call, kind, words, suggestions=()):
        """``call`` raises the item checks' ``IllegalItem``, its one fault
        ``words``, held to ``kind``'s registry and suggesting
        ``suggestions``."""
        error = raised(call)
        self.assertIs(type(error), IllegalItem, str(error))
        self.assertEqual(str(error), words)
        self.assertEqual(error.faults, [words])
        self.assertEqual(error.kind, kind)
        self.assertEqual(error.suggestions, tuple(suggestions))

    def test_an_item_the_game_does_not_have_is_refused_in_the_item_checks_words(self):
        """A misspelled item with the nearest real ones, a block named as an
        item with the item it makes, another namespace, a name the game
        cannot read with its lowercase spelling, each named whole however it
        was given. The words are this library's own, the item checks'; the
        game in them is the generated registry's."""
        game = item_registry.GAME_VERSION
        misspelled = (f"minecraft:enderpearl is not an item Minecraft {game} has, so the "
                      f"game would read it as nothing; nearest: minecraft:ender_pearl, "
                      f"minecraft:ender_eye, minecraft:emerald")
        nearest = ("minecraft:ender_pearl", "minecraft:ender_eye", "minecraft:emerald")
        for label, call, words, suggestions in (
                ("a stack", lambda: Stack("minecraft:enderpearl"), misspelled, nearest),
                ("a bare name", lambda: Stack("enderpearl", 16), misspelled, nearest),
                ("a container's count", lambda: Contents.chest().count("enderpearl"),
                 misspelled, nearest),
                ("a frame's count", lambda: Occupant.item_frame(on="up").count(
                    "minecraft:enderpearl"), misspelled, nearest),
                ("a cart's count", lambda: Occupant.minecart("hopper").count(
                    "minecraft:enderpearl"), misspelled, nearest),
                ("a block", lambda: Stack("minecraft:redstone_wire"),
                 "minecraft:redstone_wire is a block, not an item: the item it makes "
                 "is minecraft:redstone",
                 ("minecraft:redstone", "minecraft:redstone_ore",
                  "minecraft:redstone_torch")),
                ("another namespace", lambda: Stack("create:gear"),
                 f"create:gear is not an item Minecraft {game} has: only the game's "
                 f"own ids are read here", ()),
                ("unreadable", lambda: Stack("Minecraft:Stick"),
                 "'Minecraft:Stick' is not an id the game can read: an id is a "
                 "lowercase namespace and path, of a-z, 0-9, '_', '-' and '.', with "
                 "'/' in the path too", ("minecraft:stick",))):
            with self.subTest(label=label):
                self.assertRefusedAs(call, "item", words, suggestions)
        self.assertTrue(str(raised(lambda: Stack("iron"))).startswith(
            "minecraft:iron is not an item"), "the witness w.unknown_item's words")

    def test_no_stack_holds_air_in_the_item_checks_words(self):
        """The empty stack's item is no item a slot holds, and cave and void
        air are blocks the game makes no item of. The words are this
        library's own, the item checks'."""
        for name, words in (
                ("minecraft:air", "minecraft:air is the item of an empty stack, which "
                                  "no slot holds: the game's item codec refuses it"),
                ("air", "minecraft:air is the item of an empty stack, which no slot "
                        "holds: the game's item codec refuses it"),
                ("minecraft:cave_air", "minecraft:cave_air is a block the game makes "
                                       "no item of, so no stack holds it"),
                ("minecraft:void_air", "minecraft:void_air is a block the game makes "
                                       "no item of, so no stack holds it")):
            with self.subTest(name=name):
                self.assertRefusedAs(lambda: Stack(name), "item", words)
                self.assertRefusedAs(lambda: Stack(name, 1, components={
                    "custom_name": "Filter"}), "item", words)

    def test_a_component_the_game_does_not_save_is_refused_in_the_item_checks_words(self):
        """One the game lacks, one it never saves, and one only an older game
        read had. The words are this library's own, the item checks'; the
        games in them are the generated registry's."""
        game = item_registry.GAME_VERSION
        older = item_registry.last_held("component", "minecraft:swing_animation")
        self.assertIsNotNone(older, "an older game read had a component the newest lacks")
        for name, words in (
                ("minecraft:no_such_component",
                 f"minecraft:no_such_component is not a data component Minecraft "
                 f"{game} has, so the game would read it as nothing"),
                ("minecraft:creative_slot_lock",
                 "minecraft:creative_slot_lock is a data component the game never "
                 "saves, so a stack written with it does not load as written"),
                ("swing_animation",
                 f"minecraft:swing_animation is not a data component Minecraft {game} "
                 f"has; Minecraft {item_registry.game_of(older)} (DataVersion "
                 f"{older}) had one by that name")):
            with self.subTest(name=name):
                self.assertRefusedAs(lambda: Stack("stick", components={name: "Key"}),
                                     "component", words)

    def test_an_item_an_older_chunks_game_lacks_is_refused_in_the_item_checks_words(self):
        """Stored at the DataVersion of a game that lacks it, by a stack and
        by every container value holding one. The words are this library's
        own, the item checks'; the games in them are the generated
        registry's."""
        older = item_registry.VERSIONS[0]
        lacking = sorted(item_registry.lacks(older, "item"))[0]
        words = (f"{lacking} is an item Minecraft {item_registry.GAME_VERSION} has and "
                 f"Minecraft {item_registry.game_of(older)} (DataVersion {older}) does "
                 f"not, so a chunk at DataVersion {older} would read it as nothing")
        self.assertIn(older, contents_facts.PROBED_VERSIONS)
        stack = Stack(lacking)
        for label, call in (
                ("a stack", lambda: stack.nbt(older)),
                ("a chest", lambda: Contents.chest([Stack("stick"), stack]).nbt(older)),
                ("a hopper", lambda: Contents.hopper({4: stack}, cooldown=0).nbt(older)),
                ("a furnace", lambda: Contents.furnace(output=stack).nbt(older))):
            with self.subTest(label=label):
                self.assertRefusedAs(call, "item", words)
        self.assertEqual(Contents.chest([stack]).missing(older), (words,))
        self.assertEqual(Occupant.minecart("chest", [stack]).missing(older), (words,))
        self.assertEqual(Occupant.item_frame(stack, on="west").missing(older), (words,))
        newest = contents_facts.NEWEST
        self.assertEqual(to_snbt(stack.nbt(newest)), stack.canonical())


class ArithmeticTests(unittest.TestCase):
    """What a comparator reads, through the static model: the values build
    on ``redstone.container_strength`` and ``least_count`` and restate
    neither."""

    def test_a_reading_is_the_static_models_over_each_stacks_count_and_size(self):
        fills = (
            ([(0, Stack("iron_ingot", 23))], 5),
            ([(0, Stack("iron_ingot", 64)), (13, Stack("ender_pearl", 16)),
              (26, Stack("water_bucket"))], 27),
            ([(4, Stack("iron_ingot", 64))], 9),
            ([(2, Stack("stick").named("Filter")), (0, Stack("ender_pearl", 5))], 5),
        )
        for items, slots in fills:
            with self.subTest(items=items, slots=slots):
                stacks = [(stack.count, item_registry.max_stack_size(stack.item))
                          for _, stack in sorted(items, key=lambda entry: entry[0])]
                self.assertEqual(container_signal(items, slots),
                                 redstone.container_strength(stacks, slots))

    def test_the_fills_the_game_answered_read_as_it_did(self):
        """``tests/test_redstone.py``'s ``ContainerStrengthTests.ANSWERED``:
        fills the game's own ``getRedstoneSignalFromContainer`` read in the
        26.3 jar, here as the stacks that make them."""
        sticks = [Stack("stick").named("Filter")] * 4
        self.assertEqual(Contents.hopper([Stack("iron_ingot", 41), *sticks]).signal(), 2)
        self.assertEqual(Contents.hopper([Stack("iron_ingot", 42), *sticks]).signal(), 3)
        self.assertEqual(Contents.dropper([Stack("stone", 64)]).signal(), 2)
        self.assertEqual(Contents.furnace(input=Stack("iron_ingot", 64)).signal(), 5)
        self.assertEqual(Contents.brewing_stand(fuel=Stack("blaze_powder", 64)).signal(), 3)
        self.assertEqual(Contents.barrel([Stack("iron_sword")]).signal(), 1)
        self.assertEqual(Contents.container("minecraft:copper_chest",
                                            [Stack("stone", 64)]).signal(), 1)
        self.assertEqual(Contents.chest().signal(), 0)

    def test_a_stacks_size_is_its_items(self):
        sword = container_signal([(0, Stack("iron_sword"))], 5)
        self.assertEqual(sword, redstone.container_strength([(1, 1)], 5))
        self.assertNotEqual(sword, redstone.container_strength([(1, 64)], 5))

    def test_the_slots_are_summed_in_slot_order_whatever_order_they_come_in(self):
        items = {13: Stack("ender_pearl", 3), 0: Stack("iron_ingot", 7),
                 26: Stack("water_bucket")}
        with mock.patch.object(contents, "container_strength",
                               wraps=redstone.container_strength) as summed:
            container_signal(list(items.items()), 27)
        summed.assert_called_once_with([(7, 64), (3, 16), (1, 1)], 27)

    def test_container_signal_refuses_what_no_container_holds(self):
        """The refusals of ``slots`` are ``container_strength``'s; the words
        for the stacks are this library's own."""
        for slots in (0, -3, 2.0, None):
            with self.subTest(slots=slots):
                ours = raised(lambda: container_signal([], slots))
                theirs = raised(lambda: redstone.container_strength([], slots))
                self.assertEqual((type(ours), str(ours)), (type(theirs), str(theirs)))
        stack = Stack("iron_ingot")
        self.assertEqual(str(raised(lambda: container_signal([(0, stack), (0, stack)], 5))),
                         "slot 0 holds one stack, and two were given")
        self.assertEqual(str(raised(lambda: container_signal([(5, stack)], 5))),
                         "a container of 5 slots has slots 0..4, not 5")
        self.assertEqual(str(raised(lambda: container_signal([(-1, stack)], 5))),
                         "a container of 5 slots has slots 0..4, not -1")
        self.assertIsInstance(raised(lambda: container_signal([stack], 5)), TypeError)
        for slot in ("0", True, 1.0):
            with self.subTest(slot=slot):
                error = raised(lambda: container_signal([(slot, stack)], 5))
                self.assertIsInstance(error, TypeError)
                self.assertEqual(str(error), f"a slot is a whole number, not {slot!r}")
        self.assertIsInstance(raised(lambda: container_signal(5, 5)), TypeError)

    def test_for_signal_packs_the_fewest_items_full_stacks_first(self):
        for item, slots in (("iron_ingot", 5), ("iron_ingot", 27),
                            ("ender_pearl", 9), ("iron_ingot", 3)):
            size = item_registry.max_stack_size(f"minecraft:{item}")
            for level in range(16):
                with self.subTest(item=item, slots=slots, level=level):
                    stacks = Stack.for_signal(item, level, slots=slots)
                    total = redstone.least_count(level, slots=slots, stack=size)
                    self.assertEqual(sum(stack.count for stack in stacks), total)
                    self.assertTrue(all(stack.count == size for stack in stacks[:-1]))
                    self.assertEqual(container_signal(list(enumerate(stacks)), slots),
                                     level)
                    if level == 0:
                        self.assertEqual(stacks, ())

    def test_for_signal_hand_values(self):
        """A hopper of 64-stacks reads 2 at 23 items, 3 at 46, 15 at 320
        (the static model's hand values)."""
        self.assertEqual(Stack.for_signal("iron_ingot", 2, slots=5),
                         (Stack("iron_ingot", 23),))
        self.assertEqual(Stack.for_signal("iron_ingot", 3, slots=5),
                         (Stack("iron_ingot", 46),))
        self.assertEqual(Stack.for_signal("iron_ingot", 15, slots=5),
                         (Stack("iron_ingot", 64),) * 5)

    def test_for_signal_keeps_a_stacks_components_and_not_its_count(self):
        stacks = Stack.for_signal(Stack("stick", 9).named("Key"), 2, slots=5)
        self.assertEqual(stacks, (Stack("stick", 23).named("Key"),))

    def test_for_signal_refuses_in_least_counts_words(self):
        for item, level, slots in (("water_bucket", 2, 5), ("iron_ingot", 16, 5),
                                   ("iron_ingot", 3, 0), ("iron_ingot", True, 5)):
            with self.subTest(item=item, level=level, slots=slots):
                ours = raised(lambda: Stack.for_signal(item, level, slots=slots))
                size = item_registry.max_stack_size(f"minecraft:{item}")
                theirs = raised(lambda: redstone.least_count(level, slots=slots,
                                                             stack=size))
                self.assertEqual((type(ours), str(ours)), (type(theirs), str(theirs)))

    def test_each_value_reads_by_its_kind(self):
        filled = Contents.chest([Stack("iron_ingot", 64), None, Stack("ender_pearl", 16)])
        self.assertEqual(filled.signal(), container_signal(filled.items, 27))
        for kind in ("minecraft:crafter", "minecraft:chiseled_bookshelf"):
            self.assertEqual(Contents.empty(kind).signal(), 0)
        for kind in ("minecraft:comparator", "minecraft:lectern", "minecraft:bell",
                     "minecraft:daylight_detector", "minecraft:beehive",
                     "minecraft:skull"):
            self.assertIsNone(Contents.empty(kind).signal())
        self.assertIsNone(Contents.comparator(5).signal())
        self.assertEqual(Occupant.item_frame(on="north").signal(), 0)
        for turned in range(8):
            self.assertEqual(Occupant.item_frame(Stack("stick"), on="up",
                                                 rotation=turned).signal(), turned + 1)
        held = [Stack("iron_ingot", 64), None, Stack("ender_pearl", 16)]
        self.assertEqual(Occupant.minecart("chest", held).signal(),
                         container_signal(list(enumerate(held))[::2], 27))
        self.assertEqual(Occupant.minecart("hopper", held[:1]).signal(),
                         container_signal([(0, held[0])], 5))
        self.assertIsNone(Occupant.minecart().signal())

    # -- the comparator sweep, as the game read it (fixtures/contents.json) ---

    def sweep(self):
        """The sweep's rows by ``(kind, item)``: ``{total: readings}``, a
        reading a game, oldest first."""
        rows = {}
        for row in vendored().signals:
            rows.setdefault((row.kind, row.item), {})[row.total] = row.readings
        return rows

    def test_every_row_of_the_sweep_reads_as_the_game_read_it(self):
        """Each container of the sweep holding each item, its total laid as
        full stacks from slot 0 and the rest last, as the probe filled the
        game's own block entity: every row's reading at every game is
        ``container_signal``'s."""
        fixture = vendored()
        asked = contents_cases.signal_rows()
        self.assertEqual(len(fixture.signals), len(asked))
        moved = next((index for index, row in enumerate(fixture.signals)
                      if row[:3] != asked[index]), None)
        self.assertIsNone(moved, "every row is one the corpus asks, in its order")
        for row in fixture.signals:
            with self.subTest(kind=row.kind, item=row.item, total=row.total):
                slots = Contents.empty(row.kind).slots
                stack = Stack(row.item)
                full, left = divmod(row.total, stack.max_size)
                laid = [(slot, stack.with_count(stack.max_size)) for slot in range(full)]
                if left:
                    laid.append((full, stack.with_count(left)))
                self.assertEqual(row.readings,
                                 (container_signal(laid, slots),) * len(fixture.games))

    def test_the_fewest_items_for_each_level_are_the_ones_the_game_read_it_at(self):
        """For each level a container of an item reads, the least total the
        game read it at -- the total just below it a row too, read lower --
        is what ``for_signal`` packs, full stacks from slot 0. And for a
        container whose single items move it past a level, which the sweep
        asked at every total, each level the game never read is refused,
        naming the levels it did; those words are the static model's."""
        exhaustive = 0
        games = vendored().games
        for (kind, item), readings in self.sweep().items():
            slots, size = Contents.empty(kind).slots, Stack(item).max_size
            for index, (version, _) in enumerate(games):
                by_total = {total: read[index] for total, read in readings.items()}
                order = [by_total[total] for total in sorted(by_total)]
                with self.subTest(kind=kind, item=item, version=version):
                    self.assertEqual(order, sorted(order), "a reading never falls")
                    levels = sorted(set(order))
                    self.assertEqual((levels[0], by_total[0]), (0, 0))
                    for level in levels[1:]:
                        least = min(total for total, read in by_total.items()
                                    if read == level)
                        self.assertLess(by_total[least - 1], level)
                        stacks = Stack.for_signal(item, level, slots=slots)
                        self.assertEqual(sum(stack.count for stack in stacks), least)
                        self.assertEqual({stack.count for stack in stacks[:-1]} - {size},
                                         set())
                    if sorted(by_total) != list(range(slots * size + 1)):
                        self.assertEqual(levels, list(range(16)))
                        continue
                    exhaustive += 1
                    for level in sorted(set(range(16)) - set(levels)):
                        error = raised(lambda: Stack.for_signal(item, level, slots=slots))
                        self.assertIs(type(error), NBTError)
                        self.assertEqual(str(error), f"{slots} slots of {size}-stacks "
                                                     f"never read {level}: they read "
                                                     f"{listed(levels)}")
        self.assertGreater(exhaustive, 0, "a container whose items jump levels was asked")


class ContentsTests(unittest.TestCase):
    """The constructors, what each value holds, and the refusals in this
    library's own words."""

    def test_every_constructor_gives_its_kind_and_slots(self):
        made = {
            "minecraft:hopper": Contents.hopper(),
            "minecraft:chest": Contents.chest(),
            "minecraft:trapped_chest": Contents.trapped_chest(),
            "minecraft:barrel": Contents.barrel(),
            "minecraft:dropper": Contents.dropper(),
            "minecraft:dispenser": Contents.dispenser(),
            "minecraft:furnace": Contents.furnace(),
            "minecraft:smoker": Contents.furnace(kind="smoker"),
            "minecraft:blast_furnace": Contents.furnace(kind="minecraft:blast_furnace"),
            "minecraft:brewing_stand": Contents.brewing_stand(),
            "minecraft:comparator": Contents.comparator(),
        }
        for kind, value in made.items():
            with self.subTest(kind=kind):
                self.assertEqual(value.kind, kind)
                self.assertEqual(value.slots, contents._SLOTS[kind])
                self.assertEqual(value, Contents.empty(kind))
                self.assertEqual(value.items, ())
                self.assertFalse(value.raw)
        for kind in KINDS:
            self.assertEqual(Contents.empty(kind).canonical(), "{}")
        self.assertEqual(Contents.empty("hopper").kind, "minecraft:hopper")
        self.assertEqual(Contents.empty("minecraft:copper_chest").kind,
                         "minecraft:chest")
        self.assertEqual(Contents.empty("minecraft:skeleton_skull").kind,
                         "minecraft:skull")

    def test_items_are_laid_in_their_slots(self):
        ingot, pearl = Stack("iron_ingot", 64), Stack("ender_pearl", 16)
        self.assertEqual(Contents.chest([ingot, None, pearl]).items,
                         ((0, ingot), (2, pearl)))
        self.assertEqual(Contents.chest({26: pearl, 0: ingot}).items,
                         ((0, ingot), (26, pearl)))
        furnace = Contents.furnace(input=ingot, output=Stack("iron_ingot", 3))
        self.assertEqual(furnace.items, ((0, ingot), (2, Stack("iron_ingot", 3))))
        stand = Contents.brewing_stand(bottles=(None, Stack("potion")),
                                       ingredient=Stack("nether_wart"),
                                       fuel=Stack("blaze_powder", 2))
        self.assertEqual([slot for slot, _ in stand.items], [1, 3, 4])
        self.assertEqual(Contents.container("minecraft:hopper", [ingot]),
                         Contents.hopper([ingot]))

    def test_items_are_stack_values(self):
        for items in (5, "abc", [5], (Stack("stick"), "x"), {0: 5}, {0: None}):
            with self.subTest(items=items):
                error = raised(lambda: Contents.chest(items))
                self.assertIsInstance(error, TypeError)
                bad = items if items in (5, "abc") else (
                    list(items.values())[0] if isinstance(items, dict) else
                    next(entry for entry in items if not isinstance(entry, Stack)))
                self.assertEqual(str(error), f'items are Stack values, as '
                                             f'Stack("iron_ingot", 64), not {bad!r}')
        for slot in ("0", 1.0, True):
            with self.subTest(slot=slot):
                error = raised(lambda: Contents.chest({slot: Stack("stick")}))
                self.assertIsInstance(error, TypeError)
                self.assertEqual(str(error), f"a slot is a whole number, not {slot!r}")
        error = raised(lambda: Contents.hopper(Stack("stick")))
        self.assertIsInstance(error, TypeError)
        self.assertIn("not one Stack", str(error))
        self.assertIsInstance(raised(lambda: Contents.furnace(input="coal")), TypeError)

    def test_a_slot_past_the_container_is_refused(self):
        stack = Stack("stick")
        self.assertEqual(str(raised(lambda: Contents.hopper({7: stack}))),
                         "a hopper has 5 slots, 0..4, not 7")
        self.assertEqual(str(raised(lambda: Contents.hopper({-1: stack}))),
                         "a hopper has 5 slots, 0..4, not -1")
        self.assertEqual(str(raised(lambda: Contents.dropper([None] * 9 + [stack]))),
                         "a dropper has 9 slots, 0..8, not 9")
        self.assertEqual(Contents.hopper([None] * 4 + [stack]).items, ((4, stack),))

    def test_more_stacks_than_slots_are_refused(self):
        self.assertEqual(str(raised(lambda: Contents.hopper([Stack("stick")] * 6))),
                         "a hopper has 5 slots, and 6 stacks were given")
        self.assertEqual(str(raised(lambda: Contents.hopper(
            {slot: Stack("stick") for slot in range(6)}))),
            "a hopper has 5 slots, and 6 stacks were given")

    def test_a_brewing_stand_holds_three_bottles(self):
        error = raised(lambda: Contents.brewing_stand(bottles=[Stack("potion")] * 4))
        self.assertIsInstance(error, NBTError)
        self.assertEqual(str(error), "a brewing stand holds three bottles, not 4")
        for bottles in (Stack("potion"), {0: Stack("potion")}, "potion", None):
            with self.subTest(bottles=bottles):
                error = raised(lambda: Contents.brewing_stand(bottles=bottles))
                self.assertIsInstance(error, TypeError)
                self.assertEqual(str(error), f"bottles are a list or tuple of up to "
                                             f"three Stack values or None, not "
                                             f"{bottles!r}")

    def test_a_name_holding_no_block_entity_and_a_kind_no_case_reads(self):
        self.assertEqual(str(raised(lambda: Contents.empty("minecraft:stone"))),
                         "minecraft:stone holds no block entity")
        self.assertEqual(str(raised(lambda: Contents.empty("stone"))),
                         "minecraft:stone holds no block entity")
        for block, kind in (("minecraft:jukebox", "minecraft:jukebox"),
                            ("minecraft:shulker_box", "minecraft:shulker_box"),
                            ("minecraft:oak_sign", "minecraft:sign")):
            with self.subTest(block=block):
                expected = (f"{block} holds a {kind} block entity, which no "
                            f"contents case reads from the game, so nothing here "
                            f"writes it: add it to contents.KINDS and rerun "
                            f"tools/probe_contents.py")
                self.assertEqual(str(raised(lambda: Contents.empty(block))), expected)
                self.assertEqual(str(raised(lambda: Contents.container(block))),
                                 expected)
        self.assertIsInstance(raised(lambda: Contents.empty(None)), TypeError)

    def test_a_container_of_a_kind_with_no_items_is_refused(self):
        """A kind that holds no items says so, and one whose items no
        contents case lays -- a crafter's, a chiseled bookshelf's -- says
        that instead, while a lectern, whose book ``Contents.lectern``
        lays, points there: every kind outside the containers is one of the
        three. The words are this library's own."""
        unlaid = ("holds items, and no contents case lays any in one, so "
                  "nothing here writes them")
        for name, words in (("minecraft:comparator", "a comparator holds no items"),
                            ("minecraft:skeleton_skull", "a skull holds no items"),
                            ("minecraft:bell", "a bell holds no items"),
                            ("minecraft:crafter", f"a crafter {unlaid}"),
                            ("minecraft:chiseled_bookshelf",
                             f"a chiseled bookshelf {unlaid}"),
                            ("minecraft:lectern",
                             "a lectern holds a book, which Contents.lectern writes")):
            with self.subTest(name=name):
                error = raised(lambda: Contents.container(name))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), words)
        for kind in KINDS:
            if kind in CONTAINERS:
                continue
            with self.subTest(kind=kind):
                words = ("holds a book, which Contents.lectern writes"
                         if kind == "minecraft:lectern"
                         else unlaid if kind in contents._HOLDS_UNLAID else "holds no items")
                self.assertEqual(str(raised(lambda: Contents.container(kind))),
                                 f"{noun(kind)} {words}")

    def test_a_furnaces_kind_is_one_of_three(self):
        for kind in ("minecraft:campfire", "minecraft:hopper", 5, None):
            with self.subTest(kind=kind):
                error = raised(lambda: Contents.furnace(kind=kind))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a furnace's kind is minecraft:furnace, "
                                             f"minecraft:smoker or "
                                             f"minecraft:blast_furnace, not {kind!r}")

    def test_a_comparators_output_is_0_to_15(self):
        for output in (16, -1, True, "5", 2.0):
            with self.subTest(output=output):
                error = raised(lambda: Contents.comparator(output))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a comparator outputs 0..15, not {output!r}")
        self.assertEqual(Contents.comparator(15).output, 15)

    def test_a_hoppers_cooldown_is_a_whole_number_of_ticks(self):
        for cooldown in (1.5, True, 2 ** 31, -2 ** 31 - 1, "8"):
            with self.subTest(cooldown=cooldown):
                error = raised(lambda: Contents.hopper(cooldown=cooldown))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a hopper's cooldown is a whole number "
                                             f"of game ticks, not {cooldown!r}")
        self.assertEqual(Contents.hopper(cooldown=2 ** 31 - 1).cooldown, 2 ** 31 - 1)

    def test_the_games_own_values_are_no_intent(self):
        self.assertEqual(Contents.hopper(cooldown=-1), Contents.hopper())
        self.assertEqual(Contents.hopper(), Contents.empty("minecraft:hopper"))
        self.assertIsNone(Contents.hopper(cooldown=-1).cooldown)
        self.assertEqual(Contents.hopper(cooldown=0).cooldown, 0)
        self.assertNotEqual(Contents.hopper(cooldown=0), Contents.hopper())
        self.assertEqual(Contents.comparator(0), Contents.empty("minecraft:comparator"))
        self.assertEqual(Contents.comparator().output, 0)
        self.assertIsNone(Contents.chest().cooldown)
        self.assertIsNone(Contents.chest().output)
        self.assertEqual(len(Contents.hopper().intent()), 0)

    def test_intent_and_tag_are_typed_as_the_game_reads_them(self):
        """The tag types are the game's; the SNBT text pinned for the
        comparator's tag is this library's own."""
        value = Contents.hopper([None, Stack("iron_ingot", 64)], cooldown=0)
        intent = value.intent()
        self.assertEqual(list(intent), ["Items", "TransferCooldown"])
        self.assertIsInstance(intent["TransferCooldown"], TagInt)
        entry = intent["Items"][0]
        self.assertEqual(list(entry), ["Slot", "count", "id"])
        self.assertIsInstance(entry["Slot"], TagByte)
        self.assertEqual(int(entry["Slot"]), 1)
        tag = value.tag()
        self.assertEqual(list(tag), ["Items", "TransferCooldown", "id"])
        self.assertEqual(tag["id"], "minecraft:hopper")
        self.assertEqual(to_snbt(Contents.comparator(5).tag()),
                         '{OutputSignal:5,id:"minecraft:comparator"}')

    def test_canonical_text(self):
        """This library's own text: the intent as SNBT."""
        self.assertEqual(Contents.empty("minecraft:bell").canonical(), "{}")
        self.assertEqual(Contents.hopper([Stack("iron_ingot", 64)]).canonical(),
                         '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}]}')
        self.assertEqual(Contents.comparator(5).canonical(), "{OutputSignal:5}")
        self.assertEqual(Contents.hopper(cooldown=0).canonical(),
                         "{TransferCooldown:0}")

    def test_describe(self):
        """This library's own words."""
        self.assertEqual(Contents.chest().describe(), "empty")
        self.assertEqual(Contents.hopper([Stack("iron_ingot", 64)], cooldown=0).describe(),
                         "64 iron_ingot in slot 0, cooldown 0")
        self.assertEqual(Contents.hopper(cooldown=0).describe(), "empty, cooldown 0")
        self.assertEqual(Contents.hopper({2: Stack("stick").named("Filter")}).describe(),
                         "1 stick named 'Filter' in slot 2")
        self.assertEqual(Contents.comparator(5).describe(), "output 5")
        self.assertEqual(Contents.comparator().describe(), "output 0")

    def test_count(self):
        value = Contents.chest([Stack("iron_ingot", 64), Stack("ender_pearl", 16),
                                Stack("iron_ingot", 3)])
        self.assertEqual(value.count(), 83)
        self.assertEqual(value.count("iron_ingot"), 67)
        self.assertEqual(value.count("minecraft:ender_pearl"), 16)
        self.assertEqual(value.count("stick"), 0)
        self.assertIsInstance(raised(lambda: value.count("minecraft:iron")), IllegalItem)

    def test_a_value_is_immutable_and_rebuilt_by_its_repr_and_pickle(self):
        """The repr text pinned here is this library's own."""
        values = (Contents.hopper([Stack("iron_ingot", 64)], cooldown=0),
                  Contents.hopper(cooldown=8), Contents.hopper(),
                  Contents.chest({13: Stack("ender_pearl", 16)}),
                  Contents.trapped_chest(), Contents.barrel([Stack("stone")]),
                  Contents.dropper({4: Stack("iron_ingot", 64)}),
                  Contents.dispenser([Stack("bone_meal", 64)]),
                  Contents.furnace(input=Stack("iron_ore", 8), fuel=Stack("coal", 2)),
                  Contents.furnace(output=Stack("iron_ingot", 3), kind="blast_furnace"),
                  Contents.brewing_stand(bottles=(None, Stack("potion")),
                                         ingredient=Stack("nether_wart")),
                  Contents.comparator(5), Contents.comparator(),
                  Contents.empty("minecraft:bell"), Contents.empty("minecraft:crafter"))
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(eval(repr(value), NAMES), value)
                self.assertEqual(pickle.loads(pickle.dumps(value)), value)
                self.assertIs(copy.deepcopy(value), value)
        self.assertEqual(repr(values[0]), "Contents.hopper(items={0: "
                         "Stack('minecraft:iron_ingot', 64)}, cooldown=0)")
        self.assertEqual(len(set(values)), len(values))
        with self.assertRaises(AttributeError):
            values[0].kind = "minecraft:chest"
        with self.assertRaises(TypeError):
            Contents("minecraft:hopper")

    def test_missing_names_what_a_chunks_game_lacks_in_the_item_checks_words(self):
        lacking = sorted(item_registry.lacks(4903, "item"))[0]
        value = Contents.chest([Stack(lacking), Stack("stick"), Stack(lacking)])
        self.assertEqual(value.missing(5023), ())
        self.assertEqual(Contents.chest([Stack("stick")]).missing(4903), ())
        expected = str(raised(lambda: iteminfo.check_item(lacking, data_version=4903)))
        self.assertEqual(value.missing(4903), (expected,))
        refused = raised(lambda: value.missing(4671))
        self.assertIs(type(refused), Refused)
        self.assertEqual(str(refused), str(raised(
            lambda: iteminfo.check_item("stick", data_version=4671))))

    def test_missing_lists_each_stacks_item_in_slot_order(self):
        """Two items 26.2 lacks, laid so that slot order is not the order
        of their ids."""
        later, earlier = sorted(item_registry.lacks(4903, "item"))[1::-1]
        value = Contents.chest({1: Stack(earlier), 0: Stack(later)})
        self.assertEqual(value.missing(4903), (lacking_words(later, "item"),
                                               lacking_words(earlier, "item")))

    def test_missing_lists_the_kind_then_the_items_then_the_components(self):
        """With a block entity type and a component lacking too, as test
        input: the kind first, each stack's item in slot order, then each
        component, each once."""
        later, earlier = sorted(item_registry.lacks(4903, "item"))[1::-1]
        value = Contents.chest({1: Stack(earlier).named("Key"),
                                0: Stack(later).named("Lock")})
        with lacking_more({"block_entity": {"minecraft:chest"},
                           "component": {"minecraft:custom_name"}}):
            self.assertEqual(value.missing(4903), (
                lacking_words("minecraft:chest", "block_entity"),
                lacking_words(later, "item"), lacking_words(earlier, "item"),
                lacking_words("minecraft:custom_name", "component")))
            self.assertEqual(Contents.chest().missing(4903),
                             (lacking_words("minecraft:chest", "block_entity"),))
            self.assertEqual(Contents.barrel([Stack("stick")]).missing(4903), ())


class OccupantTests(unittest.TestCase):
    """Item frames and minecarts: where each stands, which way a frame turns,
    and the refusals, whose words are this library's own."""

    #: A frame at (3, 64, -5) hung on each side: the keys that place it, as
    #: ``ItemFrame.setDirection`` and ``HangingEntity.recalculateBoundingBox``
    #: compute them (javap, 26.3): its center 0.46875 from the cell's toward
    #: the block it hangs on, ``Facing`` the way it faces by the game's
    #: direction number, the yaw a quarter turn for each step of the game's
    #: horizontal number from south, the pitch -90 facing up and 90 down.
    PLACED = {
        "north": '{Facing:3b,Pos:[3.5d,64.5d,-4.96875d],Rotation:[0.0f,0.0f],'
                 'block_pos:[I;3,64,-5]}',
        "south": '{Facing:2b,Pos:[3.5d,64.5d,-4.03125d],Rotation:[180.0f,0.0f],'
                 'block_pos:[I;3,64,-5]}',
        "west": '{Facing:5b,Pos:[3.03125d,64.5d,-4.5d],Rotation:[270.0f,0.0f],'
                'block_pos:[I;3,64,-5]}',
        "east": '{Facing:4b,Pos:[3.96875d,64.5d,-4.5d],Rotation:[90.0f,0.0f],'
                'block_pos:[I;3,64,-5]}',
        "down": '{Facing:1b,Pos:[3.5d,64.03125d,-4.5d],Rotation:[0.0f,-90.0f],'
                'block_pos:[I;3,64,-5]}',
        "up": '{Facing:0b,Pos:[3.5d,64.96875d,-4.5d],Rotation:[0.0f,90.0f],'
              'block_pos:[I;3,64,-5]}',
    }

    def test_a_frame_is_placed_as_the_game_places_one_on_every_side(self):
        self.assertEqual(sorted(self.PLACED), sorted(FACINGS))
        for on, expected in self.PLACED.items():
            with self.subTest(on=on):
                frame = Occupant.item_frame(on=on)
                self.assertEqual(to_snbt(frame.placement((3, 64, -5))), expected)
                self.assertEqual(frame.on, on)
                self.assertEqual(frame.facing, redstone.OPPOSITE[on])
                self.assertTrue(frame.hangs)

    def test_a_cart_is_placed_where_it_comes_to_rest_off_rails(self):
        """This library's own placement of a cart, pinned as its text: at
        the middle of its cell's floor and on the ground. That this is
        where a cart off rails comes to rest is read off the jar, not shown
        here: ``MinecartItem.useOn`` sets a cart a sixteenth above the floor
        of its rail's cell, a rail's height, and a cart's tick pulls it
        down and, off rails, moves it by ``AbstractMinecart.comeOffTrack``
        (``OldMinecartBehavior.tick``), so one written that high off rails
        drops to the floor (javap, 26.3).
        The entity sweep of ``fixtures/contents.json`` loads and saves a
        cart without a tick, so it gives this text back unchanged; the
        game's own bytes for a cart it has ticked to rest are the seeded
        run's (``tools/bench_machine.py --seeded``, ``tools/README.md``)."""
        cart = Occupant.minecart()
        self.assertEqual(to_snbt(cart.placement((-17, 70, 9))),
                         "{OnGround:1b,Pos:[-16.5d,70.0d,9.5d]}")
        self.assertEqual(to_snbt(cart.placement((4, 65, 4), uuid=(5, 6, 7, 8))),
                         "{OnGround:1b,Pos:[4.5d,65.0d,4.5d],UUID:[I;5,6,7,8]}")
        self.assertEqual((cart.on, cart.facing, cart.hangs), (None, None, False))
        self.assertIsInstance(cart.placement((0, 0, 0))["Pos"][1], TagDouble)

    def test_a_cart_takes_no_slope(self):
        cart = Occupant.minecart("chest")
        with self.assertRaises(TypeError):
            cart.placement((0, 0, 0), slope=True)
        with self.assertRaises(TypeError):
            cart.nbt(5023, cell=(0, 0, 0), slope=True, facts=FACTS)
        with self.assertRaises(TypeError):
            Occupant.minecart("chest", slope=True)

    def test_uuid_is_written_only_when_given(self):
        frame = Occupant.item_frame(on="up")
        self.assertNotIn("UUID", frame.placement((0, 0, 0)))
        placed = frame.placement((0, 0, 0), uuid=[1, -2, 2 ** 31 - 1, -2 ** 31])
        self.assertIsInstance(placed["UUID"], TagIntArray)
        self.assertEqual(list(placed["UUID"]), [1, -2, 2 ** 31 - 1, -2 ** 31])

    def test_a_frame_holds_one_item(self):
        error = raised(lambda: Occupant.item_frame(Stack("iron_ingot", 5), on="north"))
        self.assertIsInstance(error, NBTError)
        self.assertEqual(str(error), "an item frame holds one item, not 5")
        self.assertIsInstance(raised(lambda: Occupant.item_frame("stick", on="north")),
                              TypeError)

    def test_a_frame_turns_in_eighths(self):
        for rotation in (8, -1, True, 1.0):
            with self.subTest(rotation=rotation):
                error = raised(lambda: Occupant.item_frame(on="north", rotation=rotation))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"an item frame turns its item in "
                                             f"eighths, 0..7, not {rotation!r}")

    def test_a_cart_is_plain_chest_or_hopper(self):
        for kind in ("tnt", "furnace", "minecraft:minecart", None):
            with self.subTest(kind=kind):
                error = raised(lambda: Occupant.minecart(kind))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a minecart is 'plain', 'chest' or "
                                             f"'hopper', not {kind!r}")

    def test_only_a_container_cart_holds_items_and_only_a_hopper_cart_is_disabled(self):
        self.assertEqual(str(raised(lambda: Occupant.minecart("plain", [Stack("stick")]))),
                         "a plain minecart holds no items")
        for kind in ("plain", "chest"):
            with self.subTest(kind=kind):
                self.assertEqual(str(raised(lambda: Occupant.minecart(kind,
                                                                      enabled=False))),
                                 "only a hopper minecart is enabled or not")
        self.assertIs(Occupant.minecart("hopper", enabled=False).enabled, False)
        self.assertIs(Occupant.minecart("hopper").enabled, True)
        self.assertIsNone(Occupant.minecart("chest").enabled)
        self.assertEqual(str(raised(lambda: Occupant.minecart("hopper",
                                                              [Stack("stick")] * 6))),
                         "a hopper minecart has 5 slots, and 6 stacks were given")
        self.assertEqual(str(raised(lambda: Occupant.minecart("chest",
                                                              {27: Stack("stick")}))),
                         "a chest minecart has 27 slots, 0..26, not 27")
        self.assertIsInstance(raised(lambda: Occupant.minecart("hopper", enabled=0)),
                              TypeError)

    def test_a_frame_hangs_on_a_side_and_a_cart_on_none(self):
        for on in ("sideways", None, "North", 2):
            with self.subTest(on=on):
                error = raised(lambda: Occupant.item_frame(on=on))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"an item frame hangs on a side of its "
                                             f"cell: on= is one of down, up, north, "
                                             f"south, west, east, not {on!r}")
        cart = Occupant.minecart()
        self.assertIs(cart.with_on(None), cart)
        self.assertEqual(str(raised(lambda: cart.with_on("north"))),
                         "a minecart stands in its cell and takes no on=")
        frame = Occupant.item_frame(Stack("stick"), on="north", rotation=2)
        turned = frame.with_on("up")
        self.assertEqual((turned.on, turned.facing, turned.item, turned.rotation),
                         ("up", "down", Stack("stick"), 2))
        self.assertIsInstance(raised(lambda: frame.with_on("sideways")), NBTError)
        for flag in ("glow", "fixed", "invisible"):
            with self.subTest(flag=flag):
                self.assertIsInstance(raised(lambda: Occupant.item_frame(
                    on="north", **{flag: 1})), TypeError)

    def test_a_uuid_is_four_32_bit_ints(self):
        frame = Occupant.item_frame(on="north")
        for uuid in ((1, 2, 3), (1, 2, 3, 4, 5), (1, 2, 3, 2 ** 31), (1, 2, 3, True),
                     "abcd", 7):
            with self.subTest(uuid=uuid):
                error = raised(lambda: frame.placement((0, 0, 0), uuid=uuid))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), f"a uuid is four whole numbers, each a "
                                             f"32-bit int, not {uuid!r}")
        for cell in ((0, 0), (0, 0, 0.5), (0, True, 0), None):
            with self.subTest(cell=cell):
                self.assertIsInstance(raised(lambda: frame.placement(cell)), NBTError)

    def test_a_cell_is_three_32_bit_ints(self):
        """A ``block_pos`` holds three 32-bit ints, so no cell lies past
        them, a cart's no more than a frame's."""
        for occupant in (Occupant.item_frame(on="north"), Occupant.minecart("chest")):
            for cell in ((2 ** 31, 0, 0), (0, -2 ** 31 - 1, 0), (0, 0, 2 ** 40),
                         (0, 0.0, 0)):
                with self.subTest(occupant=occupant, cell=cell):
                    for call in (lambda: occupant.placement(cell),
                                 lambda: occupant.nbt(5023, cell=cell, facts=FACTS)):
                        error = raised(call)
                        self.assertIs(type(error), NBTError)
                        self.assertEqual(str(error), f"a cell is three whole numbers, "
                                                     f"each a 32-bit int, not {cell!r}")
            placed = occupant.placement((2 ** 31 - 1, -2 ** 31, 0))
            self.assertEqual(math.floor(placed["Pos"][0]), 2 ** 31 - 1)

    def test_two_occupants_are_equal_by_kind_side_and_intent(self):
        frame = Occupant.item_frame(Stack("iron_ingot"), on="south", rotation=3)
        self.assertEqual(frame, Occupant.item_frame(Stack("iron_ingot"), on="south",
                                                    rotation=3))
        self.assertEqual(hash(frame), hash(Occupant.item_frame(
            Stack("iron_ingot"), on="south", rotation=3)))
        for other in (frame.with_on("north"),
                      Occupant.item_frame(Stack("iron_ingot"), on="south", rotation=3,
                                          glow=True),
                      Occupant.item_frame(Stack("iron_ingot"), on="south"),
                      Occupant.item_frame(on="south", rotation=3)):
            self.assertNotEqual(frame, other)
        self.assertEqual(Occupant.minecart("hopper", enabled=True),
                         Occupant.minecart("hopper"))
        self.assertNotEqual(Occupant.minecart("hopper"), Occupant.minecart("chest"))
        self.assertEqual(Occupant.item_frame(on="north").kind, "minecraft:item_frame")
        self.assertEqual(Occupant.item_frame(on="north", glow=True).kind,
                         "minecraft:glow_item_frame")
        for word, kind in (("plain", "minecraft:minecart"),
                           ("chest", "minecraft:chest_minecart"),
                           ("hopper", "minecraft:hopper_minecart")):
            self.assertEqual(Occupant.minecart(word).kind, kind)

    def test_intent_canonical_and_describe(self):
        """This library's own texts."""
        frame = Occupant.item_frame(Stack("iron_ingot"), on="south", rotation=3)
        self.assertEqual(frame.canonical(),
                         '{Item:{count:1,id:"minecraft:iron_ingot"},ItemRotation:3b}')
        self.assertEqual(Occupant.item_frame(on="down", fixed=True,
                                             invisible=True).canonical(),
                         "{Fixed:1b,Invisible:1b}")
        self.assertEqual(Occupant.item_frame(on="down").canonical(), "{}")
        self.assertEqual(Occupant.minecart().canonical(), "{}")
        self.assertEqual(Occupant.minecart("hopper", enabled=False).canonical(),
                         "{Enabled:0b}")
        self.assertEqual(Occupant.minecart("hopper", [Stack("iron_ingot", 64)]).canonical(),
                         '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}]}')
        self.assertEqual(frame.describe(), "item frame hung on the block to its "
                                           "south, holding 1 iron_ingot, turned 3")
        self.assertEqual(Occupant.item_frame(Stack("stick").named("Key"), on="east",
                                             glow=True, fixed=True,
                                             invisible=True).describe(),
                         "glow item frame hung on the block to its east, holding "
                         "1 stick named 'Key', fixed, invisible")
        self.assertEqual(Occupant.item_frame(on="up").describe(),
                         "item frame hung on the block above it, empty")
        self.assertEqual(Occupant.item_frame(Stack("stick"), on="down",
                                             glow=True).describe(),
                         "glow item frame hung on the block below it, holding "
                         "1 stick")
        for on in ("north", "south", "west", "east"):
            with self.subTest(on=on):
                self.assertEqual(Occupant.item_frame(on=on).describe(),
                                 f"item frame hung on the block to its {on}, "
                                 f"empty")
        self.assertEqual(Occupant.minecart().describe(), "minecart")
        self.assertEqual(Occupant.minecart("chest").describe(), "chest minecart, empty")
        self.assertEqual(Occupant.minecart("hopper", enabled=False).describe(),
                         "hopper minecart, empty, disabled")
        self.assertEqual(Occupant.minecart("chest", {26: Stack("ender_pearl", 16),
                                                     0: Stack("iron_ingot", 64)}
                                           ).describe(),
                         "chest minecart, holding 64 iron_ingot in slot 0, "
                         "16 ender_pearl in slot 26")

    def test_a_frame_is_worded_as_its_part_words_it(self):
        """This library's own texts, held to each other: the occupant a
        frame part puts in its cell (``Part.frame``) says the block it hangs
        on as the part says it -- below it on a floor, above it on a
        ceiling, and to its side otherwise -- so a refusal that names the
        occupant and one that names the part say one frame one way."""
        at = (2, 1, 0)
        for on in FACINGS:
            for item, turns, glow in ((None, 0, False), (Stack("stick"), 3, True)):
                with self.subTest(on=on, item=item, glow=glow):
                    part = Part.frame(at, on=on, item=item, turns=turns, glow=glow)
                    occupant = Occupant.item_frame(item, on=on, rotation=turns,
                                                   glow=glow)
                    self.assertEqual(part.describe().replace(f" at {at}", ""),
                                     occupant.describe().replace(" hung", ""))

    def test_what_each_occupant_holds(self):
        frame = Occupant.item_frame(Stack("stick"), on="north")
        self.assertEqual((frame.item, frame.items, frame.slots, frame.count(),
                          frame.count("stick"), frame.count("iron_ingot")),
                         (Stack("stick"), (), None, 1, 1, 0))
        cart = Occupant.minecart("chest", [Stack("iron_ingot", 64), None,
                                           Stack("iron_ingot", 6)])
        self.assertEqual((cart.slots, cart.count(), cart.count("iron_ingot"),
                          cart.item, cart.rotation),
                         (27, 70, 70, None, 0))
        self.assertEqual(Occupant.minecart("hopper").slots, 5)
        self.assertIsNone(Occupant.minecart().slots)

    def test_an_occupant_is_immutable_and_rebuilt_by_its_repr_and_pickle(self):
        """The repr text pinned here is this library's own."""
        values = (Occupant.item_frame(on="north"),
                  Occupant.item_frame(Stack("stick").named("Key"), on="east",
                                      rotation=7, glow=True, fixed=True,
                                      invisible=True),
                  Occupant.minecart(), Occupant.minecart("chest"),
                  Occupant.minecart("hopper", {0: Stack("iron_ingot", 64)},
                                    enabled=False))
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(eval(repr(value), NAMES), value)
                self.assertEqual(pickle.loads(pickle.dumps(value)), value)
                self.assertIs(copy.copy(value), value)
        self.assertEqual(repr(values[0]), "Occupant.item_frame(on='north')")
        self.assertEqual(repr(values[2]), "Occupant.minecart()")
        with self.assertRaises(AttributeError):
            values[0].kind = "minecraft:minecart"
        with self.assertRaises(TypeError) as raised_by:
            Occupant()
        for maker in ("item_frame", "minecart", "painting", "villager", "chicken",
                      "cow", "sheep", "read"):
            self.assertIn(f"Occupant.{maker}", str(raised_by.exception))

    def test_missing_names_the_entity_type_and_what_it_holds(self):
        lacking = sorted(item_registry.lacks(4903, "item"))[0]
        cart = Occupant.minecart("chest", [Stack(lacking)])
        self.assertEqual(cart.missing(5023), ())
        self.assertEqual(cart.missing(4903), (str(raised(
            lambda: iteminfo.check_item(lacking, data_version=4903))),))
        self.assertEqual(Occupant.item_frame(on="up").missing(4903), ())

    def test_missing_lists_the_entity_type_then_the_items_then_the_components(self):
        """With entity types and a component lacking too, as test input: the
        entity type first, each stack's item in slot order, then each
        component, each once."""
        later, earlier = sorted(item_registry.lacks(4903, "item"))[1::-1]
        cart = Occupant.minecart("chest", {1: Stack(earlier).named("Key"),
                                           0: Stack(later).named("Lock")})
        frame = Occupant.item_frame(Stack(later).named("Key"), on="west", glow=True)
        with lacking_more({"entity": {"minecraft:chest_minecart",
                                      "minecraft:glow_item_frame"},
                           "component": {"minecraft:custom_name"}}):
            self.assertEqual(cart.missing(4903), (
                lacking_words("minecraft:chest_minecart", "entity"),
                lacking_words(later, "item"), lacking_words(earlier, "item"),
                lacking_words("minecraft:custom_name", "component")))
            self.assertEqual(frame.missing(4903), (
                lacking_words("minecraft:glow_item_frame", "entity"),
                lacking_words(later, "item"),
                lacking_words("minecraft:custom_name", "component")))
            self.assertEqual(Occupant.minecart("hopper").missing(4903), ())


class VersionTests(unittest.TestCase):
    """What a value says, and refuses, at a DataVersion nothing was read at:
    the clauses and words are this library's own, over tables composed in
    the test."""

    def test_version_fault_names_where_contents_were_read(self):
        self.assertEqual(version_fault(4671, "a hopper", facts=FACTS),
                         "what a hopper holds was read from the game only at "
                         "DataVersion 4903 (26.2) and 5023 (26.3)")
        for version in (4903, 5023):
            self.assertIsNone(version_fault(version, "a hopper", facts=FACTS))
        self.assertEqual(version_fault(5023, "a hopper", facts=NOTHING),
                         "what a hopper holds has not been read from the game yet "
                         "(tools/probe_contents.py reads it)")

    def test_entity_version_fault_names_where_entities_were_read(self):
        self.assertEqual(entity_version_fault(4903, "an item frame", facts=FACTS),
                         "what an item frame holds was read from the game only at "
                         "DataVersion 5023 (26.3), inside its test server")
        self.assertEqual(entity_version_fault(None, "an item frame", facts=FACTS),
                         entity_version_fault(4903, "an item frame", facts=FACTS))
        self.assertIsNone(entity_version_fault(5023, "an item frame", facts=FACTS))
        self.assertEqual(entity_version_fault(5023, "a minecart", facts=NOTHING),
                         "what a minecart holds has not been read from the game's "
                         "test server yet (tools/probe_contents.py reads it)")

    def test_a_block_entity_at_an_unprobed_version_is_refused(self):
        for facts, version in ((FACTS, 4671), (NOTHING, 5023)):
            with self.subTest(version=version):
                error = raised(lambda: Contents.hopper().nbt(version, facts=facts))
                self.assertIs(type(error), Refused)
                expected = (f"a hopper cannot be stored at DataVersion {version}: "
                            f"{version_fault(version, 'a hopper', facts=facts)}")
                self.assertEqual(str(error), expected)
                self.assertEqual(error.faults, [expected])
                stack = raised(lambda: Stack("stick").nbt(version, facts=facts))
                self.assertIs(type(stack), Refused)
                self.assertEqual(str(stack), f"a stack cannot be stored at "
                                             f"DataVersion {version}: "
                                             f"{version_fault(version, 'a stack', facts=facts)}")

    def test_an_entity_at_a_version_not_read_inside_the_test_server_is_refused(self):
        frame = Occupant.item_frame(on="north")
        for facts, version in ((FACTS, 4903), (FACTS, None), (NOTHING, 5023)):
            with self.subTest(version=version):
                error = raised(lambda: frame.nbt(version, cell=(0, 0, 0), facts=facts))
                self.assertIs(type(error), Refused)
                expected = (f"an item frame cannot be stored at DataVersion "
                            f"{version}: "
                            f"{entity_version_fault(version, 'an item frame', facts=facts)}")
                self.assertEqual(str(error), expected)
                self.assertEqual(error.faults, [expected])

    def test_a_raw_value_is_stored_only_at_the_version_it_was_read_at(self):
        tag = parse_snbt('{Bogus:1b,Items:[],TransferCooldown:-1,components:{},'
                         'id:"minecraft:hopper"}')
        raw = Contents.read(tag, 4903, facts=FACTS)
        self.assertTrue(raw.raw)
        self.assertEqual(to_snbt(raw.nbt(4903, facts=FACTS)), to_snbt(tag))
        error = raised(lambda: raw.nbt(5023, facts=FACTS))
        self.assertIs(type(error), Refused)
        self.assertEqual(str(error), "a minecraft:hopper block entity read at "
                                     "DataVersion 4903 is stored only at that "
                                     "DataVersion: nothing here converts one")

    def test_the_stand_in_renders_nothing_until_the_probe_has_run(self):
        """While the generated table has read no DataVersion, every value
        refuses to render itself; once it has, every value renders at each
        version it names."""
        for version in (4903, 5023):
            if version in contents_facts.PROBED_VERSIONS:
                self.assertIsNotNone(Contents.hopper().nbt(version))
            else:
                self.assertIsInstance(raised(lambda: Contents.hopper().nbt(version)),
                                      Refused)
            if version not in contents_facts.ENTITY_VERSIONS:
                self.assertIsInstance(raised(lambda: Occupant.minecart().nbt(
                    version, cell=(0, 0, 0))), Refused)

    def test_an_id_the_version_lacks_is_the_item_checks_refusal(self):
        lacking = sorted(item_registry.lacks(4903, "item"))[0]
        value = Contents.chest([Stack(lacking)])
        self.assertEqual(to_snbt(value.nbt(5023, facts=FACTS))[:24], "{Items:[{Slot:0b,count:1")
        error = raised(lambda: value.nbt(4903, facts=FACTS))
        self.assertIsInstance(error, IllegalItem)
        self.assertEqual(str(error), str(raised(
            lambda: iteminfo.check_item(lacking, data_version=4903))))
        self.assertIsInstance(raised(lambda: Stack(lacking).nbt(4903, facts=FACTS)),
                              IllegalItem)

    def test_an_entity_holding_an_item_its_version_lacks_is_the_item_checks_refusal(self):
        """Over a table that read entities at 26.2 too (test input): what an
        occupant holds is held to that game's items as a block entity's is."""
        lacking = sorted(item_registry.lacks(4903, "item"))[0]
        older = composed(entity_versions=(4903, 5023), entity_empty={
            **ENTITY_EMPTY,
            **{(kind, 4903): ENTITY_EMPTY[(kind, 5023)] for kind in ENTITY_KINDS}})
        for occupant in (Occupant.minecart("chest", [Stack("stick"), Stack(lacking)]),
                         Occupant.minecart("hopper", {3: Stack(lacking)}),
                         Occupant.item_frame(Stack(lacking), on="north")):
            with self.subTest(occupant=occupant):
                error = raised(lambda: occupant.nbt(4903, cell=(0, 0, 0), facts=older))
                self.assertIsInstance(error, IllegalItem)
                self.assertEqual(str(error), lacking_words(lacking, "item"))
                self.assertEqual(occupant.nbt(5023, cell=(0, 0, 0), facts=older)["id"],
                                 occupant.kind)
        cart = Occupant.minecart("chest", [Stack("stick")])
        self.assertEqual(to_snbt(cart.nbt(4903, cell=(0, 0, 0), facts=older)),
                         to_snbt(cart.nbt(5023, cell=(0, 0, 0), facts=older)))

    def test_a_version_the_item_registry_was_not_read_at_is_its_refusal(self):
        later = composed(games=GAMES + ((5100, "27.1"),),
                         empty={**EMPTY, ("minecraft:chest", 5100):
                                EMPTY[("minecraft:chest", 5023)]})
        error = raised(lambda: Contents.chest([Stack("stick")]).nbt(5100, facts=later))
        self.assertIs(type(error), Refused)
        self.assertEqual(str(error), str(raised(
            lambda: iteminfo.check_block_entity("minecraft:chest", data_version=5100))))

    def test_nbt_is_the_games_empty_overlaid_with_the_intent(self):
        value = Contents.furnace(input=Stack("iron_ore", 8), fuel=Stack("coal", 2))
        for version, _ in GAMES:
            with self.subTest(version=version):
                written = value.nbt(version, facts=FACTS)
                expected = parse_snbt(EMPTY[("minecraft:furnace", version)])
                expected.update(value.intent())
                self.assertEqual(to_snbt(written), to_snbt(expected))
                self.assertEqual(list(written), sorted(written, key=lambda key:
                                                       key.encode("utf-16-be")))
                self.assertNotIn("x", written)
        self.assertNotEqual(to_snbt(value.nbt(4903, facts=FACTS)),
                            to_snbt(value.nbt(5023, facts=FACTS)))
        frame = Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
        written = frame.nbt(5023, cell=(3, 64, -5), uuid=(1, 2, 3, 4), facts=FACTS)
        expected = parse_snbt(ENTITY_EMPTY[("minecraft:item_frame", 5023)])
        expected.update(frame.placement((3, 64, -5), uuid=(1, 2, 3, 4)))
        expected.update(frame.intent())
        self.assertEqual(to_snbt(written), to_snbt(expected))
        missing = composed(empty={}, entity_empty={})
        self.assertIsInstance(raised(lambda: Contents.chest().nbt(5023, facts=missing)),
                              Refused)
        self.assertIsInstance(raised(lambda: frame.nbt(5023, cell=(0, 0, 0),
                                                       facts=missing)), Refused)


class ReadTests(unittest.TestCase):
    """Reading back, over tables composed in the test: what a value writes
    reads back as the value, what the game rewrites reads as the game
    rewrites it, and any other difference reads raw."""

    FRAME_CELL = (3, 64, -5)
    CART_CELL = (-17, 70, 9)

    def frame_tag(self, frame, uuid=(1, 2, 3, 4)):
        return frame.nbt(5023, cell=self.FRAME_CELL, uuid=uuid, facts=FACTS)

    def cart_tag(self, cart, uuid=(5, 6, 7, 8)):
        return cart.nbt(5023, cell=self.CART_CELL, uuid=uuid, facts=FACTS)

    def test_every_frame_and_cart_reads_back_where_it_was_placed(self):
        occupants = [Occupant.item_frame(on=on) for on in FACINGS] + [
            Occupant.item_frame(Stack("stick").named("Key"), on="east", rotation=7,
                                glow=True, fixed=True, invisible=True),
            Occupant.minecart(), Occupant.minecart("chest", {26: Stack("ender_pearl", 16)}),
            Occupant.minecart("hopper", [Stack("iron_ingot", 64)], enabled=False)]
        for occupant in occupants:
            with self.subTest(occupant=occupant):
                tag = (self.frame_tag(occupant) if occupant.hangs
                       else self.cart_tag(occupant))
                cell = self.FRAME_CELL if occupant.hangs else self.CART_CELL
                uuid = (1, 2, 3, 4) if occupant.hangs else (5, 6, 7, 8)
                self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                                 Placed(occupant, cell, uuid))
                del tag["UUID"]
                self.assertEqual(Occupant.read(tag, 5023, facts=FACTS).uuid, None)

    def test_a_frame_stored_with_another_rotation_reads_equal(self):
        """The game sets a frame's yaw and pitch from its ``Facing`` on load,
        and the lower tier wraps a turned yaw into [-180, 180): a frame
        facing east stored at -90 rather than 270 is the same frame."""
        for on in FACINGS:
            frame = Occupant.item_frame(Stack("iron_ingot"), on=on, rotation=3)
            for yaw, pitch in ((-90.0, 0.0), (12.5, 45.0), (0.0, 0.0)):
                with self.subTest(on=on, yaw=yaw):
                    tag = self.frame_tag(frame)
                    tag["Rotation"] = TagList([TagFloat(yaw), TagFloat(pitch)], 5)
                    self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                                     Placed(frame, self.FRAME_CELL, (1, 2, 3, 4)))

    def test_a_frame_rotation_that_is_no_two_floats_reads_raw(self):
        """Every entity the game saves holds a ``Rotation`` of two floats, so
        one of another type, or none, is no frame a value writes."""
        frame = Occupant.item_frame(on="north")
        for rotation in (TagList([TagDouble(0.0), TagDouble(0.0)], 6),
                         TagList([TagFloat(0.0)], 5), TagInt(0)):
            with self.subTest(rotation=rotation):
                tag = self.frame_tag(frame)
                tag["Rotation"] = rotation
                self.assertTrue(Occupant.read(tag, 5023, facts=FACTS).occupant.raw)
        tag = self.frame_tag(frame)
        del tag["Rotation"]
        placed = Occupant.read(tag, 5023, facts=FACTS)
        self.assertTrue(placed.occupant.raw)
        self.assertEqual(placed.cell, self.FRAME_CELL)

    def test_a_frame_moved_by_one_placement_key_reads_as_the_game_hangs_it(self):
        """Its ``block_pos`` moved a cell and its ``Pos`` not: the game
        takes the ``block_pos``, a cell from the ``Pos``, and sets the
        ``Pos`` from it and ``Facing`` (``_takes_block_pos``), so it is the
        frame hung at the cell its ``block_pos`` names, never placed as
        planned. Its ``Facing`` turned, the game sets the ``Pos`` from that
        ``Facing`` too, so it is the frame hung on the other side."""
        frame = Occupant.item_frame(Stack("stick"), on="north")
        tag = self.frame_tag(frame)
        tag["block_pos"] = TagIntArray([4, 64, -5])
        placed = Occupant.read(tag, 5023, facts=FACTS)
        self.assertEqual(placed, Placed(frame, (4, 64, -5), (1, 2, 3, 4)))
        self.assertNotEqual(placed, Placed(frame, self.FRAME_CELL, (1, 2, 3, 4)))
        tag = self.frame_tag(frame)
        tag["Facing"] = TagByte(2)
        turned = frame.with_on(redstone.OPPOSITE[FACINGS[2]])
        self.assertNotEqual(turned, frame)
        self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                         Placed(turned, self.FRAME_CELL, (1, 2, 3, 4)))

    def test_a_frame_stored_within_16_blocks_of_its_block_pos_reads_as_the_frame(self):
        """The game sets a frame's ``Pos`` from its ``block_pos`` and
        ``Facing`` as it loads one, wherever the ``block_pos`` lies within
        16 blocks of the cell the stored ``Pos`` falls in: ``Entity.load``
        reads ``Pos``, ``BlockAttachedEntity.readAdditionalSaveData`` takes
        ``block_pos`` where ``blockPos.closerThan(blockPosition(), 16.0)``,
        and ``ItemFrame.setDirection`` then sets ``Pos`` through
        ``HangingEntity.recalculateBoundingBox`` (javap, 26.3). So a frame
        stored at another ``Pos`` -- the middle of its cell, a hair off its
        face, seven cells along -- with its ``block_pos`` and ``Facing`` as
        placed, reads as the frame, anchored at its ``block_pos``."""
        frame = Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
        x, y, z = self.FRAME_CELL
        self.assertEqual([float(axis) for axis in self.frame_tag(frame)["Pos"]],
                         [x + 0.5, y + 0.5, z + 0.03125])
        for pos in ([x + 0.5, y + 0.5, z + 0.5],
                    [x + 0.5, y + 0.5, z + 0.03125 + 1 / 1024],
                    [x + 7.5, y + 0.5, z + 0.03125]):
            with self.subTest(pos=pos):
                tag = self.frame_tag(frame)
                tag["Pos"] = TagList([TagDouble(axis) for axis in pos], TAG_DOUBLE)
                self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                                 Placed(frame, self.FRAME_CELL, (1, 2, 3, 4)))

    def test_a_frame_the_game_would_not_take_the_block_pos_of_reads_raw(self):
        """The game takes a frame's ``block_pos`` only where its squared
        distance from the cell ``Pos`` falls in is under 256
        (``Vec3i.distSqr`` under ``Mth.square(16.0)``, javap, 26.3), and
        otherwise logs it and does not take it, which is not followed here:
        such a frame reads raw, anchored at its ``block_pos``, its ``Pos``
        kept as stored. So does one whose ``Pos`` does not read as three
        finite doubles -- floats, two numbers, none at all. The cell is the
        one ``Pos`` falls in once ``Entity.load`` has clamped it, x and z
        to +/-3.0000512E7 and y to +/-2.0E7, so a frame past the clamp
        whose ``Pos`` is a block from its ``block_pos`` reads raw too, and
        one inside it as the frame."""
        frame = Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
        x, y, z = self.FRAME_CELL

        def stored_at(pos):
            tag = self.frame_tag(frame)
            if pos is None:
                del tag["Pos"]
            else:
                tag["Pos"] = pos
            return tag

        def at(dx, dy, dz, within=(0.5, 0.5, 0.5)):
            return TagList([TagDouble(base + step + part) for base, step, part
                            in zip(self.FRAME_CELL, (dx, dy, dz), within)],
                           TAG_DOUBLE)

        typed = {"(15, 5, 2): 254": at(15, 5, 2),
                 "(12, 10, 3): 253": at(12, 10, 3),
                 "(-15, 0, 0): 225, on the cell's low face": at(-15, 0, 0, (0.0, 0.5, 0.5)),
                 "(0, 0, 15): 225, a hair under the next cell": at(0, 0, 15, (0.5, 0.5, 1 - 2 ** -20))}
        raw = {"(16, 0, 0): 256": at(16, 0, 0),
               "(0, -16, 0): 256": at(0, -16, 0),
               "(0, 0, 16): 256, on the cell's low face": at(0, 0, 16, (0.5, 0.5, 0.0)),
               "(-16, 0, 0): 256, a hair under the cell -15": at(-16, 0, 0, (0.5, 0.5, 1 - 2 ** -20)),
               "(12, 10, 4): 260": at(12, 10, 4),
               "(300, 0, 0)": at(300, 0, 0),
               "floats": TagList([TagFloat(x + 0.5), TagFloat(y + 0.5),
                                  TagFloat(z + 0.03125)], TAG_FLOAT),
               "two numbers": TagList([TagDouble(x + 0.5), TagDouble(y + 0.5)],
                                      TAG_DOUBLE),
               "not finite": TagList([TagDouble(math.inf), TagDouble(y + 0.5),
                                      TagDouble(z + 0.03125)], TAG_DOUBLE),
               "absent": None}
        for name, pos in typed.items():
            with self.subTest(typed=name):
                self.assertEqual(Occupant.read(stored_at(pos), 5023, facts=FACTS),
                                 Placed(frame, self.FRAME_CELL, (1, 2, 3, 4)))
        for name, pos in raw.items():
            with self.subTest(raw=name):
                tag = stored_at(pos)
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertTrue(placed.occupant.raw)
                self.assertEqual((placed.cell, placed.uuid),
                                 (self.FRAME_CELL, (1, 2, 3, 4)))
                kept = placed.occupant.nbt(5023, cell=self.FRAME_CELL)
                if pos is None:
                    self.assertNotIn("Pos", kept)
                else:
                    self.assertEqual(to_snbt(kept["Pos"]), to_snbt(tag["Pos"]))
        # A Pos that is not finite, its block_pos at the cell _takes_block_pos's
        # own clamp would take it to (Python's min and max carry a NaN to the
        # bound), so that only its test of finite numbers keeps it raw.
        corner = {"NaN x": ((math.nan, y + 0.5, z + 0.03125), (30000512, y, z)),
                  "inf x": ((math.inf, y + 0.5, z + 0.03125), (30000512, y, z)),
                  "-inf y": ((x + 0.5, -math.inf, z + 0.03125), (x, -20000000, z)),
                  "NaN z": ((x + 0.5, y + 0.5, math.nan), (x, y, 30000512))}
        for name, (pos, block) in corner.items():
            with self.subTest(not_finite=name):
                tag = stored_at(TagList([TagDouble(axis) for axis in pos],
                                        TAG_DOUBLE))
                tag["block_pos"] = TagIntArray(list(block))
                self.assertFalse(contents._takes_block_pos(tag))
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertTrue(placed.occupant.raw)
                self.assertEqual(placed.cell, block)
        # A block_pos that is not three ints in an int array, its Pos as
        # placed: what the game makes of it is not followed here, so the
        # frame reads raw. Asked of _takes_block_pos too, since a read
        # compares block_pos as stored and would read a list of three ints
        # raw whatever that function answered.
        stored = {"a list of three ints": TagList(
                      [TagInt(x), TagInt(y), TagInt(z)], TAG_INT),
                  "two ints": TagIntArray([x, y]),
                  "four ints": TagIntArray([x, y, z, 0])}
        for name, block in stored.items():
            with self.subTest(block_pos=name):
                tag = self.frame_tag(frame)
                tag["block_pos"] = block
                self.assertFalse(contents._takes_block_pos(tag))
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertTrue(placed.occupant.raw)
                self.assertEqual(placed.uuid, (1, 2, 3, 4))
        clamped = {"y 20000100, past the clamp": ((0, 20000100, 0), True),
                   "y -20000100, past the clamp": ((0, -20000100, 0), True),
                   "x 30000600, past the clamp": ((30000600, 64, 0), True),
                   "z -30000600, past the clamp": ((0, 64, -30000600), True),
                   "y 19999990, inside the clamp": ((0, 19999990, 0), False),
                   "x 30000500, inside the clamp": ((30000500, 64, 0), False)}
        for name, (cell, past) in clamped.items():
            with self.subTest(clamped=name):
                tag = frame.nbt(5023, cell=cell, uuid=(1, 2, 3, 4), facts=FACTS)
                moved = [float(axis) for axis in tag["Pos"]]
                moved[0] += 1
                tag["Pos"] = TagList([TagDouble(axis) for axis in moved], TAG_DOUBLE)
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertEqual(placed.cell, cell)
                if past:
                    self.assertTrue(placed.occupant.raw)
                    kept = placed.occupant.nbt(5023, cell=cell)
                    self.assertEqual(to_snbt(kept["Pos"]), to_snbt(tag["Pos"]))
                else:
                    self.assertEqual(placed, Placed(frame, cell, (1, 2, 3, 4)))

    def test_a_cart_moved_within_its_cell_reads_equal(self):
        """Where in its cell it stands, how it moves, whether it is on the
        ground, how far it has fallen and which way it faces are play
        state: the game turns a cart that moves to lie along the way it
        went (``OldMinecartBehavior.tick``, javap, 26.3)."""
        cart = Occupant.minecart("hopper", [Stack("iron_ingot", 64)])
        tag = self.cart_tag(cart)
        tag["Pos"] = TagList([TagDouble(-16.01), TagDouble(70.0),
                              TagDouble(9.999)], 6)
        tag["Motion"] = TagList([TagDouble(0.0), TagDouble(-0.0784), TagDouble(0.0)], 6)
        tag["OnGround"] = TagByte(0)
        tag["fall_distance"] = TagDouble(0.25)
        tag["Rotation"] = TagList([TagFloat(-135.0), TagFloat(0.0)], TAG_FLOAT)
        self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                         Placed(cart, self.CART_CELL, (5, 6, 7, 8)))

    def test_a_cart_moved_to_another_cell_reads_at_that_cell(self):
        cart = Occupant.minecart("chest", [Stack("ender_pearl", 3)])
        tag = self.cart_tag(cart)
        tag["Pos"] = TagList([TagDouble(-15.2), TagDouble(69.5), TagDouble(9.5)], 6)
        self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                         Placed(cart, (-16, 69, 9), (5, 6, 7, 8)))

    def test_a_carts_play_state_of_another_type_reads_raw(self):
        """Play state is held to its type, and the game saves every key of
        it on every cart, so one missing is no cart a value writes: a
        ``Rotation`` is two floats, as a frame's is, and a
        ``FlippedRotation`` a byte (``AbstractMinecart.addAdditionalSaveData``,
        javap, 26.3)."""
        cart = Occupant.minecart()
        for key, value in (("Motion", TagList([TagFloat(0.0)] * 3, 5)),
                           ("OnGround", TagInt(1)), ("fall_distance", TagFloat(0.0)),
                           ("FlippedRotation", TagInt(1)),
                           ("FlippedRotation", TagString("true")),
                           ("Pos", TagList([TagFloat(-16.5), TagFloat(70.0),
                                            TagFloat(9.5)], 5)),
                           ("Rotation", TagList([TagDouble(0.0), TagDouble(0.0)],
                                                TAG_DOUBLE)),
                           ("Rotation", TagList([TagFloat(0.0)], TAG_FLOAT)),
                           ("Rotation", TagInt(0))):
            with self.subTest(key=key, value=to_snbt(value)):
                tag = self.cart_tag(cart)
                tag[key] = value
                self.assertTrue(Occupant.read(tag, 5023, facts=FACTS).occupant.raw)
        for key in ("FlippedRotation", "Motion", "OnGround", "Rotation",
                    "fall_distance"):
            with self.subTest(absent=key):
                tag = self.cart_tag(cart)
                del tag[key]
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertTrue(placed.occupant.raw)
                self.assertEqual(placed.cell, self.CART_CELL)

    def test_a_cart_stored_with_another_rotation_reads_equal(self):
        """A cart's yaw and pitch are the game's to set -- the pitch 0 at
        every tick, the yaw from its motion and with a structure the game
        places turned (``OldMinecartBehavior.tick``,
        ``StructureTemplate.placeEntities``, javap, 26.3) -- and no value
        holds one: a cart stored facing any way, with any pitch, is the
        same cart where it stands."""
        for cart in (Occupant.minecart(),
                     Occupant.minecart("chest", {26: Stack("ender_pearl", 16)}),
                     Occupant.minecart("hopper", [Stack("iron_ingot", 64)],
                                       enabled=False)):
            for yaw, pitch in ((90.0, 0.0), (-90.0, 0.0), (-180.0, -0.0),
                               (270.0, 0.0), (12.5, 45.0)):
                with self.subTest(cart=cart, yaw=yaw, pitch=pitch):
                    tag = self.cart_tag(cart)
                    tag["Rotation"] = TagList([TagFloat(yaw), TagFloat(pitch)],
                                              TAG_FLOAT)
                    self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                                     Placed(cart, self.CART_CELL, (5, 6, 7, 8)))

    def test_a_cart_the_game_turned_round_reads_equal(self):
        """A cart's ``FlippedRotation`` is the game's to set and no value's,
        as its yaw is: ``OldMinecartBehavior.tick`` flips it, turning the yaw
        back half a turn, whenever the yaw turns 170 degrees or more in one
        tick, which is what a moving cart that reverses does, and
        ``AbstractMinecart`` saves and loads it beside the yaw, which
        ``getMotionDirection`` reads with it (javap, 26.3). So a cart stored
        turned round, at the yaw it was written at or another, is the same
        cart where it stands. An item frame saves no such key, so a frame
        stored with one is none a value writes, and reads raw."""
        for cart in (Occupant.minecart(),
                     Occupant.minecart("chest", {26: Stack("ender_pearl", 16)}),
                     Occupant.minecart("hopper", [Stack("iron_ingot", 64)],
                                       enabled=False)):
            for flipped in (1, 0):
                for yaw in (0.0, 180.0, -90.0):
                    with self.subTest(cart=cart, flipped=flipped, yaw=yaw):
                        tag = self.cart_tag(cart)
                        tag["FlippedRotation"] = TagByte(flipped)
                        tag["Rotation"] = TagList([TagFloat(yaw), TagFloat(0.0)],
                                                  TAG_FLOAT)
                        self.assertEqual(Occupant.read(tag, 5023, facts=FACTS),
                                         Placed(cart, self.CART_CELL, (5, 6, 7, 8)))
        frame = Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
        for flipped in (0, 1):
            with self.subTest(frame=frame, flipped=flipped):
                tag = self.frame_tag(frame)
                tag["FlippedRotation"] = TagByte(flipped)
                placed = Occupant.read(tag, 5023, facts=FACTS)
                self.assertTrue(placed.occupant.raw)
                self.assertEqual(placed.cell, self.FRAME_CELL)

    def test_a_turn_of_the_lower_tier_reads_the_frame_and_the_cart_it_turned(self):
        """The lower tier's turns (``Schematic.rotated``,
        ``Schematic.flipped``) take an entity's ``Pos``, ``block_pos``,
        ``Facing`` and yaw with the layout, the yaw wrapped into
        [-180, 180), as the game turns an entity's yaw with a structure it
        places turned (``StructureTemplate.placeEntities``, javap, 26.3).
        A frame's yaw is the game's to set from its ``Facing``
        (``ItemFrame.readAdditionalSaveData``) and a cart's from its motion
        (``OldMinecartBehavior.tick``), and no value holds one. So through
        each turn the frame reads as the frame hung on the block it was
        turned beside, and the cart, in the cell over the block it stood
        on, as the cart: though some turn stores a frame's yaw its
        placement does not write, and every quarter turn a cart's another
        than the 0 it was written at. Which turn changes a yaw is the lower
        tier's own arithmetic."""
        frame = Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
        cart = Occupant.minecart("hopper", [Stack("iron_ingot", 64)])
        layout = Schematic.new(3, 2, 3, 5023)
        layout.set_block(1, 1, 0, BlockState("minecraft:stone"))
        layout.set_block(2, 0, 2, BlockState("minecraft:gold_block"))
        layout.entities.append(frame.nbt(5023, cell=(1, 1, 1), facts=FACTS))
        layout.entities.append(cart.nbt(5023, cell=(2, 1, 2), facts=FACTS))

        def standing(turned, name):
            """Where the one block ``name`` stands in ``turned``."""
            cell, = [(x, y, z) for x in range(turned.width)
                     for y in range(turned.height) for z in range(turned.length)
                     if turned.get_block(x, y, z).name == name]
            return cell

        def entity(turned, kind):
            """The one entity of type ``kind`` in ``turned``, and its read."""
            tag, = [tag for tag in turned.entities if tag["id"] == kind]
            return tag, Occupant.read(tag, 5023, facts=FACTS)

        wrapped, faced = [], []
        turns = [(degrees, layout.rotated(degrees)) for degrees in (0, 90, 180, 270)]
        turns += [(axis, layout.flipped(axis)) for axis in ("x", "z")]
        for turn, turned in turns:
            with self.subTest(turn=turn):
                tag, placed = entity(turned, "minecraft:item_frame")
                self.assertFalse(placed.occupant.raw)
                on = placed.occupant.on
                self.assertEqual(placed.occupant, frame.with_on(on))
                self.assertEqual(tuple(c + d for c, d in zip(placed.cell, redstone.STEP[on])),
                                 standing(turned, "minecraft:stone"))
                placement = placed.occupant.placement(placed.cell)
                if to_snbt(tag["Rotation"]) != to_snbt(placement["Rotation"]):
                    wrapped.append(turn)
                tag, placed = entity(turned, "minecraft:hopper_minecart")
                x, y, z = standing(turned, "minecraft:gold_block")
                self.assertEqual(placed, Placed(cart, (x, y + 1, z), None))
                written = cart.nbt(5023, cell=placed.cell, facts=FACTS)
                if to_snbt(tag["Rotation"]) != to_snbt(written["Rotation"]):
                    faced.append(turn)
        self.assertTrue(wrapped, "no turn stored a frame's yaw its placement does not write")
        self.assertTrue({90, 180, 270} <= set(faced),
                        "a quarter turn left a cart's yaw where it was written")

    def test_a_uuid_of_another_shape_reads_raw_and_is_kept_as_stored(self):
        """A ``UUID`` of four ints is carried by ``Placed`` and set aside,
        since a paste gives every entity a fresh one; one of any other shape
        is none a value writes, so the entity reads raw, its ``uuid`` None,
        with that ``UUID`` kept as it was stored."""
        for uuid in (TagIntArray([1, 2, 3]), TagIntArray([1, 2, 3, 4, 5]),
                     TagList([TagInt(1), TagInt(2), TagInt(3), TagInt(4)], 3),
                     TagString("1-2-3-4")):
            for occupant in (Occupant.item_frame(Stack("stick"), on="north"),
                             Occupant.minecart("hopper", [Stack("iron_ingot", 64)])):
                with self.subTest(uuid=uuid, occupant=occupant):
                    if occupant.hangs:
                        tag, cell = self.frame_tag(occupant), self.FRAME_CELL
                    else:
                        tag, cell = self.cart_tag(occupant), self.CART_CELL
                    tag["UUID"] = uuid
                    placed = Occupant.read(tag, 5023, facts=FACTS)
                    self.assertTrue(placed.occupant.raw)
                    self.assertEqual((placed.cell, placed.uuid), (cell, None))
                    self.assertEqual(to_snbt(placed.occupant.nbt(5023, cell=cell)),
                                     to_snbt(tag))
                    given = placed.occupant.nbt(5023, cell=cell, uuid=(5, 6, 7, 8))
                    self.assertEqual(list(given["UUID"]), [5, 6, 7, 8])

    def test_an_entity_no_case_reads_is_kept_where_it_stands(self):
        """The raw value's canonical and describe texts pinned here are this
        library's own."""
        tag = parse_snbt('{Pos:[1.5d,2.25d,-3.5d],UUID:[I;9,8,7,6],'
                         'id:"minecraft:armor_stand",Tags:["x"]}')
        placed = Occupant.read(tag, 5023, facts=FACTS)
        self.assertEqual((placed.cell, placed.uuid), ((1, 2, -4), (9, 8, 7, 6)))
        raw = placed.occupant
        self.assertTrue(raw.raw)
        self.assertEqual(raw.kind, "minecraft:armor_stand")
        self.assertIsNone(raw.signal())
        self.assertIsInstance(raised(raw.count), NBTError)
        self.assertEqual(raw.canonical(),
                         'raw {Pos:[1.5d,2.25d,-3.5d],Tags:["x"],id:"minecraft:armor_stand"}')
        self.assertEqual(raw.describe(), "a minecraft:armor_stand as stored at "
                                         "DataVersion 5023, which no case here reads")
        self.assertEqual(to_snbt(raw.nbt(5023, cell=(1, 2, -4), uuid=(9, 8, 7, 6))),
                         to_snbt(tag))
        self.assertIsInstance(raised(lambda: raw.nbt(4903, cell=(1, 2, -4))), Refused)
        self.assertIsInstance(raised(lambda: raw.nbt(5023, cell=(0, 0, 0))), Refused)
        self.assertIsInstance(raised(lambda: raw.placement((1, 2, -4))), NBTError)
        self.assertIsInstance(raised(lambda: raw.with_on("north")), NBTError)
        self.assertEqual(pickle.loads(pickle.dumps(raw)), raw)
        self.assertEqual(Occupant.read(tag, 5023, facts=NOTHING).occupant, raw)
        frame = Occupant.item_frame(on="north")
        self.assertTrue(Occupant.read(self.frame_tag(frame), 5023,
                                      facts=NOTHING).occupant.raw,
                        "a DataVersion no entity was read at reads raw")

    def test_an_entity_standing_nowhere_is_refused(self):
        for text in ('{id:"minecraft:minecart"}', '{Pos:[1.0d,2.0d],id:"minecraft:pig"}',
                     '{Pos:[1.0d,2.0d,"x"],id:"minecraft:pig"}', '{Pos:[1.0d,2.0d,3.0d]}'):
            with self.subTest(text=text):
                self.assertIsInstance(raised(lambda: Occupant.read(parse_snbt(text),
                                                                   5023, facts=FACTS)),
                                      NBTError)

    def test_an_entity_whose_pos_falls_in_no_cell_is_refused(self):
        """A cell is three 32-bit ints, as a ``block_pos`` is, so a ``Pos``
        whose floor lies past them stands in none; the words are this
        library's own."""
        frame = Occupant.item_frame(on="north")
        for kind, pos in (("minecraft:item_frame", [1.0e300, 64.5, 0.5]),
                          ("minecraft:minecart", [-16.5, 2.0 ** 31, 9.5]),
                          ("minecraft:armor_stand", [0.5, 64.0, -2.0 ** 31 - 0.5])):
            with self.subTest(kind=kind):
                tag = (self.frame_tag(frame) if kind == "minecraft:item_frame"
                       else self.cart_tag(Occupant.minecart()))
                tag.pop("block_pos", None)
                tag["id"] = TagString(kind)
                tag["Pos"] = TagList([TagDouble(axis) for axis in pos], 6)
                for facts in (FACTS, NOTHING):
                    error = raised(lambda: Occupant.read(tag, 5023, facts=facts))
                    self.assertIs(type(error), NBTError)
                    self.assertEqual(str(error), f"a {kind} entity stands in the cell "
                                                 f"its 'Pos' falls in, three finite "
                                                 f"numbers whose floors are 32-bit "
                                                 f"ints, and this one's 'Pos' is "
                                                 f"{tag['Pos']!r}")
        tag = self.cart_tag(Occupant.minecart())
        tag["Pos"] = TagList([TagDouble(2.0 ** 31 - 0.5), TagDouble(-2.0 ** 31),
                              TagDouble(9.5)], 6)
        self.assertEqual(Occupant.read(tag, 5023, facts=FACTS).cell,
                         (2 ** 31 - 1, -2 ** 31, 9))
        self.assertIsInstance(raised(lambda: Occupant.read(
            TagList([]), 5023, facts=FACTS)), NBTError)
        self.assertIsInstance(raised(lambda: Occupant.read(
            self.cart_tag(Occupant.minecart()), "5023", facts=FACTS)), TypeError)

    def test_a_block_entity_reads_back_as_its_value_at_both_versions(self):
        values = (Contents.hopper([Stack("iron_ingot", 64)], cooldown=0),
                  Contents.hopper(cooldown=8), Contents.hopper(),
                  Contents.chest({0: Stack("iron_ingot", 64), 13: Stack("ender_pearl", 16),
                                  26: Stack("water_bucket")}),
                  Contents.furnace(input=Stack("iron_ore", 8), fuel=Stack("coal", 2)),
                  Contents.furnace(output=Stack("iron_ingot", 3), kind="blast_furnace"),
                  Contents.brewing_stand(bottles=[Stack("potion")],
                                         ingredient=Stack("nether_wart")),
                  Contents.comparator(15), Contents.empty("minecraft:crafter"),
                  Contents.hopper({2: Stack("paper", 3).named("Filtre é ☃")}))
        for value in values:
            for version, _ in GAMES:
                with self.subTest(value=value, version=version):
                    tag = value.nbt(version, facts=FACTS)
                    tag.update(parse_snbt("{keepPacked:0b,x:7,y:-60,z:3}"))
                    read = Contents.read(tag, version, facts=FACTS)
                    self.assertFalse(read.raw)
                    self.assertEqual(read, value)

    def test_one_key_added_reads_raw_and_gives_itself_back(self):
        """The raw value's canonical and describe texts pinned here are this
        library's own."""
        value = Contents.hopper([Stack("iron_ingot", 64)])
        tag = value.nbt(5023, facts=FACTS)
        tag["Bogus"] = TagByte(1)
        stored = to_snbt(tag)
        tag.update(parse_snbt("{keepPacked:0b,x:7,y:-60,z:3}"))
        raw = Contents.read(tag, 5023, facts=FACTS)
        self.assertTrue(raw.raw)
        self.assertEqual((raw.kind, raw.items, raw.signal(), raw.cooldown, raw.output),
                         ("minecraft:hopper", (), None, None, None))
        self.assertEqual(raw.canonical(), f"raw {stored}")
        self.assertEqual(to_snbt(raw.tag()), stored)
        self.assertEqual(to_snbt(raw.nbt(5023, facts=FACTS)), stored)
        self.assertEqual(raw.describe(), "a minecraft:hopper block entity as stored "
                                         "at DataVersion 5023, which no case here "
                                         "reads")
        self.assertIsInstance(raised(raw.count), NBTError)
        self.assertNotEqual(raw, value)
        self.assertEqual(raw, Contents.read(tag, 5023, facts=FACTS))
        self.assertNotEqual(raw, Contents.read(tag, 4903, facts=FACTS))
        self.assertEqual(pickle.loads(pickle.dumps(raw)), raw)
        self.assertEqual(raw.missing(4903), ())

    def test_what_no_value_writes_reads_raw(self):
        """A later entry at one slot, a count of another type, a slot past
        the container, an intent key of another kind, a kind no case reads
        and an unprobed DataVersion: each kept as stored, never refused."""
        for text, version in (
                ('{Items:[{Slot:0b,count:1,id:"minecraft:stick"},{Slot:0b,count:2,'
                 'id:"minecraft:stick"}],TransferCooldown:-1,components:{},'
                 'id:"minecraft:hopper"}', 5023),
                ('{Items:[{Slot:0b,count:1b,id:"minecraft:stick"}],TransferCooldown:-1,'
                 'components:{},id:"minecraft:hopper"}', 5023),
                ('{Items:[{Slot:7b,count:1,id:"minecraft:stick"}],TransferCooldown:-1,'
                 'components:{},id:"minecraft:hopper"}', 5023),
                ('{Items:[{Slot:0,count:1,id:"minecraft:stick"}],TransferCooldown:-1,'
                 'components:{},id:"minecraft:hopper"}', 5023),
                ('{Items:[],TransferCooldown:0s,components:{},id:"minecraft:hopper"}',
                 5023),
                ('{Items:[],TransferCooldown:4,components:{},id:"minecraft:chest"}', 5023),
                ('{OutputSignal:16,components:{},id:"minecraft:comparator"}', 5023),
                ('{Items:[{Slot:0b,count:1,id:"minecraft:stick"}],components:{},'
                 'crafting_ticks_remaining:0,disabled_slots:[I;],id:"minecraft:crafter",'
                 'triggered:0}', 5023),
                ('{Items:[],components:{},id:"minecraft:furnace",cooking_time_spent:0s,'
                 'cooking_total_time:0s,lit_time_remaining:0s,lit_total_time:0s,'
                 'RecipesUsed:{}}', 5023),
                ('{RecordItem:{count:1,id:"minecraft:music_disc_cat"},components:{},'
                 'id:"minecraft:jukebox"}', 5023),
                ('{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper"}',
                 4671)):
            with self.subTest(text=text, version=version):
                tag = parse_snbt(text)
                read = Contents.read(tag, version, facts=FACTS)
                self.assertTrue(read.raw)
                self.assertEqual(to_snbt(read.nbt(version)), to_snbt(tag))

    def test_a_raw_value_pickles_back_every_tag_it_read(self):
        """At every pickle protocol a raw value comes back as the same tags
        it read, byte for byte: a NaN, an infinity, a negative zero, an empty
        list's element type and an int array among them, none of which SNBT
        text keeps. One holding what no NBT file can is refused a pickle."""
        tag = parse_snbt('{TransferCooldown:-1,components:{},id:"minecraft:hopper",'
                         'keepPacked:0b,x:1,y:2,z:3}')
        tag["Items"] = TagList([], 10)
        tag["Bogus"] = TagDouble(math.nan)
        tag["Far"] = TagList([TagDouble(math.inf), TagDouble(-0.0)], 6)
        tag["Cells"] = TagIntArray([1, -2])
        raw = Contents.read(tag, 5023, facts=FACTS)
        stored = self.frame_tag(Occupant.item_frame(on="north"))
        stored["Bogus"] = TagFloat(math.nan)
        stored["Odd"] = TagList([], 10)
        frame = Occupant.read(stored, 5023, facts=FACTS).occupant
        for value, render in ((raw, lambda read: read.nbt(5023)),
                              (frame, lambda read: read.nbt(5023, cell=self.FRAME_CELL))):
            self.assertTrue(value.raw)
            for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
                with self.subTest(kind=value.kind, protocol=protocol):
                    back = pickle.loads(pickle.dumps(value, protocol=protocol))
                    self.assertEqual(back, value)
                    self.assertEqual(hash(back), hash(value))
                    self.assertEqual(encode(render(back)), encode(render(value)))
        self.assertIsInstance(raw.nbt(5023)["Bogus"], TagDouble)
        self.assertEqual(raw.nbt(5023)["Items"].element_type, 10)
        mixed = parse_snbt('{components:{},id:"minecraft:jukebox"}')
        mixed["Odd"] = TagList([TagByte(1), TagInt(2)], 1)
        odd = Contents.read(mixed, 5023, facts=FACTS)
        self.assertTrue(odd.raw)
        self.assertIsInstance(raised(lambda: pickle.dumps(odd)), NBTError)

    def test_a_block_entity_with_no_type_is_refused(self):
        """The words are this library's own."""
        for text in ("{Items:[]}", "{id:5}", '{id:""}'):
            with self.subTest(text=text):
                error = raised(lambda: Contents.read(parse_snbt(text), 5023, facts=FACTS))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error), "a block entity names its type in 'id', "
                                             "and this one names none")
        self.assertIsInstance(raised(lambda: Contents.read(TagList([]), 5023)), NBTError)
        self.assertIsInstance(raised(lambda: Contents.read(
            parse_snbt('{id:"minecraft:chest"}'), None)), TypeError)

    # -- against the game's own saves (fixtures/contents.json), over the
    # -- generated contents table ---------------------------------------------

    def test_every_block_entity_the_game_saved_reads_back_as_its_case(self):
        """At every DataVersion read, as a chunk stores it: the case's own
        value, which writes the game's text back."""
        fixture = vendored()
        for case in contents_cases.BLOCK_ENTITY_CASES:
            value = case.make()
            for version, text in fixture.block_entities[case.name].game.items():
                with self.subTest(case=case.name, version=version):
                    read = Contents.read(stored(text), version)
                    self.assertFalse(read.raw)
                    self.assertEqual(read, value)
                    self.assertEqual(read.items, value.items)
                    self.assertEqual(to_snbt(read.nbt(version)), text)

    def test_a_saved_block_entity_with_one_key_added_reads_raw_at_its_version(self):
        """Kept as stored, never the case's value, written back as it was
        stored at its own DataVersion and refused at any other. The refusal's
        words are this library's own."""
        fixture = vendored()
        for case in contents_cases.BLOCK_ENTITY_CASES:
            value = case.make()
            for version, text in fixture.block_entities[case.name].game.items():
                with self.subTest(case=case.name, version=version):
                    tag = parse_snbt(text)
                    tag["Bogus"] = TagByte(1)
                    kept = to_snbt(tag)
                    tag.update(parse_snbt(POSITION))
                    raw = Contents.read(tag, version)
                    self.assertTrue(raw.raw)
                    self.assertNotEqual(raw, value)
                    self.assertIsNone(raw.signal())
                    self.assertEqual(to_snbt(raw.nbt(version)), kept)
                    for other in contents_facts.PROBED_VERSIONS:
                        if other == version:
                            continue
                        error = raised(lambda: raw.nbt(other))
                        self.assertIs(type(error), Refused)
                        self.assertEqual(str(error), f"a {value.kind} block entity read "
                                                     f"at DataVersion {version} is stored "
                                                     f"only at that DataVersion: nothing "
                                                     f"here converts one")

    def test_a_block_entity_one_game_saved_is_read_at_anothers_version_as_that_game_saves(self):
        """Read at the other game's DataVersion, a case is its value only
        where both games save it alike; where they do not -- the furnaces'
        times, shorts in 26.2 and ints in 26.3, and the brewing stand's
        keys -- it reads raw, for nothing here converts one game's block
        entity into another's."""
        fixture = vendored()
        apart = 0
        for case in contents_cases.BLOCK_ENTITY_CASES:
            value = case.make()
            saved = fixture.block_entities[case.name].game
            for version, text in saved.items():
                for other in saved:
                    if other == version:
                        continue
                    with self.subTest(case=case.name, saved=version, read=other):
                        read = Contents.read(stored(text), other)
                        if text == saved[other]:
                            self.assertEqual((read.raw, read), (False, value))
                        else:
                            apart += 1
                            self.assertTrue(read.raw)
                            self.assertEqual(to_snbt(read.nbt(other)), text)
        self.assertGreater(apart, 0, "a case two games save otherwise was read")

    #: What each furnace kind keeps once it has smelted one item on one coal
    #: and gone out: the recipe it used (and the item it made), the coal's
    #: burn time there, the recipe's cook time there, and the speed it
    #: burned at (26.3's alone).
    #: Coal burns 1600 ticks, and half that in a smoker or a blast furnace
    #: (26.2's ``SmokerBlockEntity`` and ``BlastFurnaceBlockEntity``
    #: ``getBurnDuration``; 26.3's ``cooking/time_coal``); a recipe cooks in
    #: 200, and in half that there (26.2's default cook times for smelting,
    #: blasting and smoking; 26.3's 200 over the speed of 2 its
    #: ``cooking/speed_default`` gives the two blocks of
    #: ``block/fast_cooking``). Read off both jars.
    BURNED = {
        "minecraft:furnace": ("minecraft:iron_ingot_from_smelting_raw_iron",
                              "iron_ingot", 1600, 200, 1.0),
        "minecraft:smoker": ("minecraft:cooked_beef_from_smoking",
                             "cooked_beef", 800, 100, 2.0),
        "minecraft:blast_furnace": ("minecraft:iron_ingot_from_blasting_raw_iron",
                                    "iron_ingot", 800, 100, 2.0),
    }

    def burned(self, value, version):
        """The block entity of ``value``, a furnace kind's, as a chunk
        stores one the game has burned in: the game's own empty block
        entity at ``version`` (``fixtures/contents.json``) with what
        ``value`` holds, and what its kind keeps of what it burned
        (:data:`BURNED`) at the game's own width, a short in 26.2 and an
        int from 26.3 on."""
        recipe, _, lit, cook, speed = self.BURNED[value.kind]
        tag = parse_snbt(vendored().kinds[value.kind].empty[version])
        width = type(tag["lit_total_time"])
        tag["Items"] = value.nbt(version)["Items"]
        tag["lit_total_time"] = width(lit)
        tag["cooking_total_time"] = width(cook)
        tag["RecipesUsed"] = TagCompound([(recipe, TagInt(1))])
        if "speed_multiplier" in tag:
            tag["speed_multiplier"] = TagFloat(speed)
        tag.update(parse_snbt(POSITION))
        return tag

    def test_a_furnace_the_game_has_burned_in_reads_as_what_it_holds_at_rest(self):
        """A furnace, a smoker or a blast furnace keeps what it has burned:
        it sets the burn time of the fuel it lights, the speed that fuel
        gives it (26.3 alone keeps one), the cook time of the item in its
        input slot and the recipes it has used as it works, and nothing it
        does at rest sets them back (``AbstractFurnaceBlockEntity``, javap,
        26.3 and 26.2). So one laid as the game leaves it, unlit once it
        has smelted an item on a coal and burned the coal out
        (:meth:`burned`), reads as what it holds -- nothing once a hopper
        has taken what it made, or that still in its output slot -- at
        every DataVersion read: the rule's furnace, and the stacks the
        static model reads of it (``stored_items``). What it writes back
        is that value's own."""
        for kind, (_, result, *_) in self.BURNED.items():
            for value in (Contents.furnace(kind=kind),
                          Contents.furnace(output=Stack(result), kind=kind)):
                for version in contents_facts.PROBED_VERSIONS:
                    with self.subTest(value=value, version=version):
                        tag = self.burned(value, version)
                        read = Contents.read(tag, version)
                        self.assertFalse(read.raw)
                        self.assertEqual(read, value)
                        self.assertEqual(read.items, value.items)
                        held = stored_items(tag, slots=3, data_version=version)
                        self.assertEqual((held.dropped, held.unread), ((), ()))
                        self.assertEqual([(slot, stack.item, stack.count)
                                          for slot, stack in read.items],
                                         [(stack.slot, stack.item, stack.count)
                                          for stack in held.stacks])
                        self.assertEqual(to_snbt(read.nbt(version)),
                                         to_snbt(value.nbt(version)))
        self.assertEqual(Contents.read(self.burned(Contents.furnace(), 5023), 5023),
                         Contents.empty("minecraft:furnace"))

    def test_a_furnace_still_burning_or_keeping_another_record_reads_raw(self):
        """What a furnace has left to count down is compared: one still lit
        (``lit_time_remaining`` above 0) or partway through an item
        (``cooking_time_spent`` above 0) reads raw. What it keeps of what it
        burned is held to the type the game's own empty block entity holds
        there, and the game saves every key of it, so one of another width,
        a speed of another type, a speed in 26.2 (which keeps none), recipes
        that are no compound of ints, or any of it left out, is no furnace
        a value reads; and it is a furnace kind's alone, so a hopper or a
        chest holding any of it reads raw. Each is kept as stored."""
        value = Contents.furnace(output=Stack("iron_ingot"), kind="blast_furnace")
        cases = []
        for version in contents_facts.PROBED_VERSIONS:
            width = type(self.burned(value, version)["lit_total_time"])
            wrong = TagShort if width is TagInt else TagInt
            cases += [(version, "lit_time_remaining", width(5)),
                      (version, "cooking_time_spent", width(37)),
                      (version, "lit_total_time", wrong(800)),
                      (version, "cooking_total_time", wrong(100)),
                      (version, "RecipesUsed", TagList([], 0)),
                      (version, "RecipesUsed", parse_snbt(
                          '{"minecraft:iron_ingot_from_blasting_raw_iron":1b}')),
                      (version, "speed_multiplier",
                       TagDouble(2.0) if "speed_multiplier" in self.burned(value, version)
                       else TagFloat(2.0))]
        for version, key, given in cases:
            with self.subTest(version=version, key=key, given=to_snbt(given)):
                tag = self.burned(value, version)
                tag[key] = given
                read = Contents.read(tag, version)
                self.assertTrue(read.raw)
                self.assertEqual(read.items, ())
                self.assertEqual(to_snbt(read.nbt(version)), to_snbt(TagCompound(
                    (name, held) for name, held in tag.items()
                    if name not in ("keepPacked", "x", "y", "z"))))
        for version in contents_facts.PROBED_VERSIONS:
            keys = [key for key in ("RecipesUsed", "cooking_total_time",
                                    "lit_total_time", "speed_multiplier")
                    if key in self.burned(value, version)]
            for key in keys:
                with self.subTest(version=version, absent=key):
                    tag = self.burned(value, version)
                    del tag[key]
                    self.assertTrue(Contents.read(tag, version).raw)
            for other in (Contents.hopper(cooldown=0), Contents.chest()):
                for key in keys:
                    with self.subTest(version=version, kind=other.kind, key=key):
                        tag = other.nbt(version)
                        tag[key] = self.burned(value, version)[key]
                        tag.update(parse_snbt(POSITION))
                        self.assertTrue(Contents.read(tag, version).raw)

    def test_every_entity_the_game_saved_reads_back_where_it_was_placed(self):
        """At the DataVersion of the newest game's test server: the case's
        occupant, its cell and its ``UUID``, which write the game's text
        back."""
        fixture = vendored()
        version = fixture.entities.data_version
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            text = fixture.entities.cases[case.name].game
            with self.subTest(case=case.name):
                placed = Occupant.read(parse_snbt(text), version)
                self.assertFalse(placed.occupant.raw)
                self.assertEqual(placed, Placed(occupant, case.cell, case.uuid))
                self.assertEqual(to_snbt(laid_over(placed.occupant.nbt(
                    version, cell=placed.cell, uuid=placed.uuid, on_rail=case.on_rail),
                    case)), text)

    def test_a_saved_entity_with_one_key_added_reads_raw_where_it_stands(self):
        fixture = vendored()
        version = fixture.entities.data_version
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            with self.subTest(case=case.name):
                tag = parse_snbt(fixture.entities.cases[case.name].game)
                tag["Bogus"] = TagByte(1)
                placed = Occupant.read(tag, version)
                self.assertTrue(placed.occupant.raw)
                self.assertNotEqual(placed.occupant, occupant)
                self.assertEqual((placed.cell, placed.uuid), (case.cell, case.uuid))
                self.assertEqual(to_snbt(placed.occupant.nbt(version, cell=case.cell,
                                                             uuid=case.uuid)), to_snbt(tag))

    def test_a_saved_frame_with_one_placement_key_moved_reads_as_the_game_hangs_it(self):
        """Each frame and painting the game saved, with one key that places
        it moved, reads as the game would hang it as it loads it: the game
        takes a ``block_pos`` a cell from the ``Pos`` and sets the ``Pos``
        from it and its facing (``_takes_block_pos``) -- a frame's
        ``Facing``, a byte of the game's 3D order, and a painting's
        ``facing``, a byte of its 2D one. Its ``block_pos`` moved a cell,
        it is the one hung where that says; its ``Pos`` moved a cell, it is
        the planned one, since the game puts the ``Pos`` back; its facing
        turned, it is the one hung on the other side, in its cell."""
        fixture = vendored()
        version = fixture.entities.data_version
        frames = [case for case in contents_cases.ENTITY_CASES if case.make().hangs]
        self.assertTrue(frames)
        self.assertIn("minecraft:painting", {case.make().kind for case in frames})
        for case in frames:
            occupant, (x, y, z) = case.make(), case.cell
            text = fixture.entities.cases[case.name].game
            pos = parse_snbt(text)["Pos"]
            if occupant.kind == "minecraft:painting":
                facing_key, order = "facing", contents._FACING_2D
            else:
                facing_key, order = "Facing", FACINGS
            facing = int(parse_snbt(text)[facing_key])
            turned = (facing + 1) % len(order)
            for key, moved, hung in (
                    ("block_pos", TagIntArray([x + 1, y, z]),
                     Placed(occupant, (x + 1, y, z), case.uuid)),
                    ("block_pos", TagIntArray([x, y - 1, z]),
                     Placed(occupant, (x, y - 1, z), case.uuid)),
                    ("Pos", TagList([TagDouble(float(pos[0]) + 1.0), pos[1], pos[2]],
                                    TAG_DOUBLE),
                     Placed(occupant, case.cell, case.uuid)),
                    (facing_key, TagByte(turned),
                     Placed(occupant.with_on(redstone.OPPOSITE[order[turned]]),
                            case.cell, case.uuid))):
                with self.subTest(case=case.name, key=key, moved=to_snbt(moved)):
                    tag = parse_snbt(text)
                    tag[key] = moved
                    self.assertEqual(Occupant.read(tag, version), hung)
                    if key != "Pos":
                        self.assertNotEqual(hung, Placed(occupant, case.cell, case.uuid))

    def test_a_saved_frame_stored_with_another_rotation_reads_as_the_game_rewrites_it(self):
        """The game sets a frame's yaw and pitch from its ``Facing`` on load
        (``ItemFrame.readAdditionalSaveData``, javap, 26.3), and the lower
        tier wraps a turned yaw into [-180, 180): each frame the game saved,
        stored with its yaw wrapped, or any other two floats, is the same
        frame."""
        fixture = vendored()
        version = fixture.entities.data_version
        wrapped = 0
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            if not occupant.hangs:
                continue
            text = fixture.entities.cases[case.name].game
            yaw, pitch = (float(angle) for angle in parse_snbt(text)["Rotation"])
            turned = ((yaw + 180.0) % 360.0) - 180.0
            wrapped += turned != yaw
            for angles in ((turned, pitch), (12.5, 45.0), (-yaw, -pitch)):
                with self.subTest(case=case.name, rotation=angles):
                    tag = parse_snbt(text)
                    tag["Rotation"] = TagList([TagFloat(angle) for angle in angles],
                                              TAG_FLOAT)
                    self.assertEqual(Occupant.read(tag, version),
                                     Placed(occupant, case.cell, case.uuid))
        self.assertGreater(wrapped, 0, "a frame whose yaw the lower tier wraps was read")

    def test_a_saved_cart_moved_within_its_cell_reads_equal_and_out_of_it_at_its_new_cell(self):
        """A cart's motion, whether it is on the ground, how far it has
        fallen, where in its cell it stands and which way it faces are
        play state; a cart that rolled to another cell reads where it now
        stands."""
        fixture = vendored()
        version = fixture.entities.data_version
        carts = [case for case in contents_cases.ENTITY_CASES if not case.make().hangs]
        self.assertTrue(carts)
        for case in carts:
            occupant, (x, y, z) = case.make(), case.cell
            text = fixture.entities.cases[case.name].game
            with self.subTest(case=case.name):
                tag = parse_snbt(text)
                tag["Pos"] = TagList([TagDouble(x + 0.01), TagDouble(y + 0.4375),
                                      TagDouble(z + 0.99)], TAG_DOUBLE)
                tag["Motion"] = TagList([TagDouble(0.0), TagDouble(-0.0784),
                                         TagDouble(0.0)], TAG_DOUBLE)
                tag["OnGround"] = TagByte(0)
                tag["fall_distance"] = TagDouble(0.25)
                tag["Rotation"] = TagList([TagFloat(-135.0), TagFloat(0.0)], TAG_FLOAT)
                self.assertEqual(Occupant.read(tag, version),
                                 Placed(occupant, case.cell, case.uuid))
                tag["Pos"] = TagList([TagDouble(x - 0.5), TagDouble(y - 1.0),
                                      TagDouble(z + 0.5)], TAG_DOUBLE)
                self.assertEqual(Occupant.read(tag, version),
                                 Placed(occupant, (x - 1, y - 1, z), case.uuid))

    def test_a_saved_cart_stored_with_another_rotation_reads_equal(self):
        """Each cart the game saved, stored facing another way -- a
        quarter, a half or three quarters round, its yaw wrapped as the
        lower tier wraps a turned one, or any two floats -- is the same
        cart: the game sets a cart's yaw and pitch itself
        (``OldMinecartBehavior.tick``, javap, 26.3)."""
        fixture = vendored()
        version = fixture.entities.data_version
        carts = [case for case in contents_cases.ENTITY_CASES
                 if case.make().kind in CARTS]
        self.assertTrue(carts)
        for case in carts:
            occupant = case.make()
            text = fixture.entities.cases[case.name].game
            self.assertEqual(list(parse_snbt(text)["Rotation"]), [0.0, 0.0])
            for angles in ((90.0, 0.0), (-180.0, 0.0), (-90.0, -0.0), (12.5, 45.0)):
                with self.subTest(case=case.name, rotation=angles):
                    tag = parse_snbt(text)
                    tag["Rotation"] = TagList([TagFloat(angle) for angle in angles],
                                              TAG_FLOAT)
                    self.assertEqual(Occupant.read(tag, version),
                                     Placed(occupant, case.cell, case.uuid))

    def test_a_saved_cart_turned_round_reads_equal(self):
        """Each cart the game saved holds ``FlippedRotation:0b``, the
        flag it flips as a moving cart reverses (``OldMinecartBehavior.tick``,
        javap, 26.3); stored turned round, it is the same cart where it
        stands."""
        fixture = vendored()
        version = fixture.entities.data_version
        carts = [case for case in contents_cases.ENTITY_CASES
                 if case.make().kind in CARTS]
        self.assertTrue(carts)
        for case in carts:
            occupant = case.make()
            text = fixture.entities.cases[case.name].game
            with self.subTest(case=case.name):
                self.assertEqual(to_snbt(parse_snbt(text)["FlippedRotation"]), "0b")
                tag = parse_snbt(text)
                tag["FlippedRotation"] = TagByte(1)
                self.assertEqual(Occupant.read(tag, version),
                                 Placed(occupant, case.cell, case.uuid))

    def test_what_the_game_made_of_each_witness_reads_as_what_it_holds(self):
        """What the game kept of what no value builds is a value: the
        hopper it emptied of a key it does not read, a slot past its size
        and an item it lacks; the frame holding the one item it kept of
        five, turned the one eighth it kept of nine; each cart it emptied of
        a slot past its size; the lectern whose page past its book it moved
        to the last; the dispenser whose rocket it kept with 256 of its 257
        stars. The stack it kept past its size, the written book it kept
        not resolved, and the rocket whose flight past a byte it loaded as
        a flight of 0, are no value here, and read raw: kept as stored,
        never refused. The villager whose type it read as plains is the
        plains villager, and the one it loaded unable to pick anything up,
        which no value writes, reads raw; the chicken stored with no
        ``variant``, which it loaded as the temperate, is the temperate
        chicken."""
        fixture = vendored()
        expected = {
            "w.unknown_key": Contents.hopper(),
            "w.slot_past_size": Contents.hopper(),
            "w.unknown_item": Contents.hopper(),
            "w.overstack": None,
            "w.frame_count": Occupant.item_frame(Stack("iron_ingot"), on="north"),
            "w.frame_rotation": Occupant.item_frame(on="north", rotation=1),
            "w.chest_cart_slot_past_size": Occupant.minecart("chest"),
            "w.hopper_cart_slot_past_size": Occupant.minecart("hopper"),
            "w.page_past_book": Contents.lectern(Book(15, title="Key"), 14),
            "w.book_no_resolved": None,
            "w.flight_past_byte": None,
            "w.stars_past_cap": Contents.dispenser([Stack(
                "firework_rocket", fireworks=Fireworks(
                    1, (Star("small_ball", ("red",)),) * 256))]),
            "w.villager_type": Occupant.villager(),
            "w.villager_loot": None,
            "w.chicken_variant": Occupant.chicken(),
        }
        self.assertEqual(sorted(expected), sorted(witness.name for witness
                                                  in contents_cases.WITNESSES))
        for witness in contents_cases.WITNESSES:
            for version, text in fixture.witnesses[witness.name].game.items():
                with self.subTest(witness=witness.name, version=version):
                    if witness.section == "entity":
                        given = parse_snbt(witness.given)
                        cell = (tuple(given["block_pos"]) if "block_pos" in given
                                else tuple(math.floor(axis) for axis in given["Pos"]))
                        placed = Occupant.read(parse_snbt(text), version)
                        if expected[witness.name] is None:
                            self.assertTrue(placed.occupant.raw)
                            self.assertEqual((placed.cell, placed.uuid),
                                             (cell, tuple(given["UUID"])))
                            self.assertEqual(to_snbt(placed.occupant.nbt(
                                version, cell=cell, uuid=placed.uuid)), text)
                            continue
                        self.assertEqual(placed, Placed(expected[witness.name], cell,
                                                        tuple(given["UUID"])))
                        continue
                    read = Contents.read(stored(text), version)
                    if expected[witness.name] is None:
                        self.assertTrue(read.raw)
                        self.assertEqual(to_snbt(read.nbt(version)), text)
                        self.assertIsInstance(raised(read.count), NBTError)
                    else:
                        self.assertEqual((read.raw, read), (False, expected[witness.name]))


class CorpusTests(unittest.TestCase):
    """Every block entity case and stack case as the game saved it, at every
    DataVersion read: the oracle is the game's own text in
    ``fixtures/contents.json``, and each value's composition -- the game's
    own empty block entity of its kind, with the value's intent laid over it
    -- is held to it as ``to_snbt`` text, case by case."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = vendored()
        cls.versions = tuple(version for version, _ in cls.fixture.games)

    def cases(self):
        """Every block entity case, with the game's answer and its value."""
        for case in contents_cases.BLOCK_ENTITY_CASES:
            yield case, self.fixture.block_entities[case.name], case.make()

    def test_the_game_answered_every_case_at_every_version_read(self):
        self.assertEqual(self.versions, contents_facts.PROBED_VERSIONS)
        self.assertEqual(sorted(self.fixture.block_entities),
                         sorted(case.name for case in contents_cases.BLOCK_ENTITY_CASES))
        self.assertEqual(sorted(self.fixture.stacks),
                         sorted(case.name for case in contents_cases.STACK_CASES))
        self.assertIn("hopper.rest", self.fixture.block_entities)
        for case, answer, _ in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(tuple(answer.game), self.versions)
                self.assertEqual(tuple(answer.signal), self.versions)

    def test_each_case_was_given_as_the_code_writes_it(self):
        """The corpus is the code's: the game was given each value's tag, on
        the block ``contents`` writes its kind on."""
        for case, answer, value in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(answer.given, to_snbt(contents_cases.given(case)))
                self.assertEqual(answer.given, to_snbt(value.tag()))
                self.assertEqual(answer.kind, value.kind)
                self.assertEqual(answer.block, contents._KIND_BLOCK[value.kind])
                self.assertEqual(kind_of(answer.block), value.kind)

    def test_nbt_is_the_games_own_save_at_every_version(self):
        for case, answer, value in self.cases():
            for version in self.versions:
                with self.subTest(case=case.name, version=version):
                    self.assertEqual(to_snbt(value.nbt(version)), answer.game[version])

    def test_the_game_kept_every_key_and_value_it_was_given(self):
        for case, answer, _ in self.cases():
            given = parse_snbt(answer.given)
            for version in self.versions:
                with self.subTest(case=case.name, version=version):
                    self.assertEqual(uncontained(given, parse_snbt(answer.game[version])), [])

    def test_the_games_save_is_its_empty_block_entity_laid_with_what_it_was_given(self):
        for case, answer, _ in self.cases():
            for version in self.versions:
                with self.subTest(case=case.name, version=version):
                    laid = parse_snbt(self.fixture.kinds[answer.kind].empty[version])
                    laid.update(parse_snbt(answer.given))
                    self.assertEqual(to_snbt(laid), answer.game[version])

    def test_what_a_comparator_reads_is_what_the_game_read(self):
        for case, answer, value in self.cases():
            for version in self.versions:
                with self.subTest(case=case.name, version=version):
                    self.assertEqual(value.signal(), answer.signal[version])

    def test_a_sorters_two_fills_read_as_the_game_read_them(self):
        """41 ingots in a hopper beside four single named sticks read 2,
        and 42 read 3, at every game read."""
        for name, level in (("hopper.sorter_2", 2), ("hopper.sorter_3", 3)):
            answer = self.fixture.block_entities[name]
            with self.subTest(case=name):
                self.assertEqual(set(answer.signal.values()), {level})
                value = next(case.make() for case in contents_cases.BLOCK_ENTITY_CASES
                             if case.name == name)
                self.assertEqual(value.signal(), level)

    def test_every_kind_has_its_empty_case_at_every_version(self):
        """Read from ``{id: kind}`` alone, the game's save is the kind's
        empty block entity, which the empty value writes."""
        for kind in KINDS:
            name = f"empty.{kind.partition(':')[2]}"
            answer = self.fixture.block_entities[name]
            with self.subTest(kind=kind):
                self.assertEqual(answer.kind, kind)
                self.assertEqual(answer.given, f'{{id:"{kind}"}}')
                for version in self.versions:
                    self.assertEqual(answer.game[version],
                                     self.fixture.kinds[kind].empty[version])
                    self.assertEqual(to_snbt(Contents.empty(kind).nbt(version)),
                                     answer.game[version])

    def test_carried_is_whether_the_newest_game_read_every_case_of_the_kind_as_its_own(self):
        """Per case, the fixture says whether the newest game's own chunk
        fixer turned each older game's save into the newest game's; per
        kind, the generated table says it of every case of the kind, and of
        every kind at the newest DataVersion."""
        newest = contents_facts.NEWEST
        older = [version for version in self.versions if version != newest]
        self.assertTrue(older)
        cases = {}
        for case, answer, value in self.cases():
            self.assertEqual(sorted(answer.carried), older)
            cases.setdefault(value.kind, []).append(answer)
        for kind in KINDS:
            with self.subTest(kind=kind):
                for version in older:
                    self.assertEqual(contents_facts.carried(kind, version),
                                     all(answer.carried[version] for answer in cases[kind]))
                self.assertTrue(contents_facts.carried(kind, newest))

    def test_the_newest_game_reads_every_older_case_as_its_own(self):
        """Every case of the corpus, the empties built on the read
        templates among them: the older game's save of it, in a chunk of
        that game's DataVersion, is the newest game's own save of the case
        once the newest game's chunk fixer has turned the chunk."""
        for case, answer, _ in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(set(answer.carried.values()), {True})

    def test_every_stack_is_stored_as_the_game_stores_it(self):
        """Given as its canonical text, the game's save at every version,
        read back as itself, and the game's most of its item its size."""
        for case in contents_cases.STACK_CASES:
            stack, answer = case.make(), self.fixture.stacks[case.name]
            with self.subTest(case=case.name):
                self.assertEqual(answer.given, stack.canonical())
                for version in self.versions:
                    self.assertEqual(to_snbt(stack.nbt(version)), answer.game[version])
                    self.assertEqual(Stack.read(parse_snbt(answer.game[version])), stack)
                    self.assertEqual(stack.max_size, answer.max[version])
                    self.assertEqual(item_registry.max_stack_size(stack.item, version),
                                     answer.max[version])


class FactsTests(unittest.TestCase):
    """The generated contents table is the fixture's: the games it read,
    each kind's template, fresh save and slots, each entity kind's template
    and slots; and it agrees with the item registry, the machine verdicts'
    game and driver, and the generated block facts."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = vendored()

    def test_the_games_read_are_the_fixtures_and_the_item_registrys(self):
        games = contents_facts.GAMES
        self.assertEqual(games, self.fixture.games)
        self.assertGreaterEqual(len(games), 2)
        self.assertEqual(contents_facts.PROBED_VERSIONS, item_registry.VERSIONS)
        self.assertEqual(contents_facts.PROBED_VERSIONS, tuple(version for version, _ in games))
        for version, game in games:
            self.assertEqual(item_registry.game_of(version), game)
        self.assertEqual(contents_facts.NEWEST, proven.DATA_VERSION)
        self.assertEqual(contents_facts.NEWEST, item_registry.DATA_VERSION)
        self.assertEqual(contents_facts.NEWEST, contents_facts.PROBED_VERSIONS[-1])

    def test_the_entities_were_read_in_the_newest_games_test_server(self):
        entities = self.fixture.entities
        self.assertIsNotNone(entities, "the entities have been read from the game")
        self.assertEqual(contents_facts.ENTITY_VERSIONS, (entities.data_version,))
        self.assertEqual((entities.data_version, entities.game), contents_facts.GAMES[-1])
        self.assertEqual(contents_facts.BENCH, entities.bench,
                         "the table names the driver the fixture's answers came through")

    def test_the_kinds_are_the_fixtures(self):
        self.assertEqual(contents_facts.KINDS, KINDS)
        self.assertEqual(tuple(self.fixture.kinds), KINDS)
        self.assertEqual(contents_facts.ENTITY_KINDS, ENTITY_KINDS)
        self.assertEqual(tuple(self.fixture.entities.kinds), ENTITY_KINDS)
        self.assertEqual(contents_facts.COMPONENTS, COMPONENTS)

    def test_every_template_is_the_games_save(self):
        """Each kind's empty block entity and, where it saves otherwise, the
        one the game made fresh, at every version read; each entity kind's
        empty entity at the newest, and none at a version no entity was
        read at."""
        fresh = 0
        for kind in KINDS:
            answer = self.fixture.kinds[kind]
            for version in contents_facts.PROBED_VERSIONS:
                with self.subTest(kind=kind, version=version):
                    self.assertEqual(to_snbt(contents_facts.empty(kind, version)),
                                     answer.empty[version])
                    made = contents_facts.fresh(kind, version)
                    if version not in answer.fresh:
                        self.assertIsNone(made)
                        continue
                    fresh += 1
                    self.assertEqual(to_snbt(made), answer.fresh[version])
                    self.assertNotEqual(answer.fresh[version], answer.empty[version],
                                        "a fresh save is kept only where it differs")
        self.assertEqual(fresh, sum(len(self.fixture.kinds[kind].fresh) for kind in KINDS))
        for kind in ENTITY_KINDS:
            with self.subTest(kind=kind):
                for version in contents_facts.PROBED_VERSIONS:
                    found = contents_facts.entity_empty(kind, version)
                    if version in contents_facts.ENTITY_VERSIONS:
                        self.assertEqual(to_snbt(found),
                                         self.fixture.entities.kinds[kind].empty)
                    else:
                        self.assertIsNone(found)

    def test_each_kinds_slots_are_the_games_and_the_generated_block_facts(self):
        newest = contents_facts.NEWEST
        for kind in KINDS:
            answer = self.fixture.kinds[kind]
            with self.subTest(kind=kind):
                self.assertEqual(contents_facts.container_slots(kind), answer.slots)
                self.assertEqual(contents._SLOTS[kind], answer.slots)
                self.assertEqual(Contents.empty(kind).slots, answer.slots)
                for block in answer.blocks[newest]:
                    found, slots = block_entity_of(block)
                    self.assertEqual((found, None if slots < 0 else slots),
                                     (kind, answer.slots))
        for kind in ENTITY_KINDS:
            with self.subTest(kind=kind):
                slots = self.fixture.entities.kinds[kind].slots
                self.assertEqual(contents_facts.entity_slots(kind), slots)
                if kind in CARTS:
                    self.assertEqual(Occupant.minecart(CARTS[kind]).slots, slots)
                else:
                    self.assertIsNone(slots)

    def test_the_values_defaults_are_the_games_own(self):
        """An intent equal to the game's own value is no intent, so each of
        the values' defaults is the template's value, of the type the
        intent writes; and no entity template holds a key its placement
        writes."""
        for kind in KINDS:
            for version in contents_facts.PROBED_VERSIONS:
                template = contents_facts.empty(kind, version)
                for key in contents._INTENT_KEYS[kind]:
                    with self.subTest(kind=kind, version=version, key=key):
                        self.assertIsInstance(template.get(key), contents._INTENT[key])
                        held = template[key]
                        self.assertEqual(list(held) if isinstance(held, TagList) else int(held),
                                         contents._DEFAULTS[key])
        for kind in ENTITY_KINDS:
            template = contents_facts.entity_empty(kind, contents_facts.NEWEST)
            for key, default in contents._ENTITY_DEFAULTS.items():
                if key not in template:
                    continue
                with self.subTest(kind=kind, key=key):
                    held = template[key]
                    self.assertIsInstance(held, contents._ENTITY_INTENT[key])
                    self.assertEqual(list(held) if isinstance(held, TagList) else int(held),
                                     default)
            with self.subTest(kind=kind):
                self.assertFalse(set(contents._PLACEMENT[kind]) & set(template))

    def test_the_plain_sweep_held_every_item_each_game_has(self):
        """Every item of each game's item registry but the empty stack's
        (``fixtures/items.json``), at one and at its most, came back as
        given."""
        items = {game.data_version: game for game in item_fixture().games}
        for version in contents_facts.PROBED_VERSIONS:
            plain, game = self.fixture.plain_stacks[version], items[version]
            with self.subTest(version=version):
                self.assertEqual(plain.asked, len(set(game.items) - {game.item_default}))
                self.assertEqual(plain.held, plain.asked)
        self.assertEqual(self.fixture.plain_stacks[contents_facts.NEWEST].asked,
                         len(item_registry.ITEM_IDS))

    def test_the_entities_were_read_through_the_driver_the_machine_verdicts_name(self):
        """Wherever an entity was read, the table names the driver the
        shipped machine verdicts name (``proven.BENCH``, which
        ``tests/test_probe_machines.py`` holds to ``tools/gametest/Bench.java``
        as it stands), so every answer the game's test server gave came
        through one driver. After a change to the driver the probe is rerun
        for the games it read, before every machine family is
        (``CLAUDE.md``), and with every answer standing that rerun moves the
        digest alone. Between the two runs it is the verdicts that name the
        old driver, and the probe run again would write nothing, so a
        failure names both runs, in that order: together they bring
        whichever side is behind to the driver as it stands. A table that
        read no entity names no driver."""
        if not contents_facts.ENTITY_VERSIONS:
            self.assertIsNone(contents_facts.BENCH,
                              "a table that read no entity names no driver")
            return
        games = [game for _, game in reversed(contents_facts.GAMES)]
        rerun = ("python tools/probe_contents.py "
                 + " ".join(f"--version {game}" for game in games)
                 + f", then python tools/probe_machines.py --version {games[0]} --all")
        self.assertEqual(contents_facts.BENCH, proven.BENCH, f"rerun {rerun}")


class EntityCorpusTests(unittest.TestCase):
    """Every item frame, minecart, painting and villager case as the newest
    game's test server saved it: the oracle is the game's own text in
    ``fixtures/contents.json``, and each occupant's composition -- the
    game's own empty entity of its kind, with its placement and its intent
    laid over it -- is held to it as ``to_snbt`` text."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = vendored()
        cls.entities = cls.fixture.entities

    def cases(self):
        """Every entity case, with the game's answer and its occupant."""
        for case in contents_cases.ENTITY_CASES:
            yield case, self.entities.cases[case.name], case.make()

    def test_the_game_answered_every_case(self):
        self.assertEqual(sorted(self.entities.cases),
                         sorted(case.name for case in contents_cases.ENTITY_CASES))

    def test_each_case_was_given_as_the_code_writes_it(self):
        for case, answer, occupant in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(answer.given, to_snbt(contents_cases.entity_given(case)))
                self.assertEqual((answer.kind, answer.cell, answer.on, answer.uuid),
                                 (occupant.kind, case.cell, occupant.on, case.uuid))

    def test_nbt_is_the_games_own_save(self):
        """Each occupant written at its case's cell -- a cart on a rail
        where its case stands it on one -- is the game's own save, with
        what the case laid over it."""
        version = self.entities.data_version
        for case, answer, occupant in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(to_snbt(laid_over(occupant.nbt(
                    version, cell=case.cell, uuid=case.uuid, on_rail=case.on_rail),
                    case)), answer.game)

    def test_the_games_save_is_its_empty_entity_laid_with_what_it_was_given(self):
        for case, answer, _ in self.cases():
            with self.subTest(case=case.name):
                given, saved = parse_snbt(answer.given), parse_snbt(answer.game)
                self.assertEqual(uncontained(given, saved), [])
                laid = parse_snbt(self.entities.kinds[answer.kind].empty)
                laid.update(given)
                self.assertEqual(to_snbt(laid), answer.game)

    def test_a_frame_is_placed_as_the_game_places_one_on_every_side(self):
        sides = set()
        for case, answer, occupant in self.cases():
            if not occupant.hangs:
                continue
            sides.add(occupant.on)
            saved = parse_snbt(answer.game)
            for key, value in occupant.placement(case.cell, uuid=case.uuid).items():
                with self.subTest(case=case.name, key=key):
                    self.assertEqual(to_snbt(value), to_snbt(saved[key]))
        self.assertEqual(sides, set(FACINGS))

    def test_each_cart_was_saved_at_rest_where_it_was_placed(self):
        """On the ground, still, at the middle of its cell's floor, as the
        game saved it: this library's own placement of a cart off rails
        (``Occupant.placement``), which the entity sweep, loading and
        saving each case without a tick (``tools/gametest/Bench.java``),
        gives back unchanged. So this holds that the game keeps the
        placement it is given, and the placement is this library's text.
        That it is where a cart off rails comes to rest is read off the jar
        (``MinecartItem.useOn``, ``AbstractMinecart.comeOffTrack``, javap,
        26.3), and the game's own bytes for a cart it has ticked to rest
        are the seeded run's (``tools/bench_machine.py --seeded``,
        ``tools/README.md``). A cart on a rail is saved where the game
        leaves one, a sixteenth up and off the ground, and kept so. A frame
        is otherwise: the game sets its
        ``Pos`` and ``Rotation`` from its ``block_pos`` and ``Facing`` as
        it loads one (``ItemFrame.readAdditionalSaveData``, through
        ``setDirection`` and ``HangingEntity.recalculateBoundingBox``,
        javap, 26.3), so the frame half of the sweep is the game's own
        answer."""
        carts = rails = 0
        for case, answer, occupant in self.cases():
            if occupant.kind not in CARTS:
                continue
            carts += 1
            rails += case.on_rail
            x, y, z = case.cell
            saved = parse_snbt(answer.game)
            with self.subTest(case=case.name):
                self.assertEqual(to_snbt(saved["OnGround"]), "0b" if case.on_rail else "1b")
                self.assertEqual([float(axis) for axis in saved["Pos"]],
                                 [x + 0.5, y + (0.0625 if case.on_rail else 0.0), z + 0.5])
                self.assertEqual([float(axis) for axis in saved["Motion"]], [0.0, 0.0, 0.0])
                for key, value in occupant.placement(case.cell, uuid=case.uuid,
                                                     on_rail=case.on_rail).items():
                    self.assertEqual(to_snbt(value), to_snbt(saved[key]))
        self.assertGreater(carts, rails)
        self.assertEqual(rails, 2)

    def test_each_villager_was_saved_where_it_was_placed_as_it_was_written(self):
        """A villager of each type the game gives one, at the middle of its
        cell's floor, looking south, unemployed at level 1, able to pick up
        what lies round it; and the profession and the turn
        ``villager.kept`` laid over one, which the game moves in play, kept
        as given."""
        types = set()
        for case, answer, occupant in self.cases():
            if occupant.kind != "minecraft:villager":
                continue
            saved = parse_snbt(answer.game)
            types.add(occupant.villager_type)
            with self.subTest(case=case.name):
                x, y, z = case.cell
                self.assertEqual([float(axis) for axis in saved["Pos"]],
                                 [x + 0.5, float(y), z + 0.5])
                self.assertEqual(to_snbt(saved["CanPickUpLoot"]), "1b")
                data = saved["VillagerData"]
                self.assertEqual(str(data["type"]), occupant.villager_type)
                if case.laid is None:
                    self.assertEqual(to_snbt(data), to_snbt(
                        occupant.intent()["VillagerData"]))
                    self.assertEqual(to_snbt(saved["Rotation"]), "[0.0f,0.0f]")
                else:
                    laid = parse_snbt(case.laid)
                    for key in laid:
                        self.assertEqual(to_snbt(saved[key]), to_snbt(laid[key]))
                    self.assertNotEqual(to_snbt(laid["VillagerData"]),
                                        to_snbt(occupant.intent()["VillagerData"]))
        self.assertEqual(types, set(VILLAGER_KINDS))

    def test_what_a_comparator_reads_is_what_the_game_read(self):
        for case, answer, occupant in self.cases():
            with self.subTest(case=case.name):
                self.assertEqual(occupant.signal(), answer.signal)

    def test_every_entity_kind_has_its_empty_case(self):
        """An occupant with no intent but what every one of its kind holds
        (``contents._ALWAYS_INTENT``: a painting's ``variant``, a
        villager's ``CanPickUpLoot`` and ``VillagerData``), saved as
        the kind's empty entity with its placement and that intent laid
        over it."""
        for kind in ENTITY_KINDS:
            always = contents._ALWAYS_INTENT[kind]
            empties = [(case, answer, occupant) for case, answer, occupant in self.cases()
                       if occupant.kind == kind and list(occupant.intent()) == list(always)]
            with self.subTest(kind=kind):
                self.assertTrue(empties)
                for case, answer, occupant in empties:
                    saved = parse_snbt(answer.game)
                    for key in (*occupant.placement(case.cell, uuid=case.uuid), *always):
                        del saved[key]
                    self.assertEqual(to_snbt(saved), self.entities.kinds[kind].empty)


class WitnessTests(unittest.TestCase):
    """What the game does with what no value here builds: each witness of
    ``fixtures/contents.json`` -- hand-written SNBT the code would refuse --
    as the game saved it, and the refusal it backs. Each effect is read off
    the game's save against what it was given, by this test's own reading of
    the path, and the rest of what was given came back. Each refusal is
    raised by building what the witness gives through the constructors, and
    its words, this library's own, hold the words the witness names. A key
    the game does not read, which no constructor spells, backs the probe's
    own gate instead: ``tools/probe_contents.py`` writes nothing unless
    every key given comes back. Which keys the constructors spell is read
    off the library, never listed here: built the same way, every case of
    the corpus comes back as its value, and the key the game does not read
    is in no table of the keys a value writes and in nothing a value of the
    corpus writes."""

    #: The witness whose given no constructor spells: it backs the probe's
    #: gate rather than a value's refusal.
    GATED = ("w.unknown_key",)

    #: The witnesses that give the game less than every value writes: what
    #: they leave out the game loads as its own default, which no value
    #: lets be, so each backs what its constructor says it writes, by the
    #: constructor -- never a refusal, since there is nothing to refuse.
    UNGIVEN = {"w.villager_loot": Occupant.villager}
    #: The witnesses of what a value leaves out that the game fills in, as
    #: it loads one, with what the value writes by default: a chicken stored
    #: with no ``variant``, loaded as the temperate, which ``Occupant.chicken``
    #: and ``Occupant.cow`` write unless told another, and write always, so
    #: that no chicken or cow of this library is left to the game's default
    #: (``contents._ALWAYS_INTENT``).
    DEFAULTED = {"w.chicken_variant": (Occupant.chicken, Occupant.cow)}

    @classmethod
    def setUpClass(cls):
        cls.fixture = vendored()

    def test_the_fixture_holds_every_witness_as_the_corpus_gives_it(self):
        self.assertEqual(sorted(self.fixture.witnesses),
                         sorted(witness.name for witness in contents_cases.WITNESSES))
        for witness in contents_cases.WITNESSES:
            answer = self.fixture.witnesses[witness.name]
            read_at = (contents_facts.PROBED_VERSIONS if witness.section == "block_entity"
                       else contents_facts.ENTITY_VERSIONS)
            with self.subTest(witness=witness.name):
                self.assertEqual((answer.section, answer.block, answer.given, answer.effect),
                                 (witness.section, witness.block, witness.given,
                                  witness.effect))
                self.assertEqual(tuple(answer.game), read_at)

    def test_each_witness_shows_its_effect_and_the_rest_came_back(self):
        for witness in contents_cases.WITNESSES:
            verb, path, value = witness.effect
            given = parse_snbt(witness.given)
            before = at(given, path)
            for version, text in self.fixture.witnesses[witness.name].game.items():
                with self.subTest(witness=witness.name, version=version):
                    saved = parse_snbt(text)
                    after = at(saved, path)
                    if witness.name in self.UNGIVEN or witness.name in self.DEFAULTED:
                        self.assertIs(before, ABSENT, "the witness leaves out what it names")
                        self.assertEqual((verb, to_snbt(after)), ("set", value))
                        self.assertEqual(uncontained(given, saved), [])
                        continue
                    self.assertIsNot(before, ABSENT, "the witness gives what it names")
                    if verb == "dropped":
                        self.assertIs(after, ABSENT)
                    else:
                        self.assertIsNot(after, ABSENT)
                        self.assertEqual(to_snbt(after), value)
                        if verb == "kept":
                            self.assertEqual(to_snbt(before), value)
                        else:
                            self.assertNotEqual(to_snbt(before), value)
                    rest = given if verb == "kept" else without(given, path)
                    self.assertEqual(uncontained(rest, saved), [])

    def test_each_witness_backs_a_refusal_of_what_it_gives(self):
        """Built through the constructors, what each witness gives is
        refused, in words that hold the witness's."""
        backed = 0
        for witness in contents_cases.WITNESSES:
            if (witness.name in self.GATED or witness.name in self.UNGIVEN
                    or witness.name in self.DEFAULTED):
                continue
            backed += 1
            with self.subTest(witness=witness.name):
                error = raised(lambda: spelled(witness.given))
                self.assertIsInstance(error, NBTError, str(error))
                self.assertIn(witness.backs, str(error))
        self.assertEqual(backed, len(contents_cases.WITNESSES) - len(self.GATED)
                         - len(self.UNGIVEN) - len(self.DEFAULTED))

    def test_a_witness_of_what_the_game_defaults_backs_what_every_value_writes(self):
        """What such a witness leaves out, the game set as it loaded it to
        the very value the constructors write by default -- the temperate
        -- and the value built from it writes it, as does every value of
        each constructor it backs, whatever it is given, the path among the
        keys its kind always writes: so no value of this library is ever
        left to the default the game would give it."""
        for name, constructors in self.DEFAULTED.items():
            witness = next(w for w in contents_cases.WITNESSES if w.name == name)
            verb, path, value = witness.effect
            with self.subTest(witness=name):
                self.assertEqual(verb, "set")
                made = spelled(witness.given)
                self.assertEqual(to_snbt(at(made.intent(), path)), value)
                for constructor in constructors:
                    kind = constructor().kind
                    self.assertIn(path, contents._ALWAYS_INTENT[kind])
                    self.assertEqual(to_snbt(at(constructor().intent(), path)), value)
                    for variant in ANIMAL_VARIANTS:
                        self.assertEqual(
                            to_snbt(at(constructor(variant=variant).intent(), path)),
                            '"' + variant + '"', (kind, variant))

    def test_a_witness_of_what_is_left_out_backs_what_its_constructor_writes(self):
        """What such a witness leaves out, the value built from it writes,
        and not as the game loads it left out; its constructor says so in
        the witness's words."""
        for name, constructor in self.UNGIVEN.items():
            witness = next(w for w in contents_cases.WITNESSES if w.name == name)
            verb, path, value = witness.effect
            with self.subTest(witness=name):
                self.assertEqual(verb, "set")
                self.assertIn(witness.backs, " ".join(constructor.__doc__.split()))
                made = spelled(witness.given)
                written = at(made.intent(), path)
                self.assertIsNot(written, ABSENT)
                self.assertNotEqual(to_snbt(written), value)

    def test_every_case_the_game_was_given_is_spelled_back_as_its_value(self):
        """Built through the constructors as a witness is, what the game was
        given for each case of the corpus is the case's value again, and
        those givens together hold every key the library's tables say a
        value writes (``TableTests`` hold the tables to what the values
        write): so a key the building says no constructor spells is never
        one it failed to read. The givens are this library's own texts,
        which ``CorpusTests`` and ``EntityCorpusTests`` hold to the
        corpus."""
        answers = [(case, self.fixture.block_entities[case.name].given)
                   for case in contents_cases.BLOCK_ENTITY_CASES]
        answers += [(case, self.fixture.entities.cases[case.name].given)
                    for case in contents_cases.ENTITY_CASES]
        given = set()
        for case, text in answers:
            given.update(parse_snbt(text))
            if getattr(case, "laid", None) is not None:
                # What the case laid over its value is play no constructor
                # spells: the value is what it gave the game beneath it.
                self.assertEqual(uncontained(parse_snbt(case.laid), parse_snbt(text)), [])
                text = to_snbt(contents_cases.entity_given(case._replace(laid=None)))
            with self.subTest(case=case.name):
                self.assertEqual(spelled(text), case.make())
        tables = {*contents._INTENT, *contents._ENTITY_INTENT,
                  *(key for keys in contents._INTENT_KEYS.values() for key in keys),
                  *(key for keys in contents._PLACEMENT.values() for key in keys)}
        self.assertEqual(sorted(tables - given), [])

    def test_a_key_the_game_does_not_read_is_spelled_by_no_constructor(self):
        """The key the game dropped stands at the top of what it was given,
        and the library writes it nowhere: no table of the keys a value
        writes names it, no value of the corpus writes it -- as the game is
        given one, or as a chunk stores one at any DataVersion read -- and
        what the witness gives, built through the constructors, is refused
        naming it. The refusal's words are this test's own."""
        for name in self.GATED:
            witness = next(each for each in contents_cases.WITNESSES if each.name == name)
            verb, key, _ = witness.effect
            kind = str(parse_snbt(witness.given)["id"])
            with self.subTest(witness=name):
                self.assertEqual(verb, "dropped")
                self.assertNotIn("/", key)
                tables = [("_INTENT", tuple(contents._INTENT)),
                          ("_ENTITY_INTENT", tuple(contents._ENTITY_INTENT)),
                          *((f"_INTENT_KEYS[{each!r}]", keys)
                            for each, keys in contents._INTENT_KEYS.items()),
                          *((f"_PLACEMENT[{each!r}]", keys)
                            for each, keys in contents._PLACEMENT.items())]
                self.assertEqual([table for table, keys in tables if key in keys], [])
                writes = []
                for case in contents_cases.BLOCK_ENTITY_CASES:
                    value = case.make()
                    written = [("tag()", value.tag())] + [
                        (f"nbt({version})", value.nbt(version))
                        for version in contents_facts.PROBED_VERSIONS]
                    writes += [f"{case.name} {where}" for where, tag in written if key in tag]
                for case in contents_cases.ENTITY_CASES:
                    occupant = case.make()
                    written = [("as given", contents_cases.entity_given(case))] + [
                        (f"nbt({version})",
                         occupant.nbt(version, cell=case.cell, uuid=case.uuid))
                        for version in contents_facts.ENTITY_VERSIONS]
                    writes += [f"{case.name} {where}" for where, tag in written if key in tag]
                self.assertEqual(writes, [])
                error = raised(lambda: spelled(witness.given))
                self.assertIs(type(error), AssertionError)
                self.assertEqual(str(error), f"no constructor spells {key} of {kind}")

    def test_a_key_the_game_does_not_read_is_refused_by_the_probes_gate(self):
        """The probe's check of one block entity's answer (its gate C5)
        names the key the game dropped, so nothing is written; given without
        the key, the same answer passes. The gate's words are this library's
        own."""
        gate = probe()
        adds = TagCompound((key, TagInt(0)) for key in gate.SAVE_ADDS)
        for name in self.GATED:
            witness = next(each for each in contents_cases.WITNESSES if each.name == name)
            given = parse_snbt(witness.given)
            kind, path = str(given["id"]), witness.effect[1]
            for version, text in self.fixture.witnesses[name].game.items():
                with self.subTest(witness=name, version=version):
                    once = parse_snbt(text)
                    once.update(adds)
                    said = {"error": None, "type": kind, "once": to_snbt(once),
                            "twice": to_snbt(once), "problems": [], "problems_twice": [],
                            "signal": None}
                    template = parse_snbt(self.fixture.kinds[kind].empty[version])
                    where = f"C5: {name} at DataVersion {version}"
                    faults = []
                    gate._round_trip_faults(where, said, given, template, adds, kind, None,
                                            faults)
                    self.assertIn(f"{where}: {path} was dropped", faults)
                    twin = []
                    gate._round_trip_faults(where, said, without(given, path), template,
                                            adds, kind, None, twin)
                    self.assertEqual(twin, [])


class CoverageTests(unittest.TestCase):
    """Every block entity type a value writes was read empty from every
    game, on every block that holds it; every other type the game has is
    refused by name, pointing at the probe to rerun."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = vendored()
        held = {}
        for block in sorted(block_registry.BLOCK_IDS):
            found = block_entity_of(block)
            if found is not None:
                held.setdefault(found[0], []).append(block)
        cls.held = held

    def test_every_kind_was_read_from_every_game(self):
        self.assertEqual(tuple(self.fixture.kinds), KINDS)
        names = {answer.kind: name for name, answer in self.fixture.block_entities.items()
                 if name.startswith("empty.")}
        self.assertEqual(sorted(names), sorted(KINDS))
        for kind in KINDS:
            answer = self.fixture.kinds[kind]
            with self.subTest(kind=kind):
                self.assertEqual(tuple(answer.empty), contents_facts.PROBED_VERSIONS)
                self.assertEqual(tuple(answer.blocks), contents_facts.PROBED_VERSIONS)
                self.assertEqual(tuple(self.fixture.block_entities[names[kind]].game),
                                 contents_facts.PROBED_VERSIONS)

    def test_every_block_holding_a_kind_was_asked_and_reads_as_its_kind(self):
        """The game was asked of every block the generated facts give each
        kind, and each such block's empty value is its kind's."""
        newest = contents_facts.NEWEST
        for kind in KINDS:
            blocks = self.fixture.kinds[kind].blocks[newest]
            with self.subTest(kind=kind):
                self.assertEqual(sorted(blocks), self.held[kind])
                self.assertIn(contents._KIND_BLOCK[kind], blocks)
                for block in blocks:
                    self.assertEqual(kind_of(block), kind)
                    self.assertEqual(Contents.empty(block), Contents.empty(kind))

    def test_a_block_entity_type_no_case_reads_is_refused_naming_the_probe(self):
        """Every type the game has outside the kinds, on a block that holds
        it, by ``empty`` and by ``container`` alike. The words are this
        library's own."""
        self.assertEqual(sorted(self.held), sorted(item_registry.BLOCK_ENTITY_IDS))
        others = sorted(set(self.held) - set(KINDS))
        self.assertTrue(others)
        self.assertFalse(set(others) & set(self.fixture.kinds))
        for kind in others:
            block = self.held[kind][0]
            expected = (f"{block} holds a {kind} block entity, which no contents case "
                        f"reads from the game, so nothing here writes it: add it to "
                        f"contents.KINDS and rerun tools/probe_contents.py")
            for made, call in (("empty", lambda: Contents.empty(block)),
                               ("container", lambda: Contents.container(block))):
                with self.subTest(kind=kind, block=block, made=made):
                    error = raised(call)
                    self.assertIs(type(error), NBTError)
                    self.assertEqual(str(error), expected)
        self.assertEqual(str(raised(lambda: Contents.empty("minecraft:jukebox"))),
                         "minecraft:jukebox holds a minecraft:jukebox block entity, which "
                         "no contents case reads from the game, so nothing here writes "
                         "it: add it to contents.KINDS and rerun tools/probe_contents.py")


if __name__ == "__main__":
    unittest.main()
