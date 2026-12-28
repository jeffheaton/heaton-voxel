"""Group 11's segment S1: ``Part.tnt``, a charge a flight spends, and the
shelled form a circuit holding one is run in.

``Part.tnt(at)`` writes ``minecraft:tnt[unstable=false]``, taking its cell
alone and refusing ``unstable=``; a circuit holding one is destructive,
whether it flies or not, and one read back -- off a world or out of a
schematic -- holds it as the part. Its cell found empty is the charge
spent, as a crop's cell found empty is the plant cut: a flight declares
the charges its last cycle leaves primed (``Flight.spends``), so its last
pose holds no block there, no flight after it carries one, and the
circuit needs the cell the charge lands in to fall from (``("fall",
cell)``). ``Circuit.shelled()`` stands a circuit holding a charge inside a
hollow box of obsidian reaching ``SHELL_SHAFT`` cells of air under its
lowest fall cell, the bench's form alone. A schematic says ``Spends`` and ``Shell`` only where a
circuit has them, so every schematic written before keeps its bytes
(``tests/test_circuit.py``'s ``SCHEMATIC_BYTES``, run again here over the
samples, and three flying and riding machines pinned here). And a loaded
container cart is refused on a rail over an enabled hopper, which takes
from it at once, while an items net still starts at a container a
hopper's route runs through and never at a cart's rail. Nothing here
starts the game: TNT meets it in ``Bomber`` (``SLICE_MET``).
"""

from __future__ import annotations

import copy
import gzip
import hashlib
import os
import pickle
import shutil
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import flying, parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Flight,
    Net,
    SHELL_SHAFT,
)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _inferred,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.build.machines.stations import CartStation  # noqa: E402
from heaton_voxel.craft.contents import Stack  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

AT = (0, 1, 0)
STONE = "minecraft:smooth_stone"
OBSIDIAN = "minecraft:obsidian"
TNT = "minecraft:tnt[unstable=false]"

#: Where the bomber's charge rests: under the lead half's outer slime, in
#: the engine's carried set. At distance 3 it is spent at (7, 0, 1).
CHARGE = (4, 0, 1)

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: Each schematic's bytes, uncompressed, unplaced and then placed by every
#: frame of ``FRAMES``, at DataVersion 5141, as the code before group 11
#: wrote them (read 2026-12-16 off the checkout before any change): a
#: flying machine whose flights spend nothing, and a cart station, say
#: neither ``Spends`` nor ``Shell``.
PINNED = {
    "level flyer at 3":
        "ca9d151474ecd77aa11ffa7e583f985b479a1ea8234db248d882a0a053751492",
    "upright flyer at 2":
        "f1c684a6fcd48bb6c6a203907bb7d33cd89da6896681fa73858b7e88398e997a",
    "cart station of 2":
        "759c0b4b113ad7ec4d7cc2b26921b7dcc70fdc4496ec2cea3eb1d0a575f66a79",
}


def pinned_circuits() -> dict:
    return {"level flyer at 3": flying.FlyingMachine(3).circuit(),
            "upright flyer at 2":
                flying.FlyingMachine(2, heading="up").circuit(),
            "cart station of 2": CartStation(2).circuit()}


def bomber(distance: int = 3, *, spends: bool = True,
           name: str = "bomber") -> Circuit:
    """``FlyingMachine(distance)``'s level slime engine carrying a charge
    under its lead half's outer slime, its flight out spending it
    (``spends=False`` for the twin's, which carries it home), the cells
    the charge passes through kept as ``flight``: a bomber's shape, built
    here off the flyer so that nothing of group 11's rule is assumed."""
    base = flying.FlyingMachine(distance).circuit()
    volume = dict(base.volume)
    del volume[CHARGE]
    for x in range(CHARGE[0] + 1, CHARGE[0] + distance + 1):
        volume[(x, 0, 1)] = "flight"
    out, back = base.flights
    out = out._replace(carries=out.carries + (CHARGE,),
                       spends=(CHARGE,) if spends else ())
    return Circuit(list(base.parts) + [Part.tnt(CHARGE)], name=name,
                   ports=base.ports.values(), volume=volume,
                   flights=[out, back], tiles=base.tiles)


def flight(out: Flight, **changes) -> Flight:
    return out._replace(**changes)


def remade(c: Circuit, flights) -> Circuit:
    """``c`` made again with other flights."""
    return Circuit(c.parts, name=c.name, ports=c.ports.values(),
                   nets=c.nets, volume=c.volume, flights=flights,
                   tiles=c.tiles)


def digest_of(c: Circuit, directory: str) -> str:
    """The sha256 of ``c``'s schematic and its eight frames', uncompressed
    (the gzip header moves with the Python version)."""
    path = os.path.join(directory, "c.schem")
    digest = hashlib.sha256()
    for placed in [c] + [c.turned(frame) for frame in FRAMES]:
        placed.to_schematic(5141).save(path)
        with open(path, "rb") as handle:
            digest.update(gzip.decompress(handle.read()))
    return digest.hexdigest()


