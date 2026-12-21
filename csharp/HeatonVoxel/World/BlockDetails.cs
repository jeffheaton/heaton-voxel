// Twin of world/block_details.py. Only changed fields are encoded. Keep
// the original compound on its row when a layer or spawn choice moves.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using HeatonVoxel.Blocks;
using HeatonVoxel.Nbt;
using HeatonVoxel.Schem;

namespace HeatonVoxel.World
{
    public sealed class DetailRow
    {
        public string Id, Value;
        internal readonly TagCompound? Original;
        public DetailRow(string id, string value, TagCompound? original = null)
        {
            Id = id;
            Value = value;
            Original = original == null ? null : (TagCompound)Support.CopyTag(original);
        }
    }

    /// <summary>A detached block entity or item draft. Edit Fields and Rows,
    /// then Build a validated state and compound without modifying the input.</summary>
    public sealed partial class BlockDetails
    {
        public readonly BlockState State;
        public readonly string Kind;
        public readonly int DataVersion, BeaconLevels;
        public readonly Dictionary<string, string> Fields = new(StringComparer.Ordinal);
        public readonly List<DetailRow> Rows = new();
        private readonly TagCompound _source;
        private readonly Dictionary<string, string> _original;
        private readonly (string Id, string Value, DetailRow Row)[] _rows;

        public static readonly IReadOnlyList<string> Dyes = Array.AsReadOnly(
            ("white orange magenta light_blue yellow lime pink gray light_gray " +
             "cyan purple blue brown green red black").Split(' '));
        public static readonly IReadOnlyList<string> Patterns = Names(
            "base border bricks circle creeper cross curly_border diagonal_left diagonal_right " +
            "diagonal_up_left diagonal_up_right flow flower globe gradient gradient_up guster " +
            "half_horizontal half_horizontal_bottom half_vertical half_vertical_right mojang piglin " +
            "rhombus skull small_stripes square_bottom_left square_bottom_right square_top_left " +
            "square_top_right straight_cross stripe_bottom stripe_center stripe_downleft stripe_downright " +
            "stripe_left stripe_middle stripe_right stripe_top triangle_bottom triangle_top " +
            "triangles_bottom triangles_top");
        public static readonly IReadOnlyList<string> Effects = Names("speed haste resistance jump_boost strength regeneration");
        private static IReadOnlyList<string> Names(string names) =>
            Array.AsReadOnly(names.Split(' ').Select(id => "minecraft:" + id).ToArray());

        private static readonly Dictionary<string, string> Modes = new()
        {
            ["impulse"] = "command_block",
            ["chain"] = "chain_command_block",
            ["repeating"] = "repeating_command_block",
        };
        private static readonly (string Key, string Stored, int Default, int Min)[] Timers =
        {
            ("delay", "Delay", 20, -1), ("min_delay", "MinSpawnDelay", 200, 0),
            ("max_delay", "MaxSpawnDelay", 800, 0), ("count", "SpawnCount", 4, 1),
            ("range", "SpawnRange", 4, 0), ("player_range", "RequiredPlayerRange", 16, 0),
            ("max_nearby", "MaxNearbyEntities", 6, 1),
        };

        private static string Bare(string name) =>
            name.StartsWith("minecraft:", StringComparison.Ordinal) ? name.Substring(10) : name;

        public static string KindFor(string name)
        {
            string id = Bare(name);
            if (id.Contains(':')) return "";
            if (id.EndsWith("_sign", StringComparison.Ordinal)) return "sign";
            if (id.EndsWith("_banner", StringComparison.Ordinal)) return "banner";
            return id switch
            {
                "spawner" or "beacon" or "lectern" or "jukebox" or "shield" => id,
                "decorated_pot" => "pot",
                "beehive" or "bee_nest" => "hive",
                "structure_block" => "structure",
                "written_book" or "writable_book" => "book",
                "command_block" or "chain_command_block" or "repeating_command_block" => "command",
                _ => "",
            };
        }

        /// <summary>Complete contiguous mineral layers underneath a beacon.</summary>
        public static int BeaconLevelsAt(Dimension dim, int x, int y, int z)
        {
            for (int depth = 1; depth <= 4; depth++)
                for (int bx = x - depth; bx <= x + depth; bx++)
                    for (int bz = z - depth; bz <= z + depth; bz++)
                    {
                        var chunk = dim.Blocks(bx >> 4, bz >> 4);
                        if (chunk == null || y - depth < chunk.MinY || y - depth > chunk.MaxY
                            || chunk.Get(bx & 15, y - depth, bz & 15).Name is not
                                ("minecraft:iron_block" or "minecraft:gold_block" or "minecraft:diamond_block"
                                or "minecraft:emerald_block" or "minecraft:netherite_block"))
                            return depth - 1;
                    }
            return 4;
        }

