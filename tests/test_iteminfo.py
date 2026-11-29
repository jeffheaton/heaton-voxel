"""Tests for heaton_voxel.craft.iteminfo: the item checks and their words.

The game refuses none of the ids these checks hold -- an item, an entity
type, a block entity type, a data component -- so a misspelled one is gone
the moment the game loads what it was written into. Each refusal of
``check_id`` is held here to its words, whole, in the order the checks ask,
each beside its twin: the id that passes one character away, or of the
other kind. The words that hang on the game -- the game's version, what an
older game lacks, what only an older game had -- are read off the generated
registry at run time or put into a patched table, so a game update moves no
expectation without a failure that names it. What the game can read as an id
is what its own reader reads, by the jar (``Identifier``, javap), and never
this code's rule held as the game's. The registry's own answers are held to
``fixtures/items.json`` by ``tests/test_item_registry.py``.
"""

from __future__ import annotations

import difflib
import json
import os
import unittest
from unittest import mock

from heaton_voxel.craft import item_registry, iteminfo
from heaton_voxel.craft.block_registry import BLOCK_IDS
from heaton_voxel.craft.errors import IllegalItem, Refused
from heaton_voxel.craft.item_registry import (
    DATA_VERSION,
    EMPTY_ITEM,
    GAME_VERSION,
    ITEM_IDS,
    KINDS,
    TRANSIENT_COMPONENTS,
    UNSAVED_ENTITIES,
    VERSIONS,
    game_of,
    ids,
    item_of,
    lacks,
    last_held,
    max_stack_size,
)
from heaton_voxel.craft.iteminfo import (
    check_block_entity,
    check_component,
    check_entity,
    check_id,
    check_item,
    stack_size,
)

#: How a refusal names each kind of id, as the checks' words have it.
WORDS = {
    "item": "an item",
    "entity": "an entity type",
    "block_entity": "a block entity type",
    "component": "a data component",
}

#: The words of a refusal of an id the game cannot read, after its repr.
UNREADABLE = (" is not an id the game can read: an id is a lowercase "
              "namespace and path, of a-z, 0-9, '_', '-' and '.', with '/' "
              "in the path too")

#: The vendored fixtures.
FIXTURES = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "fixtures")

#: A DataVersion no game the registry was read from has.
UNREAD = 4671


def _unknown(full: str, kind: str, near=()) -> str:
    """The words for an id the game does not have."""
    hint = f"; nearest: {', '.join(near)}" if near else ""
    return (f"{full} is not {WORDS[kind]} Minecraft {GAME_VERSION} has, so "
            f"the game would read it as nothing{hint}")


def _lacked(full: str, kind: str, version: int) -> str:
    """The words for an id the game of a chunk at ``version`` lacks."""
    return (f"{full} is {WORDS[kind]} Minecraft {GAME_VERSION} has and "
            f"Minecraft {game_of(version)} (DataVersion {version}) does not, "
            f"so a chunk at DataVersion {version} would read it as nothing")


def _older_had(full: str, kind: str, version: int) -> str:
    """The words for an id only an older game read had."""
    return (f"{full} is not {WORDS[kind]} Minecraft {GAME_VERSION} has; "
            f"Minecraft {game_of(version)} (DataVersion {version}) had one by "
            f"that name")


def _older_chunk(full: str, kind: str, held: int, version) -> str:
    """The words for an id only an older game read had, asked of a chunk at
    ``version``, which is not that game's: the words
    ``iteminfo.check_id`` gives, which are this library's own."""
    return (f"{_older_had(full, kind, held)}, and only a chunk at "
            f"DataVersion {held} takes it, not one at {version}")


def _best(name: str, kind: str) -> float:
    """How near ``name`` the nearest id of ``kind`` is, by difflib's ratio
    asked as :func:`difflib.get_close_matches` asks it: what a cutoff is
    held against. The two quick ratios are bounds on the ratio from above,
    so an id they put no nearer than the best so far is passed over."""
    matcher = difflib.SequenceMatcher()
    matcher.set_seq2(name)
    best = 0.0
    for found in ids(kind):
        matcher.set_seq1(found)
        if matcher.real_quick_ratio() > best and matcher.quick_ratio() > best:
            best = max(best, matcher.ratio())
    return best


