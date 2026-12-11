"""BambooFarm: the catalog's "sugar cane, bamboo", for bamboo -- a row of
stalks capped two high, every upper piece cut at once by one floor lever's
line of pistons, carried by one serpentine line of hoppers to a chest
(``craft/build/machines/bamboo.py``).

What it lays is written out here literally, as the prototype the game ran,
``later/group8/proto/bamboo_lever.py``'s ``farm(n)``, transcribed loop for
loop -- never read back from the code under test -- so a change to it, which
reruns its family in the game, fails here by name. Nothing here reads a
shipped verdict: the writer's tests write at ``proof="static"`` or patch
the tables with passes made for the test.

* ``LayoutTests`` hold the rule's cells against the prototype at counts 1
  to 7, its block count and box, its roles, port, net, strokes, volume and
  growth; the twin differing in one dust alone; the layout digests the
  segment's development run ran; one layout digest in eight frames.
* ``CountTests`` hold its counts: 1 to 7 built, 8 refused naming ``16 - 2
  count``, and what is no count.
* ``QuasiTests`` hold the rule the farm stands on: nothing that conducts
  beside a piston's quasi cell, which the constructor refuses naming the
  cell, and which no casing reaches.
* ``SignalTests`` hold it to the static signal model: at rest no fault;
  the lever thrown, every piston out at 1 to 7 units; and at 8, built past
  the cap, column 0's piston left in.
* ``MotionTests`` hold check 13 over it; ``TickerTests``
  ``scenario.ticker_ordered`` over its hopper line; ``TilingTests`` its
  tiles, one tiling text at counts 1 to 7.
* ``StandingTests`` lay the placed farm over the stone scene and ask the
  readers: no spawnable cell in its claim (and one without its lamps),
  block light 9 or more in each cut cell under a roof, nothing the game
  will not keep.
* ``ScenarioTests``, ``RefusalTests``, ``ValueTests`` and ``WordTests``.
* ``WriterTests`` hold ``Builder.machine``: one unit written at
  ``proof="static"`` in stone and in andesite, two units refused there as
  not judged, the twin of one refused as unreached and the twin of two as
  not judged; written at ``run`` under passes made for the test, and at
  ``tiled`` at four units.
* ``ImportTests``: the module imports alone.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import subprocess
import sys
import unittest
from typing import NamedTuple
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import facts  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import bamboo, proven  # noqa: E402
from heaton_voxel.craft.build.machines.bamboo import BambooFarm  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Grow,
    Holds,
    Lying,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
    site_class,
    ticker_ordered,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.build.machines.stock import BAMBOO  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import spawnable, unsupported  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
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
MUD = "minecraft:mud"
STALK = "minecraft:bamboo"
GLOW = "minecraft:glowstone"
AIR = "minecraft:air"
ANDESITE = "minecraft:andesite"


def farm(n=1, **given) -> BambooFarm:
    return BambooFarm(n, **given)


def prototype(n, cut_line=False) -> Circuit:
    """``proto/bamboo_lever.py``'s ``farm(n)`` with glass under the line,
    which the game ran on 2026-12-11 (``bamboo_lever`` 2 and the review's
    ``lever_cause``), transcribed loop for loop: its parts, volume and
    growth, no casing marked, no port, net, stroke or tiles declared."""
    parts, volume, grows = [], {}, {}
    B = Part.block
    t = 2 * n
    for j in range(n):
        k, d = 2 * j, 2 * j + 1
        parts += [Part.hopper((-1, 0, k), into="east"),
                  Part.hopper((0, 0, k), into="south"),
                  Part.hopper((0, 0, d), into="west"),
                  Part.hopper((-1, 0, d), into="south"),
                  B((0, 1, k), MUD), B((0, 2, k), STALK), B((0, 4, k), GLASS),
                  B((1, 1, k), STONE), B((1, 2, k), GLOW),
                  Part.piston((1, 3, k), pushing="west")]
        parts += [B((-2, 0, k), STONE), B((1, 0, k), STONE),
                  B((-2, 0, d), STONE), B((1, 0, d), STONE)]
        volume[(0, 3, k)] = "sweep"
        grows[(0, 3, k)] = (STALK,)
        for up in (1, 2, 3):
            volume[(-1, up, k)] = "clear"
        parts += [B((0, 1, d), STONE)] + [B((0, up, d), GLASS)
                                          for up in (2, 3, 4)]
        parts += [B((-1, up, d), GLASS) for up in (1, 2, 3)]
        parts += [B((1, up, d), GLASS) for up in (1, 2, 3)]
        for c in (k, d):
            parts += [B((-2, up, c), GLASS) for up in (1, 2, 3)]
            parts += [B((-1, 4, c), GLASS)]
            parts += [B((1, 4, c), GLASS)] + (
                [] if cut_line and c == 2 * n - 1 else [Part.dust((1, 5, c))])
    parts += [B((0, up, -1), GLASS) for up in (1, 2, 3)]
    parts += [B((-1, up, -1), GLASS) for up in (0, 1, 2, 3)]
    parts += [B((0, 0, -1), STONE)]
    chest = (-1, 0, t)
    parts += [Part.chest(chest, front="west"), B((0, 0, t), STONE)]
    volume[(-2, 0, t)] = "access"
    volume[(-2, 1, t)] = "access"
    parts += [B((0, up, t), GLASS) for up in (1, 2, 3)]
    parts += [B((-1, up, t), GLASS) for up in (1, 2, 3)]
    parts += [B((1, 4, t), STONE), Part.lever((1, 5, t), on="down")]
    return Circuit(parts, name="bamboo lever farm", volume=volume,
                   grows=grows)


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


#: The layout digests the segment's development run of 2026-12-11 ran
#: (``later/group8/s7/``), at 1, 2, 3 and 7 units, and the twins of 1, 2 and
#: 3 units.
LAYOUT_DIGESTS = {
    1: "0175b081d444",
    2: "4cf890bba41d",
    3: "f2e1288ee8a7",
    7: "9b6592b1d95c",
}
TILING_DIGEST = "62e47e607d6a"


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for n in range(1, 8):
            made, ran = farm(n), prototype(n)
            with self.subTest(n=n):
                self.assertEqual(texts(made.circuit()), texts(ran))
                self.assertEqual(dict(made.circuit().volume),
                                 dict(ran.volume))
                self.assertEqual(dict(made.circuit().grows), dict(ran.grows))
                self.assertEqual(texts(made.twin()),
                                 texts(prototype(n, cut_line=True)))

    def test_thirty_six_n_and_18_blocks_six_high_on_the_ground_as_it_is(
            self):
        for n in (1, 2, 7):
            made = farm(n).circuit()
            with self.subTest(n=n):
                self.assertEqual(len(made.blocks), 36 * n + 18)
                self.assertEqual(made.at(0, 63, 0).box(volume=False),
                                 ((-2, 64, -1), (1, 69, 2 * n)))
                self.assertFalse([cell for cell in made.blocks
                                  if cell[1] < 0])

    def test_the_layout_digests_the_development_run_ran(self):
        for n, digest in LAYOUT_DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(farm(n).circuit().layout_digest()[:12],
                                 digest)

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [farm(2).turned(frame) for frame in frames()]
        self.assertEqual({each.layout_digest()[:12] for each in placed},
                         {LAYOUT_DIGESTS[2]})
        self.assertEqual(len({each.placed_digest() for each in placed}), 8)

    def test_its_roles_port_net_strokes_volume_and_growth(self):
        n = 3
        rule = farm(n)
        made = rule.circuit()
        t = 2 * n
        self.assertEqual(dict(made.roles), {
            **{cell: "course" for j in range(n)
               for cell in ((1, 1, 2 * j), (-2, 0, 2 * j), (1, 0, 2 * j),
                            (-2, 0, 2 * j + 1), (1, 0, 2 * j + 1),
                            (0, 1, 2 * j + 1))},
            (0, 0, -1): "course", (0, 0, t): "course",
            (1, 4, t): "line"})
        port, = made.ports.values()
        self.assertEqual((port.name, port.cell, port.face, port.kind,
                          port.stand, port.walked),
                         ("cut", (1, 5, t), "up", HAND, None, False))
        self.assertEqual(rule.lever, (1, 5, t))
        net, = made.nets
        self.assertEqual((net.name, net.sources, net.sinks),
                         ("cut", ((1, 5, t),),
                          tuple((1, 3, 2 * j) for j in range(n))))
        self.assertEqual([(stroke.name, stroke.piston, stroke.moves,
                           stroke.returns) for stroke in made.strokes],
                         [(f"cut{j}", (1, 3, 2 * j), (), True)
                          for j in range(n)])
        self.assertEqual(rule.pistons, tuple(s.piston for s in made.strokes))
        self.assertEqual(rule.cuts, tuple((0, 3, 2 * j) for j in range(n)))
        self.assertEqual(rule.chest, (-1, 0, t))
        self.assertEqual(dict(made.grows),
                         {(0, 3, 2 * j): (STALK,) for j in range(n)})
        for j in range(n):
            self.assertEqual(made.volume[(0, 3, 2 * j)], "sweep")
            for up in (1, 2, 3):
                self.assertEqual(made.volume[(-1, up, 2 * j)], "clear")
        self.assertEqual((made.volume[(-2, 0, t)], made.volume[(-2, 1, t)]),
                         ("access", "access"))

    def test_the_hoppers_make_one_serpentine_line_to_the_chest(self):
        n = 3
        rule = farm(n)
        made = rule.circuit()
        steps = {"east": (1, 0, 0), "west": (-1, 0, 0), "south": (0, 0, 1)}
        line = list(rule.hoppers)
        self.assertEqual(len(line), 4 * n)
        for here, there in zip(line, line[1:] + [rule.chest]):
            facing = made.blocks[here].properties["facing"]
            step = steps[facing]
            self.assertEqual(tuple(a + b for a, b in zip(here, step)), there,
                             here)
        self.assertEqual(made.blocks[rule.chest].name, "minecraft:chest")

    def test_its_twin_differs_in_one_dust_alone(self):
        # The dust beside the missing one settles its sides anew, so only
        # block names are compared.
        for n in (1, 2, 3):
            rule, twin = farm(n).circuit(), farm(n).twin()
            with self.subTest(n=n):
                names = {cell: state.name
                         for cell, state in rule.blocks.items()}
                del names[(1, 5, 2 * n - 1)]
                self.assertEqual({cell: state.name for cell, state
                                  in twin.blocks.items()}, names)
                self.assertNotIn((1, 5, 2 * n - 1), twin.blocks)
                self.assertEqual(twin.blocks[(1, 4, 2 * n - 1)].name, GLASS)
                self.assertIsNone(twin.tiles)
                self.assertEqual(twin.nets, rule.nets)
                self.assertEqual(twin.strokes, rule.strokes)


class CountTests(unittest.TestCase):

    def test_one_to_seven_build_and_eight_is_refused_by_its_arithmetic(self):
        for n in range(1, 8):
            self.assertEqual(farm(n).count, n)
        self.assertEqual(BambooFarm.MOST, 7)
        for n in (8, 9, 12):
            with self.subTest(n=n):
                with self.assertRaises(NBTError) as caught:
                    farm(n)
                words = str(caught.exception)
                self.assertIn("BambooFarm lays 7 units at most, not "
                              f"{n}", words)
                self.assertIn("column 0's dust has 16 - 2 count, "
                              f"{16 - 2 * n} at {n} units", words)

    def test_what_is_no_count(self):
        for count in (True, 1.0, "1", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    farm(count)
        for count in (0, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError):
                    farm(count)

    def test_the_units_the_game_runs(self):
        self.assertEqual(BambooFarm.UNITS, (1, 2, 3, 7))


def _with_part(cell, block):
    """``bamboo._layout`` with the part at ``cell`` replaced by a plain
    ``block``, or ``block`` added there."""
    original = bamboo._layout

    def swapped(n, casing, short):
        parts, volume, grows, unit, tail = original(n, casing, short)
        parts = [part for part in parts if part.at != cell]
        parts.append(Part.block(cell, block))
        return parts, volume, grows, unit, tail

    return mock.patch.object(bamboo, "_layout", swapped)


class QuasiTests(unittest.TestCase):
    """The rule the farm stands on: no block that conducts horizontally
    beside a piston's quasi cell ``(1, 4, k)``."""

    def test_a_conductor_at_a_dividers_bed_is_refused_naming_the_cell(self):
        n = 3
        for j in range(n):
            cell = (1, 4, 2 * j + 1)
            with self.subTest(cell=cell):
                with _with_part(cell, STONE):
                    with self.assertRaises(NBTError) as caught:
                        farm(n)
                words = str(caught.exception)
                self.assertIn(f"minecraft:stone at {cell} conducts", words)
                self.assertIn(f"beside (1, 4, {2 * j})", words)
                self.assertIn("left out, armed", words)

    def test_a_conductor_at_any_side_of_a_quasi_cell_is_refused(self):
        for cell in ((2, 4, 0), (0, 4, 0), (1, 4, -1)):
            with self.subTest(cell=cell):
                with _with_part(cell, STONE):
                    with self.assertRaises(NBTError) as caught:
                        farm(1)
                self.assertIn(f"at {cell} conducts", str(caught.exception))

    def test_what_does_not_conduct_and_the_quasi_cell_itself_pass(self):
        # Stone under the stalk columns' dust alone held in every copy of
        # the review's run (stone_k_2): the quasi cell may conduct.
        with _with_part((1, 4, 1), "minecraft:tinted_glass"):
            farm(1)
        with _with_part((1, 4, 0), STONE):
            farm(1)

    def test_no_casing_reaches_a_cell_beside_a_quasi_cell(self):
        for casing in (STONE, ANDESITE, "minecraft:oak_planks"):
            made = farm(3, casing=casing).circuit()
            with self.subTest(casing=casing):
                for j in range(3):
                    x, y, z = (1, 4, 2 * j)
                    for cell in ((x, y, z), (x - 1, y, z), (x + 1, y, z),
                                 (x, y, z - 1), (x, y, z + 1)):
                        state = made.blocks.get(cell)
                        self.assertNotIn(cell, made.roles)
                        if state is not None:
                            self.assertFalse(
                                facts(state.name,
                                      state.properties).conductor, cell)


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    @staticmethod
    def thrown(rule) -> dict:
        cells = dict(rule.circuit().blocks)
        return redstone.settle(
            PlanView.of(cells), list(cells),
            forced={rule.lever: redstone.worked(cells[rule.lever])}).states

    def test_at_rest_no_fault_in_any_frame(self):
        for n in (1, 2, 7):
            for made in (farm(n).circuit(), farm(n).twin()):
                for frame in frames()[::3]:
                    with self.subTest(circuit=made.name, n=n, frame=frame):
                        placed = made.turned(frame)
                        cells = dict(placed.world_cells())
                        report = redstone.rest_state(PlanView.of(cells),
                                                     list(cells))
                        self.assertEqual(
                            (report.faults, report.jammed, report.unjudged),
                            ((), (), ()))

    def test_the_lever_thrown_powers_every_piston_up_to_seven(self):
        for n in range(1, 8):
            rule = farm(n)
            states = self.thrown(rule)
            with self.subTest(n=n):
                self.assertEqual(
                    [states[cell].properties["extended"]
                     for cell in rule.pistons], ["true"] * n)

    def test_at_eight_column_0s_piston_is_left_in(self):
        with mock.patch.object(bamboo, "_MOST", 8):
            rule = farm(8)
        states = self.thrown(rule)
        self.assertEqual([states[cell].properties["extended"]
                          for cell in rule.pistons],
                         ["false"] + ["true"] * 7)

    def test_the_twin_moves_no_piston(self):
        rule = farm(2)
        cells = dict(rule.twin().blocks)
        states = redstone.settle(
            PlanView.of(cells), list(cells),
            forced={rule.lever: redstone.worked(cells[rule.lever])}).states
        self.assertEqual([states[cell].properties["extended"]
                          for cell in rule.pistons], ["false", "false"])


