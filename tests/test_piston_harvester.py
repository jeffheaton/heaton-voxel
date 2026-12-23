"""PistonHarvester: the catalog's "piston over a row" -- a row of nether wart
on soul sand, every plant cut at once by one floor lever's line of plain
pistons into a gutter over one line of hoppers to a chest
(``craft/build/machines/harvester.py``).

What it lays is written out here literally, as the prototype the game ran,
``later/group9/proto/harvlay.py``'s ``build(n, planted=3)`` (the design's
``harvripe2``), transcribed loop for loop -- never read back from the code
under test -- with the ripe wart a ``Part.crop`` where the prototype wrote
it as a plain block, the one state ``minecraft:nether_wart[age=3]`` either
way. So a change to it, which reruns its family in the game, fails here by
name. Nothing here reads a shipped verdict: the writer's tests write at
``proof="static"`` or patch the tables with passes made for the test.

* ``LayoutTests`` hold the rule's cells against the prototype at 1, 2, 3
  and 14 plants, its block count and box, its roles, ports, net, strokes
  (each ``returns=True``, each cutting its plant), volume and growth; one
  line of hoppers into the chest; the twin differing in one piston; the
  layout digests as built; one layout digest in eight frames.
* ``CountTests`` hold its counts: 1 to 14 built, 15 refused naming ``15 -
  count``, and what is no count; ``CropTests`` each farmland crop refused
  by name, and anything else that is no crop.
* ``QuasiTests`` hold the rule the row stands on: nothing that conducts
  beside a piston's quasi cell, refused naming the cell.
* ``SignalTests`` hold it to the static signal model: at rest no fault;
  the lever thrown, every piston out at 1 to 14 plants; at 15, built past
  the cap, plant 0's piston left in.
* ``MotionTests`` hold check 13: each stroke cuts its plant and comes back
  (``returns=True``) with no fault, the plant ripe, young or cut.
* ``TickerTests``, ``TilingTests``.
* ``StandingTests`` lay the placed row over the stone scene and ask the
  readers: no spawnable cell in its claim (and one without its lamps),
  block light 14 in every plant's cell and 13 in the gutter, nothing the
  game will not keep.
* ``ScenarioTests``, ``RefusalTests``, ``ValueTests`` and ``WordTests``.
* ``WriterTests`` hold ``Builder.machine`` and ``verify``: one plant
  written at ``proof="static"``, two refused there as not judged (what
  check 12 says of the net as built), the twin of one written there too
  since no static check refuses it, the default proof refusing with no
  verdict; written at ``run`` in all eight frames under passes made here,
  at ``tiled`` at four plants; ``verify`` holding a row cut and a row
  half grown; and the row laid again over itself replanting what was cut
  and keeping what is growing.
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
from heaton_voxel.craft.build.machines import harvester, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
)
from heaton_voxel.craft.build.machines.harvester import (  # noqa: E402
    PistonHarvester,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Grow,
    Holds,
    Lying,
    Place,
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
    stroke_poses,
)
from heaton_voxel.craft.build.machines.stock import WART  # noqa: E402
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
GLOW = "minecraft:glowstone"
SAND = "minecraft:soul_sand"
AIR = "minecraft:air"
ANDESITE = "minecraft:andesite"
RIPE = f"{WART}[age=3]"


def row(n=1, **given) -> PistonHarvester:
    return PistonHarvester(n, **given)


def prototype(n, twin=False) -> Circuit:
    """``proto/harvlay.py``'s ``build(n, planted=3)``, which the game ran
    on 2026-12-14 (``harvripe1`` and ``harvripe2``), transcribed loop for
    loop: its parts and volume, no casing marked, no port, net, stroke or
    tiles declared. The prototype wrote the ripe wart as a plain block,
    which ``Part.block`` now sends to ``Part.crop``; the state is the
    same."""
    parts, volume = [], {}
    B = Part.block
    for k in range(n):
        parts.append(Part.hopper((-1, 0, k), into="south"))
        parts += [B((-2, 0, k), STONE), B((-2, 1, k), GLASS)]
        volume[(-1, 1, k)] = "clear"
        parts.append(B((-1, 2, k), GLASS))
        parts.append(B((0, 0, k), SAND))
        parts.append(Part.crop((0, 1, k), WART, age=3))
        parts.append(B((0, 2, k), GLOW))
        parts.append(B((1, 0, k), STONE))
        away = twin and k == 0
        parts.append(Part.piston((1, 1, k),
                                 pushing="east" if away else "west"))
        if away:
            volume[(2, 1, k)] = "sweep"
        parts += [B((1, 2, k), GLASS), Part.dust((1, 3, k))]
    parts += [B((-1, 0, -1), STONE), B((0, 0, -1), STONE),
              B((-1, 1, -1), GLASS), B((0, 1, -1), GLASS)]
    parts.append(Part.chest((-1, 0, n), front="west"))
    volume[(-2, 0, n)] = "access"
    volume[(-2, 1, n)] = "access"
    parts += [B((0, 0, n), STONE), B((0, 1, n), GLASS), B((-1, 1, n), GLASS),
              B((1, 2, n), GLASS), Part.dust((1, 3, n)),
              B((2, 2, n), STONE), Part.lever((2, 3, n), on="down")]
    return Circuit(parts, name="wart harvester", volume=volume)


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


#: The layout digests as built (2026-12-14), at 1, 2, 3 and 14 plants, and
#: the twin's at 1. The family's run will name these; a change here moves
#: what it ran.
LAYOUT_DIGESTS = {
    1: "be6b230343d1",
    2: "e886d26ddbbb",
    3: "49af1441b20b",
    14: "491f613d45b8",
}
TWIN_DIGEST = "eab479c3f33c"
TILING_DIGEST = "3e6405b8f481"


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for n in (1, 2, 3, 14):
            made, ran = row(n), prototype(n)
            with self.subTest(n=n):
                self.assertEqual(texts(made.circuit()), texts(ran))
                self.assertEqual(dict(made.circuit().volume),
                                 dict(ran.volume))
                self.assertEqual(dict(made.circuit().grows), dict(ran.grows))
                self.assertEqual(texts(made.twin()),
                                 texts(prototype(n, twin=True)))
                self.assertEqual(dict(made.twin().volume),
                                 dict(prototype(n, twin=True).volume))

    def test_eleven_n_and_12_blocks_four_high_on_the_ground_as_it_is(self):
        for n in (1, 2, 3, 14):
            made = row(n).circuit()
            with self.subTest(n=n):
                self.assertEqual(len(made.blocks), 11 * n + 12)
                self.assertEqual(made.at(0, 63, 0).box(volume=False),
                                 ((-2, 64, -1), (2, 67, n)))
                self.assertFalse([cell for cell in made.blocks
                                  if cell[1] < 0])
        self.assertEqual((len(row(3).circuit().blocks),
                          len(row(14).circuit().blocks)), (45, 166))

    def test_the_layout_digests_as_built(self):
        for n, digest in LAYOUT_DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(row(n).circuit().layout_digest()[:12],
                                 digest)
        self.assertEqual(row(1).twin().layout_digest()[:12], TWIN_DIGEST)

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [row(3).turned(frame) for frame in frames()]
        self.assertEqual({each.layout_digest()[:12] for each in placed},
                         {LAYOUT_DIGESTS[3]})
        self.assertEqual(len({each.placed_digest() for each in placed}), 8)

    def test_its_roles_ports_net_strokes_volume_and_growth(self):
        n = 3
        rule = row(n)
        made = rule.circuit()
        self.assertEqual(dict(made.roles), {
            **{cell: "course" for k in range(n)
               for cell in ((-2, 0, k), (1, 0, k))},
            (-1, 0, -1): "course", (0, 0, -1): "course",
            (0, 0, n): "course", (2, 2, n): "line"})
        ports = made.ports
        self.assertEqual(sorted(ports), ["harvest", "out"])
        harvest, out = ports["harvest"], ports["out"]
        self.assertEqual((harvest.cell, harvest.face, harvest.kind,
                          harvest.stand, harvest.walked),
                         ((2, 3, n), "up", HAND, None, False))
        self.assertEqual((out.cell, out.face, out.kind),
                         ((-1, 0, n), "west", "item_out"))
        self.assertEqual((rule.lever, rule.chest), ((2, 3, n), (-1, 0, n)))
        net, = made.nets
        self.assertEqual((net.name, net.sources, net.sinks, net.kind),
                         ("harvest", ((2, 3, n),),
                          tuple((1, 1, k) for k in range(n)), "signal"))
        self.assertEqual([(stroke.name, stroke.piston, stroke.moves,
                           stroke.returns) for stroke in made.strokes],
                         [(f"cut{k}", (1, 1, k), (), True)
                          for k in range(n)])
        for k in range(n):
            self.assertEqual(made.cuts(f"cut{k}"), ((0, 1, k),))
        self.assertEqual(rule.pistons, tuple(s.piston for s in made.strokes))
        self.assertEqual(rule.plants, tuple((0, 1, k) for k in range(n)))
        self.assertEqual(dict(made.grows),
                         {(0, 1, k): (WART,) for k in range(n)})
        self.assertEqual(dict(made.volume), {
            **{(-1, 1, k): "clear" for k in range(n)},
            (-2, 0, n): "access", (-2, 1, n): "access"})
        self.assertEqual({part.kind for part in made.parts
                          if part.at in rule.plants}, {"crop"})
        self.assertEqual(str(made.blocks[(0, 1, 0)]), RIPE)

    def test_one_line_of_hoppers_into_the_chest_all_written_empty(self):
        n = 3
        rule = row(n)
        made = rule.circuit()
        line = list(rule.hoppers)
        self.assertEqual(line, [(-1, 0, k) for k in range(n)])
        for here, there in zip(line, line[1:] + [rule.chest]):
            self.assertEqual(made.blocks[here].properties["facing"],
                             "south")
            self.assertEqual((here[0], here[1], here[2] + 1), there)
        self.assertEqual(made.blocks[rule.chest].name, "minecraft:chest")
        held = {part.at: part.contents for part in made.parts
                if part.contents is not None}
        self.assertEqual(sorted(held), sorted(line + [rule.chest]))
        for cell, contents in held.items():
            self.assertEqual(contents.items, (), cell)

    def test_its_twin_differs_in_one_piston(self):
        rule, twin = row(1).circuit(), row(1).twin()
        mine, theirs = texts(rule), texts(twin)
        self.assertEqual(sorted(cell for cell in mine
                                if mine[cell] != theirs.get(cell)),
                         [(1, 1, 0)])
        self.assertEqual(set(mine), set(theirs))
        self.assertEqual(twin.blocks[(1, 1, 0)].properties["facing"], "east")
        self.assertEqual(dict(twin.volume),
                         {**dict(rule.volume), (2, 1, 0): "sweep"})
        self.assertIsNone(twin.tiles)
        self.assertEqual(twin.nets, rule.nets)
        self.assertEqual(twin.strokes, rule.strokes)
        self.assertEqual(twin.cuts("cut0"), ())


class CountTests(unittest.TestCase):

    def test_one_to_fourteen_build_and_fifteen_is_refused(self):
        for n in range(1, 15):
            self.assertEqual(row(n).count, n)
        self.assertEqual(PistonHarvester.MOST, 14)
        for n in (15, 16, 30):
            with self.subTest(n=n):
                with self.assertRaises(NBTError) as caught:
                    row(n)
                words = str(caught.exception)
                self.assertIn("PistonHarvester lays 14 plants at most, not "
                              f"{n}", words)
                self.assertIn("plant 0's dust has 15 - count, "
                              f"{15 - n} at {n} plants", words)
                self.assertIn("Lay two rows, each with its lever and chest",
                              words)

    def test_what_is_no_count(self):
        for count in (True, 1.0, "1", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    row(count)
        for count in (0, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError):
                    row(count)

    def test_the_units_the_game_runs(self):
        self.assertEqual(PistonHarvester.UNITS, (1, 2, 3, 14))


class CropTests(unittest.TestCase):

    def test_nether_wart_is_the_crop_by_either_name(self):
        self.assertEqual(row(1).crop, WART)
        self.assertEqual(row(1, crop="nether_wart"), row(1))
        self.assertEqual(row(1, crop=WART), row(1))

    def test_each_farmland_crop_is_refused_by_name(self):
        for crop in ("wheat", "carrots", "potatoes", "beetroots"):
            for given in (crop, f"minecraft:{crop}"):
                with self.subTest(crop=given):
                    with self.assertRaises(NBTError) as caught:
                        row(1, crop=given)
                    words = str(caught.exception)
                    self.assertTrue(words.startswith(
                        f"PistonHarvester refuses crop={given}: {crop} "
                        f"stands on farmland"), words)
                    self.assertIn("turns it to dirt", words)
                    self.assertIn("A watered field is WaterHarvestField's",
                                  words)

    def test_anything_else_is_no_crop(self):
        for crop in ("minecraft:torchflower_crop", "minecraft:pitcher_crop",
                     "minecraft:stone", "sweet_berry_bush",
                     "minecraft:nether_wart[age=3]"):
            with self.subTest(crop=crop):
                with self.assertRaises(NBTError) as caught:
                    row(1, crop=crop)
                self.assertIn("is no crop of parts.CROPS",
                              str(caught.exception))
        for crop in (None, 3, BlockState(WART, {"age": "3"})):
            with self.subTest(crop=crop):
                with self.assertRaises(TypeError):
                    row(1, crop=crop)


def _with_part(cell, block):
    """``harvester._layout`` with the part at ``cell`` replaced by a plain
    ``block``, or ``block`` added there."""
    original = harvester._layout

    def swapped(n, casing, crop, twin):
        parts, volume, unit, tail = original(n, casing, crop, twin)
        parts = [part for part in parts if part.at != cell]
        parts.append(Part.block(cell, block))
        return parts, volume, unit, tail

    return mock.patch.object(harvester, "_layout", swapped)


class QuasiTests(unittest.TestCase):
    """The rule the row stands on: no block that conducts horizontally
    beside a piston's quasi cell ``(1, 2, k)``."""

    def test_a_conductor_between_two_beds_is_refused_naming_the_cell(self):
        # A conductor in a bed cell stands beside the quasi cells either
        # side of it; the first in (across, out) order is named.
        n = 3
        for k in (1, 2):
            cell = (1, 2, k)
            with self.subTest(cell=cell):
                with _with_part(cell, STONE):
                    with self.assertRaises(NBTError) as caught:
                        row(n)
                words = str(caught.exception)
                self.assertIn(f"minecraft:stone at {cell} conducts", words)
                self.assertIn(f"beside (1, 2, {k - 1})", words)
                self.assertIn("left out, armed", words)

    def test_a_conductor_at_any_side_of_a_quasi_cell_is_refused(self):
        for cell in ((0, 2, 0), (2, 2, 0), (1, 2, -1), (1, 2, 1)):
            with self.subTest(cell=cell):
                with _with_part(cell, STONE):
                    with self.assertRaises(NBTError) as caught:
                        row(1)
                self.assertIn(f"at {cell} conducts", str(caught.exception))

    def test_what_does_not_conduct_and_the_quasi_cell_itself_pass(self):
        with _with_part((1, 2, 1), "minecraft:tinted_glass"):
            row(1)
        with _with_part((1, 2, 0), STONE):
            row(1)

    def test_no_casing_reaches_a_cell_beside_a_quasi_cell(self):
        for casing in (STONE, ANDESITE, "minecraft:oak_planks"):
            made = row(3, casing=casing).circuit()
            with self.subTest(casing=casing):
                for k in range(3):
                    x, y, z = (1, 2, k)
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
    def thrown(made, lever) -> dict:
        cells = dict(made.blocks)
        return redstone.settle(
            PlanView.of(cells), list(cells),
            forced={lever: redstone.worked(cells[lever])}).states

    def test_at_rest_no_fault_in_any_frame(self):
        for n in (1, 2, 14):
            for made in (row(n).circuit(), row(n).twin()):
                for frame in frames()[::3]:
                    with self.subTest(circuit=made.name, n=n, frame=frame):
                        placed = made.turned(frame)
                        cells = dict(placed.world_cells())
                        report = redstone.rest_state(PlanView.of(cells),
                                                     list(cells))
                        self.assertEqual(
                            (report.faults, report.jammed, report.unjudged),
                            ((), (), ()))

    def test_the_lever_thrown_powers_every_piston_up_to_fourteen(self):
        for n in range(1, 15):
            rule = row(n)
            states = self.thrown(rule.circuit(), rule.lever)
            with self.subTest(n=n):
                self.assertEqual(
                    [states[cell].properties["extended"]
                     for cell in rule.pistons], ["true"] * n)

    def test_at_fifteen_plant_0s_piston_is_left_in(self):
        with mock.patch.object(harvester, "_MOST", 15):
            rule = row(15)
        states = self.thrown(rule.circuit(), rule.lever)
        self.assertEqual([states[cell].properties["extended"]
                          for cell in rule.pistons],
                         ["false"] + ["true"] * 14)

    def test_the_twins_first_piston_goes_out_away_from_the_row(self):
        rule = row(1)
        states = self.thrown(rule.twin(), rule.lever)
        piston = states[(1, 1, 0)]
        self.assertEqual((piston.properties["extended"],
                          piston.properties["facing"]), ("true", "east"))


