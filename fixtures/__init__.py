"""Vendored Minecraft data for the test suite.

The files here are genuine game output, not synthesized: each chunk's
compressed payload, its record and the stale slack bytes in the tail of its
last sector are copied verbatim from a real save. Only the sector allocation
order is ours, and Minecraft does not guarantee that anyway.

Checking them in keeps the suite self-contained and deterministic. Reading a
live world instead means the tests silently skip wherever no save exists, and
drift underneath you while you play.

Provenance -- ``r.-1.0.mca``:
    16 chunks lifted from the overworld region of the same name, chosen to
    cover every packed bit width the world contained (1, 2, 4, 5, 6 and 7 --
    width 7 occurred exactly once in 80,312 containers), three different
    generation states, and 14 chunks carrying non-zero slack bytes. Each chunk
    keeps its original position in the region, so its own ``xPos``/``zPos``
    stay consistent with the file name.

Provenance -- ``level.dat``:
    Copied unmodified from the same save.

Provenance -- ``weather.dat``, ``world_clocks.dat``:
    Copied unmodified from the same save (Minecraft 26.2, DataVersion 4903),
    which keeps weather and the per-dimension day clocks split out of
    level.dat under ``data/minecraft/``, and its players under
    ``players/data/<uuid>.dat``.

Provenance -- ``player.dat``:
    Synthetic, in the shape of that save's player: the UUID the fixture
    level.dat's own ``singleplayer_uuid`` names (so a world assembled from
    these files resolves its player exactly as the game would), its
    DataVersion, ``playerGameType``, ``previousPlayerGameType`` and
    ``abilities``, a position over the fixture region, and an empty
    inventory and ender chest. Nothing else of the real player is kept.

Provenance -- ``modern/r.-1.0.mca`` and ``modern/level.dat``:
    4 chunks lifted from the overworld region of the same name in a save
    played on Minecraft 26.3 (DataVersion 5023), cut with
    ``make_fixture.py --min-data-version 5006`` so that every chunk carries
    the 26.3 palette codec: bare ids in a string list wherever every state
    is its block's default, and ``{"": id}`` wrappers beside
    ``{id, properties}`` compounds wherever one is not. The older fixture
    above holds neither form. ``level.dat`` is that save's, unmodified.

Provenance -- ``v26_4/r.-1.0.mca`` and ``v26_4/level.dat``:
    The same four chunks as ``modern/``, (-31, 0), (-30, 0), (-13, 19) and
    (-3, 19), as Minecraft 26.4 (DataVersion 5136) re-saved them: each
    chunk's compressed payload and timestamp as the game wrote them,
    packed from sector 2 in slot order as ``modern/r.-1.0.mca`` is. Every
    block is the 26.3 chunk's; what moved is the 26.4 form -- ``Status``
    renamed ``status`` (MoveNoiseBiomesFix), and each section's ``biomes``
    one entry a block, 4096 of them, which the game made from the 26.3
    cells: every cell whose 64 blocks agree holds the 26.3 cell's biome,
    and 1,503 of the four chunks' 6,144 cells, where biomes meet, hold
    two to four (``tests/test_v26_4.py`` counts them). No section keeps
    ``noise_biomes``; (-13, 19) still stores a section of light alone at
    Y=-5, below the world. ``level.dat`` is the 26.4 save's own,
    unmodified.

Provenance -- ``v26_4_1/r.-1.0.mca`` and ``v26_4_1/level.dat``:
    The same four chunks again, (-31, 0), (-30, 0), (-13, 19) and (-3, 19),
    as Minecraft 26.4.1 (DataVersion 5141) saved them, cut on 2026-12-20
    from a copy of JeffWorld taken while it was closed, with
    ``make_fixture.py --keys 1,0 2,0 19,19 29,19``: each chunk's compressed
    payload, timestamp and the slack in its last sector as the game wrote
    them, packed from sector 2 in slot order as ``v26_4/r.-1.0.mca`` is.
    26.4.1 changed no chunk field: every chunk keys its tags in 26.4's
    order, ``status`` last, and keeps its biomes a block, each cell's the
    26.4 chunk's. Its one new fixer, ClearLevelChunkHeightmapsFix, drops the
    four heightmaps of a chunk it upgrades to 5141, and the game computes
    them again on load, so the maps stored here are the game's own reckoning
    from these blocks, and they agree with ``rebuild_heightmaps`` byte for
    byte. Three chunks hold every block the 26.4 ones hold; (-13, 19), which
    the owner went on playing in, differs in 137 cells, all within x -207
    to -193, z 304 to 318, y 67 to 81: 126 of acacia stairs and slabs laid
    over snow and air, six snow layers gone, three stone bricks made
    glowstone and two grass blocks no longer snowy. That chunk no longer
    stores the section of light alone at Y=-5. ``level.dat`` is the 26.4.1
    save's own, unmodified.

Provenance -- ``legacy/r.5.-1.mca``, ``legacy/level.dat`` and
``legacy/upgraded.nbt``:
    16 chunks lifted from the overworld region of the same name in OldWorld,
    the ones it still holds as Minecraft 1.17.1 saved them (DataVersion
    2730), cut with ``make_fixture.py --min-data-version 2724
    --max-data-version 2730``: 14 finished and two partly generated, sections
    of light alone below the world and above the blocks, and the sections
    1.17 left out where the world was all air. The library reads them and
    writes none of them. ``level.dat`` is that save's, unmodified.
    ``upgraded.nbt`` is the game's own upgrade of those 16 chunks, run by
    ``tools/probe_legacy_chunks.py`` -- the call the game makes when it
    loads an old chunk -- which ``tests/test_legacy.py`` holds the reader
    to cell by cell. Run at 26.4.1, whose upgrade ends by dropping each
    chunk's four heightmaps (ClearLevelChunkHeightmapsFix), so it stores no
    surface, and a stored 1.17 map is held instead to the maps reckoned
    from the upgrade's own blocks.

Provenance -- ``legacy/1.15.2/r.0.-5.mca``, ``legacy/1.16.5-end/r.-1.-1.mca``
and ``legacy/older.nbt``:
    The chunks OldWorld still holds as Minecraft 1.15.2 and 1.16.5 saved
    them: the four 1.15.2 chunks of its overworld ``r.0.-5.mca`` (DataVersion
    2230; two finished, two set aside, sections whose indices run on across
    longs at four and five bits), and eight 1.16.5 chunks of its End
    ``r.-1.-1.mca`` (DataVersion 2586), chosen by name with ``make_fixture.py
    --keys`` since the End's sections are one block each: those holding
    blocks, the empty void, and three stages set aside. ``older.nbt`` is the
    game's own upgrade of each, as its own dimension, and of five chunks
    ``tools/probe_legacy_chunks.py`` makes from a real 1.15.2 one and stamps
    as 1.13 and 1.14 saved them (a biome a column, the stage names of their
    day, sections of six and seven bits a cell), with every distinct state
    of each palette upgraded on its own and the stage 1.17.1 names it.
    ``tests/test_legacy.py`` holds the reader to all of it, cell by cell.

Provenance -- ``block_shapes.json``:
    Every block state of Minecraft 26.3, as the game itself describes it:
    the height of its collision shape, whether that shape stands where a
    body walking through the cell would be, whether its top face is rigid
    enough for a rail, which faces are sturdy, whether it is solid and
    conducts redstone, the light it gives and takes, whether it falls,
    whether it holds fluid, the faces its shape closes to light, whether a
    monster can stand on it, and whether it passes the game's per-cell test
    of room for one to spawn in (both with the game's own block tags bound,
    as a server binds them); and how water moves through it -- whether its
    fluid is water, whether water can enter the cell at all, whether it is
    a container that water waterlogs and takes a water source, and the
    faces of its collision shape that water's wall test sees (held to the
    game's own ``canPassThroughWall`` for every pair of distinct collision
    shapes before the file is written). Per block, which motion-blocking
    heightmaps count it.
    Written by ``tools/probe_block_shapes.py``, which runs a few lines of
    Java against the installed jar; :func:`block_shapes` expands it back
    into states. Not a world, so nothing here is round-tripped -- the
    tests use it to hold the judged tier's block tables to the game.
    The same run vendors, straight out of the jar's own data files, the
    block tags the judged tier is held to (:func:`block_tags`, the four
    ``supports_*`` footings among them, and the block that waters sugar
    cane besides water; the Java run lists the same tags
    from the registry it bound, and the two agree member for member) and
    each dimension type's monster spawn light rules
    (:func:`dimension_types`); and, from the game's classes, which villager
    type each biome gives (:func:`villager_types`).
    And, in sections of their own before ``blocks``, how every state takes
    part in a redstone machine (:func:`block_mechanics`: its signals each
    way, asked through a getter that throws on any read of the world, so a
    signal that reads it is -1; whether dust joins it, a comparator reads
    it, how a piston treats it, and the rest), what a comparator reads of
    it where its state alone says (:func:`block_analog`: asked with no
    level, so a read of the world is -1), what every state stands on
    (:func:`block_footings`, by its own ``canSurvive``, held to the game
    neighbor by neighbor, or unmodeled and why), and per block its block
    entity, its note block instrument and its classes, with the classes of
    the jar whose bytecode reads a signal (:func:`machine_facts`).

Set ``MINECRAFT_SAVE`` to a world directory to run the suite against a live
save as well; the fixture is used either way.
"""

