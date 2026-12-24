"""A hive's bees read as play.

A beehive or a bee nest keeps the bees at home in ``bees`` and, once they
have one, the flower they last fed at in ``flower_pos``
(``BeehiveBlockEntity.saveAdditional``, javap, 26.2 to 26.4.1). Both come
and go as the bees work, so ``Contents.read`` sets them aside as it sets a
furnace's burn record aside: a hive the owner's bees live in reads as the
empty hive a rule laid. Each is held to the type the game saves there, and
a hive storing anything else reads raw, kept as stored.

The hives here are test input: the game's own empty hive at each DataVersion
(``contents_facts``) with bees put in it in the shape the bytecode writes,
``Occupant.CODEC``'s three keys and an ``entity_data`` of the bee's own. No
run vendored one. The two ids a honey rule names, the honeycomb and the bee,
are ``machines/stock.py``'s. Nothing here starts the game.
"""

from __future__ import annotations

import copy
import pickle
import unittest

from heaton_voxel.craft import contents_facts, item_registry
from heaton_voxel.craft.block_facts import known
from heaton_voxel.craft.build.machines import stock
from heaton_voxel.craft.contents import KINDS, Contents, kind_of
from heaton_voxel.nbt import (
    TagCompound,
    TagInt,
    TagIntArray,
    TagList,
    TagLongArray,
    TagString,
)
from heaton_voxel.snbt import parse_snbt, to_snbt

HIVE = "minecraft:beehive"
EMPTY = Contents.empty(HIVE)
VERSIONS = contents_facts.PROBED_VERSIONS

#: Where a chunk stores the hive, which ``Contents.read`` sets aside.
POSITION = "{keepPacked:0b,x:101,y:65,z:-355}"

FLOWER = TagIntArray([97, 64, -340])


def bee(ticks=0, *, nectar=False) -> TagCompound:
    """One bee at home, as a hive stores it: how long it has been in, how
    long it stays at least (2400 ticks with nectar, 600 without), and the
    bee, less what the hive leaves out of one."""
    return parse_snbt(
        "{entity_data:{Age:0,HasNectar:%db,HasStung:0b,Health:10.0f,"
        "id:\"%s\"},min_ticks_in_hive:%d,ticks_in_hive:%d}"
        % (nectar, stock.BEE, 2400 if nectar else 600, ticks))


def bees(*held) -> TagList:
    return TagList(list(held))


def hive(version, **held) -> TagCompound:
    """The game's own empty hive at ``version`` where a chunk stores it,
    with ``held`` laid over it."""
    tag = EMPTY.nbt(version)
    tag.update(held)
    tag.update(parse_snbt(POSITION))
    return tag


def placeless(tag) -> TagCompound:
    return TagCompound((key, value) for key, value in tag.items()
                       if key not in ("keepPacked", "x", "y", "z"))


