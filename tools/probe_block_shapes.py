#!/usr/bin/env python3
"""Ask the game what shape every block state is, and vendor the answer.

The judged tier classifies blocks by name -- what a body walks through
(:func:`heaton_voxel.craft.survey.step_kind`), what a rail can stand on
(``heaton_voxel.craft.build._holds_rail_top``), what is water -- and a name
is only a guess about a shape. The game knows the shape. This runs a few
lines of Java against the installed jar, through the launcher's own
runtime (a full JDK, so a single source file runs as it is), and records
for every block state the game has:

* the height of its collision shape, in sixteenths of a block (-1: none)
* whether that shape stands in the middle of the cell, where a body
  walking through the cell would be
* whether its top face is ``RIGID`` -- a full square, which is what a
  rail needs under it
* which of its six faces are sturdy, ``FULL`` and ``CENTER`` -- what a
  button, a torch, a ladder or a lantern needs to stay attached
* whether it is solid (a sign's footing) and whether it conducts
  redstone (a button on glass sticks, and opens nothing)
* the light it gives off and the light it takes to cross
* whether the block falls (``Fallable``) and whether the state holds fluid
* the faces its shape closes to light -- a slab's solid half, a snow
  layer's underside -- one 16x16 mask per face from
  ``LightEngine.getOcclusionShape``, and the mask model is proven against
  the game's own ``Shapes.faceShapeOccludes`` for every pair of distinct
  face shapes before anything is written
* whether a monster can stand on it (``isValidSpawn``, for a zombie or a
  fire-immune wither skeleton) and whether the cell passes the game's
  per-cell test of room to spawn in (``NaturalSpawner.isValidEmptySpawnBlock``,
  for a zombie). That test is not the whole of it: the game then also
  needs the mob's box clear of collision (``noCollision`` on
  ``getSpawnAABB``), which no one state answers, so a fence, a wall, a
  chest or a bottom slab passes it. Both read block tags, so the run first
  binds the game's own tags out of its bundled data pack, the way a server
  does: a rail (``prevent_mob_spawning_inside``) or a fire is no place to
  spawn
* how water moves through it, as ``FlowingFluid`` asks: whether its fluid
  is water (the ``#water`` fluid tag, so a flowing level counts and lava
  does not); whether water can enter the cell at all (the game's own
  ``canHoldAnyFluid``, called by reflection once the tags are bound: a
  ``LiquidBlockContainer``, or a block tagged ``washed_away_by_fluids`` --
  which holds water and lava themselves); whether it is such a container,
  and takes a water source (``canPlaceLiquid``); and the faces of its
  collision shape that water's wall test sees, one 16x16 mask per face, cut
  as ``Shapes.mergedFaceOccludes`` cuts them. Two proofs run before
  anything is written: the masks are held to the game's own private
  ``canPassThroughWall`` for every ordered pair of distinct collision
  shapes (told apart by their boxes and by the grid each is sliced on),
  each way along every axis, and no container may take flowing
  water, which the flow model built on these facts assumes

The jar's data, read straight out of the zip with no Java, supplies the
rest: the block tags the judged tier is held to (the Java run lists the
same tags from the bound registry, and the two must agree member for
member), each block's place in the motion-blocking heightmaps (the two
``blocks_motion_in_heightmap`` tags, which 26.3's ``Heightmap$Types``
test), and each dimension type's monster spawn light rules.

One game fact rides along that is not about blocks: which villager type a
biome gives a villager standing in it. ``VillagerType.byBiome`` is the
biome's entry in the private ``BY_BIOME`` table, which the Java run reads
by reflection, or ``VillagerData.DEFAULT_TYPE`` for a biome the table does
not name; the run lists both, and every type the ``villager_type`` registry
holds, and every biome the table names must be one the jar ships.

The same run asks how every state takes part in a redstone machine, once,
so that the machines craft builds read the game's answers and never a name
list. A state's signals are asked through a getter every method of which
throws, so a signal that reads its surroundings -- a wire its neighbors, a
comparator or a trapped chest its block entity -- is recorded as reading
the world (``WORLD``) rather than as what air would give:

* whether it is a signal source, the weak and the strong signal it gives
  toward each face (``getSignal``, ``getDirectSignal``), and whether dust
  beside it joins it (``shouldRedstoneWireConnectTo``), which must never
  read the world, or nothing is written
* whether a comparator reads it (``hasAnalogOutputSignal``), how a piston
  treats it (``getPistonPushReaction``, under the game's own names,
  ``IMMOVEABLE`` its spelling), whether it holds a block entity, whether
  nothing breaks it, whether it is sticky (the private
  ``PistonStructureResolver.isSticky``), whether it takes random ticks,
  whether lava sets it alight, its friction, and whether dust stands on it
  (the private ``RedstoneWireBlock.canSurviveOn``) or climbs it (a
  trapdoor); its rigid top is the column above, promoted
* what a comparator reads of it, where it reads one: the game's
  ``getAnalogOutputSignal`` asked with no ``Level`` at all, toward every
  side, the answers agreeing. Some blocks answer from their own state (a
  cake's bites, a composter's level, a respawn anchor's charge, an end
  portal frame's eye) and the rest read the world (a container's
  contents, a lectern's book). ``Level`` is a class, so no proxy can stand
  in for it as one stands in for the signals' getter: a read of the world
  dereferences the null and throws a ``NullPointerException`` whose
  message names the ``level`` it read (the JVM runs with
  ``-XX:-OmitStackTraceInFastThrow``, so every one carries its message),
  which is recorded as ``WORLD``; one naming anything else, and any other
  throw, refuses the run, naming the state
* what it stands on: its ``canSurvive`` over a few cells behind a
  ``LevelReader`` -- blocks and fluids answered, block entities none, a
  default method run as the game wrote it, and any other read (light, a
  biome) a throw, which leaves the state's footing unmodeled, naming why.
  A state that does not survive alone in air is fragile; a lone stone,
  then one neighbor of every support signature, then the block's own
  states and the states of the blocks its classes name or read in a tag
  (what holds a door's upper half is its lower half, and a piston's head
  its piston), finds the sides that hold it. One representative of each
  block and set of sides -- each side marked where only the block's own
  hold it -- is swept over every state the game has on each side, and
  each side is given the one candidate rule (a face test, a dust footing,
  or a vendored ``supports_*`` tag its own classes read) that answers as
  the game does for every one of them; every other state is held to that
  rule over one neighbor of each signature, and nothing beside it may
  break it while it is held. A block's first state that nothing in that
  pool holds meets every state on every side, so that no lone neighbor
  holds it is read, not sampled, and one the pool missed refuses the run.
  A footing is ``canSurvive``'s rule: one a block keeps in
  ``neighborChanged`` or ``updateShape`` is outside it unless named, and
  the named ones -- an ascending rail, a bell between two walls and a
  nether portal -- are unmodeled, saying where their rule is, each on a
  premise read out of the jar's bytecode (the methods it names still call
  what it says), and the two kept in ``updateShape`` asked of every state
  they name besides, through the same cells: a bell between two walls
  that loses either must come back a bell on the other, and a portal with
  no frame round it must be taken away. Every state given a modeled
  footing is then updated from each side in turn, nothing round it but
  the neighbor it was found on, and an update that turns it into another
  block refuses the run unless a named reshape says so: a lone half of a
  bed breaks, a door's or a tall plant's lower half breaks with no upper
  half over it, and an attached stem whose fruit is gone becomes a stem
* per block: its block entity's type and slots -- a ``Container``'s, or
  -1 for none, read off one the run makes or, where it can make none, off
  the class its type is declared to make -- the instrument it sounds
  under a note block, and its classes; and the classes of the jar whose
  bytecode reads a signal (a call of one of ``SignalGetter``'s
  propagation methods -- the default methods it declares, read off the
  class -- on a getter, a ``Level`` among them, and never a block state's
  own ``getSignal``), and two constants (``MAX_PUSH_DEPTH``,
  ``SIGNAL_MAX``)

Proofs run before anything is written: the wire's ``shouldSignal`` guard
is true before and after the state loop and after every throw; the
stickiness model is held to the private ``canStickToEachOther`` for every
sticky state against every state, both ways; each footing to the game, as
above, each named exception's premise to the jar's bytecode and, where its
rule is ``updateShape``'s, each of its states to the rule, and each
modeled footing to its shape updates; every ``NullPointerException`` an
analog signal throws to the null ``level``; the class a block entity type
is declared to make to every block entity the run makes; the order wire
joins are asked in to ``WIRE_SIDES``; and the propagation methods
``SignalGetter`` declares to ``SIGNAL_METHODS``, which the generated
comment names.

It writes that to ``fixtures/block_shapes.json``, one block per line,
each block's states summarized as its commonest record plus the
exceptions, keyed by the fewest properties that pick them out. The tests
hold the classifiers to it, and ``craft.biomes``' villager table. After a
game update, rerun this and read the failures: each one is a block the
tables have never heard of, or a shape the update changed.

The same run writes ``heaton_voxel/craft/block_facts.py``: the support,
power, light, occlusion and spawn facts, for every block that is not a
plain cube, plus heightmap membership and fluid, which is what the
survival audit, the iron-door check and the light simulation read at run
time, and beside them, in a table of their own so the first is untouched,
how water moves through every block that is not a plain cube to water,
and after that, in tables of their own again, the machine facts above;
and ``heaton_voxel/craft/block_registry.py``: every block id the game has,
the values each of its properties takes, and which blocks fall and which
are always fluid, and always water. All three are generated; edit none by
hand.

All three are composed in memory first. When ``--version`` is the game the
facts were last written from -- which ``block_facts.py``'s ``GAME_VERSION``
line says, and if that file or line is gone while the fixture's ``"game"``
or the registry's ``GAME_VERSION`` names the game being run, nothing is
written -- ``block_registry.py`` must come out byte for byte as it stands;
so must every top-level statement of ``block_facts.py`` but its docstring,
comments and all, in its order, with every name it binds bound exactly
once -- the names held being whatever the file binds, so whatever a run
wrote the next one keeps, and a new fact goes in a table of its own; and
so must every line of every section of the fixture, but for tags appended
to ``tags`` and new sections before ``blocks``, and the fixture's states
must read back as they did. Every fact must read back out of the composed
texts, the old tables' answers (``facts()``, ``in_heightmap()``,
``holds_fluid()``, ``holds_water()``, ``known()``) state by state as much
as the new ones, so a table is held by what it answers and not by its
text alone. Otherwise nothing is written; and when all of it holds, each
of the three is written whole to a temporary file beside its target, and
only once all three are is each renamed over its target, ``block_facts.py``
last, and the directories flushed: a failure while writing leaves all
three as they stood, and an interruption between the renames leaves some
new and the rest old, which a rerun heals.

Usage::

    python tools/probe_block_shapes.py --version 26.3
"""

from __future__ import annotations

import argparse
import ast
import collections
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import types
import zipfile
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from heaton_voxel.nbt import _fsync_directory, _replace  # noqa: E402
from fixtures import (  # noqa: E402
    FIXTURE_BLOCK_SHAPES,
    BlockMechanics,
    BlockShape,
    MachineFacts,
    VillagerTypes,
    block_analog,
    block_footings,
    block_mechanics,
    block_shapes,
    block_tags,
    dimension_types,
    machine_facts,
    villager_types,
)
from generate_block_defaults import JRE, game_classpath  # noqa: E402

