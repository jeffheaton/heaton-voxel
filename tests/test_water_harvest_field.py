"""WaterHarvestField, the later track's group 13's field the water harvests
(DESIGN.md section 4.2): 8 by 8 ripe crops on a raised bed of moist
farmland between glass walls, eight dispensers behind its first row each
holding a water bucket, one floor lever and one line of dust behind them,
a row of hoppers past the last row into a chest.

* the rule as a value: its cells in wheat, carrots and potatoes held to
  the design's table, written out here cell by cell (the prototype's 273,
  which the design's and the review's runs ran), 17 block entities; its
  roles, ports, nets, volume and 64 light needs; turned, mirrored and
  through a schematic; its twin holding empty buckets; every refusal by
  name; its scenarios step for step, compiled through the probe in eight
  frames, each case alone in its batch and under the clock plan;
* standing in the 26.4.1 stone scene, nothing written:
  ``survey.contained`` and ``survey.settled`` find nothing, the static
  signal model finds it at rest and the ``flood`` net reached at both
  lever positions, and the way in over the step holds;
* written by ``Builder.machine`` at ``proof="static"``: every check
  passed, the flood named not judged and nothing said of a detector, a
  clock or a chunk border, and refused under a roof in the crop's words.

Nothing here starts the game.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    fields, mixin, proven, stock)
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.fields import (  # noqa: E402
    WaterHarvestField)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, AwaitClock, Expect, Holds, Lying, SetTime, Snapshot, Still,
    Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import contained, settled  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests import test_machine  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
WHEAT = "minecraft:wheat"
PLANTS = ("minecraft:wheat", "minecraft:carrots", "minecraft:potatoes")

#: Where the field is stood: the floor block under its first farmland. Its
#: box, x 6..17 and z 6..18, crosses the chunk borders x=16 and z=16.
AT = (8, FLOOR, 8)

#: How a fault of the crop's light opens, for the crop at local (0, 1, 0)
#: of a field laid at :data:`AT`.
CROP_LIGHT = ("the crop at (8, 65, 8) needs light, raw brightness 8 at its "
              "own cell (CropBlock.canSurvive), which this writer gives it "
              "only by open sky")

#: The flood's not-judged line (DESIGN.md W3).
FLOOD = ("the flood: where the water its dispensers lay runs, what it "
         "breaks and carries, and that they take it back -- nothing here "
         "fires a dispenser")


def design_cells(plant: str = WHEAT, casing: str = STONE) -> dict:
    """DESIGN.md 4.2's table, written out here, each cell its state's text:
    every cell but the dust, whose sides and power the circuit settles
    (:func:`design_dust`)."""
    found = {}
    for across in range(8):
        for out in range(8):
            found[(across, 0, out)] = "minecraft:farmland[moisture=7]"
            ripe = 3 if plant == "minecraft:beetroots" else 7
            found[(across, 1, out)] = f"{plant}[age={ripe}]"
    for source in ((-1, 0, 3), (8, 0, 3)):
        found[source] = "minecraft:water[level=0]"
        found[(source[0], -1, 3)] = casing
    found[(-2, 0, 3)] = GLASS
    found[(9, 0, 3)] = GLASS
    for across in (-1, 8):
        for out in range(-2, 10):
            if (across, 0, out) not in found and (across, out) != (8, 8):
                found[(across, 0, out)] = casing
    for across in range(8):
        found[(across, 0, -1)] = casing
        found[(across, 0, -2)] = casing
        found[(across, 1, -2)] = casing
        found[(across, 1, -1)] = ("minecraft:dispenser[facing=south,"
                                  "triggered=false]")
        found[(across, 2, -1)] = GLASS
    found[(-1, 1, -2)] = casing
    found[(-1, 2, -2)] = ("minecraft:lever[face=floor,facing=north,"
                          "powered=false]")
    for across in (-1, 8):
        for out in range(-1, 9):
            found[(across, 1, out)] = GLASS
            found[(across, 2, out)] = GLASS
    for across in range(8):
        found[(across, 0, 8)] = "minecraft:hopper[enabled=true,facing=east]"
    found[(8, 0, 8)] = ("minecraft:chest[facing=east,type=single,"
                        "waterlogged=false]")
    for across in range(8):
        found[(across, 0, 9)] = GLASS
    for across in range(-1, 9):
        found[(across, 1, 9)] = GLASS
    found[(3, 0, 10)] = GLASS
    return found


def design_dust() -> tuple:
    """The line's eight dust cells."""
    return tuple((across, 2, -2) for across in range(8))


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


