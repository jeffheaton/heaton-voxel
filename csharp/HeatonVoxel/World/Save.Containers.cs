// Twin of world/containers.py. Keep only detached stacks and the identity
// of their owners across a history boundary. Resolve both halves afresh.
using System;
using System.Collections.Generic;
using System.Linq;
using HeatonVoxel.Blocks;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;
using Cell = System.ValueTuple<int, int, int>;

namespace HeatonVoxel.World
{
    public sealed partial class MinecraftSave
    {
        /// <summary>Read a block container, including both halves of a double chest.</summary>
        public ContainerInventory ContainerInventory(int x, int y, int z, string? dimension = null) =>
            World.ContainerInventory.Read(Dimension(dimension), (x, y, z));

        /// <summary>Stage an atomic edit. Both halves must still match the snapshot.</summary>
        public bool SetContainerInventory(ContainerInventory before, ContainerInventory after)
        {
            RefuseReadOnly("edit containers in");
            return before.Apply(Dimension(before.Dimension), after);
        }
    }

    /// <summary>Shared slot constraints for blocks, entities and nested items.</summary>
    public abstract class StorageInventory : ItemInventory
    {
        public string StorageId { get; protected set; } = "";
        public int Capacity { get; protected set; }
        public string? ReadOnlyReason { get; protected set; }
        public int[] DisabledSlots { get; protected set; } = Array.Empty<int>();

        protected static string Kind(string block)
        {
            string name = block.StartsWith("minecraft:", StringComparison.Ordinal) ? block.Substring(10) : block;
            if (name.Contains(':')) return "";
            if (name == "copper_chest" || name.EndsWith("_copper_chest", StringComparison.Ordinal))
                return "chest";
            if (name.EndsWith("_shulker_box", StringComparison.Ordinal)) return "shulker_box";
            if (name.EndsWith("_shelf", StringComparison.Ordinal)) return "shelf";
            return name == "soul_campfire" ? "campfire" : name;
        }

        /// <summary>Slot capacity before applying the item's own stack limit.</summary>
        public virtual int SlotLimit(int index)
        {
            if (index < 0 || index >= Capacity || DisabledSlots.Contains(index)) return 0;
            string kind = Kind(StorageId);
            if (kind is "campfire" or "chiseled_bookshelf" || (kind == "brewing_stand" && index < 3)) return 1;
            return 99;
        }

        /// <summary>Structural rules, without simulating recipes or fuel use.</summary>
        public virtual bool Accepts(int index, string itemId)
        {
            if (SlotLimit(index) == 0) return false;
            string item = itemId.StartsWith("minecraft:", StringComparison.Ordinal) ? itemId.Substring(10) : itemId;
            return Kind(StorageId) switch
            {
                "shulker_box" => Kind(item) != "shulker_box",
                "chiseled_bookshelf" => item is "book" or "writable_book" or "written_book" or "enchanted_book" or "knowledge_book",
                "campfire" => item is "potato" or "beef" or "chicken" or "cod" or "mutton" or "porkchop" or "rabbit" or "salmon" or "kelp",
                "brewing_stand" when index < 3 => item is "potion" or "splash_potion" or "lingering_potion" or "glass_bottle",
                _ => true,
            };
        }

        protected SortedSet<int> CheckedChanges(StorageInventory before, StorageInventory after)
        {
            if (ReadOnlyReason != null) throw new NbtException(ReadOnlyReason);
            foreach (var other in new[] { before, after })
                if (other.DataVersion != DataVersion || other.Capacity != Capacity || other.StorageId != StorageId)
                    throw new NbtException("The inventory does not match this container.");
            var changed = Changes("Items", slot => slot >= 0 && slot < Capacity,
                before.Slots, Slots, after.Slots);
            foreach (int slot in changed)
            {
                if (!after.Slots.TryGetValue(slot, out var item)) continue;
                long count = (item.Get("count") ?? item.Get("Count")) is Tag value ? Tag.AsLong(value) : 1;
                if (!Accepts(slot, Tag.AsString(item["id"])) || count > SlotLimit(slot))
                    throw new NbtException($"Invalid item or quantity in {StorageId} slot {slot + 1}.");
            }
            return changed;
        }

        protected void CopyFrom(StorageInventory source)
        {
            DataVersion = source.DataVersion;
            StorageId = source.StorageId;
            Capacity = source.Capacity;
            ReadOnlyReason = source.ReadOnlyReason;
            DisabledSlots = source.DisabledSlots.ToArray();
            foreach (var pair in source.Slots)
                Slots[pair.Key] = (TagCompound)Support.CopyTag(pair.Value);
        }
    }

