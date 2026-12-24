"""HoneyStation, the later track's group 15's honey station (DESIGN.md
section 4.1): a beehive over a hopper and a chest, a comparator reading its
honey level, and a dispenser of shears its line fires at level 5 alone.

* the rule as a value: its cells held to the design's table, its parts,
  ports, clear cells and pens; its twin, K a dust, apart; its layout
  digests in eight frames pinned, and the same with the pens and without;
  its scenario ``fills`` step by step; the casing and shears refusals; its
  cases compiled through the probe;
* settled by the signal model at honey levels 0 to 5, in every frame: the
  last dust holds what the level leaves it, the dispenser is powered at 5
  alone, and never in the twin;
* written in the stone scene under a verdict made for it: refused at
  ``proof="static"``, and laid again over itself with a bee at the door,
  over the dispenser and in each cell of the wire, each left and counted,
  while a bee over the hive, beside it or before the chest is refused by
  name with nothing written.

The play table is patched where the hive's level has moved, and the verdict
table where the station is written, so neither waits on the game's run.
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
from heaton_voxel.craft import Builder, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import apiary  # noqa: E402
from heaton_voxel.craft.build.machines.apiary import HoneyStation  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit)
from heaton_voxel.craft.build.machines.mixin import _PENS_ASPECT  # noqa: E402
from heaton_voxel.craft.build.machines.proven import DATA_VERSION  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Expect, Holds, Place, Snapshot, Unchanged, Wait, Wake)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    BEE, HONEYCOMB, SHEARS)
from heaton_voxel.craft.contents import Contents, Stack  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.craft.survey import unsupported  # noqa: E402
from heaton_voxel.nbt import (NBTError, TagCompound, TagInt,  # noqa: E402
                              TagString)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR  # noqa: E402
from tests.test_machine import WriterCase, switch_verdicts  # noqa: E402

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

STONE = "minecraft:stone"
HIVE = "minecraft:beehive"
FULL_HIVE = "minecraft:beehive[facing=south,honey_level={}]"

#: Where the station is stood, and the doorstep its chest is walked to from.
AT = (8, FLOOR, 8)
DOORSTEP = (3, FLOOR, 14)

#: The open cells of the claim, DESIGN.md 4.1's list written out.
PEN = ((0, 1, 4), (1, 2, 3), (0, 1, 0), (1, 1, 0), (2, 1, 0), (2, 1, 1),
       (2, 1, 2), (0, 1, 2))

#: The sha256 of the layout each frame places, ``(facing, mirrored)``: a
#: verdict of the game's is pinned to these, so a moved one is a machine
#: no run has seen.
PLACED = {
    ("south", False):
        "bff3e9c7d4fba7b604114c4c7def7187cca7c1fec597c0da2349dd2d06a7a806",
    ("west", False):
        "94c8019af087060a9083747f9af9688fc0af3a3071ffccd33b9cb841cf49e0c2",
    ("north", False):
        "ca4503c9c1be65c6eb33d811f876ba80f2467b5be350e69769c9d2f572cf1a84",
    ("east", False):
        "7049cae3be3e1cb69a0e817ba9352a9e0687837d0c41feb7cc330ea1c6695eb4",
    ("south", True):
        "67ebacb64a00bf24a1905e086b67723b15184d2a422a444794b8da9ef83c36cd",
    ("west", True):
        "b8804e28875baaeb8189b6f8ab0375863ae7d55223984b3d6e0e36c3dd7ee42f",
    ("north", True):
        "0421d0b47589da9b5e58fd4d649cc0e0b310abeb132432909d8146448a7fcc6d",
    ("east", True):
        "b216b63f4bab56a510cdb7aee0a507e50564e6af4b456e2d2673ab7d03c2e760",
}
LAYOUT = PLACED["south", False]


def wire(north="none", south="none", east="none", west="none") -> str:
    return (f"minecraft:redstone_wire[east={east},north={north},power=0,"
            f"south={south},west={west}]")


def design_cells(*, twin: bool = False, casing: str = STONE) -> dict:
    """DESIGN.md 4.1's table, written out here, each cell its state's
    text."""
    found = {
        (0, 1, 3): "minecraft:beehive[facing=south,honey_level=0]",
        (0, 0, 3): "minecraft:hopper[enabled=true,facing=south]",
        (0, 0, 4): "minecraft:chest[facing=south,type=single,waterlogged=false]",
        (0, 1, 2): "minecraft:comparator[facing=south,mode=compare,powered=false]",
        (0, 1, 1): casing, (2, 1, 3): casing,
        (0, 1, 0): wire(east="side", west="side"),
        (1, 1, 0): wire(east="side", west="side"),
        (2, 1, 0): wire(south="side", west="side"),
        (2, 1, 1): wire(north="side", south="side"),
        (2, 1, 2): wire(north="side", south="side"),
        (1, 1, 3): "minecraft:dispenser[facing=west,triggered=false]",
    }
    if twin:
        found[0, 1, 1] = wire(north="side", south="side")
        found[0, 1, 0] = wire(east="side", south="side")
    for cell in ((0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1), (2, 0, 1),
                 (0, 0, 2), (2, 0, 2)):
        found[cell] = casing
    return found


def said(circuit) -> dict:
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


class RuleTests(unittest.TestCase):

    def test_it_lays_the_design_table(self):
        made = HoneyStation().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(len(made.blocks), 19)
        axes = list(zip(*made.blocks))
        self.assertEqual((tuple(map(min, axes)), tuple(map(max, axes))),
                         (HoneyStation.LOW, HoneyStation.HIGH))
        kinds = {part.at: part.kind for part in made.parts}
        self.assertEqual(kinds[HoneyStation.HIVE], "hive")
        self.assertEqual(sorted(cell for cell, kind in kinds.items()
                                if kind == "dust"), sorted(HoneyStation.LINE))
        self.assertEqual({part.role for part in made.parts
                          if str(part.cells.get(part.at)) == STONE}, {"line"})
        self.assertEqual(made.needs, ())

    def test_what_its_blocks_hold(self):
        for count in (1, 4, 9):
            with self.subTest(shears=count):
                held = HoneyStation(shears=count).circuit().block_entities
                self.assertEqual(held[HoneyStation.DISPENSER],
                                 Contents.dispenser({slot: Stack(SHEARS, 1)
                                                     for slot in range(count)}))
                self.assertEqual(held[HoneyStation.HIVE], Contents.empty(HIVE))
                self.assertEqual(held[HoneyStation.CHEST],
                                 Contents.empty("minecraft:chest"))
                self.assertEqual(len(held), 5)
        self.assertNotEqual(HoneyStation(shears=2).circuit().layout_digest(),
                            LAYOUT)

    def test_its_ports_clear_cells_and_pens(self):
        for made in (HoneyStation().circuit(), HoneyStation().twin()):
            with self.subTest(circuit=made.name):
                self.assertEqual(
                    {name: (port.cell, port.face, port.kind, port.stand,
                            port.walked) for name, port in made.ports.items()},
                    {"comb": ((0, 0, 4), "south", HAND, (0, -1, 5), True),
                     "bees": ((0, 1, 3), "south", "entity_in", None, True),
                     "shears": ((1, 1, 3), "south", HAND, None, False)})
                self.assertEqual(dict(made.volume),
                                 {(0, 1, 4): "clear", (1, 2, 3): "clear"})
                self.assertEqual(dict(made.pens), dict.fromkeys(PEN, BEE))
                self.assertEqual((made.nets, made.strokes, made.flights,
                                  made.tiles, dict(made.grows)),
                                 ((), (), (), None, {}))
        # Every open cell of the claim, by the claim itself: the cells kept
        # clear and those holding what a bee flies through.
        made = HoneyStation().circuit()
        through = {cell for cell, state in made.blocks.items()
                   if state.name in ("minecraft:redstone_wire",
                                     "minecraft:comparator")}
        self.assertEqual(set(made.pens), through | set(made.volume))

    def test_the_eight_frames_are_held_and_the_twin_apart(self):
        rule = HoneyStation()
        twins = set()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                turned = rule.turned(frame)
                self.assertEqual(turned.placed_digest(),
                                 PLACED[facing, mirrored])
                self.assertEqual(turned.layout_digest(), LAYOUT)
                twins.add(rule.twin().turned(frame).placed_digest())
        self.assertEqual(len(set(PLACED.values())), 8)
        self.assertEqual(len(twins), 8)
        self.assertFalse(twins & set(PLACED.values()))

    def test_the_pens_move_no_digest(self):
        for made in (HoneyStation().circuit(), HoneyStation().twin()):
            bare = Circuit(made.parts, name=made.name,
                           ports=list(made.ports.values()),
                           volume=made.volume)
            self.assertFalse(bare.pens)
            self.assertEqual(bare.layout_digest(), made.layout_digest())
            for facing, mirrored in FRAMES:
                with self.subTest(circuit=made.name, facing=facing,
                                  mirrored=mirrored):
                    frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                    self.assertEqual(bare.turned(frame).placed_digest(),
                                     made.turned(frame).placed_digest())

    def test_the_twin_is_one_dust_too_long(self):
        rule = HoneyStation()
        twin = rule.twin()
        self.assertEqual(said(twin), canonical(design_cells(twin=True)))
        kinds = {circuit.name: {part.at: part.kind for part in circuit.parts}
                 for circuit in (rule.circuit(), twin)}
        self.assertEqual({cell for cell, kind in kinds[twin.name].items()
                          if kinds["honey station"][cell] != kind},
                         {HoneyStation.K})
        self.assertEqual(twin.name,
                         "honey station, its line one dust too long")

    def test_fills_step_by_step(self):
        for shears in (1, 3):
            rule = HoneyStation(shears=shears)
            (fills,) = rule.scenarios()
            self.assertEqual(rule.twin_scenarios(), (fills,))
            self.assertEqual(fills.name, "fills")
            hive, last = (0, 1, 3), (2, 1, 2)
            fired, chest = (1, 1, 3), (0, 0, 4)
            steps = [Snapshot("rest"), Wake(),
                     Unchanged("rest", name="at_rest")]
            for level in (1, 2, 3, 4):
                steps += [Place(hive, FULL_HIVE.format(level)), Wait(12),
                          Expect(hive, {"honey_level": str(level)}),
                          Expect(fired, {"triggered": "false"}),
                          Expect(last, {"power": "0"}, name=f"quiet_{level}")]
            for cut, comb in ((1, 3), (2, 6)):
                steps += [Place(hive, FULL_HIVE.format(5)),
                          Expect(fired, {"triggered": "true"}, within=20,
                                 name=f"armed_{cut}"),
                          Expect(hive, {"honey_level": "0"}, within=40,
                                 name=f"cut_{cut}"),
                          Expect(last, {"power": "0"}, within=60,
                                 name=f"dark_{cut}"),
                          Expect(fired, {"triggered": "false"}, within=60,
                                 name=f"idle_{cut}"),
                          Holds(chest, HONEYCOMB, comb, within=120,
                                name=f"comb_{cut}"),
                          Wait(40)]
            steps += [Holds(fired, SHEARS, shears, name="shears_kept"),
                      Unchanged("rest", name="rest_again")]
            with self.subTest(shears=shears):
                self.assertEqual(list(fills.steps), steps)
                self.assertFalse(fills.entities)

    def test_its_cases_compile_at_every_class(self):
        rule = HoneyStation()
        cases = []
        for name, circuit, scenarios, expect in rule.cases():
            cases += pm.compile_circuit_cases(name, "apiaries", circuit,
                                              scenarios, expect=expect)
        self.assertEqual(len(cases), 16)
        self.assertEqual({case.expect for case in cases}, {"pass", "fail"})
        self.assertTrue(all(case.positional for case in cases))
        for case in cases:
            self.assertEqual(pm.runnable_faults(case, DATA_VERSION), [])

    def test_its_arithmetic(self):
        ticks = {"armed": 2, "cut": 6, "dark": 8, "comb": 30}
        want = {"fills": {f"{name}_{cut}": at for name, at in ticks.items()
                          for cut in (1, 2)}}
        self.assertEqual({name: dict(found) for name, found
                          in HoneyStation.arithmetic().items()}, want)
        self.assertEqual(HoneyStation().measures(), want)
        named = {step.name for step in HoneyStation().scenarios()[0].steps
                 if getattr(step, "name", None)}
        self.assertLessEqual(set(want["fills"]), named)

    def test_casing_refusals(self):
        for casing, words in (
                ("minecraft:glass", "carries no signal"),
                ("minecraft:soul_sand", "bubble column tags"),
                ("minecraft:magma_block", "bubble column tags"),
                ("minecraft:blue_ice", "brittle ice"),
                ("minecraft:redstone_block", "HoneyStation"),
                ("minecraft:sand", "HoneyStation")):
            with self.subTest(casing=casing):
                with self.assertRaisesRegex(NBTError, words):
                    HoneyStation(casing)
        for casing in (None, 3, Mix([(STONE, 1), ("minecraft:andesite", 1)])):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    HoneyStation(casing)
        with self.assertRaises(IllegalBlock):
            HoneyStation("minecraft:quartz_wall")
        self.assertEqual(
            said(HoneyStation("minecraft:andesite").circuit()),
            canonical(design_cells(casing="minecraft:andesite")))

    def test_shears_refusals(self):
        for count in (0, 10, -1):
            with self.subTest(shears=count):
                with self.assertRaisesRegex(NBTError, "1 to 9 pairs"):
                    HoneyStation(shears=count)
        for count in (True, 1.0, "1", None):
            with self.subTest(shears=count):
                with self.assertRaises(TypeError):
                    HoneyStation(shears=count)

    def test_a_value(self):
        rule = HoneyStation()
        self.assertEqual(rule, HoneyStation("minecraft:stone", 1))
        self.assertNotEqual(rule, HoneyStation(shears=2))
        self.assertNotEqual(rule, HoneyStation("minecraft:andesite"))
        self.assertEqual(hash(rule), hash(HoneyStation()))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(HoneyStation(shears=3))),
                         HoneyStation(shears=3))
        with self.assertRaises(AttributeError):
            rule.casing = None
        self.assertEqual(apiary.__all__, ["HoneyStation"])

    def test_what_it_says(self):
        rule = HoneyStation()
        self.assertNotIn("\n", rule.use())
        words = rule.describe()
        for piece in ("The bees were not run", "stay in at night",
                      "while it rains anywhere in the overworld",
                      "brings no lamp", "monsters can spawn",
                      "leaves your bees", "Run a second session at night",
                      "outside the station's cells and within a block of the "
                      "hive, or beside or under the hopper, the chest or the "
                      "dispenser, is refused by name",
                      "laid empty", "238 cuts", "no bottles"):
            with self.subTest(piece=piece):
                self.assertIn(piece, words)
        self.assertIn("second session here at night", rule.use())

    def test_both_texts_say_how_a_spent_station_starts_again(self):
        """Fresh shears alone do not: the dispenser of a full hive that ran
        out stays ``triggered``, and fires only as its signal rises."""
        rule = HoneyStation()
        self.assertIn("a fresh pair before the last one breaks",
                      rule.describe())
        self.assertIn("fresh shears alone do not start it again",
                      rule.describe())
        self.assertIn("before the last pair breaks", rule.use())
        for words in (rule.describe(), rule.use()):
            with self.subTest(words=words[:20]):
                self.assertIn("run out with the hive full", words)
                self.assertRegex(words, "put a pair in, then break the last "
                                        "dust of the line, .*beside the "
                                        "block next to the dispenser, and "
                                        "lay it back")
        # The dust those words name: beside B, which is next to the dispenser.
        s = HoneyStation
        for one, other in ((s.LAST, s.B), (s.B, s.DISPENSER)):
            self.assertEqual(sum(abs(a - b) for a, b in zip(one, other)), 1)


class SettleTests(unittest.TestCase):
    """The signal model over the station at each honey level."""

    def settled(self, placed, facing, level):
        """``placed`` with its hive at ``level``: the power of each dust of
        its line in order, and whether the dispenser's next update would
        fire it. The dispenser is held out of the settle and asked after
        it, since one that fires as a circuit settles may move what the
        hive it faces holds, which the model then follows no further."""
        cells = dict(placed.world_cells())
        cells[placed.world_cell(HoneyStation.HIVE)] = BlockState(
            HIVE, {"facing": facing, "honey_level": str(level)})
        view = PlanView.of(cells, block_entities={
            cell: held.nbt(DATA_VERSION)
            for cell, held in placed.world_block_entities().items()})
        dispenser = placed.world_cell(HoneyStation.DISPENSER)
        found = redstone.settle(view, sorted(set(cells) - {dispenser}))
        self.assertEqual(dict(found.outputs),
                         {placed.world_cell(HoneyStation.COMPARATOR): level})
        after = view.with_cells(found.states)
        power = [int(after.state(placed.world_cell(cell)).properties["power"])
                 for cell in HoneyStation.LINE]
        update = redstone.next_update(after, dispenser)
        return power, (update.after.properties["triggered"] == "true"
                       and bool(update.neighbor))

    def test_only_a_full_hive_powers_the_dispenser(self):
        rule = HoneyStation()
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            for level in range(6):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  level=level):
                    power, fired = self.settled(rule.turned(frame), facing,
                                                level)
                    self.assertEqual(power, [max(level - step, 0)
                                             for step in range(5)])
                    self.assertEqual(fired, level == 5)
                    power, fired = self.settled(rule.twin().turned(frame),
                                                facing, level)
                    self.assertEqual(power, [max(level - step, 0)
                                             for step in range(1, 6)])
                    self.assertFalse(fired)

    def test_a_spent_dispenser_fires_only_once_the_last_dust_is_relaid(self):
        """At level 5 a dispenser already ``triggered`` has nothing to do at
        its next update, whatever it holds; the last dust taken out clears
        it, and laid back fires it."""
        placed = HoneyStation().at(*AT)
        last, dispenser = (placed.world_cell(cell) for cell in
                           (HoneyStation.LAST, HoneyStation.DISPENSER))
        cells = dict(placed.world_cells())
        hive = placed.world_cell(HoneyStation.HIVE)
        cells[hive] = BlockState(HIVE, {"facing": "south",
                                        "honey_level": "5"})
        held = {cell: each.nbt(DATA_VERSION)
                for cell, each in placed.world_block_entities().items()}

        def stands(triggered, dust):
            laid = {**cells, dispenser: BlockState(
                cells[dispenser].name, {**cells[dispenser].properties,
                                        "triggered": triggered})}
            if not dust:
                laid[last] = BlockState("minecraft:air")
            view = PlanView.of(laid, block_entities=held)
            found = redstone.settle(view, sorted(set(laid) - {dispenser}))
            update = redstone.next_update(view.with_cells(found.states),
                                          dispenser)
            after = update.after
            return (triggered if after is None
                    else after.properties["triggered"])

        self.assertEqual(stands("true", dust=True), "true")
        self.assertEqual(stands("true", dust=False), "false")
        self.assertEqual(stands("false", dust=True), "true")

    def test_it_stands_at_rest_but_for_the_hive_no_rule_judges(self):
        for made in (HoneyStation().circuit(), HoneyStation().twin()):
            placed = made.at(*AT)
            view = PlanView.of(placed.world_cells(), block_entities={
                cell: held.nbt(DATA_VERSION)
                for cell, held in placed.world_block_entities().items()})
            rest = redstone.rest_state(view)
            with self.subTest(circuit=made.name):
                self.assertEqual((rest.faults, rest.jammed), ((), ()))
                self.assertEqual([each.cell for each in rest.unjudged],
                                 [placed.world_cell(HoneyStation.HIVE)])


class WriterTests(WriterCase):
    """The station written, and laid again over itself with bees about,
    under a verdict of the game's made for it here."""

    def setUp(self):
        super().setUp()
        self.verdicts.update(switch_verdicts(HoneyStation().circuit()))
        self.played[HIVE] = frozenset({"honey_level"})
        self.placed = HoneyStation().at(*AT)

    def written(self):
        """The station written, finished and saved, and the world loaded
        again."""
        directory, save, b = self.session()
        result = b.machine(self.placed, doorstep=DOORSTEP)
        self.assertEqual((result.proof.level, result.written,
                          result.block_entities, result.livestock),
                         ("run", 19, 5, 0))
        report = b.finish(strict=True)
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))
        save.save()
        return directory, MinecraftSave.load(directory)

    def stand(self, save, kind, local):
        x, y, z = self.placed.world_cell(local)
        self.assertTrue(save.spawn_entity(kind, x + 0.5, y + 0.3, z + 0.5))

    def test_nothing_it_lays_is_unsupported(self):
        _, save, _ = self.session()
        for facing, mirrored in FRAMES:
            placed = HoneyStation().turned(Frame(AT, facing,
                                                 mirrored=mirrored))
            (x0, y0, z0), (x1, y1, z1) = placed.box()
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(unsupported(
                    save, (x0 - 1, y0 - 1, z0 - 1), (x1 + 1, y1 + 1, z1 + 1),
                    overlay=placed.world_cells()), [])

    def test_static_checks_write_none(self):
        self.verdicts.clear()
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.placed, proof="static", doorstep=DOORSTEP),
            "not judged, and the game has not run this layout",
            "no rest rule for a beehive")

    def test_a_bee_in_the_stations_own_cells_is_left_and_counted(self):
        _, save = self.written()
        for local in PEN:
            self.stand(save, BEE, local)
        b = Builder(save)
        result = b.machine(self.placed, doorstep=DOORSTEP)
        self.assertEqual((result.written, result.block_entities,
                          result.livestock), (0, 0, len(PEN)))
        self.assertIn(f"livestock, left as they stand: {len(PEN)} animals in "
                      f"its pens", result.describe().splitlines())
        self.assertIn(_PENS_ASPECT, result.unjudged)
        report = b.finish(strict=True)
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))
        self.assertEqual(self.placed.verify(save, at_rest=True), [])
        low, high = self.placed.box()
        self.assertEqual(len(save.entities_in(low, (high[0], high[1] + 1,
                                                    high[2])).entities),
                         len(PEN))

    def test_each_open_cell_alone(self):
        """One at a time: the door, the cell over the dispenser, the wire
        and the comparator, so none hides behind another."""
        for local in PEN:
            with self.subTest(cell=local):
                _, save = self.written()
                self.stand(save, BEE, local)
                b = Builder(save)
                result = b.machine(self.placed, doorstep=DOORSTEP)
                self.assertEqual((result.written, result.livestock), (0, 1))
                self.assertIn(_PENS_ASPECT, result.unjudged)
                self.assertEqual(b.finish(strict=True).machines, [])

    def test_a_station_that_has_cut_is_left(self):
        """Comb in the chest and a use on the shears: the session over it
        writes neither, and ``finish()`` faults nothing."""
        _, save = self.written()
        for local, item, count, worn in (
                (HoneyStation.CHEST, HONEYCOMB, 6, ()),
                (HoneyStation.DISPENSER, SHEARS, 1, (("components", TagCompound(
                    [("minecraft:damage", TagInt(2))])),))):
            held = save.container_inventory(*self.placed.world_cell(local))
            after = held.copy()
            after.slots = {0: TagCompound([
                ("id", TagString(item)), ("count", TagInt(count)), *worn])}
            save.set_container_inventory(held, after)
        self.assertEqual(self.placed.verify(save), [])
        b = Builder(save)
        result = b.machine(self.placed, doorstep=DOORSTEP)
        self.assertEqual((result.written, result.block_entities), (0, 0))
        self.assertEqual(b.finish(strict=True).machines, [])
        chest = save.container_inventory(
            *self.placed.world_cell(HoneyStation.CHEST))
        self.assertEqual(int(chest.slots[0]["count"]), 6)

    def test_a_bee_beside_the_station_is_refused_by_name(self):
        """The surroundings rule, every machine's, which no pen outside the
        claim lifts: over the hive, beside it, and before the chest."""
        for local in ((0, 2, 3), (-1, 1, 3), (0, 0, 5)):
            with self.subTest(cell=local):
                directory, save = self.written()
                self.stand(save, BEE, local)
                b = Builder(save)
                x, y, z = self.placed.world_cell(local)
                self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(self.placed, doorstep=DOORSTEP),
                    BEE, f"({x + 0.5}, {y + 0.3}, {z + 0.5})")

    def test_a_bee_over_the_chest_or_the_dispenser_is_let_be(self):
        """The rule counts from the cell under a container, so past the
        hive's own reach a bee beside the dispenser is refused and one
        over it is not, as ``describe()`` says; nor is one over the
        chest."""
        for local, refused in (((2, 1, 4), True), ((2, 0, 3), True),
                               ((2, 2, 3), False), ((0, 1, 5), False)):
            with self.subTest(cell=local):
                directory, save = self.written()
                self.stand(save, BEE, local)
                b = Builder(save)
                if refused:
                    self.assertRefused(
                        b, directory, save,
                        lambda: b.machine(self.placed, doorstep=DOORSTEP),
                        BEE, "a machine moves no item it does not own")
                    continue
                result = b.machine(self.placed, doorstep=DOORSTEP)
                self.assertEqual((result.written, result.livestock), (0, 0))

    def test_no_other_entity_is_let_into_the_pens(self):
        directory, save = self.written()
        self.stand(save, "minecraft:zombie", HoneyStation.DOOR)
        b = Builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(self.placed, doorstep=DOORSTEP),
            "minecraft:zombie", "in the machine's claim")

    def filled(self, save, level):
        """The station as the game leaves it with its hive at ``level``, 1
        to 4: the hive, the comparator's state and output, and the line's
        power, each block entity kept but for that output."""
        x, _, z = self.placed.world_cell(HoneyStation.HIVE)
        chunk = save.dimension().chunk(x >> 4, z >> 4)
        tiles = chunk.data["block_entities"]
        states = {HoneyStation.HIVE: FULL_HIVE.format(level),
                  HoneyStation.COMPARATOR: "minecraft:comparator[facing=south,"
                                           "mode=compare,powered=true]"}
        for step, local in enumerate(HoneyStation.LINE):
            state = BlockState.parse(design_cells()[local])
            states[local] = str(BlockState(state.name, {
                **state.properties, "power": str(max(level - step, 0))}))
        for local, state in states.items():
            cell = self.placed.world_cell(local)
            kept = [tag.copy() for tag in tiles
                    if (tag["x"], tag["y"], tag["z"]) == cell]
            save.set_block(*cell, state)
            if kept and not any((tag["x"], tag["y"], tag["z"]) == cell
                                for tag in tiles):
                tiles.extend(kept)
        cell = self.placed.world_cell(HoneyStation.COMPARATOR)
        (tag,) = [tag for tag in tiles
                  if (tag["x"], tag["y"], tag["z"]) == cell]
        tag["OutputSignal"] = TagInt(level)
        return states

    def test_a_hive_filling_is_play_and_left(self):
        """Bees come home between two sessions leave the hive at 1 to 4 and
        the wire with it: all of it play, once the play table names the
        hive's level, so a later session writes nothing and ``finish()``
        finds nothing."""
        self.played.update({
            "minecraft:comparator": frozenset({"powered"}),
            "minecraft:redstone_wire": frozenset({"power"})})
        for level in (1, 4):
            with self.subTest(level=level):
                _, save = self.written()
                states = self.filled(save, level)
                self.assertEqual(self.placed.verify(save), [])
                b = Builder(save)
                result = b.machine(self.placed, doorstep=DOORSTEP)
                self.assertEqual((result.written, result.block_entities),
                                 (0, 0))
                self.assertEqual(b.finish(strict=True).machines, [])
                for local, state in states.items():
                    self.assertEqual(
                        str(save.get_block(*self.placed.world_cell(local))
                            .canonical()),
                        str(BlockState.parse(state).canonical()))


if __name__ == "__main__":
    unittest.main()
