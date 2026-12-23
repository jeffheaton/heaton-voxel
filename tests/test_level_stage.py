"""Tests over the committed level stage, ``fixtures/level_stage.json``, with
no game.

``tools/probe_level.py`` asked the game's own piston code --
``PistonBaseBlock.isPushable``, ``PistonStructureResolver``, a piston's
quasi-power and its update, an arm's -- over the probe's grid level and
inside the test server, and vendored a sample of the cases with the game's
answers, ``isPushable`` for every state as a table by block, each sweep's
record, the record of the re-ask of ``fixtures/redstone.json`` and what an
older game was asked. What is held here, from that file alone:

* ``FixtureTests``: it reads back, of the game the generated facts name,
  in the tool's own words; its counts, and the questions each sampled
  sweep put and the game answered, as the run gave them; the resolver's
  four parts; the 48
  hand cases; the reordered count recorded and a reordered case committed;
  each sample within its cap; and every committed case's stratum recorded,
  every recorded stratum committed;
* ``ModelTests``: the model answers every committed case as the game did,
  token for token, and the ``pushable`` table for a state of every block;
* ``MutationTests``: the reorder is held, since with the resolver's
  ``reorder`` made to leave its list as it stands the cases that reach it
  answer otherwise than the game, and the ones that do not answer as it;
* ``OlderTests``: the older games' record names each game the contents
  were read at but the fixture's own, its figures are the run's and add
  up, and each block the older ``isPushable`` names is ``IMMOVEABLE`` in
  the facts (its premises are the tool's to hold, against the game);
* ``DriverTests``: the three driver files the fixture names are the files
  as they stand, and the driver the shipped machine verdicts name;
* ``ReaskTests``: the cases the test server asked again are
  ``fixtures/redstone.json``'s committed ones as it stands;
* ``WordsTests``: the words the tool writes into the fixture and closes a
  run with approve nothing and cite nothing outside the repository.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import importlib
import os
import sys
import unittest
from unittest import mock

from fixtures import level_cases as lc
from fixtures import redstone_cases
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import contents_facts, redstone
from heaton_voxel.craft.block_facts import DATA_VERSION, GAME_VERSION, mechanics
from heaton_voxel.craft.block_registry import BLOCK_IDS
from heaton_voxel.craft.build.machines import proven
from tests.test_machine_words import barred_words
# The module, not its classes: a TestCase bound here would be collected,
# and run, a second time as this module's own.
from tests import test_probe_redstone as _signal
from tests.test_probe_redstone import assert_same_answers
# The module again, for its one expansion a process.
from tests import test_probe_level as _level

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")
_TOOL = os.path.join(_TOOLS, "probe_level.py")


def _load_probe():
    # The tool imports its siblings by bare name, as it does when run as a
    # script; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_level")
    finally:
        sys.path.remove(_TOOLS)


probe = _load_probe()
game_harness = probe.game_harness

O = (0, 0, 0)

#: What a run of the tool over the game the facts name is.
RERUN = f"rerun python tools/probe_level.py --version {GAME_VERSION}"

#: The sweeps the tool samples, beside the hand cases and the table.
SAMPLED = ("rows", "resolver", "piston")

#: The hand cases the reorder is held by: the one line that meets its own
#: list, and two that never reach a cell already listed.
REORDERS = "a_line_that_meets_its_own_list"
WALKS = ("a_second_sticky_block_adds_its_own_line", "the_same_arm_meeting_nothing_listed")


# Each table expanded once a process, shared with tests/test_probe_level.py:
# setup only, nothing judged otherwise.
_MEMO = _level.memoized_expansion()


def setUpModule():
    _MEMO.start()


def tearDownModule():
    _MEMO.stop()


@functools.lru_cache(maxsize=None)
def _stage():
    """The fixture, read once a process."""
    return lc.read_level_stage()


def _cases(sweep: str) -> tuple:
    return tuple(case for case in _stage().cases if case.sweep == sweep)


def _hand(name: str):
    return next(case for case in _cases("hand") if case.name == name)


def _view(case):
    return lc.view_of(case.cells, lc.WORLDS[case.world])


def _model(case) -> tuple:
    """The model's answers to a committed case, through the one adapter."""
    world = lc.WORLDS[case.world]
    return lc.answers(_view(case), case.asks, case.center, world)


def _flag(case) -> bool:
    """Whether the game's reorder changes a resolver case's pushed list, by
    ``fixtures.level_cases.reordered``; False for any other case."""
    if case.sweep != "resolver":
        return False
    facing, mode = case.asks[0].split(":")[1:3]
    return lc.reordered(_view(case), case.center, facing, mode == "e")


