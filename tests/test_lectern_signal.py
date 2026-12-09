"""The lectern in the static signal model: what a comparator reads of it
(``redstone.ANALOG_RULES``' ``"lectern"``), its rest rule
(``redstone.LECTERN_RESTS``) and its place in a settle.

The arithmetic is the game's ``LecternBlockEntity.getRedstoneSignal``
(javap, 26.3): ``f`` the page over the pages less one, or 1 for a book of
one page or none, then ``floor(14 f) + 1`` with a book and ``+ 0`` without,
every step in float32; ``LecternBlock.getAnalogOutputSignal`` gives it only
where the state says ``has_book``, and 0 otherwise. ``loadAdditional``
clamps ``Page`` to the book's pages. The lectern sweeps of
``tools/probe_redstone.py`` hold the same answers to the game.
"""

import importlib
import os
import sys
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.redstone import (
    ANALOG_RULES,
    LECTERN_RESTS,
    Unjudged,
    Unknown,
    analog_signal,
    next_update,
    rest_outputs,
    rest_state,
    settle,
)
from heaton_voxel.snbt import parse_snbt

O = (0, 0, 0)
STONE = "minecraft:stone"
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools")


def lectern(*, has_book=True, powered=False, facing="north") -> str:
    return (f"minecraft:lectern[facing={facing},has_book={str(has_book).lower()},"
            f"powered={str(powered).lower()}]")


def book(pages: int, *, writable=False) -> str:
    """A book as ``craft.contents.Book`` writes one, as SNBT."""
    listed = ",".join(f'{{raw:"{n}"}}' for n in range(1, pages + 1))
    if writable:
        return (f'{{components:{{"minecraft:writable_book_content":{{pages:[{listed}]}}}},'
                f'count:1,id:"minecraft:writable_book"}}')
    return (f'{{components:{{"minecraft:written_book_content":{{author:"Heaton Voxel",'
            f'pages:[{listed}],resolved:1b,title:{{raw:"Book"}}}}}},count:1,'
            f'id:"minecraft:written_book"}}')


def written(*, title='{raw:"Book"}', generation=None,
            pages=('"1"', '"2"', '"3"')) -> str:
    """A ``Book`` entry: a written book of ``pages`` (SNBT texts), titled
    ``title`` (SNBT), with a ``generation`` where one is given."""
    held = f"generation:{generation}," if generation is not None else ""
    return ('Book:{components:{"minecraft:written_book_content":{author:"a",'
            f'{held}pages:[{",".join(pages)}],title:{title}}}}},count:1,'
            'id:"minecraft:written_book"}')


def tile(pages=None, page=None, *, writable=False, extra=""):
    parts = ['id:"minecraft:lectern"']
    if pages is not None:
        parts.append(f"Book:{book(pages, writable=writable)}")
    if page is not None:
        parts.append(f"Page:{page}")
    if extra:
        parts.append(extra)
    return parse_snbt("{" + ",".join(parts) + "}")


def reads(state=None, stored=None, **kwargs):
    """What a comparator reads of a lectern at ``O`` holding ``stored``."""
    tiles = {} if stored is None else {O: stored}
    view = PlanView.of({O: state or lectern()}, block_entities=tiles, **kwargs)
    return analog_signal(view, O, "north")


