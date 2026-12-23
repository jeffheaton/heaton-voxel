"""The chicken, the cow and the sheep as occupants, and the ids they carry.

``Occupant.chicken(age, lays_in, variant)``, ``Occupant.cow(age,
variant)`` and ``Occupant.sheep(color, sheared, age)`` stand in their cell
beside the villager, the kinds of ``contents.LIVESTOCK``. Each writes all
it holds -- its ``Age``, a chicken's ``EggLayTime``, a chicken's and a
cow's ``variant``, a sheep's ``Color`` and ``Sheared``, and the
``CanPickUpLoot:0b`` the game makes each with -- so the one written is the
one loaded: ``Chicken.<init>`` draws ``EggLayTime`` at random, and a
chicken stored with none saves another each time (javap, 26.4.1).
``summon()`` is the SNBT a scenario's ``Spawn`` or a seeded ``--then
spawn`` makes one from, its id and intent and no place. The ids a machine
names -- the three animals and the items they make or are worked with --
are ``machines/stock.py``'s alone (``tests/test_block_ids.py`` holds that).

The game's answers are not read here: until the contents probe vendors
the three kinds (``fixtures/contents.json``, through the corpus of
``fixtures/contents_cases.py``), every read-back below goes through a
stand-in template (:data:`TEMPLATES`), the one a development run of the
probe read, which the generated table must hold once it holds one; the
vendored answers are the runs' segment's to pin. So no test here reads
the fixture. Nothing here starts the game.
"""

from __future__ import annotations

import copy
import inspect
import pickle
import sys
import unittest

from fixtures import contents_cases
from heaton_voxel.craft import contents, contents_facts, item_registry
from heaton_voxel.craft.build.machines import stock
from heaton_voxel.craft.build.machines.scenario import Spawn
from heaton_voxel.craft.contents import (
    ANIMAL_VARIANTS,
    ENTITY_KINDS,
    FIREWORK_COLORS,
    LIVESTOCK,
    SHEEP_COLORS,
    Occupant,
)
from heaton_voxel.nbt import NBTError, TagByte, TagCompound, TagInt, TagString
from heaton_voxel.snbt import parse_snbt, to_snbt

NEWEST = 5141
CHICKEN, COW, SHEEP = LIVESTOCK

#: The cell and placeholder ``UUID`` the corpus's animal cases stand at.
CELL = (3, 64, -5)
UUID = (17, 18, 19, 20)

#: Each kind's empty entity at 26.4.1, less its placement and all its kind
#: always writes, as the game's test server saved it in a development run
#: of 2026-12-23 (the group's G-D1, ``python tools/probe_contents.py
#: --version 26.4.1 --version 26.4 --version 26.3 --version 26.2 --check``,
#: whose gates all held, and a scratch read of the same sweep's templates
#: through ``probe_contents.entity_templates``), every case of a kind
#: alike: a chicken's and a cow's ``sound_variant`` the classic, a sheep
#: holding none.
_MOB = ('{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},'
        'DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:%s,HurtTime:0s,'
        'InLove:0,Invulnerable:0b,%sLeftHanded:0b,Motion:[0.0d,0.0d,0.0d],'
        'OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],'
        'current_impulse_context_reset_grace_time:0,fall_distance:0.0d,'
        'id:"%s"%s}')
_CLASSIC = ',sound_variant:"minecraft:classic"'
TEMPLATES = {
    CHICKEN: _MOB % ("4.0f", "IsChickenJockey:0b,", CHICKEN, _CLASSIC),
    COW: _MOB % ("10.0f", "", COW, _CLASSIC),
    SHEEP: _MOB % ("8.0f", "", SHEEP, ""),
}


