"""Group 12's segment S2: ``Part.stream``, ``Part.bubbles`` and the empty
captured table.

``Part.stream(at, unit=, cell=)`` is one cell of flowing water whose state
is the one the game settled at ``cell`` of the captured unit ``unit``:
``captured.UNITS[unit][3][cell]``, read from the table when the part is
made and never given, since a level alone does not say which layout of
sources made it. A unit or a cell the table lacks is refused, naming the
run that settles the table, and so is a captured state that is a source
(``Part.water``'s) or a bubble column (``Part.bubbles``'s).
``Part.bubbles(at, drag=False)`` is ``minecraft:bubble_column``, written
itself. Both turn, mirror and move as parts do, and go through a
schematic and back with their intent: a stream's capture under
``Streams`` in the schematic's metadata, said only where a circuit holds
one, so every schematic written before keeps its bytes. A bubble column
read back off a world or out of a schematic is ``Part.bubbles``, by its
class; flowing water read off a world is refused, and out of a schematic
is a stream only where its intent names the capture, kept as found
elsewhere, as it always was.

The table the library ships is empty until the capture run writes it
(group 12's G-2), so these tests hand a part a table of their own by
patching ``captured.UNITS`` (:func:`captured_table`), as every test that
makes a stream does; the refusal of a unit the table lacks is asked with
a digest no table holds (:data:`NO_UNIT`), so it stands after G-2.
Nothing here starts the game: a stream meets it in ``ItemStream`` and
``BubbleLift``, a column in ``BubbleLift`` (``SLICE_MET``).
"""

from __future__ import annotations

import copy
import gzip
import hashlib
import os
import pickle
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from heaton_voxel.craft.build.machines import captured, parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _inferred,
    _plain,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TagCompound, TagIntArray,  # noqa: E402
                              TagString)
from tests.machine_scene import MachineSceneCase  # noqa: E402

AT = (2, -1, 5)
STONE = "minecraft:smooth_stone"
SOUL_SAND = "minecraft:soul_sand"
MAGMA = "minecraft:magma_block"
COLUMN = "minecraft:bubble_column"

#: The run every refusal of a unit or a cell the table lacks names.
CAPTURES_RUN = ("python tools/probe_machines.py --version 26.4.1 --family "
                "captures")

#: A captured unit of this test's own, no game's: a digest of words, so no
#: capture run ever writes it.
UNIT = hashlib.sha256(b"group 12's test unit, settled by no game").hexdigest()

#: A digest no table holds, the shipped one included once the capture run
#: has written it.
NO_UNIT = hashlib.sha256(
    b"group 12's test: a unit nobody captured").hexdigest()

#: The test unit's flowing cells and their states, as ``str(BlockState)``
#: gives them: two flows, a fall and a fall at a level over 8.
FLOWS = {(0, 1, 0): "minecraft:water[level=7]",
         (1, 1, 0): "minecraft:water[level=6]",
         (2, 1, 0): "minecraft:water[level=8]",
         (3, 1, 0): "minecraft:water[level=12]"}

#: Cells of the test unit whose captured state no stream takes.
SOURCE_CELL = (5, 1, 0)
COLUMN_CELL = (6, 1, 0)
STONE_CELL = (7, 1, 0)

#: The table the tests hand a part: one unit, in the shape the module's
#: docstring gives -- ``(rule, step, counts, {cell: state text})``.
TABLE = {UNIT: ("ItemStream", (7, 1, 0), (1, 2, 3), {
    **FLOWS,
    SOURCE_CELL: "minecraft:water[level=0]",
    COLUMN_CELL: "minecraft:bubble_column[drag=false]",
    STONE_CELL: "minecraft:stone"})}


def captured_table(table=None, game="26.4.1"):
    """``captured.UNITS`` and ``captured.GAME`` patched to ``table`` (by
    default :data:`TABLE`) for a ``with`` block or a decorator: the one way
    a test hands a part a table."""
    return mock.patch.multiple(captured, UNITS=TABLE if table is None
                               else table, GAME=game)


def stream(at=AT, cell=(0, 1, 0)) -> Part:
    """A stream of the test unit at ``at``; call it with the table
    patched."""
    return Part.stream(at, unit=UNIT, cell=cell)


#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))


