"""Detached inventories for block containers. A double chest is one edit."""

from __future__ import annotations

import math
from copy import copy
from dataclasses import dataclass

from ..blocks import BlockState, Blocks
from .. import compatibility
from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_END, TagCompound, TagInt, TagIntArray,
    TagList, TagShort, TagString, encode,
)
from ..schem.support import _copy_tag
from ._state import SaveState
from .dimension import Dimension
from .inventory import ItemInventory, _edited_entries, _entries

_Cell = tuple[int, int, int]
_SIZES = {
    "chest": 27, "trapped_chest": 27, "barrel": 27, "shulker_box": 27,
    "dispenser": 9, "dropper": 9, "crafter": 9, "hopper": 5, "brewing_stand": 5,
    "furnace": 3, "blast_furnace": 3, "smoker": 3, "shelf": 3,
    "chiseled_bookshelf": 6, "campfire": 4, "decorated_pot": 1,
}
_CLOCKWISE = {"north": (1, 0), "east": (0, 1), "south": (-1, 0), "west": (0, -1)}
_BOOKS = {"book", "writable_book", "written_book", "enchanted_book", "knowledge_book"}
_CAMPFIRE_FOOD = {"potato", "beef", "chicken", "cod", "mutton", "porkchop", "rabbit", "salmon", "kelp"}


def _kind(block: str) -> str:
    """The block entity id, without its namespace."""
    name = block.removeprefix("minecraft:")
    if ":" in name:
        return ""
    if name == "copper_chest" or name.endswith("_copper_chest"):
        return "chest"
    if name.endswith("_shulker_box"):
        return "shulker_box"
    if name.endswith("_shelf"):
        return "shelf"
    if name == "soul_campfire":
        return "campfire"
    return name


@dataclass
class _Part:
    """Live references, held only while reading or planning a write."""
    at: _Cell
    blocks: Blocks
    data: TagCompound
    state: BlockState
    tag: TagCompound | None


def _part(dim: Dimension, at: _Cell, writing: bool) -> _Part:
    x, y, z = at
    cx, cz = x >> 4, z >> 4
    blocks = dim.writable_blocks(cx, cz) if writing else dim.blocks(cx, cz)
    chunk = dim.chunk(cx, cz)
    if blocks is None or chunk is None or chunk.data is None:
        raise NBTError(f"No chunk for the container at {at}.")
    state = blocks.get(x & 15, y, z & 15).canonical()
    kind = _kind(state.name)
    if kind not in _SIZES:
        raise NBTError(f"{state.name} at {at} has no supported block inventory.")
    data = chunk.data["Level"] if blocks.legacy else chunk.data
    entries = data.get("TileEntities" if blocks.legacy else "block_entities", TagList())
    if not isinstance(entries, TagList) or entries.element_type not in (TAG_END, TAG_COMPOUND):
        raise NBTError(f"Invalid block entity list at {at}.")
    found = None
    for tag in entries:
        if not isinstance(tag, TagCompound) or not all(isinstance(tag.get(k), int) for k in "xyz"):
            raise NBTError(f"Invalid block entity coordinates in chunk ({cx}, {cz}).")
        if (tag["x"], tag["y"], tag["z"]) != at:
            continue
        if found is not None:
            raise NBTError(f"Duplicate block entities at {at}.")
        if tag.get("id") not in (kind, "minecraft:" + kind):
            raise NBTError(f"Block entity at {at} does not match {state.name}.")
        found = tag
    return _Part(at, blocks, data, state, found)


def _parts(dim: Dimension, at: _Cell, writing: bool = False) -> tuple[_Part, ...]:
    part = _part(dim, at, writing)
    props = part.state.properties
    side = props.get("type", "single")
    if _kind(part.state.name) not in ("chest", "trapped_chest") or side == "single":
        return (part,)
    facing = props.get("facing", "north")
    if side not in ("left", "right") or facing not in _CLOCKWISE:
        raise NBTError(f"Invalid chest type or facing at {at}.")
    dx, dz = _CLOCKWISE[facing]
    x, y, z = at
    # ChestBlock.getBlockType gives RIGHT the first 27 slots.
    step = 1 if side == "left" else -1
    other = _part(dim, (x + dx * step, y, z + dz * step), writing)
    if (other.state.name != part.state.name or other.state.properties.get("facing") != facing
            or other.state.properties.get("type") != ("right" if side == "left" else "left")):
        raise NBTError(f"The double chest at {at} has no matching other half.")
    return (part, other) if side == "right" else (other, part)


