"""SpawnerGrinder, the later track's group 16's spawner grinder (DESIGN.md
section 4.1): water over a dungeon spawner's room that sweeps what spawns
into a measured drop, and a slit at its foot the owner hits it through.

* the sump and its capture, built from nothing captured: a subset of the
  grinder's own cells and states, its 70 flows left open, one unit for the
  rule and its twin whatever their casing or drop; and its one capture
  case;
* the rule as a value: its cells held to the prototype ``g2.py`` the design
  ran, copied here, and the 70 flows beside them; its port, need, catches
  and volume; :attr:`ALCOVE` and :attr:`EXIT` in neither its blocks nor its
  volume; the spawner's 9 by 3 by 9 reach over the water, and a layout that
  breaks it refused; its twin apart in all eight frames; the casing
  refusals, each in its own words; and its cases compiled through the
  probe, every one legal outside the bench;
* what the game is asked: every scenario held step for step to the design,
  written out here and never through the rule's helpers;
* standing in the stone scene: ``survey.settled`` and ``contained`` find
  nothing, ``survey.unsupported`` nothing, the room and the trench dark and
  the drop dark from up 12, no cell of the claim but the room's one a
  monster spawns in, and the walk from the landing to the chamber and home,
  with a rung out and a chamber shut each named;
* written by ``Builder.machine`` at ``proof="static"`` in another casing
  round a spawner the world holds, which is left as it stood.

Every circuit holding a flow is made with ``captured.UNITS`` patched to
:func:`table`, the sump as the design expects the game to settle it, since
the shipped table is the game's and is never read here. Nothing here
starts the game.
"""

from __future__ import annotations

import copy
import importlib
import itertools
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import facts  # noqa: E402
from heaton_voxel.craft.block_registry import (  # noqa: E402
    BLOCK_IDS, properties_of)
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import captured, grinder  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit, Port)
from heaton_voxel.craft.build.machines.grinder import (  # noqa: E402
    SpawnerGrinder)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Holds, Hurt, Place, Plan, Present, Scenario, Snapshot, Spawn,
    Stand, Unchanged, UseItem, Wait, Wake)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    contained, settled, spawnable, unsupported)
from heaton_voxel.nbt import (  # noqa: E402
    NBTError, TagCompound, TagInt, TagString)
from heaton_voxel.snbt import parse_snbt  # noqa: E402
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
GLOW = "minecraft:glowstone"
LADDER = "minecraft:ladder[facing=west,waterlogged=false]"
SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
HOPPER = "minecraft:hopper[enabled=true,facing=south]"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
SOURCE = "minecraft:water[level=0]"
ZOMBIE, SKELETON = "minecraft:zombie", "minecraft:skeleton"

#: Where the grinder is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)

#: The cells the rule names and never claims, written out here.
ALCOVE = {(6, 13, 10), (6, 13, 11), (6, 14, 10), (6, 14, 11)}
EXIT = (9, 15, 11)


def box(low, high) -> set:
    return {(x, y, z) for x in range(low[0], high[0] + 1)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)}


def flows(drop: int = 22) -> dict:
    """The seventy flows at a drop of ``drop``: level 1 beside each source,
    one more a cell on, south down the sweep and east along the trench."""
    found = {(x, drop + 1, z): f"minecraft:water[level={z}]"
             for x in range(9) for z in range(1, 8)}
    found.update({(x, drop, 8): f"minecraft:water[level={x}]"
                  for x in range(1, 8)})
    return found


def table() -> dict:
    """The captured table the tests hand the parts: the sump's unit, keyed
    by its sources circuit's layout digest, which needs nothing captured to
    build."""
    return {SpawnerGrinder.unit(): ("SpawnerGrinder", None, (), flows())}


def room(drop: int = 22) -> set:
    return (box((0, drop + 1, 0), (8, drop + 5, 7))
            | box((0, drop, 8), (8, drop + 5, 8)))


