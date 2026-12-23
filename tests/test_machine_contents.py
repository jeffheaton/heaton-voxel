"""Builder.machine with what its blocks hold and what stands in it: the
writer for block entities and for entities.

A machine block that keeps a block entity -- a hopper, a chest, a barrel, a
furnace, a dropper, a dispenser, a comparator -- is written with what its
part declares, in the form of the DataVersion of the chunk it lands in, one
tight paste a chunk; an item frame or a minecart it stands is written after
them, one paste of a structure void an entity chunk (``PasteTests``).
Check 6 refuses a block entity bound for a chunk at a version no contents
case was read at, an entity bound for an entity chunk at a version no
entity was read at, and an item that chunk's game lacks
(``VersionContentsTests``); check 9 leaves a block standing with the rule's
contents, keeps one holding other contents, and writes one whose block
entity is gone, leaves an entity of the rule's standing as its rule stands
it, and refuses every other entity in the claim, every block or hanging
entity that would make the game drop a frame of it, or that the game would
drop in its stead, and a world border whose collision would meet one, where
it stands or where it moves (``OccupancyContentsTests``);
the surroundings rule's fifth clause holds what a machine's items reach in
the world (``ItemReachTests``); ``verify`` and ``finish()`` hold what was
written (``VerifyContentsTests``, ``FinishContentsTests``); an item frame and
a hopper minecart written load as the game saves them, and ``verify`` finds
either removed (``LoadAsGivenTests``); the static model judges contents and
items nets (``SignalContentsTests``); and a Builder merges a verdict file
into the shipped table (``VerdictFileTests``).

Every circuit written is built here -- a line of hoppers into a chest, a
circuit of every container, a comparator reading a block behind it, an item
frame and a hopper minecart from the contents corpus's own cases --
naming no sample and no rule. A stored block entity or entity is held to
the game's own text for its case and DataVersion, as
``fixtures/contents.json`` vendors it (``tools/probe_contents.py`` read it
from the game, the entities inside its test server), never to this
library's rendering alone -- though of what places an entity the game
computes only a frame's ``Pos`` and ``Rotation`` as it loads it, and keeps
a cart's ``Pos`` and ``OnGround`` as given (``LoadAsGivenTests``); the
refusal words and a result's lines are this library's own texts, and are
pinned as such. Every refusal is held to the
region bytes and the entity bytes of a fresh copy
(:meth:`tests.machine_scene.MachineSceneCase.assertNothingWritten`). A
write that needs the game's verdict patches ``proven.VERDICTS`` with one at
its frame, as ``tests/test_machine.py``'s ``WriterCase`` does -- but
``VerdictFileTests``, which merge a verdict file with the shipped table as
it stands. Every class here is defined once; a later task adds its methods
to the class an earlier one made.
"""

from __future__ import annotations

import ast
import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from fixtures.contents_cases import ENTITY_CASES  # noqa: E402
from heaton_voxel.craft import contents_facts, item_registry  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import block_entity_of  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _ASPECT,
    _ENTITIES_ASPECT,
    _ITEMS_ASPECT,
    MachineMixin,
    _bordered,
    _crowded,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    _KEY,
    merged_verdicts,
    proof_of,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    LOCAL_FAMILY,
    hash_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    _Being,
    _entity_version,
    _occupants_said,
    signal_check,
)
from heaton_voxel.craft.contents import Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.redstone import Finding, RestFault  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    COMPRESSION_GZIP,
    NBT,
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_FLOAT,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagFloat,
    TagInt,
    TagIntArray,
    TagList,
    TagLong,
    TagString,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import STRUCTURE_VOID  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave, WorldBorder  # noqa: E402
from tests.machine_scene import (  # noqa: E402
    MachineSceneCase,
    entity_regions,
    regions,
)

STONE = "minecraft:stone"
GOLD = "minecraft:gold_block"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
BARREL = "minecraft:barrel[facing=up,open=false]"
POT = "minecraft:decorated_pot[cracked=false,facing=north,waterlogged=false]"

#: What a paste supplies of a stored block entity: its position.
POSITION = ("x", "y", "z", "keepPacked")

#: The game's own texts of the contents cases, read once.
_CORPUS: dict = {}


def vendored(case: str, version: int) -> str:
    """The game's own text for the block-entity case ``case`` of
    ``fixtures/contents.json`` at DataVersion ``version``: what the game
    saved it as, which the writer's stored bytes are held to."""
    if not _CORPUS:
        with open(os.path.join(_ROOT, "fixtures", "contents.json"),
                  encoding="utf-8") as handle:
            _CORPUS.update(json.load(handle)["block_entities"])
    return _CORPUS[case]["game"][str(version)]


def stored(save, cell):
    """The block entity stored at ``cell`` -- its position set aside -- as
    SNBT, or None where none is stored."""
    tile = PlanView.over(save).block_entity(cell)
    if tile is None:
        return None
    return to_snbt(TagCompound((key, value) for key, value in tile.items()
                               if key not in POSITION))


def tiles_of(save, chunk) -> list:
    """The block entities a chunk stores, the list itself."""
    return save.dimension().chunk(*chunk).data["block_entities"]


def line(*, port: bool = False, net: bool = True, last: str = "east",
         name: str = "run") -> Circuit:
    """Three hoppers carrying east into a chest on a stone casing, an items
    net from the first hopper to the chest and, with ``port``, an
    ``item_in`` port on the first hopper's top. With ``last`` another side
    the last hopper turns away from the chest: the twin, whose chest no
    items reach. It holds no signal source."""
    parts = [Part.block((a, -1, 0), STONE, casing=True) for a in range(4)]
    parts += [Part.hopper((0, 0, 0), into="east"),
              Part.hopper((1, 0, 0), into="east"),
              Part.hopper((2, 0, 0), into=last),
              Part.chest((3, 0, 0), front="north")]
    nets = [Net("items", ((0, 0, 0),), ((3, 0, 0),), kind="items")] if net \
        else []
    ports = [Port("in", (0, 0, 0), "up", "item_in")] if port else []
    return Circuit(parts, name=name, nets=nets, ports=ports)


#: Where the line stands: hoppers at (10..12, 64, 10), the chest at
#: (13, 64, 10).
LINE_AT = (10, 63, 10)


def containers(name: str = "containers") -> Circuit:
    """A hopper into a chest, a comparator reading the chest into a lamp,
    and beside them a barrel, a furnace, and a dropper and a dispenser
    firing up, all empty and at rest, on a stone casing: every block-entity
    part a session types. The comparator is a signal source, and no net is
    declared."""
    parts = [Part.block((a, -1, o), STONE, casing=True)
             for a in range(4) for o in (0, 2)]
    parts += [Part.hopper((0, 0, 0), into="east"),
              Part.chest((1, 0, 0), front="north"),
              Part.comparator((2, 0, 0), toward="east"),
              Part.lamp((3, 0, 0)),
              Part.barrel((0, 0, 2), lid="up"),
              Part.furnace((1, 0, 2), front="north"),
              Part.dropper((2, 0, 2), firing="up"),
              Part.dispenser((3, 0, 2), firing="up")]
    return Circuit(parts, name=name)


def one(*parts, name: str) -> Circuit:
    """``parts`` on a stone casing under each of them."""
    casing = [Part.block((p.at[0], -1, p.at[2]), STONE, casing=True)
              for p in parts if p.at[1] == 0]
    return Circuit(list(parts) + casing, name=name)


def passes(circuit, frames=(("south", False),)) -> dict:
    """A verdict table of passes for ``circuit`` at each of ``frames``,
    over every class and not positional -- it holds no dust and no piston
    -- each pinned to the turned layout's own digest, as a run of the game
    would pin it."""
    made = circuit.unplaced()
    found = []
    for facing, mirrored in frames:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=False,
            scenarios=("rig",), scenario_digests=("c" * 64,), failed=None,
            rule=made.name, family="parts", placed=turned.placed_digest(),
            deterministic=True, launches=2, repeats=5,
            game=proven.GAME_VERSION, data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


#: A lone hopper, and where it stands in chunk (1, 0): (20, 64, 4).
LONE = one(Part.hopper((0, 0, 0), into="down"), name="old hopper")
LONE_AT = (20, 63, 4)


def restamped(test) -> tuple:
    """``(directory, save, placed)``: :data:`LONE` written in a 26.3 chunk,
    (1, 0), saved, and that chunk then restamped 4671 -- a DataVersion no
    contents case was read at, so ``Contents.read`` gives back what its
    hopper's block entity holds raw -- and read back: a machine block
    standing where this library does not read what it holds."""
    placed = LONE.at(*LONE_AT)
    directory, save, b = test.session(older=((1, 0),))
    b.machine(placed, proof="static")
    save = test.reloaded(directory, save)
    save.dimension().chunk(1, 0).data["DataVersion"] = TagInt(4671)
    return directory, test.reloaded(directory, save), placed


#: The entity cases of ``fixtures/contents.json``, read once: each as the
#: game's test server saved it.
_ENTITY_CORPUS: dict = {}


def vendored_entity(case: str) -> str:
    """The game's own text for the entity case ``case`` of
    ``fixtures/contents.json``: what the game's test server saved of the
    entity it was given, at the one DataVersion entities were read at."""
    if not _ENTITY_CORPUS:
        with open(os.path.join(_ROOT, "fixtures", "contents.json"),
                  encoding="utf-8") as handle:
            section = json.load(handle)["entities"]
        _ENTITY_CORPUS.update(section["cases"])
        _ENTITY_CORPUS[None] = section["data_version"]
    return _ENTITY_CORPUS[case]["game"]


def corpus_occupant(case: str) -> Occupant:
    """The occupant the entity case ``case`` of the contents corpus gives
    the game (``fixtures/contents_cases.py``)."""
    (found,) = [each for each in ENTITY_CASES if each.name == case]
    return found.make()


def frame_and_cart(name: str = "frame and cart") -> Circuit:
    """The contents corpus's own occupants in a circuit: ``frame.item``'s
    item frame -- one iron ingot, turned 3 -- hung on the south side of its
    cell on a stone block, and ``cart.hopper_items``' hopper minecart -- 64
    iron ingots -- standing two cells east of it, over a stone casing
    course two cells deep. Each entity part takes its values off the
    corpus's occupant. It holds no signal source and declares no net.
    Placed at :data:`FRAMED_AT`, the frame hangs in :data:`FRAME`, in chunk
    (0, 0), and the cart stands in :data:`CART`, in chunk (1, 0)."""
    frame = corpus_occupant("frame.item")
    cart = corpus_occupant("cart.hopper_items")
    return Circuit(
        [Part.block((a, -1, o), STONE, casing=True)
         for a in range(3) for o in range(2)]
        + [Part.block((0, 0, 1), STONE),
           Part.frame((0, 0, 0), on=frame.on, item=frame.item,
                      turns=frame.rotation),
           Part.cart((2, 0, 0), kind="hopper", items=dict(cart.items))],
        name=name)


def rail_and_cart() -> Circuit:
    """Two plain rails running east on a stone casing course and a plain
    minecart in the west one's cell: placed at (2, 63, 4), the cart
    stands in (2, 64, 4), in chunk (0, 0), on the circuit's own rail."""
    return Circuit(
        [Part.block((a, -1, 0), STONE, casing=True) for a in range(2)]
        + [Part.rail((a, 0, 0), ("east", "west")) for a in range(2)]
        + [Part.cart((0, 0, 0), kind="plain")],
        name="rail and cart", volume={(a, 1, 0): "access" for a in range(2)})


def hung_frame() -> Circuit:
    """An empty item frame hung on the south side of its cell on a stone
    block, with no casing under the frame: the cell under it is the
    world's. Placed at (20, 63, 20), the frame hangs in (20, 64, 20) over
    the world's (20, 63, 20), facing north, and the casing under its stone
    is (20, 63, 21), beside that cell on the frame's side."""
    return Circuit([Part.block((0, -1, 1), STONE, casing=True),
                    Part.block((0, 0, 1), STONE),
                    Part.frame((0, 0, 0), on="south")], name="hung")


def bare_frame() -> Circuit:
    """:func:`hung_frame` with no casing under its stone: placed at (20,
    63, 20), the cells under the frame and under its stone, (20, 63, 20)
    and (20, 63, 21), are both the world's."""
    return Circuit([Part.block((0, 0, 1), STONE),
                    Part.frame((0, 0, 0), on="south")], name="bare")


#: The world cell :func:`hung_frame` placed at (20, 63, 20) hangs its frame
#: in, facing north.
HUNG = (20, 64, 20)


def hanging(save, ident: str, pos, facing: int, block) -> None:
    """A painting or an item frame of the world's spawned at ``pos`` with
    its stored facing byte -- a painting's ``facing``, a frame's
    ``Facing`` -- and its ``block_pos``; a painting is the two-block
    ``pool``."""
    extra = {"block_pos": TagIntArray(list(block))}
    if ident.endswith(":painting"):
        extra.update(facing=TagByte(facing),
                     variant=TagString("minecraft:pool"))
    else:
        extra["Facing"] = TagByte(facing)
    if not save.spawn_entity(ident, *pos, extra=extra):
        raise AssertionError(f"no {ident} could be spawned at {pos}")


#: Where :func:`frame_and_cart` stands across the seam of chunks (0, 0)
#: and (1, 0), and the cells its frame and its cart are in there.
FRAMED_AT = (14, 63, 4)
FRAME = (14, 64, 4)
CART = (16, 64, 4)

#: The first three words of every placeholder ``UUID`` a machine's
#: entities are written with, which a paste replaces: ``"hvox"``,
#: ``"elma"`` and ``"ch"`` and two zero bytes, as big-endian ints.
HVOX = (0x68766F78, 0x656C6D61, 0x63680000)


def stored_entity(save, cell):
    """The one entity standing in ``cell`` -- by the floor of its ``Pos``
    -- as its entity chunk stores it, the chunk kept loaded, so a change
    made to it is the world's."""
    (tag,) = [entry[4] for entry
              in save.entities_in(cell, cell, keep_loaded=True).entities]
    return tag


def without(tag, *keys) -> TagCompound:
    """``tag`` with ``keys`` left out, as a new compound."""
    return TagCompound((key, value) for key, value in tag.items()
                       if key not in keys)


def taken_out(save, cell) -> None:
    """Every entity standing in ``cell`` taken out of the entity chunk that
    stores it, in memory."""
    chunk = save.dimension().entity_chunk(cell[0] >> 4, cell[2] >> 4)
    chunk.data["Entities"] = TagList(
        [tag for tag in chunk.data["Entities"]
         if tuple(math.floor(axis) for axis in tag["Pos"]) != cell],
        element_type=TAG_COMPOUND)


def spoiled(directory, chunk) -> None:
    """The stored bytes of ``chunk``'s entity chunk spoiled on disk, past
    the header that says where they are, so the library reads it as
    entity storage that exists and cannot be read."""
    path = os.path.join(directory, "dimensions", "minecraft", "overworld",
                        "entities", f"r.{chunk[0] >> 5}.{chunk[1] >> 5}.mca")
    with open(path, "r+b") as handle:
        handle.seek(4 * ((chunk[0] & 31) + (chunk[1] & 31) * 32))
        offset = int.from_bytes(handle.read(4)[:3], "big") * 4096
        handle.seek(offset)
        length = int.from_bytes(handle.read(4), "big")
        handle.seek(offset + 5)
        handle.write(b"\xff" * (length - 1))


def border_file(directory, *, size: float, center=(20.0, 71.0),
                lerp_target=None, lerp_time: int = 0) -> None:
    """A world border written into the overworld of the world at
    ``directory`` where the game keeps one --
    ``dimensions/minecraft/overworld/data/minecraft/world_border.dat``,
    gzipped, its nine figures under ``data`` as the game's codec names
    them (``WorldBorder.Settings``, javap 26.3) beside the DataVersion the
    game stamps -- centered at ``center`` (x, z) and ``size`` blocks
    across, moving toward ``lerp_target`` (its own size unless told) over
    ``lerp_time``."""
    data = TagCompound()
    data["center_x"] = TagDouble(center[0])
    data["center_z"] = TagDouble(center[1])
    data["damage_per_block"] = TagDouble(0.2)
    data["safe_zone"] = TagDouble(5.0)
    data["warning_blocks"] = TagInt(5)
    data["warning_time"] = TagInt(15)
    data["size"] = TagDouble(size)
    data["lerp_time"] = TagLong(lerp_time)
    data["lerp_target"] = TagDouble(size if lerp_target is None
                                    else lerp_target)
    handle = NBT()
    handle.kind = "nbt"
    handle.compression = COMPRESSION_GZIP
    handle.root = TagCompound({"data": data, "DataVersion": TagInt(5141)})
    folder = os.path.join(directory, "dimensions", "minecraft", "overworld",
                          "data", "minecraft")
    os.makedirs(folder, exist_ok=True)
    handle.save(os.path.join(folder, "world_border.dat"))


