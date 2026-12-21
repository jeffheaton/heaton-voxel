"""Nested item inventories. A child edit returns one detached replacement
stack. Only the parent inventory's writer ever changes the world.
"""

from __future__ import annotations

from copy import copy
from fractions import Fraction
from typing import Callable

from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_END, TAG_STRING, TagCompound, TagInt,
    TagList, TagString, encode,
)
from ..schem.support import _copy_tag
from .containers import ContainerInventory, StorageInventory, _kind
from .entity_inventory import VehicleInventory
from .inventory import _edited_entries, _entries, _occupied

_StackSize = Callable[[str], int | None]


def _component(parts: TagCompound, name: str) -> str:
    full = "minecraft:" + name
    if full in parts and name in parts:
        raise NBTError(f"Duplicate component {full}.")
    return name if name in parts else full


def _compound(owner: TagCompound, key: str) -> TagCompound:
    value = owner.get(key, TagCompound())
    if not isinstance(value, TagCompound):
        raise NBTError(f"{key} must be a compound.")
    return value


def _bundle(name: str) -> bool:
    name = name.removeprefix("minecraft:")
    return name == "bundle" or (":" not in name and name.endswith("_bundle"))


def _template(value) -> TagCompound:
    # ItemStackTemplate's string shorthand and the NBT mixed-list wrapper.
    if isinstance(value, TagCompound) and len(value) == 1 and "" in value:
        value = value[""]
    if isinstance(value, TagString):
        value = TagCompound({"id": value})
    if not isinstance(value, TagCompound) or "Slot" in value or not _occupied(value, 0, "Nested"):
        raise NBTError("Invalid nested item stack.")
    return value


def _component_index(entry: TagCompound) -> int:
    index = entry.get("slot")
    if not isinstance(index, TagInt) or not 0 <= index <= 255:
        raise NBTError("A container component needs an integer slot from 0 to 255.")
    return index