class _Facts:
    """The generated contents table, answering an animal's template at the
    newest DataVersion with :data:`TEMPLATES` where it holds none yet."""

    def __getattr__(self, name):
        return getattr(contents_facts, name)

    @property
    def ENTITY_VERSIONS(self):  # noqa: N802 -- the table's own name
        return tuple(sorted({*contents_facts.ENTITY_VERSIONS, NEWEST}))

    def entity_empty(self, kind, data_version):
        found = contents_facts.entity_empty(kind, data_version)
        if found is None and kind in TEMPLATES and data_version == NEWEST:
            return parse_snbt(TEMPLATES[kind])
        return found


FACTS = _Facts()


def written(occupant, cell=CELL, uuid=UUID):
    """``occupant`` as it is stored at ``cell``, through the stand-in."""
    return occupant.nbt(NEWEST, cell=cell, uuid=uuid, facts=FACTS)


def read(tag, version=NEWEST):
    return Occupant.read(tag, version, facts=FACTS)


def raised(call):
    try:
        call()
    except Exception as error:  # noqa: BLE001 -- the refusal is the answer
        return error
    raise AssertionError("nothing was refused")


class TemplateTests(unittest.TestCase):
    def test_the_templates_are_the_development_runs(self):
        """Once the contents probe has vendored the three kinds, the
        generated table's templates are the ones the development run read,
        which every rendering here reads until then."""
        for kind in LIVESTOCK:
            with self.subTest(kind=kind):
                found = contents_facts.entity_empty(kind, NEWEST)
                if found is not None:
                    self.assertEqual(to_snbt(found), TEMPLATES[kind])
                self.assertEqual(to_snbt(FACTS.entity_empty(kind, NEWEST)),
                                 TEMPLATES[kind])
                self.assertIsNone(FACTS.entity_empty(kind, 5136))

    def test_a_template_holds_no_key_placement_or_intent_writes(self):
        for kind in LIVESTOCK:
            template = parse_snbt(TEMPLATES[kind])
            for key in (*contents._PLACEMENT[kind], *contents._ALWAYS_INTENT[kind]):
                self.assertNotIn(key, template)


class KindTests(unittest.TestCase):
    def test_the_three_are_entity_kinds_the_game_saves(self):
        self.assertEqual(LIVESTOCK, ("minecraft:chicken", "minecraft:cow",
                                     "minecraft:sheep"))
        self.assertLessEqual(set(LIVESTOCK), set(ENTITY_KINDS))
        self.assertEqual(list(ENTITY_KINDS), sorted(ENTITY_KINDS))
        self.assertLessEqual(set(LIVESTOCK), item_registry.ENTITY_IDS
                             - item_registry.UNSAVED_ENTITIES)

    def test_each_kind_has_its_tables(self):
        self.assertEqual(contents._ALWAYS_INTENT[CHICKEN],
                         ("Age", "CanPickUpLoot", "EggLayTime", "variant"))
        self.assertEqual(contents._ALWAYS_INTENT[COW], ("Age", "CanPickUpLoot", "variant"))
        self.assertEqual(contents._ALWAYS_INTENT[SHEEP],
                         ("Age", "CanPickUpLoot", "Color", "Sheared"))
        for kind in LIVESTOCK:
            with self.subTest(kind=kind):
                self.assertEqual(contents._PLACEMENT[kind], ("Pos", "Rotation", "UUID"))
                for key in contents._ALWAYS_INTENT[kind]:
                    self.assertIn(key, contents._ENTITY_INTENT)

    def test_the_variants_and_the_colors(self):
        self.assertEqual([whole.partition(":")[2] for whole in ANIMAL_VARIANTS],
                         ["cold", "temperate", "warm"])
        self.assertEqual(SHEEP_COLORS, tuple(FIREWORK_COLORS))
        self.assertEqual(len(SHEEP_COLORS), 16)
        self.assertEqual(SHEEP_COLORS[0], "white")
        self.assertEqual(SHEEP_COLORS[14], "red")
        self.assertEqual(SHEEP_COLORS[15], "black")

    def test_the_stock_ids_are_the_kinds_and_items_the_game_has(self):
        self.assertEqual((stock.HEN, stock.COW, stock.SHEEP), LIVESTOCK)
        for name in ("EGG", "COOKED_CHICKEN", "FEATHER", "BEEF", "LEATHER", "WOOL",
                     "SHEARS"):
            with self.subTest(name=name):
                self.assertIn(getattr(stock, name), item_registry.ITEM_IDS)
                self.assertIn(name, stock.__all__)
        self.assertEqual(stock.WOOL.partition(":")[2], "white_wool")
        self.assertEqual(stock.SHEARS.partition(":")[2], "shears")
        self.assertEqual(list(stock.__all__), sorted(stock.__all__))


