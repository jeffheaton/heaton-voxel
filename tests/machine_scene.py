"""Stone scenes for the machine tests, and the assertion every refusal of a
machine is held to.

A scene is a small world of real game files: the sixteen chunks round the
origin (:data:`CHUNKS`, blocks -16..47 on x and z), stone from y=56 to
:data:`FLOOR` and air above, stamped by a ``level.dat`` the game wrote --
``fixtures/level.dat`` for 26.2 (DataVersion 4903),
``fixtures/modern/level.dat`` for 26.3 (5023),
``fixtures/v26_4/level.dat`` for 26.4 (5136) or
``fixtures/v26_4_1/level.dat`` for 26.4.1 (5141), the default. Its chunks
are made by the library's own ``create_chunks`` at that ``level.dat``'s
version, so a 5141 scene is a 26.4.1 world, a 5136 scene a 26.4 one, a
5023 scene a 26.3 one and a 4903 scene a 26.2 one. A world played across
an update holds chunks of both versions: ``older=`` names chunks made at
the version before (:data:`BEFORE`: 5023 under a 5141 or a 5136
``level.dat``, 4903 under a 5023 one), as the game leaves a chunk nobody has
stood in since, and ``newer=``
chunks made at the version after (:data:`AFTER`) -- chunks newer than the
world, which a writer must refuse before its first write.
``old_entities=`` names chunks whose **entity** chunk is made at the
version before: entity storage an older game wrote, which a writer must
not store a newer game's entity in. It holds no entity, which is the
scene's own making -- the game removes an entity chunk it would save
empty rather than store one (``EntityStorage.storeEntities`` writes
``IOWorker.STORE_EMPTY``, which supplies nothing, javap 26.3) -- and makes
no difference here, since its DataVersion is all a writer asks of it.
Every other chunk of a scene has no entity storage at all, as a chunk
nothing has stood in never has. Its player
stands on the floor in the overworld --
``players/data/<uuid>.dat``, the uuid the ``level.dat`` names, written
through the library at the scene's version -- as in a world somebody has
played, so a read that names no dimension finds the overworld from the
player it loaded once, rather than looking for a player file that is not
there at every read.

Each distinct scene is built once a process, through the library, and kept
as the files it saved -- every directory, and every file's bytes and mode
-- as ``make_save`` keeps its saves; every call writes them into a new
temporary directory the test removes. ``SceneTests`` in
``tests/test_machine.py`` hold each remembered scene to a fresh build.

:class:`MachineSceneCase` binds :func:`scene` to a test and carries
:meth:`~MachineSceneCase.assertNothingWritten`: nothing journaled, spawned,
claimed, recorded, reserved or drawn, and every region file and every
entity file, saved, the very bytes it held before the call.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from fixtures import (FIXTURE_LEVEL_DAT, FIXTURE_PLAYER_UUID,  # noqa: E402
                      MODERN_LEVEL_DAT, V26_4_1_LEVEL_DAT, V26_4_LEVEL_DAT)
from heaton_voxel import nbt  # noqa: E402
from heaton_voxel.nbt import (NBT, TagCompound, TagDouble, TagInt,  # noqa: E402
                              TagList, TagString)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: The chunks every scene holds: x and z from -1 to 2, blocks -16..47.
CHUNKS = [(x, z) for x in range(-1, 3) for z in range(-1, 3)]

#: The top of the stone, y=56..63; air above it.
FLOOR = 63

#: The lowest course of the stone.
BOTTOM = 56

#: The level.dat each scene's DataVersion is stamped by: the game's own,
#: 26.2's, 26.3's, 26.4's and 26.4.1's.
LEVEL_DATS = {4903: FIXTURE_LEVEL_DAT, 5023: MODERN_LEVEL_DAT,
              5136: V26_4_LEVEL_DAT, 5141: V26_4_1_LEVEL_DAT}

#: The DataVersion a scene is stamped by unless told: 26.4.1's, the game
#: the shipped verdicts name.
NEWEST = 5141

#: Each scene version's version before and after it, in the order the
#: games came: what ``older=`` and ``old_entities=`` make their chunks at,
#: and what ``newer=`` makes its chunks at. Before 26.4.1 stands 26.3, not
#: 26.4: the two read every block entity, entity and item alike
#: (``contents_facts``, ``item_registry``), so a chunk 26.4 left in a 26.4.1
#: world holds nothing a test of an older chunk could tell from the world's
#: own, while a world played across both updates holds 26.3's as well.
BEFORE = {5023: 4903, 5136: 5023, 5141: 5023}
AFTER = {4903: 5023, 5023: 5136, 5136: 5141}

#: Where the overworld's region files live, world-relative.
REGION_DIR = os.path.join("dimensions", "minecraft", "overworld", "region")

#: Where the overworld's entity files live, world-relative.
ENTITY_DIR = os.path.join("dimensions", "minecraft", "overworld", "entities")

#: The DataVersion an ``old_entities=`` chunk's entity chunk is made at
#: under a scene of :data:`NEWEST`: 26.3's (:data:`BEFORE`), as under
#: 26.4's.
OLD_ENTITIES = BEFORE[NEWEST]

#: The player's file, world-relative: the uuid both level.dats name as
#: their single player.
PLAYER_FILE = os.path.join("players", "data", f"{FIXTURE_PLAYER_UUID}.dat")

#: Where the player stands: on the floor, over the scene's low corner.
PLAYER_AT = (-15.5, FLOOR + 1.0, -15.5)

# The blocks CHUNKS cover, on x and on z alike.
_LOW, _HIGH = -16, 47

# (version, older, newer, old_entities) -> (directories, files): every
# directory of the world, world-relative, and every file as (world-relative
# path, bytes, mode), each sorted.
_SCENES: dict[tuple, tuple] = {}


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _chunks(chunks, what: str) -> tuple[tuple[int, int], ...]:
    """``chunks`` as a sorted tuple of distinct ``(x, z)`` pairs, each one
    of :data:`CHUNKS`."""
    found = set()
    for chunk in chunks:
        try:
            x, z = chunk
        except (TypeError, ValueError):
            raise ValueError(f"{what} names chunks as (x, z) pairs, got "
                             f"{chunk!r}") from None
        if not (_whole(x) and _whole(z) and (x, z) in CHUNKS):
            raise ValueError(f"{what} names chunks of the scene, x and z "
                             f"whole numbers from -1 to 2, not {chunk!r}")
        found.add((x, z))
    return tuple(sorted(found))


def _key(version, older, newer, old_entities=()) -> tuple:
    """One scene's arguments, checked, as the key it is remembered by."""
    if not (_whole(version) and version in LEVEL_DATS):
        raise ValueError(f"a scene is stamped 4903 (26.2), 5023 (26.3), "
                         f"5136 (26.4) or 5141 (26.4.1), not {version!r}")
    older = _chunks(older, "older=")
    newer = _chunks(newer, "newer=")
    old_entities = _chunks(old_entities, "old_entities=")
    if older and version not in BEFORE:
        raise ValueError(f"older= makes chunks at the version before the "
                         f"level.dat's, the world an update leaves; under a "
                         f"{version} level.dat there is none")
    if newer and version not in AFTER:
        raise ValueError(f"newer= makes chunks at the version after the "
                         f"level.dat's, newer than the world; under a "
                         f"{version} level.dat there is none")
    if old_entities and version not in BEFORE:
        raise ValueError(f"old_entities= makes entity chunks at the version "
                         f"before the level.dat's, the world an update "
                         f"leaves; under a {version} level.dat there is none")
    return version, older, newer, old_entities


