"""Bomber: the catalog's "TNT payloads" (later track, group 11, DESIGN 4.3).

Held here, with no game: the circuit to 4.3's table and to the cells the
``bomb2`` prototype flew (``later/group11/proto/cases/bomb.py``,
2026-12-16), its ports -- the far lever not walked to -- its flights, the
charge it spends and its fall need; ``bench()`` a hollow box of obsidian
with the charge strictly inside; the motion model flying each sample out
spent at the far dock and home empty, and the twin carrying its charge
both ways; the signal check at every pose; the scenario's steps in 4.3's
order; the tiles at distances 2 to 4 with one tiling digest; the cases;
the words; and a site whose shelled box is seamed where the machine's own
is not, which the design's G-5 runs at.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.craft import motion  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines.bomber import Bomber  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    SHELL_SHAFT,
    Flight,
)
from heaton_voxel.craft.build.machines.flying import (  # noqa: E402
    FlyingMachine,
)
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    proof_subject,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Discard,
    Expect,
    Present,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

OBSIDIAN = "minecraft:obsidian"
AIR = "minecraft:air"
TNT = "minecraft:tnt[unstable=false]"
REDSTONE = "minecraft:redstone_block"
#: The fuse's repeater, toward north (its ``facing``, the input side, is
#: south), powered by the block of redstone behind it; and the twin's,
#: turned round: ``bomb2``'s two states, as the prototype wrote them.
FUSE = "minecraft:repeater[delay=1,facing=south,locked=false,powered=true]"
FUSE_TURNED = ("minecraft:repeater[delay=1,facing=north,locked=false,"
               "powered=false]")

#: The eight turns and hands a rule is asked in.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: The site the design's G-5 runs the seamed-site route at: Bomber(6)
#: stood unturned on the floor block ``ORIGIN``, the frame origin G-5's
#: ``--site X Y Z`` names (its dry run prints "the frame origin (8, 64,
#: -8), seamed, residue 0xfe1e0"), whose own box is at an interior class
#: and whose shelled box -- the proof's subject -- is seamed, its low
#: corner ``SHELL_CORNER``. Named as ``--site``, that corner reads as
#: class 240, interior, and the record would not cover the seamed site.
ORIGIN = (8, 64, -8)
SHELL_CORNER = (7, 61, -10)

WORDS = {"extend": (True, False), "drop": (False, True),
         "retract": (False, False)}


def travels(flight: Flight) -> tuple:
    """A flight's cycle as the motion model's travels."""
    return tuple(motion.Travel(cell, *WORDS[kind])
                 for cell, kind in flight.cycle)


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


def design_cells(d: int, *, twin: bool = False) -> dict:
    """4.3's table, written out again by hand, as state text, over
    FlyingMachine(d)'s level layout."""
    cells = texts(FlyingMachine(d).circuit().blocks)
    x = d + 4
    cells.update({(4, 0, 1): TNT, (x, 0, 2): OBSIDIAN,
                  (x, 0, 3): FUSE_TURNED if twin else FUSE,
                  (x, -1, 3): OBSIDIAN, (x, 0, 4): REDSTONE})
    return cells


def size_of(box) -> tuple:
    low, high = box
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def fly(circuit, view=None):
    """``(view, out, back)``: the circuit's ``out`` then ``back`` replayed
    by the motion model, each with a cycle more than it declares."""
    view = PlanView.of(circuit.blocks) if view is None else view
    out, back = circuit.flight("out"), circuit.flight("back")
    flown_out = motion.flight(view, travels(out), out.step,
                              limit=out.cycles + 1)
    flown_back = motion.flight(flown_out.view, travels(back), back.step,
                               limit=back.cycles + 1)
    return view, flown_out, flown_back


