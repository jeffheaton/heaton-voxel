"""Group 18's segment S5: ``--make-alu``.

``--make-alu DIR`` makes the ALUs' world -- the arithmetic unit 8 bits wide at
``run`` and 5 bits wide at ``tiled``, in air, each laid adding -- and prints
the ``--seeded`` command that sets each to its sums, differences and bitwise
answers and back, every lever of a setting thrown in one tick, and reads every
lamp the rule's own settle after. It asks nothing the bench had not.

What the lamps should show is written here as numbers, worked out by hand and
never read off the rule. Nothing here starts the game: the installed game is
patched to the shipped table's, every launch is refused, and a run is answered
by a canned protocol-1 result -- but for ``VendoredAluTests``, whose oracle is
``fixtures/machines/seeded/alu.json``, what the game gave, red by name
wherever that file is not there.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, logic, proven  # noqa: E402
from heaton_voxel.craft.build.machines.alu import Alu  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.test_group14_seeded import (  # noqa: E402
    _printed, _quiet_main, _shot, bm)

#: The width of each machine and the proof it is written at, by label.
MACHINES = {"alu of 8": (8, "run"), "alu of 5": (5, "tiled")}
#: The ticks each waits before a read.
WAITS = {"alu of 8": 132, "alu of 5": 108}
#: What each is set to in turn, ``(read, function levers on, a, b, answer,
#: carry, zero)``, the last its rest: by hand, never off the rule.
ASKED = {
    "alu of 8": (
        ("alu8_1", "carry xor", 100, 55, 155, False, False),
        ("alu8_2", "carry xor", 255, 1, 0, True, True),
        ("alu8_3", "sub carry xor", 0, 1, 255, False, False),
        ("alu8_4", "and", 170, 85, 0, False, True),
        ("alu8_5", "and xor", 170, 85, 255, False, False),
        ("alu8_6", "xor", 170, 85, 255, False, False),
        ("alu8_7", "carry xor", 0, 0, 0, False, True)),
    "alu of 5": (
        ("alu5_1", "carry xor", 31, 1, 0, True, True),
        ("alu5_2", "sub carry xor", 0, 1, 31, False, False),
        ("alu5_3", "xor", 21, 10, 31, False, False),
        ("alu5_4", "carry xor", 0, 0, 0, False, True))}
#: The run's reads in order.
READS = ("first", *(row[0] for rows in ASKED.values() for row in rows), "last")
#: The game's own record of the run.
RESULT = os.path.join(_ROOT, *bm.ALU_VENDOR.split("/"))

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``{"scratch", "world", "made", "out", "code", "replays"}``: the ALUs'
    world made once a process by ``--make-alu`` in a scratch directory,
    ``made`` what :func:`bm.alu_world` gave and ``replays`` every script
    ``logic.turnoffs`` was handed on the way, with what it counted."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-alu-")
        world = os.path.join(scratch, "world")
        given, replays = {}, []
        real, replay = bm.alu_world, logic.turnoffs

        def making(directory):
            found = real(directory)
            given.update(found)
            return found

        def replaying(circuit, script):
            found = replay(circuit, script)
            replays.append((circuit, script, found))
            return found

        with mock.patch.object(bm, "alu_world", side_effect=making), \
                mock.patch.object(logic, "turnoffs", side_effect=replaying):
            code, out, err = _quiet_main(["--make-alu", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err,
                     code=code, replays=replays)
    return _MADE


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _lamp(lit) -> str:
    return f"minecraft:redstone_lamp[lit={'true' if lit else 'false'}]"


def _wanted(label) -> dict:
    """``{read: {lamp name: lit}}`` of :data:`ASKED`."""
    bits = MACHINES[label][0]
    return {read: {**{f"r{bit}": bool(answer >> bit & 1) for bit in range(bits)},
                   "carry": carry, "zero": zero}
            for read, _, _, _, answer, carry, zero in ASKED[label]}


class AluCase(unittest.TestCase):
    """What both classes below read: the world, once a process, and the
    printed command, read back by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        assert found["code"] == 0, found["out"]
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        cls.save = MinecraftSave.load(cls.world)
        parser = bm._parser()
        cls.args = parser.parse_args(shlex.split(_printed(cls.out))[2:])
        cls.then = bm._then(cls.args.then, parser)
        names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.ends = [bm._box(box[:3], box[3:]) for box in cls.args.box_ends]
        cls.asked = dict(then=cls.then, ends=cls.ends,
                         expects=bm._expects(cls.args.expect, names, parser),
                         same=bm._sames(cls.args.same, names, parser))

    def cells(self, label, role) -> dict:
        """A machine's levers or lamps by name, off its rule."""
        placed = self.made[label]["placed"]
        return {name: placed.world_cell(cell)
                for name, cell in getattr(Alu(MACHINES[label][0]), role).items()}


