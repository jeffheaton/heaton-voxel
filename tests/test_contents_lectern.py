"""A lectern as a contents kind: :class:`~heaton_voxel.craft.contents.Book`
and :meth:`~heaton_voxel.craft.contents.Contents.lectern`.

What holds with no game: a book's text and its refusals, a lectern's
refusals, its intent and canonical text, what a comparator reads of it by
``LecternBlockEntity.getRedstoneSignal``'s float32 arithmetic (javap, 26.3),
which fact 1 of the group's design tables page by page, and that a lectern
is written and read back over a stand-in table holding the game's empty
lectern (``StandInTests``). What the game said: every lectern case of the
corpus, at both games read, saved as its value writes it, read as its value
reads, and read back as its value; and the two witnesses, a page past the
book moved to its last and a book not resolved kept as given
(``GameTests``), which hold once ``tools/probe_contents.py`` has vendored
the lectern cases.

Where a test pins one of this library's own texts -- ``canonical()``,
``describe()``, a refusal's words -- its docstring says so.
"""

from __future__ import annotations

import copy
import math
import pickle
import struct
import types
import unittest

from fixtures import contents_cases
from heaton_voxel.craft import contents, contents_facts, item_registry
from heaton_voxel.craft.build.machines import stock
from heaton_voxel.craft.contents import (
    BOOK_PAGES,
    COMPONENTS,
    Book,
    Contents,
    Stack,
)
from heaton_voxel.craft.errors import Refused
from heaton_voxel.nbt import NBTError, TagByte, TagCompound, TagInt, TagString
from heaton_voxel.snbt import parse_snbt, to_snbt

LECTERN = "minecraft:lectern"
WRITTEN = "minecraft:written_book_content"
WRITABLE = "minecraft:writable_book_content"
SAVE_ADDS = ("x", "y", "z")


def raised(call):
    """The exception ``call`` raises, or a failure that it raised none."""
    try:
        call()
    except Exception as error:  # noqa: BLE001 - the error is what is asked
        return error
    raise AssertionError(f"{call} raised nothing")


def f32(value: float) -> float:
    """``value`` as the game's ``float`` holds it."""
    return struct.unpack("<f", struct.pack("<f", value))[0]


def game_reading(page: int, pages: int) -> int:
    """``LecternBlockEntity.getRedstoneSignal`` with a book, step by step as
    its bytecode runs: ``i2f`` the page, ``i2f`` the pages, ``fsub 1``,
    ``fdiv``, ``fmul 14.0f``, ``Mth.floor``, ``+ 1``."""
    if pages > 1:
        share = f32(f32(float(page)) / f32(f32(float(pages)) - 1.0))
    else:
        share = 1.0
    return math.floor(f32(share * 14.0)) + 1


def stand_in(components=COMPONENTS):
    """A contents table holding the generated one's empties and
    ``components``: the shape of what the probe composes."""
    return types.SimpleNamespace(
        GAMES=contents_facts.GAMES, PROBED_VERSIONS=contents_facts.PROBED_VERSIONS,
        COMPONENTS=tuple(components), empty=contents_facts.empty)


def stored(tag: TagCompound) -> TagCompound:
    """``tag`` as a chunk stores a block entity: with its position."""
    held = parse_snbt(to_snbt(tag))
    held.update(parse_snbt("{keepPacked:0b,x:7,y:-60,z:3}"))
    return held


