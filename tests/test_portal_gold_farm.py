"""PortalGoldFarm, the later track's group 17's gold farm (DESIGN.md section
4.2): a lit portal over a sheet of water, a turtle egg that draws the
zombified piglins it makes off its beam, and a fall that kills them over a
row of hoppers.

* the race and its captures, built from nothing captured: a subset of the
  farm's own cells and states, its flows left open, seven a lane, one tiling
  at every count and one unit for the farm at any width and its twin;
* the rule as a value: its cells held to the prototype the design ran at 2
  and 4 wide and its review at 21, copied here; its frame, port, net,
  volume, catches, hoppers among them, and quarry; one tiling text at every
  width; its twin apart and every digest apart in all eight frames; the
  width and casing refusals, each in its own words; and its cases compiled
  through the probe, every one legal outside the bench;
* the egg within the reach of the game's own search, looped here as
  ``MoveToBlockGoal.findNearestBlock`` loops it, of every cell of the beam
  and of the sheet at 21 wide, with two cells of air over it;
* what the game is asked: every scenario held step for step to the design,
  written out here and never through the rule's helpers;
* standing in the stone scene: ``survey.settled``, ``contained`` and
  ``unsupported`` find nothing, and no cell of the claim is one a monster
  spawns in; and written by ``Builder.machine`` at ``proof="static"`` in
  another casing.

Every circuit holding a flow is made with ``captured.UNITS`` patched to
:func:`table`, the race as the design expects the game to settle it, since
the shipped table is the game's and is never read here. Nothing here starts
the game.
"""

from __future__ import annotations

import copy
import importlib
import math
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import captured, goldfarm  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Net, Port)
from heaton_voxel.craft.build.machines.goldfarm import (  # noqa: E402
    PortalGoldFarm)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Grow, Holds, Plan, Present, Scenario, Snapshot, Spawn,
    Stand, Unchanged, Wait, Wake)
from heaton_voxel.craft.errors import IllegalBlock  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    contained, settled, spawnable, unsupported)
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

DV = 5141
STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
OBSIDIAN = "minecraft:obsidian"
GLOW = "minecraft:glowstone"
GLASS = "minecraft:glass"
EGG = "minecraft:turtle_egg[eggs=1,hatch=0]"
PORTAL = "minecraft:nether_portal[axis=x]"
HOPPER = "minecraft:hopper[enabled=true,facing=east]"
CHEST = "minecraft:chest[facing=east,type=single,waterlogged=false]"
SOURCE = "minecraft:water[level=0]"
PIGLIN, CHICKEN = "minecraft:zombified_piglin", "minecraft:chicken"
NUGGET, FLESH = "minecraft:gold_nugget", "minecraft:rotten_flesh"

#: The widths the game runs.
WIDTHS = (2, 3, 4, 21)


def box(low, high) -> set:
    return {(x, y, z) for x in range(low[0], high[0] + 1)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)}


def flows(width: int, drop: int = 25) -> dict:
    """The sheet's flows: level 1 beside each source, one more a cell on."""
    return {(x, drop, z): f"minecraft:water[level={z - 1}]"
            for x in range(width) for z in range(2, 9)}


def table() -> dict:
    """The captured table the tests hand the parts: the race's unit, keyed
    by the layout digest of its one lane, which needs nothing captured to
    build."""
    return {PortalGoldFarm.race(1).layout_digest(): (
        "PortalGoldFarm", (1, 0, 0), (1, 2, 3), flows(1))}


