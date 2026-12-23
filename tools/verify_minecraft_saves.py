#!/usr/bin/env python3
"""Read edited fixtures with the installed Minecraft Java Edition client.

    python tools/verify_minecraft_saves.py --version 26.4.1
    python tools/verify_minecraft_saves.py --unity ../heaton-voxel-unity

The first command edits temporary copies of the library's release fixtures.
The second also checks the actual before/after regions from Unity's
CurrentWorldCheck. Run that check or AllChecks first. The game only opens
private copies, including when checking Unity's backups.

The selected client reads every tested release through its own DataVersion.
For older chunks it runs the game's upgrade, including the 26.4 move to noise
biomes. The comparison covers every block and biome in every finished chunk.
The game also decodes the edited player and ender chest stacks of the
synthetic fixture player. A newer client reading old fixtures does not
establish support for its own saves.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fixtures import FIXTURE_PLAYER_UUID, release_directory  # noqa: E402
from heaton_voxel import ChunkMetadata, MinecraftSave, NBT, compatibility  # noqa: E402
from heaton_voxel.nbt import Chunk, NBTError, TagCompound, TagInt, TagString  # noqa: E402
from tools.generate_block_defaults import JRE, game_classpath  # noqa: E402

REGION = Path("dimensions/minecraft/overworld/region/r.-1.0.mca")
PLAYER = Path("players/data") / f"{FIXTURE_PLAYER_UUID}.dat"
RELEASES = dict(compatibility.TESTED_RELEASES)


def unity_pair(scratch: Path) -> tuple[Path, Path]:
    """The edit backup holds the original. Restoring it backs up the edit."""
    found = {}
    for manifest in (scratch / "backups").glob("*/*/manifest.json"):
        kind = json.loads(manifest.read_text(encoding="utf-8")).get("kind")
        path = manifest.parent / "files"
        if not (path / REGION).is_file():
            continue
        if kind in found:
            raise ValueError(f"multiple {kind} backups in {scratch}")
        found[kind] = path
    if found.keys() != {"edit", "restore"}:
        raise ValueError(f"expected edit and restore backups in {scratch}. "
                         "Run Unity's CurrentWorldCheck first.")
    for file in (REGION, PLAYER):
        if (found["edit"] / file).read_bytes() != (scratch / "world" / file).read_bytes():
            raise ValueError(f"restored {file} differs from the edit backup in {scratch}")
    return found["edit"], found["restore"]


def edit_copy(work: Path, fixture: Path, version: int, shift: int, ice: str,
              biome: str, mixed: bool) -> tuple[Path, Path]:
    """Exercise the same cross-chunk and cross-section writes as Unity."""
    original = work / "original.mca"
    edited = work / REGION
    edited.parent.mkdir(parents=True)
    shutil.copyfile(fixture / "level.dat", work / "level.dat")
    shutil.copyfile(fixture / REGION.name, original)
    if mixed:
        older = NBT.load(release_directory("26.2") / REGION.name)
        region = NBT.load(original)
        region.chunks[11, 0] = Chunk(11, 0, older.chunks[11, 0].data)
        region.save()
    shutil.copyfile(original, edited)
    # Mirror Unity's fixture player. Its UUID is shared by the four level.dat files.
    (work / PLAYER).parent.mkdir(parents=True)
    player = NBT.load(release_directory("26.2") / "player.dat")
    if player.root is None:
        raise ValueError("Missing synthetic player data")
    player.root["DataVersion"] = TagInt(version)
    player.save(work / PLAYER)
    save = MinecraftSave.load(work)
    if save.data_version != version or save.read_only:
        raise ValueError(f"unexpected level.dat in {fixture}")
    if not save.set_block(-490 + shift, 185, 6, ice):
        raise ValueError(f"could not set {ice} in {fixture}")
    for y in (183, 190):
        a, b = (-482 + shift, y, 2), (-479 + shift, y, 3)
        if save.fill(a, b, "minecraft:diamond_block").blocks_filled != 8:
            raise ValueError(f"could not fill across the chunk boundary in {fixture}")
    for x in ([-490, -330] if mixed else [-490 + shift]):
        if save.fill_biome((x, 62, 5), (x + 1, 65, 6), biome).cells_filled != 2:
            raise ValueError(f"could not paint across the section boundary in {fixture}")
    save.rebuild_heightmaps(a, b)
    before = save.player_inventory()
    after = before.copy()
    torch = TagString("minecraft:redstone_torch")
    after.slots[0] = TagCompound({"id": torch, "count": TagInt(9)})
    after.ender_chest[3] = TagCompound({"id": torch, "count": TagInt(7)})
    if not save.set_player_inventory(before, after) or save.save() != 2:
        raise ValueError(f"expected to save one region and one player for {fixture}")
    return original, edited


def chunks_to_verify(original: Path, edited: Path, version: int, mixed: bool) -> list:
    """Require all slots and stamps. Pass finished chunk coordinates to Java."""
    before, after = NBT.load(original), NBT.load(edited)
    if before.chunks.keys() != after.chunks.keys():
        raise ValueError(f"region lost or gained chunks in {edited}")
    chunks = []
    for key, chunk in before.chunks.items():
        saved = after.chunks[key]
        if chunk.data is None or saved.data is None:
            raise ValueError(f"unreadable chunk {key} in {edited.parent}")
        old = ChunkMetadata.read(chunk.data)
        new = ChunkMetadata.read(saved.data)
        expected = RELEASES["26.2"] if mixed and key == (11, 0) else version
        if old.data_version != expected or old != new or old.finished is None:
            raise ValueError(f"unexpected chunk metadata at {key} in {edited}: {old} -> {new}")
        if old.finished:
            chunks.append([key[0] - 32, key[1], expected])
        elif chunk.payload() != saved.payload():
            raise ValueError(f"unfinished chunk {key} changed in {edited}")
    if not chunks:
        raise ValueError(f"no finished chunks in {edited}")
    return chunks


def prepare(work: Path, target: int, unity: Path | None = None) -> list[dict]:
    """Prepare private copies and a manifest for one invocation of the game."""
    cases = []
    for game, version in compatibility.TESTED_RELEASES:
        if version > target:
            continue
        # The 26.2 fixture's neighboring finished chunks are ten chunks east.
        shift = 160 if game == "26.2" else 0
        recent = version >= RELEASES["26.4.1"]
        ice = "minecraft:packed_ice_bricks" if recent else "minecraft:packed_ice"
        biome = "minecraft:dappled_forest" if recent else "minecraft:desert"
        for mixed in ([False, True] if version == compatibility.LATEST_DATA_VERSION else [False]):
            label = "mixed" if mixed else game
            for writer in (["python", "unity"] if unity else ["python"]):
                name = f"{writer}-{label}"
                directory = work / name
                directory.mkdir()
                if writer == "unity" and unity is not None:
                    folder = ("CurrentWorld" if game == compatibility.LATEST_GAME_VERSION
                              else "CurrentWorld-" + game)
                    if mixed:
                        folder = "MixedWorld"
                    pair = unity_pair(unity / "Library/DesktopCheck" / folder)
                    original = directory / "original.mca"
                    edited = directory / "edited.mca"
                    shutil.copyfile(pair[0] / REGION, original)
                    shutil.copyfile(pair[1] / REGION, edited)
                    (directory / PLAYER).parent.mkdir(parents=True)
                    shutil.copyfile(pair[1] / PLAYER, directory / PLAYER)
                else:
                    original, edited = edit_copy(directory, release_directory(game),
                                                 version, shift, ice, biome, mixed)
                cases.append(dict(name=name, shift=shift, ice=ice, biome=biome, mixed=mixed,
                                  player=str(directory / PLAYER), version=version,
                                  original=str(original), edited=str(edited),
                                  chunks=chunks_to_verify(original, edited, version, mixed)))
    if not cases:
        raise ValueError(f"no supported fixtures at or before DataVersion {target}")
    return cases


# A Java source-file launch uses the same classpath as the game's generator.
# Keep API renames and the two biome layouts in one reader.
JAVA = r"""
import java.nio.file.*;
import java.util.*;
import com.google.gson.Gson;
import com.mojang.serialization.Lifecycle;
import net.minecraft.SharedConstants;
import net.minecraft.core.*;
import net.minecraft.core.registries.*;
import net.minecraft.data.registries.VanillaRegistries;
import net.minecraft.nbt.*;
import net.minecraft.resources.*;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.util.datafix.*;
import net.minecraft.world.ItemStackWithSlot;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.*;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.chunk.storage.*;

