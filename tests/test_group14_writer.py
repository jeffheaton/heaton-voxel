"""Group 14's segment S3: the writer over lava, turf, a bin and pens.

``Builder.machine``'s check 2 passes a lava source that a ``Part.lava`` of
the circuit lays and its ``("box", cell)`` need, the lava walled in by the
circuit's own cells on its four sides and under it, and refuses every
other lava as before -- the world's, a flow, and a ``Part.lava`` a circuit
read off a world leaves open. Check 11 judges the box over the whole plan
laid (``ecology.lava_faults``), refusing whatever the proof, and
``finish()`` judges it again. Check 4 reads the world's
``max_entity_cramming`` -- stored as an int -- for a circuit penning cows,
and ``mob_griefing`` -- a byte -- for one laying turf, from
``data/minecraft/game_rules.dat``: absent, the game's default; 0 or off
refused; a file or a rule that does not read refused naming the cause;
each read named in ``unjudged``. An animal standing in a pen of its kind
is left and counted (``MachineResult.livestock``), never held by
``verify`` or ``finish()``; any other entity there is refused as before,
and a pen laid again over its stock at ``proof="static"``, where what the
animals stand over is not judged, is refused naming the game's verdict. A
turf found dirt is at rest and laid again as grass. What a bin's cart
holds is play.

The circuits are segment S2's own test circuits
(``tests/test_group14_parts``), written at ``proof="static"``, so nothing
of the group's rules is assumed and nothing starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _BOX_CHECK,
    _LAVA_ASPECT,
    _LOGGED_OUT_ASPECT,
    _PENS_ASPECT,
    _box_need,
    _herd_rules,
)
from heaton_voxel.craft.build.machines.pens import CrammingPen  # noqa: E402
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    SignalCheck)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import (TAG_COMPOUND, NBTError, TagByte,  # noqa: E402
                              TagCompound, TagInt, TagList, TagString)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_group10_writer import stored  # noqa: E402
from tests.test_group11_writer import rules_file  # noqa: E402
from tests.test_group14_parts import (bin_circuit, boxed,  # noqa: E402
                                      penned)

#: Where every circuit stands: the floor block under its local (0, 0, 0).
AT = (20, machine_scene.FLOOR, 20)

#: The doorstep a hand port is walked to from.
DOORSTEP = (17, machine_scene.FLOOR, 20)

PLANKS = "minecraft:oak_planks"
DIRT = "minecraft:dirt"
COW = "minecraft:cow"
CHICKEN = "minecraft:chicken"
ZOMBIE = "minecraft:zombie"

#: What a check 2 refusal of lava says, the lower tier's words.
LAVA_WORDS = "is lava, and the water check follows water alone"

CRAMMING = "minecraft:max_entity_cramming"
GRIEFING = "minecraft:mob_griefing"


def checks_made(result) -> str:
    (line,) = [line for line in result.describe().splitlines()
               if line.startswith("checks made: ")]
    return line


class WriterCase(MachineSceneCase):
    def session(self):
        directory, save = self.scene()
        return directory, save, Builder(save)

    def write(self, b, placed, **given):
        given.setdefault("proof", "static")
        given.setdefault("doorstep", DOORSTEP)
        return b.machine(placed, **given)

    def refused(self, directory, save, b, placed, kind, *pieces, **given):
        """``placed`` refused as ``kind``, each of ``pieces`` in its words,
        and nothing written."""
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(kind) as caught:
            self.write(b, placed, **given)
        if kind is NBTError:
            self.assertNotIsInstance(caught.exception, Refused)
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception


class DeferredTests(WriterCase):
    """Check 2 over lava, read off the circuit alone."""

    def setUp(self):
        super().setUp()
        self.placed = boxed().turned(machine_scene_frame())
        (self.lava,) = [cell for need, cell in self.placed.world_needs()
                        if need == "box"]

    def deferred(self, cells=None, placed=None):
        directory, save, b = self.session()
        placed = placed or self.placed
        b._deferred(placed, placed.world_cells() if cells is None else cells,
                    "machine 'boxed'", False)

    def test_a_part_lava_and_its_box_need_pass(self):
        self.assertTrue(_box_need(("box", self.lava)))
        self.assertFalse(_box_need(("sky", self.lava)))
        self.assertIsNone(self.deferred())

    def test_any_other_lava_is_refused_as_before(self):
        cells = self.placed.world_cells()
        far = (self.lava[0] + 5, self.lava[1], self.lava[2])
        for name, changed in (
                ("a source no part lays", {**cells, far: BlockState(
                    "minecraft:lava", {"level": "0"})}),
                ("flowing lava in its cell", {**cells, self.lava: BlockState(
                    "minecraft:lava", {"level": "3"})}),
                ("flowing lava elsewhere", {**cells, far: BlockState(
                    "minecraft:lava", {"level": "5"})})):
            with self.subTest(name):
                with self.assertRaises(NBTError) as caught:
                    self.deferred(changed)
                self.assertNotIsInstance(caught.exception, Refused)
                self.assertIn(LAVA_WORDS, str(caught.exception))

    def test_a_walled_source_no_box_need_names_is_refused(self):
        """Walled in by the circuit's own cells, a lava source its box
        needs do not name is still lava check 2 refuses: it would never
        reach check 11."""
        cells = dict(self.placed.world_cells())
        far = (self.lava[0] + 6, self.lava[1], self.lava[2])
        cells[far] = BlockState("minecraft:lava", {"level": "0"})
        for step in ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0),
                     (0, -1, 0)):
            cells[tuple(a + b for a, b in zip(far, step))] = BlockState(
                "minecraft:stone")
        with self.assertRaises(NBTError) as caught:
            self.deferred(cells)
        self.assertNotIsInstance(caught.exception, Refused)
        self.assertIn(LAVA_WORDS, str(caught.exception))
        self.assertNotIn("but for a Part.lava", str(caught.exception))

    def test_a_part_lava_its_circuit_leaves_open_is_refused(self):
        """A source read off a schematic is ``Part.lava``, but a circuit
        that does not wall it in itself is refused as lava is."""
        schematic = Schematic.new(1, 2, 1, machine_scene.NEWEST)
        schematic.set_block(0, 0, 0, "minecraft:stone")
        schematic.set_block(0, 1, 0, "minecraft:lava[level=0]")
        found = Circuit.from_schematic(schematic, intent=False,
                                       name="found").at(*AT)
        with self.assertRaises(NBTError) as caught:
            self.deferred(placed=found)
        said = str(caught.exception)
        self.assertIn(LAVA_WORDS, said)
        self.assertIn("but for a Part.lava walled in by the machine's own "
                      "cells on its four sides and under it, and "
                      "(20, 64, 19), its north side of the lava at "
                      "(20, 64, 20), holds no cell of the machine", said)

    def test_a_wall_of_its_own_lava_runs_into_is_refused(self):
        cells = self.placed.world_cells()
        side = (self.lava[0], self.lava[1] - 1, self.lava[2])
        with self.assertRaises(NBTError) as caught:
            self.deferred({**cells, side: BlockState("minecraft:air")})
        self.assertIn(f"{side}, under it of the lava at {self.lava}, holds "
                      f"minecraft:air, which lava runs into",
                      str(caught.exception))

    def test_another_need_is_still_refused(self):
        with mock.patch.object(Circuit, "needs", new_callable=mock.
                               PropertyMock,
                               return_value=(("dark", (1, 1, 1)),
                                             ("box", (1, 1, 1)))):
            with self.assertRaises(Refused) as caught:
                self.deferred()
        self.assertIn("it needs ('dark', (1, 1, 1)) where it stands, which "
                      "nothing here judges yet", str(caught.exception))
        self.assertNotIn("'box'", str(caught.exception))


def machine_scene_frame():
    from heaton_voxel.craft.geometry import Frame
    return Frame(AT, "south")


class LavaBoxTests(WriterCase):
    """Check 11 over the plan laid, and ``finish()`` again."""

    def setUp(self):
        super().setUp()
        self.placed = boxed().at(*AT)
        (self.lava,) = [cell for need, cell in self.placed.world_needs()
                        if need == "box"]

    def near(self, step) -> tuple:
        return tuple(a + b for a, b in zip(self.lava, step))

    def test_a_boxed_source_is_written_and_said(self):
        directory, save, b = self.session()
        result = self.write(b, self.placed)
        self.assertIn(_BOX_CHECK, checks_made(result))
        self.assertIn(_LAVA_ASPECT, result.unjudged)
        self.assertEqual(save.get_block(*self.lava).name, "minecraft:lava")
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))

    def test_a_plank_of_the_worlds_in_reach_is_refused_whatever_the_proof(
            self):
        directory, save, b = self.session()
        plank = self.near((3, 2, 0))
        save.set_block(*plank, PLANKS)
        caught = self.refused(directory, save, b, self.placed, Refused,
                              "machine 'boxed' cannot be written: its lava "
                              "would not stay in its box -- the lava at "
                              f"{self.lava} can set fire beside "
                              f"minecraft:oak_planks at {plank}")
        self.assertEqual(len(caught.faults), 1, caught.faults)

    def test_a_plank_out_of_reach_is_written(self):
        directory, save, b = self.session()
        save.set_block(*self.near((4, 1, 0)), PLANKS)
        save.set_block(*self.near((0, 4, 0)), PLANKS)
        result = self.write(b, self.placed)
        self.assertIn(_BOX_CHECK, checks_made(result))

    def test_a_grown_block_in_reach_is_refused_before_any_write(self):
        """A cell check 9 leaves as it stands, holding what its rule lets
        grow there, is read as the world holds it: leaves grown in the
        lava's reach are refused before anything is written."""
        grown = Circuit(boxed().parts, name="boxed",
                        volume={(1, 3, 1): "clear"},
                        grows={(1, 3, 1): ("minecraft:oak_leaves",)})
        placed = grown.at(*AT)
        directory, save, b = self.session()
        cell = placed.world_cell((1, 3, 1))
        save.set_block(*cell, "minecraft:oak_leaves[persistent=true]")
        self.refused(directory, save, b, placed, Refused,
                     "machine 'boxed' cannot be written: its lava would not "
                     f"stay in its box -- the lava at {self.lava} can set "
                     "fire beside minecraft:oak_leaves",
                     f"at {cell}")

    def test_world_water_over_the_plan_is_refused(self):
        """Over the circuit's glass the world's water does not touch the
        lava; with the glass's cell taken out of the plan it would."""
        directory, save, b = self.session()
        cells = self.placed.world_cells()
        over = self.near((0, 1, 0))
        save.set_block(*over, "minecraft:water[level=0]")
        laid = {cell: state for cell, state in cells.items() if cell != over}
        with self.assertRaises(Refused) as caught:
            b._lava_box_refused(laid, [self.lava], "machine 'boxed'")
        self.assertIn(f"the lava at {self.lava} has water over it",
                      str(caught.exception))

    def test_finish_holds_the_box_again(self):
        directory, save, b = self.session()
        self.write(b, self.placed)
        plank = self.near((0, 3, 0))
        save.set_block(*plank, PLANKS)
        done = b.finish()
        self.assertEqual(len(done.machines), 1, done.machines)
        self.assertTrue(done.machines[0].startswith(
            f"machine 'boxed': the lava at {self.lava} can set fire beside "
            f"minecraft:oak_planks at {plank}"), done.machines)