class ContentsCase(MachineSceneCase):
    """A test of the writer with contents, over verdict and play tables it
    patches: both empty unless the test fills ``self.verdicts`` or
    ``self.played``, so the shipped ``proven.py``, which a new run of the
    game moves, is never what a test reads -- and its casing classes
    patched empty beside them (``proven.CLASSES``, made where the shipped
    table has none yet), so no rule in a casing the game has not run is
    ``equivalent`` from the shipped table."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.played: dict = {}
        for name, table in (("VERDICTS", self.verdicts),
                            ("PLAYED", self.played), ("CLASSES", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def session(self, version: int = 5141, *, older=(), newer=(),
                old_entities=()):
        """``(directory, save, b)``: a fresh scene and a Builder over it."""
        directory, save = self.scene(version, older=older, newer=newer,
                                     old_entities=old_entities)
        return directory, save, Builder(save)

    def reloaded(self, directory, save):
        """``save`` saved and read back from disk."""
        save.save()
        return MinecraftSave.load(directory)

    def assertRefused(self, b, directory, save, call, *pieces,
                      kind=Refused):
        """``call()`` raises ``kind``, its message holding each of
        ``pieces``, and leaves nothing written: the scene as set up is saved
        first, so the bytes held are the bytes the call met. Returns the
        exception."""
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(kind) as caught:
            call()
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception


class PasteTests(ContentsCase):
    """Check 15 with block entities: one tight paste a chunk, each carrying
    the block entities of its own cells alone, each in the form of its
    chunk's DataVersion -- held to the game's own text for that version;
    then one paste an entity chunk, a structure void at its first entity's
    cell, and the writer's own check that what it wrote is what it
    planned."""

    def spied(self):
        """A patch recording every paste the writer makes, and the list it
        records them in."""
        made: list = []
        original = MachineMixin._machine_pastes

        def spy(builder, *args, **kwargs):
            pastes = original(builder, *args, **kwargs)
            made.extend(pastes)
            return pastes

        return mock.patch.object(MachineMixin, "_machine_pastes", spy), made

    def test_a_seam_is_two_tight_pastes_each_holding_its_own(self):
        """Every container across the seam of chunks (0, 0) and (1, 0): two
        pastes, each tight to the cells it writes, each carrying the block
        entities of its own cells and no other, seven in all; the journal
        holds the cells written, and nothing else."""
        circuit = containers()
        self.verdicts.update(passes(circuit))
        placed = circuit.at(14, 63, 4)
        directory, save, b = self.session()
        patch, made = self.spied()
        with patch:
            result = b.machine(placed)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual((result.written, result.already,
                          result.block_entities, result.kept), (8, 8, 7, 0))
        self.assertEqual(len(made), 2)
        contents = placed.world_block_entities()
        written = {cell for cell in placed.world_cells()
                   if cell[1] == 64}
        for paste, chunk in zip(made, ((0, 0), (1, 0))):
            with self.subTest(chunk=chunk):
                mine = {cell for cell in written
                        if (cell[0] >> 4, cell[2] >> 4) == chunk}
                low = tuple(min(cell[i] for cell in mine) for i in range(3))
                high = tuple(max(cell[i] for cell in mine) for i in range(3))
                self.assertEqual(paste.box, (*low, *high), "tight")
                held = {tuple(a + b for a, b in zip(paste.corner, local))
                        for local in paste.schematic.block_entities}
                self.assertEqual(held, {cell for cell in contents
                                        if cell in mine})
        self.assertEqual([found.block_entities_added
                          for found in result.pasted], [4, 3])
        self.assertEqual(sorted(b.journal.written()), sorted(written))

    def test_each_block_entity_is_in_its_chunks_versions_form(self):
        """Across a seam of a 26.3 chunk and a 26.2 one (a 26.3 world played
        across the update), a hopper in the 26.3 chunk and a chest and a
        furnace in the 26.2 one are each stored as the game itself saves
        that case at its chunk's DataVersion -- the furnace's times as
        shorts with no speed multiplier, which its 26.3 form differs from.
        The seam is 26.3's and 26.2's, not 26.4's and 26.3's, since every
        case 26.3 saved 26.4 saves alike, so only this seam shows a form
        that moves. A 26.3 world is static to the lookup, so it is written
        with ``proof="static"``: nothing in it drives a net."""
        circuit = one(Part.hopper((0, 0, 0), into="down"),
                      Part.chest((2, 0, 0), front="north"),
                      Part.furnace((3, 0, 0), front="north"), name="seam")
        placed = circuit.at(14, 63, 4)
        directory, save, b = self.session(5023, older=((1, 0),))
        result = b.machine(placed, proof="static")
        self.assertEqual(result.block_entities, 3)
        save = self.reloaded(directory, save)
        expected = {(14, 64, 4): vendored("hopper.rest", 5023),
                    (16, 64, 4): vendored("empty.chest", 4903),
                    (17, 64, 4): vendored("empty.furnace", 4903)}
        for cell, text in expected.items():
            with self.subTest(cell=cell):
                self.assertEqual(stored(save, cell), text)
        self.assertNotEqual(vendored("empty.furnace", 4903),
                            vendored("empty.furnace", 5023))
        self.assertEqual(to_snbt(Contents.furnace().nbt(5023)),
                         vendored("empty.furnace", 5023))
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_two_sessions_save_the_same_bytes(self):
        """The same circuit written in two fresh copies of one scene saves
        the same region files, byte for byte."""
        circuit = line()
        found = []
        for _ in range(2):
            directory, save, b = self.session()
            b.machine(circuit.at(*LINE_AT), proof="static")
            save.save()
            found.append(regions(directory))
        self.assertEqual(sorted(found[0]), sorted(found[1]))
        for name in found[0]:
            self.assertTrue(found[0][name] == found[1][name],
                            f"{name} differs")

    def test_entities_are_a_void_paste_an_entity_chunk_after_the_blocks(self):
        """The frame and the cart across the seam of chunks (0, 0) and (1,
        0): the block paste, then two entity pastes in chunk order, all in
        one commit, each a structure void in the one cell its entity stands
        in -- nothing else of the box written -- stamped 5141 and carrying
        that entity alone, holding the placeholder ``UUID`` of its place
        among the machine's entities in ``(y, z, x)`` order; the journal
        holds the block cells written and no entity's cell, and the two
        entities are counted, each standing with an identity of its own."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save, b = self.session()
        with mock.patch.object(b, "_commit", wraps=b._commit) as commit:
            result = b.machine(placed, proof="static")
        (ops,), _ = commit.call_args
        self.assertEqual([op[0] for op in ops], ["paste"] * 3)
        pastes = [op[1] for op in ops]
        self.assertEqual([paste.box for paste in pastes],
                         [(14, 64, 5, 14, 64, 5), (*FRAME, *FRAME),
                          (*CART, *CART)])
        self.assertEqual([paste.entity_cells for paste in pastes],
                         [(), (FRAME,), (CART,)])
        for paste, k in zip(pastes[1:], (1, 2)):
            made = paste.schematic
            self.assertEqual((made.size, made.data_version, paste.states),
                             ((1, 1, 1), 5141, ()))
            self.assertEqual([state.name for state in made.histogram()],
                             [STRUCTURE_VOID])
            self.assertEqual(made.block_entities, {})
            (entity,) = made.entities
            self.assertEqual(list(entity["UUID"]), [*HVOX, k])
        self.assertEqual([pasted.entities_added for pasted in result.pasted],
                         [0, 1, 1])
        self.assertEqual(sorted(b.journal.written()), [(14, 64, 5)])
        self.assertEqual((b.entities_added, result.entities), (2, 2))
        identities = [list(stored_entity(save, cell)["UUID"])
                      for cell in (FRAME, CART)]
        self.assertNotEqual(identities[0], identities[1])
        self.assertTrue(all(identity[:3] != list(HVOX)
                            for identity in identities), identities)

    def test_a_worksite_admits_the_entities_and_restore_takes_them_back(self):
        """From a worksite's Builder the frame and the cart are written --
        each entity paste's one void cell admitted as a block write and
        each entity's cell as a spawn into an entities file the snapshot
        holds, present or not -- finished and saved; the worksite's check
        finds nothing uncovered, and ``restore()`` takes the entities back
        with the blocks: no entity file is left where there was none."""
        directory, _ = self.scene()
        site = Worksite.open(directory, (0, 0), (30, 30), name="framed")
        b = site.builder()
        self.assertEqual(b.machine(frame_and_cart().at(*FRAMED_AT),
                                   proof="static").entities, 2)
        self.assertEqual(b.finish().machines, [])
        site.save.save()
        self.assertEqual(sorted(entity_regions(directory)), ["r.0.0.mca"])
        self.assertEqual(site.check().uncovered, [])
        site.restore()
        self.assertEqual(entity_regions(directory), {})

    def test_two_sessions_save_the_same_entities_less_their_identities(self):
        """The frame and the cart written in two fresh copies of one scene
        save the same region files byte for byte, and the same entities but
        for the identity each paste mints them."""
        found = []
        for _ in range(2):
            directory, save, b = self.session()
            b.machine(frame_and_cart().at(*FRAMED_AT), proof="static")
            save.save()
            found.append((regions(directory), {
                cell: to_snbt(without(stored_entity(save, cell), "UUID"))
                for cell in (FRAME, CART)}))
        (first, kept), (second, again) = found
        self.assertEqual(sorted(first), sorted(second))
        for name in first:
            self.assertTrue(first[name] == second[name], f"{name} differs")
        self.assertEqual(kept, again)

    def test_two_entities_in_one_entity_chunk_are_one_paste(self):
        """The frame and the cart placed within chunk (0, 0): after the
        block paste, one entity paste, a structure void in the frame's
        cell -- the first of the two in ``(y, z, x)`` order -- carrying the
        frame and then the cart, holding the placeholders of their places,
        1 and 2, each landing in its own cell."""
        frame, cart = (2, 64, 4), (4, 64, 4)
        directory, save, b = self.session()
        with mock.patch.object(b, "_commit", wraps=b._commit) as commit:
            result = b.machine(frame_and_cart().at(2, 63, 4),
                               proof="static")
        (ops,), _ = commit.call_args
        self.assertEqual(len(ops), 2)
        paste = ops[1][1]
        self.assertEqual((paste.box, paste.entity_cells),
                         ((*frame, *frame), (frame, cart)))
        made = paste.schematic
        self.assertEqual([(str(entity["id"]), list(entity["UUID"]))
                          for entity in made.entities],
                         [("minecraft:item_frame", [*HVOX, 1]),
                          ("minecraft:hopper_minecart", [*HVOX, 2])])
        self.assertEqual(result.entities, 2)
        self.assertEqual(str(stored_entity(save, frame)["id"]),
                         "minecraft:item_frame")
        self.assertEqual(str(stored_entity(save, cart)["id"]),
                         "minecraft:hopper_minecart")

    def test_an_entity_written_otherwise_than_planned_raises(self):
        """The writer's own check of what it wrote holds each entity it
        wrote to its rendering, all but the ``UUID`` a paste mints: an
        entity paste changed after the plan was held -- the frame's stored
        yaw turned, which the game rewrites from its facing on load, so a
        typed read would pass it -- raises the writer's own ``NBTError``,
        no refusal, saying the write does not stand as planned."""
        original = MachineMixin._entity_pastes

        def turned(builder, *args, **kwargs):
            pastes = original(builder, *args, **kwargs)
            for paste in pastes:
                for entity in paste.schematic.entities:
                    if str(entity["id"]) == "minecraft:item_frame":
                        entity["Rotation"] = TagList(
                            [TagFloat(90.0), TagFloat(0.0)],
                            element_type=TAG_FLOAT)
            return pastes

        directory, save, b = self.session()
        with mock.patch.object(MachineMixin, "_entity_pastes", turned):
            with self.assertRaises(NBTError) as caught:
                b.machine(frame_and_cart().at(*FRAMED_AT), proof="static")
        self.assertNotIsInstance(caught.exception, Refused)
        self.assertIn("machine 'frame and cart' was written but does not "
                      f"stand as planned -- {FRAME}: its "
                      "minecraft:item_frame holds", str(caught.exception))

    def test_a_cart_on_a_rail_of_the_circuit_is_pasted_on_the_rail(self):
        """A minecart standing in a cell holding one of the circuit's rails
        is rendered on that rail (``Occupant.nbt(..., on_rail=True)``) in
        the writer's entity paste: 0.0625 over its cell's floor and off the
        ground, as the game leaves one and as the circuit's own schematic
        stands it -- every key but the ``UUID`` and the place in the paste
        the same as ``Circuit.to_schematic``'s -- where a cart in a cell
        with no rail of the circuit is pasted on the ground, as before."""
        railed = rail_and_cart()
        placed = railed.at(2, 63, 4)
        directory, save, b = self.session()
        cart = (2, 64, 4)
        self.assertEqual(sorted(placed.world_entities()), [cart])
        (paste,) = b._entity_pastes(placed, placed.world_entities(),
                                    {(0, 0): (5141,)}, "railed")
        (entity,) = paste.schematic.entities
        self.assertEqual((paste.entity_cells, str(entity["id"])),
                         ((cart,), "minecraft:minecart"))
        self.assertEqual(int(entity["OnGround"]), 0)
        self.assertEqual([float(v) for v in entity["Pos"]],
                         [0.5, 0.0625, 0.5])
        (drawn,) = railed.to_schematic(5141).entities
        keep = [key for key in drawn if key not in ("UUID", "Pos")]
        self.assertEqual([to_snbt(entity[key]) for key in keep],
                         [to_snbt(drawn[key]) for key in keep])
        self.assertEqual(float(drawn["Pos"][1]) % 1, 0.0625)

        # Off a rail of the circuit, the cart stands on the ground.
        (paste,) = b._entity_pastes(
            frame_and_cart().at(*FRAMED_AT),
            {CART: frame_and_cart().at(*FRAMED_AT).world_entities()[CART]},
            {(CART[0] >> 4, CART[2] >> 4): (5141,)}, "grounded")
        (entity,) = paste.schematic.entities
        self.assertEqual(int(entity["OnGround"]), 1)
        self.assertEqual(float(entity["Pos"][1]), 0.0)

    def test_a_cart_on_a_rail_is_held_exactly_as_rendered_on_it(self):
        """The writer's exact read-back of what it wrote renders a cart in
        a cell holding one of the circuit's rails on that rail, as its
        paste wrote it: a cart stored there 0.0625 up and off the ground
        is no complaint, and one stored on its cell's floor is one, naming
        the cell."""
        placed = rail_and_cart().at(2, 63, 4)
        directory, save, b = self.session()
        cart = (2, 64, 4)
        occupant = placed.world_entities()[cart]

        def complaints(on_rail: bool) -> list:
            tag = occupant.nbt(5141, cell=cart, on_rail=on_rail)
            being = _Being("minecraft:minecart", tuple(
                float(v) for v in tag["Pos"]), cart, tag)
            return _occupants_said(placed, {cart: [being]}, save, None,
                                   held={cart: "exact"}, strangers=True,
                                   rule="the machine")

        self.assertEqual(complaints(True), [])
        (said,) = complaints(False)
        self.assertTrue(said.startswith(f"{cart}: its minecraft:minecart "
                                        f"holds "), said)


class VersionContentsTests(ContentsCase):
    """Check 6's refusals of what a block holds, each before anything is
    written: a block entity bound for a chunk at a DataVersion no contents
    case was read at, and an item the game of its chunk lacks -- every
    fault of the check in one refusal, after a chunk newer than the
    world; and what a result says of the block entities of a chunk at
    another DataVersion than the verdicts' game, which the lookup at check
    7 makes static: whether the newest game's own chunk fixer turns them
    into its own (``contents_facts.carried``), which leaves the proof as it
    is."""

    def test_a_block_entity_into_a_chunk_of_an_unread_version_is_refused(self):
        """A hopper bound for a chunk restamped 4671: what a hopper holds
        was read from the game at 4903, 5023 and 5141 alone, so nothing
        renders it there. The chest beside it, in that chunk too, is the second
        fault."""
        directory, save = self.scene(older=((1, 0),))
        save.dimension().chunk(1, 0).data["DataVersion"] = TagInt(4671)
        save = self.reloaded(directory, save)
        b = Builder(save)
        circuit = one(Part.hopper((0, 0, 0), into="down"),
                      Part.chest((1, 0, 0), front="north"), name="unread")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(19, 63, 4), proof="static"),
            "machine 'unread' cannot be written: 2 faults, first: the "
            "minecraft:hopper at (19, 64, 4) would be stored in chunk (1, 0), "
            "at DataVersion 4671, and what a hopper holds was read from the "
            "game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1). Nothing was written")
        self.assertEqual(refused.faults[1], (
            "the minecraft:chest at (20, 64, 4) would be stored in chunk (1, "
            "0), at DataVersion 4671, and what a chest holds was read from "
            "the game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1)"))

    def test_every_fault_of_the_check_is_in_one_refusal(self):
        """In a 26.2 world holding a chunk newer than it and one restamped
        4671: the newer chunk first, then the block entity bound for the
        old one, in one refusal."""
        directory, save = self.scene(4903, newer=((1, 0),))
        save.dimension().chunk(0, 0).data["DataVersion"] = TagInt(4671)
        save = self.reloaded(directory, save)
        b = Builder(save)
        circuit = one(Part.hopper((0, 0, 0), into="down"),
                      Part.chest((2, 0, 0), front="north"), name="both")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(14, 63, 4), proof="static"))
        self.assertEqual(refused.faults, [
            "chunk (1, 0) is at DataVersion 5023, newer than the world's "
            "level.dat (4903), and a paste into it would be refused after the "
            "pastes before it had landed",
            "the minecraft:hopper at (14, 64, 4) would be stored in chunk (0, "
            "0), at DataVersion 4671, and what a hopper holds was read from "
            "the game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1)"])

    def test_an_item_the_chunks_game_lacks_is_refused_there_alone(self):
        """A chest holding the first item 26.3 lacks, read off the item
        registry now: refused in a 26.3 chunk, in the item checks' words
        after the chest and the chunk; written in a 26.4 chunk, the item
        stored with it."""
        lacking = sorted(item_registry.lacks(5023, "item"))[0]
        held = Contents.chest([Stack(lacking)])
        (fault,) = held.missing(5023)
        circuit = one(Part.chest((0, 0, 0), front="north",
                                 items=[Stack(lacking)]), name="new item")
        directory, save, b = self.session(older=((1, 0),))
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(20, 63, 4), proof="static"),
            "machine 'new item' cannot be written: the minecraft:chest at "
            f"(20, 64, 4) in chunk (1, 0): {fault}. Nothing was written")
        self.assertEqual(refused.faults, [
            f"the minecraft:chest at (20, 64, 4) in chunk (1, 0): {fault}"])
        result = b.machine(circuit.at(8, 63, 4), proof="static")
        self.assertEqual(result.block_entities, 1)
        self.assertIn(f'id:"{lacking}"', stored(save, (8, 64, 4)))

    def test_the_unread_versions_come_before_the_items_a_game_lacks(self):
        """A chest in a 26.3 chunk holding the first item 26.3 lacks, and
        east of it a hopper bound for a chunk restamped 4671: the hopper's
        fault first, though its cell comes after the chest's, then the
        chest's item -- every fault of the check in one refusal."""
        directory, save = self.scene(older=((0, 0), (1, 0)))
        save.dimension().chunk(1, 0).data["DataVersion"] = TagInt(4671)
        save = self.reloaded(directory, save)
        b = Builder(save)
        lacking = sorted(item_registry.lacks(5023, "item"))[0]
        (fault,) = Contents.chest([Stack(lacking)]).missing(5023)
        circuit = one(Part.chest((0, 0, 0), front="north",
                                 items=[Stack(lacking)]),
                      Part.hopper((3, 0, 0), into="down"), name="order")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(14, 63, 4), proof="static"),
            "machine 'order' cannot be written: 2 faults, first: the "
            "minecraft:hopper at (17, 64, 4)")
        self.assertEqual(refused.faults, [
            "the minecraft:hopper at (17, 64, 4) would be stored in chunk (1, "
            "0), at DataVersion 4671, and what a hopper holds was read from "
            "the game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1)",
            f"the minecraft:chest at (14, 64, 4) in chunk (0, 0): {fault}"])

    def test_a_block_left_as_it_stands_is_not_asked_its_chunks_version(self):
        """A machine hopper standing in a chunk since restamped 4671, where
        nothing here reads or renders what a hopper holds: written again,
        it is left as it stands and its chunk's version is not asked, so
        nothing is refused; with ``overwrite=True`` its block entity would
        be written there, and that is refused in check 6's words."""
        directory, save, placed = restamped(self)
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.written, result.already,
                          result.block_entities), (0, 2, 0))
        b = Builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, proof="static", overwrite=True),
            "machine 'old hopper' cannot be written: the minecraft:hopper at "
            "(20, 64, 4) would be stored in chunk (1, 0), at DataVersion "
            "4671, and what a hopper holds was read from the game only at "
            "DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and 5141 (26.4.1). Nothing "
            "was written")

    #: Where check 6 says what an entity holds was read from the game.
    INSIDE = ("was read from the game only at DataVersion 5141 (26.4.1), "
              "inside its test server")

    def test_an_entity_into_an_entity_chunk_of_26_3_is_refused(self):
        """In a 26.4 world whose entity chunk (1, 0) the game left at 26.3
        (``old_entities=``), the cart bound for it is refused, naming the
        entity chunk at its version; the frame, bound for chunk (0, 0),
        which has no entity chunk yet and gets one at the world's 26.4, is
        no fault."""
        directory, save, b = self.session(old_entities=((1, 0),))
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            f"machine 'frame and cart' cannot be written: the "
            f"minecraft:hopper_minecart at {CART} would be stored in the "
            f"entity chunk (1, 0), at DataVersion 5023, and what a hopper "
            f"minecart holds {self.INSIDE}. Nothing was written")
        self.assertEqual(len(refused.faults), 1)

    def test_an_entity_into_a_new_entity_chunk_of_a_26_2_world_is_refused(
            self):
        """In a 26.2 world, neither chunk has an entity chunk, and the paste
        would make each at the world's 26.2: both entities refused, the
        frame first, in ``(y, z, x)`` order."""
        directory, save, b = self.session(4903)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            f"machine 'frame and cart' cannot be written: 2 faults, first: "
            f"the minecraft:item_frame at {FRAME} would be stored in a new "
            f"entity chunk (0, 0), at the world's DataVersion 4903, and what "
            f"an item frame holds {self.INSIDE}. Nothing was written")
        self.assertEqual(refused.faults[1], (
            f"the minecraft:hopper_minecart at {CART} would be stored in a "
            f"new entity chunk (1, 0), at the world's DataVersion 4903, and "
            f"what a hopper minecart holds {self.INSIDE}"))

    def test_an_entity_chunk_recording_no_version_or_newer_is_refused(self):
        """An entity chunk that records no DataVersion is named as such.
        One newer than the world's level.dat -- a 26.4 entity chunk in a
        26.3 world, at the one version entities were read at, so no entity
        fault of its own -- is refused among the chunks newer than the
        world, where the lower tier would refuse its paste only after the
        pastes ahead of it had landed: the whole machine standing in that
        chunk, the one fault."""
        directory, save = self.scene()
        save.dimension().entity_chunk(0, 0, create=True, data_version=5141)
        del save.dimension().entity_chunk(0, 0).data["DataVersion"]
        save = self.reloaded(directory, save)
        b = Builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            f"machine 'frame and cart' cannot be written: the "
            f"minecraft:item_frame at {FRAME} would be stored in the entity "
            f"chunk (0, 0), which records no DataVersion, and what an item "
            f"frame holds {self.INSIDE}. Nothing was written")
        directory, save = self.scene(5023)
        save.dimension().entity_chunk(0, 0, create=True, data_version=5141)
        save = self.reloaded(directory, save)
        b = Builder(save)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(2, 63, 4), proof="static"),
            "machine 'frame and cart' cannot be written: the entity chunk "
            "(0, 0) is at DataVersion 5141, newer than the world's level.dat "
            "(5023), and a paste into it would be refused after the pastes "
            "before it had landed. Nothing was written")
        self.assertEqual(len(refused.faults), 1)

    def test_entity_storage_that_cannot_be_read_raises(self):
        """Entity storage in the claim's box that exists and cannot be read
        is corruption, never a claim with nobody in it: its ``NBTError``,
        naming the chunk, and nothing written."""
        directory, save, b = self.session(old_entities=((1, 0),))
        spoiled(directory, (1, 0))
        save = MinecraftSave.load(directory)
        b = Builder(save)
        raised = self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            "chunk (1, 0): entity storage", kind=NBTError)
        self.assertNotIsInstance(raised, Refused)

    def test_an_entity_left_as_it_stands_is_not_asked_its_chunks_version(
            self):
        """The frame and the cart written, and the cart's entity chunk then
        restamped 26.2: written again, both stand as the rule stands them
        and are left, so neither entity chunk's version is asked and nothing
        is refused."""
        directory, save, b = self.session()
        placed = frame_and_cart().at(*FRAMED_AT)
        b.machine(placed, proof="static")
        save = self.reloaded(directory, save)
        save.dimension().entity_chunk(1, 0).data["DataVersion"] = TagInt(4903)
        save = self.reloaded(directory, save)
        result = Builder(save).machine(placed, proof="static")
        self.assertEqual((result.written, result.entities,
                          result.entities_already), (0, 0, 2))

    def test_an_item_an_entitys_game_lacks_is_refused_after_the_versions(
            self):
        """What an entity's game lacks, in the item checks' words after the
        entity and its entity chunk -- every such fault after every version
        fault. While entities are read at 26.4 alone no item of a stack
        built here is one the entity game lacks, so the reading is patched
        to say one is; the cart, bound for a 26.3 entity chunk, is refused
        by its version first."""
        directory, save, b = self.session(old_entities=((1, 0),))
        with mock.patch.object(Occupant, "missing",
                               lambda occupant, version: (
                                   f"no {occupant.kind} at {version}",)):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                                  proof="static"))
        self.assertEqual(refused.faults, [
            f"the minecraft:hopper_minecart at {CART} would be stored in the "
            f"entity chunk (1, 0), at DataVersion 5023, and what a hopper "
            f"minecart holds {self.INSIDE}",
            f"the minecraft:item_frame at {FRAME} in the entity chunk (0, 0): "
            f"no minecraft:item_frame at 5141"])

    def test_a_block_entitys_items_come_before_an_entitys(self):
        """A chest in a 26.3 chunk holding the first item 26.3 lacks, beside
        the frame and the cart, whose game is patched to lack what they
        hold, as above: one refusal, the chest's item first, though its
        cell comes after both entities', then the frame's and the cart's,
        each in cell order -- every block entity before every entity."""
        lacking = sorted(item_registry.lacks(5023, "item"))[0]
        (fault,) = Contents.chest([Stack(lacking)]).missing(5023)
        circuit = Circuit(list(frame_and_cart().parts) + [
            Part.block((3, -1, 0), STONE, casing=True),
            Part.chest((3, 0, 0), front="north", items=[Stack(lacking)])],
            name="items")
        directory, save, b = self.session(older=((1, 0),))
        with mock.patch.object(Occupant, "missing",
                               lambda occupant, version: (
                                   f"no {occupant.kind} at {version}",)):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(circuit.at(*FRAMED_AT), proof="static"))
        self.assertEqual(refused.faults, [
            f"the minecraft:chest at (17, 64, 4) in chunk (1, 0): {fault}",
            f"the minecraft:item_frame at {FRAME} in the entity chunk (0, 0): "
            f"no minecraft:item_frame at 5141",
            f"the minecraft:hopper_minecart at {CART} in the entity chunk (1, "
            f"0): no minecraft:hopper_minecart at 5141"])

    #: The line a result gives the chest and the furnace of
    #: :meth:`test_the_result_names_what_the_fixer_does_in_an_older_chunk`.
    CARRIED = ("the machine's block entities in chunk (1, 0), at DataVersion "
               "5023: the 26.4.1 game's own chunk fixer turned every case of "
               "minecraft:chest and minecraft:furnace read at that version "
               "into its own (contents_facts.carried); that says nothing of "
               "the chunk's blocks, so it leaves the proof as it is")

    def test_the_result_names_what_the_fixer_does_in_an_older_chunk(self):
        """A hopper in a 26.4 chunk and a chest and a furnace across the
        seam in a 26.3 one, the game's verdict patched in at its frame: the
        lookup makes it ``static`` at check 7, for the 26.3 chunk, and the
        result names, after the proof line, the kinds of block entity
        standing there and whether the 26.4.1 game's own chunk fixer turned
        every case of each read at 26.3 into its own -- as
        ``contents_facts.carried`` says, ``fixtures/contents.json``'s
        ``carried`` as the game answered it, true for both -- which says
        nothing of the chunk's blocks, so the proof is left as it is; of the
        26.4 chunk it names nothing. With the furnace's answer patched to
        false, the line names the chest alone as turned. The words are this
        library's own, pinned."""
        self.assertTrue(contents_facts.carried("minecraft:chest", 5023))
        self.assertTrue(contents_facts.carried("minecraft:furnace", 5023))
        circuit = one(Part.hopper((0, 0, 0), into="down"),
                      Part.chest((2, 0, 0), front="north"),
                      Part.furnace((3, 0, 0), front="north"), name="seam")
        self.verdicts.update(passes(circuit))
        placed = circuit.at(14, 63, 4)

        def described():
            directory, save, b = self.session(older=((1, 0),))
            result = b.machine(placed, proof="static")
            self.assertEqual(result.proof.level, "static")
            self.assertTrue(result.proof.why.startswith(
                "chunk (1, 0) is at DataVersion 5023"), result.proof.why)
            lines = result.describe().splitlines()
            at = lines.index(f"proof: {result.proof}")
            self.assertTrue(lines[at + 2].startswith("checks made: "),
                            lines[at + 2])
            self.assertEqual(
                [line for line in lines
                 if line.startswith("the machine's block entities")],
                [lines[at + 1]])
            return lines[at + 1]

        self.assertEqual(described(), self.CARRIED)
        real = contents_facts.carried
        with mock.patch.object(
                contents_facts, "carried",
                lambda kind, version: (kind != "minecraft:furnace"
                                       and real(kind, version))):
            self.assertEqual(described(), self.CARRIED.replace(
                "minecraft:chest and minecraft:furnace read at that version "
                "into its own", "minecraft:chest read at that version into "
                "its own, and nothing here shows it turns "
                "minecraft:furnace"))