class Words:
    def refused(self, kind, make, words):
        with self.assertRaises(kind) as caught:
            make()
        self.assertEqual(str(caught.exception), words)

    def refused_in(self, kind, make, *fragments):
        with self.assertRaises(kind) as caught:
            make()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))


class TntPartTests(Words, unittest.TestCase):
    """The part: stable TNT in its cell, no intent, no ``unstable=``."""

    def test_it_writes_stable_tnt_and_takes_its_cell_alone(self):
        part = Part.tnt(AT)
        self.assertEqual((part.kind, part.at), ("tnt", AT))
        self.assertEqual({cell: str(state)
                          for cell, state in part.cells.items()}, {AT: TNT})
        self.assertIs(part.cells[AT].canonical(), part.cells[AT])
        self.assertEqual(dict(part.intent), {})
        self.assertIsNone(part.contents)
        self.assertIsNone(part.occupant)
        self.assertFalse(part.casing)
        self.assertEqual(repr(part), "Part.tnt((0, 1, 0))")
        self.assertEqual(part.describe(), "TNT at (0, 1, 0)")
        self.assertIs(copy.deepcopy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(Part.tnt([0, 1, 0]), part)

    def test_the_kind_is_appended(self):
        self.assertEqual(PART_KINDS[-9], "tnt")
        self.assertEqual(PART_KINDS[-11:-9], ("rail", "villager"),
                         "appended after group 10's two")
        self.assertEqual(PART_KINDS[-8:-6], ("stream", "bubbles"),
                         "group 12's two, appended after it")
        self.assertEqual(PART_KINDS[-6:-4], ("lava", "turf"),
                         "group 14's two, appended after those")
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"),
                         "group 15's two, appended after those")
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's two, appended after those")
        self.assertEqual(parts._PART_CLASSES["TntBlock"], "tnt")
        self.assertNotIn("TntBlock", parts._READERS_PLANNED,
                         "TNT's part has come")

    def test_unstable_is_refused(self):
        for value in (True, False, "true", "false"):
            self.refused(TypeError, lambda: Part.tnt(AT, unstable=value),
                         "Part.tnt takes no unstable=: a part writes TNT "
                         "stable, unstable=false, and an unstable TNT primes "
                         "when it is broken, which no rule here asks")

    def test_any_other_keyword_is_refused(self):
        self.refused(TypeError, lambda: Part.tnt(AT, facing="north"),
                     "Part.tnt takes its cell alone, and no facing=: TNT has "
                     "no side to aim")
        self.refused(TypeError, lambda: Part.tnt(AT, lit=True),
                     "Part.tnt takes its cell alone, and no lit=: Part.tnt's "
                     "one argument is its cell")
        with self.assertRaises(TypeError):
            Part.tnt(AT, "minecraft:tnt")

    def test_part_block_sends_tnt_to_it(self):
        for state in ("minecraft:tnt", "minecraft:tnt[unstable=false]",
                      "minecraft:tnt[unstable=true]"):
            with self.subTest(state=state):
                self.refused(NBTError, lambda: Part.block(AT, state),
                             f"Part.block takes a plain block -- casing, a "
                             f"carrier, a floor, glass -- and {state} is not "
                             f"one: use Part.tnt")

    def test_it_reads_back_as_its_part_and_unstable_as_found(self):
        self.assertEqual(_inferred(AT, "minecraft:tnt"), Part.tnt(AT))
        self.assertEqual(_inferred(AT, TNT), Part.tnt(AT))
        unstable = _inferred(AT, "minecraft:tnt[unstable=true]")
        self.assertEqual(unstable.kind, "found")
        self.assertEqual(str(unstable.cells[AT]),
                         "minecraft:tnt[unstable=true]")

    def test_a_tnt_cart_is_no_rules_and_points_at_the_block(self):
        self.refused(NBTError, lambda: Part.cart(AT, kind="tnt"),
                     "Part.cart's kind is plain, chest or hopper, not 'tnt': "
                     "no rule here builds a TNT cart -- a bomber carries a "
                     "TNT block, Part.tnt -- and a furnace cart moves itself "
                     "(M4)")

    def test_an_activator_or_detector_rail_names_no_group(self):
        words = ("no rule here builds an activator or a detector rail yet, "
                 "and Part.rail lays a plain or a powered rail")
        for kind in ("activator", "detector"):
            self.refused(NBTError,
                         lambda: Part.rail(AT, ("east", "west"), kind=kind),
                         f"Part.rail's kind is plain or powered, not "
                         f"{kind!r}: {words}")
        for block in ("minecraft:activator_rail", "minecraft:detector_rail"):
            with self.assertRaises(NBTError) as caught:
                Part.block(AT, block)
            self.assertTrue(str(caught.exception).endswith(
                f"a block that reads a signal is a part with a rest rule; "
                f"none for it yet: {words}"), str(caught.exception))
            self.assertNotIn("group 11", str(caught.exception))

    def test_a_circuit_holding_one_is_destructive(self):
        held = Circuit([Part.block((0, 0, 0), STONE), Part.tnt(AT)],
                       name="charge")
        self.assertTrue(held.destructive, "a charge, flying or not")
        self.assertEqual(held.needs, (), "no flight spends it")
        self.assertFalse(Circuit([Part.block((0, 0, 0), STONE)],
                                 name="stone").destructive)
        self.assertIn("1 TNT", held.describe())
        self.assertTrue(held.turned(FRAMES[1]).destructive)
        self.assertTrue(held.mirrored().destructive)


