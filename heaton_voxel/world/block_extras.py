"""Structured fields for books, pots, jukeboxes, hives and structure blocks.

The data version selects the pot codec. The block entity's inventory, a
book's styled pages and a hive's original occupants survive unrelated edits.
"""

from __future__ import annotations

import re
from typing import Any

from ..blocks import BlockState
from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_STRING, TagByte, TagCompound, TagFloat,
    TagInt, TagList, TagLong, TagString,
)
from ..schem.support import _copy_tag
from .block_details import BlockDetails, DetailRow, _child, _component, text


# DataFixers registers PotDecorationsBlockEntityUnflatteningFix at 4996.1.
# Old PotDecorations kept back, left, right and front in that order. New
# sides are optional ItemStackTemplates, plain ids or component-bearing tags.
_NAMED_SHERDS = 4996
_SIDES = ("back", "left", "right", "front")
_BRICK = "minecraft:brick"
_SHERDS = {f"minecraft:{name}_pottery_sherd" for name in (
    "angler archer arms_up blade brewer burn danger explorer flow friend guster "
    "heart heartbreak howl miner mourner plenty prize scrape sheaf shelter skull snort"
).split()}
_DISCS = {
    "minecraft:music_disc_11", "minecraft:music_disc_13",
    "minecraft:music_disc_5", "minecraft:music_disc_blocks",
    "minecraft:music_disc_bounce", "minecraft:music_disc_cat",
    "minecraft:music_disc_chirp", "minecraft:music_disc_creator",
    "minecraft:music_disc_creator_music_box", "minecraft:music_disc_far",
    "minecraft:music_disc_flurry", "minecraft:music_disc_lava_chicken",
    "minecraft:music_disc_mall", "minecraft:music_disc_mellohi",
    "minecraft:music_disc_otherside", "minecraft:music_disc_pigstep",
    "minecraft:music_disc_precipice", "minecraft:music_disc_relic",
    "minecraft:music_disc_stal", "minecraft:music_disc_strad",
    "minecraft:music_disc_tears", "minecraft:music_disc_wait",
    "minecraft:music_disc_ward",
}
_WRITTEN = "minecraft:written_book"
_WRITABLE = "minecraft:writable_book"
_STRINGS = ("name", "author", "metadata")
_FLAGS = ("ignoreEntities", "strict", "showair", "showboundingbox")
_ENUMS = {
    "mode": ("save", "load", "corner", "data"),
    "rotation": ("none", "clockwise_90", "clockwise_180", "counterclockwise_90"),
    "mirror": ("none", "left_right", "front_back"),
}


def _id(value: Any) -> str:
    if isinstance(value, TagCompound):
        value = value.get("id")
    if not isinstance(value, str) or not value:
        return ""
    return str(value) if ":" in value else "minecraft:" + value


def _wrapper(value: Any) -> TagCompound:
    if isinstance(value, TagCompound) and "raw" in value:
        return value
    return TagCompound({"raw": value})


def _read_book(d: BlockDetails, tag: TagCompound) -> None:
    book = tag if d.kind == "book" else _child(tag, "Book")
    item = _id(book)
    if item not in (_WRITTEN, _WRITABLE) and (book or d.kind == "book"):
        raise NBTError("This item is not a written or writable book.")
    components = _child(book, "components")
    content = _child(components, _component(components, item.removeprefix("minecraft:") + "_content"))
    d.fields.update(book=item, author=str(content.get("author", "")),
                    title=text(_wrapper(content.get("title", TagString("")))["raw"]),
                    open_page=str(int(tag.get("Page", 0)) + 1))
    pages = content.get("pages", TagList())
    if not isinstance(pages, TagList):
        raise NBTError("Invalid book pages.")
    for page in pages:
        row = _wrapper(page)
        d.rows.append(DetailRow("page", text(row["raw"]), _copy_tag(row)))