def prototype(width: int, drop: int = 25, casing: str = STONE) -> dict:
    """The farm the design's review laid, ``review-design/proto/cases/
    r2.py``'s own table, copied: ``p1.py``'s with its egg in column 0 and
    its lamps in the slot's far wall."""
    air = (box((0, 1, 9), (width - 1, drop + 3, 9))
           | box((0, drop, 1), (width - 1, drop + 3, 8)))
    portal = box((0, drop + 2, 0), (width - 1, drop + 22, 0))
    niche = {(0, drop + 2, 10), (0, drop + 3, 10)}
    egg = (0, drop + 1, 10)
    frame = {(x, y, 0) for x in range(-1, width + 1)
             for y in (drop + 1, drop + 23)}
    frame |= {(x, y, 0) for x in (-1, width)
              for y in range(drop + 2, drop + 23)}
    hoppers = {(x, 0, 9) for x in range(width)}
    chest = (width, 0, 9)
    special = hoppers | {chest} | frame | portal | {egg} | niche
    solid = {(width, 1, 9)}
    for x, y, z in air | hoppers | portal | niche | {egg}:
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1),
                  (0, 0, -1)):
            cell = (x + d[0], y + d[1], z + d[2])
            if cell not in air and cell not in special:
                solid.add(cell)
    found = dict.fromkeys(solid, casing)
    found[(width, 1, 9)] = GLASS
    found.update({(x, 1, 10): GLOW for x in range(width)})
    found.update(dict.fromkeys(frame, OBSIDIAN))
    found.update(dict.fromkeys(portal, PORTAL))
    found.update(dict.fromkeys(hoppers, HOPPER))
    found.update({chest: CHEST, egg: EGG})
    found.update({(x, drop, 1): SOURCE for x in range(width)})
    return {**found, **flows(width, drop)}


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


#: Each circuit once a module: :func:`farm`.
_FARMS: dict = {}


def farm(width: int, *, twin: bool = False):
    """The farm's circuit at ``width``, or its twin's, built once a module.
    To be called with :func:`table` patched in."""
    key = (width, twin)
    if key not in _FARMS:
        rule = PortalGoldFarm(width)
        _FARMS[key] = rule.twin() if twin else rule.circuit()
    return _FARMS[key]


class RaceTests(unittest.TestCase):
    """The sheet alone the game settles, built with no captured table at
    all."""

    def test_it_and_its_captures_build_from_nothing_captured(self):
        with mock.patch.object(captured, "UNITS", {}):
            races = [PortalGoldFarm.race(lanes) for lanes in (1, 2, 3)]
            captures = PortalGoldFarm.captures()
            for make in (PortalGoldFarm.circuit, PortalGoldFarm.twin):
                with self.assertRaises(NBTError) as refused:
                    make(PortalGoldFarm(5, ANDESITE))
                self.assertIn("--family captures", str(refused.exception))
        self.assertEqual([case[0] for case in captures], [
            f"portal_gold_farm_race_{lanes}" for lanes in (1, 2, 3)])
        self.assertEqual([case[1] for case in captures], races)
        for lanes, (_, _, scenarios, expect) in zip((1, 2, 3), captures):
            self.assertEqual(expect, "pass")
            self.assertEqual(scenarios, (Scenario("capture", (
                Wake(settle=120, changes=7 * lanes), Snapshot("settled"),
                Wake(settle=40), Unchanged("settled", name="rewoken"))),))
        self.assertEqual(PortalGoldFarm.unit(), races[0].layout_digest())

    def test_it_is_a_subset_of_the_farms_own_cells(self):
        for lanes in (2, 3, 21):
            laid = said(PortalGoldFarm.race(lanes))
            whole = canonical(prototype(lanes))
            with self.subTest(lanes=lanes):
                self.assertEqual({c: whole.get(c) for c in laid}, laid)
                self.assertEqual(sum(text == SOURCE
                                     for text in laid.values()), lanes)

    def test_its_water_is_bounded_but_at_the_slot(self):
        for lanes in (1, 3):
            race = PortalGoldFarm.race(lanes)
            wet = set(flows(lanes)) | {(x, 25, 1) for x in range(lanes)}
            opened = set()
            for x, y, z in wet:
                self.assertEqual(race.blocks[(x, y - 1, z)].name, STONE)
                for near in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1),
                             (x, y, z + 1)):
                    if near not in wet and near not in race.blocks:
                        opened.add(((x, y, z), near))
            self.assertEqual(opened, {((x, 25, 8), (x, 25, 9))
                                      for x in range(lanes)})
            volume = dict(race.volume)
            self.assertEqual({c for c, kind in volume.items()
                              if kind == "flow"}, set(flows(lanes)))
            self.assertEqual({c for c, kind in volume.items()
                              if kind == "clear"},
                             box((0, 24, 9), (lanes - 1, 25, 9)))

    def test_it_is_one_tiling_of_one_lane(self):
        races = [PortalGoldFarm.race(lanes) for lanes in (1, 2, 3)]
        self.assertEqual(len({race.tiling_digest() for race in races}), 1)
        self.assertEqual([race.tiles.count for race in races], [1, 2, 3])
        for race in races:
            self.assertEqual(race.tiles.step, (1, 0, 0))
            self.assertLessEqual(set(flows(1)), set(race.tiles.unit))

    def test_its_captures_compile_through_the_probe(self):
        for name, circuit, scenarios, expect in PortalGoldFarm.captures():
            cases = pm.compile_circuit_cases(
                name, pm.CAPTURES, circuit, scenarios, expect=expect,
                data_version=DV)
            with self.subTest(case=name):
                self.assertEqual(len(cases), 8)
                self.assertFalse(any(case.positional for case in cases))

    def test_its_lanes_are_held(self):
        for lanes in (0, 22):
            with self.assertRaises(NBTError):
                PortalGoldFarm.race(lanes)
        for lanes in (True, 1.0, "2"):
            with self.assertRaises(TypeError):
                PortalGoldFarm.race(lanes)


