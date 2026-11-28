#!/usr/bin/env python3
"""Ask the game's own redstone code what craft's static model answers, and
vendor the cases where they agree, or nothing.

``heaton_voxel.craft.redstone`` ports the game's signal code for nine
families -- dust, the repeater, the two redstone torches, the lamp, the
lever, the comparator, the hopper, and the dispenser with the dropper --
and the rest of five containers (the chest, the barrel and the three
furnaces) line by line, with the arithmetic a comparator reads a container
by, and a port is only a reading of the bytecode. This asks the bytecode
itself. It runs a single Java source file against the installed jar,
through the launcher's own runtime (a full JDK), with no server: the getter
stage, which asks the game's code over a level holding nothing but the
case.

**The grid level.** The questions take a ``Level`` -- the wire's target
strength, a diode's input, a torch's, every ``neighborChanged`` -- and no
server makes one. So the Java generates a subclass of ``Level`` at run time
(``java.lang.classfile``), allocates it without running any constructor,
and overrides every method of ``Level`` it may -- public or protected,
neither static nor final, its own or an interface's -- but the default
methods of ``SignalGetter``, ``BlockGetter`` and ``LevelHeightAccessor``,
which are the game's own code under test: 224 in 26.3, and the run says how
many. Each override hands its name and
arguments to one method that answers blocks out of a grid (air elsewhere),
a few fixed facts -- not the client, the vanilla feature set, a floor of
-64 and a height of 384, a tick list that has nothing scheduled -- records
the writes an update makes (``set``, ``tick``, ``remove``) without making
them, and throws on anything else. A method that reads more of a world than
the grid answers therefore refuses the run, naming itself: the premise is
checked on every question, never assumed. ``fixtures/redstone.json`` records
it (``stages.getter.level`` is ``"grid"``), and phase 3 re-asks a sample of
the ``update`` sweep inside the test server.

Two answers reach past the blocks. ``getBlockEntity`` answers the block
entity of a case's tile: a case holding block entities carries the tag of
each (its ``tiles``, sent in ``tiles.tsv`` as the game's ``Tag.toString()``
writes them and parsed by its ``TagParser``), and before each question the
Java makes every one afresh with the game's own ``BlockEntity.loadStatic``
and gives it the grid as its level, as ``LevelChunk.setBlockEntity`` does
for a block entity it adds (javap, 26.3), so a question that changes one
leaves the next one's as given, and what a block entity reads of its level
meets the same refusal. A tile ``loadStatic`` makes nothing of refuses the
run, naming the case and the cell. The item components are bound first, as
a server binds them on start, so a stack in a tag loads with its item's
components. And the entity queries -- ``getEntitiesOfClass`` with or without
a predicate, and ``getEntities`` by an entity -- answer no entity and are
recorded: an answer whose question made any ends with ``+saw:<kind>@x,y,z``
for each distinct one, the kind the class's simple name (``Entity`` for
``getEntities``) and the cell the floor of the low corner of the box asked
over, sorted by kind and then by the numbers as numbers, so the model is
held to asking for entities exactly where the game does. A type test is no
read, so the guard cannot see one: the grid is never a ``ServerLevel``, and
where the game's code asks whether its level is one it answers as it would
for any other level. So every question here was read for such tests (javap,
26.3), and what they reach moves no answer asked:

* a dust's, a repeater's or a comparator's ``neighborChanged`` that finds it
  cannot survive calls ``Block.dropResources`` before it removes the block,
  and each overload they call makes and spawns the block's drops only on a
  ``ServerLevel``: drops are entities, which no answer records, and the
  ``remove`` recorded follows either way;
* every read of a container's slots passes
  ``RandomizableContainer.unpackLootTable`` (through ``getItem``), whose
  tests of a server stand behind a loot table no tile carries -- and with
  one, it would ask the grid for its server, which refuses the run;
* ``AbstractFurnaceBlock.createFurnaceTicker`` gives no ticker to a level
  that is no ``ServerLevel``, so a furnace, a smoker or a blast furnace is
  never asked ``ticks``: the model's true for them is held by the premises
  (the three ``getTicker`` s and ``createFurnaceTicker``) and by the game's
  test server, never by the grid;
* a copper bulb's ``neighborChanged`` and ``onPlace`` test for one, and no
  question asks a bulb for an update: a sweep that asks updates asks them
  of its center, a block of the families or the containers, or of those
  cells of a settle circuit, and no hand case asks one; a detector rail's
  updates read only ``isClientSide``, which the grid answers, and a beehive
  tests for one only in ``useItemOn`` and ``playerWillDestroy``, which no
  question calls;
* the wire's ``ExperimentalRedstoneWireEvaluator`` tests for one, and it
  runs only where ``redstone_experiments`` is enabled, which the grid's
  vanilla feature set is not.

**The questions** are tokens (``fixtures/redstone_cases.py``, ``KINDS``):
each local-power method of ``SignalGetter``, a block state's own signals,
the wire's private ``getConnectionState`` and ``getConnectingSide``, its
evaluator's target and incoming strength, a diode's input, side input, lock
and priority, what feeds a torch or a lamp, ``canSurvive``, a shape update
from each side and a neighbor update; and of the items, a comparator's
output, whether it turns on, the output its block entity stores and its
tick (``calculateOutputSignal``, ``shouldTurnOn``, ``getOutputSignal``,
``refreshOutputState``), a block's analog signal, whether a block entity
ticks on its own, and the container a hopper finds there
(``HopperBlockEntity.getContainerAt``). The model answers each through
``fixtures.redstone_cases.answer``, the one dispatcher the tests read the
committed sample through too, a question that can make an entity query
(``redstone_cases.SEEING``) over a view that records where it asks.
``RedstoneWireBlock.getBlockSignal``, which lowers the wire's
``shouldSignal`` while it asks, is asked as the game asks it, and the guard
is checked after every question and every throw: a guard left down refuses
the run.

**The sweeps**, generated in Python from ``noise.cell_hash`` keyed on the
case, the draw and the sweep (``SEED``), so every run asks the same cases:

* ``hand`` -- 40 cases a person wrote down with the answers expected
  (``_hand_list``), each beside its twin, held to the game as well as to the
  model;
* ``wire_shape`` -- 19,081 dust neighborhoods: every placement of the side
  pool by what lies over and under it and over the dust, every pattern of
  the four sides' joins against every stored pattern, and 4,096 drawn;
* ``signal`` -- 8,192 balls of radius 3 drawn from the signal pool, every
  local-power question asked at the center;
* ``update`` -- 16,384 cells of the five families, each on a footing drawn
  80% of the time from blocks that hold it, every shape and neighbor update
  and its family's inputs asked;
* ``settle`` -- 512 circuits from a grammar that is feed-forward by
  construction (levers, dust runs, repeaters either way, torch inverters,
  climbs onto stone and glass, lamps tapped beside a line and at the end of
  a spur), so each has one fixed point. The model settles each at rest and
  again with each lever thrown, and the game is asked whether every family
  cell of each configuration is at rest; a twin of each thrown
  configuration, its end lamp flipped, must not be.

And five that ask of the items, each case of them carrying a tile for every
block it holds that holds a block entity -- the game's own level makes one
fresh where none is stored, which the grid would answer none, so no case
asks what only the grid would answer:

* ``hand_items`` -- 76 cases written down with the answers expected
  (``_hand_item_list``): the hopper locking and ticking, the dispenser and
  the dropper firing at their cell or the cell above, what the game loads of
  a container's ``Items`` and what a comparator reads of it, float32 and all,
  the chest's rule -- blocked, double, its right half first -- its pairing
  condition by condition at each facing, and the container a hopper finds;
* ``analog`` -- 4,096 comparators, each any of its states and outputs,
  reading a container with a fill, a chest alone, double or blocked, a state
  read by its state alone, a copper bulb, or past a conductor, its sides
  drawn; asked everything a comparator works out, and the analog signal of
  what it reads;
* ``item_update`` -- 4,096 cells of the four families and the containers
  judged at rest, each in a ball drawn from the signal pool with the
  containers and the analog blocks beside it; every shape and neighbor
  update and each one's inputs asked, a chest's neighbors drawn by how they
  stand to it, a furnace never asked ``ticks``;
* ``containers`` -- 2,048 cells of a container, a composter, a chest half
  beside a partner that pairs or fails on one condition, stone or air;
  asked the container a hopper finds there;
* ``item_settle`` -- 256 circuits from the settle grammar with four stages
  more (a comparator in the line, a comparator tapped beside a run of dust
  reading a chest, a run of dust over a hopper, a dropper at the end),
  settled as the settle sweep's are, their comparators' outputs carried in
  their tiles; every cell of the families and the containers judged at rest
  asked its updates and a comparator its tick, where the game must find
  each at rest -- a comparator in subtract mode with equal inputs may
  schedule one lone tick that changes nothing -- and a twin's flipped lamp
  or dropper not.

**Agreement or nothing.** Every answer of every case is compared token for
token (gate 1); the first 20 disagreements are printed with the case's
cells, and nothing is written (exit 1). So are (gate 2) a hand case whose
stated answer the game does not give, a configuration the model settled
that the game does not find at rest, and a twin the game finds at rest;
and (gate 3) an analog answer of a committed case, of a container a
comparator reads by the formula alone, that the formula over the case's
tile as the game loads it does not give -- the arithmetic held to the game
apart from the comparator that reads it. A refusal of the game side -- a
read of the world, a lowered guard, a state the game does not have, a tile
its loader makes nothing of -- or a failed run writes nothing either (exit
2). Only after a full agreement is the committed sample composed: the
lowest-index case of every stratum of each sweep, then cases in index order
up to the sweep's cap, read back through
``fixtures.redstone_cases.read_redstone``, answered again and composed
again byte for byte, and written atomically.

**The phase 1 sweeps stand as committed** (gate 4). While the game asked is
the one the fixture the run would replace was asked of (``--out``,
``fixtures/redstone.json`` unless told), each of the five sweeps must come
out as that fixture holds it -- its record (seed, counts, the ``inputs`` and
``answers`` digests, strata) and every committed case read back -- or
nothing is written (exit 1), the sweep and the first thing that parted
named. They classify their cells by :data:`PHASE1_FAMILIES`, the six classes
the model judged when they were written, never by the model's growing
``redstone.FAMILIES``, so a family the model gains moves none of them. A
fixture there of another game holds nothing (a new game may move any
answer), and neither does no fixture; one that cannot be read, or that is
the game's own and does not read back, refuses the run, since a gate that
passed over it would say the sweeps held when nothing was compared.
``--check`` runs every gate and stops before writing (exit 0).

**Premises.** Each ported method's bytecode, rendered symbolically, is
digested and compared with the committed fixture's, and every change is
printed: informational, never a gate -- the sweep is the gate.

Usage::

    python tools/probe_redstone.py --version 26.3 [--check]

The game asked must be the one the generated tables were written from: the
block facts and the item registry, which sizes every stack the sweeps
draw; run ``probe_block_shapes.py`` and ``generate_item_registry.py`` for a
new game first. It writes ``fixtures/redstone.json`` and nothing else; the
game writes its ``logs/`` into the temporary directory it runs in.
"""

from __future__ import annotations

import argparse
import bisect
import functools
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from types import MappingProxyType
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.nbt import NBTError, TagCompound, atomic_write  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView, loads_as, stored_items  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    DATA_VERSION,
    FACES,
    GAME_VERSION,
    WIRE_SIDES,
    block_entity_of,
    classes_of,
    facts,
    footing,
    mechanics,
)
from heaton_voxel.craft.block_registry import properties_of  # noqa: E402
from heaton_voxel.craft.noise import cell_hash  # noqa: E402
from fixtures import block_analog, block_mechanics, block_shapes, machine_facts  # noqa: E402
from fixtures.redstone_cases import (  # noqa: E402
    FIXTURE_REDSTONE,
    HAND_SWEEPS,
    KINDS,
    SETTLE_SWEEPS,
    SWEEPS,
    Case,
    Redstone,
    answers,
    answers_line,
    digest,
    inputs_line,
    read_redstone,
    state_text,
    tile_items,
)
from generate_block_defaults import JRE, game_classpath  # noqa: E402