        public static string Text(Tag? tag) => tag switch
        {
            TagString s => s.Value,
            TagList l => string.Concat(l.Select(Text)),
            TagCompound c => Text(c.Get("") ?? c.Get("text") ?? c.Get("translate")) + Text(c.Get("extra")),
            _ => "",
        };

        private static string Str(Tag? tag, string fallback = "") => tag == null ? fallback : Tag.Text(tag);
        private static string Bool(TagCompound tag, string key, bool fallback = false) =>
            (tag.Get(key) is Tag t ? Tag.AsInt(t) != 0 : fallback) ? "true" : "false";
        private static TagCompound Child(TagCompound tag, string key) => tag.Get(key) switch
        {
            null => new TagCompound(),
            TagCompound c => c,
            _ => throw new NbtException($"Malformed {key} compound."),
        };
        private static TagList ListAt(TagCompound tag, string key) => tag.Get(key) switch
        {
            null => new TagList(),
            TagList l => l,
            _ => throw new NbtException($"Malformed {key} list."),
        };

        public static BlockDetails Read(BlockState state, TagCompound? tag, int dataVersion, int beaconLevels = 0) =>
            new(state, tag ?? new TagCompound(), dataVersion, beaconLevels);

        private BlockDetails(BlockState state, TagCompound tag, int version, int levels)
        {
            State = state;
            DataVersion = version;
            BeaconLevels = levels;
            Kind = KindFor(state.Name);
            if (Kind.Length == 0) throw new NbtException("This block has no specialized editor.");
            _source = (TagCompound)Support.CopyTag(tag);
            string name = Bare(state.Name);
            switch (Kind)
            {
                case "sign":
                    foreach (var side in new[] { "front", "back" })
                    {
                        var face = Child(tag, side + "_text");
                        var messages = ListAt(face, "messages");
                        if (messages.Count is not (0 or 4)) throw new NbtException("A sign face must have four messages.");
                        for (int i = 0; i < 4; i++) Fields[side + i] = messages.Count == 0 ? "" : Text(messages[i]);
                        Fields[side + "_color"] = Str(face.Get("color"), "black");
                        Fields[side + "_glow"] = Bool(face, "has_glowing_text");
                    }
                    Fields["waxed"] = Bool(tag, "is_waxed");
                    break;
                case "banner":
                case "shield":
                    bool shield = Kind == "shield";
                    var part = shield ? Child(tag, "components") : tag;
                    Fields["base"] = shield ? Str(part.Get(ComponentKey(part, "base_color")), "none")
                        : name.Substring(0, name.Length - (name.EndsWith("_wall_banner", StringComparison.Ordinal) ? 12 : 7));
                    foreach (var item in ListAt(part, shield ? ComponentKey(part, "banner_patterns") : "patterns"))
                    {
                        if (item is not TagCompound layer) throw new NbtException("Invalid banner layer.");
                        Rows.Add(new DetailRow(Str(layer.Get("pattern")), Str(layer.Get("color")), layer));
                    }
                    break;
                case "spawner":
                    // A timer edit must leave an empty cage empty.
                    Fields["entity"] = Str(Child(Child(tag, "SpawnData"), "entity").Get("id"));
                    foreach (var (key, stored, value, _) in Timers)
                        Fields[key] = Str(tag.Get(stored), value.ToString(CultureInfo.InvariantCulture));
                    foreach (var item in ListAt(tag, "SpawnPotentials"))
                    {
                        if (item is not TagCompound entry) throw new NbtException("Invalid spawn entry.");
                        var entity = Child(Child(entry, "data"), "entity");
                        Rows.Add(new DetailRow(Str(entity.Get("id")), Str(entry.Get("weight"), "1"), entry));
                    }
                    break;
                case "command":
                    Fields["mode"] = Modes.First(p => p.Value == name).Key;
                    Fields["command"] = Str(tag.Get("Command"));
                    Fields["conditional"] = state.GetProperty("conditional") ?? "false";
                    Fields["auto"] = Bool(tag, "auto");
                    Fields["track_output"] = Bool(tag, "TrackOutput", true);
                    Fields["output"] = Text(tag.Get("LastOutput"));
                    break;
                case "beacon":
                    Fields["primary"] = Str(tag.Get("primary_effect"));
                    Fields["secondary"] = Str(tag.Get("secondary_effect"));
                    Fields["name"] = Text(tag.Get("CustomName"));
                    break;
                default:
                    ReadExtra(tag);
                    break;
            }
            _original = new Dictionary<string, string>(Fields);
            _rows = Rows.Select(r => (r.Id, r.Value, r)).ToArray();
        }

