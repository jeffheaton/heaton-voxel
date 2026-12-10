"""Tests for craft.build.machines.ram: ``Ram``, the later track's four words
of four bits, and its twin.

What the rule must show is written out literally here -- the generator's
layout digests, the counts and box, the ports and stands, the scenario as
the development runs ran it -- never read back from the code under test.

* ``LayoutTests`` hold the circuit less the stands its ports add to the
  generator's layout digest (the group's design, appendix A), and the twin
  likewise; its parts, counts and box; that no latch faces a block dust
  stands on, the back-feed that wrote a data line into every word of its
  column; its ports, stands, doorstep and net; and the twin's two parts.
* ``SignalTests`` hold it to the static signal model: at rest no fault and
  only the button not judged, the twin too; a RAM loaded with 0101, 1010,
  0011 and 1100 settled at each address showing that address's word, with
  nothing ``Unknown`` and every latch still locked; and the arithmetic the
  module walks over the layout, ``SETTLE`` 24 and ``WRITE`` 40.
* ``ScenarioTests`` hold ``store`` to appendix B step for step, and the
  cases compiling through the probe.
* ``ProofTests`` hold ``proof_of`` over a table made here: at a seamed
  residue no verdict ran at it is static and names the shift, and moved by
  it, run; and the share of sites that are seamed.
* ``WriterTests`` write it into a stone scene: refused at
  ``proof="static"`` with nothing written, and written at ``run`` under a
  table made here, walked from its doorstep to every stand and back.
* ``ValueTests`` hold its size and casing refusals, ``_loaded``'s, and its
  value semantics.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from collections import Counter
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven, ram  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.layout import (  # noqa: E402
    layout_digest)
from heaton_voxel.craft.build.machines.proof import proof_of  # noqa: E402
from heaton_voxel.craft.build.machines.ram import Ram  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect, Press, Scenario, Snapshot, Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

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
DATA_VERSION = 5023

#: The generator's layout digests (the group's design, appendix A): the
#: RAM and its twin, without the ports' stands.
GENERATOR = ("b4cfe6b28789f8bcc631050e129730c67d5f9f68f1cdb21e3345496ca"
             "4a4e736")
GENERATOR_TWIN = ("73849f947d345356e206f98ebf0c8ba1fee25937a87ffc4409c2215ab"
                  "80e3b2a")

#: The ports, each its lever's or the button's cell and its stand.
PORTS = {"a0": ((-9, 0, 22), (-9, -1, 23)),
         "a1": ((-7, 0, 23), (-7, -1, 24)),
         "d3": ((0, 0, 24), (0, -1, 25)),
         "d2": ((6, 0, 24), (6, -1, 25)),
         "d1": ((12, 0, 24), (12, -1, 25)),
         "d0": ((18, 0, 24), (18, -1, 25)),
         "write": ((-3, 1, 23), (-3, -1, 24))}

#: The lamps, q3 over the high bit.
LAMPS = {"q3": (4, 2, 25), "q2": (10, 2, 25), "q1": (16, 2, 25),
         "q0": (22, 2, 25)}

#: Which slot, from the back, holds each address's word.
SLOT_OF = {0: 3, 1: 2, 2: 0, 3: 1}

#: The words a loaded RAM holds, at addresses 0 to 3.
LOADED = (0b0101, 0b1010, 0b0011, 0b1100)

#: The twin's two cells: slot 3's latch and lock repeater of bit column 1.
TWIN_LATCH = (8, 0, 18)
TWIN_LOCK = (8, 0, 19)

FRAMES = sc.FRAMES

#: A seamed site: its position hash is 100, under every frame's footprint.
SEAM = (100 - 31 * 64, 64, 0)

#: Where the RAM stands in the scene: its local (0, -1, 0) on this floor
#: block, its box inside the scene's chunks with room round it.
AT = (12, FLOOR, 4)


def bits(value: int) -> str:
    return format(value, "04b")


def shown(states) -> str:
    """The four lamps as a word, q3 first."""
    return "".join("1" if states[LAMPS[q]].properties["lit"] == "true"
                   else "0" for q in ("q3", "q2", "q1", "q0"))


def cells_size(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def appendix_b() -> Scenario:
    """Scenario ``store`` as appendix B ran it, written out again here with
    its own cells."""
    a1, a0, write = (-7, 0, 23), (-9, 0, 22), (-3, 1, 23)

    def data_cell(b):
        return (6 * b, 0, 24)

    def lamp_cell(b):
        return (6 * b + 4, 2, 25)

    settle, wait = 24, 40
    patterns = (0b0101, 0b1010, 0b0011, 0b1100)
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    state = {"addr": 0, "data": 0}
    held = [0, 0, 0, 0]

    def lamps(value):
        return [Expect(lamp_cell(b),
                       {"lit": "true" if value >> (3 - b) & 1 else "false"})
                for b in range(4)]

    def address(a):
        out = []
        for bit, cell in ((2, a1), (1, a0)):
            if (state["addr"] ^ a) & bit:
                out += [Use(cell), Wait(settle)]
        state["addr"] = a
        return out

    def data(v):
        out = [Use(data_cell(b)) for b in range(4)
               if (state["data"] ^ v) >> (3 - b) & 1]
        state["data"] = v
        return out + [Wait(settle)] if out else out

    def put(a, v):
        out = address(a) + data(v) + lamps(held[a])
        out += [Press(write), Wait(wait)] + lamps(v)
        held[a] = v
        return out

    for a in range(4):
        steps += put(a, patterns[a])
    steps += data(0b1001)
    for a in (3, 1, 0, 2):
        steps += address(a) + lamps(held[a])
    for a in range(4):
        steps += put(a, patterns[a] ^ 0b1111)
    for a in (2, 0, 1, 3):
        steps += address(a) + lamps(held[a])
    for a in (3, 2, 1, 0):
        steps += put(a, 0)
    steps += address(0) + data(0) + [Wait(settle),
                                     Unchanged("rest", name="restored")]
    return Scenario("store", tuple(steps))


def made_table(circuit, seams=frozenset()) -> dict:
    """A pass of ``store`` for ``circuit`` at each of the eight frames,
    over every class and ``seams``, each pinned to its turned layout's own
    digest, as a run of the game would pin it -- made here, never read."""
    store, = Ram(casing=STONE).scenarios()
    found = []
    for facing, mirrored in FRAMES:
        turned = circuit.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(seams),
            positional=True, scenarios=("store",),
            scenario_digests=(store.digest(),), failed=None, rule="ram",
            family="rams", placed=turned.placed_digest(), deterministic=True,
            launches=2, repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {circuit.layout_digest(): tuple(found)}


class LayoutTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.made = Ram(casing=STONE)
        cls.blocks = dict(cls.made.circuit().blocks)
        cls.stands = {stand for _, stand in PORTS.values()}

    def test_less_its_stands_it_is_the_generators_layout(self):
        """The circuit less the stands its ports add is appendix A's
        layout, and so is the twin less its stands; the stands are the
        additions, seven blocks of the casing."""
        for made, want in ((self.made.circuit(), GENERATOR),
                           (self.made.twin(), GENERATOR_TWIN)):
            blocks = dict(made.blocks)
            with self.subTest(circuit=made.name):
                self.assertTrue(self.stands <= set(blocks))
                less = {cell: state for cell, state in blocks.items()
                        if cell not in self.stands}
                self.assertEqual(layout_digest(less), want)
                self.assertNotEqual(made.layout_digest(), want)
        for cell in self.stands:
            self.assertEqual(self.blocks[cell], BlockState(STONE))

    def test_its_counts_and_box(self):
        names = Counter(state.name for state in self.blocks.values())
        torches = (names["minecraft:redstone_torch"]
                   + names["minecraft:redstone_wall_torch"])
        self.assertEqual(names["minecraft:repeater"], 61)
        self.assertEqual(torches, 24)
        self.assertEqual(names["minecraft:redstone_wall_torch"], 3)
        self.assertEqual(names["minecraft:redstone_wire"], 524)
        self.assertEqual(names["minecraft:lever"], 6)
        self.assertEqual(names["minecraft:stone_button"], 1)
        self.assertEqual(names["minecraft:redstone_lamp"], 4)
        self.assertEqual(names[STONE], 705)
        self.assertEqual(len(self.blocks), 1325)
        placed = self.made.at(0, 0, 0)
        self.assertEqual(cells_size(placed), (32, 5, 28))
        axes = list(zip(*self.blocks))
        self.assertEqual([(min(axis), max(axis)) for axis in axes],
                         [(-9, 22), (-1, 3), (-2, 25)])

    def test_every_casing_cell_is_marked_line(self):
        circuit = self.made.circuit()
        roles = circuit.roles
        stone = {cell for cell, state in self.blocks.items()
                 if state.name == STONE}
        self.assertEqual(set(roles), stone)
        self.assertEqual(set(roles.values()), {"line"})

    def test_no_latch_faces_a_block_that_dust_stands_on(self):
        """Each of the sixteen latches, written locked, faces one dust of
        its own that points into the block its torch stands on: never a
        block under dust, which the latch would power strongly and the dust
        on it take, writing the latch into every word of its column."""
        latches = [cell for cell, state in self.blocks.items()
                   if state.name == "minecraft:repeater"
                   and state.properties["locked"] == "true"]
        self.assertEqual(len(latches), 16)
        step = {"north": (0, 0, -1), "south": (0, 0, 1),
                "east": (1, 0, 0), "west": (-1, 0, 0)}
        back = {"north": "south", "south": "north", "east": "west",
                "west": "east"}
        for cell in latches:
            with self.subTest(latch=cell):
                toward = back[self.blocks[cell].properties["facing"]]
                ahead = tuple(a + b for a, b in zip(cell, step[toward]))
                self.assertEqual(self.blocks[ahead].name,
                                 "minecraft:redstone_wire")
                above = (ahead[0], ahead[1] + 1, ahead[2])
                self.assertNotEqual(
                    self.blocks.get(above, BlockState("minecraft:air")).name,
                    "minecraft:redstone_wire")
                torch_block = tuple(a + b for a, b in zip(ahead,
                                                          step[toward]))
                self.assertEqual(self.blocks[torch_block].name, STONE)
                self.assertEqual(self.blocks[ahead].properties[toward],
                                 "side")
                over = (torch_block[0], torch_block[1] + 1, torch_block[2])
                self.assertEqual(self.blocks[over].name,
                                 "minecraft:redstone_torch")

    def test_its_ports_stands_doorstep_and_net(self):
        circuit = self.made.circuit()
        ports = dict(circuit.ports)
        self.assertEqual(set(ports), set(PORTS))
        for name, (cell, stand) in PORTS.items():
            port = ports[name]
            with self.subTest(port=name):
                self.assertEqual((port.cell, port.face, port.kind,
                                  port.stand, port.walked),
                                 (cell, "south", HAND, stand, True))
                for up in (0, 1):
                    self.assertNotIn((stand[0], up, stand[2]), self.blocks)
        self.assertEqual(Ram.DOORSTEP, (0, -1, 26))
        self.assertNotIn(Ram.DOORSTEP, self.blocks)
        self.assertEqual(Ram.LAMPS, LAMPS)
        net, = circuit.nets
        self.assertEqual((net.name, net.sources, set(net.sinks)),
                         ("write", ((-3, 1, 23),), set(LAMPS.values())))
        self.assertEqual(self.blocks[(-3, 1, 23)].name,
                         "minecraft:stone_button")

    def test_the_twin_differs_in_its_two_parts(self):
        twin = dict(self.made.twin().blocks)
        self.assertEqual(set(twin), set(self.blocks))
        differ = {cell for cell in twin if twin[cell] != self.blocks[cell]}
        self.assertEqual(differ, {TWIN_LATCH, TWIN_LOCK})
        latch, lock = self.blocks[TWIN_LATCH], twin[TWIN_LATCH]
        self.assertEqual((latch.properties["locked"],
                          lock.properties["locked"]), ("true", "false"))
        self.assertEqual(dict(latch.properties, locked="false"),
                         dict(lock.properties))
        rule, turned = self.blocks[TWIN_LOCK], twin[TWIN_LOCK]
        self.assertEqual((rule.properties["facing"],
                          rule.properties["powered"]), ("south", "true"))
        self.assertEqual((turned.properties["facing"],
                          turned.properties["powered"]), ("north", "false"))


class SignalTests(unittest.TestCase):
    """The circuit alone, unplaced, as the static signal model reads it."""

    @classmethod
    def setUpClass(cls):
        cls.made = Ram(casing=STONE)

    def assertAtRestButTheButton(self, circuit):
        blocks = circuit.blocks
        rest = redstone.rest_state(PlanView.of(blocks), list(blocks))
        self.assertEqual(rest.faults, ())
        self.assertEqual(rest.jammed, ())
        self.assertEqual([u.cell for u in rest.unjudged], [(-3, 1, 23)])
        self.assertIn("stone button", rest.unjudged[0].reason)
        return blocks

    def test_at_rest_no_fault_and_only_the_button_not_judged(self):
        blocks = self.assertAtRestButTheButton(self.made.circuit())
        self.assertEqual(shown(blocks), "0000")

    def test_the_twin_is_at_rest_as_written(self):
        self.assertAtRestButTheButton(self.made.twin())

    def test_a_loaded_ram_shows_the_addressed_word_at_each_address(self):
        """Loaded with 0101, 1010, 0011 and 1100 at the levers' rest, then
        settled with the address levers thrown to each address and the
        data levers at 0000 or 1001: the lamps the addressed word, nothing
        ``Unknown``, the button the one cell not judged, every latch still
        locked and holding its word."""
        blocks = ram._loaded(LOADED, 0, 0).blocks
        view = PlanView.of(blocks)
        latches = {cell: state for cell, state in blocks.items()
                   if state.name == "minecraft:repeater"
                   and state.properties["locked"] == "true"}
        for addr, data in ((0, 0), (1, 0b1001), (2, 0), (3, 0b1001)):
            levers = [PORTS["a1"][0]] * bool(addr & 2) \
                + [PORTS["a0"][0]] * bool(addr & 1) \
                + [PORTS[f"d{3 - b}"][0] for b in range(4)
                   if data >> (3 - b) & 1]
            forced = {cell: redstone.worked(view.state(cell))
                      for cell in levers}
            with self.subTest(addr=addr, data=bits(data)):
                settled = redstone.settle(view, list(blocks), forced=forced)
                unknown = [cell for cell, state in settled.states.items()
                           if isinstance(state, redstone.Unknown)]
                self.assertEqual(unknown, [])
                self.assertEqual([u.cell for u in settled.unjudged],
                                 [(-3, 1, 23)])
                self.assertEqual(shown(settled.states), bits(LOADED[addr]))
                for cell, state in latches.items():
                    self.assertEqual(settled.states[cell], state, cell)

    def test_a_loaded_rest_shows_the_word_its_levers_address(self):
        for addr, data in ((0, 0b1111), (2, 0b0110)):
            with self.subTest(addr=addr, data=bits(data)):
                blocks = self.assertAtRestButTheButton(
                    ram._loaded(LOADED, addr, data))
                self.assertEqual(shown(blocks), bits(LOADED[addr]))

    def test_the_latches_hold_the_words_by_slot(self):
        blocks = ram._loaded(LOADED, 0, 0).blocks
        for addr, word in enumerate(LOADED):
            slot = SLOT_OF[addr]
            got = "".join(
                "1" if blocks[(6 * b + 2, 0, 6 * slot)].properties["powered"]
                == "true" else "0" for b in range(4))
            self.assertEqual(got, bits(word), addr)

    def test_the_arithmetic_walked_over_the_layout(self):
        """The module's walk: a lever to a lamp 14 ticks, the button to the
        farthest lock repeater 10, a latch to a lamp 8; ``SETTLE`` and
        ``WRITE`` its figures, 24 and 40, the design's as run."""
        self.assertEqual(dict(Ram.arithmetic()),
                         {"longest": 14, "relock": 10, "latched": 8,
                          "settle": 24, "write": 40})
        self.assertEqual((Ram.SETTLE, Ram.WRITE), (24, 40))
        walked = ram.arithmetic()
        self.assertGreater(Ram.SETTLE, walked["longest"] + ram.DARK)
        self.assertGreater(Ram.WRITE, max(
            ram.HOLD + walked["relock"],
            walked["relock"] + walked["latched"] + ram.DARK))
        self.assertEqual((ram.SETTLE, ram.WRITE),
                         (ram.arithmetic()["settle"],
                          ram.arithmetic()["write"]))


