"""A villager as an occupant, the professions it takes, and a cart on a rail.

``Occupant.villager(type)`` is the game's own empty villager of one of the
seven types it gives a villager, written unemployed at level 1 and able to
pick up what lies round it; what the game moves once it stands in a world
is play when it is read back. ``JOB_SITES``, ``PROFESSIONS`` and
``profession_id`` name a profession by its word and join its id, so no
hand-written file spells one (``tests/test_block_ids.py`` holds that).
``Occupant.nbt(..., on_rail=True)`` stands a minecart a sixteenth over its
cell's floor, off the ground, where the game leaves one on a rail.

What the game saves of a villager is read through ``facts=``: until the
contents probe vendors the villager (``fixtures/contents.json`` and
``contents_facts.py``), from the development run of 2026-12-14 (the
group's G-D2, ``python tools/probe_contents.py --version 26.4 --version
26.3 --version 26.2 --check``, whose answers are written here), and from
the generated table once it holds one, which must then be that run's.
Nothing here starts the game.
"""

from __future__ import annotations

import copy
import pickle
import unittest

from heaton_voxel.craft import block_registry, contents, contents_facts
from heaton_voxel.craft.biomes import VILLAGER_KINDS
from heaton_voxel.craft.contents import (
    ENTITY_KINDS,
    JOB_SITES,
    PROFESSIONS,
    Occupant,
    Stack,
    profession_id,
)
from heaton_voxel.nbt import NBTError, TagCompound, TagIntArray
from heaton_voxel.snbt import parse_snbt, to_snbt

VILLAGER = "minecraft:villager"
NEWEST = 5141

#: The game's own empty villager at 26.4, less what a villager's placement
#: and every villager's intent write, as the development run read it off
#: its ``villager.<type>`` cases, all eight alike.
TEMPLATE = (
    '{AbsorptionAmount:0.0f,Age:0,AgeLocked:0b,Air:300s,Brain:{memories:{}},'
    'DeathTime:0s,FallFlying:0b,Fire:0s,FoodLevel:0b,ForcedAge:0,Gossips:[],'
    'Health:20.0f,HurtTime:0s,Inventory:[],Invulnerable:0b,LastGossipDecay:0L,'
    'LastRestock:0L,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,'
    'PersistenceRequired:0b,PortalCooldown:0,RestocksToday:0,'
    'VillagerDataFinalized:1b,Xp:0,attributes:[],'
    'current_impulse_context_reset_grace_time:0,fall_distance:0.0d,'
    'id:"minecraft:villager"}')

#: The cell and placeholder ``UUID`` the corpus's villager and cart cases
#: stand at (``fixtures/contents_cases.py``).
CELL = (3, 64, -5)
VILLAGER_UUID = (13, 14, 15, 16)
CART_UUID = (5, 6, 7, 8)

#: What the development run's game saved of three cases, once and again
#: alike: a snow villager, and a plain and a chest minecart on a rail.
SAVED = {
    "villager.snow": (
        '{AbsorptionAmount:0.0f,Age:0,AgeLocked:0b,Air:300s,Brain:{memories:{}},'
        'CanPickUpLoot:1b,DeathTime:0s,FallFlying:0b,Fire:0s,FoodLevel:0b,'
        'ForcedAge:0,Gossips:[],Health:20.0f,HurtTime:0s,Inventory:[],'
        'Invulnerable:0b,LastGossipDecay:0L,LastRestock:0L,LeftHanded:0b,'
        'Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,'
        'PortalCooldown:0,Pos:[3.5d,64.0d,-4.5d],RestocksToday:0,'
        'Rotation:[0.0f,0.0f],UUID:[I;13,14,15,16],VillagerData:{level:1,'
        'profession:"minecraft:none",type:"minecraft:snow"},'
        'VillagerDataFinalized:1b,Xp:0,attributes:[],'
        'current_impulse_context_reset_grace_time:0,fall_distance:0.0d,'
        'id:"minecraft:villager"}'),
    "cart.on_rail": (
        '{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,'
        'Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,'
        'Pos:[3.5d,64.0625d,-4.5d],Rotation:[0.0f,0.0f],UUID:[I;5,6,7,8],'
        'fall_distance:0.0d,id:"minecraft:minecart"}'),
    "cart.on_rail_chest": (
        '{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,'
        'Items:[],Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,'
        'Pos:[3.5d,64.0625d,-4.5d],Rotation:[0.0f,0.0f],UUID:[I;5,6,7,8],'
        'fall_distance:0.0d,id:"minecraft:chest_minecart"}'),
}


