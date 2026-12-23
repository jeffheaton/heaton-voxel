"""Biomes a block: what a 26.4 section stores, beside every older chunk's.

From DataVersion 5116 (26.4's MoveNoiseBiomesFix, javap) a section's
``biomes`` hold one entry a block, 4096 of them in the blocks' own y, z, x
order, where every chunk before held one a 4x4x4 cell, 64. The cells moved
to ``noise_biomes``, the generator's input, and the chunk's ``Status`` was
renamed ``status``. Read with the old count, a 26.4 section's 4096 entries
reconciled at 33 bits and answered a biome; every reader and writer now
follows the chunk's own DataVersion, so a world played across the update,
holding both kinds of chunk, reads and writes each at its resolution.

The game's own 26.4 chunks are ``fixtures/v26_4/``, the 26.3 fixture's four
re-saved by 26.4, and ``tests/test_v26_4.py`` holds the reader to them;
26.4.1 changed nothing of it, and ``fixtures/v26_4_1/``, the same four as
26.4.1 saved them, stores every section's biomes as 26.4 did. The
chunks here are made by rule from ``fixtures/modern/``'s 26.3 chunks, for
what those cannot give: a chunk beside a 26.3 one with the same blocks, a
section split to a pattern of its own across every cell rather than where
the game's biomes happen to meet, and a chunk at the game's noise_biomes
step, which no finished chunk is. Each is restamped, its ``Status`` renamed
``status`` where it stands (the game's hash map puts it last; the order
reads the same), and each cell's biome spread over its 64 blocks.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest

import heaton_voxel.nbt as nbt
from heaton_voxel.blocks import (
    BLOCK_BIOMES_DATA_VERSION,
    BLOCKS_PER_SECTION,
    MIN_BIOME_BITS,
    MODERN_STATE_DATA_VERSION,
    Blocks,
    PalettedContainer,
    ReadOnlyChunk,
    _infer_bits,
    bits_for_palette,
    pack_indices,
)
from heaton_voxel.nbt import (
    NBT,
    NBTError,
    TagCompound,
    TagInt,
    TagList,
    TagLongArray,
    TagString,
)
from heaton_voxel.schem import Schematic
from heaton_voxel.world import OVERWORLD, MinecraftSave

from fixtures import MODERN_LEVEL_DAT, MODERN_REGION, V26_4_1_REGION, V26_4_REGION
from tests.test_blocks import SequenceAssertions

#: 26.4's DataVersion, the one its chunks are stamped with.
V26_4 = 5136
#: The modern fixture's two neighboring chunks, by world chunk position.
CELL_CHUNK = (-30, 0)    # left at 26.3's 5023: a biome a cell
BLOCK_CHUNK = (-31, 0)   # made a 26.4 chunk: a biome a block
SPLIT_Y = 4              # the section whose cells are split, y 64..79

PLAINS, RIVER, DESERT = "minecraft:plains", "minecraft:river", "minecraft:desert"


def _copy(data: TagCompound) -> TagCompound:
    return nbt.decode(nbt.encode(data))[1]


def _renamed(data: TagCompound, old: str, new: str) -> TagCompound:
    """The compound with one key renamed where it stands, the others in
    their order."""
    return TagCompound({(new if key == old else key): value
                        for key, value in data.items()})


def _split_biome(x: int, y: int, z: int) -> str:
    """The split section's biome at a section-local block: river down the
    diagonal x == z, desert on the top layer, plains elsewhere -- so most
    cells hold two or three biomes."""
    if x == z:
        return RIVER
    if y == 15:
        return DESERT
    return PLAINS


def _container(values: list[str]) -> TagCompound:
    """A biome container of 4096 entries as the game writes one: palette
    in first-seen order, packed at the palette's own width, no array for
    one entry."""
    palette: list[str] = []
    slots: dict[str, int] = {}
    indices = []
    for name in values:
        slot = slots.get(name)
        if slot is None:
            slot = slots[name] = len(palette)
            palette.append(name)
        indices.append(slot)
    tag = TagCompound({"palette": TagList([TagString(n) for n in palette],
                                          element_type=nbt.TAG_STRING)})
    if len(palette) > 1:
        tag["data"] = pack_indices(indices, BLOCKS_PER_SECTION,
                                   bits_for_palette(len(palette), MIN_BIOME_BITS))
    return tag


def block_biome_chunk(data: TagCompound, *, status: str | None = None) -> TagCompound:
    """A 26.3 chunk as a finished 26.4 chunk stores it: DataVersion 5136,
    ``status`` where ``Status`` stood, every section's cells spread over
    their blocks, and section ``SPLIT_Y`` split within its cells."""
    data = _renamed(_copy(data), "Status", "status")
    data["DataVersion"] = TagInt(V26_4)
    if status is not None:
        data["status"] = TagString(status)
    for section in data["sections"]:
        tag = section.get("biomes")
        if tag is None:
            continue
        if int(section["Y"]) == SPLIT_Y:
            values = [_split_biome(i & 15, i >> 8, (i >> 4) & 15)
                      for i in range(BLOCKS_PER_SECTION)]
        else:
            cells = PalettedContainer(tag, 64, MIN_BIOME_BITS, entries_are_compounds=False)
            values = [cells.get(((i >> 10) << 4) | (((i >> 6) & 3) << 2) | ((i & 15) >> 2))
                      for i in range(BLOCKS_PER_SECTION)]
        section["biomes"] = _container(values)
    return data


def noise_biome_chunk(data: TagCompound, *, status: str, placeholder: bool) -> TagCompound:
    """A 26.3 chunk as 26.4 stores it before its biomes step: each section's
    64 cells moved to ``noise_biomes``, as the game's upgrade moves them,
    and under ``biomes`` the game's all-plains placeholder or nothing."""
    data = _renamed(_copy(data), "Status", "status")
    data["DataVersion"] = TagInt(V26_4)
    data["status"] = TagString(status)
    for section in data["sections"]:
        tag = section.pop("biomes", None)
        if tag is None:
            continue
        section["noise_biomes"] = tag
        if placeholder:
            section["biomes"] = _container([PLAINS] * BLOCKS_PER_SECTION)
    return data