def frames() -> tuple:
    return tuple(Frame(AT, facing, mirrored=mirrored)
                 for facing, mirrored in FRAMES)


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_design_table_in_each_plant(self):
        for plant in PLANTS + ("minecraft:beetroots",):
            with self.subTest(plant=plant):
                made = WaterHarvestField(plant).circuit()
                got = said(made)
                dust = {cell: got.pop(cell) for cell in design_dust()}
                self.assertEqual(got, canonical(design_cells(plant)))
                for cell, text in dust.items():
                    state = BlockState.parse(text)
                    self.assertEqual((state.name, state.properties["power"]),
                                     ("minecraft:redstone_wire", "0"), cell)

    def test_273_blocks_and_17_block_entities_in_a_box_12_by_4_by_13(self):
        for plant in PLANTS:
            with self.subTest(plant=plant):
                made = WaterHarvestField(plant).circuit()
                self.assertEqual(len(made.blocks), 273)
                self.assertEqual(len(made.block_entities), 17)
                placed = made.at(0, 0, 0)
                self.assertEqual(placed.box(), ((-2, 0, -2), (9, 3, 10)))

    def test_its_block_entities(self):
        made = WaterHarvestField().circuit()
        kinds = {}
        for part in made.parts:
            if part.contents is not None:
                kinds.setdefault(part.kind, []).append(part)
        self.assertEqual({kind: len(found) for kind, found in kinds.items()},
                         {"dispenser": 8, "hopper": 8, "chest": 1})
        for part in kinds["dispenser"]:
            self.assertEqual([(stack.item, stack.count)
                              for _, stack in part.contents.items],
                             [(stock.WATER_BUCKET, 1)])
        for part in kinds["hopper"] + kinds["chest"]:
            self.assertEqual(list(part.contents.items), [])

    def test_its_roles_are_line_on_every_casing_cell(self):
        made = WaterHarvestField().circuit()
        casing = {cell for cell, text in design_cells().items()
                  if text == STONE}
        self.assertEqual(len(casing), 48)
        self.assertEqual(made.roles, dict.fromkeys(casing, "line"))
        self.assertEqual(set(made.casing), casing)

    def test_its_ports_nets_volume_and_needs(self):
        rule = WaterHarvestField()
        made = rule.circuit()
        self.assertEqual(
            {name: (port.cell, port.face, port.kind, port.stand)
             for name, port in made.ports.items()},
            {"flood": ((-1, 2, -2), "west", "hand", (-2, -1, -2)),
             "out": ((8, 0, 8), "east", "hand", (9, -1, 8))})
        self.assertEqual(
            {net.name: (net.kind, net.sources, net.sinks)
             for net in made.nets},
            {"flood": ("signal", ((-1, 2, -2),),
                       tuple((a, 1, -1) for a in range(8))),
             "catch": ("items", tuple((a, 0, 8) for a in range(8)),
                       ((8, 0, 8),))})
        clear = {(a, 2, o) for a in range(8) for o in range(8)}
        clear |= {(a, u, 8) for a in range(8) for u in (1, 2)}
        clear |= {(-2, 0, -2), (-2, 1, -2), (9, 0, 8), (9, 1, 8)}
        self.assertEqual(made.volume, dict.fromkeys(clear, "clear"))
        self.assertEqual(made.needs, tuple(("light", (a, 1, o))
                                           for a in range(8)
                                           for o in range(8)))
        self.assertEqual(rule.DOORSTEP, (-3, -1, -2))
        nets = {net.name: net for net in made.nets}
        self.assertEqual(rule.dispensers, nets["flood"].sinks)
        self.assertEqual(rule.hoppers, nets["catch"].sources)
        self.assertEqual(set(rule.crops), {(a, 1, o) for a in range(8)
                                           for o in range(8)})
        self.assertEqual(set(rule.bed), {(a, 0, o) for a in range(8)
                                         for o in range(8)})

    def test_turned_in_eight_frames_one_layout(self):
        made = WaterHarvestField().circuit()
        placed = [made.turned(frame) for frame in frames()]
        self.assertEqual({p.unplaced().layout_digest() for p in placed},
                         {made.layout_digest()})
        self.assertEqual(len({p.placed_digest() for p in placed}), 8)
        for p in placed:
            self.assertEqual(len(p.world_cells()), 273)
            self.assertEqual(len(p.world_needs()), 64)

    def test_mirrored_twice_it_is_itself(self):
        made = WaterHarvestField().circuit()
        mirrored = made.mirrored()
        self.assertNotEqual(said(mirrored), said(made))
        self.assertEqual(len(mirrored.blocks), 273)
        self.assertEqual(mirrored.mirrored(), made)

    def test_through_a_schematic_it_comes_back_itself(self):
        made = WaterHarvestField().circuit()
        back = Circuit.from_schematic(made.to_schematic(proven.DATA_VERSION))
        self.assertEqual(back, made)
        self.assertEqual(back.roles, made.roles)
        placed = made.turned(Frame(AT, "east", mirrored=True))
        again = Circuit.from_schematic(
            placed.to_schematic(proven.DATA_VERSION))
        self.assertEqual(again.placed_class_digest(),
                         placed.placed_class_digest())

    def test_its_twin_holds_empty_buckets_and_nothing_else_differs(self):
        rule = WaterHarvestField()
        made, twin = rule.circuit(), rule.twin()
        self.assertEqual(said(twin), said(made))
        self.assertEqual(twin.name, "water harvest field, its dispensers "
                                    "holding empty buckets")
        for part in twin.parts:
            if part.kind == "dispenser":
                self.assertEqual([(stack.item, stack.count)
                                  for _, stack in part.contents.items],
                                 [(stock.BUCKET, 1)])
        self.assertNotEqual(twin.layout_digest(), made.layout_digest())

    def test_another_plant_and_casing_move_the_layout(self):
        digests = {WaterHarvestField(plant).circuit().layout_digest()
                   for plant in PLANTS}
        self.assertEqual(len(digests), 3)
        andesite = WaterHarvestField(casing="minecraft:andesite").circuit()
        self.assertNotEqual(andesite.layout_digest(),
                            WaterHarvestField().circuit().layout_digest())
        want = canonical(design_cells(casing="minecraft:andesite"))
        want.update({cell: said(andesite)[cell] for cell in design_dust()})
        self.assertEqual(said(andesite), want)