class MotionTests(unittest.TestCase):

    @staticmethod
    def overlaid(placed, state) -> dict:
        cells = dict(placed.world_cells())
        for k in range(len(placed.strokes)):
            cells[placed.world_cell((0, 1, k))] = BlockState.parse(state)
        return cells

    def test_check_13_holds_each_cut_that_returns(self):
        for n in (1, 2, 14):
            for frame in (Frame((0, 63, 0), "south"),
                          Frame((0, 63, 0), "west", mirrored=True)):
                placed = row(n).turned(frame)
                self.assertTrue(all(stroke.returns
                                    for stroke in placed.strokes))
                for state in (None, f"{WART}[age=0]", f"{WART}[age=2]",
                              AIR):
                    with self.subTest(n=n, frame=frame, state=state):
                        cells = (None if state is None
                                 else self.overlaid(placed, state))
                        found = motion_check(placed, overlay=cells)
                        self.assertEqual((found.faults, found.unjudged),
                                         ((), ()))
                        self.assertEqual(found.judged, ("motion",))
                        self.assertEqual(
                            found.poses,
                            tuple(sorted((f"cut{k}", "rest")
                                         for k in range(n))))
                        for k in range(n):
                            self.assertIn(placed.world_cell((0, 1, k)),
                                          found.swept)

    def test_each_stroke_cuts_its_own_plant_and_no_other(self):
        placed = row(3).turned(Frame((10, 63, 10), "east"))
        for k in range(3):
            self.assertEqual(placed.world_cuts(f"cut{k}"),
                             (placed.world_cell((0, 1, k)),))

    def test_the_twins_stroke_passes_and_cuts_nothing(self):
        found = motion_check(row(1).twin().at(0, 63, 0))
        self.assertEqual((found.faults, found.unjudged), ((), ()))