class BookTests(unittest.TestCase):

    def test_a_written_book_is_its_own_page_numbers_resolved(self):
        """The library's own text of a written book: one stack of
        ``minecraft:written_book``, its pages ``"1"`` up, resolved, no
        generation, which the game's codec leaves out at 0."""
        self.assertEqual(
            Book(3, title="Key", author="A").canonical(),
            '{components:{"minecraft:written_book_content":{author:"A",'
            'pages:[{raw:"1"},{raw:"2"},{raw:"3"}],resolved:1b,title:{raw:"Key"}}},'
            'count:1,id:"minecraft:written_book"}')

    def test_a_writable_book_is_its_pages_alone(self):
        self.assertEqual(
            Book.writable(2).canonical(),
            '{components:{"minecraft:writable_book_content":{pages:[{raw:"1"},'
            '{raw:"2"}]}},count:1,id:"minecraft:writable_book"}')
        book = Book.writable(2)
        self.assertEqual((book.title, book.author, book.is_writable, book.item,
                          book.component),
                         (None, None, True, "minecraft:writable_book", WRITABLE))

    def test_its_item_is_the_stock_book(self):
        book = Book(15, title="Key")
        self.assertEqual(book.item, stock.BOOK)
        self.assertEqual(book.component, WRITTEN)
        self.assertIn(stock.BOOK, item_registry.ITEM_IDS)

    def test_the_contents_components_are_the_books_the_name_and_the_rockets(self):
        self.assertEqual(COMPONENTS, ("minecraft:custom_name", "minecraft:fireworks",
                                      WRITABLE, WRITTEN))
        self.assertLessEqual(set(COMPONENTS), item_registry.COMPONENT_IDS
                             - item_registry.TRANSIENT_COMPONENTS)

    def test_pages_run_one_to_a_hundred(self):
        self.assertEqual(BOOK_PAGES, 100)
        self.assertEqual(Book(1).pages, 1)
        self.assertEqual(Book(100).pages, 100)
        for pages in (0, -1, 101):
            with self.subTest(pages=pages):
                error = raised(lambda: Book(pages))
                self.assertIsInstance(error, NBTError)
                self.assertIn(f"a book holds 1 to 100 pages, not {pages}", str(error))
                self.assertIsInstance(raised(lambda: Book.writable(pages)), NBTError)
        for pages in (True, 3.0, "3", None):
            with self.subTest(pages=pages):
                self.assertIsInstance(raised(lambda: Book(pages)), TypeError)

    def test_a_title_is_text_of_at_most_32(self):
        self.assertEqual(Book(1, title="x" * 32).title, "x" * 32)
        self.assertIsInstance(raised(lambda: Book(1, title="x" * 33)), NBTError)
        self.assertIsInstance(raised(lambda: Book(1, title="\U0001F4D6" * 17)), NBTError,
                              "a title is counted in UTF-16 units, as Java's length")
        self.assertIsInstance(raised(lambda: Book(1, title=5)), TypeError)
        self.assertIsInstance(raised(lambda: Book(1, author=None)), TypeError)
        self.assertIsInstance(raised(lambda: Book(1, author="a b")), NBTError)

    def test_a_book_is_an_immutable_value(self):
        book = Book(15, title="Key")
        self.assertEqual(book, Book(15, title="Key"))
        self.assertEqual(hash(book), hash(Book(15, title="Key")))
        self.assertNotEqual(book, Book(15, title="Kay"))
        self.assertNotEqual(book, Book(14, title="Key"))
        self.assertNotEqual(Book.writable(15), Book(15))
        self.assertIs(copy.deepcopy(book), book)
        for each in (book, Book.writable(4)):
            self.assertEqual(pickle.loads(pickle.dumps(each)), each)
        with self.assertRaises(AttributeError):
            book.pages = 3
        self.assertEqual(repr(Book(2, title="K", author="A")),
                         "Book(2, title='K', author='A')")
        self.assertEqual(repr(Book.writable(2)), "Book.writable(2)")

    def test_read_gives_back_every_book_it_writes(self):
        for book in (Book(1), Book(15, title="Key", author=""), Book(100, title="é"),
                     Book.writable(15)):
            with self.subTest(book=book):
                self.assertEqual(Book.read(parse_snbt(book.canonical())), book)

    def test_read_refuses_what_no_book_here_writes(self):
        good = parse_snbt(Book(3, title="Key").canonical())

        def changed(path, value):
            tag = parse_snbt(to_snbt(good))
            held = tag
            *steps, last = path
            for step in steps:
                held = held[step]
            if value is None:
                del held[last]
            else:
                held[last] = value
            return tag

        content = ("components", WRITTEN)
        for tag in (changed(content + ("resolved",), None),
                    changed(content + ("resolved",), TagByte(0)),
                    changed(content + ("generation",), TagInt(1)),
                    changed(content + ("pages",), parse_snbt('[{raw:"1"},{raw:"3"}]')),
                    changed(content + ("title",), TagString("Key")),
                    changed(("count",), TagInt(2)),
                    changed(("id",), TagString("minecraft:book"))):
            with self.subTest(tag=to_snbt(tag)):
                self.assertIsInstance(raised(lambda: Book.read(tag)), NBTError)

    def test_an_unresolved_book_is_refused_in_the_witness_words(self):
        """The library's own words, which ``w.book_no_resolved`` names."""
        witness = next(each for each in contents_cases.WITNESSES
                       if each.name == "w.book_no_resolved")
        error = raised(lambda: Book.read(parse_snbt(witness.given)["Book"]))
        self.assertIsInstance(error, NBTError)
        self.assertIn(witness.backs, str(error))

    def test_a_stack_carries_no_book_content(self):
        """The library's own words: a book's content is a Book's to write."""
        for name in (WRITTEN, WRITABLE):
            with self.subTest(name=name):
                error = raised(lambda: Stack("minecraft:written_book",
                                             components={name: "x"}))
                self.assertIsInstance(error, NBTError)
                self.assertIn("a book's content, which Book writes", str(error))
        tag = parse_snbt(Book(2).canonical())
        self.assertIsInstance(raised(lambda: Stack.read(tag)), NBTError)


