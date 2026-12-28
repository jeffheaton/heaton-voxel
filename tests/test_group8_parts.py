"""The part group 8 brings (G4), held with no game: ``Part.note``, a note
block at a pitch, 0 to 24, and one of the twenty instruments the block
under a note block gives it, written unpowered; its refusals, its words,
what ``Part.block`` says of its block, the part read back off a state, a
circuit of a note block over its instrument block at rest in the static
signal model and one over the wrong block named as a rest fault, and the
two lines ``circuit.py`` takes for it -- ``describe()`` counting note
blocks and a cell said as ``note block at ...``. The stock ids the group's
rules carry, ``stock.ROCKET`` and ``stock.BAMBOO``, beside them.

A part knows one cell, so ``Part.note`` cannot see the block under it, and
the circuit is not taught to: the instrument is held by the rule that lays
the station and by the note block's rest rule (``redstone``'s
``_next_note``), which is what makes a wrong stored instrument a fault.

Where a test pins one of this library's own texts -- a refusal's words,
``describe()``, ``repr()`` -- its docstring says so.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import (instrument_of,  # noqa: E402
                                            works_above_note_block)
from heaton_voxel.craft.block_registry import (BLOCK_IDS,  # noqa: E402
                                               properties_of)
from heaton_voxel.craft.build.machines import parts, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (PART_KINDS,  # noqa: E402
                                                     Part, _inferred)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

NOTE_BLOCK = "minecraft:note_block"
AT = (0, 0, 0)
UNDER = (0, -1, 0)
STONE = "minecraft:stone"

#: One block for each of the twenty instruments the block under a note
#: block gives it, with that instrument: the design's table (section 2),
#: held here to the generated facts.
INSTRUMENT_BLOCKS = (
    ("minecraft:dirt", "harp"),
    ("minecraft:stone", "basedrum"),
    ("minecraft:oak_planks", "bass"),
    ("minecraft:sand", "snare"),
    ("minecraft:glass", "hat"),
    ("minecraft:gold_block", "bell"),
    ("minecraft:clay", "flute"),
    ("minecraft:packed_ice", "chime"),
    ("minecraft:white_wool", "guitar"),
    ("minecraft:bone_block", "xylophone"),
    ("minecraft:iron_block", "iron_xylophone"),
    ("minecraft:soul_sand", "cow_bell"),
    ("minecraft:pumpkin", "didgeridoo"),
    ("minecraft:emerald_block", "bit"),
    ("minecraft:hay_block", "banjo"),
    ("minecraft:glowstone", "pling"),
    ("minecraft:waxed_copper_block", "trumpet"),
    ("minecraft:waxed_exposed_copper", "trumpet_exposed"),
    ("minecraft:waxed_weathered_copper", "trumpet_weathered"),
    ("minecraft:waxed_oxidized_copper", "trumpet_oxidized"),
)

#: The seven heads' instruments, which a note block sounds only from a head
#: standing over it.
HEAD_INSTRUMENTS = ("creeper", "custom_head", "dragon", "piglin",
                    "skeleton", "wither_skeleton", "zombie")

#: Every frame a circuit is placed by: the four headings in both hands.
FRAMES = tuple(Frame((0, 0, 0), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))


def written(pitch: int, instrument: str) -> BlockState:
    """The state the parts module's docstring says ``Part.note`` writes."""
    return BlockState.parse(f"{NOTE_BLOCK}[instrument={instrument},"
                            f"note={pitch},powered=false]")


def station(block: str, instrument: str, pitch: int = 12) -> Circuit:
    """A note block over ``block``, holding ``instrument``."""
    return Circuit([Part.block(UNDER, block),
                    Part.note(AT, pitch=pitch, instrument=instrument)],
                   name="station")


def rest(circuit: Circuit):
    """The static model's rest report over ``circuit``'s cells -- as
    placed, where it is -- alone in empty space."""
    cells = dict(circuit.blocks if circuit.frame is None
                 else circuit.world_cells())
    return redstone.rest_state(PlanView.of(cells), list(cells))