class VerifySaves {
    record Case(String name, int shift, String ice, String biome, boolean mixed,
                String original, String edited, String player, int version, int[][] chunks) {}
    static final LevelHeightAccessor height = LevelHeightAccessor.create(-64, 384);
    static PalettedContainerFactory palettes;
    static RegistryOps<Tag> ops;
    static int current;

    static void require(boolean ok, String reason) {
        if (!ok) throw new AssertionError(reason);
    }

    record Read(SerializableChunkData data, Map<Integer,LevelChunkSection> sections) {
        Holder<Biome> biome(LevelChunkSection section, int x, int y, int z) {
            %(biome)s
        }
    }

    static Read read(RegionFile region, ChunkPos pos, int expected) throws Exception {
        CompoundTag tag;
        try (var stream = region.getChunkDataInputStream(pos)) {
            require(stream != null, "No chunk at " + pos);
            tag = NbtIo.read(stream);
        }
        int version = tag.getIntOr("DataVersion", -1);
        require(version == expected && version <= current, "Wrong version at " + pos);
        if (version < current) {
            var context = ChunkMap.getChunkDataFixContextTag(
                Level.OVERWORLD, Optional.of(Identifier.withDefaultNamespace("noise")));
            SimpleRegionStorage.injectDatafixingContext(tag, context);
            tag = DataFixTypes.CHUNK.update(DataFixers.getDataFixer(), tag, version, current);
            tag.remove("__context");
            tag.putInt("DataVersion", current);
        }
        var data = SerializableChunkData.parse(height, palettes, tag);
        require(data != null && pos.equals(data.chunkPos()), "Invalid chunk at " + pos);
        ChunkStatus stage = %(stage)s;
        require(data.chunkStatus() == stage, "Unexpected stage " + data.chunkStatus() + " at " + pos);
        var sections = new HashMap<Integer,LevelChunkSection>();
        for (var part : data.sectionData())
            if (part.chunkSection() != null) sections.put(part.y(), part.chunkSection());
        return new Read(data, sections);
    }

