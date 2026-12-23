#!/usr/bin/env python3
"""Ask the game what it keeps of the block entities, item stacks and
entities craft writes, and vendor its answers, or nothing.

``heaton_voxel.craft.contents`` writes what a block entity or an entity
holds exactly as the game would store it: each kind's empty block entity,
read from the game at every DataVersion probed, with the intent laid over
it. This is where those empties, and every case of the corpus, are read.
It runs a single Java source file, ``ContentsProbe``, against each
installed jar through the launcher's own runtime (a full JDK), in a bare
bootstrap with no server: the game's own data pack binds the tags, the
lookup a world is made with binds the item components (as
``ReloadableServerResources`` binds them on a server), and every block
entity is loaded the way a chunk's is -- ``BlockEntity.loadStatic``'s body,
with a collector in its logging collector's place, so every problem the
game reports is kept beside its case -- and saved by
``saveWithFullMetadata``'s body the same way, which is what a chunk stores
but for the ``keepPacked`` its save adds. Where the two jars differ, the
run asks by reflection: the data pack is ``fullResources()`` where the game
has it and the vanilla pack itself where that is one, and the lookup is
``createWorldLookup`` or ``createLookup``, whichever the jar has.

**What one run asks a game**, from a request written as JSON
(:func:`make_request`) out of the corpus, ``fixtures/contents_cases.py``
(:func:`corpus_request`):

* ``kinds`` -- each block-entity type, on every block named for it that
  the game has: whether the type takes the block's default state
  (``isValid``), the empty case ``{id:<kind>}`` loaded and saved, then
  loaded and saved again, the block's fresh block entity saved
  (``newBlockEntity``), and for a container its size, whether it is a
  ``WorldlyContainer``, and whether every slot takes and gives one of each
  item the request names -- how a hopper's route meets it;
* ``cases`` and ``witnesses`` -- each given block entity loaded on its
  block and saved (``once``), loaded and saved again (``twice``), every
  problem reported on the way, and what a comparator reads of it where its
  kind gives a reading: a crafter's own count, a chiseled bookshelf's last
  slot and one, a lectern's page where it holds a book, any other
  container's fill;
* ``stacks`` -- each given stack read and written by ``ItemStack.CODEC``,
  and the most it holds;
* the plain sweep -- every item the game has, at 1 and at its most,
  written and read back;
* ``signals`` -- a container of a kind holding a total of one item, full
  stacks from slot 0 and the rest after, and what a comparator reads of it;
* ``fix`` -- the newest game alone: every older game's own save of each
  case, with the key its chunk save adds (``keepPacked``), put in a chunk
  of that game's DataVersion and turned by the newest game's chunk fixer
  the way ``ChunkMap`` turns a stored chunk -- the context
  ``getChunkDataFixContextTag`` gives it put under ``__context``, the
  fixer run, the context taken out after, as
  ``SimpleRegionStorage.upgradeChunkTag`` does -- then loaded and saved
  twice.

The games are asked one at a time, oldest first, each in a temporary
directory of its own, since the game writes its ``logs/`` into the
directory it runs in; the newest is asked last, with every older game's
answers for its fixer (:func:`ask_games`). An answer is read back whole
(:func:`read_answer`): every entry of the request answered once, in order,
under its own name, each holding exactly its fields. Unless
``--skip-entities``, the newest game is also asked about item frames,
minecarts, paintings, villagers and the animals of ``contents.LIVESTOCK``
-- a chicken, a cow and a sheep, each written as a fixed point, since its
``EggLayTime`` and ``variant`` are what the game would otherwise draw or
default -- inside its own test server, since an entity needs
a level to exist: the sweep kind ``entities`` of ``tools/gametest/Bench.java``, through
``game_harness.run`` (:func:`ask_entities`), whose answers name the driver
by its sha256.

**The gates** (:func:`judge`), each naming every fault it finds:

* C1, the games each run names; C2, its tags and item components bound;
* C3, every kind registered and taken by every block of it the game has,
  its slots ``block_facts``', its routed facts one on every block;
* C4, each kind's empty block entity a fixed point, alike on every block,
  ``contents``' own defaults the game's;
* C5, every block entity case: every key and value given kept, the save
  the kind's empty laid with what was given, a fixed point, no problem, and
  what a comparator reads ``signal()``'s;
* C6, every stack written as given, its most the item registry's, the
  plain sweep holding every item, the items each game has the registry's;
* C7, every comparator reading the static model's, and the least total
  each level is read at ``redstone.least_count``'s;
* C8, the newest game's fixer: what it makes of each older save a fixed
  point, and whether it is the newest game's own save of the case
  recorded as ``carried``, never refused;
* C9, every entity case as C5 holds a block entity, with its placement;
  each kind's template one over its empty cases; a cart's size shown;
* C10, every witness still showing what the refusal it backs guards
  against;
* C11, every section of the committed fixture, where it names the same
  games, coming out as it stands, but the driver's digest and the answers
  of the cases ``--replace`` names; a committed fixture not shaped as one,
  a committed fixture or ``contents_facts.py`` that is not UTF-8, or a
  ``--replace`` naming no committed case of these games, refused;
* C12, the composed module, run and handed to the values, giving back
  every case, and saying none of the words the word scan bars.

**Writing.** ``fixtures/contents.json`` (:func:`vendored`,
:func:`compose_fixture`) and ``heaton_voxel/craft/contents_facts.py``
(:func:`compose_facts`, from the fixture alone) are composed in memory and
written, the fixture first and ``contents_facts.py`` last, by
``tools/probe_block_shapes.py``'s ``write_all``, only when every gate
holds; a file already holding its composition is left alone
(:func:`conclude`). ``--check`` runs, gates and composes everything and
writes nothing, and exits 1 naming each file whose composition differs
from the file as it stands.

Usage::

    python tools/probe_contents.py --version 26.3 --version 26.2 [--check]
        [--skip-entities] [--replace NAME ...] [--keep]

Exit 0 when every file is as composed, written now or already so (with
``--check``, already so); 1 when refused, with every fault printed and
nothing written; 2 when the command line cannot run (fewer than two games,
two at one DataVersion, or one that is not installed).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import types
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import game_harness  # noqa: E402
from fixtures import contents_cases  # noqa: E402
from generate_block_defaults import JRE, game_classpath  # noqa: E402
from heaton_voxel.craft import (  # noqa: E402
    block_facts,
    block_registry,
    contents,
    item_registry,
)
from heaton_voxel.craft.redstone import container_strength, least_count  # noqa: E402
from heaton_voxel.nbt import NBTError, TagByte, TagCompound, TagInt, TagList  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from probe_block_shapes import write_all  # noqa: E402

# The Java half, a raw string so that its escapes stay Java's.
PROBE = r"""import java.io.PrintWriter;
import java.io.StringWriter;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import java.util.TreeSet;
import java.util.function.BooleanSupplier;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DynamicOps;

import net.minecraft.SharedConstants;
import net.minecraft.WorldVersion;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.component.DataComponentInitializers;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.data.registries.VanillaRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.Tag;
import net.minecraft.nbt.TagParser;
import net.minecraft.resources.Identifier;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.server.packs.PackResources;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.util.ProblemReporter;
import net.minecraft.util.datafix.DataFixTypes;
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.world.Container;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.entity.ChiseledBookShelfBlockEntity;
import net.minecraft.world.level.block.entity.CrafterBlockEntity;
import net.minecraft.world.level.block.entity.LecternBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.storage.SimpleRegionStorage;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;

/**
 * What one game keeps of the block entities and item stacks it is given,
 * with no server: a request read from the first argument, the answer
 * written to the second, or the reason it could not be, in a file beside
 * the answer named for it with ".failed" (the game owns stdout).
 */
public class ContentsProbe {
    /** The answer's writer: every null kept, and nothing escaped that JSON leaves plain. */
    static final Gson JSON = new GsonBuilder().disableHtmlEscaping().serializeNulls().create();

    static HolderLookup.Provider lookup;
    static DynamicOps<Tag> ops;
    /** BlockEntity.TYPE_CODEC, which loadStatic reads a block entity's id with. */
    static Codec<BlockEntityType<?>> typeCodec;
    /** This game's DataVersion: the fixer's target, as ChunkMap.upgradeChunkTag's. */
    static int current;

    public static void main(String[] args) {
        String answerPath = args[1];
        JsonObject request = null;
        try {
            request = JsonParser.parseString(
                Files.readString(Path.of(args[0]), StandardCharsets.UTF_8)).getAsJsonObject();
        } catch (Throwable thrown) {
            fail(answerPath, "the request does not read: " + trace(thrown));
        }
        try {
            JsonObject bootstrap = bootstrap();
            WorldVersion version = SharedConstants.getCurrentVersion();
            current = version.dataVersion().version();
            JsonObject answer = new JsonObject();
            answer.addProperty("game", version.id());
            answer.addProperty("data_version", current);
            answer.add("bootstrap", bootstrap);
            answer.add("kinds", kinds(request.getAsJsonArray("kinds")));
            answer.add("cases", roundTrips(request.getAsJsonArray("cases")));
            answer.add("stacks", stacks(request.getAsJsonArray("stacks")));
            answer.add("plain_stacks", plainStacks());
            answer.add("signals", signals(request.getAsJsonArray("signals")));
            answer.add("witnesses", roundTrips(request.getAsJsonArray("witnesses")));
            answer.add("fix", fixes(request.getAsJsonArray("fix")));
            Files.writeString(Path.of(answerPath), JSON.toJson(answer), StandardCharsets.UTF_8);
        } catch (Throwable thrown) {
            fail(answerPath, trace(thrown));
        }
        System.exit(0);
    }

    // ------------------------------------------------------------ the game

