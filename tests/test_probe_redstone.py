"""Tests for the pure-Python half of tools/probe_redstone.py, and the reader
it shares with the suite (fixtures/redstone_cases.py).

The probe's Java half needs the launcher's JDK and the installed jar, so it
runs on Jeff's machine after a game update and nowhere else. Everything
around it is plain Python, and that is where a refusal could quietly turn
into a write: the cases it draws (the same in every run, two sweeps never
the same), the pools they are drawn from (every state one the game has,
complete, one representative per join signature), the questions (every
kind the Python asks has a case in the Java), the exchange files read back
(an answer missing, out of order or short refused, the game's own refusal
made exit 2 with its words), the comparison (one answer changed refuses the
run, exit 1, and leaves the target as it was), the sample (every stratum,
the lowest index first, then index order, and a cap below the strata
refused) and the fixture (composed, read back and composed again byte for
byte, each committed case made again from its index and the stored pools).

A run here stands the model in for the game: its answers are the model's,
with whatever change a test plants, over sweeps cut down to a few cases
each. Nothing here starts a JVM; ``game_classpath`` and the Java run are
patched for every call of ``main``.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import itertools
import json
import ntpath
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from fixtures import redstone_cases
from fixtures.redstone_cases import (
    KINDS,
    answer,
    answers,
    inputs_line,
    parse_ask,
    read_redstone,
    state_text,
)
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView, loads_as
from heaton_voxel.craft.block_facts import DATA_VERSION, GAME_VERSION
from heaton_voxel.craft.blockinfo import check_state
from heaton_voxel.nbt import NBTError

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load_probe():
    # The probe imports its sibling generate_block_defaults by bare name,
    # as it does when run as a script; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_redstone")
    finally:
        sys.path.remove(_TOOLS)


probe = _load_probe()

O = (0, 0, 0)

#: Sweeps cut down so a run takes a moment -- a few cases each, wire shape's
#: from its part A alone (DeterminismTests draws the other parts) -- and caps
#: that keep every case, so no stratum is past its cap.
SMALL_COUNTS = {"wire_shape": 30, "signal": 24, "update": 40, "settle": 4}
SMALL_CAPS = {"wire_shape": 30, "signal": 24, "update": 40, "settle": 4}


def _installed(version):
    """What ``game_classpath`` answers for an installed 26.3."""
    return [], {"id": GAME_VERSION, "world_version": DATA_VERSION}


class _Game:
    """The model standing in for the game: its own answer to every
    question, but where ``change`` says otherwise. A call records how many
    cases it was asked, and every case with what it answered."""

    def __init__(self, change=None):
        self.change = change or (lambda made, said: said)
        self.asked = []
        self.answered = []

    def __call__(self, cases, classpath, work):
        self.asked.append(len(cases))
        said = []
        for made in cases:
            found = answers(PlanView.of(made.cells), made.asks, made.center)
            said.append(tuple(self.change(made, list(found))))
        self.answered.extend(zip(cases, said))
        return probe.Asked(said, {"net.minecraft.Probe.method()V": "0" * 64}, 224)


_MISSING = object()


def _first_difference(first, second):
    """Where two sequences first part, as ``(index, one, other)``, or None.
    A settle case asks hundreds of questions of hundreds of cells, and a
    pair that long handed to ``assertEqual`` spends seconds building a diff
    that names no question."""
    for index, (one, other) in enumerate(
            itertools.zip_longest(first, second, fillvalue=_MISSING)):
        if one != other:
            return index, one, other
    return None


def assert_sequences_equal(test, first, second, what) -> None:
    """``first`` and ``second`` item for item, or ``test`` fails naming the
    first item they part at."""
    found = _first_difference(first, second)
    if found is not None:
        index, one, other = found
        test.fail(f"{what}: they part at item {index}: {one!r} against {other!r}")


def assert_same_case(test, made, again, where) -> None:
    """``made`` and ``again`` hold one case -- its cells, its questions,
    and for a settle case the circuit as written and every lamp's
    reading -- or ``test`` fails naming the first thing they part at."""
    for field in ("cells", "written", "loads"):
        one, other = getattr(made, field), getattr(again, field)
        if one is None or other is None:
            test.assertIs(one, other, f"{where}: {field}")
        else:
            assert_sequences_equal(test, sorted(one.items()), sorted(other.items()),
                                   f"{where}: {field}")
    assert_sequences_equal(test, made.asks, again.asks, f"{where}: asks")


def assert_same_answers(test, asks, found, wanted, where) -> None:
    """``found`` answers every question of ``asks`` as ``wanted`` does, or
    ``test`` fails naming the first question they part on."""
    for index, (token, one, other) in enumerate(
            itertools.zip_longest(asks, found, wanted, fillvalue=_MISSING)):
        if one != other:
            test.fail(f"{where}: question {index}, {token!r}, answers {one!r} "
                      f"against {other!r}")


def _run(argv, *, game=None, counts=SMALL_COUNTS, caps=SMALL_CAPS):
    """``probe.main(argv)`` over the small sweeps with ``game`` answering:
    ``(exit code, stdout, stderr)``."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.dict(probe.COUNTS, counts), \
            mock.patch.dict(probe.CAPS, caps), \
            mock.patch.object(probe, "game_classpath", _installed), \
            mock.patch.object(probe, "ask_game", game or _Game()), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = probe.main(argv)
    return code, out.getvalue(), err.getvalue()