from __future__ import annotations

import functools
import itertools
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Iterator, NamedTuple

_HERE = os.path.dirname(os.path.abspath(__file__))

FIXTURE_REGION = os.path.join(_HERE, "r.-1.0.mca")
FIXTURE_LEVEL_DAT = os.path.join(_HERE, "level.dat")
FIXTURE_WEATHER = os.path.join(_HERE, "weather.dat")
FIXTURE_WORLD_CLOCKS = os.path.join(_HERE, "world_clocks.dat")
FIXTURE_PLAYER = os.path.join(_HERE, "player.dat")
#: The uuid the fixture level.dat's singleplayer_uuid encodes — the name
#: player.dat takes under players/data/ when assembling a world.
FIXTURE_PLAYER_UUID = "be0f5711-95ac-467f-bac2-a2e5b1c4157c"

#: A program that takes a world's ``session.lock`` the way Minecraft does and
#: holds it, printing ``held`` once it has it: by ``fcntl.lockf`` where Java's
#: FileLock is a POSIX record lock, and by ``msvcrt.locking`` on Windows,
#: where it is a byte-range lock. Run it as
#: ``[sys.executable, "-c", LOCK_HOLDER, path]`` and kill it to let go.
LOCK_HOLDER = (
    "import os,sys,time\n"
    "fd=os.open(sys.argv[1],os.O_RDWR)\n"
    "try:\n"
    "    import fcntl\n"
    "    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)\n"
    "except ImportError:\n"
    "    import msvcrt\n"
    "    msvcrt.locking(fd,msvcrt.LK_NBLCK,1)\n"
    "print('held',flush=True)\n"
    "time.sleep(60)\n"
)

