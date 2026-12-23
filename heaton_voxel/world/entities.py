"""Single-entity edits. A read is a snapshot: always find its owner again
before writing, even when the caller already holds a decoded tag. Opening a
history record or releasing a chunk can invalidate that tag.
"""

from __future__ import annotations

from .. import compatibility
from ..blocks import Blocks
from ..nbt import (
    NBTError, TagCompound, TagIntArray, TagList, TagString, encode,
)
from ..schem.support import (
    _copy_tag, _entity_list, _entity_mapping, _entity_tree, _placed_entity, _shift_entity,
)
from ._state import SaveState
from .dimension import Dimension
from .entity_inventory import MobInventory, VehicleInventory, _Cell, _cell


def _check_entity(root: TagCompound, before: TagCompound | None = None) -> None:
    """Check structural fields only. A raw edit may change any other data,
    but cannot change the identities of a vehicle or its passengers.
    """
    if not isinstance(root, TagCompound):
        raise NBTError("Expected an entity compound.")
    seen = set()
    for tag in _entity_tree(root):
        if not isinstance(tag.get("id"), TagString) or not tag["id"]:
            raise NBTError("An entity needs a nonempty string id.")
        _cell(tag)
        if "UUID" in tag:
            uuid = tag["UUID"]
            if not isinstance(uuid, TagIntArray) or len(uuid) != 4:
                raise NBTError("Entity UUID must be an array of four ints.")
            if tuple(uuid) in seen:
                raise NBTError("An entity and its passengers have a duplicate UUID.")
            seen.add(tuple(uuid))
        riders = tag.get("Passengers", ())
        if "Passengers" in tag and (not isinstance(riders, TagList)
                                   or not all(isinstance(r, TagCompound) for r in riders)):
            raise NBTError("Passengers must be a list of entity compounds.")
    if before is not None:
        def identities(entity: TagCompound) -> list:
            return [(t["id"], t.get("UUID"), len(t.get("Passengers", ())))
                    for t in _entity_tree(entity)]

        if identities(before) != identities(root):
            raise NBTError("An edit must keep each entity's id, UUID and passengers.")


def _delta(at: _Cell, origin: _Cell) -> _Cell:
    if (not isinstance(at, (tuple, list)) or len(at) != 3
            or not all(isinstance(v, int) and not isinstance(v, bool)
                       and -2**31 <= v < 2**31 for v in at)):
        raise NBTError("An entity destination must be three integer block coordinates.")
    delta = at[0] - origin[0], at[1] - origin[1], at[2] - origin[2]
    if not all(-2**31 <= d < 2**31 for d in delta):
        raise NBTError("Entity translation exceeds block coordinate range.")
    return delta


def _ground(dim: Dimension, cx: int, cz: int) -> Blocks:
    terrain = dim.writable_blocks(cx, cz)
    if terrain is None:
        raise NBTError(f"Nothing is generated at chunk ({cx}, {cz}).")
    if not terrain.finished:
        raise NBTError(f"Terrain at chunk ({cx}, {cz}) is unfinished.")
    return terrain


def _storage(dim: Dimension, cx: int, cz: int, stamp: int | None = None) -> TagList | None:
    chunk = dim.entity_chunk(cx, cz, create=stamp is not None, data_version=stamp)
    if chunk is None:
        # Before 1.17 the read-only terrain chunk may hold the list itself.
        blocks = dim.blocks(cx, cz)
        stored = blocks.legacy_entities if blocks is not None else None
        if stored is None:
            return None
    elif chunk.data is None:
        raise NBTError(f"Unreadable entity storage at chunk ({cx}, {cz}): {chunk.parse_error}")
    else:
        stored = chunk.data.get("Entities")
    entities = _entity_list(stored)
    if entities is None:
        raise NBTError(f"Invalid Entities list at chunk ({cx}, {cz}).")
    return entities


def _locate(dim: Dimension, before: TagCompound, *, writing: bool) -> tuple[TagList, int]:
    if writing:
        dim.refuse_read_only("edit entities in")
    _check_entity(before)
    x, _, z = _cell(before)
    cx, cz = x >> 4, z >> 4
    if writing:
        _ground(dim, cx, cz)
        compatibility.check_chunk(dim.entity_chunk(cx, cz), f"Entity chunk ({cx}, {cz})")
    stored = _storage(dim, cx, cz)
    expected = encode(before)
    index = -1
    if stored is not None:
        uuid = before.get("UUID")
        for i, entry in enumerate(stored):
            if entry.get("UUID") != uuid or (uuid is None and encode(entry) != expected):
                continue
            if index >= 0:
                raise NBTError("The entity selection is ambiguous in this chunk.")
            index = i
    if stored is None or index < 0:
        raise NBTError("The entity is no longer where it was read.")
    if encode(stored[index]) != expected:
        raise NBTError("The entity has changed since it was read.")
    return stored, index


