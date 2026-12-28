"""IronFarm, the later track's group 17's iron farm (DESIGN.md section 4.1):
three villagers a zombie frightens into summoning golems onto water that
carries them past lava into a chest.

* the sluice and its capture, built from nothing captured: a subset of the
  farm's own cells and states, its 28 flows left open, one unit for the farm
  and its twin whatever their casing; and its one capture case;
* the rule as a value: its cells held to the prototype ``i1.py`` the design
  ran, copied here, with the beds of the review's ``r1.py`` and the flows
  beside them; its port, net, pens, catches, quarry and summons; its stock;
  its twin apart in all eight frames; the casing refusals, each in its own
  words; and what it says of its rates;
* the floors a golem may take: over the circuit exactly the 16 summons, in
  every frame, nothing of the world's able to cover one, a bare wall top
  refused by name; and how far each column of the room stands from the
  zombie;
* what the game is asked: both scenarios held step for step to the design,
  written out here and never through the rule's helpers, and compiled through
  the probe in eight frames, inside the ticks a launch has;
* standing in the stone scene: ``survey.settled`` and ``contained`` find
  nothing, ``survey.unsupported`` nothing, ``ecology.lava_faults`` nothing,
  no cell of its claim a monster spawns in, its items reach the chest, and
  the writer refuses a block over a floor of its golems.

Every circuit holding a flow is made with ``captured.UNITS`` patched to
:func:`table`, the sluice as the design expects the game to settle it, since
the shipped table is the game's and is never read here. Nothing here starts
the game.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import facts  # noqa: E402
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    captured, ecology, ironfarm)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit, Net, Port)
from heaton_voxel.craft.build.machines.ironfarm import IronFarm  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, AwaitClock, Holds, Place, Plan, Present, Scenario, SetTime,
    Snapshot, Spawn, Unchanged, Wake)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Mix  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    contained, settled, spawnable, unsupported)
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402
from tests.test_group16_writer import level_difficulty  # noqa: E402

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
GLASS = "minecraft:glass"
GLOW = "minecraft:glowstone"
AIR = "minecraft:air"
SOURCE = "minecraft:water[level=0]"
VILLAGER, ZOMBIE = "minecraft:villager", "minecraft:zombie"
GOLEM, IRON = "minecraft:iron_golem", "minecraft:iron_ingot"

#: Where the farm is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)

#: The farm's box, its beds as (head, foot), and its 16 floors, written out
#: here.
LOW, HIGH = (-1, -1, -1), (4, 14, 10)
BEDS = (((0, 8, 3), (0, 8, 4)), ((0, 8, 5), (0, 8, 6)),
        ((3, 8, 3), (3, 8, 4)))
SIXTEEN = tuple((x, 11, z) for x in (1, 2) for z in range(8))


def box(low, high) -> set:
    return {(x, y, z) for x in range(low[0], high[0] + 1)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)}


def flows() -> dict:
    """The 28 flows: level 1 beside each source, one more a cell south."""
    return {(x, 11, z): f"minecraft:water[level={z}]"
            for x in range(4) for z in range(1, 8)}


def table() -> dict:
    """The captured table the tests hand the parts: the sluice's unit, keyed
    by its own layout digest, which needs nothing captured to build."""
    return {IronFarm.unit(): ("IronFarm", None, (), flows())}


def prototype(casing: str = STONE) -> dict:
    """The pod the design's runs laid, its flows not laid:
    ``later/group17/proto/cases/i1.py``'s own layout, copied."""
    air = (box((0, 1, 8), (3, 13, 9)) | box((0, 11, 0), (3, 13, 7))
           | box((0, 8, 3), (3, 9, 6)) | box((1, 8, 0), (1, 9, 0))
           | box((1, 9, 1), (1, 9, 2)))
    hoppers = {(0, 0, 8): "east", (1, 0, 8): "east", (2, 0, 8): "east",
               (3, 0, 8): "south", (3, 0, 9): "west", (2, 0, 9): "west",
               (1, 0, 9): "west", (0, 0, 9): "west"}
    chest = (-1, 0, 9)
    solid = set()
    for x, y, z in air | set(hoppers):
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1),
                  (0, 0, -1)):
            cell = (x + d[0], y + d[1], z + d[2])
            if cell not in air and cell not in hoppers and cell != chest:
                solid.add(cell)
    found = {cell: casing for cell in solid}
    found.update({cell: GLASS for cell in box((-1, 14, -1), (4, 14, 10))})
    found.update({(x, 10, z): GLASS for x in (0, 3) for z in range(8)})
    found[(-1, 1, 9)] = GLASS
    found.update({cell: GLOW for cell in ((-1, 9, 5), (4, 9, 5), (-1, 9, 3),
                                          (4, 9, 3))})
    found.update({cell: f"minecraft:hopper[enabled=true,facing={into}]"
                  for cell, into in hoppers.items()})
    found[chest] = "minecraft:chest[facing=west,type=single,waterlogged=false]"
    fan = "minecraft:dead_tube_coral_wall_fan[facing=%s,waterlogged=false]"
    for z in (8, 9):
        found[(0, 2, z)], found[(3, 2, z)] = fan % "east", fan % "west"
        for x in (1, 2):
            found[(x, 2, z)] = fan % ("south" if z == 8 else "north")
    found.update({(x, 3, z): "minecraft:lava[level=0]"
                  for x in range(4) for z in (8, 9)})
    found.update({(x, 11, 0): SOURCE for x in range(4)})
    return found