class IntentTests(unittest.TestCase):
    def test_a_chicken_writes_all_it_holds(self):
        self.assertEqual(
            to_snbt(Occupant.chicken().intent()),
            '{Age:0,CanPickUpLoot:0b,EggLayTime:6000,variant:"' + ANIMAL_VARIANTS[1] + '"}')
        made = Occupant.chicken(age=-24000, lays_in=11999, variant="cold")
        self.assertEqual(
            to_snbt(made.intent()),
            '{Age:-24000,CanPickUpLoot:0b,EggLayTime:11999,variant:"'
            + ANIMAL_VARIANTS[0] + '"}')
        self.assertEqual(made.canonical(), to_snbt(made.intent()))

    def test_a_chicken_always_writes_its_wait_to_lay(self):
        """The game draws a chicken's EggLayTime as it makes one and takes a
        stored one only where it is present, so every chicken writes one,
        whatever else it is, and never at the game's own draw by default
        alone: the default is the least wait the game draws."""
        for age in (0, -24000, -1, 6000):
            for lays_in in (1, 6000, 11999, 2 ** 31 - 1):
                for variant in ANIMAL_VARIANTS:
                    with self.subTest(age=age, lays_in=lays_in, variant=variant):
                        made = Occupant.chicken(age=age, lays_in=lays_in, variant=variant)
                        self.assertEqual(made.intent()["EggLayTime"], TagInt(lays_in))
                        self.assertIsInstance(made.intent()["EggLayTime"], TagInt)
                        self.assertIn("EggLayTime", parse_snbt(made.summon()))
        self.assertEqual(int(Occupant.chicken().intent()["EggLayTime"]),
                         contents._LAY_DRAW[0])
        self.assertIn("nextInt(6000) + 6000", contents.__doc__)
        self.assertIn("Chicken.<init>", contents.__doc__)

    def test_a_cow_and_a_sheep_write_all_they_hold(self):
        self.assertEqual(to_snbt(Occupant.cow(variant="warm").intent()),
                         '{Age:0,CanPickUpLoot:0b,variant:"' + ANIMAL_VARIANTS[2] + '"}')
        self.assertNotIn("EggLayTime", Occupant.cow().intent())
        self.assertEqual(to_snbt(Occupant.sheep().intent()),
                         "{Age:0,CanPickUpLoot:0b,Color:0b,Sheared:0b}")
        self.assertEqual(to_snbt(Occupant.sheep("red", sheared=True, age=-24000).intent()),
                         "{Age:-24000,CanPickUpLoot:0b,Color:14b,Sheared:1b}")
        for index, color in enumerate(SHEEP_COLORS):
            with self.subTest(color=color):
                self.assertEqual(Occupant.sheep(color).intent()["Color"], TagByte(index))

    def test_the_intent_is_the_kinds_always_written_keys(self):
        """Every animal's intent is exactly what its kind always writes,
        each of its tag type, so every animal case is an empty case of its
        kind, its template read less those keys."""
        made = (Occupant.chicken(), Occupant.chicken(age=-5, lays_in=7, variant="warm"),
                Occupant.cow(), Occupant.cow(age=-24000, variant="cold"),
                Occupant.sheep(), Occupant.sheep("black", sheared=True, age=12))
        for occupant in made:
            with self.subTest(occupant=occupant):
                self.assertEqual(tuple(occupant.intent()),
                                 contents._ALWAYS_INTENT[occupant.kind])
                for key, tag in occupant.intent().items():
                    self.assertIsInstance(tag, contents._ENTITY_INTENT[key])

    def test_what_each_holds(self):
        hen = Occupant.chicken(age=-3, lays_in=40, variant="cold")
        self.assertEqual((hen.kind, hen.age, hen.lays_in, hen.animal_variant, hen.color,
                          hen.sheared), (CHICKEN, -3, 40, ANIMAL_VARIANTS[0], None, None))
        ewe = Occupant.sheep("lime", sheared=True)
        self.assertEqual((ewe.kind, ewe.age, ewe.lays_in, ewe.animal_variant, ewe.color,
                          ewe.sheared), (SHEEP, 0, None, None, "lime", True))
        cow = Occupant.cow()
        self.assertEqual((cow.age, cow.lays_in, cow.animal_variant), (0, None, ANIMAL_VARIANTS[1]))
        for occupant in (hen, ewe, cow):
            with self.subTest(kind=occupant.kind):
                self.assertFalse(occupant.hangs)
                self.assertIsNone(occupant.on)
                self.assertIsNone(occupant.facing)
                self.assertIsNone(occupant.variant, "a painting's alone")
                self.assertIsNone(occupant.villager_type)
                self.assertIsNone(occupant.signal())
                self.assertEqual(occupant.count(), 0)
                self.assertEqual(occupant.items, ())
                self.assertFalse(occupant.raw)
                self.assertIs(occupant.with_on(None), occupant)
        villager = Occupant.villager()
        self.assertEqual((villager.age, villager.color, villager.animal_variant),
                         (None, None, None))

    def test_equal_by_what_they_hold(self):
        self.assertEqual(Occupant.chicken(), Occupant.chicken(variant=ANIMAL_VARIANTS[1]))
        self.assertNotEqual(Occupant.chicken(), Occupant.chicken(lays_in=6001))
        self.assertNotEqual(Occupant.cow(), Occupant.cow(age=-24000))
        self.assertNotEqual(Occupant.sheep(), Occupant.sheep(sheared=True))
        self.assertNotEqual(Occupant.chicken(), Occupant.cow())
        self.assertEqual(hash(Occupant.sheep("red")), hash(Occupant.sheep("red")))
        for occupant in (Occupant.chicken(age=-9, lays_in=3, variant="warm"),
                         Occupant.cow(variant="cold"),
                         Occupant.sheep("pink", sheared=True, age=-2)):
            with self.subTest(occupant=occupant):
                self.assertEqual(pickle.loads(pickle.dumps(occupant)), occupant)
                self.assertIs(copy.copy(occupant), occupant)
                self.assertIs(copy.deepcopy(occupant), occupant)
                self.assertEqual(eval(repr(occupant), {"Occupant": Occupant}), occupant)

    def test_said_in_words(self):
        self.assertEqual(repr(Occupant.chicken()), "Occupant.chicken()")
        self.assertEqual(repr(Occupant.sheep()), "Occupant.sheep('white')")
        self.assertEqual(Occupant.chicken().describe(),
                         f"chicken of variant {ANIMAL_VARIANTS[1]}, grown, laying in "
                         f"6000 ticks")
        self.assertEqual(Occupant.cow(age=-24000, variant="warm").describe(),
                         f"cow of variant {ANIMAL_VARIANTS[2]}, a baby 24000 ticks "
                         f"from grown")
        self.assertEqual(Occupant.sheep("red", sheared=True).describe(),
                         "sheep of color red, grown, shorn")
        self.assertEqual(Occupant.sheep(age=300).describe(),
                         "sheep of color white, grown, 300 ticks from breeding again")


