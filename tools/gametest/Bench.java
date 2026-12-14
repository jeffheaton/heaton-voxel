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
import java.util.Collections;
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
import java.util.UUID;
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
import net.minecraft.nbt.NumericTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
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
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.EntitySpawnRequest;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.server.commands.FillBiomeCommand;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.MobSpawnSettings;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.structures.NetherFortressPieces;
import net.minecraft.util.random.Weighted;
import com.mojang.datafixers.util.Either;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.Holder;
import net.minecraft.nbt.IntArrayTag;
import net.minecraft.nbt.LongTag;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.schedule.Activity;
import net.minecraft.world.entity.item.PrimedTnt;
import net.minecraft.world.level.entity.EntityTypeTest;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.vehicle.ContainerEntity;
import net.minecraft.world.entity.vehicle.minecart.AbstractMinecart;
import net.minecraft.world.flag.FeatureFlagSet;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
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
            if (!asked.has("count")) {
                // H1 (D4): a range where the condition names no count.
                return (!asked.has("at_least") || total >= asked.get("at_least").getAsInt())
                        && (!asked.has("at_most") || total <= asked.get("at_most").getAsInt());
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
    // pos, level.getRandom()) -- the block's own random tick. A liquid
    // block is such a block: LiquidBlock.isRandomlyTicking and randomTick
    // hand on to its FluidState (javap 26.4), so a lava block, source or
    // flow, is ticked here through LavaFluid.randomTick, once a call (the
    // spike's X12 lights fire with it). Water has no random tick:
    // WaterFluid and FlowingFluid do not override Fluid.randomTick, which
    // returns. The game's own tick also hands a picked cell's FluidState a
    // random tick of its own after the block's (ServerLevel.tickChunk,
    // 203-218 and 221-245, javap 26.4), which this op does not: a picked
    // lava block gets two there and one here, and the fluid of a
    // waterlogged block none here, which loses nothing while lava is the
    // one fluid that ticks and no block holds it. A growth begun at tick t
    // ticks the box at every tick after t, before what the driver samples
    // there, and ends at t + ticks, as a wait of ticks ends: ticks - 1
    // random ticks in all. With an until, it ends sooner, in the first tick
    // its until cell holds that block, read after the box was ticked.
    //
    // S2 (D14): an until may name props beside its block, each property at
    // the value named, as a condition's props are; the growth then ends in
    // the first tick its cell holds that block with every one of them, by
    // the test a condition gets (Execution.holds). withProps is that until,
    // null where it names no props: every growth a committed case starts,
    // since protocol 2's check refused any key of an until but at and block
    // until H1, so the four-argument form, and the tick's last statement,
    // are what they were.
    record Growth(List<BlockPos> cells, long end, BlockPos until, String block, JsonObject withProps) {
        Growth(List<BlockPos> cells, long end, BlockPos until, String block) {
            this(cells, end, until, block, null);
        }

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
            if (withProps != null) {
                return until != null && Execution.holds(level.getBlockState(until), withProps);
            }
            return until != null
                    && BuiltInRegistries.BLOCK.getKey(level.getBlockState(until).getBlock()).toString().equals(block);
        }

        // Every growth running, ticked once, in the order they began; the
        // ones that are over taken out.
        static void due(ServerLevel level, List<Growth> growths, long now) {
            growths.removeIf(growth -> growth.tick(level, now));
        }

        // S2 (D14): the props an until names beside its block: an object of
        // at least one property, each a string, a property the block's own
        // state definition has (StateDefinition.getProperty) and a value it
        // takes by its own name of it (ownName: Property.getValue, then
        // Property.getName of what it read, javap 26.4). An until that could never
        // hold would run its growth out to its ticks without a word, so it
        // is refused by name.
        static void props(String block, JsonElement element, String what) {
            if (element == null || !element.isJsonObject() || element.getAsJsonObject().size() == 0) {
                throw new IllegalArgumentException(what + ": an until's props is " + element
                        + ", not an object of one or more properties");
            }
            var definition = BuiltInRegistries.BLOCK.getValue(Identifier.parse(block)).getStateDefinition();
            for (Map.Entry<String, JsonElement> entry : element.getAsJsonObject().entrySet()) {
                JsonElement value = entry.getValue();
                if (!value.isJsonPrimitive() || !value.getAsJsonPrimitive().isString()) {
                    throw new IllegalArgumentException(what + ": props " + entry.getKey() + " is " + value
                            + ", not a string");
                }
                Property<?> property = definition.getProperty(entry.getKey());
                if (property == null) {
                    throw new IllegalArgumentException(what + ": " + block + " has no property " + entry.getKey());
                }
                if (!ownName(property, value.getAsString())) {
                    throw new IllegalArgumentException(what + ": " + block + "'s " + entry.getKey()
                            + " takes no value " + value.getAsString() + " by that name");
                }
            }
        }

        // Whether a property takes a value by its own name of it. Its
        // getValue reads more spellings than its getName writes
        // (IntegerProperty.getValue is Integer.parseInt and a range test,
        // javap 26.4, so "03" and "+3" are 3), while a growth's until ends
        // by comparing names (Execution.holds), so a value given in another
        // spelling would never hold.
        static <T extends Comparable<T>> boolean ownName(Property<T> property, String given) {
            Optional<T> parsed = property.getValue(given);
            return parsed.isPresent() && property.getName(parsed.get()).equals(given);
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
                case "spawn_abs" -> {
                    // Protocol 2's spawn at absolute cells (rule 4: one
                    // implementation an op, Copies.spawnAt): "type", "at",
                    // and "nbt", "count" (1 to 64), "finalize", "free_will"
                    // and "rebase" as spawn takes them, rebase.pos adding
                    // nothing, since the cells are the world's. What explodes
                    // is refused: protocol 1 has no fuse guard. The event:
                    // the UUIDs made, what failed and why.
                    String type = Execution.string(step, "type");
                    Identifier id = Identifier.tryParse(type);
                    // A whole id, as spawn asks: a bare one would miss the
                    // explosive list and the player test below.
                    if (id == null || !id.toString().equals(type)) {
                        throw new IllegalArgumentException("spawn_abs: type " + type + ": not a whole id");
                    }
                    if (!BuiltInRegistries.ENTITY_TYPE.containsKey(id)
                            || type.equals("minecraft:player")) {
                        throw new IllegalArgumentException("spawn_abs: no entity type " + type + " it spawns");
                    }
                    CompoundTag tag;
                    try {
                        tag = step.has("nbt") ? TagParser.parseCompoundFully(Execution.string(step, "nbt"))
                                : new CompoundTag();
                    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException error) {
                        throw new IllegalArgumentException("spawn_abs: nbt: " + error.getMessage());
                    }
                    tag.putString("id", type);
                    List<String> explosives = new ArrayList<>();
                    Copies.explosiveEntities(tag, explosives, "spawn_abs");
                    if (!explosives.isEmpty()) {
                        throw new IllegalArgumentException("spawn_abs: " + new TreeSet<>(explosives)
                                + " explode, and protocol 1 has no fuse guard");
                    }
                    int count = Execution.integer(step, "count", 1, 64, 1);
                    boolean finalize = Copies.flag(step, "finalize");
                    boolean freeWill = !step.has("free_will") || Copies.flag(step, "free_will");
                    JsonObject rebase = step.has("rebase") ? Execution.object(step.get("rebase"), "rebase")
                            : new JsonObject();
                    BlockPos at = relative(step, "at");
                    JsonObject event = event(tick, op);
                    event.add("at", step.get("at"));
                    event.addProperty("type", type);
                    event.addProperty("free_will", freeWill);
                    event.addProperty("finalize", finalize);
                    JsonArray uuids = new JsonArray();
                    JsonArray failed = new JsonArray();
                    for (int i = 0; i < count; i++) {
                        Copies.Spawned spawned = Copies.spawnAt(level, at, step, BlockPos.ZERO, finalize, freeWill,
                                rebase);
                        if (spawned.entity() == null) {
                            failed.add(spawned.why());
                        } else {
                            uuids.add(spawned.entity().getUUID().toString());
                        }
                    }
                    event.add("uuids", uuids);
                    if (!failed.isEmpty()) {
                        event.add("failed", failed);
                    }
                    events.add(event);
                }
                case "discard_abs" -> {
                    // Protocol 2's discard at absolute cells (rule 4,
                    // Copies.discardAll): every live entity but a player of
                    // "type" whose box meets the box "from" "to", passing
                    // "where", discarded; the event counts them by type and
                    // lists their UUIDs.
                    Copies.absFilter(step, op);
                    List<Entity> found = Copies.absMatching(level, step);
                    JsonObject event = event(tick, op);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                    Copies.describeAbs(found, event);
                    Copies.discardAll(found);
                    events.add(event);
                }
                case "hurt_abs" -> {
                    // Protocol 2's hurt at absolute cells (rule 4,
                    // Copies.hurtAll): the same filter as discard_abs, an
                    // "amount", and "by" a player (the last player_abs stood),
                    // a fall or the generic source.
                    Copies.absFilter(step, op);
                    JsonElement amount = step.get("amount");
                    if (amount == null || !amount.isJsonPrimitive() || !amount.getAsJsonPrimitive().isNumber()
                            || amount.getAsDouble() < 0) {
                        throw new IllegalArgumentException("hurt_abs: amount is " + amount + ", not a number");
                    }
                    String by = Execution.string(step, "by");
                    if (!by.equals("player") && !by.equals("fall") && !by.equals("generic")) {
                        throw new IllegalArgumentException("hurt_abs: by is " + by + ", not player, fall or generic");
                    }
                    ServerPlayer player = null;
                    if (by.equals("player")) {
                        for (ServerPlayer stood : players) {
                            if (!stood.isRemoved()) {
                                player = stood;
                            }
                        }
                        if (player == null) {
                            throw new IllegalArgumentException("hurt_abs: by a player, and no player_abs stands");
                        }
                    }
                    JsonObject event = event(tick, op);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                    event.add("hits", Copies.hurtAll(level, Copies.absMatching(level, step),
                            Copies.damage(level, by, player), amount.getAsFloat(), entity -> null));
                    events.add(event);
                }
                case "spawn_watch" -> spawnWatch(tick, step);
                case "random_tick_abs" -> {
                    // Protocol 2's random_tick at absolute cells, for a
                    // world this library wrote (see Growth): from the next
                    // tick, the box from "from" to "to" ticked once a tick,
                    // before the samplers, for "ticks" (1 to MAX_TICKS), or
                    // until the cell "until" {at, block} holds that block.
                    // The run does not end while it runs.
                    BlockPos from = relative(step, "from");
                    BlockPos to = relative(step, "to");
                    if (from.getX() > to.getX() || from.getY() > to.getY() || from.getZ() > to.getZ()) {
                        throw new IllegalArgumentException("random_tick_abs: the box from " + step.get("from")
                                + " to " + step.get("to") + " runs backward");
                    }
                    long ticks = Execution.integer(step.get("ticks"), "ticks", 1, Execution.MAX_TICKS);
                    BlockPos until = null;
                    String block = null;
                    JsonObject withProps = null;
                    JsonObject event = event(tick, op);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                    event.addProperty("ticks", ticks);
                    if (step.has("until")) {
                        JsonObject asked = Execution.object(step.get("until"), "until");
                        until = relative(asked, "at");
                        block = Growth.block(Execution.string(asked, "block"), "random_tick_abs");
                        // S2 (D14): props beside the block, as protocol 2's
                        // until takes them.
                        if (asked.has("props")) {
                            Growth.props(block, asked.get("props"), "random_tick_abs");
                            withProps = asked;
                        }
                        event.add("until", asked);
                    }
                    growths.add(new Growth(Growth.box(from, to), tick + ticks, until, block, withProps));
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
    //   random_tick {from, to, ticks, until: {at, block, props}}
    //                                            the box random-ticked once a tick from
    //                                            the next call, before the samples, for
    //                                            ticks (1 to 240000), or until the until
    //                                            cell holds that block, with each
    //                                            property props names (H1, optional) at
    //                                            its value, in the background (see
    //                                            Growth)
    //
    // H1 added twelve more, each refused without the plan field it needs
    // (needsEntities, and the explosive lists): spawn, player, hurt,
    // use_item, ride, effect, raid, place, biome, structure, count and
    // discard, each documented at its method; and to protocol 1, spawn_abs,
    // discard_abs and hurt_abs. An input's plan fields, "entities", "reach",
    // "explosive" and "clock", are read by readPlan; an input that names
    // none runs as it did before them. Every tick bound is MAX_TICKS.
    //
    // H1's second segment added no op, only fields, each refused without
    // the plan field it needs: a still's "entities" (the types that must
    // rest too, see stillEntities), a wait_until's or record's "entity" (a
    // keyed entity's items, see recordEntity), a record's "fluid" (the
    // fluid state at its cell), an until's "props"; the per-call escape
    // guard under "entities" (see escapes), and the clock's turns under
    // "clock" (see myTurn).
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
    // use, press, pulse, drop, put, time and random_tick are stimuli, and of
    // H1's ops spawn, hurt, use_item, ride, effect, raid, place, biome,
    // structure and discard (player and count are not): each copy's last stimulus
    // becomes that tick, and a wait_until, watch or still counts its window
    // from it, but where its "window" says "step", or where a wait_until's
    // or watch's condition asks "entities" or "clock" and it names no
    // window: those count from the step (see windowFromStep). biome and
    // structure set the last stimulus here though scenario.STIMULI, the
    // steps that work a machine, does not name Biome or Structure: they
    // are setup (scenario._SETUP), which _at_rest_rule holds before the
    // wake outside the bench, so there a window they start is one that
    // follows the wake with no stimulus between, counted from the last
    // setup or time step as it would be from a time step alone; and
    // probe_machines' judge sets its last stimulus at each of the two as
    // this does, so an event's since and the judge's origin agree, in the
    // bench too. Left so on purpose: a change to either side moves the
    // other (tests/test_bench_driver.py's SetupStimulusTests). A use or press
    // that finds no lever or button, a pulse at a block entity, and a put a
    // player could not make are recorded as not done: the machine's
    // failure, never the harness's.
    // A random_tick is each copy's own: its until is read in that copy, and
    // ends that copy's ticking alone. It runs in the driver's call, after
    // the level's whole tick, where the game's own random ticks fall between
    // its scheduled ticks and its block events (see Growth), and an
    // execution does not end while one runs. A windowed step after it is
    // the execution's, as every step is: it ends when every copy has met it
    // or run out its window, and the next step begins for all of them
    // together.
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

        // The longest any step may run or wait, in game ticks: every tick
        // bound a step is checked against, of both protocols, ten in-game
        // days. It was 72000 in each place before H1 made it one constant,
        // and a wait was unbounded.
        static final int MAX_TICKS = 240000;

        // The ops a later phase brings, and the phase. H1 built the two the
        // driver once reserved, spawn and player, so nothing is reserved.
        static final Map<String, String> RESERVED = Map.of();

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

        // H1's three hooks, each called by finish() and each nothing here,
        // so the calibration, the sweeps and the level stage's execution
        // (LevelStage.Asks) run nothing new. Copies overrides all three, each
        // override's first statement the plan field it runs under.
        //
        // sweep(): what the execution's copies made, taken away as it ends,
        // before complete().
        void sweep() {
        }

        // stampClock(): the clock on every event not yet stamped.
        void stampClock() {
        }

        // handOn(): the clock's turn handed to the next execution of the
        // input, after everything else, whatever ended this one.
        void handOn() {
        }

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
        // that did not apply shows here, never in a machine's trace. The
        // clock is the overworld's, the one the environment sets
        // (TestEnvironmentDefinition$ClockTime through the server's
        // clockManager), read by Level.getOverworldClockTime in any
        // dimension: getDefaultClockTime reads the level's own dimension
        // type's clock, which the nether has none of, and answers 0 there
        // (Optional.orElse(0), javap 26.4).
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
                json.addProperty("clock", level.getOverworldClockTime());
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
                // The end sweep and the clock's last stamp, before the result
                // is composed and in a try of their own, so an execution
                // ended by a fault sweeps too. Nothing for any execution but
                // a Copies planned for them.
                try {
                    sweep();
                    stampClock();
                } catch (Throwable error) {
                    error.printStackTrace();
                    fault("driver error: " + error);
                }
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
            } finally {
                // The clock's turn goes on whatever ended the execution, a
                // fault before placement among it. Nothing but for a Copies
                // planned "clock".
                try {
                    handOn();
                } catch (Throwable error) {
                    error.printStackTrace();
                }
            }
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
        final List<Sampled> samplers = new ArrayList<>();
        final List<Growth> growths = new ArrayList<>();
        final JsonObject awaited = new JsonObject();
        boolean placed;
        long placedTime;
        int index;
        Hold hold;
        int overdue;

        // ---- H1: the plan fields, each off unless the input names it. Every
        // statement H1 added runs under one of them, under the case of an op
        // no committed case names, or under a has() test of a field no
        // committed step carries, so an input that names none is read, run
        // and recorded exactly as before.
        //
        //   "entities": true   placed entities keyed, the escape list and
        //                      the end sweep of everything the copy keyed
        //                      or made
        //   "reach": 0..192    cells past the structure's box, each way in x
        //                      and z and up, and min(reach, 4) down, that an
        //                      entity box, a biome box, a place, spawn or
        //                      player cell may name; the chunks under it are
        //                      forced and awaited with the copy's own
        //   "explosive": true  the level-wide fuse guard every tick, and
        //                      primed TNT swept at the end; refused without
        //                      "entities", since a charge is an entity and
        //                      the sweep that takes it is the entity sweep
        //   "clock": true      every event's "detail" carries the clock and
        //                      the game time, and the input's executions
        //                      take turns
        boolean planEntities;
        int reach;
        // The index of the step check() is reading, under "clock" only (the
        // time rule).
        int checking;
        boolean explosive;
        boolean planClock;

        // The executions planned explosive that have placed and not ended,
        // by level, and the game time each level's fuse guard last scanned
        // at: one scan a level a game tick, whichever execution comes first
        // (a batch's executions share their level).
        static final Map<ServerLevel, List<Copies>> EXPLOSIVE = new IdentityHashMap<>();
        static final Map<ServerLevel, Long> FUSE_SCANNED = new IdentityHashMap<>();

        Copies(Input input, GameTestHelper helper, Path out, int run) {
            super(input, helper, out, run);
        }

        static boolean flag(JsonObject json, String key) {
            JsonElement element = json.get(key);
            if (element == null) {
                return false;
            }
            if (!element.isJsonPrimitive() || !element.getAsJsonPrimitive().isBoolean()) {
                throw new IllegalArgumentException(key + " is " + element + ", not true or false");
            }
            return element.getAsBoolean();
        }

        void readPlan(JsonObject json) {
            // Read whole before any is set: a refused plan leaves every field
            // false, so finish()'s hooks do nothing for it (no level-wide TNT
            // sweep for an input that was never placed).
            boolean entities = flag(json, "entities");
            int planReach = integer(json, "reach", 0, 192, 0);
            boolean explodes = flag(json, "explosive");
            boolean clock = flag(json, "clock");
            if (explodes && !entities) {
                throw new IllegalArgumentException("explosive is true and entities is not: a charge is an entity, "
                        + "and only the entity sweep takes it");
            }
            planEntities = entities;
            reach = planReach;
            explosive = explodes;
            planClock = clock;
            // S2 (D15): the run joins its input's turns, under "clock" only.
            if (planClock) {
                TURNS.computeIfAbsent(input.id, id -> new TreeSet<>()).add(run);
            }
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
            // H1: the chunks under each copy's reach, forced and awaited with
            // its own. At reach 0 the list is the loop's above, as it was.
            if (reach > 0) {
                for (Copy copy : copies) {
                    needed.addAll(copy.reachChunks);
                }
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
            readPlan(json);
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
                    if (planClock) {
                        checking = i;
                    }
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
                // H1: what explodes in the template, held to "explosive", is
                // asked only of an input planned "entities" or "explosive";
                // for every other input Python refuses an explosive layout
                // before any launch, so no unplanned input runs this.
                if (planEntities || explosive) {
                    try {
                        checkTemplate(template);
                    } catch (IllegalArgumentException error) {
                        fault("structure " + structure + ": " + error.getMessage());
                    }
                }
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
            String needs = needsEntities(step, op);
            if (needs != null && !planEntities) {
                throw new IllegalArgumentException(needs + ": only under \"entities\": true, which keys what the "
                        + "copy placed and sweeps what the case made");
            }
            switch (op) {
                case "snapshot" -> {
                    String name = string(step, "name");
                    if (name.isEmpty() || name.equals("_placed")) {
                        throw new IllegalArgumentException("snapshot \"" + name + "\": the name is not one a step takes");
                    }
                    if (step.has("entities")) {
                        snapshotEntities(step.get("entities"));
                    }
                }
                case "wake" -> integer(step, "settle", 0, MAX_TICKS, 20);
                case "record" -> {
                    if (extraRecord(step)) {
                        checkExtraRecord(step);
                    } else if (step.has("entity")) {
                        checkEntityRecord(step);
                    } else {
                        inside(step.get("at"));
                    }
                }
                case "use", "press" -> inside(step.get("at"));
                case "spawn" -> checkSpawn(step);
                case "player" -> {
                    if (step.has("remove")) {
                        if (!flag(step, "remove") || step.has("at")) {
                            throw new IllegalArgumentException("player: remove is true, and names no cell");
                        }
                    } else {
                        reachable(step.get("at"), "at");
                        // A mock player is never ticked as a player (its
                        // Player.tick runs only from a connection's packet
                        // listener, javap 26.4), and H1 does not tick it:
                        // the spike's "tick" is refused by name.
                        if (step.has("tick")) {
                            throw new IllegalArgumentException("player: tick is not taken; a stood player is "
                                    + "never ticked as a player");
                        }
                    }
                }
                case "hurt" -> {
                    filter(step, false);
                    JsonElement amount = step.get("amount");
                    if (amount == null || !amount.isJsonPrimitive() || !amount.getAsJsonPrimitive().isNumber()
                            || amount.getAsDouble() < 0) {
                        throw new IllegalArgumentException("hurt: amount is " + amount + ", not a number");
                    }
                    String by = string(step, "by");
                    if (!by.equals("player") && !by.equals("fall") && !by.equals("generic")) {
                        throw new IllegalArgumentException("hurt: by is " + by + ", not player, fall or generic");
                    }
                }
                case "use_item" -> {
                    reachable(step.get("at"), "at");
                    Contents.item(string(step, "item"), "use_item");
                    if (EXPLOSIVE_ITEMS.contains(string(step, "item")) && !explosive) {
                        throw new IllegalArgumentException("use_item " + string(step, "item")
                                + ": only under \"explosive\": true");
                    }
                    if (step.has("face") && Direction.byName(string(step, "face")) == null) {
                        throw new IllegalArgumentException("use_item: no such face " + step.get("face"));
                    }
                }
                case "ride" -> {
                    if (step.has("dismount")) {
                        if (!flag(step, "dismount") || step.has("key")) {
                            throw new IllegalArgumentException("ride: dismount is true, and names no key");
                        }
                    } else {
                        string(step, "key");
                    }
                }
                case "effect" -> {
                    effect(string(step, "id"));
                    integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
                    integer(step, "amplifier", 0, 255, 0);
                }
                case "raid" -> reachable(step.get("at"), "at");
                case "wait_until" -> {
                    condition(step, false);
                    integer(step.get("timeout"), "timeout", 0, MAX_TICKS);
                    window(step);
                }
                case "watch" -> {
                    condition(object(step.get("first"), "first"), true);
                    condition(object(step.get("then"), "then"), true);
                    integer(step.get("timeout"), "timeout", 0, MAX_TICKS);
                    window(step);
                }
                case "pulse" -> {
                    inside(step.get("at"));
                    integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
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
                    integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
                    if (step.has("until")) {
                        JsonObject until = object(step.get("until"), "until");
                        // S2 (D14): props joins at and block, a refusal
                        // loosened; no committed until names it.
                        for (String key : until.keySet()) {
                            if (!key.equals("at") && !key.equals("block") && !key.equals("props")) {
                                throw new IllegalArgumentException("random_tick: an until names at, block and "
                                        + "props, not " + key);
                            }
                        }
                        inside(until.get("at"));
                        Growth.block(string(until, "block"), "random_tick");
                        if (until.has("props")) {
                            Growth.props(string(until, "block"), until.get("props"), "random_tick");
                        }
                    }
                }
                case "still" -> {
                    JsonElement timeout = step.get("timeout");
                    if (timeout == null || !timeout.isJsonPrimitive() || !timeout.getAsJsonPrimitive().isNumber()
                            || timeout.getAsDouble() != Math.rint(timeout.getAsDouble())
                            || timeout.getAsDouble() < 0 || timeout.getAsDouble() > MAX_TICKS) {
                        throw new IllegalArgumentException("timeout is " + timeout
                                + ", not an integer from 0 to " + MAX_TICKS);
                    }
                    if (step.has("entities")) {
                        stillEntityTypes(step);
                    }
                }
                case "time" -> {
                    integer(step.get("time"), "time", 0, Integer.MAX_VALUE);
                    // D12: helper.setTime sets the overworld's clock whatever
                    // the level, so a time outside the overworld is refused.
                    if (level.dimension() != Level.OVERWORLD) {
                        throw new IllegalArgumentException("time: the case stands in "
                                + level.dimension().identifier() + ", and time sets the overworld's clock");
                    }
                    // D15: under "clock": true, time only as the case's first
                    // step, which makes the clock at placement a known number.
                    if (planClock && checking != 0) {
                        throw new IllegalArgumentException("time: under \"clock\": true, only as step 0");
                    }
                }
                case "place" -> {
                    reachable(step.get("at"), "at");
                    BlockState state = blockState(string(step, "state"));
                    String placed = BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
                    if (EXPLOSIVE_BLOCKS.contains(placed) && !explosive) {
                        throw new IllegalArgumentException("place " + placed + ": only under \"explosive\": true");
                    }
                }
                case "biome" -> {
                    biome(string(step, "biome"));
                    reachBox(step.get("in"), "in");
                }
                case "structure" -> {
                    structure(string(step, "id"));
                    reachBox(step.get("in"), "in");
                }
                case "wait" -> integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
                case "sample" -> {
                    string(step, "name");
                    if (step.has("entity")) {
                        checkEntitySample(step);
                        break;
                    }
                    JsonArray cells = list(step, "cells");
                    if (cells.isEmpty() || cells.size() > 64) {
                        throw new IllegalArgumentException("sample: " + cells.size() + " cells, not 1 to 64");
                    }
                    for (JsonElement cell : cells) {
                        inside(cell);
                    }
                    integer(step.get("every"), "every", 1, MAX_TICKS);
                    integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
                }
                case "count" -> {
                    string(step, "name");
                    filter(object(step.get("entities"), "entities"), false);
                    if (step.has("xp")) {
                        flag(step, "xp");
                    }
                }
                case "discard" -> filter(step, false);
                default -> throw new IllegalArgumentException("op " + op + ": no such op");
            }
            if (step.has("label")) {
                string(step, "label");
            }
        }

        // ---- H1: what the new steps and conditions take.

        // The spike check's finding 3: what explodes, held to "explosive": true
        // (the fuse guard, the TNT sweep, and the runner's obsidian shell).
        // The five the check named, and three more that explode where they
        // land or die: a ghast's fireball (LargeFireball), a wither's skull,
        // and the ghast that shoots one. A small fireball sets fire and is
        // not here.
        static final Set<String> EXPLOSIVE_TYPES = Set.of("minecraft:tnt", "minecraft:tnt_minecart",
                "minecraft:creeper", "minecraft:end_crystal", "minecraft:wither", "minecraft:fireball",
                "minecraft:wither_skull", "minecraft:ghast");
        // A block that primes into a PrimedTnt.
        static final Set<String> EXPLOSIVE_BLOCKS = Set.of("minecraft:tnt");
        // The items use_item would make one of them with.
        static final Set<String> EXPLOSIVE_ITEMS = Set.of("minecraft:tnt", "minecraft:tnt_minecart",
                "minecraft:end_crystal", "minecraft:creeper_spawn_egg", "minecraft:ghast_spawn_egg",
                "minecraft:wither_spawn_egg", "minecraft:fire_charge");
        // The shortest fuse a TNT may be made with: PrimedTnt.tick takes one
        // off and explodes at 0 or less (javap 26.4, 66-100), and the guard
        // takes 10 or less, so a fuse under 12 is either discarded unburned
        // or, made where no guard runs before the level ticks, a detonation.
        static final int SHORTEST_FUSE = 12;

        // The spike check's finding 4: a TNT's or a TNT cart's fuse as its
        // compound gives it (PrimedTnt.readAdditionalSaveData reads "fuse"
        // as a short, 80 where absent; MinecartTNT's is an int, -1 unlit),
        // refused under SHORTEST_FUSE.
        static void fuseOf(String type, CompoundTag tag, String what) {
            if (!type.equals("minecraft:tnt") && !type.equals("minecraft:tnt_minecart")) {
                return;
            }
            Tag fuse = tag.get("fuse");
            if (fuse == null) {
                return;
            }
            if (!(fuse instanceof NumericTag number)) {
                throw new IllegalArgumentException(what + ": a " + type + "'s fuse is " + fuse + ", not a number");
            }
            long value = number.longValue();
            boolean lit = type.equals("minecraft:tnt") || value >= 0;
            if (lit && value < SHORTEST_FUSE) {
                throw new IllegalArgumentException(what + ": a " + type + " with fuse " + value + ", under "
                        + SHORTEST_FUSE + ": it would burn out before the fuse guard could take it");
            }
        }

        // What explodes in an entity's compound and its passengers.
        static void explosiveEntities(CompoundTag tag, List<String> found, String what) {
            // An id as the game reads it (EntityType.by parses it whole), so
            // a passenger or a template entity stored bare ("creeper") is
            // caught as its whole id.
            Identifier parsed = Identifier.tryParse(tag.getStringOr("id", ""));
            String id = parsed == null ? "" : parsed.toString();
            if (EXPLOSIVE_TYPES.contains(id)) {
                found.add(id);
                fuseOf(id, tag, what);
            }
            if (tag.get("Passengers") instanceof net.minecraft.nbt.ListTag riders) {
                for (Tag rider : riders) {
                    if (rider instanceof CompoundTag compound) {
                        explosiveEntities(compound, found, what);
                    }
                }
            }
        }

        // The spike check's finding 3: a template holding TNT, or an entity that
        // explodes, is refused unless the plan is explosive. The blocks by
        // StructureTemplate.filterBlocks over the palette a placement takes,
        // the only one a bench structure has (javap 26.4; NbtUtils
        // .writeBlockState writes "id" in 26.4, and the saved palette's keys
        // move with the state codec, a
        // bare id or {id, properties} in 26.4, so the template is asked
        // rather than its NBT), the entities off what StructureTemplate.save
        // writes under "entities", each entry's nbt with its id; and an
        // explosive one's lit TNT held to SHORTEST_FUSE.
        void checkTemplate(StructureTemplate template) {
            List<String> found = new ArrayList<>();
            for (String id : EXPLOSIVE_BLOCKS) {
                Block block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(id));
                int cells = template.filterBlocks(BlockPos.ZERO, new StructurePlaceSettings(), block).size();
                if (cells > 0) {
                    found.add(id + " (" + cells + " cells)");
                }
            }
            CompoundTag saved = template.save(new CompoundTag());
            if (saved.get("entities") instanceof net.minecraft.nbt.ListTag entities) {
                for (Tag entity : entities) {
                    if (entity instanceof CompoundTag info && info.get("nbt") instanceof CompoundTag nbt) {
                        explosiveEntities(nbt, found, "structure");
                    }
                }
            }
            if (!found.isEmpty() && !explosive) {
                throw new IllegalArgumentException("structure holds " + new TreeSet<>(found)
                        + ": only under \"explosive\": true");
            }
        }

        // The spike check's findings 2 and 3: a step that reads entities by key or
        // filter, or makes them, is held to "entities": true -- with S2's
        // three (a still naming entities, and a holds condition or a record
        // naming a keyed entity), the list scenario.ENTITY_OPS mirrors,
        // which tests/test_bench_driver.py holds equal to this switch. Without it the
        // placed entities are never keyed (so a placed: key or a where.key
        // matches nothing, and reads as gone or 0), and the end sweep never
        // runs (so what spawn, use_item, a player or a raid made stays in the
        // batch's level). The op that needs it, or null.
        static String needsEntities(JsonObject step, String op) {
            switch (op) {
                case "count", "discard", "hurt", "ride", "spawn", "use_item", "player", "raid" -> {
                    return "op " + op;
                }
                case "sample" -> {
                    return step.has("entity") ? "an entity sample" : null;
                }
                case "snapshot" -> {
                    return step.has("entities") ? "a snapshot of entities" : null;
                }
                case "wait_until" -> {
                    // S2 (D4): a holds condition naming a keyed entity.
                    return step.has("entities") ? "an entities condition"
                            : step.has("entity") ? "an entity's items" : null;
                }
                case "record" -> {
                    // S2 (D4): a record of a keyed entity's items.
                    return step.has("entity") ? "an entity's items" : null;
                }
                case "still" -> {
                    // S2 (D5): a still that also asks entities to rest.
                    return step.has("entities") ? "a still over entities" : null;
                }
                case "watch" -> {
                    for (String side : new String[] {"first", "then"}) {
                        JsonElement asked = step.get(side);
                        if (asked != null && asked.isJsonObject() && asked.getAsJsonObject().has("entities")) {
                            return "an entities condition";
                        }
                    }
                    return null;
                }
                default -> {
                    return null;
                }
            }
        }

        // A wait's "window": "step" or "stimulus", where it names one.
        static void window(JsonObject step) {
            if (step.has("window")) {
                String from = string(step, "window");
                if (!from.equals("step") && !from.equals("stimulus")) {
                    throw new IllegalArgumentException("window is " + from + ", not step or stimulus");
                }
            }
        }

        // A cell inside the copy's box grown by the plan's reach.
        int[] reachable(JsonElement at, String what) {
            int[] cell = cell(at, what);
            int down = Math.min(reach, 4);
            if (cell[0] < -margin - reach || cell[0] >= sizeX - margin + reach
                    || cell[1] < -margin - down || cell[1] >= sizeY - margin + reach
                    || cell[2] < -margin - reach || cell[2] >= sizeZ - margin + reach) {
                throw new IllegalArgumentException(what + " " + at + " is outside the structure's box and its reach of "
                        + reach);
            }
            return cell;
        }

        // A box a new step names, [x0, y0, z0, x1, y1, z1] layout-relative,
        // inside the reach and no corner past the other.
        int[] reachBox(JsonElement element, String what) {
            if (element == null || !element.isJsonArray() || element.getAsJsonArray().size() != 6) {
                throw new IllegalArgumentException(what + " is " + element + ", not six integers");
            }
            JsonArray array = element.getAsJsonArray();
            JsonArray low = new JsonArray();
            JsonArray high = new JsonArray();
            for (int i = 0; i < 3; i++) {
                low.add(array.get(i));
                high.add(array.get(i + 3));
            }
            int[] from = reachable(low, what);
            int[] to = reachable(high, what);
            for (int axis = 0; axis < 3; axis++) {
                if (from[axis] > to[axis]) {
                    throw new IllegalArgumentException(what + " " + element + " runs backward along "
                            + "xyz".charAt(axis));
                }
            }
            return new int[] {from[0], from[1], from[2], to[0], to[1], to[2]};
        }

        // An entity type as a filter names it: an id, "#<tag>",
        // "category:<name>" or "*".
        static void entityType(String type) {
            if (type.equals("*")) {
                return;
            }
            if (type.startsWith("category:")) {
                String name = type.substring("category:".length());
                for (MobCategory category : MobCategory.values()) {
                    if (category.getName().equals(name)) {
                        return;
                    }
                }
                throw new IllegalArgumentException("type " + type + ": no such mob category");
            }
            String id = type.startsWith("#") ? type.substring(1) : type;
            Identifier parsed = Identifier.tryParse(id);
            if (parsed == null || !parsed.toString().equals(id)) {
                throw new IllegalArgumentException("type " + type + ": not a whole id");
            }
            if (!type.startsWith("#") && !BuiltInRegistries.ENTITY_TYPE.containsKey(parsed)) {
                throw new IllegalArgumentException("type " + type + ": the game has no such entity type");
            }
            // The spike check's finding 2: a tag the entity-type registry does not
            // hold matches nothing, so it would count 0 forever. Asked of
            // the registry's bound tags (HolderGetter.get(TagKey), javap
            // 26.4), which the server binds as it loads its data packs,
            // before any test is read.
            if (type.startsWith("#") && BuiltInRegistries.ENTITY_TYPE
                    .get(TagKey.create(Registries.ENTITY_TYPE, parsed)).isEmpty()) {
                throw new IllegalArgumentException("type " + type + ": the game has no entity type tag " + id);
            }
        }

        // An entity filter: {type, in, where}, and as a condition one of
        // count, at_least, at_most besides.
        void filter(JsonObject filter, boolean condition) {
            entityType(string(filter, "type"));
            reachBox(filter.get("in"), "in");
            if (filter.has("where")) {
                JsonObject where = object(filter.get("where"), "where");
                for (Map.Entry<String, JsonElement> entry : where.entrySet()) {
                    switch (entry.getKey()) {
                        case "key" -> string(where, "key");
                        case "resting", "baby" -> flag(where, entry.getKey());
                        case "nbt" -> {
                            for (Map.Entry<String, JsonElement> path : object(entry.getValue(), "nbt").entrySet()) {
                                predicate(path.getKey(), path.getValue());
                            }
                        }
                        default -> throw new IllegalArgumentException("where: no such test " + entry.getKey());
                    }
                }
            }
            if (condition) {
                if (filter.has("count")) {
                    integer(filter.get("count"), "count", 0, 1000000);
                    if (filter.has("at_least") || filter.has("at_most")) {
                        throw new IllegalArgumentException("an entities condition asks count, or at_least and at_most");
                    }
                } else {
                    if (!filter.has("at_least") && !filter.has("at_most")) {
                        throw new IllegalArgumentException("an entities condition asks count, at_least or at_most");
                    }
                    if (filter.has("at_least")) {
                        integer(filter.get("at_least"), "at_least", 0, 1000000);
                    }
                    if (filter.has("at_most")) {
                        integer(filter.get("at_most"), "at_most", 0, 1000000);
                    }
                }
            }
        }

        // An nbt test: a value, {present}, or {at_least, at_most}.
        static void predicate(String path, JsonElement want) {
            if (path.isEmpty()) {
                throw new IllegalArgumentException("nbt: an empty path");
            }
            if (want.isJsonPrimitive()) {
                return;
            }
            JsonObject test = object(want, "nbt " + path);
            if (test.isEmpty()) {
                throw new IllegalArgumentException("nbt " + path + ": asks nothing");
            }
            for (Map.Entry<String, JsonElement> entry : test.entrySet()) {
                switch (entry.getKey()) {
                    case "present" -> flag(test, "present");
                    case "at_least", "at_most" -> {
                        if (!entry.getValue().isJsonPrimitive() || !entry.getValue().getAsJsonPrimitive().isNumber()) {
                            throw new IllegalArgumentException("nbt " + path + ": " + entry.getKey() + " is "
                                    + entry.getValue() + ", not a number");
                        }
                    }
                    default -> throw new IllegalArgumentException("nbt " + path + ": no such test " + entry.getKey());
                }
            }
        }

        // A memory the live brain is asked of, by id: one
        // BuiltInRegistries.MEMORY_MODULE_TYPE holds -- a defaulted registry,
        // so an id it lacks is refused, never read as its default.
        static MemoryModuleType<?> memory(String id) {
            Identifier parsed = Identifier.tryParse(id);
            if (parsed == null || !BuiltInRegistries.MEMORY_MODULE_TYPE.containsKey(parsed)) {
                throw new IllegalArgumentException("brain: the game has no memory " + id);
            }
            return BuiltInRegistries.MEMORY_MODULE_TYPE.getValue(parsed);
        }

        static List<MemoryModuleType<?>> memories(JsonObject json) {
            List<MemoryModuleType<?>> memories = new ArrayList<>();
            if (json.has("brain")) {
                for (JsonElement id : list(json, "brain")) {
                    memories.add(memory(id.getAsString()));
                }
            }
            return memories;
        }

        // A snapshot's entities: true, or {nbt: [paths], brain: [ids]}.
        static void snapshotEntities(JsonElement element) {
            if (element.isJsonPrimitive() && element.getAsJsonPrimitive().isBoolean()) {
                return;
            }
            JsonObject asked = object(element, "entities");
            for (String key : asked.keySet()) {
                if (!key.equals("nbt") && !key.equals("brain")) {
                    throw new IllegalArgumentException("snapshot entities: asks nbt and brain, not " + key);
                }
            }
            if (asked.has("nbt")) {
                for (JsonElement path : list(asked, "nbt")) {
                    if (!path.isJsonPrimitive() || path.getAsString().isEmpty()) {
                        throw new IllegalArgumentException("snapshot entities: an nbt path is " + path);
                    }
                }
            }
            memories(asked);
        }

        // The extra reads a record step may name, at most one; a record step
        // naming none is read as before. Each has a self-test and a twin in
        // the bench's family. The spike's "poi" and "spawning" reads had
        // neither, and H1 cut them. S2 (D10) adds "fluid": the fluid at a
        // cell, its id, amount and whether it is a source.
        static final List<String> EXTRA_READS = List.of("player", "raid", "mobs", "biome", "fluid");

        // S2 (D4): {label, entity: key}, a record of what a keyed entity
        // holds, in place of a cell; nothing else.
        static void checkEntityRecord(JsonObject step) {
            for (String key : step.keySet()) {
                if (!key.equals("op") && !key.equals("label") && !key.equals("entity")) {
                    throw new IllegalArgumentException("record entity: names no " + key);
                }
            }
            string(step, "entity");
        }

        // S2 (D5): a still's entities, one to 64 entity types as a filter
        // names them (an id, "#<tag>", "category:<name>" or "*").
        static void stillEntityTypes(JsonObject step) {
            JsonArray types = list(step, "entities");
            if (types.isEmpty() || types.size() > 64) {
                throw new IllegalArgumentException("still: " + types.size() + " entity types, not 1 to 64");
            }
            for (JsonElement type : types) {
                if (!type.isJsonPrimitive() || !type.getAsJsonPrimitive().isString()) {
                    throw new IllegalArgumentException("still: an entity type is " + type + ", not a string");
                }
                entityType(type.getAsString());
            }
        }

        static boolean extraRecord(JsonObject step) {
            for (String read : EXTRA_READS) {
                if (step.has(read)) {
                    return true;
                }
            }
            return false;
        }

        void checkExtraRecord(JsonObject step) {
            String read = null;
            for (String key : step.keySet()) {
                if (EXTRA_READS.contains(key)) {
                    if (read != null) {
                        throw new IllegalArgumentException("record: reads " + read + " or " + key + ", not both");
                    }
                    read = key;
                } else if (!key.equals("op") && !key.equals("name") && !key.equals("label") && !key.equals("at")) {
                    throw new IllegalArgumentException("record " + read + ": names no " + key);
                }
            }
            string(step, "name");
            if (read.equals("mobs")) {
                category(string(step, "mobs"));
            } else if (!flag(step, read)) {
                throw new IllegalArgumentException("record: " + read + " is false, which reads nothing");
            }
            if (read.equals("player")) {
                if (step.has("at")) {
                    throw new IllegalArgumentException("record player: names no cell");
                }
            } else {
                reachable(step.get("at"), "at");
            }
        }

        // D6: {name, type, at, nbt, count, finalize, free_will, rebase:
        // {time: [paths], pos: [paths]}}. A name is a step's once.
        final Set<String> spawnNames = new java.util.HashSet<>();

        void checkSpawn(JsonObject step) {
            String name = string(step, "name");
            if (name.isEmpty() || name.contains(":") || !spawnNames.add(name)) {
                throw new IllegalArgumentException("spawn \"" + name + "\": empty, holding a colon, or named twice");
            }
            String type = string(step, "type");
            Identifier id = Identifier.tryParse(type);
            // A whole id, as entityType() asks of a filter: a bare one
            // ("creeper") parses and is in the registry, and would miss
            // EXPLOSIVE_TYPES, which holds whole ids.
            if (id == null || !id.toString().equals(type)) {
                throw new IllegalArgumentException("spawn: type " + type + ": not a whole id");
            }
            if (!BuiltInRegistries.ENTITY_TYPE.containsKey(id)) {
                throw new IllegalArgumentException("spawn: the game has no entity type " + type);
            }
            if (type.equals("minecraft:player")) {
                throw new IllegalArgumentException("spawn: a player is stood by the player step");
            }
            reachable(step.get("at"), "at");
            CompoundTag tag = new CompoundTag();
            if (step.has("nbt")) {
                try {
                    tag = TagParser.parseCompoundFully(string(step, "nbt"));
                } catch (com.mojang.brigadier.exceptions.CommandSyntaxException error) {
                    throw new IllegalArgumentException("spawn: nbt: " + error.getMessage());
                }
            }
            // The spike check's findings 3 and 4: what explodes only under
            // "explosive": true, and no TNT lit shorter than the guard reads.
            tag.putString("id", type);
            List<String> explosives = new ArrayList<>();
            explosiveEntities(tag, explosives, "spawn " + name);
            if (!explosives.isEmpty() && !explosive) {
                throw new IllegalArgumentException("spawn " + name + ": " + new TreeSet<>(explosives)
                        + " only under \"explosive\": true");
            }
            integer(step, "count", 1, 64, 1);
            if (step.has("finalize")) {
                flag(step, "finalize");
            }
            if (step.has("free_will")) {
                flag(step, "free_will");
            }
            if (step.has("rebase")) {
                JsonObject rebase = object(step.get("rebase"), "rebase");
                for (Map.Entry<String, JsonElement> entry : rebase.entrySet()) {
                    if (!entry.getKey().equals("time") && !entry.getKey().equals("pos")) {
                        throw new IllegalArgumentException("rebase: takes time and pos, not " + entry.getKey());
                    }
                    for (JsonElement path : list(rebase, entry.getKey())) {
                        if (!path.isJsonPrimitive() || path.getAsString().isEmpty()) {
                            throw new IllegalArgumentException("rebase " + entry.getKey() + ": a path is " + path);
                        }
                    }
                }
            }
        }

        static Holder<MobEffect> effect(String id) {
            Identifier parsed = Identifier.tryParse(id);
            Optional<Holder.Reference<MobEffect>> holder = parsed == null ? Optional.empty()
                    : BuiltInRegistries.MOB_EFFECT.get(parsed);
            if (holder.isEmpty()) {
                throw new IllegalArgumentException("effect: the game has no effect " + id);
            }
            return holder.get();
        }

        // An entity sampler: {name, entity: key, ticks, every: 1, brain:
        // [ids], flags: ["panic", "sleeping"]}.
        static void checkEntitySample(JsonObject step) {
            string(step, "entity");
            integer(step, "every", 1, MAX_TICKS, 1);
            integer(step.get("ticks"), "ticks", 1, MAX_TICKS);
            memories(step);
            if (step.has("flags")) {
                for (JsonElement flag : list(step, "flags")) {
                    String name = flag.getAsString();
                    if (!name.equals("panic") && !name.equals("sleeping")) {
                        throw new IllegalArgumentException("sample: no such flag " + name);
                    }
                }
            }
            if (step.has("cells")) {
                throw new IllegalArgumentException("sample: an entity sampler names no cells");
            }
        }

        // A condition names a cell inside the box and asks something of it
        // -- its state, its block, what its container holds -- or names a
        // box inside it and asks what lies loose there; never both. A watch
        // asks a cell's state alone.
        void condition(JsonObject condition, boolean stateOnly) {
            // H1: an entities condition (D3) or a clock condition (D15)
            // names nothing else.
            if (condition.has("entities") || condition.has("clock")) {
                for (String key : condition.keySet()) {
                    if (!key.equals("entities") && !key.equals("clock") && !key.equals("op")
                            && !key.equals("timeout") && !key.equals("label") && !key.equals("window")) {
                        throw new IllegalArgumentException("an entities or clock condition names nothing else, not "
                                + key);
                    }
                }
                if (condition.has("entities") == condition.has("clock")) {
                    throw new IllegalArgumentException("a condition asks entities or the clock, not both");
                }
                if (condition.has("entities")) {
                    filter(object(condition.get("entities"), "entities"), true);
                } else {
                    // A clock condition needs the plan field, refused by name
                    // before placement (1.1): its turns and stamps run under
                    // it alone.
                    if (!planClock) {
                        throw new IllegalArgumentException("a clock condition: only under \"clock\": true");
                    }
                    clockCondition(object(condition.get("clock"), "clock"));
                }
                return;
            }
            // S2 (D4): a holds condition naming a keyed entity in place of a
            // cell, and nothing else.
            if (condition.has("entity")) {
                if (stateOnly) {
                    throw new IllegalArgumentException("a watch asks a cell's state, not what an entity holds");
                }
                for (String key : condition.keySet()) {
                    if (!Set.of("entity", "holds", "op", "timeout", "label", "window").contains(key)) {
                        throw new IllegalArgumentException("a condition naming an entity asks holds alone, not "
                                + key);
                    }
                }
                string(condition, "entity");
                if (!condition.has("holds")) {
                    throw new IllegalArgumentException("a condition naming the entity " + condition.get("entity")
                            + " asks nothing: it asks holds");
                }
                asked(condition.get("holds"), "holds");
                return;
            }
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
            // H1 (D4's ranges): at_least and at_most where no
            // count is named; a count is read as before.
            if (!asked.has("count") && (asked.has("at_least") || asked.has("at_most"))) {
                if (asked.has("at_least")) {
                    integer(asked.get("at_least"), what + " at_least", 0, 100000);
                }
                if (asked.has("at_most")) {
                    integer(asked.get("at_most"), what + " at_most", 0, 100000);
                }
                return;
            }
            integer(asked.get("count"), what + " count", 0, 100000);
        }

        // D15: {"at_least": T}, the overworld's default clock.
        static void clockCondition(JsonObject clock) {
            for (String key : clock.keySet()) {
                if (!key.equals("at_least")) {
                    throw new IllegalArgumentException("clock: asks at_least, not " + key);
                }
            }
            JsonElement at = clock.get("at_least");
            if (at == null || !at.isJsonPrimitive() || !at.getAsJsonPrimitive().isNumber()
                    || at.getAsDouble() != Math.rint(at.getAsDouble()) || at.getAsDouble() < 0) {
                throw new IllegalArgumentException("clock: at_least is " + at + ", not a whole number");
            }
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
                // S2 (D15): an input planned "clock" is placed only in its
                // turn (myTurn notes the wait in awaited), so its tick 0 is
                // the tick its step-0 time sets the clock at.
                if (planClock && !myTurn(tick)) {
                    return;
                }
                waiting.removeIf(chunk -> ready(level, chunk));
                // Under "clock" the await's bound counts from the turn, not
                // from the execution's start, and the whole wait is kept
                // beside it.
                double seconds = planClock ? turnSeconds() : seconds();
                awaited.addProperty("ticks", tick);
                awaited.addProperty("seconds", seconds);
                if (planClock) {
                    awaited.addProperty("start_seconds", seconds());
                }
                if (waiting.isEmpty()) {
                    place();
                    placed = true;
                    placedTime = level.getGameTime();
                    advance(0);
                    // What placement and step 0 lit is guarded before the
                    // level's next tick.
                    if (explosive) {
                        fuseGuard(true);
                    }
                    // S2 (D15): tick 0's events stamped in tick 0, so a
                    // step-0 time reads the clock it set, not the next
                    // tick's.
                    if (planClock) {
                        stampClock();
                    }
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
            if (explosive) {
                fuseGuard(false);
            }
            // S2 (D8): every keyed entity that has left its copy's claim
            // since the level last ticked, taken out before a step reads.
            if (planEntities) {
                escapes(now);
            }
            endPulses(now);
            Growth.due(level, growths, now);
            sampleDue(now);
            advance(now);
            // PrimedTnt.tick takes a fuse down by one and explodes at 0 or
            // less (javap 26.4), so a TNT this call's steps made with
            // fuse 1 would explode in the level's next tick, before the scan
            // at the top of the next call. A second pass after the steps,
            // over every execution's TNT, skipping the once-a-tick stamp.
            if (explosive) {
                fuseGuard(true);
            }
            stampClock();
        }

        // Under "clock": true, every event not yet stamped gains a "detail"
        // with the overworld clock (Level.getOverworldClockTime, the clock
        // every environment sets, in any dimension) and the game
        // time; called at the end of every call and before the result is
        // composed. Nothing at all without the plan field.
        @Override
        void stampClock() {
            if (!planClock) {
                return;
            }
            for (Copy copy : copies) {
                for (int i = copy.stamped; i < copy.events.size(); i++) {
                    JsonObject event = copy.events.get(i).getAsJsonObject();
                    JsonObject detail = event.has("detail") && event.get("detail").isJsonObject()
                            ? event.getAsJsonObject("detail") : new JsonObject();
                    detail.addProperty("clock", level.getOverworldClockTime());
                    detail.addProperty("game_time", level.getGameTime());
                    event.add("detail", detail);
                }
                copy.stamped = copy.events.size();
            }
        }

        // S2 (D15), the clock's turns. A vendoring run's repeats of a case
        // start in one batch, and a later execution's step-0 time would
        // rewind the day under the earlier ones, so the executions of an
        // input planned "clock" run one at a time. TURNS holds, for each
        // input id, the runs of it not yet finished, each added by readPlan
        // under "clock" only; TURN_HELD the run that has taken the turn. An
        // execution takes it where nobody holds it and its run is the
        // lowest unfinished one -- no count of runs is assumed, and nothing
        // waits on a run that was never made -- and keeps it until it ends,
        // so a lower run that joins late never runs beside it. Every
        // execution runs on the server thread.
        static final Map<String, TreeSet<Integer>> TURNS = new HashMap<>();
        static final Map<String, Integer> TURN_HELD = new HashMap<>();
        // When this execution took the turn, System.nanoTime; 0 before.
        long turnNanos;

        // Whether the execution holds its input's turn, taking it if it is
        // free and this run is the lowest unfinished one. awaited's
        // "turn_waited" is the tick of the latest call that waited, and once
        // held the tick it was taken at.
        boolean myTurn(long tick) {
            if (turnNanos == 0) {
                TreeSet<Integer> runs = TURNS.get(input.id);
                if (TURN_HELD.containsKey(input.id) || runs == null || runs.isEmpty() || runs.first() != run) {
                    awaited.addProperty("turn_waited", tick);
                    return false;
                }
                TURN_HELD.put(input.id, run);
                turnNanos = System.nanoTime();
                awaited.addProperty("turn_waited", tick);
            }
            return true;
        }

        // Seconds since the execution took its turn.
        double turnSeconds() {
            return Math.round((System.nanoTime() - turnNanos) / 1e6) / 1e3;
        }

        // The clock's turn handed on as the execution ends, whatever ended
        // it (finish() calls this in a finally): its run out of TURNS, the
        // id's entry with it once empty, and the turn let go if it held it.
        @Override
        void handOn() {
            if (!planClock) {
                return;
            }
            TreeSet<Integer> runs = TURNS.get(input.id);
            if (runs != null) {
                runs.remove(run);
                if (runs.isEmpty()) {
                    TURNS.remove(input.id);
                }
            }
            Integer held = TURN_HELD.get(input.id);
            if (held != null && held == run) {
                TURN_HELD.remove(input.id);
            }
        }

        static BlockState blockState(String text) {
            try {
                return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK, text, false).blockState();
            } catch (com.mojang.brigadier.exceptions.CommandSyntaxException error) {
                throw new IllegalArgumentException("state " + text + ": " + error.getMessage());
            }
        }

        // D10: one state written at a cell with Block.UPDATE_ALL, as protocol
        // 1's place_abs writes it; the state before and after in the event.
        // A stimulus.
        void placeBlock(JsonObject step, long now) {
            BlockState state = blockState(step.get("state").getAsString());
            for (Copy copy : copies) {
                BlockPos at = copy.world(step.get("at"));
                JsonObject event = event(now, "place");
                label(event, step);
                event.add("at", step.get("at"));
                event.addProperty("was", text(level.getBlockState(at)));
                event.addProperty("set", level.setBlock(at, state, Block.UPDATE_ALL));
                event.addProperty("state", text(level.getBlockState(at)));
                copy.events.add(event);
                copy.lastStimulus = now;
            }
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
                if (planEntities) {
                    copy.bindPlaced();
                }
                // Under "explosive" only: a primed TNT placed with fuse 10 or
                // less is a fault (checkTemplate refuses one under 12 before
                // this; this is the belt to its braces). The guard's pass at
                // the end of this call takes it.
                if (explosive) {
                    for (PrimedTnt tnt : level.getEntitiesOfClass(PrimedTnt.class, AABB.of(copy.box),
                            Entity::isAlive)) {
                        if (tnt.getFuse() <= 10) {
                            fault("copy " + copy.label + ": a primed TNT placed at " + copy.cellOf(tnt)
                                    + " with fuse " + tnt.getFuse());
                        }
                    }
                }
            }
            if (explosive) {
                EXPLOSIVE.computeIfAbsent(level, key -> new ArrayList<>()).add(this);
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
                        JsonObject snapshot = copy.snapshot(now);
                        if (step.has("entities")) {
                            snapshot.add("entities", entityList(copy, step.get("entities"), name));
                        }
                        copy.snapshots.add(name, snapshot);
                    }
                }
                case "wake" -> {
                    return wake(step, now);
                }
                case "record" -> {
                    if (extraRecord(step)) {
                        recordExtra(step, now);
                    } else {
                        record(step, now);
                    }
                }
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
                case "sample" -> {
                    if (step.has("entity")) {
                        entitySample(step, now);
                    } else {
                        sample(step, now);
                    }
                }
                case "random_tick" -> randomTick(step, now);
                case "count" -> count(step, now);
                case "discard" -> discard(step, now);
                case "spawn" -> spawn(step, now);
                case "player" -> player(step, now);
                case "hurt" -> hurt(step, now);
                case "use_item" -> useItem(step, now);
                case "ride" -> ride(step, now);
                case "effect" -> effect(step, now);
                case "raid" -> raid(step, now);
                case "place" -> placeBlock(step, now);
                case "biome" -> fillBiome(step, now);
                case "structure" -> addStructure(step, now);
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
            int settle = integer(step, "settle", 0, MAX_TICKS, 20);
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
            if (step.has("entity")) {
                recordEntity(step, now);
                return;
            }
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
        //
        // H1 (D16, the spike check's finding 1): an entities or clock condition,
        // or any step naming "window": "step", counts its window from the
        // step itself (now), not from the last stimulus; "window":
        // "stimulus" keeps the old origin for those. Snapshot, count, record
        // and sample are no stimuli, so after a long wait a window counted
        // from the last stimulus is past before the step is read, and the
        // wait returns satisfied null at once. Such a step's event adds
        // "window_from", "timeout" and "expires" (the last tick the
        // condition is asked); a step with neither keeps its old event.
        static boolean windowFromStep(JsonObject step, boolean special) {
            if (step.has("window")) {
                return step.get("window").getAsString().equals("step");
            }
            return special;
        }

        static void windowDetail(JsonObject event, JsonObject step, boolean fromStep, long origin, int timeout) {
            if (!fromStep && !step.has("window")) {
                return;
            }
            event.addProperty("window_from", fromStep ? "step" : "stimulus");
            event.addProperty("timeout", timeout);
            event.addProperty("expires", origin + timeout);
        }

        Hold waitUntil(JsonObject step, long now) {
            if (step.has("entity")) {
                return waitUntilEntity(step, now);
            }
            int timeout = step.get("timeout").getAsInt();
            boolean box = step.has("from");
            // H1: an entities (D3) or clock (D15) condition.
            boolean special = step.has("entities") || step.has("clock");
            boolean fromStep = windowFromStep(step, special);
            int count = copies.size();
            BlockPos[] cells = new BlockPos[count];
            AABB[] boxes = new AABB[count];
            long[] since = new long[count];
            // The tick each copy's window counts from: the step, or its last
            // stimulus.
            long[] origin = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                since[i] = copy.lastStimulus;
                origin[i] = fromStep ? now : since[i];
                JsonObject event = event(now, "wait_until");
                label(event, step);
                if (special) {
                    event.addProperty("asks", step.has("entities") ? "entities" : "clock");
                } else if (box) {
                    boxes[i] = copy.box(step);
                    event.add("from", step.get("from"));
                    event.add("to", step.get("to"));
                } else {
                    cells[i] = copy.world(step.get("at"));
                    event.add("at", step.get("at"));
                }
                event.addProperty("since", since[i]);
                windowDetail(event, step, fromStep, origin[i], timeout);
                if (special && step.has("entities")) {
                    unboundKeys(copy, step.getAsJsonObject("entities"), event, "wait_until");
                }
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    boolean held = special ? specialHolds(copies.get(i), step) : holdsAt(cells[i], boxes[i], step);
                    if (held || tick >= origin[i] + timeout) {
                        done[i] = true;
                        events[i].add("satisfied", held ? new JsonPrimitive(tick) : JsonNull.INSTANCE);
                        if (special) {
                            specialObserve(copies.get(i), step, events[i]);
                        } else {
                            observe(cells[i], boxes[i], step, events[i]);
                        }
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
            boolean fromStep = windowFromStep(step, special(first) || special(then));
            int count = copies.size();
            BlockPos[] firstAt = new BlockPos[count];
            BlockPos[] thenAt = new BlockPos[count];
            long[] since = new long[count];
            long[] origin = new long[count];
            long[] seenFirst = new long[count];
            long[] seenThen = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            Arrays.fill(seenFirst, -1);
            Arrays.fill(seenThen, -1);
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                firstAt[i] = special(first) ? null : copy.world(first.get("at"));
                thenAt[i] = special(then) ? null : copy.world(then.get("at"));
                since[i] = copy.lastStimulus;
                origin[i] = fromStep ? now : since[i];
                JsonObject event = event(now, "watch");
                label(event, step);
                event.addProperty("since", since[i]);
                windowDetail(event, step, fromStep, origin[i], timeout);
                for (JsonObject asked : new JsonObject[] {first, then}) {
                    if (asked.has("entities")) {
                        unboundKeys(copy, asked.getAsJsonObject("entities"), event, "watch");
                    }
                }
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    if (seenFirst[i] < 0 && (firstAt[i] == null ? specialHolds(copies.get(i), first)
                            : holds(level.getBlockState(firstAt[i]), first))) {
                        seenFirst[i] = tick;
                    }
                    if (seenThen[i] < 0 && (thenAt[i] == null ? specialHolds(copies.get(i), then)
                            : holds(level.getBlockState(thenAt[i]), then))) {
                        seenThen[i] = tick;
                    }
                    if (seenFirst[i] >= 0 && seenThen[i] >= 0 || tick >= origin[i] + timeout) {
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
            if (step.has("entities")) {
                return stillEntities(step, now);
            }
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

        // ---- S2 (D4, D5): what a keyed entity holds, and a still that also
        // asks entities to rest. Each is reached only from a step naming
        // "entity" or "entities", which needsEntities holds to
        // "entities": true.

        // What a keyed entity that is a Container holds -- a chest or hopper
        // cart (AbstractMinecartContainer), a chest boat: ContainerEntity
        // extends Container (javap 26.4) -- summed by id over its slots as
        // Contents.items sums a block container's; null where it is no
        // Container.
        static TreeMap<String, Integer> entityItems(Entity entity) {
            if (!(entity instanceof Container container)) {
                return null;
            }
            TreeMap<String, Integer> totals = new TreeMap<>();
            for (int slot = 0; slot < container.getContainerSize(); slot++) {
                ItemStack stack = container.getItem(slot);
                if (!stack.isEmpty()) {
                    totals.merge(Contents.id(stack), stack.getCount(), Integer::sum);
                }
            }
            return totals;
        }

        // The items of the container a key names in a copy, or null where
        // the key is bound to no live Container: a key never bound, an
        // entity gone, or one that holds no items. That is the copy's
        // finding, read as "found": null, never a fault: a spawn refused in
        // one copy, or a cart broken, leaves its key so.
        TreeMap<String, Integer> keyedItems(Copy copy, String key) {
            Entity entity = copy.entity(key);
            return entity == null ? null : entityItems(entity);
        }

        // What a record or a wait_until of a keyed entity writes: "found",
        // the entity's type where the key is bound to a live Container and
        // null otherwise, and "items" where it is.
        void observeEntity(Copy copy, String key, JsonObject event) {
            Entity entity = copy.entity(key);
            TreeMap<String, Integer> items = entity == null ? null : entityItems(entity);
            event.add("found", items == null ? JsonNull.INSTANCE
                    : new JsonPrimitive(EntityType.getKey(entity.getType()).toString()));
            if (items != null) {
                event.add("items", Contents.json(items));
            }
        }

        // D4: record {label, entity: key}, in place of record {label, at}.
        void recordEntity(JsonObject step, long now) {
            String key = step.get("entity").getAsString();
            for (Copy copy : copies) {
                JsonObject event = event(now, "record");
                label(event, step);
                event.addProperty("entity", key);
                observeEntity(copy, key, event);
                copy.events.add(event);
            }
        }

        // D4: wait_until {label, entity: key, holds, timeout, window}, held
        // as a holds condition at a cell is (waitUntil), its window counted
        // from the last stimulus unless "window": "step" says otherwise; the
        // event names the key where a cell's names its "at".
        Hold waitUntilEntity(JsonObject step, long now) {
            int timeout = step.get("timeout").getAsInt();
            String key = step.get("entity").getAsString();
            JsonObject holds = step.getAsJsonObject("holds");
            boolean fromStep = windowFromStep(step, false);
            int count = copies.size();
            long[] origin = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                long since = copy.lastStimulus;
                origin[i] = fromStep ? now : since;
                JsonObject event = event(now, "wait_until");
                label(event, step);
                event.addProperty("entity", key);
                event.addProperty("since", since);
                windowDetail(event, step, fromStep, origin[i], timeout);
                copy.events.add(event);
                events[i] = event;
            }
            Hold check = tick -> {
                boolean all = true;
                for (int i = 0; i < count; i++) {
                    if (done[i]) {
                        continue;
                    }
                    TreeMap<String, Integer> items = keyedItems(copies.get(i), key);
                    boolean held = items != null && Contents.matches(items, holds);
                    if (held || tick >= origin[i] + timeout) {
                        done[i] = true;
                        events[i].add("satisfied", held ? new JsonPrimitive(tick) : JsonNull.INSTANCE);
                        observeEntity(copies.get(i), key, events[i]);
                    } else {
                        all = false;
                    }
                }
                return all;
            };
            return check.done(now) ? null : check;
        }

        // D5: still {timeout, entities: [types]}, still as a plain still is
        // (moving pistons, pending ticks, two readings running) and, at each
        // reading, no entity of those types in the copy's claim (its box
        // grown by the reach, as the end sweep takes it) moving: each is
        // resting (horizontal motion squared under 1e-8, D2's rule) and
        // stands within 1/1024 of a block of where the reading before found
        // it -- a cart on plain rail is under the motion threshold before it
        // is at exact zero (SPIKE), so its position is asked too. An entity
        // the reading before did not find counts as moving, so the first
        // reading, taken in the call that performs the step, is still only
        // where no such entity stands in the claim. The event adds
        // "entities_moving", the count at the last reading.
        Hold stillEntities(JsonObject step, long now) {
            int timeout = step.get("timeout").getAsInt();
            List<String> types = new ArrayList<>();
            for (JsonElement type : step.getAsJsonArray("entities")) {
                types.add(type.getAsString());
            }
            int count = copies.size();
            long[] since = new long[count];
            long[] quietAt = new long[count];
            boolean[] done = new boolean[count];
            JsonObject[] events = new JsonObject[count];
            List<Map<UUID, Vec3>> seen = new ArrayList<>();
            Arrays.fill(quietAt, -1);
            for (int i = 0; i < count; i++) {
                Copy copy = copies.get(i);
                since[i] = copy.lastStimulus;
                JsonObject event = event(now, "still");
                label(event, step);
                event.addProperty("since", since[i]);
                copy.events.add(event);
                events[i] = event;
                seen.add(new HashMap<>());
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
                    int entitiesMoving = entitiesMoving(copy, types, seen.get(i));
                    boolean quiet = moving == 0 && pending == 0 && entitiesMoving == 0;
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
                        events[i].addProperty("entities_moving", entitiesMoving);
                    } else {
                        all = false;
                    }
                }
                return all;
            };
            return check.done(now) ? null : check;
        }

        // The live entities but players of the named types in a copy's claim
        // that moved since the reading before (see stillEntities); "before"
        // is replaced by this reading's positions, by UUID.
        int entitiesMoving(Copy copy, List<String> types, Map<UUID, Vec3> before) {
            Map<UUID, Vec3> found = new HashMap<>();
            int moved = 0;
            double near = 1.0 / 1024;
            for (Entity entity : level.getEntities((Entity) null, AABB.of(copy.reachBox),
                    e -> !(e instanceof Player) && e.isAlive())) {
                boolean typed = false;
                for (String type : types) {
                    typed |= typeMatches(entity, type);
                }
                if (!typed) {
                    continue;
                }
                Vec3 pos = entity.position();
                Vec3 was = before.get(entity.getUUID());
                if (!resting(entity) || was == null || Math.abs(pos.x - was.x) > near
                        || Math.abs(pos.y - was.y) > near || Math.abs(pos.z - was.z) > near) {
                    moved++;
                }
                found.put(entity.getUUID(), pos);
            }
            before.clear();
            before.putAll(found);
            return moved;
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
                // S2 (D14): an until naming props ends the growth by them
                // too; one naming none (every committed one) is the growth
                // it was.
                if (asked != null && asked.has("props")) {
                    growths.add(new Growth(Growth.box(copy.world(step.get("from")), copy.world(step.get("to"))),
                            now + ticks, until, block, asked));
                } else {
                    growths.add(new Growth(Growth.box(copy.world(step.get("from")), copy.world(step.get("to"))),
                            now + ticks, until, block));
                }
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

        // ---- H1: entity reads (D2, D3), discard, the sweep and the fuse
        // guard (D7).

        // A level's entities in a stable order: cell (x, y, z), type, then
        // the order the level made them.
        static final Comparator<Entity> ENTITY_ORDER = Comparator
                .comparingInt((Entity e) -> e.blockPosition().getX())
                .thenComparingInt(e -> e.blockPosition().getY())
                .thenComparingInt(e -> e.blockPosition().getZ())
                .thenComparing(e -> EntityType.getKey(e.getType()).toString())
                .thenComparingInt(Entity::getId);

        static boolean special(JsonObject condition) {
            return condition.has("entities") || condition.has("clock");
        }

        // A layout-relative box of six, as full blocks of the world.
        AABB entityBox(Copy copy, JsonElement in) {
            int[] b = reachBox(in, "in");
            return AABB.encapsulatingFullBlocks(copy.origin.offset(b[0], b[1], b[2]),
                    copy.origin.offset(b[3], b[4], b[5]));
        }

        // The live entities but players a filter takes in a copy, in
        // ENTITY_ORDER: Level.getEntities over the box, then the type and
        // every "where" test.
        List<Entity> matching(Copy copy, JsonObject filter) {
            return consider(copy, filter).found;
        }

        // What a filter considered and kept (the check's finding 2): every
        // live entity but a player in the box whose type matches, those of
        // them every "where" test keeps, and each where.nbt path that no
        // considered entity had at all -- a mistyped path matches nothing,
        // which this names rather than leaving a silent 0.
        static final class Considered {
            final List<Entity> typed = new ArrayList<>();
            final List<Entity> found = new ArrayList<>();
            final TreeSet<String> missing = new TreeSet<>();
        }

        Considered consider(Copy copy, JsonObject filter) {
            String type = filter.get("type").getAsString();
            JsonObject where = filter.has("where") ? filter.getAsJsonObject("where") : null;
            Considered considered = new Considered();
            for (Entity entity : level.getEntities((Entity) null, entityBox(copy, filter.get("in")),
                    e -> !(e instanceof Player) && e.isAlive())) {
                if (typeMatches(entity, type)) {
                    considered.typed.add(entity);
                    if (whereMatches(copy, entity, where)) {
                        considered.found.add(entity);
                    }
                }
            }
            considered.typed.sort(ENTITY_ORDER);
            considered.found.sort(ENTITY_ORDER);
            if (where != null && where.has("nbt")) {
                List<CompoundTag> saves = new ArrayList<>();
                for (Entity entity : considered.typed) {
                    saves.add(saved(entity));
                }
                for (String path : where.getAsJsonObject("nbt").keySet()) {
                    boolean had = false;
                    for (CompoundTag tag : saves) {
                        if (leaf(tag, path) != null) {
                            had = true;
                            break;
                        }
                    }
                    if (!had) {
                        considered.missing.add(path);
                    }
                }
            }
            return considered;
        }

        // What an entities filter reads beside count, by_type and keys:
        // "considered", the matches before where, and "nbt_missing" where a
        // where.nbt path was had by none of them.
        void describeConsidered(Copy copy, Considered considered, JsonObject event) {
            describe(copy, considered.found, event);
            event.addProperty("considered", considered.typed.size());
            if (!considered.missing.isEmpty()) {
                event.add("nbt_missing", strings(considered.missing));
            }
        }

        // The spike check's finding 2: a where.key a copy never bound (a typo, or
        // a placed: cell other than the one the entity's blockPosition gives)
        // is a fault of the copy, named in the step's event as "unbound";
        // one bound whose entity has left reads as it did (not matched, or
        // gone). Asked once, as the step starts. True where the key is bound
        // or none is named.
        boolean unboundKeys(Copy copy, JsonObject filter, JsonObject event, String what) {
            if (!filter.has("where") || !filter.getAsJsonObject("where").has("key")) {
                return true;
            }
            return boundKey(copy, filter.getAsJsonObject("where").get("key").getAsString(), event, what);
        }

        boolean boundKey(Copy copy, String key, JsonObject event, String what) {
            if (copy.keys.containsKey(key)) {
                return true;
            }
            event.addProperty("unbound", key);
            fault(what + ": copy " + copy.label + ": the key " + key + " was never bound (its keys: "
                    + copy.keys.keySet() + ")");
            return false;
        }

        // An id by EntityType.getKey; a category by MobCategory.getName; a
        // tag asked of the type's built-in registry holder
        // (EntityType.builtInRegistryHolder, javap 26.4: EntityType has no
        // is(TagKey) of its own).
        static boolean typeMatches(Entity entity, String type) {
            if (type.equals("*")) {
                return true;
            }
            if (type.startsWith("category:")) {
                return entity.getType().getCategory().getName().equals(type.substring("category:".length()));
            }
            if (type.startsWith("#")) {
                return entity.getType().builtInRegistryHolder()
                        .is(TagKey.create(Registries.ENTITY_TYPE, Identifier.parse(type.substring(1))));
            }
            return EntityType.getKey(entity.getType()).toString().equals(type);
        }

        boolean whereMatches(Copy copy, Entity entity, JsonObject where) {
            return whereMatches(entity, where, where != null && where.has("key") ? copy.key(entity) : null);
        }

        // The "where" tests of a filter, the entity's key given (null where
        // it has none): shared by protocol 2's steps and protocol 1's _abs
        // forms, which key nothing and so refuse a where.key.
        static boolean whereMatches(Entity entity, JsonObject where, String key) {
            if (where == null) {
                return true;
            }
            if (where.has("key") && !where.get("key").getAsString().equals(key)) {
                return false;
            }
            if (where.has("resting") && resting(entity) != where.get("resting").getAsBoolean()) {
                return false;
            }
            if (where.has("baby")
                    && (entity instanceof LivingEntity living && living.isBaby()) != where.get("baby").getAsBoolean()) {
                return false;
            }
            if (where.has("nbt")) {
                CompoundTag saved = saved(entity);
                for (Map.Entry<String, JsonElement> test : where.getAsJsonObject("nbt").entrySet()) {
                    if (!leafMatches(leaf(saved, test.getKey()), test.getValue())) {
                        return false;
                    }
                }
            }
            return true;
        }

        // D2's rule: horizontal motion squared under 1e-8.
        static boolean resting(Entity entity) {
            Vec3 motion = entity.getDeltaMovement();
            return motion.x * motion.x + motion.z * motion.z < 1e-8;
        }

        // What Entity.saveWithoutId writes (javap 26.4), as Contents.entities
        // saves an entity.
        static CompoundTag saved(Entity entity) {
            TagValueOutput output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING,
                    entity.registryAccess());
            entity.saveWithoutId(output);
            return output.buildResult();
        }

        // The tag at a dotted path of keys, or null where it names nothing.
        static Tag leaf(CompoundTag root, String path) {
            Tag at = root;
            for (String part : path.split("\\.", -1)) {
                if (!(at instanceof CompoundTag compound)) {
                    return null;
                }
                at = compound.get(part);
                if (at == null) {
                    return null;
                }
            }
            return at;
        }

        // A value: a string equals a StringTag's value or the leaf's SNBT
        // text, a number a numeric leaf's value, a boolean a numeric leaf's
        // nonzero; {present: b}; {at_least: n, at_most: n} on a numeric leaf.
        static boolean leafMatches(Tag leaf, JsonElement want) {
            if (want.isJsonObject()) {
                JsonObject test = want.getAsJsonObject();
                if (test.has("present") && (leaf != null) != test.get("present").getAsBoolean()) {
                    return false;
                }
                if (test.has("at_least") || test.has("at_most")) {
                    if (!(leaf instanceof NumericTag number)) {
                        return false;
                    }
                    double value = number.doubleValue();
                    if (test.has("at_least") && value < test.get("at_least").getAsDouble()) {
                        return false;
                    }
                    if (test.has("at_most") && value > test.get("at_most").getAsDouble()) {
                        return false;
                    }
                }
                return true;
            }
            if (leaf == null) {
                return false;
            }
            JsonPrimitive value = want.getAsJsonPrimitive();
            if (value.isNumber()) {
                return leaf instanceof NumericTag number && number.doubleValue() == value.getAsDouble();
            }
            if (value.isBoolean()) {
                return leaf instanceof NumericTag number && (number.longValue() != 0) == value.getAsBoolean();
            }
            String text = value.getAsString();
            return leaf instanceof StringTag string && string.value().equals(text) || leaf.toString().equals(text);
        }

        // count, by_type and the sorted keys of what a filter found.
        static void describe(Copy copy, List<Entity> found, JsonObject event) {
            TreeMap<String, Integer> byType = new TreeMap<>();
            TreeSet<String> keys = new TreeSet<>();
            for (Entity entity : found) {
                byType.merge(EntityType.getKey(entity.getType()).toString(), 1, Integer::sum);
                String key = copy.key(entity);
                if (key != null) {
                    keys.add(key);
                }
            }
            event.addProperty("count", found.size());
            event.add("by_type", Contents.json(byType));
            event.add("keys", strings(keys));
        }

        boolean specialHolds(Copy copy, JsonObject condition) {
            if (condition.has("clock")) {
                return level.getOverworldClockTime() >= condition.getAsJsonObject("clock").get("at_least").getAsLong();
            }
            JsonObject filter = condition.getAsJsonObject("entities");
            int found = matching(copy, filter).size();
            if (filter.has("count")) {
                return found == filter.get("count").getAsInt();
            }
            return (!filter.has("at_least") || found >= filter.get("at_least").getAsInt())
                    && (!filter.has("at_most") || found <= filter.get("at_most").getAsInt());
        }

        void specialObserve(Copy copy, JsonObject condition, JsonObject event) {
            if (condition.has("clock")) {
                event.addProperty("clock", level.getOverworldClockTime());
                event.addProperty("game_time", level.getGameTime());
                return;
            }
            describeConsidered(copy, consider(copy, condition.getAsJsonObject("entities")), event);
        }

        // D3: {name, entities: filter, xp}. With xp, every experience orb in
        // the filter's box summed as Value times Count off its saved NBT,
        // and ExperienceOrb.getValue summed plainly beside it.
        void count(JsonObject step, long now) {
            JsonObject filter = step.getAsJsonObject("entities");
            boolean xp = step.has("xp") && step.get("xp").getAsBoolean();
            for (Copy copy : copies) {
                JsonObject event = event(now, "count");
                label(event, step);
                event.add("name", step.get("name"));
                unboundKeys(copy, filter, event, "count " + step.get("name").getAsString());
                describeConsidered(copy, consider(copy, filter), event);
                if (xp) {
                    long sum = 0;
                    long plain = 0;
                    int orbs = 0;
                    for (ExperienceOrb orb : level.getEntitiesOfClass(ExperienceOrb.class,
                            entityBox(copy, filter.get("in")), Entity::isAlive)) {
                        CompoundTag saved = saved(orb);
                        long value = saved.get("Value") instanceof NumericTag n ? n.longValue() : 0;
                        long count = saved.get("Count") instanceof NumericTag n ? n.longValue() : 1;
                        sum += value * count;
                        plain += orb.getValue();
                        orbs++;
                    }
                    event.addProperty("xp", sum);
                    event.addProperty("xp_plain", plain);
                    event.addProperty("orbs", orbs);
                }
                copy.events.add(event);
            }
        }

        // D7: each match discarded (Entity.discard), never a player; a
        // stimulus.
        void discard(JsonObject step, long now) {
            for (Copy copy : copies) {
                JsonObject event = event(now, "discard");
                label(event, step);
                unboundKeys(copy, step, event, "discard");
                List<Entity> found = matching(copy, step);
                describe(copy, found, event);
                discardAll(found);
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // The one discard of both protocols (rule 4: protocol 2's discard
        // and protocol 1's discard_abs): Entity.discard on each.
        static void discardAll(List<Entity> found) {
            for (Entity entity : found) {
                entity.discard();
            }
        }

        // Protocol 1's filter for discard_abs and hurt_abs: {type, from, to,
        // where} over absolute cells, the same type and where tests as a
        // protocol-2 filter's but a where.key, which protocol 1 never binds.
        static void absFilter(JsonObject step, String op) {
            entityType(string(step, "type"));
            int[] from = cell(step.get("from"), "from");
            int[] to = cell(step.get("to"), "to");
            for (int axis = 0; axis < 3; axis++) {
                if (from[axis] > to[axis]) {
                    throw new IllegalArgumentException(op + ": the box from " + step.get("from") + " to "
                            + step.get("to") + " runs backward");
                }
            }
            if (step.has("where")) {
                JsonObject where = object(step.get("where"), "where");
                for (Map.Entry<String, JsonElement> entry : where.entrySet()) {
                    switch (entry.getKey()) {
                        case "resting", "baby" -> flag(where, entry.getKey());
                        case "nbt" -> {
                            for (Map.Entry<String, JsonElement> path : object(entry.getValue(), "nbt").entrySet()) {
                                predicate(path.getKey(), path.getValue());
                            }
                        }
                        default -> throw new IllegalArgumentException(op + ": where: no such test "
                                + entry.getKey() + (entry.getKey().equals("key") ? " (protocol 1 keys nothing)" : ""));
                    }
                }
            }
        }

        // What a protocol-1 filter takes: every live entity but a player
        // whose box meets the absolute box from "from" to "to", of its type
        // and passing its where, in ENTITY_ORDER.
        static List<Entity> absMatching(ServerLevel level, JsonObject step) {
            int[] from = cell(step.get("from"), "from");
            int[] to = cell(step.get("to"), "to");
            String type = step.get("type").getAsString();
            JsonObject where = step.has("where") ? step.getAsJsonObject("where") : null;
            List<Entity> found = new ArrayList<>();
            for (Entity entity : level.getEntities((Entity) null, AABB.encapsulatingFullBlocks(
                    new BlockPos(from[0], from[1], from[2]), new BlockPos(to[0], to[1], to[2])),
                    e -> !(e instanceof Player) && e.isAlive())) {
                if (typeMatches(entity, type) && whereMatches(entity, where, null)) {
                    found.add(entity);
                }
            }
            found.sort(ENTITY_ORDER);
            return found;
        }

        // count, by_type and the UUIDs of what a protocol-1 filter found.
        static void describeAbs(List<Entity> found, JsonObject event) {
            TreeMap<String, Integer> byType = new TreeMap<>();
            JsonArray uuids = new JsonArray();
            for (Entity entity : found) {
                byType.merge(EntityType.getKey(entity.getType()).toString(), 1, Integer::sum);
                uuids.add(entity.getUUID().toString());
            }
            event.addProperty("count", found.size());
            event.add("by_type", Contents.json(byType));
            event.add("uuids", uuids);
        }

        // D2: a snapshot's entities, every one but a player meeting the
        // copy's box grown by the reach, in ENTITY_ORDER: key (null for an
        // entity no step keyed), type, cell, resting, vehicle (its key, or
        // "unkeyed:<type>", or null), the nbt paths asked as SNBT (null where
        // a path names nothing), the live brain where asked, and an unhashed
        // detail of position, motion, on_ground and uuid.
        JsonArray entityList(Copy copy, JsonElement asked, String what) {
            List<String> paths = new ArrayList<>();
            List<String> ids = new ArrayList<>();
            List<MemoryModuleType<?>> memories = new ArrayList<>();
            if (asked.isJsonObject()) {
                JsonObject wanted = asked.getAsJsonObject();
                if (wanted.has("nbt")) {
                    for (JsonElement path : wanted.getAsJsonArray("nbt")) {
                        paths.add(path.getAsString());
                    }
                }
                if (wanted.has("brain")) {
                    for (JsonElement id : wanted.getAsJsonArray("brain")) {
                        ids.add(id.getAsString());
                    }
                    memories = memories(wanted);
                }
            }
            List<Entity> found = new ArrayList<>(level.getEntities((Entity) null, AABB.of(copy.reachBox),
                    e -> !(e instanceof Player)));
            found.sort(ENTITY_ORDER);
            JsonArray list = new JsonArray();
            for (Entity entity : found) {
                JsonObject json = new JsonObject();
                json.addProperty("key", copy.key(entity));
                json.addProperty("type", EntityType.getKey(entity.getType()).toString());
                json.add("cell", copy.cellOf(entity));
                json.addProperty("resting", resting(entity));
                Entity vehicle = entity.getVehicle();
                json.addProperty("vehicle", vehicle == null ? null : copy.key(vehicle) != null ? copy.key(vehicle)
                        : "unkeyed:" + EntityType.getKey(vehicle.getType()));
                if (!paths.isEmpty()) {
                    CompoundTag saved = saved(entity);
                    JsonObject nbt = new JsonObject();
                    for (String path : paths) {
                        Tag tag = leaf(saved, path);
                        nbt.addProperty(path, tag == null ? null : tag.toString());
                    }
                    json.add("nbt", nbt);
                }
                if (!memories.isEmpty()) {
                    if (entity instanceof LivingEntity living) {
                        JsonObject brain = new JsonObject();
                        for (int i = 0; i < memories.size(); i++) {
                            brain.addProperty(ids.get(i), living.getBrain().hasMemoryValue(memories.get(i)));
                        }
                        json.add("brain", brain);
                        TreeSet<String> activities = new TreeSet<>();
                        for (Activity activity : living.getBrain().getActiveActivities()) {
                            activities.add(activity.getName());
                        }
                        json.add("activities", strings(activities));
                    } else {
                        // No brain to read: null, never a fault, since a
                        // snapshot lists every entity in the reach, and a
                        // cart or an orb in it says nothing wrong.
                        json.add("brain", JsonNull.INSTANCE);
                    }
                }
                JsonObject detail = new JsonObject();
                Vec3 at = entity.position();
                JsonArray pos = new JsonArray();
                pos.add(Double.toString(at.x - copy.origin.getX()));
                pos.add(Double.toString(at.y - copy.origin.getY()));
                pos.add(Double.toString(at.z - copy.origin.getZ()));
                detail.add("pos", pos);
                Vec3 motion = entity.getDeltaMovement();
                JsonArray moving = new JsonArray();
                moving.add(Double.toString(motion.x));
                moving.add(Double.toString(motion.y));
                moving.add(Double.toString(motion.z));
                detail.add("motion", moving);
                detail.addProperty("on_ground", entity.onGround());
                detail.addProperty("uuid", entity.getUUID().toString());
                json.add("detail", detail);
                list.add(json);
            }
            return list;
        }

        // ---- H1: spawn (D6), the player and its acts (D9), and the extra
        // reads (D16).

        // The parent of a dotted path's last key, or null.
        static CompoundTag parentOf(CompoundTag root, String path) {
            int dot = path.lastIndexOf('.');
            if (dot < 0) {
                return root;
            }
            return leaf(root, path.substring(0, dot)) instanceof CompoundTag parent ? parent : null;
        }

        static String lastKey(String path) {
            return path.substring(path.lastIndexOf('.') + 1);
        }

        // D6, modeled on SummonCommand.createEntity (javap 26.4): spawnAt
        // in each copy, an entity it could not make a fault of the copy.
        // Each entity spawned keyed spawned:<name>, or
        // spawned:<name>:<i> from 1 with a count over 1. A stimulus.
        // Each rider the step's own tag made is keyed too, <root key>/<n>
        // from 1 in getIndirectPassengers order (preorder, as
        // scenario.Spawn.riders lists them after the root), listed under
        // the event's "riders" where there is one: what the scenario made is
        // keyed, as bindPlaced keys a placed vehicle's riders, so the end
        // sweep counts it under "keyed" and never "fresh" (D7), and a
        // snapshot reads its key. A rider finalizeSpawn adds (a spider
        // jockey's skeleton) is the game's, taken before it runs, so it
        // stays fresh for plan.leaves to name.
        void spawn(JsonObject step, long now) {
            String name = step.get("name").getAsString();
            int count = integer(step, "count", 1, 64, 1);
            boolean finalize = step.has("finalize") && step.get("finalize").getAsBoolean();
            boolean freeWill = !step.has("free_will") || step.get("free_will").getAsBoolean();
            JsonObject rebase = step.has("rebase") ? step.getAsJsonObject("rebase") : new JsonObject();
            for (Copy copy : copies) {
                BlockPos at = copy.world(step.get("at"));
                JsonObject event = event(now, "spawn");
                label(event, step);
                event.add("name", step.get("name"));
                // What the mob was handed, echoed: the driver adds nothing to
                // the tag, so persistence is the scenario's to say (D6).
                event.addProperty("free_will", freeWill);
                event.addProperty("finalize", finalize);
                JsonArray keys = new JsonArray();
                JsonArray riders = new JsonArray();
                JsonArray failed = new JsonArray();
                for (int i = 1; i <= count; i++) {
                    String key = count == 1 ? "spawned:" + name : "spawned:" + name + ":" + i;
                    Spawned spawned = spawnAt(level, at, step, copy.origin, finalize, freeWill, rebase);
                    if (spawned.entity() == null) {
                        fault("spawn " + key + ": copy " + copy.label + ": " + spawned.why());
                        failed.add(key);
                        continue;
                    }
                    copy.bind(key, spawned.entity());
                    keys.add(key);
                    int n = 0;
                    for (Entity rider : spawned.riders()) {
                        String riderKey = key + "/" + ++n;
                        copy.bind(riderKey, rider);
                        riders.add(riderKey);
                    }
                }
                event.add("keys", keys);
                if (!riders.isEmpty()) {
                    event.add("riders", riders);
                }
                if (!failed.isEmpty()) {
                    event.add("failed", failed);
                }
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // What one spawn made at an absolute cell: the entity and the riders
        // its tag made, in getIndirectPassengers order, or why none.
        record Spawned(Entity entity, List<Entity> riders, String why) {
            Spawned(String why) {
                this(null, List.of(), why);
            }
        }

        // The one spawn of both protocols (rule 4: protocol 2's spawn and
        // protocol 1's spawn_abs): the step's SNBT parsed afresh, its id put,
        // rebased on origin; EntityType.loadEntityRecursive(CompoundTag,
        // Level, new EntitySpawnRequest(COMMAND, false), processor), the
        // processor snapping the entity to the cell's floor center with its
        // own rotation; Mob.finalizeSpawn at the cell's difficulty with
        // finalize; Mob.removeFreeWill with free_will false; then
        // ServerLevel.tryAddFreshEntityWithPassengers. The riders are read
        // off the entity the tag made before finalizeSpawn runs.
        static Spawned spawnAt(ServerLevel level, BlockPos at, JsonObject step, BlockPos origin, boolean finalize,
                boolean freeWill, JsonObject rebase) {
            CompoundTag tag;
            try {
                tag = step.has("nbt") ? TagParser.parseCompoundFully(step.get("nbt").getAsString())
                        : new CompoundTag();
            } catch (com.mojang.brigadier.exceptions.CommandSyntaxException error) {
                throw new IllegalStateException(error);
            }
            tag.putString("id", step.get("type").getAsString());
            String missing = rebase(level, origin, tag, rebase);
            if (missing != null) {
                return new Spawned(missing);
            }
            Entity entity = EntityType.loadEntityRecursive(tag, level,
                    new EntitySpawnRequest(EntitySpawnReason.COMMAND, false), loaded -> {
                        loaded.snapTo(at.getX() + 0.5, at.getY(), at.getZ() + 0.5, loaded.getYRot(),
                                loaded.getXRot());
                        return loaded;
                    });
            if (entity == null) {
                return new Spawned("the game made no entity of it");
            }
            // The riders the tag made, before finalizeSpawn can add one of
            // the game's.
            List<Entity> riders = new ArrayList<>();
            entity.getIndirectPassengers().forEach(riders::add);
            if (entity instanceof Mob mob) {
                if (finalize) {
                    mob.finalizeSpawn(level, level.getCurrentDifficultyAt(entity.blockPosition()),
                            EntitySpawnReason.COMMAND, null);
                }
                if (!freeWill) {
                    mob.removeFreeWill();
                }
            }
            if (!level.tryAddFreshEntityWithPassengers(entity)) {
                return new Spawned("tryAddFreshEntityWithPassengers refused it (a UUID the level holds)");
            }
            return new Spawned(entity, List.copyOf(riders), null);
        }

        // rebase.time adds the game time to the long at each path; rebase.pos
        // adds origin (a copy's, or zero for absolute cells) to the
        // [I; x, y, z] at each. The first path that names nothing of that
        // kind, or null.
        static String rebase(ServerLevel level, BlockPos origin, CompoundTag tag, JsonObject rebase) {
            if (rebase.has("time")) {
                for (JsonElement element : rebase.getAsJsonArray("time")) {
                    String path = element.getAsString();
                    CompoundTag parent = parentOf(tag, path);
                    if (parent == null || !(parent.get(lastKey(path)) instanceof NumericTag number)) {
                        return "rebase time " + path + ": names no number";
                    }
                    parent.put(lastKey(path), LongTag.valueOf(number.longValue() + level.getGameTime()));
                }
            }
            if (rebase.has("pos")) {
                for (JsonElement element : rebase.getAsJsonArray("pos")) {
                    String path = element.getAsString();
                    CompoundTag parent = parentOf(tag, path);
                    if (parent == null || !(parent.get(lastKey(path)) instanceof IntArrayTag array)
                            || array.getAsIntArray().length != 3) {
                        return "rebase pos " + path + ": names no [I; x, y, z]";
                    }
                    int[] cell = array.getAsIntArray();
                    parent.put(lastKey(path), new IntArrayTag(new int[] {cell[0] + origin.getX(),
                            cell[1] + origin.getY(), cell[2] + origin.getZ()}));
                }
            }
            return null;
        }

        // A copy's player, or null after a fault naming the step.
        ServerPlayer playerOf(Copy copy, String op) {
            if (copy.player == null || copy.player.isRemoved()) {
                fault(op + ": copy " + copy.label + ": no player stands");
                return null;
            }
            return copy.player;
        }

        // D9: one mock player a copy, stood as standPlayers stands the run's
        // (teleportTo the floor center, then ServerChunkCache.move), its
        // chunk under the reach the case forced; {"remove": true} takes it
        // out of the player list. Removed with the run's in release.
        @SuppressWarnings("removal")  // the test framework's own mock player
        void player(JsonObject step, long now) {
            for (Copy copy : copies) {
                JsonObject event = event(now, "player");
                label(event, step);
                if (step.has("remove")) {
                    if (copy.player != null) {
                        players.remove(copy.player);
                        level.getServer().getPlayerList().remove(copy.player);
                        copy.player = null;
                        copy.stand = null;
                    }
                    event.addProperty("removed", true);
                } else {
                    if (copy.player != null) {
                        fault("player: copy " + copy.label + ": a player already stands");
                        continue;
                    }
                    BlockPos at = copy.world(step.get("at"));
                    ServerPlayer player = helper.makeMockServerPlayerInLevel();
                    players.add(player);
                    player.teleportTo(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
                    level.getChunkSource().move(player);
                    copy.player = player;
                    copy.stand = at;
                    event.add("at", copy.cellOf(player));
                }
                copy.events.add(event);
            }
        }

        // A mock player never ticks as a player. Its ServerPlayer.tick (the
        // level's entity tick) moves its chunk tickets and little else;
        // Player.tick, whose aiStep touches what the player stands in -- an
        // experience orb's playerTouch among them -- runs only from
        // ServerPlayer.doTick, which only ServerGamePacketListenerImpl.tick
        // calls (javap 26.4), and the mock's listener is on no connection
        // the server ticks. So a stood player picks nothing up; the spike's
        // "tick": true, which called doTick once a game tick, was cut.

        // D9: LivingEntity.hurtServer for each match, by a player's attack,
        // a fall or the generic source; each key (or type) and what the game
        // answered. A stimulus.
        void hurt(JsonObject step, long now) {
            float amount = step.get("amount").getAsFloat();
            String by = step.get("by").getAsString();
            for (Copy copy : copies) {
                ServerPlayer player = null;
                if (by.equals("player")) {
                    player = playerOf(copy, "hurt");
                    if (player == null) {
                        continue;
                    }
                }
                JsonObject event = event(now, "hurt");
                label(event, step);
                unboundKeys(copy, step, event, "hurt");
                event.add("hits", hurtAll(level, matching(copy, step), damage(level, by, player), amount, copy::key));
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // The damage source a hurt names: a player's attack, a fall or the
        // generic source.
        static DamageSource damage(ServerLevel level, String by, ServerPlayer player) {
            if (by.equals("player")) {
                return level.damageSources().playerAttack(player);
            }
            return by.equals("fall") ? level.damageSources().fall() : level.damageSources().generic();
        }

        // The one hurt of both protocols (rule 4: protocol 2's hurt and
        // protocol 1's hurt_abs): LivingEntity.hurtServer on each living
        // entity of found, and per hit its key (null for none), its type,
        // what the game answered and the health left.
        static JsonArray hurtAll(ServerLevel level, List<Entity> found, DamageSource source, float amount,
                java.util.function.Function<Entity, String> keyOf) {
            JsonArray hits = new JsonArray();
            for (Entity entity : found) {
                if (!(entity instanceof LivingEntity living)) {
                    continue;
                }
                JsonObject hit = new JsonObject();
                hit.addProperty("key", keyOf.apply(entity));
                hit.addProperty("type", EntityType.getKey(entity.getType()).toString());
                hit.addProperty("hurt", living.hurtServer(level, source, amount));
                hit.addProperty("health", Float.toString(living.getHealth()));
                hits.add(hit);
            }
            return hits;
        }

        JsonObject states(Copy copy, List<BlockPos> cells) {
            JsonObject json = new JsonObject();
            for (BlockPos cell : cells) {
                BlockPos rel = cell.subtract(copy.origin);
                json.addProperty(rel.getX() + "," + rel.getY() + "," + rel.getZ(), text(level.getBlockState(cell)));
            }
            return json;
        }

        // D9: an item used as a player uses it. With a face,
        // GameTestHelper.placeAt, whose click lands on the cell one past at
        // on that side (javap 26.4, placeAt 4-49); with none, the item put in
        // the main hand and GameTestHelper.useItemOnBlock at at, the player
        // then put back where it stood. The event: the clicked cell, the
        // states of at, its six neighbors and, with a face, the cell two
        // past it, before and after, and the entities new in the 3 by 3 by
        // 3 round the clicked cell, keyed used:<x>,<y>,<z>:<type> (#2, #3).
        // A stimulus.
        void useItem(JsonObject step, long now) {
            Item item = Contents.item(step.get("item").getAsString(), "use_item");
            Direction face = step.has("face") ? Direction.byName(step.get("face").getAsString()) : null;
            for (Copy copy : copies) {
                ServerPlayer player = playerOf(copy, "use_item");
                if (player == null) {
                    continue;
                }
                BlockPos at = copy.world(step.get("at"));
                BlockPos clicked = face == null ? at : at.relative(face);
                List<BlockPos> cells = new ArrayList<>();
                cells.add(at);
                for (Direction direction : Direction.values()) {
                    cells.add(at.relative(direction));
                }
                if (face != null) {
                    cells.add(at.relative(face, 2));
                }
                AABB round = AABB.encapsulatingFullBlocks(clicked.offset(-1, -1, -1), clicked.offset(1, 1, 1));
                Set<UUID> before = new java.util.HashSet<>();
                for (Entity entity : level.getEntities((Entity) null, round, e -> !(e instanceof Player))) {
                    before.add(entity.getUUID());
                }
                JsonObject event = event(now, "use_item");
                label(event, step);
                event.add("clicked", copy.cellOf(clicked));
                event.add("before", states(copy, cells));
                // The stack goes in the main hand first on both paths:
                // placeAt's UseOnContext reads the item from the player's
                // hand (UseOnContext(Player, InteractionHand,
                // BlockHitResult), javap 26.4), not from the stack placeAt is
                // handed, so with an empty hand nothing is placed.
                ItemStack stack = new ItemStack(item);
                player.setItemInHand(InteractionHand.MAIN_HAND, stack);
                // GameTestHelper.placeAt and useItemOnBlock (javap 26.4)
                // written out, so that the answer each returns to nothing is
                // kept: placeAt's BlockHitResult at the clicked cell's
                // center, on face, and ItemStack.useOn; useItemOnBlock's
                // player set at the bottom center of at, turned to look at its
                // center, and Item.use.
                Object answer;
                if (face != null) {
                    BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(clicked), face, clicked, false);
                    answer = stack.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND, hit));
                } else {
                    player.setPos(Vec3.atBottomCenterOf(at));
                    player.lookAt(EntityAnchorArgument.Anchor.EYES, Vec3.atCenterOf(at));
                    answer = item.use(level, player, InteractionHand.MAIN_HAND);
                    player.teleportTo(copy.stand.getX() + 0.5, copy.stand.getY(), copy.stand.getZ() + 0.5);
                    level.getChunkSource().move(player);
                }
                event.add("after", states(copy, cells));
                event.addProperty("answer", String.valueOf(answer));
                List<Entity> made = new ArrayList<>();
                for (Entity entity : level.getEntities((Entity) null, round, e -> !(e instanceof Player))) {
                    if (!before.contains(entity.getUUID())) {
                        made.add(entity);
                    }
                }
                made.sort(Comparator.comparingInt(Entity::getId));
                Map<String, Integer> seen = new HashMap<>();
                JsonArray keys = new JsonArray();
                for (Entity entity : made) {
                    BlockPos cell = entity.blockPosition().subtract(copy.origin);
                    String base = "used:" + cell.getX() + "," + cell.getY() + "," + cell.getZ() + ":"
                            + EntityType.getKey(entity.getType());
                    int n = seen.merge(base, 1, Integer::sum);
                    String key = n == 1 ? base : base + "#" + n;
                    if (copy.keys.containsKey(key)) {
                        key = key + "@" + now;
                    }
                    copy.bind(key, entity);
                    keys.add(key);
                }
                event.add("new", keys);
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // D9: Entity.startRiding(entity) of the copy's player, its answer in
        // the event; dismount is stopRiding. A stimulus.
        void ride(JsonObject step, long now) {
            for (Copy copy : copies) {
                ServerPlayer player = playerOf(copy, "ride");
                if (player == null) {
                    continue;
                }
                JsonObject event = event(now, "ride");
                label(event, step);
                if (step.has("dismount")) {
                    player.stopRiding();
                    event.addProperty("dismount", true);
                } else {
                    String key = step.get("key").getAsString();
                    event.addProperty("key", key);
                    if (boundKey(copy, key, event, "ride")) {
                        Entity vehicle = copy.entity(key);
                        event.addProperty("ridden", vehicle != null && player.startRiding(vehicle));
                        if (vehicle == null) {
                            event.addProperty("gone", true);
                        }
                    } else {
                        event.addProperty("ridden", false);
                    }
                }
                event.addProperty("passenger", player.isPassenger());
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // D9: an effect on the copy's player, hasEffect after it. A
        // stimulus, as DESIGN 2.1's table and scenario.STIMULI call it: the
        // windows after it count from it.
        void effect(JsonObject step, long now) {
            Holder<MobEffect> holder = effect(step.get("id").getAsString());
            int ticks = step.get("ticks").getAsInt();
            int amplifier = integer(step, "amplifier", 0, 255, 0);
            for (Copy copy : copies) {
                ServerPlayer player = playerOf(copy, "effect");
                if (player == null) {
                    continue;
                }
                player.addEffect(new MobEffectInstance(holder, ticks, amplifier));
                JsonObject event = event(now, "effect");
                label(event, step);
                event.add("id", step.get("id"));
                event.addProperty("has", player.hasEffect(holder));
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        JsonObject raidJson(Copy copy, Raid raid) {
            JsonObject json = new JsonObject();
            java.util.OptionalInt id = level.getRaids().getId(raid);
            json.addProperty("id", id.isPresent() ? id.getAsInt() : null);
            json.add("center", copy.cellOf(raid.getCenter()));
            json.addProperty("center_is_village", level.isVillage(raid.getCenter()));
            json.addProperty("active", raid.isActive());
            json.addProperty("started", raid.isStarted());
            json.addProperty("between_waves", raid.isBetweenWaves());
            json.addProperty("over", raid.isOver());
            json.addProperty("stopped", raid.isStopped());
            json.addProperty("victory", raid.isVictory());
            json.addProperty("loss", raid.isLoss());
            json.addProperty("omen", raid.getRaidOmenLevel());
            json.addProperty("groups", raid.getGroupsSpawned());
            json.addProperty("raiders_alive", raid.getTotalRaidersAlive());
            return json;
        }

        // D9: Raids.createOrExtendRaid(player, at); the raid or null, and
        // whether the level calls at a village either way. A stimulus.
        // It writes no "error" or "errors": a raid that made none is null,
        // which no gate trips on -- what the raid led to is the steps after
        // it -- and a copy with no player stood writes no event and faults
        // (playerOf). So the trip "raid: <error>" of DESIGN 2.5, which
        // probe_machines.copy_trips reads, is reserved: no event of this
        // driver carries one.
        void raid(JsonObject step, long now) {
            for (Copy copy : copies) {
                ServerPlayer player = playerOf(copy, "raid");
                if (player == null) {
                    continue;
                }
                BlockPos at = copy.world(step.get("at"));
                Raid raid = level.getRaids().createOrExtendRaid(player, at);
                JsonObject event = event(now, "raid");
                label(event, step);
                event.add("raid", raid == null ? JsonNull.INSTANCE : raidJson(copy, raid));
                event.addProperty("is_village", level.isVillage(at));
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // The extra reads (EXTRA_READS), each an event "record" with the
        // read's name.
        void recordExtra(JsonObject step, long now) {
            for (Copy copy : copies) {
                JsonObject event = event(now, "record");
                label(event, step);
                event.add("name", step.get("name"));
                BlockPos at = step.has("at") ? copy.world(step.get("at")) : null;
                if (at != null) {
                    event.add("at", step.get("at"));
                }
                if (step.has("player")) {
                    ServerPlayer player = copy.player;
                    if (player == null || player.isRemoved()) {
                        event.add("player", JsonNull.INSTANCE);
                    } else {
                        JsonObject json = new JsonObject();
                        json.addProperty("total_experience", player.totalExperience);
                        json.addProperty("experience_level", player.experienceLevel);
                        json.add("cell", copy.cellOf(player));
                        Vec3 pos = player.position();
                        JsonArray where = new JsonArray();
                        where.add(Double.toString(pos.x - copy.origin.getX()));
                        where.add(Double.toString(pos.y - copy.origin.getY()));
                        where.add(Double.toString(pos.z - copy.origin.getZ()));
                        json.add("pos", where);
                        json.addProperty("passenger", player.isPassenger());
                        json.addProperty("game_mode", player.gameMode.getGameModeForPlayer().getName());
                        json.addProperty("may_build", player.getAbilities().mayBuild);
                        Entity vehicle = player.getVehicle();
                        json.addProperty("vehicle", vehicle == null ? null : copy.key(vehicle) != null
                                ? copy.key(vehicle) : "unkeyed:" + EntityType.getKey(vehicle.getType()));
                        json.add("effects", effects(player));
                        event.add("player", json);
                    }
                } else if (step.has("raid")) {
                    Raid raid = level.getRaidAt(at);
                    event.add("raid", raid == null ? JsonNull.INSTANCE : raidJson(copy, raid));
                    event.addProperty("is_village", level.isVillage(at));
                } else if (step.has("mobs")) {
                    recordMobs(copy, step, at, event);
                } else if (step.has("biome")) {
                    event.addProperty("biome", level.getBiome(at).getRegisteredName());
                } else if (step.has("fluid")) {
                    // S2 (D10): Level.getFluidState, its type by
                    // BuiltInRegistries.FLUID (minecraft:empty where none),
                    // FluidState.getAmount and isSource (javap 26.4).
                    net.minecraft.world.level.material.FluidState fluid = level.getFluidState(at);
                    JsonObject json = new JsonObject();
                    json.addProperty("id", BuiltInRegistries.FLUID.getKey(fluid.getType()).toString());
                    json.addProperty("amount", fluid.getAmount());
                    json.addProperty("source", fluid.isSource());
                    event.add("fluid", json);
                }
                copy.events.add(event);
            }
        }

        // S2 (D16): the player read's effects, {id: {"amplifier", "duration"}}
        // for each of LivingEntity.getActiveEffects, by the effect's
        // registered id, in id order (javap 26.4: MobEffectInstance.getEffect,
        // getAmplifier, getDuration; Holder.getRegisteredName). A stood mock
        // player is never ticked as a player, so a duration read twice is the
        // duration given: bench.player_effect holds that.
        static JsonObject effects(ServerPlayer player) {
            TreeMap<String, JsonObject> found = new TreeMap<>();
            for (MobEffectInstance instance : player.getActiveEffects()) {
                JsonObject json = new JsonObject();
                json.addProperty("amplifier", instance.getAmplifier());
                json.addProperty("duration", instance.getDuration());
                found.put(instance.getEffect().getRegisteredName(), json);
            }
            JsonObject effects = new JsonObject();
            found.forEach(effects::add);
            return effects;
        }

        // Section 1.4's mobs read: ChunkGenerator.getMobsAt over the level's
        // structure manager, unwrapped to [[type, weight], ...] in the
        // list's order, and NaturalSpawner.isInNetherFortressBounds.
        void recordMobs(Copy copy, JsonObject step, BlockPos at, JsonObject event) {
            MobCategory category = category(step.get("mobs").getAsString());
            JsonArray mobs = new JsonArray();
            for (Weighted<MobSpawnSettings.SpawnerData> weighted : level.getChunkSource().getGenerator()
                    .getMobsAt(level, level.structureManager(), category, at).unwrap()) {
                JsonArray mob = new JsonArray();
                mob.add(EntityType.getKey(weighted.value().type()).toString());
                mob.add(weighted.weight());
                mobs.add(mob);
            }
            event.add("mobs", mobs);
            event.addProperty("category", category.getName());
            event.addProperty("fortress_bounds",
                    NaturalSpawner.isInNetherFortressBounds(at, level, category, level.structureManager()));
        }

        static MobCategory category(String name) {
            for (MobCategory category : MobCategory.values()) {
                if (category.getName().equals(name)) {
                    return category;
                }
            }
            throw new IllegalArgumentException("no mob category " + name);
        }

        // D11's holder, as GameTestHelper.setBiome takes it.
        Holder<Biome> biome(String id) {
            Identifier parsed = Identifier.tryParse(id);
            Optional<? extends Holder<Biome>> holder = parsed == null ? Optional.empty()
                    : level.registryAccess().lookupOrThrow(Registries.BIOME)
                            .get(ResourceKey.create(Registries.BIOME, parsed));
            if (holder.isEmpty()) {
                throw new IllegalArgumentException("biome: the level has no biome " + id);
            }
            return holder.get();
        }

        Structure structure(String id) {
            Identifier parsed = Identifier.tryParse(id);
            Structure structure = parsed == null ? null
                    : level.registryAccess().lookupOrThrow(Registries.STRUCTURE).getValue(parsed);
            if (structure == null) {
                throw new IllegalArgumentException("structure: the level has no structure " + id);
            }
            return structure;
        }

        // D11: FillBiomeCommand.fill a piece at a time, each no more than one
        // chunk column across and 64 high; a right a fault of the copy but
        // ERROR_NO_BIOMES_SET, which is the answer 0; the lefts summed.
        void fillBiome(JsonObject step, long now) {
            Holder<Biome> holder = biome(step.get("biome").getAsString());
            int[] b = reachBox(step.get("in"), "in");
            for (Copy copy : copies) {
                BlockPos low = copy.origin.offset(b[0], b[1], b[2]);
                BlockPos high = copy.origin.offset(b[3], b[4], b[5]);
                int set = 0;
                JsonArray errors = new JsonArray();
                for (int x0 = low.getX(); x0 <= high.getX(); x0 = (x0 & ~15) + 16) {
                    int x1 = Math.min(high.getX(), (x0 & ~15) + 15);
                    for (int z0 = low.getZ(); z0 <= high.getZ(); z0 = (z0 & ~15) + 16) {
                        int z1 = Math.min(high.getZ(), (z0 & ~15) + 15);
                        for (int y0 = low.getY(); y0 <= high.getY(); y0 += 64) {
                            int y1 = Math.min(high.getY(), y0 + 63);
                            Either<Integer, com.mojang.brigadier.exceptions.CommandSyntaxException> answer =
                                    FillBiomeCommand.fill(level, new BlockPos(x0, y0, z0), new BlockPos(x1, y1, z1),
                                            holder);
                            if (answer.left().isPresent()) {
                                set += answer.left().get();
                            } else {
                                com.mojang.brigadier.exceptions.CommandSyntaxException error = answer.right().get();
                                if (error.getType() != FillBiomeCommand.ERROR_NO_BIOMES_SET) {
                                    errors.add(error.getMessage());
                                }
                            }
                        }
                    }
                }
                JsonObject event = event(now, "biome");
                label(event, step);
                event.add("biome", step.get("biome"));
                // set alone: it is counted per block (FillBiomeCommand, javap
                // 26.4), the same at every site, while how many pieces the
                // fill took moves with where the copy's box falls against
                // chunk borders, which would split the trace, and a detail
                // is rule 2's only under a plan field.
                event.addProperty("set", set);
                if (!errors.isEmpty()) {
                    event.add("errors", errors);
                    fault("biome: copy " + copy.label + ": " + errors.get(0).getAsString());
                }
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // D13: one NetherFortressPieces.BridgeStraight whose box is in, in a
        // StructureStart under the structure the step names, set on the
        // start's chunk (the chunk of in's low corner) and referenced from
        // every chunk in meets. The event: the key and the start's box,
        // which must equal in (Structure.adjustBoundingBox may grow it).
        //
        // The piece is borrowed, and stays so: StructurePiece.createTag
        // writes the piece's id from the frozen registry
        // BuiltInRegistries.STRUCTURE_PIECE (javap 26.4, offsets 11 to 26),
        // so a piece type of our own has no key there and the chunk's next
        // save throws. The piece is never placed; the spawn rules only find
        // the start's box, which is all a step asks of it.
        void addStructure(JsonObject step, long now) {
            Structure structure = structure(step.get("id").getAsString());
            int[] b = reachBox(step.get("in"), "in");
            for (Copy copy : copies) {
                BlockPos low = copy.origin.offset(b[0], b[1], b[2]);
                BlockPos high = copy.origin.offset(b[3], b[4], b[5]);
                BoundingBox box = BoundingBox.fromCorners(low, high);
                ChunkPos home = ChunkPos.containing(low);
                StructureStart start = new StructureStart(structure, home, 0, new PiecesContainer(List.of(
                        new NetherFortressPieces.BridgeStraight(0, level.getRandom(), box, Direction.NORTH))));
                ChunkAccess chunk = level.getChunk(home.x(), home.z());
                chunk.setStartForStructure(structure, start);
                chunk.markUnsaved();
                int referenced = 0;
                for (int cx = low.getX() >> 4; cx <= high.getX() >> 4; cx++) {
                    for (int cz = low.getZ() >> 4; cz <= high.getZ() >> 4; cz++) {
                        ChunkAccess other = level.getChunk(cx, cz);
                        other.addReferenceForStructure(structure, home.pack());
                        other.markUnsaved();
                        referenced++;
                    }
                }
                BoundingBox got = start.getBoundingBox();
                JsonObject event = event(now, "structure");
                label(event, step);
                event.add("id", step.get("id"));
                JsonArray startBox = new JsonArray();
                BlockPos gotLow = new BlockPos(got.minX(), got.minY(), got.minZ()).subtract(copy.origin);
                BlockPos gotHigh = new BlockPos(got.maxX(), got.maxY(), got.maxZ()).subtract(copy.origin);
                startBox.add(gotLow.getX());
                startBox.add(gotLow.getY());
                startBox.add(gotLow.getZ());
                startBox.add(gotHigh.getX());
                startBox.add(gotHigh.getY());
                startBox.add(gotHigh.getZ());
                event.add("box", startBox);
                event.addProperty("referenced", referenced);
                if (!got.equals(box)) {
                    fault("structure: copy " + copy.label + ": the start's box " + startBox + " is not in "
                            + step.get("in"));
                }
                copy.events.add(event);
                copy.lastStimulus = now;
            }
        }

        // D16: an entity sampler in every copy, from now, in the background.
        void entitySample(JsonObject step, long now) {
            String name = step.get("name").getAsString();
            int every = integer(step, "every", 1, MAX_TICKS, 1);
            long end = now + step.get("ticks").getAsLong();
            for (Copy copy : copies) {
                EntitySampler sampler = new EntitySampler(copy, step, every, now, end);
                copy.samples.add(name, sampler.json);
                sampler.row(now);
                if (!sampler.over(now)) {
                    samplers.add(sampler);
                }
            }
        }

        // D7, the fuse guard: once a level a game tick, every PrimedTnt the
        // level holds (ServerLevel.getEntities(EntityTypeTest, Predicate),
        // javap 26.4) whose fuse is 10 or less (PrimedTnt.getFuse; 80 when
        // primed) is discarded. One inside a copy's box grown by the reach,
        // of any explosive execution of the level, is that copy's event
        // fuse_guard; one outside every such box goes into the result of the
        // execution with the copy nearest it, under fuse_guard_outside with
        // its absolute cell, and faults that execution.
        void fuseGuard(boolean again) {
            long time = level.getGameTime();
            if (!again) {
                Long scanned = FUSE_SCANNED.get(level);
                if (scanned != null && scanned == time) {
                    return;
                }
                FUSE_SCANNED.put(level, time);
            }
            List<PrimedTnt> lit = new ArrayList<>(level.getEntities(EntityTypeTest.forClass(PrimedTnt.class),
                    tnt -> tnt.isAlive() && tnt.getFuse() <= 10));
            if (lit.isEmpty()) {
                return;
            }
            lit.sort(ENTITY_ORDER);
            List<Copies> live = EXPLOSIVE.getOrDefault(level, List.of());
            for (PrimedTnt tnt : lit) {
                BlockPos cell = tnt.blockPosition();
                int fuse = tnt.getFuse();
                tnt.discard();
                Copies owner = null;
                Copy inside = null;
                Copies nearest = this;
                long best = Long.MAX_VALUE;
                for (Copies execution : live) {
                    for (Copy copy : execution.copies) {
                        if (!copy.stood) {
                            continue;
                        }
                        if (inside == null && copy.reachBox.isInside(cell)) {
                            owner = execution;
                            inside = copy;
                        }
                        long dx = Math.max(0, Math.max(copy.reachBox.minX() - cell.getX(), cell.getX() - copy.reachBox.maxX()));
                        long dy = Math.max(0, Math.max(copy.reachBox.minY() - cell.getY(), cell.getY() - copy.reachBox.maxY()));
                        long dz = Math.max(0, Math.max(copy.reachBox.minZ() - cell.getZ(), cell.getZ() - copy.reachBox.maxZ()));
                        long distance = dx * dx + dy * dy + dz * dz;
                        if (distance < best) {
                            best = distance;
                            nearest = execution;
                        }
                    }
                }
                if (inside != null) {
                    JsonObject event = event(time - owner.placedTime, "fuse_guard");
                    event.add("cell", inside.cellOf(cell));
                    event.addProperty("fuse", fuse);
                    inside.events.add(event);
                } else {
                    JsonObject taken = new JsonObject();
                    taken.add("cell", array(cell));
                    taken.addProperty("fuse", fuse);
                    taken.addProperty("tick", time - nearest.placedTime);
                    if (!nearest.result.has("fuse_guard_outside")) {
                        nearest.result.add("fuse_guard_outside", new JsonArray());
                    }
                    nearest.result.getAsJsonArray("fuse_guard_outside").add(taken);
                    nearest.fault("fuse guard: a primed TNT outside every copy's reach at (" + cell.getX() + ", "
                            + cell.getY() + ", " + cell.getZ() + "), fuse " + fuse);
                }
            }
        }

        // The end sweep, under "entities" (and so "explosive", which needs it)
        // only. Planned explosive: every PrimedTnt the level holds discarded
        // first, counted under swept_tnt -- but one inside a copy of another
        // explosive execution of the level still running, which is that
        // execution's to sweep (the plan's "every PrimedTnt the level holds"
        // would end another case's charges mid-run in a batch of several).
        // Then, for each copy: every entity but a player in its claim (the
        // box grown by the reach) discarded with what rides it, counted by
        // type under "keyed" where a step keyed it and "fresh" where none did;
        // under a reach, then the copy's forced margin (below), its strays
        // counted under "strays";
        // then every keyed entity still alive anywhere, which left the claim,
        // listed under "escaped" with its cell and discarded with what rides
        // it, so the sweep takes everything it keyed; then "alive", every key
        // looked up again by its UUID, which must read 0. A player riding
        // anything swept is dismounted first and left to release(); what
        // rides a player is the player's.
        @Override
        void sweep() {
            if (!planEntities && !explosive) {
                return;
            }
            List<Copies> live = EXPLOSIVE.get(level);
            if (live != null) {
                live.remove(this);
                if (live.isEmpty()) {
                    EXPLOSIVE.remove(level);
                    FUSE_SCANNED.remove(level);
                }
            }
            if (explosive) {
                int count = 0;
                for (PrimedTnt tnt : new ArrayList<>(level.getEntities(EntityTypeTest.forClass(PrimedTnt.class),
                        Entity::isAlive))) {
                    boolean others = false;
                    for (Copies execution : live == null ? List.<Copies>of() : live) {
                        for (Copy copy : execution.copies) {
                            if (copy.stood && copy.reachBox.isInside(tnt.blockPosition())) {
                                others = true;
                            }
                        }
                    }
                    if (!others) {
                        tnt.discard();
                        count++;
                    }
                }
                result.addProperty("swept_tnt", count);
            }
            if (planEntities) {
                for (Copy copy : copies) {
                    if (!copy.stood) {
                        continue;
                    }
                    TreeMap<String, Integer> keyed = new TreeMap<>();
                    TreeMap<String, Integer> fresh = new TreeMap<>();
                    for (Entity entity : new ArrayList<>(level.getEntities((Entity) null, AABB.of(copy.reachBox),
                            e -> !(e instanceof Player)))) {
                        if (entity.isRemoved() || entity.isPassenger() && entity.getVehicle() instanceof Player) {
                            continue;
                        }
                        for (Entity gone : discardWithPassengers(entity, copy.made)) {
                            (copy.key(gone) != null ? keyed : fresh)
                                    .merge(EntityType.getKey(gone.getType()).toString(), 1, Integer::sum);
                        }
                    }
                    // The forced margin (P-spike): the chunks a reach forces
                    // are whole chunks, so they reach past the claim, and every
                    // one is entity-ticking -- where a raid's wave can be put
                    // (Raid.findRandomSpawnPos asks only isPositionEntityTicking
                    // and hasChunksAt, javap 26.4) and where whatever walks out
                    // of the claim keeps ticking. Nothing that reads the claim
                    // sees it there, so under a reach the sweep takes every
                    // entity but a player, or what rides one, standing in the
                    // copy's forced chunks at any height and left after the
                    // claim's sweep, each with what rides it, and counts each
                    // by type under "strays", which gate 9 reads as an escape.
                    // A tree holding a keyed entity is left to the listing of
                    // keys below, which lists it escaped. The planner gives a
                    // reach copy its forced chunks alone, so a stray is this
                    // copy's; at reach 0 the chunks are shared and the sweep
                    // looks at the claim alone, writing no "strays". The
                    // claim is empty by then: what the claim's discards made
                    // there, a chest cart's stacks, was emptied or taken by
                    // discardWithPassengers and counted under "made", so a
                    // stray stood outside the claim.
                    TreeMap<String, Integer> strays = null;
                    if (reach > 0) {
                        strays = new TreeMap<>();
                        AABB forced = new AABB((copy.reachBox.minX() >> 4) * 16.0, level.getMinY() - 64.0,
                                (copy.reachBox.minZ() >> 4) * 16.0, ((copy.reachBox.maxX() >> 4) + 1) * 16.0,
                                level.getMaxY() + 65.0, ((copy.reachBox.maxZ() >> 4) + 1) * 16.0);
                        for (Entity entity : new ArrayList<>(level.getEntities((Entity) null, forced,
                                e -> !(e instanceof Player)))) {
                            if (entity.isRemoved() || entity.isPassenger()) {
                                continue;
                            }
                            boolean holdsKey = copy.key(entity) != null;
                            for (Entity rider : entity.getIndirectPassengers()) {
                                holdsKey |= copy.key(rider) != null;
                            }
                            if (holdsKey) {
                                continue;
                            }
                            for (Entity gone : discardWithPassengers(entity, copy.made)) {
                                strays.merge(EntityType.getKey(gone.getType()).toString(), 1, Integer::sum);
                            }
                        }
                    }
                    // Every key still alive is listed first and only then
                    // discarded, so a keyed rider is listed whether its keyed
                    // vehicle's key sorts before its own or after.
                    // What the per-call guard took (D8) stays listed first.
                    if (copy.escaped == null) {
                        copy.escaped = new JsonArray();
                    }
                    List<Entity> escapes = new ArrayList<>();
                    for (Map.Entry<String, UUID> bound : copy.keys.entrySet()) {
                        Entity entity = copy.entity(bound.getKey());
                        if (entity != null) {
                            JsonObject escape = new JsonObject();
                            escape.addProperty("key", bound.getKey());
                            escape.add("cell", copy.cellOf(entity));
                            copy.escaped.add(escape);
                            escapes.add(entity);
                        }
                    }
                    for (Entity entity : escapes) {
                        if (!entity.isRemoved()) {
                            discardWithPassengers(entity, copy.made);
                        }
                    }
                    int alive = 0;
                    for (String key : copy.keys.keySet()) {
                        if (copy.entity(key) != null) {
                            alive++;
                        }
                    }
                    copy.swept = new JsonObject();
                    copy.swept.add("keyed", Contents.json(keyed));
                    copy.swept.add("fresh", Contents.json(fresh));
                    copy.swept.addProperty("alive", alive);
                    if (strays != null) {
                        copy.swept.add("strays", Contents.json(strays));
                    }
                    // What the copy's discards made, the end sweep's and the
                    // escape guard's (discardWithPassengers), written only
                    // where they made any; gate 9 refuses it.
                    if (!copy.made.isEmpty()) {
                        copy.swept.add("made", Contents.json(copy.made));
                    }
                }
            }
        }

        // S2 (D8), the escape guard, under "entities" only (its call is
        // guarded in call()): once a call, each keyed entity still alive is
        // found by its UUID, and one whose cell stands outside its copy's
        // claim (the box, its margin and the reach each way and up,
        // min(reach, 4) down: reachBox) is an "escaped" event of its key and
        // cell, joins the copy's escaped list with the tick, and is
        // discarded there and then with what rides it, as the end sweep
        // discards (discardWithPassengers): an escaped cart or mob would
        // otherwise tick beside the batch's other executions until this one
        // ended. Every key that stands outside is listed before any is
        // discarded, so a keyed rider is listed whichever way its key sorts
        // against its vehicle's, and a keyed rider whose own cell is still
        // inside goes with its vehicle and is listed with it, "riding" its
        // vehicle's key. A key is listed once: discarded, it reads
        // gone from then on, which is right, the copy having tripped. The
        // fresh entities a case makes have no key and are held to the claim
        // by what reads them -- count, snapshot {entities} and still
        // {entities} look inside the claim alone -- and by the end sweep.
        void escapes(long now) {
            for (Copy copy : copies) {
                if (!copy.stood || copy.keys.isEmpty()) {
                    continue;
                }
                List<Entity> outside = new ArrayList<>();
                for (String key : copy.keys.keySet()) {
                    Entity entity = copy.entity(key);
                    if (entity == null || copy.reachBox.isInside(entity.blockPosition())) {
                        continue;
                    }
                    escaped(copy, key, entity, null, now);
                    outside.add(entity);
                }
                // A keyed rider whose own cell is still inside the claim goes
                // with the vehicle that left it, so it is listed too, the
                // vehicle's key beside it as "riding", or its key would read
                // gone with nothing saying why.
                int vehicles = outside.size();
                for (int i = 0; i < vehicles; i++) {
                    Entity vehicle = outside.get(i);
                    for (Entity rider : vehicle.getIndirectPassengers()) {
                        String key = copy.key(rider);
                        if (key != null && !rider.isRemoved() && !outside.contains(rider)) {
                            escaped(copy, key, rider, copy.key(vehicle), now);
                            outside.add(rider);
                        }
                    }
                }
                for (Entity entity : outside) {
                    if (!entity.isRemoved()) {
                        discardWithPassengers(entity, copy.made);
                    }
                }
            }
        }

        // One key's escape: an "escaped" event of its key and cell, and an
        // entry of the copy's escaped with the tick; riding, where it is not
        // null, the key of the vehicle that took it out of the claim.
        void escaped(Copy copy, String key, Entity entity, String riding, long now) {
            JsonObject event = event(now, "escaped");
            event.addProperty("key", key);
            event.add("cell", copy.cellOf(entity));
            if (riding != null) {
                event.addProperty("riding", riding);
            }
            copy.events.add(event);
            if (copy.escaped == null) {
                copy.escaped = new JsonArray();
            }
            JsonObject escape = new JsonObject();
            escape.addProperty("key", key);
            escape.add("cell", copy.cellOf(entity));
            escape.addProperty("tick", now);
            if (riding != null) {
                escape.addProperty("riding", riding);
            }
            copy.escaped.add(escape);
        }

        // An entity and everything riding it, discarded, and the list of
        // what was: Entity.setRemoved only dismounts an entity's passengers
        // (javap 26.4), which would leave them in the level. A player riding
        // it is dismounted first, with whatever rides the player, and left to
        // release().
        //
        // A discard makes nothing (P-spike). Entity.discard removes with
        // RemovalReason.DISCARDED, built (destroy true, save false), so
        // shouldDestroy holds, and a chest or hopper minecart or a chest
        // boat drops what it holds as it goes: AbstractMinecartContainer
        // .remove and AbstractChestBoat.remove call ContainerEntity
        // .chestVehicleRemoved, which calls Containers.dropContents where
        // shouldDestroy and the entity_drops rule, which the bench keeps on,
        // both hold (javap 26.4). P-spike's chest cart of 1,727 ingots, swept
        // at rest in its claim, left about 100 item entities where the claim
        // had just been swept, which the forced margin's pass then counted
        // as strays and gate 9 read as an escape. So each ContainerEntity of
        // a tree is emptied before any of it is discarded
        // (clearChestVehicleContent: its loot table unpacked, then its stacks
        // cleared). Other discards make things too -- a leashed boat drops
        // its lead (AbstractBoat.remove), a mob under oozing or infested
        // makes slimes or silverfish (LivingEntity.remove calls
        // triggerOnDeathMobEffects under DISCARDED as under KILLED) -- so
        // whatever is new within MADE_REACH of a round's discards once they
        // are done is theirs: discarded the same way in the next round, up to
        // MADE_ROUNDS rounds and then once more without a look, and counted
        // by type into made, which the copy's sweep writes under "made" and
        // gate 9 refuses, never under keyed, fresh or strays. Nothing ticks
        // between the look before a round and the look after it, so what is
        // new was made by the round. A player is never made or taken.
        static final double MADE_REACH = 2.0;
        static final int MADE_ROUNDS = 8;

        static List<Entity> discardWithPassengers(Entity entity, TreeMap<String, Integer> made) {
            Level level = entity.level();
            List<Entity> gone = tree(entity);
            List<Entity> batch = gone;
            for (int round = 0; !batch.isEmpty(); round++) {
                if (round > 0) {
                    for (Entity each : batch) {
                        made.merge(EntityType.getKey(each.getType()).toString(), 1, Integer::sum);
                    }
                }
                if (round > MADE_ROUNDS) {
                    discardEach(batch);
                    break;
                }
                AABB around = null;
                for (Entity each : batch) {
                    AABB box = each.getBoundingBox();
                    around = around == null ? box : around.minmax(box);
                }
                around = around.inflate(MADE_REACH);
                Set<Entity> before = Collections.newSetFromMap(new IdentityHashMap<>());
                before.addAll(level.getEntities((Entity) null, around, e -> true));
                discardEach(batch);
                List<Entity> next = new ArrayList<>();
                Set<Entity> seen = Collections.newSetFromMap(new IdentityHashMap<>());
                for (Entity found : level.getEntities((Entity) null, around,
                        e -> !before.contains(e) && !(e instanceof Player))) {
                    Entity root = found.getRootVehicle();
                    if (found.isRemoved() || root instanceof Player || !seen.add(root)) {
                        continue;
                    }
                    next.addAll(tree(root));
                }
                batch = next;
            }
            return gone;
        }

        // An entity and everything riding it but a player, the entity
        // first; a player riding any of it is dismounted first, with
        // whatever rides the player.
        static List<Entity> tree(Entity entity) {
            List<Entity> riders = new ArrayList<>();
            entity.getIndirectPassengers().forEach(riders::add);
            for (Entity rider : riders) {
                if (rider instanceof Player) {
                    rider.stopRiding();
                }
            }
            List<Entity> gone = new ArrayList<>();
            entity.getIndirectPassengers().forEach(gone::add);
            gone.removeIf(rider -> rider instanceof Player || rider.isRemoved());
            gone.add(0, entity);
            return gone;
        }

        // Each of a tree discarded, every container among it emptied first,
        // so its discard drops nothing.
        static void discardEach(List<Entity> tree) {
            for (Entity each : tree) {
                if (each instanceof ContainerEntity container) {
                    container.clearChestVehicleContent();
                }
            }
            for (Entity each : tree) {
                each.discard();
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
            for (Iterator<Sampled> iterator = samplers.iterator(); iterator.hasNext(); ) {
                Sampled sampler = iterator.next();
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
                // H1: the box grown by the reach, and its chunks, under
                // "reach" only; at reach 0 the claim is the box.
                if (reach > 0) {
                    this.reachBox = new BoundingBox(box.minX() - reach, box.minY() - Math.min(reach, 4),
                            box.minZ() - reach, box.maxX() + reach, box.maxY() + reach, box.maxZ() + reach);
                    for (int cx = reachBox.minX() >> 4; cx <= reachBox.maxX() >> 4; cx++) {
                        for (int cz = reachBox.minZ() >> 4; cz <= reachBox.maxZ() >> 4; cz++) {
                            reachChunks.add(ChunkPos.pack(cx, cz));
                        }
                    }
                } else {
                    this.reachBox = box;
                }
            }

            // ---- H1: the copy's entities, its reach and its player.

            // The box grown by the plan's reach (the box itself at reach 0),
            // and the chunks under it (none listed at reach 0, whose chunks
            // are the copy's own).
            final BoundingBox reachBox;
            final List<Long> reachChunks = new ArrayList<>();
            // Keys bound to the level's UUIDs, and back (D1).
            final TreeMap<String, UUID> keys = new TreeMap<>();
            final Map<UUID, String> keyOf = new HashMap<>();
            // What the end sweep found, null where it did not run (D7).
            JsonObject swept;
            // What the copy's discards made (discardWithPassengers), by type.
            final TreeMap<String, Integer> made = new TreeMap<>();
            JsonArray escaped;
            // How many of the copy's events carry the clock (D15).
            int stamped;
            // The copy's mock player and where it stands.
            ServerPlayer player;
            BlockPos stand;

            void bind(String key, Entity entity) {
                keys.put(key, entity.getUUID());
                keyOf.put(entity.getUUID(), key);
            }

            // A key's entity, or null where it is gone or removed: never a
            // fault.
            Entity entity(String key) {
                UUID uuid = keys.get(key);
                if (uuid == null) {
                    return null;
                }
                Entity entity = level.getEntity(uuid);
                return entity == null || entity.isRemoved() ? null : entity;
            }

            String key(Entity entity) {
                return keyOf.get(entity.getUUID());
            }

            // An entity's cell less the copy's origin.
            JsonArray cellOf(Entity entity) {
                return array(entity.blockPosition().subtract(origin));
            }

            JsonArray cellOf(BlockPos pos) {
                return array(pos.subtract(origin));
            }

            // D1: every entity but a player in the copy's box as placed, keyed
            // placed:<x>,<y>,<z>:<type> by its cell less the origin, a second
            // of one type in one cell #2, a third #3, in Entity.getId order,
            // the order the level made them.
            void bindPlaced() {
                List<Entity> found = new ArrayList<>(level.getEntities((Entity) null, AABB.of(box),
                        e -> !(e instanceof Player)));
                found.sort(Comparator.comparingInt(Entity::getId));
                Map<String, Integer> seen = new HashMap<>();
                for (Entity entity : found) {
                    BlockPos cell = entity.blockPosition().subtract(origin);
                    String base = "placed:" + cell.getX() + "," + cell.getY() + "," + cell.getZ() + ":"
                            + EntityType.getKey(entity.getType());
                    int n = seen.merge(base, 1, Integer::sum);
                    bind(n == 1 ? base : base + "#" + n, entity);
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
                // Under "entities" only, so a case that names no plan field
                // is recorded as before: an unplanned copy keys nothing.
                if (planEntities) {
                    JsonObject bound = new JsonObject();
                    keys.forEach((key, uuid) -> bound.addProperty(key, uuid.toString()));
                    json.add("keys", bound);
                    if (swept != null) {
                        json.add("swept", swept);
                    }
                    if (escaped != null) {
                        json.add("escaped", escaped);
                    }
                }
                return json;
            }
        }

        // Some cells of one copy, read every so many ticks from the step that
        // starts it until its ticks are up: a row at start + k * every for
        // every k that stays within them, the start's own among them.
        //
        // H1 (D16): Sampled is what the pump asks of any sampler, the
        // cell sampler below and the entity sampler; nothing of the cell
        // sampler's rows or record moved.
        abstract class Sampled {
            final int every;
            final long start;
            final long last;
            final JsonObject json = new JsonObject();

            Sampled(int every, long start, long end) {
                this.every = every;
                this.start = start;
                this.last = start + (end - start) / every * every;
            }

            abstract void row(long tick);

            // Whether the last row's tick has come: asked at every call, not
            // only at a row's, so it is the last row's tick that decides.
            boolean over(long tick) {
                return tick >= last;
            }
        }

        final class Sampler extends Sampled {
            final List<BlockPos> cells = new ArrayList<>();
            final Map<String, Integer> palette = new HashMap<>();
            final JsonArray names = new JsonArray();
            final JsonArray rows = new JsonArray();

            Sampler(Copy copy, JsonArray at, int every, long start, long end) {
                super(every, start, end);
                for (JsonElement cell : at) {
                    cells.add(copy.world(cell));
                }
                json.addProperty("every", every);
                json.add("cells", at);
                json.add("palette", names);
                json.add("rows", rows);
            }

            @Override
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
        }

        // D16: one entity, by its key, a row every "every" ticks from the
        // step: [tick, cx, cy, cz, "x", "y", "z", "speed"], the cell and the
        // position less the copy's origin and the horizontal speed, the
        // doubles as Double.toString, then one 0 or 1 a memory of "brain"
        // (Brain.hasMemoryValue) and a flag of "flags" ("panic",
        // Brain.isActive(Activity.PANIC); "sleeping",
        // LivingEntity.isSleeping). It ends when its ticks are up or its
        // entity is gone, "gone" then the tick it was found gone. An entity
        // that is no LivingEntity, asked of a brain or a flag, is a fault of
        // the step, and its bits are null.
        final class EntitySampler extends Sampled {
            final Copy copy;
            final String key;
            final List<MemoryModuleType<?>> memories;
            final List<String> flags = new ArrayList<>();
            final JsonArray rows = new JsonArray();
            boolean gone;
            boolean faulted;

            EntitySampler(Copy copy, JsonObject step, int every, long start, long end) {
                super(every, start, end);
                this.copy = copy;
                this.key = step.get("entity").getAsString();
                this.memories = memories(step);
                if (step.has("flags")) {
                    for (JsonElement flag : step.getAsJsonArray("flags")) {
                        flags.add(flag.getAsString());
                    }
                }
                json.addProperty("entity", key);
                json.addProperty("every", every);
                if (step.has("brain")) {
                    json.add("brain", step.get("brain"));
                }
                if (step.has("flags")) {
                    json.add("flags", step.get("flags"));
                }
                json.add("rows", rows);
            }

            @Override
            void row(long tick) {
                if (!copy.keys.containsKey(key)) {
                    // The spike check's finding 2: never bound is a fault, not gone.
                    if (!gone) {
                        gone = true;
                        json.addProperty("unbound", key);
                        fault("sample " + key + ": copy " + copy.label + ": the key was never bound (its keys: "
                                + copy.keys.keySet() + ")");
                    }
                    return;
                }
                Entity entity = copy.entity(key);
                if (entity == null) {
                    gone = true;
                    json.addProperty("gone", tick);
                    return;
                }
                JsonArray row = new JsonArray();
                row.add(tick);
                BlockPos cell = entity.blockPosition().subtract(copy.origin);
                row.add(cell.getX());
                row.add(cell.getY());
                row.add(cell.getZ());
                Vec3 at = entity.position();
                row.add(Double.toString(at.x - copy.origin.getX()));
                row.add(Double.toString(at.y - copy.origin.getY()));
                row.add(Double.toString(at.z - copy.origin.getZ()));
                Vec3 motion = entity.getDeltaMovement();
                row.add(Double.toString(Math.sqrt(motion.x * motion.x + motion.z * motion.z)));
                if (!memories.isEmpty() || !flags.isEmpty()) {
                    if (entity instanceof LivingEntity living) {
                        for (MemoryModuleType<?> memory : memories) {
                            row.add(living.getBrain().hasMemoryValue(memory) ? 1 : 0);
                        }
                        for (String flag : flags) {
                            boolean on = flag.equals("panic") ? living.getBrain().isActive(Activity.PANIC)
                                    : living.isSleeping();
                            row.add(on ? 1 : 0);
                        }
                    } else {
                        for (int i = 0; i < memories.size() + flags.size(); i++) {
                            row.add(JsonNull.INSTANCE);
                        }
                        if (!faulted) {
                            faulted = true;
                            fault("sample " + key + ": copy " + copy.label + ": a "
                                    + EntityType.getKey(entity.getType()) + " is no LivingEntity, and has no brain");
                        }
                    }
                }
                rows.add(row);
            }

            @Override
            boolean over(long tick) {
                return gone || tick >= last;
            }
        }
    }
}
