"""ShearStation, the later track's group 14's shear station (DESIGN.md
section 4.3): a sheep on a block of turf ringed by grass, an observer
watching the turf, and a dispenser of shears that shears the sheep each
time it eats, a hopper cart under the turf gathering the wool into a chest.

* the rule as a value: its cells held to the design's table and to the
  prototype ``farm.station`` that ``farm1`` and the review's ``rv4`` ran,
  but for the two cells the design changed (glowstone over the dispenser,
  glass over the chest); its ports, nets, pens and bin; its twin, the
  observer turned away, apart; its circuit and digests in eight frames;
  ``stages()`` met by ``fires``; the casing and shears refusals; and its
  cases compiled through the probe with no stage fault;
* standing in the stone scene, nothing written: nothing beside the turf
  acts on the neighbor update a ``Place`` gives it, block light 9 or more
  over every ring block and the turf, ``survey.spawnable`` listing no cell
  of its claim, and nothing it lays unsupported;
* written and worn: a dispenser holding shears that have sheared, as the
  game read one back in ``fixtures/machines/seeded/herds.json``, reads as
  the rule's shears, so the station verifies at rest and a session over it
  writes none of its shears, while a pair that has broken is named.

Nothing here starts the game.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import shears as shears_module  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, STAND_INS, Grow, Place, Spawn, Wake, unmet_stand_ins)
from heaton_voxel.craft.build.machines.shears import ShearStation  # noqa: E402
from heaton_voxel.craft.build.machines.stock import SHEARS, SHEEP  # noqa: E402
from heaton_voxel.craft.contents import Contents, Stack  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.survey import spawnable, unsupported  # noqa: E402
from heaton_voxel.nbt import NBTError, TagCompound, TagInt, TagString  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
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

GLASS = "minecraft:glass"
STONE = "minecraft:stone"
GRASS = "minecraft:grass_block[snowy=false]"
DIRT = "minecraft:dirt"
GLOWSTONE = "minecraft:glowstone"
OBSERVER = "minecraft:observer[facing={},powered=false]"
DISPENSER = "minecraft:dispenser[facing=south,triggered=false]"
WIRE = ("minecraft:redstone_wire[east=side,north=side,power=0,south=side,"
        "west=side]")

#: Where the station is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)

#: The turf's six neighbors, as offsets.
SIDES = ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))

#: The blocks that do nothing on a neighbor update, which alone may stand
#: beside the turf besides the blocks the signal model judges.
INERT = {"minecraft:air", GLASS, "minecraft:grass_block"}


def design_cells(*, twin: bool = False, casing: str = STONE) -> dict:
    """DESIGN.md 4.3's table, written out here, each cell its state's
    text."""
    found = {
        (1, 0, 2): "minecraft:hopper[enabled=true,facing=east]",
        (2, 0, 2): "minecraft:chest[facing=south,type=single,waterlogged=false]",
        (1, 1, 2): "minecraft:rail[shape=north_south,waterlogged=false]",
        (0, 1, 2): casing, (1, 1, 1): casing, (1, 1, 3): casing,
        (2, 1, 2): GLASS,
        (1, 2, 2): GRASS,
        (1, 2, 1): OBSERVER.format("north" if twin else "south"),
        (1, 2, 0): casing,
        (1, 3, 0): WIRE,
        (1, 3, 1): DISPENSER,
        (1, 4, 1): GLOWSTONE,
    }
    for cell in ((0, 2, 1), (0, 2, 2), (0, 2, 3), (1, 2, 3), (2, 2, 1),
                 (2, 2, 2), (2, 2, 3)):
        found[cell] = GRASS
    for up in (3, 4):
        for cell in ((0, up, 2), (2, up, 2), (1, up, 3)):
            found[cell] = GLASS
    return found


def prototype_cells(*, twin: bool = False) -> dict:
    """``farm.station``, the cells ``farm1`` and ``rv4`` ran, read off its
    own table (local ``(x, y, z)``, y 0 its stone floor) and moved to the
    rule's ``(across, up, out)`` by ``(x - 1, y - 1, z - 1)``."""
    proto = {
        (2, 1, 3): "minecraft:hopper[enabled=true,facing=east]",
        (3, 1, 3): "minecraft:chest[facing=south,type=single,waterlogged=false]",
        (2, 2, 3): "minecraft:rail[shape=north_south,waterlogged=false]",
        (1, 2, 3): STONE, (3, 2, 3): STONE, (2, 2, 4): STONE, (2, 2, 2): STONE,
        (2, 3, 3): GRASS,
        (2, 3, 2): OBSERVER.format("north" if twin else "south"),
        (2, 3, 1): STONE,
        (2, 4, 1): WIRE,
        (2, 4, 2): DISPENSER,
        (2, 5, 2): GLASS,
    }
    for cell in ((1, 3, 2), (1, 3, 3), (1, 3, 4), (2, 3, 4), (3, 3, 2),
                 (3, 3, 3), (3, 3, 4)):
        proto[cell] = GRASS
    for y in (4, 5):
        proto.update({(1, y, 3): GLASS, (3, y, 3): GLASS, (2, y, 4): GLASS})
    return {(x - 1, y - 1, z - 1): text for (x, y, z), text in proto.items()}