def _listing(directory) -> tuple[tuple, tuple]:
    """Every directory of a world, and every file as ``(path, bytes,
    mode)``, world-relative and sorted."""
    directories, files = [], []
    for root, names, leaves in os.walk(directory):
        for name in names:
            directories.append(
                os.path.relpath(os.path.join(root, name), directory))
        for name in leaves:
            path = os.path.join(root, name)
            with open(path, "rb") as handle:
                data = handle.read()
            files.append((os.path.relpath(path, directory), data,
                          os.stat(path).st_mode & 0o777))
    return tuple(sorted(directories)), tuple(sorted(files))


def build(directory, version: int = NEWEST, *, older=(), newer=(),
          old_entities=()) -> tuple[tuple, tuple]:
    """Build a scene into ``directory`` -- made if it is not there, and
    empty if it is -- through the library, remembering nothing; what
    :func:`scene` remembers it by, and what ``SceneTests`` hold a
    remembered scene to.

    ``level.dat`` is copied from the fixture of ``version``, and the
    player it names written to :data:`PLAYER_FILE`, standing at
    :data:`PLAYER_AT` in the overworld; each chunk of ``older`` is made
    first by ``Dimension.create_chunk`` at the version before ``version``
    (:data:`BEFORE`), and each of ``newer`` at the version after
    (:data:`AFTER`); ``create_chunks`` makes every other chunk of
    :data:`CHUNKS` at ``level.dat``'s version; stone is filled from y=56
    to y=63 over them all and the heightmaps rebuilt; each chunk of
    ``old_entities`` is given an entity chunk at the version before by
    ``Dimension.entity_chunk`` -- holding no entity, which the game never
    stores empty: the scene makes it for its DataVersion alone; and the
    save is saved. Returns its listing:
    every directory, and every file as ``(path, bytes, mode)``,
    world-relative and sorted."""
    version, older, newer, old_entities = _key(version, older, newer,
                                               old_entities)
    os.makedirs(os.path.join(directory, REGION_DIR), exist_ok=True)
    shutil.copyfile(LEVEL_DATS[version], os.path.join(directory, "level.dat"))
    os.makedirs(os.path.dirname(os.path.join(directory, PLAYER_FILE)), exist_ok=True)
    player = NBT()
    player.kind = "nbt"
    player.compression = nbt.COMPRESSION_GZIP
    player.root = TagCompound({
        "DataVersion": TagInt(version),
        "Dimension": TagString("minecraft:overworld"),
        "Pos": TagList([TagDouble(v) for v in PLAYER_AT],
                       element_type=nbt.TAG_DOUBLE)})
    player.save(os.path.join(directory, PLAYER_FILE))
    save = MinecraftSave.load(directory)
    dim = save.dimension()
    for chunks, made in ((older, BEFORE.get(version)),
                         (newer, AFTER.get(version))):
        for chunk in chunks:
            dim.create_chunk(*chunk, data_version=made,
                             biome="minecraft:plains")
    save.create_chunks((_LOW, 0, _LOW), (_HIGH, 0, _HIGH))
    save.fill((_LOW, BOTTOM, _LOW), (_HIGH, FLOOR, _HIGH), "minecraft:stone")
    save.rebuild_heightmaps((_LOW, 0, _LOW), (_HIGH, 0, _HIGH))
    for chunk in old_entities:
        dim.entity_chunk(*chunk, create=True, data_version=BEFORE[version])
    save.save()
    return _listing(directory)


