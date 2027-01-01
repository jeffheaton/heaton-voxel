"""Tests for the example that lays the later track's group 18, the arithmetic
unit: ``examples/alu.py``.

It is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite, the
protected ring, the name guards, the take-out and the exit status are that
example's and held there; what is held here is what it adds, over
``tests/machine_scene.py``'s 26.4.1 stone scene at (8, 8):

* what it hands ``lay``: the rule at its width and casing, the writer's
  default proof on stone and ``"static"`` on any other casing, the rule's own
  doorstep, and no mirrored hand;
* 2 bits on andesite, at ``static``, said in the first line, laid and read
  back from the disk; 3 bits on stone at ``run`` and 5 at ``tiled``, laid
  too, and 8 bits, the default, as a dry run alone, since one session of it
  takes six seconds and more;
* a second session over a unit writing nothing, with ``--y`` the low corner of
  the box and with none, since the column ``--at`` names holds no cell of the
  unit and its ground is still the floor; and one that would lay a unit into
  the first refused in the session's own words, with ``--y`` or without --
  another width, turn or casing, or a floor that is not the ground -- where
  the writer's own refusal offers ``overwrite=True`` or it would lay the
  casing again; while a unit behind the first, facing away, is laid;
* a second session over a unit somebody has used refused in its own words,
  each lever to turn back named, where the writer would blame the wiring;
* each line it says of the controls, in every facing: the levers by world
  cells, each lower one used from in front of its upper one, and the function
  levers ``sub``, ``and``, ``xor``, ``carry`` from the numbers outward;
* ``--bits`` from 1 to ``Alu.MOST``, and its passage held before a save.
"""

from __future__ import annotations

import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import alu  # noqa: E402

from heaton_voxel.craft.build.machines.alu import Alu  # noqa: E402
from heaton_voxel.craft.geometry import COMPASS, Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import FLOOR, regions  # noqa: E402
from tests.test_group16_examples import DRY, _SessionCase  # noqa: E402

STONE, ANDESITE = "minecraft:stone", "minecraft:andesite"

#: The session every test here lays: 2 bits on andesite, which the writer's
#: static checks judge, whatever the game has run.
STATIC_ARGV = ("--at", 8, 8, "--bits", 2, "--casing", ANDESITE)

#: How the proof line of each begins: a width the game ran, one it did not.
RUN = ("proof: run, 26.4.1: the game ran this exact layout facing south, at "
       "every site alike")
TILED = ("proof: tiled, 26.4.1: the game ran this tiling facing south at 1, "
         "2 and 3 units, at every site alike")

#: The function levers as they stand, from the numbers outward.
ORDER = ("sub", "and", "xor", "carry")

#: The player's right hand, standing in front of a unit that faces each way.
RIGHT = {"south": "east", "west": "south", "north": "west", "east": "north"}


def placed(rule, facing="south"):
    return rule.turned(Frame((8, FLOOR, 8), facing))


class _AluCase(_SessionCase):
    example = alu

    #: The scene with the static session saved in it, once a process.
    _laid = None

    #: The scene with chunks (3..5, -1..2) beside it, once a process.
    _wide = None

    def wide(self) -> str:
        """A fresh copy of the scene with three more columns of chunks east
        of it, blocks 48..95 on x, of the same stone: room for a unit of 4
        bits or more, whose writer reads every chunk beside it."""
        if _AluCase._wide is None:
            directory, save = self.scene()
            low, high = (48, 0, -16), (95, 0, 47)
            save.create_chunks(low, high)
            save.fill((48, machine_scene.BOTTOM, -16), (95, FLOOR, 47), STONE)
            save.rebuild_heightmaps(low, high)
            save.save()
            _AluCase._wide = machine_scene._listing(directory)
        return self.made(_AluCase._wide)

    def laid(self) -> tuple:
        """``(a fresh copy of the scene with the unit laid in it, what its
        session said)``."""
        if _AluCase._laid is None:
            directory, _ = self.scene()
            code, said, err = self.main(directory, *STATIC_ARGV, "--write")
            self.assertEqual((code, err), (0, ""), said)
            self.assertSaved(directory, said, "alu")
            _AluCase._laid = machine_scene._listing(directory), said
        listing, said = _AluCase._laid
        return self.made(listing), said


