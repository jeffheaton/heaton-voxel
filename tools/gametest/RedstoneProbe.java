import java.io.BufferedWriter;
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
import java.util.function.Predicate;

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
import net.minecraft.world.entity.Entity;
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
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.PoweredRailBlock;
import net.minecraft.world.level.block.RedstoneTorchBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.piston.PistonBaseBlock;
import net.minecraft.world.level.block.piston.PistonStructureResolver;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.block.state.properties.RedstoneSide;
import net.minecraft.world.level.border.WorldBorder;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.ticks.LevelTickAccess;
import net.minecraft.world.ticks.TickPriority;

/**
 * Asks the game's own code the probes' questions -- its redstone, and the
 * piston's: whether a block is pushable, what a push moves, a piston's
 * quasi-power -- over grids of blocks with nothing else of a world:
 * tools/probe_redstone.py and tools/probe_level.py write the questions,
 * this answers them, and the Python compares the answers with craft's
 * models.
 *
 * The grid is a Level subclass generated here at run time, allocated
 * without its constructor, that answers its blocks, the block entities the
 * game's own BlockEntity.loadStatic makes from each case's tiles, every
 * entity query with none (recording where it was asked) and a few fixed
 * facts -- its floor, its height and its world border, from level.txt where
 * the exchange holds one -- and throws on every other read; so a method
 * that reads anything else of a world refuses the run, naming itself.
 * Arguments: the exchange directory (states.txt, cases.tsv, tiles.tsv,
 * premises.txt, and level.txt and virtual.txt where written, in;
 * answers.tsv and premises.tsv out, or answers.tsv.failed and exit 3).
 *
 * It answers in two places, through one loop (askCase) and its three hooks,
 * which place a case, make its block entities and clear it: here, over the
 * grid, where placing a case is filling the grid and clearing it nothing;
 * and inside the game's test server, where tools/gametest/LevelStage.java
 * calls serve once a tick, and each case is placed in the server's own
 * level as an offline write (flags 818), asked and cleared within the one
 * call, so no level tick runs while it stands. There every question is
 * asked first through the recorder -- the grid's class with the server's
 * level behind it, which hands that level its reads (blocks, fluids, block
 * entities, the floor, the height, the border, the scheduled ticks), hands
 * on each entity query after recording it, records every write without
 * making it, and throws on every other read, as the grid does -- and then,
 * for a question that writes nothing, of the server's level itself. A cell
 * a token names is the case's own coordinates (rel), wherever the case was
 * placed. In the server a refusal is thrown, never an exit: the test
 * server is the process.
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
        "getWorldBorder", "scheduleTick", "setBlock", "removeBlock",
        "destroyBlock", "blockEvent", "updateNeighborsAt",
        "updateNeighborsAtExceptFromFacing", "neighborChanged",
        "getEntitiesOfClass", "getEntities");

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
    /** The server's level the case stands in, behind the recorder; null on
     * the grid. */
    static Level real;
    /** The case being asked. */
    static Case current;
    static BlockPos asked;
    static final List<String> writes = new ArrayList<>();
    static Object ticks;
    static RandomSource random;

    /** The level a case is asked in, as level.txt gives it: its floor, its
     * height and its world border, made once an exchange. With no level.txt
     * the floor is -64, the height 384 and the border the game's default,
     * as the getter stage has always asked. */
    static int minY = -64;
    static int height = 384;
    static WorldBorder border;

    /** Where the case being asked stands: a cell a token names is the case's
     * own coordinates, this added as it is read and taken away as it is
     * written (rel). Zero on the grid. */
    static BlockPos origin = BlockPos.ZERO;

    /** The sweeps virtual.txt names: their cases are asked of a state at a
     * cell, with nothing placed. */
    static Set<String> virtualSweeps = Set.of();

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
        // In the server a placed case stands in the server's level; a case
        // of a virtual sweep is placed nowhere, and its cells map answers.
        if (real != null && (current == null || !current.virtual()))
            return real.getBlockState(pos);
        BlockState found = cells.get(pos);
        return found == null ? air : found;
    }

    /** A cell as a token writes it: the case's own coordinates, x,y,z. */
    static String rel(BlockPos pos) {
        return (pos.getX() - origin.getX()) + "," + (pos.getY() - origin.getY()) + ","
            + (pos.getZ() - origin.getZ());
    }

    static String where(BlockPos pos) {
        return pos.equals(asked) ? "" : "@" + rel(pos);
    }

    /** A list of cells as a token writes it, in the list's order, ;-joined. */
    static String cells(List<BlockPos> found) {
        StringBuilder out = new StringBuilder();
        for (BlockPos pos : found) {
            if (out.length() > 0) out.append(';');
            out.append(rel(pos));
        }
        return out.toString();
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

    /** What the recorder hands the server's level, in place of the grid's
     * answer: every read the grid answers of a case -- its blocks, fluids
     * and block entities, the floor, the height, the border, the scheduled
     * ticks, whether it is the client and what features it has -- is that
     * level's, and each entity query is recorded as the grid records it
     * and then handed on. NOT_HANDED for anything else, which the grid's
     * own answer takes: a write, recorded and never made, or a read it
     * throws on. A cell of a virtual case is placed nowhere, so its
     * block, fluid and block entity are the grid's own (its cells map),
     * never the server's world at the case's coordinates. */
    static final Object NOT_HANDED = new Object();

    @SuppressWarnings({"unchecked", "rawtypes"})
    static Object handed(String name, String descriptor, Object[] args) {
        boolean placed = current == null || !current.virtual();
        switch (name) {
            case "getBlockState":
                if (placed && args.length == 1 && args[0] instanceof BlockPos pos) return real.getBlockState(pos);
                break;
            case "getFluidState":
                if (placed && args.length == 1 && args[0] instanceof BlockPos pos) return real.getFluidState(pos);
                break;
            case "getBlockEntity":
                if (placed && args.length == 1 && args[0] instanceof BlockPos pos) return real.getBlockEntity(pos);
                break;
            case "getEntitiesOfClass":
                if (ENTITY_QUERIES.contains(name + descriptor) && args[0] instanceof Class<?> type
                        && args[1] instanceof AABB box) {
                    saw(type.getSimpleName(), box);
                    return args.length == 3
                        ? real.getEntitiesOfClass((Class) type, box, (Predicate) args[2])
                        : real.getEntitiesOfClass((Class) type, box);
                }
                break;
            case "getEntities":
                if (ENTITY_QUERIES.contains(name + descriptor) && args[1] instanceof AABB box) {
                    saw("Entity", box);
                    return real.getEntities((Entity) args[0], box, (Predicate) args[2]);
                }
                break;
            case "isClientSide":
                if (args.length == 0) return real.isClientSide();
                break;
            case "enabledFeatures":
                if (args.length == 0) return real.enabledFeatures();
                break;
            case "getMinY":
                if (args.length == 0) return Integer.valueOf(real.getMinY());
                break;
            case "getHeight":
                if (args.length == 0) return Integer.valueOf(real.getHeight());
                break;
            case "getBlockTicks":
                if (args.length == 0) return real.getBlockTicks();
                break;
            case "getWorldBorder":
                if (args.length == 0) return real.getWorldBorder();
                break;
            default:
                break;
        }
        return NOT_HANDED;
    }

    /** Every method the grid level overrides calls this, by name and
     * descriptor. With a server's level behind it (real), it is the
     * recorder: what handed answers is that level's, and the writes are
     * recorded as the grid records them, never made. */
    public static Object answer(String name, String descriptor, Object[] args) {
        if (real != null) {
            Object found = handed(name, descriptor, args);
            if (found != NOT_HANDED) return found;
        }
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
                if (args.length == 0) return Integer.valueOf(minY);
                break;
            case "getHeight":
                if (args.length == 0) return Integer.valueOf(height);
                break;
            case "getBlockTicks":
                if (args.length == 0) return ticks;
                break;
            case "getWorldBorder":
                if (args.length == 0) return border;
                break;
            case "blockEvent":
                // A piston's checkIfExtend sends one: its type, and the
                // direction its data names. Another block's event, or data
                // that names no direction, is no answer: a world read.
                if (args.length == 4 && args[0] instanceof BlockPos pos
                        && args[1] instanceof PistonBaseBlock && args[2] instanceof Integer type
                        && args[3] instanceof Integer data && data >= 0 && data < 6) {
                    writes.add("event" + where(pos) + ":" + type + ":"
                               + Direction.from3DDataValue(data).getName());
                    return null;
                }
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

    /** A cell as a token or a line writes it, the case's own coordinates. */
    static BlockPos parse(String text) {
        String[] parts = text.split(",");
        return new BlockPos(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]),
                            Integer.parseInt(parts[2]));
    }

    /** A cell a token names, where it stands: the case's origin added. */
    static BlockPos cell(String text) {
        return parse(text).offset(origin);
    }

    /** A flag of a token: true for yes, false for no, refused otherwise. */
    static boolean flag(String text, String yes, String no, String token) {
        if (text.equals(yes)) return true;
        if (text.equals(no)) return false;
        throw new IllegalArgumentException(token + ": " + text + " is neither " + yes
                                           + " nor " + no);
    }

    static Level level;
    static RedstoneWireBlock wire;
    static Field guard, firstHalf, secondHalf;
    static Method connection, connecting, target, incoming, input, alternate,
                  prioritize, locked, torchFed, calculate, turnOn, output, refresh, quasi,
                  chain;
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
        return rel(entity.getBlockPos());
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

    /** The case's block entity at a cell, which a question needs: in the
     * server, the one the server's level holds there, which is the one made
     * for the question. */
    static BlockEntity entityAt(BlockPos pos, String token) {
        BlockEntity found = blockEntities.get(pos);
        if (found == null)
            throw new IllegalStateException(token + " was asked where the case holds no "
                                            + "block entity: every such case carries a tile");
        if (real != null) {
            BlockEntity held = real.getBlockEntity(pos);
            if (held != null) return held;
        }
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
            case "push":
                // Whether the cell's block is pushable in a direction, by a
                // piston of a facing, breaking it allowed or not.
                return yes(PistonBaseBlock.isPushable(s, L, c, direction(parts[1]),
                    flag(parts[2], "1", "0", token), direction(parts[3])));
            case "resolve": {
                // What a piston of a facing at the cell moves, extending or
                // retracting: whether it resolves, then the cells it pushes
                // and the cells it breaks, in the game's own list order,
                // given whether or not it resolved.
                PistonStructureResolver resolver = new PistonStructureResolver(
                    L, c, direction(parts[1]), flag(parts[2], "e", "r", token));
                boolean moves = resolver.resolve();
                return yes(moves) + "|" + cells(resolver.getToPush()) + "|"
                    + cells(resolver.getToDestroy());
            }
            case "quasi": {
                if (!(s.getBlock() instanceof PistonBaseBlock))
                    throw new IllegalStateException(token + " was asked of " + text(s)
                                                    + ", which is no piston");
                return yes((Boolean) quasi.invoke(s.getBlock(), L, c, direction(parts[1])));
            }
            case "chain": {
                // Whether a powered or an activator rail is carried by its
                // chain one way, forward ("f", the game's true) or back:
                // PoweredRailBlock.findPoweredRailSignal at depth 0, the
                // call updateState makes (javap, 26.4, 23-41).
                if (!(s.getBlock() instanceof PoweredRailBlock))
                    throw new IllegalStateException(token + " was asked of " + text(s)
                                                    + ", which is no powered rail");
                return yes((Boolean) chain.invoke(s.getBlock(), L, c, s,
                                                  flag(parts[1], "f", "b", token), 0));
            }
            case "turn": {
                // The state turned as a structure turns it, read of no
                // level: BlockState.rotate by a Rotation, or mirror by a
                // Mirror, each named lowercase.
                String turn = parts[1].toUpperCase(java.util.Locale.ROOT);
                return switch (turn) {
                    case "CLOCKWISE_90", "CLOCKWISE_180", "COUNTERCLOCKWISE_90" ->
                        text(s.rotate(Rotation.valueOf(turn)));
                    case "LEFT_RIGHT", "FRONT_BACK" -> text(s.mirror(Mirror.valueOf(turn)));
                    default -> throw new IllegalArgumentException("no turn " + parts[1]
                                                                  + " in " + token);
                };
            }
            default:
                throw new IllegalArgumentException("no question " + parts[0]);
        }
    }

    /** A refusal: on the grid, answers.tsv.failed and exit 3; in the server,
     * whose process this is not ours to end, thrown with the same words. */
    static void fail(Path dir, String why) {
        if (real != null) throw new IllegalStateException(why);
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
               .add(new Tile(parse(fields[2]), tag, fields[3]));
        }
        return out;
    }

    /** The level of an exchange: level.txt's floor, height and border (one
     * line, floor height center_x center_z size), or, with no level.txt, a
     * floor of -64, a height of 384 and the game's default border. The
     * border is made once, here. */
    static void readLevel(Path dir) throws IOException {
        Path file = dir.resolve("level.txt");
        minY = -64;
        height = 384;
        border = new WorldBorder();
        if (!Files.exists(file)) return;
        String line = Files.readString(file, StandardCharsets.UTF_8).strip();
        String[] fields = line.split(" ");
        double centerX = 0, centerZ = 0, size = 0;
        try {
            if (fields.length != 5) throw new NumberFormatException(fields.length + " fields");
            minY = Integer.parseInt(fields[0]);
            height = Integer.parseInt(fields[1]);
            centerX = Double.parseDouble(fields[2]);
            centerZ = Double.parseDouble(fields[3]);
            size = Double.parseDouble(fields[4]);
        } catch (NumberFormatException thrown) {
            fail(dir, "level.txt is no floor, height, center x, center z and size: " + line);
        }
        if (height <= 0 || !(size > 0))
            fail(dir, "level.txt gives a height of " + height + " and a border of size " + size
                 + ": both must be above 0");
        border.setCenter(centerX, centerZ);
        border.setSize(size);
    }

    /** The sweeps virtual.txt names, a sweep a line; none where there is no
     * virtual.txt. */
    static Set<String> readVirtual(Path dir) throws IOException {
        Path file = dir.resolve("virtual.txt");
        if (!Files.exists(file)) return Set.of();
        Set<String> out = new java.util.HashSet<>();
        for (String line : Files.readAllLines(file, StandardCharsets.UTF_8))
            if (!line.isEmpty()) out.add(line);
        return Set.copyOf(out);
    }

    /** One case of cases.tsv: its sweep and index, its center and cells in
     * its own coordinates, its questions, its tiles, and whether its sweep
     * is one virtual.txt names. */
    record Case(String sweep, String index, BlockPos center, Map<BlockPos, BlockState> cells,
                String[] asks, List<Tile> tiles, boolean virtual) {
        String key() {
            return sweep + "\t" + index;
        }
    }

    /** What the one loop asks a caller to do with a case: stand it where it
     * is asked (setting origin), make its block entities afresh with a
     * level as theirs before each question, and take it away again. */
    interface Hooks {
        void place(Case asked);
        Map<BlockPos, BlockEntity> tiles(Case asked, Level level);
        void clear(Case asked);
    }

    /** The exchange being asked, for the hooks' refusals. */
    static Path exchange;

    /** The grid's hooks: a case is placed by filling the grid with its cells
     * at the origin, zero; its tiles are made afresh, each given the grid;
     * clearing it is nothing, since the next case fills the grid anew. */
    static final Hooks GRID = new Hooks() {
        public void place(Case asked) {
            current = asked;
            origin = BlockPos.ZERO;
            cells = asked.cells();
        }

        public Map<BlockPos, BlockEntity> tiles(Case asked, Level given) {
            return made(asked, given);
        }

        public void clear(Case asked) {
        }
    };

    /** A case's block entities made afresh, as a chunk holds them: each by
     * the game's own BlockEntity.loadStatic from a copy of its tag, at its
     * cell where the case stands, and given the level asked as its level,
     * as LevelChunk.setBlockEntity gives a block entity it adds its own. A
     * tile it makes nothing of refuses. */
    static Map<BlockPos, BlockEntity> made(Case asked, Level given) {
        if (asked.tiles().isEmpty()) return Map.of();
        Map<BlockPos, BlockEntity> out = new HashMap<>();
        for (Tile tile : asked.tiles()) {
            BlockPos pos = tile.pos().offset(origin);
            BlockState state = stateAt(pos);
            BlockEntity entity = BlockEntity.loadStatic(pos, state, tile.tag().copy(), lookup);
            if (entity == null)
                fail(exchange, "case " + asked.sweep() + " " + asked.index() + ", the tile at "
                     + rel(pos) + ": BlockEntity.loadStatic made no block entity of "
                     + tile.text() + " for " + text(state));
            entity.setLevel(given);
            out.put(pos, entity);
        }
        return out;
    }

    /** Every state the game has, by its text, made once. */
    static Map<String, BlockState> byText;

    static Map<String, BlockState> stateTable() {
        if (byText == null) {
            Map<String, BlockState> found = new HashMap<>();
            for (Block block : BuiltInRegistries.BLOCK)
                for (BlockState state : block.getStateDefinition().getPossibleStates())
                    found.put(text(state), state);
            byText = found;
        }
        return byText;
    }

    /** One question of a case as it stands, its block entities made afresh
     * before it, and every entity query it made after its answer. */
    static String askOne(Case asked, String token, BlockPos center, Hooks hooks)
            throws Throwable {
        // Made afresh before each question, so a question that changes one
        // leaves the next one's as given.
        blockEntities = hooks.tiles(asked, level);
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
            fail(exchange, "case " + asked.sweep() + " " + asked.index() + ", ask " + token
                 + state + ": " + trace(cause));
        }
        if (!guard.getBoolean(wire))
            fail(exchange, "case " + asked.sweep() + " " + asked.index() + ", ask " + token
                 + ": the wire's shouldSignal was left down");
        // Every entity query the question made, after its answer.
        for (Seen query : seen)
            found += "+saw:" + query.kind() + "@"
                     + rel(new BlockPos(query.x(), query.y(), query.z()));
        return found;
    }

    /** The questions a case of a virtual sweep may ask: push alone, which
     * takes the state as an argument and reads no block. */
    static final String PUSH = "push";

    /** The kinds whose call may write: an update and a tick. Every other
     * kind is a read, and in the server is asked again of its own level. */
    static final Set<String> WRITING = Set.of("shape", "neighbor", "tick");

    static String kind(String token) {
        int at = token.indexOf('@');
        String question = at >= 0 ? token.substring(0, at) : token;
        int colon = question.indexOf(':');
        return colon >= 0 ? question.substring(0, colon) : question;
    }

    /** Every case of the exchange in dir, read: level.txt and virtual.txt
     * first, then states.txt, tiles.tsv and cases.tsv. A tile of a case
     * cases.tsv does not ask, and a question of a virtual case but push,
     * refuse. */
    static List<Case> prepare(Path dir) throws Throwable {
        exchange = dir;
        readLevel(dir);
        virtualSweeps = readVirtual(dir);
        Map<String, BlockState> known = stateTable();
        List<String> states = Files.readAllLines(dir.resolve("states.txt"), StandardCharsets.UTF_8);
        BlockState[] table = new BlockState[states.size()];
        for (int i = 0; i < table.length; i++) {
            table[i] = known.get(states.get(i));
            if (table[i] == null)
                fail(dir, "line " + (i + 1) + " of states.txt names no state the game has: "
                     + states.get(i));
        }
        Map<String, List<Tile>> tiles = readTiles(dir);
        Set<String> tiled = new java.util.HashSet<>();
        List<Case> out = new ArrayList<>();
        for (String line : Files.readAllLines(dir.resolve("cases.tsv"), StandardCharsets.UTF_8)) {
            if (line.isEmpty()) continue;
            String[] fields = line.split("\t", -1);
            Map<BlockPos, BlockState> laid = new HashMap<>();
            if (!fields[3].isEmpty())
                for (String item : fields[3].split(";")) {
                    String[] p = item.split(",");
                    laid.put(new BlockPos(Integer.parseInt(p[0]), Integer.parseInt(p[1]),
                                          Integer.parseInt(p[2])), table[Integer.parseInt(p[3])]);
                }
            String key = fields[0] + "\t" + fields[1];
            List<Tile> caseTiles = tiles.getOrDefault(key, List.of());
            if (!caseTiles.isEmpty()) tiled.add(key);
            Case asked = new Case(fields[0], fields[1], parse(fields[2]), laid,
                                  fields[4].split(";"), caseTiles,
                                  virtualSweeps.contains(fields[0]));
            if (asked.virtual())
                for (String token : asked.asks())
                    if (!kind(token).equals(PUSH))
                        fail(dir, "a virtual case asks " + token
                             + ": only push is asked of a state nothing placed");
            out.add(asked);
        }
        for (String key : tiles.keySet())
            if (!tiled.contains(key))
                fail(dir, "tiles.tsv holds tiles of " + key.replace('\t', ' ')
                     + ", a case cases.tsv does not ask");
        return out;
    }

    /** Every case of the exchange in dir asked over the grid, a line of
     * answers.tsv a case: the grid's one loop. */
    static void askAll(Path dir, Hooks hooks) throws Throwable {
        List<Case> cases = prepare(dir);
        try (BufferedWriter out = Files.newBufferedWriter(dir.resolve("answers.tsv"),
                                                         StandardCharsets.UTF_8)) {
            for (Case asked : cases) {
                hooks.place(asked);
                BlockPos center = asked.center().offset(origin);
                StringBuilder answers = new StringBuilder(asked.sweep()).append('\t')
                    .append(asked.index());
                for (String token : asked.asks())
                    answers.append('\t').append(askOne(asked, token, center, hooks));
                hooks.clear(asked);
                out.write(answers.toString());
                out.write('\n');
            }
        }
    }

    // -- the test server --------------------------------------------------

    /** The server's hooks: a placed case is set into the server's level with
     * the runner's own placement flags, 818 (an offline write: no neighbor
     * or shape update, no onPlace, no drops), its center at the site, and
     * set back to air the same way; a case of a virtual sweep is placed
     * nowhere, at the origin, zero. Each tile is made afresh by the game's
     * own BlockEntity.loadStatic, put into the level's chunk as the chunk
     * holds one, and given the level asked as its level. */
    static final class Served implements Hooks {
        static final int PLACE_FLAGS = 818;
        final BlockPos site;

        Served(BlockPos site) {
            this.site = site;
        }

        public void place(Case asked) {
            current = asked;
            cells = asked.cells();
            if (asked.virtual()) {
                origin = BlockPos.ZERO;
                return;
            }
            origin = site.subtract(asked.center());
            for (Map.Entry<BlockPos, BlockState> cell : asked.cells().entrySet())
                real.setBlock(cell.getKey().offset(origin), cell.getValue(), PLACE_FLAGS);
        }

        public Map<BlockPos, BlockEntity> tiles(Case asked, Level given) {
            if (asked.tiles().isEmpty()) return Map.of();
            Map<BlockPos, BlockEntity> out = new HashMap<>();
            for (Tile tile : asked.tiles()) {
                BlockPos pos = tile.pos().offset(origin);
                BlockState state = stateAt(pos);
                BlockEntity entity = BlockEntity.loadStatic(pos, state, tile.tag().copy(), lookup);
                if (entity == null)
                    fail(exchange, "case " + asked.sweep() + " " + asked.index() + ", the tile at "
                         + rel(pos) + ": BlockEntity.loadStatic made no block entity of "
                         + tile.text() + " for " + text(state));
                real.getChunkAt(pos).setBlockEntity(entity);
                entity.setLevel(given);
                out.put(pos, entity);
            }
            return out;
        }

        public void clear(Case asked) {
            if (asked.virtual()) return;
            for (BlockPos cell : asked.cells().keySet())
                real.setBlock(cell.offset(origin), air, PLACE_FLAGS);
        }
    }

    /** The recorder, made once a server, and the exchange being served. */
    static Level recorder;
    static Path serving;
    static List<Case> pending;
    static int next;
    static List<String> recordedLines, realLines;
    /** What the exchange served has answered: its cases, its questions
     * asked through the recorder and those asked of the server's level. */
    static int servedCases, servedAsks, servedReal;

    /** Asks the exchange in dir inside the test server: called by
     * tools/gametest/LevelStage.java once a tick until it answers true.
     * The first call of a server makes the handles and the recorder (the
     * server has bootstrapped, bound its tags and its components, so this
     * does none of that; lookup is the server's own); the first call of an
     * exchange reads it and holds level.txt to the level given. Each call
     * then places, asks and clears at most placed placed cases or virtual
     * virtual ones: every question through the recorder, written to
     * answers.tsv, and, where it writes nothing, of the level itself,
     * written to answers-real.tsv (a "-" for a question that may write).
     * A refusal is thrown, the case standing cleared, and the exchange is
     * then abandoned. */
    public static boolean serve(Level given, BlockPos site, Path dir, int placed, int virtual)
            throws Throwable {
        try {
            return serveSome(given, site, dir, placed, virtual);
        } catch (Throwable thrown) {
            serving = null;
            pending = null;
            throw thrown;
        }
    }

    static boolean serveSome(Level given, BlockPos site, Path dir, int placed, int virtual)
            throws Throwable {
        real = given;
        if (recorder == null) {
            air = Blocks.AIR.defaultBlockState();
            lookup = given.registryAccess();
            ticks = throwing(LevelTickAccess.class, Map.of());
            random = (RandomSource) throwing(RandomSource.class, Map.of());
            handles();
            recorder = allocate(gridLevel(new ArrayList<>()));
        }
        if (!dir.equals(serving)) {
            serving = null;
            servedCases = servedAsks = servedReal = 0;
            pending = prepare(dir);
            String exchanged = (minY) + ".." + (minY + height - 1) + " bordered "
                + border.getCenterX() + "," + border.getCenterZ() + "," + border.getSize();
            WorldBorder own = given.getWorldBorder();
            String here = given.getMinY() + ".." + given.getMaxY() + " bordered "
                + own.getCenterX() + "," + own.getCenterZ() + "," + own.getSize();
            if (!exchanged.equals(here))
                fail(dir, "the exchange is of a world " + exchanged + " and this level is " + here);
            next = 0;
            recordedLines = new ArrayList<>();
            realLines = new ArrayList<>();
            serving = dir;
        }
        exchange = dir;
        if (!guard.getBoolean(wire)) fail(dir, "the wire's shouldSignal is down before any case");
        Hooks hooks = new Served(site);
        int placedNow = 0, virtualNow = 0;
        while (next < pending.size()) {
            Case asked = pending.get(next);
            if (asked.virtual() ? virtualNow >= virtual : placedNow >= placed) return false;
            if (asked.virtual()) virtualNow++;
            else placedNow++;
            StringBuilder recorded = new StringBuilder(asked.sweep()).append('\t').append(asked.index());
            StringBuilder itself = new StringBuilder(asked.sweep()).append('\t').append(asked.index());
            hooks.place(asked);
            try {
                BlockPos center = asked.center().offset(origin);
                for (String token : asked.asks()) {
                    level = recorder;
                    recorded.append('\t').append(askOne(asked, token, center, hooks));
                    servedAsks++;
                    if (WRITING.contains(kind(token))) {
                        itself.append("\t-");
                        continue;
                    }
                    level = given;
                    itself.append('\t').append(askOne(asked, token, center, hooks));
                    servedReal++;
                }
            } finally {
                level = recorder;
                hooks.clear(asked);
                current = null;
            }
            recordedLines.add(recorded.toString());
            realLines.add(itself.toString());
            servedCases++;
            next++;
        }
        Files.writeString(dir.resolve("answers.tsv"), lines(recordedLines), StandardCharsets.UTF_8);
        Files.writeString(dir.resolve("answers-real.tsv"), lines(realLines), StandardCharsets.UTF_8);
        serving = null;
        pending = null;
        return true;
    }

    static String lines(List<String> found) {
        StringBuilder out = new StringBuilder();
        for (String line : found) out.append(line).append('\n');
        return out.toString();
    }

    static Method reflect(Class<?> owner, String name, Class<?>... params) throws Exception {
        Method method = owner.getDeclaredMethod(name, params);
        method.setAccessible(true);
        return method;
    }

    /** The handles the questions call the game's private methods through,
     * and the wire's guard. */
    static void handles() throws Exception {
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
        quasi = reflect(PistonBaseBlock.class, "getNeighborSignal",
                        SignalGetter.class, BlockPos.class, Direction.class);
        chain = reflect(PoweredRailBlock.class, "findPoweredRailSignal", Level.class,
                        BlockPos.class, BlockState.class, boolean.class, int.class);
        firstHalf = CompoundContainer.class.getDeclaredField("container1");
        firstHalf.setAccessible(true);
        secondHalf = CompoundContainer.class.getDeclaredField("container2");
        secondHalf.setAccessible(true);
    }

    public static void main(String[] args) throws Throwable {
        Path dir = Path.of(args[0]);
        exchange = dir;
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

        handles();
        premises(dir);
        if (!guard.getBoolean(wire)) fail(dir, "the wire's shouldSignal is down before any case");
        askAll(dir, GRID);
    }
}
