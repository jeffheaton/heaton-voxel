"""Inventory snapshots for one stored entity. Equipment precedes cargo."""

from __future__ import annotations

import math
from copy import copy
from typing import TypeVar

from .. import compatibility
from ..nbt import (
    NBTError, TAG_COMPOUND, TAG_END, TagByte, TagCompound, TagDouble, TagInt,
    TagList, TagString, encode,
)
from ..schem.support import _copy_tag
from .containers import StorageInventory
from .dimension import Dimension
from .inventory import _edited_entries, _entries

_Cell = tuple[int, int, int]


def _cell(tag: TagCompound) -> _Cell:
    pos = tag.get("Pos")
    if (not isinstance(pos, TagList) or len(pos) != 3
            or not all(isinstance(v, TagDouble) and math.isfinite(v)
                       and -2**31 <= v < 2**31 for v in pos)):
        raise NBTError("Entity Pos must be three finite doubles in block coordinate range.")
    return math.floor(pos[0]), math.floor(pos[1]), math.floor(pos[2])


_Snapshot = TypeVar("_Snapshot", bound="EntityInventory")


class EntityInventory(StorageInventory):
    """Detached slots owned by an entity in a particular dimension."""

    def __init__(self, dim: Dimension, entity: TagCompound):
        self.position = _cell(entity)
        self.dimension = dim.name
        x, _, z = self.position
        cx, cz = x >> 4, z >> 4
        chunk = dim.entity_chunk(cx, cz)
        terrain = dim.blocks(cx, cz)
        version = chunk.data.get("DataVersion") if chunk and chunk.data is not None else None
        if version is not None and not isinstance(version, TagInt):
            raise NBTError("Entity storage DataVersion must be an int.")
        if version is None and terrain is not None:
            version = terrain.data_version
        super().__init__(version, entity["id"], 0)
        self._entity = _copy_tag(entity)
        self.read_only_reason = dim.read_only
        newest = max(int(version or 0), terrain.data_version if terrain is not None else 0)
        if compatibility.is_newer(newest):
            self.read_only_reason = compatibility.newer_reason(newest)
        elif terrain is None or terrain.legacy or not terrain.finished:
            self.read_only_reason = "This entity is in an older, missing or unfinished chunk."

    def copy(self: _Snapshot) -> _Snapshot:
        result = copy(self)
        result.slots = {slot: _copy_tag(item) for slot, item in self.slots.items()}
        return result

    def _check_owner(self, before: EntityInventory, after: EntityInventory) -> None:
        if (type(self) is not type(after) or before.dimension != after.dimension
                or encode(self._entity) != encode(after._entity)):
            raise NBTError("The entity snapshots do not match.")


class VehicleInventory(EntityInventory):
    """Cargo of one stored entity. The entity snapshot includes its riders."""

    @staticmethod
    def capacity_for(entity_id: str) -> int:
        name = entity_id.removeprefix("minecraft:")
        if name == "hopper_minecart":
            return 5
        if name in ("chest_minecart", "chest_boat", "bamboo_chest_raft") or (
                ":" not in name and name.endswith("_chest_boat")):
            return 27
        return 0

    def __init__(self, dim: Dimension, entity: TagCompound):
        super().__init__(dim, entity)
        self.capacity = self.capacity_for(self.storage_id)
        if not self.capacity:
            raise NBTError(f"{self.storage_id} has no cargo inventory.")
        if "LootTable" in entity:
            self.read_only_reason = "Unopened loot. Open this vehicle in Minecraft to generate its items."
            return
        stacks = _entries(entity, "Items")
        for index in range(self.capacity):
            self._add(self.slots, "Items", index, stacks.get(index))

    def _edited(self, before: VehicleInventory, after: VehicleInventory) -> TagCompound | None:
        self._check_owner(before, after)
        changed = self._checked_changes(before, after)
        if not changed:
            return None
        edited = self._entity
        edited["Items"] = _edited_entries(edited, "Items", changed, after.slots)
        return None if encode(edited) == encode(before._entity) else edited