def _utf16(s: str) -> int:
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def _write_book(d: BlockDetails, tag: TagCompound, changed_rows: bool) -> BlockState:
    item = d.fields["book"]
    lectern = d.kind == "lectern"
    if not item and lectern:
        if not d.changed("book"):
            return d.state
        tag.pop("Book", None)
        tag.pop("Page", None)
        return d.state.with_properties(has_book="false")
    if item not in (_WRITTEN, _WRITABLE):
        raise NBTError("Choose a written book or a book and quill.")
    book = _child(tag, "Book") if lectern else tag
    new = not book
    if new:
        book.update(id=TagString(item), count=TagInt(1))
    elif _id(book) != item:
        raise NBTError("Remove the original book before changing its type.")
    components = _child(book, "components")
    key = _component(components, item.removeprefix("minecraft:") + "_content")
    content = _child(components, key)
    changed = new or key not in components
    if item == _WRITTEN:
        if changed or d.changed("title"):
            title = d.fields["title"]
            if _utf16(title) > 32:
                raise NBTError("Use at most 32 characters for the title.")
            content["title"] = TagCompound({"raw": TagString(title)})
        if changed or d.changed("author"):
            content["author"] = TagString(d.fields["author"])
        if changed:
            content["resolved"] = TagByte(1)
    elif d.changed("title") or d.changed("author"):
        raise NBTError("A book and quill has no title or author.")

    if changed or changed_rows:
        if len(d.rows) > 100:
            raise NBTError("Use at most 100 pages.")
        limit = 1024 if item == _WRITABLE else 32767
        pages = TagList(element_type=TAG_COMPOUND)
        for row in d.rows:
            if row.id != "page":
                raise NBTError("Expected a book page.")
            if row.original is not None and row.value == text(row.original.get("raw")):
                pages.append(_copy_tag(row.original))
            else:
                if _utf16(row.value) > limit:
                    raise NBTError(f"Use at most {limit} characters per page.")
                # A filtered variant belongs to the old text.
                pages.append(TagCompound({"raw": TagString(row.value)}))
        content["pages"] = pages
    if content:
        components[key] = content
        book["components"] = components
    if not lectern:
        return d.state
    tag["Book"] = book
    if new or d.changed("open_page") or changed_rows:
        tag["Page"] = TagInt(d.number("open_page", 1, max(1, len(d.rows))) - 1)
    return d.state.with_properties(has_book="true") if new else d.state


def _read_structure(d: BlockDetails, tag: TagCompound) -> None:
    f = d.fields
    for key in _STRINGS:
        f[key] = str(tag.get(key, ""))
    for key, names in _ENUMS.items():
        default = d.state.properties.get("mode", "data") if key == "mode" else names[0]
        f[key] = str(tag.get(key, default)).lower()
    for key in _FLAGS:
        f[key] = "true" if tag.get(key, key in ("ignoreEntities", "showboundingbox")) else "false"
    for axis in "XYZ":
        f["pos" + axis] = str(tag.get("pos" + axis, 1 if axis == "Y" else 0))
        f["size" + axis] = str(tag.get("size" + axis, 0))
    f["integrity"] = format(float(tag.get("integrity", 1)), ".9g").replace("e", "E")
    f["seed"] = str(tag.get("seed", 0))


def _write_structure(d: BlockDetails, tag: TagCompound) -> BlockState:
    f = d.fields
    for key in _STRINGS:
        if not d.changed(key):
            continue
        if key == "name" and f[key]:
            path = f[key].split(":")[-1]
            if not re.fullmatch(r"(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+", f[key]) or any(
                    p in ("", ".", "..") for p in path.split("/")):
                raise NBTError("Choose a valid structure name such as village/house.")
        tag[key] = TagString(f[key])
    for key, names in _ENUMS.items():
        if d.changed(key):
            if f[key] not in names:
                raise NBTError(f"Choose a supported structure {key}.")
            tag[key] = TagString(f[key].upper())  # LEGACY_CODEC
    for key in _FLAGS:
        if d.changed(key):
            tag[key] = TagByte(d.flag(key))
    for axis in "XYZ":
        for prefix, low in (("pos", -48), ("size", 0)):
            key = prefix + axis
            if d.changed(key):
                tag[key] = TagInt(d.number(key, low, 48))
    if d.changed("integrity"):
        value = f["integrity"]
        if not re.fullmatch(r"[+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?", value) or not 0 <= float(value) <= 1:
            raise NBTError("Use an integrity between 0 and 1.")
        tag["integrity"] = TagFloat(float(value))
    if d.changed("seed"):
        if not re.fullmatch(r"[+-]?[0-9]{1,19}", f["seed"]) or not -(1 << 63) <= int(f["seed"]) < 1 << 63:
            raise NBTError("Use a signed 64-bit seed.")
        tag["seed"] = TagLong(int(f["seed"]))
    return d.state.with_properties(mode=f["mode"]) if d.changed("mode") else d.state


