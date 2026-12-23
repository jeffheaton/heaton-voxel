"""Builder.machine, the writer: every check and refusal, claims, the write,
verify and finish -- and beneath them the stone scenes every machine test
builds on (``SceneTests``), how a cell a machine laid may stand once it
plays (``PlayTableTests``), the proof looked up for a layout over patched
verdict tables (``ProofLookupTests``), and the signal check and ``verify``
over a world (``StandingTests``).

The writer's own classes, from ``ArgumentTests`` to ``ResultTests``, run
every check of ``Builder.machine`` in its order over stone scenes, on
verdict and play tables each test patches (``WriterCase``): never the
shipped ``proven.py``, whose verdicts the game's runs vendor and which a
new run moves; a layout no verdict covers is written with
``proof="static"`` said out loud. A block no part constructor admits -- a
rail, TNT, lava, flowing water, an observer, a door -- is read into a
circuit as a found part, and a retracted piston as its part
(``found_part``, a column read off a schematic), and the writer's branches
no circuit can reach yet -- a need -- by patching ``Circuit`` for the one
test. A tiled layout's proof is ``TiledWriterTests``': ``tiled`` under
verdicts for counts 1, 2 and 3 and a tiling table each test makes, and the
static refusal it always met under none. What a machine's blocks hold, the
item frames and minecarts it
stands, and the world its items meet, are
``tests/test_machine_contents.py``'s; a cart refused in a world under the
minecart experiment is ``FeatureTests``'.

What the game answered is held apart, on the shipped tables and nothing
patched: ``ShippedTests`` -- the twin the game failed refused as failed
whatever ``proof=`` says, a switch already running left as it stands
under the shipped play table, and the stand-in verdicts the writer's tests
patch in held to the shipped ones -- and the last three methods of
``PlayTableTests``: the shipped ``proven.PLAYED`` holding the slice's
play; every play a choice ever named still played as the game's runs take
choices over, a locked hopper, a triggered dropper, a piston's base
found extended, and the observer, the daylight detector, the torches and
the comparator the first group's runs showed, and the iron and oak trapdoors
the second group's showed, standing by the shipped table alone; and no
named choice
it covers, which would be stale. The switch's own verdicts, measures and snapshots are
``tests/test_lamp_switch.py``'s ``ProofTests`` and ``ShippedTests``.

Every refusal is held to the region bytes and the entity bytes of a fresh
copy -- every file under the world's ``entities`` folder, which a scene
has only where ``old_entities=`` names a chunk -- through
:meth:`tests.machine_scene.MachineSceneCase.assertNothingWritten`, never to
a message alone. Every class here is defined once; a later task adds its
methods to the class an earlier one made (``DefinedOnceTests``).
"""

from __future__ import annotations

import ast
import importlib
import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from typing import NamedTuple
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_registry import (  # noqa: E402
    BLOCK_IDS,
    properties_of,
)
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import (  # noqa: E402
    _same_crown,
    _same_standing,
)
from heaton_voxel.craft.build.machines import proven, standing  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Flight,
    HAND,
    Net,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _ASPECT,
    _BORDER_ASPECT,
    _FLIGHT_ASPECT,
    _FLIGHT_BORDER_ASPECT,
    _PLAY,
    _RIDER_ASPECT,
    _SKY_ASPECT,
    MachineMixin,
    MachineResult,
    _chunk_borders,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    PROOF_LEVELS,
    Proof,
    proof_of,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    NEVER_PLAY,
    hash_class,
    nearest_interior,
    site_class,
    verdict_for,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    _PLAY_CHOICES,
    SignalCheck,
    flight_poses,
    motion_check,
    played,
    signal_check,
    verify,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.redstone import Finding, RestFault  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    Leak, ReachMap, Unsupported, reachable)
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_COMPOUND,
    TAG_STRING,
    NBTError,
    TagCompound,
    TagInt,
    TagList,
    TagString,
)
from heaton_voxel.schem import Schematic, SchemImportResult  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from heaton_voxel.world.dimension import Dimension  # noqa: E402
from heaton_voxel.world.results import (  # noqa: E402
    HeightmapResult,
    LightResetResult,
)
from tests import machine_scene  # noqa: E402
from tests.machine_scene import (  # noqa: E402
    BOTTOM,
    CHUNKS,
    FLOOR,
    MachineSceneCase,
    regions,
)
from tests.test_machine_words import barred_words  # noqa: E402

STONE = "minecraft:stone"
GOLD = "minecraft:gold_block"


class SceneTests(MachineSceneCase):
    """Each remembered scene is the scene the library builds, byte for
    byte, and holds the chunks it says it holds: a memo held to what it
    stands in for."""

    #: (version, older, newer, old_entities): every kind of scene the
    #: writer's tests build on -- 26.4, 26.3 and 26.2; a 26.4 world with a
    #: chunk left at 26.3, and a 26.3 world with one left at 26.2; a 26.3
    #: world with a chunk newer than it, and a 26.2 world with one; and a
    #: 26.4 world with an entity chunk left at 26.3, and a 26.3 world with
    #: one left at 26.2 -- each ``older=``, ``newer=`` and
    #: ``old_entities=`` under every level.dat that has a version before or
    #: after it (``machine_scene.BEFORE``, ``AFTER``).
    CASES = ((5141, (), (), ()), (5023, (), (), ()), (4903, (), (), ()),
             (5141, ((1, 0),), (), ()), (5023, ((1, 0),), (), ()),
             (5023, (), ((1, 0),), ()), (4903, (), ((1, 0),), ()),
             (5141, (), (), ((1, 0),)), (5023, (), (), ((1, 0),)))

    def assertSameListing(self, found, expected, msg):
        """Two listings, every directory and every file's name, mode and
        bytes alike -- the bytes compared whole, never diffed."""
        (directories, files), (want_directories, want_files) = found, expected
        self.assertEqual(directories, want_directories, msg)
        self.assertEqual([(name, mode) for name, _, mode in files],
                         [(name, mode) for name, _, mode in want_files], msg)
        for (name, data, _), (_, want, _) in zip(files, want_files):
            self.assertTrue(data == want, f"{msg}: {name} differs")

    def test_a_remembered_scene_is_the_scene_built(self):
        """Two copies of each scene -- the second, at least, written from
        what the first left remembered -- are a fresh build into an empty
        directory, file for file and byte for byte, and each is a directory
        of its own."""
        for version, older, newer, old_entities in self.CASES:
            with self.subTest(version=version, older=older, newer=newer,
                              old_entities=old_entities):
                first, _ = self.scene(version, older=older, newer=newer,
                                      old_entities=old_entities)
                second, _ = self.scene(version, older=older, newer=newer,
                                       old_entities=old_entities)
                self.assertNotEqual(first, second)
                fresh = tempfile.mkdtemp(prefix="machine-scene-fresh-")
                self.addCleanup(shutil.rmtree, fresh, ignore_errors=True)
                expected = machine_scene.build(fresh, version, older=older,
                                               newer=newer,
                                               old_entities=old_entities)
                self.assertSameListing(machine_scene._listing(fresh),
                                       expected, "what build returns")
                for directory in (first, second):
                    self.assertSameListing(machine_scene._listing(directory),
                                           expected, f"{version}, {directory}")
                # Built once: a later copy, its chunks named in any order or
                # twice over, is written from the memo, never built again.
                with mock.patch.object(machine_scene, "build",
                                       side_effect=AssertionError("built")):
                    third, _ = self.scene(
                        version, older=list(older) * 2,
                        newer=list(reversed(newer)),
                        old_entities=list(old_entities) * 2)
                self.assertSameListing(machine_scene._listing(third),
                                       expected, "from the memo")

    def test_its_chunks_are_at_the_versions_it_says(self):
        """level.dat at the scene's version, and the player it names
        standing on the floor in the overworld; every chunk of CHUNKS, and
        no other, finished at that version but those older= and newer=
        name; stone from y=56 to the floor at 63, air under and over it,
        and the heightmaps standing on the floor; and no entity storage
        but an entity chunk at the version before the level.dat's
        (``machine_scene.BEFORE``) holding no entity in each chunk
        old_entities= names."""
        for version, older, newer, old_entities in self.CASES:
            with self.subTest(version=version, older=older, newer=newer,
                              old_entities=old_entities):
                directory, save = self.scene(version, older=older,
                                             newer=newer,
                                             old_entities=old_entities)
                self.assertEqual(int(save.level.root["Data"]["DataVersion"]),
                                 version)
                self.assertEqual(save.player_dimension(), "minecraft:overworld")
                self.assertEqual(save.player_position(), machine_scene.PLAYER_AT)
                self.assertTrue(os.path.isfile(os.path.join(
                    directory, machine_scene.PLAYER_FILE)))
                dim = save.dimension()
                found = {chunk: dim.blocks(*chunk).data_version
                         for chunk in CHUNKS}
                expected = {chunk: machine_scene.BEFORE[version]
                            if chunk in older
                            else machine_scene.AFTER[version]
                            if chunk in newer else version
                            for chunk in CHUNKS}
                self.assertEqual(found, expected)
                self.assertTrue(all(dim.blocks(*chunk).finished
                                    for chunk in CHUNKS))
                for chunk in ((-2, 0), (3, 0), (0, -2), (0, 3)):
                    self.assertIsNone(dim.blocks(*chunk), chunk)
                self.assertEqual(sorted(regions(directory)),
                                 ["r.-1.-1.mca", "r.-1.0.mca", "r.0.-1.mca",
                                  "r.0.0.mca"])
                for x, z in ((-16, -16), (47, 47), (0, 0), (17, 5), (-1, 40)):
                    column = [save.get_block(x, y, z).name
                              for y in range(BOTTOM - 1, FLOOR + 2)]
                    self.assertEqual(column, ["minecraft:air"]
                                     + [STONE] * (FLOOR - BOTTOM + 1)
                                     + ["minecraft:air"], (x, z))
                    self.assertEqual(save.surface_y(x, z), FLOOR, (x, z))
                    self.assertEqual(save.surface_y(x, z, "WORLD_SURFACE"),
                                     FLOOR, (x, z))
                stored = {chunk: dim.entity_chunk(*chunk) for chunk in CHUNKS}
                self.assertEqual(
                    sorted(chunk for chunk, held in stored.items()
                           if held is not None), list(old_entities))
                for chunk in old_entities:
                    data = stored[chunk].data
                    self.assertEqual(int(data["DataVersion"]),
                                     machine_scene.BEFORE[version], chunk)
                    self.assertEqual(list(data["Entities"]), [], chunk)
                self.assertEqual(sorted(machine_scene.entity_regions(
                    directory)), ["r.0.0.mca"] if old_entities else [])

    def test_an_old_entities_scene_holds_its_entity_chunk_at_5023(self):
        """A 26.4 scene with old_entities=((1, 0),): chunk (1, 0)'s terrain
        at 5141 like every other chunk, and its entity chunk at 5023,
        holding no entity, in the one entity file the scene has; read
        through the library as the writer reads one -- what stands there is
        nothing, and the DataVersion it is stored at 26.3's."""
        directory, save = self.scene(5141, old_entities=((1, 0),))
        dim = save.dimension()
        self.assertEqual(dim.blocks(1, 0).data_version, 5141)
        self.assertEqual(int(dim.entity_chunk(1, 0).data["DataVersion"]),
                         machine_scene.OLD_ENTITIES)
        self.assertEqual(machine_scene.OLD_ENTITIES, 5023)
        self.assertEqual(save.entities_in((16, 0, 0), (31, 319, 15)).entities,
                         [])
        files = machine_scene.entity_regions(directory)
        self.assertEqual(sorted(files), ["r.0.0.mca"])
        self.assertEqual(regions(directory).entities, files)
        self.assertEqual(machine_scene.entity_regions(self.scene()[0]), {})

    def test_each_copy_is_its_own_and_goes_with_its_test(self):
        """A write saved into one copy is in no copy made after it, and a
        copy is removed with the test that made it."""
        directory, save = self.scene()
        self.assertTrue(save.set_block(0, 64, 0, GOLD))
        save.save()
        _, other = self.scene()
        self.assertEqual(other.get_block(0, 64, 0).name, "minecraft:air")

        holder = unittest.TestCase()
        made, _ = machine_scene.scene(holder, 4903)
        self.assertTrue(os.path.isdir(made))
        holder.doCleanups()
        self.assertFalse(os.path.exists(made))

    def test_a_scene_no_world_holds_is_refused_before_anything_is_made(self):
        """A version that is none of 4903, 5023 and 5141, a chunk outside
        the scene, older= under 4903 and newer= under 5141: each a
        ValueError, and no directory made for it."""
        cases = {
            "another version": dict(version=4904),
            "a bool": dict(version=True),
            "a float": dict(version=5141.0),
            "older under 4903": dict(version=4903, older=[(1, 0)]),
            "newer under 5141": dict(version=5141, newer=[(1, 0)]),
            "old_entities under 4903": dict(version=4903,
                                            old_entities=[(1, 0)]),
            "an old entity chunk past the scene": dict(old_entities=[(0, 3)]),
            "a chunk past the scene": dict(older=[(3, 0)]),
            "a chunk not a pair": dict(older=[(1, 0, 0)]),
            "a chunk of floats": dict(older=[(1.0, 0)]),
        }
        for name, kwargs in cases.items():
            with self.subTest(name):
                with mock.patch.object(machine_scene.tempfile, "mkdtemp",
                                       side_effect=AssertionError("made")):
                    with self.assertRaises(ValueError):
                        machine_scene.scene(self, **kwargs)

    def test_nothing_written_holds_a_call_to_every_kind_of_write(self):
        """The assertion every refusal is held to passes on a session that
        did nothing, and fails on each thing a call could leave behind: a
        journaled write, a write the journal never saw, a draw from the
        rng, and a reservation -- so a refusal test that passes it is not
        passing it by default -- and on each it holds alone, the bytes on
        disk the same: a journal entry, a machine's claim, a machine's
        record and an entity counted; and on the entity files, which it
        holds byte for byte beside the region files: an entity file made,
        and an entity written into one a scene holds, behind the Builder's
        back. A ``before`` that carries no entity files is refused."""
        def session():
            directory, save = self.scene()
            b = Builder(save, seed=3)
            return directory, save, b, regions(directory), b.rng.getstate()

        directory, save, b, before, drawn = session()
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

        for name, leave in (
                ("a journal entry", lambda b: b.journal.record(0, 64, 0)),
                ("a claim", lambda b: b._machined.update({(0, 64, 0): "x"})),
                ("a record", lambda b: b._machines.append("x")),
                ("an entity", lambda b: setattr(b, "entities_added", 1))):
            with self.subTest(name):
                directory, save, b, before, drawn = session()
                leave(b)
                with self.assertRaises(AssertionError):
                    self.assertNothingWritten(directory, save, b,
                                              before=before, drawn=drawn)

        directory, save, b, before, drawn = session()
        b.set(0, 64, 0, GOLD)
        with self.assertRaises(AssertionError):
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)

        directory, save, b, before, drawn = session()
        self.assertTrue(save.set_block(0, 64, 0, GOLD))
        with self.assertRaises(AssertionError):
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)

        directory, save, b, before, drawn = session()
        b.rng.random()
        with self.assertRaises(AssertionError):
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)

        # An entity file made behind the Builder's back -- every region
        # file the bytes it was, nothing journaled and nothing counted --
        # and an entity written into one a scene holds: each fails it.
        directory, save, b, before, drawn = session()
        save.dimension().entity_chunk(0, 0, create=True,
                                      data_version=machine_scene.NEWEST)
        with self.assertRaises(AssertionError) as caught:
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)
        self.assertIn("no entity file made or lost", str(caught.exception))
        directory, save = self.scene(old_entities=((1, 0),))
        b = Builder(save, seed=3)
        before, drawn = regions(directory), b.rng.getstate()
        self.assertTrue(save.spawn_entity("minecraft:pig", 20.5, 64.0, 4.5))
        with self.assertRaises(AssertionError) as caught:
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)
        self.assertIn("entities r.0.0.mca differs", str(caught.exception))

        # A reading that carries no entity files cannot hold them.
        directory, save, b, before, drawn = session()
        with self.assertRaises(TypeError):
            self.assertNothingWritten(directory, save, b, before=dict(before),
                                      drawn=drawn)

        directory, save, b, before, drawn = session()
        b.reserve(0, 0, 3, 3, name="garden")
        with self.assertRaises(AssertionError):
            self.assertNothingWritten(directory, save, b, before=before,
                                      drawn=drawn)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn,
                                  reserved={"garden": (0, 0, 3, 3)})


