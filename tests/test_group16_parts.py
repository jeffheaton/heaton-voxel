"""Group 16's segment S1: a circuit's spawners and catches, and the ids.

``Circuit(spawners={cell: (entity type, ...)})`` names a cell the circuit
neither lays nor keeps clear, where a spawner of one of those kinds must
already stand, and gives the need ``("spawner", cell)``, a kind of its own.
``Circuit(catches=cells)`` names the cells its work brings monsters into,
each one it keeps clear, lays as water -- a source or a stream -- or a
hopper's. Both are intent: no digest reads either, each is carried through
every composition as pens are, and a schematic says each only where the
circuit declares some, so every schematic written before keeps its bytes.

The monsters, what a worked farm leaves about, what a grinder gathers and
the two spawn eggs are ``machines/stock.py``'s names, which no other
hand-written machine file spells (``tests/test_block_ids.py``). The
committed layout digests are held by ``tests/test_group14_parts.py``'s
``CommittedPinTests`` and the schematics' bytes by its pen tests. Nothing
here starts the game.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from heaton_voxel.craft import item_registry  # noqa: E402
from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.captured import UNITS  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    _rebuilt_circuit,
    Circuit,
    Tiles,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.errors import IllegalItem, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.iteminfo import (  # noqa: E402
    check_entity,
    check_item,
)
from heaton_voxel.nbt import (  # noqa: E402
    NBTError,
    TagCompound,
    TagInt,
    TagIntArray,
    TagList,
    TagString,
    TAG_COMPOUND,
    TAG_INT,
    TAG_INT_ARRAY,
    TAG_STRING,
)

STONE = "minecraft:stone"
ZOMBIE = "minecraft:zombie"
SKELETON = "minecraft:skeleton"

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: The room's spawner, over its water; what it catches; and one stone of it.
SPAWNER = (1, 2, 0)
WATER, HOPPER, CLEAR = (0, 0, 0), (1, 0, 0), (1, 1, 0)
CATCHES = (WATER, HOPPER, CLEAR)
CASING = (0, 0, 1)


def room(*, spawners={SPAWNER: (ZOMBIE, SKELETON)}, catches=CATCHES,
         name="room", extra=(), **given) -> Circuit:
    """A water source beside a hopper into a chest, the cell over the
    hopper kept clear, and over that the cell a spawner must stand in."""
    return Circuit([Part.water(WATER), Part.hopper(HOPPER, into="south"),
                    Part.chest((1, 0, 1), front="south"),
                    Part.block(CASING, STONE, casing=True), *extra],
                   name=name, volume={CLEAR: "spawn"}, spawners=spawners,
                   catches=catches, **given)


def bare() -> Circuit:
    return room(spawners=None, catches=())


class Words:
    def refused_in(self, kind, make, *fragments):
        with self.assertRaises(kind) as caught:
            make()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception


class SpawnerTests(Words, unittest.TestCase):
    def test_its_spawners_and_the_need(self):
        c = room()
        self.assertEqual(dict(c.spawners), {SPAWNER: (ZOMBIE, SKELETON)},
                         "the kinds in the order given")
        with self.assertRaises(TypeError):
            c.spawners[SPAWNER] = (ZOMBIE,)
        self.assertEqual(c.needs, (("spawner", SPAWNER),))
        self.assertIn("needs a spawner:\n  zombie or skeleton at (1, 2, 0)",
                      c.describe())
        self.assertNotIn(SPAWNER, c.blocks)
        self.assertNotIn(SPAWNER, c.volume)
        self.assertEqual(room(spawners={SPAWNER: ["zombie", SKELETON]}), c,
                         "a kind is its whole id")
        self.assertEqual(dict(bare().spawners), {})
        self.assertEqual(bare().needs, ())
        self.assertNotIn("spawner", bare().describe())
        self.assertNotEqual(room(spawners=None), c)
        self.assertNotEqual(room(spawners={SPAWNER: (ZOMBIE,)}), c)

    def test_the_need_stands_among_the_others(self):
        c = room(extra=[Part.detector((3, 0, 0))])
        self.assertEqual(c.needs, (("spawner", SPAWNER),
                                   ("sky", (3, 0, 0))))

    def test_a_cell_it_lays_or_keeps_clear_is_refused(self):
        self.refused_in(NBTError, lambda: room(spawners={CASING: (ZOMBIE,)}),
                        "circuit 'room' needs a spawner at (0, 0, 1), and "
                        "puts stone there",
                        "neither lays nor keeps clear")
        self.refused_in(NBTError, lambda: room(spawners={CLEAR: (ZOMBIE,)}),
                        "needs a spawner at (1, 1, 0), and keeps it clear "
                        "for spawn")
        self.refused_in(
            NBTError, lambda: room(
                spawners={(3, 1, 0): (ZOMBIE,)},
                extra=[Part.block((3, 0, 0), STONE),
                       Part.cart((3, 1, 0), kind="plain")]),
            "needs a spawner at (3, 1, 0), and puts its minecart there")

    def test_what_else_is_refused(self):
        self.refused_in(NBTError, lambda: room(spawners=[(SPAWNER, ZOMBIE)]),
                        "the spawners of circuit 'room' are a mapping")
        self.refused_in(NBTError, lambda: room(spawners={(1, 2): (ZOMBIE,)}),
                        "a spawner cell of circuit 'room'")
        self.refused_in(NBTError, lambda: room(spawners={SPAWNER: ()}),
                        "names no kind of mob")
        self.refused_in(TypeError, lambda: room(spawners={SPAWNER: ZOMBIE}),
                        "a tuple of entity types", "('minecraft:zombie',)")
        self.refused_in(TypeError, lambda: room(spawners={SPAWNER: (7,)}),
                        "names 7 among the kinds of the spawner")
        self.refused_in(NBTError,
                        lambda: room(spawners={SPAWNER: ("minecraft:zomby",)}),
                        "names 'minecraft:zomby' among the kinds of the "
                        "spawner at (1, 2, 0)")
        self.refused_in(NBTError,
                        lambda: room(spawners={SPAWNER: (ZOMBIE, "zombie")}),
                        "names minecraft:zombie twice")


class CatchTests(Words, unittest.TestCase):
    def test_its_catches(self):
        c = room()
        self.assertEqual(c.catches, tuple(sorted(CATCHES)))
        self.assertIn("catches: 3 cells monsters are brought into",
                      c.describe())
        self.assertEqual(room(catches=list(reversed(CATCHES))), c)
        self.assertEqual(bare().catches, ())
        self.assertEqual(room(catches=None).catches, ())
        self.assertNotIn("catches", bare().describe())
        self.assertNotEqual(room(catches=()), c)
        self.assertNotEqual(room(catches=(CLEAR,)), c)

    def test_a_stream_is_a_catch(self):
        unit = next(digest for digest, (rule, _, _, cells) in UNITS.items()
                    if rule == "ItemStream" and (1, 2, 0) in cells)
        at = (4, 1, 0)
        c = Circuit([Part.stream(at, unit=unit, cell=(1, 2, 0)),
                     Part.block((4, 0, 0), STONE)], name="flow", catches=[at])
        self.assertEqual(c.catches, (at,))
        read = Circuit.from_schematic(c.to_schematic(5141))
        self.assertEqual(read.catches, (at,))

    def test_a_cell_no_mob_stands_in_is_refused(self):
        said = "a catch is a cell it keeps clear, lays as water, or a hopper's"
        self.refused_in(NBTError, lambda: room(catches=(CASING,)),
                        "circuit 'room' brings monsters into (0, 0, 1), "
                        "where it puts minecraft:stone", said)
        self.refused_in(NBTError, lambda: room(catches=((1, 0, 1),)),
                        "where it puts a chest", said)
        self.refused_in(NBTError, lambda: room(catches=((9, 9, 9),)),
                        "which it neither lays nor keeps clear", said)
        # The spawner's own cell is neither.
        self.refused_in(NBTError, lambda: room(catches=(SPAWNER,)), said)
        self.refused_in(NBTError, lambda: room(catches=(CLEAR, CLEAR)),
                        "the catches of circuit 'room' name (1, 1, 0) twice")
        self.refused_in(NBTError, lambda: room(catches=(1, 1, 0)),
                        "a cell of the catches of circuit 'room'")
        self.refused_in(TypeError, lambda: room(catches=7),
                        "the catches of circuit 'room'")


class IntentTests(Words, unittest.TestCase):
    """What pens are held to, both intents are."""

    def carries(self, c, move, message=None):
        self.assertEqual(dict(c.spawners),
                         {move(SPAWNER): (ZOMBIE, SKELETON)}, message)
        self.assertEqual(c.catches, tuple(sorted(map(move, CATCHES))),
                         message)

    def test_no_digest_reads_them(self):
        c, plain = room(), bare()
        for first, second in [(c, plain)] + [(c.turned(frame),
                                              plain.turned(frame))
                                             for frame in FRAMES]:
            self.assertEqual(first.layout_text(), second.layout_text())
            self.assertEqual(first.layout_digest(), second.layout_digest())
            self.assertEqual(first.class_digest(), second.class_digest())
            self.assertEqual(first.placed_digest(), second.placed_digest())
        unit = Tiles(1, (4, 0, 0), tuple(c.blocks) + tuple(c.volume), ())
        self.assertEqual(room(tiles=unit).tiling_digest(),
                         room(spawners=None, catches=(),
                              tiles=unit).tiling_digest())

    def test_placed(self):
        c = room()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                there = placed.world_cell(SPAWNER)
                self.assertEqual(placed.world_spawners(),
                                 {there: (ZOMBIE, SKELETON)})
                self.assertEqual(placed.world_needs(), (("spawner", there),))
                self.assertEqual(placed.world_catches(), tuple(sorted(
                    placed.world_cell(cell) for cell in CATCHES)))
                self.assertNotIn(there, placed.world_cells())
                self.assertNotIn(there, placed.world_volume())
                self.carries(placed, lambda cell: cell)
        self.refused_in(NBTError, c.world_spawners)
        self.refused_in(NBTError, c.world_catches)

    def test_mirrored_moved_relabeled_and_pickled(self):
        c = room()
        self.carries(c.mirrored(), lambda cell: (-cell[0],) + cell[1:])
        self.assertEqual(c.mirrored().mirrored(), c)
        self.carries(c.moved(2, 1, 3),
                     lambda cell: (cell[0] + 2, cell[1] + 1, cell[2] + 3))
        self.carries(c.relabeled(), lambda cell: cell)
        for other in (pickle.loads(pickle.dumps(c)), copy.deepcopy(c)):
            self.assertEqual(other, c)
            self.assertEqual(hash(other), hash(c))
            self.carries(other, lambda cell: cell)
        placed = c.turned(FRAMES[5])
        self.assertEqual(pickle.loads(pickle.dumps(placed)), placed)

    def test_a_pickle_made_before_them_rebuilds_with_neither(self):
        arguments = bare().__reduce__()[1]
        made = _rebuilt_circuit(*arguments[:-2])
        self.assertEqual(made, bare())

    def test_joined_and_tiled(self):
        c = room()
        tiled = c.tiled(3, (4, 0, 0))
        self.assertEqual(dict(tiled.spawners),
                         {(1 + 4 * k, 2, 0): (ZOMBIE, SKELETON)
                          for k in range(3)})
        self.assertEqual(tiled.catches, tuple(sorted(
            (a + 4 * k, u, o) for k in range(3) for a, u, o in CATCHES)))
        other = room(spawners={SPAWNER: (SKELETON, ZOMBIE)}, name="other",
                     catches=(CLEAR,))
        self.carries(c.joined(other), lambda cell: cell,
                     "the same kinds in another order are the same kinds")
        self.refused_in(
            NBTError, lambda: c.joined(room(spawners={SPAWNER: (ZOMBIE,)},
                                            name="other")),
            "needs two spawners at (1, 2, 0): minecraft:zombie or "
            "minecraft:skeleton of 'room' and minecraft:zombie of 'other'")
        lid = Circuit([Part.block(SPAWNER, STONE)], name="lid")
        self.refused_in(NBTError, lambda: c.joined(lid),
                        "circuit 'room + lid' needs a spawner at (1, 2, 0), "
                        "and puts stone there")

    def test_shelled_its_spawners_cell_stays_the_worlds(self):
        c = room(extra=[Part.tnt((0, 0, 5))])
        shelled = c.shelled(falls=[(0, 0, 5)])
        self.carries(shelled, lambda cell: cell)
        self.assertNotIn(SPAWNER, shelled.volume)
        self.assertNotIn(SPAWNER, shelled.blocks)
        self.assertIn((SPAWNER[0], SPAWNER[1] + 1, SPAWNER[2]),
                      shelled.blocks, "the box closes over it")

    def test_through_a_schematic_and_back(self):
        c = room()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            for void in (False, True):
                with self.subTest(frame=placed.frame, void=void):
                    schematic = placed.to_schematic(5141, void=void)
                    meta = schematic.metadata["HeatonVoxel"]
                    self.assertEqual(len(meta["Spawners"]), 1)
                    self.assertEqual(
                        [str(kind) for kind in meta["Spawners"][0]["Kinds"]],
                        [ZOMBIE, SKELETON])
                    self.assertEqual(len(meta["Catches"]), 3)
                    read = Circuit.from_schematic(schematic)
                    self.assertIn("spawners", read.provenance.taken)
                    self.assertIn("catches", read.provenance.taken)
                    # Laid where the circuit was placed, each is the cell
                    # it was.
                    again = read if placed.frame is None else read.at(
                        *placed.frame.origin)
                    if placed.frame is None:
                        self.carries(read, lambda cell: cell)
                    else:
                        self.assertEqual(again.world_spawners(),
                                         placed.world_spawners())
                        self.assertEqual(again.world_catches(),
                                         placed.world_catches())
                        self.assertEqual(again.world_needs(),
                                         placed.world_needs())
        # Read by its cells alone, neither comes with it.
        alone = Circuit.from_schematic(c.to_schematic(5141), intent=False)
        self.assertEqual((dict(alone.spawners), alone.catches), ({}, ()))

    def test_through_a_file(self):
        import tempfile
        from heaton_voxel.schem import Schematic
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "room.schem")
            room().to_schematic(5141).save(path)
            self.carries(Circuit.from_schematic(Schematic.load(path)),
                         lambda cell: cell)

    def test_a_schematic_that_declares_none_names_none(self):
        from circuits import SAMPLES
        from tests.test_group14_parts import penned
        for name, sample in [*SAMPLES.items(), ("bare", bare()),
                             ("penned", penned())]:
            with self.subTest(name=name):
                schematic = sample.to_schematic(5141)
                meta = schematic.metadata["HeatonVoxel"]
                self.assertNotIn("Spawners", meta)
                self.assertNotIn("Catches", meta)
                taken = Circuit.from_schematic(schematic).provenance.taken
                self.assertNotIn("spawners", taken)
                self.assertNotIn("catches", taken)
        only = room(spawners=None).to_schematic(5141)
        self.assertNotIn("Spawners", only.metadata["HeatonVoxel"])
        only = room(catches=()).to_schematic(5141)
        self.assertNotIn("Catches", only.metadata["HeatonVoxel"])

    def test_damaged_in_a_schematic_they_are_refused(self):
        def spawner(cell=SPAWNER, kinds=(ZOMBIE,)):
            return TagCompound({
                "Pos": TagIntArray(list(cell)),
                "Kinds": TagList(map(TagString, kinds), TAG_STRING)})

        def spawners(*entries):
            return "Spawners", TagList(entries, TAG_COMPOUND)

        def catches(*cells):
            return "Catches", TagList([TagIntArray(list(cell))
                                       for cell in cells], TAG_INT_ARRAY)

        for (key, value), words in (
                (spawners(spawner(), spawner()),
                 "names a spawner at (1, 2, 0) twice"),
                (spawners(spawner(CASING)), "makes no circuit of its cells"),
                (spawners(spawner(kinds=())), "names no kind"),
                (spawners(TagCompound({"Pos": TagIntArray([1, 2, 0])})),
                 "gives spawner cell (1, 2, 0) no Kinds list"),
                (spawners(TagCompound({
                    "Pos": TagIntArray([1, 2, 0]),
                    "Kinds": TagList([TagInt(3)], TAG_INT)})),
                 "gives spawner cell (1, 2, 0) a kind that is no text"),
                (("Spawners", TagInt(1)), "no Spawners list"),
                (catches(CLEAR, CLEAR), "names a catch at (1, 1, 0) twice"),
                (catches(CASING), "makes no circuit of its cells"),
                (catches((1, 1)), "a catch cell that is no three numbers"),
                (("Catches", TagInt(1)), "no Catches list")):
            with self.subTest(key=key, words=words):
                schematic = room().to_schematic(5141)
                schematic.metadata["HeatonVoxel"][key] = value
                self.refused_in(Refused,
                                lambda: Circuit.from_schematic(schematic),
                                words)


class StockTests(unittest.TestCase):
    """The ids the group names, in ``machines/stock.py`` alone."""

    MONSTERS = ("ZOMBIE", "ZOMBIE_VILLAGER", "HUSK", "DROWNED", "SKELETON",
                "STRAY_SKELETON", "BOGGED", "PARCHED", "CREEPER", "SPIDER",
                "CAVE_SPIDER", "WITCH", "ENDERMAN", "SLIME", "SULFUR_CUBE",
                "FROSTBITE", "ZOMBIE_HORSE")
    LEAVINGS = ("BAT", "ARROW", "EXPERIENCE_ORB", "ITEM_ENTITY")
    ITEMS = ("ROTTEN_FLESH", "BONE", "ZOMBIE_SPAWN_EGG",
             "SKELETON_SPAWN_EGG")

    def test_every_name_is_exported_and_documented(self):
        for name in self.MONSTERS + self.LEAVINGS + self.ITEMS:
            with self.subTest(name=name):
                self.assertIn(name, stock.__all__)
                self.assertIn(f":data:`{name}`", stock.__doc__)
        self.assertEqual(list(stock.__all__), sorted(stock.__all__))
        self.assertIn("twenty-six entity types", stock.__doc__)

    #: The games read that lack an entity named here, by DataVersion.
    LACKING = {"FROSTBITE": (4903, 5023)}

    def test_each_entity_is_one_the_game_saves_in_every_game_with_it(self):
        for name in self.MONSTERS + self.LEAVINGS:
            value = getattr(stock, name)
            with self.subTest(name=name):
                self.assertEqual(check_entity(value), value)
                for version in item_registry.VERSIONS:
                    if version in self.LACKING.get(name, ()):
                        with self.assertRaises(IllegalItem):
                            check_entity(value, data_version=version)
                        continue
                    self.assertEqual(check_entity(value,
                                                  data_version=version),
                                     value)
                self.assertEqual(value in item_registry.ITEM_IDS,
                                 name == "ARROW",
                                 "an arrow alone shares its id with an item")

    def test_each_item_is_one_the_game_has_in_every_game(self):
        for name in self.ITEMS:
            for version in item_registry.VERSIONS:
                with self.subTest(name=name, version=version):
                    value = getattr(stock, name)
                    self.assertEqual(check_item(value, data_version=version),
                                     value)
        self.assertEqual(stock.ZOMBIE_SPAWN_EGG,
                         f"{stock.ZOMBIE}_spawn_egg")
        self.assertEqual(stock.SKELETON_SPAWN_EGG,
                         f"{stock.SKELETON}_spawn_egg")

    def test_the_sorters_stray_is_the_item_it_was(self):
        self.assertEqual(stock.STRAY, "minecraft:coal")
        self.assertEqual(stock.STRAY_SKELETON, "minecraft:stray")


if __name__ == "__main__":
    unittest.main()