def read_extra(d: BlockDetails, tag: TagCompound) -> None:
    if d.kind in ("book", "lectern"):
        _read_book(d, tag)
    elif d.kind == "pot":
        sherds = tag.get("sherds")
        if isinstance(sherds, TagList) and len(sherds) == 4:
            d.fields.update({side: _id(value) for side, value in zip(_SIDES, sherds)})
        else:
            for side in _SIDES:
                d.fields[side] = _id(_child(tag, "sherds").get(side)) or _BRICK
    elif d.kind == "jukebox":
        d.fields["record"] = _id(_child(tag, "RecordItem"))
    elif d.kind == "hive":
        bees = tag.get("bees", TagList())
        if not isinstance(bees, TagList) or not all(isinstance(b, TagCompound) for b in bees):
            raise NBTError("Invalid bee list.")
        d.fields.update(bees=str(len(bees)), honey=d.state.properties.get("honey_level", "0"))
    elif d.kind == "structure":
        _read_structure(d, tag)
    else:
        raise NBTError("No specialized editor for this block.")


def write_extra(d: BlockDetails, tag: TagCompound, changed_rows: bool = False) -> BlockState:
    if d.kind in ("book", "lectern"):
        return _write_book(d, tag, changed_rows)
    if d.kind == "structure":
        return _write_structure(d, tag)
    if d.kind == "pot":
        if not any(d.changed(key) for key in _SIDES):
            return d.state
        named = d.data_version >= _NAMED_SHERDS
        if "sherds" in tag and not isinstance(tag["sherds"], TagCompound if named else TagList):
            raise NBTError("The pot decorations do not match the chunk version.")
        sides = _child(tag, "sherds") if named else TagCompound()
        for side in _SIDES:
            if not d.changed(side):
                continue
            value = d.fields[side]
            if value == _BRICK:
                sides.pop(side, None)
            elif value in _SHERDS:
                sides[side] = TagString(value)
            else:
                raise NBTError("Choose a pottery sherd or brick.")
        tag["sherds"] = sides if named else TagList([TagString(d.fields[k]) for k in _SIDES], TAG_STRING)
    elif d.kind == "jukebox" and d.changed("record"):
        record = d.fields["record"]
        if record:
            if record not in _DISCS or record == "minecraft:music_disc_flurry" and d.data_version < 5136:
                raise NBTError("Choose a music disc available in this version.")
            stack = _child(tag, "RecordItem")
            stack["id"] = TagString(record)
            stack.setdefault("count", TagInt(1))
            tag["RecordItem"] = stack
        else:
            tag.pop("RecordItem", None)
        tag.pop("ticks_since_song_started", None)
        tag.pop("playlist_position", None)
        return d.state.with_properties(has_record="true" if record else "false")
    elif d.kind == "hive":
        if d.changed("bees"):
            count = d.number("bees", 0, 3)
            bees = TagList(tag.get("bees", [])[:count], TAG_COMPOUND)
            while len(bees) < count:
                bees.append(TagCompound({
                    "entity_data": TagCompound({"id": TagString("minecraft:bee")}),
                    "ticks_in_hive": TagInt(0), "min_ticks_in_hive": TagInt(600),
                }))
            tag["bees"] = bees
        if d.changed("honey"):
            return d.state.with_properties(honey_level=str(d.number("honey", 0, 5)))
    return d.state
