// The game-side half of tools/game_harness.py: run each scenario as a test
// function in the game's own headless test server, and write down what the
// game did.
//
// Run by tools/game_harness.py in single-file source mode with the game's
// classpath, never by hand:
//
//   java -cp <game classpath> -Dheaton.bench.in=<dir> -Dheaton.bench.out=<dir>
//        [-Dheaton.bench.seed=<dir>] tools/gametest/Bench.java
//        --universe <dir> --packs <dir> --report <file> --tests heaton_voxel:*
//
// Every scenario in the input directory becomes one test function,
// heaton_voxel:<id>, which a test instance in the generated data pack names.
// The function performs the scenario's steps tick by tick, records every
// observation in a result file, and always succeeds: a machine that
// misbehaves is data, so a failed test, a timeout or a missing result file
// is the harness failing, never the machine.
//
// Nothing here may touch a registry-backed class before the test server
// bootstraps the game: a loader registered after bootstrap is silently
// ignored, and a registry class touched before it dies with "Not
// bootstrapped". So main() reads the scenarios as plain JSON, registers the
// loader and hands over; game types are first used inside the functions.

import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.stream.Stream;

import net.minecraft.SharedConstants;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestMainUtil;
import net.minecraft.gametest.framework.TestFunctionLoader;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

public class Bench {
    private static final String NAMESPACE = "heaton_voxel";

    public static void main(String[] args) throws Exception {
        // What net.minecraft.gametest.Main does first: the data fixers ask
        // the game's version during bootstrap. It reads version.json and
        // touches no registry.
        SharedConstants.tryDetectVersion();
        Path in = Path.of(required("heaton.bench.in"));
        Path out = Path.of(required("heaton.bench.out"));
        String seed = System.getProperty("heaton.bench.seed");
        Files.createDirectories(out);
        List<Scenario> scenarios = Scenario.readAll(in);
        Map<String, Integer> runs = new HashMap<>();
        TestFunctionLoader.registerLoader(new TestFunctionLoader() {
            @Override
            public void load(BiConsumer<ResourceKey<Consumer<GameTestHelper>>, Consumer<GameTestHelper>> register) {
                for (Scenario scenario : scenarios) {
                    register.accept(
                            ResourceKey.create(Registries.TEST_FUNCTION,
                                    Identifier.fromNamespaceAndPath(NAMESPACE, scenario.id)),
                            helper -> {
                                int run = runs.merge(scenario.id, 1, Integer::sum);
                                new Run(scenario, helper, out, run).start();
                            });
                }
            }
        });
        GameTestMainUtil.runGameTestServer(args, universe -> seedUniverse(universe, seed));
    }

    private static String required(String key) {
        String value = System.getProperty(key);
        if (value == null) {
            throw new IllegalArgumentException("-D" + key + " is required");
        }
        return value;
    }

    // Copy a directory of world files (region files under dimensions/...)
    // into the test world before the server opens it, so the game loads
    // chunks this library wrote instead of generating them.
    private static void seedUniverse(String universe, String seed) {
        if (seed == null) {
            return;
        }
        Path source = Path.of(seed);
        Path target = Path.of(universe, "gametestworld");
        try (Stream<Path> files = Files.walk(source)) {
            for (Path file : (Iterable<Path>) files.filter(Files::isRegularFile).sorted()::iterator) {
                Path destination = target.resolve(source.relativize(file).toString());
                Files.createDirectories(destination.getParent());
                Files.copy(file, destination, StandardCopyOption.REPLACE_EXISTING);
            }
        } catch (IOException e) {
            throw new UncheckedIOException("seeding the test world from " + source, e);
        }
    }

    // A scenario as the Python side wrote it: plain JSON, read before the
    // game is bootstrapped, so nothing in it is a game type.
    static final class Scenario {
        final String id;
        final int[] size;
        final long maxTicks;
        final List<JsonObject> steps = new ArrayList<>();

        Scenario(JsonObject json) {
            id = json.get("id").getAsString();
            size = ints(json, "size");
            maxTicks = json.get("max_ticks").getAsLong();
            for (JsonElement step : json.getAsJsonArray("steps")) {
                steps.add(step.getAsJsonObject());
            }
        }