class AnalogTests(unittest.TestCase):

    def test_the_lectern_has_a_rule_and_is_no_longer_unruled(self):
        self.assertEqual(ANALOG_RULES["LecternBlock"], "lectern")
        self.assertNotIn("LecternBlock", redstone._ANALOG_UNRULED)

    def test_with_no_book_in_its_state_it_reads_0_whatever_it_holds(self):
        for stored in (None, tile(), tile(15, 7)):
            with self.subTest(stored=stored):
                self.assertEqual(reads(lectern(has_book=False), stored), 0)

    def test_a_book_in_its_state_and_none_held_reads_14(self):
        """The fresh block entity the game makes where none is stored, and
        one stored with no ``Book``: no book, no pages, ``f`` 1."""
        self.assertEqual(reads(lectern(), None), 14)
        self.assertEqual(reads(lectern(), tile()), 14)
        self.assertEqual(reads(lectern(), tile(page=3)), 14)

    def test_fifteen_pages_read_each_page_plus_one(self):
        for page in range(15):
            with self.subTest(page=page):
                self.assertEqual(reads(lectern(), tile(15, page)), page + 1)

    def test_eight_pages_read_every_other_level(self):
        self.assertEqual([reads(lectern(), tile(8, page)) for page in range(8)],
                         [1, 3, 5, 7, 9, 11, 13, 15])

    def test_from_sixteen_pages_two_pages_share_a_reading(self):
        self.assertEqual(reads(lectern(), tile(16, 0)), 1)
        self.assertEqual(reads(lectern(), tile(16, 1)), 1)
        self.assertEqual(reads(lectern(), tile(16, 15)), 15)

    def test_a_book_of_one_page_or_none_reads_15(self):
        self.assertEqual(reads(lectern(), tile(1, 0)), 15)
        self.assertEqual(reads(lectern(), tile(0, 0, writable=True)), 15)

    def test_a_writable_book_reads_as_a_written_one(self):
        self.assertEqual(reads(lectern(), tile(15, 4, writable=True)), 5)

    def test_a_page_outside_the_book_is_clamped_as_the_load_clamps_it(self):
        self.assertEqual(reads(lectern(), tile(15, 15)), 15)
        self.assertEqual(reads(lectern(), tile(15, 40)), 15)
        self.assertEqual(reads(lectern(), tile(15, -1)), 1)
        self.assertEqual(reads(lectern(), tile(15)), 1)

    def test_the_float32_arithmetic_agrees_with_exact_arithmetic_on_every_book(self):
        """The game's steps are float32 and the model's are too; over every
        page of every book up to 1,200 pages the two agree with exact
        arithmetic, so no book a lectern holds tells them apart, and this
        is an agreement check, not a test of the rounding."""
        from fractions import Fraction
        for pages in range(2, 1201):
            for page in range(pages):
                exact = int(Fraction(page * 14, pages - 1)) + 1
                self.assertEqual(redstone._lectern_signal(page, pages), exact,
                                 (page, pages))
        self.assertEqual(redstone._lectern_signal(0, 0, False), 14)
        self.assertEqual(redstone._lectern_signal(0, 1), 15)

    def test_what_cannot_be_read_is_unknown_never_a_guess(self):
        cases = {
            "a page stored as a byte": tile(15, "2b"),
            "a component it does not read": tile(extra=(
                'Book:{components:{"minecraft:written_book_content":{author:"a",'
                'pages:[],title:{raw:"t"}},"minecraft:custom_name":"x"},count:1,'
                'id:"minecraft:written_book"}')),
            "a writable book past its pages and its page length": tile(extra=(
                'Book:{components:{"minecraft:writable_book_content":{pages:['
                + ",".join(['"' + "p" * 1025 + '"'] + ['"x"'] * 101)
                + ']}},count:1,id:"minecraft:writable_book"}')),
            "a written page past what this reader reads": tile(extra=(
                written(pages=['"' + "p" * 1025 + '"', '"2"']))),
            "a filtered written page past it": tile(extra=(
                written(pages=['{raw:"1",filtered:"' + "p" * 1025 + '"}', '{raw:"2"}']))),
            "a page that is no plain text": tile(extra=(
                'Book:{components:{"minecraft:written_book_content":{author:"a",'
                'pages:[{raw:1}],title:{raw:"t"}}},count:1,id:"minecraft:written_book"}')),
            "a book that is no book": tile(extra='Book:{count:1,id:"minecraft:stone"}'),
            "a stack of two": tile(extra=(
                'Book:{components:{"minecraft:writable_book_content":{pages:[]}},'
                'count:2,id:"minecraft:writable_book"}')),
            "a block entity of another type": parse_snbt('{id:"minecraft:chest"}'),
        }
        for words, stored in cases.items():
            with self.subTest(words):
                self.assertIsInstance(reads(lectern(), stored), Unknown)

    def test_a_count_the_codec_reads_as_1_is_read(self):
        """``ItemStack.CODEC`` reads a missing count as 1 and a count of
        any whole-number tag by its value; another count is unknown, its
        reason naming the tag stored."""
        def stored(count: str) -> str:
            return ('Book:{components:{"minecraft:writable_book_content":'
                    '{pages:[{raw:"1"},{raw:"2"},{raw:"3"}]}},' + count
                    + 'id:"minecraft:writable_book"},Page:1')
        for count in ("", "count:1b,", "count:1s,", "count:1,", "count:1L,"):
            with self.subTest(count=count):
                self.assertEqual(reads(lectern(), tile(extra=stored(count))), 8)
        for count, words in (("count:2b,", "TagByte 2"), ("count:1.0f,", "TagFloat 1.0")):
            with self.subTest(count=count):
                found = reads(lectern(), tile(extra=stored(count)))
                self.assertIsInstance(found, Unknown)
                self.assertIn(words, found.reason)

    def test_a_written_book_has_no_page_limit(self):
        """``WrittenBookContent.pagesCodec`` is a plain ``listOf()``."""
        self.assertEqual(reads(lectern(), tile(150, 74)), 7)
        self.assertEqual(reads(lectern(), tile(150, 149)), 15)

    def test_a_written_book_whose_raw_title_runs_past_32_units_is_no_book(self):
        """``Codec.string(0, 32)``: the game loads such a stack with no
        content, and the lectern, its state saying ``has_book``, reads 14."""
        for title, wanted in (("t" * 32, 8), ("t" * 33, 14), ("t" * 40, 14),
                              ("\U0001F600" * 16, 8), ("\U0001F600" * 17, 14)):
            with self.subTest(units=redstone._units(title.encode().decode(
                    "unicode_escape"))):
                for form in (f'"{title}"', f'{{raw:"{title}"}}'):
                    self.assertEqual(reads(lectern(), tile(
                        page=1, extra=written(title=form))), wanted)

    def test_a_filtered_title_past_32_units_is_dropped_and_the_book_read(self):
        self.assertEqual(reads(lectern(), tile(page=1, extra=written(
            title='{raw:"Book",filtered:"' + "t" * 33 + '"}'))), 8)

    def test_a_generation_outside_the_codecs_range_keeps_the_book(self):
        """``intRange(0, 3)``'s error carries the value as its partial,
        which the load keeps: the game read generation 4 and 7 page for
        page."""
        for generation in (0, 3, 4, 7, -1):
            with self.subTest(generation=generation):
                self.assertEqual(reads(lectern(), tile(page=1, extra=written(
                    generation=generation))), 8)

    def test_a_writable_book_past_100_pages_reads_its_first_100(self):
        self.assertEqual(reads(lectern(), tile(100, 50, writable=True)), 8)
        self.assertEqual(reads(lectern(), tile(101, 99, writable=True)), 15)
        # 57 of 115 pages would read 8; of the 100 the codec keeps, 9.
        self.assertEqual(reads(lectern(), tile(115, 57, writable=True)), 9)

    def test_a_writable_page_past_1024_units_is_left_out(self):
        def pages(first: str) -> str:
            # An NBT list is of one type, so the rest are of the first's.
            rest = (['{raw:"2"}', '{raw:"3"}'] if first.startswith("{")
                    else ['"2"', '"3"'])
            return ('Book:{components:{"minecraft:writable_book_content":{pages:['
                    + ",".join([first, *rest])
                    + ']}},count:1,id:"minecraft:writable_book"}')
        # Kept: three pages, page 1 reads 8.
        self.assertEqual(reads(lectern(), tile(page=1, extra=pages(
            '"' + "p" * 1024 + '"'))), 8)
        # Left out: two pages, page 1 the last, 15; page 0 still 1.
        self.assertEqual(reads(lectern(), tile(page=1, extra=pages(
            '{raw:"' + "p" * 1025 + '"}'))), 15)
        self.assertEqual(reads(lectern(), tile(page=0, extra=pages(
            '"' + "p" * 1025 + '"'))), 1)
        # Its filtered text alone past it: dropped, the page kept.
        self.assertEqual(reads(lectern(), tile(page=1, extra=pages(
            '{raw:"1",filtered:"' + "p" * 1025 + '"}'))), 8)

    def test_a_block_entity_the_view_did_not_read_is_unknown(self):
        class Unread:
            """A plan whose block entities were not read."""

            def __init__(self, view):
                self._view = view

            def __getattr__(self, name):
                return getattr(self._view, name)

            def block_entity(self, cell):
                return None

            def block_entity_why(self, cell):
                return "its chunk was not read"

        found = analog_signal(Unread(PlanView.of({O: lectern()})), O, "north")
        self.assertIsInstance(found, Unknown)
        self.assertIn("its chunk was not read", found.reason)

    def test_a_comparator_reads_the_page_through_a_conductor(self):
        cells = {(-1, 0, 0): lectern(), O: STONE,
                 (1, 0, 0): "minecraft:comparator[facing=west,mode=compare,powered=false]",
                 (-1, -1, 0): STONE, (0, -1, 0): STONE, (1, -1, 0): STONE}
        view = PlanView.of(cells, block_entities={(-1, 0, 0): tile(15, 6)})
        self.assertEqual(redstone.comparator_output(view, (1, 0, 0)), 7)


