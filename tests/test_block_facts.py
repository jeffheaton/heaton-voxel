"""Tests for heaton_voxel.craft.block_facts: the game's own answers, at run time.

``tools/probe_block_shapes.py`` asks the jar, state by state, how a block
holds, powers, lights and spawns, and writes the answers twice: into
``fixtures/block_shapes.json``, every state spelled out, and into
``craft.block_facts``, compressed for run time. Everything here holds the
second to the first, state by state, so a regeneration that lost a fact,
or a hand edit, fails by name.

The facts with no caller yet are pinned the same way, with the cases their
callers will lean on: the heightmaps step past snow and count leaves only
one way, a bare sea pickle is wet because its default state is, a rail is
no place to spawn because the game's tags were bound when it was asked,
and an id the game has never heard of is unknown rather than a cube. How
water moves through a state is held the same way: lava holds fluid and no
water, water and lava are themselves washed away, a double slab takes no
water, and a fence a block and a half tall shows the cell above it
nothing.

The same run vendors two game facts that are not about blocks, and they
are held here too: each dimension type's monster spawn light, and the
villager type each biome gives, which ``craft.biomes`` curates; and the
four tags a plant's footing is held to, with the one sugar cane asks of
the blocks beside its footing, and the machines' tags after them.

How every state takes part in a redstone machine is held the same way,
state by state -- ``mechanics()``, ``analog_of()`` and ``footing()`` -- and
block by block -- ``block_entity_of()``, ``classes_of()``, ``family_of()``,
``instrument_of()`` -- with the cases read off the jar that the machines
lean on: a redstone block a source of 15 every way, a powered lever strong
toward its attachment only, the sides wire joins are asked toward, slime
and honey sticky and not to each other, obsidian and a chest staying put
for reasons of their own, a piston moved by a branch of its own and a
shulker box popped whatever it holds, a cake read by its bites and a chest
by the world, dust on glass and a hopper but not on a bottom slab, a
repeater on a hopper's rim, an ascending rail, a bell between two walls
and a nether portal unmodeled by name, and the classes that read a signal
and the ones that only give one. Last, the fixture's own reader: it
expands the file once per content, and every call must still read the file
as it is now, its states its own.
"""

from __future__ import annotations

import functools
import json
import os
import shutil
import tempfile
import unittest

import fixtures
from fixtures import block_shapes
from heaton_voxel.block_defaults import BLOCK_DEFAULTS
from heaton_voxel.craft import biomes, block_facts
from heaton_voxel.craft.block_facts import facts

#: The blocks besides every stair and slab whose classes close faces to
#: light by their shape (``useShapeForLightOcclusion``): SnowLayerBlock,
#: FarmlandBlock, PathBlock, DaylightDetectorBlock, EnchantingTableBlock,
#: EndPortalFrameBlock, LecternBlock, SculkSensorBlock (both kinds),
#: SculkShriekerBlock, StonecutterBlock, PistonBaseBlock (both kinds) and
#: PistonHeadBlock. ShelfBlock's are every ``_shelf``.
SHAPED = {
    "minecraft:snow", "minecraft:farmland", "minecraft:dirt_path",
    "minecraft:daylight_detector", "minecraft:enchanting_table",
    "minecraft:end_portal_frame", "minecraft:lectern",
    "minecraft:sculk_sensor", "minecraft:calibrated_sculk_sensor",
    "minecraft:sculk_shrieker", "minecraft:stonecutter", "minecraft:piston",
    "minecraft:sticky_piston", "minecraft:piston_head",
}

DOWN, UP, NORTH, SOUTH, WEST, EAST = range(6)
UNKNOWN = "minecraft:some_block_from_next_year"


@functools.cache
def states() -> tuple:
    """Every state in the fixture, expanded once for the whole module."""
    return tuple(block_shapes())


class FactsTests(unittest.TestCase):
    def test_every_fact_is_the_games_for_every_state(self):
        wrong = []
        for name, props, shape in states():
            expected = (shape.sturdy, shape.center, shape.solid,
                        shape.conductor, shape.emission, shape.dampening,
                        shape.spawn_floor, shape.spawn_space, shape.faces)
            found = facts(name, props)
            # The facts after these, how water moves through it, are
            # FlowTests'.
            if tuple(found)[:len(expected)] != expected:
                wrong.append(f"{name}{props}: "
                             + ", ".join(field for field, a, b in
                                         zip(found._fields, found, expected)
                                         if a != b))
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_every_block_the_game_has_is_known_and_nothing_else(self):
        names = {name for name, _, _ in states()}
        self.assertEqual([name for name in sorted(names)
                          if not block_facts.known(name)], [])
        self.assertFalse(block_facts.known(UNKNOWN))
        self.assertFalse(block_facts.known("minecraft:chain"), "retired: air now")
        self.assertEqual(facts(UNKNOWN), block_facts.CUBE,
                         "still a cube to facts(): the safe guess for a wall")


class OcclusionTests(unittest.TestCase):
    def test_only_shaped_blocks_close_faces(self):
        tags = fixtures.block_tags()
        closing = {name for name, _, shape in states() if any(shape.faces)}
        shelves = {name for name in closing if name.endswith("_shelf")}
        self.assertEqual(closing - shelves,
                         tags["stairs"] | tags["slabs"] | SHAPED)
        self.assertEqual(len(shelves), 13)

    def test_a_slab_closes_the_face_its_solid_half_lies_on(self):
        full = block_facts.FULL_FACE
        bottom = facts("minecraft:oak_slab", {"type": "bottom"}).faces
        top = facts("minecraft:oak_slab", {"type": "top"}).faces
        self.assertEqual(bottom[DOWN], full)
        self.assertEqual(bottom[UP], 0)
        self.assertEqual(top[UP], full)
        self.assertEqual(top[DOWN], 0)
        for face in (NORTH, SOUTH, WEST, EAST):
            self.assertNotIn(bottom[face], (0, full), "half a side")
        self.assertEqual(facts("minecraft:oak_slab", {"type": "double"}).faces,
                         block_facts.NO_FACES, "a cube: its dampening stops light")
        self.assertEqual(facts("minecraft:stone").faces, block_facts.NO_FACES)

    def test_two_half_faces_close_the_gap_between_them(self):
        full = block_facts.FULL_FACE
        bottom = facts("minecraft:oak_slab", {"type": "bottom"}).faces
        top = facts("minecraft:oak_slab", {"type": "top"}).faces
        self.assertEqual(bottom[EAST] | top[WEST], full)
        self.assertNotEqual(bottom[EAST] | bottom[WEST], full,
                            "two bottom halves leave the top half open")

    def test_a_snow_layer_closes_its_underside(self):
        snow = facts("minecraft:snow", {"layers": "1"}).faces
        self.assertEqual(snow[DOWN], block_facts.FULL_FACE)
        self.assertEqual(snow[UP], 0)


