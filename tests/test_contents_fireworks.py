"""What a firework rocket carries, as a contents value: :class:`Fireworks`
and :class:`Star`, and a :class:`Stack` of ``minecraft:firework_rocket``
carrying them.

Held here: the values -- what each takes, what each refuses before
anything is written, and the canonical text each writes, which is the form
the probe's rocket cases hand every game read (``fixtures/contents_cases.py``,
``ROCKET_CASES``); a stack's ``minecraft:fireworks`` component, written
only where it differs from the rocket item's own default; and the refusal,
at ``nbt``, of a stack whose component the contents table has not read.
What the games answered for those cases is ``fixtures/contents.json``'s,
which ``tests/test_contents.py`` and ``tests/test_probe_contents.py`` hold.
No game runs here.
"""

from __future__ import annotations

import copy
import pickle
import types
import unittest

from fixtures import contents_cases
from heaton_voxel.craft import contents_facts
from heaton_voxel.craft import contents
from heaton_voxel.craft.contents import (
    COMPONENTS,
    FIREWORK_COLORS,
    FIREWORK_FLIGHTS,
    FIREWORK_SHAPES,
    ROCKET_STARS,
    Contents,
    Fireworks,
    Occupant,
    Stack,
    Star,
)
from heaton_voxel.craft.errors import Refused
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt, to_snbt

ROCKET = "minecraft:firework_rocket"
FIREWORKS = "minecraft:fireworks"
NEWEST = max(contents_facts.PROBED_VERSIONS)


def stand_in(components):
    """A contents table holding the generated one's empties and
    ``components``: the shape of what the probe composes."""
    return types.SimpleNamespace(
        GAMES=contents_facts.GAMES, PROBED_VERSIONS=contents_facts.PROBED_VERSIONS,
        ENTITY_VERSIONS=getattr(contents_facts, "ENTITY_VERSIONS", ()),
        COMPONENTS=tuple(components), empty=contents_facts.empty,
        entity_empty=getattr(contents_facts, "entity_empty", None))


def rocket(fireworks=None, count=1):
    return Stack("firework_rocket", count, fireworks=fireworks)


class TableTests(unittest.TestCase):

    def test_the_component_is_written_beside_the_name_and_the_books(self):
        self.assertIn(FIREWORKS, COMPONENTS)
        self.assertIn(FIREWORKS, contents._STACK_COMPONENTS)
        self.assertEqual(list(COMPONENTS), sorted(COMPONENTS))

    def test_the_flights_shapes_and_star_cap_are_the_games(self):
        self.assertEqual(FIREWORK_FLIGHTS, (1, 2, 3))
        self.assertEqual(FIREWORK_SHAPES,
                         ("small_ball", "large_ball", "star", "creeper", "burst"))
        self.assertEqual(ROCKET_STARS, 256)

    def test_the_colors_are_the_sixteen_dyes_in_dye_order(self):
        """Read off the jars (``DyeColor.getFireworkColor`` in 26.2 and
        26.3, ``FireworkExplosion.DEFAULT_COLOR_TINTS`` in 26.4)."""
        self.assertEqual(list(FIREWORK_COLORS), [
            "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink",
            "gray", "light_gray", "cyan", "purple", "blue", "brown", "green",
            "red", "black"])
        self.assertEqual(FIREWORK_COLORS["white"], 15790320)
        self.assertEqual(FIREWORK_COLORS["red"], 11743532)
        self.assertEqual(FIREWORK_COLORS["black"], 1973019)
        self.assertEqual(len(set(FIREWORK_COLORS.values())), 16)
        with self.assertRaises(TypeError):
            FIREWORK_COLORS["white"] = 0

    def test_every_name_is_exported(self):
        for name in ("Fireworks", "Star", "FIREWORK_COLORS", "FIREWORK_FLIGHTS",
                     "FIREWORK_SHAPES", "ROCKET_STARS"):
            self.assertIn(name, contents.__all__)