#: The 26.3 sample: same region name, newer palette codec.
MODERN_REGION = os.path.join(_HERE, "modern", "r.-1.0.mca")
MODERN_LEVEL_DAT = os.path.join(_HERE, "modern", "level.dat")

#: The 26.4 sample: the 26.3 sample's four chunks as 26.4 re-saved them.
V26_4_REGION = os.path.join(_HERE, "v26_4", "r.-1.0.mca")
V26_4_LEVEL_DAT = os.path.join(_HERE, "v26_4", "level.dat")

#: The 26.4.1 sample: the same four chunks as 26.4.1 saved them.
V26_4_1_REGION = os.path.join(_HERE, "v26_4_1", "r.-1.0.mca")
V26_4_1_LEVEL_DAT = os.path.join(_HERE, "v26_4_1", "level.dat")


def release_directory(game: str) -> Path:
    """Location of a tested Java release's level.dat and r.-1.0.mca."""
    if game == "26.2":
        return Path(_HERE)
    if game == "26.3":
        return Path(MODERN_REGION).parent
    if not all(part.isdecimal() for part in game.split(".")):
        raise ValueError(f"Expected a release number, got {game!r}")
    return Path(_HERE) / ("v" + game.replace(".", "_"))


#: The 1.17 sample, read-only, and the game's upgrade of it.
LEGACY_REGION = os.path.join(_HERE, "legacy", "r.5.-1.mca")
LEGACY_LEVEL_DAT = os.path.join(_HERE, "legacy", "level.dat")
LEGACY_UPGRADED = os.path.join(_HERE, "legacy", "upgraded.nbt")

