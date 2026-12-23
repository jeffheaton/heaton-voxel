"""Minecraft save compatibility shared by the chunk and world layers.

The upper write limit advances only after testing game-written saves.
An installed client or a regenerated registry alone cannot advance it.
"""

from __future__ import annotations

from . import block_defaults
from .nbt import NBT, Chunk, NBTError, TagCompound, TagInt

#: Game-written current-layout fixtures used for editing and chunk creation.
TESTED_RELEASES = (("26.2", 4903), ("26.3", 5023), ("26.4", 5136), ("26.4.1", 5141))
LATEST_GAME_VERSION, LATEST_DATA_VERSION = TESTED_RELEASES[-1]
REGISTRY_GAME_VERSION = block_defaults.GAME_VERSION
REGISTRY_DATA_VERSION = block_defaults.DATA_VERSION

#: First root-level sections, compact states, block biomes, and split saves.
MIN_TERRAIN_VERSION = 2825
MODERN_STATE_VERSION = 5006
BLOCK_BIOMES_VERSION = 5116
DIMENSION_STORAGE_VERSION = 4772


def is_newer(data_version: int) -> bool:
    """Whether this stamp is beyond the last verified release."""
    return data_version > LATEST_DATA_VERSION


def can_edit_terrain(data_version: int) -> bool:
    """Format eligibility alone. A save can still be read-only."""
    return MIN_TERRAIN_VERSION <= data_version <= LATEST_DATA_VERSION


def newer_reason(data_version: int) -> str:
    return (f"DataVersion {data_version} is newer than the last tested Minecraft "
            f"{LATEST_GAME_VERSION} (DataVersion {LATEST_DATA_VERSION})")


def check_version(data_version: int, subject: str) -> None:
    """Protect newer storage even when its containing world is older."""
    if is_newer(data_version):
        from .blocks import ReadOnlyChunk
        raise ReadOnlyChunk(f"{subject} is read-only. {newer_reason(data_version)}")


def record_version(data: TagCompound | None, subject: str) -> int:
    """Read a stored int without truncating a malformed stamp. Zero if absent."""
    stamp = data.get("DataVersion") if data is not None else None
    if stamp is not None and not isinstance(stamp, TagInt):
        raise NBTError(f"{subject} has an invalid DataVersion")
    return int(stamp) if stamp is not None else 0


def check_record(data: TagCompound | None, subject: str) -> None:
    """Check an independently versioned record such as a player or entity chunk."""
    check_version(record_version(data, subject), subject)


def check_chunk(chunk: Chunk | None, subject: str, *, deleting_terrain: bool = False) -> None:
    """Check a single slot without leaving a scan's decoded trees resident."""
    if chunk is None:
        return
    loaded = chunk.loaded
    try:
        if chunk.data is None:
            raise NBTError(f"{subject} is unreadable: {chunk.parse_error}")
        check_record(chunk.data, subject)
        if deleting_terrain:
            from .blocks import ChunkMetadata, ReadOnlyChunk
            facts = ChunkMetadata.read(chunk.data)
            if not can_edit_terrain(facts.data_version) or facts.finished is None:
                raise ReadOnlyChunk(f"{subject} has an unknown or unsupported version or status")
    finally:
        if not loaded:
            chunk.release()


def check_region_changes(original: NBT | None, edited: NBT | None) -> None:
    """Check both sides of changed slots, including removals and restamps.

    Unchanged compressed payloads can pass through without any decoding.
    """
    before = original.chunks if original else {}
    after = edited.chunks if edited else {}
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if (a is not None and b is not None and a.compression == b.compression
                and a.timestamp == b.timestamp and a.payload() == b.payload()):
            continue
        region = edited if edited is not None else original
        assert region is not None
        x, z = (region.region_x or 0) * 32 + key[0], (region.region_z or 0) * 32 + key[1]
        subject = f"Chunk ({x}, {z})"
        check_chunk(a, subject)
        check_chunk(b, subject)