class PlayTableTests(unittest.TestCase):
    """How a cell a machine laid may stand once the machine plays:
    ``_same_standing`` is ``_same_crown`` with the properties the game
    changes in play dropped as well, and nothing else."""

    #: What the comparison drops of each block apart from what it is told
    #: the game changes in play, written out from the game's rules and not
    #: read from the code: the sides, post and in_wall a block update
    #: derives (fences, walls, panes, bars, gates, a stair's shape), and a
    #: door's open and powered. A trapdoor and a gate are no doors, and
    #: dust's sides are the circuit's to say, never derived here. So a
    #: trapdoor's open and powered are dropped only where they are named
    #: played: the shipped ``proven.PLAYED`` names them for the iron and
    #: the oak trapdoor since the hatch's runs (:attr:`GROUP2_SHOWN`), and
    #: by block id, never by being a trapdoor.
    DROPPED = {
        "minecraft:redstone_lamp": frozenset(),
        "minecraft:lever": frozenset(),
        "minecraft:redstone_wire": frozenset(),
        "minecraft:repeater": frozenset(),
        "minecraft:redstone_torch": frozenset(),
        "minecraft:oak_trapdoor": frozenset(),
        "minecraft:oak_fence": frozenset({"east", "north", "south", "west"}),
        "minecraft:glass_pane": frozenset({"east", "north", "south", "west"}),
        "minecraft:iron_bars": frozenset({"east", "north", "south", "west"}),
        "minecraft:cobblestone_wall": frozenset({"east", "north", "south",
                                                 "west", "up"}),
        "minecraft:oak_stairs": frozenset({"shape"}),
        "minecraft:oak_fence_gate": frozenset({"in_wall"}),
        "minecraft:oak_door": frozenset({"open", "powered"}),
        "minecraft:iron_door": frozenset({"open", "powered"}),
    }

    @staticmethod
    def changes(name):
        """``(property, changed state, default state)`` for every value of
        every property of block ``name`` but its default, the rest of the
        state at its defaults."""
        default = BlockState(name).canonical()
        for key, values in sorted(properties_of(name).items()):
            for value in values:
                if value != default.properties[key]:
                    yield key, BlockState(
                        name, {**default.properties, key: value}), default

    def test_it_drops_exactly_what_play_and_updates_change(self):
        """Over blocks of every kind the comparison treats apart, a state
        one property off its default stands as the default exactly when
        that property is derived, a door's play, or named played -- both
        ways round, whatever else is named."""
        for name, dropped in self.DROPPED.items():
            properties = frozenset(properties_of(name))
            self.assertLessEqual(dropped, properties, name)
            for key, changed, default in self.changes(name):
                others = sorted(properties - {key})
                for played in ((), (key,), others[:1], tuple(properties)):
                    with self.subTest(name=name, key=key, played=played):
                        expected = key in dropped or key in played
                        self.assertEqual(
                            _same_standing(changed, default, played),
                            expected, changed)
                        self.assertEqual(
                            _same_standing(default, changed, played),
                            expected, changed)

    def test_with_nothing_played_it_is_same_crown(self):
        """With ``played`` empty -- left out, or an empty list -- it
        answers as ``_same_crown`` over a sample of states: a
        third of the blocks that have properties, by name, and every block
        above, each state one value off its default, every property at its
        last value, a property the block does not take, and blocks side by
        side by name, which are never one block."""
        with_properties = sorted(name for name in BLOCK_IDS
                                 if properties_of(name))
        sample = sorted(set(with_properties[::3]) | set(self.DROPPED))
        pairs = []
        for name in sample:
            pairs += [(changed, default)
                      for _, changed, default in self.changes(name)]
            default = BlockState(name).canonical()
            pairs.append((BlockState(name, {key: values[-1] for key, values
                                            in properties_of(name).items()}),
                          default))
            pairs.append((BlockState(name), default))
            pairs.append((BlockState(name, {**default.properties,
                                            "glowing": "true"}), default))
        names = sorted(BLOCK_IDS)
        pairs += [(BlockState(a), BlockState(b))
                  for a, b in zip(names[::7], names[1::7])]
        disagreeing = []
        for found, expect in pairs:
            crown = _same_crown(found, expect)
            for args in ((), ([],)):
                if _same_standing(found, expect, *args) != crown:
                    disagreeing.append((str(found), str(expect), args))
        self.assertEqual(disagreeing, [])
        self.assertGreater(len(pairs), 1000)

    def test_two_blocks_are_never_one(self):
        """However much is dropped, a cell holding another block does not
        hold the block laid: an oak door is not an iron one, and a lamp is
        not dust."""
        for found, expect in (("minecraft:oak_door", "minecraft:iron_door"),
                              ("minecraft:redstone_lamp",
                               "minecraft:redstone_wire")):
            every = (frozenset(properties_of(found))
                     | frozenset(properties_of(expect)))
            self.assertFalse(_same_standing(BlockState(found),
                                            BlockState(expect), every))

    def test_a_property_left_out_is_its_default(self):
        """A state either side leaves a property out of carries its block's
        default there, as the game loads it (a 26.3 chunk stores a default
        state as its bare id): a bare lamp is an unlit one, and a lit lamp
        stands as one only where ``lit`` is played."""
        bare = BlockState("minecraft:redstone_lamp")
        unlit = BlockState.parse("minecraft:redstone_lamp[lit=false]")
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        self.assertTrue(_same_standing(bare, unlit))
        self.assertTrue(_same_standing(unlit, bare))
        self.assertFalse(_same_standing(lit, bare))
        self.assertTrue(_same_standing(lit, bare, {"lit"}))
        powered = BlockState.parse("minecraft:lever[face=floor,facing=north,"
                                   "powered=true]")
        laid = BlockState.parse("minecraft:lever[face=floor,facing=north]")
        self.assertFalse(_same_standing(powered, laid))
        self.assertTrue(_same_standing(powered, laid, ["powered"]))
        # A lever's default lies on a wall, so a bare one is another lever.
        self.assertFalse(_same_standing(powered, BlockState("minecraft:lever"),
                                        ["powered"]))

    def test_played_is_any_collection_of_names_and_never_one_bare(self):
        """A frozenset, a set, a tuple, a list, a dict's keys or a
        generator of names are all one; a bare name is refused rather than
        read as its letters, which would drop nothing it names."""
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        unlit = BlockState("minecraft:redstone_lamp")
        for played in (frozenset({"lit"}), {"lit"}, ("lit",), ["lit"],
                       {"lit": "why"}.keys(), (name for name in ["lit"])):
            with self.subTest(played=type(played).__name__):
                self.assertTrue(_same_standing(lit, unlit, played))
        with self.assertRaises(TypeError) as caught:
            _same_standing(lit, unlit, "lit")
        self.assertIn("('lit',)", str(caught.exception))

    # -- the play table's entries --------------------------------------------

    #: What the patched table says the game changed in play: what the slice's
    #: traces are expected to show of the lamp switch at work, and a block
    #: they do not.
    TRACED = {
        "minecraft:lever": frozenset({"powered"}),
        "minecraft:redstone_lamp": frozenset({"lit"}),
        "minecraft:redstone_wire": frozenset({"power"}),
        "minecraft:repeater": frozenset({"powered"}),
        "minecraft:stone_button": frozenset({"powered"}),
    }

    def test_each_choice_names_a_property_its_block_has(self):
        """Every named choice is a block the game has and a property that
        block takes, never one of NEVER_PLAY -- the build, which no play
        changes -- and says why the game changes it."""
        for (block, prop), why in sorted(_PLAY_CHOICES.items()):
            with self.subTest(block=block, prop=prop):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertIsInstance(why, str)
                self.assertTrue(why.strip())

    #: The play of the blocks that hold something, which no trace the game's
    #: runs vendored has shown: each block, the property its play moves, and
    #: the game's method that moves it (javap 26.3). No rig's trace sees
    #: these cells change after its wake: each watches its control and what
    #: its part acts on, and a furnace only as it is filled, before it
    #: lights. A comparator's ``powered`` stood here until HopperClock's runs
    #: showed it (:attr:`GROUP1_SHOWN`), and a dispenser's ``triggered``
    #: until FireworkShow's did (:attr:`GROUP8_SHOWN`).
    CONTAINER_CHOICES = {
        ("minecraft:barrel", "open"): "BarrelBlockEntity.updateBlockState",
        ("minecraft:blast_furnace", "lit"):
            "AbstractFurnaceBlockEntity.serverTick",
        ("minecraft:furnace", "lit"): "AbstractFurnaceBlockEntity.serverTick",
        ("minecraft:smoker", "lit"): "AbstractFurnaceBlockEntity.serverTick",
    }

    #: The play of the blocks that hold something which the game's runs of
    #: the part rigs did show, a locked hopper unlocked and a dropper
    #: triggered, each after its rig's wake: named among the choices until
    #: those runs were vendored, and the shipped table's since, with the
    #: game's method that moves it (javap 26.3).
    CONTAINER_SHOWN = {
        ("minecraft:dropper", "triggered"): "DispenserBlock.neighborChanged",
        ("minecraft:hopper", "enabled"): "HopperBlock.checkPoweredState",
    }

    #: The play the game's runs of the core set's first group showed, each
    #: after its case's wake, vendored on 2026-11-30, with the game's method
    #: that moves it (javap 26.3): an observer powered for its pulse
    #: (ObserverTap, ``sensors.json``), a daylight detector's power set from
    #: the sky (NightLights, ``lights.json``, and DaylightClock,
    #: ``clocks.json``), a torch and a wall torch put out by the block they
    #: stand or hang on (SwitchedLights, ``lights.json``, and the wall torch
    #: by RepeaterClock too), and a comparator powered while it gives a
    #: signal (HopperClock, ``clocks.json``). Each was named among the
    #: choices until then -- the torches' and the comparator's since the
    #: model's slice, the two sensors' from the group's own start -- and is
    #: the shipped table's since.
    GROUP1_SHOWN = {
        ("minecraft:comparator", "powered"):
            "ComparatorBlock.refreshOutputState",
        ("minecraft:daylight_detector", "power"):
            "DaylightDetectorBlock.updateSignalStrength",
        ("minecraft:observer", "powered"): "ObserverBlock.tick",
        ("minecraft:redstone_torch", "lit"): "RedstoneTorchBlock.tick",
        ("minecraft:redstone_wall_torch", "lit"): "RedstoneTorchBlock.tick",
    }

    #: The play the game's runs of the core set's second group showed, after
    #: each case's wake, vendored on 2026-11-30, with the game's method that
    #: moves it (javap 26.3): a trapdoor opened and powered by the lever
    #: beside it, iron and oak, in the tick of the pull, and shut and
    #: unpowered in the tick it is pushed back (HatchEntrance,
    #: ``entrances.json``). No choice ever named them: a trapdoor was no
    #: part before the group, and its play is taught by block id, so any
    #: other trapdoor's is not played until a run records it.
    GROUP2_SHOWN = {
        ("minecraft:iron_trapdoor", "open"): "TrapDoorBlock.neighborChanged",
        ("minecraft:iron_trapdoor", "powered"): "TrapDoorBlock.neighborChanged",
        ("minecraft:oak_trapdoor", "open"): "TrapDoorBlock.neighborChanged",
        ("minecraft:oak_trapdoor", "powered"): "TrapDoorBlock.neighborChanged",
    }

    #: The play the game's runs of the later track's eighth group showed,
    #: after each case's wake, vendored on 2026-12-11, with the game's method
    #: that moves it (javap 26.4): a dispenser triggered while the show's
    #: line powers it, as it fires its rocket (FireworkShow, ``shows.json``).
    #: It was named among the choices until then, and is the shipped
    #: table's since. The note block's ``powered`` the same runs taught the
    #: table (NoteSequencer, ``notes.json``) was never a choice: a note
    #: block was no part before the group.
    GROUP8_SHOWN = {
        ("minecraft:dispenser", "triggered"): "DispenserBlock.neighborChanged",
    }

    #: The play of a piston's base, ``extended`` while its arm is out, set
    #: by the game's method named (javap 26.3): named among the choices
    #: until the game's runs of the motion rigs and the retractable bridge
    #: were vendored (2026-11-29), which showed the game changing both, and
    #: the shipped table's since.
    PISTON_SHOWN = {
        ("minecraft:piston", "extended"): "PistonBaseBlock.triggerEvent",
        ("minecraft:sticky_piston", "extended"):
            "PistonBaseBlock.triggerEvent",
    }

    def test_the_choices_are_the_slices_and_the_containers(self):
        """The one play of the model's slice no vendored trace observes --
        a repeater's lock -- and the four of the blocks that hold something
        whose play none observes (:attr:`CONTAINER_CHOICES`): five in all;
        never the hopper's or the dropper's (:attr:`CONTAINER_SHOWN`), a
        piston's or a sticky piston's ``extended`` (:attr:`PISTON_SHOWN`),
        nor the five the first group's runs showed (:attr:`GROUP1_SHOWN`),
        nor the four the second group's showed (:attr:`GROUP2_SHOWN`), nor
        the dispenser's the eighth group's showed (:attr:`GROUP8_SHOWN`),
        which the game's runs showed. A choice the shipped table comes to
        cover is stale, and goes once the game's runs show it."""
        self.assertEqual(sorted(_PLAY_CHOICES), sorted(
            [("minecraft:repeater", "locked"), *self.CONTAINER_CHOICES]))
        self.assertEqual(len(_PLAY_CHOICES), 5)
        for shown in sorted({**self.CONTAINER_SHOWN, **self.PISTON_SHOWN,
                             **self.GROUP1_SHOWN, **self.GROUP2_SHOWN,
                             **self.GROUP8_SHOWN}):
            with self.subTest(shown=shown):
                self.assertNotIn(shown, _PLAY_CHOICES)

    def test_a_pistons_extended_is_the_shipped_tables_and_no_choice(self):
        """Each of the two is ``extended``, a property its block has and
        none of the build's (``NEVER_PLAY``), which
        ``PistonBaseBlock.triggerEvent`` sets as the arm goes out and
        clears as it comes back (javap 26.3). It is no named choice now:
        the shipped ``proven.PLAYED`` lists it, from the game's runs, so
        under the shipped table a piston found out stands, in play, as the
        retracted one its rule laid, and at rest it does not -- while over
        a table patched empty it is another block, since no choice keeps
        it played. A piston turned another way is another block under
        either."""
        for (block, prop), method in sorted(self.PISTON_SHOWN.items()):
            with self.subTest(block=block):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertNotIn((block, prop), _PLAY_CHOICES)
                self.assertIn(prop, proven.PLAYED.get(block, frozenset()),
                              f"the game's runs vendored {block}'s {prop}")
        for block, prop in sorted(self.PISTON_SHOWN):
            out = BlockState.parse(f"{block}[extended=true,facing=up]")
            laid = BlockState.parse(f"{block}[extended=false,facing=up]")
            turned = BlockState.parse(f"{block}[extended=true,facing=down]")
            with self.subTest(stands=block, table="shipped"):
                self.assertTrue(_same_standing(out, laid, played(laid.name)))
                self.assertFalse(_same_crown(out, laid))
                self.assertFalse(
                    _same_standing(turned, laid, played(laid.name)))
            with mock.patch.object(proven, "PLAYED", {}):
                with self.subTest(stands=block, table="empty"):
                    self.assertNotIn(prop, played(laid.name))
                    self.assertFalse(
                        _same_standing(out, laid, played(laid.name)))

    def test_each_play_the_first_group_showed_is_the_shipped_tables(self):
        """Each of the five of :attr:`GROUP1_SHOWN` is a property its block
        has, none of the build's (``NEVER_PLAY``), no named choice now, and
        the shipped ``proven.PLAYED``'s, from the game's runs; so under the
        shipped table a block found as play left it -- an observer powered,
        a detector at another power, a torch or a wall torch out, a
        comparator powered -- stands as the one its rule laid, while one
        turned, inverted or set otherwise does not; and over a table
        patched empty it is another block, since no choice keeps it played
        now. A choice put back would pass the last half: shown on a scratch
        copy, the observer's ``powered`` put back among the choices fails
        it, naming the observer."""
        for (block, prop), method in sorted(self.GROUP1_SHOWN.items()):
            with self.subTest(block=block, prop=prop):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertNotIn((block, prop), _PLAY_CHOICES)
                self.assertTrue(method.strip())
                self.assertIn(prop, proven.PLAYED.get(block, frozenset()),
                              f"the game's runs vendored {block}'s {prop}")
        cases = (
            ("minecraft:observer[facing=up,powered=true]",
             "minecraft:observer[facing=up,powered=false]",
             "minecraft:observer[facing=down,powered=false]"),
            ("minecraft:daylight_detector[inverted=true,power=11]",
             "minecraft:daylight_detector[inverted=true,power=0]",
             "minecraft:daylight_detector[inverted=false,power=0]"),
            ("minecraft:redstone_torch[lit=false]",
             "minecraft:redstone_torch[lit=true]",
             "minecraft:redstone_wall_torch[facing=north,lit=true]"),
            ("minecraft:redstone_wall_torch[facing=east,lit=false]",
             "minecraft:redstone_wall_torch[facing=east,lit=true]",
             "minecraft:redstone_wall_torch[facing=west,lit=true]"),
            ("minecraft:comparator[facing=north,mode=subtract,powered=true]",
             "minecraft:comparator[facing=north,mode=subtract,powered=false]",
             "minecraft:comparator[facing=north,mode=compare,powered=false]"),
        )
        self.assertEqual(sorted({BlockState.parse(laid).name for _, laid, _ in cases}),
                         sorted(block for block, _ in self.GROUP1_SHOWN))
        for found, laid, other in cases:
            found, laid, other = (BlockState.parse(text) for text
                                  in (found, laid, other))
            with self.subTest(stands=laid.name, table="shipped"):
                self.assertTrue(
                    _same_standing(found, laid, played(laid.name)))
                self.assertFalse(_same_crown(found, laid),
                                 "at rest, play is no part of the rule")
                self.assertFalse(
                    _same_standing(other, laid, played(laid.name)))
            with mock.patch.object(proven, "PLAYED", {}):
                with self.subTest(stands=laid.name, table="empty"):
                    self.assertFalse(
                        _same_standing(found, laid, played(laid.name)))

    def test_each_play_the_second_group_showed_is_the_shipped_tables(self):
        """Each of the four of :attr:`GROUP2_SHOWN` is a property its block
        has, none of the build's (``NEVER_PLAY``), no named choice, and the
        shipped ``proven.PLAYED``'s, which holds of the two trapdoors that
        and nothing more; so under the shipped table a trapdoor the lever
        has opened -- ``open`` and ``powered`` -- stands as the shut one its
        rule laid, while one hung on the other half or facing another way
        does not; and over a table patched empty it is another block, as
        :attr:`DROPPED` says of the oak trapdoor with nothing played. A
        trapdoor no run has recorded, spruce here, plays nothing under the
        shipped table: play is taught by block id."""
        for (block, prop), method in sorted(self.GROUP2_SHOWN.items()):
            with self.subTest(block=block, prop=prop):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertNotIn((block, prop), _PLAY_CHOICES)
                self.assertTrue(method.strip())
        for block in ("minecraft:iron_trapdoor", "minecraft:oak_trapdoor"):
            with self.subTest(block=block):
                self.assertEqual(proven.PLAYED.get(block),
                                 frozenset({"open", "powered"}),
                                 f"the game's runs vendored {block}'s play")
        self.assertEqual(sorted(block for block, _ in self.GROUP2_SHOWN),
                         ["minecraft:iron_trapdoor"] * 2
                         + ["minecraft:oak_trapdoor"] * 2)
        for block in ("minecraft:iron_trapdoor", "minecraft:oak_trapdoor"):
            laid = BlockState.parse(f"{block}[facing=south,half=top,open=false,"
                                    f"powered=false,waterlogged=false]")
            found = BlockState.parse(f"{block}[facing=south,half=top,open=true,"
                                     f"powered=true,waterlogged=false]")
            others = (BlockState.parse(f"{block}[facing=south,half=bottom,open=true,"
                                       f"powered=true,waterlogged=false]"),
                      BlockState.parse(f"{block}[facing=north,half=top,open=true,"
                                       f"powered=true,waterlogged=false]"))
            with self.subTest(stands=block, table="shipped"):
                self.assertTrue(_same_standing(found, laid, played(block)))
                self.assertFalse(_same_crown(found, laid),
                                 "at rest, play is no part of the rule")
                for other in others:
                    self.assertFalse(_same_standing(other, laid, played(block)),
                                     other)
            with mock.patch.object(proven, "PLAYED", {}):
                with self.subTest(stands=block, table="empty"):
                    self.assertFalse(_same_standing(found, laid, played(block)))
        self.assertEqual(played("minecraft:spruce_trapdoor"), frozenset())

    def test_each_play_the_eighth_group_showed_is_the_shipped_tables(self):
        """The one of :attr:`GROUP8_SHOWN`, a dispenser's ``triggered``, is
        a property its block has, none of the build's (``NEVER_PLAY``), no
        named choice now, and the shipped ``proven.PLAYED``'s, from the
        game's runs; so under the shipped table a dispenser found triggered
        stands as the one its rule laid at rest, while one facing another
        way does not; and over a table patched empty it is another block,
        since no choice keeps it played now. A choice put back would pass
        the last half, and fails
        :meth:`test_no_choice_is_play_the_shipped_table_holds` by name."""
        for (block, prop), method in sorted(self.GROUP8_SHOWN.items()):
            with self.subTest(block=block, prop=prop):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertNotIn((block, prop), _PLAY_CHOICES)
                self.assertTrue(method.strip())
                self.assertIn(prop, proven.PLAYED.get(block, frozenset()),
                              f"the game's runs vendored {block}'s {prop}")
        found = BlockState.parse("minecraft:dispenser[facing=up,triggered=true]")
        laid = BlockState.parse("minecraft:dispenser[facing=up,triggered=false]")
        other = BlockState.parse("minecraft:dispenser[facing=down,triggered=false]")
        with self.subTest(table="shipped"):
            self.assertTrue(_same_standing(found, laid, played(laid.name)))
            self.assertFalse(_same_crown(found, laid),
                             "at rest, play is no part of the rule")
            self.assertFalse(_same_standing(other, laid, played(laid.name)))
        with mock.patch.object(proven, "PLAYED", {}):
            with self.subTest(table="empty"):
                self.assertFalse(_same_standing(found, laid, played(laid.name)))

    def test_each_container_choice_names_the_method_that_plays_it(self):
        """Each of the four is a property its block has, none of the
        build's (``NEVER_PLAY``), a play its own block moves -- a furnace
        of any kind lit while it burns, a barrel opened -- and its reason
        names the game's method that moves it."""
        self.assertEqual(len(self.CONTAINER_CHOICES), 4)
        for (block, prop), method in sorted(self.CONTAINER_CHOICES.items()):
            with self.subTest(block=block, prop=prop):
                self.assertIn(block, BLOCK_IDS)
                self.assertIn(prop, properties_of(block))
                self.assertNotIn(prop, NEVER_PLAY)
                self.assertIn(method, _PLAY_CHOICES[(block, prop)])

    def test_a_container_choice_lets_its_play_stand_and_nothing_else(self):
        """With nothing traced, a lit smoker stands as an unlit one and an
        open barrel as a shut one -- and a hopper turned another way, or a
        barrel's lid on another side, is another block. So is a hopper a
        lever locks, beside the hopper a rule laid enabled, a triggered
        dropper or dispenser, beside one at rest, and a powered comparator,
        beside one that is not:
        their play is no choice now, and stands only where the table says
        the game changed it, as the shipped table does
        (:meth:`test_no_play_is_lost_as_the_runs_take_choices_over`)."""
        pairs = (
            ("minecraft:dispenser[facing=down,triggered=true]",
             "minecraft:dispenser[facing=down,triggered=false]", False),
            ("minecraft:smoker[facing=north,lit=true]",
             "minecraft:smoker[facing=north,lit=false]", True),
            ("minecraft:barrel[facing=up,open=true]",
             "minecraft:barrel[facing=up,open=false]", True),
            ("minecraft:comparator[facing=north,mode=compare,powered=true]",
             "minecraft:comparator[facing=north,mode=compare,powered=false]",
             False),
            ("minecraft:hopper[enabled=true,facing=west]",
             "minecraft:hopper[enabled=true,facing=east]", False),
            ("minecraft:barrel[facing=down,open=false]",
             "minecraft:barrel[facing=up,open=false]", False),
            ("minecraft:hopper[enabled=false,facing=east]",
             "minecraft:hopper[enabled=true,facing=east]", False),
            ("minecraft:dropper[facing=up,triggered=true]",
             "minecraft:dropper[facing=up,triggered=false]", False),
        )
        with mock.patch.object(proven, "PLAYED", {}):
            for found, laid, stands in pairs:
                with self.subTest(found=found):
                    found = BlockState.parse(found)
                    laid = BlockState.parse(laid)
                    self.assertEqual(
                        _same_standing(found, laid, played(laid.name)), stands)
                    self.assertFalse(_same_crown(found, laid),
                                     "at rest, play is no part of the rule")

    def test_played_is_the_traces_and_the_choices_together(self):
        """played(name) is what the table says the game changed of that
        block, with the choices for it added: the union, over a patched
        table, for every block either names, and nothing for a block
        neither does. The table is read when played is called."""
        blocks = sorted(set(self.TRACED) | {block for block, _ in _PLAY_CHOICES}
                        | {"minecraft:stone"})
        for table in (self.TRACED, {}):
            with mock.patch.object(proven, "PLAYED", table):
                for block in blocks:
                    with self.subTest(table=bool(table), block=block):
                        chosen = {prop for named, prop in _PLAY_CHOICES
                                  if named == block}
                        found = played(block)
                        self.assertIsInstance(found, frozenset)
                        self.assertEqual(found,
                                         table.get(block, frozenset()) | chosen)
        with mock.patch.object(proven, "PLAYED", self.TRACED):
            self.assertEqual(played("minecraft:repeater"),
                             frozenset({"powered", "locked"}))
            # A dispenser's triggered is the shipped table's since the
            # eighth group's runs, and no choice: a table without it plays
            # none.
            self.assertEqual(played("minecraft:dispenser"), frozenset())
            # A torch's lit is the shipped table's since the first group's
            # runs, and no choice: a table that does not hold it plays none.
            self.assertEqual(played("minecraft:redstone_torch"), frozenset())
            self.assertEqual(played("minecraft:stone"), frozenset())
        # Unpatched, it is the shipped table's answer, whatever that holds.
        self.assertEqual(played("minecraft:redstone_lamp"),
                         frozenset(proven.PLAYED.get("minecraft:redstone_lamp",
                                                     ())))

    def test_a_bare_name_is_the_games_and_a_name_is_text(self):
        """A name without its namespace is minecraft's, as the game reads
        one; anything that is not a name is refused rather than read as
        nothing played."""
        with mock.patch.object(proven, "PLAYED", self.TRACED):
            self.assertEqual(played("repeater"), played("minecraft:repeater"))
            self.assertEqual(played("lever"), frozenset({"powered"}))
        for wrong in (None, "", 3, BlockState("minecraft:lever")):
            with self.subTest(name=wrong):
                with self.assertRaises(NBTError):
                    played(wrong)

    # -- the play table the game's runs left ---------------------------------

    def test_the_shipped_table_holds_the_play_of_the_slice(self):
        """The shipped ``proven.PLAYED``, composed from every vendored
        family, holds the play of the slice's own traces:
        the levers' ``powered``, from the states their pulls met, the
        lamps' ``lit``, from what was recorded of them, and the dust's
        ``power`` and the repeater's ``powered``, from ``on_off``'s
        snapshot of the lamp switch at work -- the play the writer's tests
        patch in (``LINE_PLAY``), whatever later families add. Shown on a
        scratch copy: the dust's ``power`` taken out of the shipped table
        fails it."""
        for block, props in sorted(LINE_PLAY.items()):
            with self.subTest(block=block):
                self.assertLessEqual(props,
                                     proven.PLAYED.get(block, frozenset()))

    def test_no_play_is_lost_as_the_runs_take_choices_over(self):
        """Every play the choices named before the game's runs of the part
        rigs were vendored -- the slice's three, the containers' six and
        the two those runs showed (:attr:`CONTAINER_SHOWN`) -- the two a
        piston's base took on in phase 3 and the motion runs showed
        (:attr:`PISTON_SHOWN`), and the two sensors' the first group named,
        fifteen in all, is still played under the shipped table: the five
        by the choices that stand, and a hopper's ``enabled``, a dropper's
        ``triggered``, the two pistons' ``extended``, the five of
        :attr:`GROUP1_SHOWN` -- the torches', the comparator's and the two
        sensors' -- and a dispenser's ``triggered`` (:attr:`GROUP8_SHOWN`)
        by the shipped ``proven.PLAYED`` alone, since no choice names them
        now. So a hopper a lever locks stands as the
        hopper a rule laid enabled, and a triggered dropper as one at
        rest, wherever the writer or ``verify`` finds one played, while at
        rest neither is the rule's. A choice taken out takes nothing out
        of :func:`played` only where the shipped table holds it: shown on a
        scratch copy, the barrel's ``open`` taken out of the choices fails
        this, naming it."""
        named = [("minecraft:repeater", "locked"),
                 *self.CONTAINER_CHOICES, *self.CONTAINER_SHOWN,
                 *self.PISTON_SHOWN, *self.GROUP1_SHOWN, *self.GROUP8_SHOWN]
        self.assertEqual(len(set(named)), 15)
        for block, prop in sorted(named):
            with self.subTest(block=block, prop=prop):
                self.assertIn(prop, played(block),
                              f"lost: {block}'s {prop} is played by no "
                              f"named choice and by no vendored trace")
        for found, laid in (
                ("minecraft:hopper[enabled=false,facing=east]",
                 "minecraft:hopper[enabled=true,facing=east]"),
                ("minecraft:dropper[facing=up,triggered=true]",
                 "minecraft:dropper[facing=up,triggered=false]"),
                ("minecraft:sticky_piston[extended=true,facing=up]",
                 "minecraft:sticky_piston[extended=false,facing=up]")):
            with self.subTest(found=found):
                found = BlockState.parse(found)
                laid = BlockState.parse(laid)
                self.assertTrue(
                    _same_standing(found, laid, played(laid.name)))
                self.assertFalse(_same_crown(found, laid),
                                 "at rest, play is no part of the rule")

    def test_no_choice_is_play_the_shipped_table_holds(self):
        """A named choice stands only until a vendored trace shows the
        game changing it: one the shipped ``proven.PLAYED`` lists is
        stale, and fails here by name until it is taken out of
        ``standing._PLAY_CHOICES``. The game's runs of the part rigs,
        vendored on 2026-11-28, showed two of the eleven named before
        them, a hopper's ``enabled`` and a dropper's ``triggered``, which
        were taken out; those of the motion rigs and the retractable
        bridge, vendored on 2026-11-29, showed the two phase 3 named, a
        piston's and a sticky piston's ``extended``, which were taken out
        too; those of the core set's first group, vendored on 2026-11-30,
        showed five, an observer's ``powered``, a daylight detector's
        ``power``, a torch's and a wall torch's ``lit`` and a comparator's
        ``powered`` (:attr:`GROUP1_SHOWN`), which were taken out as well;
        and those of the later track's eighth group, vendored on
        2026-12-11, showed a dispenser's ``triggered``
        (:attr:`GROUP8_SHOWN`), which was taken out too; none shows any of
        the five that stand
        (``test_the_choices_are_the_slices_and_the_containers``).
        Shown on a scratch copy: the repeater's ``locked`` added to the
        shipped table fails it, naming that entry."""
        for block, prop in sorted(_PLAY_CHOICES):
            with self.subTest(block=block, prop=prop):
                self.assertNotIn(
                    prop, proven.PLAYED.get(block, frozenset()),
                    f"stale: the shipped proven.PLAYED lists {block}'s "
                    f"{prop}, so a vendored trace shows the game changing "
                    f"it; take ({block!r}, {prop!r}) out of "
                    f"standing._PLAY_CHOICES")


# --------------------------------------------------------------------------
# The proof lookup, over patched verdict tables
# --------------------------------------------------------------------------

#: A layout digest no layout has -- what the tables below pin -- and the
#: turned layout it stands as.
DIGEST = "a3f9c0e1d2b4" + "0" * 52
PLACED = "b" * 64

#: The cells' box of a layout the size of LampSwitch's: 11 across, 2 up and
#: 12 out.
SIZE = (11, 2, 12)


def site_of(index: int) -> tuple:
    """A world cell whose site, for a layout of :data:`SIZE`, is interior
    and of hash class ``index``: its hash's low 16 bits 2000 to 2015, bits
    0-3 the class's low nibble and bits 16-19 its high one."""
    low, high = index % 16, index // 16
    word = 2000 + (low - 2000) % 16
    return (high * 65536 + word - 31 * 64, 64, 0)


#: A seamed site: its hash's low 16 bits are 100, under the 993 an interior
#: site's footprint needs below it.
SEAMED = (100 - 31 * 64, 64, 0)


def verdict(facing="south", mirrored=False, **fields):
    """A verdict for :data:`DIGEST` at one turn and hand: a pass of the
    scenario on_off over every class, deterministic, unless told."""
    made = dict(facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=True, scenarios=("on_off",),
                scenario_digests=("c" * 64,), failed=None,
                rule="lamp_switch", family="amenities", placed=PLACED,
                deterministic=True, launches=2, repeats=5,
                game=proven.GAME_VERSION, data_version=proven.DATA_VERSION)
    made.update(fields)
    return proven.Verdict(**made)


def bench_tool():
    """``tools/bench_machine.py`` as a module, imported by its bare name --
    as it imports its siblings when run as a script -- and the import path
    put back as it was. Imported where a test asks for it, never at the top
    of this module, so a fault in the tool reds that test alone."""
    saved = list(sys.path)
    sys.path.insert(0, os.path.join(_ROOT, "tools"))
    try:
        return importlib.import_module("bench_machine")
    finally:
        sys.path[:] = saved


