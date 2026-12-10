"""Tests for tools/probe_level.py, the level stage, and the reader it shares
with the suite (fixtures/level_cases.py), with no game.

The tool asks the game's own piston code over the probe's grid level and
inside the test server, and holds the motion model to both; nothing here
starts a JVM: the grid is stood in for, by a game that answers from the
model's table with whatever change a test plants (``ask_grid``, or the Java
run itself where a test reads the exchange the tool writes), the test
server by one that answers as the grid did with whatever change a test
plants (``ask_server``), an older jar by a table made from the generated
facts (``ask_older``), and the model by a table of its own
(``model_answers``), so the gates are held whatever the model can answer.
What is held: the cases (the same in every run, every state once, each
part at its indices, every U shape built to meet its own list, nothing
past the site's reach), the tokens (each kind in the Java, a ``resolve``
answer read back with both lists in order, the piston's block event
rendered, the one adapter calling the model as the token says), the hand
cases (named once, each twin another hand case sharing a question), the
strata (each written answer in its words, the required ones, the floor of
reordered cases and the swap that finds them), the sample, the exchange
(the world it is asked in, the virtual sweeps), the gates over the grid
(L1 and L2), the server's gates (L3 and L4), the fixture composed, held
to the one it replaces (L5) and read back (L6), the re-ask's cases and
record, the Java moved to its files and the test server's path through
them, an older game held to the facts (L7), the refusals before any
launch, and no citation of a document outside the repository.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from typing import NamedTuple
from unittest import mock

import heaton_voxel.craft
from fixtures import level_cases as lc
from fixtures import redstone_cases
from heaton_voxel.craft import redstone
from heaton_voxel.craft.block_facts import DATA_VERSION, GAME_VERSION, mechanics
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.nbt import NBTError

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load_probe():
    # The tool imports its siblings by bare name, as it does when run as a
    # script; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_level")
    finally:
        sys.path.remove(_TOOLS)


probe = _load_probe()
pr = probe.pr
game_harness = probe.game_harness
state_text = redstone_cases.state_text


# The reader's own expansion, and what it made of each table it was given.
_EXPAND_PUSHABLE = lc.expand_pushable
_EXPANDED: dict = {}


def expand_once(table):
    """``fixtures.level_cases.expand_pushable``, each table expanded once a
    process and a fresh copy handed back each time. It changes only how
    the suite sets itself up, since every run of the tool and every read
    of a fixture expands the same few tables again. A table that cannot be
    written as JSON, and every refusal, goes to the reader as it is."""
    try:
        key = json.dumps(table, sort_keys=True)
    except (TypeError, ValueError):
        return _EXPAND_PUSHABLE(table)
    found = _EXPANDED.get(key)
    if found is None:
        found = _EXPANDED[key] = _EXPAND_PUSHABLE(table)
    return dict(found)


def memoized_expansion():
    """A patch putting :func:`expand_once` in the reader's place, which a
    test that plants its own expansion patches over in turn."""
    return mock.patch.object(lc, "expand_pushable", expand_once)


_MEMO = memoized_expansion()


def setUpModule():
    _MEMO.start()


def tearDownModule():
    _MEMO.stop()

O = (0, 0, 0)

#: Sweeps cut down so a run takes a moment.
SMALL_COUNTS = {"resolver": 48, "piston": 24}
#: The blocks a cut-down ``pushable`` asks: the first forty by id.
FEW_BLOCKS = tuple(sorted(BLOCK_IDS))[:40]
#: Fewer, for a run that goes on to the test server and the fixture: air,
#: a whole block, a piston and what a push breaks, blocks or turns.
SERVER_BLOCKS = ("minecraft:air", "minecraft:chest", "minecraft:magenta_glazed_terracotta",
                 "minecraft:obsidian", "minecraft:piston", "minecraft:stone",
                 "minecraft:torch")


def _installed(version):
    """What ``game_classpath`` answers for an installed 26.3."""
    return [], {"id": GAME_VERSION, "world_version": DATA_VERSION}


def _fake_model(made) -> tuple:
    """A model of the test's own, a function of the case alone: a hand case
    answers what it states, every other question a token of its kind."""
    if made.expect is not None:
        return tuple(made.expect[token] for token in made.asks)
    out = []
    for token in made.asks:
        kind = token.split("@")[0].split(":")[0]
        out.append({"push": "1", "resolve": "1|1,0,0|", "quasi": "0",
                    "neighbor": "none", "survives": "1"}.get(kind, "same"))
    return tuple(out)


class _Game:
    """The grid stood in for: ``model``'s answer to every question, but
    where ``change`` says otherwise. It records each world it was asked in
    and how many cases."""

    def __init__(self, change=None, model=_fake_model):
        self.change = change or (lambda made, said: said)
        self.model = model
        self.asked = []
        self.said = {}

    def __call__(self, cases, classpath, work, world):
        self.asked.append((world.name, len(cases)))
        said = [tuple(self.change(made, list(self.model(made)))) for made in cases]
        for made, answers in zip(cases, said):
            self.said[(made.sweep, made.index)] = answers
        return pr.Asked(said, {"net.minecraft.Probe.method()V": "0" * 64}, 224)


_REDSTONE: list = []


def _redstone_full():
    """``fixtures/redstone.json`` read back, once a process: the one read
    ``tests/test_probe_redstone.py`` keeps, so a run of both modules parses
    the file once. Setup only: it is not one of this module's timed tests,
    the document is the reader's own, and nothing here changes it."""
    from tests.test_probe_redstone import _vendored
    return _vendored()


def _redstone():
    """A cut-down signal model fixture: the first two committed cases of
    each re-asked sweep and one case of another sweep, as read back from
    ``fixtures/redstone.json``, read once a process."""
    if not _REDSTONE:
        document = _redstone_full()
        kept = []
        for sweep in (*probe.REASKED, "signal"):
            kept += [case for case in document.cases if case.sweep == sweep][
                :1 if sweep == "signal" else 2]
        _REDSTONE.append(types.SimpleNamespace(game=document.game, cases=tuple(kept)))
    return _REDSTONE[0]


class _Server:
    """The test server stood in for: each question answered through the
    recorder as the grid answered it (a re-asked case as committed), and of
    the level itself as the grid did less its ``+saw:`` parts (``-`` for a
    question that may write), but where ``change(which, made, said)`` says
    otherwise; each level as the exchange's world states it, but where
    ``levels`` says otherwise. It records each world it was asked and how
    many cases."""

    def __init__(self, game, change=None, levels=None, drop=()):
        self.game = game
        self.change = change or (lambda which, made, said: said)
        self.levels = levels or {}
        self.drop = drop
        self.asked = []

    def __call__(self, exchanges, version, *, keep=False):
        committed = probe.reask_answers(_redstone())
        served = {"levels": {}, "recorder": {}, "real": {}, "site": [48, 200, 48],
                  "seconds": 1.5}
        for world, cases in exchanges:
            self.asked.append((world.name, len(cases)))
            for made in cases:
                key = (made.sweep, made.index)
                grid = self.game.said.get(key, committed.get(key))
                real = ["-" if probe._kind(token) in lc.WRITING
                        else lc.without_seen(said) for token, said in zip(made.asks, grid)]
                served["recorder"][key] = tuple(self.change("recorder", made, list(grid)))
                served["real"][key] = tuple(self.change("real", made, real))
            answer = {"name": world.name.rsplit(":", 1)[-1], "dimension": world.name,
                      "floor": world.floor, "top": world.top, "border": list(world.border),
                      "states": sum(len(lc.states_of(block))
                                    for block in probe.PUSHABLE_BLOCKS),
                      "cases": len(cases), "asks": sum(len(m.asks) for m in cases),
                      "real": sum(probe._real_asks(m.asks) for m in cases), "error": None}
            answer.update(self.levels.get(world.name, {}))
            if world.name not in self.drop:
                served["levels"][world.name] = answer
        return served


_SWEEP_CASES = probe.sweep_cases
_GENERATORS = ("hand_cases", "pushable_cases", "rows_cases", "resolver_case", "piston_case")
_MADE_BY = {name: getattr(probe, name) for name in _GENERATORS}
_MADE: dict = {}


def _memo_sweep_cases(sweep: str) -> tuple:
    """``probe.sweep_cases`` made once a process for each sweep and block
    list a run asks with the cut-down counts, the way every :func:`_run`
    asks it; where a test has stood in for a generator, made afresh."""
    if any(getattr(probe, name) is not _MADE_BY[name] for name in _GENERATORS) \
            or dict(probe.COUNTS) != {**probe.COUNTS, **SMALL_COUNTS}:
        return _SWEEP_CASES(sweep)
    blocks = probe.PUSHABLE_BLOCKS
    key = (sweep, blocks if blocks is None else tuple(blocks), frozenset(lc.BLOCK_IDS))
    if key not in _MADE:
        _MADE[key] = _SWEEP_CASES(sweep)
    return _MADE[key]


def _run(argv, *, game=None, model=_fake_model, ready=None, flags=None,
         required=None, floor=0, redstone_why=None, server=None, out=None,
         older=None, digests=None, blocks=None):
    """``probe.main(argv)`` over the cut-down sweeps, ``game`` standing in
    for the grid, ``server`` for the test server, ``older`` for an older
    game's answers and ``model`` for the model: ``(exit code, stdout,
    stderr)``. ``required`` and ``floor`` stand for the required strata and
    the reordered floor (none, by default: a cut-down corpus holds few);
    ``flags`` for the reordered flags, none reordered by default. The
    fixture is written to ``out``, a scratch path removed after the call
    where none is given, and the block list the reader holds a ``pushable``
    table to is the cut-down one, ``blocks`` (:data:`SERVER_BLOCKS` unless
    given). ``digests`` stands for the driver digests, a function, read at
    each call."""
    if blocks is None:
        blocks = SERVER_BLOCKS
    out_text, err = io.StringIO(), io.StringIO()
    game = game or _Game(model=model)
    server = server or _Server(game)
    scratch = None
    if out is None:
        scratch = tempfile.mkdtemp(prefix="probe-level-out-")
        out = os.path.join(scratch, "level_stage.json")
    try:
        with mock.patch.dict(probe.COUNTS, SMALL_COUNTS), \
                mock.patch.object(probe, "PUSHABLE_BLOCKS", blocks), \
                mock.patch.object(lc, "BLOCK_IDS", frozenset(blocks)), \
                mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe, "sweep_cases", _memo_sweep_cases), \
                mock.patch.object(probe, "ask_grid", game), \
                mock.patch.object(probe, "ask_server", server), \
                mock.patch.object(probe, "ask_older", older or _no_older), \
                mock.patch.object(probe, "read_redstone", lambda path: _redstone()), \
                mock.patch.object(probe, "driver_digests", digests or _digests), \
                mock.patch.object(probe, "model_answers", model), \
                mock.patch.object(probe, "model_why", lambda: ready), \
                mock.patch.object(probe, "redstone_why", lambda path, version: redstone_why), \
                mock.patch.object(probe, "reordered_flags",
                                  flags or (lambda cases: [False] * len(cases))), \
                mock.patch.object(probe, "REQUIRED", {} if required is None else required), \
                mock.patch.object(probe, "REORDERED_FLOOR", floor), \
                contextlib.redirect_stdout(out_text), contextlib.redirect_stderr(err):
            code = probe.main([*argv, "--out", out])
    finally:
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)
    return code, out_text.getvalue(), err.getvalue()


def _digests():
    return {"bench": "1" * 64, "level_stage": "2" * 64, "probe": "3" * 64}


def _no_older(version):
    raise AssertionError(f"the older game {version} was asked, and no test stood in for it")


class _Scratch(unittest.TestCase):
    """A temporary directory per test, outside the repository, removed
    after it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="probe-level-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


def _fake_motion(**members):
    """A stand-in ``heaton_voxel.craft.motion`` holding ``members``,
    installed wherever ``from heaton_voxel.craft import motion`` finds a
    module: the package's attribute and ``sys.modules``."""
    module = types.ModuleType("heaton_voxel.craft.motion")
    for name, value in members.items():
        setattr(module, name, value)
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.dict(sys.modules, {"heaton_voxel.craft.motion": module}))
    stack.enter_context(mock.patch.object(heaton_voxel.craft, "motion", module, create=True))
    return stack


class _Structure(NamedTuple):
    piston: tuple
    facing: str
    extending: bool
    resolves: bool
    to_push: tuple
    to_destroy: tuple
    reason: str = ""
    at: tuple | None = None


# --------------------------------------------------------------------------
# The cases are the same in every run
# --------------------------------------------------------------------------