class MotionTests(unittest.TestCase):

    def test_check_13_holds_each_stroke(self):
        for n in (1, 2, 7):
            for frame in (Frame((0, 63, 0), "south"),
                          Frame((0, 63, 0), "west", mirrored=True)):
                with self.subTest(n=n, frame=frame):
                    found = motion_check(farm(n).turned(frame))
                    self.assertEqual((found.faults, found.unjudged),
                                     ((), ()))


class TickerTests(unittest.TestCase):

    def test_its_hopper_line_is_not_ticker_ordered(self):
        for n in (1, 3, 7):
            for frame in (Frame((0, 63, 0), "south"),
                          Frame((0, 63, 0), "east", mirrored=True)):
                with self.subTest(n=n, frame=frame):
                    placed = farm(n).turned(frame)
                    self.assertIsNone(ticker_ordered(
                        placed.to_schematic(proven.DATA_VERSION)))


class TilingTests(unittest.TestCase):

    def test_one_tiling_text_at_counts_1_to_7(self):
        made = [farm(n).circuit() for n in range(1, 8)]
        self.assertEqual(len({each.tiling_text() for each in made}), 1)
        self.assertEqual({each.tiling_digest()[:12] for each in made},
                         {TILING_DIGEST})

    def test_its_tiles_are_the_two_columns_of_a_unit_and_the_tail(self):
        for n in (1, 3):
            tiles = farm(n).circuit().tiles
            with self.subTest(n=n):
                self.assertEqual((tiles.count, tiles.step), (n, (0, 0, 2)))
                self.assertEqual({cell[2] for cell in tiles.unit}, {0, 1})
                self.assertEqual({cell[2] for cell in tiles.tail}, {2 * n})
                self.assertEqual(tiles.items, ())

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(
            farm(2, casing=ANDESITE).circuit().tiling_digest()[:12],
            TILING_DIGEST)