class NotePartTests(unittest.TestCase):
    """``Part.note``: a note block at a pitch and an instrument, written
    unpowered."""

    def test_the_twenty_instruments_are_the_ones_no_head_gives(self):
        self.assertEqual(len(INSTRUMENT_BLOCKS), 20)
        values = properties_of(NOTE_BLOCK)["instrument"]
        heads = {instrument_of(name) for name in BLOCK_IDS
                 if works_above_note_block(name)}
        self.assertEqual(sorted(heads), sorted(HEAD_INSTRUMENTS))
        self.assertEqual(sorted(parts._NOTE_INSTRUMENTS),
                         sorted(instrument for _, instrument
                                in INSTRUMENT_BLOCKS))
        self.assertEqual(parts._NOTE_INSTRUMENTS,
                         tuple(value for value in values
                               if value not in heads),
                         "in the registry's order")
        for block, instrument in INSTRUMENT_BLOCKS:
            self.assertEqual(instrument_of(block), instrument, block)
            self.assertFalse(works_above_note_block(block), block)

    def test_every_pitch_and_instrument_writes_its_state(self):
        for _, instrument in INSTRUMENT_BLOCKS:
            for pitch in range(25):
                with self.subTest(instrument=instrument, pitch=pitch):
                    part = Part.note(AT, pitch=pitch, instrument=instrument)
                    self.assertEqual(part.kind, "note")
                    self.assertEqual(part.at, AT)
                    self.assertEqual(dict(part.cells),
                                     {AT: written(pitch, instrument)})
                    self.assertIs(part.cells[AT].canonical(),
                                  part.cells[AT])
                    self.assertEqual(part.cells[AT].properties["powered"],
                                     "false")
                    self.assertEqual(dict(part.intent),
                                     {"pitch": pitch,
                                      "instrument": instrument})
                    self.assertIsNone(part.contents)
                    self.assertIsNone(part.occupant)
                    self.assertFalse(part.casing)

    def test_the_kind_and_the_class(self):
        note = PART_KINDS.index("note")
        self.assertEqual(PART_KINDS[note - 1], "painting",
                         "appended after group 5's painting")
        self.assertEqual(PART_KINDS[note + 1], "crop",
                         "group 9's crop, appended after it")
        self.assertEqual(PART_KINDS[note + 2:],
                         ("rail", "villager", "tnt", "stream", "bubbles",
                          "lava", "turf", "hive", "sapling", "bed", "portal"),
                         "and group 10's two, group 11's one, group 12's "
                         "two, group 14's two, group 15's two and group "
                         "17's two after that")
        self.assertEqual(parts._PART_CLASSES["NoteBlock"], "note")
        self.assertNotIn("NoteBlock", parts._READERS_PLANNED,
                         "a note block's part has come")

    def test_a_raw_powered_or_note_is_refused_naming_why(self):
        """The refusal's words, this library's own, pinned."""
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, pitch=0, instrument="harp", powered=True)
        self.assertEqual(
            str(caught.exception),
            "Part.note takes no powered=: its note is pitch=, and a note "
            "block is written unpowered, since the game sets powered from "
            "the signal that reaches it")
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, pitch=0, instrument="harp", note=3, powered=False)
        self.assertIn("Part.note takes no note= or powered=",
                      str(caught.exception))

    def test_a_raw_facing_is_refused_naming_its_arguments(self):
        """The refusal's words, this library's own, pinned."""
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, pitch=0, instrument="harp", facing="north")
        self.assertEqual(
            str(caught.exception),
            "Part.note takes pitch=, its note, and instrument=, the "
            "instrument the block under it gives, and no facing=: a note "
            "block has no side to aim")
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, pitch=0, instrument="harp", delay=2)
        self.assertIn("Part.note's arguments are pitch= and instrument=",
                      str(caught.exception))

    def test_each_argument_is_needed_and_keyword_only(self):
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, instrument="harp")
        self.assertEqual(str(caught.exception),
                         "Part.note needs pitch=, its note, 0 to 24")
        with self.assertRaises(TypeError) as caught:
            Part.note(AT, pitch=3)
        self.assertEqual(str(caught.exception),
                         "Part.note needs instrument=, the instrument the "
                         "block under it gives")
        with self.assertRaises(TypeError):
            Part.note(AT, 3, "harp")  # type: ignore[misc]

    def test_a_pitch_out_of_range_is_refused(self):
        """The refusal's words, this library's own, pinned."""
        for pitch in (-1, 25, 100, True, False, 3.0, "3", None):
            with self.subTest(pitch=pitch):
                with self.assertRaises(NBTError) as caught:
                    Part.note(AT, pitch=pitch, instrument="harp")
                self.assertEqual(
                    str(caught.exception),
                    f"a note block's pitch is its note, 0 to 24 -- two "
                    f"octaves of semitones -- not {pitch!r}")

    def test_a_heads_instrument_is_refused(self):
        """The refusal's words, this library's own, pinned: a head stands
        over a note block, where the rule keeps the cell clear."""
        for instrument in HEAD_INSTRUMENTS:
            with self.subTest(instrument=instrument):
                with self.assertRaises(NBTError) as caught:
                    Part.note(AT, pitch=0, instrument=instrument)
                self.assertEqual(
                    str(caught.exception),
                    f"Part.note's instrument is one the block under a note "
                    f"block gives, and {instrument!r} is a head's: a note "
                    f"block sounds it only with the head standing over it, "
                    f"a cell a rule keeps clear")

    def test_any_other_instrument_is_refused_naming_the_twenty(self):
        for instrument in ("piano", "minecraft:harp", "HARP", 3, None):
            with self.subTest(instrument=instrument):
                with self.assertRaises(NBTError) as caught:
                    Part.note(AT, pitch=0, instrument=instrument)
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    "Part.note's instrument is one of banjo, basedrum, "),
                    said)
                self.assertTrue(said.endswith(
                    f"-- the instrument the block under it gives -- not "
                    f"{instrument!r}"), said)
                for _, name in INSTRUMENT_BLOCKS:
                    self.assertIn(name, said)

    def test_a_bad_cell_is_refused(self):
        with self.assertRaises(NBTError):
            Part.note((0, 0), pitch=0, instrument="harp")

    def test_repr_and_describe(self):
        """``repr`` and ``describe``, this library's own words, pinned."""
        part = Part.note((1, 2, 3), pitch=7, instrument="iron_xylophone")
        self.assertEqual(repr(part),
                         "Part.note((1, 2, 3), pitch=7, "
                         "instrument='iron_xylophone')")
        self.assertEqual(part.describe(),
                         "note block at (1, 2, 3), iron_xylophone, pitch 7")

    def test_a_value(self):
        part = Part.note(AT, pitch=12, instrument="bell")
        self.assertEqual(part, Part.note([0, 0, 0], pitch=12,
                                         instrument="bell"))
        self.assertEqual(hash(part), hash(Part.note(AT, pitch=12,
                                                    instrument="bell")))
        self.assertNotEqual(part, Part.note(AT, pitch=11, instrument="bell"))
        self.assertNotEqual(part, Part.note(AT, pitch=12, instrument="harp"))
        self.assertIs(copy.copy(part), part)
        self.assertIs(copy.deepcopy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_part_block_names_it(self):
        """``Part.block``'s refusal, this library's words, pinned."""
        for block in ("minecraft:note_block",
                      "minecraft:note_block[instrument=zombie,powered=true]"):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, block)
                self.assertEqual(
                    str(caught.exception),
                    f"Part.block takes a plain block -- casing, a carrier, a "
                    f"floor, glass -- and {block} is not one: use Part.note")

    def test_read_back_off_a_state(self):
        """A note block a part writes reads back as that part; a powered
        one, or one holding a head's instrument, is kept as found."""
        for pitch, instrument in ((0, "harp"), (24, "trumpet_oxidized"),
                                  (12, "bell")):
            state = written(pitch, instrument)
            self.assertEqual(_inferred(AT, state),
                             Part.note(AT, pitch=pitch,
                                       instrument=instrument))
        for text in (f"{NOTE_BLOCK}[instrument=harp,note=3,powered=true]",
                     f"{NOTE_BLOCK}[instrument=zombie,note=3,powered=false]"):
            with self.subTest(text=text):
                found = _inferred(AT, text)
                self.assertEqual(found.kind, "found")
                self.assertEqual(found.cells[AT], BlockState.parse(text))

    def test_every_frame_leaves_it_as_it_is(self):
        """A note block has no side to aim: placed by any frame, its state
        is the one it was written with."""
        part = Part.note(AT, pitch=5, instrument="flute")
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = station("minecraft:clay", "flute", 5).turned(frame)
                self.assertEqual(placed.world_cells()[placed.world_cell(AT)],
                                 part.cells[AT])
        mirrored = station("minecraft:clay", "flute", 5).mirrored()
        self.assertEqual(mirrored.blocks[AT], part.cells[AT])