class GenerationTests(unittest.TestCase):

    def test_the_memo_a_run_reads_is_what_each_sweep_makes(self):
        with mock.patch.dict(probe.COUNTS, SMALL_COUNTS), \
                mock.patch.object(probe, "PUSHABLE_BLOCKS", SERVER_BLOCKS), \
                mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            for sweep in lc.SWEEPS:
                made = _memo_sweep_cases(sweep)
                self.assertIs(_memo_sweep_cases(sweep), made)
                self.assertEqual(made, _SWEEP_CASES(sweep), sweep)
            with mock.patch.object(probe, "piston_case", lambda index: index):
                self.assertEqual(_memo_sweep_cases("piston"),
                                 tuple(range(SMALL_COUNTS["piston"])))

    def test_each_drawn_sweep_made_twice_is_the_same(self):
        for make in (probe.resolver_case, probe.piston_case):
            for index in (0, 5, 4095, 9000, 18500, 20479):
                self.assertEqual(make(index), make(index), (make.__name__, index))

    def test_a_case_is_the_same_whatever_the_count(self):
        with mock.patch.dict(probe.COUNTS, {"resolver": 6, "piston": 4}):
            few = probe.sweep_cases("resolver"), probe.sweep_cases("piston")
        with mock.patch.dict(probe.COUNTS, {"resolver": 9, "piston": 7}):
            more = probe.sweep_cases("resolver"), probe.sweep_cases("piston")
        self.assertEqual(few[0], more[0][:6])
        self.assertEqual(few[1], more[1][:4])

    def test_pushable_asks_every_state_of_the_registry_once_in_order(self):
        cases = probe.pushable_cases()
        self.assertEqual(len(cases), 37840)
        texts = [redstone_cases.state_text(case.cells.get(O, "minecraft:air"))
                 for case in cases]
        self.assertEqual(len(set(texts)), len(texts))
        wanted = [redstone_cases.state_text(state) for block in sorted(BLOCK_IDS)
                  for state in lc.states_of(block)]
        self.assertTrue(texts == wanted, "the states part from the registry's order")
        self.assertEqual([case.index for case in cases[:3]], [0, 1, 2])
        self.assertTrue(all(case.asks == probe.PUSH_ASKS for case in cases[:50]))

    def test_every_state_named_is_one_the_registry_has(self):
        for block in sorted(BLOCK_IDS)[:200]:
            for state in lc.states_of(block):
                takes = properties_of(state.name)
                self.assertEqual(set(state.properties), set(takes), state)
                for key, value in state.properties.items():
                    self.assertIn(value, takes[key], state)

    def test_the_states_come_in_the_signal_probes_order(self):
        for block in ("minecraft:piston", "minecraft:lever", "minecraft:stone",
                      "minecraft:redstone_wire"):
            self.assertEqual(lc.states_of(block), pr.every_state(block), block)

    def test_a_resolver_case_centers_a_piston_as_its_travel_finds_it(self):
        """Extending, a retracted piston of the asked facing; retracting,
        an extended one with the cell ahead of it air, since the game sets
        the arm's cell to air before it makes its resolver (javap, 26.3,
        ``moveBlocks`` 7-43)."""
        for index in range(0, 20480, 97):
            case = probe.resolver_case(index)
            facing, mode = case.asks[0].split(":")[1:3]
            piston = case.cells[O]
            self.assertIn(piston.name, (probe.PISTON, probe.STICKY_PISTON))
            self.assertEqual(piston.properties["facing"], facing)
            if mode == "e":
                self.assertEqual(piston.properties["extended"], "false")
            else:
                self.assertEqual(piston.properties["extended"], "true")
                self.assertNotIn(probe._step(O, facing), case.cells, index)

    def test_the_four_parts_fall_at_their_indices(self):
        self.assertEqual(probe.PARTS, (("uniform", 8192), ("blob", 6144),
                                       ("long", 4096), ("ushape", 2048)))
        self.assertEqual(sum(count for _name, count in probe.PARTS),
                         probe.COUNTS["resolver"])
        for index, part in ((0, "uniform"), (8191, "uniform"), (8192, "blob"),
                            (14335, "blob"), (14336, "long"), (18431, "long"),
                            (18432, "ushape"), (20479, "ushape")):
            self.assertEqual(probe.part_of(index), part, index)

    def test_a_long_strip_reaches_thirteen_ahead(self):
        reached = 0
        for index in range(14336, 14336 + 64):
            case = probe.resolver_case(index)
            facing = case.asks[0].split(":")[1]
            if probe._step(O, facing, 13) in case.cells:
                reached += 1
        self.assertGreater(reached, 0)

    def test_a_u_shape_meets_its_own_list(self):
        """Read off the U alone, as the resolver walks it: the first line,
        then the row of slime from its far end, then the second line, which
        walks forward into the stone on the first line's end, listed
        already; and within the limit of twelve."""
        for arm in (2, 3, 4):
            for line in range(1, 10 - 2 * arm):
                cells = probe.u_shape(arm, line)
                self.assertEqual(cells[(line, 0, 0)], "slime")
                self.assertEqual(cells[(line, 1, 0)], "stone")
                second = [x for x in range(line - arm, line)]
                self.assertTrue(all(cells[(x, 1, 0)] == "stone" for x in second))
                self.assertTrue(all(cells[(x, 1, -1)] == "slime"
                                    for x in range(line - arm, line + 1)))
                self.assertLessEqual(len(cells), 12, (arm, line))
                self.assertNotIn((line - arm - 1, 1, -1), cells)
        self.assertEqual(
            {cell: word for cell, word in probe.u_shape(2, 3).items()},
            {(1, 0, 0): "stone", (2, 0, 0): "stone", (3, 0, 0): "slime",
             (3, 1, 0): "stone", (3, 0, -1): "slime", (3, 1, -1): "slime",
             (2, 1, -1): "slime", (1, 1, -1): "slime", (1, 1, 0): "stone",
             (2, 1, 0): "stone"})

    def test_the_hand_u_is_the_drawn_u_facing_east(self):
        hand = next(case for case in probe.hand_cases()
                    if case.name == "a_line_that_meets_its_own_list")
        axes = probe.frame("east")
        drawn = {probe._turned(local, axes, 1): word
                 for local, word in probe.u_shape(2, 3).items()}
        words = {"stone": probe.STONE, "slime": probe.SLIME}
        self.assertEqual({cell: state.name for cell, state in hand.cells.items()
                          if cell != O},
                         {cell: words[word] for cell, word in drawn.items()})

    def test_the_frame_turns_every_facing_square(self):
        for facing in redstone.SIDES:
            along, up, across = probe.frame(facing)
            for a, b in ((along, up), (along, across), (up, across)):
                self.assertEqual(sum(x * y for x, y in zip(a, b)), 0, facing)
            self.assertEqual(along, redstone.STEP[facing])

    def test_no_placed_cell_lies_past_the_sites_reach(self):
        cases = (probe.hand_cases()
                 + tuple(probe.resolver_case(i) for i in range(0, 20480, 89))
                 + tuple(probe.resolver_case(i) for i in range(14336, 18432, 64))
                 + tuple(probe.piston_case(i) for i in range(0, 4096, 37)))
        self.assertEqual(probe.precondition_faults({"mixed": cases}), [])

    def test_the_thirteen_representatives_are_the_signatures_of_the_game(self):
        reps = probe.representatives()
        self.assertEqual(len(reps), 13)
        self.assertEqual(len({probe._signature(state) for state in reps}), 13)
        names = {state.name for state in reps}
        for block in ("minecraft:air", "minecraft:bedrock", "minecraft:piston"):
            self.assertIn(block, names)
        pistons = [state for state in reps if state.name == "minecraft:piston"]
        self.assertEqual(sorted(state.properties["extended"] for state in pistons),
                         ["false", "true"])

    def test_rows_stand_at_each_floor_top_and_edge(self):
        cases = probe.rows_cases()
        self.assertEqual(len(cases), 312)
        worlds = [case.world for case in cases]
        self.assertEqual(worlds.count(lc.SMALL.name), 104)
        self.assertEqual(worlds.count(lc.NETHER.name), 52)
        ys = {case.center[1] for case in cases if case.world == lc.NETHER.name}
        self.assertEqual(ys, {0, -1, 255, 256})
        xs = {case.center[0] for case in cases if case.world == lc.SMALL.name}
        self.assertEqual(xs, {-3, -2, 0, 2, 3})
        edges = [case.center for case in cases
                 if case.world == lc.OVERWORLD.name and case.center[1] == 64]
        self.assertEqual(len(edges), 104)
        self.assertEqual({x for x, _y, z in edges if z == 0} - {0},
                         {29_999_983, 29_999_984, -29_999_984, -29_999_985})
        self.assertEqual({z for x, _y, z in edges if x == 0} - {0},
                         {29_999_983, 29_999_984, -29_999_984, -29_999_985})
        self.assertTrue(all(case.asks == probe.BORDER_ASKS for case in cases
                            if case.center[1] == 64))

    def test_the_constants_are_written_out(self):
        """The questions, counts and floors the stage asks by, written out
        here, since no committed fixture holds them until the level stage's
        own run."""
        self.assertEqual(probe.PUSH_ASKS, (
            "push:down:0:down", "push:down:0:up", "push:down:1:down", "push:down:1:up",
            "push:up:0:up", "push:up:0:down", "push:up:1:up", "push:up:1:down",
            "push:north:0:north", "push:north:0:south", "push:north:1:north",
            "push:north:1:south",
            "push:south:0:south", "push:south:0:north", "push:south:1:south",
            "push:south:1:north",
            "push:west:0:west", "push:west:0:east", "push:west:1:west", "push:west:1:east",
            "push:east:0:east", "push:east:0:west", "push:east:1:east",
            "push:east:1:west"))
        self.assertEqual(probe.ROW_ASKS, (
            "push:down:0:down", "push:down:1:down", "push:up:0:up", "push:up:1:up",
            "push:north:0:north", "push:north:1:north"))
        self.assertEqual(probe.BORDER_ASKS, ("push:north:0:north", "push:north:1:north"))
        self.assertEqual(probe.DEFAULT_EDGES,
                         (29_999_983, 29_999_984, -29_999_984, -29_999_985))
        self.assertEqual(probe.SMALL_EDGES, (-3, -2, 2, 3))
        self.assertEqual(probe.SWEEP_IDS, {"hand": None, "pushable": 9, "rows": 10,
                                           "resolver": 11, "piston": 12})
        self.assertEqual(probe.COUNTS, {"resolver": 20480, "piston": 4096})
        self.assertEqual(probe.CAPS, {"rows": 96, "resolver": 256, "piston": 128})
        self.assertEqual(probe.REORDERED_FLOOR, 256)
        self.assertEqual(probe.SITE_REACH, 14)
        self.assertEqual(probe.PREMISES, (
            ("net.minecraft.world.level.block.piston.PistonBaseBlock",
             ("isPushable", "checkIfExtend", "getNeighborSignal", "triggerEvent",
              "moveBlocks", "neighborChanged", "onPlace")),
            ("net.minecraft.world.level.block.piston.PistonStructureResolver",
             ("<init>", "resolve", "addBlockLine", "addBranchingBlocks",
              "reorderListAtCollision", "isSticky", "canStickToEachOther")),
            ("net.minecraft.world.level.block.piston.PistonHeadBlock",
             ("canSurvive", "isFittingBase", "updateShape", "neighborChanged")),
            ("net.minecraft.world.level.border.WorldBorder", ("isWithinBounds",)),
            ("net.minecraft.world.level.LevelHeightAccessor", ("getMaxY",))))

    def test_one_case_of_each_drawn_part_is_pinned_by_its_digest(self):
        """A changed draw -- a weight, a fill, a pool, the order of the
        dice -- moves the case's canonical line, and so is red here by name
        before the level stage's run would show it."""
        pinned = {
            ("resolver", 3): "9e5a1c7c1330d61abcf15989a3c520d49de05e5ae13a6e65b9c13fe247a35d6f",
            ("resolver", 8200): "5c15a79c0b7a2df143132c4d61ec4b8e363b89afdc1722f791e478d4bd7bad61",
            ("resolver", 14400): "1ee73bad457f9e5c1601e14dbaa1c1c4487864c8df9c50aa6a5d0845a3ab4431",
            ("resolver", 18500): "a23ed28fa03496537b8cb9a3e3e3bbd598ed73a059de02ee5e76494b76375aa9",
            ("piston", 7): "881c4e188f324942c2f812555bb86ec2260af5ecd1ee141cf1d376e18ef2cb57",
        }
        for (sweep, index), digest in pinned.items():
            made = (probe.resolver_case if sweep == "resolver" else probe.piston_case)(index)
            found = hashlib.sha256(lc.inputs_line(made).encode("utf-8")).hexdigest()
            self.assertEqual(found, digest, f"{sweep} {index} ({probe.part_of(index)}) "
                                            f"is drawn otherwise")

    def test_both_hands_and_a_redrawn_cell_occur_among_the_u_shapes(self):
        words = {"stone": probe.STONE, "slime": probe.SLIME}
        hands, redrawn = set(), 0
        for index in range(18432, 18432 + 96):
            made = probe.resolver_case(index)
            facing, mode = made.asks[0].split(":")[1:3]
            placed = {cell: state for cell, state in made.cells.items() if cell != O}
            kept = set() if mode == "e" else {probe._step(O, facing)}
            axes = probe.frame(facing)
            fits = []
            for arm in (2, 3, 4):
                for line in range(1, 10 - 2 * arm):
                    for hand in (1, -1):
                        drawn = {probe._turned(local, axes, hand): word
                                 for local, word in probe.u_shape(arm, line).items()}
                        if set(drawn) - kept == set(placed):
                            fits.append((hand, drawn))
            self.assertTrue(fits, f"resolver {index} is no U shape")
            hand, drawn = fits[0]
            hands.add(hand)
            redrawn += sum(1 for cell, state in placed.items()
                           if state.name != words[drawn[cell]])
        self.assertEqual(hands, {1, -1})
        self.assertGreater(redrawn, 0)