class _Facts:
    """The generated contents table, answering a villager's template at
    26.4 with :data:`TEMPLATE` where it holds none yet."""

    def __getattr__(self, name):
        return getattr(contents_facts, name)

    def entity_empty(self, kind, data_version):
        found = contents_facts.entity_empty(kind, data_version)
        if found is None and kind == VILLAGER and data_version == NEWEST:
            return parse_snbt(TEMPLATE)
        return found


FACTS = _Facts()


def villager_tag(villager_type="plains", cell=CELL, uuid=VILLAGER_UUID):
    """A villager of ``villager_type`` as it is written at ``cell``."""
    return Occupant.villager(villager_type).nbt(NEWEST, cell=cell, uuid=uuid,
                                                facts=FACTS)


def raised(call):
    try:
        call()
    except Exception as error:  # noqa: BLE001 -- the refusal is the answer
        return error
    raise AssertionError("nothing was refused")


class TemplateTests(unittest.TestCase):
    def test_the_template_read_is_the_development_runs(self):
        """Once the contents probe has vendored the villager, the generated
        table's template is the one the development run read, which every
        rendering here reads until then."""
        found = contents_facts.entity_empty(VILLAGER, NEWEST)
        if found is not None:
            self.assertEqual(to_snbt(found), TEMPLATE)
        self.assertEqual(to_snbt(FACTS.entity_empty(VILLAGER, NEWEST)), TEMPLATE)
        self.assertIsNone(FACTS.entity_empty(VILLAGER, 5023))

    def test_the_template_holds_no_key_placement_or_intent_writes(self):
        template = parse_snbt(TEMPLATE)
        for key in (*contents._PLACEMENT[VILLAGER], *contents._ALWAYS_INTENT[VILLAGER]):
            self.assertNotIn(key, template)


class ValueTests(unittest.TestCase):
    def test_the_villager_is_an_entity_kind(self):
        self.assertIn(VILLAGER, ENTITY_KINDS)
        self.assertEqual(list(ENTITY_KINDS), sorted(ENTITY_KINDS))

    def test_the_types_are_the_games(self):
        self.assertEqual(contents._VILLAGER_KINDS, tuple(sorted(VILLAGER_KINDS)))

    def test_each_type_by_id_and_by_bare_name(self):
        for whole in sorted(VILLAGER_KINDS):
            bare = whole.partition(":")[2]
            with self.subTest(type=whole):
                made = Occupant.villager(bare)
                self.assertEqual(made, Occupant.villager(whole))
                self.assertEqual(hash(made), hash(Occupant.villager(whole)))
                self.assertEqual(made.kind, VILLAGER)
                self.assertEqual(made.villager_type, whole)
                self.assertFalse(made.hangs)
                self.assertIsNone(made.on)
                self.assertIsNone(made.facing)
                self.assertIsNone(made.variant)
                self.assertEqual(made.items, ())
                self.assertIsNone(made.slots)
                self.assertIsNone(made.signal())
                self.assertIsNone(made.enabled)
                self.assertEqual(made.count(), 0)
                self.assertFalse(made.raw)
                self.assertEqual(made.missing(NEWEST), ())
        self.assertEqual(Occupant.villager(), Occupant.villager("plains"))
        self.assertEqual(len({Occupant.villager(kind) for kind in VILLAGER_KINDS}), 7)

    def test_a_villager_is_no_other_occupant(self):
        self.assertIsNone(Occupant.minecart().villager_type)
        self.assertIsNone(Occupant.painting("kebab", on="north").villager_type)
        self.assertNotEqual(Occupant.villager(), Occupant.minecart())

    def test_it_copies_and_pickles_as_itself(self):
        made = Occupant.villager("swamp")
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        back = pickle.loads(pickle.dumps(made))
        self.assertEqual(back, made)
        self.assertEqual(back.villager_type, "minecraft:swamp")

    def test_canonical_is_its_intent(self):
        self.assertEqual(
            Occupant.villager("snow").canonical(),
            '{CanPickUpLoot:1b,VillagerData:{level:1,profession:"'
            + profession_id("none") + '",type:"minecraft:snow"}}')
        self.assertEqual(
            Occupant.villager().canonical(),
            '{CanPickUpLoot:1b,VillagerData:{level:1,profession:"'
            + profession_id("none") + '",type:"minecraft:plains"}}')
        self.assertEqual(sorted(Occupant.villager().intent()),
                         list(contents._ALWAYS_INTENT[VILLAGER]))

    def test_describe_and_repr(self):
        self.assertEqual(Occupant.villager("desert").describe(),
                         "villager of type minecraft:desert, unemployed")
        self.assertEqual(repr(Occupant.villager("desert")),
                         "Occupant.villager('minecraft:desert')")

    def test_a_villager_stands_in_its_cell(self):
        made = Occupant.villager()
        self.assertIs(made.with_on(None), made)
        error = raised(lambda: made.with_on("north"))
        self.assertIsInstance(error, NBTError)
        self.assertEqual(str(error), "a villager stands in its cell and takes no on=")