class OccupancyContentsTests(ContentsCase):
    """Check 9 over a block that keeps a block entity: left where its block
    entity holds the rule's contents, read at its chunk's DataVersion; kept
    and counted where it holds other contents, the rule's written over them
    with ``overwrite=True``, and counted apart where this library does not
    read what it holds; and written, block and block entity, where none is
    stored or one of another type. Over an entity's cell: an entity of the
    rule's standing as the rule stands it left, every other entity in the
    claim refused, a block there taken by ``dig=`` or ``overwrite=`` but
    water and lava never; and whatever would make the game drop a frame --
    a block rising into its cell, as it stands or as the next update beside
    it leaves it, a hanging entity of the world's meeting it, the game
    dropping whichever fails first, or the world border's collision, where
    the border stands or where it moves -- refused."""

    def laid(self, *, version=5141, older=(), circuit=None, at=LINE_AT):
        """``(directory, save, placed)``: ``circuit`` (the line unless told)
        written at ``at`` in a fresh scene of ``version``, saved and read
        back."""
        placed = (circuit or line()).at(*at)
        directory, save, b = self.session(version, older=older)
        b.machine(placed, proof="static")
        return directory, self.reloaded(directory, save), placed

    def test_a_machine_standing_with_its_contents_is_left(self):
        """Written again over itself: every cell already, no block entity
        written, nothing journaled."""
        directory, save, placed = self.laid()
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.written, result.already,
                          result.block_entities, result.kept), (0, 8, 0, 0))
        self.assertEqual(b.blocks_set, 0)

    def test_other_contents_are_kept_and_counted_or_written_over(self):
        """A hopper of the line holding a stack the rule's does not: kept as
        it stands and counted, the result saying so; with
        ``overwrite=True`` the rule's contents written over it, the hopper
        named as taken."""
        directory, save, placed = self.laid()
        hopper = (11, 64, 10)
        tile = next(entry for entry in tiles_of(save, (0, 0))
                    if (int(entry["x"]), int(entry["y"]), int(entry["z"]))
                    == hopper)
        tile["Items"] = TagList([TagCompound({
            "Slot": TagByte(0), "count": TagInt(3),
            "id": TagString("minecraft:iron_ingot")})],
            element_type=TAG_COMPOUND)
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.written, result.already, result.kept,
                          result.block_entities), (0, 8, 1, 0))
        self.assertIn("kept as they stood: 1 machine block holding other "
                      "contents than its rule's (overwrite=True writes the "
                      "rule's)", result.describe().splitlines())
        self.assertIn("count:3", stored(save, hopper))
        b = Builder(save)
        result = b.machine(placed, proof="static", overwrite=True)
        self.assertEqual((result.written, result.kept, result.block_entities,
                          result.removed), (1, 0, 1, {"minecraft:hopper": 1}))
        self.assertEqual(stored(save, hopper), vendored("hopper.rest", 5141))

    def test_a_block_with_no_block_entity_or_another_is_written(self):
        """A hopper set with no block entity, and one standing over a chest's
        block entity: each written, block and block entity, and nothing
        named as taken."""
        directory, save = self.scene()
        placed = line().at(*LINE_AT)
        cells = placed.world_cells()
        for cell in ((10, 64, 10), (12, 64, 10)):
            self.assertTrue(save.set_block(*cell, cells[cell]))
        tiles = save.dimension().chunk(0, 0).data.setdefault(
            "block_entities", TagList(element_type=TAG_COMPOUND))
        tiles.append(TagCompound({
            "id": TagString("minecraft:chest"), "x": TagInt(12),
            "y": TagInt(64), "z": TagInt(10)}))
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.written, result.already,
                          result.block_entities, result.removed),
                         (4, 4, 4, {}))
        for cell in ((10, 64, 10), (12, 64, 10)):
            self.assertEqual(stored(save, cell), vendored("hopper.rest", 5141))

    def test_a_26_2_block_entity_holding_the_rules_contents_is_left(self):
        """A furnace in a 26.2 chunk of a 26.3 world, standing as an earlier
        session wrote it in that version's form: read at its chunk's
        version it holds the rule's contents, so it is already standing and
        left -- never kept as other contents. The chunk is 26.2's, under a
        26.3 level.dat, since 26.4 saves every case 26.3 saved alike, and
        only 26.2's furnace has a form of its own."""
        circuit = one(Part.furnace((0, 0, 0), front="north"),
                      Part.chest((1, 0, 0), front="north"), name="old")
        directory, save, placed = self.laid(version=5023, older=((1, 0),),
                                            circuit=circuit, at=(20, 63, 4))
        self.assertEqual(stored(save, (20, 64, 4)),
                         vendored("empty.furnace", 4903))
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.written, result.already, result.kept),
                         (0, 4, 0))

    def test_a_block_entity_this_library_does_not_read_is_counted_apart(self):
        """A machine hopper standing in a chunk restamped 4671, whose block
        entity this library reads back raw: left, and counted apart from a
        block holding other contents -- what it holds is not known -- its
        line offering no ``overwrite=True``, which check 6 refuses there.
        No contents case was read at 4671, so ``contents_facts.carried`` is
        false there, and the result says nothing shows the newest game's
        own chunk fixer turning the hopper into its own. The words are this
        library's own, pinned."""
        directory, save, placed = restamped(self)
        result = Builder(save).machine(placed, proof="static")
        self.assertEqual((result.already, result.kept, result.unread),
                         (2, 0, 1))
        lines = result.describe().splitlines()
        self.assertIn("kept as they stood: 1 machine block holding a block "
                      "entity this library does not read at its chunk's "
                      "DataVersion, so what it holds is not known", lines)
        self.assertFalse(any("overwrite=True" in line for line in lines))
        self.assertFalse(any("other contents" in line for line in lines))
        self.assertFalse(contents_facts.carried("minecraft:hopper", 4671))
        self.assertIn(
            "the machine's block entities in chunk (1, 0), at DataVersion "
            "4671: nothing here shows the 26.4.1 game's own chunk fixer turns "
            "minecraft:hopper stored at that version into its own "
            "(contents_facts.carried); that says nothing of the chunk's "
            "blocks, so it leaves the proof as it is", lines)

    def test_one_read_raw_in_a_chunk_of_a_read_version_is_written_over(self):
        """A hopper of the line given a name in its 26.4 chunk, which no
        case reads, so it reads back raw: counted apart and left; with
        ``overwrite=True`` -- which check 6 lets, the chunk being at a
        version contents were read at -- the rule's contents are written
        over it, the game's own text for a hopper at rest, and the hopper
        named as taken."""
        directory, save, b = self.session()
        placed = line().at(*LINE_AT)
        b.machine(placed, proof="static")
        save = self.reloaded(directory, save)
        hopper = (11, 64, 10)
        tile = next(entry for entry in tiles_of(save, (0, 0))
                    if (int(entry["x"]), int(entry["y"]), int(entry["z"]))
                    == hopper)
        tile["CustomName"] = TagString('"named"')
        result = Builder(save).machine(placed, proof="static")
        self.assertEqual((result.written, result.kept, result.unread),
                         (0, 0, 1))
        result = Builder(save).machine(placed, proof="static", overwrite=True)
        self.assertEqual((result.written, result.unread, result.removed),
                         (1, 0, {"minecraft:hopper": 1}))
        self.assertEqual(stored(save, hopper), vendored("hopper.rest", 5141))

    #: What check 9 says of an entity in the claim that the rule does not
    #: hold: this library's own words, pinned.
    STRANGER = ("in the machine's claim{}: nothing here removes an entity, "
                "and what it would do to the machine is not judged -- move "
                "it, or move the machine")

    def test_an_entity_standing_already_is_left_whatever_it_holds(self):
        """The frame and the cart written, saved and read back, then the
        frame's item turned in storage: written again, with
        ``overwrite=True`` as much as without, both stand as the rule
        stands them and are left, the frame still turned as stored --
        nothing removes an entity -- and nothing is written, the entity
        files byte for byte as they were."""
        directory, save, b = self.session()
        placed = frame_and_cart().at(*FRAMED_AT)
        b.machine(placed, proof="static")
        save = self.reloaded(directory, save)
        stored_entity(save, FRAME)["ItemRotation"] = TagByte(5)
        save = self.reloaded(directory, save)
        before = entity_regions(directory)
        for overwrite in (False, True):
            with self.subTest(overwrite=overwrite):
                b = Builder(save)
                result = b.machine(placed, proof="static",
                                   overwrite=overwrite)
                self.assertEqual((result.written, result.entities,
                                  result.entities_already, b.entities_added),
                                 (0, 0, 2, 0))
                self.assertIn("block entities written: 0; entities written: "
                              "0 (2 already standing)",
                              result.describe().splitlines())
        save.save()
        self.assertEqual(int(stored_entity(save, FRAME)["ItemRotation"]), 5)
        after = entity_regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)

    def test_an_entity_in_the_claim_the_rule_does_not_hold_is_refused(self):
        """An item lying in a hopper's cell of the line, and a zombie
        standing in the cart's cell: each refused, naming where it stands,
        the one in an entity's cell naming what the machine puts there --
        nothing here removes an entity."""
        directory, save, b = self.session()
        self.assertTrue(save.spawn_entity("minecraft:item", 11.5, 64.0, 10.5))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(line().at(*LINE_AT), proof="static"),
            "machine 'run' cannot be written: a minecraft:item stands at "
            "(11.5, 64, 10.5), " + self.STRANGER.format("")
            + ". Nothing was written")
        directory, save, b = self.session()
        self.assertTrue(save.spawn_entity("minecraft:zombie", 16.5, 64.0, 4.5))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            "machine 'frame and cart' cannot be written: a minecraft:zombie "
            "stands at (16.5, 64, 4.5), " + self.STRANGER.format(
                ", where the machine puts its hopper minecart, holding 64 "
                "iron_ingot in slot 0"))

    def test_a_frame_hung_otherwise_in_its_cell_is_refused(self):
        """An item frame standing in the frame's cell facing west, one
        facing its way but hung by its ``block_pos`` in the cell beside,
        and two hung as the rule hangs it: each refused, every frame named,
        since nothing here removes an entity."""
        def hung(facing: int, block) -> dict:
            return {"Facing": TagByte(facing),
                    "block_pos": TagIntArray(list(block))}

        cases = (
            ("facing west", [(14.96875, 4.5, hung(4, FRAME))]),
            ("hung beside", [(14.5, 4.96875, hung(2, (15, 64, 4)))]),
            ("two", [(14.5, 4.96875, hung(2, FRAME))] * 2),
        )
        for name, frames in cases:
            with self.subTest(name):
                directory, save, b = self.session()
                for x, z, extra in frames:
                    self.assertTrue(save.spawn_entity(
                        "minecraft:item_frame", x, 64.5, z, extra=extra))
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                                      proof="static"))
                self.assertEqual(len(refused.faults), len(frames))
                self.assertTrue(all(
                    fault.startswith("a minecraft:item_frame stands at (14.")
                    and fault.endswith(self.STRANGER.format(
                        ", where the machine puts its item frame hung on the "
                        "block to its south, holding 1 iron_ingot, turned 3"))
                    for fault in refused.faults), refused.faults)

    def test_a_block_in_an_entitys_cell_is_taken_or_refused(self):
        """Grass in the cart's cell is refused, the advice to dig, and with
        ``dig=True`` taken: written air, counted cleared and named as
        taken, the cart standing in its place. Gold there is refused
        whatever ``dig=`` says, and taken with ``overwrite=True``."""
        grass = "minecraft:short_grass"
        directory, save, b = self.session()
        self.assertTrue(save.set_block(*CART, grass))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static"),
            f"machine 'frame and cart' cannot be written: {CART} holds "
            f"{grass}, where the machine's hopper minecart stands: pass "
            f"dig=True to take it. Nothing was written")
        result = b.machine(frame_and_cart().at(*FRAMED_AT), proof="static",
                           dig=True)
        self.assertEqual((result.cleared, result.removed, result.entities),
                         (1, {grass: 1}, 2))
        self.assertEqual(save.get_block(*CART).name, "minecraft:air")
        self.assertEqual(str(stored_entity(save, CART)["id"]),
                         "minecraft:hopper_minecart")
        directory, save, b = self.session()
        self.assertTrue(save.set_block(*CART, GOLD))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                              proof="static", dig=True),
            f"{CART} holds {GOLD}, where the machine's hopper minecart "
            f"stands: pass overwrite=True to take it")
        result = b.machine(frame_and_cart().at(*FRAMED_AT), proof="static",
                           overwrite=True)
        self.assertEqual((result.cleared, result.removed), (1, {GOLD: 1}))

    def test_a_world_block_rising_into_a_frames_cell_is_refused(self):
        """A frame hung on the side of a stone block with no casing under
        it, over the world's own cell: a fence there with an arm toward the
        frame's side, or a gate shut across it, rises half a block into
        the frame's cell and meets the frame, which the game drops
        (``ItemFrame.survives``, javap 26.3) -- refused; the floor's stone
        lets it hang, and it is written. A fence whose arm points away is
        the next test's."""
        hung = hung_frame()
        cases = (
            ("minecraft:oak_fence[south=true]", True),
            ("minecraft:oak_fence_gate[facing=east]", True),
            (STONE, False),
        )
        for block, meets in cases:
            with self.subTest(block=block):
                directory, save, b = self.session()
                self.assertTrue(save.set_block(20, 63, 20, block))
                if not meets:
                    result = b.machine(hung.at(20, 63, 20), proof="static")
                    self.assertEqual(result.entities, 1)
                    continue
                found = PlanView.over(save).state((20, 63, 20))
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung.at(20, 63, 20), proof="static"),
                    f"machine 'hung' cannot be written: (20, 63, 20) holds "
                    f"{found}, whose collision rises half a block into (20, "
                    f"64, 20) and meets the machine's item frame hung there: "
                    f"the game drops an item frame a block's collision meets "
                    f"-- move it, or move the machine. Nothing was written")

    #: What the next block update does to a fence under the frame:
    #: this library's own words, pinned.
    TURNS = ("(20, 63, 20) holds minecraft:oak_fence[east={},north={},"
             "south=false,waterlogged=false,west={}], which the next block "
             "update beside it -- finish()'s connect pass makes one -- turns "
             "to minecraft:oak_fence[east=true,north=true,south=true,"
             "waterlogged=false,west=true], whose collision rises half a "
             "block into (20, 64, 20) and meets the machine's item frame "
             "hung there: the game drops an item frame a block's collision "
             "meets -- move it, or move the machine")

    def test_a_fence_the_next_update_turns_toward_a_frame_is_refused(self):
        """A fence's arms are what its neighbors decide, and the game
        changes them at the next block update beside it, which
        ``finish()``'s connect pass makes. A world fence under the frame
        with no arm toward the frame's side as it stands, where the
        machine's casing goes beside it on that side over the world's air:
        the update turns that arm on, and the game drops the frame -- so
        it is refused before anything is written, naming the fence as it
        stands and as it will. So is a fence of the machine's own under its
        frame, settled over the circuit alone with no arm at all, which the
        world's stone round it joins on every side. A world fence with
        nothing to join on the frame's side -- no casing under the frame's
        stone, and air there -- lets the frame hang: it is written, and
        ``finish()`` leaves the fence's arm off and lists nothing."""
        directory, save, b = self.session()
        self.assertTrue(save.set_block(20, 63, 21, "minecraft:air"))
        self.assertTrue(save.set_block(
            20, 63, 20,
            "minecraft:oak_fence[east=true,north=true,west=true]"))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(hung_frame().at(20, 63, 20), proof="static"),
            "machine 'hung' cannot be written: "
            + self.TURNS.format("true", "true", "true")
            + ". Nothing was written")
        own = Circuit([Part.block((0, -1, 0), "minecraft:oak_fence"),
                       Part.block((0, 0, 1), STONE),
                       Part.frame((0, 0, 0), on="south")], name="own fence")
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(own.at(20, 63, 20), proof="static", dig=True),
            "machine 'own fence' cannot be written: "
            + self.TURNS.format("false", "false", "false")
            + ". Nothing was written")
        directory, save, b = self.session()
        self.assertTrue(save.set_block(20, 63, 21, "minecraft:air"))
        self.assertTrue(save.set_block(20, 63, 20,
                                       "minecraft:oak_fence[north=true]"))
        self.assertEqual(b.machine(bare_frame().at(20, 63, 20),
                                   proof="static").entities, 1)
        self.assertEqual(b.finish().machines, [])
        self.assertEqual(save.get_block(20, 63, 20).properties["south"],
                         "false")

    #: What check 9 says of a hanging entity of the world's an item frame
    #: of the machine would meet: this library's own words, pinned -- where
    #: it hangs, how it meets the frame, and what the game drops
    #: (:attr:`FRAME_DROPS` or :attr:`PAINTING_DROPS`).
    MEETS = ("{}, facing north, {}: {}, and nothing here removes an entity "
             "-- move it, or move the machine")

    #: What the game drops where a frame of the world's meets the machine's.
    FRAME_DROPS = ("the game drops an item frame another hanging entity "
                   "facing its way meets (ItemFrame.survives)")

    #: What the game drops where a painting of the world's and the
    #: machine's frame meet: whichever asks first. Each asks on a count of
    #: its own ticks and fails its own survival test while the other
    #: hangs, and the first to fail is discarded there and then, so the
    #: other's next ask no longer finds it (``BlockAttachedEntity.tick``,
    #: ``Entity.setRemoved``, javap 26.3).
    PAINTING_DROPS = ("where the two meet the game drops whichever asks "
                      "first, the painting or the machine's item frame, each "
                      "for another hanging entity facing its way "
                      "(HangingEntity.survives, ItemFrame.survives)")

    def test_a_hanging_entity_a_frame_would_meet_is_refused(self):
        """``ItemFrame.survives`` asks last that no other hanging entity
        facing the frame's way has a box reaching into the frame's
        (``HangingEntity.canCoexist``, javap 26.3), and the game drops the
        frame, or what it meets, whichever fails first. Where its ``Pos`` falls
        outside the machine's claim, each of these faces the frame's way
        against the face it hangs on, and is refused: the two-block pool
        painting hung by the cell beside the frame's, which may reach over
        it -- how large a painting is is its variant's, which nothing here
        reads; a painting and an item frame each hung by its ``block_pos``
        in the frame's own cell, which the game hangs it by within 16
        blocks of its ``Pos``; and a painting whose ``block_pos`` is 16
        blocks or more from its ``Pos`` -- which the game does not hang it
        by -- judged by the cell its ``Pos`` falls in. The largest painting
        the game allows, 16 blocks a side, reaches from the cell it hangs
        by 8 cells counterclockwise and up and 7 clockwise and down
        (``Painting.calculateBoundingBox``) -- facing north, 8 west and up,
        7 east and down -- so one hung by a cell from 7 west of the frame
        to 8 east of it, and from 8 under it to 7 over it, is refused too,
        its facing byte read as the game wraps one
        (``Direction.from2DDataValue``: 6 is north). A painting facing the
        other way, one a block out from the face, one hung 8 west of the
        frame, past that reach, and an item frame of the world's hung by
        the cell beside the frame's, whose box stays in its own cell, let
        it hang, and it is written."""
        painting, frame = "minecraft:painting", "minecraft:item_frame"
        puts = ("where the machine puts its item frame hung on the block to "
                "its south, empty")

        def may(block) -> str:
            return (f"hung by {block} against the face the machine's item "
                    f"frame in (20, 64, 20) hangs on, and may reach over it "
                    f"-- a painting is as large as its variant, up to 16 "
                    f"blocks a side, which nothing here reads")

        refused = (
            ("the pool beside", painting, (21.0, 64.5, 20.96875),
             (21, 64, 20), "a minecraft:painting hangs at (21, 64.5, "
             "20.9688)", may((21, 64, 20))),
            ("a painting by the frame's cell", painting,
             (24.5, 64.5, 20.96875), HUNG, "a minecraft:painting hangs at "
             "(24.5, 64.5, 20.9688)", f"hung by {HUNG}, {puts}"),
            ("a frame by the frame's cell", frame, (23.5, 64.5, 20.96875),
             HUNG, "a minecraft:item_frame hangs at (23.5, 64.5, 20.9688)",
             f"hung in {HUNG}, {puts}"),
            ("a block_pos too far to hang by", painting,
             (21.0, 64.5, 20.96875), (21, 64, 40), "a minecraft:painting "
             "hangs at (21, 64.5, 20.9688)", may((21, 64, 20))),
            ("seven west", painting, (13.5, 64.5, 20.96875),
             (13, 64, 20), "a minecraft:painting hangs at (13.5, 64.5, "
             "20.9688)", may((13, 64, 20))),
            ("eight east", painting, (28.5, 64.5, 20.96875),
             (28, 64, 20), "a minecraft:painting hangs at (28.5, 64.5, "
             "20.9688)", may((28, 64, 20))),
            ("seven over", painting, (20.5, 71.5, 20.96875), (20, 71, 20),
             "a minecraft:painting hangs at (20.5, 71.5, 20.9688)",
             may((20, 71, 20))),
            ("eight under", painting, (20.5, 56.5, 20.96875), (20, 56, 20),
             "a minecraft:painting hangs at (20.5, 56.5, 20.9688)",
             may((20, 56, 20))),
            ("facing 6, read as north", painting, (21.0, 64.5, 20.96875),
             (21, 64, 20), "a minecraft:painting hangs at (21, 64.5, "
             "20.9688)", may((21, 64, 20))),
        )
        for name, ident, pos, block, at, over in refused:
            with self.subTest(name):
                directory, save, b = self.session()
                hanging(save, ident, pos, 6 if name.startswith("facing 6")
                        else 2, block)
                caught = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung_frame().at(20, 63, 20),
                                      proof="static"),
                    "machine 'hung' cannot be written: "
                    + self.MEETS.format(at, over, self.PAINTING_DROPS
                                        if ident == painting
                                        else self.FRAME_DROPS)
                    + ". Nothing was written")
                self.assertEqual(len(caught.faults), 1)
        written = (
            ("facing south", painting, (22.0, 64.5, 20.03125), 0,
             (21, 64, 20)),
            ("a block out", painting, (21.0, 64.5, 19.96875), 2,
             (21, 64, 19)),
            ("eight west", painting, (12.5, 64.5, 20.96875), 2,
             (12, 64, 20)),
            ("a frame beside", frame, (21.5, 64.5, 20.96875), 2,
             (21, 64, 20)),
        )
        for name, ident, pos, facing, block in written:
            with self.subTest(name):
                directory, save, b = self.session()
                hanging(save, ident, pos, facing, block)
                result = b.machine(hung_frame().at(20, 63, 20),
                                   proof="static")
                self.assertEqual(result.entities, 1)

    def test_a_frame_and_a_painting_meet_alike_either_way(self):
        """The game asks whether a frame and a painting meet from both
        sides, and the two answers are one: ``ItemFrame.survives`` ends in
        ``canCoexist(true)`` over the frame's pop box, and a painting's
        survival -- ``HangingEntity.survives``, which ``Painting`` does not
        override -- in ``canCoexist(false)`` over its pop box, its whole box
        (``HangingEntity.getPopBox``), each asking ``Level.hasEntities`` for
        another hanging entity whose box meets that one, facing its way, a
        painting counting any other painting besides (javap 26.3). The
        boxes here are the jar's own arithmetic, the oracle: a painting's,
        ``Painting.calculateBoundingBox``, for every variant from 1 to 16
        blocks a side (``PaintingVariant``'s codec) -- a sixteenth deep
        against the face it hangs on, its center moved half a block
        counterclockwise where its width is even and up where its height
        is; a frame's, ``ItemFrame.createBoundingBox``, three quarters of a
        block square, or a whole one round a map, which its pop box never
        is; and ``AABB.intersects``, one strict pair of comparisons an axis,
        so two boxes meet where they meet on every axis, and a variant's
        width moves its box across the face alone and its height up it
        alone. Every variant's box meets the frame's pop box, on each axis,
        exactly where the frame's own box, map or not, meets the
        painting's. For a painting facing the frame's way hung by every
        cell from 9 west to 9 east and from 9 under to 9 over the frame's
        own on its face -- each stored with its ``Pos`` outside the claim
        and within 16 blocks of that cell, where the game hangs it by its
        ``block_pos`` -- check 9 refuses exactly where some variant meets,
        7 west to 8 east and 8 under to 7 over, saying the game drops
        whichever asks first. One hung a block off the face meets neither
        way, and one facing another way is counted by neither side, and
        neither is refused. The refusal's words are this library's own,
        pinned."""
        painting = "minecraft:painting"
        placed = hung_frame().at(20, 63, 20)
        occupants, claim = placed.world_entities(), placed.claim()
        self.assertEqual(occupants[HUNG].facing, "north")
        steps = {"north": (0, 0, -1), "west": (-1, 0, 0), "up": (0, 1, 0)}

        def moved(point, side, distance):
            """``Vec3.relative``."""
            return tuple(p + s * distance
                         for p, s in zip(point, steps[side]))

        def box(center, size):
            """``AABB.ofSize``, as ``(low, high)``."""
            return (tuple(c - s / 2 for c, s in zip(center, size)),
                    tuple(c + s / 2 for c, s in zip(center, size)))

        def meets(a, b, axis):
            """``AABB.intersects``, its pair for one axis."""
            return a[0][axis] < b[1][axis] and a[1][axis] > b[0][axis]

        def painting_box(block, width, height):
            """``Painting.calculateBoundingBox`` facing north, whose
            counterclockwise side is west."""
            center = moved(tuple(c + 0.5 for c in block), "north", -0.46875)
            center = moved(center, "west", 0.5 if width % 2 == 0 else 0.0)
            center = moved(center, "up", 0.5 if height % 2 == 0 else 0.0)
            return box(center, (width, height, 0.0625))

        def frame_box(whole):
            """``ItemFrame.createBoundingBox`` facing north in the frame's
            cell, a whole block square where ``whole``."""
            center = moved(tuple(c + 0.5 for c in HUNG), "north", -0.46875)
            side = 1.0 if whole else 0.75
            return box(center, (side, side, 0.0625))

        def counts(asker, other, allow_same_type):
            """``HangingEntity.canCoexist``'s test of another entity, each
            ``(id, facing)``: of the asker's type, unless
            ``allow_same_type``, or facing its way."""
            return ((not allow_same_type and asker[0] == other[0])
                    or asker[1] == other[1])

        def found(block, facing):
            """What check 9 finds of a pool painting of the world's hung by
            ``block`` with the facing byte ``facing``."""
            stored = TagCompound({
                "id": TagString(painting),
                "Pos": TagList([TagDouble(24.5), TagDouble(64.5),
                                TagDouble(20.96875)], TAG_DOUBLE),
                "facing": TagByte(facing),
                "block_pos": TagIntArray(list(block)),
                "variant": TagString("minecraft:pool")})
            return _crowded(occupants, claim,
                            PlanView.of({}, entities=[stored]))

        pop, whole = frame_box(False), frame_box(True)
        offsets = range(-9, 10)
        across, rising = set(), set()
        for offset in offsets:
            for size in range(1, 17):
                run = painting_box((HUNG[0] + offset, HUNG[1], HUNG[2]),
                                   size, 1)
                rise = painting_box((HUNG[0], HUNG[1] + offset, HUNG[2]),
                                    1, size)
                for each, axis in ((run, 0), (rise, 1), (run, 2)):
                    self.assertEqual(meets(each, pop, axis),
                                     meets(whole, each, axis))
                self.assertTrue(meets(run, pop, 2))
                if meets(run, pop, 0):
                    across.add(-offset)
                if meets(rise, pop, 1):
                    rising.add(offset)
        self.assertEqual((min(across), max(across), len(across)), (-8, 7, 16))
        self.assertEqual((min(rising), max(rising), len(rising)),
                         (-8, 7, 16))
        drops = (f": {self.PAINTING_DROPS}, and nothing here removes an "
                 f"entity -- move it, or move the machine")
        refused = set()
        for west in offsets:
            for up in offsets:
                faults = found((HUNG[0] - west, HUNG[1] + up, HUNG[2]), 2)
                if faults:
                    refused.add((west, up))
                    self.assertEqual(len(faults), 1)
                    self.assertTrue(faults[0].endswith(drops), faults[0])
        self.assertEqual(refused, {(west, up) for west in across
                                   for up in rising})
        frame = ("minecraft:item_frame", "north")
        for faces, byte in (("north", 2), ("south", 0), ("west", 1),
                            ("east", 3)):
            other = (painting, faces)
            self.assertEqual(
                (counts(frame, other, True), counts(other, frame, False)),
                (faces == "north",) * 2)
            for west in range(-2, 3):
                for up in range(-2, 3):
                    if faces != "north":
                        self.assertEqual(found(
                            (HUNG[0] - west, HUNG[1] + up, HUNG[2]), byte),
                            [])
                        continue
                    for off in (-1, 1):
                        block = (HUNG[0] - west, HUNG[1] + up, HUNG[2] + off)
                        self.assertFalse(meets(painting_box(block, 16, 16),
                                               pop, 2))
                        self.assertFalse(meets(whole,
                                               painting_box(block, 16, 16),
                                               2))
                        self.assertEqual(found(block, byte), [])

    def bordered(self, size, **border):
        """``(directory, save, b)``: a fresh scene whose overworld holds
        the world border :func:`border_file` writes, ``size`` blocks across
        (centered at (20, 71) unless told), read back, and a Builder over
        it."""
        directory, _ = self.scene()
        border_file(directory, size=size, **border)
        save = MinecraftSave.load(directory)
        return directory, save, Builder(save)

    #: What check 9 says of the world border meeting the frame
    #: :func:`hung_frame` hangs in (20, 64, 20), after where the border
    #: stands or how it moves: this library's own words, pinned.
    BORDER = ("the machine's item frame hung in (20, 64, 20) lies within a "
              "block past it, where the game asks an entity of the border's "
              "collision (WorldBorder.isInsideCloseToBorder): the game drops "
              "an item frame that collision meets "
              "(HangingEntity.hasLevelCollision)")

    def test_a_frame_the_world_border_meets_is_refused(self):
        """``ItemFrame.survives`` asks first ``hasLevelCollision`` of the
        frame's pop box, which asks the world border's collision as well as
        a block's (``Level.noBorderCollision``), and the game drops a frame
        either meets (javap 26.3). The border's collision is everything
        past the whole blocks its walls stand in, each low wall floored and
        each high one ceiled (``StaticBorderExtent.updateBox``), and the
        game asks it of an entity whose position is within a block past the
        walls (``WorldBorder.isInsideCloseToBorder``: within the wider of
        the box's sides along x and z, or a block, whichever is more, and
        ``isWithinBounds`` takes a position exactly that far past a low
        wall). The frame hangs in (20, 64, 20), facing north against the
        stone at (20, 64, 21): its pop box runs from z 20.9375 to 21 and
        its position is z 20.96875 (``ItemFrame.createBoundingBox``). Under
        a border centered at (20, 71), a north wall at z 21, or at z
        21.96875 -- the frame's cell past the wall's whole block, and its
        position within a block past the wall, the second exactly a block
        -- refuses it; a wall at z 22, the position more than a block past,
        which the game never asks, writes it, and the machine's stone past
        the wall with it, since the border keeps no block out; so does a
        wall at z 20.96875, running through the frame's own block and its
        pop box, whose whole block holds the frame's cell, and an east wall
        at x 20.5 the same way, its block ceiled; and so does a border
        stored at rest at z 20 with another size as its target, which the
        game ignores at a lerp time of 0
        (``WorldBorder.applyInitialSettings``)."""
        hung = hung_frame()
        refused = ((100.0, "x -30 to 70 and z 21 to 121"),
                   (98.0625, "x -29.03125 to 69.03125 and z 21.96875 to "
                             "120.03125"))
        for size, walls in refused:
            with self.subTest(size=size):
                directory, save, b = self.bordered(size)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung.at(20, 63, 20), proof="static"),
                    f"machine 'hung' cannot be written: the world border "
                    f"stands at {walls}, and {self.BORDER} -- move the "
                    f"machine inside the border. Nothing was written")
        for size, border in ((98.0, {}), (100.0625, {}),
                             (100.0, {"center": (-29.5, 20.5)}),
                             (102.0, {"lerp_target": 98.0})):
            with self.subTest(size=size, **border):
                directory, save, b = self.bordered(size, **border)
                result = b.machine(hung.at(20, 63, 20), proof="static")
                self.assertEqual((result.written, result.entities), (1, 1))

    def test_the_border_stands_no_further_out_than_the_game_lets_it(self):
        """The game stands no wall of a border further from the origin than
        its absolute size, 29,999,984 (``StaticBorderExtent.updateBox``
        clamps each wall to ``WorldBorder.absoluteMaxSize``, which the game
        sets from ``MinecraftServer.getAbsoluteMaxWorldSize``; javap 26.3):
        under the default border, and under one of the default size
        centered at x 1000, whose east wall would stand 1000 further out
        but for that, an item frame hung in the first cell past x
        29,999,984, facing either way along x, lies within a block past the
        wall and is met, while one a cell further out is never asked. The
        judgment itself, with no world: :func:`_bordered` over a frame and
        a border."""
        default = WorldBorder()
        aside = WorldBorder(center_x=1000.0, size=WorldBorder.DEFAULT_SIZE)
        for border, walls in ((default, "x -29999984 to 29999984"),
                              (aside, "x -29998984 to 29999984")):
            for on in ("east", "west"):
                with self.subTest(walls=walls, on=on):
                    frame = Occupant.item_frame(on=on)
                    met = _bordered({(29_999_984, 64, 0): frame}, border)
                    self.assertEqual(len(met), 1, met)
                    self.assertTrue(met[0].startswith(
                        f"the world border stands at {walls} and z "
                        f"-29999984 to 29999984, and the machine's item "
                        f"frame hung in (29999984, 64, 0) lies within a "
                        f"block past it"), met)
                    self.assertEqual(
                        _bordered({(29_999_985, 64, 0): frame}, border), [])

    def test_a_border_moving_past_a_frame_is_refused(self):
        """A border stored moving -- a lerp time above 0 -- runs from its
        size to its target once the world loads
        (``WorldBorder.applyInitialSettings``, ``MovingBorderExtent``),
        while the game asks a frame whether it survives only now and again
        (``BlockAttachedEntity.tick``), so whether it asks while the border
        meets the frame is a matter of timing. One whose north wall moves
        from z 20 to z 22 -- at rest at either end it meets nothing -- or
        back from z 22 to z 20, passes the frame in (20, 64, 20) with its
        position within a block past the wall, and is refused, naming both
        ends; one moving from z 20 to z 20.5, never past the frame's cell,
        writes it."""
        hung = hung_frame()
        near = "x -31 to 71 and z 20 to 122"
        far = "x -29 to 69 and z 22 to 120"
        for size, target, start, end in ((102.0, 98.0, near, far),
                                         (98.0, 102.0, far, near)):
            with self.subTest(size=size, target=target):
                directory, save, b = self.bordered(
                    size, lerp_target=target, lerp_time=6000)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung.at(20, 63, 20), proof="static"),
                    f"machine 'hung' cannot be written: the world border "
                    f"moves from {start} to {end} once the world loads, and "
                    f"at some size on the way {self.BORDER} if it asks "
                    f"while the border passes, which nothing here can say "
                    f"-- move the machine clear of where the border moves. "
                    f"Nothing was written")
        directory, save, b = self.bordered(102.0, lerp_target=101.0,
                                           lerp_time=6000)
        self.assertEqual(b.machine(hung.at(20, 63, 20),
                                   proof="static").entities, 1)

    def test_a_border_figure_that_is_no_number_is_named(self):
        """A world border holding a figure the judgment needs that is no
        number -- its size, or, moving, the size it moves to -- stands its
        walls nowhere that can be said, so a machine with a frame is
        refused with an ``NBTError`` naming the figure, nothing written. A
        target the game ignores, at a lerp time of 0, is not asked; and a
        machine hanging no frame -- a hopper minecart standing alone --
        never reads the border."""
        hung = hung_frame()
        for figure, border in (("size", {"size": math.nan}),
                               ("lerp_target", {"size": 100.0,
                                                "lerp_target": math.nan,
                                                "lerp_time": 6000})):
            with self.subTest(figure):
                directory, save, b = self.bordered(**border)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung.at(20, 63, 20), proof="static"),
                    f"the world border of minecraft:overworld holds {figure} "
                    f"nan, which is no number, so where its walls stand -- "
                    f"and whether its collision meets an item frame of the "
                    f"machine -- cannot be said", kind=NBTError)
        directory, save, b = self.bordered(102.0, lerp_target=math.nan)
        self.assertEqual(b.machine(hung.at(20, 63, 20),
                                   proof="static").entities, 1)
        cart = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                        Part.cart((0, 0, 0), kind="hopper")], name="cart")
        directory, save, b = self.bordered(math.nan)
        self.assertEqual(b.machine(cart.at(20, 63, 20),
                                   proof="static").entities, 1)

    def test_a_border_center_the_game_does_not_read_is_named(self):
        """The game reads a world border's center only from -29,999,984 to
        29,999,984, both ends taken: ``WorldBorder.Settings.CODEC`` reads
        ``center_x`` and ``center_z`` through ``Codec.doubleRange``, whose
        ``checkRange`` compares by ``Comparable.compareTo``, so it refuses a
        center past either end, an infinite one among them -- and the file
        with it, standing its default border in that file's place (javap
        26.3). A machine with a frame under such a border is refused with
        an ``NBTError`` naming the figure, nothing written: a center 16
        blocks past an end, each way along each axis, one at minus
        infinity, and one at infinity on both axes beside an infinite size
        and target -- whose walls would otherwise stand at NaN, which no
        whole block holds -- the figure the codec reads first named. A
        center at either end itself is read, and the frame, near 30 million
        blocks outside the border, is never asked
        (``WorldBorder.isInsideCloseToBorder``), so it is written. The
        words are this library's own, pinned."""
        hung = hung_frame()
        far = 30_000_000.0
        for figure, center, size, moving, value in (
                ("center_x", (far, 71.0), 100.0, {}, "30000000.0"),
                ("center_x", (-far, 71.0), 100.0, {}, "-30000000.0"),
                ("center_z", (20.0, far), 100.0, {}, "30000000.0"),
                ("center_z", (20.0, -far), 100.0, {}, "-30000000.0"),
                ("center_z", (20.0, -math.inf), 100.0, {}, "-inf"),
                ("center_x", (math.inf, math.inf), math.inf,
                 {"lerp_target": math.inf, "lerp_time": 6000}, "inf")):
            with self.subTest(center=center, size=size):
                directory, save, b = self.bordered(size, center=center,
                                                   **moving)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(hung.at(20, 63, 20), proof="static"),
                    f"the world border of minecraft:overworld holds {figure} "
                    f"{value}, which the game's own reading refuses -- it "
                    f"reads a center only from -29999984 to 29999984 "
                    f"(WorldBorder.Settings.CODEC) -- so the game does not "
                    f"stand this border, and whether a border's collision "
                    f"meets an item frame of the machine cannot be said "
                    f"from it", kind=NBTError)
        for center in ((29_999_984.0, 71.0), (-29_999_984.0, 71.0),
                       (20.0, 29_999_984.0), (20.0, -29_999_984.0)):
            with self.subTest(center=center):
                directory, save, b = self.bordered(100.0, center=center)
                self.assertEqual(b.machine(hung.at(20, 63, 20),
                                           proof="static").entities, 1)

    def test_water_or_lava_in_an_entitys_cell_is_refused_however_asked(self):
        """Water or lava standing in the cart's cell is refused whatever
        ``dig=`` and ``overwrite=`` say, as it is in every other cell of
        the machine: no machine is written into either."""
        for found, why in (
                ("minecraft:water", "a machine is not written into water: "
                                    "drain it first with grade(drain=True)"),
                ("minecraft:lava", "a machine is not written into lava")):
            with self.subTest(found=found):
                directory, save, b = self.session()
                self.assertTrue(save.set_block(*CART, found))
                state = PlanView.over(save).state(CART)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(frame_and_cart().at(*FRAMED_AT),
                                      proof="static", dig=True,
                                      overwrite=True),
                    f"machine 'frame and cart' cannot be written: {CART} "
                    f"holds {state}, and {why}. Nothing was written")

    def test_an_entity_beside_one_standing_already_is_refused(self):
        """The frame and the cart written, saved and read back, then an
        item dropped into the frame's cell: written again, the frame
        standing as the rule stands it is left, and the item beside it
        refused, naming what the machine puts in that cell -- nothing here
        removes an entity."""
        directory, save, b = self.session()
        placed = frame_and_cart().at(*FRAMED_AT)
        b.machine(placed, proof="static")
        save = self.reloaded(directory, save)
        self.assertTrue(save.spawn_entity("minecraft:item", 14.5, 64.25,
                                          4.5))
        b = Builder(save)
        caught = self.assertRefused(
            b, directory, save, lambda: b.machine(placed, proof="static"),
            "machine 'frame and cart' cannot be written: a minecraft:item "
            "stands at (14.5, 64.25, 4.5), " + self.STRANGER.format(
                ", where the machine puts its item frame hung on the block "
                "to its south, holding 1 iron_ingot, turned 3")
            + ". Nothing was written")
        self.assertEqual(len(caught.faults), 1)


