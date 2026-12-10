"""TFlipFlop: the catalog's "T flip-flops", a stone button, a waxed copper
bulb, a comparator and a lamp, and the toggle row it is one unit of
(``craft/build/machines/flipflops.py``).

* ``RuleTests`` hold the rule as a value: the cells of the design's table
  with its lamp and without, pinned by the layout digest the design's
  ``dup.py`` printed, its twin differing in the mount alone, its port and
  net, what it refuses as it is made, and the scenario the game is asked,
  step for step.
* ``TileTests`` hold :func:`toggle_row`: a row of one is the flip-flop's
  layout and its tiles, one tiling digest at every count, and the
  flip-flop without its lamp, and every twin, declaring none.
* ``FrameTests`` hold its eight turns: eight layouts, one rule.
* ``SignalTests`` hold the layout to the static signal model: at rest no
  fault, the button the one cell not judged; and at rest with the bulb
  lit.
* ``WriterTests`` hold ``Builder.machine`` over it, the shipped verdict,
  play, class and tiling tables patched empty: refused by the default
  proof as ``static``, naming why; refused at ``proof="static"`` as not
  judged; and written at ``run`` under a table made here.
* ``ImportTests``: the module imports alone.

Nothing here reads a shipped verdict, so a run of the game that vendors
the ``flipflops`` family moves nothing here.
"""

from __future__ import annotations

