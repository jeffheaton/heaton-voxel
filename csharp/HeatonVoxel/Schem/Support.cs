// Twin of heaton_voxel/schem/support.py: shared plumbing for the schematic
// package — the format's varints, deep tag copies, entity translation, and
// identity handling.

using System;
using System.Collections.Generic;
using System.Linq;
using HeatonVoxel.Blocks;
using HeatonVoxel.Nbt;

namespace HeatonVoxel.Schem
{
    public static class Support
    {
        /// <summary>Blocks WorldEdit's "-a" mask treats as air: pasting with
        /// pasteAir=false skips these, so a schematic's empty space does not
        /// punch holes in terrain. It is the game's own air tag, the one set
        /// <see cref="ChunkBlocks.AirBlocks"/> keeps for the whole
        /// library.</summary>
        public static readonly IReadOnlyCollection<string> AirBlocks = ChunkBlocks.AirBlocks;

        /// <summary>Width/Height/Length are unsigned shorts in the format.</summary>
        internal const int MaxEdge = 0xFFFF;

        // A schematic comes from anywhere, so the size one claims is held
        // against what is in the file before memory is set aside for it.

        /// <summary>The longest array .NET makes: the most NBT a file may
        /// unpack to unless its caller says otherwise, and the most cells a
        /// schematic can have here.</summary>
        internal const int MaxArray = 0x7FFFFFC7;

        /// <summary>Cells of a box with no block in the file.</summary>
        internal const long MaxLeftOut = 1L << 28;

        /// <summary>Refuse a box of more cells than the caller's
        /// <paramref name="maxCells"/> or, where the caller gave none, one
        /// that leaves out more than 2**28 beyond the <paramref
        /// name="held"/> cells the file has a block for. A structure's
        /// missing blocks and the space between a litematic's regions cost
        /// the file nothing, so without a ceiling a hundred bytes could ask
        /// for any amount.</summary>
        public static void CheckCells(long cells, long held, long? maxCells, string path)
        {
            if (maxCells is long most)
            {
                if (cells > most)
                    throw new NbtException(
                        $"'{path}' is a box of {cells} cells, and at most {most} are "
                        + "allowed");
            }
            else if (cells - held > MaxLeftOut)
            {
                throw new NbtException(
                    $"'{path}' is a box of {cells} cells and holds blocks for {held} of "
                    + $"them, and at most {MaxLeftOut} may be left out");
            }
        }

        /// <summary>Decode the .schem format's LEB128-style varints: 7 data
        /// bits per byte, low group first, high bit means continue, at most
        /// 5 bytes per value.</summary>
        public static int[] ReadVarints(ReadOnlySpan<sbyte> raw, int expected, string what)
        {
            // An entry takes one to five bytes, so a box the array has nothing
            // like the blocks for is told by its length, before anything is
            // set aside for it.
            if (raw.Length < expected || raw.Length > 5L * expected)
                throw new NbtException(
                    $"{what}: {expected} entries cannot take {raw.Length} bytes");
            var values = new List<int>(expected);
            uint value = 0;
            int shift = 0;
            for (int position = 0; position < raw.Length; position++)
            {
                int b = raw[position] & 0xFF;
                value |= (uint)(b & 0x7F) << shift;
                if ((b & 0x80) != 0)
                {
                    shift += 7;
                    if (shift > 31)
                        throw new NbtException(
                            $"{what}: varint longer than 5 bytes at byte {position}");
                }
                else
                {
                    values.Add((int)value);
                    value = 0;
                    shift = 0;
                }
            }
            if (shift != 0)
                throw new NbtException($"{what}: truncated varint at end of array");
            if (values.Count != expected)
                throw new NbtException(
                    $"{what}: holds {values.Count} entries, expected {expected}");
            return values.ToArray();
        }

        public static sbyte[] WriteVarints(IEnumerable<int> values)
        {
            var output = new List<sbyte>();
            foreach (int item in values)
            {
                uint value = (uint)item;
                while (true)
                {
                    byte b = (byte)(value & 0x7F);
                    value >>= 7;
                    if (value != 0)
                        output.Add(unchecked((sbyte)(b | 0x80)));
                    else
                    {
                        output.Add(unchecked((sbyte)b));
                        break;
                    }
                }
            }
            return output.ToArray();
        }

