#!/usr/bin/env python3
"""Ask the game's own redstone code what craft's static model answers, and
vendor the cases where they agree, or nothing.

``heaton_voxel.craft.redstone`` ports the game's signal code for five
families -- dust, the repeater, the two redstone torches, the lamp and the
lever -- line by line, and a port is only a reading of the bytecode. This
asks the bytecode itself. It runs a single Java source file against the
installed jar, through the launcher's own runtime (a full JDK), with no
server: the getter stage of the machines plan.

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
its blocks therefore refuses the run, naming itself: the premise is checked
on every question, never assumed. ``fixtures/redstone.json`` records it
(``stages.getter.level`` is ``"grid"``), and phase 3 re-asks a sample of the
``update`` sweep inside the test server.

**The questions** are tokens (``fixtures/redstone_cases.py``, ``KINDS``):
each local-power method of ``SignalGetter``, a block state's own signals,
the wire's private ``getConnectionState`` and ``getConnectingSide``, its
evaluator's target and incoming strength, a repeater's input, side input,
lock and priority, what feeds a torch or a lamp, ``canSurvive``, a shape
update from each side and a neighbor update. The model answers each through
``fixtures.redstone_cases.answer``, the one dispatcher the tests read the
committed sample through too. ``RedstoneWireBlock.getBlockSignal``, which
lowers the wire's ``shouldSignal`` while it asks, is asked as the game asks
it, and the guard is checked after every question and every throw: a guard
left down refuses the run.

**The sweeps**, generated in Python from ``noise.cell_hash`` keyed on the
case, the draw and the sweep (``SEED``), so every run asks the same cases:

* ``hand`` -- 40 cases a person wrote down with the answers expected (the
  1d spec's 6.4), each beside its twin, held to the game as well as to the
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

**Agreement or nothing.** Every answer of every case is compared token for
token; the first 20 disagreements are printed with the case's cells, and
nothing is written (exit 1). So are a hand case whose stated answer the
game does not give, a configuration the model settled that the game does
not find at rest, and a twin the game finds at rest. A refusal of the game
side -- a read of the world, a lowered guard, a state the game does not
have -- or a failed run writes nothing either (exit 2). Only after a full
agreement is the committed sample composed: the lowest-index case of every
stratum of each sweep, then cases in index order up to the sweep's cap,
read back through ``fixtures.redstone_cases.read_redstone``, answered again
and composed again byte for byte, and written atomically. ``--check`` stops
before writing (exit 0).

**Premises.** Each ported method's bytecode, rendered symbolically, is
digested and compared with the committed fixture's, and every change is
printed: informational, never a gate -- the sweep is the gate.

Usage::

    python tools/probe_redstone.py --version 26.3 [--check]

It writes ``fixtures/redstone.json`` and nothing else; the game writes its
``logs/`` into the temporary directory it runs in.
"""

from __future__ import annotations