        /// <summary>Storage id to create when a freshly placed block has no saved data.</summary>
        public string BlockEntityId => Kind switch
        {
            "book" or "shield" => throw new NbtException("An inventory item has no block entity."),
            "sign" => State.Name.EndsWith("_hanging_sign", StringComparison.Ordinal)
                ? "minecraft:hanging_sign" : "minecraft:sign",
            "banner" => "minecraft:banner",
            "spawner" => "minecraft:mob_spawner",
            "command" => "minecraft:command_block",
            "hive" => "minecraft:beehive",
            _ => "minecraft:" + Bare(State.Name),
        };

        public bool Matches(TagCompound? tag) =>
            Codec.Encode(_source).AsSpan().SequenceEqual(Codec.Encode(tag ?? new TagCompound()));

        private bool Changed(string key) => Fields[key] != _original[key];
        private bool Flag(string key) => Fields[key] switch
        {
            "true" => true,
            "false" => false,
            _ => throw new NbtException($"Invalid {key} flag."),
        };
        private TagByte ByteFlag(string key) => new((sbyte)(Flag(key) ? 1 : 0));
        private int Number(string key, int min, int max) => Integer(Fields[key], min, max, key);
        private static int Integer(string input, int min, int max, string label)
        {
            if (!Regex.IsMatch(input, @"\A[+-]?[0-9]{1,10}\z") ||
                !int.TryParse(input, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out int value)
                || value < min || value > max)
                throw new NbtException($"Enter a whole number from {min} to {max} for {label}.");
            return value;
        }
        private static string ComponentKey(TagCompound part, string key)
        {
            string full = "minecraft:" + key;
            if (part.ContainsKey(key) && part.ContainsKey(full))
                throw new NbtException($"Ambiguous {key} component.");
            return part.ContainsKey(key) ? key : full;
        }
        private static TagString Dye(string name) => Dyes.Contains(name) ? new TagString(name)
            : throw new NbtException("Choose a dye color.");
        private static TagString Identifier(string name) => Regex.IsMatch(name, @"\A[a-z0-9_.-]+:[a-z0-9_./-]+\z")
            ? new TagString(name) : throw new NbtException("Use a namespaced identifier.");

        private void Face(TagCompound tag, string side)
        {
            if (!Fields.Keys.Any(k => k.StartsWith(side, StringComparison.Ordinal) && Changed(k))) return;
            var face = Child(tag, side + "_text");
            tag[side + "_text"] = face;
            foreach (string key in new[] { "messages", "filtered_messages" })
            {
                if (key == "filtered_messages" && !face.ContainsKey(key)) continue;
                var lines = ListAt(face, key);
                if (lines.Count == 0)
                {
                    lines = new TagList(TagId.String);
                    for (int n = 0; n < 4; n++) lines.Add(new TagString(""));
                }
                if (lines.ElementType is not (TagId.Compound or TagId.String) || lines.Count != 4)
                    throw new NbtException("Cannot safely edit the sign text.");
                for (int i = 0; i < 4; i++)
                {
                    string field = side + i;
                    if (!Changed(field)) continue;
                    string value = Fields[field];
                    if (value.Contains('\n') || value.Contains('\r')) throw new NbtException("Use one line per sign field.");
                    if (lines.ElementType == TagId.String) lines[i] = new TagString(value);
                    else
                    {
                        var line = (TagCompound)lines[i];
                        line[line.ContainsKey("") ? "" : "text"] = new TagString(value);
                        foreach (string old in new[] { "extra", "translate", "with", "fallback", "score", "selector", "keybind", "nbt" })
                            line.Remove(old);
                    }
                }
                face[key] = lines;
            }
            if (Changed(side + "_color")) face["color"] = Dye(Fields[side + "_color"]);
            if (Changed(side + "_glow")) face["has_glowing_text"] = ByteFlag(side + "_glow");
        }