        static List<Scenario> readAll(Path directory) throws IOException {
            List<Scenario> scenarios = new ArrayList<>();
            try (Stream<Path> files = Files.list(directory)) {
                for (Path file : (Iterable<Path>) files.filter(f -> f.toString().endsWith(".json")).sorted()::iterator) {
                    String text = Files.readString(file, StandardCharsets.UTF_8);
                    scenarios.add(new Scenario(JsonParser.parseString(text).getAsJsonObject()));
                }
            }
            return scenarios;
        }
    }

    static int[] ints(JsonObject json, String key) {
        JsonArray array = json.getAsJsonArray(key);
        int[] values = new int[array.size()];
        for (int i = 0; i < values.length; i++) {
            values[i] = array.get(i).getAsInt();
        }
        return values;
    }

    static JsonArray array(BlockPos pos) {
        JsonArray array = new JsonArray();
        array.add(pos.getX());
        array.add(pos.getY());
        array.add(pos.getZ());
        return array;
    }

    // One execution of one scenario, driven by a pump that runs once a tick.
    // Steps run in the order given; "wait" holds the rest for that many
    // ticks and "await_ticking" until the chunks under a box really tick.
    // The pump is one distinct runnable per tick, every one scheduled before
    // the test's first tick: the runner keeps its scheduled runnables in a
    // hash map keyed by the runnable, runs those due on one tick in no fixed
    // order, and is iterating that map whenever a runnable runs, so nothing
    // is added to it later.
    static final class Run {
        final Scenario scenario;
        final GameTestHelper helper;
        final ServerLevel level;
        final Path out;
        final int run;
        final JsonObject result = new JsonObject();
        final JsonArray events = new JsonArray();
        final JsonObject snapshots = new JsonObject();
        final List<Sampler> samplers = new ArrayList<>();
        final List<ServerPlayer> players = new ArrayList<>();
        int index;
        long resumeAt;
        long awaitingSince = -1;
        boolean done;

        Run(Scenario scenario, GameTestHelper helper, Path out, int run) {
            this.scenario = scenario;
            this.helper = helper;
            this.level = helper.getLevel();
            this.out = out;
            this.run = run;
        }

        void start() {
            result.addProperty("id", scenario.id);
            result.addProperty("run", run);
            result.add("origin", array(helper.absolutePos(BlockPos.ZERO)));
            result.addProperty("rotation", helper.getTestRotation().name());
            result.addProperty("dimension", level.dimension().identifier().toString());
            for (long tick = 1; tick < scenario.maxTicks; tick++) {
                long now = tick;
                helper.runAtTickTime(now, () -> pump(now));
            }
            pump(0);
        }

        void pump(long tick) {
            if (done) {
                return;
            }
            for (Sampler sampler : samplers) {
                sampler.at(tick);
            }
            List<JsonObject> steps = scenario.steps;
            while (index < steps.size() && tick >= resumeAt) {
                JsonObject step = steps.get(index);
                String op = step.get("op").getAsString();
                if (op.equals("wait")) {
                    resumeAt = tick + step.get("ticks").getAsLong();
                    index++;
                    continue;
                }
                if (op.equals("await_ticking")) {
                    List<Long> waiting = notTicking(relative(step, "from"), relative(step, "to"));
                    long limit = step.has("timeout") ? step.get("timeout").getAsLong() : 600;
                    if (awaitingSince < 0) {
                        awaitingSince = tick;
                    }
                    if (waiting.isEmpty() || tick - awaitingSince > limit) {
                        JsonObject event = event(tick, waiting.isEmpty() ? op : "error");
                        event.addProperty("waited", tick - awaitingSince);
                        if (!waiting.isEmpty()) {
                            event.addProperty("error", waiting.size() + " chunks still not ticking after "
                                    + limit + " ticks");
                        }
                        events.add(event);
                        awaitingSince = -1;
                        index++;
                        continue;
                    }
                    return;
                }
                try {
                    perform(tick, step);
                } catch (Throwable error) {
                    JsonObject event = event(tick, "error");
                    event.addProperty("step", step.toString());
                    event.addProperty("error", error.toString());
                    events.add(event);
                }
                index++;
                if (index == steps.size()) {
                    resumeAt = tick + 1;
                }
            }
            if (index >= steps.size() && tick >= resumeAt) {
                done = true;
                finish();
            }
        }

