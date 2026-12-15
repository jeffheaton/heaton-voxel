"""Tests for the pure-Python half of tools/probe_block_shapes.py.

The probe's Java half needs the launcher's JDK and the installed jar, so
it runs on Jeff's machine after a game update and nowhere else. Its other
half -- reading the Java run's state table back, expanding tags out of the
jar's data files, reading the dimension types and the villager table,
sorting blocks into heightmaps, deciding which blocks are always fluid and
always water, and indexing the faces water's wall test sees -- is plain
Python over a zip and a list of states, and that half is where a refusal
could quietly become a silent drop: a tag that lost a member, a spawn
light rule read as some other number, a biome typing villagers as nothing
the game has, a fluid table that no longer says which states are wet, a
state table line short of a water fact or contradicting itself. Each
refusal is driven here with a jar or a table built in memory, so none of
this needs the game.

The machine facts' half is held the same way: the mechanics, analog,
footing, per-block and global tables read back and each refused by line
where it could only be half understood; the summaries that put nothing
first and alias a section within itself; a composition the tables'
assumptions do not hold of refused; class names kept simple only where
that is safe; the checks that let nothing be written unless every
top-level statement ``block_facts.py`` holds, comments and all, and every
line of the fixture's old sections, comes out byte for byte, each name the
module binds bound once and what no reader can count refused, the game
the tables were written from read off them and refused where it cannot be
-- with the composed tables imported beside their composed registry, never
the one on disk, and read back for what the old ones answer; and the write
that renames three finished files over their targets, or none where one
cannot be written, a new one given a new file's mode where the platform
keeps modes, and a rename another process holds up on Windows waited out
as the library's own writes wait it out.
"""

from __future__ import annotations

import importlib
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unittest
import zipfile

from fixtures import BlockMechanics, BlockShape

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load_probe():
    # The probe imports its sibling generate_block_defaults by bare name,
    # as it does when run as a script; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_block_shapes")
    finally:
        sys.path.remove(_TOOLS)


probe = _load_probe()