class ProofLookupTests(unittest.TestCase):
    """``proof_of`` over patched verdict tables, step by step in the order
    ``proof.py``'s docstring lists: the first step that applies answers,
    every answer names the game whose table it read, and a static one says
    why."""

    def look(self, table, *, facing="south", mirrored=False, placed=PLACED,
             reference=None, world_version=None, **arguments) -> Proof:
        """``proof_of(DIGEST, ...)`` over ``table`` at a site of class 137
        in a 5141 world, but as told."""
        return proof_of(
            DIGEST, facing=facing, mirrored=mirrored, placed=placed,
            reference=site_of(137) if reference is None else reference,
            size=SIZE, verdicts=table,
            world_version=(proven.DATA_VERSION if world_version is None
                           else world_version), **arguments)

    def assertStatic(self, proof, *pieces, failed=None, classes=256,
                     scenarios=("on_off",)):
        """A static proof naming each of ``pieces``, its other fields as
        given."""
        self.assertEqual(proof.level, "static", proof)
        self.assertEqual(proof.game, proven.GAME_VERSION)
        self.assertEqual(proof.failed, failed)
        self.assertEqual(proof.classes, classes)
        self.assertEqual(proof.scenarios, scenarios)
        for piece in pieces:
            self.assertIn(piece, proof.why)
        self.assertEqual(str(proof),
                         f"static, {proven.GAME_VERSION}: {proof.why}")

    def test_the_site_classes_the_tests_stand_on_are_what_they_say(self):
        for index in (0, 1, 16, 137, 255):
            site = hash_class(site_of(index), SIZE)
            self.assertTrue(site.interior, index)
            self.assertEqual(site.index, index)
        self.assertFalse(hash_class(SEAMED, SIZE).interior)

    def test_1_a_layout_nothing_pins_is_static(self):
        for table in ({}, {"f" * 64: (verdict(),)}, {DIGEST: ()}):
            with self.subTest(table=len(table)):
                proof = self.look(table)
                self.assertStatic(proof, classes=0, scenarios=())
                self.assertEqual(proof.why, "nothing here has run this layout "
                                            "in the game (layout "
                                            "a3f9c0e1d2b4...)")
                self.assertEqual(str(proof), f"static, {proven.GAME_VERSION}: "
                                             f"nothing here has run this "
                                             f"layout in the game (layout "
                                             f"a3f9c0e1d2b4...)")

    def test_2_a_turn_it_never_ran_at_names_the_turns_it_did(self):
        table = {DIGEST: (verdict("east"), verdict("north", True))}
        proof = self.look(table)
        self.assertStatic(proof, classes=0, scenarios=())
        self.assertEqual(proof.why, "the game ran this layout facing east and "
                                    "facing north mirrored, and never facing "
                                    "south")
        mirrored = self.look(table, facing="east", mirrored=True)
        self.assertStatic(mirrored, "and never facing east mirrored",
                          classes=0, scenarios=())

    def test_3_a_verdict_for_another_turned_layout_says_nothing_of_this(self):
        """The game ran another turned layout at this turn and hand: craft's
        turn of a state has moved since, so its verdict, pass or fail, is
        no verdict of this layout."""
        rerun = (f"python tools/probe_machines.py --version "
                 f"{proven.GAME_VERSION} --rule lamp_switch")
        for outcome, failed in (("pass", None), ("fail", "on_off: dark")):
            with self.subTest(outcome=outcome):
                proof = self.look({DIGEST: (verdict(placed="d" * 64,
                                                    outcome=outcome,
                                                    failed=failed),)})
                self.assertStatic(proof, "d" * 12 + "...", "b" * 12 + "...",
                                  rerun)

    def test_3_a_bench_verdict_is_run_again_by_the_bench(self):
        """A verdict a bench file holds -- family ``"local"``, its rule the
        bench's name -- for another turned layout names the bench as the
        command that runs it again, never the shipped families' probe,
        which knows no such rule: the layout's box read in the frame it was
        written by, at the verdict's turn and hand, since read in the
        bench's default frame, facing south, a box written facing another
        way pins another layout; a file of the verdict's scenarios, since
        the bench refuses to record its default ``idle``, which puts a
        machine to no work; and the rule's name quoted as a shell reads it.
        The words are this library's own, pinned."""
        proof = self.look({DIGEST: (verdict(placed="d" * 64, rule="my_switch",
                                            family="local"),)})
        self.assertStatic(proof, "d" * 12 + "...", "b" * 12 + "...",
                          "to run it again: python tools/bench_machine.py "
                          "<world> --box <its box> --frame <its frame origin> "
                          "south --scenario <a file holding its scenario "
                          "on_off> --name my_switch --version "
                          f"{proven.GAME_VERSION} --record <a verdict file>")
        self.assertTrue(proof.why.endswith("--record <a verdict file>"),
                        proof.why)
        self.assertNotIn("probe_machines", proof.why)
        turned = self.look(
            {DIGEST: (verdict("west", True, placed="d" * 64, rule="my switch",
                              family="local", scenarios=("carry", "on_off"),
                              scenario_digests=("c" * 64, "e" * 64)),)},
            facing="west", mirrored=True)
        self.assertStatic(turned, "d" * 12 + "...", "b" * 12 + "...",
                          "to run it again: python tools/bench_machine.py "
                          "<world> --box <its box> --frame <its frame origin> "
                          "west --mirrored --scenario <a file holding its "
                          "scenarios carry and on_off> --name 'my switch' "
                          f"--version {proven.GAME_VERSION} --record <a "
                          "verdict file>", scenarios=("carry", "on_off"))
        self.assertNotIn("probe_machines", turned.why)

    def test_3_the_bench_command_is_one_the_bench_takes(self):
        """The command a bench verdict names, its angle brackets filled in,
        is one ``tools/bench_machine.py``'s own command line takes as it
        is: a world box, read in a frame at the verdict's turn and hand --
        the read frame, the one the bench runs by default -- a scenario
        file, without which the bench refuses to record, and the verdict's
        rule as the name, a name with a space in it read back whole. The
        parser and its checks are the tool's own, so a flag it renames
        fails here by name."""
        bench = bench_tool()
        filled = {"<world>": "World", "<its box>": "0 64 0 10 65 11",
                  "<its frame origin>": "4 63 4",
                  "<a verdict file>": "verdicts.json"}
        for facing, mirrored, rule in (("south", False, "my_switch"),
                                       ("west", True, "my switch")):
            with self.subTest(facing=facing, mirrored=mirrored):
                proof = self.look(
                    {DIGEST: (verdict(facing, mirrored, placed="d" * 64,
                                      rule=rule, family="local"),)},
                    facing=facing, mirrored=mirrored)
                command = proof.why.split("; to run it again: ", 1)[1]
                command = re.sub(r"<a file holding [^>]*>", "on_off.json",
                                 command)
                for placeholder, value in filled.items():
                    command = command.replace(placeholder, value)
                self.assertNotIn("<", command)
                words = shlex.split(command)
                self.assertEqual(words[:2],
                                 ["python", "tools/bench_machine.py"])
                parser = bench._parser()
                args = parser.parse_args(words[2:])
                bench._check_arguments(args, parser)
                frame = bench._frame_of(args, (0, 64, 0))
                self.assertEqual((frame.origin, frame.facing, frame.mirrored),
                                 ((4, 63, 4), facing, mirrored))
                self.assertEqual((args.world, args.box, args.scenario,
                                  args.frames),
                                 ("World", [[0, 64, 0, 10, 65, 11]],
                                  ["on_off.json"], "identity"))
                self.assertEqual((args.name, args.version, args.record),
                                 (rule, proven.GAME_VERSION, "verdicts.json"))

    def test_4_a_layout_the_game_failed_carries_its_failure(self):
        """A fail verdict at this turn and hand is static with the game's
        failure, which comes before the site, the world and the chunks."""
        failure = ("on_off: lit_after at (10, 0, 11) asked {lit: true}, found "
                   "minecraft:redstone_lamp[lit=false] at tick 4")
        table = {DIGEST: (verdict(outcome="fail", failed=failure,
                                  classes=frozenset({3})),)}
        for arguments in ({}, {"world_version": 4903},
                          {"chunk_versions": {(0, 0): 4903}},
                          {"reference": SEAMED}):
            with self.subTest(**{key: str(value) for key, value
                                 in arguments.items()}):
                proof = self.look(table, **arguments)
                self.assertStatic(proof, failure, failed=failure, classes=1)
                self.assertIn("the game ran this layout facing south, and it "
                              "failed ", proof.why)

    def test_5_a_site_no_verdict_covers_is_static(self):
        """An interior site of a class the verdict did not run at, and a
        seamed site whose residue it did not run at, each say so: the
        second with the shifts that put it on an interior site."""
        proof = self.look({DIGEST: (verdict(classes=frozenset({3, 4})),)})
        self.assertStatic(proof, "at 2 hash classes", "this site's (137)",
                          classes=2)
        self.assertEqual(proof.site_class, 137)
        one = self.look({DIGEST: (verdict(classes=frozenset({3})),)})
        self.assertStatic(one, "at 1 hash class,", classes=1)

        seamed = self.look({DIGEST: (verdict(),)}, reference=SEAMED)
        site = hash_class(SEAMED, SIZE)
        shifts = nearest_interior(SEAMED, SIZE)
        self.assertTrue(shifts)
        self.assertStatic(seamed, str(site), "crosses a hash seam",
                          *(str(shift) for shift in shifts))
        self.assertIsNone(seamed.site_class)
        for shift in shifts:
            moved = tuple(a + b for a, b in zip(SEAMED, shift))
            self.assertTrue(hash_class(moved, SIZE).interior, shift)

    def test_5_a_site_a_verdict_covers_is_not_refused_for_its_class(self):
        """Covered: a seamed site whose residue the game ran at, and any
        site of a layout that holds no dust or piston, which no position
        orders."""
        residue = hash_class(SEAMED, SIZE).residue
        for kept in (verdict(seams=frozenset({residue})),
                     verdict(positional=False)):
            with self.subTest(positional=kept.positional):
                proof = self.look({DIGEST: (kept,)}, reference=SEAMED)
                self.assertEqual(proof.level, "run", proof)
                self.assertIsNone(proof.site_class)

    def test_6_a_world_at_another_version_is_static(self):
        proof = self.look({DIGEST: (verdict(),)}, world_version=4903)
        self.assertStatic(proof, "DataVersion 4903",
                          f"{proven.GAME_VERSION} ({proven.DATA_VERSION})")
        self.assertEqual(proof.why, f"the world was last saved by DataVersion "
                                    f"4903, and the game that ran this layout "
                                    f"is {proven.GAME_VERSION} "
                                    f"({proven.DATA_VERSION})")
        named = proof_of(DIGEST, facing="south", mirrored=False,
                         placed=PLACED, reference=site_of(137), size=SIZE,
                         world_version=None, verdicts={DIGEST: (verdict(),)})
        self.assertStatic(named, "the world names no DataVersion")
        # A newer world is another game than the one that ran it, as much
        # as an older one.
        newer = proven.DATA_VERSION + 100
        self.assertStatic(self.look({DIGEST: (verdict(),)},
                                    world_version=newer),
                          f"DataVersion {newer}")

    def test_7_a_chunk_at_another_version_names_the_first_and_how_many(self):
        table = {DIGEST: (verdict(),)}
        now = proven.DATA_VERSION
        many = self.look(table, chunk_versions={(0, 0): now, (1, 0): 4903,
                                                (-1, 2): 4903})
        self.assertStatic(many, "chunk (-1, 2) is at DataVersion 4903",
                          "one of 2 chunks")
        one = self.look(table, chunk_versions={(0, 0): now, (1, 0): 4903})
        self.assertStatic(one, f"chunk (1, 0) is at DataVersion 4903, and the "
                               f"game ran this layout in {now} chunks")
        self.assertNotIn("one of", one.why)
        # A chunk a newer game saved is as far from the run as an older.
        newer = self.look(table, chunk_versions={(0, 0): now,
                                                 (2, 0): now + 100})
        self.assertStatic(newer, f"chunk (2, 0) is at DataVersion {now + 100}")
        for chunks in ({}, {(0, 0): now, (5, -3): now}, None):
            with self.subTest(chunks=chunks):
                self.assertEqual(self.look(table, chunk_versions=chunks).level,
                                 "run")

    def test_8_otherwise_it_is_run_at_every_frame_and_class(self):
        table = {DIGEST: tuple(verdict(f, m) for f, m in FRAMES)}
        for facing, mirrored in FRAMES:
            for index in (0, 137, 255):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  index=index):
                    proof = self.look(table, facing=facing, mirrored=mirrored,
                                      reference=site_of(index))
                    self.assertEqual(proof, Proof(
                        "run", proven.GAME_VERSION, facing, mirrored, DIGEST,
                        index, 256, ("on_off",), None, proof.why))
                    self.assertIn(f"(this site's is {index})", proof.why)
                    self.assertIn("the game ran this exact layout", proof.why)
                    self.assertEqual(str(proof), f"run, {proven.GAME_VERSION}"
                                                 f": {proof.why}")
        few = self.look({DIGEST: (verdict(classes=frozenset({137, 4})),)})
        self.assertEqual(few.level, "run")
        self.assertEqual(few.classes, 2)
        self.assertIn("at 2 hash classes, this site's (137) among them",
                      few.why)

    def test_the_first_step_that_applies_answers(self):
        """Steps in order: an unpinned layout in an old world is unpinned; a
        site not covered in an old world is the site; an old world with an
        old chunk is the world."""
        unpinned = self.look({}, world_version=4903)
        self.assertIn("nothing here has run this layout", unpinned.why)
        uncovered = self.look({DIGEST: (verdict(classes=frozenset({3})),)},
                              world_version=4903)
        self.assertIn("not at this site's (137)", uncovered.why)
        old = self.look({DIGEST: (verdict(),)}, world_version=4903,
                        chunk_versions={(0, 0): 4903})
        self.assertIn("the world was last saved by DataVersion 4903", old.why)

    def test_every_proof_names_the_game_its_table_is(self):
        """The game is the table's, read when called, at every level."""
        with mock.patch.object(proven, "GAME_VERSION", "26.9"):
            for table in ({}, {DIGEST: (verdict(),)}):
                proof = self.look(table)
                self.assertEqual(proof.game, "26.9")
                self.assertTrue(str(proof).startswith(f"{proof.level}, 26.9: "))

    def test_the_table_is_read_when_called(self):
        with mock.patch.object(proven, "VERDICTS", {DIGEST: (verdict(),)}):
            found = proof_of(DIGEST, facing="south", mirrored=False,
                             placed=PLACED, reference=site_of(137), size=SIZE,
                             world_version=proven.DATA_VERSION)
        self.assertEqual(found.level, "run")
        with mock.patch.object(proven, "VERDICTS", {}):
            empty = proof_of(DIGEST, facing="south", mirrored=False,
                             placed=PLACED, reference=site_of(137), size=SIZE,
                             world_version=proven.DATA_VERSION)
        self.assertEqual(empty.level, "static")

    def test_at_least_orders_the_five_levels(self):
        self.assertEqual(PROOF_LEVELS,
                         ("run", "equivalent", "tiled", "model", "static"))
        for have, rank in zip(PROOF_LEVELS, range(5)):
            proof = Proof(have, "26.4.1", "south", False, DIGEST, 0, 0, (),
                          None, "why")
            for want, other in zip(PROOF_LEVELS, range(5)):
                with self.subTest(have=have, want=want):
                    self.assertEqual(proof.at_least(want), rank <= other)
        run = self.look({DIGEST: (verdict(),)})
        self.assertTrue(run.at_least("model"))
        self.assertFalse(self.look({}).at_least("model"))
        self.assertTrue(self.look({}).at_least("static"))
        for wrong in ("Run", "ran", "", None, 1):
            with self.subTest(level=wrong):
                with self.assertRaises(NBTError) as caught:
                    run.at_least(wrong)
                self.assertIn("run, equivalent, tiled, model, static",
                              str(caught.exception))

    def test_what_is_no_turn_site_or_table_is_refused(self):
        table = {DIGEST: (verdict(),)}
        wrongs = {
            "a facing that is no compass word": dict(facing="up"),
            "a facing capitalized": dict(facing="North"),
            "no facing": dict(facing=None),
            "a hand that is no bool": dict(mirrored=1),
            "a placed digest that is no text": dict(placed=None),
            "a reference that is no cell": dict(reference=(0, 64)),
            "a world version that is no number": dict(world_version="5023"),
            "a world version that is a bool": dict(world_version=True),
            "chunk versions that are no mapping": dict(
                chunk_versions=[((0, 0), 5023)]),
        }
        for name, arguments in wrongs.items():
            with self.subTest(name):
                with self.assertRaises(NBTError):
                    self.look(table, **arguments)
        for digest in (None, "", b"ab"):
            with self.subTest(digest=digest):
                with self.assertRaises(NBTError):
                    proof_of(digest, facing="south", mirrored=False,
                             placed=PLACED, reference=site_of(137), size=SIZE,
                             world_version=proven.DATA_VERSION,
                             verdicts=table)
        with self.assertRaises(NBTError):
            proof_of(DIGEST, facing="south", mirrored=False, placed=PLACED,
                     reference=site_of(137), size=(0, 2, 12),
                     world_version=proven.DATA_VERSION, verdicts=table)
        with self.assertRaises(NBTError):
            self.look([verdict()])


# --------------------------------------------------------------------------
# How a machine stands: the signal check and verify, over a world
# --------------------------------------------------------------------------

LAMP = "minecraft:redstone_lamp"
SMOOTH = "minecraft:smooth_stone"


def lamp_line(toward: str = "east", volume=None) -> Circuit:
    """A floor lever, two dust and a repeater toward ``toward`` lighting a
    lamp, on a smooth stone casing course; the lever pulled from the north
    and its net the lamp, and ``volume`` the space it keeps, none unless
    told. Toward the west the repeater faces the lamp and the line never
    lights it."""
    return Circuit(
        [Part.block((a, -1, 0), SMOOTH, casing=True) for a in range(5)]
        + [Part.lever((0, 0, 0), on="down"), Part.dust((1, 0, 0)),
           Part.dust((2, 0, 0)), Part.repeater((3, 0, 0), toward=toward),
           Part.lamp((4, 0, 0))],
        name="lamp line" if toward == "east" else "lamp line, reversed",
        ports=[Port("pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1))],
        nets=[Net("light", ((0, 0, 0),), ((4, 0, 0),))], volume=volume)


#: The lamp line keeping clear the cell two over its second dust: at
#: (4, 63, 4), the cell (6, 66, 4).
KEPT_CLEAR = {(2, 2, 0): "clear"}


#: What the signal check judges of a machine that declares a net.
JUDGED = ("surroundings", "rest", "declared nets")


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


def lay(save, placed) -> None:
    """Every cell of ``placed`` set into ``save`` as planned, with no
    update."""
    for cell, state in placed.world_cells().items():
        if not save.set_block(*cell, state):
            raise AssertionError(f"{cell} could not be set to {state}")


def found_part(*cells, name: str) -> Circuit:
    """A circuit of one column read off a schematic, bottom up from the
    floor course (local ``(0, -1, 0)``): blocks no constructor admits, as
    found parts, beside the parts a read names -- a retracted piston among
    them, which reads back as its part."""
    schematic = Schematic.new(1, len(cells), 1, machine_scene.NEWEST)
    for y, state in enumerate(cells):
        schematic.set_block(0, y, 0, state)
    return Circuit.from_schematic(schematic, intent=False, name=name)


class StandingTests(MachineSceneCase):
    """``signal_check`` and ``verify`` over a 5141 scene, the circuits laid
    by hand or given as the plan: the surroundings rule and each of its
    clauses beside a twin it does not refuse, rest, the declared nets, what
    is not judged, and every complaint ``verify`` makes."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Made here, not on import, so a circuit that will not build stops
        # these tests and no other class of the file.
        #: The line stood on the scene's floor at (4, 63, 4): casing
        #: (4..8, 63, 4), the lever at (4, 64, 4), dust at (5, 64, 4) and
        #: (6, 64, 4), the repeater at (7, 64, 4) and the lamp at (8, 64, 4).
        cls.line = lamp_line().at(4, 63, 4)

    def check(self, save, placed=None, *, planned=True, **arguments):
        """The signal check of ``placed`` (the line, unless told) over
        ``save``, with the circuit's own cells as the plan unless told it
        stands."""
        placed = self.line if placed is None else placed
        overlay = placed.world_cells() if planned else None
        return signal_check(placed, save, overlay=overlay, **arguments)

    def test_a_machine_clear_of_the_world_has_no_fault(self):
        _, save = self.scene()
        clear = SignalCheck((), (), JUDGED)
        self.assertEqual(self.check(save), clear)
        lay(save, self.line)
        self.assertEqual(self.check(save, planned=False), clear)

    def test_a_source_or_reader_within_two_blocks_is_a_fault(self):
        _, save = self.scene()
        save.set_block(6, 64, 6, LAMP)
        self.assertEqual(self.check(save).faults, (
            "minecraft:redstone_lamp[lit=false] at (6, 64, 6), a signal source "
            "or reader the machine does not own, 2 blocks from its dust at "
            "(6, 64, 4)",))
        save.set_block(6, 64, 6, "minecraft:air")
        save.set_block(6, 64, 7, LAMP)
        self.assertEqual(self.check(save).faults, (), "three blocks off")
        save.set_block(9, 64, 4, "minecraft:lever[face=floor]")
        self.assertEqual(self.check(save).faults, (
            "minecraft:lever[face=floor,facing=north,powered=false] at "
            "(9, 64, 4), a signal source or reader the machine does not own, "
            "1 block from its redstone lamp at (8, 64, 4)",))

    def test_a_chunk_within_reach_not_there_is_a_fault_once(self):
        """Never generated, or set aside unfinished: what will stand there is
        not known, said once a chunk -- (3, 0) two blocks from the line, and
        (3, -1) and (3, 1) within its lever's hearing, where a sculk sensor
        could stand."""
        _, save = self.scene()
        edge = lamp_line().at(42, 63, 4)
        self.assertEqual(self.check(save, edge).faults, tuple(
            f"chunk (3, {z}) is not generated: what stands there, within "
            f"reach of the machine, is not known" for z in (-1, 0, 1)))
        chunk = save.dimension().chunk(2, 0)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
        near = lamp_line().at(26, 63, 4)
        self.assertEqual(self.check(save, near).faults, (
            "chunk (2, 0) is at minecraft:features, not finished terrain: "
            "what stands there, within reach of the machine, is not known",))

    def test_a_chunk_its_lever_could_be_heard_in_is_read_too(self):
        """The line fourteen blocks from chunk column 3, more than two from
        anything of its own: the lever's hearing -- a calibrated sensor
        hears sixteen blocks -- reaches (3, -1) and (3, 0), not (3, 1); the
        same line without its lever reaches none."""
        _, save = self.scene()
        line = lamp_line().at(34, 63, 4)
        self.assertEqual(self.check(save, line).faults, tuple(
            f"chunk (3, {z}) is not generated: what stands there, within "
            f"reach of the machine, is not known" for z in (-1, 0)))
        unworked = Circuit([part for part in lamp_line().parts
                            if part.kind != "lever"],
                           name="unworked").at(34, 63, 4)
        self.assertEqual(self.check(save, unworked).faults, ())

    def test_an_id_the_game_does_not_have_beside_it_is_a_fault(self):
        """The game loads an id it does not have as air, and a modded world
        may load it as something else: what it does is not known."""
        _, save = self.scene()
        self.assertTrue(save.set_block(6, 64, 6, "mymod:gizmo"))
        self.assertEqual(self.check(save).faults, (
            "mymod:gizmo at (6, 64, 6) is an id the game does not have, "
            "within two blocks of the machine: what it does beside the "
            "machine is not known",))

    def test_an_observer_watches_a_cell_of_the_machine(self):
        _, save = self.scene()
        watching = found_part(STONE, "minecraft:observer[facing=north]",
                              name="watcher").at(10, 63, 10)
        found = self.check(save, watching)
        self.assertEqual(found.faults, (
            "the observer at (10, 64, 10) watches (10, 64, 9), a cell the "
            "machine does not own: whatever changes there sets it off",))
        inward = found_part(STONE, "minecraft:observer[facing=down]",
                            name="watcher").at(10, 63, 10)
        self.assertEqual(self.check(save, inward).faults, ())

    def test_1_power_a_world_conductor_carries_to_a_piston_is_a_fault(self):
        """A lever on the world's own floor strongly powers it, and a piston
        two blocks from that floor block -- three from the lever, outside
        the skin -- answers power at the cell above it; on its own casing
        course the lever powers only the machine's own block."""
        bare = Circuit([Part.lever((0, 0, 0), on="down"), Part.dust((0, 0, 1)),
                        Part.lamp((0, 0, 2))], name="bare",
                       nets=[Net("light", ((0, 0, 0),), ((0, 0, 2),))])
        cased = Circuit([Part.block((0, -1, o), STONE, casing=True)
                         for o in range(3)]
                        + [Part.lever((0, 0, 0), on="down"),
                           Part.dust((0, 0, 1)), Part.lamp((0, 0, 2))],
                        name="cased",
                        nets=[Net("light", ((0, 0, 0),), ((0, 0, 2),))])
        for block in ("minecraft:piston[facing=up]", "minecraft:dropper"):
            with self.subTest(block=block):
                _, save = self.scene()
                save.set_block(1, 62, 0, block)
                faults = self.check(save, bare.at(0, 63, 0)).faults
                self.assertEqual(len(faults), 1, faults)
                self.assertTrue(faults[0].startswith(block.split("[")[0]))
                self.assertIn(
                    "at (1, 62, 0) answers power at the cell above it, and "
                    "(0, 63, 0) beside the machine's lever at (0, 64, 0) may "
                    "carry that part's strong power there", faults[0])
                self.assertEqual(self.check(save, cased.at(0, 64, 0)).faults,
                                 ())
                # Three from the floor block, the piston is out of reach.
                save.set_block(1, 62, 0, STONE)
                save.set_block(2, 62, 0, block)
                self.assertEqual(self.check(save, bare.at(0, 63, 0)).faults,
                                 ())

    def test_1_every_source_on_every_side_may_power_a_world_conductor(self):
        """The world conductor a part strongly powers is wherever the part
        is a source beside it: a wall lever's support to its north, a floor
        button's floor, the block over a torch and the block a repeater
        faces -- each with a piston two blocks from it, three from the
        part, and each beside a twin, the piston three from the
        conductor."""
        cases = (
            ("a wall lever", Circuit(
                [Part.block((0, -1, 0), STONE, casing=True),
                 Part.lever((0, 0, 0), on="north")], name="wall lever"),
             (10, 63, 10), (10, 64, 9), "lever at (10, 64, 10)"),
            ("a floor button", Circuit(
                [Part.button((0, 0, 0), on="down",
                             block="minecraft:stone_button")],
                name="bare button"), (10, 63, 10), (10, 63, 10),
             "stone button at (10, 64, 10)"),
            ("a torch", Circuit(
                [Part.block((0, -1, 0), STONE, casing=True),
                 Part.torch((0, 0, 0), on="down")], name="torch"),
             (10, 63, 10), (10, 65, 10), "redstone torch at (10, 64, 10)"),
            ("a repeater", Circuit(
                [Part.block((0, -1, 0), STONE, casing=True),
                 Part.repeater((0, 0, 0), toward="east")], name="repeater"),
             (10, 63, 10), (11, 64, 10), "repeater at (10, 64, 10)"),
        )
        for name, made, at, conductor, part in cases:
            with self.subTest(name):
                placed = made.at(*at)
                # Two blocks from the conductor, along the line away from
                # the part, or down where that is the part's own cell.
                away = [c - p for c, p in zip(conductor,
                                              placed.world_cell((0, 0, 0)))]
                if away == [0, -1, 0]:
                    away = [1, 0, 0]
                near = tuple(c + 2 * a for c, a in zip(conductor, away))
                far = tuple(c + 3 * a for c, a in zip(conductor, away))
                for cell, faulted in ((near, True), (far, False)):
                    _, save = self.scene()
                    save.set_block(*conductor, STONE)
                    save.set_block(*cell, "minecraft:piston[facing=up]")
                    faults = self.check(save, placed).faults
                    if not faulted:
                        self.assertEqual(faults, (), cell)
                        continue
                    self.assertEqual(faults, (
                        f"minecraft:piston[extended=false,facing=up] at "
                        f"{cell} answers power at the cell above it, and "
                        f"{conductor} beside the machine's {part} may carry "
                        f"that part's strong power there",))

    def test_2_ice_and_snow_a_lit_lamp_would_melt_are_faults(self):
        """A lamp lit to 15 melts ice within four blocks and a snow layer
        within three."""
        cases = (((8, 63, 6), "minecraft:ice", 3),
                 ((8, 63, 7), "minecraft:ice", 4),
                 ((8, 63, 8), "minecraft:ice", None),
                 ((8, 64, 7), "minecraft:snow", 3),
                 ((8, 64, 8), "minecraft:snow", None))
        for cell, block, apart in cases:
            with self.subTest(cell=cell, block=block):
                _, save = self.scene()
                save.set_block(*cell, block)
                faults = self.check(save).faults
                if apart is None:
                    self.assertEqual(faults, ())
                    continue
                state = save.get_block(*cell)
                self.assertEqual(faults, (
                    f"{state if block.endswith('snow') else block} at {cell} "
                    f"melts once the redstone lamp at (8, 64, 4) is lit: "
                    f"block light {15 - apart} there, {apart} blocks off",))

    def test_2_frosted_ice_melts_further_off_the_older_it_is(self):
        """Frosted ice at its last age melts at block light 8, seven blocks
        from the lamp, and melts the frosted ice beside it, eight off; none
        nine off is lit enough to start it. At age 0, six off, it is held
        to the same reach: what ages it is the frosted ice beside it."""
        for cell, age, apart in (((8, 63, 9), 3, 6), ((8, 63, 9), 0, 6),
                                 ((8, 63, 10), 3, 7), ((8, 63, 11), 0, 8),
                                 ((8, 63, 12), 3, None)):
            with self.subTest(cell=cell, age=age):
                _, save = self.scene()
                state = BlockState("minecraft:frosted_ice", {"age": str(age)})
                save.set_block(*cell, state)
                faults = self.check(save).faults
                if apart is None:
                    self.assertEqual(faults, ())
                    continue
                self.assertEqual(faults, (
                    f"{state} at {cell} melts once the redstone lamp at "
                    f"(8, 64, 4) is lit: block light {15 - apart} there, "
                    f"{apart} blocks off; frosted ice melts at less light the "
                    f"older it is, and one that melts ages the frosted ice "
                    f"beside it",))

    def test_3_water_and_unkept_blocks_play_would_set_off_are_faults(self):
        """Water a script wrote two blocks from the dust runs at the first
        update play sends, unless spill= names where it goes; sand beside
        the lever over a hole falls at the first shape update, and two
        blocks off it is not the machine's."""
        _, save = self.scene()
        for cell in ((4, 64, 6), (6, 64, 6), (5, 64, 5), (5, 64, 7)):
            save.set_block(*cell, STONE)
        save.set_block(5, 63, 6, "minecraft:air")
        save.set_block(5, 64, 6, "minecraft:water")
        self.assertEqual(self.check(save).faults, (
            "an update from (5, 64, 4) in play reaches the water at "
            "(5, 64, 6), which then falls into (5, 63, 6)",))
        self.assertEqual(self.check(save, spill=[(5, 63, 6)]).faults, ())

        _, save = self.scene()
        save.set_block(3, 64, 4, "minecraft:sand")
        save.set_block(3, 63, 4, "minecraft:air")
        self.assertEqual(self.check(save).faults, (
            "a shape update from (4, 64, 4) in play reaches (3, 64, 4): "
            "minecraft:sand -- it falls through the minecraft:air under it at "
            "the next block update",))
        _, save = self.scene()
        save.set_block(2, 64, 4, "minecraft:sand")
        save.set_block(2, 63, 4, "minecraft:air")
        self.assertEqual(self.check(save).faults, ())

    def test_3_each_reach_holds_at_its_edge(self):
        """Sand over a hole two blocks from the lever, diagonal to it --
        inside the box the audit reads, past the one block a shape update
        reaches; water three blocks from the dust and two from the casing,
        which never changes; each left alone."""
        _, save = self.scene()
        save.set_block(3, 64, 5, "minecraft:sand")
        save.set_block(3, 63, 5, "minecraft:air")
        self.assertEqual(self.check(save).faults, ())

        _, save = self.scene()
        save.set_block(5, 62, 5, "minecraft:water")
        save.set_block(5, 61, 5, "minecraft:air")
        self.assertEqual(self.check(save).faults, ())
        save.set_block(5, 63, 5, "minecraft:water")
        save.set_block(5, 62, 5, "minecraft:air")
        self.assertEqual(self.check(save).faults, (
            "an update from (5, 64, 4) in play reaches the water at "
            "(5, 63, 5), which then falls into (5, 62, 5)",), "two off")

    def test_3_lava_play_would_set_off_is_a_fault(self):
        """Lava a script left two blocks from the dust runs into every cell
        beside it lava enters at the first update play sends -- the dust
        itself among them -- unless spill= names it; lava beside water turns
        to stone; lava walled in, or two blocks off the line, is left
        alone."""
        walls = ((4, 64, 6), (6, 64, 6), (5, 64, 5), (5, 64, 7))

        def lava(save, *, walled=(), water=None, at=(5, 64, 6)):
            for cell in walled:
                save.set_block(*cell, STONE)
            if water is not None:
                save.set_block(*water, "minecraft:water")
            save.set_block(*at, "minecraft:lava")

        _, save = self.scene()
        lava(save)
        opened = ((5, 64, 5), (5, 64, 7), (4, 64, 6), (6, 64, 6))
        self.assertEqual(self.check(save).faults, tuple(
            f"an update from (5, 64, 4) in play reaches the lava at "
            f"(5, 64, 6), which then spreads into {cell}" for cell in opened))
        self.assertEqual(self.check(save, spill=opened).faults, ())

        _, save = self.scene()
        lava(save, walled=walls)
        self.assertEqual(self.check(save).faults, (), "walled in")

        _, save = self.scene()
        lava(save, walled=((4, 64, 5), (6, 64, 5), (5, 64, 6)),
             at=(5, 64, 5))
        self.assertEqual(self.check(save).faults, (
            "an update from (5, 64, 4) in play reaches the lava at "
            "(5, 64, 5), which then spreads into (5, 64, 4)",), "the dust")

        _, save = self.scene()
        lava(save, walled=walls[:3], water=(5, 64, 7))
        self.assertEqual(self.check(save).faults, (
            "an update from (5, 64, 4) in play reaches the lava at "
            "(5, 64, 6), which then meets the water at (5, 64, 7)",))

        _, save = self.scene()
        lava(save, at=(5, 64, 7))
        self.assertEqual(self.check(save).faults, (), "three off")

    def test_3_a_block_the_audit_never_reads_is_judged_by_its_footing(self):
        """Beside the lever: a cactus, whose footing no rule here models; a
        candle on the floor, which holds it, and one over a hole, which
        does not; a firefly bush, whose footing is a tag no table here
        reads; and a cactus two blocks off, past the update's reach."""
        def fault(cell, block, why):
            return (f"a shape update from (4, 64, 4) in play reaches {cell}: "
                    f"{block} -- {why}")

        cases = (
            ({(3, 64, 4): "minecraft:cactus"}, (fault(
                (3, 64, 4), "minecraft:cactus[age=0]",
                "whether the game keeps it there is not modeled: its down "
                "support matches no candidate"),)),
            ({(3, 64, 4): "minecraft:candle"}, ()),
            ({(3, 63, 4): "minecraft:air", (3, 64, 4): "minecraft:candle"},
             (fault((3, 64, 4),
                    "minecraft:candle[candles=1,lit=false,waterlogged=false]",
                    "nothing holds it up there: it needs a face sturdy at "
                    "its middle under it"),)),
            ({(3, 64, 4): "minecraft:firefly_bush"}, (fault(
                (3, 64, 4), "minecraft:firefly_bush",
                "whether the game keeps it there is not judged: it stands on "
                "a block tagged supports_vegetation under it, which no table "
                "here reads"),)),
            ({(2, 64, 4): "minecraft:cactus"}, ()),
        )
        for blocks, faults in cases:
            with self.subTest(blocks=blocks):
                _, save = self.scene()
                for cell, block in blocks.items():
                    save.set_block(*cell, block)
                self.assertEqual(self.check(save).faults, faults)

    def test_4_a_sculk_sensor_that_hears_the_lever_is_a_fault(self):
        """A sculk sensor hears the lever thrown from within eight blocks, as
        the game measures it -- the square of the distance, so diagonal
        cells the taxicab puts further count -- and a calibrated one from
        within sixteen; one past its hearing is left alone."""
        sensor = ("minecraft:sculk_sensor[power=0,sculk_sensor_phase=inactive,"
                  "waterlogged=false]")
        calibrated = ("minecraft:calibrated_sculk_sensor[facing=north,power=0,"
                      "sculk_sensor_phase=inactive,waterlogged=false]")
        cases = (((4, 64, 12), sensor, 8), ((4, 64, 13), sensor, None),
                 ((9, 64, 10), sensor, 8), ((4, 64, 20), calibrated, 16),
                 ((4, 64, 21), calibrated, None))
        for cell, block, hearing in cases:
            with self.subTest(cell=cell, block=block):
                _, save = self.scene()
                save.set_block(*cell, block)
                faults = self.check(save).faults
                if hearing is None:
                    self.assertEqual(faults, ())
                    continue
                self.assertEqual(faults, (
                    f"{block} at {cell} hears the lever at (4, 64, 4) when "
                    f"it is used, and answers what it hears within "
                    f"{hearing} blocks with a signal of its own",))

    def test_rest_and_the_declared_nets(self):
        """A lamp declared lit that nothing powers is a rest fault, and,
        with nothing in it to drive a net, nothing is said of the nets it
        does not declare; a lever beside it, no net declared, says what
        reaches what is not judged. The line with its repeater reversed
        rests as written, and its lamp is a sink the lever never
        reaches."""
        _, save = self.scene()
        lit = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                       Part.lamp((0, 0, 0), lit=True)], name="lit lamp")
        found = self.check(save, lit.at(12, 63, 20))
        self.assertEqual(len(found.faults), 1)
        self.assertIsInstance(found.faults[0], RestFault)
        self.assertEqual(found.faults[0].cell, (12, 64, 20))
        self.assertEqual(found.unjudged, ())
        self.assertEqual(found.judged, ("surroundings", "rest"))
        pulled = Circuit([Part.block((a, -1, 0), STONE, casing=True)
                          for a in range(2)]
                         + [Part.lever((0, 0, 0), on="down"),
                            Part.lamp((1, 0, 0))], name="lever and lamp")
        self.assertEqual(self.check(save, pulled.at(12, 63, 20)).unjudged, (
            "declared nets: none, so what reaches what is not judged",))

        twin = self.check(save, lamp_line("west").at(4, 63, 20))
        self.assertEqual(len(twin.faults), 1, twin.faults)
        finding = twin.faults[0]
        self.assertIsInstance(finding, Finding)
        self.assertEqual((finding.kind, finding.net, finding.cell),
                         ("unreached", "light", (8, 64, 20)))
        self.assertEqual(twin.unjudged, ())
        self.assertEqual(twin.judged, JUDGED)

    def test_what_it_does_not_judge_it_names_and_never_as_a_fault(self):
        """A button, which no rest rule judges and no hand here throws, and
        a net's least strength: each named not judged; an observer alone,
        with no net declared, says what reaches what is not judged."""
        _, save = self.scene()
        button = Circuit(
            [Part.block((a, -1, 0), STONE, casing=True) for a in range(3)]
            + [Part.button((0, 0, 0), on="down",
                           block="minecraft:stone_button"),
               Part.dust((1, 0, 0)), Part.lamp((2, 0, 0))],
            name="button", nets=[Net("light", ((0, 0, 0),), ((2, 0, 0),), 3)])
        found = self.check(save, button.at(20, 63, 30))
        self.assertEqual(found.faults, ())
        self.assertEqual(found.judged, JUDGED)
        self.assertEqual(len(found.unjudged), 4, found.unjudged)
        self.assertTrue(found.unjudged[0].startswith(
            "(20, 64, 30) minecraft:stone_button"))
        self.assertTrue(found.unjudged[1].startswith(
            "net light: (20, 64, 30): "))
        self.assertTrue(found.unjudged[2].startswith(
            "net light: (22, 64, 30): "))
        self.assertEqual(found.unjudged[3], "net light: the strength its "
                                            "sinks reach (at least 3) is not "
                                            "judged")
        self.assertFalse(any("not judged:" in entry
                             for entry in found.unjudged),
                         "an entry says why, and the caller says it was not "
                         "judged")

    def test_an_experimental_world_and_bad_arguments_are_refused(self):
        _, save = self.scene()
        with self.assertRaises(NBTError):
            signal_check(lamp_line(), save)
        for spill in (True, "spill", [(1, 2)], None):
            with self.subTest(spill=spill):
                with self.assertRaises(NBTError):
                    self.check(save, spill=spill)
        save.level.root["Data"]["enabled_features"] = TagList(
            [TagString("minecraft:vanilla"),
             TagString("minecraft:redstone_experiments")],
            element_type=TAG_STRING)
        with self.assertRaises(Refused) as caught:
            self.check(save)
        self.assertIn("redstone_experiments", str(caught.exception))

    # -- verify ----------------------------------------------------------------

    def test_verify_finds_nothing_where_the_cells_stand_as_planned(self):
        _, save = self.scene()
        self.assertEqual(verify(self.line, save,
                                overlay=self.line.world_cells()), [])
        lay(save, self.line)
        for at_rest in (False, True):
            for signals in (False, True):
                with self.subTest(at_rest=at_rest, signals=signals):
                    self.assertEqual(verify(self.line, save, at_rest=at_rest,
                                            signals=signals), [])
        self.assertEqual(self.line.verify(save, signals=True), [],
                         "Circuit.verify is this")

    def test_verify_names_each_cell_that_is_not_as_planned(self):
        _, save = self.scene()
        self.assertEqual(len(verify(self.line, save)), 10, "nothing laid yet")
        lay(save, self.line)
        save.set_block(7, 64, 4, "minecraft:repeater[facing=east]")
        self.assertEqual(verify(self.line, save), [
            "(7, 64, 4): holds minecraft:repeater[delay=1,facing=east,"
            "locked=false,powered=false], where the rule has minecraft:"
            "repeater[delay=1,facing=west,locked=false,powered=false]"])

    def test_verify_lets_a_property_stand_played_only_where_played_says(self):
        """A lit lamp is a complaint at rest, and in play only where the
        table says the game lights lamps."""
        _, save = self.scene()
        lay(save, self.line)
        save.set_block(8, 64, 4, "minecraft:redstone_lamp[lit=true]")
        complaint = ["(8, 64, 4): holds minecraft:redstone_lamp[lit=true], "
                     "where the rule has minecraft:redstone_lamp[lit=false]"]
        with mock.patch.object(proven, "PLAYED",
                               {LAMP: frozenset({"lit"})}):
            self.assertEqual(verify(self.line, save), [])
            self.assertEqual(verify(self.line, save, at_rest=True), complaint)
        with mock.patch.object(proven, "PLAYED", {}):
            self.assertEqual(verify(self.line, save), complaint)

    def test_verify_with_signals_names_the_lamp_a_gap_leaves_dark(self):
        _, save = self.scene()
        lay(save, self.line)
        save.set_block(6, 64, 4, "minecraft:air")
        complaints = verify(self.line, save, signals=True)
        self.assertEqual(complaints[0], "(6, 64, 4): holds minecraft:air, "
                                        "where the rule has minecraft:"
                                        "redstone_wire[east=side,north=none,"
                                        "power=0,south=none,west=side]")
        self.assertEqual(len(complaints), 2, complaints)
        self.assertTrue(complaints[1].startswith(
            "net light: (8, 64, 4): unreached: "))
        self.assertEqual(verify(self.line, save), complaints[:1])

    def test_verify_says_where_there_is_nothing_to_read(self):
        _, save = self.scene()
        far = verify(lamp_line().at(60, 63, 4), save)
        self.assertEqual(far[0], "(60, 63, 4): nothing to read -- chunk (3, 0) "
                                 "is not generated")
        self.assertEqual(len(far), 10)
        top = verify(lamp_line().at(4, 319, 4), save)
        self.assertIn("(4, 320, 4): nothing to read -- y is outside the world",
                      top)

    def test_verify_holds_the_volume(self):
        _, save = self.scene()
        kept = Circuit([Part.block((0, -1, 0), STONE, casing=True)],
                       name="kept", volume={(0, 0, 0): "access",
                                            (0, 1, 0): "clear"})
        save.set_block(20, 64, 20, GOLD)
        self.assertEqual(verify(kept.at(20, 63, 20), save), [
            "(20, 64, 20): holds minecraft:gold_block, in the space the "
            "machine keeps clear (access)"])

    def test_verify_holds_a_block_entity_where_its_block_keeps_one(self):
        """No phase-1 circuit holds one, so the circuit's cells are patched
        to a chest: a chest with no block entity is a complaint, and one
        with its block entity is none."""
        _, save = self.scene()
        chest = BlockState.parse("minecraft:chest[facing=north,type=single,"
                                 "waterlogged=false]")
        cell = (14, 64, 14)
        save.set_block(*cell, chest)
        placed = lamp_line().at(4, 63, 4)
        with mock.patch.object(Circuit, "world_cells",
                               lambda self: {cell: chest}):
            self.assertEqual(verify(placed, save), [
                "(14, 64, 14): minecraft:chest[facing=north,type=single,"
                "waterlogged=false] holds no minecraft:chest block entity, "
                "which its rule keeps there"])
            save.dimension().chunk(0, 0).data["block_entities"] = TagList(
                [TagCompound({"id": TagString("minecraft:chest"),
                              "x": TagInt(14), "y": TagInt(64),
                              "z": TagInt(14),
                              "Items": TagList(element_type=TAG_COMPOUND)})],
                element_type=TAG_COMPOUND)
            self.assertEqual(verify(placed, save), [])

    def test_verify_refuses_an_unplaced_circuit_and_flags_not_bools(self):
        _, save = self.scene()
        with self.assertRaises(NBTError):
            verify(lamp_line(), save)
        for flag in ("at_rest", "signals"):
            with self.subTest(flag=flag):
                with self.assertRaises(NBTError):
                    verify(self.line, save, **{flag: 1})