class ItemReachTests(ContentsCase):
    """The surroundings rule's fifth clause: no container of the world's
    where a machine hopper takes items from or a machine hopper, dropper or
    dispenser puts them; no entity it does not own within a block of
    either, or of the cell under a machine container -- a container entity
    found inside any block, and only an item lying over a block hopper
    under a full block hidden from it; and no world block a machine
    comparator reads by what it holds, nor a world item frame -- each
    refused, and each one block further off written. What stands where an
    item port meets the world is named, never a fault."""

    def refused(self, circuit, at, setup, *pieces, proof="static"):
        directory, save, b = self.session()
        setup(save)
        return self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(*at), proof=proof), *pieces)

    def written(self, circuit, at, setup, *, proof="static"):
        directory, save, b = self.session()
        setup(save)
        return b.machine(circuit.at(*at), proof=proof)

    def test_a_world_chest_over_a_machine_hopper(self):
        """A chest over the line's second hopper is taken from; two above
        it, it is not."""
        self.refused(
            line(), LINE_AT, lambda save: save.set_block(11, 65, 10, CHEST),
            f"first: {CHEST} at (11, 65, 10) is a container the machine does "
            f"not own, and the hopper at (11, 64, 10) takes items from it: a "
            f"machine moves no item it does not own")
        result = self.written(line(), LINE_AT,
                              lambda save: save.set_block(11, 66, 10, CHEST))
        self.assertEqual(result.block_entities, 4)

    def test_what_the_world_feeds_an_item_port_is_named(self):
        """A chest over the line's first hopper, where its ``item_in`` port
        meets the world: the world feeding the port, named and never a
        fault -- written where the game has run the layout, and refused
        below it, as every entry not judged is."""
        circuit = line(port=True)
        chest = lambda save: save.set_block(10, 65, 10, CHEST)  # noqa: E731
        named = "(10, 65, 10): what the world feeds port 'in'"
        self.refused(circuit, LINE_AT, chest,
                     f"not judged, and the game has not run this layout: "
                     f"{named}")
        self.verdicts.update(passes(circuit))
        result = self.written(circuit, LINE_AT, chest, proof="model")
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.unjudged.count(named), 1)
        self.assertNotIn("joins", " ".join(result.unjudged))

    def test_what_an_item_out_port_feeds_the_world_is_named(self):
        """Three hoppers carrying east on a stone casing, an items net from
        the first to the last, and a chest of the world's east of the last,
        which pushes the net's items into it: where an ``item_out`` port on
        that hopper's east face meets the world, the port feeding the world
        is named and never a fault -- neither the surroundings rule's nor
        the net's, whose hopper pushing its items out of the machine there
        is the port's -- written where the game has run the layout, and
        refused below it, as every entry not judged is, with no finding of
        the net among the faults. With no port there, the same push is a
        fault of both: the chest a container the machine does not own, and
        the net's items escaping into it."""
        def outlet(port: bool) -> Circuit:
            parts = [Part.block((a, -1, 0), STONE, casing=True)
                     for a in range(3)]
            parts += [Part.hopper((a, 0, 0), into="east") for a in range(3)]
            return Circuit(
                parts, name="outlet",
                nets=[Net("items", ((0, 0, 0),), ((2, 0, 0),), kind="items")],
                ports=([Port("out", (2, 0, 0), "east", "item_out")] if port
                       else []))

        chest = lambda save: save.set_block(13, 64, 10, CHEST)  # noqa: E731
        named = "(13, 64, 10): what port 'out' feeds the world"
        circuit = outlet(True)
        refused = self.refused(circuit, LINE_AT, chest,
                               f"not judged, and the game has not run this "
                               f"layout: {named}")
        self.assertFalse(any(isinstance(fault, Finding)
                             for fault in refused.faults), refused.faults)
        self.verdicts.update(passes(circuit))
        result = self.written(circuit, LINE_AT, chest, proof="model")
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.unjudged.count(named), 1)
        self.assertNotIn("escapes", " ".join(result.unjudged))
        refused = self.refused(outlet(False), LINE_AT, chest)
        self.assertEqual(refused.faults[0], (
            f"{CHEST} at (13, 64, 10) is a container the machine does not "
            f"own, and the hopper at (12, 64, 10) puts items into it: a "
            f"machine moves no item it does not own"))
        self.assertEqual(
            [(fault.kind, fault.net, fault.cell) for fault in refused.faults
             if isinstance(fault, Finding)],
            [("escapes", "items", (12, 64, 10))])

    def test_a_world_chest_a_machine_hopper_faces(self):
        """A chest a lone hopper puts items into; one block further, none."""
        hopper = one(Part.hopper((0, 0, 0), into="east"), name="pusher")
        self.refused(
            hopper, (10, 63, 20),
            lambda save: save.set_block(11, 64, 20, CHEST),
            f"{CHEST} at (11, 64, 20) is a container the machine does not "
            f"own, and the hopper at (10, 64, 20) puts items into it")
        self.written(hopper, (10, 63, 20),
                     lambda save: save.set_block(12, 64, 20, CHEST))

    def test_a_world_decorated_pot_a_machine_hopper_faces(self):
        """A decorated pot a lone hopper puts items into is a container the
        machine does not own, though its block entity has one slot alone
        (``block_facts.block_entity_of``): a hopper finds the container in
        any block whose block entity is one
        (``HopperBlockEntity.getBlockContainer``), and the pot's is a
        ``ContainerSingleItem`` (javap 26.3). Refused, the pot its one
        fault; one block further, written."""
        self.assertEqual(block_entity_of("minecraft:decorated_pot"),
                         ("minecraft:decorated_pot", 1))
        hopper = one(Part.hopper((0, 0, 0), into="east"), name="pusher")
        refused = self.refused(
            hopper, (10, 63, 20),
            lambda save: self.assertTrue(save.set_block(11, 64, 20, POT)))
        self.assertEqual(refused.faults, [
            f"{POT} at (11, 64, 20) is a container the machine does not "
            f"own, and the hopper at (10, 64, 20) puts items into it: a "
            f"machine moves no item it does not own"])
        self.written(
            hopper, (10, 63, 20),
            lambda save: self.assertTrue(save.set_block(12, 64, 20, POT)))

    def test_a_world_barrel_behind_a_machine_comparator(self):
        """A barrel in the cell a comparator reads; two behind it, over air,
        it is not read. The comparator drives no declared net, so the game's
        verdict is patched in."""
        circuit = one(Part.comparator((0, 0, 0), toward="east"),
                      name="reader")
        self.verdicts.update(passes(circuit))
        self.refused(
            circuit, (10, 63, 30),
            lambda save: save.set_block(9, 64, 30, BARREL),
            f"{BARREL} at (9, 64, 30) gives a signal by what it holds, and "
            f"the comparator at (10, 64, 30) reads it: a machine reads no "
            f"contents of the world's", proof="model")
        result = self.written(circuit, (10, 63, 30),
                              lambda save: save.set_block(8, 64, 30, BARREL),
                              proof="model")
        self.assertEqual(result.proof.level, "run")

    def test_a_world_frame_two_behind_a_comparator_through_stone(self):
        """An item frame hanging on the machine's stone, facing the way the
        comparator reads, two behind it; one block further, it is not
        read."""
        circuit = Circuit([Part.block((a, -1, 0), STONE, casing=True)
                           for a in range(2)]
                          + [Part.block((0, 0, 0), STONE),
                             Part.comparator((1, 0, 0), toward="east")],
                          name="frame reader")
        self.verdicts.update(passes(circuit))

        def frame_at(x: float):
            return lambda save: self.assertTrue(save.spawn_entity(
                "minecraft:item_frame", x, 64.5, 36.5,
                extra={"Facing": TagByte(4)}))

        self.refused(
            circuit, (20, 63, 36), frame_at(19.96875),
            "a minecraft:item_frame at (19.9688, 64.5, 36.5) hangs in (19, "
            "64, 36) facing west, and the comparator at (21, 64, 36) reads "
            "it: a machine reads no contents of the world's", proof="model")
        result = self.written(circuit, (20, 63, 36), frame_at(18.96875),
                              proof="model")
        self.assertEqual(result.proof.level, "run")

    def test_an_entity_where_a_machines_items_go(self):
        """An item lying over the line, where its hoppers take items from,
        and a hopper minecart standing within a block of the cell under a
        machine chest, which a cart there would take items out of: each
        refused; the cart one block further off, written."""
        self.refused(
            line(), LINE_AT,
            lambda save: save.spawn_entity("minecraft:item", 11.5, 65.0, 10.5),
            "first: a minecraft:item at (11.5, 65, 10.5), which the machine "
            "does not own, stands within a block of (10, 65, 10), where the "
            "hopper at (10, 64, 10) takes items from: a machine moves no item "
            "it does not own")
        chest = one(Part.chest((0, 0, 0), front="north"), name="chest")
        self.refused(
            chest, (10, 63, 40),
            lambda save: save.spawn_entity("minecraft:hopper_minecart",
                                           11.5, 64.0, 40.5),
            "a minecraft:hopper_minecart at (11.5, 64, 40.5), which the "
            "machine does not own, stands within a block of (10, 63, 40), "
            "under the machine's chest at (10, 64, 40), where a hopper "
            "minecart would take items out of it: a machine moves no item it "
            "does not own")
        self.written(chest, (10, 63, 40), lambda save: save.spawn_entity(
            "minecraft:hopper_minecart", 12.5, 64.0, 40.5))

    def test_a_container_entity_inside_a_full_block_is_found(self):
        """A chest minecart standing inside stone over a lone hopper, and
        over a dropper firing up: each refused, since a hopper finds the
        container it takes from, and a hopper or a dropper the one it puts
        into, before any block there is asked
        (``HopperBlockEntity.getSourceContainer`` and ``getContainerAt``,
        javap 26.3). An item lying in that stone is hidden from the hopper
        alone -- a block hopper under a full block takes up no item
        (``suckInItems``) -- so the hopper is written over it, while over
        the dropper it is refused, as every entity where a machine puts
        items is; and so is one in stone a hopper puts into, stone over
        that hopper hiding it from its pull."""
        hopper = one(Part.hopper((0, 0, 0), into="down"), name="lone")
        dropper = one(Part.dropper((0, 0, 0), firing="up"), name="dropper")
        pusher = one(Part.hopper((0, 0, 0), into="east"), name="pusher")

        def inside(kind):
            def setup(save):
                self.assertTrue(save.set_block(10, 65, 20, STONE))
                self.assertTrue(save.spawn_entity(kind, 10.5, 65.0, 20.5))
            return setup

        cart = ("a minecraft:chest_minecart at (10.5, 65, 20.5), which the "
                "machine does not own, stands within a block of (10, 65, "
                "20), where the {} at (10, 64, 20) {}: a machine moves no "
                "item it does not own")
        self.refused(hopper, (10, 63, 20), inside("minecraft:chest_minecart"),
                     cart.format("hopper", "takes items from"))
        self.refused(dropper, (10, 63, 20),
                     inside("minecraft:chest_minecart"),
                     cart.format("dropper", "puts items into"))
        result = self.written(hopper, (10, 63, 20), inside("minecraft:item"))
        self.assertEqual(result.block_entities, 1)
        self.refused(dropper, (10, 63, 20), inside("minecraft:item"),
                     "a minecraft:item at (10.5, 65, 20.5), which the machine "
                     "does not own, stands within a block of (10, 65, 20), "
                     "where the dropper at (10, 64, 20) puts items into")

        def ahead(save):
            for cell in ((10, 65, 20), (11, 64, 20)):
                self.assertTrue(save.set_block(*cell, STONE))
            self.assertTrue(save.spawn_entity("minecraft:item", 11.5, 64.0,
                                              20.5))

        refused = self.refused(pusher, (10, 63, 20), ahead)
        self.assertIn(
            "a minecraft:item at (11.5, 64, 20.5), which the machine does not "
            "own, stands within a block of (11, 64, 20), where the hopper at "
            "(10, 64, 20) puts items into: a machine moves no item it does "
            "not own", refused.faults)
        self.assertFalse(any("takes items from" in fault
                             for fault in refused.faults), refused.faults)

    def test_a_hopper_minecart_takes_up_an_item_inside_a_full_block(self):
        """A machine's hopper minecart stands off the grid
        (``MinecartHopper.isGridAligned`` is false, javap 26.3), so a full
        block over it hides no item from it: an item lying in stone over
        the cart is a fault of the surroundings rule, and the writer
        refuses the cart there -- laid as it will be stored, the cart the
        machine's own and the item not -- and writes it with the item one
        block further off."""
        circuit = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                           Part.cart((0, 0, 0), kind="hopper")], name="cart")

        def lying(x: float):
            def setup(save):
                self.assertTrue(save.set_block(10, 65, 20, STONE))
                self.assertTrue(save.spawn_entity("minecraft:item", x, 65.0,
                                                  20.5))
            return setup

        refused = self.refused(
            circuit, (10, 63, 20), lying(10.5),
            "machine 'cart' would stand where a thing beside it is not its "
            "own to change, first: a minecraft:item at (10.5, 65, 20.5), "
            "which the machine does not own, stands within a block of (10, "
            "65, 20), where the hopper minecart at (10, 64, 20) takes items "
            "from: a machine moves no item it does not own")
        self.assertEqual(len(refused.faults), 1)
        result = self.written(circuit, (10, 63, 20), lying(12.5))
        self.assertEqual(result.entities, 1)

    def test_a_world_barrel_two_behind_a_comparator_through_stone(self):
        """A barrel two behind a comparator, through the machine's own
        stone, which a comparator reads through
        (``ComparatorBlock.getInputSignal``, javap 26.3): refused; one block
        further off it is not read, and the machine is written."""
        circuit = Circuit([Part.block((a, -1, 0), STONE, casing=True)
                           for a in range(2)]
                          + [Part.block((0, 0, 0), STONE),
                             Part.comparator((1, 0, 0), toward="east")],
                          name="barrel reader")
        self.verdicts.update(passes(circuit))
        self.refused(
            circuit, (20, 63, 36),
            lambda save: save.set_block(19, 64, 36, BARREL),
            f"{BARREL} at (19, 64, 36) gives a signal by what it holds, and "
            f"the comparator at (21, 64, 36) reads it: a machine reads no "
            f"contents of the world's", proof="model")
        result = self.written(circuit, (20, 63, 36),
                              lambda save: save.set_block(18, 64, 36, BARREL),
                              proof="model")
        self.assertEqual(result.proof.level, "run")