def design_cells(casing: str = STONE, shut: bool = False) -> dict:
    bed = "minecraft:red_bed[facing=north,occupied=false,part=%s]"
    laid = {**prototype(casing), **flows()}
    if shut:
        laid[(1, 9, 1)] = casing
    for head, foot in BEDS:
        laid[head], laid[foot] = bed % "head", bed % "foot"
    return laid


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


class SluiceTests(unittest.TestCase):
    """The sources the game settles, built with no captured table at
    all."""

    def test_sluice_and_captures_build_from_nothing_captured(self):
        with mock.patch.object(captured, "UNITS", {}):
            made = IronFarm.sluice()
            (case,) = IronFarm.captures()
            with self.assertRaises(NBTError) as refused:
                IronFarm(ANDESITE).circuit()
        self.assertIn("--family captures", str(refused.exception))
        name, circuit, scenarios, expect = case
        self.assertEqual((name, expect), ("iron_farm_capture", "pass"))
        self.assertEqual(circuit, made)
        self.assertEqual(scenarios, (Scenario("capture", (
            Wake(settle=120, changes=28), Snapshot("settled"),
            Wake(settle=40), Unchanged("settled", name="rewoken"))),))
        self.assertEqual(IronFarm.capture_scenario(), scenarios[0])

    def test_it_is_a_subset_of_the_farms_own_cells(self):
        laid, whole = said(IronFarm.sluice()), canonical(prototype())
        self.assertEqual({cell: whole.get(cell) for cell in laid}, laid)
        self.assertEqual(set(laid.values()), {STONE, GLASS, SOURCE})
        self.assertEqual(sum(text == SOURCE for text in laid.values()), 4)

    def test_its_water_meets_a_floor_and_a_wall_but_at_the_lip(self):
        sluice = IronFarm.sluice()
        wet = set(flows()) | {(x, 11, 0) for x in range(4)}
        opened = set()
        for x, y, z in wet:
            self.assertIn(sluice.blocks[(x, y - 1, z)].name, (STONE, GLASS))
            for near in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1),
                         (x, y, z + 1)):
                if near not in wet and near not in sluice.blocks:
                    opened.add(((x, y, z), near))
        self.assertEqual(opened, {((x, 11, 7), (x, 11, 8))
                                  for x in range(4)})
        # Level 7 is where a flow ends, so none runs over the lip.
        for cell, _ in opened:
            self.assertEqual(flows()[cell], "minecraft:water[level=7]")

    def test_its_volume_is_the_flows_and_the_lip(self):
        volume = dict(IronFarm.sluice().volume)
        self.assertEqual({cell for cell, kind in volume.items()
                          if kind == "flow"}, set(flows()))
        self.assertEqual({cell for cell, kind in volume.items()
                          if kind == "clear"},
                         box((0, 10, 8), (3, 11, 8)))

    def test_its_capture_compiles_in_eight_frames(self):
        name, circuit, scenarios, expect = IronFarm.captures()[0]
        cases = pm.compile_circuit_cases(name, pm.CAPTURES, circuit,
                                         scenarios, expect=expect,
                                         data_version=DV)
        self.assertEqual(len(cases), 8)
        self.assertEqual({case.pin for case in cases}, {IronFarm.unit()})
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
        made = IronFarm().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(len(made.blocks), 401 + 6 + 28)
        self.assertEqual(made.bounds(), (LOW, HIGH))
        self.assertEqual((IronFarm.LOW, IronFarm.HIGH), (LOW, HIGH))
        self.assertEqual(said(IronFarm(ANDESITE).circuit()),
                         canonical(design_cells(ANDESITE)))

    def test_its_flows_are_captured_and_its_beds_are_beds(self):
        made = IronFarm().circuit()
        kinds: dict = {}
        for part in made.parts:
            kinds.setdefault(part.kind, {})[part.at] = part
        self.assertEqual(set(kinds["stream"]), set(flows()))
        for cell, part in kinds["stream"].items():
            self.assertEqual((part.intent["unit"],
                              tuple(part.intent["cell"])),
                             (IronFarm.unit(), cell))
        self.assertEqual({cell: (part.intent["half"], part.intent["head"])
                          for cell, part in kinds["bed"].items()},
                         {cell: (half, "north") for pair in BEDS
                          for half, cell in zip(("head", "foot"), pair)})
        self.assertEqual(set(kinds["lava"]), box((0, 3, 8), (3, 3, 9)))

    def test_what_it_declares(self):
        made = IronFarm().circuit()
        self.assertEqual(list(made.ports.values()), [
            Port("iron", (-1, 0, 9), "west", HAND, stand=(-2, -1, 9))])
        hoppers = box((0, 0, 8), (3, 0, 9))
        (net,) = made.nets
        self.assertEqual((net.name, set(net.sources), net.sinks, net.kind),
                         ("iron", hoppers, ((-1, 0, 9),), "items"))
        self.assertEqual((made.strokes, made.flights, made.tiles),
                         ((), (), None))
        room = box((0, 8, 3), (3, 9, 6))
        self.assertEqual(len(room), 32)
        self.assertEqual(dict(made.pens), {
            **dict.fromkeys(room, VILLAGER),
            (1, 8, 0): ZOMBIE, (1, 9, 0): ZOMBIE})
        self.assertEqual(set(made.catches),
                         box((0, 11, 0), (3, 13, 7))
                         | box((0, 4, 8), (3, 13, 9))
                         | box((0, 1, 8), (3, 1, 9)))
        self.assertEqual(made.quarry, (GOLEM,))
        self.assertEqual(made.summons, SIXTEEN)
        self.assertEqual(set(made.needs),
                         {("golems", cell) for cell in room}
                         | {("box", cell) for cell in box((0, 3, 8),
                                                          (3, 3, 9))})

    def test_what_it_keeps_clear(self):
        wet = set(flows()) | {(x, 11, 0) for x in range(4)}
        beds = {cell for pair in BEDS for cell in pair}
        self.assertEqual(
            dict(IronFarm().circuit().volume),
            dict.fromkeys((box((0, 11, 0), (3, 13, 7)) - wet)
                          | box((0, 4, 8), (3, 13, 9))
                          | box((0, 1, 8), (3, 1, 9))
                          | (box((0, 8, 3), (3, 9, 6)) - beds)
                          | {(1, 8, 0), (1, 9, 0), (1, 9, 1), (1, 9, 2)},
                          "clear"))

    def test_the_twin_is_the_farm_with_its_slot_shut(self):
        twin, farm = IronFarm().twin(), IronFarm().circuit()
        self.assertEqual(said(twin), canonical(design_cells(shut=True)))
        self.assertEqual({cell for cell in set(twin.blocks) | set(farm.blocks)
                          if twin.blocks.get(cell) != farm.blocks.get(cell)},
                         {(1, 9, 1)})
        self.assertNotIn((1, 9, 1), twin.volume)
        self.assertEqual((twin.summons, twin.pens),
                         (farm.summons, farm.pens))

    def test_eight_frames_and_the_twin_apart(self):
        rule = IronFarm()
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

    def test_a_schematic_carries_who_it_is_kept_for(self):
        made = IronFarm().circuit()
        back = Circuit.from_schematic(made.to_schematic(data_version=DV))
        self.assertEqual(back.layout_digest(), made.layout_digest())
        self.assertEqual((back.pens, back.quarry, back.summons),
                         (made.pens, made.quarry, made.summons))

    def test_its_stock(self):
        plain = parse_snbt('{VillagerData:{profession:"minecraft:none",'
                           'level:1,type:"minecraft:plains"}}')
        still = parse_snbt("{NoAI:1b,PersistenceRequired:1b,IsBaby:0b,"
                           "CanPickUpLoot:0b}")
        self.assertEqual(
            [(cell, kind, parse_snbt(tag))
             for cell, kind, tag in IronFarm.stock()],
            [((1, 8, 3), VILLAGER, plain), ((2, 8, 5), VILLAGER, plain),
             ((2, 8, 6), VILLAGER, plain), ((1, 8, 0), ZOMBIE, still)])
        # Each stands in its kind's pen, and nobody in a bed.
        made = IronFarm().circuit()
        for cell, kind, _ in IronFarm.stock():
            self.assertEqual(made.pens[cell], kind)
            self.assertEqual(made.volume.get(cell), "clear")

    def test_casing_refusals_each_in_its_own_words(self):
        words = {"minecraft:soul_sand": "bubble column tags",
                 "minecraft:magma_block": "bubble column tags",
                 "minecraft:mud": "no full solid block",
                 "minecraft:oak_slab": "no full solid block",
                 "minecraft:glass": "no golem is summoned onto it",
                 "minecraft:tinted_glass": "no golem is summoned onto it",
                 "minecraft:sea_lantern": "no golem is summoned onto it",
                 "minecraft:brittle_ice": "no golem is summoned onto it",
                 "minecraft:oak_planks": "lava lights it",
                 "minecraft:white_wool": "lava lights it",
                 "minecraft:blue_ice": "turns water to brittle ice",
                 "minecraft:redstone_ore": "whatever steps on it lights it",
                 "minecraft:deepslate_redstone_ore":
                     "whatever steps on it lights it",
                 "minecraft:sand": "it falls where nothing holds it up",
                 "minecraft:gravel": "it falls where nothing holds it up"}
        for casing, said_ in words.items():
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    IronFarm(casing)
                self.assertIn(f"IronFarm refuses casing={casing}",
                              str(caught.exception))
                self.assertIn(said_, str(caught.exception))
        for casing in (AIR, "minecraft:redstone_block",
                       "minecraft:grass_block"):
            with self.subTest(casing=casing), self.assertRaises(NBTError):
                IronFarm(casing)
        for casing in (None, FROM_PALETTE, 7,
                       Mix([(STONE, 1), (ANDESITE, 1)])):
            with self.subTest(casing=casing), self.assertRaises(TypeError):
                IronFarm(casing)

    def test_every_casing_it_keeps_builds_and_boxes_its_lava(self):
        # Every block of the game, a casing kept or refused: what is kept is
        # held to the farm's own rules by the circuit itself -- the 16
        # floors exactly -- and to the lava box. One of each kind the facts
        # tell apart is built.
        built, kept = set(), 0
        for name in sorted(BLOCK_IDS):
            try:
                rule = IronFarm(name)
            except (NBTError, TypeError):
                continue
            kept += 1
            found = facts(rule.casing.name, rule.casing.properties)
            if found in built:
                continue
            built.add(found)
            with self.subTest(casing=name):
                made = rule.circuit()
                self.assertEqual(made.summons, SIXTEEN)
                self.assertEqual(ecology.lava_faults(
                    PlanView.of(made.blocks), IronFarm.LAVA), [])
        self.assertGreater(kept, 100)
        self.assertGreater(len(built), 1)

    def test_a_value(self):
        rule = IronFarm()
        self.assertEqual(rule, IronFarm(STONE))
        self.assertNotEqual(rule, IronFarm(ANDESITE))
        self.assertEqual(hash(rule), hash(IronFarm(STONE)))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.casing = None
        with self.assertRaises(TypeError):
            IronFarm.HOPPERS[(0, 0, 8)] = "west"
        self.assertEqual(ironfarm.__all__, ["IronFarm"])

    def test_what_it_says_of_its_rates_and_its_keeping(self):
        text = " ".join(IronFarm().describe().split())
        for words in ("in development runs", "at the median",
                      "in the development runs that went through whole "
                      "days", "one day in forty", "gave no golem at all",
                      "sleep each night", "a fourth bed or a job site within "
                      "48 blocks", "in the overworld alone",
                      "on peaceful the zombie is gone", "a siege or a raid",
                      "It is laid empty"):
            self.assertIn(words, text)
        use = IronFarm().use()
        self.assertNotIn("\n", use)
        for words in ("development runs", "one day in forty",
                      "all three sleep each night", "only the overworld"):
            self.assertIn(words, use)