def water_circuit() -> Circuit:
    """A run of water on a stone floor -- a source, a flow, a fall and a
    flow at its foot -- and a bubble column pushing up over soul sand and
    one dragging down over a magma block: both kinds, and a source beside
    them. Call it with the table patched."""
    floor = [Part.block((a, -1, 0), STONE) for a in range(6)]
    return Circuit(floor + [
        Part.water((0, 0, 0)),
        stream((1, 0, 0), (0, 1, 0)),
        stream((2, 0, 0), (2, 1, 0)),
        stream((3, 0, 0), (1, 1, 0)),
        Part.block((4, 0, 0), SOUL_SAND), Part.bubbles((4, 1, 0)),
        Part.block((5, 0, 0), MAGMA), Part.bubbles((5, 1, 0), drag=True),
    ], name="water")


#: ``water_circuit()``'s layout digest, read 2026-12-20 off the code that
#: brought the two parts: the layout text is its blocks', so it holds no
#: unit and no captured cell, and a stream's says its level alone.
WATER_LAYOUT = ("a7fd762d8ba74a205c549f21edaeb639"
                "dc7859ba493e43001b6635ff6f158a13")


def digest_of(c: Circuit, directory: str) -> str:
    """The sha256 of ``c``'s schematic and its eight frames', uncompressed
    (the gzip header moves with the Python version)."""
    path = os.path.join(directory, "c.schem")
    digest = hashlib.sha256()
    for placed in [c] + [c.turned(frame) for frame in FRAMES]:
        placed.to_schematic(5141).save(path)
        with open(path, "rb") as handle:
            digest.update(gzip.decompress(handle.read()))
    return digest.hexdigest()


class Words:
    def refused(self, kind, make, words):
        with self.assertRaises(kind) as caught:
            make()
        self.assertEqual(str(caught.exception), words)

    def refused_in(self, kind, make, *fragments):
        with self.assertRaises(kind) as caught:
            make()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))


class KindTests(unittest.TestCase):
    def test_the_two_kinds_are_appended(self):
        self.assertEqual(PART_KINDS[-8:-6], ("stream", "bubbles"))
        self.assertEqual(PART_KINDS[-9], "tnt", "group 11's, before them")
        self.assertEqual(PART_KINDS[-6:-4], ("lava", "turf"),
                         "group 14's, after them")
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"),
                         "group 15's, after those")
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's, after those")

    def test_the_empty_table_ships(self):
        """The table the library ships before the capture run: data alone,
        a leaf that imports nothing, binding ``GAME`` and ``UNITS`` once
        each."""
        import ast
        import inspect
        source = inspect.getsource(captured)
        tree = ast.parse(source)
        self.assertFalse([node for node in ast.walk(tree)
                          if isinstance(node, (ast.Import, ast.ImportFrom))],
                         "a leaf imports nothing")
        bound = [target.id for node in tree.body
                 if isinstance(node, ast.Assign)
                 for target in node.targets]
        self.assertEqual(sorted(bound), ["GAME", "UNITS"])
        self.assertTrue(captured.GAME is None or captured.GAME == "26.4.1")
        self.assertIsInstance(captured.UNITS, dict)