import copy
import os
import pickle
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import flipflops, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.flipflops import (  # noqa: E402
    TFlipFlop,
    toggle_row,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Press,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
BUTTON = "minecraft:stone_button[face=wall,facing=north,powered=false]"
BULB = "minecraft:waxed_copper_bulb[lit=false,powered=false]"
COMPARATOR = "minecraft:comparator[facing=west,mode=compare,powered=false]"
LAMP_TEXT = "minecraft:redstone_lamp[lit=false]"

#: The named cells, local (across, up, out), designed facing south.
MOUNT, BUTTON_CELL, BULB_CELL = (0, 0, 0), (0, 0, -1), (1, 0, 0)
COMPARATOR_CELL, UNDER, LAMP = (2, 0, 0), (2, -1, 0), (3, 0, 0)
STAND = (0, -1, -2)

#: What the design's ``dup.py`` printed for the flip-flop with its lamp
#: and a one-unit toggle row alike (``86bcebc9c706063c...``), whole.
LAYOUT_DIGEST = ("86bcebc9c706063c40b4caf4df511b1c"
                 "fd23d69bc4110bdca366554b0418d42a")
#: The toggle tiling's digest, the same at every count.
TILING_DIGEST = ("68778b1f64bce4401d80a6b9b4acad06"
                 "d721e61d0bb04c524a6d5d31b3a9eb90")


def local_cells(lamp: bool = True, mount: str = STONE) -> list:
    """The cells of the design's table, as sorted ``(cell, text)``."""
    cells = {MOUNT: mount, BUTTON_CELL: BUTTON, BULB_CELL: BULB}
    if lamp:
        cells.update({COMPARATOR_CELL: COMPARATOR, UNDER: STONE,
                      LAMP: LAMP_TEXT})
    return sorted(cells.items())


def texts(cells) -> list:
    """``{cell: state}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def toggle(lamp: bool = True) -> Scenario:
    """The scenario, written out again by hand, step for step."""
    on = {"lit": "true", "powered": "true"}
    held = {"lit": "true", "powered": "false"}
    lit, dark = {"lit": "true"}, {"lit": "false"}
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    for name in ("restored", "restored_again"):
        if lamp:
            steps += [
                Press(BUTTON_CELL), Expect(BULB_CELL, on),
                Wait(1), Expect(LAMP, dark), Wait(1), Expect(LAMP, lit),
                Wait(23), Expect(BULB_CELL, held), Expect(LAMP, lit),
                Press(BUTTON_CELL), Expect(BULB_CELL, dark),
                Wait(5), Expect(LAMP, lit), Wait(1), Expect(LAMP, dark),
                Wait(19), Unchanged("rest", name=name)]
        else:
            steps += [
                Press(BUTTON_CELL), Expect(BULB_CELL, on),
                Wait(25), Expect(BULB_CELL, held),
                Press(BUTTON_CELL), Expect(BULB_CELL, dark),
                Wait(25), Unchanged("rest", name=name)]
    return Scenario("toggle", tuple(steps))


def frames(origin=(20, FLOOR, 20)) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


FLIP = TFlipFlop(STONE)
BARE = TFlipFlop(STONE, lamp=False)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def test_with_its_lamp_it_lays_the_six_cells_of_its_table(self):
        made = FLIP.circuit()
        self.assertEqual(made.name, "t flip-flop")
        self.assertEqual(texts(made.blocks), local_cells())

    def test_without_its_lamp_it_lays_mount_button_and_bulb(self):
        made = BARE.circuit()
        self.assertEqual(made.name, "t flip-flop, bulb alone")
        self.assertEqual(texts(made.blocks), local_cells(lamp=False))

    def test_its_layout_is_the_one_the_design_printed(self):
        self.assertEqual(FLIP.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertNotEqual(BARE.circuit().layout_digest(), LAYOUT_DIGEST)

    def test_its_twin_differs_in_the_mount_alone(self):
        for rule, lamp in ((FLIP, True), (BARE, False)):
            with self.subTest(lamp=lamp):
                made, twin = rule.circuit(), rule.twin()
                self.assertEqual(texts(twin.blocks),
                                 local_cells(lamp=lamp, mount=GLASS))
                changed = {cell for cell in made.blocks
                           if made.blocks[cell] != twin.blocks.get(cell)}
                self.assertEqual(changed, {MOUNT})
                self.assertEqual(set(made.blocks), set(twin.blocks))
                self.assertTrue(twin.name.endswith(", mount of glass"))

    def test_its_port_and_net(self):
        for rule, sink in ((FLIP, LAMP), (BARE, BULB_CELL)):
            for made in (rule.circuit(), rule.twin()):
                with self.subTest(circuit=made.name):
                    self.assertEqual(dict(made.ports), {"toggle": Port(
                        "toggle", BUTTON_CELL, "north", "hand",
                        stand=STAND)})
                    self.assertEqual(tuple(made.nets), (
                        Net("toggle", (BUTTON_CELL,), (sink,)),))
                    self.assertEqual(dict(made.volume), {})

    def test_every_casing_cell_plays_the_line(self):
        self.assertEqual(dict(FLIP.circuit().roles),
                         {MOUNT: "line", UNDER: "line"})
        self.assertEqual(dict(BARE.circuit().roles), {MOUNT: "line"})

    def refused(self, error, words=None, **given):
        given.setdefault("casing", STONE)
        with self.assertRaises(error) as caught:
            TFlipFlop(**given)
        if words is not None:
            self.assertEqual(str(caught.exception), words)

    def test_a_mix_a_material_and_no_block_are_refused(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                self.refused(TypeError, casing=casing)
        self.refused(TypeError, bulb=Mix([("minecraft:waxed_copper_bulb",
                                           1)]))

    def test_a_casing_that_carries_no_signal_is_refused(self):
        self.refused(NBTError,
                     "TFlipFlop refuses casing=minecraft:glass: it carries "
                     "no signal, and the button's power must pass through "
                     "the block it hangs on to the bulb beside it",
                     casing=GLASS)

    def test_a_casing_a_comparator_reads_as_itself_is_refused(self):
        # A respawn anchor fits the line and conducts, and a comparator
        # reads its charge: the row is reached by the generated facts.
        self.refused(NBTError,
                     "TFlipFlop refuses casing=minecraft:respawn_anchor"
                     "[charges=0]: a comparator reads an analog signal of "
                     "it, which ComparatorBlock.getInputSignal takes ahead "
                     "of the power into the block, so a reader set behind "
                     "a cell of it would read the block and not the signal",
                     casing="minecraft:respawn_anchor")

    def test_a_value_that_is_no_block_is_refused_in_the_rules_words(self):
        for argument in ("casing", "bulb"):
            with self.subTest(argument=argument):
                self.refused(TypeError,
                             f"TFlipFlop's {argument} is a block -- an id, "
                             "a BlockState or (name, properties) -- not 7",
                             **{argument: 7})

    def test_a_casing_that_cannot_play_the_line_is_refused(self):
        self.refused(NBTError, casing="minecraft:oak_stairs")

    def test_a_bulb_that_is_not_waxed_or_no_bulb_is_refused(self):
        for bulb in ("minecraft:copper_bulb", STONE,
                     "minecraft:waxed_copper_bulb[lit=true]"):
            with self.subTest(bulb=bulb):
                self.refused(NBTError, bulb=bulb)

    def test_a_lamp_that_is_no_bool_is_refused(self):
        for lamp in (1, None, "yes"):
            with self.subTest(lamp=lamp):
                self.refused(TypeError, lamp=lamp)

    def test_another_waxed_bulb_is_laid(self):
        made = TFlipFlop(STONE, bulb="minecraft:waxed_oxidized_copper_bulb")
        self.assertEqual(made.bulb, "minecraft:waxed_oxidized_copper_bulb")
        self.assertEqual(
            str(made.circuit().blocks[BULB_CELL]),
            "minecraft:waxed_oxidized_copper_bulb[lit=false,powered=false]")

    def test_it_is_a_value(self):
        self.assertEqual(FLIP, TFlipFlop(STONE))
        self.assertEqual(hash(FLIP), hash(TFlipFlop(STONE)))
        self.assertNotEqual(FLIP, BARE)
        self.assertNotEqual(FLIP, TFlipFlop("minecraft:smooth_stone"))
        self.assertIs(copy.copy(FLIP), FLIP)
        self.assertIs(copy.deepcopy(FLIP), FLIP)
        self.assertEqual(pickle.loads(pickle.dumps(BARE)), BARE)
        with self.assertRaises(AttributeError):
            FLIP.lamp = False
        with self.assertRaises(AttributeError):
            del FLIP.lamp
        self.assertIs(FLIP.circuit(), FLIP.circuit())

    def test_the_scenario_is_toggle_step_for_step(self):
        for rule, lamp in ((FLIP, True), (BARE, False)):
            with self.subTest(lamp=lamp):
                scenario, = rule.scenarios()
                self.assertEqual(scenario.digest(), toggle(lamp).digest())
                presses = [step for step in scenario.steps
                           if isinstance(step, Press)]
                self.assertEqual(len(presses), 4)

    def test_its_cases(self):
        scenarios = FLIP.scenarios()
        self.assertEqual(FLIP.cases(), (
            ("t_flip_flop", FLIP.circuit(), scenarios, "pass"),
            ("t_flip_flop_twin", FLIP.twin(), scenarios, "fail")))
        self.assertEqual(BARE.cases(), (
            ("t_flip_flop_no_lamp", BARE.circuit(), BARE.scenarios(),
             "pass"),))


class TileTests(unittest.TestCase):
    """The toggle row: one function, two rules."""

    def test_the_flip_flop_declares_the_tiles_of_a_row_of_one(self):
        self.assertEqual(FLIP.circuit().tiles, Tiles(
            1, (5, 0, 0), tuple(sorted(cell for cell, _ in local_cells()))))
        self.assertEqual(FLIP.circuit().tiling_digest(), TILING_DIGEST)

    def test_without_its_lamp_and_every_twin_declare_none(self):
        for made in (BARE.circuit(), FLIP.twin(), BARE.twin()):
            with self.subTest(circuit=made.name):
                self.assertIsNone(made.tiles)
                self.assertIsNone(made.tiling_digest())

    def test_a_row_of_one_is_the_flip_flop(self):
        row = toggle_row(1, STONE)
        made = Circuit(row.parts, name="row", tiles=row.tiles)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(row.tiles, FLIP.circuit().tiles)

    def test_one_tiling_digest_at_counts_one_to_four(self):
        digests, layouts = set(), set()
        for count in range(1, 5):
            row = toggle_row(count, STONE)
            self.assertEqual(row.tiles.count, count)
            self.assertEqual(len(row.parts), 6 * count)
            made = Circuit(row.parts, name=f"row of {count}",
                           tiles=row.tiles)
            digests.add(made.tiling_digest())
            layouts.add(made.layout_digest())
        self.assertEqual(digests, {TILING_DIGEST})
        self.assertEqual(len(layouts), 4)

    def test_each_unit_is_unit_0_moved_five_across(self):
        row = toggle_row(3, STONE)
        self.assertEqual(row.buttons, ((0, 0, -1), (5, 0, -1), (10, 0, -1)))
        self.assertEqual(row.stands, ((0, -1, -2), (5, -1, -2),
                                      (10, -1, -2)))
        self.assertEqual(row.lamps, ((3, 0, 0), (8, 0, 0), (13, 0, 0)))
        self.assertEqual(
            sorted((part.at[0] - 10, part.at[1], part.at[2])
                   for part in row.parts[12:]),
            sorted(cell for cell, _ in local_cells()))

    def test_a_count_that_is_no_whole_number_or_under_one_is_refused(self):
        for count in (True, 1.0, "2"):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    toggle_row(count, STONE)
        for count in (0, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError):
                    toggle_row(count, STONE)

    def test_the_row_holds_its_casing_for_the_rule_it_names(self):
        with self.assertRaises(NBTError) as caught:
            toggle_row(2, GLASS, rule="MemoryArray")
        self.assertTrue(str(caught.exception).startswith(
            "MemoryArray refuses casing=minecraft:glass: "))


class FrameTests(unittest.TestCase):

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [FLIP.turned(frame) for frame in frames()]
        self.assertEqual({made.layout_digest() for made in placed},
                         {LAYOUT_DIGEST})
        self.assertEqual(len({made.placed_digest() for made in placed}), 8)
        self.assertEqual({made.placed_tiling_digest() is not None
                          for made in placed}, {True})


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def test_at_rest_no_fault_and_only_the_button_not_judged(self):
        for rule in (FLIP, BARE):
            for made in (rule.circuit(), rule.twin()):
                for frame in frames()[::3]:
                    with self.subTest(circuit=made.name, frame=frame):
                        placed = made.turned(frame)
                        cells = dict(placed.world_cells())
                        report = redstone.rest_state(PlanView.of(cells),
                                                     list(cells))
                        self.assertEqual((report.faults, report.jammed),
                                         ((), ()))
                        self.assertEqual(
                            [entry.cell for entry in report.unjudged],
                            [placed.world_cell(BUTTON_CELL)])

    def test_at_rest_with_the_bulb_lit(self):
        """The other state it rests in: the bulb lit, the comparator
        reading 15 and the lamp lit, no fault."""
        lit = Circuit([
            Part.block(MOUNT, STONE), Part.block(UNDER, STONE),
            Part.button(BUTTON_CELL, on="south",
                        block="minecraft:stone_button"),
            Part.bulb(BULB_CELL, lit=True),
            Part.comparator(COMPARATOR_CELL, toward="east", powered=True,
                            output=15),
            Part.lamp(LAMP, lit=True)], name="t flip-flop, lit")
        cells = dict(lit.blocks)
        view = PlanView.of(cells, block_entities={
            cell: held.tag() for cell, held in lit.block_entities.items()})
        report = redstone.rest_state(view, list(cells))
        self.assertEqual(report.faults, ())
        self.assertEqual([entry.cell for entry in report.unjudged],
                         [BUTTON_CELL])


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over it, the shipped tables patched empty."""

    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES", "TILINGS"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def doorstep(placed) -> tuple:
        return placed.world_cell((0, -1, -3))

    def refused_with_nothing_written(self, rule, proof) -> Refused:
        directory, save = self.scene()
        placed = rule.at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof=proof, doorstep=self.doorstep(placed))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception

    def test_the_default_proof_refuses_it_as_static_naming_why(self):
        for rule in (FLIP, BARE):
            with self.subTest(lamp=rule.lamp):
                refused = self.refused_with_nothing_written(rule, "run")
                digest = rule.circuit().layout_digest()
                self.assertEqual(refused.faults, [
                    f"static, {proven.GAME_VERSION}: nothing here has run "
                    f"this layout in the game (layout {digest[:12]}...)"])
                self.assertTrue(str(refused).startswith(
                    f"machine '{rule.circuit().name}' has not been run in "
                    f"the game as it would stand here -- "), str(refused))

    def test_at_static_it_is_refused_as_not_judged(self):
        for rule in (FLIP, BARE):
            with self.subTest(lamp=rule.lamp):
                refused = self.refused_with_nothing_written(rule, "static")
                self.assertTrue(refused.faults)
                for fault in refused.faults:
                    self.assertTrue(fault.startswith(
                        "not judged, and the game has not run this "
                        "layout: "), fault)
                self.assertTrue(any("net toggle: " in fault
                                    for fault in refused.faults))

    @staticmethod
    def table(rule) -> dict:
        """A pass of ``toggle`` for ``rule``'s circuit at each of the eight
        frames, each pinned to its turned layout's own digest, as a run of
        the game would pin it."""
        made = rule.circuit()
        scenario, = rule.scenarios()
        found = []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=False, scenarios=("toggle",),
                scenario_digests=(scenario.digest(),), failed=None,
                rule=rule.cases()[0][0], family="flipflops",
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=proven.DATA_VERSION))
        return {made.layout_digest(): tuple(found)}

    def test_under_a_run_it_is_written_and_stands_at_rest(self):
        for rule, cells in ((FLIP, 6), (BARE, 3)):
            with self.subTest(lamp=rule.lamp):
                _, save = self.scene()
                placed = rule.turned(Frame(self.AT, "west", mirrored=True))
                b = Builder(save, verdicts=self.table(rule))
                result = b.machine(placed, doorstep=self.doorstep(placed))
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(result.written + result.already, cells)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual(
                    (finished.machines, finished.machines_not_at_rest,
                     finished.machines_checked), ([], [], 1))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.flipflops as m; "
             "print(m.TFlipFlop.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "TFlipFlop"), done.stderr)

    def test_the_module_exports_its_rule_and_row(self):
        self.assertEqual(flipflops.__all__,
                         ["TFlipFlop", "ToggleRow", "toggle_row"])


if __name__ == "__main__":
    unittest.main()