class _Scratch(unittest.TestCase):
    """A temporary directory per test, removed after it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="probe-redstone-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.target = os.path.join(self.dir, "redstone.json")


# --------------------------------------------------------------------------
# The cases are the same in every run
# --------------------------------------------------------------------------


class DeterminismTests(unittest.TestCase):

    def setUp(self):
        self.pools = probe.make_pools()

    def test_a_case_is_made_the_same_twice(self):
        for sweep in ("wire_shape", "signal", "update"):
            for index in (0, 7, 131):
                first = probe.case(sweep, index, self.pools)
                second = probe.case(sweep, index, self.pools)
                assert_same_case(self, first, second, f"{sweep} {index}")
        first, second = probe.case("settle", 6), probe.case("settle", 6)
        assert_same_case(self, first, second, "settle 6")
        self.assertEqual(first._replace(cells=None, asks=None, written=None, loads=None),
                         second._replace(cells=None, asks=None, written=None, loads=None))

    def test_two_sweeps_and_two_indices_differ(self):
        self.assertNotEqual(probe.case("signal", 3, self.pools).cells,
                            probe.case("update", 3, self.pools).cells)
        self.assertNotEqual(probe.case("signal", 3, self.pools).cells,
                            probe.case("signal", 4, self.pools).cells)
        self.assertNotEqual(probe.circuit(0).cells, probe.circuit(1).cells)

    #: The inputs digest of each sweep's first cases -- the first hundred, the
    #: settle sweep's first three circuits (indices 0 to 14, eleven cases)
    #: and every hand case -- as every run since D7 has drawn them, under
    #: any ``PYTHONHASHSEED`` (checked under 0, 7 and 12345, 2026-11-23).
    FIRST = {
        "wire_shape": "006382f90a8648e184cfcbec7875df0e29339c4b0956f89c4bd89364854496e7",
        "signal": "19ffc42440e36050305274fae2dfda722f542cac9e5ca2a92e561d7165012037",
        "update": "1c6725a87f589f7ad7e02a23a8185395e0223b4bce16c31ee4c3e819c4bc7cfc",
        "settle": "8fc43aa65ba5df1334d686d20ad1179cea997587d995e0d30477ed9cc500c5ab",
        "hand": "ae94bdb8b4a99f1f0b6ce756c362d0ca0a93b88498a3f26e73cc3c370474a98c",
    }

    def test_the_first_cases_of_each_sweep_are_the_ones_every_run_draws(self):
        """A set's order, a hash or a draw out of order would make another
        case at the same index in another run, and the committed sample
        could no longer be made again from its indices: so the first cases
        are pinned, not only drawn twice in one run. A change to the draw,
        the pools or the game's facts that moves them is a new sweep, and
        ``tools/probe_redstone.py`` is run again before this is changed."""
        def digest(made):
            return redstone_cases.digest(
                inputs_line(each.sweep, each.index, each.center, each.cells, each.asks)
                for each in made if each is not None)

        found = {sweep: digest(probe.case(sweep, index, self.pools) for index in range(100))
                 for sweep in ("wire_shape", "signal", "update")}
        found["settle"] = digest(probe.case("settle", index) for index in range(15))
        found["hand"] = digest(probe.hand_cases())
        self.assertEqual(found, self.FIRST)

    def test_a_case_is_found_from_its_index_alone(self):
        with mock.patch.dict(probe.COUNTS, SMALL_COUNTS):
            for sweep in probe.SWEEPS:
                for made in probe.sweep_cases(sweep, self.pools):
                    again = probe.case(sweep, made.index, self.pools)
                    assert_same_case(self, again, made, f"{sweep} {made.index}")
        self.assertIsNone(probe.case("settle", 3))      # circuit 0 has one spine
        self.assertEqual(len(probe.circuit(0).spines), 1)

    def test_every_part_of_wire_shape_is_drawn_as_it_says(self):
        parts = probe._parts(self.pools)
        self.assertEqual(parts, (8100, 6885))
        self.assertEqual(sum(parts) + probe.PART_C, probe.COUNTS["wire_shape"])
        # Part A: each side placement under its neighbors, the dust over stone.
        first = probe.case("wire_shape", 0, self.pools)
        state, side = self.pools.side[0]
        dx, _dy, dz = redstone.STEP[side]
        self.assertEqual(first.cells[(dx, 0, dz)], state)
        self.assertEqual(first.cells[(0, -1, 0)], loads_as("minecraft:stone"))
        # Part B's last case: stone over the dust; part C draws every neighbor.
        self.assertEqual(probe.case("wire_shape", 14984, self.pools).cells[(0, 1, 0)],
                         loads_as("minecraft:stone"))
        self.assertEqual(probe.case("wire_shape", 14985, self.pools).cells[O].name,
                         redstone.WIRE)


class PoolTests(unittest.TestCase):

    def setUp(self):
        self.pools = probe.make_pools()

    def _every(self):
        for state, _side in self.pools.side:
            yield state
        for _name, _weight, members in self.pools.signal:
            yield from members
        for states in self.pools.footing.values():
            yield from states

    def test_every_pool_state_is_one_the_game_has_and_complete(self):
        for state in self._every():
            check_state(str(state))
            self.assertEqual(loads_as(state), state)
            self.assertEqual(str(state), state_text(state))

    def test_the_side_pool_holds_one_state_per_signature(self):
        count = probe.signature_count(self.pools)
        representatives = [probe.side_signature(state, side)
                           for state, side in self.pools.side[:count]]
        self.assertEqual(len(set(representatives)), count)
        for state, side in self.pools.side:
            self.assertIn(probe.side_signature(state, side), representatives,
                          (state, side))

    def test_the_pools_are_the_size_the_spec_measured(self):
        self.assertEqual(probe.signature_count(self.pools), 11)
        self.assertEqual(len(self.pools.side), 75)
        emitters = dict((name, members) for name, _w, members in self.pools.signal)
        self.assertEqual(len(emitters["emitters"]), 123)
        self.assertEqual(len(emitters["dust"]), 1296)
        self.assertEqual(len(emitters["repeater"]), 64)
        self.assertEqual(sum(weight for _n, weight, _m in self.pools.signal), 100)

    def test_each_footing_pool_holds_its_family_up(self):
        holds = {"dust": ("minecraft:redstone_wire", "down"),
                 "rigid": ("minecraft:repeater", "down"),
                 "center": ("minecraft:redstone_torch", "down"),
                 "full": ("minecraft:redstone_wall_torch[facing=east]", "west")}
        for kind, (family, side) in holds.items():
            self.assertTrue(self.pools.footing[kind], kind)
            for state in self.pools.footing[kind]:
                dx, dy, dz = redstone.STEP[side]
                view = PlanView.of({O: family, (dx, dy, dz): state})
                self.assertIs(redstone.survives(view, O), True, (kind, state))

    def test_the_pools_read_back_make_the_same_cases(self):
        again = probe.pools_from_json(json.loads(json.dumps(probe.pools_json(self.pools))))
        self.assertEqual(probe.pools_json(again), probe.pools_json(self.pools))
        for sweep in ("wire_shape", "signal", "update"):
            for index in (2, 14990):
                if sweep != "wire_shape" and index > 1000:
                    continue
                assert_same_case(self, probe.case(sweep, index, again),
                                 probe.case(sweep, index, self.pools), f"{sweep} {index}")


# --------------------------------------------------------------------------
# The questions, and the answers read back
# --------------------------------------------------------------------------


class TokenTests(unittest.TestCase):

    def test_every_kind_the_python_asks_has_a_case_in_the_java(self):
        pools = probe.make_pools()
        asked = probe.asked_kinds(
            [*probe.hand_cases(), probe.case("wire_shape", 0, pools),
             probe.case("signal", 0, pools), probe.case("settle", 0),
             *(probe.update_case(index, pools) for index in range(40))])
        self.assertEqual(asked, set(KINDS))
        for kind in KINDS:
            self.assertIn(f'case "{kind}":', probe.PROBE, kind)

    def test_a_question_names_a_kind_its_arguments_and_a_cell(self):
        self.assertEqual(parse_ask("ci:east:t@1,-2,3"),
                         redstone_cases.Ask("ci", ("east", "t"), (1, -2, 3)))
        self.assertEqual(parse_ask("best").cell, None)
        for bad in ("shape", "shape:sideways", "ci:up:t", "neighbor@1,2", "nothing",
                    "conn@a,b,c", ""):
            with self.assertRaises(NBTError, msg=bad):
                parse_ask(bad)

    def test_the_dispatcher_asks_the_model_as_the_spec_pairs_them(self):
        cells = {(0, -1, 0): "minecraft:stone", O: "minecraft:redstone_lamp[lit=false]",
                 (1, 0, 0): "minecraft:lever[face=floor,facing=east,powered=true]",
                 (1, -1, 0): "minecraft:stone"}
        view = PlanView.of(cells)
        self.assertEqual(answer(view, "w:east", O),
                         str(redstone.signal(view, (1, 0, 0), "west")))
        self.assertEqual(answer(view, "own:west@1,0,0", O),
                         str(redstone.emission(view, (1, 0, 0), "east")))
        self.assertEqual(answer(view, "has", O), "1")
        self.assertEqual(answer(view, "fed", O), "1")
        self.assertEqual(answer(view, "neighbor", O),
                         "set:minecraft:redstone_lamp[lit=true]")
        self.assertEqual(answer(view, "shape:down", O), "same")
        # A question the model refuses is a token no game gives.
        self.assertTrue(answer(view, "conn", O).startswith("refused("))
        # So is one it cannot say.
        comparator = PlanView.of(
            {(1, 0, 0): "minecraft:comparator[facing=east,powered=true]"})
        self.assertTrue(answer(comparator, "w:east", O).startswith("unknown("))

    def test_each_pairing_is_told_from_its_mirror(self):
        """A floor lever gives 15 every way, so it cannot tell a pairing
        from one turned round. A lever on a wall gives its strong signal
        to the block it hangs on alone (``LeverBlock.getDirectSignal``:
        powered, and the direction asked is the one it hangs by), so
        ``s:<d>`` asks the block at ``c+d`` toward ``c``, ``OPPOSITE[d]``,
        and ``owns:<d>`` the center toward the block at ``c-d``; a torch
        beside a cell gives it a weak signal and no strong one, so ``into``
        is ``getDirectSignalTo``, not ``getBestNeighborSignal``; and dust
        is a control input only where diodes alone are not asked for."""
        hung = PlanView.of({O: "minecraft:stone",
                            (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"})
        self.assertEqual(answer(hung, "s:east", O), "15")
        self.assertEqual(answer(hung, "owns:east@1,0,0", O), "15")
        self.assertEqual(answer(hung, "owns:west@1,0,0", O), "0")
        self.assertEqual(answer(hung, "owns:south@1,0,0", O), "0")
        self.assertEqual(answer(hung, "into", O), "15")
        self.assertEqual(answer(hung, "into@1,0,1", O), "0")
        self.assertEqual(answer(hung, "best@1,0,1", O), "15")
        torch = PlanView.of({O: "minecraft:stone", (1, -1, 0): "minecraft:stone",
                             (1, 0, 0): "minecraft:redstone_torch[lit=true]"})
        self.assertEqual(answer(torch, "into", O), "0")
        self.assertEqual(answer(torch, "best", O), "15")
        wired = PlanView.of({
            O: "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]",
            (1, 0, 0): "minecraft:redstone_wire[east=side,north=none,power=9,south=none,"
                       "west=side]",
            (0, -1, 0): "minecraft:stone", (1, -1, 0): "minecraft:stone"})
        self.assertEqual(answer(wired, "ci:east:t", O), "0")
        self.assertEqual(answer(wired, "ci:east:f", O), "9")


class ParsingTests(_Scratch):

    def _cases(self):
        return (probe.Generated("hand", 0, O, {}, ("best", "has")),
                probe.Generated("signal", 4, O, {}, ("into",)))

    def test_a_canned_answers_file_parses_to_tokens(self):
        found = probe.read_answers("hand\t0\t15\t1\nsignal\t4\t0\n", self._cases())
        self.assertEqual(found, [("15", "1"), ("0",)])

    def test_an_answer_missing_out_of_order_or_short_is_the_game_failing(self):
        for text in ("hand\t0\t15\t1\n",
                     "signal\t4\t0\nhand\t0\t15\t1\n",
                     "hand\t0\t15\nsignal\t4\t0\n"):
            with self.assertRaises(probe.GameFailed, msg=text):
                probe.read_answers(text, self._cases())

    def test_answers_out_of_order_are_refused_though_each_line_is_the_right_length(self):
        """Two cases asking as many questions each: swapped, every line is
        as long as the case it stands for, so only the order says which is
        which."""
        cases = (probe.Generated("hand", 0, O, {}, ("best", "has")),
                 probe.Generated("signal", 4, O, {}, ("into", "block")))
        self.assertEqual(probe.read_answers("hand\t0\t15\t1\nsignal\t4\t0\t3\n", cases),
                         [("15", "1"), ("0", "3")])
        with self.assertRaises(probe.GameFailed) as caught:
            probe.read_answers("signal\t4\t0\t3\nhand\t0\t15\t1\n", cases)
        self.assertIn("stands where hand 0 belongs", str(caught.exception))

    def test_the_premises_parse(self):
        self.assertEqual(probe.read_premises("a.b()V\tabc\nc.d\tmissing: no such method\n"),
                         {"a.b()V": "abc", "c.d": "missing: no such method"})

    def test_a_canned_refusal_is_exit_2_with_its_words(self):
        def refuse(command, cwd, **_kwargs):
            with open(os.path.join(cwd, "answers.tsv.failed"), "w",
                      encoding="utf-8") as handle:
                handle.write("case hand 3, ask fed: the grid level was asked "
                             "getChunk(BlockPos)\n")
            return subprocess.CompletedProcess(command, 3, "", "")

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(probe.COUNTS, SMALL_COUNTS), \
                mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", refuse), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(["--version", GAME_VERSION, "--out", self.target])
        self.assertEqual(code, 2)
        self.assertIn("the grid level was asked getChunk(BlockPos)", err.getvalue())
        self.assertFalse(os.path.exists(self.target))

    def test_a_run_that_fails_without_its_words_is_exit_2(self):
        def broken(command, cwd, **_kwargs):
            return subprocess.CompletedProcess(command, 1, "Error: no JDK here", "")

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(probe.COUNTS, SMALL_COUNTS), \
                mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", broken), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(["--version", GAME_VERSION, "--out", self.target])
        self.assertEqual(code, 2)
        self.assertIn("no JDK here", err.getvalue())


# --------------------------------------------------------------------------
# Agreement or nothing
# --------------------------------------------------------------------------


class RefusalTests(_Scratch):

    def test_one_changed_answer_refuses_and_leaves_the_target_as_it_was(self):
        with open(self.target, "wb") as handle:
            handle.write(b"the fixture as it was\n")

        def change(made, said):
            if made.sweep == "signal" and made.index == 5:
                said[made.asks.index("best")] = str((int(said[made.asks.index("best")])
                                                     + 1) % 16)
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               game=_Game(change))
        self.assertEqual(code, 1)
        self.assertIn("1 answers disagree", out)
        self.assertIn("signal 5", out)
        with open(self.target, "rb") as handle:
            self.assertEqual(handle.read(), b"the fixture as it was\n")

    def test_a_changed_answer_in_any_sweep_refuses(self):
        """Every sweep is compared, not one: an answer changed in each of
        the five is counted and named, and nothing is written."""
        changed = {"hand": 3, "wire_shape": 7, "signal": 5, "update": 11, "settle": 1}

        def change(made, said):
            if changed.get(made.sweep) == made.index:
                said[0] = f"changed({said[0]})"
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               game=_Game(change))
        self.assertEqual(code, 1)
        self.assertIn("5 answers disagree", out)
        for sweep, index in changed.items():
            self.assertRegex(out, rf"(?m)^  {sweep} {index}[:( ]", sweep)
        self.assertFalse(os.path.exists(self.target))

    def test_a_hand_expectation_the_game_does_not_meet_refuses(self):
        def change(made, said):
            if made.name == "dust_climbs_onto_glass":
                said[0] = "13"
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               game=_Game(change))
        self.assertEqual(code, 1)
        self.assertIn("the hand case dust_climbs_onto_glass expected "
                      "incoming@1,1,0 = 14, the game answered 13", out)
        self.assertFalse(os.path.exists(self.target))

    def test_a_twin_at_rest_or_a_configuration_that_is_not_refuses(self):
        made = probe.settle_cases(0)
        said = [answers(PlanView.of(each.cells), each.asks, each.center)
                for each in made]
        self.assertEqual(probe.check_cases(made, said), [])
        twin = next(n for n, each in enumerate(made) if each.kind == "twin")
        lamp = ",".join(map(str, made[twin].lamp))
        quiet = list(said[twin])
        quiet[made[twin].asks.index(f"neighbor@{lamp}")] = "none"
        faults = probe.check_cases(made, [*said[:twin], tuple(quiet), *said[twin + 1:]])
        self.assertEqual(len(faults), 1)
        self.assertIn("proves nothing", faults[0])
        moving = list(said[0])
        moving[0] = "minecraft:stone"
        faults = probe.check_cases(made, [tuple(moving), *said[1:]])
        self.assertEqual(len(faults), 1)
        self.assertIn("not find", faults[0])
        # A configuration with its lever thrown is held at rest as much as
        # the circuit at rest is.
        thrown = next(n for n, each in enumerate(made) if each.kind == "worked")
        moving = list(said[thrown])
        moving[0] = "minecraft:stone"
        faults = probe.check_cases(made, [*said[:thrown], tuple(moving),
                                          *said[thrown + 1:]])
        self.assertEqual(len(faults), 1)
        self.assertIn(f"settle circuit 0 (worked): the game does not find "
                      f"@{made[thrown].asks[0].partition('@')[2]} at rest", faults[0])

    def test_another_version_is_refused_before_the_game_starts(self):
        game = _Game()
        code, _out, err = _run(["--version", "26.2", "--out", self.target], game=game)
        self.assertEqual(code, 2)
        self.assertIn("probe_block_shapes.py --version 26.2", err)
        self.assertEqual(game.asked, [])

    def test_a_jar_of_another_data_version_is_refused(self):
        game = _Game()
        old = lambda version: ([], {"id": GAME_VERSION, "world_version": 4903})  # noqa: E731
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(probe, "game_classpath", old), \
                mock.patch.object(probe, "ask_game", game), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(["--version", GAME_VERSION, "--out", self.target])
        self.assertEqual(code, 2)
        self.assertIn("4903", err.getvalue())
        self.assertEqual(game.asked, [])


# --------------------------------------------------------------------------
# The sample and the fixture
# --------------------------------------------------------------------------


def _signal(index, center, best, block):
    """A signal case whose center and whose ``best`` and ``block`` answers
    decide its stratum."""
    cells = {} if center is None else {O: loads_as(center)}
    made = probe.Generated("signal", index, O, cells, probe.SIGNAL_ASKS)
    said = ["0"] * len(probe.SIGNAL_ASKS)
    said[probe.SIGNAL_ASKS.index("best")] = best
    said[probe.SIGNAL_ASKS.index("block")] = block
    return made, tuple(said)


class SampleTests(unittest.TestCase):

    def setUp(self):
        rows = [_signal(0, None, "0", "0"),
                _signal(1, "minecraft:stone", "15", "15"),
                _signal(2, None, "0", "0"),
                _signal(3, "minecraft:stone", "15", "3"),
                _signal(4, None, "0", "0"),
                _signal(5, "minecraft:stone", "15", "15"),
                _signal(6, "minecraft:redstone_lamp[lit=false]", "7", "7")]
        self.cases = [made for made, _said in rows]
        self.game = [said for _made, said in rows]

    def test_every_stratum_lowest_index_first_then_index_order(self):
        with mock.patch.dict(probe.CAPS, {"signal": 5}):
            chosen, strata = probe.sample("signal", self.cases, self.game)
        self.assertEqual(chosen, (0, 1, 2, 3, 6))
        self.assertEqual(strata, ("center air, best 0, block equals best",
                                  "center conductor, best 15, block apart",
                                  "center conductor, best 15, block equals best",
                                  "center lamp, best 1-14, block equals best"))

    def test_a_cap_below_the_strata_refuses(self):
        with mock.patch.dict(probe.CAPS, {"signal": 3}), \
                self.assertRaisesRegex(SystemExit, "4 strata, past its cap of 3"):
            probe.sample("signal", self.cases, self.game)

    def test_the_settle_sample_covers_every_feature_then_fills_in_circuit_order(self):
        # Circuits 0 to 5 hold eleven features; taking each feature's lowest
        # circuit in turn, 0 (one spine), 1 (two spines), 2 (a spur) and 4
        # (a tap) cover them all.
        with mock.patch.dict(probe.COUNTS, {"settle": 6}):
            cases = probe.sweep_cases("settle", probe.make_pools())
        game = [answers(PlanView.of(made.cells), made.asks, made.center)
                for made in cases]
        features = {feature for number in range(6)
                    for feature in probe.settle_features(
                        [made for made in cases if made.circuit == number])}
        self.assertEqual(len(features), 11)
        with mock.patch.dict(probe.CAPS, {"settle": 5}):
            chosen, strata = probe.sample("settle", cases, game)
        self.assertEqual(set(strata), features)
        self.assertEqual(sorted({cases[p].circuit for p in chosen}), [0, 1, 2, 3, 4])
        self.assertEqual(sorted(chosen), [p for p, made in enumerate(cases)
                                          if made.circuit in (0, 1, 2, 3, 4)])
        with mock.patch.dict(probe.CAPS, {"settle": 3}), \
                self.assertRaisesRegex(SystemExit,
                                       "4 circuits cover its 11 strata, past its cap of 3"):
            probe.sample("settle", cases, game)


class CompositionTests(_Scratch):
    """One small run that agrees, written to a directory of the class's own
    and read back by every test of it."""

    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.mkdtemp(prefix="probe-redstone-run-")
        cls.written = os.path.join(cls.shared, "redstone.json")
        cls.game = _Game()
        cls.code, cls.out, _err = _run(["--version", GAME_VERSION, "--out", cls.written],
                                       game=cls.game)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.shared, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.assertEqual(self.code, 0, self.out)
        self.document = read_redstone(self.written)

    def test_a_run_that_agrees_writes_a_fixture_that_composes_again(self):
        self.assertIn("the model agrees", self.out)
        with open(self.written, "rb") as handle:
            written = handle.read()
        document = self.document
        self.assertEqual(probe.compose(document).encode("utf-8"), written)
        self.assertEqual(document.game, GAME_VERSION)
        self.assertEqual(document.data_version, DATA_VERSION)
        self.assertEqual(document.stages["getter"]["level"], "grid")
        self.assertIs(document.stages["level"]["ran"], False)
        self.assertEqual(len([c for c in document.cases if c.sweep == "hand"]), 40)

    def test_each_committed_case_is_made_again_from_its_index_and_the_pools(self):
        pools = probe.pools_from_json(self.document.pools)
        for made in self.document.cases:
            where = f"{made.sweep} {made.index}"
            again = probe.case(made.sweep, made.index, pools)
            assert_same_case(self, again, made, where)
            assert_same_answers(self, made.asks, answers(PlanView.of(made.cells), made.asks,
                                                         made.center), made.game, where)

    def test_each_sweeps_digests_are_taken_over_every_case_it_drew(self):
        """A sweep's ``inputs`` and ``answers`` digests are over every case
        of the sweep in index order, made again here from each case the
        game was asked and what it said."""
        asked: dict = {}
        for made, said in self.game.answered:
            asked.setdefault(made.sweep, []).append((made, said))
        self.assertEqual(sorted(asked), sorted(probe.SWEEPS))
        for sweep, pairs in asked.items():
            with self.subTest(sweep=sweep):
                record = self.document.sweeps[sweep]
                self.assertEqual(record["inputs"], redstone_cases.digest(
                    inputs_line(made.sweep, made.index, made.center, made.cells, made.asks)
                    for made, _said in pairs))
                self.assertEqual(record["answers"], redstone_cases.digest(
                    redstone_cases.answers_line(made.sweep, made.index, said)
                    for made, said in pairs))
                self.assertEqual([made.index for made, _said in pairs],
                                 sorted(made.index for made, _said in pairs))

    def test_read_back_refuses_what_it_does_not_answer_and_compose_as_it_was(self):
        """The written text is read back before it is written: an answer the
        model does not give is refused, even in text composed as the tool
        composes it, and so is text the tool would not compose, though it
        reads as the same fixture."""
        with open(self.written, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIsInstance(probe.read_back(text), redstone_cases.Redstone)
        first = self.document.cases[0]
        edited = self.document._replace(cases=(
            first._replace(game=("changed",) + first.game[1:]),
            *self.document.cases[1:]))
        with self.assertRaisesRegex(SystemExit, re.escape(
                f"read back, {first.sweep} {first.index} answers {first.asks[0]} "
                f"otherwise than it was composed with")):
            probe.read_back(probe.compose(edited))
        spaced = text.replace('"game": ', '"game":  ', 1)
        self.assertNotEqual(spaced, text)
        self.assertEqual(read_redstone(text=spaced), self.document)
        with self.assertRaisesRegex(SystemExit, "composes to another text"):
            probe.read_back(spaced)

    def test_a_fixture_off_the_checkouts_drive_is_named_by_the_path_given(self):
        """On Windows a temporary directory can be on another drive than the
        checkout, where ``relpath`` has no answer and raises after the file
        is written: the run says where it wrote by the path it was given,
        and ends as one that wrote."""
        def another_drive(path, start=os.curdir):
            return ntpath.relpath("C:\\Temp\\redstone.json", "D:\\a\\heaton-voxel")

        with self.assertRaises(ValueError):
            another_drive(self.target)
        with mock.patch.object(probe.os.path, "relpath", another_drive):
            code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target])
        self.assertEqual(code, 0, out)
        self.assertIn(f"wrote {self.target} (", out)
        self.assertTrue(os.path.exists(self.target))

    def test_every_stratum_a_sweep_records_is_held_by_a_committed_case(self):
        document = self.document
        for sweep in ("wire_shape", "signal", "update"):
            held = {probe.stratum(made, made.game) for made in document.cases
                    if made.sweep == sweep}
            self.assertEqual(held, set(document.sweeps[sweep]["strata"]), sweep)
        settled = [made for made in document.cases if made.sweep == "settle"]
        held = {feature for number in {made.circuit for made in settled}
                for feature in probe.settle_features(
                    [made for made in settled if made.circuit == number])}
        self.assertEqual(held, set(document.sweeps["settle"]["strata"]))
        self.assertEqual(document.sweeps["settle"]["count"], SMALL_COUNTS["settle"])

    def test_check_writes_nothing_and_prints_a_moved_premise_that_decides_nothing(self):
        before = json.dumps({"premises": {"net.minecraft.Probe.method()V": "1" * 64,
                                          "net.minecraft.Gone.away()V": "2" * 64}})
        with open(self.target, "wb") as handle:
            handle.write(before.encode("utf-8"))
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out",
                                self.target])
        self.assertEqual(code, 0, out)
        self.assertIn("nothing written", out)
        self.assertIn("Probe.method changed since the fixture: the sweep decides", out)
        self.assertIn("Gone.away changed since the fixture", out)
        with open(self.target, "rb") as handle:
            self.assertEqual(handle.read(), before.encode("utf-8"))

    @unittest.skipIf(os.name == "nt", "Windows keeps no such modes")
    def test_a_new_fixture_is_given_a_new_files_mode_and_an_old_one_keeps_its_own(self):
        probe.write_fixture(self.target, "{}\n")
        mask = os.umask(0)
        os.umask(mask)
        self.assertEqual(os.stat(self.target).st_mode & 0o777, 0o666 & ~mask)
        os.chmod(self.target, 0o640)
        probe.write_fixture(self.target, "{ }\n")
        self.assertEqual(os.stat(self.target).st_mode & 0o777, 0o640)
        with open(self.target, "rb") as handle:
            self.assertEqual(handle.read(), b"{ }\n")

    def test_compose_read_back_and_compose_again_by_the_tools_own_round_trip(self):
        made = probe.hand_cases()[:3]
        said = [answers(PlanView.of(each.cells), each.asks, each.center)
                for each in made]
        document = redstone_cases.Redstone(
            GAME_VERSION, DATA_VERSION, GAME_VERSION,
            {"getter": {"ran": True}, "level": {"ran": False}}, {"m()V": "ab"},
            {"side": [], "signal": [], "footing": {}}, (),
            {"hand": {"seed": None, "count": 3}},
            tuple(probe._committed(each, found) for each, found in zip(made, said)))
        text = probe.compose(document)
        again = probe.read_back(text)
        self.assertEqual(probe.compose(again), text)
        self.assertEqual(again.states, tuple(sorted(again.states)))


# --------------------------------------------------------------------------
# The reader
# --------------------------------------------------------------------------


class ReaderTests(_Scratch):

    @classmethod
    def setUpClass(cls):
        made = probe.hand_cases()[:2] + probe.settle_cases(0)[:2]
        said = [answers(PlanView.of(each.cells), each.asks, each.center)
                for each in made]
        cls.text = probe.compose(redstone_cases.Redstone(
            GAME_VERSION, DATA_VERSION, GAME_VERSION, {"getter": {}}, {},
            {"side": [], "signal": [], "footing": {}}, (),
            {"hand": {}, "settle": {}},
            tuple(probe._committed(each, found) for each, found in zip(made, said))))

    def _broken(self, edit):
        document = json.loads(self.text)
        edit(document)
        return json.dumps(document)

    def test_it_reads_what_the_probe_composes(self):
        document = read_redstone(text=self.text)
        self.assertEqual([case.sweep for case in document.cases],
                         ["hand", "hand", "settle", "settle"])
        rest, worked = document.cases[2:]
        self.assertEqual((rest.kind, rest.driver), ("rest", None))
        self.assertEqual((worked.kind, worked.driver, worked.written),
                         ("worked", (0, 0, 0), None))
        self.assertTrue(rest.written)
        self.assertEqual(set(rest.loads.values()) <= {"lit", "dark"}, True)

    def test_what_it_could_only_half_read_it_refuses(self):
        edits = {
            "no cases": lambda d: d.pop("cases"),
            "a state the table lacks": lambda d: d["cases"][0]["cells"].append(
                [9, 9, 9, len(d["states"])]),
            "a cell twice": lambda d: d["cases"][0]["cells"].append(
                list(d["cases"][0]["cells"][0])),
            "an answer short": lambda d: d["cases"][0]["game"].pop(),
            "an unknown question": lambda d: d["cases"][0]["asks"].__setitem__(
                0, "sideways"),
            "an unknown sweep": lambda d: d["cases"][0].__setitem__("sweep", "drawn"),
            "a case twice": lambda d: d["cases"].append(dict(d["cases"][0])),
            "a state not as the game loads it": lambda d: d["states"].__setitem__(
                0, "minecraft:redstone_wire"),
            "a rest case with a driver": lambda d: d["cases"][2].__setitem__(
                "driver", [0, 0, 0]),
            "a worked case keeping the circuit as written": lambda d: d["cases"][3]
            .__setitem__("written", d["cases"][2]["written"]),
            "a lamp read as neither": lambda d: d["cases"][2]["loads"].__setitem__(
                "0,0,0", "bright"),
            "an expectation of a question not asked": lambda d: d["cases"][0][
                "expect"].__setitem__("best", "15"),
        }
        for what, edit in edits.items():
            with self.assertRaises(NBTError, msg=what):
                read_redstone(text=self._broken(edit))
        with self.assertRaises(NBTError):
            read_redstone(text="{not json")

    def test_the_state_text_is_the_javas_rule(self):
        # The Java writes the registry id, then every property sorted by
        # name as name=value, comma-joined; a block with none is its id.
        def java_rule(name, properties):
            if not properties:
                return name
            return name + "[" + ",".join(f"{key}={properties[key]}"
                                         for key in sorted(properties)) + "]"

        for text in ("minecraft:stone", "minecraft:repeater[facing=east,delay=2]",
                     "redstone_wire[west=up,power=9]", "minecraft:lever",
                     "minecraft:oak_trapdoor[half=top]"):
            state = loads_as(text)
            self.assertEqual(state_text(text), java_rule(state.name, state.properties))
            self.assertEqual(state_text(text), str(BlockState.parse(state_text(text))))
        self.assertIn("Comparator.comparing(Property::getName)", probe.PROBE)


if __name__ == "__main__":
    unittest.main()