class StarTests(unittest.TestCase):

    def test_a_color_is_a_dyes_name_or_its_rgb(self):
        by_name = Star("small_ball", ("red", "minecraft:blue"))
        by_rgb = Star("small_ball", [11743532, 2437522])
        self.assertEqual(by_name, by_rgb)
        self.assertEqual(hash(by_name), hash(by_rgb))
        self.assertEqual(by_name.colors, (11743532, 2437522))

    def test_the_canonical_text_leaves_each_default_out(self):
        self.assertEqual(Star("small_ball", ("red",)).canonical(),
                         '{colors:[11743532],shape:"small_ball"}')
        self.assertEqual(
            Star("star", ("yellow", "lime"), fade=("cyan",), trail=True,
                 twinkle=True).canonical(),
            '{colors:[14602026,4312372],fade_colors:[2651799],has_trail:1b,'
            'has_twinkle:1b,shape:"star"}')

    def test_colors_are_a_list_of_ints_never_an_int_array(self):
        """``Codec.INT.listOf()`` saves a list of ints: an int array given
        to the game came back a list at every game (the first G-D1 run)."""
        tag = Star("burst", ("orange",), fade=("white",))._tag()
        self.assertEqual(type(tag["colors"]).__name__, "TagList")
        self.assertEqual(type(tag["fade_colors"]).__name__, "TagList")

    def test_refused_before_anything_is_written(self):
        refusals = [
            (NBTError, lambda: Star("ball", ("red",)), "small_ball"),
            (TypeError, lambda: Star(3, ("red",)), "named"),
            (NBTError, lambda: Star("star", ()), "at least one color"),
            (NBTError, lambda: Star("star", ("crimson",)), "crimson"),
            (NBTError, lambda: Star("star", (0x123456,)), "none of them"),
            (TypeError, lambda: Star("star", "red"), "list or tuple"),
            (TypeError, lambda: Star("star", 11743532), "list or tuple"),
            (TypeError, lambda: Star("star", (True,)), "names or RGB ints"),
            (TypeError, lambda: Star("star", ("red",), fade="white"), "list or tuple"),
            (NBTError, lambda: Star("star", ("red",), fade=("teal",)), "teal"),
            (TypeError, lambda: Star("star", ("red",), trail=1), "True or False"),
            (TypeError, lambda: Star("star", ("red",), twinkle="yes"), "True or False"),
        ]
        for kind, make, words in refusals:
            with self.subTest(words=words):
                with self.assertRaises(kind) as caught:
                    make()
                self.assertIn(words, str(caught.exception))

    def test_it_is_immutable_and_pickles_through_its_constructor(self):
        star = Star("creeper", ("green",), fade=("black",), twinkle=True)
        with self.assertRaises(AttributeError):
            star.shape = "burst"
        self.assertIs(copy.deepcopy(star), star)
        self.assertEqual(pickle.loads(pickle.dumps(star)), star)
        self.assertEqual(eval(repr(star), {"Star": Star}), star)
        self.assertEqual(repr(star),
                         "Star('creeper', ('green',), fade=('black',), twinkle=True)")

    def test_it_says_itself_in_words(self):
        self.assertEqual(Star("large_ball", ("red", "blue"), fade=("white",),
                              trail=True, twinkle=True).describe(),
                         "a large_ball of red and blue fading to white, "
                         "with a trail and a twinkle")
        self.assertEqual(Star("small_ball", ("red",)).describe(), "a small_ball of red")

    def test_what_it_writes_reads_back_and_nothing_else_does(self):
        for star in (Star("small_ball", ("red",)),
                     Star("star", ("yellow", "lime"), fade=("cyan",), trail=True)):
            self.assertEqual(Star.read(star._tag()), star)
        for text in ('{colors:[I;11743532],shape:"star"}',
                     '{colors:[11743532],fade_colors:[],shape:"star"}',
                     '{colors:[11743532],fade_colors:7,shape:"star"}',
                     '{colors:[11743532],fade_colors:"red",shape:"star"}',
                     '{colors:[11743532],fade_colors:[I;1],shape:"star"}',
                     '{colors:[11743532],has_trail:0b,shape:"star"}',
                     '{colors:[11743532],shape:"star",odd:1b}',
                     '{shape:"star"}'):
            with self.subTest(text=text), self.assertRaises(NBTError):
                Star.read(parse_snbt(text))