class AluWorldTests(AluCase):
    """``alu_world`` and ``--make-alu``, under the shipped table, which holds
    the units' verdicts; and the ``--seeded`` command printed, read back by
    the bench's own readers, planned with no game, and judged over a canned
    result both ways."""

    # -- the world -----------------------------------------------------------

    def test_each_is_written_at_its_proof_in_air(self):
        self.assertEqual(list(self.made), list(MACHINES))
        entry = next(e for e in catalog.RULES if e.rule == "Alu")
        for label, at in bm.ALU_AT:
            with self.subTest(machine=label):
                made, (bits, level) = self.made[label], MACHINES[label]
                self.assertEqual((made["rule"], made["family"]),
                                 (Alu(bits), entry.family))
                self.assertEqual(made["placed"], Alu(bits).at(*at))
                proof = made["result"].proof
                self.assertEqual(proof.level, level)
                self.assertIn(proven.GAME_VERSION, str(proof).split(":")[0])
                cells = made["placed"].world_cells()
                low, high = made["box"]
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = self.save.get_block(x, y, z)
                            if (x, y, z) in cells:
                                self.assertEqual(standing.canonical(),
                                                 cells[x, y, z].canonical(), (x, y, z))
                            else:
                                self.assertIn(standing.name, bm.AIR_BLOCKS, (x, y, z))
                self.assertEqual(made["placed"].verify(self.save, at_rest=True), [])
        # Width 5 is no sample: it stands on the tiling alone.
        self.assertIn(Alu(8), catalog.samples(entry))
        self.assertNotIn(Alu(5), catalog.samples(entry))
        self.assertIn("the alu of 8 at run, the alu of 5 at tiled; finish() found "
                      "nothing and left nothing not judged", self.out)

    def test_each_is_laid_adding(self):
        for label in MACHINES:
            with self.subTest(machine=label):
                on = {name for name, cell in self.cells(label, "levers").items()
                      if self.save.get_block(*cell).properties["powered"] == "true"}
                lit = {name for name, cell in self.cells(label, "lamps").items()
                       if self.save.get_block(*cell).properties["lit"] == "true"}
                self.assertEqual((on, lit), ({"carry", "xor"}, {"zero"}))

    def test_any_site_serves_and_each_has_a_stored_chunk_round_it(self):
        plow, phigh = bm.ALU_PADDING
        for label in MACHINES:
            low, high = self.made[label]["box"]
            with self.subTest(machine=label):
                # No dust and no piston, so a verdict covers every site.
                positional, _ = bm._site_of(self.made[label]["placed"])
                self.assertFalse(positional)
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
        # One region file, so the run seeds all of it.
        self.assertEqual({(x >> 9, z >> 9) for x in (plow[0], phigh[0])
                          for z in (plow[2], phigh[2])}, {(-1, 0)})
        wide, narrow = (self.made[label]["box"] for label in MACHINES)
        self.assertGreater(narrow[0][1] - wide[1][1], 3)

    # -- the command ---------------------------------------------------------

    def test_each_setting_is_thrown_whole_and_read_a_settle_on(self):
        """Walked from the rest by the levers the command throws: at every
        read they stand at the setting this module names, each thrown once
        since the last read, with nothing between two of them, and one wait
        before the read."""
        self.assertEqual(bm.read_names(self.then), READS)
        steps = list(self.then)
        for label, rows in ASKED.items():
            levers = self.cells(label, "levers")
            named = {cell: name for name, cell in levers.items()}
            on = {"carry", "xor"}
            for read, function, a, b, *_ in rows:
                with self.subTest(read=read):
                    thrown = []
                    while steps[0][0] == "use":
                        thrown.append(named[tuple(steps.pop(0)[1])])
                    self.assertTrue(thrown)
                    self.assertEqual(len(thrown), len(set(thrown)))
                    self.assertEqual([steps.pop(0), steps.pop(0)],
                                     [("wait", WAITS[label]), ("read", read)])
                    on ^= set(thrown)
                    self.assertEqual(on, {*function.split(), *(
                        f"{number}{bit}" for number, value in (("a", a), ("b", b))
                        for bit in range(MACHINES[label][0]) if value >> bit & 1)})
        self.assertEqual(steps, [])
        self.assertEqual({label: Alu.settle(bits) for label, (bits, _)
                          in MACHINES.items()}, WAITS)

    def test_the_command_asks_this_and_nothing_else(self):
        """Every ask of the command, whole, so that one dropped is found."""
        args = self.args
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (self.world, True, "fixtures/machines/seeded/alu.json",
                          bm.SEEDED_WAIT))
        self.assertEqual(
            [(name, tuple(cell), str(state))
             for name, cell, state in self.asked["expects"]],
            [(read, self.cells(label, "lamps")[lamp], _lamp(lit))
             for label in MACHINES for read, shown in _wanted(label).items()
             for lamp, lit in shown.items()])
        self.assertEqual(self.ends, [self.made[label]["box"] for label in MACHINES])
        for box, label in zip(self.boxes, MACHINES):
            lamps = self.cells(label, "lamps").values()
            self.assertEqual(box, (tuple(map(min, zip(*lamps))),
                                   tuple(map(max, zip(*lamps)))))
        self.assertEqual(self.asked["same"], [("first", "last", box)
                                              for box in self.boxes + self.ends])
        for unused in ("same_blocks", "holds", "holds_at", "holds_between",
                       "entity_at", "entity_in", "entities_in", "mover", "emptied",
                       "put"):
            self.assertFalse(getattr(args, unused), unused)

    def test_the_printed_steps_are_the_ones_replayed_for_burnout(self):
        """The making hands ``logic.turnoffs`` each unit's own circuit and
        the very levers and waits the command prints, and no torch of either
        comes near burning out."""
        replays = _made()["replays"]
        self.assertEqual(len(replays), 2)
        uses = iter(self.then)
        for (circuit, script, counted), label in zip(replays, MACHINES):
            with self.subTest(machine=label):
                self.assertEqual(circuit, Alu(MACHINES[label][0]).circuit())
                placed = self.made[label]["placed"]
                self.assertEqual(len(script), len(ASKED[label]))
                for cells, wait in script:
                    for cell in cells:
                        self.assertEqual(next(uses), ("use", placed.world_cell(cell)))
                    self.assertEqual(next(uses), ("wait", wait))
                    self.assertEqual(next(uses)[0], "read")
                self.assertEqual(counted.unsettled, ())
                self.assertLess(counted.worst, logic.BURNOUT)
        self.assertIsNone(next(uses, None))

    def test_the_dry_form_plans_the_steps_with_no_game(self):
        code, out, err = _quiet_main(shlex.split(_printed(self.out))[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        steps = [json.loads(text.strip()) for text in out.splitlines()
                 if text.startswith("  {")]
        self.assertEqual(steps, bm.seeded_steps(self.boxes, then=self.then,
                                                wait=self.args.wait, ends=self.ends))
        # Each machine whole at the first read and the last, its lamps alone
        # at every one.
        shots = [step["name"] for step in steps if step["op"] == "snapshot_abs"]
        self.assertEqual(sorted(shots), sorted(
            [f"{read}_{index}" for read in READS for index in (0, 1)]
            + [f"{read}_{index}" for read in ("first", "last") for index in (2, 3)]))
        self.assertIn(f"seeded: 4 boxes (2 read only first and last) in {OVERWORLD}, "
                      f"1 file seeded, 0 puts", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    # -- canned reads --------------------------------------------------------

    def judged(self, *, told=(), left=()):
        """What the asks find of a run where both units worked, but where
        told: ``told``, ``{(read, lamp cell): lit}``; ``left``, ``{cell:
        state or block entity text}``, what the last read holds in place of
        the first's."""
        told, left = dict(told), dict(left)
        dim = self.save.dimension(OVERWORLD)
        shown = {}
        for label in MACHINES:
            lamps = self.cells(label, "lamps")
            for read, lit in _wanted(label).items():
                shown.update(((read, lamps[name]), on) for name, on in lit.items())
        shown.update(told)
        snapshots, events = {}, []
        for read in READS:
            for index, (low, high) in bm.read_boxes(self.boxes, self.ends, read):
                texts, entities = [], {}
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            cell = (x, y, z)
                            text = str(self.save.get_block(*cell).canonical())
                            if (read, cell) in shown:
                                text = _lamp(shown[read, cell])
                            if read == "last" and not left.get(cell, "{").startswith("{"):
                                text = left[cell]
                            texts.append(text)
                for chunk in bm._chunks(low, high):
                    for cell, tag in bm._stored_block_entities(dim, chunk, low, high)[0]:
                        held = {k: v for k, v in tag.items()
                                if k not in ("id", "x", "y", "z")}
                        text = to_snbt(type(tag)(held.items()))
                        if read == "last" and left.get(cell, "").startswith("{"):
                            text = left[cell]
                        entities[",".join(map(str, cell))] = text
                shot = _shot(texts, 5)
                shot.update({"from": list(low), "to": list(high),
                             "block_entities": entities})
                snapshots[f"{read}_{index}"] = shot
                events.append({"tick": 5, "op": "entities_abs", "from": list(low),
                               "to": list(high), "entities": []})
        result = {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000],
                  "rotation": "NONE", "dimension": OVERWORLD, "events": events,
                  "snapshots": snapshots}
        return bm.seeded_faults(result, self.save, self.boxes, **self.asked)

    def test_the_asks_hold_over_a_run_where_each_worked(self):
        self.assertEqual(self.judged(), [])

    def test_every_wrong_lamp_at_every_read_is_found(self):
        """Every lamp at every read told the other way is a finding of its
        own, and one alone is the only one."""
        told, wanted = {}, []
        for label in MACHINES:
            lamps = self.cells(label, "lamps")
            for read, shown in _wanted(label).items():
                for name, lit in shown.items():
                    told[read, lamps[name]] = not lit
                    wanted.append(f"{lamps[name]}: --expect asked {_lamp(lit)} in the "
                                  f"read {read}, and the game held {_lamp(not lit)} "
                                  f"there")
        self.assertEqual(len(wanted), 7 * 10 + 4 * 7)
        self.assertEqual(sorted(self.judged(told=told)), sorted(wanted))
        for (key, lit), said in ((list(told.items())[0], wanted[0]),
                                 (list(told.items())[-1], wanted[-1])):
            self.assertEqual(self.judged(told={key: lit}), [said])

    def test_a_unit_not_back_at_its_rest_is_found(self):
        """A lever left thrown, and a comparator left giving: neither shows
        on a lamp's box, so the whole boxes are what find them."""
        for label in MACHINES:
            lever = self.cells(label, "levers")["sub"]
            with self.subTest(machine=label, left="lever"):
                text = str(self.save.get_block(*lever).canonical())
                self.assertIn("powered=false", text)
                found = self.judged(left={lever: text.replace("powered=false",
                                                              "powered=true")})
                self.assertTrue(found)
                self.assertTrue(all(str(lever) in fault for fault in found), found)
            cell = min(self.made[label]["placed"].world_block_entities())
            with self.subTest(machine=label, left="comparator"):
                found = self.judged(left={cell: "{OutputSignal:7}"})
                self.assertTrue(found)
                self.assertTrue(all(str(cell) in fault for fault in found), found)


class AluRefusalTests(unittest.TestCase):
    """What the ALUs' world refuses, in its own words, asked of narrower
    units wherever one must be written first."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-alu-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.world = os.path.join(self.directory, "world")

    def refused(self) -> str:
        with self.assertRaises(NBTError) as caught:
            bm.alu_world(self.world)
        return str(caught.exception)

    def assertNothingSaved(self):
        save = MinecraftSave.load(self.world)
        for _, at in bm.ALU_AT:
            for cell in Alu(1).at(*at).world_cells():
                self.assertIn(save.get_block(*cell).name, bm.AIR_BLOCKS)

    def narrow(self, wide, other):
        return mock.patch.dict(bm.ALU_BITS, {"alu of 8": wide, "alu of 5": other})

    def test_units_that_overlap_are_refused_before_anything_is_written(self):
        at = (bm.ALU_AT[0], (bm.ALU_AT[1][0], bm.ALU_AT[0][1]))
        with mock.patch.object(bm, "ALU_AT", at):
            said = self.refused()
            self.assertIn("the alu of 5 machine's box", said)
            self.assertIn("overlaps the alu of 8 machine's", said)
            self.assertNothingSaved()

    def test_a_unit_at_another_proof_is_refused_naming_its_family(self):
        # Two bits wide the game ran, so it is no witness of the tiling.
        with self.narrow(1, 2):
            said = self.refused()
        self.assertIn("the alu of 5 machine was written at run", said)
        self.assertIn("only written at tiled: vendor its family first (python "
                      f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                      f"--family alus)", said)
        self.assertNothingSaved()

    def test_what_finish_finds_is_refused(self):
        real = bm.Builder.finish
        line = "machine 'alu of 8': not judged: something"

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(line)
            return found

        with self.narrow(1, 4), mock.patch.object(bm.Builder, "finish", finding):
            self.assertEqual(self.refused(),
                             f"finish() found what an ALUs' world must not hold: "
                             f"not judged: {line}")
        self.assertNothingSaved()

    def test_a_catalog_without_the_rule_is_refused(self):
        left = tuple(e for e in catalog.RULES if e.rule != "Alu")
        with mock.patch.object(bm.catalog, "RULES", left):
            self.assertEqual(self.refused(),
                             "the catalog has no entry for Alu, which the ALUs' world "
                             "writes as its alu of 8")
        self.assertFalse(os.path.exists(self.world))

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-alu", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("the ALUs' world is made in a new directory", out)
        for more in (["--wait", "3"], ["--make-memories", self.world]):
            code, _, err = _quiet_main(["--make-alu", self.world, *more])
            self.assertEqual(code, 2)
            self.assertIn("makes a world and goes with nothing else", err)
            self.assertFalse(os.path.exists(self.world))

    def machine(self, rule, **more):
        placed = rule.at(0, 0, 0)
        return {"label": "alu of 5", "rule": rule, "placed": placed, **more}

    def test_steps_that_burn_out_a_torch_are_refused(self):
        """One operand lever flicked every other tick, which no run here
        does: the torch it feeds goes out more often than the game lets it."""
        settings = [(["a0"], {})] * 40
        with mock.patch.object(Alu, "settle", staticmethod(lambda bits: 3)), \
                self.assertRaises(NBTError) as caught:
            bm._alu_burnout(self.machine(Alu(1)), settings)
        self.assertRegex(str(caught.exception),
                         r"^the alu of 5's run puts a torch out \d+ times in 60 ticks, "
                         r"and the game burns one out at 8$")

    def test_a_read_before_the_lamps_settle_is_refused(self):
        settings = [(["a0"], {}), (["sub"], {}), (["sub", "a0"], {})]
        bm._alu_burnout(self.machine(Alu(1)), settings)
        with mock.patch.object(Alu, "settle", staticmethod(lambda bits: 12)), \
                self.assertRaises(NBTError) as caught:
            bm._alu_burnout(self.machine(Alu(1)), settings)
        self.assertEqual(str(caught.exception),
                         "the alu of 5's run reads its lamps 12 ticks after setting 1, "
                         "before they have settled")

    def test_the_steps_refuse_a_turned_unit(self):
        rule = Alu(1)
        turned = self.machine(rule)
        turned["placed"] = rule.turned(Frame((0, 0, 0), "west"))
        with self.assertRaises(NBTError) as caught:
            bm.alu_steps({label: turned for label, _ in bm.ALU_AT})
        self.assertIn("steps are its rule's", str(caught.exception))


class VendoredAluTests(AluCase):
    """The ALUs' seeded run the game made,
    ``fixtures/machines/seeded/alu.json``, judged again against the world made
    here and the asks of the command printed for it. Nothing in it is chance:
    no entity, and every lamp, lever and comparator a settled one."""

    def setUp(self):
        if not os.path.exists(RESULT):
            self.fail(f"{bm.ALU_VENDOR} is not there: the ALUs' seeded run has not been "
                      f"vendored (python tools/bench_machine.py --make-alu DIR, then "
                      f"the --seeded command it prints)")
        with open(RESULT, encoding="utf-8") as handle:
            self.result = json.load(handle)

    def held(self, read, index) -> dict:
        return bm._snapshot_cells(self.result["snapshots"][f"{read}_{index}"])

    def test_every_ask_of_its_command_holds(self):
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked), [])
        self.assertEqual(bm.seeded_record(self.result), self.result)

    def test_its_lamps_show_what_each_setting_answers(self):
        for index, label in enumerate(MACHINES):
            lamps = self.cells(label, "lamps")
            for read, shown in _wanted(label).items():
                with self.subTest(read=read):
                    held = self.held(read, index)
                    self.assertEqual(
                        {name: BlockState.parse(held[cell]).properties["lit"] == "true"
                         for name, cell in lamps.items()}, shown)

    def test_its_steps_are_the_commands_and_its_reads_the_boxes(self):
        events = self.result["events"]
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait, ends=self.ends)
                 if step["op"] not in ("snapshot_abs", "wait")]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for event, step in zip(events, steps):
            for key in set(event) & set(step):
                self.assertEqual(event[key], step[key], key)
        pulls = [event for event in events if event["op"] == "pull_abs"]
        self.assertEqual([tuple(event["at"]) for event in pulls],
                         [cell for verb, cell in self.then if verb == "use"])
        self.assertTrue(all(event["pulled"] is True for event in pulls))
        self.assertTrue(all(event["entities"] == [] for event in events
                            if event["op"] == "entities_abs"))
        self.assertEqual(set(self.result["snapshots"]), {
            *(f"{read}_{index}" for read in READS for index in (0, 1)),
            *(f"{read}_{index}" for read in ("first", "last") for index in (2, 3))})

    def test_it_was_laid_adding_and_left_at_its_rest(self):
        """Each unit whole at the first read and the last: every cell as the
        writer wrote it, and every comparator's output."""
        for index, label in enumerate(MACHINES, 2):
            placed = self.made[label]["placed"]
            for read in ("first", "last"):
                with self.subTest(machine=label, read=read):
                    held = self.held(read, index)
                    self.assertEqual(
                        {cell: held[cell] for cell in placed.world_cells()},
                        {cell: str(state.canonical())
                         for cell, state in placed.world_cells().items()})
                    shot = self.result["snapshots"][f"{read}_{index}"]
                    self.assertEqual(
                        {tuple(map(int, key.split(","))):
                         int(parse_snbt(text)["OutputSignal"])
                         for key, text in shot["block_entities"].items()},
                        {cell: int(contents.tag().get("OutputSignal", 0))
                         for cell, contents in placed.world_block_entities().items()})


if __name__ == "__main__":
    unittest.main()
