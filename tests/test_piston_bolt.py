"""PistonBolt: the catalog's "piston bolts", rail-less -- a chest minecart
pushed down a diagonal staircase of plain pistons, one pusher a game tick
(``craft/build/machines/bolts.py``).

* ``LayoutTests`` hold the rule's cells: the pushers, the lever, the two
  observers, the hopper and the cart, pinned by the layout digests the
  development run of 2026-12-10 ran; its port, net, strokes and volume;
  its twin differing in one pusher's facing alone.
* ``TilingTests`` hold its tiles: one tiling digest at every length, each
  tile the first moved ``(2, 0, 2)``.
* ``SignalTests`` hold the layout to the static signal model: at rest no
  fault; the lever thrown, the first east pusher and every south pusher
  out and the rest left to the observers' pulses; and, the observers
  forced powered with the lever back, the first east pusher left in --
  the clock a block of casing beside it once made.
* ``MotionTests`` hold check 13 over it.
* ``ArithmeticTests`` and ``ScenarioTests`` hold the ticks the game
  measured and the scenario it is asked, step for step.
* ``RefusalTests``, ``ValueTests`` and ``WordTests`` hold what it refuses,
  that it is a value, and what it says.
* ``WriterTests`` hold ``Builder.machine`` over it, the shipped tables
  patched with tables made here: refused by the default proof as
  ``static``; written at ``run`` at length 8 in all eight frames and at
  ``tiled`` at length 20.
* ``ImportTests``: the module imports alone.

Nothing here reads a shipped verdict, so a run of the game that vendors
the ``bolts`` family moves nothing here.
"""

from __future__ import annotations

import copy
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
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import bolts, proven  # noqa: E402
from heaton_voxel.craft.build.machines.bolts import PistonBolt  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Holds,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.build.machines.stock import CARGO  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_COMPOUND,
    TAG_DOUBLE,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagInt,
    TagList,
    TagString,
)
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
GLASS = "minecraft:glass"


def made(length: int) -> PistonBolt:
    return PistonBolt(length, casing=STONE)


#: The layout digests the development run of 2026-12-10
#: (``later/group7/bolt/quick.run3.log``) ran, every rule case passing in
#: all eight frames and the twin failing in every copy.
LAYOUT_DIGESTS = {
    8: "fed7fd3e345add0f1645c95580ba0b55934373d14fff28151e6ebc1a6cad2061",
    12: "179906a14034e5f6e883f456f2e786c0af48f16de682ad83a2aeb9835bcfe42f",
    16: "2a31de5786195bd12464e19fe2f215cad07781569960d639f8a78bc3d187e296",
}
TILING_DIGEST = ("512763379a921627f30dee9a233c646577a9d35417e5e1058add67f6"
                 "5a3b456e")

#: What that run measured, in every copy of all eight frames, ticks from
#: the pull: the arrival is the hopper holding the cart's item.
MEASURED = {
    8: {"x0": 1, "z0": 2, "x1": 3, "z1": 4, "x2": 5, "z2": 6, "x3": 7,
        "z3": 8, "arrived": 9},
    12: {"x0": 1, "z0": 2, "x1": 3, "z1": 4, "x2": 5, "z2": 6, "x3": 7,
         "z3": 8, "x4": 9, "z4": 10, "x5": 11, "z5": 12, "arrived": 13},
    16: {"x0": 1, "z0": 2, "x1": 3, "z1": 4, "x2": 5, "z2": 6, "x3": 7,
         "z3": 8, "x4": 9, "z4": 10, "x5": 11, "z5": 12, "x6": 13,
         "z6": 14, "x7": 15, "z7": 16, "arrived": 17},
}


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def name_of(state) -> str:
    return state.name


def facing_of(circuit, cell) -> str:
    return circuit.blocks[cell].properties["facing"]