class RestTests(unittest.TestCase):

    def test_the_table_is_its_own(self):
        self.assertEqual(dict(LECTERN_RESTS), {"LecternBlock": "lectern"})
        self.assertIn("LECTERN_RESTS", redstone.__all__)
        for table in (redstone.FAMILIES, redstone.CONTAINER_RESTS,
                      redstone.ARM_RESTS, redstone.SENSOR_RESTS, redstone.BULB_RESTS):
            self.assertEqual(set(table) & set(LECTERN_RESTS), set())

    def test_unpowered_it_is_at_rest_by_every_update(self):
        found = next_update(PlanView.of({O: lectern()}), O)
        self.assertNotIsInstance(found, Unjudged)
        self.assertTrue(found.at_rest)
        self.assertEqual(found.note, ())

    def test_stored_powered_it_is_stuck(self):
        found = next_update(PlanView.of({O: lectern(powered=True)}), O)
        self.assertTrue(found.at_rest)
        self.assertEqual(found.note[:2], ("stuck", O))
        report = rest_state(PlanView.of({O: lectern(powered=True)}))
        self.assertEqual([fault.cell for fault in report.faults], [O])
        self.assertEqual(report.faults[0].kind, "stuck")

    def test_a_report_counts_it(self):
        report = rest_state(PlanView.of({O: lectern(), (2, 0, 0): lectern()}))
        self.assertEqual(report.judged, 2)
        self.assertEqual(report.faults, ())
        self.assertTrue(report.text().startswith("read 2 cells: 2 lecterns; 0 others"))
        self.assertIn("a lectern", redstone._JUDGED_WORDS)


