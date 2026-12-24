"""Vanilla structure files: the ``.nbt`` a structure block saves, and the
pieces a data pack's jigsaws assemble, read into and written from a
:class:`~heaton_voxel.schem.Schematic`.

The game's own format (``StructureTemplate.save``)::

    {size: [w, h, l],
     palette: [{id, properties}, ...],        # {Name, Properties} before 26.3
     blocks: [{pos: [x, y, z], state: i, nbt: {id, ...}}, ...],
     entities: [{pos: [x, y, z], blockPos: [x, y, z], nbt: {id, ...}}, ...],
     DataVersion: n}

A cell the file does not list is one the structure leaves as it stands
when placed -- the game saves a ``structure_void`` that way, and never as a
block -- so a structure reads with ``minecraft:structure_void`` in every
cell it leaves out, which :meth:`MinecraftSave.import_schem` skips, and
writes every ``structure_void`` cell back out of the list. Air is a block
like any other: a structure that clears a room says so cell by cell.

A file may hold several palettes (``palettes``), one of which the game
picks at random each time it places the structure -- a shipwreck's
weathering, say. The first is read, and :attr:`Schematic.source_palettes`
says how many there were. A block's states are written with every property
its block has, as the game writes them, in the codec the schematic's
DataVersion reads: ``{id, properties}`` from 26.3 (DataVersion 5006),
``{Name, Properties}`` before.

An entity is kept as the game captured it (``fillEntityList``): ``pos`` is
where it stood, counted from the structure's corner, and ``nbt`` is the
entity as a chunk holds it, so every position in it is the *world* position
it had when the structure was saved -- the game's own abandoned camps carry
cushions whose ``block_pos`` lies 74 to 667 blocks from their ``pos``. Placing
it, the game writes ``Pos`` from ``pos`` and ``block_pos`` from ``blockPos``
(``placeEntities``, 26.3), and that is how it reads: ``Pos`` is ``pos``, the
block an item frame, painting, leash knot or cushion is attached to --
``block_pos``, or ``TileX/Y/Z`` before DataVersion 4314 -- is ``blockPos``,
and every other position a paste moves (a bed, an old ``Leash {X, Y, Z}``, a
rider's) is taken back by the corner it was captured from, the stored
``Pos`` less ``pos``. ``blockPos`` is a painting's own block and, for
anything else, the block its ``pos`` is in, which is how it is written.

A rider is saved inside its vehicle, in the vehicle's ``Passengers`` as a
chunk holds them, and it gets an entry of its own as well, whose ``nbt`` is
empty, since ``Entity.save`` writes nothing for a passenger. That entry is
skipped, as the game skips it when it places the structure. The vehicle
keeps its riders, which is where this reader parts from the game: its
placement drops them, because ``EntityType.create`` never reads
``Passengers``. A paste writes them into the chunk as the chunk would hold
them, and the game mounts them when it loads that chunk.

``tests/test_structures.py`` holds both directions to the game: files this
module writes, loaded and saved again by the game's own ``StructureTemplate``
(``tools/probe_structures.py``), read back as what was written.
"""

from __future__ import annotations

import math

from ..block_defaults import default_properties
from ..blocks import MODERN_STATE_DATA_VERSION, BlockState
from ..nbt import (
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_END,
    TAG_INT,
    NBTError,
    TagCompound,
    TagDouble,
    TagInt,
    TagIntArray,
    TagList,
    TagString,
)
from .support import _check_cells, _copy_tag, _shift_entity

__all__ = ["STRUCTURE_VOID", "is_structure"]

#: The block a structure saves as "leave this cell alone": never a block in
#: the file, a cell left out of it.
STRUCTURE_VOID = "minecraft:structure_void"

#: The one entity whose ``blockPos`` the game records as its own block rather
#: than the block its ``pos`` is in: a painting's center lies half a block
#: off its block along any even side.
_PAINTING = "minecraft:painting"

#: The block an attached entity stored before DataVersion 4314, when the
#: game's ``InlineBlockPosFormatFix`` made them ``block_pos``.
_TILE = ("TileX", "TileY", "TileZ")

#: How far from the origin a world position can lie (the game's
#: ``Level.MAX_LEVEL_SIZE``), so how far a capture's corner can.
_WORLD_LIMIT = 30_000_000


