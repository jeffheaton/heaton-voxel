"""The layout text a machine's verdicts are pinned to, and its digest.

A layout is a machine's blocks and where they stand relative to one
another, with what its block entities hold and the entities that stand in
it, and nothing else: the game judges those, so a verdict is pinned to
them. This module is the one place the text is written, so a circuit's
digest (``Circuit.layout_digest``, of its rule, and
``Circuit.placed_digest``, of the layout as placed) and a schematic's
(``scenario.schematic_digest``, of the structure the game ran) cannot
drift apart: each hands its cells here, and its block entities and
entities as the tails of their lines.

The text, format 1 (``LAYOUT_FORMAT``), of a layout that holds no block
entity and no entity::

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
order.

Format 2 (``CONTENTS_FORMAT``), of a layout that holds a block entity or
an entity, is format 1's size and cell lines under its own header, then a
line for each block entity and a line for each entity::

    heaton-voxel circuit layout 2
    size {w} {h} {l}
    {x} {y} {z} {state}
    ...
    block_entity {x} {y} {z} {kind} {canonical}
    ...
    entity {x} {y} {z} {kind} {on} {canonical}
    ...

Everything after a line's coordinates is its tail, which the caller
renders and this module writes as given: for a block entity its type, a
space and the canonical text of its contents (``Contents.canonical()``);
for an entity its type, the side of its cell a frame or a painting hangs
on or ``-`` for a cart, and the canonical text of the occupant
(``Occupant.canonical()``). So a tail says what is meant to stand there,
never the bytes a game version renders from it: a layout's digest reads
no game's template, and a verdict names the game that ran it. A tail is
held to one line of text: not empty, no space at either end, and none of
the characters that end a line or are no text -- a control character (C0,
DEL or C1), the line separator or the paragraph separator (U+2028,
U+2029), a lone surrogate. That is the same rule under every Python, where
``str.isprintable`` follows each version's own Unicode tables; and since
every character ``str.splitlines`` ends a line at is among them, a tail is
one line however its text is split.

A block entity's line gives its cell, which is one of the layout's cells:
a block entity is a block's. Whether the block there keeps one, and of
what type, is the circuit's to judge, not the text's. An entity's line
gives its anchor, the cell its caller names for it -- a frame's or a
painting's own cell, the cell a cart stands in -- inside the cells' box or
not. The block
entities' lines run in the ``(y, z, x)`` order of their cells, and the
entities' in the ``(y, z, x)`` order of their anchors, then by tail, two
alike being two lines. Every offset is from the low corner of the cells'
box, and ``size`` is that box alone, so an entity anchored outside it --
a frame or a painting hung on an outer face of the layout, a cart beside
it -- has an
offset below 0 or past the size. With no block entity and no entity the
text is format 1's, byte for byte, so no format-1 digest ever moves.

:func:`layout_digest` is the sha256 of the text, in hex. Smooth stone
under a repeater facing west -- ``Part.repeater((0, 0, 0),
toward="east")`` on its floor block -- is::

    heaton-voxel circuit layout 1
    size 1 2 1
    0 0 0 minecraft:smooth_stone
    0 1 0 minecraft:repeater[delay=1,facing=west,locked=false,powered=false]

whose digest is ``d46e7033...56e89427``; with the repeater facing north,
``f0611b14...91398574``. A chest on smooth stone, its block entity given
the tail ``minecraft:chest {}``, is::

    heaton-voxel circuit layout 2
    size 1 2 1
    0 0 0 minecraft:smooth_stone
    0 1 0 minecraft:chest[facing=north,type=single,waterlogged=false]
    block_entity 0 1 0 minecraft:chest {}

whose digest is ``3b724ae2...c64479ff``.
"""

from __future__ import annotations

import functools
import hashlib

from ....blocks import AIR_BLOCKS, BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID

__all__ = ["CONTENTS_FORMAT", "LAYOUT_FORMAT", "LAYOUT_HEADER", "cells_box",
           "layout_digest", "layout_format", "layout_text", "state_text"]

