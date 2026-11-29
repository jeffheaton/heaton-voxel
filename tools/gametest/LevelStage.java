import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.border.WorldBorder;

/**
 * The level stage's execution in the bench's test server: the sweep kind
 * asks, which tools/gametest/Bench.java hands here by name
 * (Execution.levelStage), and which tools/probe_level.py writes and reads.
 *
 * Each case of the sweep is an exchange: a directory the tool wrote, as
 * tools/probe_redstone.py's write_exchange writes one (states.txt,
 * cases.tsv, tiles.tsv, premises.txt, level.txt, virtual.txt), and the
 * dimension its level is. Each is asked by RedstoneProbe.serve
 * (tools/gametest/RedstoneProbe.java), once a call, a call a tick, until it
 * has answered: every case placed in the dimension's own level as an
 * offline write, asked and cleared inside one call, so no level tick runs
 * while a case stands; a case of a virtual sweep placed nowhere.
 *
 * Call by call: the first finds the site -- the test's own origin plus
 * (48, 0, 48) at y 200, the box its center and SITE_REACH either way --
 * where an exchange places a case, and forces the box's chunks by ticket;
 * the next ones await those chunks loaded, within SITE_SECONDS of wall
 * clock, never a tick count, then hold every cell of the box to be air;
 * then each call serves the exchange at hand. The answers are one an
 * exchange, in input order: the level's own floor, top and border, the
 * count of block states the game has, the cases answered, the questions
 * asked through the recorder and of the level itself, and what was thrown
 * (null for nothing). The site and the seconds go in the result's header,
 * never in an answer: the runner draws a test's origin afresh each launch.
 *
 * Nothing here bootstraps the game: this class is first loaded inside a
 * test function, after the server has bootstrapped.
 */
public class LevelStage {
    /** A sweep kind this file answers, or null, which the driver refuses by
     * name. */
    public static Bench.Execution create(String kind, Bench.Input input, GameTestHelper helper,
                                         Path out, int run) {
        return kind.equals("asks") ? new Asks(input, helper, out, run) : null;
    }

    /** Kind asks: every exchange of the input asked inside the server. */
    static final class Asks extends Bench.Execution {
        /** The site's offset from the test's origin, and its height. */
        static final int SITE_OFFSET = 48;
        static final int SITE_Y = 200;
        /** The site box reaches this far from its center on every axis. */
        static final int SITE_REACH = 20;
        /** How long the site's chunks may take to load, in seconds. */
        static final double SITE_SECONDS = 60;
        /** At most this many placed cases, or virtual ones, a call. */
        static final int PLACED = 256;
        static final int VIRTUAL = 4096;

        final List<String> names = new ArrayList<>();
        final List<Path> dirs = new ArrayList<>();
        final List<String> dimensions = new ArrayList<>();
        final JsonArray answers = new JsonArray();
        BlockPos site;
        final List<Long> awaited = new ArrayList<>();
        boolean ready;
        int current;
        int states;

        Asks(Bench.Input input, GameTestHelper helper, Path out, int run) {
            super(input, helper, out, run);
        }

        @Override
        void begin() {
            try {
                for (JsonElement element : list(input.json, "cases")) {
                    JsonObject given = object(element, "a case");
                    names.add(string(given, "name"));
                    dirs.add(Path.of(string(given, "dir")));
                    dimensions.add(string(given, "dimension"));
                }
            } catch (IllegalArgumentException error) {
                fault("input: " + error.getMessage());
                finish();
                return;
            }
            for (Block block : BuiltInRegistries.BLOCK)
                states += block.getStateDefinition().getPossibleStates().size();
            String own = level.dimension().identifier().toString();
            for (int i = 0; i < dirs.size(); i++) {
                boolean places;
                try {
                    places = places(dirs.get(i));
                } catch (IOException error) {
                    fault("the exchange " + names.get(i) + " cannot be read: " + error);
                    finish();
                    return;
                }
                if (!places) continue;
                if (!dimensions.get(i).equals(own)) {
                    fault("the exchange " + names.get(i) + " places its cases in "
                          + dimensions.get(i) + ", and the site is in " + own);
                    finish();
                    return;
                }
                if (site == null) {
                    BlockPos origin = helper.absolutePos(BlockPos.ZERO);
                    site = new BlockPos(origin.getX() + SITE_OFFSET, SITE_Y,
                                        origin.getZ() + SITE_OFFSET);
                    for (int cx = (site.getX() - SITE_REACH) >> 4;
                         cx <= (site.getX() + SITE_REACH) >> 4; cx++)
                        for (int cz = (site.getZ() - SITE_REACH) >> 4;
                             cz <= (site.getZ() + SITE_REACH) >> 4; cz++) {
                            long chunk = ChunkPos.pack(cx, cz);
                            acquire(chunk);
                            awaited.add(chunk);
                        }
                }
            }
            result.add("site", site == null ? null : cell(site));
        }