class GameRuleTests(WriterCase):
    """Check 4 over a circuit penning cows (``max_entity_cramming``, an
    int) and one laying turf (``mob_griefing``, a byte)."""

    def ruled(self, data=None, raw=None):
        directory, save, b = self.session()
        if data is not None or raw is not None:
            rules_file(directory, data=data, raw=raw)
        return directory, save, b

    def said(self, result, rule):
        return [entry for entry in result.unjudged if rule in entry]

    def test_cramming_absent_is_the_default_named(self):
        directory, save, b = self.ruled()
        result = self.write(b, penned().at(*AT))
        self.assertEqual(self.said(result, CRAMMING), [
            f"the world's {CRAMMING}: no data/minecraft/game_rules.dat, so "
            f"the game's default, 24, is taken -- its pen culls where more "
            f"than 24 mobs meet, at random (LivingEntity.pushEntities), which "
            f"nothing here runs"])
        self.assertEqual(self.said(result, GRIEFING), [])
        directory, save, b = self.ruled({"minecraft:keep_inventory":
                                         TagByte(0)})
        result = self.write(b, penned().at(*AT))
        self.assertIn("data/minecraft/game_rules.dat keeps no such rule, so "
                      "the game's default, 24, is taken",
                      self.said(result, CRAMMING)[0])

    def test_cramming_read_as_an_int_is_named(self):
        for value in (24, 10, 1):
            with self.subTest(value=value):
                directory, save, b = self.ruled({CRAMMING: TagInt(value)})
                result = self.write(b, penned().at(*AT))
                self.assertEqual(self.said(result, CRAMMING), [
                    f"the world's {CRAMMING} is {value}, read from "
                    f"data/minecraft/game_rules.dat -- its pen culls where "
                    f"more than {value} mobs meet, at random "
                    f"(LivingEntity.pushEntities), which nothing here runs"])

    def test_cramming_at_0_or_below_is_refused(self):
        for value in (0, -3):
            with self.subTest(value=value):
                directory, save, b = self.ruled({CRAMMING: TagInt(value)})
                self.refused(directory, save, b, penned().at(*AT), Refused,
                             f"machine 'pen' cannot be written: the world's "
                             f"{CRAMMING} is {value}, so no mob is ever "
                             f"crammed")

    def test_cramming_damaged_is_refused(self):
        for data, raw, said in (
                ({CRAMMING: TagByte(24)}, None, "is 24b, no int"),
                (None, b"no rules here", "does not read"),
                (None, b"\x1f\x8b\x08\x00cut short", "does not read")):
            with self.subTest(said=said):
                directory, save, b = self.ruled(data, raw)
                self.refused(directory, save, b, penned().at(*AT), Refused,
                             "machine 'pen' cannot be written: "
                             "data/minecraft/game_rules.dat", said)

    def test_data_that_is_no_compound_is_refused(self):
        import gzip
        from heaton_voxel import nbt
        raw = gzip.compress(nbt.encode(TagCompound(
            {"data": TagInt(1), "DataVersion": TagInt(5141)})))
        directory, save, b = self.ruled(raw=raw)
        self.refused(directory, save, b, penned().at(*AT), Refused,
                     "machine 'pen' cannot be written: "
                     "data/minecraft/game_rules.dat's data is no compound, "
                     f"so the world's {CRAMMING}")

    def test_griefing_absent_on_and_off(self):
        directory, save, b = self.ruled()
        result = self.write(b, boxed().at(*AT))
        self.assertEqual(self.said(result, GRIEFING), [
            f"the world's {GRIEFING}: no data/minecraft/game_rules.dat, so "
            f"the game's default, on, is taken -- a sheep's bite turns its "
            f"turf to dirt (EatBlockGoal), which nothing here runs"])
        self.assertEqual(self.said(result, CRAMMING), [])
        directory, save, b = self.ruled({GRIEFING: TagByte(1)})
        result = self.write(b, boxed().at(*AT))
        self.assertEqual(self.said(result, GRIEFING), [
            f"the world's {GRIEFING} is on, read from "
            f"data/minecraft/game_rules.dat -- a sheep's bite turns its turf "
            f"to dirt (EatBlockGoal), which nothing here runs"])
        directory, save, b = self.ruled({GRIEFING: TagByte(0)})
        self.refused(directory, save, b, boxed().at(*AT), Refused,
                     f"machine 'boxed' cannot be written: the world's "
                     f"{GRIEFING} is off, so a sheep's bite never turns its "
                     f"turf to dirt")

    def test_griefing_damaged_is_refused(self):
        for data, raw, said in (
                ({GRIEFING: TagInt(1)}, None, "is 1, no byte"),
                (None, b"no rules here", "does not read")):
            with self.subTest(said=said):
                directory, save, b = self.ruled(data, raw)
                self.refused(directory, save, b, boxed().at(*AT), Refused,
                             "machine 'boxed' cannot be written: "
                             "data/minecraft/game_rules.dat", said, GRIEFING)

    def test_both_read_where_both_are_asked(self):
        refusals, said = _herd_rules("/nonexistent-world", cramming=True,
                                     griefing=True)
        self.assertEqual(refusals, [])
        self.assertEqual([CRAMMING in said[0], GRIEFING in said[1]],
                         [True, True])

    def test_a_circuit_with_neither_reads_no_rules(self):
        directory, save, b = self.ruled(raw=b"no rules here")
        result = self.write(b, bin_circuit(hopper=True).at(*AT), dig=True)
        self.assertEqual(self.said(result, "game_rules"), [])