class LayoutTests(unittest.TestCase):
    """Each circuit is 4.3's table and the cells ``bomb2`` flew."""

    def test_the_circuit_is_the_flyer_with_a_charge_and_a_fuse(self):
        for d in (2, 3, 4, 6, 9):
            with self.subTest(d=d):
                self.assertEqual(texts(Bomber(d).circuit().blocks),
                                 design_cells(d))

    def test_the_twin_differs_in_the_fuses_repeater_alone(self):
        for d in (2, 3, 6):
            with self.subTest(d=d):
                rule = texts(Bomber(d).circuit().blocks)
                twin = texts(Bomber(d).twin().blocks)
                self.assertEqual(twin, design_cells(d, twin=True))
                self.assertEqual([cell for cell in rule
                                  if rule[cell] != twin[cell]],
                                 [(d + 4, 0, 3)])

    def test_the_charges_path_is_flight_where_the_ring_was_clear(self):
        for d in (2, 3, 6):
            with self.subTest(d=d):
                volume = dict(Bomber(d).circuit().volume)
                ring = dict(FlyingMachine(d).circuit().volume)
                self.assertEqual(ring[(4, 0, 1)], "clear")
                self.assertNotIn((4, 0, 1), volume)
                path = {(x, 0, 1) for x in range(5, d + 5)}
                for cell in path:
                    self.assertEqual(ring[cell], "clear")
                    self.assertEqual(volume[cell], "flight")
                self.assertEqual(
                    {c: k for c, k in volume.items() if c not in path},
                    {c: k for c, k in ring.items()
                     if c not in path and c != (4, 0, 1)})
                self.assertEqual(dict(Bomber(d).twin().volume), volume)

    def test_the_ports_the_far_lever_not_walked_to(self):
        d = 5
        ports = Bomber(d).circuit().ports
        self.assertEqual(sorted(ports), ["launch", "recall"])
        launch, recall = ports["launch"], ports["recall"]
        self.assertEqual((launch.cell, launch.face, launch.kind, launch.stand,
                          launch.walked),
                         ((0, 1, 1), "south", HAND, (0, -1, 2), True))
        self.assertEqual((recall.cell, recall.face, recall.kind,
                          recall.stand, recall.walked),
                         ((d + 5, 1, 0), "north", HAND, None, False))
        self.assertEqual(Bomber(d).twin().ports, ports)
        self.assertEqual((Bomber(d).launch, Bomber(d).recall),
                         ((0, 1, 1), (d + 5, 1, 0)))
        self.assertEqual(Bomber(d).doorstep, (0, -1, 3))

    def test_out_carries_and_spends_the_charge_and_back_follows_it(self):
        for d in (2, 3, 6):
            with self.subTest(d=d):
                bomber = Bomber(d)
                circuit = bomber.circuit()
                flyer = FlyingMachine(d).circuit()
                out, back = circuit.flight("out"), circuit.flight("back")
                self.assertEqual(out, flyer.flight("out")._replace(
                    carries=tuple(sorted(flyer.flight("out").carries
                                         + ((4, 0, 1),))),
                    spends=((4, 0, 1),)))
                self.assertEqual(back, flyer.flight("back"))
                self.assertEqual((back.after, back.spends), ("out", ()))
                self.assertEqual(circuit.needs, (("fall", (d + 4, 0, 1)),))
                self.assertEqual(bomber.landing, (d + 4, 0, 1))
                self.assertTrue(circuit.destructive)
                twin = bomber.twin()
                self.assertEqual(twin.flight("out"),
                                 out._replace(spends=()))
                self.assertEqual(twin.flight("back"), back)
                self.assertEqual(twin.needs, ())
                self.assertTrue(twin.destructive)

    def test_the_fuse_cells(self):
        self.assertEqual(dict(Bomber(3).fuse), {
            (7, 0, 2): "obsidian", (7, 0, 3): "repeater",
            (7, -1, 3): "base", (7, 0, 4): "redstone"})
        self.assertEqual(Bomber(3).engine(0), FlyingMachine(3).engine(0))
        self.assertIsNone(Bomber(3).casing)