class TickerTests(unittest.TestCase):

    def test_its_hopper_line_is_not_ticker_ordered(self):
        for n in (1, 3, 14):
            for frame in (Frame((0, 63, 0), "south"),
                          Frame((0, 63, 0), "east", mirrored=True)):
                with self.subTest(n=n, frame=frame):
                    placed = row(n).turned(frame)
                    self.assertIsNone(ticker_ordered(
                        placed.to_schematic(proven.DATA_VERSION)))


class TilingTests(unittest.TestCase):

    def test_one_tiling_text_at_counts_1_to_14(self):
        made = [row(n).circuit() for n in range(1, 15)]
        self.assertEqual(len({each.tiling_text() for each in made}), 1)
        self.assertEqual({each.tiling_digest()[:12] for each in made},
                         {TILING_DIGEST})

    def test_its_tiles_are_one_plant_and_the_tail(self):
        for n in (1, 3):
            tiles = row(n).circuit().tiles
            with self.subTest(n=n):
                self.assertEqual((tiles.count, tiles.step), (n, (0, 0, 1)))
                self.assertEqual({cell[2] for cell in tiles.unit}, {0})
                self.assertEqual(len(tiles.unit), 12)
                self.assertEqual({cell[2] for cell in tiles.tail}, {n})
                self.assertEqual(tiles.items, ())

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(
            row(2, casing=ANDESITE).circuit().tiling_digest()[:12],
            TILING_DIGEST)