        // The chunks under an absolute box that are not yet ticking: loaded
        // is not enough, since a loaded chunk runs no scheduled tick.
        List<Long> notTicking(BlockPos from, BlockPos to) {
            List<Long> waiting = new ArrayList<>();
            for (int cx = from.getX() >> 4; cx <= to.getX() >> 4; cx++) {
                for (int cz = from.getZ() >> 4; cz <= to.getZ() >> 4; cz++) {
                    long chunk = ChunkPos.pack(cx, cz);
                    // What the runner waits on for a test's own chunks, and
                    // what a scheduled tick needs besides block ticking.
                    if (!level.getChunkSource().isPositionTicking(chunk)
                            || !level.areEntitiesActuallyLoadedAndTicking(new ChunkPos(cx, cz))) {
                        waiting.add(chunk);
                    }
                }
            }
            return waiting;
        }

        // Something sampled at fixed ticks while the steps go on.
        interface Sampler {
            void at(long tick);
        }

        JsonObject event(long tick, String op) {
            JsonObject event = new JsonObject();
            event.addProperty("tick", tick);
            event.addProperty("op", op);
            return event;
        }

        BlockPos relative(JsonObject step, String key) {
            int[] at = ints(step, key);
            return new BlockPos(at[0], at[1], at[2]);
        }

        BlockPos absoluteOf(JsonObject step, String key) {
            return helper.absolutePos(relative(step, key));
        }

        static String state(BlockState state) {
            return BlockStateParser.serialize(state);
        }

        String blockEntity(BlockPos absolute) {
            BlockEntity entity = level.getBlockEntity(absolute);
            return entity == null ? null : entity.saveWithoutMetadata(level.registryAccess()).toString();
        }