@functools.lru_cache(maxsize=None)
def _strata() -> dict:
    """``{sweep: [stratum, ...]}``: each committed case's stratum, in the
    tool's words, worked out from the case and the game's answers."""
    out: dict = {}
    for case in _stage().cases:
        if case.sweep in SAMPLED:
            out.setdefault(case.sweep, []).append(
                probe.stratum(case, case.game, _flag(case)))
    return out


def _closing() -> str:
    """The line the tool ends a run that agrees with: the text of the
    ``closing`` its ``main`` composes, each value it fills in as ``{}``."""
    with open(_TOOL, encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    main = next(node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "main")
    for node in ast.walk(main):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "closing"):
            value = node.value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
            if isinstance(value, ast.JoinedStr):
                return "".join(part.value if isinstance(part, ast.Constant) else "{}"
                               for part in value.values)
    raise AssertionError("tools/probe_level.py's main composes no closing line")


class FixtureTests(unittest.TestCase):
    """The committed fixture: what it is of, its counts, and its sample."""

    def test_it_reads_back_of_the_game_the_facts_name(self):
        stage = _stage()
        self.assertEqual(stage.game, GAME_VERSION, RERUN)
        self.assertEqual(stage.facts_game, GAME_VERSION, RERUN)
        self.assertEqual(stage.data_version, DATA_VERSION, RERUN)
        with open(lc.FIXTURE_LEVEL_STAGE, encoding="utf-8") as handle:
            text = handle.read()
        # Field by field, and a tuple by its first item apart: the whole
        # document compared at once would be diffed whole on a mismatch.
        again = lc.read_level_stage(text=text)
        for name in stage._fields:
            one, other = getattr(again, name), getattr(stage, name)
            if isinstance(other, tuple):
                self.assertEqual(len(one), len(other), name)
                for index, (a, b) in enumerate(zip(one, other)):
                    if a != b:
                        self.fail(f"{name}[{index}] reads back otherwise")
            else:
                self.assertTrue(one == other, f"{name} reads back otherwise")

    def test_its_stages_are_the_tools_words(self):
        worlds = {world.name: {"floor": world.floor, "top": world.top,
                               "border": list(world.border)}
                  for world in (lc.OVERWORLD, lc.NETHER)}
        self.assertEqual(_stage().stages, {
            "grid": {"ran": True, "why": probe.GRID_WHY},
            "level": {"ran": True, "worlds": worlds, "why": probe.LEVEL_WHY}})

    def test_every_sweep_counts_what_it_asked(self):
        sweeps = _stage().sweeps
        self.assertEqual(list(sweeps), list(lc.SWEEPS))
        for sweep, count in (("pushable", 37840), ("rows", 312), ("resolver", 20480),
                             ("piston", 4096), ("hand", 48)):
            with self.subTest(sweep=sweep):
                self.assertEqual(sweeps[sweep]["count"], count)
                self.assertEqual(sweeps[sweep]["asked"], ["grid", "level"])
        self.assertEqual(len(lc.expand_pushable(_stage().pushable)), 37840)
        self.assertEqual(sweeps["pushable"]["asks"], 37840 * len(probe.PUSH_ASKS))
        self.assertEqual(sweeps["pushable"]["real"], sweeps["pushable"]["asks"])
        # The run's own figures for the sampled sweeps: the questions each
        # put and how many of them the game itself answered, the rest being
        # the virtual ones. A run of another game that moves one says so
        # here, and the literal moves with the fixture.
        for sweep, asks, real in (("rows", 832, 832), ("resolver", 20480, 20480),
                                  ("piston", 35186, 6514)):
            with self.subTest(sweep=sweep):
                self.assertEqual((sweeps[sweep]["asks"], sweeps[sweep]["real"]),
                                 (asks, real), RERUN)
        self.assertEqual(sweeps["rows"]["grid_alone"], [lc.SMALL.name])

    def test_the_pushable_table_holds_every_block_once(self):
        table = _stage().pushable
        self.assertEqual(table["asks"], list(probe.PUSH_ASKS))
        self.assertEqual(set(table["blocks"]) | set(table["split"]), BLOCK_IDS)
        self.assertEqual(sorted(table["split"]),
                         ["minecraft:piston", "minecraft:sticky_piston"])
        self.assertEqual(table["patterns"], _stage().sweeps["pushable"]["strata"])
        used = set(table["blocks"].values()) | {
            n for states in table["split"].values() for n in states.values()}
        self.assertEqual(used, set(range(len(table["patterns"]))))

    def test_the_resolver_has_its_four_parts(self):
        parts = tuple(name for name, _count in probe.PARTS)
        self.assertEqual(parts, ("uniform", "blob", "long", "ushape"))
        self.assertEqual(sum(count for _name, count in probe.PARTS),
                         _stage().sweeps["resolver"]["count"])
        recorded = {stratum.split(",")[0] for stratum in _stage().sweeps["resolver"]["strata"]}
        self.assertEqual(recorded, set(parts))
        committed = {probe.part_of(case.index) for case in _cases("resolver")}
        self.assertEqual(committed, set(parts))

    def test_it_holds_the_48_hand_cases_each_once(self):
        hand = _cases("hand")
        record = _stage().sweeps["hand"]
        self.assertEqual(len(hand), 48)
        self.assertEqual((record["count"], record["sample"]), (48, 48))
        self.assertEqual([case.index for case in hand], list(range(48)))
        names = [case.name for case in hand]
        self.assertEqual(len(set(names)), 48)
        made = probe.hand_cases()
        self.assertEqual(names, [one.name for one in made])
        for case, one in zip(hand, made):
            with self.subTest(case=case.name):
                self.assertEqual(
                    (case.twin, case.center, case.world, case.asks, case.expect),
                    (one.twin, one.center, one.world, one.asks, one.expect))
                self.assertEqual(case.cells, one.cells)
        self.assertEqual(names[6], "a_second_sticky_block_adds_its_own_line")
        self.assertEqual(names[44:], [
            "a_line_that_meets_its_own_list", "the_same_arm_meeting_nothing_listed",
            "a_moving_piston_two_ahead_with_nothing_stored",
            "a_moving_piston_ahead_blocks"])
        # The four new cases' twins: 45 and 46 each other's, 47's case 40,
        # 48's case 15.
        self.assertEqual([case.twin for case in hand[44:]], [
            "the_same_arm_meeting_nothing_listed", "a_line_that_meets_its_own_list",
            "a_powered_extended_piston_stays", "a_stone_is_pushed"])
        self.assertEqual((names[39], names[14]),
                         ("a_powered_extended_piston_stays", "a_stone_is_pushed"))
        for case in hand:
            with self.subTest(case=case.name):
                twin = _hand(case.twin)
                self.assertNotEqual(twin.name, case.name)
                self.assertTrue(set(case.asks) & set(twin.asks))
        self.assertEqual(record["inputs"],
                         redstone_cases.digest(lc.inputs_line(case) for case in hand))
        self.assertEqual(record["answers"],
                         redstone_cases.digest(lc.answers_line(case) for case in hand))
        self.assertEqual(record["asks"], sum(len(case.asks) for case in hand))

    def test_the_line_that_meets_its_own_list_is_the_us_layout_and_answer(self):
        case = _hand(REORDERS)
        stone, slime = "minecraft:stone", "minecraft:slime_block"
        self.assertEqual(case.cells, {
            O: BlockState("minecraft:piston", {"extended": "false", "facing": "east"}),
            (1, 0, 0): BlockState(stone), (2, 0, 0): BlockState(stone),
            (3, 0, 0): BlockState(slime), (3, 1, 0): BlockState(stone),
            (3, 0, -1): BlockState(slime), (3, 1, -1): BlockState(slime),
            (2, 1, -1): BlockState(slime), (1, 1, -1): BlockState(slime),
            (1, 1, 0): BlockState(stone), (2, 1, 0): BlockState(stone)})
        self.assertEqual(case.asks, ("resolve:east:e",))
        self.assertEqual(case.game, (
            "1|1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0;3,0,-1;1,1,-1;2,1,-1;3,1,-1|",))
        twin = _hand(case.twin)
        self.assertEqual(twin.name, WALKS[1])
        self.assertEqual(twin.cells, {cell: state for cell, state in case.cells.items()
                                      if cell != (3, 1, 0)})
        self.assertEqual(twin.twin, case.name)
        self.assertEqual(twin.asks, case.asks)
        self.assertEqual(twin.game, (
            "1|1,0,0;2,0,0;3,0,0;3,0,-1;1,1,-1;2,1,-1;3,1,-1;1,1,0;2,1,0|",))

    def test_the_reordered_count_is_recorded_and_a_reordered_case_committed(self):
        record = _stage().sweeps["resolver"]
        self.assertIsInstance(record["reordered"], int)
        self.assertGreaterEqual(record["reordered"], probe.REORDERED_FLOOR)
        self.assertTrue(any("reordered" in stratum.split(",")
                            for stratum in record["strata"]))
        committed = [stratum for stratum in _strata()["resolver"]
                     if {"ushape", "e", "reordered"} <= set(stratum.split(","))]
        self.assertTrue(committed, "no committed extending U shape is reordered")

    def test_each_sample_is_within_its_cap(self):
        sweeps = _stage().sweeps
        self.assertEqual(sweeps["pushable"]["sample"], 0)
        self.assertEqual(_cases("pushable"), ())
        for sweep in SAMPLED:
            with self.subTest(sweep=sweep):
                self.assertEqual(sweeps[sweep]["sample"], len(_cases(sweep)))
                self.assertLessEqual(sweeps[sweep]["sample"], probe.CAPS[sweep])
                self.assertLessEqual(len(sweeps[sweep]["strata"]), probe.CAPS[sweep])

    def test_every_committed_stratum_is_recorded_and_every_recorded_one_committed(self):
        for sweep in SAMPLED:
            with self.subTest(sweep=sweep):
                committed = set(_strata()[sweep])
                recorded = _stage().sweeps[sweep]["strata"]
                self.assertEqual(recorded, sorted(set(recorded)))
                self.assertEqual(sorted(committed - set(recorded)), [],
                                 "committed but not recorded")
                self.assertEqual(sorted(set(recorded) - committed), [],
                                 "recorded but not committed")
        self.assertEqual(_stage().sweeps["hand"]["strata"], [])

    def test_each_sweeps_required_strata_are_held(self):
        for sweep in SAMPLED:
            with self.subTest(sweep=sweep):
                self.assertEqual(
                    probe.required_faults(sweep, _stage().sweeps[sweep]["strata"]), [])


