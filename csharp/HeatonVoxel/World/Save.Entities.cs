// Twin of world/entities.py. Always find an entity again in its source
// chunk: starting an undo record or releasing a chunk can invalidate the
// caller's tag, even before anyone else edits it.

using System;
using System.Collections.Generic;
using System.Linq;
using HeatonVoxel.Blocks;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    public sealed partial class MinecraftSave
    {
        private static (int X, int Y, int Z) EntityCell(TagCompound tag)
        {
            if (tag.Get("Pos") is not TagList pos || pos.Count != 3
                || !pos.All(t => t is TagDouble d && d.Value >= int.MinValue
                                 && d.Value < 2147483648.0))
                throw new NbtException(
                    "Entity Pos must be three finite doubles in block coordinate range.");
            return ((int)Math.Floor(Tag.AsDouble(pos[0])), (int)Math.Floor(Tag.AsDouble(pos[1])),
                    (int)Math.Floor(Tag.AsDouble(pos[2])));
        }

        private static string? EntityUuid(TagCompound tag) =>
            tag.Get("UUID") is TagIntArray id ? Support.UuidKey(id.Values) : null;

        /// <summary>Check structural fields. A raw edit can change any
        /// other data, but cannot change the identities of a vehicle or
        /// its passengers.</summary>
        private static void CheckEntity(TagCompound root, TagCompound? before = null)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var tag in Support.EntityTree(root))
            {
                if (tag.Get("id") is not TagString id || id.Value.Length == 0)
                    throw new NbtException("An entity needs a nonempty string id.");
                EntityCell(tag);
                if (tag.ContainsKey("UUID"))
                {
                    if (tag["UUID"] is not TagIntArray uuid || uuid.Values.Length != 4)
                        throw new NbtException("Entity UUID must be an array of four ints.");
                    if (!seen.Add(Support.UuidKey(uuid.Values)))
                        throw new NbtException("An entity and its passengers have a duplicate UUID.");
                }
                if (tag.ContainsKey("Passengers") && (tag["Passengers"] is not TagList riders
                    || riders.Any(t => t is not TagCompound)))
                    throw new NbtException("Passengers must be a list of entity compounds.");
            }
            static (string, string?, int) Identity(TagCompound entity) =>
                (Tag.AsString(entity["id"]), EntityUuid(entity),
                 (entity.Get("Passengers") as TagList)?.Count ?? 0);
            if (before != null && !Support.EntityTree(before).Select(Identity)
                .SequenceEqual(Support.EntityTree(root).Select(Identity)))
                throw new NbtException("An edit must keep each entity's id, UUID and passengers.");
        }

        private static (int X, int Y, int Z) EntityDelta(
            (int X, int Y, int Z) at, (int X, int Y, int Z) origin)
        {
            try
            {
                checked { return (at.X - origin.X, at.Y - origin.Y, at.Z - origin.Z); }
            }
            catch (OverflowException)
            {
                throw new NbtException("Entity translation exceeds block coordinate range.");
            }
        }

        private static ChunkBlocks EntityGround(Dimension dim, int cx, int cz)
        {
            var terrain = dim.WritableBlocks(cx, cz);
            if (terrain == null)
                throw new NbtException($"Nothing is generated at chunk ({cx}, {cz}).");
            if (!terrain.Finished)
                throw new NbtException($"Terrain at chunk ({cx}, {cz}) is unfinished.");
            return terrain;
        }

        private static TagList? EntityStorage(Dimension dim, int cx, int cz, int? stamp = null)
        {
            var chunk = dim.EntityChunk(cx, cz, create: stamp.HasValue, dataVersion: stamp);
            Tag? stored;
            if (chunk == null)
            {
                // Before 1.17 the read-only terrain chunk may hold the list itself.
                stored = dim.Blocks(cx, cz)?.LegacyEntities;
                if (stored == null) return null;
            }
            else if (chunk.Data == null)
                throw new NbtException(
                    $"Unreadable entity storage at chunk ({cx}, {cz}): {chunk.ParseError}");
            else
                stored = chunk.Data.Get("Entities");
            return Support.EntityList(stored)
                ?? throw new NbtException($"Invalid Entities list at chunk ({cx}, {cz}).");
        }

        private static (TagList Stored, int Index) LocateEntity(
            Dimension dim, TagCompound before, bool writing)
        {
            if (writing) dim.RefuseReadOnly("edit entities in");
            CheckEntity(before);
            var (x, _, z) = EntityCell(before);
            int cx = x >> 4, cz = z >> 4;
            if (writing)
            {
                EntityGround(dim, cx, cz);
                MinecraftCompatibility.CheckChunk(dim.EntityChunk(cx, cz), $"Entity chunk ({cx}, {cz})");
            }
            var stored = EntityStorage(dim, cx, cz);
            var expected = Codec.Encode(before);
            int index = -1;
            if (stored != null)
            {
                string? uuid = EntityUuid(before);
                for (int i = 0; i < stored.Count; i++)
                {
                    var entry = (TagCompound)stored[i];
                    if (EntityUuid(entry) != uuid || (uuid == null &&
                        !Codec.Encode(entry).AsSpan().SequenceEqual(expected)))
                        continue;
                    if (index >= 0)
                        throw new NbtException("The entity selection is ambiguous in this chunk.");
                    index = i;
                }
            }
            if (stored == null || index < 0)
                throw new NbtException("The entity is no longer where it was read.");
            if (!Codec.Encode((TagCompound)stored[index]).AsSpan().SequenceEqual(expected))
                throw new NbtException("The entity has changed since it was read.");
            return (stored, index);
        }

        /// <summary>Snapshot an entity from EntitiesIn at world coordinates.
        /// Refuse a stale or ambiguous selection. Read-only worlds allow this.</summary>
        public TagCompound CopyEntity(TagCompound before, string? dimension = null)
        {
            LocateEntity(Dimension(dimension), before, writing: false);
            return (TagCompound)Support.CopyTag(before);
        }

        /// <summary>Clone a snapshot into block at, preserving sub-block offsets.
        /// The root and riders get fresh UUIDs. Only internal links are remapped.
        /// Return a detached copy of the new entity.</summary>
        public TagCompound PasteEntity(TagCompound snapshot, (int X, int Y, int Z) at,
                                       string? dimension = null)
        {
            var dim = Dimension(dimension);
            dim.RefuseReadOnly("paste an entity in");
            CheckEntity(snapshot);
            var (dx, dy, dz) = EntityDelta(at, EntityCell(snapshot));
            var clone = Support.PlacedEntity(snapshot, dx, dy, dz,
                                             Support.EntityMapping(new[] { snapshot }));
            return StoreEntity(dim, clone);
        }

        /// <summary>Move into block at, keeping identity, passengers and fractional
        /// position. Return a detached snapshot. Failure leaves the source intact.</summary>
        public TagCompound MoveEntity(TagCompound before, (int X, int Y, int Z) at,
                                      string? dimension = null)
        {
            var dim = Dimension(dimension);
            var source = LocateEntity(dim, before, writing: true);
            var (dx, dy, dz) = EntityDelta(at, EntityCell(before));
            return StoreEntity(dim, Support.PlacedEntity(before, dx, dy, dz), source);
        }

        /// <summary>Apply a complete edited tag and return its detached snapshot.
        /// Keep id and UUID. A Pos edit moves unchanged anchors and riders too.
        /// For a transformed schematic, pass the destination minimum as
        /// relativeTo to translate the entire local tree exactly once.</summary>
        public TagCompound UpdateEntity(TagCompound before, TagCompound after,
                                        string? dimension = null,
                                        (int X, int Y, int Z)? relativeTo = null)
        {
            var dim = Dimension(dimension);
            var source = LocateEntity(dim, before, writing: true);
            CheckEntity(after, before);
            if (relativeTo is { } offset)
                return StoreEntity(dim, Support.PlacedEntity(after, offset.X, offset.Y, offset.Z), source);
            var edited = (TagCompound)Support.CopyTag(after);
            var to = (TagList)after["Pos"];
            var from = (TagList)before["Pos"];
            double Delta(int i) => Tag.AsDouble(to[i]) - Tag.AsDouble(from[i]);
            if (Delta(0) != 0 || Delta(1) != 0 || Delta(2) != 0)
                Support.ShiftEntity(edited, Delta(0), Delta(1), Delta(2), before,
                                    EntityDelta(EntityCell(after), EntityCell(before)));
            return StoreEntity(dim, edited, source);
        }

        /// <summary>Remove only the entity matching this snapshot, with its riders.</summary>
        public void DeleteEntity(TagCompound before, string? dimension = null)
        {
            var (stored, index) = LocateEntity(Dimension(dimension), before, writing: true);
            stored.Items.RemoveAt(index);
        }

        /// <summary>Validate before modifying either list. An in-chunk edit
        /// retains its slot. A cross-chunk move leaves terrain untouched.</summary>
        private TagCompound StoreEntity(Dimension dim, TagCompound entity,
                                        (TagList Stored, int Index)? source = null)
        {
            CheckEntity(entity);
            Codec.Encode(entity); // reject unserializable edits before creating storage
            var (x, y, z) = EntityCell(entity);
            int cx = x >> 4, cz = z >> 4;
            var terrain = EntityGround(dim, cx, cz);
            if (y < terrain.MinY || y > terrain.MaxY)
                throw new NbtException($"Entity y {y} is outside the chunk's height range.");
            int stamp = LevelData().Get("DataVersion") is Tag version
                ? Tag.AsInt(version) : terrain.DataVersion;
            var target = EntityStorage(dim, cx, cz, stamp)!;
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var member in Support.EntityTree(entity))
                if (EntityUuid(member) is string uuid) ids.Add(uuid);
            for (int i = 0; i < target.Count; i++)
            {
                if (target == source?.Stored && i == source?.Index) continue;
                foreach (var member in Support.EntityTree((TagCompound)target[i]))
                    if (EntityUuid(member) is string uuid && ids.Contains(uuid))
                        throw new NbtException("Duplicate entity UUID in destination chunk.");
            }
            if (source is { } same && target == same.Stored)
                target[same.Index] = entity;
            else
            {
                target.Add(entity);
                if (source is { } old) old.Stored.Items.RemoveAt(old.Index);
            }
            return (TagCompound)Support.CopyTag(entity);
        }
    }
}