        private void Spawner(TagCompound tag, bool changedRows)
        {
            if (Number("min_delay", 0, 32767) > Number("max_delay", 0, 32767))
                throw new NbtException("Minimum delay must not exceed maximum delay.");
            foreach (var (key, stored, _, min) in Timers)
                if (Changed(key)) tag[stored] = new TagShort((short)Number(key, min, 32767));

            static void SetMob(TagCompound parent, string key, string id)
            {
                var data = Child(parent, key);
                var entity = Child(data, "entity");
                entity["id"] = Identifier(id);
                data["entity"] = entity;
                parent[key] = data;
            }
            if (Changed("entity")) SetMob(tag, "SpawnData", Fields["entity"]);
            if (!changedRows) return;
            var entries = new TagList(TagId.Compound);
            int total = 0;
            foreach (var row in Rows)
            {
                var entry = row.Original == null ? new TagCompound() : (TagCompound)Support.CopyTag(row.Original);
                SetMob(entry, "data", row.Id);
                int weight = Integer(row.Value, 1, int.MaxValue - total, "weight");
                total += weight;
                entry["weight"] = new TagInt(weight);
                entries.Add(entry);
            }
            if (entries.Count > 0) tag["SpawnPotentials"] = entries;
            else tag.Remove("SpawnPotentials");
        }

        private void Beacon(TagCompound tag)
        {
            if (Changed("primary") || Changed("secondary"))
            {
                string primary = Fields["primary"], secondary = Fields["secondary"];
                if (primary != "" && !Effects.Take(Math.Min(5, BeaconLevels * 2)).Contains(primary))
                    throw new NbtException("The pyramid does not support that primary effect.");
                if (secondary != "" && (primary == "" || BeaconLevels < 4 || secondary != primary && secondary != Effects[5]))
                    throw new NbtException("A secondary effect requires four layers and a primary effect.");
                foreach (string key in new[] { "primary", "secondary" })
                    if (Fields[key] != "") tag[key + "_effect"] = new TagString(Fields[key]);
                    else tag.Remove(key + "_effect");
            }
            if (!Changed("name")) return;
            if (Fields["name"] == "") tag.Remove("CustomName");
            else tag["CustomName"] = new TagString(Fields["name"]);
        }

        public (BlockState State, TagCompound Tag) Build()
        {
            if (Fields.Count != _original.Count || Fields.Keys.Any(k => !_original.ContainsKey(k)))
                throw new NbtException("The draft fields have changed shape.");
            var state = State;
            var tag = (TagCompound)Support.CopyTag(_source);
            bool changedRows = Rows.Count != _rows.Length || Rows.Where((r, i) =>
                _rows[i] != (r.Id, r.Value, r)).Any();
            if (!changedRows && !Fields.Keys.Any(Changed)) return (state, tag);
            switch (Kind)
            {
                case "sign":
                    Face(tag, "front");
                    Face(tag, "back");
                    if (Changed("waxed")) tag["is_waxed"] = ByteFlag("waxed");
                    break;
                case "banner":
                case "shield":
                    bool shield = Kind == "shield";
                    var part = shield ? Child(tag, "components") : tag;
                    if (shield) tag["components"] = part;
                    if (Changed("base"))
                    {
                        if (shield)
                        {
                            if (Fields["base"] == "none") part.Remove(ComponentKey(part, "base_color"));
                            else part[ComponentKey(part, "base_color")] = Dye(Fields["base"]);
                        }
                        else
                        {
                            string suffix = state.Name.EndsWith("_wall_banner", StringComparison.Ordinal) ? "_wall_banner" : "_banner";
                            state = new BlockState("minecraft:" + Dye(Fields["base"]).Value + suffix, state.Properties);
                        }
                    }
                    if (changedRows)
                    {
                        if (Rows.Count > 6) throw new NbtException("Choose up to six banner layers.");
                        var layers = new TagList(TagId.Compound);
                        foreach (var row in Rows)
                        {
                            var layer = row.Original == null ? new TagCompound() : (TagCompound)Support.CopyTag(row.Original);
                            layer["pattern"] = Identifier(row.Id);
                            layer["color"] = Dye(row.Value);
                            layers.Add(layer);
                        }
                        part[shield ? ComponentKey(part, "banner_patterns") : "patterns"] = layers;
                    }
                    break;
                case "spawner":
                    Spawner(tag, changedRows);
                    break;
                case "command":
                    if (!Modes.TryGetValue(Fields["mode"], out string block)) throw new NbtException("Choose a command block mode.");
                    if (Changed("mode")) state = new BlockState("minecraft:" + block, state.Properties);
                    if (Changed("conditional")) state = state.WithProperties(("conditional", Flag("conditional") ? "true" : "false"));
                    if (Changed("command")) tag["Command"] = new TagString(Fields["command"]);
                    if (Changed("auto")) tag["auto"] = ByteFlag("auto");
                    if (Changed("track_output")) tag["TrackOutput"] = ByteFlag("track_output");
                    break;
                case "beacon":
                    Beacon(tag);
                    break;
                default:
                    state = WriteExtra(tag, changedRows);
                    break;
            }
            Codec.Encode(tag);
            return (state, tag);
        }
    }
}