def is_structure(root: TagCompound) -> bool:
    """Is this the root of a vanilla structure file?"""
    return ("size" in root and "blocks" in root
            and ("palette" in root or "palettes" in root))


def full_state_tag(state: BlockState, *, modern: bool) -> TagCompound:
    """A block state as ``NbtUtils.writeBlockState`` writes it: the id and,
    for a block that has properties, every one of them in name order, its
    defaults filled in -- ``{id, properties}`` when ``modern``, otherwise
    ``{Name, Properties}``. A block the defaults table does not know keeps
    the properties it was given."""
    properties = default_properties(state.name)
    properties.update(state.properties)
    tag = TagCompound()
    tag["id" if modern else "Name"] = TagString(state.name)
    if properties:
        tag["properties" if modern else "Properties"] = TagCompound(
            {key: TagString(value) for key, value in sorted(properties.items())})
    return tag


def _ints(tag, count: int, what: str) -> list[int]:
    if not isinstance(tag, TagList) or len(tag) != count:
        raise NBTError(f"{what}: expected a list of {count} numbers")
    return [int(v) for v in tag]


def _capture_corner(data: TagCompound, pos: list[float]) -> list[int] | None:
    """The corner a structure was captured from, by one of its entities:
    the game wrote ``pos`` as the entity's position less that corner, and
    its ``Pos`` as the position, so the corner is their difference, a whole
    number of blocks read to the nearest. None when ``Pos`` is not three
    finite numbers, or gives a corner no world holds: nothing then says
    where the entity's other positions were counted from."""
    stored = data.get("Pos")
    if not isinstance(stored, TagList) or len(stored) != 3:
        return None
    corner = []
    for axis in range(3):
        value = stored[axis]
        if not isinstance(value, (int, float)):
            return None
        offset = float(value) - pos[axis]
        if not math.isfinite(offset) or abs(offset) > _WORLD_LIMIT:
            return None
        corner.append(math.floor(offset + 0.5))
    return corner


def _attached_block(data: TagCompound) -> bool:
    """Does the entity store the block it is attached to?"""
    return "block_pos" in data or any(name in data for name in _TILE)


def _structure_block_pos(data: TagCompound, pos: list[float]) -> list[int]:
    """An entity's ``blockPos`` as the game's ``fillEntityList`` records it:
    a painting's own block, and anything else the block its ``pos`` is in
    (a painting with no block it says is read the second way)."""
    if data.get("id") == _PAINTING:
        block = data.get("block_pos")
        if isinstance(block, TagIntArray) and len(block) == 3:
            return [int(v) for v in block]
        if all(name in data for name in _TILE):
            return [int(data[name]) for name in _TILE]
    return [math.floor(v) for v in pos]