class CheckTests(unittest.TestCase):
    def refusal(self, name, kind, *, data_version=None) -> IllegalItem:
        """The ``IllegalItem`` ``check_id`` raises, held to the shape every
        one of them has: one fault, the message, and its kind."""
        with self.assertRaises(IllegalItem) as caught:
            check_id(name, kind, data_version=data_version)
        error = caught.exception
        self.assertIsInstance(error, Refused)
        self.assertEqual(error.faults, [str(error)])
        self.assertEqual(error.kind, kind)
        self.assertIsInstance(error.suggestions, tuple)
        return error

    def never_suggested(self, never, kind):
        """No id of ``never`` is suggested for ``kind``: not as the nearest
        spelling of a misspelling of it, which the rule asked over every id
        of the kind would give, and not as the lowercase of a name the game
        cannot read."""
        for name in sorted(never):
            with self.subTest(never=name):
                typo = f"{name}x"
                self.assertNotIn(typo, ids(kind))
                self.assertIn(name, difflib.get_close_matches(
                    typo, sorted(ids(kind)), 3, 0.8),
                    "the premise: over every id the rule would suggest it")
                self.assertNotIn(name, self.refusal(typo, kind).suggestions)
                self.assertEqual(
                    self.refusal(name.upper(), kind).suggestions, ())

    def test_a_bare_or_whole_id_comes_back_whole(self):
        self.assertEqual(check_item("redstone"), "minecraft:redstone")
        self.assertEqual(check_item("minecraft:redstone"), "minecraft:redstone")
        self.assertEqual(check_id("redstone", "item"), "minecraft:redstone")
        self.assertEqual(check_entity("hopper_minecart"),
                         "minecraft:hopper_minecart")
        self.assertEqual(check_block_entity("mob_spawner"),
                         "minecraft:mob_spawner")
        self.assertEqual(check_component("custom_name"),
                         "minecraft:custom_name")
        self.assertEqual(check_component("minecraft:painting/variant"),
                         "minecraft:painting/variant",
                         "a component's path holds a /")
        # The twin: one letter out of place is an id the game lacks.
        error = self.refusal("redstoen", "item")
        self.assertEqual(error.suggestions[0], "minecraft:redstone")
        self.assertEqual(str(error), _unknown("minecraft:redstoen", "item",
                                              error.suggestions))

    def test_an_unknown_item_is_refused_with_near_names(self):
        error = self.refusal("enderpearl", "item")
        near = ("minecraft:ender_pearl", "minecraft:ender_eye",
                "minecraft:emerald")
        self.assertEqual(
            str(error),
            f"minecraft:enderpearl is not an item Minecraft {GAME_VERSION} "
            f"has, so the game would read it as nothing; nearest: "
            f"minecraft:ender_pearl, minecraft:ender_eye, minecraft:emerald")
        self.assertEqual(error.suggestions[0], "minecraft:ender_pearl")
        self.assertEqual(error.suggestions, near)
        # Nothing near: no list, and no guess.
        error = self.refusal("minecraft:qqqqqqqq", "item")
        self.assertEqual(str(error), _unknown("minecraft:qqqqqqqq", "item"))
        self.assertEqual(error.suggestions, ())
        # Near is 0.8 by difflib's ratio, the rule check_state suggests by,
        # and no looser: a name whose nearest item scores under it is given
        # none, though a cutoff of 0.7 would give it some, and one whose
        # nearest scores 0.8 exactly is given some.
        self.assertTrue(0.7 <= _best("minecraft:qqq", "item") < 0.8)
        error = self.refusal("qqq", "item")
        self.assertEqual(str(error), _unknown("minecraft:qqq", "item"))
        self.assertEqual(error.suggestions, ())
        self.assertEqual(_best("minecraft:qq", "item"), 0.8)
        error = self.refusal("qq", "item")
        self.assertTrue(error.suggestions)
        self.assertEqual(str(error), _unknown("minecraft:qq", "item",
                                              error.suggestions))

    def test_a_block_named_as_an_item_is_told_its_item(self):
        for block, made in (("minecraft:redstone_wire", "minecraft:redstone"),
                            ("minecraft:tripwire", "minecraft:string")):
            with self.subTest(block=block):
                self.assertIn(block, BLOCK_IDS)
                self.assertNotIn(block, ITEM_IDS)
                self.assertEqual(item_of(block), made)
                error = self.refusal(block, "item")
                self.assertEqual(str(error), f"{block} is a block, not an "
                                             f"item: the item it makes is "
                                             f"{made}")
                self.assertEqual(error.suggestions[0], made)
                self.assertEqual(len(set(error.suggestions)),
                                 len(error.suggestions),
                                 "the item made is not suggested twice")
        self.assertEqual(
            self.refusal("minecraft:redstone_wire", "item").suggestions,
            ("minecraft:redstone", "minecraft:redstone_ore",
             "minecraft:redstone_torch"))
        # The item, then every one of the nearest spellings but it: four
        # where it is not among them.
        near = difflib.get_close_matches("minecraft:cocoa", sorted(ITEM_IDS),
                                         3, 0.8)
        self.assertEqual(len(near), 3)
        self.assertNotIn("minecraft:cocoa_beans", near)
        self.assertEqual(item_of("minecraft:cocoa"), "minecraft:cocoa_beans")
        self.assertEqual(self.refusal("minecraft:cocoa", "item").suggestions,
                         ("minecraft:cocoa_beans", *near))
        # Named bare, the block is named whole.
        self.assertEqual(
            str(self.refusal("redstone_wire", "item")),
            "minecraft:redstone_wire is a block, not an item: the item it "
            "makes is minecraft:redstone")
        # The twin: a block whose item has its own name is that item.
        self.assertIn("minecraft:hopper", BLOCK_IDS)
        self.assertEqual(check_item("minecraft:hopper"), "minecraft:hopper")

    def test_a_block_with_no_item_is_refused_without_guesses(self):
        for block in ("minecraft:water", "minecraft:cave_air"):
            with self.subTest(block=block):
                error = self.refusal(block, "item")
                self.assertEqual(str(error), f"{block} is a block the game "
                                             f"makes no item of, so no stack "
                                             f"holds it")
                self.assertEqual(error.suggestions, ())
        # Every block the game makes no item of, but the empty stack's own.
        none = sorted(block for block in BLOCK_IDS
                      if item_of(block) is None and block != EMPTY_ITEM)
        self.assertGreater(len(none), 50)
        for block in none:
            with self.assertRaises(IllegalItem, msg=block) as caught:
                check_item(block)
            self.assertEqual(str(caught.exception),
                             f"{block} is a block the game makes no item of, "
                             f"so no stack holds it")
            self.assertEqual(caught.exception.suggestions, ())

    def test_the_empty_stack_is_no_item(self):
        for name in ("air", EMPTY_ITEM):
            with self.subTest(name=name):
                error = self.refusal(name, "item")
                self.assertEqual(str(error), f"{EMPTY_ITEM} is the item of an "
                                             f"empty stack, which no slot "
                                             f"holds: the game's item codec "
                                             f"refuses it")
                self.assertEqual(error.suggestions, ())
        self.assertNotIn(EMPTY_ITEM, ITEM_IDS)
        # The empty stack is the item registry's alone: as an entity type it
        # is one more id the game lacks.
        self.assertTrue(str(self.refusal(EMPTY_ITEM, "entity")).startswith(
            _unknown(EMPTY_ITEM, "entity")))

    def test_another_namespace_is_refused(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                error = self.refusal("create:gear", kind)
                self.assertEqual(str(error), f"create:gear is not "
                                             f"{WORDS[kind]} Minecraft "
                                             f"{GAME_VERSION} has: only the "
                                             f"game's own ids are read here")
                self.assertEqual(error.suggestions, ())
        # The twin: the game's own namespace.
        self.assertEqual(check_item("minecraft:stick"), "minecraft:stick")

    def test_an_unreadable_id_is_refused(self):
        """Readable is what the game's own id reader reads
        (``Identifier.read``, javap, 26.3 and 26.2): the name split at its
        first ``:``, the default namespace given to one with nothing before
        it or with no ``:`` at all (``bySeparator``), a namespace and a path
        of the characters ``validNamespaceChar`` and ``validPathChar`` take,
        and an empty path a path (``isValidPath``)."""
        error = self.refusal("Minecraft:Stick", "item")
        self.assertEqual(str(error), "'Minecraft:Stick'" + UNREADABLE)
        self.assertEqual(error.suggestions, ("minecraft:stick",))
        error = self.refusal("minecraft:oak_stairs[facing=east]", "item")
        self.assertEqual(str(error),
                         "'minecraft:oak_stairs[facing=east]'" + UNREADABLE)
        self.assertEqual(error.suggestions, ())
        # Named bare, or with nothing before its colon, the name is quoted
        # as given and its lowercase id suggested.
        for name in ("Stick", ":Stick"):
            with self.subTest(name=name):
                error = self.refusal(name, "item")
                self.assertEqual(str(error), repr(name) + UNREADABLE)
                self.assertEqual(error.suggestions, ("minecraft:stick",))
        for name in ("minecraft:a:b", ":a:b", "minecraft:stick ",
                     "minecraft:Stick", "Minecraft:", "stick\n",
                     "mod/x:stick"):
            with self.subTest(name=name):
                self.assertEqual(str(self.refusal(name, "item")),
                                 repr(name) + UNREADABLE)
        # The twins, which the game reads: nothing before the colon is the
        # default namespace, so ":stick" is the stick, and an empty path is
        # a path, so an empty name, or one with nothing after its colon, is
        # minecraft: to the game, an id it lacks, and refused as one.
        self.assertEqual(check_item(":stick"), "minecraft:stick")
        for name in ("", ":", "minecraft:"):
            with self.subTest(name=name):
                error = self.refusal(name, "item")
                self.assertEqual(str(error), _unknown("minecraft:", "item",
                                                      error.suggestions))
        # The lowercase is suggested only where it is an id of the kind the
        # game saves.
        self.assertEqual(
            self.refusal("Minecraft:Player", "entity").suggestions, ())
        self.assertEqual(self.refusal("Minecraft:Creative_Slot_Lock",
                                      "component").suggestions, ())
        self.assertEqual(
            self.refusal("Minecraft:Hopper_Minecart", "entity").suggestions,
            ("minecraft:hopper_minecart",))

    def test_text_is_required(self):
        self.assertEqual(set(WORDS), set(KINDS), "words for every kind")
        for kind, name, type_name in (("item", 5, "int"),
                                      ("entity", None, "NoneType"),
                                      ("block_entity", b"x", "bytes"),
                                      ("component", ["x"], "list")):
            with self.subTest(kind=kind):
                with self.assertRaises(TypeError) as caught:
                    check_id(name, kind)
                self.assertEqual(str(caught.exception),
                                 f"{WORDS[kind]} id is text, not {type_name}")
        with self.assertRaises(TypeError):
            check_item(5)

    def test_a_kind_is_one_of_four(self):
        self.assertIs(iteminfo.KINDS, item_registry.KINDS)
        for name in ("stone", 5):
            with self.subTest(name=name):
                with self.assertRaises(ValueError) as caught:
                    check_id(name, "block")
                self.assertEqual(str(caught.exception),
                                 "a kind is one of item, entity, block_entity, "
                                 "component, not 'block'")

    def test_an_entity_the_game_never_saves_is_refused(self):
        error = self.refusal("minecraft:player", "entity")
        self.assertEqual(str(error), "minecraft:player is an entity type the "
                                     "game never saves in a chunk, so none is "
                                     "written here")
        self.assertEqual(error.suggestions, ())
        for name in sorted(UNSAVED_ENTITIES):
            with self.subTest(name=name):
                self.assertEqual(str(self.refusal(name, "entity")),
                                 f"{name} is an entity type the game never "
                                 f"saves in a chunk, so none is written here")
        # The twin: a cart the game saves.
        self.assertEqual(check_entity("minecraft:hopper_minecart"),
                         "minecraft:hopper_minecart")
        # Nor is one suggested.
        self.never_suggested(UNSAVED_ENTITIES, "entity")

    def test_a_transient_component_is_refused(self):
        error = self.refusal("minecraft:creative_slot_lock", "component")
        self.assertEqual(str(error), "minecraft:creative_slot_lock is a data "
                                     "component the game never saves, so a "
                                     "stack written with it does not load as "
                                     "written")
        self.assertEqual(error.suggestions, ())
        for name in sorted(TRANSIENT_COMPONENTS):
            with self.subTest(name=name):
                self.assertTrue(str(self.refusal(name, "component")).startswith(
                    f"{name} is a data component the game never saves"))
        # The twin: a component the game saves.
        self.assertEqual(check_component("minecraft:custom_name"),
                         "minecraft:custom_name")
        # Nor is one suggested.
        self.never_suggested(TRANSIENT_COMPONENTS, "component")

    def test_a_block_entity_type_is_held_to_its_registry(self):
        self.assertEqual(check_block_entity("minecraft:mob_spawner"),
                         "minecraft:mob_spawner")
        self.assertIn("minecraft:spawner", BLOCK_IDS)
        error = self.refusal("minecraft:spawner", "block_entity")
        self.assertEqual(error.suggestions[0], "minecraft:mob_spawner")
        self.assertEqual(str(error), _unknown("minecraft:spawner",
                                              "block_entity",
                                              error.suggestions))
        # A block entity type's id is no item.
        self.assertTrue(str(self.refusal("minecraft:mob_spawner", "item"))
                        .startswith(_unknown("minecraft:mob_spawner", "item")))

    def test_an_older_games_id_is_named_with_its_game(self):
        older = VERSIONS[0]
        with mock.patch.dict(item_registry._LAST_HELD["item"],
                             {"minecraft:gone": older}):
            error = self.refusal("minecraft:gone", "item")
            self.assertEqual(str(error),
                             _older_had("minecraft:gone", "item", older))
            self.assertIn(f"Minecraft {game_of(older)} (DataVersion {older})",
                          str(error))
            self.assertEqual(error.suggestions, ())
        # Asked before whether a block was named: a block an older game had
        # as an item is named with that game.
        with mock.patch.dict(item_registry._LAST_HELD["item"],
                             {"minecraft:water": older}):
            self.assertEqual(str(self.refusal("water", "item")),
                             _older_had("minecraft:water", "item", older))
        found = 0
        for kind in KINDS:
            for name in sorted(item_registry._LAST_HELD[kind]):
                found += 1
                with self.subTest(kind=kind, name=name):
                    held = last_held(kind, name)
                    self.assertEqual(str(self.refusal(name, kind)),
                                     _older_had(name, kind, held))
        self.assertEqual(found, sum(len(item_registry._LAST_HELD[kind])
                                    for kind in KINDS))

    def test_an_id_only_an_older_game_had_is_taken_in_a_chunk_of_that_game(
            self):
        """Every id the registry says only an older game read had is taken
        in a chunk at that game's DataVersion and refused in any other: with
        no DataVersion in the words it always had, and with this game's or
        one never read in those words and the chunk that takes it. Its
        reach is the check alone: nothing here writes such an id."""
        found = 0
        for kind in KINDS:
            for name in sorted(item_registry._LAST_HELD[kind]):
                found += 1
                held = last_held(kind, name)
                bare = name.partition(":")[2]
                with self.subTest(kind=kind, name=name):
                    self.assertIn(held, VERSIONS)
                    self.assertNotIn(name, ids(kind))
                    self.assertEqual(
                        check_id(name, kind, data_version=held), name)
                    self.assertEqual(
                        check_id(bare, kind, data_version=held), name)
                    self.assertEqual(str(self.refusal(name, kind)),
                                     _older_had(name, kind, held))
                    for version in (DATA_VERSION, UNREAD):
                        error = self.refusal(name, kind,
                                             data_version=version)
                        self.assertEqual(
                            str(error),
                            _older_chunk(name, kind, held, version))
                        self.assertEqual(error.suggestions, ())
        self.assertGreater(found, 0, "an older game read had an id this one "
                                     "lacks: 26.2's map_color and "
                                     "swing_animation")
        # Each kind alike: an id only the older game had, put in a patched
        # table, is taken at its DataVersion and refused at this one.
        older = VERSIONS[0]
        self.assertLess(older, DATA_VERSION)
        for kind in KINDS:
            with self.subTest(kind=kind), mock.patch.dict(
                    item_registry._LAST_HELD[kind], {"minecraft:gone": older}):
                self.assertEqual(check_id("gone", kind, data_version=older),
                                 "minecraft:gone")
                self.assertEqual(
                    str(self.refusal("gone", kind, data_version=DATA_VERSION)),
                    _older_chunk("minecraft:gone", kind, older, DATA_VERSION))
                # Only a whole number is a DataVersion that takes it: one
                # that merely compares equal is refused, quoted as given.
                for version in (float(older), str(older), True):
                    self.assertEqual(
                        str(self.refusal("gone", kind, data_version=version)),
                        f"{_older_had('minecraft:gone', kind, older)}, and "
                        f"only a chunk at DataVersion {older} takes it, not "
                        f"one at {version!r}")
        with mock.patch.dict(item_registry._LAST_HELD["component"],
                             {"minecraft:gone": older}):
            self.assertEqual(check_component("gone", data_version=older),
                             "minecraft:gone")

    def test_every_id_only_an_older_game_had_is_one_that_game_saves(self):
        """What the check takes in an older game's chunk is what that game
        keeps there: every id the registry says only an older game read had
        is, in that game's own section of ``fixtures/items.json``, an item,
        a block entity type, an entity type it saves or a data component it
        saves, and absent from this game's. An update that leaves one the
        older game never saved fails here by name, before the check takes
        it."""
        with open(os.path.join(FIXTURES, "items.json"),
                  encoding="utf-8") as handle:
            read = json.load(handle)
        found = 0
        for kind in KINDS:
            for name in sorted(item_registry._LAST_HELD[kind]):
                found += 1
                held = last_held(kind, name)
                game = game_of(held)
                with self.subTest(kind=kind, name=name, game=game):
                    self.assertIn(game, read["games"])
                    section = read[game]
                    self.assertEqual(section["data_version"], held)
                    current = read[read["game"]]
                    if kind == "item":
                        self.assertIn(name, section["items"])
                        self.assertNotIn(name, current["items"])
                    elif kind == "block_entity":
                        self.assertIn(name, section["block_entities"])
                        self.assertNotIn(name, current["block_entities"])
                    elif kind == "entity":
                        self.assertEqual(section["entities"].get(name),
                                         "saved")
                        self.assertNotIn(name, current["entities"])
                    else:
                        self.assertEqual(section["components"].get(name),
                                         "persistent")
                        self.assertNotIn(name, current["components"])
                    self.assertEqual(
                        check_id(name, kind, data_version=held), name)
        self.assertGreater(found, 0)

    def test_the_stack_size_of_an_item_only_an_older_game_had_is_refused(
            self):
        """An item only an older game had is taken in that game's chunk, but
        its stack size there was not read, so asking it is a plain
        ``Refused`` in the words ``iteminfo.stack_size`` gives (this
        library's own), never None; with no DataVersion it is refused as
        ``check_item`` refuses it. No such item exists today, so the table
        is patched."""
        older = VERSIONS[0]
        self.assertLess(older, DATA_VERSION)
        self.assertEqual(item_registry._LAST_HELD["item"], {},
                         "the premise: no item is only an older game's today")
        with mock.patch.dict(item_registry._LAST_HELD["item"],
                             {"minecraft:gone": older}):
            self.assertEqual(check_item("gone", data_version=older),
                             "minecraft:gone")
            with self.assertRaises(Refused) as caught:
                stack_size("gone", data_version=older)
            error = caught.exception
            self.assertNotIsInstance(error, IllegalItem)
            words = (f"minecraft:gone is an item only Minecraft "
                     f"{game_of(older)} (DataVersion {older}) had, and its "
                     f"stack size there was not read")
            self.assertEqual(str(error), words)
            self.assertEqual(error.faults, [words])
            with self.assertRaises(IllegalItem) as stacked:
                stack_size("gone")
            self.assertEqual(str(stacked.exception),
                             _older_had("minecraft:gone", "item", older))
            with self.assertRaises(IllegalItem) as stacked:
                stack_size("gone", data_version=DATA_VERSION)
            self.assertEqual(
                str(stacked.exception),
                _older_chunk("minecraft:gone", "item", older, DATA_VERSION))
        # An item this game has is sized as before.
        self.assertEqual(stack_size("ender_pearl", data_version=older), 16)

    def test_an_id_the_chunks_game_lacks_is_refused_with_its_version(self):
        never = UNSAVED_ENTITIES | TRANSIENT_COMPONENTS
        asked = 0
        for version in VERSIONS[:-1]:
            for kind in KINDS:
                lacking = sorted(set(lacks(version, kind)) - never)
                if not lacking:
                    continue
                name = lacking[0]
                asked += 1
                with self.subTest(version=version, kind=kind, name=name):
                    error = self.refusal(name, kind, data_version=version)
                    self.assertEqual(str(error), _lacked(name, kind, version))
                    self.assertEqual(error.suggestions, ())
                    self.assertEqual(check_id(name, kind,
                                              data_version=DATA_VERSION), name)
                    self.assertEqual(check_id(name, kind), name)
        self.assertGreater(asked, 0, "an older game read lacks something")
        self.assertEqual(
            str(self.refusal("minecraft:poplar_boat", "item",
                             data_version=4903)),
            f"minecraft:poplar_boat is an item Minecraft {GAME_VERSION} has "
            f"and Minecraft 26.2 (DataVersion 4903) does not, so a chunk at "
            f"DataVersion 4903 would read it as nothing")
        # What the older game has passes in its chunks.
        self.assertEqual(check_item("minecraft:stone", data_version=4903),
                         "minecraft:stone")

    def test_an_unread_version_is_refused_as_such(self):
        self.assertIsNone(game_of(UNREAD))
        with self.assertRaises(Refused) as caught:
            check_item("minecraft:stone", data_version=UNREAD)
        error = caught.exception
        self.assertNotIsInstance(error, IllegalItem)
        read = [f"Minecraft {game_of(version)} (DataVersion {version})"
                for version in VERSIONS]
        listed = read[0] if len(read) == 1 else \
            f"{', '.join(read[:-1])} and {read[-1]}"
        self.assertEqual(str(error),
                         f"DataVersion {UNREAD} is no game the item registry "
                         f"was read from: it was read from {listed}, and what "
                         f"another game's chunks hold is never guessed at")
        for game in read:
            self.assertIn(game, str(error))
        self.assertEqual(error.faults, [str(error)])
        # The id is asked first: one the game lacks is refused as that.
        self.assertEqual(
            str(self.refusal("enderpearl", "item", data_version=UNREAD)),
            _unknown("minecraft:enderpearl", "item",
                     ("minecraft:ender_pearl", "minecraft:ender_eye",
                      "minecraft:emerald")))
        self.assertTrue(str(self.refusal("player", "entity",
                                         data_version=UNREAD))
                        .startswith("minecraft:player is an entity type the "
                                    "game never saves"))

    def test_a_refusal_names_the_id_whole_however_it_was_given(self):
        for name, kind in (("air", "item"), ("water", "item"),
                           ("redstone_wire", "item"), ("enderpearl", "item"),
                           ("player", "entity"),
                           ("creative_slot_lock", "component"),
                           ("spawner", "block_entity")):
            with self.subTest(name=name):
                self.assertTrue(str(self.refusal(name, kind)).startswith(
                    f"minecraft:{name} is "))
        self.assertTrue(str(self.refusal("poplar_boat", "item",
                                         data_version=4903))
                        .startswith("minecraft:poplar_boat is an item"))

    def test_stack_size_is_the_games_and_refuses_as_check_item_does(self):
        self.assertEqual(stack_size("minecraft:ender_pearl"), 16)
        self.assertEqual(stack_size("minecraft:iron_sword"), 1)
        self.assertEqual(stack_size("minecraft:stone"), 64)
        self.assertEqual(stack_size("ender_pearl"), 16)
        self.assertEqual(stack_size("redstone"), 64)
        with self.assertRaises(IllegalItem) as stacked:
            stack_size("enderpearl")
        with self.assertRaises(IllegalItem) as checked:
            check_item("enderpearl")
        self.assertEqual(str(stacked.exception), str(checked.exception))
        for name in ("minecraft:redstone_wire", "air", "Minecraft:Stick"):
            with self.subTest(name=name):
                with self.assertRaises(IllegalItem):
                    stack_size(name)
        with self.assertRaises(IllegalItem):
            stack_size("minecraft:poplar_boat", data_version=4903)
        with self.assertRaises(Refused):
            stack_size("minecraft:stone", data_version=UNREAD)
        # Each game's own size: an older game read that sized a stack
        # otherwise is asked at its DataVersion, and this game without one.
        older = VERSIONS[0]
        self.assertLess(older, DATA_VERSION)
        self.assertNotIn("minecraft:ender_pearl", lacks(older, "item"))
        with mock.patch.dict(item_registry._OLDER_STACKS[older],
                             {"minecraft:ender_pearl": 64}):
            self.assertEqual(stack_size("ender_pearl", data_version=older), 64)
            self.assertEqual(stack_size("ender_pearl"), 16)
            self.assertEqual(stack_size("ender_pearl",
                                        data_version=DATA_VERSION), 16)
        # Never None: every item the game has, at every game read that has
        # it, is the registry's stack size.
        for version in (None, *VERSIONS):
            lacking = lacks(version, "item") if version is not None else ()
            for item in sorted(ITEM_IDS):
                if item in lacking:
                    continue
                size = stack_size(item, data_version=version)
                if size != max_stack_size(item, version) or size is None:
                    self.fail(f"{item} at {version}: {size!r}")


if __name__ == "__main__":
    unittest.main()