# The Java half, a raw string so that its escapes stay Java's.
PROBE = r"""import java.io.BufferedWriter;
import java.io.IOException;
import java.io.InputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.lang.classfile.ClassFile;
import java.lang.classfile.ClassModel;
import java.lang.classfile.CodeElement;
import java.lang.classfile.CodeModel;
import java.lang.classfile.Instruction;
import java.lang.classfile.Label;
import java.lang.classfile.MethodModel;
import java.lang.classfile.TypeKind;
import java.lang.classfile.instruction.BranchInstruction;
import java.lang.classfile.instruction.ConstantInstruction;
import java.lang.classfile.instruction.FieldInstruction;
import java.lang.classfile.instruction.IncrementInstruction;
import java.lang.classfile.instruction.InvokeDynamicInstruction;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.classfile.instruction.LabelTarget;
import java.lang.classfile.instruction.LoadInstruction;
import java.lang.classfile.instruction.LookupSwitchInstruction;
import java.lang.classfile.instruction.NewMultiArrayInstruction;
import java.lang.classfile.instruction.NewObjectInstruction;
import java.lang.classfile.instruction.NewPrimitiveArrayInstruction;
import java.lang.classfile.instruction.NewReferenceArrayInstruction;
import java.lang.classfile.instruction.StoreInstruction;
import java.lang.classfile.instruction.SwitchCase;
import java.lang.classfile.instruction.TableSwitchInstruction;
import java.lang.classfile.instruction.TypeCheckInstruction;
import java.lang.constant.ClassDesc;
import java.lang.constant.ConstantDescs;
import java.lang.constant.MethodTypeDesc;
import java.lang.invoke.MethodHandles;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.component.DataComponentInitializers;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.data.registries.VanillaRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.TagParser;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.util.RandomSource;
import net.minecraft.world.CompoundContainer;
import net.minecraft.world.Container;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.SignalGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ComparatorBlock;
import net.minecraft.world.level.block.DiodeBlock;
import net.minecraft.world.level.block.RedstoneTorchBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.block.state.properties.RedstoneSide;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.ticks.LevelTickAccess;
import net.minecraft.world.ticks.TickPriority;

/**
 * Asks the game's own redstone code the probe's questions, over grids of
 * blocks with nothing else of a world: tools/probe_redstone.py writes the
 * questions, this answers them, and the Python compares the answers with
 * craft.redstone's.
 *
 * The grid is a Level subclass generated here at run time, allocated
 * without its constructor, that answers its blocks, the block entities the
 * game's own BlockEntity.loadStatic makes from each case's tiles, every
 * entity query with none (recording where it was asked) and a few fixed
 * facts, and throws on every other read; so a method that reads anything
 * else of a world refuses the run, naming itself. Arguments: the exchange
 * directory (states.txt, cases.tsv, tiles.tsv, premises.txt in;
 * answers.tsv and premises.tsv out, or answers.tsv.failed and exit 3).
 */
public class RedstoneProbe {
    /** A read of the grid level that it does not answer. */
    static final class WorldRead extends RuntimeException {
        WorldRead(String what) {
            super("the grid level was asked " + what + ", which it does not answer: "
                  + "the getter stage answers blocks, their block entities and "
                  + "entity queries alone");
        }
    }

    /** What the grid level answers by name; anything else is a WorldRead. */
    static final Set<String> ANSWERED = Set.of(
        "getBlockState", "getFluidState", "getBlockEntity", "isClientSide",
        "enabledFeatures", "getMinY", "getHeight", "getBlockTicks",
        "scheduleTick", "setBlock", "removeBlock", "destroyBlock",
        "updateNeighborsAt", "updateNeighborsAtExceptFromFacing",
        "neighborChanged", "getEntitiesOfClass", "getEntities");

    /** The entity queries answered, by name and descriptor: every other
     * overload of these names (getEntities by an EntityTypeTest, say) is a
     * WorldRead like any read the grid does not answer. */
    static final Set<String> ENTITY_QUERIES = Set.of(
        "getEntitiesOfClass(Ljava/lang/Class;Lnet/minecraft/world/phys/AABB;)Ljava/util/List;",
        "getEntitiesOfClass(Ljava/lang/Class;Lnet/minecraft/world/phys/AABB;"
            + "Ljava/util/function/Predicate;)Ljava/util/List;",
        "getEntities(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/AABB;"
            + "Ljava/util/function/Predicate;)Ljava/util/List;");

    /** The interfaces whose default methods are the game's code under test. */
    static final Set<Class<?>> UNDER_TEST = Set.of(
        SignalGetter.class, BlockGetter.class, LevelHeightAccessor.class);

    static Map<BlockPos, BlockState> cells = new HashMap<>();
    static BlockState air;
    static BlockPos asked;
    static final List<String> writes = new ArrayList<>();
    static Object ticks;
    static RandomSource random;

    /** A block entity of a case as tiles.tsv gives it: its cell, its tag as
     * the game parsed it, and the text it was parsed from. */
    record Tile(BlockPos pos, CompoundTag tag, String text) {}

    /** An entity query an ask made: the kind asked for and the floor of the
     * low corner of the box asked over. */
    record Seen(String kind, int x, int y, int z) {}

    static HolderLookup.Provider lookup;
    static Map<BlockPos, BlockEntity> blockEntities = Map.of();
    static final TreeSet<Seen> seen = new TreeSet<>(Comparator.comparing(Seen::kind)
        .thenComparingInt(Seen::x).thenComparingInt(Seen::y).thenComparingInt(Seen::z));

    // -- the grid level's answers -------------------------------------------

    static BlockState stateAt(BlockPos pos) {
        BlockState found = cells.get(pos);
        return found == null ? air : found;
    }

    static String where(BlockPos pos) {
        return pos.equals(asked) ? ""
            : "@" + pos.getX() + "," + pos.getY() + "," + pos.getZ();
    }

    static String describe(String name, Object[] args) {
        StringBuilder out = new StringBuilder(name).append('(');
        for (int i = 0; i < args.length; i++) {
            if (i > 0) out.append(", ");
            Object arg = args[i];
            out.append(arg == null ? "null" : arg.getClass().getSimpleName());
        }
        return out.append(')').toString();
    }

    /** An entity query, recorded where it was asked. */
    static void saw(String kind, AABB box) {
        seen.add(new Seen(kind, (int) Math.floor(box.minX), (int) Math.floor(box.minY),
                          (int) Math.floor(box.minZ)));
    }

    /** Every method the grid level overrides calls this, by name and
     * descriptor. */
    public static Object answer(String name, String descriptor, Object[] args) {
        switch (name) {
            case "getBlockState":
                if (args.length == 1 && args[0] instanceof BlockPos pos)
                    return stateAt(pos);
                break;
            case "getFluidState":
                if (args.length == 1 && args[0] instanceof BlockPos pos)
                    return stateAt(pos).getFluidState();
                break;
            case "getBlockEntity":
                if (args.length == 1 && args[0] instanceof BlockPos pos)
                    return blockEntities.get(pos);
                break;
            case "getEntitiesOfClass":
                if (ENTITY_QUERIES.contains(name + descriptor) && args[0] instanceof Class<?> type
                        && args[1] instanceof AABB box) {
                    saw(type.getSimpleName(), box);
                    return new ArrayList<>();
                }
                break;
            case "getEntities":
                if (ENTITY_QUERIES.contains(name + descriptor) && args[1] instanceof AABB box) {
                    saw("Entity", box);
                    return new ArrayList<>();
                }
                break;
            case "isClientSide":
                if (args.length == 0) return Boolean.FALSE;
                break;
            case "enabledFeatures":
                if (args.length == 0) return FeatureFlags.VANILLA_SET;
                break;
            case "getMinY":
                if (args.length == 0) return Integer.valueOf(-64);
                break;
            case "getHeight":
                if (args.length == 0) return Integer.valueOf(384);
                break;
            case "getBlockTicks":
                if (args.length == 0) return ticks;
                break;
            case "scheduleTick":
                if ((args.length == 3 || args.length == 4) && args[0] instanceof BlockPos pos
                        && args[1] instanceof Block && args[2] instanceof Integer delay) {
                    String priority = args.length == 4 ? ((TickPriority) args[3]).name() : "NORMAL";
                    writes.add("tick" + where(pos) + ":" + delay + ":" + priority);
                    return null;
                }
                break;
            case "setBlock":
                if ((args.length == 3 || args.length == 4) && args[0] instanceof BlockPos pos
                        && args[1] instanceof BlockState state) {
                    writes.add("set" + where(pos) + ":" + text(state));
                    return Boolean.TRUE;
                }
                break;
            case "removeBlock":
            case "destroyBlock":
                if (args.length >= 2 && args[0] instanceof BlockPos pos) {
                    writes.add("remove" + where(pos));
                    return Boolean.TRUE;
                }
                break;
            case "updateNeighborsAt":
            case "updateNeighborsAtExceptFromFacing":
            case "neighborChanged":
                // A consequence of a write already recorded.
                return null;
            default:
                break;
        }
        throw new WorldRead(describe(name, args));
    }

    /** An interface whose every method throws but the ones named. */
    static Object throwing(Class<?> type, Map<String, Object> answers) {
        return Proxy.newProxyInstance(RedstoneProbe.class.getClassLoader(),
            new Class<?>[] {type}, (proxy, method, args) -> {
                if (answers.containsKey(method.getName()))
                    return answers.get(method.getName());
                throw new WorldRead(type.getSimpleName() + "." + method.getName());
            });
    }

    // -- the grid level, generated ------------------------------------------

    static ClassDesc desc(Class<?> type) {
        return type.describeConstable().orElseThrow();
    }

    /** The class: every overridable method of Level, but the defaults of
     * the interfaces under test, sends its name, its descriptor and its
     * arguments to answer. */
    static Class<?> gridLevel(List<String> overridden) throws Exception {
        Map<String, Method> over = new TreeMap<>();
        List<Method> every = new ArrayList<>(Arrays.asList(Level.class.getMethods()));
        for (Class<?> type = Level.class; type != Object.class; type = type.getSuperclass())
            every.addAll(Arrays.asList(type.getDeclaredMethods()));
        for (Method method : every) {
            int mod = method.getModifiers();
            if (Modifier.isStatic(mod) || Modifier.isFinal(mod) || Modifier.isPrivate(mod))
                continue;
            if (!Modifier.isPublic(mod) && !Modifier.isProtected(mod)) continue;
            if (method.getDeclaringClass() == Object.class) continue;
            if (method.isDefault() && UNDER_TEST.contains(method.getDeclaringClass())
                    && !ANSWERED.contains(method.getName()))
                continue;
            MethodTypeDesc type = MethodTypeDesc.of(desc(method.getReturnType()),
                Arrays.stream(method.getParameterTypes()).map(RedstoneProbe::desc)
                      .toArray(ClassDesc[]::new));
            over.putIfAbsent(method.getName() + type.descriptorString(), method);
        }
        ClassDesc self = ClassDesc.of("RedstoneProbe");
        MethodTypeDesc answerType = MethodTypeDesc.of(ConstantDescs.CD_Object,
            ConstantDescs.CD_String, ConstantDescs.CD_String,
            ConstantDescs.CD_Object.arrayType());
        byte[] bytes = ClassFile.of().build(ClassDesc.of("GridLevel"), cb -> {
            cb.withSuperclass(desc(Level.class))
              .withFlags(ClassFile.ACC_PUBLIC | ClassFile.ACC_SUPER);
            for (Method method : over.values()) {
                Class<?>[] params = method.getParameterTypes();
                Class<?> returns = method.getReturnType();
                MethodTypeDesc type = MethodTypeDesc.of(desc(returns),
                    Arrays.stream(params).map(RedstoneProbe::desc).toArray(ClassDesc[]::new));
                int flags = Modifier.isPublic(method.getModifiers())
                    ? ClassFile.ACC_PUBLIC : ClassFile.ACC_PROTECTED;
                cb.withMethodBody(method.getName(), type, flags, code -> {
                    code.ldc(method.getName());
                    code.ldc(type.descriptorString());
                    code.loadConstant(params.length);
                    code.anewarray(ConstantDescs.CD_Object);
                    int slot = 1;
                    for (int i = 0; i < params.length; i++) {
                        code.dup();
                        code.loadConstant(i);
                        Class<?> param = params[i];
                        TypeKind kind = TypeKind.from(desc(param));
                        code.loadLocal(kind, slot);
                        slot += kind.slotSize();
                        if (param.isPrimitive()) {
                            Class<?> box = boxOf(param);
                            code.invokestatic(desc(box), "valueOf",
                                MethodTypeDesc.of(desc(box), desc(param)));
                        }
                        code.aastore();
                    }
                    code.invokestatic(self, "answer", answerType);
                    if (returns == void.class) {
                        code.pop();
                        code.return_();
                    } else if (!returns.isPrimitive()) {
                        code.checkcast(desc(returns));
                        code.areturn();
                    } else {
                        Class<?> box = boxOf(returns);
                        code.checkcast(desc(box));
                        code.invokevirtual(desc(box), returns.getName() + "Value",
                            MethodTypeDesc.of(desc(returns)));
                        code.return_(TypeKind.from(desc(returns)));
                    }
                });
                overridden.add(method.getName() + type.descriptorString());
            }
        });
        return MethodHandles.lookup().defineClass(bytes);
    }

    static Class<?> boxOf(Class<?> primitive) {
        return java.lang.invoke.MethodType.methodType(primitive).wrap().returnType();
    }

    /** An instance of the class with no constructor run. */
    static Level allocate(Class<?> type) throws Exception {
        Throwable first;
        try {
            Field field = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe");
            field.setAccessible(true);
            Object unsafe = field.get(null);
            return (Level) unsafe.getClass().getMethod("allocateInstance", Class.class)
                                 .invoke(unsafe, type);
        } catch (Throwable thrown) {
            first = thrown;
        }
        try {
            Class<?> factory = Class.forName("sun.reflect.ReflectionFactory");
            Object made = factory.getMethod("getReflectionFactory").invoke(null);
            java.lang.reflect.Constructor<?> constructor = (java.lang.reflect.Constructor<?>)
                factory.getMethod("newConstructorForSerialization", Class.class,
                                  java.lang.reflect.Constructor.class)
                       .invoke(made, type, Object.class.getDeclaredConstructor());
            return (Level) constructor.newInstance();
        } catch (Throwable second) {
            throw new IllegalStateException(
                "neither sun.misc.Unsafe.allocateInstance (" + first
                + ") nor sun.reflect.ReflectionFactory (" + second
                + ") makes a level without running its constructor");
        }
    }

    // -- states as text -----------------------------------------------------

    @SuppressWarnings({"rawtypes", "unchecked"})
    static String text(BlockState state) {
        String name = BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
        List<Property<?>> properties = new ArrayList<>(state.getProperties());
        if (properties.isEmpty()) return name;
        properties.sort(Comparator.comparing(Property::getName));
        StringBuilder out = new StringBuilder(name).append('[');
        for (int i = 0; i < properties.size(); i++) {
            Property property = properties.get(i);
            if (i > 0) out.append(',');
            out.append(property.getName()).append('=')
               .append(property.getName(state.getValue(property)));
        }
        return out.append(']').toString();
    }

    // -- the premises: what each ported method's bytecode is -------------------

    static String render(CodeModel code) {
        Map<Label, Integer> at = new HashMap<>();
        int count = 0;
        for (CodeElement element : code) {
            if (element instanceof LabelTarget target) at.put(target.label(), count);
            else if (element instanceof Instruction) count++;
        }
        StringBuilder out = new StringBuilder();
        for (CodeElement element : code) {
            if (!(element instanceof Instruction instruction)) continue;
            out.append(instruction.opcode().name());
            switch (instruction) {
                case InvokeInstruction i -> out.append(' ').append(i.owner().asInternalName())
                    .append('.').append(i.name().stringValue()).append(':')
                    .append(i.type().stringValue());
                case FieldInstruction i -> out.append(' ').append(i.owner().asInternalName())
                    .append('.').append(i.name().stringValue()).append(':')
                    .append(i.type().stringValue());
                case InvokeDynamicInstruction i -> out.append(' ').append(i.name().stringValue())
                    .append(':').append(i.type().stringValue()).append(' ')
                    .append(i.bootstrapMethod()).append(' ').append(i.bootstrapArgs());
                case ConstantInstruction i -> out.append(' ').append(i.constantValue());
                case BranchInstruction i -> out.append(' ').append(at.get(i.target()));
                case TableSwitchInstruction i -> {
                    out.append(' ').append(i.lowValue()).append(' ').append(i.highValue())
                       .append(" default ").append(at.get(i.defaultTarget()));
                    for (SwitchCase c : i.cases())
                        out.append(' ').append(c.caseValue()).append('>').append(at.get(c.target()));
                }
                case LookupSwitchInstruction i -> {
                    out.append(" default ").append(at.get(i.defaultTarget()));
                    for (SwitchCase c : i.cases())
                        out.append(' ').append(c.caseValue()).append('>').append(at.get(c.target()));
                }
                case LoadInstruction i -> out.append(' ').append(i.slot());
                case StoreInstruction i -> out.append(' ').append(i.slot());
                case IncrementInstruction i -> out.append(' ').append(i.slot()).append(' ')
                    .append(i.constant());
                case TypeCheckInstruction i -> out.append(' ').append(i.type().asInternalName());
                case NewObjectInstruction i -> out.append(' ').append(i.className().asInternalName());
                case NewReferenceArrayInstruction i -> out.append(' ')
                    .append(i.componentType().asInternalName());
                case NewPrimitiveArrayInstruction i -> out.append(' ').append(i.typeKind());
                case NewMultiArrayInstruction i -> out.append(' ')
                    .append(i.arrayType().asInternalName()).append(' ').append(i.dimensions());
                default -> { }
            }
            out.append('\n');
        }
        return out.toString();
    }

    static void premises(Path dir) throws Exception {
        List<String> lines = Files.readAllLines(dir.resolve("premises.txt"), StandardCharsets.UTF_8);
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        try (BufferedWriter out = Files.newBufferedWriter(dir.resolve("premises.tsv"),
                                                         StandardCharsets.UTF_8)) {
            for (String line : lines) {
                if (line.isEmpty()) continue;
                String[] parts = line.split(" ");
                String owner = parts[0];
                String name = parts[1];
                byte[] bytes;
                try (InputStream in = RedstoneProbe.class.getClassLoader()
                        .getResourceAsStream(owner.replace('.', '/') + ".class")) {
                    if (in == null) {
                        out.write(owner + "." + name + "\tmissing: no such class\n");
                        continue;
                    }
                    bytes = in.readAllBytes();
                }
                ClassModel model = ClassFile.of().parse(bytes);
                boolean found = false;
                for (MethodModel method : model.methods()) {
                    if (!method.methodName().stringValue().equals(name)) continue;
                    found = true;
                    String body = method.code().map(RedstoneProbe::render).orElse("abstract\n");
                    String digest = HexFormat.of().formatHex(
                        sha.digest(body.getBytes(StandardCharsets.UTF_8)));
                    out.write(owner + "." + name + method.methodType().stringValue()
                              + "\t" + digest + "\n");
                }
                if (!found) out.write(owner + "." + name + "\tmissing: no such method\n");
            }
        }
    }

    // -- asking ---------------------------------------------------------------

    static Direction direction(String name) {
        return Direction.valueOf(name.toUpperCase(java.util.Locale.ROOT));
    }

    static BlockPos cell(String text) {
        String[] parts = text.split(",");
        return new BlockPos(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]),
                            Integer.parseInt(parts[2]));
    }

    static Level level;
    static RedstoneWireBlock wire;
    static Field guard, firstHalf, secondHalf;
    static Method connection, connecting, target, incoming, input, alternate,
                  prioritize, locked, torchFed, calculate, turnOn, output, refresh;
    static Object evaluator;

    static int integer(Object value) {
        return (Integer) value;
    }

    static String yes(boolean value) {
        return value ? "1" : "0";
    }

    /** Where a block entity stands, as x,y,z. */
    static String place(Object half) {
        if (!(half instanceof BlockEntity entity))
            return "unread(" + (half == null ? "null" : half.getClass().getName()) + ")";
        BlockPos pos = entity.getBlockPos();
        return pos.getX() + "," + pos.getY() + "," + pos.getZ();
    }

    /** The container HopperBlockEntity.getContainerAt found, as a token:
     * none, block:x,y,z (a block entity that is one), double:x,y,z;x,y,z (a
     * CompoundContainer of two, its first first), or worldly:<class> (a
     * container a block makes of itself). */
    static String container(Container found) throws Exception {
        if (found == null) return "none";
        if (found instanceof CompoundContainer compound)
            return "double:" + place(firstHalf.get(compound)) + ";"
                + place(secondHalf.get(compound));
        if (found instanceof BlockEntity) return "block:" + place(found);
        if (found instanceof WorldlyContainer)
            return "worldly:" + found.getClass().getSimpleName();
        return "unread(" + found.getClass().getName() + ")";
    }

    /** The case's block entity at a cell, which a question needs. */
    static BlockEntity entityAt(BlockPos pos, String token) {
        BlockEntity found = blockEntities.get(pos);
        if (found == null)
            throw new IllegalStateException(token + " was asked where the case holds no "
                                            + "block entity: every such case carries a tile");
        return found;
    }

    /** One question about the grid as it stands, as the token for it. */
    static String ask(String token, BlockPos center) throws Throwable {
        String question = token;
        BlockPos c = center;
        int at = token.indexOf('@');
        if (at >= 0) {
            question = token.substring(0, at);
            c = cell(token.substring(at + 1));
        }
        String[] parts = question.split(":");
        Level L = level;
        BlockState s = stateAt(c);
        switch (parts[0]) {
            case "conn":
                return text((BlockState) connection.invoke(wire, L, s, c));
            case "side":
                return ((RedstoneSide) connecting.invoke(wire, L, c, direction(parts[1])))
                    .getSerializedName();
            case "shape": {
                Direction d = direction(parts[1]);
                BlockPos beside = c.relative(d);
                writes.clear();
                asked = c;
                BlockState after = s.updateShape(L, (net.minecraft.world.level.ScheduledTickAccess) L,
                                                 c, d, beside, stateAt(beside), random);
                String found = after == s ? "same"
                    : after == air ? "air" : text(after);
                if (!writes.isEmpty()) found += "+" + String.join("+", writes);
                return found;
            }
            case "neighbor": {
                writes.clear();
                asked = c;
                s.handleNeighborChanged(L, c, Blocks.STONE, (Orientation) null, false);
                return writes.isEmpty() ? "none" : String.join("+", writes);
            }
            case "w": {
                Direction d = direction(parts[1]);
                return Integer.toString(L.getSignal(c.relative(d), d));
            }
            case "s": {
                Direction d = direction(parts[1]);
                return Integer.toString(L.getDirectSignal(c.relative(d), d));
            }
            case "ci": {
                Direction d = direction(parts[1]);
                return Integer.toString(L.getControlInputSignal(c.relative(d), d,
                                                                parts[2].equals("t")));
            }
            case "own":
                return Integer.toString(s.getSignal(L, c, direction(parts[1])));
            case "owns":
                return Integer.toString(s.getDirectSignal(L, c, direction(parts[1])));
            case "into":
                return Integer.toString(L.getDirectSignalTo(c));
            case "best":
                return Integer.toString(L.getBestNeighborSignal(c));
            case "has":
                return yes(L.hasNeighborSignal(c));
            case "block":
                return Integer.toString(wire.getBlockSignal(L, c));
            case "target":
                return Integer.toString(integer(target.invoke(evaluator, L, c)));
            case "incoming":
                return Integer.toString(integer(incoming.invoke(evaluator, L, c)));
            case "locked":
                return yes((Boolean) locked.invoke(s.getBlock(), L, c, s));
            case "input":
                return Integer.toString(integer(input.invoke(s.getBlock(), L, c, s)));
            case "alt":
                return Integer.toString(integer(alternate.invoke(s.getBlock(), L, c, s)));
            case "prio":
                return yes((Boolean) prioritize.invoke(s.getBlock(), L, c, s));
            case "fed":
                if (s.getBlock() instanceof RedstoneTorchBlock)
                    return yes((Boolean) torchFed.invoke(s.getBlock(), L, c, s));
                return yes(L.hasNeighborSignal(c));
            case "survives":
                return yes(s.canSurvive(L, c));
            case "cout":
                return Integer.toString(integer(calculate.invoke(s.getBlock(), L, c, s)));
            case "con":
                return yes((Boolean) turnOn.invoke(s.getBlock(), L, c, s));
            case "out":
                return Integer.toString(integer(output.invoke(s.getBlock(), L, c, s)));
            case "tick": {
                // The comparator's scheduled tick: the writes it makes, then
                // its block entity's output where it moved.
                if (!(entityAt(c, token) instanceof ComparatorBlockEntity entity))
                    throw new IllegalStateException(token + " was asked of " + text(s)
                                                    + ", whose block entity is no comparator's");
                writes.clear();
                asked = c;
                int before = entity.getOutputSignal();
                refresh.invoke(s.getBlock(), L, c, s);
                int after = entity.getOutputSignal();
                List<String> found = new ArrayList<>(writes);
                if (after != before) found.add("out:" + after);
                return found.isEmpty() ? "same" : String.join("+", found);
            }
            case "analog":
                return s.hasAnalogOutputSignal()
                    ? Integer.toString(s.getAnalogOutputSignal(L, c, direction(parts[1])))
                    : "none";
            case "ticks":
                return yes(s.getTicker(L, entityAt(c, token).getType()) != null);
            case "cont":
                return container(HopperBlockEntity.getContainerAt(L, c));
            default:
                throw new IllegalArgumentException("no question " + parts[0]);
        }
    }

    static void fail(Path dir, String why) {
        try {
            Files.writeString(dir.resolve("answers.tsv.failed"), why + "\n", StandardCharsets.UTF_8);
        } catch (IOException ignored) {
        }
        System.exit(3);
    }

    static String trace(Throwable thrown) {
        StringWriter out = new StringWriter();
        thrown.printStackTrace(new PrintWriter(out));
        String text = out.toString();
        return text.length() > 4000 ? text.substring(0, 4000) : text;
    }

    /** Every tile of tiles.tsv (sweep, index, cell, tag), by its case. */
    static Map<String, List<Tile>> readTiles(Path dir) throws IOException {
        Map<String, List<Tile>> out = new HashMap<>();
        int number = 0;
        for (String line : Files.readAllLines(dir.resolve("tiles.tsv"), StandardCharsets.UTF_8)) {
            number++;
            if (line.isEmpty()) continue;
            String[] fields = line.split("\t", 4);
            if (fields.length != 4)
                fail(dir, "line " + number + " of tiles.tsv is no sweep, index, cell and tag");
            CompoundTag tag = null;
            try {
                tag = TagParser.parseCompoundFully(fields[3]);
            } catch (Exception thrown) {
                fail(dir, "line " + number + " of tiles.tsv is no compound tag: " + thrown);
            }
            out.computeIfAbsent(fields[0] + "\t" + fields[1], key -> new ArrayList<>())
               .add(new Tile(cell(fields[2]), tag, fields[3]));
        }
        return out;
    }

    /** A case's block entities made afresh, as a chunk holds them: each by
     * the game's own BlockEntity.loadStatic from a copy of its tag, and
     * given the grid as its level, as LevelChunk.setBlockEntity gives a
     * block entity it adds its own. A tile it makes nothing of refuses. */
    static Map<BlockPos, BlockEntity> made(Path dir, String[] fields, List<Tile> tiles) {
        if (tiles.isEmpty()) return Map.of();
        Map<BlockPos, BlockEntity> out = new HashMap<>();
        for (Tile tile : tiles) {
            BlockState state = stateAt(tile.pos());
            BlockEntity entity = BlockEntity.loadStatic(tile.pos(), state, tile.tag().copy(),
                                                        lookup);
            if (entity == null)
                fail(dir, "case " + fields[0] + " " + fields[1] + ", the tile at "
                     + tile.pos().getX() + "," + tile.pos().getY() + "," + tile.pos().getZ()
                     + ": BlockEntity.loadStatic made no block entity of " + tile.text()
                     + " for " + text(state));
            entity.setLevel(level);
            out.put(tile.pos(), entity);
        }
        return out;
    }

    static Method reflect(Class<?> owner, String name, Class<?>... params) throws Exception {
        Method method = owner.getDeclaredMethod(name, params);
        method.setAccessible(true);
        return method;
    }

    public static void main(String[] args) throws Throwable {
        Path dir = Path.of(args[0]);
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        // A bare bootstrap binds every tag empty; bind the game's own, out of
        // its bundled data pack, as a server does on start.
        MultiPackResourceManager resources = new MultiPackResourceManager(
            PackType.SERVER_DATA,
            List.of(ServerPacksSource.createVanillaPackSource().fullResources()));
        for (Registry.PendingTags<?> pending : TagLoader.loadTagsForExistingRegistries(
                resources, RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)))
            pending.apply();
        // And the item components, as a server binds them on start, so a stack
        // in a block entity's tag loads with its item's components.
        lookup = VanillaRegistries.createWorldLookup();
        for (DataComponentInitializers.PendingComponents<?> pending
                : BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup))
            pending.apply();
        air = Blocks.AIR.defaultBlockState();

        Map<String, BlockState> byText = new HashMap<>();
        for (Block block : BuiltInRegistries.BLOCK)
            for (BlockState state : block.getStateDefinition().getPossibleStates())
                byText.put(text(state), state);

        ticks = throwing(LevelTickAccess.class, Map.of(
            "willTickThisTick", Boolean.FALSE, "hasScheduledTick", Boolean.FALSE,
            "count", Integer.valueOf(0)));
        random = (RandomSource) throwing(RandomSource.class, Map.of());
        List<String> overridden = new ArrayList<>();
        try {
            level = allocate(gridLevel(overridden));
        } catch (Throwable thrown) {
            fail(dir, "the grid level could not be made: " + trace(thrown));
        }
        Files.writeString(dir.resolve("overridden.txt"), String.join("\n", overridden) + "\n",
                          StandardCharsets.UTF_8);

        wire = (RedstoneWireBlock) Blocks.REDSTONE_WIRE;
        guard = RedstoneWireBlock.class.getDeclaredField("shouldSignal");
        guard.setAccessible(true);
        connection = reflect(RedstoneWireBlock.class, "getConnectionState",
                             BlockGetter.class, BlockState.class, BlockPos.class);
        connecting = reflect(RedstoneWireBlock.class, "getConnectingSide",
                             BlockGetter.class, BlockPos.class, Direction.class);
        Field evaluatorField = RedstoneWireBlock.class.getDeclaredField("evaluator");
        evaluatorField.setAccessible(true);
        evaluator = evaluatorField.get(wire);
        target = reflect(evaluator.getClass(), "calculateTargetStrength", Level.class, BlockPos.class);
        incoming = reflect(evaluator.getClass().getSuperclass(), "getIncomingWireSignal",
                           Level.class, BlockPos.class);
        input = reflect(DiodeBlock.class, "getInputSignal", Level.class, BlockPos.class, BlockState.class);
        alternate = reflect(DiodeBlock.class, "getAlternateSignal",
                            SignalGetter.class, BlockPos.class, BlockState.class);
        prioritize = reflect(DiodeBlock.class, "shouldPrioritize",
                             BlockGetter.class, BlockPos.class, BlockState.class);
        locked = reflect(DiodeBlock.class, "isLocked", LevelReader.class, BlockPos.class, BlockState.class);
        torchFed = reflect(RedstoneTorchBlock.class, "hasNeighborSignal",
                           Level.class, BlockPos.class, BlockState.class);
        calculate = reflect(ComparatorBlock.class, "calculateOutputSignal",
                            Level.class, BlockPos.class, BlockState.class);
        turnOn = reflect(DiodeBlock.class, "shouldTurnOn", Level.class, BlockPos.class,
                         BlockState.class);
        output = reflect(DiodeBlock.class, "getOutputSignal", BlockGetter.class, BlockPos.class,
                         BlockState.class);
        refresh = reflect(ComparatorBlock.class, "refreshOutputState",
                          Level.class, BlockPos.class, BlockState.class);
        firstHalf = CompoundContainer.class.getDeclaredField("container1");
        firstHalf.setAccessible(true);
        secondHalf = CompoundContainer.class.getDeclaredField("container2");
        secondHalf.setAccessible(true);

        premises(dir);
        if (!guard.getBoolean(wire)) fail(dir, "the wire's shouldSignal is down before any case");

        List<String> states = Files.readAllLines(dir.resolve("states.txt"), StandardCharsets.UTF_8);
        BlockState[] table = new BlockState[states.size()];
        for (int i = 0; i < table.length; i++) {
            table[i] = byText.get(states.get(i));
            if (table[i] == null)
                fail(dir, "line " + (i + 1) + " of states.txt names no state the game has: "
                     + states.get(i));
        }
        Map<String, List<Tile>> tiles = readTiles(dir);
        Set<String> tiled = new java.util.HashSet<>();
        try (BufferedWriter out = Files.newBufferedWriter(dir.resolve("answers.tsv"),
                                                         StandardCharsets.UTF_8)) {
            for (String line : Files.readAllLines(dir.resolve("cases.tsv"), StandardCharsets.UTF_8)) {
                if (line.isEmpty()) continue;
                String[] fields = line.split("\t", -1);
                cells = new HashMap<>();
                if (!fields[3].isEmpty())
                    for (String item : fields[3].split(";")) {
                        String[] p = item.split(",");
                        cells.put(new BlockPos(Integer.parseInt(p[0]), Integer.parseInt(p[1]),
                                               Integer.parseInt(p[2])), table[Integer.parseInt(p[3])]);
                    }
                String key = fields[0] + "\t" + fields[1];
                List<Tile> caseTiles = tiles.getOrDefault(key, List.of());
                if (!caseTiles.isEmpty()) tiled.add(key);
                BlockPos center = cell(fields[2]);
                StringBuilder answers = new StringBuilder(fields[0]).append('\t').append(fields[1]);
                for (String token : fields[4].split(";")) {
                    // Made afresh before each question, so a question that
                    // changes one leaves the next one's as given.
                    blockEntities = made(dir, fields, caseTiles);
                    seen.clear();
                    String found = null;
                    try {
                        found = ask(token, center);
                    } catch (Throwable thrown) {
                        Throwable cause = thrown;
                        while ((cause instanceof InvocationTargetException
                                || cause instanceof java.lang.reflect.UndeclaredThrowableException)
                               && cause.getCause() != null)
                            cause = cause.getCause();
                        String state = guard.getBoolean(wire) ? "" : " (and the wire's shouldSignal was left down)";
                        fail(dir, "case " + fields[0] + " " + fields[1] + ", ask " + token
                             + state + ": " + trace(cause));
                    }
                    if (!guard.getBoolean(wire))
                        fail(dir, "case " + fields[0] + " " + fields[1] + ", ask " + token
                             + ": the wire's shouldSignal was left down");
                    // Every entity query the question made, after its answer.
                    for (Seen query : seen)
                        found += "+saw:" + query.kind() + "@" + query.x() + "," + query.y()
                                 + "," + query.z();
                    answers.append('\t').append(found);
                }
                out.write(answers.toString());
                out.write('\n');
            }
        }
        for (String key : tiles.keySet())
            if (!tiled.contains(key))
                fail(dir, "tiles.tsv holds tiles of " + key.replace('\t', ' ')
                     + ", a case cases.tsv does not ask");
    }
}
"""