PROBE = """\
import java.io.InputStream;
import java.io.PrintStream;
import java.lang.classfile.ClassFile;
import java.lang.classfile.ClassModel;
import java.lang.classfile.CodeElement;
import java.lang.classfile.MethodModel;
import java.lang.classfile.constantpool.ClassEntry;
import java.lang.classfile.constantpool.FieldRefEntry;
import java.lang.classfile.constantpool.MemberRefEntry;
import java.lang.classfile.constantpool.PoolEntry;
import java.lang.classfile.instruction.FieldInstruction;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.lang.reflect.ParameterizedType;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Predicate;
import java.util.stream.Collectors;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import com.google.common.math.DoubleMath;

import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.TagKey;
import net.minecraft.tags.TagLoader;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.attribute.EnvironmentAttributeReader;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.npc.villager.VillagerData;
import net.minecraft.world.entity.npc.villager.VillagerType;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.SignalGetter;
import net.minecraft.world.level.block.AbstractBedBlock;
import net.minecraft.world.level.block.AttachedStemBlock;
import net.minecraft.world.level.block.BaseRailBlock;
import net.minecraft.world.level.block.BellBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Fallable;
import net.minecraft.world.level.block.LiquidBlockContainer;
import net.minecraft.world.level.block.NetherPortalBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.StemBlock;
import net.minecraft.world.level.block.SupportType;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.piston.PistonStructureResolver;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BellAttachType;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.lighting.LightEngine;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.redstone.Redstone;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.BooleanOp;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.SliceShape;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.ticks.LevelTickAccess;

public class ShapeProbe {
    /** The column a player's 0.6-wide body sweeps through a cell's middle. */
    static final VoxelShape BODY = Shapes.box(0.2, 0.0, 0.2, 0.8, 1.0, 0.8);

    /** Refuse, in a file beside the table, since the game owns stdout. */
    static void fail(String table, String why) throws Exception {
        PrintStream out = new PrintStream(table + ".failed", "UTF-8");
        out.println(why);
        out.close();
        System.exit(3);
    }

    /** A bound in sixteenths, refusing one off the grid. */
    static int sixteenths(double bound, String table, String what) throws Exception {
        double scaled = bound * 16;
        long rounded = Math.round(scaled);
        if (Math.abs(scaled - rounded) > 1e-6)
            fail(table, what + " has a face bound off the 1/16 grid: " + bound);
        return (int) Math.max(0, Math.min(16, rounded));
    }

    /** A bound in sixteenths, rounded into the box it bounds. */
    static int inward(double bound, boolean lower) {
        double scaled = bound * 16;
        long rounded = lower ? (long) Math.ceil(scaled - 1e-6)
                             : (long) Math.floor(scaled + 1e-6);
        return (int) Math.max(0, Math.min(16, rounded));
    }

    /**
     * A face shape as a 256-bit mask on the face's plane: bit u*16+v is the
     * sixteenth [u, u+1) x [v, v+1), u and v being (y, z) on an X face,
     * (x, z) on a Y face and (x, y) on a Z face.
     */
    static long[] mask(VoxelShape shape, Direction.Axis axis, String table,
                       String what) throws Exception {
        return mask(shape, axis, table, what, false);
    }

    /**
     * mask(), but with whole set a bound off the grid is rounded into its
     * box rather than refused, so the mask holds the sixteenths the shape
     * covers whole: a chain or a bamboo stalk stands on thirty-seconds, and
     * covers none of the sixteenths it only cuts into.
     */
    static long[] mask(VoxelShape shape, Direction.Axis axis, String table,
                       String what, boolean whole) throws Exception {
        long[] words = new long[4];
        for (AABB box : shape.toAabbs()) {
            double u0, u1, v0, v1;
            if (axis == Direction.Axis.X) {
                u0 = box.minY; u1 = box.maxY; v0 = box.minZ; v1 = box.maxZ;
            } else if (axis == Direction.Axis.Y) {
                u0 = box.minX; u1 = box.maxX; v0 = box.minZ; v1 = box.maxZ;
            } else {
                u0 = box.minX; u1 = box.maxX; v0 = box.minY; v1 = box.maxY;
            }
            int ua = whole ? inward(u0, true) : sixteenths(u0, table, what);
            int ub = whole ? inward(u1, false) : sixteenths(u1, table, what);
            int va = whole ? inward(v0, true) : sixteenths(v0, table, what);
            int vb = whole ? inward(v1, false) : sixteenths(v1, table, what);
            for (int u = ua; u < ub; u++)
                for (int v = va; v < vb; v++) {
                    int bit = u * 16 + v;
                    words[bit >> 6] |= 1L << (bit & 63);
                }
        }
        return words;
    }

    static boolean covers(long[] a, long[] b) {
        for (int i = 0; i < 4; i++)
            if ((a[i] | b[i]) != -1L) return false;
        return true;
    }

    static String hex(long[] words) {
        return String.format("%016x%016x%016x%016x", words[3], words[2], words[1], words[0]);
    }

    /**
     * The face of a collision shape that water's wall test sees, cut as
     * Shapes.mergedFaceOccludes cuts it: the layer of the shape's own grid
     * nearest the face when the shape ends on the face, and nothing when it
     * stops short of the face or runs past it (a fence's top, a block and a
     * half up, shows the cell above nothing). The layer is the grid's, not
     * the face's: a pointed dripstone the game offsets toward the corner of
     * its cell keeps an empty layer of its grid outside the cell there, and
     * shows that side nothing -- read, like every offset shape, where the
     * probe asks, at the origin.
     */
    static VoxelShape wallFace(VoxelShape shape, Direction face) {
        Direction.Axis axis = face.getAxis();
        if (face.getAxisDirection() == Direction.AxisDirection.POSITIVE) {
            if (!DoubleMath.fuzzyEquals(shape.max(axis), 1.0, 1.0E-7))
                return Shapes.empty();
            return new SliceShape(shape, axis, shape.getCoords(axis).size() - 2);
        }
        if (!DoubleMath.fuzzyEquals(shape.min(axis), 0.0, 1.0E-7))
            return Shapes.empty();
        return new SliceShape(shape, axis, 0);
    }

    // ------------------------------------------------------------------
    // How each state takes part in a machine.
    // ------------------------------------------------------------------

    /** A read of the world, where a fact was to be the state's alone. */
    private static final class WorldRead extends RuntimeException {
        WorldRead(String what) {
            super(what, null, false, false);
        }
    }

    /** Object's own methods on a proxy, which read no world. */
    static Object own(Object proxy, Method method, Object[] args, String name) {
        switch (method.getName()) {
            case "hashCode": return System.identityHashCode(proxy);
            case "equals": return proxy == args[0];
            default: return name;
        }
    }

    /** A method called by reflection, what it throws thrown as itself. */
    static Object call(Method method, Object target, Object... args) throws Throwable {
        try {
            return method.invoke(target, args);
        } catch (InvocationTargetException wrapped) {
            throw wrapped.getCause();
        }
    }

    /**
     * A few cells, the rest air, behind a LevelReader: each cell's block
     * and fluid are answered, a block entity is none, the build height is
     * the overworld's, a default method runs as the game wrote it, and
     * anything else -- light, a biome, the border, a chunk, a heightmap --
     * is a read of a world this is not, and throws.
     */
    static final class Cells implements InvocationHandler {
        final BlockPos[] at = new BlockPos[4];
        final BlockState[] held = new BlockState[4];
        final BlockState air = Blocks.AIR.defaultBlockState();
        int count;

        void clear() {
            count = 0;
        }

        void put(BlockPos pos, BlockState state) {
            for (int i = 0; i < count; i++)
                if (at[i].equals(pos)) {
                    held[i] = state;
                    return;
                }
            at[count] = pos;
            held[count++] = state;
        }

        BlockState get(BlockPos pos) {
            for (int i = 0; i < count; i++)
                if (at[i].equals(pos)) return held[i];
            return air;
        }

        public Object invoke(Object proxy, Method method, Object[] args) throws Throwable {
            if (method.getDeclaringClass() == Object.class)
                return own(proxy, method, args, "Cells");
            int arity = args == null ? 0 : args.length;
            String name = method.getName();
            if (arity == 1 && name.equals("getBlockState"))
                return get((BlockPos) args[0]);
            if (arity == 1 && name.equals("getFluidState"))
                return get((BlockPos) args[0]).getFluidState();
            if (arity == 1 && name.equals("getBlockEntity"))
                return null;
            if (arity == 0 && name.equals("getMinY"))
                return -64;
            if (arity == 0 && name.equals("getHeight"))
                return 384;
            if (method.isDefault())
                return InvocationHandler.invokeDefault(proxy, method, args);
            throw new WorldRead(name);
        }
    }

    /** Why the last canSurvive that answered -1 did. */
    static String why;

    /** canSurvive over the cells as they stand: 1, 0, or -1 when it read
     *  the world or threw, why saying which. */
    static int survives(BlockState state, LevelReader level) {
        try {
            return state.canSurvive(level, BlockPos.ZERO) ? 1 : 0;
        } catch (WorldRead read) {
            why = "it reads " + read.getMessage();
        } catch (RuntimeException | StackOverflowError thrown) {
            why = "it throws " + thrown.getClass().getSimpleName();
        }
        return -1;
    }

    /**
     * The world a shape update is asked in: the cells, behind a
     * LevelReader of its own that also answers as a server does (not the
     * client side, where no block is ever removed), with the game's own
     * registries and no environment attributes, so that an update asking
     * any of those runs as the game wrote it; anything else the cells do
     * not answer is a read of a world this is not, and throws.
     */
    static final class Updates implements InvocationHandler {
        final Cells cells;
        final RegistryAccess registries;

        Updates(Cells cells, RegistryAccess registries) {
            this.cells = cells;
            this.registries = registries;
        }

        public Object invoke(Object proxy, Method method, Object[] args) throws Throwable {
            if (args == null || args.length == 0)
                switch (method.getName()) {
                    case "isClientSide": return false;
                    case "registryAccess": return registries;
                    case "environmentAttributes": return EnvironmentAttributeReader.EMPTY;
                    default: break;
                }
            return cells.invoke(proxy, method, args);
        }
    }

    /** Ticks a shape update schedules, scheduled into nothing, with none
     *  scheduled already: a ScheduledTickAccess, and the LevelTickAccess
     *  it gives. */
    static Object ticks(Object proxy, Method method, Object[] args) {
        if (method.getDeclaringClass() == Object.class)
            return own(proxy, method, args, "TICKS");
        switch (method.getName()) {
            case "scheduleTick": case "schedule": return null;
            case "hasScheduledTick": case "willTickThisTick": return false;
            case "count": return 0;
            case "getBlockTicks": case "getFluidTicks": return TICK_ACCESS;
            default: throw new WorldRead(method.getName());
        }
    }

    static LevelReader UPDATING;
    static ScheduledTickAccess TICKS;
    static LevelTickAccess<?> TICK_ACCESS;

    /** The state at the origin after a shape update from one side: the
     *  cells hold it, one neighbor besides (or none), and on that side the
     *  neighbor it is told of. */
    static BlockState update(BlockState state, BlockPos a, BlockState at, Direction from,
                             BlockState neighbor) {
        CELLS.clear();
        CELLS.put(BlockPos.ZERO, state);
        if (a != null) CELLS.put(a, at);
        BlockPos side = BlockPos.ZERO.relative(from);
        CELLS.put(side, neighbor);
        return state.updateShape(UPDATING, TICKS, BlockPos.ZERO, from, side, neighbor,
                                 RandomSource.create(0));
    }

    /** Refuse a run whose wire has stopped signaling, as a read through
     *  RedstoneWireBlock.getBlockSignal leaves it while it runs. */
    static void guard(Field shouldSignal, String table, String when) throws Exception {
        if (!shouldSignal.getBoolean(Blocks.REDSTONE_WIRE))
            fail(table, "RedstoneWireBlock.shouldSignal is false " + when
                 + ", so every wire would read 0");
    }

    static String describe(BlockState state) {
        return BuiltInRegistries.BLOCK.getKey(state.getBlock()) + "["
            + state.getValues().map(Object::toString).sorted()
                .collect(Collectors.joining(",")) + "]";
    }

    // The footing sweep's world: every state, each one's support
    // signature by the face it shows a neighbor, one neighbor of each
    // signature, each block's own neighbors besides, and the groups
    // already proven.
    static String TABLE;
    static List<BlockState> STATES;
    static int N;
    static int[] ALL;
    static int[][] SIG;
    static int[][] SAMPLES;
    static int STONE;
    static Cells CELLS;
    static LevelReader LEVEL;
    static String[] KIND_NAMES;
    /** Each block's neighbors besides one of each signature: its own
     *  states, and the states of the blocks its classes name or read in a
     *  tag -- what holds a block up may be a block and not a kind of face,
     *  as a door's upper half is held by the same door below it and a piston's
     *  head by its piston. */
    static final Map<Block, int[]> EXTRA = new HashMap<>();
    static final Map<String, Integer> ANYWHERE = new HashMap<>();
    static final Map<String, String> ANYWHERE_WHY = new HashMap<>();
    static final Map<String, int[]> GROUP_KINDS = new HashMap<>();
    static final Map<String, String> GROUP_WHY = new HashMap<>();
    /** Per block whose first state no neighbor of its pool holds, why its
     *  states like that are unmodeled, once that state has met every state
     *  the game has on every side. */
    static final Map<String, String> NO_LONE = new HashMap<>();

    /** Where footingOf found a modeled footing's first holder: its side
     *  (null for a state that stands anywhere) and its index. */
    static Direction HELD_SIDE;
    static int HELD_BY;

    /** survives() with the state at the origin and each neighbor given. */
    static int with(BlockState state, BlockPos a, BlockState at, BlockPos b, BlockState bt) {
        CELLS.clear();
        CELLS.put(BlockPos.ZERO, state);
        if (a != null) CELLS.put(a, at);
        if (b != null) CELLS.put(b, bt);
        return survives(state, LEVEL);
    }

    /**
     * What a state stands on: "" anywhere, "side=kind,..." for the sides
     * that hold it and the rule each holds it by, or "unmodeled:why".
     */
    static String footingOf(int i, String name, int mask) throws Exception {
        BlockState state = STATES.get(i);
        Direction[] dirs = Direction.values();
        HELD_SIDE = null;
        HELD_BY = -1;
        int alone = with(state, null, null, null, null);
        if (alone < 0) return "unmodeled:" + why;
        if (alone == 1) {
            // It survives alone; nothing beside it may break it. A block's
            // first such state meets every state the game has on every
            // side, and its others one of each signature -- or, where the
            // first broke, are unmodeled with it.
            if (ANYWHERE_WHY.containsKey(name)) return "unmodeled:" + ANYWHERE_WHY.get(name);
            boolean rep = ANYWHERE.putIfAbsent(name, i) == null;
            for (Direction e : dirs) {
                BlockPos at = BlockPos.ZERO.relative(e);
                for (int j : rep ? ALL : SAMPLES[e.getOpposite().ordinal()]) {
                    int s = with(state, at, STATES.get(j), null, null);
                    String broke = s < 0 ? why
                        : s == 0 ? "it breaks beside something to its " + e : null;
                    if (broke != null) {
                        if (rep) ANYWHERE_WHY.put(name, broke);
                        return "unmodeled:" + broke;
                    }
                }
            }
            return "";
        }
        // Fragile. Which sides hold it, one neighbor at a time: a lone
        // stone, then one neighbor of every support signature, then the
        // block's own neighbors (EXTRA). A group is the block and the
        // sides that hold it, each marked where only one of the block's
        // own holds it -- a particular block and no kind of face -- so
        // that a door's upper half, which its lower half holds, is never
        // the representative of the lower halves, which a sturdy top
        // holds.
        int[] holder = new int[6];
        List<Direction> held = new ArrayList<>();
        StringBuilder key = new StringBuilder(name);
        int[] extra = EXTRA.get(state.getBlock());
        for (Direction d : dirs) {
            holder[d.ordinal()] = -1;
            BlockPos at = BlockPos.ZERO.relative(d);
            int[] pool = SAMPLES[d.getOpposite().ordinal()];
            int k = -1;
            for (; k < pool.length + extra.length; k++) {
                int j = k < 0 ? STONE : k < pool.length ? pool[k] : extra[k - pool.length];
                int s = with(state, at, STATES.get(j), null, null);
                if (s < 0) return "unmodeled:" + why;
                if (s == 1) {
                    holder[d.ordinal()] = j;
                    break;
                }
            }
            if (holder[d.ordinal()] >= 0) {
                held.add(d);
                key.append(' ').append(d).append(k < pool.length ? "" : "*");
            }
        }
        if (held.isEmpty()) {
            // The block's first state like this meets every state the game
            // has on every side, so that no lone neighbor holds it is read,
            // not sampled; one its pool missed refuses the run.
            if (!NO_LONE.containsKey(name)) {
                String found = "no lone neighbor holds it";
                search:
                for (Direction d : dirs) {
                    BlockPos at = BlockPos.ZERO.relative(d);
                    for (int j = 0; j < N; j++) {
                        int s = with(state, at, STATES.get(j), null, null);
                        if (s < 0) {
                            found = why;
                            break search;
                        }
                        if (s == 1)
                            fail(TABLE, describe(state) + " is held from its " + d + " by "
                                 + describe(STATES.get(j)) + " alone, which its pool of"
                                 + " neighbors missed: one of each support signature, its"
                                 + " own states, and the blocks its classes name or read"
                                 + " in a tag");
                    }
                }
                NO_LONE.put(name, found);
            }
            return "unmodeled:" + NO_LONE.get(name);
        }
        String group = key.toString();
        if (GROUP_WHY.containsKey(group)) return "unmodeled:" + GROUP_WHY.get(group);
        int[] kind = GROUP_KINDS.get(group);
        boolean rep = kind == null;
        String broke = null;
        if (rep) {
            // The group's representative: every state the game has beside
            // it on each holding side, and the one candidate rule -- the
            // first of those left -- that answers as the game does for all.
            kind = new int[6];
            Arrays.fill(kind, -1);
            for (Direction d : held) {
                int f = d.getOpposite().ordinal();
                BlockPos at = BlockPos.ZERO.relative(d);
                int alive = mask;
                for (int j = 0; j < N && alive != 0; j++) {
                    int s = with(state, at, STATES.get(j), null, null);
                    if (s < 0) {
                        broke = why;
                        break;
                    }
                    alive &= s == 1 ? SIG[f][j] : ~SIG[f][j];
                }
                if (broke != null) break;
                if (alive == 0) {
                    broke = "its " + d + " support matches no candidate";
                    break;
                }
                kind[d.ordinal()] = Integer.numberOfTrailingZeros(alive);
            }
        } else {
            // Every other state of the group: one neighbor of each
            // signature on each holding side, against the group's rule.
            for (Direction d : held) {
                int f = d.getOpposite().ordinal();
                int bit = 1 << kind[d.ordinal()];
                BlockPos at = BlockPos.ZERO.relative(d);
                for (int j : SAMPLES[f]) {
                    int s = with(state, at, STATES.get(j), null, null);
                    if (s < 0) return "unmodeled:" + why;
                    if ((s == 1) != ((SIG[f][j] & bit) != 0))
                        return "unmodeled:its " + d + " support departs from its block's rule";
                }
            }
        }
        if (broke == null) {
            // Nothing beside it breaks it while a support holds it.
            Direction first = held.get(0);
            BlockPos firstAt = BlockPos.ZERO.relative(first);
            BlockState support = STATES.get(holder[first.ordinal()]);
            search:
            for (Direction e : dirs) {
                if (e == first) continue;
                BlockPos at = BlockPos.ZERO.relative(e);
                for (int j : rep ? ALL : SAMPLES[e.getOpposite().ordinal()]) {
                    int s = with(state, firstAt, support, at, STATES.get(j));
                    if (s < 0) {
                        broke = why;
                        break search;
                    }
                    if (s == 0) {
                        broke = "it breaks beside something to its " + e
                            + " while held from its " + first;
                        break search;
                    }
                }
            }
        }
        if (broke == null && held.size() > 1) {
            // Holding sides are an OR: two neighbors neither of which
            // holds it alone do not hold it together.
            search:
            for (int a = 0; a < held.size(); a++)
                for (int b = a + 1; b < held.size(); b++) {
                    Direction da = held.get(a), db = held.get(b);
                    int fa = da.getOpposite().ordinal(), fb = db.getOpposite().ordinal();
                    int ba = 1 << kind[da.ordinal()], bb = 1 << kind[db.ordinal()];
                    List<Integer> noA = new ArrayList<>(), noB = new ArrayList<>();
                    for (int j : SAMPLES[fa]) if ((SIG[fa][j] & ba) == 0) noA.add(j);
                    for (int j : SAMPLES[fb]) if ((SIG[fb][j] & bb) == 0) noB.add(j);
                    for (int x = 0; x < noA.size(); x++)
                        for (int y = 0; y < noB.size(); y++) {
                            if (!rep && x > 0 && y > 0) continue;
                            int s = with(state, BlockPos.ZERO.relative(da), STATES.get(noA.get(x)),
                                         BlockPos.ZERO.relative(db), STATES.get(noB.get(y)));
                            if (s < 0) {
                                broke = why;
                                break search;
                            }
                            if (s == 1) {
                                broke = "two neighbors hold it that neither holds it alone";
                                break search;
                            }
                        }
                }
        }
        if (broke != null) {
            if (rep) GROUP_WHY.put(group, broke);
            return "unmodeled:" + broke;
        }
        if (rep) GROUP_KINDS.put(group, kind);
        HELD_SIDE = held.get(0);
        HELD_BY = holder[HELD_SIDE.ordinal()];
        StringBuilder out = new StringBuilder();
        for (Direction d : held) {
            if (out.length() > 0) out.append(',');
            out.append(d).append('=').append(KIND_NAMES[kind[d.ordinal()]]);
        }
        return out.toString();
    }

    /** What a named exception's state does when its rule is asked through
     *  the cells: null where the game does as the why says, or what it did
     *  instead. */
    interface Behaves {
        String check(BlockState state) throws Exception;
    }

    /**
     * A survival rule a block keeps outside canSurvive, named. A footing is
     * canSurvive's rule; these states keep or lose their block by a rule
     * elsewhere (neighborChanged, updateShape), so their footing is
     * unmodeled, saying where. Each premise names a class, a method of it,
     * and the members that method must still call or read for the why to
     * hold; every run reads them out of the jar's bytecode. Where the rule
     * takes a world the cells can stand in for -- updateShape's
     * LevelReader -- every state it covers is also asked, and must do as
     * the why says; neighborChanged takes a Level, a class no proxy stands
     * in for, so a rule there rests on its premises alone. A premise that
     * no longer holds, a state that does otherwise, and an exception that
     * names no state each refuse the run.
     */
    record Outside(String why, Predicate<BlockState> covers, String[][] premises,
                   Behaves behaves) {}

    static final Outside[] OUTSIDE = {
        new Outside(
            "BaseRailBlock.neighborChanged also removes it without a rigid top on the"
                + " side it climbs to",
            state -> state.getBlock() instanceof BaseRailBlock rail
                && state.getValue(rail.getShapeProperty()).isSlope(),
            new String[][] {
                {"net/minecraft/world/level/block/BaseRailBlock", "neighborChanged",
                 "BaseRailBlock.shouldBeRemoved"},
                {"net/minecraft/world/level/block/BaseRailBlock", "shouldBeRemoved",
                 "BaseRailBlock.canSupportRigidBlock", "BlockPos.east", "BlockPos.west",
                 "BlockPos.north", "BlockPos.south"}},
            null),
        new Outside(
            "BellBlock.updateShape moves it to its other wall rather than breaking it",
            state -> state.getBlock() instanceof BellBlock
                && state.getValue(BellBlock.ATTACHMENT) == BellAttachType.DOUBLE_WALL,
            new String[][] {
                {"net/minecraft/world/level/block/BellBlock", "updateShape",
                 "BlockState.canSurvive", "BellAttachType.DOUBLE_WALL",
                 "BellAttachType.SINGLE_WALL", "BlockState.setValue"}},
            // Either wall gone and the other standing, the update from the
            // side it went from leaves a bell on one wall, the one that
            // stands, which keeps it.
            state -> {
                Direction facing = state.getValue(BellBlock.FACING);
                BlockState wall = Blocks.STONE.defaultBlockState();
                for (Direction gone : new Direction[] {facing, facing.getOpposite()}) {
                    BlockPos stays = BlockPos.ZERO.relative(gone.getOpposite());
                    BlockState after = update(state, stays, wall, gone,
                                              Blocks.AIR.defaultBlockState());
                    if (!after.is(Blocks.BELL)
                            || after.getValue(BellBlock.ATTACHMENT) != BellAttachType.SINGLE_WALL
                            || with(after, stays, wall, null, null) != 1)
                        return "losing its wall to its " + gone + " it became " + describe(after)
                            + ", not a bell on its one wall, to its " + gone.getOpposite();
                }
                return null;
            }),
        new Outside(
            "NetherPortalBlock.updateShape removes it without a complete frame",
            state -> state.getBlock() instanceof NetherPortalBlock,
            new String[][] {
                {"net/minecraft/world/level/block/NetherPortalBlock", "updateShape",
                 "PortalShape.findAnyShape", "PortalShape.isComplete", "Blocks.AIR"}},
            // It survives alone, and an update from any side in its plane
            // finds no frame round it and takes it away.
            state -> {
                if (with(state, null, null, null, null) != 1)
                    return "it does not survive alone, so its footing would be canSurvive's";
                Direction.Axis axis = state.getValue(NetherPortalBlock.AXIS);
                for (Direction from : Direction.values()) {
                    if (from.getAxis().isHorizontal() && from.getAxis() != axis) continue;
                    BlockState after = update(state, null, null, from,
                                              Blocks.AIR.defaultBlockState());
                    if (!after.isAir())
                        return "with no frame round it, an update from its " + from
                            + " left " + describe(after);
                }
                return null;
            }),
    };

    /** Whether a reshape allows what a shape update from a side made of a
     *  state. */
    interface Allows {
        boolean test(BlockState state, Direction from, BlockState after);
    }

    /**
     * A shape update a footing does not say, named. Every state given a
     * modeled footing is updated from each side in turn, with nothing round
     * it but the neighbor its footing was found on; canSurvive keeps it
     * there, so an update that turns it into another block is a rule of
     * updateShape's. A reshape names one, and footing()'s docstring names
     * each; any other refuses the run, and so does a reshape that meets no
     * state.
     */
    record Reshape(String what, Predicate<BlockState> covers, Allows allows) {}

    static final Reshape[] RESHAPES = {
        new Reshape("a lone half of a bed breaks",
            state -> state.getBlock() instanceof AbstractBedBlock,
            (state, from, after) -> after.isAir()
                && from == AbstractBedBlock.getConnectedDirection(state)),
        new Reshape("a door's lower half breaks with no upper half over it",
            state -> state.getBlock() instanceof DoorBlock
                && state.getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER,
            (state, from, after) -> after.isAir() && from == Direction.UP),
        new Reshape("a tall plant's lower half breaks with no upper half over it",
            state -> state.getBlock() instanceof DoublePlantBlock
                && state.getValue(DoublePlantBlock.HALF) == DoubleBlockHalf.LOWER,
            (state, from, after) -> after.isAir() && from == Direction.UP),
        new Reshape("an attached stem whose fruit is gone becomes a stem",
            state -> state.getBlock() instanceof AttachedStemBlock,
            (state, from, after) -> after.getBlock() instanceof StemBlock
                && from == state.getValue(AttachedStemBlock.FACING)),
    };

    /** How many updates each reshape allowed. */
    static final int[] RESHAPED = new int[RESHAPES.length];

    /**
     * A state its footing models, updated from each side in turn, the
     * cells holding it and the neighbor its footing was found on (none for
     * one that stands anywhere), and air on every other side: an update
     * that turns it into another block refuses the run unless a reshape
     * names it, as does one that reads the world or throws.
     */
    static void reshaped(BlockState state, Direction side, BlockState holder) throws Exception {
        BlockPos at = side == null ? null : BlockPos.ZERO.relative(side);
        for (Direction from : Direction.values()) {
            BlockState neighbor = from == side ? holder : Blocks.AIR.defaultBlockState();
            BlockState after = null;
            try {
                after = update(state, at, holder, from, neighbor);
            } catch (WorldRead read) {
                fail(TABLE, describe(state) + ": a shape update from its " + from + " reads "
                     + read.getMessage() + ", so whether it keeps its block is not known");
            } catch (RuntimeException | StackOverflowError thrown) {
                fail(TABLE, describe(state) + ": a shape update from its " + from
                     + " throws " + thrown);
            }
            if (after.getBlock() == state.getBlock()) continue;
            int r = 0;
            while (r < RESHAPES.length && !(RESHAPES[r].covers().test(state)
                                           && RESHAPES[r].allows().test(state, from, after)))
                r++;
            if (r == RESHAPES.length)
                fail(TABLE, describe(state) + " stands by canSurvive "
                     + (side == null ? "alone" : "on " + describe(holder) + " to its " + side)
                     + ", and a shape update from its " + from + " turns it into "
                     + describe(after) + ", which no footing here says: name it among the"
                     + " reshapes and in footing()'s docstring, or cover it with an exception");
            RESHAPED[r]++;
        }
    }

    /** A member by its owner's simple name: BlockPos.east. */
    static String member(ClassEntry owner, String name) {
        String internal = owner.asInternalName();
        return internal.substring(internal.lastIndexOf('/') + 1) + "." + name;
    }

    /** Refuse a run in which a named exception's premise no longer holds:
     *  each method it names must still call or read every member it says. */
    static void premises(String table, ZipFile jar) throws Exception {
        for (Outside outside : OUTSIDE)
            for (String[] premise : outside.premises()) {
                String where = premise[0].substring(premise[0].lastIndexOf('/') + 1)
                    + "." + premise[1];
                ZipEntry entry = jar.getEntry(premise[0] + ".class");
                if (entry == null)
                    fail(table, "the jar has no " + premise[0] + ", on which '"
                         + outside.why() + "' rests");
                ClassModel model;
                try (InputStream in = jar.getInputStream(entry)) {
                    model = ClassFile.of().parse(in.readAllBytes());
                }
                Set<String> used = new HashSet<>();
                boolean found = false;
                for (MethodModel method : model.methods()) {
                    if (!method.methodName().stringValue().equals(premise[1])
                            || method.code().isEmpty())
                        continue;
                    found = true;
                    for (CodeElement element : method.code().get()) {
                        if (element instanceof InvokeInstruction call)
                            used.add(member(call.owner(), call.name().stringValue()));
                        else if (element instanceof FieldInstruction read)
                            used.add(member(read.owner(), read.name().stringValue()));
                    }
                }
                if (!found)
                    fail(table, "the jar has no " + where + ", on which '" + outside.why()
                         + "' rests");
                for (int u = 2; u < premise.length; u++)
                    if (!used.contains(premise[u]))
                        fail(table, where + " no longer uses " + premise[u] + ", on which '"
                             + outside.why() + "' rests");
            }
    }

    /** The blocks a block's own classes name: a Blocks field any of them
     *  reads, up to and not including Block. */
    static Set<Block> blocksNamed(Block block, Map<String, Set<String>> blockRefs)
            throws Exception {
        Set<Block> named = new HashSet<>();
        for (Class<?> type = block.getClass(); type != Block.class; type = type.getSuperclass())
            for (String field : blockRefs.getOrDefault(type.getName().replace('.', '/'), Set.of()))
                if (Blocks.class.getField(field).get(null) instanceof Block found)
                    named.add(found);
        return named;
    }

    /** Where the game may declare its block entity types, newest first. */
    static final String[] TYPE_HOLDERS = {
        "net.minecraft.world.level.block.entity.BlockEntityTypes",
        "net.minecraft.world.level.block.entity.BlockEntityType"};

    /**
     * The class a block entity type makes: the type argument of the public
     * static field the game declares it in -- BlockEntityType of
     * VaultBlockEntity for VAULT -- or null where no field names one.
     */
    static Class<?> madeBy(BlockEntityType<?> type) throws Exception {
        for (String holder : TYPE_HOLDERS) {
            Class<?> declaring;
            try {
                declaring = Class.forName(holder);
            } catch (ClassNotFoundException missing) {
                continue;
            }
            for (Field field : declaring.getFields())
                if (Modifier.isStatic(field.getModifiers()) && field.get(null) == type
                        && field.getGenericType() instanceof ParameterizedType generic
                        && generic.getActualTypeArguments()[0] instanceof Class<?> made)
                    return made;
        }
        return null;
    }

    /** The block tags a block's own classes read: a BlockTags field any of
     *  them names, and a tag any of them holds in a field of its own. */
    static Set<String> tagsRead(Block block, Map<String, Set<String>> tagRefs) throws Exception {
        Set<String> read = new TreeSet<>();
        for (Class<?> type = block.getClass(); type != Block.class; type = type.getSuperclass()) {
            for (String field : tagRefs.getOrDefault(type.getName().replace('.', '/'), Set.of())) {
                Object value = BlockTags.class.getField(field).get(null);
                read.add(((TagKey<?>) value).location().toString());
            }
            for (Field field : type.getDeclaredFields()) {
                if (Modifier.isStatic(field.getModifiers()) || field.getType() != TagKey.class)
                    continue;
                field.setAccessible(true);
                Object value = field.get(block);
                if (value != null) read.add(((TagKey<?>) value).location().toString());
            }
        }
        return read;
    }

    /** The innermost cause of a throw, in one line. */
    static String rootCause(Throwable thrown) {
        Throwable root = thrown;
        while (root.getCause() != null && root.getCause() != root) root = root.getCause();
        String message = root.getMessage() == null ? "" : ": " + root.getMessage();
        return (root.getClass().getSimpleName() + message).replaceAll("[\\\\s]+", " ");
    }

    /**
     * How each state takes part in a machine -- its signals, how wire joins
     * it, how a piston treats it, what it stands on -- and per block what
     * it holds, the instrument it sounds and its classes, and which of the
     * game's classes read a signal. Every proof runs before this returns.
     */
    static void machines(String table, List<BlockState> states, String mechPath,
                         String footPath, String blockPath, String globalPath,
                         String analogPath, String jarPath, String[] footingTags)
            throws Throwable {
        TABLE = table;
        int n = states.size();
        String[] names = new String[n], props = new String[n];
        for (int i = 0; i < n; i++) {
            BlockState state = states.get(i);
            names[i] = BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
            props[i] = state.getValues().map(Object::toString).sorted()
                .collect(Collectors.joining(","));
        }
        Field shouldSignal = RedstoneWireBlock.class.getDeclaredField("shouldSignal");
        shouldSignal.setAccessible(true);
        Method isSticky = PistonStructureResolver.class.getDeclaredMethod(
            "isSticky", BlockState.class);
        isSticky.setAccessible(true);
        Method sticks = PistonStructureResolver.class.getDeclaredMethod(
            "canStickToEachOther", BlockState.class, BlockState.class);
        sticks.setAccessible(true);
        Method dustOn = RedstoneWireBlock.class.getDeclaredMethod(
            "canSurviveOn", BlockGetter.class, BlockPos.class, BlockState.class);
        dustOn.setAccessible(true);

        // A getter every method of which reads the world: a signal that
        // reads its surroundings says so, rather than reading air.
        SignalGetter trip = (SignalGetter) Proxy.newProxyInstance(
            SignalGetter.class.getClassLoader(), new Class<?>[] {SignalGetter.class},
            (proxy, method, args) -> {
                if (method.getDeclaringClass() == Object.class)
                    return own(proxy, method, args, "TRIP");
                throw new WorldRead(method.getName());
            });
        guard(shouldSignal, table, "before the state loop");
        Direction[] sides = {Direction.NORTH, Direction.SOUTH, Direction.WEST, Direction.EAST, null};
        boolean[] sticky = new boolean[n];
        PrintStream mech = new PrintStream(mechPath, "UTF-8");
        for (int i = 0; i < n; i++) {
            BlockState state = states.get(i);
            Block block = state.getBlock();
            String what = names[i] + "[" + props[i] + "]";
            StringBuilder line = new StringBuilder(
                names[i] + "\\t" + props[i] + "\\t" + (state.isSignalSource() ? 1 : 0));
            for (int strong = 0; strong < 2; strong++)
                for (Direction face : Direction.values()) {
                    int value;
                    try {
                        value = strong == 0 ? state.getSignal(trip, BlockPos.ZERO, face)
                                            : state.getDirectSignal(trip, BlockPos.ZERO, face);
                        if (value < 0 || value > 15)
                            fail(table, what + " gives a signal of " + value + " toward " + face);
                    } catch (WorldRead read) {
                        value = -1;
                        guard(shouldSignal, table, "after " + what + " read the world");
                    } catch (RuntimeException thrown) {
                        fail(table, what + (strong == 0 ? " getSignal " : " getDirectSignal ")
                             + face + " threw " + thrown);
                        throw thrown;
                    }
                    line.append("\\t").append(value);
                }
            // Whether dust beside it joins it, which no state may answer
            // by reading the world.
            for (Direction side : sides) {
                boolean joins;
                try {
                    joins = state.shouldRedstoneWireConnectTo(trip, BlockPos.ZERO, side);
                } catch (WorldRead read) {
                    fail(table, what + " reads the world (" + read.getMessage()
                         + ") to say whether wire joins it toward " + side);
                    throw read;
                }
                line.append("\\t").append(joins ? 1 : 0);
            }
            sticky[i] = (Boolean) call(isSticky, null, state);
            int dust = ((Boolean) call(dustOn, Blocks.REDSTONE_WIRE, EmptyBlockGetter.INSTANCE,
                                       BlockPos.ZERO, state) ? 1 : 0)
                | (block instanceof TrapDoorBlock ? 2 : 0);
            line.append("\\t").append(state.hasAnalogOutputSignal() ? 1 : 0)
                .append("\\t").append(state.getPistonPushReaction().name())
                .append("\\t").append(state.hasBlockEntity() ? 1 : 0)
                .append("\\t").append(state.getDestroySpeed(EmptyBlockGetter.INSTANCE,
                                                            BlockPos.ZERO) == -1.0f ? 1 : 0)
                .append("\\t").append(sticky[i] ? 1 : 0)
                .append("\\t").append(state.isRandomlyTicking() ? 1 : 0)
                .append("\\t").append(state.ignitedByLava() ? 1 : 0)
                .append("\\t").append(Float.toString(block.getFriction()))
                .append("\\t").append(dust);
            mech.println(line);
        }
        mech.close();
        guard(shouldSignal, table, "after the state loop");

        // What a comparator reads of each state a comparator reads at all,
        // where the state alone says: getAnalogOutputSignal asked with no
        // Level. Level is a class, so no proxy can stand in for it as one
        // does for a SignalGetter; a read of the world dereferences the
        // null and throws a NullPointerException, which is recorded as
        // WORLD, and any other throw refuses the run. It is asked toward
        // every side, and the answers must agree.
        PrintStream analog = new PrintStream(analogPath, "UTF-8");
        for (int i = 0; i < n; i++) {
            BlockState state = states.get(i);
            String what = names[i] + "[" + props[i] + "]";
            String value = "none";
            if (state.hasAnalogOutputSignal()) {
                value = null;
                for (Direction side : Direction.values()) {
                    String found;
                    try {
                        int signal = state.getAnalogOutputSignal(null, BlockPos.ZERO, side);
                        if (signal < 0 || signal > 15)
                            fail(table, what + " gives an analog signal of " + signal
                                 + " toward " + side);
                        found = Integer.toString(signal);
                    } catch (NullPointerException read) {
                        // The read of the world is the null level's, and
                        // the message says so (the JVM runs with
                        // -XX:-OmitStackTraceInFastThrow, so every one
                        // carries its message); any other null refuses.
                        String message = read.getMessage();
                        if (message == null || !message.contains("\\"level\\""))
                            fail(table, what + " getAnalogOutputSignal toward " + side
                                 + " threw a NullPointerException that names no level: "
                                 + message);
                        found = "-1";
                    } catch (RuntimeException thrown) {
                        fail(table, what + " getAnalogOutputSignal toward " + side
                             + " threw " + thrown);
                        throw thrown;
                    }
                    if (value == null) value = found;
                    else if (!value.equals(found))
                        fail(table, what + " gives an analog signal with no level of "
                             + value + " one way and " + found + " another");
                }
            }
            analog.println(names[i] + "\\t" + props[i] + "\\t" + value);
        }
        analog.close();

        // Two cells stick when either is sticky, and not when both are and
        // they are different blocks -- or the model is wrong, and nothing
        // is written. Every sticky state against every state, both ways.
        for (int i = 0; i < n; i++) {
            if (!sticky[i]) continue;
            for (int j = 0; j < n; j++)
                for (int way = 0; way < 2; way++) {
                    int a = way == 0 ? i : j, b = way == 0 ? j : i;
                    boolean model = (sticky[a] || sticky[b]) && !(sticky[a] && sticky[b]
                        && states.get(a).getBlock() != states.get(b).getBlock());
                    boolean game = (Boolean) call(sticks, null, states.get(a), states.get(b));
                    if (model != game)
                        fail(table, "the stickiness model says " + model
                             + " and canStickToEachOther says " + game + " for "
                             + describe(states.get(a)) + " against " + describe(states.get(b)));
                }
        }

        // Which of the game's classes read a signal, and which block tags
        // and blocks each names, out of the jar's own bytecode. A reader
        // calls one of SignalGetter's propagation methods on a getter --
        // a Level among them -- and never merely a block state's own
        // getSignal, which is the emitter's answer: an observer, a sculk
        // sensor or a trapped chest asks it of itself. The propagation
        // methods are the default methods SignalGetter declares, read off
        // the class, so that one an update adds is read with the rest.
        TreeSet<String> signalMethods = new TreeSet<>();
        for (Method method : SignalGetter.class.getDeclaredMethods())
            if (!Modifier.isStatic(method.getModifiers()) && !method.isSynthetic()
                    && method.isDefault())
                signalMethods.add(method.getName());
        if (signalMethods.isEmpty())
            fail(table, "SignalGetter declares no default method, so nothing reads a signal");
        ClassLoader loader = Block.class.getClassLoader();
        Map<String, Boolean> signalOwner = new HashMap<>();
        TreeSet<String> readers = new TreeSet<>();
        Map<String, Set<String>> tagRefs = new HashMap<>();
        Map<String, Set<String>> blockRefs = new HashMap<>();
        int scanned = 0;
        try (ZipFile jar = new ZipFile(jarPath)) {
            Enumeration<? extends ZipEntry> entries = jar.entries();
            while (entries.hasMoreElements()) {
                ZipEntry entry = entries.nextElement();
                String path = entry.getName();
                if (!path.endsWith(".class") || path.startsWith("META-INF/")) continue;
                byte[] bytes;
                try (InputStream in = jar.getInputStream(entry)) {
                    bytes = in.readAllBytes();
                }
                ClassModel model = ClassFile.of().parse(bytes);
                scanned++;
                String self = model.thisClass().asInternalName();
                for (PoolEntry pooled : model.constantPool()) {
                    if (!(pooled instanceof MemberRefEntry ref)) continue;
                    String owner = ref.owner().asInternalName();
                    String member = ref.name().stringValue();
                    if (ref instanceof FieldRefEntry) {
                        if (owner.equals("net/minecraft/tags/BlockTags"))
                            tagRefs.computeIfAbsent(self, k -> new TreeSet<>()).add(member);
                        else if (owner.equals("net/minecraft/world/level/block/Blocks"))
                            blockRefs.computeIfAbsent(self, k -> new TreeSet<>()).add(member);
                    } else if (signalMethods.contains(member) && !owner.startsWith("[")) {
                        Boolean reads = signalOwner.get(owner);
                        if (reads == null) {
                            Class<?> type = null;
                            try {
                                type = Class.forName(owner.replace('/', '.'), false, loader);
                            } catch (ClassNotFoundException | LinkageError missing) {
                                fail(table, "cannot resolve " + owner + ", which " + self
                                     + " calls " + member + " on: " + missing);
                            }
                            reads = SignalGetter.class.isAssignableFrom(type);
                            signalOwner.put(owner, reads);
                        }
                        if (reads) readers.add(self.replace('/', '.'));
                    }
                }
            }
            premises(table, jar);
        }
        if (scanned == 0) fail(table, "the jar " + jarPath + " holds no classes");
        PrintStream globals = new PrintStream(globalPath, "UTF-8");
        globals.println("scanned\\t" + scanned);
        for (String method : signalMethods) globals.println("method\\t" + method);
        globals.println("wire\\t" + Arrays.stream(sides)
            .map(side -> side == null ? "none" : side.getSerializedName())
            .collect(Collectors.joining(",")));
        for (String reader : readers) globals.println("reader\\t" + reader);
        globals.println("constant\\tMAX_PUSH_DEPTH\\t"
            + PistonStructureResolver.class.getField("MAX_PUSH_DEPTH").getInt(null));
        globals.println("constant\\tSIGNAL_MAX\\t"
            + Redstone.class.getField("SIGNAL_MAX").getInt(null));
        for (PushReaction reaction : PushReaction.values())
            globals.println("push\\t" + reaction.name());
        globals.close();

        // Per block: what it holds, the instrument it sounds, its classes.
        PrintStream blocks = new PrintStream(blockPath, "UTF-8");
        for (Block block : BuiltInRegistries.BLOCK) {
            String name = BuiltInRegistries.BLOCK.getKey(block).toString();
            List<BlockState> own = block.getStateDefinition().getPossibleStates();
            int with = 0;
            for (BlockState state : own) if (state.hasBlockEntity()) with++;
            if (with != 0 && with != own.size())
                fail(table, name + ": " + with + " of its " + own.size()
                     + " states have a block entity");
            if (with != 0) {
                String held = null;
                String reason = "";
                for (BlockState state : own) {
                    BlockEntity entity = null;
                    Throwable thrown = null;
                    try {
                        entity = ((EntityBlock) block).newBlockEntity(BlockPos.ZERO, state);
                    } catch (Throwable error) {
                        thrown = error;
                    }
                    String found;
                    if (entity != null) {
                        BlockEntityType<?> type = entity.getType();
                        if (!type.isValid(state))
                            fail(table, describe(state) + ": its block entity's type does not take it");
                        // The class its type is declared to make must be
                        // the one made, since a block whose entity cannot
                        // be made is judged by that class alone.
                        Class<?> made = madeBy(type);
                        if (made != entity.getClass())
                            fail(table, describe(state) + ": its block entity type is declared to"
                                 + " make " + (made == null ? "no class a field names" : made.getName())
                                 + ", and newBlockEntity made a " + entity.getClass().getName());
                        found = BuiltInRegistries.BLOCK_ENTITY_TYPE.getKey(type) + "\\t"
                            + (entity instanceof Container container
                               ? container.getContainerSize() : -1);
                    } else {
                        // Made some other way: the one type that takes the
                        // state, and the class that type makes, which says
                        // whether it is a Container at all -- but only one
                        // made says how many slots it has, so a Container's
                        // are unknown, and why.
                        List<BlockEntityType<?>> valid = new ArrayList<>();
                        for (BlockEntityType<?> type : BuiltInRegistries.BLOCK_ENTITY_TYPE)
                            if (type.isValid(state)) valid.add(type);
                        if (valid.size() != 1)
                            fail(table, describe(state) + ": newBlockEntity gave "
                                 + (thrown == null ? "nothing" : rootCause(thrown)) + ", and "
                                 + valid.size() + " block entity types take it: "
                                 + valid.stream().map(BuiltInRegistries.BLOCK_ENTITY_TYPE::getKey)
                                     .map(String::valueOf).collect(Collectors.joining(", ")));
                        BlockEntityType<?> type = valid.get(0);
                        String key = String.valueOf(BuiltInRegistries.BLOCK_ENTITY_TYPE.getKey(type));
                        Class<?> made = madeBy(type);
                        String cause = thrown == null ? "newBlockEntity makes none"
                            : "newBlockEntity needs more than a bare bootstrap ("
                              + rootCause(thrown) + ")";
                        if (made == null) {
                            found = key + "\\t?";
                            if (reason.isEmpty())
                                reason = cause + ", and no field names the class its type makes";
                        } else if (Container.class.isAssignableFrom(made)) {
                            found = key + "\\t?";
                            if (reason.isEmpty())
                                reason = cause + ", and its " + made.getSimpleName()
                                    + " is a Container, whose slots only a made one says";
                        } else {
                            found = key + "\\t-1";
                        }
                    }
                    if (held == null) held = found;
                    else if (!held.equals(found))
                        fail(table, name + ": its states hold different block entities: "
                             + held + " and " + found);
                }
                blocks.println("entity\\t" + name + "\\t" + held + "\\t" + reason);
            }
            NoteBlockInstrument instrument = null;
            for (BlockState state : own) {
                NoteBlockInstrument found = state.instrument();
                if (instrument == null) instrument = found;
                else if (instrument != found)
                    fail(table, name + ": its states sound " + instrument + " and " + found);
            }
            blocks.println("instrument\\t" + name + "\\t" + instrument.getSerializedName()
                           + "\\t" + (instrument.worksAboveNoteBlock() ? 1 : 0));
            StringBuilder chain = new StringBuilder();
            for (Class<?> type = block.getClass(); type != Block.class; type = type.getSuperclass()) {
                if (chain.length() > 0) chain.append(' ');
                chain.append(type.getName());
            }
            blocks.println("class\\t" + name + "\\t" + chain);
        }
        blocks.close();

        // Footing: a few cells behind a LevelReader; each state's support
        // signature by the face it shows a neighbor; then every state.
        CELLS = new Cells();
        LEVEL = (LevelReader) Proxy.newProxyInstance(
            LevelReader.class.getClassLoader(), new Class<?>[] {LevelReader.class}, CELLS);
        STATES = states;
        N = n;
        ALL = new int[n];
        for (int j = 0; j < n; j++) ALL[j] = j;
        // The candidate rules, in the order a tie is broken by: the face
        // tests, then each vendored footing tag.
        String[] shapes = {"full", "center", "center_stable", "rigid", "rigid_or_center",
                           "solid", "any", "dust"};
        int tags = footingTags.length;
        KIND_NAMES = new String[shapes.length + tags];
        List<TagKey<Block>> tagKeys = new ArrayList<>();
        for (int t = 0; t < shapes.length; t++) KIND_NAMES[t] = shapes[t];
        for (int t = 0; t < tags; t++) {
            Identifier id = Identifier.parse(footingTags[t]);
            tagKeys.add(TagKey.create(Registries.BLOCK, id));
            KIND_NAMES[shapes.length + t] = "#" + id.getPath();
        }
        // Two more bits tell neighbors apart that no rule does, so that one
        // of each signature meets water and lava too.
        int water = 1 << (shapes.length + tags), lava = water << 1;
        SIG = new int[6][n];
        for (int j = 0; j < n; j++) {
            BlockState next = states.get(j);
            CELLS.clear();
            CELLS.put(BlockPos.ZERO, next);
            for (Direction face : Direction.values()) {
                int bits = 0;
                try {
                    boolean full = next.isFaceSturdy(LEVEL, BlockPos.ZERO, face, SupportType.FULL);
                    boolean center = next.isFaceSturdy(LEVEL, BlockPos.ZERO, face, SupportType.CENTER);
                    boolean stable = Block.canSupportCenter(LEVEL, BlockPos.ZERO, face);
                    boolean rigid = next.isFaceSturdy(LEVEL, BlockPos.ZERO, face, SupportType.RIGID);
                    boolean dust = face == Direction.UP
                        && (Boolean) call(dustOn, Blocks.REDSTONE_WIRE, LEVEL, BlockPos.ZERO, next);
                    bits = (full ? 1 : 0) | (center ? 2 : 0) | (stable ? 4 : 0) | (rigid ? 8 : 0)
                        | (rigid || stable ? 16 : 0) | (next.isSolid() ? 32 : 0)
                        | (next.isAir() ? 0 : 64) | (dust ? 128 : 0);
                } catch (WorldRead read) {
                    fail(table, "a support test of " + describe(next) + " reads the world: "
                         + read.getMessage());
                }
                for (int t = 0; t < tags; t++)
                    if (next.is(tagKeys.get(t))) bits |= 1 << (shapes.length + t);
                if (next.getFluidState().is(FluidTags.WATER)) bits |= water;
                if (next.getFluidState().is(FluidTags.LAVA)) bits |= lava;
                SIG[face.ordinal()][j] = bits;
            }
        }
        SAMPLES = new int[6][];
        for (int f = 0; f < 6; f++) {
            Map<Integer, Integer> first = new LinkedHashMap<>();
            for (int j = 0; j < n; j++) first.putIfAbsent(SIG[f][j], j);
            SAMPLES[f] = first.values().stream().mapToInt(Integer::intValue).toArray();
        }
        STONE = states.indexOf(Blocks.STONE.defaultBlockState());
        // Each block's candidates -- every face test, and the vendored
        // footing tags its own classes read -- and its own neighbors
        // besides one of each signature (EXTRA): its states, and the
        // states of the blocks its classes name or read in a tag.
        Map<Block, List<Integer>> own = new HashMap<>();
        for (int j = 0; j < n; j++)
            own.computeIfAbsent(states.get(j).getBlock(), k -> new ArrayList<>()).add(j);
        Map<Block, Integer> masks = new HashMap<>();
        for (Block block : BuiltInRegistries.BLOCK) {
            int mask = (1 << shapes.length) - 1;
            Set<String> read = tagsRead(block, tagRefs);
            for (int t = 0; t < tags; t++)
                if (read.contains(footingTags[t])) mask |= 1 << (shapes.length + t);
            masks.put(block, mask);
            TreeSet<Integer> extra = new TreeSet<>(own.get(block));
            for (Block named : blocksNamed(block, blockRefs))
                extra.addAll(own.getOrDefault(named, List.of()));
            for (String tag : read) {
                HolderSet.Named<Block> members = BuiltInRegistries.BLOCK.get(
                    TagKey.create(Registries.BLOCK, Identifier.parse(tag))).orElse(null);
                if (members != null)
                    for (Holder<Block> member : members)
                        extra.addAll(own.getOrDefault(member.value(), List.of()));
            }
            EXTRA.put(block, extra.stream().mapToInt(Integer::intValue).toArray());
        }
        // Shape updates are asked behind a LevelReader of their own over
        // the same cells, with ticks scheduled into nothing.
        UPDATING = (LevelReader) Proxy.newProxyInstance(
            LevelReader.class.getClassLoader(), new Class<?>[] {LevelReader.class},
            new Updates(CELLS, RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)));
        TICK_ACCESS = (LevelTickAccess<?>) Proxy.newProxyInstance(
            LevelTickAccess.class.getClassLoader(), new Class<?>[] {LevelTickAccess.class},
            ShapeProbe::ticks);
        TICKS = (ScheduledTickAccess) Proxy.newProxyInstance(
            ScheduledTickAccess.class.getClassLoader(), new Class<?>[] {ScheduledTickAccess.class},
            ShapeProbe::ticks);
        // A state a named exception covers is unmodeled by it, saying
        // where its rule is, and does as it says; every other is
        // footingOf's, and a modeled one is held to its shape updates.
        int[] covered = new int[OUTSIDE.length];
        PrintStream foot = new PrintStream(footPath, "UTF-8");
        for (int i = 0; i < n; i++) {
            BlockState state = states.get(i);
            int alone = with(state, null, null, null, null);
            String found = null;
            for (int o = 0; o < OUTSIDE.length; o++)
                if (OUTSIDE[o].covers().test(state)) {
                    if (found != null)
                        fail(table, describe(state) + " is named by two exceptions");
                    found = "unmodeled:" + OUTSIDE[o].why();
                    covered[o]++;
                    if (OUTSIDE[o].behaves() == null) continue;
                    String wrong;
                    try {
                        wrong = OUTSIDE[o].behaves().check(state);
                    } catch (RuntimeException | StackOverflowError thrown) {
                        wrong = "asking it threw " + thrown;
                    }
                    if (wrong != null)
                        fail(table, describe(state) + ": " + wrong + ", on which '"
                             + OUTSIDE[o].why() + "' rests");
                }
            if (found == null) {
                found = footingOf(i, names[i], masks.get(state.getBlock()));
                if (!found.startsWith("unmodeled:"))
                    reshaped(state, HELD_SIDE, HELD_SIDE == null ? null : states.get(HELD_BY));
            }
            foot.println(names[i] + "\\t" + props[i] + "\\t" + alone + "\\t" + found);
        }
        foot.close();
        for (int o = 0; o < OUTSIDE.length; o++)
            if (covered[o] == 0)
                fail(table, "the named exception '" + OUTSIDE[o].why() + "' names no state");
        for (int r = 0; r < RESHAPES.length; r++)
            if (RESHAPED[r] == 0)
                fail(table, "the reshape '" + RESHAPES[r].what() + "' meets no state");
    }

    /**
     * args: the state table to write, the tag table to write, the villager
     * table to write, the mechanics, footing, per-block, global and analog
     * tables to write, the game's jar, the footing tags (comma-separated),
     * then the tags to list.
     */
    public static void main(String[] args) throws Throwable {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        List<BlockState> states = new ArrayList<>();
        List<StringBuilder> lines = new ArrayList<>();
        // One of each distinct face shape on each axis, and its mask.
        List<Map<String, VoxelShape>> faceShapes = new ArrayList<>();
        List<Map<String, long[]>> faceMasks = new ArrayList<>();
        for (int axis = 0; axis < 3; axis++) {
            faceShapes.add(new LinkedHashMap<>());
            faceMasks.add(new LinkedHashMap<>());
        }
        // How water moves through each state, written after the spawn
        // facts; and one state of each distinct collision shape, with the
        // six faces water's wall test sees of it.
        List<StringBuilder> flows = new ArrayList<>();
        Map<String, BlockState> collisionStates = new LinkedHashMap<>();
        Map<String, long[][]> collisionMasks = new LinkedHashMap<>();
        for (Block block : BuiltInRegistries.BLOCK) {
            String name = BuiltInRegistries.BLOCK.getKey(block).toString();
            for (BlockState state : block.getStateDefinition().getPossibleStates()) {
                String props = state.getValues().map(Object::toString).sorted()
                    .collect(Collectors.joining(","));
                VoxelShape shape = state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
                boolean empty = shape.isEmpty();
                long top = empty ? -1 : Math.round(shape.max(Direction.Axis.Y) * 16);
                boolean body = !empty && Shapes.joinIsNotEmpty(shape, BODY, BooleanOp.AND);
                boolean rigid = state.isFaceSturdy(
                    EmptyBlockGetter.INSTANCE, BlockPos.ZERO, Direction.UP, SupportType.RIGID);
                // One bit per face, in Direction order: down, up, north,
                // south, west, east.
                int sturdy = 0, center = 0;
                for (Direction face : Direction.values()) {
                    if (state.isFaceSturdy(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, face, SupportType.FULL))
                        sturdy |= 1 << face.ordinal();
                    if (state.isFaceSturdy(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, face, SupportType.CENTER))
                        center |= 1 << face.ordinal();
                }
                boolean solid = state.isSolid();
                boolean conductor = state.isRedstoneConductor(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
                int emission = state.getLightEmission();
                int dampening = state.getLightDampening();
                boolean falls = block instanceof Fallable;
                boolean fluid = !state.getFluidState().isEmpty();
                StringBuilder line = new StringBuilder(
                    name + "\\t" + props + "\\t" + top + "\\t" + (body ? 1 : 0)
                    + "\\t" + (rigid ? 1 : 0) + "\\t" + sturdy + "\\t" + center
                    + "\\t" + (solid ? 1 : 0) + "\\t" + (conductor ? 1 : 0)
                    + "\\t" + emission + "\\t" + dampening
                    + "\\t" + (falls ? 1 : 0) + "\\t" + (fluid ? 1 : 0));
                // The face each side shows light: empty unless the block
                // occludes by its shape (a slab, a stair, a snow layer).
                for (Direction face : Direction.values()) {
                    VoxelShape occludes = LightEngine.getOcclusionShape(state, face);
                    long[] bits = mask(occludes, face.getAxis(), args[0],
                                       name + "[" + props + "] " + face);
                    line.append("\\t").append(hex(bits));
                    int axis = face.getAxis().ordinal();
                    String key = occludes.toAabbs().toString();
                    if (faceShapes.get(axis).putIfAbsent(key, occludes) == null)
                        faceMasks.get(axis).put(key, bits);
                }
                // A container (LiquidBlockContainer) takes what its
                // canPlaceLiquid accepts, with nothing around it. Flowing
                // water it must never take: the flow model holds that a
                // flow waterlogs nothing, and a container that took one
                // would make it wrong, so nothing is written.
                boolean container = block instanceof LiquidBlockContainer;
                // Since 26.4 a flow is a state of water's one fluid (source
                // false, a level), not a fluid of its own, so every such
                // state is asked.
                boolean takesSource = container
                    && ((LiquidBlockContainer) block).canPlaceLiquid(
                        null, EmptyBlockGetter.INSTANCE, BlockPos.ZERO, state,
                        Fluids.WATER.getSource());
                if (container)
                    for (FluidState flowing : Fluids.WATER.getStateDefinition().getPossibleStates())
                        if (!flowing.isSource() && ((LiquidBlockContainer) block).canPlaceLiquid(
                                null, EmptyBlockGetter.INSTANCE, BlockPos.ZERO, state, flowing))
                            fail(args[0], name + "[" + props + "] takes flowing water ("
                                 + flowing + "), and the flow model holds that flowing"
                                 + " water waterlogs nothing");
                StringBuilder flow = new StringBuilder(
                    "\\t" + (container ? 1 : 0) + "\\t" + (takesSource ? 1 : 0));
                long[][] walls = new long[6][];
                for (Direction face : Direction.values()) {
                    walls[face.ordinal()] = mask(wallFace(shape, face), face.getAxis(),
                                                 args[0], name + "[" + props
                                                 + "] collision " + face, true);
                    flow.append("\\t").append(hex(walls[face.ordinal()]));
                }
                // canPassThroughWall asks Shapes.block() and Shapes.empty()
                // by identity, so a shape is told apart by those as well as
                // by its boxes; and mergedFaceOccludes slices the shape's
                // own grid, which two shapes with the same boxes need not
                // share (an offset dripstone keeps a layer outside its
                // cell), so by its grid on each axis too.
                String key = (shape == Shapes.block() ? "block " : "")
                    + (shape == Shapes.empty() ? "empty " : "") + shape.toAabbs()
                    + " x" + shape.getCoords(Direction.Axis.X)
                    + " y" + shape.getCoords(Direction.Axis.Y)
                    + " z" + shape.getCoords(Direction.Axis.Z);
                if (collisionStates.putIfAbsent(key, state) == null)
                    collisionMasks.put(key, walls);
                states.add(state);
                lines.add(line);
                flows.add(flow);
            }
        }

        // Water passes between two cells exactly when the faces their
        // collision shapes show each other leave a gap -- or the model is
        // wrong, and nothing is written. The game's own canPassThroughWall
        // is asked of every ordered pair of distinct collision shapes, each
        // way along every axis, so the masks answer as the game does for
        // every pair of states there is.
        Method passes = FlowingFluid.class.getDeclaredMethod(
            "canPassThroughWall", Direction.class, BlockGetter.class, BlockPos.class,
            BlockState.class, BlockPos.class, BlockState.class);
        passes.setAccessible(true);
        List<String> shapeKeys = new ArrayList<>(collisionStates.keySet());
        for (Direction face : Direction.values()) {
            int back = face.getOpposite().ordinal();
            for (String from : shapeKeys) {
                for (String to : shapeKeys) {
                    boolean game = (Boolean) passes.invoke(
                        null, face, EmptyBlockGetter.INSTANCE, BlockPos.ZERO,
                        collisionStates.get(from), BlockPos.ZERO, collisionStates.get(to));
                    boolean model = !covers(collisionMasks.get(from)[face.ordinal()],
                                            collisionMasks.get(to)[back]);
                    if (game != model)
                        fail(args[0], face + ": the collision masks say " + model
                             + " and canPassThroughWall says " + game + " from "
                             + collisionStates.get(from) + " " + from + " to "
                             + collisionStates.get(to) + " " + to);
                }
            }
        }

        // Two neighbors close their shared face exactly when the union of
        // their face masks is the whole face -- or the model is wrong, and
        // nothing is written. Every pair of distinct shapes is asked, so the
        // masks answer as the game does for every pair of states there is.
        for (int axis = 0; axis < 3; axis++) {
            List<String> keys = new ArrayList<>(faceShapes.get(axis).keySet());
            for (int i = 0; i < keys.size(); i++) {
                for (int j = i; j < keys.size(); j++) {
                    boolean game = Shapes.faceShapeOccludes(
                        faceShapes.get(axis).get(keys.get(i)),
                        faceShapes.get(axis).get(keys.get(j)));
                    boolean model = covers(faceMasks.get(axis).get(keys.get(i)),
                                           faceMasks.get(axis).get(keys.get(j)));
                    if (game != model)
                        fail(args[0], "axis " + axis + ": the masks say " + model
                             + " and faceShapeOccludes says " + game + " for "
                             + keys.get(i) + " against " + keys.get(j));
                }
            }
        }

        // The spawn rules read block tags (prevent_mob_spawning_inside,
        // fire), which a bare Bootstrap binds empty. Bind the game's own,
        // out of its bundled data pack, as a server does on start.
        MultiPackResourceManager resources = new MultiPackResourceManager(
            PackType.SERVER_DATA,
            List.of(ServerPacksSource.createVanillaPackSource().fullResources()));
        for (Registry.PendingTags<?> pending : TagLoader.loadTagsForExistingRegistries(
                resources, RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)))
            pending.apply();

        // Whether water can enter a cell at all is the game's own
        // canHoldAnyFluid: a container, or a block tagged
        // washed_away_by_fluids -- which reads the bound tags too.
        Method holdsAny = FlowingFluid.class.getDeclaredMethod(
            "canHoldAnyFluid", BlockState.class);
        holdsAny.setAccessible(true);

        PrintStream out = new PrintStream(args[0], "UTF-8");
        for (int i = 0; i < states.size(); i++) {
            BlockState state = states.get(i);
            // Standing on it: a zombie's rule, or a wither skeleton's, which
            // is the fire-immune one (magma).
            boolean floor = state.isValidSpawn(EmptyBlockGetter.INSTANCE, BlockPos.ZERO,
                                               EntityTypes.ZOMBIE)
                || state.isValidSpawn(EmptyBlockGetter.INSTANCE, BlockPos.ZERO,
                                      EntityTypes.WITHER_SKELETON);
            // Standing in it: what each of a zombie's two cells must be,
            // cell by cell. The game also wants the mob's box clear of
            // collision (noCollision on getSpawnAABB), which no one state
            // answers: a fence or a bottom slab passes this.
            boolean space = NaturalSpawner.isValidEmptySpawnBlock(
                EmptyBlockGetter.INSTANCE, BlockPos.ZERO, state, state.getFluidState(),
                EntityTypes.ZOMBIE);
            // Its fluid is water: the #water fluid tag, which a flowing
            // level is in as much as a source, and lava is not.
            boolean water = state.getFluidState().is(FluidTags.WATER);
            boolean enters = (Boolean) holdsAny.invoke(null, state);
            out.println(lines.get(i).append("\\t").append(floor ? 1 : 0)
                        .append("\\t").append(space ? 1 : 0)
                        .append("\\t").append(water ? 1 : 0)
                        .append("\\t").append(enters ? 1 : 0)
                        .append(flows.get(i)));
        }
        out.close();

        // The bound tags, member by member, to hold the zip reading to.
        PrintStream tags = new PrintStream(args[1], "UTF-8");
        for (int i = 10; i < args.length; i++) {
            TagKey<Block> key = TagKey.create(Registries.BLOCK, Identifier.parse(args[i]));
            HolderSet.Named<Block> members = BuiltInRegistries.BLOCK.get(key).orElse(null);
            tags.println(args[i] + "\\t" + (members == null ? "!" : members.stream()
                .map(holder -> BuiltInRegistries.BLOCK.getKey(holder.value()).toString())
                .sorted().collect(Collectors.joining(","))));
        }
        tags.close();

        // The villager type a biome gives (Villager.finalizeSpawn types a
        // villager by the biome at its feet): VillagerType.byBiome is the
        // biome's entry in BY_BIOME, or VillagerData.DEFAULT_TYPE for one
        // the table does not name. BY_BIOME is private; read it as it is.
        PrintStream villagers = new PrintStream(args[2], "UTF-8");
        villagers.println("default\\t" + VillagerData.DEFAULT_TYPE.identifier());
        for (ResourceKey<VillagerType> kind : BuiltInRegistries.VILLAGER_TYPE.registryKeySet())
            villagers.println("kind\\t" + kind.identifier());
        Field byBiome = VillagerType.class.getDeclaredField("BY_BIOME");
        byBiome.setAccessible(true);
        for (Map.Entry<?, ?> entry : ((Map<?, ?>) byBiome.get(null)).entrySet())
            villagers.println("biome\\t" + ((ResourceKey<?>) entry.getKey()).identifier()
                              + "\\t" + ((ResourceKey<?>) entry.getValue()).identifier());
        villagers.close();

        // How each state takes part in a machine, with the tags bound.
        machines(args[0], states, args[3], args[4], args[5], args[6], args[7],
                 args[8], args[9].split(","));
        System.exit(0);
    }
}
"""

