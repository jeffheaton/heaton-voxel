"""The game reader's inputs and checks, without needing a Minecraft install."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from fixtures import release_directory
from heaton_voxel import Blocks, NBT, compatibility
from heaton_voxel.nbt import TagInt
from tools import verify_minecraft_saves as reader


class GameReaderTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name)

    def test_each_release_and_mixed_region_receives_the_reference_edit(self):
        paths = [release_directory(game) / name for game in reader.RELEASES
                 for name in ("level.dat", reader.REGION.name)]
        originals = {path: path.read_bytes() for path in paths}
        cases = reader.prepare(self.work, compatibility.LATEST_DATA_VERSION)
        self.assertEqual([c["name"] for c in cases],
                         ["python-" + game for game in reader.RELEASES] + ["python-mixed"])
        for case in cases:
            with self.subTest(case=case["name"]):
                region = NBT.load(case["edited"])
                cx = -21 if case["name"] == "python-26.2" else -31
                first = Blocks(region.chunks[cx & 31, 0])
                second = Blocks(region.chunks[(cx + 1) & 31, 0])
                player = NBT.load(case["player"]).root
                self.assertEqual(player["DataVersion"], case["version"])
                for key, slot, count in (("Inventory", 0, 9), ("EnderItems", 3, 7)):
                    stack, = player[key]
                    self.assertEqual((stack["Slot"], stack["id"], stack["count"]),
                                     (slot, "minecraft:redstone_torch", count))
                self.assertEqual(first.get(6, 185, 6).name, case["ice"])
                for y in (183, 190):
                    self.assertEqual(first.get(15, y, 2).name, "minecraft:diamond_block")
                    self.assertEqual(second.get(0, y, 3).name, "minecraft:diamond_block")
                for y in (60, 67):
                    self.assertEqual(first.get_biome(4, y, 7), case["biome"])
                    if case["mixed"]:
                        self.assertIn([-21, 0, 4903], case["chunks"])
                        self.assertEqual(Blocks(region.chunks[11, 0]).get_biome(4, y, 7), case["biome"])
        for path, original in originals.items():
            self.assertEqual(path.read_bytes(), original)

    def test_older_client_does_not_attempt_newer_chunks_or_unfinished_terrain(self):
        case, = reader.prepare(self.work, 4903)
        self.assertEqual(len(case["chunks"]), 14)
        self.assertTrue(all(v == 4903 for _, _, v in case["chunks"]))
        with self.assertRaisesRegex(ValueError, "no supported fixtures"):
            reader.prepare(self.work, 4800)

    def test_missing_slot_and_restamp_are_detected_before_java(self):
        case, = reader.prepare(self.work, 4903)
        region = NBT.load(case["edited"])
        region.chunks[11, 0].data["DataVersion"] = TagInt(5023)
        region.save()
        with self.assertRaisesRegex(ValueError, "metadata"):
            reader.chunks_to_verify(case["original"], case["edited"], 4903, False)
        del region.chunks[11, 0]
        region.save()
        with self.assertRaisesRegex(ValueError, "lost or gained"):
            reader.chunks_to_verify(case["original"], case["edited"], 4903, False)

    def test_unity_pair_uses_edit_then_restore_and_requires_the_restored_world(self):
        with self.assertRaisesRegex(ValueError, "CurrentWorldCheck"):
            reader.unity_pair(self.work)
        backups = self.work / "backups" / "example"
        for kind, data in (("edit", b"before"), ("restore", b"after")):
            for name in (reader.REGION, reader.PLAYER):
                path = backups / kind / "files" / name
                path.parent.mkdir(parents=True)
                path.write_bytes(data)
            (backups / kind / "manifest.json").write_text('{"kind":"' + kind + '"}')
        for name in (reader.REGION, reader.PLAYER):
            live = self.work / "world" / name
            live.parent.mkdir(parents=True)
            live.write_bytes(b"before")
        original, edited = reader.unity_pair(self.work)
        self.assertEqual((original / reader.REGION).read_bytes(), b"before")
        self.assertEqual((edited / reader.REGION).read_bytes(), b"after")
        (self.work / "world" / reader.PLAYER).write_bytes(b"after")
        with self.assertRaisesRegex(ValueError, "restored .* differs"):
            reader.unity_pair(self.work)

    def test_java_exit_alone_does_not_prove_the_cases_ran(self):
        info = {"id": "26.2", "world_version": 4903}
        with mock.patch.object(reader, "game_classpath", return_value=(["local.jar"], info)), \
                mock.patch.object(subprocess, "run",
                                  return_value=subprocess.CompletedProcess([], 0, "", "")), \
                mock.patch("builtins.print"):
            with self.assertRaisesRegex(ValueError, "reader failed"):
                reader.verify("26.2")
            with self.assertRaisesRegex(ValueError, "unexpected installed client"):
                reader.verify("26.3")