class SummonTests(unittest.TestCase):
    def test_each_kind_summons_as_its_id_and_intent(self):
        self.assertEqual(Occupant.chicken().summon(),
                         '{Age:0,CanPickUpLoot:0b,EggLayTime:6000,id:"' + CHICKEN
                         + '",variant:"' + ANIMAL_VARIANTS[1] + '"}')
        self.assertEqual(Occupant.cow(age=-24000).summon(),
                         '{Age:-24000,CanPickUpLoot:0b,id:"' + COW + '",variant:"'
                         + ANIMAL_VARIANTS[1] + '"}')
        self.assertEqual(Occupant.sheep("blue", sheared=True).summon(),
                         '{Age:0,CanPickUpLoot:0b,Color:11b,Sheared:1b,id:"' + SHEEP
                         + '"}')

    def test_a_summon_holds_no_place(self):
        for occupant in (Occupant.chicken(), Occupant.cow(), Occupant.sheep(),
                         Occupant.villager()):
            with self.subTest(kind=occupant.kind):
                tag = parse_snbt(occupant.summon())
                for key in contents._PLACEMENT[occupant.kind]:
                    self.assertNotIn(key, tag)
                self.assertEqual(str(tag["id"]), occupant.kind)
                rest = TagCompound((key, value) for key, value in tag.items()
                                   if key != "id")
                self.assertEqual(to_snbt(rest), occupant.canonical())

    def test_a_spawn_takes_a_summon_as_given(self):
        for occupant in (Occupant.chicken(age=-24000), Occupant.cow(variant="cold"),
                         Occupant.sheep("gray")):
            with self.subTest(kind=occupant.kind):
                step = Spawn("animal", (1, 1, 1), occupant.summon(), free_will=False)
                self.assertEqual(step.nbt, occupant.summon())

    def test_what_is_never_summoned(self):
        from heaton_voxel.craft.contents import Stack
        frame = raised(lambda: Occupant.item_frame(Stack("stick"), on="up").summon())
        self.assertIsInstance(frame, NBTError)
        self.assertIn("hangs by its placement", str(frame))
        painting = raised(lambda: Occupant.painting("kebab", on="north").summon())
        self.assertIsInstance(painting, NBTError)
        tag = written(Occupant.chicken())
        tag["NoAI"] = TagByte(1)
        raw = read(tag).occupant
        self.assertTrue(raw.raw)
        self.assertIsInstance(raised(raw.summon), NBTError)