        /// <summary>Encode 0..65535 into NBT's signed short, as the spec
        /// requires.</summary>
        internal static TagShort UnsignedShort(int value, string name)
        {
            if (value < 0 || value > MaxEdge)
                throw new NbtException(
                    $"{name} {value} does not fit the format's unsigned short");
            return new TagShort((short)(value > 0x7FFF ? value - 0x10000 : value));
        }

        /// <summary>Deep-copy a tag tree. Lists must keep their declared
        /// ElementType and arrays their own storage. Unlike Python's
        /// scalars, C# scalar tags can also be edited in place.</summary>
        public static Tag CopyTag(Tag tag)
        {
            switch (tag)
            {
                case TagCompound compound:
                    {
                        var copy = new TagCompound();
                        foreach (var pair in compound)
                            copy[pair.Key] = CopyTag(pair.Value);
                        return copy;
                    }
                case TagList list:
                    {
                        var copy = new TagList(list.ElementType);
                        foreach (var item in list)
                            copy.Add(CopyTag(item));
                        return copy;
                    }
                case TagByteArray bytes:
                    return new TagByteArray((sbyte[])bytes.Values.Clone());
                case TagIntArray ints:
                    return new TagIntArray((int[])ints.Values.Clone());
                case TagLongArray longs:
                    return new TagLongArray((long[])longs.Values.Clone());
                case TagByte b: return new TagByte(b.Value);
                case TagShort s: return new TagShort(s.Value);
                case TagInt i: return new TagInt(i.Value);
                case TagLong l: return new TagLong(l.Value);
                case TagFloat f: return new TagFloat(f.Value) { RawBits = f.RawBits?.ToArray() };
                case TagDouble d: return new TagDouble(d.Value) { RawBits = d.RawBits?.ToArray() };
                case TagString text:
                    return new TagString(text.Value) { RawBytes = text.RawBytes?.ToArray() };
                default:
                    throw new NbtException($"Cannot copy tag type {tag.Id}.");
            }
        }

        /// <summary>An entity destination must be a list of compounds.
        /// Empty lists sometimes carry the End type until filled.</summary>
        internal static TagList? EntityList(Tag? stored)
        {
            if (stored is not TagList list || list.Any(t => t is not TagCompound)
                || (list.Count == 0 && list.ElementType != TagId.End && list.ElementType != TagId.Compound))
                return null;
            return list;
        }

        /// <summary>An entity and its riders, the places where UUID defines
        /// an identity. Other compounds (notably leash.UUID) refer to one.</summary>
        internal static IEnumerable<TagCompound> EntityTree(TagCompound tag)
        {
            yield return tag;
            if (tag.Get("Passengers") is TagList passengers)
                foreach (var item in passengers)
                    if (item is TagCompound passenger)
                        foreach (var member in EntityTree(passenger))
                            yield return member;
        }

        /// <summary>Only remap identities whose owners are really being pasted.</summary>
        internal static Dictionary<string, int[]> EntityMapping(IEnumerable<TagCompound> entities)
        {
            var mapping = new Dictionary<string, int[]>(StringComparer.Ordinal);
            foreach (var entity in entities.SelectMany(EntityTree))
            {
                if (entity.Get("UUID") is TagIntArray stored && stored.Values.Length == 4)
                {
                    string key = UuidKey(stored.Values);
                    if (!mapping.ContainsKey(key))
                        mapping[key] = Tag.FreshUuid().Values;
                }
            }
            return mapping;
        }

        /// <summary>Translate a detached tree. A move keeps identities;
        /// a paste remaps.</summary>
        internal static TagCompound PlacedEntity(TagCompound entity, int dx, int dy, int dz,
                                                 Dictionary<string, int[]>? mapping = null)
        {
            var copy = (TagCompound)CopyTag(entity);
            ShiftEntity(copy, dx, dy, dz);
            if (mapping != null)
            {
                RemapUuids(copy, mapping);
                foreach (var member in EntityTree(copy))
                    if (!member.ContainsKey("UUID"))
                        member["UUID"] = Tag.FreshUuid();
            }
            return copy;
        }

        internal static string UuidKey(int[] words) =>
            string.Join(",", words.Select(word => word.ToString(
                System.Globalization.CultureInfo.InvariantCulture)));