# --------------------------------------------------------------------------
# The writer: Builder.machine, over patched verdict tables
# --------------------------------------------------------------------------

#: The lamp switch on the scene's own stone: its casing stands already.
SWITCH = LampSwitch(casing=STONE)

#: The play a switch at work stands in, as the slice's traces are expected
#: to show it: what a test patches proven.PLAYED with to ask after a
#: machine already standing and running.
LINE_PLAY = {
    "minecraft:lever": frozenset({"powered"}),
    "minecraft:redstone_lamp": frozenset({"lit"}),
    "minecraft:redstone_wire": frozenset({"power"}),
    "minecraft:repeater": frozenset({"powered"}),
}

#: The switch's cells' box, unturned: 11 across, 2 up, 12 out.
SWITCH_SIZE = (11, 2, 12)

#: Where the writer's tests stand the switch, facing south: its lever at
#: (4, 64, 4), its lamp at (14, 64, 15), the floor block in front of the
#: lever (4, 63, 3) and the doorstep three in front, (4, 63, 1).
AT = (4, 63, 4)
DOOR = (4, 63, 1)


def switch_verdicts(circuit=None, frames=FRAMES, **fields) -> dict:
    """A verdict table of passes for ``circuit`` -- the lamp switch unless
    told -- at each of ``frames``, each over every class and pinned to the
    turned layout's own digest, as a run of the game would pin it; or as
    ``fields`` say."""
    made = (SWITCH.circuit() if circuit is None else circuit).unplaced()
    found = []
    for facing, mirrored in frames:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(verdict(facing, mirrored,
                             **{"placed": turned.placed_digest(), **fields}))
    return {made.layout_digest(): tuple(found)}


def button_line() -> Circuit:
    """A floor button, a dust and a lamp on a stone casing course, its net
    the button to the lamp: no rest rule judges a button, and no hand here
    presses one, so three of its entries are not judged."""
    return Circuit(
        [Part.block((a, -1, 0), STONE, casing=True) for a in range(3)]
        + [Part.button((0, 0, 0), on="down", block="minecraft:stone_button"),
           Part.dust((1, 0, 0)), Part.lamp((2, 0, 0))],
        name="button", nets=[Net("light", ((0, 0, 0),), ((2, 0, 0),))])


def running(placed) -> dict:
    """The placed circuit's cells as they stand with its lever thrown and
    the line settled, by the static model -- which the lamp switch's own
    tests hold to the power the game gives its line."""
    cells = placed.world_cells()
    lever, = (cell for cell, state in cells.items()
              if state.name == "minecraft:lever")
    return redstone.settle(PlanView.of(cells), list(cells),
                           forced={lever: redstone.worked(cells[lever])}
                           ).states


class WriterCase(MachineSceneCase):
    """A test of the writer, over verdict and play tables it patches: both
    empty unless the test fills ``self.verdicts`` or ``self.played``, so
    the shipped ``proven.py``, which a new run of the game moves, is never
    what a test reads -- and its casing classes patched empty beside them
    (``proven.CLASSES``, made where the shipped table has none yet), since
    stone and smooth stone are one class, and once the game has run a
    second layout of it a smooth-stone rule would be ``equivalent`` from
    the shipped table; and its tilings (``proven.TILINGS``, made where the
    shipped table has none yet) likewise, so a tiled layout is ``tiled``
    only under a table its test makes."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.played: dict = {}
        self.classes: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts),
                            ("PLAYED", self.played),
                            ("CLASSES", self.classes),
                            ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def session(self, version: int = machine_scene.NEWEST, *, older=(),
                newer=()):
        """``(directory, save, b)``: a fresh scene and a Builder over it."""
        directory, save = self.scene(version, older=older, newer=newer)
        return directory, save, Builder(save)

    def assertRefused(self, b, directory, save, call, *pieces, kind=Refused):
        """``call()`` raises ``kind`` -- for a plain ``NBTError``, never a
        refusal -- its message holding each of ``pieces``, and leaves
        nothing written: the scene as set up is saved first, so the bytes
        held are the bytes the call met. Returns the exception."""
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        reserved = dict(b._reserved)
        with self.assertRaises(kind) as caught:
            call()
        if kind is NBTError:
            self.assertNotIsInstance(caught.exception, Refused,
                                     "an argument or a bug, not a refusal")
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn, reserved=reserved)
        return caught.exception

    def assertLeftAsItWas(self, b, directory, save, call, *pieces):
        """``call()`` refused, its message holding each of ``pieces``, from
        a session that has written already: the journal, the claims, the
        records, the reservations, the rng, the entities counted and every
        region file and entity file, saved, exactly as they were before it.
        Returns the refusal."""
        save.save()
        before = regions(directory)

        def state():
            return (b.blocks_set, b.journal.chunks(), b.entities_added,
                    dict(b._machined), list(b._machines), dict(b._reserved),
                    set(b._claimed))

        held, drawn = state(), b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            call()
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertEqual(state(), held)
        self.assertTrue(b.rng.getstate() == drawn, "nothing drawn")
        save.save()
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], f"{name} differs")
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            f"entities {name} differs")
        return caught.exception


class ArgumentTests(WriterCase):
    """Check 0, a session that is over, then check 1: every argument
    refused before anything is read, and nothing written."""

    def test_a_restored_site_stops_the_writer_before_anything_else(self):
        """A Builder whose worksite was restored is dead: a plain NBTError
        naming the restore, before its arguments are even looked at."""
        directory, _ = self.scene()
        site = Worksite.open(directory, (0, 0), (30, 30), name="restored")
        b = site.builder()
        site.restore()
        before = regions(directory)
        drawn = b.rng.getstate()
        for name, call in (
                ("the switch", lambda: b.machine(SWITCH.at(*AT),
                                                 doorstep=DOOR)),
                ("no circuit at all", lambda: b.machine(None)),
                ("a proof it does not know", lambda: b.machine(
                    SWITCH.at(*AT), doorstep=DOOR, proof="ran"))):
            with self.subTest(name):
                with self.assertRaises(NBTError) as caught:
                    call()
                self.assertNotIsInstance(caught.exception, Refused,
                                         "a dead builder, not a refusal")
                self.assertIn("restored", str(caught.exception))
        self.assertNothingWritten(directory, site.save, b, before=before,
                                  drawn=drawn)

    def test_every_argument_is_refused_before_anything_is_read(self):
        directory, save, b = self.session()
        b.reserve(40, 40, 44, 44, name="garden")
        # A pad's name as level_pad registers one, without writing the pad.
        b._pads["yard"] = (40, 0, 44, 4)
        placed = SWITCH.at(*AT)

        def call(*args, **kwargs):
            return lambda: b.machine(*args, **kwargs)

        wrongs = {
            "a rule, not its circuit": (call(SWITCH, doorstep=DOOR),
                                        "takes a placed Circuit"),
            "nothing": (call(None), "not NoneType"),
            "a circuit not placed": (call(SWITCH.circuit(), doorstep=DOOR),
                                     "machine 'lamp switch' is not placed"),
            "walk not a bool": (call(placed, doorstep=DOOR, walk=1), "walk"),
            "dig not a bool": (call(placed, doorstep=DOOR, dig="yes"), "dig"),
            "overwrite not a bool": (call(placed, doorstep=DOOR,
                                          overwrite=None), "overwrite"),
            "allow_destruction not a bool": (
                call(placed, doorstep=DOOR, allow_destruction=0),
                "allow_destruction"),
            "a doorstep of two numbers": (call(placed, doorstep=(4, 63)),
                                          "the doorstep must be three"),
            "a doorstep of floats": (call(placed, doorstep=(4.0, 63, 1)),
                                     "the doorstep must be three"),
            "a doorstep of bools": (call(placed, doorstep=(True, 63, 1)),
                                    "the doorstep must be three"),
            "spill a bool": (call(placed, doorstep=DOOR, spill=True),
                             "spill="),
            "spill text": (call(placed, doorstep=DOOR, spill="here"),
                           "spill="),
            "spill a cell of two": (call(placed, doorstep=DOOR,
                                         spill=[(1, 2)]), "spill="),
            "a proof word it does not know": (
                call(placed, doorstep=DOOR, proof="ran"),
                "run, equivalent, tiled, model, static"),
            "a proof capitalized": (call(placed, doorstep=DOOR, proof="Run"),
                                    "proof="),
            "no proof": (call(placed, doorstep=DOOR, proof=None), "proof="),
            "an empty name": (call(placed, doorstep=DOOR, name=""),
                              "name="),
            "a name that is no text": (call(placed, doorstep=DOOR, name=3),
                                       "name="),
            "a reservation's name": (call(placed, doorstep=DOOR,
                                          name="garden"),
                                     "'garden' is already a reservation"),
            "a pad's name": (call(placed, doorstep=DOOR, name="yard"),
                             "'yard' is already a pad"),
            "a control and no doorstep": (
                call(placed),
                "port 'switch', stood at (4, 63, 3)): name the doorstep="),
        }
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        read = AssertionError("read the world")
        with mock.patch.object(MinecraftSave, "get_block", side_effect=read), \
                mock.patch.object(Dimension, "blocks", side_effect=read):
            for name, (attempt, piece) in wrongs.items():
                with self.subTest(name):
                    with self.assertRaises(NBTError) as caught:
                        attempt()
                    self.assertNotIsInstance(caught.exception, Refused)
                    self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn,
                                  reserved={"garden": (40, 40, 44, 44)})

    def test_a_control_with_no_stand_never_reaches_the_writer(self):
        """Every hand port has the floor block a player stands on: the
        circuit refuses one without it as it is made."""
        with self.assertRaises(NBTError):
            Circuit([Part.block((0, -1, 0), STONE, casing=True),
                     Part.lever((0, 0, 0), on="down")], name="no stand",
                    ports=[Port("switch", (0, 0, 0), "north", HAND)])


class DeferredTests(WriterCase):
    """Check 2: what nothing here writes yet, refused by name off the
    circuit and the generated facts, and nothing written. A block that
    holds a block entity is written with what its part declares, and an
    item frame or a minecart with the entity pastes
    (``tests/test_machine_contents.py``); a block no part writes is no
    part of a circuit at all."""

    def test_a_block_no_part_writes_is_refused_by_the_parts(self):
        """``Part.block`` takes a plain block, and names why each block that
        keeps a block entity no part writes is none: a jukebox, which no
        part writes yet; a trapped chest, a signal source while it is open,
        whose part comes later; and a moving piston, a travel in progress,
        which no circuit holds -- named as the travel it is, never as a
        block entity. A block a part does write is named by the part to
        use: a chest, and a lectern, which ``Part.lectern`` writes."""
        plain = ("Part.block takes a plain block -- casing, a carrier, a "
                 "floor, glass -- and ")
        cases = (
            ("minecraft:jukebox", "minecraft:jukebox is not one: it holds a "
             "block entity, and no part writes one for it yet"),
            ("minecraft:trapped_chest", "minecraft:trapped_chest is not one: "
             "a trapped chest is a signal source while it is open: a part "
             "for it comes with M4"),
            ("minecraft:moving_piston", "minecraft:moving_piston is not one: "
             "a moving piston is a travel in progress, never a block a "
             "circuit holds"),
            ("minecraft:chest", "minecraft:chest is not one: use Part.chest"),
            ("minecraft:lectern", "minecraft:lectern is not one: use "
             "Part.lectern"),
        )
        for block, words in cases:
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.block((0, 0, 0), block)
                self.assertEqual(str(caught.exception), plain + words)

    def test_a_rail_lava_and_flowing_water_are_refused(self):
        cases = (
            ("minecraft:rail", Refused,
             "it holds a rail -- the minecraft:rail at (20, 64, 20) -- and "
             "rails and what a cart does on them are not judged yet"),
            ("minecraft:lava", NBTError, "is lava, and the water check "
                                         "follows water alone"),
            ("minecraft:water[level=3]", NBTError, "is flowing water"),
        )
        for block, kind, piece in cases:
            with self.subTest(block=block):
                placed = found_part(STONE, block, name="found").at(20, 63, 20)
                directory, save, b = self.session()
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(placed, proof="static"), piece,
                    kind=kind)

    def test_a_piston_is_not_refused_here_and_its_stroke_is_judged(self):
        """A retracted piston passes check 2 and is judged by check 13: a
        found piston pushing up, and a sticky one pushing north, each
        declaring no stroke, are refused there for the cell their arm
        would enter, which the circuit does not claim -- the motion
        model's words -- and never for holding a piston; nothing
        written."""
        cases = (("minecraft:piston[facing=up]", (20, 65, 20)),
                 ("minecraft:sticky_piston[facing=north]", (20, 64, 19)))
        for block, enters in cases:
            with self.subTest(block=block):
                placed = found_part(STONE, block, name="found").at(20, 63, 20)
                directory, save, b = self.session()
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(placed, proof="static"),
                    "machine 'found' cannot be written: its pistons would "
                    "not move as its rule says -- ",
                    f"the piston at (20, 64, 20) pushes into {enters}, which "
                    f"the rule does not claim")
                self.assertNotIn("holds a piston", str(refused))

    def test_an_arm_or_a_moving_piston_is_refused_as_a_guard(self):
        """No part writes a piston's arm or a moving piston, so check 2's
        refusal of either is reached only through a cell map patched to
        hold one: each named, in this library's own words, before the proof
        is looked up, and nothing written."""
        placed = SWITCH.at(*AT)
        cells = placed.world_cells()
        arm = BlockState.parse("minecraft:piston_head[facing=up]")
        moving = BlockState.parse("minecraft:moving_piston[facing=up]")
        patched = {**cells, (20, 64, 20): arm, (21, 64, 20): moving}
        directory, save, b = self.session()
        with mock.patch.object(Circuit, "world_cells",
                               lambda self: dict(patched)):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(placed, doorstep=DOOR, proof="static"),
                "machine 'lamp switch' cannot be written yet: 2 faults, "
                "first: it holds a piston's arm -- the minecraft:piston_head "
                "at (20, 64, 20) -- and a machine is written at rest, its "
                "pistons retracted. Nothing was written")
        self.assertEqual(refused.faults, [
            "it holds a piston's arm -- the minecraft:piston_head at (20, 64, "
            "20) -- and a machine is written at rest, its pistons retracted",
            "it holds a moving piston -- the minecraft:moving_piston at (21, "
            "64, 20) -- a travel in progress, and a machine is written at "
            "rest, its pistons retracted"])

    def test_what_a_machine_needs_of_where_it_stands_is_refused(self):
        """A need nothing judges yet is refused by name; the sky over a
        daylight detector is not among them, since check 5 judges it
        (``SkyTests``)."""
        directory, save, b = self.session()
        needs = (("sky", (0, 0, 0)), ("dark", (0, 0, 0)))
        with mock.patch.object(Circuit, "needs",
                               new=property(lambda self: needs)):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR,
                                  proof="static"),
                "it needs ('dark', (0, 0, 0)) where it stands, which nothing "
                "here judges yet")
        self.assertNotIn("sky", str(refused))

    def test_tnt_asks_for_allow_destruction_and_a_worksite(self):
        placed = found_part(STONE, "minecraft:tnt", name="charge").at(20, 63,
                                                                      20)
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save, lambda: b.machine(placed, proof="static"),
            "would destroy what it reaches -- the minecraft:tnt at (20, 64, "
            "20) -- so it is written only with allow_destruction=True",
            kind=NBTError)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, proof="static", allow_destruction=True),
            "a destructive machine is built only from a worksite's "
            "site.builder(), so restore() can take it back")
        # A rule that says it is destructive is held the same way.
        with mock.patch.object(Circuit, "destructive",
                               new=property(lambda self: True)):
            self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR,
                                  proof="static"),
                "its rule says it does", kind=NBTError)
        # From a worksite's builder it passes that check, and the next one
        # refuses it: the game has not run it.
        directory, _ = self.scene()
        site = Worksite.open(directory, (10, 10), (30, 30), name="blast")
        b = site.builder()
        refused = self.assertRefused(
            b, directory, site.save,
            lambda: b.machine(placed, allow_destruction=True),
            "has not been run in the game")
        self.assertNotIn("destructive", str(refused))


class ProofTests(WriterCase):
    """Checks 3 and 7: the proof looked up for the layout as it would stand,
    and refused below ``proof=`` or failed in the game -- each refusal
    byte for byte."""

    def test_the_sites_the_tests_stand_on_are_interior(self):
        self.assertEqual(site_class(SWITCH.at(*AT).corner(), SWITCH_SIZE), 9)
        self.assertIsNotNone(site_class(SWITCH.at(10, 63, 4).corner(),
                                        SWITCH_SIZE))

    def test_a_layout_the_game_ran_here_is_written_at_run(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        result = b.machine(SWITCH.at(*AT), doorstep=DOOR)
        self.assertEqual(result.proof.level, "run")
        self.assertTrue(str(result.proof).startswith(
            "run, 26.4.1: the game ran this exact layout facing south"))

    def test_a_layout_nothing_has_run_is_refused_unless_static_is_asked(self):
        smooth = LampSwitch(casing="minecraft:smooth_stone").at(*AT)
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(smooth, doorstep=DOOR, dig=True),
            "machine 'lamp switch' has not been run in the game as it would "
            "stand here -- static, 26.4.1: nothing here has run this layout",
            "Run it with tools/probe_machines.py, or pass proof='static'")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(smooth, doorstep=DOOR, dig=True, proof="run"),
            "static, 26.4.1")
        result = b.machine(smooth, doorstep=DOOR, dig=True, proof="static")
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.written, 44)

    def test_a_world_at_another_version_is_static(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session(5023)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR),
            "the world was last saved by DataVersion 5023, and the game that "
            "ran this layout is 26.4.1 (5141)",
            "This library's verdicts are of Minecraft 26.4.1 (DataVersion "
            "5141) alone, and no tool here runs a layout in another game: "
            "pass proof='static' to build it on the static checks alone. "
            "Nothing was written")
        result = b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static")
        self.assertEqual(result.proof.level, "static")

    def test_a_world_a_newer_game_saved_is_told_what_to_do(self):
        """A world saved by a newer game than the verdicts' -- the library's
        DataVersion patched below the scene's -- is refused saying to pass
        ``proof='static'``, or to redo the game runs in a checkout with
        that game, by the steps ``CLAUDE.md`` lists: never to open the world
        in a game, which converts its chunks one way. The words are
        ``proof.refuse_proof``'s, the writer's own since it calls it."""
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        with mock.patch.object(proven, "DATA_VERSION", 4903):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR),
                "machine 'lamp switch' has not been run in the game as it "
                "would stand here -- static, 26.4.1: ",
                "This library's verdicts are of Minecraft 26.4.1 (DataVersion "
                "4903), and a newer game saved the world: until a release "
                "carries that game's verdicts, pass proof='static' to build "
                "it on the static checks alone, which are 26.4.1's too; or, in "
                "a checkout with that game installed, redo the game runs for "
                "it (CLAUDE.md, \"Verifying\": the steps after a game "
                "update, ending in tools/probe_machines.py --all), after "
                "which tools/bench_machine.py --record records a layout of "
                "your own. Nothing was written")
        self.assertNotIn("open", str(refused).split(" -- ", 1)[1].split(
            "This library's", 1)[1])

    def test_a_chunk_at_another_version_is_static_and_named(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session(older=((1, 0),))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(10, 63, 4), doorstep=(10, 63, 1)),
            "static, 26.4.1: chunk (1, 0) is at DataVersion 5023, and the game "
            "ran this layout in 5141 chunks")

    def test_a_site_the_verdicts_do_not_cover_is_static(self):
        here = site_class(SWITCH.at(*AT).corner(), SWITCH_SIZE)
        self.verdicts.update(switch_verdicts(
            classes=frozenset({(here + 1) % 256})))
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR),
            f"at 1 hash class, not at this site's ({here})")

    def test_a_verdict_for_another_turned_layout_is_static(self):
        table = switch_verdicts()
        digest, = table
        table[digest] = tuple(entry._replace(placed="e" * 64)
                              for entry in table[digest])
        self.verdicts.update(table)
        placed = SWITCH.at(*AT)
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, doorstep=DOOR),
            "eeeeeeeeeeee...", f"{placed.placed_digest()[:12]}...",
            "python tools/probe_machines.py --version 26.4.1 --rule "
            "lamp_switch")

    def test_a_layout_the_game_failed_is_refused_whatever_proof_says(self):
        failed = ("on_off: lit_after at (10, 0, 11) asked lit=true, found "
                  "minecraft:redstone_lamp[lit=false] at tick 4")
        self.verdicts.update(switch_verdicts(outcome="fail", failed=failed))
        directory, save, b = self.session()
        for level in PROOF_LEVELS:
            with self.subTest(proof=level):
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR,
                                      proof=level),
                    f"machine 'lamp switch' failed in the game: {failed}. "
                    f"The layout does not do what its rule says")
                self.assertEqual(refused.faults, [failed])


class FeatureTests(WriterCase):
    """Check 4: the world runs by the rules the verdicts were given under."""

    #: Check 4's words for a cart in a world under the minecart experiment:
    #: this library's own, pinned.
    CART_RULES = ("the world enables the minecart_improvements experiment, "
                  "under which a minecart moves by other rules "
                  "(AbstractMinecart.useExperimentalMovement), and the "
                  "game's test server runs every verdict with it off "
                  "(proven.DISABLED)")

    def test_a_world_with_the_experimental_redstone_is_refused(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        save.level.root["Data"]["DataPacks"]["Enabled"].append(
            TagString("redstone_experiments"))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR),
            "the world enables the redstone_experiments pack, whose wire the "
            "game's test server does not run")

    def test_a_cart_in_a_world_with_the_minecart_experiment_is_refused(self):
        """A machine standing a minecart, in a world that turns on the
        minecart_improvements experiment -- by its pack or by its feature
        flag -- is refused with nothing written, entity files and all:
        ``AbstractMinecart.useExperimentalMovement`` moves a cart by
        ``NewMinecartBehavior`` there (javap 26.3), and the game's test
        server ran every verdict with it off. A machine standing only an
        item frame is written in that world, and the cart in a world that
        turns on no experiment; a world turning on the experimental
        redstone as well refuses the cart for both, in one refusal."""
        self.assertIn("minecart_improvements", proven.DISABLED)
        cart = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                        Part.cart((0, 0, 0), kind="plain")], name="cart")
        frame = Circuit(
            [Part.block((0, -1, o), STONE, casing=True) for o in (0, 1)]
            + [Part.block((0, 0, 1), STONE), Part.frame((0, 0, 0), on="south")],
            name="frame")

        def pack(data):
            data["DataPacks"]["Enabled"].append(
                TagString("minecart_improvements"))

        def feature(data):
            data["enabled_features"] = TagList(
                [TagString("minecraft:vanilla"),
                 TagString("minecraft:minecart_improvements")],
                element_type=TAG_STRING)

        for name, turn_on in (("its pack", pack), ("its feature", feature)):
            with self.subTest(name):
                directory, save, b = self.session()
                turn_on(save.level.root["Data"])
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(cart.at(20, 63, 20), proof="static"),
                    f"machine 'cart' cannot be written: {self.CART_RULES}. "
                    f"Nothing was written")
                self.assertEqual(refused.faults, [self.CART_RULES])
                result = Builder(save).machine(frame.at(30, 63, 30),
                                               proof="static")
                self.assertEqual(result.entities, 1)
        directory, save, b = self.session()
        self.assertEqual(b.machine(cart.at(20, 63, 20),
                                   proof="static").entities, 1)
        directory, save, b = self.session()
        pack(save.level.root["Data"])
        save.level.root["Data"]["DataPacks"]["Enabled"].append(
            TagString("redstone_experiments"))
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(cart.at(20, 63, 20), proof="static"),
            "machine 'cart' cannot be written: 2 faults, first: the world "
            "enables the redstone_experiments pack")
        self.assertEqual(refused.faults[1], self.CART_RULES)


class ReachTests(WriterCase):
    """Check 5: every chunk the machine reaches generated and finished,
    every height inside the world."""

    def test_a_machine_past_what_the_world_holds_is_refused(self):
        cases = {
            "a chunk never generated": (SWITCH.at(40, 63, 4),
                                        "chunk (3, 0) is not generated"),
            "past the top of the world": (SWITCH.at(4, 319, 4),
                                          "y=320..320 is past the world's "
                                          "-64..319"),
        }
        for name, (placed, piece) in cases.items():
            with self.subTest(name):
                directory, save, b = self.session()
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(placed, walk=False, proof="static"),
                    "machine 'lamp switch' cannot be written: " + piece)

    def test_a_state_the_game_does_not_have_is_refused(self):
        """No circuit holds one -- its parts are checked as they are made --
        so the circuit is patched to name one: the plan's own check refuses
        it, as _commit would, before anything is read for it."""
        wrong = BlockState.parse("minecraft:lever[face=floor,facing=north,"
                                 "powered=false,glowing=true]")
        directory, save, b = self.session()
        with mock.patch.object(Circuit, "world_cells",
                               lambda self: {(4, 64, 4): wrong}):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(*AT), walk=False, proof="static"),
                "machine 'lamp switch' cannot be written: ", "glowing")
        self.assertIsInstance(refused, IllegalBlock)

    def test_a_chunk_not_finished_is_refused(self):
        directory, save, b = self.session()
        chunk = save.dimension().chunk(2, 0)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(30, 63, 4), walk=False,
                              proof="static"),
            "chunk (2, 0) is at minecraft:features, not finished terrain")


class VersionTests(WriterCase):
    """Check 6: no chunk the machine's cells stand in, written or not, newer
    than level.dat, refused before the first paste, which the lower tier
    would refuse only after the pastes ahead of it had landed."""

    def test_a_chunk_newer_than_the_world_is_refused_before_any_paste(self):
        directory, save, b = self.session(4903, newer=((1, 0),))
        with mock.patch.object(Builder, "_commit",
                               side_effect=AssertionError("committed")):
            refused = self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(10, 63, 4), doorstep=(10, 63, 1),
                                  proof="static"),
                "chunk (1, 0) is at DataVersion 5023, newer than the world's "
                "level.dat (4903), and a paste into it would be refused after "
                "the pastes before it had landed")
        self.assertEqual(len(refused.faults), 1)

    def test_a_newer_chunk_is_refused_where_nothing_would_be_written(self):
        """Every chunk the machine's cells stand in is asked, written or
        not: with the lamp switch's cells in chunk (1, 0) standing as its
        rule lays them, a 26.2 world gets one paste, into chunk (0, 0)
        alone, and the same world holding chunk (1, 0) newer than it is
        refused all the same, with nothing written."""
        placed = SWITCH.at(10, 63, 4)
        stood = {cell: state for cell, state in placed.world_cells().items()
                 if cell[0] >> 4 == 1}
        for newer in ((), ((1, 0),)):
            with self.subTest(newer=newer):
                directory, save, b = self.session(4903, newer=newer)
                for cell, state in stood.items():
                    save.set_block(*cell, state)
                if newer:
                    refused = self.assertRefused(
                        b, directory, save,
                        lambda: b.machine(placed, doorstep=(10, 63, 1),
                                          proof="static"),
                        "chunk (1, 0) is at DataVersion 5023, newer than "
                        "the world's level.dat (4903)")
                    self.assertEqual(len(refused.faults), 1)
                    continue
                with mock.patch.object(b, "_commit",
                                       wraps=b._commit) as commit:
                    b.machine(placed, doorstep=(10, 63, 1), proof="static")
                (ops,), _ = commit.call_args
                self.assertEqual([op[1].box for op in ops],
                                 [(10, 64, 4, 15, 64, 15)])

    def test_a_paste_newer_than_the_world_is_refused_in_stamps_words(self):
        directory, save, b = self.session(4903)
        with self.assertRaises(NBTError) as caught:
            b._paste_of(Schematic.new(1, 1, 1, 5023, fill=STONE), (0, 64, 0),
                        paste_air=True, entities=False)
        self.assertIn("this schematic was made by a newer Minecraft "
                      "(DataVersion 5023) than the world (DataVersion 4903)",
                      str(caught.exception))


class ClaimTests(WriterCase):
    """Check 8: a cell another writer of the session claims is refused,
    named with whose; a machine's own claim is kept apart from the cells
    the flights and approaches claim."""

    def test_a_cell_a_flight_or_an_approach_claims_is_refused(self):
        for who, approached in (("a flight", False), ("an approach", True)):
            with self.subTest(who):
                directory, save, b = self.session()
                b._claimed.add((4, 64, 9))
                if approached:
                    b._approached.add((4, 64, 9))
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR,
                                      proof="static"),
                    f"(4, 64, 9) is claimed by {who} this session built")
                self.assertEqual(b._claimant((4, 64, 9)), who)

    def test_a_machine_claims_its_cells_by_its_name_apart_from_the_rest(self):
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static", name="first")
        self.assertEqual(b._claimed, set())
        self.assertEqual(b._machined, dict.fromkeys(placed.claim(), "first"))
        self.assertEqual(b._claimant((4, 64, 4)), "a machine")
        self.assertEqual(b._claimant((4, 64, 3)), "a flight")
        refused = self.assertLeftAsItWas(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static"),
            "machine 'lamp switch' would stand where another writer of this "
            "session claims: 44 cells, first: (4, 63, 4) is claimed by "
            "machine 'first', which this session wrote")
        self.assertEqual(len(refused.faults), 44)

    def test_a_machine_claims_the_cell_its_entity_stands_in(self):
        """A cart's cell is its machine's: the same cart written again by
        the session is refused, naming that cell, and leaves the session,
        the region files and the entity file the first write made exactly
        as they were -- which ``assertLeftAsItWas`` holds byte for byte, as
        an entity slipped into that file behind the Builder's back shows."""
        cart = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                        Part.cart((0, 0, 0), kind="plain")], name="cart")
        placed = cart.at(20, 63, 20)
        directory, save, b = self.session()
        b.machine(placed, proof="static", name="first")
        self.assertEqual(b._machined, dict.fromkeys(placed.claim(), "first"))
        refused = self.assertLeftAsItWas(
            b, directory, save, lambda: b.machine(placed, proof="static"),
            "(20, 63, 20) is claimed by machine 'first'")
        self.assertIn("(20, 64, 20) is claimed by machine 'first', which "
                      "this session wrote", refused.faults)
        self.assertEqual(sorted(regions(directory).entities), ["r.0.0.mca"])

        def slipped():
            self.assertTrue(save.spawn_entity("minecraft:pig", 21.5, 64.0,
                                              20.5))
            raise Refused("refused after an entity slipped in")

        with self.assertRaises(AssertionError) as caught:
            self.assertLeftAsItWas(b, directory, save, slipped)
        self.assertIn("entities r.0.0.mca differs", str(caught.exception))