class FireworksTests(unittest.TestCase):

    def test_the_default_is_flight_one_and_no_star(self):
        self.assertEqual(Fireworks(), Fireworks(1, ()))
        self.assertEqual(Fireworks().canonical(), "{flight_duration:1b}")
        self.assertEqual(repr(Fireworks(2)), "Fireworks(flight=2)")

    def test_the_canonical_text_is_the_codecs(self):
        fireworks = Fireworks(3, (Star("small_ball", ("white",)),
                                  Star("creeper", ("green",), twinkle=True)))
        self.assertEqual(
            fireworks.canonical(),
            '{explosions:[{colors:[15790320],shape:"small_ball"},'
            '{colors:[3887386],has_twinkle:1b,shape:"creeper"}],flight_duration:3b}')

    def test_a_flight_past_the_three_read_is_refused(self):
        for flight in (0, 4, 255, 256, -1):
            with self.subTest(flight=flight), self.assertRaises(NBTError) as caught:
                Fireworks(flight)
            self.assertIn("a rocket's flight is 1 to 3", str(caught.exception))
        for flight in (True, 2.0, "2"):
            with self.subTest(flight=flight), self.assertRaises(TypeError):
                Fireworks(flight)

    def test_257_stars_are_refused_and_256_are_not(self):
        star = Star("small_ball", ("red",))
        self.assertEqual(len(Fireworks(1, (star,) * ROCKET_STARS).stars), 256)
        with self.assertRaises(NBTError) as caught:
            Fireworks(1, (star,) * 257)
        self.assertIn("a rocket carries at most 256 stars", str(caught.exception))
        with self.assertRaises(TypeError):
            Fireworks(1, star)
        with self.assertRaises(TypeError):
            Fireworks(1, ("red",))

    def test_it_is_immutable_and_pickles_through_its_constructor(self):
        fireworks = Fireworks(2, (Star("burst", ("orange",), trail=True),))
        with self.assertRaises(AttributeError):
            fireworks.flight = 3
        self.assertEqual(pickle.loads(pickle.dumps(fireworks)), fireworks)
        self.assertEqual(eval(repr(fireworks), {"Fireworks": Fireworks, "Star": Star}),
                         fireworks)
        self.assertNotEqual(fireworks, Fireworks(2))
        self.assertEqual(len({fireworks, Fireworks(2, fireworks.stars)}), 1)

    def test_it_says_itself_in_words(self):
        self.assertEqual(Fireworks(2).describe(), "flight 2, no star")
        self.assertEqual(Fireworks(1, (Star("small_ball", ("red",)),)).describe(),
                         "flight 1, 1 star: a small_ball of red")

    def test_what_it_writes_reads_back_and_nothing_else_does(self):
        for fireworks in (Fireworks(), Fireworks(3),
                          Fireworks(2, (Star("star", ("red",), fade=("white",)),))):
            self.assertEqual(Fireworks.read(fireworks._tag()), fireworks)
        for text in ("{}", "{flight_duration:2}", "{explosions:[],flight_duration:1b}",
                     "{flight_duration:0b}", "{flight_duration:1b,odd:1b}"):
            with self.subTest(text=text), self.assertRaises(NBTError):
                Fireworks.read(parse_snbt(text))