#: The format number the header line carries. A change to what the text
#: holds is a new format, and every verdict pinned to the old one reruns.
#: Format 1 is a layout of blocks alone.
LAYOUT_FORMAT = 1

#: The words a layout text's header puts before its format number.
_HEADER_WORDS = "heaton-voxel circuit layout"

#: The first line of a layout text of format 1.
LAYOUT_HEADER = f"{_HEADER_WORDS} {LAYOUT_FORMAT}"

#: The format of a layout that holds a block entity or an entity: format
#: 1's lines under its own header, then a line for each. A layout holding
#: neither is written in format 1, so no format-1 digest moves.
CONTENTS_FORMAT = 2

#: What no tail holds but the lone surrogates (refused apart, by range):
#: every control character, C0, DEL and C1, and the line and paragraph
#: separators -- among them every character ``str.splitlines`` ends a line
#: at. A fixed set, so the rule is the same under every Python.
_NO_TAIL = frozenset(chr(code) for code in (*range(0x20), *range(0x7F, 0xA0),
                                             0x2028, 0x2029))


@functools.lru_cache(maxsize=1 << 15)
def _state_text(state: BlockState) -> str:
    return str(state.canonical())


def state_text(state: BlockState) -> str:
    """``state`` as a layout line writes it: ``str(state.canonical())``,
    worked out once a state, since a layout of a thousand cells is a dozen
    states and each of its digests writes every cell."""
    return _state_text(state)


def _cell(cell, what: str = "a layout cell") -> tuple[int, int, int]:
    """``cell`` as three ints, or an NBTError naming it as ``what``."""
    try:
        x, y, z = cell
    except (TypeError, ValueError):
        raise NBTError(f"{what} is (x, y, z), not {cell!r}") from None
    for value in (x, y, z):
        if isinstance(value, bool) or not isinstance(value, int):
            raise NBTError(f"{what} is three whole numbers, not {cell!r}")
    return x, y, z


def _tail(tail, where: str) -> str:
    """``tail`` if it is one line of text (the module docstring has the
    rule), else an NBTError saying what ``where`` carries."""
    if (isinstance(tail, str) and tail and tail[0] != " " and tail[-1] != " "
            and not any(ch in _NO_TAIL or 0xD800 <= ord(ch) <= 0xDFFF
                        for ch in tail)):
        return tail
    raise NBTError(f"{where} carries {tail!r}, and a layout line's tail is "
                   f"one line of text: not empty, no space at either end, "
                   f"and no control character, line or paragraph separator "
                   f"or lone surrogate")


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


def layout_format(block_entities=None, entities=None) -> int:
    """The format of a layout text holding ``block_entities`` and
    ``entities``: :data:`LAYOUT_FORMAT` when both are None or empty,
    :data:`CONTENTS_FORMAT` otherwise. Each is judged by its length alone,
    whatever it holds, so a circuit may ask with its own values before it
    renders a tail; one with no length (an iterator) is an NBTError."""
    for what, shape, given in (
            ("block entities", "a mapping {cell: tail}", block_entities),
            ("entities", "a sequence of (anchor, tail) pairs", entities)):
        if given is None:
            continue
        try:
            held = len(given)
        except TypeError:
            raise NBTError(f"a layout's {what} are None or {shape}, counted "
                           f"by their length, and {given!r} has no "
                           f"length") from None
        if held:
            return CONTENTS_FORMAT
    return LAYOUT_FORMAT