class VerifyContentsTests(ContentsCase):
    """``verify`` over the block entities and the entities the writer
    wrote: nothing to say in either mode; what a hopper, a frame or a cart
    holds named at rest alone, since play moves items -- read at the
    DataVersion of what stores it, so an entity stored where no case reads
    it, or where no DataVersion is recorded, is named -- and so is an
    entity the rule does not hold, whether or not the rule holds any; a
    block entity gone, a frame facing another way, hung by its
    ``block_pos`` in another cell or not alone in its own, and a block
    standing in an entity's cell named in both; and every row in one total
    order."""

    def test_nothing_to_say_after_the_write_in_every_frame(self):
        """The line written in all eight frames, each at a site of its own,
        read back from disk: nothing to say at rest or at work."""
        directory, save, b = self.session()
        placed = [line().turned(Frame((8 + 12 * (i % 3), 63,
                                       8 + 12 * (i // 3)),
                                      facing, mirrored=mirrored))
                  for i, (facing, mirrored) in enumerate(FRAMES)]
        for each in placed:
            b.machine(each, proof="static")
        save = self.reloaded(directory, save)
        for each in placed:
            with self.subTest(frame=each.frame):
                self.assertEqual(each.verify(save), [])
                self.assertEqual(each.verify(save, at_rest=True), [])

    def test_contents_changed_at_rest_and_a_block_entity_gone(self):
        """A hopper's stored stack changed: named at rest, in the words of
        what it holds against the rule's, and not at work; its block entity
        taken out of the chunk: named in both."""
        directory, save, b = self.session()
        placed = line().at(*LINE_AT)
        b.machine(placed, proof="static")
        save = self.reloaded(directory, save)
        tiles = tiles_of(save, (0, 0))
        tile = next(entry for entry in tiles
                    if int(entry["x"]) == 11 and int(entry["z"]) == 10)
        tile["Items"] = TagList([TagCompound({
            "Slot": TagByte(0), "count": TagInt(1),
            "id": TagString("minecraft:iron_ingot")})],
            element_type=TAG_COMPOUND)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "(11, 64, 10): its minecraft:hopper holds 1 iron_ingot in slot 0, "
            "cooldown 0, where the rule has empty, cooldown 0"])
        tiles.remove(tile)
        hopper = placed.world_cells()[(11, 64, 10)]
        gone = (f"(11, 64, 10): {hopper} holds no minecraft:hopper block "
                f"entity, which its rule keeps there")
        self.assertEqual(placed.verify(save), [gone])
        self.assertEqual(placed.verify(save, at_rest=True), [gone])

    def written(self, placed):
        """``(directory, save)``: ``placed`` written in a fresh scene, saved
        and read back from disk."""
        directory, save, b = self.session()
        b.machine(placed, proof="static")
        return directory, self.reloaded(directory, save)

    def test_a_frame_and_a_cart_say_nothing_in_every_frame(self):
        """The frame and the cart written in all eight frames, each at a
        site of its own, read back from disk: nothing to say at rest or at
        work -- each frame hung on the side its frame turns the rule's to,
        and each entity read as the game reads it."""
        directory, save, b = self.session()
        placed = [frame_and_cart().turned(Frame((8 + 12 * (i % 3), 63,
                                                 8 + 12 * (i // 3)),
                                                facing, mirrored=mirrored))
                  for i, (facing, mirrored) in enumerate(FRAMES)]
        for each in placed:
            self.assertEqual(b.machine(each, proof="static").entities, 2)
        save = self.reloaded(directory, save)
        for each in placed:
            with self.subTest(frame=each.frame):
                self.assertEqual(each.verify(save), [])
                self.assertEqual(each.verify(save, at_rest=True), [])

    def test_a_frame_turned_in_storage_is_named_in_both_modes(self):
        """The frame's stored facing changed from north to west: named at
        rest and at work, where the rule has it face north."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        stored_entity(save, FRAME)["Facing"] = TagByte(4)
        said = [f"{FRAME}: the minecraft:item_frame there faces west, where "
                f"the rule has it face north"]
        self.assertEqual(placed.verify(save), said)
        self.assertEqual(placed.verify(save, at_rest=True), said)

    def test_what_an_entity_holds_is_named_at_rest_alone(self):
        """The frame's item turned 5 where the rule turns it 3, and the
        cart's ingots taken down to 3: each named at rest, as what stands
        there against the rule's, and neither at work, where play moves
        what an entity holds. A cart moved within its cell, its motion and
        its footing changed, is play the game rewrites, and nothing to say
        in either mode."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        cart = stored_entity(save, CART)
        cart["Pos"] = TagList([TagDouble(16.75), TagDouble(64.0),
                               TagDouble(4.25)], element_type=TAG_DOUBLE)
        cart["Motion"] = TagList([TagDouble(0.25), TagDouble(-0.0),
                                  TagDouble(0.0)], element_type=TAG_DOUBLE)
        cart["OnGround"] = TagByte(0)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [])
        stored_entity(save, FRAME)["ItemRotation"] = TagByte(5)
        cart["Items"][0]["count"] = TagInt(3)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"{FRAME}: the minecraft:item_frame there is an item frame hung "
            f"on the block to its south, holding 1 iron_ingot, turned 5, "
            f"where the rule has an item frame hung on the block to its "
            f"south, holding 1 iron_ingot, turned 3",
            f"{CART}: the minecraft:hopper_minecart there is a hopper "
            f"minecart, holding 3 iron_ingot in slot 0, where the rule has a "
            f"hopper minecart, holding 64 iron_ingot in slot 0"])

    def test_an_entity_dropped_into_the_claim_is_named_at_rest_alone(self):
        """An item dropped into the cart's cell is an entity the rule does
        not hold: named at rest, by where it stands, and not at work, where
        items come and go."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        self.assertTrue(save.spawn_entity("minecraft:item", 16.5, 64.25, 4.5))
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "(16.5, 64.25, 4.5): a minecraft:item stands in the machine's "
            "claim, which its rule does not hold"])

    def test_a_second_frame_in_the_frames_cell_is_named_in_both_modes(self):
        """A second item frame stored in the frame's cell, facing its way
        and hung there by its ``block_pos`` as the rule hangs its own:
        named at rest and at work, by how many stand there, since a
        comparator reads a frame only where it finds it alone
        (``ComparatorBlock.getItemFrame``, javap 26.3). The words are this
        library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        self.assertTrue(save.spawn_entity(
            "minecraft:item_frame", 14.5, 64.5, 4.96875,
            extra={"Facing": TagByte(2),
                   "block_pos": TagIntArray(list(FRAME))}))
        said = [f"{FRAME}: 2 minecraft:item_frame stand there, where the rule "
                "has one"]
        self.assertEqual(placed.verify(save), said)
        self.assertEqual(placed.verify(save, at_rest=True), said)

    def test_a_frame_hung_by_its_block_pos_in_another_cell_is_named(self):
        """The frame's stored ``block_pos`` changed to name the cell east of
        its own, its ``Pos`` left where it was: named at rest and at work,
        by the cell it names, since the game hangs a frame by a
        ``block_pos`` within 16 blocks of it, whatever its ``Pos``
        (``BlockAttachedEntity.readAdditionalSaveData``, javap 26.3). The
        words are this library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        stored_entity(save, FRAME)["block_pos"] = TagIntArray([15, 64, 4])
        said = [f"{FRAME}: the minecraft:item_frame there hangs in (15, 64, "
                f"4), where the rule hangs it in {FRAME}"]
        self.assertEqual(placed.verify(save), said)
        self.assertEqual(placed.verify(save, at_rest=True), said)

    def test_a_block_in_the_carts_cell_is_named_in_both_modes(self):
        """Stone set in the cart's cell, the cart still standing there as
        written: the block named at rest and at work, by what the rule
        stands in that cell, and the cart, as it stands, nothing. The words
        are this library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        self.assertTrue(save.set_block(*CART, STONE))
        said = [f"{CART}: holds {STONE}, where the rule's hopper minecart "
                "stands"]
        self.assertEqual(placed.verify(save), said)
        self.assertEqual(placed.verify(save, at_rest=True), said)

    def test_every_row_comes_in_one_total_order(self):
        """A casing cell turned to gold, stone in the cart's cell with the
        cart still standing, the frame turned west and an item dropped into
        the cart's cell, read at rest with the signals: the rows come in
        their one total order -- the machine's cells, the blocks in its
        entities' cells, its entities standing in theirs, the entities its
        rule does not hold, then the signal check's faults -- so the stone
        in the cart's cell, at x 16, comes before the frame's facing, at x
        14. The item is named twice: as an entity in the claim the rule
        does not hold, and, lying within a block of the cell over the cart,
        which a hopper minecart takes items from, as a fault of the
        surroundings rule. The words are this library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        self.assertTrue(save.set_block(14, 63, 4, GOLD))
        self.assertTrue(save.set_block(*CART, STONE))
        stored_entity(save, FRAME)["Facing"] = TagByte(4)
        self.assertTrue(save.spawn_entity("minecraft:item", 16.5, 64.25, 4.5))
        self.assertEqual(placed.verify(save, at_rest=True, signals=True), [
            f"(14, 63, 4): holds {GOLD}, where the rule has {STONE}",
            f"{CART}: holds {STONE}, where the rule's hopper minecart stands",
            f"{FRAME}: the minecraft:item_frame there faces west, where the "
            "rule has it face north",
            "(16.5, 64.25, 4.5): a minecraft:item stands in the machine's "
            "claim, which its rule does not hold",
            "a minecraft:item at (16.5, 64.25, 4.5), which the machine does "
            "not own, stands within a block of (16, 65, 4), where the hopper "
            f"minecart at {CART} takes items from: a machine moves no item it "
            "does not own"])

    def test_an_entity_in_a_claim_whose_rule_holds_none_is_named(self):
        """The line holds no entity of its own: an item dropped into one of
        its hoppers' cells is an entity its rule does not hold, named at
        rest by where it stands, and not at work, where items come and
        go."""
        placed = line().at(*LINE_AT)
        directory, save = self.written(placed)
        self.assertTrue(save.spawn_entity("minecraft:item", 11.5, 64.25,
                                          10.5))
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "(11.5, 64.25, 10.5): a minecraft:item stands in the machine's "
            "claim, which its rule does not hold"])

    def test_an_entity_stored_at_another_version_or_none_is_named(self):
        """The cart's entity chunk restamped 26.2, where no entity was read
        from the game: at rest the cart reads back raw, as stored, and is
        named so against the rule's; that entity chunk's DataVersion taken
        out: named as stored where none is recorded. At work what an entity
        holds is not compared, so neither is named. The words are this
        library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        directory, save = self.written(placed)
        save.dimension().entity_chunk(1, 0).data["DataVersion"] = TagInt(4903)
        save = self.reloaded(directory, save)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"{CART}: the minecraft:hopper_minecart there is a "
            f"minecraft:hopper_minecart as stored at DataVersion 4903, which "
            f"no case here reads, where the rule has a hopper minecart, "
            f"holding 64 iron_ingot in slot 0"])
        del save.dimension().entity_chunk(1, 0).data["DataVersion"]
        save = self.reloaded(directory, save)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"{CART}: the minecraft:hopper_minecart there is stored where no "
            f"DataVersion is recorded, so what it holds is not read"])

    def test_an_entity_is_read_at_the_version_of_what_stores_it(self):
        """What an entity in a cell is read at: the DataVersion its entity
        chunk records; where there is none, a terrain chunk saved before
        entities had files of their own (DataVersion 2681, 20w45a) keeps
        them in its own ``Level``, and is read at its own version; and
        otherwise ``level.dat``'s, at which a paste makes a new entity
        chunk. An entity chunk that cannot be read, and a terrain chunk
        that cannot be read where there is no entity chunk, raise their
        ``NBTError`` rather than read the entity at ``level.dat``'s
        version, which nothing recorded for it. Over a stand-in save, since
        no chunk a scene writes is one a 1.16 game saved."""
        level = TagCompound({"Data": TagCompound({
            "DataVersion": TagInt(5023)})})
        unreadable = object()
        broken = NBTError("chunk (0, 0) exists but could not be decoded: "
                          "ValueError: the bytes end early")

        def save_of(terrain, stored):
            class Stored:
                data = None if stored is unreadable else stored
                parse_error = "ValueError: the bytes end early"

            class Terrain:
                data_version = terrain

            class Dimension:
                def entity_chunk(self, x, z):
                    return None if stored is None else Stored()

                def blocks(self, x, z):
                    if terrain is broken:
                        raise broken
                    return Terrain()

            class Save:
                def __init__(self):
                    self.level = type("Level", (), {"root": level})()

                def dimension(self, name=None):
                    return Dimension()

            return Save()

        for terrain, stored, version in (
                (2586, None, 2586),
                (2680, None, 2680),
                (2681, None, 5023),
                (5023, None, 5023),
                (2586, TagCompound({"DataVersion": TagInt(4903)}), 4903),
                (5023, TagCompound({}), None),
                (broken, TagCompound({"DataVersion": TagInt(5023)}), 5023)):
            with self.subTest(terrain=terrain, stored=stored):
                self.assertEqual(_entity_version(save_of(terrain, stored),
                                                 None, (3, 64, 3)), version)
        for terrain, stored, said in (
                (broken, None, str(broken)),
                (5023, unreadable, "entity storage for chunk (0, 0) exists "
                                   "but cannot be read: ValueError: the "
                                   "bytes end early")):
            with self.subTest(terrain=terrain, stored=stored):
                with self.assertRaises(NBTError) as caught:
                    _entity_version(save_of(terrain, stored), None,
                                    (3, 64, 3))
                self.assertEqual(str(caught.exception), said)