def read_structure(cls, root: TagCompound, path: str, *, max_cells: int | None = None):
    """The :class:`Schematic` a structure file holds; ``cls`` is the class
    to build. Refuses, with its reason, a file with no DataVersion or one
    from before 1.18, a size too large for the blocks it lists
    (``max_cells``, see :meth:`Schematic.load`), a position outside the
    size, a state index outside the palette, a block entity with no id, an
    entity with no id, unless its ``nbt`` is the empty one the game keeps for
    a rider (skipped), and an entity attached to a block whose entry gives no
    three-number ``blockPos``."""
    if "DataVersion" not in root:
        raise NBTError(f"{path!r} has no DataVersion, so there is no telling which "
                       f"Minecraft its block names belong to; refusing to guess.")
    width, height, length = _ints(root["size"], 3, f"{path!r} size")
    schematic = cls(width, height, length, int(root["DataVersion"]), _unfilled=True)
    _check_cells(schematic.volume, len(root["blocks"]), max_cells, path)
    schematic.source_format = "structure"

    palettes = root.get("palettes")
    if palettes is not None:
        if not isinstance(palettes, TagList) or not palettes:
            raise NBTError(f"{path!r}: 'palettes' holds no palette")
        palette_tag = palettes[0]
        schematic.source_palettes = len(palettes)
    else:
        palette_tag = root["palette"]
        schematic.source_palettes = 1
    states = [BlockState.from_nbt(entry) for entry in palette_tag]

    void = schematic._intern(BlockState(STRUCTURE_VOID))
    schematic._blocks = [void] * schematic.volume
    slots = [schematic._intern(state) for state in states]
    for entry in root["blocks"]:
        x, y, z = _ints(entry.get("pos"), 3, f"{path!r} block pos")
        index = int(entry.get("state", TagInt(-1)))
        if not 0 <= index < len(slots):
            raise NBTError(f"{path!r}: block at ({x}, {y}, {z}) names palette entry "
                           f"{index} of {len(slots)}")
        schematic._blocks[schematic._index(x, y, z)] = slots[index]
        data = entry.get("nbt")
        if isinstance(data, TagCompound):
            if "id" not in data:
                raise NBTError(f"{path!r}: the block entity at ({x}, {y}, {z}) has no id")
            schematic.block_entities[(x, y, z)] = _copy_tag(data)
    for entry in root.get("entities") or []:
        pos = entry.get("pos")
        if not isinstance(pos, TagList) or len(pos) != 3:
            raise NBTError(f"{path!r}: an entity without a 3-number pos")
        at = [float(v) for v in pos]
        data = entry.get("nbt")
        if isinstance(data, TagCompound) and not data:
            # What the game keeps for an entity it saved nothing for: a
            # rider, which its vehicle's Passengers carry whole.
            continue
        if not isinstance(data, TagCompound) or "id" not in data:
            raise NBTError(f"{path!r}: an entity at {tuple(at)} has no id")
        data = _copy_tag(data)
        # Every position the entity stores is the world's at capture: take
        # them back by the corner the capture stood at, so a bed, an old
        # Leash and a rider move with the paste as its other entities do.
        corner = _capture_corner(data, at)
        if corner is not None and any(corner):
            _shift_entity(data, -corner[0], -corner[1], -corner[2])
        # Then what the game writes when it places the entity.
        data["Pos"] = TagList([TagDouble(v) for v in at], TAG_DOUBLE)
        if _attached_block(data):
            block = _ints(entry.get("blockPos"), 3,
                          f"{path!r}: the {data['id']} at {tuple(at)} is attached "
                          f"to a block, and its blockPos")
            if "block_pos" in data:
                data["block_pos"] = TagIntArray(block)
            for axis, name in enumerate(_TILE):
                if name in data:
                    data[name] = TagInt(block[axis])
        schematic.entities.append(data)
    return schematic


def structure_root(schematic) -> TagCompound:
    """The structure file a schematic is: every cell but its
    ``structure_void`` ones listed, those without a block entity first and
    each run in ``y, x, z`` order, as the game lists them, and every entity
    as if captured from the schematic's own origin, its ``blockPos`` as the
    game records one."""
    modern = schematic.data_version >= MODERN_STATE_DATA_VERSION
    width, height, length = schematic.size
    order: dict[int, int] = {}
    palette = TagList(element_type=TAG_COMPOUND)
    plain, holding = [], []
    for y in range(height):
        for x in range(width):
            for z in range(length):
                slot = schematic._blocks[schematic._index(x, y, z)]
                state = schematic._palette[slot]
                if state.name == STRUCTURE_VOID:
                    continue
                if slot not in order:
                    order[slot] = len(order)
                    palette.append(full_state_tag(state, modern=modern))
                entry = TagCompound({
                    "pos": TagList([TagInt(x), TagInt(y), TagInt(z)], TAG_INT),
                    "state": TagInt(order[slot]),
                })
                data = schematic.block_entities.get((x, y, z))
                if data is not None:
                    entry["nbt"] = _copy_tag(data)
                    holding.append(entry)
                else:
                    plain.append(entry)
    blocks = TagList(plain + holding, TAG_COMPOUND if plain or holding else TAG_END)
    entities = TagList(element_type=TAG_COMPOUND if schematic.entities else TAG_END)
    for data in schematic.entities:
        if "id" not in data:
            raise NBTError("an entity in this schematic has no 'id'")
        pos = [float(v) for v in data["Pos"]]
        block = _structure_block_pos(data, pos)
        entities.append(TagCompound({
            "pos": TagList([TagDouble(v) for v in pos], TAG_DOUBLE),
            "blockPos": TagList([TagInt(v) for v in block], TAG_INT),
            "nbt": _copy_tag(data),
        }))
    return TagCompound({
        "size": TagList([TagInt(width), TagInt(height), TagInt(length)], TAG_INT),
        "entities": entities,
        "blocks": blocks,
        "palette": palette,
        "DataVersion": TagInt(schematic.data_version),
    })