class OccupancyTests(WriterCase):
    """Check 9: what stands in the machine's cells -- its block already,
    air, what dig= or overwrite= takes -- and never water."""

    def test_its_casing_on_its_own_stone_stands_already(self):
        directory, save, b = self.session()
        result = b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static")
        self.assertEqual((result.written, result.already, result.cleared,
                          result.removed), (22, 22, 0, {}))

    def test_ground_is_taken_with_dig_and_nothing_else_without_overwrite(self):
        smooth = LampSwitch(casing="minecraft:smooth_stone").at(*AT)
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(smooth, doorstep=DOOR, proof="static"),
            "machine 'lamp switch' cannot be written: 22 cells are taken, "
            "first: (4, 63, 4) holds minecraft:stone, where the machine needs "
            "minecraft:smooth_stone: pass dig=True to set it into the ground")
        self.assertEqual(len(refused.faults), 22)
        result = b.machine(smooth, doorstep=DOOR, proof="static", dig=True)
        self.assertEqual(result.removed, {STONE: 22})
        self.assertEqual((result.written, result.already), (44, 0))

        directory, save, b = self.session()
        save.set_block(4, 64, 9, "minecraft:bricks")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                              dig=True),
            "(4, 64, 9) holds minecraft:bricks, where the machine needs "
            "minecraft:redstone_wire[east=none,north=side,power=0,south=side,"
            "west=none]: pass overwrite=True to write over it")
        result = b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                           overwrite=True)
        self.assertEqual(result.removed, {"minecraft:bricks": 1})

    def test_water_in_a_machine_cell_is_refused_whatever_overwrite_says(self):
        directory, save, b = self.session()
        save.set_block(4, 64, 9, "minecraft:water")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                              dig=True, overwrite=True),
            "(4, 64, 9) holds minecraft:water[level=0], and a machine is not "
            "written into water: drain it first with grade(drain=True)")

    def test_lava_in_a_machine_cell_is_refused_whatever_overwrite_says(self):
        directory, save, b = self.session()
        save.set_block(4, 64, 9, "minecraft:lava")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                              dig=True, overwrite=True),
            "(4, 64, 9) holds minecraft:lava[level=0], and a machine is not "
            "written into lava")

    def test_the_space_it_keeps_clear_is_cleared_or_refused(self):
        """The cell the line keeps clear, (6, 66, 4): bricks there refused,
        dig= or not; water whatever dig= and overwrite= say; dirt taken by
        dig=True, written air, counted cleared and named removed."""
        placed = lamp_line(volume=KEPT_CLEAR).at(4, 63, 4)

        def call(b, **arguments):
            return lambda: b.machine(placed, doorstep=(4, 63, 1),
                                     proof="static", dig=True, **arguments)

        directory, save, b = self.session()
        save.set_block(6, 66, 4, "minecraft:bricks")
        refused = self.assertRefused(
            b, directory, save, call(b),
            "machine 'lamp line' cannot be written: (6, 66, 4) holds "
            "minecraft:bricks, in the space the machine keeps clear (clear). "
            "Nothing was written")
        self.assertEqual(len(refused.faults), 1)

        directory, save, b = self.session()
        save.set_block(6, 66, 4, "minecraft:water")
        self.assertRefused(
            b, directory, save, call(b, overwrite=True),
            "(6, 66, 4) holds minecraft:water[level=0], and a machine is not "
            "written into water")

        directory, save, b = self.session()
        save.set_block(6, 66, 4, "minecraft:dirt")
        result = call(b)()
        self.assertEqual((result.written, result.already, result.cleared),
                         (10, 0, 1))
        self.assertEqual(result.removed, {"minecraft:dirt": 1, STONE: 5})
        self.assertEqual(save.get_block(6, 66, 4).name, "minecraft:air")
        self.assertEqual(b._machines[0].cleared, frozenset({(6, 66, 4)}))

    def test_a_switch_standing_and_lit_already_is_left_as_it_stands(self):
        """Its lever on and its lamp lit, every cell stands as laid once
        the play table names what play changes: nothing written, the lamp
        still lit. Without it a lit lamp is no lamp the rule laid."""
        placed = SWITCH.at(*AT)
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        for play in (LINE_PLAY, {}):
            with self.subTest(played=bool(play)):
                self.played.clear()
                self.played.update(play)
                directory, save, b = self.session()
                for cell, state in running(placed).items():
                    save.set_block(*cell, state)
                self.assertEqual(save.get_block(14, 64, 15), lit)
                if not play:
                    refused = self.assertRefused(
                        b, directory, save,
                        lambda: b.machine(placed, doorstep=DOOR,
                                          proof="static"),
                        "22 cells are taken, first: (4, 64, 4) holds "
                        "minecraft:lever[face=floor,facing=north,"
                        "powered=true]")
                    self.assertIn(
                        "(14, 64, 15) holds minecraft:redstone_lamp"
                        "[lit=true], where the machine needs minecraft:"
                        "redstone_lamp[lit=false]: pass overwrite=True to "
                        "write over it", refused.faults)
                    continue
                result = b.machine(placed, doorstep=DOOR, proof="static")
                self.assertEqual((result.written, result.already), (0, 44))
                self.assertEqual(b.blocks_set, 0)
                self.assertEqual(save.get_block(14, 64, 15), lit)


class ClaimantTests(WriterCase):
    """Who a refusal says claims a cell: a machine's cell a later flight or
    approach was laid over is theirs to name."""

    def test_a_flight_or_an_approach_over_a_machines_cell_is_named(self):
        directory, save, b = self.session()
        b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static")
        cell = (4, 64, 9)
        self.assertEqual(b._claimant(cell), "a machine")
        b._claimed.add(cell)
        self.assertEqual(b._claimant(cell), "a flight")
        b._approached.add(cell)
        self.assertEqual(b._claimant(cell), "an approach")
        self.assertEqual(b._claimant((40, 64, 40)), "a flight",
                         "a cell nobody claims reads as it always has")


class AuditTests(WriterCase):
    """Check 10: what the plan would leave that the game will not keep,
    the survival audit's own refusal."""

    def test_dust_over_air_is_refused(self):
        loose = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                         Part.lever((0, 0, 0), on="down"),
                         Part.dust((1, 0, 0))], name="loose dust")
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(loose.at(10, 64, 10), proof="static"),
            "machine 'loose dust' would leave a block the game will not keep")
        self.assertEqual([(type(fault), fault.cell)
                          for fault in refused.faults],
                         [(Unsupported, (11, 65, 10))])

    def test_an_iron_door_nothing_opens_is_refused(self):
        door = found_part(STONE, "minecraft:iron_door[facing=north,"
                                 "half=lower]",
                          "minecraft:iron_door[facing=north,half=upper]",
                          name="door").at(20, 63, 20)
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save, lambda: b.machine(door, proof="static"),
            "machine 'door' would leave")
        self.assertEqual([fault.kind for fault in refused.faults],
                         ["sealed door"])


class WaterTests(WriterCase):
    """Check 11: water the plan would let out, the water check's own
    refusal."""

    def test_water_beside_a_dust_cell_is_refused(self):
        directory, save, b = self.session()
        save.set_block(5, 64, 6, "minecraft:water")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static"),
            "machine 'lamp switch' would let water out: (4, 64, 6): the water "
            "at (5, 64, 6) spreads into the minecraft:redstone_wire")
        self.assertEqual([(type(leak), leak.cell) for leak in refused.faults],
                         [(Leak, (4, 64, 6))])

    def test_the_volume_kept_for_a_flow_is_excused_as_spill_is(self):
        """A found water source in a stone trough, a lever on its wall and
        the trough's other cell kept for its flow: the water runs there,
        which check 11 excuses -- and so do the signal check, the read
        back after the write and finish(), each with the same cells: the
        machine written, nothing found, and its record keeping the flow
        cell for finish() to excuse."""
        made = Schematic.new(4, 2, 3, machine_scene.NEWEST,
                             fill="minecraft:air")
        for x in range(4):
            for z in range(3):
                made.set_block(x, 0, z, BlockState(STONE))
            made.set_block(x, 1, 0, BlockState(STONE))
            made.set_block(x, 1, 2, BlockState(STONE))
        made.set_block(0, 1, 1, BlockState(STONE))
        made.set_block(3, 1, 1, BlockState(STONE))
        made.set_block(1, 1, 1, BlockState("minecraft:water"))
        found = Circuit.from_schematic(made, intent=False, name="trough")
        water, = [cell for cell, state in found.blocks.items()
                  if state.name == "minecraft:water"]
        flow = (water[0] + 1, water[1], water[2])
        trough = Circuit(
            list(found.parts)
            + [Part.lever((water[0] - 1, water[1] + 1, water[2]), on="down")],
            name="trough", volume={flow: "flow"})
        self.verdicts.update(switch_verdicts(trough,
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        placed = trough.at(20, 63, 20)
        result = b.machine(placed, dig=True)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(b._machines[0].spill,
                         frozenset({placed.world_cell(flow)}))
        report = b.finish()
        self.assertEqual((report.machines, report.machines_checked),
                         ([], 1))


class SignalTests(WriterCase):
    """Check 12: the surroundings rule and each of its clauses beside a
    twin it lets through, rest, the declared nets and what is not judged
    -- every refusal byte for byte."""

    def write(self, setup, placed=None, **arguments):
        """A session set up by ``setup(save)``, then the machine written --
        the switch at AT unless told, with its doorstep and proof="static"
        unless told. Returns ``(directory, save, b, call)``."""
        directory, save, b = self.session()
        setup(save)
        placed = SWITCH.at(*AT) if placed is None else placed
        if placed.world_ports() and "doorstep" not in arguments:
            arguments["doorstep"] = placed.world_cell((0, -1, -3))
        arguments.setdefault("proof", "static")
        return directory, save, b, lambda: b.machine(placed, **arguments)

    def refused(self, setup, *pieces, placed=None, **arguments):
        directory, save, b, call = self.write(setup, placed, **arguments)
        return self.assertRefused(b, directory, save, call, *pieces)

    def written(self, setup, placed=None, **arguments):
        directory, save, b, call = self.write(setup, placed, **arguments)
        result = call()
        self.assertIsInstance(result, MachineResult)
        return result

    def test_a_source_or_reader_two_blocks_off_is_refused_and_three_not(self):
        refused = self.refused(
            lambda save: save.set_block(6, 64, 6, LAMP),
            "machine 'lamp switch' would stand where a thing beside it is "
            "not its own to change, first: minecraft:redstone_lamp[lit=false] "
            "at (6, 64, 6), a signal source or reader the machine does not "
            "own, 2 blocks from its dust at (4, 64, 6); what goes between a "
            "machine and the world is not judged yet")
        self.assertEqual(len(refused.faults), 1)
        self.written(lambda save: save.set_block(7, 64, 6, LAMP))
        self.refused(
            lambda save: save.set_block(3, 64, 4, "minecraft:lever[face=floor]"),
            "minecraft:lever[face=floor,facing=north,powered=false] at "
            "(3, 64, 4), a signal source or reader the machine does not own, "
            "1 block from its lever at (4, 64, 4)")

    def test_a_chunk_within_two_blocks_not_there_is_refused(self):
        """Two blocks from chunks (3, 0) and (3, 1), never generated, and
        within the lever's hearing of (3, -1): each named once."""
        edge = SWITCH.at(36, 63, 4)
        refused = self.refused(
            lambda save: None,
            "chunk (3, -1) is not generated: what stands there, within reach "
            "of the machine, is not known", placed=edge)
        self.assertEqual(refused.faults, [
            f"chunk (3, {z}) is not generated: what stands there, within "
            f"reach of the machine, is not known" for z in (-1, 0, 1)])

    def test_every_fault_of_the_check_is_in_one_refusal(self):
        """A world lever two blocks from a lit lamp nothing powers, beside a
        dropper of the machine's: the surroundings rule's fault, the rest
        fault and what is not judged below run, in one refusal, the
        surroundings first -- whoever moves the lever learns of the lamp
        from the same refusal."""
        lit = Circuit([Part.block((a, -1, 0), STONE, casing=True)
                       for a in range(2)]
                      + [Part.lamp((0, 0, 0), lit=True),
                         Part.dropper((1, 0, 0), firing="down")],
                      name="lit lamp", ports=[Port("power", (1, 0, 0),
                                                   "south", "power_in")])
        lever = "minecraft:lever[face=floor,facing=north,powered=false]"
        refused = self.refused(
            lambda save: save.set_block(23, 64, 20, lever),
            placed=lit.at(20, 63, 20))
        beside = (f"{lever} at (23, 64, 20), a signal source or reader the "
                  f"machine does not own, 2 blocks from its dropper at "
                  f"(21, 64, 20)")
        unjudged = ("not judged, and the game has not run this layout: "
                    "declared nets: none, so what reaches what is not judged")
        self.assertEqual(len(refused.faults), 3)
        self.assertEqual(refused.faults[0], beside)
        self.assertIsInstance(refused.faults[1], RestFault)
        self.assertEqual(refused.faults[2], unjudged)
        self.assertEqual(str(refused), (
            f"machine 'lit lamp' would stand where a thing beside it is not "
            f"its own to change, first: {beside}; what goes between a machine "
            f"and the world is not judged yet, so a machine is written two "
            f"blocks clear of any signal source or reader it does not own, "
            f"and clear of what its play would power past a conductor, set "
            f"off, melt, wake or drop -- move it, or move them. It would not "
            f"be wired as its rule says either -- 2 faults, first: "
            f"{refused.faults[1]}. Nothing was written"))

    def test_a_lit_lamp_nothing_powers_is_a_rest_fault(self):
        """A lamp declared lit that nothing powers is the one fault: with
        nothing in it to drive a net, a circuit is not held to declaring
        one."""
        lit = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                       Part.lamp((0, 0, 0), lit=True)], name="lit lamp")
        refused = self.refused(
            lambda save: None,
            "machine 'lit lamp' would not be wired as its rule says -- (20, "
            "64, 20) minecraft:redstone_lamp[lit=true]: would go dark",
            placed=lit.at(20, 63, 20))
        self.assertEqual(len(refused.faults), 1)
        self.assertIsInstance(refused.faults[0], RestFault)

    def test_what_is_not_judged_is_refused_until_the_game_has_run_it(self):
        placed = button_line().at(20, 63, 30)
        refused = self.refused(lambda save: None,
                               "machine 'button' would not be wired as its "
                               "rule says -- 3 faults, first: not judged, and "
                               "the game has not run this layout: (20, 64, "
                               "30) minecraft:stone_button", placed=placed)
        self.assertTrue(all(fault.startswith("not judged, and the game has "
                                             "not run this layout: ")
                            for fault in refused.faults))
        self.verdicts.update(switch_verdicts(button_line(),
                                             frames=(("south", False),)))
        result = self.written(lambda save: None, placed, proof="model")
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(len(result.unjudged), 4)
        self.assertEqual(result.unjudged[:3], tuple(
            fault.removeprefix("not judged, and the game has not run this "
                               "layout: ") for fault in refused.faults))
        self.assertEqual(result.unjudged[3], _ASPECT)

    def test_an_observer_watching_a_world_cell_is_refused(self):
        watching = found_part(STONE, "minecraft:observer[facing=north]",
                              name="watcher").at(10, 63, 10)
        self.refused(lambda save: None,
                     "the observer at (10, 64, 10) watches (10, 64, 9), a "
                     "cell the machine does not own", placed=watching)

    def test_1_a_piston_a_floor_lever_powers_through_the_world(self):
        """The lever on the world's own floor strongly powers it, and a
        piston two blocks from that floor block -- three from the lever,
        outside the skin -- answers power at the cell above it; on its own
        casing course the lever powers only a block of the machine."""
        bare = Circuit([Part.lever((0, 0, 0), on="down"), Part.dust((0, 0, 1)),
                        Part.lamp((0, 0, 2))], name="bare",
                       nets=[Net("light", ((0, 0, 0),), ((0, 0, 2),))])
        cased = Circuit([Part.block((0, -1, o), STONE, casing=True)
                         for o in range(3)]
                        + [Part.lever((0, 0, 0), on="down"),
                           Part.dust((0, 0, 1)), Part.lamp((0, 0, 2))],
                        name="cased",
                        nets=[Net("light", ((0, 0, 0),), ((0, 0, 2),))])

        def piston(save):
            save.set_block(1, 62, 0, "minecraft:piston[facing=up]")

        self.refused(piston,
                     "minecraft:piston[extended=false,facing=up] at (1, 62, 0) "
                     "answers power at the cell above it, and (0, 63, 0) "
                     "beside the machine's lever at (0, 64, 0) may carry that "
                     "part's strong power there", placed=bare.at(0, 63, 0))
        result = self.written(piston, cased.at(0, 64, 0))
        self.assertEqual(result.written, 6)

    def test_1_a_piston_a_wall_lever_powers_through_its_support(self):
        """A wall lever's support is the conductor it strongly powers: a
        piston two blocks north of it, three from the lever, is refused,
        and one three from it is not."""
        wall = Circuit([Part.block((0, -1, o), STONE, casing=True)
                        for o in range(3)]
                       + [Part.lever((0, 0, 0), on="north"),
                          Part.dust((0, 0, 1)), Part.lamp((0, 0, 2))],
                       name="wall lever",
                       nets=[Net("light", ((0, 0, 0),), ((0, 0, 2),))])

        def piston(at):
            def setup(save):
                save.set_block(10, 64, 9, STONE)
                save.set_block(*at, "minecraft:piston[facing=up]")
            return setup

        refused = self.refused(
            piston((10, 64, 7)),
            "machine 'wall lever' would stand where a thing beside it is not "
            "its own to change, first: minecraft:piston[extended=false,"
            "facing=up] at (10, 64, 7) answers power at the cell above it, "
            "and (10, 64, 9) beside the machine's lever at (10, 64, 10) may "
            "carry that part's strong power there; what goes between",
            placed=wall.at(10, 63, 10))
        self.assertEqual(len(refused.faults), 1)
        self.written(piston((10, 64, 6)), wall.at(10, 63, 10))

    def test_1_a_piston_a_floor_button_powers_through_the_world(self):
        """A button pressed on the world's own floor strongly powers that
        floor block: a piston two blocks from it, three from the button
        and its dust's floor, is refused, and one three from it is not --
        under a verdict, since no rest rule judges a button."""
        bare = Circuit(
            [Part.button((0, 0, 0), on="down",
                         block="minecraft:stone_button"),
             Part.dust((1, 0, 0)), Part.lamp((2, 0, 0))],
            name="bare button", nets=[Net("light", ((0, 0, 0),),
                                          ((2, 0, 0),))])
        self.verdicts.update(switch_verdicts(bare,
                                             frames=(("south", False),)))

        def piston(x):
            return lambda save: save.set_block(x, 63, 30,
                                               "minecraft:piston[facing=up]")

        refused = self.refused(
            piston(18),
            "first: minecraft:piston[extended=false,facing=up] at "
            "(18, 63, 30) answers power at the cell above it, and "
            "(20, 63, 30) beside the machine's stone button at (20, 64, 30) "
            "may carry that part's strong power there; what goes between",
            placed=bare.at(20, 63, 30), proof="model")
        self.assertEqual(len(refused.faults), 1)
        result = self.written(piston(17), bare.at(20, 63, 30), proof="model")
        self.assertEqual(result.proof.level, "run")

    def test_2_ice_and_snow_its_lamp_would_melt(self):
        """The lamp lit gives 15: an ice lid three blocks off over a cave
        would melt, one five off would not, and a snow layer three off
        would."""
        def ice(cell):
            def setup(save):
                save.set_block(*cell, "minecraft:ice")
                save.set_block(cell[0], cell[1] - 1, cell[2], "minecraft:air")
            return setup

        self.refused(ice((14, 63, 17)),
                     "minecraft:ice at (14, 63, 17) melts once the redstone "
                     "lamp at (14, 64, 15) is lit: block light 12 there, 3 "
                     "blocks off")
        self.written(ice((14, 63, 19)))
        self.refused(lambda save: save.set_block(14, 64, 18, "minecraft:snow"),
                     "minecraft:snow[layers=1] at (14, 64, 18) melts once the "
                     "redstone lamp at (14, 64, 15) is lit")
        # Frosted ice at its last age melts six blocks off.
        self.refused(lambda save: save.set_block(
            14, 63, 20, "minecraft:frosted_ice[age=3]"),
            "minecraft:frosted_ice[age=3] at (14, 63, 20) melts once the "
            "redstone lamp at (14, 64, 15) is lit: block light 9 there, 6 "
            "blocks off")

    def test_3_water_and_sand_play_would_set_off(self):
        """A water source a script left two blocks from the dust, walled
        over a one-deep hole, runs at the first update play sends unless
        spill= names the hole; sand beside the lever over a hole falls at
        its first shape update."""
        def pool(save):
            for cell in ((5, 64, 7), (7, 64, 7), (6, 64, 6), (6, 64, 8)):
                save.set_block(*cell, STONE)
            save.set_block(6, 63, 7, "minecraft:air")
            save.set_block(6, 64, 7, "minecraft:water")

        self.refused(pool, "an update from (4, 64, 7) in play reaches the "
                           "water at (6, 64, 7), which then falls into "
                           "(6, 63, 7)")
        self.written(pool, spill=[(6, 63, 7)])

        def sand(save):
            save.set_block(3, 64, 4, "minecraft:sand")
            save.set_block(3, 63, 4, "minecraft:air")

        self.refused(sand, "a shape update from (4, 64, 4) in play reaches "
                           "(3, 64, 4): minecraft:sand")

        def deep(save):
            # Three blocks from the dust, two from the casing, which never
            # changes in play.
            save.set_block(5, 62, 7, "minecraft:water")
            save.set_block(5, 61, 7, "minecraft:air")

        self.written(deep)

    def test_3_lava_and_a_cactus_play_would_set_off(self):
        """Lava a script left two blocks from the dust runs into the air
        beside it, and a cactus beside the lever goes by a rule no table
        here models: both refused, each by a sentence of its own; the same
        lava walled in, and a candle on the floor, are left alone."""
        def lava(*walls):
            def setup(save):
                for cell in walls:
                    save.set_block(*cell, STONE)
                save.set_block(6, 64, 7, "minecraft:lava")
            return setup

        refused = self.refused(
            lava(), "an update from (4, 64, 7) in play reaches the lava at "
                    "(6, 64, 7), which then spreads into (6, 64, 6)")
        self.assertEqual(refused.faults, [
            f"an update from (4, 64, 7) in play reaches the lava at "
            f"(6, 64, 7), which then spreads into {cell}"
            for cell in ((6, 64, 6), (6, 64, 8), (5, 64, 7), (7, 64, 7))])
        self.written(lava((6, 64, 6), (6, 64, 8), (5, 64, 7), (7, 64, 7)))

        self.refused(lambda save: save.set_block(3, 64, 4, "minecraft:cactus"),
                     "a shape update from (4, 64, 4) in play reaches "
                     "(3, 64, 4): minecraft:cactus[age=0] -- whether the game "
                     "keeps it there is not modeled")
        self.written(lambda save: save.set_block(3, 64, 4, "minecraft:candle"))

    def test_4_a_sculk_sensor_that_hears_the_lever_is_refused(self):
        """A sculk sensor eight blocks north of the lever hears it thrown,
        and answers with a signal of its own; one nine off does not."""
        sensor = ("minecraft:sculk_sensor[power=0,sculk_sensor_phase=inactive,"
                  "waterlogged=false]")
        self.refused(lambda save: save.set_block(4, 64, -4, sensor),
                     f"first: {sensor} at (4, 64, -4) hears the lever at "
                     f"(4, 64, 4) when it is used, and answers what it hears "
                     f"within 8 blocks with a signal of its own; what goes "
                     f"between a machine")
        self.written(lambda save: save.set_block(4, 64, -5, sensor))