def _fixture_chunk(chunk_x: int, chunk_z: int) -> TagCompound:
    region = NBT.load(MODERN_REGION)
    return _copy(region.chunk(chunk_x & 31, chunk_z & 31).data)


class ConstantTests(unittest.TestCase):
    def test_it_is_the_game_fixs_schema_and_after_the_state_codec(self):
        self.assertEqual(BLOCK_BIOMES_DATA_VERSION, 5116)
        self.assertGreater(BLOCK_BIOMES_DATA_VERSION, MODERN_STATE_DATA_VERSION)
        import heaton_voxel.blocks as blocks
        self.assertIn("BLOCK_BIOMES_DATA_VERSION", blocks.__all__)


class NewerGameTests(unittest.TestCase):
    """26.4.1 (DataVersion 5141) stores biomes as 26.4 does."""

    def test_its_chunks_keep_26_4_s_biomes_a_block_tag_for_tag(self):
        older, newer = NBT.load(V26_4_REGION), NBT.load(V26_4_1_REGION)
        self.assertEqual(sorted(newer.chunks), sorted(older.chunks))
        for key in sorted(newer.chunks):
            with self.subTest(chunk=key):
                after = newer.chunks[key].data
                before = older.chunks[key].data
                self.assertEqual(int(after["DataVersion"]), 5141)
                blocks = Blocks(after)
                self.assertTrue(blocks.block_biomes)
                self.assertTrue(blocks.finished)
                biomes = {int(s["Y"]): s["biomes"] for s in before["sections"]
                          if "biomes" in s}
                kept = {int(s["Y"]): s["biomes"] for s in after["sections"]
                        if "biomes" in s}
                self.assertEqual(sorted(kept), sorted(biomes))
                for y, tag in kept.items():
                    self.assertEqual(nbt.encode(TagCompound({"v": tag})),
                                     nbt.encode(TagCompound({"v": biomes[y]})), y)
                    self.assertEqual(len(blocks.sections[y].biomes.indices()),
                                     BLOCKS_PER_SECTION)