class ModelTests(unittest.TestCase):
    """The model held to the game's answers as the fixture vendored them:
    the oracle is the game's own answer, never the model's earlier one.
    Here the committed sample and, of the ``pushable`` table, the first
    state of every block and every state of a block whose states part, each
    under the 24 questions (1,333 states and 31,992 answers in 26.4's
    table); every state of every sweep is held by the tool's own run, which
    compared each with the model before it wrote, not here."""

    def test_every_committed_case_is_answered_as_the_game_answered_it(self):
        for sweep in lc.SWEEPS:
            with self.subTest(sweep=sweep):
                for case in _cases(sweep):
                    assert_same_answers(self, case.asks, _model(case), case.game,
                                        f"{case.sweep} {case.index}"
                                        + (f" ({case.name})" if case.name else ""))

    def test_each_hand_case_states_the_games_answers(self):
        for case in _cases("hand"):
            with self.subTest(case=case.name):
                said = dict(zip(case.asks, case.game))
                self.assertTrue(case.expect)
                for token, stated in case.expect.items():
                    self.assertEqual(said[token], stated, f"{case.name}: {token}")

    def test_the_pushable_table_is_the_models_for_a_state_of_every_block(self):
        table = _stage().pushable
        asks = tuple(table["asks"])
        asked = []
        for block, number in sorted(table["blocks"].items()):
            asked.append((lc.states_of(block)[0], table["patterns"][number]))
        for block, states in sorted(table["split"].items()):
            for text, number in states.items():
                asked.append((BlockState.parse(text), table["patterns"][number]))
        self.assertEqual(len(asked), len(table["blocks"]) + sum(
            len(states) for states in table["split"].values()))
        for state, pattern in asked:
            cells = {} if redstone_cases.state_text(state) == "minecraft:air" else {O: state}
            found = lc.answers(lc.view_of(cells), asks, O)
            assert_same_answers(self, asks, found, tuple(pattern),
                                f"pushable {redstone_cases.state_text(state)}")