import argparse
import bisect
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.nbt import atomic_write  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView, loads_as  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    DATA_VERSION,
    FACES,
    GAME_VERSION,
    WIRE_SIDES,
    classes_of,
    facts,
    footing,
    mechanics,
)
from heaton_voxel.craft.block_registry import properties_of  # noqa: E402
from heaton_voxel.craft.noise import cell_hash  # noqa: E402
from fixtures import block_mechanics, block_shapes, machine_facts  # noqa: E402
from fixtures.redstone_cases import (  # noqa: E402
    FIXTURE_REDSTONE,
    KINDS,
    SWEEPS,
    Case,
    Redstone,
    answers,
    answers_line,
    digest,
    inputs_line,
    read_redstone,
    state_text,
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

import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.util.RandomSource;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.SignalGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DiodeBlock;
import net.minecraft.world.level.block.RedstoneTorchBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.block.state.properties.RedstoneSide;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.ticks.LevelTickAccess;
import net.minecraft.world.ticks.TickPriority;

/**
 * Asks the game's own redstone code the probe's questions, over grids of
 * blocks with nothing else of a world: tools/probe_redstone.py writes the
 * questions, this answers them, and the Python compares the answers with
 * craft.redstone's.
 *
 * The grid is a Level subclass generated here at run time, allocated
 * without its constructor, that answers its blocks and a few fixed facts
 * and throws on every other read; so a method that reads anything of a
 * world but its blocks refuses the run, naming itself. Arguments: the
 * exchange directory (states.txt, cases.tsv, premises.txt in; answers.tsv
 * and premises.tsv out, or answers.tsv.failed and exit 3).
 */
public class RedstoneProbe {
    /** A read of the grid level that is not one of its blocks. */
    static final class WorldRead extends RuntimeException {
        WorldRead(String what) {
            super("the grid level was asked " + what + ", which is no block: "
                  + "the getter stage answers blocks alone");
        }
    }

    /** What the grid level answers by name; anything else is a WorldRead. */
    static final Set<String> ANSWERED = Set.of(
        "getBlockState", "getFluidState", "getBlockEntity", "isClientSide",
        "enabledFeatures", "getMinY", "getHeight", "getBlockTicks",
        "scheduleTick", "setBlock", "removeBlock", "destroyBlock",
        "updateNeighborsAt", "updateNeighborsAtExceptFromFacing",
        "neighborChanged");

    /** The interfaces whose default methods are the game's code under test. */
    static final Set<Class<?>> UNDER_TEST = Set.of(
        SignalGetter.class, BlockGetter.class, LevelHeightAccessor.class);

    static Map<BlockPos, BlockState> cells = new HashMap<>();
    static BlockState air;
    static BlockPos asked;
    static final List<String> writes = new ArrayList<>();
    static Object ticks;
    static RandomSource random;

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

    /** Every method the grid level overrides calls this, by name. */
    public static Object answer(String name, Object[] args) {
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
                if (args.length == 1 && args[0] instanceof BlockPos)
                    return null;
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
     * the interfaces under test, sends its name and arguments to answer. */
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
            ConstantDescs.CD_String, ConstantDescs.CD_Object.arrayType());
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
    static Field guard;
    static Method connection, connecting, target, incoming, input, alternate,
                  prioritize, locked, torchFed;
    static Object evaluator;

    static int integer(Object value) {
        return (Integer) value;
    }

    static String yes(boolean value) {
        return value ? "1" : "0";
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
                BlockPos center = cell(fields[2]);
                StringBuilder answers = new StringBuilder(fields[0]).append('\t').append(fields[1]);
                for (String token : fields[4].split(";")) {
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
                    answers.append('\t').append(found);
                }
                out.write(answers.toString());
                out.write('\n');
            }
        }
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
SWEEP_IDS = {"hand": None, "wire_shape": 1, "signal": 2, "update": 3, "settle": 4}

#: How many cases each drawn sweep has; for ``settle``, how many circuits.
COUNTS = {"wire_shape": 19081, "signal": 8192, "update": 16384, "settle": 512}

#: How many cases of each sweep the committed sample keeps (for ``settle``,
#: circuits, with all their configurations): tuned to the suite's budget,
#: and never below the sweep's count of strata, which refuses.
CAPS = {"wire_shape": 256, "signal": 256, "update": 512, "settle": 12}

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
    z, x)`` order) and its questions. A hand case carries its ``name`` and
    ``expect``; a settle case its ``circuit``, ``kind``, ``driver``,
    ``written`` (the rest case's alone), the end ``lamp`` a twin flipped and
    every lamp's reading (``loads``)."""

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
    ``full``), every state of the other two pools that holds one so."""

    side: tuple
    signal: tuple
    footing: dict


#: The signal pool's categories and weights (the 1d spec, 6.3), a member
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
    pools = Pools(tuple(side), tuple(signal), _footings(side, signal))
    _POOLS.append(pools)
    return pools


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


def pools_json(pools: Pools) -> dict:
    """The pools as the fixture keeps them: each category of the signal
    pool as :data:`SIGNAL_POOL` writes it, the emitters state by state."""
    written = {name: list(members) for name, _weight, members in SIGNAL_POOL}
    return {
        "side": [[state_text(state), side] for state, side in pools.side],
        "signal": [[name, weight, written.get(name)
                    or [state_text(state) for state in members]]
                   for name, weight, members in pools.signal],
        "footing": {kind: [state_text(state) for state in states]
                    for kind, states in pools.footing.items()},
    }


def pools_from_json(document: dict) -> Pools:
    """The pools a fixture keeps, read back as :func:`make_pools` makes
    them."""
    side = tuple((_state(text), each) for text, each in document["side"])
    signal = tuple((name, weight, _members(members))
                   for name, weight, members in document["signal"])
    footing = {kind: tuple(_state(text) for text in states)
               for kind, states in document["footing"].items()}
    return Pools(side, signal, footing)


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
# The hand cases (the 1d spec, 6.4)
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


def _family_word(state) -> str | None:
    """The family of ``state``'s block, by its own class, or None."""
    chain = classes_of(state.name)
    return redstone.FAMILIES.get(chain[0]) if chain else None