class Captured(unittest.TestCase):
    """A test with :func:`table` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)


class RuleTests(Captured):

    def test_it_lays_the_design_table(self):
        for width in WIDTHS:
            made = farm(width)
            with self.subTest(width=width):
                self.assertEqual(said(made), canonical(prototype(width)))
                self.assertEqual(made.bounds(),
                                 ((-1, -1, -1), (width, 48, 11)))
        self.assertEqual((len(farm(2).blocks), len(farm(21).blocks)),
                         (459, 3176))
        self.assertEqual((PortalGoldFarm.HEIGHT, PortalGoldFarm.DROP,
                          PortalGoldFarm.TWIN_DROP), (21, 25, 23))
        self.assertEqual(PortalGoldFarm.WIDTHS, WIDTHS)
        self.assertEqual(PortalGoldFarm().width, 21)

    def test_the_twin_is_two_lower_at_two_wide_whatever_the_width(self):
        twin = farm(2, twin=True)
        self.assertEqual(said(twin), canonical(prototype(2, 23)))
        self.assertEqual(twin.bounds(), ((-1, -1, -1), (2, 46, 11)))
        self.assertIsNone(twin.tiles)
        self.assertEqual(PortalGoldFarm(4).twin(), twin)

    def test_the_fall_kills_a_piglin_and_the_twins_leaves_it_one(self):
        # LivingEntity.calculateFallDamage (javap 26.4.1): floor(fall +
        # 1e-6 - 3), from the bed's top to a hopper's rim, or to the floor
        # of its bowl, 5/16 under it.
        for made, blocks, damage in ((farm(2), 24, 21),
                                     (farm(2, twin=True), 22, 19)):
            sheet = min(y for (_, y, _), state in made.blocks.items()
                        if state.name == "minecraft:water")
            rim = 1 + max(y for (_, y, _), state in made.blocks.items()
                          if state.name == "minecraft:hopper")
            with self.subTest(blocks=blocks):
                self.assertEqual(sheet - rim, blocks)
                for fall in (blocks, blocks + 5 / 16):
                    self.assertEqual(math.floor(fall + 1e-6 - 3), damage)
        self.assertIn("fall 24 blocks", PortalGoldFarm().describe())

    def test_its_flows_and_portal_are_parts(self):
        for made, width, drop in ((farm(3), 3, 25),
                                  (farm(2, twin=True), 2, 23)):
            kinds: dict = {}
            for part in made.parts:
                kinds.setdefault(part.kind, {})[part.at] = part
            with self.subTest(drop=drop):
                self.assertEqual(set(kinds["portal"]), box(
                    (0, drop + 2, 0), (width - 1, drop + 22, 0)))
                self.assertEqual(set(kinds["stream"]),
                                 set(flows(width, drop)))
                for (_, _, z), part in kinds["stream"].items():
                    self.assertEqual(
                        (part.intent["unit"], tuple(part.intent["cell"])),
                        (PortalGoldFarm.unit(), (0, 25, z)))

    def test_a_portal_with_a_hole_in_its_frame_is_refused(self):
        # What holds the frame is the circuit's own check, and it is asked.
        with mock.patch.object(goldfarm, "_OBSIDIAN", STONE):
            with self.assertRaisesRegex(NBTError, "of its frame holds"):
                PortalGoldFarm(5).circuit()

    def test_its_port_net_catches_and_quarry(self):
        for width in WIDTHS:
            made = farm(width)
            hoppers = {(x, 0, 9) for x in range(width)}
            with self.subTest(width=width):
                self.assertEqual(list(made.ports.values()), [
                    Port("loot", (width, 0, 9), "east", HAND,
                         stand=(width + 1, -1, 9))])
                (net,) = made.nets
                self.assertEqual(
                    (net.kind, set(net.sources), net.sinks),
                    ("items", hoppers, ((width, 0, 9),)))
                self.assertIsInstance(net, Net)
                self.assertEqual((made.strokes, made.flights, made.needs,
                                  dict(made.pens), made.summons),
                                 ((), (), (), {}, ()))
                self.assertLessEqual(hoppers, set(made.catches))
                self.assertEqual(
                    set(made.catches),
                    box((0, 27, 0), (width - 1, 47, 0))
                    | box((0, 25, 1), (width - 1, 28, 8))
                    | box((0, 1, 9), (width - 1, 28, 9)) | hoppers)
                self.assertEqual(made.quarry, (PIGLIN, CHICKEN))
                rule = PortalGoldFarm(width)
                self.assertEqual(rule.chest, (width, 0, 9))
                self.assertEqual(rule.chest_stand, (width + 1, -1, 9))
                self.assertEqual(set(rule.hoppers), hoppers)
                self.assertEqual(rule.far_corner, (width - 1, 27, 0))
                self.assertEqual(set(rule.portal),
                                 box((0, 27, 0), (width - 1, 47, 0)))

    def test_what_it_keeps_clear(self):
        for width in (2, 21):
            wet = set(flows(width)) | {(x, 25, 1) for x in range(width)}
            self.assertEqual(
                dict(farm(width).volume),
                dict.fromkeys((box((0, 25, 1), (width - 1, 28, 8)) - wet)
                              | box((0, 1, 9), (width - 1, 28, 9))
                              | {(0, 27, 10), (0, 28, 10)}, "clear"))

    def test_it_is_one_tiling_text_at_every_width(self):
        made = {width: PortalGoldFarm(width).circuit()
                for width in range(2, 22)}
        self.assertEqual(len({c.tiling_digest() for c in made.values()}), 1)
        for width, circuit in made.items():
            self.assertEqual((circuit.tiles.count, circuit.tiles.step),
                             (width - 1, (1, 0, 0)))
            # Lane 0, with the egg, is the head's, and the chest the tail's.
            self.assertEqual({c[0] for c in circuit.tiles.unit}, {1})
            self.assertEqual({c[0] for c in circuit.tiles.tail}, {width})
        self.assertNotEqual(
            PortalGoldFarm(3, ANDESITE).circuit().tiling_digest(),
            made[3].tiling_digest())

    def test_eight_frames_and_every_digest_apart(self):
        circuits = [farm(width) for width in WIDTHS] + [farm(2, twin=True)]
        self.assertEqual(len({c.layout_digest() for c in circuits}), 5)
        placed = set()
        for circuit in circuits:
            for facing, mirrored in FRAMES:
                turned = circuit.turned(
                    Frame((0, 0, 0), facing, mirrored=mirrored))
                self.assertEqual(turned.layout_digest(),
                                 circuit.layout_digest())
                placed.add(turned.placed_digest())
        self.assertEqual(len(placed), 5 * 8)

    def test_a_width_the_game_keeps_no_portal_of_is_refused(self):
        for width in (1, 22, 0, -3):
            with self.subTest(width=width):
                with self.assertRaisesRegex(NBTError, "2 to 21 wide"):
                    PortalGoldFarm(width)
        for width in (True, 2.0, "2", None):
            with self.subTest(width=width):
                with self.assertRaises(TypeError):
                    PortalGoldFarm(width)
        for width in (2, 21):
            self.assertEqual(PortalGoldFarm(width).width, width)

    def test_casing_refusals_each_in_its_own_words(self):
        words = {"minecraft:sand": "it falls",
                 "minecraft:red_sand": "it falls",
                 "minecraft:gravel": "it falls",
                 "minecraft:obsidian": "a portal's frame is made of",
                 "minecraft:soul_sand": "bubble column tags",
                 "minecraft:magma_block": "bubble column tags",
                 "minecraft:mud": "does not close every face",
                 "minecraft:stone_slab": "does not close every face",
                 "minecraft:waxed_copper_grate": "waterlogged property",
                 "minecraft:blue_ice": "turns water to brittle ice",
                 "minecraft:brittle_ice": "brittle ice cracks",
                 "minecraft:redstone_block": "a signal of its own"}
        for casing, why in words.items():
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    PortalGoldFarm(2, casing)
                self.assertIn("PortalGoldFarm refuses casing=",
                              str(caught.exception))
                self.assertIn(why, str(caught.exception))
        for casing in (None, Mix([(STONE, 1), (ANDESITE, 1)]),
                       Material(STONE), 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    PortalGoldFarm(2, casing)
        with self.assertRaises(IllegalBlock):
            PortalGoldFarm(2, "minecraft:stoned")
        self.assertEqual(said(PortalGoldFarm(3, ANDESITE).circuit()),
                         canonical(prototype(3, casing=ANDESITE)))

    def test_a_value(self):
        rule = PortalGoldFarm(4)
        self.assertEqual(rule, PortalGoldFarm(4, STONE))
        self.assertNotEqual(rule, PortalGoldFarm(5))
        self.assertNotEqual(rule, PortalGoldFarm(4, ANDESITE))
        self.assertEqual(hash(rule), hash(PortalGoldFarm(4, STONE)))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.width = 5
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertEqual(goldfarm.__all__, ["PortalGoldFarm"])

    def test_the_rate_is_the_games_arithmetic(self):
        # 441 cells, one in 1,000 ticks of one in 4,096 a game tick.
        self.assertEqual(PortalGoldFarm().interval(1), 9288)
        self.assertEqual(PortalGoldFarm().interval(), 3096)
        self.assertEqual(PortalGoldFarm(2).interval(1), 97524)
        for speed in (0, -1):
            with self.assertRaises(NBTError):
                PortalGoldFarm().interval(speed)
        for speed in (True, 1.5):
            with self.assertRaises(TypeError):
                PortalGoldFarm().interval(speed)

    def test_what_it_says(self):
        text = PortalGoldFarm().describe()
        for words in ("21 wide and 21 high", "overworld alone",
                      "9,290 game ticks at random_tick_speed 1",
                      "3,100 at 3", "difficulty at normal", "never an ingot",
                      "riding a chicken", "more than 20 health",
                      "mob_griefing", "128 blocks", "goes to the nether"):
            self.assertIn(words, text)
        self.assertIn("48,760 game ticks", PortalGoldFarm(4).describe())
        use = PortalGoldFarm().use()
        self.assertNotIn("\n", use)
        for words in ("overworld", "9,290", "3,100", "leave the walls shut"):
            self.assertIn(words, use)


def sought(at) -> set:
    """Every cell a mob whose block is ``at`` asks about on its way to an
    egg, looped as ``MoveToBlockGoal.findNearestBlock`` loops it (javap
    26.4.1) at the search range 24 and the vertical range 3 of ``Zombie``'s
    ``ZombieAttackTurtleEggGoal``."""
    found = set()
    k = 0
    while k <= 3:
        for ring in range(24):
            i = 0
            while i <= ring:
                j = ring if -ring < i < ring else 0
                while j <= ring:
                    found.add((at[0] + i, at[1] + k - 1, at[2] + j))
                    j = -j if j > 0 else 1 - j
                i = -i if i > 0 else 1 - i
        k = -k if k > 0 else 1 - k
    return found


class LureTests(Captured):

    def test_the_search_reaches_23_across_and_from_4_under_to_2_over(self):
        self.assertEqual(sought((0, 0, 0)), box((-23, -4, -23), (23, 2, 23)))

    def test_the_egg_is_found_from_every_cell_of_the_beam_and_the_sheet(self):
        made = farm(21)
        (egg,) = [cell for cell, state in made.blocks.items()
                  if state.name == "minecraft:turtle_egg"]
        self.assertEqual(egg, PortalGoldFarm.EGG)
        self.assertEqual(made.blocks[PortalGoldFarm.PERCH].name, STONE)
        # RemoveBlockGoal's target: air twice over it.
        for up in (1, 2):
            self.assertEqual(
                made.volume[(egg[0], egg[1] + up, egg[2])], "clear")
        beam = {(x, 27, 0) for x in range(21)}
        for cell in beam:
            self.assertEqual(made.blocks[cell].name,
                             "minecraft:nether_portal")
        for cell in beam | box((0, 25, 1), (20, 25, 8)):
            self.assertIn(egg, sought(cell), cell)
        # The check can fail: from under the hoppers' slot nothing is found.
        self.assertNotIn(egg, sought((0, 20, 9)))
        self.assertNotIn(egg, sought((24, 27, 0)))


def drops() -> Plan:
    return Plan(leaves=("minecraft:item", "minecraft:experience_orb"))


def falls(drop: int) -> Scenario:
    """DESIGN.md 4.2's ``falls``, written out here."""
    pig = '{id:"minecraft:zombified_piglin",PersistenceRequired:1b}'
    whole = ((-1, -1, -1), (2, drop + 23, 11))
    return Scenario("falls", (
        Wake(),
        Spawn("p0", (0, drop, 1), pig, count=6, free_will=False),
        Spawn("p1", (1, drop, 3), pig, count=6, free_will=False),
        Spawn("p2", (0, drop, 5), pig, count=6, free_will=False),
        Spawn("p3", (1, drop, 8), pig, count=6, free_will=False),
        Present(PIGLIN, *whole, count=0, within=600, name="dead"),
        Snapshot("left", entities=True, nbt=("Health",)),
        Wait(200),
        Holds((2, 0, 9), NUGGET, at_least=1, name="gold"),
        Holds((2, 0, 9), FLESH, at_least=1, name="flesh")), plan=drops())