class MutationTests(unittest.TestCase):
    """The resolver's reorder (``redstone._Resolver.reorder``, the game's
    ``reorderListAtCollision``) is held by the cases: with it swapped for a
    method that leaves the list as it stands, as an append-only walk leaves
    it, the one hand case whose line meets its own list and every committed
    resolver case of a reordered stratum answer otherwise than the game,
    while the two hand cases that never meet a listed cell, and every other
    committed resolver case, answer as the game."""

    @staticmethod
    def _swapped(cases) -> list:
        with mock.patch.object(redstone._Resolver, "reorder", lc._unordered):
            return [_model(case) for case in cases]

    def test_the_line_that_meets_its_own_list_is_answered_otherwise(self):
        case = _hand(REORDERS)
        self.assertEqual(_model(case), case.game)
        (found,) = self._swapped([case])
        self.assertNotEqual(found, case.game)
        walked, game = lc.parse_resolve(found[0]), lc.parse_resolve(case.game[0])
        self.assertEqual((walked[0], walked[2]), (game[0], game[2]))
        self.assertNotEqual(walked[1], game[1])
        self.assertEqual(sorted(walked[1]), sorted(game[1]),
                         "the swap moves the order of the list, never what it holds")

    def test_the_cases_that_never_meet_a_listed_cell_answer_as_the_game(self):
        cases = [_hand(name) for name in WALKS]
        for case, found in zip(cases, self._swapped(cases)):
            with self.subTest(case=case.name):
                self.assertEqual(found, case.game)

    def test_the_swap_parts_exactly_the_reordered_resolver_cases(self):
        cases = _cases("resolver")
        flags = [_flag(case) for case in cases]
        found = self._swapped(cases)
        parted = [answers != case.game for case, answers in zip(cases, found)]
        self.assertTrue(any(parted), "no committed resolver case reaches the reorder")
        recorded = set(_stage().sweeps["resolver"]["strata"])
        reached = set()
        for case, flag, part in zip(cases, flags, parted):
            with self.subTest(index=case.index):
                self.assertEqual(part, flag)
                said = probe.stratum(case, case.game, part)
                self.assertIn(said, recorded)
                if part:
                    reached.add(said)
        self.assertEqual(reached, {stratum for stratum in recorded
                                   if "reordered" in stratum.split(",")})