class WalkTests(WriterCase):
    """Check 14: the walk from the doorstep to where a player stands to
    work each control, and back, with the plan laid."""

    def test_a_wall_between_the_doorstep_and_the_lever_is_refused(self):
        directory, save, b = self.session()
        for x in range(2, 17):
            for y in (64, 65, 66):
                save.set_block(x, y, 2, STONE)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static"),
            "nobody can get from the doorstep (4, 63, 1) to (4, 63, 3), where "
            "a player stands to work port 'switch'")
        self.assertEqual(len(refused.faults), 1)

    def test_a_lever_you_reach_and_cannot_leave_is_refused(self):
        """A doorstep on a pillar two blocks over the floor: off it, the
        stand is a drop away, and no way back up."""
        directory, save, b = self.session()
        save.set_block(4, 64, 1, STONE)
        save.set_block(4, 65, 1, STONE)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=(4, 65, 1),
                              proof="static"),
            "(4, 63, 3), where a player stands to work port 'switch', is "
            "one-way: you get there and not back")

    def test_a_doorstep_the_machine_covers_or_nothing_holds_is_refused(self):
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(4, 64, 4), doorstep=(4, 63, 4),
                              proof="static"),
            "the doorstep (4, 63, 4) would be covered by the machine")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=(4, 70, 1),
                              proof="static"),
            "there is nothing to stand on at (4, 70, 1)", kind=NBTError)

    def test_walk_false_walks_nothing_and_says_so(self):
        directory, save, b = self.session()
        for x in range(2, 17):
            save.set_block(x, 64, 2, STONE)
            save.set_block(x, 65, 2, STONE)
        result = b.machine(SWITCH.at(*AT), walk=False, proof="static")
        self.assertIsNone(result.reach)
        self.assertEqual(result.unjudged,
                         ("the walk to its controls: walk=False", _ASPECT))

    #: A hand port on the lamp line's lamp that nobody walks to.
    TOP = Port("top", (4, 0, 0), "up", HAND, walked=False)

    #: What the result says of it with the line at (4, 63, 4).
    NO_STAND = ("the walk to port 'top' at (8, 64, 4): its rule gives it no "
                "stand")

    def unwalked_line(self, *, pull: bool = True):
        """The lamp line at (4, 63, 4) with the port ``top`` beside its
        lever's, or in its place where ``pull`` is false."""
        made = lamp_line()
        ports = ([*made.ports.values(), self.TOP] if pull else [self.TOP])
        return Circuit(list(made.parts), name="lamp line", ports=ports,
                       nets=list(made.nets)).at(4, 63, 4)

    def test_a_port_nobody_walks_to_is_left_out_and_named(self):
        """The walk reaches the lever's stand and leaves the lamp's port,
        which has no stand, out of its points and its box; the result names
        it, at static as at any proof."""
        directory, save, b = self.session()
        placed = self.unwalked_line()
        self.assertEqual(placed.world_ports()["top"].cell, (8, 64, 4))
        with mock.patch("heaton_voxel.craft.build.machines.mixin.reachable",
                        wraps=reachable) as walk:
            result = b.machine(placed, doorstep=DOOR, proof="static",
                               dig=True)
        (space, start, low, high), _ = walk.call_args
        self.assertEqual(start, DOOR)
        self.assertEqual((low, high), ((2, 62, -1), (10, 67, 6)))
        self.assertIsInstance(result.reach, ReachMap)
        self.assertIn((4, 63, 3), result.reach.reached)
        self.assertIn(self.NO_STAND, result.unjudged)
        self.assertNotIn("the walk to its controls: walk=False",
                         result.unjudged)

    def test_no_doorstep_is_asked_where_no_port_is_walked_to(self):
        directory, save, b = self.session()
        result = b.machine(self.unwalked_line(pull=False), proof="static",
                           dig=True)
        self.assertIsNone(result.reach)
        self.assertIn(self.NO_STAND, result.unjudged)

    def test_a_doorstep_is_asked_for_by_the_walked_port_alone(self):
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.unwalked_line(), proof="static",
                              dig=True),
            "has a control a player uses by hand (port 'pull', stood at "
            "(4, 63, 3)): name the doorstep=", kind=NBTError)


class WriteTests(WriterCase):
    """Check 15: one paste a chunk, at that chunk's DataVersion, tight to
    what it writes, which journals exactly what it wrote and takes a stale
    block entity with the block it belonged to."""

    def test_one_paste_a_chunk_at_its_own_version_tight_to_its_cells(self):
        directory, save, b = self.session(older=((1, 0),))
        placed = SWITCH.at(10, 63, 4)
        with mock.patch.object(b, "_commit", wraps=b._commit) as commit:
            result = b.machine(placed, doorstep=(10, 63, 1), proof="static")
        (ops,), _ = commit.call_args
        self.assertEqual([op[0] for op in ops], ["paste", "paste"])
        pastes = [op[1] for op in ops]
        self.assertEqual([paste.schematic.data_version for paste in pastes],
                         [5141, 5023])
        self.assertEqual([paste.box for paste in pastes],
                         [(10, 64, 4, 15, 64, 15), (16, 64, 15, 20, 64, 15)])
        self.assertEqual(len(result.pasted), 2)
        self.assertTrue(all(isinstance(pasted, SchemImportResult)
                            for pasted in result.pasted))
        self.assertEqual(sum(pasted.blocks_pasted for pasted in result.pasted),
                         22)

    def test_it_writes_its_cells_alone_and_journals_them(self):
        directory, save, b = self.session()
        save.set_block(6, 64, 8, GOLD)
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        self.assertEqual(save.get_block(6, 64, 8).name, GOLD)
        line = sorted(cell for cell in placed.world_cells() if cell[1] == 64)
        self.assertEqual(sorted(b.journal.written()), line)
        self.assertEqual(b.blocks_set, 22)
        for cell, state in placed.world_cells().items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)

    def test_a_chest_taken_with_overwrite_loses_its_block_entity(self):
        directory, save, b = self.session()
        save.set_block(4, 64, 9, "minecraft:chest[facing=north,type=single,"
                                 "waterlogged=false]")
        save.dimension().chunk(0, 0).data["block_entities"] = TagList(
            [TagCompound({"id": TagString("minecraft:chest"),
                          "x": TagInt(4), "y": TagInt(64), "z": TagInt(9),
                          "Items": TagList(element_type=TAG_COMPOUND)})],
            element_type=TAG_COMPOUND)
        b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                  overwrite=True)
        self.assertEqual(save.get_block(4, 64, 9).name,
                         "minecraft:redstone_wire")
        tiles = save.dimension().chunk(0, 0).data.get("block_entities") or []
        self.assertEqual([tile for tile in tiles
                          if (int(tile["x"]), int(tile["y"]), int(tile["z"]))
                          == (4, 64, 9)], [])

    def test_pastes_that_do_not_hold_the_plan_are_a_bug_before_any_write(self):
        """The plan is held twice, as cells and as pastes, and a paste that
        holds what the plan does not write is the writer's own bug: an
        NBTError, and nothing written."""
        directory, save, b = self.session()
        made = b._paste_of

        def astray(schematic, corner, **arguments):
            schematic.set_block(0, 0, 0, GOLD)
            return made(schematic, corner, **arguments)

        with mock.patch.object(b, "_paste_of", side_effect=astray):
            self.assertRefused(
                b, directory, save,
                lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR,
                                  proof="static"),
                "machine 'lamp switch': its pastes write 22 cells and its "
                "plan 22, first at (4, 64, 4), where they hold minecraft:"
                "gold_block and the plan minecraft:lever[face=floor,"
                "facing=north,powered=false] -- a bug here; nothing was "
                "written", kind=NBTError)

    def test_two_sessions_write_the_same_bytes(self):
        found = []
        for _ in range(2):
            directory, save, b = self.session()
            b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static")
            save.save()
            found.append(regions(directory))
        self.assertEqual(sorted(found[0]), sorted(found[1]))
        for name in found[0]:
            self.assertTrue(found[0][name] == found[1][name], name)

    def test_a_protected_zone_on_a_machine_cell_refuses_through_the_guard(self):
        directory, _ = self.scene()
        site = Worksite.open(directory, (0, 0), (30, 30), name="guarded")
        site.protect((4, 64, 9), (4, 64, 9), name="a dust cell")
        b = site.builder()
        self.assertRefused(
            b, directory, site.save,
            lambda: b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static"),
            "machine 'lamp switch' is refused by worksite 'guarded': "
            "(4, 64, 9) is inside protected zone 'a dust cell'")


class VerifyTests(WriterCase):
    """``Circuit.verify`` after the writer: nothing to say in every frame,
    and each cell that is no longer as planned named."""

    def test_nothing_to_say_after_the_write_in_every_frame(self):
        self.verdicts.update(switch_verdicts())
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                directory, save, b = self.session()
                placed = SWITCH.turned(Frame((20, 63, 20), facing,
                                             mirrored=mirrored))
                self.assertIsNotNone(site_class(placed.corner(), tuple(
                    high - low + 1 for low, high
                    in zip(*placed.box(volume=False)))))
                result = b.machine(placed,
                                   doorstep=placed.world_cell((0, -1, -3)))
                self.assertEqual(result.proof.level, "run")
                self.assertEqual(placed.verify(save), [])
                self.assertEqual(placed.verify(save, at_rest=True,
                                               signals=True), [])

    def test_one_cell_moved_is_named(self):
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        save.set_block(9, 64, 15, "minecraft:repeater[facing=east]")
        self.assertEqual(placed.verify(save), [
            "(9, 64, 15): holds minecraft:repeater[delay=1,facing=east,"
            "locked=false,powered=false], where the rule has minecraft:"
            "repeater[delay=1,facing=west,locked=false,powered=false]"])

    def test_a_lit_lamp_stands_in_play_and_not_at_rest(self):
        self.played.update({LAMP: frozenset({"lit"})})
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        save.set_block(14, 64, 15, "minecraft:redstone_lamp[lit=true]")
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "(14, 64, 15): holds minecraft:redstone_lamp[lit=true], where "
            "the rule has minecraft:redstone_lamp[lit=false]"])

    def test_with_signals_a_gap_in_the_line_leaves_the_lamp_unreached(self):
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        save.set_block(4, 64, 9, "minecraft:air")
        complaints = placed.verify(save, signals=True)
        self.assertEqual(complaints[0], "(4, 64, 9): holds minecraft:air, "
                                        "where the rule has minecraft:"
                                        "redstone_wire[east=none,north=side,"
                                        "power=0,south=side,west=none]")
        self.assertTrue(any(complaint.startswith(
            "net switch: (14, 64, 15): unreached: ")
            for complaint in complaints), complaints)

    def test_a_piston_the_writer_refuses_and_verify_passes_at_rest(self):
        """A piston at rest declaring no stroke is compared cell by cell,
        as every block is, and stands as its rule laid it: no complaint
        that motion is not judged. ``verify(motion=True)`` says what the
        motion check finds instead: its arm would enter a cell the
        circuit does not claim, and what it moves is not judged. The
        writer refuses it at check 13 for that same cell, in the same
        words, and writes nothing."""
        pusher = found_part(STONE, "minecraft:piston[facing=up]",
                            name="pusher").at(30, 63, 30)
        directory, save, b = self.session()
        self.assertRefused(b, directory, save,
                           lambda: b.machine(pusher, proof="static"),
                           "machine 'pusher' cannot be written: its pistons "
                           "would not move as its rule says -- 2 faults, "
                           "first: the piston at (30, 64, 30) pushes into "
                           "(30, 65, 30), which the rule does not claim. "
                           "Nothing was written")
        lay(save, pusher)
        self.assertEqual(pusher.verify(save), [])
        self.assertEqual(pusher.verify(save, at_rest=True), [])
        self.assertEqual(pusher.verify(save, motion=True), [
            "the piston at (30, 64, 30) pushes into (30, 65, 30), which the "
            "rule does not claim",
            "not judged: the piston at (30, 64, 30) declares no stroke: "
            "pushed up it would move 0 blocks, and whether it should is not "
            "judged"])