# --------------------------------------------------------------------------
# The tokens
# --------------------------------------------------------------------------


class TokenTests(unittest.TestCase):

    def test_every_kind_has_its_case_in_the_java(self):
        for kind in lc.KINDS:
            self.assertIn(f'case "{kind}":', pr.PROBE, kind)

    def test_the_motion_kinds_are_the_three_added(self):
        self.assertEqual(set(lc.KINDS) - set(redstone_cases.KINDS), set(lc.MOTION_KINDS))
        self.assertEqual(lc.WRITING, frozenset(("shape", "neighbor", "tick")))

    def test_a_resolve_answer_round_trips_its_lists_in_order(self):
        found = _Structure(O, "east", True, False, ((2, 0, 0), (1, 0, 0), (1, -1, 0)),
                           ((3, 0, 0),), "blocked", (4, 0, 0))
        token = lc.resolve_token(found)
        self.assertEqual(token, "0|2,0,0;1,0,0;1,-1,0|3,0,0")
        self.assertEqual(lc.parse_resolve(token),
                         (False, found.to_push, found.to_destroy))
        self.assertEqual(lc.parse_resolve("1||"), (True, (), ()))
        self.assertEqual(lc.resolve_token(_Structure(O, "up", False, True, (), ())), "1||")
        self.assertEqual(lc.resolve_token(redstone.Unknown("a chunk not read")),
                         "unknown(a chunk not read)")
        for broken in ("1", "2||", "1|1,0|", "1|a,b,c|", 0):
            with self.assertRaises(NBTError, msg=broken):
                lc.parse_resolve(broken)

    def test_without_seen_cuts_only_the_entity_queries(self):
        self.assertEqual(lc.without_seen("tick:2:NORMAL+saw:ItemFrame@1,0,0"),
                         "tick:2:NORMAL")
        self.assertEqual(lc.without_seen("set:minecraft:stone+remove"),
                         "set:minecraft:stone+remove")
        self.assertEqual(lc.without_seen("none+saw:Cat@0,1,0+saw:Entity@0,0,0"), "none")

    def test_a_block_event_renders(self):
        self.assertEqual(redstone_cases._action(("event", 0, "east")), "event:0:east")
        self.assertEqual(redstone_cases._action(("event", 1, "down")), "event:1:down")
        update = types.SimpleNamespace(neighbor=("event", 1, "north"), more=())
        self.assertEqual(redstone_cases._neighbor(update), "event:1:north")

    def test_the_seeing_view_forwards_the_worlds_bounds(self):
        seeing = redstone_cases._Seeing(lc.view_of({}, lc.SMALL))
        self.assertEqual(seeing.y_range(O), (-64, 319))
        self.assertTrue(seeing.in_border((-2, 0, 0)))
        self.assertFalse(seeing.in_border((3, 0, 0)))
        self.assertIsNone(seeing.border_why())

    def test_a_token_that_names_no_direction_is_refused(self):
        for token in ("push:sideways:0:east", "push:east:2:east", "push:east:0",
                      "resolve:east:x", "resolve:inward:e", "quasi:", "quasi:up@1,2",
                      "pushed:east:0:east"):
            with self.assertRaises(NBTError, msg=token):
                lc.parse_ask(token)
        self.assertEqual(lc.parse_ask("push:up:1:down@0,-65,0").cell, (0, -65, 0))
        self.assertEqual(lc.parse_ask("w:east").kind, "w")

    def test_the_adapter_asks_the_model_as_the_token_says(self):
        calls = []

        def pushable(view, cell, push, *, allow_destroy, piston_facing):
            calls.append(("push", cell, push, allow_destroy, piston_facing))
            return push == piston_facing

        def structure(view, cell, facing, *, extending):
            calls.append(("resolve", cell, facing, extending))
            return _Structure(cell, facing, extending, True, ((1, 0, 0),), ())

        def quasi(view, cell, facing):
            calls.append(("quasi", cell, facing))
            return redstone.Unknown("no reading")

        view = lc.view_of({})
        with _fake_motion(pushable=pushable, structure=structure), \
                mock.patch.object(redstone, "quasi_powered", quasi, create=True):
            self.assertEqual(lc.answer(view, "push:east:1:west@2,0,0", O), "0")
            self.assertEqual(lc.answer(view, "push:up:0:up", (5, 6, 7)), "1")
            self.assertEqual(lc.answer(view, "resolve:north:r", O), "1|1,0,0|")
            self.assertEqual(lc.answer(view, "quasi:down", O), "unknown(no reading)")
        self.assertEqual(calls, [("push", (2, 0, 0), "east", True, "west"),
                                 ("push", (5, 6, 7), "up", False, "up"),
                                 ("resolve", O, "north", False),
                                 ("quasi", O, "down")])

    def test_the_adapter_hands_every_other_question_to_the_signal_models(self):
        view = lc.view_of({(1, 0, 0): "minecraft:redstone_block"})
        for token in ("w:east", "has", "s:east"):
            self.assertEqual(lc.answer(view, token, O),
                             redstone_cases.answer(view, token, O))

    def test_a_view_states_its_world(self):
        view = lc.view_of({(0, 1, 0): "minecraft:stone"}, lc.NETHER)
        self.assertEqual(view.y_range(O), (0, 255))
        self.assertTrue(view.in_border((29_999_983, 0, 0)))
        self.assertFalse(view.in_border((29_999_984, 0, 0)))
        held = lc.view_of({O: "minecraft:structure_void"})
        self.assertEqual(held.state(O).name, "minecraft:structure_void")
        self.assertEqual(held.state((1, 0, 0)).name, "minecraft:air")
        self.assertEqual(held.y_range(O), (-64, 319))


# --------------------------------------------------------------------------
# The hand cases
# --------------------------------------------------------------------------


class HandTests(unittest.TestCase):

    def test_each_names_a_twin_it_shares_a_question_with(self):
        cases = probe.hand_cases()
        names = [case.name for case in cases]
        self.assertEqual(len(names), 48)
        self.assertEqual(len(set(names)), 48)
        by_name = {case.name: case for case in cases}
        for case in cases:
            self.assertIn(case.twin, by_name, case.name)
            self.assertNotEqual(case.twin, case.name)
            self.assertTrue(set(case.asks) & set(by_name[case.twin].asks), case.name)

    def test_every_expectation_is_a_question_asked_and_every_question_stated(self):
        for case in probe.hand_cases():
            self.assertEqual(set(case.expect), set(case.asks), case.name)
            for token in case.asks:
                lc.parse_ask(token)

    def test_the_names_are_the_ones_the_tools_docstring_lists(self):
        paragraph = next(block for block in probe.__doc__.split("\n\n")
                         if block.strip().startswith("a_line_of_twelve_is_pushed"))
        listed = re.findall(r"[a-z][a-z_]*[a-z]", paragraph)
        self.assertEqual(listed, [case.name for case in probe.hand_cases()])

    def test_the_second_sticky_block_keeps_its_cells_under_its_name(self):
        case = probe.hand_cases()[6]
        self.assertEqual(case.name, "a_second_sticky_block_adds_its_own_line")
        self.assertEqual(case.twin, "a_stone_branch_drags_no_further")
        self.assertEqual(case.expect["resolve:east:e"],
                         "1|1,0,0;2,0,0;1,1,0;2,1,0;3,1,0;1,2,0|")

    def test_the_u_and_its_open_twin_part_in_one_block(self):
        cases = {case.name: case for case in probe.hand_cases()}
        closed = cases["a_line_that_meets_its_own_list"]
        opened = cases["the_same_arm_meeting_nothing_listed"]
        self.assertEqual(set(closed.cells) - set(opened.cells), {(3, 1, 0)})
        self.assertEqual(opened.twin, closed.name)
        resolves, pushed, _ = lc.parse_resolve(closed.expect["resolve:east:e"])
        self.assertTrue(resolves)
        self.assertEqual(len(pushed), 10)

    def test_the_moving_pistons_hold_no_block_entity(self):
        cases = {case.name: case for case in probe.hand_cases()}
        for name, cell in (("a_moving_piston_two_ahead_with_nothing_stored", (2, 0, 0)),
                           ("a_moving_piston_ahead_blocks", (1, 0, 0))):
            self.assertEqual(cases[name].cells[cell].name, probe.MOVING)
            self.assertIsNone(cases[name].tiles)


# --------------------------------------------------------------------------
# The strata, the floor and the sample
# --------------------------------------------------------------------------


def _resolver(index, cells=None, token="resolve:east:e") -> "probe.Asked":
    laid = {O: "minecraft:piston[extended=false,facing=east]", **(cells or {})}
    return probe.Asked("resolver", index, O, pr._laid(laid), (token,))


