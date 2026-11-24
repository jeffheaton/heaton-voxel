"""The layout text a machine's verdicts are pinned to, and its digest.

A layout is a machine's blocks and where they stand relative to one
another, and nothing else: the game judges blocks, so a verdict is pinned
to them. This module is the one place the text is written, so a circuit's
digest (``Circuit.layout_digest``, of its rule, and
``Circuit.placed_digest``, of the layout as placed) and a schematic's
(``scenario.schematic_digest``, of the structure the game ran) cannot
drift apart: each hands its cells here.

The text, format 1 (``LAYOUT_FORMAT``)::

    heaton-voxel circuit layout 1
    size {w} {h} {l}
    {x} {y} {z} {state}
    ...

UTF-8; every line, the last included, ends in one newline, and there is
no other whitespace. The second line is the size of the bounding box of
the cells. Then one line a cell, in ``(y, z, x)`` order, its coordinates
less the box's low corner -- so moving a layout never moves its digest --
and its state as :func:`state_text` writes it: the id, then every
property the block has, its defaults filled from the 26.3 table, in name
order, or the bare id for a block with none
(:meth:`~heaton_voxel.blocks.BlockState.canonical`). A property the block
does not take is kept as given: whether the game takes it is the
Builder's to judge, not the digest's.

Not in it: any of the game's airs and ``minecraft:structure_void``, which
are no cell of a machine (a cell a machine keeps clear is its volume, and
the test server clears a structure's box to air before it places one); a
circuit's name, ports, nets, volume and casing marks; a schematic's
DataVersion (a verdict names its game), offset, metadata and palette
order. Format 1 holds no block entity and no entity; a later format
appends a section for each only when it is non-empty, so no format-1
digest ever moves.

:func:`layout_digest` is the sha256 of the text, in hex. Smooth stone
under a repeater facing west -- ``Part.repeater((0, 0, 0),
toward="east")`` on its floor block -- is::

    heaton-voxel circuit layout 1
    size 1 2 1
    0 0 0 minecraft:smooth_stone
    0 1 0 minecraft:repeater[delay=1,facing=west,locked=false,powered=false]

whose digest is ``d46e7033...56e89427``; with the repeater facing north,
``f0611b14...91398574``.
"""

from __future__ import annotations

import hashlib

from ....blocks import AIR_BLOCKS, BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID

__all__ = ["LAYOUT_FORMAT", "LAYOUT_HEADER", "cells_box", "layout_digest",
           "layout_text", "state_text"]

#: The format number the header line carries. A change to what the text
#: holds is a new format, and every verdict pinned to the old one reruns.
LAYOUT_FORMAT = 1

#: The first line of every layout text.
LAYOUT_HEADER = f"heaton-voxel circuit layout {LAYOUT_FORMAT}"


def state_text(state: BlockState) -> str:
    """``state`` as a layout line writes it: ``str(state.canonical())``."""
    return str(state.canonical())


def _cell(cell) -> tuple[int, int, int]:
    """``cell`` as three ints, or an NBTError naming it."""
    try:
        x, y, z = cell
    except (TypeError, ValueError):
        raise NBTError(f"a layout cell is (x, y, z), not {cell!r}") from None
    for value in (x, y, z):
        if isinstance(value, bool) or not isinstance(value, int):
            raise NBTError(f"a layout cell is three whole numbers, not {cell!r}")
    return x, y, z


def cells_box(cells) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """``((x0, y0, z0), (w, h, l))``: the low corner and the size of the
    bounding box of ``cells``, any iterable of ``(x, y, z)``. Raises
    :class:`NBTError` for no cell or a malformed one."""
    found = [_cell(cell) for cell in cells]
    if not found:
        raise NBTError("a layout has at least one cell, and this one has none")
    low = tuple(min(cell[axis] for cell in found) for axis in range(3))
    high = tuple(max(cell[axis] for cell in found) for axis in range(3))
    return low, tuple(top - bottom + 1 for bottom, top in zip(low, high))


def layout_text(cells, *, header: str = LAYOUT_HEADER, text=None) -> str:
    """The layout text of ``cells``, a mapping ``{(x, y, z): BlockState}``
    (the module docstring has the format). ``header`` replaces the first
    line and ``text(cell, state)`` a line's state part, so a text derived
    from the layout (``Circuit.class_text``) keeps its order and form.

    Raises :class:`NBTError` for no cell, a malformed cell, a value that
    is not a :class:`~heaton_voxel.blocks.BlockState`, and an air or a
    structure void, which are no cell of a machine."""
    rows = []
    for cell, state in cells.items():
        x, y, z = _cell(cell)
        if not isinstance(state, BlockState):
            raise NBTError(f"a layout holds a BlockState in every cell, and "
                           f"{cell!r} holds {state!r}")
        if state.name in AIR_BLOCKS or state.name == STRUCTURE_VOID:
            raise NBTError(f"{cell!r} holds {state}, which is no cell of a "
                           f"machine: leave it out of the layout")
        rows.append(((y, z, x), cell, state))
    (x0, y0, z0), (w, h, l) = cells_box([(x, y, z) for (y, z, x), _, _ in rows])
    rows.sort(key=lambda row: row[0])
    lines = [header, f"size {w} {h} {l}"]
    for (y, z, x), cell, state in rows:
        part = state_text(state) if text is None else text(cell, state)
        lines.append(f"{x - x0} {y - y0} {z - z0} {part}")
    return "\n".join(lines) + "\n"


def layout_digest(cells) -> str:
    """The sha256 of :func:`layout_text` of ``cells``, in hex: what a
    verdict is pinned to."""
    return hashlib.sha256(layout_text(cells).encode("utf-8")).hexdigest()