class NoteCircuitTests(unittest.TestCase):
    """A note block in a circuit: over its instrument block at rest in the
    static model, over the wrong one a rest fault, and the circuit's words
    for it."""

    def test_over_its_instrument_block_it_is_at_rest(self):
        for block, instrument in INSTRUMENT_BLOCKS:
            for frame in FRAMES[::3]:
                with self.subTest(block=block, frame=frame):
                    report = rest(station(block, instrument).turned(frame))
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    self.assertEqual(report.unjudged, ())

    def test_over_the_wrong_block_it_is_a_rest_fault(self):
        """A circuit builds from parts by hand whatever stands under a
        note -- no cross-cell check -- and the rest rule names the note
        block stored with the wrong instrument."""
        made = station(STONE, "harp", 9)
        self.assertEqual(made.blocks[AT], written(9, "harp"))
        report = rest(made)
        self.assertEqual(len(report.faults), 1)
        fault = report.faults[0]
        self.assertIsInstance(fault, redstone.RestFault)
        self.assertEqual((fault.cell, fault.kind, fault.props),
                         (AT, "stale", ("instrument",)))
        self.assertEqual(fault.derived, written(9, "basedrum"))
        self.assertIn("would take the instrument basedrum", fault.reason)
        self.assertIn("(it holds harp)", fault.reason)
        # Every instrument over every other instrument's block.
        for block, gives in INSTRUMENT_BLOCKS[::4]:
            for _, holds in INSTRUMENT_BLOCKS[1::5]:
                if holds == gives:
                    continue
                with self.subTest(block=block, holds=holds):
                    (fault,) = rest(station(block, holds)).faults
                    self.assertEqual(fault.cell, AT)
                    self.assertEqual(fault.derived.properties["instrument"],
                                     gives)

    def test_describe_counts_note_blocks(self):
        """``describe()``'s count, this library's own words."""
        one = station(STONE, "basedrum")
        self.assertIn("1 note block", one.describe())
        self.assertNotIn("note blocks", one.describe())
        chord = Circuit([Part.block((k, -1, 0), STONE) for k in range(3)]
                        + [Part.note((k, 0, 0), pitch=k, instrument="basedrum")
                           for k in range(3)], name="chord")
        self.assertIn("3 note blocks", chord.describe())

    def test_a_cell_is_said_as_a_note_block(self):
        """A cell said as the part in it, this library's own words."""
        made = station(STONE, "basedrum")
        self.assertEqual(made._said(AT), "note block at (0, 0, 0)")
        self.assertEqual(made._said(UNDER), "stone at (0, -1, 0)")

    def test_a_refusal_names_a_note_block(self):
        """What a note part puts in its cell, said in a refusal: ``a note
        block``, never ``a note``."""
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block(UNDER, STONE),
                     Part.note(AT, pitch=1, instrument="basedrum"),
                     Part.frame(AT, on="down")], name="station")
        self.assertIn("puts a note block in (0, 0, 0), where its item frame "
                      "hangs", str(caught.exception))


class StockTests(unittest.TestCase):
    """The two item ids group 8's rules carry."""

    def test_rocket_and_bamboo(self):
        self.assertEqual(stock.ROCKET, "minecraft:firework_rocket")
        self.assertEqual(stock.BAMBOO, "minecraft:bamboo")
        self.assertIn("ROCKET", stock.__all__)
        self.assertIn("BAMBOO", stock.__all__)
        for value in (stock.ROCKET, stock.BAMBOO):
            self.assertIn(value, item_registry.ITEM_IDS)
            for version in item_registry.VERSIONS:
                self.assertEqual(item_registry.max_stack_size(value, version),
                                 64, value)
        self.assertNotIn(stock.ROCKET, BLOCK_IDS,
                         "a rocket is an item no block shares")
        self.assertEqual(item_registry.item_of(stock.BAMBOO), stock.BAMBOO,
                         "a stalk drops the item of its own id")


if __name__ == "__main__":
    unittest.main()