class StratumTests(unittest.TestCase):

    def test_each_written_answer_is_stratified_in_its_words(self):
        twelve = ";".join(f"{x},0,0" for x in range(1, 13))
        self.assertEqual(probe.stratum(_resolver(3), ("0|1,0,0|",)), "uniform,e,blocked")
        self.assertEqual(probe.stratum(_resolver(9000), (f"1|{twelve}|",)),
                         "blob,e,moved,pushed:12,destroyed:0")
        self.assertEqual(
            probe.stratum(_resolver(15000, {(1, 0, 0): probe.SLIME}, "resolve:east:r"),
                          ("1|1,0,0;1,1,0|2,0,0;3,0,0",)),
            "long,r,moved,pushed:2-5,destroyed:2+,bent,sticky")
        self.assertEqual(probe.stratum(_resolver(19000), ("1||1,0,0",), True),
                         "ushape,e,moved,pushed:0,destroyed:1,reordered")
        jammed = probe.Asked(
            "piston", 0, O, pr._laid({O: "minecraft:piston[extended=false,facing=up]"}),
            ("quasi:up", "neighbor"))
        self.assertEqual(probe.stratum(jammed, ("1", "none")), "retracted,quasi:1,none")
        self.assertEqual(probe.stratum(jammed, ("1", "event:0:up")),
                         "retracted,quasi:1,event:0")
        head = probe.Asked(
            "piston", 1, O,
            pr._laid({O: "minecraft:piston_head[facing=up,short=false,type=normal]"}),
            ("survives", "neighbor", *(f"shape:{side}" for side in redstone.SIDES)))
        said = ("0", "none", "air", "same", "same", "same", "same", "same")
        self.assertEqual(probe.stratum(head, said), "head,survives:0,behind:air")

    def test_the_required_strata_are_the_ones_listed(self):
        self.assertEqual(
            probe.REQUIRED["resolver"],
            (("e", "blocked"), ("r", "blocked"), ("e", "moved", "pushed:12"),
             ("e", "moved", "destroyed:1"), ("r", "moved", "destroyed:1"),
             ("e", "moved", "bent"), ("r", "moved", "bent")))
        self.assertEqual(
            probe.REQUIRED["piston"],
            (("retracted", "quasi:1", "none"), ("retracted", "quasi:1", "event:0"),
             ("extended", "quasi:0", "event:1"), ("head", "survives:0")))
        faults = probe.required_faults("piston", ["retracted,quasi:1,none",
                                                  "head,survives:0,behind:air"])
        self.assertEqual(faults, ["the piston corpus holds no retracted,quasi:1,event:0 "
                                  "case",
                                  "the piston corpus holds no extended,quasi:0,event:1 "
                                  "case"])

    def test_a_stand_in_whose_reorder_changes_a_list_is_reordered(self):
        class StandIn:
            def __init__(self):
                self.to_push = [(1, 0, 0), (2, 0, 0), (1, 1, 0)]

            def reorder(self, added, hit):
                self.to_push[:] = self.to_push[::-1]

        def structure(view, cell, facing, *, extending):
            found = redstone._Resolver()
            found.reorder(1, 0)
            return _Structure(cell, facing, extending, True, tuple(found.to_push), ())

        with _fake_motion(structure=structure), \
                mock.patch.object(redstone, "_Resolver", StandIn, create=True):
            self.assertTrue(lc.reordered(lc.view_of({}), O, "east", True))
            self.assertIs(vars(StandIn)["reorder"].__name__, "reorder")

    def test_a_stand_in_whose_reorder_is_the_identity_is_not(self):
        class StandIn:
            def __init__(self):
                self.to_push = [(1, 0, 0), (2, 0, 0)]

            def reorder(self, added, hit):
                pass

        def structure(view, cell, facing, *, extending):
            found = redstone._Resolver()
            found.reorder(1, 0)
            return _Structure(cell, facing, extending, True, tuple(found.to_push), ())

        with _fake_motion(structure=structure), \
                mock.patch.object(redstone, "_Resolver", StandIn, create=True):
            self.assertFalse(lc.reordered(lc.view_of({}), O, "east", True))
            self.assertEqual(vars(StandIn)["reorder"].__name__, "reorder")

    def test_an_inherited_reorder_is_put_back_as_inherited(self):
        class Base:
            def reorder(self, added, hit):
                self.to_push.reverse()

        class StandIn(Base):
            def __init__(self):
                self.to_push = [(1, 0, 0), (2, 0, 0)]

        def structure(view, cell, facing, *, extending):
            found = redstone._Resolver()
            found.reorder(1, 0)
            return _Structure(cell, facing, extending, True, tuple(found.to_push), ())

        with _fake_motion(structure=structure), \
                mock.patch.object(redstone, "_Resolver", StandIn, create=True):
            self.assertTrue(lc.reordered(lc.view_of({}), O, "east", True))
            self.assertNotIn("reorder", vars(StandIn))

    def test_only_extending_u_shapes_count_toward_the_floor(self):
        cases = [_resolver(18432), _resolver(18433, token="resolve:east:r"),
                 _resolver(100), _resolver(18434)]
        self.assertEqual(probe.reordered_count(cases, [True, True, True, False]), 1)

    def test_under_the_floor_the_run_refuses_in_its_words(self):
        self.assertIsNone(probe.floor_fault(256))
        self.assertEqual(probe.floor_fault(255),
                         "the resolver corpus holds 255 reordered cases among its "
                         "constructed collisions, under 256: they do not collide")
        code, out, _err = _run(["--version", GAME_VERSION, "--grid"],
                               floor=probe.REORDERED_FLOOR)
        self.assertEqual(code, 1)
        self.assertIn("the resolver corpus holds 0 reordered cases among its constructed "
                      "collisions, under 256: they do not collide", out)
        self.assertIn("nothing written", out)

    def test_an_empty_required_stratum_refuses_the_run(self):
        code, out, _err = _run(["--version", GAME_VERSION, "--grid"],
                               required={"piston": (("head", "survives:0"),)})
        self.assertEqual(code, 1)
        self.assertIn("the piston corpus holds no head,survives:0 case", out)


class SampleTests(unittest.TestCase):

    def test_the_lowest_index_of_every_stratum_then_index_order_to_the_cap(self):
        strata = ["b", "a", "b", "c", "a", "b", "b", "b"]
        cases = list(range(len(strata)))
        with mock.patch.dict(probe.CAPS, {"resolver": 5}):
            chosen, found = probe.sample("resolver", cases, None, strata)
        self.assertEqual(found, ("a", "b", "c"))
        self.assertEqual(chosen, (0, 1, 2, 3, 4))
        strata = ["a", "a", "a", "a", "b", "a", "c"]
        with mock.patch.dict(probe.CAPS, {"resolver": 4}):
            chosen, _found = probe.sample("resolver", list(range(7)), None, strata)
        self.assertEqual(chosen, (0, 1, 4, 6))

    def test_a_cap_below_the_strata_refuses(self):
        with mock.patch.dict(probe.CAPS, {"piston": 2}), \
                self.assertRaises(SystemExit) as raised:
            probe.sample("piston", [0, 1, 2], None, ["a", "b", "c"])
        self.assertIn("3 strata, past its cap of 2", str(raised.exception))

    def test_every_hand_case_is_kept(self):
        self.assertEqual(probe.sample("hand", [1, 2, 3], None), ((0, 1, 2), ()))

    def test_the_strata_are_worked_out_where_none_are_given(self):
        cases = [_resolver(1), _resolver(2)]
        chosen, found = probe.sample("resolver", cases, [("0|1,0,0|",), ("0||",)])
        self.assertEqual(found, ("uniform,e,blocked",))
        self.assertEqual(chosen, (0, 1))


# --------------------------------------------------------------------------
# The exchange
# --------------------------------------------------------------------------


class ExchangeTests(_Scratch):

    def _lines(self, name):
        with open(os.path.join(self.dir, name), encoding="utf-8") as handle:
            return handle.read()

    def test_the_world_and_the_virtual_sweeps_are_written_for_each_world(self):
        with mock.patch.object(probe, "PUSHABLE_BLOCKS", FEW_BLOCKS):
            case = probe.pushable_cases()[0]
        for world, line in ((lc.OVERWORLD, "-64 384 0.0 0.0 59999968.0\n"),
                            (lc.NETHER, "0 256 0.0 0.0 59999968.0\n"),
                            (lc.SMALL, "-64 384 0.5 0.5 5.0\n")):
            pr.write_exchange(self.dir, [case], premises=probe.PREMISES, world=world,
                              virtual=lc.VIRTUAL)
            self.assertEqual(self._lines("level.txt"), line, world.name)
            self.assertEqual(self._lines("virtual.txt"), "pushable\nrows\n")
        self.assertIn("net.minecraft.world.level.block.piston.PistonStructureResolver "
                      "reorderListAtCollision\n", self._lines("premises.txt"))

    def test_with_no_world_neither_is_written(self):
        case = probe.hand_cases()[0]
        pr.write_exchange(self.dir, [case], world=lc.OVERWORLD, virtual=lc.VIRTUAL)
        pr.write_exchange(self.dir, [case])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "level.txt")))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "virtual.txt")))

    def test_ask_grid_states_the_world_and_the_virtual_sweeps_to_the_java(self):
        with mock.patch.object(probe, "PUSHABLE_BLOCKS", FEW_BLOCKS):
            cases = [probe.pushable_cases()[5], probe.hand_cases()[0]]
        seen = {}

        def run(command, cwd, **_):
            seen["command"] = command
            seen["level"] = self._lines("level.txt")
            seen["virtual"] = self._lines("virtual.txt")
            with open(os.path.join(cwd, "answers.tsv"), "w", encoding="utf-8") as out:
                for made in cases:
                    out.write("\t".join([made.sweep, str(made.index),
                                         *_fake_model(made)]) + "\n")
            for name in ("premises.tsv", "overridden.txt"):
                with open(os.path.join(cwd, name), "w", encoding="utf-8") as out:
                    out.write("")
            return subprocess.CompletedProcess(command, 0, "")

        with mock.patch.object(pr.subprocess, "run", run):
            found = probe.ask_grid(cases, [], self.dir, lc.NETHER)
        self.assertEqual(seen["level"], "0 256 0.0 0.0 59999968.0\n")
        self.assertEqual(seen["virtual"], "pushable\nrows\n")
        self.assertEqual(seen["command"][-2:], [pr.PROBE_JAVA, self.dir])
        self.assertEqual(found.answers, [_fake_model(made) for made in cases])

    def test_a_cell_past_the_reach_and_a_virtual_resolve_refuse_before_any_launch(self):
        far = probe.Asked("resolver", 7, O, {(0, 0, 15): pr._state(probe.STONE)},
                          ("resolve:east:e",))
        virtual = probe.Asked("rows", 3, O, {}, ("resolve:east:e",))
        self.assertEqual(probe.precondition_faults({"resolver": [far], "rows": [virtual]}),
                         ["resolver 7: the cell (0, 0, 15) is 15 from its center, past the "
                          "site's reach of 14",
                          "rows 3: a virtual case asks resolve:east:e: only push is asked "
                          "of a state nothing placed"])
        game = _Game()
        with mock.patch.object(probe, "piston_case", lambda index: far):
            code, _out, err = _run(["--version", GAME_VERSION, "--grid"], game=game)
        self.assertEqual(code, 2)
        self.assertIn("past the site's reach of 14", err)
        self.assertEqual(game.asked, [])
        with self.assertRaises(SystemExit) as raised:
            pr.write_exchange(self.dir, [virtual], world=lc.OVERWORLD, virtual=lc.VIRTUAL)
        self.assertIn("only push is asked of a state nothing placed", str(raised.exception))


# --------------------------------------------------------------------------
# The gates over the grid
# --------------------------------------------------------------------------