    /// <summary>Sparse slots, numbered from zero. A double chest has two
    /// positions in slot order. Edit a copy and pass both snapshots to
    /// <see cref="MinecraftSave.SetContainerInventory"/>.</summary>
    public sealed class ContainerInventory : StorageInventory
    {
        public readonly string Dimension;
        public readonly (int X, int Y, int Z)[] Positions;
        public string BlockName => StorageId;
        private readonly (BlockState State, int Version, byte[]? Bytes)[] _identity;

        /// <summary>Slots per block. Zero for an unsupported block.</summary>
        public static int CapacityFor(string blockName) => Kind(blockName) switch
        {
            "chest" or "trapped_chest" or "barrel" or "shulker_box" => 27,
            "dispenser" or "dropper" or "crafter" => 9,
            "hopper" or "brewing_stand" => 5,
            "furnace" or "blast_furnace" or "smoker" or "shelf" => 3,
            "chiseled_bookshelf" => 6,
            "campfire" => 4,
            "decorated_pot" => 1,
            _ => 0,
        };

        // A live part exists only during a read or write.
        private sealed class Part
        {
            public readonly (int X, int Y, int Z) At;
            public readonly ChunkBlocks Blocks;
            public readonly TagCompound Data;
            public readonly BlockState State;
            public readonly TagCompound? Tag;

            public Part(Dimension dim, Cell at, bool writing)
            {
                At = at;
                var (x, y, z) = at;
                int cx = x >> 4, cz = z >> 4;
                Blocks = (writing ? dim.WritableBlocks(cx, cz) : dim.Blocks(cx, cz))
                    ?? throw new NbtException($"No chunk for the container at {at}.");
                State = Blocks.Get(x & 15, y, z & 15).Canonical();
                string kind = Kind(State.Name);
                if (CapacityFor(State.Name) == 0)
                    throw new NbtException($"{State.Name} at {at} has no supported block inventory.");
                var root = dim.Chunk(cx, cz)!.Data!;
                Data = Blocks.Legacy ? (TagCompound)root["Level"] : root;
                var stored = Data.Get(Blocks.Legacy ? "TileEntities" : "block_entities") ?? new TagList();
                if (stored is not TagList entries || entries.ElementType is not (TagId.End or TagId.Compound))
                    throw new NbtException($"Invalid block entity list at {at}.");
                foreach (var entry in entries)
                {
                    if (entry is not TagCompound tag || tag.Get("x") is not Tag tx
                        || tag.Get("y") is not Tag ty || tag.Get("z") is not Tag tz)
                        throw new NbtException($"Invalid block entity coordinates in chunk ({cx}, {cz}).");
                    if ((Nbt.Tag.AsLong(tx), Nbt.Tag.AsLong(ty), Nbt.Tag.AsLong(tz)) != (x, y, z)) continue;
                    if (Tag != null) throw new NbtException($"Duplicate block entities at {at}.");
                    if (tag.Get("id") is not TagString id || (id.Value != kind && id.Value != "minecraft:" + kind))
                        throw new NbtException($"Block entity at {at} does not match {State.Name}.");
                    Tag = tag;
                }
            }
        }

        private static Part[] Parts(Dimension dim, Cell at, bool writing)
        {
            var part = new Part(dim, at, writing);
            var props = part.State.Properties;
            string side = props.Get("type") ?? "single";
            if (Kind(part.State.Name) is not ("chest" or "trapped_chest") || side == "single")
                return new[] { part };
            string facing = props.Get("facing") ?? "north";
            var (dx, dz) = facing switch
            {
                "north" => (1, 0),
                "east" => (0, 1),
                "south" => (-1, 0),
                "west" => (0, -1),
                _ => throw new NbtException($"Invalid chest facing at {at}."),
            };
            if (side is not ("left" or "right")) throw new NbtException($"Invalid chest type at {at}.");
            var (x, y, z) = at;
            // ChestBlock.getBlockType gives RIGHT the first 27 slots.
            int step = side == "left" ? 1 : -1;
            var other = new Part(dim, (x + dx * step, y, z + dz * step), writing);
            if (other.State.Name != part.State.Name || other.State.Properties.Get("facing") != facing
                || other.State.Properties.Get("type") != (side == "left" ? "right" : "left"))
                throw new NbtException($"The double chest at {at} has no matching other half.");
            return side == "right" ? new[] { part, other } : new[] { other, part };
        }