        void perform(long tick, JsonObject step) {
            String op = step.get("op").getAsString();
            switch (op) {
                case "snapshot" -> snapshot(tick, step.get("name").getAsString());
                case "wake" -> wake(tick, step.has("from") ? absoluteCells(relative(step, "from"), relative(step, "to")) : null);
                case "pull" -> {
                    helper.pullLever(relative(step, "at"));
                    events.add(event(tick, op));
                }
                case "press" -> {
                    helper.pressButton(relative(step, "at"));
                    events.add(event(tick, op));
                }
                case "pulse" -> {
                    helper.pulseRedstone(relative(step, "at"), step.get("ticks").getAsLong());
                    events.add(event(tick, op));
                }
                case "set_time" -> {
                    helper.setTime(step.get("time").getAsLong());
                    events.add(event(tick, op));
                }
                case "record" -> {
                    BlockPos absolute = absoluteOf(step, "at");
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    event.addProperty("state", state(level.getBlockState(absolute)));
                    String entity = blockEntity(absolute);
                    if (entity != null) {
                        event.addProperty("block_entity", entity);
                    }
                    if (step.has("label")) {
                        event.add("label", step.get("label"));
                    }
                    events.add(event);
                }
                case "read_abs" -> {
                    BlockPos absolute = relative(step, "at");
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    event.addProperty("state", state(level.getBlockState(absolute)));
                    long chunk = ChunkPos.pack(absolute);
                    event.addProperty("ticking", level.getChunkSource().isPositionTicking(chunk));
                    event.addProperty("entities_loaded", level.areEntitiesLoaded(chunk));
                    event.addProperty("ticks_blocks", level.shouldTickBlocksAt(chunk));
                    BlockState here = level.getBlockState(absolute);
                    event.addProperty("tick_scheduled", level.getBlockTicks().hasScheduledTick(absolute, here.getBlock()));
                    String entity = blockEntity(absolute);
                    if (entity != null) {
                        event.addProperty("block_entity", entity);
                    }
                    events.add(event);
                }
                case "pull_abs" -> {
                    BlockPos absolute = relative(step, "at");
                    BlockState found = level.getBlockState(absolute);
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    event.addProperty("state", state(found));
                    if (found.getBlock() instanceof LeverBlock lever) {
                        lever.pull(found, level, absolute, null);
                        event.addProperty("pulled", true);
                    } else {
                        event.addProperty("pulled", false);
                    }
                    events.add(event);
                }
                case "force_abs" -> {
                    // Force-load every chunk under an absolute box, as the
                    // runner does for a test's own box: a chunk that is only
                    // loaded answers reads but runs no block event (a
                    // piston), no block-entity tick (a hopper) and no
                    // scheduled tick until it is ticking.
                    BlockPos from = relative(step, "from");
                    BlockPos to = relative(step, "to");
                    JsonObject event = event(tick, op);
                    JsonArray chunks = new JsonArray();
                    for (int cx = from.getX() >> 4; cx <= to.getX() >> 4; cx++) {
                        for (int cz = from.getZ() >> 4; cz <= to.getZ() >> 4; cz++) {
                            level.setChunkForced(cx, cz, true);
                            JsonArray chunk = new JsonArray();
                            chunk.add(cx);
                            chunk.add(cz);
                            chunks.add(chunk);
                        }
                    }
                    event.add("chunks", chunks);
                    events.add(event);
                }
                case "player_abs" -> {
                    // Stand the framework's mock player at absolute
                    // coordinates and register the move with the chunk map,
                    // which loads chunks round it the way a player's do.
                    BlockPos absolute = relative(step, "at");
                    ServerPlayer player = mockPlayer();
                    player.teleportTo(absolute.getX() + 0.5, absolute.getY(), absolute.getZ() + 0.5);
                    level.getChunkSource().move(player);
                    players.add(player);
                    JsonObject event = event(tick, op);
                    event.add("at", array(player.blockPosition()));
                    events.add(event);
                }
                case "place_abs" -> {
                    // Write one state at absolute coordinates with a full
                    // update, as a player's placement would settle it.
                    BlockPos absolute = relative(step, "at");
                    BlockState placed;
                    try {
                        placed = BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK,
                                step.get("state").getAsString(), false).blockState();
                    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
                        throw new IllegalArgumentException(e.getMessage(), e);
                    }
                    level.setBlock(absolute, placed, Block.UPDATE_ALL);
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    event.addProperty("state", state(level.getBlockState(absolute)));
                    events.add(event);
                }
                case "snapshot_abs" -> snapshotBox(tick, step.get("name").getAsString(),
                        relative(step, "from"), relative(step, "to"), false);
                case "spawn_watch" -> spawnWatch(tick, step);
                default -> throw new IllegalArgumentException("unknown step " + op);
            }
        }

        // Every cell of the structure, in y, z, x order, as the game holds it.
        List<BlockPos> structureCells() {
            List<BlockPos> cells = new ArrayList<>();
            int[] size = scenario.size;
            for (int y = 0; y < size[1]; y++) {
                for (int z = 0; z < size[2]; z++) {
                    for (int x = 0; x < size[0]; x++) {
                        cells.add(new BlockPos(x, y, z));
                    }
                }
            }
            return cells;
        }

        void snapshot(long tick, String name) {
            int[] size = scenario.size;
            snapshotBox(tick, name, BlockPos.ZERO, new BlockPos(size[0] - 1, size[1] - 1, size[2] - 1), true);
        }

        void snapshotBox(long tick, String name, BlockPos from, BlockPos to, boolean relative) {
            LinkedHashMap<String, Integer> palette = new LinkedHashMap<>();
            JsonArray cells = new JsonArray();
            JsonObject entities = new JsonObject();
            for (int y = from.getY(); y <= to.getY(); y++) {
                for (int z = from.getZ(); z <= to.getZ(); z++) {
                    for (int x = from.getX(); x <= to.getX(); x++) {
                        BlockPos cell = new BlockPos(x, y, z);
                        BlockPos absolute = relative ? helper.absolutePos(cell) : cell;
                        String text = state(level.getBlockState(absolute));
                        cells.add(palette.computeIfAbsent(text, k -> palette.size()));
                        String entity = blockEntity(absolute);
                        if (entity != null) {
                            entities.addProperty(x + "," + y + "," + z, entity);
                        }
                    }
                }
            }
            JsonObject snapshot = new JsonObject();
            snapshot.addProperty("tick", tick);
            snapshot.add("from", array(from));
            snapshot.add("to", array(to));
            JsonArray names = new JsonArray();
            palette.keySet().forEach(names::add);
            snapshot.add("palette", names);
            snapshot.add("cells", cells);
            snapshot.add("block_entities", entities);
            snapshots.add(name, snapshot);
        }