class StreamPartTests(Words, unittest.TestCase):
    """The stream: flowing water at the state its capture holds."""

    def test_it_writes_its_captured_state(self):
        with captured_table():
            for cell, text in FLOWS.items():
                with self.subTest(cell=cell):
                    part = stream(AT, cell)
                    self.assertEqual((part.kind, part.at), ("stream", AT))
                    self.assertEqual({at: str(state) for at, state
                                      in part.cells.items()}, {AT: text})
                    self.assertIs(part.cells[AT].canonical(),
                                  part.cells[AT])
                    self.assertEqual(dict(part.intent),
                                     {"unit": UNIT, "cell": cell})
                    self.assertIsNone(part.contents)
                    self.assertIsNone(part.occupant)
                    self.assertFalse(part.casing)

    def test_its_state_is_read_when_it_is_made(self):
        """No state is an argument: the table asked is the one patched in
        when the part is made, and the same words under another table make
        another state."""
        other = {UNIT: ("ItemStream", (7, 1, 0), (1, 2, 3),
                        {(0, 1, 0): "minecraft:water[level=3]"})}
        with captured_table():
            first = stream()
        with captured_table(other):
            second = stream()
        self.assertEqual(str(first.cells[AT]), "minecraft:water[level=7]")
        self.assertEqual(str(second.cells[AT]), "minecraft:water[level=3]")
        self.assertNotEqual(first, second)
        self.assertEqual(first.intent, second.intent)
        self.refused_in(TypeError,
                        lambda: Part.stream(AT, unit=UNIT, cell=(0, 1, 0),
                                            state="minecraft:water"),
                        "Part.stream takes unit= and cell=", "no state=")

    def test_its_words(self):
        with captured_table():
            self.assertEqual(
                repr(stream()),
                f"Part.stream((2, -1, 5), unit={UNIT!r}, cell=(0, 1, 0))")
            self.assertEqual(stream().describe(),
                             f"flowing water at (2, -1, 5), level 7, cell "
                             f"(0, 1, 0) of capture {UNIT[:12]}")
            self.assertEqual(stream(cell=(2, 1, 0)).describe(),
                             f"falling water at (2, -1, 5), cell (2, 1, 0) "
                             f"of capture {UNIT[:12]}")
            self.assertEqual(stream(cell=(3, 1, 0)).describe(),
                             f"falling water at (2, -1, 5), level 12, cell "
                             f"(3, 1, 0) of capture {UNIT[:12]}")

    def test_a_unit_the_table_lacks_is_refused_naming_the_run(self):
        for table in (None, {}):
            with self.subTest(table=table):
                patch = (captured_table() if table is None
                         else captured_table(table, game=None))
                with patch:
                    self.refused_in(NBTError,
                                    lambda: Part.stream(AT, unit=NO_UNIT,
                                                        cell=(0, 1, 0)),
                                    f"Part.stream's unit {NO_UNIT} is no "
                                    f"captured unit", CAPTURES_RUN)
        # The table the library ships holds no such digest, now or after
        # the capture run.
        self.refused_in(NBTError,
                        lambda: Part.stream(AT, unit=NO_UNIT,
                                            cell=(0, 1, 0)),
                        "is no captured unit", CAPTURES_RUN)

    def test_a_cell_the_unit_lacks_is_refused_naming_the_run(self):
        with captured_table():
            self.refused_in(NBTError, lambda: stream(cell=(0, 9, 0)),
                            "Part.stream's cell (0, 9, 0) is no cell the "
                            "game settled in captured unit "
                            f"{UNIT[:12]}, captured for ItemStream",
                            "(0, 1, 0), (1, 1, 0)", CAPTURES_RUN)

    def test_a_captured_source_or_column_is_refused(self):
        with captured_table():
            self.refused_in(NBTError, lambda: stream(cell=SOURCE_CELL),
                            "minecraft:water[level=0], is still water, a "
                            "source, which is Part.water, never a stream")
            self.refused_in(NBTError, lambda: stream(cell=COLUMN_CELL),
                            "minecraft:bubble_column[drag=false], is a "
                            "bubble column, which is Part.bubbles, never a "
                            "stream")
            self.refused_in(NBTError, lambda: stream(cell=STONE_CELL),
                            "is no flowing water, and a stream is flowing "
                            "water")

    def test_a_captured_value_that_is_no_text_is_refused(self):
        # Only a damaged table holds one: refused naming the cell, the
        # unit and the run that settles the table, never a bare TypeError.
        damaged = {UNIT: TABLE[UNIT][:3] + ({**TABLE[UNIT][3],
                                              (0, 1, 0): 7},)}
        with captured_table(damaged):
            self.refused_in(NBTError, stream,
                            f"gives cell (0, 1, 0) of unit {UNIT[:12]} as 7, "
                            f"which is no block state's text", CAPTURES_RUN)

    def test_a_damaged_entry_is_refused(self):
        # An entry that is no (rule, step, counts, cells) is refused by name,
        # as the writer's _stream_unlaid refuses it, never a raw IndexError
        # or AttributeError.
        for entry in (TABLE[UNIT][:3], TABLE[UNIT][:3] + ([],),
                      list(TABLE[UNIT]), "damaged"):
            with self.subTest(entry=entry), captured_table({UNIT: entry}):
                self.refused_in(NBTError, stream,
                                f"unit {UNIT[:12]} has an entry in the "
                                f"captured table that is damaged",
                                CAPTURES_RUN)

    def test_what_it_takes(self):
        with captured_table():
            self.refused_in(TypeError, lambda: Part.stream(AT, cell=(0, 1, 0)),
                            "Part.stream needs unit=")
            self.refused_in(TypeError, lambda: Part.stream(AT, unit=UNIT),
                            "Part.stream needs cell=")
            self.refused_in(TypeError,
                            lambda: Part.stream(AT, unit=UNIT,
                                                cell=(0, 1, 0),
                                                facing="north"),
                            "Part.stream takes unit= and cell=",
                            "no facing=")
            for unit in ("abc", UNIT.upper(), 7, None):
                with self.subTest(unit=unit):
                    self.refused_in(NBTError,
                                    lambda: Part.stream(AT, unit=unit,
                                                        cell=(0, 1, 0)),
                                    "Part.stream's unit is the 64-hex "
                                    "layout digest of a captured unit")
            self.assertRaises(NBTError,
                              lambda: Part.stream(AT, unit=UNIT, cell="up"))
            self.assertRaises(NBTError,
                              lambda: Part.stream("here", unit=UNIT,
                                                  cell=(0, 1, 0)))

    def test_a_value(self):
        with captured_table():
            part = stream()
            self.assertIs(copy.copy(part), part)
            self.assertIs(copy.deepcopy(part), part)
            self.assertEqual(pickle.loads(pickle.dumps(part)), part)
            self.assertEqual(hash(stream()), hash(part))
            self.assertNotEqual(stream(cell=(1, 1, 0)), part)
            with self.assertRaises(AttributeError):
                part._kind = "water"