class FinishTests(WriterCase):
    """``finish()`` checks every machine the session wrote again, and lists
    what it finds; it changes no machine cell."""

    def test_finish_changes_no_machine_cell_and_finds_nothing(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR)
        cells = sorted(placed.world_cells())
        before = [save.get_block(*cell) for cell in cells]
        report = b.finish()
        self.assertEqual([save.get_block(*cell) for cell in cells], before)
        self.assertEqual((report.machines, report.machines_checked,
                          report.machines_unjudged), ([], 1, []))
        self.assertTrue(repr(report).endswith(
            " poi_dropped=0 1 machines checked again: 0 faults, 0 not "
            "judged>"), repr(report))

    def test_nothing_is_said_of_machines_where_none_was_written(self):
        directory, save, b = self.session()
        b.set(4, 64, 4, GOLD)
        report = b.finish()
        self.assertEqual((report.machines, report.machines_checked,
                          report.machines_unjudged), ([], 0, []))
        self.assertNotIn("machines", repr(report))

    def test_a_later_write_over_it_or_beside_it_is_listed(self):
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        b.set(4, 64, 9, GOLD)
        b.set(6, 64, 6, LAMP)
        with self.assertRaises(Refused) as caught:
            b.finish(strict=True)
        report = b.finish()
        self.assertEqual(caught.exception.faults, report.machines)
        self.assertTrue(str(caught.exception).startswith(
            f"{len(report.machines)} machine faults, first: machine 'lamp "
            f"switch': (4, 64, 9) holds minecraft:gold_block, where the "
            f"machine has minecraft:redstone_wire"))
        self.assertIn("machine 'lamp switch': minecraft:redstone_lamp"
                      "[lit=false] at (6, 64, 6), a signal source or reader "
                      "the machine does not own, 2 blocks from its dust at "
                      "(4, 64, 6)", report.machines)
        self.assertIn(f" 1 machines checked again: {len(report.machines)} "
                      f"faults, 0 not judged>", repr(report))

    def test_a_run_machines_unjudged_entries_are_named_never_dropped(self):
        self.verdicts.update(switch_verdicts(button_line(),
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        result = b.machine(button_line().at(20, 63, 30))
        self.assertEqual(result.proof.level, "run")
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_unjudged, [
            f"machine 'button': not judged: {entry}"
            for entry in result.unjudged[:3]])
        self.assertIn(" 1 machines checked again: 0 faults, 3 not judged>",
                      repr(report))
        # Below run, the same entries are faults.
        b._machines[0] = b._machines[0]._replace(
            proof=result.proof._replace(level="static"))
        report = b.finish()
        self.assertEqual(report.machines_unjudged, [])
        self.assertEqual(len(report.machines), 3)

    def test_a_machine_that_stood_already_is_finished_with_empty_passes(self):
        self.played.update(LINE_PLAY)
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        for cell, state in running(placed).items():
            save.set_block(*cell, state)
        b.machine(placed, doorstep=DOOR, proof="static")
        self.assertEqual(b.blocks_set, 0)
        report = b.finish()
        self.assertIsNone(report.connections)
        self.assertEqual(repr(report.heightmaps), repr(HeightmapResult()))
        self.assertEqual(repr(report.lighting), repr(LightResetResult()))
        self.assertEqual((report.poi_records, report.unsupported), (0, []))
        self.assertEqual((report.machines, report.machines_checked),
                         ([], 1))
        with self.assertRaises(NBTError) as caught:
            Builder(save).finish()
        self.assertIn("nothing was built", str(caught.exception))

    def test_with_nothing_written_its_faults_still_refuse_under_strict(self):
        """The running switch laid by hand, so the writer writes nothing,
        and its lamp then taken out past the journal: finish() with
        nothing to settle still checks it, and strict=True refuses."""
        self.played.update(LINE_PLAY)
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        for cell, state in running(placed).items():
            save.set_block(*cell, state)
        b.machine(placed, doorstep=DOOR, proof="static")
        self.assertEqual(b.blocks_set, 0)
        save.set_block(14, 64, 15, GOLD)
        with self.assertRaises(Refused) as caught:
            b.finish(strict=True)
        self.assertIn("machine 'lamp switch': (14, 64, 15) holds "
                      "minecraft:gold_block, where the machine has "
                      "minecraft:redstone_lamp[lit=false]", str(caught.exception))
        self.assertEqual(caught.exception.faults, b.finish().machines)

    def test_with_nothing_written_a_run_machine_names_what_is_unjudged(self):
        """A button line laid by hand, under a run verdict: the writer
        writes nothing, and finish() names the three entries its signal
        check did not judge."""
        self.verdicts.update(switch_verdicts(button_line(),
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        placed = button_line().at(20, 63, 30)
        lay(save, placed)
        result = b.machine(placed)
        self.assertEqual((result.written, b.blocks_set), (0, 0))
        report = b.finish()
        self.assertIsNone(report.connections)
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_unjudged, [
            f"machine 'button': not judged: {entry}"
            for entry in result.unjudged[:3]])

    def test_the_space_it_keeps_clear_is_checked_again(self):
        """A block a later write sets in the cell the line keeps clear is
        listed."""
        directory, save, b = self.session()
        b.machine(lamp_line(volume=KEPT_CLEAR).at(4, 63, 4),
                  doorstep=(4, 63, 1), proof="static", dig=True)
        self.assertEqual(b.finish().machines, [])
        b.set(6, 66, 4, GOLD)
        self.assertEqual(b.finish().machines, [
            "machine 'lamp line': (6, 66, 4) holds minecraft:gold_block, in "
            "the space the machine keeps clear"])


class AfterWriteTests(WriterCase):
    """Step 16 refuses nothing: what it finds after the write is a bug of
    the writer's, raised with the claim and the record kept, so finish()
    lists it and finish(strict=True) refuses."""

    def test_a_fault_after_the_write_is_a_bug_and_finish_lists_it(self):
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        fault = "(4, 64, 9) holds what nothing planned"
        with mock.patch.object(MachineMixin, "_machine_faults",
                               return_value=([fault], [], [])):
            with self.assertRaises(NBTError) as caught:
                b.machine(placed, doorstep=DOOR, proof="static",
                          name="buggy")
            self.assertNotIsInstance(caught.exception, Refused)
            self.assertIn("machine 'buggy' was written but does not stand as "
                          "planned -- (4, 64, 9) holds what nothing planned. "
                          "The plan and the world disagree, which is a bug "
                          "here: do not save", str(caught.exception))
            self.assertEqual(b.blocks_set, 22)
            self.assertEqual(b._machined, dict.fromkeys(placed.claim(),
                                                        "buggy"))
            self.assertEqual([record.name for record in b._machines],
                             ["buggy"])
            self.assertEqual(b._reserved, {})
            report = b.finish()
            self.assertEqual(report.machines, [f"machine 'buggy': {fault}"])
            with self.assertRaises(Refused) as strict:
                b.finish(strict=True)
            self.assertTrue(str(strict.exception).startswith(
                f"a machine fault: machine 'buggy': {fault}. The build is in "
                f"memory and unsaved"))

    def test_one_write_asks_the_signal_check_once_and_finish_again(self):
        """The read-back takes check 12's signal check, made over the
        world with the plan laid, which is the world as written; finish()
        asks the world again."""
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        mixin = sys.modules[MachineMixin.__module__]
        with mock.patch.object(mixin, "signal_check",
                               wraps=mixin.signal_check) as asked:
            b.machine(placed, doorstep=DOOR, proof="static")
            self.assertEqual(asked.call_count, 1)
            self.assertIsNotNone(asked.call_args.kwargs["overlay"])
            self.assertEqual(b.finish().machines, [])
            self.assertEqual(asked.call_count, 2)
            self.assertNotIn("overlay", asked.call_args.kwargs)

    def test_the_read_back_takes_the_check_given_only_where_all_reads_back(self):
        """Given a check, a read-back that finds everything written as
        planned reports what that check says, and the same as the world
        asked again would; one that finds a written cell otherwise asks the
        world again."""
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        b.machine(placed, doorstep=DOOR, proof="static")
        (record,) = b._machines
        fresh = b._machine_faults(record, exact=True)
        self.assertEqual(fresh, ([], [], []))
        clean = standing.signal_check(placed, save, spill=record.spill)
        self.assertEqual(
            b._machine_faults(record, exact=True, signals=clean), fresh)
        marked = SignalCheck(("a fault only the check given holds",), (),
                             ("surroundings",))
        faults, _, _ = b._machine_faults(record, exact=True, signals=marked)
        self.assertEqual(faults, ["a fault only the check given holds"])
        cell = min(record.written, key=lambda each: (each[1], each[2],
                                                     each[0]))
        save.set_block(*cell, GOLD)
        faults, _, _ = b._machine_faults(record, exact=True, signals=marked)
        self.assertTrue(faults)
        self.assertTrue(faults[0].startswith(f"{cell} holds {GOLD}"),
                        faults[0])
        self.assertNotIn("a fault only the check given holds", faults)


class ResultTests(WriterCase):
    """What the writer returns, and the reservation a name registers."""

    def test_what_the_result_holds(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        placed = SWITCH.at(*AT)
        result = b.machine(placed, doorstep=DOOR)
        self.assertEqual(MachineResult.__slots__[:14], (
            "name", "circuit", "frame", "box", "ports", "claim", "written",
            "already", "cleared", "removed", "proof", "unjudged", "reach",
            "pasted"))
        self.assertEqual(result.name, "lamp switch")
        self.assertIs(result.circuit, placed)
        self.assertEqual(result.frame, Frame(AT))
        self.assertEqual(result.box, ((4, 63, 4), (14, 64, 15)))
        self.assertEqual(result.ports, placed.world_ports())
        self.assertEqual(result.claim, placed.claim())
        self.assertEqual((result.written, result.already, result.cleared,
                          result.removed), (22, 22, 0, {}))
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.unjudged, (_ASPECT,))
        self.assertIsInstance(result.reach, ReachMap)
        self.assertIn((4, 63, 3), result.reach.reached)
        self.assertEqual(len(result.pasted), 1)
        self.assertEqual(repr(result), "<MachineResult 'lamp switch': 22 "
                                       "written, 22 already, 0 cleared; run, "
                                       "26.4.1; 1 not judged>")

    def test_describe_names_the_checks_and_what_was_not_judged(self):
        self.verdicts.update(switch_verdicts())
        directory, save, b = self.session()
        result = b.machine(SWITCH.at(*AT), doorstep=DOOR)
        lines = result.describe().splitlines()
        self.assertEqual(lines[0], "machine 'lamp switch' at (4, 63, 4).."
                                   "(14, 64, 15), facing south: 22 written, "
                                   "22 already standing, 0 cleared")
        self.assertEqual(lines[1], "taken out of its way: nothing")
        self.assertEqual(lines[2], f"proof: {result.proof}")
        self.assertEqual(lines[3], (
            "checks made: arguments, what it holds, proof, world features, "
            "states, chunks and heights, chunk versions, claims, occupancy, "
            "footing, water, surroundings, rest, declared nets, walk, "
            "written as planned"))
        self.assertEqual(lines[4:], [_PLAY,
                                     "not judged by the static checks (1):",
                                     f"  {_ASPECT}"])
        # Only the proof line quotes what the game was asked.
        self.assertEqual(barred_words("\n".join(lines[:2] + lines[3:])), [])

    def test_a_name_reserves_its_columns_against_the_routed_writers(self):
        directory, save, b = self.session()
        b.machine(SWITCH.at(*AT), doorstep=DOOR, proof="static",
                  name="switch")
        self.assertEqual(b._reserved, {"switch": (4, 4, 14, 15)})
        with self.assertRaises(Refused) as caught:
            b.road([(0, 10), (30, 10)], width=3)
        self.assertIn("reservation 'switch'", str(caught.exception))


# --------------------------------------------------------------------------
# The writer over the shipped verdicts and play, nothing patched
# --------------------------------------------------------------------------

#: The fields of a verdict the writer's lookup reads: what the stand-in
#: verdicts the writer's tests patch in must agree with the game on.
LOOKED_UP = ("facing", "mirrored", "outcome", "failed", "classes",
             "positional", "scenarios", "placed", "rule", "family")


class ShippedTests(MachineSceneCase):
    """The writer over the shipped ``proven.py``, nothing patched -- the
    writer's half of the shipped-table tests, whose other half is
    ``tests/test_lamp_switch.py``'s ``ProofTests`` and ``ShippedTests``:
    the twin, which the game failed in every frame, refused as failed
    whatever ``proof=`` says; a switch already standing and running, its
    lever thrown and its lamp lit, left as it stands at ``run``, the play
    the game's traces taught the table naming what running moved; and the
    stand-in verdicts the writer's other tests patch in, what the game
    answered on every field the lookup reads. Shown on a scratch copy: the
    twin's verdict at one frame made a pass, the dust's ``power`` gone from
    the shipped ``PLAYED``, or a verdict's placed digest moved, fails
    these."""

    #: Where the twin stands: room for it every way round.
    SITE = (20, 63, 20)

    def test_the_twin_is_refused_as_failed_whatever_proof_says(self):
        """In each of the eight frames, at each of the five proof levels
        -- ``static``, which says nothing ran, among them -- the twin is
        refused with the game's own failure, its lamp still dark four
        ticks after the lever's pull: the failure the shipped verdict at
        that frame holds, said in the cells its scenario was written in,
        and the one fault. Nothing is written."""
        twin = SWITCH.twin()
        directory, save = self.scene()
        b = Builder(save)
        before = regions(directory)
        drawn = b.rng.getstate()
        for facing, mirrored in FRAMES:
            shipped = verdict_for(twin.layout_digest(), facing, mirrored)
            self.assertIsNotNone(shipped, "the twin's verdict at this frame")
            self.assertEqual(shipped.outcome, "fail")
            self.assertTrue(shipped.failed.startswith(
                f"on_off: lit_after at {LampSwitch.LAMP} asked {{lit: "
                f"true}}, found minecraft:redstone_lamp[lit=false]"),
                shipped.failed)
            placed = twin.turned(Frame(self.SITE, facing, mirrored=mirrored))
            for level in PROOF_LEVELS:
                with self.subTest(facing=facing, mirrored=mirrored,
                                  proof=level):
                    with self.assertRaises(Refused) as caught:
                        b.machine(placed,
                                  doorstep=placed.world_cell((0, -1, -3)),
                                  proof=level)
                    self.assertTrue(str(caught.exception).startswith(
                        f"machine 'lamp switch, repeater reversed' failed in "
                        f"the game: {shipped.failed}. The layout does not do "
                        f"what its rule says"), str(caught.exception))
                    self.assertEqual(caught.exception.faults,
                                     [shipped.failed])
                    self.assertNothingWritten(directory, save, b,
                                              before=before, drawn=drawn)

    def test_a_running_switch_stands_already_under_the_shipped_play(self):
        """A switch standing in the world with its lever thrown and its
        line settled -- by the static model, which
        ``tests/test_lamp_switch.py`` holds cell for cell to the game's own
        snapshot of the line at work -- is left as it stands at its
        default proof, ``run``: every cell already, nothing written, its
        lamp still lit; ``finish()`` checks it again and finds nothing,
        and ``verify`` lets it stand at work."""
        placed = SWITCH.at(*AT)
        lamp = placed.world_cell(LampSwitch.LAMP)
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        directory, save = self.scene()
        for cell, state in running(placed).items():
            save.set_block(*cell, state)
        self.assertEqual(save.get_block(*lamp), lit)
        b = Builder(save)
        result = b.machine(placed, doorstep=DOOR)
        self.assertEqual((result.proof.level, result.proof.game),
                         ("run", "26.4.1"), str(result.proof))
        self.assertEqual((result.written, result.already), (0, 44))
        self.assertEqual(b.blocks_set, 0)
        self.assertEqual(save.get_block(*lamp), lit)
        report = b.finish()
        self.assertEqual((report.machines, report.machines_checked), ([], 1))
        self.assertEqual(placed.verify(save), [])

    def test_the_writers_stand_in_verdicts_are_what_the_game_answered(self):
        """``switch_verdicts()``, the table the writer's other tests patch
        ``proven.VERDICTS`` with, is the shipped table's entry for
        the switch in every frame, on every field the lookup reads. (Their
        play, ``LINE_PLAY``, is held to the shipped ``PLAYED`` by
        ``PlayTableTests``.)"""
        (digest, stand_in), = switch_verdicts().items()
        shipped = proven.VERDICTS.get(digest)
        self.assertIsNotNone(shipped, "the switch's verdicts are shipped")

        def read(found) -> list:
            return [tuple(getattr(entry, name) for name in LOOKED_UP)
                    for entry in found]

        self.assertEqual(read(shipped), read(stand_in))


def detector_line() -> Circuit:
    """A daylight detector, a dust and a lamp on a stone casing course,
    three cells along x: a machine that needs the sky over its detector,
    and a clock by the writer's reading, since it holds one."""
    return Circuit(
        [Part.block((a, -1, 0), STONE, casing=True) for a in range(3)]
        + [Part.detector((0, 0, 0)), Part.dust((1, 0, 0)),
           Part.lamp((2, 0, 0))], name="detector")


def repeater_ring() -> Circuit:
    """Four repeaters in a ring on a two-by-two stone casing, each feeding
    the next: a loop the signal model finds, at rest unpowered."""
    return Circuit(
        [Part.block((a, -1, c), STONE, casing=True) for a in range(2)
         for c in range(2)]
        + [Part.repeater((0, 0, 0), toward="east"),
           Part.repeater((1, 0, 0), toward="south"),
           Part.repeater((1, 0, 1), toward="west"),
           Part.repeater((0, 0, 1), toward="north")], name="ring")


class SkyTests(WriterCase):
    """Check 5's sky clause, ``finish()`` asking it again, what a detector
    leaves not judged, and PLAN.md's chunk-border finding: a clock -- a
    loop the signal model finds, or a daylight detector -- names each
    chunk border the box of its cells crosses. Every circuit here is
    written under verdicts of the test's own, handed to the Builder
    (``Builder(verdicts=)``), since a detector's cell is not judged and so
    a fault below ``run``."""

    #: Where the detector line stands in one chunk, and astride x=16.
    INSIDE = (20, 63, 20)
    ASTRIDE = (15, 63, 20)

    def setUp(self):
        super().setUp()
        self.detector = detector_line()
        self.ring = repeater_ring()
        self.table = {**switch_verdicts(), **switch_verdicts(self.detector),
                      **switch_verdicts(self.ring)}

    def builder(self, save, **arguments):
        return Builder(save, verdicts=self.table, **arguments)

    def test_the_sites_the_tests_stand_on_are_interior(self):
        for circuit, at in ((self.detector, self.INSIDE),
                            (self.detector, self.ASTRIDE),
                            (self.detector, (30, 63, 30)),
                            (self.ring, (15, 63, 15)),
                            (self.ring, (20, 63, 20)),
                            (SWITCH.circuit(), (10, 63, 4))):
            with self.subTest(circuit=circuit.name, at=at):
                low, high = circuit.at(*at).box(volume=False)
                size = tuple(top - bottom + 1
                             for bottom, top in zip(low, high))
                self.assertIsNotNone(site_class(low, size))

    def test_a_detector_needs_the_sky_and_the_ring_is_a_loop(self):
        """The detector line's one need is the sky over its detector; the
        ring holds none, and the model finds it a loop, while the switch
        is no loop."""
        self.assertEqual(self.detector.needs, (("sky", (0, 0, 0)),))
        self.assertEqual(self.ring.needs, ())
        _, save = self.scene()
        for circuit, at, loops in ((self.ring, (15, 63, 15), 1),
                                   (SWITCH.circuit(), (10, 63, 4), 0)):
            placed = circuit.at(*at)
            view = PlanView.over(save, overlay=placed.world_cells())
            with self.subTest(circuit=circuit.name):
                self.assertEqual(len(redstone.settle(
                    view, sorted(placed.world_cells())).loops), loops)

    def test_under_open_sky_it_is_written_at_run(self):
        """Under open sky, at a verdict of the test's own: written at
        ``run``, the sky checked, the detector's cell and what the sky
        gives it named as not judged, no chunk border named in one chunk,
        and finish() finding nothing."""
        directory, save = self.scene()
        b = self.builder(save)
        result = b.machine(self.detector.at(*self.INSIDE))
        self.assertEqual(result.proof.level, "run")
        self.assertIn("checks made: arguments, what it holds, proof, world "
                      "features, states, chunks and heights, the sky, chunk "
                      "versions,", result.describe())
        self.assertEqual(save.get_block(20, 64, 20).name,
                         "minecraft:daylight_detector")
        cell = [entry for entry in result.unjudged
                if entry.startswith("(20, 64, 20) minecraft:daylight_"
                                    "detector")]
        self.assertEqual(len(cell), 1)
        self.assertIn(_SKY_ASPECT, result.unjudged)
        self.assertFalse([entry for entry in result.unjudged
                          if "chunk border" in entry])
        finished = b.finish()
        self.assertEqual(finished.machines, [])
        self.assertEqual(finished.machines_checked, 1)
        # A machine with no detector lists no sky among its checks; the
        # words appear in a detector's aspect too, so read the line.
        _, save = self.scene()
        switch = self.builder(save).machine(SWITCH.at(*AT), doorstep=DOOR)
        checks = [line for line in switch.describe().splitlines()
                  if line.startswith("checks made:")]
        self.assertEqual(len(checks), 1)
        self.assertIn("states, chunks and heights, chunk versions",
                      checks[0])
        self.assertNotIn("the sky", checks[0])

    def test_the_volume_it_clears_is_no_cover(self):
        """The sky is judged with the plan laid, the volume the machine
        keeps clear among it: dirt over the detector in that volume is
        cleared by ``dig=True`` and so no cover, the machine written at
        ``run``; without ``dig`` it is refused by occupancy, never by the
        sky."""
        dug = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                       Part.detector((0, 0, 0))], name="dug",
                      volume={(0, 1, 0): "clear"})
        self.assertEqual(dug.needs, (("sky", (0, 0, 0)),))
        table = switch_verdicts(dug)
        directory, save = self.scene()
        save.set_block(20, 65, 20, BlockState("minecraft:dirt"))
        b = Builder(save, verdicts=table)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(dug.at(*self.INSIDE)),
            "(20, 65, 20) holds minecraft:dirt, in the space the machine "
            "keeps clear (clear)")
        self.assertNotIn("sky", str(refused))
        result = b.machine(dug.at(*self.INSIDE), dig=True)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.cleared, 1)
        self.assertEqual(save.get_block(20, 65, 20).name, "minecraft:air")
        self.assertEqual(b.finish().machines, [])

    def test_at_static_its_cell_is_refused_as_not_judged(self):
        """Without the game's run, the detector's cell is not judged, and
        so a fault: refused naming it, nothing written."""
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.detector.at(*self.INSIDE),
                              proof="static"),
            "would not be wired as its rule says",
            "not judged, and the game has not run this layout: (20, 64, 20) "
            "minecraft:daylight_detector")

    def test_a_block_over_it_is_refused_and_leaves_the_session(self):
        """A block of the world's over the detector, from a session that
        has written a switch already: refused at check 5 naming the cell
        and the block, saying it is stricter than the game, and the save,
        the journal, the claims, the records and the rng as they were."""
        directory, save = self.scene()
        b = self.builder(save)
        b.machine(SWITCH.at(*AT), doorstep=DOOR)
        save.set_block(30, 80, 30, BlockState(STONE))
        refused = self.assertLeftAsItWas(
            b, directory, save,
            lambda: b.machine(self.detector.at(30, 63, 30)),
            "machine 'detector' cannot be written where it stands: the "
            "daylight detector at (30, 64, 30) needs open sky over it, and "
            "minecraft:stone stands over it at (30, 80, 30)",
            "stricter than the game", "Nothing was written")
        self.assertEqual(len(refused.faults), 1)

    def test_glass_at_the_worlds_top_is_refused(self):
        """Glass lets the game's sky light through; here every cell to
        the world's top must be empty, its last one among them."""
        directory, save = self.scene()
        save.set_block(20, 319, 20, BlockState("minecraft:glass"))
        b = self.builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.detector.at(*self.INSIDE)),
            "needs open sky over it, and minecraft:glass stands over it at "
            "(20, 319, 20)", "whose sky light passes glass")

    def test_its_own_block_over_it_is_refused(self):
        """The circuit does not judge its own cover; the writer does, with
        the plan laid: a block of the machine's own over its detector."""
        covered = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                           Part.detector((0, 0, 0)),
                           Part.block((0, 1, 0), STONE)], name="covered")
        self.assertEqual(covered.needs, (("sky", (0, 0, 0)),))
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(covered.at(*self.INSIDE), proof="static"),
            "machine 'covered' cannot be written where it stands: the "
            "daylight detector at (20, 64, 20) needs open sky over it, and "
            "minecraft:stone stands over it at (20, 65, 20)")

    def test_in_the_nether_it_is_refused_as_not_judged(self):
        """The same stone, copied into the nether: a detector there is
        refused as not judged, no dimension type but the overworld's being
        read, and nothing written in either dimension."""
        directory, _ = self.scene()
        nether = os.path.join(directory, "dimensions", "minecraft",
                              "the_nether", "region")
        shutil.copytree(os.path.join(directory, machine_scene.REGION_DIR),
                        nether)
        save = MinecraftSave.load(directory)

        def files():
            found = {}
            for name in sorted(os.listdir(nether)):
                with open(os.path.join(nether, name), "rb") as handle:
                    found[name] = handle.read()
            return found

        before = files()
        b = self.builder(save, dimension="minecraft:the_nether")
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.detector.at(*self.INSIDE)),
            "the daylight detector at (20, 64, 20) needs the sky over it, "
            "and it would stand in minecraft:the_nether, which is not "
            "judged")
        after = files()
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], f"{name} differs")

    def test_in_the_end_it_is_refused_as_not_judged_and_nothing_more(self):
        """The same stone, copied into the end: refused as not judged, as
        any dimension but the overworld is, nothing written. The end's
        dimension type has sky light (``the_end.json``, 26.3, under a fixed
        time and a clock of its own), so the refusal is stricter than the
        game and says so, and never says the end has no sky light or that
        a detector does not tick there."""
        directory, _ = self.scene()
        end = os.path.join(directory, "dimensions", "minecraft", "the_end",
                           "region")
        shutil.copytree(os.path.join(directory, machine_scene.REGION_DIR),
                        end)
        save = MinecraftSave.load(directory)
        b = self.builder(save, dimension="minecraft:the_end")
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.detector.at(*self.INSIDE)),
            "the daylight detector at (20, 64, 20) needs the sky over it, "
            "and it would stand in minecraft:the_end, which is not judged",
            "stricter than the game")
        words = str(refused)
        for claim in ("has no sky", "have not", "no sky light",
                      "ticks only where", "does not tick"):
            self.assertNotIn(claim, words)

    def test_finish_names_a_detector_roofed_over_afterwards(self):
        directory, save = self.scene()
        b = self.builder(save)
        b.machine(self.detector.at(*self.INSIDE))
        b.set(20, 70, 20, STONE)
        finished = b.finish()
        self.assertEqual(finished.machines, [
            "machine 'detector': the daylight detector at (20, 64, 20) needs "
            "open sky over it, and minecraft:stone stands over it at (20, 70, "
            "20): every cell over a detector to the world's top must be "
            "empty -- stricter than the game, whose sky light passes glass "
            "and comes through leaves and water dimmed, which nothing here "
            "follows"])

    def test_a_clock_astride_a_chunk_border_names_each_border(self):
        """The ring astride x=16 and z=16 names both, x first; the detector
        line astride x=16 names it; each inside one chunk names none; and
        the switch, no clock, names none astride x=16."""
        cases = (
            (self.ring, (15, 63, 15), None, [("x", 16), ("z", 16)]),
            (self.ring, (20, 63, 20), None, []),
            (self.detector, self.ASTRIDE, None, [("x", 16)]),
            (self.detector, self.INSIDE, None, []),
            (SWITCH.circuit(), (10, 63, 4), (10, 63, 1), []),
        )
        for circuit, at, doorstep, borders in cases:
            with self.subTest(circuit=circuit.name, at=at):
                _, save = self.scene()
                b = self.builder(save)
                result = b.machine(circuit.at(*at), doorstep=doorstep)
                self.assertEqual(result.proof.level, "run")
                said = [entry for entry in result.unjudged
                        if "chunk border" in entry]
                self.assertEqual(said, [
                    _BORDER_ASPECT.format(axis=axis, at=where)
                    for axis, where in borders])
        self.assertEqual(
            _BORDER_ASPECT.format(axis="x", at=16),
            "it crosses the chunk border x=16: the game's test server "
            "force-loads chunks, so a clock half in a chunk that has "
            "stopped ticking is not run")
        # Each site the cases call astride is: the switch, which names
        # none, crosses x=16 as the detector line does.
        for circuit, at, borders in (
                (SWITCH.circuit(), (10, 63, 4), [("x", 16)]),
                (self.detector, self.ASTRIDE, [("x", 16)]),
                (self.ring, (15, 63, 15), [("x", 16), ("z", 16)])):
            with self.subTest(crosses=circuit.name):
                self.assertEqual(
                    _chunk_borders(circuit.at(*at).world_cells()), borders)
        self.assertEqual(_chunk_borders([(10, 63, 4), (20, 64, 15)]),
                         [("x", 16)])
        self.assertEqual(_chunk_borders([(-1, 0, -17), (0, 0, 15)]),
                         [("x", 0), ("z", -16), ("z", 0)])
        self.assertEqual(_chunk_borders([(16, 0, 16), (31, 0, 31)]), [])


CANE = "minecraft:sugar_cane"


def cane_line(*, grows=True, own=False) -> Circuit:
    """A cane on mud beside a water source walled in stone, a piston at
    the height of the cell over the cane pushing east into it -- its
    sweep -- and the cell over that kept clear, both of which the rule
    lets cane grow into (``grows=False`` says nothing of them, and
    ``own=True`` names cane at the first cane's own cell too): no stroke
    declared, so check 13 names the piston not judged, and only a verdict
    made for the test writes it."""
    return Circuit(
        [Part.block((0, 0, 0), "minecraft:mud"), Part.water((1, 0, 0)),
         Part.block((2, 0, 0), STONE), Part.block((1, 0, 1), STONE),
         Part.block((1, 0, -1), STONE), Part.block((0, 1, 0), CANE),
         Part.piston((-1, 2, 0), pushing="east")],
        name="cane", volume={(0, 2, 0): "sweep", (0, 3, 0): "clear"},
        grows=({(0, 2, 0): (CANE,), (0, 3, 0): (CANE,),
                **({(0, 1, 0): (CANE,)} if own else {})} if grows
               else None))


def stem_line() -> Circuit:
    """A ripe pumpkin stem on farmland, which the game swaps for its
    attached stem once its fruit grows into the sweep beside it, on dirt;
    a piston pushing west into the sweep, declaring no stroke."""
    return Circuit(
        [Part.block((0, 0, 0), "minecraft:farmland[moisture=7]"),
         Part.block((0, 1, 0), "minecraft:pumpkin_stem[age=7]"),
         Part.block((1, 0, 0), "minecraft:dirt"),
         Part.piston((2, 1, 0), pushing="west")],
        name="stem", volume={(1, 1, 0): "sweep"},
        grows={(0, 1, 0): ("minecraft:attached_pumpkin_stem",),
               (1, 1, 0): ("minecraft:pumpkin",)})


class GrowthTests(WriterCase):
    """What a rule lets grow (``Circuit.grows``), in the writer's four
    places: check 9 leaves it before ``dig=`` is asked, check 13 lets the
    rule's own piston pop it, ``verify`` and ``finish()`` read a machine
    found grown as grown and never as broken, and a write over it leaves a
    void where it stands. The growth is the circuit's own as it is handed:
    none of it travels in a schematic, so a circuit read back from one
    says nothing grows."""

    AT = (20, 63, 20)

    def written(self, circuit):
        """``(directory, save, b, placed, result)``: ``circuit`` written at
        :attr:`AT` under a verdict made for it facing south."""
        self.verdicts.update(switch_verdicts(circuit,
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        placed = circuit.at(*self.AT)
        result = b.machine(placed, walk=False)
        self.assertEqual((result.proof.level, result.grown), ("run", 0))
        return directory, save, b, placed, result

    def assertGrownAsRead(self, save, b, placed, grown):
        """``finish()`` lists no fault for the machine and names each cell
        of ``grown`` (``{cell: block}``) in ``machines_not_at_rest``;
        ``verify`` is clean in play and says one ``grown`` line a cell at
        rest; and a second write over it with ``dig=True`` is not refused,
        leaves every cell as it stands and counts each grown."""
        report = b.finish()
        self.assertEqual(report.machines, [])
        name = placed.name
        self.assertEqual(report.machines_not_at_rest, [
            f"machine {name!r}: not at rest: grown: {cell} holds {block}"
            for cell, block in sorted(grown.items())])
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"grown: {cell} holds {block}, which its rule lets grow there"
            for cell, block in sorted(grown.items())])
        again = Builder(save).machine(placed, walk=False, dig=True)
        self.assertEqual((again.written, again.grown, again.removed),
                         (0, len(grown), {}))
        self.assertIn(f"grown, left as they stand: {len(grown)} "
                      f"{'cell' if len(grown) == 1 else 'cells'} holding what "
                      f"its rule lets grow there", again.describe())
        for cell, block in grown.items():
            self.assertEqual(str(save.get_block(*cell)), block)

    def test_a_cane_grown_into_the_sweep_is_the_rules(self):
        directory, save, b, placed, result = self.written(cane_line())
        sweep = placed.world_cell((0, 2, 0))
        save.set_block(*sweep, CANE)
        self.assertGrownAsRead(save, b, placed,
                               {sweep: "minecraft:sugar_cane[age=0]"})

    def test_an_attached_stem_and_its_fruit_are_the_rules(self):
        directory, save, b, placed, result = self.written(stem_line())
        stem = placed.world_cell((0, 1, 0))
        sweep = placed.world_cell((1, 1, 0))
        save.set_block(*stem, "minecraft:attached_pumpkin_stem[facing=east]")
        save.set_block(*sweep, "minecraft:pumpkin")
        self.assertGrownAsRead(save, b, placed, {
            stem: "minecraft:attached_pumpkin_stem[facing=east]",
            sweep: "minecraft:pumpkin"})

    def test_a_grown_cell_is_a_void_in_the_paste(self):
        """The piston gone and a cane grown in its sweep: a second write
        writes the piston alone, the cane standing."""
        directory, save, b, placed, result = self.written(cane_line())
        sweep = placed.world_cell((0, 2, 0))
        piston = placed.world_cell((-1, 2, 0))
        save.set_block(*sweep, CANE)
        save.set_block(*piston, "minecraft:air")
        again = Builder(save).machine(placed, walk=False, dig=True)
        self.assertEqual((again.written, again.grown), (1, 1))
        self.assertEqual(save.get_block(*sweep).name, CANE)
        self.assertEqual(save.get_block(*piston).name, "minecraft:piston")

    def test_the_first_canes_age_is_play_by_the_table(self):
        """The first cane's ``age`` moves as it grows: ``verify`` in play
        reads it as the rule's where the play table says so, which the
        runs teach and this test patches."""
        directory, save, b, placed, result = self.written(cane_line())
        first = placed.world_cell((0, 1, 0))
        save.set_block(*first, "minecraft:sugar_cane[age=5]")
        self.assertEqual(placed.verify(save), [
            f"{first}: holds minecraft:sugar_cane[age=5], where the rule has "
            f"minecraft:sugar_cane[age=0]"])
        self.played[CANE] = frozenset({"age"})
        self.assertEqual(placed.verify(save), [])

    def test_what_grows_nowhere_or_elsewhere_still_faults_check_13(self):
        """A pop is the rule's own work only of what grows where it lets
        it: a cobweb in the sweep, or a cane where the rule names no
        growth -- as in the same layout read back from a schematic, which
        carries none -- is a fault of the motion check."""
        directory, save, b, placed, result = self.written(cane_line())
        sweep = placed.world_cell((0, 2, 0))
        piston = placed.world_cell((-1, 2, 0))
        save.set_block(*sweep, CANE)
        self.assertEqual(motion_check(placed, save).faults, ())
        read = Circuit.from_schematic(cane_line().to_schematic(
                                          machine_scene.NEWEST),
                                      name="cane")
        self.assertEqual(read.layout_digest(), cane_line().layout_digest())
        self.assertEqual((dict(read.grows), read.tiles), ({}, None))
        for circuit, block in ((placed, "minecraft:cobweb"),
                               (cane_line(grows=False).at(*self.AT), CANE),
                               (read.at(*self.AT), CANE)):
            with self.subTest(block=block, grows=dict(circuit.grows)):
                save.set_block(*sweep, block)
                faults = motion_check(circuit, save).faults
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(f"the piston at {piston}", faults[0])
                self.assertIn(f"pop {block}", faults[0])

    def test_a_machine_found_grown_is_read_in_play_cell_by_cell(self):
        """Grown in one cell, the machine is in play in the rest: the
        first cane at ``age`` 5, which the play table says moves in play,
        is the rule's, and ``finish()`` names the growth alone."""
        self.played[CANE] = frozenset({"age"})
        directory, save, b, placed, result = self.written(cane_line())
        sweep = placed.world_cell((0, 2, 0))
        first = placed.world_cell((0, 1, 0))
        save.set_block(*sweep, CANE)
        save.set_block(*first, "minecraft:sugar_cane[age=5]")
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_not_at_rest, [
            f"machine 'cane': not at rest: grown: {sweep} holds "
            f"minecraft:sugar_cane[age=0]"])

    def test_a_part_standing_as_written_is_not_grown(self):
        """Where a rule names a part's own block among what grows in its
        cell, the part standing as written is the part, never a growth:
        finished untouched, nothing is named not at rest."""
        directory, save, b, placed, result = self.written(
            cane_line(own=True))
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_the_record_keeps_the_growth_of_the_circuit_handed(self):
        directory, save, b, placed, result = self.written(cane_line())
        self.assertIs(b._machines[0].placed, placed)
        self.assertEqual(b._machines[0].placed.world_grows(),
                         placed.world_grows())


def button_row(count: int, *, piston=False) -> Circuit:
    """A floor button at the head, ``count`` units of a dust on a stone
    casing course, and a lamp at the tail, its net the button to the lamp:
    tiled, one unit a dust, and, as :func:`button_line`, three entries of
    it not judged, since no rest rule judges a button and no hand here
    presses one. ``piston=True`` adds to the tail a piston past the lamp
    pushing east into a cell kept clear, declaring no stroke, which check
    13 names not judged."""
    end = count + 1
    tail = ((end, -1, 0), (end, 0, 0))
    more: list = []
    volume = None
    if piston:
        more = [Part.piston((end + 1, 0, 0), pushing="east")]
        volume = {(end + 2, 0, 0): "sweep"}
        tail += ((end + 1, 0, 0), (end + 2, 0, 0))
    return Circuit(
        [Part.block((a, -1, 0), STONE, casing=True) for a in range(end + 1)]
        + [Part.button((0, 0, 0), on="down", block="minecraft:stone_button")]
        + [Part.dust((1 + k, 0, 0)) for k in range(count)]
        + [Part.lamp((end, 0, 0))] + more,
        name=f"button row {count}",
        nets=[Net("light", ((0, 0, 0),), ((end, 0, 0),))], volume=volume,
        tiles=Tiles(count, (1, 0, 0), ((1, -1, 0), (1, 0, 0)), tail))


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