class RefusalTests(unittest.TestCase):
    def test_a_type_the_game_lacks_is_refused(self):
        for given in ("nowhere", "minecraft:nowhere", "other:plains", "Plains", ""):
            with self.subTest(given=given):
                error = raised(lambda: Occupant.villager(given))
                self.assertIs(type(error), NBTError)
                self.assertEqual(
                    str(error),
                    "a villager's type is one of minecraft:desert, minecraft:jungle, "
                    "minecraft:plains, minecraft:savanna, minecraft:snow, "
                    f"minecraft:swamp, minecraft:taiga, not {given!r} -- the game "
                    "reads a type it lacks as plains, and says nothing")

    def test_a_type_that_is_no_text_is_refused(self):
        for given in (None, 3, ("snow",)):
            with self.subTest(given=given):
                error = raised(lambda: Occupant.villager(given))
                self.assertIs(type(error), TypeError)
                self.assertIn("a villager's type is named by its id", str(error))

    def test_no_occupant_is_made_bare(self):
        error = raised(lambda: Occupant())
        self.assertIs(type(error), TypeError)
        self.assertIn("Occupant.villager", str(error))

    def test_a_villager_is_stored_only_where_its_template_was_read(self):
        for version in (5023, 4903):
            with self.subTest(version=version):
                error = raised(lambda: Occupant.villager().nbt(
                    version, cell=CELL, facts=FACTS))
                self.assertIsInstance(error, NBTError)
                self.assertTrue(str(error).startswith(
                    f"a villager cannot be stored at DataVersion {version}: "), str(error))

    def test_only_a_minecart_stands_on_a_rail(self):
        for occupant in (Occupant.villager(), Occupant.painting("kebab", on="south"),
                         Occupant.item_frame(on="down")):
            with self.subTest(kind=occupant.kind):
                for call in (lambda: occupant.placement(CELL, on_rail=True),
                             lambda: occupant.nbt(NEWEST, cell=CELL, on_rail=True,
                                                  facts=FACTS)):
                    error = raised(call)
                    self.assertIs(type(error), NBTError)
                    self.assertEqual(str(error), "only a minecart stands on a rail: "
                                                 "on_rail= is for a minecart, not "
                                                 f"{contents.noun(occupant.kind)}")
                self.assertEqual(occupant.placement(CELL, on_rail=False),
                                 occupant.placement(CELL))

    def test_on_rail_is_a_bool(self):
        for given in (1, None, "yes"):
            with self.subTest(given=given):
                error = raised(lambda: Occupant.minecart().placement(CELL, on_rail=given))
                self.assertIs(type(error), TypeError)
                self.assertEqual(str(error), f"on_rail is True or False, not {given!r}")


