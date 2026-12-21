// Twin of world/inventory.py. The player's carried items, equipment and
// ender chest are read together and written in one edit.

using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    /// <summary>Detached stacks kept in their owning player or chunk's item format.</summary>
    public abstract class ItemInventory
    {
        private static readonly Regex ItemId = new Regex(
            @"\A(?:[a-z0-9_.-]+:)?[a-z0-9_.-]+(?:/[a-z0-9_.-]+)*\z");

        public int? DataVersion;
        public readonly Dictionary<int, TagCompound> Slots = new();

        /// <summary>Whether stacks use Count bytes and tag instead of
        /// count and components.</summary>
        public bool LegacyCounts => DataVersion < 3818;

        /// <summary>A custom stack limit, null for the registry default or zero for an invalid limit.</summary>
        public static int? StackSizeOverride(TagCompound item)
        {
            if (item.Get("components") is not TagCompound parts) return null;
            if (parts.ContainsKey("!minecraft:max_stack_size") || parts.ContainsKey("!max_stack_size")) return 1;
            var size = parts.Get("minecraft:max_stack_size") ?? parts.Get("max_stack_size");
            if (size == null) return null;
            if (size is not (TagByte or TagShort or TagInt or TagLong)) return 0;
            long limit = Tag.AsLong(size);
            return limit is >= 1 and <= 99 ? (int)limit : 0;
        }

        private static int Slot(TagCompound entry, string field)
        {
            long slot = entry.Get("Slot") is Tag raw ? Tag.AsLong(raw) : 0;
            if (slot < -128 || slot > 255)
                throw new NbtException($"{field} Slot must fit a byte.");
            return (int)slot & 255; // Unsigned 150 is stored as -106b.
        }

        protected static bool Occupied(Tag value, int slot, string field)
        {
            if (value is not TagCompound stack)
                throw new NbtException($"{field} slot {slot} stack must be a compound.");
            if (stack.Count == 0 || stack.Get("id") is TagString { Value: "" or "air" or "minecraft:air" })
                return false;
            if (stack.Get("id") is not TagString)
                throw new NbtException($"{field} slot {slot} stack needs a string id.");
            var count = stack.Get("count") ?? stack.Get("Count");
            if (count is not (null or TagByte or TagInt))
                throw new NbtException($"{field} slot {slot} stack count must be a byte or int.");
            return count == null || Tag.AsLong(count) > 0;
        }

        protected static Dictionary<int, TagCompound> Entries(TagCompound owner, string field)
        {
            var inventory = owner.Get(field) ?? new TagList();
            if (inventory is not TagList entries || entries.ElementType is not (TagId.End or TagId.Compound))
                throw new NbtException($"{field} must be a list of compounds.");
            var bySlot = new Dictionary<int, TagCompound>();
            foreach (var entry in entries)
            {
                if (entry is not TagCompound stack)
                    throw new NbtException($"{field} entries must be compounds.");
                bySlot[Slot(stack, field)] = stack; // Last entry wins.
            }
            return bySlot;
        }

        protected static void Add(Dictionary<int, TagCompound> slots, string field, int slot, Tag? stack)
        {
            if (stack == null || !Occupied(stack, slot, field)) return;
            var item = (TagCompound)Support.CopyTag(stack);
            item.Remove("Slot");
            slots[slot] = item;
        }

        private void Validate(string container, int slot, TagCompound item)
        {
            if (!Occupied(item, slot, container) || !ItemId.IsMatch(Tag.AsString(item["id"])) || item.ContainsKey("Slot"))
                throw new NbtException($"Invalid stack in {container} slot {slot}. Remove the slot to empty it.");
            if (LegacyCounts)
            {
                if (item.Get("Count") is not TagByte || item.ContainsKey("count") || item.ContainsKey("components"))
                    throw new NbtException("Older stacks need a Count byte and cannot hold components.");
            }
            else if (item.ContainsKey("Count") || item.Get("count") is not (null or TagInt) || item.ContainsKey("tag"))
                throw new NbtException("Stacks use count as an int and components for item data.");
            string field = LegacyCounts ? "tag" : "components";
            if (item.Get(field) is not (null or TagCompound))
                throw new NbtException($"Stack {field} must be a compound.");
            if ((item.Get("count") ?? item.Get("Count")) is Tag count && Tag.AsLong(count) > 99)
                throw new NbtException("Stack count cannot exceed 99.");
        }

        protected static bool EqualBytes(TagCompound left, TagCompound right) =>
            Codec.Encode(left).AsSpan().SequenceEqual(Codec.Encode(right));

        protected SortedSet<int> Changes(string field, Func<int, bool> valid, Dictionary<int, TagCompound> before,
            Dictionary<int, TagCompound> current, Dictionary<int, TagCompound> after)
        {
            if (before.Count != current.Count)
                throw new NbtException($"{field} changed since it was read.");
            foreach (var pair in before)
                if (!current.TryGetValue(pair.Key, out var now) || !EqualBytes(pair.Value, now))
                    throw new NbtException($"{field} changed since it was read.");
            var changed = new SortedSet<int>(before.Keys);
            changed.ExceptWith(after.Keys);
            foreach (var (slot, item) in after)
            {
                if (!valid(slot))
                    throw new NbtException($"Invalid {field} slot {slot}.");
                if (item == null)
                    throw new NbtException($"{field} slot {slot} stack must be a compound.");
                if (before.TryGetValue(slot, out var old) && EqualBytes(item, old)) continue;
                Validate(field, slot, item);
                changed.Add(slot);
            }
            return changed;
        }

        protected static TagList EditedEntries(TagCompound owner, string field, SortedSet<int> changed,
            Dictionary<int, TagCompound> slots)
        {
            var entries = new TagList(TagId.Compound);
            var seen = new HashSet<int>();
            foreach (TagCompound entry in owner.Get(field) as TagList ?? new TagList())
            {
                int slot = Slot(entry, field);
                if (!changed.Contains(slot))
                {
                    entries.Add(entry);
                    continue;
                }
                if (!seen.Add(slot))
                    throw new NbtException($"{field} slot {slot} occurs more than once.");
                if (!slots.TryGetValue(slot, out var stack)) continue;
                var item = (TagCompound)Support.CopyTag(stack);
                var replacement = new TagCompound();
                // Keep Slot where it was, with its original encoding. A
                // zero slot with no explicit Slot stays implicit.
                foreach (var pair in entry)
                {
                    if (pair.Key == "Slot") replacement[pair.Key] = pair.Value;
                    else if (item.TryGetValue(pair.Key, out var value)) replacement[pair.Key] = value;
                }
                foreach (var pair in item) replacement[pair.Key] = pair.Value;
                entries.Add(replacement);
            }
            foreach (int slot in changed)
            {
                if (seen.Contains(slot) || !slots.TryGetValue(slot, out var stack)) continue;
                var entry = new TagCompound { ["Slot"] = new TagByte(unchecked((sbyte)slot)) };
                foreach (var pair in stack) entry[pair.Key] = Support.CopyTag(pair.Value);
                entries.Add(entry);
            }
            return entries;
        }
    }

    /// <summary>Detached stacks by unsigned slot number, without the Slot
    /// field. Hotbar 0..8, storage 9..35, feet through head 100..103 and
    /// offhand 150. EnderChest uses its own indices 0..26. An absent key
    /// is an empty slot. Edit a copy and pass both
    /// snapshots to <see cref="MinecraftSave.SetPlayerInventory"/>.</summary>
    public sealed class PlayerInventory : ItemInventory
    {
        // PlayerEquipmentFix ran after the corresponding change for mobs
        // (4301). A player file can be older than the world it lives in.
        private const int EquipmentVersion = 4312;
        private static readonly (int Slot, string Key)[] EquipmentSlots =
        {
            (103, "head"), (102, "chest"), (101, "legs"), (100, "feet"), (150, "offhand")
        };
        /// <summary>Zero-based index into the hotbar.</summary>
        public int SelectedSlot;
        /// <summary>Ender chest stacks by zero-based slot, separate from Slots.</summary>
        public readonly Dictionary<int, TagCompound> EnderChest = new();

        public PlayerInventory(int? dataVersion, int selectedSlot = 0)
        {
            DataVersion = dataVersion;
            SelectedSlot = selectedSlot;
        }

        public PlayerInventory Copy()
        {
            var result = new PlayerInventory(DataVersion, SelectedSlot);
            foreach (var pair in Slots)
                result.Slots[pair.Key] = (TagCompound)Support.CopyTag(pair.Value);
            foreach (var pair in EnderChest)
                result.EnderChest[pair.Key] = (TagCompound)Support.CopyTag(pair.Value);
            return result;
        }

        private static string? EquipmentKey(int slot)
        {
            foreach (var pair in EquipmentSlots)
                if (pair.Slot == slot) return pair.Key;
            return null;
        }

        private static bool Modern(TagCompound player) => player.Get("DataVersion") switch
        {
            TagInt version => version.Value >= EquipmentVersion,
            null => player.ContainsKey("equipment"),
            _ => throw new NbtException("Player DataVersion must be an int.")
        };

        private static void CheckSelected(long selected)
        {
            if (selected < 0 || selected > 8)
                throw new NbtException("Player SelectedItemSlot must be a hotbar index from 0 to 8.");
        }

        internal static PlayerInventory Read(TagCompound player, bool equippedOnly = false)
        {
            long selected = player.Get("SelectedItemSlot") is Tag index ? Tag.AsLong(index) : 0;
            CheckSelected(selected);
            bool modern = Modern(player);
            var result = new PlayerInventory((player.Get("DataVersion") as TagInt)?.Value, (int)selected);
            var gear = modern ? player.Get("equipment") : null;
            if (gear is not (null or TagCompound))
                throw new NbtException("Player equipment must be a compound.");
            var bySlot = Entries(player, "Inventory");
            foreach (var (slot, key) in EquipmentSlots)
                Add(result.Slots, "Inventory", slot, modern ? (gear as TagCompound)?.Get(key) : bySlot.GetValueOrDefault(slot));
            if (equippedOnly)
                Add(result.Slots, "Inventory", result.SelectedSlot, bySlot.GetValueOrDefault(result.SelectedSlot));
            else
            {
                for (int slot = 0; slot < 36; slot++)
                    Add(result.Slots, "Inventory", slot, bySlot.GetValueOrDefault(slot));
                var chest = Entries(player, "EnderItems");
                for (int slot = 0; slot < 27; slot++)
                    Add(result.EnderChest, "EnderItems", slot, chest.GetValueOrDefault(slot));
            }
            return result;
        }

        internal TagCompound Equipment()
        {
            var gear = new TagCompound();
            foreach (var (slot, key) in EquipmentSlots)
                if (Slots.TryGetValue(slot, out var item)) gear[key] = item;
            if (Slots.TryGetValue(SelectedSlot, out var hand)) gear["mainhand"] = hand;
            return gear;
        }

        internal bool Apply(TagCompound player, PlayerInventory after)
        {
            var current = Read(player);
            if (DataVersion != current.DataVersion || SelectedSlot != current.SelectedSlot)
                throw new NbtException("The player inventory changed since it was read.");
            if (DataVersion != after.DataVersion)
                throw new NbtException("Cannot change the player's data version.");
            CheckSelected(after.SelectedSlot);
            var changed = Changes("Inventory", slot => slot is >= 0 and < 36 || EquipmentKey(slot) != null,
                Slots, current.Slots, after.Slots);
            var chest = Changes("EnderItems", slot => slot is >= 0 and < 27,
                EnderChest, current.EnderChest, after.EnderChest);

            // Stage only the affected containers. Keep unrelated equipment,
            // unknown slots and the order and bytes of untouched stacks.
            var patch = new TagCompound();
            var worn = new SortedSet<int>();
            if (Modern(player))
                foreach (int slot in changed)
                    if (EquipmentKey(slot) != null) worn.Add(slot);
            changed.ExceptWith(worn);
            if (changed.Count != 0)
                patch["Inventory"] = EditedEntries(player, "Inventory", changed, after.Slots);
            if (chest.Count != 0)
                patch["EnderItems"] = EditedEntries(player, "EnderItems", chest, after.EnderChest);
            if (worn.Count != 0)
            {
                var gear = new TagCompound();
                if (player.Get("equipment") is TagCompound stored)
                    foreach (var pair in stored) gear[pair.Key] = pair.Value;
                foreach (int slot in worn)
                {
                    string key = EquipmentKey(slot)!;
                    if (after.Slots.TryGetValue(slot, out var item)) gear[key] = Support.CopyTag(item);
                    else gear.Remove(key);
                }
                patch["equipment"] = gear;
            }
            if (SelectedSlot != after.SelectedSlot)
                patch["SelectedItemSlot"] = new TagInt(after.SelectedSlot);
            if (patch.Count == 0) return false;

            // Encoding checks the whole change before the first write.
            var original = new TagCompound();
            foreach (string key in patch.Keys)
                if (player.TryGetValue(key, out var value)) original[key] = value;
            if (EqualBytes(patch, original)) return false;
            foreach (var pair in patch) player[pair.Key] = pair.Value;
            return true;
        }
    }
}