class BubblesPartTests(Words, unittest.TestCase):
    """The column: written itself, read back by its class."""

    def test_it_writes_a_column_of_its_drag(self):
        for drag in (False, True):
            with self.subTest(drag=drag):
                part = Part.bubbles(AT, drag=drag)
                self.assertEqual((part.kind, part.at), ("bubbles", AT))
                self.assertEqual(
                    {at: str(state) for at, state in part.cells.items()},
                    {AT: f"{COLUMN}[drag={'true' if drag else 'false'}]"})
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(dict(part.intent), {"drag": drag})
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
        self.assertEqual(Part.bubbles(AT), Part.bubbles(AT, drag=False))

    def test_its_words(self):
        self.assertEqual(repr(Part.bubbles(AT)), "Part.bubbles((2, -1, 5))")
        self.assertEqual(repr(Part.bubbles(AT, drag=True)),
                         "Part.bubbles((2, -1, 5), drag=True)")
        self.assertEqual(Part.bubbles(AT).describe(),
                         "bubble column at (2, -1, 5), pushing up")
        self.assertEqual(Part.bubbles(AT, drag=True).describe(),
                         "bubble column at (2, -1, 5), dragging down")

    def test_what_it_takes(self):
        self.refused_in(NBTError, lambda: Part.bubbles(AT, drag="true"),
                        "Part.bubbles's drag must be True or False")
        self.refused_in(TypeError, lambda: Part.bubbles(AT, facing="up"),
                        "Part.bubbles takes drag=", "no facing=")
        self.refused_in(TypeError, lambda: Part.bubbles(AT, level=3),
                        "Part.bubbles takes drag=", "no level=",
                        "Part.bubbles's arguments are drag=")

    def test_a_value(self):
        part = Part.bubbles(AT, drag=True)
        self.assertIs(copy.copy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertNotEqual(part, Part.bubbles(AT))


class WetTests(unittest.TestCase):
    """``Part.block`` refuses every wet state still, naming the part that
    writes it; a column is read back as its part and a flow as found."""

    def test_part_block_names_the_two(self):
        self.assertEqual(_plain(COLUMN), "use Part.bubbles")
        self.assertEqual(_plain(f"{COLUMN}[drag=true]"), "use Part.bubbles")
        for level in range(1, 16):
            said = _plain(f"minecraft:water[level={level}]")
            self.assertIn("Part.stream", said)
            self.assertIn("Part.water", said)
            self.assertRaises(NBTError, Part.block, AT,
                              f"minecraft:water[level={level}]")
        self.assertRaises(NBTError, Part.block, AT, COLUMN)

    def test_a_column_is_inferred_by_its_class(self):
        self.assertEqual(parts._BUBBLE_CLASS, "BubbleColumnBlock")
        for drag in (False, True):
            state = f"{COLUMN}[drag={'true' if drag else 'false'}]"
            self.assertEqual(_inferred(AT, state), Part.bubbles(AT, drag=drag))
        # No state alone names a stream: a flow is kept as found.
        found = _inferred(AT, "minecraft:water[level=3]")
        self.assertEqual(found.kind, "found")


class CircuitTests(Words, unittest.TestCase):
    """Both parts in a circuit: turned, mirrored, moved, through a
    schematic and back, and its layout text."""

    def setUp(self):
        patch = captured_table()
        patch.start()
        self.addCleanup(patch.stop)
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_its_words_and_layout(self):
        c = water_circuit()
        text = c.layout_text()
        self.assertNotIn(UNIT, text, "the layout is its blocks'")
        for line in ("1 1 0 minecraft:water[level=7]",
                     "2 1 0 minecraft:water[level=8]",
                     "3 1 0 minecraft:water[level=6]",
                     "4 2 0 minecraft:bubble_column[drag=false]",
                     "5 2 0 minecraft:bubble_column[drag=true]"):
            self.assertIn(line, text.splitlines())
        self.assertEqual(c.layout_digest(), WATER_LAYOUT)
        self.assertEqual(water_circuit().layout_text(), text)
        self.assertIn("3 stream cells, 2 bubble columns", c.describe())

    def test_turned(self):
        c = water_circuit()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                world = placed.world_cells()
                for part in c.parts:
                    if part.kind in ("stream", "bubbles"):
                        # A frame's origin is the floor block under local
                        # (0, 0, 0).
                        x, y, z = frame.cell(*part.at)
                        self.assertEqual(world[(x, y + 1, z)],
                                         part.cells[part.at],
                                         "water and a column face nothing")
                self.assertEqual(placed.layout_digest(), WATER_LAYOUT)

    def test_mirrored_and_moved(self):
        c = water_circuit()
        mirrored = c.mirrored()
        for part in c.parts:
            if part.kind == "stream":
                self.assertIn(Part.stream((-part.at[0],) + part.at[1:],
                                          **part.intent), mirrored.parts)
            if part.kind == "bubbles":
                self.assertIn(Part.bubbles((-part.at[0],) + part.at[1:],
                                           **part.intent), mirrored.parts)
        self.assertEqual(mirrored.mirrored(), c)
        moved = c.moved(1, 2, 3)
        for part in c.parts:
            if part.kind in ("stream", "bubbles"):
                at = (part.at[0] + 1, part.at[1] + 2, part.at[2] + 3)
                self.assertIn(getattr(Part, part.kind)(at, **part.intent),
                              moved.parts)

    def test_through_a_schematic_and_back(self):
        c = water_circuit()
        schematic = c.to_schematic(5141)
        said = schematic.metadata["HeatonVoxel"]["Streams"]
        self.assertEqual(
            [(tuple(entry["Pos"]), str(entry["Unit"]), tuple(entry["Cell"]))
             for entry in said],
            [((1, 0, 0), UNIT, (0, 1, 0)), ((2, 0, 0), UNIT, (2, 1, 0)),
             ((3, 0, 0), UNIT, (1, 1, 0))])
        read = Circuit.from_schematic(schematic)
        self.assertEqual(read, c)
        self.assertEqual(read.parts, c.parts)
        self.assertEqual(read.layout_digest(), c.layout_digest())
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                read = Circuit.from_schematic(placed.to_schematic(5141))
                origin = frame.origin
                # Read in the schematic's own terms, where the frame laid
                # it: the same streams and columns, each where it lies.
                for part in c.parts:
                    if part.kind not in ("stream", "bubbles"):
                        continue
                    x, y, z = frame.cell(*part.at)
                    at = (x - origin[0], y - origin[1], z - origin[2])
                    self.assertIn(getattr(Part, part.kind)(at, **part.intent),
                                  read.parts)
                self.assertEqual(
                    sorted(part.kind for part in read.parts),
                    sorted(part.kind for part in c.parts))

    def test_a_schematic_without_a_stream_keeps_its_bytes(self):
        """``Streams`` is said only where a circuit holds one: a circuit
        of columns alone, and every sample, keeps the bytes it had."""
        c = water_circuit()
        dry = Circuit([part for part in c.parts if part.kind != "stream"],
                      name="columns")
        self.assertNotIn("Streams",
                         dry.to_schematic(5141).metadata["HeatonVoxel"])
        from circuits import SAMPLES
        from tests.test_circuit import SCHEMATIC_BYTES
        for name, sample in SAMPLES.items():
            with self.subTest(name=name):
                self.assertEqual(digest_of(sample, self.directory),
                                 SCHEMATIC_BYTES[name])

    def test_with_no_intent_a_flow_is_found_and_a_column_its_part(self):
        """Read by its cells alone a level names no capture, so flowing
        water is kept as found, as it always was -- the writer refuses it
        -- while a column is its part, by its class."""
        read = Circuit.from_schematic(water_circuit().to_schematic(5141),
                                      intent=False)
        self.assertFalse([part for part in read.parts
                          if part.kind == "stream"])
        self.assertEqual(sorted(str(part.cells[part.at]) for part
                                in read.parts if part.kind == "found"),
                         ["minecraft:water[level=6]",
                          "minecraft:water[level=7]",
                          "minecraft:water[level=8]"])
        self.assertEqual([part for part in read.parts
                          if part.kind == "bubbles"],
                         [Part.bubbles((4, 1, 0)),
                          Part.bubbles((5, 1, 0), drag=True)])

    def test_a_stream_its_intent_names_is_held_to_its_cells(self):
        schematic = water_circuit().to_schematic(5141)
        streams = schematic.metadata["HeatonVoxel"]["Streams"]
        # A capture the table lacks.
        streams[0]["Unit"] = TagString(NO_UNIT)
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "names a stream at (1, 0, 0) that is none",
                        CAPTURES_RUN)
        # Another cell of the capture, whose water is another level.
        streams[0]["Unit"] = TagString(UNIT)
        streams[0]["Cell"] = TagIntArray([3, 1, 0])
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "names a stream at (1, 0, 0), captured cell "
                        "(3, 1, 0)", "whose water is "
                        "minecraft:water[level=12], and the schematic holds "
                        "minecraft:water[level=7]")
        streams[0]["Cell"] = TagIntArray([0, 1, 0])
        Circuit.from_schematic(schematic)
        # A stream named where no flowing water stands: over a block, and
        # in a cell the schematic leaves to the world.
        streams.append(TagCompound({"Pos": TagIntArray([0, -1, 0]),
                                    "Unit": TagString(UNIT),
                                    "Cell": TagIntArray([0, 1, 0])}))
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "names a stream at (0, -1, 0)", "and the schematic "
                        "holds minecraft:smooth_stone")
        streams[-1]["Pos"] = TagIntArray([0, 1, 0])
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "names a stream at (0, 1, 0), which holds no flowing "
                        "water of the schematic")
        del streams[-1]
        # A flow its intent leaves out is kept as found, which the writer
        # refuses, as a flow read by its cells alone is.
        del streams[0]
        read = Circuit.from_schematic(schematic)
        self.assertEqual([part.at for part in read.parts
                          if part.kind == "found"], [(1, 0, 0)])


    def test_a_stream_schematic_turned_after_it_was_written(self):
        # Refused as turned or edited, as a schematic with no stream is:
        # its metadata is held to its cells before its streams are read,
        # so a stale stream cell is never what it is refused for.
        schematic = water_circuit().to_schematic(5141)
        for degrees in (90, 180, 270):
            self.refused_in(Refused, lambda: Circuit.from_schematic(
                schematic.rotated(degrees)),
                "it was turned or edited after it was written")
        self.refused_in(Refused, lambda: Circuit.from_schematic(
            schematic.flipped("x")),
            "it was turned or edited after it was written")
        # Read by its cells alone, a turned one keeps its flows as found.
        read = Circuit.from_schematic(schematic.rotated(90), intent=False)
        self.assertEqual(len([part for part in read.parts
                              if part.kind == "found"]), 3)