class OlderTests(unittest.TestCase):
    """What an older game was asked: the three values ``isPushable`` reads
    of every state it has, held by the tool's run to the generated facts
    before it was recorded. Its figures are pinned as the run gave them,
    26.2's 32,366 states, 26.3's 35,723 and 26.4's 37,840 among them. 26.3
    and 26.4 name no block, the four 26.2 names having been made
    ``IMMOVEABLE`` by their push reaction, and none of their states reads
    otherwise than 26.4.1's facts in the three values. The fixture's ``premises``, the
    digests of what the tool read out of each jar's bytecode, are the
    tool's to hold at run time against the game itself; with no game they
    are held by nothing here."""

    #: ``{game: (states, raw_differ, reactions)}`` as the run recorded them.
    FIGURES = {"26.2": (32366, 8, {"IMMOVEABLE": 91, "POPPED": 6869, "PUSH": 64,
                                   "PUSH_PULL": 25342}),
               "26.3": (35723, 0, {"IMMOVEABLE": 99, "POPPED": 7071, "PUSH": 64,
                                   "PUSH_PULL": 28489}),
               "26.4": (37840, 0, {"IMMOVEABLE": 99, "POPPED": 7127, "PUSH": 64,
                                   "PUSH_PULL": 30550})}

    def test_its_figures_are_the_runs(self):
        older = _stage().older
        self.assertEqual(sorted(older), sorted(self.FIGURES),
                         RERUN + "".join(f" --older {game}" for game in sorted(self.FIGURES)))
        for game, (states, raw_differ, reactions) in self.FIGURES.items():
            with self.subTest(game=game):
                record, rerun = older[game], f"{RERUN} --older {game}"
                self.assertEqual(record["states"], states, rerun)
                self.assertEqual(record["raw_differ"], raw_differ, rerun)
                self.assertEqual(record["reactions"], reactions, rerun)

    def test_it_names_every_game_the_contents_were_read_at_but_its_own(self):
        stage = _stage()
        games = {game: version for version, game in contents_facts.GAMES
                 if version in contents_facts.PROBED_VERSIONS and game != stage.game}
        self.assertEqual(sorted(stage.older), sorted(games), RERUN + " --older "
                         + " --older ".join(sorted(games)))
        for game, record in stage.older.items():
            with self.subTest(game=game):
                self.assertEqual(record["data_version"], games[game])
                self.assertLess(record["data_version"], stage.data_version)

    def test_its_counts_add_up(self):
        for game, record in _stage().older.items():
            with self.subTest(game=game):
                self.assertEqual(sum(record["reactions"].values()), record["states"])
                self.assertLessEqual(set(record["reactions"]), set(probe.REACTIONS))
                named = sum(len(lc.states_of(block)) for block in record["blocks"])
                self.assertGreaterEqual(record["raw_differ"], named)
                self.assertLessEqual(record["raw_differ"], record["states"])

    def test_each_named_block_is_immoveable_in_the_facts(self):
        for game, record in _stage().older.items():
            with self.subTest(game=game):
                self.assertEqual(record["blocks"], sorted(probe.OLDER_NAMED[game]))
                for block in record["blocks"]:
                    for state in lc.states_of(block):
                        self.assertEqual(mechanics(state.name, state.properties).push,
                                         "IMMOVEABLE", redstone_cases.state_text(state))


