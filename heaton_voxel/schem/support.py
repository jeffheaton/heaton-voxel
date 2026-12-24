"""Shared plumbing for the schematic package: the format's varints, deep
tag copies, entity translation, and identity handling."""

from __future__ import annotations

from typing import Any, Iterable

from ..blocks import AIR_BLOCKS
from ..nbt import (
    TAG_COMPOUND,
    TAG_END,
    NBTError,
    TagByteArray,
    TagCompound,
    TagDouble,
    TagInt,
    TagIntArray,
    TagList,
    TagLongArray,
    TagShort,
    encode,
)
from ..nbt import fresh_uuid as _fresh_uuid

# AIR_BLOCKS, public here as schem.AIR_BLOCKS, is what WorldEdit's "-a" mask
# treats as air: pasting with paste_air=False skips these, so a schematic's
# empty space does not punch holes in terrain. It is the game's own air tag,
# the one set blocks.py keeps for the whole library.

_MAX_EDGE = 0xFFFF  # Width/Height/Length are unsigned shorts in the format

# A schematic comes from anywhere, so the size one claims is held against what
# is in the file before memory is set aside for it.
_MAX_BYTES = 0x7FFFFFC7  # of NBT, unpacked: the longest byte array .NET makes,
#                          so nothing the C# twin can write is refused
_MAX_LEFT_OUT = 1 << 28  # cells of a box with no block in the file


def _check_cells(cells: int, held: int, max_cells: int | None, path: str) -> None:
    """Refuse a box of more cells than the caller's ``max_cells`` or, where
    the caller gave none, one that leaves out more than ``_MAX_LEFT_OUT``
    beyond the ``held`` cells the file has a block for. A structure's missing
    blocks and the space between a litematic's regions cost the file nothing,
    so without a ceiling a hundred bytes could ask for any amount."""
    if max_cells is not None:
        if cells > max_cells:
            raise NBTError(f"{path!r} is a box of {cells} cells, and at most "
                           f"{max_cells} are allowed")
    elif cells - held > _MAX_LEFT_OUT:
        raise NBTError(f"{path!r} is a box of {cells} cells and holds blocks for "
                       f"{held} of them, and at most {_MAX_LEFT_OUT} may be left out")


def _read_varints(raw, expected: int, what: str) -> list[int]:
    """Decode the format's LEB128-style varints (7 bits per byte, high bit
    means continue). ``raw`` is an NBT byte array, so entries are signed."""
    # An entry takes one to five bytes, so a box the array has nothing like
    # the blocks for is told by its length, before anything is unpacked.
    if not expected <= len(raw) <= 5 * expected:
        raise NBTError(f"{what}: {expected} entries cannot take {len(raw)} bytes")
    values: list[int] = []
    value = 0
    shift = 0
    for position, byte in enumerate(raw):
        byte &= 0xFF
        value |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
            if shift > 31:
                raise NBTError(f"{what}: varint longer than 5 bytes at byte {position}")
        else:
            values.append(value)
            value = 0
            shift = 0
    if shift:
        raise NBTError(f"{what}: truncated varint at end of array")
    if len(values) != expected:
        raise NBTError(f"{what}: holds {len(values)} entries, expected {expected}")
    return values


def _write_varints(values: Iterable[int]) -> TagByteArray:
    out = bytearray()
    for value in values:
        while True:
            byte = value & 0x7F
            value >>= 7
            if value:
                out.append(byte | 0x80)
            else:
                out.append(byte)
                break
    array = TagByteArray()
    array.frombytes(bytes(out))
    return array


def _unsigned_short(value: int, name: str) -> TagShort:
    """Encode 0..65535 into NBT's signed short, as the spec requires."""
    if not (0 <= value <= _MAX_EDGE):
        raise NBTError(f"{name} {value} does not fit the format's unsigned short")
    return TagShort(value - 0x10000 if value > 0x7FFF else value)


def _copy_tag(tag: Any) -> Any:
    """Deep-copy a tag tree.

    ``copy.deepcopy`` cannot be trusted here: reconstructing a ``TagList``
    through its constructor loses ``element_type``, and the array subclasses
    carry their typecode in ``__new__``. Scalars are immutable and shared.
    """
    if isinstance(tag, TagCompound):
        return TagCompound({key: _copy_tag(value) for key, value in tag.items()})
    if isinstance(tag, TagList):
        return TagList(
            [_copy_tag(item) for item in tag], element_type=tag.element_type
        )
    if isinstance(tag, (TagByteArray, TagIntArray, TagLongArray)):
        return type(tag)(tag)
    return tag


def _entity_list(stored: object) -> TagList | None:
    """An entity destination must be a list of compounds. Empty lists
    sometimes carry the End type until a first entity is added.
    """
    if not isinstance(stored, TagList) or not all(isinstance(e, TagCompound) for e in stored):
        return None
    if not stored and stored.element_type not in (TAG_END, TAG_COMPOUND):
        return None
    return stored


