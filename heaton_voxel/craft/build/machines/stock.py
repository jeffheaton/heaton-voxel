"""The items the machine rules and rigs carry, each named by what it is for,
and the entity types they name: what a scenario of theirs spawns and what
the owner brings.

Every item id a hand-written machine file or example names is named here,
so one file holds the allowance to name items (``tests/test_block_ids.py``,
whose scan holds each id below to the game's item registry): a rule, a rig,
a sample or an example imports these names and spells no item id itself.
It names twenty-six entity types as well, and the same scan lets it
name entities for those: :data:`RIDER`, :data:`HEN`, :data:`COW` and
:data:`SHEEP`, whose spawn a scenario composes from the name, :data:`BEE`,
which a rule's pens name, the seventeen monsters from :data:`ZOMBIE` to
:data:`ZOMBIE_HORSE`, the four a worked farm leaves about, :data:`BAT`,
:data:`ARROW`, :data:`EXPERIENCE_ORB` and :data:`ITEM_ENTITY`; and,
since the iron farm and the portal, three more, :data:`VILLAGER`,
:data:`IRON_GOLEM` and :data:`ZOMBIFIED_PIGLIN`, twenty-nine in all. So no
other hand-written machine file spells an entity's id.

* :data:`CARGO`, what HopperRun carries: an item that stacks to 64 and that
  no block shares its id with, so a count of it in a chest is items moved
  and never a block somebody set;
* :data:`FRAMED`, what a rig's item frame holds;
* :data:`FUEL`, :data:`SMELTABLE` and :data:`SMELTED`, a furnace rig's
  fuel, what it smelts and what comes out: the jar's
  ``iron_ingot_from_smelting_raw_iron`` and
  ``iron_ingot_from_blasting_raw_iron`` recipes, each a ``cookingtime`` of
  200, and no smoking recipe for it, which is how a smoker fails a
  furnace rig's twin;
* :data:`DISPENSED`, what the dispenser rig places in front of it: a
  shulker box, which ``ShulkerBoxDispenseBehavior`` places at
  ``pos.relative(facing)`` (javap, 26.3);
* :data:`HELD`, the one item a container rig holds;
* :data:`SORTED_FIRST`, :data:`SORTED_SECOND` and :data:`SORTED_THIRD`,
  the three kinds ItemSorter's catalog samples sort, in stream order (an
  iron ingot, a gold ingot and redstone), and :data:`STRAY` and
  :data:`STRAY_ELSE`, what its scenario feeds it that it does not sort (a
  coal and a flint): five different items, each stacking to 64 in both
  games read and none sharing its id with a block, so a count of one in a
  chest is items moved;
* :data:`FILTER`, the item a sorter's filter hopper holds four of, one a
  slot and custom-named, so that no stream item joins them and its
  comparator's reading never passes 3: a stick.
* :data:`COUNTER`, what HopperClock passes between its two hoppers: an
  item that stacks to 64, so that up to 64 of it are one slot and a
  hopper holding them reads at most 3, and that no block shares its id
  with: an iron nugget.
* :data:`SMELTS`, what SmelterArray is fed and what comes out: raw iron,
  raw gold and raw copper, each with its ingot, in that order -- the jar's
  ``iron_ingot_from_smelting_raw_iron``,
  ``gold_ingot_from_smelting_raw_gold`` and
  ``copper_ingot_from_smelting_raw_copper`` recipes, each a furnace's
  smelting recipe with a ``cookingtime`` of 200 (read out of the
  26.3 jar's ``data/minecraft/recipe/`` on 2026-12-01). Its first ore is
  :data:`SMELTABLE` and its first ingot :data:`SMELTED`.
* :data:`BOOK`, the book a lectern holds where a rule reads its page: a
  written book, which ``contents.Book`` writes holding its own page
  numbers.
* :data:`PAINTING`, the item a painting drops where the game takes it
  down (``Painting.dropItem``, javap, 26.3), which a rule hanging one
  names, so that what it reads back after a pop is that item lying in
  its cell.
* :data:`ROCKET`, what FireworkShow's dispensers hold and fire: a
  firework rocket, which stacks to 64 and which no block shares its id
  with.
* :data:`BAMBOO`, what BambooFarm's chest gathers: bamboo, the item a cut
  stalk drops, which is also the stalk's own block id.
* :data:`WART`, what PistonHarvester's chest gathers: nether wart, the
  item a cut plant drops -- one stack a plant, 2 to 4 ripe and 1 young
  (``loot_table/blocks/nether_wart.json``, 26.4) -- which is also the
  plant's own block id, the crop :meth:`~.parts.Part.crop` lays.
* :data:`WATER_BUCKET` and :data:`BUCKET`, what WaterHarvestField's
  dispensers hold at rest and after they have fired: a water bucket fired
  lays a source and leaves an empty bucket in its slot, and an empty bucket
  fired takes the source back (``dispense_behavior/filled_bucket.json``
  and ``empty_bucket.json``, 26.4).
* :data:`WHEAT`, :data:`WHEAT_SEEDS`, :data:`CARROT`, :data:`POTATO` and
  :data:`POISONOUS_POTATO`, what that field's chest gathers of its crops:
  ripe wheat drops one wheat and 1 to 4 seeds, carrots and potatoes 2 to 5
  of their item, and a potato plant one poisonous potato in fifty
  (``loot_table/blocks/``, 26.4) -- the items, never the crops' own block
  ids (``minecraft:carrots``, ``minecraft:potatoes``), wheat's excepted,
  whose item and crop share their id.
* :data:`RIDER`, the entity type BubbleElevator's scenario spawns and rides
  up and down its two columns: a pig, which rides with no free will and
  hangs where it has ``NoAI`` (the spike's X6).
* :data:`HEN`, :data:`COW` and :data:`SHEEP`, the livestock the later
  track's fourteenth group's rules hold, by entity type: the chicken, the
  cow and the sheep, ``contents.LIVESTOCK``, which a scenario spawns from
  an occupant's ``summon()`` and which the owner brings, since no part
  lays one.
* :data:`EGG`, what a hen lays and a dispenser throws (the
  ``gameplay/chicken_lay`` loot table gives a temperate hen's, 26.4.1);
  :data:`COOKED_CHICKEN` and :data:`FEATHER`, what a grown chicken drops
  where it dies burning, the meat smelted (``entities/chicken.json``,
  26.4.1); :data:`BEEF` and :data:`LEATHER`, what a cow drops, 1 to 3 and
  0 to 2 (``entities/cow.json``); :data:`WOOL`, what a white sheep's
  shearing gives, 1 to 3 (``shearing/sheep/white.json``); and
  :data:`SHEARS`, what a dispenser shears a sheep with -- the items, never
  the entities' own ids, which a chicken's shares with its raw meat.
* :data:`HONEYCOMB`, what HoneyStation's chest gathers: a dispenser holding
  :data:`SHEARS` before a full hive drops exactly 3
  (``loot_table/harvest/beehive.json``, 26.4.1), an item that stacks to 64
  and that no block shares its id with; and :data:`BEE`, the entity type
  that station's pens name: the owner brings the bees, no part lays one
  and no scenario spawns one, and a hive they live in reads as the empty
  one the rule laid (``contents.Contents.read``).
* :data:`ZOMBIE`, :data:`ZOMBIE_VILLAGER`, :data:`HUSK`, :data:`DROWNED`,
  :data:`SKELETON`, :data:`STRAY_SKELETON`, :data:`BOGGED`,
  :data:`PARCHED`, :data:`CREEPER`, :data:`SPIDER`, :data:`CAVE_SPIDER`,
  :data:`WITCH`, :data:`ENDERMAN`, :data:`SLIME`, :data:`SULFUR_CUBE`,
  :data:`FROSTBITE` and :data:`ZOMBIE_HORSE`, the monsters a mob farm's
  catches may hold, by entity type (``ecology.MONSTERS``, with :data:`HEN`
  for the chicken a jockey rides): no part lays one, a spawner or the dark
  brings them, and a scenario spawns some. The stray is
  :data:`STRAY_SKELETON` because :data:`STRAY` is the sorter's stray item,
  and the frostbite is 26.4's: no older game has one.
* :data:`BAT`, :data:`ARROW`, :data:`EXPERIENCE_ORB` and
  :data:`ITEM_ENTITY`, what a worked farm leaves lying or flying, by
  entity type (``ecology.LEAVINGS``): the bat the dark brings, a
  skeleton's arrow, whose id an item shares, the orbs a kill gives and an
  item lying loose.
* :data:`ROTTEN_FLESH` and :data:`BONE`, what SpawnerGrinder's chest
  gathers of zombies and of skeletons, 0 to 2 a mob
  (``entities/zombie.json`` and ``entities/skeleton.json``, 26.4.1); and
  :data:`ZOMBIE_SPAWN_EGG` and :data:`SKELETON_SPAWN_EGG`, what its
  scenario sets a placed spawner's mob with.
* :data:`VILLAGER`, the entity type IronFarm's room is penned for, whose
  owner brings three; and :data:`IRON_GOLEM`, what they summon and its
  catches hold.
* :data:`IRON` and :data:`POPPY`, what that farm's chest gathers of a
  golem: 3 to 5 iron ingots and 0 to 2 poppies
  (``entities/iron_golem.json``, 26.4.1). The ingot is :data:`CARGO`'s id
  under the name of what it is there, and a poppy shares its id with the
  flower's block.
* :data:`ZOMBIFIED_PIGLIN`, what PortalGoldFarm's portal makes and its
  catches hold, by entity type; and :data:`GOLD_NUGGET`, what its chest
  gathers of one beside :data:`ROTTEN_FLESH`, 0 or 1 of each where no
  player struck it (``entities/zombified_piglin.json``, 26.4.1).

Imports nothing. Part of :mod:`heaton_voxel.craft.build.machines`.
"""

