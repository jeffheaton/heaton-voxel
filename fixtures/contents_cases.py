"""The contents corpus the probe asks the game, and the fixture read back.

``fixtures/contents.json`` is what ``tools/probe_contents.py`` vendors: the
game's own answer for every case below, at every DataVersion it reads
block entities at (26.2 and 26.3), and for the entities at the newest one,
inside its test server. :mod:`heaton_voxel.craft.contents` writes what a
block entity or an entity holds as the game's own empty one of its kind
with the value's intent laid over it, and the tests hold that composition
to these answers case by case.

**The corpus** is Python builders, so a case is the code's own value and
the text the game is given is what the code writes:

* :data:`BLOCK_ENTITY_CASES` -- the empty value of every kind of
  ``contents.KINDS`` (``empty.<kind>``), and the filled ones a machine
  writes: hoppers (``hopper.rest`` is the value every machine hopper is
  written at, ``TransferCooldown`` 0), chests, a barrel, a dropper, a
  dispenser, the three furnaces, a brewing stand, two comparators,
  lecterns holding a written book of each of :data:`LECTERN_BOOKS` pages
  at its first, a middle and its last page, and a writable book, and
  dispensers holding firework rockets (:data:`ROCKET_CASES`): no star at
  each flight, one star of each shape, two colors and a fade, a trail and a
  twinkle, three stars, a stack of 64, and a star of each dye's color. The
  game is given :func:`given`, ``{id: kind}`` laid with the value's intent,
  on the block ``contents`` writes the kind on;
* :data:`STACK_CASES` -- stacks, given as their canonical text;
* :data:`ENTITY_CASES` -- item frames at all six sides, minecarts on their
  floor and two on a rail, a painting of each variant one block square hung
  on each of the four sides of its cell, and a villager of each type the
  game gives one, each at its cell with a placeholder ``UUID``; the game is
  given :func:`entity_given`, ``{id}`` with the placement and the intent,
  and for ``villager.kept`` a profession and a turn the game moves in play
  laid over them; and the animals of ``contents.LIVESTOCK``
  (:data:`LIVESTOCK_CASES`): a chicken of each variant, a chick and one
  laying at the most wait the game draws, a cow of each variant and a
  calf, a sheep of each of the sixteen colors, a shorn one and a lamb.
  Every entity kind has an empty case, from which its template is read --
  a painting's the case of any variant, since it never holds none, its
  template read less the variant it was given, a villager's the plains
  villager's, read less the ``CanPickUpLoot`` every one is written with,
  and an animal's its first case, each of which is empty, read less all
  its kind always writes (``contents._ALWAYS_INTENT``);
* :data:`WITNESSES` -- hand-written SNBT the code would refuse to build,
  each showing the game doing what a refusal guards against: dropping a
  key it does not read, an item it lacks and a slot past the container (a
  hopper's, and each container cart's, which shows the cart's size beside
  the case that lays its last slot), keeping a stack past its size, keeping
  one of five items in a frame, and turning a frame's item nine eighths as
  one, a villager of a type it lacks read as plains without a word, and one
  given no ``CanPickUpLoot`` holding ``0b``, so that it picks nothing up,
  a chicken stored with no ``variant`` loaded as the temperate, so that
  every chicken and cow is written with its own -- and none of a
  chicken's ``EggLayTime``, which the game draws at random where none is
  stored, so that its save is no exact value -- and a lectern moving a
  page past its book to its last, and keeping
  a written book not resolved as it was given, since the probe loads a
  block entity with no ``ServerLevel``, where ``resolveBook`` does nothing
  (``LecternBlockEntity``, javap, 26.3), and a dispenser's rocket losing a
  flight past a byte, which the codec loads wrapped to a byte, and its
  257th star, past the codec's cap, which it drops and keeps the rest. An effect is ``(verb, path,
  value)``: the key path's steps joined by
  ``/``, a list index a number; ``dropped`` the path gone, ``kept`` the
  given value kept, ``set`` the value the game set, values as SNBT;
* :func:`signal_rows` -- what a comparator reads of each of
  :data:`SIGNAL_KINDS` holding each of :data:`SIGNAL_ITEMS`: every total
  where each level is first read and the total just below it, and every
  total for a pair whose single items jump levels.

**The fixture** (format 1), as :func:`read_contents` reads it, every
DataVersion a key as a string in the file and an int once read:

* ``games``: ``[[DataVersion, game], ...]``, oldest first;
* ``bootstrap``: per DataVersion, how the game was made ready -- the data
  pack and lookup call that answered, how many registries' tags, tags and
  component sets were bound;
* ``kinds``: per kind, the blocks each game has of it, its slots, its
  template per DataVersion (the game's save of ``{id: kind}``, less ``x``,
  ``y``, ``z``), the block entity it makes fresh where that saves
  otherwise, and for a container, per DataVersion, ``routed``: whether its
  block entity is a ``WorldlyContainer``, and whether every slot takes
  (``canPlaceItem``) and gives (``canTakeItem``, to a hopper) one of each
  of :data:`ROUTED_ITEMS` -- null where no slot refused and some call
  needed a level, which the probe's bare game has none of;
* ``block_entities``: per case, its kind, block and given text, the game's
  save per DataVersion (less ``x``, ``y``, ``z``), what a comparator read,
  and per older DataVersion whether the newest game's own chunk fixer
  turned that game's save into the newest game's (``carried``);
* ``stacks``: per case, the given text, the game's save and the stack's
  most per DataVersion; ``plain_stacks``: per DataVersion, how many items
  the plain sweep asked and how many came back as given;
* ``signals``: one line a row, ``"<kind> <item> <total> <reading>..."``,
  a reading per game, oldest first;
* ``witnesses``: per witness, its section, block, given text, the game's
  save per DataVersion and the effect it shows;
* ``entities``: null until the entities are read; then the game, its
  DataVersion, the sha256 of ``tools/gametest/Bench.java`` the answers came
  through (``bench``), the driver's protocol, each kind's slots and
  template (less its placement keys), and per case its kind, cell, side,
  ``UUID``, given text, the game's save and what a comparator read.

Every SNBT text is the game's ``Tag.toString()``, which
:func:`heaton_voxel.snbt.to_snbt` writes back as the game does
(``fixtures/snbt.json``). Kept apart from ``fixtures/__init__.py``, which
reads the other vendored files and imports nothing of the library: this
one builds its cases with it, as ``fixtures/redstone_cases.py`` does.
"""