#: Chunks from before 1.17, read-only -- OldWorld's 1.15.2 overworld chunks
#: and 1.16.5 End chunks -- and the game's upgrade of those and of chunks
#: made from them: see tools/probe_legacy_chunks.py.
LEGACY_DIR = os.path.join(_HERE, "legacy")
LEGACY_1_15_REGION = os.path.join(_HERE, "legacy", "1.15.2", "r.0.-5.mca")
LEGACY_1_16_END_REGION = os.path.join(_HERE, "legacy", "1.16.5-end", "r.-1.-1.mca")
LEGACY_OLDER_UPGRADED = os.path.join(_HERE, "legacy", "older.nbt")

#: Every block state's shape, from the game: see :func:`block_shapes`.
FIXTURE_BLOCK_SHAPES = os.path.join(_HERE, "block_shapes.json")


class BlockShape(NamedTuple):
    """What the game says about one block state's shape."""

    #: Height of the collision shape's top, in sixteenths; -1 for none.
    top: int
    #: Whether the collision stands in the middle of the cell, where a
    #: body walking through it would be -- a ladder or a door does not.
    body: bool
    #: Whether the top face is a full rigid square: what a rail needs.
    rigid: bool
    #: Whether the block falls when there is nothing under it.
    falls: bool
    #: Whether the state holds water or lava.
    fluid: bool
    #: Faces sturdy enough for anything (``SupportType.FULL``), one bit per
    #: face in the game's order: down, up, north, south, west, east.
    sturdy: int = 0
    #: Faces sturdy at their center (``SupportType.CENTER``), same order.
    center: int = 0
    #: ``isSolid``: what a sign needs behind or under it.
    solid: bool = False
    #: ``isRedstoneConductor``: whether power reaching it passes on.
    conductor: bool = False
    #: Block light it gives off.
    emission: int = 0
    #: What it costs light to cross (``getLightDampening``).
    dampening: int = 0
    #: Which motion-blocking heightmaps count the block: ``both``,
    #: ``leaves`` (MOTION_BLOCKING only) or ``none`` -- the two
    #: ``blocks_motion_in_heightmap`` tags. Fluid counts besides.
    heightmap: str = "both"
    #: Whether a monster can stand on it (``isValidSpawn``, for a zombie or
    #: a fire-immune wither skeleton).
    spawn_floor: bool = False
    #: Whether it passes the game's per-cell test of room to spawn in
    #: (``isValidEmptySpawnBlock``, for a zombie). Not the whole test: the
    #: game also needs the mob's box clear of collision (``noCollision`` on
    #: ``getSpawnAABB``), which no one state answers, so a fence, a wall, a
    #: chest or a bottom slab passes.
    spawn_space: bool = False
    #: The faces its shape closes to light (``LightEngine.getOcclusionShape``),
    #: one 256-bit mask per face, same order: bit ``u * 16 + v`` is the
    #: sixteenth ``[u, u+1) x [v, v+1)`` of the face, ``(u, v)`` being
    #: ``(y, z)``, ``(x, z)`` or ``(x, y)`` as the face looks along x, y or z.
    faces: tuple[int, ...] = (0,) * 6
    #: Whether the state's fluid is water: the game's ``#water`` fluid tag,
    #: a flowing level as much as a source, and never lava.
    water: bool = False
    #: Whether water can enter the cell at all (``canHoldAnyFluid``): a
    #: ``LiquidBlockContainer``, or a block tagged ``washed_away_by_fluids``
    #: -- which holds water and lava themselves.
    enters: bool = False
    #: Whether it is a ``LiquidBlockContainer``, which water waterlogs
    #: rather than washes away.
    container: bool = False
    #: Whether it is a container that takes a water source
    #: (``canPlaceLiquid`` for ``Fluids.WATER``, with nothing around it).
    takes_source: bool = False
    #: The faces of its collision shape that water's wall test sees
    #: (``Shapes.mergedFaceOccludes``, which ``canPassThroughWall`` asks),
    #: one 256-bit mask per face, laid out as ``faces`` is: the layer of the
    #: shape's grid nearest a face it ends on, and nothing on a face it stops
    #: short of or runs past; a sixteenth counts where the shape covers it
    #: whole, and a shape the game offsets by position is read at the
    #: origin. Water passes between two cells exactly when the two masks
    #: they show each other together leave a gap.
    collision: tuple[int, ...] = (0,) * 6