class TiledWriterTests(WriterCase):
    """The writer hands a tiled layout's tiling digests, its count and its
    units' fillings to the proof, all three together: a row of four units
    the game never ran is written at ``tiled`` under verdicts for counts 1,
    2 and 3 and a tiling table made for the test, what the static model
    does not judge of it named and passed as at ``run``; and under no
    tiling it is refused at ``static`` in the words it always was."""

    AT = (20, 63, 30)

    def tile(self, frames=(("south", False),), *, piston=False):
        """Verdicts for counts 1, 2 and 3 of the row at ``frames``, and
        its tiling, as the game's runs would table them."""
        counts = []
        for count in (1, 2, 3):
            row = button_row(count, piston=piston)
            self.verdicts.update(switch_verdicts(row, frames=frames))
            counts.append((count, row.layout_digest()))
        row = button_row(4, piston=piston)
        placed = tuple(
            (facing, mirrored, row.turned(Frame(
                (0, 0, 0), facing, mirrored=mirrored)).placed_tiling_digest())
            for facing, mirrored in frames)
        self.tilings[row.tiling_digest()] = Tiling(tuple(counts), placed, ())

    def test_a_row_of_four_is_written_tiled_its_unjudged_named(self):
        self.tile()
        directory, save, b = self.session()
        result = b.machine(button_row(4).at(*self.AT), proof="tiled")
        self.assertEqual((result.proof.level, result.proof.reason),
                         ("tiled", ""))
        self.assertIn("the game ran this tiling", result.proof.why)
        self.assertIn("this count, 4, did not run", result.proof.why)
        self.assertIn(f"tiled, {proven.GAME_VERSION}", repr(result))
        self.assertEqual(len(result.unjudged), 4)
        self.assertTrue(result.unjudged[0].startswith(
            "(20, 64, 30) minecraft:stone_button"), result.unjudged)
        self.assertEqual(result.unjudged[3], _ASPECT)
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_unjudged, [
            f"machine 'button row 4': not judged: {entry}"
            for entry in result.unjudged[:3]])
        # Above tiled, the same layout is refused, naming its level.
        directory, save, b = self.session()
        self.assertRefused(b, directory, save,
                           lambda: b.machine(button_row(4).at(*self.AT),
                                             proof="equivalent"),
                           "tiled")

    def test_what_its_pistons_move_unjudged_is_passed_at_tiled(self):
        """A piston of the row declaring no stroke: check 13 does not
        judge what it moves, which ``tiled`` passes as ``run`` does, and
        the result and ``finish()`` still name."""
        self.tile(piston=True)
        directory, save, b = self.session()
        result = b.machine(button_row(4, piston=True).at(*self.AT),
                           proof="tiled")
        self.assertEqual(result.proof.level, "tiled")
        stroke = [entry for entry in result.unjudged
                  if "declares no stroke" in entry]
        self.assertEqual(len(stroke), 1, result.unjudged)
        self.assertTrue(stroke[0].startswith("the piston at (26, 64, 30)"),
                        stroke)
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertIn(f"machine 'button row 4': not judged: {stroke[0]}",
                      report.machines_unjudged)

    def test_the_writer_hands_the_proof_all_three_or_none(self):
        """The proof is looked up with the tiling digests, as placed, the
        count and the fillings; a circuit with no tiles hands none."""
        self.tile()
        seen = []

        def spy(*args, **kwargs):
            seen.append({key: kwargs.get(key) for key in
                         ("tiling", "placed_tiling", "tiles")})
            return proof_of(*args, **kwargs)

        placed = button_row(4).at(*self.AT)
        with mock.patch("heaton_voxel.craft.build.machines.mixin.proof_of",
                        spy):
            directory, save, b = self.session()
            b.machine(placed, proof="tiled")
            directory, save, b = self.session()
            b.machine(button_line().at(*self.AT), proof="static")
        want = dict(tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(),
                    tiles=(4, ()))
        self.assertTrue(seen)
        self.assertEqual([s for s in seen if s["tiling"]], [want] * 2)
        self.assertEqual([s for s in seen if not s["tiling"]],
                         [dict(tiling=None, placed_tiling=None,
                               tiles=None)] * 2)

    def test_under_no_tiling_it_is_refused_static_as_before(self):
        """With counts 1, 2 and 3 run but no tiling tabled, the row of
        four is what it always was: a layout nothing here has run."""
        for count in (1, 2, 3):
            self.verdicts.update(switch_verdicts(
                button_row(count), frames=(("south", False),)))
        placed = button_row(4).at(*self.AT)
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save, lambda: b.machine(placed),
            "nothing here has run this layout in the game (layout "
            f"{placed.layout_digest()[:12]}...)")
        self.assertIn("static", str(refused))
        # Said out loud, static is no excuse for what is not judged.
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, proof="static"),
            "machine 'button row 4' would not be wired as its rule says -- "
            "3 faults, first: not judged, and the game has not run this "
            "layout: (20, 64, 30) minecraft:stone_button")


# --------------------------------------------------------------------------
# Flights: a flying machine through the writer, check 13 and verify
# --------------------------------------------------------------------------

OBSIDIAN = "minecraft:obsidian"

#: What play moves in a flyer, as the game's runs of the piston and sensor
#: families show it: a lever thrown, an observer's pulse, a piston's arm.
FLY_PLAY = {
    "minecraft:lever": frozenset({"powered"}),
    "minecraft:observer": frozenset({"powered"}),
    "minecraft:sticky_piston": frozenset({"extended"}),
    "minecraft:piston": frozenset({"extended"}),
}

#: The engine's eight blocks at rest, local: two halves of two slime blocks,
#: a sticky piston and an observer each (group 4's design, 4.1).
ENGINE = ((1, 1, 0), (1, 1, 1), (2, 1, 0), (2, 1, 1), (3, 1, 0), (3, 1, 1),
          (4, 1, 0), (4, 1, 1))

#: Where the flyer stands in these tests, facing south, at distance 3: its
#: near stop at (20, 65, 20), its engine from x=21 to 24, its corridor x=25
#: to 27 and its far stop at (28, 65, 21); the near lever's stand (20, 63,
#: 22) and the doorstep a block south of it.
FLY_AT = (20, 63, 20)
FLY_DOOR = (20, 63, 23)


def level_flyer(d: int = 3, *, clear: bool = False, far_stop: bool = True,
                twin: bool = False, names=("out", "back")) -> Circuit:
    """The level flying machine of group 4's design (4.1) at distance
    ``d``, made here from parts and no rule: obsidian at each end with a
    lever hung on it, the engine's eight blocks, the corridor kept for
    ``flight`` and, with ``clear``, the ring of cells beside it kept clear;
    its flights ``out`` from rest along local east and ``back`` after it.
    ``far_stop=False`` leaves the far dock out, and with it the far lever
    and the flight back; ``twin`` makes the lead half's piston plain, the
    design's twin; ``names`` names the two flights."""
    out, back = names
    parts = [Part.block((0, 1, 0), OBSIDIAN),
             Part.lever((0, 1, 1), on="north"),
             Part.slime((1, 1, 0)), Part.slime((2, 1, 0)),
             Part.observer((1, 1, 1), watching="west"),
             Part.piston((2, 1, 1), pushing="east", sticky=True),
             Part.piston((3, 1, 0), pushing="west", sticky=not twin),
             Part.observer((4, 1, 0), watching="east"),
             Part.slime((3, 1, 1)), Part.slime((4, 1, 1))]
    ports = [Port("launch", (0, 1, 1), "south", HAND, stand=(0, -1, 2))]
    flights = [Flight(out, "launch",
                      (((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                       ((4, 1, 0), "extend"), ((4, 1, 0), "retract")),
                      (1, 0, 0), d, carries=ENGINE)]
    if far_stop:
        parts += [Part.block((d + 5, 1, 1), OBSIDIAN),
                  Part.lever((d + 5, 1, 0), on="south")]
        ports.append(Port("recall", (d + 5, 1, 0), "north", HAND,
                          stand=(d + 5, -1, -1)))
        flights.append(Flight(back, "recall",
                              (((d + 3, 1, 0), "extend"),
                               ((d + 3, 1, 0), "drop"),
                               ((d + 1, 1, 1), "extend"),
                               ((d + 1, 1, 1), "retract")),
                              (-1, 0, 0), d, after=out))
    volume = {(x, 1, z): "flight" for x in range(5, d + 5) for z in (0, 1)}
    if clear:
        for x in range(0, d + 6):
            for cell in ((x, 0, 0), (x, 0, 1), (x, 2, 0), (x, 2, 1),
                         (x, 1, -1), (x, 1, 2)):
                volume[cell] = "clear"
    return Circuit(parts, name="flyer", ports=ports, volume=volume,
                   flights=flights)


def lay_pose(save, placed, name: str, k: int, *, powered=()) -> None:
    """The placed flyer laid into ``save`` as its pose ``k`` cycles along
    flight ``name``, with no update: every cell of its claim the pose's
    block or air, and each lever at a cell of ``powered`` thrown."""
    pose = placed.world_flight_pose(name, k)
    for cell in sorted(placed.claim()):
        state = pose.get(cell, BlockState("minecraft:air"))
        if cell in powered:
            state = BlockState(state.name, {**state.properties,
                                            "powered": "true"})
        if not save.set_block(*cell, state):
            raise AssertionError(f"{cell} could not be set to {state}")


class FlightTests(WriterCase):
    """A flying machine (group 4's design, G3), made here from parts --
    the flying rule is its own segment's -- under a verdict table made for
    the test and a worksite opened over each scene, every write through its
    ``site.builder()``: check 9 by the engine's whole pose, check 13 by the
    flights, what is always named as not judged, ``verify`` by pose and
    ``finish()`` naming a machine away from its rest dock."""

    def setUp(self):
        super().setUp()
        self.played.update(FLY_PLAY)

    def site(self, circuit=None, *, setup=None):
        """``(directory, site, b, placed)``: a fresh scene, ``setup(save)``
        run over it, a worksite opened over it, its builder, the flyer --
        ``circuit``, or :func:`level_flyer` -- placed at :data:`FLY_AT`,
        and a pass for it at every turn in the verdict table."""
        circuit = level_flyer() if circuit is None else circuit
        self.verdicts.update(switch_verdicts(circuit))
        directory, save = self.scene()
        if setup is not None:
            setup(save)
            save.save()
        site = Worksite.open(directory, (0, 0), (40, 40), name="flight")
        return directory, site, site.builder(), circuit.at(*FLY_AT)

    @staticmethod
    def write(b, placed, **given):
        given.setdefault("doorstep", FLY_DOOR)
        given.setdefault("allow_destruction", True)
        return b.machine(placed, **given)

    def refused(self, *pieces, circuit=None, setup=None, kind=Refused,
                builder=None, **given):
        directory, site, b, placed = self.site(circuit, setup=setup)
        if builder is not None:
            b = builder(site.save)
        return self.assertRefused(b, directory, site.save,
                                  lambda: self.write(b, placed, **given),
                                  *pieces, kind=kind)

    def test_written_at_rest_with_what_it_is_not_judged_by(self):
        directory, site, b, placed = self.site()
        result = self.write(b, placed)
        self.assertEqual((result.written, result.already, result.cleared),
                         (12, 0, 0))
        self.assertEqual(result.flights, ("rest", 0))
        said = result.describe().splitlines()
        self.assertIn("flights: at rest", said)
        self.assertFalse(any(line.startswith("strokes:") for line in said))
        self.assertIn(_FLIGHT_ASPECT, result.unjudged)
        self.assertIn(_RIDER_ASPECT, result.unjudged)
        self.assertFalse(any(entry.startswith("it crosses the chunk border")
                             for entry in result.unjudged))
        # Neither piston is named as declaring no stroke: the flights judge
        # them.
        self.assertFalse(any("declares no stroke" in entry
                             for entry in result.unjudged))
        for cell, state in placed.world_cells().items():
            self.assertEqual(site.save.get_block(*cell).canonical(),
                             state.canonical(), cell)
        self.assertEqual(placed.verify(site.save, at_rest=True, motion=True),
                         [])
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))

    def test_a_block_left_in_the_corridor_is_refused_at_check_9(self):
        self.refused(
            "machine 'flyer' cannot be written: (26, 65, 21) holds "
            "minecraft:cobblestone, in the space the machine keeps clear "
            "(flight). Nothing was written",
            setup=lambda save: save.set_block(26, 65, 21,
                                              "minecraft:cobblestone"),
            dig=True)

    def test_dirt_beside_the_corridor_is_carried_and_refused(self):
        refusal = self.refused(
            "machine 'flyer' cannot be written: its pistons would not move "
            "as its rule says",
            "flight 'out' would move minecraft:dirt at (25, 65, 22), which "
            "is none of the blocks it carries",
            setup=lambda save: save.set_block(25, 65, 22, "minecraft:dirt"))
        self.assertIn("flight 'out' would sweep (25, 65, 22), a cell the "
                      "machine does not claim", refusal.faults)
        # Beside a corridor whose ring is kept clear, the same dirt is a
        # cell taken at check 9.
        self.refused(
            "(25, 65, 22) holds minecraft:dirt, in the space the machine "
            "keeps clear (clear)", circuit=level_flyer(clear=True),
            setup=lambda save: save.set_block(25, 65, 22, "minecraft:dirt"))

    def test_with_the_far_stop_gone_nothing_stops_it(self):
        refusal = self.refused(
            "first: flight 'out': nothing stops it after its 3 cycles: the "
            "motion model flies it on into a cycle more",
            circuit=level_flyer(far_stop=False))
        self.assertIn("flight 'out' would sweep (28, 65, 20), a cell the "
                      "machine does not claim", refusal.faults)

    def test_it_asks_for_allow_destruction_and_a_worksites_builder(self):
        self.refused("would destroy what it reaches -- its rule says it does "
                     "-- so it is written only with allow_destruction=True",
                     allow_destruction=False, kind=NBTError)
        self.refused("a destructive machine is built only from a worksite's "
                     "site.builder(), so restore() can take it back",
                     builder=Builder)

    def test_below_run_it_is_refused(self):
        directory, site, b, placed = self.site()
        self.verdicts.clear()
        self.assertRefused(
            b, directory, site.save,
            lambda: self.write(b, placed, proof="static"),
            "not judged, and the game has not run this layout")

    def test_its_engine_moving_or_astray_is_refused(self):
        self.refused(
            "its engine is mid-flight -- a moving piston at (26, 65, 21) -- "
            "and nothing here settles a flight",
            setup=lambda save: save.set_block(
                26, 65, 21, "minecraft:moving_piston[facing=east,"
                            "type=sticky]"))

        def torn(save):
            # The engine two cycles out, one of its slime blocks gone:
            # half an engine where its flight puts it, in no pose.
            lay_pose(save, level_flyer().at(*FLY_AT), "out", 2)
            save.set_block(23, 65, 20, "minecraft:air")

        self.refused(
            "its engine stands in no pose of its rule's -- (25, 65, 20) "
            "holds minecraft:sticky_piston[extended=false,facing=west], a "
            "block of its engine, away from its rest and from every pose of its flights",
            setup=torn)

    def test_a_stranger_of_an_engines_kind_is_met_as_in_its_way(self):
        # Slime alone in the corridor of a fresh site, or beside an engine
        # whole at rest, is somebody else's: no pose puts another block of
        # the engine beside it, so check 9 meets it as any block in the way.
        stranger = "(26, 65, 21) holds minecraft:slime_block, in the space " \
                   "the machine keeps clear (flight)"
        self.refused(stranger,
                     setup=lambda save: save.set_block(
                         26, 65, 21, "minecraft:slime_block"))

        def beside(save):
            lay_pose(save, level_flyer().at(*FLY_AT), "out", 0)
            save.set_block(26, 65, 21, "minecraft:slime_block")

        refusal = self.refused(stranger, setup=beside)
        self.assertNotIn("a block of its engine", str(refusal))

    def test_a_stranger_beside_an_engine_whole_in_a_pose_is_named(self):
        def setup(save):
            lay_pose(save, level_flyer().at(*FLY_AT), "out", 2)
            save.set_block(21, 65, 20, STONE)

        self.refused(
            "its engine stands in no pose of its rule's -- it stands whole 2 "
            "cycles along flight 'out', but (21, 65, 20) holds "
            "minecraft:stone, where that pose has nothing -- and nothing "
            "here settles a flight", setup=setup)

    def test_the_flight_aspects_go_through_check_13s_refusal(self):
        # Below run, equivalent or tiled each is a fault: check 13's own
        # refusal is handed them, not the result.
        handed = []
        refuse = MachineMixin._motion_refused

        def spy(moves, found, what):
            handed.append(moves.unjudged)
            return refuse(moves, found, what)

        directory, site, b, placed = self.site()
        with mock.patch.object(MachineMixin, "_motion_refused",
                               staticmethod(spy)):
            self.write(b, placed)
        self.assertIn(_FLIGHT_ASPECT, handed[0])
        self.assertIn(_RIDER_ASPECT, handed[0])
        moves = motion_check(placed)._replace(unjudged=(_FLIGHT_ASPECT,))
        for level, refused in (("static", True), ("run", False),
                               ("equivalent", False), ("tiled", False)):
            found = mock.Mock(level=level)
            if refused:
                with self.assertRaises(Refused) as caught:
                    refuse(moves, found, "machine 'flyer'")
                self.assertIn("not judged, and the game has not run this "
                              "layout: " + _FLIGHT_ASPECT,
                              str(caught.exception))
            else:
                self.assertEqual(refuse(moves, found, "machine 'flyer'"),
                                 [_FLIGHT_ASPECT])

    def test_a_flight_named_as_a_pose_never_reaches_the_writer(self):
        # "rest", "moving" and "neither" name the engine's other poses, so
        # the circuit refuses a flight so named, and the writer, verify and
        # finish() never read a pose that could be taken for a flight.
        for word in ("rest", "moving", "neither"):
            for names in ((word, "back"), ("out", word)):
                with self.subTest(names=names):
                    with self.assertRaises(NBTError) as caught:
                        level_flyer(names=names)
                    self.assertIn(f"names a flight {word!r}, one of 'rest', "
                                  f"'moving' and 'neither'",
                                  str(caught.exception))

    def test_flights_named_otherwise_are_read_by_their_names(self):
        # A pose is read off its count of cycles, never off a name's place.
        for names in (("away", "home"), ("home", "away")):
            circuit = level_flyer(names=names)
            placed = circuit.at(*FLY_AT)
            directory, site, b, _ = self.site(circuit)
            self.write(b, placed)
            lay_pose(site.save, placed, names[0], 2)
            view = PlanView.over(site.save)
            self.assertEqual(flight_poses(placed, view), (names[0], 2))
            self.assertEqual(placed.verify(site.save, at_rest=True), [
                f"flight {names[0]!r}: not at rest -- the engine stands 2 "
                f"blocks out along {names[0]!r}"], names)
            site.save.save()
            before = regions(directory)
            again = site.builder()
            result = self.write(again, placed)
            self.assertEqual((result.written, result.already,
                              result.cleared), (0, 16, 0), names)
            self.assertEqual(result.flights, (names[0], 2))
            self.assertIn(f"flights: the engine stands 2 blocks out along "
                          f"{names[0]!r}, left as it stands",
                          result.describe().splitlines())
            site.save.save()
            self.assertEqual(regions(directory), before, names)
            self.assertEqual(again.finish().machines_not_at_rest, [
                f"machine 'flyer': not at rest: flight {names[0]!r}: the "
                f"engine stands 2 blocks out along {names[0]!r}"], names)

    def test_a_flyer_the_model_calls_a_clock_names_each_border_once(self):
        circuit = level_flyer()
        self.verdicts.update(switch_verdicts(circuit))
        directory, save = self.scene()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="clock")
        looped = mock.Mock(return_value=mock.Mock(loops=(("loop",),)))
        with mock.patch(
                "heaton_voxel.craft.build.machines.mixin.settle", looped):
            result = site.builder().machine(circuit.at(12, 63, 20),
                                            doorstep=(12, 63, 23),
                                            allow_destruction=True)
        crossed = [entry for entry in result.unjudged
                   if entry.startswith("it crosses the chunk border ")]
        self.assertEqual(crossed, [_FLIGHT_BORDER_ASPECT.format(axis="x",
                                                                at=16)])

    def test_verify_by_the_engines_pose(self):
        placed = level_flyer().at(*FLY_AT)
        directory, save = self.scene()
        lay_pose(save, placed, "out", 2)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "flight 'out': not at rest -- the engine stands 2 blocks out "
            "along 'out'"])
        # Docked at the far stop, the lever that sent it there still on.
        lay_pose(save, placed, "out", 3, powered=[(28, 65, 20)])
        self.assertEqual(save.get_block(28, 65, 20).properties["powered"],
                         "true")
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, motion=True), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "flight 'out': not at rest -- the engine stands 3 blocks out "
            "along 'out'"])
        # In no pose: a line saying so, then its cells against its rest.
        save.set_block(25, 65, 20, "minecraft:air")
        said = placed.verify(save)
        self.assertEqual(said[0], (
            "its flights: in no pose -- (21, 65, 20) holds minecraft:air, "
            "which is neither its rest nor any pose of its flights; its "
            "cells against its rest follow"))
        self.assertIn("(21, 65, 20): holds minecraft:air, where the rule has "
                      "minecraft:slime_block", said)

    def test_written_again_over_itself_away_from_rest_every_cell_left(self):
        directory, site, b, placed = self.site()
        self.write(b, placed)
        lay_pose(site.save, placed, "out", 2)
        site.save.save()
        before = regions(directory)
        again = site.builder()
        result = self.write(again, placed)
        self.assertEqual((result.written, result.already, result.cleared),
                         (0, 16, 0))
        self.assertEqual(result.flights, ("out", 2))
        self.assertIn("flights: the engine stands 2 blocks out along 'out', "
                      "left as it stands", result.describe().splitlines())
        site.save.save()
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], f"{name} differs")
        report = again.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_not_at_rest, [
            "machine 'flyer': not at rest: flight 'out': the engine stands "
            "2 blocks out along 'out'"])

    def test_a_flight_across_a_chunk_border_says_so_in_the_clocks_words(self):
        circuit = level_flyer()
        self.verdicts.update(switch_verdicts(circuit))
        directory, save = self.scene()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="border")
        result = site.builder().machine(circuit.at(12, 63, 20),
                                        doorstep=(12, 63, 23),
                                        allow_destruction=True)
        crossed = [entry for entry in result.unjudged
                   if entry.startswith("it crosses the chunk border ")]
        self.assertEqual(crossed, [_FLIGHT_BORDER_ASPECT.format(axis="x",
                                                                at=16)])


class FlightCheckTests(MachineSceneCase):
    """Check 13 for a flight (``standing.motion_check``) and
    ``standing.flight_poses``, over the flyer alone or laid in a scene."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(proven, "PLAYED", FLY_PLAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_flyer_flies_as_declared(self):
        placed = level_flyer().at(*FLY_AT)
        check = motion_check(placed)
        self.assertEqual((check.faults, check.unjudged, check.judged),
                         ((), (), ("motion",)))
        corridor = {(x, 65, z) for x in range(25, 28) for z in (20, 21)}
        self.assertLessEqual(corridor, check.swept)

    def test_the_twin_is_torn(self):
        check = motion_check(level_flyer(twin=True).at(*FLY_AT))
        self.assertTrue(check.faults[0].startswith(
            "flight 'out' is torn: cycle 2, travel 1: no piston stands at "
            "(23, 65, 21)"), check.faults)
        self.assertTrue(any("flight 'out': after cycle 1" in fault
                            for fault in check.faults), check.faults)
        self.assertIn("flight 'back': it starts where flight 'out' ends, "
                      "which does not fly as its rule declares, so it is not "
                      "judged", check.unjudged)

    def test_obsidian_in_the_corridor_stops_it_short(self):
        placed = level_flyer().at(*FLY_AT)
        directory, save = self.scene()
        save.set_block(26, 65, 21, OBSIDIAN)
        check = motion_check(placed, save, overlay=placed.world_cells())
        self.assertTrue(check.faults[0].startswith(
            "flight 'out' stops after 1 of its 3 cycles: minecraft:obsidian "
            "at (26, 65, 21) stops it -- "), check.faults)

    def test_a_block_it_would_pop_is_named(self):
        placed = level_flyer().at(*FLY_AT)
        directory, save = self.scene()
        save.set_block(26, 65, 21, "minecraft:torch")
        check = motion_check(placed, save, overlay=placed.world_cells())
        self.assertIn("flight 'out' would pop minecraft:torch at (26, 65, "
                      "21)", check.faults)

    def test_a_chain_that_does_not_come_home_is_named(self):
        # The chain out and back sums to nothing, so after the last cycle
        # back its pose is the rest; an engine the model leaves short of it
        # is named so.
        real = standing._motion.flight
        cell = (21, 65, 20)

        def short(view, cycle, step, *, limit):
            flown = real(view, cycle, step, limit=limit)
            if step != (-1, 0, 0):
                return flown
            done = list(flown.replayed)
            last = 4 * 3 - 1
            done[last] = done[last]._replace(
                view=done[last].view.with_cells({cell: BlockState(STONE)}))
            return flown._replace(replayed=tuple(done))

        placed = level_flyer().at(*FLY_AT)
        with mock.patch.object(standing._motion, "flight", short):
            check = motion_check(placed)
        self.assertEqual(check.faults, (
            "flight 'back': after cycle 3 its chain's steps sum to nothing, "
            "and it is not at rest: (21, 65, 20) holds minecraft:stone, "
            "where its rest has minecraft:slime_block",))

    def test_pistons_a_later_flight_alone_names_are_its_flights(self):
        # A flight started after another names its pistons where that one
        # ends; taken back to rest, they are its chain's, never pistons
        # declaring no stroke.
        placed = level_flyer().at(*FLY_AT)
        out, back = placed.world_flights()
        self.assertEqual(standing._flight_named(placed),
                         {(22, 65, 21), (23, 65, 20)})
        # The flight out making only its first piston's travels, the
        # second is named by the flight back alone.
        out = out._replace(cycle=out.cycle[:2])
        for flights, named in (((out,), {(22, 65, 21)}),
                               ((out, back), {(22, 65, 21), (23, 65, 20)})):
            with mock.patch.object(type(placed), "world_flights",
                                   lambda self, flights=flights: flights):
                self.assertEqual(standing._flight_named(placed), named)

    def test_a_stop_of_the_worlds_is_no_stop_of_its_rule(self):
        placed = level_flyer(far_stop=False).at(*FLY_AT)
        directory, save = self.scene()
        save.set_block(28, 65, 21, OBSIDIAN)
        check = motion_check(placed, save, overlay=placed.world_cells())
        self.assertEqual(check.faults, (
            "flight 'out' is stopped by minecraft:obsidian at (28, 65, 21), "
            "which is no block of the machine: its stop is the world's, not "
            "its rule's",))

    def test_found_in_a_pose_it_is_judged_from_rest(self):
        placed = level_flyer().at(*FLY_AT)
        directory, save = self.scene()
        lay_pose(save, placed, "out", 2)
        self.assertEqual(motion_check(placed, save).faults, ())
        # A block of the world's in the corridor is met as the engine
        # would meet it.
        save.set_block(26, 65, 22, "minecraft:dirt")
        lay_pose(save, placed, "out", 1)
        self.assertIn("flight 'out' would move minecraft:dirt at (26, 65, "
                      "22), which is none of the blocks it carries",
                      motion_check(placed, save).faults)

    def test_poses(self):
        placed = level_flyer().at(*FLY_AT)
        directory, save = self.scene()
        lay(save, placed)
        self.assertEqual(flight_poses(placed, PlanView.over(save)),
                         ("rest", 0))
        lay_pose(save, placed, "out", 2, powered=[(20, 65, 21)])
        self.assertEqual(flight_poses(placed, PlanView.over(save)),
                         ("out", 2))
        # One cycle back is two out: the first flight in its chain's order
        # whose pose it is names it.
        lay_pose(save, placed, "back", 1)
        self.assertEqual(flight_poses(placed, PlanView.over(save)),
                         ("out", 2))
        save.set_block(25, 65, 20, "minecraft:moving_piston[facing=west,"
                                   "type=sticky]")
        self.assertEqual(flight_poses(placed, PlanView.over(save)),
                         ("moving", (25, 65, 20)))
        save.set_block(25, 65, 20, STONE)
        self.assertEqual(flight_poses(placed, PlanView.over(save))[0],
                         "neither")


class DefinedOnceTests(unittest.TestCase):
    """A second class of one name replaces the first without a word, and
    its tests stop running; several tasks write this file."""

    def test_every_class_here_is_defined_once(self):
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = [node.name for node in tree.body
                 if isinstance(node, ast.ClassDef)]
        twice = sorted({name for name in names if names.count(name) > 1})
        self.assertEqual(twice, [], "add methods to the class that is there")


if __name__ == "__main__":
    unittest.main()