AT = (12, FLOOR, 12)


class StandingTests(MachineSceneCase):
    """The placed farm laid over the stone scene as a plan, nothing
    written."""

    def box(self, placed, *, above=0):
        (x0, y0, z0), (x1, y1, z1) = placed.box()
        return (x0, y0, z0), (x1, y1 + above, z1)

    def test_no_monster_spawns_in_its_claim_and_without_lamps_one_does(self):
        _, save = self.scene()
        for n in (1, 3):
            placed = farm(n).turned(Frame(AT, "south"))
            cells = placed.world_cells()
            claim = placed.claim()
            low, high = self.box(placed, above=1)
            with self.subTest(n=n):
                found = spawnable(save, low, high, overlay=cells)
                self.assertEqual(
                    [s for s in found if (s.x, s.y, s.z) in claim], [])
                dark = {cell: (BlockState(GLASS) if state.name == GLOW
                               else state) for cell, state in cells.items()}
                found = spawnable(save, low, high, overlay=dark)
                self.assertTrue(
                    [s for s in found if (s.x, s.y, s.z) in claim])

    def test_block_light_is_9_or_more_in_each_cut_cell_under_a_roof(self):
        _, save = self.scene()
        for n in (1, 7):
            placed = farm(n).turned(Frame(AT, "east"))
            cells = dict(placed.world_cells())
            (x0, y0, z0), (x1, y1, z1) = placed.box()
            roof = {(x, y1 + 1, z): BlockState(STONE)
                    for x in range(x0 - 1, x1 + 2)
                    for z in range(z0 - 1, z1 + 2)}
            field = simulate_block_light(save, (x0, y0, z0),
                                         (x1, y1 + 1, z1),
                                         overlay={**cells, **roof})
            for local in farm(n).cuts:
                with self.subTest(n=n, cut=local):
                    self.assertGreaterEqual(
                        field.level(*placed.world_cell(local)), 9)

    def test_nothing_it_lays_is_unsupported(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            placed = farm(2).turned(frame)
            low, high = self.box(placed, above=1)
            with self.subTest(frame=frame):
                self.assertEqual(unsupported(
                    save, low, high, overlay=placed.world_cells()), [])


class ScenarioTests(unittest.TestCase):

    def test_harvest_step_for_step(self):
        n = 2
        rule = farm(n)
        scenario, = rule.scenarios()
        self.assertEqual(scenario.name, "harvest")
        steps = list(scenario.steps)
        self.assertEqual(steps[:3], [Snapshot("rest"), Wake(),
                                     Unchanged("rest")])
        self.assertEqual(steps[-1], Unchanged("rest", name="restored"))
        hoppers = [(x, 0, c) for c in range(4) for x in (-1, 0)]
        expected = []
        for r in range(3):
            expected += [Grow((0, 2, 0), (0, 3, 2), 120), Wait(120),
                         Expect((0, 3, 0), block=STALK),
                         Expect((0, 3, 2), block=STALK),
                         Use((1, 5, 4)), Still(timeout=20, name=f"cut_{r}"),
                         Snapshot(f"out_{r}"),
                         Expect((1, 3, 0), {"extended": "true"}),
                         Expect((1, 3, 2), {"extended": "true"}),
                         Use((1, 5, 4)), Still(timeout=20, name=f"back_{r}"),
                         Snapshot(f"home_{r}"),
                         Expect((0, 3, 0), block=AIR),
                         Expect((0, 3, 2), block=AIR),
                         Holds((-1, 0, 4), BAMBOO, 2 * (r + 1), within=124,
                               name=f"chest_{r}")]
            expected += [Holds(cell, None, 0) for cell in hoppers]
            expected += [Lying((-3, -1, -2), (2, 6, 5), None, 0,
                               name=f"loose_{r}"),
                         Holds((-1, 0, 4), None, 2 * (r + 1))]
        self.assertEqual(steps[3:-1], expected)

    def test_its_poses_show_every_stroke_out_and_home(self):
        scenario, = farm(1).scenarios()
        self.assertEqual([name for _, _, name in scenario.poses()],
                         ["out_0", "home_0", "out_1", "home_1", "out_2",
                          "home_2"])

    def test_its_measures(self):
        self.assertEqual(farm(3).measures(), {"harvest": {
            "cut_0": 3, "back_0": 3, "cut_1": 3, "back_1": 3, "cut_2": 3,
            "back_2": 3}})

    def test_its_cases(self):
        one = farm(1)
        self.assertEqual(
            [(case, circuit, expect)
             for case, circuit, _, expect in one.cases()],
            [("bamboo_farm_1", one.circuit(), "pass"),
             ("bamboo_farm_1_twin", one.twin(), "fail")])
        for n in (2, 3, 7):
            made = farm(n)
            self.assertEqual([(case, expect) for case, _, _, expect
                              in made.cases()],
                             [(f"bamboo_farm_{n}", "pass")])
        self.assertEqual(one.cases()[0][2], one.scenarios())
        self.assertEqual(one.cases()[1][2], one.twin_scenarios())

    def test_the_twin_is_asked_the_harvest_less_its_poses(self):
        # A pose of the twin would show the stalk's growth into the cut
        # cell with no piston seen to travel, which gate 8 refuses.
        rule, = farm(2).scenarios()
        twin, = farm(2).twin_scenarios()
        self.assertEqual(twin.name, "harvest")
        self.assertEqual(twin.poses(), ())
        self.assertEqual(list(twin.steps),
                         [step for step in rule.steps
                          if not (isinstance(step, Snapshot)
                                  and step.name != "rest")])

    def test_its_cases_compile_through_the_probe(self):
        for n in (1, 7):
            for case_id, made, scenarios, expect in farm(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "bamboos", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8)
                    self.assertTrue(all(case.positional
                                        for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    self.assertTrue(all(pm.trace_by_chance(case)
                                        for case in compiled))


class RefusalTests(unittest.TestCase):

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    farm(1, casing=casing)

    def test_a_casing_that_cannot_carry_it_is_refused_by_name(self):
        for casing in ("minecraft:oak_stairs", "minecraft:sand",
                       "minecraft:redstone_block"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    farm(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"BambooFarm refuses casing={casing}"),
                    str(caught.exception))

    def test_stone_is_the_casing_unless_said(self):
        self.assertEqual(farm(1).casing.name, STONE)
        self.assertEqual(farm(1), farm(1, casing=STONE))


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = farm(2), farm(2)
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, farm(3))
        self.assertNotEqual(one, farm(2, casing=ANDESITE))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.count = 3
        self.assertIs(one.circuit(), one.circuit())
        self.assertIs(one.twin(), one.twin())
        self.assertEqual(repr(one),
                         "<BambooFarm count=2 casing=minecraft:stone>")
        self.assertEqual(bamboo.__all__, ["BambooFarm"])

    def test_at_and_turned_place_the_circuit(self):
        one = farm(2)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))