        // The first block update a world written offline would get: every
        // cell, in y, z, x order, re-derived from its neighbors' shapes,
        // then told a neighbor changed. What changes at once is recorded;
        // what follows from scheduled ticks is for a later snapshot.
        // Cells of an absolute box, in y, z, x order, already absolute.
        List<BlockPos> absoluteCells(BlockPos from, BlockPos to) {
            List<BlockPos> cells = new ArrayList<>();
            for (int y = from.getY(); y <= to.getY(); y++) {
                for (int z = from.getZ(); z <= to.getZ(); z++) {
                    for (int x = from.getX(); x <= to.getX(); x++) {
                        cells.add(new BlockPos(x, y, z));
                    }
                }
            }
            return cells;
        }

        BlockPos placed(BlockPos cell, boolean absolute) {
            return absolute ? cell : helper.absolutePos(cell);
        }

        void wake(long tick, List<BlockPos> absoluteBox) {
            boolean absolute = absoluteBox != null;
            List<BlockPos> cells = absolute ? absoluteBox : structureCells();
            Map<BlockPos, BlockState> before = new LinkedHashMap<>();
            for (BlockPos cell : cells) {
                before.put(cell, level.getBlockState(placed(cell, absolute)));
            }
            for (BlockPos cell : cells) {
                BlockPos at = placed(cell, absolute);
                BlockState found = level.getBlockState(at);
                BlockState updated = Block.updateFromNeighbourShapes(found, level, at);
                if (updated != found) {
                    level.setBlock(at, updated, Block.UPDATE_ALL);
                }
            }
            for (BlockPos cell : cells) {
                BlockPos at = placed(cell, absolute);
                BlockState found = level.getBlockState(at);
                level.neighborChanged(found, at, found.getBlock(), null, false);
            }
            JsonObject event = event(tick, "wake");
            JsonArray changed = new JsonArray();
            for (BlockPos cell : cells) {
                BlockState now = level.getBlockState(placed(cell, absolute));
                BlockState was = before.get(cell);
                if (now != was) {
                    JsonObject change = new JsonObject();
                    change.add("at", array(cell));
                    change.addProperty("was", state(was));
                    change.addProperty("now", state(now));
                    changed.add(change);
                }
            }
            event.add("changed", changed);
            events.add(event);
        }