class ProfessionTests(unittest.TestCase):
    def test_thirteen_job_sites_in_the_games_order(self):
        self.assertEqual(dict(JOB_SITES), {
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
        self.assertEqual(list(JOB_SITES), ["armorer", "butcher", "cartographer",
                                           "cleric", "farmer", "fisherman",
                                           "fletcher", "leatherworker", "librarian",
                                           "mason", "shepherd", "toolsmith",
                                           "weaponsmith"])
        self.assertEqual(len(set(JOB_SITES.values())), 13)

    def test_every_job_site_is_a_block_the_game_has(self):
        for word, block in JOB_SITES.items():
            with self.subTest(word=word):
                self.assertIsNotNone(block_registry.properties_of(block))

    def test_the_professions_are_none_and_the_thirteen(self):
        self.assertEqual(PROFESSIONS, ("none", *JOB_SITES))
        self.assertEqual(len(PROFESSIONS), 14)
        self.assertNotIn("nitwit", PROFESSIONS)

    def test_a_profession_id_joins_the_games_namespace_to_its_word(self):
        for word in PROFESSIONS:
            with self.subTest(word=word):
                self.assertEqual(profession_id(word), "minecraft" + ":" + word)

    def test_a_word_that_is_no_profession_is_refused(self):
        for given in ("nitwit", "Librarian", "minecraft" + ":librarian", "", "priest"):
            with self.subTest(given=given):
                error = raised(lambda: profession_id(given))
                self.assertIs(type(error), NBTError)
                self.assertEqual(str(error), "a profession is named by its word, one of "
                                             + ", ".join(PROFESSIONS) + f", not {given!r}")
        error = raised(lambda: profession_id(None))
        self.assertIs(type(error), TypeError)

    def test_the_villager_is_written_through_profession_id(self):
        data = Occupant.villager().intent()["VillagerData"]
        self.assertEqual(str(data["profession"]), profession_id("none"))
        self.assertEqual(int(data["level"]), 1)


class RenderTests(unittest.TestCase):
    def test_the_villager_is_the_template_placed_with_its_intent(self):
        for whole in sorted(VILLAGER_KINDS):
            with self.subTest(type=whole):
                found = villager_tag(whole)
                expected = parse_snbt(TEMPLATE)
                expected.update(Occupant.villager(whole).placement(CELL, uuid=VILLAGER_UUID))
                expected.update(Occupant.villager(whole).intent())
                self.assertEqual(to_snbt(found), to_snbt(expected))
                self.assertEqual(to_snbt(found["Pos"]), "[3.5d,64.0d,-4.5d]")
                self.assertEqual(to_snbt(found["Rotation"]), "[0.0f,0.0f]")
                self.assertEqual(to_snbt(found["CanPickUpLoot"]), "1b")
                self.assertEqual(str(found["VillagerData"]["type"]), whole)

    def test_the_snow_villager_is_what_the_game_saved(self):
        self.assertEqual(to_snbt(villager_tag("snow")), SAVED["villager.snow"])

    def test_the_placement_is_the_cells_floor_looking_south(self):
        self.assertEqual(to_snbt(Occupant.villager().placement((-2, 70, 9), uuid=(1, 2, 3, 4))),
                         "{Pos:[-1.5d,70.0d,9.5d],Rotation:[0.0f,0.0f],UUID:[I;1,2,3,4]}")
        self.assertEqual(sorted(Occupant.villager().placement((0, 0, 0), uuid=(1, 2, 3, 4))),
                         sorted(contents._PLACEMENT[VILLAGER]))


class RailTests(unittest.TestCase):
    """A cart on a rail beside one on its floor: a sixteenth up and off the
    ground, and nothing else of it moved."""

    def test_on_a_rail_beside_off_it(self):
        for kind in ("plain", "chest", "hopper"):
            cart = Occupant.minecart(kind)
            with self.subTest(kind=kind):
                floor = cart.placement(CELL, uuid=CART_UUID)
                rail = cart.placement(CELL, uuid=CART_UUID, on_rail=True)
                self.assertEqual(to_snbt(floor), "{OnGround:1b,Pos:[3.5d,64.0d,-4.5d],"
                                                 "UUID:[I;5,6,7,8]}")
                self.assertEqual(to_snbt(rail), "{OnGround:0b,Pos:[3.5d,64.0625d,-4.5d],"
                                                "UUID:[I;5,6,7,8]}")
                off = cart.nbt(NEWEST, cell=CELL, uuid=CART_UUID)
                on = cart.nbt(NEWEST, cell=CELL, uuid=CART_UUID, on_rail=True)
                self.assertEqual(sorted(off), sorted(on))
                self.assertEqual([key for key in off if to_snbt(off[key]) != to_snbt(on[key])],
                                 ["OnGround", "Pos"])
                self.assertEqual(cart.canonical(), Occupant.minecart(kind).canonical())

    def test_on_a_rail_is_what_the_game_saved(self):
        self.assertEqual(to_snbt(Occupant.minecart().nbt(
            NEWEST, cell=CELL, uuid=CART_UUID, on_rail=True)), SAVED["cart.on_rail"])
        self.assertEqual(to_snbt(Occupant.minecart("chest").nbt(
            NEWEST, cell=CELL, uuid=CART_UUID, on_rail=True)), SAVED["cart.on_rail_chest"])

    def test_a_cart_on_a_rail_reads_back_as_the_cart(self):
        for kind in ("plain", "chest"):
            cart = Occupant.minecart(kind)
            with self.subTest(kind=kind):
                placed = Occupant.read(cart.nbt(NEWEST, cell=CELL, uuid=CART_UUID,
                                                on_rail=True), NEWEST)
                self.assertEqual(placed, (cart, CELL, CART_UUID))

    def test_a_raw_cart_keeps_what_it_stored(self):
        stored = parse_snbt(SAVED["cart.on_rail"])
        stored["Bogus"] = TagIntArray([1])
        raw = Occupant.read(stored, NEWEST).occupant
        self.assertTrue(raw.raw)
        self.assertEqual(to_snbt(raw.nbt(NEWEST, cell=CELL, on_rail=True)),
                         to_snbt(raw.nbt(NEWEST, cell=CELL)))


class ReadTests(unittest.TestCase):
    """A villager read back is the villager written, whatever the game has
    moved of it; what it is not is raw."""

    def read(self, tag, version=NEWEST):
        return Occupant.read(tag, version, facts=FACTS)

    def test_the_villager_written_reads_back(self):
        for whole in sorted(VILLAGER_KINDS):
            with self.subTest(type=whole):
                self.assertEqual(self.read(villager_tag(whole)),
                                 (Occupant.villager(whole), CELL, VILLAGER_UUID))

    def test_one_employed_traded_with_and_turned_reads_as_written(self):
        tag = villager_tag("taiga")
        played = parse_snbt(
            '{VillagerData:{level:2,profession:"' + profession_id("librarian")
            + '",type:"minecraft:taiga"},Xp:12,LastRestock:24000L,RestocksToday:1,'
            'LastGossipDecay:12000L,Gossips:[{Target:[I;1,2,3,4],Type:"trading",'
            'Value:2}],Offers:{Recipes:[{buy:{count:24,id:"minecraft:paper"},'
            'sell:{count:1,id:"minecraft:emerald"},uses:3,maxUses:16,xp:2}]},'
            'Brain:{memories:{"minecraft:job_site":{value:{dimension:'
            '"minecraft:overworld",pos:[I;3,64,-4]}}}},Inventory:[{count:3,'
            'id:"minecraft:bread"}],FoodLevel:4b,Health:17.5f,HurtTime:3s,'
            'Rotation:[123.5f,-14.0f],Pos:[3.91d,64.0d,-4.07d],'
            'Motion:[0.01d,-0.08d,0.0d],OnGround:1b,'
            'last_hurt_by_player_memory_time:20,ticks_since_last_hurt_by_mob:40}')
        tag.update(played)
        self.assertEqual(self.read(tag),
                         (Occupant.villager("taiga"), CELL, VILLAGER_UUID))

    def test_the_cell_is_the_floor_of_where_it_stands(self):
        tag = villager_tag()
        tag.update(parse_snbt("{Pos:[4.2d,65.0d,-4.5d]}"))
        self.assertEqual(self.read(tag).cell, (4, 65, -5))
        self.assertEqual(self.read(tag).occupant, Occupant.villager())

    def test_a_zombie_villager_is_not_one(self):
        tag = villager_tag()
        tag["id"] = parse_snbt('{id:"minecraft:zombie_villager"}')["id"]
        placed = self.read(tag)
        self.assertTrue(placed.occupant.raw)
        self.assertEqual(placed.occupant.kind, "minecraft:zombie_villager")
        self.assertNotEqual(placed.occupant, Occupant.villager())
        self.assertIsNone(placed.occupant.villager_type)

    def test_what_no_villager_written_holds_reads_raw(self):
        changes = {
            "a type the game does not give": '{VillagerData:{level:1,profession:"'
                                             + profession_id("none")
                                             + '",type:"minecraft:nowhere"}}',
            "no VillagerData": None,
            "picks nothing up": "{CanPickUpLoot:0b}",
            "a mind of its own switched off": "{NoAI:1b}",
            "a name": '{CustomName:"Bob"}',
            "a type that is no text": "{VillagerData:{type:3}}",
        }
        for why, text in changes.items():
            with self.subTest(why=why):
                tag = villager_tag()
                if text is None:
                    del tag["VillagerData"]
                else:
                    tag.update(parse_snbt(text))
                placed = self.read(tag)
                self.assertTrue(placed.occupant.raw)
                self.assertNotEqual(placed.occupant, Occupant.villager())

    def test_a_baby_or_a_dying_villager_is_another(self):
        """Age and health are play only as far as the game moves the
        villager written: one bred from (Age past 0), hurt or healed reads
        as written, while a baby, a dying one, or one whose age or health
        is stored in a type the game never saves it in reads raw."""
        same = {"bred from": "{Age:6000}", "hurt": "{Health:0.5f}",
                "healed past full": "{Health:20.0f,DeathTime:0s}"}
        for why, text in same.items():
            with self.subTest(why=why):
                tag = villager_tag()
                tag.update(parse_snbt(text))
                self.assertEqual(self.read(tag).occupant, Occupant.villager())
        other = {"a baby": "{Age:-24000}", "dead": "{Health:0.0f}",
                 "dying": "{DeathTime:5s}", "below nothing": "{Health:-1.0f}",
                 "an age that is no int": "{Age:0s}",
                 "a death time that is no short": "{DeathTime:0}",
                 "a health that is no float": "{Health:20.0d}"}
        for why, text in other.items():
            with self.subTest(why=why):
                tag = villager_tag()
                tag.update(parse_snbt(text))
                placed = self.read(tag)
                self.assertTrue(placed.occupant.raw)
                self.assertNotEqual(placed.occupant, Occupant.villager())

    def test_one_at_another_data_version_reads_raw(self):
        placed = self.read(villager_tag(), 5023)
        self.assertTrue(placed.occupant.raw)

    def test_before_the_template_is_vendored_it_reads_raw_without_one(self):
        """With no template at its DataVersion -- the generated table
        before the probe vendors the villager -- nothing can be held to the
        game's own villager, and it reads raw, never refused."""
        class Bare(_Facts):
            def entity_empty(self, kind, data_version):
                return None if kind == VILLAGER else contents_facts.entity_empty(
                    kind, data_version)
        placed = Occupant.read(villager_tag(), NEWEST, facts=Bare())
        self.assertTrue(placed.occupant.raw)
        self.assertEqual(placed.cell, CELL)

    def test_a_raw_villager_is_stored_as_it_was_read(self):
        tag = villager_tag()
        tag["NoAI"] = parse_snbt("{NoAI:1b}")["NoAI"]
        raw = self.read(tag).occupant
        again = raw.nbt(NEWEST, cell=CELL, uuid=VILLAGER_UUID)
        self.assertEqual(to_snbt(again), to_snbt(tag))
        self.assertIsInstance(again, TagCompound)

    def test_the_play_keys_are_ones_the_game_saves(self):
        """Every key of a villager's play is one a class of it saves, read
        off the 26.4 jar, and none is what the value writes as intent."""
        self.assertEqual(list(contents._VILLAGER_PLAY), sorted(contents._VILLAGER_PLAY))
        self.assertFalse(set(contents._VILLAGER_PLAY) & {"CanPickUpLoot", "id", "UUID",
                                                         "VillagerDataFinalized",
                                                         "LeftHanded", "NoAI",
                                                         "PersistenceRequired"})
        self.assertLessEqual({"Offers", "Brain", "Xp", "Gossips", "Inventory", "Health",
                              "Pos", "Rotation", "VillagerData"},
                             set(contents._VILLAGER_PLAY))


class ItemsHeldTests(unittest.TestCase):
    def test_a_villager_holds_nothing_a_value_lays(self):
        made = Occupant.villager()
        self.assertEqual(made.count("minecraft:bread"), 0)
        self.assertEqual(made.items, ())
        self.assertNotEqual(made, Occupant.minecart("chest", [Stack("bread")]))


if __name__ == "__main__":
    unittest.main()