class DriverTests(unittest.TestCase):
    """The driver files the fixture names are the files as they stand: a
    change to any of them is a rerun of the level stage."""

    def test_each_driver_digest_is_its_files(self):
        drivers = _stage().drivers
        for key, path in probe.DRIVER_FILES:
            with self.subTest(driver=key):
                with open(path, "rb") as handle:
                    self.assertEqual(drivers[key], hashlib.sha256(handle.read()).hexdigest(),
                                     f"{os.path.relpath(path, _ROOT)} has changed: {RERUN}")

    def test_the_driver_is_the_one_the_contents_were_read_through(self):
        self.assertEqual(_stage().drivers["bench"], contents_facts.BENCH,
                         f"rerun python tools/probe_contents.py, then {RERUN[6:]}")

    def test_the_driver_is_the_one_the_machine_verdicts_name(self):
        self.assertEqual(_stage().drivers["bench"], proven.BENCH,
                         f"{RERUN}, then python tools/probe_machines.py "
                         f"--version {GAME_VERSION} --all")

    def test_its_protocol_is_the_harnesss(self):
        self.assertEqual(_stage().drivers["protocol"], game_harness.PROTOCOL, RERUN)


class ReaskTests(unittest.TestCase):
    """The committed ``update``, ``item_update`` and ``analog`` cases of
    ``fixtures/redstone.json``, which the signal model's probe asked of the
    grid alone, were asked again inside the test server: the record names
    exactly the cases that file commits as it stands."""

    WHY = ("fixtures/redstone.json's committed cases are not the ones the level stage "
           "re-asked: rerun python tools/probe_level.py")

    def test_the_record_is_of_the_signal_models_committed_cases_as_they_stand(self):
        document = _signal._vendored()
        reask = _stage().reask
        self.assertEqual((reask["of"], reask["game"]),
                         ("fixtures/redstone.json", document.game), self.WHY)
        self.assertEqual(list(reask["sweeps"]), list(probe.REASKED), self.WHY)
        for sweep in probe.REASKED:
            cases = [case for case in document.cases if case.sweep == sweep]
            entry = reask["sweeps"][sweep]
            with self.subTest(sweep=sweep):
                self.assertTrue(cases)
                self.assertEqual(entry["cases"], len(cases), self.WHY)
                self.assertEqual(entry["asks"], sum(len(case.asks) for case in cases),
                                 self.WHY)
                self.assertEqual(entry["real"], sum(
                    1 for case in cases for token in case.asks
                    if token.split("@")[0].split(":")[0] not in lc.WRITING), self.WHY)
                self.assertEqual(entry["inputs"], redstone_cases.digest(
                    redstone_cases.inputs_line(case.sweep, case.index, case.center,
                                               case.cells, case.asks, case.tiles)
                    for case in cases), self.WHY)
                self.assertEqual(entry["answers"], redstone_cases.digest(
                    redstone_cases.answers_line(case.sweep, case.index, case.game)
                    for case in cases), self.WHY)


class WordsTests(unittest.TestCase):
    """The words the tool writes into the fixture (``GRID_WHY``,
    ``LEVEL_WHY``) and closes an agreeing run with say what was asked and
    how: they approve nothing by a word of ``tests.test_machine_words``'
    list, and cite no document outside the repository."""

    def test_the_tools_words_approve_nothing_and_cite_nothing(self):
        closing = _closing()
        self.assertIn("not asked", closing)
        for name, text in (("GRID_WHY", probe.GRID_WHY), ("LEVEL_WHY", probe.LEVEL_WHY),
                           ("the closing line", closing)):
            with self.subTest(words=name):
                self.assertEqual(barred_words(text), [])
                self.assertIsNone(_signal.CitationTests.ANY.search(text))

    def test_the_scan_finds_a_barred_word_and_a_citation(self):
        self.assertEqual(barred_words("the level stage ran clean"), ["ran", "clean"])
        self.assertIsNotNone(_signal.CitationTests.ANY.search("as " + "PLAN" + ".md says"))


if __name__ == "__main__":
    unittest.main()