def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _entry(blocks: dict, name: str) -> dict:
    entry = blocks[name]
    # A "like" block's every state reads exactly as the named block's.
    return blocks[entry["like"]] if "like" in entry else entry


def block_shapes(path: str = FIXTURE_BLOCK_SHAPES
                 ) -> Iterator[tuple[str, dict[str, str], BlockShape]]:
    """Every block state in the fixture, as ``(name, properties, shape)``.

    The file keeps each block's commonest record plus its exceptions, keyed
    by the fewest properties that pick them out, and the same again for how
    water moves through it (``flow`` and ``flow_except``); this expands
    every state back out of the block's property domains.

    The expansion is done once per content of the file -- the suite asks
    for it some thirty times, and each took most of a second -- and every
    call hands out the same states in the same order, each ``properties``
    a fresh dict, so a caller that changes one changes nothing for the
    next. The file is read again on every call: a file rewritten at the
    same path (the probe reading back what it has just written) is
    expanded anew.
    """
    with open(path, "rb") as handle:
        raw = handle.read()
    for name, properties, shape in _expanded(raw):
        yield name, dict(properties), shape


@functools.lru_cache(maxsize=4)
def _expanded(raw: bytes) -> tuple[tuple[str, tuple, BlockShape], ...]:
    """:func:`block_shapes`' states for one content of the file, keyed by
    the content itself, each ``properties`` as the pairs it is made of."""
    return tuple((name, tuple(properties.items()), shape)
                 for name, properties, shape in _expand(raw))


def _expand(raw: bytes
            ) -> Iterator[tuple[str, dict[str, str], BlockShape]]:
    """Expand the fixture's text, as :func:`block_shapes` describes."""
    document = json.loads(raw.decode("utf-8"))
    masks = [int(mask, 16) for mask in document["masks"]]
    face_sets = [tuple(masks[i] for i in faces) for faces in document["faces"]]
    walls = [int(mask, 16) for mask in document["collision_masks"]]
    wall_sets = [tuple(walls[i] for i in faces)
                 for faces in document["collision_faces"]]
    blocks = document["blocks"]
    for name in blocks:
        entry = _entry(blocks, name)
        domains = entry.get("props", {})
        keys = sorted(domains)
        for values in itertools.product(*(domains[key] for key in keys)):
            properties = dict(zip(keys, values))
            record = entry["shape"]
            for when, shape in entry.get("except", ()):
                if all(properties.get(key) == value for key, value in when.items()):
                    record = shape
                    break
            fluid = entry.get("fluid")
            (top, body, rigid, sturdy, center, solid, conductor, emission,
             dampening, spawn_floor, spawn_space, faces) = record
            flow = entry["flow"]
            for when, found in entry.get("flow_except", ()):
                if all(properties.get(key) == value for key, value in when.items()):
                    flow = found
                    break
            enters, container, takes_source, collision = flow
            water = entry.get("water")
            yield name, properties, BlockShape(
                top=top, body=bool(body), rigid=bool(rigid),
                falls=bool(entry.get("falls")),
                fluid=(fluid == "always" or (fluid == "waterlogged"
                       and properties.get("waterlogged") == "true")),
                sturdy=sturdy, center=center, solid=bool(solid),
                conductor=bool(conductor), emission=emission,
                dampening=dampening,
                heightmap=entry.get("heightmap", "both"),
                spawn_floor=bool(spawn_floor), spawn_space=bool(spawn_space),
                faces=face_sets[faces],
                water=(water == "always" or (water == "waterlogged"
                       and properties.get("waterlogged") == "true")),
                enters=bool(enters), container=bool(container),
                takes_source=bool(takes_source),
                collision=wall_sets[collision])