class ReadBackTests(MachineSceneCase):
    """A charge read back off a world and out of a schematic is the
    part."""

    def charge(self) -> Circuit:
        return Circuit([Part.block((0, 0, 0), STONE),
                        Part.block((1, 0, 0), STONE), Part.tnt((0, 1, 0))],
                       name="charge")

    def test_out_of_a_schematic(self):
        c = self.charge()
        read = Circuit.from_schematic(c.to_schematic(5141))
        self.assertIn(Part.tnt((0, 1, 0)), read.parts)
        self.assertEqual(read.layout_digest(), c.layout_digest())
        self.assertTrue(read.destructive)
        for frame in (FRAMES[1], FRAMES[6]):
            with self.subTest(frame=frame):
                read = Circuit.from_schematic(
                    c.turned(frame).to_schematic(5141))
                self.assertEqual([part.kind for part in read.parts
                                  if part.kind == "tnt"], ["tnt"])
                self.assertTrue(read.destructive)

    def test_off_a_world(self):
        c = self.charge()
        _, save = self.scene()
        b = Builder(save)
        frame = Frame((8, 70, 8), "west")
        b.stamp(c.to_schematic(5141), frame.origin,
                rotate=90 * frame.quarters)
        placed = c.turned(frame)
        read = Circuit.read(save, *placed.box(), frame=frame)
        self.assertIn(Part.tnt((0, 1, 0)), read.parts)
        self.assertEqual(read.layout_digest(), c.layout_digest())