class ScenarioTests(unittest.TestCase):

    def setUp(self):
        self.made = Ram(casing=STONE)
        (self.store,) = self.made.scenarios()

    def test_store_is_appendix_b_step_for_step(self):
        want = appendix_b()
        self.assertEqual(self.store.name, "store")
        self.assertEqual(len(self.store.steps), 235)
        self.assertEqual(sum(step.ticks for step in self.store.steps
                             if isinstance(step, Wait)), 1224)
        self.assertEqual(self.store.digest(), want.digest())
        self.assertEqual(self.store.steps, want.steps)

    def test_it_reads_lamps_and_nothing_else(self):
        reads = {step.at for step in self.store.steps
                 if isinstance(step, Expect)}
        self.assertEqual(reads, set(LAMPS.values()))
        presses = [step for step in self.store.steps
                   if isinstance(step, Press)]
        self.assertEqual(len(presses), 12)

    def test_its_cases_compile_through_the_probe(self):
        cases = self.made.cases()
        self.assertEqual([(c[0], c[3]) for c in cases],
                         [("ram", "pass"), ("ram_twin", "fail")])
        self.assertIs(cases[0][1], self.made.circuit())
        self.assertIs(cases[1][1], self.made.twin())
        for case_id, made, scenarios, expect in cases:
            compiled = pm.compile_circuit_cases(
                case_id, "rams", made, scenarios, expect=expect,
                data_version=DATA_VERSION)
            with self.subTest(case=case_id):
                self.assertEqual(len(compiled), 8)
                self.assertEqual({case.pin for case in compiled},
                                 {made.layout_digest()})
                self.assertTrue(all(case.positional for case in compiled))


