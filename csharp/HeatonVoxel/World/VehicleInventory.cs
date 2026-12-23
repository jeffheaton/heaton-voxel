// Cargo is an edit to an existing entity. Its UUID, precise coordinates,
// riders and other fields stay with the original entity snapshot.
using System;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    public sealed partial class MinecraftSave
    {
        /// <summary>Read the cargo of a vehicle selected by EntitiesIn.</summary>
        public VehicleInventory VehicleInventory(TagCompound entity, string? dimension = null)
        {
            var dim = Dimension(dimension);
            LocateEntity(dim, entity, writing: false);
            return new VehicleInventory(dim, entity, EntityCell(entity));
        }

        /// <summary>Return the updated entity or null for no change.</summary>
        public TagCompound? SetVehicleInventory(VehicleInventory before, VehicleInventory after)
        {
            RefuseReadOnly("edit vehicle inventories in");
            var current = VehicleInventory(before.Original, before.Dimension);
            var edited = current.Edited(before, after);
            return edited == null ? null : UpdateEntity(before.Original, edited, before.Dimension);
        }
    }

    public abstract class EntityInventory : StorageInventory
    {
        public readonly string Dimension;
        public readonly (int X, int Y, int Z) Position;
        internal readonly TagCompound Original;
        public TagCompound Entity => (TagCompound)Support.CopyTag(Original);

        protected EntityInventory(Dimension dim, TagCompound entity, (int X, int Y, int Z) at)
        {
            Dimension = dim.Name;
            Position = at;
            int cx = at.X >> 4, cz = at.Z >> 4;
            var chunk = dim.EntityChunk(cx, cz);
            var terrain = dim.Blocks(cx, cz);
            DataVersion = chunk?.Data?.Get("DataVersion") switch
            {
                TagInt version => version.Value,
                null => terrain?.DataVersion,
                _ => throw new NbtException("Entity storage DataVersion must be an int."),
            };
            StorageId = Tag.AsString(entity["id"]);
            Original = (TagCompound)Support.CopyTag(entity);
            ReadOnlyReason = dim.ReadOnly;
            int newest = Math.Max(DataVersion ?? 0, terrain?.DataVersion ?? 0);
            if (MinecraftCompatibility.IsNewer(newest))
                ReadOnlyReason = MinecraftCompatibility.NewerReason(newest);
            else if (terrain == null || terrain.Legacy || !terrain.Finished)
                ReadOnlyReason = "This entity is in an older, missing or unfinished chunk.";
        }

        protected EntityInventory(EntityInventory source)
        {
            CopyFrom(source);
            Dimension = source.Dimension;
            Position = source.Position;
            Original = source.Original;
        }

        protected void CheckOwner(EntityInventory before, EntityInventory after)
        {
            if (before.Dimension != after.Dimension || !EqualBytes(Original, after.Original))
                throw new NbtException("The entity snapshots do not match.");
        }
    }

    public sealed class VehicleInventory : EntityInventory
    {
        public static int CapacityFor(string entityId)
        {
            string name = entityId.StartsWith("minecraft:", StringComparison.Ordinal) ? entityId.Substring(10) : entityId;
            if (name == "hopper_minecart") return 5;
            if (name is "chest_minecart" or "chest_boat" or "bamboo_chest_raft"
                || (!name.Contains(':') && name.EndsWith("_chest_boat", StringComparison.Ordinal))) return 27;
            return 0;
        }

        internal VehicleInventory(Dimension dim, TagCompound entity, (int X, int Y, int Z) at) : base(dim, entity, at)
        {
            Capacity = CapacityFor(StorageId);
            if (Capacity == 0) throw new NbtException($"{StorageId} has no cargo inventory.");
            if (entity.ContainsKey("LootTable"))
            {
                ReadOnlyReason = "Unopened loot. Open this vehicle in Minecraft to generate its items.";
                return;
            }
            var stacks = Entries(entity, "Items");
            for (int i = 0; i < Capacity; i++)
                if (stacks.TryGetValue(i, out var item)) Add(Slots, "Items", i, item);
        }

        private VehicleInventory(VehicleInventory source) : base(source) { }

        public VehicleInventory Copy() => new(this);

        internal TagCompound? Edited(VehicleInventory before, VehicleInventory after)
        {
            CheckOwner(before, after);
            var changed = CheckedChanges(before, after);
            if (changed.Count == 0) return null;
            var edited = Entity;
            edited["Items"] = EditedEntries(edited, "Items", changed, after.Slots);
            return EqualBytes(edited, before.Original) ? null : edited;
        }
    }
}