def jar(files: dict) -> zipfile.ZipFile:
    """A jar holding ``{path: JSON document}``, opened for reading."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path, document in files.items():
            archive.writestr(path, json.dumps(document))
    return zipfile.ZipFile(io.BytesIO(buffer.getvalue()))


def tag(name: str, *values) -> dict:
    return {f"data/minecraft/tags/block/{name}.json": {"values": list(values)}}


def shape(*, fluid: bool = False, water: bool | None = None,
          collision: tuple = (0,) * 6) -> BlockShape:
    return BlockShape(top=16, body=True, rigid=True, falls=False, fluid=fluid,
                      water=fluid if water is None else water,
                      collision=collision)


BLOCKS = {"minecraft:oak_log", "minecraft:stripped_oak_log",
          "minecraft:crimson_stem", "minecraft:stone"}


class ReadTagsTests(unittest.TestCase):
    def refused(self, files: dict, names=("logs",)) -> str:
        with self.assertRaises(SystemExit) as caught:
            probe.read_tags(jar(files), names, BLOCKS)
        return str(caught.exception)

    def test_a_tag_is_expanded_through_the_tags_it_names(self):
        files = {**tag("logs", "#minecraft:oak_logs", "minecraft:crimson_stem"),
                 **tag("oak_logs", "minecraft:oak_log",
                       "minecraft:stripped_oak_log")}
        self.assertEqual(probe.read_tags(jar(files), ("logs", "oak_logs"),
                                         BLOCKS),
                         {"logs": {"minecraft:oak_log",
                                   "minecraft:stripped_oak_log",
                                   "minecraft:crimson_stem"},
                          "oak_logs": {"minecraft:oak_log",
                                       "minecraft:stripped_oak_log"}})

    def test_an_optional_member_the_game_lacks_is_skipped_as_the_game_does(self):
        files = tag("logs", {"id": "minecraft:mod_log", "required": False},
                    {"id": "#minecraft:mod_logs", "required": False},
                    "minecraft:oak_log")
        self.assertEqual(probe.read_tags(jar(files), ("logs",), BLOCKS),
                         {"logs": {"minecraft:oak_log"}})

    def test_a_tag_the_jar_lacks_is_refused(self):
        self.assertIn("the jar has no data/minecraft/tags/block/logs.json",
                      self.refused({}))

    def test_a_required_tag_it_names_and_the_jar_lacks_is_refused(self):
        found = self.refused(tag("logs", "#minecraft:oak_logs"))
        self.assertIn("oak_logs.json", found)

    def test_a_member_the_probe_never_saw_is_refused(self):
        found = self.refused(tag("logs", "minecraft:oak_log",
                                 "minecraft:quartz_wall"))
        self.assertIn("minecraft:quartz_wall", found)
        self.assertIn("never saw", found)

    def test_a_tag_that_includes_itself_is_refused(self):
        found = self.refused({**tag("logs", "#minecraft:oak_logs"),
                              **tag("oak_logs", "#minecraft:logs")})
        self.assertIn("includes itself", found)


def dimension(limit, level) -> dict:
    return {"monster_spawn_block_light_limit": limit,
            "monster_spawn_light_level": level, "has_skylight": True}


class DimensionTypeTests(unittest.TestCase):
    PATH = "data/minecraft/dimension_type/{}.json"
    UNIFORM = {"type": "minecraft:uniform", "max_inclusive": 7,
               "min_inclusive": 0}

    def test_a_number_and_a_uniform_draw_are_both_read(self):
        files = {self.PATH.format("overworld"): dimension(0, self.UNIFORM),
                 self.PATH.format("the_nether"): dimension(15, 7)}
        self.assertEqual(probe.read_dimension_types(jar(files)), {
            "minecraft:overworld": {"block_light_limit": 0,
                                    "light_level_max": 7},
            "minecraft:the_nether": {"block_light_limit": 15,
                                     "light_level_max": 7}})

    def test_a_light_rule_it_cannot_read_is_refused(self):
        weighted = {"type": "minecraft:weighted_list", "distribution": []}
        files = {self.PATH.format("overworld"): dimension(0, weighted)}
        with self.assertRaises(SystemExit) as caught:
            probe.read_dimension_types(jar(files))
        self.assertIn("cannot read", str(caught.exception))

    def test_a_jar_with_no_overworld_is_refused(self):
        files = {self.PATH.format("the_nether"): dimension(15, 7)}
        with self.assertRaises(SystemExit) as caught:
            probe.read_dimension_types(jar(files))
        self.assertIn("no overworld", str(caught.exception))


class VillagerTableTests(unittest.TestCase):
    """The Java run lists the villager types as ``default``, ``kind`` and
    ``biome`` lines; the fixture keeps them sorted, and anything a reader
    could only half understand is refused rather than vendored."""

    def table(self, *lines: str) -> str:
        directory = tempfile.mkdtemp(prefix="probe-villagers-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "villagers.tsv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("".join(f"{line}\n" for line in lines))
        return path

    def refused(self, *lines: str) -> str:
        with self.assertRaises(SystemExit) as caught:
            probe.read_villagers(self.table(*lines))
        return str(caught.exception)

    def test_the_villager_table_is_read_as_the_game_lists_it(self):
        path = self.table(
            "kind\tminecraft:snow", "default\tminecraft:plains",
            "biome\tminecraft:snowy_plains\tminecraft:snow",
            "kind\tminecraft:plains", "kind\tminecraft:desert",
            "biome\tminecraft:desert\tminecraft:desert",
            "biome\tminecraft:ice_spikes\tminecraft:snow")
        found = probe.read_villagers(path)
        self.assertEqual(found, {
            "by_biome": {"minecraft:desert": "minecraft:desert",
                         "minecraft:ice_spikes": "minecraft:snow",
                         "minecraft:snowy_plains": "minecraft:snow"},
            "default": "minecraft:plains",
            "kinds": ["minecraft:desert", "minecraft:plains",
                      "minecraft:snow"]})
        self.assertEqual(list(found["by_biome"]), sorted(found["by_biome"]),
                         "biomes in order, so the fixture never churns")

    def test_a_villager_table_it_cannot_read_whole_is_refused(self):
        kinds = ("kind\tminecraft:plains", "kind\tminecraft:snow")
        cases = {
            "not a default, a kind or a biome": (
                "default\tminecraft:plains", *kinds, "type\tminecraft:snow"),
            "is not a default": (
                "default\tminecraft:plains", *kinds,
                "biome\tminecraft:grove"),
            "a second default": (
                "default\tminecraft:plains", "default\tminecraft:snow", *kinds),
            "names no default": kinds,
            "listed twice": (
                "default\tminecraft:plains", *kinds,
                "biome\tminecraft:grove\tminecraft:snow",
                "biome\tminecraft:grove\tminecraft:plains"),
            "minecraft:taiga": (
                "default\tminecraft:plains", *kinds,
                "biome\tminecraft:taiga\tminecraft:taiga"),
            "minecraft:savanna": ("default\tminecraft:savanna", *kinds),
        }
        for words, lines in cases.items():
            with self.subTest(words):
                self.assertIn(words, self.refused(*lines))

    def test_a_biome_the_jar_does_not_ship_is_refused(self):
        typed = {"by_biome": {"minecraft:grove": "minecraft:snow"},
                 "default": "minecraft:plains",
                 "kinds": ["minecraft:plains", "minecraft:snow"]}
        shipped = {"data/minecraft/worldgen/biome/grove.json": {}}
        probe.check_villager_biomes(jar(shipped), typed)
        with self.assertRaises(SystemExit) as caught:
            probe.check_villager_biomes(jar({}), typed)
        self.assertIn("the jar has no data/minecraft/worldgen/biome/grove.json",
                      str(caught.exception))


class HeightmapMembershipTests(unittest.TestCase):
    def test_each_block_counts_both_ways_one_way_or_not_at_all(self):
        tags = {"blocks_motion_in_heightmap": {"minecraft:stone",
                                               "minecraft:oak_leaves"},
                "blocks_motion_in_heightmap_no_leaves": {"minecraft:stone"}}
        self.assertEqual(probe.heightmap_membership(
            ["minecraft:air", "minecraft:oak_leaves", "minecraft:stone"], tags),
            {"minecraft:air": "none", "minecraft:oak_leaves": "leaves",
             "minecraft:stone": "both"})

    def test_a_block_counted_only_without_leaves_is_refused(self):
        tags = {"blocks_motion_in_heightmap": set(),
                "blocks_motion_in_heightmap_no_leaves": {"minecraft:stone"}}
        with self.assertRaises(SystemExit) as caught:
            probe.heightmap_membership(["minecraft:stone"], tags)
        self.assertIn("minecraft:stone", str(caught.exception))


class FluidBlocksTests(unittest.TestCase):
    def test_always_fluid_and_wet_when_waterlogged_are_the_only_two_kinds(self):
        states = [
            ("minecraft:water", {"level": "0"}, shape(fluid=True)),
            ("minecraft:water", {"level": "7"}, shape(fluid=True)),
            ("minecraft:oak_slab", {"waterlogged": "true"}, shape(fluid=True)),
            ("minecraft:oak_slab", {"waterlogged": "false"}, shape()),
            ("minecraft:stone", {}, shape()),
        ]
        self.assertEqual(probe.fluid_blocks(states), {"minecraft:water"})

    def test_fluid_in_a_state_that_is_not_waterlogged_is_refused(self):
        states = [("minecraft:cauldron_like", {"level": "1"}, shape(fluid=True)),
                  ("minecraft:cauldron_like", {"level": "0"}, shape())]
        with self.assertRaises(SystemExit) as caught:
            probe.fluid_blocks(states)
        self.assertIn("minecraft:cauldron_like", str(caught.exception))

    def test_a_waterlogged_state_with_no_fluid_is_refused(self):
        # The check that summarize() made covered only blocks with some
        # fluid somewhere; this one covers every state of every block.
        states = [("minecraft:dry_slab", {"waterlogged": "true"}, shape()),
                  ("minecraft:dry_slab", {"waterlogged": "false"}, shape())]
        with self.assertRaises(SystemExit) as caught:
            probe.fluid_blocks(states)
        self.assertIn("holds no fluid", str(caught.exception))


class WaterBlocksTests(unittest.TestCase):
    def test_lava_is_fluid_and_neither_kind_of_water(self):
        states = [
            ("minecraft:water", {"level": "0"}, shape(fluid=True)),
            ("minecraft:water", {"level": "9"}, shape(fluid=True)),
            ("minecraft:lava", {"level": "0"}, shape(fluid=True, water=False)),
            ("minecraft:oak_slab", {"waterlogged": "true"}, shape(fluid=True)),
            ("minecraft:oak_slab", {"waterlogged": "false"}, shape()),
        ]
        self.assertEqual(probe.water_blocks(states), {"minecraft:water"})
        self.assertEqual(probe.fluid_blocks(states),
                         {"minecraft:water", "minecraft:lava"})

    def test_water_in_a_state_that_is_not_waterlogged_is_refused(self):
        states = [("minecraft:basin_like", {"level": "1"}, shape(fluid=True)),
                  ("minecraft:basin_like", {"level": "0"}, shape())]
        with self.assertRaises(SystemExit) as caught:
            probe.water_blocks(states)
        self.assertIn("minecraft:basin_like", str(caught.exception))
        self.assertIn("holds water", str(caught.exception))

    def test_a_waterlogged_state_holding_no_water_is_refused(self):
        states = [("minecraft:lava_slab", {"waterlogged": "true"},
                   shape(fluid=True, water=False)),
                  ("minecraft:lava_slab", {"waterlogged": "false"}, shape())]
        self.assertEqual(probe.fluid_blocks(states), frozenset())
        with self.assertRaises(SystemExit) as caught:
            probe.water_blocks(states)
        self.assertIn("holds no water", str(caught.exception))


FULL = "f" * 64
EMPTY = "0" * 64


def state_line(name="minecraft:oak_slab", props="type=bottom,waterlogged=true",
               *, fluid="1", water="1", enters="1", container="1",
               takes_source="1", collision=(FULL, EMPTY, EMPTY, EMPTY, EMPTY,
                                            EMPTY), drop=0) -> str:
    """One line of the Java run's state table, as it writes them: the shape
    facts, six light faces, the spawn facts, then how water moves through
    the state."""
    fields = [name, props, "8", "1", "0", "1", "1", "0", "0", "0", "0", "0",
              fluid, *[EMPTY] * 6, "0", "1", water, enters, container,
              takes_source, *collision]
    return "\t".join(fields[:len(fields) - drop])


class ReadStatesTests(unittest.TestCase):
    """The Java run's state table, read back. A table the reader could
    only half understand would hand the flow model facts the game never
    gave, so a short line and a contradiction are both refused by line."""

    def table(self, *lines: str) -> str:
        directory = tempfile.mkdtemp(prefix="probe-states-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "shapes.tsv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("".join(f"{line}\n" for line in lines))
        return path

    def refused(self, *lines: str) -> str:
        with self.assertRaises(SystemExit) as caught:
            probe.read_states(self.table(*lines))
        return str(caught.exception)

    def test_the_state_table_is_read_as_the_java_run_writes_it(self):
        half = "0" * 32 + "f" * 32
        (name, props, found), = probe.read_states(self.table(state_line(
            collision=(FULL, EMPTY, half, half, half, half))))
        self.assertEqual((name, props),
                         ("minecraft:oak_slab",
                          {"type": "bottom", "waterlogged": "true"}))
        self.assertEqual(found, BlockShape(
            top=8, body=True, rigid=False, falls=False, fluid=True, sturdy=1,
            center=1, spawn_space=True, water=True, enters=True,
            container=True, takes_source=True,
            collision=((1 << 256) - 1, 0, *[(1 << 128) - 1] * 4)))

    def test_a_record_missing_a_flow_fact_is_refused(self):
        found = self.refused(state_line(), state_line(drop=1))
        self.assertIn("line 2", found)
        self.assertIn(f"not {probe.STATE_FIELDS}", found)
        self.assertIn("line 1", self.refused(state_line(drop=7)))

    def test_a_flag_that_is_neither_0_nor_1_is_refused(self):
        found = self.refused(state_line(enters="yes"))
        self.assertIn("enters", found)
        self.assertIn("neither 0 nor 1", found)

    def test_flow_facts_that_contradict_each_other_are_refused(self):
        cases = {
            "takes a water source and is no container":
                state_line(container="0", takes_source="1"),
            "is a container water cannot enter":
                state_line(enters="0"),
            "holds water and no fluid":
                state_line(fluid="0", water="1"),
        }
        for words, line in cases.items():
            with self.subTest(words):
                found = self.refused(line)
                self.assertIn(words, found)
                self.assertIn("minecraft:oak_slab[type=bottom", found)


class CollisionTableTests(unittest.TestCase):
    WALL = ((1 << 256) - 1,) * 6

    def test_every_set_of_collision_faces_is_indexed_and_the_empty_one_first(self):
        half = (1 << 128) - 1
        states = [("minecraft:stone", {}, shape(collision=self.WALL)),
                  ("minecraft:air", {}, shape()),
                  ("minecraft:oak_slab", {"type": "bottom"},
                   shape(collision=(self.WALL[0], 0, half, half, half, half)))]
        masks, sets, index = probe.collision_table(states)
        self.assertEqual(masks, [0, half, self.WALL[0]])
        self.assertEqual(sets[0], (0,) * 6)
        self.assertEqual(index[self.WALL], sets.index((2,) * 6))

    def test_a_game_with_no_wall_to_water_is_refused(self):
        # The run-time table assumes a cube of every block it does not
        # list; a game with none would make that a guess.
        states = [("minecraft:air", {}, shape())]
        with self.assertRaises(SystemExit) as caught:
            probe.collision_table(states)
        self.assertIn("no block state is a wall to water", str(caught.exception))

    def test_a_game_where_nothing_lets_water_through_is_refused(self):
        states = [("minecraft:stone", {}, shape(collision=self.WALL))]
        with self.assertRaises(SystemExit) as caught:
            probe.collision_table(states)
        self.assertIn("shows water nothing", str(caught.exception))



# --------------------------------------------------------------------------
# The machine facts: the Java run's four new tables, read back, summarized
# and composed -- and the checks that write nothing unless the old tables
# come out byte for byte.
# --------------------------------------------------------------------------

STONE = ("minecraft:stone", {}, shape())
WIRE = ("minecraft:redstone_wire", {"power": "15"},
        BlockShape(top=-1, body=False, rigid=False, falls=False, fluid=False))
PUSH = ("PUSH_PULL", "PUSH", "POPPED", "IMMOVEABLE", "IGNORE_ENTITY")


def mechanics_line(name="minecraft:stone", props="", *, source="0",
                   weak=("0",) * 6, strong=("0",) * 6, connects=("0",) * 5,
                   push="PUSH_PULL", friction="0.6", dust="1",
                   flags=("0",) * 6) -> str:
    """One line of the Java run's mechanics table, as it writes them: the
    signals and joins, then analog (``flags[0]``), the push reaction,
    block entity, unbreakable, sticky, random ticks and ignited by lava
    (``flags[1:]``), friction and dust."""
    return "\t".join([name, props, source, *weak, *strong, *connects,
                      flags[0], push, *flags[1:], friction, dust])


def table_file(test, name: str, *lines: str) -> str:
    directory = tempfile.mkdtemp(prefix="probe-machines-")
    test.addCleanup(shutil.rmtree, directory, ignore_errors=True)
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("".join(f"{line}\n" for line in lines))
    return path


class ReadGlobalsTests(unittest.TestCase):
    GOOD = ("scanned\t11383",
            *(f"method\t{name}" for name in sorted(probe.SIGNAL_METHODS)),
            "wire\tnorth,south,west,east,none",
            "reader\tnet.minecraft.A", "reader\tnet.minecraft.B",
            "constant\tMAX_PUSH_DEPTH\t12", "constant\tSIGNAL_MAX\t15",
            *(f"push\t{name}" for name in PUSH))

    def refused(self, *lines: str) -> str:
        with self.assertRaises(SystemExit) as caught:
            probe.read_globals(table_file(self, "globals.tsv", *lines))
        return str(caught.exception)

    def test_the_global_table_is_read_as_the_java_run_writes_it(self):
        found = probe.read_globals(table_file(self, "globals.tsv", *self.GOOD))
        self.assertEqual(found, {
            "readers": ("net.minecraft.A", "net.minecraft.B"),
            "constants": {"MAX_PUSH_DEPTH": 12, "SIGNAL_MAX": 15},
            "push": PUSH, "scanned": 11383,
            "wire": ("north", "south", "west", "east", None),
            "methods": tuple(sorted(probe.SIGNAL_METHODS))})
        self.assertEqual(found["wire"], probe.WIRE_SIDES)

    def test_a_global_table_it_cannot_read_whole_is_refused(self):
        good = list(self.GOOD)
        swapped = [line.replace("north,south", "south,north") for line in good]
        cases = (
            ("is not a scan count", good + ["readers\tnet.minecraft.C"]),
            ("is not a scan count", good + ["push\tPUSH"]),
            ("is not a scan count", good + ["constant\tSIGNAL_MAX\t14"]),
            ("is not a scan count", good + ["wire\tnorth"]),
            ("names no SIGNAL_MAX", [line for line in good
                                     if "SIGNAL_MAX" not in line]),
            ("lists no push reactions", [line for line in good
                                         if not line.startswith("push")]),
            ("read no classes", [line for line in good
                                 if not line.startswith("scanned")]),
            ("not sorted and distinct", good + ["reader\tnet.minecraft.A"]),
            ("not toward WIRE_SIDES", swapped),
            ("not toward WIRE_SIDES", [line for line in good
                                       if not line.startswith("wire")]),
            ("is not a scan count", good + ["method\tgetSignal"]),
            ("SIGNAL_METHODS", [line for line in good
                                if line != "method\tgetSignal"]),
            ("SIGNAL_METHODS", good + ["method\tgetSignalAsWell"]),
            ("SIGNAL_METHODS", [line for line in good
                                if not line.startswith("method")]),
        )
        for words, lines in cases:
            with self.subTest(words):
                self.assertIn(words, self.refused(*lines))


class ReadAnalogTests(unittest.TestCase):
    """The analog table, read back: none, ``WORLD`` or the value the state
    alone gives, each where the mechanics table agrees a comparator reads
    the state or does not; anything else is refused by line."""

    CAKE = ("minecraft:cake", {"bites": "1"}, shape())

    def mech(self, analog: bool):
        record = BlockMechanics(
            source=False, weak=(0,) * 6, strong=(0,) * 6,
            connects=(False,) * 5, analog=analog, push="PUSH_PULL",
            block_entity=False, unbreakable=False, sticky=False, rigid=True,
            random_ticks=False, ignited_by_lava=False, friction=0.6, dust=1)
        return [(self.CAKE[0], self.CAKE[1], record)]

    def read(self, line: str, analog: bool = True):
        return probe.read_analog(table_file(self, "analog.tsv", line),
                                 [self.CAKE], self.mech(analog))

    def refused(self, line: str, analog: bool = True) -> str:
        with self.assertRaises(SystemExit) as caught:
            self.read(line, analog)
        return str(caught.exception)

    def test_the_analog_table_is_read_as_the_java_run_writes_it(self):
        self.assertEqual(self.read("minecraft:cake\tbites=1\t12"),
                         [("minecraft:cake", {"bites": "1"}, 12)])
        self.assertEqual(self.read("minecraft:cake\tbites=1\t-1"),
                         [("minecraft:cake", {"bites": "1"}, probe.WORLD)])
        self.assertEqual(self.read("minecraft:cake\tbites=1\tnone", False),
                         [("minecraft:cake", {"bites": "1"}, None)])

    def test_an_analog_table_it_cannot_read_whole_is_refused(self):
        cases = (
            ("fields, not 3", "minecraft:cake\tbites=1\t12\t0", True),
            ("neither none nor a number", "minecraft:cake\tbites=1\t16", True),
            ("neither none nor a number", "minecraft:cake\tbites=1\t-2", True),
            ("no comparator reads one", "minecraft:cake\tbites=1\t12", False),
            ("a comparator reads one", "minecraft:cake\tbites=1\tnone", True),
            ("where the state table has", "minecraft:cake\tbites=2\t12", True),
        )
        for words, line, analog in cases:
            with self.subTest(words):
                self.assertIn(words, self.refused(line, analog))


class ReadMechanicsTests(unittest.TestCase):
    """The mechanics table, read back: a line short of a field, a state out
    of the state table's order and a value outside what the game can say
    are each refused by line, never read past."""

    def read(self, *lines: str, states=(STONE,)):
        return probe.read_mechanics(table_file(self, "mechanics.tsv", *lines),
                                    list(states), PUSH)

    def refused(self, *lines: str, states=(STONE,)) -> str:
        with self.assertRaises(SystemExit) as caught:
            self.read(*lines, states=states)
        return str(caught.exception)

    def test_the_mechanics_table_is_read_as_the_java_run_writes_it(self):
        (name, props, found), = self.read(mechanics_line(
            "minecraft:redstone_wire", "power=15", source="1",
            weak=("0", "15", "-1", "-1", "-1", "-1"),
            strong=("0", "15", "-1", "-1", "-1", "-1"),
            connects=("1",) * 5, push="POPPED", dust="0"), states=(WIRE,))
        self.assertEqual((name, props), WIRE[:2])
        self.assertEqual(found, BlockMechanics(
            source=True, weak=(0, 15, -1, -1, -1, -1),
            strong=(0, 15, -1, -1, -1, -1), connects=(True,) * 5,
            analog=False, push="POPPED", block_entity=False,
            unbreakable=False, sticky=False, rigid=False,
            random_ticks=False, ignited_by_lava=False, friction=0.6, dust=0),
            "the rigid top is the state table's own")
        (_, _, stone), = self.read(mechanics_line())
        self.assertTrue(stone.rigid)
        # Each join read into its own side, in WIRE_SIDES order, so a
        # reader that swapped two would be caught before a write.
        for i, side in enumerate(probe.WIRE_SIDES):
            with self.subTest(side=side):
                (_, _, found), = self.read(mechanics_line(connects=tuple(
                    "1" if j == i else "0" for j in range(5))))
                self.assertEqual(found.connects,
                                 tuple(j == i for j in range(5)))
        (_, _, found), = self.read(mechanics_line(
            connects=("0", "0", "1", "0", "0")))
        self.assertEqual(found.connects, (False, False, True, False, False),
                         "west alone: an observer facing west")

    def test_a_mechanics_table_it_cannot_read_whole_is_refused(self):
        cases = {
            "fields, not": mechanics_line() + "\t0",
            "neither 0 nor 1": mechanics_line(source="2"),
            "no number from -1 to 15": mechanics_line(weak=("16",) + ("0",) * 5),
            "a push reaction the game does not list":
                mechanics_line(push="IMMOVABLE"),
            "a friction that is no number": mechanics_line(friction="nan"),
            "a dust code outside 0 to 3": mechanics_line(dust="4"),
            "where the state table has": mechanics_line("minecraft:dirt"),
        }
        for words, line in cases.items():
            with self.subTest(words):
                self.assertIn(words, self.refused(line))
        self.assertIn("2 lines for 1 states",
                      self.refused(mechanics_line(), mechanics_line()))


class FootingParseTests(unittest.TestCase):
    def test_a_footing_is_read_as_the_java_run_spells_it(self):
        self.assertEqual(probe.parse_footing(""), ())
        self.assertEqual(probe.parse_footing("down=dust"), (("down", "dust"),))
        self.assertEqual(probe.parse_footing("down=full,north=solid"),
                         (("down", "full"), ("north", "solid")))
        self.assertEqual(probe.parse_footing("down=#supports_vegetation"),
                         (("down", "#supports_vegetation"),))
        self.assertEqual(probe.parse_footing("unmodeled:it reads the light"),
                         "unmodeled:it reads the light")

    def test_a_footing_it_cannot_read_is_refused(self):
        for text in ("up=dust,down=full", "down=full,down=solid",
                     "below=full", "down=glue", "down", "unmodeled:",
                     "down=#supports_cactus"):
            with self.subTest(text):
                with self.assertRaises(ValueError):
                    probe.parse_footing(text)

    def test_a_footing_that_contradicts_itself_is_refused_by_line(self):
        def refused(line):
            path = table_file(self, "footing.tsv", line)
            with self.assertRaises(SystemExit) as caught:
                probe.read_footing(path, [STONE])
            return str(caught.exception)

        self.assertEqual(probe.read_footing(
            table_file(self, "footing.tsv", "minecraft:stone\t\t1\t"),
            [STONE]), [("minecraft:stone", {}, 1, ())])
        self.assertIn("survives alone, and has sides",
                      refused("minecraft:stone\t\t1\tdown=full"))
        self.assertIn("does not survive alone, and stands anywhere",
                      refused("minecraft:stone\t\t0\t"))
        self.assertIn("read the world alone, and has a footing",
                      refused("minecraft:stone\t\t-1\t"))
        self.assertIn("not -1, 0 or 1", refused("minecraft:stone\t\t2\t"))
        self.assertIn("no side and kind", refused("minecraft:stone\t\t0\tdown=glue"))


class ReadMachineBlocksTests(unittest.TestCase):
    NAMES = {"minecraft:stone": None, "minecraft:chest": None,
             "minecraft:vault": None}
    GOOD = ("entity\tminecraft:chest\tminecraft:chest\t27\t",
            "entity\tminecraft:vault\tminecraft:vault\t?\tno components",
            *(f"instrument\t{name}\t{kind}\t0" for name, kind in
              (("minecraft:stone", "basedrum"), ("minecraft:chest", "bass"),
               ("minecraft:vault", "basedrum"))),
            "class\tminecraft:stone\t",
            "class\tminecraft:chest\tnet.minecraft.ChestBlock "
            "net.minecraft.BaseEntityBlock",
            "class\tminecraft:vault\tnet.minecraft.VaultBlock")

    def read(self, *lines):
        return probe.read_machine_blocks(table_file(self, "blocks.tsv", *lines),
                                         self.NAMES)

    def refused(self, *lines) -> str:
        with self.assertRaises(SystemExit) as caught:
            self.read(*lines)
        return str(caught.exception)

    def test_the_per_block_table_is_read_as_the_java_run_writes_it(self):
        entities, unknown, instruments, above, classes = self.read(*self.GOOD)
        self.assertEqual(entities, {"minecraft:chest": ("minecraft:chest", 27),
                                    "minecraft:vault": ("minecraft:vault", None)})
        self.assertEqual(unknown, {"minecraft:vault": "no components"})
        self.assertEqual(instruments["minecraft:chest"], "bass")
        self.assertEqual(above, frozenset())
        self.assertEqual(classes["minecraft:stone"], ())
        self.assertEqual(classes["minecraft:chest"],
                         ("net.minecraft.ChestBlock", "net.minecraft.BaseEntityBlock"))

    def test_a_per_block_table_it_cannot_read_whole_is_refused(self):
        good = list(self.GOOD)
        cases = {
            "no block the state table has":
                good + ["class\tminecraft:quartz_wall\t"],
            "not in the minecraft namespace":
                ["entity\tminecraft:chest\tmod:chest\t27\t"] + good[1:],
            "slots are": ["entity\tminecraft:vault\tminecraft:vault\t?\t"],
            "sounds from above": [
                line.replace("vault\tbasedrum\t0", "vault\tbasedrum\t1")
                for line in good],
            "names a block twice": good + ["class\tminecraft:stone\t"],
            "leaves out": [line for line in good if "vault\tbasedrum" not in line],
        }
        for words, lines in cases.items():
            with self.subTest(words):
                self.assertIn(words, self.refused(*lines))


def machines(*, push=PUSH, air="harp", stone_push="PUSH_PULL",
             classes=None, readers=(), cake=(14, 12)) -> "probe.Machines":
    """A Machines of three blocks, stone, air and a cake of two states, as
    a run would read it: ``cake`` the analog signals of its two states,
    None where no comparator reads one."""
    def record(name, push, analog=False):
        return BlockMechanics(
            source=False, weak=(0,) * 6, strong=(0,) * 6,
            connects=(False,) * 5, analog=analog, push=push,
            block_entity=False, unbreakable=False, sticky=False,
            rigid=name == "minecraft:stone", random_ticks=False,
            ignited_by_lava=False, friction=0.6,
            dust=int(name == "minecraft:stone"))

    cakes = [("minecraft:cake", {"bites": str(bites)}) for bites in (0, 1)]
    mech = [("minecraft:air", {}, record("minecraft:air", "PUSH_PULL")),
            *((name, props, record(name, "POPPED", value is not None))
              for (name, props), value in zip(cakes, cake)),
            ("minecraft:stone", {}, record("minecraft:stone", stone_push))]
    return probe.Machines(
        mech, [("minecraft:air", {}, 1, ()),
               *((name, props, 1, ()) for name, props in cakes),
               ("minecraft:stone", {}, 1, ())],
        [("minecraft:air", {}, None),
         *((name, props, value) for (name, props), value in zip(cakes, cake)),
         ("minecraft:stone", {}, None)],
        {}, {}, {"minecraft:air": air, "minecraft:cake": "harp",
                 "minecraft:stone": "basedrum"},
        frozenset(), classes or {"minecraft:air": ("net.minecraft.AirBlock",),
                                 "minecraft:cake": ("net.minecraft.CakeBlock",),
                                 "minecraft:stone": ()},
        tuple(readers), {"MAX_PUSH_DEPTH": 12, "SIGNAL_MAX": 15}, push, 1)


class ComposeMachinesTests(unittest.TestCase):
    """The summaries and the composition: signal sets with nothing first,
    footings with standing anywhere first, a section aliased within itself,
    and a game the tables' assumptions do not hold of refused."""

    def test_signal_sets_and_footings_put_nothing_first(self):
        found = machines()
        stone = next(record for name, _, record in found.mechanics
                     if name == "minecraft:stone")
        sets, index = probe.signal_table(found.mechanics)
        self.assertEqual(sets, [probe.NO_SIGNAL])
        lit = stone._replace(weak=(-1,) * 6)
        sets, index = probe.signal_table([("minecraft:x", {}, lit)])
        self.assertEqual(sets[0], probe.NO_SIGNAL,
                         "WORLD sorts below 0, and nothing stays first")
        values, where = probe.footing_table([
            ("a", {}, 0, "unmodeled:b"), ("b", {}, 1, ()),
            ("c", {}, 0, (("down", "full"),))])
        self.assertEqual(values, [(), (("down", "full"),), "unmodeled:b"])
        self.assertEqual(probe.mech_record(stone, {probe.NO_SIGNAL: 0}, PUSH),
                         probe.CUBE_MECH)

    def test_the_analog_signals_are_a_table_of_the_blocks_a_comparator_reads(self):
        text = probe.compose_machines(machines(cake=(14, probe.WORLD)))
        # Each record as common as the other, the lower is the block's own
        # and the other its exception, as every section breaks a tie.
        start = text.fixture.index(' "analog": {')
        self.assertEqual(text.fixture[start:start + 3], [
            ' "analog": {',
            '  "minecraft:cake": {"value":-1,"value_except":[[{"bites":"0"},14]]}',
            " },"], "only the blocks a comparator reads, stone not among them")
        self.assertIn("    'minecraft:cake': (-1, (((('bites', '0'),), 14),)),",
                      text.tables)
        self.assertEqual((text.summary["analog_blocks"],
                          text.summary["analog_world"],
                          text.summary["analog_alone"]),
                         (1, ["minecraft:cake"], ["minecraft:cake"]))
        with self.assertRaises(SystemExit) as caught:
            probe.compose_machines(machines(cake=(14, None)))
        self.assertIn("reads some states of ['minecraft:cake'] and not others",
                      str(caught.exception))

    def test_a_section_aliases_a_block_that_reads_as_an_earlier_one(self):
        groups = {"minecraft:a": [("minecraft:a", {}, None)],
                  "minecraft:b": [("minecraft:b", {}, None)]}
        records = {"minecraft:a": [(3,)], "minecraft:b": [(3,)]}
        self.assertEqual(probe.section_entries(groups, records, "foot",
                                               single=True),
                         {"minecraft:a": {"foot": 3},
                          "minecraft:b": {"like": "minecraft:a"}})
        rows, likes = probe._record_rows(groups, records, (0,), single=True)
        self.assertEqual(rows, ["    'minecraft:a': (3, ()),"])
        self.assertEqual(likes, ["    'minecraft:b': 'minecraft:a',"])
        self.assertEqual(probe._record_rows(groups, {name: [(0,)] for name
                                                     in groups}, (0,),
                                            single=True), ([], []),
                         "a block all cube is not listed")

    def test_the_composition_holds_what_the_tables_assume(self):
        text = probe.compose_machines(machines())
        self.assertIn(' "push_reactions": [', text.fixture)
        self.assertIn("CUBE_MECHANICS = Mechanics(False, NO_SIGNAL, NO_SIGNAL, "
                      "(False,) * 5,", text.tables)
        cases = {
            "not PUSH_PULL": machines(push=("PUSH",) + PUSH[:1] + PUSH[2:]),
            "is not a plain cube's mechanics": machines(stone_push="PUSH"),
            "the air sounds": machines(air="bass"),
        }
        for words, found in cases.items():
            with self.subTest(words):
                with self.assertRaises(SystemExit) as caught:
                    probe.compose_machines(found)
                self.assertIn(words, str(caught.exception))

    def test_class_chains_are_named_simply_and_only_where_that_is_safe(self):
        chains, index = probe.class_chains(
            {"minecraft:repeater": ("net.minecraft.RepeaterBlock",
                                    "net.minecraft.DiodeBlock"),
             "minecraft:stone": ()}, ("net.minecraft.DiodeBlock",))
        self.assertEqual(chains, [("RepeaterBlock", "DiodeBlock")])
        self.assertEqual(index, {"minecraft:repeater": 0})
        self.assertEqual(probe.family(chains[0], ("net.minecraft.DiodeBlock",)),
                         "DiodeBlock")
        for classes, readers, words in (
                ({"minecraft:a": ("net.minecraft.a.Same",),
                  "minecraft:b": ("net.minecraft.b.Same",)}, (),
                 "share the simple name"),
                ({"minecraft:a": ("net.minecraft.Blocks$1",)}, (), "anonymous"),
                ({"minecraft:a": ("net.minecraft.a.Lamp",)},
                 ("net.minecraft.client.Lamp",), "simple name")):
            with self.subTest(words):
                with self.assertRaises(SystemExit) as caught:
                    probe.class_chains(classes, readers)
                self.assertIn(words, str(caught.exception))