__all__ = ["ARROW", "BAMBOO", "BAT", "BEE", "BEEF", "BOGGED", "BONE", "BOOK",
           "BUCKET", "CARGO", "CARROT", "CAVE_SPIDER", "COOKED_CHICKEN",
           "COUNTER", "COW", "CREEPER", "DISPENSED", "DROWNED", "EGG",
           "ENDERMAN", "EXPERIENCE_ORB", "FEATHER", "FILTER", "FRAMED",
           "FROSTBITE", "FUEL", "GOLD_NUGGET", "HELD", "HEN", "HONEYCOMB",
           "HUSK", "IRON", "IRON_GOLEM", "ITEM_ENTITY", "LEATHER", "PAINTING",
           "PARCHED", "POISONOUS_POTATO", "POPPY", "POTATO", "RIDER",
           "ROCKET", "ROTTEN_FLESH", "SHEARS", "SHEEP", "SKELETON",
           "SKELETON_SPAWN_EGG", "SLIME", "SMELTABLE", "SMELTED", "SMELTS",
           "SORTED_FIRST", "SORTED_SECOND", "SORTED_THIRD", "SPIDER", "STRAY",
           "STRAY_ELSE", "STRAY_SKELETON", "SULFUR_CUBE", "VILLAGER", "WART",
           "WATER_BUCKET", "WHEAT", "WHEAT_SEEDS", "WITCH", "WOOL", "ZOMBIE",
           "ZOMBIE_HORSE", "ZOMBIE_SPAWN_EGG", "ZOMBIE_VILLAGER",
           "ZOMBIFIED_PIGLIN"]