def said(circuit) -> dict:
    return {cell: str(state.canonical()) for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


class RuleTests(unittest.TestCase):

    def test_it_lays_the_design_table(self):
        made = ShearStation().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(len(made.blocks), 26)
        (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
        self.assertEqual((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1), (3, 5, 4))

    def test_it_lays_the_prototype_but_for_two_cells(self):
        """``farm.station`` had glass over the dispenser, where the design
        stands glowstone to light the ring, and stone over the chest, which
        a block that conducts shuts (``ChestBlock``)."""
        for twin in (False, True):
            with self.subTest(twin=twin):
                rule = ShearStation()
                made = said(rule.twin() if twin else rule.circuit())
                prototype = canonical(prototype_cells(twin=twin))
                differs = {cell for cell in set(made) | set(prototype)
                           if made.get(cell) != prototype.get(cell)}
                self.assertEqual(differs, {ShearStation.GLOWSTONE,
                                           ShearStation.OVER_CHEST})
                self.assertEqual(prototype[ShearStation.GLOWSTONE], GLASS)
                self.assertEqual(prototype[ShearStation.OVER_CHEST], STONE)

    def test_the_parts_are_the_parts_they_are(self):
        made = ShearStation().circuit()
        kinds = {part.at: part.kind for part in made.parts if part.kind != "cart"}
        self.assertEqual(kinds[ShearStation.TURF], "turf")
        self.assertEqual(kinds[ShearStation.OBSERVER], "observer")
        self.assertEqual(kinds[ShearStation.DISPENSER], "dispenser")
        self.assertEqual(sum(1 for kind in kinds.values() if kind == "turf"), 1)
        carts = [part for part in made.parts if part.kind == "cart"]
        self.assertEqual([(part.at, part.intent["kind"]) for part in carts],
                         [(ShearStation.BIN, "hopper")])
        self.assertEqual(made.bins, (ShearStation.BIN,))
        self.assertEqual(made.needs, ())

    def test_its_dispenser_holds_its_shears(self):
        for count in (1, 4, 9):
            with self.subTest(shears=count):
                made = ShearStation(shears=count).circuit()
                held = made.block_entities[ShearStation.DISPENSER]
                self.assertEqual([slot for slot, _ in held.items],
                                 list(range(count)))
                stacks = [stack for _, stack in held.items]
                self.assertTrue(all((stack.item, stack.count) == (SHEARS, 1)
                                    for stack in stacks))
        self.assertNotEqual(ShearStation(shears=2).circuit().layout_digest(),
                            ShearStation().circuit().layout_digest())

    def test_its_ports_nets_pens_and_volume(self):
        made = ShearStation().circuit()
        ports = made.ports
        self.assertEqual(sorted(ports), ["chest", "shears", "sheep"])
        self.assertEqual((ports["sheep"].cell, ports["sheep"].face,
                          ports["sheep"].kind),
                         (ShearStation.TURF, "up", "entity_in"))
        self.assertEqual((ports["chest"].kind, ports["chest"].stand),
                         (HAND, ShearStation.CHEST_STAND))
        self.assertEqual((ports["shears"].cell, ports["shears"].kind,
                          ports["shears"].walked),
                         (ShearStation.DISPENSER, HAND, False))
        nets = {net.name: net for net in made.nets}
        self.assertEqual(sorted(nets), ["shear", "wool"])
        self.assertEqual((nets["shear"].kind, nets["shear"].sources,
                          nets["shear"].sinks),
                         ("signal", (ShearStation.OBSERVER,),
                          (ShearStation.DISPENSER,)))
        self.assertEqual((nets["wool"].kind, nets["wool"].sources,
                          nets["wool"].sinks),
                         ("items", (ShearStation.HOPPER,), (ShearStation.CHEST,)))
        self.assertEqual(dict(made.pens),
                         dict.fromkeys(ShearStation.SHEEP_CELL, SHEEP))
        self.assertEqual(dict(made.volume), dict.fromkeys(
            sorted(ShearStation.SHEEP_CELL + ShearStation.CHEST_ROOM
                   + ShearStation.OVER_RING), "clear"))
        # The cells over the ring's corners are the ones nothing else
        # covers: each is over a ring block and holds no part.
        ring = set(ShearStation.RING)
        for x, y, z in ShearStation.OVER_RING:
            self.assertIn((x, y - 1, z), ring)
            self.assertNotIn((x, y, z), made.blocks)
        uncovered = {(x, y + 1, z) for x, y, z in ring} - set(made.blocks)
        self.assertEqual(uncovered, set(ShearStation.OVER_RING))

    def test_the_twin_is_the_observer_turned_away(self):
        rule = ShearStation()
        made, twin = rule.circuit(), rule.twin()
        self.assertEqual(said(twin), canonical(design_cells(twin=True)))
        self.assertEqual({cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]},
                         {ShearStation.OBSERVER})
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())
        self.assertEqual(twin.name, "shear station, its observer turned away")

    def test_its_circuit_and_digests_in_eight_frames(self):
        rule = ShearStation()
        placed, twins = set(), set()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                turned = rule.circuit().turned(frame)
                twin = rule.twin().turned(frame)
                self.assertEqual(len(turned.world_cells()), 26)
                self.assertEqual(turned.layout_digest(),
                                 rule.circuit().layout_digest())
                placed.add(turned.placed_digest())
                twins.add(twin.placed_digest())
        self.assertEqual(len(placed), 8)
        self.assertEqual(len(twins), 8)
        self.assertFalse(placed & twins)

    def test_stages_are_declared_and_met_by_fires(self):
        rule = ShearStation()
        by_name = {scenario.name: scenario for scenario in rule.scenarios()}
        self.assertEqual(sorted(by_name), ["fires", "grazes", "shears"])
        stages = rule.stages()
        self.assertEqual(stages, {
            "shears": (),
            "grazes": (Place(ShearStation.TURF, DIRT),
                       Place(ShearStation.TURF, GRASS))})
        signals = [by_name["fires"]]
        for name, declared in stages.items():
            with self.subTest(stage=name):
                self.assertTrue(by_name[name].entities)
                self.assertEqual(unmet_stand_ins(by_name[name], declared,
                                                 signals), ())
        self.assertFalse(by_name["fires"].entities)
        self.assertNotIn("fires", stages)
        # shears' own two Places are fires' two: with no signal scenario
        # they stand for nothing, and grazes' declared steps likewise.
        self.assertTrue(unmet_stand_ins(by_name["shears"], (), []))
        self.assertTrue(unmet_stand_ins(by_name["grazes"], stages["grazes"], []))
        self.assertTrue(all(isinstance(step, STAND_INS)
                            for step in stages["grazes"]))

    def test_the_scenarios_open_with_the_default_wake(self):
        rule = ShearStation()
        for scenario in rule.scenarios() + rule.twin_scenarios():
            with self.subTest(scenario=scenario.name):
                wakes = [s for s in scenario.steps if isinstance(s, Wake)]
                self.assertEqual(wakes, [Wake()])
                self.assertIsInstance(scenario.steps[1], Wake)

    def test_who_the_stages_spawn_and_how(self):
        by_name = {s.name: s for s in ShearStation().scenarios()}
        spawns = {name: [s for s in by_name[name].steps if isinstance(s, Spawn)]
                  for name in ("shears", "grazes")}
        self.assertEqual([s.free_will for s in spawns["shears"]], [False])
        self.assertEqual([s.free_will for s in spawns["grazes"]], [True])
        for name, found in spawns.items():
            with self.subTest(stage=name):
                self.assertEqual([s.at for s in found],
                                 [ShearStation.SHEEP_CELL[0]])
        grows = [s for s in by_name["grazes"].steps if isinstance(s, Grow)]
        self.assertEqual(len(grows), 1)
        self.assertEqual((grows[0].low, grows[0].high),
                         (ShearStation.RING[0], ShearStation.RING[-1]))

    def test_its_cases_compile_and_its_stages_raise_no_fault(self):
        rule = ShearStation()
        cases = []
        for name, circuit, scenarios, expect in rule.cases():
            cases += pm.compile_circuit_cases(
                name, "shears", circuit, scenarios, expect=expect,
                stages=rule.stages() if expect == "pass" else None)
        self.assertEqual(len(cases), 32)
        self.assertEqual(pm.stage_faults(cases), [])
        staged = {case.local.name for case in cases if pm.is_stage(case)}
        self.assertEqual(staged, {"shears", "grazes"})
        self.assertTrue(all(case.positional for case in cases))

    def test_its_arithmetic_is_rv4s(self):
        self.assertEqual(dict(ShearStation.arithmetic()["fires"]),
                         {"armed": 2, "armed_again": 2})
        self.assertEqual(ShearStation().measures(),
                         {"fires": {"armed": 2, "armed_again": 2}})

    def test_casing_and_shears_refusals(self):
        for casing in ("minecraft:glass", "minecraft:glowstone",
                       "minecraft:dirt"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError):
                    ShearStation(casing)
        with self.assertRaisesRegex(NBTError, "grass spreads onto dirt"):
            ShearStation("minecraft:dirt")
        with self.assertRaises(TypeError):
            ShearStation(None)
        for count in (0, 10, -1):
            with self.subTest(shears=count):
                with self.assertRaises(NBTError):
                    ShearStation(shears=count)
        for count in (True, 1.0, "1", None):
            with self.subTest(shears=count):
                with self.assertRaises(TypeError):
                    ShearStation(shears=count)
        andesite = ShearStation("minecraft:andesite").circuit()
        self.assertEqual(said(andesite), canonical(design_cells(
            casing="minecraft:andesite")))

    def test_a_value(self):
        rule = ShearStation()
        self.assertEqual(rule, ShearStation("minecraft:stone", 1))
        self.assertNotEqual(rule, ShearStation(shears=2))
        self.assertEqual(hash(rule), hash(ShearStation()))
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(ShearStation(shears=3))),
                         ShearStation(shears=3))
        with self.assertRaises(AttributeError):
            rule.casing = None
        self.assertEqual(shears_module.__all__, ["ShearStation"])

    def test_what_it_says(self):
        rule = ShearStation()
        use = rule.use()
        self.assertNotIn("\n", use)
        words = rule.describe()
        for said_ in ("one sheep a station", "lead off", "cuts it loose",
                      "costs the shears a use", "mob_griefing off",
                      "never turns to dirt", "nothing is shorn", "238"):
            with self.subTest(said=said_):
                self.assertIn(said_, words)
        self.assertIn("lead off", use)
        self.assertIn("mob_griefing off", use)

    def test_a_bitten_turf_is_laid_again_as_grass_and_it_says_so(self):
        """Dirt is the turf's ordinary state between a bite and its
        regrowth. The station names no growth there, so its turf found dirt
        is at rest and the writer lays it again as grass (DESIGN.md G2,
        ``tests.test_group14_writer``'s ``TurfTests``), and a second session
        over a working station writes that one block: what it says, in the
        sentence the example's line carries (``shear_station.described``)."""
        for made in (ShearStation().circuit(), ShearStation().twin()):
            with self.subTest(circuit=made.name):
                self.assertNotIn(ShearStation.TURF, made.grows)
                self.assertEqual([part.at for part in made.parts
                                  if part.kind == "turf"],
                                 [ShearStation.TURF])
        lines = ShearStation().describe().splitlines()
        (said,) = [line for line in lines if "bitten block" in line]
        self.assertTrue(said.startswith("The ring of grass grows"))
        self.assertIn("writes it back as grass", said)
        self.assertIn("gives the observer no update", said)
        self.assertEqual(len(lines), 7)