class GateTests(_Scratch):

    def test_the_grid_agreeing_writes_nothing_and_says_so(self):
        game = _Game()
        code, out, _err = _run(["--version", GAME_VERSION, "--grid"], game=game)
        self.assertEqual(code, 0, out)
        self.assertIn("the test server was not asked: nothing written", out)
        self.assertEqual([name for name, _count in game.asked],
                         [lc.OVERWORLD.name, lc.NETHER.name, lc.SMALL.name])
        self.assertEqual(sum(count for _name, count in game.asked),
                         48 + 312 + SMALL_COUNTS["resolver"] + SMALL_COUNTS["piston"]
                         + sum(len(lc.states_of(block)) for block in SERVER_BLOCKS))

    def test_l1_one_answer_changed_refuses_and_prints_the_case(self):
        def change(made, said):
            if made.sweep == "piston" and made.index == 3:
                said[1] = "event:0:up"
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--grid"], game=_Game(change))
        self.assertEqual(code, 1)
        self.assertIn("1 answers disagree with the game; nothing written", out)
        self.assertIn("piston 3 neighbor: the game event:0:up, the model none", out)
        self.assertIn("piston 3: (", out)

    def test_l2_a_stated_answer_the_game_does_not_give_refuses(self):
        def changed(made):
            said = list(_fake_model(made))
            if made.name == "a_stone_is_pushed":
                said[0] = "1|1,0,0;2,0,0|"
            return tuple(said)

        code, out, _err = _run(["--version", GAME_VERSION, "--grid"],
                               game=_Game(model=changed), model=changed)
        self.assertEqual(code, 1)
        self.assertIn("hand case a_stone_is_pushed: the game answers resolve:east:e "
                      "1|1,0,0;2,0,0|, and the case states 1|1,0,0|", out)

    def test_l2_a_twin_that_answers_alike_refuses(self):
        one = probe.Asked("hand", 0, O, {}, ("quasi:east", "neighbor"), name="one",
                          expect={}, twin="other")
        other = probe.Asked("hand", 1, O, {}, ("neighbor",), name="other", expect={},
                            twin="one")
        faults = probe.hand_faults([one, other], [("1", "none"), ("none",)])
        self.assertEqual(faults, [
            "hand case one and its twin other answer every question they share alike: "
            "the pair shows nothing",
            "hand case other and its twin one answer every question they share alike: "
            "the pair shows nothing"])
        self.assertEqual(probe.hand_faults([one, other], [("1", "none"), ("event:0:east",)]),
                         [])
        lone = one._replace(twin="nobody")
        self.assertEqual(probe.hand_faults([lone], [("1", "none")]),
                         ["hand case one names the twin nobody, which is no hand case "
                          "asked"])

    def test_dump_inside_the_repository_refuses(self):
        inside = os.path.join(_ROOT, "fixtures", "dumped")
        code, _out, err = _run(["--version", GAME_VERSION, "--grid", "--dump", inside])
        self.assertEqual(code, 2)
        self.assertIn(f"--dump {inside} is inside the repository: name a scratch "
                      f"directory", err)
        self.assertFalse(os.path.exists(inside))
        self.assertFalse(probe._inside_repository(self.dir))
        self.assertTrue(probe._inside_repository(_ROOT))
        # Another spelling of the checkout's path, where the file system
        # folds case, is the same directory and refused all the same.
        other = _ROOT.swapcase()
        if other != _ROOT and os.path.exists(other) and os.path.samefile(other, _ROOT):
            self.assertTrue(probe._inside_repository(os.path.join(other, "fixtures", "d")))
            code, _out, err = _run(["--version", GAME_VERSION, "--grid", "--dump",
                                    os.path.join(other, "fixtures", "dumped")])
            self.assertEqual(code, 2)
            self.assertIn("is inside the repository", err)

    def test_dump_without_grid_refuses(self):
        code, _out, err = _run(["--version", GAME_VERSION, "--dump", self.dir])
        self.assertEqual(code, 2)
        self.assertIn("--dump is a --grid run's", err)

    def test_a_redstone_fixture_of_another_game_refuses(self):
        code, _out, err = _run(["--version", GAME_VERSION, "--grid"],
                               redstone_why="fixtures/redstone.json is 26.2's")
        self.assertEqual(code, 2)
        self.assertIn("fixtures/redstone.json is 26.2's", err)
        with mock.patch.object(probe, "read_redstone",
                               lambda path: types.SimpleNamespace(game="26.2")):
            self.assertEqual(probe.redstone_why("x", GAME_VERSION),
                             f"fixtures/redstone.json is 26.2's and the game asked is "
                             f"{GAME_VERSION}: rerun probe_redstone.py --version "
                             f"{GAME_VERSION} first")
        why = probe.redstone_why(os.path.join(self.dir, "none.json"), GAME_VERSION)
        self.assertTrue(why.startswith("fixtures/redstone.json does not read back"), why)

    def test_a_model_not_there_refuses_but_for_a_dump(self):
        code, _out, err = _run(["--version", GAME_VERSION, "--grid"],
                               ready="heaton_voxel.craft.motion does not import")
        self.assertEqual(code, 2)
        self.assertIn("the model cannot be compared yet, and --dump asks the game alone",
                      err)

    def test_a_dump_writes_the_exchange_and_compares_nothing(self):
        compared = []

        def model(made):
            compared.append(made)
            return _fake_model(made)

        def run(command, cwd, **_):
            lines = []
            with open(os.path.join(cwd, "cases.tsv"), encoding="utf-8") as handle:
                for line in handle:
                    sweep, index, _center, _cells, asks = line.rstrip("\n").split("\t")
                    lines.append("\t".join([sweep, index, *("1" for _ in asks.split(";"))]))
            with open(os.path.join(cwd, "answers.tsv"), "w", encoding="utf-8") as out:
                out.write("".join(line + "\n" for line in lines))
            for name in ("premises.tsv", "overridden.txt"):
                with open(os.path.join(cwd, name), "w", encoding="utf-8") as out:
                    out.write("x\n" if name == "overridden.txt" else "")
            return subprocess.CompletedProcess(command, 0, "")

        stale = os.path.join(self.dir, "small")
        os.makedirs(stale)
        with open(os.path.join(stale, "answers.tsv.failed"), "w") as handle:
            handle.write("an earlier run's refusal\n")
        with mock.patch.object(pr.subprocess, "run", run):
            code, out, _err = _run(["--version", GAME_VERSION, "--grid", "--dump",
                                    self.dir], game=probe.ask_grid, model=model,
                                   ready="the model has no motion.structure")
        self.assertEqual(code, 0, out)
        self.assertEqual(compared, [])
        for slug in ("overworld", "the_nether", "small"):
            for name in ("states.txt", "cases.tsv", "answers.tsv", "level.txt",
                         "virtual.txt"):
                self.assertTrue(os.path.exists(os.path.join(self.dir, slug, name)),
                                (slug, name))
        self.assertIn("the reordered stratum was not counted: the model has no "
                      "motion.structure; nothing refused for it", out)
        self.assertIn("compared with nothing; nothing written in the repository", out)

    def test_a_refusal_of_the_game_side_is_exit_two(self):
        def refused(cases, classpath, work, world):
            raise pr.GameFailed("the game side refused: a world read")

        code, _out, err = _run(["--version", GAME_VERSION, "--grid"], game=refused)
        self.assertEqual(code, 2)
        self.assertIn("the game side refused: a world read", err)

    def test_stale_tables_refuse_before_the_game_is_asked(self):
        game = _Game()
        with mock.patch.object(pr, "GAME_VERSION", "26.2"):
            code, _out, err = _run(["--version", GAME_VERSION, "--grid"], game=game)
        self.assertEqual(code, 2)
        self.assertIn("rerun probe_block_shapes.py", err)
        self.assertEqual(game.asked, [])


# --------------------------------------------------------------------------
# The test server's gates
# --------------------------------------------------------------------------


class ServerGateTests(_Scratch):
    """L3 and L4, over a stood-in test server, and the run that asks it."""

    def test_a_run_without_grid_asks_the_server_and_writes_the_fixture(self):
        game = _Game()
        server = _Server(game)
        out = os.path.join(self.dir, "level_stage.json")
        code, text, _err = _run(["--version", GAME_VERSION], game=game, server=server,
                                out=out)
        self.assertEqual(code, 0, text)
        self.assertEqual(server.asked, [(lc.OVERWORLD.name, 48 + 156 + 48 + 24 + sum(
            len(lc.states_of(block)) for block in SERVER_BLOCKS) + 6),
            (lc.NETHER.name, 52)])
        self.assertIn("wrote ", text)
        self.assertIn("not asked: what a stroke moves once it starts, any tick, any entity",
                      text)
        self.assertIn("re-asked: 6 cases of fixtures/redstone.json", text)
        self.assertTrue(os.path.exists(out))

    def test_l3_a_recorder_answer_changed_refuses(self):
        def change(which, made, said):
            if which == "recorder" and made.sweep == "piston" and made.index == 2:
                said[1] = "event:0:up"
            return said

        game = _Game()
        code, out, _err = _run(["--version", GAME_VERSION], game=game,
                               server=_Server(game, change))
        self.assertEqual(code, 1)
        self.assertIn("piston 2, neighbor: the grid answers none and the test server "
                      "event:0:up (through the recorder)", out)
        self.assertIn("the grid and the test server part on 1 answers; nothing written", out)

    def test_l3_a_real_answer_changed_refuses(self):
        def change(which, made, said):
            if which == "real" and made.name == "power_in_front_powers_nothing":
                said[0] = "1"
            return said

        game = _Game()
        code, out, _err = _run(["--version", GAME_VERSION], game=game,
                               server=_Server(game, change))
        self.assertEqual(code, 1)
        self.assertIn(", quasi:east: the grid answers 0 and the test server 1 (asked of the "
                      "ServerLevel itself)", out)

    def test_l3_a_seen_part_is_no_fault_of_the_level_itself_and_one_of_the_recorder(self):
        made = probe.Asked("update", 3, O, {}, ("w:north", "shape:up"))
        grid = {("update", 3): ("0+saw:Entity@0,0,0", "same")}
        self.assertEqual(probe.server_faults([made], grid,
                                             {("update", 3): ("0+saw:Entity@0,0,0", "same")},
                                             {("update", 3): ("0", "-")}), [])
        self.assertEqual(probe.server_faults([made], grid,
                                             {("update", 3): ("0", "same")},
                                             {("update", 3): ("0", "-")}),
                         ["update 3, w:north: the grid answers 0+saw:Entity@0,0,0 and the "
                          "test server 0 (through the recorder)"])
        self.assertEqual(probe.server_faults([made], grid,
                                             {("update", 3): ("0+saw:Entity@0,0,0", "same")},
                                             {("update", 3): ("0+saw:Entity@0,0,0", "-")}),
                         ["update 3, w:north: the grid answers 0 and the test server "
                          "0+saw:Entity@0,0,0 (asked of the ServerLevel itself)"])
        # A question that may write is never asked of the level itself.
        self.assertEqual(probe.server_faults([made], grid,
                                             {("update", 3): ("0+saw:Entity@0,0,0", "same")},
                                             {("update", 3): ("0", "same")}),
                         ["update 3, shape:up: the grid answers - and the test server same "
                          "(asked of the ServerLevel itself)"])

    def test_l3_a_re_asked_case_is_held_to_its_committed_answers(self):
        first = [case for case in _redstone().cases if case.sweep == "update"][0]

        def change(which, made, said):
            if which == "recorder" and (made.sweep, made.index) == (first.sweep, first.index):
                said[0] = "otherwise"
            return said

        game = _Game()
        code, out, _err = _run(["--version", GAME_VERSION], game=game,
                               server=_Server(game, change))
        self.assertEqual(code, 1)
        self.assertIn(f"update {first.index}, {first.asks[0]}: the grid answers "
                      f"{first.game[0]} and the test server otherwise (through the "
                      f"recorder)", out)

    def test_l4_the_states_one_short_refuses(self):
        game = _Game()
        states = sum(len(lc.states_of(block)) for block in SERVER_BLOCKS)
        code, _out, err = _run(["--version", GAME_VERSION], game=game, server=_Server(
            game, levels={lc.OVERWORLD.name: {"states": states - 1}}))
        self.assertEqual(code, 2)
        self.assertIn(f"the game has {states - 1} block states and the sweep asked "
                      f"{states}: rerun probe_block_shapes.py --version {GAME_VERSION} "
                      f"first", err)

    def test_l4_another_floor_refuses(self):
        game = _Game()
        code, _out, err = _run(["--version", GAME_VERSION], game=game, server=_Server(
            game, levels={lc.NETHER.name: {"floor": -64}}))
        self.assertEqual(code, 2)
        self.assertIn("the test server's minecraft:the_nether is -64..255 bordered", err)
        self.assertIn("and the exchange's world 0..255 bordered", err)

    def test_l4_another_top_or_border_refuses(self):
        game = _Game()
        code, _out, err = _run(["--version", GAME_VERSION], game=game, server=_Server(
            game, levels={lc.NETHER.name: {"top": 128}}))
        self.assertEqual(code, 2)
        self.assertIn("the test server's minecraft:the_nether is 0..128 bordered", err)
        border = list(lc.NETHER.border)
        moved = [*border[:-1], border[-1] - 2]
        code, _out, err = _run(["--version", GAME_VERSION], game=game, server=_Server(
            game, levels={lc.OVERWORLD.name: {"border": moved}}))
        self.assertEqual(code, 2)
        self.assertIn(f"the test server's {lc.OVERWORLD.name} is "
                      f"{lc.OVERWORLD.floor}..{lc.OVERWORLD.top} bordered {moved}", err)
        self.assertNotIn("minecraft:the_nether is", err)

    def test_l4_an_answer_missing_or_short_refuses(self):
        game = _Game()
        code, _out, err = _run(["--version", GAME_VERSION], game=game,
                               server=_Server(game, drop=(lc.NETHER.name,)))
        self.assertEqual(code, 2)
        self.assertIn("the test server gave no answer for minecraft:the_nether", err)
        code, _out, err = _run(["--version", GAME_VERSION], game=game, server=_Server(
            game, levels={lc.NETHER.name: {"cases": 51, "error": "a virtual case asks x"}}))
        self.assertEqual(code, 2)
        self.assertIn("the test server refused minecraft:the_nether: a virtual case asks x",
                      err)
        self.assertIn("the test server answered 51 cases of minecraft:the_nether, and 52 "
                      "were sent", err)

    def test_a_refusal_of_the_server_is_exit_two(self):
        def refused(exchanges, version, keep=False):
            raise pr.GameFailed("26.3's test server: level_stage#1: sweep kind asks: no "
                                "such kind")

        code, _out, err = _run(["--version", GAME_VERSION], server=refused)
        self.assertEqual(code, 2)
        self.assertIn("sweep kind asks: no such kind", err)

    def test_a_driver_that_moves_while_asked_refuses(self):
        readings = iter([_digests(), {**_digests(), "level_stage": "9" * 64}])
        code, _out, err = _run(["--version", GAME_VERSION], digests=lambda: next(readings))
        self.assertEqual(code, 2)
        self.assertIn("tools/gametest/LevelStage.java changed while the level stage was "
                      "asked, so its answers name no one driver: run again", err)
        self.assertEqual(probe.driver_moved(_digests(), _digests()), [])

    def test_the_exchanges_leave_the_small_world_and_the_grid_alone_out(self):
        by_sweep = {"hand": probe.hand_cases(), "pushable": (), "rows": probe.rows_cases(),
                    "resolver": (), "piston": ()}
        reasked = probe.reask_cases(_redstone())
        exchanges = probe.server_exchanges(by_sweep, reasked)
        self.assertEqual([world for world, _cases in exchanges], [lc.OVERWORLD, lc.NETHER])
        worlds = {made.world for _world, cases in exchanges for made in cases}
        self.assertNotIn(lc.SMALL.name, worlds)
        self.assertEqual(exchanges[0][1][-len(reasked):], list(reasked))
        name = probe.hand_cases()[46].name
        with mock.patch.object(probe, "GRID_ALONE", frozenset([name])):
            alone = probe.server_exchanges(by_sweep, reasked)
        self.assertNotIn(name, {made.name for made in alone[0][1]})
        self.assertEqual(len(alone[0][1]), len(exchanges[0][1]) - 1)

    def test_ask_server_writes_each_exchange_and_reads_both_answer_files(self):
        hand = probe.hand_cases()[:2]
        rows = [made for made in probe.rows_cases() if made.world == lc.NETHER.name][:2]
        exchanges = [(lc.OVERWORLD, list(hand)), (lc.NETHER, rows)]
        seen = {}

        def run(cases, version, *, memory, timeout, keep):
            (sweep,) = cases
            seen["scenario"] = sweep.scenario()
            seen["memory"], seen["timeout"] = memory, timeout
            answers = []
            for request, (world, made) in zip(sweep.cases, exchanges):
                with open(os.path.join(request["dir"], "level.txt"), encoding="utf-8") as h:
                    seen.setdefault("levels", []).append(h.read())
                for name, real in (("answers.tsv", False), ("answers-real.tsv", True)):
                    with open(os.path.join(request["dir"], name), "w", encoding="utf-8") as h:
                        for each in made:
                            h.write("\t".join([each.sweep, str(each.index),
                                               *("-" if real else "x" for _ in each.asks)])
                                    + "\n")
                answers.append({"name": request["name"], "dimension": world.name})
            return game_harness.HarnessRun(0, 1.0, "/nowhere", results={
                probe.SWEEP_ID: [{"answers": answers, "site": [1, 200, 2],
                                  "seconds": 0.5}]})

        with mock.patch.object(probe.game_harness, "run", run):
            served = probe.ask_server(exchanges, GAME_VERSION)
        self.assertEqual(seen["scenario"]["kind"], "asks")
        self.assertEqual([case["dimension"] for case in seen["scenario"]["cases"]],
                         [lc.OVERWORLD.name, lc.NETHER.name])
        self.assertEqual(seen["levels"], ["-64 384 0.0 0.0 59999968.0\n",
                                          "0 256 0.0 0.0 59999968.0\n"])
        self.assertEqual((seen["memory"], seen["timeout"]), (probe.SERVER_MEMORY,
                                                             probe.SERVER_TIMEOUT))
        self.assertEqual(served["recorder"][("hand", 0)], ("x",) * len(hand[0].asks))
        self.assertEqual(served["real"][(rows[1].sweep, rows[1].index)],
                         ("-",) * len(rows[1].asks))
        self.assertEqual(served["site"], [1, 200, 2])
        for request in seen["scenario"]["cases"]:
            self.assertFalse(os.path.exists(request["dir"]))

    def test_ask_server_refuses_a_driver_that_moved_while_it_ran(self):
        def run(cases, version, **_):
            return game_harness.HarnessRun(0, 1.0, "/nowhere", results={
                probe.SWEEP_ID: [{"answers": [], "site": None, "seconds": 0.1}]})

        readings = iter([_digests(), {**_digests(), "probe": "9" * 64}])
        with mock.patch.object(probe.game_harness, "run", run), \
                mock.patch.object(probe, "driver_digests", lambda: next(readings)), \
                self.assertRaises(pr.GameFailed) as raised:
            probe.ask_server([(lc.NETHER, [])], GAME_VERSION)
        self.assertIn("tools/gametest/RedstoneProbe.java changed while the level stage "
                      "was asked", str(raised.exception))

    def test_ask_server_names_a_harness_fault(self):
        def run(cases, version, **_):
            return game_harness.HarnessRun(1, 1.0, "/nowhere",
                                           faults=["the server exited 1"])

        with mock.patch.object(probe.game_harness, "run", run), \
                self.assertRaises(pr.GameFailed) as raised:
            probe.ask_server([(lc.NETHER, [])], GAME_VERSION)
        self.assertEqual(str(raised.exception),
                         f"{GAME_VERSION}'s test server: the server exited 1")