def block_tags(path: str = FIXTURE_BLOCK_SHAPES) -> dict[str, frozenset[str]]:
    """The game's block tags the fixture vendors, by name without the
    namespace (``"air"``, ``"logs"``), each expanded to the block ids it
    holds. The two ``blocks_motion_in_heightmap`` tags are read back from
    each block's ``heightmap`` rather than stored twice.
    """
    document = _load(path)
    tags = {name: frozenset(members)
            for name, members in document["tags"].items()}
    blocks = document["blocks"]
    counted = {name: _entry(blocks, name).get("heightmap", "both")
               for name in blocks}
    tags["blocks_motion_in_heightmap"] = frozenset(
        name for name, where in counted.items() if where != "none")
    tags["blocks_motion_in_heightmap_no_leaves"] = frozenset(
        name for name, where in counted.items() if where == "both")
    return tags


def dimension_types(path: str = FIXTURE_BLOCK_SHAPES
                    ) -> dict[str, dict[str, int]]:
    """Each of the game's dimension types and its monster spawn light rule,
    ``{id: {"block_light_limit": n, "light_level_max": m}}``: a monster
    spawns at block light no higher than the limit (15 meaning none), and at
    a light level no higher than ``light_level_max``, the most the type's
    ``monster_spawn_light_level`` can draw.
    """
    return {name: dict(rule)
            for name, rule in _load(path)["dimension_types"].items()}


class VillagerTypes(NamedTuple):
    """Which villager type the game gives a villager standing in a biome:
    ``VillagerType.byBiome``, which ``Villager.finalizeSpawn`` asks of the
    biome at the villager's feet."""

    #: Biome id -> villager type id: the game's ``VillagerType.BY_BIOME``.
    by_biome: dict[str, str]
    #: The type of every biome ``by_biome`` does not name:
    #: ``VillagerData.DEFAULT_TYPE``, which ``byBiome`` falls back on.
    default: str
    #: Every villager type the game has: its ``villager_type`` registry.
    kinds: frozenset[str]


def villager_types(path: str = FIXTURE_BLOCK_SHAPES) -> VillagerTypes:
    """The game's villager types and the biomes that give each, as
    :class:`VillagerTypes`."""
    table = _load(path)["villager_types"]
    return VillagerTypes(dict(table["by_biome"]), table["default"],
                         frozenset(table["kinds"]))


class BlockMechanics(NamedTuple):
    """How one block state takes part in a machine, as the game answers:
    ``craft.block_facts.Mechanics``, spelled out state by state."""

    #: ``isSignalSource``.
    source: bool
    #: ``getSignal`` toward each face, in the game's order (down, up,
    #: north, south, west, east): what the neighbor looking at the state
    #: toward that face -- the one on its opposite side -- receives. -1
    #: where the answer read the world.
    weak: tuple[int, ...]
    #: ``getDirectSignal``, likewise.
    strong: tuple[int, ...]
    #: ``shouldRedstoneWireConnectTo`` for dust whose side north, south,
    #: west or east points at the state, then for none (dust climbing past).
    connects: tuple[bool, ...]
    #: ``hasAnalogOutputSignal``.
    analog: bool
    #: ``getPistonPushReaction``, by the game's own name.
    push: str
    #: ``hasBlockEntity``.
    block_entity: bool
    #: A destroy speed of -1.
    unbreakable: bool
    #: ``PistonStructureResolver.isSticky``.
    sticky: bool
    #: ``isFaceSturdy(UP, RIGID)``: the shape table's ``rigid``, promoted.
    rigid: bool
    #: ``isRandomlyTicking``.
    random_ticks: bool
    #: ``ignitedByLava``.
    ignited_by_lava: bool
    #: ``Block.getFriction``, the decimal Java prints.
    friction: float
    #: Bit 1, dust stands on it (``RedstoneWireBlock.canSurviveOn``); bit
    #: 2, it is a trapdoor, which dust climbs over.
    dust: int