def walks(width: int, columns) -> Scenario:
    pig = ('{id:"minecraft:zombified_piglin",PersistenceRequired:1b,'
           'PortalCooldown:300}')
    return Scenario("walks", (Snapshot("rest"), Wake()) + tuple(
        Spawn(f"p{i}", (x, 27, 0), pig) for i, x in enumerate(columns)) + (
        Present(PIGLIN, (-1, -1, -1), (width, 48, 11), count=0, within=3000,
                name="dead"),
        Unchanged("rest", name="as_it_was")), plan=drops())


def spawns(width: int, ticks: int) -> Scenario:
    return Scenario("spawns", (
        Stand((0, 30, 5)), Wake(),
        Grow((0, 27, 0), (width - 1, 47, 0), ticks), Wait(1200),
        Present(PIGLIN, (-1, -1, -1), (width, 48, 11), at_most=2,
                name="few"),
        Holds((width, 0, 9), NUGGET, at_least=1, name="gold")),
        plan=Plan(environment="noon_spawn", leaves=(
            PIGLIN, CHICKEN, "minecraft:item", "minecraft:experience_orb",
            "minecraft:bat", "minecraft:slime")))


class ScenarioTests(Captured):
    """What the game is asked, held step for step to the design: a weakened
    scenario passes the game too, and would be vendored as the proof."""

    def test_each_scenario_is_the_designs(self):
        want = {
            2: (falls(25), walks(2, (1, 0, 1, 0, 1, 0)), spawns(2, 600)),
            3: (spawns(3, 400),),
            4: (spawns(4, 300),),
            21: (walks(21, (20, 19, 18, 20, 19, 18)), spawns(21, 60))}
        for width, scenarios in want.items():
            found = PortalGoldFarm(width).scenarios()
            self.assertEqual([s.name for s in found],
                             [s.name for s in scenarios])
            for scenario, wanted in zip(found, scenarios):
                with self.subTest(width=width, scenario=scenario.name):
                    self.assertEqual(scenario.steps, wanted.steps)
                    self.assertEqual(scenario.plan, wanted.plan)
        self.assertEqual([s.name for s in PortalGoldFarm(10).scenarios()],
                         ["walks", "spawns"])

    def test_walks_starts_in_the_columns_furthest_from_the_egg(self):
        for width, columns in ((2, [0, 0, 0, 1, 1, 1]),
                               (21, [18, 18, 19, 19, 20, 20])):
            (scenario,) = [s for s in PortalGoldFarm(width).scenarios()
                           if s.name == "walks"]
            self.assertEqual(sorted(
                step.at[0] for step in scenario.steps
                if isinstance(step, Spawn)), columns)

    def test_the_twin_is_asked_falls_on_its_own_sheet(self):
        self.assertEqual(PortalGoldFarm(2).twin_scenarios(), (falls(23),))
        self.assertNotEqual(falls(23), falls(25))

    def test_the_player_of_spawns_stands_on_the_rooms_roof(self):
        for width in WIDTHS:
            made = farm(width)
            self.assertEqual(made.blocks[(0, 29, 5)].name, STONE)
            for up in (30, 31):
                self.assertNotIn((0, up, 5), made.blocks)

    def test_no_scenario_is_a_stage(self):
        self.assertFalse(hasattr(PortalGoldFarm, "stages"))

    def test_its_cases_compile_and_are_legal_outside_the_bench(self):
        cases = []
        for width in WIDTHS:
            for name, circuit, scenarios, expect in (
                    PortalGoldFarm(width).cases()):
                cases += pm.compile_circuit_cases(
                    name, "portals", circuit, scenarios, expect=expect,
                    data_version=DV)
        count: dict = {}
        for case in cases:
            key = (case.rule, case.local.name, case.expect)
            count[key] = count.get(key, 0) + 1
        self.assertEqual(count, dict.fromkeys((
            ("portal_gold_farm_2", "falls", "pass"),
            ("portal_gold_farm_2", "walks", "pass"),
            ("portal_gold_farm_2", "spawns", "pass"),
            ("portal_gold_farm_2_twin", "falls", "fail"),
            ("portal_gold_farm_3", "spawns", "pass"),
            ("portal_gold_farm_4", "spawns", "pass"),
            ("portal_gold_farm_21", "walks", "pass"),
            ("portal_gold_farm_21", "spawns", "pass")), 8))
        self.assertEqual(len(cases), 64)
        self.assertFalse(any(case.positional for case in cases))
        self.assertEqual(pm.stage_faults(cases), [])
        for case in cases:
            self.assertEqual(pm.runnable_faults(case, DV, repeats=5), [],
                             case.id)