class StackTests(unittest.TestCase):

    def test_a_rocket_carries_its_fireworks_as_a_component(self):
        fireworks = Fireworks(2, (Star("large_ball", ("purple",)),))
        stack = rocket(fireworks, 64)
        self.assertEqual(stack.fireworks, fireworks)
        self.assertEqual(stack, Stack(ROCKET, 64, components={FIREWORKS: fireworks}))
        self.assertEqual(
            stack.canonical(),
            '{components:{"minecraft:fireworks":{explosions:[{colors:[8073150],'
            'shape:"large_ball"}],flight_duration:2b}},count:64,'
            'id:"minecraft:firework_rocket"}')

    def test_the_items_own_default_is_left_out_as_the_game_leaves_it(self):
        """``Items.FIREWORK_ROCKET``'s default component is
        ``Fireworks(1, [])`` in all three games (javap), so a stack equal to
        it writes no component."""
        plain = Stack("firework_rocket")
        self.assertEqual(rocket(Fireworks()), plain)
        self.assertEqual(plain.fireworks, Fireworks())
        self.assertEqual(rocket(Fireworks()).canonical(),
                         '{count:1,id:"minecraft:firework_rocket"}')
        self.assertIsNone(Stack("stick").fireworks)

    def test_fireworks_go_on_a_rocket_and_nothing_else(self):
        with self.assertRaises(NBTError) as caught:
            Stack("stick", fireworks=Fireworks(2))
        self.assertIn("what a minecraft:firework_rocket carries", str(caught.exception))
        with self.assertRaises(NBTError):
            Stack("stick", components={FIREWORKS: Fireworks(2)})
        with self.assertRaises(NBTError) as caught:
            Stack(ROCKET, fireworks=Fireworks(2), components={FIREWORKS: Fireworks(3)})
        self.assertIn("given twice", str(caught.exception))
        with self.assertRaises(TypeError):
            Stack(ROCKET, fireworks={"flight_duration": 2})
        with self.assertRaises(TypeError):
            Stack(ROCKET, components={FIREWORKS: "{flight_duration:2b}"})

    def test_a_name_count_and_fireworks_travel_together(self):
        stack = rocket(Fireworks(3), 16).named("Show")
        self.assertEqual(stack.with_count(2).fireworks, Fireworks(3))
        self.assertEqual(stack.with_count(2).name, "Show")
        self.assertEqual(stack.describe(), "16 firework_rocket of flight 3, no star "
                                           "named 'Show'")
        self.assertEqual(repr(stack), "Stack('minecraft:firework_rocket', 16, "
                                      "fireworks=Fireworks(flight=3)).named('Show')")
        self.assertEqual(eval(repr(stack), {"Stack": Stack, "Fireworks": Fireworks}),
                         stack)
        self.assertEqual(pickle.loads(pickle.dumps(stack)), stack)

    def test_a_stored_rocket_reads_back_as_its_stack(self):
        for stack in (rocket(Fireworks(2)), rocket(),
                      rocket(Fireworks(1, (Star("burst", ("red",), trail=True),)), 64)):
            self.assertEqual(Stack.read(parse_snbt(stack.canonical())), stack)

    def test_a_rocket_stored_at_its_default_is_no_value_here(self):
        with self.assertRaises(NBTError):
            Stack.read(parse_snbt('{components:{"minecraft:fireworks":'
                                  '{flight_duration:1b}},count:1,'
                                  'id:"minecraft:firework_rocket"}'))

    def test_a_dispenser_holding_a_malformed_rocket_reads_raw(self):
        # Contents.read keeps what it does not write as stored, never
        # refused: a fade that is no list of ints included.
        for fade in ('7', '"red"', '{}', '[I;1]', '[]'):
            tag = parse_snbt(
                '{Items:[{Slot:0b,components:{"minecraft:fireworks":'
                '{flight_duration:2b,explosions:[{shape:"burst",'
                'colors:[11743532],fade_colors:%s}]}},count:1,'
                'id:"minecraft:firework_rocket"}],components:{},'
                'id:"minecraft:dispenser"}' % fade)
            with self.subTest(fade=fade):
                self.assertTrue(Contents.read(tag, 5136).raw)