class EntityOps(SaveState):
    """Edit one stored entity, together with any nested passengers."""

    def vehicle_inventory(self, entity: TagCompound, *, dimension: str | None = None) -> VehicleInventory:
        """Open a storage minecart, chest boat or chest raft selected by entities_in."""
        dim = self.dimension(dimension)
        _locate(dim, entity, writing=False)
        return VehicleInventory(dim, entity)

    def set_vehicle_inventory(self, before: VehicleInventory, after: VehicleInventory) -> TagCompound | None:
        """Stage cargo changes through update_entity. Return the new entity, or None for a no-op."""
        self._refuse_read_only("edit vehicle inventories in")
        current = self.vehicle_inventory(before._entity, dimension=before.dimension)
        edited = current._edited(before, after)
        return None if edited is None else self.update_entity(before._entity, edited, dimension=before.dimension)

    def mob_inventory(self, entity: TagCompound, *, dimension: str | None = None) -> MobInventory:
        """Open a mob's equipment and carried items from an entities_in snapshot."""
        dim = self.dimension(dimension)
        _locate(dim, entity, writing=False)
        return MobInventory(dim, entity)

    def set_mob_inventory(self, before: MobInventory, after: MobInventory) -> TagCompound | None:
        """Stage one mob edit. Return the updated entity, or None for a no-op."""
        self._refuse_read_only("edit mob inventories in")
        current = self.mob_inventory(before._entity, dimension=before.dimension)
        edited = current._edited(before, after)
        return None if edited is None else self.update_entity(before._entity, edited, dimension=before.dimension)

    def copy_entity(self, before: TagCompound, *, dimension: str | None = None) -> TagCompound:
        """Snapshot an entity from entities_in, still at world coordinates.
        Refuse a stale or ambiguous selection. Read-only worlds allow this.
        """
        _locate(self.dimension(dimension), before, writing=False)
        return _copy_tag(before)

    def paste_entity(self, snapshot: TagCompound, at: _Cell, *,
                     dimension: str | None = None) -> TagCompound:
        """Clone a snapshot into block at, preserving sub-block offsets.
        The root and riders get fresh UUIDs. Only internal links are remapped.
        Return a detached copy of the new entity.
        """
        dim = self.dimension(dimension)
        dim.refuse_read_only("paste an entity in")
        _check_entity(snapshot)
        delta = _delta(at, _cell(snapshot))
        clone = _placed_entity(snapshot, *delta, mapping=_entity_mapping([snapshot]))
        return self._store_entity(dim, clone)

    def move_entity(self, before: TagCompound, at: _Cell, *,
                    dimension: str | None = None) -> TagCompound:
        """Move into block at, keeping identity, passengers and fractional
        position. Return a detached snapshot. Failure leaves the source intact.
        """
        dim = self.dimension(dimension)
        source = _locate(dim, before, writing=True)
        moved = _placed_entity(before, *_delta(at, _cell(before)))
        return self._store_entity(dim, moved, source)

    def update_entity(self, before: TagCompound, after: TagCompound, *,
                      dimension: str | None = None, relative_to: _Cell | None = None) -> TagCompound:
        """Apply a complete edited tag and return its detached snapshot.
        Keep id and UUID. A Pos edit moves unchanged anchors and riders too.
        For an entity from a transformed schematic, pass its destination
        minimum as relative_to. The entire tag is then in local coordinates,
        including anchors and riders, and gets translated exactly once.
        """
        dim = self.dimension(dimension)
        source = _locate(dim, before, writing=True)
        _check_entity(after, before)
        if relative_to is not None:
            placed = _placed_entity(after, *_delta(relative_to, (0, 0, 0)))
            return self._store_entity(dim, placed, source)
        edited = _copy_tag(after)
        if before["Pos"] != after["Pos"]:
            dx, dy, dz = (a - b for a, b in zip(after["Pos"], before["Pos"]))
            _shift_entity(edited, dx, dy, dz, before=before,
                          cells=_delta(_cell(after), _cell(before)))
        return self._store_entity(dim, edited, source)

    def delete_entity(self, before: TagCompound, *, dimension: str | None = None) -> None:
        """Remove only the entity matching this snapshot, with its riders."""
        stored, index = _locate(self.dimension(dimension), before, writing=True)
        del stored[index]

    def _store_entity(self, dim: Dimension, entity: TagCompound,
                      source: tuple[TagList, int] | None = None) -> TagCompound:
        """Validate before modifying either list. An in-chunk edit retains
        its slot; a cross-chunk move needs no change to the terrain.
        """
        _check_entity(entity)
        encode(entity)  # reject unserializable edits before creating storage
        x, y, z = _cell(entity)
        cx, cz = x >> 4, z >> 4
        terrain = _ground(dim, cx, cz)
        if not terrain.min_y <= y <= terrain.max_y:
            raise NBTError(f"Entity y {y} is outside the chunk's height range.")
        stamp = int(self._level_data().get("DataVersion", terrain.data_version))
        target = _storage(dim, cx, cz, stamp)
        assert target is not None
        ids = {tuple(t["UUID"]) for t in _entity_tree(entity) if "UUID" in t}
        for i, root in enumerate(target):
            if source is not None and target is source[0] and i == source[1]:
                continue
            for member in _entity_tree(root):
                uid = member.get("UUID")
                if isinstance(uid, TagIntArray) and tuple(uid) in ids:
                    raise NBTError("Duplicate entity UUID in destination chunk.")
        if source is not None and target is source[0]:
            target[source[1]] = entity
        else:
            target.append(entity)
            if source is not None:
                del source[0][source[1]]
        return _copy_tag(entity)
