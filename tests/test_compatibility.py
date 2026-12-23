"""Write boundaries for future worlds and mixed-version region files."""

from pathlib import Path
import shutil
import unittest

from heaton_voxel import compatibility as compat
from heaton_voxel.blocks import ReadOnlyChunk
from heaton_voxel.craft import block_registry, item_registry
from heaton_voxel.nbt import NBT, NBTError, TagInt, TagLong
from heaton_voxel.world import MinecraftSave, ReadOnlySave
from tests.test_create_chunks import _restamp, _world
from tests.test_delete_chunks import DeleteBase

FUTURE = compat.LATEST_DATA_VERSION + 1
HERE = (-490, 185, 6)
NEXT = (-470, 185, 6)


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = _world(5141)
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.path = Path(self.directory, "dimensions/minecraft/overworld/region/r.-1.0.mca")

    def mixed(self):
        region = NBT.load(self.path)
        region.chunks[2, 0].data["DataVersion"] = TagInt(FUTURE)
        region.save()
        return MinecraftSave.load(self.directory)

    def test_registry_targets_and_format_bounds(self):
        self.assertEqual(compat.TESTED_RELEASES[-1],
                         (compat.REGISTRY_GAME_VERSION, compat.REGISTRY_DATA_VERSION))
        for table in (block_registry, item_registry):
            self.assertEqual((table.GAME_VERSION, table.DATA_VERSION), compat.TESTED_RELEASES[-1])
        self.assertEqual(item_registry.VERSIONS, tuple(v for _, v in compat.TESTED_RELEASES))
        self.assertFalse(compat.can_edit_terrain(0))
        self.assertFalse(compat.can_edit_terrain(2730))
        self.assertTrue(compat.can_edit_terrain(2825))
        self.assertTrue(compat.can_edit_terrain(compat.LATEST_DATA_VERSION))
        self.assertFalse(compat.can_edit_terrain(FUTURE))

    def test_newer_level_opens_read_only_even_with_supported_terrain(self):
        _restamp(self.directory, FUTURE)
        save = MinecraftSave.load(self.directory)
        self.assertEqual(save.data_version, FUTURE)
        self.assertIn(compat.LATEST_GAME_VERSION, save.read_only)
        self.assertIsNotNone(save.get_block(*HERE))
        self.assertFalse(save.set_block(*HERE, "minecraft:stone"))
        with self.assertRaises(ReadOnlyChunk):
            save.dimension().blocks(-31, 0).set(6, 185, 6, "minecraft:stone")
        with self.assertRaises(ReadOnlySave):
            save.set_allow_commands(True)
        with self.assertRaises(ReadOnlySave):
            save.delete_chunks(HERE, NEXT)
        with self.assertRaises(ReadOnlySave):
            save.save(force=True, force_all=True, before_write=self.fail)

    def test_newer_neighbor_is_readable_and_preserved_across_a_supported_edit(self):
        save = self.mixed()
        dim = save.dimension()
        self.assertIsNone(save.read_only)
        original = dim.chunk(-30, 0).payload()
        neighbor = dim.blocks(-30, 0)
        self.assertTrue(neighbor.read_only)
        self.assertIsNotNone(neighbor.get_biome(1, 70, 2))
        self.assertFalse(save.set_block(*NEXT, "minecraft:stone"))
        with self.assertRaisesRegex(ReadOnlyChunk, "newer"):
            neighbor.set_biome(1, 70, 2, "minecraft:forest")
        with self.assertRaises(ReadOnlyChunk):
            neighbor.sections[4].biomes.fill_all("minecraft:forest")
        with self.assertRaisesRegex(ReadOnlyChunk, "newer"):
            save.delete_chunks(HERE, NEXT)
        self.assertIsNotNone(dim.chunk(-31, 0))
        self.assertTrue(save.set_block(*HERE, "minecraft:stone"))
        self.assertEqual(save.save(), 1)
        self.assertEqual(NBT.load(self.path).chunks[2, 0].payload(), original)

    def test_raw_replacement_removal_and_downgrade_are_refused_before_any_write(self):
        save = self.mixed()
        region = save.dimension().region(-1, 0)
        original = self.path.read_bytes()
        save.set_allow_commands(True)
        protected = region.chunks[2, 0]
        protected.data["DataVersion"] = TagInt(5141)
        protected.data["InhabitedTime"] = TagLong(7)
        protected.release()
        with self.assertRaises(ReadOnlyChunk):
            save.save(before_write=self.fail)
        del region.chunks[2, 0]
        with self.assertRaises(ReadOnlyChunk):
            save.save(before_write=self.fail)
        self.assertEqual(self.path.read_bytes(), original)

    def test_history_rolls_back_the_whole_unverified_edit(self):
        save = self.mixed()
        edit = save.begin_edit()
        self.assertTrue(save.set_block(*HERE, "minecraft:stone"))
        save.dimension().chunk(-30, 0).data["InhabitedTime"] = TagLong(9)
        with self.assertRaises(ReadOnlyChunk):
            edit.complete()
        self.assertFalse(edit.changed)
        self.assertEqual(save.save(), 0)
        save.begin_edit().rollback()

    def test_unknown_status_is_not_permission_to_delete(self):
        save = MinecraftSave.load(self.directory)
        chunk = save.dimension().chunk(-30, 0)
        chunk.data["future_status"] = chunk.data.pop("status")
        with self.assertRaisesRegex(ReadOnlyChunk, "unknown"):
            save.delete_chunks(HERE, NEXT)
        self.assertIsNotNone(save.dimension().chunk(-31, 0))

    def test_malformed_world_version_cannot_wrap_to_a_supported_version(self):
        level = NBT.load(Path(self.directory, "level.dat"))
        level.root["Data"]["DataVersion"] = TagLong((1 << 32) + 5141)
        level.save()
        with self.assertRaisesRegex(NBTError, "invalid DataVersion"):
            MinecraftSave.load(self.directory)

    def test_malformed_stamp_is_not_permission_to_delete(self):
        save = MinecraftSave.load(self.directory)
        save.dimension().chunk(-30, 0).data["DataVersion"] = TagLong(1 << 40)
        with self.assertRaisesRegex(NBTError, "invalid DataVersion"):
            save.delete_chunks(HERE, NEXT)
        self.assertIsNotNone(save.dimension().chunk(-31, 0))


