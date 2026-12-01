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
//
// Two protocols share the file. An input with no "protocol" (or 1) is phase
// 0's: the runner places the case's structure and Run performs its steps,
// exactly as phase 0 ran them, with two ops added since for reading back a
// seeded world, put_abs and entities_abs. An input with "protocol": 2 is
// the machine bench's, whose test is a token and whose copies the driver
// places itself: the section "Protocol 2" below describes it, and
// tools/game_harness.py writes its inputs.

import com.google.common.collect.Sets;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.lang.reflect.InvocationTargetException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.stream.Stream;

import net.minecraft.SharedConstants;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestAssertException;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestMainUtil;
import net.minecraft.gametest.framework.TestFunctionLoader;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.TagParser;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityProcessor;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.vehicle.minecart.AbstractMinecart;
import net.minecraft.world.flag.FeatureFlagSet;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.level.gamerules.GameRule;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ButtonBlock;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.ObserverBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.ticks.LevelChunkTicks;
import net.minecraft.world.ticks.ScheduledTick;
import net.minecraft.world.ticks.TickContainerAccess;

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
        List<Scenario> scenarios = new ArrayList<>();
        List<Input> inputs = new ArrayList<>();
        Input.readAll(in, scenarios, inputs);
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
                for (Input input : inputs) {
                    register.accept(
                            ResourceKey.create(Registries.TEST_FUNCTION,
                                    Identifier.fromNamespaceAndPath(NAMESPACE, input.id)),
                            helper -> Execution.start(input, helper, out,
                                    runs.merge(input.id, 1, Integer::sum)));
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

    // What both protocols read and do of items and entities: what a
    // container holds and what lies loose in a box, a player's put, and the
    // entities that stand in a box as the game saves them. Item totals are by
    // the item's id (BuiltInRegistries.ITEM.getKey), components ignored, in a
    // TreeMap, so every copy holding the same reads the same text.
    static final class Contents {
        private Contents() {
        }

        static String id(ItemStack stack) {
            return BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        }

        // Every item a block entity holds, summed by id over its slots; null
        // where it is no Container.
        static TreeMap<String, Integer> items(BlockEntity entity) {
            if (!(entity instanceof Container container)) {
                return null;
            }
            TreeMap<String, Integer> totals = new TreeMap<>();
            for (int slot = 0; slot < container.getContainerSize(); slot++) {
                ItemStack stack = container.getItem(slot);
                if (!stack.isEmpty()) {
                    totals.merge(id(stack), stack.getCount(), Integer::sum);
                }
            }
            return totals;
        }

        // The items of the live item entities whose boxes meet a box, summed
        // by id.
        static TreeMap<String, Integer> loose(ServerLevel level, AABB box) {
            TreeMap<String, Integer> totals = new TreeMap<>();
            for (ItemEntity entity : level.getEntitiesOfClass(ItemEntity.class, box, Entity::isAlive)) {
                ItemStack stack = entity.getItem();
                if (!stack.isEmpty()) {
                    totals.merge(id(stack), stack.getCount(), Integer::sum);
                }
            }
            return totals;
        }

        static JsonObject json(Map<String, Integer> totals) {
            JsonObject json = new JsonObject();
            totals.forEach(json::addProperty);
            return json;
        }

        // The item a step or a condition names, held to one rule in both
        // protocols: an item BuiltInRegistries.ITEM holds, named by its whole
        // id, as Identifier.toString writes it -- Identifier.tryParse takes
        // "stone" and ":stone" for minecraft:stone (javap 26.3), and a total
        // keyed by the whole id would never find the short one -- and never
        // the air, which no stack holds (ItemStack.isEmpty is true of every
        // stack of Items.AIR, javap 26.3), so a put or a drop of it would be
        // one of nothing. Each refusal begins with the step's name, what.
        static Item item(String name, String what) {
            Identifier id = Identifier.tryParse(name);
            if (id == null || !BuiltInRegistries.ITEM.containsKey(id)) {
                throw new IllegalArgumentException(what + ": the game has no item " + name);
            }
            if (!id.toString().equals(name)) {
                throw new IllegalArgumentException(what + ": the item is " + name + ", not a whole id: write " + id);
            }
            Item item = BuiltInRegistries.ITEM.getValue(id);
            if (new ItemStack(item).isEmpty()) {
                throw new IllegalArgumentException(what + ": " + name + " is no item a stack holds");
            }
            return item;
        }

        // Whether totals hold exactly what a condition asks: its "count" of
        // its "item", or of every item together where the item is null.
        static boolean matches(Map<String, Integer> totals, JsonObject asked) {
            JsonElement item = asked.get("item");
            int total = 0;
            if (item == null || item.isJsonNull()) {
                for (int count : totals.values()) {
                    total += count;
                }
            } else {
                total = totals.getOrDefault(item.getAsString(), 0);
            }
            return total == asked.get("count").getAsInt();
        }

        // A player's put: count of the item into one slot of the container
        // at pos, with what was found written into the event. Slot.set is
        // Container.setItem then Container.setChanged (javap 26.3), and
        // setChanged is what tells a comparator beside the container, so the
        // put is those two calls. First refused, as a player is refused: no
        // Container at pos, a slot past its size, a slot holding another
        // item (ItemStack.isSameItemSameComponents), a stack past what the
        // slot takes (Container.getMaxStackSize, to which setItem would cut
        // it down without a word), and an item canPlaceItem refuses in that
        // slot. A refused put changes nothing and says why. "before" is the
        // slot as found, its item null where it was empty, and null where
        // there is no slot to read. An item the rule above refuses is no put
        // a player could make at all, so it throws: the input's fault, never
        // the machine's.
        static void put(ServerLevel level, BlockPos pos, String name, int count, int slot, JsonObject event) {
            ItemStack stack = new ItemStack(item(name, "put"), count);
            String item = id(stack);
            BlockState found = level.getBlockState(pos);
            BlockEntity entity = level.getBlockEntity(pos);
            JsonElement before = JsonNull.INSTANCE;
            String why = null;
            if (!(entity instanceof Container container)) {
                why = "no container";
            } else if (slot >= container.getContainerSize()) {
                why = "the container has " + container.getContainerSize() + " slots";
            } else {
                ItemStack held = container.getItem(slot);
                JsonObject was = new JsonObject();
                was.add("item", held.isEmpty() ? JsonNull.INSTANCE : new JsonPrimitive(id(held)));
                was.addProperty("count", held.getCount());
                before = was;
                int most = container.getMaxStackSize(stack);
                if (!held.isEmpty() && !ItemStack.isSameItemSameComponents(held, stack)) {
                    why = "the slot holds " + id(held)
                            + (held.getItem() == stack.getItem() ? " with other components" : "");
                } else if (held.getCount() + count > most) {
                    why = "the slot takes " + most + " at most";
                } else if (!container.canPlaceItem(slot, stack)) {
                    why = "the container takes no " + item + " in that slot";
                } else {
                    container.setItem(slot, stack.copyWithCount(held.getCount() + count));
                    container.setChanged();
                }
            }
            event.addProperty("slot", slot);
            event.addProperty("item", item);
            event.addProperty("count", count);
            event.addProperty("done", why == null);
            event.addProperty("found", BlockStateParser.serialize(found));
            event.add("before", before);
            if (why != null) {
                event.addProperty("why", why);
            }
        }

        // Every entity but a player whose box meets a box, in the order the
        // level gives them: its type's id, its position less origin, and
        // Entity.save into a TagValueOutput as SNBT (javap 26.3) -- null
        // where the game would not save it (a passenger, an entity removed).
        static JsonArray entities(ServerLevel level, AABB box, BlockPos origin) {
            JsonArray entities = new JsonArray();
            for (Entity entity : level.getEntities((Entity) null, box, e -> !(e instanceof Player))) {
                JsonObject json = new JsonObject();
                json.addProperty("id", EntityType.getKey(entity.getType()).toString());
                Vec3 at = entity.position();
                JsonArray pos = new JsonArray();
                pos.add(at.x - origin.getX());
                pos.add(at.y - origin.getY());
                pos.add(at.z - origin.getZ());
                json.add("pos", pos);
                TagValueOutput output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING,
                        entity.registryAccess());
                json.add("nbt", entity.save(output) ? new JsonPrimitive(output.buildResult().toString())
                        : JsonNull.INSTANCE);
                entities.add(json);
            }
            return entities;
        }
    }

    // The growth step of both protocols, random_tick (protocol 2) and
    // random_tick_abs (protocol 1): random ticks for a box, as the game
    // hands them out. ServerLevel.tickChunk gives a random tick to a state
    // that isRandomlyTicking by calling its randomTick with the level's own
    // random (javap 26.3); the bench's rules hold random_tick_speed at 0
    // (game_harness.BENCH_RULES), so a test has none but these.
    //
    // When it runs: in the driver's own tick, which comes after every
    // level's whole tick (MinecraftServer.tickChildren runs
    // GameTestTicker.tick last), while the game's own random ticks fall
    // inside the level's tick, after its scheduled ticks and before its
    // block events and block entities (ServerLevel.tick: LevelTicks.tick,
    // ServerChunkCache.tick, runBlockEvents, tickBlockEntities, in that
    // order, javap 26.3). So a growth and a stroke inside one game tick are
    // never shown in the game's own order, and a scenario waits ticks
    // between a growth and what it reads.
    //
    // What it does: once a game tick, every cell of the box in y, z, x
    // order whose state isRandomlyTicking is handed state.randomTick(level,
    // pos, level.getRandom()) -- the block's own random tick, never a
    // fluid's, so water and lava are not ticked. A growth begun at tick t
    // ticks the box at every tick after t, before what the driver samples
    // there, and ends at t + ticks, as a wait of ticks ends: ticks - 1
    // random ticks in all. With an until, it ends sooner, in the first tick
    // its until cell holds that block, read after the box was ticked.
    record Growth(List<BlockPos> cells, long end, BlockPos until, String block) {
        // The cells of an absolute box, in y, z, x order.
        static List<BlockPos> box(BlockPos low, BlockPos high) {
            List<BlockPos> cells = new ArrayList<>();
            for (int y = low.getY(); y <= high.getY(); y++) {
                for (int z = low.getZ(); z <= high.getZ(); z++) {
                    for (int x = low.getX(); x <= high.getX(); x++) {
                        cells.add(new BlockPos(x, y, z));
                    }
                }
            }
            return cells;
        }

        // The growth's tick at now: the box ticked once where it is still
        // running. True where it is over, ended by its ticks or its until.
        boolean tick(ServerLevel level, long now) {
            if (end <= now) {
                return true;
            }
            for (BlockPos pos : cells) {
                BlockState state = level.getBlockState(pos);
                if (state.isRandomlyTicking()) {
                    state.randomTick(level, pos, level.getRandom());
                }
            }
            return until != null
                    && BuiltInRegistries.BLOCK.getKey(level.getBlockState(until).getBlock()).toString().equals(block);
        }

        // Every growth running, ticked once, in the order they began; the
        // ones that are over taken out.
        static void due(ServerLevel level, List<Growth> growths, long now) {
            growths.removeIf(growth -> growth.tick(level, now));
        }

        // A block a growth's until names: one BuiltInRegistries.BLOCK holds,
        // by its whole id, as the until compares it.
        static String block(String name, String what) {
            Identifier id = Identifier.tryParse(name);
            if (id == null || !BuiltInRegistries.BLOCK.containsKey(id)) {
                throw new IllegalArgumentException(what + ": the game has no block " + name);
            }
            if (!id.toString().equals(name)) {
                throw new IllegalArgumentException(what + ": the block is " + name + ", not a whole id: write " + id);
            }
            return name;
        }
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
        final List<Growth> growths = new ArrayList<>();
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
            Growth.due(level, growths, tick);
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
            if (index >= steps.size() && tick >= resumeAt && growths.isEmpty()) {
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
                case "put_abs" -> {
                    // A player's put at absolute coordinates, as protocol 2's
                    // put (Contents.put): done, or not done and why. An item
                    // Contents.item refuses -- one the game lacks, one not
                    // named by its whole id, the air -- or a count or slot
                    // out of range, is an error event. Protocol 1's writer is
                    // phase 0's and writes no null, so a key protocol 2 writes
                    // null -- "before" where there is no slot, its "item" for
                    // an empty slot -- is left out here.
                    int count = Execution.integer(step, "count", 1, 99, 1);
                    int slot = Execution.integer(step, "slot", 0, 255, 0);
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    Contents.put(level, relative(step, "at"), step.get("item").getAsString(), count, slot, event);
                    events.add(event);
                }
                case "entities_abs" -> {
                    // Every entity but a player whose box meets an absolute
                    // box, as protocol 2's _placed snapshot records them
                    // (Contents.entities), at absolute positions, and always
                    // written, an empty list where none stands; an entity the
                    // game would not save has no "nbt" here, as above.
                    JsonObject event = event(tick, op);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                    event.add("entities", Contents.entities(level,
                            AABB.encapsulatingFullBlocks(relative(step, "from"), relative(step, "to")),
                            BlockPos.ZERO));
                    events.add(event);
                }
                case "spawn_watch" -> spawnWatch(tick, step);
                case "random_tick_abs" -> {
                    // Protocol 2's random_tick at absolute cells, for a
                    // world this library wrote (see Growth): from the next
                    // tick, the box from "from" to "to" ticked once a tick,
                    // before the samplers, for "ticks" (1 to 72000), or
                    // until the cell "until" {at, block} holds that block.
                    // The run does not end while it runs.
                    BlockPos from = relative(step, "from");
                    BlockPos to = relative(step, "to");
                    if (from.getX() > to.getX() || from.getY() > to.getY() || from.getZ() > to.getZ()) {
                        throw new IllegalArgumentException("random_tick_abs: the box from " + step.get("from")
                                + " to " + step.get("to") + " runs backward");
                    }
                    long ticks = Execution.integer(step.get("ticks"), "ticks", 1, 72000);
                    BlockPos until = null;
                    String block = null;
                    JsonObject event = event(tick, op);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                    event.addProperty("ticks", ticks);
                    if (step.has("until")) {
                        JsonObject asked = Execution.object(step.get("until"), "until");
                        until = relative(asked, "at");
                        block = Growth.block(Execution.string(asked, "block"), "random_tick_abs");
                        event.add("until", asked);
                    }
                    growths.add(new Growth(Growth.box(from, to), tick + ticks, until, block));
                    events.add(event);
                }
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

    // ======================================================================
    // Protocol 2: the machine bench.
    //
    // A protocol-2 test is a token: its test instance names the jar's own
    // 1x1x1 minecraft:empty, which the runner places and fences as it does
    // any structure, at a corner it draws at random each launch. The driver
    // places the case's copies itself, at absolute positions the Python side
    // planned before the launch (tools/probe_machines.py), so one execution
    // runs a layout at every hash class the plan names. The inputs,
    // in/<id>.json, plain JSON read before the game bootstraps:
    //
    //   {"protocol": 2, "id": ..., "mode": "copies",
    //    "structure": "heaton_voxel:<id>", "size": [w, h, l], "margin": 1,
    //    "await_seconds": 300,
    //    "runs": [{"copies": [{"label": "c000", "at": [x, y, z],
    //                          "reference": [x, y, z]}, ...],
    //              "players": [[x, y, z], ...]}, ...one a repeat...],
    //    "steps": [{"op": ..., ...}, ...]}
    //
    //   {"protocol": 2, "id": ..., "mode": "calibrate",
    //    "clusters": [{"label": ..., "chunks": [[cx, cz], ...]}, ...],
    //    "players": [[x, y, z], ...], "await_seconds": 60}
    //
    //   {"protocol": 2, "id": ..., "mode": "sweep", "kind": "entities",
    //    "cases": [{"name": ..., "given": <an entity compound as SNBT>}, ...]}
    //
    //   {"protocol": 2, "id": ..., "mode": "sweep", "kind": "asks",
    //    "cases": [{"name": ..., "dir": ..., "dimension": ...}, ...]}
    //
    // "size" is the structure's, its margin included; "at" is where the
    // structure's (0, 0, 0), the margin's corner, goes, and the layout's
    // (0, 0, 0) is "margin" further along each axis; "reference" is where
    // the hash probe is taken: the low corner of the layout's cells. An
    // execution's run is the 1-based count of its test id's executions in
    // the launch, and picks its entry of "runs". A sweep of kind entities is
    // answered here (see EntitySweep); every other kind is handed to
    // LevelStage.create, loaded by name from tools/gametest/LevelStage.java
    // beside this file (see levelStage), which answers asks, the level
    // stage's. A kind it answers with nothing, or asked where it is not, and
    // an unknown protocol, mode or op are refused by name.
    //
    // Copies mode, call by call: force every chunk under every copy's box
    // and each player's own chunk, stand the mock players (each move
    // registered with the chunk map, which never sees a mock player move
    // unless told), then await the runner's own readiness test on every one
    // of those chunks within a wall-clock bound, never a tick count: a wait
    // on the world is a condition with a wall-clock bound (CLAUDE.md, "The
    // game's test server answers three ways wrong"). Then place every copy
    // in one call, in list order, as the runner places a structure -- the
    // template written with flags 818, an offline write, its entities placed
    // too, then the box's scheduled ticks and block events deleted -- but
    // with no clearing (the box must be air already), no barriers and no
    // setup ticks: the _placed snapshot and the first step run in the
    // placement tick, before any level tick, so a block-entity ticker has
    // not run. Then the steps, in lockstep: at each call the pulses due to
    // end (in the order they began), then the samples due, then every step
    // due, each performed on copy 0, then copy 1, and so on. A cell a step
    // names is layout-relative, and a "label" a step carries is echoed into
    // every event it makes:
    //
    //   snapshot   {name}                        every state and block entity of the box
    //   wake       {settle: 20}                  one update for every cell (see wake());
    //                                            then settle ticks watched, steps held
    //   record     {at}                          the state there, its block entity, and
    //                                            what a container there holds
    //   wait_until {at, props, block, holds, timeout}
    //                                            holds until the cell holds props and
    //                                            block and its container holds, or
    //                                            until timeout ticks after the copy's
    //                                            last stimulus
    //   wait_until {from, to, loose, timeout}    the same, until the item entities in
    //                                            the box hold
    //   watch      {first: {at, props, block}, then: {at, props, block}, timeout}
    //                                            holds until both have held once, or the
    //                                            timeout: the first tick of each
    //   use        {at}                          pull the lever there
    //   press      {at}                          press the button there
    //   pulse      {at, ticks}                   a redstone block there for that many
    //                                            ticks, then what stood there put back
    //   drop       {at, item, count: 1}          an item entity at the cell's center,
    //                                            at rest
    //   put        {at, item, count: 1, slot: 0} that many of the item into that slot
    //                                            of the container there, as a player's
    //                                            put (see Contents.put)
    //   loose      {from, to}                    the item entities in the box
    //   time       {time}                        the overworld clock set
    //   wait       {ticks}                       the steps held
    //   sample     {name, cells, every, ticks}   those cells every so many ticks, from
    //                                            now, in the background
    //   still      {timeout}                     holds until the box reads still twice
    //                                            running, or until timeout ticks after
    //                                            the copy's last stimulus (see still())
    //   random_tick {from, to, ticks, until: {at, block}}
    //                                            the box random-ticked once a tick from
    //                                            the next call, before the samples, for
    //                                            ticks (1 to 72000), or until the until
    //                                            cell holds that block, in the
    //                                            background (see Growth)
    //
    // A condition names a cell, "at", and asks any of "props" (each property
    // at the value named), "block" (the block's id) and "holds": {"item",
    // "count"} (the container there holds exactly count of the item, summed
    // over its slots, every item together where the item is null); or it
    // names a box, "from" and "to", and asks "loose": {"item", "count"} (the
    // live item entities whose boxes meet the box hold exactly count of the
    // item together); never both. A watch asks a cell's state alone. A count
    // is 0 to 100,000 (a put's 1 to 99), a slot 0 to 255, an item one
    // BuiltInRegistries.ITEM holds other than the air, named by its whole id
    // (see Contents.item), and a box's corners are cells of the structure's
    // box, from no higher than to on any axis.
    //
    // use, press, pulse, drop, put, time and random_tick are stimuli: each
    // copy's last stimulus becomes that tick, and a wait_until, watch or
    // still counts its window from it. A use or press that finds no lever or
    // button, a pulse at a block entity, and a put a player could not make
    // are recorded as not done: the machine's failure, never the harness's.
    // A random_tick is each copy's own: its until is read in that copy, and
    // ends that copy's ticking alone. It runs in the driver's call, after
    // the level's whole tick, where the game's own random ticks fall between
    // its scheduled ticks and its block events (see Growth), and an
    // execution does not end while one runs. A windowed step after it is
    // the execution's, as every step is: it ends when every copy has met it
    // or run out its window, and the next step begins for all of them
    // together. spawn and player are reserved for the phases that bring
    // them.
    //
    // The result, out/<id>#<run>.json, compact and written whole: a header
    // (protocol, id, run, mode, game, data_version, features, disabled,
    // dimension, test_origin, environment), "faults" (every harness fault),
    // and per mode "players", "await" and "copies" or "clusters", or a
    // sweep's "answers". Each copy: label, at, reference, hash
    // (BlockPos.hashCode of the reference), set_order (the wire evaluator's
    // HashSet at the reference, iterated), occupied_before, events,
    // snapshots, samples. Ticks are scenario ticks, the game time less the
    // game time at placement; snapshot cells are palette indices over the
    // structure's box, y, then z, then x, the layout-relative (-margin,
    // -margin, -margin) first. What items and entities add to it, each key
    // written only where it has something to say -- an absent one is none --
    // so a layout that holds no block entity and no entity, and makes none
    // in a wake, is recorded as it always was:
    //
    //   put         {at, slot, item, count, done, found, before: {item, count}},
    //               and "why" where it is not done (see Contents.put)
    //   record      "items": {id: count} where a Container stands ({} empty)
    //   loose       {from, to, loose: {id: count}}
    //   wait_until  "items" for a holds condition where a Container stands,
    //               "loose" for a box, and "state" for a cell, as before
    //   wake        "contents": [{at, was, now, counted}] where a block
    //               entity's saved text changed (see wake())
    //   still       {since, satisfied, moving, pending}: the tick of the
    //               first of two still readings running, or null, and the
    //               moving pistons and scheduled ticks at the last reading
    //   random_tick {from, to, ticks, until} as the step names them, until
    //               where it names one
    //   _placed     "entities": [{id, pos, nbt}] where an entity but a player
    //               stands in the structure's box: pos from the layout's
    //               (0, 0, 0), nbt Entity.save as SNBT (see
    //               Contents.entities). The template places entities with
    //               their UUID removed (StructureTemplate.placeEntities,
    //               javap 26.3), so each holds one the level gave it.
    //
    // Item totals are by the item's id, components ignored, in id order.
    // ======================================================================

    // Input: one protocol-2 test as the Python side wrote it, plain JSON,
    // read before the game bootstraps, as a protocol-1 scenario is.
    static final class Input {
        final String id;
        final JsonObject json;

        Input(JsonObject json) {
            this.id = json.get("id").getAsString();
            this.json = json;
        }

        // Every input of the directory, in file name order: protocol 1's to
        // its scenarios, any other to the inputs -- an unknown protocol
        // among them, whose test writes a result naming it.
        static void readAll(Path directory, List<Scenario> scenarios, List<Input> inputs) throws IOException {
            try (Stream<Path> files = Files.list(directory)) {
                for (Path file : (Iterable<Path>) files.filter(f -> f.toString().endsWith(".json")).sorted()::iterator) {
                    String text = Files.readString(file, StandardCharsets.UTF_8);
                    JsonObject json = JsonParser.parseString(text).getAsJsonObject();
                    JsonElement protocol = json.get("protocol");
                    if (protocol == null || Execution.isInteger(protocol, 1)) {
                        scenarios.add(new Scenario(json));
                    } else {
                        inputs.add(new Input(json));
                    }
                }
            }
        }
    }

    // One execution of one protocol-2 test. It is driven by one
    // GameTestSequence whose one event throws until the execution has
    // written its result: the sequence retries an event that throws a
    // GameTestAssertException on the next tick (tickAndContinue, javap
    // 26.3), so the pump runs exactly once a tick, after every level has
    // ticked, and nothing enters the runner's map of timed runnables, which
    // runs those due on a tick in no fixed order (CLAUDE.md, "The game's
    // test server answers three ways wrong"). Every fault is the harness's,
    // kept apart from what a machine did, since a harness fault is never a
    // machine's answer: the result is always written and the test always
    // passes.
    abstract static class Execution {
        // Compact, with every null written: a cluster never ready and an
        // observation never satisfied are answers, not absences.
        static final Gson COMPACT = new GsonBuilder().disableHtmlEscaping().serializeNulls().create();

        // What the runner's TestInstanceBlockEntity.placeStructure places a
        // structure with (sipush 818, javap 26.3): no onPlace, no block-entity
        // side effects, no drops, known shape, clients told -- an offline
        // write, with no neighbor update and no shape update.
        static final int PLACE_FLAGS = 818;

        // The runner lays its grid of tests round the test's origin; a copy
        // nearer than this could meet a token's barriers or its clearing.
        static final int GRID_CLEARANCE = 256;

        // The ops a later phase brings, and the phase.
        static final Map<String, String> RESERVED = Map.of(
                "spawn", "4", "player", "5");

        static final Comparator<Long> CHUNK_ORDER = Comparator
                .comparingInt((Long chunk) -> ChunkPos.getX(chunk))
                .thenComparingInt(chunk -> ChunkPos.getZ(chunk));

        // Chunks the driver forced, counted per level: an execution forces
        // what it needs and gives it back as it ends, so a launch holds only
        // its running executions' chunks; a chunk somebody else forced first
        // (the runner forces every test's own) is never unforced. Every test
        // function runs on the server thread.
        static final Map<ServerLevel, Map<Long, int[]>> FORCED = new IdentityHashMap<>();

        final Input input;
        final GameTestHelper helper;
        final ServerLevel level;
        final Path out;
        final int run;
        final JsonObject result = new JsonObject();
        final JsonArray faults = new JsonArray();
        final List<ServerPlayer> players = new ArrayList<>();
        final List<Long> chunks = new ArrayList<>();
        // Thrown at every tick the execution runs on, built once: a long
        // await is tens of thousands of ticks.
        final GameTestAssertException running;
        boolean started;
        boolean finished;
        long startTime;
        long startNanos;

        Execution(Input input, GameTestHelper helper, Path out, int run) {
            this.input = input;
            this.helper = helper;
            this.level = helper.getLevel();
            this.out = out;
            this.run = run;
            this.running = helper.assertionException("bench: running");
        }

        static void start(Input input, GameTestHelper helper, Path out, int run) {
            Execution execution = create(input, helper, out, run);
            helper.startSequence().thenWaitUntil(execution::pump).thenSucceed();
        }

        static Execution create(Input input, GameTestHelper helper, Path out, int run) {
            JsonElement protocol = input.json.get("protocol");
            if (!isInteger(protocol, 2)) {
                return new Refusal(input, helper, out, run, "protocol " + plain(protocol) + ": no such protocol");
            }
            String mode = plain(input.json.get("mode"));
            return switch (mode) {
                case "copies" -> new Copies(input, helper, out, run);
                case "calibrate" -> new Calibration(input, helper, out, run);
                case "sweep" -> {
                    String kind = plain(input.json.get("kind"));
                    yield kind.equals("entities") ? new EntitySweep(input, helper, out, run)
                            : levelStage(kind, input, helper, out, run);
                }
                default -> new Refusal(input, helper, out, run, "mode " + mode + ": no such mode");
            };
        }

        // Every sweep kind but entities is the level stage's: asked of
        // LevelStage.create(String, Input, GameTestHelper, Path, int) in
        // tools/gametest/LevelStage.java, found by name. The source launcher
        // compiles a file beside this one only when a class of it is first
        // loaded, so this file compiles alone and a launch that asks no such
        // kind never compiles the level stage, nor refers to it before the
        // game has bootstrapped. A null answer, the class or its method not
        // there, or create throwing, is the refusal of a kind nobody answers;
        // what create threw goes to the log.
        static Execution levelStage(String kind, Input input, GameTestHelper helper, Path out, int run) {
            Execution answered = null;
            try {
                answered = (Execution) Class.forName("LevelStage")
                        .getDeclaredMethod("create", String.class, Input.class, GameTestHelper.class,
                                Path.class, int.class)
                        .invoke(null, kind, input, helper, out, run);
            } catch (InvocationTargetException error) {
                error.getCause().printStackTrace();
            } catch (ReflectiveOperationException error) {
                // No level stage beside the driver: the kind is nobody's.
            }
            return answered != null ? answered
                    : new Refusal(input, helper, out, run, "sweep kind " + kind + ": no such kind");
        }

        // One call a tick: the first writes the header and starts the mode;
        // every later one is the mode's, with the ticks since the first.
        void pump() {
            if (!finished) {
                try {
                    if (!started) {
                        started = true;
                        startTime = level.getGameTime();
                        startNanos = System.nanoTime();
                        header();
                        begin();
                    } else {
                        call(level.getGameTime() - startTime);
                    }
                } catch (Throwable error) {
                    error.printStackTrace();
                    fault("driver error: " + error);
                    finish();
                }
            }
            if (!finished) {
                throw running;
            }
        }

        abstract void begin();

        abstract void call(long tick);

        // What the mode adds to the result as it ends.
        abstract void complete();

        void fault(String text) {
            faults.add(text);
        }

        double seconds() {
            return Math.round((System.nanoTime() - startNanos) / 1e6) / 1e3;
        }

        void header() {
            result.addProperty("protocol", 2);
            result.addProperty("id", input.id);
            result.addProperty("run", run);
            result.add("mode", input.json.has("mode") ? input.json.get("mode") : JsonNull.INSTANCE);
            var version = SharedConstants.getCurrentVersion();
            result.addProperty("game", version.id());
            result.addProperty("data_version", version.dataVersion().version());
            TreeSet<String> enabled = flagNames(level.enabledFeatures());
            TreeSet<String> disabled = flagNames(FeatureFlags.REGISTRY.allFlags());
            disabled.removeAll(enabled);
            result.add("features", strings(enabled));
            result.add("disabled", strings(disabled));
            result.addProperty("dimension", level.dimension().identifier().toString());
            result.add("test_origin", array(helper.absolutePos(BlockPos.ZERO)));
            result.add("environment", environment());
            result.add("faults", faults);
        }

        // What the batch's test environment left in the level: every game
        // rule off its default, the clock and the weather. An environment
        // that did not apply shows here, never in a machine's trace.
        JsonObject environment() {
            JsonObject json = new JsonObject();
            try {
                GameRules rules = level.getGameRules();
                TreeMap<String, String> changed = new TreeMap<>();
                rules.availableRules().forEach(rule -> {
                    String value = rules.getAsString(rule);
                    if (!value.equals(defaultText(rule))) {
                        changed.put(rule.getIdentifier().toString(), value);
                    }
                });
                JsonObject values = new JsonObject();
                changed.forEach(values::addProperty);
                json.add("rules", values);
                json.addProperty("clock", level.getDefaultClockTime());
                json.addProperty("raining", level.isRaining());
                json.addProperty("thundering", level.isThundering());
            } catch (Throwable error) {
                json.addProperty("error", error.toString());
            }
            return json;
        }

        // Stand the framework's mock players, each move registered with the
        // chunk map, which never sees a mock player move unless told
        // (CLAUDE.md, "The game's test server answers three ways wrong").
        @SuppressWarnings("removal")  // the test framework's own mock player
        void standPlayers(JsonArray stands) {
            JsonArray stood = new JsonArray();
            for (JsonElement stand : stands) {
                int[] at = cell(stand, "a player's cell");
                ServerPlayer player = helper.makeMockServerPlayerInLevel();
                players.add(player);
                player.teleportTo(at[0] + 0.5, at[1], at[2] + 0.5);
                level.getChunkSource().move(player);
                stood.add(array(player.blockPosition()));
            }
            result.add("players", stood);
        }

        // Force a chunk: its ticket only. ServerLevel.setChunkForced adds the
        // same ticket (ServerChunkCache.updateChunkForced) and then loads the
        // chunk to full before it returns (javap 26.3), which, for every chunk
        // of every execution a batch starts in one tick, generated thousands
        // of chunks one after another inside that tick. With the ticket alone
        // they generate on the server's worker threads while the server
        // ticks, and the await is what waits for them.
        void acquire(long chunk) {
            chunks.add(chunk);
            Map<Long, int[]> counts = FORCED.computeIfAbsent(level, key -> new HashMap<>());
            int[] entry = counts.get(chunk);
            if (entry == null) {
                boolean ours = level.getChunkSource().updateChunkForced(ChunkPos.unpack(chunk), true);
                entry = new int[] {0, ours ? 1 : 0};
                counts.put(chunk, entry);
            }
            entry[0]++;
        }

        // Give back what the execution held: its players and its chunks.
        void release() {
            for (ServerPlayer player : players) {
                try {
                    level.getServer().getPlayerList().remove(player);
                } catch (Throwable error) {
                    error.printStackTrace();
                }
            }
            players.clear();
            Map<Long, int[]> counts = FORCED.get(level);
            for (long chunk : chunks) {
                int[] entry = counts == null ? null : counts.get(chunk);
                if (entry == null || --entry[0] > 0) {
                    continue;
                }
                counts.remove(chunk);
                if (entry[1] == 1) {
                    try {
                        level.getChunkSource().updateChunkForced(ChunkPos.unpack(chunk), false);
                    } catch (Throwable error) {
                        error.printStackTrace();
                    }
                }
            }
            chunks.clear();
        }

        void finish() {
            if (finished) {
                return;
            }
            finished = true;
            try {
                complete();
            } catch (Throwable error) {
                error.printStackTrace();
                fault("driver error: " + error);
            }
            if (!result.has("faults")) {
                result.add("faults", faults);
            }
            Path file = out.resolve(input.id + "#" + run + ".json");
            Path partial = out.resolve(input.id + "#" + run + ".json.partial");
            try {
                Files.writeString(partial, COMPACT.toJson(result), StandardCharsets.UTF_8);
                Files.move(partial, file, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (IOException error) {
                // No result file is the harness fault the Python side names.
                error.printStackTrace();
            }
            release();
        }

        // The runner's own readiness test for a test's chunks, and what a
        // scheduled tick needs besides block ticking: a wait on the world is
        // a condition with a wall-clock bound (CLAUDE.md, "The game's test
        // server answers three ways wrong").
        static boolean ready(ServerLevel level, long chunk) {
            return level.getChunkSource().isPositionTicking(chunk)
                    && level.areEntitiesActuallyLoadedAndTicking(ChunkPos.unpack(chunk));
        }

        static JsonObject event(long tick, String op) {
            JsonObject event = new JsonObject();
            event.addProperty("tick", tick);
            event.addProperty("op", op);
            return event;
        }

        static void label(JsonObject event, JsonObject step) {
            if (step.has("label")) {
                event.add("label", step.get("label"));
            }
        }

        static String text(BlockState state) {
            return BlockStateParser.serialize(state);
        }

        static String blockId(BlockState state) {
            return BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
        }

        // Whether a state is what a condition asks: its block, when it names
        // one, and every property it names at the value named, by the game's
        // own name of the value. A property the block lacks never holds.
        static boolean holds(BlockState state, JsonObject condition) {
            if (condition.has("block") && !blockId(state).equals(condition.get("block").getAsString())) {
                return false;
            }
            if (condition.has("props")) {
                for (Map.Entry<String, JsonElement> entry : condition.getAsJsonObject("props").entrySet()) {
                    Property<?> property = state.getBlock().getStateDefinition().getProperty(entry.getKey());
                    if (property == null || !entry.getValue().getAsString().equals(valueName(state, property))) {
                        return false;
                    }
                }
            }
            return true;
        }

        static <T extends Comparable<T>> String valueName(BlockState state, Property<T> property) {
            return property.getName(state.getValue(property));
        }

        static <T> String defaultText(GameRule<T> rule) {
            return rule.serialize(rule.defaultValue());
        }

        static TreeSet<String> flagNames(FeatureFlagSet flags) {
            TreeSet<String> names = new TreeSet<>();
            for (Identifier name : FeatureFlags.REGISTRY.toNames(flags)) {
                names.add(name.toString());
            }
            return names;
        }

        static JsonArray strings(Iterable<String> values) {
            JsonArray strings = new JsonArray();
            values.forEach(strings::add);
            return strings;
        }

        // The ticks of a chunk's container due by a time, inside a box (or
        // anywhere, for none). Only LevelChunkTicks can be read, and any
        // other kind of container stops the execution rather than read as
        // holding nothing.
        static <T> List<ScheduledTick<T>> within(TickContainerAccess<T> access, BoundingBox box, long by) {
            if (!(access instanceof LevelChunkTicks<T> ticks)) {
                throw new IllegalStateException("a chunk's ticks are a " + access.getClass().getName()
                        + ", not LevelChunkTicks");
            }
            return ticks.getAll()
                    .filter(tick -> tick.triggerTick() <= by && (box == null || box.isInside(tick.pos())))
                    .toList();
        }

        // Reading an input: each refuses with a message naming what it read,
        // which the execution reports as its fault.
        static boolean isInteger(JsonElement element, long value) {
            return element != null && element.isJsonPrimitive() && element.getAsJsonPrimitive().isNumber()
                    && element.getAsDouble() == value;
        }

        static String plain(JsonElement element) {
            return element != null && element.isJsonPrimitive() ? element.getAsString() : String.valueOf(element);
        }

        static int integer(JsonElement element, String what, long min, long max) {
            if (element == null || !element.isJsonPrimitive() || !element.getAsJsonPrimitive().isNumber()) {
                throw new IllegalArgumentException(what + " is " + element + ", not an integer");
            }
            double value = element.getAsDouble();
            if (value != Math.rint(value) || value < min || value > max) {
                throw new IllegalArgumentException(what + " is " + element + ", not an integer in "
                        + min + ".." + max);
            }
            return (int) value;
        }

        static int integer(JsonObject json, String key, long min, long max, int fallback) {
            return json.has(key) ? integer(json.get(key), key, min, max) : fallback;
        }

        static double number(JsonObject json, String key, double fallback) {
            JsonElement element = json.get(key);
            if (element == null) {
                return fallback;
            }
            if (!element.isJsonPrimitive() || !element.getAsJsonPrimitive().isNumber() || element.getAsDouble() <= 0) {
                throw new IllegalArgumentException(key + " is " + element + ", not a positive number");
            }
            return element.getAsDouble();
        }

        static String string(JsonObject json, String key) {
            JsonElement element = json.get(key);
            if (element == null || !element.isJsonPrimitive() || !element.getAsJsonPrimitive().isString()) {
                throw new IllegalArgumentException(key + " is " + element + ", not a string");
            }
            return element.getAsString();
        }

        static JsonObject object(JsonElement element, String what) {
            if (element == null || !element.isJsonObject()) {
                throw new IllegalArgumentException(what + " is " + element + ", not an object");
            }
            return element.getAsJsonObject();
        }

        static JsonArray list(JsonObject json, String key) {
            JsonElement element = json.get(key);
            if (element == null || !element.isJsonArray()) {
                throw new IllegalArgumentException(key + " is " + element + ", not a list");
            }
            return element.getAsJsonArray();
        }

        static int[] cell(JsonElement element, String what) {
            if (element == null || !element.isJsonArray() || element.getAsJsonArray().size() != 3) {
                throw new IllegalArgumentException(what + " is " + element + ", not three integers");
            }
            int[] cell = new int[3];
            for (int i = 0; i < 3; i++) {
                cell[i] = integer(element.getAsJsonArray().get(i), what, Integer.MIN_VALUE, Integer.MAX_VALUE);
            }
            return cell;
        }
    }

    // An input the driver will not run -- an unknown protocol, mode or sweep
    // kind, a level-stage kind where LevelStage answers none among them --
    // answered with a result that names why.
    static final class Refusal extends Execution {
        final String reason;

        Refusal(Input input, GameTestHelper helper, Path out, int run, String reason) {
            super(input, helper, out, run);
            this.reason = reason;
        }

        @Override
        void begin() {
            fault(reason);
            finish();
        }

        @Override
        void call(long tick) {
        }

        @Override
        void complete() {
        }
    }

    // Mode calibrate: force clusters of fresh chunks, stand the players, and
    // time how long each cluster takes to pass the readiness test -- what
    // the planner's PLAYER_REACH is set from (the calibration,
    // probe_machines.py --calibrate). A cluster not ready within
    // await_seconds is null, and every cluster says how many of its chunks
    // passed each half of the test as the execution ended.
    static final class Calibration extends Execution {
        final List<String> labels = new ArrayList<>();
        final List<List<Long>> clusters = new ArrayList<>();
        long[] readyTick;
        double[] readySeconds;
        double awaitSeconds;
        long lastTick;
        double lastSeconds;

        Calibration(Input input, GameTestHelper helper, Path out, int run) {
            super(input, helper, out, run);
        }

        @Override
        void begin() {
            TreeSet<Long> needed = new TreeSet<>(CHUNK_ORDER);
            JsonArray stands;
            try {
                awaitSeconds = number(input.json, "await_seconds", 60.0);
                for (JsonElement element : list(input.json, "clusters")) {
                    JsonObject cluster = object(element, "a cluster");
                    labels.add(string(cluster, "label"));
                    List<Long> members = new ArrayList<>();
                    for (JsonElement chunk : list(cluster, "chunks")) {
                        if (!chunk.isJsonArray() || chunk.getAsJsonArray().size() != 2) {
                            throw new IllegalArgumentException("a cluster's chunk is " + chunk + ", not two integers");
                        }
                        int x = integer(chunk.getAsJsonArray().get(0), "a chunk", Integer.MIN_VALUE, Integer.MAX_VALUE);
                        int z = integer(chunk.getAsJsonArray().get(1), "a chunk", Integer.MIN_VALUE, Integer.MAX_VALUE);
                        members.add(ChunkPos.pack(x, z));
                    }
                    if (members.isEmpty()) {
                        throw new IllegalArgumentException("cluster " + labels.get(labels.size() - 1) + " has no chunk");
                    }
                    clusters.add(members);
                    needed.addAll(members);
                }
                stands = input.json.has("players") ? list(input.json, "players") : new JsonArray();
                for (JsonElement stand : stands) {
                    cell(stand, "a player's cell");
                }
            } catch (IllegalArgumentException error) {
                fault("input: " + error.getMessage());
                finish();
                return;
            }
            readyTick = new long[clusters.size()];
            Arrays.fill(readyTick, -1);
            readySeconds = new double[clusters.size()];
            for (long chunk : needed) {
                acquire(chunk);
            }
            standPlayers(stands);
        }

        @Override
        void call(long tick) {
            double seconds = seconds();
            boolean all = true;
            for (int i = 0; i < clusters.size(); i++) {
                if (readyTick[i] >= 0) {
                    continue;
                }
                boolean whole = true;
                for (long chunk : clusters.get(i)) {
                    if (!ready(level, chunk)) {
                        whole = false;
                        break;
                    }
                }
                if (whole) {
                    readyTick[i] = tick;
                    readySeconds[i] = seconds;
                } else {
                    all = false;
                }
            }
            lastTick = tick;
            lastSeconds = seconds;
            if (all || seconds > awaitSeconds) {
                finish();
            }
        }

        @Override
        void complete() {
            JsonObject awaited = new JsonObject();
            awaited.addProperty("ticks", lastTick);
            awaited.addProperty("seconds", lastSeconds);
            result.add("await", awaited);
            JsonArray json = new JsonArray();
            for (int i = 0; readyTick != null && i < clusters.size(); i++) {
                JsonObject cluster = new JsonObject();
                cluster.addProperty("label", labels.get(i));
                cluster.add("ready_tick", readyTick[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(readyTick[i]));
                cluster.add("ready_seconds", readyTick[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(readySeconds[i]));
                int ticking = 0;
                int entities = 0;
                for (long chunk : clusters.get(i)) {
                    if (level.getChunkSource().isPositionTicking(chunk)) {
                        ticking++;
                    }
                    if (level.areEntitiesActuallyLoadedAndTicking(ChunkPos.unpack(chunk))) {
                        entities++;
                    }
                }
                cluster.addProperty("chunks", clusters.get(i).size());
                cluster.addProperty("ticking", ticking);
                cluster.addProperty("entities", entities);
                json.add(cluster);
            }
            result.add("clusters", json);
        }
    }

    // Sweep kind entities: each case an entity compound as SNBT, put to the
    // game as its entity storage puts a chunk's entities to it. In its first
    // call the execution, case by case in input order, parses "given"
    // (TagParser.parseCompoundFully), loads it -- EntityType.
    // loadEntityRecursive with EntitySpawnReason.LOAD and
    // EntityProcessor.NOP, through TagValueInput.create -- and saves it --
    // Entity.save into TagValueOutput.createWithContext, then buildResult
    // (javap 26.3) -- then loads and saves that answer again, so a fixed
    // point shows, and ends. No entity is ever added to the level. One
    // ProblemReporter.Collector a case takes the problems of all four steps.
    // The result's "answers", one a case in input order:
    //
    //   name      the case's
    //   once      the first save as SNBT; null where nothing was saved
    //   twice     the second save as SNBT; null where nothing was saved
    //   saved     what Entity.save answered the first time: false for a
    //             passenger, or an entity the game does not save
    //   problems  every problem reported, "<path>: <description>", or the
    //             description alone at the root, in the order reported
    //   signal    ItemFrame.getAnalogOutput for a frame, and
    //             AbstractContainerMenu.getRedstoneSignalFromContainer for a
    //             minecart that is a Container, read after the first save so
    //             that the reading changes nothing saved; null for any other
    //   error     what was thrown, or that the game made no entity of the
    //             tag; null for neither
    static final class EntitySweep extends Execution {
        static final String NO_ENTITY = "the game made no entity of it (EntityType.loadEntityRecursive)";

        final JsonArray answers = new JsonArray();

        EntitySweep(Input input, GameTestHelper helper, Path out, int run) {
            super(input, helper, out, run);
        }

        @Override
        void begin() {
            List<String[]> cases = new ArrayList<>();
            try {
                for (JsonElement element : list(input.json, "cases")) {
                    JsonObject given = object(element, "a case");
                    cases.add(new String[] {string(given, "name"), string(given, "given")});
                }
            } catch (IllegalArgumentException error) {
                fault("input: " + error.getMessage());
                finish();
                return;
            }
            for (String[] given : cases) {
                answers.add(answer(given[0], given[1]));
            }
            finish();
        }

        JsonObject answer(String name, String given) {
            ProblemReporter.Collector reporter = new ProblemReporter.Collector();
            String once = null;
            String twice = null;
            Integer signal = null;
            String error = null;
            boolean saved = false;
            try {
                Entity entity = load(TagParser.parseCompoundFully(given), reporter);
                if (entity == null) {
                    error = NO_ENTITY;
                } else {
                    TagValueOutput first = TagValueOutput.createWithContext(reporter, entity.registryAccess());
                    saved = entity.save(first);
                    CompoundTag tag = first.buildResult();
                    signal = signal(entity);
                    if (saved) {
                        once = tag.toString();
                        Entity again = load(tag, reporter);
                        if (again == null) {
                            error = NO_ENTITY + ", the second time";
                        } else {
                            TagValueOutput second = TagValueOutput.createWithContext(reporter,
                                    again.registryAccess());
                            if (again.save(second)) {
                                twice = second.buildResult().toString();
                            }
                        }
                    }
                }
            } catch (Throwable thrown) {
                error = thrown.toString();
            }
            JsonArray problems = new JsonArray();
            reporter.forEach((path, problem) -> problems.add(
                    path.isEmpty() ? problem.description() : path + ": " + problem.description()));
            JsonObject json = new JsonObject();
            json.addProperty("name", name);
            json.addProperty("once", once);
            json.addProperty("twice", twice);
            json.addProperty("saved", saved);
            json.add("problems", problems);
            json.addProperty("signal", signal);
            json.addProperty("error", error);
            return json;
        }

        // An entity made of a tag as entity storage makes one, never added
        // to the level; null where the game makes none.
        Entity load(CompoundTag tag, ProblemReporter reporter) {
            return EntityType.loadEntityRecursive(TagValueInput.create(reporter, level.registryAccess(), tag),
                    level, EntitySpawnReason.LOAD, EntityProcessor.NOP);
        }

        static Integer signal(Entity entity) {
            if (entity instanceof ItemFrame frame) {
                return frame.getAnalogOutput();
            }
            if (entity instanceof AbstractMinecart && entity instanceof Container container) {
                return AbstractContainerMenu.getRedstoneSignalFromContainer(container);
            }
            return null;
        }

        @Override
        void call(long tick) {
        }

        @Override
        void complete() {
            result.add("answers", answers);
        }
    }

    // Mode copies: a case's structure placed at every position its plan
    // names, and its steps performed on every copy in lockstep.
    static final class Copies extends Execution {
        // Something that holds the steps, done once its condition is met.
        interface Hold {
            boolean done(long tick);
        }

        record Pulse(Copy copy, BlockPos pos, JsonElement at, BlockState was, long end) {
        }

        int sizeX;
        int sizeY;
        int sizeZ;
        int volume;
        int margin;
        double awaitSeconds;
        StructureTemplate template;
        final List<JsonObject> steps = new ArrayList<>();
        final List<Copy> copies = new ArrayList<>();
        final List<Long> waiting = new ArrayList<>();
        final List<Long> boxChunks = new ArrayList<>();
        final List<Pulse> pulses = new ArrayList<>();
        final List<Sampler> samplers = new ArrayList<>();
        final List<Growth> growths = new ArrayList<>();
        final JsonObject awaited = new JsonObject();
        boolean placed;
        long placedTime;
        int index;
        Hold hold;
        int overdue;

        Copies(Input input, GameTestHelper helper, Path out, int run) {
            super(input, helper, out, run);
        }

        @Override
        void begin() {
            JsonArray stands = new JsonArray();
            try {
                stands = read();
            } catch (IllegalArgumentException error) {
                fault("input: " + error.getMessage());
            }
            if (!faults.isEmpty()) {
                finish();
                return;
            }
            TreeSet<Long> under = new TreeSet<>(CHUNK_ORDER);
            for (Copy copy : copies) {
                under.addAll(copy.chunks);
            }
            TreeSet<Long> needed = new TreeSet<>(CHUNK_ORDER);
            needed.addAll(under);
            for (JsonElement stand : stands) {
                int[] at = cell(stand, "a player's cell");
                needed.add(ChunkPos.pack(at[0] >> 4, at[2] >> 4));
            }
            boxChunks.addAll(under);
            for (long chunk : needed) {
                acquire(chunk);
            }
            waiting.addAll(needed);
            awaited.addProperty("chunks", needed.size());
            standPlayers(stands);
        }

        // The plan of this run, held to what protocol 2 takes; the players'
        // cells come back. A step the driver will not run is a fault naming
        // it, as is a copy inside the runner's grid.
        JsonArray read() {
            JsonObject json = input.json;
            int[] size = cell(json.get("size"), "size");
            if (size[0] < 1 || size[1] < 1 || size[2] < 1) {
                throw new IllegalArgumentException("size is " + json.get("size") + ", not a box");
            }
            sizeX = size[0];
            sizeY = size[1];
            sizeZ = size[2];
            volume = sizeX * sizeY * sizeZ;
            margin = integer(json, "margin", 0, 64, 1);
            awaitSeconds = number(json, "await_seconds", 300.0);
            String structure = string(json, "structure");
            JsonArray runs = list(json, "runs");
            if (run > runs.size()) {
                throw new IllegalArgumentException("run " + run + ": the input plans " + runs.size() + " runs");
            }
            JsonObject plan = object(runs.get(run - 1), "run " + run);
            JsonArray stands = plan.has("players") ? list(plan, "players") : new JsonArray();
            for (JsonElement stand : stands) {
                cell(stand, "a player's cell");
            }
            for (JsonElement element : list(plan, "copies")) {
                JsonObject copy = object(element, "a copy");
                copies.add(new Copy(string(copy, "label"), cell(copy.get("at"), "a copy's at"),
                        cell(copy.get("reference"), "a copy's reference")));
            }
            JsonArray given = list(json, "steps");
            for (int i = 0; i < given.size(); i++) {
                try {
                    JsonObject step = object(given.get(i), "the step");
                    check(step);
                    steps.add(step);
                } catch (IllegalArgumentException error) {
                    fault("step " + i + ": " + error.getMessage());
                }
            }
            Identifier id = Identifier.tryParse(structure);
            Optional<StructureTemplate> found = id == null ? Optional.empty()
                    : level.getStructureTemplateManager().get(id);
            if (found.isEmpty()) {
                fault("structure " + structure + ": not in the data pack");
            } else {
                template = found.get();
                Vec3i actual = template.getSize();
                if (actual.getX() != sizeX || actual.getY() != sizeY || actual.getZ() != sizeZ) {
                    fault("structure " + structure + " is " + actual.getX() + " x " + actual.getY() + " x "
                            + actual.getZ() + ", and the input says " + sizeX + " x " + sizeY + " x " + sizeZ);
                }
            }
            BlockPos origin = helper.absolutePos(BlockPos.ZERO);
            for (Copy copy : copies) {
                int dx = Math.max(0, Math.max(copy.box.minX() - origin.getX(), origin.getX() - copy.box.maxX()));
                int dz = Math.max(0, Math.max(copy.box.minZ() - origin.getZ(), origin.getZ() - copy.box.maxZ()));
                if (Math.max(dx, dz) < GRID_CLEARANCE) {
                    fault("copy " + copy.label + " stands " + Math.max(dx, dz) + " blocks from the test's origin ("
                            + origin.getX() + ", " + origin.getY() + ", " + origin.getZ()
                            + "), inside the runner's grid");
                }
            }
            return stands;
        }

        // A step as protocol 2 takes it, or the reason it does not.
        void check(JsonObject step) {
            String op = string(step, "op");
            if (RESERVED.containsKey(op)) {
                throw new IllegalArgumentException("op " + op + ": reserved for phase " + RESERVED.get(op));
            }
            switch (op) {
                case "snapshot" -> {
                    String name = string(step, "name");
                    if (name.isEmpty() || name.equals("_placed")) {
                        throw new IllegalArgumentException("snapshot \"" + name + "\": the name is not one a step takes");
                    }
                }
                case "wake" -> integer(step, "settle", 0, 72000, 20);
                case "record", "use", "press" -> inside(step.get("at"));
                case "wait_until" -> {
                    condition(step, false);
                    integer(step.get("timeout"), "timeout", 0, 72000);
                }
                case "watch" -> {
                    condition(object(step.get("first"), "first"), true);
                    condition(object(step.get("then"), "then"), true);
                    integer(step.get("timeout"), "timeout", 0, 72000);
                }
                case "pulse" -> {
                    inside(step.get("at"));
                    integer(step.get("ticks"), "ticks", 1, 72000);
                }
                case "drop" -> {
                    inside(step.get("at"));
                    Contents.item(string(step, "item"), "drop");
                    integer(step, "count", 1, 64, 1);
                }
                case "put" -> {
                    inside(step.get("at"));
                    item(step.get("item"), "put");
                    integer(step, "count", 1, 99, 1);
                    integer(step, "slot", 0, 255, 0);
                }
                case "loose" -> box(step);
                case "random_tick" -> {
                    box(step);
                    integer(step.get("ticks"), "ticks", 1, 72000);
                    if (step.has("until")) {
                        JsonObject until = object(step.get("until"), "until");
                        for (String key : until.keySet()) {
                            if (!key.equals("at") && !key.equals("block")) {
                                throw new IllegalArgumentException("random_tick: an until names at and block, not "
                                        + key);
                            }
                        }
                        inside(until.get("at"));
                        Growth.block(string(until, "block"), "random_tick");
                    }
                }
                case "still" -> {
                    JsonElement timeout = step.get("timeout");
                    if (timeout == null || !timeout.isJsonPrimitive() || !timeout.getAsJsonPrimitive().isNumber()
                            || timeout.getAsDouble() != Math.rint(timeout.getAsDouble())
                            || timeout.getAsDouble() < 0 || timeout.getAsDouble() > 72000) {
                        throw new IllegalArgumentException("timeout is " + timeout
                                + ", not an integer from 0 to 72000");
                    }
                }
                case "time" -> integer(step.get("time"), "time", 0, Integer.MAX_VALUE);
                case "wait" -> integer(step.get("ticks"), "ticks", 1, Integer.MAX_VALUE);
                case "sample" -> {
                    string(step, "name");
                    JsonArray cells = list(step, "cells");
                    if (cells.isEmpty() || cells.size() > 64) {
                        throw new IllegalArgumentException("sample: " + cells.size() + " cells, not 1 to 64");
                    }
                    for (JsonElement cell : cells) {
                        inside(cell);
                    }
                    integer(step.get("every"), "every", 1, 72000);
                    integer(step.get("ticks"), "ticks", 1, 72000);
                }
                default -> throw new IllegalArgumentException("op " + op + ": no such op");
            }
            if (step.has("label")) {
                string(step, "label");
            }
        }

        // A condition names a cell inside the box and asks something of it
        // -- its state, its block, what its container holds -- or names a
        // box inside it and asks what lies loose there; never both. A watch
        // asks a cell's state alone.
        void condition(JsonObject condition, boolean stateOnly) {
            boolean box = condition.has("from") || condition.has("to");
            if (condition.has("at") == box) {
                throw new IllegalArgumentException("a condition names a cell (at) or a box (from, to), and this "
                        + "names " + (box ? "both" : "neither"));
            }
            if (box) {
                if (stateOnly) {
                    throw new IllegalArgumentException("a watch asks a cell's state, not a box");
                }
                box(condition);
                for (String key : new String[] {"props", "block", "holds"}) {
                    if (condition.has(key)) {
                        throw new IllegalArgumentException("a condition over a box asks loose alone, not " + key);
                    }
                }
                if (!condition.has("loose")) {
                    throw new IllegalArgumentException("a condition over the box " + condition.get("from") + " to "
                            + condition.get("to") + " asks nothing");
                }
                asked(condition.get("loose"), "loose");
                return;
            }
            inside(condition.get("at"));
            if (condition.has("loose")) {
                throw new IllegalArgumentException("a condition at a cell asks no loose items: those lie in a box");
            }
            if (stateOnly && condition.has("holds")) {
                throw new IllegalArgumentException("a watch asks a cell's state, not what it holds");
            }
            if (!condition.has("props") && !condition.has("block") && !condition.has("holds")) {
                throw new IllegalArgumentException("a condition at " + condition.get("at") + " asks nothing");
            }
            if (condition.has("block")) {
                string(condition, "block");
            }
            if (condition.has("props")) {
                for (Map.Entry<String, JsonElement> entry : object(condition.get("props"), "props").entrySet()) {
                    JsonElement value = entry.getValue();
                    if (!value.isJsonPrimitive() || !value.getAsJsonPrimitive().isString()) {
                        throw new IllegalArgumentException("props " + entry.getKey() + " is " + value + ", not a string");
                    }
                }
            }
            if (condition.has("holds")) {
                asked(condition.get("holds"), "holds");
            }
        }

        // What a holds or loose condition asks: {"item", "count"}, the item
        // null (or left out) for every item together.
        static void asked(JsonElement element, String what) {
            JsonObject asked = object(element, what);
            JsonElement item = asked.get("item");
            if (item != null && !item.isJsonNull()) {
                item(item, what);
            }
            integer(asked.get("count"), what + " count", 0, 100000);
        }

        // An item as a step or a condition names one: a string, and an item
        // by Contents.item's rule -- one the game has, by its whole id, and
        // never the air -- so a holds or loose condition is judged against
        // the very text its totals are keyed by.
        static void item(JsonElement element, String what) {
            if (element == null || !element.isJsonPrimitive() || !element.getAsJsonPrimitive().isString()) {
                throw new IllegalArgumentException(what + ": the item is " + element + ", not an id");
            }
            Contents.item(element.getAsString(), what);
        }

        // A box a step or condition names, "from" and "to": two cells of the
        // structure's box, from no higher than to on any axis.
        void box(JsonObject step) {
            int[] from = inside(step.get("from"), "from");
            int[] to = inside(step.get("to"), "to");
            for (int axis = 0; axis < 3; axis++) {
                if (from[axis] > to[axis]) {
                    throw new IllegalArgumentException("a box from " + step.get("from") + " to " + step.get("to")
                            + " runs backward along " + "xyz".charAt(axis));
                }
            }
        }

        // A layout-relative cell inside the structure's box, margin included.
        int[] inside(JsonElement at) {
            return inside(at, "at");
        }

        int[] inside(JsonElement at, String what) {
            int[] cell = cell(at, what);
            if (cell[0] < -margin || cell[0] >= sizeX - margin || cell[1] < -margin || cell[1] >= sizeY - margin
                    || cell[2] < -margin || cell[2] >= sizeZ - margin) {
                throw new IllegalArgumentException("cell " + at + " is outside the structure's box");
            }
            return cell;
        }

        @Override
        void call(long tick) {
            if (!placed) {
                waiting.removeIf(chunk -> ready(level, chunk));
                double seconds = seconds();
                awaited.addProperty("ticks", tick);
                awaited.addProperty("seconds", seconds);
                if (waiting.isEmpty()) {
                    place();
                    placed = true;
                    placedTime = level.getGameTime();
                    advance(0);
                } else if (seconds > awaitSeconds) {
                    long first = waiting.get(0);
                    awaited.addProperty("waiting", waiting.size());
                    fault("await: " + waiting.size() + " of " + chunks.size() + " chunks not ready after "
                            + seconds + " s, the first (" + ChunkPos.getX(first) + ", " + ChunkPos.getZ(first) + ")");
                    finish();
                }
                return;
            }
            long now = level.getGameTime() - placedTime;
            guard(now);
            endPulses(now);
            Growth.due(level, growths, now);
            sampleDue(now);
            advance(now);
        }

        // Every copy placed in one call, in list order, as the runner places
        // a structure (TestInstanceBlockEntity.placeStructure, javap 26.3):
        // the template written with flags 818 (setChanged on every block
        // entity inside placeInWorld) and its entities placed, each with its
        // UUID removed (StructureTemplate.placeEntities, javap 26.3), then
        // every scheduled tick, fluid tick and block event in the box
        // deleted. The _placed snapshot takes every entity but a player
        // standing in the copy's box, where there is one.
        void place() {
            StructurePlaceSettings settings = new StructurePlaceSettings()
                    .setRotation(Rotation.NONE)
                    .setMirror(Mirror.NONE)
                    .setIgnoreEntities(false)
                    .setKnownShape(true);
            for (Copy copy : copies) {
                int occupied = 0;
                for (int i = 0; i < volume; i++) {
                    if (!level.getBlockState(copy.position(i)).isAir()) {
                        occupied++;
                    }
                }
                copy.occupiedBefore = occupied;
                if (occupied > 0) {
                    fault("occupied: copy " + copy.label + " found " + occupied + " cells of its box not air");
                }
                if (!template.placeInWorld(level, copy.at, copy.at, settings, level.getRandom(), PLACE_FLAGS)) {
                    fault("copy " + copy.label + ": the structure did not place");
                }
                level.getBlockTicks().clearArea(copy.box);
                level.getFluidTicks().clearArea(copy.box);
                level.clearBlockEvents(copy.box);
                copy.hash = copy.reference.hashCode();
                copy.setOrder = setOrder(copy.reference);
                copy.stood = true;
                JsonObject snapshot = copy.snapshot(0);
                JsonArray entities = Contents.entities(level, AABB.of(copy.box), copy.origin);
                if (!entities.isEmpty()) {
                    snapshot.add("entities", entities);
                }
                copy.snapshots.add("_placed", snapshot);
            }
        }

        // The default wire evaluator's set at a cell, filled as
        // DefaultRedstoneWireEvaluator.updatePowerStrength fills it -- the
        // wire, then its neighbors in Direction.values() order (javap 26.3)
        // -- and iterated by the JVM's own HashSet, so the probe can hold the
        // order to its model at every copy.
        static JsonArray setOrder(BlockPos reference) {
            Set<BlockPos> set = Sets.newHashSet();
            set.add(reference);
            for (Direction direction : Direction.values()) {
                set.add(reference.relative(direction));
            }
            JsonArray order = new JsonArray();
            for (BlockPos pos : set) {
                String name = "self";
                for (Direction direction : Direction.values()) {
                    if (reference.relative(direction).equals(pos)) {
                        name = direction.getSerializedName();
                    }
                }
                order.add(name);
            }
            return order;
        }

        // Run the steps due: a held step first, then each in turn until one
        // holds; with every step done and no pulse, sample or growth
        // running, the execution ends.
        void advance(long now) {
            if (hold != null) {
                if (!hold.done(now)) {
                    return;
                }
                hold = null;
            }
            while (index < steps.size()) {
                hold = perform(steps.get(index++), now);
                if (hold != null) {
                    return;
                }
            }
            if (pulses.isEmpty() && samplers.isEmpty() && growths.isEmpty()) {
                finish();
            }
        }

        Hold perform(JsonObject step, long now) {
            String op = step.get("op").getAsString();
            switch (op) {
                case "snapshot" -> {
                    String name = step.get("name").getAsString();
                    for (Copy copy : copies) {
                        copy.snapshots.add(name, copy.snapshot(now));
                    }
                }
                case "wake" -> {
                    return wake(step, now);
                }
                case "record" -> record(step, now);
                case "wait_until" -> {
                    return waitUntil(step, now);
                }
                case "watch" -> {
                    return watch(step, now);
                }
                case "use" -> use(step, now, false);
                case "press" -> use(step, now, true);
                case "pulse" -> pulse(step, now);
                case "drop" -> drop(step, now);
                case "put" -> put(step, now);
                case "loose" -> loose(step, now);
                case "still" -> {
                    return still(step, now);
                }
                case "time" -> time(step, now);
                case "wait" -> {
                    long until = now + step.get("ticks").getAsLong();
                    return tick -> tick >= until;
                }
                case "sample" -> sample(step, now);
                case "random_tick" -> randomTick(step, now);
                default -> throw new IllegalStateException("op " + op);
            }
            return null;
        }

        // The wake (tools/README.md, the wake): for every cell of the box,
        // margin included, in y, z, x order, a shape pass -- the state
        // re-derived from its neighbors' shapes, set with a full update where
        // it differs -- and after it a neighbor pass, every cell told a
        // neighbor changed. An observer is left out of the shape pass:
        // ObserverBlock.updateShape starts a signal on any update from its
        // face (javap 26.3), so a blanket pass would fire every observer,
        // while a real change still reaches it through its neighbor's
        // setBlock. What changed is recorded at once, then every change of
        // the next settle ticks with its tick, the steps held; and at the end
        // of the settle every block entity whose saved text
        // (saveWithoutMetadata: saveAdditional and its components, javap
        // 26.3) differs from before the passes, with whether the wake counts
        // it (Copy.contents), and the scheduled ticks still pending in the
        // box, block and fluid. Copy by copy.
        Hold wake(JsonObject step, long now) {
            int settle = integer(step, "settle", 0, 72000, 20);
            for (Copy copy : copies) {
                BlockState[] before = copy.states();
                copy.wakeStates = before;
                copy.wakeEntities = copy.blockEntities();
                copy.wakeTexts = copy.texts(copy.wakeEntities);
                for (int i = 0; i < volume; i++) {
                    BlockPos at = copy.position(i);
                    BlockState found = level.getBlockState(at);
                    if (found.getBlock() instanceof ObserverBlock) {
                        continue;
                    }
                    BlockState updated = Block.updateFromNeighbourShapes(found, level, at);
                    if (updated != found) {
                        level.setBlock(at, updated, Block.UPDATE_ALL);
                    }
                }
                for (int i = 0; i < volume; i++) {
                    BlockPos at = copy.position(i);
                    BlockState found = level.getBlockState(at);
                    level.neighborChanged(found, at, found.getBlock(), null, false);
                }
                BlockState[] after = copy.states();
                JsonObject event = event(now, "wake");
                label(event, step);
                event.add("immediate", copy.changes(before, after, -1));
                event.add("settle", new JsonArray());
                copy.events.add(event);
                copy.wake = event;
                copy.previous = after;
            }
            if (settle == 0) {
                endWake();
                return null;
            }
            long until = now + settle;
            return tick -> {
                for (Copy copy : copies) {
                    BlockState[] states = copy.states();
                    copy.wake.getAsJsonArray("settle").addAll(copy.changes(copy.previous, states, tick));
                    copy.previous = states;
                }
                if (tick < until) {
                    return false;
                }
                endWake();
                return true;
            };
        }

        void endWake() {
            for (Copy copy : copies) {
                JsonArray contents = copy.contents();
                if (!contents.isEmpty()) {
                    copy.wake.add("contents", contents);
                }
                copy.wake.addProperty("pending", copy.pending());
                copy.wake = null;
                copy.previous = null;
                copy.wakeStates = null;
                copy.wakeEntities = null;
                copy.wakeTexts = null;
            }
        }

        void record(JsonObject step, long now) {
            for (Copy copy : copies) {
                BlockPos pos = copy.world(step.get("at"));
                JsonObject event = event(now, "record");
                label(event, step);
                event.add("at", step.get("at"));
                event.addProperty("state", text(level.getBlockState(pos)));
                String entity = copy.blockEntity(pos);
                if (entity != null) {
                    event.addProperty("be", entity);
                }
                TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(pos));
                if (items != null) {
                    event.add("items", Contents.json(items));
                }
                copy.events.add(event);
            }
        }

        // Held until every copy meets the step's condition (holdsAt), or
        // until timeout ticks after that copy's last stimulus; checked at
        // once, so a condition already met, or a window already past, holds
        // nothing. Each copy records the tick it was satisfied (or null) and
        // what it found then (observe).
        Hold waitUntil(JsonObject step, long now) {
            int timeout = step.get("timeout").getAsInt();
            boolean box = step.has("from");
            int count = copies.size();
            BlockPos[] cells = new BlockPos[count];
            AABB[] boxes = new AABB[count];
            long[] since = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                since[i] = copy.lastStimulus;
                JsonObject event = event(now, "wait_until");
                label(event, step);
                if (box) {
                    boxes[i] = copy.box(step);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                } else {
                    cells[i] = copy.world(step.get("at"));
                    event.add("at", step.get("at"));
                }
                event.addProperty("since", since[i]);
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    boolean held = holdsAt(cells[i], boxes[i], step);
                    if (held || tick >= since[i] + timeout) {
                        done[i] = true;
                        events[i].add("satisfied", held ? new JsonPrimitive(tick) : JsonNull.INSTANCE);
                        observe(cells[i], boxes[i], step, events[i]);
                    } else {
                        all = false;
                    }
                }
                return all;
            };
            return check.done(now) ? null : check;
        }

        // Whether a copy meets a wait_until's condition now: at a cell, its
        // state's block and props (holds) and, where it asks, what the
        // container there holds -- no container, never; over a box, what the
        // live item entities there hold.
        boolean holdsAt(BlockPos cell, AABB box, JsonObject condition) {
            if (box != null) {
                return Contents.matches(Contents.loose(level, box), condition.getAsJsonObject("loose"));
            }
            if (!holds(level.getBlockState(cell), condition)) {
                return false;
            }
            if (!condition.has("holds")) {
                return true;
            }
            TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(cell));
            return items != null && Contents.matches(items, condition.getAsJsonObject("holds"));
        }

        // What a wait_until records as it ends: at a cell, its state and,
        // for a holds condition where a container stands, what it holds;
        // over a box, the items lying loose there.
        void observe(BlockPos cell, AABB box, JsonObject condition, JsonObject event) {
            if (box != null) {
                event.add("loose", Contents.json(Contents.loose(level, box)));
                return;
            }
            event.addProperty("state", text(level.getBlockState(cell)));
            if (condition.has("holds")) {
                TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(cell));
                if (items != null) {
                    event.add("items", Contents.json(items));
                }
            }
        }

        // Held until every copy has seen both conditions hold once, or until
        // timeout ticks after its last stimulus: the first tick of each, or
        // null, is what a delay is judged by.
        Hold watch(JsonObject step, long now) {
            JsonObject first = step.getAsJsonObject("first");
            JsonObject then = step.getAsJsonObject("then");
            int timeout = step.get("timeout").getAsInt();
            int count = copies.size();
            BlockPos[] firstAt = new BlockPos[count];
            BlockPos[] thenAt = new BlockPos[count];
            long[] since = new long[count];
            long[] seenFirst = new long[count];
            long[] seenThen = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            Arrays.fill(seenFirst, -1);
            Arrays.fill(seenThen, -1);
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                firstAt[i] = copy.world(first.get("at"));
                thenAt[i] = copy.world(then.get("at"));
                since[i] = copy.lastStimulus;
                JsonObject event = event(now, "watch");
                label(event, step);
                event.addProperty("since", since[i]);
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    if (seenFirst[i] < 0 && holds(level.getBlockState(firstAt[i]), first)) {
                        seenFirst[i] = tick;
                    }
                    if (seenThen[i] < 0 && holds(level.getBlockState(thenAt[i]), then)) {
                        seenThen[i] = tick;
                    }
                    if (seenFirst[i] >= 0 && seenThen[i] >= 0 || tick >= since[i] + timeout) {
                        done[i] = true;
                        events[i].add("first", seenFirst[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(seenFirst[i]));
                        events[i].add("then", seenThen[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(seenThen[i]));
                    } else {
                        all = false;
                    }
                }
                return all;
            };
            return check.done(now) ? null : check;
        }

        // Held until every copy reads still twice running, or until timeout
        // ticks after its last stimulus. A reading is still where no cell of
        // the copy's box, margin included, holds a moving piston and no block
        // or fluid tick is scheduled in it (Copy.moving, Copy.pending). The
        // first reading is taken in the call that performs the step, the next
        // one each tick. A copy is satisfied at the tick of the first of two
        // still readings running, where that tick is no later than since +
        // timeout, and done at the second; with none, it is done at since +
        // timeout + 1, satisfied null; and where its first reading already
        // falls past since + timeout, that one reading ends it, satisfied
        // null. Each records the moving pistons and the pending ticks of its
        // last reading.
        //
        // Why two readings: a block event the stimulus queues (a piston's
        // checkIfExtend, through Level.blockEvent), or one a block entity
        // queues as it ticks after the level's block events have run, is run
        // at the next level tick (ServerLevel.tick runs block ticks, fluid
        // ticks, raids, the chunk source, runBlockEvents, entities, block
        // entities, and runBlockEvents drains its queue: javap 26.3), and the
        // queue is a private field no reading sees. Whatever it starts shows
        // at the next reading as a moving piston or a pending tick, so a still
        // reading followed by another is a box nothing is about to move. A
        // lever beside a piston pulled at tick 20 reads still at 20, moving at
        // 21 and 22 (moving_piston in every cell the stroke enters), and still
        // at 23 and 24, the head and the moved block set down: satisfied 23.
        //
        // It does not see what a container holds or a hopper's cooldown, an
        // entity in flight (a pushed block of sand falling among them), or a
        // pulse still standing: a scenario that needs those waits for them by
        // their own steps.
        Hold still(JsonObject step, long now) {
            int timeout = step.get("timeout").getAsInt();
            int count = copies.size();
            long[] since = new long[count];
            // The tick of the copy's last reading where it was still, or -1.
            long[] quietAt = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            Arrays.fill(quietAt, -1);
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                since[i] = copy.lastStimulus;
                JsonObject event = event(now, "still");
                label(event, step);
                event.addProperty("since", since[i]);
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    Copy copy = copies.get(i);
                    int moving = copy.moving();
                    int pending = copy.pending();
                    boolean quiet = moving == 0 && pending == 0;
                    long last = since[i] + timeout;
                    JsonElement satisfied = null;
                    if (quiet && quietAt[i] >= 0 && quietAt[i] <= last) {
                        satisfied = new JsonPrimitive(quietAt[i]);
                    } else if (tick > last) {
                        satisfied = JsonNull.INSTANCE;
                    }
                    quietAt[i] = quiet ? tick : -1;
                    if (satisfied != null) {
                        done[i] = true;
                        events[i].add("satisfied", satisfied);
                        events[i].addProperty("moving", moving);
                        events[i].addProperty("pending", pending);
                    } else {
                        all = false;
                    }
                }
                return all;
            };
            return check.done(now) ? null : check;
        }

        // A lever pulled (LeverBlock.pull) or a button pressed
        // (ButtonBlock.press, which its own scheduled tick releases), as a
        // player's use does it: a button already down is left alone, as
        // the game leaves it. Anything else there is left alone and the step
        // recorded as not done -- the machine's failure, never the harness's.
        void use(JsonObject step, long now, boolean press) {
            for (Copy copy : copies) {
                BlockPos pos = copy.world(step.get("at"));
                BlockState found = level.getBlockState(pos);
                boolean done = false;
                if (!press && found.getBlock() instanceof LeverBlock lever) {
                    lever.pull(found, level, pos, null);
                    done = true;
                } else if (press && found.getBlock() instanceof ButtonBlock button) {
                    if (!found.getValue(ButtonBlock.POWERED)) {
                        button.press(found, level, pos, null);
                    }
                    done = true;
                }
                JsonObject event = event(now, press ? "press" : "use");
                label(event, step);
                event.add("at", step.get("at"));
                event.addProperty("done", done);
                event.addProperty("found", text(found));
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // A redstone block with a full update, and what stood there put back
        // with a full update when its ticks are up, both by the pump: never
        // GameTestHelper.pulseRedstone, which schedules a runnable. A block
        // entity there is the machine's failure, and nothing is placed.
        void pulse(JsonObject step, long now) {
            long ticks = step.get("ticks").getAsLong();
            for (Copy copy : copies) {
                BlockPos pos = copy.world(step.get("at"));
                BlockState was = level.getBlockState(pos);
                boolean done = level.getBlockEntity(pos) == null;
                if (done) {
                    level.setBlock(pos, Blocks.REDSTONE_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
                    pulses.add(new Pulse(copy, pos, step.get("at"), was, now + ticks));
                }
                JsonObject event = event(now, "pulse");
                label(event, step);
                event.add("at", step.get("at"));
                event.addProperty("ticks", ticks);
                event.addProperty("was", text(was));
                event.addProperty("done", done);
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        void endPulses(long now) {
            for (Iterator<Pulse> iterator = pulses.iterator(); iterator.hasNext(); ) {
                Pulse pulse = iterator.next();
                if (pulse.end() > now) {
                    continue;
                }
                level.setBlock(pulse.pos(), pulse.was(), Block.UPDATE_ALL);
                JsonObject event = event(now, "pulse_end");
                event.add("at", pulse.at());
                event.addProperty("now", text(level.getBlockState(pulse.pos())));
                pulse.copy().events.add(event);
                iterator.remove();
            }
        }

        // An item entity at the cell's center, at rest. The entity's id is
        // its type's, as an entity's id is in the game's own data.
        void drop(JsonObject step, long now) {
            String name = step.get("item").getAsString();
            int count = integer(step, "count", 1, 64, 1);
            Item item = BuiltInRegistries.ITEM.getValue(Identifier.parse(name));
            for (Copy copy : copies) {
                BlockPos pos = copy.world(step.get("at"));
                ItemEntity entity = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5,
                        new ItemStack(item, count), 0, 0, 0);
                if (!level.addFreshEntity(entity)) {
                    fault("drop: copy " + copy.label + ": the item entity was not added");
                }
                JsonObject event = event(now, "drop");
                label(event, step);
                event.add("at", step.get("at"));
                event.addProperty("item", name);
                event.addProperty("count", count);
                event.addProperty("entity", EntityType.getKey(entity.getType()).toString());
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // A put, a stimulus: that many of the item into that slot of the
        // container at the cell, in every copy, as a player's put makes it
        // (Contents.put). A put the game would not take from a player is
        // recorded as not done, with why: the machine's failure, never the
        // harness's.
        void put(JsonObject step, long now) {
            String item = step.get("item").getAsString();
            int count = integer(step, "count", 1, 99, 1);
            int slot = integer(step, "slot", 0, 255, 0);
            for (Copy copy : copies) {
                JsonObject event = event(now, "put");
                label(event, step);
                event.add("at", step.get("at"));
                Contents.put(level, copy.world(step.get("at")), item, count, slot, event);
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // The items lying loose in a box of every copy: the live item
        // entities whose boxes meet it, summed by id.
        void loose(JsonObject step, long now) {
            for (Copy copy : copies) {
                JsonObject event = event(now, "loose");
                label(event, step);
                event.add("from", step.get("from"));
                event.add("to", step.get("to"));
                event.add("loose", Contents.json(Contents.loose(level, copy.box(step))));
                copy.events.add(event);
            }
        }

        void time(JsonObject step, long now) {
            long time = step.get("time").getAsLong();
            helper.setTime(time);
            for (Copy copy : copies) {
                JsonObject event = event(now, "time");
                label(event, step);
                event.addProperty("set", time);
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // A growth, a stimulus: the box random-ticked in every copy from the
        // next call, each copy's growth its own (see Growth). Its event
        // names the box, the ticks and the until, as the step does.
        void randomTick(JsonObject step, long now) {
            long ticks = step.get("ticks").getAsLong();
            JsonObject asked = step.has("until") ? step.getAsJsonObject("until") : null;
            for (Copy copy : copies) {
                BlockPos until = asked == null ? null : copy.world(asked.get("at"));
                String block = asked == null ? null : asked.get("block").getAsString();
                growths.add(new Growth(Growth.box(copy.world(step.get("from")), copy.world(step.get("to"))),
                        now + ticks, until, block));
                JsonObject event = event(now, "random_tick");
                label(event, step);
                event.add("from", step.get("from"));
                event.add("to", step.get("to"));
                event.addProperty("ticks", ticks);
                if (asked != null) {
                    event.add("until", asked);
                }
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        void sample(JsonObject step, long now) {
            String name = step.get("name").getAsString();
            int every = step.get("every").getAsInt();
            long end = now + step.get("ticks").getAsLong();
            for (Copy copy : copies) {
                Sampler sampler = new Sampler(copy, step.getAsJsonArray("cells"), every, now, end);
                copy.samples.add(name, sampler.json);
                sampler.row(now);
                if (!sampler.over(now)) {
                    samplers.add(sampler);
                }
            }
        }

        void sampleDue(long now) {
            for (Iterator<Sampler> iterator = samplers.iterator(); iterator.hasNext(); ) {
                Sampler sampler = iterator.next();
                if ((now - sampler.start) % sampler.every == 0) {
                    sampler.row(now);
                }
                if (sampler.over(now)) {
                    iterator.remove();
                }
            }
        }

        // The tick-budget guard (tools/README.md, the tick guard): a level
        // drains at most 65,536 scheduled ticks a game tick, so with
        // thousands of copies ticking together the rest would run late and
        // one copy's timing would hang on the others. Called first in every
        // call after placement, before the call schedules anything: a tick in
        // a copy's box due by now is one the level's own drain left behind.
        void guard(long now) {
            long time = level.getGameTime();
            int blocks = 0;
            int fluids = 0;
            BlockPos first = null;
            for (long chunk : boxChunks) {
                LevelChunk loaded = loaded(chunk);
                for (ScheduledTick<Block> tick : within(loaded.getBlockTicks(), null, time)) {
                    if (inCopy(tick.pos())) {
                        blocks++;
                        first = first == null ? tick.pos() : first;
                    }
                }
                for (ScheduledTick<Fluid> tick : within(loaded.getFluidTicks(), null, time)) {
                    if (inCopy(tick.pos())) {
                        fluids++;
                        first = first == null ? tick.pos() : first;
                    }
                }
            }
            if (first != null && overdue++ < 10) {
                fault("overdue: " + blocks + " block ticks" + (fluids > 0 ? " and " + fluids + " fluid ticks" : "")
                        + " past their tick, first at (" + first.getX() + ", " + first.getY() + ", " + first.getZ()
                        + "), scenario tick " + now);
            }
        }

        boolean inCopy(BlockPos pos) {
            for (Copy copy : copies) {
                if (copy.box.isInside(pos)) {
                    return true;
                }
            }
            return false;
        }

        // A chunk under a copy, loaded: it is forced, and one that is not
        // there stops the execution rather than read as holding nothing.
        LevelChunk loaded(long chunk) {
            LevelChunk loaded = level.getChunkSource().getChunkNow(ChunkPos.getX(chunk), ChunkPos.getZ(chunk));
            if (loaded == null) {
                throw new IllegalStateException("chunk (" + ChunkPos.getX(chunk) + ", " + ChunkPos.getZ(chunk)
                        + ") under a copy is not loaded");
            }
            return loaded;
        }

        @Override
        void complete() {
            result.add("await", awaited);
            JsonArray json = new JsonArray();
            for (Copy copy : copies) {
                if (copy.stood) {
                    json.add(copy.json());
                }
            }
            result.add("copies", json);
        }

        // One copy: where it stands, and everything recorded of it.
        final class Copy {
            final String label;
            final BlockPos at;
            final BlockPos origin;
            final BlockPos reference;
            final BoundingBox box;
            final List<Long> chunks = new ArrayList<>();
            final JsonArray events = new JsonArray();
            final JsonObject snapshots = new JsonObject();
            final JsonObject samples = new JsonObject();
            long lastStimulus;
            int hash;
            JsonArray setOrder = new JsonArray();
            int occupiedBefore;
            boolean stood;
            BlockState[] previous;
            JsonObject wake;
            // A wake's readings from before its passes: each cell's state,
            // block entity and the block entity's saved text, null for none.
            BlockState[] wakeStates;
            BlockEntity[] wakeEntities;
            String[] wakeTexts;

            Copy(String label, int[] at, int[] reference) {
                this.label = label;
                this.at = new BlockPos(at[0], at[1], at[2]);
                this.origin = this.at.offset(margin, margin, margin);
                this.reference = new BlockPos(reference[0], reference[1], reference[2]);
                this.box = new BoundingBox(at[0], at[1], at[2],
                        at[0] + sizeX - 1, at[1] + sizeY - 1, at[2] + sizeZ - 1);
                for (int cx = box.minX() >> 4; cx <= box.maxX() >> 4; cx++) {
                    for (int cz = box.minZ() >> 4; cz <= box.maxZ() >> 4; cz++) {
                        chunks.add(ChunkPos.pack(cx, cz));
                    }
                }
            }

            // The cells of the box, margin included, that hold a moving
            // piston: the block a stroke sets in every cell it enters and
            // in a retracting base, until each is set down.
            int moving() {
                int found = 0;
                for (int i = 0; i < volume; i++) {
                    if (level.getBlockState(position(i)).is(Blocks.MOVING_PISTON)) {
                        found++;
                    }
                }
                return found;
            }

            // The block and fluid ticks scheduled in the box, however far
            // off: what a wake records as pending, and what keeps a still
            // reading from being still.
            int pending() {
                int found = 0;
                for (long chunk : chunks) {
                    LevelChunk loaded = loaded(chunk);
                    found += within(loaded.getBlockTicks(), box, Long.MAX_VALUE).size();
                    found += within(loaded.getFluidTicks(), box, Long.MAX_VALUE).size();
                }
                return found;
            }

            // The world cell of an index of the box: y, then z, then x.
            BlockPos position(int index) {
                return at.offset(index % sizeX, index / (sizeX * sizeZ), (index / sizeX) % sizeZ);
            }

            // The layout-relative cell of an index of the box.
            JsonArray relative(int index) {
                JsonArray cell = new JsonArray();
                cell.add(index % sizeX - margin);
                cell.add(index / (sizeX * sizeZ) - margin);
                cell.add((index / sizeX) % sizeZ - margin);
                return cell;
            }

            // The world cell of a layout-relative one, as a step names it.
            BlockPos world(JsonElement relative) {
                int[] cell = cell(relative, "at");
                return origin.offset(cell[0], cell[1], cell[2]);
            }

            // The world box of a layout-relative box a step names, "from" and
            // "to", as full blocks.
            AABB box(JsonObject step) {
                return AABB.encapsulatingFullBlocks(world(step.get("from")), world(step.get("to")));
            }

            String blockEntity(BlockPos pos) {
                BlockEntity entity = level.getBlockEntity(pos);
                return entity == null ? null : saved(entity);
            }

            String saved(BlockEntity entity) {
                return entity.saveWithoutMetadata(level.registryAccess()).toString();
            }

            BlockEntity[] blockEntities() {
                BlockEntity[] entities = new BlockEntity[volume];
                for (int i = 0; i < volume; i++) {
                    entities[i] = level.getBlockEntity(position(i));
                }
                return entities;
            }

            String[] texts(BlockEntity[] entities) {
                String[] texts = new String[volume];
                for (int i = 0; i < volume; i++) {
                    texts[i] = entities[i] == null ? null : saved(entities[i]);
                }
                return texts;
            }

            // Every cell whose block entity's saved text differs between
            // before the wake's passes and now, in y, z, x order: its text
            // then and now, null where there was or is none, and whether the
            // wake counts the change -- where the block entity, the one now
            // or else the one that stood, is neither a Container, whose
            // contents a ticker may move, nor ticked by its block
            // (BlockStateBase.getTicker, null for a chest on the server and
            // not for a hopper, javap 26.3).
            JsonArray contents() {
                JsonArray contents = new JsonArray();
                for (int i = 0; i < volume; i++) {
                    BlockPos pos = position(i);
                    BlockEntity now = level.getBlockEntity(pos);
                    String text = now == null ? null : saved(now);
                    if (Objects.equals(wakeTexts[i], text)) {
                        continue;
                    }
                    JsonObject change = new JsonObject();
                    change.add("at", relative(i));
                    change.addProperty("was", wakeTexts[i]);
                    change.addProperty("now", text);
                    change.addProperty("counted", now != null ? counted(now, level.getBlockState(pos))
                            : counted(wakeEntities[i], wakeStates[i]));
                    contents.add(change);
                }
                return contents;
            }

            boolean counted(BlockEntity entity, BlockState state) {
                return !(entity instanceof Container) && state.getTicker(level, entity.getType()) == null;
            }

            BlockState[] states() {
                BlockState[] states = new BlockState[volume];
                for (int i = 0; i < volume; i++) {
                    states[i] = level.getBlockState(position(i));
                }
                return states;
            }

            // Every cell whose state differs between two readings of the box,
            // with the tick of the second (none for -1).
            JsonArray changes(BlockState[] before, BlockState[] after, long tick) {
                JsonArray changes = new JsonArray();
                for (int i = 0; i < volume; i++) {
                    if (before[i] == after[i]) {
                        continue;
                    }
                    JsonObject change = new JsonObject();
                    change.add("at", relative(i));
                    change.addProperty("was", text(before[i]));
                    change.addProperty("now", text(after[i]));
                    if (tick >= 0) {
                        change.addProperty("tick", tick);
                    }
                    changes.add(change);
                }
                return changes;
            }

            // Every state and block entity of the box, the states as indices
            // into a palette in the order first met.
            JsonObject snapshot(long tick) {
                Map<String, Integer> palette = new HashMap<>();
                JsonArray names = new JsonArray();
                JsonArray cells = new JsonArray();
                JsonObject entities = new JsonObject();
                for (int i = 0; i < volume; i++) {
                    BlockPos pos = position(i);
                    String name = text(level.getBlockState(pos));
                    Integer slot = palette.get(name);
                    if (slot == null) {
                        slot = palette.size();
                        palette.put(name, slot);
                        names.add(name);
                    }
                    cells.add(slot);
                    String entity = blockEntity(pos);
                    if (entity != null) {
                        JsonArray cell = relative(i);
                        entities.addProperty(cell.get(0) + "," + cell.get(1) + "," + cell.get(2), entity);
                    }
                }
                JsonObject snapshot = new JsonObject();
                snapshot.addProperty("tick", tick);
                snapshot.add("palette", names);
                snapshot.add("cells", cells);
                snapshot.add("block_entities", entities);
                return snapshot;
            }

            JsonObject json() {
                JsonObject json = new JsonObject();
                json.addProperty("label", label);
                json.add("at", array(at));
                json.add("reference", array(reference));
                json.addProperty("hash", hash);
                json.add("set_order", setOrder);
                json.addProperty("occupied_before", occupiedBefore);
                json.add("events", events);
                json.add("snapshots", snapshots);
                json.add("samples", samples);
                return json;
            }
        }

        // Some cells of one copy, read every so many ticks from the step that
        // starts it until its ticks are up: a row at start + k * every for
        // every k that stays within them, the start's own among them.
        final class Sampler {
            final List<BlockPos> cells = new ArrayList<>();
            final int every;
            final long start;
            final long last;
            final Map<String, Integer> palette = new HashMap<>();
            final JsonArray names = new JsonArray();
            final JsonArray rows = new JsonArray();
            final JsonObject json = new JsonObject();

            Sampler(Copy copy, JsonArray at, int every, long start, long end) {
                this.every = every;
                this.start = start;
                this.last = start + (end - start) / every * every;
                for (JsonElement cell : at) {
                    cells.add(copy.world(cell));
                }
                json.addProperty("every", every);
                json.add("cells", at);
                json.add("palette", names);
                json.add("rows", rows);
            }

            void row(long tick) {
                JsonArray slots = new JsonArray();
                for (BlockPos pos : cells) {
                    String name = text(level.getBlockState(pos));
                    Integer slot = palette.get(name);
                    if (slot == null) {
                        slot = palette.size();
                        palette.put(name, slot);
                        names.add(name);
                    }
                    slots.add(slot);
                }
                JsonArray row = new JsonArray();
                row.add(tick);
                row.add(slots);
                rows.add(row);
            }

            // Whether the last row's tick has come: asked at every call, not
            // only at a row's, so it is the last row's tick that decides.
            boolean over(long tick) {
                return tick >= last;
            }
        }
    }
}