OLD_FACTS = """\
\"\"\"Docs.\"\"\"

from __future__ import annotations

from typing import NamedTuple

GAME_VERSION = "26.3"
#: Every mask.
_MASKS = (
    0x0,
)
#: The table.
_FACTS = {
    'minecraft:a': ((1, 2), ()),
}


class Facts(NamedTuple):
    sturdy: int


def facts(name):
    return _FACTS.get(name)
"""

OLD_FIXTURE = """\
{
 "game": "26.3",
 "tags": {
  "air": ["minecraft:air"],
  "logs": ["minecraft:oak_log"]
 },
 "masks": [
  "00"
 ],
 "blocks": {
  "minecraft:air": {"shape":[0]}
 }
}
"""


class UnchangedTests(unittest.TestCase):
    """What lets nothing be written unless the old tables come out byte
    for byte: every top-level statement of the old module, comments and
    all, held verbatim and in order, every name it binds bound exactly
    once, and a fixture compared section by section, a tag appended to
    ``tags`` and a section added before ``blocks`` allowed and nothing
    else."""

    def test_a_statement_is_its_lines_and_the_comments_over_it(self):
        found = probe.top_level(OLD_FACTS)
        self.assertEqual(found[:3], [
            "from __future__ import annotations",
            "from typing import NamedTuple", 'GAME_VERSION = "26.3"'])
        self.assertEqual(found[3], "#: Every mask.\n_MASKS = (\n    0x0,\n)")
        self.assertEqual(found[-1], "def facts(name):\n    return _FACTS.get(name)")
        self.assertEqual(len(found), 7)
        self.assertNotIn("Docs.", "\n".join(found),
                         "the docstring is no statement, and grows freely")

    def test_every_name_bound_at_the_top_level_is_counted(self):
        self.assertEqual(dict(probe.bindings(OLD_FACTS)), dict.fromkeys(
            ("annotations", "NamedTuple", "GAME_VERSION", "_MASKS", "_FACTS",
             "Facts", "facts"), 1))
        source = ("x = 1\nx += 1\nif x:\n    y = 2\nfor z in ():\n    pass\n"
                  "import a.b\nfrom c import d as e\ndel x\n\n"
                  "def f(q=1):\n    w = 3\n\n\nclass K:\n    v = 4\n\n\n"
                  "lam = lambda r: r\nsquares = [s for s in ()]\n")
        self.assertEqual(dict(probe.bindings(source)), {
            "x": 3, "y": 1, "z": 1, "a": 1, "e": 1, "f": 1, "K": 1,
            "lam": 1, "squares": 1},
            "an assignment, an augmented one and a deletion each count, and "
            "nothing inside a def, a class, a lambda or a comprehension does")
        with self.assertRaises(ValueError):
            probe.bindings("from os import *\n")

    def test_what_runs_at_import_is_counted_and_what_cannot_be_is_refused(self):
        source = ("lam = lambda a=(b := 1): a\n"
                  "squares = [(c := s) for s in ()]\n"
                  "pairs = {k: (d := v) for k, v in ()}\n"
                  "nested = [[(e := t) for t in u] for u in ()]\n"
                  "inner = [lambda q=(f := 2): (g := q) for _ in ()]\n"
                  "def h(x: (i := 3) = (j := 4)) -> (k := 5):\n"
                  "    m = (n := 6)\n")
        self.assertEqual(dict(probe.bindings(source)), {
            "lam": 1, "b": 1, "squares": 1, "c": 1, "pairs": 1, "d": 1,
            "nested": 1, "e": 1, "inner": 1, "f": 1, "h": 1, "i": 1, "j": 1,
            "k": 1},
            "a lambda's default and a def's defaults and annotations run in "
            "the module, a walrus in a comprehension binds the module's "
            "name, and nothing in a body or a comprehension's own target "
            "does")
        for statement in ("def f():\n    global x\n    x = 1\n",
                          "class K:\n    global x\n",
                          "def f():\n    y = 1\n    def g():\n"
                          "        nonlocal y\n        y = 2\n"):
            with self.subTest(statement):
                with self.assertRaises(ValueError) as caught:
                    probe.bindings(statement)
                self.assertIn("no reader can count", str(caught.exception))
        self.assertEqual(
            probe.changed_tables(OLD_FACTS, OLD_FACTS + "\ndef _h():\n"
                                 "    global _FACTS\n    _FACTS = {}\n"),
            ["the names bound: a global statement (_FACTS) binds names no "
             "reader can count"])
        self.assertEqual(probe.changed_tables(
            OLD_FACTS, OLD_FACTS + "\n_q = [(_FACTS := {}) for _ in (0,)]\n"),
            ["_FACTS bound 2 times"])
        self.assertEqual(probe.changed_tables(
            OLD_FACTS, OLD_FACTS + "\n_r = lambda a=(_MASKS := ()): a\n"),
            ["_MASKS bound 2 times"])

    def test_what_the_new_text_does_not_keep_is_named(self):
        grown = OLD_FACTS + "\n#: A new table.\n_MECH = {\n}\n"
        self.assertEqual(probe.changed_tables(OLD_FACTS, grown), [],
                         "a table the old file never had may be added")
        self.assertEqual(probe.changed_tables(
            OLD_FACTS, OLD_FACTS.replace("Docs.", "More docs.")), [],
            "the docstring is not held")
        cases = {
            "_FACTS": OLD_FACTS.replace("(1, 2)", "(1, 3)"),
            "_MASKS": OLD_FACTS.replace("#: Every mask.", "#: Every face mask."),
            "facts": OLD_FACTS.replace("_FACTS.get(name)", "None"),
            "Facts": OLD_FACTS.replace("sturdy: int", "sturdy: bool"),
            "GAME_VERSION": OLD_FACTS.replace('GAME_VERSION = "26.3"\n', ""),
        }
        for name, new in cases.items():
            with self.subTest(name):
                self.assertIn(name, probe.changed_tables(OLD_FACTS, new))
        # The old table kept, and a second one bound after it, which
        # facts() would read instead: the first-definition comparison this
        # replaces passed it.
        self.assertEqual(probe.changed_tables(OLD_FACTS,
                                              OLD_FACTS + "\n_FACTS = {}\n"),
                         ["_FACTS bound 2 times"])
        swapped = OLD_FACTS.replace(
            "#: Every mask.\n_MASKS = (\n    0x0,\n)\n", "").replace(
            "class Facts", "#: Every mask.\n_MASKS = (\n    0x0,\n)\n\n\n"
                           "class Facts")
        self.assertEqual(probe.changed_tables(OLD_FACTS, swapped), ["_FACTS"],
                         "a table kept but moved past the next is not where "
                         "it stood")
        # Whatever a run wrote, the next run for the same game holds.
        regrown = grown.replace("_MECH = {\n}", "_MECH = {\n    1: 2,\n}")
        self.assertEqual(probe.changed_tables(grown, regrown), ["_MECH"])

    def test_the_names_held_are_every_name_block_facts_binds_once(self):
        """The held set is derived, never listed: it is every name the
        module binds, which is its own namespace (no helper is left out),
        and each is bound exactly once, so the module as it stands passes
        its own gate."""
        from heaton_voxel.craft import block_facts

        with open(block_facts.__file__, encoding="utf-8") as handle:
            text = handle.read()
        held = probe.bindings(text)
        self.assertEqual(set(held), {
            name for name in vars(block_facts)
            if not (name.startswith("__") and name.endswith("__"))})
        self.assertEqual({name: count for name, count in held.items()
                          if count != 1}, {})
        self.assertEqual(probe.changed_tables(text, text), [])

    def test_a_tag_appended_and_a_section_before_blocks_are_allowed(self):
        new = OLD_FIXTURE.replace(
            '  "logs": ["minecraft:oak_log"]\n',
            '  "logs": ["minecraft:oak_log"],\n  "slabs": []\n').replace(
            ' "blocks": {', ' "signals": [\n  [0]\n ],\n "blocks": {')
        self.assertEqual(probe.changed_sections(OLD_FIXTURE, new), [])

    def test_anything_else_is_named(self):
        cases = {
            "blocks": OLD_FIXTURE.replace('{"shape":[0]}', '{"shape":[1]}'),
            "tags": OLD_FIXTURE.replace('["minecraft:oak_log"]', '[]'),
            "the order of the sections": OLD_FIXTURE.replace(
                ' }\n}\n', ' },\n "signals": [\n ]\n}\n'),
        }
        for words, new in cases.items():
            with self.subTest(words):
                self.assertIn(words, probe.changed_sections(OLD_FIXTURE, new))

    def test_nothing_passes_the_gate_that_changes_what_it_must_keep(self):
        """``check_unchanged`` over files written in a temporary directory:
        a composition that keeps every old table and section passes, one
        that moves an old table, binds one twice or moves a blocks line is
        refused naming it, and a run for another game is not held to the
        old tables at all."""
        from unittest import mock

        def fixture(shape, tags):
            masks = ["0" * 64]
            return "\n".join([
                "{", ' "game": "26.3",', ' "tags": {', *tags, " },",
                ' "masks": [', f'  "{masks[0]}"', " ],",
                ' "faces": [', "  [0,0,0,0,0,0]", " ],",
                ' "collision_masks": [', f'  "{masks[0]}"', " ],",
                ' "collision_faces": [', "  [0,0,0,0,0,0]", " ],",
                ' "blocks": {',
                f'  "minecraft:air": {{"flow":[1,0,0,0],"shape":{shape}}}',
                " }", "}", ""])

        old_shape = "[-1,0,0,0,0,0,0,0,0,0,1,0]"
        old = fixture(old_shape, ['  "air": ["minecraft:air"]'])
        directory = tempfile.mkdtemp(prefix="probe-gate-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        paths = {name: os.path.join(directory, name) for name in
                 ("block_shapes.json", "block_facts.py", "block_registry.py",
                  "composed.json")}
        registry = 'GAME_VERSION = "26.3"\n'
        for name, body in (("block_shapes.json", old),
                           ("block_facts.py", OLD_FACTS),
                           ("block_registry.py", registry)):
            with open(paths[name], "w", encoding="utf-8") as handle:
                handle.write(body)

        def gate(game, fixture_text, facts_text, registry_text=registry):
            with open(paths["composed.json"], "w", encoding="utf-8") as handle:
                handle.write(fixture_text)
            with mock.patch.multiple(
                    probe, FIXTURE_BLOCK_SHAPES=paths["block_shapes.json"],
                    FACTS_OUT=paths["block_facts.py"],
                    REGISTRY_OUT=paths["block_registry.py"]):
                return probe.check_unchanged(game, paths["composed.json"],
                                             fixture_text, facts_text,
                                             registry_text)

        grown = fixture(old_shape, ['  "air": ["minecraft:air"],',
                                    '  "logs": []'])
        self.assertTrue(gate("26.3", grown, OLD_FACTS + "\n_MECH = {\n}\n"))
        with self.assertRaises(SystemExit) as caught:
            gate("26.3", grown, OLD_FACTS.replace("(1, 2)", "(1, 3)"))
        self.assertIn("block_facts.py _FACTS", str(caught.exception))
        self.assertIn("nothing written", str(caught.exception))
        with self.assertRaises(SystemExit) as caught:
            gate("26.3", grown, OLD_FACTS + "\n_FACTS = {}\n")
        self.assertIn("block_facts.py _FACTS bound 2 times",
                      str(caught.exception))
        moved = fixture("[0,0,0,0,0,0,0,0,0,0,1,0]",
                        ['  "air": ["minecraft:air"]'])
        with self.assertRaises(SystemExit) as caught:
            gate("26.3", moved, OLD_FACTS)
        self.assertIn("block_shapes.json blocks", str(caught.exception))
        self.assertIn("states, as read", str(caught.exception))
        with self.assertRaises(SystemExit) as caught:
            gate("26.3", old, OLD_FACTS, registry + "# moved\n")
        self.assertIn("block_registry.py", str(caught.exception))
        self.assertFalse(gate("26.4", moved, OLD_FACTS),
                         "another game's run is not held to these tables")

        # block_facts.py says which game: gone, or without its line, while
        # the fixture or the registry names the game being run, nothing is
        # held and so nothing may be written.
        def unreadable(facts, registry_text=registry, fixture_text=old):
            for name, body in (("block_facts.py", facts),
                               ("block_registry.py", registry_text),
                               ("block_shapes.json", fixture_text)):
                if body is None:
                    if os.path.exists(paths[name]):
                        os.remove(paths[name])
                else:
                    with open(paths[name], "w", encoding="utf-8") as handle:
                        handle.write(body)
            return gate("26.3", moved, OLD_FACTS)

        quoted = OLD_FACTS.replace('GAME_VERSION = "26.3"',
                                   "GAME_VERSION = '26.3'")
        for facts, registry_text, fixture_text, words in (
                (None, registry, old, "missing"),
                (quoted, registry, old, "without its GAME_VERSION line"),
                (None, 'GAME_VERSION = "26.2"\n', old, 'fixture\'s "game"'),
                (None, registry, old.replace('"26.3"', '"26.2"'),
                 "block_registry.py's GAME_VERSION")):
            with self.subTest(words):
                with self.assertRaises(SystemExit) as caught:
                    unreadable(facts, registry_text, fixture_text)
                self.assertIn(words, str(caught.exception))
                self.assertIn("nothing written", str(caught.exception))
        self.assertFalse(unreadable(None, 'GAME_VERSION = "26.2"\n',
                                    old.replace('"26.3"', '"26.2"')),
                         "nothing names the game: a first run, held to nothing")
        with self.assertRaises(SystemExit) as caught:
            unreadable(OLD_FACTS, None, old)
        self.assertIn("block_registry.py, which is missing",
                      str(caught.exception))
        with self.assertRaises(SystemExit) as caught:
            unreadable(OLD_FACTS, registry, None)
        self.assertIn("block_shapes.json, which is missing",
                      str(caught.exception))

    def test_composed_tables_import_their_composed_registry(self):
        registry = 'BLOCK_IDS = frozenset(("minecraft:a",))\n'
        facts = ("from ..block_defaults import default_properties\n"
                 "from .block_registry import BLOCK_IDS\n"
                 "def known(name):\n    return name in BLOCK_IDS\n")
        module = probe.composed_facts(facts, registry)
        self.assertTrue(module.known("minecraft:a"))
        self.assertFalse(module.known("minecraft:stone"),
                         "the composed registry's, not the one on disk")
        self.assertNotIn(probe.COMPOSED, sys.modules)
        self.assertNotIn(f"{probe.COMPOSED}.block_registry", sys.modules)