class BlockBiomeReadTests(SequenceAssertions):
    """A 5136 chunk, read a block at a time."""

    @classmethod
    def setUpClass(cls):
        cls.source = _fixture_chunk(*BLOCK_CHUNK)
        cls.data = block_biome_chunk(cls.source)

    def setUp(self):
        self.blocks = Blocks(_copy(self.data))

    def test_the_chunk_stores_a_biome_a_block(self):
        self.assertTrue(self.blocks.block_biomes)
        section = self.blocks.sections[SPLIT_Y]
        self.assertTrue(section.block_biomes)
        self.assertEqual(len(section.biomes.indices()), BLOCKS_PER_SECTION)
        self.assertEqual(section.biomes.bits, 2)

    def test_each_block_reads_its_own_biome(self):
        base = SPLIT_Y * 16
        got = [self.blocks.get_biome(x, base + y, z)
               for y in range(16) for z in range(16) for x in range(16)]
        want = [_split_biome(x, y, z)
                for y in range(16) for z in range(16) for x in range(16)]
        self.assertSequencesEqual(got, want, "section 4 by block")

    def test_blocks_of_one_cell_differ(self):
        # The cell at the origin holds river at (0,0), (1,1) and plains
        # beside them: a cell reading would give them one answer.
        self.assertEqual(self.blocks.get_biome(0, 64, 0), RIVER)
        self.assertEqual(self.blocks.get_biome(1, 64, 0), PLAINS)
        self.assertEqual(self.blocks.get_biome(1, 79, 0), DESERT)

    def test_an_unsplit_section_reads_its_cells_at_every_block(self):
        cells = Blocks(_copy(self.source))
        for y in (48, 50, 63, 80, 95):
            for z in range(16):
                for x in range(16):
                    self.assertEqual(self.blocks.get_biome(x, y, z),
                                     cells.get_biome(x, y, z), (x, y, z))

    def test_the_status_is_read_by_its_new_name(self):
        self.assertEqual(self.blocks.status, "minecraft:full")
        self.assertTrue(self.blocks.finished)

    def test_a_status_under_the_old_name_is_no_status(self):
        # The game reads 'status' from 26.4 on (SerializableChunkData.parse);
        # a 'Status' there is a key it never reads.
        data = _renamed(_copy(self.data), "status", "Status")
        blocks = Blocks(data)
        self.assertIsNone(blocks.status)
        self.assertFalse(blocks.finished)

    def test_reading_changes_no_byte(self):
        data = _copy(self.data)
        before = nbt.encode(data)
        blocks = Blocks(data)
        for section in blocks.sections.values():
            if section.biomes is not None:
                section.biomes.indices()
        blocks.get_biome(5, 70, 9)
        self.assertEqual(nbt.encode(data), before)