class FinishContentsTests(ContentsCase):
    """``finish()`` with block entities and entities: its passes change no
    machine cell, no block entity and no entity it wrote, and a later write
    over one is listed -- a block taken, a block entity gone or of another
    type, other contents than the machine wrote, an entity gone or come, a
    block in an entity's cell -- and so is whatever would now make the game
    drop a frame of it: a block rising into the frame's cell, as it stands
    after the connect pass, a painting meeting it, the game dropping
    whichever fails first, or the world border's collision."""

    def test_finish_changes_no_machine_cell_or_block_entity(self):
        directory, save, b = self.session()
        placed = containers().at(*LINE_AT)
        self.verdicts.update(passes(containers()))
        b.machine(placed)
        cells = placed.world_cells()
        before = ({cell: save.get_block(*cell) for cell in cells},
                  {cell: stored(save, cell) for cell in cells})
        report = b.finish()
        self.assertEqual((report.machines, report.machines_checked), ([], 1))
        self.assertEqual(({cell: save.get_block(*cell) for cell in cells},
                          {cell: stored(save, cell) for cell in cells}),
                         before)

    def test_a_later_write_over_a_hopper_is_listed(self):
        """Stone set over a hopper of the line, and a bare hopper stamped
        over another -- which takes its block entity with it: ``finish()``
        lists both, the second by the block entity it lost, before what
        the broken line no longer carries."""
        directory, save, b = self.session()
        placed = line().at(*LINE_AT)
        b.machine(placed, proof="static")
        cells = placed.world_cells()
        b.set(10, 64, 10, STONE)
        bare = Schematic.new(1, 1, 1, 5141)
        bare.set_block(0, 0, 0, cells[(11, 64, 10)])
        b.stamp(bare, (11, 64, 10))
        report = b.finish()
        self.assertEqual(report.machines[:2], [
            f"machine 'run': (10, 64, 10) holds {STONE}, where the machine "
            f"has {cells[(10, 64, 10)]}",
            f"machine 'run': (11, 64, 10): {cells[(11, 64, 10)]} holds no "
            f"minecraft:hopper block entity, which the machine keeps there"])
        self.assertTrue(all("(11, 64, 10)" not in fault
                            for fault in report.machines[2:]))

    def test_a_later_write_of_other_contents_or_another_type_is_listed(self):
        """A hopper of the line stamped over with a hopper holding an iron
        ingot, and another stamped over with a chest's block entity under
        its hopper: ``finish()`` lists the first by what it holds against
        what the machine wrote -- each read at its chunk's DataVersion --
        and the second as holding no hopper's block entity, which a block
        entity of another type is not. The words are this library's own,
        pinned."""
        directory, save, b = self.session()
        placed = line().at(*LINE_AT)
        b.machine(placed, proof="static")
        cells = placed.world_cells()
        for cell, contents in (((11, 64, 10), Contents.hopper(
                [Stack("minecraft:iron_ingot")], cooldown=0)),
                               ((12, 64, 10), Contents.chest())):
            made = Schematic.new(1, 1, 1, 5141)
            made.set_block(0, 0, 0, cells[cell])
            made.set_block_entity(0, 0, 0, contents.nbt(5141))
            b.stamp(made, cell)
        report = b.finish()
        self.assertIn("machine 'run': (11, 64, 10): its minecraft:hopper "
                      "holds 1 iron_ingot in slot 0, cooldown 0, where the "
                      "machine has empty, cooldown 0", report.machines)
        self.assertIn(f"machine 'run': (12, 64, 10): {cells[(12, 64, 10)]} "
                      f"holds no minecraft:hopper block entity, which the "
                      f"machine keeps there", report.machines)

    def test_finish_changes_no_entity_it_wrote(self):
        """The frame and the cart written beside the line of hoppers:
        ``finish()`` finds nothing, and leaves every machine cell, every
        block entity and every entity -- its identity and all -- as the
        write left them."""
        directory, save, b = self.session()
        framed = frame_and_cart().at(*FRAMED_AT)
        run = line().at(*LINE_AT)
        b.machine(framed, proof="static")
        b.machine(run, proof="static")
        cells = [*framed.world_cells(), *run.world_cells()]

        def standing():
            return ({cell: save.get_block(*cell) for cell in cells},
                    {cell: stored(save, cell) for cell in cells},
                    {cell: to_snbt(stored_entity(save, cell))
                     for cell in (FRAME, CART)})

        before = standing()
        report = b.finish()
        self.assertEqual((report.machines, report.machines_checked), ([], 2))
        self.assertEqual(standing(), before)

    def test_a_later_spawn_into_the_claim_or_an_entity_gone_is_listed(self):
        """After the frame and the cart are written, a pig spawned into the
        cart's cell, an item spawned into a hopper's cell of the line, and
        the frame taken out of its entity chunk: ``finish()`` lists each --
        the two the rules do not hold by where they stand, and the frame by
        the cell the machine hangs it in -- and a frame's item turned in
        storage, by what it holds against what the machine wrote. The
        words are this library's own, pinned."""
        directory, save, b = self.session()
        b.machine(frame_and_cart().at(*FRAMED_AT), proof="static")
        b.machine(line().at(*LINE_AT), proof="static")
        stored_entity(save, FRAME)["ItemRotation"] = TagByte(6)
        self.assertEqual(b.finish().machines, [
            f"machine 'frame and cart': {FRAME}: the minecraft:item_frame "
            f"there is an item frame hung on the block to its south, holding "
            f"1 iron_ingot, turned 6, where the machine has an item frame "
            f"hung on the block to its south, holding 1 iron_ingot, turned "
            f"3"])
        b.spawn("minecraft:pig", 16.5, 64.0, 4.5)
        b.spawn("minecraft:item", 11.5, 64.0, 10.5)
        taken_out(save, FRAME)
        machines = b.finish().machines
        self.assertIn(
            f"machine 'frame and cart': {FRAME}: no minecraft:item_frame "
            f"stands there, where the machine hangs an item frame hung on the "
            f"block to its south, holding 1 iron_ingot, turned 3", machines)
        self.assertIn(
            "machine 'frame and cart': (16.5, 64, 4.5): a minecraft:pig "
            "stands in the machine's claim, which its rule does not hold",
            machines)
        self.assertIn(
            "machine 'run': (11.5, 64, 10.5): a minecraft:item stands in the "
            "machine's claim, which its rule does not hold", machines)

    def test_a_later_block_rising_into_a_frames_cell_is_listed(self):
        """A frame hung over the world's own cell, and a fence set there
        after it with an arm toward the frame's side: ``finish()`` lists the
        fence, whose collision meets the frame, which the game drops."""
        directory, save, b = self.session()
        b.machine(hung_frame().at(20, 63, 20), proof="static")
        self.assertEqual(b.finish().machines, [])
        b.set(20, 63, 20, "minecraft:oak_fence[south=true]")
        machines = b.finish().machines
        self.assertEqual(len(machines), 1, machines)
        self.assertTrue(machines[0].startswith(
            "machine 'hung': (20, 63, 20) holds minecraft:oak_fence["),
            machines)
        self.assertTrue(machines[0].endswith(
            ", whose collision rises half a block into (20, 64, 20) and "
            "meets the machine's item frame hung there: the game drops an "
            "item frame a block's collision meets"), machines)

    def test_a_later_write_beside_a_fence_under_a_frame_is_listed(self):
        """A frame hung over a world fence with nothing to join on the
        frame's side, written and finished with nothing to list; then stone
        set beside the fence on that side: ``finish()``'s connect pass
        turns the fence's arm toward the frame on, and the machine pass
        after it lists the fence, whose collision now meets the frame. The
        words are this library's own, pinned."""
        directory, save, b = self.session()
        self.assertTrue(save.set_block(20, 63, 21, "minecraft:air"))
        self.assertTrue(save.set_block(20, 63, 20,
                                       "minecraft:oak_fence[north=true]"))
        b.machine(bare_frame().at(20, 63, 20), proof="static")
        self.assertEqual(b.finish().machines, [])
        b.set(20, 63, 21, STONE)
        self.assertEqual(b.finish().machines, [
            "machine 'bare': (20, 63, 20) holds minecraft:oak_fence[east=true,"
            "north=true,south=true,waterlogged=false,west=true], whose "
            "collision rises half a block into (20, 64, 20) and meets the "
            "machine's item frame hung there: the game drops an item frame a "
            "block's collision meets"])

    def test_a_later_block_in_an_entitys_cell_is_listed(self):
        """Stone set in the cart's cell after the frame and the cart are
        written, the cart still standing there: ``finish()`` lists the
        stone, by what the machine stands in that cell. The words are this
        library's own, pinned."""
        directory, save, b = self.session()
        b.machine(frame_and_cart().at(*FRAMED_AT), proof="static")
        b.set(*CART, STONE)
        self.assertEqual(b.finish().machines, [
            f"machine 'frame and cart': {CART} holds {STONE}, where the "
            f"machine's hopper minecart stands"])

    def test_a_later_painting_a_frame_would_meet_is_listed(self):
        """The two-block pool painting hung after the frame is written,
        facing its way by the cell beside it on the face it hangs on:
        ``finish()`` lists the painting, a hanging entity the frame would
        meet, the game dropping whichever of the two fails first."""
        directory, save, b = self.session()
        b.machine(hung_frame().at(20, 63, 20), proof="static")
        self.assertEqual(b.finish().machines, [])
        hanging(save, "minecraft:painting", (21.0, 64.5, 20.96875), 2,
                (21, 64, 20))
        self.assertEqual(b.finish().machines, [
            "machine 'hung': " + OccupancyContentsTests.MEETS.format(
                "a minecraft:painting hangs at (21, 64.5, 20.9688)",
                "hung by (21, 64, 20) against the face the machine's item "
                "frame in (20, 64, 20) hangs on, and may reach over it -- a "
                "painting is as large as its variant, up to 16 blocks a "
                "side, which nothing here reads",
                OccupancyContentsTests.PAINTING_DROPS)])

    def test_a_world_border_meeting_a_frame_is_listed(self):
        """A frame written under the scene's border, the game's default,
        and finished with nothing to list; then the save's reading of the
        border replaced by one whose north wall stands at z 21, just short
        of the frame's position -- nothing here moves a border, and play
        does: ``finish()`` reads the border of the overworld the session
        writes again, and lists it, the frame within a block past its
        wall. The words are this library's own, pinned."""
        directory, save, b = self.session()
        b.machine(hung_frame().at(20, 63, 20), proof="static")
        self.assertEqual(b.finish().machines, [])
        moved = WorldBorder(center_x=20.0, center_z=71.0, size=100.0,
                            stored=True)
        with mock.patch.object(save, "world_border",
                               return_value=moved) as read:
            machines = b.finish().machines
        read.assert_called_with("minecraft:overworld")
        self.assertEqual(machines, [
            "machine 'hung': the world border stands at x -30 to 70 and z 21 "
            "to 121, and " + OccupancyContentsTests.BORDER + " -- move the "
            "machine inside the border"])

    def test_a_world_border_the_game_does_not_read_is_named_again(self):
        """A frame written and finished under the scene's border, the
        game's default; then the save's reading of the border replaced by
        one centered at infinity, infinite across and moving to an infinite
        size: a center the game's own reading refuses
        (``WorldBorder.Settings.CODEC``, ``Codec.doubleRange``; javap
        26.3), and walls standing where no floor of them can be taken.
        ``finish()`` reads the border again and raises the writer's
        ``NBTError``, naming the center. The words are this library's own,
        pinned."""
        directory, save, b = self.session()
        b.machine(hung_frame().at(20, 63, 20), proof="static")
        self.assertEqual(b.finish().machines, [])
        lost = WorldBorder(center_x=math.inf, size=math.inf,
                           lerp_target=math.inf, lerp_time=6000, stored=True)
        with mock.patch.object(save, "world_border", return_value=lost):
            with self.assertRaises(NBTError) as caught:
                b.finish()
        self.assertIn("the world border of minecraft:overworld holds "
                      "center_x inf, which the game's own reading refuses",
                      str(caught.exception))