def prototype(drop: int = 22, casing: str = STONE) -> dict:
    """The grinder the design's run ``g2`` laid, its flows not laid yet:
    ``later/group16/proto/cases/g2.py``'s own table, copied."""
    air = (room(drop) | box((8, 1, 8), (8, drop, 8))
           | box((8, 0, 10), (8, 1, 12)) | box((6, 13, 10), (8, 14, 11))
           | box((9, 0, 11), (9, 14, 11)))
    special = {(8, 1, 9), (8, 0, 8), (8, 0, 9)}
    solid = set()
    for x, y, z in air | {(8, 0, 8)}:
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1),
                  (0, 0, -1)):
            cell = (x + d[0], y + d[1], z + d[2])
            if cell not in air and cell not in special and cell != EXIT:
                solid.add(cell)
    found = {cell: casing for cell in solid}
    found.update({(8, 2, 11): GLOW, (7, 15, 11): GLOW, (8, 1, 9): SLAB,
                  (8, 0, 8): HOPPER, (8, 0, 9): CHEST})
    found.update({(9, y, 11): LADDER for y in range(15)})
    found.update({(x, drop + 1, 0): SOURCE for x in range(9)})
    found[(0, drop, 8)] = SOURCE
    return found


def design_cells(drop: int = 22, casing: str = STONE) -> dict:
    return {**prototype(drop, casing), **flows(drop)}


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


class SumpTests(unittest.TestCase):
    """The sources the game settles, built with no captured table at
    all."""

    def test_sources_and_captures_build_from_nothing_captured(self):
        with mock.patch.object(captured, "UNITS", {}):
            made = SpawnerGrinder.sources()
            (case,) = SpawnerGrinder.captures()
            with self.assertRaises(NBTError) as refused:
                SpawnerGrinder(ANDESITE).circuit()
        self.assertIn("--family captures", str(refused.exception))
        name, circuit, scenarios, expect = case
        self.assertEqual((name, expect), ("spawner_grinder_capture", "pass"))
        self.assertEqual(circuit, made)
        self.assertEqual(scenarios, (Scenario("capture", (
            Wake(settle=120, changes=70), Snapshot("settled"),
            Wake(settle=40), Unchanged("settled", name="rewoken"))),))
        self.assertEqual(SpawnerGrinder.capture_scenario(), scenarios[0])

    def test_it_is_a_subset_of_the_grinders_own_cells(self):
        laid, whole = said(SpawnerGrinder.sources()), canonical(prototype())
        self.assertEqual({cell: whole.get(cell) for cell in laid}, laid)
        self.assertEqual({text for text in laid.values()},
                         {STONE, SOURCE})
        self.assertEqual(sum(text == SOURCE for text in laid.values()), 10)

    def test_its_water_meets_the_floor_and_a_wall_everywhere(self):
        # Every cell of water, laid or to come, stands on casing, and every
        # side of it is casing, water, or the hole and the air over the
        # trench, which level 7 does not reach.
        sump = SpawnerGrinder.sources()
        wet = set(flows()) | {cell for cell, text in said(sump).items()
                              if text == SOURCE}
        self.assertEqual(len(wet), 80)
        opened = set()
        for x, y, z in wet:
            self.assertEqual(sump.blocks[(x, y - 1, z)].name, STONE)
            for near in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1),
                         (x, y, z + 1)):
                if near not in wet and near not in sump.blocks:
                    opened.add(((x, y, z), near))
        self.assertEqual(opened, {((x, 23, 7), (x, 23, 8)) for x in range(9)}
                         | {((7, 22, 8), (8, 22, 8))})
        for cell, _ in opened:
            self.assertEqual(flows()[cell], "minecraft:water[level=7]")

    def test_its_volume_is_the_flows_and_the_hole(self):
        volume = dict(SpawnerGrinder.sources().volume)
        self.assertEqual({cell for cell, kind in volume.items()
                          if kind == "flow"}, set(flows()))
        self.assertEqual({cell for cell, kind in volume.items()
                          if kind == "clear"}, {(8, 22, 8), (8, 21, 8)})

    def test_its_capture_compiles_through_the_probe(self):
        self.assertIn(("grinder", "SpawnerGrinder"), pm.CAPTURE_RULES)
        name, circuit, scenarios, expect = SpawnerGrinder.captures()[0]
        cases = pm.compile_circuit_cases(name, pm.CAPTURES, circuit,
                                         scenarios, expect=expect,
                                         data_version=DV)
        self.assertEqual(len(cases), 8)
        self.assertEqual({case.pin for case in cases}, {SpawnerGrinder.unit()})
        self.assertFalse(any(case.positional for case in cases))


