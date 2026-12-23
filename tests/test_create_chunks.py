"""Chunks built from nothing, held to the chunks the game builds.

``empty_chunk`` makes a finished chunk of air the way the game writes one,
and these hold it to the game's own finished chunks in all four fixtures --
26.2 in ``fixtures/r.-1.0.mca``, 26.3 in ``fixtures/modern/``, 26.4 in
``fixtures/v26_4/`` and 26.4.1 in ``fixtures/v26_4_1/`` -- key for key, in
the game's order, type for type, an all-air section tag for tag, a section
of one biome tag for tag. Then ``create_chunks`` over a copy of each: it
builds only where the world has no chunk, names what it leaves, makes the
region files and the dimension it needs, stamps the newest DataVersion read
off the game not newer than the world's (its own for each of the four,
a refusal for a newer world), and what it builds saves, reloads and takes a
build like any chunk the game made.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel import nbt  # noqa: E402
from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    EMPTY_CHUNK_DATA_VERSIONS,
    EMPTY_CHUNK_MAX_DATA_VERSION,
    EMPTY_CHUNK_MIN_DATA_VERSION,
    MODERN_STATE_DATA_VERSION,
    Blocks,
    empty_chunk,
    empty_chunk_stamp,
)
from heaton_voxel.nbt import NBT, NBTError, TagCompound, TagInt, TagList  # noqa: E402
from heaton_voxel.world import END, NETHER, OVERWORLD, MinecraftSave, ReadOnlySave  # noqa: E402

FIXTURES = os.path.join(_ROOT, "fixtures")
#: (region file, level.dat) of each fixture world, and the DataVersion its
#: finished chunks carry.
WORLDS = {
    4903: (os.path.join(FIXTURES, "r.-1.0.mca"), os.path.join(FIXTURES, "level.dat")),
    5023: (os.path.join(FIXTURES, "modern", "r.-1.0.mca"),
           os.path.join(FIXTURES, "modern", "level.dat")),
    5136: (os.path.join(FIXTURES, "v26_4", "r.-1.0.mca"),
           os.path.join(FIXTURES, "v26_4", "level.dat")),
    5141: (os.path.join(FIXTURES, "v26_4_1", "r.-1.0.mca"),
           os.path.join(FIXTURES, "v26_4_1", "level.dat")),
}


def _game_chunks(version: int) -> list[TagCompound]:
    """Every finished chunk the game wrote at ``version``, in key order;
    its status read as the library reads it, by the chunk's DataVersion."""
    region = NBT.load(WORLDS[version][0])
    found = [region.chunks[key].data for key in sorted(region.chunks)]
    return [data for data in found if data is not None and Blocks(data).finished]


def _game_chunk(version: int) -> TagCompound:
    """A finished chunk the game wrote at ``version``."""
    chunks = _game_chunks(version)
    if not chunks:
        raise AssertionError(f"no finished chunk in the {version} fixture")
    return chunks[0]


def _shape(tag):
    """A tag's types and keys, in order, with no values: what the game's
    reader asks of a chunk before it asks what is in it."""
    if isinstance(tag, TagCompound):
        return ("compound", tuple((key, _shape(value)) for key, value in tag.items()))
    if isinstance(tag, TagList):
        first = _shape(tag[0]) if tag else None
        return ("list", tag.element_type if tag else "empty", first)
    return type(tag).__name__


def _world(version: int) -> str:
    """A copy of a fixture world, overworld only."""
    directory = tempfile.mkdtemp(prefix="heaton-voxel-create-")
    region_dir = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region_dir)
    region, level = WORLDS[version]
    shutil.copyfile(region, os.path.join(region_dir, "r.-1.0.mca"))
    shutil.copyfile(level, os.path.join(directory, "level.dat"))
    return directory


def _restamp(directory: str, version: int) -> None:
    level = NBT.load(os.path.join(directory, "level.dat"))
    level.root["Data"]["DataVersion"] = TagInt(version)
    level.save(os.path.join(directory, "level.dat"))