class ReadBackTests(MachineSceneCase):
    """Off a world: a column is its part; flowing water is refused."""

    def lay(self, c: Circuit, frame: Frame):
        _, save = self.scene()
        save.import_schem(c.turned(frame).to_schematic(5141), frame.origin,
                          anchor="origin")
        return save

    def test_a_column_reads_back_as_its_part(self):
        with captured_table():
            dry = Circuit([part for part in water_circuit().parts
                           if part.kind != "stream"], name="columns")
        frame = Frame((8, 70, 8), "west")
        save = self.lay(dry, frame)
        read = Circuit.read(save, *dry.turned(frame).box(), frame=frame)
        self.assertIn(Part.bubbles((4, 1, 0)), read.parts)
        self.assertIn(Part.bubbles((5, 1, 0), drag=True), read.parts)
        self.assertEqual(read.layout_digest(), dry.layout_digest())

    def test_flowing_water_is_refused(self):
        with captured_table():
            c = water_circuit()
        frame = Frame((8, 70, 8), "south")
        save = self.lay(c, frame)
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *c.turned(frame).box(), frame=frame)
        said = str(caught.exception)
        self.assertIn("3 faults", said)
        self.assertIn("flowing water: a level alone does not say which "
                      "capture the game settled it in", said)
        # Named by the world cell it stands in.
        flow = next(cell for cell, state
                    in c.turned(frame).world_cells().items()
                    if str(state) == "minecraft:water[level=7]")
        self.assertIn(f"{flow} holds minecraft:water[level=7]", said)


if __name__ == "__main__":
    unittest.main()