class RefusalTests(unittest.TestCase):

    def test_nether_wart_is_refused_by_name(self):
        for plant in ("minecraft:nether_wart", "nether_wart"):
            with self.subTest(plant=plant):
                with self.assertRaises(NBTError) as caught:
                    WaterHarvestField(plant)
                self.assertEqual(
                    str(caught.exception),
                    f"WaterHarvestField refuses plant={plant}: nether wart "
                    f"stands on minecraft:soul_sand, not farmland, and the "
                    f"bed is farmland. A row of nether wart cut by pistons "
                    f"is PistonHarvester's")

    def test_anything_else_is_no_farmland_crop(self):
        for plant in ("minecraft:stone", "minecraft:torchflower_crop",
                      "minecraft:wheat[age=7]", "minecraft:carrot"):
            with self.subTest(plant=plant):
                with self.assertRaises(NBTError) as caught:
                    WaterHarvestField(plant)
                self.assertEqual(
                    str(caught.exception),
                    f"WaterHarvestField refuses plant={plant}: it is no "
                    f"farmland crop of parts.CROPS (minecraft:wheat, "
                    f"minecraft:carrots, minecraft:potatoes, "
                    f"minecraft:beetroots) -- a crop the water breaks, by "
                    f"its id")
        for plant in (5, None, BlockState("minecraft:wheat")):
            with self.subTest(plant=plant):
                with self.assertRaises(TypeError):
                    WaterHarvestField(plant)

    def test_a_plant_by_its_word(self):
        for plant in PLANTS + ("minecraft:beetroots",):
            word = plant.split(":", 1)[1]
            self.assertEqual(WaterHarvestField(word), WaterHarvestField(plant))
            self.assertEqual(WaterHarvestField(word).plant, plant)

    def test_a_bubble_column_casing_is_refused_by_name(self):
        for casing in ("minecraft:soul_sand", "minecraft:magma_block"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    WaterHarvestField(casing=casing)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    f"WaterHarvestField refuses casing={casing}: it is of "
                    f"the game's bubble column tags"), words)
                self.assertIn("keeps no farmland moist", words)

    def test_blue_ice_is_refused_by_name(self):
        with self.assertRaises(NBTError) as caught:
            WaterHarvestField(casing="minecraft:blue_ice")
        words = str(caught.exception)
        self.assertTrue(words.startswith(
            "WaterHarvestField refuses casing=minecraft:blue_ice: the side "
            "strips stand beside the two sources"), words)
        self.assertIn("brittle ice", words)

    def test_a_casing_unfit_as_line_is_refused_in_the_roles_words(self):
        for casing, why in (("minecraft:sand",
                             "it falls where nothing holds it up"),
                            ("minecraft:redstone_block",
                             "it gives a signal of its own, which would "
                             "power the line")):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    WaterHarvestField(casing=casing)
                self.assertEqual(str(caught.exception),
                                 f"WaterHarvestField refuses casing={casing}: "
                                 f"{why}")

    def test_a_mix_a_material_and_no_block(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        for casing in (mix, Material(STONE), None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    WaterHarvestField(casing=casing)


class StandingTests(MachineSceneCase):
    """The placed field laid over the stone scene as a plan, nothing
    written."""

    def test_its_water_is_contained_and_settled(self):
        _, save = self.scene()
        for plant in (WHEAT, "minecraft:potatoes"):
            for frame in (Frame(AT, "south"), Frame(AT, "west",
                                                    mirrored=True)):
                with self.subTest(plant=plant, frame=frame):
                    cells = WaterHarvestField(plant).turned(
                        frame).world_cells()
                    found = contained(save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))
                    self.assertEqual(settled(save, cells), [])

    def test_a_source_opened_is_a_leak(self):
        """The check can fail: the glass beside a source taken out, the
        source runs."""
        _, save = self.scene()
        field = WaterHarvestField().turned(Frame(AT, "south"))
        cells = dict(field.world_cells())
        del cells[field.world_cell((-2, 0, 3))]
        self.assertTrue(contained(save, cells).leaks)

    def test_at_rest_and_the_flood_reached_at_both_lever_positions(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed = WaterHarvestField().turned(frame)
                cells = dict(placed.world_cells())
                view = PlanView.of(cells)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual((report.faults, report.jammed,
                                  report.unjudged), ((), (), ()))
                nets = [(net.name, net.sources, net.sinks)
                        for net in placed.world_nets() if net.kind == "signal"]
                self.assertEqual(
                    redstone.unreached(view, nets, cells=list(cells)), [])
                # The lever thrown, the circuit settled there: thrown back,
                # every dispenser changes again.
                lever = placed.world_cell(WaterHarvestField.LEVER)
                thrown = redstone.worked(cells[lever])
                found = redstone.settle(view, list(cells),
                                        forced={lever: thrown})
                on = dict(cells)
                on.update({cell: state for cell, state in found.states.items()
                           if isinstance(state, BlockState)})
                on[lever] = thrown
                for cell in WaterHarvestField().dispensers:
                    self.assertEqual(
                        on[placed.world_cell(cell)].properties["triggered"],
                        "true")
                self.assertEqual(
                    redstone.unreached(PlanView.of(on), nets, cells=list(on)),
                    [])

    def test_a_dispenser_off_the_line_is_unreached(self):
        """The check can fail: one dust of the line taken out leaves the
        dispensers past it dark."""
        placed = WaterHarvestField().turned(Frame(AT, "south"))
        cells = dict(placed.world_cells())
        cells[placed.world_cell((3, 2, -2))] = BlockState("minecraft:air")
        view = PlanView.of(cells)
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets() if net.kind == "signal"]
        found = redstone.unreached(view, nets, cells=list(cells))
        dark = sorted(f.cell for f in found if f.kind == "unreached")
        self.assertEqual(dark, sorted(placed.world_cell((a, 1, -1))
                                      for a in range(3, 8)))

    def test_the_way_in_over_the_step_holds(self):
        _, save = self.scene()
        rule = WaterHarvestField()
        for frame in frames()[::2]:
            with self.subTest(frame=frame):
                self.assertEqual(rule.passage(rule.turned(frame), save), [])
                self.assertEqual(rule.passage(rule.twin().turned(frame),
                                              save), [])

    def test_a_block_over_the_step_shuts_the_way_in(self):
        _, save = self.scene()
        rule = WaterHarvestField()
        placed = rule.turned(Frame(AT, "south"))
        over = placed.world_cell((3, 1, 10))
        save.set_block(*over, BlockState(STONE))
        ground = placed.world_cell(WaterHarvestField.GROUND)
        self.assertEqual(rule.passage(placed, save),
                         [f"nobody climbs in over the step from {ground} "
                          f"onto the bed and back"])
        save.set_block(*over, BlockState("minecraft:air"))
        save.set_block(ground[0], ground[1] + 1, ground[2], BlockState(STONE))
        self.assertEqual(len(rule.passage(placed, save)), 1)

    def test_passage_reads_only_a_placed_circuit_of_its_own(self):
        _, save = self.scene()
        rule = WaterHarvestField()
        for wrong in (rule.circuit(), WaterHarvestField(
                "minecraft:carrots").turned(Frame(AT, "south")), None):
            with self.subTest(wrong=wrong):
                with self.assertRaises(NBTError):
                    rule.passage(wrong, save)


class ScenarioTests(unittest.TestCase):

    def test_harvest_step_for_step(self):
        (scenario,) = WaterHarvestField("minecraft:carrots").scenarios()
        self.assertEqual(scenario.name, "harvest")
        steps = scenario.steps
        lever = (-1, 2, -2)
        self.assertEqual(steps[:16], (
            SetTime(6000), AwaitClock(6000, 0),
            Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
            Use(lever),
            Expect((0, 1, 0), {"level": "0"}, block="minecraft:water",
                   within=10, name="flooded"),
            Expect((7, 1, 7), {"level": "7"}, block="minecraft:water",
                   within=80, name="reached"),
            Lying((0, 1, 0), (7, 2, 7), None, 0, within=800,
                  name="carried"),
            Use(lever), Wait(10), Use(lever),
            Expect((0, 1, 0), block="minecraft:air", within=10,
                   name="taken"),
            Still(timeout=600, name="dry"), Use(lever),
            Holds((0, 1, -1), stock.WATER_BUCKET, 1)))
        self.assertEqual(steps[16:23],
                         tuple(Holds((a, 1, -1), stock.WATER_BUCKET, 1)
                               for a in range(1, 8)))
        bed = steps[23:23 + 128]
        self.assertEqual(bed, tuple(
            step for a in range(8) for o in range(8)
            for step in (Expect((a, 1, o), block="minecraft:air"),
                         Expect((a, 0, o), {"moisture": "7"},
                                block="minecraft:farmland"))))
        self.assertEqual(steps[151:], (
            Wait(3200),
            Holds((8, 0, 8), stock.CARROT, at_least=128, at_most=320,
                  name="crop"),
            *(Holds((a, 0, 8), None, 0) for a in range(8)),
            Lying((-2, 0, -2), (9, 2, 10), None, 0, name="none_left")))

    def test_the_chest_is_read_once_exact_for_wheat_and_ranges_else(self):
        def chest(plant):
            (scenario, *_) = WaterHarvestField(plant).scenarios()
            return [step for step in scenario.steps
                    if isinstance(step, Holds) and step.at == (8, 0, 8)]
        self.assertEqual(chest(WHEAT), [
            Holds((8, 0, 8), stock.WHEAT, 64, name="crop"),
            Holds((8, 0, 8), stock.WHEAT_SEEDS, at_least=64, at_most=256,
                  name="seeds")])
        self.assertEqual(chest("minecraft:potatoes"), [
            Holds((8, 0, 8), stock.POTATO, at_least=128, at_most=320,
                  name="crop"),
            Holds((8, 0, 8), stock.POISONOUS_POTATO, at_least=0, at_most=64,
                  name="poisonous")])
        for plant in PLANTS:
            (scenario, *_) = WaterHarvestField(plant).scenarios()
            waits = [step for step in scenario.steps
                     if isinstance(step, Wait)]
            self.assertEqual(waits, [Wait(10), Wait(3200)])

    def test_wheat_is_asked_unconverted_too_under_no_conversion(self):
        harvest, unconverted = WaterHarvestField().scenarios()
        self.assertEqual((harvest.name, unconverted.name),
                         ("harvest", "unconverted"))
        self.assertEqual(harvest.plan.environment, "bench")
        self.assertEqual(unconverted.plan.environment, "no_conversion")
        self.assertEqual(harvest.steps, unconverted.steps)
        for plant in PLANTS[1:]:
            self.assertEqual([s.name for s in
                              WaterHarvestField(plant).scenarios()],
                             ["harvest"])

    def test_every_scenario_opens_on_the_clock(self):
        for plant in PLANTS:
            for scenario in WaterHarvestField(plant).scenarios():
                with self.subTest(plant=plant, scenario=scenario.name):
                    self.assertEqual(scenario.steps[:2],
                                     (SetTime(6000), AwaitClock(6000, 0)))
                    self.assertTrue(scenario.clock)

    def test_the_twin_is_asked_harvest(self):
        rule = WaterHarvestField()
        self.assertEqual(rule.twin_scenarios(), rule.scenarios()[:1])

    def test_the_twin_in_beetroots_is_refused_as_not_run(self):
        with self.assertRaises(NBTError) as caught:
            WaterHarvestField("minecraft:beetroots").twin_scenarios()
        self.assertIn("is not run", str(caught.exception))

    def test_its_measures(self):
        want = {"flooded": 4, "reached": 39, "taken": 4, "dry": 44}
        self.assertEqual(WaterHarvestField().measures(),
                         {"harvest": want, "unconverted": want})
        self.assertEqual(WaterHarvestField("minecraft:carrots").measures(),
                         {"harvest": want})
        self.assertEqual(WaterHarvestField("minecraft:beetroots").measures(),
                         {})

    def test_its_cases(self):
        self.assertEqual(
            [(name, expect) for name, _, _, expect
             in WaterHarvestField().cases()],
            [("water_harvest_field_wheat", "pass"),
             ("water_harvest_field_wheat_twin", "fail")])
        for plant, word in (("minecraft:carrots", "carrots"),
                            ("minecraft:potatoes", "potatoes")):
            self.assertEqual(
                [(name, expect) for name, _, _, expect
                 in WaterHarvestField(plant).cases()],
                [(f"water_harvest_field_{word}", "pass")])
        self.assertEqual(WaterHarvestField("minecraft:beetroots").cases(), ())
        with self.assertRaises(NBTError) as caught:
            WaterHarvestField("minecraft:beetroots").scenarios()
        self.assertIn("proof='static'", str(caught.exception))
        self.assertEqual(WaterHarvestField.SAMPLES, PLANTS)

    def test_its_cases_compile_alone_and_on_the_clock_in_eight_frames(self):
        counts = {}
        for plant in PLANTS:
            for case_id, made, scenarios, expect in (
                    WaterHarvestField(plant).cases()):
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "fields", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    counts[case_id] = len(compiled)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    for case in compiled:
                        self.assertTrue(pm._alone(case))
                        self.assertIs(pm.driver_plan(case.scenario)["clock"],
                                      True)
                        self.assertTrue(pm.trace_by_chance(case))
        self.assertEqual(sum(counts.values()), 40)


class ValueTests(unittest.TestCase):

    def test_wheat_on_stone_unless_said(self):
        rule = WaterHarvestField()
        self.assertEqual((rule.plant, str(rule.casing)), (WHEAT, STONE))

    def test_equal_hashable_immutable_copied_and_pickled(self):
        rule = WaterHarvestField("minecraft:carrots",
                                 casing="minecraft:andesite")
        same = WaterHarvestField("carrots", "minecraft:andesite")
        self.assertEqual(rule, same)
        self.assertEqual(hash(rule), hash(same))
        self.assertNotEqual(rule, WaterHarvestField("minecraft:carrots"))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.plant = WHEAT
        with self.assertRaises(AttributeError):
            del rule._plant

    def test_at_and_turned_place_the_circuit(self):
        rule = WaterHarvestField()
        self.assertEqual(rule.at(*AT), rule.circuit().at(*AT))
        frame = Frame(AT, "north", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertIs(rule.circuit(), rule.circuit())

    def test_describe_says_never_leave_it_flooded_and_the_freeze_check(self):
        words = WaterHarvestField().describe()
        self.assertIn("Never leave the bed flooded", words)
        self.assertIn("The example's freeze check is by the biome's name "
                      "alone", words)
        self.assertIn("Never jump on the bed", words)
        self.assertIn("proof='static'", words)

    def test_its_words_name_no_compass_side(self):
        """``describe()`` takes no frame, so it says the way in by the low
        wall over the hoppers, never by a side of the compass, which is the
        designed frame's in two turns of eight."""
        sides = re.compile(r"\b(north|south|east|west)\b", re.IGNORECASE)
        for plant in ("minecraft:wheat", "minecraft:carrots",
                      "minecraft:potatoes", "minecraft:beetroots"):
            with self.subTest(plant=plant):
                words = WaterHarvestField(plant).describe()
                self.assertIsNone(sides.search(words))
                self.assertIn("glass step over the low wall by the hoppers",
                              words)

    def test_the_docstring_words_the_light_as_the_choice_it_is(self):
        doc = " ".join(fields.__doc__.split())
        self.assertIn("The light a crop asks is open sky, by choice.", doc)
        self.assertIn("the game would keep a crop at block light 8", doc)
        self.assertIn("CropBlock.canSurvive", doc)

    def test_item_ids_come_from_stock_alone(self):
        with open(fields.__file__, encoding="utf-8") as handle:
            text = handle.read()
        for item in (stock.WATER_BUCKET, stock.BUCKET, stock.WHEAT_SEEDS,
                     stock.CARROT, stock.POTATO, stock.POISONOUS_POTATO):
            self.assertNotIn(f'"{item}"', text, item)


class WriteTests(test_machine.WriterCase):
    """Written at ``proof="static"`` over the 26.4.1 stone scene."""

    def write(self, b, rule=None, **options):
        rule = rule or WaterHarvestField()
        placed = rule.at(*AT)
        options.setdefault("proof", "static")
        options.setdefault("dig", True)
        return b.machine(placed,
                         doorstep=placed.world_cell(rule.DOORSTEP),
                         **options)

    def test_static_passes_every_check_naming_the_flood(self):
        for rule in (WaterHarvestField(),
                     WaterHarvestField("minecraft:beetroots",
                                       casing="minecraft:andesite")):
            with self.subTest(rule=rule):
                directory, save, b = self.session()
                result = self.write(b, rule)
                self.assertEqual(result.proof.level, "static")
                self.assertEqual(result.written + result.already, 273)
                self.assertEqual(result.unjudged.count(FLOOD), 1)
                self.assertNotIn(mixin._SKY_ASPECT, result.unjudged)
                for entry in result.unjudged:
                    with self.subTest(entry=entry):
                        self.assertNotIn("detector", entry)
                        self.assertNotIn("clock", entry)
                        self.assertNotIn("chunk border", entry)
                report = b.finish()
                self.assertEqual((report.machines, report.machines_not_at_rest,
                                  report.unsupported), ([], [], []))
                placed = rule.at(*AT)
                self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_under_a_roof_it_is_refused_in_the_crops_words(self):
        directory, save, b = self.session()
        save.set_block(8, 70, 8, BlockState(STONE))
        caught = self.assertRefused(
            b, directory, save, lambda: self.write(b),
            "machine 'water harvest field' cannot be written where it "
            "stands: ",
            CROP_LIGHT + ", and minecraft:stone stands over it at "
            "(8, 70, 8): every cell over the crop to the world's top must "
            "be empty", ". Nothing was written")
        self.assertNotIn("daylight detector", str(caught))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.fields as m; "
             "print(m.WaterHarvestField.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "WaterHarvestField"), done.stderr)


if __name__ == "__main__":
    unittest.main()