#: What :func:`_expand_section` is given for a section naming every block.
_EVERY = object()


def _expand_section(document: dict, section: str, key: str, decode,
                    absent=_EVERY
                    ) -> Iterator[tuple[str, dict[str, str], object]]:
    """Every state of a per-state section, in :func:`block_shapes`' order:
    each block's states from its property domains in ``blocks``, each
    state's record from the section's own entry for the block (its
    commonest record under ``key``, the exceptions under ``key +
    "_except"``, or a ``like`` pointer), through ``decode``. A block the
    section leaves out is a KeyError where the section names every block,
    and with ``absent`` given every state of it reads ``absent``."""
    blocks = document["blocks"]
    table = document[section]
    for name in blocks:
        domains = _entry(blocks, name).get("props", {})
        keys = sorted(domains)
        if absent is not _EVERY and name not in table:
            for values in itertools.product(*(domains[k] for k in keys)):
                yield name, dict(zip(keys, values)), absent
            continue
        entry = _entry(table, name)
        for values in itertools.product(*(domains[k] for k in keys)):
            properties = dict(zip(keys, values))
            record = entry[key]
            for when, found in entry.get(key + "_except", ()):
                if all(properties.get(k) == v for k, v in when.items()):
                    record = found
                    break
            yield name, properties, decode(record)


def block_mechanics(path: str = FIXTURE_BLOCK_SHAPES
                    ) -> Iterator[tuple[str, dict[str, str], BlockMechanics]]:
    """Every block state in the fixture, as ``(name, properties,
    mechanics)``, expanded once per content of the file as
    :func:`block_shapes` is, each ``properties`` a fresh dict."""
    with open(path, "rb") as handle:
        raw = handle.read()
    for name, properties, record in _mechanics_expanded(raw):
        yield name, dict(properties), record


@functools.lru_cache(maxsize=4)
def _mechanics_expanded(raw: bytes
                        ) -> tuple[tuple[str, tuple, BlockMechanics], ...]:
    document = json.loads(raw.decode("utf-8"))
    signals = [tuple(found) for found in document["signals"]]
    push = document["push_reactions"]

    def decode(record) -> BlockMechanics:
        (source, weak, strong, joins, analog, reaction, block_entity,
         unbreakable, sticky, rigid, random_ticks, ignited, friction,
         dust) = record
        return BlockMechanics(
            bool(source), signals[weak], signals[strong],
            tuple(bool(joins >> i & 1) for i in range(5)), bool(analog),
            push[reaction], bool(block_entity), bool(unbreakable),
            bool(sticky), bool(rigid), bool(random_ticks), bool(ignited),
            float(friction), dust)

    return tuple((name, tuple(properties.items()), record)
                 for name, properties, record
                 in _expand_section(document, "mechanics", "mech", decode))


def block_analog(path: str = FIXTURE_BLOCK_SHAPES
                 ) -> Iterator[tuple[str, dict[str, str], int | None]]:
    """Every block state in the fixture, as ``(name, properties, value)``:
    what a comparator reads of the state where its state alone says, -1
    where the game's answer read the world, and None for a state no
    comparator reads an analog signal from -- a block the ``analog``
    section, which lists only the blocks a comparator reads, leaves out.
    Expanded once per content of the file, each ``properties`` a fresh
    dict."""
    with open(path, "rb") as handle:
        raw = handle.read()
    for name, properties, value in _analog_expanded(raw):
        yield name, dict(properties), value


@functools.lru_cache(maxsize=4)
def _analog_expanded(raw: bytes) -> tuple[tuple[str, tuple, object], ...]:
    document = json.loads(raw.decode("utf-8"))
    return tuple((name, tuple(properties.items()), value)
                 for name, properties, value
                 in _expand_section(document, "analog", "value",
                                    lambda value: value, absent=None))