from __future__ import annotations

import functools
import json
import os
from types import MappingProxyType
from typing import Callable, NamedTuple

from heaton_voxel.craft.contents import (
    ANIMAL_VARIANTS,
    ENTITY_KINDS,
    FIREWORK_COLORS,
    FIREWORK_FLIGHTS,
    FIREWORK_SHAPES,
    KINDS,
    LIVESTOCK,
    SHEEP_COLORS,
    Book,
    Contents,
    Fireworks,
    PAINTING_VARIANTS,
    Occupant,
    Stack,
    Star,
    profession_id,
)
from heaton_voxel.craft.redstone import least_count
from heaton_voxel.nbt import NBTError, TagCompound, TagString
from heaton_voxel.snbt import parse_snbt, to_snbt

_HERE = os.path.dirname(os.path.abspath(__file__))

#: Where the probe writes the game's answers.
FIXTURE_CONTENTS = os.path.join(_HERE, "contents.json")

#: The one format :func:`read_contents` reads.
FORMAT = 1


class BlockEntityCase(NamedTuple):
    """A block entity the game is given: :func:`given` of what ``make``
    builds, on the block ``contents`` writes its kind on."""

    name: str
    make: Callable[[], Contents]


class StackCase(NamedTuple):
    """A stack the game is given, as its canonical text."""

    name: str
    make: Callable[[], Stack]


class EntityCase(NamedTuple):
    """An entity the game is given: what ``make`` builds, placed at
    ``cell`` (a frame's side is the occupant's own ``on``) with the
    placeholder ``uuid`` -- a minecart on a rail there where ``on_rail``
    -- as :func:`entity_given` writes it, with ``laid``, SNBT of a compound
    or None, laid over it: what the game moves in play, given to show it
    comes back, which no value writes."""

    name: str
    make: Callable[[], Occupant]
    cell: tuple
    uuid: tuple
    on_rail: bool = False
    laid: str | None = None


class Witness(NamedTuple):
    """Hand-written SNBT the code would refuse to build, and what the game
    does with it: ``section`` ``"block_entity"`` (asked of every game, on
    ``block``) or ``"entity"`` (asked in the newest game's test server,
    ``block`` None); ``effect`` ``(verb, path, value)``; ``backs`` the
    refusal it backs, as the words that refusal says."""

    name: str
    section: str
    block: str | None
    given: str
    effect: tuple
    backs: str


def _ingots(count: int = 64) -> Stack:
    return Stack("minecraft:iron_ingot", count)


_FILTER = Stack("minecraft:stick").named("Filter")

#: The page counts of the written books the lectern cases hold: one page,
#: which reads 15 at its one page; two; eight, every other level; fifteen,
#: a level a page; sixteen, where two pages first share a level; and a
#: hundred, the most a book holds.
LECTERN_BOOKS = (1, 2, 8, 15, 16, 100)