# --------------------------------------------------------------------------
# What a case is, and the dice it is drawn with
# --------------------------------------------------------------------------

#: The seed every draw is keyed on, with the case, the draw and the sweep.
SEED = 0x5EED_1D

#: Each sweep's number in its draws, and the fixture's ``seed``: hand cases
#: are written down, never drawn.
SWEEP_IDS = {"hand": None, "wire_shape": 1, "signal": 2, "update": 3, "settle": 4,
             "hand_items": None, "analog": 5, "item_update": 6, "containers": 7,
             "item_settle": 8}

#: How many cases each drawn sweep has; for a settle sweep, how many
#: circuits.
COUNTS = {"wire_shape": 19081, "signal": 8192, "update": 16384, "settle": 512,
          "analog": 4096, "item_update": 4096, "containers": 2048, "item_settle": 256}

#: How many cases of each sweep the committed sample keeps (for a settle
#: sweep, circuits, with all their configurations): tuned to the suite's
#: budget, and never below the sweep's count of strata, which refuses.
CAPS = {"wire_shape": 256, "signal": 256, "update": 512, "settle": 12,
        "analog": 64, "item_update": 96, "containers": 40, "item_settle": 3}

#: How many circuits a settle sweep may keep where its cap does not cover
#: every feature: ``item_settle``'s three are raised as far as five, and
#: past that the run refuses. A sweep not named covers within its cap.
COVER_MOST = {"item_settle": 5}


#: The center every case is asked about unless a question names a cell.
O = (0, 0, 0)

#: How many configurations a settle circuit may have: at rest, then each
#: spine's lever thrown, and its twin. A settle case's index is ``5 *
#: circuit + slot``, so a case is found from its index alone, and a circuit
#: of one spine leaves its last two slots empty.
SETTLE_SLOTS = 5

#: The stages a settle spine is built from, with their weights.
STAGES = (("dust", 4), ("repeater", 2), ("reversed", 1), ("inverter", 2),
          ("climb_stone", 1), ("climb_glass", 1))
#: The lengths a run of dust is drawn from.
DUST_LENGTHS = (1, 2, 3, 5, 8, 13, 14, 15, 16, 17)

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
AIR = "minecraft:air"
SOUL_SAND = "minecraft:soul_sand"
REDSTONE_BLOCK = "minecraft:redstone_block"
WIRE = "minecraft:redstone_wire"
LAMP = "minecraft:redstone_lamp[lit=false]"
LAMP_LIT = "minecraft:redstone_lamp[lit=true]"
TORCH = "minecraft:redstone_torch[lit=true]"
TOP_SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
BOTTOM_SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
HOPPER = "minecraft:hopper[enabled=true,facing=down]"
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=east,powered=true]"

HORIZONTAL = redstone.HORIZONTAL
SIDES = redstone.SIDES
STEP = redstone.STEP
OPPOSITE = redstone.OPPOSITE


def _trapdoor(half: str) -> str:
    return (f"minecraft:oak_trapdoor[facing=north,half={half},open=false,"
            f"powered=false,waterlogged=false]")


def _repeater(facing: str, *, delay=1, locked=False, powered=False) -> str:
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked={str(locked).lower()},powered={str(powered).lower()}]")


def _wall_lever(facing: str, powered: bool) -> str:
    return f"minecraft:lever[face=wall,facing={facing},powered={str(powered).lower()}]"


def _wall_torch(facing: str, lit: bool) -> str:
    return f"minecraft:redstone_wall_torch[facing={facing},lit={str(lit).lower()}]"


class Generated(NamedTuple):
    """A case as the probe makes it: its sweep and index, the cell its
    questions are asked at by default, its cells (``{(x, y, z):
    BlockState}``, every one as the game loads it, air left out, in ``(y,
    z, x)`` order) and its questions. A case of a hand sweep carries its
    ``name`` and ``expect``; a case of a settle sweep its ``circuit``,
    ``kind``, ``driver``, ``written`` (the rest case's alone), the end load
    a twin flipped (``lamp``: a lamp, or a dropper) and every load's reading
    (``loads``). A case holding a block entity carries its ``tiles``
    (``{(x, y, z): TagCompound}``, each at a cell it lists), which the Java
    makes the cell's block entity from before each question; None where it
    holds none, as no case of the five phase 1 sweeps does, while every case
    of the five that ask of items carries one for every block of it that
    holds a block entity, since the game's own level makes one fresh where
    none is stored and the grid would answer none: no case asks what only
    the grid would answer."""

    sweep: str
    index: int
    center: tuple
    cells: dict
    asks: tuple
    name: str | None = None
    expect: dict | None = None
    circuit: int | None = None
    kind: str | None = None
    driver: tuple | None = None
    written: dict | None = None
    lamp: tuple | None = None
    loads: dict | None = None
    tiles: dict | None = None


class Dice:
    """Every draw of one case, in the order it is made: draw ``n`` is
    ``noise.cell_hash(index, n, sweep, SEED)``, so a case is the same in
    every run and no case's draws move another's."""

    __slots__ = ("sweep", "index", "slot")

    def __init__(self, sweep: int, index: int):
        self.sweep = sweep
        self.index = index
        self.slot = 0

    def roll(self) -> int:
        value = cell_hash(self.index, self.slot, self.sweep, SEED)
        self.slot += 1
        return value

    def below(self, n: int) -> int:
        return self.roll() % n

    def pick(self, items):
        return items[self.below(len(items))]

    def weighted(self, weights) -> int:
        """The index of a weighted choice: ``bisect_right`` of the roll, mod
        the total, in the cumulative weights."""
        cumulative = list(itertools.accumulate(weights))
        return bisect.bisect_right(cumulative, self.roll() % cumulative[-1])


def _state(text) -> BlockState:
    """A state as the game loads it, every property spelled out."""
    return loads_as(text)


_EVERY: dict = {}


def every_state(name: str) -> tuple:
    """Every state of a block, its properties in name order and each
    property's values in the registry's order."""
    found = _EVERY.get(name)
    if found is None:
        takes = properties_of(name)
        if takes is None:
            raise SystemExit(f"the game has no block {name}")
        keys = sorted(takes)
        found = _EVERY[name] = tuple(
            _state(BlockState(name, dict(zip(keys, combo))))
            for combo in itertools.product(*(takes[key] for key in keys)))
    return found


def _dust(power: int, *, north="side", south="side", west="side", east="side"):
    return _state(f"{WIRE}[east={east},north={north},power={power},south={south},"
                  f"west={west}]")


def _dot(power: int):
    return _dust(power, north="none", south="none", west="none", east="none")


def _line_ew(power: int):
    return _dust(power, north="none", south="none")


def _ordered(cells) -> list:
    return sorted(cells, key=lambda c: (c[1], c[2], c[0]))


def _laid(cells: dict) -> dict:
    """``cells`` as the game loads them, air left out (a cell not listed is
    air), in ``(y, z, x)`` order."""
    out = {}
    for cell in _ordered(cells):
        state = _state(cells[cell])
        if state_text(state) != AIR:
            out[cell] = state
    return out


# --------------------------------------------------------------------------
# The pools
# --------------------------------------------------------------------------


class Pools(NamedTuple):
    """What cases are drawn from. ``side``: ``(state, side)`` placements
    beside a dust -- the first state of each distinct join signature, on the
    side it was found for, then sixteen named blocks on each side.
    ``signal``: weighted categories ``(name, weight, members)``. ``footing``:
    for each way a family stands (``dust``, ``rigid``, ``center``,
    ``full``), every state of the other two pools that holds one so.

    The sweeps that ask of items draw from three more. ``items``: ``(id,
    size, sizes)`` for each item a container's fill holds, ``size`` the
    stack size its default components give it
    (``item_registry.max_stack_size``) and ``sizes`` the ``max_stack_size``
    components a stack of it may carry besides. ``containers``: every
    container a comparator reads by the container formula or the chest's
    rule, each block over every ``facing`` it takes, its other properties
    as the game sets them by default. ``analogs``: the first state of each
    distinct number a comparator reads of a block by its state alone
    (``analog_of``), block by block in the fixture's order, then the waxed
    copper bulb unlit and lit. A fixture written before these pools were
    drawn holds none of them, and reads back with each empty."""

    side: tuple
    signal: tuple
    footing: dict
    items: tuple = ()
    containers: tuple = ()
    analogs: tuple = ()


#: The signal pool's categories and weights, a member
#: ``<id>[*]`` standing for every state of the block; the emitters follow,
#: the first state of each distinct ``(weak, strong, conductor)`` record of
#: a source whose signals read no world. Air weighs 70 at radius 3, where a
#: ball is mostly air.
SIGNAL_POOL = (
    ("air", 30, (AIR,)),
    ("stone", 8, (STONE,)),
    ("glass", 4, (GLASS,)),
    ("soul sand", 1, (SOUL_SAND,)),
    ("lamp", 3, ("minecraft:redstone_lamp[*]",)),
    ("redstone block", 3, (REDSTONE_BLOCK,)),
    ("target", 2, ("minecraft:target[*]",)),
    ("hopper", 2, ("minecraft:hopper[*]",)),
    ("top slab", 2, (TOP_SLAB,)),
    ("bottom slab", 1, (BOTTOM_SLAB,)),
    ("trapdoors", 2, ("minecraft:oak_trapdoor[*]",)),
    ("dust", 15, (f"{WIRE}[*]",)),
    ("repeater", 8, ("minecraft:repeater[*]",)),
    ("redstone torch", 4, ("minecraft:redstone_torch[*]",)),
    ("wall torch", 4, ("minecraft:redstone_wall_torch[*]",)),
    ("lever", 6, ("minecraft:lever[*]",)),
)
EMITTER_WEIGHT = 5
FAR_AIR = 70

#: The items a container's fill draws from: two that stack to 64, four to
#: 16 and two to 1, every size read from the item registry, never written
#: here.
ITEMS = ("minecraft:iron_ingot", "minecraft:stone", "minecraft:ender_pearl",
         "minecraft:snowball", "minecraft:bucket", "minecraft:egg",
         "minecraft:iron_sword", "minecraft:totem_of_undying")
#: The ``max_stack_size`` components a stack may carry: sizes where float32
#: and exact arithmetic part, and the largest the game takes.
ITEM_SIZES = (3, 5, 7, 10, 12, 99)

#: The containers a comparator reads by the container formula or the
#: chest's rule: a block of every class ``redstone.ANALOG_RULES`` names
#: ``container`` or ``chest``, and a second block of the chest's and the
#: shulker box's.
CONTAINER_BLOCKS = ("minecraft:hopper", "minecraft:dropper", "minecraft:dispenser",
                    "minecraft:barrel", "minecraft:chest", "minecraft:trapped_chest",
                    "minecraft:waxed_copper_chest", "minecraft:shulker_box",
                    "minecraft:red_shulker_box", "minecraft:furnace", "minecraft:smoker",
                    "minecraft:blast_furnace", "minecraft:brewing_stand")

#: The bulb the analogs pool closes with, unlit and lit: a comparator reads
#: the light at its own cell (``CopperBulbBlock.getAnalogOutputSignal``).
BULB = "minecraft:waxed_copper_bulb"


def _members(members) -> tuple:
    """A category's members as states, ``<id>[*]`` expanded."""
    out = []
    for member in members:
        if member.endswith("[*]"):
            out.extend(every_state(member[:-3]))
        else:
            out.append(_state(member))
    return tuple(out)


def side_signature(state, side: str) -> tuple:
    """What dust on the far side of ``side`` reads of ``state``: whether
    dust stands on it or climbs it (``Mechanics.dust``), whether its face
    toward the dust is sturdy, whether dust joins it there, and whether it
    conducts."""
    state = _state(state)
    m = mechanics(state.name, state.properties)
    f = facts(state.name, state.properties)
    return (m.dust, f.holds(OPPOSITE[side]), m.connects[WIRE_SIDES.index(side)],
            f.conductor)


def named_beside(side: str) -> tuple:
    """The sixteen named blocks the side pool places on ``side`` of a dust:
    air, stone, glass, dust, a block of redstone, an observer facing the
    side (dust joins its back) and one facing up, a repeater along the
    side's axis (dust joins it) and one across it, a top and a bottom slab,
    a hopper, a bottom and a top trapdoor, an unlit lamp and soul sand."""
    return tuple(_state(text) for text in (
        AIR, STONE, GLASS, _dust(0), REDSTONE_BLOCK,
        f"minecraft:observer[facing={side},powered=false]",
        "minecraft:observer[facing=up,powered=false]",
        _repeater(side), _repeater(redstone.CLOCKWISE[side]),
        TOP_SLAB, BOTTOM_SLAB, HOPPER, _trapdoor("bottom"), _trapdoor("top"),
        LAMP, SOUL_SAND))


_POOLS: list = []


def make_pools() -> Pools:
    """The pools, worked out over every state the fixture holds, in its own
    order (kept once made). The facts are read from the fixture's own
    expansions (``block_shapes``, ``block_mechanics``), which the generated
    tables are written from and the suite expands once, rather than asked
    of ``block_facts`` state by state, which is the same answer ten times
    slower; :func:`side_signature` asks the generated tables, and the tests
    hold the two to each other over the pool."""
    if _POOLS:
        return _POOLS[0]
    world = machine_facts().world_signal
    faces = {side: FACES.index(OPPOSITE[side]) for side in HORIZONTAL}
    joins = {side: WIRE_SIDES.index(side) for side in HORIZONTAL}
    signatures: dict = {}
    emitters: dict = {}
    for (name, props, shape), (named, _props, m) in zip(block_shapes(),
                                                        block_mechanics()):
        if name != named:
            raise SystemExit(f"the fixture's states and mechanics part at {name}")
        if name in world:
            continue
        state = None
        for side in HORIZONTAL:
            signature = (m.dust, bool(shape.sturdy >> faces[side] & 1),
                         m.connects[joins[side]], shape.conductor)
            if signature not in signatures:
                state = state or _state(BlockState(name, props))
                signatures[signature] = (state, side)
        if m.source:
            key = (m.weak, m.strong, shape.conductor)
            if key not in emitters:
                emitters[key] = _state(BlockState(name, props))
    side = list(signatures.values())
    for each in HORIZONTAL:
        side.extend((state, each) for state in named_beside(each))
    signal = [(name, weight, _members(members)) for name, weight, members in SIGNAL_POOL]
    signal.append(("emitters", EMITTER_WEIGHT, tuple(emitters.values())))
    items = tuple((item, item_registry.max_stack_size(item), ITEM_SIZES) for item in ITEMS)
    containers = tuple(state for block in CONTAINER_BLOCKS for state in _facings(block))
    pools = Pools(tuple(side), tuple(signal), _footings(side, signal), items, containers,
                  _analog_states())
    _POOLS.append(pools)
    return pools


def _facings(block: str) -> tuple:
    """``block`` over every ``facing`` it takes, in the registry's order,
    its other properties as the game sets them by default; the default
    alone for a block with no facing."""
    default = _state(block)
    takes = properties_of(block) or {}
    if "facing" not in takes:
        return (default,)
    return tuple(default.with_properties(facing=value) for value in takes["facing"])


def _analog_states() -> tuple:
    """The analogs pool: for each block a comparator reads by its state
    alone, the first state, in the fixture's order, of each distinct number
    it reads (``fixtures.block_analog``, the game's own answers that
    ``block_facts.analog_of`` is written from); then the waxed copper bulb
    unlit and lit, which a comparator reads by the light at its cell."""
    found, seen = [], set()
    for name, properties, value in block_analog():
        if value is None or value == -1 or (name, value) in seen:
            continue
        seen.add((name, value))
        found.append(_state(BlockState(name, properties)))
    bulb = _state(BULB)
    return (*found, bulb.with_properties(lit="false"), bulb.with_properties(lit="true"))


def signature_count(pools: Pools) -> int:
    """How many of the side pool's placements are signature
    representatives, the rest being the sixteen named on each side."""
    return len(pools.side) - 16 * len(HORIZONTAL)


def _footings(side, signal) -> dict:
    """For each way a family stands, every state of the side and signal
    pools that holds it so, in text order: ``dust`` a top dust stands on (a
    sturdy top, or a hopper), ``rigid`` a rigid top, ``center`` a top sturdy
    at its middle, ``full`` a block every face of which is sturdy all over,
    which holds a wall torch or a lever whichever way it hangs."""
    seen = {}
    for state, _side in side:
        seen.setdefault(state_text(state), state)
    for _name, _weight, members in signal:
        for state in members:
            seen.setdefault(state_text(state), state)
    found: dict = {"dust": [], "rigid": [], "center": [], "full": []}
    for text in sorted(seen):
        state = seen[text]
        m = mechanics(state.name, state.properties)
        f = facts(state.name, state.properties)
        if m.dust & 1:
            found["dust"].append(state)
        if m.rigid:
            found["rigid"].append(state)
        if f.holds("up", center=True):
            found["center"].append(state)
        if all(f.holds(face) for face in SIDES):
            found["full"].append(state)
    return {kind: tuple(states) for kind, states in found.items()}


#: The item pools, in the order the fixture keeps them after the phase 1
#: three; a fixture written before them holds none.
ITEM_POOLS = ("items", "containers", "analogs")


def pools_json(pools: Pools) -> dict:
    """The pools as the fixture keeps them: each category of the signal
    pool as :data:`SIGNAL_POOL` writes it, the emitters state by state;
    then, where they are drawn, each item as ``[id, size, sizes]`` and the
    containers and the analogs state by state."""
    written = {name: list(members) for name, _weight, members in SIGNAL_POOL}
    found = {
        "side": [[state_text(state), side] for state, side in pools.side],
        "signal": [[name, weight, written.get(name)
                    or [state_text(state) for state in members]]
                   for name, weight, members in pools.signal],
        "footing": {kind: [state_text(state) for state in states]
                    for kind, states in pools.footing.items()},
    }
    if pools.items:
        found["items"] = [[item, size, list(sizes)] for item, size, sizes in pools.items]
    if pools.containers:
        found["containers"] = [state_text(state) for state in pools.containers]
    if pools.analogs:
        found["analogs"] = [state_text(state) for state in pools.analogs]
    return found


def pools_from_json(document: dict) -> Pools:
    """The pools a fixture keeps, read back as :func:`make_pools` makes
    them; an item pool it does not keep is empty."""
    side = tuple((_state(text), each) for text, each in document["side"])
    signal = tuple((name, weight, _members(members))
                   for name, weight, members in document["signal"])
    footing = {kind: tuple(_state(text) for text in states)
               for kind, states in document["footing"].items()}
    items = tuple((item, size, tuple(sizes))
                  for item, size, sizes in document.get("items", ()))
    containers = tuple(_state(text) for text in document.get("containers", ()))
    analogs = tuple(_state(text) for text in document.get("analogs", ()))
    return Pools(side, signal, footing, items, containers, analogs)


def _signal_draw(dice: Dice, pools: Pools, *, far: bool) -> BlockState:
    """One cell drawn from the signal pool: a category by weight (air
    weighing 70 at radius 3), then one of its members."""
    weights = [FAR_AIR if far and name == "air" else weight
               for name, weight, _members_ in pools.signal]
    category = pools.signal[dice.weighted(weights)][2]
    return category[dice.below(len(category))]


# --------------------------------------------------------------------------
# The drawn sweeps
# --------------------------------------------------------------------------

#: Every offset within taxicab 3 of the center (63), in (y, z, x) order.
BALL = tuple(sorted(((dx, dy, dz) for dx in range(-3, 4) for dy in range(-3, 4)
                     for dz in range(-3, 4) if abs(dx) + abs(dy) + abs(dz) <= 3),
                    key=lambda c: (c[1], c[2], c[0])))

WIRE_SHAPE_ASKS = ("conn", *(f"side:{side}" for side in HORIZONTAL),
                   *(f"shape:{side}" for side in SIDES))

SIGNAL_ASKS = (*(f"w:{side}" for side in SIDES), *(f"s:{side}" for side in SIDES),
               *(f"ci:{side}:{flag}" for side in HORIZONTAL for flag in ("t", "f")),
               *(f"own:{side}" for side in SIDES), *(f"owns:{side}" for side in SIDES),
               "into", "best", "has", "block")

_UPDATE_SHARED = (*(f"shape:{side}" for side in SIDES), "neighbor", "survives")
UPDATE_ASKS = {
    "dust": (*_UPDATE_SHARED, "target", "incoming", "block", "conn"),
    "repeater": (*_UPDATE_SHARED, "locked", "input", "alt", "prio"),
    "torch": (*_UPDATE_SHARED, "fed"),
    "wall torch": (*_UPDATE_SHARED, "fed"),
    "lamp": (*_UPDATE_SHARED, "fed"),
    "lever": _UPDATE_SHARED,
}

#: The update sweep's centers: a family, its block and its weight.
UPDATE_CENTERS = (("dust", WIRE, 30), ("repeater", "minecraft:repeater", 25),
                  ("torch", "minecraft:redstone_torch", 8),
                  ("wall torch", "minecraft:redstone_wall_torch", 8),
                  ("lamp", "minecraft:redstone_lamp", 15),
                  ("lever", "minecraft:lever", 14))

#: Wire shape, part A: what lies over a side placement, under it and over
#: the dust, and the dust as stored.
_OVER_SIDE = ("air", "cross3", "stone")
_UNDER_SIDE = ("air", "cross5", "stone")
_OVER_DUST = ("air", "stone", "glass")
_STORED = ("dot0", "cross0", "line7", "climb2")
_JOINED = ("none", "side", "up")
#: Wire shape's part C, drawn whole: every case past parts A and B.
PART_C = 4096


def _named(word: str) -> BlockState:
    return {"air": _state(AIR), "stone": _state(STONE), "glass": _state(GLASS),
            "dot0": _dot(0), "cross0": _dust(0), "cross3": _dust(3),
            "cross5": _dust(5), "line7": _dust(7, west="none", east="none"),
            "climb2": _dust(2, north="up", east="side", south="none", west="none"),
            }[word]


def _parts(pools: Pools) -> tuple:
    """How many cases wire shape's parts A and B hold."""
    return (len(pools.side) * 3 * 3 * 3 * len(_STORED), 81 * 81 + 81 * len(_STORED))


def _pattern(number: int) -> tuple:
    """Four base-3 digits, for north, south, west and east."""
    digits = []
    for _side in HORIZONTAL:
        digits.append(number % 3)
        number //= 3
    return tuple(digits)


def _beside(cells: dict, side: str, outcome: int, dice: Dice) -> None:
    """Make ``side`` of the dust join it ``none`` (air beside), ``side``
    (dust beside) or ``up`` (stone beside, dust on it)."""
    dx, _dy, dz = STEP[side]
    if outcome == 1:
        cells[(dx, 0, dz)] = _dust(dice.below(16))
    elif outcome == 2:
        cells[(dx, 0, dz)] = _state(STONE)
        cells[(dx, 1, dz)] = _dust(dice.below(16))