class SpawnTests(unittest.TestCase):
    def assertSpawn(self, name, props=None, *, floor, space):
        found = facts(name, props)
        self.assertEqual((found.spawn_floor, found.spawn_space), (floor, space),
                         f"{name}{props or ''}: (floor, space)")

    def test_a_monster_stands_on_a_sturdy_top_in_open_air(self):
        self.assertSpawn("minecraft:stone", floor=True, space=False)
        self.assertSpawn("minecraft:air", floor=False, space=True)
        self.assertSpawn("minecraft:short_grass", floor=False, space=True)
        self.assertSpawn("minecraft:oak_slab", {"type": "top"}, floor=True,
                         space=True)
        self.assertSpawn("minecraft:oak_slab", {"type": "bottom"}, floor=False,
                         space=True)

    def test_glass_ice_leaves_and_bright_blocks_are_no_floor(self):
        for name in ("minecraft:glass", "minecraft:ice", "minecraft:oak_leaves",
                     "minecraft:glowstone", "minecraft:bedrock"):
            self.assertSpawn(name, floor=False, space=False)
        self.assertSpawn("minecraft:magma_block", floor=True, space=False)

    def test_the_spawn_space_was_read_with_the_games_tags_bound(self):
        # Under a bare Bootstrap every tag is empty, and a rail
        # (prevent_mob_spawning_inside) or a fire would read as room.
        self.assertSpawn("minecraft:rail", floor=False, space=False)
        self.assertSpawn("minecraft:fire", floor=False, space=False)
        self.assertSpawn("minecraft:campfire", floor=False, space=False)
        self.assertSpawn("minecraft:campfire", {"lit": "false"}, floor=False,
                         space=True)
        self.assertSpawn("minecraft:water", floor=False, space=False)

    def test_nothing_that_hurts_is_room_to_spawn(self):
        # isBlockDangerous names these four after the burning test.
        for name in ("minecraft:wither_rose", "minecraft:sweet_berry_bush",
                     "minecraft:cactus", "minecraft:powder_snow"):
            self.assertFalse(facts(name).spawn_space, name)
        self.assertTrue(facts("minecraft:poppy").spawn_space)

    def test_the_space_is_the_games_per_cell_test_and_no_more(self):
        # isValidEmptySpawnBlock asks only "not a full collision cube"; the
        # game then wants the mob's box clear of collision (noCollision on
        # getSpawnAABB), which no one state answers. So these pass here and
        # never spawn a monster in the game: a caller asking "can one spawn
        # in this cell" must decide them itself.
        for name, props in (("minecraft:oak_fence", None),
                            ("minecraft:cobblestone_wall", None),
                            ("minecraft:chest", None),
                            ("minecraft:oak_slab", {"type": "bottom"})):
            self.assertTrue(facts(name, props).spawn_space, name)


class HeightmapTests(unittest.TestCase):
    def test_heightmap_membership_is_the_games_for_every_block(self):
        wrong = []
        for name, _, shape in states():
            expected = (shape.heightmap != "none", shape.heightmap == "both")
            found = (block_facts.in_heightmap(name),
                     block_facts.in_heightmap(name, leaves=False))
            if found != expected:
                wrong.append(f"{name}: {found}, not {expected}")
        self.assertEqual(sorted(set(wrong))[:5], [])

    def test_only_leaves_count_one_way(self):
        tags = fixtures.block_tags()
        one_way = (tags["blocks_motion_in_heightmap"]
                   - tags["blocks_motion_in_heightmap_no_leaves"])
        self.assertEqual(one_way, tags["leaves"])
        self.assertTrue(block_facts.in_heightmap("minecraft:oak_leaves"))
        self.assertFalse(block_facts.in_heightmap("minecraft:oak_leaves",
                                                  leaves=False))

    def test_snow_and_water_are_not_in_the_tags(self):
        for name in ("minecraft:snow", "minecraft:water", "minecraft:torch",
                     "minecraft:short_grass", "minecraft:air"):
            self.assertFalse(block_facts.in_heightmap(name), name)
        for name in ("minecraft:ice", "minecraft:oak_fence", "minecraft:lantern",
                     "minecraft:stone"):
            self.assertTrue(block_facts.in_heightmap(name, leaves=False), name)

    def test_an_unknown_block_stops_a_fall_and_holds_no_water(self):
        self.assertTrue(block_facts.in_heightmap(UNKNOWN))
        self.assertTrue(block_facts.in_heightmap(UNKNOWN, leaves=False))
        self.assertFalse(block_facts.holds_fluid(UNKNOWN))
        self.assertFalse(block_facts.holds_fluid(UNKNOWN, {"waterlogged": "true"}))


class FluidTests(unittest.TestCase):
    def test_holds_fluid_is_the_games_for_every_state(self):
        wrong = [f"{name}{props}" for name, props, shape in states()
                 if block_facts.holds_fluid(name, props) != shape.fluid]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_a_bare_id_holds_fluid_as_its_default_state_does(self):
        default = {}
        for name, props, shape in states():
            if props == BLOCK_DEFAULTS.get(name, {}):
                default[name] = shape.fluid
        wrong = [name for name, fluid in sorted(default.items())
                 if block_facts.holds_fluid(name) != fluid]
        self.assertEqual(wrong, [])
        self.assertTrue(block_facts.holds_fluid("minecraft:sea_pickle"),
                        "waterlogged by default")
        self.assertFalse(block_facts.holds_fluid(
            "minecraft:sea_pickle", {"pickles": "4", "waterlogged": "false"}))
        self.assertTrue(block_facts.holds_fluid("minecraft:sea_pickle",
                                                {"pickles": "4"}))

    def test_waterlogged_means_nothing_to_a_block_without_it(self):
        self.assertFalse(block_facts.holds_fluid("minecraft:stone",
                                                 {"waterlogged": "true"}))
        self.assertTrue(block_facts.holds_fluid("minecraft:water", {"level": "7"}))