        /// <summary>Replace any four-int array matching a remapped UUID, in
        /// place. Applied to EVERY int-array of that shape, not just UUID
        /// keys, so references between pasted entities — a leash, a vehicle,
        /// an owner — keep pointing at each other after both ends get fresh
        /// identities. A coincidental match against an unrelated 128-bit
        /// value is not a realistic concern.</summary>
        internal static void RemapUuids(Tag tag, Dictionary<string, int[]> mapping)
        {
            if (tag is TagCompound compound)
            {
                foreach (string key in compound.Keys.ToList())
                {
                    var value = compound[key];
                    if (value is TagIntArray array && array.Values.Length == 4)
                    {
                        if (mapping.TryGetValue(UuidKey(array.Values),
                                                out var replacement))
                            compound[key] = new TagIntArray((int[])replacement.Clone());
                    }
                    else
                    {
                        RemapUuids(value, mapping);
                    }
                }
            }
            else if (tag is TagList list)
            {
                for (int i = 0; i < list.Count; i++)
                {
                    if (list[i] is TagIntArray array && array.Values.Length == 4
                        && mapping.TryGetValue(UuidKey(array.Values), out var replacement))
                        list[i] = new TagIntArray((int[])replacement.Clone());
                    else
                        RemapUuids(list[i], mapping);
                }
            }
        }

        /// <summary>Translate an entity compound, in place.
        ///
        /// Pos always moves. The other stored absolute positions rewritten
        /// here are the ones current entities actually carry: the block_pos a
        /// painting, item frame or leash knot hangs on (TileX/Y/Z in chunks
        /// saved before the rename), a leashed mob's leash {X, Y, Z}, a
        /// sleeping_pos, and the same again for every passenger. Anything
        /// more exotic (villager brain memories, patrol targets) is copied
        /// verbatim. For exact Pos edits, fields explicitly edited win and
        /// anchors follow the change in cell across fractional moves.</summary>
        internal static void ShiftEntity(TagCompound tag, double dx, double dy, double dz,
                                         TagCompound? before = null,
                                         (int X, int Y, int Z)? cells = null)
        {
            bool Moves(string key) =>
                before == null || (before.Get(key) is Tag old &&
                    Codec.Encode(new TagCompound { [key] = old }).AsSpan().SequenceEqual(
                        Codec.Encode(new TagCompound { [key] = tag[key] })));

            static int Shifted(long value, int delta)
            {
                if (value < int.MinValue - (long)delta || value > int.MaxValue - (long)delta)
                    throw new NbtException("Invalid or out-of-range entity attachment coordinate.");
                return (int)(value + delta);
            }

            if (tag.Get("Pos") is TagList pos && pos.Count == 3 && Moves("Pos"))
            {
                pos[0] = new TagDouble(Tag.AsDouble(pos[0]) + dx);
                pos[1] = new TagDouble(Tag.AsDouble(pos[1]) + dy);
                pos[2] = new TagDouble(Tag.AsDouble(pos[2]) + dz);
            }
            var (x, y, z) = cells ?? ((int)dx, (int)dy, (int)dz);
            foreach (string key in new[] { "block_pos", "sleeping_pos" })
            {
                if (tag.Get(key) is TagIntArray block && block.Values.Length == 3 && Moves(key))
                    tag[key] = new TagIntArray(new[]
                    {
                        Shifted(block.Values[0], x), Shifted(block.Values[1], y),
                        Shifted(block.Values[2], z),
                    });
            }
            foreach (var (name, change) in new[] { ("TileX", x), ("TileY", y), ("TileZ", z) })
            {
                if (tag.ContainsKey(name) && Moves(name))
                    tag[name] = new TagInt(Shifted(Tag.AsLong(tag[name]), change));
            }
            foreach (string key in new[] { "leash", "Leash" })
            {
                if (tag.Get(key) is TagCompound leash && leash.ContainsKey("X")
                    && leash.ContainsKey("Y") && leash.ContainsKey("Z") && Moves(key))
                {
                    leash["X"] = new TagInt(Shifted(Tag.AsLong(leash["X"]), x));
                    leash["Y"] = new TagInt(Shifted(Tag.AsLong(leash["Y"]), y));
                    leash["Z"] = new TagInt(Shifted(Tag.AsLong(leash["Z"]), z));
                }
            }
            if (tag.Get("Passengers") is TagList passengers)
            {
                var previous = before?.Get("Passengers") as TagList;
                for (int i = 0; i < passengers.Count; i++)
                {
                    if (passengers[i] is TagCompound passenger)
                        ShiftEntity(passenger, dx, dy, dz, previous?[i] as TagCompound, cells);
                }
            }
        }
    }
}