def _lectern_pages(pages: int) -> tuple:
    """The pages a lectern case opens a book of ``pages`` at: its first, a
    middle and its last, each once."""
    return tuple(sorted({0, pages // 2, pages - 1}))


def _lectern_cases() -> tuple:
    return tuple(
        BlockEntityCase(f"lectern.book_{pages}_page_{page}",
                        lambda pages=pages, page=page: Contents.lectern(
                            Book(pages, title=f"Book of {pages}"), page))
        for pages in LECTERN_BOOKS for page in _lectern_pages(pages))

def _rocket(fireworks: Fireworks, count: int = 1) -> Contents:
    """A dispenser holding ``count`` rockets carrying ``fireworks`` in its
    first slot, as a show's station holds them."""
    return Contents.dispenser([Stack("minecraft:firework_rocket", count,
                                     fireworks=fireworks)])


def _one_star(shape: str, *colors, flight: int = 1, **flags) -> Fireworks:
    return Fireworks(flight, (Star(shape, colors, **flags),))


#: The rocket cases, each a dispenser holding rockets: no star at each of
#: ``FIREWORK_FLIGHTS`` (flight 1 the rocket item's own default, which the
#: stack leaves out); one red star of each of ``FIREWORK_SHAPES``; two
#: colors and a fade; a trail and a twinkle; three stars, the trail and
#: the twinkle each alone among them; a stack of 64; and one star of each
#: dye's color, ``FIREWORK_COLORS``.
ROCKET_CASES = (
    *(BlockEntityCase(f"dispenser.rocket_flight_{flight}",
                      lambda flight=flight: _rocket(Fireworks(flight)))
      for flight in FIREWORK_FLIGHTS),
    *(BlockEntityCase(f"dispenser.rocket_{shape}",
                      lambda shape=shape: _rocket(_one_star(shape, "red")))
      for shape in FIREWORK_SHAPES),
    BlockEntityCase("dispenser.rocket_fade", lambda: _rocket(_one_star(
        "large_ball", "blue", "yellow", flight=2, fade=("white",)))),
    BlockEntityCase("dispenser.rocket_trail_twinkle", lambda: _rocket(_one_star(
        "burst", "orange", trail=True, twinkle=True))),
    BlockEntityCase("dispenser.rocket_three_stars", lambda: _rocket(Fireworks(3, (
        Star("small_ball", ("white",)),
        Star("star", ("yellow", "lime"), fade=("cyan",), trail=True),
        Star("creeper", ("green",), twinkle=True))))),
    BlockEntityCase("dispenser.rocket_64", lambda: _rocket(_one_star(
        "large_ball", "purple", flight=2), 64)),
    *(BlockEntityCase(f"dispenser.rocket_color_{dye}",
                      lambda dye=dye: _rocket(_one_star("small_ball", dye)))
      for dye in FIREWORK_COLORS),
)

#: Every block entity case: the empty value of each kind, then the filled
#: ones.
BLOCK_ENTITY_CASES = (
    *(BlockEntityCase(f"empty.{kind.partition(':')[2]}",
                      lambda kind=kind: Contents.empty(kind)) for kind in KINDS),
    BlockEntityCase("hopper.one_stack", lambda: Contents.hopper([_ingots()])),
    BlockEntityCase("hopper.full", lambda: Contents.hopper([_ingots()] * 5)),
    BlockEntityCase("hopper.sorter_2",
                    lambda: Contents.hopper([_ingots(41)] + [_FILTER] * 4)),
    BlockEntityCase("hopper.sorter_3",
                    lambda: Contents.hopper([_ingots(42)] + [_FILTER] * 4)),
    BlockEntityCase("hopper.cooldown", lambda: Contents.hopper([_ingots(1)], cooldown=8)),
    BlockEntityCase("hopper.rest", lambda: Contents.hopper(cooldown=0)),
    BlockEntityCase("hopper.named_unicode", lambda: Contents.hopper(
        {2: Stack("minecraft:paper", 3).named("Filtre é ☃")})),
    BlockEntityCase("hopper.named_quote", lambda: Contents.hopper(
        {2: Stack("minecraft:paper", 3).named('say "hi" \\ there')})),
    BlockEntityCase("chest.one_stack", lambda: Contents.chest([_ingots()])),
    BlockEntityCase("trapped_chest.one_stack", lambda: Contents.trapped_chest([_ingots()])),
    BlockEntityCase("barrel.one_stack", lambda: Contents.barrel([_ingots()])),
    BlockEntityCase("chest.spread", lambda: Contents.chest({
        0: _ingots(), 13: Stack("minecraft:ender_pearl", 16),
        26: Stack("minecraft:water_bucket")})),
    BlockEntityCase("dropper.one_stack", lambda: Contents.dropper({4: _ingots()})),
    BlockEntityCase("dispenser.one_stack",
                    lambda: Contents.dispenser([Stack("minecraft:bone_meal", 64)])),
    BlockEntityCase("furnace.loaded", lambda: Contents.furnace(
        input=Stack("minecraft:iron_ore", 8), fuel=Stack("minecraft:coal", 2))),
    BlockEntityCase("smoker.loaded", lambda: Contents.furnace(
        input=Stack("minecraft:beef", 4), fuel=Stack("minecraft:charcoal"),
        kind="minecraft:smoker")),
    BlockEntityCase("blast_furnace.output", lambda: Contents.furnace(
        output=_ingots(3), kind="minecraft:blast_furnace")),
    BlockEntityCase("brewing_stand.loaded", lambda: Contents.brewing_stand(
        ingredient=Stack("minecraft:nether_wart"),
        fuel=Stack("minecraft:blaze_powder", 2))),
    BlockEntityCase("comparator.output_5", lambda: Contents.comparator(5)),
    BlockEntityCase("comparator.output_15", lambda: Contents.comparator(15)),
    *_lectern_cases(),
    BlockEntityCase("lectern.writable_15", lambda: Contents.lectern(Book.writable(15), 7)),
    *ROCKET_CASES,
)

#: Every stack case.
STACK_CASES = (
    StackCase("stack.ingot", lambda: _ingots(5)),
    StackCase("stack.ingot_one", lambda: _ingots(1)),
    StackCase("stack.pearl", lambda: Stack("minecraft:ender_pearl", 16)),
    StackCase("stack.bucket", lambda: Stack("minecraft:water_bucket")),
    StackCase("stack.sword", lambda: Stack("minecraft:iron_sword")),
    StackCase("stack.named", lambda: _FILTER),
    StackCase("stack.named_unicode",
              lambda: Stack("minecraft:paper", 3).named("Filtre é ☃")),
    StackCase("stack.named_quote",
              lambda: Stack("minecraft:paper").named('say "hi" \\ there')),
)

#: The cell most entity cases stand at, and the placeholder ``UUID``s:
#: frames ``(1, 2, 3, 4)``, minecarts ``(5, 6, 7, 8)``, paintings ``(9, 10,
#: 11, 12)``.
_CELL = (3, 64, -5)
_FAR = (-17, 70, 9)
_FRAME_UUID = (1, 2, 3, 4)
_CART_UUID = (5, 6, 7, 8)
_PAINTING_UUID = (9, 10, 11, 12)
_VILLAGER_UUID = (13, 14, 15, 16)
_LIVESTOCK_UUID = (17, 18, 19, 20)

#: The types a villager case is written at, each the game gives a villager
#: (``biomes.VILLAGER_KINDS``), by its word.
VILLAGER_CASE_TYPES = ("desert", "jungle", "plains", "savanna", "snow", "swamp",
                       "taiga")

#: What ``villager.kept`` lays over a taiga villager: a profession taken and
#: a turn, which the game moves in play and keeps as given.
_KEPT = ("{Rotation:[180.0f,0.0f],VillagerData:{level:1,profession:\"%s\","
         "type:\"minecraft:taiga\"}}" % profession_id("librarian"))

#: Every entity case: an empty frame hung on each side of its cell, filled
#: and flagged frames, an empty glow frame and a filled one, each minecart
#: empty and filled, and a painting of each variant one block square
#: (``contents.PAINTING_VARIANTS``) hung on each of the four sides of its
#: cell, ``painting.<variant>.<side>``. ``cart.hopper_last_slot`` lays a
#: hopper cart's last slot, which ``cart.chest_items`` does for a chest
#: cart. A plain and a chest minecart stand on a rail in their cell
#: (``cart.on_rail``, ``cart.on_rail_chest``), and a villager of each type
#: in its own (``villager.<type>``), its intent the type alone beside the
#: ``CanPickUpLoot`` every villager is written with; ``villager.kept`` lays
#: a profession and a turn over a taiga villager, which the game keeps.
ENTITY_CASES = (
    *(EntityCase(f"frame.empty.{side}", lambda side=side: Occupant.item_frame(on=side),
                 _CELL, _FRAME_UUID)
      for side in ("down", "up", "north", "south", "west", "east")),
    EntityCase("frame.item", lambda: Occupant.item_frame(
        _ingots(1), on="south", rotation=3), _CELL, _FRAME_UUID),
    EntityCase("frame.named", lambda: Occupant.item_frame(
        Stack("minecraft:stick").named("Key"), on="east", rotation=7), _FAR, _FRAME_UUID),
    EntityCase("frame.fixed_invisible", lambda: Occupant.item_frame(
        on="down", fixed=True, invisible=True), _CELL, _FRAME_UUID),
    EntityCase("glow_frame.empty", lambda: Occupant.item_frame(on="north", glow=True),
               _CELL, _FRAME_UUID),
    EntityCase("glow_frame.item", lambda: Occupant.item_frame(
        _ingots(1), on="north", glow=True), _CELL, _FRAME_UUID),
    EntityCase("cart.plain", lambda: Occupant.minecart(), _FAR, _CART_UUID),
    EntityCase("cart.chest_empty", lambda: Occupant.minecart("chest"), _CELL, _CART_UUID),
    EntityCase("cart.chest_items", lambda: Occupant.minecart(
        "chest", {0: _ingots(), 26: Stack("minecraft:ender_pearl", 16)}),
        _CELL, _CART_UUID),
    EntityCase("cart.hopper_empty", lambda: Occupant.minecart("hopper"), _CELL, _CART_UUID),
    EntityCase("cart.hopper_items", lambda: Occupant.minecart("hopper", [_ingots()]),
               _CELL, _CART_UUID),
    EntityCase("cart.hopper_last_slot", lambda: Occupant.minecart(
        "hopper", {4: _ingots()}), _CELL, _CART_UUID),
    EntityCase("cart.hopper_disabled", lambda: Occupant.minecart("hopper", enabled=False),
               _CELL, _CART_UUID),
    *(EntityCase(f"painting.{variant.partition(':')[2]}.{side}",
                 lambda variant=variant, side=side: Occupant.painting(variant, on=side),
                 _CELL, _PAINTING_UUID)
      for variant in PAINTING_VARIANTS
      for side in ("north", "south", "west", "east")),
    EntityCase("cart.on_rail", lambda: Occupant.minecart(), _CELL, _CART_UUID,
               on_rail=True),
    EntityCase("cart.on_rail_chest", lambda: Occupant.minecart("chest"), _CELL,
               _CART_UUID, on_rail=True),
    *(EntityCase(f"villager.{word}", lambda word=word: Occupant.villager(word),
                 _CELL, _VILLAGER_UUID)
      for word in VILLAGER_CASE_TYPES),
    EntityCase("villager.kept", lambda: Occupant.villager("taiga"), _CELL,
               _VILLAGER_UUID, laid=_KEPT),
)

#: The age an animal case is written a baby at: a chick or a calf as a
#: hatched egg or a breeding makes one, -24000 (``AgeableMob``'s
#: ``BABY_START_AGE``, javap 26.4.1).
BABY_AGE = -24000

#: The most a chicken waits to lay as the game draws it, ``nextInt(6000) +
#: 6000``: what ``chicken.laying`` is written at, beside every other
#: chicken's least, 6000, so that the game is shown keeping the wait given.
MOST_WAIT = 11999

#: Every animal case, at ``(3, 64, -5)`` with the placeholder ``UUID``
#: ``(17, 18, 19, 20)``: a grown chicken of each variant
#: (``chicken.<variant>``, ``contents.ANIMAL_VARIANTS`` by name), a chick
#: (``chicken.baby``) and one laying at :data:`MOST_WAIT`
#: (``chicken.laying``); a grown cow of each variant and a calf; a grown
#: sheep of each of the sixteen colors (``sheep.<color>``), a shorn white
#: one (``sheep.shorn``) and a white lamb (``sheep.lamb``). Each writes all
#: its kind always writes and nothing else, so each is an empty case of its
#: kind, its template read off the first and held to the rest.
LIVESTOCK_CASES = (
    *(EntityCase(f"chicken.{variant.partition(':')[2]}",
                 lambda variant=variant: Occupant.chicken(variant=variant),
                 _CELL, _LIVESTOCK_UUID)
      for variant in ANIMAL_VARIANTS),
    EntityCase("chicken.baby", lambda: Occupant.chicken(age=BABY_AGE), _CELL,
               _LIVESTOCK_UUID),
    EntityCase("chicken.laying", lambda: Occupant.chicken(lays_in=MOST_WAIT), _CELL,
               _LIVESTOCK_UUID),
    *(EntityCase(f"cow.{variant.partition(':')[2]}",
                 lambda variant=variant: Occupant.cow(variant=variant),
                 _CELL, _LIVESTOCK_UUID)
      for variant in ANIMAL_VARIANTS),
    EntityCase("cow.baby", lambda: Occupant.cow(age=BABY_AGE), _CELL, _LIVESTOCK_UUID),
    *(EntityCase(f"sheep.{color}", lambda color=color: Occupant.sheep(color),
                 _CELL, _LIVESTOCK_UUID)
      for color in SHEEP_COLORS),
    EntityCase("sheep.shorn", lambda: Occupant.sheep(sheared=True), _CELL,
               _LIVESTOCK_UUID),
    EntityCase("sheep.lamb", lambda: Occupant.sheep(age=BABY_AGE), _CELL,
               _LIVESTOCK_UUID),
)
ENTITY_CASES += LIVESTOCK_CASES

#: A frame hung on the block north of (3, 64, -5), as a case places one.
_FRAME_PLACED = ('Facing:3b,Pos:[3.5d,64.5d,-4.96875d],Rotation:[0.0f,0.0f],'
                 'UUID:[I;1,2,3,4],block_pos:[I;3,64,-5]')
#: A minecart resting in (3, 64, -5), as a case places one.
_CART_PLACED = 'OnGround:1b,Pos:[3.5d,64.0d,-4.5d],UUID:[I;5,6,7,8]'
#: A villager standing in (3, 64, -5), as a case places one.
_VILLAGER_PLACED = 'Pos:[3.5d,64.0d,-4.5d],Rotation:[0.0f,0.0f],UUID:[I;13,14,15,16]'
#: An animal standing in (3, 64, -5), as a case places one.
_ANIMAL_PLACED = 'Pos:[3.5d,64.0d,-4.5d],Rotation:[0.0f,0.0f],UUID:[I;17,18,19,20]'

#: Every witness.
WITNESSES = (
    Witness("w.unknown_key", "block_entity", "minecraft:hopper",
            '{Bogus:1b,id:"minecraft:hopper"}', ("dropped", "Bogus", None),
            "tools/probe_contents.py writes nothing unless every key given "
            "comes back"),
    Witness("w.slot_past_size", "block_entity", "minecraft:hopper",
            '{Items:[{Slot:7b,count:1,id:"minecraft:iron_ingot"}],'
            'id:"minecraft:hopper"}', ("dropped", "Items/0", None),
            "a hopper has 5 slots, 0..4, not 7"),
    Witness("w.unknown_item", "block_entity", "minecraft:hopper",
            '{Items:[{Slot:0b,count:1,id:"minecraft:iron"}],id:"minecraft:hopper"}',
            ("dropped", "Items/0", None), "minecraft:iron is not an item"),
    Witness("w.overstack", "block_entity", "minecraft:hopper",
            '{Items:[{Slot:0b,count:64,id:"minecraft:ender_pearl"}],'
            'id:"minecraft:hopper"}', ("kept", "Items/0/count", "64"),
            "a stack of minecraft:ender_pearl is at most 16, not 64"),
    Witness("w.frame_count", "entity", None,
            '{' + _FRAME_PLACED + ',Item:{count:5,id:"minecraft:iron_ingot"},'
            'id:"minecraft:item_frame"}', ("set", "Item/count", "1"),
            "an item frame holds one item, not 5"),
    Witness("w.frame_rotation", "entity", None,
            '{' + _FRAME_PLACED + ',ItemRotation:9b,id:"minecraft:item_frame"}',
            ("set", "ItemRotation", "1b"),
            "an item frame turns its item in eighths, 0..7, not 9"),
    Witness("w.chest_cart_slot_past_size", "entity", None,
            '{' + _CART_PLACED + ',Items:[{Slot:27b,count:1,id:"minecraft:iron_ingot"}],'
            'id:"minecraft:chest_minecart"}', ("dropped", "Items/0", None),
            "a chest minecart has 27 slots, 0..26, not 27"),
    Witness("w.hopper_cart_slot_past_size", "entity", None,
            '{' + _CART_PLACED + ',Items:[{Slot:5b,count:1,id:"minecraft:iron_ingot"}],'
            'id:"minecraft:hopper_minecart"}', ("dropped", "Items/0", None),
            "a hopper minecart has 5 slots, 0..4, not 5"),
    Witness("w.villager_type", "entity", None,
            '{CanPickUpLoot:1b,' + _VILLAGER_PLACED + ',VillagerData:{level:1,'
            'profession:"' + profession_id("none") + '",type:"minecraft:nowhere"},'
            'id:"minecraft:villager"}',
            ("set", "VillagerData/type", '"minecraft:plains"'),
            "the game reads a type it lacks as plains, and says nothing"),
    Witness("w.villager_loot", "entity", None,
            '{' + _VILLAGER_PLACED + ',id:"minecraft:villager"}',
            ("set", "CanPickUpLoot", "0b"),
            "a villager is written with CanPickUpLoot:1b, as the game makes one"),
    Witness("w.chicken_variant", "entity", None,
            '{Age:0,CanPickUpLoot:0b,EggLayTime:6000,' + _ANIMAL_PLACED + ',id:"'
            + LIVESTOCK[0] + '"}',
            ("set", "variant", '"' + ANIMAL_VARIANTS[1] + '"'),
            "a chicken and a cow are written with their variant, which the game "
            "sets to the temperate as it loads one stored with none"),
)

#: A written book of 15 pages, its pages its own numbers, as a lectern
#: witness gives it: resolved, and not.
_BOOK_15 = ('{author:"Heaton Voxel",pages:[' + ",".join(
    f'{{raw:"{number}"}}' for number in range(1, 16)) + ']')
_RESOLVED = _BOOK_15 + ',resolved:1b,title:{raw:"Key"}}'
_UNRESOLVED = _BOOK_15 + ',title:{raw:"Key"}}'
WITNESSES += (
    Witness("w.page_past_book", "block_entity", "minecraft:lectern",
            '{Book:{components:{"minecraft:written_book_content":' + _RESOLVED
            + '},count:1,id:"minecraft:written_book"},Page:20,id:"minecraft:lectern"}',
            ("set", "Page", "14"), "a book of 15 pages is open at a page 0..14, not 20"),
    Witness("w.book_no_resolved", "block_entity", "minecraft:lectern",
            '{Book:{components:{"minecraft:written_book_content":' + _UNRESOLVED
            + '},count:1,id:"minecraft:written_book"},Page:3,id:"minecraft:lectern"}',
            ("kept", "Book/components/minecraft:written_book_content", _UNRESOLVED),
            "a written book a lectern holds is resolved, as the game leaves one"),
)

#: A dispenser's first slot holding one rocket carrying ``%s``, as a rocket
#: witness gives it.
_ROCKET_SLOT = ('{Items:[{Slot:0b,components:{"minecraft:fireworks":%s},count:1,'
                'id:"minecraft:firework_rocket"}],id:"minecraft:dispenser"}')
WITNESSES += (
    Witness("w.flight_past_byte", "block_entity", "minecraft:dispenser",
            _ROCKET_SLOT % "{flight_duration:256}",
            ("dropped", "Items/0/components/minecraft:fireworks/flight_duration", None),
            "a rocket's flight is 1 to 3"),
    Witness("w.stars_past_cap", "block_entity", "minecraft:dispenser",
            _ROCKET_SLOT % ("{explosions:[" + ",".join(
                ['{colors:[11743532],shape:"small_ball"}'] * 257)
                + "],flight_duration:1b}"),
            ("dropped", "Items/0/components/minecraft:fireworks/explosions/256", None),
            "a rocket carries at most 256 stars"),
)

#: The verbs an effect takes.
EFFECTS = ("dropped", "kept", "set")

#: The containers the comparator sweep fills, and the items it fills them
#: with: stacks of 64, of 16 and of 1.
SIGNAL_KINDS = ("minecraft:hopper", "minecraft:dropper", "minecraft:chest",
                "minecraft:furnace", "minecraft:brewing_stand")
SIGNAL_ITEMS = ("minecraft:iron_ingot", "minecraft:ender_pearl", "minecraft:water_bucket")

#: What every slot of a container kind is asked to take and give: the
#: sweep's items and a shulker box, which a shulker box refuses.
ROUTED_ITEMS = (*SIGNAL_ITEMS, "minecraft:shulker_box")


@functools.lru_cache(maxsize=None)
def signal_rows() -> tuple:
    """``((kind, item, total), ...)``: for each of :data:`SIGNAL_KINDS` and
    :data:`SIGNAL_ITEMS` in order, every distinct total among 0 and, for
    each level 1 to 15, the least total the static model says reads it
    (``redstone.least_count``) and the one below; where one item moves the
    reading past a level, every total from 0 to full. Totals ascending;
    worked out once a process."""
    rows = []
    for kind in SIGNAL_KINDS:
        slots = Contents.empty(kind).slots
        for item in SIGNAL_ITEMS:
            size = Stack(item).max_size
            totals = {0}
            try:
                for level in range(1, 16):
                    least = least_count(level, slots=slots, stack=size)
                    totals.update((least, least - 1))
            except NBTError:
                totals = set(range(slots * size + 1))
            rows += [(kind, item, total) for total in sorted(totals)]
    return tuple(rows)


def _java_order(key: str) -> bytes:
    return key.encode("utf-16-be", "surrogatepass")


def given(case: BlockEntityCase) -> TagCompound:
    """What the game is given for ``case``: ``{id: kind}`` laid with the
    value's intent (``Contents.tag``)."""
    return case.make().tag()


def entity_given(case: EntityCase) -> TagCompound:
    """What the game is given for ``case``: ``{id: kind}`` with the
    occupant's placement at its cell -- on a rail where the case says --
    with its ``UUID``, and its intent, then what the case lays over them
    (``laid``), keys in the order ``to_snbt`` writes them."""
    occupant = case.make()
    pairs = dict([("id", TagString(occupant.kind)),
                  *occupant.placement(case.cell, uuid=case.uuid,
                                      on_rail=case.on_rail).items(),
                  *occupant.intent().items()])
    if case.laid is not None:
        pairs.update(parse_snbt(case.laid).items())
    return TagCompound(sorted(pairs.items(), key=lambda pair: _java_order(pair[0])))


# --------------------------------------------------------------------------
# The fixture read back
# --------------------------------------------------------------------------


class Routed(NamedTuple):
    """How a container kind's block entity takes part in a route: whether
    it is a ``WorldlyContainer``, and whether every slot takes and gives
    one of each of :data:`ROUTED_ITEMS` -- None where no slot refused and
    the game, with no level, could not answer every call."""

    worldly: bool
    takes: bool | None
    gives: bool | None


class KindAnswer(NamedTuple):
    """One block entity kind as the games answered it."""

    blocks: MappingProxyType      # {data_version: (block, ...)}
    slots: int | None
    empty: MappingProxyType       # {data_version: SNBT}
    fresh: MappingProxyType       # {data_version: SNBT}, where it saves otherwise
    routed: MappingProxyType      # {data_version: Routed}, for a container


class BlockEntityAnswer(NamedTuple):
    """One block entity case as the games answered it."""

    kind: str
    block: str
    given: str
    game: MappingProxyType        # {data_version: SNBT}, less x, y, z
    signal: MappingProxyType      # {data_version: int | None}
    carried: MappingProxyType     # {older data_version: bool}


class StackAnswer(NamedTuple):
    """One stack case as the games answered it."""

    given: str
    game: MappingProxyType        # {data_version: SNBT}
    max: MappingProxyType         # {data_version: int}


class PlainStacks(NamedTuple):
    """The plain sweep of one game: items asked, and held as given."""

    asked: int
    held: int


class SignalRow(NamedTuple):
    """One row of the comparator sweep: a reading a game, oldest first."""

    kind: str
    item: str
    total: int
    readings: tuple


class WitnessAnswer(NamedTuple):
    """One witness as the games answered it."""

    section: str
    block: str | None
    given: str
    game: MappingProxyType        # {data_version: SNBT}
    effect: tuple


class EntityKind(NamedTuple):
    """One entity kind as the newest game answered it."""

    slots: int | None
    empty: str


class EntityAnswer(NamedTuple):
    """One entity case as the newest game answered it."""

    kind: str
    cell: tuple
    on: str | None
    uuid: tuple
    given: str
    game: str
    signal: int | None


class EntityAnswers(NamedTuple):
    """The entities, as the newest game's test server answered them."""

    game: str
    data_version: int
    bench: str
    protocol: int
    kinds: MappingProxyType       # {kind: EntityKind}
    cases: MappingProxyType       # {name: EntityAnswer}


class ContentsFixture(NamedTuple):
    """``fixtures/contents.json`` read back (:func:`read_contents`)."""

    games: tuple                  # ((data_version, game), ...), oldest first
    bootstrap: MappingProxyType   # {data_version: {key: value}}
    kinds: MappingProxyType       # {kind: KindAnswer}
    block_entities: MappingProxyType
    stacks: MappingProxyType
    plain_stacks: MappingProxyType  # {data_version: PlainStacks}
    signals: tuple                # (SignalRow, ...)
    witnesses: MappingProxyType   # {name: WitnessAnswer}
    entities: EntityAnswers | None


#: The keys of the fixture, of each kind, of each case and of the entities.
TOP = ("bootstrap", "block_entities", "entities", "format", "games", "kinds",
       "plain_stacks", "signals", "stacks", "witnesses")
KIND_KEYS = ("blocks", "empty", "fresh", "routed", "slots")
BLOCK_ENTITY_KEYS = ("block", "carried", "game", "given", "kind", "signal")
STACK_KEYS = ("game", "given", "max")
WITNESS_KEYS = ("block", "effect", "game", "given", "section")
ENTITY_KEYS = ("bench", "cases", "data_version", "game", "kinds", "protocol")
ENTITY_CASE_KEYS = ("cell", "game", "given", "kind", "on", "signal", "uuid")
BOOTSTRAP_KEYS = ("component_sets", "lookup", "pack", "tag_registries", "tags")
ROUTED_KEYS = ("gives", "takes", "worldly")

_MEMO: dict = {}


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _need(mapping, key, kind, where):
    """``mapping[key]``, which must be of ``kind``; NBTError naming it."""
    value = mapping[key]
    if kind is int:
        ok = _whole(value)
    elif kind == "int or None":
        ok = value is None or _whole(value)
    elif kind == "str or None":
        ok = value is None or isinstance(value, str)
    else:
        ok = isinstance(value, kind) and not (kind is not bool and isinstance(value, bool))
    if not ok:
        raise NBTError(f"{where}: {key} is {value!r}, not of its kind")
    return value


def _keys(mapping, keys, where) -> None:
    """``mapping`` a mapping holding exactly ``keys``; NBTError naming it."""
    if not isinstance(mapping, dict):
        raise NBTError(f"{where} is no mapping")
    if sorted(mapping) != sorted(keys):
        missing = sorted(set(keys) - set(mapping))
        extra = sorted(set(mapping) - set(keys))
        raise NBTError(f"{where} holds {', '.join(sorted(keys))}"
                       + (f"; it lacks {', '.join(missing)}" if missing else "")
                       + (f"; it also holds {', '.join(extra)}" if extra else ""))


_WRITTEN: dict = {}


def _snbt(text, where: str) -> str:
    """``text`` as an SNBT answer the fixture may hold: text that parses,
    written as ``to_snbt`` writes it back; NBTError naming it otherwise.
    Each text is read once a process."""
    if not isinstance(text, str):
        raise NBTError(f"{where} is {text!r}, not SNBT text")
    why = _WRITTEN.get(text)
    if why is None:
        try:
            parsed = parse_snbt(text)
        except (NBTError, ValueError) as error:
            why = f"does not parse as SNBT: {error}"
        else:
            written = to_snbt(parsed)
            why = "" if written == text else f"is not written as the game writes it: {written}"
        _WRITTEN[text] = why
    if why:
        raise NBTError(f"{where} {why}")
    return text


def _versions(mapping, versions, where, read, *, exact=True) -> MappingProxyType:
    """``{data_version: read(value)}`` of a mapping keyed by DataVersions as
    text: exactly ``versions`` where ``exact``, a part of them otherwise."""
    if not isinstance(mapping, dict):
        raise NBTError(f"{where} is no mapping")
    held = {}
    for key, value in mapping.items():
        if not (isinstance(key, str) and key.isdigit() and int(key) in versions
                and str(int(key)) == key):
            raise NBTError(f"{where} names {key!r}, no DataVersion read")
        held[int(key)] = read(value, f"{where} at {key}")
    if exact and sorted(held) != sorted(versions):
        raise NBTError(f"{where} answers {sorted(held)}, not {sorted(versions)}")
    return MappingProxyType(dict(sorted(held.items())))


def _names(found, wanted, what: str, where: str) -> None:
    """The names ``found`` are exactly ``wanted``: NBTError naming a case
    the corpus does not name, or one the fixture lacks."""
    unknown = sorted(set(found) - set(wanted))
    lacking = sorted(set(wanted) - set(found))
    if unknown:
        raise NBTError(f"{where}: {', '.join(unknown)}: no {what} the corpus names")
    if lacking:
        raise NBTError(f"{where} lacks {', '.join(lacking)}, which the corpus names: "
                       f"rerun python tools/probe_contents.py")


def _kind_of(raw, versions, where) -> KindAnswer:
    _keys(raw, KIND_KEYS, where)

    def blocks(value, at):
        if not isinstance(value, list) or not value or not all(
                isinstance(block, str) for block in value):
            raise NBTError(f"{at} is {value!r}, not a list of blocks")
        return tuple(value)

    def routed(value, at):
        _keys(value, ROUTED_KEYS, at)
        _need(value, "worldly", bool, at)
        for key in ("takes", "gives"):
            if value[key] is not None:
                _need(value, key, bool, at)
        return Routed(value["worldly"], value["takes"], value["gives"])

    slots = _need(raw, "slots", "int or None", where)
    found = _versions(raw["routed"], versions, f"{where}'s routed", routed,
                      exact=slots is not None)
    if slots is None and found:
        raise NBTError(f"{where} holds no items, and its routed facts are {raw['routed']!r}")
    return KindAnswer(
        _versions(raw["blocks"], versions, f"{where}'s blocks", blocks), slots,
        _versions(raw["empty"], versions, f"{where}'s empty", _snbt),
        _versions(raw["fresh"], versions, f"{where}'s fresh", _snbt, exact=False),
        found)


def _signal_of(value, where) -> int | None:
    if value is not None and not _whole(value):
        raise NBTError(f"{where} is {value!r}, not a reading")
    return value


def _flag_of(value, where) -> bool:
    if not isinstance(value, bool):
        raise NBTError(f"{where} is {value!r}, not true or false")
    return value


def _count_of(value, where) -> int:
    if not _whole(value):
        raise NBTError(f"{where} is {value!r}, not a whole number")
    return value


def _effect_of(value, where) -> tuple:
    if not (isinstance(value, list) and len(value) == 3 and value[0] in EFFECTS
            and isinstance(value[1], str) and value[1]
            and (value[2] is None if value[0] == "dropped" else isinstance(value[2], str))):
        raise NBTError(f"{where} is {value!r}, not [verb, path, value]")
    return tuple(value)


def _entities_of(raw, where) -> EntityAnswers | None:
    if raw is None:
        return None
    _keys(raw, ENTITY_KEYS, where)
    data_version = _need(raw, "data_version", int, where)
    kinds_raw = _need(raw, "kinds", dict, where)
    _names(kinds_raw, ENTITY_KINDS, "entity kind", f"{where}'s kinds")
    kinds = {}
    for kind, value in sorted(kinds_raw.items()):
        at = f"{where}, {kind}"
        _keys(value, ("empty", "slots"), at)
        kinds[kind] = EntityKind(_need(value, "slots", "int or None", at),
                                 _snbt(value["empty"], f"{at}'s empty"))
    cases_raw = _need(raw, "cases", dict, where)
    _names(cases_raw, [case.name for case in ENTITY_CASES], "entity case",
           f"{where}'s cases")
    cases = {}
    for name, value in sorted(cases_raw.items()):
        at = f"{where}, {name}"
        _keys(value, ENTITY_CASE_KEYS, at)
        cell = value["cell"]
        uuid = value["uuid"]
        if not (isinstance(cell, list) and len(cell) == 3 and all(map(_whole, cell))):
            raise NBTError(f"{at}: cell is {cell!r}, not three whole numbers")
        if not (isinstance(uuid, list) and len(uuid) == 4 and all(map(_whole, uuid))):
            raise NBTError(f"{at}: uuid is {uuid!r}, not four whole numbers")
        kind = _need(value, "kind", str, at)
        if kind not in ENTITY_KINDS:
            raise NBTError(f"{at}: {kind!r} is no entity kind the corpus names")
        cases[name] = EntityAnswer(kind, tuple(cell), _need(value, "on", "str or None", at),
                                   tuple(uuid), _snbt(value["given"], f"{at}'s given"),
                                   _snbt(value["game"], f"{at}'s game"),
                                   _signal_of(value["signal"], f"{at}'s signal"))
    return EntityAnswers(_need(raw, "game", str, where), data_version,
                         _need(raw, "bench", str, where), _need(raw, "protocol", int, where),
                         MappingProxyType(kinds), MappingProxyType(cases))


def _parse(text: str) -> ContentsFixture:
    try:
        document = json.loads(text)
    except ValueError as broken:
        raise NBTError(f"the contents fixture is no JSON: {broken}") from None
    where = "the contents fixture"
    _keys(document, TOP, where)
    if document["format"] != FORMAT or isinstance(document["format"], bool):
        raise NBTError(f"{where} is format {document['format']!r}; this reader "
                       f"reads format {FORMAT}")
    games_raw = _need(document, "games", list, where)
    games = []
    for entry in games_raw:
        if not (isinstance(entry, list) and len(entry) == 2 and _whole(entry[0])
                and isinstance(entry[1], str)):
            raise NBTError(f"{where}: a game is [DataVersion, game], not {entry!r}")
        games.append((entry[0], entry[1]))
    versions = [version for version, _ in games]
    names = [game for _, game in games]
    if len(set(versions)) != len(versions) or len(set(names)) != len(names):
        raise NBTError(f"{where} lists a game twice: {games_raw!r}")
    if versions != sorted(versions) or len(versions) < 2:
        raise NBTError(f"{where}: the games are at least two, oldest first, not "
                       f"{games_raw!r}")
    older = versions[:-1]

    def bootstrap(value, at):
        _keys(value, BOOTSTRAP_KEYS, at)
        for key in BOOTSTRAP_KEYS:
            _need(value, key, str if key in ("lookup", "pack") else int, at)
        return MappingProxyType(dict(value))

    kinds_raw = _need(document, "kinds", dict, where)
    _names(kinds_raw, KINDS, "block entity kind", f"{where}'s kinds")
    kinds = {kind: _kind_of(value, versions, f"{where}'s {kind}")
             for kind, value in sorted(kinds_raw.items())}

    cases_raw = _need(document, "block_entities", dict, where)
    _names(cases_raw, [case.name for case in BLOCK_ENTITY_CASES], "block entity case",
           f"{where}'s block entities")
    cases = {}
    for name, value in sorted(cases_raw.items()):
        at = f"{where}, {name}"
        _keys(value, BLOCK_ENTITY_KEYS, at)
        cases[name] = BlockEntityAnswer(
            _need(value, "kind", str, at), _need(value, "block", str, at),
            _snbt(value["given"], f"{at}'s given"),
            _versions(value["game"], versions, f"{at}'s game", _snbt),
            _versions(value["signal"], versions, f"{at}'s signal", _signal_of),
            _versions(value["carried"], older, f"{at}'s carried", _flag_of))

    stacks_raw = _need(document, "stacks", dict, where)
    _names(stacks_raw, [case.name for case in STACK_CASES], "stack case",
           f"{where}'s stacks")
    stacks = {}
    for name, value in sorted(stacks_raw.items()):
        at = f"{where}, {name}"
        _keys(value, STACK_KEYS, at)
        stacks[name] = StackAnswer(_snbt(value["given"], f"{at}'s given"),
                                   _versions(value["game"], versions, f"{at}'s game", _snbt),
                                   _versions(value["max"], versions, f"{at}'s max",
                                             _count_of))

    def plain(value, at):
        _keys(value, ("asked", "held"), at)
        return PlainStacks(_need(value, "asked", int, at), _need(value, "held", int, at))

    rows = []
    wanted_rows = signal_rows()
    signals_raw = _need(document, "signals", list, where)
    if len(signals_raw) != len(wanted_rows):
        raise NBTError(f"{where} holds {len(signals_raw)} signal rows and the corpus "
                       f"{len(wanted_rows)}: rerun python tools/probe_contents.py")
    for line, (kind, item, total) in zip(signals_raw, wanted_rows):
        parts = line.split(" ") if isinstance(line, str) else []
        if len(parts) != 3 + len(games) or parts[:3] != [kind, item, str(total)] \
                or not all(part.isdigit() for part in parts[3:]):
            raise NBTError(f"{where}: the signal row {line!r} is not the corpus's "
                           f"{kind} {item} {total} with a reading a game")
        rows.append(SignalRow(kind, item, total, tuple(int(part) for part in parts[3:])))

    entities = _entities_of(document["entities"], f"{where}'s entities")
    witnesses_raw = _need(document, "witnesses", dict, where)
    wanted = [witness for witness in WITNESSES
              if witness.section == "block_entity" or entities is not None]
    _names(witnesses_raw, [witness.name for witness in wanted], "witness",
           f"{where}'s witnesses")
    witnesses = {}
    for witness in wanted:
        value = witnesses_raw[witness.name]
        at = f"{where}, {witness.name}"
        _keys(value, WITNESS_KEYS, at)
        read_at = versions if witness.section == "block_entity" else [entities.data_version]
        if value["section"] != witness.section or value["block"] != witness.block:
            raise NBTError(f"{at} is of the section {value['section']!r} on "
                           f"{value['block']!r}, not as the corpus names it")
        witnesses[witness.name] = WitnessAnswer(
            witness.section, witness.block, _need(value, "given", str, at),
            _versions(value["game"], read_at, f"{at}'s game", _snbt),
            _effect_of(value["effect"], f"{at}'s effect"))
    return ContentsFixture(
        tuple(games),
        _versions(_need(document, "bootstrap", dict, where), versions,
                  f"{where}'s bootstrap", bootstrap),
        MappingProxyType(kinds), MappingProxyType(cases), MappingProxyType(stacks),
        _versions(_need(document, "plain_stacks", dict, where), versions,
                  f"{where}'s plain stacks", plain),
        tuple(rows), MappingProxyType(witnesses), entities)


def read_contents(path: str = FIXTURE_CONTENTS, *, text: str | None = None) -> ContentsFixture:
    """The fixture at ``path`` (or the fixture ``text``), read back as a
    :class:`ContentsFixture`, memoized by its bytes. ``NBTError`` naming
    what it could only half read: no JSON, a format other than
    :data:`FORMAT`, a key missing or extra, a game listed twice or out of
    order, an answer at a DataVersion no game was read at, a case, kind,
    witness or signal row the corpus does not name or one of the corpus's
    it lacks (the entity cases and the entity witnesses only once the
    entities are read), a value not of its kind, and an answer that does not
    parse as SNBT or is not written as the game writes it."""
    if text is None:
        with open(path, "rb") as handle:
            data = handle.read()
    else:
        data = text.encode("utf-8")
    found = _MEMO.get(data)
    if found is None:
        found = _MEMO[data] = _parse(data.decode("utf-8"))
    return found