def _write(directory, listing) -> None:
    """Write a remembered scene's directories and files into
    ``directory``, each file with the mode it was saved with."""
    directories, files = listing
    for name in directories:
        os.makedirs(os.path.join(directory, name), exist_ok=True)
    for name, data, mode in files:
        path = os.path.join(directory, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)


def scene(test, version: int = NEWEST, *, older=(), newer=(),
          old_entities=()) -> tuple[str, MinecraftSave]:
    """A fresh copy of a stone world: level.dat from fixtures/level.dat
    (4903), fixtures/modern/level.dat (5023), fixtures/v26_4/level.dat
    (5136) or fixtures/v26_4_1/level.dat (5141, the default), and the player
    it names standing on the floor in the overworld; every chunk of CHUNKS
    made by create_chunks at level.dat's version, except each chunk of
    older, made first by Dimension.create_chunk at the version before
    (BEFORE: 5023 under 5141 or 5136, 4903 under 5023, a world played
    across the update), and each of newer, made first at the version after (AFTER:
    only under 4903, 5023 or 5136, a chunk
    newer than level.dat, for check 5); stone filled y=56..63 over
    -16..47 and heightmaps rebuilt; and each chunk of old_entities given an
    entity chunk at the version before (only under 5023, 5136 or 5141), the one
    entity storage a scene has -- holding no entity, which the game never
    stores empty: the scene makes it for its DataVersion alone. Built once
    per distinct (version, older, newer, old_entities) and kept as its files
    -- relative path, bytes and mode -- and directories, as make_save keeps
    its saves; each call writes them into a new temporary directory removed
    by test.addCleanup.

    Returns ``(directory, save)``: the world's directory and the save
    loaded from it. A version other than the three, a chunk outside
    :data:`CHUNKS`, ``older`` or ``old_entities`` under 4903 or ``newer``
    under 5136 is a ``ValueError``, before anything is made."""
    key = _key(version, older, newer, old_entities)
    directory = tempfile.mkdtemp(prefix="machine-scene-")
    test.addCleanup(shutil.rmtree, directory, ignore_errors=True)
    listing = _SCENES.get(key)
    if listing is None:
        _SCENES[key] = build(directory, key[0], older=key[1], newer=key[2],
                             old_entities=key[3])
    else:
        _write(directory, listing)
    return directory, MinecraftSave.load(directory)