class LecternTests(unittest.TestCase):

    def test_the_container_constructor_points_a_lectern_at_its_own(self):
        """The library's own words: a lectern's book is laid by
        ``Contents.lectern``, so ``Contents.container`` says so rather than
        that nothing here writes it, by the kind and by the block."""
        for name in (LECTERN, "lectern"):
            with self.subTest(name=name):
                error = raised(lambda: Contents.container(name))
                self.assertIsInstance(error, NBTError)
                self.assertEqual(str(error),
                                 "a lectern holds a book, which Contents.lectern writes")

    def test_a_lectern_writes_its_book_and_its_page(self):
        value = Contents.lectern(Book(15, title="Key"), page=0)
        self.assertEqual(value.kind, LECTERN)
        self.assertEqual(list(value.intent()), ["Book", "Page"])
        self.assertEqual(int(value.intent()["Page"]), 0,
                         "the game writes the page beside every book, page 0 too")
        self.assertEqual(to_snbt(value.intent()["Book"]), Book(15, title="Key").canonical())
        self.assertEqual(to_snbt(value.tag()), to_snbt(_lectern_tag(value)))
        self.assertEqual((value.book, value.page, value.items, value.slots),
                         (Book(15, title="Key"), 0, (), None))

    def test_the_page_and_the_title_are_in_the_canonical_text(self):
        """So a layout's digest moves with the page and with the title."""
        texts = {Contents.lectern(Book(15, title=title), page).canonical()
                 for title in ("Key", "Kay") for page in range(15)}
        self.assertEqual(len(texts), 30)
        text = Contents.lectern(Book(15, title="Key"), 7).canonical()
        self.assertTrue(text.endswith(",Page:7}"), text)
        self.assertIn('title:{raw:"Key"}', text)

    def test_a_page_runs_from_0_to_one_under_the_pages(self):
        """The library's own words, which ``w.page_past_book`` names."""
        book = Book(15)
        self.assertEqual(Contents.lectern(book, 14).page, 14)
        for page in (15, 20, -1):
            with self.subTest(page=page):
                error = raised(lambda: Contents.lectern(book, page))
                self.assertIsInstance(error, NBTError)
                self.assertIn(f"a book of 15 pages is open at a page 0..14, not {page}",
                              str(error))
        self.assertIsInstance(raised(lambda: Contents.lectern(Book(1), 1)), NBTError)
        for page in (True, 1.0, None):
            with self.subTest(page=page):
                self.assertIsInstance(raised(lambda: Contents.lectern(book, page)),
                                      TypeError)
        for book in (None, 15, Stack("minecraft:written_book")):
            with self.subTest(book=book):
                self.assertIsInstance(raised(lambda: Contents.lectern(book)), TypeError)

    def test_the_witness_past_its_book_is_refused_in_its_words(self):
        witness = next(each for each in contents_cases.WITNESSES
                       if each.name == "w.page_past_book")
        given = parse_snbt(witness.given)
        book = Book.read(given["Book"])
        error = raised(lambda: Contents.lectern(book, int(given["Page"])))
        self.assertIsInstance(error, NBTError)
        self.assertIn(witness.backs, str(error))

    def test_a_lectern_is_an_immutable_value(self):
        value = Contents.lectern(Book(8, title="Key"), 3)
        self.assertEqual(value, Contents.lectern(Book(8, title="Key"), 3))
        self.assertNotEqual(value, Contents.lectern(Book(8, title="Key"), 4))
        self.assertNotEqual(value, Contents.empty(LECTERN))
        self.assertEqual(pickle.loads(pickle.dumps(value)), value)
        self.assertIs(copy.copy(value), value)
        self.assertEqual(repr(value), "Contents.lectern(Book(8, title='Key', "
                                      "author='Heaton Voxel'), page=3)")
        self.assertEqual(value.describe(), "a written book of 8 pages titled 'Key' "
                                           "by 'Heaton Voxel', at page 3")
        self.assertEqual(Contents.empty(LECTERN).describe(), "empty")
        self.assertIsNone(Contents.empty(LECTERN).book)
        self.assertIsNone(Contents.empty(LECTERN).page)
        self.assertEqual(len(Contents.empty(LECTERN).intent()), 0)

    def test_missing_names_the_book(self):
        value = Contents.lectern(Book(2), 0)
        self.assertEqual(value.missing(contents_facts.NEWEST), ())
        self.assertEqual(value._names()[1:], [("minecraft:written_book", "item"),
                                              (WRITTEN, "component")])