class SettleTests(unittest.TestCase):

    def cells(self, powered=False):
        return {(-1, 0, 0): lectern(powered=powered),
                O: "minecraft:comparator[facing=west,mode=compare,powered=false]",
                (1, 0, 0): "minecraft:redstone_lamp[lit=false]",
                (-1, -1, 0): STONE, (0, -1, 0): STONE, (1, -1, 0): STONE}

    def test_a_comparator_reading_a_lectern_settles_to_its_page(self):
        tiles = {(-1, 0, 0): tile(15, 9), O: parse_snbt(
            '{id:"minecraft:comparator",OutputSignal:0}')}
        view = PlanView.of(self.cells(), block_entities=tiles)
        found = settle(view, sorted(self.cells()))
        self.assertEqual(dict(found.outputs)[O], 10)
        self.assertEqual(found.states[(1, 0, 0)],
                         BlockState.parse("minecraft:redstone_lamp[lit=true]"))
        self.assertEqual(rest_outputs(view, sorted(self.cells())), {O: 10})

    def test_a_lectern_stored_powered_is_held_and_named(self):
        cells = self.cells(powered=True)
        found = settle(PlanView.of(cells, block_entities={(-1, 0, 0): tile(15, 0)}),
                       sorted(cells))
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertIn((-1, 0, 0), named)
        self.assertIn("settling does not follow", named[(-1, 0, 0)])
        self.assertNotIn((-1, 0, 0), found.states)