class SpendTests(Words, unittest.TestCase):
    """``Flight.spends``: held as made, the poses it leaves, the fall it
    needs, carried by every composition and by a schematic."""

    def test_the_field_is_last_and_empty_by_default(self):
        self.assertEqual(Flight._fields[-1], "spends")
        self.assertEqual(Flight("out", "launch", (), (1, 0, 0), 1).spends,
                         ())
        for c in pinned_circuits().values():
            for made in c.flights:
                self.assertEqual(made.spends, ())

    def test_every_pose_of_the_flight_that_spends_it(self):
        c, twin = bomber(), bomber(spends=False)
        self.assertEqual(c.flight("out").spends, (CHARGE,))
        for k in range(4):
            with self.subTest(k=k):
                pose = c.flight_pose("out", k)
                kept = twin.flight_pose("out", k)
                landed = (CHARGE[0] + k, 0, 1)
                self.assertEqual(str(kept[landed]), TNT)
                if k < 3:
                    self.assertEqual(pose, kept,
                                     "every pose but the last carries it")
                else:
                    self.assertNotIn(landed, pose, "spent: no block")
                    self.assertEqual(pose, {cell: state for cell, state
                                            in kept.items()
                                            if cell != landed})
                tnt = [cell for cell, state in pose.items()
                       if state.name == "minecraft:tnt"]
                self.assertEqual(tnt, [] if k == 3 else [landed])

    def test_a_flight_after_it_carries_none(self):
        c, twin = bomber(), bomber(spends=False)
        for k in range(4):
            with self.subTest(k=k):
                pose = c.flight_pose("back", k)
                kept = twin.flight_pose("back", k)
                landed = (CHARGE[0] + 3 - k, 0, 1)
                self.assertEqual(str(kept[landed]), TNT,
                                 "the twin carries it home")
                self.assertNotIn(landed, pose)
                self.assertFalse([cell for cell, state in pose.items()
                                  if state.name == "minecraft:tnt"])
                self.assertEqual(pose, {cell: state for cell, state
                                        in kept.items() if cell != landed})
        self.assertNotIn(CHARGE, c.flight_pose("back", 3),
                         "home without it")

    def test_its_fall_is_a_need(self):
        c = bomber()
        self.assertEqual(c.needs, (("fall", (7, 0, 1)),))
        self.assertEqual(bomber(5).needs, (("fall", (9, 0, 1)),))
        self.assertEqual(bomber(spends=False).needs, ())
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                out = placed.world_flights()[0]
                (spent,) = out.spends
                landed = tuple(cell + 3 * step
                               for cell, step in zip(spent, out.step))
                self.assertEqual(placed.world_needs(), (("fall", landed),))
        self.assertEqual(c.mirrored().needs, (("fall", (-7, 0, 1)),))
        self.assertEqual(c.moved(1, 2, 3).needs, (("fall", (8, 2, 4)),))

    def test_it_is_carried_by_every_composition(self):
        c = bomber()
        self.assertEqual(c.mirrored().flight("out").spends, ((-4, 0, 1),))
        self.assertEqual(c.moved(1, 2, 3).flight("out").spends,
                         ((5, 2, 4),))
        self.assertEqual(c.relabeled(ports={"launch": "go"}).flight("out")
                         .spends, (CHARGE,))
        placed = c.turned(FRAMES[3])
        # The frame's origin is the floor block under the circuit's
        # (0, 0, 0), so a local cell is laid a row over the frame's own.
        self.assertEqual(placed.world_flights()[0].spends,
                         (FRAMES[3].cell(CHARGE[0], CHARGE[1] + 1,
                                         CHARGE[2]),))
        self.assertEqual(str(placed.world_cells()[
            placed.world_flights()[0].spends[0]]), TNT)
        self.assertEqual(pickle.loads(pickle.dumps(c)), c)
        self.assertEqual(pickle.loads(pickle.dumps(c)).flight("out").spends,
                         (CHARGE,))
        self.assertIn("and leaves the TNT at (4, 0, 1) primed",
                      c.describe())

    def test_each_refusal(self):
        c = bomber()
        out, back = c.flights
        self.refused(NBTError,
                     lambda: remade(c, [flight(out, spends=CHARGE), back]),
                     "the spends of flight 'out' are a tuple of cells, and "
                     "(4, 0, 1) is one cell: pass ((4, 0, 1),)")
        self.refused(NBTError,
                     lambda: remade(c, [flight(out, spends=(CHARGE, CHARGE)),
                                        back]),
                     "circuit 'bomber' has flight 'out' spend (4, 0, 1) "
                     "twice")
        self.refused(NBTError,
                     lambda: remade(c, [flight(out, spends=((4, 1, 1),)),
                                        back]),
                     "circuit 'bomber' has flight 'out' spend (4, 1, 1), "
                     "which holds minecraft:slime_block: a flight spends a "
                     "charge, Part.tnt, and leaves every other block it "
                     "carries where it lands")
        self.refused(NBTError,
                     lambda: remade(c, [flight(out, spends=((0, 1, 0),)),
                                        back]),
                     "circuit 'bomber' has flight 'out' spend (0, 1, 0), "
                     "which it does not carry: a flight spends a charge it "
                     "carries, named by the charge's rest cell")
        self.refused(NBTError,
                     lambda: remade(c, [out, flight(back,
                                                    spends=(CHARGE,))]),
                     "circuit 'bomber' has flight 'back' spend (4, 0, 1), "
                     "which flight 'out''s chain spent before it: a flight "
                     "spends a charge it carries, named by the charge's "
                     "rest cell")

    def test_a_charge_the_chain_spent_is_carried_no_more(self):
        """The flight back, starting where out ended, is held to the cells
        it still carries: its geometry is the engine's alone, so the cell
        the charge left is no cell it travels into."""
        c = bomber()
        self.assertEqual(c.flight("back").carries, ())
        self.assertEqual(c.flight("back").after, "out")

    def test_a_later_flight_is_swept_without_the_spent_charge(self):
        """A flight after the one that spends a charge is held as made to
        the cells it still carries: one flying on past the charge's
        landing needs no corridor for the charge, which is gone."""
        c = bomber(4)
        out, _ = c.flights
        volume = dict(c.volume)
        del volume[(8, 0, 1)]
        further = out._replace(
            name="further", cycles=1, after="out", carries=(), spends=(),
            cycle=tuple(((a + 3, u, o), travel)
                        for (a, u, o), travel in out.cycle))
        made = Circuit(c.parts, name=c.name, ports=c.ports.values(),
                       volume=volume,
                       flights=[out._replace(cycles=3), further])
        self.assertNotIn((8, 0, 1), made.flight_pose("further", 1))
        self.assertFalse([cell for cell, state
                          in made.flight_pose("further", 1).items()
                          if state.name == "minecraft:tnt"])
        # Carried home, the same charge would fly on into (8, 0, 1).
        self.refused(NBTError, lambda: Circuit(
            c.parts, name=c.name, ports=c.ports.values(), volume=volume,
            flights=[out._replace(cycles=3, spends=()), further]),
            "circuit 'bomber' flies flight 'further' into (8, 0, 1), 1 cycle "
            "along, which it neither carries nor keeps clear: add it to the "
            "volume as 'flight'")