def wire_shape_case(index: int, pools: Pools) -> Generated:
    """A dust and what its shape rule reads, stone under it. Part A: each
    side placement by what lies over and under it and over the dust, and
    four stored dusts. Part B: every pattern of the four sides' joins
    against every stored pattern, air over the dust, the power drawn; then
    every join pattern against the four stored dusts under stone. Part C:
    every neighbor the rule reads drawn from the pools, the dust any of its
    states, what it stands on drawn 80% of the time from what holds it."""
    dice = Dice(SWEEP_IDS["wire_shape"], index)
    part_a, part_b = _parts(pools)
    cells = {(0, -1, 0): _state(STONE)}
    if index < part_a:
        rest, stored = divmod(index, len(_STORED))
        rest, over_dust = divmod(rest, 3)
        rest, under = divmod(rest, 3)
        placement, over = divmod(rest, 3)
        state, side = pools.side[placement]
        dx, _dy, dz = STEP[side]
        cells[(dx, 0, dz)] = state
        cells[(dx, 1, dz)] = _named(_OVER_SIDE[over])
        cells[(dx, -1, dz)] = _named(_UNDER_SIDE[under])
        cells[(0, 1, 0)] = _named(_OVER_DUST[over_dust])
        cells[O] = _named(_STORED[stored])
    elif index < part_a + part_b:
        n = index - part_a
        if n < 81 * 81:
            joins, stored = divmod(n, 81)
            sides = {side: _JOINED[digit]
                     for side, digit in zip(HORIZONTAL, _pattern(stored))}
            center = _dust(dice.below(16), **sides)
            above = "air"
        else:
            joins, which = divmod(n - 81 * 81, len(_STORED))
            center = _named(_STORED[which])
            above = "stone"
        for side, outcome in zip(HORIZONTAL, _pattern(joins)):
            _beside(cells, side, outcome, dice)
        cells[(0, 1, 0)] = _named(above)
        cells[O] = center
    else:
        cells[O] = dice.pick(every_state(WIRE))
        placed = [state for state, _side in pools.side]
        for side in HORIZONTAL:
            dx, _dy, dz = STEP[side]
            if dice.below(2):
                cells[(dx, 0, dz)] = dice.pick(placed)
            else:
                cells[(dx, 0, dz)] = _signal_draw(dice, pools, far=False)
            cells[(dx, 1, dz)] = _signal_draw(dice, pools, far=False)
            cells[(dx, -1, dz)] = _signal_draw(dice, pools, far=False)
        cells[(0, 1, 0)] = _signal_draw(dice, pools, far=False)
        if dice.below(100) < 80:
            cells[(0, -1, 0)] = dice.pick(pools.footing["dust"])
        else:
            cells[(0, -1, 0)] = _signal_draw(dice, pools, far=False)
    return Generated("wire_shape", index, O, _laid(cells), WIRE_SHAPE_ASKS)


def signal_case(index: int, pools: Pools) -> Generated:
    """A ball of radius 3 drawn from the signal pool, cell by cell in ``(y,
    z, x)`` order, every local-power question asked at its center."""
    dice = Dice(SWEEP_IDS["signal"], index)
    cells = {offset: _signal_draw(dice, pools, far=sum(map(abs, offset)) == 3)
             for offset in BALL}
    return Generated("signal", index, O, _laid(cells), SIGNAL_ASKS)


def update_case(index: int, pools: Pools) -> Generated:
    """A cell of the five families: the family by weight and any of its
    states, then what it stands on, drawn 80% of the time from the blocks
    that hold it so, then the rest of the ball from the signal pool."""
    dice = Dice(SWEEP_IDS["update"], index)
    family, block, _weight = UPDATE_CENTERS[dice.weighted(
        [weight for _family, _block, weight in UPDATE_CENTERS])]
    center = dice.pick(every_state(block))
    cells = {O: center}
    foot = None
    rule = footing(center.name, center.properties)
    if rule:
        side, kind = rule[0]
        foot = STEP[side]
        if dice.below(100) < 80:
            cells[foot] = dice.pick(pools.footing[kind])
        else:
            cells[foot] = _signal_draw(dice, pools, far=False)
    for offset in BALL:
        if offset not in cells:
            cells[offset] = _signal_draw(dice, pools, far=sum(map(abs, offset)) == 3)
    return Generated("update", index, O, _laid(cells), UPDATE_ASKS[family])


# --------------------------------------------------------------------------
# The hand cases
# --------------------------------------------------------------------------


def _floor(cells: dict, xs, zs=(0,)) -> dict:
    """``cells`` with stone at ``y = -1`` under every ``(x, z)`` given,
    where nothing is listed there already."""
    out = dict(cells)
    for x in xs:
        for z in zs:
            out.setdefault((x, -1, z), STONE)
    return out


def _hand_list() -> list:
    """``(name, cells, asks, expect)`` for each hand case, a named case
    then its twins: 40 in all."""
    S, G = STONE, GLASS
    out = []

    def add(name, cells, asks, expect):
        out.append((name, cells, tuple(asks), dict(expect)))

    own = ("own:west", "own:up", "own:down")
    add("dot_gives_nothing_sideways",
        {(0, -1, 0): S, O: _dot(15), (1, 0, 0): G}, own,
        {"own:west": "0", "own:up": "15", "own:down": "0"})
    add("cross_gives_sideways",
        {(0, -1, 0): S, O: _dust(15), (1, 0, 0): G}, own, {"own:west": "15"})

    under = {(0, -1, 0): S, O: S, (0, 1, 0): _dust(15), (1, -1, 0): S, (1, 0, 0): LAMP}
    add("dust_powers_the_block_under_it", under, ("has@1,0,0",), {"has@1,0,0": "1"})
    add("dust_on_glass_powers_nothing_beside_it", {**under, O: G}, ("has@1,0,0",),
        {"has@1,0,0": "0"})

    ahead = _floor({(-3, 0, 0): LEVER_ON, (-2, 0, 0): _line_ew(15),
                    (-1, 0, 0): _line_ew(14), O: S, (1, 0, 0): LAMP}, range(-3, 2))
    add("dust_powers_the_block_it_points_into", ahead, ("has@1,0,0",),
        {"has@1,0,0": "1"})
    add("dust_that_turns_aside_powers_nothing_ahead",
        _floor({**ahead, (-1, 0, 1): _dust(14), (-1, 0, -1): _dust(14)}, (-1,), (-1, 1)),
        ("has@1,0,0",), {"has@1,0,0": "0"})

    climb = {(0, -1, 0): S, O: _dust(15), (1, 0, 0): G, (1, 1, 0): _dust(0)}
    add("dust_climbs_onto_glass", climb, ("incoming@1,1,0",), {"incoming@1,1,0": "14"})
    down = {(0, -1, 0): S, O: _dust(0), (1, 0, 0): G, (1, 1, 0): _dust(15)}
    add("dust_does_not_come_down_off_glass", down, ("incoming@0,0,0",),
        {"incoming@0,0,0": "0"})
    add("dust_comes_down_off_stone", {**down, (1, 0, 0): S}, ("incoming@0,0,0",),
        {"incoming@0,0,0": "14"})
    add("a_conductor_over_the_dust_cuts_the_climb",
        {**down, (1, 0, 0): S, (0, 1, 0): S}, ("incoming@0,0,0",),
        {"incoming@0,0,0": "0"})

    hides = _floor({(-1, 0, 0): _dust(15), O: S, (1, 0, 0): _dust(0)}, range(-1, 2))
    three = ("block@1,0,0", "best@1,0,0", "target@1,0,0")
    add("a_conductor_hides_dust_from_dust", hides, three,
        {"block@1,0,0": "0", "best@1,0,0": "15", "target@1,0,0": "0"})
    add("a_repeater_passes_what_dust_cannot",
        {**hides, O: _repeater("west", powered=True)}, three,
        {"block@1,0,0": "15", "target@1,0,0": "15"})

    dark = _floor({O: S, (0, 1, 0): TORCH, (1, 0, 0): _wall_lever("east", True)},
                  range(0, 2))
    add("a_torch_on_a_strongly_powered_block_goes_dark", dark,
        ("fed@0,1,0", "neighbor@0,1,0"),
        {"fed@0,1,0": "1", "neighbor@0,1,0": "tick:2:NORMAL"})
    add("a_torch_on_glass_stays_lit", {**dark, O: G}, ("fed@0,1,0", "neighbor@0,1,0"),
        {"fed@0,1,0": "0", "neighbor@0,1,0": "none"})

    fed = _floor({(-2, 0, 0): LEVER_ON, (-1, 0, 0): _line_ew(15),
                  O: _repeater("west")}, range(-2, 2))
    add("a_repeater_takes_its_input_at_its_facing", fed, ("input", "neighbor"),
        {"input": "15", "neighbor": "tick:2:HIGH"})
    add("a_repeater_facing_away_takes_nothing", {**fed, O: _repeater("east")},
        ("input", "neighbor"), {"input": "0", "neighbor": "none"})

    lock = _floor({O: _repeater("north"), (1, 0, 0): _repeater("east", powered=True)},
                  range(0, 2))
    add("a_powered_diode_beside_locks_a_repeater", lock, ("locked", "shape:east"),
        {"locked": "1",
         "shape:east": str(_state(_repeater("north", locked=True)))})
    add("powered_dust_beside_does_not_lock", {**lock, (1, 0, 0): _dust(15)},
        ("locked", "shape:east"), {"locked": "0", "shape:east": "same"})

    held = _floor({O: _repeater("north", locked=True, powered=True),
                   (1, 0, 0): _repeater("east", powered=True)}, range(0, 2), (-1, 0))
    add("a_locked_repeater_holds_either_way", held, ("neighbor",),
        {"neighbor": "none"})
    add("a_locked_repeater_holds_unpowered",
        {**held, O: _repeater("north", locked=True), (0, 0, -1): LEVER_ON},
        ("neighbor",), {"neighbor": "none"})

    lamp = _floor({O: LAMP, (1, 0, 0): LEVER_ON}, range(0, 2))
    add("a_lamp_lights_at_once", lamp, ("neighbor",),
        {"neighbor": f"set:{_state(LAMP_LIT)}"})
    add("a_lamp_goes_dark_after_4", {**lamp, O: LAMP_LIT, (1, 0, 0): LEVER_OFF},
        ("neighbor",), {"neighbor": "tick:4:NORMAL"})

    add("block_power_15_needs_no_dust",
        _floor({O: _dust(3), (1, 0, 0): REDSTONE_BLOCK, (-1, 0, 0): _dust(15)},
               range(-1, 2)),
        ("target", "block"), {"target": "15", "block": "15"})

    hangs = _floor({O: S, (1, 0, 0): _wall_lever("east", True), (-1, 0, 0): LAMP},
                   range(-1, 2), (0, 1))
    add("a_lever_strongly_powers_what_it_hangs_on", hangs, ("has@-1,0,0",),
        {"has@-1,0,0": "1"})
    add("a_lever_beside_a_block_powers_it_weakly",
        {**hangs, (1, 0, 0): _wall_lever("north", True), (1, 0, 1): S},
        ("has@-1,0,0",), {"has@-1,0,0": "0"})

    trapdoor = {(0, -1, 0): S, O: _dust(0), (1, 0, 0): _trapdoor("bottom"),
                (1, 1, 0): _dust(0)}
    add("dust_climbs_a_trapdoor_side_on", trapdoor, ("side:east",),
        {"side:east": "side"})
    add("dust_climbs_glass_up", {**trapdoor, (1, 0, 0): G}, ("side:east",),
        {"side:east": "up"})
    add("a_conductor_over_the_dust_stops_the_trapdoor_climb",
        {**trapdoor, (0, 1, 0): S}, ("side:east",), {"side:east": "none"})

    stands = ("survives", "shape:down", "neighbor")
    add("dust_stands_on_a_hopper", {(0, -1, 0): HOPPER, O: _dust(0)}, stands,
        {"survives": "1"})
    add("dust_falls_off_a_bottom_slab", {(0, -1, 0): BOTTOM_SLAB, O: _dust(0)}, stands,
        {"survives": "0", "shape:down": "air", "neighbor": "remove"})

    loop = _floor({O: S, (1, 0, 0): _wall_torch("east", True)}, range(0, 3), range(0, 3))
    path = ((2, 0, 0), (2, 0, 1), (2, 0, 2), (1, 0, 2), (0, 0, 2), (0, 0, 1))
    for power, cell in zip(range(15, 9, -1), path):
        loop[cell] = _dust(power)
    add("a_torch_whose_dust_returns_to_its_block_never_rests", loop,
        ("neighbor@1,0,0",), {"neighbor@1,0,0": "tick:2:NORMAL"})
    unlit = {**loop, (1, 0, 0): _wall_torch("east", False)}
    for cell in path:
        unlit[cell] = _dust(0)
    add("the_torch_loop_unlit_has_no_rest", unlit, ("neighbor@1,0,0",),
        {"neighbor@1,0,0": "tick:2:NORMAL"})

    lever = {(1, 0, 0): _wall_lever("east", False)}
    add("a_lever_without_its_wall_breaks", lever, ("shape:west@1,0,0",),
        {"shape:west@1,0,0": "air"})
    add("a_lever_on_its_wall_stays", {**lever, O: S}, ("shape:west@1,0,0",),
        {"shape:west@1,0,0": "same"})

    add("a_repeater_stands_on_glass", {(0, -1, 0): G, O: _repeater("north")},
        ("survives",), {"survives": "1"})
    add("a_repeater_falls_off_a_bottom_slab",
        {(0, -1, 0): BOTTOM_SLAB, O: _repeater("north")}, ("survives",),
        {"survives": "0"})

    add("a_torch_does_not_stand_on_a_hopper", {(0, -1, 0): HOPPER, O: TORCH},
        ("survives", "shape:down"), {"survives": "0", "shape:down": "air"})
    add("a_torch_stands_on_a_top_slab", {(0, -1, 0): TOP_SLAB, O: TORCH},
        ("survives", "shape:down"), {"survives": "1"})

    every = (*(f"shape:{side}" for side in SIDES), "neighbor")
    alone = {(0, -1, 0): S, O: _dot(0)}
    add("a_dot_with_nothing_round_it_rests", alone, every,
        {**{f"shape:{side}": "same" for side in SIDES}, "neighbor": "none"})
    line = str(_dust(0, north="none", south="none"))
    add("a_dot_beside_a_lever_becomes_a_line",
        {**alone, (1, 0, 0): LEVER_ON, (1, -1, 0): S}, every,
        {"shape:up": line, "shape:east": line, "neighbor": f"set:{_dot(15)}"})
    return out


def hand_cases() -> tuple:
    """The 40 hand cases, as :class:`Generated` cases of the ``hand``
    sweep, in their written order."""
    return tuple(Generated("hand", index, O, _laid(cells), asks, name=name,
                           expect=expect)
                 for index, (name, cells, asks, expect) in enumerate(_hand_list()))


# --------------------------------------------------------------------------
# The settle circuits
# --------------------------------------------------------------------------


class Spine(NamedTuple):
    """One spine of a settle circuit: its lever, its end lamp, its lamps
    (taps, spurs' ends and the end lamp), its cells as written, and the
    stage kinds it holds."""

    lever: tuple
    end: tuple
    lamps: tuple
    cells: dict
    kinds: frozenset


class Circuit(NamedTuple):
    """A settle circuit as written: its number, its spines, and its cells
    with the floor under them."""

    number: int
    spines: tuple
    cells: dict


def _spine(dice: Dice, z: int, away: int) -> Spine:
    """A spine at ``z``: a floor lever at ``x = 0``, two to six stages each
    in its own run of ``x``, then a lamp, on a stone floor running from ``x =
    -1`` to one past the lamp under the spine and under every tap and spur,
    which turn ``away`` from the other spine. A tap or a spur leaves two
    columns between it and the next, so no two of them meet."""
    cells = {(0, 0, z): LEVER_OFF}
    kinds = set()
    lamps = []
    beside = []          # (x, length) of every tap and spur: z + away * 1..length
    x = 1
    for _stage in range(2 + dice.below(5)):
        kind = STAGES[dice.weighted([weight for _kind, weight in STAGES])][0]
        kinds.add(kind)
        if kind == "dust":
            length = dice.pick(DUST_LENGTHS)
            for step in range(length):
                cells[(x + step, 0, z)] = _dust(0)
            modifier = dice.below(4)
            at = x + dice.below(length)
            if modifier < 2 and all(abs(at - other) >= 2 for other, _n in beside):
                if modifier == 0:
                    kinds.add("tap")
                    cells[(at, 0, z + away)] = LAMP
                    lamps.append((at, 0, z + away))
                    beside.append((at, 1))
                else:
                    kinds.add("branch")
                    spur = 1 + dice.below(3)
                    for step in range(1, spur + 1):
                        cells[(at, 0, z + away * step)] = _dust(0)
                    cells[(at, 0, z + away * (spur + 1))] = LAMP
                    lamps.append((at, 0, z + away * (spur + 1)))
                    beside.append((at, spur + 1))
            x += length
        elif kind == "repeater":
            cells[(x, 0, z)] = _repeater("west", delay=1 + dice.below(4))
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = _repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = _wall_torch("east", True)
            x += 2
        else:
            block = STONE if kind == "climb_stone" else GLASS
            cells[(x, 0, z)] = _dust(0)
            cells[(x + 1, 0, z)] = block
            cells[(x + 1, 1, z)] = _dust(0)
            cells[(x + 2, 0, z)] = _dust(0)
            x += 3
    cells[(x, 0, z)] = LAMP
    lamps.append((x, 0, z))
    for floor_x in range(-1, x + 2):
        cells[(floor_x, -1, z)] = STONE
    for at, length in beside:
        for step in range(1, length + 1):
            cells[(at, -1, z + away * step)] = STONE
    return Spine((0, 0, z), (x, 0, z), tuple(sorted(lamps)), cells, frozenset(kinds))


def circuit(number: int) -> Circuit:
    """Settle circuit ``number``: spine A at ``z = 0``, and one time in
    three spine B at ``z = 6``, the two six apart with every tap and spur
    turned from the other, so five empty rows lie between them."""
    dice = Dice(SWEEP_IDS["settle"], number)
    spines = [_spine(dice, 0, -1)]
    if dice.below(3) == 0:
        spines.append(_spine(dice, 6, 1))
    cells = {}
    for spine in spines:
        cells.update(spine.cells)
    return Circuit(number, tuple(spines), _laid(cells))


#: The six classes of the five phase 1 families and their words, written
#: out here rather than read from the model's ``redstone.FAMILIES``: what
#: the phase 1 sweeps classify their cells by -- the ``signal`` sweep's
#: center (:func:`_center_class`), the ``update`` sweep's stratum and the
#: ``settle`` sweep's questions (:func:`settle_asks`) -- frozen as they were
#: when those sweeps were committed. The model judges more families as it
#: grows, and a class it gains would otherwise move phase 1 strata and asks
#: (a hopper at a ``signal`` center is ``inert`` here, and would be a family
#: of its own), which gate 4 refuses while the game is unchanged.
PHASE1_FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
})


def _family_word(state, families=PHASE1_FAMILIES) -> str | None:
    """The family of ``state``'s block in ``families`` (the phase 1
    families unless another table is given), by its own class, or None."""
    chain = classes_of(state.name)
    return families.get(chain[0]) if chain else None


def _family_cells(cells: dict) -> list:
    """The cells of the five phase 1 families, in ``(y, z, x)`` order."""
    return [cell for cell in _ordered(cells) if _family_word(cells[cell])]


def settle_asks(cells: dict) -> tuple:
    """Every cell of the five phase 1 families (:data:`PHASE1_FAMILIES`):
    its shape update from each side and its neighbor update, cell by cell in
    ``(y, z, x)`` order."""
    asks = []
    for x, y, z in _family_cells(cells):
        at = f"@{x},{y},{z}"
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
    return tuple(asks)


def _readings(cells: dict, lamps) -> dict:
    return {lamp: ("lit" if cells[lamp].properties["lit"] == "true" else "dark")
            for lamp in lamps}


class Unsettled(Exception):
    """The model could not settle a circuit the grammar makes feed-forward."""


def _settled(view, cells, forced=None) -> dict:
    found = redstone.settle(view, list(cells), forced=forced)
    unknown = {cell: value for cell, value in found.states.items()
               if isinstance(value, redstone.Unknown)}
    if unknown:
        cell = min(unknown)
        raise Unsettled(f"{cell}: {unknown[cell].reason}")
    return {**cells, **found.states}