class StorageInventory(ItemInventory):
    """Shared slot constraints for blocks, storage vehicles and nested items."""

    def __init__(self, data_version: int | None, storage_id: str, capacity: int):
        super().__init__(data_version)
        self.storage_id = storage_id
        self.capacity = capacity
        self.read_only_reason: str | None = None
        self.disabled_slots: tuple[int, ...] = ()

    def slot_limit(self, index: int) -> int:
        """Container limit before applying the item's own stack limit."""
        if not 0 <= index < self.capacity or index in self.disabled_slots:
            return 0
        kind = _kind(self.storage_id)
        if kind in ("campfire", "chiseled_bookshelf") or (kind == "brewing_stand" and index < 3):
            return 1
        return 99

    def accepts(self, index: int, item_id: str) -> bool:
        """Structural slot rules, without simulating recipes or fuel use."""
        if not self.slot_limit(index):
            return False
        kind = _kind(self.storage_id)
        item = item_id.removeprefix("minecraft:")
        if kind == "shulker_box":
            return _kind(item) != "shulker_box"
        if kind == "chiseled_bookshelf":
            return item in _BOOKS
        if kind == "campfire":
            return item in _CAMPFIRE_FOOD
        if kind == "brewing_stand" and index < 3:
            return item in ("potion", "splash_potion", "lingering_potion", "glass_bottle")
        return True

    def _checked_changes(self, before: StorageInventory, after: StorageInventory) -> set[int]:
        if self.read_only_reason:
            raise NBTError(self.read_only_reason)
        for other in (before, after):
            if (other.data_version != self.data_version or other.capacity != self.capacity
                    or other.storage_id != self.storage_id):
                raise NBTError("The inventory does not match this container.")
        changed = self._changes("Items", tuple(range(self.capacity)), before.slots,
                               self.slots, after.slots)
        for slot in changed:
            if slot in after.slots:
                stack = after.slots[slot]
                count = stack.get("count", stack.get("Count", 1))
                if not self.accepts(slot, stack["id"]) or count > self.slot_limit(slot):
                    raise NBTError(f"Invalid item or quantity in {self.storage_id} slot {slot + 1}.")
        return changed


class ContainerInventory(StorageInventory):
    """A block's slots, numbered from zero. A double chest has two positions
    in slot order. Edit a copy and pass both snapshots to set_container_inventory.
    """

    @staticmethod
    def capacity_for(block_name: str) -> int:
        """Slots per block, or zero for an unsupported block."""
        return _SIZES.get(_kind(block_name), 0)

    def __init__(self, dim: Dimension, parts: tuple[_Part, ...]):
        self.dimension = dim.name
        self.positions = tuple(part.at for part in parts)
        self.block_name = parts[0].state.name
        kind = _kind(self.block_name)
        size = _SIZES[kind]
        super().__init__(min(p.blocks.data_version for p in parts), self.block_name, size * len(parts))
        self.read_only_reason = dim.read_only
        self._identity = tuple((p.state, p.blocks.data_version, encode(p.tag) if p.tag is not None else None)
                               for p in parts)
        for i, part in enumerate(parts):
            if compatibility.is_newer(part.blocks.data_version):
                self.read_only_reason = compatibility.newer_reason(part.blocks.data_version)
            elif part.blocks.legacy or not part.blocks.finished:
                self.read_only_reason = "Containers in older or unfinished chunks are read-only."
            if self.legacy_counts != (part.blocks.data_version < 3818):
                self.read_only_reason = "Open both halves in Minecraft to upgrade their item formats."
            tag = part.tag
            if tag is None:
                continue
            if "LootTable" in tag:
                self.read_only_reason = (
                    "Unopened loot (" + str(tag["LootTable"]) + "). Open it in Minecraft first "
                    "to generate its items.")
                # Minecraft does not load stored stacks when loot is pending.
                continue
            if kind == "crafter" and "disabled_slots" in tag:
                disabled = tag["disabled_slots"]
                if not isinstance(disabled, TagIntArray) or any(n not in range(9) for n in disabled):
                    raise NBTError("Invalid crafter disabled_slots.")
                self.disabled_slots = tuple(disabled)
            if kind == "decorated_pot":
                self._add(self.slots, "item", 0, tag.get("item"))
            else:
                stacks = _entries(tag, "Items")
                for index in range(size):
                    self._add(self.slots, "Items", i * size + index, stacks.get(index))

    def copy(self) -> ContainerInventory:
        result = copy(self)
        result.slots = {slot: _copy_tag(item) for slot, item in self.slots.items()}
        return result

    def _matches(self, other: ContainerInventory) -> bool:
        return (self.dimension == other.dimension and self.block_name == other.block_name
                and self.positions == other.positions and self.capacity == other.capacity
                and self.data_version == other.data_version and self._identity == other._identity)