def placed(frame=None, *, twin=False):
    rule = ShearStation()
    made = rule.twin() if twin else rule.circuit()
    return made.turned(frame or Frame(AT, "south"))


class StandingTests(MachineSceneCase):
    """The placed station laid over the stone scene as a plan, nothing
    written."""

    def _box(self, station):
        (x0, y0, z0), (x1, y1, z1) = station.box()
        return (x0 - 1, y0 - 1, z0 - 1), (x1 + 1, y1 + 1, z1 + 1)

    def test_nothing_beside_the_turf_acts_on_a_neighbor_update(self):
        """A ``Place`` gives the turf's six neighbors a neighbor update
        (fact 14): each is a block no update moves -- air, glass, grass --
        or one the signal model judges and whose neighbor update does
        nothing. The observer is among them, and it answers the turf's
        change by its shape update alone."""
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            station = placed(frame)
            turf = station.world_cell(ShearStation.TURF)
            observer = station.world_cell(ShearStation.OBSERVER)
            for text in (DIRT, GRASS):
                cells = dict(station.world_cells())
                for cell in ShearStation.SHEEP_CELL:
                    cells[station.world_cell(cell)] = BlockState("minecraft:air")
                cells[turf] = BlockState.parse(text)
                view = PlanView.of(cells)
                watched = []
                for dx, dy, dz in SIDES:
                    cell = (turf[0] + dx, turf[1] + dy, turf[2] + dz)
                    with self.subTest(frame=frame, turf=text, cell=cell):
                        found = redstone.next_update(view, cell)
                        if isinstance(found, redstone.Update):
                            self.assertEqual((found.neighbor, found.more), ((), ()))
                            self.assertEqual(found.shape, ())
                            if found.watch:
                                watched.append(cell)
                        else:
                            self.assertIn(cells[cell].name, INERT)
                self.assertEqual(watched, [observer])

    def test_the_ring_and_the_turf_are_lit_nine_or_more(self):
        """Grass spreads only with raw brightness 9 over it
        (``SpreadingSnowyBlock.randomTick``); the glowstone gives every
        ring block and the turf that by night."""
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "east", mirrored=True)):
            station = placed(frame)
            low, high = self._box(station)
            field = simulate_block_light(save, low, high,
                                         overlay=station.world_cells())
            for local in ShearStation.RING + (ShearStation.TURF,):
                x, y, z = station.world_cell(local)
                with self.subTest(frame=frame, cell=local):
                    self.assertGreaterEqual(field.level(x, y + 1, z), 9)

    def test_without_its_glowstone_the_ring_is_dark(self):
        _, save = self.scene()
        station = placed()
        low, high = self._box(station)
        cells = dict(station.world_cells())
        cells[station.world_cell(ShearStation.GLOWSTONE)] = BlockState(GLASS)
        field = simulate_block_light(save, low, high, overlay=cells)
        x, y, z = station.world_cell(ShearStation.RING[0])
        self.assertLess(field.level(x, y + 1, z), 9)

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        for twin in (False, True):
            station = placed(twin=twin)
            low, high = self._box(station)
            found = spawnable(save, low, high, overlay=station.world_cells())
            claim = station.claim()
            with self.subTest(twin=twin):
                self.assertEqual([s for s in found if (s.x, s.y, s.z) in claim],
                                 [])

    def test_nothing_it_lays_is_unsupported(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            station = placed(frame)
            low, high = self._box(station)
            with self.subTest(frame=frame):
                self.assertEqual(unsupported(save, low, high,
                                             overlay=station.world_cells()), [])


#: The dispenser of a shear station that has shorn once, as the game's test
#: server read it back in the seeded run of ``fixtures/machines/seeded/
#: herds.json`` (its ``last_2`` snapshot), at DataVersion 5141.
WORN = ('{Items:[{Slot:0b,components:{"minecraft:damage":1},count:1,'
        'id:"minecraft:shears"}],components:{}}')

#: The DataVersion that read it.
DV = 5141


def dispenser_tag(text: str, kind: str = "minecraft:dispenser") -> TagCompound:
    """A block entity of ``kind`` holding what ``text`` holds."""
    tag = parse_snbt(text)
    return TagCompound([("id", TagString(kind)),
                        *((key, value) for key, value in tag.items()
                          if key != "id")])


def worn(damage, *, kind: str = "minecraft:dispenser", extra=()) -> TagCompound:
    """:data:`WORN` at ``damage``, its stack carrying ``extra`` beside it."""
    components = ",".join([f'"minecraft:damage":{damage}', *extra])
    return dispenser_tag(WORN.replace('"minecraft:damage":1', components), kind)


class WornShearsTests(MachineSceneCase):
    """Each shearing wears the pair by 1 (``ShearDispenseBehavior``'s
    ``hurtAndBreak(1, ...)``, javap 26.4.1), stored as its
    ``minecraft:damage``: in a dispenser that wear is play, so a station
    that has shorn is still at rest."""

    RULE = Contents.dispenser({0: Stack(SHEARS, 1)})

    def test_the_games_worn_pair_reads_as_the_rules_shears(self):
        found = Contents.read(dispenser_tag(WORN), DV)
        self.assertFalse(found.raw)
        self.assertEqual(found, self.RULE)
        self.assertEqual(found.describe(), "1 shears in slot 0")

    def test_every_wear_short_of_breaking_is_play_and_nothing_else(self):
        """Damage 1 to 237 reads as the rule's shears: shears take 238 uses
        (``Items``: ``durability(238)``). Damage 0, which the game never
        stores, 238, a byte, anything beside the damage, and worn shears in
        any other block entity read raw, as before."""
        for damage in (1, 100, 237):
            with self.subTest(damage=damage):
                self.assertEqual(Contents.read(worn(damage), DV), self.RULE)
        for tag in (worn(0), worn(238), worn("1b"),
                    worn(1, extra=('"minecraft:custom_name":"Clip"',)),
                    worn(1, kind="minecraft:dropper"),
                    worn(1, kind="minecraft:chest")):
            with self.subTest(tag=tag):
                self.assertTrue(Contents.read(tag, DV).raw)
        for slots in ({0: 1, 4: 7}, {8: 200}):
            items = ",".join(
                f'{{Slot:{slot}b,components:{{"minecraft:damage":{damage}}},'
                f'count:1,id:"minecraft:shears"}}'
                for slot, damage in slots.items())
            with self.subTest(slots=slots):
                self.assertEqual(
                    Contents.read(dispenser_tag(f"{{Items:[{items}],"
                                                f"components:{{}}}}"), DV),
                    Contents.dispenser({slot: Stack(SHEARS, 1)
                                        for slot in slots}))

    def written(self, damage=None):
        """The station written in the stone scene, its dispenser's pair
        worn ``damage`` uses (none: left out), saved and loaded again."""
        directory, save = self.scene()
        station = placed()
        doorstep = station.world_cell(ShearStation.CHEST_STAND)
        b = Builder(save)
        b.machine(station, doorstep=doorstep, dig=True)
        b.finish()
        save.save()
        save = MinecraftSave.load(directory)
        dispenser = station.world_cell(ShearStation.DISPENSER)
        held = save.container_inventory(*dispenser)
        after = held.copy()
        after.slots = {} if damage is None else {0: TagCompound([
            ("id", TagString(SHEARS)), ("count", TagInt(1)),
            ("components", TagCompound([("minecraft:damage",
                                         TagInt(damage))]))])}
        save.set_container_inventory(held, after)
        save.save()
        return directory, MinecraftSave.load(directory), station, doorstep

    def test_a_station_that_has_shorn_is_at_rest_and_laid_again_as_it_is(self):
        directory, save, station, doorstep = self.written(damage=5)
        self.assertEqual(station.verify(save, at_rest=True), [])
        b = Builder(save)
        result = b.machine(station, doorstep=doorstep, dig=True)
        lines = result.describe().splitlines()
        self.assertIn("0 written", lines[0])
        self.assertIn("block entities written: 0; entities written: 0 "
                      "(1 already standing)", lines)
        self.assertFalse([line for line in lines
                          if "does not read" in line], lines)
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        tile = PlanView.over(save).block_entity(
            station.world_cell(ShearStation.DISPENSER))
        self.assertEqual(tile["Items"][0]["components"]["minecraft:damage"], 5)

    def test_a_pair_that_has_broken_is_named(self):
        """The last use of a pair breaks it and leaves its slot empty:
        that is other contents than the rule's, which a check at rest
        names."""
        directory, save, station, doorstep = self.written(damage=None)
        cell = station.world_cell(ShearStation.DISPENSER)
        self.assertEqual(station.verify(save, at_rest=True),
                         [f"{cell}: its minecraft:dispenser holds empty, "
                          f"where the rule has 1 shears in slot 0"])


if __name__ == "__main__":
    unittest.main()