class ProofTests(unittest.TestCase):
    """``proof_of`` over a table made here, called as the writer calls
    it."""

    @classmethod
    def setUpClass(cls):
        cls.circuit = Ram(casing=STONE).circuit()

    def look(self, facing, mirrored, corner, table):
        frame = Frame((0, 0, 0), facing, mirrored=mirrored)
        at_origin = self.circuit.turned(frame)
        origin = tuple(want - have
                       for want, have in zip(corner, at_origin.corner()))
        placed = self.circuit.turned(Frame(origin, facing,
                                           mirrored=mirrored))
        self.assertEqual(placed.corner(), corner)
        return proof_of(
            placed.layout_digest(), facing=facing, mirrored=mirrored,
            placed=placed.placed_digest(), reference=placed.corner(),
            size=cells_size(placed), world_version=proven.DATA_VERSION,
            verdicts=table, classes={}, tilings={})

    def test_a_seamed_residue_not_run_is_static_naming_the_shift(self):
        ran = frozenset({0x0ff00, 0x0ff80})
        table = made_table(self.circuit, ran)
        for facing, mirrored in (("south", False), ("east", True)):
            with self.subTest(facing=facing, mirrored=mirrored):
                size = cells_size(self.circuit.turned(
                    Frame((0, 0, 0), facing, mirrored=mirrored)))
                site = sc.hash_class(SEAM, size)
                self.assertFalse(site.interior)
                self.assertNotIn(site.residue, ran)
                found = self.look(facing, mirrored, SEAM, table)
                self.assertEqual(found.level, "static", str(found))
                self.assertIn("crosses a hash seam", found.why)
                shifts = sc.nearest_interior(SEAM, size)
                self.assertTrue(shifts)
                self.assertIn(str(shifts[0]), found.why)
                moved = tuple(a + b for a, b in zip(SEAM, shifts[0]))
                self.assertEqual(
                    self.look(facing, mirrored, moved, table).level, "run")

    def test_nearly_half_of_all_sites_are_seamed(self):
        """``(W + 31 H + 961 D + 993) / 65536`` of sites: 28,088 facing
        south or north, 31,928 facing east or west."""
        for facing, share in (("south", 28088), ("north", 28088),
                              ("east", 31928), ("west", 31928)):
            w, h, d = cells_size(self.circuit.turned(
                Frame((0, 0, 0), facing)))
            self.assertEqual(w + 31 * h + 961 * d + 993, share, facing)


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the RAM, the shipped verdict, play and
    class tables patched empty."""

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.made = Ram(casing=STONE)

    def test_at_static_it_is_refused_with_nothing_written(self):
        """With no game's run, its button and its net are not judged, and
        so a fault: refused at ``proof="static"``, nothing written."""
        directory, save = self.scene()
        placed = self.made.at(*AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=placed.world_cell(Ram.DOORSTEP))
        said = str(caught.exception)
        self.assertTrue(said.startswith(
            "machine 'ram' would not be wired as its rule says -- 6 faults, "
            "first: not judged, and the game has not run this layout: "), said)
        net = [fault for fault in caught.exception.faults
               if "net write: " in fault]
        self.assertEqual(len(net), 5)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_it_is_written_at_run_under_a_made_table(self):
        """Under a table that says the game passed it, written whole at an
        interior site, walked from its doorstep to every stand and back,
        and held to itself at rest."""
        _, save = self.scene()
        placed = self.made.at(*AT)
        index = sc.site_class(placed.corner(), cells_size(placed))
        self.assertIsNotNone(index)
        b = Builder(save, verdicts=made_table(self.made.circuit()))
        result = b.machine(placed, dig=True,
                           doorstep=placed.world_cell(Ram.DOORSTEP))
        self.assertEqual((result.proof.level, result.proof.site_class),
                         ("run", index), str(result.proof))
        self.assertEqual(result.written + result.already, 1325)
        self.assertEqual(placed.verify(save, at_rest=True), [])


class ValueTests(unittest.TestCase):

    def test_any_conducting_line_casing(self):
        for casing in (STONE, "minecraft:stone_bricks",
                       "minecraft:smooth_stone"):
            with self.subTest(casing=casing):
                self.assertEqual(Ram(casing=casing).casing.name, casing)

    def test_a_casing_is_always_named(self):
        with self.assertRaises(TypeError):
            Ram()

    def test_glass_and_a_respawn_anchor_are_refused(self):
        with self.assertRaises(NBTError) as caught:
            Ram(casing="minecraft:glass")
        self.assertIn("must conduct", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Ram(casing="minecraft:respawn_anchor")
        self.assertIn("analog signal", str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for bad in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                    Material("minecraft:stone_bricks"), 3):
            with self.subTest(casing=bad), self.assertRaises(TypeError):
                Ram(casing=bad)

    def test_any_other_size_is_refused_by_name(self):
        self.assertEqual(Ram(4, 4, casing=STONE), Ram(casing=STONE))
        for words, bits_, word in ((8, 4, "words=8"), (4, 2, "bits=2"),
                                   (True, 4, "words=True"),
                                   (4.0, 4, "words=4.0")):
            with self.subTest(words=words, bits=bits_):
                with self.assertRaises(NBTError) as caught:
                    Ram(words, bits_, casing=STONE)
                self.assertIn(word, str(caught.exception))
                self.assertIn("four words of four bits", str(caught.exception))

    def test_loaded_refuses_values_out_of_range(self):
        for args in (((0, 0, 0), 0, 0), ((16, 0, 0, 0), 0, 0),
                     (LOADED, 4, 0), (LOADED, 0, 16), (LOADED, True, 0)):
            with self.subTest(args=args), self.assertRaises(NBTError):
                ram._loaded(*args)

    def test_value_semantics(self):
        made = Ram(casing=STONE)
        self.assertEqual(hash(made), hash(Ram(casing=STONE)))
        self.assertNotEqual(made, Ram(casing="minecraft:stone_bricks"))
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        with self.assertRaises(AttributeError):
            made.x = 1
        self.assertIs(made.circuit(), made.circuit())
        self.assertEqual(repr(made), "<Ram casing=minecraft:stone>")

    def test_describe_says_how_long_it_takes(self):
        words = Ram(casing=STONE).describe()
        self.assertIn("locked again 30 game ticks after the press", words)
        self.assertIn(f"stored {Ram.WRITE} game ticks after it", words)
        self.assertIn(f"settled {Ram.SETTLE} game ticks", words)
        self.assertIn("only the button writes", words)


if __name__ == "__main__":
    unittest.main()