    /**
     * The game made ready as a server makes it, with no server: the tags
     * out of its own data pack (fullResources() where VanillaPackResources
     * has it, as in 26.3, and the pack itself where it is one, as in 26.2),
     * the lookup a world is made with (createWorldLookup in 26.3,
     * createLookup in 26.2), and the item components bound on that lookup,
     * as ReloadableServerResources binds them: without them no ItemStack
     * reads ("Components not bound yet").
     */
    @SuppressWarnings("unchecked")
    static JsonObject bootstrap() throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        JsonObject said = new JsonObject();
        Object vanilla = ServerPacksSource.createVanillaPackSource();
        Method full = publicMethod(vanilla.getClass(), "fullResources");
        Object pack = full != null ? full.invoke(vanilla) : vanilla;
        said.addProperty("pack", full != null ? "fullResources" : "the pack itself");
        MultiPackResourceManager resources = new MultiPackResourceManager(
            PackType.SERVER_DATA, List.of((PackResources) pack));
        int registries = 0;
        int tags = 0;
        for (Registry.PendingTags<?> pending : TagLoader.loadTagsForExistingRegistries(
                resources, RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY))) {
            registries++;
            tags += pending.size();
            pending.apply();
        }
        said.addProperty("tag_registries", registries);
        said.addProperty("tags", tags);
        Method made = publicMethod(VanillaRegistries.class, "createWorldLookup");
        if (made == null)
            made = publicMethod(VanillaRegistries.class, "createLookup");
        if (made == null)
            throw new IllegalStateException(
                "VanillaRegistries has neither createWorldLookup nor createLookup");
        lookup = (HolderLookup.Provider) made.invoke(null);
        said.addProperty("lookup", made.getName());
        List<DataComponentInitializers.PendingComponents<?>> components =
            BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup);
        for (DataComponentInitializers.PendingComponents<?> pending : components)
            pending.apply();
        said.addProperty("component_sets", components.size());
        ops = lookup.createSerializationContext(NbtOps.INSTANCE);
        Field codec = BlockEntity.class.getDeclaredField("TYPE_CODEC");
        codec.setAccessible(true);
        typeCodec = (Codec<BlockEntityType<?>>) codec.get(null);
        return said;
    }

    /** A public method taking no argument, or null where the class has none by that name. */
    static Method publicMethod(Class<?> owner, String name) {
        try {
            return owner.getMethod(name);
        } catch (NoSuchMethodException absent) {
            return null;
        }
    }

    /** A block refused where the game has none by the id (its registry would answer air). */
    static Block block(String id) {
        Identifier key = Identifier.parse(id);
        if (!BuiltInRegistries.BLOCK.containsKey(key))
            throw new IllegalArgumentException("the game has no block " + id);
        return BuiltInRegistries.BLOCK.getValue(key);
    }

    static Item item(String id) {
        Identifier key = Identifier.parse(id);
        if (!BuiltInRegistries.ITEM.containsKey(key))
            throw new IllegalArgumentException("the game has no item " + id);
        return BuiltInRegistries.ITEM.getValue(key);
    }

    static BlockEntityType<?> type(String kind) {
        Identifier key = Identifier.parse(kind);
        if (!BuiltInRegistries.BLOCK_ENTITY_TYPE.containsKey(key))
            throw new IllegalArgumentException("the game has no block entity type " + kind);
        return BuiltInRegistries.BLOCK_ENTITY_TYPE.getValue(key);
    }

    static String typeName(BlockEntity entity) {
        return BuiltInRegistries.BLOCK_ENTITY_TYPE.getKey(entity.getType()).toString();
    }

    /** Why a block entity was not made or loaded, as loadStatic would log it and give null. */
    static final class Skipped extends RuntimeException {
        Skipped(String why) {
            super(why);
        }
    }

    /**
     * A block entity loaded as BlockEntity.loadStatic loads one (javap, 26.3
     * and 26.2): its type read from "id" by TYPE_CODEC, made on the state at
     * the origin, and loaded through TagValueInput -- with a Collector in
     * the ScopedCollector's place, so every problem the game reports lands
     * in {@code problems}. Where loadStatic would log and give null, this
     * throws Skipped saying why.
     */
    static BlockEntity load(BlockState state, CompoundTag tag, List<String> problems) {
        BlockEntityType<?> type = tag.read("id", typeCodec).orElse(null);
        if (type == null)
            throw new Skipped("the game skips a block entity whose id it has no type by: "
                              + tag.get("id"));
        BlockEntity made;
        try {
            made = type.create(BlockPos.ZERO, state);
        } catch (Throwable thrown) {
            throw new Skipped("the game makes no " + tag.get("id") + " on " + state + ": "
                              + said(thrown));
        }
        ProblemReporter.Collector collector = new ProblemReporter.Collector(made.problemPath());
        try {
            made.loadWithComponents(TagValueInput.create(collector, lookup, tag));
        } catch (Throwable thrown) {
            report(collector, "load", problems);
            throw new Skipped("the game fails to load it: " + said(thrown));
        }
        report(collector, "load", problems);
        return made;
    }

    /**
     * A block entity saved as saveWithFullMetadata(Provider) saves one
     * (javap, 26.3 and 26.2), with a Collector in its ScopedCollector's
     * place: saveAdditional, its components (written even when empty), its
     * id and x, y, z.
     */
    static CompoundTag save(BlockEntity entity, List<String> problems, String stage) {
        ProblemReporter.Collector collector = new ProblemReporter.Collector(entity.problemPath());
        TagValueOutput output = TagValueOutput.createWithContext(collector, lookup);
        entity.saveWithFullMetadata(output);
        CompoundTag saved = output.buildResult();
        report(collector, stage, problems);
        return saved;
    }

    static void report(ProblemReporter.Collector collector, String stage, List<String> problems) {
        collector.forEach((path, problem) ->
            problems.add(stage + " " + path + ": " + problem.description()));
    }

    /**
     * {@code given} loaded on {@code state} and saved ("once" and its
     * "type"), and that loaded and saved again ("twice"), the problems of
     * each round kept apart; the block entity first loaded is returned.
     */
    static BlockEntity roundTrip(BlockState state, CompoundTag given, JsonObject answer,
                                 List<String> problems, List<String> again) {
        BlockEntity first = load(state, given.copy(), problems);
        CompoundTag once = save(first, problems, "save");
        answer.addProperty("type", typeName(first));
        answer.addProperty("once", once.toString());
        BlockEntity second = load(state, once.copy(), again);
        answer.addProperty("twice", save(second, again, "save").toString());
        return first;
    }

    /**
     * What a comparator reads of a block entity, where its kind gives a
     * reading: a crafter its own count (CrafterBlock.getAnalogOutputSignal),
     * a chiseled bookshelf its last slot and one
     * (ChiseledBookShelfBlock.getAnalogOutputSignal), a lectern holding a
     * book its page (LecternBlockEntity.getRedstoneSignal, which
     * LecternBlock.getAnalogOutputSignal gives where the state has a book;
     * null for a lectern with none), any other container its fill
     * (AbstractContainerMenu.getRedstoneSignalFromBlockEntity); null for
     * any other kind (javap, 26.3 and 26.2).
     */
    static Integer reading(BlockEntity entity) {
        if (entity instanceof CrafterBlockEntity crafter)
            return crafter.getRedstoneSignal();
        if (entity instanceof LecternBlockEntity lectern)
            return lectern.hasBook() ? lectern.getRedstoneSignal() : null;
        if (entity instanceof ChiseledBookShelfBlockEntity shelf)
            return shelf.getLastInteractedSlot() + 1;
        if (entity instanceof Container)
            return AbstractContainerMenu.getRedstoneSignalFromBlockEntity(entity);
        return null;
    }

    // ------------------------------------------------------------ the asks

    /**
     * For each kind: whether the game has the type, and on every block named
     * for it, whether the game has the block, whether the type takes its
     * default state, the empty case {id:<kind>} round-tripped, the block's
     * fresh block entity saved, and for a container its size and how it
     * takes part in a route (routed).
     */
    static JsonArray kinds(JsonArray asked) {
        JsonArray out = new JsonArray();
        for (JsonElement element : asked) {
            JsonObject entry = element.getAsJsonObject();
            String kind = entry.get("kind").getAsString();
            JsonArray items = entry.getAsJsonArray("items");
            JsonObject answer = new JsonObject();
            answer.addProperty("kind", kind);
            BlockEntityType<?> type = null;
            try {
                type = type(kind);
            } catch (Throwable absent) {
            }
            answer.addProperty("registered", type != null);
            JsonArray blocks = new JsonArray();
            for (JsonElement name : entry.getAsJsonArray("blocks"))
                blocks.add(kindBlock(kind, type, name.getAsString(), items));
            answer.add("blocks", blocks);
            out.add(answer);
        }
        return out;
    }

    /**
     * How a container takes part in a hopper's route: whether it is a
     * WorldlyContainer, whose sides decide what goes in and out, and
     * whether every slot takes (canPlaceItem) and gives (canTakeItem) one of
     * each item named. A slot gives to a hopper, as
     * HopperBlockEntity.canTakeItemFromContainer asks it (javap, 26.3).
     * Each call is asked on its own: one that refuses settles the fact as
     * false, and one the bare game cannot answer -- 26.2's furnaces ask the
     * level's fuel table, and there is no level -- leaves it null unless a
     * refusal settles it, its reason kept in "unanswered".
     */
    static void routed(Container container, JsonArray items, JsonObject answer) {
        answer.addProperty("worldly", container instanceof WorldlyContainer);
        BlockState hopper = block("minecraft:hopper").defaultBlockState();
        Container taker = (Container) type("minecraft:hopper").create(BlockPos.ZERO, hopper);
        List<String> unanswered = new ArrayList<>();
        Boolean takes = Boolean.TRUE;
        Boolean gives = Boolean.TRUE;
        for (JsonElement id : items) {
            Item item = item(id.getAsString());
            for (int slot = 0; slot < container.getContainerSize(); slot++) {
                final int at = slot;
                String what = "slot " + slot + " " + id.getAsString();
                takes = asked(takes, () -> container.canPlaceItem(at, new ItemStack(item, 1)),
                              unanswered, "takes " + what);
                gives = asked(gives, () -> container.canTakeItem(taker, at, new ItemStack(item, 1)),
                              unanswered, "gives " + what);
            }
        }
        answer.addProperty("takes", takes);
        answer.addProperty("gives", gives);
        answer.add("unanswered", texts(unanswered));
    }

    /**
     * A fact asked once more: false stays false, a call that refuses makes
     * it false, and a call that throws makes it null, its reason kept.
     */
    static Boolean asked(Boolean sofar, BooleanSupplier call, List<String> unanswered,
                         String what) {
        if (Boolean.FALSE.equals(sofar))
            return sofar;
        try {
            return call.getAsBoolean() ? sofar : Boolean.FALSE;
        } catch (Throwable thrown) {
            unanswered.add(what + ": " + said(thrown));
            return null;
        }
    }

    static JsonObject kindBlock(String kind, BlockEntityType<?> type, String name,
                                JsonArray items) {
        JsonObject answer = blank("block", name, "present", "is_valid", "once", "twice",
                                  "problems", "problems_twice", "fresh", "fresh_type",
                                  "slots", "worldly", "takes", "gives", "unanswered",
                                  "error");
        List<String> problems = new ArrayList<>();
        List<String> again = new ArrayList<>();
        answer.addProperty("present", false);
        answer.add("unanswered", new JsonArray());
        try {
            Identifier key = Identifier.parse(name);
            boolean present = BuiltInRegistries.BLOCK.containsKey(key);
            answer.addProperty("present", present);
            if (present && type == null)
                answer.addProperty("error", "the game has no block entity type " + kind);
            if (present && type != null) {
                Block block = BuiltInRegistries.BLOCK.getValue(key);
                BlockState state = block.defaultBlockState();
                answer.addProperty("is_valid", type.isValid(state));
                if (block instanceof EntityBlock maker) {
                    BlockEntity fresh = maker.newBlockEntity(BlockPos.ZERO, state);
                    if (fresh != null) {
                        answer.addProperty("fresh", save(fresh, problems, "fresh save").toString());
                        answer.addProperty("fresh_type", typeName(fresh));
                    }
                }
                CompoundTag empty = new CompoundTag();
                empty.putString("id", kind);
                JsonObject trip = new JsonObject();
                BlockEntity first = roundTrip(state, empty, trip, problems, again);
                answer.add("once", trip.get("once"));
                answer.add("twice", trip.get("twice"));
                if (first instanceof Container container) {
                    answer.addProperty("slots", container.getContainerSize());
                    routed(container, items, answer);
                }
            }
        } catch (Throwable thrown) {
            answer.addProperty("error", said(thrown));
        }
        answer.add("problems", texts(problems));
        answer.add("problems_twice", texts(again));
        return answer;
    }

    /** Each case or witness loaded on its block, saved twice, and read by a comparator. */
    static JsonArray roundTrips(JsonArray asked) {
        JsonArray out = new JsonArray();
        for (JsonElement element : asked) {
            JsonObject entry = element.getAsJsonObject();
            JsonObject answer = blank("name", entry.get("name").getAsString(), "type", "once",
                                      "twice", "problems", "problems_twice", "signal", "error");
            List<String> problems = new ArrayList<>();
            List<String> again = new ArrayList<>();
            try {
                BlockState state = block(entry.get("block").getAsString()).defaultBlockState();
                CompoundTag given = TagParser.parseCompoundFully(entry.get("given").getAsString());
                BlockEntity first = roundTrip(state, given, answer, problems, again);
                answer.addProperty("signal", reading(first));
            } catch (Throwable thrown) {
                answer.addProperty("error", said(thrown));
            }
            answer.add("problems", texts(problems));
            answer.add("problems_twice", texts(again));
            out.add(answer);
        }
        return out;
    }

    /** Each stack read by ItemStack.CODEC, written again, and the most it holds. */
    static JsonArray stacks(JsonArray asked) {
        JsonArray out = new JsonArray();
        for (JsonElement element : asked) {
            JsonObject entry = element.getAsJsonObject();
            JsonObject answer = blank("name", entry.get("name").getAsString(), "once", "max",
                                      "error");
            try {
                CompoundTag given = TagParser.parseCompoundFully(entry.get("given").getAsString());
                ItemStack stack = ItemStack.CODEC.parse(ops, given).getOrThrow();
                Tag written = ItemStack.CODEC.encodeStart(ops, stack).getOrThrow();
                answer.addProperty("once", written.toString());
                answer.addProperty("max", stack.getMaxStackSize());
            } catch (Throwable thrown) {
                answer.addProperty("error", said(thrown));
            }
            out.add(answer);
        }
        return out;
    }

    /**
     * Every item the game has but its registry's default (the empty
     * stack's), at 1 and at its most: written by ItemStack.CODEC as
     * {count:N,id:"..."} and read back to a stack that matches. How many
     * were asked and held, the first five faults, and each item's most.
     */
    static JsonObject plainStacks() {
        TreeSet<String> ids = new TreeSet<>();
        for (Identifier key : BuiltInRegistries.ITEM.keySet())
            ids.add(key.toString());
        String empty = BuiltInRegistries.ITEM.getDefaultKey().toString();
        int asked = 0;
        int held = 0;
        List<String> faults = new ArrayList<>();
        JsonObject maxima = new JsonObject();
        for (String id : ids) {
            if (id.equals(empty))
                continue;
            asked++;
            boolean holds = true;
            try {
                Item item = BuiltInRegistries.ITEM.getValue(Identifier.parse(id));
                int most = new ItemStack(item, 1).getMaxStackSize();
                maxima.addProperty(id, most);
                for (int count : most == 1 ? new int[] {1} : new int[] {1, most}) {
                    ItemStack stack = new ItemStack(item, count);
                    Tag written = ItemStack.CODEC.encodeStart(ops, stack).getOrThrow();
                    ItemStack back = ItemStack.CODEC.parse(ops, written).getOrThrow();
                    String plain = "{count:" + count + ",id:\"" + id + "\"}";
                    if (!written.toString().equals(plain) || !ItemStack.matches(stack, back)) {
                        holds = false;
                        if (faults.size() < 5)
                            faults.add(id + " at " + count + " is written " + written);
                    }
                }
            } catch (Throwable thrown) {
                holds = false;
                if (faults.size() < 5)
                    faults.add(id + ": " + said(thrown));
            }
            if (holds)
                held++;
        }
        JsonObject answer = new JsonObject();
        answer.addProperty("asked", asked);
        answer.addProperty("held", held);
        answer.add("faults", texts(faults));
        answer.add("maxima", maxima);
        return answer;
    }

    /**
     * A fresh container of each row's kind holding the row's total of its
     * item -- full stacks from slot 0, then the rest, a full stack being
     * what the container takes of the item in a slot
     * (Container.getMaxStackSize(ItemStack)) -- and what a comparator reads
     * of it.
     */
    static JsonArray signals(JsonArray asked) {
        JsonArray out = new JsonArray();
        for (JsonElement element : asked) {
            JsonObject entry = element.getAsJsonObject();
            JsonObject answer = blank("name", entry.get("name").getAsString(), "laid", "full",
                                      "signal", "error");
            try {
                String kind = entry.get("kind").getAsString();
                BlockState state = block(entry.get("block").getAsString()).defaultBlockState();
                BlockEntity made = type(kind).create(BlockPos.ZERO, state);
                if (!(made instanceof Container container))
                    throw new IllegalArgumentException(kind + " holds no items");
                Item item = item(entry.get("item").getAsString());
                int total = entry.get("total").getAsInt();
                int full = container.getMaxStackSize(new ItemStack(item, 1));
                if (total < 0 || total > full * container.getContainerSize())
                    throw new IllegalArgumentException(
                        kind + " holds 0 to " + full * container.getContainerSize() + " of "
                        + entry.get("item").getAsString() + ", not " + total);
                JsonArray laid = new JsonArray();
                int slot = 0;
                for (int left = total; left > 0; slot++) {
                    int count = Math.min(full, left);
                    container.setItem(slot, new ItemStack(item, count));
                    JsonArray pair = new JsonArray();
                    pair.add(slot);
                    pair.add(count);
                    laid.add(pair);
                    left -= count;
                }
                answer.add("laid", laid);
                answer.addProperty("full", full);
                answer.addProperty("signal",
                                   AbstractContainerMenu.getRedstoneSignalFromBlockEntity(made));
            } catch (Throwable thrown) {
                answer.addProperty("error", said(thrown));
            }
            out.add(answer);
        }
        return out;
    }

    /**
     * Each group of an older game's saves turned into this game's, the way
     * ChunkMap.upgradeChunkTag turns a stored chunk (javap, 26.3): the
     * context getChunkDataFixContextTag gives it -- an overworld chunk of a
     * noise generator's world -- put under __context
     * (SimpleRegionStorage.injectDatafixingContext), the chunk fixer run
     * from the group's DataVersion to this game's, and the context taken
     * out after, as SimpleRegionStorage.upgradeChunkTag does.
     */
    static JsonArray fixes(JsonArray asked) {
        JsonArray out = new JsonArray();
        for (JsonElement element : asked) {
            JsonObject group = element.getAsJsonObject();
            int from = group.get("from").getAsInt();
            JsonObject answer = new JsonObject();
            answer.addProperty("from", from);
            answer.addProperty("to", current);
            answer.add("context", JsonNull.INSTANCE);
            JsonArray cases = new JsonArray();
            answer.add("cases", cases);
            answer.add("error", JsonNull.INSTANCE);
            try {
                if (from >= current)
                    throw new IllegalArgumentException(
                        "the fixer turns an older DataVersion into this game's " + current
                        + ", and " + from + " is not older");
                CompoundTag context = ChunkMap.getChunkDataFixContextTag(
                    Level.OVERWORLD,
                    Optional.ofNullable(BuiltInRegistries.CHUNK_GENERATOR.getKey(
                        NoiseBasedChunkGenerator.CODEC)));
                answer.addProperty("context", context.toString());
                for (JsonElement asks : group.getAsJsonArray("cases"))
                    cases.add(fix(from, context, asks.getAsJsonObject()));
            } catch (Throwable thrown) {
                answer.addProperty("error", said(thrown));
            }
            out.add(answer);
        }
        return out;
    }

    static JsonObject fix(int from, CompoundTag context, JsonObject entry) {
        JsonObject answer = blank("name", entry.get("name").getAsString(), "fixed", "type",
                                  "once", "twice", "problems", "problems_twice", "signal",
                                  "error");
        List<String> problems = new ArrayList<>();
        List<String> again = new ArrayList<>();
        try {
            BlockState state = block(entry.get("block").getAsString()).defaultBlockState();
            // What the older game stored: its own save, with the key its
            // chunk save adds (LevelChunk.getBlockEntityNbtForSaving).
            CompoundTag stored = TagParser.parseCompoundFully(entry.get("stored").getAsString());
            stored.putBoolean("keepPacked", false);
            CompoundTag chunk = TagParser.parseCompoundFully(
                "{DataVersion:" + from + ",xPos:0,zPos:0,yPos:-4,Status:\"minecraft:full\","
                + "sections:[],block_entities:[]}");
            ListTag entities = new ListTag();
            entities.add(stored);
            chunk.put("block_entities", entities);
            SimpleRegionStorage.injectDatafixingContext(chunk, context.copy());
            CompoundTag upgraded = DataFixTypes.CHUNK.update(
                DataFixers.getDataFixer(), chunk, from, current);
            upgraded.remove("__context");
            ListTag turned = (ListTag) upgraded.get("block_entities");
            if (turned == null || turned.size() != 1)
                throw new IllegalStateException("the fixer left "
                    + (turned == null ? "no" : String.valueOf(turned.size()))
                    + " block entities where it was given one");
            CompoundTag fixed = (CompoundTag) turned.get(0);
            answer.addProperty("fixed", fixed.toString());
            BlockEntity first = roundTrip(state, fixed, answer, problems, again);
            answer.addProperty("signal", reading(first));
        } catch (Throwable thrown) {
            answer.addProperty("error", said(thrown));
        }
        answer.add("problems", texts(problems));
        answer.add("problems_twice", texts(again));
        return answer;
    }

    // ------------------------------------------------------------ the answer

    /**
     * An answer holding its name and every other field null, so that each
     * answer lists its fields in one order.
     */
    static JsonObject blank(String key, String value, String... fields) {
        JsonObject answer = new JsonObject();
        answer.addProperty(key, value);
        for (String field : fields)
            answer.add(field, JsonNull.INSTANCE);
        return answer;
    }

    /** Lines in sorted order, so an answer is a function of what was asked. */
    static JsonArray texts(List<String> lines) {
        List<String> sorted = new ArrayList<>(lines);
        Collections.sort(sorted);
        JsonArray out = new JsonArray();
        for (String line : sorted)
            out.add(line);
        return out;
    }

    /** An exception's words, each cause's after it. */
    static String said(Throwable thrown) {
        StringBuilder text = new StringBuilder(String.valueOf(thrown));
        for (Throwable cause = thrown.getCause(); cause != null && cause != thrown;
             cause = cause.getCause())
            text.append(" <- ").append(cause);
        return text.toString();
    }

    static String trace(Throwable thrown) {
        StringWriter out = new StringWriter();
        thrown.printStackTrace(new PrintWriter(out));
        String text = out.toString();
        return text.length() > 4000 ? text.substring(0, 4000) : text;
    }

    static void fail(String answerPath, String why) {
        try {
            Files.writeString(Path.of(answerPath + ".failed"), why + "\n", StandardCharsets.UTF_8);
        } catch (Throwable ignored) {
        }
        System.exit(3);
    }
}
"""

# --------------------------------------------------------------------------
# What the probe raises
# --------------------------------------------------------------------------


class GameFailed(Exception):
    """A game's run that gave no answer to read: the Java run failed, the
    game side refused in its own words, or the answer does not fit the
    request it answers."""


class Refusal(Exception):
    """A refusal that ends the run before anything is written (exit 1)."""


class Usage(Exception):
    """A command line the probe cannot run (exit 2)."""


# --------------------------------------------------------------------------
# The request
# --------------------------------------------------------------------------

#: Every section of a request, in the order the Java answers it, with the
#: fields each entry holds and each field's type. ``kinds`` names a
#: block-entity type, every block it is read on and the items every slot of
#: a container of it is asked to take and give; ``cases`` and
#: ``witnesses`` a block entity given as SNBT and the block it is loaded on;
#: ``stacks`` a stack given as SNBT; ``signals`` a container's kind, its
#: block, an item and how many of it; ``fix`` an older game's DataVersion
#: and its saves, each as :data:`FIX_CASE`.
REQUEST = {
    "kinds": (("kind", str), ("blocks", list), ("items", list)),
    "cases": (("name", str), ("kind", str), ("block", str), ("given", str)),
    "stacks": (("name", str), ("given", str)),
    "signals": (("name", str), ("kind", str), ("block", str), ("item", str),
                ("total", int)),
    "witnesses": (("name", str), ("block", str), ("given", str)),
    "fix": (("from", int), ("cases", list)),
}

#: The fields of each save a ``fix`` group hands the newest game's fixer:
#: the case it answers, the block it is loaded on, and the older game's own
#: save of it.
FIX_CASE = (("name", str), ("block", str), ("stored", str))

#: The field that names an entry of each section, which its answer repeats.
KEYS = {"kinds": "kind", "cases": "name", "stacks": "name", "signals": "name",
        "witnesses": "name", "fix": "from"}

_TYPE_WORDS = {str: "text", int: "a whole number", list: "a list"}


def _entry(where: str, entry, fields) -> dict:
    """``entry`` copied as a dict holding exactly ``fields``, each of its
    type (``True`` is no whole number here), or a :class:`Refusal` naming
    ``where`` and what is wrong."""
    wanted = [name for name, _ in fields]
    if not isinstance(entry, dict):
        raise Refusal(f"{where} is a mapping of {', '.join(wanted)}, not {entry!r}")
    if set(entry) != set(wanted):
        missing = [name for name in wanted if name not in entry]
        extra = sorted(str(name) for name in entry if name not in wanted)
        raise Refusal(f"{where} holds {', '.join(wanted)}"
                      + (f"; it lacks {', '.join(missing)}" if missing else "")
                      + (f"; it also holds {', '.join(extra)}" if extra else ""))
    copied = {}
    for name, kind in fields:
        value = entry[name]
        if not isinstance(value, kind) or isinstance(value, bool):
            raise Refusal(f"{where}: {name} is {_TYPE_WORDS[kind]}, not {value!r}")
        copied[name] = list(value) if kind is list else value
    return copied


def _unique(where: str, names) -> None:
    seen = set()
    for name in names:
        if name in seen:
            raise Refusal(f"{where} names {name!r} twice: an answer is matched to "
                          f"what it answers by its name")
        seen.add(name)


def make_request(*, kinds=(), cases=(), stacks=(), signals=(), witnesses=(),
                 fix=()) -> dict:
    """A request for one game's run: every section of :data:`REQUEST`, each
    a list of entries, each entry a mapping holding exactly its section's
    fields, each of its type; no two entries of a section under one name,
    since the name is how an answer is matched to what it answers; a kind
    read on at least one block and asked of at least one item, each named
    once; a total no smaller than 0. :class:`Refusal` names the first entry
    that is not so."""
    given = {"kinds": kinds, "cases": cases, "stacks": stacks, "signals": signals,
             "witnesses": witnesses, "fix": fix}
    request = {}
    for section, fields in REQUEST.items():
        entries = [_entry(f"{section} entry {index}", entry, fields)
                   for index, entry in enumerate(given[section])]
        _unique(section, [entry[KEYS[section]] for entry in entries])
        for entry in entries:
            where = f"{section} {entry[KEYS[section]]}"
            if section == "kinds":
                if not entry["blocks"]:
                    raise Refusal(f"{where} is read on no block: name at least one")
                for block in entry["blocks"]:
                    if not isinstance(block, str):
                        raise Refusal(f"{where}: a block is an id, not {block!r}")
                _unique(f"{where}'s blocks", entry["blocks"])
                if not entry["items"]:
                    raise Refusal(f"{where} asks its slots of no item: name at least one")
                for item in entry["items"]:
                    if not isinstance(item, str):
                        raise Refusal(f"{where}: an item is an id, not {item!r}")
                _unique(f"{where}'s items", entry["items"])
            elif section == "signals" and entry["total"] < 0:
                raise Refusal(f"{where}: a container holds 0 items or more, "
                              f"not {entry['total']}")
            elif section == "fix":
                entry["cases"] = [_entry(f"{where}, case {index}", case, FIX_CASE)
                                  for index, case in enumerate(entry["cases"])]
                _unique(where, [case["name"] for case in entry["cases"]])
        request[section] = entries
    return request


def request_text(request: dict) -> str:
    """The request as the Java run reads it: JSON, UTF-8, a newline last."""
    return json.dumps(request, indent=1, ensure_ascii=False) + "\n"


def fix_group(data_version: int, request: dict, answer: dict) -> dict:
    """The newest game's fixer asks for one older game: each case that game
    answered, its own save of it (``once``) on the block the case names. A
    case it gave no save of is left out: the refusal is the older game's,
    and the gates name it there."""
    blocks = {case["name"]: case["block"] for case in request["cases"]}
    return {"from": data_version,
            "cases": [{"name": said["name"], "block": blocks[said["name"]],
                       "stored": said["once"]}
                      for said in answer["cases"] if said["once"] is not None]}


# --------------------------------------------------------------------------
# The answer
# --------------------------------------------------------------------------

# What a field of an answer holds.
_FLAG = "true or false"
_FLAG_OR_NONE = "true, false or null"
_TEXT = "text"
_TEXT_OR_NONE = "text or null"
_COUNT = "a whole number"
_COUNT_OR_NONE = "a whole number or null"
_TEXTS = "a list of text"
_LIST = "a list"
_MAPPING = "a mapping"
_PAIRS_OR_NONE = "a list of [slot, count] pairs, or null"

#: The fields of a block entity's round trip: the type the game made, its
#: save and its save of that, the problems of each round, the comparator's
#: reading where the kind gives one, and why it was not made where it was
#: not.
_ROUND_TRIP = {"type": _TEXT_OR_NONE, "once": _TEXT_OR_NONE, "twice": _TEXT_OR_NONE,
               "problems": _TEXTS, "problems_twice": _TEXTS,
               "signal": _COUNT_OR_NONE, "error": _TEXT_OR_NONE}

#: The fields of each answer, by section, and what each holds.
ANSWER = {
    "kinds": {"kind": _TEXT, "registered": _FLAG, "blocks": _LIST},
    "cases": {"name": _TEXT, **_ROUND_TRIP},
    "stacks": {"name": _TEXT, "once": _TEXT_OR_NONE, "max": _COUNT_OR_NONE,
               "error": _TEXT_OR_NONE},
    "signals": {"name": _TEXT, "laid": _PAIRS_OR_NONE, "full": _COUNT_OR_NONE,
                "signal": _COUNT_OR_NONE, "error": _TEXT_OR_NONE},
    "witnesses": {"name": _TEXT, **_ROUND_TRIP},
    "fix": {"from": _COUNT, "to": _COUNT, "context": _TEXT_OR_NONE, "cases": _LIST,
            "error": _TEXT_OR_NONE},
}

#: The fields of each block a ``kinds`` answer reads its kind on: a
#: container's block entity also says whether it is a ``WorldlyContainer``
#: and whether every slot takes and gives each item asked -- null for one
#: that is no container, and for a fact no slot refused that some call
#: could not answer, whose reasons ``unanswered`` keeps.
KIND_BLOCK = {"block": _TEXT, "present": _FLAG, "is_valid": _FLAG_OR_NONE,
              "once": _TEXT_OR_NONE, "twice": _TEXT_OR_NONE, "problems": _TEXTS,
              "problems_twice": _TEXTS, "fresh": _TEXT_OR_NONE,
              "fresh_type": _TEXT_OR_NONE, "slots": _COUNT_OR_NONE,
              "worldly": _FLAG_OR_NONE, "takes": _FLAG_OR_NONE, "gives": _FLAG_OR_NONE,
              "unanswered": _TEXTS, "error": _TEXT_OR_NONE}

#: The fields of each save a ``fix`` answer turned: the fixer's output, then
#: its round trip.
FIX_ANSWER = {"name": _TEXT, "fixed": _TEXT_OR_NONE, **_ROUND_TRIP}

#: The answer's own fields: the game and DataVersion it names, how it was
#: made ready, and the plain sweep, beside one list a section.
HEADER = {"game": _TEXT, "data_version": _COUNT, "bootstrap": _MAPPING,
          "plain_stacks": _MAPPING}

#: How the game was made ready: which data pack and lookup call answered,
#: how many registries' tags and how many tags were bound, and how many
#: component sets.
BOOTSTRAP = {"pack": _TEXT, "lookup": _TEXT, "tag_registries": _COUNT, "tags": _COUNT,
             "component_sets": _COUNT}

#: The plain sweep: items asked and held, the first five faults, and each
#: item's most in one stack.
PLAIN = {"asked": _COUNT, "held": _COUNT, "faults": _TEXTS, "maxima": _MAPPING}


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _holds(value, kind: str) -> bool:
    """Whether ``value`` is what a field of ``kind`` holds."""
    if value is None:
        return kind.endswith("null")
    if kind in (_FLAG, _FLAG_OR_NONE):
        return isinstance(value, bool)
    if kind in (_TEXT, _TEXT_OR_NONE):
        return isinstance(value, str)
    if kind in (_COUNT, _COUNT_OR_NONE):
        return _whole(value)
    if kind == _TEXTS:
        return isinstance(value, list) and all(isinstance(line, str) for line in value)
    if kind == _LIST:
        return isinstance(value, list)
    if kind == _MAPPING:
        return isinstance(value, dict)
    if kind == _PAIRS_OR_NONE:
        return isinstance(value, list) and all(
            isinstance(pair, list) and len(pair) == 2 and all(map(_whole, pair))
            for pair in value)
    raise AssertionError(kind)


def _fields(where: str, value, table: dict) -> None:
    """``value`` a mapping holding exactly the fields of ``table``, each what
    its kind says, or :class:`GameFailed` naming ``where`` and the field."""
    if not isinstance(value, dict):
        raise GameFailed(f"{where} is no mapping: {value!r}")
    missing = [name for name in table if name not in value]
    extra = sorted(name for name in value if name not in table)
    if missing or extra:
        raise GameFailed(f"{where}: the Java and this reader disagree on its fields"
                         + (f"; it lacks {', '.join(missing)}" if missing else "")
                         + (f"; it also holds {', '.join(extra)}" if extra else ""))
    for name, kind in table.items():
        if not _holds(value[name], kind):
            raise GameFailed(f"{where}: {name} is {kind}, not {value[name]!r}")


def _matched(where: str, asked, said) -> None:
    """``said`` names what ``asked`` names, one for one and in order, or
    :class:`GameFailed` names the first that does not."""
    for asked_name, said_name in zip(asked, said):
        if asked_name != said_name:
            raise GameFailed(f"{where}: the answer for {said_name!r} stands where "
                             f"{asked_name!r} belongs")
    if len(said) != len(asked):
        raise GameFailed(f"{where}: the game answered {len(said)} of {len(asked)}")


def read_answer(text: str, request: dict) -> dict:
    """The game's answer to ``request``, read from the text its run wrote:
    its header (:data:`HEADER`, with :data:`BOOTSTRAP` and :data:`PLAIN`),
    then every section of the request answered entry for entry, in order,
    each answer naming what it answers and holding exactly its section's
    fields (:data:`ANSWER`, a kind's blocks :data:`KIND_BLOCK` and a fix's
    saves :data:`FIX_ANSWER`), each what its kind says. :class:`GameFailed`
    names the first place it is not so; a ``fix`` group the newest game
    could not turn at all answers none of its saves, and is refused in the
    game's own words, its ``error``. Whether the answers are what the corpus
    needs is the gates' to judge, not this reader's."""
    try:
        answer = json.loads(text)
    except ValueError as error:
        raise GameFailed(f"the answer does not parse as JSON: {error}") from None
    _fields("the answer", answer, {**HEADER, **dict.fromkeys(REQUEST, _LIST)})
    _fields("the answer's bootstrap", answer["bootstrap"], BOOTSTRAP)
    _fields("the plain sweep", answer["plain_stacks"], PLAIN)
    for item, most in answer["plain_stacks"]["maxima"].items():
        if not _whole(most):
            raise GameFailed(f"the plain sweep: {item}'s most is a whole number, "
                             f"not {most!r}")
    for section in REQUEST:
        key = KEYS[section]
        asked, said = request[section], answer[section]
        _matched(section, [entry[key] for entry in asked],
                 [entry.get(key) if isinstance(entry, dict) else entry for entry in said])
        for entry, answered in zip(asked, said):
            where = f"{section} {entry[key]}"
            _fields(where, answered, ANSWER[section])
            if section == "kinds":
                _matched(f"{where}'s blocks", entry["blocks"],
                         [block.get("block") if isinstance(block, dict) else block
                          for block in answered["blocks"]])
                for name, block in zip(entry["blocks"], answered["blocks"]):
                    _fields(f"{where} on {name}", block, KIND_BLOCK)
            elif section == "fix":
                if answered["error"] is not None:
                    raise GameFailed(f"{where}: the game could not turn this group's "
                                     f"saves: {answered['error']}")
                _matched(where, [case["name"] for case in entry["cases"]],
                         [case.get("name") if isinstance(case, dict) else case
                          for case in answered["cases"]])
                for case, fixed in zip(entry["cases"], answered["cases"]):
                    _fields(f"{where}, {case['name']}", fixed, FIX_ANSWER)
    return answer


# --------------------------------------------------------------------------
# Asking the games
# --------------------------------------------------------------------------


class Game(NamedTuple):
    """One installed game, as the command line named it."""

    #: The version ``--version`` named, as the launcher installs it.
    version: str
    #: The id its jar's ``version.json`` gives.
    game: str
    #: Its DataVersion, ``version.json``'s ``world_version``.
    data_version: int
    #: Its jar first, then the launcher's libraries for it.
    classpath: tuple


def installed(versions) -> list:
    """Every version named, as a :class:`Game`, oldest first: at least two,
    each installed (``generate_block_defaults.game_classpath``), no two at
    one DataVersion, since the newest is the fixer's target and every older
    one what it turns. :class:`Usage` names the cause otherwise."""
    if len(versions) < 2:
        raise Usage("the probe reads at least two games, the newest of them the "
                    "fixer's: pass --version twice, as --version 26.3 --version 26.2")
    games = []
    for version in versions:
        try:
            classpath, info = game_classpath(version)
        except SystemExit as missing:
            raise Usage(f"--version {version}: {missing}") from None
        games.append(Game(version, str(info["id"]), int(info["world_version"]),
                          tuple(classpath)))
    games.sort(key=lambda game: game.data_version)
    for older, newer in zip(games, games[1:]):
        if older.data_version == newer.data_version:
            raise Usage(f"--version {older.version} and --version {newer.version} are "
                        f"one game, DataVersion {newer.data_version}: each --version "
                        f"names another")
    return games


#: The Java run's heap, and every exception's stack trace kept, which
#: HotSpot would otherwise drop at a site that throws often.
JAVA_FLAGS = ("-Xmx2G", "-XX:-OmitStackTraceInFastThrow")

#: How long one game's run may take before it is stopped as hung: a run
#: takes a few seconds, the compile of the source included.
RUN_SECONDS = 600


def ask_game(game: Game, request: dict, *, keep: bool = False) -> dict:
    """``game``'s answer to ``request`` (:func:`read_answer`), from one run
    of the Java half: ``ContentsProbe.java`` and the request written to a
    temporary directory of the run's own, which the game writes its
    ``logs/`` into, and the launcher's runtime run there in single-file
    source mode on the game's classpath. The directory is removed after,
    unless ``keep``. :class:`GameFailed` says why where the run gave no
    answer to read, in the game's own words where it refused."""
    work = tempfile.mkdtemp(prefix=f"heaton-voxel-contents-{game.data_version}-")
    try:
        source = os.path.join(work, "ContentsProbe.java")
        asked = os.path.join(work, "in.json")
        answered = os.path.join(work, "out.json")
        with open(source, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(PROBE)
        with open(asked, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(request_text(request))
        try:
            run = subprocess.run(
                [JRE, *JAVA_FLAGS, "-cp", os.pathsep.join(game.classpath), source, asked,
                 answered],
                cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                encoding="utf-8", errors="replace", timeout=RUN_SECONDS)
        except subprocess.TimeoutExpired:
            raise GameFailed(f"{game.game}: the Java run was still going after "
                             f"{RUN_SECONDS} s, and was stopped") from None
        failed = answered + ".failed"
        if os.path.exists(failed):
            with open(failed, encoding="utf-8") as handle:
                raise GameFailed(f"{game.game}: the game side refused: "
                                 f"{handle.read().strip()}")
        if run.returncode != 0:
            raise GameFailed(f"{game.game}: the Java run failed (exit {run.returncode}); "
                             f"it needs a JDK, which the launcher's runtime is:\n"
                             f"{(run.stdout or '')[-3000:]}")
        try:
            with open(answered, encoding="utf-8") as handle:
                text = handle.read()
        except FileNotFoundError:
            raise GameFailed(f"{game.game}: the Java run wrote no answer") from None
        try:
            return read_answer(text, request)
        except GameFailed as unread:
            raise GameFailed(f"{game.game}: {unread}") from None
    finally:
        if keep:
            print(f"  kept {game.game}'s work directory: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


def ask_games(games, request: dict, *, keep: bool = False) -> dict:
    """``{data_version: answer}``, every game of ``games`` (oldest first, as
    :func:`installed` sorts them) asked ``request``, one after another. The
    newest is asked last, and its request carries the fixer's asks, one
    :func:`fix_group` for each older game, built from that game's answers;
    every older game's request carries none."""
    asked = dict(request, fix=[])
    answers = {}
    for game in games[:-1]:
        answers[game.data_version] = ask_game(game, asked, keep=keep)
    newest = games[-1]
    fix = [fix_group(game.data_version, asked, answers[game.data_version])
           for game in games[:-1]]
    answers[newest.data_version] = ask_game(newest, dict(asked, fix=fix), keep=keep)
    return answers


# --------------------------------------------------------------------------
# The corpus
# --------------------------------------------------------------------------

#: Where the probe writes what the games answered, and the module composed
#: from it, which is written last.
FIXTURE_CONTENTS = contents_cases.FIXTURE_CONTENTS
FACTS_OUT = os.path.join(REPO_ROOT, "heaton_voxel", "craft", "contents_facts.py")
#: The module's path as the word scan names it.
FACTS_PATH = "heaton_voxel/craft/contents_facts.py"

#: What a block entity's save holds that a paste supplies: its position,
#: which the probe's block entities stand at the origin with.
SAVE_ADDS = ("x", "y", "z")


_HOLDERS: dict = {}


def kind_blocks(kind: str) -> list:
    """Every block ``block_facts`` says holds a block entity of ``kind``,
    sorted: what the kinds pass reads the kind on. The game's blocks are
    read through once a process."""
    if not _HOLDERS:
        for block in sorted(block_registry.BLOCK_IDS):
            found = block_facts.block_entity_of(block)
            if found is not None:
                _HOLDERS.setdefault(found[0], []).append(block)
    return list(_HOLDERS.get(kind, ()))


def _named(entries, key: str = "name") -> dict:
    return {entry[key]: entry for entry in entries}


def corpus_request(games) -> dict:
    """The request every game is asked (:func:`make_request`), the same for
    each of ``games``, made from the corpus, ``fixtures/contents_cases.py``:
    every kind of ``contents.KINDS`` on every block ``block_facts`` names
    for it, its slots asked of each of ``ROUTED_ITEMS``; every block entity
    case as ``contents_cases.given`` writes it, on the block ``contents``
    writes its kind on; every stack case as its canonical text; every signal
    row on that block; and every witness of the ``block_entity`` section."""
    home = contents._KIND_BLOCK
    kinds = [{"kind": kind, "blocks": kind_blocks(kind),
              "items": list(contents_cases.ROUTED_ITEMS)} for kind in contents.KINDS]
    cases = []
    for case in contents_cases.BLOCK_ENTITY_CASES:
        value = case.make()
        cases.append({"name": case.name, "kind": value.kind, "block": home[value.kind],
                      "given": to_snbt(contents_cases.given(case))})
    stacks = [{"name": case.name, "given": case.make().canonical()}
              for case in contents_cases.STACK_CASES]
    signals = [{"name": f"{kind} {item} {total}", "kind": kind, "block": home[kind],
                "item": item, "total": total}
               for kind, item, total in contents_cases.signal_rows()]
    witnesses = [{"name": witness.name, "block": witness.block, "given": witness.given}
                 for witness in contents_cases.WITNESSES
                 if witness.section == "block_entity"]
    return make_request(kinds=kinds, cases=cases, stacks=stacks, signals=signals,
                        witnesses=witnesses)


_GIVEN: dict = {}


def entity_given(case) -> str:
    """``contents_cases.entity_given(case)`` as ``to_snbt`` writes it, once
    a process for each case."""
    found = _GIVEN.get(case)
    if found is None:
        found = _GIVEN[case] = to_snbt(contents_cases.entity_given(case))
    return found


def entity_request() -> list:
    """The entity sweep's cases, ``[{"name", "given"}]``: every entity case
    as ``contents_cases.entity_given`` writes it, then every witness of the
    ``entity`` section as it is written. :class:`Refusal` names a name
    given twice."""
    asked = [{"name": case.name, "given": entity_given(case)}
             for case in contents_cases.ENTITY_CASES]
    asked += [{"name": witness.name, "given": witness.given}
              for witness in contents_cases.WITNESSES if witness.section == "entity"]
    _unique("the entity sweep", [entry["name"] for entry in asked])
    return asked


# --------------------------------------------------------------------------
# The entities
# --------------------------------------------------------------------------

#: The entity sweep's id, and the test environment it runs in (the bench's
#: own rules, which ``game_harness`` defines for a name nobody defined).
SWEEP_ID = "contents_entities"
ENVIRONMENT = "heaton_voxel:contents"

#: The fields of each answer of the entity sweep, as ``Bench.java`` writes
#: them (``game_harness.SWEEP_ANSWERS``), and what each holds.
ENTITY_ANSWER = {"name": _TEXT, "once": _TEXT_OR_NONE, "twice": _TEXT_OR_NONE,
                 "saved": _FLAG, "problems": _TEXTS, "signal": _COUNT_OR_NONE,
                 "error": _TEXT_OR_NONE}

#: The entity sweep's own header fields the gates read.
ENTITY_HEADER = {"game": _TEXT, "data_version": _COUNT, "protocol": _COUNT}


def bench_digest() -> str:
    """The sha256 of ``tools/gametest/Bench.java`` as it stands, as
    ``tools/probe_machines.py`` names the driver its verdicts came from."""
    with open(game_harness.BENCH_JAVA, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def read_entities(result, cases: list, bench: str) -> dict:
    """The entity sweep's result read back: ``{"game", "data_version",
    "protocol", "bench", "answers"}``, the answers one a case in the order
    asked, each holding exactly :data:`ENTITY_ANSWER`'s fields, each of its
    kind (``game_harness.check_run`` has held the names and keys already).
    :class:`GameFailed` names the first place it is not so."""
    if not isinstance(result, dict):
        raise GameFailed(f"the entity sweep's result is no mapping: {result!r}")
    _fields("the entity sweep's result", {key: result.get(key) for key in ENTITY_HEADER},
            ENTITY_HEADER)
    answers = result.get("answers")
    if not isinstance(answers, list):
        raise GameFailed(f"the entity sweep's answers are no list: {answers!r}")
    _matched("the entity sweep", [case["name"] for case in cases],
             [answer.get("name") if isinstance(answer, dict) else answer
              for answer in answers])
    for case, answer in zip(cases, answers):
        _fields(f"the entity sweep's {case['name']}", answer, ENTITY_ANSWER)
    return {"game": result["game"], "data_version": result["data_version"],
            "protocol": result["protocol"], "bench": bench, "answers": answers}


def ask_entities(game: Game, *, keep: bool = False) -> dict:
    """The newest game's answers about item frames, minecarts, paintings,
    villagers and animals (:func:`read_entities`), asked in its own test server by the sweep kind
    ``entities`` of ``tools/gametest/Bench.java`` through
    ``game_harness.run``: each case loaded as the game's entity storage
    loads one, saved, loaded and saved again, never added to the level. The
    answers name the driver they came through (``bench``). The test server
    works in a temporary directory, removed after unless ``keep``.
    :class:`GameFailed` says why where the launch gave no answer to read: a
    fault of the harness, which ``game_harness.check_run`` names, or
    ``Bench.java`` changing while it ran."""
    cases = entity_request()
    sweep = game_harness.SweepCase(id=SWEEP_ID, kind="entities", cases=cases,
                                   environment=ENVIRONMENT)
    bench = bench_digest()
    harness = game_harness.run([sweep], game.version, keep=keep)
    if keep:
        print(f"  kept {game.game}'s test server directory: {harness.workdir}")
    if harness.faults:
        raise GameFailed(f"{game.game}'s test server: " + "; ".join(harness.faults))
    if bench_digest() != bench:
        raise GameFailed("tools/gametest/Bench.java changed while the entity sweep "
                         "was asked, so its answers name no one driver: run again")
    try:
        return read_entities(harness.results[SWEEP_ID][0], cases, bench)
    except GameFailed as unread:
        raise GameFailed(f"{game.game}'s test server: {unread}") from None


# --------------------------------------------------------------------------
# Reading what the games saved
# --------------------------------------------------------------------------

#: What a key path that leads nowhere finds.
_ABSENT = object()

_PARSED: dict = {}


def _parsed(text: str):
    """The tag ``text`` spells, parsed once a process: shared, so never
    changed (every helper below makes a new tag)."""
    found = _PARSED.get(text)
    if found is None:
        found = _PARSED[text] = parse_snbt(text)
    return found


def _java_order(key: str) -> bytes:
    """Java's ``String.compareTo`` order, the order ``to_snbt`` writes keys
    in: UTF-16 code units."""
    return key.encode("utf-16-be", "surrogatepass")


_READ: dict = {}


def _read_snbt(text, where: str, faults: list):
    """The compound the game's ``text`` spells, or None with a fault: text
    that does not parse, spells no compound, or that ``to_snbt`` writes back
    otherwise than the game wrote it -- the fixture holds the game's text,
    and the tests compare ``to_snbt`` text with it. Each text is read once
    a process."""
    found = _READ.get(text)
    if found is None:
        try:
            tag = _parsed(text)
        except (NBTError, ValueError) as error:
            found = (None, f"the game's text does not parse as SNBT ({error}): {text}")
        else:
            if not isinstance(tag, TagCompound):
                found = (None, f"the game's text is no compound: {text}")
            elif to_snbt(tag) != text:
                found = (None, f"heaton_voxel.snbt writes the game's {text} back as "
                               f"{to_snbt(tag)}")
            else:
                found = (tag, None)
        _READ[text] = found
    tag, why = found
    if why is not None:
        faults.append(f"{where}: {why}")
    return tag


_LESS: dict = {}


def _less_text(text: str, keys=SAVE_ADDS) -> str:
    """The game's ``text`` less ``keys``, as ``to_snbt`` writes it, once a
    process."""
    found = _LESS.get((text, keys))
    if found is None:
        found = _LESS[(text, keys)] = to_snbt(_less(_parsed(text), keys))
    return found


_FLOATS: dict = {}


def _float_text(value) -> str:
    """A float tag as ``to_snbt`` writes it, once a process for each type
    and value: two values ``==`` holds equal write alike, a zero of either
    sign among them."""
    key = (type(value), value)
    found = _FLOATS.get(key)
    if found is None:
        found = _FLOATS[key] = to_snbt(value)
    return found


def _same(one, other) -> bool:
    """Whether two tags write the same ``to_snbt`` text: the same type all
    the way down, a compound's keys and values, a list's entries in order,
    and the same value, without writing more than a float. A float is
    compared as ``to_snbt`` writes it, since that is a float as the game
    stores it: a ``TagFloat`` rounded to 32 bits, and a zero the positive
    one whatever its sign (``FloatTag.valueOf`` and ``DoubleTag.valueOf``
    give back their ``ZERO`` for anything equal to zero)."""
    if type(one) is not type(other):
        return False
    if isinstance(one, TagCompound):
        return one.keys() == other.keys() and all(_same(one[key], other[key])
                                                  for key in one)
    if isinstance(one, TagList):
        return len(one) == len(other) and all(map(_same, one, other))
    if isinstance(one, float):
        return _float_text(one) == _float_text(other)
    return one == other


def _less(tag, keys) -> TagCompound:
    """``tag`` without ``keys``, a new compound."""
    return TagCompound((key, value) for key, value in tag.items() if key not in keys)


def _overlay(base, over) -> TagCompound:
    """``base`` with each key of ``over`` laid over it, a new compound."""
    laid = TagCompound(base)
    laid.update(over)
    return laid


def _at(tag, path: str):
    """What ``tag`` holds at ``path`` (steps joined by ``/``, a list's index
    a number), or :data:`_ABSENT`."""
    for step in path.split("/"):
        if isinstance(tag, TagCompound):
            tag = tag[step] if step in tag else _ABSENT
        elif isinstance(tag, TagList) and step.isdigit() and int(step) < len(tag):
            tag = tag[int(step)]
        else:
            return _ABSENT
        if tag is _ABSENT:
            return _ABSENT
    return tag


def _uncontained(given, found, path: str = "") -> list:
    """Each place ``found`` does not hold what ``given`` holds, as ``(path,
    why)``, compared down every compound and list: a key or a list entry
    dropped, or a value whose ``to_snbt`` text differs (retyped among
    them)."""
    out = []
    if isinstance(given, TagCompound) and isinstance(found, TagCompound):
        for key, value in given.items():
            where = f"{path}/{key}" if path else key
            if key not in found:
                out.append((where, "was dropped"))
            else:
                out += _uncontained(value, found[key], where)
    elif isinstance(given, TagList) and isinstance(found, TagList):
        for index, value in enumerate(given):
            where = f"{path}/{index}" if path else str(index)
            if index >= len(found):
                out.append((where, "was dropped"))
            else:
                out += _uncontained(value, found[index], where)
    elif not _same(given, found):
        out.append((path, f"came back as {to_snbt(found)}, given {to_snbt(given)}"))
    return out


def _differences(expected, found) -> list:
    """What ``found`` holds otherwise than ``expected``, key by key at its
    top: a key missing, a key more, or a value whose ``to_snbt`` text
    differs."""
    out = []
    for key in sorted(set(expected) | set(found), key=_java_order):
        if key not in found:
            out.append(f"{key} is missing")
        elif key not in expected:
            out.append(f"{key}:{to_snbt(found[key])} is more")
        elif not _same(expected[key], found[key]):
            out.append(f"{key} is {to_snbt(found[key])}, not {to_snbt(expected[key])}")
    return out


def _problems(said) -> list:
    return list(said.get("problems") or []) + list(said.get("problems_twice") or [])


def _home_answer(said, kind: str):
    """The answer of ``kind``'s kinds entry for the block ``contents``
    writes the kind on, or None where the game read it on no such block."""
    home = contents._KIND_BLOCK.get(kind)
    return next((block for block in said["blocks"]
                 if block["block"] == home and block["present"]), None)


# --------------------------------------------------------------------------
# The gates: each names every fault it finds; one fault writes nothing
# --------------------------------------------------------------------------


def version_faults(games, answers: dict) -> list:
    """C1: at least two games, at distinct DataVersions, and each run's
    answer naming the game it was asked of and its DataVersion."""
    faults = []
    versions = [game.data_version for game in games]
    if len(games) < 2:
        faults.append(f"C1: the probe reads at least two games, and was given "
                      f"{len(games)}")
    if len(set(versions)) != len(versions):
        faults.append(f"C1: two games at one DataVersion: {versions}")
    for game in games:
        said = answers.get(game.data_version)
        if said is None:
            faults.append(f"C1: {game.game} (DataVersion {game.data_version}) gave no "
                          f"answer")
        elif (said["game"], said["data_version"]) != (game.game, game.data_version):
            faults.append(f"C1: the run asked of {game.game} (DataVersion "
                          f"{game.data_version}) names {said['game']} (DataVersion "
                          f"{said['data_version']})")
    return faults


def binding_faults(games, answers: dict) -> list:
    """C2: each run bound its tags and its item components before it asked
    anything."""
    faults = []
    for game in games:
        bound = answers[game.data_version]["bootstrap"]
        where = f"C2: DataVersion {game.data_version}"
        if bound["component_sets"] < 1:
            faults.append(f"{where}: no item component set was bound, so no stack reads")
        if bound["tag_registries"] < 1 or bound["tags"] < 1:
            faults.append(f"{where}: no tag was bound ({bound['tag_registries']} "
                          f"registries, {bound['tags']} tags)")
    return faults


def kind_faults(games, request: dict, answers: dict) -> list:
    """C3: every kind a type each game registers; ``contents``' block for
    it a block each game has; every block of the kind each game has taking
    the type (``isValid``), making a block entity of it fresh, with no
    error, its slots ``block_facts``' (``contents._SLOTS``); and a
    container's routed facts read on every block, the same on each."""
    faults = []
    for index, entry in enumerate(request["kinds"]):
        kind = entry["kind"]
        slots = contents._SLOTS.get(kind)
        home = contents._KIND_BLOCK.get(kind)
        for game in games:
            said = answers[game.data_version]["kinds"][index]
            where = f"C3: {kind} at DataVersion {game.data_version}"
            if not said["registered"]:
                faults.append(f"{where}: the game has no such block entity type")
                continue
            present = [block for block in said["blocks"] if block["present"]]
            if home not in [block["block"] for block in present]:
                faults.append(f"{where}: {home}, the block contents writes the kind on, "
                              f"is no block the game has")
            routes = {}
            for block in present:
                at = f"{where} on {block['block']}"
                if block["error"] is not None:
                    faults.append(f"{at}: {block['error']}")
                    continue
                if block["is_valid"] is not True:
                    faults.append(f"{at}: the type does not take the block's default "
                                  f"state (isValid)")
                if block["fresh_type"] != kind:
                    made = ("no block entity" if block["fresh_type"] is None
                            else f"a {block['fresh_type']} block entity")
                    faults.append(f"{at}: the block makes {made} fresh")
                if block["slots"] != slots:
                    faults.append(f"{at}: the game's block entity has {block['slots']} "
                                  f"slots, and block_facts gives {slots}")
                routed = (block["worldly"], block["takes"], block["gives"])
                if (block["slots"] is None and (routed != (None, None, None)
                                                or block["unanswered"])) \
                        or (block["slots"] is not None
                            and (block["worldly"] is None
                                 or None in routed[1:] and not block["unanswered"])):
                    faults.append(f"{at}: worldly, takes and gives are {routed}, with "
                                  f"{len(block['unanswered'])} calls unanswered, for a "
                                  f"block entity of {block['slots']} slots")
                routes[block["block"]] = routed
            if len(set(routes.values())) > 1:
                faults.append(f"{where}: its blocks take part in a route otherwise: "
                              + ", ".join(f"{block} {routed}"
                                          for block, routed in sorted(routes.items())))
    return faults


def template_faults(games, request: dict, answers: dict) -> list:
    """C4: per kind and game, the empty case ``{id: kind}`` a fixed point on
    every block (saved, loaded and saved again alike, no problem, standing
    at the origin), every block giving the same empty and making the same
    block entity fresh, and each of ``contents._DEFAULTS`` the template's
    own value wherever the template holds the key."""
    faults = []
    for index, entry in enumerate(request["kinds"]):
        kind = entry["kind"]
        for game in games:
            said = answers[game.data_version]["kinds"][index]
            where = f"C4: {kind} at DataVersion {game.data_version}"
            empties, fresh = {}, {}
            for block in said["blocks"]:
                if not block["present"] or block["error"] is not None \
                        or block["once"] is None:
                    continue
                at = f"{where} on {block['block']}"
                if block["twice"] != block["once"]:
                    faults.append(f"{at}: saved, loaded and saved again, the empty block "
                                  f"entity comes back otherwise: {block['once']} then "
                                  f"{block['twice']}")
                faults += [f"{at}: the game reported {problem}"
                           for problem in _problems(block)]
                once = _read_snbt(block["once"], at, faults)
                if once is None:
                    continue
                if [to_snbt(once[key]) if key in once else None for key in SAVE_ADDS] \
                        != ["0"] * len(SAVE_ADDS):
                    faults.append(f"{at}: the save stands otherwise than at x, y and z "
                                  f"0: {block['once']}")
                empties[block["block"]] = _less_text(block["once"])
                if block["fresh"] is not None:
                    made = _read_snbt(block["fresh"], f"{at}, made fresh", faults)
                    if made is not None:
                        fresh[block["block"]] = _less_text(block["fresh"])
            for found, what in ((empties, "empties"), (fresh, "block entities made fresh")):
                if len(set(found.values())) > 1:
                    faults.append(f"{where}: its blocks give different {what}: "
                                  + "; ".join(f"{block} {text}"
                                              for block, text in sorted(found.items())))
            home = contents._KIND_BLOCK.get(kind)
            if home in empties:
                template = _parsed(empties[home])
                for key, default in contents._DEFAULTS.items():
                    own = to_snbt(contents._INTENT[key](default))
                    if key in template and to_snbt(template[key]) != own:
                        faults.append(f"{where}: the game's own {key} is "
                                      f"{to_snbt(template[key])}, and contents takes "
                                      f"{own} for it")
    return faults


def read_templates(games, request: dict, answers: dict) -> dict:
    """``{(kind, data_version): TagCompound}``: each kind's empty block
    entity as each game saved it on the block ``contents`` writes the kind
    on, less ``SAVE_ADDS``, where it saved one."""
    found = {}
    for index, entry in enumerate(request["kinds"]):
        for game in games:
            mine = _home_answer(answers[game.data_version]["kinds"][index], entry["kind"])
            if mine is None or mine["error"] is not None or mine["once"] is None:
                continue
            try:
                once = _parsed(mine["once"])
            except (NBTError, ValueError):
                continue
            if isinstance(once, TagCompound):
                found[(entry["kind"], game.data_version)] = _less(once, SAVE_ADDS)
    return found


def _round_trip_faults(where: str, said, given, template, adds, kind: str,
                       expected_signal, faults: list):
    """C5's (a) to (e) for one answer: everything given kept, the save the
    template laid with what was given and ``adds``, the second save the
    first, no problem, and the reading ``expected_signal``. Returns the save
    read, or None."""
    if said["error"] is not None:
        faults.append(f"{where}: {said['error']}")
        return None
    if "type" in said and said["type"] != kind:
        faults.append(f"{where}: the game made a {said['type']} block entity of it, "
                      f"not a {kind}")
    once = _read_snbt(said["once"], where, faults)
    if once is None:
        return None
    faults += [f"{where}: {path or 'the whole'} {why}"
               for path, why in _uncontained(given, once)]
    if template is None:
        faults.append(f"{where}: no empty {kind} was read at this DataVersion to hold "
                      f"it to")
    else:
        for difference in _differences(_overlay(_overlay(template, given), adds), once):
            faults.append(f"{where}: the save is not the game's own empty laid with "
                          f"what was given: {difference}")
    if said["twice"] != said["once"]:
        faults.append(f"{where}: saved, loaded and saved again, it comes back "
                      f"otherwise: {said['twice']}")
    faults += [f"{where}: the game reported {problem}" for problem in _problems(said)]
    if said["signal"] != expected_signal:
        faults.append(f"{where}: a comparator reads {said['signal']} of it, and "
                      f"contents' signal() gives {expected_signal}")
    return once


_ORIGIN = TagCompound((key, TagInt(0)) for key in SAVE_ADDS)


def case_faults(games, answers: dict, templates: dict) -> list:
    """C5: for every block entity case at every game: (a) every key and
    value given kept, compared down every compound and list; (b) the save
    the kind's template laid with what was given, plus exactly ``SAVE_ADDS``
    at 0; (c) the second save the first; (d) no problem; (e) what a
    comparator reads of it ``signal()``'s; and the type made the case's
    kind."""
    faults = []
    for case in contents_cases.BLOCK_ENTITY_CASES:
        value = case.make()
        given = contents_cases.given(case)
        expected = value.signal()
        for game in games:
            said = _named(answers[game.data_version]["cases"]).get(case.name)
            where = f"C5: {case.name} at DataVersion {game.data_version}"
            if said is None:
                faults.append(f"{where}: no answer")
                continue
            _round_trip_faults(where, said, given,
                               templates.get((value.kind, game.data_version)),
                               _ORIGIN, value.kind, expected, faults)
    return faults


def stack_faults(games, answers: dict) -> list:
    """C6: every stack case written back as given, holding the most the
    item registry gives its item at that game; the plain sweep holding every
    item at every game, the newest game's items exactly the registry's, each
    item's most the registry's at each game, and the items an older game
    lacks exactly what the registry says it lacks."""
    faults = []
    for case in contents_cases.STACK_CASES:
        stack = case.make()
        for game in games:
            said = _named(answers[game.data_version]["stacks"]).get(case.name)
            where = f"C6: {case.name} at DataVersion {game.data_version}"
            if said is None or said["error"] is not None:
                faults.append(f"{where}: {'no answer' if said is None else said['error']}")
                continue
            once = _read_snbt(said["once"], where, faults)
            if once is not None and to_snbt(once) != stack.canonical():
                faults.append(f"{where}: the game writes it {said['once']}, given "
                              f"{stack.canonical()}")
            most = item_registry.max_stack_size(stack.item, game.data_version)
            if said["max"] != most:
                faults.append(f"{where}: a stack of {stack.item} holds {said['max']}, and "
                              f"the item registry gives {most}")
    newest = games[-1]
    plain = {game.data_version: answers[game.data_version]["plain_stacks"] for game in games}
    for game in games:
        swept = plain[game.data_version]
        where = f"C6: the plain sweep at DataVersion {game.data_version}"
        if swept["held"] != swept["asked"] or swept["faults"]:
            faults.append(f"{where}: {swept['held']} of {swept['asked']} items came back "
                          f"as given" + "".join(f"; {fault}" for fault in swept["faults"]))
        if game.data_version not in item_registry.VERSIONS:
            faults.append(f"{where}: the item registry was not read at DataVersion "
                          f"{game.data_version}: rerun python "
                          f"tools/generate_item_registry.py")
            continue
        maxima = swept["maxima"]
        off = [f"{item} holds {most}, the registry says "
               f"{item_registry.max_stack_size(item, game.data_version)}"
               for item, most in sorted(maxima.items())
               if item in item_registry.ITEM_IDS
               and most != item_registry.max_stack_size(item, game.data_version)]
        if off:
            faults.append(f"{where}: {len(off)} items' most differ from the item "
                          f"registry's: {'; '.join(off[:5])}")
    if newest.data_version != item_registry.DATA_VERSION:
        faults.append(f"C6: the item registry was written from DataVersion "
                      f"{item_registry.DATA_VERSION}, and the newest game read is at "
                      f"{newest.data_version}: rerun python tools/generate_item_registry.py")
        return faults
    items = set(plain[newest.data_version]["maxima"])
    if items != item_registry.ITEM_IDS:
        faults.append(f"C6: the newest game's items are not the item registry's: "
                      f"{sorted(items - item_registry.ITEM_IDS)[:5]} more, "
                      f"{sorted(item_registry.ITEM_IDS - items)[:5]} lacking")
    for game in games[:-1]:
        lacking = items - set(plain[game.data_version]["maxima"])
        said = item_registry.lacks(game.data_version, "item")
        if said is not None and lacking != said:
            faults.append(f"C6: what DataVersion {game.data_version} lacks of the newest "
                          f"game's items is not what the item registry says: "
                          f"{sorted(lacking - said)[:5]} more, "
                          f"{sorted(said - lacking)[:5]} fewer")
    return faults


def _packed(total: int, full: int) -> list:
    """``[[slot, count], ...]``: ``total`` items as full stacks of ``full``
    from slot 0, the rest after, as the Java lays a signal row."""
    laid, slot = [], 0
    while total > 0:
        laid.append([slot, min(full, total)])
        total -= laid[-1][1]
        slot += 1
    return laid


_MODEL: dict = {}


def _model(function, *arguments):
    """What the static model's ``function`` answers for ``arguments`` --
    None where it refuses them -- worked out once a process."""
    key = (function, arguments)
    if key not in _MODEL:
        try:
            if function is least_count:
                level, slots, stack = arguments
                _MODEL[key] = least_count(level, slots=slots, stack=stack)
            else:
                stacks, slots = arguments
                _MODEL[key] = container_strength(list(stacks), slots)
        except NBTError:
            _MODEL[key] = None
    return _MODEL[key]


def signal_faults(games, request: dict, answers: dict) -> list:
    """C7: every row's reading the static model's
    (``redstone.container_strength``) of the stacks it laid, laid as the
    model packs them; and for each kind, item and level that some total
    reads, ``redstone.least_count``'s total the least row reading it, the
    row below it reading less."""
    faults = []
    readings: dict = {}
    fulls: dict = {}
    for index, row in enumerate(request["signals"]):
        kind, item, total = row["kind"], row["item"], row["total"]
        slots = contents._SLOTS.get(kind)
        for game in games:
            said = answers[game.data_version]["signals"][index]
            where = f"C7: {row['name']} at DataVersion {game.data_version}"
            if said["error"] is not None:
                faults.append(f"{where}: {said['error']}")
                continue
            if (item, game.data_version) not in fulls:
                most = item_registry.max_stack_size(item, game.data_version)
                fulls[(item, game.data_version)] = None if most is None else min(99, most)
            full = fulls[(item, game.data_version)]
            if said["full"] != full:
                faults.append(f"{where}: a slot takes {said['full']} of the item, and the "
                              f"item registry gives {full}")
                continue
            laid = _packed(total, full)
            if said["laid"] != laid:
                faults.append(f"{where}: the game laid {said['laid']}, not {laid}")
                continue
            model = _model(container_strength,
                           tuple((count, full) for _, count in laid), slots)
            if said["signal"] != model:
                faults.append(f"{where}: a comparator reads {said['signal']}, and the "
                              f"static model {model}")
            readings.setdefault((kind, item, game.data_version), {})[total] = said["signal"]
    for (kind, item, version), read in sorted(readings.items()):
        full = fulls[(item, version)]
        for level in range(1, 16):
            least = _model(least_count, level, contents._SLOTS[kind], full)
            if least is None:
                continue
            if read.get(least) != level or read.get(least - 1, level) >= level:
                faults.append(f"C7: {kind} of {item} at DataVersion {version}: "
                              f"{least}, the least total the model says reads {level}, "
                              f"reads {read.get(least)}, and {least - 1} reads "
                              f"{read.get(least - 1)}")
    return faults


def fix_faults(games, answers: dict) -> tuple:
    """C8: ``(faults, carried)``. Each older game's save of each case,
    turned by the newest game's chunk fixer, must be a fixed point of the
    newest game -- loaded, saved, loaded and saved again alike -- or it is a
    fault; whether it then equals the newest game's own save of the case,
    with no problem reported, is recorded as ``carried``
    (``{name: {older DataVersion: bool}}``), never a refusal. A case an
    older game saved nothing of (which C5 faults) is not carried."""
    faults = []
    newest = games[-1].data_version
    own = _named(answers[newest]["cases"])
    carried = {case.name: {game.data_version: False for game in games[:-1]}
               for case in contents_cases.BLOCK_ENTITY_CASES}
    for group in answers[newest]["fix"]:
        older = group["from"]
        if group["to"] != newest:
            faults.append(f"C8: the fixer turned DataVersion {older} into {group['to']}, "
                          f"not the newest game's {newest}")
        for fixed in group["cases"]:
            where = f"C8: {fixed['name']} from DataVersion {older}"
            if fixed["error"] is not None or fixed["once"] is None or fixed["twice"] is None:
                faults.append(f"{where}: the newest game cannot load and save what its "
                              f"fixer made of it ({fixed['error']}): {fixed['fixed']}")
                continue
            if fixed["twice"] != fixed["once"]:
                faults.append(f"{where}: what the fixer made of it, saved, loaded and "
                              f"saved again, comes back otherwise: {fixed['once']} then "
                              f"{fixed['twice']}")
                continue
            mine = own.get(fixed["name"])
            if fixed["name"] in carried and mine is not None and mine["once"] is not None:
                try:
                    same = _less_text(fixed["once"]) == _less_text(mine["once"])
                except (NBTError, ValueError):
                    same = False
                carried[fixed["name"]][older] = same and not _problems(fixed)
    return faults, carried


def _empty_occupant(occupant) -> bool:
    """Whether ``occupant`` is an empty case of its kind, one its template
    is read from: its intent holds nothing but what every value of its
    kind writes (``contents._ALWAYS_INTENT``: a painting's variant, a
    villager's data, an animal's age, wait to lay, variant, color and
    wool), so the kind's template is its save less its placement and those
    keys. Every animal case is one, so its kind's template is held the same
    over all of them, the baby's and the shorn sheep's among them."""
    return set(occupant.intent()) <= set(contents._ALWAYS_INTENT[occupant.kind])


def _template_keys(kind: str) -> tuple:
    """The keys an entity kind's save is read less of for its template:
    its placement (``contents._PLACEMENT``) and the intent every value of
    it writes (``contents._ALWAYS_INTENT``)."""
    return tuple(contents._PLACEMENT[kind]) + tuple(contents._ALWAYS_INTENT[kind])


def entity_templates(entities: dict) -> dict:
    """``{kind: SNBT}``: each entity kind's template, read from its first
    empty case in the corpus's order (:func:`_empty_occupant`: an occupant
    with no intent, or a painting with its variant alone): the newest
    game's save of it less the kind's placement keys
    (``contents._PLACEMENT``) and the intent every value of it writes
    (``contents._ALWAYS_INTENT``). A kind with no such answer is left
    out."""
    said = _named(entities["answers"])
    found = {}
    for case in contents_cases.ENTITY_CASES:
        occupant = case.make()
        answer = said.get(case.name)
        if not _empty_occupant(occupant) or occupant.kind in found \
                or answer is None or answer["once"] is None:
            continue
        try:
            once = _parsed(answer["once"])
        except (NBTError, ValueError):
            continue
        if isinstance(once, TagCompound):
            found[occupant.kind] = _less_text(answer["once"],
                                              _template_keys(occupant.kind))
    return found


def _entity_slots(kind: str):
    """A container cart's slots (``contents._CART_SLOTS``), None for any
    other entity kind."""
    word = {value: word for word, value in contents._CART.items()}.get(kind)
    return contents._CART_SLOTS.get(word)


def entity_faults(newest, entities: dict) -> list:
    """C9: the sweep run by the newest game; for every entity case, C5's
    (a) to (e) with its placement (and saved at all); each kind's template,
    read from its empty cases, the same over all of them, and each of
    ``contents._ENTITY_DEFAULTS`` its own value; and each container cart's
    size ``contents._CART_SLOTS``': a case laying its last slot, which (a)
    holds kept, and a witness laying the slot after, whose drop C10
    holds."""
    faults = []
    where = "C9: the entity sweep"
    if (entities["game"], entities["data_version"]) != (newest.game, newest.data_version):
        faults.append(f"{where} ran {entities['game']} (DataVersion "
                      f"{entities['data_version']}), not the newest game read, "
                      f"{newest.game} (DataVersion {newest.data_version})")
    if entities["protocol"] != game_harness.PROTOCOL:
        faults.append(f"{where} answered in protocol {entities['protocol']}, not "
                      f"{game_harness.PROTOCOL}")
    said = _named(entities["answers"])
    empties: dict = {}
    for case in contents_cases.ENTITY_CASES:
        occupant = case.make()
        answer = said.get(case.name)
        if not _empty_occupant(occupant) or answer is None or answer["once"] is None:
            continue
        try:
            once = _parsed(answer["once"])
        except (NBTError, ValueError):
            continue
        if isinstance(once, TagCompound):
            empties.setdefault(occupant.kind, {})[case.name] = _less_text(
                answer["once"], _template_keys(occupant.kind))
    templates = {}
    for kind in contents.ENTITY_KINDS:
        found = empties.get(kind, {})
        if not found:
            faults.append(f"C9: {kind} has no empty case answered, which its template "
                          f"is read from")
            continue
        if len(set(found.values())) > 1:
            faults.append(f"C9: the empty cases of {kind} give different templates: "
                          + "; ".join(f"{name} {text}" for name, text in found.items()))
        templates[kind] = _parsed(next(iter(found.values())))
        for key, default in contents._ENTITY_DEFAULTS.items():
            own = to_snbt(contents._ENTITY_INTENT[key](default))
            if key in templates[kind] and to_snbt(templates[kind][key]) != own:
                faults.append(f"C9: {kind}'s own {key} is "
                              f"{to_snbt(templates[kind][key])}, and contents takes {own} "
                              f"for it")
    version = entities["data_version"]
    for case in contents_cases.ENTITY_CASES:
        occupant = case.make()
        answer = said.get(case.name)
        at = f"C9: {case.name} at DataVersion {version}"
        if answer is None:
            faults.append(f"{at}: no answer")
            continue
        if answer["error"] is None and not answer["saved"]:
            faults.append(f"{at}: the game saved nothing of it (Entity.save)")
            continue
        _round_trip_faults(at, answer, contents_cases.entity_given(case),
                           templates.get(occupant.kind), TagCompound(), occupant.kind,
                           occupant.signal(), faults)
    for word, slots in sorted(contents._CART_SLOTS.items()):
        kind = contents._CART[word]
        lays = any(_lays(contents_cases.entity_given(case), kind, slots - 1)
                   for case in contents_cases.ENTITY_CASES)
        past = any(witness.section == "entity"
                   and witness.effect == ("dropped", "Items/0", None)
                   and _lays(_parsed(witness.given), kind, slots, alone=True)
                   for witness in contents_cases.WITNESSES)
        if not lays:
            faults.append(f"C9: no entity case lays slot {slots - 1} of a {kind}, so the "
                          f"game is not shown holding {slots} slots")
        if not past:
            faults.append(f"C9: no witness lays slot {slots} of a {kind}, so the game is "
                          f"not shown holding no more than {slots} slots")
    return faults


def _lays(given, kind: str, slot: int, *, alone: bool = False) -> bool:
    """Whether ``given`` is an entity of ``kind`` laying a stack in
    ``slot`` -- in that slot alone, where ``alone``."""
    if not isinstance(given, TagCompound) or str(given.get("id")) != kind:
        return False
    items = given.get("Items")
    if not isinstance(items, TagList) or (alone and len(items) != 1):
        return False
    return any(isinstance(entry, TagCompound) and isinstance(entry.get("Slot"), TagByte)
               and int(entry["Slot"]) == slot for entry in items)


def _effect_shown(effect, given, once) -> bool:
    """Whether ``once`` shows ``effect`` against ``given``: ``dropped`` the
    path ``given`` holds gone; ``kept`` it holding the value given, which is
    the effect's; ``set`` it holding the effect's value where ``given`` held
    another."""
    verb, path, value = effect
    before, after = _at(given, path), _at(once, path)
    if verb == "dropped":
        return before is not _ABSENT and after is _ABSENT
    if after is _ABSENT or to_snbt(after) != value:
        return False
    if verb == "kept":
        return before is not _ABSENT and to_snbt(before) == value
    return before is _ABSENT or to_snbt(before) != value


def witness_faults(games, answers: dict, entities) -> list:
    """C10: every witness's answer showing its effect -- a block entity's
    at every game, an entity's at the newest, once the entities are asked;
    otherwise the refusal it backs is named for a look."""
    faults = []
    for witness in contents_cases.WITNESSES:
        if witness.section == "block_entity":
            asked = [(game.data_version, _named(answers[game.data_version]["witnesses"])
                      .get(witness.name)) for game in games]
        elif entities is not None:
            asked = [(entities["data_version"],
                      _named(entities["answers"]).get(witness.name))]
        else:
            continue
        for version, said in asked:
            where = f"C10: {witness.name} at DataVersion {version}"
            backs = f"what it backs needs a look: {witness.backs}"
            if said is None or said["error"] is not None or said["once"] is None:
                why = "no answer" if said is None else said["error"] or "nothing saved"
                faults.append(f"{where}: the game kept nothing of it ({why}); {backs}")
                continue
            once = _read_snbt(said["once"], where, faults)
            if once is not None and not _effect_shown(witness.effect,
                                                      _parsed(witness.given), once):
                verb, path, value = witness.effect
                found = _at(once, path)
                shown = "nothing" if found is _ABSENT else to_snbt(found)
                faults.append(f"{where}: the game no longer shows {verb} {path}"
                              f"{'' if value is None else ' ' + value}: it saved "
                              f"{shown} there; {backs}")
    return faults


# --------------------------------------------------------------------------
# Composing
# --------------------------------------------------------------------------


def vendored(games, request: dict, answers: dict, entities, *, carried: dict,
             committed=None) -> dict:
    """The fixture, as a JSON document (``fixtures/contents_cases.py`` says
    what each section holds), composed from answers the gates have let
    through: each game's text as ``to_snbt`` writes it back, a block
    entity's less ``SAVE_ADDS``. Where ``entities`` is None the entities
    were not asked: the ``committed`` document's entity answers and entity
    witnesses are kept as they stand (none, where nothing was
    committed)."""
    versions = [game.data_version for game in games]
    olders = versions[:-1]

    def text(found: str, *drop) -> str:
        return _less_text(found, drop)

    kinds = {}
    for index, entry in enumerate(request["kinds"]):
        kind = entry["kind"]
        held = {"blocks": {}, "empty": {}, "fresh": {}, "routed": {},
                "slots": contents._SLOTS.get(kind)}
        for version in versions:
            said = answers[version]["kinds"][index]
            held["blocks"][str(version)] = [block["block"] for block in said["blocks"]
                                            if block["present"]]
            mine = _home_answer(said, kind)
            empty = text(mine["once"], *SAVE_ADDS)
            held["empty"][str(version)] = empty
            if mine["fresh"] is not None and text(mine["fresh"], *SAVE_ADDS) != empty:
                held["fresh"][str(version)] = text(mine["fresh"], *SAVE_ADDS)
            if mine["slots"] is not None:
                held["routed"][str(version)] = {key: mine[key]
                                                for key in ("gives", "takes", "worldly")}
        kinds[kind] = held
    block_entities = {}
    for entry in request["cases"]:
        name = entry["name"]
        said = {version: _named(answers[version]["cases"])[name] for version in versions}
        block_entities[name] = {
            "block": entry["block"], "kind": entry["kind"], "given": entry["given"],
            "game": {str(version): text(said[version]["once"], *SAVE_ADDS)
                     for version in versions},
            "signal": {str(version): said[version]["signal"] for version in versions},
            "carried": {str(older): carried[name][older] for older in olders}}
    stacks = {}
    for entry in request["stacks"]:
        said = {version: _named(answers[version]["stacks"])[entry["name"]]
                for version in versions}
        stacks[entry["name"]] = {
            "given": entry["given"],
            "game": {str(version): said[version]["once"] for version in versions},
            "max": {str(version): said[version]["max"] for version in versions}}
    signals = [" ".join([row["kind"], row["item"], str(row["total"]),
                         *(str(answers[version]["signals"][index]["signal"])
                           for version in versions)])
               for index, row in enumerate(request["signals"])]
    witnesses = {}
    effects = {witness.name: witness for witness in contents_cases.WITNESSES}
    for entry in request["witnesses"]:
        said = {version: _named(answers[version]["witnesses"])[entry["name"]]
                for version in versions}
        witnesses[entry["name"]] = {
            "section": "block_entity", "block": entry["block"], "given": entry["given"],
            "effect": list(effects[entry["name"]].effect),
            "game": {str(version): text(said[version]["once"], *SAVE_ADDS)
                     for version in versions}}
    if entities is not None:
        said = _named(entities["answers"])
        version = entities["data_version"]
        entity_section = {
            "game": entities["game"], "data_version": version, "bench": entities["bench"],
            "protocol": entities["protocol"],
            "kinds": {kind: {"slots": _entity_slots(kind), "empty": empty}
                      for kind, empty in sorted(entity_templates(entities).items())},
            "cases": {}}
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            entity_section["cases"][case.name] = {
                "kind": occupant.kind, "cell": list(case.cell), "on": occupant.on,
                "uuid": list(case.uuid),
                "given": entity_given(case),
                "game": text(said[case.name]["once"]),
                "signal": said[case.name]["signal"]}
        for witness in contents_cases.WITNESSES:
            if witness.section == "entity":
                witnesses[witness.name] = {
                    "section": "entity", "block": None, "given": witness.given,
                    "effect": list(witness.effect),
                    "game": {str(version): text(said[witness.name]["once"])}}
    else:
        entity_section = (committed or {}).get("entities")
        for name, kept in sorted(((committed or {}).get("witnesses") or {}).items()):
            if isinstance(kept, dict) and kept.get("section") == "entity":
                witnesses[name] = kept
    return {
        "format": contents_cases.FORMAT,
        "games": [[game.data_version, game.game] for game in games],
        "bootstrap": {str(version): dict(answers[version]["bootstrap"])
                      for version in versions},
        "kinds": kinds, "block_entities": block_entities, "stacks": stacks,
        "plain_stacks": {str(version): {key: answers[version]["plain_stacks"][key]
                                        for key in ("asked", "held")}
                         for version in versions},
        "signals": signals, "witnesses": witnesses, "entities": entity_section}


def compose_fixture(document: dict) -> str:
    """``fixtures/contents.json``: the document as JSON, keys sorted, one
    space a level, a newline last; a function of the answers alone."""
    return json.dumps(document, indent=1, sort_keys=True) + "\n"


#: The module's head: its docstring, around what it was written from, and
#: its imports.
_FACTS_HEAD = '''\
"""What every block entity and entity a contents value writes holds empty,
as the game itself saves it, by kind and DataVersion. GENERATED.

{written}

Templates are SNBT text, parsed once a process and copied on every call, so
a caller may change what it is given. A leaf over the SNBT reader.
"""

from __future__ import annotations

from functools import lru_cache

from ..nbt import TagByteArray, TagCompound, TagIntArray, TagList, TagLongArray
from ..snbt import parse_snbt
'''

#: The module's functions, which read its tables.
_FACTS_TAIL = '''\


@lru_cache(maxsize=None)
def _parsed(text: str):
    """The tag ``text`` spells, parsed once a process."""
    return parse_snbt(text)


def _copied(tag):
    """A copy of ``tag`` that shares nothing a caller can change: every
    compound, list and array made anew, each scalar (immutable) as it is."""
    if isinstance(tag, TagCompound):
        return TagCompound((key, _copied(value)) for key, value in tag.items())
    if isinstance(tag, TagList):
        return TagList([_copied(item) for item in tag], tag.element_type)
    if isinstance(tag, (TagByteArray, TagIntArray, TagLongArray)):
        return type(tag)(tag)
    return tag


def _template(table: dict, key: tuple):
    """A fresh copy of the template ``table`` holds at ``key``, or None."""
    text = table.get(key)
    return None if text is None else _copied(_parsed(text))


def empty(kind: str, data_version: int):
    """The game's own empty block entity of ``kind`` at ``data_version``,
    less ``x``, ``y`` and ``z``, as a fresh ``TagCompound``; None where
    none was read."""
    return _template(_EMPTY, (kind, data_version))


def fresh(kind: str, data_version: int):
    """A block entity of ``kind`` the game made fresh at ``data_version``,
    as a fresh ``TagCompound``, only where it saves otherwise than the one
    it read; None elsewhere."""
    return _template(_FRESH, (kind, data_version))


def container_slots(kind: str) -> int | None:
    """How many slots a block entity of ``kind`` has; None for one that is
    no container, and for a kind not read."""
    return _SLOTS.get(kind)


def carried(kind: str, data_version: int) -> bool:
    """Whether the newest game reads ``kind``'s cases at ``data_version`` as
    its own: True at :data:`NEWEST` for a kind read there, and at an older
    DataVersion where its fixer turned every case of the kind into the
    newest game's; False for anything not read."""
    if NEWEST is not None and data_version == NEWEST:
        return (kind, data_version) in _EMPTY
    return bool(_CARRIED.get((kind, data_version), False))


def entity_empty(kind: str, data_version: int):
    """The game's own empty entity of ``kind`` at ``data_version``, less the
    keys its placement writes and the intent every value of its kind
    writes (a painting's ``variant``), as a fresh ``TagCompound``; None
    where none was read."""
    return _template(_ENTITY_EMPTY, (kind, data_version))


def entity_slots(kind: str) -> int | None:
    """How many slots an entity of ``kind`` has; None for one that is no
    container, and for a kind not read."""
    return _ENTITY_SLOTS.get(kind)
'''


def _sequence_lines(name: str, values) -> list:
    values = list(values)
    if not values:
        return [f"{name}: tuple = ()"]
    return [f"{name}: tuple = (", *(f"    {value!r}," for value in values), ")"]


def _mapping_lines(name: str, items) -> list:
    items = sorted(items)
    if not items:
        return [f"{name}: dict = {{}}"]
    return [f"{name}: dict = {{", *(f"    {key!r}: {value!r}," for key, value in items),
            "}"]


def _listed(parts) -> str:
    parts = list(parts)
    return parts[0] if len(parts) < 2 else f"{', '.join(parts[:-1])} and {parts[-1]}"


def compose_facts(document: dict) -> str:
    """``heaton_voxel/craft/contents_facts.py``, composed from the fixture
    document alone (but its ``COMPONENTS``, ``contents.COMPONENTS``): the
    games, the DataVersions read, the driver's digest, the kinds, and every
    table one entry a line in sorted key order, strings by ``repr()``, with
    the functions the stand-in it replaces offers; a function of the
    answers alone."""
    games = [(version, game) for version, game in document["games"]]
    versions = [version for version, _ in games]
    entities = document["entities"]
    kinds = document["kinds"]
    cases = document["block_entities"]
    newest = games[-1]
    read = (f"Minecraft {_listed(f'{game} (DataVersion {version})' for version, game in games)}")
    written = (f"Written by tools/probe_contents.py from {read}: what each of the "
               f"{len(kinds)} block entity kinds holds empty, loaded and saved by each "
               f"game, each container's slots, and whether {newest[1]}'s own chunk "
               f"fixer turns each older game's cases into its own; ")
    if entities:
        written += (f"and what each of the {len(entities['kinds'])} entity kinds holds "
                    f"empty, saved inside {entities['game']}'s test server through "
                    f"tools/gametest/Bench.java, whose digest is BENCH. ")
    else:
        written += ("and no entity, which is read only inside the newest game's test "
                    "server. ")
    written += ("Regenerate rather than edit: rerun the probe after a game update, and "
                "after any change to tools/gametest/Bench.java.")
    lines = [_FACTS_HEAD.format(written=textwrap.fill(written, 76)).rstrip("\n"), ""]
    lines += ["#: Every game read, ``(DataVersion, version id)``, oldest first.",
              *_sequence_lines("GAMES", games),
              "#: Every DataVersion a block entity's contents were read at, ascending.",
              *_sequence_lines("PROBED_VERSIONS", versions),
              "#: The newest DataVersion read: the one the older cases are fixed toward,",
              "#: and the game whose test server the entities were read in.",
              f"NEWEST = {newest[0]!r}",
              "#: Every DataVersion an entity was read at.",
              *_sequence_lines("ENTITY_VERSIONS",
                               [entities["data_version"]] if entities else []),
              "#: sha256 of ``tools/gametest/Bench.java`` as the entity answers were read",
              "#: through it; None until they are.",
              f"BENCH = {(entities['bench'] if entities else None)!r}",
              "#: The block entity types a contents value writes, as read.",
              *_sequence_lines("KINDS", sorted(kinds)),
              "#: The entity types a contents value writes, as read.",
              *_sequence_lines("ENTITY_KINDS", sorted(entities["kinds"]) if entities else []),
              "#: The item components a stack carries.",
              *_sequence_lines("COMPONENTS", contents.COMPONENTS),
              "#: What the game's ``saveWithFullMetadata`` adds to a block entity that a",
              "#: paste supplies: its position.",
              *_sequence_lines("SAVE_ADDS", SAVE_ADDS),
              "",
              "#: ``{kind: slots}``: a container's size, None for a kind that is none.",
              *_mapping_lines("_SLOTS", ((kind, held["slots"])
                                         for kind, held in kinds.items())),
              "#: ``{(kind, DataVersion): SNBT}``: the game's own save of ``{id: kind}``,",
              "#: less ``x``, ``y`` and ``z``.",
              *_mapping_lines("_EMPTY", (((kind, int(version)), text)
                                         for kind, held in kinds.items()
                                         for version, text in held["empty"].items())),
              "#: ``{(kind, DataVersion): SNBT}``: a block entity the game made fresh, only",
              "#: where it saves otherwise than the one it read.",
              *_mapping_lines("_FRESH", (((kind, int(version)), text)
                                         for kind, held in kinds.items()
                                         for version, text in held["fresh"].items())),
              "#: ``{(kind, DataVersion): bool}``, for every older DataVersion: whether the",
              "#: newest game's fixer turned every case of the kind into its own.",
              *_mapping_lines("_CARRIED", (((kind, older), all(
                  case["carried"][str(older)] for case in cases.values()
                  if case["kind"] == kind))
                  for kind in kinds for older in versions[:-1])),
              "#: ``{(kind, DataVersion): SNBT}``: the game's own save of an empty entity",
              "#: of ``kind``, less the keys its placement writes and the intent every",
              "#: value of its kind writes (a painting's ``variant``).",
              *_mapping_lines("_ENTITY_EMPTY", (((kind, entities["data_version"]),
                                                  held["empty"])
                                                 for kind, held in (entities or {}).get(
                                                     "kinds", {}).items())),
              "#: ``{kind: slots}``: an entity's container size, None for one that is none.",
              *_mapping_lines("_ENTITY_SLOTS", ((kind, held["slots"])
                                                for kind, held in (entities or {}).get(
                                                    "kinds", {}).items()))]
    return "\n".join(lines) + "\n" + _FACTS_TAIL


def composed_facts(text: str) -> types.ModuleType:
    """``contents_facts`` made from its composed text, as a module of its
    own inside ``heaton_voxel.craft``, so that its imports of the lower
    tier's ``nbt`` and ``snbt`` are what the written module's will be."""
    module = types.ModuleType("heaton_voxel.craft._composed_contents_facts")
    module.__package__ = "heaton_voxel.craft"
    exec(compile(text, "<composed contents_facts.py>", "exec"), module.__dict__)  # nosec B102
    return module


def readback_faults(document: dict, fixture_text: str, facts_text: str) -> list:
    """C12: the composed fixture reading back through
    ``contents_cases.read_contents``; the composed module, run and handed
    to the values as ``facts=``, reproducing every case -- each block entity
    case's ``Contents.nbt`` the game's save less ``SAVE_ADDS``, each stack's
    ``Stack.nbt`` and each entity's ``Occupant.nbt`` the game's save, on a
    rail where its case stands it on one and with what its case lays over
    it -- and answering every template, slot count, ``carried`` and
    constant as the fixture holds them; and its text saying none of the words
    ``tests/test_machine_words.py`` bars (its own scanner)."""
    faults = []
    try:
        contents_cases.read_contents(text=fixture_text)
    except NBTError as error:
        faults.append(f"C12: the composed fixture does not read back: {error}")
    try:
        module = composed_facts(facts_text)
    except Exception as error:  # whatever the text raises, said
        return faults + [f"C12: the composed contents_facts.py does not run: "
                         f"{type(error).__name__}: {error}"]
    versions = [version for version, _ in document["games"]]
    entities = document["entities"]
    wanted = {
        "GAMES": tuple((version, game) for version, game in document["games"]),
        "PROBED_VERSIONS": tuple(versions), "NEWEST": versions[-1],
        "ENTITY_VERSIONS": (entities["data_version"],) if entities else (),
        "BENCH": entities["bench"] if entities else None,
        "KINDS": tuple(sorted(document["kinds"])),
        "ENTITY_KINDS": tuple(sorted(entities["kinds"])) if entities else (),
        "COMPONENTS": tuple(contents.COMPONENTS), "SAVE_ADDS": SAVE_ADDS}
    for name, value in wanted.items():
        if getattr(module, name, _ABSENT) != value:
            faults.append(f"C12: the composed contents_facts.{name} is "
                          f"{getattr(module, name, 'missing')!r}, not {value!r}")

    def said(call):
        try:
            return call()
        except Exception as error:  # a refusal is an answer, and a wrong one
            return f"a refusal: {error}"

    def gives(found, expected) -> bool:
        """Whether ``found`` is the tag the text ``expected`` spells, or
        None where ``expected`` is None."""
        if expected is None:
            return found is None
        return isinstance(found, TagCompound) and _same(found, _parsed(expected))

    def shown(found) -> str:
        return to_snbt(found) if isinstance(found, TagCompound) else str(found)

    for kind, held in sorted(document["kinds"].items()):
        if said(lambda: module.container_slots(kind)) != held["slots"]:
            faults.append(f"C12: the composed contents_facts gives {kind} "
                          f"{said(lambda: module.container_slots(kind))} slots")
        for version in versions:
            for table, function in (("empty", module.empty), ("fresh", module.fresh)):
                found = said(lambda: function(kind, version))
                if not gives(found, held[table].get(str(version))):
                    faults.append(f"C12: the composed contents_facts.{table}({kind!r}, "
                                  f"{version}) is {shown(found)}")
        every = [case["carried"] for case in document["block_entities"].values()
                 if case["kind"] == kind]
        for older in versions[:-1]:
            if said(lambda: module.carried(kind, older)) is not all(
                    held_[str(older)] for held_ in every):
                faults.append(f"C12: the composed contents_facts.carried({kind!r}, "
                              f"{older}) is not what the cases say")
        if said(lambda: module.carried(kind, versions[-1])) is not True:
            faults.append(f"C12: the composed contents_facts.carried({kind!r}, "
                          f"{versions[-1]}) is not true")
    for case in contents_cases.BLOCK_ENTITY_CASES:
        value = case.make()
        for version in versions:
            found = said(lambda: value.nbt(version, facts=module))
            expected = document["block_entities"][case.name]["game"][str(version)]
            if not gives(found, expected):
                faults.append(f"C12: {case.name} at DataVersion {version}: contents "
                              f"writes {shown(found)} from the composed table, and the "
                              f"game saved {expected}")
    for case in contents_cases.STACK_CASES:
        stack = case.make()
        for version in versions:
            found = said(lambda: stack.nbt(version, facts=module))
            expected = document["stacks"][case.name]["game"][str(version)]
            if not gives(found, expected):
                faults.append(f"C12: {case.name} at DataVersion {version}: contents "
                              f"writes {shown(found)}, and the game saved {expected}")
    if entities:
        version = entities["data_version"]
        for kind, held in sorted(entities["kinds"].items()):
            if not gives(said(lambda: module.entity_empty(kind, version)), held["empty"]) \
                    or said(lambda: module.entity_slots(kind)) != held["slots"]:
                faults.append(f"C12: the composed contents_facts answers {kind}'s "
                              f"template or slots otherwise than the fixture")
        for case in contents_cases.ENTITY_CASES:
            occupant = case.make()
            found = said(lambda: occupant.nbt(version, cell=case.cell, uuid=case.uuid,
                                              facts=module, on_rail=case.on_rail))
            if case.laid is not None and isinstance(found, TagCompound):
                found = _overlay(found, _parsed(case.laid))
            expected = (entities["cases"].get(case.name) or {}).get("game")
            if expected is None:
                faults.append(f"C12: the entity answers hold no {case.name}: ask the "
                              f"entities again (no --skip-entities)")
            elif not gives(found, expected):
                faults.append(f"C12: {case.name} at DataVersion {version}: contents "
                              f"writes {shown(found)} from the composed table, and the "
                              f"game saved {expected}")
    faults += [f"C12: the composed contents_facts.py says a barred word: {finding}"
               for finding in _barred(facts_text)]
    return faults


_SCANNED: dict = {}


def _barred(text: str) -> list:
    """What ``tests/test_machine_words.py``'s own scanner finds in the
    composed module ``text`` that nothing excuses, once a process for each
    text (imported here, as ``tools/probe_machines.py`` imports it)."""
    found = _SCANNED.get(text)
    if found is None:
        from tests.test_machine_words import scan_source, unexcused
        found = _SCANNED[text] = [str(finding) for finding in
                                  unexcused(scan_source(text, path=FACTS_PATH))]
    return list(found)


# --------------------------------------------------------------------------
# Stability: the same games, the same answers
# --------------------------------------------------------------------------


class Committed(NamedTuple):
    """What the files the probe writes hold as they stand: the fixture's
    text, None where there is none, the ``GAMES`` ``contents_facts.py``
    names, ``()`` where it names none (the stand-in, or no file), and a C11
    fault for each of the two whose bytes are not UTF-8, ``()`` where both
    read (:func:`committed_text`). A file named in ``unread`` is read as
    none, and nothing is held while one is: :func:`committed_document`
    gives its fault and no document."""

    fixture: str | None
    games: tuple
    unread: tuple = ()


def facts_games(source) -> tuple:
    """The ``GAMES`` a ``contents_facts.py`` source names, read without
    running it; ``()`` where it names none it can read."""
    if source is None:
        return ()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return ()
    for node in tree.body:
        target, value = None, None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        if isinstance(target, ast.Name) and target.id == "GAMES":
            try:
                games = ast.literal_eval(value)
            except ValueError:
                return ()
            if isinstance(games, tuple) and all(
                    isinstance(pair, tuple) and len(pair) == 2 for pair in games):
                return games
            return ()
    return ()


def committed_text(path: str, name: str) -> tuple:
    """``(text, fault)``: the file at ``path`` as UTF-8 text, ``(None,
    None)`` where there is no file, and ``(None, fault)`` where its bytes
    are not UTF-8, the C11 fault naming the file as ``name``, the path
    ``git show`` takes. Never text with a byte replaced: one byte of a
    fixture's answer replaced read as that answer moved for the same games,
    and in ``contents_facts.py``'s ``GAMES`` as a module naming no games,
    either sending the steward after a change in the game that did not
    happen."""
    data = _on_disk(path)
    if data is None:
        return None, None
    try:
        return data.decode("utf-8"), None
    except UnicodeDecodeError as error:
        return None, (f"C11: the committed {name} is not UTF-8 ({error}): restore it "
                      f"as git has it (git show HEAD:{name})")


def committed_files() -> Committed:
    """The fixture and ``contents_facts.py`` as they stand on disk, each
    read as UTF-8 text, and the fault of each whose bytes are not
    (:func:`committed_text`), the fixture's first."""
    fixture, fixture_fault = committed_text(FIXTURE_CONTENTS, "fixtures/contents.json")
    source, facts_fault = committed_text(FACTS_OUT, "heaton_voxel/craft/contents_facts.py")
    return Committed(fixture, facts_games(source),
                     tuple(fault for fault in (fixture_fault, facts_fault)
                           if fault is not None))


#: The JSON type each section of the fixture is, as :func:`vendored`
#: composes it (``entities`` null until the entities are read): what a
#: committed fixture is held to before C11 holds its sections, one by one.
SECTION_TYPES = {"format": int, "games": list, "bootstrap": dict, "kinds": dict,
                 "block_entities": dict, "stacks": dict, "plain_stacks": dict,
                 "signals": list, "witnesses": dict, "entities": (dict, type(None))}
_SECTION_WORDS = {int: "a whole number", list: "a list", dict: "a mapping",
                  (dict, type(None)): "a mapping or null"}


def _unshaped(document) -> str | None:
    """Why ``document`` is no fixture -- no mapping, a section missing or
    more than ``contents_cases.TOP``, or a section of another JSON type
    than :data:`SECTION_TYPES` gives it -- or None where it is shaped as
    one. Its sections' own entries are C11's to hold, and a case the corpus
    has added since is no fault here."""
    if not isinstance(document, dict):
        return "it is no mapping"
    missing = sorted(set(contents_cases.TOP) - set(document))
    extra = sorted(set(document) - set(contents_cases.TOP))
    if missing or extra:
        return "; ".join(([f"it lacks {', '.join(missing)}"] if missing else [])
                         + ([f"it also holds {', '.join(extra)}"] if extra else []))
    wrong = [key for key in contents_cases.TOP
             if not isinstance(document[key], SECTION_TYPES[key])
             or isinstance(document[key], bool)]
    if wrong:
        return "; ".join(f"its {key} is not {_SECTION_WORDS[SECTION_TYPES[key]]}"
                         for key in wrong)
    return None


def committed_document(committed: Committed, games) -> tuple:
    """``(document, faults)``: the committed fixture as a JSON document, or
    None where there is none. A committed file that is not UTF-8 (the
    fixture or ``contents_facts.py``, ``unread``), a fixture that does not
    read, or is not shaped as one (:func:`_unshaped`), is a fault (it
    cannot be held, and git has it), and so is a missing one where
    ``contents_facts.py`` names the games this run reads: the answers would
    otherwise go unheld. While a file is unread its faults are all this
    gives: the run is refused on them, and held whole once git's copy is
    back."""
    if committed.unread:
        return None, list(committed.unread)
    run = [[game.data_version, game.game] for game in games]
    restore = "restore it as git has it (git show HEAD:fixtures/contents.json)"
    if committed.fixture is None:
        if committed.games and [list(pair) for pair in committed.games] == run:
            return None, [f"C11: contents_facts.py names the games this run reads, and "
                          f"fixtures/contents.json is missing, so nothing holds the "
                          f"answers to what was committed: {restore}"]
        return None, []
    try:
        document = json.loads(committed.fixture)
    except ValueError as error:
        return None, [f"C11: the committed fixtures/contents.json does not read "
                      f"({error}): {restore}"]
    why = _unshaped(document)
    if why is not None:
        return None, [f"C11: the committed fixtures/contents.json is no fixture ({why}): "
                      f"{restore}"]
    return document, []


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _moved(section: str, before, after, replace=()) -> list:
    """Each entry of ``before`` (a mapping by name) that ``after`` lacks or
    holds otherwise, but those named in ``replace``, each naming what of it
    moved."""
    if not isinstance(before, dict):
        return [] if _canonical(before) == _canonical(after) else [
            f"C11: {section} moved for the same games"]
    after = after if isinstance(after, dict) else {}
    out = []
    for name, value in sorted(before.items()):
        if name in replace:
            continue
        if name not in after:
            out.append(f"C11: {section} {name} is committed, and this run answers none")
        elif _canonical(value) != _canonical(after[name]):
            fields = ([field for field in sorted(set(value) | set(after[name]))
                       if _canonical(value.get(field)) != _canonical(after[name].get(field))]
                      if isinstance(value, dict) and isinstance(after[name], dict) else [])
            out.append(f"C11: {section} {name} moved for the same games"
                       + (f" ({', '.join(fields)})" if fields else ""))
    return out


def stability_faults(old, document: dict, *, replace=()) -> list:
    """C11: where the committed fixture ``old`` names the games this run
    reads, every section of it comes out unchanged -- every kind and its
    templates, every case's answer, every signal row, every witness, every
    entity answer and template -- but the driver's digest the entity answers
    name (``entities``' ``bench``), and the answers of the cases ``replace``
    names (block entity, stack and entity cases; never a template, a row or
    a witness). A name ``replace`` gives that is no committed case of these
    games is a fault, every name it gives where no committed fixture names
    them. New kinds and cases are added freely; a new game holds nothing."""
    same = old is not None and old.get("games") == document["games"]
    replace = set(replace)
    old_entities = (old.get("entities") if same and isinstance(old.get("entities"), dict)
                    else {})
    known = set()
    if same:
        for section in (old.get("block_entities"), old.get("stacks"),
                        old_entities.get("cases")):
            known |= set(section) if isinstance(section, dict) else set()
    faults = [f"C11: --replace {name} names no committed case of these games"
              for name in sorted(replace - known)]
    if not same:
        return faults
    for key, before in sorted(old.items()):
        after = document.get(key, _ABSENT)
        if after is _ABSENT:
            faults.append(f"C11: the committed fixture's {key} is gone from this run")
        elif key in ("block_entities", "stacks"):
            faults += _moved(key, before, after, replace)
        elif key in ("kinds", "witnesses"):
            faults += _moved(key, before, after)
        elif key == "signals":
            rows = {" ".join(row.split(" ")[:3]): row for row in after
                    if isinstance(row, str)} if isinstance(after, list) else {}
            for row in before if isinstance(before, list) else []:
                head = " ".join(str(row).split(" ")[:3])
                if rows.get(head) != row:
                    faults.append(f"C11: the signal row {head} moved for the same games: "
                                  f"committed {row!r}, now {rows.get(head)!r}")
        elif key == "entities":
            if not isinstance(before, dict):
                continue
            if not isinstance(after, dict):
                faults.append("C11: the committed entity answers are gone from this run")
                continue
            for field, held in sorted(before.items()):
                if field == "bench":
                    continue
                if field == "cases":
                    faults += _moved("entities case", held, after.get(field), replace)
                elif field == "kinds":
                    faults += _moved("entities kind", held, after.get(field))
                elif _canonical(held) != _canonical(after.get(field)):
                    faults.append(f"C11: the entities' {field} moved for the same games: "
                                  f"{held!r}, now {after.get(field)!r}")
        elif _canonical(before) != _canonical(after):
            faults.append(f"C11: {key} moved for the same games: committed "
                          f"{_canonical(before)}, now {_canonical(after)}")
    return faults


def summary(document: dict, old) -> list:
    """What the run read, in lines, and whether every committed answer
    stood: the games, the kinds and blocks read, the cases and how many
    each older game's fixer carried, the stacks and the plain sweep, the
    signal rows, the witnesses, the entity cases and the driver, and what
    moved since the committed fixture of the same games."""
    versions = [version for version, _ in document["games"]]
    lines = ["  games: " + ", ".join(f"{game} (DataVersion {version})"
                                     for version, game in document["games"])]
    lines.append(f"  kinds: {len(document['kinds'])}, on "
                 + ", ".join(f"{sum(len(held['blocks'][str(version)]) for held in document['kinds'].values())}"
                             f" blocks at {version}" for version in versions))
    cases = document["block_entities"]
    lines.append(f"  block entity cases: {len(cases)} at each game"
                 + "".join(f"; carried from {older}: "
                           f"{sum(case['carried'][str(older)] for case in cases.values())}"
                           f" of {len(cases)}" for older in versions[:-1]))
    lines.append(f"  stacks: {len(document['stacks'])}; the plain sweep: "
                 + ", ".join(f"{swept['held']} of {swept['asked']} items at {version}"
                             for version, swept in sorted(document["plain_stacks"].items())))
    lines.append(f"  signal rows: {len(document['signals'])}; witnesses: "
                 f"{len(document['witnesses'])}")
    entities = document["entities"]
    if entities:
        lines.append(f"  entity cases: {len(entities['cases'])} at "
                     f"{entities['data_version']}, through tools/gametest/Bench.java "
                     f"{entities['bench'][:12]}")
    else:
        lines.append("  entity cases: none read")
    if old is None or old.get("games") != document["games"]:
        lines.append("  no committed fixture of these games: every answer is new")
        return lines
    moved = []
    for section in ("block_entities", "stacks"):
        before, after = old.get(section) or {}, document[section]
        moved += [name for name in sorted(before)
                  if name in after and _canonical(before[name]) != _canonical(after[name])]
    old_entities = old.get("entities") or {}
    if entities and old_entities:
        moved += [name for name, held in sorted((old_entities.get("cases") or {}).items())
                  if name in entities["cases"]
                  and _canonical(held) != _canonical(entities["cases"][name])]
        if old_entities.get("bench") != entities["bench"]:
            lines.append(f"  the driver's digest moved: {old_entities.get('bench')} to "
                         f"{entities['bench']}")
    lines.append("  answers replaced: " + ", ".join(moved) if moved
                 else "  every committed answer as it stood")
    return lines


# --------------------------------------------------------------------------
# Judging
# --------------------------------------------------------------------------


def judge(games, request: dict, answers: dict, entities, *, replace=(),
          skip_entities: bool = False, committed: Committed | None = None) -> tuple:
    """``(faults, outputs)``: every fault gates C1 to C12 find in the games'
    answers, and the ``(path, text)`` of each file composed from them, the
    fixture first and ``contents_facts.py`` last. C1 to C10 judge the
    answers; only where they find nothing is the fixture composed, held to
    the committed one (C11, ``committed`` as :func:`committed_files` reads
    it unless given) and read back (C12), and only where those find nothing
    too are the outputs given: one fault of any gate gives none.
    ``entities`` None (``--skip-entities``) keeps the committed entity
    answers as they stand. Where nothing faults, what was read is printed
    (:func:`summary`)."""
    faults = version_faults(games, answers)
    if faults:
        return faults, []
    faults += binding_faults(games, answers)
    faults += kind_faults(games, request, answers)
    faults += template_faults(games, request, answers)
    faults += case_faults(games, answers, read_templates(games, request, answers))
    faults += stack_faults(games, answers)
    faults += signal_faults(games, request, answers)
    fixed, carried = fix_faults(games, answers)
    faults += fixed
    if entities is not None:
        faults += entity_faults(games[-1], entities)
    faults += witness_faults(games, answers, entities)
    if faults:
        return faults, []
    old, held = committed_document(committed_files() if committed is None else committed,
                                   games)
    faults += held
    document = vendored(games, request, answers, entities, carried=carried, committed=old)
    faults += stability_faults(old, document, replace=replace)
    fixture_text = compose_fixture(document)
    facts_text = compose_facts(document)
    faults += readback_faults(document, fixture_text, facts_text)
    if faults:
        return faults, []
    if skip_entities:
        print("  --skip-entities: the entity answers kept as committed")
    for line in summary(document, old):
        print(line)
    return faults, [(FIXTURE_CONTENTS, fixture_text), (FACTS_OUT, facts_text)]


# --------------------------------------------------------------------------
# Writing, or not
# --------------------------------------------------------------------------


def _shown(path: str) -> str:
    """``path`` as the run prints it: from the repository's root where it
    has a way there, as given where it has none -- on Windows a path on
    another drive than the checkout, where ``relpath`` raises
    ``ValueError``."""
    try:
        return os.path.relpath(path, REPO_ROOT)
    except ValueError:
        return path


def _on_disk(path: str):
    """The bytes at ``path``, or None where there is no file."""
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def conclude(outputs, faults, *, check: bool) -> int:
    """The run's end, and its exit code. Every fault is printed and nothing
    is written (1). Otherwise each ``(path, text)`` of ``outputs`` is held to
    the file at ``path`` byte for byte (its text as UTF-8): with ``check``,
    nothing is written, and each file whose composition differs is named
    (1), or none does (0); without it, the files that differ are written by
    ``write_all`` in the order given (0), a file already as composed left
    alone."""
    if faults:
        for fault in faults:
            print(f"  fault: {fault}")
        print(f"refused: {len(faults)} faults, nothing written")
        return 1
    changed = [(path, text) for path, text in outputs
               if _on_disk(path) != text.encode("utf-8")]
    if not changed:
        print("every file already as composed: nothing written")
        return 0
    if check:
        for path, _ in changed:
            print(f"  differs: {_shown(path)}")
        print(f"--check: {len(changed)} of {len(outputs)} files differ from their "
              f"composition; nothing written")
        return 1
    write_all(changed)
    for path, _ in changed:
        print(f"wrote {_shown(path)}")
    return 0


# --------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------


def parse_arguments(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", action="append", required=True, metavar="VERSION",
                        help="an installed game version, e.g. 26.3; at least twice, "
                             "each another DataVersion")
    parser.add_argument("--check", action="store_true",
                        help="run, gate and compose everything and write nothing; "
                             "exit 1 naming each file whose composition differs")
    parser.add_argument("--skip-entities", action="store_true",
                        help="launch no test server, and keep the committed entity "
                             "answers as they stand")
    parser.add_argument("--replace", action="extend", nargs="+", default=[],
                        metavar="NAME",
                        help="a committed case of the same games whose answer may "
                             "change; every name counts, however many times "
                             "--replace is given")
    parser.add_argument("--keep", action="store_true",
                        help="keep each game's work directory")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    try:
        args = parse_arguments(argv)
    except SystemExit as stop:  # argparse has printed the help, or why not
        return stop.code if isinstance(stop.code, int) else 2
    try:
        games = installed(args.version)
    except Usage as refused:
        print(f"refused: {refused}", file=sys.stderr)
        return 2
    started = time.monotonic()
    try:
        request = corpus_request(games)
        print("asking " + ", then ".join(f"{game.game} (DataVersion {game.data_version})"
                                         for game in games))
        answers = ask_games(games, request, keep=args.keep)
        entities = (None if args.skip_entities
                    else ask_entities(games[-1], keep=args.keep))
        print(f"  the games answered in {time.monotonic() - started:.0f} s")
        faults, outputs = judge(games, request, answers, entities,
                                replace=args.replace, skip_entities=args.skip_entities)
    except (GameFailed, Refusal) as refused:
        print(f"refused: {refused}")
        print("nothing written")
        return 1
    return conclude(outputs, faults, check=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