class LayoutTests(unittest.TestCase):

    def test_the_pushers_alternate_east_and_south_down_the_diagonal(self):
        for length in (8, 12, 16, 20):
            bolt = made(length)
            circuit = bolt.circuit()
            with self.subTest(length=length):
                self.assertEqual(bolt.steps, length // 2)
                pistons = {cell for cell, state in circuit.blocks.items()
                           if state.name == "minecraft:piston"}
                self.assertEqual(pistons, {
                    cell for k in range(bolt.steps)
                    for cell in ((k - 1, 0, k), (k + 1, 0, k - 1))})
                for k in range(bolt.steps):
                    self.assertEqual(
                        facing_of(circuit, bolt.east(k)), "east")
                    self.assertEqual(
                        facing_of(circuit, bolt.south(k)), "south")
                    self.assertEqual(
                        circuit.blocks[bolt.east(k)].properties["extended"],
                        "false")

    def test_the_lever_the_observers_the_hopper_and_the_cart(self):
        bolt = made(8)
        circuit = bolt.circuit()
        blocks = circuit.blocks
        self.assertEqual(name_of(blocks[bolt.LEVER]), "minecraft:lever")
        self.assertEqual(blocks[bolt.LEVER].properties["face"], "floor")
        self.assertEqual(blocks[bolt.OBSERVER].properties["facing"], "east")
        self.assertEqual(blocks[bolt.LOOKOUT].properties["facing"], "down")
        for cell in (bolt.CHAIN, bolt.OVER, (0, 2, 0), bolt.STAND):
            self.assertEqual(name_of(blocks[cell]), STONE, cell)
        self.assertEqual(name_of(blocks[(0, 2, 1)]),
                         "minecraft:redstone_wire")
        self.assertEqual(bolt.hopper, (4, -1, 4))
        self.assertEqual(name_of(blocks[bolt.hopper]), "minecraft:hopper")
        self.assertEqual(blocks[bolt.hopper].properties["facing"], "down")
        cart, = circuit.occupants.items()
        self.assertEqual(cart[0], bolt.CART)
        self.assertEqual(cart[1].kind, "minecraft:chest_minecart")
        self.assertEqual([(slot, stack.item, stack.count)
                          for slot, stack in cart[1].items], [(0, CARGO, 1)])
        # The track: the cart's cell and every cell an arm pushes it into,
        # empty, on casing but the last, over the hopper.
        track = {(k + dk, 0, k) for k in range(4) for dk in (0, 1)}
        track.add((4, 0, 4))
        for cell in track:
            self.assertNotIn(cell, blocks, cell)
            below = (cell[0], -1, cell[2])
            self.assertEqual(name_of(blocks[below]),
                             "minecraft:hopper" if cell == (4, 0, 4)
                             else STONE, below)

    def test_nothing_that_carries_a_signal_stands_beside_the_first_pusher(
            self):
        # The fourth round's block of casing at (-1, 0, 1), the second east
        # pusher's back, stood here, and the first observer's pulse put the
        # first pusher out again whenever the lever was pushed back.
        circuit = made(8).circuit()
        x0 = made(8).east(0)
        beside = {(x0[0] + dx, x0[1] + dy, x0[2] + dz)
                  for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0),
                                     (0, -1, 0), (0, 0, 1), (0, 0, -1))}
        self.assertEqual({cell: str(circuit.blocks.get(cell))
                          for cell in sorted(beside)}, {
            (-2, 0, 0): str(circuit.blocks[(-2, 0, 0)]),
            (-1, -1, 0): STONE,
            (-1, 0, -1): str(circuit.blocks[(-1, 0, -1)]),
            (-1, 0, 1): "None",
            (-1, 1, 0): "None",
            (0, 0, 0): "None"})
        self.assertEqual(name_of(circuit.blocks[(-2, 0, 0)]),
                         "minecraft:observer")
        self.assertEqual(name_of(circuit.blocks[(-1, 0, -1)]),
                         "minecraft:redstone_wire")

    def test_the_layout_digests_the_game_ran(self):
        for length, digest in LAYOUT_DIGESTS.items():
            with self.subTest(length=length):
                self.assertEqual(made(length).circuit().layout_digest(),
                                 digest)

    def test_its_port_net_strokes_and_volume(self):
        bolt = made(8)
        circuit = bolt.circuit()
        port, = circuit.ports.values()
        self.assertEqual((port.name, port.cell, port.face, port.stand),
                         ("go", bolt.LEVER, "west", bolt.STAND))
        net, = circuit.nets
        self.assertEqual((net.name, net.sources), ("go", (bolt.LEVER,)))
        self.assertEqual(set(net.sinks),
                         {bolt.east(k) for k in range(4)}
                         | {bolt.south(k) for k in range(4)})
        self.assertEqual([(stroke.name, stroke.piston, stroke.moves)
                          for stroke in circuit.strokes],
                         [(f"z{k}", bolt.south(k), ()) for k in range(4)])
        self.assertNotIn(bolt.CART, circuit.volume)
        self.assertEqual(circuit.volume[(4, 0, 4)], "clear")
        sweep = {cell for cell, kind in circuit.volume.items()
                 if kind == "sweep"}
        self.assertEqual(sweep, {(k + 1, 0, k) for k in range(4)}
                         | {(k, 0, k) for k in range(1, 4)})

    def test_every_casing_cell_plays_the_line(self):
        circuit = made(12).circuit()
        self.assertEqual(set(circuit.roles.values()), {"line"})
        self.assertEqual({circuit.blocks[cell].name
                          for cell in circuit.roles}, {STONE})

    def test_its_twin_differs_in_one_pushers_facing_alone(self):
        bolt = made(8)
        rule, twin = bolt.circuit(), bolt.twin()
        differ = {cell for cell in set(rule.blocks) | set(twin.blocks)
                  if rule.blocks.get(cell) != twin.blocks.get(cell)}
        self.assertEqual(differ, {bolt.east(1)})
        self.assertEqual(facing_of(twin, bolt.east(1)), "west")
        self.assertEqual(twin.volume[(-1, 0, 1)], "sweep")
        self.assertIsNone(twin.tiles)
        self.assertNotEqual(twin.layout_digest(), rule.layout_digest())

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [made(8).turned(frame) for frame in frames()]
        self.assertEqual({each.layout_digest() for each in placed},
                         {LAYOUT_DIGESTS[8]})
        self.assertEqual(len({each.placed_digest() for each in placed}), 8)