class PenTests(WriterCase):
    """Animals in a pen of their kind: left, counted, never held."""

    def setUp(self):
        super().setUp()
        self.placed = penned().at(*AT)
        self.pens = sorted(self.placed.world_pens())

    def stand(self, save, kind, cell):
        self.assertTrue(save.spawn_entity(kind, cell[0] + 0.5, float(cell[1]),
                                          cell[2] + 0.5))

    def test_cows_in_the_pen_are_left_and_counted(self):
        directory, save, b = self.session()
        for cell in self.pens:
            self.stand(save, COW, cell)
        result = self.write(b, self.placed)
        self.assertEqual(result.livestock, 2)
        self.assertEqual((result.entities, result.entities_already), (0, 0))
        self.assertIn("livestock, left as they stand: 2 animals in its pens",
                      result.describe().splitlines())
        self.assertIn(_PENS_ASPECT, result.unjudged)
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        self.assertEqual(self.placed.verify(save, at_rest=True), [])
        self.assertEqual(len(save.entities_in(self.pens[0], self.pens[-1])
                             .entities), 2)

    def test_an_empty_pen_counts_none_and_says_nothing(self):
        directory, save, b = self.session()
        result = self.write(b, self.placed)
        self.assertEqual(result.livestock, 0)
        self.assertFalse([line for line in result.describe().splitlines()
                          if line.startswith("livestock")])

    def test_a_cow_come_after_the_write_is_no_fault(self):
        directory, save, b = self.session()
        self.write(b, self.placed)
        self.stand(save, COW, self.pens[-1])
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        self.assertEqual(self.placed.verify(save, at_rest=True), [])

    def test_any_other_entity_is_still_refused(self):
        hopper = (AT[0], AT[1] + 1, AT[2])
        for kind, cell in ((ZOMBIE, self.pens[0]), (CHICKEN, self.pens[0]),
                           (COW, hopper)):
            with self.subTest(kind=kind, cell=cell):
                directory, save, b = self.session()
                self.stand(save, kind, cell)
                self.refused(directory, save, b, self.placed, Refused,
                             f"a {kind} stands at ({cell[0] + 0.5}, "
                             f"{cell[1]}, {cell[2] + 0.5}), in the "
                             f"machine's claim: nothing here removes an "
                             f"entity")

    def test_a_stocked_cramming_pen_at_static_is_sent_to_the_run_verdict(
            self):
        # The cramming pen's cows stand over its hopper, which its items
        # net's routes read as a container entity they cannot judge: at
        # proof="static" a pen laid again over its stock is refused, and
        # the refusal says it goes on the game's verdict. The pen holds no
        # dust, so its verdict covers every site, and proof="static" is a
        # floor, not a level: in a 26.4.1 world the pen is found at `run`
        # whatever proof= says. A world 26.4 last saved is older than the
        # verdicts, so the proof found there is static (reason
        # older_world), which is what the refusal is asked of.
        placed = CrammingPen().at(*AT)
        directory, save = self.scene(5136)
        b = Builder(save)
        self.assertEqual(self.write(b, placed).proof.level, "static")
        for cell in sorted(placed.world_pens())[1:]:
            self.stand(save, COW, cell)
        self.refused(directory, save, Builder(save), placed, Refused,
                     "Its pens hold 2 animals",
                     "a pen laid again over its stock is written on the "
                     "game's verdict alone -- at the default proof=, never "
                     "proof='static'")

    def test_the_stock_words_need_stock_and_an_untrusted_proof(self):
        check = SignalCheck((), ("net drops: (0, 0, 0): not said",), ())
        static = SimpleNamespace(level="static")
        for stocked in (0, 2):
            with self.subTest(stocked=stocked):
                with self.assertRaises(Refused) as caught:
                    Builder._signal_refused(check, static, "machine 'pen'",
                                            stocked=stocked)
                said = "over its stock" in str(caught.exception)
                self.assertEqual(said, bool(stocked))
        self.assertEqual(
            Builder._signal_refused(check, SimpleNamespace(level="run"),
                                    "machine 'pen'", stocked=2),
            list(check.unjudged))

    def test_a_stranger_after_the_write_is_still_a_fault(self):
        directory, save, b = self.session()
        self.write(b, self.placed)
        self.stand(save, ZOMBIE, self.pens[0])
        done = b.finish()
        # A stranger in the claim, and one over the hopper the machine's
        # items reach: a cow there is the pen's own, a zombie no one's.
        self.assertEqual(len(done.machines), 2, done.machines)
        self.assertIn("minecraft:zombie stands in the machine's claim",
                      done.machines[0])
        self.assertIn("which the machine does not own, stands within a "
                      "block of", done.machines[1])
        self.assertTrue(self.placed.verify(save, at_rest=True))