#: The game's block tags the fixture carries, each beside what it holds the
#: judged tier to. Read out of the jar and expanded (:func:`read_tags`); the
#: Java run lists the same tags from the registry it bound, and the two must
#: agree.
VENDORED_TAGS = {
    "air": "what is nothing: blocks.AIR_BLOCKS",
    "logs": "what a tree is: its trunk",
    "leaves": "what a tree is: its crown",
    "saplings": "what a tree is: before it grows",
    "wart_blocks": "what a tree is: a nether fungus's crown",
    "replaceable_by_trees": "ground cover, which a growing tree overwrites",
    "small_flowers": "ground cover",
    "dirt": "natural ground",
    "sand": "natural ground",
    "terracotta": "natural ground, in the badlands",
    "base_stone_overworld": "natural ground, under the soil",
    "base_stone_nether": "natural ground, in the nether",
    "substrate_overworld": "natural ground, the soil",
    "stairs": "a shape cut from a block",
    "slabs": "a shape cut from a block",
    "walls": "a shape cut from a block",
    "climbable": "a way up: what a walk climbs (LivingEntity.onClimbable)",
    "supports_vegetation": "a footing: a flower, a grass, a fern or a sapling "
                           "(VegetationBlock)",
    "supports_azalea": "a footing: an azalea (AzaleaBlock)",
    "supports_dry_vegetation": "a footing: a dead bush or dry grass "
                               "(DryVegetationBlock)",
    "supports_sugar_cane": "a footing: sugar cane (SugarCaneBlock)",
    "supports_sugar_cane_adjacently": "beside sugar cane's footing, a block "
                                      "that waters it (SugarCaneBlock asks "
                                      "this of the block, and a fluid tag of "
                                      "the same name of its fluid)",
    # Appended for the machines, after the tags vendored before them.
    "unstable_bottom_center": "what Block.canSupportCenter refuses below, "
                              "before it asks a shape: nothing hangs a "
                              "lantern from a fence gate",
    "enables_bubble_column_push_up": "under a bubble column, what raises it "
                                     "(BubbleColumnBlock.getColumnState)",
    "enables_bubble_column_drag_down": "under a bubble column, what sinks it",
    "supports_crops": "a footing: wheat, carrots, potatoes, beetroots "
                      "(CropBlock, which reads the light first)",
    "supports_bamboo": "a footing: bamboo and its shoot",
    "supports_melon_stem": "a footing: a melon stem (StemBlock's own tag)",
    "supports_melon_stem_fruit": "where a melon stem sets its melon",
    "supports_pumpkin_stem": "a footing: a pumpkin stem (StemBlock's own tag)",
    "supports_pumpkin_stem_fruit": "where a pumpkin stem sets its pumpkin",
    "supports_stem_crops": "the stems' footing, which both stem tags name",
    "supports_stem_fruit": "where a stem sets its fruit, which both fruit "
                           "tags name",
    # Appended for the farms (core set, group 3).
    "maintains_farmland": "what farmland keeps under it though it is solid "
                          "(FarmlandBlock.shouldMaintainFarmland)",
    "does_not_block_hoppers": "over a hopper, a full block it still picks "
                              "items up through (HopperBlockEntity)",
    # Appended for the harvester (later track, group 9). Not a footing
    # tag here (FOOTING_TAGS): a footing rule may not change for the game
    # it was read from, so block_facts keeps wart unmodeled and survey's
    # copy of this tag is what judges it.
    "supports_nether_wart": "a footing: nether wart "
                            "(NetherWartBlock.mayPlaceOn)",
}
#: The vendored tags a footing may be (:func:`read_footing`): each a block
#: tag a plant's class asks of the block under it. A block is held to one
#: only where its own classes read it -- a ``BlockTags`` field they name, or
#: a tag one of them keeps in a field -- since tags with the same members
#: answer alike for every state, and only the code says which it asks.
FOOTING_TAGS = ("supports_vegetation", "supports_azalea",
                "supports_dry_vegetation", "supports_sugar_cane",
                "supports_crops", "supports_bamboo", "supports_melon_stem",
                "supports_melon_stem_fruit", "supports_pumpkin_stem",
                "supports_pumpkin_stem_fruit", "supports_stem_crops",
                "supports_stem_fruit")