class WordTests(unittest.TestCase):

    def test_describe_says_how_it_is_worked_and_what_it_is_proven_by(self):
        words = farm(3).describe()
        self.assertIn("A bamboo farm of 3 units", words)
        self.assertIn("pull the lever (cut)", words)
        self.assertIn("within 156 ticks of the push back", words)
        self.assertIn("16 - 2 count", words)
        self.assertIn("proof='static' writes it at 1 unit only", words)
        self.assertIn("The observer-fired farm is not built", words)
        self.assertIn("Nothing is planted by hand", words)
        self.assertIn("1 unit", farm(1).describe())
        self.assertIn("the 3 pieces reach the chest", words)

    def test_a_farm_of_one_unit_says_its_one_piece_in_the_singular(self):
        words = farm(1).describe()
        self.assertIn("the 1 piece reaches the chest within 92 ticks", words)
        self.assertNotIn("1 pieces", words)

    def test_what_it_says_of_an_earthwork_is_what_craft_reads(self):
        # Held to the readers it names, so it fails as stale the day craft
        # classes bamboo as vegetation or an earthwork takes it.
        from heaton_voxel.craft import blockinfo
        from heaton_voxel.craft.build._common import _takes
        words = farm(2).describe()
        self.assertIn("craft reads it as built, not as vegetation", words)
        self.assertFalse(blockinfo.is_vegetation("minecraft:bamboo"))
        self.assertFalse(blockinfo.is_tree("minecraft:bamboo"))
        self.assertFalse(_takes(BlockState("minecraft:bamboo")))
        self.assertIn("Its mud is natural ground", words)
        self.assertTrue(blockinfo.is_natural_ground("minecraft:mud"))
        self.assertTrue(_takes(BlockState("minecraft:mud")))
        self.assertNotIn("bamboo is vegetation", words)

    def test_the_docstring_names_the_games_wire_class_as_the_game_does(self):
        self.assertIn("``RedstoneWireBlock``", bamboo.__doc__)
        self.assertNotIn("RedStoneWireBlock", bamboo.__doc__)

    def test_the_docstring_says_the_cause_and_cites_the_run(self):
        doc = bamboo.__doc__
        self.assertIn("lever_cause.py", doc)
        self.assertIn("49, 98, 98,\n50, 50, 98, 98 and 50 of 272", doc)
        self.assertIn("stone_d_2", doc)
        self.assertIn("stone_k_2", doc)
        self.assertIn("The observer\ntrigger is not built", doc)


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


