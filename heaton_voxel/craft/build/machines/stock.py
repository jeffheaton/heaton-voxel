"""The items the machine rules and rigs carry, each named by what it is for.

Every item id a hand-written machine file or example names is named here,
so one file holds the allowance to name items (``tests/test_block_ids.py``,
whose scan holds each id below to the game's item registry): a rule, a rig,
a sample or an example imports these names and spells no item id itself.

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
* :data:`HELD`, the one item a container rig holds.

Imports nothing. Part of :mod:`heaton_voxel.craft.build.machines`.
"""

__all__ = ["CARGO", "DISPENSED", "FRAMED", "FUEL", "HELD", "SMELTABLE",
           "SMELTED"]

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