        // Natural spawning with a mock player standing where a player would:
        // the counts of monsters inside a box, sampled every so many ticks.
        @SuppressWarnings("removal")  // the test framework's own mock player
        void spawnWatch(long tick, JsonObject step) {
            if (step.has("time")) {
                helper.setTime(step.get("time").getAsLong());
            }
            BlockPos standing = relative(step, "player");
            ServerPlayer player = helper.makeMockServerPlayerInLevel();
            Vec3 at = helper.absoluteVec(new Vec3(standing.getX() + 0.5, standing.getY(), standing.getZ() + 0.5));
            player.teleportTo(at.x, at.y, at.z);
            // A mock player has no connection the server ticks, so moving it
            // never reaches the chunk map, whose distance manager decides
            // which chunks may spawn: tell it, as a real player's movement
            // packet would.
            level.getChunkSource().move(player);
            int[] box = ints(step, "box");
            AABB inside = AABB.encapsulatingFullBlocks(
                    helper.absolutePos(new BlockPos(box[0], box[1], box[2])),
                    helper.absolutePos(new BlockPos(box[3], box[4], box[5])));
            AABB near = new AABB(at.x - 128, at.y - 128, at.z - 128, at.x + 128, at.y + 128, at.z + 128);
            long every = step.get("every").getAsLong();
            long ticks = step.get("ticks").getAsLong();
            JsonArray samples = new JsonArray();
            result.add("spawn_watch", samples);
            BlockPos center = helper.absolutePos(new BlockPos((box[0] + box[3]) / 2, box[1], (box[2] + box[5]) / 2));
            JsonObject placed = event(tick, "spawn_watch");
            placed.add("player", array(player.blockPosition()));
            placed.add("room_cell", array(center));
            placed.add("diagnosis", spawnDiagnosis(center));
            events.add(placed);
            long first = tick + every;
            long last = tick + ticks;
            samplers.add(now -> {
                if (now < first || now > last || (now - tick) % every != 0) {
                    return;
                }
                JsonObject sample = new JsonObject();
                sample.addProperty("tick", now);
                sample.add("inside", count(level.getEntities((Entity) null, inside)));
                sample.add("near_player", count(level.getEntities((Entity) null, near)));
                sample.add("player", array(player.blockPosition()));
                sample.add("diagnosis", spawnDiagnosis(center));
                samples.add(sample);
                if (now + every > last) {
                    level.getServer().getPlayerList().remove(player);
                    for (Entity entity : level.getEntities((Entity) null, inside)) {
                        if (entity.getType().getCategory() == MobCategory.MONSTER) {
                            entity.discard();
                        }
                    }
                }
            });
        }

        // What the game says about spawning at a cell: what decides whether
        // a monster can appear there at all.
        JsonObject spawnDiagnosis(BlockPos absolute) {
            JsonObject json = new JsonObject();
            json.addProperty("difficulty", level.getDifficulty().name());
            json.addProperty("spawn_mobs", String.valueOf(level.getGameRules().get(GameRules.SPAWN_MOBS)));
            json.addProperty("spawn_monsters", String.valueOf(level.getGameRules().get(GameRules.SPAWN_MONSTERS)));
            json.addProperty("raw_brightness", level.getMaxLocalRawBrightness(absolute));
            json.addProperty("sky_brightness", level.getEffectiveSkyBrightness(absolute));
            ChunkPos chunk = ChunkPos.containing(absolute);
            json.addProperty("player_close_enough", level.getChunkSource().chunkMap.anyPlayerCloseEnoughForSpawning(chunk));
            json.addProperty("chunk_ticking", level.getChunkSource().isPositionTicking(chunk.pack()));
            json.addProperty("players", level.players().size());
            NaturalSpawner.SpawnState state = level.getChunkSource().getLastSpawnState();
            if (state != null) {
                json.addProperty("spawnable_chunks", state.getSpawnableChunkCount());
                json.addProperty("mob_counts", state.getMobCategoryCounts().toString());
            }
            json.addProperty("respawn", String.valueOf(level.getRespawnData()));
            return json;
        }

        JsonObject count(List<Entity> entities) {
            TreeMap<String, Integer> counts = new TreeMap<>();
            for (Entity entity : entities) {
                if (entity.getType().getCategory() == MobCategory.MONSTER) {
                    counts.merge(EntityType.getKey(entity.getType()).toString(), 1, Integer::sum);
                }
            }
            JsonObject json = new JsonObject();
            counts.forEach(json::addProperty);
            return json;
        }

        @SuppressWarnings("removal")  // the test framework's own mock player
        ServerPlayer mockPlayer() {
            return helper.makeMockServerPlayerInLevel();
        }

        void finish() {
            for (ServerPlayer player : players) {
                level.getServer().getPlayerList().remove(player);
            }
            result.add("events", events);
            result.add("snapshots", snapshots);
            Path file = out.resolve(scenario.id + "#" + run + ".json");
            Path partial = out.resolve(scenario.id + "#" + run + ".json.partial");
            try {
                Files.writeString(partial, new GsonBuilder().setPrettyPrinting().create().toJson(result),
                        StandardCharsets.UTF_8);
                Files.move(partial, file, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (IOException e) {
                throw new UncheckedIOException("writing " + file, e);
            }
            helper.succeed();
        }
    }
}