#: What HopperRun carries: stacks to 64, and no block shares its id.
CARGO = "minecraft:iron_ingot"

#: What a rig's item frame holds.
FRAMED = "minecraft:stick"

#: A furnace rig's fuel.
FUEL = "minecraft:coal"

#: What a furnace rig smelts: a smelting and a blasting recipe, each a
#: cookingtime of 200, and no smoking one.
SMELTABLE = "minecraft:raw_iron"

#: What comes out of :data:`SMELTABLE` smelted.
SMELTED = "minecraft:iron_ingot"

#: What the dispenser rig places in front of it.
DISPENSED = "minecraft:shulker_box"

#: The one item a container rig holds.
HELD = "minecraft:stone"

#: The first kind ItemSorter's catalog samples sort: stacks to 64, and no
#: block shares its id.
SORTED_FIRST = "minecraft:iron_ingot"

#: The second kind ItemSorter's catalog samples sort.
SORTED_SECOND = "minecraft:gold_ingot"

#: The third kind ItemSorter's catalog samples sort.
SORTED_THIRD = "minecraft:redstone"

#: What ItemSorter's scenario feeds it that it does not sort, where its
#: items do not hold it: passes every filter to the overflow chest.
STRAY = "minecraft:coal"

#: The stray where a sorter's items hold :data:`STRAY`.
STRAY_ELSE = "minecraft:flint"