#: The rules a footing holds a block by, besides the tags, in the order a
#: tie between two that answer alike for every state is broken by; the
#: Java run names them the same.
FOOTING_SHAPES = ("full", "center", "center_stable", "rigid",
                  "rigid_or_center", "solid", "any", "dust")
#: Every footing kind there is: the face rules, then ``#`` and each tag.
FOOTING_KINDS = (*FOOTING_SHAPES, *(f"#{tag}" for tag in FOOTING_TAGS))
#: The game's six directions, in its order: a footing's sides, and the
#: faces every mask and signal record is laid out by.
DIRECTIONS = ("down", "up", "north", "south", "west", "east")
#: What the motion-blocking heightmaps count (26.3's ``Heightmap$Types``:
#: MOTION_BLOCKING is the first tag or fluid, MOTION_BLOCKING_NO_LEAVES the
#: second or fluid, OCEAN_FLOOR the first alone). Kept per block, as its
#: ``heightmap``, rather than as two thousand-name lists.
HEIGHTMAP_TAGS = ("blocks_motion_in_heightmap",
                  "blocks_motion_in_heightmap_no_leaves")


class Machines(NamedTuple):
    """What the Java run says of machines (:func:`read_machines`): per
    state in the state table's order, per block, and of the game."""

    #: ``(name, properties, BlockMechanics)`` for every state.
    mechanics: list
    #: ``(name, properties, alone, footing)`` for every state: ``alone`` is
    #: 1 where it survives in air alone, 0 where it does not (fragile), -1
    #: where asking read the world; ``footing`` as :func:`read_footing`.
    footing: list
    #: ``(name, properties, value)`` for every state, as
    #: :func:`read_analog` reads them.
    analog: list
    #: Block -> ``(block entity type, slots)``; slots None where unknown.
    entities: dict
    #: Block -> why its block entity's slots are unknown.
    slots_unknown: dict
    #: Block -> the instrument it sounds under a note block.
    instruments: dict
    #: The instruments that sound from above a note block.
    above_note_block: frozenset
    #: Block -> its classes by binary name, its own first, up to Block.
    classes: dict
    #: Every class of the jar whose bytecode reads a signal, sorted.
    readers: tuple
    #: ``MAX_PUSH_DEPTH`` and ``SIGNAL_MAX``, by name.
    constants: dict
    #: The game's push reactions, in its order.
    push_reactions: tuple
    #: How many classes the bytecode scan read.
    scanned: int


def probe(version: str, classpath: list[str], tags=()
          ) -> tuple[list[tuple[str, dict, BlockShape]], dict[str, frozenset],
                     dict, Machines]:
    """``(states, tags, villagers, machines)``, straight from the installed
    game, run on ``classpath`` (:func:`game_classpath`'s, the game's jar
    first): every block state, the members of each tag in ``tags`` as the
    registry binds them, the villager type each biome gives
    (:func:`read_villagers`), and how every state takes part in a machine
    (:func:`read_machines`)."""
    work = tempfile.mkdtemp(prefix="heaton-voxel-shapes-")
    try:
        source = os.path.join(work, "ShapeProbe.java")
        with open(source, "w", encoding="utf-8") as handle:
            handle.write(PROBE)
        table = os.path.join(work, "shapes.tsv")
        listed = os.path.join(work, "tags.tsv")
        typed = os.path.join(work, "villagers.tsv")
        mechanics = os.path.join(work, "mechanics.tsv")
        footing = os.path.join(work, "footing.tsv")
        per_block = os.path.join(work, "blocks.tsv")
        globals_ = os.path.join(work, "globals.tsv")
        analog = os.path.join(work, "analog.tsv")
        print(f"probing every {version} block state ...", file=sys.stderr)
        # Every NullPointerException carries its message, which names the
        # null it read: the analog signals are read by that message, and
        # HotSpot would otherwise throw a preallocated one with none at a
        # site that throws often.
        run = subprocess.run(
            [JRE, "-Xmx2G", "-XX:-OmitStackTraceInFastThrow",
             "-XX:+ShowCodeDetailsInExceptionMessages", "-cp",
             os.pathsep.join(classpath), source, table,
             listed, typed, mechanics, footing, per_block, globals_, analog,
             classpath[0], ",".join(f"minecraft:{tag}" for tag in FOOTING_TAGS),
             *(f"minecraft:{tag}" for tag in tags)],
            cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True)
        if run.returncode != 0:
            failed = table + ".failed"
            if os.path.exists(failed):
                with open(failed, encoding="utf-8") as handle:
                    raise SystemExit(f"the probe refused: {handle.read()}")
            raise SystemExit(f"the probe failed -- it needs a JDK, which the "
                             f"launcher's runtime is:\n{run.stdout[-2000:]}")
        states = read_states(table)
        bound = {}
        with open(listed, encoding="utf-8") as handle:
            for line in handle:
                tag, members = line.rstrip("\n").split("\t")
                if members == "!":
                    raise SystemExit(f"the game binds no tag {tag}")
                bound[tag.removeprefix("minecraft:")] = frozenset(
                    members.split(",") if members else ())
        villagers = read_villagers(typed)
        machines = read_machines(mechanics, footing, per_block, globals_,
                                 analog, states)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return states, bound, villagers, machines


#: A line of the Java run's state table: the name and the properties; the
#: collision top, body and rigid top; the sturdy and center faces, solid,
#: conductor, emission and dampening; falls and fluid; the six faces closed
#: to light; the two spawn facts; then how water moves through the state
#: -- water, enters, container, takes_source and the six faces of its
#: collision shape water's wall test sees.
STATE_FIELDS = 2 + 11 + 6 + 2 + 4 + 6


def read_states(path: str) -> list[tuple[str, dict, BlockShape]]:
    """The Java run's state table, one ``(name, properties, shape)`` per
    line.

    A line with fields missing or over, a flag that is neither 0 nor 1, and
    a state whose water facts contradict each other -- a water source taken
    by what is no container, a container water cannot enter, water in a
    state that holds no fluid -- are each refused by line: a table read past
    any of them would tell the flow model something the game never said."""
    flags = ("body", "rigid", "falls", "fluid", "solid", "conductor",
             "spawn_floor", "spawn_space", "water", "enters", "container",
             "takes_source")
    states = []
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            fields = line.rstrip("\n").split("\t")
            if len(fields) != STATE_FIELDS:
                raise SystemExit(f"state table line {number} has "
                                 f"{len(fields)} fields, not {STATE_FIELDS}: "
                                 f"{fields[0]!r}")
            (name, props, top, body, rigid, sturdy, center, solid, conductor,
             emission, dampening, falls, fluid) = fields[:13]
            faces, collision = fields[13:19], fields[25:31]
            spawn_floor, spawn_space, water, enters, container, takes_source = (
                fields[19:25])
            read = dict(zip(flags, (body, rigid, falls, fluid, solid, conductor,
                                    spawn_floor, spawn_space, water, enters,
                                    container, takes_source)))
            stray = sorted(flag for flag, value in read.items()
                           if value not in ("0", "1"))
            if stray:
                raise SystemExit(f"state table line {number}, {name}: "
                                 f"{', '.join(stray)} neither 0 nor 1")
            held = {flag: value == "1" for flag, value in read.items()}
            for wrong, why in (
                    (held["takes_source"] and not held["container"],
                     "takes a water source and is no container"),
                    (held["container"] and not held["enters"],
                     "is a container water cannot enter"),
                    (held["water"] and not held["fluid"],
                     "holds water and no fluid")):
                if wrong:
                    raise SystemExit(f"state table line {number}: {name}[{props}] "
                                     f"{why}")
            properties = (dict(pair.split("=", 1) for pair in props.split(","))
                          if props else {})
            states.append((name, properties, BlockShape(
                top=int(top), sturdy=int(sturdy), center=int(center),
                emission=int(emission), dampening=int(dampening),
                faces=tuple(int(face, 16) for face in faces),
                collision=tuple(int(face, 16) for face in collision),
                **held)))
    return states


def read_villagers(path: str) -> dict:
    """The Java run's villager table as the fixture keeps it:
    ``{"by_biome": {biome: type}, "default": type, "kinds": [type, ...]}``,
    the biomes and the kinds sorted.

    The table is one ``default`` line, a ``kind`` line per type the
    registry holds and a ``biome`` line per ``BY_BIOME`` entry. A line of
    any other shape, a second default or none, a biome listed twice, and a
    type -- the default's or a biome's -- the kinds do not hold are each
    refused: a table read past any of them would type villagers some way
    the game does not."""
    default, kinds, by_biome = None, set(), {}
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            fields = line.rstrip("\n").split("\t")
            if fields[0] == "default" and len(fields) == 2:
                if default is not None:
                    raise SystemExit(f"villager table line {number}: a second "
                                     f"default, {fields[1]} after {default}")
                default = fields[1]
            elif fields[0] == "kind" and len(fields) == 2:
                kinds.add(fields[1])
            elif fields[0] == "biome" and len(fields) == 3:
                if fields[1] in by_biome:
                    raise SystemExit(f"villager table line {number}: biome "
                                     f"{fields[1]} is listed twice")
                by_biome[fields[1]] = fields[2]
            else:
                raise SystemExit(f"villager table line {number} is not a "
                                 f"default, a kind or a biome: "
                                 f"{line.rstrip()!r}")
    if default is None:
        raise SystemExit("the villager table names no default type")
    stray = sorted({default, *by_biome.values()} - kinds)
    if stray:
        raise SystemExit(f"the villager table gives types its kinds do not "
                         f"hold: {stray}")
    return {"by_biome": dict(sorted(by_biome.items())), "default": default,
            "kinds": sorted(kinds)}


#: A line of the Java run's mechanics table: the name and the properties;
#: signal source; the weak and the strong signal toward each of the six
#: faces; whether wire joins it toward north, south, west, east and none;
#: then analog, push reaction, block entity, unbreakable, sticky, random
#: ticks, ignited by lava, friction and dust.
MECHANICS_FIELDS = 2 + 1 + 6 + 6 + 5 + 9
#: What a signal that read the world is recorded as, in place of a number.
WORLD = -1
#: The sides wire joins are asked toward, in the order ``connects`` keeps
#: them: the direction from the dust to the block, so each is about dust
#: on the block's opposite side; None last, the climb check, asked of a
#: block a step up or down from the dust. The Java run names the order it
#: asked in, and a run that asked in any other is refused.
WIRE_SIDES = ("north", "south", "west", "east", None)
#: ``SignalGetter``'s propagation methods -- the default methods it
#: declares -- in the order ``SIGNAL_READERS``' comment names them. The
#: Java run reads them off the class and scans for those it finds, and a
#: run whose class declares any other set is refused, since the comment
#: would name the wrong ones.
SIGNAL_METHODS = ("hasNeighborSignal", "getBestNeighborSignal", "getSignal",
                  "getDirectSignal", "hasSignal", "getControlInputSignal",
                  "getDirectSignalTo", "getBestOwnOrNeighbourSignal")


def _is_int(text: str) -> bool:
    return re.fullmatch(r"-?[0-9]+", text) is not None


def _props_text(properties: dict) -> str:
    """A state's properties as the Java run spells them: each ``key=value``,
    sorted as strings, joined by commas."""
    return ",".join(sorted(f"{key}={value}" for key, value in properties.items()))


def _lines(path: str, what: str, states) -> list[list[str]]:
    """A per-state table of the Java run, split into fields, refused unless
    it holds the state table's states in the state table's order."""
    with open(path, encoding="utf-8") as handle:
        rows = [line.rstrip("\n").split("\t") for line in handle]
    if len(rows) != len(states):
        raise SystemExit(f"the {what} table has {len(rows)} lines for "
                         f"{len(states)} states")
    for number, (fields, (name, properties, _)) in enumerate(zip(rows, states), 1):
        if fields[:2] != [name, _props_text(properties)]:
            raise SystemExit(f"{what} table line {number} is {fields[:2]}, "
                             f"where the state table has {name}"
                             f"[{_props_text(properties)}]")
    return rows


def read_globals(path: str) -> dict:
    """The Java run's global table, ``{"readers": (...), "constants": {...},
    "push": (...), "scanned": n, "wire": WIRE_SIDES, "methods": (...)}``:
    one ``scanned`` line, a ``method`` line per propagation method
    ``SignalGetter`` declares (the scan's), one ``wire`` line naming the
    sides it asked wire joins toward in the order it asked them (``none``
    for None), a ``reader`` line per class whose bytecode reads a signal,
    a ``constant`` line per constant and a ``push`` line per push
    reaction, in the game's order. A line of any other shape, a method,
    constant or push reaction listed twice, a constant missing, readers
    out of order, no push reactions, no classes scanned, wire joins asked
    in any order but ``WIRE_SIDES``', and propagation methods other than
    ``SIGNAL_METHODS`` are each refused."""
    readers: list[str] = []
    constants: dict[str, int] = {}
    push: list[str] = []
    methods: list[str] = []
    scanned = None
    wire = None
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            fields = line.rstrip("\n").split("\t")
            kind = fields[0]
            if (kind == "scanned" and len(fields) == 2 and scanned is None
                    and fields[1].isdigit()):
                scanned = int(fields[1])
            elif (kind == "method" and len(fields) == 2 and fields[1]
                    and fields[1] not in methods):
                methods.append(fields[1])
            elif kind == "wire" and len(fields) == 2 and wire is None:
                wire = tuple(None if side == "none" else side
                             for side in fields[1].split(","))
            elif kind == "reader" and len(fields) == 2 and fields[1]:
                readers.append(fields[1])
            elif (kind == "constant" and len(fields) == 3
                    and fields[1] not in constants and _is_int(fields[2])):
                constants[fields[1]] = int(fields[2])
            elif (kind == "push" and len(fields) == 2 and fields[1]
                    and fields[1] not in push):
                push.append(fields[1])
            else:
                raise SystemExit(f"global table line {number} is not a scan "
                                 f"count, a method, a wire order, a reader, a "
                                 f"constant or a push reaction: "
                                 f"{line.rstrip()!r}")
    missing = sorted({"MAX_PUSH_DEPTH", "SIGNAL_MAX"} - set(constants))
    if missing:
        raise SystemExit(f"the global table names no {', '.join(missing)}")
    if not scanned:
        raise SystemExit("the bytecode scan read no classes")
    if not push:
        raise SystemExit("the global table lists no push reactions")
    if readers != sorted(set(readers)):
        raise SystemExit("the signal readers are not sorted and distinct")
    if wire != WIRE_SIDES:
        raise SystemExit(f"the Java run asked wire joins toward {wire}, not "
                         f"toward WIRE_SIDES, {WIRE_SIDES}")
    if set(methods) != set(SIGNAL_METHODS):
        raise SystemExit(f"SignalGetter declares the propagation methods "
                         f"{sorted(methods)}, and SIGNAL_METHODS, which "
                         f"SIGNAL_READERS' comment names, is "
                         f"{sorted(SIGNAL_METHODS)}")
    return {"readers": tuple(readers), "constants": constants,
            "push": tuple(push), "scanned": scanned, "wire": wire,
            "methods": tuple(sorted(methods))}


def read_mechanics(path: str, states, push_reactions) -> list:
    """The Java run's mechanics table, one ``(name, properties,
    BlockMechanics)`` per state, its rigid top the state table's own.

    A line with fields missing or over, a state out of the state table's
    order, a flag that is neither 0 nor 1, a signal that is no number from
    -1 (``WORLD``) to 15, a push reaction the game does not list, a
    friction that is no finite number and a dust code outside 0 to 3 are
    each refused by line."""
    flags = ("source", "north", "south", "west", "east", "none", "analog",
             "block_entity", "unbreakable", "sticky", "random_ticks",
             "ignited_by_lava")
    found = []
    rows = _lines(path, "mechanics", states)
    for number, (fields, (name, properties, shape)) in enumerate(
            zip(rows, states), 1):
        if len(fields) != MECHANICS_FIELDS:
            raise SystemExit(f"mechanics table line {number} has "
                             f"{len(fields)} fields, not {MECHANICS_FIELDS}: "
                             f"{name}")
        where = f"mechanics table line {number}, {name}[{fields[1]}]"
        signals, connects = fields[3:15], fields[15:20]
        (analog, push, block_entity, unbreakable, sticky, random_ticks,
         ignited, friction, dust) = fields[20:29]
        read = dict(zip(flags, (fields[2], *connects, analog, block_entity,
                                unbreakable, sticky, random_ticks, ignited)))
        stray = sorted(flag for flag, value in read.items()
                       if value not in ("0", "1"))
        if stray:
            raise SystemExit(f"{where}: {', '.join(stray)} neither 0 nor 1")
        if not all(_is_int(value) and WORLD <= int(value) <= 15
                   for value in signals):
            raise SystemExit(f"{where}: a signal that is no number from "
                             f"{WORLD} to 15: {signals}")
        if push not in push_reactions:
            raise SystemExit(f"{where}: a push reaction the game does not "
                             f"list: {push!r}")
        try:
            slide = float(friction)
        except ValueError:
            slide = math.nan
        if not math.isfinite(slide):
            raise SystemExit(f"{where}: a friction that is no number: "
                             f"{friction!r}")
        if dust not in ("0", "1", "2", "3"):
            raise SystemExit(f"{where}: a dust code outside 0 to 3: {dust!r}")
        held = {flag: value == "1" for flag, value in read.items()}
        found.append((name, properties, BlockMechanics(
            source=held["source"],
            weak=tuple(int(value) for value in signals[:6]),
            strong=tuple(int(value) for value in signals[6:]),
            connects=tuple(held[side] for side in
                           ("north", "south", "west", "east", "none")),
            analog=held["analog"], push=push,
            block_entity=held["block_entity"],
            unbreakable=held["unbreakable"], sticky=held["sticky"],
            rigid=shape.rigid, random_ticks=held["random_ticks"],
            ignited_by_lava=held["ignited_by_lava"], friction=slide,
            dust=int(dust))))
    return found


def read_analog(path: str, states, mechanics) -> list:
    """The Java run's analog table, one ``(name, properties, value)`` per
    state: None where no comparator reads an analog signal from the state
    (``none``), ``WORLD`` where asking with no level read the world, and
    otherwise the 0 to 15 the state alone gives.

    A line with fields missing or over, a state out of the state table's
    order, a value that is neither ``none`` nor a number from -1 to 15, a
    value for a state the mechanics table says no comparator reads, and
    none for one it says a comparator does, are each refused by line."""
    found = []
    for number, (fields, (name, properties, _), (_, _, record)) in enumerate(
            zip(_lines(path, "analog", states), states, mechanics), 1):
        where = f"analog table line {number}, {name}[{fields[1]}]"
        if len(fields) != 3:
            raise SystemExit(f"analog table line {number} has {len(fields)} "
                             f"fields, not 3: {name}")
        value = fields[2]
        if value == "none":
            if record.analog:
                raise SystemExit(f"{where}: no analog signal, where the "
                                 f"mechanics table says a comparator reads one")
            found.append((name, properties, None))
            continue
        if not (_is_int(value) and WORLD <= int(value) <= 15):
            raise SystemExit(f"{where}: an analog signal that is neither none "
                             f"nor a number from {WORLD} to 15: {value!r}")
        if not record.analog:
            raise SystemExit(f"{where}: an analog signal, where the mechanics "
                             f"table says no comparator reads one")
        found.append((name, properties, int(value)))
    return found