# --------------------------------------------------------------------------
# The fixture: composed, held to the one it replaces, read back
# --------------------------------------------------------------------------


_WRITTEN: list = []


def _fixture_text() -> str:
    """The fixture a run over the cut-down sweeps writes, made once a
    process."""
    if not _WRITTEN:
        scratch = tempfile.mkdtemp(prefix="probe-level-fixture-")
        try:
            out = os.path.join(scratch, "level_stage.json")
            code, text, _err = _run(["--version", GAME_VERSION], out=out)
            assert code == 0, text
            with open(out, encoding="utf-8") as handle:
                _WRITTEN.append(handle.read())
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    return _WRITTEN[0]


class FixtureGateTests(_Scratch):
    """The write, ``--check``, a second run, L5 and L6."""

    def setUp(self):
        super().setUp()
        self.out = os.path.join(self.dir, "level_stage.json")

    def _written(self):
        text = _fixture_text()
        with open(self.out, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return text

    def test_a_second_run_writes_nothing_and_check_writes_nothing(self):
        text = self._written()
        stat = os.stat(self.out)
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 0, out)
        self.assertIn("already as composed: nothing written", out)
        for name in lc.SWEEPS:
            self.assertIn(f"gate L5: the sweep {name} came out as committed", out)
        os.remove(self.out)
        code, out, _err = _run(["--version", GAME_VERSION, "--check"], out=self.out)
        self.assertEqual(code, 0, out)
        self.assertIn("--check: nothing written", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertTrue(text)
        self.assertGreater(stat.st_size, 0)

    def test_grid_writes_nothing_and_says_so(self):
        code, out, _err = _run(["--version", GAME_VERSION, "--grid"], out=self.out)
        self.assertEqual(code, 0)
        self.assertIn("the test server was not asked: nothing written", out)
        self.assertFalse(os.path.exists(self.out))

    def _edited(self, edit):
        document = json.loads(self._written())
        edit(document)
        with open(self.out, "w", encoding="utf-8") as handle:
            handle.write(probe.compose(lc.read_level_stage(text=json.dumps(document)))
                         if edit is not None else json.dumps(document))

    def test_l5_a_committed_sweep_that_moved_refuses(self):
        def edit(document):
            document["sweeps"]["piston"]["answers"] = "f" * 64

        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            self._edited(edit)
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn(f"the sweep piston came out otherwise than committed for "
                      f"{GAME_VERSION}: its record's answers: '{'f' * 64}' committed", out)
        self.assertIn("; nothing written", out)

    def test_l5_a_committed_case_that_moved_refuses(self):
        def edit(document):
            for case in document["cases"]:
                if case["sweep"] == "rows":
                    case["center"] = [case["center"][0], case["center"][1],
                                      case["center"][2]]
                    case["index"] += 100000
                    break

        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            self._edited(edit)
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn("the sweep rows came out otherwise than committed", out)
        self.assertIn("its committed cases:", out)

    def test_l5_a_fixture_of_another_game_holds_nothing(self):
        def edit(document):
            document["game"] = "26.2"

        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            self._edited(edit)
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 0, out)
        self.assertIn("is 26.2's, not 26.3's: the sweeps are held only to a fixture of the "
                      "game asked", out.replace(GAME_VERSION, "26.3"))
        self.assertIn("wrote ", out)

    def test_l5_an_unreadable_fixture_refuses(self):
        with open(self.out, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn("cannot be read", out)
        self.assertIn("restore it or move it aside; nothing written", out)
        with open(self.out, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "{not json")
        with open(self.out, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"game": GAME_VERSION, "cases": []}))
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn(f"is {GAME_VERSION}'s and does not read back", out)

    def test_l5_a_run_that_would_drop_an_older_game_refuses(self):
        def edit(document):
            document["older"] = {"26.2": {"data_version": 4903, "states": 1,
                                          "raw_differ": 0, "blocks": [], "reactions": {}}}

        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            self._edited(edit)
        code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn("the committed fixture holds what 26.2 was asked, and this run does "
                      "not ask it: give --older 26.2; nothing written", out)
        code, out, _err = _run(["--version", GAME_VERSION, "--check"], out=self.out)
        self.assertEqual(code, 0, out)

    def test_l6_a_case_the_model_answers_otherwise_on_reading_back_refuses(self):
        text = self._written()
        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            with mock.patch.object(probe, "model_answers",
                                   lambda made: ("otherwise",) * len(made.asks)), \
                    self.assertRaises(probe.ReadBack) as raised:
                probe.read_back(text)
            self.assertIn("otherwise than it was composed with", str(raised.exception))
            with mock.patch.object(probe, "model_answers", _fake_model), \
                    self.assertRaises(probe.ReadBack) as raised:
                probe.read_back(text.replace('\n  "game"', '\n    "game"', 1))
            self.assertEqual(str(raised.exception),
                             "the fixture read back composes to another text")
            with mock.patch.object(probe, "model_answers", _fake_model):
                self.assertEqual(probe.compose(probe.read_back(text)), text)

    def test_l6_refuses_the_run(self):
        with mock.patch.object(probe, "read_back",
                               mock.Mock(side_effect=probe.ReadBack("the fixture read back "
                                                                    "composes to another "
                                                                    "text"))):
            code, out, _err = _run(["--version", GAME_VERSION], out=self.out)
        self.assertEqual(code, 1)
        self.assertIn("the fixture read back composes to another text", out)
        self.assertFalse(os.path.exists(self.out))


class ComposeTests(_Scratch):
    """The composed text."""

    @classmethod
    def setUpClass(cls):
        cls.text = _fixture_text()

    def test_composed_twice_is_the_same_bytes(self):
        with mock.patch.object(lc, "BLOCK_IDS", frozenset(SERVER_BLOCKS)):
            document = lc.read_level_stage(text=self.text)
            self.assertEqual(probe.compose(document), self.text)
            self.assertEqual(probe.compose(lc.read_level_stage(text=probe.compose(document))),
                             self.text)

    def test_its_keys_are_in_order(self):
        document = json.loads(self.text)
        self.assertEqual(list(document), list(lc._TOP))
        self.assertEqual(list(document["drivers"]),
                         ["bench", "level_stage", "probe", "protocol"])
        self.assertEqual(document["drivers"]["protocol"], game_harness.PROTOCOL)
        self.assertEqual(list(document["sweeps"]), list(lc.SWEEPS))
        self.assertEqual(list(document["sweeps"]["piston"]),
                         ["seed", "count", "sample", "asks", "real", "inputs", "answers",
                          "strata", "asked"])
        self.assertEqual(list(document["pushable"]), ["asks", "patterns", "blocks", "split"])
        self.assertEqual(document["stages"]["level"]["why"], probe.LEVEL_WHY)
        self.assertEqual(document["stages"]["grid"]["why"], probe.GRID_WHY)
        self.assertEqual(document["sweeps"]["rows"]["grid_alone"], [lc.SMALL.name])
        self.assertEqual(document["sweeps"]["resolver"]["reordered"], 0)
        self.assertNotIn("grid_alone", document["sweeps"]["hand"])
        self.assertEqual(document["reask"]["of"], "fixtures/redstone.json")
        self.assertEqual(set(document["stages"]["level"]["worlds"]),
                         {lc.OVERWORLD.name, lc.NETHER.name})

    def test_the_cases_and_the_pushable_blocks_stand_one_to_a_line(self):
        lines = self.text.split("\n")
        document = json.loads(self.text)
        for case in document["cases"]:
            self.assertIn("    " + probe._compact(case) + ("," if case is not
                                                           document["cases"][-1] else ""),
                          lines)
        for block, number in document["pushable"]["blocks"].items():
            self.assertTrue(any(line.strip().startswith(json.dumps(block) + ": ")
                                for line in lines), block)

    def test_no_site_seconds_or_path_is_in_it(self):
        self.assertNotIn('"site"', self.text)
        self.assertNotIn('"seconds"', self.text)
        self.assertNotIn(tempfile.gettempdir(), self.text)
        self.assertNotIn(os.path.realpath(tempfile.gettempdir()), self.text)
        self.assertNotIn(_ROOT, self.text)

    def test_the_pushable_table_round_trips_and_a_parting_block_is_split(self):
        cases = []
        for block in ("minecraft:stone", "minecraft:piston"):
            for state in lc.states_of(block):
                cases.append(probe.Asked("pushable", len(cases), O, pr._laid({O: state}),
                                         probe.PUSH_ASKS))
        game = [("0" if made.cells[O].properties.get("extended") == "true" else "1",) * 24
                for made in cases]
        table = probe.pushable_table(cases, game)
        self.assertEqual(list(table["blocks"]), ["minecraft:stone"])
        self.assertEqual(list(table["split"]), ["minecraft:piston"])
        self.assertEqual(table["patterns"], ["0" * 24, "1" * 24])
        expanded = lc.expand_pushable(table)
        self.assertEqual(len(expanded), len(cases))
        self.assertEqual(expanded["minecraft:stone"], "1" * 24)

    def test_a_table_that_does_not_expand_to_its_answers_is_refused(self):
        cases = [probe.Asked("pushable", n, O, pr._laid({O: state}), probe.PUSH_ASKS)
                 for n, state in enumerate(lc.states_of("minecraft:stone"))]
        with mock.patch.object(lc, "expand_pushable", lambda table: {}), \
                self.assertRaises(SystemExit) as raised:
            probe.pushable_table(cases, [("1",) * 24])
        self.assertIn("the pushable table does not expand to the answers it was made from",
                      str(raised.exception))


