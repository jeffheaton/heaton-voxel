"""Shared sparse item lists and the player's inventory, equipment and ender chest."""

from __future__ import annotations

import re

from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_END, TagByte, TagCompound, TagInt, TagList,
    TagString, encode,
)
from ..schem.support import _copy_tag

# PlayerEquipmentFix ran after the corresponding change for mobs (4301).
# The player file can be older than the world it lives in.
_EQUIPMENT_VERSION = 4312
_EQUIPMENT = {103: "head", 102: "chest", 101: "legs", 100: "feet", 150: "offhand"}
_PLAYER_SLOTS = (*range(36), *_EQUIPMENT)
_ENDER_SLOTS = tuple(range(27))
_ITEM_ID = re.compile(r"(?:[a-z0-9_.-]+:)?[a-z0-9_.-]+(?:/[a-z0-9_.-]+)*")


def _slot(entry: TagCompound, field: str) -> int:
    slot = entry.get("Slot", 0)
    if not isinstance(slot, int) or not -128 <= slot <= 255:
        raise NBTError(f"{field} Slot must fit a byte.")
    return slot & 255  # The unsigned slot 150 is stored as -106b.


def _check_selected(selected: int) -> None:
    if not isinstance(selected, int) or isinstance(selected, bool) or not 0 <= selected <= 8:
        raise NBTError("Player SelectedItemSlot must be a hotbar index from 0 to 8.")


def _occupied(stack: TagCompound, slot: int, field: str) -> bool:
    if not isinstance(stack, TagCompound):
        raise NBTError(f"{field} slot {slot} stack must be a compound.")
    if not stack or stack.get("id") in ("", "air", "minecraft:air"):
        return False
    if not isinstance(stack.get("id"), TagString):
        raise NBTError(f"{field} slot {slot} stack needs a string id.")
    count = stack.get("count", stack.get("Count", TagInt(1)))
    if not isinstance(count, (TagByte, TagInt)):
        raise NBTError(f"{field} slot {slot} stack count must be a byte or int.")
    return count > 0


def _entries(owner: TagCompound, field: str) -> dict[int, TagCompound]:
    entries = owner.get(field, TagList())
    if not isinstance(entries, TagList) or entries.element_type not in (TAG_COMPOUND, TAG_END):
        raise NBTError(f"{field} must be a list of compounds.")
    by_slot: dict[int, TagCompound] = {}
    for entry in entries:
        if not isinstance(entry, TagCompound):
            raise NBTError(f"{field} entries must be compounds.")
        by_slot[_slot(entry, field)] = entry  # Last entry wins.
    return by_slot


def _edited_entries(owner: TagCompound, field: str, changed: set[int],
                    slots: dict[int, TagCompound]) -> TagList:
    """Patch a sparse list without reordering or rewriting unrelated entries."""
    entries = TagList(element_type=TAG_COMPOUND)
    seen = set()
    for entry in owner.get(field, ()):
        index = _slot(entry, field)
        if index not in changed:
            entries.append(entry)
            continue
        if index in seen:
            raise NBTError(f"{field} slot {index} occurs more than once.")
        seen.add(index)
        if index in slots:
            item = _copy_tag(slots[index])
            # Keep the position and encoding of the original Slot.
            entries.append(TagCompound({
                key: entry[key] if key == "Slot" else item[key]
                for key in entry if key == "Slot" or key in item
            } | item))
    for index in sorted(changed - seen):
        if index in slots:
            signed = index if index < 128 else index - 256
            entries.append(TagCompound({"Slot": TagByte(signed)} | _copy_tag(slots[index])))
    return entries


class ItemInventory:
    """Detached item stacks kept in their owning player or chunk's format."""

    def __init__(self, data_version: int | None):
        self.data_version = data_version
        self.slots: dict[int, TagCompound] = {}

    @property
    def legacy_counts(self) -> bool:
        """Whether stacks use Count bytes and tag instead of count and components."""
        return self.data_version is not None and self.data_version < 3818

    @staticmethod
    def stack_size_override(item: TagCompound) -> int | None:
        """A custom stack limit, None for the registry default or 0 for an invalid limit."""
        parts = item.get("components")
        if not isinstance(parts, TagCompound):
            return None
        if "!minecraft:max_stack_size" in parts or "!max_stack_size" in parts:
            return 1
        limit = parts.get("minecraft:max_stack_size", parts.get("max_stack_size"))
        if limit is None:
            return None
        return int(limit) if isinstance(limit, int) and 1 <= limit <= 99 else 0

    @staticmethod
    def _add(slots: dict[int, TagCompound], field: str, slot: int, stack: TagCompound | None) -> None:
        if stack is not None and _occupied(stack, slot, field):
            item = _copy_tag(stack)
            item.pop("Slot", None)
            slots[slot] = item

    def _validate(self, field: str, slot: int, item: TagCompound) -> None:
        if (not _occupied(item, slot, field) or not _ITEM_ID.fullmatch(item["id"])
                or "Slot" in item):
            raise NBTError(f"Invalid stack in {field} slot {slot}. Remove the slot to empty it.")
        if self.legacy_counts:
            if not isinstance(item.get("Count"), TagByte) or "count" in item or "components" in item:
                raise NBTError("Older stacks need a Count byte and cannot hold components.")
        elif ("Count" in item or not isinstance(item.get("count", TagInt(1)), TagInt)
              or "tag" in item):
            raise NBTError("Stacks use count as an int and components for item data.")
        field = "tag" if self.legacy_counts else "components"
        if field in item and not isinstance(item[field], TagCompound):
            raise NBTError(f"Stack {field} must be a compound.")
        if item.get("count", item.get("Count", 1)) > 99:
            raise NBTError("Stack count cannot exceed 99.")

    def _changes(self, field: str, allowed: tuple[int, ...], before: dict[int, TagCompound],
                 current: dict[int, TagCompound], after: dict[int, TagCompound]) -> set[int]:
        if (before.keys() != current.keys()
                or any(encode(item) != encode(current[k]) for k, item in before.items())):
            raise NBTError(f"{field} changed since it was read.")
        changed = set(before) - set(after)
        for slot, item in after.items():
            if not isinstance(slot, int) or isinstance(slot, bool) or slot not in allowed:
                raise NBTError(f"Invalid {field} slot {slot}.")
            if not isinstance(item, TagCompound):
                raise NBTError(f"{field} slot {slot} stack must be a compound.")
            if slot not in before or encode(item) != encode(before[slot]):
                self._validate(field, slot, item)
                changed.add(slot)
        return changed