class FlowTests(unittest.TestCase):
    """How water moves through a state, held to the game state by state:
    whether its fluid is water, whether water can enter the cell at all,
    whether the state is a container and takes a water source, and the
    faces of its collision shape that water's wall test sees."""

    def test_holds_water_is_the_games_for_every_state(self):
        wrong = [f"{name}{props}" for name, props, shape in states()
                 if block_facts.holds_water(name, props) != shape.water]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")
        held = {name for name, _, shape in states() if shape.water}
        self.assertNotIn("minecraft:lava", held)
        self.assertLessEqual(held, {name for name, _, shape in states()
                                    if shape.fluid}, "water is fluid")

    def test_flow_facts_are_the_games_for_every_state(self):
        wrong = []
        for name, props, shape in states():
            found = facts(name, props)
            expected = (shape.enters, shape.container, shape.takes_source,
                        shape.collision)
            got = (found.enters, found.container, found.takes_source,
                   found.collision)
            if got != expected:
                wrong.append(f"{name}{props}: " + ", ".join(
                    field for field, a, b in zip(
                        ("enters", "container", "takes_source", "collision"),
                        got, expected) if a != b))
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_lava_holds_fluid_and_no_water(self):
        for props in (None, {"level": "0"}, {"level": "7"}, {"level": "8"}):
            with self.subTest(props=props):
                self.assertTrue(block_facts.holds_fluid("minecraft:lava", props))
                self.assertFalse(block_facts.holds_water("minecraft:lava", props))
        for props in ({"level": "0"}, {"level": "7"}, {"level": "8"},
                      {"level": "15"}):
            self.assertTrue(block_facts.holds_water("minecraft:water", props),
                            f"a flow is water as much as a source: {props}")

    def test_a_bare_id_holds_water_as_its_default_state_does(self):
        default = {}
        for name, props, shape in states():
            if props == BLOCK_DEFAULTS.get(name, {}):
                default[name] = shape.water
        wrong = [name for name, water in sorted(default.items())
                 if block_facts.holds_water(name) != water]
        self.assertEqual(wrong, [])
        self.assertTrue(block_facts.holds_water("minecraft:sea_pickle"),
                        "waterlogged by default")
        self.assertFalse(block_facts.holds_water(
            "minecraft:sea_pickle", {"pickles": "4", "waterlogged": "false"}))
        # Each of these is water to the game's #water, which is what sugar
        # cane asks of the cell beside it.
        for name in ("minecraft:seagrass", "minecraft:kelp_plant",
                     "minecraft:bubble_column", "minecraft:tall_seagrass"):
            self.assertTrue(block_facts.holds_water(name), name)
        self.assertFalse(block_facts.holds_water("minecraft:stone",
                                                 {"waterlogged": "true"}))
        self.assertFalse(block_facts.holds_water(UNKNOWN))
        self.assertFalse(block_facts.holds_water("minecraft:frosted_ice"))

    def test_a_bare_id_has_the_flow_facts_its_default_state_does(self):
        # facts() fills an omitted property with its default before it
        # reads either table, so a bare slab is the bottom slab it places
        # as -- a container that takes a source, half a wall -- and never
        # the double one the flow table's commonest record would give.
        default = {}
        for name, props, shape in states():
            if props == BLOCK_DEFAULTS.get(name, {}):
                default[name] = (shape.enters, shape.container,
                                 shape.takes_source, shape.collision)
        wrong = [name for name, flow in sorted(default.items())
                 if tuple(facts(name)[-4:]) != flow]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")
        slab = facts("minecraft:oak_slab")
        self.assertEqual((slab.container, slab.takes_source), (True, True))
        self.assertEqual(slab.collision,
                         facts("minecraft:oak_slab", {"type": "bottom"}).collision)

    def test_water_and_lava_themselves_are_washed_away(self):
        # The game's washed_away_by_fluids holds water and lava, so a flow
        # beside a flow is somewhere water enters; sugar cane, cactus and a
        # door are in neither half of canHoldAnyFluid.
        for name, props in (("minecraft:water", {"level": "3"}),
                            ("minecraft:water", {"level": "0"}),
                            ("minecraft:lava", None), ("minecraft:air", None),
                            ("minecraft:cave_air", None),
                            ("minecraft:short_grass", None),
                            ("minecraft:torch", None), ("minecraft:snow", None)):
            self.assertTrue(facts(name, props).enters, name)
        for name in ("minecraft:sugar_cane", "minecraft:cactus",
                     "minecraft:oak_door", "minecraft:stone",
                     "minecraft:bubble_column"):
            self.assertFalse(facts(name).enters, name)

    def test_a_double_slab_takes_no_water_and_a_bottom_one_does(self):
        # SlabBlock.canPlaceLiquid: a source, and never into a double slab.
        for kind, takes in (("bottom", True), ("top", True), ("double", False)):
            found = facts("minecraft:oak_slab", {"type": kind})
            self.assertTrue(found.container, kind)
            self.assertTrue(found.enters, kind)
            self.assertEqual(found.takes_source, takes, kind)
        self.assertTrue(facts("minecraft:oak_stairs",
                              {"waterlogged": "true"}).takes_source,
                        "canPlaceLiquid asks the fluid, not the state")
        kelp = facts("minecraft:kelp")
        self.assertEqual((kelp.container, kelp.takes_source), (True, False))
        self.assertEqual(facts("minecraft:stone")[-4:],
                         (False, False, False, block_facts.FULL_FACES))
        self.assertEqual(facts(UNKNOWN), block_facts.CUBE)

    def test_only_a_container_takes_a_source_and_water_enters_every_one(self):
        wrong = [f"{name}{props}" for name, props, shape in states()
                 if (shape.takes_source and not shape.container)
                 or (shape.container and not shape.enters)]
        self.assertEqual(wrong, [])

    def test_collision_faces_close_to_water_where_the_shape_meets_them(self):
        full = block_facts.FULL_FACE
        self.assertEqual(facts("minecraft:stone").collision,
                         block_facts.FULL_FACES)
        self.assertEqual(facts("minecraft:air").collision, block_facts.NO_FACES)
        self.assertEqual(facts("minecraft:water").collision, block_facts.NO_FACES)
        bottom = facts("minecraft:oak_slab", {"type": "bottom"}).collision
        top = facts("minecraft:oak_slab", {"type": "top"}).collision
        self.assertEqual((bottom[DOWN], bottom[UP]), (full, 0))
        self.assertEqual((top[DOWN], top[UP]), (0, full))
        self.assertEqual(bottom[EAST] | top[WEST], full,
                         "a bottom and a top slab side by side hold water")
        self.assertNotEqual(bottom[EAST] | bottom[WEST], full)
        fence = facts("minecraft:oak_fence").collision
        self.assertEqual(fence[UP], 0, "a block and a half tall: past the face")
        self.assertNotIn(fence[DOWN], (0, full), "the post stands on its floor")
        chain = facts("minecraft:iron_chain", {"axis": "y"}).collision
        self.assertEqual(bin(chain[DOWN]).count("1"), 4,
                         "the sixteenths a chain covers whole")


class SupportTagTests(unittest.TestCase):
    """The four footing tags the same run vendors, each the jar's own
    definition over the tags vendored beside it: ``VegetationBlock``,
    ``AzaleaBlock``, ``DryVegetationBlock`` and ``SugarCaneBlock`` ask
    them of the block under a plant; and the block tag ``SugarCaneBlock``
    asks of the blocks beside the cane's footing, alongside the fluid tag
    of the same name, which is ``#water``."""

    def test_the_footing_tags_are_vendored_as_the_jar_defines_them(self):
        tags = fixtures.block_tags()
        vegetation = tags["supports_vegetation"]
        self.assertEqual(vegetation,
                         tags["substrate_overworld"] | {"minecraft:farmland"})
        self.assertEqual(tags["supports_azalea"],
                         vegetation | {"minecraft:clay"})
        self.assertEqual(tags["supports_dry_vegetation"],
                         tags["sand"] | tags["terracotta"] | vegetation)
        self.assertEqual(tags["supports_sugar_cane"],
                         tags["substrate_overworld"] | tags["sand"])
        self.assertNotIn("minecraft:farmland", tags["supports_sugar_cane"])
        self.assertNotIn("minecraft:white_glazed_terracotta",
                         tags["supports_dry_vegetation"])

    def test_the_probe_vendors_them(self):
        with open(fixtures.FIXTURE_BLOCK_SHAPES, encoding="utf-8") as handle:
            vendored = list(json.load(handle)["tags"])
        footings = vendored.index("supports_vegetation")
        self.assertEqual(vendored[footings:footings + 5], [
            "supports_vegetation", "supports_azalea",
            "supports_dry_vegetation", "supports_sugar_cane",
            "supports_sugar_cane_adjacently"],
            "appended after the tags vendored before them")
        machines = footings + 5
        self.assertEqual(vendored[machines:machines + 11], [
            "unstable_bottom_center", "enables_bubble_column_push_up",
            "enables_bubble_column_drag_down", "supports_crops",
            "supports_bamboo", "supports_melon_stem",
            "supports_melon_stem_fruit", "supports_pumpkin_stem",
            "supports_pumpkin_stem_fruit", "supports_stem_crops",
            "supports_stem_fruit"],
            "and the machines' tags appended after those")
        farms = machines + 11
        self.assertEqual(vendored[farms:farms + 2], ["maintains_farmland",
                                                    "does_not_block_hoppers"],
                         "and the farms' tags appended after those")
        self.assertEqual(vendored[farms + 2:], ["supports_nether_wart"],
                         "and the harvester's tag appended last (red "
                         "until run G-S)")

    def test_the_machines_tags_are_vendored_as_the_jar_defines_them(self):
        """The tags the machines' footings and bubble columns read, each
        the jar's own definition over the tags vendored beside it: the
        stems' tags name the crops', the fruit tags the soil's, and a
        lantern hangs from no fence gate."""
        tags = fixtures.block_tags()
        gates = {name for name, _, _ in states()
                 if name.endswith("_fence_gate")}
        self.assertEqual(tags["unstable_bottom_center"], gates)
        self.assertEqual(len(gates), 13)
        self.assertEqual(tags["enables_bubble_column_push_up"],
                         {"minecraft:soul_sand"})
        self.assertEqual(tags["enables_bubble_column_drag_down"],
                         {"minecraft:magma_block"})
        self.assertEqual(tags["supports_crops"], {"minecraft:farmland"})
        for stem in ("supports_stem_crops", "supports_melon_stem",
                     "supports_pumpkin_stem"):
            self.assertEqual(tags[stem], tags["supports_crops"], stem)
        for fruit in ("supports_stem_fruit", "supports_melon_stem_fruit",
                      "supports_pumpkin_stem_fruit"):
            self.assertEqual(tags[fruit], tags["supports_vegetation"], fruit)
        self.assertEqual(tags["supports_bamboo"],
                         tags["sand"] | tags["substrate_overworld"]
                         | {"minecraft:bamboo", "minecraft:bamboo_sapling",
                            "minecraft:gravel", "minecraft:suspicious_gravel"})

    def test_the_farms_tags_are_vendored_as_the_jar_defines_them(self):
        """``maintains_farmland``, what ``FarmlandBlock`` keeps under it
        though it is solid: the four stems, the six crops and the
        torchflower, the moving piston and ``#fence_gates``; and
        ``does_not_block_hoppers``, ``#beehives``: the bee nest and the
        beehive."""
        tags = fixtures.block_tags()
        gates = {name for name, _, _ in states()
                 if name.endswith("_fence_gate")}
        grown = {f"minecraft:{name}" for name in (
            "melon_stem", "attached_melon_stem", "pumpkin_stem",
            "attached_pumpkin_stem", "wheat", "carrots", "potatoes",
            "beetroots", "torchflower_crop", "pitcher_crop", "torchflower",
            "moving_piston")}
        self.assertEqual(tags["maintains_farmland"], grown | gates)
        self.assertEqual(len(tags["maintains_farmland"]), 25)
        hives = {name for name, _, _ in states()
                 if name in ("minecraft:bee_nest", "minecraft:beehive")}
        self.assertEqual(len(hives), 2)
        self.assertEqual(tags["does_not_block_hoppers"], hives)

    def test_frosted_ice_waters_sugar_cane_and_no_other_block_does(self):
        # Beside the footing, the game asks the fluid for water and the
        # block for this tag: the one block that waters cane without
        # holding water, and none of the blocks that hold it.
        self.assertEqual(fixtures.block_tags()["supports_sugar_cane_adjacently"],
                         {"minecraft:frosted_ice"})
        self.assertFalse(block_facts.holds_water("minecraft:frosted_ice"))