def _furnace_input(tag: TagCompound, kind: str, version: int, item: TagCompound | None) -> None:
    """Initialize a new input without giving it the previous recipe's progress."""
    old = _entries(tag, "Items").get(0)
    spent, total = (("CookTime", "CookTimeTotal") if version < 4181
                    else ("cooking_time_spent", "cooking_total_time"))
    # 26.2 writes shorts, 26.3 writes ints and scales time by fuel speed.
    scaled = version >= 5023
    number = TagInt if scaled else TagShort
    if old is not None and item is not None:
        def recipe(stack: TagCompound) -> bytes:
            return encode(TagCompound({k: v for k, v in stack.items() if k not in ("Slot", "Count", "count")}))

        if recipe(old) == recipe(item) and isinstance(tag.get(total), int) and tag[total] > 0:
            return
    tag[spent] = number(0)
    if item is None:
        return
    ticks = 200 if scaled or kind == "furnace" else 100
    if scaled:
        speed = tag.get("speed_multiplier", 1)
        if not isinstance(speed, (float, int)) or not math.isfinite(speed):
            raise NBTError("Invalid furnace speed_multiplier.")
        if speed > 0:
            if 200 / speed > 2147483647:
                raise NBTError("Invalid furnace cooking time.")
            ticks = math.ceil(200 / speed)
    tag[total] = number(ticks)


def _plan(part: _Part, kind: str, changed: set[int], slots: dict[int, TagCompound]) -> TagCompound:
    x, y, z = part.at
    tag = (TagCompound(part.tag) if part.tag is not None else TagCompound({
        "id": TagString("minecraft:" + kind), "x": TagInt(x), "y": TagInt(y), "z": TagInt(z),
    }))
    if kind in ("furnace", "smoker", "blast_furnace") and 0 in changed:
        _furnace_input(tag, kind, part.blocks.data_version, slots.get(0))
    if kind == "decorated_pot":
        if 0 in slots:
            tag["item"] = _copy_tag(slots[0])
        else:
            tag.pop("item", None)
    else:
        tag["Items"] = _edited_entries(tag, "Items", changed, slots)
    if kind == "campfire":
        # All vanilla campfire recipes take 600 ticks. Reset only changed food.
        for key in ("CookingTimes", "CookingTotalTimes"):
            old = tag.get(key, TagIntArray([0] * 4))
            if not isinstance(old, TagIntArray) or len(old) != 4:
                raise NBTError(f"Invalid campfire {key}.")
            times = TagIntArray(old)
            for index in changed:
                times[index] = 600 if index in slots and key == "CookingTotalTimes" else 0
            tag[key] = times
    return tag


def _store(part: _Part, tag: TagCompound, slots: dict[int, TagCompound]) -> None:
    # These two inventories also show their contents in block state.
    kind = _kind(part.state.name)
    if kind in ("chiseled_bookshelf", "brewing_stand"):
        props = part.state.properties
        books = kind == "chiseled_bookshelf"
        for index in range(6 if books else 3):
            key = f"slot_{index}_occupied" if books else f"has_bottle_{index}"
            props[key] = "true" if index in slots else "false"
        if props != part.state.properties:
            x, y, z = part.at
            part.blocks.set(x & 15, y, z & 15, BlockState(part.state.name, props))
    if part.tag is not None:
        part.tag.clear()
        part.tag.update(tag)
    else:
        entries = part.data.get("block_entities")
        if not entries:
            entries = TagList(element_type=TAG_COMPOUND)
            part.data["block_entities"] = entries
        entries.append(tag)


class ContainerOps(SaveState):
    def container_inventory(self, x: int, y: int, z: int, *, dimension: str | None = None) -> ContainerInventory:
        """Read a block container, including the matching half of a double chest."""
        dim = self.dimension(dimension)
        return ContainerInventory(dim, _parts(dim, (x, y, z)))

    def set_container_inventory(self, before: ContainerInventory, after: ContainerInventory) -> bool:
        """Stage one atomic slot edit, refusing stale blocks, tags or chest pairs."""
        self._refuse_read_only("edit containers in")
        dim = self.dimension(before.dimension)
        parts = _parts(dim, before.positions[0], writing=True)
        current = ContainerInventory(dim, parts)
        if current.read_only_reason:
            raise NBTError(current.read_only_reason)
        if not current._matches(before) or not current._matches(after):
            raise NBTError("The container changed since it was read.")
        changed = current._checked_changes(before, after)
        kind = _kind(current.block_name)
        plans = []
        size = _SIZES[kind]
        for i, part in enumerate(parts):
            start = i * size
            edits = {slot - start for slot in changed if start <= slot < start + size}
            if not edits:
                continue
            slots = {slot - start: item for slot, item in after.slots.items() if start <= slot < start + size}
            tag = _plan(part, kind, edits, slots)
            if encode(tag) != current._identity[i][2]:
                plans.append((part, tag, slots))
        for plan in plans:
            _store(*plan)
        return bool(plans)