class CompanionTests(DeleteBase):
    def test_newer_entity_storage_blocks_writes_and_bulk_deletion(self):
        self.assertTrue(self.save.spawn_entity("minecraft:pig", 17, 70, 1))
        dim = self.save.dimension()
        entities = dim.entity_chunk(1, 0).data
        entities["DataVersion"] = TagInt(FUTURE)
        pig = entities["Entities"][0]
        self.assertIsNotNone(self.save.copy_entity(pig))
        with self.assertRaises(ReadOnlyChunk):
            self.save.delete_entity(pig)
        with self.assertRaises(ReadOnlyChunk):
            self.save.spawn_entity("minecraft:pig", 17, 70, 1)
        with self.assertRaises(ReadOnlyChunk):
            self.save.delete_chunks((0, 0, 0), (31, 0, 0))
        self.assertIsNotNone(dim.chunk(0, 0))
        self.assertEqual(len(entities["Entities"]), 1)

    def test_newer_poi_blocks_bulk_deletion_and_invalidation(self):
        self.write_poi([(0, 0), (1, 0)])
        self.save = MinecraftSave.load(self.dir)
        poi = self.save.dimension().poi_region(0, 0)
        poi.chunks[1, 0].data["DataVersion"] = TagInt(FUTURE)
        for operation in (self.save.delete_chunks, self.save.invalidate_poi):
            with self.assertRaises(ReadOnlyChunk):
                operation((0, 0, 0), (31, 0, 0))
            self.assertEqual(len(poi.chunks), 2)
            self.assertIsNotNone(self.save.dimension().chunk(0, 0))

    def test_newer_player_file_blocks_player_and_joint_game_mode_edits(self):
        player = self.save._load_player()
        player["DataVersion"] = TagInt(FUTURE)
        original = self.save.level.to_bytes()
        self.assertIsNotNone(self.save.player_position())
        with self.assertRaises(ReadOnlyChunk):
            self.save.set_player_position(1, 1, 1)
        with self.assertRaises(ReadOnlyChunk):
            self.save.set_game_type("creative")
        self.assertEqual(self.save.level.to_bytes(), original)