class Captured(unittest.TestCase):
    """A test with :func:`table` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)


class RuleTests(Captured):

    def test_it_lays_the_design_table(self):
        made = SpawnerGrinder().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(len(made.blocks), 561 + 70)
        self.assertEqual(sum(state.name == STONE
                             for state in made.blocks.values()), 531)
        self.assertEqual(made.bounds(), ((-1, -1, -1), (10, 28, 13)))
        self.assertEqual((SpawnerGrinder.LOW, SpawnerGrinder.HIGH),
                         made.bounds())
        self.assertEqual((SpawnerGrinder.DROP, SpawnerGrinder.TWIN_DROP),
                         (22, 24))

    def test_its_flows_are_the_captured_ones(self):
        for drop, made in ((22, SpawnerGrinder().circuit()),
                           (24, SpawnerGrinder().twin())):
            streams = {part.at: part for part in made.parts
                       if part.kind == "stream"}
            with self.subTest(drop=drop):
                self.assertEqual(set(streams), set(flows(drop)))
                for (x, y, z), part in streams.items():
                    self.assertEqual(
                        (part.intent["unit"], tuple(part.intent["cell"])),
                        (SpawnerGrinder.unit(), (x, y - drop + 22, z)))

    def test_its_port_need_and_catches(self):
        made = SpawnerGrinder().circuit()
        self.assertEqual(list(made.ports.values()), [
            Port("loot", (8, 0, 9), "south", HAND, stand=(8, -1, 10))])
        self.assertEqual((made.nets, made.strokes, made.flights, made.tiles),
                         ((), (), (), None))
        self.assertEqual(made.needs, (("spawner", (4, 25, 4)),))
        self.assertEqual(dict(made.spawners),
                         {(4, 25, 4): (ZOMBIE, SKELETON)})
        self.assertEqual(set(made.catches),
                         (room() - {(4, 25, 4)}) | box((8, 0, 8), (8, 22, 8)))
        twin = SpawnerGrinder().twin()
        self.assertEqual(twin.needs, (("spawner", (4, 27, 4)),))

    def test_what_it_keeps_clear(self):
        made = SpawnerGrinder().circuit()
        wet = set(flows()) | {(x, 23, 0) for x in range(9)} | {(0, 22, 8)}
        self.assertEqual(
            dict(made.volume),
            dict.fromkeys((room() - wet - {(4, 25, 4)})
                          | box((8, 1, 8), (8, 22, 8))
                          | box((8, 0, 10), (8, 1, 12))
                          | box((7, 13, 10), (8, 14, 11)), "clear"))

    def test_the_alcove_and_the_exit_are_the_owners(self):
        self.assertEqual((set(SpawnerGrinder.ALCOVE), SpawnerGrinder.EXIT),
                         (ALCOVE, EXIT))
        for made in (SpawnerGrinder().circuit(), SpawnerGrinder().twin()):
            held = set(made.blocks) | set(made.volume)
            self.assertFalse((ALCOVE | {EXIT}) & held)
            # Its walls are laid: every side of the alcove but the
            # landing's.
            for x, y, z in ALCOVE:
                for near in ((x - 1, y, z), (x, y - 1, z), (x, y + 1, z),
                             (x, y, z - 1), (x, y, z + 1)):
                    if near not in ALCOVE:
                        self.assertEqual(made.blocks[near].name, STONE)
        # Nothing round the way out is the rule's but its top rung and the
        # landing's ceiling, which closes the landing and not the way out.
        round_exit = {(8, 15, 11), (10, 15, 11), (9, 16, 11), (9, 15, 10),
                      (9, 15, 12)}
        self.assertEqual(round_exit & set(SpawnerGrinder().circuit().blocks),
                         {(8, 15, 11)})

    def test_the_spawners_reach_is_the_room_over_its_water(self):
        for drop, made in ((22, SpawnerGrinder().circuit()),
                           (24, SpawnerGrinder().twin())):
            up = drop + 3
            wet = {part.at for part in made.parts
                   if part.kind in ("water", "stream")}
            for cell in box((0, up - 1, 0), (8, up + 1, 8)) - {(4, up, 4)}:
                self.assertEqual(made.volume.get(cell), "clear", cell)
                x, _, z = cell
                if (x, z) != (8, 8):    # the one column over the hole
                    self.assertIn((x, drop + (z < 8), z), wet)

    def test_a_layout_the_spawner_reaches_out_of_is_refused(self):
        made = SpawnerGrinder().circuit()
        # A wall a cell in, a cell not kept clear, and a flow left out.
        volume = dict(made.volume)
        del volume[(0, 24, 3)]
        parts = list(made.parts)
        shut = Circuit(parts, name="shut", volume=volume)
        with self.assertRaises(NBTError) as refused:
            grinder._refuse_exposed(shut, (4, 25, 4))
        self.assertIn("(0, 24, 3)", str(refused.exception))
        dry = Circuit([part for part in parts if part.at != (5, 23, 5)],
                      name="dry", volume=dict(made.volume))
        with self.assertRaises(NBTError) as refused:
            grinder._refuse_exposed(dry, (4, 25, 4))
        self.assertIn("(5, 24, 5)", str(refused.exception))
        self.assertIn("no water", str(refused.exception))
        self.assertIsNone(grinder._refuse_exposed(made, (4, 25, 4)))
        with self.assertRaises(NBTError):
            grinder._refuse_exposed(made, (4, 26, 5))

    def test_building_either_circuit_asks_the_spawners_reach(self):
        # A spawner that reached three down would reach the sweep's floor.
        for make in (SpawnerGrinder.circuit, SpawnerGrinder.twin):
            with self.subTest(make=make.__name__):
                with mock.patch.object(grinder, "_SPAWN_UP", 3):
                    with self.assertRaisesRegex(NBTError,
                                                "may put a mob at"):
                        make(SpawnerGrinder())
                self.assertIsInstance(make(SpawnerGrinder()), Circuit)

    def test_the_twin_is_two_courses_deeper_on_the_same_water(self):
        twin = SpawnerGrinder().twin()
        self.assertEqual(said(twin), canonical(design_cells(24)))
        self.assertEqual(twin.bounds(), ((-1, -1, -1), (10, 30, 13)))
        self.assertNotEqual(twin.layout_digest(),
                            SpawnerGrinder().circuit().layout_digest())

    def test_eight_frames_and_the_twin_apart(self):
        rule = SpawnerGrinder()
        placed_, twins = set(), set()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                self.assertEqual(rule.turned(frame).layout_digest(),
                                 rule.circuit().layout_digest())
                placed_.add(rule.turned(frame).placed_digest())
                twins.add(rule.twin().turned(frame).placed_digest())
        self.assertEqual((len(placed_), len(twins)), (8, 8))
        self.assertFalse(placed_ & twins)

    def test_its_cases_compile_and_are_legal_outside_the_bench(self):
        cases = []
        for name, circuit, scenarios, expect in SpawnerGrinder().cases():
            cases += pm.compile_circuit_cases(name, "grinders", circuit,
                                              scenarios, expect=expect,
                                              data_version=DV)
        self.assertEqual(len(cases), 40)
        self.assertEqual({(case.rule, case.local.name, case.expect)
                          for case in cases},
                         {("spawner_grinder", name, "pass") for name in
                          ("falls", "grinds_zombie", "grinds_skeleton",
                           "kept")}
                         | {("spawner_grinder_twin", "falls", "fail")})
        self.assertFalse(any(case.positional for case in cases))
        self.assertEqual(pm.stage_faults(cases), [])
        for case in cases:
            with self.subTest(case=case.id):
                self.assertEqual(pm.runnable_faults(case, DV, repeats=5), [])

    def test_its_arithmetic_names_steps_of_its_scenarios(self):
        found = {name: dict(ticks) for name, ticks
                 in SpawnerGrinder.arithmetic().items()}
        self.assertEqual(found, {"falls": {"landed": 260}})
        self.assertEqual(SpawnerGrinder().measures(), found)

    def test_casing_refusals_each_in_its_own_words(self):
        words = {"minecraft:soul_sand": "bubble column tags",
                 "minecraft:magma_block": "bubble column tags",
                 "minecraft:mud": "does not close every face",
                 "minecraft:mangrove_roots": "waterlogged property",
                 "minecraft:blue_ice": "turns water to brittle ice",
                 "minecraft:brittle_ice": "brittle ice cracks",
                 "minecraft:crying_obsidian": "it gives light, and",
                 "minecraft:redstone_ore": "redstone_ore[lit=true]",
                 "minecraft:deepslate_redstone_ore": "RedStoneOreBlock.stepOn",
                 "minecraft:respawn_anchor": "respawn_anchor[charges=1]",
                 "minecraft:glass": "it lets light through"}
        for casing, said_ in words.items():
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    SpawnerGrinder(casing)
                self.assertIn("SpawnerGrinder refuses casing=",
                              str(caught.exception))
                self.assertIn(said_, str(caught.exception))
        for casing in ("minecraft:sand", "minecraft:redstone_block",
                       "minecraft:air", "minecraft:grass_block"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError):
                    SpawnerGrinder(casing)
        for casing in (None, Mix([(STONE, 1), (ANDESITE, 1)])):
            with self.assertRaises(TypeError):
                SpawnerGrinder(casing)
        self.assertEqual(said(SpawnerGrinder(ANDESITE).circuit()),
                         canonical(design_cells(casing=ANDESITE)))

    def test_every_casing_it_keeps_is_dark_whole_and_holds_a_ladder(self):
        kept = []
        for name in sorted(BLOCK_IDS):
            try:
                casing = SpawnerGrinder(name).casing
            except (NBTError, TypeError):
                continue
            found = facts(casing.name, casing.properties)
            kept.append(name)
            self.assertEqual((found.emission, found.dampening), (0, 15), name)
            # Dark in every state, not the one laid alone: a mob's step
            # lights redstone ore.
            takes = properties_of(name) or {}
            for values in itertools.product(*takes.values()):
                self.assertEqual(
                    facts(name, dict(zip(takes, values))).emission, 0,
                    (name, values))
            self.assertTrue(all(found.holds(side) for side in
                                ("up", "west", "east", "north", "south")),
                            name)
        self.assertIn("minecraft:cobblestone", kept)
        self.assertGreater(len(kept), 100)

    def test_a_value(self):
        rule = SpawnerGrinder()
        self.assertEqual(rule, SpawnerGrinder(STONE))
        self.assertNotEqual(rule, SpawnerGrinder(ANDESITE))
        self.assertEqual(hash(rule), hash(SpawnerGrinder(STONE)))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.casing = None
        self.assertEqual(grinder.__all__, ["SpawnerGrinder"])

    def test_it_says_to_stand_against_the_slit(self):
        text = SpawnerGrinder().describe()
        self.assertIn("stand against the slit, on the floor block (8, -1, 10)",
                      text)
        self.assertIn("(8, -1, 11)", text)
        self.assertIn("from the chamber's far cell a survival player reaches "
                      "nothing", text)
        self.assertNotIn("(8, -1, 12)", text)
        for words in ("Wait on the landing", "within 16 blocks",
                      "One or two hits", "Past 24 waiting", "never touched"):
            self.assertIn(words, text)
        use = SpawnerGrinder().use()
        self.assertNotIn("\n", use)
        self.assertIn("stand against the slit", use)


#: What every scenario of the grinder's lets the sweep find.
LEAVES = Plan(leaves=(
    ZOMBIE, SKELETON, "minecraft:zombie_villager", "minecraft:chicken",
    "minecraft:arrow", "minecraft:experience_orb", "minecraft:item"))
MONSTER = "category:monster"
ORB = "minecraft:experience_orb"
WINDOW = ((8, 0, 8), (8, 2, 8))


def opening(stand) -> tuple:
    return (Stand(stand), Snapshot("rest"), Wake(settle=40),
            Unchanged("rest", name="at_rest"))


def falls(drop: int) -> Scenario:
    """DESIGN.md 4.1's ``falls``, written out here."""
    spots = [(0, 1, 0), (4, 1, 0), (8, 1, 0), (0, 1, 4), (8, 1, 4), (0, 1, 7),
             (4, 1, 7), (8, 1, 7), (0, 0, 8), (4, 0, 8)]
    high = (10, drop + 6, 13)
    return Scenario("falls", opening((8, 0, 11)) + tuple(
        Spawn(f"m{i}", (x, drop + up, z),
              '{id:"%s",PersistenceRequired:1b}' % (ZOMBIE, SKELETON)[i % 2],
              free_will=False)
        for i, (x, up, z) in enumerate(spots)) + (
        Present(MONSTER, *WINDOW, count=10, within=600, name="landed"),
        Wait(20), Hurt(MONSTER, *WINDOW, 4), Wait(30),
        Present(MONSTER, (-1, -1, -1), high, count=0, name="alive"),
        Present(ORB, (-1, -1, -1), high, at_least=1, name="orbs")),
        plan=LEAVES)