class NestedInventory(StorageInventory):
    """An item stack's own slots. Bundle slots encode order and compact on save."""

    @staticmethod
    def can_open(stack: TagCompound, data_version: int | None) -> bool:
        if not isinstance(stack, TagCompound) or not isinstance(stack.get("id"), TagString):
            return False
        name = stack["id"]
        if (_bundle(name) or ContainerInventory.capacity_for(name)
                or VehicleInventory.capacity_for(name)):
            return True
        if data_version is not None and data_version < 3818:
            tag = stack.get("tag")
            block = tag.get("BlockEntityTag") if isinstance(tag, TagCompound) else None
            return isinstance(block, TagCompound) and "Items" in block
        parts = stack.get("components")
        return isinstance(parts, TagCompound) and any(
            k.removeprefix("minecraft:") in ("container", "container_loot", "bundle_contents")
            for k in parts)

    @classmethod
    def read(cls, stack: TagCompound, data_version: int | None) -> NestedInventory:
        """Open a detached stack using the data version of its owning inventory."""
        if not cls.can_open(stack, data_version):
            raise NBTError("This item has no supported inventory.")
        return cls(stack, data_version)

    def __init__(self, stack: TagCompound, data_version: int | None):
        name = stack["id"]
        legacy = data_version is not None and data_version < 3818
        root = "tag" if legacy else "components"
        parts = _compound(stack, root)
        vehicle = VehicleInventory.capacity_for(name)
        self.is_bundle = _bundle(name) or (not legacy and _component(parts, "bundle_contents") in parts)
        capacity = 99 if self.is_bundle else (vehicle or ContainerInventory.capacity_for(name) or 256)
        super().__init__(data_version, name, capacity)
        self._stack = _copy_tag(stack)
        self._path: tuple[str, ...] = (root,)
        if self.is_bundle:
            self._key = "Items" if legacy else _component(parts, "bundle_contents")
        elif vehicle:
            self._path = (root, "EntityTag" if legacy else _component(parts, "entity_data"))
            self._key = "Items"
        elif legacy:
            self._path = (root, "BlockEntityTag")
            self._key = "item" if _kind(name) == "decorated_pot" else "Items"
        else:
            self._key = _component(parts, "container")
        owner = self._owner(stack)
        if vehicle and not self.is_bundle and "id" in owner:
            vehicle_id = owner["id"]
            if not isinstance(vehicle_id, TagString) or VehicleInventory.capacity_for(vehicle_id) != vehicle:
                raise NBTError("The vehicle item's entity data has a different cargo capacity.")
        if ("LootTable" in owner or (not legacy and _component(parts, "container_loot") in parts)):
            self.read_only_reason = "Unopened loot. Generate the contents in Minecraft before editing."
            return
        if self.is_bundle:
            items = owner.get(self._key, TagList())
            if (not isinstance(items, TagList) or items.element_type not in (TAG_COMPOUND, TAG_END, TAG_STRING)
                    or len(items) > capacity):
                raise NBTError("Invalid bundle item list.")
            for index, item in enumerate(items):
                self.slots[index] = _copy_tag(_template(item))
        elif self._key == "item":
            self._add(self.slots, self._key, 0, owner.get(self._key))
        elif self._key == "Items":
            entries = _entries(owner, self._key)
            for index in range(capacity):
                self._add(self.slots, self._key, index, entries.get(index))
        else:
            items = owner.get(self._key, TagList())
            if (not isinstance(items, TagList) or items.element_type not in (TAG_COMPOUND, TAG_END)
                    or len(items) > 256):
                raise NBTError("Invalid container component.")
            for entry in items:
                index = _component_index(entry)
                if index < capacity:
                    self.slots[index] = _copy_tag(_template(entry.get("item")))

    def _owner(self, stack: TagCompound, *, create: bool = False) -> TagCompound:
        owner = stack
        for key in self._path:
            if create and key not in owner:
                owner[key] = TagCompound()
            owner = _compound(owner, key)
        return owner

    def copy(self) -> NestedInventory:
        result = copy(self)
        result.slots = {slot: _copy_tag(item) for slot, item in self.slots.items()}
        return result

    def accepts(self, index: int, item_id: str) -> bool:
        if self.is_bundle and _kind(item_id) == "shulker_box":
            return False
        return super().accepts(index, item_id)

    def bundle_weight(self, max_stack_size: _StackSize) -> Fraction:
        """Exact fraction of a full bundle. The caller supplies registry limits."""
        if not self.is_bundle:
            raise NBTError("This inventory is not a bundle.")

        def weight(item: TagCompound, depth: int) -> Fraction:
            if depth > 64:
                raise NBTError("Too many nested bundles.")
            item_id = item["id"]
            count = int(item.get("count", item.get("Count", 1)))
            parts = _compound(item, "tag" if self.legacy_counts else "components")
            removed = not self.legacy_counts and (
                "!bundle_contents" in parts or "!minecraft:bundle_contents" in parts)
            if not removed and (_bundle(item_id) or (
                    not self.legacy_counts and _component(parts, "bundle_contents") in parts)):
                key = "Items" if self.legacy_counts else _component(parts, "bundle_contents")
                children = parts.get(key, TagList())
                if not isinstance(children, TagList):
                    raise NBTError("Invalid nested bundle.")
                total = Fraction(1, 16)
                for child in children:
                    total += weight(_template(child), depth + 1)
                return total * count
            if self.legacy_counts:
                bees = _compound(parts, "BlockEntityTag").get("Bees")
            else:
                bees = parts.get(_component(parts, "bees"))
            if bees is not None and not isinstance(bees, TagList):
                raise NBTError("Invalid bee list.")
            if bees:
                return Fraction(count)
            limit = None if self.legacy_counts else self.stack_size_override(item)
            if limit is None:
                limit = max_stack_size(item_id if ":" in item_id else "minecraft:" + item_id)
            if not isinstance(limit, int) or not 1 <= limit <= 99:
                raise NBTError(f"Unknown stack size for {item_id}.")
            return Fraction(count, limit)

        result = Fraction(0)
        for stack in self.slots.values():
            result += weight(stack, 0)
        return result

    def with_contents(self, after: NestedInventory, *,
                      max_stack_size: _StackSize | None = None) -> TagCompound:
        """Return a replacement for this parent stack. Both inputs stay detached.
        Bundle edits require the owning game's item stack sizes.
        """
        current = self.read(self._stack, self.data_version)
        if encode(self._stack) != encode(after._stack) or self.is_bundle != after.is_bundle:
            raise NBTError("The nested inventories belong to different items.")
        changed = current._checked_changes(self, after)
        result = _copy_tag(self._stack)
        if not changed:
            return result
        owner = current._owner(result, create=True)
        key = current._key
        if not current.legacy_counts:
            parts = result["components"]
            component = current._path[1] if len(current._path) > 1 else key
            short = component.removeprefix("minecraft:")
            # An explicit removal and a value for the same component cannot coexist.
            parts.pop("!" + short, None)
            parts.pop("!minecraft:" + short, None)
        if current.is_bundle:
            if max_stack_size is None:
                raise NBTError("Bundle edits require item stack sizes.")
            if after.bundle_weight(max_stack_size) > 1:
                raise NBTError("The bundle is too full. Remove items or reduce a quantity.")
            owner[key] = TagList([_copy_tag(after.slots[i]) for i in sorted(after.slots)],
                                 element_type=TAG_COMPOUND)
        elif key == "item":
            if 0 in after.slots:
                owner[key] = _copy_tag(after.slots[0])
            else:
                owner.pop(key, None)
        elif key == "Items":
            if not current.legacy_counts and "id" not in owner:
                # Before BoatSplitFix each wood had its own item but the
                # spawned boats shared one entity id and a Type field.
                name = current.storage_id.removeprefix("minecraft:")
                if (current.data_version is not None and current.data_version < 4067
                        and name.endswith(("_chest_boat", "_chest_raft"))):
                    owner["id"] = TagString("minecraft:chest_boat")
                    owner.setdefault("Type", TagString(name.rsplit("_chest_", 1)[0]))
                else:
                    owner["id"] = current.storage_id
            owner[key] = _edited_entries(owner, key, changed, after.slots)
        else:
            entries = TagList(element_type=TAG_COMPOUND)
            seen: set[int] = set()
            for entry in owner.get(key, ()):
                index = _component_index(entry)
                if index not in changed:
                    entries.append(entry)
                    continue
                if index in seen:
                    raise NBTError(f"Container slot {index} occurs more than once.")
                seen.add(index)
                if index in after.slots:
                    entry["item"] = _copy_tag(after.slots[index])
                    entries.append(entry)
            for index in sorted(changed - seen):
                if index in after.slots:
                    entries.append(TagCompound({"slot": TagInt(index), "item": _copy_tag(after.slots[index])}))
            if len(entries) > 256:
                raise NBTError("Too many entries in container component.")
            owner[key] = entries
        encode(result)
        return result