class SchematicTests(unittest.TestCase):
    """``Spends`` and ``Shell`` are written only where a circuit has them,
    and read back."""

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_spends_and_shell_round_trip(self):
        for c in (bomber(), bomber().shelled(),
                  bomber(spends=False).shelled(falls=((7, 0, 1),))):
            with self.subTest(name=c.name):
                read = Circuit.from_schematic(c.to_schematic(5141))
                self.assertEqual(read.flights, c.flights)
                self.assertEqual(read.shell, c.shell)
                self.assertEqual(read.needs, c.needs)
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual("shell" in read.provenance.taken, c.shell)
            for frame in (FRAMES[2], FRAMES[5]):
                with self.subTest(name=c.name, frame=frame):
                    # Read in the schematic's own terms, where the frame
                    # laid it: the same flights, spending what lies there.
                    placed = c.turned(frame)
                    read = Circuit.from_schematic(placed.to_schematic(5141))
                    self.assertEqual(read.shell, c.shell)
                    self.assertEqual([len(made.spends)
                                      for made in read.flights],
                                     [len(made.spends) for made in c.flights])
                    for made in read.flights:
                        for cell in made.spends:
                            self.assertEqual(str(read.blocks[cell]), TNT)
                    self.assertEqual(len(read.needs), len(c.needs))

    def intent(self, c: Circuit):
        schematic = c.to_schematic(5141)
        return schematic.metadata["HeatonVoxel"]

    def test_said_only_where_there(self):
        spent = self.intent(bomber())
        self.assertNotIn("Shell", spent)
        flights = list(spent["Flights"])
        self.assertIn("Spends", flights[0])
        self.assertNotIn("Spends", flights[1])
        shelled = self.intent(bomber().shelled())
        self.assertEqual(int(shelled["Shell"]), 1)
        plain = self.intent(bomber(spends=False))
        self.assertFalse(any("Spends" in entry
                             for entry in plain["Flights"]))
        self.assertNotIn("Shell", plain)

    def test_circuits_with_neither_keep_their_bytes(self):
        for name, c in pinned_circuits().items():
            with self.subTest(name=name):
                self.assertEqual(digest_of(c, self.directory), PINNED[name])

    def test_the_samples_keep_their_bytes(self):
        from circuits import SAMPLES
        from tests.test_circuit import SCHEMATIC_BYTES
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertEqual(digest_of(c, self.directory),
                                 SCHEMATIC_BYTES[name])

    def test_a_shell_is_held_to_its_cells(self):
        from heaton_voxel.craft.errors import Refused
        from heaton_voxel.nbt import TagByte
        schematic = bomber().to_schematic(5141)
        schematic.metadata["HeatonVoxel"]["Shell"] = TagByte(1)
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(schematic)
        self.assertIn("says the circuit is shelled, and", str(caught.exception))
        self.assertIn("on a face of its box holds no minecraft:obsidian",
                      str(caught.exception))
        schematic = flying.FlyingMachine(3).circuit().to_schematic(5141)
        schematic.metadata["HeatonVoxel"]["Shell"] = TagByte(1)
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(schematic)
        self.assertIn("says the circuit is shelled, and it holds no charge, "
                      "Part.tnt", str(caught.exception))

    def test_a_bad_shell_is_refused(self):
        from heaton_voxel.nbt import TagInt
        schematic = bomber().shelled().to_schematic(5141)
        schematic.metadata["HeatonVoxel"]["Shell"] = TagInt(2)
        with self.assertRaises(NBTError) as caught:
            Circuit.from_schematic(schematic)
        self.assertIn("gives the circuit a Shell that is no byte, 0 or 1",
                      str(caught.exception))


