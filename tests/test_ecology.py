"""Group 14's segment S3: ``ecology.lava_faults``, the box rule for a
``Part.lava`` source, and ``ecology.unwalled``, the circuit's own walls.

Each line of the rule is held on a hand view, a plan alone over air
(``PlanView.of``): a source walled in stone on its four sides and under
it, glass over it, has no fault; a side or the cell under it that lava
runs into is one, a slab beside it -- a container, which takes water
alone -- none; water over, beside or under it is one; a block lava lights
beside an air cell its random tick can reach -- one up within one across,
two up within two, the conservative walk -- is one, named once however
many such cells it stands beside, and one out of that reach is none; a
block lava lights beside the lava at its own level with air over it is
one, and with glass over it none; soul soil under it with blue ice over
it or beside it is one, either alone none; a cell that cannot be read is
one.

And group 16's: ``ecology.spawner_at``, which reads a mob spawner off a
world, or off a plan laid over one, by its block -- its mob and its range,
or why neither can be said --
and ``ecology.MONSTERS`` and ``LEAVINGS``, each an entity type the game
saves. Reads only; nothing here starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import ecology  # noqa: E402
from heaton_voxel.craft import item_registry  # noqa: E402
from heaton_voxel.craft.build.machines.ecology import (  # noqa: E402
    lava_faults,
    LEAVINGS,
    MONSTERS,
    Spawner,
    spawner_at,
    unwalled,
)
from heaton_voxel.nbt import (NBTError, TagByte, TagCompound,  # noqa: E402
                              TagFloat, TagInt, TagShort, TagString)
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

LAVA = BlockState("minecraft:lava", {"level": "0"})
FLOWING_LAVA = BlockState("minecraft:lava", {"level": "3"})
STONE = BlockState("minecraft:stone")
GLASS = BlockState("minecraft:glass")
PLANKS = BlockState("minecraft:oak_planks")
WOOL = BlockState("minecraft:white_wool")
WATER = BlockState("minecraft:water", {"level": "0"})
SLAB = BlockState("minecraft:smooth_stone_slab",
                  {"type": "bottom", "waterlogged": "false"})
AIR = BlockState("minecraft:air")

#: Where the lava stands in every hand view.
AT = (10, 70, 10)


def plus(step) -> tuple:
    return (AT[0] + step[0], AT[1] + step[1], AT[2] + step[2])


def box(**changes) -> dict:
    """The lava at :data:`AT`, stone on its four sides and under it, glass
    over it; each of ``changes`` -- ``{name: (step, state)}`` -- laid over
    that, a state of None taking the cell out of the plan."""
    cells = {AT: LAVA}
    for step in ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, -1, 0)):
        cells[plus(step)] = STONE
    cells[plus((0, 1, 0))] = GLASS
    for step, state in changes.values():
        if state is None:
            cells.pop(plus(step), None)
        else:
            cells[plus(step)] = state
    return cells


def faults_of(cells, **given) -> list:
    return lava_faults(PlanView.of(cells, **given), [AT])


class ClosedTests(unittest.TestCase):
    def test_a_walled_source_has_no_fault(self):
        self.assertEqual(faults_of(box()), [])

    def test_each_open_side_and_under_it_is_named(self):
        for name, step, words in (
                ("north", (0, 0, -1), "open on its north side"),
                ("south", (0, 0, 1), "open on its south side"),
                ("west", (-1, 0, 0), "open on its west side"),
                ("east", (1, 0, 0), "open on its east side"),
                ("under", (0, -1, 0), "open under it")):
            with self.subTest(side=name):
                faults = faults_of(box(side=(step, AIR)))
                self.assertEqual(len(faults), 1, faults)
                self.assertEqual(
                    faults[0],
                    f"the lava at {AT} is {words}: minecraft:air at "
                    f"{plus(step)} is a cell lava runs into -- wall it in "
                    f"with a block lava cannot enter")

    def test_flowing_lava_beside_it_is_open_and_a_slab_is_not(self):
        self.assertIn("is open on its east side",
                      faults_of(box(side=((1, 0, 0), FLOWING_LAVA)))[0])
        self.assertEqual(faults_of(box(side=((1, 0, 0), SLAB))), [])

    def test_open_over_it_is_no_fault(self):
        """Lava does not run up: over it is asked only for water and for
        what fire may take."""
        self.assertEqual(faults_of(box(over=((0, 1, 0), AIR))), [])

    def test_a_lava_source_beside_it_is_no_open_side(self):
        """Lava meets a lava source as itself: a source beside it is no
        cell it runs into."""
        self.assertEqual(faults_of(box(side=((1, 0, 0), LAVA))), [])
        self.assertEqual(unwalled(box(side=((1, 0, 0), LAVA)), AT), [])

    def test_faults_come_in_side_order(self):
        faults = faults_of(box(a=((0, -1, 0), AIR), b=((0, 0, -1), AIR)))
        self.assertEqual([f.split(":")[0] for f in faults],
                         [f"the lava at {AT} is open on its north side",
                          f"the lava at {AT} is open under it"])


class WaterTests(unittest.TestCase):
    def test_water_over_it_is_named(self):
        faults = faults_of(box(over=((0, 1, 0), WATER)))
        self.assertEqual(faults, [
            f"the lava at {AT} has water over it, minecraft:water[level=0] "
            f"at {plus((0, 1, 0))}, which turns it to obsidian or "
            f"cobblestone where they meet (LiquidBlock.shouldSpreadLiquid)"])

    def test_water_beside_and_under_it_is_named_too(self):
        faults = faults_of(box(side=((0, 0, 1), WATER)))
        self.assertIn(f"the lava at {AT} has water on its south side", "\n"
                      .join(faults))
        # Water is a cell lava runs into as well, so the side is open.
        self.assertIn("is open on its south side", faults[0])
        faults = faults_of(box(under=((0, -1, 0), WATER)))
        self.assertIn(f"the lava at {AT} has water under it", "\n"
                      .join(faults))

    def test_a_waterlogged_slab_beside_it_holds_water(self):
        wet = BlockState("minecraft:smooth_stone_slab",
                         {"type": "bottom", "waterlogged": "true"})
        faults = faults_of(box(side=((1, 0, 0), wet)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("has water on its east side", faults[0])


SOUL_SOIL = BlockState("minecraft:soul_soil")
BLUE_ICE = BlockState("minecraft:blue_ice")


class BasaltTests(unittest.TestCase):
    """Soul soil under the lava and blue ice over it or on one of its
    four sides turn it to basalt (``LiquidBlock.shouldSpreadLiquid``)."""

    def test_soul_soil_under_and_blue_ice_beside_or_over_is_named(self):
        for name, step, where in (
                ("over", (0, 1, 0), "over it"),
                ("north", (0, 0, -1), "on its north side"),
                ("south", (0, 0, 1), "on its south side"),
                ("west", (-1, 0, 0), "on its west side"),
                ("east", (1, 0, 0), "on its east side")):
            with self.subTest(side=name):
                faults = faults_of(box(soil=((0, -1, 0), SOUL_SOIL),
                                       ice=(step, BLUE_ICE)))
                self.assertEqual(faults, [
                    f"the lava at {AT} stands on minecraft:soul_soil with "
                    f"minecraft:blue_ice {where}, at {plus(step)}, which "
                    f"turns it to basalt (LiquidBlock.shouldSpreadLiquid)"])

    def test_either_alone_passes(self):
        self.assertEqual(faults_of(box(soil=((0, -1, 0), SOUL_SOIL))), [])
        self.assertEqual(faults_of(box(ice=((1, 0, 0), BLUE_ICE))), [])
        self.assertEqual(faults_of(box(ice=((0, 1, 0), BLUE_ICE))), [])

    def test_blue_ice_out_of_the_cells_it_reads_passes(self):
        """Two over, or diagonal, is no cell the game reads."""
        for step in ((0, 2, 0), (1, 0, 1), (1, 1, 0)):
            with self.subTest(step=step):
                self.assertEqual(faults_of(box(soil=((0, -1, 0), SOUL_SOIL),
                                               ice=(step, BLUE_ICE))), [])


class FireTests(unittest.TestCase):
    def test_a_plank_in_reach_is_refused(self):
        for step in ((3, 2, 0), (0, 3, 0), (-2, 3, 2), (2, 1, 0),
                     (0, 2, -3)):
            with self.subTest(step=step):
                faults = faults_of(box(plank=(step, PLANKS)))
                self.assertEqual(len(faults), 1, faults)
                self.assertTrue(faults[0].startswith(
                    f"the lava at {AT} can set fire beside "
                    f"minecraft:oak_planks at {plus(step)}: its random tick "
                    f"reaches the air at "), faults[0])
                self.assertIn("(LavaFluid.randomTick)", faults[0])

    def test_a_plank_out_of_reach_passes(self):
        for step in ((0, 4, 0), (4, 1, 0), (3, 3, 0), (4, 2, 0),
                     (3, 0, 3), (0, -2, 0)):
            with self.subTest(step=step):
                self.assertEqual(faults_of(box(plank=(step, PLANKS))), [])

    def test_glass_and_stone_light_nothing(self):
        for state in (GLASS, STONE):
            with self.subTest(state=state):
                self.assertEqual(faults_of(box(near=((2, 2, 0), state))), [])

    def test_a_block_between_is_no_shelter_the_walk_is_conservative(self):
        """Glass over every cell one up would stop the game's walk at its
        first step; the rule takes every cell two up within two as
        reached all the same."""
        roof = {f"g{dx}{dz}": ((dx, 1, dz), GLASS)
                for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
        faults = faults_of(box(plank=((0, 3, 0), PLANKS), **roof))
        self.assertEqual(len(faults), 1, faults)

    def test_one_block_is_named_once(self):
        faults = faults_of(box(wool=((2, 2, 2), WOOL)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("minecraft:white_wool at", faults[0])

    def test_beside_it_at_its_level_with_air_over_it(self):
        """The tick's other branch, three tries beside the lava at its own
        level, lights the air over a block lava lights; that air is one
        up within one across, so the walk names it first, once."""
        step = (1, 0, 1)
        faults = faults_of(box(plank=(step, PLANKS)))
        self.assertEqual(faults, [
            f"the lava at {AT} can set fire beside minecraft:oak_planks at "
            f"{plus(step)}: its random tick reaches the air at "
            f"{plus((1, 1, 1))} (LavaFluid.randomTick) -- keep what lava "
            f"lights out of the box three across and three up of it"])
        # Glass over it: nothing the tick reaches is air beside it.
        self.assertEqual(faults_of(box(plank=(step, PLANKS),
                                       roof=((1, 1, 1), GLASS))), [])

    def test_a_plank_as_a_wall_beside_it_is_lit_from_over_it(self):
        """A plank on its east side closes the box and still burns, from
        the air over it its random tick reaches."""
        faults = faults_of(box(side=((1, 0, 0), PLANKS)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn(f"minecraft:oak_planks at {plus((1, 0, 0))}",
                      faults[0])


class UnreadTests(unittest.TestCase):
    def test_a_cell_that_cannot_be_read_is_a_fault(self):
        cells = box()
        faults = faults_of(cells, elsewhere=None)
        self.assertTrue(faults)
        self.assertTrue(all(f.startswith(f"the lava at {AT}: nothing can be "
                                         f"said of ") for f in faults), faults)
        # Every cell of the box is in the plan: nothing to say.
        whole = dict(cells)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                for dy in range(-1, 4):
                    whole.setdefault(plus((dx, dy, dz)), AIR)
        self.assertEqual(faults_of(whole, elsewhere=None), [])

    def test_an_open_side_that_cannot_be_read_is_said_so(self):
        cells = box(side=((1, 0, 0), None))
        whole = dict(cells)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                for dy in range(-1, 4):
                    if (dx, dy, dz) != (1, 0, 0):
                        whole.setdefault(plus((dx, dy, dz)), AIR)
        faults = faults_of(whole, elsewhere=None)
        self.assertEqual(len(faults), 1, faults)
        self.assertTrue(faults[0].startswith(
            f"the lava at {AT}: nothing can be said of {plus((1, 0, 0))}, "
            f"within its box -- "), faults[0])


class ManyTests(unittest.TestCase):
    def test_each_source_its_own_faults_in_cell_order(self):
        other = (AT[0] + 10, AT[1], AT[2])
        cells = box()
        cells[other] = LAVA
        view = PlanView.of(cells)
        faults = lava_faults(view, [other, AT, other])
        self.assertTrue(faults)
        self.assertTrue(all(f.startswith(f"the lava at {other}")
                            for f in faults), faults)
        self.assertEqual(lava_faults(view, []), [])


class UnwalledTests(unittest.TestCase):
    def test_walled_by_its_own_cells(self):
        self.assertEqual(unwalled(box(), AT), [])

    def test_a_side_it_does_not_hold_or_holds_open(self):
        self.assertEqual(unwalled(box(side=((0, -1, 0), None)), AT),
                         [("under", plus((0, -1, 0)), None)])
        self.assertEqual(unwalled(box(side=((1, 0, 0), AIR)), AT),
                         [("east", plus((1, 0, 0)), AIR)])
        self.assertEqual(unwalled(box(side=((1, 0, 0), SLAB)), AT), [])

    def test_exports(self):
        self.assertEqual(ecology.__all__,
                         ["LEAVINGS", "MONSTERS", "Spawner", "lava_faults",
                          "spawner_at", "unwalled"])


class MobTests(unittest.TestCase):
    def test_each_is_an_entity_type_the_game_saves(self):
        for kind in MONSTERS + LEAVINGS:
            with self.subTest(kind=kind):
                self.assertIn(kind, item_registry.ids("entity"))
                self.assertNotIn(kind, item_registry.UNSAVED_ENTITIES)
        self.assertEqual(len(set(MONSTERS + LEAVINGS)),
                         len(MONSTERS) + len(LEAVINGS),
                         "none is both, and none is named twice")

    def test_they_are_these(self):
        self.assertEqual(
            sorted(kind.partition(":")[2] for kind in MONSTERS),
            ["bogged", "cave_spider", "chicken", "creeper", "drowned",
             "enderman", "frostbite", "husk", "parched", "skeleton", "slime",
             "spider", "stray", "sulfur_cube", "witch", "zombie",
             "zombie_horse", "zombie_villager"])
        self.assertEqual(sorted(kind.partition(":")[2] for kind in LEAVINGS),
                         ["arrow", "bat", "experience_orb", "item"])


    #: Every entity type a ``monster`` list of an overworld biome names,
    #: read out of the 26.4.1 jar's ``data/minecraft/worldgen/biome/`` on
    #: 2026-12-24.
    OVERWORLD = ("bogged", "cave_spider", "creeper", "drowned", "enderman",
                 "frostbite", "husk", "ocelot", "parched", "skeleton",
                 "slime", "spider", "stray", "sulfur_cube", "witch",
                 "zombie", "zombie_horse", "zombie_villager")

    #: Each of those no catch may hold, with why; one that is a monster
    #: here after all fails as stale.
    LEFT_OUT = {"ocelot": "spawns on grass and leaves alone "
                          "(Ocelot.checkSpawnObstruction), and a catch is "
                          "neither"}

    #: Each monster that is in no such list, with what brings it.
    BROUGHT = {"chicken": "ridden by a baby zombie"}

    def test_every_monster_the_overworlds_dark_spawns_is_named(self):
        # One left out would make a farm refuse a second session over its
        # own work.
        named = {kind.partition(":")[2] for kind in MONSTERS}
        for kind in self.OVERWORLD:
            with self.subTest(kind=kind):
                self.assertNotEqual(kind in named, kind in self.LEFT_OUT)
        self.assertLessEqual(set(self.LEFT_OUT), set(self.OVERWORLD))
        self.assertEqual(named - set(self.OVERWORLD), set(self.BROUGHT))


class SpawnerAtTests(MachineSceneCase):
    AT = (8, 70, 8)

    def setUp(self):
        _, self.save = self.scene()

    def stood(self, snbt, *, block="minecraft:spawner",
              kind="minecraft:mob_spawner"):
        """A block at :data:`AT` with a block entity holding ``snbt``, or
        none where it is None."""
        x, y, z = self.AT
        self.save.set_block(x, y, z, block)
        tiles = self.save.dimension(None).chunk(0, 0).data["block_entities"]
        del tiles[:]
        if snbt is not None:
            tag = parse_snbt(snbt)
            tag.update({"x": TagInt(x), "y": TagInt(y), "z": TagInt(z),
                        "keepPacked": TagByte(0)})
            if kind is not None:
                tag["id"] = TagString(kind)
            tiles.append(tag)
            tiles.element_type = TagCompound.ID
        return spawner_at(self.save, self.AT)

    def test_a_dungeons_spawners(self):
        # As the game stores one, read off a dungeon CastleWorld holds.
        for mob in ("zombie", "skeleton", "spider"):
            with self.subTest(mob=mob):
                self.assertEqual(
                    self.stood('{MaxNearbyEntities:6s,RequiredPlayerRange:16s,'
                               'SpawnCount:4s,SpawnData:{entity:{id:'
                               f'"minecraft:{mob}"}}}},MaxSpawnDelay:800s,'
                               'Delay:20s,SpawnRange:4s,MinSpawnDelay:200s,'
                               'SpawnPotentials:[]}'),
                    Spawner(f"minecraft:{mob}", 4, None))

    def test_its_range(self):
        data = 'SpawnData:{entity:{id:"minecraft:zombie"}}'
        self.assertEqual(self.stood(f"{{{data}}}").range, 4,
                         "the game's own where none is stored")
        self.assertEqual(self.stood(f"{{{data},SpawnRange:7s}}").range, 7)
        self.assertEqual(self.stood('{SpawnData:{entity:{id:"zombie"}}}').mob,
                         "minecraft:zombie")

    def test_a_range_that_is_no_whole_number_from_0(self):
        data = 'SpawnData:{entity:{id:"minecraft:zombie"}}'
        self.assertEqual(self.stood(f"{{{data},SpawnRange:0s}}").range, 0)
        self.assertEqual(self.stood(f'{{{data},SpawnRange:"far"}}').range, 4,
                         "no number at all is the game's own")
        self.refused(self.stood(f"{{{data},SpawnRange:-1s}}"),
                     "its SpawnRange is -1, no whole number from 0")
        self.refused(self.stood(f"{{{data},SpawnRange:4.5f}}"),
                     "its SpawnRange is 4.5, no whole number from 0")
        for value in ("nan", "inf"):
            with self.subTest(value=value):
                self.stood(f"{{{data}}}")
                tiles = self.save.dimension(None).chunk(0, 0).data[
                    "block_entities"]
                tiles[0]["SpawnRange"] = TagFloat(value)
                self.refused(spawner_at(self.save, self.AT),
                             f"its SpawnRange is {value}")

    def test_a_place_or_riders_of_its_mobs_own(self):
        zombie = 'id:"minecraft:zombie"'
        self.assertEqual(self.stood(
            f"{{SpawnData:{{entity:{{{zombie},Passengers:[]}}}}}}").mob,
            "minecraft:zombie")
        for held, words in (
                ("Pos:[300.0d,64.0d,300.0d]",
                 "gives its mob a Pos of its own"),
                ('Passengers:[{id:"minecraft:creeper"}]',
                 "gives its mob Passengers")):
            entity = f"{{entity:{{{zombie},{held}}}}}"
            with self.subTest(held=held):
                self.refused(self.stood(f"{{SpawnData:{entity}}}"),
                             f"its SpawnData {words}")
                self.refused(self.stood(
                    f"{{SpawnData:{{entity:{{{zombie}}}}},SpawnPotentials:"
                    f"[{{weight:1,data:{entity}}}]}}"),
                    f"its SpawnPotentials entry 1 {words}")

    def test_a_mob_the_chunks_own_game_lacks(self):
        # 26.4 brought the frostbite, so a chunk 26.3 saved cannot name one.
        data = '{SpawnData:{entity:{id:"minecraft:frostbite"}}}'
        self.assertEqual(self.stood(data).mob, "minecraft:frostbite")
        _, self.save = self.scene(older=((0, 0),))
        self.refused(self.stood(data), "names a mob the game lacks",
                     "minecraft:frostbite", "5023")

    def refused(self, found, *words):
        self.assertIsNone(found.mob)
        self.assertIsNone(found.range)
        self.assertIn(str(self.AT), found.why)
        for word in words:
            self.assertIn(word, found.why)

    def test_potentials(self):
        def with_potentials(*data):
            entries = ",".join(f"{{weight:1,data:{each}}}" for each in data)
            return self.stood('{SpawnData:{entity:{id:"minecraft:zombie"}},'
                              f"SpawnPotentials:[{entries}]}}")

        zombie = '{entity:{id:"minecraft:zombie"}}'
        self.assertEqual(with_potentials(zombie, zombie).mob,
                         "minecraft:zombie")
        self.refused(with_potentials(zombie, '{entity:{id:"minecraft:pig"}}'),
                     "its next mob is minecraft:zombie and its "
                     "SpawnPotentials entry 2 names minecraft:pig")
        self.refused(with_potentials(
            '{entity:{id:"minecraft:zombie"},custom_spawn_rules:{}}'),
            "SpawnPotentials entry 1 carries custom_spawn_rules")
        self.refused(with_potentials("{entity:{}}"),
                     "SpawnPotentials entry 1 names no mob")
        self.refused(self.stood(
            '{SpawnData:{entity:{id:"minecraft:zombie"}},SpawnPotentials:3}'),
            "its SpawnPotentials are no list")

    def test_a_spawner_whose_mob_cannot_be_said(self):
        self.refused(self.stood(
            '{SpawnData:{entity:{id:"minecraft:zombie"},custom_spawn_rules:'
            "{block_light_limit:[0,15]}}}"),
            "its SpawnData carries custom_spawn_rules")
        self.refused(self.stood("{SpawnData:{entity:{}}}"),
                     "its SpawnData names no mob")
        self.refused(self.stood("{Delay:20s}"), "it has no SpawnData")
        self.refused(self.stood(
            '{SpawnData:{entity:{id:"minecraft:zomby"}}}'),
            "names a mob the game lacks", "minecraft:zomby")
        self.refused(self.stood(None), "stores no block entity")
        data = '{SpawnData:{entity:{id:"minecraft:zombie"}}}'
        self.refused(self.stood(data, kind="minecraft:chest"),
                     "a block entity of type minecraft:chest")
        self.refused(self.stood(data, kind=None),
                     "a block entity of no type")
        self.save.dimension(None).chunk(0, 0).data["block_entities"] = \
            TagShort(1)
        self.refused(spawner_at(self.save, self.AT), "cannot be read",
                     "not a list")

    def test_a_cell_with_none(self):
        self.assertEqual(spawner_at(self.save, self.AT), Spawner(
            None, None, "no spawner stands at (8, 70, 8): minecraft:air "
                        "does"))
        # Known by its block, whatever block entity is stored there.
        self.refused(self.stood(
            '{SpawnData:{entity:{id:"minecraft:zombie"}}}',
            block="minecraft:stone"),
            "no spawner stands at (8, 70, 8): minecraft:stone does")
        far = spawner_at(self.save, (4000, 70, 8))
        self.assertIsNone(far.mob)
        self.assertIn("nothing can be said of a spawner at (4000, 70, 8)",
                      far.why)
        self.assertIn("not generated", far.why)
        with self.assertRaises(NBTError):
            spawner_at(self.save, (8, 70))

    def test_the_dimension_it_is_asked_of(self):
        self.stood('{SpawnData:{entity:{id:"minecraft:zombie"}}}')
        self.assertEqual(spawner_at(
            self.save, self.AT, dimension="minecraft:overworld").mob,
            "minecraft:zombie")
        with self.assertRaisesRegex(NBTError, "the_nether"):
            spawner_at(self.save, self.AT, dimension="minecraft:the_nether")

    #: A spawner's block entity as a plan gives one.
    SKELETONS = ('{id:"minecraft:mob_spawner",SpawnRange:6s,'
                 'SpawnData:{entity:{id:"minecraft:skeleton"}}}')

    def test_a_view_of_the_world_reads_as_the_save_does(self):
        for snbt in ('{SpawnData:{entity:{id:"minecraft:zombie"}}}',
                     "{SpawnData:{entity:{}}}", None):
            with self.subTest(snbt=snbt):
                found = self.stood(snbt)
                self.assertEqual(
                    spawner_at(PlanView.over(self.save), self.AT), found)

    def test_a_spawner_a_plan_lays(self):
        spawner = {self.AT: "minecraft:spawner"}
        given = {self.AT: parse_snbt(self.SKELETONS)}
        skeletons = Spawner("minecraft:skeleton", 6, None)
        # Over air, over a zombie's, and in a plan with no world.
        self.assertEqual(spawner_at(PlanView.over(
            self.save, overlay=spawner, block_entities=given), self.AT),
            skeletons)
        self.stood('{SpawnData:{entity:{id:"minecraft:zombie"}}}')
        self.assertEqual(spawner_at(PlanView.over(
            self.save, overlay=spawner, block_entities=given), self.AT),
            skeletons)
        self.assertEqual(spawner_at(PlanView.of(
            spawner, block_entities=given), self.AT), skeletons)
        # The save under it is read as it stands still.
        self.assertEqual(spawner_at(self.save, self.AT).mob,
                         "minecraft:zombie")

    def test_a_spawner_a_plan_lays_with_no_block_entity(self):
        self.stood('{SpawnData:{entity:{id:"minecraft:zombie"}}}')
        spawner = {self.AT: "minecraft:spawner"}
        self.refused(spawner_at(PlanView.over(self.save, overlay=spawner),
                                self.AT), "stores no block entity")
        self.assertEqual(spawner_at(PlanView.over(
            self.save, overlay=spawner, paste=False), self.AT).mob,
            "minecraft:zombie", "a set keeps the world's under it")

    def test_a_plan_that_takes_the_spawner_out(self):
        self.stood('{SpawnData:{entity:{id:"minecraft:zombie"}}}')
        self.refused(spawner_at(PlanView.over(
            self.save, overlay={self.AT: STONE}), self.AT),
            "no spawner stands at (8, 70, 8): minecraft:stone does")
        self.assertEqual(spawner_at(PlanView.over(
            self.save, overlay={(9, 70, 8): STONE}), self.AT).mob,
            "minecraft:zombie", "a plan beside it leaves it the world's")

    def test_a_view_that_cannot_read_the_cell(self):
        self.refused(spawner_at(PlanView.of({}, elsewhere=None), self.AT),
                     "nothing can be said of a spawner", "not in the plan")
        # Its block is the plan's, and the world's block entity under it
        # stands in a chunk nothing has generated: not read, never none.
        far = (4000, 70, 8)
        found = spawner_at(PlanView.over(
            self.save, overlay={far: "minecraft:spawner"}, paste=False), far)
        self.assertIsNone(found.mob)
        self.assertIn("the spawner at (4000, 70, 8) cannot be read",
                      found.why)
        self.assertIn("not generated", found.why)

    def test_a_dimension_beside_a_view(self):
        with self.assertRaisesRegex(NBTError, "beside a PlanView"):
            spawner_at(PlanView.over(self.save), self.AT,
                       dimension="minecraft:overworld")


if __name__ == "__main__":
    unittest.main()