_PACK = {"donkey", "mule", "llama", "trader_llama"}
_LLAMA = {"llama", "trader_llama"}
_NAUTILUS = {"nautilus", "zombie_nautilus"}
_SADDLED = {"horse", "skeleton_horse", "zombie_horse", "donkey", "mule", "pig", "strider",
            "camel", "camel_husk", *_NAUTILUS}
_CARRIERS = {"villager": 8, "wandering_trader": 8, "piglin": 8, "pillager": 5, "allay": 1}
_HUMANOIDS = {"armor_stand", "mannequin", "giant", "frostbite", "zombie", "husk", "drowned",
              "zombie_villager", "skeleton", "wither_skeleton", "bogged", "stray", "parched",
              "piglin", "piglin_brute", "zombified_piglin"}
_ARMOR = ("feet", "legs", "chest", "head")
_HANDS = ("mainhand", "offhand")
_COLORS = {"white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
           "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"}


def _gear(kind: str, version: int) -> tuple[str, ...]:
    if kind in _SADDLED:
        if kind == "horse" or (kind in {"zombie_horse", *_NAUTILUS} and version >= 4671):
            return ("saddle", "body")
        return ("saddle",)
    if kind in _LLAMA or (kind == "wolf" and version >= 3808) or (kind == "happy_ghast" and version >= 4421):
        return ("body",)
    if kind in _HUMANOIDS:
        return (*reversed(_ARMOR), *_HANDS)
    if kind in {"pillager", "vindicator", "evoker", "illusioner", "vex"}:
        return _HANDS
    if kind in {"allay", "fox", "dolphin", "copper_golem"}:
        return ("mainhand",)
    return ()


def _map(entity: TagCompound) -> TagCompound:
    gear = entity.get("equipment", TagCompound())
    if not isinstance(gear, TagCompound):
        raise NBTError("Mob equipment must be a compound.")
    return gear


def _list(entity: TagCompound, key: str, size: int) -> TagList:
    entries = entity.get(key, TagList(element_type=TAG_COMPOUND))
    if (not isinstance(entries, TagList) or entries.element_type not in (TAG_COMPOUND, TAG_END)
            or len(entries) > size):
        raise NBTError(f"Invalid mob {key} list. Expected at most {size} stacks.")
    return entries


def _flag(entity: TagCompound, key: str) -> bool:
    value = entity.get(key, TagByte(0))
    if not isinstance(value, TagByte) or value not in (0, 1):
        raise NBTError(f"{key} must be a boolean byte.")
    return bool(value)