class FloorTests(Captured):
    """Where the villagers' golems may come to stand."""

    def test_the_floors_are_exactly_the_summons_in_every_frame(self):
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                placed = IronFarm().turned(Frame(AT, facing,
                                                 mirrored=mirrored))
                keepers = [placed.world_cell(cell)
                           for cell in box((0, 8, 3), (3, 9, 6))]
                found = ecology.golem_floors(
                    PlanView.of(placed.world_cells()), keepers)
                self.assertEqual(found.unread, ())
                self.assertEqual(set(found.cells),
                                 {placed.world_cell(cell)
                                  for cell in SIXTEEN})

    def test_nothing_of_the_worlds_can_cover_a_summons(self):
        # The two cells a golem needs over its feet are claimed clear, and
        # the roof is over those: a block on it takes no floor and is none.
        for made in (IronFarm().circuit(), IronFarm().twin()):
            for x, y, z in SIXTEEN:
                for up in (1, 2):
                    self.assertEqual(made.volume.get((x, y + up, z)),
                                     "clear")
                self.assertEqual(made.blocks[(x, y + 3, z)].name, GLASS)
        placed = IronFarm().turned(Frame(AT))
        keepers = [placed.world_cell(cell)
                   for cell in box((0, 8, 3), (3, 9, 6))]
        for block in (STONE, GLASS, "minecraft:stone_slab[type=bottom]"):
            with self.subTest(block=block):
                cells = {placed.world_cell((x, 15, z)):
                         BlockState.parse(block)
                         for x in range(-1, 5) for z in range(-1, 11)}
                cells.update(placed.world_cells())
                self.assertEqual(
                    set(ecology.golem_floors(PlanView.of(cells),
                                             keepers).cells),
                    set(placed.world_summons()))

    def test_a_bare_wall_top_is_a_floor_and_refused_by_name(self):
        # The design's first run, i1a: a roof over the chambers alone.
        made = IronFarm().circuit()
        bare = {(x, 14, z) for x in range(-1, 5) for z in range(-1, 11)
                if not (0 <= x <= 3 and 0 <= z <= 9)}
        parts = [part for part in made.parts if part.at not in bare]
        with self.assertRaises(NBTError) as refused:
            Circuit(parts, name="i1a", volume=dict(made.volume),
                    pens=dict(made.pens), catches=made.catches,
                    quarry=made.quarry, summons=made.summons)
        self.assertIn("out of its summons", str(refused.exception))
        self.assertIn("(-1, 14, ", str(refused.exception))

    def test_a_side_lane_on_casing_is_a_floor_too(self):
        made = IronFarm().circuit()
        parts = [part for part in made.parts if part.at != (0, 10, 4)]
        parts.append(Part.block((0, 10, 4), STONE))
        with self.assertRaisesRegex(NBTError, r"leaves \(0, 11, 4\) out"):
            Circuit(parts, name="lane", volume=dict(made.volume),
                    pens=dict(made.pens), catches=made.catches,
                    quarry=made.quarry, summons=made.summons)

    def test_thirteen_of_the_rooms_columns_are_within_six_of_the_zombie(self):
        # VillagerCalmDown's distance, centers of cells: 36 squared.
        pens = IronFarm().circuit().pens
        zx, zy, zz = IronFarm.ZOMBIE_CELLS[0]
        self.assertEqual(pens[(zx, zy, zz)], ZOMBIE)
        far = {}
        for (x, y, z), kind in pens.items():
            if kind == VILLAGER and y == zy:
                far[(x, z)] = (x - zx) ** 2 + (z - zz) ** 2
        self.assertEqual(len(far), 16)
        self.assertEqual({column: found for column, found in far.items()
                          if found > 36},
                         {(0, 6): 37, (2, 6): 37, (3, 6): 40})