def settle_cases(number: int) -> tuple:
    """Every configuration of settle circuit ``number``, as cases: at rest
    (the model's settle of the circuit as written), and for each spine its
    lever thrown and settled again from rest, and that with the spine's end
    lamp flipped, which the game must not find at rest."""
    made = circuit(number)
    lamps = tuple(lamp for spine in made.spines for lamp in spine.lamps)
    rest = _settled(PlanView.of(made.cells), made.cells)
    out = [Generated("settle", SETTLE_SLOTS * number, O, _laid(rest),
                     settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_readings(rest, lamps))]
    view = PlanView.of(rest)
    for slot, spine in enumerate(made.spines):
        lever = rest[spine.lever]
        thrown = redstone.worked(lever)
        active = _settled(view, rest, forced={spine.lever: thrown})
        out.append(Generated("settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                             _laid(active), settle_asks(active), circuit=number,
                             kind="worked", driver=spine.lever,
                             loads=_readings(active, lamps)))
        end = active[spine.end]
        flipped = end.with_properties(lit="false" if end.properties["lit"] == "true"
                                      else "true")
        twin = {**active, spine.end: flipped}
        out.append(Generated("settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads=_readings(twin, lamps)))
    return tuple(out)


# --------------------------------------------------------------------------
# Block entities: the tiles a case of the item sweeps carries
# --------------------------------------------------------------------------

COMPARATOR = "minecraft:comparator"
CHEST = "minecraft:chest"
DROPPER_UP = "minecraft:dropper[facing=up,triggered=false]"

#: A fill's draw for each slot: empty, or a stack from the items pool.
FILL = (55, 45)

#: The blocks of the chest's rule a case draws, by id.
CHESTS = ("minecraft:chest", "minecraft:trapped_chest", "minecraft:waxed_copper_chest")

#: Each copper bulb block, which a comparator reads by its light.
BULBS = ("minecraft:copper_bulb", "minecraft:exposed_copper_bulb",
         "minecraft:weathered_copper_bulb", "minecraft:oxidized_copper_bulb",
         "minecraft:waxed_copper_bulb", "minecraft:waxed_exposed_copper_bulb",
         "minecraft:waxed_weathered_copper_bulb", "minecraft:waxed_oxidized_copper_bulb")


def _at(cell, side: str) -> tuple:
    dx, dy, dz = STEP[side]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _where(cell) -> str:
    return f"@{cell[0]},{cell[1]},{cell[2]}"


def _stack_text(slot, item: str, count: int, size=None) -> str:
    """One entry of a container's ``Items`` as SNBT: at ``slot`` (None
    leaves ``Slot`` out), with a ``max_stack_size`` component where
    ``size`` is a number, that component removed where it is ``0``."""
    parts = [] if slot is None else [f"Slot:{slot}b"]
    if size == 0:
        parts.append('components:{"!minecraft:max_stack_size":{}}')
    elif size is not None:
        parts.append(f'components:{{"minecraft:max_stack_size":{size}}}')
    parts += [f"count:{count}", f'id:"{item}"']
    return "{" + ",".join(parts) + "}"


def _tile(kind: str, entries=(), **numbers) -> TagCompound:
    """A block entity as a chunk stores it: of type ``kind``, holding the
    ``Items`` entries given (each :func:`_stack_text`), and an int for each
    of ``numbers``."""
    parts = [f'id:"{kind}"']
    if entries:
        parts.append("Items:[" + ",".join(entries) + "]")
    parts += [f"{key}:{value}" for key, value in numbers.items()]
    return parse_snbt("{" + ",".join(parts) + "}")


def _filled(kind: str, item: str, count: int, *, size=None) -> TagCompound:
    """A container of type ``kind`` holding ``count`` of one item, filled
    slot by slot, each slot up to its stack size (``size``, or the item's
    own)."""
    full = size if size is not None else item_registry.max_stack_size(item)
    entries, slot = [], 0
    while count > 0:
        entries.append(_stack_text(slot, item, min(full, count), size))
        count -= full
        slot += 1
    return _tile(kind, entries)


def _type_of(name: str):
    """The block entity type ``name`` holds, or None."""
    holds = block_entity_of(name)
    return None if holds is None else holds[0]


#: The block entity types whose ``Items`` the game loads, among the
#: containers the item sweeps draw: what a fill is written for.
_LOADS_ITEMS = frozenset(_type_of(block) for block in CONTAINER_BLOCKS)


def _fill(dice: Dice, pools: Pools, slots: int, *, skip=()) -> list:
    """A container's ``Items``, slot by slot: each slot empty by
    :data:`FILL`'s weight, else a stack of an item from the items pool,
    one draw in four carrying a stack-size component, and one in twenty
    holding more than its size, up to 99. ``skip`` are slots left empty."""
    entries = []
    for slot in range(slots):
        if dice.weighted(FILL) == 0 or slot in skip:
            continue
        item, size, sizes = dice.pick(pools.items)
        component = None
        if dice.below(4) == 0:
            component = size = dice.pick(sizes)
        if size < 99 and dice.below(20) == 0:
            count = size + 1 + dice.below(99 - size)
        else:
            count = 1 + dice.below(size)
        entries.append(_stack_text(slot, item, count, component))
    return entries


def _comparator_tile(dice: Dice) -> TagCompound:
    """A comparator's block entity: its ``OutputSignal`` from 0 to 15, or
    left out (one draw in seventeen), which the game reads as 0."""
    output = dice.below(17)
    if output == 16:
        return _tile(_type_of(COMPARATOR))
    return _tile(_type_of(COMPARATOR), OutputSignal=output)


def _tiles_for(dice: Dice, pools: Pools, cells: dict, given: dict, *,
               fill: bool = True) -> dict:
    """A tile for every cell of ``cells`` whose block holds a block entity,
    in ``(y, z, x)`` order: the one ``given`` where there is one; else a
    comparator's drawn output, a container's fill (where ``fill``), or the
    bare type, which the game's loader fills with its defaults."""
    tiles = {}
    for cell in _ordered(cells):
        if cell in given:
            tiles[cell] = given[cell]
            continue
        state = _state(cells[cell])
        holds = block_entity_of(state.name)
        if holds is None or state_text(state) == AIR:
            continue
        kind, slots = holds
        if state.name == COMPARATOR:
            tiles[cell] = _comparator_tile(dice)
        elif fill and kind in _LOADS_ITEMS and slots and slots > 0:
            tiles[cell] = _tile(kind, _fill(dice, pools, slots))
        else:
            tiles[cell] = _tile(kind)
    return tiles


def _floored(cells: dict) -> dict:
    """``cells`` with stone at ``y = -1`` under every block at ``y = 0``,
    where nothing is listed there already."""
    out = dict(cells)
    for (x, y, z), state in cells.items():
        if y == 0 and state_text(_state(state)) != AIR:
            out.setdefault((x, -1, z), STONE)
    return out


def _connected(facing: str, kind: str) -> str:
    """The side a chest half's other half stands on
    (``ChestBlock.getConnectedDirection``, javap, 26.3, 0-35): clockwise of
    its facing for a left half, counterclockwise otherwise."""
    clockwise = redstone.CLOCKWISE[facing]
    return clockwise if kind == "left" else OPPOSITE[clockwise]


def _chest(name: str = CHEST, facing: str = "north", kind: str = "single") -> str:
    return f"{name}[facing={facing},type={kind},waterlogged=false]"


def _comparator(facing: str = "north", mode: str = "compare", powered: bool = False) -> str:
    return (f"{COMPARATOR}[facing={facing},mode={mode},"
            f"powered={str(powered).lower()}]")


# --------------------------------------------------------------------------
# The hand cases of the items
# --------------------------------------------------------------------------

#: A hand case's comparator faces north from ``O``: the cell behind it, the
#: cell past that, and the cell east of it, one of its sides.
P1, P2, EAST = (0, 0, -1), (0, 0, -2), (1, 0, 0)

#: The items the hand cases name.
IRON, STONE_ITEM, PEARL = "minecraft:iron_ingot", "minecraft:stone", "minecraft:ender_pearl"


def _hand_item_list() -> list:
    """``(name, cells, asks, expect, tiles)`` for each hand case of the
    items, a named case then its twin (or its variants): the comparator,
    the hopper, the dispenser and the dropper, what the game loads of a
    container's ``Items`` and what a comparator reads of it, the chest's
    rule and its pairing, and the container a hopper finds."""
    out = []
    hopper = "minecraft:hopper[enabled=true,facing=down]"
    furnace = "minecraft:furnace[facing=north,lit=false]"
    comparator = _tile(_type_of(COMPARATOR), OutputSignal=0)

    def add(name, cells, asks, expect, tiles=None, *, twin=None):
        out.append((name if twin is None else f"{name}_{twin}", _floored(cells),
                    tuple(asks), dict(expect), dict(tiles or {})))

    def hopper_of(*entries):
        return _tile("minecraft:hopper", entries)

    # The hopper locks and unlocks by power alone, and ticks on its own.
    name = "a_hopper_locks_where_something_powers_it"
    locks = {O: hopper, EAST: LEVER_ON}
    tiles = {O: _tile("minecraft:hopper")}
    add(name, locks, ("has", "neighbor"),
        {"has": "1", "neighbor": "set:minecraft:hopper[enabled=false,facing=down]"}, tiles)
    add(name, {**locks, EAST: LEVER_OFF}, ("has", "neighbor"),
        {"has": "0", "neighbor": "none"}, tiles, twin="twin")
    name = "a_locked_hopper_unlocks_when_nothing_powers_it"
    locked = {O: "minecraft:hopper[enabled=false,facing=down]"}
    add(name, locked, ("neighbor",),
        {"neighbor": "set:minecraft:hopper[enabled=true,facing=down]"}, tiles)
    add(name, {**locked, EAST: REDSTONE_BLOCK}, ("neighbor",), {"neighbor": "none"}, tiles,
        twin="twin")
    name = "a_hopper_ticks_on_its_own"
    add(name, {O: hopper}, ("ticks",), {"ticks": "1"}, tiles)
    add(name, {O: _comparator()}, ("ticks",), {"ticks": "0"}, {O: comparator}, twin="twin")

    # The dispenser and the dropper fire on the rising edge, at their own
    # cell or the cell above, and reset when nothing powers them.
    dropper = {O: _tile("minecraft:dropper")}
    name = "a_dropper_fires_on_the_rising_edge"
    fires = {O: DROPPER_UP, EAST: LEVER_ON}
    add(name, fires, ("neighbor",),
        {"neighbor": "tick:4:NORMAL+set:minecraft:dropper[facing=up,triggered=true]"},
        dropper)
    add(name, {**fires, O: "minecraft:dropper[facing=up,triggered=true]"}, ("neighbor",),
        {"neighbor": "none"}, dropper, twin="twin")
    name = "a_dispenser_answers_power_at_the_cell_above"
    above = {O: "minecraft:dispenser[facing=north,triggered=false]", (2, 1, 0): STONE,
             (1, 1, 0): _wall_lever("west", True)}
    dispenser = {O: _tile("minecraft:dispenser")}
    add(name, above, ("has", "has@0,1,0", "neighbor"),
        {"has": "0", "has@0,1,0": "1",
         "neighbor": "tick:4:NORMAL+set:minecraft:dispenser[facing=north,triggered=true]"},
        dispenser)
    add(name, {O: above[O], (2, 2, 0): STONE, (1, 2, 0): _wall_lever("west", True)},
        ("has", "has@0,1,0", "neighbor"), {"has@0,1,0": "0", "neighbor": "none"},
        dispenser, twin="twin")
    name = "a_dropper_resets_when_nothing_powers_it"
    resets = {O: "minecraft:dropper[facing=up,triggered=true]"}
    add(name, resets, ("neighbor",),
        {"neighbor": "set:minecraft:dropper[facing=up,triggered=false]"}, dropper)
    add(name, {**resets, EAST: LEVER_ON}, ("neighbor",), {"neighbor": "none"}, dropper,
        twin="twin")

    # What a comparator reads of the block behind it, and past a conductor.
    singles = [_stack_text(slot, STONE_ITEM, 1) for slot in range(1, 5)]
    name = "a_comparator_reads_a_hopper_by_the_formula"
    reads = {O: _comparator(), P1: hopper}
    add(name, reads, ("input", "cout", "con"), {"input": "2", "cout": "2", "con": "1"},
        {O: comparator, P1: hopper_of(_stack_text(0, IRON, 41), *singles)})
    add(name, reads, ("input", "cout", "con"), {"input": "3"},
        {O: comparator, P1: hopper_of(_stack_text(0, IRON, 42), *singles)}, twin="twin")
    name = "a_comparator_reads_a_chest_through_a_block"
    through = {O: _comparator(), P1: STONE, P2: _chest()}
    stacked = {O: comparator, P2: _filled("minecraft:chest", STONE_ITEM, 64)}
    add(name, through, ("input",), {"input": "1+saw:Cat@0,1,-2+saw:ItemFrame@0,0,-2"},
        stacked)
    add(name, {**through, P1: GLASS}, ("input",), {"input": "0"}, stacked, twin="twin")
    iron46 = hopper_of(_stack_text(0, IRON, 46))
    name = "a_comparator_subtracts_its_side"
    subtracts = {O: _comparator(mode="subtract"), P1: hopper, EAST: _dust(2)}
    add(name, subtracts, ("alt", "cout", "con"), {"alt": "2", "cout": "1", "con": "1"},
        {O: comparator, P1: iron46})
    add(name, {**subtracts, O: _comparator()}, ("alt", "cout", "con"), {"cout": "3"},
        {O: comparator, P1: iron46}, twin="twin")
    name = "a_side_above_the_rear_turns_it_off"
    turned = {O: _comparator(), P1: hopper, EAST: REDSTONE_BLOCK}
    add(name, turned, ("cout", "con"), {"cout": "0", "con": "0"},
        {O: comparator, P1: iron46})
    add(name, {**turned, EAST: _dust(3)}, ("cout", "con"), {"cout": "3", "con": "1"},
        {O: comparator, P1: iron46}, twin="twin")

    # The chest's rule: blocked, double, its right half first.
    full = _filled("minecraft:chest", STONE_ITEM, 27 * 64)
    name = "a_blocked_chest_reads_nothing"
    blocked = {O: _comparator(), P1: _chest(), (0, 1, -1): STONE}
    add(name, blocked, ("analog:south@0,0,-1", "input"),
        {"analog:south@0,0,-1": "0", "input": "0"}, {O: comparator, P1: full})
    add(name, {**blocked, (0, 1, -1): GLASS}, ("analog:south@0,0,-1", "input"),
        {"analog:south@0,0,-1": "15+saw:Cat@0,1,-1"}, {O: comparator, P1: full},
        twin="twin")
    right, left = _chest(facing="east", kind="right"), _chest(facing="east", kind="left")
    halves = {O: _comparator(), P1: right, P2: left}
    both = "+saw:Cat@0,1,-2+saw:Cat@0,1,-1"
    name = "a_double_chest_reads_both_halves"
    add(name, halves, ("input",), {"input": "8" + both},
        {O: comparator, P1: full, P2: _tile("minecraft:chest")})
    add(name, {O: _comparator(), P1: right}, ("input",), {"input": "15+saw:Cat@0,1,-1"},
        {O: comparator, P1: full}, twin="twin")
    first = _tile("minecraft:chest", [_stack_text(0, STONE_ITEM, 4, 5),
                                      _stack_text(1, STONE_ITEM, 6, 7),
                                      _stack_text(2, STONE_ITEM, 4, 5)])
    second = _tile("minecraft:chest", [_stack_text(0, STONE_ITEM, 3, 5),
                                       _stack_text(1, STONE_ITEM, 4, 5)])
    name = "a_double_chest_sums_its_right_half_first"
    add(name, halves, ("input",), {"input": "1" + both},
        {O: comparator, P1: first, P2: second})
    add(name, halves, ("input",), {"input": "2" + both},
        {O: comparator, P1: second, P2: first}, twin="twin")

    # The comparator's tick and its block entity.
    name = "a_stale_comparator_ticks_to_its_reading"
    stale = {O: _comparator(), P1: hopper}
    iron320 = _filled("minecraft:hopper", IRON, 320)
    add(name, stale, ("neighbor", "tick"),
        {"neighbor": "tick:2:NORMAL",
         "tick": "set:minecraft:comparator[facing=north,mode=compare,powered=true]+out:15"},
        {O: comparator, P1: iron320})
    add(name, {**stale, O: _comparator(powered=True)}, ("neighbor", "tick"),
        {"neighbor": "none", "tick": "same"},
        {O: _tile(_type_of(COMPARATOR), OutputSignal=15), P1: iron320}, twin="twin")
    name = "a_subtract_comparator_keeps_a_powered_nobody_reads"
    kept = {O: _comparator(mode="subtract", powered=True), P1: hopper, EAST: _dust(3)}
    add(name, kept, ("neighbor", "tick"), {"neighbor": "tick:2:NORMAL", "tick": "same"},
        {O: comparator, P1: iron46})
    add(name, {**kept, O: _comparator(powered=True)}, ("neighbor", "tick"),
        {"tick": "out:3"}, {O: comparator, P1: iron46}, twin="twin")
    name = "a_comparator_gives_what_its_block_entity_stores"
    nine = {O: _tile(_type_of(COMPARATOR), OutputSignal=9)}
    add(name, {O: _comparator(powered=True)}, ("own:north",), {"own:north": "9"}, nine)
    add(name, {O: _comparator()}, ("own:north",), {"own:north": "0"}, nine, twin="twin")

    # What the game loads of a container's Items.
    def reading(name, entries, expect, twin_entries, twin_expect, block=hopper,
                kind="minecraft:hopper"):
        cells = {O: _comparator(), P1: block}
        add(name, cells, ("input",), {"input": expect},
            {O: comparator, P1: _tile(kind, entries)})
        add(name, cells, ("input",), {"input": twin_expect},
            {O: comparator, P1: _tile(kind, twin_entries)}, twin="twin")

    stacks = [_stack_text(slot, IRON, 64) for slot in range(4)]
    reading("the_game_loads_a_lenient_count", [*stacks, _stack_text(4, IRON, 120)], "12",
            [*stacks, _stack_text(4, IRON, 64)], "15")
    reading("a_later_entry_at_one_slot_replaces_the_first",
            [_stack_text(None, IRON, 64), _stack_text(0, STONE_ITEM, 1)], "1",
            [_stack_text(None, IRON, 64), _stack_text(1, STONE_ITEM, 1)], "3")
    reading("an_unknown_item_and_a_slot_past_the_container_are_dropped",
            [_stack_text(0, "minecraft:no_such_item", 64), _stack_text(9, IRON, 64)], "0",
            [_stack_text(0, STONE_ITEM, 64), _stack_text(9, IRON, 64)], "3")
    reading("a_stack_over_its_size_counts_whole", [_stack_text(0, PEARL, 64)], "12",
            [_stack_text(0, PEARL, 16)], "3")
    reading("the_stack_size_component_rounds_as_float32",
            [_stack_text(0, STONE_ITEM, 4, 7), _stack_text(1, STONE_ITEM, 6, 12)], "3",
            [_stack_text(0, STONE_ITEM, 4, 7), _stack_text(1, STONE_ITEM, 7, 12)], "4")
    reading("a_removed_stack_size_is_one", [_stack_text(0, STONE_ITEM, 5, 0)], "15",
            [_stack_text(0, STONE_ITEM, 5)], "1")
    name = "a_copper_bulb_reads_its_light"
    lit = {O: _comparator(), P1: f"{BULB}[lit=true,powered=false]"}
    add(name, lit, ("input",), {"input": "15"}, {O: comparator})
    add(name, {**lit, P1: f"{BULB}[lit=false,powered=false]"}, ("input",), {"input": "0"},
        {O: comparator}, twin="twin")
    reading("a_furnace_reads_by_the_formula", [_stack_text(0, IRON, 64)], "5",
            [_stack_text(0, IRON, 32)], "3", block=furnace, kind="minecraft:furnace")

    # The container a hopper finds where it pushes.
    name = "a_hopper_pushes_into_the_container_it_faces"
    pushes = {O: "minecraft:hopper[enabled=true,facing=east]"}
    into = {O: _tile("minecraft:hopper"), EAST: _tile("minecraft:chest")}
    add(name, {**pushes, EAST: _chest()}, ("cont@1,0,0",), {"cont@1,0,0": "block:1,0,0"},
        into)
    add(name, {**pushes, EAST: "minecraft:composter[level=3]"}, ("cont@1,0,0",),
        {"cont@1,0,0": "worldly:InputContainer"}, {O: into[O]}, twin="composter")
    add(name, pushes, ("cont@1,0,0",), {"cont@1,0,0": "none+saw:Entity@1,0,0"},
        {O: into[O]}, twin="air")
    add(name, {**pushes, EAST: right, (1, 0, -1): left}, ("cont@1,0,0",),
        {"cont@1,0,0": "double:1,0,0;1,0,-1"},
        {**into, (1, 0, -1): _tile("minecraft:chest")}, twin="double_chest")

    # The float32 product: the sum over the slots times 14 is rounded to a
    # float before it is floored, which the sums above do not decide.
    reading("the_product_rounds_to_a_float_before_it_is_floored",
            [_stack_text(slot, STONE_ITEM, 14, 14) for slot in range(3)]
            + [_stack_text(3, STONE_ITEM, 3, 14)], "10",
            [_stack_text(slot, STONE_ITEM, 14, 14) for slot in range(3)]
            + [_stack_text(3, STONE_ITEM, 2, 14)], "9")
    reading("a_furnace_reads_past_15_where_its_stack_overfills",
            [_stack_text(0, STONE_ITEM, 27, 7)], "19",
            [_stack_text(0, STONE_ITEM, 26, 7)], "18", block=furnace,
            kind="minecraft:furnace")

    # A single chest pairs with a half beside it only where every condition
    # holds: the same block, a half, its facing, and its other half's side
    # pointing back. Each near miss breaks one condition alone.
    for facing in HORIZONTAL:
        side = redstone.CLOCKWISE[facing]
        beside = STEP[side]
        cells = {O: _chest(facing=facing)}
        chests = {O: _tile("minecraft:chest"), beside: _tile("minecraft:chest")}
        asks = (f"shape:{side}", "neighbor")
        add(f"a_single_chest_pairs_with_a_half_pointing_at_it_facing_{facing}",
            {**cells, beside: _chest(facing=facing, kind="right")}, asks,
            {f"shape:{side}": str(_state(_chest(facing=facing, kind="left"))),
             "neighbor": "none"}, chests)
        misses = (("trapped_half", _chest("minecraft:trapped_chest", facing, "right"),
                   {**chests, beside: _tile("minecraft:trapped_chest")}),
                  ("single_chest", _chest(facing=facing), chests),
                  ("half_facing_otherwise", _chest(facing=OPPOSITE[facing], kind="left"),
                   chests),
                  ("half_pointing_away", _chest(facing=facing, kind="left"), chests))
        for miss, neighbor, tiles in misses:
            add(f"a_single_chest_facing_{facing}_keeps_beside_a_{miss}",
                {**cells, beside: neighbor}, asks,
                {f"shape:{side}": "same", "neighbor": "none"}, tiles)
    return out


_HAND_ITEMS: list = []


def hand_item_cases() -> tuple:
    """The hand cases of the items, as :class:`Generated` cases of the
    ``hand_items`` sweep, in their written order, each block of a case that
    holds a block entity given its tile (made once a process)."""
    if _HAND_ITEMS:
        return _HAND_ITEMS[0]
    out = []
    for index, (name, cells, asks, expect, tiles) in enumerate(_hand_item_list()):
        laid = _laid(cells)
        made = {cell: tiles[cell] for cell in _ordered(tiles)}
        for cell in _ordered(laid):
            kind = _type_of(laid[cell].name)
            if kind is not None and cell not in made:
                made[cell] = _tile(kind)
        out.append(Generated("hand_items", index, O, laid, asks, name=name, expect=expect,
                             tiles={cell: made[cell] for cell in _ordered(made)}))
    _HAND_ITEMS.append(tuple(out))
    return _HAND_ITEMS[0]


# --------------------------------------------------------------------------
# The analog sweep: a comparator and what it reads
# --------------------------------------------------------------------------

#: What stands behind an analog sweep's comparator, by weight: a container
#: with a fill, a state a comparator reads by its state alone, a copper
#: bulb, a conductor with the cell past it drawn as this one is, or another
#: block a diode's input reads.
REARS = (("container", 45), ("analog", 15), ("bulb", 8), ("conductor", 20), ("other", 12))
#: The other blocks, alike: dust of any state, glass, air, a powered
#: repeater facing into the comparator, a lever.
OTHER_REARS = ("dust", "glass", "air", "repeater", "lever")
#: The conductors a rear is drawn from.
CONDUCTORS = (STONE, SOUL_SAND, LAMP)
#: What stands at each side of the comparator.
ANALOG_SIDES = (("dust", 3), ("diode", 3), ("redstone block", 2), ("air", 3))
#: How often, in a hundred, a chest behind the comparator is double, and
#: what stands over a chest: stone (blocking it), glass, or nothing.
DOUBLE_CHEST = 40
OVER_CHEST = (("stone", 15), ("glass", 15), ("air", 70))


def _chest_family(name: str) -> bool:
    return "ChestBlock" in classes_of(name)


def _diode_facing_in(dice: Dice, side: str):
    """A repeater or a comparator, any of its states, whose output points
    back across ``side`` into the cell beside it: its ``facing``, the side
    it takes its input from, is ``side``."""
    block = dice.pick(("minecraft:repeater", COMPARATOR))
    return dice.pick([state for state in every_state(block)
                      if state.properties["facing"] == side])


def _draw_rear(dice: Dice, pools: Pools, cells: dict, given: dict, cell, facing: str, *,
               deep: bool) -> None:
    """Draw what stands at ``cell``, behind a comparator facing ``facing``
    or past the conductor behind it (``deep`` False): by :data:`REARS`. A
    container is filled; a chest is double with its partner
    :data:`DOUBLE_CHEST` in a hundred, its partner never on the
    comparator's side, and stone or glass stands over each half by
    :data:`OVER_CHEST`. A conductor behind the comparator has the cell past
    it drawn the same way, and three times in ten a powered wall lever on it
    or a lit torch beside it."""
    kind = REARS[dice.weighted([weight for _kind, weight in REARS])][0]
    if kind == "container":
        state = dice.pick(pools.containers)
        halves = [cell]
        if _chest_family(state.name) and dice.below(100) < DOUBLE_CHEST:
            own = dice.pick(("left", "right"))
            if _connected(state.properties["facing"], own) == OPPOSITE[facing]:
                own = {"left": "right", "right": "left"}[own]
            state = state.with_properties(type=own)
            partner = _at(cell, _connected(state.properties["facing"], own))
            other = {"left": "right", "right": "left"}[own]
            cells[partner] = state.with_properties(type=other)
            halves.append(partner)
        cells[cell] = state
        for half in halves:
            kind_ = _type_of(cells[half].name)
            given[half] = _tile(kind_, _fill(dice, pools, block_entity_of(cells[half].name)[1]))
            if _chest_family(state.name):
                over = OVER_CHEST[dice.weighted([w for _o, w in OVER_CHEST])][0]
                if over != "air":
                    cells[_at(half, "up")] = STONE if over == "stone" else GLASS
    elif kind == "analog":
        cells[cell] = dice.pick(pools.analogs)
    elif kind == "bulb":
        cells[cell] = dice.pick(every_state(dice.pick(BULBS)))
    elif kind == "conductor":
        cells[cell] = dice.pick(CONDUCTORS)
        if deep:
            _draw_rear(dice, pools, cells, given, _at(cell, facing), facing, deep=False)
            if dice.below(10) < 3:
                side = dice.pick((redstone.CLOCKWISE[facing],
                                  OPPOSITE[redstone.CLOCKWISE[facing]]))
                if dice.below(2):
                    cells[_at(cell, side)] = _wall_lever(side, True)
                else:
                    cells[_at(cell, side)] = TORCH
    else:
        other = dice.pick(OTHER_REARS)
        if other == "dust":
            cells[cell] = dice.pick(every_state(WIRE))
        elif other == "glass":
            cells[cell] = GLASS
        elif other == "repeater":
            cells[cell] = _repeater(facing, delay=1 + dice.below(4), powered=True)
        elif other == "lever":
            cells[cell] = dice.pick(every_state("minecraft:lever"))


def analog_case(index: int, pools: Pools) -> Generated:
    """A comparator at ``O`` -- any of its sixteen states, its output any
    from 0 to 15 or left out -- on stone, the cell it gives into air or,
    three times in ten, a repeater or a comparator facing any way (which
    decides its tick's priority); behind it a block drawn by
    :data:`REARS`; at each side dust, a diode facing in, a block of
    redstone or air. Asked everything a comparator works out, and what it
    reads of each analog block behind it."""
    dice = Dice(SWEEP_IDS["analog"], index)
    comparator = dice.pick(every_state(COMPARATOR))
    facing = comparator.properties["facing"]
    cells = {O: comparator}
    given = {O: _comparator_tile(dice)}
    front = _at(O, OPPOSITE[facing])
    if dice.below(10) < 3:
        cells[front] = dice.pick(every_state(dice.pick(("minecraft:repeater", COMPARATOR))))
    rear = _at(O, facing)
    _draw_rear(dice, pools, cells, given, rear, facing, deep=True)
    for side in (redstone.CLOCKWISE[facing], OPPOSITE[redstone.CLOCKWISE[facing]]):
        kind = ANALOG_SIDES[dice.weighted([weight for _kind, weight in ANALOG_SIDES])][0]
        if kind == "dust":
            cells[_at(O, side)] = dice.pick(every_state(WIRE))
        elif kind == "diode":
            cells[_at(O, side)] = _diode_facing_in(dice, side)
        elif kind == "redstone block":
            cells[_at(O, side)] = REDSTONE_BLOCK
    laid = _laid(_floored(cells))
    asks = ["input", "alt", "cout", "con", "out", "prio", "neighbor", "tick",
            f"own:{facing}"]
    for cell in (rear, _at(rear, facing)):
        state = laid.get(cell)
        if state is not None and mechanics(state.name, state.properties).analog:
            asks.append(f"analog:{OPPOSITE[facing]}{_where(cell)}")
    tiles = _tiles_for(dice, pools, laid, given)
    return Generated("analog", index, O, laid, tuple(asks), tiles=tiles)


# --------------------------------------------------------------------------
# The item update sweep: the four families and the containers at rest
# --------------------------------------------------------------------------

#: The item update sweep's centers: a family of the model's or a container
#: it judges at rest, its block and its weight.
ITEM_CENTERS = (("hopper", "minecraft:hopper", 35), ("dispenser", "minecraft:dispenser", 20),
                ("dropper", "minecraft:dropper", 15), ("comparator", COMPARATOR, 30),
                ("chest", CHEST, 12), ("barrel", "minecraft:barrel", 6),
                ("furnace", "minecraft:furnace", 4), ("smoker", "minecraft:smoker", 4),
                ("blast furnace", "minecraft:blast_furnace", 4))

#: The containers and the analog blocks beside the signal pool in an item
#: update ball, by weight.
CONTAINER_WEIGHT, ANALOG_WEIGHT = 5, 3

#: What a chest center's one drawn neighbor is to it, by weight: none of
#: the chest's blocks, another block's chest, a single chest of its block,
#: or a half of its block whose other half's side points back across that
#: side or away, facing as it does or otherwise.
CHEST_RELATIONS = (("none", 3), ("another block's", 3), ("single", 3),
                   ("pointing back, facing alike", 6), ("pointing back, facing otherwise", 3),
                   ("pointing away, facing alike", 3), ("pointing away, facing otherwise", 3))

#: How often, in a hundred, a barrel or a furnace center has a container
#: drawn over it, and beside it.
NEAR_CONTAINER = 35


def _item_draw(dice: Dice, pools: Pools, *, far: bool) -> BlockState:
    """One cell of an item update ball: the signal pool's categories, the
    containers and the analog blocks beside them, drawn again until the
    block is one whose every signal and analog reading the model reads
    (:func:`_read_whole`): a trapped chest beside a hopper, or a calibrated
    sculk sensor behind a comparator, is a question the model answers
    unknown and the game does not, which asks nothing of either."""
    categories = [*pools.signal, ("containers", CONTAINER_WEIGHT, pools.containers),
                  ("analogs", ANALOG_WEIGHT, pools.analogs)]
    weights = [FAR_AIR if far and name == "air" else weight
               for name, weight, _members_ in categories]
    while True:
        members = categories[dice.weighted(weights)][2]
        drawn = members[dice.below(len(members))]
        if _read_whole(drawn):
            return drawn


_WORLD_SIGNAL: list = []


def _read_whole(state) -> bool:
    """Whether the model reads every signal ``state`` gives and every analog
    reading a comparator takes of it: its block is none of those whose
    signal reads the world (``fixtures.machine_facts``), and its analog
    reading, where it has one, is a number or a rule of the model's."""
    if not _WORLD_SIGNAL:
        _WORLD_SIGNAL.append(machine_facts().world_signal)
    return state.name not in _WORLD_SIGNAL[0] and _analog_word(state) != "world"


def _relation(center, side: str, neighbor) -> str:
    """What the block on ``side`` of the single chest ``center`` is to it,
    in :data:`CHEST_RELATIONS`' words."""
    if neighbor is None or not _chest_family(neighbor.name):
        return "none"
    if neighbor.name != center.name:
        return "another block's"
    props = neighbor.properties
    if props["type"] == "single":
        return "single"
    back = _connected(props["facing"], props["type"]) == OPPOSITE[side]
    alike = props["facing"] == center.properties["facing"]
    return (f"pointing {'back' if back else 'away'}, facing "
            f"{'alike' if alike else 'otherwise'}")


def _chest_neighbor(dice: Dice, center, side: str, relation: str):
    """A chest of the relation drawn to ``center``, for the cell on
    ``side`` of it, or None where none of the relation can stand there."""
    facing = center.properties["facing"]
    if relation == "another block's":
        block = dice.pick(CHESTS[1:])
        return _state(_chest(block, dice.pick(HORIZONTAL),
                             dice.pick(("single", "left", "right"))))
    if relation == "single":
        return _state(_chest(facing=dice.pick(HORIZONTAL)))
    back = relation.startswith("pointing back")
    alike = relation.endswith("alike")
    found = [(each, kind) for each in HORIZONTAL for kind in ("left", "right")
             if (each == facing) == alike
             and (_connected(each, kind) == OPPOSITE[side]) == back]
    if not found:
        return None
    each, kind = dice.pick(found)
    return _state(_chest(facing=each, kind=kind))


def item_update_case(index: int, pools: Pools) -> Generated:
    """A cell of the four families, or a container judged at rest, by
    weight (:data:`ITEM_CENTERS`): a family any of its states, a chest
    single and dry, a barrel any, a furnace, smoker or blast furnace unlit
    with its input or its fuel slot empty. What it stands on drawn 80% of
    the time from the blocks that hold it so (the comparator's rigid top);
    a chest has one horizontal neighbor drawn by its relation to it, and no
    other chest beside it; a barrel or a furnace a container over it and
    beside it, each :data:`NEAR_CONTAINER` in a hundred; then the rest of
    the ball from the signal pool with the containers and the analog blocks
    beside it. Every block that holds a block entity is given its tile: the
    center's filled, and a comparator center's what it reads; any other
    container in the ball its bare type, since nothing asked reads what it
    holds."""
    dice = Dice(SWEEP_IDS["item_update"], index)
    kind, block, _weight = ITEM_CENTERS[dice.weighted(
        [weight for _kind, _block, weight in ITEM_CENTERS])]
    states = every_state(block)
    if kind == "chest":
        states = [state for state in states if state.properties["type"] == "single"
                  and state.properties["waterlogged"] == "false"]
    elif kind in ("furnace", "smoker", "blast furnace"):
        states = [state for state in states if state.properties["lit"] == "false"]
    center = dice.pick(states)
    cells = {O: center}
    given = {}
    holds = block_entity_of(center.name)
    if kind == "comparator":
        given[O] = _comparator_tile(dice)
    elif kind in ("furnace", "smoker", "blast furnace"):
        given[O] = _tile(holds[0], _fill(dice, pools, holds[1],
                                         skip=(dice.pick((0, 1)),)))
    else:
        given[O] = _tile(holds[0], _fill(dice, pools, holds[1]))
    rule = footing(center.name, center.properties)
    if rule:
        side, footed = rule[0]
        if dice.below(100) < 80:
            cells[STEP[side]] = dice.pick(pools.footing[footed])
        else:
            cells[STEP[side]] = _signal_draw(dice, pools, far=False)
    if kind == "chest":
        side = dice.pick(HORIZONTAL)
        relation = CHEST_RELATIONS[dice.weighted([w for _r, w in CHEST_RELATIONS])][0]
        if relation.startswith("pointing back, facing alike"):
            side = dice.pick((redstone.CLOCKWISE[center.properties["facing"]],
                              OPPOSITE[redstone.CLOCKWISE[center.properties["facing"]]]))
        if relation != "none":
            neighbor = _chest_neighbor(dice, center, side, relation)
            if neighbor is not None:
                cells[STEP[side]] = neighbor
    elif kind in ("barrel", "furnace", "smoker", "blast furnace"):
        if dice.below(100) < NEAR_CONTAINER:
            cells[STEP["up"]] = dice.pick(pools.containers)
        if dice.below(100) < NEAR_CONTAINER:
            cells[STEP[dice.pick(HORIZONTAL)]] = dice.pick(pools.containers)
    for offset in BALL:
        if offset in cells:
            continue
        far = sum(map(abs, offset)) == 3
        drawn = _item_draw(dice, pools, far=far)
        if kind == "chest" and offset in {STEP[side] for side in HORIZONTAL}:
            while _chest_family(drawn.name):
                drawn = _item_draw(dice, pools, far=far)
        cells[offset] = drawn
    laid = _laid(cells)
    asks = [*(f"shape:{side}" for side in SIDES), "neighbor"]
    if kind in ("hopper", "dispenser", "dropper", "comparator"):
        asks += ["survives", "ticks"]
    elif kind in ("chest", "barrel"):
        asks.append("ticks")
    if kind == "hopper":
        asks.append("has")
    elif kind in ("dispenser", "dropper"):
        asks += ["has", "has@0,1,0"]
    elif kind == "comparator":
        asks += ["input", "alt", "prio", "cout", "con", "out", "tick"]
        # What a comparator reads is filled: the container behind it, and
        # the one past a conductor there.
        rear = STEP[center.properties["facing"]]
        for cell in (rear, _at(rear, center.properties["facing"])):
            state = laid.get(cell)
            holds = None if state is None else block_entity_of(state.name)
            if holds is not None and holds[0] in _LOADS_ITEMS:
                given[cell] = _tile(holds[0], _fill(dice, pools, holds[1]))
    tiles = _tiles_for(dice, pools, laid, given, fill=False)
    return Generated("item_update", index, O, laid, tuple(asks), tiles=tiles)


# --------------------------------------------------------------------------
# The containers sweep: the container a hopper finds
# --------------------------------------------------------------------------

#: What a containers case's cell holds, by weight: a container, a
#: composter at any level, a chest half beside a partner drawn by
#: :data:`PARTNERS`, stone, or air. Its neighbors are drawn the same way.
CONTAINER_CENTERS = (("container", 50), ("composter", 10), ("chest half", 25),
                     ("stone", 8), ("air", 7))
#: How a chest half's partner stands: pairing with it, or failing on its
#: type (single, or the same half), its facing, or its block.
PARTNERS = (("pairs", 40), ("type", 20), ("facing", 20), ("block", 20))


def _container_draw(dice: Dice, pools: Pools):
    """One cell of a containers case, and the chest half's partner where
    the draw is one: ``(kind, state, partner or None)``."""
    kind = CONTAINER_CENTERS[dice.weighted([w for _k, w in CONTAINER_CENTERS])][0]
    if kind == "container":
        return kind, dice.pick(pools.containers), None
    if kind == "composter":
        return kind, dice.pick(every_state("minecraft:composter")), None
    if kind == "stone":
        return kind, _state(STONE), None
    if kind == "air":
        return kind, None, None
    block, facing = dice.pick(CHESTS), dice.pick(HORIZONTAL)
    own = dice.pick(("left", "right"))
    other = {"left": "right", "right": "left"}[own]
    fails = PARTNERS[dice.weighted([w for _p, w in PARTNERS])][0]
    partner_block, partner_facing, partner_kind = block, facing, other
    if fails == "type":
        partner_kind = dice.pick(("single", own))
    elif fails == "facing":
        partner_facing = dice.pick([each for each in HORIZONTAL if each != facing])
    elif fails == "block":
        partner_block = dice.pick([each for each in CHESTS if each != block])
    return (kind, _state(_chest(block, facing, own)),
            _state(_chest(partner_block, partner_facing, partner_kind)))


def containers_case(index: int, pools: Pools) -> Generated:
    """A cell drawn by :data:`CONTAINER_CENTERS` and its six neighbors drawn
    the same way, a chest half's partner standing at the side its other
    half would; asked the container a hopper finds there."""
    dice = Dice(SWEEP_IDS["containers"], index)
    _kind, state, partner = _container_draw(dice, pools)
    cells = {} if state is None else {O: state}
    if partner is not None:
        props = state.properties
        cells[_at(O, _connected(props["facing"], props["type"]))] = partner
    for side in SIDES:
        cell = _at(O, side)
        if cell in cells:
            continue
        _kind, drawn, _partner = _container_draw(dice, pools)
        if drawn is not None:
            cells[cell] = drawn
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False)
    return Generated("containers", index, O, laid, ("cont",), tiles=tiles)


# --------------------------------------------------------------------------
# The item settle circuits
# --------------------------------------------------------------------------

#: The stages an item settle spine is built from, with their weights: the
#: settle sweep's, then a comparator in the line, a comparator tapped
#: beside a run of dust reading a chest, and a run of dust over a hopper.
ITEM_STAGES = (*STAGES, ("comparator", 2), ("comparator_tap", 2), ("hopper_floor", 2))
#: The stages whose last cell on the spine is dust, which a comparator
#: stage and a comparator tap follow; any other draws a run of dust in
#: their place.
DUST_ENDED = ("dust", "hopper_floor", "climb_stone", "climb_glass")
#: The stages that start with dust, which never follow a comparator tap: the
#: tap's lamp stands beside the spine's next cell, its comparator powers it
#: strongly, and dust there would take that power back along the line to
#: the dust the comparator reads at its side -- a loop, whose rest no
#: settle can name. A repeater stands there in their place.
DUST_STARTED = ("dust", "hopper_floor", "climb_stone", "climb_glass", "comparator_tap")
#: How many stone a tapped comparator's chest holds, filled slot by slot:
#: none, one, 23, a stack, a full chest.
TAP_CHESTS = (0, 1, 23, 64, 1728)
#: One spine in three ends in a dropper facing up rather than a lamp.
DROPPER_END = 3
#: The families an item settle configuration asks of, and the containers
#: judged at rest beside them.
ITEM_FAMILIES = MappingProxyType({**redstone.FAMILIES, **redstone.CONTAINER_RESTS})


class ItemSpine(NamedTuple):
    """One spine of an item settle circuit: its lever, its end (a lamp or a
    dropper), its loads (lamps, hoppers and the end dropper), its cells and
    their tiles as written, and the stage kinds it holds."""

    lever: tuple
    end: tuple
    lamps: tuple
    cells: dict
    kinds: frozenset
    tiles: dict


class ItemCircuit(NamedTuple):
    """An item settle circuit as written: its number, its spines, its cells
    with the floor under them, and its tiles."""

    number: int
    spines: tuple
    cells: dict
    tiles: dict


def _fits(beside: list, low: int, high: int) -> bool:
    """Whether what is beside a spine from ``low`` to ``high`` leaves a
    column between it and everything else beside it."""
    return all(low - other_high >= 2 or other_low - high >= 2
               for other_low, other_high, _length in beside)


def _item_spine(dice: Dice, z: int, away: int) -> ItemSpine:
    """A spine at ``z`` as :func:`_spine` builds one, drawn from
    :data:`ITEM_STAGES`: a ``comparator`` stage (one cell, facing west, mode
    drawn) and a ``comparator_tap`` (beside the last cell of the run of dust
    before it, turned ``away``: a chest of a drawn count of stone, then a
    comparator facing west that reads it, its side that dust, then a lamp)
    follow a stage that ends in dust; a ``hopper_floor`` is a run of dust
    one cell of which stands on a hopper facing down. One spine in
    :data:`DROPPER_END` ends in a dropper facing up. Comparators are written
    at an output of 0, the chests, hoppers and the dropper with what they
    hold."""
    cells = {(0, 0, z): LEVER_OFF}
    tiles = {}
    kinds, loads, hoppers = set(), [], []
    beside = []          # (low x, high x, cells away from the spine)
    x, last, tapped = 1, None, False
    for _stage in range(2 + dice.below(5)):
        kind = ITEM_STAGES[dice.weighted([weight for _kind, weight in ITEM_STAGES])][0]
        if kind in ("comparator", "comparator_tap") and last not in DUST_ENDED:
            kind = "dust"
        if tapped and kind in DUST_STARTED:
            kind = "repeater"
        tapped = False
        if kind == "comparator_tap":
            low, high = x - 2, x
            if last not in ("dust", "hopper_floor") or not _fits(beside, low, high):
                kind = "dust"
            else:
                kinds.add(kind)
                count, mode = dice.pick(TAP_CHESTS), dice.pick(("compare", "subtract"))
                chest, reader, lamp = (low, 0, z + away), (x - 1, 0, z + away), (high, 0, z + away)
                cells[chest] = _chest()
                tiles[chest] = (_filled("minecraft:chest", STONE_ITEM, count) if count
                                else _tile("minecraft:chest"))
                cells[reader] = _comparator("west", mode)
                tiles[reader] = _tile(_type_of(COMPARATOR), OutputSignal=0)
                cells[lamp] = LAMP
                loads.append(lamp)
                beside.append((low, high, 1))
                tapped = True
                continue
        kinds.add(kind)
        if kind in ("dust", "hopper_floor"):
            length = dice.pick(DUST_LENGTHS)
            for step in range(length):
                cells[(x + step, 0, z)] = _dust(0)
            if kind == "hopper_floor":
                hoppers.append((x + dice.below(length), -1, z))
            else:
                modifier = dice.below(4)
                at = x + dice.below(length)
                if modifier < 2 and _fits(beside, at, at):
                    if modifier == 0:
                        kinds.add("tap")
                        cells[(at, 0, z + away)] = LAMP
                        loads.append((at, 0, z + away))
                        beside.append((at, at, 1))
                    else:
                        kinds.add("branch")
                        spur = 1 + dice.below(3)
                        for step in range(1, spur + 1):
                            cells[(at, 0, z + away * step)] = _dust(0)
                        cells[(at, 0, z + away * (spur + 1))] = LAMP
                        loads.append((at, 0, z + away * (spur + 1)))
                        beside.append((at, at, spur + 1))
            x += length
        elif kind == "repeater":
            cells[(x, 0, z)] = _repeater("west", delay=1 + dice.below(4))
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = _repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = _wall_torch("east", True)
            x += 2
        elif kind == "comparator":
            cells[(x, 0, z)] = _comparator("west", dice.pick(("compare", "subtract")))
            tiles[(x, 0, z)] = _tile(_type_of(COMPARATOR), OutputSignal=0)
            x += 1
        else:
            block = STONE if kind == "climb_stone" else GLASS
            cells[(x, 0, z)] = _dust(0)
            cells[(x + 1, 0, z)] = block
            cells[(x + 1, 1, z)] = _dust(0)
            cells[(x + 2, 0, z)] = _dust(0)
            x += 3
        last = kind
    if dice.below(DROPPER_END) == 0:
        kinds.add("dropper_end")
        cells[(x, 0, z)] = DROPPER_UP
        tiles[(x, 0, z)] = _tile("minecraft:dropper")
    else:
        cells[(x, 0, z)] = LAMP
    loads.append((x, 0, z))
    for floor_x in range(-1, x + 2):
        cells[(floor_x, -1, z)] = STONE
    for low, high, length in beside:
        for at in range(low, high + 1):
            for step in range(1, length + 1):
                cells[(at, -1, z + away * step)] = STONE
    for hopper in hoppers:
        cells[hopper] = HOPPER
        tiles[hopper] = _tile("minecraft:hopper")
        loads.append(hopper)
    return ItemSpine((0, 0, z), (x, 0, z), tuple(sorted(loads)), cells, frozenset(kinds),
                     tiles)


def item_circuit(number: int) -> ItemCircuit:
    """Item settle circuit ``number``: spine A at ``z = 0``, and one time in
    three spine B at ``z = 6``, as :func:`circuit` lays them."""
    dice = Dice(SWEEP_IDS["item_settle"], number)
    spines = [_item_spine(dice, 0, -1)]
    if dice.below(3) == 0:
        spines.append(_item_spine(dice, 6, 1))
    cells, tiles = {}, {}
    for spine in spines:
        cells.update(spine.cells)
        tiles.update(spine.tiles)
    laid = _laid(cells)
    return ItemCircuit(number, tuple(spines), laid,
                       {cell: tiles[cell] for cell in _ordered(tiles)})


def item_settle_asks(cells: dict) -> tuple:
    """Every cell of the families and the containers judged at rest
    (:data:`ITEM_FAMILIES`): its shape update from each side and its
    neighbor update, and a comparator's tick, cell by cell in ``(y, z, x)``
    order."""
    asks = []
    for cell in _ordered(cells):
        word = _family_word(cells[cell], ITEM_FAMILIES)
        if word is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
        if word == "comparator":
            asks.append(f"tick{at}")
    return tuple(asks)


def _load_reading(state) -> str:
    """What a load reads: a lamp ``lit`` or ``dark``, a hopper ``locked``
    (its ``enabled`` false) or ``unlocked``, a dropper ``triggered`` or
    ``untriggered``."""
    props = state.properties
    if "lit" in props:
        return "lit" if props["lit"] == "true" else "dark"
    if "enabled" in props:
        return "unlocked" if props["enabled"] == "true" else "locked"
    return "triggered" if props["triggered"] == "true" else "untriggered"


def _flipped(state):
    """A load with its reading flipped: a lamp's ``lit``, a dropper's
    ``triggered``."""
    key = "lit" if "lit" in state.properties else "triggered"
    return state.with_properties(**{key: "false" if state.properties[key] == "true"
                                    else "true"})


def _settled_items(view, cells: dict, tiles: dict, forced=None) -> tuple:
    """``(cells, tiles)`` once the model settles ``cells`` over ``view``:
    every family's state, and every comparator's tile at the output it
    settles to. :class:`Unsettled` where a state or an output is unknown."""
    found = redstone.settle(view, list(cells), forced=forced)
    unknown = {cell: value for cell, value in found.states.items()
               if isinstance(value, redstone.Unknown)}
    unknown.update((cell, value) for cell, value in found.outputs
                   if isinstance(value, redstone.Unknown))
    if unknown:
        cell = min(unknown)
        raise Unsettled(f"{cell}: {unknown[cell].reason}")
    settled = dict(tiles)
    for cell, output in found.outputs:
        settled[cell] = _tile(_type_of(COMPARATOR), OutputSignal=output)
    return {**cells, **found.states}, {cell: settled[cell] for cell in _ordered(settled)}


def written_tiles(made) -> dict:
    """The tiles an item settle rest case's ``written`` cells were written
    with: its own, every comparator's at an output of 0, as the grammar
    writes them."""
    return {cell: (_tile(_type_of(COMPARATOR), OutputSignal=0)
                   if made.cells[cell].name == COMPARATOR else tile)
            for cell, tile in (made.tiles or {}).items()}


@functools.lru_cache(maxsize=32)
def item_settle_cases(number: int) -> tuple:
    """Every configuration of item settle circuit ``number``, as cases, as
    :func:`settle_cases` makes them: at rest, then each spine's lever
    thrown, and that with the spine's end load flipped, each with the tiles
    its comparators settle to (the last few circuits asked kept, since a
    case is found by its index alone)."""
    made = item_circuit(number)
    loads = tuple(load for spine in made.spines for load in spine.lamps)
    view = PlanView.of(made.cells, block_entities=made.tiles)
    rest, rest_tiles = _settled_items(view, made.cells, made.tiles)
    out = [Generated("item_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     item_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells,
                     loads={load: _load_reading(rest[load]) for load in loads},
                     tiles=rest_tiles)]
    view = PlanView.of(rest, block_entities=rest_tiles)
    for slot, spine in enumerate(made.spines):
        thrown = redstone.worked(rest[spine.lever])
        active, active_tiles = _settled_items(view, rest, rest_tiles,
                                              forced={spine.lever: thrown})
        out.append(Generated("item_settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                             _laid(active), item_settle_asks(active), circuit=number,
                             kind="worked", driver=spine.lever,
                             loads={load: _load_reading(active[load]) for load in loads},
                             tiles=active_tiles))
        twin = {**active, spine.end: _flipped(active[spine.end])}
        out.append(Generated("item_settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), item_settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads={load: _load_reading(twin[load]) for load in loads},
                             tiles=active_tiles))
    return tuple(out)


# --------------------------------------------------------------------------
# Every case, by sweep and index
# --------------------------------------------------------------------------


def case(sweep: str, index: int, pools: Pools | None = None):
    """The case ``index`` of ``sweep``, made again from its index and the
    pools (:func:`make_pools`' where none are given): a :class:`Generated`,
    or None for a settle slot its circuit leaves empty."""
    pools = make_pools() if pools is None else pools
    if sweep == "hand":
        return hand_cases()[index]
    if sweep == "hand_items":
        return hand_item_cases()[index]
    if sweep in _DRAWN:
        return _DRAWN[sweep](index, pools)
    if sweep in SETTLE_SWEEPS:
        for made in _CONFIGURATIONS[sweep](index // SETTLE_SLOTS):
            if made.index == index:
                return made
        return None
    raise SystemExit(f"no sweep {sweep}")


#: How each drawn sweep makes a case from its index and the pools, and
#: each settle sweep a circuit's configurations from its number.
_DRAWN = {"wire_shape": wire_shape_case, "signal": signal_case, "update": update_case,
          "analog": analog_case, "item_update": item_update_case,
          "containers": containers_case}
_CONFIGURATIONS = {"settle": settle_cases, "item_settle": item_settle_cases}


def sweep_cases(sweep: str, pools: Pools) -> tuple:
    """Every case of ``sweep``, in index order."""
    if sweep == "hand":
        return hand_cases()
    if sweep == "hand_items":
        return hand_item_cases()
    if sweep in SETTLE_SWEEPS:
        return tuple(made for number in range(COUNTS[sweep])
                     for made in _CONFIGURATIONS[sweep](number))
    return tuple(_DRAWN[sweep](index, pools) for index in range(COUNTS[sweep]))


def asked_kinds(cases) -> set:
    """Every kind of question ``cases`` ask."""
    return {token.split("@")[0].split(":")[0] for made in cases for token in made.asks}


# --------------------------------------------------------------------------
# Asking the game
# --------------------------------------------------------------------------

#: The methods whose bytecode ``heaton_voxel.craft.redstone`` ports, by
#: class and name: every overload of each is digested.
PREMISES = (
    ("net.minecraft.world.level.SignalGetter",
     ("getSignal", "getDirectSignal", "getDirectSignalTo", "hasSignal",
      "hasNeighborSignal", "getBestNeighborSignal", "getControlInputSignal")),
    ("net.minecraft.world.level.block.RedstoneWireBlock",
     ("getConnectionState", "getMissingConnections", "getConnectingSide", "isCross",
      "isDot", "updateShape", "canSurvive", "canSurviveOn", "getBlockSignal",
      "neighborChanged", "getSignal", "getDirectSignal", "shouldConnectTo",
      "isSignalSource")),
    ("net.minecraft.world.level.redstone.RedstoneWireEvaluator",
     ("getIncomingWireSignal", "getWireSignal", "getBlockSignal")),
    ("net.minecraft.world.level.redstone.DefaultRedstoneWireEvaluator",
     ("calculateTargetStrength", "updatePowerStrength")),
    ("net.minecraft.world.level.block.DiodeBlock",
     ("canSurvive", "canSurviveOn", "neighborChanged", "checkTickOnNeighbor",
      "isLocked", "shouldTurnOn", "getInputSignal", "getAlternateSignal",
      "getSignal", "getDirectSignal", "getOutputSignal", "shouldPrioritize",
      "isDiode", "tick")),
    ("net.minecraft.world.level.block.RepeaterBlock",
     ("isLocked", "updateShape", "getDelay", "sideInputDiodesOnly",
      "shouldRedstoneWireConnectTo")),
    ("net.minecraft.world.level.block.RedstoneTorchBlock",
     ("hasNeighborSignal", "neighborChanged", "tick", "getSignal",
      "getDirectSignal")),
    ("net.minecraft.world.level.block.RedstoneWallTorchBlock",
     ("hasNeighborSignal", "getSignal", "updateShape", "canSurvive")),
    ("net.minecraft.world.level.block.BaseTorchBlock", ("updateShape", "canSurvive")),
    ("net.minecraft.world.level.block.RedstoneLampBlock", ("neighborChanged", "tick")),
    ("net.minecraft.world.level.block.LeverBlock",
     ("getDirectSignal", "ownSignal", "isSignalSource")),
    ("net.minecraft.world.level.block.FaceAttachedHorizontalDirectionalBlock",
     ("updateShape", "canSurvive", "canAttach", "getConnectedDirection")),
    ("net.minecraft.world.level.block.state.BlockBehaviour",
     ("getSignal", "getDirectSignal", "neighborChanged", "updateShape",
      "shouldRedstoneWireConnectTo")),
    ("net.minecraft.world.level.block.state.BlockBehaviour$BlockStateBase",
     ("handleNeighborChanged", "updateShape", "canSurvive", "getSignal",
      "getDirectSignal")),
    # The comparator, the hopper, the dispenser and the dropper, the analog
    # signals of the containers and the copper bulb, and the containers at
    # rest -- the chest's pairing, the furnaces' ticker, which answers on a
    # server alone and so is never asked of the grid.
    ("net.minecraft.world.level.block.ComparatorBlock",
     ("getInputSignal", "calculateOutputSignal", "shouldTurnOn", "checkTickOnNeighbor",
      "refreshOutputState", "updateShape", "getOutputSignal", "getItemFrame")),
    ("net.minecraft.world.level.block.HopperBlock",
     ("neighborChanged", "checkPoweredState", "getTicker", "getAnalogOutputSignal")),
    ("net.minecraft.world.level.block.DispenserBlock",
     ("neighborChanged", "getAnalogOutputSignal")),
    ("net.minecraft.world.level.block.BarrelBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ShulkerBoxBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.AbstractFurnaceBlock",
     ("getAnalogOutputSignal", "createFurnaceTicker")),
    ("net.minecraft.world.level.block.FurnaceBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.SmokerBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.BlastFurnaceBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.BrewingStandBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ChestBlock",
     ("getAnalogOutputSignal", "getContainer", "combine", "isChestBlockedAt",
      "isBlockedChestByBlock", "isCatSittingOnChest", "getBlockType",
      "getConnectedDirection", "updateShape", "getTicker")),
    ("net.minecraft.world.level.block.DoubleBlockCombiner", ("combineWithNeigbour",)),
    ("net.minecraft.world.level.block.CopperBulbBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ComposterBlock", ("getContainer",)),
    ("net.minecraft.world.inventory.AbstractContainerMenu",
     ("getRedstoneSignalFromBlockEntity", "getRedstoneSignalFromContainer")),
    ("net.minecraft.world.Container", ("getMaxStackSize",)),
    ("net.minecraft.util.Mth", ("lerpDiscrete",)),
    ("net.minecraft.world.ContainerHelper", ("loadAllItems",)),
    ("net.minecraft.world.level.block.entity.HopperBlockEntity",
     ("getContainerAt", "getBlockContainer", "getEntityContainer", "tryMoveItems")),
)


class GameFailed(Exception):
    """The game side refused, or the run failed: nothing is written."""


class Asked(NamedTuple):
    """What the game answered: one tuple of tokens a case, in the cases'
    order; each ported method's bytecode digest; and how many methods of
    ``Level`` the grid level overrode."""

    answers: list
    premises: dict
    overrides: int


def write_exchange(work: str, cases) -> None:
    """The questions, as the Java reads them: ``states.txt`` (a state's
    line is its number), ``cases.tsv`` (``sweep, index, center, cells,
    asks``, a cell ``x,y,z,n``, a cell not listed air), ``tiles.tsv``
    (``sweep, index, x,y,z, tag`` for each tile of a case, the tag as the
    game's ``Tag.toString()`` writes it, which its ``TagParser`` reads; empty
    where no case holds one) and ``premises.txt``. A tile at a cell its case
    does not list refuses: the Java would make it over air."""
    numbers: dict = {}
    lines = []
    tiles = []
    for made in cases:
        cells = []
        for (x, y, z), state in made.cells.items():
            text = state_text(state)
            number = numbers.setdefault(text, len(numbers))
            cells.append(f"{x},{y},{z},{number}")
        center = ",".join(str(v) for v in made.center)
        lines.append("\t".join([made.sweep, str(made.index), center, ";".join(cells),
                                ";".join(made.asks)]))
        for x, y, z, snbt in tile_items(made.tiles):
            if (x, y, z) not in made.cells:
                raise SystemExit(f"{made.sweep} {made.index}: a tile at {(x, y, z)}, a "
                                 f"cell the case does not list")
            tiles.append("\t".join([made.sweep, str(made.index), f"{x},{y},{z}", snbt]))
    with open(os.path.join(work, "states.txt"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{text}\n" for text in numbers))
    with open(os.path.join(work, "cases.tsv"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in lines))
    with open(os.path.join(work, "tiles.tsv"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in tiles))
    with open(os.path.join(work, "premises.txt"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{owner} {name}\n" for owner, names in PREMISES
                             for name in names))


def read_answers(text: str, cases) -> list:
    """The game's answers, one tuple a case in the cases' order; a line
    missing, out of order or short of its questions is a
    :class:`GameFailed`."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) != len(cases):
        raise GameFailed(f"the game answered {len(lines)} cases of {len(cases)}")
    out = []
    for line, made in zip(lines, cases):
        fields = line.split("\t")
        if fields[:2] != [made.sweep, str(made.index)]:
            raise GameFailed(f"the game's answer {fields[:2]} stands where "
                             f"{made.sweep} {made.index} belongs")
        if len(fields) - 2 != len(made.asks):
            raise GameFailed(f"{made.sweep} {made.index}: {len(fields) - 2} answers "
                             f"to {len(made.asks)} questions")
        out.append(tuple(fields[2:]))
    return out


def read_premises(text: str) -> dict:
    """``{method: sha256 or why it is missing}``, as the Java digested them."""
    out = {}
    for line in text.split("\n"):
        if line:
            method, _tab, found = line.partition("\t")
            out[method] = found
    return out


def ask_game(cases, classpath: list, work: str) -> Asked:
    """Every case put to the game in ``work``, as :class:`Asked`, or
    :class:`GameFailed` with the game's own words where it refused."""
    write_exchange(work, cases)
    source = os.path.join(work, "RedstoneProbe.java")
    with open(source, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(PROBE)
    run = subprocess.run(
        [JRE, "-Xmx2G", "-XX:-OmitStackTraceInFastThrow",
         "-XX:+ShowCodeDetailsInExceptionMessages", "-cp", os.pathsep.join(classpath),
         source, work],
        cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    failed = os.path.join(work, "answers.tsv.failed")
    if os.path.exists(failed):
        with open(failed, encoding="utf-8") as handle:
            raise GameFailed(f"the game side refused: {handle.read().strip()}")
    if run.returncode != 0:
        raise GameFailed(f"the Java run failed (exit {run.returncode}): it needs "
                         f"a JDK, which the launcher's runtime is:\n"
                         f"{run.stdout[-3000:]}")
    with open(os.path.join(work, "answers.tsv"), encoding="utf-8") as handle:
        found = read_answers(handle.read(), cases)
    with open(os.path.join(work, "premises.tsv"), encoding="utf-8") as handle:
        premises = read_premises(handle.read())
    with open(os.path.join(work, "overridden.txt"), encoding="utf-8") as handle:
        overrides = sum(1 for line in handle if line.strip())
    return Asked(found, premises, overrides)


# --------------------------------------------------------------------------
# Holding the model to the game
# --------------------------------------------------------------------------


class Disagreement(NamedTuple):
    case: Generated
    ask: str
    game: str
    model: str


def compare(cases, game) -> list:
    """Every question the model answers otherwise than the game."""
    found = []
    for made, said in zip(cases, game):
        model = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                        made.center)
        for token, by_game, by_model in zip(made.asks, said, model):
            if by_game != by_model:
                found.append(Disagreement(made, token, by_game, by_model))
    return found


def _at_rest(token: str, said: str) -> bool:
    return said == ("none" if token.startswith("neighbor") else "same")


def _unseen(said: str) -> str:
    """An answer without the entity queries it made (``+saw:...``)."""
    return "+".join(part for part in said.split("+") if not part.startswith("saw:"))


def _rests(by_token: dict, cell: str) -> bool:
    """Whether the game finds the cell ``x,y,z`` of an item settle
    configuration at rest: every shape update ``same`` and its neighbor
    update ``none`` -- or, for a comparator, one lone tick whose run the
    game's tick answers ``same`` (a comparator in subtract mode with equal
    inputs schedules one at every neighbor update and changes nothing)."""
    at = "@" + cell
    for token, said in by_token.items():
        if not token.endswith(at):
            continue
        kind = token.split(":")[0].split("@")[0]
        if kind == "shape" and said != "same":
            return False
        if kind == "neighbor":
            neighbor = _unseen(said)
            if neighbor == "none":
                continue
            tick = by_token.get("tick" + at)
            if (tick is None or "+" in neighbor or not neighbor.startswith("tick:")
                    or _unseen(tick) != "same"):
                return False
    return True


def check_cases(cases, game) -> list:
    """What the game must say beyond agreeing with the model (gate 2): each
    hand case's stated answers; every family cell of a settle configuration
    at rest, but a twin's flipped load, which must not be."""
    faults = []
    for made, said in zip(cases, game):
        by_token = dict(zip(made.asks, said))
        if made.sweep == "item_settle":
            flipped = None if made.lamp is None else ",".join(map(str, made.lamp))
            cells = sorted({token.partition("@")[2] for token in made.asks})
            for cell in cells:
                rests = _rests(by_token, cell)
                if made.kind == "twin" and cell == flipped:
                    if rests:
                        faults.append(
                            f"item settle circuit {made.circuit}: the twin's flipped load "
                            f"at {made.lamp} is at rest in the game, so the twin proves "
                            f"nothing")
                elif not rests:
                    found = "; ".join(f"{token} = {answer_}"
                                      for token, answer_ in by_token.items()
                                      if token.endswith("@" + cell))
                    faults.append(f"item settle circuit {made.circuit} ({made.kind}): the "
                                  f"game does not find @{cell} at rest: {found}")
            continue
        if made.sweep in HAND_SWEEPS:
            for token, wanted in made.expect.items():
                if by_token[token] != wanted:
                    faults.append(
                        f"the hand case {made.name} expected {token} = {wanted}, the "
                        f"game answered {by_token[token]}: the expectation or the "
                        f"game changed; read the bytecode again")
        elif made.sweep == "settle":
            lamp = None if made.lamp is None else ",".join(map(str, made.lamp))
            for token, answer_ in by_token.items():
                at = token.partition("@")[2]
                if made.kind == "twin" and at == lamp:
                    continue
                if not _at_rest(token, answer_):
                    faults.append(
                        f"settle circuit {made.circuit} ({made.kind}): the game does "
                        f"not find @{at} at rest: {token} = {answer_}")
            if made.kind == "twin":
                tokens = [token for token in made.asks
                          if token.partition("@")[2] == lamp]
                if all(_at_rest(token, by_token[token]) for token in tokens):
                    faults.append(
                        f"settle circuit {made.circuit}: the twin's flipped lamp at "
                        f"{made.lamp} is at rest in the game, so the twin proves "
                        f"nothing")
    return faults


def _formula_read(state) -> bool:
    """Whether a comparator reads ``state`` by the container formula alone:
    its block's rule is the plain one, or it is a single chest, which reads
    itself (``redstone.ANALOG_RULES``)."""
    rules = {redstone.ANALOG_RULES[simple] for simple in classes_of(state.name)
             if simple in redstone.ANALOG_RULES}
    return rules == {"container"} or (
        rules == {"chest"} and state.properties.get("type") == "single")


def arithmetic_faults(cases) -> list:
    """Gate 3, the model's own reading held apart from the comparator: for
    every ``analog:`` answer a committed ``analog`` case holds of a
    container a comparator reads by the formula alone, the formula
    (``redstone.container_strength``) over what the case's tile holds as
    the game loads it (``_plan.stored_items``) must be the game's answer --
    a single chest's only where nothing conducts over it, which blocks it."""
    faults = []
    for made in cases:
        if made.sweep != "analog":
            continue
        for token, said in zip(made.asks, made.game):
            if not token.startswith("analog:"):
                continue
            cell = tuple(int(part) for part in token.partition("@")[2].split(","))
            state = made.cells.get(cell)
            if state is None or not _formula_read(state):
                continue
            over = made.cells.get(_at(cell, "up"))
            if (_chest_family(state.name) and over is not None
                    and facts(over.name, over.properties).conductor):
                continue
            held = stored_items((made.tiles or {}).get(cell),
                                slots=block_entity_of(state.name)[1])
            if held.unread:
                faults.append(f"gate 3: analog {made.index}, {token}: the tile is not read "
                              f"({'; '.join(held.unread)})")
                continue
            found = redstone.container_strength(
                [(stack.count, stack.size) for stack in held.stacks], held.slots)
            if str(found) != _unseen(said):
                faults.append(f"gate 3: analog {made.index}, {token}: the game read "
                              f"{_unseen(said)}, the container formula over the tile "
                              f"{found}")
    return faults


# --------------------------------------------------------------------------
# Strata and the sample
# --------------------------------------------------------------------------


def _form(text: str) -> str:
    """The shape of a dust state's text: dot, cross, line, corner or other."""
    state = BlockState.parse(text)
    joined = [side for side in HORIZONTAL
              if state.properties.get(side, "none") != "none"]
    if not joined:
        return "dot"
    if len(joined) == 4:
        return "cross"
    if len(joined) == 2:
        return "line" if OPPOSITE[joined[0]] == joined[1] else "corner"
    return "other"


def _center_class(state) -> str:
    if state is None or state_text(state) == AIR:
        return "air"
    family = _family_word(state)
    if family is not None:
        return {"wall torch": "torch"}.get(family, family)
    if mechanics(state.name, state.properties).source:
        return "other source"
    if facts(state.name, state.properties).conductor:
        return "conductor"
    return "inert"


def _band(text: str) -> str:
    value = int(text)
    return "0" if value == 0 else "15" if value == 15 else "1-14"


def _neighbor_kind(text: str) -> str:
    return "+".join(part.split(":")[0].split("@")[0] for part in text.split("+"))


def stratum(made: Generated, said) -> str:
    """The case's stratum, from the game's answers: for a settle case, the
    features its circuit has (its stage kinds, its spine count, and whether
    a thrown lever leaves a lamp of its spine unchanged)."""
    by_token = dict(zip(made.asks, said))
    if made.sweep == "wire_shape":
        stored = made.cells[O]
        kind = _form(str(stored))
        stored_kind = kind if kind in ("dot", "cross") else "other"
        changed = any(answer_ != "same" for token, answer_ in by_token.items()
                      if token.startswith("shape:"))
        return (f"stored {stored_kind}, conn {_form(by_token['conn'])}, "
                f"shape {'changes' if changed else 'same'}")
    if made.sweep == "signal":
        return (f"center {_center_class(made.cells.get(O))}, best "
                f"{_band(by_token['best'])}, block "
                f"{'equals best' if by_token['block'] == by_token['best'] else 'apart'}")
    if made.sweep == "update":
        family = _family_word(made.cells[O])
        shapes = [answer_ for token, answer_ in by_token.items()
                  if token.startswith("shape:")]
        neighbor = by_token["neighbor"]
        rest = all(answer_ == "same" for answer_ in shapes) and neighbor == "none"
        return (f"{family}, {'at rest' if rest else 'changes'}, neighbor "
                f"{_neighbor_kind(neighbor)}, shape "
                f"{'same' if all(a == 'same' for a in shapes) else 'changes'}")
    if made.sweep == "analog":
        facing = made.cells[O].properties["facing"]
        return (f"rear {_rear_kind(made.cells, facing)}, cout "
                f"{_band_past(_unseen(by_token['cout']))}, neighbor "
                f"{_neighbor_kind(_unseen(by_token['neighbor']))}")
    if made.sweep == "item_update":
        return _item_stratum(made, by_token)
    if made.sweep == "containers":
        center = made.cells.get(O)
        chain = classes_of(center.name) if center is not None else ()
        found = _unseen(by_token["cont"])
        kind = found if found.startswith("worldly:") else found.split(":")[0]
        return f"{chain[0] if chain else 'no class' if center else 'air'}, {kind}"
    return ""


def _band_past(text: str) -> str:
    """A comparator's output by band: ``0``, ``1-14``, ``15``, or past 15,
    which only a container whose stacks hold past their size gives."""
    value = int(text)
    return "past 15" if value > 15 else _band(text)


def _analog_word(state) -> str | None:
    """How a comparator reads ``state``: ``state`` where the block's state
    alone says, the rule of :data:`redstone.ANALOG_RULES` its classes name,
    ``world`` for any other analog block, None for a block with no analog
    signal."""
    if not mechanics(state.name, state.properties).analog:
        return None
    rules = [redstone.ANALOG_RULES[simple] for simple in classes_of(state.name)
             if simple in redstone.ANALOG_RULES]
    if rules:
        return rules[0]
    return "state" if _analog_number(state) else "world"


_ANALOG_NUMBERS: dict = {}


def _analog_number(state) -> bool:
    """Whether a comparator reads ``state`` by its state alone (a number in
    the game's own answers, ``fixtures.block_analog``)."""
    if not _ANALOG_NUMBERS:
        for name, properties, value in block_analog():
            if value is not None and value != -1:
                _ANALOG_NUMBERS[str(_state(BlockState(name, properties)))] = value
    return str(state) in _ANALOG_NUMBERS


def _pairs(cells: dict, cell, state) -> tuple | None:
    """The partner a chest half at ``cell`` reads with, where the cell its
    other half's side points at holds a half of its block facing its way
    and of the other kind; None where it reads alone."""
    props = state.properties
    if props.get("type", "single") == "single":
        return None
    at = _at(cell, _connected(props["facing"], props["type"]))
    partner = cells.get(at)
    if (partner is None or partner.name != state.name
            or partner.properties["type"] in ("single", props["type"])
            or partner.properties["facing"] != props["facing"]):
        return None
    return at


def _blocked(cells: dict, cell) -> bool:
    """Whether a conductor stands over the chest at ``cell``."""
    over = cells.get(_at(cell, "up"))
    return over is not None and facts(over.name, over.properties).conductor


def _rear_kind(cells: dict, facing: str) -> str:
    """What stands behind an analog case's comparator, as its stratum names
    it: a container, a double chest, a blocked chest (or one whose other
    half is), a state a comparator reads by its state alone, a bulb, a
    conductor with or without an analog block past it, or another block."""
    rear = _at(O, facing)
    state = cells.get(rear)
    if state is None:
        return "other"
    word = _analog_word(state)
    if word == "chest":
        partner = _pairs(cells, rear, state)
        if _blocked(cells, rear) or (partner is not None and _blocked(cells, partner)):
            return "blocked chest"
        return "container" if partner is None else "double chest"
    if word is not None:
        return {"container": "container", "bulb": "bulb", "state": "state"}.get(word, "other")
    if facts(state.name, state.properties).conductor:
        beyond = cells.get(_at(rear, facing))
        analog = beyond is not None and _analog_word(beyond) is not None
        return f"conductor {'with an analog block past it' if analog else 'without'}"
    return "other"


def _item_stratum(made, by_token: dict) -> str:
    """An item update case's stratum: a family's by the update sweep's rule;
    a chest's by what its horizontal neighbors are to it; a barrel's or a
    furnace's by whether a block entity stands over it and beside it."""
    center = made.cells[O]
    word = _family_word(center, ITEM_FAMILIES)
    shapes = [answer_ for token, answer_ in by_token.items() if token.startswith("shape:")]
    neighbor = _unseen(by_token["neighbor"])
    rest = all(answer_ == "same" for answer_ in shapes) and neighbor == "none"
    head = f"{word}, {'at rest' if rest else 'changes'}"
    if word in redstone.CONTAINER_RESTS.values() and word != "chest":
        above = block_entity_of(made.cells[STEP['up']].name) if STEP["up"] in made.cells \
            else None
        beside = any(block_entity_of(made.cells[STEP[side]].name)
                     for side in HORIZONTAL if STEP[side] in made.cells)
        return (f"{head}, block entity over it {'yes' if above else 'no'}, beside it "
                f"{'yes' if beside else 'no'}")
    if word == "chest":
        found = sorted({_relation(center, side, made.cells.get(STEP[side]))
                        for side in HORIZONTAL} - {"none"})
        return f"{head}, beside it {'; '.join(found) or 'none'}"
    return (f"{head}, neighbor {_neighbor_kind(neighbor)}, shape "
            f"{'same' if all(a == 'same' for a in shapes) else 'changes'}")


def settle_features(circuit_cases) -> tuple:
    """The settle strata a circuit's configurations hold: every stage kind
    of its spines, its spine count, and ``unreached`` where a thrown lever
    leaves a lamp of its own spine as it is at rest."""
    rest = next(made for made in circuit_cases if made.kind == "rest")
    made = (item_circuit if rest.sweep == "item_settle" else circuit)(rest.circuit)
    features = {f"stage {kind}" for spine in made.spines for kind in spine.kinds}
    features.add(f"spines {len(made.spines)}")
    for active in circuit_cases:
        if active.kind != "worked":
            continue
        spine = next(s for s in made.spines if s.lever == active.driver)
        if any(active.loads[lamp] == rest.loads[lamp] for lamp in spine.lamps):
            features.add("unreached")
    return tuple(sorted(features))


def sample(sweep: str, cases, game) -> tuple:
    """``(sample, strata)``: the committed sample of ``sweep`` -- every hand
    case; elsewhere the lowest-index case of every stratum, then cases in
    index order up to the sweep's cap (for a settle sweep, whole circuits,
    the cap raised as far as :data:`COVER_MOST` allows where it does not
    cover every feature) -- and every stratum the sweep had. A cap below
    the strata refuses."""
    if sweep in HAND_SWEEPS:
        return tuple(range(len(cases))), ()
    if sweep in SETTLE_SWEEPS:
        by_circuit: dict = {}
        for position, made in enumerate(cases):
            by_circuit.setdefault(made.circuit, []).append(position)
        features = {number: settle_features([cases[p] for p in positions])
                    for number, positions in by_circuit.items()}
        strata = sorted({feature for found in features.values() for feature in found})
        chosen = set()
        for feature in strata:
            if not any(feature in features[number] for number in chosen):
                chosen.add(min(n for n in features if feature in features[n]))
        most = COVER_MOST.get(sweep, CAPS[sweep])
        if len(chosen) > most:
            raised = f", raised as far as {most}" if most != CAPS[sweep] else ""
            raise SystemExit(f"{sweep}: {len(chosen)} circuits cover its {len(strata)} "
                             f"strata, past its cap of {CAPS[sweep]}{raised}")
        for number in sorted(features):
            if len(chosen) >= CAPS[sweep]:
                break
            chosen.add(number)
        positions = [p for number in sorted(chosen) for p in by_circuit[number]]
        return tuple(positions), tuple(strata)
    strata_of = [stratum(made, said) for made, said in zip(cases, game)]
    strata = sorted(set(strata_of))
    if len(strata) > CAPS[sweep]:
        raise SystemExit(f"{sweep}: {len(strata)} strata, past its cap of "
                         f"{CAPS[sweep]}: raise the cap or the suite pays")
    chosen = set()
    seen = set()
    for position, found in enumerate(strata_of):
        if found not in seen:
            seen.add(found)
            chosen.add(position)
    for position in range(len(cases)):
        if len(chosen) >= CAPS[sweep]:
            break
        chosen.add(position)
    return tuple(sorted(chosen)), tuple(strata)


# --------------------------------------------------------------------------
# The fixture
# --------------------------------------------------------------------------

GETTER_WHY = ("Level-taking methods asked over a Level generated at run time that "
              "answers the case's blocks, block entities the game loaded from the "
              "case's tags, and every entity query with none, recording where each "
              "was asked; every other read throws. No server. Phase 3 re-asks a "
              "sample of the update, item_update and analog sweeps inside the test "
              "server.")
LEVEL_WHY = "phase 3: what needs the test server"
#: What the grid answers for a block entity, and for an entity query, in the
#: fixture's own words (``stages.getter``).
BLOCK_ENTITIES_WHY = ("loaded by the game's BlockEntity.loadStatic from each case's "
                      "tags, item components bound as a server binds them")
ENTITIES_WHY = ("none: every entity query answers an empty list, recorded where it "
                "was asked")

#: The sweeps phase 1 vendored, in their order: gate 4 holds each as the
#: fixture holds it while the game asked is the fixture's.
PHASE1_SWEEPS = ("hand", "wire_shape", "signal", "update", "settle")

#: Gate 4's words for a phase 1 sweep that moved.
MOVED = ("the phase 1 sweep {name} came out otherwise than committed: the change "
         "reaches the five families; find why before writing")


def _cells_json(cells: dict, numbers: dict) -> list:
    return [[x, y, z, numbers[state_text(state)]]
            for (x, y, z), state in sorted(cells.items(),
                                           key=lambda item: (item[0][1], item[0][2],
                                                             item[0][0]))]


def _case_json(made: Case, numbers: dict) -> dict:
    out = {"sweep": made.sweep, "index": made.index}
    if made.sweep in HAND_SWEEPS:
        out["name"] = made.name
    if made.sweep in SETTLE_SWEEPS:
        out["circuit"] = made.circuit
        out["kind"] = made.kind
        out["driver"] = None if made.driver is None else list(made.driver)
    out["center"] = list(made.center)
    out["cells"] = _cells_json(made.cells, numbers)
    if made.tiles:
        out["tiles"] = tile_items(made.tiles)
    if made.sweep in SETTLE_SWEEPS:
        out["written"] = (None if made.written is None
                          else _cells_json(made.written, numbers))
    out["asks"] = list(made.asks)
    out["game"] = list(made.game)
    if made.sweep in HAND_SWEEPS:
        out["expect"] = dict(made.expect)
    if made.sweep in SETTLE_SWEEPS:
        out["loads"] = {",".join(map(str, cell)): made.loads[cell]
                        for cell in _ordered(made.loads)}
    return out


def _states_of(cases) -> list:
    found = set()
    for made in cases:
        for cells in (made.cells, made.written or {}):
            found.update(state_text(state) for state in cells.values())
    return sorted(found)


def _compact(value) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def compose(document: Redstone) -> str:
    """The fixture's text: its keys in a fixed order, the premises, the
    state table and the cases one to a line, so a regeneration diffs by
    case. The state table is the cases' own states, sorted."""
    states = _states_of(document.cases)
    numbers = {text: number for number, text in enumerate(states)}
    lines = ["{"]
    lines.append('  "generated_by": "tools/probe_redstone.py",')
    lines.append(f'  "game": {_compact(document.game)},')
    lines.append(f'  "data_version": {_compact(document.data_version)},')
    lines.append(f'  "facts_game": {_compact(document.facts_game)},')
    lines.append(f'  "stages": {_compact(document.stages)},')
    lines.append('  "premises": {')
    items = sorted(document.premises.items())
    for n, (method, found) in enumerate(items):
        comma = "," if n < len(items) - 1 else ""
        lines.append(f"    {_compact(method)}: {_compact(found)}{comma}")
    lines.append("  },")
    pools = document.pools
    lines.append('  "pools": {')
    keys = ["side", "signal", "footing", *(key for key in ITEM_POOLS if key in pools)]
    for n, key in enumerate(keys):
        comma = "," if n < len(keys) - 1 else ""
        lines.append(f"    {_compact(key)}: {_compact(pools[key])}{comma}")
    lines.append("  },")
    lines.append('  "states": [')
    for n, text in enumerate(states):
        comma = "," if n < len(states) - 1 else ""
        lines.append(f"    {_compact(text)}{comma}")
    lines.append("  ],")
    lines.append('  "sweeps": {')
    names = [name for name in SWEEPS if name in document.sweeps]
    for n, name in enumerate(names):
        comma = "," if n < len(names) - 1 else ""
        lines.append(f"    {_compact(name)}: {_compact(document.sweeps[name])}{comma}")
    lines.append("  },")
    lines.append('  "cases": [')
    for n, made in enumerate(document.cases):
        comma = "," if n < len(document.cases) - 1 else ""
        lines.append(f"    {_compact(_case_json(made, numbers))}{comma}")
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _committed(made: Generated, said) -> Case:
    return Case(made.sweep, made.index, made.center, made.cells, made.asks, tuple(said),
                name=made.name, expect=made.expect, circuit=made.circuit,
                kind=made.kind, driver=made.driver, written=made.written,
                loads=made.loads, tiles=made.tiles or None)


def sweep_record(sweep: str, cases, game, chosen, strata) -> dict:
    """A sweep's entry: its seed, its count, the sample's size, the digests
    of every case's inputs and answers, and its strata."""
    record = {"seed": SWEEP_IDS[sweep]}
    if sweep in SETTLE_SWEEPS:
        record["count"] = len({made.circuit for made in cases})
        record["sample"] = len({cases[p].circuit for p in chosen})
        record["configurations"] = len(cases)
    else:
        record["count"] = len(cases)
        record["sample"] = len(chosen)
    record["inputs"] = digest(inputs_line(made.sweep, made.index, made.center,
                                          made.cells, made.asks, made.tiles)
                              for made in cases)
    record["answers"] = digest(answers_line(made.sweep, made.index, said)
                               for made, said in zip(cases, game))
    record["strata"] = list(strata)
    return record


def read_back(text: str) -> Redstone:
    """The composed text read back, every case answered again by the model
    and the text composed again: refused unless all of it comes out as
    it went in."""
    document = read_redstone(text=text)
    for made in document.cases:
        model = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                        made.center)
        if tuple(model) != made.game:
            token = next(t for t, g, m in zip(made.asks, made.game, model) if g != m)
            raise SystemExit(f"read back, {made.sweep} {made.index} answers {token} "
                             f"otherwise than it was composed with")
    if compose(document) != text:
        raise SystemExit("the fixture read back composes to another text")
    return document


def premise_changes(found: dict, path: str) -> list:
    """Every ported method whose bytecode digest differs from the committed
    fixture's, in words: informational, never a gate."""
    try:
        with open(path, encoding="utf-8") as handle:
            committed = json.load(handle).get("premises", {})
    except (OSError, ValueError):
        return []
    lines = []
    for method in sorted(set(found) | set(committed)):
        if found.get(method) != committed.get(method):
            name = method.split("(")[0].rsplit(".", 2)
            short = ".".join(name[-2:])
            lines.append(f"{short} changed since the fixture: the sweep decides")
    return lines


class Unheld(Exception):
    """Gate 4 cannot hold the phase 1 sweeps to the fixture a run would
    replace: it is the game's own and cannot be read back, or which game's
    it is cannot be told. Nothing is written."""


def held_fixture(path: str, version: str):
    """``(fixture, note)`` for gate 4: the fixture at ``path`` read back
    (:func:`~fixtures.redstone_cases.read_redstone`) where it is
    ``version``'s, with no note; ``(None, note)`` where there is no file
    there or it is another game's, since a new game may move any answer.
    :class:`Unheld` where which game's it is cannot be read, or where it is
    ``version``'s and does not read back: a gate that passed over a file it
    could not read would say the phase 1 sweeps held when nothing was
    compared."""
    shown = _shown(path)
    if not os.path.exists(path):
        return None, f"gate 4: no fixture at {shown}, so nothing holds the phase 1 sweeps"
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        game = json.loads(text).get("game")
    except (OSError, UnicodeDecodeError, ValueError, AttributeError) as broken:
        raise Unheld(f"gate 4: the fixture at {shown} cannot be read ({broken}), so "
                     f"the phase 1 sweeps cannot be held to it: restore it or move it "
                     f"aside; nothing written") from None
    if not isinstance(game, str):
        raise Unheld(f"gate 4: the fixture at {shown} names no game it was asked of, so "
                     f"the phase 1 sweeps cannot be held to it: restore it or move it "
                     f"aside; nothing written")
    if game != version:
        return None, (f"gate 4: the fixture at {shown} is {game}'s, not {version}'s: "
                      f"the phase 1 sweeps are held only to a fixture of the game asked")
    try:
        return read_redstone(text=text), None
    except (NBTError, ValueError) as broken:
        raise Unheld(f"gate 4: the fixture at {shown} is {version}'s and does not read "
                     f"back ({broken}), so the phase 1 sweeps cannot be held to it: "
                     f"restore it or move it aside; nothing written") from None


#: A sweep record's keys, in the order a difference is named.
_RECORD_KEYS = ("seed", "count", "sample", "configurations", "inputs", "answers",
                "strata")


def _record_parting(now: dict, then: dict) -> str | None:
    """Where a sweep's record parts from the committed one, in words."""
    keys = [*_RECORD_KEYS, *sorted((set(now) | set(then)) - set(_RECORD_KEYS))]
    for key in keys:
        one, other = now.get(key, "nothing"), then.get(key, "nothing")
        if one == other:
            continue
        if key == "strata" and isinstance(one, list) and isinstance(other, list):
            gained = sorted(set(one) - set(other))
            lost = sorted(set(other) - set(one))
            return (f"its strata: {len(other)} committed, {len(one)} now; new "
                    f"{gained[:3]}, gone {lost[:3]}")
        return f"its record's {key}: {other!r} committed, {one!r} now"
    return None


def _case_parting(now: tuple, then: tuple) -> str | None:
    """Where a sweep's committed cases part from the fixture's, in words."""
    indices, held = [case.index for case in now], [case.index for case in then]
    if indices != held:
        first = next((n for n, (one, other) in enumerate(zip(indices, held))
                      if one != other), min(len(indices), len(held)))
        return (f"its committed cases: {len(held)} committed, {len(indices)} now, "
                f"parting at the sample's case {first}")
    for one, other in zip(now, then):
        if one != other:
            field = next(f for f in Case._fields if getattr(one, f) != getattr(other, f))
            return f"its committed case {one.index}: its {field}"
    return None


def phase1_moved(document: Redstone, committed: Redstone) -> list:
    """Gate 4: ``(sweep, where)`` for each phase 1 sweep whose record -- its
    seed, counts, digests and strata -- or whose committed cases, read back
    as :class:`~fixtures.redstone_cases.Case` values, part from what
    ``committed`` holds of it, in :data:`PHASE1_SWEEPS` order. The state
    table may be numbered otherwise: a case holds states, not their
    numbers, so the comparison is by content."""
    moved = []
    for name in PHASE1_SWEEPS:
        if name not in committed.sweeps:
            moved.append((name, "the committed fixture holds no record of it"))
            continue
        if name not in document.sweeps:
            moved.append((name, "this run made no record of it"))
            continue
        where = _record_parting(document.sweeps[name], committed.sweeps[name])
        if where is None:
            where = _case_parting(
                tuple(case for case in document.cases if case.sweep == name),
                tuple(case for case in committed.cases if case.sweep == name))
        if where is not None:
            moved.append((name, where))
    return moved


def _new_file_mode() -> int:
    """The mode ``open()`` gives a file it creates: ``0o666`` less the
    process's umask (read by setting it and putting it back)."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_fixture(path: str, text: str) -> None:
    """``text`` written whole over ``path`` by ``atomic_write``, which keeps
    the mode of a file it replaces; a file it creates is given the mode a
    new file is given, where ``mkstemp`` alone would leave ``0o600``."""
    existed = os.path.exists(path)
    atomic_write(path, text.encode("utf-8"))
    if not existed:
        os.chmod(path, _new_file_mode())


def _show(made: Generated) -> str:
    cells = ", ".join(f"{cell} {state}" for cell, state in made.cells.items())
    return f"{made.sweep} {made.index}" + (f" ({made.name})" if made.name else "") + \
        f": {cells}"


def _shown(path: str) -> str:
    """``path`` as the run prints it: from the repository's root where it
    has a way there, as given where it has none -- on Windows a path on
    another drive than the checkout (a temporary directory on ``C:``, the
    checkout on ``D:``), where ``relpath`` raises ``ValueError``, after the
    fixture is already written."""
    try:
        return os.path.relpath(path, REPO_ROOT)
    except ValueError:
        return path


def stale_tables(version: str) -> str | None:
    """Why the generated tables the probe reads are not ``version``'s --
    the block facts (``block_facts``, ``block_registry``) and the item
    registry, which sizes every stack -- or None where they are."""
    stale = [f"the generated facts are {GAME_VERSION}'s"] if GAME_VERSION != version else []
    if item_registry.GAME_VERSION != version:
        stale.append(f"the item registry is {item_registry.GAME_VERSION}'s")
    if not stale:
        return None
    return (f"{' and '.join(stale)}, not {version}'s: rerun probe_block_shapes.py "
            f"--version {version} and generate_item_registry.py --version {version} "
            f"first")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--check", action="store_true",
                        help="compare and compose, and write nothing")
    parser.add_argument("--out", default=FIXTURE_REDSTONE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    stale = stale_tables(args.version)
    if stale:
        print(stale, file=sys.stderr)
        return 2
    classpath, version_info = game_classpath(args.version)
    game_id, data_version = str(version_info["id"]), int(version_info["world_version"])
    if (game_id != GAME_VERSION or data_version != DATA_VERSION
            or data_version != item_registry.DATA_VERSION):
        print(f"the jar is {game_id} (DataVersion {data_version}) and the generated "
              f"facts are {GAME_VERSION}'s ({DATA_VERSION}), the item registry "
              f"{item_registry.GAME_VERSION}'s ({item_registry.DATA_VERSION}): rerun "
              f"probe_block_shapes.py and generate_item_registry.py first",
              file=sys.stderr)
        return 2

    started = time.monotonic()
    pools = make_pools()
    by_sweep = {}
    for sweep in SWEEPS:
        made_at = time.monotonic()
        try:
            by_sweep[sweep] = sweep_cases(sweep, pools)
        except Unsettled as unsettled:
            print(f"the model could not settle a settle circuit, which the grammar "
                  f"makes feed-forward: {unsettled}", file=sys.stderr)
            return 1
        print(f"  {sweep}: {len(by_sweep[sweep])} cases made in "
              f"{time.monotonic() - made_at:.1f} s", file=sys.stderr)
    every = [made for sweep in SWEEPS for made in by_sweep[sweep]]
    missing = asked_kinds(every) - set(KINDS)
    if missing:
        print(f"the probe asks {sorted(missing)}, which no dispatcher answers",
              file=sys.stderr)
        return 1

    work = tempfile.mkdtemp(prefix="heaton-voxel-redstone-")
    try:
        asked_at = time.monotonic()
        print(f"asking {args.version} {len(every)} cases ...", file=sys.stderr)
        try:
            said, premises, overrides = ask_game(every, classpath, work)
        except GameFailed as failed:
            print(failed, file=sys.stderr)
            return 2
        print(f"  the game answered in {time.monotonic() - asked_at:.1f} s, over a "
              f"grid level overriding {overrides} methods of Level", file=sys.stderr)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    game = {}
    at = 0
    for sweep in SWEEPS:
        game[sweep] = said[at:at + len(by_sweep[sweep])]
        at += len(by_sweep[sweep])

    disagreements = []
    for sweep in SWEEPS:
        compared_at = time.monotonic()
        disagreements.extend(compare(by_sweep[sweep], game[sweep]))
        print(f"  {sweep}: the model answered {len(by_sweep[sweep])} cases in "
              f"{time.monotonic() - compared_at:.1f} s", file=sys.stderr)
    faults = check_cases(every, said)
    for line in premise_changes(premises, args.out):
        print(line)
    if disagreements or faults:
        print(f"{len(disagreements)} answers disagree with the game, and "
              f"{len(faults)} of the game's answers are not what the cases need; "
              f"nothing written")
        for each in disagreements[:20]:
            print(f"  {_show(each.case)}\n    {each.ask}: the game {each.game}, the "
                  f"model {each.model}")
        for fault in faults[:20]:
            print(f"  {fault}")
        return 1

    sweeps = {}
    committed = []
    for sweep in SWEEPS:
        chosen, strata = sample(sweep, by_sweep[sweep], game[sweep])
        sweeps[sweep] = sweep_record(sweep, by_sweep[sweep], game[sweep], chosen, strata)
        committed.extend(_committed(by_sweep[sweep][p], game[sweep][p]) for p in chosen)
    document = Redstone(
        GAME_VERSION, DATA_VERSION, GAME_VERSION,
        {"getter": {"ran": True, "level": "grid", "block_entities": BLOCK_ENTITIES_WHY,
                    "entities": ENTITIES_WHY, "why": GETTER_WHY},
         "level": {"ran": False, "why": LEVEL_WHY}},
        premises, pools_json(pools), (), sweeps, tuple(committed))
    text = compose(document)
    composed = read_back(text)
    for sweep in SWEEPS:
        record = sweeps[sweep]
        print(f"  {sweep}: {record.get('configurations', record['count'])} cases, "
              f"{record['sample']} kept, {len(record['strata'])} strata")
    arithmetic = arithmetic_faults(composed.cases)
    if arithmetic:
        print(f"{len(arithmetic)} committed analog answers are not the container formula "
              f"over their tiles; nothing written")
        for fault in arithmetic[:20]:
            print(f"  {fault}")
        return 1
    try:
        held, unheld = held_fixture(args.out, args.version)
    except Unheld as refused:
        print(refused)
        return 1
    if held is None:
        print(unheld)
    else:
        moved = phase1_moved(composed, held)
        if moved:
            for name, where in moved:
                print(MOVED.format(name=name))
                print(f"  {where}")
            print("nothing written")
            return 1
        for name in PHASE1_SWEEPS:
            print(f"gate 4: the phase 1 sweep {name} came out as committed")
    size = len(text.encode("utf-8"))
    if args.check:
        print(f"the model agrees with {args.version} on every case; --check: "
              f"nothing written ({size} bytes composed, "
              f"{time.monotonic() - started:.0f} s)")
        return 0
    write_fixture(args.out, text)
    print(f"the model agrees with {args.version} on every case; wrote "
          f"{_shown(args.out)} ({size} bytes, "
          f"{time.monotonic() - started:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
