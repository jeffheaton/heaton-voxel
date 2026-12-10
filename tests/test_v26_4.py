"""Real 26.4 output: ``fixtures/v26_4/``, the 26.3 fixture's four chunks as
Minecraft 26.4 re-saved them, held to the reader.

``test_block_biomes`` makes 26.4 chunks by rule, to reach what no finished
chunk holds (a chunk the game has not made biomes for yet, a section split
by design); these are the game's own. What the game changed in re-saving
them is the 26.4 form and nothing else: every block reads as the 26.3
chunk's, the status is under ``status``, and each section's biomes are one
a block, made by the game from the 26.3 cells -- equal to the cell's biome
wherever the cell's 64 blocks agree, and two to four biomes in each cell
where biomes meet. A chunk still stores light alone below the world, which
is no part of it. Nothing is changed by loading and saving, region or
world.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
import zlib

from heaton_voxel.blocks import (
    BLOCK_BIOMES_DATA_VERSION,
    BLOCKS_PER_SECTION,
    MODERN_STATE_DATA_VERSION,
    Blocks,
    pack_indices,
)
from heaton_voxel.nbt import NBT, encode
from heaton_voxel.world import OVERWORLD, MinecraftSave

from fixtures import (
    MODERN_REGION,
    V26_4_LEVEL_DAT,
    V26_4_REGION,
    snapshot_region,
)

#: The four chunks both fixtures hold, by world chunk position, and how
#: many of each one's 1,536 4x4x4 cells the game made hold one biome, two,
#: three and four.
CELL_BIOMES = {
    (-31, 0): (1198, 338, 0, 0),
    (-30, 0): (924, 612, 0, 0),
    (-13, 19): (1312, 214, 10, 0),
    (-3, 19): (1207, 267, 59, 3),
}

#: The chunk that stores a section of light alone at Y=-5.
LIGHT_BELOW = (-13, 19)

REGION = None
_SNAPSHOT_DIR = None


def setUpModule():
    global REGION, _SNAPSHOT_DIR
    REGION, _SNAPSHOT_DIR = snapshot_region(V26_4_REGION)


def tearDownModule():
    if _SNAPSHOT_DIR:
        shutil.rmtree(_SNAPSHOT_DIR, ignore_errors=True)


def _chunks(region: NBT) -> dict[tuple[int, int], Blocks]:
    """Each chunk's accessor, keyed by world chunk position (the region is
    r.-1.0)."""
    return {(chunk.local_x - 32, chunk.local_z): Blocks(chunk) for chunk in region}


def _hand_biomes(container) -> list[str]:
    """A biome container's 4096 entries decoded by hand, from the stored
    tag alone: the palette's width (at least 1, as the game packs biomes),
    that many entries a long and none across two, low bits first."""
    palette = [str(name) for name in container["palette"]]
    if len(palette) == 1:
        return palette * BLOCKS_PER_SECTION
    bits = max(1, (len(palette) - 1).bit_length())
    per = 64 // bits
    words = [word & 0xFFFFFFFFFFFFFFFF for word in container["data"]]
    if len(words) != -(-BLOCKS_PER_SECTION // per):
        raise AssertionError(f"{len(words)} longs for {len(palette)} biomes")
    mask = (1 << bits) - 1
    return [palette[(words[i // per] >> ((i % per) * bits)) & mask]
            for i in range(BLOCKS_PER_SECTION)]


class RealChunkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(REGION, "rb") as handle:
            cls.original = handle.read()
        cls.region = NBT.load(REGION)
        cls.chunks = _chunks(cls.region)
        cls.modern = _chunks(NBT.load(MODERN_REGION))

    def test_it_holds_the_26_3_fixture_s_four_chunks_at_26_4(self):
        self.assertEqual(sorted(self.chunks), sorted(CELL_BIOMES))
        self.assertEqual(sorted(self.modern), sorted(CELL_BIOMES))
        for key, blocks in self.chunks.items():
            with self.subTest(chunk=key):
                self.assertEqual(blocks.data_version, 5136)
                self.assertGreaterEqual(blocks.data_version, BLOCK_BIOMES_DATA_VERSION)
                self.assertGreaterEqual(blocks.data_version, MODERN_STATE_DATA_VERSION)
                self.assertTrue(blocks.modern_states and blocks.block_biomes)
                self.assertEqual(self.modern[key].data_version, 5023)
                self.assertFalse(self.modern[key].block_biomes)

    def test_the_status_is_read_by_its_new_name(self):
        for key, blocks in self.chunks.items():
            with self.subTest(chunk=key):
                data = blocks._data
                self.assertNotIn("Status", data)
                self.assertEqual(str(data["status"]), "minecraft:full")
                self.assertEqual(blocks.status, "minecraft:full")
                self.assertTrue(blocks.finished)
                # The rest of the compound is as 26.3 left it.
                old = [k for k in self.modern[key]._data if k != "Status"]
                self.assertEqual(sorted(k for k in data if k != "status"), sorted(old))

    def test_every_block_is_the_26_3_chunk_s(self):
        cells = 0
        for key, blocks in self.chunks.items():
            old = self.modern[key]
            self.assertEqual((blocks.min_y, blocks.max_y), (old.min_y, old.max_y))
            self.assertEqual(sorted(blocks.sections), sorted(old.sections))
            for y, section in blocks.sections.items():
                ours, theirs = section.blocks, old.sections[y].blocks
                self.assertEqual(ours is None, theirs is None, (key, y))
                if ours is None:
                    continue
                new = [ours.palette[i] for i in ours.indices()]
                was = [theirs.palette[i] for i in theirs.indices()]
                first = next((i for i, (a, b) in enumerate(zip(new, was)) if a != b), None)
                # Report the first mismatch, never a 4096-entry diff.
                self.assertIsNone(first, f"{key} Y={y}: block {first} differs")
                cells += len(new)
        self.assertEqual(cells, 4 * 24 * BLOCKS_PER_SECTION)

    def test_the_biomes_are_a_block_each_and_read_as_stored(self):
        checked = 0
        for key, blocks in self.chunks.items():
            for y, section in blocks.sections.items():
                tag = section._tag.get("biomes")
                if tag is None:
                    self.assertIsNone(section.biomes)
                    continue
                self.assertIsNone(section.biomes_pending)
                self.assertIsNone(section.noise_biomes)
                expected = _hand_biomes(tag)
                got = [blocks.get_biome(i & 15, y * 16 + (i >> 8), (i >> 4) & 15)
                       for i in range(BLOCKS_PER_SECTION)]
                first = next((i for i, (a, b) in enumerate(zip(got, expected))
                              if a != b), None)
                self.assertIsNone(first, f"{key} Y={y}: block {first} differs")
                checked += 1
        self.assertEqual(checked, 4 * 24)

    def test_a_cell_whose_blocks_agree_holds_the_26_3_cell_s_biome(self):
        for key, blocks in self.chunks.items():
            old = self.modern[key]
            counts = [0, 0, 0, 0]
            for y0 in range(blocks.min_y, blocks.max_y + 1, 4):
                for z0 in range(0, 16, 4):
                    for x0 in range(0, 16, 4):
                        found = {blocks.get_biome(x0 + dx, y0 + dy, z0 + dz)
                                 for dy in range(4) for dz in range(4) for dx in range(4)}
                        counts[len(found) - 1] += 1
                        if len(found) == 1:
                            self.assertEqual(found, {old.get_biome(x0, y0, z0)},
                                             (key, x0, y0, z0))
            with self.subTest(chunk=key):
                self.assertEqual(tuple(counts), CELL_BIOMES[key])

    def test_repacking_reproduces_the_game_s_own_biome_bytes(self):
        checked = 0
        for blocks in self.chunks.values():
            for section in blocks.sections.values():
                container = section.biomes
                if container is None or "data" not in container._tag:
                    continue
                original = list(container._tag["data"])
                repacked = list(pack_indices(container.indices(), container._count,
                                             container.bits))
                self.assertEqual(container._count, BLOCKS_PER_SECTION)
                first = next((i for i, (a, b) in enumerate(zip(repacked, original))
                              if a != b), None)
                self.assertIsNone(first, f"{section}: word {first} differs")
                self.assertEqual(len(repacked), len(original))
                checked += 1
        self.assertGreater(checked, 50)

    def test_the_stored_heightmaps_are_the_blocks(self):
        for key, blocks in self.chunks.items():
            with self.subTest(chunk=key):
                self.assertEqual(blocks.stale_heightmaps(), {})

    def test_a_section_of_light_alone_below_the_world_is_outside_the_chunk(self):
        blocks = self.chunks[LIGHT_BELOW]
        below = blocks.sections[-5]
        self.assertIsNone(below.blocks, "fixture drifted: Y=-5 should hold light alone")
        self.assertIsNone(below.biomes)
        self.assertIsNotNone(below.sky_light())
        self.assertEqual(int(blocks._data["yPos"]) * 16, -64)
        self.assertEqual((blocks.min_y, blocks.max_y), (-64, 319))
        with self.assertRaises(IndexError):
            blocks.get(1, -65, 1)
        with self.assertRaises(IndexError):
            blocks.get_biome(1, -65, 1)
        self.assertEqual(blocks.get(1, -64, 1).name, "minecraft:bedrock")

    def test_reading_re_encodes_exactly(self):
        region = NBT.load(REGION)
        for chunk in region:
            blocks = Blocks(chunk)
            for section in blocks.sections.values():
                section.blocks and section.blocks.palette
                section.biomes and section.biomes.indices()
            self.assertEqual(chunk.compression, 2)
            self.assertEqual(encode(chunk.data, chunk.data_name), zlib.decompress(chunk._blob),
                             f"chunk ({chunk.local_x}, {chunk.local_z})")
        self.assertEqual(region.to_bytes(), self.original)


class WorldTests(unittest.TestCase):
    """The fixture as a world: its own level.dat over its one region."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="v26-4-world-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        region_dir = os.path.join(self.dir, "dimensions", "minecraft", "overworld", "region")
        os.makedirs(region_dir)
        self.region_path = os.path.join(region_dir, "r.-1.0.mca")
        self.level_path = os.path.join(self.dir, "level.dat")
        shutil.copyfile(V26_4_REGION, self.region_path)
        shutil.copyfile(V26_4_LEVEL_DAT, self.level_path)

    def _bytes(self) -> dict[str, bytes]:
        found = {}
        for root, _, files in os.walk(self.dir):
            for name in files:
                path = os.path.join(root, name)
                with open(path, "rb") as handle:
                    found[os.path.relpath(path, self.dir)] = handle.read()
        return found

    def test_the_level_dat_is_26_4_s(self):
        save = MinecraftSave.load(self.dir, dimensions=[OVERWORLD])
        self.assertEqual(int(save.level.root["Data"]["DataVersion"]), 5136)
        self.assertEqual(save.layout, "current")

    def test_loading_reading_and_saving_everything_changes_no_byte(self):
        before = self._bytes()
        save = MinecraftSave.load(self.dir, dimensions=[OVERWORLD])
        dim = save.dimension(OVERWORLD)
        for key in CELL_BIOMES:
            self.assertEqual(dim.chunk_status(*key), "minecraft:full")
            blocks = dim.blocks(*key)
            blocks.get(3, 70, 9)
            blocks.get_biome(3, 70, 9)
            blocks.stale_heightmaps()
        self.assertEqual(save.get_biome(-496, 70, 5), save.get_biome(-496, 70, 5))
        self.assertEqual(save.save(), 0)
        self.assertEqual(save.save(force_all=True), 2)
        self.assertEqual(self._bytes(), before)

    def test_an_edit_saves_reloads_and_leaves_the_other_chunks_byte_for_byte(self):
        save = MinecraftSave.load(self.dir, dimensions=[OVERWORLD])
        untouched = {key: zlib.decompress(save.dimension(OVERWORLD).chunk(*key)._blob)
                     for key in CELL_BIOMES if key != (-31, 0)}
        x, z = -31 * 16 + 5, 7
        self.assertTrue(save.set_block(x, 100, z, "minecraft:stone"))
        blocks = save.dimension(OVERWORLD).writable_blocks(-31, 0)
        before = blocks.get_biome(6, 100, 7)
        blocks.set_biome(5, 100, 7, "minecraft:desert")
        save.rebuild_heightmaps((x, 0, z), (x, 0, z))
        self.assertEqual(save.save(), 1)

        again = MinecraftSave.load(self.dir, dimensions=[OVERWORLD])
        self.assertEqual(again.get_block(x, 100, z).name, "minecraft:stone")
        self.assertEqual(again.get_biome(x, 100, z), "minecraft:desert")
        # one block, not its cell
        self.assertEqual(again.get_biome(x + 1, 100, z), before)
        chunk = again.dimension(OVERWORLD).blocks(-31, 0)
        self.assertEqual(chunk.status, "minecraft:full")
        self.assertEqual(chunk.data_version, 5136)
        self.assertEqual(chunk.surface_y(5, 7, "WORLD_SURFACE"), 100)
        self.assertEqual(chunk.stale_heightmaps(), {})
        region = NBT.load(self.region_path)
        for key, payload in untouched.items():
            chunk_ = region.chunk(key[0] & 31, key[1] & 31)
            self.assertEqual(zlib.decompress(chunk_._blob), payload, key)
        with open(self.region_path, "rb") as handle:
            self.assertEqual(region.to_bytes(), handle.read())


if __name__ == "__main__":
    unittest.main()