class LoadAsGivenTests(ContentsCase):
    """An item frame and a hopper minecart written by ``Builder.machine``
    load as given, and ``verify`` finds either one removed. The two are the
    contents corpus's own occupants (``frame.item``,
    ``cart.hopper_items``), so each stored entity, its ``UUID`` dropped, is
    held to the game's own text for its case --
    ``fixtures/contents.json``'s, what the game's test server saved of what
    it was given, loading and saving it with no tick -- with its ``Pos``
    and ``block_pos`` where ``Occupant.placement`` puts them at the cell
    written.

    Of the keys that place an entity, the game computes only a frame's
    ``Pos`` and ``Rotation`` itself, as it loads the frame, from its
    ``Facing`` and ``block_pos`` (``ItemFrame.readAdditionalSaveData``
    calls ``setDirection``, which sets its rotation and, through
    ``HangingEntity.recalculateBoundingBox``, its position; javap 26.3):
    for those two the corpus holds placement to the game's own arithmetic,
    at every side of a frame's cell. A frame's ``Facing`` and
    ``block_pos``, and a cart's ``Pos`` and ``OnGround``, are this
    library's placement, which the game's load and save keep as given:
    there the corpus shows only that the game loads them as given, this
    library's own text standing where the game kept it, and never where
    the game brings a cart to rest -- its own bytes for a cart at rest are
    what a seeded run of ``tools/bench_machine.py`` reads back from a world
    the game has loaded and ticked."""

    def test_placement_is_what_the_game_saves_at_every_side(self):
        """For every entity case of the corpus -- an empty frame hung on
        each of the six sides of its cell, the filled and flagged frames,
        and every cart -- what the game saved of the keys that place an
        entity (``Pos``, ``block_pos``, ``Facing``, ``Rotation``,
        ``OnGround``, ``UUID``) is what ``Occupant.placement`` gives at the
        case's own cell -- on a rail there where the case stands its cart on
        one (``on_rail``). A frame's ``Pos`` and ``Rotation`` are the game's
        own arithmetic, computed as it loads the frame, so the same
        arithmetic at another cell gives what the game saves there; every
        other key, a cart's ``Pos`` and ``OnGround`` among them, is this
        library's placement kept as given, so for those this holds only
        that the game loads them as given. A case that lays keys over what
        it gives (``laid``: ``villager.kept``'s profession and turn) is held
        at each of them to the value it laid, which the game keeps."""
        vendored_entity("frame.item")
        self.assertEqual(_ENTITY_CORPUS[None], 5141)
        sides = set()
        for case in ENTITY_CASES:
            with self.subTest(case=case.name):
                game = parse_snbt(vendored_entity(case.name))
                occupant = case.make()
                expected = dict(occupant.placement(case.cell, uuid=case.uuid,
                                                   on_rail=case.on_rail).items())
                if case.laid is not None:
                    expected.update(parse_snbt(case.laid).items())
                self.assertEqual(
                    {key: to_snbt(game[key]) for key in expected},
                    {key: to_snbt(value) for key, value in expected.items()})
                sides.add(occupant.on)
        self.assertEqual(sides, {None, "down", "up", "north", "south", "west",
                                 "east"})

    def test_a_frame_and_a_cart_load_as_given(self):
        """The frame and the cart written across a seam of chunks with
        ``proof="static"`` -- the circuit's own entities the corpus's -- then
        finished, saved and read back into a fresh ``MinecraftSave``: each
        stored entity, its ``UUID`` dropped, is its corpus case's text as the
        game saved it, with ``Pos`` and ``block_pos`` where ``placement``
        puts them at the cell written; each holds a fresh identity, no
        placeholder; and ``verify`` has nothing to say, at rest or at
        work."""
        placed = frame_and_cart().at(*FRAMED_AT)
        self.assertEqual(placed.world_entities(), {
            FRAME: corpus_occupant("frame.item"),
            CART: corpus_occupant("cart.hopper_items")})
        directory, save, b = self.session()
        result = b.machine(placed, proof="static")
        self.assertEqual((result.entities, result.entities_already,
                          result.block_entities), (2, 0, 0))
        self.assertEqual(b.finish().machines, [])
        save = self.reloaded(directory, save)
        for cell, case in ((FRAME, "frame.item"), (CART, "cart.hopper_items")):
            with self.subTest(case=case):
                game = parse_snbt(vendored_entity(case))
                placing = corpus_occupant(case).placement(cell)
                for key in ("Pos", "block_pos"):
                    if key in game:
                        game[key] = placing[key]
                found = stored_entity(save, cell)
                self.assertEqual(to_snbt(without(found, "UUID")),
                                 to_snbt(without(game, "UUID")))
                self.assertIsInstance(found["UUID"], TagIntArray)
                self.assertNotEqual(list(found["UUID"])[:3], list(HVOX))
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_either_taken_out_is_named_by_verify_in_both_modes(self):
        """The frame and the cart written and saved, then each in turn taken
        out of the entity chunk that stores it, saved and read back:
        ``verify`` names the one gone, by the cell the rule has it in and
        what the rule puts there, at rest and at work alike. The words are
        this library's own, pinned."""
        placed = frame_and_cart().at(*FRAMED_AT)
        for cell, said in (
                (FRAME, "no minecraft:item_frame stands there, where the rule "
                        "hangs an item frame hung on the block to its south, "
                        "holding 1 iron_ingot, turned 3"),
                (CART, "no minecraft:hopper_minecart stands there, where the "
                       "rule stands a hopper minecart, holding 64 iron_ingot "
                       "in slot 0")):
            with self.subTest(cell=cell):
                directory, save, b = self.session()
                b.machine(placed, proof="static")
                save = self.reloaded(directory, save)
                taken_out(save, cell)
                save = self.reloaded(directory, save)
                self.assertEqual(placed.verify(save), [f"{cell}: {said}"])
                self.assertEqual(placed.verify(save, at_rest=True),
                                 [f"{cell}: {said}"])


class SignalContentsTests(ContentsCase):
    """The signal check with block entities and entities: each laid as it
    will be stored, a comparator's declared output held to what it reads,
    items nets judged by the hoppers' routes, and the declared nets named
    only where something could drive one."""

    def test_a_comparator_declaring_what_its_chest_does_not_give(self):
        """A comparator declared at output 5 reading an empty chest: at its
        next update it outputs 0, a rest fault, refused."""
        circuit = one(Part.chest((0, 0, 0), front="north"),
                      Part.comparator((1, 0, 0), toward="east", output=5),
                      name="liar")
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(10, 63, 20), proof="static"),
            "machine 'liar' would not be wired as its rule says")
        faults = [fault for fault in refused.faults
                  if isinstance(fault, RestFault)]
        self.assertEqual([fault.cell for fault in faults], [(11, 64, 20)])

    def test_an_items_net_is_judged_by_the_hoppers_routes(self):
        """The line's chest reached from its first hopper, written; its
        twin, the last hopper turned away, leaves the chest unreached, a
        fault -- refused, as the game would fail it."""
        directory, save, b = self.session()
        result = b.machine(line().at(*LINE_AT), proof="static")
        self.assertIn("declared nets", result.describe())
        directory, save, b = self.session()
        twin = line(last="south", name="run twin")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(twin.at(10, 63, 30), proof="static"),
            "machine 'run twin' would not be wired as its rule says")
        self.assertTrue(all(isinstance(fault, Finding)
                            and fault.net == "items"
                            for fault in refused.faults), refused.faults)
        self.assertEqual(
            [(fault.kind, fault.cell) for fault in refused.faults],
            [("stranded", (10, 64, 30)), ("stranded", (11, 64, 30)),
             ("stranded", (12, 64, 30)), ("unreached", (13, 64, 30))])

    def test_no_net_is_asked_of_what_drives_none(self):
        """A line of hoppers with no net holds nothing that could drive one,
        and is not named for declaring none; with a lever beside it, or a
        ``power_in`` port on it, it is."""
        directory, save = self.scene()
        bare = line(net=False)
        lever = Circuit(list(bare.parts) + [
            Part.block((0, -1, 2), STONE, casing=True),
            Part.lever((0, 0, 2), on="down")], name="with a lever")
        port = Circuit(bare.parts, name="with a port",
                       ports=[Port("power", (2, 0, 0), "south", "power_in")])
        none = "declared nets: none, so what reaches what is not judged"
        for circuit, named in ((bare, False), (lever, True), (port, True)):
            with self.subTest(circuit=circuit.name):
                placed = circuit.at(*LINE_AT)
                check = signal_check(placed, save,
                                     overlay=placed.world_cells())
                self.assertEqual(none in check.unjudged, named)

    def test_the_result_says_what_it_wrote_and_what_items_do(self):
        """The line's result: its block entities counted in its repr and
        its lines, and where items go outside its net named as not judged
        -- this library's own words, pinned."""
        directory, save, b = self.session()
        result = b.machine(line().at(*LINE_AT), proof="static")
        self.assertEqual(repr(result), (
            "<MachineResult 'run': 4 written, 4 already, 0 cleared, 4 block "
            "entities, 0 entities; static, 26.4.1; 2 not judged>"))
        lines = result.describe().splitlines()
        self.assertEqual(lines[2], "block entities written: 4; entities "
                                   "written: 0 (0 already standing)")
        self.assertEqual(result.unjudged[-1], _ITEMS_ASPECT)
        record = b._machines[-1]
        self.assertEqual(record.contents_written,
                         frozenset(line().at(*LINE_AT).world_block_entities()))

    def test_a_frame_and_a_cart_are_named_for_what_their_entities_do(self):
        """The frame and the cart hold no signal source and no ``power_in``
        port, so nothing names them for declaring no net; what their
        entities do once the game loads them is named as not judged, and
        the result counts them -- this library's own words, pinned -- and
        the record keeps the cells of the entities it wrote."""
        directory, save, b = self.session()
        result = b.machine(frame_and_cart().at(*FRAMED_AT), proof="static")
        self.assertEqual(result.unjudged, (_ASPECT, _ENTITIES_ASPECT))
        self.assertEqual(repr(result), (
            "<MachineResult 'frame and cart': 1 written, 6 already, 0 "
            "cleared, 0 block entities, 2 entities; static, 26.4.1; 2 not "
            "judged>"))
        self.assertEqual(result.describe().splitlines()[2],
                         "block entities written: 0; entities written: 2 (0 "
                         "already standing)")
        record = b._machines[-1]
        self.assertEqual((record.occupants_written, record.occupants_already),
                         (frozenset({FRAME, CART}), frozenset()))

    def test_a_comparator_reading_the_machines_own_frame_finds_it_laid(self):
        """A comparator reading the machine's own item frame through stone,
        declared at the 4 a frame holding an iron ingot turned 3 gives
        (``ItemFrame.getAnalogOutput``, javap 26.3): check 12 lays the frame
        the machine writes, so the comparator finds an entity there, which
        the model names as not judged and the game's verdict, patched in,
        passes -- the machine is written. Read without the frame, the
        comparator would find nothing, give 0 against the 4 it stores, and
        the rest check would refuse it."""
        circuit = Circuit(
            [Part.block((a, -1, 0), STONE, casing=True) for a in range(3)]
            + [Part.frame((0, 0, 0), on="east",
                          item=Stack("minecraft:iron_ingot"), turns=3),
               Part.block((1, 0, 0), STONE),
               Part.comparator((2, 0, 0), toward="east", output=4)],
            name="frame reader")
        self.verdicts.update(passes(circuit))
        directory, save, b = self.session()
        result = b.machine(circuit.at(20, 63, 20))
        self.assertEqual((result.proof.level, result.entities), ("run", 1))
        self.assertTrue(any(entry.startswith("(22, 64, 20) ")
                            and "(20, 64, 20)" in entry
                            for entry in result.unjudged), result.unjudged)