class RefusalTests(unittest.TestCase):
    def test_refused_before_anything_is_written(self):
        cases = {
            "an age that is no int": (lambda: Occupant.chicken(age=1.5), TypeError),
            "an age that is a flag": (lambda: Occupant.cow(age=True), TypeError),
            "an age past 32 bits": (lambda: Occupant.sheep(age=2 ** 31), NBTError),
            "an age below 32 bits": (lambda: Occupant.cow(age=-2 ** 31 - 1), NBTError),
            "a wait that is no int": (lambda: Occupant.chicken(lays_in="6000"), TypeError),
            "a wait that is a flag": (lambda: Occupant.chicken(lays_in=True), TypeError),
            "a wait of none": (lambda: Occupant.chicken(lays_in=0), NBTError),
            "a wait below none": (lambda: Occupant.chicken(lays_in=-1), NBTError),
            "a wait past 32 bits": (lambda: Occupant.chicken(lays_in=2 ** 31), NBTError),
            "a variant the game lacks": (lambda: Occupant.chicken(variant="hot"), NBTError),
            "a cow's variant the game lacks": (lambda: Occupant.cow(variant="brown"),
                                               NBTError),
            "a variant of another namespace": (lambda: Occupant.cow(variant="mod:warm"),
                                               NBTError),
            "a variant that is no text": (lambda: Occupant.chicken(variant=1), TypeError),
            "a color the dyes lack": (lambda: Occupant.sheep("silver"), NBTError),
            "a color as an id": (lambda: Occupant.sheep("minecraft:white"), NBTError),
            "a color that is no text": (lambda: Occupant.sheep(0), TypeError),
            "shorn that is no flag": (lambda: Occupant.sheep(sheared=1), TypeError),
        }
        for why, (call, kind) in cases.items():
            with self.subTest(why=why):
                self.assertIsInstance(raised(call), kind)
        said = str(raised(lambda: Occupant.chicken(lays_in=0)))
        self.assertIn("6000 to 11999", said)
        said = str(raised(lambda: Occupant.chicken(variant="hot")))
        for whole in ANIMAL_VARIANTS:
            self.assertIn(whole, said)
        self.assertIn("lime", str(raised(lambda: Occupant.sheep("silver"))))

    def test_an_animal_stands_in_its_cell(self):
        for occupant in (Occupant.chicken(), Occupant.cow(), Occupant.sheep()):
            with self.subTest(kind=occupant.kind):
                said = raised(lambda: occupant.with_on("north"))
                self.assertIsInstance(said, NBTError)
                self.assertIn("stands in its cell", str(said))
                self.assertIsInstance(raised(lambda: occupant.placement(CELL, on_rail=True)),
                                      NBTError)

    def test_written_only_where_an_entity_was_read(self):
        """Stored only at a DataVersion the game's test server was asked an
        entity at, through the table it is handed: never at 26.4's."""
        for occupant in (Occupant.chicken(), Occupant.cow(), Occupant.sheep()):
            with self.subTest(kind=occupant.kind):
                self.assertIsInstance(raised(lambda: occupant.nbt(5136, cell=CELL,
                                                                  facts=FACTS)),
                                      NBTError)

    def test_the_constructors_take_nothing_else(self):
        self.assertIsInstance(raised(lambda: Occupant.chicken(color="red")), TypeError)
        self.assertIsInstance(raised(lambda: Occupant.sheep(variant="warm")), TypeError)
        self.assertIsInstance(raised(lambda: Occupant.cow(lays_in=5)), TypeError)