def parse_footing(text: str):
    """A footing as the Java run spells it: ``""`` stands anywhere, ``()``;
    ``"down=dust,up=full"`` the sides that hold it, in the game's direction
    order, each with the rule it holds by, as ``(side, kind)`` pairs; and
    ``"unmodeled:..."`` itself, saying why not. Raises ValueError on a side
    or a kind there is not, a side twice, sides out of order, and an
    unmodeled footing that does not say why."""
    if text == "":
        return ()
    if text.startswith("unmodeled:"):
        if text == "unmodeled:":
            raise ValueError("an unmodeled footing that does not say why")
        return text
    pairs = []
    for part in text.split(","):
        side, sep, kind = part.partition("=")
        if not sep or side not in DIRECTIONS or kind not in FOOTING_KINDS:
            raise ValueError(f"no side and kind: {part!r}")
        pairs.append((side, kind))
    sides = [side for side, _ in pairs]
    if sides != sorted(set(sides), key=DIRECTIONS.index):
        raise ValueError(f"sides twice or out of order: {sides}")
    return tuple(pairs)


def read_footing(path: str, states) -> list:
    """The Java run's footing table, one ``(name, properties, alone,
    footing)`` per state, ``footing`` as :func:`parse_footing` reads it.

    A line with fields missing or over, a state out of the state table's
    order, an ``alone`` that is not -1, 0 or 1, a footing it cannot read,
    and an answer that contradicts itself -- a footing for a state that
    survives alone in air, none for one that does not, or one at all where
    asking alone read the world -- are each refused by line."""
    found = []
    for number, (fields, (name, properties, _)) in enumerate(
            zip(_lines(path, "footing", states), states), 1):
        where = f"footing table line {number}, {name}[{fields[1]}]"
        if len(fields) != 4:
            raise SystemExit(f"footing table line {number} has {len(fields)} "
                             f"fields, not 4: {name}")
        alone = fields[2]
        if alone not in ("-1", "0", "1"):
            raise SystemExit(f"{where}: alone is {alone!r}, not -1, 0 or 1")
        try:
            footing = parse_footing(fields[3])
        except ValueError as error:
            raise SystemExit(f"{where}: {error}") from None
        modeled = not isinstance(footing, str)
        for wrong, why in (
                (alone == "1" and modeled and footing != (),
                 "survives alone, and has sides that hold it"),
                (alone == "0" and footing == (),
                 "does not survive alone, and stands anywhere"),
                (alone == "-1" and modeled,
                 "read the world alone, and has a footing")):
            if wrong:
                raise SystemExit(f"{where} {why}")
        found.append((name, properties, int(alone), footing))
    return found


def read_machine_blocks(path: str, names) -> tuple[dict, dict, dict,
                                                   frozenset, dict]:
    """The Java run's per-block table: ``(entities, slots_unknown,
    instruments, above_note_block, classes)``. An ``entity`` line names a
    block's block entity type and slots (``?`` unknown, with why), an
    ``instrument`` line the instrument it sounds and whether that sounds
    from above a note block, a ``class`` line its classes.

    A line of any other shape, a block the state table does not have or
    listed twice, a type outside the minecraft namespace (the run-time
    table keeps the path alone), slots that are no number from -1 or that
    are unknown without saying why, an instrument that sounds from above in
    one line and not in another, and a block with no instrument or no
    classes are each refused."""
    entities: dict[str, tuple] = {}
    unknown: dict[str, str] = {}
    instruments: dict[str, str] = {}
    above: dict[str, bool] = {}
    classes: dict[str, tuple] = {}
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            fields = line.rstrip("\n").split("\t")
            kind, name = fields[0], fields[1] if len(fields) > 1 else ""
            where = f"per-block table line {number}"
            if name not in names:
                raise SystemExit(f"{where}: {name!r} is no block the state "
                                 f"table has")
            if kind == "entity" and len(fields) == 5 and name not in entities:
                _, _, kind_id, slots, why = fields
                if not kind_id.startswith("minecraft:") or ":" in kind_id[10:]:
                    raise SystemExit(f"{where}: {name}'s block entity type "
                                     f"{kind_id!r} is not in the minecraft "
                                     f"namespace")
                if slots == "?" and why:
                    entities[name] = (kind_id, None)
                    unknown[name] = why
                elif _is_int(slots) and int(slots) >= -1 and not why:
                    entities[name] = (kind_id, int(slots))
                else:
                    raise SystemExit(f"{where}: {name}'s slots are "
                                     f"{slots!r}, with {why!r}")
            elif (kind == "instrument" and len(fields) == 4
                    and name not in instruments and fields[2]
                    and fields[3] in ("0", "1")):
                works = fields[3] == "1"
                if above.setdefault(fields[2], works) != works:
                    raise SystemExit(f"{where}: {fields[2]} sounds from above "
                                     f"a note block for one block and not "
                                     f"another")
                instruments[name] = fields[2]
            elif kind == "class" and len(fields) == 3 and name not in classes:
                classes[name] = tuple(fields[2].split())
            else:
                raise SystemExit(f"{where} is not an entity, an instrument or "
                                 f"a class line, or names a block twice: "
                                 f"{line.rstrip()!r}")
    missing = sorted(set(names) - set(instruments)) or sorted(
        set(names) - set(classes))
    if missing:
        raise SystemExit(f"the per-block table leaves out {missing[:5]}")
    return (entities, unknown, instruments,
            frozenset(name for name, works in above.items() if works), classes)


def read_machines(mechanics: str, footing: str, per_block: str,
                  globals_: str, analog: str, states) -> Machines:
    """The Java run's five machine tables (:func:`read_mechanics`,
    :func:`read_footing`, :func:`read_analog`, :func:`read_machine_blocks`,
    :func:`read_globals`), read as one :class:`Machines`, refusing a block
    entity listed for a block whose states hold none, or none listed for
    one whose states do."""
    found = read_globals(globals_)
    mech = read_mechanics(mechanics, states, found["push"])
    analog_values = read_analog(analog, states, mech)
    names = dict.fromkeys(name for name, _, _ in states)
    entities, unknown, instruments, above, classes = read_machine_blocks(
        per_block, names)
    holds: dict[str, set] = {}
    for name, _, record in mech:
        holds.setdefault(name, set()).add(record.block_entity)
    for name, held in holds.items():
        if held != {name in entities}:
            raise SystemExit(f"{name}: its states hold a block entity "
                             f"{sorted(held)}, and the per-block table "
                             f"{'lists' if name in entities else 'lists no'} "
                             f"one")
    return Machines(mech, read_footing(footing, states), analog_values,
                    entities, unknown, instruments, above, classes,
                    found["readers"], found["constants"], found["push"],
                    found["scanned"])


def jar_json(archive: zipfile.ZipFile, path: str):
    """One JSON document out of the game's jar, refusing one it lacks: every
    tag and dimension type this probe reads goes through here. (The jar's
    ``version.json`` is :func:`game_classpath`'s, which the defaults
    generator shares.)"""
    try:
        raw = archive.read(path)
    except KeyError:
        raise SystemExit(f"the jar has no {path}") from None
    return json.loads(raw)


def read_tags(archive: zipfile.ZipFile, names, blocks) -> dict[str, frozenset]:
    """Each block tag in ``names``, expanded through the tags it names, as
    ``{name: frozenset(block ids)}``. Refuses a tag file the jar lacks and a
    required member the probe never saw: a list that silently lost a name
    would hold the tables to less than the game says."""
    expanded: dict[str, frozenset] = {}

    def expand(tag: str, through: tuple) -> frozenset:
        if tag in expanded:
            return expanded[tag]
        if tag in through:
            raise SystemExit(f"tag {tag} includes itself: {' -> '.join(through)}")
        namespace, _, path = tag.rpartition(":")
        document = jar_json(
            archive, f"data/{namespace or 'minecraft'}/tags/block/{path}.json")
        members: set[str] = set()
        for value in document["values"]:
            required = True
            if isinstance(value, dict):
                required = value.get("required", True)
                value = value["id"]
            if value.startswith("#"):
                try:
                    members |= expand(value[1:], through + (tag,))
                except SystemExit:
                    if required:
                        raise
            elif value in blocks:
                members.add(value)
            elif required:
                raise SystemExit(f"tag {tag} names {value}, a block the probe "
                                 f"never saw")
        expanded[tag] = frozenset(members)
        return expanded[tag]

    return {name: expand(f"minecraft:{name}", ()) for name in names}


def read_dimension_types(archive: zipfile.ZipFile) -> dict[str, dict[str, int]]:
    """Each dimension type's monster spawn light rules:
    ``{id: {"block_light_limit": n, "light_level_max": m}}``. A monster
    spawns only at block light up to the limit (no limit at 15) and at a
    light level no higher than a draw from ``monster_spawn_light_level``,
    whose highest value is ``light_level_max``."""
    prefix = "data/minecraft/dimension_type/"
    found = {}
    for path in sorted(archive.namelist()):
        if not (path.startswith(prefix) and path.endswith(".json")):
            continue
        document = jar_json(archive, path)
        name = "minecraft:" + path[len(prefix):-len(".json")]
        limit = document["monster_spawn_block_light_limit"]
        level = document["monster_spawn_light_level"]
        if isinstance(level, dict) and level.get("type") == "minecraft:uniform":
            level = level["max_inclusive"]
        if not isinstance(limit, int) or not isinstance(level, int):
            raise SystemExit(f"{name}: a monster spawn light rule this probe "
                             f"cannot read: {limit!r}, {level!r}")
        found[name] = {"block_light_limit": limit, "light_level_max": level}
    if "minecraft:overworld" not in found:
        raise SystemExit("the jar has no overworld dimension type")
    return found


def check_villager_biomes(archive: zipfile.ZipFile, villagers: dict) -> None:
    """Refuse a biome the villager table types (:func:`read_villagers`)
    that the jar ships no ``worldgen/biome`` file for: a key read off the
    wrong field, or a biome the game has since retired, would otherwise be
    vendored as a place villagers stand."""
    for biome in villagers["by_biome"]:
        namespace, _, path = biome.rpartition(":")
        jar_json(archive, f"data/{namespace or 'minecraft'}/worldgen/biome/"
                          f"{path}.json")


def heightmap_membership(names, tags) -> dict[str, str]:
    """Per block: ``both`` heightmaps count it, ``leaves`` only the one
    that counts leaves (MOTION_BLOCKING), or ``none``."""
    motion = tags["blocks_motion_in_heightmap"]
    no_leaves = tags["blocks_motion_in_heightmap_no_leaves"]
    found = {}
    for name in names:
        if name in no_leaves and name not in motion:
            raise SystemExit(f"{name} counts without leaves and not with them")
        found[name] = ("both" if name in no_leaves
                       else "leaves" if name in motion else "none")
    return found


def _project(properties: dict, keys) -> tuple:
    return tuple((key, properties[key]) for key in keys)


def _picking_keys(states, records, record) -> list[str]:
    """The fewest properties that tell ``record``'s states from the rest,
    dropping keys in name order while membership stays a function of what
    is left."""
    keys = sorted(states[0][1])
    inside = [r == record for r in records]

    def separates(subset) -> bool:
        members = {_project(s[1], subset) for s, hit in zip(states, inside) if hit}
        return all((_project(s[1], subset) in members) == hit
                   for s, hit in zip(states, inside))

    for key in list(keys):
        trial = [k for k in keys if k != key]
        if separates(trial):
            keys = trial
    return keys


#: What a fixture record holds, in order; ``falls``, ``fluid`` and
#: ``heightmap`` are kept per block instead, and ``faces`` is an index into
#: the file's own table of face sets. The order is the file's, so append,
#: never reorder.
RECORD = ("top", "body", "rigid", "sturdy", "center", "solid", "conductor",
          "emission", "dampening", "spawn_floor", "spawn_space", "faces")
#: The run-time table's record: what holds a block up, what powers it, the
#: light it gives and takes, where a monster can spawn, and the faces it
#: closes to light. Append, never reorder.
FACTS = ("sturdy", "center", "solid", "conductor", "emission", "dampening",
         "spawn_floor", "spawn_space", "faces")
#: How water moves through a state, the fixture's record and the run-time
#: table's alike, kept beside the records above rather than in them so that
#: neither changes: whether water can enter it at all, whether it is a
#: container, whether it takes a water source, and its collision faces as
#: an index into the file's own table of collision face sets. ``water`` is
#: kept per block, as ``fluid`` is. Append, never reorder.
FLOW = ("enters", "container", "takes_source", "collision")
#: A face covered all over: what a full cube shows each side.
FULL_FACE = (1 << 256) - 1


def _mask_table(states, field: str, empty: str
                ) -> tuple[list[int], list[tuple], dict[tuple, int]]:
    masks = sorted({mask for _, _, shape in states
                    for mask in getattr(shape, field)})
    where = {mask: i for i, mask in enumerate(masks)}
    sets = sorted({tuple(where[mask] for mask in getattr(shape, field))
                   for _, _, shape in states})
    if masks[0] != 0 or sets[0] != (0,) * 6:
        raise SystemExit(empty)
    index = {tuple(masks[i] for i in faces): n for n, faces in enumerate(sets)}
    return masks, sets, index


def face_table(states) -> tuple[list[int], list[tuple], dict[tuple, int]]:
    """``(masks, face sets, index)``: every distinct face mask, sorted, so
    index 0 is the empty one; every distinct set of six as mask indices,
    sorted, so index 0 closes nothing; and each set's index by its masks."""
    return _mask_table(states, "faces", "no block state closes nothing to light")


def collision_table(states) -> tuple[list[int], list[tuple], dict[tuple, int]]:
    """:func:`face_table` for the faces water's wall test sees: index 0 of
    each is the empty one, which shows water nothing. Refuses a game where
    no state is that, or no state is a wall to water on every face -- the
    plain cube the run-time table assumes of every block it does not
    list."""
    masks, sets, index = _mask_table(states, "collision",
                                     "no block state shows water nothing")
    if (FULL_FACE,) * 6 not in index:
        raise SystemExit("no block state is a wall to water on every face")
    return masks, sets, index


def _records(group, fields, faces, collision=None) -> list[tuple]:
    """Each state's record: its ``fields`` as integers, ``faces`` as the
    index of its set of face masks and ``collision`` as the index of its
    set of collision faces."""
    return [tuple(faces[s[2].faces] if field == "faces"
                  else collision[s[2].collision] if field == "collision"
                  else int(getattr(s[2], field)) for field in fields)
            for s in group]


def _exceptions(group, records, default) -> list:
    exceptions = []
    for record in sorted(set(records)):
        if record == default:
            continue
        chosen = _picking_keys(group, records, record)
        whens = sorted({_project(s[1], chosen)
                        for s, r in zip(group, records) if r == record})
        exceptions.extend([dict(when), list(record)] for when in whens)
    return exceptions


def _whole_blocks(states, field: str) -> frozenset[str]:
    by_block: dict[str, list] = {}
    for name, properties, shape in states:
        by_block.setdefault(name, []).append((properties, getattr(shape, field)))
    always = frozenset(name for name, group in by_block.items()
                       if all(held for _, held in group))
    for name, group in sorted(by_block.items()):
        if name in always:
            continue
        for properties, held in group:
            if held != (properties.get("waterlogged") == "true"):
                raise SystemExit(
                    f"{name}{properties} {'holds' if held else 'holds no'} "
                    f"{field}, and is not always {field}; no table can say "
                    f"which of its states do")
    return always


def fluid_blocks(states) -> frozenset[str]:
    """The blocks whose every state holds fluid. Any other state must hold
    it exactly when it is waterlogged -- or no table could say which states
    do, and this refuses."""
    return _whole_blocks(states, "fluid")


def water_blocks(states) -> frozenset[str]:
    """:func:`fluid_blocks` for water alone: the blocks whose every state
    holds water, every other state holding it exactly when it is
    waterlogged. Lava is in neither half."""
    return _whole_blocks(states, "water")


def summarize(states, faces, collision) -> dict[str, dict]:
    """Per block: property domains, the commonest record, the exceptions;
    whether its states hold fluid and water; and the commonest record of
    how water moves through it, with that record's own exceptions."""
    by_block: dict[str, list] = {}
    for state in states:
        by_block.setdefault(state[0], []).append(state)
    blocks = {}
    for name in sorted(by_block):
        group = by_block[name]
        entry: dict = {}
        keys = sorted(group[0][1])
        if keys:
            entry["props"] = {key: sorted({s[1][key] for s in group})
                              for key in keys}
        records = _records(group, RECORD, faces)
        counts = collections.Counter(records)
        default = max(sorted(counts), key=lambda r: counts[r])
        entry["shape"] = list(default)
        exceptions = _exceptions(group, records, default)
        if exceptions:
            entry["except"] = exceptions
        fluid = [s[2].fluid for s in group]
        if all(fluid):
            entry["fluid"] = "always"
        elif any(fluid):
            if not all(f == (s[1].get("waterlogged") == "true")
                       for f, s in zip(fluid, group)):
                raise SystemExit(f"{name} holds fluid in states that are not "
                                 f"waterlogged; this fixture cannot say which")
            entry["fluid"] = "waterlogged"
        if group[0][2].falls:
            entry["falls"] = True
        if group[0][2].heightmap != "both":
            entry["heightmap"] = group[0][2].heightmap
        water = [s[2].water for s in group]
        if all(water):
            entry["water"] = "always"
        elif any(water):
            if not all(w == (s[1].get("waterlogged") == "true")
                       for w, s in zip(water, group)):
                raise SystemExit(f"{name} holds water in states that are not "
                                 f"waterlogged; this fixture cannot say which")
            entry["water"] = "waterlogged"
        flows = _records(group, FLOW, faces, collision)
        counts = collections.Counter(flows)
        default = max(sorted(counts), key=lambda r: counts[r])
        entry["flow"] = list(default)
        exceptions = _exceptions(group, flows, default)
        if exceptions:
            entry["flow_except"] = exceptions
        blocks[name] = entry
    return _alias(blocks)


def _alias(blocks: dict) -> dict:
    """Point each block whose every state reads exactly like an earlier
    block's at that block: sixty stairs and twenty walls share one table
    each, and spelling it out sixty times is a megabyte of nothing."""
    seen: dict[str, str] = {}
    out = {}
    for name, entry in blocks.items():
        key = json.dumps(entry, sort_keys=True)
        if key in seen:
            out[name] = {"like": seen[key]}
        else:
            seen[key] = name
            out[name] = entry
    return out


