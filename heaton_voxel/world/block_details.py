"""Lossless drafts for block entities and item components.

Read from a state and an optional detached compound. Build returns a new
pair and never modifies the input. Only changed fields are encoded, so
opening an editor cannot flatten text components or discard mod data.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from ..blocks import BlockState
from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_STRING, TagByte, TagCompound, TagInt, TagList,
    TagShort, TagString, encode,
)
from ..schem.support import _copy_tag
from .dimension import Dimension

DYES = tuple(("white orange magenta light_blue yellow lime pink gray light_gray "
              "cyan purple blue brown green red black").split())
PATTERNS = tuple("minecraft:" + name for name in (
    "base border bricks circle creeper cross curly_border diagonal_left diagonal_right "
    "diagonal_up_left diagonal_up_right flow flower globe gradient gradient_up guster "
    "half_horizontal half_horizontal_bottom half_vertical half_vertical_right mojang piglin "
    "rhombus skull small_stripes square_bottom_left square_bottom_right square_top_left "
    "square_top_right straight_cross stripe_bottom stripe_center stripe_downleft stripe_downright "
    "stripe_left stripe_middle stripe_right stripe_top triangle_bottom triangle_top "
    "triangles_bottom triangles_top").split())
EFFECTS = tuple("minecraft:" + name for name in "speed haste resistance jump_boost strength regeneration".split())
_MODES = {"impulse": "command_block", "chain": "chain_command_block", "repeating": "repeating_command_block"}
_KINDS = {
    "spawner": "spawner", "beacon": "beacon", "lectern": "lectern", "jukebox": "jukebox",
    "decorated_pot": "pot", "beehive": "hive", "bee_nest": "hive", "structure_block": "structure",
    "shield": "shield", "written_book": "book", "writable_book": "book",
    **dict.fromkeys(_MODES.values(), "command"),
}
_TIMERS = {
    "delay": ("Delay", 20, -1), "min_delay": ("MinSpawnDelay", 200, 0),
    "max_delay": ("MaxSpawnDelay", 800, 0), "count": ("SpawnCount", 4, 1),
    "range": ("SpawnRange", 4, 0), "player_range": ("RequiredPlayerRange", 16, 0),
    "max_nearby": ("MaxNearbyEntities", 6, 1),
}
_BASE = {"minecraft:" + metal + "_block" for metal in ("iron", "gold", "diamond", "emerald", "netherite")}


def text(tag: Any) -> str:
    """Literal part of a component, without interpreting its actions."""
    if isinstance(tag, str):
        return str(tag)
    if isinstance(tag, TagList):
        return "".join(text(child) for child in tag)
    if isinstance(tag, TagCompound):
        return text(tag.get("", tag.get("text", tag.get("translate")))) + text(tag.get("extra"))
    return ""


def _child(tag: TagCompound, key: str) -> TagCompound:
    value = tag.get(key, TagCompound())
    if not isinstance(value, TagCompound):
        raise NBTError(f"Malformed {key} compound.")
    return value


def _list(tag: TagCompound, key: str) -> TagList:
    value = tag.get(key, TagList())
    if not isinstance(value, TagList):
        raise NBTError(f"Malformed {key} list.")
    return value


def _id(name: str) -> str:
    if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", name):
        raise NBTError("Use a namespaced identifier.")
    return name


def _component(part: TagCompound, key: str) -> str:
    full = "minecraft:" + key
    if key in part and full in part:
        raise NBTError(f"Ambiguous {key} component.")
    return key if key in part else full


def _dye(name: str) -> TagString:
    if name not in DYES:
        raise NBTError("Choose a dye color.")
    return TagString(name)


def _integer(value: str, low: int, high: int, label: str) -> int:
    if not re.fullmatch(r"[+-]?[0-9]{1,10}", value) or not low <= int(value) <= high:
        raise NBTError(f"Enter a whole number from {low} to {high} for {label}.")
    return int(value)


def _bool(tag: TagCompound, key: str, default: bool = False) -> str:
    return "true" if tag.get(key, default) else "false"


@dataclass
class DetailRow:
    """An ordered item with its original metadata attached across reordering."""
    id: str
    value: str
    original: TagCompound | None = None


class BlockDetails:
    """A draft for one block or a shield or book stack in an inventory."""

    def __init__(self, state: BlockState, tag: TagCompound, data_version: int, beacon_levels: int):
        self.state = state
        self.kind = self.kind_for(state.name)
        if not self.kind:
            raise NBTError("This block has no specialized editor.")
        self.data_version = data_version
        self.beacon_levels = beacon_levels
        self.fields: dict[str, str] = {}
        self.rows: list[DetailRow] = []
        self._source = _copy_tag(tag)
        self._original: dict[str, str] = {}
        self._rows: list[tuple[str, str, DetailRow]] = []

    @staticmethod
    def kind_for(name: str) -> str:
        name = name.removeprefix("minecraft:")
        if ":" in name:
            return ""
        if name.endswith("_sign"):
            return "sign"
        if name.endswith("_banner"):
            return "banner"
        return _KINDS.get(name, "")

    @staticmethod
    def beacon_levels_at(dim: Dimension, x: int, y: int, z: int) -> int:
        """Count complete, contiguous mineral layers below the beacon."""
        for depth in range(1, 5):
            for bx in range(x - depth, x + depth + 1):
                for bz in range(z - depth, z + depth + 1):
                    chunk = dim.blocks(bx >> 4, bz >> 4)
                    if (chunk is None or not chunk.min_y <= y - depth <= chunk.max_y
                            or chunk.get(bx & 15, y - depth, bz & 15).name not in _BASE):
                        return depth - 1
        return 4

    @classmethod
    def read(cls, state: BlockState, tag: TagCompound | None, data_version: int,
             beacon_levels: int = 0) -> BlockDetails:
        tag = tag if tag is not None else TagCompound()
        d = cls(state, tag, data_version, beacon_levels)
        f = d.fields
        name = state.name.removeprefix("minecraft:")
        if d.kind == "sign":
            for side in ("front", "back"):
                face = _child(tag, side + "_text")
                messages = _list(face, "messages")
                if len(messages) not in (0, 4):
                    raise NBTError("A sign face must have four messages.")
                for n in range(4):
                    f[side + str(n)] = text(messages[n]) if messages else ""
                f[side + "_color"] = str(face.get("color", "black"))
                f[side + "_glow"] = _bool(face, "has_glowing_text")
            f["waxed"] = _bool(tag, "is_waxed")
        elif d.kind in ("banner", "shield"):
            shield = d.kind == "shield"
            part = _child(tag, "components") if shield else tag
            f["base"] = (str(part.get(_component(part, "base_color"), "none")) if shield
                         else name.removesuffix("_banner").removesuffix("_wall"))
            for layer in _list(part, _component(part, "banner_patterns") if shield else "patterns"):
                if not isinstance(layer, TagCompound):
                    raise NBTError("Invalid banner layer.")
                d.rows.append(DetailRow(str(layer.get("pattern", "")), str(layer.get("color", "")), _copy_tag(layer)))
        elif d.kind == "spawner":
            # A newly placed cage can be empty. Selecting a pig is an edit,
            # and changing a timer alone must not populate the cage.
            f["entity"] = str(_child(_child(tag, "SpawnData"), "entity").get("id", ""))
            for key, (stored, default, _) in _TIMERS.items():
                f[key] = str(tag.get(stored, default))
            for entry in _list(tag, "SpawnPotentials"):
                if not isinstance(entry, TagCompound):
                    raise NBTError("Invalid spawn entry.")
                entity = _child(_child(entry, "data"), "entity")
                d.rows.append(DetailRow(str(entity.get("id", "")), str(entry.get("weight", 1)), _copy_tag(entry)))
        elif d.kind == "command":
            f["mode"] = next(mode for mode, block in _MODES.items() if block == name)
            f["command"] = str(tag.get("Command", ""))
            f["conditional"] = state.properties.get("conditional", "false")
            f["auto"] = _bool(tag, "auto")
            f["track_output"] = _bool(tag, "TrackOutput", True)
            f["output"] = text(tag.get("LastOutput"))
        elif d.kind == "beacon":
            f["primary"] = str(tag.get("primary_effect", ""))
            f["secondary"] = str(tag.get("secondary_effect", ""))
            f["name"] = text(tag.get("CustomName"))
        else:
            from .block_extras import read_extra
            read_extra(d, tag)
        d._original = dict(f)
        d._rows = [(r.id, r.value, r) for r in d.rows]
        return d

    @property
    def block_entity_id(self) -> str:
        """The storage id for a newly placed block without saved data."""
        if self.kind in ("book", "shield"):
            raise NBTError("An inventory item has no block entity.")
        name = self.state.name.removeprefix("minecraft:")
        if self.kind == "sign":
            return "minecraft:hanging_sign" if name.endswith("_hanging_sign") else "minecraft:sign"
        return "minecraft:" + {"banner": "banner", "spawner": "mob_spawner", "command": "command_block",
                               "hive": "beehive"}.get(self.kind, name)

    def matches(self, tag: TagCompound | None) -> bool:
        """Compare a live block entity with the snapshot this draft came from."""
        return encode(self._source) == encode(tag if tag is not None else TagCompound())

    def changed(self, key: str) -> bool:
        return self.fields[key] != self._original[key]

    def flag(self, key: str) -> bool:
        if self.fields[key] not in ("true", "false"):
            raise NBTError(f"Invalid {key} flag.")
        return self.fields[key] == "true"

    def number(self, key: str, low: int, high: int) -> int:
        return _integer(self.fields[key], low, high, key)

    def _face(self, tag: TagCompound, side: str) -> None:
        if not any(self.changed(key) for key in self.fields if key.startswith(side)):
            return
        face = _child(tag, side + "_text")
        tag[side + "_text"] = face
        for key in ("messages", "filtered_messages"):
            if key == "filtered_messages" and key not in face:
                continue
            lines = _list(face, key)
            if not lines:
                lines = TagList([TagString("") for _ in range(4)], element_type=TAG_STRING)
            if lines.element_type not in (TAG_COMPOUND, TAG_STRING) or len(lines) != 4:
                raise NBTError("Cannot safely edit the sign text.")
            for i in range(4):
                field = side + str(i)
                if not self.changed(field):
                    continue
                value = self.fields[field]
                if "\n" in value or "\r" in value:
                    raise NBTError("Use one line per sign field.")
                if lines.element_type == TAG_STRING:
                    lines[i] = TagString(value)
                else:
                    line = lines[i]
                    line["" if "" in line else "text"] = TagString(value)
                    for old in ("extra", "translate", "with", "fallback", "score", "selector", "keybind", "nbt"):
                        line.pop(old, None)
            face[key] = lines
        if self.changed(side + "_color"):
            face["color"] = _dye(self.fields[side + "_color"])
        if self.changed(side + "_glow"):
            face["has_glowing_text"] = TagByte(int(self.flag(side + "_glow")))

    def build(self) -> tuple[BlockState, TagCompound]:
        """Validate the draft and encode a fresh state and compound."""
        f = self.fields
        if f.keys() != self._original.keys():
            raise NBTError("The draft fields have changed shape.")
        state, tag = self.state, _copy_tag(self._source)
        changed_rows = len(self._rows) != len(self.rows) or any(
            (row.id, row.value) != (key, value) or row is not old
            for (key, value, old), row in zip(self._rows, self.rows))
        if not changed_rows and f == self._original:
            return state, tag
        if self.kind == "sign":
            self._face(tag, "front")
            self._face(tag, "back")
            if self.changed("waxed"):
                tag["is_waxed"] = TagByte(int(self.flag("waxed")))
        elif self.kind in ("banner", "shield"):
            shield = self.kind == "shield"
            part = _child(tag, "components") if shield else tag
            if shield:
                tag["components"] = part
            if self.changed("base"):
                if shield:
                    if f["base"] == "none":
                        part.pop(_component(part, "base_color"), None)
                    else:
                        part[_component(part, "base_color")] = _dye(f["base"])
                else:
                    suffix = "_wall_banner" if state.name.endswith("_wall_banner") else "_banner"
                    state = BlockState("minecraft:" + _dye(f["base"]) + suffix, state.properties)
            if changed_rows:
                if len(self.rows) > 6:
                    raise NBTError("Choose up to six banner layers.")
                layers = TagList(element_type=TAG_COMPOUND)
                for row in self.rows:
                    layer = _copy_tag(row.original) if row.original is not None else TagCompound()
                    layer["pattern"] = TagString(_id(row.id))
                    layer["color"] = _dye(row.value)
                    layers.append(layer)
                part[_component(part, "banner_patterns") if shield else "patterns"] = layers
        elif self.kind == "spawner":
            if self.number("min_delay", 0, 32767) > self.number("max_delay", 0, 32767):
                raise NBTError("Minimum delay must not exceed maximum delay.")
            for key, (stored, _, minimum) in _TIMERS.items():
                if self.changed(key):
                    tag[stored] = TagShort(self.number(key, minimum, 32767))
            if self.changed("entity"):
                data = _child(tag, "SpawnData")
                entity = _child(data, "entity")
                entity["id"] = TagString(_id(f["entity"]))
                data["entity"] = entity
                tag["SpawnData"] = data
            if changed_rows:
                entries = TagList(element_type=TAG_COMPOUND)
                total = 0
                for row in self.rows:
                    entry = _copy_tag(row.original) if row.original is not None else TagCompound()
                    data = _child(entry, "data")
                    entity = _child(data, "entity")
                    entity["id"] = TagString(_id(row.id))
                    data["entity"] = entity
                    entry["data"] = data
                    weight = _integer(row.value, 1, 2147483647 - total, "weight")
                    total += weight
                    entry["weight"] = TagInt(weight)
                    entries.append(entry)
                if entries:
                    tag["SpawnPotentials"] = entries
                else:
                    tag.pop("SpawnPotentials", None)
        elif self.kind == "command":
            if f["mode"] not in _MODES:
                raise NBTError("Choose a command block mode.")
            if self.changed("mode"):
                state = BlockState("minecraft:" + _MODES[f["mode"]], state.properties)
            if self.changed("conditional"):
                self.flag("conditional")
                state = state.with_properties(conditional=f["conditional"])
            if self.changed("command"):
                tag["Command"] = TagString(f["command"])
            for key, prop in (("auto", "auto"), ("track_output", "TrackOutput")):
                if self.changed(key):
                    tag[prop] = TagByte(int(self.flag(key)))
        elif self.kind == "beacon":
            primary, secondary = f["primary"], f["secondary"]
            if self.changed("primary") or self.changed("secondary"):
                if primary and (primary not in EFFECTS[:5] or EFFECTS.index(primary) // 2 + 1 > self.beacon_levels):
                    raise NBTError("The pyramid does not support that primary effect.")
                if secondary and (not primary or self.beacon_levels < 4 or secondary not in (primary, EFFECTS[5])):
                    raise NBTError("A secondary effect requires four layers and a primary effect.")
                for key in ("primary", "secondary"):
                    if f[key]:
                        tag[key + "_effect"] = TagString(f[key])
                    else:
                        tag.pop(key + "_effect", None)
            if self.changed("name"):
                if f["name"]:
                    tag["CustomName"] = TagString(f["name"])
                else:
                    tag.pop("CustomName", None)
        else:
            from .block_extras import write_extra
            state = write_extra(self, tag, changed_rows)
        encode(tag)
        return state, tag