def _block_entity_lines(block_entities, held) -> list:
    """``block_entities``, None or a mapping ``{cell: tail}``, as
    ``[((y, z, x), tail), ...]`` in that order: each cell one of ``held``,
    the layout's own cells, and each tail one line of text."""
    if block_entities is None:
        return []
    items = getattr(block_entities, "items", None)
    if not callable(items):
        raise NBTError(f"a layout's block entities are a mapping "
                       f"{{cell: tail}}, one a cell, not {block_entities!r}")
    rows = []
    for cell, tail in items():
        x, y, z = _cell(cell, "a layout's block entity cell")
        if (x, y, z) not in held:
            raise NBTError(f"a layout's block entity at {cell!r} stands "
                           f"under no block of the layout: a block entity "
                           f"is a block's, so its cell is one of the "
                           f"layout's cells")
        rows.append(((y, z, x), _tail(tail, f"the block entity at {cell!r}")))
    rows.sort(key=lambda row: row[0])
    return rows


def _entity_lines(entities) -> list:
    """``entities``, None or a sequence of ``(anchor, tail)`` pairs, as
    ``[((y, z, x), tail), ...]`` in that order and then by tail: each
    anchor three whole numbers, inside the cells' box or not, and each
    tail one line of text."""
    if entities is None:
        return []
    if callable(getattr(entities, "items", None)):
        raise NBTError(f"a layout's entities are a sequence of (anchor, "
                       f"tail) pairs, since two may stand at one anchor, "
                       f"not a mapping: {entities!r}")
    try:
        given = list(entities)
    except TypeError:
        raise NBTError(f"a layout's entities are a sequence of (anchor, "
                       f"tail) pairs, not {entities!r}") from None
    rows = []
    for entry in given:
        try:
            anchor, tail = entry
        except (TypeError, ValueError):
            raise NBTError(f"a layout's entity is an (anchor, tail) pair, "
                           f"not {entry!r}") from None
        x, y, z = _cell(anchor, "a layout's entity anchor")
        rows.append(((y, z, x), _tail(tail, f"the entity at {anchor!r}")))
    rows.sort()
    return rows


def layout_text(cells, *, header: str | None = None, text=None,
                block_entities=None, entities=None) -> str:
    """The layout text of ``cells``, a mapping ``{(x, y, z): BlockState}``,
    with ``block_entities``, None or a mapping ``{cell: tail}`` over cells
    of ``cells``, and ``entities``, None or a sequence of ``(anchor,
    tail)`` pairs in the same coordinates (the module docstring has the
    format). Both None or empty, it is format 1's text.

    ``header`` replaces the first line, which is otherwise ``heaton-voxel
    circuit layout`` and the text's :func:`layout_format`, and
    ``text(cell, state)`` a cell line's state part, so a text derived from
    the layout (``Circuit.class_text``) keeps its order and form; a tail is
    written as given either way.

    Raises :class:`NBTError` for no cell, a malformed cell, a value that
    is not a :class:`~heaton_voxel.blocks.BlockState`, and an air or a
    structure void, which are no cell of a machine; for a block entity at
    a cell ``cells`` does not hold, which stands under no block of the
    layout; for a malformed anchor or entry; and for a tail that is no one
    line of text."""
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
    contents = _block_entity_lines(
        block_entities, {(x, y, z) for (y, z, x), _, _ in rows})
    occupants = _entity_lines(entities)
    if header is None:
        header = f"{_HEADER_WORDS} {layout_format(contents, occupants)}"
    lines = [header, f"size {w} {h} {l}"]
    for (y, z, x), cell, state in rows:
        part = state_text(state) if text is None else text(cell, state)
        lines.append(f"{x - x0} {y - y0} {z - z0} {part}")
    lines += [f"block_entity {x - x0} {y - y0} {z - z0} {tail}"
              for (y, z, x), tail in contents]
    lines += [f"entity {x - x0} {y - y0} {z - z0} {tail}"
              for (y, z, x), tail in occupants]
    return "\n".join(lines) + "\n"


def layout_digest(cells, *, block_entities=None, entities=None) -> str:
    """The sha256 of :func:`layout_text` of ``cells``, ``block_entities``
    and ``entities``, in hex: what a verdict is pinned to."""
    return hashlib.sha256(layout_text(
        cells, block_entities=block_entities,
        entities=entities).encode("utf-8")).hexdigest()