def _compact(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _mapping(key: str, items: dict) -> list[str]:
    """A top-level section of the fixture: one line per item."""
    names = list(items)
    return [f' "{key}": {{', *(
        f"  {json.dumps(name)}: {_compact(items[name])}"
        f"{',' if i + 1 < len(names) else ''}"
        for i, name in enumerate(names)), " },"]


def _listing(key: str, items: list) -> list[str]:
    """A top-level list of the fixture: one line per item."""
    return [f' "{key}": [', *(
        f"  {_compact(item)}{',' if i + 1 < len(items) else ''}"
        for i, item in enumerate(items)), " ],"]


def compose_fixture(blocks: dict, game: str, data_version: int, count: int,
                    *, tags: dict, spawn_light: dict, villagers: dict,
                    masks: list, face_sets: list, collision_masks: list,
                    collision_sets: list, machine_sections: list) -> str:
    """The text of ``fixtures/block_shapes.json``: every section it held
    before, as it wrote them, and ``machine_sections`` -- lines already
    composed (:func:`compose_machines`) -- between the last of them and
    ``blocks``, which stays last."""
    lines = [
        "{",
        f' "generated_by": "tools/probe_block_shapes.py -- rerun it after a '
        f'game update, never edit by hand",',
        f' "game": {json.dumps(game)},',
        f' "data_version": {data_version},',
        f' "states": {count},',
        *_mapping("dimension_types", spawn_light),
        *_mapping("villager_types", villagers),
        *_mapping("tags", {name: sorted(members)
                           for name, members in tags.items()}),
        *_listing("masks", [format(mask, "064x") for mask in masks]),
        *_listing("faces", [list(faces) for faces in face_sets]),
        *_listing("collision_masks",
                  [format(mask, "064x") for mask in collision_masks]),
        *_listing("collision_faces", [list(faces) for faces in collision_sets]),
        *machine_sections,
        ' "blocks": {',
    ]
    names = list(blocks)
    for i, name in enumerate(names):
        comma = "," if i + 1 < len(names) else ""
        lines.append(f"  {json.dumps(name)}: {_compact(blocks[name])}{comma}")
    lines += [" }", "}", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# The machine facts, summarized for the fixture and the run-time tables
# --------------------------------------------------------------------------

#: Six signals of nothing: index 0 of the signal sets.
NO_SIGNAL = (0,) * 6
#: A plain cube's mechanics record, which the run-time table assumes for
#: every block it does not list. The record is (source, weak, strong,
#: connects, analog, push, block_entity, unbreakable, sticky, rigid,
#: random_ticks, ignited_by_lava, friction, dust): weak and strong index
#: the signal sets, connects is a mask over north, south, west, east and
#: none, and push indexes the game's push reactions. Never change it: a
#: new fact goes in a table of its own.
CUBE_MECH = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0.6, 1)
#: The block a plain cube is: its every state must be ``CUBE_MECH`` and
#: stand anywhere, or the tables' assumption is wrong and nothing is
#: written.
PLAIN_CUBE = "minecraft:stone"


class MachineText(NamedTuple):
    """The machine facts, composed (:func:`compose_machines`)."""

    #: The fixture's new sections, as lines, to go before ``blocks``.
    fixture: list
    #: ``block_facts.py``'s new tables, as lines, to go after ``_FLOW_LIKE``.
    tables: list
    #: ``block_facts.py``'s new functions, as lines, to go last.
    functions: list
    #: What to print: counts and the commonest reasons a footing is
    #: unmodeled.
    summary: dict


def _by_block(rows) -> dict[str, list]:
    by_block: dict[str, list] = {}
    for row in rows:
        by_block.setdefault(row[0], []).append(row)
    return by_block


def signal_table(mechanics) -> tuple[list[tuple], dict[tuple, int]]:
    """Every distinct set of six signals, weak or strong, ``NO_SIGNAL``
    first and the rest sorted, and each set's index."""
    found = {record.weak for _, _, record in mechanics}
    found |= {record.strong for _, _, record in mechanics}
    found.discard(NO_SIGNAL)
    sets = [NO_SIGNAL, *sorted(found)]
    return sets, {signals: i for i, signals in enumerate(sets)}


def mech_record(record: BlockMechanics, signals: dict, push: tuple) -> tuple:
    """One state's mechanics as the tables keep it (see ``CUBE_MECH``)."""
    joins = sum(1 << i for i, joined in enumerate(record.connects) if joined)
    return (int(record.source), signals[record.weak], signals[record.strong],
            joins, int(record.analog), push.index(record.push),
            int(record.block_entity), int(record.unbreakable),
            int(record.sticky), int(record.rigid), int(record.random_ticks),
            int(record.ignited_by_lava), record.friction, record.dust)


def footing_table(footings) -> tuple[list, dict]:
    """Every distinct footing -- ``()`` first, then the modeled ones and the
    unmodeled ones, each sorted -- and each one's index."""
    found = {footing for _, _, _, footing in footings}
    found.discard(())
    modeled = sorted(value for value in found if not isinstance(value, str))
    unmodeled = sorted(value for value in found if isinstance(value, str))
    values = [(), *modeled, *unmodeled]
    return values, {value: i for i, value in enumerate(values)}


def _commonest(records):
    counts = collections.Counter(records)
    return max(sorted(counts), key=lambda record: counts[record])


def section_entries(by_block: dict, records: dict, key: str,
                    single: bool = False) -> dict:
    """A fixture section of per-state records, one entry per block, as
    ``blocks`` keeps them: the commonest record under ``key``, the
    exceptions under ``key + "_except"`` keyed by the fewest properties
    that pick them out, and a block that reads exactly as an earlier one a
    ``like`` pointer, by an alias pass of the section's own. ``single``
    records are 1-tuples, each written as its one value."""
    entries = {}
    for name in sorted(by_block):
        group, found = by_block[name], records[name]
        default = _commonest(found)
        entry: dict = {key: default[0] if single else list(default)}
        exceptions = _exceptions(group, found, default)
        if exceptions:
            entry[key + "_except"] = [[when, record[0] if single else record]
                                      for when, record in exceptions]
        entries[name] = entry
    return _alias(entries)


def _record_rows(by_block: dict, records: dict, cube: tuple | None,
                 single: bool = False) -> tuple[list[str], list[str]]:
    """:func:`_table_rows` for records already made: the run-time table of
    every block whose states are not all ``cube`` (every block, for a cube
    of None), and the blocks that read exactly as an earlier one, as
    pointers. ``single`` records are 1-tuples, each written as its one
    value."""
    rows, likes, seen = [], [], {}
    for name in sorted(by_block):
        group, found = by_block[name], records[name]
        default = _commonest(found)
        exceptions = _exceptions(group, found, default)
        if cube is not None and default == cube and not exceptions:
            continue
        excepted = tuple((tuple(sorted(when.items())),
                          record[0] if single else tuple(record))
                         for when, record in exceptions)
        text = f"({default[0] if single else default!r}, {excepted!r})"
        if text in seen:
            likes.append(f"    {name!r}: {seen[text]!r},")
        else:
            seen[text] = name
            rows.append(f"    {name!r}: {text},")
    return rows, likes


def simple_name(binary: str) -> str:
    """A class's simple name from its binary one: ``RepeaterBlock`` from
    ``net.minecraft.world.level.block.RepeaterBlock``, ``VibrationUser``
    from ``...CalibratedSculkSensorBlockEntity$VibrationUser``."""
    return binary.rpartition(".")[2].rpartition("$")[2]


def class_chains(classes: dict, readers) -> tuple[list[tuple], dict]:
    """``(chains, index)``: every distinct non-empty chain of block classes
    by simple name, sorted, and each block's index into it (a plain Block
    is not listed). Refuses an anonymous class, two classes sharing a
    simple name, and a class that is a signal reader by its binary name
    and not by its simple one, or the reverse -- the run-time table names
    classes simply, and ``family_of`` compares them so."""
    by_simple: dict[str, str] = {}
    for name in sorted(classes):
        for binary in classes[name]:
            simple = simple_name(binary)
            if not simple or simple[0].isdigit():
                raise SystemExit(f"{name}'s class {binary} is anonymous")
            if by_simple.setdefault(simple, binary) != binary:
                raise SystemExit(f"two block classes share the simple name "
                                 f"{simple}: {by_simple[simple]} and {binary}")
    reading = {simple_name(reader) for reader in readers}
    for simple, binary in sorted(by_simple.items()):
        if (binary in readers) != (simple in reading):
            raise SystemExit(f"{binary} is {'' if binary in readers else 'not '}"
                             f"a signal reader by its binary name and is "
                             f"{'' if simple in reading else 'not '}by its "
                             f"simple name")
    chains = {name: tuple(simple_name(binary) for binary in chain)
              for name, chain in classes.items()}
    table = sorted(set(chains.values()) - {()})
    where = {chain: i for i, chain in enumerate(table)}
    return table, {name: where[chain] for name, chain in sorted(chains.items())
                   if chain}


def _either(names) -> str:
    """Names as prose: ``a``, ``b`` or ``c``."""
    quoted = [f"``{name}``" for name in names]
    return ", ".join(quoted[:-1]) + f" or {quoted[-1]}" if len(quoted) > 1 \
        else quoted[0]


def _comment(text: str) -> list[str]:
    """``text`` as ``#:`` comment lines, none wider than 72 columns,
    broken at spaces only."""
    return [f"#: {line}" for line in textwrap.wrap(
        text, 69, break_long_words=False, break_on_hyphens=False)]


def family(chain, readers) -> str | None:
    """The nearest class of ``chain`` (simple names) that reads a signal."""
    reading = {simple_name(reader) for reader in readers}
    return next((simple for simple in chain if simple in reading), None)


def compose_machines(machines: Machines) -> MachineText:
    """The machine facts as the fixture's new sections and the run-time
    tables' new tables and functions, with what to print. Refuses a game
    whose push reactions do not start with ``PUSH_PULL``, whose plain cube
    is not ``CUBE_MECH`` and standing anywhere, where the air sounds an
    instrument other than the harp, or where a comparator reads some of a
    block's states and not others: the tables assume each of those for
    every block they do not name."""
    mech = machines.mechanics
    footing = machines.footing
    push = machines.push_reactions
    if push[0] != "PUSH_PULL":
        raise SystemExit(f"the game's first push reaction is {push[0]}, not "
                         f"PUSH_PULL, which a plain cube's record assumes")
    signals, signal_index = signal_table(mech)
    mech_groups = _by_block(mech)
    mech_records = {name: [mech_record(record, signal_index, push)
                           for _, _, record in group]
                    for name, group in mech_groups.items()}
    if set(mech_records.get(PLAIN_CUBE, ())) != {CUBE_MECH}:
        raise SystemExit(f"{PLAIN_CUBE} is not a plain cube's mechanics: "
                         f"{sorted(set(mech_records.get(PLAIN_CUBE, ())))}")
    values, value_index = footing_table(footing)
    foot_groups = _by_block(footing)
    foot_records = {name: [(value_index[row[3]],) for row in group]
                    for name, group in foot_groups.items()}
    if set(foot_records.get(PLAIN_CUBE, ())) != {(0,)}:
        raise SystemExit(f"{PLAIN_CUBE} does not stand anywhere")
    if machines.instruments.get("minecraft:air") != "harp":
        raise SystemExit(f"the air sounds "
                         f"{machines.instruments.get('minecraft:air')}, not "
                         f"the harp an id the game does not have is given")
    chains, chain_index = class_chains(machines.classes, machines.readers)
    world = sorted({name for name, _, record in mech
                    if WORLD in record.weak or WORLD in record.strong})
    read_by: dict[str, set] = {}
    for name, _, value in machines.analog:
        read_by.setdefault(name, set()).add(value is not None)
    mixed = sorted(name for name, read in read_by.items() if len(read) > 1)
    if mixed:
        raise SystemExit(f"a comparator reads some states of {mixed[:5]} and "
                         f"not others, which a table of blocks cannot say")
    analog_groups = _by_block(row for row in machines.analog
                              if row[2] is not None)
    analog_records = {name: [(row[2],) for row in group]
                      for name, group in analog_groups.items()}

    # The fixture: a section per fact, before ``blocks``.
    def footing_json(value):
        return value if isinstance(value, str) else [list(pair) for pair in value]

    by_instrument: dict[str, list] = {}
    for name in sorted(machines.instruments):
        by_instrument.setdefault(machines.instruments[name], []).append(name)
    by_chain: dict[str, list] = {}
    for name in sorted(machines.classes):
        chain = " ".join(simple_name(binary) for binary in machines.classes[name])
        by_chain.setdefault(chain, []).append(name)
    fixture = [
        *_listing("push_reactions", list(push)),
        *_mapping("constants", dict(sorted(machines.constants.items()))),
        *_listing("signal_readers", list(machines.readers)),
        *_listing("world_signal", world),
        *_listing("signals", [list(found) for found in signals]),
        *_mapping("mechanics", section_entries(mech_groups, mech_records,
                                               "mech")),
        *_mapping("analog", section_entries(analog_groups, analog_records,
                                            "value", single=True)),
        *_listing("footings", [footing_json(value) for value in values]),
        *_mapping("footing", section_entries(foot_groups, foot_records,
                                             "foot", single=True)),
        *_mapping("block_entities", {
            name: [kind, slots] if slots is not None
            else [kind, None, machines.slots_unknown[name]]
            for name, (kind, slots) in sorted(machines.entities.items())}),
        *_mapping("instruments", dict(sorted(by_instrument.items()))),
        *_listing("above_note_block", sorted(machines.above_note_block)),
        *_mapping("classes", dict(sorted(by_chain.items()))),
    ]

    # The run-time tables.
    mech_rows, mech_likes = _record_rows(mech_groups, mech_records, CUBE_MECH)
    analog_rows, analog_likes = _record_rows(analog_groups, analog_records,
                                             None, single=True)
    foot_rows, foot_likes = _record_rows(foot_groups, foot_records, (0,),
                                         single=True)
    tables = [
        "#: What a signal that read the world is recorded as, in place of a",
        "#: number: the game's own ``getSignal`` asked the cells around the",
        "#: state -- a wire its neighbors, a comparator or a trapped chest its",
        "#: block entity -- so no one number is the state's.",
        "WORLD = -1",
        "#: How a piston treats a block, the game's ``PushReaction`` in its own",
        "#: order and spelling: ``IMMOVEABLE`` is the game's word, mirrored and",
        "#: never to be \"fixed\" by a spelling sweep.",
        f"PUSH_REACTIONS = {tuple(push)!r}",
        "#: The sides ``Mechanics.connects`` answers for, in its order: each",
        "#: the direction from the dust to the block, so ``north`` is about",
        "#: dust on the block's south side; and None, the climb check, asked",
        "#: of a block a step up or down from the dust.",
        'WIRE_SIDES = ("north", "south", "west", "east", None)',
        "#: The strongest signal (``Redstone.SIGNAL_MAX``).",
        f"SIGNAL_MAX = {machines.constants['SIGNAL_MAX']}",
        "#: The most blocks a piston moves",
        "#: (``PistonStructureResolver.MAX_PUSH_DEPTH``).",
        f"MAX_PUSH_DEPTH = {machines.constants['MAX_PUSH_DEPTH']}",
        "#: Six signals of nothing.",
        "NO_SIGNAL = (0, 0, 0, 0, 0, 0)",
        "",
        "",
        "class Mechanics(NamedTuple):",
        '    """How a block state takes part in a machine, from the game."""',
        "",
        "    #: Whether it is a signal source (``isSignalSource``): what dust",
        "    #: beside it may join.",
        "    source: bool",
        "    #: The weak signal it gives, one per face in ``FACES`` order: the",
        "    #: game's ``getSignal(getter, pos, face)``, which a neighbor asks",
        "    #: looking at it toward ``face`` -- the neighbor on its opposite",
        "    #: side. ``WORLD`` where the answer read the world.",
        "    weak: tuple",
        "    #: The strong signal, likewise (``getDirectSignal``): what powers a",
        "    #: block through, so that it powers its own neighbors in turn.",
        "    strong: tuple",
        "    #: Whether dust joins it, one per ``WIRE_SIDES``: ``connects[i]`` is",
        "    #: the game's ``shouldRedstoneWireConnectTo(getter, pos,",
        "    #: WIRE_SIDES[i])``, the direction running from the dust to the",
        "    #: block, so it is about dust on the side opposite ``WIRE_SIDES[i]``",
        "    #: -- an observer facing north joins the dust south of it, at its",
        "    #: back. None is the climb check: dust a step up or down from it.",
        "    connects: tuple",
        "    #: Whether a comparator reads an analog signal from it",
        "    #: (``hasAnalogOutputSignal``). What it reads, :func:`analog_of`",
        "    #: says: some blocks give it from their own state -- a cake's bites,",
        "    #: a composter's or a cauldron's level, a respawn anchor's charge,",
        "    #: an end portal frame's eye -- and others read the world, a",
        "    #: container's contents or a lectern's book.",
        "    analog: bool",
        "    #: How a piston treats it (``getPistonPushReaction``), one of",
        "    #: ``PUSH_REACTIONS``. It is not the whole of",
        "    #: ``PistonBaseBlock.isPushable``, which past the world's edges and",
        "    #: air asks, in this order: whether it is a piston, by a branch of",
        "    #: its own -- an extended one is refused, and a retracted one goes",
        "    #: straight to the last question, whatever ``push`` says; then",
        "    #: ``unbreakable``, which refuses; then ``push``: ``IMMOVEABLE``",
        "    #: refuses, ``POPPED`` answers whether the piston may destroy what",
        "    #: it meets, popping the block whatever it holds, and ``PUSH``",
        "    #: passes only where the line reaching it runs the way it moves",
        "    #: (``direction == connectionDirection``: ``PistonStructureResolver``",
        "    #: passes its push direction as ``direction``, and as",
        "    #: ``connectionDirection`` the piston's facing at the block it",
        "    #: meets, the push direction further along the line, its opposite",
        "    #: behind a sticky block and a side beside one), so it is pushed",
        "    #: and never pulled or dragged; and last, for ``PUSH_PULL`` and",
        "    #: ``IGNORE_ENTITY`` alone (and a retracted piston),",
        "    #: ``block_entity``, which refuses.",
        "    push: str",
        "    #: Whether it holds a block entity (``hasBlockEntity``).",
        "    block_entity: bool",
        "    #: Whether nothing breaks it: a destroy speed of -1 (bedrock, a",
        "    #: barrier, a portal).",
        "    unbreakable: bool",
        "    #: Whether a moving block drags the blocks beside it along",
        "    #: (``PistonStructureResolver.isSticky``): slime and honey, which do",
        "    #: not stick to each other.",
        "    sticky: bool",
        "    #: Whether its top face is rigid (``isFaceSturdy(UP, RIGID)``): what",
        "    #: a rail, a repeater or a comparator stands on.",
        "    rigid: bool",
        "    #: Whether it takes random ticks (``isRandomlyTicking``): it grows,",
        "    #: spreads, decays or melts with no signal.",
        "    random_ticks: bool",
        "    #: Whether lava beside it sets it alight (``ignitedByLava``).",
        "    ignited_by_lava: bool",
        "    #: How much of its speed a sliding body keeps on it",
        "    #: (``Block.getFriction``, the decimal Java prints).",
        "    friction: float",
        "    #: What dust makes of it: bit 1, dust stands on it",
        "    #: (``RedstoneWireBlock.canSurviveOn``: a sturdy top, or a hopper);",
        "    #: bit 2, it is a trapdoor, which dust climbs over where it cannot",
        "    #: stand on it. Dust climbs a block with either bit.",
        "    dust: int",
        "",
        "",
        "#: What a plain cube does, and what the table below assumes for every",
        "#: block it does not name: no signal, joins no dust, pushed and pulled,",
        "#: no block entity, breakable, not sticky, a rigid top, no random",
        "#: ticks, never lit by lava, the common friction, and dust stands on",
        "#: it.",
        "CUBE_MECHANICS = Mechanics(False, NO_SIGNAL, NO_SIGNAL, (False,) * 5,",
        f"                           False, {json.dumps(push[0])}, False, False, "
        f"False, True,",
        f"                           False, False, {CUBE_MECH[12]!r}, "
        f"{CUBE_MECH[13]})",
        "",
        "#: Every distinct set of six signals, in ``FACES`` order; index 0 is",
        "#: ``NO_SIGNAL``.",
        "_SIGNAL_SETS = (",
        *(f"    {found!r}," for found in signals),
        ")",
        "",
        "#: Block id -> (record, ((properties, record), ...)) as in ``_FACTS``,",
        "#: record being (source, weak, strong, connects, analog, push,",
        "#: block_entity, unbreakable, sticky, rigid, random_ticks,",
        "#: ignited_by_lava, friction, dust): weak and strong index",
        "#: ``_SIGNAL_SETS``, connects is a mask over ``WIRE_SIDES`` (bit ``i``",
        "#: for ``WIRE_SIDES[i]``) and push indexes ``PUSH_REACTIONS``. A block",
        "#: it does not name is ``CUBE_MECHANICS``.",
        "_MECH = {",
        *mech_rows,
        "}",
        "",
        "#: Blocks whose every state takes part in a machine as another's do.",
        "_MECH_LIKE = {",
        *mech_likes,
        "}",
        "",
        "#: Block id -> (value, ((properties, value), ...)) as in ``_FACTS``,",
        "#: for every block a comparator reads an analog signal from",
        "#: (``Mechanics.analog``): what ``getAnalogOutputSignal`` gives asked",
        "#: with no level at all, the 0 to 15 its state alone says, or",
        "#: ``WORLD`` where it read the world, which it shows by a",
        "#: ``NullPointerException`` naming the ``level`` it was not given. A",
        "#: block it does not name has no analog signal.",
        "_ANALOG = {",
        *analog_rows,
        "}",
        "",
        "#: Blocks a comparator reads exactly as another's states.",
        "_ANALOG_LIKE = {",
        *analog_likes,
        "}",
        "",
        "#: What a footing holds a block by, each a test of the neighbor on the",
        "#: side named, asked of the face it shows the block: ``full``, that",
        "#: face sturdy all over (``SupportType.FULL``); ``center``, sturdy at",
        "#: its middle (``CENTER``); ``center_stable``, the game's",
        "#: ``Block.canSupportCenter`` -- ``CENTER``, and never the underside",
        "#: of a block tagged ``unstable_bottom_center``; ``rigid``, its rim",
        "#: whole (``RIGID``); ``rigid_or_center``, either (a pressure",
        "#: plate's); ``solid``, ``isSolid``; ``any``, any block but air;",
        "#: ``dust``, what dust stands on (``Mechanics.dust`` bit 1); and ``#``",
        "#: a tag, the block in that tag. Two kinds that answer alike for every",
        "#: state the game has, on that face, are one rule there, and the first",
        "#: listed names it. A tag is a candidate only for a block whose own",
        "#: classes read it.",
        "FOOTING_KINDS = (",
        *(f"    {kind!r}," for kind in FOOTING_KINDS),
        ")",
        "#: Every distinct footing: ``()`` stands anywhere; a tuple of",
        "#: ``(side, kind)`` pairs, any one of which holds it; or ``unmodeled:``",
        "#: and why no rule here says. Index 0 is ``()``.",
        "_FOOTINGS = (",
        *(f"    {value!r}," for value in values),
        ")",
        "",
        "#: Block id -> (index into ``_FOOTINGS``, ((properties, index), ...)),",
        "#: as in ``_FACTS``. A block it does not name stands anywhere.",
        "_FOOT = {",
        *foot_rows,
        "}",
        "",
        "#: Blocks whose every state stands on what another's do.",
        "_FOOT_LIKE = {",
        *foot_likes,
        "}",
        "",
        "#: Block id -> (block entity type, slots), for every block that holds",
        "#: one: the type's path in the minecraft namespace, where every type",
        "#: the game has is (its id is made at the call, since most types are",
        "#: named as no block is), and how many slots it has as a",
        "#: ``Container``, -1 for none -- read off one the probe made, or,",
        "#: where none could be made, off the class its type makes -- or None",
        "#: for a Container none could be made of, or a type whose class no",
        "#: field names (``_SLOTS_UNKNOWN`` says why).",
        "_BLOCK_ENTITY = {",
        *(f"    {name!r}: ({kind.removeprefix('minecraft:')!r}, {slots!r}),"
          for name, (kind, slots) in sorted(machines.entities.items())),
        "}",
        "",
        "#: Block id -> why its block entity's slots are unknown.",
        "_SLOTS_UNKNOWN = {",
        *(f"    {name!r}: {why!r},"
          for name, why in sorted(machines.slots_unknown.items())),
        "}",
        "",
        "#: Block id -> the instrument a note block sounds over it",
        "#: (``state.instrument()``), for every block whose instrument is not",
        "#: the harp.",
        "_INSTRUMENT = {",
        *(f"    {name!r}: {instrument!r},"
          for name, instrument in sorted(machines.instruments.items())
          if instrument != "harp"),
        "}",
        "",
        "#: The instruments a note block sounds when their block is above it",
        "#: rather than below (``worksAboveNoteBlock``): the heads.",
        "_ABOVE_NOTE = frozenset((",
        *_names(machines.above_note_block),
        "))",
        "",
        "#: Every distinct chain of a block's classes by simple name, its own",
        "#: class first, up to and not including ``Block``.",
        "_CLASS_CHAINS = (",
        *(f"    {chain!r}," for chain in chains),
        ")",
        "",
        "#: Block id -> its chain, an index into ``_CLASS_CHAINS``. A block it",
        "#: does not name is a plain ``Block``.",
        "_CLASSES = {",
        *(f"    {name!r}: {index}," for name, index in chain_index.items()),
        "}",
        "",
        *_comment(
            "Every class of the game's whose bytecode asks for a signal -- "
            f"calls {_either(SIGNAL_METHODS)} on a ``SignalGetter``, a "
            "``Level`` among them: the default methods ``SignalGetter`` "
            "declares, which the probe reads off the class, and never a "
            "block state's own ``getSignal``, which is the emitter's answer "
            "and which an observer, a sculk sensor and a trapped chest each "
            "ask of themselves -- by binary name, found in the jar's own "
            "bytecode, so a game update that adds one fails by name."),
        "SIGNAL_READERS = (",
        *(f"    {reader!r}," for reader in machines.readers),
        ")",
    ]
    functions = [
        "",
        "#: Each ``connects`` mask, as the five answers it holds.",
        "_JOINS = tuple(tuple(bool(mask >> i & 1) for i in range(5))",
        "               for mask in range(32))",
        "#: The signal readers by simple name, as ``_CLASS_CHAINS`` names them.",
        '_READERS = frozenset(name.rpartition(".")[2].rpartition("$")[2]',
        "                     for name in SIGNAL_READERS)",
        "",
        "",
        "def mechanics(name: str, properties=None) -> Mechanics:",
        '    """How ``name[properties]`` takes part in a machine. Omitted',
        "    properties take their defaults, and a block the tables do not name",
        "    is ``CUBE_MECHANICS`` -- an id the game does not have included, as",
        '    :func:`facts` answers a cube for one; :func:`known` tells them apart."""',
        "    entry = _MECH.get(_MECH_LIKE.get(name, name))",
        "    if entry is None:",
        "        return CUBE_MECHANICS",
        "    props = None",
        "    if entry[1]:",
        "        props = default_properties(name)",
        "        props.update(properties or {})",
        "    (source, weak, strong, joins, analog, push, block_entity, unbreakable,",
        "     sticky, rigid, random_ticks, ignited, friction, dust) = _pick(entry, props)",
        "    return Mechanics(bool(source), _SIGNAL_SETS[weak], _SIGNAL_SETS[strong],",
        "                     _JOINS[joins], bool(analog), PUSH_REACTIONS[push],",
        "                     bool(block_entity), bool(unbreakable), bool(sticky),",
        "                     bool(rigid), bool(random_ticks), bool(ignited), friction,",
        "                     dust)",
        "",
        "",
        "def analog_of(name: str, properties=None) -> int | None:",
        '    """What a comparator reads of ``name[properties]`` where its state',
        "    alone says: the game's ``getAnalogOutputSignal`` asked with no",
        "    level at all -- 14 for a whole cake, a composter's level, 15 for an",
        "    end portal frame with an eye -- or ``WORLD`` where the game's",
        "    answer reads the world: a chest's contents, a lectern's book, a",
        "    copper bulb's own state read back from its cell. None for a block",
        "    no comparator reads an analog signal from (``Mechanics.analog``",
        "    false), an id the game does not have included. ``Level`` is a",
        "    class, so nothing can stand in for one as a getter that throws",
        "    stands in for the signals' world: the probe passes no level, and a",
        "    read of the world shows itself by the ``NullPointerException`` of",
        "    the null it reads, whose message must name the ``level`` it was",
        "    not given, or nothing is written. Omitted properties take their",
        '    defaults."""',
        "    entry = _ANALOG.get(_ANALOG_LIKE.get(name, name))",
        "    if entry is None:",
        "        return None",
        "    props = None",
        "    if entry[1]:",
        "        props = default_properties(name)",
        "        props.update(properties or {})",
        "    return _pick(entry, props)",
        "",
        "",
        "def footing(name: str, properties=None):",
        '    """What ``name[properties]`` stands on by the game\'s ``canSurvive``:',
        "    ``()`` anywhere; a tuple of ``(side, kind)`` pairs, the sides that",
        "    hold it in ``FACES`` order, any one of which holds it while its",
        "    neighbor there passes the ``kind`` (``FOOTING_KINDS``), asked of",
        "    the face it shows the block; or ``\"unmodeled:\"`` and why no rule",
        "    here says -- it reads the light, no one neighbor holds it, its",
        "    support is a particular block (a door's upper half: the same door",
        "    below it), or a rule none of the kinds is. Each neighbor is asked",
        "    as its state alone, with no block entity, so a shulker box counts",
        "    as closed and a moving piston as nothing.",
        "",
        "    It is ``canSurvive``'s rule and no other: a rule a block keeps in",
        "    ``neighborChanged`` or ``updateShape`` is outside it unless named.",
        "    Three are named, each unmodeled and saying so, the premise of each",
        "    read out of the jar's bytecode on every run, and the two in",
        "    ``updateShape`` asked of every state they name besides: an",
        "    ascending rail, which ``BaseRailBlock.neighborChanged`` also",
        "    removes without a rigid top on the side it climbs to; a bell",
        "    between two walls, which ``BellBlock.updateShape`` moves to the",
        "    wall left standing rather than breaking; and a nether portal,",
        "    which survives anywhere and which ``NetherPortalBlock.updateShape``",
        "    removes without a complete frame round it.",
        "",
        "    Every state with a modeled footing, ``()`` or sides, was updated",
        "    from each side in turn with nothing round it but the neighbor",
        "    found to hold it, and none came back another block but by these",
        "    rules of ``updateShape``'s, which a footing does not say: a lone",
        "    half of a bed breaks, a door's lower half or a tall plant's breaks",
        "    with no upper half over it, and an attached stem whose fruit is",
        "    gone becomes a plain stem. Unmodeled already for what holds them,",
        "    a door's upper half on another upper half, a pale moss carpet's",
        "    top layer with no wall beside it, and the lower half of a small",
        "    dripleaf or of tall seagrass are removed by ``updateShape`` as",
        "    well, and the body of weeping, twisting or cave vines, or of kelp,",
        "    becomes its head where the plant ends. Glow lichen, a sculk vein",
        "    and a resin clump (``MultifaceBlock``) drop a face that loses its",
        "    support in ``updateShape`` rather than breaking, so where their",
        "    states read \"no lone neighbor holds it\" that is ``canSurvive``'s",
        "    answer, which refuses the whole state at its first unsupported",
        "    face. Sand, gravel, an anvil and every other block of",
        "    ``block_registry.FALLS`` but the two speleothems stand anywhere by",
        "    ``canSurvive`` and fall, on the tick a shape update schedules,",
        "    where the cell under them is free, which no footing says.",
        "",
        "    Held to the game over every lone neighbor the game has (one",
        "    representative of each block and set of sides), or over one",
        "    neighbor of each support signature with the block's own (every",
        "    other state): its own states, and the blocks its classes name or",
        "    read in a tag. One more neighbor is tried beside a support, and a",
        "    rule that reaches past the six neighbors is not looked for. Omitted",
        "    properties take their defaults, and a block the tables do not name",
        "    stands anywhere -- an id the game does not have included, as a",
        '    cube would."""',
        "    entry = _FOOT.get(_FOOT_LIKE.get(name, name))",
        "    if entry is None:",
        "        return ()",
        "    props = None",
        "    if entry[1]:",
        "        props = default_properties(name)",
        "        props.update(properties or {})",
        "    return _FOOTINGS[_pick(entry, props)]",
        "",
        "",
        "def block_entity_of(name: str) -> tuple | None:",
        '    """``(type id, slots)`` for the block entity ``name`` holds, or None',
        "    for a block that holds none, an id the game does not have included.",
        "    ``slots`` is how many a ``Container`` has, or -1 for one that is no",
        "    ``Container`` -- read off the class its type makes where the probe",
        "    could make none -- and None for a Container the probe could not",
        '    make, or a type whose class it could not find (``_SLOTS_UNKNOWN``)."""',
        "    found = _BLOCK_ENTITY.get(name)",
        "    if found is None:",
        "        return None",
        '    return ("minecraft:" + found[0], found[1])',
        "",
        "",
        "def classes_of(name: str) -> tuple:",
        '    """The classes ``name``\'s block is an instance of, by simple name,',
        "    its own first, up to and not including ``Block``: ``()`` for a plain",
        '    block, and for an id the game does not have."""',
        "    index = _CLASSES.get(name)",
        "    return () if index is None else _CLASS_CHAINS[index]",
        "",
        "",
        "def family_of(name: str) -> str | None:",
        '    """The nearest of ``name``\'s classes that reads a signal',
        "    (``SIGNAL_READERS``) -- ``DiodeBlock`` for a repeater -- or None",
        "    for a block none of whose classes does: an observer, which gives",
        "    a signal and reads none, among them. A reader in the block's",
        "    block entity is not among its classes, so the calibrated sculk",
        '    sensor, whose input its block entity reads, gives None too."""',
        "    return next((simple for simple in classes_of(name)",
        "                 if simple in _READERS), None)",
        "",
        "",
        "def instrument_of(name: str) -> str:",
        '    """The instrument a note block sounds over ``name``',
        "    (``getSerializedName``); the harp for a block the table does not",
        "    name -- an id the game does not have included, which it loads as",
        '    air, whose instrument the harp is."""',
        '    return _INSTRUMENT.get(name, "harp")',
        "",
        "",
        "def works_above_note_block(name: str) -> bool:",
        '    """Whether a note block sounds ``name``\'s instrument with ``name``',
        "    above it rather than below (``worksAboveNoteBlock``): the heads.\"\"\"",
        "    return instrument_of(name) in _ABOVE_NOTE",
        "",
    ]

    alone = collections.Counter(row[2] for row in footing)
    reasons = collections.Counter(row[3] for row in footing
                                  if isinstance(row[3], str))
    kinds = collections.Counter(kind for row in footing
                                if not isinstance(row[3], str)
                                for _, kind in row[3])
    summary = {
        "states": len(mech), "fragile": alone[0], "alone": alone[1],
        "read_alone": alone[-1],
        "anywhere": sum(1 for row in footing if row[3] == ()),
        "modeled": sum(1 for row in footing
                       if row[3] and not isinstance(row[3], str)),
        "unmodeled": sum(reasons.values()), "reasons": reasons.most_common(),
        "kinds": kinds.most_common(), "world_signal": world,
        "readers": len(machines.readers), "scanned": machines.scanned,
        "sticky": sum(1 for _, _, record in mech if record.sticky),
        "signal_sets": len(signals), "footings": len(values),
        "mech_listed": len(mech_rows) + len(mech_likes),
        "foot_listed": len(foot_rows) + len(foot_likes),
        "entities": len(machines.entities),
        "slots_unknown": sorted(machines.slots_unknown),
        "chains": len(chains),
        "analog_blocks": len(analog_groups),
        "analog_world": sorted(name for name, group in analog_groups.items()
                               if any(row[2] == WORLD for row in group)),
        "analog_alone": sorted(name for name, group in analog_groups.items()
                               if any(row[2] != WORLD for row in group)),
        "analog_states": collections.Counter(
            "world" if value == WORLD else "alone"
            for _, _, value in machines.analog if value is not None),
    }
    return MachineText(fixture, tables, functions, summary)


FACTS_OUT = os.path.join(REPO_ROOT, "heaton_voxel", "craft", "block_facts.py")
#: Every face sturdy both ways, solid, conducting, dark and opaque, a floor
#: a monster stands on and no room for one, closing no face to light by its
#: shape: a plain cube, and what the run-time table assumes for any block it
#: does not list.
CUBE = (63, 63, 1, 1, 0, 15, 1, 0, 0)


def _names(names) -> list[str]:
    return [f"    {name!r}," for name in sorted(names)]


def _table_rows(by_block: dict, fields, cube: tuple, faces: dict,
                collision: dict | None = None) -> tuple[list[str], list[str]]:
    """``(rows, likes)``: the run-time table of ``fields`` for every block
    whose states are not all ``cube``, each as its commonest record and the
    exceptions, and each block that reads exactly as an earlier one as a
    pointer to it."""
    rows, likes, seen = [], [], {}
    for name in sorted(by_block):
        group = by_block[name]
        records = _records(group, fields, faces, collision)
        counts = collections.Counter(records)
        default = max(sorted(counts), key=lambda r: counts[r])
        exceptions = _exceptions(group, records, default)
        if default == cube and not exceptions:
            continue
        excepted = tuple((tuple(sorted(when.items())), tuple(record))
                         for when, record in exceptions)
        text = f"({default!r}, {excepted!r})"
        if text in seen:
            likes.append(f"    {name!r}: {seen[text]!r},")
        else:
            seen[text] = name
            rows.append(f"    {name!r}: {text},")
    return rows, likes


def compose_facts(states, game: str, data_version: int, faces: dict,
                  masks: list, face_sets: list, collision: dict,
                  collision_masks: list, collision_sets: list,
                  machine: MachineText) -> tuple[str, int, int]:
    """The text of the run-time facts table: every block that is not a
    plain cube, plus heightmap membership and fluid; beside it the table of
    how water moves through every block that is not a plain cube to water;
    and after those, in tables of their own, the machine facts
    (:func:`compose_machines`). Returns the text and how many blocks each
    of the first two lists."""
    by_block: dict[str, list] = {}
    for state in states:
        by_block.setdefault(state[0], []).append(state)
    rows, likes = _table_rows(by_block, FACTS, CUBE, faces)
    # A plain cube to water: nothing enters it, it holds nothing, and its
    # collision is a wall on every face.
    cube_flow = (0, 0, 0, collision[(FULL_FACE,) * 6])
    flow_rows, flow_likes = _table_rows(by_block, FLOW, cube_flow, faces,
                                        collision)
    membership = {name: group[0][2].heightmap for name, group in by_block.items()}
    lines = [
        '"""How each block state holds, powers, lights and spawns, from the game. GENERATED.',
        "",
        f"Written by tools/probe_block_shapes.py from Minecraft {game} (DataVersion",
        f"{data_version}). Regenerate rather than edit.",
        "",
        "Every block the game keeps attached to another -- a button, a torch, a",
        "ladder, a lantern, a sign -- is kept only while the face it hangs on",
        "is sturdy enough, and an iron door opens only when a powered *conductor*",
        "touches it. :func:`facts` answers both, state by state, from the",
        "game's own ``isFaceSturdy``, ``isSolid`` and ``isRedstoneConductor``,",
        "and gives the ``getLightEmission`` and ``getLightDampening`` the light",
        "simulation runs on, the faces a shape closes to light",
        "(``LightEngine.getOcclusionShape``), whether a monster can stand on",
        "the state (``isValidSpawn``), and whether the state passes the game's",
        "per-cell test of room to spawn in (``isValidEmptySpawnBlock``; the",
        "mob's box must also clear collision, which no one state answers).",
        "",
        "It also says how water moves through the state, as the game's",
        "``FlowingFluid`` asks: whether water can enter the cell at all",
        "(``canHoldAnyFluid``: a ``LiquidBlockContainer``, or a block tagged",
        "``washed_away_by_fluids`` -- air, plants, torches, rails, carpets, snow",
        "layers, and water and lava themselves), whether the state is such a",
        "container and takes a water source (``canPlaceLiquid``; none takes a",
        "flowing one), and the faces of its collision shape that water's wall",
        "test sees (``canPassThroughWall``, held to the game for every pair of",
        "distinct collision shapes when this table was written).",
        "",
        "Beside them: whether a motion-blocking heightmap counts a block",
        "(:func:`in_heightmap`, by block, as the game's tags are), whether a",
        "state holds fluid (:func:`holds_fluid`) and whether it holds water",
        "(:func:`holds_water`), and whether the game has the",
        "block at all (:func:`known`) -- for an id it has never heard of",
        ":func:`facts` answers a cube, the safe guess for a wall, while the",
        "game loads that id as air.",
        "",
        "And how each state takes part in a redstone machine, in tables of",
        "their own after those, so that none of theirs moves: :func:`mechanics`",
        "-- the signal it gives each way, asked through a getter that throws",
        "on any read of the world, so a signal that reads its surroundings",
        "(dust, a comparator, a trapped chest) is ``WORLD`` and never a guess;",
        "whether dust joins it; whether a comparator reads it; how a piston",
        "treats it; whether it holds a block entity, cannot be broken, is",
        "sticky, takes random ticks, catches fire from lava; its friction and",
        "rigid top; what dust makes of it -- :func:`analog_of`, what a",
        "comparator reads of it where its state alone says (``WORLD`` where",
        "the game's answer reads the world), and :func:`footing`, what it",
        "stands on, by its own ``canSurvive`` held to the game neighbor by",
        "neighbor, or ``unmodeled:`` and why. Per block,",
        ":func:`block_entity_of` (its block entity's type and slots),",
        ":func:`classes_of` and :func:`family_of` (its classes, and the",
        "nearest that reads a signal, from the classes the jar's bytecode",
        "shows reading one), :func:`instrument_of` and",
        ":func:`works_above_note_block`. An id the game does not have answers",
        "as a plain cube would, as :func:`facts` does.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from typing import NamedTuple",
        "",
        "from ..block_defaults import BLOCK_DEFAULTS, default_properties",
        "from .block_registry import BLOCK_IDS, FLUIDS, WATER_FLUIDS",
        "",
        f'GAME_VERSION = "{game}"',
        f"DATA_VERSION = {data_version}",
        "",
        "#: Face order of every mask: bit ``i`` is ``FACES[i]``.",
        'FACES = ("down", "up", "north", "south", "west", "east")',
        "",
        "#: A face closed to light all over. A face mask is 256 bits on the",
        "#: face's plane: bit ``u * 16 + v`` is the sixteenth",
        "#: ``[u, u+1) x [v, v+1)``, ``(u, v)`` being ``(y, z)`` on a west or",
        "#: east face, ``(x, z)`` on a down or up face and ``(x, y)`` on a north",
        "#: or south one. Two neighbors close the face between them exactly",
        "#: when their two masks together are this (``Shapes.faceShapeOccludes``,",
        "#: checked against the game pair by pair when this table was written).",
        "FULL_FACE = (1 << 256) - 1",
        "#: What a block that does not occlude by its shape shows each side: a",
        "#: full opaque cube stops light by its dampening instead.",
        "NO_FACES = (0, 0, 0, 0, 0, 0)",
        "#: What a full cube's collision shows water each side: a wall all over.",
        "#: The collision masks are laid out as the light masks are, and two",
        "#: neighbors let water between them exactly when their two masks",
        "#: together are not ``FULL_FACE`` (``FlowingFluid.canPassThroughWall``,",
        "#: checked against the game for every pair of distinct collision",
        "#: shapes when this table was written).",
        "FULL_FACES = (FULL_FACE,) * 6",
        "",
        "",
        "class Facts(NamedTuple):",
        '    """How a block state holds, powers, lights, spawns and takes water."""',
        "",
        "    #: Faces sturdy enough for anything (``SupportType.FULL``), as a mask.",
        "    sturdy: int",
        "    #: Faces sturdy at their center (``SupportType.CENTER``): a torch's",
        "    #: or a lantern's footing, as a mask.",
        "    center: int",
        "    #: What a sign needs to stand on or hang from.",
        "    solid: bool",
        "    #: Whether power reaching it passes on to its neighbors.",
        "    conductor: bool",
        "    #: Block light it gives off.",
        "    emission: int",
        "    #: What it costs light to cross, before the floor of one per step.",
        "    dampening: int",
        "    #: Whether a monster can stand on it: ``isValidSpawn`` for a zombie,",
        "    #: or for a wither skeleton, the fire-immune rule (magma).",
        "    spawn_floor: bool = True",
        "    #: Whether it passes the game's per-cell test of room to spawn in:",
        "    #: ``isValidEmptySpawnBlock`` for a zombie -- not a full collision",
        "    #: cube, no fluid, no signal source, nothing tagged",
        "    #: ``prevent_mob_spawning_inside``, nothing that burns or hurts (a",
        "    #: wither rose, a berry bush, a cactus, powder snow). A monster needs",
        "    #: it in its feet cell and the cell above. It is not the whole test:",
        "    #: the game then also needs the mob's box clear of collision",
        "    #: (``noCollision`` on ``getSpawnAABB``), which this does not answer,",
        "    #: so a fence, a wall, a chest or a bottom slab passes.",
        "    spawn_space: bool = False",
        "    #: The faces its shape closes to light, one mask per face in ``FACES``",
        "    #: order (see ``FULL_FACE``).",
        "    faces: tuple = NO_FACES",
        "    #: Whether water can enter the cell at all (``canHoldAnyFluid``): a",
        "    #: container, or a block tagged ``washed_away_by_fluids`` -- which",
        "    #: holds water and lava themselves, so a flow's neighbor enters too.",
        "    enters: bool = False",
        "    #: Whether it is a ``LiquidBlockContainer``: water reaching it",
        "    #: waterlogs it, where it takes what reaches it, and never washes it",
        "    #: away.",
        "    container: bool = False",
        "    #: Whether, a container, it takes a water source (``canPlaceLiquid``",
        "    #: for ``Fluids.WATER``): a bottom slab does and a double one does",
        "    #: not. No container takes flowing water.",
        "    takes_source: bool = False",
        "    #: The faces of its collision shape that water's wall test sees, one",
        "    #: mask per face in ``FACES`` order (see ``FULL_FACES``), as",
        "    #: ``Shapes.mergedFaceOccludes`` cuts them: the layer of the shape's",
        "    #: grid nearest a face it ends on, and nothing on a face it stops",
        "    #: short of or runs past -- a fence's top. A sixteenth counts only",
        "    #: where the shape covers it whole (a chain stands on thirty-seconds),",
        "    #: and a shape the game offsets by position (bamboo, pointed",
        "    #: dripstone) is read at the origin.",
        "    collision: tuple = FULL_FACES",
        "",
        "    def holds(self, face: str, *, center: bool = False) -> bool:",
        '        """Whether ``face`` is sturdy, fully or (``center=True``) at its middle."""',
        "        return bool((self.center if center else self.sturdy)",
        "                    >> FACES.index(face) & 1)",
        "",
        "",
        "#: A plain cube: every block the table below does not name.",
        f"CUBE = Facts({CUBE[0]}, {CUBE[1]}, True, True, {CUBE[4]}, {CUBE[5]}, "
        f"True, False, NO_FACES)",
        "",
        "#: Every distinct face mask; index 0 is the empty face.",
        "_MASKS = (",
        *(f"    {mask:#x}," for mask in masks),
        ")",
        "",
        "#: Every distinct set of six faces, in ``FACES`` order; index 0 closes",
        "#: nothing.",
        "_FACE_SETS = tuple(tuple(_MASKS[i] for i in faces) for faces in (",
        *(f"    {faces!r}," for faces in face_sets),
        "))",
        "",
        "#: Block id -> (record, ((properties, record), ...)), record being",
        "#: (sturdy, center, solid, conductor, emission, dampening, spawn_floor,",
        "#: spawn_space, index into _FACE_SETS). The first matching exception",
        "#: wins.",
        "_FACTS = {",
        *rows,
        "}",
        "",
        "#: Blocks whose every state holds things exactly as another block's do.",
        "_LIKE = {",
        *likes,
        "}",
        "",
        "#: Blocks no motion-blocking heightmap counts: in neither",
        "#: ``blocks_motion_in_heightmap`` tag.",
        "_NOT_IN_HEIGHTMAP = frozenset((",
        *_names(n for n, where in membership.items() if where == "none"),
        "))",
        "",
        "#: Blocks only MOTION_BLOCKING counts, and MOTION_BLOCKING_NO_LEAVES",
        "#: does not.",
        "_LEAVES = frozenset((",
        *_names(n for n, where in membership.items() if where == "leaves"),
        "))",
        "",
        "#: Every distinct collision face mask; index 0 is the empty face.",
        "_COLLISION_MASKS = (",
        *(f"    {mask:#x}," for mask in collision_masks),
        ")",
        "",
        "#: Every distinct set of six collision faces, in ``FACES`` order; index",
        "#: 0 shows water nothing.",
        "_COLLISION_SETS = tuple(tuple(_COLLISION_MASKS[i] for i in faces)",
        "                        for faces in (",
        *(f"    {faces!r}," for faces in collision_sets),
        "))",
        "",
        "#: Block id -> (record, ((properties, record), ...)) as in ``_FACTS``,",
        "#: record being (enters, container, takes_source, index into",
        "#: _COLLISION_SETS), for every block that is not a plain cube to water:",
        "#: a block it does not name lets nothing in and is a wall all over.",
        "_FLOW = {",
        *flow_rows,
        "}",
        "",
        "#: Blocks water moves through exactly as another block's states let it.",
        "_FLOW_LIKE = {",
        *flow_likes,
        "}",
        "",
        *machine.tables,
        "",
        "",
        "def _pick(entry, props) -> tuple:",
        '    """The record ``entry`` gives a state with ``props``: its first',
        '    matching exception\'s, or its commonest."""',
        "    record, exceptions = entry",
        "    for when, found in exceptions:",
        "        if all(props.get(key) == value for key, value in when):",
        "            return found",
        "    return record",
        "",
        "",
        "def facts(name: str, properties=None) -> Facts:",
        '    """What the game says about ``name[properties]``. Omitted properties',
        '    take their defaults, and a block the tables do not name is a cube."""',
        "    entry = _FACTS.get(_LIKE.get(name, name))",
        "    flow = _FLOW.get(_FLOW_LIKE.get(name, name))",
        "    if entry is None and flow is None:",
        "        return CUBE",
        "    props = None",
        "    if (entry is not None and entry[1]) or (flow is not None and flow[1]):",
        "        props = default_properties(name)",
        "        props.update(properties or {})",
        "    if entry is None:",
        "        held = CUBE[:9]",
        "    else:",
        "        (sturdy, center, solid, conductor, emission, dampening, spawn_floor,",
        "         spawn_space, faces) = _pick(entry, props)",
        "        held = (sturdy, center, bool(solid), bool(conductor), emission,",
        "                dampening, bool(spawn_floor), bool(spawn_space),",
        "                _FACE_SETS[faces])",
        "    if flow is None:",
        "        return Facts(*held)",
        "    enters, container, takes_source, collision = _pick(flow, props)",
        "    return Facts(*held, bool(enters), bool(container), bool(takes_source),",
        "                 _COLLISION_SETS[collision])",
        "",
        "",
        "def in_heightmap(name: str, *, leaves: bool = True) -> bool:",
        '    """Whether a motion-blocking heightmap stops at ``name``: the game\'s',
        "    ``blocks_motion_in_heightmap`` tag (MOTION_BLOCKING, and alone",
        "    OCEAN_FLOOR), or with ``leaves=False``",
        "    ``blocks_motion_in_heightmap_no_leaves``",
        "    (MOTION_BLOCKING_NO_LEAVES). By block, not by state: the tags name",
        "    blocks. Fluid is the caller's to add, as the game adds it -- the two",
        "    motion-blocking maps also stop at any state that holds fluid",
        "    (:func:`holds_fluid`). A block the game has never heard of counts,",
        '    so the unknown is solid."""',
        "    if name in _NOT_IN_HEIGHTMAP:",
        "        return False",
        "    return leaves or name not in _LEAVES",
        "",
        "",
        "def holds_fluid(name: str, properties=None) -> bool:",
        '    """Whether ``name[properties]`` holds water or lava: a block every',
        "    state of which is fluid (``FLUIDS``: water, lava, a bubble column,",
        "    kelp, seagrass), or a waterlogged state. An omitted ``waterlogged``",
        "    takes the block's default, so a bare sea pickle or coral is wet, as",
        "    the game reads it. A block with no ``waterlogged`` property never is,",
        "    whatever the properties say, and neither is one the game has never",
        '    heard of."""',
        "    if name in FLUIDS:",
        "        return True",
        "    defaults = BLOCK_DEFAULTS.get(name)",
        '    if not defaults or "waterlogged" not in defaults:',
        "        return False",
        '    value = (properties or {}).get("waterlogged", defaults["waterlogged"])',
        '    return value == "true"',
        "",
        "",
        "def holds_water(name: str, properties=None) -> bool:",
        '    """Whether ``name[properties]`` holds water: a block every state of',
        "    which does (``WATER_FLUIDS``: water, a bubble column, kelp, seagrass),",
        "    or a waterlogged state, an omitted ``waterlogged`` taking the block's",
        "    default as in :func:`holds_fluid`, so a bare sea pickle is wet. Water",
        "    at any level counts, a flow as much as a source -- the game's",
        "    ``#water`` fluid tag -- and lava never does, which :func:`holds_fluid`",
        '    counts besides."""',
        "    return name in WATER_FLUIDS or (name not in FLUIDS",
        "                                    and holds_fluid(name, properties))",
        "",
        "",
        "def known(name: str) -> bool:",
        '    """Whether the game has a block called ``name``. :func:`facts` answers',
        "    a cube for an id it does not know, the safe guess for a wall, and the",
        "    game loads that id as air; a caller who must tell the two apart asks",
        '    this."""',
        "    return name in BLOCK_IDS",
        "",
        *machine.functions,
    ]
    return ("\n".join(lines), len(rows) + len(likes),
            len(flow_rows) + len(flow_likes))


REGISTRY_OUT = os.path.join(REPO_ROOT, "heaton_voxel", "craft", "block_registry.py")


def _domain(values) -> tuple[str, ...]:
    """A property's values ascending: as numbers when every one is a number."""
    if all(value.isdigit() for value in values):
        return tuple(sorted(values, key=int))
    return tuple(sorted(values))


def compose_registry(states, game: str, data_version: int, fluids: frozenset,
                     waters: frozenset) -> tuple[str, int, int, int]:
    """The text of the block registry: every block id, its property
    domains, what falls and what is always fluid, and always water.
    Returns ``(text, blocks, with properties, distinct property sets)``."""
    domains: dict[str, dict[str, set]] = {}
    falls = set()
    for name, properties, shape in states:
        block = domains.setdefault(name, {})
        for key, value in properties.items():
            block.setdefault(key, set()).add(value)
        if shape.falls:
            falls.add(name)
    chosen = {name: tuple((key, _domain(values))
                          for key, values in sorted(block.items()))
              for name, block in domains.items()}
    sets = sorted(set(chosen.values()))
    where = {properties: i for i, properties in enumerate(sets)}
    with_properties = sum(1 for properties in chosen.values() if properties)
    lines = [
        '"""Every block the game has, and the values its properties take. GENERATED.',
        "",
        f"Written by tools/probe_block_shapes.py from Minecraft {game} (DataVersion",
        f"{data_version}): {len(chosen)} blocks, {with_properties} of them with "
        f"properties, in {len(sets) - 1}",
        "distinct sets. Regenerate rather than edit.",
        "",
        "The game does not refuse a block it does not have: it loads the id as",
        "air, logs a line nobody reads, and writes the air back. A property the",
        "block does not take, or a value outside one, it drops the same way. This",
        "is the list it checks them against. :func:`properties_of` answers None",
        "for an id the game does not have and an empty dict for a block with no",
        "properties, so the two never look alike. The judged tier's; the lower",
        "tier writes whatever it is given, by design.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        f'GAME_VERSION = "{game}"',
        f"DATA_VERSION = {data_version}",
        "",
        "#: Every distinct property set, ``((property, (value, ...)), ...)``: the",
        "#: properties in name order, the values ascending, as numbers where",
        "#: every value is one. Index 0 is the block with none.",
        "_SETS: tuple[tuple[tuple[str, tuple[str, ...]], ...], ...] = (",
        *(f"    {properties!r}," for properties in sets),
        ")",
        "",
        "#: Block id -> its property set, an index into ``_SETS``.",
        "_BLOCKS: dict[str, int] = {",
        *(f"    {name!r}: {where[chosen[name]]}," for name in sorted(chosen)),
        "}",
        "",
        "#: Every block id the game has.",
        "BLOCK_IDS = frozenset(_BLOCKS)",
        "",
        "#: Blocks that fall when nothing holds them up: the game's ``Fallable``.",
        "FALLS = frozenset((",
        *_names(falls),
        "))",
        "",
        "#: Blocks every state of which holds fluid. Any other state holds",
        "#: fluid exactly when it is waterlogged.",
        "FLUIDS = frozenset((",
        *_names(fluids),
        "))",
        "",
        "#: Blocks every state of which holds water: the ``FLUIDS`` that are",
        "#: not lava, whose fluid is the game's ``#water`` at every level. Any",
        "#: other state holds water exactly when it is waterlogged.",
        "WATER_FLUIDS = frozenset((",
        *_names(waters),
        "))",
        "",
        "",
        "def properties_of(name: str) -> dict[str, tuple[str, ...]] | None:",
        '    """Each property ``name`` takes, in name order, and the values it may',
        "    hold; ``{}`` for a block with none, and None for an id the game does",
        '    not have."""',
        "    index = _BLOCKS.get(name)",
        "    return None if index is None else dict(_SETS[index])",
        "",
    ]
    if sets[0] != ():
        raise SystemExit("every block has properties; _SETS[0] is not empty")
    return "\n".join(lines), len(chosen), with_properties, len(sets) - 1


# --------------------------------------------------------------------------
# Nothing written unless the old tables come out as they stand
# --------------------------------------------------------------------------

def top_level(text: str) -> list[str]:
    """Each top-level statement of a module's source but its docstring, in
    order, as the text it stands on: its own lines and every line above it
    back to the statement before -- the comments that say what it is --
    blank lines trimmed at both ends."""
    tree = ast.parse(text)
    lines = text.split("\n")
    body = tree.body
    start = 0
    if (body and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        start = body[0].end_lineno
        body = body[1:]
    found = []
    for node in body:
        segment = lines[start:node.end_lineno]
        while segment and not segment[0].strip():
            segment.pop(0)
        while segment and not segment[-1].strip():
            segment.pop()
        found.append("\n".join(segment))
        start = node.end_lineno
    return found


def bindings(text: str) -> collections.Counter:
    """How many times a module's source binds each name at its top level,
    as the module runs when imported: an assignment -- plain, annotated or
    augmented -- a deletion, a ``for``, ``with`` or ``except`` target, a
    walrus, a match capture, an import, a def or a class, inside an
    ``if``, a loop, a ``with``, a ``try`` or a ``match`` as much as bare,
    and in what the module evaluates as it makes a def, a class or a
    lambda: decorators, bases and keywords, defaults and, for a def, its
    annotations. Nothing in the body of a def, a class or a lambda is
    counted, each being a scope of its own. A comprehension's own targets
    are its own too, but a walrus in one binds its name in the scope round
    the comprehension (PEP 572), the module's, and is counted. Raises
    ValueError on what binds names no reader can count: ``import *``, and
    a ``global`` or ``nonlocal`` statement anywhere in the module, since a
    function that holds one can rebind a name of the module's whenever it
    is called. What changes a table without binding a name -- a subscript
    store, a method that mutates, ``globals()`` -- is no binding, and the
    readback of what the composed tables answer
    (:func:`check_round_trip`) is what holds the tables against it."""
    counts: collections.Counter = collections.Counter()
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            raise ValueError(f"a {type(node).__name__.lower()} statement "
                             f"({', '.join(node.names)}) binds names no reader "
                             f"can count")

    def visit(node, comprehension: bool) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            counts[node.name] += 1
            outside = list(node.decorator_list)
            if isinstance(node, ast.ClassDef):
                outside += [*node.bases, *node.keywords]
            else:
                arguments = node.args
                outside += [*arguments.defaults,
                            *(d for d in arguments.kw_defaults if d)]
                outside += [arg.annotation for arg in (
                    *arguments.posonlyargs, *arguments.args,
                    *arguments.kwonlyargs, arguments.vararg, arguments.kwarg)
                    if arg is not None and arg.annotation is not None]
                if node.returns is not None:
                    outside.append(node.returns)
            for child in outside:
                visit(child, comprehension)
            return
        if isinstance(node, ast.Lambda):
            for child in (*node.args.defaults,
                          *(d for d in node.args.kw_defaults if d)):
                visit(child, comprehension)
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp,
                             ast.GeneratorExp)):
            for child in ast.iter_child_nodes(node):
                visit(child, True)
            return
        if isinstance(node, ast.comprehension):
            # Its target is the comprehension's own name.
            visit(node.iter, comprehension)
            for condition in node.ifs:
                visit(condition, comprehension)
            return
        if isinstance(node, ast.NamedExpr):
            counts[node.target.id] += 1
            visit(node.value, comprehension)
            return
        if comprehension:
            # Within a comprehension, only a walrus binds the module's name.
            for child in ast.iter_child_nodes(node):
                visit(child, True)
            return
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.name == "*":
                    raise ValueError("import * binds names no reader can count")
                counts[(alias.asname or alias.name).split(".")[0]] += 1
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx,
                                                     (ast.Store, ast.Del)):
            counts[node.id] += 1
        elif isinstance(node, ast.ExceptHandler) and node.name:
            counts[node.name] += 1
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            counts[node.name] += 1
        elif isinstance(node, ast.MatchMapping) and node.rest:
            counts[node.rest] += 1
        for child in ast.iter_child_nodes(node):
            visit(child, False)

    for statement in tree.body:
        visit(statement, False)
    return counts