AT = (12, FLOOR, 12)


class StandingTests(MachineSceneCase):
    """The placed row laid over the stone scene as a plan, nothing
    written."""

    @staticmethod
    def box(placed, *, above=0):
        (x0, y0, z0), (x1, y1, z1) = placed.box()
        return (x0, y0, z0), (x1, y1 + above, z1)

    def test_no_monster_spawns_in_its_claim_and_without_lamps_one_does(self):
        _, save = self.scene()
        for n in (1, 3, 14):
            placed = row(n).turned(Frame(AT, "south"))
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

    def test_block_light_is_14_over_every_plant_and_13_in_the_gutter(self):
        _, save = self.scene()
        for n, facing in ((1, "south"), (3, "west"), (14, "east")):
            rule = row(n)
            placed = rule.turned(Frame(AT, facing))
            low, high = self.box(placed, above=1)
            field = simulate_block_light(save, low, high,
                                         overlay=dict(placed.world_cells()))
            with self.subTest(n=n):
                self.assertEqual(
                    [field.level(*placed.world_cell(cell))
                     for cell in rule.plants], [14] * n)
                self.assertEqual(
                    [field.level(*placed.world_cell((-1, 1, k)))
                     for k in range(n)], [13] * n)

    def test_nothing_it_lays_is_unsupported(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            placed = row(3).turned(frame)
            low, high = self.box(placed, above=1)
            with self.subTest(frame=frame):
                self.assertEqual(unsupported(
                    save, low, high, overlay=placed.world_cells()), [])


class ScenarioTests(unittest.TestCase):

    def test_harvest_step_for_step(self):
        n = 2
        scenario, = row(n).scenarios()
        self.assertEqual(scenario.name, "harvest")
        chest, lever = (-1, 0, 2), (2, 3, 2)
        plants = [(0, 1, 0), (0, 1, 1)]
        pistons = [(1, 1, 0), (1, 1, 1)]
        hoppers = [(-1, 0, 0), (-1, 0, 1)]
        loose = Lying((-3, -1, -2), (3, 4, 3), None, 0)
        expected = [Snapshot("rest"), Wake(),
                    Unchanged("rest", name="at_rest")]
        for r in (0, 1):
            expected += [Place(cell, f"{WART}[age=0]") for cell in plants]
            expected += [Use(lever), Still(timeout=20, name=f"cut_{r}"),
                         Snapshot(f"out_{r}")]
            expected += [Expect(cell, {"extended": "true"})
                         for cell in pistons]
            expected += [Use(lever), Still(timeout=20, name=f"back_{r}"),
                         Snapshot(f"home_{r}")]
            expected += [Expect(cell, block=AIR) for cell in plants]
        expected += [Wait(124), Holds(chest, WART, 4, name="counted")]
        expected += [Holds(cell, None, 0) for cell in hoppers] + [loose]
        expected += [Place(cell, f"{WART}[age=0]") for cell in plants]
        expected += [Grow(cell, cell, 300, until=(cell, WART, {"age": "3"}))
                     for cell in plants]
        expected += [Wait(310)]
        expected += [Expect(cell, {"age": "3"}, block=WART)
                     for cell in plants]
        expected += [Use(lever), Still(timeout=20, name="cut_2"),
                     Snapshot("out_2"),
                     Use(lever), Still(timeout=20, name="back_2"),
                     Snapshot("home_2"),
                     Wait(140),
                     Holds(chest, WART, at_least=8, at_most=12, name="ripe")]
        expected += [Holds(cell, None, 0) for cell in hoppers] + [loose]
        expected += [Place(cell, RIPE) for cell in plants]
        expected += [Unchanged("rest", name="restored")]
        self.assertEqual(list(scenario.steps), expected)
        self.assertEqual(scenario.plan, row(n).scenarios()[0].plan)

    def test_its_waits_and_ranges_by_count(self):
        for n in (1, 3, 14):
            scenario, = row(n).scenarios()
            waits = [step.ticks for step in scenario.steps
                     if isinstance(step, Wait)]
            counts = [step for step in scenario.steps
                      if isinstance(step, Holds) and step.item == WART]
            with self.subTest(n=n):
                self.assertEqual(waits, [60 + 32 * n, 310, 60 + 40 * n])
                self.assertEqual([(c.count, c.at_least, c.at_most)
                                  for c in counts],
                                 [(2 * n, None, None),
                                  (None, 4 * n, 6 * n)])

    def test_it_names_no_plan_field(self):
        scenario, = row(3).scenarios()
        twin, = row(1).twin_scenarios()
        for each in (scenario, twin):
            plan = each.plan
            self.assertEqual((plan.environment, plan.dimension, plan.reach,
                              plan.explosive, plan.leaves, plan.trips),
                             ("bench", "minecraft:overworld", 0, False, (),
                              ()))

    def test_its_poses_show_every_stroke_out_and_home_three_times(self):
        scenario, = row(1).scenarios()
        self.assertEqual([name for _, _, name in scenario.poses()],
                         ["out_0", "home_0", "out_1", "home_1", "out_2",
                          "home_2"])

    def test_its_measures(self):
        self.assertEqual(row(3).measures(), {"harvest": {
            "cut_0": 3, "back_0": 3, "cut_1": 3, "back_1": 3, "cut_2": 3,
            "back_2": 3}})

    def test_its_cases(self):
        one = row(1)
        self.assertEqual(
            [(case, circuit, expect)
             for case, circuit, _, expect in one.cases()],
            [("piston_harvester_1", one.circuit(), "pass"),
             ("piston_harvester_1_twin", one.twin(), "fail")])
        for n in (2, 3, 14):
            made = row(n)
            self.assertEqual([(case, expect) for case, _, _, expect
                              in made.cases()],
                             [(f"piston_harvester_{n}", "pass")])
        self.assertEqual(one.cases()[0][2], one.scenarios())
        self.assertEqual(one.cases()[1][2], one.twin_scenarios())

    def test_the_twin_is_asked_the_harvest_less_its_poses(self):
        rule, = row(1).scenarios()
        twin, = row(1).twin_scenarios()
        self.assertEqual(twin.name, "harvest")
        self.assertEqual(twin.poses(), ())
        self.assertEqual(list(twin.steps),
                         [step for step in rule.steps
                          if not (isinstance(step, Snapshot)
                                  and step.name != "rest")])

    def test_its_cases_compile_through_the_probe(self):
        for n in (1, 14):
            for case_id, made, scenarios, expect in row(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "harvesters", made, scenarios,
                        expect=expect, data_version=proven.DATA_VERSION)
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
                    row(1, casing=casing)

    def test_a_casing_that_cannot_carry_it_is_refused_by_name(self):
        for casing in ("minecraft:oak_stairs", "minecraft:sand",
                       "minecraft:redstone_block"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    row(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"PistonHarvester refuses casing={casing}"),
                    str(caught.exception))

    def test_stone_is_the_casing_unless_said(self):
        self.assertEqual(row(1).casing.name, STONE)
        self.assertEqual(row(1), row(1, casing=STONE))


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = row(2), row(2)
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, row(3))
        self.assertNotEqual(one, row(2, casing=ANDESITE))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.count = 3
        self.assertIs(one.circuit(), one.circuit())
        self.assertIs(one.twin(), one.twin())
        self.assertEqual(repr(one),
                         "<PistonHarvester count=2 casing=minecraft:stone>")
        self.assertEqual(harvester.__all__, ["PistonHarvester"])

    def test_at_and_turned_place_the_circuit(self):
        one = row(2)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))