class Regions(dict):
    """The region files of a world, ``{name: bytes}``, as :func:`regions`
    reads them, with its entity files beside them in :attr:`entities`
    (:func:`entity_regions`): a dict of the region files alone, so a
    comparison of two readings is one of their region files, while
    :meth:`MachineSceneCase.assertNothingWritten` holds the entity files
    it carries too."""

    __slots__ = ("entities",)


def entity_regions(directory) -> dict[str, bytes]:
    """Every file under the overworld's entity directory of the world at
    ``directory`` (:data:`ENTITY_DIR`), by name, as saved: none where the
    world keeps no entity storage there, as a scene keeps none but its
    ``old_entities``."""
    folder = os.path.join(directory, ENTITY_DIR)
    if not os.path.isdir(folder):
        return {}
    found = {}
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            with open(path, "rb") as handle:
                found[name] = handle.read()
    return found


def regions(directory) -> Regions:
    """Every overworld region file of the world at ``directory``, by name,
    as saved -- a :class:`Regions`, whose ``entities`` are its entity files
    as :func:`entity_regions` reads them at the same moment."""
    region = os.path.join(directory, REGION_DIR)
    found = Regions()
    for name in sorted(os.listdir(region)):
        with open(os.path.join(region, name), "rb") as handle:
            found[name] = handle.read()
    found.entities = entity_regions(directory)
    return found


_scene = scene


class MachineSceneCase(SequenceAssertions):
    """A test case over stone scenes (:func:`scene`, bound to the test),
    with the one assertion every refusal of a machine is held to."""

    regions = staticmethod(regions)
    entity_regions = staticmethod(entity_regions)

    def scene(self, version: int = NEWEST, *, older=(), newer=(),
              old_entities=()) -> tuple[str, MinecraftSave]:
        """:func:`scene` for this test: a fresh copy, removed when it
        ends."""
        return _scene(self, version, older=older, newer=newer,
                      old_entities=old_entities)

    def assertNothingWritten(self, directory, save, b, *, before, drawn,
                             reserved=None):
        """Nothing journaled, spawned, claimed, recorded, reserved or drawn,
        and -- saved -- every region file and every entity file the very
        bytes it held before: before is regions(directory) taken before the
        call, whose ``entities`` are the entity files then
        (:func:`entity_regions`), drawn the rng's state then, reserved the
        Builder's reservations then (default none). A ``before`` that is no
        reading of :func:`regions` is a ``TypeError``, since the entity
        files it would hold are not there to hold.

        A Builder from before the machine writer has no claims or records
        to keep, and is held to having none."""
        if not isinstance(before, Regions):
            raise TypeError(f"before= is regions(directory), taken before "
                            f"the call, which carries the entity files too; "
                            f"not a {type(before).__name__}")
        self.assertEqual(b.blocks_set, 0, "nothing journaled")
        self.assertEqual(b.journal.chunks(), (), "nothing journaled")
        self.assertEqual(b.entities_added, 0, "nothing spawned")
        self.assertEqual(getattr(b, "_machined", {}), {}, "nothing claimed")
        self.assertEqual(getattr(b, "_machines", []), [],
                         "no machine recorded")
        self.assertEqual(b._reserved, reserved or {}, "nothing reserved")
        # Never assertEqual on the rng's state or a file's bytes: a diff of
        # 625 words, or of two region files, takes seconds to minutes to
        # build and nobody reads it.
        self.assertTrue(b.rng.getstate() == drawn, "nothing drawn")
        save.save()
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before),
                         "no region file made or lost")
        for name in after:
            self.assertTrue(after[name] == before[name],
                            f"nothing was written: {name} differs")
        self.assertEqual(sorted(after.entities), sorted(before.entities),
                         "no entity file made or lost")
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            f"nothing was written: entities {name} differs")