        /** Whether an exchange holds a case of a sweep virtual.txt does not
         * name: a case placed at the site. */
        static boolean places(Path dir) throws IOException {
            Set<String> virtual = new HashSet<>();
            Path named = dir.resolve("virtual.txt");
            if (Files.exists(named))
                for (String line : Files.readAllLines(named, StandardCharsets.UTF_8))
                    if (!line.isEmpty()) virtual.add(line);
            for (String line : Files.readAllLines(dir.resolve("cases.tsv"), StandardCharsets.UTF_8)) {
                if (line.isEmpty()) continue;
                if (!virtual.contains(line.substring(0, Math.max(0, line.indexOf('\t')))))
                    return true;
            }
            return false;
        }

        static JsonArray cell(BlockPos pos) {
            JsonArray out = new JsonArray();
            out.add(pos.getX());
            out.add(pos.getY());
            out.add(pos.getZ());
            return out;
        }

        @Override
        void call(long tick) {
            if (!ready) {
                for (long chunk : awaited) {
                    if (level.getChunkSource().getChunkNow(ChunkPos.getX(chunk), ChunkPos.getZ(chunk)) != null)
                        continue;
                    if (seconds() > SITE_SECONDS) {
                        fault("the site's chunk " + ChunkPos.getX(chunk) + "," + ChunkPos.getZ(chunk)
                              + " was not loaded within " + (int) SITE_SECONDS + " s");
                        finish();
                    }
                    return;
                }
                if (site != null) {
                    int held = 0;
                    for (BlockPos pos : BlockPos.betweenClosed(site.offset(-SITE_REACH, -SITE_REACH, -SITE_REACH),
                                                               site.offset(SITE_REACH, SITE_REACH, SITE_REACH)))
                        if (!level.getBlockState(pos).isAir()) held++;
                    if (held > 0) {
                        fault("the site at " + site.getX() + "," + site.getY() + "," + site.getZ()
                              + " is not air: " + held + " cells hold a block");
                        finish();
                        return;
                    }
                }
                ready = true;
                result.addProperty("ready_seconds", seconds());
            }
            if (current >= dirs.size()) {
                finish();
                return;
            }
            ServerLevel real = null;
            String error = null;
            boolean done;
            try {
                real = level.getServer().getLevel(ResourceKey.create(Registries.DIMENSION,
                        Identifier.parse(dimensions.get(current))));
                if (real == null)
                    throw new IllegalStateException("the server has no level " + dimensions.get(current));
                done = RedstoneProbe.serve(real, site, dirs.get(current), PLACED, VIRTUAL);
            } catch (Throwable thrown) {
                Throwable cause = thrown;
                while (cause instanceof java.lang.reflect.InvocationTargetException && cause.getCause() != null)
                    cause = cause.getCause();
                error = cause.getMessage() != null ? cause.getMessage() : cause.toString();
                fault("the exchange " + names.get(current) + ": " + error);
                done = true;
            }
            if (!done) return;
            answers.add(answer(current, real, error));
            current++;
            if (current >= dirs.size()) finish();
        }

        JsonObject answer(int at, Level real, String error) {
            JsonObject json = new JsonObject();
            json.addProperty("name", names.get(at));
            json.addProperty("dimension", dimensions.get(at));
            if (real == null) {
                json.add("floor", null);
                json.add("top", null);
                json.add("border", null);
            } else {
                json.addProperty("floor", real.getMinY());
                json.addProperty("top", real.getMaxY());
                WorldBorder border = real.getWorldBorder();
                JsonArray figures = new JsonArray();
                figures.add(border.getCenterX());
                figures.add(border.getCenterZ());
                figures.add(border.getSize());
                json.add("border", figures);
            }
            json.addProperty("states", states);
            json.addProperty("cases", RedstoneProbe.servedCases);
            json.addProperty("asks", RedstoneProbe.servedAsks);
            json.addProperty("real", RedstoneProbe.servedReal);
            json.addProperty("error", error);
            return json;
        }

        @Override
        void complete() {
            // Whatever was not answered, because the execution stopped
            // short, answers nothing: the tool names the case missing.
            result.addProperty("seconds", seconds());
            result.add("answers", answers);
        }
    }
}
