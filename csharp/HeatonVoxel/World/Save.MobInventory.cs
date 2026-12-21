// Twin of world/entity_inventory.py. Equipment precedes cargo in the
// editor. Both are applied to a single checked entity snapshot.
using System;
using System.Collections.Generic;
using System.Linq;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    public sealed partial class MinecraftSave
    {
        /// <summary>Open a mob selected by EntitiesIn.</summary>
        public MobInventory MobInventory(TagCompound entity, string? dimension = null)
        {
            var dim = Dimension(dimension);
            LocateEntity(dim, entity, writing: false);
            return new MobInventory(dim, entity, EntityCell(entity));
        }

        /// <summary>Return the updated mob or null for no change.</summary>
        public TagCompound? SetMobInventory(MobInventory before, MobInventory after)
        {
            RefuseReadOnly("edit mob inventories in");
            var current = MobInventory(before.Original, before.Dimension);
            var edited = current.Edited(before, after);
            return edited == null ? null : UpdateEntity(before.Original, edited, before.Dimension);
        }
    }

    public sealed class MobInventory : EntityInventory
    {
        private static readonly string[] Hands = { "mainhand", "offhand" };
        private static readonly string[] Armor = { "feet", "legs", "chest", "head" };
        private static readonly string[] OldFields = { "SaddleItem", "Saddle", "saddle", "ArmorItem",
            "DecorItem", "body_armor_item", "HandItems", "ArmorItems" };
        private readonly string _kind;
        private readonly int _version;
        private readonly int _offset;
        public IReadOnlyList<string> EquipmentSlots { get; }
        public int EquipmentCount => EquipmentSlots.Count;
        public readonly bool CanCarryChest;
        public bool HasChest { get; set; }
        public readonly int Strength;
        public readonly int CargoCapacity;
        public readonly bool Ordered;

        private static string Short(string id) =>
            id.StartsWith("minecraft:", StringComparison.Ordinal) ? id.Substring(10) : id;

        private static int Carried(string name) => name switch
        {
            "villager" or "wandering_trader" or "piglin" => 8,
            "pillager" => 5,
            "allay" => 1,
            _ => 0,
        };

        public static bool IsHumanoid(string id) => Short(id) is
            "armor_stand" or "mannequin" or "giant" or "frostbite" or "zombie" or "husk" or "drowned"
            or "zombie_villager" or "skeleton" or "wither_skeleton" or "bogged" or "stray" or "parched"
            or "piglin" or "piglin_brute" or "zombified_piglin";

        public static IReadOnlyList<string> EquipmentKeys(string id, int version) => Short(id) switch
        {
            "horse" => new[] { "saddle", "body" },
            "zombie_horse" or "nautilus" or "zombie_nautilus" =>
                version >= 4671 ? new[] { "saddle", "body" } : new[] { "saddle" },
            "skeleton_horse" or "donkey" or "mule" or "pig" or "strider" or "camel" or "camel_husk"
                => new[] { "saddle" },
            "llama" or "trader_llama" => new[] { "body" },
            "wolf" when version >= 3808 => new[] { "body" },
            "happy_ghast" when version >= 4421 => new[] { "body" },
            "pillager" or "vindicator" or "evoker" or "illusioner" or "vex" => new[] { "mainhand", "offhand" },
            "allay" or "fox" or "dolphin" or "copper_golem" => new[] { "mainhand" },
            _ when IsHumanoid(id) => new[] { "head", "chest", "legs", "feet", "mainhand", "offhand" },
            _ => Array.Empty<string>(),
        };

        public static bool CanOpen(string entityId, int? dataVersion = null) =>
            Carried(Short(entityId)) > 0 || EquipmentKeys(entityId, dataVersion ?? int.MaxValue).Count > 0;

        private static TagCompound Map(TagCompound entity) => entity.Get("equipment") switch
        {
            null => new TagCompound(),
            TagCompound gear => gear,
            _ => throw new NbtException("Mob equipment must be a compound."),
        };

        private static TagList Stacks(TagCompound entity, string key, int size)
        {
            if ((entity.Get(key) ?? new TagList(TagId.Compound)) is not TagList list
                || list.ElementType is not (TagId.Compound or TagId.End) || list.Count > size)
                throw new NbtException($"Invalid mob {key} list. Expected at most {size} stacks.");
            return list;
        }

        private static bool Flag(TagCompound entity, string key) => entity.Get(key) switch
        {
            null or TagByte { Value: 0 } => false,
            TagByte { Value: 1 } => true,
            _ => throw new NbtException($"{key} must be a boolean byte."),
        };

        internal MobInventory(Dimension dim, TagCompound entity, (int X, int Y, int Z) at)
            : base(dim, entity, at)
        {
            _kind = Short(StorageId);
            _version = DataVersion ?? throw new NbtException("Missing data version for mob equipment.");
            EquipmentSlots = EquipmentKeys(StorageId, _version);
            CanCarryChest = _kind is "donkey" or "mule" or "llama" or "trader_llama";
            HasChest = CanCarryChest && Flag(entity, "ChestedHorse");
            Ordered = Carried(_kind) > 0;
            if (_kind is "llama" or "trader_llama")
                Strength = entity.Get("Strength") switch
                {
                    null => 1,
                    TagInt strength => Math.Min(5, Math.Max(1, strength.Value)),
                    _ => throw new NbtException("Llama Strength must be an integer."),
                };
            CargoCapacity = CanCarryChest ? 3 * (Strength == 0 ? 5 : Strength) : Carried(_kind);
            Capacity = EquipmentCount + CargoCapacity;
            if (Capacity == 0) throw new NbtException($"{StorageId} has no supported mob inventory.");
            if (_version >= 4301 ? OldFields.Any(entity.ContainsKey) : entity.ContainsKey("equipment"))
                throw new NbtException("The mob's equipment format does not match its data version.");
            for (int i = 0; i < EquipmentCount; i++)
                Add(Slots, EquipmentSlots[i], i, ReadGear(entity, EquipmentSlots[i]));
            if (_kind == "happy_ghast" && entity.Get("Age") is TagInt { Value: < 0 })
            {
                DisabledSlots = new[] { 0 };
                ReadOnlyReason = "A baby happy ghast cannot wear a harness.";
            }
            // HorseChestIndexingFix removed the two reserved positions in 3809.
            _offset = _version < 3809 ? 2 : 0;
            if (CanCarryChest)
            {
                var stacks = Entries(entity, "Items");
                if (entity.Get("Items") is TagList items && items.Count != stacks.Count)
                    throw new NbtException("The pack chest has duplicate slot numbers.");
                if (stacks.Count > 0 && !HasChest)
                    throw new NbtException("The pack animal has stored items but no chest.");
                foreach (var (index, stack) in stacks)
                {
                    int local = index - _offset;
                    if (local < 0 || local >= CargoCapacity)
                        throw new NbtException($"Pack slot {index} exceeds this animal's chest size.");
                    Add(Slots, "Items", EquipmentCount + local, stack);
                }
            }
            else if (Ordered)
            {
                int index = EquipmentCount;
                foreach (TagCompound stack in Stacks(entity, "Inventory", CargoCapacity))
                {
                    if (stack.ContainsKey("Slot")) throw new NbtException("Mob Inventory entries cannot have a Slot tag.");
                    Add(Slots, "Inventory", index++, stack);
                }
            }
        }

        private MobInventory(MobInventory source) : base(source)
        {
            _kind = source._kind;
            _version = source._version;
            _offset = source._offset;
            EquipmentSlots = source.EquipmentSlots;
            CanCarryChest = source.CanCarryChest;
            HasChest = source.HasChest;
            Strength = source.Strength;
            CargoCapacity = source.CargoCapacity;
            Ordered = source.Ordered;
        }

        public MobInventory Copy() => new(this);

        public string SlotName(int index)
        {
            if (index < 0 || index >= Capacity) throw new NbtException($"Invalid mob slot {index}.");
            if (index >= EquipmentCount) return $"Slot {index - EquipmentCount + 1}";
            string slot = EquipmentSlots[index];
            return slot switch
            {
                "body" when _kind is "llama" or "trader_llama" => "Carpet",
                "body" when _kind is "nautilus" or "zombie_nautilus" => "Shell armor",
                "body" when _kind == "wolf" => "Wolf armor",
                "body" when _kind == "happy_ghast" => "Harness",
                "body" => "Horse armor",
                "mainhand" => "Main hand",
                _ => char.ToUpperInvariant(slot[0]) + slot.Substring(1),
            };
        }

        public override int SlotLimit(int index)
        {
            if (base.SlotLimit(index) == 0) return 0;
            if (index >= EquipmentCount) return CanCarryChest && !HasChest ? 0 : 99;
            return Hands.Contains(EquipmentSlots[index]) ? 99 : 1;
        }

        public override bool Accepts(int index, string itemId)
        {
            if (SlotLimit(index) == 0) return false;
            if (index >= EquipmentCount || Hands.Contains(EquipmentSlots[index])) return true;
            string item = Short(itemId);
            if (item.Contains(':')) return false;
            bool Ends(string suffix) => item.EndsWith(suffix, StringComparison.Ordinal);
            string slot = EquipmentSlots[index];
            if (slot == "saddle") return item == "saddle";
            if (slot == "body")
            {
                if (_kind is "llama" or "trader_llama" or "happy_ghast")
                {
                    string ending = _kind == "happy_ghast" ? "_harness" : "_carpet";
                    return Ends(ending) && item.Substring(0, item.Length - ending.Length) is
                        "white" or "orange" or "magenta" or "light_blue" or "yellow" or "lime" or "pink" or "gray"
                        or "light_gray" or "cyan" or "purple" or "blue" or "brown" or "green" or "red" or "black";
                }
                if (_kind == "wolf") return item == "wolf_armor";
                bool shell = _kind is "nautilus" or "zombie_nautilus";
                string suffix = shell ? "_nautilus_armor" : "_horse_armor";
                if (!Ends(suffix)) return false;
                string material = item.Substring(0, item.Length - suffix.Length);
                return material is "iron" or "golden" or "diamond" || (!shell && material == "leather")
                    || (material == "copper" && _version >= 4554) || (material == "netherite" && _version >= 4671);
            }
            if (item.StartsWith("copper_", StringComparison.Ordinal) && _version < 4554) return false;
            return slot switch
            {
                "head" => Ends("_helmet") || Ends("_head") || Ends("_skull") || item == "carved_pumpkin",
                "chest" => Ends("_chestplate") || item == "elytra",
                "legs" => Ends("_leggings"),
                _ => Ends("_boots"),
            };
        }

        private string OldKey(string slot)
        {
            if (slot == "saddle")
            {
                if (_version >= 4300) return "saddle";
                return _kind is "pig" or "strider" ? "Saddle" : "SaddleItem";
            }
            if (_version >= 3808) return "body_armor_item";
            return _kind is "llama" or "trader_llama" ? "DecorItem" : "ArmorItem";
        }

        private Tag? ReadGear(TagCompound entity, string slot)
        {
            if (_version >= 4301) return Map(entity).Get(slot);
            if (Hands.Contains(slot) || Armor.Contains(slot))
            {
                var (key, names) = Hands.Contains(slot) ? ("HandItems", Hands) : ("ArmorItems", Armor);
                var items = Stacks(entity, key, names.Length);
                int index = Array.IndexOf(names, slot);
                return index < items.Count ? items[index] : null;
            }
            string field = OldKey(slot);
            if (field != "Saddle") return entity.Get(field);
            if (!Flag(entity, field)) return null;
            var item = new TagCompound { ["id"] = new TagString("minecraft:saddle") };
            if (LegacyCounts) item["Count"] = new TagByte(1);
            else item["count"] = new TagInt(1);
            return item;
        }

        /// <summary>Patch one slot on a modern, detached entity draft.</summary>
        public static void SetEquipment(TagCompound entity, string slot, TagCompound? stack)
        {
            var gear = Map(entity);
            if (stack == null)
            {
                gear.Remove(slot);
                if (gear.Count == 0) entity.Remove("equipment");
            }
            else
            {
                entity["equipment"] = gear;
                gear[slot] = Support.CopyTag(stack);
            }
        }

        private void WriteGear(TagCompound entity, string slot, TagCompound? stack)
        {
            if (_version >= 4301)
                SetEquipment(entity, slot, stack);
            else if (Hands.Contains(slot) || Armor.Contains(slot))
            {
                var (key, names) = Hands.Contains(slot) ? ("HandItems", Hands) : ("ArmorItems", Armor);
                var items = Stacks(entity, key, names.Length);
                items.ElementType = TagId.Compound;
                while (items.Count < names.Length) items.Add(new TagCompound());
                items[Array.IndexOf(names, slot)] = stack == null ? new TagCompound() : Support.CopyTag(stack);
                entity[key] = items;
            }
            else
            {
                string key = OldKey(slot);
                if (key == "Saddle")
                {
                    if (stack != null && stack.Keys.Any(k => k is not ("id" or "count" or "Count")))
                        throw new NbtException("This older mob can only store a plain saddle.");
                    entity[key] = new TagByte((sbyte)(stack == null ? 0 : 1));
                }
                else if (stack == null) entity.Remove(key);
                else entity[key] = Support.CopyTag(stack);
            }
        }

        internal TagCompound? Edited(MobInventory before, MobInventory after)
        {
            CheckOwner(before, after);
            if (before.HasChest != HasChest || (after.HasChest && !CanCarryChest))
                throw new NbtException("The mob's chest does not match the snapshot.");
            bool chestChange = HasChest != after.HasChest;
            HasChest = after.HasChest;
            var changed = CheckedChanges(before, after);
            var cargo = after.Slots.Where(p => p.Key >= EquipmentCount).OrderBy(p => p.Key).ToList();
            if (CanCarryChest && !HasChest && cargo.Count != 0)
                throw new NbtException("Empty the pack chest before removing it.");
            if (changed.Count == 0 && !chestChange) return null;
            var edited = Entity;
            if (chestChange) edited["ChestedHorse"] = new TagByte((sbyte)(HasChest ? 1 : 0));
            for (int i = 0; i < EquipmentCount; i++)
                if (changed.Contains(i)) WriteGear(edited, EquipmentSlots[i], after.Slots.GetValueOrDefault(i));
            if (chestChange && !HasChest)
                edited.Remove("Items");
            else if (changed.Any(i => i >= EquipmentCount))
            {
                if (Ordered)
                {
                    var list = new TagList(TagId.Compound);
                    foreach (var pair in cargo) list.Add(Support.CopyTag(pair.Value));
                    edited["Inventory"] = list;
                }
                else
                {
                    int shift = _offset - EquipmentCount;
                    var local = new SortedSet<int>(changed.Where(i => i >= EquipmentCount).Select(i => i + shift));
                    edited["Items"] = EditedEntries(edited, "Items", local, cargo.ToDictionary(p => p.Key + shift, p => p.Value));
                }
            }
            return EqualBytes(edited, before.Original) ? null : edited;
        }
    }
}