class ShellTests(Words, unittest.TestCase):
    """``Circuit.shelled``: the hollow obsidian box, its shaft, what it
    keeps, how it composes and what it refuses."""

    def test_a_hollow_box_walled_on_six_faces(self):
        c = bomber()
        shell = c.shelled()
        self.assertTrue(shell.shell)
        self.assertFalse(c.shell)
        self.assertEqual(shell.name, "bomber, shelled")
        (a0, u0, o0), (a1, u1, o1) = c.bounds()
        self.assertEqual(shell.bounds(),
                         ((a0 - 1, u0 - SHELL_SHAFT - 1, o0 - 1),
                          (a1 + 1, u1 + 1, o1 + 1)))
        (b0, v0, p0), (b1, v1, p1) = shell.bounds()
        claimed = set(c.blocks) | set(c.volume)
        for a in range(b0, b1 + 1):
            for u in range(v0, v1 + 1):
                for o in range(p0, p1 + 1):
                    cell = (a, u, o)
                    wall = a in (b0, b1) or u in (v0, v1) or o in (p0, p1)
                    if wall:
                        self.assertEqual(str(shell.blocks[cell]), OBSIDIAN,
                                         cell)
                    elif cell in claimed:
                        self.assertEqual(shell.blocks.get(cell),
                                         c.blocks.get(cell), cell)
                        self.assertEqual(shell.volume.get(cell),
                                         c.volume.get(cell), cell)
                    else:
                        self.assertNotIn(cell, shell.blocks, cell)
                        self.assertEqual(shell.volume[cell], "clear", cell)

    def test_three_cells_of_air_under_its_fall(self):
        shell = bomber().shelled()
        ((_, cell),) = shell.needs
        self.assertEqual(cell, (7, 0, 1))
        for depth in range(1, SHELL_SHAFT + 1):
            under = (7, -depth, 1)
            self.assertNotIn(under, shell.blocks)
            self.assertEqual(shell.volume[under], "clear")
        self.assertEqual(str(shell.blocks[(7, -SHELL_SHAFT - 1, 1)]),
                         OBSIDIAN)
        self.assertEqual(SHELL_SHAFT, 3)

    def test_a_claim_under_the_charges_level_stands_within_its_three(self):
        """The 3 cells of air are counted from the fall cell, as the
        bench's runs stood the bomber (``bomb1``, ``bomb2``): a block of
        the claim a cell under the charge's level -- a fuse repeater's
        obsidian -- stands within them, and lowers the box no further.
        (No tiles: the block stands at a copy's slice.)"""
        base = bomber()
        fuse = (6, -1, 1)
        c = Circuit(list(base.parts) + [Part.block(fuse, OBSIDIAN)],
                    name="bomber", ports=base.ports.values(),
                    volume=base.volume, flights=base.flights,
                    tiles=None)
        self.assertEqual(c.bounds()[0][1], -1)
        shell = c.shelled()
        (b0, v0, p0), (b1, v1, p1) = shell.bounds()
        self.assertEqual(v0, 0 - SHELL_SHAFT - 1)
        self.assertEqual((b0, p0, b1, v1, p1),
                         base.shelled().bounds()[0][::2]
                         + base.shelled().bounds()[1])
        under = [(7, u, 1) for u in range(v0 + 1, 0)]
        self.assertEqual(len(under), SHELL_SHAFT)
        self.assertEqual([cell for cell in under if cell in shell.blocks],
                         [])
        self.assertEqual(str(shell.blocks[fuse]), OBSIDIAN)
        self.assertEqual(str(shell.blocks[(7, v0, 1)]), OBSIDIAN)
        # A claim reaching lower than the 3 stands inside the walls whole.
        deep = (6, -6, 1)
        low = Circuit(list(base.parts) + [Part.block(deep, OBSIDIAN)],
                      name="bomber", ports=base.ports.values(),
                      volume=base.volume, flights=base.flights,
                      tiles=None).shelled()
        self.assertEqual(low.bounds()[0][1], -7)

    def test_it_keeps_flights_ports_nets_and_needs(self):
        c = bomber()
        shell = c.shelled()
        self.assertEqual(shell.flights, c.flights)
        self.assertEqual(shell.ports, c.ports)
        self.assertEqual(shell.nets, c.nets)
        self.assertEqual(shell.needs, c.needs)
        self.assertTrue(shell.destructive)
        for k in range(4):
            pose = shell.flight_pose("out", k)
            alone = c.flight_pose("out", k)
            self.assertEqual({cell: state for cell, state in pose.items()
                              if cell in alone}, alone)
        self.assertIn("shelled: the bench's form", shell.describe())
        self.assertEqual(pickle.loads(pickle.dumps(shell)), shell)
        self.assertTrue(pickle.loads(pickle.dumps(shell)).shell)
        self.assertNotEqual(shell, c)

    def test_it_keeps_tiles_taking_the_ring_into_its_slices(self):
        c = bomber()
        shell = c.shelled()
        tiles, kept = c.tiles, shell.tiles
        self.assertEqual((kept.count, kept.step, kept.items),
                         (tiles.count, tiles.step, tiles.items))
        self.assertLessEqual(set(tiles.unit), set(kept.unit))
        self.assertLessEqual(set(tiles.tail), set(kept.tail))
        self.assertEqual({cell[0] for cell in kept.unit}, {5})
        self.assertEqual({cell[0] for cell in kept.tail}, {8, 9},
                         "the tail's slice and the end wall past it")
        (_, v0, p0), (_, v1, p1) = shell.bounds()
        ring = {(5, u, o) for u in range(v0, v1 + 1)
                for o in range(p0, p1 + 1)}
        self.assertEqual(set(kept.unit), ring, "the whole slice at x = 5")
        self.assertNotEqual(shell.tiling_digest(), c.tiling_digest())
        self.assertIsNone(Circuit([Part.block((0, 0, 0), STONE),
                                   Part.tnt(AT)], name="charge")
                          .shelled(falls=(AT,)).tiles)

    def test_its_tiling_is_one_text_at_every_count(self):
        """The ring past the last copy -- the tail's slice and the box's
        end wall -- moves on with the count, so the bench's layout pins
        one tiling, the rule's and the twin's alike."""
        digests = {bomber(n).shelled().tiling_digest() for n in (1, 2, 3, 5)}
        self.assertEqual(len(digests), 1)
        self.assertEqual({bomber(n, spends=False)
                          .shelled(falls=((4 + n, 0, 1),)).tiling_digest()
                          for n in (1, 2, 3, 5)}, digests)
        self.assertEqual(len({bomber(n).shelled().tiling_text()
                              for n in (1, 2, 3, 5)}), 1)

    def test_shelled_or_not_is_part_of_what_it_is(self):
        shell = bomber().shelled()
        bare = shell._copy(shell=False)
        self.assertEqual(bare.blocks, shell.blocks)
        self.assertNotEqual(shell, bare)
        self.assertNotEqual(hash(shell), hash(bare))

    def test_it_commutes_with_mirrored_and_moved(self):
        c = bomber()
        self.assertEqual(c.mirrored().shelled(), c.shelled().mirrored())
        self.assertTrue(c.shelled().mirrored().shell)
        self.assertEqual(c.moved(2, 0, -1).shelled(),
                         c.shelled().moved(2, 0, -1))
        self.assertTrue(c.shelled().relabeled(ports={"launch": "go"}).shell)

    def test_turned_it_is_the_circuit_turned_in_its_walls(self):
        c = bomber()
        shell = c.shelled()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = shell.turned(frame)
                self.assertTrue(placed.shell)
                alone = c.turned(frame).world_cells()
                cells = placed.world_cells()
                self.assertEqual({cell: state for cell, state
                                  in cells.items() if cell in alone},
                                 alone)
                self.assertEqual({str(state) for cell, state in cells.items()
                                  if cell not in alone}, {OBSIDIAN})
                self.assertEqual(placed.world_needs(),
                                 c.turned(frame).world_needs())

    def test_a_twin_takes_its_rules_falls(self):
        rule = bomber().shelled()
        twin = bomber(spends=False)
        self.assertEqual(twin.needs, ())
        shelled = twin.shelled(falls=((7, 0, 1),))
        self.assertEqual(shelled.bounds(), rule.bounds())
        self.assertEqual({cell for cell, state in shelled.blocks.items()
                          if str(state) == OBSIDIAN},
                         {cell for cell, state in rule.blocks.items()
                          if str(state) == OBSIDIAN})
        self.assertEqual(shelled.needs, (), "falls given are no need")
        self.assertEqual(bomber().shelled(falls=((7, 0, 1),)), rule)

    def test_a_fall_cell_outside_the_claim_widens_the_box(self):
        twin = bomber(spends=False)
        (a0, u0, o0), (a1, u1, o1) = twin.bounds()
        outside = (a1 + 12, u1 + 3, o1 + 7)
        shelled = twin.shelled(falls=(outside,))
        # Its 3 cells of air reach no lower than the claim's lowest cell,
        # so the floor is the claim's.
        self.assertGreaterEqual(outside[1] - SHELL_SHAFT, u0)
        self.assertEqual(shelled.bounds(),
                         ((a0 - 1, u0 - 1, o0 - 1),
                          (outside[0] + 1, outside[1] + 1, outside[2] + 1)))
        (b0, b1) = shelled.bounds()
        self.assertTrue(all(lo < v < hi
                            for lo, v, hi in zip(b0, outside, b1)),
                        "the fall cell stands strictly inside the walls")
        self.assertEqual(shelled.volume.get(outside), "clear")

    def test_each_refusal(self):
        c = bomber()
        self.refused(NBTError, lambda: c.turned(FRAMES[0]).shelled(),
                     f"shell a circuit before placing it: circuit 'bomber' "
                     f"is placed by {FRAMES[0]!r}, and its shelled form is "
                     f"laid unplaced, then placed")
        self.refused(NBTError, lambda: c.shelled().shelled(),
                     "circuit 'bomber, shelled' is shelled already: a "
                     "shelled circuit stands in one box of obsidian, never "
                     "two")
        flyer = flying.FlyingMachine(3).circuit()
        self.refused(NBTError, lambda: flyer.shelled(falls=((7, 0, 1),)),
                     f"circuit {flyer.name!r} holds no charge, Part.tnt: a "
                     f"shelled circuit is the bench's form of one that holds "
                     f"a charge, walled so that its blast stays the case's")
        self.refused(NBTError, lambda: bomber(spends=False).shelled(),
                     "circuit 'bomber' has no fall cell: no flight of it "
                     "spends a charge, so name where one falls from, "
                     "falls=((a, u, o),), as a twin's bench is given its "
                     "rule's")
        self.refused(NBTError,
                     lambda: bomber(spends=False).shelled(falls=(7, 0, 1)),
                     "the fall cells of circuit 'bomber' are a tuple of "
                     "cells, and (7, 0, 1) is one cell: pass ((7, 0, 1),)")
        self.refused(NBTError,
                     lambda: bomber(spends=False).shelled(falls=()),
                     "circuit 'bomber' has no fall cell: no flight of it "
                     "spends a charge, so name where one falls from, "
                     "falls=((a, u, o),), as a twin's bench is given its "
                     "rule's")

    def test_a_shelled_circuit_is_neither_joined_nor_tiled(self):
        shell = Circuit([Part.block((0, 0, 0), STONE), Part.tnt(AT)],
                        name="charge").shelled(falls=(AT,))
        words = ("circuit 'charge, shelled' is shelled, the bench's form of "
                 "a circuit that holds a charge, and a shelled circuit is "
                 "neither joined nor tiled: compose the circuit, then shell "
                 "it")
        self.refused(NBTError, lambda: shell.tiled(2, (20, 0, 0)), words)
        other = Circuit([Part.block((0, 0, 0), STONE)], name="stone")
        self.refused(NBTError, lambda: shell.joined(other.moved(30, 0, 0)),
                     words)
        self.refused(NBTError, lambda: other.moved(30, 0, 0).joined(shell),
                     words)


