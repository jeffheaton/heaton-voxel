// Twin of world/block_extras.py. Keep data outside the requested fields,
// including rich book pages, surviving occupants and a decorated pot's item.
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
    public sealed partial class BlockDetails
    {
        // PotDecorationsBlockEntityUnflatteningFix has version 4996.1.
        private const int NamedSherds = 4996;
        private const string Brick = "minecraft:brick";
        private const string Written = "minecraft:written_book";
        private const string Writable = "minecraft:writable_book";
        private static readonly string[] PotSides = { "back", "left", "right", "front" };
        private static readonly HashSet<string> Sherds = new(
            ("angler archer arms_up blade brewer burn danger explorer flow friend guster " +
             "heart heartbreak howl miner mourner plenty prize scrape sheaf shelter skull snort")
            .Split(' ').Select(name => $"minecraft:{name}_pottery_sherd"), StringComparer.Ordinal);
        private static readonly HashSet<string> Discs = new(
            ("11 13 5 blocks bounce cat chirp creator creator_music_box far flurry lava_chicken " +
             "mall mellohi otherside pigstep precipice relic stal strad tears wait ward")
            .Split(' ').Select(name => $"minecraft:music_disc_{name}"), StringComparer.Ordinal);
        private static readonly string[] StructureStrings = { "name", "author", "metadata" };
        private static readonly string[] StructureFlags = { "ignoreEntities", "strict", "showair", "showboundingbox" };
        private static readonly (string Key, string[] Names)[] StructureEnums =
        {
            ("mode", new[] { "save", "load", "corner", "data" }),
            ("rotation", new[] { "none", "clockwise_90", "clockwise_180", "counterclockwise_90" }),
            ("mirror", new[] { "none", "left_right", "front_back" }),
        };

        private static string ExtraId(Tag? value)
        {
            if (value is TagCompound stack) value = stack.Get("id");
            if (value is not TagString id || id.Value.Length == 0) return "";
            return id.Value.Contains(':') ? id.Value : "minecraft:" + id.Value;
        }

        private static TagCompound Wrapper(Tag value) =>
            value is TagCompound tag && tag.ContainsKey("raw") ? tag : new TagCompound { ["raw"] = value };

        private void ReadBook(TagCompound tag)
        {
            var book = Kind == "book" ? tag : Child(tag, "Book");
            string item = ExtraId(book);
            if (item != Written && item != Writable && (book.Count > 0 || Kind == "book"))
                throw new NbtException("This item is not a written or writable book.");
            var components = Child(book, "components");
            string key = ComponentKey(components, item.Length == 0 ? "_content" : item.Substring(10) + "_content");
            var content = Child(components, key);
            Fields["book"] = item;
            Fields["author"] = Str(content.Get("author"));
            Fields["title"] = Text(Wrapper(content.Get("title") ?? new TagString(""))["raw"]);
            Fields["open_page"] = ((tag.Get("Page") is Tag page ? Tag.AsLong(page) : 0) + 1)
                .ToString(CultureInfo.InvariantCulture);
            foreach (var tagPage in ListAt(content, "pages"))
            {
                var row = Wrapper(tagPage);
                Rows.Add(new DetailRow("page", Text(row["raw"]), row));
            }
        }

        private BlockState WriteBook(TagCompound tag, bool changedRows)
        {
            string item = Fields["book"];
            bool lectern = Kind == "lectern";
            if (item.Length == 0 && lectern)
            {
                if (!Changed("book")) return State;
                tag.Remove("Book");
                tag.Remove("Page");
                return State.WithProperties(("has_book", "false"));
            }
            if (item != Written && item != Writable)
                throw new NbtException("Choose a written book or a book and quill.");
            var book = lectern ? Child(tag, "Book") : tag;
            bool create = book.Count == 0;
            if (create)
            {
                book["id"] = new TagString(item);
                book["count"] = new TagInt(1);
            }
            else if (ExtraId(book) != item)
                throw new NbtException("Remove the original book before changing its type.");
            var components = Child(book, "components");
            string key = ComponentKey(components, item.Substring(10) + "_content");
            var content = Child(components, key);
            bool changed = create || !components.ContainsKey(key);
            if (item == Written)
            {
                if (changed || Changed("title"))
                {
                    string title = Fields["title"];
                    if (title.Length > 32) throw new NbtException("Use at most 32 characters for the title.");
                    content["title"] = new TagCompound { ["raw"] = new TagString(title) };
                }
                if (changed || Changed("author")) content["author"] = new TagString(Fields["author"]);
                if (changed) content["resolved"] = new TagByte(1);
            }
            else if (Changed("title") || Changed("author"))
                throw new NbtException("A book and quill has no title or author.");

            if (changed || changedRows)
            {
                if (Rows.Count > 100) throw new NbtException("Use at most 100 pages.");
                int limit = item == Writable ? 1024 : 32767;
                var pages = new TagList(TagId.Compound);
                foreach (var row in Rows)
                {
                    if (row.Id != "page") throw new NbtException("Expected a book page.");
                    if (row.Original != null && row.Value == Text(row.Original.Get("raw")))
                        pages.Add(Support.CopyTag(row.Original));
                    else
                    {
                        if (row.Value.Length > limit)
                            throw new NbtException($"Use at most {limit} characters per page.");
                        pages.Add(new TagCompound { ["raw"] = new TagString(row.Value) });
                    }
                }
                content["pages"] = pages;
            }
            if (content.Count > 0)
            {
                components[key] = content;
                book["components"] = components;
            }
            if (!lectern) return State;
            tag["Book"] = book;
            if (create || Changed("open_page") || changedRows)
                tag["Page"] = new TagInt(Number("open_page", 1, Math.Max(1, Rows.Count)) - 1);
            return create ? State.WithProperties(("has_book", "true")) : State;
        }

        private void ReadStructure(TagCompound tag)
        {
            foreach (string key in StructureStrings) Fields[key] = Str(tag.Get(key));
            foreach (var (key, names) in StructureEnums)
            {
                string fallback = key == "mode" ? State.GetProperty("mode") ?? "data" : names[0];
                Fields[key] = Str(tag.Get(key), fallback).ToLowerInvariant();
            }
            foreach (string key in StructureFlags)
            {
                bool value = tag.Get(key) is Tag flag ? Tag.AsLong(flag) != 0
                    : key == "ignoreEntities" || key == "showboundingbox";
                Fields[key] = value ? "true" : "false";
            }
            foreach (char axis in "XYZ")
            {
                Fields["pos" + axis] = Str(tag.Get("pos" + axis), axis == 'Y' ? "1" : "0");
                Fields["size" + axis] = Str(tag.Get("size" + axis), "0");
            }
            Fields["integrity"] = (tag.Get("integrity") is Tag v ? Tag.AsDouble(v) : 1)
                .ToString("G9", CultureInfo.InvariantCulture);
            Fields["seed"] = Str(tag.Get("seed"), "0");
        }

        private BlockState WriteStructure(TagCompound tag)
        {
            foreach (string key in StructureStrings)
            {
                if (!Changed(key)) continue;
                string value = Fields[key];
                if (key == "name" && value.Length > 0
                    && (!Regex.IsMatch(value, @"\A(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+\z")
                        || value.Split(':').Last().Split('/').Any(p => p is "" or "." or "..")))
                    throw new NbtException("Choose a valid structure name such as village/house.");
                tag[key] = new TagString(value);
            }
            foreach (var (key, names) in StructureEnums)
            {
                if (!Changed(key)) continue;
                if (!names.Contains(Fields[key])) throw new NbtException($"Choose a supported structure {key}.");
                tag[key] = new TagString(Fields[key].ToUpperInvariant());
            }
            foreach (string key in StructureFlags)
                if (Changed(key)) tag[key] = new TagByte((sbyte)(Flag(key) ? 1 : 0));
            foreach (char axis in "XYZ")
            {
                if (Changed("pos" + axis)) tag["pos" + axis] = new TagInt(Number("pos" + axis, -48, 48));
                if (Changed("size" + axis)) tag["size" + axis] = new TagInt(Number("size" + axis, 0, 48));
            }
            if (Changed("integrity"))
            {
                string value = Fields["integrity"];
                if (!Regex.IsMatch(value, @"\A[+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?\z")
                    || !double.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out double integrity)
                    || !(integrity >= 0 && integrity <= 1))
                    throw new NbtException("Use an integrity between 0 and 1.");
                tag["integrity"] = new TagFloat((float)integrity);
            }
            if (Changed("seed"))
            {
                if (!Regex.IsMatch(Fields["seed"], @"\A[+-]?[0-9]{1,19}\z")
                    || !long.TryParse(Fields["seed"], NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out long seed))
                    throw new NbtException("Use a signed 64-bit seed.");
                tag["seed"] = new TagLong(seed);
            }
            return Changed("mode") ? State.WithProperties(("mode", Fields["mode"])) : State;
        }

        private void ReadExtra(TagCompound tag)
        {
            switch (Kind)
            {
                case "book":
                case "lectern":
                    ReadBook(tag);
                    break;
                case "pot":
                    if (tag.Get("sherds") is TagList { Count: 4 } sherds)
                        for (int i = 0; i < 4; i++) Fields[PotSides[i]] = ExtraId(sherds[i]);
                    else
                        foreach (string side in PotSides)
                        {
                            string item = ExtraId(Child(tag, "sherds").Get(side));
                            Fields[side] = item == "" ? Brick : item;
                        }
                    break;
                case "jukebox":
                    Fields["record"] = ExtraId(Child(tag, "RecordItem"));
                    break;
                case "hive":
                    var bees = ListAt(tag, "bees");
                    if (bees.Any(bee => bee is not TagCompound)) throw new NbtException("Invalid bee list.");
                    Fields["bees"] = bees.Count.ToString(CultureInfo.InvariantCulture);
                    Fields["honey"] = State.GetProperty("honey_level") ?? "0";
                    break;
                case "structure":
                    ReadStructure(tag);
                    break;
                default:
                    throw new NbtException("No specialized editor for this block.");
            }
        }

        private BlockState WriteExtra(TagCompound tag, bool changedRows)
        {
            if (Kind == "book" || Kind == "lectern") return WriteBook(tag, changedRows);
            if (Kind == "structure") return WriteStructure(tag);
            if (Kind == "pot")
            {
                if (!PotSides.Any(Changed)) return State;
                bool named = DataVersion >= NamedSherds;
                if (tag.Get("sherds") is Tag stored && (named ? stored is not TagCompound : stored is not TagList))
                    throw new NbtException("The pot decorations do not match the chunk version.");
                var sides = named ? Child(tag, "sherds") : new TagCompound();
                foreach (string side in PotSides)
                {
                    if (!Changed(side)) continue;
                    string value = Fields[side];
                    if (value == Brick) sides.Remove(side);
                    else if (Sherds.Contains(value)) sides[side] = new TagString(value);
                    else throw new NbtException("Choose a pottery sherd or brick.");
                }
                if (named) tag["sherds"] = sides;
                else
                {
                    var list = new TagList(TagId.String);
                    foreach (string side in PotSides) list.Add(new TagString(Fields[side]));
                    tag["sherds"] = list;
                }
            }
            else if (Kind == "jukebox" && Changed("record"))
            {
                string record = Fields["record"];
                if (record.Length > 0)
                {
                    if (!Discs.Contains(record) || record == "minecraft:music_disc_flurry" && DataVersion < 5136)
                        throw new NbtException("Choose a music disc available in this version.");
                    var stack = Child(tag, "RecordItem");
                    stack["id"] = new TagString(record);
                    if (!stack.ContainsKey("count")) stack["count"] = new TagInt(1);
                    tag["RecordItem"] = stack;
                }
                else tag.Remove("RecordItem");
                tag.Remove("ticks_since_song_started");
                tag.Remove("playlist_position");
                return State.WithProperties(("has_record", record.Length > 0 ? "true" : "false"));
            }
            else if (Kind == "hive")
            {
                if (Changed("bees"))
                {
                    int count = Number("bees", 0, 3);
                    var bees = new TagList(TagId.Compound);
                    bees.Items.AddRange(ListAt(tag, "bees").Take(count));
                    while (bees.Count < count)
                        bees.Add(new TagCompound
                        {
                            ["entity_data"] = new TagCompound { ["id"] = new TagString("minecraft:bee") },
                            ["ticks_in_hive"] = new TagInt(0),
                            ["min_ticks_in_hive"] = new TagInt(600),
                        });
                    tag["bees"] = bees;
                }
                if (Changed("honey"))
                    return State.WithProperties(("honey_level", Number("honey", 0, 5).ToString(CultureInfo.InvariantCulture)));
            }
            return State;
        }
    }
}