class BenchTests(unittest.TestCase):
    """``bench()`` is ``circuit().shelled()``, a hollow box of obsidian
    holding the charge strictly inside, and the twin stands in its rule's
    box."""

    def faces(self, circuit):
        (a0, u0, o0), (a1, u1, o1) = circuit.bounds()
        for a in range(a0, a1 + 1):
            for u in range(u0, u1 + 1):
                for o in range(o0, o1 + 1):
                    if a in (a0, a1) or u in (u0, u1) or o in (o0, o1):
                        yield (a, u, o)

    def test_bench_is_a_hollow_box_with_the_charge_strictly_inside(self):
        for d in (2, 3, 4, 6):
            with self.subTest(d=d):
                bomber = Bomber(d)
                bench = bomber.bench()
                self.assertEqual(bench, bomber.circuit().shelled())
                self.assertTrue(bench.shell)
                self.assertEqual(bench.name, "bomber, shelled")
                blocks = bench.blocks
                wrong = [cell for cell in self.faces(bench)
                         if str(blocks.get(cell)) != OBSIDIAN]
                self.assertEqual(wrong, [])
                (a0, u0, o0), (a1, u1, o1) = bench.bounds()
                tnts = [cell for cell, state in blocks.items()
                        if state.name == "minecraft:tnt"]
                self.assertEqual(tnts, [(4, 0, 1)])
                for value, low, high in zip((4, 0, 1), (a0, u0, o0),
                                            (a1, u1, o1)):
                    self.assertLess(low, value)
                    self.assertLess(value, high)
                # Hollow: every cell inside the walls is the circuit's own
                # or air, and the column under the landing is air to the
                # floor: SHELL_SHAFT cells under the fall cell, the fuse
                # repeater's base, one under the engine's floor, within
                # them, so 3, which drop() and describe() say.
                own = bomber.circuit().blocks
                inner = [cell for cell in blocks
                         if cell not in set(self.faces(bench))]
                self.assertEqual(sorted(inner), sorted(own))
                landing = bomber.landing
                under = [(landing[0], u, landing[2])
                         for u in range(u0 + 1, landing[1])]
                self.assertEqual(len(under), SHELL_SHAFT)
                self.assertEqual(len(under), 3)
                self.assertEqual(bomber.drop(), len(under))
                self.assertEqual([cell for cell in under if cell in blocks],
                                 [])

    def test_the_twin_is_benched_in_the_rules_box(self):
        for d in (2, 3):
            with self.subTest(d=d):
                bomber = Bomber(d)
                twin_bench = bomber.twin_bench()
                self.assertEqual(twin_bench, bomber.twin().shelled(
                    falls=(bomber.landing,)))
                self.assertTrue(twin_bench.shell)
                self.assertEqual(twin_bench.bounds(), bomber.bench().bounds())
                rule, twin = bomber.bench().blocks, twin_bench.blocks
                self.assertEqual(sorted(rule), sorted(twin))
                self.assertEqual([cell for cell in rule
                                  if rule[cell] != twin[cell]],
                                 [(d + 4, 0, 3)])
                # Its own flight spends nothing, so it names no fall cell.
                with self.assertRaises(NBTError):
                    bomber.twin().shelled()