class TilingTests(unittest.TestCase):

    def test_one_tiling_digest_at_every_length(self):
        self.assertEqual({made(length).circuit().tiling_digest()
                          for length in (8, 12, 16, 20, 24)},
                         {TILING_DIGEST})

    def test_the_tiles_count_the_length(self):
        for length in (8, 12, 16, 20):
            tiles = made(length).circuit().tiles
            with self.subTest(length=length):
                self.assertEqual((tiles.count, tiles.step),
                                 (length // 4 - 1, (2, 0, 2)))
                self.assertEqual(made(length).tiles, tiles.count)

    def test_each_tile_is_the_first_moved_two_and_two(self):
        circuit = made(16).circuit()
        unit = circuit.tiles.unit
        def kept(state):
            # A dust's sides are what joins it, which the head beside the
            # first tile moves; its name is the tile's.
            if state is None or state.name == "minecraft:redstone_wire":
                return None if state is None else state.name
            return state

        for j in range(1, 3):
            for x, y, z in unit:
                cell = (x + 2 * j, y, z + 2 * j)
                self.assertEqual(kept(circuit.blocks.get(cell)),
                                 kept(circuit.blocks.get((x, y, z))), cell)

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(
            PistonBolt(12, casing="minecraft:andesite").circuit()
            .tiling_digest(), TILING_DIGEST)


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    @staticmethod
    def settled(bolt, *, lever, observers) -> dict:
        circuit = bolt.circuit()
        cells = dict(circuit.blocks)
        forced = {}
        if lever:
            forced[bolt.LEVER] = redstone.worked(cells[bolt.LEVER])
        if observers:
            for cell in (bolt.OBSERVER, bolt.LOOKOUT):
                state = cells[cell]
                forced[cell] = BlockState(
                    state.name, {**state.properties, "powered": "true"})
        return redstone.settle(PlanView.of(cells), list(cells),
                               forced=forced).states

    @staticmethod
    def extended(state) -> object:
        properties = getattr(state, "properties", None)
        return None if properties is None else properties["extended"]

    def test_at_rest_no_fault_in_any_frame(self):
        for length in (8, 16):
            for made_ in (made(length).circuit(), made(length).twin()):
                for frame in frames()[::3]:
                    with self.subTest(circuit=made_.name, length=length,
                                      frame=frame):
                        placed = made_.turned(frame)
                        cells = dict(placed.world_cells())
                        report = redstone.rest_state(PlanView.of(cells),
                                                     list(cells))
                        self.assertEqual(
                            (report.faults, report.jammed,
                             report.unjudged), ((), (), ()))

    def test_the_lever_puts_out_the_first_and_every_south_pusher(self):
        bolt = made(8)
        states = self.settled(bolt, lever=True, observers=False)
        self.assertEqual(self.extended(states[bolt.east(0)]), "true")
        for k in range(4):
            self.assertEqual(self.extended(states[bolt.south(k)]), "true")
        for k in range(1, 4):
            state = states[bolt.east(k)]
            self.assertIsInstance(state, redstone.Unknown, k)
            self.assertIn("the observer at", str(state))

    def test_the_observers_put_out_the_other_east_pushers(self):
        bolt = made(16)
        states = self.settled(bolt, lever=True, observers=True)
        for k in range(bolt.steps):
            self.assertEqual(self.extended(states[bolt.east(k)]), "true")
            self.assertEqual(self.extended(states[bolt.south(k)]), "true")

    def test_with_the_lever_back_the_observers_leave_the_first_pusher_in(
            self):
        bolt = made(8)
        states = self.settled(bolt, lever=False, observers=True)
        self.assertEqual(self.extended(states[bolt.east(0)]), "false")
        for k in range(1, 4):
            self.assertEqual(self.extended(states[bolt.east(k)]), "true")
        for k in range(4):
            self.assertEqual(self.extended(states[bolt.south(k)]), "false")


class MotionTests(unittest.TestCase):

    def test_check_13_holds_its_strokes_and_names_the_east_pushers(self):
        for length in (8, 16):
            bolt = made(length)
            found = motion_check(bolt.circuit().at(0, 63, 0))
            with self.subTest(length=length):
                self.assertEqual(found.faults, ())
                self.assertEqual(len(found.unjudged), bolt.steps)
                for k in range(bolt.steps):
                    x, _, z = bolt.east(k)
                    self.assertIn(
                        f"the piston at {(x, 64, z)} declares no stroke",
                        "\n".join(found.unjudged))


class ArithmeticTests(unittest.TestCase):

    def test_it_is_what_the_game_measured(self):
        for length, measured in MEASURED.items():
            with self.subTest(length=length):
                self.assertEqual(dict(made(length).arithmetic()), measured)
                self.assertEqual(made(length).measures(),
                                 {"bolt": measured})

    def test_it_beats_a_powered_rails_diagonal(self):
        # The design's bar: under 1.25 ticks a block, a powered-rail
        # diagonal's 0.8 block a tick.
        for length in (8, 12, 16, 40):
            arrived = made(length).arithmetic()["arrived"]
            self.assertLess(arrived, 1.25 * length, length)


class ScenarioTests(unittest.TestCase):

    def test_bolt_step_for_step(self):
        bolt = made(8)
        scenario, = bolt.scenarios()
        self.assertEqual(scenario.name, "bolt")
        steps = scenario.steps
        self.assertEqual(steps[:5], (
            Snapshot("rest"), Wake(), Unchanged("rest"),
            Holds(bolt.hopper, CARGO, 0), Use(bolt.LEVER)))
        expects = steps[5:13]
        for k in range(4):
            self.assertEqual(expects[2 * k], Expect(
                bolt.east(k), {"extended": "true"}, within=2 * k + 1,
                name=f"x{k}"))
            self.assertEqual(expects[2 * k + 1], Expect(
                bolt.south(k), {"extended": "true"}, within=2 * k + 2,
                name=f"z{k}"))
        self.assertEqual(steps[13:], (
            Holds(bolt.hopper, CARGO, 1, within=9, name="arrived"),
            Still(timeout=48), Snapshot("out"), Use(bolt.LEVER),
            Still(timeout=48), Snapshot("home"),
            Unchanged("rest", name="restored")))

    def test_cases(self):
        self.assertEqual(
            [(case, circuit.name, expect)
             for length in PistonBolt.LENGTHS
             for case, circuit, _, expect in made(length).cases()],
            [("piston_bolt_8", "piston bolt", "pass"),
             ("piston_bolt_8_twin",
              "piston bolt, second east pusher turned away", "fail"),
             ("piston_bolt_12", "piston bolt", "pass"),
             ("piston_bolt_16", "piston bolt", "pass")])
        for case in made(8).cases():
            self.assertEqual(case[2], made(8).scenarios())


class RefusalTests(unittest.TestCase):

    def test_a_length_that_is_no_whole_number(self):
        for length in (True, 8.0, "8", None):
            with self.subTest(length=length):
                with self.assertRaises(TypeError):
                    PistonBolt(length, casing=STONE)

    def test_a_length_under_8_or_no_multiple_of_4(self):
        for length in (0, 4, 6, 10, 18):
            with self.subTest(length=length):
                with self.assertRaises(NBTError) as caught:
                    PistonBolt(length, casing=STONE)
                self.assertEqual(
                    str(caught.exception),
                    f"PistonBolt's length is 8 or more and a multiple of 4 "
                    f"-- a head and a tail of four pushers between them, "
                    f"and tiles of four -- not {length}")

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    PistonBolt(8, casing=casing)

    def test_a_casing_that_carries_no_signal(self):
        with self.assertRaises(NBTError) as caught:
            PistonBolt(8, casing=GLASS)
        self.assertEqual(
            str(caught.exception),
            "PistonBolt refuses casing=minecraft:glass: it carries no "
            "signal, and the first observer's pulse must pass through the "
            "block behind it, and the second observer's through the blocks "
            "over it and over the second east pusher")

    def test_a_casing_that_cannot_play_the_line(self):
        with self.assertRaises(NBTError):
            PistonBolt(8, casing="minecraft:oak_stairs")


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = made(8), made(8)
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, made(12))
        self.assertNotEqual(one, PistonBolt(8, casing="minecraft:andesite"))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.length = 12
        self.assertIs(one.circuit(), one.circuit())
        self.assertIs(one.twin(), one.twin())
        self.assertEqual((one.length, one.casing.name), (8, STONE))
        self.assertEqual(repr(one),
                         "<PistonBolt length=8 casing=minecraft:stone>")
        self.assertEqual(bolts.__all__, ["PistonBolt"])


class WordTests(unittest.TestCase):

    def test_it_says_what_it_does_not_judge(self):
        words = made(8).describe()
        self.assertIn("the hopper under the last cell takes the item 9 "
                      "ticks after it", words)
        self.assertIn("the writer's net check judges no pusher", words)
        self.assertIn("every pusher is not judged without the game's "
                      "verdict, and proof='static' does not write it", words)
        self.assertIn("A rider is not judged", words)

    def test_it_says_how_to_send_it_again(self):
        """A minecart is set down only on a rail (``MinecartItem.useOn``,
        javap 26.4, tests ``BlockTags.RAILS``), and the start cell has
        none, so the words send it again by laying it over itself, which
        ``WriterTests.test_laid_again_over_itself_it_sends_a_fresh_cart``
        holds the writer to."""
        words = made(8).describe()
        self.assertIn("A minecart is set down only on a rail, and the start "
                      "cell has none", words)
        self.assertIn("break the spent cart and lay the machine again over "
                      "itself", words)
        self.assertNotIn("set a cart on the start cell", words)

    def test_a_frame_names_the_sides_the_cart_is_pushed(self):
        self.assertIn("pushed east and south in turn",
                      made(8).describe(Frame((0, 0, 0), "south")))
        self.assertIn("pushed north and east in turn",
                      made(8).describe(Frame((0, 0, 0), "east")))
        self.assertNotIn("Placed by this frame", made(8).describe())


class Tiling(NamedTuple):
    """The shape of ``proven.Tiling``, for a table made here."""
    counts: tuple
    placed: tuple
    fillings: tuple


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the bolt, the shipped tables patched with
    tables made here."""

    #: The floor block under the cart, on the scene's top course, at an
    #: interior site in every frame at length 8.
    AT = (8, FLOOR, 8)

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def table(self, *made_bolts) -> None:
        for each in made_bolts:
            circuit = each.circuit()
            scenario, = each.scenarios()
            found = []
            for facing, mirrored in FRAMES:
                turned = circuit.turned(Frame((0, 0, 0), facing,
                                              mirrored=mirrored))
                found.append(proven.Verdict(
                    facing=facing, mirrored=mirrored, outcome="pass",
                    classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
                    positional=True, scenarios=("bolt",),
                    scenario_digests=(scenario.digest(),), failed=None,
                    rule=each.cases()[0][0], family="bolts",
                    placed=turned.placed_digest(), deterministic=True,
                    launches=2, repeats=5, game=proven.GAME_VERSION,
                    data_version=proven.DATA_VERSION))
            self.verdicts[circuit.layout_digest()] = tuple(found)

    def tile(self, length: int) -> None:
        ran = [made(each) for each in PistonBolt.LENGTHS]
        self.table(*ran)
        circuit = made(length).circuit()
        tiling_type = getattr(proven, "Tiling", Tiling)
        self.tilings[circuit.tiling_digest()] = tiling_type(
            counts=tuple((each.tiles, each.circuit().layout_digest())
                         for each in ran),
            placed=tuple(
                (facing, mirrored, circuit.turned(Frame(
                    (0, 0, 0), facing,
                    mirrored=mirrored)).placed_tiling_digest())
                for facing, mirrored in FRAMES),
            fillings=((),))

    def write(self, bolt, frame, **given):
        _, save = self.scene()
        placed = bolt.turned(frame)
        low, high = placed.box(volume=False)
        self.assertIsNotNone(site_class(low, tuple(
            top - bottom + 1 for bottom, top in zip(low, high))),
            "an interior site")
        b = Builder(save)
        result = b.machine(placed, doorstep=placed.world_cell(
            bolt.DOORSTEP), dig=True, **given)
        return save, b, placed, result

    def test_the_default_proof_refuses_it_as_static(self):
        directory, save = self.scene()
        placed = made(8).at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=placed.world_cell(
                PistonBolt.DOORSTEP), dig=True)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        self.assertEqual(caught.exception.faults, [
            f"static, {proven.GAME_VERSION}: nothing here has run this "
            f"layout in the game (layout {LAYOUT_DIGESTS[8][:12]}...)"])

    def test_proof_static_refuses_it_naming_every_pusher(self):
        """The writer's net check judges no pusher, so ``proof="static"``
        refuses it with nothing written, a ``not judged`` fault for each of
        the eight sinks of net ``go``."""
        directory, save = self.scene()
        placed = made(8).at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=placed.world_cell(
                PistonBolt.DOORSTEP), dig=True, proof="static")
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        faults = [fault for fault in caught.exception.faults
                  if fault.startswith("not judged, and the game has not "
                                      "run this layout: net go: ")]
        sinks = sorted(placed.world_cell(cell) for cell
                       in made(8).circuit().nets[0].sinks)
        self.assertEqual(len(sinks), 8)
        for sink in sinks:
            self.assertTrue(any(f"net go: {sink}:" in fault
                                for fault in faults), sink)

    def test_laid_again_over_itself_it_sends_a_fresh_cart(self):
        """After a trip, the spent cart standing over the hopper and the
        item in the hopper: laid again with the cart still there it is
        refused, naming the cart; with the cart broken it is written at
        ``run``, a fresh cart on the start cell, nothing else written and
        the hopper kept as it stands."""
        bolt = made(8)
        self.table(bolt)
        save, _, placed, _ = self.write(bolt, Frame(self.AT, "south"))
        start = placed.world_cell(PistonBolt.CART)
        last = placed.world_cell((bolt.steps, 0, bolt.steps))
        hopper = placed.world_cell(bolt.hopper)
        chunk = save.dimension().entity_chunk(start[0] >> 4, start[2] >> 4)
        cart, = chunk.data["Entities"]
        cart["Pos"] = TagList([TagDouble(last[0] + 0.5),
                               TagDouble(float(last[1])),
                               TagDouble(last[2] + 0.5)],
                              element_type=TAG_DOUBLE)
        cart["Items"] = TagList(element_type=TAG_COMPOUND)
        tiles = save.dimension().chunk(hopper[0] >> 4,
                                       hopper[2] >> 4).data["block_entities"]
        tile = next(entry for entry in tiles
                    if (int(entry["x"]), int(entry["y"]), int(entry["z"]))
                    == hopper)
        tile["Items"] = TagList([TagCompound({
            "Slot": TagByte(0), "count": TagInt(1),
            "id": TagString(CARGO)})], element_type=TAG_COMPOUND)
        doorstep = placed.world_cell(PistonBolt.DOORSTEP)
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(placed, doorstep=doorstep, dig=True)
        self.assertTrue(any("minecart stands at" in fault
                            for fault in caught.exception.faults),
                        caught.exception.faults)
        chunk.data["Entities"] = TagList(element_type=TAG_COMPOUND)
        result = Builder(save).machine(placed, doorstep=doorstep, dig=True)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertEqual((result.written, result.entities,
                          result.entities_already, result.kept), (0, 1, 0, 1))
        cart, = chunk.data["Entities"]
        self.assertEqual(tuple(int(axis // 1) for axis in cart["Pos"]),
                         start)

    def test_at_length_8_it_is_written_at_run_in_all_eight_frames(self):
        bolt = made(8)
        self.table(bolt)
        for facing, mirrored in FRAMES:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                save, b, placed, result = self.write(bolt, frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines,
                                  finished.machines_not_at_rest), ([], []))

    def test_at_length_20_it_is_written_tiled(self):
        self.tile(20)
        for facing, mirrored in (("south", False), ("east", True)):
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, _, _, result = self.write(made(20), frame)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.bolts as m; "
             "print(m.PistonBolt.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "PistonBolt"), done.stderr)


if __name__ == "__main__":
    unittest.main()