class TurfTests(WriterCase):
    """A turf found dirt is at rest, and laid again as grass."""

    def setUp(self):
        super().setUp()
        self.placed = boxed().at(*AT)
        (self.turf,) = [self.placed.world_cell(part.at)
                        for part in self.placed.parts if part.kind == "turf"]

    def test_bitten_it_is_at_rest_and_laid_again(self):
        directory, save, b = self.session()
        self.write(b, self.placed)
        save.set_block(*self.turf, DIRT)
        done = b.finish()
        line = f"bitten: {self.turf} is dirt, where its rule lays grass"
        self.assertEqual(done.machines, [])
        self.assertEqual(done.machines_not_at_rest,
                         [f"machine 'boxed': not at rest: {line}"])
        self.assertEqual(self.placed.verify(save, at_rest=True), [line])
        self.assertEqual(self.placed.verify(save), [])
        save.save()
        save = MinecraftSave.load(directory)
        again = Builder(save)
        result = self.write(again, self.placed)
        self.assertEqual(result.written, 1)
        self.assertEqual(result.removed, {})
        self.assertEqual(save.get_block(*self.turf).name,
                         "minecraft:grass_block")
        self.assertEqual(again.finish().machines_not_at_rest, [])

    def test_a_schematic_with_intent_knows_its_turf_and_one_without_not(self):
        """Read back from its schematic with intent, a circuit knows its
        turf, so dirt there is at rest; read with ``intent=False``, as a
        circuit read off a world is, the grass is a plain block and dirt
        there is a fault."""
        directory, save, b = self.session()
        self.write(b, self.placed)
        save.set_block(*self.turf, DIRT)
        schematic = boxed().to_schematic(machine_scene.NEWEST)
        line = f"bitten: {self.turf} is dirt, where its rule lays grass"
        known = Circuit.from_schematic(schematic).at(*AT)
        self.assertIn(self.turf, [known.world_cell(part.at)
                                  for part in known.parts
                                  if part.kind == "turf"])
        self.assertEqual(known.verify(save, at_rest=True), [line])
        self.assertEqual(known.verify(save), [])
        plain = Circuit.from_schematic(schematic, intent=False,
                                       name="plain").at(*AT)
        self.assertEqual([part for part in plain.parts
                          if part.kind == "turf"], [])
        said = plain.verify(save)
        self.assertEqual(len(said), 1, said)
        self.assertIn(f"{self.turf}: holds {DIRT}", said[0])

    def test_another_block_there_is_still_a_fault(self):
        directory, save, b = self.session()
        self.write(b, self.placed)
        save.set_block(*self.turf, "minecraft:cobblestone")
        done = b.finish()
        self.assertEqual(len(done.machines), 1, done.machines)
        self.assertIn(f"{self.turf} holds minecraft:cobblestone",
                      done.machines[0])