class StoredTests(unittest.TestCase):
    """Written through the stand-in template, and read back."""

    def test_written_where_it_stands_looking_south(self):
        tag = written(Occupant.chicken())
        self.assertEqual(to_snbt(tag["Pos"]), "[3.5d,64.0d,-4.5d]")
        self.assertEqual(to_snbt(tag["Rotation"]), "[0.0f,0.0f]")
        self.assertEqual(to_snbt(tag["UUID"]), "[I;17,18,19,20]")
        self.assertEqual(str(tag["id"]), CHICKEN)
        self.assertEqual(int(tag["EggLayTime"]), 6000)
        self.assertEqual(str(tag["sound_variant"]).partition(":")[2], "classic")

    def test_each_reads_back_as_written(self):
        for occupant in (Occupant.chicken(), Occupant.chicken(age=-24000, lays_in=1,
                                                                variant="warm"),
                         Occupant.cow(variant="cold"), Occupant.cow(age=-24000),
                         *(Occupant.sheep(color) for color in SHEEP_COLORS),
                         Occupant.sheep(sheared=True), Occupant.sheep(age=-24000)):
            with self.subTest(occupant=occupant):
                self.assertEqual(read(written(occupant)), (occupant, CELL, UUID))

    def test_play_reads_as_the_animal_it_now_is(self):
        """What the game moves is never held to what was written: a chick
        grown older, a hen nearer laying, a ewe shorn, hurt, in love,
        moved in its cell, of the other sound -- each reads as the animal
        it now is, never raw."""
        tag = written(Occupant.chicken(age=-24000))
        tag.update(parse_snbt(
            '{Age:-23000,EggLayTime:5321,Health:2.5f,HurtTime:4s,InLove:300,'
            'Pos:[3.9d,64.0d,-4.2d],Rotation:[91.5f,-3.0f],Motion:[0.0d,-0.08d,0.0d],'
            'OnGround:1b,LeftHanded:1b,sound_variant:"' + contents._NAMESPACE
            + ':picky",Fire:-1s}'))
        self.assertEqual(read(tag), (Occupant.chicken(age=-23000, lays_in=5321), CELL, UUID))
        tag = written(Occupant.sheep("red"))
        tag.update(parse_snbt("{Sheared:1b,Age:6000}"))
        self.assertEqual(read(tag).occupant, Occupant.sheep("red", sheared=True, age=6000))
        tag = written(Occupant.cow())
        del tag["Age"]
        self.assertEqual(read(tag).occupant, Occupant.cow())

    def test_what_no_animal_written_holds_reads_raw(self):
        changes = {
            CHICKEN: {"a jockey": "{IsChickenJockey:1b}", "picks things up":
                      "{CanPickUpLoot:1b}", "a variant the game lacks":
                      '{variant:"' + contents._NAMESPACE + ':hot"}',
                      "a wait of none": "{EggLayTime:0}", "a wait that is no int":
                      "{EggLayTime:6000s}", "a mind switched off": "{NoAI:1b}",
                      "a name": '{CustomName:"Henrietta"}', "dead": "{Health:0.0f}",
                      "dying": "{DeathTime:3s}", "an age that is no int": "{Age:0s}"},
            COW: {"no variant": None, "a variant that is no text": "{variant:1b}"},
            SHEEP: {"a color past the dyes": "{Color:16b}", "a color below them":
                    "{Color:-1b}", "a color that is no byte": "{Color:3}",
                    "shorn twice": "{Sheared:2b}", "no color": None},
        }
        made = {CHICKEN: Occupant.chicken(), COW: Occupant.cow(), SHEEP: Occupant.sheep()}
        for kind, table in changes.items():
            for why, text in table.items():
                with self.subTest(kind=kind, why=why):
                    tag = written(made[kind])
                    if text is None:
                        del tag["variant" if kind == COW else "Color"]
                    else:
                        tag.update(parse_snbt(text))
                    placed = read(tag)
                    self.assertTrue(placed.occupant.raw)
                    self.assertEqual(placed.cell, CELL)

    def test_before_the_template_is_vendored_it_reads_raw(self):
        tag = written(Occupant.sheep())
        placed = Occupant.read(tag, NEWEST)
        if contents_facts.entity_empty(SHEEP, NEWEST) is None:
            self.assertTrue(placed.occupant.raw)

    def test_the_play_keys(self):
        play = contents._LIVESTOCK_PLAY
        self.assertEqual(list(play), sorted(play))
        self.assertFalse(set(play) & {"CanPickUpLoot", "id", "UUID", "variant", "Color",
                                      "IsChickenJockey", "NoAI", "PersistenceRequired"})
        self.assertLessEqual({"Age", "EggLayTime", "Sheared", "Health", "Fire", "InLove",
                              "LoveCause", "Pos", "Rotation", "Motion", "sound_variant"},
                             set(play))