class WordTests(unittest.TestCase):

    def test_describe_says_how_it_is_worked_and_what_is_by_hand(self):
        words = row(3).describe()
        self.assertIn("A piston harvester of 3 plants of nether wart, "
                      "written ripe", words)
        self.assertIn("pull the lever (harvest)", words)
        self.assertIn("6 to 12 wart reach the chest within 180 ticks of "
                      "the push back", words)
        self.assertIn("replant by laying the machine again over itself",
                      words)
        self.assertIn("break the gutter's glass wall beside a plant, plant "
                      "on the soul sand through the gutter and put the "
                      "glass back", words)
        self.assertNotIn("from the gutter side", words)
        self.assertIn("replants what was cut and keeps what is growing",
                      words)
        self.assertIn("15 - count", words)
        self.assertIn("1 plant of nether wart", row(1).describe())
        self.assertNotIn("1 plants", row(1).describe())

    def test_the_docstring_cites_the_runs_and_names_the_games_classes(self):
        doc = harvester.__doc__
        self.assertIn("harv-full", doc)
        self.assertIn("348,160", doc)
        self.assertIn("``RedstoneWireBlock``", doc)
        self.assertIn("``NetherWartBlock``", doc)
        self.assertIn("WaterHarvestField", doc)


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


def run_verdicts(n) -> dict:
    """Passes of the row of ``n`` plants at each of the eight frames over
    every class and residue, pinned to each turned layout's own digest:
    what the writer's tests patch ``proven.VERDICTS`` with. No number of
    the game's is in it."""
    rule = row(n)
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
            failed=None, rule=f"piston_harvester_{n}", family="harvesters",
            placed=turned.placed_digest(), deterministic=False, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def tilings() -> dict:
    """Counts 1, 2, 3 and 14 of the row's tiling, as each stood in every
    frame: what the tiled write patches ``proven.TILINGS`` with."""
    made = row(1).circuit()
    placed = tuple(
        (facing, mirrored,
         made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
         .placed_tiling_digest()) for facing, mirrored in FRAMES)
    counts = tuple((n, row(n).circuit().layout_digest())
                   for n in PistonHarvester.UNITS)
    return {made.tiling_digest(): Tiling(counts, placed, ((),))}


