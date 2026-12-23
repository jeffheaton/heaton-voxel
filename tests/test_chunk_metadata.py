"""Positive evidence for destructive chunk searches, without section decoding."""

import unittest

from fixtures import (FIXTURE_REGION, LEGACY_REGION, MODERN_REGION,
                      V26_4_REGION, V26_4_1_REGION)
from heaton_voxel import Blocks, ChunkMetadata, NBT, parse_snbt


def read(snbt):
    return ChunkMetadata.read(parse_snbt(snbt))


class ChunkMetadataTests(unittest.TestCase):
    def test_matches_the_block_reader_on_game_written_chunks(self):
        for path in (LEGACY_REGION, FIXTURE_REGION, MODERN_REGION,
                     V26_4_REGION, V26_4_1_REGION):
            for key, chunk in NBT.load(path).chunks.items():
                with self.subTest(path=path, key=key):
                    facts = ChunkMetadata.read(chunk.data)
                    blocks = Blocks(chunk)
                    holder = chunk.data.get("Level", chunk.data)
                    self.assertEqual(facts.data_version, blocks.data_version)
                    self.assertEqual(facts.status, blocks.status)
                    self.assertIs(facts.finished, blocks.finished)
                    self.assertEqual(facts.inhabited_time, holder["InhabitedTime"])

    def test_only_recognized_stages_prove_a_chunk_is_unfinished(self):
        for version, status, finished in (
            (1631, "postprocessed", True), (1631, "lighted", False),
            (1908, "fullchunk", True), (1908, "postprocessed", None),
            (2586, "full", True), (2586, "liquid_carvers", False),
            (4903, "liquid_carvers", None), (4903, "carvers", False),
            (5023, "carvers", None), (5023, "terrain", False),
            (5023, "noise_biomes", None), (5136, "noise_biomes", False),
            (5141, "minecraft:features", False), (5141, "full", True),
            (5141, "other:features", None), (5141, "future_stage", None),
        ):
            with self.subTest(version=version, status=status):
                key = "status" if version >= 5116 else "Status"
                field = f'{key}:"{status}"'
                if version <= 2730:
                    field = "Level:{" + field + "}"
                facts = read(f"{{DataVersion:{version},{field}}}")
                self.assertEqual(facts.status, status)
                self.assertIs(facts.finished, finished)

    def test_missing_invalid_or_unsupported_evidence_is_unknown(self):
        for sample in (
            '{}', '{status:"full",InhabitedTime:0L}',
            '{DataVersion:5141L,status:"features",InhabitedTime:0L}',
            '{DataVersion:2800,Status:"features",InhabitedTime:0L}',
            '{DataVersion:2147483647,status:"full",InhabitedTime:0L}',
            '{DataVersion:2586,Status:"full",InhabitedTime:0L}',
            '{DataVersion:2586,Level:7}',
            '{DataVersion:5141,Status:"minecraft:features"}',
            '{DataVersion:4903,status:"full"}',
            '{DataVersion:5141,status:5,InhabitedTime:0}',
            '{DataVersion:5141,status:{},InhabitedTime:"0"}',
        ):
            with self.subTest(sample=sample):
                facts = read(sample)
                self.assertIsNone(facts.finished)
                self.assertIsNone(facts.inhabited_time)

    def test_only_nonnegative_longs_supply_ticks(self):
        for value, expected in (("0L", 0), ("9223372036854775807L", 2**63 - 1),
                                ("-1L", None), ("1.0d", None), ("0b", None)):
            with self.subTest(value=value):
                facts = read(f'{{DataVersion:5141,status:"full",InhabitedTime:{value}}}')
                self.assertIs(facts.finished, True)
                self.assertEqual(facts.inhabited_time, expected)


if __name__ == "__main__":
    unittest.main()