    static void checkItem(CompoundTag player, String list, int slot, int count) {
        var stacks = ItemStackWithSlot.CODEC.listOf()
            .parse(ops, player.getListOrEmpty(list)).getOrThrow();
        require(stacks.size() == 1, "Expected one stack in " + list);
        var value = stacks.getFirst();
        require(value.slot() == slot && value.stack().getItem() == Items.REDSTONE_TORCH
                && value.stack().getCount() == count, "Unexpected item in " + list + ": " + value);
    }

    static void check(Case c) throws Exception {
        var player = NbtIo.readCompressed(Path.of(c.player), NbtAccounter.create(1 << 20));
        require(player.getIntOr("DataVersion", -1) == c.version, "Wrong player version in " + c.name);
        if (c.version < current)
            player = DataFixTypes.PLAYER.update(DataFixers.getDataFixer(), player, c.version, current);
        checkItem(player, "Inventory", 0, 9);
        checkItem(player, "EnderItems", 3, 7);
        var info = new RegionStorageInfo("verify", Level.OVERWORLD, "chunk");
        var dir = Path.of(c.name);
        var ice = BuiltInRegistries.BLOCK.getValueOrThrow(
            ResourceKey.create(Registries.BLOCK, Identifier.parse(c.ice))).defaultBlockState();
        var biome = Identifier.parse(c.biome);
        int blocks = 0, biomes = 0, checked = 0;
        try (var original = new RegionFile(info, Path.of(c.original), dir, false);
             var edited = new RegionFile(info, Path.of(c.edited), dir, false)) {
            for (var xyz : c.chunks) {
                var pos = new ChunkPos(xyz[0], xyz[1]);
                var before = read(original, pos, xyz[2]);
                var after = read(edited, pos, xyz[2]);
                for (int y = -64; y < 320; y++) {
                    var a = before.sections.get(y >> 4);
                    var b = after.sections.get(y >> 4);
                    require(a != null && b != null, "Missing section at " + pos + " y=" + y);
                    for (int i = 0; i < 16; i++) for (int j = 0; j < 16; j++) {
                        int x = pos.getMinBlockX() + i, z = pos.getMinBlockZ() + j;
                        var state = a.getBlockState(i, y & 15, j);
                        var actual = b.getBlockState(i, y & 15, j);
                        if (actual != state) blocks++;
                        if (x == -490 + c.shift && y == 185 && z == 6) state = ice;
                        if (x >= -482 + c.shift && x <= -479 + c.shift && (y == 183 || y == 190)
                                && z >= 2 && z <= 3) state = Blocks.DIAMOND_BLOCK.defaultBlockState();
                        if (actual != state)
                            throw new AssertionError("Wrong block at " + x + " " + y + " " + z);
                        var old = before.biome(a, i, y, j);
                        var found = after.biome(b, i, y, j);
                        if (!old.equals(found)) biomes++;
                        boolean painted = (x >= -492 + c.shift && x <= -489 + c.shift
                                || c.mixed && x >= -332 && x <= -329)
                                && y >= 60 && y <= 67 && z >= 4 && z <= 7;
                        if (painted ? !found.is(biome) : !old.equals(found))
                            throw new AssertionError("Wrong biome at " + x + " " + y + " " + z);
                        checked++;
                    }
                }
            }
        }
        require(blocks == 17 && biomes == (c.mixed ? 256 : 128), "Unexpected edit counts in " + c.name);
        System.out.println("PASS " + c.name + " (" + c.chunks.length + " chunks, " + checked
            + " positions, " + blocks + " changed blocks, " + biomes + " changed biomes, 2 stacks)");
    }

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        current = SharedConstants.getCurrentVersion().dataVersion().version();
        require(current == Integer.parseInt(args[0]), "Wrong client DataVersion " + current);
        var registries = VanillaRegistries.%(lookup)s();
        // As in probe_contents, bind the game's default item components first.
        for (var pending : BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(registries))
            pending.apply();
        ops = registries.createSerializationContext(NbtOps.INSTANCE);
        var lookup = registries.lookupOrThrow(Registries.BIOME);
        var biomes = new MappedRegistry<Biome>(Registries.BIOME, Lifecycle.stable());
        lookup.listElements().forEach(b -> biomes.register(b.key(), b.value(), RegistrationInfo.BUILT_IN));
        palettes = PalettedContainerFactory.create(new RegistryAccess.ImmutableRegistryAccess(
            List.of(biomes.freeze())));
        for (Case c : new Gson().fromJson(Files.readString(Path.of("cases.json")), Case[].class))
            check(c);
    }
}
"""


def source(target: int) -> str:
    """Adapt the Java API calls to the client compiling the probe."""
    lookup = "createLookup" if target < compatibility.MODERN_STATE_VERSION else "createWorldLookup"
    if target < compatibility.BLOCK_BIOMES_VERSION:
        return JAVA % dict(lookup=lookup, stage="ChunkStatus.FULL", biome=(
            "return section.getNoiseBiome(x >> 2, (y & 15) >> 2, z >> 2);"))
    # When upgrading older chunks the game moves the original biome cells to
    # noise_biomes and defers per-block biome generation until the next stage.
    return JAVA % dict(lookup=lookup, stage=(
        f"version < {compatibility.BLOCK_BIOMES_VERSION} ? ChunkStatus.NOISE_BIOMES : ChunkStatus.FULL"),
        biome="""if (data.chunkStatus() == ChunkStatus.NOISE_BIOMES)
                return data.noiseBiomeChunk().getNoiseBiome(x >> 2, y >> 2, z >> 2);
            return section.getBiome(x, y & 15, z);""")


def verify(version: str, unity: Path | None = None) -> None:
    classpath, info = game_classpath(version)
    target = int(info["world_version"])
    if info["id"] != version or RELEASES.get(version, target) != target:
        raise ValueError(f"unexpected installed client {info['id']} (DataVersion {target})")
    with tempfile.TemporaryDirectory(prefix="voxel-reader-") as d:
        work = Path(d)
        cases = prepare(work, target, unity)
        (work / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        (work / "VerifySaves.java").write_text(source(target), encoding="utf-8")
        print(f"Checking {len(cases)} regions with Minecraft {version} (DataVersion {target})",
              flush=True)
        result = subprocess.run([JRE, "-Xmx2G", "-Djava.awt.headless=true", "-cp",
                                 os.pathsep.join(classpath), "VerifySaves.java", str(target)],
                                cwd=work, capture_output=True, text=True, timeout=600)
        if result.returncode or any(f"PASS {c['name']} (" not in result.stdout for c in cases):
            raise ValueError(f"Minecraft reader failed:\n{result.stdout[-3000:]}\n{result.stderr[-4000:]}")
        for line in result.stdout.splitlines():
            if "PASS " in line:
                print(line[line.index("PASS "):])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", default=compatibility.LATEST_GAME_VERSION,
                        help="installed client version, defaults to the last tested release")
    parser.add_argument("--unity", type=Path, help="Unity project where CurrentWorldCheck ran")
    args = parser.parse_args()
    try:
        verify(args.version, args.unity)
    except (OSError, NBTError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