class NetTests(unittest.TestCase):
    """A lectern as a net's source (``redstone.other_pages``): tried at
    each page of its book that reads otherwise, the way a daylight detector
    is tried at its other reading, so a net that starts at a lectern is
    judged, unreached where no page changes its load."""

    LECTERN = (-2, 0, 0)

    def line(self, dust: int):
        """A lectern facing east read through stone by a comparator, then
        ``dust`` cells of dust and a lamp, all on stone."""
        cells = {self.LECTERN: lectern(facing="east"), (-1, 0, 0): STONE,
                 O: "minecraft:comparator[facing=west,mode=compare,powered=false]"}
        for n in range(dust):
            cells[(1 + n, 0, 0)] = "minecraft:redstone_wire"
        cells[(1 + dust, 0, 0)] = "minecraft:redstone_lamp[lit=false]"
        for x, _, z in list(cells):
            cells[(x, -1, z)] = STONE
        return cells

    def view(self, cells, stored):
        return PlanView.of(cells, block_entities={
            self.LECTERN: stored,
            O: parse_snbt('{id:"minecraft:comparator",OutputSignal:0}')})

    def test_each_other_reading_is_tried_once_at_its_nearest_page(self):
        view = self.view(self.line(2), tile(15, 7))
        found = redstone.other_pages(view, self.LECTERN)
        pages = [int(each[1]["Page"]) for each in found]
        self.assertEqual(pages, [8, 6, 9, 5, 10, 4, 11, 3, 12, 2, 13, 1, 14, 0])
        for state, stored in found:
            self.assertEqual(state, BlockState.parse(lectern(facing="east")))
            self.assertEqual(stored["Book"], tile(15)["Book"])
        # Eight pages read every other level, so each page is a reading;
        # sixteen share two pages a reading at 1, which is tried once.
        self.assertEqual(len(redstone.other_pages(self.view(self.line(2), tile(8, 0)),
                                                  self.LECTERN)), 7)
        sixteen = redstone.other_pages(self.view(self.line(2), tile(16, 1)),
                                       self.LECTERN)
        self.assertEqual(len(sixteen), 14)
        self.assertNotIn(0, [int(each[1]["Page"]) for each in sixteen])
        # The view's own block entity is left as it stands.
        stored = tile(15, 7)
        redstone.other_pages(self.view(self.line(2), stored), self.LECTERN)
        self.assertEqual(int(stored["Page"]), 7)

    def test_a_lectern_no_page_moves_is_refused_by_name(self):
        cells = self.line(2)
        for stored, words in ((tile(1, 0), "a book of 1 page"),
                              (tile(), "no book in its block entity")):
            with self.subTest(words=words):
                with self.assertRaises(redstone.NBTError) as caught:
                    redstone.other_pages(self.view(cells, stored), self.LECTERN)
                self.assertIn(words, str(caught.exception))
        for state, words in ((lectern(has_book=False, facing="east"), "no book by its state"),
                             (lectern(powered=True, facing="east"), "stored powered"),
                             (STONE, "only of a lectern")):
            with self.subTest(words=words):
                cells[self.LECTERN] = state
                with self.assertRaises(redstone.NBTError) as caught:
                    redstone.other_pages(self.view(cells, tile(15, 7)), self.LECTERN)
                self.assertIn(words, str(caught.exception))

    def test_a_load_some_page_changes_is_reached(self):
        """Two dust from a comparator reading 1 at page 0 of two: the lamp
        is dark at rest and lit at page 1, which reads 15. One dust: the
        lamp is lit at every page, so it is unreached."""
        for page in (0, 1):
            with self.subTest(page=page):
                cells = self.line(2)
                self.assertEqual(redstone.unreached(
                    self.view(cells, tile(2, page)), [("dial", [self.LECTERN], [(3, 0, 0)])],
                    cells=sorted(cells)), [])
                cells = self.line(1)
                found = redstone.unreached(
                    self.view(cells, tile(2, page)), [("dial", [self.LECTERN], [(2, 0, 0)])],
                    cells=sorted(cells))
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [("unreached", (2, 0, 0))])
                self.assertIn("the lectern at (-2, 0, 0) turned to each page that "
                              "reads otherwise", found[0].reason)

    def test_a_lamp_lit_at_one_page_alone_is_reached_from_every_other(self):
        """A comparator in subtract mode reading the lectern, its side held
        at 8 by a block of redstone through dust: lit only past page 7 of
        15, so from page 0 only a far page lights it."""
        cells = {self.LECTERN: lectern(facing="east"), (-1, 0, 0): STONE,
                 O: "minecraft:comparator[facing=west,mode=subtract,powered=false]",
                 (1, 0, 0): "minecraft:redstone_lamp[lit=false]"}
        side = [(0, 0, 1 + n) for n in range(7)]
        for cell in side:
            cells[cell] = "minecraft:redstone_wire"
        cells[(0, 0, 8)] = "minecraft:redstone_block"
        for x, _, z in list(cells):
            cells[(x, -1, z)] = STONE
        view = self.view(cells, tile(15, 0))
        self.assertEqual(redstone.unreached(view, [("dial", [self.LECTERN], [(1, 0, 0)])],
                                            cells=sorted(cells)), [])

    def test_a_cell_reading_the_lectern_s_signal_is_unjudged(self):
        """A lamp beside the lectern meets the page turn's pulse."""
        cells = {O: lectern(), (1, 0, 0): "minecraft:redstone_lamp[lit=false]",
                 (0, -1, 0): STONE, (1, -1, 0): STONE}
        view = PlanView.of(cells, block_entities={O: tile(15, 3)})
        found = redstone.unreached(view, [("n", [O], [(1, 0, 0)])], cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (1, 0, 0))])
        self.assertIn("a page turned powers for 2 ticks", found[0].reason)

    def test_an_observer_watching_a_turned_lectern_fires(self):
        """A page turned powers the lectern for 2 ticks, which changes its
        state: an observer watching it fires, so the lamp behind the
        observer is unjudged, never unreached."""
        cells = {O: lectern(), (1, 0, 0): "minecraft:observer[facing=west,powered=false]",
                 (2, 0, 0): "minecraft:redstone_lamp[lit=false]",
                 (0, -1, 0): STONE, (1, -1, 0): STONE, (2, -1, 0): STONE}
        view = PlanView.of(cells, block_entities={O: tile(15, 3)})
        found = redstone.unreached(view, [("n", [O], [(2, 0, 0)])], cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (2, 0, 0))])
        self.assertIn(f"the observer at (1, 0, 0) watches {O}", found[0].reason)

    def test_a_loop_a_turned_page_reaches_is_disturbed(self):
        """A comparator in subtract mode reading the lectern, its side held
        at 15 by a block of redstone through a line of dust its own output
        runs into: a loop the page's edge reaches, so unknown, as a loop a
        thrown lever reaches is, though no page moves its output."""
        cells = {self.LECTERN: lectern(facing="east"), (-1, 0, 0): STONE,
                 O: "minecraft:comparator[facing=west,mode=subtract,powered=false]",
                 (1, 0, 0): "minecraft:redstone_wire[power=13,south=side,west=side]",
                 (1, 0, 1): "minecraft:redstone_wire[power=14,north=side,west=side]",
                 (0, 0, 1): "minecraft:redstone_wire[east=side,north=side,power=15,west=side]",
                 (-1, 0, 1): "minecraft:redstone_block"}
        for x, _, z in list(cells):
            cells[(x, -1, z)] = STONE
        view = self.view(cells, tile(15, 0))
        self.assertEqual(rest_state(view).faults, ())
        found = redstone.unreached(view, [("dial", [self.LECTERN], [(1, 0, 0)])],
                                   cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (1, 0, 0))])
        self.assertIn("a clock or a latch", found[0].reason)

    def test_a_source_no_page_moves_is_named_and_its_sinks_unjudged(self):
        cells = self.line(2)
        found = redstone.unreached(self.view(cells, tile(1, 0)),
                                   [("dial", [self.LECTERN], [(3, 0, 0)])],
                                   cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", self.LECTERN), ("unjudged", (3, 0, 0))])
        self.assertIn("no page of the lectern is tried here", found[0].reason)

    def test_the_rest_settle_reads_the_lectern_as_stored(self):
        """Trying the pages leaves the settle at rest as it was: the turned
        block entity is the trial's alone."""
        cells = self.line(2)
        view = self.view(cells, tile(2, 0))
        trial = redstone.Trial("dial", tuple(
            redstone.Driver(self.LECTERN, *other)
            for other in redstone.other_pages(view, self.LECTERN)), ((3, 0, 0),))
        report = redstone.reach(view, sorted(cells), [trial])
        self.assertEqual([(each.rest, each.active, each.reached) for each in report.reaches],
                         [("dark", "lit", True)])
        self.assertEqual(settle(view, sorted(cells)).states[(3, 0, 0)],
                         BlockState.parse("minecraft:redstone_lamp[lit=false]"))

    def test_the_book_key_lamp_is_judged_at_every_pair_and_its_twin_refused(self):
        """BookKey's lamp layout: reached at every (page, key) of its truth
        table, and its twin -- a relay turned round -- unreached."""
        from heaton_voxel.craft.build.machines.bookkey import BookKey

        def findings(circuit):
            cells, tiles = {}, {}
            for part in circuit.parts:
                cells.update(part.cells)
                if part.contents is not None:
                    tiles.update(dict.fromkeys(part.cells, part.contents.tag()))
            nets = [(net.name, net.sources, net.sinks) for net in circuit.nets]
            return redstone.unreached(PlanView.of(cells, block_entities=tiles),
                                      nets, cells=sorted(cells))

        def lamp(page, key):
            return BookKey("lamp", pages=15, key=key, page=page,
                           casing=STONE, face=STONE)

        for page, key in ((0, 0), (7, 7), (14, 14), (0, 1), (1, 0), (7, 8),
                          (8, 7), (0, 14), (14, 0)):
            with self.subTest(page=page, key=key):
                self.assertEqual(findings(lamp(page, key).circuit()), [])
        self.assertEqual([each.kind for each in findings(lamp(7, 7).twin())],
                         ["unreached"])

    def test_the_driver_carries_its_block_entity_through_a_trial(self):
        driver = redstone.Driver(self.LECTERN, BlockState.parse(lectern()))
        self.assertIsNone(driver.tile)
        with self.assertRaises(redstone.NBTError):
            redstone.reach(self.view(self.line(2), tile(2, 0)), sorted(self.line(2)),
                           [("dial", [redstone.Driver(self.LECTERN,
                                                      BlockState.parse(lectern()),
                                                      "Page:1")], [(3, 0, 0)])])


class ProbeTests(unittest.TestCase):
    """The lectern sweeps the probe asks the game, held here to the model
    with no game: each is new until a run vendors it, and the model answers
    every question it asks."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, _TOOLS)
        try:
            cls.probe = importlib.import_module("probe_redstone")
        finally:
            sys.path.remove(_TOOLS)

    def test_the_sweeps_are_sweeps(self):
        from fixtures import redstone_cases
        for sweep in ("lectern_analog", "lectern_settle"):
            self.assertIn(sweep, redstone_cases.SWEEPS)
        self.assertIn("lectern_settle", redstone_cases.SETTLE_SWEEPS)

    def test_every_analog_case_carries_its_tile_and_reads_a_number(self):
        from fixtures.redstone_cases import answers
        pools = self.probe.make_pools()
        for index in range(0, self.probe.COUNTS["lectern_analog"], 7):
            made = self.probe.case("lectern_analog", index, pools)
            self.assertIn(O, made.tiles)
            said = answers(PlanView.of(made.cells, block_entities=made.tiles),
                           made.asks, made.center)
            for token, answer in zip(made.asks, said):
                if token.startswith("analog:"):
                    self.assertRegex(answer, r"\A\d+\Z", (index, token))

    def test_a_settle_circuit_settles_and_its_twin_is_not_at_rest(self):
        for number in range(6):
            made = self.probe.lectern_settle_cases(number)
            self.assertEqual([each.kind for each in made], ["rest", "worked", "twin"])
            twin = made[2]
            view = PlanView.of(twin.cells, block_entities=twin.tiles)
            self.assertFalse(next_update(view, twin.lamp).at_rest)


if __name__ == "__main__":
    unittest.main()