def grinds(kind: str, drops: str) -> Scenario:
    return Scenario(f"grinds_{kind}", opening((8, 13, 11)) + (
        Place((4, 25, 4), "minecraft:spawner"),
        UseItem((4, 24, 4), f"minecraft:{kind}_spawn_egg", face="up"),
        Present(MONSTER, *WINDOW, at_least=12, within=12000, name="filled"),
        Wait(20), Hurt(MONSTER, *WINDOW, 4), Wait(5),
        Present(ORB, (-1, -1, -1), (10, 28, 13), at_least=1, name="orbs"),
        Wait(395),
        Holds((8, 0, 9), drops, at_least=1, name="loot")), plan=LEAVES)


def kept() -> Scenario:
    baby = '{id:"minecraft:zombie",PersistenceRequired:1b,IsBaby:1b}'
    return Scenario("kept", opening((8, 0, 11)) + (
        Spawn("babies", (8, 12, 8), baby, count=12),
        Spawn("jockeys", (8, 15, 8),
              '{id:"minecraft:chicken",IsChickenJockey:1b,Passengers:[%s]}'
              % baby, count=4),
        Wait(2000), Present(ZOMBIE, *WINDOW, count=16, name="in"),
        Present("*", (6, 0, 10), (9, 14, 12), count=0, name="out")),
        plan=LEAVES)