class MobInventory(EntityInventory):
    """Equipment slots followed by cargo. Pack animals reserve space for a
    chest even before one is attached. Set has_chest on a copy to attach
    an empty chest or to remove it once its contents have been cleared.
    """

    @staticmethod
    def can_open(entity_id: str, data_version: int | None = None) -> bool:
        kind = entity_id.removeprefix("minecraft:")
        return kind in _CARRIERS or bool(_gear(kind, data_version if data_version is not None else 2**31))

    def __init__(self, dim: Dimension, entity: TagCompound):
        super().__init__(dim, entity)
        self._kind = kind = self.storage_id.removeprefix("minecraft:")
        if self.data_version is None:
            raise NBTError("Missing data version for mob equipment.")
        self._version = self.data_version
        self.equipment_slots = _gear(kind, self._version)
        self.equipment_count = len(self.equipment_slots)
        self.can_carry_chest = kind in _PACK
        self.has_chest = self.can_carry_chest and _flag(entity, "ChestedHorse")
        self.ordered = kind in _CARRIERS
        self.strength = 0
        if kind in _LLAMA:
            strength = entity.get("Strength", TagInt(1))
            if not isinstance(strength, TagInt):
                raise NBTError("Llama Strength must be an integer.")
            self.strength = max(1, min(5, int(strength)))
        self.cargo_capacity = 3 * (self.strength or 5) if self.can_carry_chest else _CARRIERS.get(kind, 0)
        self.capacity = self.equipment_count + self.cargo_capacity
        if not self.capacity:
            raise NBTError(f"{self.storage_id} has no supported mob inventory.")

        # Refuse mixed layouts to avoid shadowing equipment the game still reads.
        old = ("SaddleItem", "Saddle", "saddle", "ArmorItem", "DecorItem",
               "body_armor_item", "HandItems", "ArmorItems")
        if (self._version >= 4301 and any(k in entity for k in old)
                or self._version < 4301 and "equipment" in entity):
            raise NBTError("The mob's equipment format does not match its data version.")
        for index, slot in enumerate(self.equipment_slots):
            self._add(self.slots, slot, index, self._read_gear(entity, slot))
        if kind == "happy_ghast" and isinstance(entity.get("Age"), TagInt) and entity["Age"] < 0:
            self.disabled_slots = (0,)
            self.read_only_reason = "A baby happy ghast cannot wear a harness."

        # HorseChestIndexingFix removed the two reserved positions in 3809.
        self._offset = 2 if self._version < 3809 else 0
        if self.can_carry_chest:
            stacks = _entries(entity, "Items")
            if len(stacks) != len(entity.get("Items", ())):
                raise NBTError("The pack chest has duplicate slot numbers.")
            if stacks and not self.has_chest:
                raise NBTError("The pack animal has stored items but no chest.")
            for index, stack in stacks.items():
                local = index - self._offset
                if not 0 <= local < self.cargo_capacity:
                    raise NBTError(f"Pack slot {index} exceeds this animal's chest size.")
                self._add(self.slots, "Items", self.equipment_count + local, stack)
        elif self.ordered:
            for index, stack in enumerate(_list(entity, "Inventory", self.cargo_capacity)):
                if "Slot" in stack:
                    raise NBTError("Mob Inventory entries cannot have a Slot tag.")
                self._add(self.slots, "Inventory", self.equipment_count + index, stack)

    def slot_name(self, index: int) -> str:
        if not 0 <= index < self.capacity:
            raise NBTError(f"Invalid mob slot {index}.")
        if index >= self.equipment_count:
            return f"Slot {index - self.equipment_count + 1}"
        slot = self.equipment_slots[index]
        if slot == "body":
            if self._kind in _LLAMA:
                return "Carpet"
            if self._kind in _NAUTILUS:
                return "Shell armor"
            return {"wolf": "Wolf armor", "happy_ghast": "Harness"}.get(self._kind, "Horse armor")
        return {"mainhand": "Main hand", "offhand": "Offhand"}.get(slot, slot.capitalize())

    def slot_limit(self, index: int) -> int:
        if not super().slot_limit(index):
            return 0
        if index >= self.equipment_count:
            return 0 if self.can_carry_chest and not self.has_chest else 99
        return 99 if self.equipment_slots[index] in _HANDS else 1

    def accepts(self, index: int, item_id: str) -> bool:
        if not self.slot_limit(index):
            return False
        if index >= self.equipment_count or self.equipment_slots[index] in _HANDS:
            return True
        item = item_id.removeprefix("minecraft:")
        if ":" in item:
            return False
        slot = self.equipment_slots[index]
        if slot == "saddle":
            return item == "saddle"
        if slot == "body":
            if self._kind in _LLAMA or self._kind == "happy_ghast":
                suffix = "_carpet" if self._kind in _LLAMA else "_harness"
                return item.endswith(suffix) and item[:-len(suffix)] in _COLORS
            if self._kind == "wolf":
                return item == "wolf_armor"
            shell = self._kind in _NAUTILUS
            suffix = "_nautilus_armor" if shell else "_horse_armor"
            if not item.endswith(suffix):
                return False
            material = item[:-len(suffix)]
            return (material in ("iron", "golden", "diamond") or (not shell and material == "leather")
                    or (material == "copper" and self._version >= 4554)
                    or (material == "netherite" and self._version >= 4671))
        if item.startswith("copper_") and self._version < 4554:
            return False
        if slot == "head":
            return item.endswith(("_helmet", "_head", "_skull")) or item == "carved_pumpkin"
        if slot == "chest":
            return item.endswith("_chestplate") or item == "elytra"
        return item.endswith("_leggings" if slot == "legs" else "_boots")

    def _old_key(self, slot: str) -> str:
        if slot == "saddle":
            if self._version >= 4300:
                return "saddle"
            return "Saddle" if self._kind in ("pig", "strider") else "SaddleItem"
        if self._version >= 3808:
            return "body_armor_item"
        return "DecorItem" if self._kind in _LLAMA else "ArmorItem"

    def _read_gear(self, entity: TagCompound, slot: str) -> TagCompound | None:
        if self._version >= 4301:
            return _map(entity).get(slot)
        if slot in _HANDS or slot in _ARMOR:
            key, names = ("HandItems", _HANDS) if slot in _HANDS else ("ArmorItems", _ARMOR)
            items = _list(entity, key, len(names))
            i = names.index(slot)
            return items[i] if i < len(items) else None
        key = self._old_key(slot)
        if key != "Saddle":
            return entity.get(key)
        if not _flag(entity, key):
            return None
        return TagCompound({"id": TagString("minecraft:saddle"),
                            **({"Count": TagByte(1)} if self.legacy_counts else {"count": TagInt(1)})})

    @staticmethod
    def set_equipment(entity: TagCompound, slot: str, stack: TagCompound | None) -> None:
        """Patch one slot on a modern, detached entity draft."""
        gear = _map(entity)
        if stack is None:
            gear.pop(slot, None)
            if not gear:
                entity.pop("equipment", None)
        else:
            entity["equipment"] = gear
            gear[slot] = _copy_tag(stack)

    def _write_gear(self, entity: TagCompound, slot: str, stack: TagCompound | None) -> None:
        if self._version >= 4301:
            self.set_equipment(entity, slot, stack)
        elif slot in _HANDS or slot in _ARMOR:
            key, names = ("HandItems", _HANDS) if slot in _HANDS else ("ArmorItems", _ARMOR)
            items = _list(entity, key, len(names))
            if not items:
                items = TagList(element_type=TAG_COMPOUND)
            while len(items) < len(names):
                items.append(TagCompound())
            items[names.index(slot)] = TagCompound() if stack is None else _copy_tag(stack)
            entity[key] = items
        else:
            key = self._old_key(slot)
            if key == "Saddle":
                if stack is not None and set(stack) - {"id", "count", "Count"}:
                    raise NBTError("This older mob can only store a plain saddle.")
                entity[key] = TagByte(int(stack is not None))
            elif stack is None:
                entity.pop(key, None)
            else:
                entity[key] = _copy_tag(stack)

    def _edited(self, before: MobInventory, after: MobInventory) -> TagCompound | None:
        self._check_owner(before, after)
        if (before.has_chest != self.has_chest or not isinstance(after.has_chest, bool)
                or (after.has_chest and not self.can_carry_chest)):
            raise NBTError("The mob's chest does not match the snapshot.")
        chest_change = after.has_chest != self.has_chest
        self.has_chest = after.has_chest
        changed = self._checked_changes(before, after)
        start = self.equipment_count
        cargo = {i: item for i, item in after.slots.items() if i >= start}
        if self.can_carry_chest and not self.has_chest and cargo:
            raise NBTError("Empty the pack chest before removing it.")
        if not changed and not chest_change:
            return None
        edited = self._entity
        if chest_change:
            edited["ChestedHorse"] = TagByte(int(self.has_chest))
        for i, slot in enumerate(self.equipment_slots):
            if i in changed:
                self._write_gear(edited, slot, after.slots.get(i))
        if self.can_carry_chest and not self.has_chest and chest_change:
            edited.pop("Items", None)
        elif any(i >= start for i in changed):
            if self.ordered:
                edited["Inventory"] = TagList([_copy_tag(cargo[i]) for i in sorted(cargo)],
                                              element_type=TAG_COMPOUND)
            else:
                shift = self._offset - start
                edited["Items"] = _edited_entries(
                    edited, "Items", {i + shift for i in changed if i >= start},
                    {i + shift: item for i, item in cargo.items()})
        return None if encode(edited) == encode(before._entity) else edited