#: What both scenarios let the sweep find.
LEAVES = (GOLEM, "minecraft:item", VILLAGER, ZOMBIE)
SLEPT = "Brain.memories.minecraft:last_slept.value"
DATA = ('VillagerData:{profession:"minecraft:none",level:1,'
        'type:"minecraft:plains"}')


def brought(tag: str, rebase=None) -> tuple:
    return (Spawn("zombie", (1, 8, 0),
                  '{id:"minecraft:zombie",NoAI:1b,PersistenceRequired:1b,'
                  'IsBaby:0b,CanPickUpLoot:0b}'),
            *(Spawn(f"v{i}", cell, tag, rebase=rebase) for i, cell in
              enumerate(((1, 8, 3), (2, 8, 5), (2, 8, 6)))))


def ending() -> tuple:
    return (Present(VILLAGER, LOW, HIGH, count=3, name="kept"),
            Present(ZOMBIE, LOW, HIGH, count=1, name="kept_zombie"),
            Snapshot("end", entities=True))


def golems() -> Scenario:
    """DESIGN.md 4.1's ``golems``, written out here."""
    return Scenario("golems", (
        Wake(settle=40),
        *brought('{id:"minecraft:villager",%s,Brain:{memories:'
                 '{"minecraft:last_slept":{value:0L}}}}' % DATA,
                 {"time": [SLEPT]}),
        Place((0, 9, 3), GLASS), Place((2, 9, 3), GLASS),
        Place((1, 9, 4), GLASS),
        Present(GOLEM, LOW, HIGH, at_least=1, within=2000, name="made"),
        Holds((-1, 0, 9), IRON, at_least=3, within=4000, name="first"),
        Holds((-1, 0, 9), IRON, at_least=6, within=8000, name="second"),
        *ending()), plan=Plan(leaves=LEAVES))