class PlayerInventory(ItemInventory):
    """Detached item stacks by unsigned slot number, without the Slot field.

    Hotbar 0..8, main storage 9..35, feet through head 100..103, offhand
    150 in slots. The separate ender_chest uses 0..26. Missing keys
    are empty. Edit a copy and pass both snapshots to
    MinecraftSave.set_player_inventory. The selected slot is zero-based.
    """

    def __init__(self, data_version: int | None, selected_slot: int = 0):
        super().__init__(data_version)
        self.selected_slot = selected_slot
        self.ender_chest: dict[int, TagCompound] = {}

    def copy(self) -> PlayerInventory:
        result = PlayerInventory(self.data_version, self.selected_slot)
        result.slots = {slot: _copy_tag(item) for slot, item in self.slots.items()}
        result.ender_chest = {slot: _copy_tag(item) for slot, item in self.ender_chest.items()}
        return result

    @staticmethod
    def _modern(player: TagCompound) -> bool:
        version = player.get("DataVersion")
        if version is not None and not isinstance(version, TagInt):
            raise NBTError("Player DataVersion must be an int.")
        return ("equipment" in player if version is None else version >= _EQUIPMENT_VERSION)

    @classmethod
    def _read(cls, player: TagCompound, *, equipped_only: bool = False) -> PlayerInventory:
        selected = player.get("SelectedItemSlot", 0)
        _check_selected(selected)
        modern = cls._modern(player)
        result = cls(player.get("DataVersion"), int(selected))
        gear = player.get("equipment", TagCompound()) if modern else TagCompound()
        if not isinstance(gear, TagCompound):
            raise NBTError("Player equipment must be a compound.")

        by_slot = _entries(player, "Inventory")
        carried = (selected,) if equipped_only else range(36)
        for slot in (*_EQUIPMENT, *carried):
            if modern and slot in _EQUIPMENT:
                stack = gear.get(_EQUIPMENT[slot])
            else:
                stack = by_slot.get(slot)
            cls._add(result.slots, "Inventory", slot, stack)
        if not equipped_only:
            chest = _entries(player, "EnderItems")
            for slot in _ENDER_SLOTS:
                cls._add(result.ender_chest, "EnderItems", slot, chest.get(slot))
        return result

    def _equipment(self) -> TagCompound:
        return TagCompound({key: self.slots[slot]
                            for slot, key in (*_EQUIPMENT.items(), (self.selected_slot, "mainhand"))
                            if slot in self.slots})

    def _apply(self, player: TagCompound, after: PlayerInventory) -> bool:
        current = self._read(player)
        if self.data_version != current.data_version or self.selected_slot != current.selected_slot:
            raise NBTError("The player inventory changed since it was read.")
        if self.data_version != after.data_version:
            raise NBTError("Cannot change the player's data version.")
        _check_selected(after.selected_slot)
        changed = self._changes("Inventory", _PLAYER_SLOTS, self.slots, current.slots, after.slots)
        chest = self._changes("EnderItems", _ENDER_SLOTS, self.ender_chest,
                              current.ender_chest, after.ender_chest)

        # Plan only the affected containers. Retain unknown slots, ordering,
        # untouched stack bytes, and any unrelated keys in equipment.
        modern = self._modern(player)
        worn = changed.intersection(_EQUIPMENT) if modern else set()
        carried = changed - worn
        patch = TagCompound()
        if carried:
            patch["Inventory"] = _edited_entries(player, "Inventory", carried, after.slots)
        if chest:
            patch["EnderItems"] = _edited_entries(player, "EnderItems", chest, after.ender_chest)
        if worn:
            gear = TagCompound(player.get("equipment", {}))
            for slot in sorted(worn):
                if slot in after.slots:
                    gear[_EQUIPMENT[slot]] = _copy_tag(after.slots[slot])
                else:
                    gear.pop(_EQUIPMENT[slot], None)
            patch["equipment"] = gear
        if self.selected_slot != after.selected_slot:
            patch["SelectedItemSlot"] = TagInt(after.selected_slot)
        if not patch:
            return False
        original = TagCompound({key: player[key] for key in patch if key in player})
        if encode(patch) == encode(original):
            return False
        player.update(patch)
        return True