class VerdictFileTests(MachineSceneCase):
    """``Builder(verdicts=)`` and ``Builder.verdicts`` over the shipped
    table as it stands, but its casing classes: a verdict file -- written
    here, in the format ``tools/bench_machine.py --record`` writes --
    merged frame by frame, a frame only it holds taken, one the shipped
    table holds the same way united, its seamed residues and classes
    added, and any other difference refused. ``proven.CLASSES`` is patched
    empty (made where the shipped table has none yet): stone, smooth stone
    and diorite are one casing class, and once the game has run a second
    layout of it a re-skinned switch would be ``equivalent`` from the
    shipped table, where these tests hold what a verdict file alone
    earns."""

    #: The lamp switch as the catalog's entry lays it, and in a casing the
    #: game has not run: a re-skinned rule.
    SWITCH = LampSwitch(casing=STONE)
    RESKINNED = LampSwitch(casing="minecraft:smooth_stone")
    AT = (4, 63, 4)
    DOOR = (4, 63, 1)
    SIZE = (11, 2, 12)
    TRACE = "a" * 64

    def setUp(self):
        super().setUp()
        self.folder = tempfile.mkdtemp(prefix="verdict-files-")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        patcher = mock.patch.object(proven, "CLASSES", {}, create=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def shipped(self):
        """The shipped verdict for the switch facing south, read now."""
        pin = self.SWITCH.circuit().layout_digest()
        found = next(v for v in proven.VERDICTS.get(pin, ())
                     if (v.facing, v.mirrored) == ("south", False))
        return pin, found

    def file(self, pin, placed, *, scenarios, digests, classes="all",
             seams=(), launches=2, repeats=5, outcome="pass",
             family=LOCAL_FAMILY, game=None, data_version=None,
             name="v.json") -> str:
        """A verdict file of one rule at south, written here: a bench file
        (family ``"local"``) unless told, its header the shipped table's
        game, flags and driver, each scenario a case whose trace puts the
        machine to work and then looks."""
        failed = outcome == "fail"
        cases = [{
            "rule": "bench", "facing": "south", "mirrored": False,
            "scenario_name": scenario, "pin": pin, "placed": placed,
            "scenario": digest, "compiled": "d" * 64, "size": list(self.SIZE),
            "expect": "pass", "verdict": outcome, "deterministic": True,
            "positional": True, "classes": classes, "seams": sorted(seams),
            "runs": {"launches": launches, "repeats": repeats, "copies": 1},
            "held": 0 if failed else 1, "trace": self.TRACE,
            "wake_changes": 0, "measures": {}, "played": None,
            "build_changes": None, "groups": None,
            "failures": ([{"scenario": scenario, "expect": "lit", "launch": 0,
                           "repeat": 0, "copy": 0, "observed": None,
                           "tick": None}] if failed else None),
            "spread": None} for scenario, digest in zip(scenarios, digests)]
        data = {"format": 1, "family": family,
                "game": game or proven.GAME_VERSION,
                "data_version": data_version or proven.DATA_VERSION,
                "features": list(proven.FEATURES),
                "disabled": list(proven.DISABLED), "bench": proven.BENCH,
                "protocol": 2,
                "source": {"command": "python tools/bench_machine.py world "
                                      "--box 4 63 4 14 64 15 --record v.json"},
                "cases": cases,
                "traces": {self.TRACE: {"events": [[0, "use", [0, 0, 0]],
                                                   [4, "record", "lit"]]}}}
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path

    def reskinned(self, name="v.json", rule=None) -> tuple:
        """``(path, placed)``: a bench file passing the re-skinned switch
        -- or ``rule``, another switch -- at south over every class, and it
        placed at :attr:`AT`."""
        made = (rule or self.RESKINNED).circuit()
        _, shipped = self.shipped()
        path = self.file(made.layout_digest(),
                         made.at(0, 0, 0).placed_digest(),
                         scenarios=shipped.scenarios,
                         digests=shipped.scenario_digests, name=name)
        return path, made.at(*self.AT)

    def seamed(self, avoid) -> list:
        """Two references of the switch's size whose sites are seamed, each
        at a residue none of ``avoid`` holds, nor the other."""
        found: list = []
        for x in range(-2100, -1800):
            site = hash_class((x, 64, 0), self.SIZE)
            if (not site.interior and site.residue not in avoid
                    and all(site.residue != hash_class(r, self.SIZE).residue
                            for r in found)):
                found.append((x, 64, 0))
                if len(found) == 2:
                    return found
        self.fail("no seamed site found")

    def test_a_bench_run_at_a_seamed_residue_earns_run_there_alone(self):
        """A bench file passing the switch's own layout at south at one
        seamed residue the shipped verdict lacks, with everything else the
        shipped verdict says: merged, the lookup at that residue is
        ``run``, and at another residue still ``static``, as it is at both
        through the shipped table alone."""
        pin, shipped = self.shipped()
        here, there = self.seamed(shipped.seams)
        residue = hash_class(here, self.SIZE).residue
        path = self.file(pin, shipped.placed, scenarios=shipped.scenarios,
                         digests=shipped.scenario_digests, classes=[],
                         seams=[residue], launches=shipped.launches,
                         repeats=shipped.repeats)
        _, save = self.scene()
        table = Builder(save, verdicts=path).verdicts

        def look(reference, verdicts):
            return proof_of(pin, facing="south", mirrored=False,
                            placed=shipped.placed, reference=reference,
                            size=self.SIZE, world_version=proven.DATA_VERSION,
                            verdicts=verdicts).level

        self.assertEqual((look(here, table), look(there, table)),
                         ("run", "static"))
        self.assertEqual((look(here, None), look(there, None)),
                         ("static", "static"))
        (merged,) = [v for v in table[pin]
                     if (v.facing, v.mirrored) == ("south", False)]
        self.assertEqual(merged.seams, shipped.seams | {residue})
        self.assertEqual((merged.rule, merged.family, merged.classes),
                         (shipped.rule, shipped.family, shipped.classes))

    def test_a_file_the_shipped_table_holds_otherwise_is_refused(self):
        """A bench file passing the switch at south under another scenario
        digest is refused by the merge, naming the field: a verdict file
        adds layouts the game ran, and never overrides one it ran. One
        failing the switch there, with everything else the shipped verdict
        says, is refused before any merge, by the bench file's own reader,
        naming the file, the case, the first failure of its first scenario
        and how many of its copies held: a bench file holds passes alone,
        so no failure is taken beside the shipped table. A file therefore
        meets the merge's refusal of the outcome only as a pass of a frame
        the shipped table holds as a failure: one passing the switch's twin
        at south, its repeater reversed, with everything else the shipped
        verdict says, is refused naming the outcome. The words are this
        library's own, pinned."""
        pin, shipped = self.shipped()
        _, save = self.scene()
        failed = self.file(pin, shipped.placed, scenarios=shipped.scenarios,
                           digests=shipped.scenario_digests, outcome="fail",
                           launches=shipped.launches, repeats=shipped.repeats,
                           name="failed.json")
        other = self.file(pin, shipped.placed, scenarios=shipped.scenarios,
                          digests=["f" * 64] * len(shipped.scenarios),
                          launches=shipped.launches, repeats=shipped.repeats,
                          name="other.json")
        twin = self.SWITCH.twin().layout_digest()
        ran = next(v for v in proven.VERDICTS.get(twin, ())
                   if (v.facing, v.mirrored) == ("south", False))
        passed = self.file(twin, ran.placed, scenarios=ran.scenarios,
                           digests=ran.scenario_digests, launches=ran.launches,
                           repeats=ran.repeats, name="passed.json")
        head = (f"verdicts= holds a verdict for layout {pin[:12]}... facing "
                f"south that the shipped table holds otherwise "
                f"(scenario_digests ")
        tail = ("): a verdict file adds layouts the game ran, and never "
                "overrides one it ran")
        with self.assertRaises(NBTError) as caught:
            Builder(save, verdicts=other)
        self.assertTrue(str(caught.exception).startswith(head),
                        str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(tail))
        with self.assertRaises(NBTError) as caught:
            Builder(save, verdicts=failed)
        self.assertEqual(str(caught.exception),
                         f"{failed}: case bench (south): its verdict is "
                         f"'fail' ({shipped.scenarios[0]}: lit; held in 0 of "
                         f"its 1 copies), and a bench file holds passes "
                         f"alone, the verdicts a session writes its own "
                         f"layouts by")
        with self.assertRaises(NBTError) as caught:
            Builder(save, verdicts=passed)
        self.assertEqual(str(caught.exception),
                         f"verdicts= holds a verdict for layout "
                         f"{twin[:12]}... facing south that the shipped "
                         f"table holds otherwise (outcome pass against "
                         f"fail{tail}")

    def test_a_file_of_one_verdict_writes_the_rule_it_ran_at_run(self):
        """The switch in another casing, which the game has not run, is
        written at ``run`` from a bench file that passes it -- handed to the
        Builder, or set on a worksite's own -- and its result names the
        file beside its proof line. Without the file, it is ``static``."""
        path, placed = self.reskinned()
        directory, save = self.scene()
        b = Builder(save)
        with self.assertRaises(Refused):
            b.machine(placed, doorstep=self.DOOR, dig=True)
        b = Builder(save, verdicts=path)
        result = b.machine(placed, doorstep=self.DOOR, dig=True)
        self.assertEqual(result.proof.level, "run")
        lines = result.describe().splitlines()
        at = lines.index(f"proof: {result.proof}")
        self.assertEqual(lines[at + 1], f"verdicts: the shipped table and "
                                        f"{path}")
        directory, _ = self.scene()
        site = Worksite.open(directory, (0, 0), (30, 30), name="reskin")
        b = site.builder()
        b.verdicts = path
        self.assertEqual(b.machine(placed, doorstep=self.DOOR,
                                   dig=True).proof.level, "run")

    def test_another_game_or_another_kind_of_value_is_refused(self):
        """A family file of another game is refused naming it; a value that
        is no file and no table is refused naming what it is; a table of
        anything but verdicts likewise -- and a value refused by the setter
        leaves the table the Builder held as it was."""
        made = self.RESKINNED.circuit()
        old = self.file(made.layout_digest(), made.at(0, 0, 0).placed_digest(),
                        scenarios=("on_off",), digests=("e" * 64,),
                        family="parts", game="26.2", data_version=4903,
                        name="old.json")
        _, save = self.scene()
        cases = ((old, "verdicts= holds verdicts of game 26.2 (DataVersion "
                       "4903), and this library's are 26.4.1's: a verdict names "
                       "its game"),
                 (42, "verdicts= is a verdict file tools/probe_machines.py or "
                      "tools/bench_machine.py --record wrote, or a table of "
                      "verdicts by layout digest, not int"),
                 ({"a" * 64: ("a verdict",)},
                  "verdicts= holds 'a verdict' for layout aaaaaaaaaaaa...: a "
                  "table of verdicts holds proven.Verdict values"))
        path, _ = self.reskinned()
        b = Builder(save, verdicts=path)
        held = b.verdicts
        for given, words in cases:
            with self.subTest(given=type(given).__name__):
                with self.assertRaises(NBTError) as caught:
                    Builder(save, verdicts=given)
                self.assertEqual(str(caught.exception), words)
                with self.assertRaises(NBTError):
                    b.verdicts = given
                self.assertIs(b.verdicts, held)

    def test_none_reads_the_table_at_each_call_and_a_file_is_held(self):
        """With no file the Builder reads ``proven.VERDICTS`` at each
        lookup, so a verdict patched in after it was made is read; a table
        merged when the Builder was made is held as it was merged. Setting
        None goes back to the shipped table, and setting a second file --
        a switch in a third casing, another layout -- merges it into what
        the first gave, both named and both layouts' verdicts held. The
        third casing is diorite: andesite is the stone switch's cross-run
        member, whose own verdicts the shipped table holds in every frame
        once the game has run it."""
        path, placed = self.reskinned()
        made = self.RESKINNED.circuit()
        _, save = self.scene()
        _, other = self.scene()
        live, held = Builder(save), Builder(other, verdicts={})
        table = {**proven.VERDICTS,
                 made.layout_digest(): merged_verdicts(path)[
                     made.layout_digest()]}
        with mock.patch.object(proven, "VERDICTS", table):
            self.assertEqual(live.machine(placed, doorstep=self.DOOR,
                                          dig=True).proof.level, "run")
            with self.assertRaises(Refused):
                held.machine(placed, doorstep=self.DOOR, dig=True)
        self.assertEqual(live.verdicts, None)
        third = LampSwitch(casing="minecraft:diorite")
        second, _ = self.reskinned(name="second.json", rule=third)
        b = Builder(save, verdicts=path)
        b.verdicts = second
        self.assertEqual(b._verdict_files, (path, second))
        for pin in (made.layout_digest(), third.circuit().layout_digest()):
            with self.subTest(pin=pin[:12]):
                self.assertEqual([(v.facing, v.mirrored)
                                  for v in b.verdicts[pin]],
                                 [("south", False)])
        b.verdicts = None
        self.assertEqual((b.verdicts, b._verdict_files), (None, ()))

    def test_merging_unites_a_frame_and_takes_what_one_side_holds(self):
        """``merged_verdicts`` over tables: a frame only one side holds is
        taken, one both hold equally is one, and two that differ only in
        their sites are one verdict with both sides' classes and seams,
        deterministic where both are -- the held one's rule and family
        kept; ``onto=`` merges into a table held, its refusal naming it.
        Nothing given or held is changed."""
        pin, shipped = self.shipped()
        mine = shipped._replace(classes=frozenset({1}), seams=frozenset({7}),
                                deterministic=False, rule="bench",
                                family=LOCAL_FAMILY)
        west = shipped._replace(facing="north", mirrored=True)
        given = {pin: (mine,), "b" * 64: (west,)}
        merged = merged_verdicts(given)
        (south,) = [v for v in merged[pin]
                    if (v.facing, v.mirrored) == ("south", False)]
        self.assertEqual(south, shipped._replace(
            seams=shipped.seams | {7},
            classes=frozenset(shipped.classes) | {1},
            deterministic=False))
        self.assertEqual(merged["b" * 64], (west,))
        self.assertEqual(len(merged), len(proven.VERDICTS) + 1)
        self.assertEqual(merged_verdicts({pin: (shipped,)})[pin],
                         proven.VERDICTS[pin])
        self.assertEqual(given, {pin: (mine,), "b" * 64: (west,)})
        other = mine._replace(repeats=mine.repeats + 1)
        with self.assertRaises(NBTError) as caught:
            merged_verdicts({pin: (other,)}, onto=merged)
        self.assertIn("that the table it joins holds otherwise (repeats "
                      f"{other.repeats} against {mine.repeats})",
                      str(caught.exception))
        self.assertIsNone(merged_verdicts(None))

    def test_two_verdicts_of_a_frame_unite_only_where_their_key_is_equal(self):
        """The key two verdicts of one frame must share to be one: the
        turn, the hand, the outcome, the layout placed, the scenarios and
        their digests, whether it is positional, the game, its DataVersion,
        the launches and the repeats. A verdict of the switch at south
        differing from the shipped one in any field of it that can differ
        within a frame -- another turn or hand is another frame, and
        another game is refused before any frame is met -- is refused
        naming that field, each in turn. Two differing in their hash
        classes alone unite, each side's classes kept: the held verdict's
        {0} and the given one's {1} are {0, 1}."""
        self.assertEqual(_KEY, ("facing", "mirrored", "outcome", "placed",
                                "scenarios", "scenario_digests", "positional",
                                "game", "data_version", "launches",
                                "repeats"))
        pin, shipped = self.shipped()
        changes = (
            ("outcome", {"outcome": "fail", "failed": "on_off: dark"}),
            ("placed", {"placed": "e" * 64}),
            ("scenarios", {"scenarios": (*shipped.scenarios, "other")}),
            ("scenario_digests", {"scenario_digests": ("f" * 64,) * len(
                shipped.scenario_digests)}),
            ("positional", {"positional": not shipped.positional}),
            ("launches", {"launches": shipped.launches + 1}),
            ("repeats", {"repeats": shipped.repeats + 1}))
        head = (f"verdicts= holds a verdict for layout {pin[:12]}... facing "
                f"south that the shipped table holds otherwise (")
        for field, change in changes:
            with self.subTest(field=field):
                with self.assertRaises(NBTError) as caught:
                    merged_verdicts({pin: (shipped._replace(**change),)})
                self.assertTrue(str(caught.exception).startswith(
                    f"{head}{field} "), str(caught.exception))
        held = shipped._replace(classes=frozenset({0}), seams=frozenset())
        mine = shipped._replace(classes=frozenset({1}), seams=frozenset(),
                                rule="bench", family=LOCAL_FAMILY)
        (united,) = merged_verdicts({pin: (mine,)}, onto={pin: (held,)})[pin]
        self.assertEqual(united, held._replace(classes=frozenset({0, 1})))

    def test_a_refusal_names_the_tool_that_runs_the_layout_again(self):
        """A layout a bench verdict holds -- family ``"local"`` -- is run
        again by the bench, never by the shipped families' probe, which
        knows no such rule: failed, the writer's refusal names
        ``tools/bench_machine.py``; below ``proof=`` -- a bench run at no
        class and one seamed residue, which this site is not at -- it names
        the bench and ``Builder(verdicts=)``. A layout nothing pins names
        the probe, and the bench beside it for a layout the probe does not
        know. The words are this library's own, pinned."""
        made = self.RESKINNED.circuit()
        pin = made.layout_digest()
        _, shipped = self.shipped()
        local = shipped._replace(rule="bench", family=LOCAL_FAMILY,
                                 placed=made.at(0, 0, 0).placed_digest())
        cases = (
            ({pin: (local._replace(outcome="fail", failed="on_off: lit"),)},
             "machine 'lamp switch' failed in the game: on_off: lit. The "
             "layout does not do what its rule says, and proof= does not "
             "reach a layout the game has failed; tools/bench_machine.py runs "
             "it again. Nothing was written"),
            ({pin: (local._replace(classes=frozenset(),
                                   seams=frozenset({0})),)},
             "Run it with tools/bench_machine.py --record, its verdict file "
             "handed to Builder(verdicts=), or pass proof='static' to build "
             "it on the static checks alone. Nothing was written"),
            (None,
             "Run it with tools/probe_machines.py, or pass proof='static' to "
             "build it on the static checks alone; a layout the probe does "
             "not know -- a session's own, or a rule in another casing -- is "
             "run with tools/bench_machine.py --record, its verdict file "
             "handed to Builder(verdicts=). Nothing was written"))
        for given, words in cases:
            with self.subTest(given=None if given is None
                              else given[pin][0].outcome):
                _, save = self.scene()
                b = Builder(save, verdicts=given)
                with self.assertRaises(Refused) as caught:
                    b.machine(made.at(*self.AT), doorstep=self.DOOR, dig=True)
                self.assertIn(words, str(caught.exception))
                if given is not None:
                    self.assertNotIn("probe_machines", str(caught.exception))


class DefinedOnceTests(unittest.TestCase):
    """Every class of this module is defined once, so a later task adds its
    methods to the class an earlier one made rather than shadowing it."""

    def test_every_class_here_is_defined_once(self):
        with open(os.path.abspath(__file__), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = [node.name for node in tree.body
                 if isinstance(node, ast.ClassDef)]
        self.assertEqual(sorted(names), sorted(set(names)))


if __name__ == "__main__":
    unittest.main()