#: The item a sorter's filter holds four of, custom-named, one a slot.
FILTER = "minecraft:stick"

#: What HopperClock passes between its two hoppers: stacks to 64, and no
#: block shares its id.
COUNTER = "minecraft:iron_nugget"

#: What SmelterArray is fed and what comes out, ``((ore, ingot), ...)``:
#: raw iron, raw gold and raw copper, each smelted into its ingot by a
#: recipe of the jar's with a cookingtime of 200, in this order.
SMELTS = (("minecraft:raw_iron", "minecraft:iron_ingot"),
          ("minecraft:raw_gold", "minecraft:gold_ingot"),
          ("minecraft:raw_copper", "minecraft:copper_ingot"))

#: The book a lectern holds where a rule reads its page: a written book,
#: which ``contents.Book`` writes, its pages its own numbers.
BOOK = "minecraft:written_book"

#: The item a painting drops where the game takes it down: a painting.
PAINTING = "minecraft:painting"

#: What FireworkShow's dispensers hold and fire: a firework rocket.
ROCKET = "minecraft:firework_rocket"

#: What BambooFarm's chest gathers: bamboo, the item a cut stalk drops.
BAMBOO = "minecraft:bamboo"

#: What PistonHarvester's chest gathers: nether wart, the item a cut plant
#: drops, which is also the plant's own block id.
WART = "minecraft:nether_wart"

#: What WaterHarvestField's dispensers hold at rest: a water bucket, which
#: a dispenser fires as a source in front of it.
WATER_BUCKET = "minecraft:water_bucket"

#: What a dispenser holds once it has fired :data:`WATER_BUCKET`: an empty
#: bucket, which fired again takes the source back.
BUCKET = "minecraft:bucket"

#: What ripe wheat drops one of: wheat, the item, which shares its id with
#: the crop.
WHEAT = "minecraft:wheat"

#: What ripe wheat drops 1 to 4 of: its seeds.
WHEAT_SEEDS = "minecraft:wheat_seeds"

#: What a carrot crop drops 2 to 5 of: a carrot.
CARROT = "minecraft:carrot"

#: What a potato crop drops 2 to 5 of: a potato.
POTATO = "minecraft:potato"

#: What a ripe potato plant drops one of in fifty: a poisonous potato.
POISONOUS_POTATO = "minecraft:poisonous_potato"

#: The entity type BubbleElevator's scenario spawns and rides: a pig.
RIDER = "minecraft:pig"

#: The chicken a rule's scenario spawns and the owner brings, by entity
#: type: ``contents.LIVESTOCK``'s first.
HEN = "minecraft:chicken"

#: The cow a rule's scenario spawns and the owner brings, by entity type.
COW = "minecraft:cow"

#: The sheep a rule's scenario spawns and the owner brings, by entity type.
SHEEP = "minecraft:sheep"

#: What a hen lays and a dispenser throws: an egg, which hatches a chick
#: one throw in eight.
EGG = "minecraft:egg"

#: What a grown chicken that dies burning drops: its meat, smelted.
COOKED_CHICKEN = "minecraft:cooked_chicken"

#: What a grown chicken drops 0 to 2 of, however it dies.
FEATHER = "minecraft:feather"

#: What a grown cow drops 1 to 3 of, raw where it does not die burning.
BEEF = "minecraft:beef"

#: What a grown cow drops 0 to 2 of.
LEATHER = "minecraft:leather"