class DimensionTypeTests(unittest.TestCase):
    def test_monster_spawn_light_is_the_games_per_dimension_type(self):
        rules = fixtures.dimension_types()
        self.assertEqual(rules["minecraft:overworld"],
                         {"block_light_limit": 0, "light_level_max": 7})
        self.assertEqual(rules["minecraft:the_nether"],
                         {"block_light_limit": 15, "light_level_max": 7})
        self.assertEqual(rules["minecraft:the_end"],
                         {"block_light_limit": 0, "light_level_max": 15})


class VillagerTypeTests(unittest.TestCase):
    """``craft.biomes``' villager table, entry for entry the game's: the
    probe reads ``VillagerType.BY_BIOME``, ``VillagerData.DEFAULT_TYPE``
    and the ``villager_type`` registry out of the jar into the fixture."""

    def test_villager_types_are_the_games(self):
        game = fixtures.villager_types()
        self.assertEqual(biomes.VILLAGER_TYPES, game.by_biome)
        self.assertEqual(biomes.VILLAGER_TYPE_DEFAULT, game.default)
        self.assertEqual(biomes.VILLAGER_KINDS, game.kinds)

    def test_every_typed_biome_is_one_the_map_knows_and_every_type_is_real(self):
        self.assertEqual(set(biomes.VILLAGER_TYPES) - set(biomes.BIOME_COLORS),
                         set())
        self.assertLessEqual(set(biomes.VILLAGER_TYPES.values()),
                             biomes.VILLAGER_KINDS)
        self.assertIn(biomes.VILLAGER_TYPE_DEFAULT, biomes.VILLAGER_KINDS)

    def test_a_biome_the_table_does_not_name_is_the_games_default(self):
        default = fixtures.villager_types().default
        for biome in ("minecraft:plains", "minecraft:forest",
                      "minecraft:the_void", "example:datapack_glacier"):
            with self.subTest(biome=biome):
                self.assertEqual(biomes.villager_type(biome), default)
        self.assertEqual(biomes.villager_type("minecraft:snowy_plains"),
                         "minecraft:snow")
        self.assertEqual(biomes.villager_type("minecraft:wooded_badlands"),
                         "minecraft:desert")


@functools.cache
def mechanics_states() -> tuple:
    """Every state's mechanics in the fixture, expanded once for the module."""
    return tuple(fixtures.block_mechanics())


@functools.cache
def footing_states() -> tuple:
    """Every state's footing in the fixture, expanded once for the module."""
    return tuple(fixtures.block_footings())


def sticks(a: str, b: str) -> bool:
    """The stickiness model the probe holds to the game's private
    ``PistonStructureResolver.canStickToEachOther`` for every sticky state
    against every state, both ways: two blocks stick when either is
    sticky, and not when both are and they are different blocks."""
    one, two = block_facts.mechanics(a).sticky, block_facts.mechanics(b).sticky
    return (one or two) and not (one and two and a != b)


def pushable(name: str, props=None, *, allow_destroy: bool,
             pushed: bool) -> bool:
    """``PistonBaseBlock.isPushable`` for a state inside the world and not
    air (javap, 26.3, offsets 84-205), from its mechanics: a piston first,
    by a branch of its own -- an extended one refused, a retracted one
    straight to the last test; then a destroy speed of -1; then the push
    reaction -- ``IMMOVEABLE`` refused, ``POPPED`` the piston's
    ``allowDestroyable``, ``PUSH`` only where the line reaching it runs the
    way it moves (``direction == connectionDirection``: ``pushed``), never
    pulled or dragged; and only for ``PUSH_PULL`` and ``IGNORE_ENTITY`` (or a
    retracted piston), ``!hasBlockEntity()``."""
    found = block_facts.mechanics(name, props)
    if name in ("minecraft:piston", "minecraft:sticky_piston"):
        if (props or {}).get("extended") == "true":
            return False
    else:
        if found.unbreakable:
            return False
        if found.push == "IMMOVEABLE":
            return False
        if found.push == "POPPED":
            return allow_destroy
        if found.push == "PUSH":
            return pushed
    return not found.block_entity