class ScenarioTests(unittest.TestCase):
    """What the game is asked, held step for step to the design: a weakened
    scenario passes the game too, and would be vendored as the proof."""

    def test_each_scenario_is_the_designs(self):
        want = (falls(22), grinds("zombie", "minecraft:rotten_flesh"),
                grinds("skeleton", "minecraft:bone"), kept())
        found = SpawnerGrinder().scenarios()
        self.assertEqual([s.name for s in found], [s.name for s in want])
        for scenario, wanted in zip(found, want):
            with self.subTest(scenario=scenario.name):
                self.assertEqual(scenario.steps, wanted.steps)
                self.assertEqual(scenario.plan, wanted.plan)

    def test_the_twin_is_asked_falls_two_courses_higher(self):
        self.assertEqual(SpawnerGrinder().twin_scenarios(), (falls(24),))
        self.assertNotEqual(falls(24), falls(22))

    def test_no_scenario_is_a_stage(self):
        self.assertFalse(hasattr(SpawnerGrinder, "stages"))


def placed(frame=None, *, twin=False, casing=STONE) -> Circuit:
    rule = SpawnerGrinder(casing)
    made = rule.twin() if twin else rule.circuit()
    return made.turned(frame or Frame(AT, "south"))


#: Two frames the standing checks are made in: as designed, and turned and
#: mirrored both.
TWO = (Frame(AT, "south"), Frame((20, FLOOR, 8), "west", mirrored=True))