class HiveTests(unittest.TestCase):
    def test_a_hive_bees_live_in_reads_as_the_empty_one(self):
        """With one to three bees, with the flower alone -- every bee out
        -- and with both, at every DataVersion read."""
        lived_in = {
            "one bee": {"bees": bees(bee())},
            "three bees": {"bees": bees(bee(5), bee(2399, nectar=True), bee(601))},
            "the flower alone": {"flower_pos": FLOWER},
            "bees and the flower": {"bees": bees(bee(12, nectar=True), bee()),
                                    "flower_pos": FLOWER},
        }
        self.assertGreaterEqual(len(VERSIONS), 4)
        for version in VERSIONS:
            for name, held in lived_in.items():
                with self.subTest(version=version, hive=name):
                    tag = hive(version, **held)
                    given = to_snbt(tag)
                    read = Contents.read(tag, version)
                    self.assertFalse(read.raw)
                    self.assertEqual(read, EMPTY)
                    self.assertEqual(hash(read), hash(EMPTY))
                    self.assertEqual(read.canonical(), EMPTY.canonical())
                    self.assertEqual(read.describe(), EMPTY.describe())
                    self.assertEqual(to_snbt(read.nbt(version)),
                                     to_snbt(EMPTY.nbt(version)))
                    self.assertEqual(to_snbt(tag), given, "the tag was changed")
                    self.assertEqual(copy.copy(read), EMPTY)
                    self.assertEqual(pickle.loads(pickle.dumps(read)), EMPTY)

    def test_a_bee_nest_is_the_same_block_entity(self):
        self.assertEqual(kind_of("minecraft:bee_nest"), HIVE)
        self.assertEqual(kind_of(HIVE), HIVE)

    def test_the_empty_hive_still_reads_as_itself(self):
        for version in VERSIONS:
            with self.subTest(version=version):
                self.assertEqual(Contents.read(hive(version), version), EMPTY)

    def test_anything_else_in_a_hive_reads_raw(self):
        """An unknown key, a component or a name, beside bees or without
        them, and an empty hive's own key left out: kept as stored, the
        bees with the rest."""
        others = {
            "Bogus": TagInt(1),
            "CustomName": TagString("Apiary"),
            "components": parse_snbt('{"minecraft:custom_name":"Apiary"}'),
        }
        for version in VERSIONS:
            for lived in ({}, {"bees": bees(bee()), "flower_pos": FLOWER}):
                for key, value in others.items():
                    with self.subTest(version=version, key=key, bees=bool(lived)):
                        tag = hive(version, **lived, **{key: value})
                        read = Contents.read(tag, version)
                        self.assertTrue(read.raw)
                        self.assertNotEqual(read, EMPTY)
                        self.assertEqual(to_snbt(read.nbt(version)),
                                         to_snbt(placeless(tag)))
            for key in ("bees", "components"):
                with self.subTest(version=version, absent=key):
                    tag = hive(version, flower_pos=FLOWER)
                    del tag[key]
                    self.assertTrue(Contents.read(tag, version).raw)

    def test_what_a_hive_keeps_is_held_to_its_type(self):
        """``bees`` a list of compounds and ``flower_pos`` an int array of
        three, as the game's codecs save them: another shape is nothing the
        game wrote."""
        wrong = (
            ("bees", TagCompound()),
            ("bees", TagInt(3)),
            ("bees", TagIntArray([])),
            ("bees", TagList([TagString(stock.BEE)])),
            ("flower_pos", TagIntArray([97, 64])),
            ("flower_pos", TagIntArray([97, 64, -340, 0])),
            ("flower_pos", TagLongArray([97, 64, -340])),
            ("flower_pos", TagList([TagInt(97), TagInt(64), TagInt(-340)])),
            ("flower_pos", parse_snbt("{X:97,Y:64,Z:-340}")),
        )
        for version in VERSIONS:
            for key, value in wrong:
                with self.subTest(version=version, key=key, value=to_snbt(value)):
                    tag = hive(version, **{key: value})
                    read = Contents.read(tag, version)
                    self.assertTrue(read.raw)
                    self.assertEqual(to_snbt(read.nbt(version)),
                                     to_snbt(placeless(tag)))

    def test_no_other_kind_keeps_bees(self):
        """A hive's record is a hive's alone: any other kind storing
        either key reads raw."""
        for version in VERSIONS:
            for kind in KINDS:
                if kind == HIVE:
                    continue
                for key, value in (("bees", bees(bee())), ("bees", bees()),
                                   ("flower_pos", FLOWER)):
                    with self.subTest(version=version, kind=kind, key=key):
                        tag = Contents.empty(kind).nbt(version)
                        self.assertFalse(Contents.read(tag, version).raw)
                        tag[key] = value
                        self.assertTrue(Contents.read(tag, version).raw)

    def test_a_version_the_game_was_not_read_at_reads_raw(self):
        """Its bees make no hive readable where the empty one is not."""
        unread = max(VERSIONS) + 1
        tag = hive(max(VERSIONS), bees=bees(bee()))
        self.assertTrue(Contents.read(tag, unread).raw)


class StockTests(unittest.TestCase):
    def test_the_honeycomb_is_an_item_no_block_shares(self):
        self.assertEqual(stock.HONEYCOMB, "minecraft:honeycomb")
        self.assertIn(stock.HONEYCOMB, item_registry.ITEM_IDS)
        self.assertEqual(item_registry.max_stack_size(stock.HONEYCOMB), 64)
        self.assertFalse(known(stock.HONEYCOMB))
        self.assertIsNone(item_registry.last_held("item", stock.HONEYCOMB))

    def test_the_bee_is_an_entity_the_game_saves(self):
        self.assertEqual(stock.BEE, "minecraft:bee")
        self.assertIn(stock.BEE, item_registry.ids("entity"))
        self.assertNotIn(stock.BEE, item_registry.UNSAVED_ENTITIES)
        self.assertNotIn(stock.BEE, item_registry.ITEM_IDS)

    def test_both_are_named_with_the_rest(self):
        for name in ("BEE", "HONEYCOMB"):
            self.assertIn(name, stock.__all__)
            self.assertIn(f":data:`{name}`", stock.__doc__)
        self.assertEqual(list(stock.__all__), sorted(stock.__all__))


if __name__ == "__main__":
    unittest.main()