        internal static ContainerInventory Read(Dimension dim, Cell at) => new(dim, Parts(dim, at, false));

        private ContainerInventory(Dimension dim, Part[] parts)
        {
            DataVersion = parts.Min(p => p.Blocks.DataVersion);
            Dimension = dim.Name;
            Positions = parts.Select(p => p.At).ToArray();
            StorageId = parts[0].State.Name;
            string kind = Kind(BlockName);
            int size = CapacityFor(BlockName);
            Capacity = size * parts.Length;
            ReadOnlyReason = dim.ReadOnly;
            _identity = parts.Select(p => (p.State, p.Blocks.DataVersion,
                p.Tag == null ? null : Codec.Encode(p.Tag))).ToArray();
            for (int i = 0; i < parts.Length; i++)
            {
                var part = parts[i];
                if (MinecraftCompatibility.IsNewer(part.Blocks.DataVersion))
                    ReadOnlyReason = MinecraftCompatibility.NewerReason(part.Blocks.DataVersion);
                else if (part.Blocks.Legacy || !part.Blocks.Finished)
                    ReadOnlyReason = "Containers in older or unfinished chunks are read-only.";
                if (LegacyCounts != (part.Blocks.DataVersion < 3818))
                    ReadOnlyReason = "Open both halves in Minecraft to upgrade their item formats.";
                if (part.Tag is not TagCompound tag) continue;
                if (tag.Get("LootTable") is Tag loot)
                {
                    ReadOnlyReason = $"Unopened loot ({Snbt.ToSnbt(loot)}). Open it in Minecraft first to generate its items.";
                    // Minecraft does not load stored stacks while loot is pending.
                    continue;
                }
                if (kind == "crafter" && tag.ContainsKey("disabled_slots"))
                {
                    if (tag["disabled_slots"] is not TagIntArray disabled || disabled.Values.Any(n => n < 0 || n >= 9))
                        throw new NbtException("Invalid crafter disabled_slots.");
                    DisabledSlots = disabled.Values.ToArray();
                }
                if (kind == "decorated_pot")
                    Add(Slots, "item", 0, tag.Get("item"));
                else
                {
                    var stacks = Entries(tag, "Items");
                    for (int index = 0; index < size; index++)
                        Add(Slots, "Items", i * size + index, stacks.GetValueOrDefault(index));
                }
            }
        }

        private ContainerInventory(ContainerInventory source)
        {
            CopyFrom(source);
            Dimension = source.Dimension;
            Positions = source.Positions.ToArray();
            _identity = source._identity;
        }

        public ContainerInventory Copy() => new(this);

        private bool Matches(ContainerInventory other)
        {
            if (Dimension != other.Dimension || BlockName != other.BlockName
                || !Positions.SequenceEqual(other.Positions) || Capacity != other.Capacity
                || DataVersion != other.DataVersion || _identity.Length != other._identity.Length) return false;
            for (int i = 0; i < _identity.Length; i++)
            {
                var a = _identity[i];
                var b = other._identity[i];
                if (!a.State.Equals(b.State) || a.Version != b.Version
                    || !a.Bytes.AsSpan().SequenceEqual(b.Bytes)) return false;
            }
            return true;
        }

        private static void FurnaceInput(TagCompound tag, string kind, int version, TagCompound? item)
        {
            static TagCompound Recipe(TagCompound stack)
            {
                var recipe = new TagCompound();
                foreach (var pair in stack)
                    if (pair.Key is not ("Slot" or "Count" or "count")) recipe[pair.Key] = pair.Value;
                return recipe;
            }

            string spent = version < 4181 ? "CookTime" : "cooking_time_spent";
            string total = version < 4181 ? "CookTimeTotal" : "cooking_total_time";
            // A change in quantity keeps the recipe's existing progress.
            if (item != null && Entries(tag, "Items").TryGetValue(0, out var old)
                && EqualBytes(Recipe(old), Recipe(item))
                && tag.Get(total) is TagByte or TagShort or TagInt or TagLong && Tag.AsLong(tag[total]) > 0)
                return;
            // 26.2 writes shorts, 26.3 writes ints and scales time by fuel speed.
            bool scaled = version >= 5023;
            Tag Number(int value) => scaled ? new TagInt(value) : new TagShort((short)value);
            tag[spent] = Number(0);
            if (item == null) return;
            int ticks = scaled || kind == "furnace" ? 200 : 100;
            if (scaled && tag.Get("speed_multiplier") is Tag multiplier)
            {
                double speed = Tag.AsDouble(multiplier);
                if (double.IsNaN(speed) || double.IsInfinity(speed))
                    throw new NbtException("Invalid furnace speed_multiplier.");
                if (speed > 0)
                {
                    if (200 / speed > int.MaxValue) throw new NbtException("Invalid furnace cooking time.");
                    ticks = (int)Math.Ceiling(200 / speed);
                }
            }
            tag[total] = Number(ticks);
        }