class BinTests(WriterCase):
    """What a bin's cart holds is play; a chest cart on one rail is a
    track as any is, and what it holds is still compared."""

    def gathered(self, made):
        """``(directory, save, placed, cart)``: ``made`` written at
        :data:`AT`, saved, its cart then given 3 wheat, as the game leaves
        a cart that has gathered, and read back."""
        placed = made.at(*AT)
        directory, save, b = self.session()
        self.write(b, placed, dig=True)
        save.save()
        save = MinecraftSave.load(directory)
        (track,) = placed.world_tracks()
        cart = stored(save, track.cart)
        cart["Items"] = TagList([TagCompound({
            "Slot": TagByte(0), "id": TagString("minecraft:wheat"),
            "count": TagInt(3)})], element_type=TAG_COMPOUND)
        save.save()
        return directory, MinecraftSave.load(directory), placed, track.cart

    def test_a_bins_harvest_is_play(self):
        made = bin_circuit(hopper=True)
        self.assertTrue(made.bins)
        directory, save, placed, cart = self.gathered(made)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        b = Builder(save)
        result = self.write(b, placed, dig=True)
        self.assertEqual((result.written, result.entities,
                          result.entities_already), (0, 0, 1))
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))

    def test_a_bin_names_no_cart_a_player_rode(self):
        # A bin's cart is a hopper cart, which nobody rides, so the line
        # about a cart a player logged out riding is not said of it.
        made = bin_circuit(hopper=True)
        placed = made.at(*AT)
        directory, save, b = self.session()
        result = self.write(b, placed, dig=True)
        self.assertEqual(len(placed.world_tracks()), 1)
        self.assertNotIn(_LOGGED_OUT_ASPECT, result.unjudged)

    def test_a_chest_cart_on_one_rail_is_still_compared(self):
        made = bin_circuit("chest", over=None)
        self.assertFalse(made.bins)
        directory, save, placed, cart = self.gathered(made)
        complaints = placed.verify(save, at_rest=True)
        self.assertEqual(len(complaints), 1, complaints)
        self.assertIn(f"{cart}: the minecraft:chest_minecart there is",
                      complaints[0])


if __name__ == "__main__":
    unittest.main()