class MechanicsTests(unittest.TestCase):
    """How every state takes part in a machine, held to the game state by
    state, and the cases the machines will lean on, each read off the jar:
    a signal toward the face the game asks it of, a strong one toward a
    lever's attachment alone, the two sticky blocks, the ways a piston
    refuses a block and the one it pops, and what dust and a diode make of
    a hopper."""

    def test_every_mechanics_fact_is_the_games_for_every_state(self):
        wrong = []
        for name, props, record in mechanics_states():
            found = block_facts.mechanics(name, props)
            if tuple(found) != tuple(record):
                wrong.append(f"{name}{props}: " + ", ".join(
                    field for field, a, b in zip(found._fields, found, record)
                    if a != b))
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_the_rigid_top_is_the_shape_tables_promoted(self):
        rigid = {(name, tuple(sorted(props.items()))): shape.rigid
                 for name, props, shape in states()}
        wrong = [f"{name}{props}" for name, props, record in mechanics_states()
                 if record.rigid != rigid[name, tuple(sorted(props.items()))]]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_a_bare_id_takes_part_as_its_default_state_does(self):
        default = {}
        for name, props, record in mechanics_states():
            if props == BLOCK_DEFAULTS.get(name, {}):
                default[name] = record
        wrong = [name for name, record in sorted(default.items())
                 if tuple(block_facts.mechanics(name)) != tuple(record)]
        self.assertEqual(wrong[:5], [])

    def test_the_signals_that_read_the_world_are_the_fixtures(self):
        world = {name for name, _, record in mechanics_states()
                 if block_facts.WORLD in record.weak + record.strong}
        self.assertEqual(world, fixtures.machine_facts().world_signal)
        self.assertEqual(world, {
            "minecraft:redstone_wire", "minecraft:comparator",
            "minecraft:trapped_chest", "minecraft:jukebox",
            "minecraft:test_block"})
        # Dust reads its neighbors sideways, and never up or down.
        wire = block_facts.mechanics("minecraft:redstone_wire",
                                     {"power": "15"})
        self.assertEqual(wire.weak, (0, 15) + (block_facts.WORLD,) * 4)
        self.assertEqual(block_facts.mechanics("minecraft:redstone_wire",
                                               {"power": "0"}).weak,
                         block_facts.NO_SIGNAL, "unpowered dust asks nothing")

    def test_wire_joins_are_asked_toward_the_block_from_the_dust(self):
        # Read off the 26.3 bytecode: RedstoneWireBlock.getConnectingSide
        # asks the block at pos.relative(d) with d itself, the direction
        # from the dust to the block, and passes null only from
        # shouldConnectTo(getter, pos), the block a step up or down;
        # ObserverBlock.shouldRedstoneWireConnectTo returns direction ==
        # FACING, and RepeaterBlock's facing == d || facing.getOpposite()
        # == d. So an observer facing north joins only the dust south of
        # it, at its back, and a repeater facing east the dust east and
        # west of it, its two ends.
        self.assertEqual(block_facts.WIRE_SIDES,
                         ("north", "south", "west", "east", None))
        self.assertEqual(block_facts.mechanics(
            "minecraft:observer", {"facing": "north"}).connects,
            (True, False, False, False, False))
        # Facing west, it joins only the dust east of it, which asks it
        # toward west: west and east told apart, which every state above
        # leaves symmetric.
        self.assertEqual(block_facts.mechanics(
            "minecraft:observer", {"facing": "west"}).connects,
            (False, False, True, False, False))
        self.assertEqual(block_facts.mechanics(
            "minecraft:observer", {"facing": "east"}).connects,
            (False, False, False, True, False))
        self.assertEqual(block_facts.mechanics(
            "minecraft:repeater", {"facing": "east"}).connects,
            (False, False, True, True, False))
        self.assertEqual(block_facts.mechanics(
            "minecraft:redstone_wire").connects, (True,) * 5,
            "dust joins dust every way, climbing included")

    def test_a_redstone_block_is_a_source_of_15_every_way(self):
        found = block_facts.mechanics("minecraft:redstone_block")
        self.assertTrue(found.source)
        self.assertEqual(found.weak, (15,) * 6)
        self.assertEqual(found.strong, block_facts.NO_SIGNAL,
                         "it powers no block through")
        self.assertEqual(found.connects, (True, True, True, True, False))

    def test_a_powered_lever_is_strong_toward_its_attachment_only(self):
        # The game asks a signal of the neighbor looking at the lever
        # toward a face, so the block a floor lever stands on asks toward
        # up, and the block a wall lever facing north hangs on -- the one
        # to its south -- toward north.
        up, north, down = (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (1, 0, 0, 0, 0, 0)
        for props, face in (({"face": "floor"}, up),
                            ({"face": "wall", "facing": "north"}, north),
                            ({"face": "ceiling"}, down)):
            with self.subTest(**props):
                found = block_facts.mechanics(
                    "minecraft:lever", {**props, "powered": "true"})
                self.assertEqual(found.weak, (15,) * 6)
                self.assertEqual(found.strong, tuple(15 * bit for bit in face))
                off = block_facts.mechanics("minecraft:lever",
                                            {**props, "powered": "false"})
                self.assertEqual((off.weak, off.strong),
                                 (block_facts.NO_SIGNAL,) * 2)

    def test_slime_and_honey_are_sticky_and_do_not_stick_to_each_other(self):
        sticky = {name for name, _, record in mechanics_states()
                  if record.sticky}
        self.assertEqual(sticky, {"minecraft:slime_block",
                                  "minecraft:honey_block"})
        self.assertFalse(sticks("minecraft:slime_block", "minecraft:honey_block"))
        self.assertFalse(sticks("minecraft:honey_block", "minecraft:slime_block"))
        self.assertTrue(sticks("minecraft:slime_block", "minecraft:slime_block"))
        self.assertTrue(sticks("minecraft:honey_block", "minecraft:stone"))
        self.assertFalse(sticks("minecraft:stone", "minecraft:stone"))

    def test_obsidian_and_a_chest_stay_put_for_their_own_reasons(self):
        # PistonBaseBlock.isPushable (javap, 26.3), past the world's edges
        # and air (offsets 0-83), asks a piston first, by a branch of its
        # own: an extended one is refused, and a retracted one goes straight
        # to the last test, whatever its push reaction says (84-121). Any
        # other block it refuses by a destroy speed of -1 (122-136), then
        # by its push reaction (137-192): IMMOVEABLE refuses, POPPED
        # returns allowDestroyable, and PUSH returns direction ==
        # connectionDirection: PistonStructureResolver passes its push
        # direction as direction, and as connectionDirection the piston's
        # facing at the block it meets, the push direction further along
        # the line, its opposite behind a sticky block and a side beside
        # one, so it is true only for a block pushed (never one pulled, nor
        # one a sticky block drags). Only PUSH_PULL and IGNORE_ENTITY reach the
        # last test, return !hasBlockEntity() (193) -- so a chest, whose
        # reaction is plain, stays put all the same.
        for piston in ("minecraft:piston", "minecraft:sticky_piston"):
            reactions = {(record.push, record.block_entity, record.unbreakable)
                         for name, _, record in mechanics_states()
                         if name == piston}
            self.assertEqual(reactions, {("IMMOVEABLE", False, False)},
                             f"{piston}: its reaction refuses it, and only the "
                             f"branch of its own moves a retracted one")
        obsidian = block_facts.mechanics("minecraft:obsidian")
        chest = block_facts.mechanics("minecraft:chest")
        bedrock = block_facts.mechanics("minecraft:bedrock")
        self.assertEqual((obsidian.push, obsidian.block_entity,
                          obsidian.unbreakable), ("IMMOVEABLE", False, False))
        self.assertEqual((chest.push, chest.block_entity, chest.unbreakable),
                         ("PUSH_PULL", True, False))
        self.assertEqual((bedrock.push, bedrock.block_entity,
                          bedrock.unbreakable), ("PUSH_PULL", False, True))
        self.assertEqual(block_facts.mechanics(
            "minecraft:magenta_glazed_terracotta").push, "PUSH")
        self.assertEqual(block_facts.PUSH_REACTIONS,
                         fixtures.machine_facts().push_reactions)
        self.assertIn("IMMOVEABLE", block_facts.PUSH_REACTIONS,
                      "the game's spelling, mirrored")
        for name, props, pushed, allowed in (
                ("minecraft:stone", None, False, True),
                ("minecraft:chest", None, True, False),
                ("minecraft:obsidian", None, True, False),
                ("minecraft:bedrock", None, True, False),
                ("minecraft:magenta_glazed_terracotta", None, True, True),
                ("minecraft:magenta_glazed_terracotta", None, False, False),
                ("minecraft:piston", {"extended": "false"}, True, True),
                ("minecraft:sticky_piston", {"extended": "true"}, True, False)):
            with self.subTest(name=name, props=props, pushed=pushed):
                self.assertEqual(pushable(name, props, allow_destroy=True,
                                          pushed=pushed), allowed)

    def test_a_popped_block_is_popped_whatever_it_holds(self):
        # isPushable returns allowDestroy for POPPED (offset 178) and never
        # reaches !hasBlockEntity() (193) for it: a shulker box, a head, a
        # bell, a comparator or a decorated pot, each holding a block
        # entity, is popped by a piston that may destroy, contents and all,
        # where a chest's PUSH_PULL leaves it to the block-entity test.
        popped = {name for name, _, record in mechanics_states()
                  if record.push == "POPPED" and record.block_entity}
        for name in ("minecraft:shulker_box", "minecraft:creeper_head",
                     "minecraft:bell", "minecraft:comparator",
                     "minecraft:decorated_pot", "minecraft:suspicious_sand"):
            with self.subTest(name):
                self.assertIn(name, popped)
                self.assertTrue(pushable(name, allow_destroy=True,
                                         pushed=True),
                                "popped, its block entity never asked")
                self.assertFalse(pushable(name, allow_destroy=False,
                                          pushed=True))
        self.assertEqual(len(popped), 44)
        self.assertEqual({record.push for _, _, record in mechanics_states()
                          if record.block_entity},
                         {"PUSH_PULL", "POPPED", "IMMOVEABLE"},
                         "no PUSH block holds one in 26.3")

    def test_dust_stands_on_glass_and_a_hopper_and_climbs_a_trapdoor(self):
        def dust(name, props=None):
            return block_facts.mechanics(name, props).dust
        self.assertEqual(dust("minecraft:glass"), 1)
        self.assertEqual(dust("minecraft:hopper"), 1,
                         "by name in canSurviveOn, its top not being sturdy")
        self.assertFalse(facts("minecraft:hopper").holds("up"))
        self.assertEqual(dust("minecraft:oak_slab", {"type": "bottom"}), 0)
        self.assertEqual(dust("minecraft:oak_slab", {"type": "top"}), 1)
        self.assertEqual(dust("minecraft:oak_trapdoor",
                              {"half": "bottom", "open": "false"}), 2)
        self.assertEqual(dust("minecraft:oak_trapdoor",
                              {"half": "top", "open": "false"}), 3)

    def test_a_repeater_stands_on_a_hoppers_rim_and_not_on_a_bottom_slab(self):
        # DiodeBlock.canSurviveOn asks isFaceSturdy(UP, RIGID), which a
        # hopper's rim is: the game keeps a repeater or a comparator on a
        # hopper, which a note of the plan's had the other way.
        self.assertEqual(block_facts.mechanics("minecraft:hopper").rigid, True)
        self.assertEqual(block_facts.mechanics(
            "minecraft:oak_slab", {"type": "bottom"}).rigid, False)
        self.assertEqual(block_facts.mechanics("minecraft:oak_fence").rigid,
                         False)

    def test_friction_is_the_decimal_java_prints(self):
        slippery = {name: record.friction for name, _, record in mechanics_states()
                    if record.friction != 0.6}
        self.assertEqual(slippery, {
            "minecraft:ice": 0.98, "minecraft:packed_ice": 0.98,
            "minecraft:frosted_ice": 0.98, "minecraft:blue_ice": 0.989,
            "minecraft:brittle_ice": 0.98, "minecraft:slime_block": 0.8})

    def test_an_unknown_id_is_a_plain_cube_as_facts_has_it(self):
        self.assertEqual(block_facts.mechanics(UNKNOWN),
                         block_facts.CUBE_MECHANICS)
        self.assertEqual(block_facts.mechanics(UNKNOWN), block_facts.mechanics(
            "minecraft:stone"), "the cube is stone's")
        self.assertEqual(block_facts.footing(UNKNOWN), ())
        self.assertIsNone(block_facts.block_entity_of(UNKNOWN))
        self.assertEqual(block_facts.classes_of(UNKNOWN), ())
        self.assertIsNone(block_facts.family_of(UNKNOWN))
        self.assertEqual(block_facts.instrument_of(UNKNOWN), "harp",
                         "the air's, which the game loads it as")
        self.assertEqual(block_facts.instrument_of("minecraft:air"), "harp")
        self.assertFalse(block_facts.known(UNKNOWN))

    def test_the_constants_are_the_games(self):
        constants = fixtures.machine_facts().constants
        self.assertEqual(block_facts.MAX_PUSH_DEPTH,
                         constants["MAX_PUSH_DEPTH"])
        self.assertEqual(block_facts.SIGNAL_MAX, constants["SIGNAL_MAX"])
        self.assertEqual((block_facts.MAX_PUSH_DEPTH, block_facts.SIGNAL_MAX),
                         (12, 15))


@functools.cache
def analog_states() -> tuple:
    """Every state's analog signal in the fixture, expanded once."""
    return tuple(fixtures.block_analog())


class AnalogTests(unittest.TestCase):
    """What a comparator reads of a state where the state alone says --
    the game's ``getAnalogOutputSignal`` asked with no level, so a read of
    the world shows itself as ``WORLD`` -- held to the game state by state,
    and the cases each read off the 26.3 bytecode: a cake by its bites
    (``CakeBlock.getOutputSignal``, ``(7 - bites) * 2``), a composter by its
    level, a respawn anchor by ``getScaledChargeLevel`` (``charges / 4 *
    15``, floored), and a chest, a lectern with a book and a copper bulb by
    the world."""

    def test_every_analog_signal_is_the_games_for_every_state(self):
        wrong = [f"{name}{props}: {block_facts.analog_of(name, props)!r}"
                 for name, props, value in analog_states()
                 if block_facts.analog_of(name, props) != value]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_a_comparator_reads_exactly_the_states_mechanics_says(self):
        wrong = [f"{name}{props}"
                 for (name, props, value), (_, _, record)
                 in zip(analog_states(), mechanics_states())
                 if (value is not None) != record.analog]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_a_cake_and_a_composter_are_read_by_their_state(self):
        analog = block_facts.analog_of
        self.assertEqual([analog("minecraft:cake", {"bites": str(bites)})
                          for bites in range(7)], [14, 12, 10, 8, 6, 4, 2])
        self.assertEqual([analog("minecraft:composter", {"level": str(level)})
                          for level in range(9)], list(range(9)))
        self.assertEqual([analog("minecraft:respawn_anchor",
                                 {"charges": str(charges)})
                          for charges in range(5)], [0, 3, 7, 11, 15])
        self.assertEqual([analog("minecraft:end_portal_frame", {"eye": eye})
                          for eye in ("false", "true")], [0, 15])
        self.assertEqual(analog("minecraft:candle_cake"), 14,
                         "CakeBlock.FULL_CAKE_SIGNAL, whatever its candle")
        self.assertEqual((analog("minecraft:cauldron"),
                          analog("minecraft:lava_cauldron")), (0, 3))
        self.assertEqual([analog("minecraft:water_cauldron",
                                 {"level": str(level)})
                          for level in (1, 2, 3)], [1, 2, 3])

    def test_a_chest_a_book_and_a_bulb_are_read_by_the_world(self):
        analog = block_facts.analog_of
        self.assertEqual(analog("minecraft:chest"), block_facts.WORLD)
        self.assertEqual(analog("minecraft:hopper"), block_facts.WORLD)
        self.assertEqual(analog("minecraft:lectern", {"has_book": "false"}), 0,
                         "no book, and nothing asked of the world")
        self.assertEqual(analog("minecraft:lectern", {"has_book": "true"}),
                         block_facts.WORLD)
        self.assertEqual(analog("minecraft:copper_bulb", {"lit": "true"}),
                         block_facts.WORLD,
                         "it reads its own lit state back out of the level")

    def test_a_block_no_comparator_reads_has_none(self):
        self.assertIsNone(block_facts.analog_of("minecraft:stone"))
        self.assertIsNone(block_facts.analog_of("minecraft:redstone_wire"))
        self.assertIsNone(block_facts.analog_of(UNKNOWN))


class FootingTests(unittest.TestCase):
    """What every state stands on, held to the game state by state, and
    the footings the machines lean on first: dust's, a diode's."""

    def test_every_footing_is_the_games_for_every_state(self):
        wrong = [f"{name}{props}: {block_facts.footing(name, props)!r}"
                 for name, props, footing in footing_states()
                 if block_facts.footing(name, props) != footing]
        self.assertEqual(wrong[:5], [], f"{len(wrong)} disagreements")

    def test_a_bare_id_stands_as_its_default_state_does(self):
        default = {}
        for name, props, footing in footing_states():
            if props == BLOCK_DEFAULTS.get(name, {}):
                default[name] = footing
        wrong = [name for name, footing in sorted(default.items())
                 if block_facts.footing(name) != footing]
        self.assertEqual(wrong[:5], [])

    def test_every_footing_names_sides_and_kinds_there_are(self):
        for name, props, footing in footing_states():
            if isinstance(footing, str):
                self.assertTrue(footing.startswith("unmodeled:")
                                and len(footing) > len("unmodeled:"), name)
                continue
            for side, kind in footing:
                self.assertIn(side, block_facts.FACES, name)
                self.assertIn(kind, block_facts.FOOTING_KINDS, name)

    def test_dust_and_the_diodes_stand_by_their_rules(self):
        wanted = ("minecraft:redstone_wire", "minecraft:repeater",
                  "minecraft:comparator")
        footings: dict = {}
        for name, _, footing in footing_states():
            if name in wanted:
                footings.setdefault(name, set()).add(footing)
        self.assertEqual(footings["minecraft:redstone_wire"],
                         {(("down", "dust"),)})
        self.assertEqual(footings["minecraft:repeater"], {(("down", "rigid"),)})
        self.assertEqual(footings["minecraft:comparator"],
                         {(("down", "rigid"),)})

    def test_the_footings_the_name_lists_knew_are_the_games(self):
        self.assertEqual(block_facts.footing("minecraft:torch"),
                         (("down", "center"),))
        self.assertEqual(block_facts.footing("minecraft:wall_torch",
                                             {"facing": "north"}),
                         (("south", "full"),), "it hangs on the block behind")
        self.assertEqual(block_facts.footing("minecraft:oak_sign"),
                         (("down", "solid"),))
        self.assertEqual(block_facts.footing("minecraft:red_carpet"),
                         (("down", "any"),))
        self.assertEqual(block_facts.footing("minecraft:stone_pressure_plate"),
                         (("down", "rigid_or_center"),))
        self.assertEqual(block_facts.footing("minecraft:poppy"),
                         (("down", "#supports_vegetation"),))
        self.assertEqual(block_facts.footing("minecraft:oak_door",
                                             {"half": "lower"}),
                         (("down", "full"),))
        self.assertEqual(block_facts.footing("minecraft:stone"), ())
        self.assertEqual(block_facts.footing("minecraft:iron_chain"), (),
                         "ChainBlock has no canSurvive")

    def test_what_no_rule_says_is_unmodeled_and_says_why(self):
        # A crop asks the light first; a door's upper half stands on its
        # own lower half, a particular block and no kind of face; farmland
        # breaks under anything solid; and lichen on two faces needs both
        # at once. None is a rule of the kinds here, and none is guessed
        # at.
        self.assertEqual(block_facts.footing("minecraft:wheat"),
                         "unmodeled:it reads getLightEngine")
        self.assertEqual(block_facts.footing("minecraft:oak_door",
                                             {"half": "upper"}),
                         "unmodeled:its down support matches no candidate")
        self.assertEqual(block_facts.footing("minecraft:farmland"),
                         "unmodeled:it breaks beside something to its up")
        self.assertEqual(block_facts.footing(
            "minecraft:glow_lichen", {"down": "true", "up": "true"}),
            "unmodeled:no lone neighbor holds it")

    def test_no_lone_neighbor_holds_two_faces_a_stem_or_no_face(self):
        # Each of these was swept, every state of it, over every state the
        # game has on every side, alone (26.3): none holds it. Glow lichen,
        # resin and sculk vein on two faces or more need every face held at
        # once (MultifaceBlock.canSurvive refuses at the first face that
        # cannot attach, though updateShape drops that face rather than
        # break), and a dripleaf stem needs the block under it and the leaf
        # or stem over it. The three are here besides for their states with
        # no face at all, which nothing holds, and the vine for that state
        # alone: a vine on faces is held by any one of them
        # (VineBlock.canSurvive asks hasFaces of its updated state), and
        # reads "its up support matches no candidate", the first side in
        # FACES order whose holders no kind matches. Every other block that
        # once said so is held by a block the probe now tries -- its own
        # states, and the blocks its classes name or read in a tag -- and
        # says what of it no rule is.
        alone = {name for name, _, footing in footing_states()
                 if footing == "unmodeled:no lone neighbor holds it"}
        self.assertEqual(alone, {
            "minecraft:big_dripleaf_stem", "minecraft:glow_lichen",
            "minecraft:resin_clump", "minecraft:sculk_vein", "minecraft:vine"})
        sides = ("up", "north", "south", "west", "east")
        for name, props, footing in footing_states():
            if name == "minecraft:vine":
                with self.subTest(**props):
                    faced = any(props[side] == "true" for side in sides)
                    self.assertEqual(footing, "unmodeled:its up support "
                                     "matches no candidate" if faced
                                     else "unmodeled:no lone neighbor holds it")

    def test_a_rule_kept_outside_can_survive_is_unmodeled_by_name(self):
        # BaseRailBlock.neighborChanged calls shouldBeRemoved, which also
        # removes an ascending rail without canSupportRigidBlock at its
        # east, west, north or south (javap, 26.3); BellBlock's updateShape
        # moves a bell between two walls to the wall left standing
        # (SINGLE_WALL) rather than breaking it; and NetherPortalBlock's
        # returns air unless PortalShape.findAnyShape finds a complete frame
        # (offsets 43-93), though its canSurvive keeps it anywhere. The
        # probe reads each premise out of the bytecode on every run, and
        # asks the bell and the portal through its cells besides.
        rail = ("unmodeled:BaseRailBlock.neighborChanged also removes it "
                "without a rigid top on the side it climbs to")
        bell = ("unmodeled:BellBlock.updateShape moves it to its other wall "
                "rather than breaking it")
        portal = ("unmodeled:NetherPortalBlock.updateShape removes it without "
                  "a complete frame")
        for axis in ("x", "z"):
            self.assertEqual(block_facts.footing("minecraft:nether_portal",
                                                 {"axis": axis}), portal)
        for name, props, footing in footing_states():
            if name.endswith("rail") and "shape" in props:
                with self.subTest(name=name, **props):
                    self.assertEqual(
                        footing, rail if props["shape"].startswith("ascending_")
                        else (("down", "rigid"),))
            elif name == "minecraft:bell":
                with self.subTest(name=name, **props):
                    if props["attachment"] == "double_wall":
                        self.assertEqual(footing, bell)
                    else:
                        self.assertIsInstance(footing, tuple)

    def test_every_footing_kind_is_the_fixtures(self):
        tags = fixtures.block_tags()
        kinds = {kind for _, _, footing in footing_states()
                 if isinstance(footing, tuple) for _, kind in footing}
        self.assertLessEqual(kinds, set(block_facts.FOOTING_KINDS))
        for kind in block_facts.FOOTING_KINDS:
            if kind.startswith("#"):
                self.assertIn(kind[1:], tags, f"{kind}: a tag not vendored")


class PerBlockMachineTests(unittest.TestCase):
    """Per block, what it holds, the instrument it sounds and its classes,
    and which classes read a signal, held to the fixture block by block."""

    @classmethod
    def setUpClass(cls):
        cls.machine = fixtures.machine_facts()
        cls.names = sorted({name for name, _, _ in states()})

    def test_every_block_entity_is_the_games(self):
        found = {name: block_facts.block_entity_of(name) for name in self.names}
        self.assertEqual({name: entity for name, entity in found.items()
                          if entity is not None}, self.machine.block_entities)
        holds = {name for name, _, record in mechanics_states()
                 if record.block_entity}
        self.assertEqual(holds, set(self.machine.block_entities))
        self.assertEqual(block_facts.block_entity_of("minecraft:hopper"),
                         ("minecraft:hopper", 5))
        self.assertEqual(block_facts.block_entity_of("minecraft:chest"),
                         ("minecraft:chest", 27))
        self.assertEqual(block_facts.block_entity_of("minecraft:lectern"),
                         ("minecraft:lectern", -1), "no container")
        self.assertIsNone(block_facts.block_entity_of("minecraft:stone"))
        # The two the probe cannot make one of are read off the class their
        # type is declared to make (javap, 26.3): VaultBlockEntity and
        # PistonMovingBlockEntity each extend BlockEntity, which implements
        # no Container, so neither has slots -- and nothing is unknown.
        self.assertEqual(block_facts.block_entity_of("minecraft:vault"),
                         ("minecraft:vault", -1))
        self.assertEqual(block_facts.block_entity_of("minecraft:moving_piston"),
                         ("minecraft:piston", -1))
        self.assertEqual(block_facts._SLOTS_UNKNOWN,
                         self.machine.slots_unknown)
        self.assertEqual(block_facts._SLOTS_UNKNOWN, {})

    def test_every_instrument_is_the_games(self):
        wrong = [name for name in self.names
                 if block_facts.instrument_of(name)
                 != self.machine.instruments[name]
                 or block_facts.works_above_note_block(name)
                 != (self.machine.instruments[name]
                     in self.machine.above_note_block)]
        self.assertEqual(wrong, [])
        self.assertEqual(block_facts.instrument_of("minecraft:stone"),
                         "basedrum")
        self.assertEqual(block_facts.instrument_of("minecraft:gold_block"),
                         "bell")
        self.assertTrue(block_facts.works_above_note_block(
            "minecraft:zombie_head"))
        self.assertFalse(block_facts.works_above_note_block("minecraft:stone"))

    def test_every_class_chain_and_family_is_the_games(self):
        readers = {name.rpartition(".")[2].rpartition("$")[2]
                   for name in self.machine.signal_readers}
        wrong = []
        for name in self.names:
            chain = self.machine.classes[name]
            family = next((simple for simple in chain if simple in readers),
                          None)
            if (block_facts.classes_of(name) != chain
                    or block_facts.family_of(name) != family):
                wrong.append(name)
        self.assertEqual(wrong, [])
        self.assertEqual(block_facts.SIGNAL_READERS,
                         self.machine.signal_readers)
        self.assertEqual(block_facts.classes_of("minecraft:repeater"),
                         ("RepeaterBlock", "DiodeBlock",
                          "HorizontalDirectionalBlock"))
        self.assertEqual(block_facts.family_of("minecraft:repeater"),
                         "DiodeBlock")
        self.assertEqual(block_facts.family_of("minecraft:comparator"),
                         "DiodeBlock")
        self.assertEqual(block_facts.family_of("minecraft:redstone_wire"),
                         "RedstoneWireBlock")
        self.assertEqual(block_facts.family_of("minecraft:sticky_piston"),
                         "PistonBaseBlock")
        self.assertIsNone(block_facts.family_of("minecraft:stone"))
        self.assertEqual(block_facts.classes_of("minecraft:stone"), ())

    def test_a_class_that_only_gives_a_signal_reads_none(self):
        # A reader calls one of SignalGetter's propagation methods on a
        # getter, a Level among them. An observer, a sculk sensor and a
        # trapped chest call only a block state's getSignal, from their
        # own getDirectSignal, to give the signal they give: they are no
        # readers, and neither is GameTestHelper, which asks one in a
        # test's assertion. What is left is the foundations design's
        # finding 7, found again: 24 blocks, the calibrated sensor's
        # VibrationUser and the sulfur cube, with SignalGetter itself.
        readers = {name.rpartition(".")[2] for name in block_facts.SIGNAL_READERS}
        self.assertEqual(readers, {
            "AbstractSkullBlock", "BaseRailBlock", "BellBlock",
            "BigDripleafBlock", "CommandBlock", "CopperBulbBlock",
            "CrafterBlock", "DiodeBlock", "DispenserBlock", "DoorBlock",
            "FenceGateBlock", "HopperBlock", "NoteBlock", "PoweredRailBlock",
            "RedstoneLampBlock", "RedstoneTorchBlock",
            "RedstoneWallTorchBlock", "RedstoneWireBlock", "ShelfBlock",
            "StructureBlock", "TestBlock", "TntBlock", "TrapDoorBlock",
            "PistonBaseBlock", "CalibratedSculkSensorBlockEntity$VibrationUser",
            "SulfurCube", "SignalGetter"})
        for name in ("minecraft:observer", "minecraft:sculk_sensor",
                     "minecraft:calibrated_sculk_sensor",
                     "minecraft:trapped_chest", "minecraft:lever"):
            with self.subTest(name):
                self.assertIsNone(block_facts.family_of(name))


class FixtureReadingTests(unittest.TestCase):
    """``fixtures.block_shapes`` expands a content of the file once, and
    hands every call its states afresh: what one caller does to a state's
    properties is nothing the next one reads, and a file rewritten at the
    same path -- the probe reading back what it has just written -- is read
    as it now is. Each is held to the expansion uncached, over a few of
    the fixture's blocks, so as not to expand the whole of it again."""

    KEEP = (("minecraft:water", "minecraft:redstone_wire"),
            ("minecraft:water", "minecraft:lava"))

    def written(self, path, names):
        """``path`` rewritten as the fixture holding only ``names``, and the
        states the uncached expansion reads out of it."""
        with open(fixtures.FIXTURE_BLOCK_SHAPES, encoding="utf-8") as handle:
            document = json.load(handle)
        document["blocks"] = {name: document["blocks"][name] for name in names}
        raw = json.dumps(document).encode("utf-8")
        with open(path, "wb") as handle:
            handle.write(raw)
        return list(fixtures._expand(raw))

    def assertStates(self, found, expected):
        self.assertEqual(len(found), len(expected))
        for index, (got, want) in enumerate(zip(found, expected)):
            if got != want:
                self.fail(f"state {index}: {got} != {want}")

    def test_every_call_reads_the_file_as_it_is_now(self):
        directory = tempfile.mkdtemp(prefix="block-shapes-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "block_shapes.json")
        first_names, second_names = self.KEEP
        expected = self.written(path, first_names)
        self.assertTrue(any(props for _, props, _ in expected))
        first = list(block_shapes(path))
        self.assertStates(first, expected)
        for _, props, _ in first:
            props["meddled"] = "true"
            props.pop("level", None)
        self.assertStates(list(block_shapes(path)), expected)
        rewritten = self.written(path, second_names)
        self.assertNotEqual(rewritten, expected)
        self.assertStates(list(block_shapes(path)), rewritten)


if __name__ == "__main__":
    unittest.main()