def _family_cells(cells: dict) -> list:
    """The cells of the five families, in ``(y, z, x)`` order."""
    return [cell for cell in _ordered(cells) if _family_word(cells[cell])]


def settle_asks(cells: dict) -> tuple:
    """Every family cell's shape update from each side and its neighbor
    update, cell by cell in ``(y, z, x)`` order."""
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
# Every case, by sweep and index
# --------------------------------------------------------------------------


def case(sweep: str, index: int, pools: Pools | None = None):
    """The case ``index`` of ``sweep``, made again from its index and the
    pools (:func:`make_pools`' where none are given): a :class:`Generated`,
    or None for a settle slot its circuit leaves empty."""
    pools = make_pools() if pools is None else pools
    if sweep == "hand":
        return hand_cases()[index]
    if sweep == "wire_shape":
        return wire_shape_case(index, pools)
    if sweep == "signal":
        return signal_case(index, pools)
    if sweep == "update":
        return update_case(index, pools)
    if sweep == "settle":
        for made in settle_cases(index // SETTLE_SLOTS):
            if made.index == index:
                return made
        return None
    raise SystemExit(f"no sweep {sweep}")


def sweep_cases(sweep: str, pools: Pools) -> tuple:
    """Every case of ``sweep``, in index order."""
    if sweep == "hand":
        return hand_cases()
    if sweep == "settle":
        return tuple(made for number in range(COUNTS["settle"])
                     for made in settle_cases(number))
    make = {"wire_shape": wire_shape_case, "signal": signal_case,
            "update": update_case}[sweep]
    return tuple(make(index, pools) for index in range(COUNTS[sweep]))


def asked_kinds(cases) -> set:
    """Every kind of question ``cases`` ask."""
    return {token.split("@")[0].split(":")[0] for made in cases for token in made.asks}


# --------------------------------------------------------------------------
# Asking the game
# --------------------------------------------------------------------------

#: The methods whose bytecode the model ports (the 1d spec's section 5), by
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
    asks``, a cell ``x,y,z,n``, a cell not listed air) and
    ``premises.txt``."""
    numbers: dict = {}
    lines = []
    for made in cases:
        cells = []
        for (x, y, z), state in made.cells.items():
            text = state_text(state)
            number = numbers.setdefault(text, len(numbers))
            cells.append(f"{x},{y},{z},{number}")
        center = ",".join(str(v) for v in made.center)
        lines.append("\t".join([made.sweep, str(made.index), center, ";".join(cells),
                                ";".join(made.asks)]))
    with open(os.path.join(work, "states.txt"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{text}\n" for text in numbers))
    with open(os.path.join(work, "cases.tsv"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in lines))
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
        model = answers(PlanView.of(made.cells), made.asks, made.center)
        for token, by_game, by_model in zip(made.asks, said, model):
            if by_game != by_model:
                found.append(Disagreement(made, token, by_game, by_model))
    return found


def _at_rest(token: str, said: str) -> bool:
    return said == ("none" if token.startswith("neighbor") else "same")


def check_cases(cases, game) -> list:
    """What the game must say beyond agreeing with the model: each hand
    case's stated answers; every family cell of a settle configuration at
    rest, but a twin's flipped lamp, which must not be."""
    faults = []
    for made, said in zip(cases, game):
        by_token = dict(zip(made.asks, said))
        if made.sweep == "hand":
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
    return ""