class UnreadTests(unittest.TestCase):
    """A stack carrying a component the contents table has not read waits
    for the probe, as a book does."""

    def test_a_stack_or_a_block_entity_holding_a_rocket_waits_for_the_probe(self):
        unread = stand_in(c for c in COMPONENTS if c != FIREWORKS)
        read = stand_in(COMPONENTS)
        stack = rocket(Fireworks(2))
        dispenser = Contents.dispenser([stack])
        for make in (lambda facts: stack.nbt(NEWEST, facts=facts),
                     lambda facts: dispenser.nbt(NEWEST, facts=facts)):
            with self.assertRaises(Refused) as caught:
                make(unread)
            self.assertIn(f"what {FIREWORKS} holds has not been read from the game",
                          str(caught.exception))
            self.assertIn(FIREWORKS, to_snbt(make(read)))

    def test_a_default_rocket_and_a_name_need_no_new_reading(self):
        bare = stand_in(())
        Contents.dispenser([rocket(), Stack("stick").named("Filter")]).nbt(
            NEWEST, facts=bare)
        rocket().nbt(NEWEST, facts=bare)

    def test_a_frame_holding_a_rocket_waits_for_the_probe_too(self):
        if not getattr(contents_facts, "ENTITY_VERSIONS", ()):
            self.skipTest("no entity was read")
        version = max(contents_facts.ENTITY_VERSIONS)
        frame = Occupant.item_frame(rocket(Fireworks(3)), on="north")
        with self.assertRaises(Refused) as caught:
            frame.nbt(version, cell=(0, 64, 0),
                      facts=stand_in(c for c in COMPONENTS if c != FIREWORKS))
        self.assertIn("has not been read", str(caught.exception))


class CaseTests(unittest.TestCase):
    """The probe's rocket cases: what they hand the game is each value's
    own text, and together they cover every flight, shape and color the
    values take."""

    def test_the_rocket_cases_are_28_dispensers(self):
        cases = contents_cases.ROCKET_CASES
        self.assertEqual(len(cases), 28)
        self.assertEqual(len({case.name for case in cases}), 28)
        for case in cases:
            self.assertIn(case, contents_cases.BLOCK_ENTITY_CASES)
            value = case.make()
            self.assertEqual(value.kind, "minecraft:dispenser")
            (slot, stack), = value.items
            self.assertEqual((slot, stack.item), (0, ROCKET))

    def test_together_they_cover_every_flight_shape_color_and_flag(self):
        fireworks = [case.make().items[0][1].fireworks
                     for case in contents_cases.ROCKET_CASES]
        stars = [star for each in fireworks for star in each.stars]
        self.assertEqual({each.flight for each in fireworks}, set(FIREWORK_FLIGHTS))
        self.assertEqual({star.shape for star in stars}, set(FIREWORK_SHAPES))
        self.assertEqual({color for star in stars for color in star.colors},
                         set(FIREWORK_COLORS.values()))
        self.assertTrue(any(star.fade for star in stars))
        self.assertTrue(any(star.trail for star in stars))
        self.assertTrue(any(star.twinkle for star in stars))
        self.assertTrue(any(len(each.stars) == 3 for each in fireworks))
        self.assertEqual(max(case.make().items[0][1].count
                             for case in contents_cases.ROCKET_CASES), 64)

    def test_what_the_game_is_given_is_each_values_own_text(self):
        for case in contents_cases.ROCKET_CASES:
            with self.subTest(case=case.name):
                given = contents_cases.given(case)
                self.assertEqual(to_snbt(given), to_snbt(case.make().tag()))
        flight_1 = next(case for case in contents_cases.ROCKET_CASES
                        if case.name == "dispenser.rocket_flight_1")
        self.assertNotIn(FIREWORKS, to_snbt(contents_cases.given(flight_1)))

    def test_the_two_witnesses_are_refused_by_the_values(self):
        witnesses = {w.name: w for w in contents_cases.WITNESSES}
        flight = witnesses["w.flight_past_byte"]
        stars = witnesses["w.stars_past_cap"]
        self.assertEqual(flight.block, "minecraft:dispenser")
        self.assertIn("flight_duration:256}", flight.given)
        self.assertEqual(stars.given.count('shape:"small_ball"'), 257)
        with self.assertRaises(NBTError) as caught:
            Fireworks(256)
        self.assertIn(flight.backs, str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Fireworks(1, (Star("small_ball", ("red",)),) * 257)
        self.assertIn(stars.backs, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