class SignalTests(unittest.TestCase):
    """What a comparator reads of a lectern holding a book: fact 1's tables,
    and the bytecode's float32 steps at every page of every book."""

    def reads(self, pages):
        return [Contents.lectern(Book(pages), page).signal() for page in range(pages)]

    def test_fifteen_pages_read_a_level_a_page(self):
        self.assertEqual(self.reads(15), list(range(1, 16)))

    def test_eight_pages_read_every_other_level(self):
        self.assertEqual(self.reads(8), [1, 3, 5, 7, 9, 11, 13, 15])

    def test_from_sixteen_pages_two_share_a_level(self):
        self.assertEqual(self.reads(16), [1, 1] + list(range(2, 16)))
        self.assertEqual(len(set(self.reads(16))), 15)

    def test_one_page_reads_full_and_two_read_the_ends(self):
        self.assertEqual(self.reads(1), [15])
        self.assertEqual(self.reads(2), [1, 15])

    def test_every_page_of_every_book_is_the_bytecodes_float32(self):
        """Over books of 1 to 100 pages float32 and exact arithmetic agree
        at every page (``test_float32_and_exact_agree_over_every_book``), so
        this pins the reading's value and cannot tell a float32 path from an
        exact one; the game's own reading of each corpus lectern, at the
        probe's gate C5, holds the value to the game."""
        for pages in range(1, BOOK_PAGES + 1):
            for page in range(pages):
                with self.subTest(pages=pages, page=page):
                    self.assertEqual(Contents.lectern(Book(pages), page).signal(),
                                     game_reading(page, pages))

    def test_float32_and_exact_agree_over_every_book(self):
        """Why the test above cannot tell the two apart: no page of a book
        the game holds lands on a step under float32 that exact arithmetic
        lands over (fact 1). Fails, naming the page, if a book size ever
        takes that apart."""
        for pages in range(2, BOOK_PAGES + 1):
            for page in range(pages):
                with self.subTest(pages=pages, page=page):
                    self.assertEqual(game_reading(page, pages),
                                     (14 * page) // (pages - 1) + 1)

    def test_a_writable_book_reads_as_a_written_one(self):
        self.assertEqual([Contents.lectern(Book.writable(15), page).signal()
                          for page in range(15)], list(range(1, 16)))

    def test_a_lectern_with_no_book_gives_no_reading_of_its_own(self):
        """Its block reads ``has_book`` first, and reads 0 without one."""
        self.assertIsNone(Contents.empty(LECTERN).signal())


def _lectern_tag(value: Contents) -> TagCompound:
    """``{Book, Page, id}``, built here rather than by the value."""
    return TagCompound([("Book", parse_snbt(value.book.canonical())),
                        ("Page", TagInt(value.page)), ("id", TagString(LECTERN))])


class StandInTests(unittest.TestCase):
    """Written and read back over a table holding the game's empty lectern,
    as the probe's composed table is handed to the values."""

    def test_unread_components_refuse_the_write(self):
        """Until the probe has read a book's content from the game, a
        lectern holding one is not stored; the library's own words name the
        probe."""
        value = Contents.lectern(Book(15), 7)
        facts = stand_in(("minecraft:custom_name",))
        for version in contents_facts.PROBED_VERSIONS:
            with self.subTest(version=version):
                error = raised(lambda: value.nbt(version, facts=facts))
                self.assertIsInstance(error, Refused)
                self.assertIn(f"what {WRITTEN} holds has not been read from the game "
                              f"yet (tools/probe_contents.py reads it)", str(error))
        self.assertEqual(to_snbt(Contents.empty(LECTERN).nbt(5023, facts=facts)),
                         to_snbt(contents_facts.empty(LECTERN, 5023)))

    def test_it_is_the_empty_lectern_laid_with_its_book_and_page(self):
        facts = stand_in()
        for version in contents_facts.PROBED_VERSIONS:
            for value in (Contents.lectern(Book(15, title="Key"), 7),
                          Contents.lectern(Book.writable(3), 0)):
                with self.subTest(version=version, value=value):
                    written = value.nbt(version, facts=facts)
                    expected = contents_facts.empty(LECTERN, version)
                    expected.update(value.intent())
                    self.assertEqual(to_snbt(written), to_snbt(expected))
                    self.assertEqual(Contents.read(stored(written), version, facts=facts),
                                     value)

    def test_what_no_lectern_here_writes_reads_raw(self):
        facts = stand_in()
        written = Contents.lectern(Book(15), 7).nbt(5023, facts=facts)
        past = parse_snbt(to_snbt(written))
        past["Page"] = TagInt(20)
        pageless = parse_snbt(to_snbt(written))
        del pageless["Page"]
        texted = parse_snbt(to_snbt(written))
        texted["Book"]["components"][WRITTEN]["pages"][0]["raw"] = TagString("one")
        for tag in (past, pageless, texted):
            with self.subTest(tag=to_snbt(tag)):
                read = Contents.read(stored(tag), 5023, facts=facts)
                self.assertTrue(read.raw)
                self.assertIsNone(read.book)
                self.assertIsNone(read.signal())

    def test_before_the_components_are_read_a_stored_lectern_reads_raw(self):
        written = Contents.lectern(Book(15), 7).nbt(5023, facts=stand_in())
        read = Contents.read(stored(written), 5023,
                             facts=stand_in(("minecraft:custom_name",)))
        self.assertTrue(read.raw)


class CorpusTests(unittest.TestCase):
    """The lectern cases and witnesses the probe asks both games."""

    def test_a_book_of_each_size_at_its_first_middle_and_last_page(self):
        cases = {case.name: case.make() for case in contents_cases.BLOCK_ENTITY_CASES
                 if case.name.startswith("lectern.")}
        self.assertEqual(contents_cases.LECTERN_BOOKS, (1, 2, 8, 15, 16, 100))
        held = {(value.book.pages, value.page) for value in cases.values()
                if not value.book.is_writable}
        wanted = {(pages, page) for pages in contents_cases.LECTERN_BOOKS
                  for page in (0, pages // 2, pages - 1)}
        self.assertEqual(held, wanted)
        writable = [value for value in cases.values() if value.book.is_writable]
        self.assertEqual([value.book.pages for value in writable], [15])
        for name, value in cases.items():
            with self.subTest(case=name):
                self.assertEqual(value.kind, LECTERN)
                self.assertEqual(to_snbt(contents_cases.given(
                    next(case for case in contents_cases.BLOCK_ENTITY_CASES
                         if case.name == name))), to_snbt(value.tag()))

    def test_every_component_a_value_writes_is_in_a_case_the_game_is_asked(self):
        # contents_facts.COMPONENTS is copied from contents.COMPONENTS when
        # the probe composes the facts, and no gate of the probe asks that
        # each is held by a case: this does, so a component added to
        # COMPONENTS with no case fails here rather than passing the
        # nbt() gate on a run that never asked the game of it.
        asked = [to_snbt(contents_cases.given(case))
                 for case in contents_cases.BLOCK_ENTITY_CASES]
        asked += [case.make().canonical() for case in contents_cases.STACK_CASES]
        for component in contents.COMPONENTS:
            with self.subTest(component=component):
                self.assertTrue(any(f'"{component}"' in text for text in asked),
                                f"{component} is in no case the probe asks")

    def test_the_two_lectern_witnesses(self):
        witnesses = {each.name: each for each in contents_cases.WITNESSES}
        past = witnesses["w.page_past_book"]
        self.assertEqual((past.section, past.block, past.effect),
                         ("block_entity", LECTERN, ("set", "Page", "14")))
        given = parse_snbt(past.given)
        self.assertEqual((Book.read(given["Book"]).pages, int(given["Page"])), (15, 20))
        unresolved = witnesses["w.book_no_resolved"]
        given = parse_snbt(unresolved.given)
        verb, path, value = unresolved.effect
        self.assertEqual((unresolved.block, verb, path),
                         (LECTERN, "kept", f"Book/components/{WRITTEN}"))
        content = given["Book"]["components"][WRITTEN]
        self.assertNotIn("resolved", content)
        self.assertEqual(to_snbt(content), value)
        for each in (past, unresolved):
            self.assertEqual(to_snbt(parse_snbt(each.given)), each.given)


class GameTests(unittest.TestCase):
    """What both games did with the lectern cases and witnesses, as
    ``fixtures/contents.json`` holds it once ``tools/probe_contents.py`` has
    vendored them."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = contents_cases.read_contents()

    def test_the_table_read_the_book_components(self):
        self.assertEqual(contents_facts.COMPONENTS, COMPONENTS)

    def test_every_lectern_case_is_saved_and_read_as_its_value(self):
        cases = [case for case in contents_cases.BLOCK_ENTITY_CASES
                 if case.name.startswith("lectern.")]
        self.assertEqual(len(cases), 16)
        for case in cases:
            value = case.make()
            answer = self.fixture.block_entities.get(case.name)
            self.assertIsNotNone(answer, f"{case.name} has been asked of the game")
            self.assertEqual(sorted(answer.game), list(contents_facts.PROBED_VERSIONS))
            for version, text in answer.game.items():
                with self.subTest(case=case.name, version=version):
                    self.assertEqual(text, to_snbt(value.nbt(version)))
                    self.assertEqual(answer.signal[version], value.signal())
                    self.assertEqual(Contents.read(stored(parse_snbt(text)), version),
                                     value)

    def test_a_page_past_the_book_comes_back_at_its_last(self):
        answer = self.fixture.witnesses["w.page_past_book"]
        for version, text in answer.game.items():
            with self.subTest(version=version):
                saved = parse_snbt(text)
                self.assertEqual(int(saved["Page"]), 14)
                self.assertEqual(Contents.read(stored(saved), version),
                                 Contents.lectern(Book.read(saved["Book"]), 14))

    def test_a_book_not_resolved_comes_back_as_given(self):
        """The probe loads a block entity with no ``ServerLevel``, where
        ``resolveBook`` does nothing."""
        answer = self.fixture.witnesses["w.book_no_resolved"]
        given = parse_snbt(answer.given)
        self.assertEqual(sorted(answer.game), list(contents_facts.PROBED_VERSIONS))
        for version, text in answer.game.items():
            with self.subTest(version=version):
                saved = parse_snbt(text)
                self.assertEqual(to_snbt(saved["Book"]), to_snbt(given["Book"]))
                self.assertTrue(Contents.read(stored(saved), version).raw)


if __name__ == "__main__":
    unittest.main()