class WriterTests(MachineSceneCase):
    """``Builder.machine`` and ``verify`` over the row, the writer's words
    pinned as they come out."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, made, frame=None, save=None, **given):
        if save is None:
            _, save = self.scene()
        placed = made.turned(frame or Frame(AT, "south"))
        low, high = placed.box(volume=False)
        self.assertIsNotNone(site_class(low, tuple(
            top - bottom + 1 for bottom, top in zip(low, high))),
            "an interior site")
        b = Builder(save)
        return save, b, placed, b.machine(placed, dig=True, **given)

    def test_one_plant_is_written_static_in_stone_and_in_andesite(self):
        for casing in (STONE, ANDESITE):
            with self.subTest(casing=casing):
                save, b, placed, result = self.write(
                    row(1, casing=casing).circuit(), proof="static")
                self.assertEqual(result.proof.level, "static")
                self.assertEqual((result.written, result.already,
                                  result.grown), (23, 0, 0))
                self.assertEqual(result.unjudged[0],
                                 "the walk to port 'harvest' at "
                                 f"{placed.world_cell((2, 3, 1))}: its "
                                 "rule gives it no stand")
                self.assertIn("strokes: cut0 at rest",
                              result.describe().splitlines())
                self.assertEqual(str(save.get_block(
                    *placed.world_cell((0, 1, 0)))), RIPE)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest,
                                  report.unsupported), ([], [], []))

    def test_two_plants_are_refused_static_as_not_judged(self):
        # What check 12 says of the net as built, from 2 plants.
        with self.assertRaises(Refused) as caught:
            self.write(row(2).circuit(), proof="static")
        faults = caught.exception.faults
        self.assertEqual(len(faults), 2)
        first = (13, 65, 12)
        self.assertEqual(faults[0], (
            "not judged, and the game has not run this layout: net "
            f"harvest: {first}: whether the net reaches the piston at "
            f"{first} is not judged: another piston of the machine's, at "
            "(13, 65, 13), may travel as the circuit settles, and the "
            "signal model, which follows no stroke, reads a cell a block "
            "is carried into as it was laid wherever another cell reads it "
            "-- dust beside a block of redstone carried up to it, say"))
        self.assertTrue(str(caught.exception).startswith(
            "machine 'piston harvester' would not be wired as its rule "
            "says -- 2 faults, first: not judged"), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith("Nothing was written"))

    def test_the_twin_of_one_is_written_static_since_no_check_refuses_it(
            self):
        # Its first piston is reached and goes out, away from the row: the
        # static checks read a net and a stroke, never that plant 0 is
        # left standing, so only the game fails the twin.
        _, _, _, result = self.write(row(1).twin(), proof="static")
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.written, 23)

    def test_the_default_proof_refuses_it_with_no_verdict(self):
        with self.assertRaises(Refused) as caught:
            self.write(row(1).circuit())
        words = str(caught.exception)
        self.assertTrue(words.startswith(
            "machine 'piston harvester' has not been run in the game as it "
            "would stand here -- static, 26.4.1: nothing here has run this "
            f"layout in the game (layout {LAYOUT_DIGESTS[1]}...). Run it "
            "with tools/probe_machines.py, or pass proof='static'"), words)
        self.assertTrue(words.endswith("Nothing was written"), words)

    def test_written_at_run_in_all_eight_frames_under_passes_made_here(self):
        self.verdicts.update(run_verdicts(2))
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                save, b, placed, result = self.write(row(2).circuit(), frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest), ([], []))

    def test_four_plants_are_written_at_tiled(self):
        for n in PistonHarvester.UNITS:
            self.verdicts.update(run_verdicts(n))
        self.tilings.update(tilings())
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            with self.subTest(frame=frame):
                _, _, _, result = self.write(row(4).circuit(), frame)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))

    def test_verify_holds_a_row_cut_and_a_row_half_grown(self):
        self.verdicts.update(run_verdicts(3))
        save, b, placed, _ = self.write(row(3).circuit())
        cells = [placed.world_cell((0, 1, k)) for k in range(3)]
        # Cut: every cell empty, the row after a harvest.
        for cell in cells:
            b.set(*cell, AIR)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"cut: {cell} is empty, where its rule plants {WART}"
            for cell in cells])
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {f"cut{k}": ("rest", None) for k in range(3)})
        self.assertEqual(placed.verify(save, motion=True), [])
        # Half grown: one cut, one young, one ripe.
        b.set(*cells[1], f"{WART}[age=1]")
        b.set(*cells[2], RIPE)
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"cut: {cells[0]} is empty, where its rule plants {WART}",
            f"grown: {cells[1]} holds {WART}[age=1], which its rule lets "
            f"grow there"])
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {f"cut{k}": ("rest", None) for k in range(3)})
        self.assertEqual(placed.verify(save, motion=True), [])

    def test_laid_again_it_replants_what_was_cut_and_keeps_what_grows(self):
        self.verdicts.update(run_verdicts(3))
        save, b, placed, _ = self.write(row(3).circuit())
        cells = [placed.world_cell((0, 1, k)) for k in range(3)]
        b.set(*cells[0], AIR)
        b.set(*cells[1], f"{WART}[age=1]")
        _, b2, _, result = self.write(row(3).circuit(), save=save)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertEqual((result.written, result.already, result.grown),
                         (1, 44, 0))
        self.assertEqual([str(save.get_block(*cell)) for cell in cells],
                         [RIPE, f"{WART}[age=1]", RIPE])
        report = b2.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.harvester as m; "
             "print(m.PistonHarvester.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "PistonHarvester"), done.stderr)


if __name__ == "__main__":
    unittest.main()