#: Two frames the standing checks are made in: as designed, and turned and
#: mirrored both.
TWO = (Frame((8, FLOOR, 8), "south"),
       Frame((12, FLOOR, 8), "west", mirrored=True))


class StandingTests(MachineSceneCase):
    """The placed farm laid over the stone scene as a plan, nothing
    written."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)
        _, self.save = self.scene()

    def plans(self):
        for frame in TWO:
            for made in (farm(2), farm(2, twin=True), farm(21)):
                yield made.turned(frame)

    def corners(self, circuit) -> tuple:
        low, high = circuit.box()
        return (tuple(c - 1 for c in low), tuple(c + 1 for c in high))

    def test_its_water_is_settled_and_held(self):
        for made in self.plans():
            cells = made.world_cells()
            with self.subTest(made=made):
                self.assertEqual(settled(self.save, cells), [])
                found = contained(self.save, cells)
                self.assertEqual((found.leaks, found.standing), ([], []))

    def test_a_flow_off_its_level_and_a_wall_out_are_named(self):
        made = farm(2).turned(TWO[0])
        cells = dict(made.world_cells())
        cells[made.world_cell((1, 25, 4))] = BlockState.parse(
            "minecraft:water[level=2]")
        self.assertTrue(settled(self.save, cells))
        cells = dict(made.world_cells())
        del cells[made.world_cell((2, 25, 4))]
        self.assertTrue(contained(self.save, cells).leaks)

    def test_the_game_keeps_every_block_and_the_chest_opens(self):
        for made in self.plans():
            with self.subTest(made=made):
                self.assertEqual(unsupported(
                    self.save, *self.corners(made),
                    overlay=made.world_cells()), [])
        made = farm(2).turned(TWO[0])
        shut = dict(made.world_cells())
        shut[made.world_cell((2, 1, 9))] = BlockState(STONE)
        self.assertIn("blocked chest", [f.kind for f in unsupported(
            self.save, *self.corners(made), overlay=shut)])

    def test_no_cell_of_its_claim_spawns_a_monster(self):
        for made in self.plans():
            claim = set(made.claim())
            with self.subTest(made=made):
                self.assertEqual([s for s in spawnable(
                    self.save, *self.corners(made),
                    overlay=made.world_cells())
                    if (s.x, s.y, s.z) in claim], [])
        # The check can fail: a floor for the slot with its lamps out.
        made = farm(2).turned(TWO[0])
        cells = dict(made.world_cells())
        for cell in ((0, 0, 9), (0, 1, 10), (1, 1, 10)):
            cells[made.world_cell(cell)] = BlockState(STONE)
        self.assertIn(made.world_cell((0, 1, 9)), [
            (s.x, s.y, s.z) for s in spawnable(
                self.save, *self.corners(made), overlay=cells)])

    def test_it_is_written_in_another_casing_at_static(self):
        made = PortalGoldFarm(2, ANDESITE).circuit().turned(TWO[0])
        b = Builder(self.save)
        written = b.machine(made, proof="static", dig=True,
                            doorstep=made.world_cell((4, -1, 9)))
        self.assertEqual(written.proof.level, "static")
        for cell, state in made.world_cells().items():
            self.assertEqual(str(self.save.get_block(*cell).canonical()),
                             str(state.canonical()), cell)
        self.assertEqual(b.finish().machines, [])
        self.assertEqual(made.verify(self.save, at_rest=True), [])

    def test_the_block_it_names_the_egg_by_is_one(self):
        self.assertIn("TurtleEggBlock", classes_of("minecraft:turtle_egg"))


if __name__ == "__main__":
    unittest.main()