class HeldAnswersTests(unittest.TestCase):
    """The old tables held by what they answer, not by their text alone:
    the composed module read back state by state, so a composition that
    changes what a held table answers is refused whatever text did it --
    the ways that bind no name the gate can count among them."""

    def test_a_held_table_is_held_by_what_it_answers(self):
        import fixtures
        from heaton_voxel.craft import block_facts, block_registry

        wanted = {"minecraft:oak_stairs", "minecraft:acacia_fence_gate",
                  "minecraft:stone", "minecraft:air", "minecraft:water",
                  "minecraft:lava", "minecraft:oak_leaves",
                  "minecraft:sea_pickle"}
        states = [row for row in fixtures.block_shapes() if row[0] in wanted]
        with open(block_facts.__file__, encoding="utf-8") as handle:
            facts = handle.read()
        with open(block_registry.__file__, encoding="utf-8") as handle:
            registry = handle.read()
        self.assertEqual(probe.held_answers(
            probe.composed_facts(facts, registry), states), [])
        for extra, first in (
                ("_LIKE['minecraft:oak_stairs'] = 'minecraft:stone'",
                 "facts minecraft:oak_stairs"),
                ("_LIKE.update(_MECH_LIKE)", "facts minecraft:acacia_fence_gate"),
                ("globals()['_FACTS'] = {}", "facts minecraft:acacia_fence_gate"),
                ("Facts.solid = property(lambda self: True)", "facts minecraft:air"),
                ("Facts.holds = lambda self, face, center=False: True",
                 "facts minecraft:acacia_fence_gate"),
                ("_NOT_IN_HEIGHTMAP.__init__()", None),
                ("_LEAVES.__class__.__len__", None)):
            with self.subTest(extra):
                composed = facts + "\n" + extra + "\n"
                self.assertEqual(probe.changed_tables(facts, composed), [],
                                 "nothing the text gate counts")
                wrong = probe.held_answers(
                    probe.composed_facts(composed, registry), states)
                if first is None:
                    self.assertEqual(wrong, [], "changes nothing it answers")
                else:
                    self.assertTrue(wrong and wrong[0].startswith(first),
                                    wrong[:3])
                    if "holds" in extra:
                        self.assertTrue(wrong[0].endswith(".holds"),
                                        "every field right, holds() wrong")
        wrong = probe.held_answers(probe.composed_facts(
            facts + "\n_q = [(_LEAVES := frozenset()) for _ in (0,)]\n",
            registry), states)
        self.assertEqual(wrong, ["in_heightmap minecraft:oak_leaves"],
                         "a walrus in a comprehension, read back as well as "
                         "counted")
        wrong = probe.held_answers(probe.composed_facts(
            facts, registry + "\nBLOCK_IDS = BLOCK_IDS | "
            f"{{{probe.NO_SUCH_BLOCK!r}}}\n"), states)
        self.assertEqual(wrong, [f"known {probe.NO_SUCH_BLOCK}"])