def nights() -> Scenario:
    """DESIGN.md 4.1's ``nights``, written out here."""
    return Scenario("nights", (
        SetTime(12000), Wake(settle=40),
        *brought('{id:"minecraft:villager",%s}' % DATA),
        AwaitClock(18000, 6100), Snapshot("night"),
        AwaitClock(24000, 6100),
        Present(VILLAGER, LOW, HIGH, {"nbt": {SLEPT: {"at_least": 1}}},
                count=3, name="slept"),
        AwaitClock(48600, 24700),
        Present(GOLEM, LOW, HIGH, at_least=1, within=60000, name="day3"),
        Holds((-1, 0, 9), IRON, at_least=3, within=2400, since="step",
              name="iron"),
        *ending()), plan=Plan(environment="turning", leaves=LEAVES))


class ScenarioTests(Captured):
    """What the game is asked, held step for step to the design: a weakened
    scenario passes the game too, and would be vendored as the proof."""

    def test_each_scenario_is_the_designs(self):
        found = IronFarm().scenarios()
        self.assertEqual([s.name for s in found], ["golems", "nights"])
        for scenario, wanted in zip(found, (golems(), nights())):
            with self.subTest(scenario=scenario.name):
                self.assertEqual(scenario.steps, wanted.steps)
                self.assertEqual(scenario.plan, wanted.plan)
        self.assertEqual(IronFarm().twin_scenarios(), (golems(),))
        self.assertFalse(hasattr(IronFarm, "stages"))

    def test_the_watch_holds_the_first_villager_in_the_slots_line(self):
        # The glass is at head height on every side of its cell but the
        # slot's, which is open to the zombie's head.
        made = IronFarm().circuit()
        self.assertEqual({(0, 9, 3), (2, 9, 3), (1, 9, 4)},
                         set(IronFarm.WATCH))
        for z in range(4):
            self.assertEqual(made.volume.get((1, 9, z)), "clear")
        self.assertNotEqual(IronFarm().twin().volume.get((1, 9, 1)), "clear")

    def test_its_cases_compile_and_a_launch_has_the_ticks(self):
        cases = []
        for name, circuit, scenarios, expect in IronFarm().cases():
            cases += pm.compile_circuit_cases(name, "ironworks", circuit,
                                              scenarios, expect=expect,
                                              data_version=DV)
        self.assertEqual(len(cases), 24)
        self.assertEqual({(case.rule, case.local.name, case.expect)
                          for case in cases},
                         {("iron_farm", "golems", "pass"),
                          ("iron_farm", "nights", "pass"),
                          ("iron_farm_twin", "golems", "fail")})
        self.assertFalse(any(case.positional for case in cases))
        self.assertEqual(pm.stage_faults(cases), [])
        for case in cases:
            with self.subTest(case=case.id):
                wakes = [step for step in case.local.steps
                         if isinstance(step, Wake)]
                self.assertEqual(wakes, [Wake(settle=40)])
                times = [i for i, step in enumerate(case.local.steps)
                         if isinstance(step, SetTime)]
                self.assertEqual(times, [0] if case.local.name == "nights"
                                 else [])
                self.assertEqual(pm.runnable_faults(case, DV, repeats=5), [])
        self.assertEqual(pm.serial_ticks(nights()), 99340)
        self.assertLessEqual(5 * pm.serial_ticks(IronFarm().scenarios()[1]),
                             500000)