class EmptyChunkShapeTests(unittest.TestCase):
    """An empty chunk is the game's finished chunk with nothing in it."""

    def built(self, version: int) -> TagCompound:
        game = _game_chunk(version)
        return empty_chunk(int(game["xPos"]), int(game["zPos"]), data_version=version,
                           min_section=int(game["yPos"]), max_section=19,
                           biome="minecraft:plains")

    def test_its_keys_are_the_game_s_in_the_game_s_order(self):
        for version in WORLDS:
            with self.subTest(version=version):
                game = _game_chunk(version)
                ours = self.built(version)
                # blending_data is what the game leaves on a chunk it
                # upgraded from an older world, never on one it built
                theirs = [key for key in game if key != "blending_data"]
                self.assertEqual(list(ours), theirs)

    def test_every_field_is_of_the_game_s_type(self):
        for version in WORLDS:
            with self.subTest(version=version):
                game = _game_chunk(version)
                ours = self.built(version)
                for key in ours:
                    if key in ("sections", "Heightmaps", "structures", "PostProcessing",
                               "block_entities", "block_ticks", "fluid_ticks"):
                        continue
                    self.assertIs(type(ours[key]), type(game[key]), key)
                self.assertEqual(list(ours["Heightmaps"]), list(game["Heightmaps"]))
                for name in ours["Heightmaps"]:
                    self.assertEqual(len(ours["Heightmaps"][name]), len(game["Heightmaps"][name]))
                self.assertEqual(list(ours["structures"]), list(game["structures"]))
                self.assertEqual(_shape(ours["PostProcessing"]), _shape(game["PostProcessing"]))
                for key in ("block_entities", "block_ticks"):
                    self.assertEqual(_shape(ours[key]), _shape(game[key]), key)

    def test_an_all_air_section_is_the_game_s_all_air_section(self):
        for version in WORLDS:
            with self.subTest(version=version):
                game = _game_chunk(version)
                ours = self.built(version)
                top = game["sections"][-1]
                self.assertEqual(list(ours["sections"][-1]), list(top))
                # the game's highest section in both fixtures holds air alone
                self.assertEqual(nbt.encode(TagCompound({"v": ours["sections"][-1]["block_states"]})),
                                 nbt.encode(TagCompound({"v": top["block_states"]})))
                self.assertEqual(int(ours["sections"][-1]["Y"]), int(top["Y"]))

    def test_the_fixtures_are_the_versions_read(self):
        self.assertEqual(tuple(WORLDS), EMPTY_CHUNK_DATA_VERSIONS)
        self.assertEqual((EMPTY_CHUNK_MIN_DATA_VERSION, EMPTY_CHUNK_MAX_DATA_VERSION),
                         (4903, 5141))
        for version in WORLDS:
            with self.subTest(version=version):
                self.assertEqual(int(_game_chunk(version)["DataVersion"]), version)
                level = NBT.load(WORLDS[version][1])
                self.assertEqual(int(level.root["Data"]["DataVersion"]), version)

    def test_every_fixture_region_and_level_dat_round_trips_byte_for_byte(self):
        for version, paths in WORLDS.items():
            for path in paths:
                with self.subTest(version=version, file=os.path.basename(path)):
                    with open(path, "rb") as handle:
                        raw = handle.read()
                    loaded = NBT.load(path)
                    self.assertEqual(loaded.to_bytes(), raw)
                    if loaded.kind == "region":
                        for chunk in loaded.chunks.values():
                            self.assertIsNotNone(chunk.data)
                            self.assertEqual(int(chunk.data["DataVersion"]), version)
                            chunk.release()
                        self.assertEqual(loaded.to_bytes(), raw)

    def test_26_4_1_writes_its_chunks_as_26_4_does(self):
        # Its one new fixer clears an upgraded chunk's maps, which the game
        # computes again on load: its own chunks keep all four, each the
        # blocks', keyed in 26.4's order
        older, newer = _game_chunks(5136), _game_chunks(5141)
        self.assertEqual(len(older), len(newer))
        for before, after in zip(older, newer):
            with self.subTest(chunk=(int(after["xPos"]), int(after["zPos"]))):
                self.assertEqual(list(after), list(before))
                self.assertEqual(list(after["Heightmaps"]), list(before["Heightmaps"]))
                self.assertEqual(Blocks(after).stale_heightmaps(), {})
                self.assertTrue(Blocks(after).block_biomes)

    def test_the_status_is_under_the_name_the_game_reads(self):
        # 26.4's MoveNoiseBiomesFix renamed it, and the game's hash map put
        # the new name last where the old one stood first
        for version in WORLDS:
            with self.subTest(version=version):
                ours = self.built(version)
                renamed = version >= BLOCK_BIOMES_DATA_VERSION
                self.assertEqual(list(ours)[-1 if renamed else 0],
                                 "status" if renamed else "Status")
                self.assertNotIn("Status" if renamed else "status", ours)
                self.assertEqual(Blocks(ours).status, "minecraft:full")

    def test_a_section_of_one_biome_is_the_game_s_section_of_one_biome(self):
        # Stored the same at either resolution: the palette alone. Each
        # fixture's first finished chunk holding such a section, with ours
        # built under its biome
        for version in WORLDS:
            with self.subTest(version=version):
                game = next(
                    section["biomes"]
                    for data in _game_chunks(version) for section in data["sections"]
                    if "biomes" in section and "data" not in section["biomes"])
                biome = str(game["palette"][0])
                ours = empty_chunk(0, 0, data_version=version, min_section=-4,
                                   max_section=19, biome=biome)
                for section in ours["sections"]:
                    self.assertEqual(nbt.encode(TagCompound({"v": section["biomes"]})),
                                     nbt.encode(TagCompound({"v": game})))
                chunk = Blocks(ours)
                self.assertEqual(chunk.block_biomes, version >= BLOCK_BIOMES_DATA_VERSION)
                self.assertEqual(len(chunk.sections[0].biomes.indices()),
                                 4096 if chunk.block_biomes else 64)
                self.assertEqual({chunk.get_biome(x, y, z) for x in (0, 7, 15)
                                  for y in (-64, 0, 319) for z in (0, 9, 15)}, {biome})

    def test_it_is_finished_unlit_and_air_throughout(self):
        for version in WORLDS:
            with self.subTest(version=version):
                chunk = Blocks(self.built(version))
                self.assertTrue(chunk.finished)
                self.assertEqual(chunk.modern_states, version >= MODERN_STATE_DATA_VERSION)
                self.assertEqual((chunk.min_y, chunk.max_y), (-64, 319))
                self.assertEqual(chunk.histogram(), {chunk.get(0, -64, 0): 16 * 16 * 384})
                self.assertEqual(str(chunk.get(15, 319, 15)), "minecraft:air")
                self.assertEqual(chunk.stale_heightmaps(), {})
                data = self.built(version)
                self.assertEqual(int(data["isLightOn"]), 0)
                self.assertFalse(any("BlockLight" in s or "SkyLight" in s for s in data["sections"]))

    def test_only_a_version_whose_chunk_has_been_read_is_built(self):
        for version in (EMPTY_CHUNK_MIN_DATA_VERSION - 1, EMPTY_CHUNK_MAX_DATA_VERSION + 1):
            with self.assertRaisesRegex(NBTError, "no finished chunk of DataVersion"):
                empty_chunk(0, 0, data_version=version, min_section=-4, max_section=19,
                            biome="minecraft:plains")
        with self.assertRaises(NBTError):
            empty_chunk(0, 0, data_version=5023, min_section=2, max_section=1,
                        biome="minecraft:plains")
        with self.assertRaises(NBTError):
            empty_chunk(0, 0, data_version=5023, min_section=0, max_section=1, biome="")