class WriteAllTests(unittest.TestCase):
    """The probe's write: every file whole to a temporary file beside its
    target, and only once all are written, each renamed over its target,
    a rename Windows refuses while another process holds a file waited
    out as the library's ``atomic_write`` waits it out -- or, failing
    before the renames, every target as it stood."""

    def directory(self) -> str:
        directory = tempfile.mkdtemp(prefix="probe-write-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        return directory

    @staticmethod
    def refused() -> PermissionError:
        """What Windows raises for a rename while a scanner holds a file."""
        return PermissionError(13, "The process cannot access the file "
                                   "because it is being used by another "
                                   "process")

    def test_finished_files_are_renamed_over_their_targets(self):
        directory = self.directory()
        paths = [os.path.join(directory, name)
                 for name in ("a.json", "b.py", "c.py")]
        for path in paths[:2]:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("old\n")
        probe.write_all([(path, f"new {i}\n") for i, path in enumerate(paths)])
        for i, path in enumerate(paths):
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(), f"new {i}\n".encode(),
                                 "the text as composed, newlines and all")
        self.assertEqual(sorted(os.listdir(directory)),
                         ["a.json", "b.py", "c.py"], "no temporary file left")

    @unittest.skipIf(sys.platform == "win32", "Windows has no POSIX file "
                     "modes; chmod sets read-only and no more")
    def test_a_finished_file_has_its_targets_mode_or_a_new_files(self):
        """``mkstemp`` makes a file ``0o600``: one written over a target
        takes the target's mode, and one where nothing stood the mode
        ``open()`` would give it, ``0o666`` less the umask -- held at
        ``0o022`` here, so that the three modes differ whatever the
        machine's own umask is."""
        self.addCleanup(os.umask, os.umask(0o022))
        directory = self.directory()
        replaced, created = (os.path.join(directory, name)
                             for name in ("a.json", "c.py"))
        with open(replaced, "w", encoding="utf-8") as handle:
            handle.write("old\n")
        os.chmod(replaced, 0o640)
        probe.write_all([(replaced, "new 0\n"), (created, "new 1\n")])
        self.assertEqual(stat.S_IMODE(os.stat(replaced).st_mode), 0o640,
                         "the mode of the file it replaced")
        self.assertEqual(stat.S_IMODE(os.stat(created).st_mode), 0o644,
                         "a file that was not there: a new file's mode, not "
                         "mkstemp's 0o600")

    def test_a_rename_held_up_for_a_moment_is_waited_out(self):
        """Windows refuses a rename while another process holds either
        file, and a virus scanner or the search indexer opens a file the
        moment it is written, so each rename goes through
        ``heaton_voxel.nbt._replace`` and waits the hold out as
        ``atomic_write`` does: here with Windows' refusal turned on
        wherever the test runs, and the waits not slept."""
        from unittest import mock

        from heaton_voxel import nbt

        directory = self.directory()
        paths = [os.path.join(directory, name) for name in ("a.json", "b.py")]
        real = os.replace
        renames = []

        def held_twice(source, target):
            renames.append(target)
            if len(renames) <= 2:
                raise self.refused()
            real(source, target)

        with mock.patch.object(nbt, "_RENAME_REFUSED_WHILE_OPEN", True), \
                mock.patch("os.replace", side_effect=held_twice), \
                mock.patch.object(nbt.time, "sleep") as sleep:
            probe.write_all([(path, f"new {i}\n")
                             for i, path in enumerate(paths)])
        for i, path in enumerate(paths):
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(), f"new {i}\n".encode())
        self.assertEqual(renames, [paths[0]] * 3 + [paths[1]])
        self.assertEqual([call.args[0] for call in sleep.call_args_list],
                         [0.05, 0.1])
        self.assertEqual(sorted(os.listdir(directory)), ["a.json", "b.py"],
                         "no temporary file left")

    def test_a_hold_past_the_waits_leaves_the_rest_as_they_stood(self):
        """A refusal that outlasts the waits is raised as it came: the
        targets renamed before it are new, it and those after it as they
        stood, and no temporary file is left -- the mix a rerun heals."""
        from unittest import mock

        from heaton_voxel import nbt

        directory = self.directory()
        paths = [os.path.join(directory, name)
                 for name in ("a.json", "b.py", "c.py")]
        for path in paths:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("old\n")
        real = os.replace

        def held(source, target):
            if target == paths[1]:
                raise self.refused()
            real(source, target)

        with mock.patch.object(nbt, "_RENAME_REFUSED_WHILE_OPEN", True), \
                mock.patch("os.replace", side_effect=held), \
                mock.patch.object(nbt.time, "sleep") as sleep:
            with self.assertRaises(PermissionError):
                probe.write_all([(path, "new\n") for path in paths])
        self.assertEqual([call.args[0] for call in sleep.call_args_list],
                         list(nbt._REPLACE_WAITS))
        for path, text in zip(paths, ("new\n", "old\n", "old\n")):
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), text, os.path.basename(path))
        self.assertEqual(sorted(os.listdir(directory)),
                         ["a.json", "b.py", "c.py"], "no temporary file left")

    def test_nothing_is_renamed_unless_every_file_is_written(self):
        directory = self.directory()
        paths = [os.path.join(directory, "a.json"),
                 os.path.join(directory, "b.py"),
                 os.path.join(directory, "missing", "c.py")]
        for path in paths[:2]:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("old\n")
        with self.assertRaises(OSError):
            probe.write_all([(path, "new\n") for path in paths])
        for path in paths[:2]:
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "old\n")
        self.assertEqual(sorted(os.listdir(directory)), ["a.json", "b.py"],
                         "no temporary file left")