class FlightTests(unittest.TestCase):
    """The motion model flies each sample out, primes the charge at the
    far dock and nowhere else, and flies the engine home empty; the twin
    carries its charge both ways. No pose finds a signal of the world's at
    an engine piston or its quasi cell."""

    def test_out_spent_at_the_far_dock_and_home_empty(self):
        for d in (2, 3, 4, 6):
            for which in ("circuit", "bench"):
                with self.subTest(d=d, which=which):
                    circuit = getattr(Bomber(d), which)()
                    view, out, back = fly(circuit)
                    self.assertEqual((out.cycles, out.torn), (d, ""))
                    self.assertIsNotNone(out.stop)
                    self.assertEqual(out.primed, ((d, 1, (d + 4, 0, 1)),))
                    self.assertEqual(str(out.view.state((d + 4, 0, 1))), AIR)
                    self.assertEqual((back.cycles, back.torn, back.primed),
                                     (d, "", ()))
                    self.assertIsNotNone(back.stop)
                    home = dict(circuit.blocks)
                    del home[(4, 0, 1)]
                    self.assertEqual(
                        {cell: str(back.view.state(cell)) for cell in home},
                        texts(home))
                    self.assertEqual(str(back.view.state((4, 0, 1))), AIR)

    def test_the_far_pose_is_the_flights_last_pose(self):
        """What the probe's gate 8.11 holds the ``out_1`` snapshot to: the
        engine at the far dock, the charge's cells air."""
        for d in (2, 3):
            with self.subTest(d=d):
                circuit = Bomber(d).circuit()
                _, out, _ = fly(circuit)
                pose = circuit.flight_pose("out", d)
                for cell in set(pose) | set(circuit.blocks):
                    want = pose.get(cell)
                    got = out.view.state(cell)
                    self.assertEqual(str(got), AIR if want is None
                                     else str(want), cell)

    def test_the_twin_carries_its_charge_out_and_home(self):
        for d in (2, 3, 6):
            for which in ("twin", "twin_bench"):
                with self.subTest(d=d, which=which):
                    circuit = getattr(Bomber(d), which)()
                    view, out, back = fly(circuit)
                    self.assertEqual((out.cycles, out.torn, out.primed),
                                     (d, "", ()))
                    self.assertEqual(str(out.view.state((d + 4, 0, 1))), TNT)
                    self.assertEqual((back.cycles, back.torn, back.primed),
                                     (d, "", ()))
                    self.assertEqual(
                        {cell: str(back.view.state(cell))
                         for cell in circuit.blocks},
                        texts(circuit.blocks))

    def test_flight_signals_find_nothing_at_any_pose(self):
        for d in (2, 3, 4, 6):
            for which in ("circuit", "twin", "bench"):
                with self.subTest(d=d, which=which):
                    circuit = getattr(Bomber(d), which)()
                    view, out, back = fly(circuit)
                    self.assertEqual(motion.flight_signals(view, out), {})
                    self.assertEqual(motion.flight_signals(out.view, back),
                                     {})

    def test_the_writers_motion_check_finds_nothing(self):
        for which in ("circuit", "twin"):
            with self.subTest(which=which):
                placed = getattr(Bomber(3), which)().at(0, 63, 0)
                found = motion_check(placed)
                self.assertEqual((found.faults, found.unjudged), ((), ()))
                self.assertEqual(found.judged, ("motion",))