def settle_features(circuit_cases) -> tuple:
    """The settle strata a circuit's configurations hold: every stage kind
    of its spines, its spine count, and ``unreached`` where a thrown lever
    leaves a lamp of its own spine as it is at rest."""
    rest = next(made for made in circuit_cases if made.kind == "rest")
    made = circuit(rest.circuit)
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
    index order up to the sweep's cap (for ``settle``, whole circuits) --
    and every stratum the sweep had. A cap below the strata refuses."""
    if sweep == "hand":
        return tuple(range(len(cases))), ()
    if sweep == "settle":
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
        if len(chosen) > CAPS[sweep]:
            raise SystemExit(f"settle: {len(chosen)} circuits cover its {len(strata)} "
                             f"strata, past its cap of {CAPS[sweep]}")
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

GETTER_WHY = ("Level-taking methods asked over a generated Level that answers "
              "blocks only (the 1d spec, 6.2), no server; phase 3 re-asks a sample "
              "of the update sweep inside the test server")
LEVEL_WHY = "phase 3: what needs the test server"


def _cells_json(cells: dict, numbers: dict) -> list:
    return [[x, y, z, numbers[state_text(state)]]
            for (x, y, z), state in sorted(cells.items(),
                                           key=lambda item: (item[0][1], item[0][2],
                                                             item[0][0]))]


def _case_json(made: Case, numbers: dict) -> dict:
    out = {"sweep": made.sweep, "index": made.index}
    if made.sweep == "hand":
        out["name"] = made.name
    if made.sweep == "settle":
        out["circuit"] = made.circuit
        out["kind"] = made.kind
        out["driver"] = None if made.driver is None else list(made.driver)
    out["center"] = list(made.center)
    out["cells"] = _cells_json(made.cells, numbers)
    if made.sweep == "settle":
        out["written"] = (None if made.written is None
                          else _cells_json(made.written, numbers))
    out["asks"] = list(made.asks)
    out["game"] = list(made.game)
    if made.sweep == "hand":
        out["expect"] = dict(made.expect)
    if made.sweep == "settle":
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
    lines.append(f'    "side": {_compact(pools["side"])},')
    lines.append(f'    "signal": {_compact(pools["signal"])},')
    lines.append(f'    "footing": {_compact(pools["footing"])}')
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
                loads=made.loads)


def sweep_record(sweep: str, cases, game, chosen, strata) -> dict:
    """A sweep's entry: its seed, its count, the sample's size, the digests
    of every case's inputs and answers, and its strata."""
    record = {"seed": SWEEP_IDS[sweep]}
    if sweep == "settle":
        record["count"] = len({made.circuit for made in cases})
        record["sample"] = len({cases[p].circuit for p in chosen})
        record["configurations"] = len(cases)
    else:
        record["count"] = len(cases)
        record["sample"] = len(chosen)
    record["inputs"] = digest(inputs_line(made.sweep, made.index, made.center,
                                          made.cells, made.asks) for made in cases)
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
        model = answers(PlanView.of(made.cells), made.asks, made.center)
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--check", action="store_true",
                        help="compare and compose, and write nothing")
    parser.add_argument("--out", default=FIXTURE_REDSTONE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.version != GAME_VERSION:
        print(f"the generated facts are {GAME_VERSION}'s, not {args.version}'s: rerun "
              f"probe_block_shapes.py --version {args.version} first", file=sys.stderr)
        return 2
    classpath, version_info = game_classpath(args.version)
    game_id, data_version = str(version_info["id"]), int(version_info["world_version"])
    if game_id != GAME_VERSION or data_version != DATA_VERSION:
        print(f"the jar is {game_id} (DataVersion {data_version}) and the generated "
              f"facts are {GAME_VERSION}'s ({DATA_VERSION}): rerun "
              f"probe_block_shapes.py first", file=sys.stderr)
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
        {"getter": {"ran": True, "level": "grid", "why": GETTER_WHY},
         "level": {"ran": False, "why": LEVEL_WHY}},
        premises, pools_json(pools), (), sweeps, tuple(committed))
    text = compose(document)
    read_back(text)
    for sweep in SWEEPS:
        record = sweeps[sweep]
        print(f"  {sweep}: {record.get('configurations', record['count'])} cases, "
              f"{record['sample']} kept, {len(record['strata'])} strata")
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