class BlockBiomeWriteTests(SequenceAssertions):
    """Writes into a 5136 chunk land a block at a time, or a cell's 64."""

    @classmethod
    def setUpClass(cls):
        cls.data = block_biome_chunk(_fixture_chunk(*BLOCK_CHUNK))

    def setUp(self):
        self.chunk = _copy(self.data)
        self.blocks = Blocks(self.chunk)

    def test_set_biome_writes_one_block(self):
        self.blocks.set_biome(2, 66, 3, "minecraft:jungle")
        for x in range(4):
            for y in range(64, 68):
                for z in range(4):
                    want = "minecraft:jungle" if (x, y, z) == (2, 66, 3) else \
                        _split_biome(x, y - 64, z)
                    self.assertEqual(self.blocks.get_biome(x, y, z), want, (x, y, z))

    def test_set_biome_cell_writes_the_cells_64_blocks(self):
        self.assertEqual(self.blocks.set_biome_cell(5, 70, 9, "minecraft:jungle"), 64)
        for x in range(16):
            for y in range(64, 80):
                for z in range(16):
                    inside = 4 <= x < 8 and 68 <= y < 72 and 8 <= z < 12
                    want = "minecraft:jungle" if inside else _split_biome(x, y - 64, z)
                    self.assertEqual(self.blocks.get_biome(x, y, z), want, (x, y, z))

    def test_the_written_container_is_packed_as_the_game_reads_it(self):
        self.blocks.set_biome(0, 64, 0, "minecraft:jungle")
        self.blocks.set_biome(15, 79, 15, "minecraft:badlands")
        tag = next(section["biomes"] for section in self.chunk["sections"]
                   if int(section["Y"]) == SPLIT_Y)
        self.assertEqual(len(tag["palette"]), 5)
        # five entries are three bits, 21 a long: the width the game's
        # reader takes and no other.
        self.assertEqual(len(tag["data"]), -(-BLOCKS_PER_SECTION // 21))
        reread = Blocks(nbt.decode(nbt.encode(self.chunk))[1])
        want = [_split_biome(i & 15, i >> 8, (i >> 4) & 15) for i in range(4096)]
        want[0], want[4095] = "minecraft:jungle", "minecraft:badlands"
        got = [reread.get_biome(i & 15, 64 + (i >> 8), (i >> 4) & 15) for i in range(4096)]
        self.assertSequencesEqual(got, want)

    def test_prune_drops_what_a_write_orphaned(self):
        for y in range(64, 80):
            for z in range(16):
                for x in range(16):
                    if x == z:
                        self.blocks.set_biome(x, y, z, PLAINS)
        container = self.blocks.sections[SPLIT_Y].biomes
        self.assertEqual(container.prune(), 1)
        self.assertEqual(container.palette, [PLAINS, DESERT])


class CellChunkTests(unittest.TestCase):
    """A 26.3 chunk (5023) reads and writes as it always did."""

    def setUp(self):
        self.chunk = _fixture_chunk(*CELL_CHUNK)
        self.blocks = Blocks(self.chunk)

    def test_it_stores_a_biome_a_cell(self):
        self.assertFalse(self.blocks.block_biomes)
        self.assertFalse(self.blocks.sections[4].block_biomes)
        self.assertEqual(len(self.blocks.sections[4].biomes.indices()), 64)
        self.assertEqual(self.blocks.status, "minecraft:full")

    def test_a_write_covers_its_cell_by_either_call(self):
        self.blocks.set_biome(1, 65, 1, "minecraft:jungle")
        self.assertEqual(self.blocks.set_biome_cell(9, 65, 1, "minecraft:jungle"), 1)
        for x in range(12):
            for y in range(64, 68):
                for z in range(4):
                    jungle = x < 4 or x >= 8
                    self.assertEqual(self.blocks.get_biome(x, y, z) == "minecraft:jungle",
                                     jungle, (x, y, z))

    def test_reading_changes_no_byte(self):
        before = nbt.encode(self.chunk)
        for y in range(-64, 320, 4):
            self.blocks.get_biome(0, y, 0)
        self.assertEqual(nbt.encode(self.chunk), before)


class MisreadTests(unittest.TestCase):
    """A container is read only at a width its count is ever written at."""

    def test_every_real_26_4_shape_refuses_at_64_entries(self):
        # The shapes a CastleWorld region 26.4 saved holds, by palette size
        # and longs: (2, 64), (3, 128), (4, 128), (5, 196). Read as 64
        # cells, the first once reconciled at 33 bits.
        for palette, longs in ((2, 64), (3, 128), (4, 128), (5, 196)):
            with self.subTest(palette=palette):
                tag = TagCompound({
                    "palette": TagList([TagString(f"minecraft:b{i}") for i in range(palette)],
                                       element_type=nbt.TAG_STRING),
                    "data": TagLongArray([0] * longs),
                })
                self.assertEqual(
                    PalettedContainer(tag, 4096, MIN_BIOME_BITS, entries_are_compounds=False).bits,
                    bits_for_palette(palette, MIN_BIOME_BITS))
                with self.assertRaisesRegex(NBTError, r"\d to 6 bits"):
                    PalettedContainer(tag, 64, MIN_BIOME_BITS, entries_are_compounds=False).bits

    def test_a_26_3_chunk_holding_4096_biomes_refuses_rather_than_answers(self):
        # Section 3 holds two biomes, so its 4096 entries are 64 longs: the
        # shape the old count once read at 33 bits, answering a biome.
        data = block_biome_chunk(_fixture_chunk(*BLOCK_CHUNK))
        data["DataVersion"] = TagInt(5023)
        data = _renamed(data, "status", "Status")
        blocks = Blocks(data)
        self.assertEqual(len(next(section["biomes"]["data"] for section in data["sections"]
                                  if int(section["Y"]) == 3)), 64)
        with self.assertRaises(NBTError):
            blocks.get_biome(3, 50, 3)

    def test_a_64_cell_container_in_a_26_4_chunk_refuses(self):
        data = _fixture_chunk(*BLOCK_CHUNK)
        data["DataVersion"] = TagInt(V26_4)
        with self.assertRaises(NBTError):
            Blocks(data).get_biome(3, 64, 3)

    def test_the_width_is_bounded_both_ways(self):
        for palette in (1, 2, 3, 4, 5, 8, 9, 16, 17, 33, 64, 65):
            for longs in range(0, 900):
                for count, minimum in ((64, 1), (4096, 1), (4096, 4)):
                    try:
                        bits = _infer_bits(palette, longs, count, minimum)
                    except NBTError:
                        continue
                    self.assertGreaterEqual(bits, bits_for_palette(palette, minimum))
                    self.assertLessEqual(bits, bits_for_palette(max(count, palette), minimum))

    def test_a_wider_width_than_the_palette_needs_still_reads(self):
        # A palette that shrank: three entries packed at five bits.
        self.assertEqual(_infer_bits(3, 9, 100, 4), 5)
        self.assertEqual(_infer_bits(2, 2, 64, 1), 2)


class NoiseBiomeTests(unittest.TestCase):
    """A 26.4 chunk before its biomes step: noise biomes, and no biomes a
    block to read."""

    @classmethod
    def setUpClass(cls):
        cls.source = _fixture_chunk(*BLOCK_CHUNK)

    def test_the_noise_biomes_are_the_cells(self):
        cells = Blocks(_copy(self.source))
        for placeholder in (True, False):
            blocks = Blocks(noise_biome_chunk(self.source, status="minecraft:noise_biomes",
                                              placeholder=placeholder))
            for y in range(-64, 320, 4):
                for z in range(0, 16, 4):
                    for x in range(0, 16, 4):
                        self.assertEqual(blocks.get_noise_biome(x + 3, y, z),
                                         cells.get_biome(x, y, z), (x, y, z))

    def test_neither_placeholder_nor_noise_biome_is_answered_as_the_biome(self):
        for status in ("minecraft:empty", "minecraft:structure_starts",
                       "minecraft:structure_references", "minecraft:noise_biomes"):
            for placeholder in (True, False):
                with self.subTest(status=status, placeholder=placeholder):
                    blocks = Blocks(noise_biome_chunk(self.source, status=status,
                                                      placeholder=placeholder))
                    self.assertIsNone(blocks.sections[4].biomes)
                    self.assertIn(status, blocks.sections[4].biomes_pending)
                    with self.assertRaisesRegex(NBTError, "before the game's biomes step"):
                        blocks.get_biome(0, 64, 0)
                    with self.assertRaises(NBTError):
                        blocks.set_biome(0, 64, 0, DESERT)
                    with self.assertRaises(NBTError):
                        blocks.set_biome_cell(0, 64, 0, DESERT)

    def test_from_the_biomes_step_both_are_read(self):
        # Between its biomes and features steps a chunk keeps both.
        data = noise_biome_chunk(self.source, status="minecraft:biomes", placeholder=False)
        for section in data["sections"]:
            if "noise_biomes" in section:
                section["biomes"] = _container([RIVER] * BLOCKS_PER_SECTION)
        blocks = Blocks(data)
        self.assertIsNone(blocks.sections[4].biomes_pending)
        self.assertEqual(blocks.get_biome(0, 64, 0), RIVER)
        self.assertEqual(blocks.get_noise_biome(0, 64, 0),
                         Blocks(_copy(self.source)).get_biome(0, 64, 0))

    def test_noise_biomes_alone_in_a_finished_chunk_are_named(self):
        data = noise_biome_chunk(self.source, status="minecraft:full", placeholder=False)
        with self.assertRaisesRegex(NBTError, "stores noise_biomes and no biomes"):
            Blocks(data).get_biome(0, 64, 0)

    def test_noise_biomes_are_never_written(self):
        blocks = Blocks(noise_biome_chunk(self.source, status="minecraft:noise_biomes",
                                          placeholder=True))
        with self.assertRaises(ReadOnlyChunk):
            blocks.sections[4].noise_biomes.set(0, DESERT)
        with self.assertRaises(ReadOnlyChunk):
            blocks.sections[4].noise_biomes.fill_all(DESERT)

    def test_a_chunk_without_them_has_none(self):
        blocks = Blocks(_copy(self.source))
        self.assertIsNone(blocks.sections[4].noise_biomes)
        with self.assertRaisesRegex(NBTError, "stores no noise_biomes"):
            blocks.get_noise_biome(0, 64, 0)


class MixedSaveTests(SequenceAssertions):
    """A world played across the update: a 26.4 chunk beside a 26.3 one."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="mcsave-biomes-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        region_dir = os.path.join(self.dir, "dimensions", "minecraft", "overworld", "region")
        os.makedirs(region_dir)
        self.region_path = os.path.join(region_dir, os.path.basename(MODERN_REGION))
        shutil.copyfile(MODERN_LEVEL_DAT, os.path.join(self.dir, "level.dat"))
        region = NBT.load(MODERN_REGION)
        chunk = region.chunk(BLOCK_CHUNK[0] & 31, BLOCK_CHUNK[1] & 31)
        chunk.data = block_biome_chunk(chunk.data)
        region.save(self.region_path, force=True)
        self.save = MinecraftSave.load(self.dir)
        self.cells = Blocks(_fixture_chunk(*CELL_CHUNK))

    def test_each_chunk_answers_at_its_own_resolution(self):
        x0 = BLOCK_CHUNK[0] * 16
        self.assertEqual(self.save.get_biome(x0, 64, 0), RIVER)
        self.assertEqual(self.save.get_biome(x0 + 1, 64, 0), PLAINS)
        self.assertEqual(self.save.get_biome(x0 + 1, 79, 0), DESERT)
        x1 = CELL_CHUNK[0] * 16
        for x in range(16):
            self.assertEqual(self.save.get_biome(x1 + x, 64, x),
                             self.cells.get_biome(x & 12, 64, x & 12), x)

    def test_set_biome_writes_a_whole_cell_in_both(self):
        for chunk_x in (BLOCK_CHUNK[0], CELL_CHUNK[0]):
            self.assertTrue(self.save.set_biome(chunk_x * 16 + 5, 66, 6, "minecraft:jungle"))
            for x in range(16):
                for y in range(64, 72):
                    for z in range(12):
                        inside = 4 <= x < 8 and y < 68 and 4 <= z < 8
                        if inside:
                            self.assertEqual(
                                self.save.get_biome(chunk_x * 16 + x, y, z),
                                "minecraft:jungle", (chunk_x, x, y, z))
                        else:
                            self.assertNotEqual(
                                self.save.get_biome(chunk_x * 16 + x, y, z),
                                "minecraft:jungle", (chunk_x, x, y, z))

    def test_fill_biome_covers_cells_in_both_and_counts_cells(self):
        biome = "minecraft:mushroom_fields"
        result = self.save.fill_biome((-486, 65, 3), (-475, 70, 9), biome)
        self.assertEqual(result.written_box, ((-488, 64, 0), (-473, 71, 11)))
        # x cells -122..-119, two in each chunk; y cells 16, 17; z cells 0..2
        self.assertEqual(result.cells_filled, 4 * 2 * 3)
        self.assertEqual(result.chunks_modified, 2)
        self.assertTrue(result.complete)
        for x in range(-492, -468):
            for y in range(60, 76):
                for z in range(0, 16):
                    inside = -488 <= x <= -473 and 64 <= y <= 71 and z <= 11
                    self.assertEqual(self.save.get_biome(x, y, z) == biome, inside,
                                     (x, y, z))
        # every block of the 26.4 chunk's covered cells, and no other
        blocks = self.save.dimension(OVERWORLD).blocks(*BLOCK_CHUNK)
        count = blocks.sections[SPLIT_Y].biomes.histogram()[biome]
        self.assertEqual(count, 2 * 2 * 3 * 64)

    def test_a_whole_section_collapses_in_a_26_4_chunk(self):
        x0 = BLOCK_CHUNK[0] * 16
        result = self.save.fill_biome((x0, 64, 0), (x0 + 15, 79, 15), DESERT)
        self.assertEqual(result.sections_replaced, 1)
        self.assertEqual(result.cells_filled, 64)
        tag = self.save.dimension(OVERWORLD).blocks(*BLOCK_CHUNK).sections[SPLIT_Y]._tag["biomes"]
        self.assertNotIn("data", tag)
        self.assertEqual(list(tag["palette"]), [DESERT])

    def test_the_fill_survives_a_save(self):
        self.save.fill_biome((-486, 65, 3), (-475, 70, 9), DESERT)
        self.save.save()
        reloaded = MinecraftSave.load(self.dir)
        self.assertEqual(reloaded.get_biome(-488, 64, 0), DESERT)
        self.assertEqual(reloaded.get_biome(-473, 71, 11), DESERT)
        self.assertEqual(reloaded.get_biome(-489, 64, 0) == DESERT, False)
        self.assertTrue(reloaded.dimension(OVERWORLD).blocks(*BLOCK_CHUNK).block_biomes)

    def test_loading_and_saving_changes_no_byte(self):
        with open(self.region_path, "rb") as handle:
            before = handle.read()
        region = NBT.load(self.region_path)
        for chunk in region:
            blocks = Blocks(chunk)
            for section in blocks.sections.values():
                if section.biomes is not None:
                    section.biomes.indices()
        out = os.path.join(self.dir, "again.mca")
        region.save(out, force=True)
        with open(out, "rb") as handle:
            self.assertEqual(handle.read(), before)

    def test_a_chunk_without_biomes_yet_is_not_written(self):
        region = NBT.load(self.region_path)
        chunk = region.chunk(BLOCK_CHUNK[0] & 31, BLOCK_CHUNK[1] & 31)
        chunk.data = noise_biome_chunk(_fixture_chunk(*BLOCK_CHUNK),
                                       status="minecraft:noise_biomes", placeholder=True)
        region.save(self.region_path, force=True)
        save = MinecraftSave.load(self.dir)
        x0 = BLOCK_CHUNK[0] * 16
        self.assertIsNone(save.get_biome(x0, 64, 0))
        self.assertFalse(save.set_biome(x0, 64, 0, DESERT))
        result = save.fill_biome((x0, 64, 0), (x0 + 19, 67, 3), DESERT)
        self.assertEqual(result.cells_filled, 1)            # the 26.3 chunk's one
        self.assertEqual(result.cells_out_of_range, 4)      # the 26.4 chunk's four
        self.assertFalse(result.complete)

    def test_a_schematic_carries_each_blocks_biome_both_ways(self):
        x0 = BLOCK_CHUNK[0] * 16
        path = os.path.join(self.dir, "box.schem")
        exported = self.save.export_schem((x0 + 10, 64, 0), (x0 + 21, 79, 5), path,
                                          biomes=True)
        self.assertTrue(exported.complete)
        schematic = exported.schematic
        for x in range(12):
            for y in range(16):
                for z in range(6):
                    self.assertEqual(schematic.get_biome(x, y, z),
                                     self.save.get_biome(x0 + 10 + x, 64 + y, z), (x, y, z))
        # pasted back one block over, each block lands its own biome in the
        # 26.4 chunk, and the 26.3 chunk takes its cells
        shifted = Schematic.new(12, 16, 6, 5023)
        for x in range(12):
            for y in range(16):
                for z in range(6):
                    shifted.set_biome(x, y, z, schematic.get_biome(x, y, z))
        pasted = self.save.import_schem(shifted, (x0 + 1, 64, 8), anchor="min",
                                        biomes=True, paste_air=False, relight=False,
                                        heightmaps=False)
        self.assertEqual(pasted.biome_cells_out_of_range, 0)
        # x 1..12 is cells 0..3 of the 26.4 chunk, y 64..79 four, z 8..13 two
        self.assertEqual(pasted.biome_cells_set, 4 * 4 * 2)
        for x in range(12):
            for y in range(16):
                for z in range(6):
                    self.assertEqual(self.save.get_biome(x0 + 1 + x, 64 + y, 8 + z),
                                     schematic.get_biome(x, y, z), (x, y, z))


if __name__ == "__main__":
    unittest.main()