        private static TagCompound Plan(Part part, string kind, SortedSet<int> changed,
            Dictionary<int, TagCompound> slots)
        {
            var (x, y, z) = part.At;
            var tag = new TagCompound();
            if (part.Tag != null)
            {
                foreach (var pair in part.Tag) tag[pair.Key] = pair.Value;
            }
            else
            {
                tag["id"] = new TagString("minecraft:" + kind);
                tag["x"] = new TagInt(x);
                tag["y"] = new TagInt(y);
                tag["z"] = new TagInt(z);
            }
            if (kind is "furnace" or "smoker" or "blast_furnace" && changed.Contains(0))
                FurnaceInput(tag, kind, part.Blocks.DataVersion, slots.GetValueOrDefault(0));
            if (kind == "decorated_pot")
            {
                if (slots.TryGetValue(0, out var item)) tag["item"] = Support.CopyTag(item);
                else tag.Remove("item");
            }
            else tag["Items"] = EditedEntries(tag, "Items", changed, slots);
            if (kind == "campfire")
            {
                // All vanilla campfire recipes take 600 ticks. Reset only changed food.
                foreach (string key in new[] { "CookingTimes", "CookingTotalTimes" })
                {
                    var old = tag.Get(key) ?? new TagIntArray(new int[4]);
                    if (old is not TagIntArray array || array.Values.Length != 4)
                        throw new NbtException($"Invalid campfire {key}.");
                    var times = array.Values.ToArray();
                    foreach (int index in changed)
                        times[index] = slots.ContainsKey(index) && key == "CookingTotalTimes" ? 600 : 0;
                    tag[key] = new TagIntArray(times);
                }
            }
            return tag;
        }

        private static void Store(Part part, TagCompound tag, Dictionary<int, TagCompound> slots)
        {
            string kind = Kind(part.State.Name);
            if (kind is "chiseled_bookshelf" or "brewing_stand")
            {
                var props = part.State.Properties;
                bool books = kind == "chiseled_bookshelf";
                for (int i = 0; i < (books ? 6 : 3); i++)
                    props[books ? $"slot_{i}_occupied" : $"has_bottle_{i}"] = slots.ContainsKey(i) ? "true" : "false";
                var state = new BlockState(part.State.Name, props);
                if (!state.Equals(part.State))
                {
                    var (x, y, z) = part.At;
                    part.Blocks.Set(x & 15, y, z & 15, state);
                }
            }
            var entries = part.Data.Get("block_entities") as TagList;
            if (part.Tag != null)
                entries![entries.Items.IndexOf(part.Tag)] = tag;
            else
            {
                if (entries == null || entries.Count == 0)
                    part.Data["block_entities"] = entries = new TagList(TagId.Compound);
                entries.Add(tag);
            }
        }

        internal bool Apply(Dimension dim, ContainerInventory after)
        {
            var parts = Parts(dim, Positions[0], true);
            var current = new ContainerInventory(dim, parts);
            if (current.ReadOnlyReason != null) throw new NbtException(current.ReadOnlyReason);
            if (!current.Matches(this) || !current.Matches(after))
                throw new NbtException("The container changed since it was read.");
            var changed = current.CheckedChanges(this, after);
            string kind = Kind(current.BlockName);
            var plans = new List<(Part Owner, TagCompound Tag, Dictionary<int, TagCompound> Slots)>();
            int size = CapacityFor(current.BlockName);
            for (int i = 0; i < parts.Length; i++)
            {
                int start = i * size;
                bool Owned(int slot) => slot >= start && slot < start + size;
                var edits = new SortedSet<int>(changed.Where(Owned).Select(k => k - start));
                if (edits.Count == 0) continue;
                var slots = after.Slots.Where(p => Owned(p.Key)).ToDictionary(p => p.Key - start, p => p.Value);
                var tag = Plan(parts[i], kind, edits, slots);
                if (!Codec.Encode(tag).AsSpan().SequenceEqual(current._identity[i].Bytes))
                    plans.Add((parts[i], tag, slots));
            }
            foreach (var plan in plans)
                Store(plan.Owner, plan.Tag, plan.Slots);
            return plans.Count != 0;
        }
    }
}