#: Two frames the standing checks are made in: as designed, and turned and
#: mirrored both.
TWO = (Frame(AT, "south"), Frame((20, FLOOR, 8), "west", mirrored=True))


def routes(cells, nets) -> list:
    return redstone.unreached_items(PlanView.of(cells), nets,
                                    cells=sorted(cells))


class StandingTests(MachineSceneCase):
    """The placed farm laid over the stone scene as a plan, nothing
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

    def test_a_block_over_a_summons_is_refused(self):
        for frame in TWO:
            for up in (12, 13):
                with self.subTest(frame=frame, up=up):
                    directory, _ = self.scene()
                    level_difficulty(directory, "normal")
                    save = MinecraftSave.load(directory)
                    placed = IronFarm().turned(frame)
                    at = placed.world_cell((1, up, 3))
                    save.set_block(*at, GLASS)
                    b = Builder(save)
                    for dig in (False, True):
                        with self.assertRaises(Refused) as refused:
                            b.machine(placed, proof="static", dig=dig,
                                      walk=False)
                        self.assertIn(
                            f"{at} holds {GLASS}, in the space the machine "
                            f"keeps clear", str(refused.exception))
                        self.assertEqual(len(refused.exception.faults), 1)
                    self.assertEqual(b.journal.chunks(), ())

    def test_its_water_is_settled_and_held(self):
        for frame in TWO:
            for made in (IronFarm().circuit(), IronFarm().twin()):
                with self.subTest(frame=frame, name=made.name):
                    cells = made.turned(frame).world_cells()
                    self.assertEqual(settled(self.save, cells), [])
                    found = contained(self.save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))
        # And each can fail: a flow off its level, a wall out.
        placed = IronFarm().turned(TWO[0])
        cells = dict(placed.world_cells())
        cells[placed.world_cell((1, 11, 4))] = BlockState.parse(
            "minecraft:water[level=2]")
        self.assertTrue(settled(self.save, cells))
        cells = dict(placed.world_cells())
        del cells[placed.world_cell((-1, 11, 4))]
        self.assertTrue(contained(self.save, cells).leaks)

    def test_its_lava_is_boxed_and_lights_nothing(self):
        for frame in TWO:
            placed = IronFarm().turned(frame)
            lava = [placed.world_cell(cell)
                    for cell in box((0, 3, 8), (3, 3, 9))]
            cells = dict(placed.world_cells())
            with self.subTest(frame=frame):
                self.assertEqual(ecology.lava_faults(
                    PlanView.over(self.save, overlay=cells), lava), [])
                for near in lava:
                    self.assertEqual(ecology.unwalled(cells, near), [])
        # A fan gone lets the lava over it down, and the check says so.
        placed = IronFarm().turned(TWO[0])
        cells = dict(placed.world_cells())
        cells[placed.world_cell((1, 2, 8))] = BlockState(AIR)
        faults = ecology.lava_faults(
            PlanView.over(self.save, overlay=cells),
            [placed.world_cell(cell) for cell in box((0, 3, 8), (3, 3, 9))])
        self.assertEqual(len(faults), 1)
        self.assertIn("open under it", faults[0])

    def test_the_game_keeps_every_block_and_the_chest_opens(self):
        placed = IronFarm().turned(TWO[0])
        cells = dict(placed.world_cells())
        self.assertEqual(unsupported(self.save, *self.corners(placed),
                                     overlay=cells), [])
        cells[placed.world_cell((-1, 1, 9))] = BlockState(STONE)
        found = unsupported(self.save, *self.corners(placed), overlay=cells)
        self.assertIn("blocked chest", [f.kind for f in found])

    def test_no_cell_of_its_claim_spawns_a_monster(self):
        for frame in TWO:
            placed = IronFarm().turned(frame)
            claim = set(placed.claim())

            def listed(cells):
                return {(s.x, s.y, s.z) for s in spawnable(
                    self.save, *self.corners(placed), overlay=cells)} & claim

            # The claim's cleared cells are air, whatever the scene has.
            cells = dict.fromkeys(placed.world_volume(), BlockState(AIR))
            cells.update(placed.world_cells())
            with self.subTest(frame=frame):
                self.assertEqual(listed(cells), set())
                # The check can fail: its lamps out, the room is dark.
                for lamp in IronFarm.LAMPS:
                    cells[placed.world_cell(lamp)] = BlockState(STONE)
                self.assertIn(placed.world_cell((1, 8, 3)), listed(cells))

    def test_what_a_golem_drops_reaches_the_chest(self):
        for frame in TWO:
            placed = IronFarm().turned(frame)
            nets = [(net.name,
                     tuple(placed.world_cell(cell) for cell in net.sources),
                     tuple(placed.world_cell(cell) for cell in net.sinks))
                    for net in placed.nets]
            cells = dict(placed.world_cells())
            with self.subTest(frame=frame):
                self.assertEqual(routes(cells, nets), [])
                away = placed.world_cell((3, 0, 8))
                cells[away] = cells[placed.world_cell((0, 0, 8))]
                self.assertIn("stranded",
                              [f.kind for f in routes(cells, nets)])


if __name__ == "__main__":
    unittest.main()