#: What a white sheep's shearing gives 1 to 3 of: white wool, the item,
#: which shares its id with the block.
WOOL = "minecraft:white_wool"

#: What a dispenser shears a sheep with: shears, damaged by 1 at each
#: sheep it shears.
SHEARS = "minecraft:shears"

#: What a dispenser holding :data:`SHEARS` cuts from a full hive, 3 at a
#: time, and HoneyStation's chest gathers: a honeycomb.
HONEYCOMB = "minecraft:honeycomb"

#: The bee HoneyStation's pens name and the owner brings, by entity type.
BEE = "minecraft:bee"

#: The monsters a mob farm's catches may hold, by entity type
#: (``ecology.MONSTERS``): the zombie, one of the two a grinder's spawner
#: may be of.
ZOMBIE = "minecraft:zombie"

#: A zombie that was a villager, which spawns one time in twenty where a
#: zombie would.
ZOMBIE_VILLAGER = "minecraft:zombie_villager"

#: The desert's zombie.
HUSK = "minecraft:husk"

#: The zombie of the water.
DROWNED = "minecraft:drowned"

#: The skeleton, the other of the two a grinder's spawner may be of.
SKELETON = "minecraft:skeleton"

#: The stray, the cold biomes' skeleton: never :data:`STRAY`, the sorter's
#: stray item.
STRAY_SKELETON = "minecraft:stray"

#: The swamps' skeleton.
BOGGED = "minecraft:bogged"

#: The desert's skeleton.
PARCHED = "minecraft:parched"

#: The creeper.
CREEPER = "minecraft:creeper"

#: The spider.
SPIDER = "minecraft:spider"

#: The mineshafts' spider, and the sulfur caves'.
CAVE_SPIDER = "minecraft:cave_spider"

#: The witch.
WITCH = "minecraft:witch"

#: The enderman.
ENDERMAN = "minecraft:enderman"

#: The slime.
SLIME = "minecraft:slime"

#: The sulfur caves' cube, which spawns there in any light.
SULFUR_CUBE = "minecraft:sulfur_cube"

#: The cold biomes' zombie, new in 26.4.
FROSTBITE = "minecraft:frostbite"

#: The plains' and savannas' horse of the dark, a monster to the game.
ZOMBIE_HORSE = "minecraft:zombie_horse"

#: The bat the dark brings, which is no monster.
BAT = "minecraft:bat"

#: An arrow in flight or stuck, by entity type, whose id the item shares.
ARROW = "minecraft:arrow"

#: The orb of experience a kill gives.
EXPERIENCE_ORB = "minecraft:experience_orb"

#: An item lying loose in the world, whatever stack it is: an entity type,
#: and no item's id.
ITEM_ENTITY = "minecraft:item"

#: What a zombie drops 0 to 2 of: rotten flesh.
ROTTEN_FLESH = "minecraft:rotten_flesh"

#: What a skeleton drops 0 to 2 of: a bone.
BONE = "minecraft:bone"

#: What sets a spawner's mob to a zombie, used on it.
ZOMBIE_SPAWN_EGG = "minecraft:zombie_spawn_egg"

#: What sets a spawner's mob to a skeleton, used on it.
SKELETON_SPAWN_EGG = "minecraft:skeleton_spawn_egg"

#: The villager IronFarm's pens name and the owner brings, by entity type.
VILLAGER = "minecraft:villager"

#: The golem frightened villagers summon, by entity type: what IronFarm's
#: catches hold.
IRON_GOLEM = "minecraft:iron_golem"

#: What an iron golem drops 3 to 5 of: an iron ingot, :data:`CARGO`'s id.
IRON = "minecraft:iron_ingot"

#: What an iron golem drops 0 to 2 of: a poppy, which shares its id with
#: the flower's block.
POPPY = "minecraft:poppy"

#: What a portal makes in the overworld, by entity type: what
#: PortalGoldFarm's catches hold.
ZOMBIFIED_PIGLIN = "minecraft:zombified_piglin"

#: What a zombified piglin drops 0 or 1 of: a gold nugget.
GOLD_NUGGET = "minecraft:gold_nugget"