def loaded_station(*, enabled: bool = True, items: bool = True,
                   under: str = "hopper", nets=()) -> Circuit:
    """A straight track of four rails on smooth stone, a chest minecart at
    its west end -- holding a stack, or nothing -- whose rail stands on a
    hopper (enabled or not) pushing into a chest under it, or on stone."""
    made = []
    volume = {}
    for x in range(4):
        made.append(Part.rail((x, 0, 0), ("east", "west")))
        volume[(x, 1, 0)] = "access"
        if x or under != "hopper":
            made.append(Part.block((x, -1, 0), STONE))
    if under == "hopper":
        made += [Part.hopper((0, -1, 0), into="down", enabled=enabled),
                 Part.chest((0, -2, 0), front="north")]
    held = {"items": {0: Stack("minecraft:iron_ingot", 16)}} if items else {}
    made.append(Part.cart((0, 0, 0), kind="chest", **held))
    return Circuit(made, name="station", volume=volume, nets=nets)


class LoadedCartTests(Words, unittest.TestCase):
    """A loaded container cart is refused on a rail over an enabled hopper,
    which takes from it while it has room; and an items net still starts at a
    container a hopper's route runs through, never at a cart's rail."""

    def test_a_loaded_cart_over_an_enabled_hopper_is_refused(self):
        self.refused(NBTError, loaded_station,
                     "circuit 'station' stands a chest minecart at (0, 0, "
                     "0), holding 16 iron_ingot in slot 0, on a rail over "
                     "the enabled hopper at (0, -1, 0), which takes from it "
                     "while it has room "
                     "(HopperBlockEntity.getSourceContainer): a loaded cart "
                     "is not at rest over a hopper, so stand it at a stop "
                     "with no hopper under its rail")

    def test_an_empty_cart_a_disabled_hopper_or_stone_is_taken(self):
        self.assertEqual(len(loaded_station(items=False).tracks), 1)
        self.assertEqual(len(loaded_station(enabled=False).tracks), 1)
        self.assertEqual(len(loaded_station(under="stone").tracks), 1)

    def test_an_items_net_from_the_rail_is_refused_in_the_nets_words(self):
        net = Net("cargo", ((0, 0, 0),), ((0, -2, 0),), kind="items")
        with self.assertRaises(NBTError) as caught:
            loaded_station(items=False, nets=[net])
        said = str(caught.exception)
        self.assertTrue(said.startswith(
            "items net 'cargo' starts at (0, 0, 0), which holds "
            "minecraft:rail"), said)
        self.assertIn("an items net starts at a container a hopper's route "
                      "runs through", said)
        self.assertTrue(said.endswith("-- or at the cell of an item_in "
                                      "port"), said)

    def test_an_items_net_from_the_hopper_under_it_is_taken(self):
        net = Net("cargo", ((0, -1, 0),), ((0, -2, 0),), kind="items")
        made = loaded_station(items=False, nets=[net])
        self.assertEqual([n.name for n in made.nets], ["cargo"])
        self.assertEqual(made.nets[0].sources, ((0, -1, 0),))


if __name__ == "__main__":
    unittest.main()
