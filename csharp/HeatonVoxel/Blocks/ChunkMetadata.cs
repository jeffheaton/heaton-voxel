// Twin of heaton_voxel.blocks.ChunkMetadata.
using System;
using HeatonVoxel.Nbt;
using HeatonVoxel.World;

namespace HeatonVoxel.Blocks
{
    /// <summary>Generation and visitation evidence without decoding any sections.
    /// An unsupported version or layout leaves both answers unknown.</summary>
    public readonly struct ChunkMetadata
    {
        /// <summary>Zero when the DataVersion tag is missing or malformed.</summary>
        public int DataVersion { get; }
        public string? Status { get; }

        /// <summary>True for a completed chunk, false for a recognized earlier
        /// stage, null when the stage cannot be established.</summary>
        public bool? Finished { get; }

        /// <summary>Ticks, only when the chunk stores a nonnegative long.</summary>
        public long? InhabitedTime { get; }

        private ChunkMetadata(int version, string? status, bool? finished, long? inhabitedTime)
        {
            DataVersion = version;
            Status = status;
            Finished = finished;
            InhabitedTime = inhabitedTime;
        }

        /// <summary>Read the root compound of a terrain chunk, including legacy Level.</summary>
        public static ChunkMetadata Read(TagCompound data)
        {
            int version = data.Get("DataVersion") is TagInt stamp ? stamp.Value : 0;
            bool legacy = version >= ChunkBlocks.LegacyMinDataVersion && version <= ChunkBlocks.LegacyMaxDataVersion;
            if (!legacy && !MinecraftCompatibility.CanEditTerrain(version))
                return new ChunkMetadata(version, null, null, null);
            var holder = legacy ? data.Get("Level") as TagCompound : data;
            if (holder == null)
                return new ChunkMetadata(version, null, null, null);
            string? status = StatusOf(holder, version);
            bool? finished = null;
            if (FinishedAt(status, version))
                finished = true;
            else if (status != null && KnownUnfinished(status, version))
                finished = false;
            long? inhabited = holder.Get("InhabitedTime") is TagLong ticks && ticks.Value >= 0
                ? ticks.Value : null;
            return new ChunkMetadata(version, status, finished, inhabited);
        }

        internal static string? StatusOf(TagCompound holder, int version)
        {
            string key = version >= ChunkBlocks.BlockBiomesDataVersion ? "status" : "Status";
            return (holder.Get(key) as TagString)?.Value;
        }

        internal static bool FinishedAt(string? status, int version) =>
            version >= ChunkBlocks.LegacyMinDataVersion && version <= ChunkBlocks.LegacyMaxDataVersion
                ? ChunkBlocks.LegacyFinished(status, version)
                : ChunkBlocks.ChunkFinished(status);

        // Only a stage the game used on the way to full is positive evidence.
        private static bool KnownUnfinished(string status, int version)
        {
            string name = status.StartsWith("minecraft:", StringComparison.Ordinal)
                ? status.Substring("minecraft:".Length) : status;
            // ChunkStatusFix2 renamed the stages leading up to full.
            if (version < 1911)
                return name is "empty" or "structure_references" or "biomes" or "base"
                    or "carved" or "liquid_carved" or "decorated" or "lighted"
                    or "mobs_spawned" or "finalized";
            // RemapChunkStatusFix removed two stages, MergeTerrainChunkStatusFix
            // merged three, and MoveNoiseBiomesFix added noise_biomes.
            return name switch
            {
                "empty" or "structure_starts" or "structure_references"
                    or "biomes" or "features" or "light" or "spawn" => true,
                "liquid_carvers" or "heightmaps" => version < 3450,
                "initialize_light" => version >= 3450,
                "noise" or "surface" or "carvers" => version < 5013,
                "terrain" => version >= 5013,
                "noise_biomes" => version >= ChunkBlocks.BlockBiomesDataVersion,
                _ => false,
            };
        }
    }
}