def _statement_name(statement: str) -> str:
    """What a top-level statement binds, or its first line of code."""
    try:
        names = sorted(bindings(statement))
    except ValueError:
        names = []
    if names:
        return ", ".join(names)
    return next((line for line in statement.split("\n")
                 if line.strip() and not line.lstrip().startswith("#")),
                statement)


def changed_tables(old: str, new: str) -> list[str]:
    """What ``new`` does not keep of ``old``: each top-level statement of
    ``old`` but its docstring (:func:`top_level`) that ``new`` does not
    hold verbatim among its own, comments and all, in the order ``old``
    has them -- named by what it binds, or by its first line of code --
    and each name ``old`` binds (:func:`bindings`) that ``new`` binds other
    than exactly once, or the bindings of either, where no reader can
    count them. The names held are ``old``'s own: whatever a run wrote,
    the next run for the same game keeps, so a new fact goes in a table of
    its own."""
    kept = top_level(new)
    changed = []
    at = 0
    for statement in top_level(old):
        try:
            at = kept.index(statement, at) + 1
        except ValueError:
            changed.append(_statement_name(statement))
    try:
        before, after = bindings(old), bindings(new)
    except ValueError as error:
        return changed + [f"the names bound: {error}"]
    changed += [f"{name} bound {after[name]} times"
                for name in sorted(before) if after[name] != 1]
    return changed