class CreateChunksTests(unittest.TestCase):
    def setUp(self):
        self.directory = _world(4903)
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.save = MinecraftSave.load(self.directory)

    def test_it_builds_only_where_there_is_no_chunk_and_names_the_rest(self):
        # chunks -32..-30 by 27..30: (-32, 28) stopped at initialize_light
        # and (-32, 29) at carvers; the rest the world has never made
        result = self.save.create_chunks((-512, 0, 432), (-465, 0, 495))
        self.assertEqual(result.chunks_created, 10)
        self.assertEqual(result.unfinished_chunks, [(-32, 28), (-32, 29)])
        self.assertEqual(result.existing_chunks, [])
        self.assertFalse(result.complete)
        self.assertEqual(result.regions_created, 0)
        dim = self.save.dimension(OVERWORLD)
        self.assertEqual(dim.chunk_status(-32, 28), "minecraft:initialize_light")
        self.assertEqual(dim.chunk_status(-31, 28), "minecraft:full")
        # and a finished chunk the world made is left alone
        again = self.save.create_chunks((-448, 0, 224), (-433, 0, 239))
        self.assertEqual((again.chunks_created, again.existing_chunks), (0, [(-28, 14)]))
        self.assertTrue(again.complete)

    def test_what_it_builds_takes_a_build_and_reads_back_from_disk(self):
        result = self.save.create_chunks((640, 0, 640), (671, 0, 655))
        self.assertEqual((result.chunks_created, result.regions_created), (2, 1))
        self.assertEqual((result.data_version, result.min_y, result.max_y, result.biome),
                         (4903, -64, 319, "minecraft:plains"))
        self.save.fill((640, 60, 640), (660, 62, 650), "minecraft:stone")
        self.assertTrue(self.save.place_block(645, 63, 645, "minecraft:oak_fence"))
        self.save.rebuild_heightmaps((640, 0, 640), (671, 0, 655))
        self.save.save()
        self.assertTrue(os.path.exists(os.path.join(
            self.directory, "dimensions", "minecraft", "overworld", "region", "r.1.1.mca")))
        again = MinecraftSave.load(self.directory)
        self.assertEqual(str(again.get_block(650, 62, 645)), "minecraft:stone")
        self.assertEqual(str(again.get_block(661, 62, 645)), "minecraft:air")
        self.assertEqual(again.surface_y(650, 645), 62)
        self.assertEqual(again.dimension().chunk_status(41, 40), "minecraft:full")
        # a built region round-trips byte for byte like any other
        path = os.path.join(self.directory, "dimensions", "minecraft", "overworld",
                            "region", "r.1.1.mca")
        with open(path, "rb") as handle:
            self.assertEqual(NBT.load(path).to_bytes(), handle.read())

    def test_a_dimension_never_visited_is_made_at_its_own_height(self):
        result = self.save.create_chunks((0, 0, 0), (15, 0, 15), dimension=NETHER)
        self.assertEqual((result.min_y, result.max_y, result.biome),
                         (0, 255, "minecraft:nether_wastes"))
        end = self.save.create_chunks((0, 0, 0), (0, 0, 0), dimension=END)
        self.assertEqual(end.biome, "minecraft:the_end")
        self.save.save()
        again = MinecraftSave.load(self.directory)
        self.assertEqual(again.dimension(NETHER).chunk_status(0, 0), "minecraft:full")
        self.assertEqual(sorted(again.dimensions), sorted([OVERWORLD, NETHER, END]))

    def test_the_height_is_read_off_the_dimension_s_own_chunks(self):
        dim = self.save.dimension(OVERWORLD)
        self.assertEqual(dim.section_range(), (-4, 19))

    def test_the_stamp_is_the_newest_read_not_newer_than_the_world(self):
        result = self.save.create_chunks((640, 0, 640), (640, 0, 640))
        self.assertEqual(result.data_version, 4903)
        # The stamp helper still rounds down. A world past the last
        # verified release opens read-only before any chunks can be made.
        for world, stamped in ((4950, 4903), (5100, 5023), (5116, 5023),
                               (5137, 5136), (5200, EMPTY_CHUNK_MAX_DATA_VERSION)):
            with self.subTest(world=world):
                self.assertEqual(empty_chunk_stamp(world), stamped)
                newer = _world(4903)
                self.addCleanup(shutil.rmtree, newer, ignore_errors=True)
                _restamp(newer, world)
                save = MinecraftSave.load(newer)
                if world > EMPTY_CHUNK_MAX_DATA_VERSION:
                    with self.assertRaises(ReadOnlySave):
                        save.create_chunks((640, 0, 640), (640, 0, 640))
                    continue
                built = save.create_chunks((640, 0, 640), (640, 0, 640))
                self.assertEqual(built.data_version, stamped)
        for version in EMPTY_CHUNK_DATA_VERSIONS:
            self.assertEqual(empty_chunk_stamp(version), version)
        with self.assertRaisesRegex(NBTError, "older than the oldest finished chunk"):
            empty_chunk_stamp(EMPTY_CHUNK_MIN_DATA_VERSION - 1)
        older = _world(4903)
        self.addCleanup(shutil.rmtree, older, ignore_errors=True)
        _restamp(older, 4440)
        with self.assertRaisesRegex(NBTError, "older than the oldest finished chunk"):
            MinecraftSave.load(older).create_chunks((640, 0, 640), (640, 0, 640))

    def test_a_26_3_world_gets_26_3_chunks(self):
        directory = _world(5023)
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        save = MinecraftSave.load(directory)
        result = save.create_chunks((-416, 0, 0), (-401, 0, 15))
        self.assertEqual((result.chunks_created, result.data_version), (1, 5023))
        palette = save.dimension().chunk(-26, 0).data["sections"][0]["block_states"]["palette"]
        self.assertEqual(list(palette), ["minecraft:air"])     # the bare-id codec

    def test_a_26_4_world_gets_26_4_chunks(self):
        for version in (5136, 5141):
            with self.subTest(version=version):
                self.check_a_26_4_world(version)

    def check_a_26_4_world(self, version):
        """A 26.4 or 26.4.1 world gets chunks of its own version, in 26.4's
        form."""
        directory = _world(version)
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        save = MinecraftSave.load(directory)
        result = save.create_chunks((-416, 0, 0), (-401, 0, 15), biome="minecraft:taiga")
        self.assertEqual((result.chunks_created, result.data_version), (1, version))
        data = save.dimension().chunk(-26, 0).data
        self.assertEqual(data["status"], "minecraft:full")
        self.assertNotIn("Status", data)
        built = save.dimension().blocks(-26, 0)
        self.assertTrue(built.finished and built.block_biomes and built.modern_states)
        self.assertEqual(built.get_biome(5, 70, 11), "minecraft:taiga")
        self.assertEqual(len(built.sections[4].biomes.indices()), 4096)
        save.fill((-410, 62, 2), (-404, 62, 8), "minecraft:stone")
        save.set_biome(-410, 63, 2, "minecraft:river")     # the cell's 64 blocks
        save.rebuild_heightmaps((-416, 0, 0), (-401, 0, 15))
        save.save()
        path = os.path.join(directory, "dimensions", "minecraft", "overworld",
                            "region", "r.-1.0.mca")
        with open(path, "rb") as handle:
            self.assertEqual(NBT.load(path).to_bytes(), handle.read())
        again = MinecraftSave.load(directory)
        self.assertEqual(again.dimension().chunk_status(-26, 0), "minecraft:full")
        self.assertEqual(again.surface_y(-407, 5), 62)
        # the cell is x -412..-409, y 60..63, z 0..3
        self.assertEqual(again.get_biome(-409, 60, 3), "minecraft:river")
        self.assertEqual(again.get_biome(-408, 60, 3), "minecraft:taiga")
        self.assertEqual(again.get_biome(-409, 64, 3), "minecraft:taiga")
        # the game's own chunks beside it are left as it found them
        self.assertEqual(again.dimension().chunk_status(-31, 0), "minecraft:full")
        self.assertEqual(int(again.dimension().chunk(-31, 0).data["DataVersion"]), version)

    def test_one_chunk_is_refused_where_one_stands(self):
        dim = self.save.dimension(OVERWORLD)
        for chunk in ((-28, 14), (-32, 28)):
            with self.assertRaisesRegex(NBTError, "already exists"):
                dim.create_chunk(*chunk, data_version=4903, biome="minecraft:plains")
        built = dim.create_chunk(100, 100, data_version=4903, biome="minecraft:desert")
        self.assertEqual(built.get_biome(0, 0, 0), "minecraft:desert")
        self.assertIs(dim.blocks(100, 100), built)

    def test_a_region_built_and_left_empty_is_not_written(self):
        dim = self.save.dimension(OVERWORLD)
        dim.region(9, 9, create=True)
        self.save.save()
        self.assertFalse(os.path.exists(os.path.join(
            self.directory, "dimensions", "minecraft", "overworld", "region", "r.9.9.mca")))


if __name__ == "__main__":
    unittest.main()