def block_footings(path: str = FIXTURE_BLOCK_SHAPES
                   ) -> Iterator[tuple[str, dict[str, str], object]]:
    """Every block state in the fixture, as ``(name, properties,
    footing)``: ``()`` for a state that stands anywhere, a tuple of
    ``(side, kind)`` pairs for one held from those sides, or the
    ``"unmodeled:..."`` string saying why no rule says. Expanded once per
    content of the file, each ``properties`` a fresh dict."""
    with open(path, "rb") as handle:
        raw = handle.read()
    for name, properties, footing in _footings_expanded(raw):
        yield name, dict(properties), footing


@functools.lru_cache(maxsize=4)
def _footings_expanded(raw: bytes) -> tuple[tuple[str, tuple, object], ...]:
    document = json.loads(raw.decode("utf-8"))
    values = [value if isinstance(value, str)
              else tuple(tuple(pair) for pair in value)
              for value in document["footings"]]
    return tuple((name, tuple(properties.items()), footing)
                 for name, properties, footing
                 in _expand_section(document, "footing", "foot",
                                    values.__getitem__))


class MachineFacts(NamedTuple):
    """The machine facts the fixture keeps per block and of the game."""

    #: The game's push reactions, in its order.
    push_reactions: tuple[str, ...]
    #: ``MAX_PUSH_DEPTH`` and ``SIGNAL_MAX``, by name.
    constants: dict[str, int]
    #: Every class of the jar whose bytecode reads a signal, by binary
    #: name, sorted.
    signal_readers: tuple[str, ...]
    #: The blocks any of whose signals read the world.
    world_signal: frozenset[str]
    #: Block -> ``(block entity type, slots)``, for every block holding one:
    #: slots -1 for no container, None where the probe could not ask.
    block_entities: dict[str, tuple]
    #: Block -> why its block entity's slots are unknown.
    slots_unknown: dict[str, str]
    #: Block -> the instrument a note block sounds over it, every block.
    instruments: dict[str, str]
    #: The instruments that sound from above a note block.
    above_note_block: frozenset[str]
    #: Block -> its classes by simple name, its own first, up to and not
    #: including ``Block``; every block, ``()`` for a plain one.
    classes: dict[str, tuple[str, ...]]


def machine_facts(path: str = FIXTURE_BLOCK_SHAPES) -> MachineFacts:
    """The fixture's per-block and game-wide machine facts, as
    :class:`MachineFacts`."""
    document = _load(path)
    entities: dict[str, tuple] = {}
    unknown: dict[str, str] = {}
    for name, value in document["block_entities"].items():
        entities[name] = (value[0], value[1])
        if value[1] is None:
            unknown[name] = value[2]
    return MachineFacts(
        tuple(document["push_reactions"]), dict(document["constants"]),
        tuple(document["signal_readers"]), frozenset(document["world_signal"]),
        entities, unknown,
        {name: instrument
         for instrument, names in document["instruments"].items()
         for name in names},
        frozenset(document["above_note_block"]),
        {name: tuple(chain.split())
         for chain, names in document["classes"].items() for name in names})


def snapshot_region(source: str) -> tuple[str | None, str | None]:
    """Copy a region file somewhere private and confirm it parses.

    Returns ``(path, temp_dir)``. The caller removes ``temp_dir`` when done.
    Raises :class:`unittest.SkipTest` if the copy will not load, which for a
    live save almost always means the world is open in Minecraft.
    """
    import heaton_voxel.nbt as nbt

    if not os.path.exists(source):
        return None, None

    temp_dir = tempfile.mkdtemp(prefix="nbt-tests-")
    # Keep the r.<x>.<z>.mca name; region coordinates are parsed from it.
    candidate = os.path.join(temp_dir, os.path.basename(source))
    shutil.copyfile(source, candidate)
    try:
        nbt.NBT.load(candidate, eager=True)
    except nbt.NBTError as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise unittest.SkipTest(
            f"could not snapshot {source}: {exc}. Is that world open in "
            f"Minecraft? Close it and re-run."
        ) from None
    return candidate, temp_dir