class GeneratedConstantsTests(unittest.TestCase):
    """The generated module's literal tables are the probe's own constants
    and the fixture's facts, so neither can drift from the other."""

    def test_the_generated_constants_are_the_probes_and_the_fixtures(self):
        import fixtures
        from heaton_voxel.craft import block_facts

        self.assertEqual(block_facts.FOOTING_KINDS, probe.FOOTING_KINDS)
        self.assertEqual(block_facts.FOOTING_KINDS[:len(probe.FOOTING_SHAPES)],
                         probe.FOOTING_SHAPES)
        self.assertEqual(block_facts.WIRE_SIDES, probe.WIRE_SIDES)
        self.assertEqual(block_facts.WORLD, probe.WORLD)
        self.assertEqual(block_facts.NO_SIGNAL, probe.NO_SIGNAL)
        self.assertEqual(block_facts._SLOTS_UNKNOWN,
                         fixtures.machine_facts().slots_unknown)

    def test_the_signal_readers_comment_names_the_propagation_methods(self):
        """The comment over ``SIGNAL_READERS`` names ``SIGNAL_METHODS``,
        which the probe holds to the methods ``SignalGetter`` declares, and
        no other method of a getter."""
        from heaton_voxel.craft import block_facts

        with open(block_facts.__file__, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
        end = lines.index("SIGNAL_READERS = (")
        start = end
        while lines[start - 1].startswith("#:"):
            start -= 1
        comment = " ".join(lines[start:end])
        named = set(re.findall(r"``((?:get|has)[A-Z][A-Za-z]*)``", comment))
        self.assertEqual(named, set(probe.SIGNAL_METHODS))


class FarmTagsTests(unittest.TestCase):
    """The farms' two tags are vendored after the rest, as the fixture's
    contract asks, and the ``solid`` column survey's farmland rule reads
    is the game's own ``isSolid``, by the probe's own account of it."""

    #: Appended for the farms (core set, group 3), in this order.
    FARM_TAGS = ["maintains_farmland", "does_not_block_hoppers"]
    #: Appended after them for the harvester (later track, group 9).
    HARVESTER_TAGS = ["supports_nether_wart"]

    def test_the_farms_tags_are_appended_after_the_rest(self):
        from fixtures import FIXTURE_BLOCK_SHAPES

        names = list(probe.VENDORED_TAGS)
        tail = self.FARM_TAGS + self.HARVESTER_TAGS
        self.assertEqual(names[-len(tail):], tail)
        with open(FIXTURE_BLOCK_SHAPES, encoding="utf-8") as handle:
            vendored = list(json.load(handle)["tags"])
        held = names[:len(vendored)]
        self.assertEqual(vendored[:len(held)], held,
                         "a tag is appended, never put among the vendored")

    def test_the_fixture_vendors_every_tag_in_order(self):
        """Red until run G-S appends the harvester's tag,
        ``supports_nether_wart``."""
        from fixtures import FIXTURE_BLOCK_SHAPES

        with open(FIXTURE_BLOCK_SHAPES, encoding="utf-8") as handle:
            vendored = list(json.load(handle)["tags"])
        self.assertEqual(vendored, list(probe.VENDORED_TAGS))

    def test_wart_is_vendored_and_no_footing_tag(self):
        """The harvester's tag is vendored for survey's copy of it, and is
        no footing tag: a footing rule may not change for the game it was
        read from, so ``block_facts`` keeps wart unmodeled."""
        self.assertIn("supports_nether_wart", probe.VENDORED_TAGS)
        self.assertNotIn("supports_nether_wart", probe.FOOTING_TAGS)
        self.assertNotIn("#supports_nether_wart", probe.FOOTING_KINDS)

    def test_solid_is_the_games_is_solid(self):
        """The Java run sets ``solid`` from ``state.isSolid()`` -- what
        ``FarmlandBlock.canSurvive`` asks of the block over it -- writes it
        eighth on the line, and the reader takes the eighth field as
        ``solid`` and nothing else from it."""
        with open(probe.__file__, encoding="utf-8") as handle:
            source = " ".join(handle.read().split())
        self.assertEqual(source.count("boolean solid = state.isSolid();"), 1)
        start = source.index("StringBuilder line = new StringBuilder(",
                             source.index("boolean solid = state.isSolid();"))
        body = source[start:source.index(");", start)]
        body = body.removeprefix("StringBuilder line = new StringBuilder(")
        fields = [field.strip() for field in body.split('+ "\\\\t" +')]
        self.assertEqual(len(fields), 13, fields)
        self.assertEqual(fields[7], "(solid ? 1 : 0)")

        def read(line):
            directory = tempfile.mkdtemp(prefix="probe-solid-")
            self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
            path = os.path.join(directory, "shapes.tsv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(line + "\n")
            (_, _, found), = probe.read_states(path)
            return found

        fields = state_line().split("\t")
        self.assertEqual(fields[7], "0")
        plain = read("\t".join(fields))
        fields[7] = "1"
        solid = read("\t".join(fields))
        self.assertFalse(plain.solid)
        self.assertTrue(solid.solid)
        self.assertEqual(solid._replace(solid=False), plain)


if __name__ == "__main__":
    unittest.main()