class CorpusTests(unittest.TestCase):
    """The entity sweep's cases and witness for the three kinds, read off
    the corpus's builders alone."""

    def test_the_cases_listed(self):
        names = [case.name for case in contents_cases.ENTITY_CASES]
        self.assertEqual(len(names), len(set(names)))
        wanted = (
            [f"chicken.{word}" for word in ("cold", "temperate", "warm")]
            + ["chicken.baby", "chicken.laying"]
            + [f"cow.{word}" for word in ("cold", "temperate", "warm")] + ["cow.baby"]
            + [f"sheep.{color}" for color in SHEEP_COLORS] + ["sheep.shorn", "sheep.lamb"])
        found = [name for name in names if name.partition(".")[0] in
                 ("chicken", "cow", "sheep")]
        self.assertEqual(found, wanted)
        made = {case.name: case.make() for case in contents_cases.ENTITY_CASES}
        self.assertEqual(made["chicken.baby"], Occupant.chicken(age=-24000))
        self.assertEqual(made["chicken.laying"], Occupant.chicken(lays_in=11999))
        self.assertEqual(made["cow.baby"], Occupant.cow(age=-24000))
        self.assertEqual(made["sheep.shorn"], Occupant.sheep(sheared=True))
        self.assertEqual(made["sheep.lamb"], Occupant.sheep(age=-24000))
        for word in ("cold", "temperate", "warm"):
            self.assertEqual(made[f"chicken.{word}"], Occupant.chicken(variant=word))
            self.assertEqual(made[f"cow.{word}"], Occupant.cow(variant=word))
        for color in SHEEP_COLORS:
            self.assertEqual(made[f"sheep.{color}"], Occupant.sheep(color))

    def test_each_kind_has_an_empty_case_first_grown(self):
        """Every animal case writes its kind's always-written intent alone,
        so its kind's template is read off the first, a grown one."""
        first = {}
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            if occupant.kind not in LIVESTOCK:
                continue
            with self.subTest(case=case.name):
                self.assertEqual(tuple(occupant.intent()),
                                 contents._ALWAYS_INTENT[occupant.kind])
                self.assertEqual((case.cell, case.uuid, case.on_rail, case.laid),
                                 (CELL, UUID, False, None))
            first.setdefault(occupant.kind, occupant)
        self.assertEqual(set(first), set(LIVESTOCK))
        for occupant in first.values():
            self.assertEqual(occupant.age, 0)

    def test_the_cases_given_are_what_the_values_write(self):
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            if occupant.kind not in LIVESTOCK:
                continue
            with self.subTest(case=case.name):
                given = contents_cases.entity_given(case)
                for key, value in occupant.intent().items():
                    self.assertEqual(to_snbt(given[key]), to_snbt(value))
                self.assertEqual(to_snbt(given["Pos"]), "[3.5d,64.0d,-4.5d]")

    def test_the_one_witness(self):
        """A chicken stored with no variant, which the game sets as it loads
        it, the temperate, every run alike: its given text holds an
        EggLayTime, so nothing of its save is drawn at random, and it is the
        only animal witness -- none of EggLayTime, which the game draws."""
        animal = [witness for witness in contents_cases.WITNESSES
                  if any(kind in witness.given for kind in LIVESTOCK)]
        self.assertEqual([witness.name for witness in animal], ["w.chicken_variant"])
        witness = animal[0]
        self.assertEqual((witness.section, witness.block), ("entity", None))
        self.assertEqual(witness.effect, ("set", "variant", '"' + ANIMAL_VARIANTS[1] + '"'))
        given = parse_snbt(witness.given)
        self.assertNotIn("variant", given)
        self.assertEqual(str(given["id"]), CHICKEN)
        self.assertEqual(int(given["EggLayTime"]), 6000)
        self.assertEqual(int(given["Age"]), 0)
        self.assertEqual(int(given["CanPickUpLoot"]), 0)
        self.assertEqual(witness.given, to_snbt(given))
        expected = written(Occupant.chicken())
        del expected["variant"]
        for key in given:
            self.assertEqual(to_snbt(given[key]), to_snbt(expected[key]))
        self.assertFalse(any("EggLayTime" in str(witness.effect)
                             for witness in contents_cases.WITNESSES))

    def test_no_read_of_the_fixture_here(self):
        """This module never reads ``fixtures/contents.json``: the game's
        answers for the three kinds are the runs' to pin."""
        source = inspect.getsource(sys.modules[__name__])
        self.assertNotIn("read_" + "contents(", source)
        self.assertNotIn("contents" + ".json", source.replace(
            "``fixtures/contents" + ".json``", ""))


if __name__ == "__main__":
    unittest.main()