class StandingTests(MachineSceneCase):
    """The placed grinder laid over the stone scene as a plan, nothing
    written."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)
        _, self.save = self.scene()

    def corners(self, circuit) -> tuple:
        low, high = circuit.box()
        return (tuple(c - 1 for c in low), tuple(c + 1 for c in high))

    def test_its_water_is_settled_and_held(self):
        for frame in TWO:
            for twin in (False, True):
                with self.subTest(frame=frame, twin=twin):
                    cells = placed(frame, twin=twin).world_cells()
                    self.assertEqual(settled(self.save, cells), [])
                    found = contained(self.save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))

    def test_a_flow_off_its_level_and_a_wall_out_are_named(self):
        made = placed()
        cells = dict(made.world_cells())
        cells[made.world_cell((4, 23, 4))] = BlockState.parse(
            "minecraft:water[level=2]")
        self.assertTrue(settled(self.save, cells))
        cells = dict(made.world_cells())
        del cells[made.world_cell((9, 23, 4))]
        self.assertTrue(contained(self.save, cells).leaks)

    def test_the_game_keeps_every_block_and_the_chest_opens(self):
        made = placed()
        found = unsupported(self.save, *self.corners(made),
                            overlay=made.world_cells())
        self.assertEqual(found, [])
        shut = dict(made.world_cells())
        shut[made.world_cell((8, 1, 9))] = BlockState(STONE)
        found = unsupported(self.save, *self.corners(made), overlay=shut)
        self.assertIn("blocked chest", [f.kind for f in found])

    def test_the_room_and_the_trench_are_dark_and_the_drop_from_up_12(self):
        for twin in (False, True):
            made = placed(twin=twin)
            field = simulate_block_light(self.save, *made.box(),
                                         overlay=made.world_cells())

            def light(cell):
                return field.level(*made.world_cell(cell))

            with self.subTest(twin=twin):
                drop = 24 if twin else 22
                self.assertEqual({cell: light(cell) for cell in room(drop)
                                  if light(cell)}, {})
                column = [light((8, up, 8)) for up in range(drop)]
                self.assertEqual(column[:12],
                                 [10, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1])
                self.assertEqual(set(column[12:]), {0})
                # The two places somebody stands are lit.
                self.assertGreaterEqual(light((8, 0, 10)), 11)
                self.assertGreaterEqual(light((8, 13, 11)), 11)

    def test_no_cell_of_its_claim_but_the_rooms_spawns_a_monster(self):
        for frame in TWO:
            made = placed(frame)
            ours = {made.world_cell(cell) for cell in room()}
            claim = set(made.claim())

            def listed(cells):
                return {(s.x, s.y, s.z) for s in spawnable(
                    self.save, *self.corners(made), overlay=cells)} & claim

            with self.subTest(frame=frame):
                cells = dict(made.world_cells())
                self.assertEqual(listed(cells) - ours, set())
                # The check can fail: with its lamps out the landing and the
                # chamber are dark floors.
                for lamp in SpawnerGrinder.LAMPS:
                    cells[made.world_cell(lamp)] = BlockState(STONE)
                self.assertTrue(
                    {made.world_cell((8, 13, 11)), made.world_cell((8, 0, 11))}
                    <= listed(cells))

    def test_the_walk_from_the_landing_to_the_chamber_and_home(self):
        rule = SpawnerGrinder()
        for facing, mirrored in FRAMES:
            frame = Frame((20, FLOOR, 20), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(rule.passage(placed(frame), self.save), [])
        self.assertEqual(rule.passage(placed(twin=True), self.save), [])

    def test_rungs_out_and_a_chamber_shut_are_each_named(self):
        made = placed()
        rule = SpawnerGrinder()
        world = made.world_cell
        cells = dict(made.world_cells())

        def without_rungs(circuit, *ups):
            return {**cells, **{world((9, up, 11)): BlockState("minecraft:air")
                                for up in ups}}

        # No ladder at all is a fall down and no way up; one rung gone is no
        # way down either, since nobody lets go of a ladder.

        def shut(circuit):
            return {**cells, world((8, 0, 10)): BlockState(STONE),
                    world((8, 1, 10)): BlockState(STONE)}

        with mock.patch.object(Circuit, "world_cells",
                               lambda c: without_rungs(c, 6)):
            found = rule.passage(made, self.save)
        self.assertEqual(found, [
            f"nobody climbs down from {world((8, 12, 11))} to the window "
            f"chamber's floor at {world((8, -1, out))}"
            for out in (10, 11, 12)])
        with mock.patch.object(Circuit, "world_cells",
                               lambda c: without_rungs(c, *range(15))):
            found = rule.passage(made, self.save)
        self.assertEqual(found, [
            f"whoever climbs down reaches "
            f"{min(world((8, -1, z)) for z in (10, 11, 12))} and has no way "
            f"back to the landing"])
        with mock.patch.object(Circuit, "world_cells", shut):
            found = rule.passage(made, self.save)
        self.assertEqual(found, [
            f"nobody climbs down from {world((8, 12, 11))} to the window "
            f"chamber's floor at {world((8, -1, 10))}"])

    def test_a_step_only_a_jump_climbs_is_named(self):
        # A whole block at the ladder's foot, the ceiling opened over it for
        # head room: down off it onto the floor either side, and back up by
        # a jump alone, which the walk does not make.
        made = placed()
        world = made.world_cell
        cells = {**made.world_cells(), world((8, 0, 11)): BlockState(STONE),
                 **{world((8, up, z)): BlockState("minecraft:air")
                    for up in (2, 3) for z in (10, 11, 12)}}
        with mock.patch.object(Circuit, "world_cells", lambda c: cells):
            found = SpawnerGrinder().passage(made, self.save)
        self.assertEqual(found, [
            f"nobody climbs down from {world((8, 12, 11))} to the window "
            f"chamber's floor at {world((8, -1, 11))}",
            f"whoever climbs down reaches "
            f"{min(world((8, -1, z)) for z in (10, 12))} and has no way "
            f"back to the landing"])

    def test_passage_refuses_another_circuit(self):
        with self.assertRaises(NBTError):
            SpawnerGrinder().passage(placed(casing=ANDESITE), self.save)
        with self.assertRaises(NBTError):
            SpawnerGrinder().passage(SpawnerGrinder().circuit(), self.save)


class WriteTests(MachineSceneCase):
    """Written round a spawner the world holds."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)

    def spawner(self, save, cell) -> None:
        """A zombie's spawner stood at ``cell``, as a dungeon stores
        one."""
        x, y, z = cell
        save.set_block(x, y, z, "minecraft:spawner")
        tiles = save.dimension(None).chunk(x >> 4, z >> 4).data[
            "block_entities"]
        tag = parse_snbt('{SpawnData:{entity:{id:"minecraft:zombie"}},'
                         'SpawnRange:4s,Delay:20s}')
        tag.update({"id": TagString("minecraft:mob_spawner"),
                    "x": TagInt(x), "y": TagInt(y), "z": TagInt(z)})
        for held in [t for t in tiles if (t["x"], t["y"], t["z"]) == cell]:
            tiles.remove(held)
        tiles.append(tag)
        tiles.element_type = TagCompound.ID

    def stored(self, save, cell) -> str:
        x, y, z = cell
        return str([t for t in save.dimension(None).chunk(x >> 4, z >> 4)
                    .data["block_entities"]
                    if (t["x"], t["y"], t["z"]) == cell])

    def test_it_is_written_in_another_casing_at_static(self):
        _, save = self.scene()
        made = placed(casing=ANDESITE)
        spawner = made.world_cell((4, 25, 4))
        self.spawner(save, spawner)
        before = self.stored(save, spawner)
        self.assertIn("minecraft:zombie", before)
        owners = {made.world_cell(cell) for cell in ALCOVE | {EXIT}}
        for cell in owners:
            save.set_block(*cell, "minecraft:barrel")
        b = Builder(save)
        written = b.machine(made, proof="static", dig=True,
                            doorstep=made.world_cell((8, 12, 11)))
        self.assertEqual(written.proof.level, "static")
        for cell, state in made.world_cells().items():
            self.assertEqual(str(save.get_block(*cell).canonical()),
                             str(state.canonical()), cell)
        self.assertEqual(save.get_block(*spawner).name, "minecraft:spawner")
        self.assertEqual(self.stored(save, spawner), before)
        # What the owner keeps in the alcove and over the ladder stands.
        for cell in owners:
            self.assertEqual(save.get_block(*cell).name, "minecraft:barrel")
        self.assertEqual(b.finish().machines, [])
        self.assertEqual(SpawnerGrinder(ANDESITE).passage(made, save), [])


if __name__ == "__main__":
    unittest.main()
