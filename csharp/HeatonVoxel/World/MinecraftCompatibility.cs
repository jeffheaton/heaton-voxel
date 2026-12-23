// Twin of heaton_voxel/compatibility.py. Advance the write limit only after
// testing real saves. Installing a client or generating a registry cannot do it.
using System;
using System.Collections.Generic;
using System.Linq;
using HeatonVoxel.Blocks;
using HeatonVoxel.Nbt;

namespace HeatonVoxel.World
{
    public static class MinecraftCompatibility
    {
        public const string LatestGameVersion = "26.4.1";
        public const int LatestDataVersion = 5141;
        public const string RegistryGameVersion = BlockDefaults.GameVersion;
        public const int RegistryDataVersion = BlockDefaults.DataVersion;
        public const int MinTerrainVersion = 2825;
        public const int ModernStateVersion = 5006;
        public const int BlockBiomesVersion = 5116;
        public const int DimensionStorageVersion = 4772;

        /// <summary>Game-written fixtures for editing and chunk creation.</summary>
        public static IReadOnlyList<(string GameVersion, int DataVersion)> TestedReleases { get; } =
            Array.AsReadOnly(new[] { ("26.2", 4903), ("26.3", 5023), ("26.4", 5136),
                                     (LatestGameVersion, LatestDataVersion) });

        public static bool IsNewer(int dataVersion) => dataVersion > LatestDataVersion;

        /// <summary>Format eligibility alone. A save can still be read-only.</summary>
        public static bool CanEditTerrain(int dataVersion) =>
            dataVersion >= MinTerrainVersion && !IsNewer(dataVersion);

        internal static string NewerReason(int dataVersion) =>
            $"DataVersion {dataVersion} is newer than the last tested Minecraft "
            + $"{LatestGameVersion} (DataVersion {LatestDataVersion})";

        internal static void CheckVersion(int dataVersion, string subject)
        {
            if (IsNewer(dataVersion))
                throw new ReadOnlyChunkException($"{subject} is read-only. {NewerReason(dataVersion)}");
        }

        /// <summary>Read a stored int without truncating a malformed stamp. Zero if absent.</summary>
        public static int RecordVersion(TagCompound? data, string subject)
        {
            if (data?.Get("DataVersion") is not Tag stamp) return 0;
            if (stamp is not TagInt number)
                throw new NbtException($"{subject} has an invalid DataVersion");
            return number.Value;
        }

        /// <summary>Check independently versioned storage such as a player or entity chunk.</summary>
        public static void CheckRecord(TagCompound? data, string subject) =>
            CheckVersion(RecordVersion(data, subject), subject);

        internal static void CheckChunk(Chunk? chunk, string subject, bool deletingTerrain = false)
        {
            if (chunk == null) return;
            bool loaded = chunk.Loaded;
            try
            {
                if (chunk.Data == null)
                    throw new NbtException($"{subject} is unreadable: {chunk.ParseError}");
                CheckRecord(chunk.Data, subject);
                if (deletingTerrain)
                {
                    var facts = ChunkMetadata.Read(chunk.Data);
                    if (!CanEditTerrain(facts.DataVersion) || facts.Finished == null)
                        throw new ReadOnlyChunkException($"{subject} has an unknown or unsupported version or status");
                }
            }
            finally
            {
                if (!loaded) chunk.Release();
            }
        }

        /// <summary>Check both sides of changed slots, including removals and
        /// restamps. Unchanged compressed payloads need no decoding.</summary>
        public static void CheckRegionChanges(NbtFile? original, NbtFile? edited)
        {
            var keys = new HashSet<(int X, int Z)>();
            if (original != null) keys.UnionWith(original.Chunks.Keys);
            if (edited != null) keys.UnionWith(edited.Chunks.Keys);
            var region = edited ?? original;
            foreach (var key in keys.OrderBy(k => k.X).ThenBy(k => k.Z))
            {
                var a = original?.Chunk(key.X, key.Z);
                var b = edited?.Chunk(key.X, key.Z);
                if (a != null && b != null && a.CompressionScheme == b.CompressionScheme
                    && a.Timestamp == b.Timestamp && a.PayloadBytes().AsSpan().SequenceEqual(b.PayloadBytes()))
                    continue;
                int x = (region?.RegionX ?? 0) * 32 + key.X, z = (region?.RegionZ ?? 0) * 32 + key.Z;
                string subject = $"Chunk ({x}, {z})";
                CheckChunk(a, subject);
                CheckChunk(b, subject);
            }
        }
    }
}