class HandedOnTests(_AluCase):
    def handed(self, *argv) -> tuple:
        """What ``main(argv)`` hands ``lay``: the rule it makes, and every
        keyword."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((rule().rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(alu, "lay", recorded):
            code, _, err = self.main("a world", "--at", 3, 4, *argv)
        self.assertEqual((code, err), (0, ""))
        (call,) = calls
        return call

    def test_by_default_eight_bits_on_stone_at_the_writers_proof(self):
        rule, x, z, keywords = self.handed()
        self.assertEqual((rule, x, z), (Alu(8, STONE), 3, 4))
        self.assertIsNone(keywords["proof"])
        self.assertFalse(keywords["write"])
        self.assertEqual((keywords["label"], keywords["name"]),
                         ("alu", "alu"))
        self.assertNotIn("mirrored", keywords)

    def test_every_width_to_the_most(self):
        for bits in range(1, Alu.MOST + 1):
            with self.subTest(bits=bits):
                rule, *_, keywords = self.handed("--bits", bits)
                self.assertEqual(rule, Alu(bits))
                self.assertEqual(keywords["doorstep"](placed(rule)),
                                 rule.doorstep)
                self.assertIsNone(keywords["proof"])

    def test_another_casing_is_static(self):
        rule, *_, keywords = self.handed("--casing", ANDESITE)
        self.assertEqual(rule, Alu(8, ANDESITE))
        self.assertEqual(keywords["proof"], "static")


class SessionTests(_AluCase):
    def test_two_bits_on_andesite_is_static_and_said(self):
        directory, said = self.laid()
        first = said.splitlines()[0]
        self.assertTrue(first.startswith(
            f"alu at ((8, {FLOOR}, 8), (31, {FLOOR + 5}, 23)), facing south, "
            f"on {ANDESITE}: "), first)
        self.assertTrue(first.endswith("; " + alu.STATIC), first)
        self.assertEqual(said.count(alu.STATIC), 1)
        self.assertIn("proof: static, 26.4.1: ", said)
        rule = Alu(2, ANDESITE)
        self.assertIn("\n" + alu.use(placed(rule), rule) + "\n", said)
        back = MinecraftSave.load(directory)
        self.assertEqual(placed(rule).verify(back, at_rest=True), [])

    def assertLaid(self, directory, said, rule, proof):
        """A session that saved ``rule`` at (8, 8) at ``proof``, its first
        line and its use as they should be, the unit at rest on the disk."""
        top = 8 + 7 * rule.bits + 9
        self.assertEqual(said.splitlines()[0], (
            f"alu at ((8, {FLOOR}, 8), ({top}, {FLOOR + 5}, 23)), facing "
            f"south, on {STONE}: hash class 1; it holds no dust and no "
            f"piston, so a verdict of it covers every site"))
        self.assertIn("\n" + proof, said)
        self.assertIn("\n" + alu.use(placed(rule), rule) + "\n", said)
        self.assertIn(" 1 machines checked again: 0 faults, 0 not judged>",
                      said)
        self.assertSaved(directory, said, "alu")
        back = MinecraftSave.load(directory)
        self.assertEqual(placed(rule).verify(back, at_rest=True), [])

    def test_three_bits_on_stone_are_written_at_run(self):
        directory = self.wide()
        code, said, err = self.main(directory, "--at", 8, 8, "--bits", 3,
                                    "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertLaid(directory, said, Alu(3), RUN)

    def test_five_bits_are_tiled(self):
        directory = self.wide()
        code, said, err = self.main(directory, "--at", 8, 8, "--bits", 5,
                                    "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertLaid(directory, said, Alu(5), TILED)
        self.assertIn("; this count, 5, did not run\n", said)

    def test_eight_bits_by_default_dry(self):
        directory = self.wide()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", 8, 8)
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("\n" + RUN, said)
        self.assertIn(f"at (8, {FLOOR}, 8)..(73, {FLOOR + 5}, 23), facing "
                      f"south: 1780 written, 187 already standing, 0 "
                      f"cleared", said)
        self.assertEqual(said.splitlines()[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_dry_run_writes_nothing(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, *STATIC_ARGV)
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_second_session_writes_nothing(self):
        """With ``--y`` the low corner of the box the first line printed, and
        with none: the ground at ``--at`` is the floor still."""
        for name, argv in (("named", ("--y", FLOOR)), ("unnamed", ())):
            with self.subTest(name):
                directory, _ = self.laid()
                before = regions(directory)
                code, said, err = self.main(directory, *STATIC_ARGV, *argv,
                                            "--name", name, "--write")
                self.assertEqual((code, err), (0, ""), said)
                self.assertIn(": 0 written, 587 already standing, ", said)
                self.assertIn("the session changed 0 blocks", said)
                self.assertSaved(directory, said, name)
                self.assertLeftAsFound(directory, before)

    def used(self, *ports) -> tuple:
        """``(the laid scene with each lever of ``ports`` thrown from how it
        was laid, {port: its world cell})``."""
        directory, _ = self.laid()
        save, rule = MinecraftSave.load(directory), Alu(2, ANDESITE)
        at, cells = placed(rule), {}
        for port in ports:
            cells[port] = cell = at.world_cell(rule.levers[port])
            lever = save.get_block(*cell)
            on = lever.properties["powered"] == "true"
            self.assertEqual(on, port in ("carry", "xor"))
            save.set_block(*cell, lever.with_properties(
                powered="false" if on else "true"))
        save.save()
        return directory, cells

    def test_a_second_session_over_a_unit_in_use_is_refused(self):
        """One number lever left on, which the writer would call a net that
        is not wired, one it would pass, a function lever off, and several:
        each refused in the session's own words, with ``--y`` and without,
        before its worksite is opened."""
        for ports, words in (
                (("a1",), "turn a1 at {a1} off, wait "),
                (("a0",), "turn a0 at {a0} off, wait "),
                (("carry",), "turn carry at {carry} on, wait "),
                (("a0", "b1", "sub", "xor"),
                 "turn a0 at {a0} off, b1 at {b1} off, sub at {sub} off, xor "
                 "at {xor} on, wait ")):
            directory, cells = self.used(*ports)
            for y in ((), ("--y", FLOOR)):
                with self.subTest(ports=ports, y=y):
                    err = self.assertRefused(
                        directory,
                        "error: the arithmetic unit that stands at --at has "
                        "been used: a second session must find its levers as "
                        "they were laid, carry and xor alone on, ",
                        "; that is no fault of the unit's -- in the game ",
                        words.format(**cells)
                        + f"{Alu.settle(2)} game ticks, 5 seconds, leave the "
                          f"world and run this again. Nothing was written",
                        argv=(*STATIC_ARGV, *y, "--name", "again"))
                    self.assertNotIn("wired", err)
                    self.assertFalse(os.path.exists(os.path.join(
                        directory, "worksites", "again")))

    def test_a_second_session_that_asks_for_another_is_refused(self):
        """With ``--y`` and without, in the session's own words, nothing
        opened and nothing written: another width or another turn of the unit
        that stands, or its own on another casing, the default among them."""
        directory, _ = self.laid()
        for argv in (("--bits", 1, "--casing", ANDESITE),
                     ("--bits", 2, "--casing", ANDESITE, "--facing", "west"),
                     ("--bits", 2, "--casing", "minecraft:diorite"),
                     ("--bits", 2)):
            for y in ((), ("--y", FLOOR), ("--y", FLOOR + 1)):
                with self.subTest(argv=argv, y=y):
                    err = self.assertRefused(
                        directory, *self.before(FLOOR),
                        argv=("--at", 8, 8, *argv, *y, "--name", "again"))
                    self.assertNotIn("overwrite", err)
                    self.assertFalse(os.path.exists(os.path.join(
                        directory, "worksites", "again")))

    def test_a_unit_that_shares_no_cell_with_it_is_the_writers_with_y(self):
        """One behind it, facing away, from the same ``--at``: handed on and
        written where ``--y`` is named, refused where it is not."""
        directory, save = self.scene()
        rule = Alu(1, ANDESITE)
        for cell, state in rule.turned(
                Frame((24, FLOOR, 24), "south")).world_cells().items():
            save.set_block(*cell, state)
        save.rebuild_heightmaps((-16, 0, -16), (47, 0, 47))
        save.save()
        argv = ("--at", 24, 24, "--bits", 1, "--casing", ANDESITE,
                "--facing", "north")
        self.assertRefused(directory, "1 bit wide, facing south, on "
                           f"{ANDESITE}, its floor at y {FLOOR}; ", argv=argv)
        code, said, err = self.main(directory, *argv, "--y", FLOOR)
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[-1], DRY)

    @staticmethod
    def before(floor) -> tuple:
        """What refuses a session that would lay another unit into
        :data:`STATIC_ARGV`'s on ``floor``."""
        return ("error: an arithmetic unit laid before stands at --at, 2 "
                f"bits wide, facing south, on {ANDESITE}, its floor at y "
                f"{floor}; to lay it over itself name --y {floor} --bits 2 "
                f"--facing south --casing {ANDESITE}, under a --name no "
                "session over it has used; for another unit name another "
                "--at. Nothing was written",)

    def test_a_unit_whose_floor_is_not_the_ground_is_refused_without_y(self):
        """Laid in a pit with ``--y``, its column left standing: with none the
        ground is the pit's rim, and with the ``--y`` the refusal names
        nothing is written."""
        directory, save = self.scene()
        floor = FLOOR - 3
        save.fill((9, floor + 1, 8), (40, FLOOR, 30), "minecraft:air")
        save.rebuild_heightmaps((-16, 0, -16), (47, 0, 47))
        save.save()
        code, said, err = self.main(directory, *STATIC_ARGV, "--y", floor,
                                    "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertRefused(directory, *self.before(floor),
                           argv=(*STATIC_ARGV, "--name", "again"))
        code, said, err = self.main(directory, *STATIC_ARGV, "--y", floor,
                                    "--name", "again", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(": 0 written, 587 already standing, ", said)

    def test_a_width_it_is_not_built_at_is_refused(self):
        directory, _ = self.scene()
        for bits in (0, Alu.MOST + 1):
            with self.subTest(bits=bits):
                self.assertRefused(
                    directory, f"built 1 to {Alu.MOST} bits wide, not {bits}",
                    argv=("--at", 8, 8, "--bits", bits))

    def test_a_walk_that_does_not_hold_is_refused_before_a_save(self):
        directory, _ = self.scene()
        with mock.patch.object(Alu, "passage", autospec=True,
                               return_value=["nobody walks to a1"]) as walk:
            self.assertRefused(
                directory, "the walk to its levers does not hold: nobody "
                "walks to a1. Nothing was written", argv=STATIC_ARGV,
                first=True)
        self.assertEqual(walk.call_count, 1)


class LaidBeforeTests(_AluCase):
    def test_it_finds_a_unit_at_any_width_turn_and_floor(self):
        """None on bare ground and none of a unit at another column; and a
        unit asked for from its own floor, from any within REACH of it and
        from another turn, in its own frame, at its own width and on its
        own casing, a turned one among them."""
        _, save = self.scene()
        at = (16, FLOOR, 16)
        self.assertIsNone(alu.laid_before(save, Frame(at, "south")))
        for bits, facing, casing in (
                (1, "south", STONE), (2, "west", ANDESITE),
                (3, "north", ANDESITE),
                (1, "east", "minecraft:polished_basalt[axis=x]")):
            there = Frame(at, facing)
            rule = Alu(bits, casing)
            cells = rule.turned(there).world_cells()
            for cell, state in cells.items():
                save.set_block(*cell, state)
            for asked in (there, Frame((16, FLOOR + alu.REACH, 16), facing),
                          Frame((16, FLOOR - alu.REACH, 16), "south"),
                          Frame((16, FLOOR + 3, 16), "west")):
                with self.subTest(bits=bits, facing=facing, asked=asked):
                    self.assertEqual(alu.laid_before(save, asked),
                                     (there, bits, rule.casing))
            self.assertIsNone(alu.laid_before(
                save, Frame((16, FLOOR + alu.REACH + 1, 16), facing)))
            self.assertIsNone(alu.laid_before(
                save, Frame((17, FLOOR, 16), facing)))
            for cell in cells:
                save.set_block(*cell, "minecraft:air")

    def test_a_lever_that_moved_is_named_in_any_turn(self):
        """None as laid, in any facing, which is what LAID_ON says; then the
        one thrown, by its world cell; and a lever that is gone is not
        one that moved."""
        _, save = self.scene()
        rule = Alu(1, ANDESITE)
        for facing in COMPASS:
            at = rule.turned(Frame((16, FLOOR, 16), facing))
            cells = at.world_cells()
            for cell, state in cells.items():
                save.set_block(*cell, state)
            with self.subTest(facing=facing):
                self.assertEqual(alu.moved_levers(save, at, rule), [])
                b0, xor = (at.world_cell(rule.levers[port])
                           for port in ("b0", "xor"))
                save.set_block(*b0, save.get_block(*b0).with_properties(
                    powered="true"))
                self.assertEqual(alu.moved_levers(save, at, rule),
                                 [("b0", b0, True)])
                save.set_block(*xor, "minecraft:air")
                self.assertEqual(alu.moved_levers(save, at, rule),
                                 [("b0", b0, True)])
            for cell in cells:
                save.set_block(*cell, "minecraft:air")

    def test_the_casing_is_what_most_of_its_cells_hold(self):
        """A block somebody put in one casing cell is not the casing; and
        every width has each cell it is read from."""
        cells = alu._casing_cells()
        self.assertGreater(len(cells), 100)
        for bits in range(1, Alu.MOST + 1):
            self.assertLessEqual(set(cells), set(Alu(bits).circuit().roles))
        _, save = self.scene()
        there, rule = Frame((8, FLOOR, 8), "west"), Alu(2, ANDESITE)
        at = rule.turned(there)
        for cell, state in at.world_cells().items():
            save.set_block(*cell, state)
        for cell in cells[:10]:
            save.set_block(*at.world_cell(cell), "minecraft:oak_planks")
        self.assertEqual(alu.laid_before(save, there),
                         (there, 2, rule.casing))

    def test_the_column_at_names_holds_no_cell_of_any_unit(self):
        """What lets a second session leave ``--y`` out."""
        for bits in range(1, Alu.MOST + 1):
            self.assertEqual([cell for cell in placed(Alu(bits)).world_cells()
                              if (cell[0], cell[2]) == (8, 8)], [])


class UseTests(_AluCase):
    def lines(self, rule, facing="south", **named) -> tuple:
        at = placed(rule, facing)
        return at, alu.use(at, rule, **named).splitlines()

    def test_the_function_levers_from_the_numbers_outward(self):
        """In every facing: in the order they stand, each further from bit 0's
        lever than the one before, toward the side bit 0 is on."""
        rule = Alu(3)
        for facing in COMPASS:
            with self.subTest(facing=facing):
                at, lines = self.lines(rule, facing)
                right = RIGHT[facing]
                (line,) = [line for line in lines
                           if line.startswith("the function levers")]
                levers = {name: at.world_cell(cell)
                          for name, cell in rule.levers.items()}
                self.assertEqual(line, (
                    f"the function levers, from the numbers outward, "
                    f"{right}ward: " + "; ".join(
                        f"{name} at {levers[name]}, standing on "
                        f"{at.world_cell(rule.stands[name])}"
                        for name in ORDER)))
                x, _, z = levers["a0"]
                away = [abs(levers[name][0] - x) if right in ("east", "west")
                        else abs(levers[name][2] - z) for name in ORDER]
                self.assertEqual(away, sorted(set(away)))

    def test_each_lower_lever_is_used_from_in_front_of_its_upper_one(self):
        rule = Alu(3)
        at, lines = self.lines(rule)
        (line,) = [line for line in lines
                   if line.startswith("each lower lever")]
        self.assertIn("belongs with the upper one to its left, and both are "
                      "used from the floor block in front of the upper one",
                      line)
        for bit in range(3):
            self.assertEqual(rule.stands[f"a{bit}"], rule.stands[f"b{bit}"])
            (ax, _, _), (bx, _, _) = (
                at.world_cell(rule.levers[f"{name}{bit}"]) for name in "ab")
            self.assertGreater(bx, ax)
            stand = at.world_cell(rule.stands[f"a{bit}"])
            self.assertEqual(stand[0], ax)
            self.assertIn(f"a{bit} and b{bit} from {stand}", line)

    def test_the_rows_and_the_lamps_by_world_cells(self):
        rule = Alu(2)
        at, lines = self.lines(rule)

        def cells(kind, name):
            return "; ".join(f"{name}{bit} at "
                             f"{at.world_cell(kind[f'{name}{bit}'])} is "
                             f"{1 << bit}" for bit in (1, 0))

        self.assertEqual(lines[:3], [
            "it is laid adding, with the carry and xor levers on",
            f"the upper levers, the first number, bit 0 at the east end: "
            f"{cells(rule.levers, 'a')}",
            f"the lower levers, the second number, bit 0 at the east end: "
            f"{cells(rule.levers, 'b')}"])
        self.assertIn(
            f"the lamps, over the upper levers: {cells(rule.lamps, 'r')}; the "
            f"carry lamp at {at.world_cell(rule.lamps['carry'])}, and the "
            f"zero lamp under it at {at.world_cell(rule.lamps['zero'])}",
            lines)
        said = rule.describe().splitlines()
        self.assertEqual([line for line in lines if line in said], said)

    def test_what_a_second_session_names(self):
        at, lines = self.lines(Alu(8), name="sums")
        self.assertEqual(lines[-1], (
            f"a second session over this unit names the same --at, --y "
            f"{FLOOR}, its floor the low corner of the box the first line "
            f"printed, and another --name -- sums-again, say -- since under "
            f"sums it finds its own saved build as drift and is refused -- "
            f"and first turn its levers back as they were laid, carry and "
            f"xor alone on, and wait for the lamps"))
        self.assertEqual(at.box()[0][1], FLOOR)
        _, lines = self.lines(Alu(2, ANDESITE), "west")
        self.assertIn(f"--y {FLOOR} --bits 2 --facing west --casing "
                      f"{ANDESITE}, its floor", lines[-1])


if __name__ == "__main__":
    unittest.main()
