"""Quick pictures of a world, for eyes rather than pipelines.

Three renderers cover most "what is actually there?" questions, one per
axis you can hold still:

    from heaton_voxel.craft import render_area, render_slice, render_plan

    render_area(save, (x0, 0, z0), (x1, 0, z1), "site.png", scale=4)
    render_slice(save, "x", 169, (0, 55, 20), (0, 150, 164), "profile.png")
    render_plan(save, 66, (x0, 0, z0), (x1, 0, z1), "floor.png", scale=4)

:func:`render_area` is a top-down map of a box -- each column colored by its
surface block, shaded by slope, water darkened by depth. :func:`render_slice`
is a vertical cutaway along one plane -- the castle-and-dungeon cross-section
view -- with open sky and covered interior shaded differently so caves read
as caves. :func:`render_plan` is the third: a horizontal cut at one ``y``,
the architect's floor plan, which answers what an area map cannot -- where
the doors are, whether a wall is solid or has a gap in it, whether that room
is actually enclosed at head height. An area map draws the roof over all of
it; a slice shows one line through it; a plan shows the whole story.

Both build on two pieces that are useful on their own and shared with
``examples/world_map.py``: :class:`PNGWriter`, a streaming stdlib-only PNG
encoder, and :class:`ColorMap`, a best-effort block-to-RGB resolver over
the tables in :mod:`heaton_voxel.craft.colors`. The colors are game
knowledge, not format knowledge, and drift as Minecraft adds blocks:
unmatched names draw gray and are counted on the map object
(``colors.unknown``), most frequent first, so the table is easy to extend.
A stair, slab or wall the game has is drawn as the block it is cut from,
and counted as that block when it has no color.

A machine is drawn as text rather than pixels, since what decides it --
which way a repeater points, which sides a dust joins, the signal a cell
holds -- is not a color: :func:`machine_text` cuts one height of a box,
or of a plan laid over it, at two characters a cell. Its ``kind`` view
draws each block by the game's own class (:data:`MACHINE_GLYPHS`) with an
arrow for the way it points; its ``power`` view, the signal each cell
shows by :mod:`heaton_voxel.craft.redstone`'s static model; its ``fault``
view, the cells that model says would change at their next update with no
stimulus, and a piston it holds back, powered and jammed. The last two
say what they read and what they did not judge, and end saying that
nothing here has run the machine: only a verdict of the game's says a
machine ran.
:meth:`~heaton_voxel.craft.build.machines.circuit.Circuit.text` is the
same view of a circuit alone.

There is a CLI: ``python -m heaton_voxel render <world> --area X0 Z0 X1 Z1``.
Nothing here writes to the world.
"""

from __future__ import annotations

import collections
import struct
import zlib

# Every name that means "nothing here": the game's own air tag. The
# renderers shade those by what stands above them rather than coloring
# them, so a room reads as a room.
from ..blocks import AIR_BLOCKS
from ..nbt import NBTError
from .block_facts import (
    classes_of,
    facts,
    family_of,
    holds_water,
    mechanics,
)
from .block_registry import FLUIDS
from .blockinfo import cut_shapes
from .colors import (
    BLOCK_UNKNOWN,
    WOOD_FALLBACK,
    WOOD_SPECIES,
    block_heuristics,
    block_palette,
)
from .errors import Refused
from .survey import walk_surface

__all__ = [
    "PNGWriter",
    "ColorMap",
    "UNGENERATED",
    "UNREADABLE",
    "render_area",
    "render_slice",
    "render_plan",
    "render_elevation",
    "MACHINE_MODES",
    "MACHINE_GLYPHS",
    "machine_text",
]

UNGENERATED = (0, 0, 0)
UNREADABLE = (255, 0, 255)  # magenta: there is something here we cannot read
SKY = (150, 185, 225)
CAVE = (28, 26, 32)  # air below cover: the inside of the ground


# --------------------------------------------------------------------------
# Streaming PNG writer (stdlib only -- a PNG is just zlib plus four chunks)
# --------------------------------------------------------------------------