class ScenarioTests(unittest.TestCase):
    """``sortie``, under ``Plan(explosive=True)``, in 4.3's order."""

    def test_the_steps_in_order(self):
        for d in (2, 3, 6):
            with self.subTest(d=d):
                bomber = Bomber(d)
                (sortie,) = bomber.scenarios()
                self.assertEqual(sortie.name, "sortie")
                self.assertTrue(sortie.plan.explosive)
                steps = sortie.steps
                kinds = [type(step) for step in steps]
                self.assertEqual(kinds, [
                    Snapshot, Wake, Unchanged, Use, Wait, Present, Present,
                    Present, Discard, Present, Still, Snapshot, Use, Still,
                    Snapshot, Expect])
                self.assertEqual(steps[0].name, "rest")
                self.assertEqual(steps[2].since, "rest")
                self.assertEqual(steps[3].at, (0, 1, 1))
                self.assertEqual(steps[4].ticks, 10 * d - 10)
                self.assertEqual([steps[i].name for i in (5, 6, 7)],
                                 ["in_flight", "primed", "only_one"])
                self.assertEqual([steps[i].count for i in (5, 6, 7, 9)],
                                 [0, 1, 1, 0])
                self.assertEqual(steps[6].within, 60)
                self.assertEqual(steps[6].where,
                                 {"nbt": {"fuse": {"at_least": 11}}})
                self.assertEqual((steps[10].name, steps[11].name),
                                 ("out_1", "out_1"))
                self.assertEqual(steps[12].at, (d + 5, 1, 0))
                self.assertEqual((steps[13].name, steps[14].name),
                                 ("back_1", "back_1"))
                # Each Still waits out the leg home, 4 + 10 d from the
                # recall lever, with slack: 40 + 12 d.
                self.assertEqual((steps[10].timeout, steps[13].timeout),
                                 (40 + 12 * d, 40 + 12 * d))
                self.assertGreater(steps[13].timeout,
                                   bomber.arithmetic()["back_1"])
                last = steps[-1]
                self.assertEqual((last.at, last.block, last.name),
                                 ((4, 0, 1), AIR, "spent"))
                self.assertFalse(any(isinstance(step, Unchanged)
                                     for step in steps[3:]))

    def test_a_snapshot_follows_each_still(self):
        steps = Bomber(4).scenarios()[0].steps
        for index, step in enumerate(steps):
            if isinstance(step, Still):
                after = steps[index + 1]
                self.assertIsInstance(after, Snapshot)
                self.assertEqual(after.name, step.name)

    def test_the_boxes_are_the_shells_inside_and_the_column_under_the_landing(
            self):
        for d in (2, 3, 6):
            with self.subTest(d=d):
                bomber = Bomber(d)
                (a0, u0, o0), (a1, u1, o1) = bomber.bench().bounds()
                inside = ((a0 + 1, u0 + 1, o0 + 1), (a1 - 1, u1 - 1, o1 - 1))
                steps = bomber.scenarios()[0].steps
                for index in (5, 7, 8, 9):
                    self.assertEqual((steps[index].low, steps[index].high),
                                     inside)
                    self.assertEqual(steps[index].what, "minecraft:tnt")
                x, u, o = bomber.landing
                self.assertEqual((steps[6].low, steps[6].high),
                                 ((x, u0 + 1, o), (x, u, o)))
                self.assertEqual(steps[6].what, "minecraft:tnt")

    def test_the_arithmetic_of_the_leg_home(self):
        for d in (2, 3, 4, 12):
            self.assertEqual(dict(Bomber(d).arithmetic()),
                             {"back_1": 4 + 10 * d})
            self.assertEqual(Bomber(d).measures(),
                             {"sortie": {"back_1": 4 + 10 * d}})


class TileTests(unittest.TestCase):
    """One slice of corridor, count ``distance - 1``, the tail from the
    fuse's slice on: one tiling digest at distances 2 to 4."""

    def test_counts_and_one_tiling_digest_at_distances_2_to_4(self):
        digests, benched = set(), set()
        for d in (2, 3, 4):
            with self.subTest(d=d):
                circuit = Bomber(d).circuit()
                tiles = circuit.tiles
                self.assertEqual((tiles.count, tiles.step), (d - 1, (1, 0, 0)))
                self.assertEqual({cell[0] for cell in tiles.unit}, {5})
                self.assertEqual(min(cell[0] for cell in tiles.tail), d + 4)
                self.assertIn((d + 4, 0, 2), tiles.tail)
                self.assertIn((d + 5, 1, 1), tiles.tail)
                volume = circuit.volume
                self.assertEqual(sorted(volume[cell] for cell in tiles.unit),
                                 ["clear"] * 5 + ["flight"] * 3)
                digests.add(circuit.tiling_digest())
                benched.add(Bomber(d).bench().tiling_digest())
                self.assertEqual(Bomber(d).bench().tiles.count, d - 1)
        self.assertEqual(len(digests), 1)
        self.assertEqual(len(benched), 1)
        self.assertNotIn(None, digests | benched)
        self.assertEqual(Bomber(7).circuit().tiling_digest(), digests.pop())
        self.assertEqual(Bomber(7).bench().tiling_digest(), benched.pop())

    def test_the_twin_declares_no_tiles(self):
        self.assertIsNone(Bomber(3).twin().tiles)


class CaseTests(unittest.TestCase):

    def test_cases_hand_the_bench(self):
        for d in Bomber.DISTANCES:
            with self.subTest(d=d):
                bomber = Bomber(d)
                found = bomber.cases()
                ids = [case[0] for case in found]
                if d == Bomber.TWIN_DISTANCE:
                    self.assertEqual(ids, [f"bomber_{d}", f"bomber_{d}_twin"])
                    twin = found[1]
                    self.assertIs(twin[1], bomber.twin_bench())
                    self.assertEqual((twin[2], twin[3]),
                                     (bomber.scenarios(), "fail"))
                else:
                    self.assertEqual(ids, [f"bomber_{d}"])
                rule = found[0]
                self.assertIs(rule[1], bomber.bench())
                self.assertEqual((rule[2], rule[3]),
                                 (bomber.scenarios(), "pass"))
        self.assertEqual(Bomber.DISTANCES, (2, 3, 4))
        self.assertEqual(Bomber.TWIN_DISTANCE, 3)