def _entity_tree(tag: TagCompound) -> Iterable[TagCompound]:
    """An entity and its riders, the places where UUID defines an identity.
    Other compounds (notably leash.UUID) only refer to one.
    """
    yield tag
    passengers = tag.get("Passengers")
    if isinstance(passengers, TagList):
        for passenger in passengers:
            if isinstance(passenger, TagCompound):
                yield from _entity_tree(passenger)


def _entity_mapping(entities: Iterable[TagCompound]) -> dict:
    """Only remap identities whose owners are really being pasted."""
    mapping: dict = {}
    for root in entities:
        for entity in _entity_tree(root):
            stored = entity.get("UUID")
            if isinstance(stored, TagIntArray) and len(stored) == 4:
                key = tuple(stored)
                if key not in mapping:
                    mapping[key] = _fresh_uuid()
    return mapping


def _placed_entity(entity: TagCompound, dx: int, dy: int, dz: int,
                   mapping: dict | None = None) -> TagCompound:
    """Translate a detached tree. A move keeps identities; a paste remaps."""
    copy = _copy_tag(entity)
    _shift_entity(copy, dx, dy, dz)
    if mapping is not None:
        _remap_uuids(copy, mapping)
        for member in _entity_tree(copy):
            if "UUID" not in member:
                member["UUID"] = _fresh_uuid()
    return copy


def _remap_uuids(tag: Any, mapping: dict) -> None:
    """Replace any four-int array matching a remapped UUID, in place.

    Applied to *every* int-array of that shape, not just ``UUID`` keys, so
    references between pasted entities -- a leash, a vehicle, an owner --
    keep pointing at each other after both ends get fresh identities. A
    coincidental match against an unrelated 128-bit value is not a realistic
    concern.
    """
    if isinstance(tag, TagCompound):
        for key, value in tag.items():
            if isinstance(value, TagIntArray) and len(value) == 4:
                replacement = mapping.get(tuple(value))
                if replacement is not None:
                    tag[key] = TagIntArray(replacement)
            else:
                _remap_uuids(value, mapping)
    elif isinstance(tag, TagList):
        for i, item in enumerate(tag):
            if isinstance(item, TagIntArray) and len(item) == 4 and tuple(item) in mapping:
                tag[i] = TagIntArray(mapping[tuple(item)])
            else:
                _remap_uuids(item, mapping)


def _shift_entity(tag: TagCompound, dx: float, dy: float, dz: float, *,
                  before: TagCompound | None = None,
                  cells: tuple[int, int, int] | None = None) -> None:
    """Translate an entity compound, in place.

    ``Pos`` always moves. The other stored absolute positions this rewrites
    are the ones current entities actually carry: the ``block_pos`` a
    painting, item frame or leash knot hangs on (``TileX/Y/Z`` in chunks
    saved before the rename), a leashed mob's ``leash`` {X, Y, Z}, a
    ``sleeping_pos``, and the same again for every passenger. Anything more
    exotic (villager brain memories, patrol targets) is copied verbatim.

    For an exact Pos edit the caller supplies the original, so fields it
    edited explicitly win. An anchor moves by the change of cell even if
    the entity crossed the cell boundary by less than a whole block.
    """
    def moves(key: str) -> bool:
        if before is None:
            return True
        return (key in before and encode(TagCompound({key: before[key]}))
                == encode(TagCompound({key: tag[key]})))

    def shifted(value: int, delta: int) -> int:
        if not isinstance(value, int) or not -2**31 <= value + delta < 2**31:
            raise NBTError("Invalid or out-of-range entity attachment coordinate.")
        return value + delta

    pos = tag.get("Pos")
    if isinstance(pos, TagList) and len(pos) == 3 and moves("Pos"):
        for axis, delta in enumerate((dx, dy, dz)):
            pos[axis] = TagDouble(float(pos[axis]) + delta)
    delta_cells = cells or (int(dx), int(dy), int(dz))
    for key in ("block_pos", "sleeping_pos"):
        block = tag.get(key)
        if isinstance(block, TagIntArray) and len(block) == 3 and moves(key):
            tag[key] = TagIntArray([shifted(v, d) for v, d in zip(block, delta_cells)])
    for name, change in zip(("TileX", "TileY", "TileZ"), delta_cells):
        if name in tag and moves(name):
            tag[name] = TagInt(shifted(tag[name], change))
    for key in ("leash", "Leash"):
        leash = tag.get(key)
        if isinstance(leash, TagCompound) and all(k in leash for k in "XYZ") and moves(key):
            for letter, change in zip("XYZ", delta_cells):
                leash[letter] = TagInt(shifted(leash[letter], change))
    passengers = tag.get("Passengers")
    if isinstance(passengers, TagList):
        for i, passenger in enumerate(passengers):
            if isinstance(passenger, TagCompound):
                previous = before["Passengers"][i] if before is not None else None
                _shift_entity(passenger, dx, dy, dz, before=previous, cells=cells)