class PNGWriter:
    """Writes a truecolor PNG one row at a time.

    Buffering the whole image would cost width*height*3 bytes; feeding rows
    through a zlib compressor as they are produced keeps that flat.
    """

    def __init__(self, path: str, width: int, height: int, level: int = 6):
        self.width, self.height = width, height
        self._handle = open(path, "wb")
        self._rows = 0
        self._handle.write(b"\x89PNG\r\n\x1a\n")
        self._chunk(
            b"IHDR",
            struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0),  # 8-bit RGB
        )
        self._deflate = zlib.compressobj(level)
        self._pending = bytearray()

    def _chunk(self, tag: bytes, data: bytes) -> None:
        self._handle.write(struct.pack(">I", len(data)))
        self._handle.write(tag)
        self._handle.write(data)
        self._handle.write(struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    def write_row(self, row: bytes) -> None:
        if len(row) != self.width * 3:
            raise ValueError(f"row is {len(row)} bytes, expected {self.width * 3}")
        # 0 = no per-scanline filter. Filtering would compress better but costs
        # far more than it saves on imagery this flat.
        self._pending += self._deflate.compress(b"\x00" + row)
        self._rows += 1
        if len(self._pending) >= 1 << 20:
            self._chunk(b"IDAT", bytes(self._pending))
            self._pending.clear()

    def close(self) -> None:
        self._pending += self._deflate.flush()
        if self._pending:
            self._chunk(b"IDAT", bytes(self._pending))
        self._chunk(b"IEND", b"")
        self._handle.close()
        if self._rows != self.height:
            raise ValueError(f"wrote {self._rows} rows, declared {self.height}")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is None:
            self.close()
        else:
            self._handle.close()


# --------------------------------------------------------------------------
# Block colors
# --------------------------------------------------------------------------

# The tables live in craft.colors, the one place a color changes; the Unity
# generators read them there too. These two aliases keep ColorMap's
# resolution below reading the way it always has.
_HEURISTICS = block_heuristics()
_WOODS = WOOD_SPECIES


def build_palette() -> dict:
    """Name -> RGB as :class:`ColorMap` draws it: the table from
    :func:`heaton_voxel.craft.colors.block_palette`, with air mapped to
    :data:`UNGENERATED`, the background the renderers shade air against."""
    table = block_palette()
    table.update(dict.fromkeys(sorted(AIR_BLOCKS), UNGENERATED))
    return table


class ColorMap:
    """Block name to RGB, with a record of what it could not place.

    Resolves against :mod:`heaton_voxel.craft.colors` in the order the
    generated C# does: the exact table; then, for a stair, slab or wall the
    game has and the table does not name, the block it is cut from
    (:func:`heaton_voxel.craft.blockinfo.cut_shapes`), resolved by the
    rungs below; then the ordered substring rules, then the wood fallback,
    then ``unknown``. So an oak stair is drawn as oak planks and a quartz
    slab as quartz, where a single stair-and-slab gray used to draw every
    one; a modded stair, which the game's registry does not name, still
    falls to that gray rule.

    ``unknown`` counts every call the ladder could not place, keyed by the
    name it could not place: for a cut shape that is its block, so one
    missing color is one entry however many of its cuts a world holds.
    ``stale_maps`` is what :func:`render_area` could not trust: the columns
    of the map it drew from that disagree with the blocks, by chunk.
    """

    def __init__(self, unknown=BLOCK_UNKNOWN):
        self.table = build_palette()
        self.unknown_color = unknown
        self.unknown = {}
        self.stale_maps = {}
        self._unmapped = set()
        self._cache = {}
        self._cut = cut_shapes()

    def __call__(self, name: str):
        # Before the cache, so that a cut is cached and counted as its
        # block on every call (see below).
        if name not in self.table:
            name = self._cut.get(name, name)
        found = self._cache.get(name)
        if found is None:
            found = self.table.get(name)
            if found is None:
                for needle, rgb in _HEURISTICS:
                    if needle in name:
                        found = rgb
                        break
            if found is None and any(w in name for w in _WOODS):
                found = WOOD_FALLBACK
            if found is None:
                found = self.unknown_color
                self._unmapped.add(name)
            self._cache[name] = found
        # Counted on every call, not just the first -- the cache above would
        # otherwise make every unmapped block look like it occurred once.
        if name in self._unmapped:
            self.unknown[name] = self.unknown.get(name, 0) + 1
        return found


# --------------------------------------------------------------------------
# Area render -- top-down
# --------------------------------------------------------------------------


def _scaled_rows(png: PNGWriter, row: bytes, scale: int) -> None:
    if scale > 1:
        row = b"".join(row[i:i + 3] * scale for i in range(0, len(row), 3))
    for _ in range(scale):
        png.write_row(row)


def render_area(
    save,
    corner1,
    corner2,
    path: str,
    *,
    dimension: str | None = None,
    heightmap: str = "WORLD_SURFACE",
    scale: int = 1,
    shade: bool = True,
    colors: ColorMap | None = None,
) -> ColorMap:
    """Top-down PNG of the box between two corners. Read-only.

    Each column is the color of its surface block (per ``heightmap``),
    shaded by slope against the column to its north, water darkened by its
    depth as :func:`~heaton_voxel.craft.survey.walk_surface` reads it --
    walked down to the bed, so a lake keeps its depth in a chunk an earlier
    ``rebuild_heightmaps`` left without ``OCEAN_FLOOR``. Kelp, seagrass and
    anything waterlogged drawn above the bed are darkened with the water
    around them. Black is ungenerated or not-yet-surfaced
    ground; magenta is a chunk that exists but cannot be read. ``y`` in the
    corners is ignored. ``scale`` repeats pixels, nearest-neighbor.

    The picture is what the stored map says, and a map can be wrong: a
    build pasted without a rebuild draws as the ground under it. So every
    finished chunk the picture touches is read against its blocks, and the
    disagreement goes in ``stale_maps``.

    Returns the :class:`ColorMap` used, whose ``unknown`` dict names any
    block the palette could not place -- report it, most frequent first --
    and whose ``stale_maps`` names the chunks this picture misdraws.
    """
    dim = save.dimension(dimension)
    x0, x1 = sorted((int(corner1[0]), int(corner2[0])))
    z0, z1 = sorted((int(corner1[2]), int(corner2[2])))
    colors = colors if colors is not None else ColorMap()

    with PNGWriter(path, (x1 - x0 + 1) * scale, (z1 - z0 + 1) * scale) as png:
        previous: list[int | None] = [None] * (x1 - x0 + 1)
        for z in range(z0, z1 + 1):
            row = bytearray()
            for i, x in enumerate(range(x0, x1 + 1)):
                try:
                    top = dim.surface_y(x, z, heightmap)
                except NBTError:
                    row += bytes(UNREADABLE)
                    previous[i] = None
                    continue
                if top is None:
                    unreadable = False
                    try:
                        unreadable = (
                            dim.chunk(x >> 4, z >> 4) is not None
                            and dim.chunk(x >> 4, z >> 4).data is None
                        )
                    except NBTError:
                        unreadable = True
                    row += bytes(UNREADABLE if unreadable else UNGENERATED)
                    previous[i] = None
                    continue
                state = save.get_block(x, top, z, dimension=dimension)
                r, g, b = colors(state.name)
                if holds_water(state.name, state.properties):
                    # The column reader's depth, walked down through the water
                    # to its bed whatever maps a rebuild left -- so an edited
                    # lake keeps its depth. Only over the bed: a waterlogged
                    # stair on the seabed, drawn by OCEAN_FLOOR, is the bed
                    # and not the sea.
                    probe = walk_surface(save, x, z, dimension=dimension)
                    depth = (probe.water if probe is not None and top > probe.y
                             else 0)
                    if depth > 0:
                        k = 1.0 - min(depth, 32) / 44.0
                        r, g, b = int(r * k), int(g * k), int(b * k)
                if shade and previous[i] is not None:
                    delta = top - previous[i]
                    if delta:
                        factor = 1.16 if delta > 0 else 0.84
                        if abs(delta) > 3:
                            factor = 1.30 if delta > 0 else 0.72
                        r = min(255, int(r * factor))
                        g = min(255, int(g * factor))
                        b = min(255, int(b * factor))
                previous[i] = top
                row += bytes((r, g, b))
            _scaled_rows(png, bytes(row), scale)
    for chunk_x in range(x0 >> 4, (x1 >> 4) + 1):
        for chunk_z in range(z0 >> 4, (z1 >> 4) + 1):
            try:
                accessor = dim.blocks(chunk_x, chunk_z)
            except NBTError:
                continue                    # already drawn magenta
            if accessor is None or accessor.legacy or not accessor.finished:
                continue
            wrong = accessor.stale_heightmaps().get(heightmap)
            if wrong:
                colors.stale_maps[(chunk_x, chunk_z)] = wrong
    return colors


# --------------------------------------------------------------------------
# Plan render -- a horizontal cutaway at one height
# --------------------------------------------------------------------------


def render_plan(
    save,
    y: int,
    corner1,
    corner2,
    path: str,
    *,
    dimension: str | None = None,
    scale: int = 1,
    colors: ColorMap | None = None,
) -> ColorMap:
    """Floor plan of one story: a horizontal cut at ``y``. Read-only.

    Every cell is the block standing at exactly that height, so walls read
    as walls and their doorways read as gaps -- the picture an area map
    cannot give you, because an area map draws the roof over the whole
    building. Cut at a floor's head height to find the way in.

    Air is shaded two ways, on the same reasoning :func:`render_slice`
    uses: air with sky above it is open ground and draws light, air with
    something above it is *inside* and draws cave-dark. That single
    distinction is what makes a room read as a room and a courtyard read
    as a courtyard. Black is ungenerated, magenta a chunk that cannot be
    read; ``y`` in the corners is ignored in favor of the ``y``
    argument.

    Returns the :class:`ColorMap` used, whose ``unknown`` dict names any
    block the palette could not place.
    """
    dim = save.dimension(dimension)
    y = int(y)
    x0, x1 = sorted((int(corner1[0]), int(corner2[0])))
    z0, z1 = sorted((int(corner1[2]), int(corner2[2])))
    colors = colors if colors is not None else ColorMap()

    with PNGWriter(path, (x1 - x0 + 1) * scale, (z1 - z0 + 1) * scale) as png:
        for z in range(z0, z1 + 1):
            row = bytearray()
            for x in range(x0, x1 + 1):
                try:
                    state = save.get_block(x, y, z, dimension=dimension)
                except NBTError:
                    row += bytes(UNREADABLE)
                    continue
                if state is None:
                    # No block here: either nothing generated, or a chunk
                    # that exists and cannot be read -- never the same thing.
                    unreadable = False
                    try:
                        chunk = dim.chunk(x >> 4, z >> 4)
                        unreadable = chunk is not None and chunk.data is None
                    except NBTError:
                        unreadable = True
                    row += bytes(UNREADABLE if unreadable else UNGENERATED)
                    continue
                if state.name in AIR_BLOCKS:
                    try:
                        top = dim.surface_y(x, z, "WORLD_SURFACE")
                    except NBTError:
                        top = None
                    row += bytes(CAVE if top is not None and top > y else SKY)
                    continue
                row += bytes(colors(state.name))
            _scaled_rows(png, bytes(row), scale)
    return colors


# --------------------------------------------------------------------------
# Slice render -- a vertical cutaway
# --------------------------------------------------------------------------


def render_slice(
    save,
    axis: str,
    at: int,
    corner1,
    corner2,
    path: str,
    *,
    dimension: str | None = None,
    scale: int = 1,
    colors: ColorMap | None = None,
) -> ColorMap:
    """Vertical cutaway PNG along one plane. Read-only.

    ``axis`` is ``"x"`` or ``"z"``: the coordinate held fixed at ``at``.
    The image spans the *other* horizontal axis and the y range of the
    corners, top of the world at the top of the picture. Air is sky-blue
    where it is open to the sky within the rendered span, and cave-dark
    where something solid sits above it -- which is what makes dungeons,
    caves and interiors legible. Ungenerated ground is near-black.

    This is the picture that answers "did the stairway actually reach the
    dungeon": geometry that a top-down map cannot show.
    """
    if axis not in ("x", "z"):
        raise ValueError(f"axis must be 'x' or 'z', got {axis!r}")
    y0, y1 = sorted((int(corner1[1]), int(corner2[1])))
    if axis == "x":
        a0, a1 = sorted((int(corner1[2]), int(corner2[2])))
    else:
        a0, a1 = sorted((int(corner1[0]), int(corner2[0])))
    colors = colors if colors is not None else ColorMap()
    span = a1 - a0 + 1

    # One pass per column: block names down the plane, and the highest
    # solid block, which decides sky against cave for the air below it.
    names: list[list[str | None]] = []
    tops: list[int | None] = []
    for a in range(a0, a1 + 1):
        x, z = (at, a) if axis == "x" else (a, at)
        column: list[str | None] = []
        top: int | None = None
        for y in range(y1, y0 - 1, -1):
            state = save.get_block(x, y, z, dimension=dimension)
            name = state.name if state is not None else None
            column.append(name)
            if top is None and name is not None and name not in AIR_BLOCKS:
                top = y
        names.append(column)
        tops.append(top)

    with PNGWriter(path, span * scale, (y1 - y0 + 1) * scale) as png:
        for row_index in range(y1 - y0 + 1):
            y = y1 - row_index
            row = bytearray()
            for i in range(span):
                name = names[i][row_index]
                if name is None:
                    row += bytes((18, 18, 22))  # ungenerated
                elif name in AIR_BLOCKS:
                    covered = tops[i] is not None and y < tops[i]
                    row += bytes(CAVE if covered else SKY)
                else:
                    row += bytes(colors(name))
            _scaled_rows(png, bytes(row), scale)
    return colors


# --------------------------------------------------------------------------
# Elevation render -- a building from outside
# --------------------------------------------------------------------------

#: How far each block of depth darkens what stands there, and the most it
#: darkens anything.
_DEPTH_STEP = 0.12
_DEPTH_FLOOR = 0.5


def render_elevation(
    save,
    side: str,
    corner1,
    corner2,
    path: str,
    *,
    dimension: str | None = None,
    scale: int = 1,
    shade: bool = True,
    colors: ColorMap | None = None,
) -> ColorMap:
    """A box as you see it from one side, in PNG. Read-only.

    ``side`` is the compass word you stand on: ``"south"`` looks north at
    the box's south face. Each pixel is the first thing a look straight in
    from that face meets inside the box, which is what
    :func:`render_slice` cannot show: a slice is one plane, so glass set back
    behind its piers and a cornice proud of its wall are in different
    pictures. The picture is as you would see it, so west is on your left
    looking north and on your right looking south, and ``shade`` darkens
    what stands further back than the plane most of the picture stands in,
    so a recess reads as one and a plaza in front of a wall does not put
    the whole wall in shadow. Glass stops a look, as a block.

    Sky is what a look through the whole box meets nothing in. Black is
    ungenerated, magenta a chunk that cannot be read.

    Returns the :class:`ColorMap` used, whose ``unknown`` dict names any
    block the palette could not place.
    """
    if side not in ("north", "south", "east", "west"):
        raise ValueError(f"side must be a compass word, got {side!r}")
    dim = save.dimension(dimension)
    x0, x1 = sorted((int(corner1[0]), int(corner2[0])))
    y0, y1 = sorted((int(corner1[1]), int(corner2[1])))
    z0, z1 = sorted((int(corner1[2]), int(corner2[2])))
    colors = colors if colors is not None else ColorMap()
    xs, zs = range(x0, x1 + 1), range(z0, z1 + 1)
    across, ahead, cell = {
        "south": (xs, range(z1, z0 - 1, -1), lambda a, d, y: (a, y, d)),
        "north": (xs[::-1], zs, lambda a, d, y: (a, y, d)),
        "east": (zs[::-1], range(x1, x0 - 1, -1), lambda a, d, y: (d, y, a)),
        "west": (zs, xs, lambda a, d, y: (d, y, a)),
    }[side]

    def look(a, y):
        """The first thing met, ``(name, depth)``: None for ground not
        generated, or nothing met at all."""
        for depth, d in enumerate(ahead):
            spot = cell(a, d, y)
            state = save.get_block(*spot, dimension=dimension)
            if state is None:
                return None, depth, spot
            if state.name not in AIR_BLOCKS:
                return state.name, depth, spot
        return AIR_BLOCKS, None, None

    rows = [[look(a, y) for a in across] for y in range(y1, y0 - 1, -1)]
    depths = collections.Counter(depth for row in rows for _, depth, _ in row
                                 if depth is not None)
    plane = min(depths, key=lambda depth: (-depths[depth], depth), default=0)

    def pixel(name, depth, spot):
        if name is None:
            try:
                chunk = dim.chunk(spot[0] >> 4, spot[2] >> 4)
                unreadable = chunk is not None and chunk.data is None
            except NBTError:
                unreadable = True
            return UNREADABLE if unreadable else UNGENERATED
        if name is AIR_BLOCKS:
            return SKY
        r, g, b = colors(name)
        if shade and depth > plane:
            k = max(_DEPTH_FLOOR, 1.0 - _DEPTH_STEP * (depth - plane))
            r, g, b = int(r * k), int(g * k), int(b * k)
        return (r, g, b)

    with PNGWriter(path, len(across) * scale, (y1 - y0 + 1) * scale) as png:
        for row in rows:
            line = bytearray()
            for name, depth, spot in row:
                line += bytes(pixel(name, depth, spot))
            _scaled_rows(png, bytes(line), scale)
    return colors


# --------------------------------------------------------------------------
# Machine text -- one height of a machine, two characters a cell
# --------------------------------------------------------------------------

#: The machine views :func:`machine_text` draws: ``kind``, what stands in
#: each cell and which way it points; ``power``, the signal each cell
#: shows; ``fault``, the cells that would change at their next update.
MACHINE_MODES = ("kind", "power", "fault")

#: The kind view's table: one row ``(class, chars, arrow, words)`` a kind
#: of block, in the order they are tried.
#:
#: ``class`` is one of the game's own block classes by its simple name
#: (:func:`~heaton_voxel.craft.block_facts.classes_of`): a block is drawn by
#: the first row naming one of its classes, never by its id. ``chars`` is
#: the character it is drawn with, or several where its state picks one:
#: dust by its shape (``.`` a dot, ``-`` joined east or west only, ``|``
#: north or south only, ``+`` both ways), ``S`` a comparator subtracting,
#: ``Q`` a sticky piston. ``arrow`` is how the second character is drawn:
#: a character drawn as it is, or a rule -- ``output``, the side its signal
#: leaves by, opposite its ``facing``; ``on``, the block it hangs on, by its
#: ``face`` and ``facing``; ``facing``, its ``facing``; ``front``, the front
#: of its ``orientation``; ``east``, a dust's ``-`` where it joins east, so
#: a line along x reads unbroken. Every arrow is a function of the state
#: alone. ``words`` is what the legend says of the row.
#:
#: The six rows with no class are the fallbacks, tried in order once no row
#: names a class of the block: a fluid, a block entity, a signal source, a
#: block that reads a signal, a conductor, and anything else. Rows are only
#: ever appended, so a new one changes a picture only where it draws a
#: block it names.
MACHINE_GLYPHS = (
    ("RedstoneWireBlock", ".-|+", "east",
     "dust: . a dot, - along x, | along z, + both ways"),
    ("RepeaterBlock", "R", "output", "repeater, arrow its output"),
    ("ComparatorBlock", "CS", "output",
     "comparator (S subtracting), arrow its output"),
    ("RedstoneWallTorchBlock", "T", "on",
     "redstone torch, arrow the block it is on"),
    ("RedstoneTorchBlock", "T", "d",
     "redstone torch, arrow the block it is on"),
    ("LeverBlock", "L", "on", "lever, arrow the block it is on"),
    ("ButtonBlock", "B", "on", "button, arrow the block it is on"),
    ("BasePressurePlateBlock", "_", "d", "pressure plate"),
    ("RedstoneLampBlock", "O", " ", "redstone lamp"),
    ("ObserverBlock", "E", "output", "observer, arrow its output"),
    ("PistonBaseBlock", "PQ", "facing",
     "piston (Q sticky), arrow the way it pushes"),
    ("PistonHeadBlock", "=", "facing", "piston arm"),
    ("MovingPistonBlock", "M", " ", "moving piston"),
    ("HopperBlock", "H", "facing", "hopper, arrow where it sends items"),
    ("DropperBlock", "D", "facing", "dropper, arrow the way it fires"),
    ("DispenserBlock", "X", "facing", "dispenser, arrow the way it fires"),
    ("CrafterBlock", "F", "front", "crafter, arrow its front"),
    ("NoteBlock", "N", " ", "note block"),
    ("CopperBulbBlock", "U", " ", "copper bulb"),
    ("TntBlock", "&", " ", "TNT"),
    ("DaylightDetectorBlock", "Y", " ", "daylight detector"),
    ("TargetBlock", "@", " ", "target"),
    ("PoweredBlock", "*", " ", "block of redstone"),
    ("SlimeBlock", "s", " ", "slime block"),
    ("HoneyBlock", "h", " ", "honey block"),
    ("DoorBlock", "/", "facing", "door"),
    ("TrapDoorBlock", "t", "facing", "trapdoor"),
    ("FenceGateBlock", "g", "facing", "fence gate"),
    ("BaseRailBlock", "r", " ", "rail"),
    ("ChestBlock", "c", "facing", "chest"),
    ("BarrelBlock", "b", "facing", "barrel"),
    ("AbstractFurnaceBlock", "f", "facing", "furnace"),
    (None, "~", "~", "water or lava, or a block that always holds water"),
    (None, "e", " ", "a block entity no row names"),
    (None, "$", " ", "a signal source no row names"),
    (None, "%", " ", "a block that reads a signal and no row names"),
    (None, "#", "#", "a block that conducts"),
    (None, ":", ":", "a block that does not conduct"),
)

#: The rows that name a class, as ``(class, row)``, in table order.
_CLASS_ROWS = tuple((row[0], i) for i, row in enumerate(MACHINE_GLYPHS)
                    if row[0] is not None)

#: The fallback rows, by what each draws, in the order they are tried.
_FALLBACK = dict(zip(("fluid", "block entity", "source", "reader",
                      "conductor", "other"),
                     (i for i, row in enumerate(MACHINE_GLYPHS)
                      if row[0] is None)))

#: The second character for each of the six directions.
_ARROWS = {"north": "^", "south": "v", "east": ">", "west": "<", "up": "u",
           "down": "d"}

#: Each direction's opposite.
_OPPOSITE = {"north": "south", "south": "north", "east": "west",
             "west": "east", "up": "down", "down": "up"}

#: What the legends say of the arrows, of a cell no view could read, of the
#: power view's levels and of the fault view's marks.
_ARROW_WORDS = "arrows: ^ north, v south, > east, < west, u up, d down"
_UNREAD_WORDS = "?? a cell that could not be read"
_LEVEL_WORDS = "levels: . none, 1 to f the signal in hex, ? not judged"
_MARK_WORDS = "marks: ! would change at its next update, ? not judged"
_JAM_WORDS = ("# a piston powered and held back: it extends at its next "
              "update once what holds it has gone")

#: What every static view ends with (D7): it says what it read, never that
#: anything ran.
_D7 = "This says it sits as written. Nothing here has run it."

_EXPERIMENTAL_VIEW = (
    "the world runs redstone_experiments, whose wire evaluator the static "
    "model does not read: the power and fault views refuse it, and the kind "
    "view draws it")

# BlockState -> (row, first character, second character), as kind draws it.
_KINDS: dict = {}


def _row_of(name: str, properties: dict) -> int:
    """The :data:`MACHINE_GLYPHS` row that draws a block that is not air:
    the first naming one of its classes, else the first fallback whose
    test it meets."""
    classes = set(classes_of(name))
    for cls, row in _CLASS_ROWS:
        if cls in classes:
            return row
    record = mechanics(name, properties)
    if name in FLUIDS:
        return _FALLBACK["fluid"]
    if record.block_entity:
        return _FALLBACK["block entity"]
    if record.source:
        return _FALLBACK["source"]
    if family_of(name) is not None:
        return _FALLBACK["reader"]
    if facts(name, properties).conductor:
        return _FALLBACK["conductor"]
    return _FALLBACK["other"]


def _char_of(row: int, name: str, properties: dict) -> str:
    """The first character a row draws a state with."""
    cls, chars = MACHINE_GLYPHS[row][:2]
    if cls == "RedstoneWireBlock":
        along_x = any(properties.get(side, "none") != "none"
                      for side in ("east", "west"))
        along_z = any(properties.get(side, "none") != "none"
                      for side in ("north", "south"))
        return chars[along_x + 2 * along_z]
    if cls == "ComparatorBlock":
        return chars[properties.get("mode") == "subtract"]
    if name == "minecraft:sticky_piston":
        return "Q"
    return chars[0]


def _arrow_of(rule: str, properties: dict) -> str:
    """The second character a row's ``arrow`` draws for a state."""
    if len(rule) == 1:
        return rule
    if rule == "east":
        return "-" if properties.get("east") in ("side", "up") else " "
    if rule == "on":
        face = properties.get("face")
        if face == "floor":
            return "d"
        if face == "ceiling":
            return "u"
        side = _OPPOSITE.get(properties.get("facing"))
    elif rule == "output":
        side = _OPPOSITE.get(properties.get("facing"))
    elif rule == "facing":
        side = properties.get("facing")
    else:  # "front": FrontAndTop spells its front first, as north_up.
        side = properties.get("orientation", "").partition("_")[0]
    return _ARROWS.get(side, " ")


def _kind(state) -> tuple:
    """``(row, char, arrow)`` for a state that is not air: the row of
    :data:`MACHINE_GLYPHS` drawing it, and its two characters."""
    found = _KINDS.get(state)
    if found is None:
        name, properties = state.name, state.properties
        row = _row_of(name, properties)
        found = _KINDS[state] = (row, _char_of(row, name, properties),
                                 _arrow_of(MACHINE_GLYPHS[row][2], properties))
    return found


def _counted(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _corner(corner, what: str) -> tuple:
    """A corner as three ints, or a refusal naming it."""
    if (isinstance(corner, (tuple, list)) and len(corner) == 3
            and all(isinstance(v, int) and not isinstance(v, bool)
                    for v in corner)):
        return tuple(int(v) for v in corner)
    raise NBTError(f"{what}={corner!r} is not a cell: a corner is three whole "
                   f"numbers, (x, y, z), its y ignored")


def _bare(name: str) -> str:
    """A block id without its namespace."""
    return name.partition(":")[2] or name


def machine_text(view, y: int, corner1, corner2, *, mode: str = "kind",
                 legend: bool = False, overlay=None,
                 dimension: str | None = None) -> str:
    """One height of a machine as text, two characters a cell. Read-only.

    ``view`` is a :class:`~heaton_voxel.craft._plan.PlanView`, or a save,
    read through ``PlanView.over(save, overlay=overlay,
    dimension=dimension)`` -- so a plan not yet written is drawn standing
    in its world, a cell it clears as the air the overlay holds there. The
    cut is the cells at height ``y`` over the ``x`` and ``z`` the corners
    span, the corners' own ``y`` ignored, as :func:`render_plan` takes
    them: north up the page, east to the right, ``x`` rulers above and
    ``z`` labels down the side.

    ``mode`` is one of :data:`MACHINE_MODES`:

    * ``"kind"`` -- each block by the game's own classes, its first
      character from :data:`MACHINE_GLYPHS` and its second the arrow its
      row draws: the way a repeater's signal leaves, the block a lever or a
      torch hangs on, the way a piston pushes. It reads the blocks alone,
      so it draws a world that runs the experimental redstone as well.
    * ``"power"`` -- the one number each cell shows,
      :func:`~heaton_voxel.craft.redstone.power_level`: a dust's stored
      power, the most a source gives, what reaches a reader, the strong
      power a conductor hands on; ``.`` for none, a hex digit, ``?`` where
      the model cannot say.
    * ``"fault"`` -- each block's kind character and a mark, from one
      :func:`~heaton_voxel.craft.redstone.rest_state` over every cell of the
      cut that holds a block or could not be read: ``!`` a cell that would
      change at its next update with no stimulus, ``?`` one no rule here
      judged, and ``#`` a piston powered and held back
      (:class:`~heaton_voxel.craft.redstone.Jammed`): its structure does not
      resolve, so it stays retracted until what holds it has gone. A jam is
      neither a cell that would change nor one not judged, and the writer
      refuses one, so it is marked rather than drawn as approved.

    A cell that could not be read is ``??``, and air two spaces. The power
    and fault views end with a line saying how many cells were read and how
    many were not judged -- a cell that could not be read among them -- and
    that nothing here has run the machine: only a verdict of the game's
    says a machine ran. ``legend=True`` adds what each character or mark
    means, and in the fault view each cell that would change and each cell
    not judged, with why. Only where the report holds a jam does the fault
    view's footer count the pistons ``held back`` after the cells not
    judged, and its legend say what ``#`` means and, for each jam, its cell
    and what holds it; a report with none prints as it always did.

    Refused: a ``mode`` it does not draw (``ValueError``); a ``y`` or a
    corner that is not whole numbers, a ``legend`` that is not a bool, and
    ``overlay=`` or ``dimension=`` with a ``PlanView``, which carries its
    own (``NBTError``); and the power and fault views over a world that
    runs the experimental redstone, whose dust follows another evaluator
    (:class:`~heaton_voxel.craft.errors.Refused`), before the model is
    asked anything.
    """
    from . import redstone
    from ._plan import PlanView

    if mode not in MACHINE_MODES:
        raise ValueError(f"unknown machine view mode {mode!r}: use 'kind', "
                         f"'power' or 'fault'")
    if not isinstance(y, int) or isinstance(y, bool):
        raise NBTError(f"y={y!r} is not a whole number: the cut is one "
                       f"height")
    ax, _, az = _corner(corner1, "corner1")
    bx, _, bz = _corner(corner2, "corner2")
    if not isinstance(legend, bool):
        raise NBTError(f"legend={legend!r}: say True or False")
    if isinstance(view, PlanView):
        if overlay is not None or dimension is not None:
            raise NBTError("pass overlay= and dimension= with a save, not "
                           "with a PlanView that already carries its own")
    else:
        view = PlanView.over(view, overlay=overlay, dimension=dimension)
    if mode != "kind" and view.experimental:
        raise Refused(_EXPERIMENTAL_VIEW)

    xs = range(min(ax, bx), max(ax, bx) + 1)
    zs = range(min(az, bz), max(az, bz) + 1)
    states = {(x, z): view.state((x, y, z)) for z in zs for x in xs}
    unread = sum(1 for state in states.values() if state is None)
    blocks = {key: state for key, state in states.items()
              if state is not None and state.name not in AIR_BLOCKS}
    drawn = {key: "??" if state is None else "  "
             for key, state in states.items() if key not in blocks}
    footer: list = []
    notes: list = []

    if mode == "kind":
        used, arrows = set(), False
        for key, state in blocks.items():
            row, char, arrow = _kind(state)
            drawn[key] = char + arrow
            used.add(row)
            arrows = arrows or arrow in "^v<>ud"
        for row in sorted(used):
            _, chars, _, words = MACHINE_GLYPHS[row]
            if f"{chars} {words}" not in notes:
                notes.append(f"{chars} {words}")
        if arrows:
            notes.append(_ARROW_WORDS)
    elif mode == "power":
        unknown = 0
        for (x, z), state in blocks.items():
            level = redstone.power_level(view, (x, y, z))
            if isinstance(level, redstone.Unknown):
                drawn[(x, z)] = " ?"
                unknown += 1
            else:
                drawn[(x, z)] = f"{level:>2x}" if level else " ."
        footer.append(f"{_counted(len(blocks), 'cell', 'cells')} read, "
                      f"{unknown + unread} not judged. {_D7}")
        notes.append(_LEVEL_WORDS)
    else:
        report = redstone.rest_state(view, sorted(
            (x, y, z) for (x, z), state in states.items()
            if state is None or (x, z) in blocks))
        faults = {fault.cell for fault in report.faults}
        unjudged = {entry.cell for entry in report.unjudged}
        jammed = {jam.cell for jam in report.jammed}
        for (x, z), state in blocks.items():
            mark = ("!" if (x, y, z) in faults
                    else "?" if (x, y, z) in unjudged
                    else "#" if (x, y, z) in jammed else " ")
            drawn[(x, z)] = _kind(state)[1] + mark
        held = (f", {len(report.jammed)} held back" if report.jammed
                else "")
        footer.append(f"{_counted(report.read, 'cell', 'cells')} read, "
                      f"{report.judged} judged, {len(report.faults)} would "
                      f"change, {len(report.unjudged)} not judged{held}. "
                      f"{_D7}")
        said = [(fault.cell, f"{fault.cell} {_bare(fault.block.name)}: "
                             f"{fault.reason}") for fault in report.faults]
        said += [(entry.cell, f"{entry.cell}"
                  + ("" if entry.block is None
                     else f" {_bare(entry.block.name)}")
                  + f": not judged ({entry.reason})")
                 for entry in report.unjudged]
        said += [(jam.cell, f"{jam.cell} {_bare(jam.block.name)}: "
                            f"{jam.reason}") for jam in report.jammed]
        notes = ([_MARK_WORDS] + ([_JAM_WORDS] if report.jammed else [])
                 + [text for _, text in sorted(said)])
    if unread:
        notes.insert(0, _UNREAD_WORDS)

    label = max(len(str(z)) for z in zs)
    pad = " " * (label + 1)
    lines = [pad + "".join(f"{abs(x) // 10 % 10:>2}" for x in xs),
             pad + "".join(f"{abs(x) % 10:>2}" for x in xs)]
    lines += [f"{z:>{label}} " + "".join(drawn[(x, z)] for x in xs)
              for z in zs]
    lines.append(f"y={y}, {mode}")
    lines += footer
    if legend:
        lines += notes
    return "\n".join(line.rstrip(" ") for line in lines)


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def _main(argv: list[str]) -> int:
    import argparse
    import os
    import sys

    from ..world import MinecraftSave

    parser = argparse.ArgumentParser(
        prog="python -m heaton_voxel render",
        description="Render a top-down area, a floor plan, or a vertical "
                    "cutaway of a save."
    )
    parser.add_argument("world", help="path to the save directory (holds level.dat)")
    parser.add_argument("-o", "--out", default="render.png", help="output PNG")
    parser.add_argument(
        "--area", nargs=4, metavar=("X0", "Z0", "X1", "Z1"),
        help="top-down render of this block rectangle; '~-40'-style values "
        "are relative to the player (quote them for the shell)",
    )
    parser.add_argument(
        "--slice", nargs=6, metavar=("AXIS", "AT", "A0", "A1", "Y0", "Y1"),
        help="vertical cutaway: hold AXIS (x or z) at AT, span A0..A1, "
        "heights Y0..Y1; coordinates accept '~' notation",
    )
    parser.add_argument(
        "--plan", nargs=5, metavar=("Y", "X0", "Z0", "X1", "Z1"),
        help="floor plan: a horizontal cut at height Y across this block "
        "rectangle; coordinates accept '~' notation",
    )
    parser.add_argument(
        "--elevation", nargs=7,
        metavar=("SIDE", "X0", "Y0", "Z0", "X1", "Y1", "Z1"),
        help="a box as you see it from outside: SIDE is the compass word you "
        "stand on, and coordinates accept '~' notation",
    )
    parser.add_argument("--scale", type=int, default=1, help="pixels per block")
    parser.add_argument("--dimension", default=None)
    parser.add_argument(
        "--heightmap", default="WORLD_SURFACE",
        help="surface map for --area (default WORLD_SURFACE)",
    )
    args = parser.parse_args(argv)

    if sum(1 for form in (args.area, args.slice, args.plan, args.elevation)
           if form) != 1:
        print("error: pass exactly one of --area, --plan, --slice or "
              "--elevation", file=sys.stderr)
        return 1
    if args.scale < 1:
        print("error: --scale must be at least 1", file=sys.stderr)
        return 1

    from ..nbt import NBTError

    save = MinecraftSave.load(os.path.expanduser(args.world))
    if args.area:
        try:
            ax0, az0, ax1, az1 = save.resolve_coordinates(args.area, axes="xzxz")
        except NBTError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        colors = render_area(
            save, (ax0, 0, az0), (ax1, 0, az1), args.out,
            dimension=args.dimension, heightmap=args.heightmap, scale=args.scale,
        )
    elif args.plan:
        try:
            py, px0, pz0, px1, pz1 = save.resolve_coordinates(
                args.plan, axes="yxzxz"
            )
        except NBTError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        colors = render_plan(
            save, py, (px0, 0, pz0), (px1, 0, pz1), args.out,
            dimension=args.dimension, scale=args.scale,
        )
    elif args.elevation:
        side, *coords = args.elevation
        if side not in ("north", "south", "east", "west"):
            print(f"error: an elevation is seen from north, south, east or "
                  f"west, got {side!r}", file=sys.stderr)
            return 2
        try:
            box = save.resolve_coordinates(coords)
        except NBTError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        colors = render_elevation(
            save, side, box[:3], box[3:], args.out,
            dimension=args.dimension, scale=args.scale,
        )
    else:
        axis, *coords = args.slice
        if axis not in ("x", "z"):
            print(f"error: slice axis must be x or z, got {axis!r}", file=sys.stderr)
            return 2
        cross = "z" if axis == "x" else "x"
        try:
            at, a0, a1, sy0, sy1 = save.resolve_coordinates(
                coords, axes=axis + cross * 2 + "yy"
            )
        except NBTError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        low = (a0, sy0, a0)
        high = (a1, sy1, a1)
        colors = render_slice(
            save, axis, at, low, high, args.out,
            dimension=args.dimension, scale=args.scale,
        )
    print(f"wrote {args.out} ({os.path.getsize(args.out) / 1024:.0f} KiB)")
    if colors.stale_maps:
        print(f"warning: {args.heightmap} is stale in "
              f"{sum(colors.stale_maps.values()):,} columns of "
              f"{len(colors.stale_maps):,} chunks touching this picture, so it "
              f"draws what the map says stands there, not what does "
              f"(save.rebuild_heightmaps mends it)")
    if colors.unknown:
        top = sorted(colors.unknown.items(), key=lambda kv: -kv[1])[:5]
        print("unmapped block types (drawn gray; a stair, slab or wall "
              "counted as its block):")
        for name, count in top:
            print(f"  {count:>9,}  {name}")
    return 0