class SiteTests(unittest.TestCase):
    """The proof's subject is the shelled box, so a site whose own box is
    interior can be seamed: the one G-5 runs at."""

    def box_class(self, circuit):
        low, high = circuit.box(volume=False)
        return low, size_of((low, high)), site_class(low, size_of((low, high)))

    def test_g5s_site_is_seamed_for_the_shell_and_interior_for_the_machine(
            self):
        placed = Bomber(6).at(*ORIGIN)
        subject, shell = proof_subject(placed)
        self.assertTrue(shell)
        self.assertEqual(subject.layout_digest(),
                         Bomber(6).bench().layout_digest())
        self.assertEqual(subject.placed_digest(),
                         Bomber(6).bench().at(*ORIGIN).placed_digest())
        _, _, own = self.box_class(placed)
        self.assertIsNotNone(own)
        low, size, index = self.box_class(subject)
        self.assertEqual(low, SHELL_CORNER)
        self.assertEqual(size, (14, 8, 8))
        self.assertIsNone(index)


class WordTests(unittest.TestCase):

    def test_describe_and_use_say_rule_s_tnt_explodes_and_fly_again(self):
        for d in (2, 6):
            for words in (Bomber(d).describe(), Bomber(d).use()):
                with self.subTest(d=d, words=words[:30]):
                    flat = " ".join(words.split())
                    self.assertIn("S:", flat)
                    self.assertIn("static rule", flat)
                    self.assertIn("tnt_explodes", flat)
                    self.assertIn("run the example again", flat)
        self.assertIn(f"{6} blocks", Bomber(6).describe())

    def test_describe_says_the_fall_the_box_gives(self):
        # The words say what bench() builds: 3 cells of air under the
        # landing, as bomb2 ran it, never 4.
        for d in (2, 6):
            with self.subTest(d=d):
                flat = " ".join(Bomber(d).describe().split())
                self.assertIn("over 3 cells of air", flat)
                self.assertIn("fall deeper than 3", flat)
                self.assertNotIn("4 cells", flat)

    def test_describe_names_the_heading_by_frame(self):
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                words = Bomber(3).describe(Frame((0, 0, 0), facing,
                                                 mirrored=mirrored))
                self.assertIn("flies out", words.splitlines()[-1])


class ValueTests(unittest.TestCase):

    def test_refusals(self):
        for bad in (True, 3.0, "3", None):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                Bomber(bad)
        for bad in (1, 0, -2):
            with self.subTest(bad=bad), self.assertRaises(NBTError):
                Bomber(bad)

    def test_a_value(self):
        bomber = Bomber(4)
        self.assertEqual(Bomber().distance, 6)
        self.assertEqual(bomber, Bomber(4))
        self.assertNotEqual(bomber, Bomber(5))
        self.assertEqual(hash(bomber), hash(Bomber(4)))
        self.assertIs(copy.copy(bomber), bomber)
        self.assertIs(copy.deepcopy(bomber), bomber)
        self.assertEqual(pickle.loads(pickle.dumps(bomber)), bomber)
        with self.assertRaises(AttributeError):
            bomber.distance = 5
        self.assertIs(bomber.circuit(), bomber.circuit())
        self.assertEqual(bomber.at(1, 2, 3), bomber.circuit().at(1, 2, 3))
        frame = Frame((1, 2, 3), "west", mirrored=True)
        self.assertEqual(bomber.turned(frame), bomber.circuit().turned(frame))
        self.assertEqual(repr(bomber), "<Bomber distance=4>")


if __name__ == "__main__":
    unittest.main()