def run_verdicts(n) -> dict:
    """Passes of the farm of ``n`` units at each of the eight frames over
    every class and residue, pinned to each turned layout's own digest:
    what the writer's tests patch ``proven.VERDICTS`` with. No number of
    the game's is in it."""
    rule = farm(n)
    made = rule.circuit()
    scenarios = rule.scenarios()
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
            positional=True, scenarios=tuple(s.name for s in scenarios),
            scenario_digests=tuple(s.digest() for s in scenarios),
            failed=None, rule=f"bamboo_farm_{n}", family="bamboos",
            placed=turned.placed_digest(), deterministic=False, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def tilings() -> dict:
    """Counts 1, 2, 3 and 7 of the farm's tiling, as each stood in every
    frame: what the tiled write patches ``proven.TILINGS`` with."""
    made = farm(1).circuit()
    placed = tuple(
        (facing, mirrored,
         made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
         .placed_tiling_digest()) for facing, mirrored in FRAMES)
    counts = tuple((n, farm(n).circuit().layout_digest())
                   for n in BambooFarm.UNITS)
    return {made.tiling_digest(): Tiling(counts, placed, ((),))}


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the farm."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, made, frame=None, **given):
        _, save = self.scene()
        placed = made.turned(frame or Frame(AT, "south"))
        low, high = placed.box(volume=False)
        self.assertIsNotNone(site_class(low, tuple(
            top - bottom + 1 for bottom, top in zip(low, high))),
            "an interior site")
        b = Builder(save)
        return save, b, placed, b.machine(placed, dig=True, **given)

    def test_one_unit_is_written_static_in_stone_and_in_andesite(self):
        for casing in (STONE, ANDESITE):
            with self.subTest(casing=casing):
                save, b, placed, result = self.write(
                    farm(1, casing=casing).circuit(), proof="static")
                self.assertEqual(result.proof.level, "static")
                self.assertEqual(result.written + result.already, 54)
                self.assertIn("the walk to port 'cut' at "
                              f"{placed.world_cell((1, 5, 2))}: its rule "
                              "gives it no stand", result.unjudged)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest,
                                  report.unsupported), ([], [], []))

    def test_two_units_are_refused_static_as_not_judged(self):
        with self.assertRaises(Refused) as caught:
            self.write(farm(2).circuit(), proof="static")
        faults = caught.exception.faults
        self.assertEqual(len(faults), 2)
        for fault in faults:
            self.assertTrue(fault.startswith(
                "not judged, and the game has not run this layout: net cut:"),
                fault)
            self.assertIn("another piston of the machine's", fault)

    def test_the_twin_of_one_is_refused_as_unreached(self):
        with self.assertRaises(Refused) as caught:
            self.write(farm(1).twin(), proof="static")
        finding, = caught.exception.faults
        self.assertEqual((finding.kind, finding.net), ("unreached", "cut"))
        self.assertIn("stays retracted", finding.reason)

    def test_a_twin_of_two_is_refused_as_not_judged(self):
        with self.assertRaises(Refused) as caught:
            self.write(farm(2).twin(), proof="static")
        faults = caught.exception.faults
        self.assertEqual(len(faults), 2)
        for fault in faults:
            self.assertIsInstance(fault, str)
            self.assertTrue(fault.startswith("not judged"), fault)

    def test_the_default_proof_refuses_it_with_no_verdict(self):
        with self.assertRaises(Refused):
            self.write(farm(1).circuit())

    def test_written_at_run_in_all_eight_frames_under_passes_made_here(self):
        self.verdicts.update(run_verdicts(2))
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                save, b, placed, result = self.write(farm(2).circuit(),
                                                     frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest), ([], []))

    def test_four_units_are_written_at_tiled(self):
        for n in BambooFarm.UNITS:
            self.verdicts.update(run_verdicts(n))
        self.tilings.update(tilings())
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            with self.subTest(frame=frame):
                _, _, _, result = self.write(farm(4).circuit(), frame)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.bamboo as m; "
             "print(m.BambooFarm.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "BambooFarm"), done.stderr)


if __name__ == "__main__":
    unittest.main()