def fixture_sections(text: str) -> dict[str, list[str]]:
    """The fixture's top-level sections, by key, each as the lines it is
    written on, in the order written."""
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.split("\n"):
        match = re.match(r' "([a-z_]+)":', line)
        if match:
            current = match.group(1)
            sections[current] = []
        if current is not None and line not in ("}", ""):
            sections[current].append(line)
    return sections


def changed_sections(old: str, new: str) -> list[str]:
    """The sections of the old fixture the new one does not keep byte for
    byte, in the same order, with ``blocks`` still last and the file ending
    as it did: every line of each, but that ``tags`` may gain tags after
    the ones it held (its last old line then gaining a comma). New sections
    may come anywhere before ``blocks``."""
    before, after = fixture_sections(old), fixture_sections(new)
    changed = []
    kept = [key for key in after if key in before]
    if kept != list(before) or list(after)[-1:] != ["blocks"]:
        changed.append("the order of the sections")
    for key, lines in before.items():
        found = after.get(key)
        if key == "tags" and found is not None and len(found) >= len(lines):
            head, last = lines[:-2], lines[-2]
            if (found[:len(head)] == head and found[len(head)] == last + ","
                    or found[:len(lines) - 1] == lines[:-1]) \
                    and found[-1] == lines[-1]:
                continue
        if found != lines:
            changed.append(key)
    if not new.endswith(" }\n}\n") or not old.endswith(" }\n}\n"):
        changed.append("the end of the file")
    return changed


#: The package the composed modules are made in, beside the lower tier, so
#: that ``block_facts``' import of its sibling registry finds the composed
#: one and its import of ``block_defaults`` the lower tier's, and nothing
#: of craft -- whose modules import the tables being replaced -- is run.
COMPOSED = "heaton_voxel._composed"


def composed_facts(facts_text: str, registry_text: str):
    """``block_facts`` made from its composed source, importing the
    composed ``block_registry`` as its sibling, as the written pair will."""
    stub = types.ModuleType(COMPOSED)
    stub.__path__ = []
    registry = types.ModuleType(f"{COMPOSED}.block_registry")
    registry.__package__ = COMPOSED
    exec(compile(registry_text, "<composed block_registry>", "exec"),
         registry.__dict__)
    names = (COMPOSED, registry.__name__)
    saved = {name: sys.modules.get(name) for name in names}
    sys.modules.update({COMPOSED: stub, registry.__name__: registry})
    try:
        facts = types.ModuleType(f"{COMPOSED}.block_facts")
        facts.__package__ = COMPOSED
        exec(compile(facts_text, "<composed block_facts>", "exec"),
             facts.__dict__)
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    return facts


#: How ``block_facts.py`` and ``block_registry.py`` say which game they
#: were written from: the line the generator writes, and no other.
GAME_LINE = re.compile(r'^GAME_VERSION = "([^"]*)"$', re.M)


def _read(path: str) -> str | None:
    """A file's text, or None where there is no file."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def written_from(text: str | None) -> str | None:
    """The game a generated module says it was written from (its
    ``GAME_VERSION`` line, as the generator writes it), or None for no
    file or no such line."""
    match = None if text is None else GAME_LINE.search(text)
    return None if match is None else match.group(1)


def fixture_game(text: str | None) -> str | None:
    """The game the fixture says it was written from (its ``"game"``), or
    None for no file, a file that is no JSON object or one with no game."""
    try:
        found = json.loads(text).get("game") if text is not None else None
    except (ValueError, AttributeError):
        return None
    return found if isinstance(found, str) else None


def check_unchanged(game: str, composed_fixture: str, fixture_text: str,
                    facts_text: str, registry_text: str) -> bool:
    """Refuse, when ``game`` is the one the tables were last written from,
    a composition that does not keep every old table byte for byte:
    ``block_registry.py`` whole; every top-level statement of
    ``block_facts.py`` but its docstring, comments and all, in its order,
    with each name it binds bound exactly once (:func:`changed_tables`);
    and every section of the fixture (:func:`changed_sections`), whose
    states and old tags must also read back as they did; a file missing is
    a change like any other. ``composed_fixture`` is the composed
    fixture's path. Returns whether the check ran.

    Which game the tables were written from is ``block_facts.py``'s
    ``GAME_VERSION`` line, and there are three cases. It names ``game``:
    the check runs. It names another game: nothing is held and this
    returns False, since a run for another game rewrites the tables, which
    is the point of it -- and since ``main`` renames ``block_facts.py``
    over its target last, a write interrupted between its renames leaves
    that line naming the old game, and the rerun is not held to the old
    tables either. ``block_facts.py`` is missing, or holds no such line:
    when the fixture's ``"game"`` or ``block_registry.py``'s
    ``GAME_VERSION`` names ``game``, the tables were written from this
    game and the one that says which can no longer say so, which is no
    reason to let them go unheld, so this refuses; when neither does, as
    on a first run, it returns False."""
    old_facts = _read(FACTS_OUT)
    old_registry = _read(REGISTRY_OUT)
    old_fixture = _read(FIXTURE_BLOCK_SHAPES)
    found = written_from(old_facts)
    if found is None:
        naming = [what for what, stamp in (
            ("the fixture's \"game\"", fixture_game(old_fixture)),
            ("block_registry.py's GAME_VERSION", written_from(old_registry)))
            if stamp == game]
        if naming:
            state = ("missing" if old_facts is None
                     else "without its GAME_VERSION line")
            raise SystemExit(
                f"block_facts.py is {state}, "
                f"and {' and '.join(naming)} names {game}: the tables were "
                f"written from {game} and cannot be held to what they keep; "
                f"nothing written (restore block_facts.py, as git show "
                f"HEAD:heaton_voxel/craft/block_facts.py has it)")
        return False
    if found != game:
        return False
    changed = []
    if old_registry != registry_text:
        changed.append("block_registry.py" if old_registry is not None
                       else "block_registry.py, which is missing")
    changed += [f"block_facts.py {name}"
                for name in changed_tables(old_facts, facts_text)]
    if old_fixture is None:
        changed.append("block_shapes.json, which is missing")
    else:
        changed += [f"block_shapes.json {key}"
                    for key in changed_sections(old_fixture, fixture_text)]
        if list(block_shapes(FIXTURE_BLOCK_SHAPES)) != list(
                block_shapes(composed_fixture)):
            changed.append("block_shapes.json states, as read")
        before = block_tags(FIXTURE_BLOCK_SHAPES)
        after = block_tags(composed_fixture)
        if any(after.get(name) != members for name, members in before.items()):
            changed.append("block_shapes.json tags, as read")
    if changed:
        raise SystemExit(f"{game} is the game the tables were written from, "
                         f"and the composition changes what it must keep: "
                         f"{', '.join(changed)}; nothing written")
    return True


def _new_file_mode() -> int:
    """The mode ``open()`` gives a file it creates: ``0o666`` less the
    process's umask (read by setting it and putting it back)."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_all(outputs) -> None:
    """Write every ``(path, text)`` of ``outputs``: each text whole to a
    temporary file in its target's own directory, flushed to disk and given
    the mode of the file it replaces, or for a target that did not exist
    the mode a new file is given (``0o666`` less the umask, where
    ``mkstemp`` alone would give ``0o600``; on Windows, which keeps no such
    modes, only the read-only flag); and only once every one is written,
    each renamed over its target in the order given, by
    ``heaton_voxel.nbt``'s ``_replace``, as ``atomic_write`` renames:
    ``os.replace``, which within a directory is atomic -- so no target is
    ever half-written -- tried again for up to 2.55 s on Windows while
    another process (a virus scanner, the search indexer) holds either
    file, and never turned into a copy. Then each directory is flushed, so
    the renames outlast a power cut (``heaton_voxel.nbt``'s own rule). A
    failure before the renames leaves every target as it stood and no
    temporary file behind. One during them -- a refusal that outlasts the
    waits is raised as it came -- takes the temporary files not yet renamed
    away, and an interruption between two renames can leave some targets
    new and the rest old, which a rerun heals: ``main`` passes
    ``block_facts.py`` last, so its ``GAME_VERSION`` line still names the
    game the old tables came from, and a rerun is held to them only when
    that is the game being run -- whose composition the gate let through
    against them once already."""
    pending: list[tuple[str, str]] = []
    try:
        for path, text in outputs:
            directory = os.path.dirname(os.path.abspath(path))
            handle, temporary = tempfile.mkstemp(
                dir=directory, prefix=f".{os.path.basename(path)}.",
                suffix=".tmp")
            pending.append((temporary, path))
            with os.fdopen(handle, "wb") as out:
                out.write(text.encode("utf-8"))
                out.flush()
                os.fsync(out.fileno())
            os.chmod(temporary, stat.S_IMODE(os.stat(path).st_mode)
                     if os.path.exists(path) else _new_file_mode())
        directories = list(dict.fromkeys(
            os.path.dirname(os.path.abspath(path)) for _, path in pending))
        while pending:
            temporary, path = pending[0]
            _replace(temporary, path)
            pending.pop(0)
        for directory in directories:
            _fsync_directory(directory)
    finally:
        for temporary, _ in pending:
            try:
                os.unlink(temporary)
            except OSError:
                pass


#: An id the game has no block by, in a namespace it never uses.
NO_SUCH_BLOCK = "heaton_voxel:no_such_block"


def held_answers(module, states) -> list[str]:
    """What the composed ``block_facts`` answers otherwise than the probe
    read, of the tables a run for the same game keeps: for every state,
    ``facts()`` field by field, each read as a caller reads it (by
    attribute), and ``holds()`` face by face, ``holds_fluid()`` and
    ``holds_water()``; for every block, ``in_heightmap()`` with leaves and
    without, as the tags it was read from count it, and ``known()``; and
    ``known()`` false for an id the game has no block by. So a table held
    is held by what it answers, whatever text a composition changed it
    with -- a subscript store, a method that mutates it, a walrus, a write
    through ``globals()`` -- and not by its text alone."""
    fields = (*FACTS, *FLOW)
    wrong = []
    heightmaps: dict[str, str] = {}
    for name, props, shape in states:
        heightmaps[name] = shape.heightmap
        found = module.facts(name, props)
        if (tuple(getattr(found, field) for field in fields)
                != tuple(getattr(shape, field) for field in fields)):
            wrong.append(f"facts {name}{props}")
        elif any(found.holds(face) != bool(shape.sturdy >> i & 1)
                 or found.holds(face, center=True) != bool(shape.center >> i & 1)
                 for i, face in enumerate(DIRECTIONS)):
            wrong.append(f"facts {name}{props}.holds")
        if bool(module.holds_fluid(name, props)) != shape.fluid:
            wrong.append(f"holds_fluid {name}{props}")
        if bool(module.holds_water(name, props)) != shape.water:
            wrong.append(f"holds_water {name}{props}")
    for name, heightmap in heightmaps.items():
        if (bool(module.in_heightmap(name)),
                bool(module.in_heightmap(name, leaves=False))) != (
                    heightmap != "none", heightmap == "both"):
            wrong.append(f"in_heightmap {name}")
        if not module.known(name):
            wrong.append(f"known {name}")
    if NO_SUCH_BLOCK in heightmaps or module.known(NO_SUCH_BLOCK):
        wrong.append(f"known {NO_SUCH_BLOCK}")
    return wrong


def check_round_trip(composed_fixture: str, facts_text: str,
                     registry_text: str, states, tags, spawn_light, villagers,
                     machines: Machines) -> None:
    """Refuse a composition whose fixture (at ``composed_fixture``) or
    run-time table does not give back every fact the probe read, state by
    state and block by block -- the tables a run for the same game keeps
    (:func:`held_answers`) as much as the new ones, each answer read as a
    caller reads it -- since the tests would be holding the tables to
    something the game never said."""
    def keyed(rows):
        return {(row[0], tuple(sorted(row[1].items()))): tuple(row[2:])
                for row in rows}

    expanded = sorted((n, sorted(p.items()), s)
                      for n, p, s in block_shapes(composed_fixture))
    original = sorted((n, sorted(p.items()), s) for n, p, s in states)
    if expanded != original:
        raise SystemExit("the composed summary does not reproduce the probe")
    if (block_tags(composed_fixture) != tags
            or dimension_types(composed_fixture) != spawn_light):
        raise SystemExit("the composed tags do not reproduce the jar's")
    if villager_types(composed_fixture) != VillagerTypes(
            villagers["by_biome"], villagers["default"],
            frozenset(villagers["kinds"])):
        raise SystemExit("the composed villager types do not reproduce the "
                         "game's")
    if keyed(block_mechanics(composed_fixture)) != keyed(machines.mechanics):
        raise SystemExit("the composed fixture does not reproduce the "
                         "mechanics")
    if keyed(block_footings(composed_fixture)) != keyed(
            (name, props, footing) for name, props, _, footing in
            machines.footing):
        raise SystemExit("the composed fixture does not reproduce the "
                         "footings")
    if keyed(block_analog(composed_fixture)) != keyed(machines.analog):
        raise SystemExit("the composed fixture does not reproduce the "
                         "analog signals")
    world = frozenset(name for name, _, record in machines.mechanics
                      if WORLD in record.weak or WORLD in record.strong)
    if machine_facts(composed_fixture) != MachineFacts(
            machines.push_reactions, machines.constants, machines.readers,
            world, machines.entities, machines.slots_unknown,
            machines.instruments, machines.above_note_block,
            {name: tuple(simple_name(binary) for binary in chain)
             for name, chain in machines.classes.items()}):
        raise SystemExit("the composed fixture does not reproduce the "
                         "per-block machine facts")
    module = composed_facts(facts_text, registry_text)
    wrong = [f"mechanics {name}{props}"
              for name, props, record in machines.mechanics
              if tuple(getattr(module.mechanics(name, props), field)
                       for field in record._fields) != tuple(record)]
    wrong += [f"footing {name}{props}"
              for name, props, _, footing in machines.footing
              if module.footing(name, props) != footing]
    wrong += [f"analog_of {name}{props}"
              for name, props, value in machines.analog
              if module.analog_of(name, props) != value]
    for name, chain in machines.classes.items():
        simple = tuple(simple_name(binary) for binary in chain)
        if module.classes_of(name) != simple:
            wrong.append(f"classes_of {name}")
        if module.family_of(name) != family(simple, machines.readers):
            wrong.append(f"family_of {name}")
        if module.block_entity_of(name) != machines.entities.get(name):
            wrong.append(f"block_entity_of {name}")
        if module.instrument_of(name) != machines.instruments[name]:
            wrong.append(f"instrument_of {name}")
        if module.works_above_note_block(name) != (
                machines.instruments[name] in machines.above_note_block):
            wrong.append(f"works_above_note_block {name}")
    for constant, found in (("SIGNAL_READERS", machines.readers),
                            ("PUSH_REACTIONS", machines.push_reactions),
                            ("MAX_PUSH_DEPTH",
                             machines.constants["MAX_PUSH_DEPTH"]),
                            ("SIGNAL_MAX", machines.constants["SIGNAL_MAX"]),
                            ("_SLOTS_UNKNOWN", machines.slots_unknown),
                            ("FOOTING_KINDS", FOOTING_KINDS),
                            ("WIRE_SIDES", WIRE_SIDES), ("WORLD", WORLD),
                            ("NO_SIGNAL", NO_SIGNAL)):
        if getattr(module, constant, None) != found:
            wrong.append(constant)
    # Last, so a held table is read back after every function above has run
    # and could have changed it.
    wrong += held_answers(module, states)
    if wrong:
        raise SystemExit(f"the composed block_facts.py does not reproduce "
                         f"the probe: {len(wrong)} disagreements, first "
                         f"{wrong[:5]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    args = parser.parse_args()

    names = (*VENDORED_TAGS, *HEIGHTMAP_TAGS)
    classpath, version_info = game_classpath(args.version)
    game = str(version_info["id"])
    data_version = int(version_info["world_version"])
    states, bound, villagers, machines = probe(args.version, classpath, names)
    seen = {name for name, _, _ in states}
    # The game's own jar comes first on its classpath.
    with zipfile.ZipFile(classpath[0]) as archive:
        tags = read_tags(archive, names, seen)
        spawn_light = read_dimension_types(archive)
        check_villager_biomes(archive, villagers)
    # The zip reading is held to the game's own tag loader, member by member.
    for name in names:
        if tags[name] != bound[name]:
            raise SystemExit(
                f"tag {name}: the jar's files give {len(tags[name])} blocks, "
                f"the bound registry {len(bound[name])}; only in the files: "
                f"{sorted(tags[name] - bound[name])[:5]}, only bound: "
                f"{sorted(bound[name] - tags[name])[:5]}")
    heightmap = heightmap_membership(sorted(seen), tags)
    states = [(name, properties, shape._replace(heightmap=heightmap[name]))
              for name, properties, shape in states]
    fluids = fluid_blocks(states)
    waters = water_blocks(states)
    masks, face_sets, faces = face_table(states)
    collision_masks, collision_sets, collision = collision_table(states)
    blocks = summarize(states, faces, collision)
    vendored = {name: tags[name] for name in VENDORED_TAGS}
    machine = compose_machines(machines)

    # Every text composed in memory, held to the old tables and to the
    # probe, and only then written -- or nothing is.
    fixture_text = compose_fixture(
        blocks, game, data_version, len(states), tags=vendored,
        spawn_light=spawn_light, villagers=villagers, masks=masks,
        face_sets=face_sets, collision_masks=collision_masks,
        collision_sets=collision_sets, machine_sections=machine.fixture)
    facts_text, listed, flowing = compose_facts(
        states, game, data_version, faces, masks, face_sets, collision,
        collision_masks, collision_sets, machine)
    registry_text, registered, with_properties, property_sets = (
        compose_registry(states, game, data_version, fluids, waters))
    work = tempfile.mkdtemp(prefix="heaton-voxel-composed-")
    try:
        composed = os.path.join(work, "block_shapes.json")
        with open(composed, "w", encoding="utf-8") as handle:
            handle.write(fixture_text)
        unchanged = check_unchanged(game, composed, fixture_text, facts_text,
                                    registry_text)
        check_round_trip(composed, facts_text, registry_text, states, tags,
                         spawn_light, villagers, machines)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    # block_facts.py last: its GAME_VERSION line says which game the
    # tables were written from, so a write interrupted between its renames
    # leaves it naming the old game (see check_unchanged).
    write_all(((FIXTURE_BLOCK_SHAPES, fixture_text),
               (REGISTRY_OUT, registry_text), (FACTS_OUT, facts_text)))

    exceptions = sum(len(entry.get("except", ())) for entry in blocks.values())
    flow_exceptions = sum(len(entry.get("flow_except", ()))
                          for entry in blocks.values())
    summary = machine.summary
    print(f"{game} (DataVersion {data_version}): {len(states)} states of "
          f"{len(blocks)} blocks, {exceptions} exceptions")
    print("  " + ("every old table byte for byte as it stood" if unchanged
                  else f"tables rewritten for {game}, which they were not "
                       f"written from"))
    print(f"  wrote {os.path.relpath(FIXTURE_BLOCK_SHAPES, REPO_ROOT)} "
          f"({len(VENDORED_TAGS)} tags, {len(masks)} face masks in "
          f"{len(face_sets)} sets, {len(collision_masks)} collision masks "
          f"in {len(collision_sets)} sets with {flow_exceptions} flow "
          f"exceptions, {len(spawn_light)} dimension types, "
          f"{len(villagers['kinds'])} villager types over "
          f"{len(villagers['by_biome'])} biomes)")
    print(f"  wrote {os.path.relpath(FACTS_OUT, REPO_ROOT)} "
          f"({listed} blocks that are not plain cubes, {flowing} that are "
          f"not plain cubes to water, {summary['mech_listed']} that are not "
          f"plain cubes to a machine, {summary['foot_listed']} that do not "
          f"stand anywhere)")
    print(f"  wrote {os.path.relpath(REGISTRY_OUT, REPO_ROOT)} "
          f"({registered} blocks, {with_properties} with properties, in "
          f"{property_sets} sets; {len(fluids)} always fluid, {len(waters)} "
          f"always water)")
    print(f"  machines: {summary['signal_sets']} signal sets; "
          f"{len(summary['world_signal'])} blocks whose signal reads the "
          f"world ({', '.join(summary['world_signal'])}); "
          f"{summary['sticky']} sticky states; {summary['entities']} blocks "
          f"with a block entity, slots unknown for "
          f"{', '.join(summary['slots_unknown']) or 'none'}; "
          f"{summary['chains']} class chains; {summary['readers']} signal "
          f"readers in {summary['scanned']} classes")
    print(f"  analog: {summary['analog_blocks']} blocks a comparator reads, "
          f"{summary['analog_states']['alone']} states by their state alone "
          f"({len(summary['analog_alone'])} blocks), "
          f"{summary['analog_states']['world']} by the world "
          f"({len(summary['analog_world'])} blocks)")
    print(f"  footing: {summary['alone']} states survive alone, "
          f"{summary['fragile']} are fragile, {summary['read_alone']} read "
          f"the world alone; {summary['anywhere']} stand anywhere, "
          f"{summary['modeled']} are held by a rule, {summary['unmodeled']} "
          f"unmodeled, in {summary['footings']} distinct footings")
    print("    kinds: " + ", ".join(f"{kind} {count}"
                                    for kind, count in summary["kinds"]))
    for reason, count in summary["reasons"]:
        print(f"    {count:5d} {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
