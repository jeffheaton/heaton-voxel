// Twin of world/nested.py. A child edit returns a replacement item stack.
// Only the outer inventory can stage a change to the world.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    public sealed class NestedInventory : StorageInventory
    {
        public readonly bool IsBundle;
        private readonly TagCompound _stack;
        private readonly string[] _path;
        private readonly string _key;

        private static string Component(TagCompound parts, string name)
        {
            string full = "minecraft:" + name;
            if (parts.ContainsKey(full) && parts.ContainsKey(name))
                throw new NbtException($"Duplicate component {full}.");
            return parts.ContainsKey(name) ? name : full;
        }

        private static TagCompound Compound(TagCompound owner, string key) => owner.Get(key) switch
        {
            null => new TagCompound(),
            TagCompound child => child,
            _ => throw new NbtException($"{key} must be a compound."),
        };

        private static bool Bundle(string name)
        {
            if (name.StartsWith("minecraft:", StringComparison.Ordinal)) name = name.Substring(10);
            return name == "bundle" || (!name.Contains(':') && name.EndsWith("_bundle", StringComparison.Ordinal));
        }

        private static TagCompound Template(Tag? value)
        {
            // ItemStackTemplate's string shorthand and the mixed-list wrapper.
            if (value is TagCompound { Count: 1 } wrapper && wrapper.ContainsKey("")) value = wrapper[""];
            if (value is TagString name) value = new TagCompound { ["id"] = name };
            if (value is not TagCompound item || item.ContainsKey("Slot") || !Occupied(item, 0, "Nested"))
                throw new NbtException("Invalid nested item stack.");
            return item;
        }

        private static int Index(TagCompound entry)
        {
            if (entry.Get("slot") is not TagInt { Value: >= 0 and <= 255 } index)
                throw new NbtException("A container component needs an integer slot from 0 to 255.");
            return index.Value;
        }

        public static bool CanOpen(TagCompound stack, int? dataVersion)
        {
            if (stack.Get("id") is not TagString id) return false;
            if (Bundle(id.Value) || ContainerInventory.CapacityFor(id.Value) != 0
                || VehicleInventory.CapacityFor(id.Value) != 0) return true;
            if (dataVersion < 3818)
                return (stack.Get("tag") as TagCompound)?.Get("BlockEntityTag") is TagCompound block
                    && block.ContainsKey("Items");
            return stack.Get("components") is TagCompound parts && parts.Keys.Any(key =>
                key is "container" or "container_loot" or "bundle_contents"
                    or "minecraft:container" or "minecraft:container_loot" or "minecraft:bundle_contents");
        }

        /// <summary>Use the data version of the inventory that holds the item.</summary>
        public static NestedInventory Read(TagCompound stack, int? dataVersion)
        {
            if (!CanOpen(stack, dataVersion)) throw new NbtException("This item has no supported inventory.");
            return new NestedInventory(stack, dataVersion);
        }

        private NestedInventory(TagCompound stack, int? dataVersion)
        {
            DataVersion = dataVersion;
            StorageId = Tag.AsString(stack["id"]);
            string root = LegacyCounts ? "tag" : "components";
            var parts = Compound(stack, root);
            int vehicle = VehicleInventory.CapacityFor(StorageId);
            IsBundle = Bundle(StorageId) || (!LegacyCounts && parts.ContainsKey(Component(parts, "bundle_contents")));
            Capacity = IsBundle ? 99 : vehicle != 0 ? vehicle : ContainerInventory.CapacityFor(StorageId);
            if (Capacity == 0) Capacity = 256;
            _stack = (TagCompound)Support.CopyTag(stack);
            _path = new[] { root };
            if (IsBundle)
                _key = LegacyCounts ? "Items" : Component(parts, "bundle_contents");
            else if (vehicle != 0)
            {
                _path = new[] { root, LegacyCounts ? "EntityTag" : Component(parts, "entity_data") };
                _key = "Items";
            }
            else if (LegacyCounts)
            {
                _path = new[] { root, "BlockEntityTag" };
                _key = Kind(StorageId) == "decorated_pot" ? "item" : "Items";
            }
            else _key = Component(parts, "container");
            var owner = Owner(stack);
            if (vehicle != 0 && !IsBundle && owner.ContainsKey("id") &&
                (owner["id"] is not TagString id || VehicleInventory.CapacityFor(id.Value) != vehicle))
                throw new NbtException("The vehicle item's entity data has a different cargo capacity.");
            if (owner.ContainsKey("LootTable") || (!LegacyCounts && parts.ContainsKey(Component(parts, "container_loot"))))
            {
                ReadOnlyReason = "Unopened loot. Generate the contents in Minecraft before editing.";
                return;
            }
            if (IsBundle)
            {
                if ((owner.Get(_key) ?? new TagList()) is not TagList items
                    || items.ElementType is not (TagId.Compound or TagId.End or TagId.String) || items.Count > Capacity)
                    throw new NbtException("Invalid bundle item list.");
                for (int i = 0; i < items.Count; i++)
                    Slots[i] = (TagCompound)Support.CopyTag(Template(items[i]));
            }
            else if (_key == "item")
                Add(Slots, _key, 0, owner.Get(_key));
            else if (_key == "Items")
            {
                var entries = Entries(owner, _key);
                for (int i = 0; i < Capacity; i++)
                    Add(Slots, _key, i, entries.GetValueOrDefault(i));
            }
            else
            {
                if ((owner.Get(_key) ?? new TagList()) is not TagList items
                    || items.ElementType is not (TagId.Compound or TagId.End) || items.Count > 256)
                    throw new NbtException("Invalid container component.");
                foreach (TagCompound entry in items)
                {
                    int index = Index(entry);
                    if (index < Capacity)
                        Slots[index] = (TagCompound)Support.CopyTag(Template(entry.Get("item")));
                }
            }
        }

        private NestedInventory(NestedInventory source)
        {
            CopyFrom(source);
            IsBundle = source.IsBundle;
            _stack = source._stack;
            _path = source._path;
            _key = source._key;
        }

        private TagCompound Owner(TagCompound stack, bool create = false)
        {
            var owner = stack;
            foreach (string key in _path)
            {
                if (create && !owner.ContainsKey(key)) owner[key] = new TagCompound();
                owner = Compound(owner, key);
            }
            return owner;
        }

        public NestedInventory Copy() => new(this);

        public override bool Accepts(int index, string itemId) =>
            !(IsBundle && Kind(itemId) == "shulker_box") && base.Accepts(index, itemId);

        // One common denominator for every legal stack size keeps the capacity
        // comparison exact, including stacks with custom limits like 3 or 7.
        private static readonly BigInteger Full = Enumerable.Range(1, 99).Aggregate(BigInteger.One,
            (n, i) => n / BigInteger.GreatestCommonDivisor(n, i) * i);

        private BigInteger Weight(Func<string, int> maxStackSize)
        {
            if (!IsBundle) throw new NbtException("This inventory is not a bundle.");
            BigInteger ItemWeight(TagCompound item, int depth)
            {
                if (depth > 64) throw new NbtException("Too many nested bundles.");
                string id = Tag.AsString(item["id"]);
                int count = (item.Get("count") ?? item.Get("Count")) is Tag raw ? Tag.AsInt(raw) : 1;
                var parts = Compound(item, LegacyCounts ? "tag" : "components");
                bool removed = !LegacyCounts && (parts.ContainsKey("!bundle_contents")
                    || parts.ContainsKey("!minecraft:bundle_contents"));
                if (!removed && (Bundle(id) || (!LegacyCounts && parts.ContainsKey(Component(parts, "bundle_contents")))))
                {
                    string key = LegacyCounts ? "Items" : Component(parts, "bundle_contents");
                    if ((parts.Get(key) ?? new TagList()) is not TagList children)
                        throw new NbtException("Invalid nested bundle.");
                    BigInteger total = Full / 16;
                    foreach (var child in children) total += ItemWeight(Template(child), depth + 1);
                    return total * count;
                }
                var bees = LegacyCounts ? Compound(parts, "BlockEntityTag").Get("Bees") : parts.Get(Component(parts, "bees"));
                if (bees is not (null or TagList)) throw new NbtException("Invalid bee list.");
                if (bees is TagList { Count: > 0 }) return Full * count;
                var size = LegacyCounts ? null : StackSizeOverride(item);
                int limit = size ?? maxStackSize(id.Contains(':') ? id : "minecraft:" + id);
                if (limit < 1 || limit > 99) throw new NbtException($"Unknown stack size for {id}.");
                return Full / limit * count;
            }

            BigInteger result = BigInteger.Zero;
            foreach (var item in Slots.Values) result += ItemWeight(item, 0);
            return result;
        }

        /// <summary>Fraction of a full bundle, using the caller's item registry.</summary>
        public double BundleWeight(Func<string, int> maxStackSize) => (double)Weight(maxStackSize) / (double)Full;

        /// <summary>Return a detached replacement for the parent stack. Bundle edits
        /// require a function mapping namespaced item IDs to their stack limits.</summary>
        public TagCompound WithContents(NestedInventory after, Func<string, int>? maxStackSize = null)
        {
            var current = Read(_stack, DataVersion);
            if (!EqualBytes(_stack, after._stack) || IsBundle != after.IsBundle)
                throw new NbtException("The nested inventories belong to different items.");
            var changed = current.CheckedChanges(this, after);
            var result = (TagCompound)Support.CopyTag(_stack);
            if (changed.Count == 0) return result;
            var owner = current.Owner(result, create: true);
            string key = current._key;
            if (!current.LegacyCounts)
            {
                var parts = (TagCompound)result["components"];
                string component = current._path.Length > 1 ? current._path[1] : key;
                string shortName = component.StartsWith("minecraft:", StringComparison.Ordinal) ? component.Substring(10) : component;
                parts.Remove("!" + shortName);
                parts.Remove("!minecraft:" + shortName);
            }
            if (current.IsBundle)
            {
                if (maxStackSize == null) throw new NbtException("Bundle edits require item stack sizes.");
                if (after.Weight(maxStackSize) > Full)
                    throw new NbtException("The bundle is too full. Remove items or reduce a quantity.");
                var list = new TagList(TagId.Compound);
                foreach (int index in after.Slots.Keys.OrderBy(i => i)) list.Add(Support.CopyTag(after.Slots[index]));
                owner[key] = list;
            }
            else if (key == "item")
            {
                if (after.Slots.TryGetValue(0, out var stack)) owner[key] = Support.CopyTag(stack);
                else owner.Remove(key);
            }
            else if (key == "Items")
            {
                if (!current.LegacyCounts && !owner.ContainsKey("id"))
                {
                    // Before BoatSplitFix all chest boats shared an entity id.
                    string name = current.StorageId.StartsWith("minecraft:", StringComparison.Ordinal)
                        ? current.StorageId.Substring(10) : current.StorageId;
                    if (current.DataVersion < 4067 && (name.EndsWith("_chest_boat", StringComparison.Ordinal)
                        || name.EndsWith("_chest_raft", StringComparison.Ordinal)))
                    {
                        owner["id"] = new TagString("minecraft:chest_boat");
                        if (!owner.ContainsKey("Type"))
                            owner["Type"] = new TagString(name.Substring(0, name.LastIndexOf("_chest_", StringComparison.Ordinal)));
                    }
                    else owner["id"] = new TagString(current.StorageId);
                }
                owner[key] = EditedEntries(owner, key, changed, after.Slots);
            }
            else
            {
                var list = new TagList(TagId.Compound);
                var seen = new HashSet<int>();
                foreach (TagCompound entry in owner.Get(key) as TagList ?? new TagList())
                {
                    int index = Index(entry);
                    if (!changed.Contains(index))
                    {
                        list.Add(entry);
                        continue;
                    }
                    if (!seen.Add(index)) throw new NbtException($"Container slot {index} occurs more than once.");
                    if (!after.Slots.TryGetValue(index, out var item)) continue;
                    entry["item"] = Support.CopyTag(item);
                    list.Add(entry);
                }
                foreach (int index in changed)
                {
                    if (seen.Contains(index) || !after.Slots.TryGetValue(index, out var item)) continue;
                    list.Add(new TagCompound { ["slot"] = new TagInt(index), ["item"] = Support.CopyTag(item) });
                }
                if (list.Count > 256) throw new NbtException("Too many entries in container component.");
                owner[key] = list;
            }
            Codec.Encode(result);
            return result;
        }
    }
}