class ReaskTests(unittest.TestCase):
    """The committed cases asked again inside the test server."""

    def test_the_re_asked_cases_are_exactly_the_three_sweeps_committed_cases(self):
        document = _redstone_full()
        found = probe.reask_cases(document)
        held = [case for case in document.cases if case.sweep in probe.REASKED]
        self.assertEqual([(made.sweep, made.index) for made in found],
                         [(case.sweep, case.index) for case in held])
        self.assertEqual(len(found), 672)
        for made, case in zip(found, held):
            self.assertEqual((made.cells, made.asks, made.tiles or None),
                             (case.cells, case.asks, case.tiles or None))
        self.assertTrue(any(made.tiles for made in found))
        self.assertEqual(probe.reask_answers(document)[(held[0].sweep, held[0].index)],
                         held[0].game)

    def test_a_re_asked_cell_past_the_sites_reach_refuses_before_any_launch(self):
        self.assertEqual(probe.reask_faults(probe.reask_cases(_redstone_full())), [])
        made = probe.reask_cases(_redstone())[0]
        x, y, z = made.center
        far = (x + probe.SITE_REACH + 1, y, z)
        wide = made._replace(cells={**made.cells, far: "minecraft:stone"})
        self.assertEqual(probe.reask_faults([wide]), [
            f"{made.sweep} {made.index}: the cell {far} is {probe.SITE_REACH + 1} from "
            f"its center, past the site's reach of {probe.SITE_REACH}"])
        server = _Server(_Game())
        with mock.patch.object(probe, "reask_cases", lambda document: (wide,)):
            code, _out, err = _run(["--version", GAME_VERSION], server=server)
        self.assertEqual(code, 2)
        self.assertIn(f"the cell {far} is {probe.SITE_REACH + 1} from its center", err)
        self.assertIn("1 cases cannot be asked as made; nothing written", err)
        self.assertEqual(server.asked, [])

    def test_the_record_recomputes_from_the_cases(self):
        document = _redstone()
        record = probe.reask_record(document)
        self.assertEqual(record["of"], "fixtures/redstone.json")
        self.assertEqual(record["game"], document.game)
        self.assertEqual(list(record["sweeps"]), list(probe.REASKED))
        for sweep, entry in record["sweeps"].items():
            cases = [case for case in document.cases if case.sweep == sweep]
            self.assertEqual(entry["cases"], len(cases))
            self.assertEqual(entry["asks"], sum(len(case.asks) for case in cases))
            self.assertEqual(entry["inputs"], redstone_cases.digest(
                redstone_cases.inputs_line(case.sweep, case.index, case.center, case.cells,
                                           case.asks, case.tiles) for case in cases))
            self.assertEqual(entry["answers"], redstone_cases.digest(
                redstone_cases.answers_line(case.sweep, case.index, case.game)
                for case in cases))
            self.assertEqual(entry["real"], sum(
                1 for case in cases for token in case.asks
                if token.split("@")[0].split(":")[0] not in ("shape", "neighbor", "tick")))


# --------------------------------------------------------------------------
# The Java, moved to its files, and the test server's path through them
# --------------------------------------------------------------------------

_GAMETEST = os.path.join(_TOOLS, "gametest")


def _java(name: str) -> str:
    with open(os.path.join(_GAMETEST, name), encoding="utf-8") as handle:
        return handle.read()


def _body(text: str, signature: str) -> str:
    """The body of the method ``signature`` opens, by its braces."""
    start = text.index(signature)
    depth, at = 0, text.index("{", start)
    for at in range(at, len(text)):
        if text[at] == "{":
            depth += 1
        elif text[at] == "}":
            depth -= 1
            if depth == 0:
                return text[start:at + 1]
    raise AssertionError(f"no end to {signature}")


class MoveTests(unittest.TestCase):

    def test_the_probe_is_the_files_text_and_asked_through_the_file(self):
        self.assertEqual(pr.PROBE, _java("RedstoneProbe.java"))
        self.assertEqual(pr.PROBE_JAVA, os.path.join(_GAMETEST, "RedstoneProbe.java"))
        self.assertEqual(probe.LEVEL_STAGE_JAVA, os.path.join(_GAMETEST, "LevelStage.java"))

    def test_no_exit_is_on_a_path_the_server_reaches(self):
        text = _java("RedstoneProbe.java")
        self.assertEqual(text.count("System.exit"), 1)
        fail = _body(text, "static void fail(Path dir, String why)")
        self.assertIn("System.exit", fail)
        self.assertLess(fail.index("if (real != null) throw new IllegalStateException(why);"),
                        fail.index("System.exit"))
        stage = _java("LevelStage.java")
        self.assertNotIn("System.exit", stage)

    def test_the_level_stage_never_names_bootstrap(self):
        self.assertNotIn("Bootstrap", _java("LevelStage.java"))
        serve = _body(_java("RedstoneProbe.java"), "static boolean serveSome(")
        self.assertNotIn("Bootstrap", serve)
        self.assertNotIn("TagLoader", serve)

    def test_create_is_static_and_answers_an_execution(self):
        # The driver invokes it by reflection with a null receiver and casts
        # what it answers: anything else escapes its catch as no refusal.
        self.assertRegex(_java("LevelStage.java"),
                         r"public static Bench\.Execution create\(String kind, Bench\.Input "
                         r"input, GameTestHelper helper,\s+Path out, int run\)")
        self.assertIn('kind.equals("asks") ? new Asks(input, helper, out, run) : null',
                      _java("LevelStage.java"))
        self.assertIn("static final class Asks extends Bench.Execution",
                      _java("LevelStage.java"))

    def test_the_server_places_as_the_runner_does_and_asks_as_the_tool_counts(self):
        bench = re.search(r"static final int PLACE_FLAGS = (\d+);", _java("Bench.java"))
        served = re.search(r"static final int PLACE_FLAGS = (\d+);",
                           _java("RedstoneProbe.java"))
        self.assertEqual(served.group(1), bench.group(1))
        writing = re.search(r'WRITING = Set\.of\(([^)]*)\)', _java("RedstoneProbe.java"))
        self.assertEqual(set(re.findall(r'"([a-z]+)"', writing.group(1))), set(lc.WRITING))
        stage = _java("LevelStage.java")
        for key in game_harness.SWEEP_ANSWERS["asks"]:
            self.assertIn(f'"{key}"', stage, key)
        self.assertIn("static final int PLACED = 256;", stage)
        self.assertIn("static final int VIRTUAL = 4096;", stage)

    def test_a_virtual_case_asking_anything_but_push_is_refused_in_the_java(self):
        text = _java("RedstoneProbe.java")
        prepare = _body(text, "static List<Case> prepare(Path dir)")
        self.assertIn('": only push is asked of a state nothing placed"', prepare)
        self.assertIn("the exchange is of a world ", _body(text, "static boolean serveSome("))

    def test_each_case_served_is_cleared_and_a_virtual_cell_is_the_grids(self):
        text = _java("RedstoneProbe.java")
        serve = _body(text, "static boolean serveSome(")
        self.assertIn("hooks.clear(asked);", serve[serve.rindex("} finally {"):])
        handed = _body(text, "static Object handed(String name, String descriptor, "
                             "Object[] args)")
        self.assertIn("boolean placed = current == null || !current.virtual();", handed)
        for read in ("getBlockState", "getFluidState", "getBlockEntity"):
            self.assertIn(f"if (placed && args.length == 1 && args[0] instanceof BlockPos "
                          f"pos) return real.{read}(pos);", handed)

    def test_the_stage_names_a_site_not_loaded_and_a_site_not_air(self):
        stage = _java("LevelStage.java")
        self.assertIn('fault("the site\'s chunk " + ChunkPos.getX(chunk) + "," + '
                      'ChunkPos.getZ(chunk)\n                              + " was not '
                      'loaded within " + (int) SITE_SECONDS + " s");', stage)
        self.assertIn('+ " is not air: " + held + " cells hold a block");', stage)
        self.assertIn('fault("the site at " + site.getX() + "," + site.getY() + "," + '
                      'site.getZ()', stage)


# --------------------------------------------------------------------------
# An older game
# --------------------------------------------------------------------------

_FEW_OLDER = ("minecraft:stone", "minecraft:obsidian", "minecraft:crying_obsidian",
              "minecraft:respawn_anchor", "minecraft:reinforced_deepslate",
              "minecraft:piston", "minecraft:bedrock", "minecraft:chest", "minecraft:torch")
_OLDER_OF = {ours: theirs for theirs, ours in probe.OLDER_NAMES.items()}


def _older(states=None, named=None) -> "probe.Older":
    """An older game as 26.2 answered, made from the generated facts: each
    block of ``_FEW_OLDER`` in the older game's names, the four blocks its
    isPushable names reacting ``NORMAL``, as 26.2's do."""
    if states is None:
        states = []
        for block in _FEW_OLDER:
            for state in lc.states_of(block):
                found = probe.mechanics(state.name, state.properties)
                reaction = ("NORMAL" if block in probe.OLDER_NAMED["26.2"]
                            else _OLDER_OF[found.push])
                states.append((state_text(state), reaction, bool(found.unbreakable),
                               bool(found.block_entity)))
    if named is None:
        named = tuple(sorted((*probe.OLDER_NAMED["26.2"], *probe.PISTONS)))
    return probe.Older("26.2", "26.2", 4903, tuple(states), named)


class OlderGateTests(_Scratch):
    """``--older`` over a stood-in older jar: L7 and the record."""

    def test_an_older_game_as_the_facts_answer_is_recorded(self):
        older = _older()
        self.assertEqual(probe.older_faults(older), (0, []))
        record = probe.older_record(older)
        self.assertEqual(record["raw_differ"], 8)
        self.assertEqual(record["blocks"], sorted(probe.OLDER_NAMED["26.2"]))
        self.assertEqual(record["states"], len(older.states))
        self.assertEqual(sum(record["reactions"].values()), record["states"])
        self.assertEqual(list(record), list(lc.OLDER_KEYS))

    def test_a_state_the_registry_lacks_refuses(self):
        older = _older()
        older = older._replace(states=older.states + (
            ("minecraft:stone[shiny=true]", "NORMAL", False, False),
            ("minecraft:nothing", "NORMAL", False, False)))
        self.assertEqual(probe.older_faults(older), (1, [
            "--older 26.2: minecraft:stone[shiny=true] is no state block_registry has with "
            "the same properties",
            "--older 26.2: minecraft:nothing is no state block_registry has with the same "
            "properties"]))

    def test_an_answer_that_differs_refuses(self):
        older = _older()
        states = [("minecraft:torch", "NORMAL", False, False) if text == "minecraft:torch"
                  else (text, reaction, unbreakable, entity)
                  for text, reaction, unbreakable, entity in older.states]
        self.assertEqual(probe.older_faults(older._replace(states=tuple(states))), (1, [
            "--older 26.2: minecraft:torch: isPushable takes free from 26.2's three values, "
            "and the facts give POPPED"]))

    def test_a_version_with_no_table_refuses_by_its_words(self):
        self.assertEqual(probe.older_why("26.1.2"),
                         "--older 26.1.2: no table of the blocks 26.1.2's isPushable names; "
                         "read PistonBaseBlock.isPushable off its jar and add one")
        self.assertIsNone(probe.older_why("26.2"))
        code, _out, err = _run(["--version", GAME_VERSION, "--older", "26.1.2"])
        self.assertEqual(code, 2)
        self.assertIn("--older 26.1.2: no table of the blocks", err)

    def test_named_blocks_other_than_the_table_refuse(self):
        older = _older(named=("minecraft:obsidian", "minecraft:piston",
                              "minecraft:sticky_piston"))
        code, faults = probe.older_faults(older)
        self.assertEqual(code, 2)
        self.assertIn("its isPushable names minecraft:obsidian, and OLDER_NAMED lists", faults[0])
        code, faults = probe.older_faults(older._replace(
            named=_older().named, states=(("minecraft:stone", "SPRING", False, False),)))
        self.assertEqual((code, faults), (2, ["--older 26.2: the push reaction SPRING is "
                                               "one OLDER_NAMES does not read"]))

    def test_the_piston_branch_reads_extended_before_the_reaction(self):
        self.assertEqual(probe.push_answer("minecraft:piston", False, "IMMOVEABLE", False,
                                           False), "piston:retracted")
        self.assertEqual(probe.push_answer("minecraft:sticky_piston", True, "IMMOVEABLE",
                                           False, False), "piston:extended")
        self.assertEqual(probe.push_answer("minecraft:obsidian", False, "PUSH_PULL", False,
                                           False, ("minecraft:obsidian",)), "IMMOVEABLE")
        self.assertEqual(probe.push_answer("minecraft:bedrock", False, "PUSH_PULL", True,
                                           False), "unbreakable")
        self.assertEqual(probe.push_answer("minecraft:chest", False, "PUSH_PULL", False,
                                           True), "block entity")
        self.assertEqual(probe.push_answer("minecraft:cave_air", False, "POPPED", False,
                                           False), "free")

    def test_push_answer_is_held_to_the_models_own_is_pushable(self):
        """``push_answer`` restates ``isPushable``'s branch order for the
        older games' check, on both sides of it; the model's one port of
        that order is ``redstone._pushable``. For every state the registry
        has, alone at a free cell of a plan in the overworld, the branch
        ``push_answer`` names from the generated facts implies the answer
        ``_pushable`` must give, asked a push along the piston's facing
        that may not destroy and a push across it that may: a free cell or
        a retracted piston moves; ``IMMOVEABLE``, unbreakable, a block
        entity and an extended piston do not; ``POPPED`` moves where it may
        destroy, and ``PUSH`` only along the facing. The two asks part all
        four: moving in both, in neither, in the second alone (``POPPED``)
        and in the first alone (``PUSH``)."""
        view = lc.view_of({}, lc.OVERWORLD)
        cell = (0, 64, 0)
        asks = tuple((push, destroy, facing, {
            "free": True, "piston:retracted": True, "IMMOVEABLE": False,
            "unbreakable": False, "block entity": False, "piston:extended": False,
            "POPPED": destroy, "PUSH": push == facing})
            for push, destroy, facing in (("up", False, "up"), ("north", True, "south")))
        pushable = redstone._pushable
        reached = set()
        for block in sorted(BLOCK_IDS):
            for state in lc.states_of(block):
                found = mechanics(state.name, state.properties)
                branch = probe.push_answer(state.name,
                                           state.properties.get("extended") == "true",
                                           found.push, bool(found.unbreakable),
                                           bool(found.block_entity))
                reached.add(branch)
                for push, destroy, facing, implied in asks:
                    wanted = implied[branch]
                    got = pushable(view, cell, state, push, destroy, facing)
                    if got is not wanted:
                        self.fail(f"{redstone_cases.state_text(state)} pushed {push} by a "
                                  f"piston facing {facing}: push_answer reads {branch}, "
                                  f"which is {wanted}, and redstone._pushable gives {got}")
        self.assertEqual(reached, {"free", "piston:retracted", "piston:extended",
                                   "unbreakable", "IMMOVEABLE", "POPPED", "PUSH",
                                   "block entity"})

    def test_a_run_asked_an_older_game_records_it_and_one_that_parts_refuses(self):
        out = os.path.join(self.dir, "level_stage.json")
        asked = []

        def older(version):
            asked.append(version)
            return _older()

        code, text, _err = _run(["--version", GAME_VERSION, "--older", "26.2"], out=out,
                                older=older)
        self.assertEqual(code, 0, text)
        self.assertEqual(asked, ["26.2"])
        with open(out, encoding="utf-8") as handle:
            document = json.loads(handle.read())
        self.assertEqual(document["older"]["26.2"]["raw_differ"], 8)
        self.assertIn("26.2: ", text)

        def parting(version):
            found = _older()
            return found._replace(states=found.states + (("minecraft:nothing", "NORMAL",
                                                          False, False),))

        code, text, _err = _run(["--version", GAME_VERSION, "--older", "26.2"], out=out,
                                older=parting)
        self.assertEqual(code, 1)
        self.assertIn("1 states of 26.2 part from the generated facts; nothing written",
                      text)

    def test_an_older_game_no_older_refuses(self):
        def newer(version):
            return _older()._replace(data_version=DATA_VERSION)

        code, _out, err = _run(["--version", GAME_VERSION, "--older", "26.2"], older=newer)
        self.assertEqual(code, 2)
        self.assertIn(f"no older than {GAME_VERSION}'s {DATA_VERSION}", err)

    def test_the_older_table_reads_and_refuses_what_is_no_fact(self):
        found = probe.read_older("26.2", "26.2", 4903,
                                 "state\tminecraft:stone\tNORMAL\t0\t0\nmethods\t1\n"
                                 "named\tminecraft:obsidian\n")
        self.assertEqual(found.states, (("minecraft:stone", "NORMAL", False, False),))
        self.assertEqual(found.named, ("minecraft:obsidian",))
        with self.assertRaises(pr.GameFailed):
            probe.read_older("26.2", "26.2", 4903, "state\tminecraft:stone\n")
        with self.assertRaises(pr.GameFailed) as raised:
            probe.read_older("26.2", "26.2", 4903, "state\tminecraft:stone\tNORMAL\t0\t0\n")
        self.assertIn("has no isPushable to read", str(raised.exception))

    def test_the_older_java_asks_the_three_values_and_reads_the_bytecode(self):
        for words in ("getPistonPushReaction()", "getDestroySpeed(", "hasBlockEntity()",
                      '"isPushable"', "net/minecraft/world/level/block/Blocks"):
            self.assertIn(words, probe.OLDER_JAVA)
        self.assertNotIn("RedstoneProbe", probe.OLDER_JAVA)


# --------------------------------------------------------------------------
# No citation outside the repository
# --------------------------------------------------------------------------


class ReaderTests(unittest.TestCase):
    """The fixture reader's refusals and the canonical lines, held on a
    document made here: the vendored fixture is the level stage's run's
    (``tests/test_level_stage.py``), and none of this needs it."""

    def _document(self) -> dict:
        case = {"sweep": "hand", "index": 0, "center": [0, 0, 0], "cells": [[1, 0, 0, 0]],
                "asks": ["push:east:0:east@1,0,0"], "game": ["1"], "name": "a",
                "twin": "b", "expect": {"push:east:0:east@1,0,0": "1"}}
        return {
            "generated_by": "tests", "game": GAME_VERSION, "data_version": DATA_VERSION,
            "facts_game": GAME_VERSION,
            "drivers": {key: "0" * 64 for key in ("bench", "level_stage", "probe")},
            "stages": {}, "premises": {}, "pool": {}, "states": ["minecraft:stone"],
            "sweeps": {"hand": {}, "rows": {}},
            "pushable": {"asks": list(probe.PUSH_ASKS), "patterns": ["0" * 24],
                         "blocks": {block: 0 for block in sorted(BLOCK_IDS)}, "split": {}},
            "reask": {},
            "older": {"26.2": {"data_version": 4903, "states": 1, "raw_differ": 0,
                               "blocks": {}, "reactions": {}}},
            "cases": [case, {**case, "index": 1, "cells": [], "game": ["0"], "name": "b",
                             "twin": "a"},
                      {"sweep": "rows", "index": 0, "center": [0, 256, 0], "cells": [],
                       "asks": ["push:up:0:up"], "game": ["0"],
                       "world": lc.NETHER.name}]}

    def _refused(self, document, words):
        # Every refusal but the pushable table's own comes before or after
        # its expansion, which is the one costly step: it is held once, by
        # the document read whole.
        with mock.patch.object(lc, "expand_pushable", lambda table: {}), \
                self.assertRaises(NBTError) as raised:
            lc.read_level_stage(text=json.dumps(document))
        self.assertIn(words, str(raised.exception))

    def test_a_document_reads_back_whole(self):
        found = lc.read_level_stage(text=json.dumps(self._document()))
        self.assertEqual([case.name for case in found.cases], ["a", "b", None])
        self.assertEqual(found.cases[2].world, lc.NETHER.name)
        self.assertEqual(found.cases[0].cells, {(1, 0, 0): pr._state(probe.STONE)})
        self.assertEqual(len(lc.expand_pushable(found.pushable)), 37840)
        self.assertEqual(set(found.older), {"26.2"})

    def test_each_refusal_names_what_it_cannot_read(self):
        def changed(edit):
            document = self._document()
            edit(document)
            return document

        def short_pattern(d):
            d["pushable"]["patterns"] = ["0" * 23]

        def missing_block(d):
            del d["pushable"]["blocks"]["minecraft:stone"]

        def extra_block(d):
            d["pushable"]["blocks"]["minecraft:nothing"] = 0

        def unknown_world(d):
            d["cases"][2]["world"] = "minecraft:nowhere"

        def short_answers(d):
            d["cases"][0]["game"] = []

        def past_the_table(d):
            d["cases"][0]["cells"] = [[1, 0, 0, 1]]

        def no_older(d):
            del d["older"]

        def twice(d):
            d["cases"][1]["index"] = 0

        def nobody(d):
            d["cases"][1]["twin"] = "nobody"

        for edit, words in (
                (short_pattern, "is no pattern of 24 answers"),
                (missing_block, "block_registry has minecraft:stone, which the table "
                                "does not hold"),
                (extra_block, "minecraft:nothing is no block block_registry has"),
                (unknown_world, "'minecraft:nowhere' is no world"),
                (short_answers, "0 answers to 1 questions"),
                (past_the_table, "names state 1, which the table (1 states) does not "
                                 "hold"),
                (no_older, "has no older"),
                (twice, "hand 0 is listed twice"),
                (nobody, "the hand case b names the twin nobody, which is no hand case "
                         "the fixture holds")):
            with self.subTest(edit.__name__):
                self._refused(changed(edit), words)

    def test_a_pattern_number_past_the_table_refuses(self):
        with self.assertRaises(NBTError) as raised:
            lc.expand_pushable({"patterns": ["0" * 24], "blocks": {probe.STONE: 1},
                                "split": {}})
        self.assertIn("pattern 1, which the table (1 patterns) does not hold",
                      str(raised.exception))

    def test_the_inputs_line_carries_the_world_only_where_it_is_not_the_overworld(self):
        rows = probe.rows_cases()
        overworld = rows[0]
        self.assertEqual(overworld.world, lc.OVERWORLD.name)
        self.assertEqual(lc.inputs_line(overworld), redstone_cases.inputs_line(
            overworld.sweep, overworld.index, overworld.center, overworld.cells,
            overworld.asks, None))
        nether = next(case for case in rows if case.world == lc.NETHER.name)
        plain = redstone_cases.inputs_line(nether.sweep, nether.index, nether.center,
                                           nether.cells, nether.asks, None)
        self.assertEqual(lc.inputs_line(nether),
                         plain[:-1] + ',"minecraft:the_nether"]')
        self.assertEqual(lc.answers_line(nether, ("1", "0")),
                         redstone_cases.answers_line("rows", nether.index, ("1", "0")))


class CitationTests(unittest.TestCase):
    """The level stage, its reader, its Java and the tests of both cite
    nothing outside the repository, by the signal model's probe's own scan
    (``tests.test_probe_redstone.CitationTests``), whose patterns and the
    samples it holds them to are its own; every file of the list is read,
    so one renamed or gone errors by name."""

    FILES = ("tools/probe_level.py", "fixtures/level_cases.py",
             "tools/gametest/RedstoneProbe.java", "tools/gametest/LevelStage.java",
             "tests/test_probe_level.py", "tests/test_level_stage.py")

    def test_no_file_cites_a_document_outside_the_repository(self):
        from tests import test_probe_redstone as signal
        scan = signal.CitationTests
        for path in self.FILES:
            with open(os.path.join(_ROOT, path), encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            for number, line in enumerate(lines, 1):
                lowered = line.lower()
                if any(word in lowered for word in scan.WORDS) and scan.ANY.search(line):
                    self.fail(f"{path}:{number} cites a document outside the "
                              f"repository: {line.strip()}")


if __name__ == "__main__":
    unittest.main()
