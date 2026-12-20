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
refused), the fixture (composed, read back and composed again byte for
byte, each committed case made again from its index and the stored pools),
the tiles a case carries (sent to the Java and kept in the fixture as the
game writes a tag, a case with none keeping its line), gate 4 (every one of
the twenty-three sweeps refused where it comes out otherwise than the fixture
of the same game holds it, a sweep the fixture holds no record of among
them but one ``NEW_SWEEPS`` names, which is said to be new, held with
``NEW_SWEEPS`` naming the TNT sweep and with it empty) and the
freeze it rests on (the phase 1 sweeps, the phase 2 sweeps, the sensor
sweeps, the trapdoor sweeps, the note sweeps and the rail sweeps classify by
families written out in the probe, whatever the model judges).
The Java half is a file of its own, read whole and run itself, and the
exchange it reads states the level its cases are asked in where a run
gives one (``level.txt``, ``virtual.txt``), the getter stage's
exchange as it always was. And the
sweeps that ask of items: their hand cases written down whole (the chest's
pairing condition by condition, the float32 product where it decides), the
item pools the game's own, every block entity given its tile, the questions
of a comparator, a container and a hopper paired with the model's calls,
the entity queries an answer ends with, the strata, the item settle grammar
(no loop through a tapped comparator, the sample raised only as far as its
features need), gate 2 over item settle configurations, gate 3 (the
container formula over a tile held to the game's analog answer), an item
registry of another game refused, every method the model's rules for the
items port among the premises (what no question asks of the grid, a
furnace's ticker among it, and no furnace asked whether it ticks), and no
citation of a document outside the repository in the probe, its reader or
the tests of both.

A run here stands the model in for the game: its answers are the model's,
with whatever change a test plants, over sweeps cut down to a few cases
each -- the hand cases of the items to the first eight, where a run's test
judges none of them -- and the model's answer to a case, a function of the
case alone, is worked out once a process for every run that asks it.
Nothing here starts a JVM; ``game_classpath`` and the Java run are patched
for every call of ``main``.
"""

from __future__ import annotations

import contextlib
import functools
import importlib
import importlib.util
import io
import itertools
import json
import ast
import collections
import ntpath
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import MappingProxyType
from typing import NamedTuple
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
from heaton_voxel.blocks import AIR_BLOCKS, BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView, loads_as
from heaton_voxel.craft.block_facts import DATA_VERSION, GAME_VERSION, classes_of
from heaton_voxel.craft.blockinfo import check_state
from heaton_voxel.nbt import NBTError, TagCompound
from heaton_voxel.snbt import parse_snbt, to_snbt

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


def _fresh_probe():
    """A copy of the probe of its own, made now: every table it binds at
    import read afresh from whatever stands patched while it is made."""
    spec = importlib.util.spec_from_file_location(
        "probe_redstone_fresh", os.path.join(_TOOLS, "probe_redstone.py"))
    module = importlib.util.module_from_spec(spec)
    saved = list(sys.path)
    sys.path.insert(0, _TOOLS)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module

O = (0, 0, 0)

#: Sweeps cut down so a run takes a moment -- a few cases each, wire shape's
#: from its part A alone (DeterminismTests draws the other parts) -- and caps
#: that keep every case, so no stratum is past its cap.
SMALL_COUNTS = {"wire_shape": 30, "signal": 24, "update": 40, "settle": 4,
                "analog": 10, "item_update": 10, "containers": 8, "item_settle": 1,
                "sensor_update": 12, "sensor_settle": 2,
                "trapdoor_update": 16, "trapdoor_settle": 4,
                "lectern_analog": 16, "lectern_settle": 2, "bulb_update": 16,
                "note_update": 40, "note_settle": 2,
                "rail_update": 40, "rail_settle": 2, "rail_turn": 92,
                "tnt_update": 16}
SMALL_CAPS = dict(SMALL_COUNTS)
#: Smaller still, for the gate's runs, which ask what a run does with the
#: fixture at its target rather than what it draws, and for any other run
#: whose test judges what the run does with what it is given -- the path
#: it names, a hand case it refuses -- rather than what it draws.
GATE_COUNTS = {"wire_shape": 4, "signal": 4, "update": 4, "settle": 1,
               "analog": 2, "item_update": 2, "containers": 2, "item_settle": 1,
               "sensor_update": 2, "sensor_settle": 1,
               "trapdoor_update": 4, "trapdoor_settle": 1,
               "lectern_analog": 4, "lectern_settle": 1, "bulb_update": 4,
               "note_update": 32, "note_settle": 1,
               "rail_update": 40, "rail_settle": 1, "rail_turn": 92,
               "tnt_update": 16}
#: How many of the hand cases of the items a run asks where it judges none
#: of them, as the counts above cut the drawn sweeps: the first eight -- a
#: hopper locking, unlocking and ticking on its own and a dropper firing,
#: each beside its twin, each holding a block entity -- so the run still
#: sends tiles to the game and keeps them in the fixture. The run of
#: ``CompositionTests`` and the run that changes an answer in every sweep
#: ask every one (``hand_items=None``).
FEW_HAND_ITEMS = 8


@functools.lru_cache(maxsize=None)
def _vendored() -> "redstone_cases.Redstone":
    """``fixtures/redstone.json``, the committed sample, read once."""
    return read_redstone()


@functools.lru_cache(maxsize=None)
def _first_cases(sweep: str, count: int) -> tuple:
    """The first ``count`` cases of a drawn sweep, as every run draws them
    from :func:`probe.make_pools`' pools, drawn once for the module."""
    pools = probe.make_pools()
    return tuple(probe.case(sweep, index, pools) for index in range(count))


def _installed(version):
    """What ``game_classpath`` answers for an installed 26.3."""
    return [], {"id": GAME_VERSION, "world_version": DATA_VERSION}


#: The model's answers to each case a stand-in game was asked, by its sweep
#: and index, kept with the case they answer, for every run of the module:
#: the model's answer to a case is a function of its inputs alone, so a
#: case asked again in another run, the same in every input, is answered
#: from here, and one that differs in any is answered afresh. Setup only:
#: the probe's own comparison and its read back answer every case
#: themselves, and ``change`` is applied to each answer as it is asked.
_ANSWERED: dict = {}


def _same_inputs(one, other) -> bool:
    """Whether two cases are asked the same questions of the same cells,
    tiles and center: the tiles compared as the game's text of each, so a
    byte is never the int of the same value that ``dict`` equality takes it
    for."""
    return one is other or (
        one.center == other.center and one.asks == other.asks
        and one.cells == other.cells
        and redstone_cases.tile_items(one.tiles) == redstone_cases.tile_items(other.tiles))


def _model_answers(made) -> tuple:
    """The model's answers to ``made`` over its cells and its tiles, from
    :data:`_ANSWERED` where a case of the same inputs was answered."""
    key = (made.sweep, made.index)
    kept = _ANSWERED.get(key)
    if kept is not None and _same_inputs(kept[0], made):
        return kept[1]
    found = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                    made.center)
    _ANSWERED[key] = (made, found)
    return found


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
            said.append(tuple(self.change(made, list(_model_answers(made)))))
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
    its tiles, and for a settle case the circuit as written and every
    load's reading -- or ``test`` fails naming the first thing they part
    at. A case with no tiles holds the same as one whose tiles are none."""
    one, other = made.tiles or {}, again.tiles or {}
    assert_sequences_equal(test, sorted(one.items()), sorted(other.items()),
                           f"{where}: tiles")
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


def _run(argv, *, game=None, counts=SMALL_COUNTS, caps=SMALL_CAPS,
         hand_items=FEW_HAND_ITEMS):
    """``probe.main(argv)`` over the small sweeps with ``game`` answering:
    ``(exit code, stdout, stderr)``. The run asks the first ``hand_items``
    hand cases of the items, every one where it is None."""
    out, err = io.StringIO(), io.StringIO()
    every = probe.hand_item_cases()
    asked = every if hand_items is None else every[:hand_items]
    with mock.patch.dict(probe.COUNTS, counts), \
            mock.patch.dict(probe.CAPS, caps), \
            mock.patch.object(probe, "hand_item_cases", lambda: asked), \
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
        for sweep in ("wire_shape", "signal", "update", "analog", "item_update",
                      "containers"):
            for index in (0, 7, 131):
                first = probe.case(sweep, index, self.pools)
                second = probe.case(sweep, index, self.pools)
                assert_same_case(self, first, second, f"{sweep} {index}")
        for sweep, index in (("settle", 6), ("item_settle", 0), ("item_settle", 11)):
            first, second = probe.case(sweep, index), probe.case(sweep, index)
            assert_same_case(self, first, second, f"{sweep} {index}")
            blank = dict(cells=None, asks=None, written=None, loads=None, tiles=None)
            self.assertEqual(first._replace(**blank), second._replace(**blank))
        assert_same_case(self, probe.case("hand_items", 30), probe.case("hand_items", 30),
                         "hand_items 30")

    def test_two_sweeps_and_two_indices_differ(self):
        self.assertNotEqual(probe.case("signal", 3, self.pools).cells,
                            probe.case("update", 3, self.pools).cells)
        self.assertNotEqual(probe.case("signal", 3, self.pools).cells,
                            probe.case("signal", 4, self.pools).cells)
        self.assertNotEqual(probe.circuit(0).cells, probe.circuit(1).cells)
        self.assertNotEqual(probe.case("analog", 3, self.pools).cells,
                            probe.case("analog", 4, self.pools).cells)
        self.assertNotEqual(probe.case("item_update", 3, self.pools).cells,
                            probe.case("analog", 3, self.pools).cells)
        self.assertNotEqual(probe.item_circuit(0).cells, probe.item_circuit(1).cells)
        self.assertNotEqual(probe.item_circuit(0).cells, probe.circuit(0).cells)

    #: The inputs digest of each sweep's first cases -- the first hundred, the
    #: settle sweep's first three circuits (indices 0 to 14, eleven cases)
    #: and every hand case -- as every run has drawn them since the sweeps
    #: were committed, under any ``PYTHONHASHSEED`` (checked under 0, 7 and
    #: 12345, 2026-11-23).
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

    #: The same of the sweeps that ask of items, each case's tiles in its
    #: line: the first forty of the three drawn, the item settle sweep's
    #: first two circuits (indices 0 to 9) and every hand case of the
    #: items, as this probe draws them, under any ``PYTHONHASHSEED``
    #: (checked under 0, 7 and 12345, 2026-11-24). The digests are this
    #: library's own lines' (``inputs_line``), pinned so that a draw that
    #: moves is seen before ``tools/probe_redstone.py`` vendors the sweeps
    #: and after: what each case asks is held to the game by the probe's
    #: run, not by these.
    FIRST_ITEMS = {
        "analog": "f880f84f4fa997984f558bccd832a1f1e7b49d767673a88b0b111eaefccf0ce1",
        "item_update": "f1b8b268a745cb756bc772c11d03719fd94828012913b37334be6d0afa647942",
        "containers": "77d908a9c0f84b650d89684cff8b419888a786b742b17d531bb4cba8a69c7cd3",
        "item_settle": "173dc5517b03b3d1c742c63df3f16cfa860b10fefefff3693d976f35e0e3b085",
        "hand_items": "05edb7728f0e1d352ae4e35df15efbeb8d4c5fc567ec1802bf306d50da9576a1",
    }

    def test_the_first_cases_of_each_item_sweep_are_the_ones_every_run_draws(self):
        def digest(made):
            return redstone_cases.digest(
                inputs_line(each.sweep, each.index, each.center, each.cells, each.asks,
                            each.tiles)
                for each in made if each is not None)

        found = {sweep: digest(_first_cases(sweep, 40))
                 for sweep in ("analog", "item_update", "containers")}
        found["item_settle"] = digest(probe.case("item_settle", index)
                                      for index in range(10))
        found["hand_items"] = digest(probe.hand_item_cases())
        self.assertEqual(found, self.FIRST_ITEMS)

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
        yield from self.pools.containers
        yield from self.pools.analogs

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
        # The item pools, as drawn on 2026-11-24 from the 26.3 tables.
        self.assertEqual((len(self.pools.items), len(self.pools.containers),
                          len(self.pools.analogs)), (8, 60, 97))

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
        for sweep in ("wire_shape", "signal", "update", "analog", "item_update",
                      "containers"):
            for index in (2, 14990):
                if sweep != "wire_shape" and index > 1000:
                    continue
                assert_same_case(self, probe.case(sweep, index, again),
                                 probe.case(sweep, index, self.pools), f"{sweep} {index}")

    def test_a_fixture_written_before_the_item_pools_reads_back_with_none(self):
        """Phase 1's fixture keeps three pools; read back, the item pools
        are empty, and written again it keeps the three it had."""
        kept = {key: value for key, value in probe.pools_json(self.pools).items()
                if key in ("side", "signal", "footing")}
        again = probe.pools_from_json(kept)
        self.assertEqual((again.items, again.containers, again.analogs), ((), (), ()))
        self.assertEqual(probe.pools_json(again), kept)

    def test_the_item_pools_are_the_games_own(self):
        """Each item is one the game has, at the stack size its registry
        gives it, with the stack-size components drawn beside it; the
        containers are every container a comparator reads by the formula or
        the chest's rule -- a block of each such class -- over every facing,
        and every state of them the game has; the analogs are a state for
        each number a comparator reads of a block by its state alone, as the
        game's own answers give it, then the copper bulb unlit and lit."""
        from heaton_voxel.craft import item_registry
        self.assertEqual([item for item, _size, _sizes in self.pools.items], list(probe.ITEMS))
        for item, size, sizes in self.pools.items:
            self.assertIn(item, item_registry.ITEM_IDS)
            self.assertEqual(size, item_registry.max_stack_size(item), item)
            self.assertEqual(sizes, probe.ITEM_SIZES)
        self.assertEqual(sorted({size for _item, size, _sizes in self.pools.items}),
                         [1, 16, 64])
        classes = {simple for state in self.pools.containers
                   for simple in classes_of(state.name)}
        ruled = {simple for simple, rule in redstone.ANALOG_RULES.items()
                 if rule in ("container", "chest")}
        self.assertEqual(ruled - classes, set())
        for block in probe.CONTAINER_BLOCKS:
            facings = [state.properties.get("facing") for state in self.pools.containers
                       if state.name == block]
            takes = probe.properties_of(block).get("facing", [None])
            self.assertEqual(facings, list(takes), block)
        numbers = {}
        for name, properties, value in probe.block_analog():
            if value is not None and value != -1:
                numbers.setdefault(name, set()).add(value)
        analogs = self.pools.analogs
        self.assertEqual([state.name for state in analogs[-2:]], [probe.BULB] * 2)
        self.assertEqual([state.properties["lit"] for state in analogs[-2:]],
                         ["false", "true"])
        read = {}
        for state in analogs[:-2]:
            value = redstone.analog_signal(PlanView.of({O: state}), O, "north")
            self.assertIn(value, numbers[state.name], state)
            self.assertNotIn(value, read.setdefault(state.name, set()), state)
            read[state.name].add(value)
        self.assertEqual(read, numbers)


# --------------------------------------------------------------------------
# The questions, and the answers read back
# --------------------------------------------------------------------------


class TokenTests(unittest.TestCase):

    def test_every_kind_the_python_asks_has_a_case_in_the_java(self):
        """Every kind of question is asked by some sweep, each sweep's own
        kinds among them, and each has its case in the Java's ``ask``."""
        pools = probe.make_pools()
        phase1 = probe.asked_kinds(
            [*probe.hand_cases(), probe.case("wire_shape", 0, pools),
             probe.case("signal", 0, pools), probe.case("settle", 0),
             *(probe.update_case(index, pools) for index in range(40))])
        items = probe.asked_kinds(
            [*probe.hand_item_cases(), *probe.item_settle_cases(0),
             *(probe.case(sweep, index, pools) for sweep in ("analog", "item_update",
                                                             "containers")
               for index in range(40))])
        rails = probe.asked_kinds(
            [*probe.rail_settle_cases(0), probe.case("rail_turn", 0, pools)])
        self.assertEqual(phase1 | items | rails, set(KINDS))
        self.assertEqual(sorted(items - phase1),
                         ["analog", "con", "cont", "cout", "out", "tick", "ticks"])
        self.assertEqual(sorted(rails - phase1 - items), ["chain", "turn"])
        for kind in KINDS:
            self.assertIn(f'case "{kind}":', probe.PROBE, kind)

    def test_the_grid_answers_entity_queries_with_none_and_says_where(self):
        """The Java answers exactly three entity queries, told from every
        other overload of their names by the descriptor each override
        passes, with an empty list, and ends an answer whose question made
        any with ``+saw:<kind>@x,y,z`` for each, in one order; every other
        read of a world still refuses the run. And it binds the item
        components before any case, as a server does on start. Read off the
        Java's text, which no test here can run."""
        for java in ('"getEntitiesOfClass(Ljava/lang/Class;Lnet/minecraft/world/phys/AABB;)'
                     'Ljava/util/List;"',
                     '"getEntitiesOfClass(Ljava/lang/Class;Lnet/minecraft/world/phys/AABB;"\n'
                     '            + "Ljava/util/function/Predicate;)Ljava/util/List;"',
                     '"getEntities(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/'
                     'phys/AABB;"\n            + "Ljava/util/function/Predicate;)Ljava/util/'
                     'List;"',
                     "code.ldc(type.descriptorString());",
                     "ENTITY_QUERIES.contains(name + descriptor)",
                     'saw("Entity", box);', "saw(type.getSimpleName(), box);",
                     '"+saw:" + query.kind() + "@"\n',
                     "rel(new BlockPos(query.x(), query.y(), query.z()))",
                     "thenComparingInt(Seen::x).thenComparingInt(Seen::y)",
                     "BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup)",
                     "throw new WorldRead(describe(name, args));"):
            self.assertIn(java, probe.PROBE)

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
        # A powered comparator gives what its block entity stores: 0 for none,
        # the fresh one the game makes; and a value it cannot read is a token
        # no game gives.
        comparator = {(1, 0, 0): "minecraft:comparator[facing=east,powered=true]"}
        self.assertEqual(answer(PlanView.of(comparator), "w:east", O), "0")
        for stored, said in ((9, "9"), (20, "unknown(")):
            tile = parse_snbt(f'{{id:"minecraft:comparator",OutputSignal:{stored}}}')
            found = answer(PlanView.of(comparator, block_entities={(1, 0, 0): tile}),
                           "w:east", O)
            self.assertTrue(found == said if said != "unknown(" else found.startswith(said),
                            (stored, found))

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

    def _comparator_scene(self, **tiles):
        """A comparator facing north at ``O`` on stone, a hopper behind it
        holding 46 iron ingots, and a lever powering its east side."""
        cells = {(0, -1, 0): "minecraft:stone", (0, -1, -1): "minecraft:stone",
                 O: "minecraft:comparator[facing=north,mode=compare,powered=false]",
                 (0, 0, -1): "minecraft:hopper[enabled=true,facing=down]",
                 (1, 0, 0): "minecraft:redstone_wire[east=side,north=side,power=2,"
                            "south=side,west=side]",
                 (1, -1, 0): "minecraft:stone"}
        given = {O: parse_snbt('{id:"minecraft:comparator",OutputSignal:0}'),
                 (0, 0, -1): parse_snbt('{Items:[{Slot:0b,count:46,id:"minecraft:iron_ingot"}]'
                                        ',id:"minecraft:hopper"}')}
        given.update(tiles)
        return PlanView.of(cells, block_entities=given)

    def test_the_item_questions_ask_the_model_as_the_java_asks_the_game(self):
        """Each question of the items asks the model the call the Java
        makes of the game: a comparator's output, whether it turns on, its
        stored output and its tick; a block's analog signal, ``none`` where
        it has none; whether a block entity ticks; the container a hopper
        finds."""
        view = self._comparator_scene()
        r = redstone
        self.assertEqual(answer(view, "cout", O), str(r.comparator_output(view, O)))
        self.assertEqual(answer(view, "cout", O), "3")
        self.assertEqual(answer(view, "con", O), "1" if r.turns_on(view, O) else "0")
        self.assertEqual(answer(view, "out", O), str(r.stored_output(view, O)))
        self.assertEqual(answer(view, "tick", O),
                         "set:minecraft:comparator[facing=north,mode=compare,powered=true]"
                         "+out:3")
        self.assertEqual(answer(view, "analog:south@0,0,-1", O),
                         str(r.analog_signal(view, (0, 0, -1), "south")))
        self.assertEqual(answer(view, "analog:south@0,-1,0", O), "none")
        self.assertEqual(answer(view, "ticks", O), "0")
        self.assertEqual(answer(view, "ticks@0,0,-1", O), "1")
        self.assertEqual(answer(view, "cont@0,0,-1", O), "block:0,0,-1")
        # A comparator already powered at its output ticks to nothing, and
        # its neighbor update schedules none.
        held = PlanView.of(
            {**{cell: view.state(cell) for cell in view.cells},
             O: "minecraft:comparator[facing=north,mode=compare,powered=true]"},
            block_entities={O: parse_snbt('{id:"minecraft:comparator",OutputSignal:3}'),
                            (0, 0, -1): view.block_entity((0, 0, -1))})
        self.assertEqual(answer(held, "tick", O), "same")
        self.assertEqual(answer(held, "neighbor", O), "none")
        for java in ("calculate.invoke(s.getBlock(), L, c, s)",
                     "turnOn.invoke(s.getBlock(), L, c, s)",
                     "output.invoke(s.getBlock(), L, c, s)",
                     "refresh.invoke(s.getBlock(), L, c, s);",
                     'if (after != before) found.add("out:" + after);',
                     "s.getAnalogOutputSignal(L, c, direction(parts[1]))",
                     "s.getTicker(L, entityAt(c, token).getType()) != null",
                     "container(HopperBlockEntity.getContainerAt(L, c))",
                     '"worldly:" + found.getClass().getSimpleName()'):
            self.assertIn(java, probe.PROBE)

    def test_a_seeing_question_ends_with_the_entity_queries_it_made(self):
        """A question the game may answer after an entity query ends, on
        the model's side as on the game's, with ``+saw:<kind>@x,y,z`` for
        each distinct one, by kind and then by the numbers as numbers; a
        question that is not among them never does, and none is answered
        from the case's memo, which a shape question may have filled."""
        cells = {(0, -1, 0): "minecraft:stone",
                 O: "minecraft:comparator[facing=north,mode=compare,powered=false]",
                 (0, 0, -1): "minecraft:stone",
                 (0, 0, -2): "minecraft:chest[facing=north,type=single,waterlogged=false]"}
        tiles = {(0, 0, -2): parse_snbt('{Items:[{Slot:0b,count:64,id:"minecraft:stone"}],'
                                        'id:"minecraft:chest"}')}
        view = PlanView.of(cells, block_entities=tiles)
        saw = "+saw:Cat@0,1,-2+saw:ItemFrame@0,0,-2"
        self.assertEqual(answer(view, "input", O), "1" + saw)
        self.assertEqual(answers(view, ("shape:down", "neighbor", "cout"), O),
                         ("same", "tick:2:NORMAL" + saw, "1" + saw))
        self.assertEqual(answer(view, "alt", O), "0")
        self.assertEqual(answer(view, "cont@1,0,0", O), "none+saw:Entity@1,0,0")
        seeing = redstone_cases._Seeing(view)
        seeing.seen.extend([("ItemFrame", (0, 0, -2)), ("Cat", (0, 1, 10)),
                            ("Cat", (0, 1, 9)), ("Cat", (0, 1, 9))])
        self.assertEqual(seeing.saw(), "+saw:Cat@0,1,9+saw:Cat@0,1,10+saw:ItemFrame@0,0,-2")
        self.assertEqual(sorted(redstone_cases.SEEING),
                         ["analog", "con", "cont", "cout", "input", "neighbor", "tick"])
        self.assertLessEqual(redstone_cases.SEEING, set(KINDS))

    def test_a_neighbor_update_names_every_action_it_takes_in_order(self):
        """A dispenser's rising edge schedules its tick and then sets itself
        triggered, as the grid records the two writes: joined by ``+``."""
        cells = {O: "minecraft:dispenser[facing=north,triggered=false]",
                 (1, 0, 0): "minecraft:lever[face=floor,facing=east,powered=true]",
                 (1, -1, 0): "minecraft:stone"}
        view = PlanView.of(cells, block_entities={
            O: parse_snbt('{id:"minecraft:dispenser"}')})
        update = redstone.next_update(view, O)
        self.assertEqual((update.neighbor, len(update.more)), (("tick", 4, "NORMAL"), 1))
        self.assertEqual(answer(view, "neighbor", O),
                         "tick:4:NORMAL+set:minecraft:dispenser[facing=north,triggered=true]")

    def test_the_seeing_view_is_the_view_member_for_member(self):
        """The view a seeing question is answered over hands every member
        the model reads of a view to the view it wraps -- a comparator's
        block entity, and why one is not read, among them -- so a question
        answered through it is the question answered over the view: a
        comparator with no block entity reads the fresh one's 0 either way,
        and the container a chest with none is found the same."""
        class Recording:
            cells, flags, experimental = ("a cell",), "the flags", False

            def __init__(self):
                self.calls = []

            def __getattr__(self, name):
                def member(*args):
                    self.calls.append((name, args))
                    return f"{name} of {args}"
                return member

        recording = Recording()
        seeing = redstone_cases._Seeing(recording)
        members = ("state", "why", "block_entity", "block_entity_why", "stored_items",
                   "chunk_version")
        for name in members:
            self.assertEqual(getattr(seeing, name)((1, 2, 3)), f"{name} of ((1, 2, 3),)")
        self.assertEqual(seeing.entities(O, (1, 1, 1)), f"entities of {(O, (1, 1, 1))}")
        self.assertEqual([name for name, _args in recording.calls], [*members, "entities"])
        self.assertEqual((seeing.cells, seeing.flags, seeing.experimental, seeing.seen),
                         (("a cell",), "the flags", False, []))
        bare = {(0, -1, 0): "minecraft:stone",
                O: "minecraft:comparator[facing=north,mode=compare,powered=false]",
                (0, 0, -1): "minecraft:redstone_block",
                (1, 0, 0): "minecraft:chest[facing=north,type=single,waterlogged=false]"}
        view = PlanView.of(bare)
        for token in ("tick", "neighbor", "cout", "con", "cont@1,0,0"):
            self.assertFalse(answer(view, token, O).startswith(("refused(", "unknown(")),
                             token)
        self.assertEqual(answer(view, "tick", O),
                         "set:minecraft:comparator[facing=north,mode=compare,"
                         "powered=true]+out:15")
        self.assertEqual(answer(view, "cont@1,0,0", O), "block:1,0,0")
        through = redstone_cases._Seeing(PlanView.of(bare))
        self.assertEqual(redstone.stored_output(through, O), 0)
        self.assertEqual(redstone.item_container(through, (1, 0, 0)),
                         redstone.item_container(PlanView.of(bare), (1, 0, 0)))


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
        the twenty-three is counted and named, and nothing is written."""
        changed = {"hand": 3, "wire_shape": 7, "signal": 5, "update": 11, "settle": 1,
                   "hand_items": 50, "analog": 4, "item_update": 6, "containers": 2,
                   "item_settle": 1, "sensor_update": 9, "sensor_settle": 2,
                   "trapdoor_update": 5, "trapdoor_settle": 1,
                   "lectern_analog": 8, "lectern_settle": 1, "bulb_update": 3,
                   "note_update": 6, "note_settle": 1,
                   "rail_update": 7, "rail_settle": 1, "rail_turn": 13,
                   "tnt_update": 5}
        self.assertEqual(sorted(changed), sorted(probe.SWEEPS))

        def change(made, said):
            if changed.get(made.sweep) == made.index:
                said[0] = f"changed({said[0]})"
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               game=_Game(change), hand_items=None)
        self.assertEqual(code, 1)
        self.assertIn("23 answers disagree", out)
        for sweep, index in changed.items():
            self.assertRegex(out, rf"(?m)^  {sweep} {index}[:( ]", sweep)
        self.assertFalse(os.path.exists(self.target))

    def test_an_item_registry_of_another_game_is_refused_before_the_game_starts(self):
        """The sweeps size every stack by the item registry, so a registry
        written from another game than the one asked refuses the run before
        it starts, naming the generator to run again; so does a jar whose
        DataVersion is not the registry's."""
        game = _Game()
        with mock.patch.object(probe.item_registry, "GAME_VERSION", "26.2"):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", self.target],
                                   game=game)
        self.assertEqual(code, 2)
        self.assertIn("the item registry is 26.2's, not " + GAME_VERSION + "'s", err)
        self.assertIn("generate_item_registry.py --version " + GAME_VERSION, err)
        self.assertNotIn("generated facts", err)
        with mock.patch.object(probe.item_registry, "DATA_VERSION", DATA_VERSION - 1):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", self.target],
                                   game=game)
        self.assertEqual(code, 2)
        self.assertIn("generate_item_registry.py first", err)
        self.assertEqual(game.asked, [])
        self.assertIsNone(probe.stale_tables(GAME_VERSION))

    def test_a_hand_expectation_the_game_does_not_meet_refuses(self):
        def change(made, said):
            if made.name == "dust_climbs_onto_glass":
                said[0] = "13"
            return said

        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               game=_Game(change), counts=GATE_COUNTS, caps=GATE_COUNTS)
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
    """One small run that agrees, every hand case asked, written to a
    directory of the class's own and read back once for every test of it,
    none of which changes what it reads."""

    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.mkdtemp(prefix="probe-redstone-run-")
        cls.written = os.path.join(cls.shared, "redstone.json")
        cls.game = _Game()
        cls.code, cls.out, _err = _run(["--version", GAME_VERSION, "--out", cls.written],
                                       game=cls.game, hand_items=None)
        cls.read = read_redstone(cls.written) if cls.code == 0 else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.shared, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.assertEqual(self.code, 0, self.out)
        self.document = self.read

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
        # The grid answers block entities and entity queries, and says how.
        getter = document.stages["getter"]
        self.assertEqual((getter["block_entities"], getter["entities"]),
                         (probe.BLOCK_ENTITIES_WHY, probe.ENTITIES_WHY))
        self.assertIn("BlockEntity.loadStatic", getter["block_entities"])
        self.assertIn("item components", getter["block_entities"])
        self.assertIn("empty list", getter["entities"])
        # Its why says what the grid answers and what phase 3 asks again.
        self.assertEqual(getter["why"], probe.GETTER_WHY)
        for words in ("block entities the game loaded from the case's tags",
                      "every entity query with none", "every other read throws",
                      "No server", "tools/probe_level.py re-asks the committed update, "
                      "item_update and analog cases inside the test server"):
            self.assertIn(words, getter["why"])
        # Every sweep is there, each hand sweep whole.
        self.assertEqual(list(document.sweeps), list(probe.SWEEPS))
        self.assertEqual(len([c for c in document.cases if c.sweep == "hand_items"]),
                         len(probe.hand_item_cases()))
        self.assertEqual(sorted(document.pools), sorted(
            ["side", "signal", "footing", *probe.ITEM_POOLS]))
        # And the level stage says where it is asked and recorded.
        self.assertEqual(document.stages["level"], {"ran": False, "why": probe.LEVEL_WHY})
        for words in ("tools/probe_level.py", "fixtures/level_stage.json",
                      "update, item_update and analog cases asked again inside the test "
                      "server"):
            self.assertIn(words, probe.LEVEL_WHY)
        # A run with no fixture at its target holds the sweeps to nothing,
        # and says so.
        self.assertIn("gate 4: no fixture at", self.out)
        self.assertIn("so nothing holds the sweeps", self.out)

    def test_each_committed_case_is_made_again_from_its_index_and_the_pools(self):
        pools = probe.pools_from_json(self.document.pools)
        for made in self.document.cases:
            where = f"{made.sweep} {made.index}"
            again = probe.case(made.sweep, made.index, pools)
            assert_same_case(self, again, made, where)
            assert_same_answers(self, made.asks,
                                answers(PlanView.of(made.cells, block_entities=made.tiles),
                                        made.asks, made.center), made.game, where)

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
                    inputs_line(made.sweep, made.index, made.center, made.cells, made.asks,
                                made.tiles)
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
        and ends as one that wrote. The stand-in calls ``ntpath``'s own
        ``relpath``, taken before the patch: on Windows ``os.path`` is
        ``ntpath``, so the patch replaces the very function it would call."""
        relpath = ntpath.relpath

        def another_drive(path, start=os.curdir):
            return relpath("C:\\Temp\\redstone.json", "D:\\a\\heaton-voxel")

        with self.assertRaises(ValueError):
            another_drive(self.target)
        with mock.patch.object(probe.os.path, "relpath", another_drive):
            code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                                   counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 0, out)
        self.assertIn(f"wrote {self.target} (", out)
        self.assertTrue(os.path.exists(self.target))

    def test_every_stratum_a_sweep_records_is_held_by_a_committed_case(self):
        document = self.document
        for sweep in ("wire_shape", "signal", "update", "analog", "item_update",
                      "containers"):
            held = {probe.stratum(made, made.game) for made in document.cases
                    if made.sweep == sweep}
            self.assertEqual(held, set(document.sweeps[sweep]["strata"]), sweep)
            self.assertTrue(held, sweep)
        for sweep in ("sensor_update", "trapdoor_update"):
            held = {probe.stratum(made, made.game) for made in document.cases
                    if made.sweep == sweep}
            self.assertEqual(held, set(document.sweeps[sweep]["strata"]), sweep)
            self.assertTrue(held, sweep)
        for sweep in ("settle", "item_settle", "sensor_settle", "trapdoor_settle"):
            settled = [made for made in document.cases if made.sweep == sweep]
            held = {feature for number in {made.circuit for made in settled}
                    for feature in probe.settle_features(
                        [made for made in settled if made.circuit == number])}
            self.assertEqual(held, set(document.sweeps[sweep]["strata"]), sweep)
            self.assertEqual(document.sweeps[sweep]["count"], SMALL_COUNTS[sweep])

    def test_every_case_of_the_item_sweeps_carries_a_tile_for_each_block_entity(self):
        """Every case of the five item sweeps, read back, carries a tile at
        each cell whose block holds a block entity, of that block's type,
        and at no other: the game's own level makes one fresh where none is
        stored, where the grid would answer none."""
        checked = 0
        for made in self.document.cases:
            if made.sweep not in probe.SWEEPS[5:]:
                self.assertIsNone(made.tiles, f"{made.sweep} {made.index}")
                continue
            holders = {cell for cell, state in made.cells.items()
                       if probe.block_entity_of(state.name) is not None}
            self.assertEqual(set(made.tiles or {}), holders, f"{made.sweep} {made.index}")
            for cell in holders:
                kind = probe.block_entity_of(made.cells[cell].name)[0]
                self.assertEqual(str(made.tiles[cell]["id"]), kind,
                                 f"{made.sweep} {made.index} {cell}")
                checked += 1
        self.assertGreater(checked, 100)

    def test_a_premise_is_said_new_gone_or_changed_and_who_decides_it(self):
        """A method the fixture does not digest is new to it, never
        changed; one the run did not digest is gone; and a sensor premise
        no sweep asks is decided by the rules' game runs, while one a sweep
        asks is decided by the sweep: a trapdoor's neighbor update, which the
        trapdoor update sweep asks but where it would move ``open``, by the
        sweep, and its toggle and the climb over a ladder by the runs; a
        lectern's analog signal, which ``lectern_analog`` asks, by the sweep,
        and its page turn and a copper bulb's ``checkAndFlip``, which act on
        a server's level alone, by the runs."""
        observer = "net.minecraft.world.level.block.ObserverBlock"
        detector = "net.minecraft.world.level.block.DaylightDetectorBlock"
        lamp = "net.minecraft.world.level.block.RedstoneLampBlock.tick(Lx;)V"
        committed = {lamp: "1" * 64,
                     f"{observer}.tick(Lx;)V": "2" * 64,
                     f"{observer}.updateShape(Lx;)Lx;": "3" * 64,
                     "net.minecraft.Gone.away()V": "4" * 64}
        trapdoor = "net.minecraft.world.level.block.TrapDoorBlock"
        living = "net.minecraft.world.entity.LivingEntity"
        lectern = "net.minecraft.world.level.block.LecternBlock"
        bulb = "net.minecraft.world.level.block.CopperBulbBlock"
        note = "net.minecraft.world.level.block.NoteBlock"
        tnt = "net.minecraft.world.level.block.TntBlock"
        primed = "net.minecraft.world.entity.item.PrimedTnt"
        found = {lamp: "9" * 64,
                 f"{observer}.tick(Lx;)V": "8" * 64,
                 f"{observer}.updateShape(Lx;)Lx;": "7" * 64,
                 f"{observer}.onPlace(Lx;)V": "6" * 64,
                 f"{detector}.getTicker(Lx;)Lx;": "5" * 64,
                 f"{trapdoor}.neighborChanged(Lx;)V": "a" * 64,
                 f"{trapdoor}.toggle(Lx;)V": "b" * 64,
                 f"{living}.trapdoorUsableAsLadder(Lx;)Z": "c" * 64,
                 f"{lectern}.getAnalogOutputSignal(Lx;)I": "d" * 64,
                 f"{lectern}.signalPageChange(Lx;)V": "e" * 64,
                 f"{bulb}.checkAndFlip(Lx;)V": "f" * 64,
                 f"{note}.neighborChanged(Lx;)V": "1" * 64,
                 f"{note}.playNote(Lx;)V": "2" * 64,
                 f"{tnt}.neighborChanged(Lx;)V": "3" * 64,
                 f"{tnt}.prime(Lx;)Z": "4" * 64,
                 f"{primed}.explode()V": "5" * 64}
        path = os.path.join(self.dir, "premises.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"premises": committed}, handle)
        unasked = ": no sweep asks it, so the rules' game runs decide; read its bytecode again"
        self.assertEqual(sorted(probe.premise_changes(found, path)), sorted([
            "RedstoneLampBlock.tick changed since the fixture: the sweep decides",
            "Gone.away is gone since the fixture: the sweep decides",
            "ObserverBlock.updateShape changed since the fixture: the sweep decides",
            "ObserverBlock.tick changed since the fixture" + unasked,
            "ObserverBlock.onPlace is new to the fixture" + unasked,
            "DaylightDetectorBlock.getTicker is new to the fixture" + unasked,
            "TrapDoorBlock.neighborChanged is new to the fixture: the sweep decides",
            "TrapDoorBlock.toggle is new to the fixture" + unasked,
            "LivingEntity.trapdoorUsableAsLadder is new to the fixture" + unasked,
            "LecternBlock.getAnalogOutputSignal is new to the fixture: the sweep decides",
            "LecternBlock.signalPageChange is new to the fixture" + unasked,
            "CopperBulbBlock.checkAndFlip is new to the fixture" + unasked,
            # Asked only at rest: a digest that moves may have moved in the
            # write of ``powered`` no answer holds.
            "NoteBlock.neighborChanged is new to the fixture: the sweep asks it "
            "only in part, so the sweep and the rules' game runs decide; read "
            "its bytecode again",
            "NoteBlock.playNote is new to the fixture" + unasked,
            # Asked only where no signal reaches it: never the priming.
            "TntBlock.neighborChanged is new to the fixture: the sweep asks it "
            "only in part, so the sweep and the rules' game runs decide; read "
            "its bytecode again",
            "TntBlock.prime is new to the fixture" + unasked,
            "PrimedTnt.explode is new to the fixture" + unasked,
        ]))
        self.assertEqual(probe.premise_changes(committed, path), [])
        # Every unasked premise is a sensor, a trapdoor, a lectern, a bulb, a
        # note block, a rail or a TNT premise the tables name.
        named = {(owner, name) for owner, names in (*probe.SENSOR_PREMISES,
                                                    *probe.TRAPDOOR_PREMISES,
                                                    *probe.GROUP5_PREMISES,
                                                    *probe.GROUP8_PREMISES,
                                                    *probe.GROUP10_PREMISES,
                                                    *probe.GROUP11_PREMISES)
                 for name in names}
        self.assertLessEqual(probe.UNASKED_PREMISES, named)
        self.assertLessEqual(probe.PARTLY_ASKED_PREMISES, named)
        self.assertFalse(probe.PARTLY_ASKED_PREMISES & probe.UNASKED_PREMISES)

    def test_check_writes_nothing_and_prints_a_moved_premise_that_decides_nothing(self):
        """The fixture at the target is the game's own, as a run of these
        sweeps wrote it, but for its premises: ``--check`` prints each
        premise that moved, holds all twenty-three sweeps to the fixture and finds
        every one as it holds them (gate 4), and writes nothing. The run
        asks every hand case of the items, as the run that wrote it did: a
        hand sweep cut short is a sweep that moved."""
        with open(self.written, encoding="utf-8") as handle:
            document = json.load(handle)
        document["premises"] = {"net.minecraft.Probe.method()V": "1" * 64,
                                "net.minecraft.Gone.away()V": "2" * 64}
        before = json.dumps(document).encode("utf-8")
        with open(self.target, "wb") as handle:
            handle.write(before)
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out",
                                self.target], hand_items=None)
        self.assertEqual(code, 0, out)
        self.assertIn("nothing written", out)
        self.assertIn("Probe.method changed since the fixture: the sweep decides", out)
        self.assertIn("Gone.away is gone since the fixture: the sweep decides", out)
        self.assertEqual(probe.HELD_SWEEPS, probe.SWEEPS)
        self.assertEqual(len(probe.HELD_SWEEPS), 23)
        for name in probe.HELD_SWEEPS:
            self.assertIn(f"gate 4: the sweep {name} came out as committed\n", out)
        self.assertNotIn("is new", out)
        with open(self.target, "rb") as handle:
            self.assertEqual(handle.read(), before)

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
            "a state that is no state": lambda d: d["states"].__setitem__(
                0, "minecraft:stone["),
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

    def test_a_sweep_record_of_another_kind_is_refused_naming_the_sweep(self):
        """A sweep's record is a mapping of whole numbers, sha256 digests
        and a list of texts, and one of another kind is refused naming the
        sweep and the key, so gate 4 compares only records it could read;
        a key left out stands, since a record composed by hand holds what it
        was given."""
        edits = {
            "the hand sweep's record is int, not a mapping":
                lambda d: d["sweeps"].__setitem__("hand", 5),
            "the hand sweep's record: its strata are str, not a list of texts":
                lambda d: d["sweeps"]["hand"].__setitem__("strata", "spines 1"),
            "the hand sweep's record: its strata hold None, which is no text":
                lambda d: d["sweeps"]["hand"].__setitem__("strata", ["spines 1", None]),
            "the hand sweep's record: its inputs 5 is no sha256 digest":
                lambda d: d["sweeps"]["hand"].__setitem__("inputs", 5),
            "the settle sweep's record: its answers 'AB' is no sha256 digest":
                lambda d: d["sweeps"]["settle"].__setitem__("answers", "AB"),
            "the settle sweep's record: its count True is no whole number":
                lambda d: d["sweeps"]["settle"].__setitem__("count", True),
            "the settle sweep's record: its configurations -1 is no whole number":
                lambda d: d["sweeps"]["settle"].__setitem__("configurations", -1),
            "the settle sweep's record: its seed '4' is no whole number":
                lambda d: d["sweeps"]["settle"].__setitem__("seed", "4"),
        }
        for words, edit in edits.items():
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    read_redstone(text=self._broken(edit))
                self.assertIn(words, str(caught.exception))
        whole = {"seed": 4, "count": 2, "sample": 2, "configurations": 7,
                 "inputs": "0" * 64, "answers": "f" * 64, "strata": ["spines 1"]}
        document = read_redstone(text=self._broken(
            lambda d: d["sweeps"].__setitem__("settle", whole)))
        self.assertEqual((document.sweeps["hand"], document.sweeps["settle"]), ({}, whole))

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


# --------------------------------------------------------------------------
# Tiles: the block entities a case holds
# --------------------------------------------------------------------------

#: Block entities as a chunk stores them, each written as the game's
#: ``Tag.toString()`` writes it: a hopper holding 41 iron ingots, a chest
#: holding a stack of stone, an empty dropper and an empty dispenser.
HOPPER_TILE = ('{Items:[{Slot:0b,count:41,id:"minecraft:iron_ingot"}],'
               'TransferCooldown:-1,id:"minecraft:hopper"}')
CHEST_TILE = '{Items:[{Slot:0b,count:64,id:"minecraft:stone"}],id:"minecraft:chest"}'
DROPPER_TILE = '{id:"minecraft:dropper"}'
DISPENSER_TILE = '{id:"minecraft:dispenser"}'


def _tiled() -> "probe.Generated":
    """A hand case holding four block entities -- a hopper over a chest, a
    dropper and a dispenser beside it -- its tiles listed out of their
    ``(y, z, x)`` order, so whatever writes them must order them."""
    cells = probe._laid({
        (0, -1, 0): "minecraft:chest[facing=north,type=single,waterlogged=false]",
        O: "minecraft:hopper[enabled=true,facing=down]",
        (1, 0, -1): "minecraft:dropper[facing=north,triggered=false]",
        (-1, 0, -1): "minecraft:dispenser[facing=north,triggered=false]",
        (1, -1, 0): "minecraft:stone",
    })
    tiles = {O: parse_snbt(HOPPER_TILE), (1, 0, -1): parse_snbt(DROPPER_TILE),
             (0, -1, 0): parse_snbt(CHEST_TILE), (-1, 0, -1): parse_snbt(DISPENSER_TILE)}
    return probe.Generated("hand", 40, O, cells, ("has", "survives"),
                           name="a_hopper_over_a_chest", expect={"has": "0"},
                           tiles=tiles)


#: Where each tile of :func:`_tiled` stands, in ``(y, z, x)`` order.
TILED_ORDER = ((0, -1, 0), (-1, 0, -1), (1, 0, -1), (0, 0, 0))


def _document(*made) -> "redstone_cases.Redstone":
    """``made`` composed as the probe composes a fixture, each case's game
    answers the model's over its cells and its tiles."""
    said = [answers(PlanView.of(each.cells, block_entities=each.tiles), each.asks,
                    each.center) for each in made]
    return redstone_cases.Redstone(
        GAME_VERSION, DATA_VERSION, GAME_VERSION, {"getter": {}}, {},
        {"side": [], "signal": [], "footing": {}}, (),
        {sweep: {} for sweep in {each.sweep for each in made}},
        tuple(probe._committed(each, found) for each, found in zip(made, said)))


class TileTests(_Scratch):
    """A case's block entities, its tiles, go to the Java in ``tiles.tsv``
    as the game's ``Tag.toString()`` writes them (``to_snbt``), which its
    ``TagParser`` reads, and are kept in the fixture the same way and read
    back with ``parse_snbt``; a case with none is the line, and its sweep
    the digest, they were before a case could carry any. The forms pinned
    here -- an exchange line, the fixture's list of tiles, a tiled inputs
    line -- are this library's own texts; the tags in them are the game's
    ``Tag.toString()``, which ``tests/test_snbt.py`` holds ``to_snbt`` to,
    and a tileless line is held to the vendored digest."""

    def test_tiles_go_to_the_java_in_order_as_the_game_writes_a_tag(self):
        made = _tiled()
        probe.write_exchange(self.dir, [probe.hand_cases()[0], made])
        with open(os.path.join(self.dir, "tiles.tsv"), encoding="utf-8") as handle:
            lines = handle.read().split("\n")
        self.assertEqual(lines.pop(), "")
        rows = [line.split("\t") for line in lines]
        self.assertEqual([row[:3] for row in rows],
                         [["hand", "40", ",".join(map(str, cell))] for cell in TILED_ORDER])
        for row, cell in zip(rows, TILED_ORDER):
            self.assertEqual(len(row), 4, row)
            self.assertEqual(row[3], to_snbt(made.tiles[cell]))
            self.assertEqual(parse_snbt(row[3]), made.tiles[cell])
        with open(os.path.join(self.dir, "cases.tsv"), encoding="utf-8") as handle:
            self.assertEqual([line.split("\t")[:2] for line in handle.read().splitlines()],
                             [["hand", "0"], ["hand", "40"]])
        # The Java reads each line as the four fields written, parses the tag
        # with the game's own parser, and makes the block entity from it with
        # the game's own loader, afresh before each question, giving it the
        # grid as its level.
        for java in ('line.split("\\t", 4)', "TagParser.parseCompoundFully(fields[3])",
                     "BlockPos pos = tile.pos().offset(origin);",
                     "BlockEntity.loadStatic(pos, state, tile.tag().copy(), lookup);",
                     "entity.setLevel(given);",
                     "blockEntities = hooks.tiles(asked, level);",
                     "return made(asked, given);"):
            self.assertIn(java, probe.PROBE)

    def test_a_case_holding_no_block_entity_sends_none(self):
        probe.write_exchange(self.dir, probe.hand_cases())
        with open(os.path.join(self.dir, "tiles.tsv"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "")

    def test_tiles_round_trip_through_the_fixture(self):
        made = _tiled()
        text = probe.compose(_document(probe.hand_cases()[0], made))
        raw = json.loads(text)["cases"]
        self.assertNotIn("tiles", raw[0])
        self.assertEqual(raw[1]["tiles"], [[*cell, to_snbt(made.tiles[cell])]
                                           for cell in TILED_ORDER])
        again = probe.read_back(text)
        self.assertIsNone(again.cases[0].tiles)
        self.assertEqual(again.cases[1].tiles, made.tiles)
        self.assertTrue(all(isinstance(tag, TagCompound)
                            for tag in again.cases[1].tiles.values()))
        self.assertEqual(probe.compose(again), text)

    def test_a_case_with_no_tiles_keeps_its_line_and_its_sweep_its_digest(self):
        """The committed hand sweep -- vendored whole, with the digest of
        every case's inputs -- reads back with no tiles, as every committed
        case of the phase 1 sweeps does (the sweeps of the items carry
        theirs), and its digest is the vendored one whether a line is given
        no tiles or none at all; a case with tiles has them after its asks,
        and is otherwise the same line."""
        document = _vendored()
        phase1 = [case for case in document.cases if case.sweep in probe.PHASE1_SWEEPS]
        self.assertEqual({case.sweep for case in phase1}, set(probe.PHASE1_SWEEPS))
        self.assertTrue(all(case.tiles is None for case in phase1))
        hand = sorted((case for case in document.cases if case.sweep == "hand"),
                      key=lambda case: case.index)
        for tiles in (None, {}):
            self.assertEqual(redstone_cases.digest(
                inputs_line(case.sweep, case.index, case.center, case.cells, case.asks,
                            tiles) for case in hand), document.sweeps["hand"]["inputs"])
        made = _tiled()
        plain = json.loads(inputs_line(made.sweep, made.index, made.center, made.cells,
                                       made.asks))
        tiled = json.loads(inputs_line(made.sweep, made.index, made.center, made.cells,
                                       made.asks, made.tiles))
        self.assertEqual(len(plain), 5)
        self.assertEqual(tiled, [*plain, redstone_cases.tile_items(made.tiles)])

    def test_a_sweeps_inputs_digest_takes_in_its_cases_tiles(self):
        """A sweep's record digests each case's inputs line with the case's
        tiles, so a sweep whose block entities were dropped or moved does
        not come out as committed: the digest is of this library's own
        line, :func:`inputs_line`'s, and moves with a tile as it moves with
        a cell."""
        made = _tiled()
        said = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                       made.center)
        record = probe.sweep_record("hand", [made], [said], [0], ())
        line = inputs_line(made.sweep, made.index, made.center, made.cells, made.asks,
                           made.tiles)
        self.assertEqual(record["inputs"], redstone_cases.digest([line]))
        bare = inputs_line(made.sweep, made.index, made.center, made.cells, made.asks)
        self.assertNotEqual(record["inputs"], redstone_cases.digest([bare]))
        emptied = made._replace(tiles={**made.tiles, O: parse_snbt('{id:"minecraft:hopper"}')})
        self.assertNotEqual(probe.sweep_record("hand", [emptied], [said], [0], ())["inputs"],
                            record["inputs"])

    def test_a_tile_it_cannot_hold_refuses(self):
        made = _tiled()
        text = probe.compose(_document(made))

        def broken(edit):
            document = json.loads(text)
            edit(document["cases"][0])
            return json.dumps(document)

        edits = {
            "a tile at (9, 9, 9), a cell the case does not list":
                lambda case: case["tiles"].append([9, 9, 9, DROPPER_TILE]),
            "two tiles at (0, -1, 0)": lambda case: case["tiles"].append(
                list(case["tiles"][0])),
            "the tile at (0, -1, 0) is a TagInt, not a compound":
                lambda case: case["tiles"][0].__setitem__(3, "5"),
            "the tile at (0, -1, 0) is no tag":
                lambda case: case["tiles"][0].__setitem__(3, "{id:"),
            "the tile at (-1, 0, -1) is not as the game writes it":
                lambda case: case["tiles"][1].__setitem__(3, '{ id: "minecraft:dispenser" }'),
            "is no [x, y, z, snbt] tile": lambda case: case["tiles"][0].__setitem__(0, "0"),
            "is no [x, y, z, snbt] tile.": lambda case: case["tiles"][0].pop(),
            "left out where a case has none": lambda case: case.__setitem__("tiles", []),
        }
        for words, edit in edits.items():
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    read_redstone(text=broken(edit))
                self.assertIn(words.rstrip("."), str(caught.exception))
        # Nor does the exchange send one to the Java, which would make it over
        # air; nor does the model read a case over one.
        stray = made._replace(tiles={**made.tiles, (9, 9, 9): parse_snbt(DROPPER_TILE)})
        with self.assertRaisesRegex(SystemExit, r"a tile at \(9, 9, 9\), a cell the case "
                                                r"does not list"):
            probe.write_exchange(self.dir, [stray])
        with self.assertRaises(NBTError):
            probe.compare([stray], [("0", "1")])


# --------------------------------------------------------------------------
# Gate 4: the phase 1 sweeps stand as committed
# --------------------------------------------------------------------------


class GateTests(_Scratch):
    """Gate 4: while the game asked is the one the fixture at the target was
    asked of, each of the twenty-three sweeps must come out as that fixture holds
    it -- its record and its committed cases, read back -- or nothing is
    written, a sweep it holds no record of refused but one of
    ``NEW_SWEEPS``, which is said to be new; a fixture of another game, or
    none, holds nothing, and one that cannot be read refuses. And a tile the game's loader makes nothing of is the
    game side refusing, exit 2."""

    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.mkdtemp(prefix="probe-redstone-gate-")
        written = os.path.join(cls.shared, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--out", written],
                               counts=GATE_COUNTS, caps=GATE_COUNTS)
        if code != 0:
            raise AssertionError(out)
        with open(written, encoding="utf-8") as handle:
            cls.text = handle.read()
        cls.document = read_redstone(text=cls.text)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.shared, ignore_errors=True)

    def _target(self, edit=None) -> bytes:
        """The class's fixture at the target, edited by ``edit`` (a function
        of its JSON document), as the bytes written."""
        document = json.loads(self.text)
        if edit is not None:
            edit(document)
        data = json.dumps(document).encode("utf-8")
        with open(self.target, "wb") as handle:
            handle.write(data)
        return data

    def _unchanged(self, data: bytes) -> None:
        with open(self.target, "rb") as handle:
            self.assertEqual(handle.read(), data)

    def test_a_moved_sweep_refuses_under_the_same_game_and_not_another(self):
        self.assertEqual(probe.MOVED.format(name="signal"),
                         "the sweep signal came out otherwise than committed: find why "
                         "before writing")
        # A phase 1 sweep and a phase 2 one, each moved alone, run whole;
        # ``sweeps_moved`` is held to every sweep below.
        for name in ("signal", "containers"):
            with self.subTest(sweep=name):
                def moved(document):
                    document["sweeps"][name]["answers"] = "0" * 64

                data = self._target(moved)
                code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                                       counts=GATE_COUNTS, caps=GATE_COUNTS)
                self.assertEqual(code, 1, out)
                self.assertIn(probe.MOVED.format(name=name) + "\n  its record's answers: '"
                              + "0" * 64 + "' committed", out)
                for other in probe.SWEEPS:
                    if other != name:
                        self.assertNotIn(probe.MOVED.format(name=other), out)
                self.assertNotIn("came out as committed", out)
                self.assertIn("nothing written", out)
                self._unchanged(data)

        def moved(document):
            document["sweeps"]["signal"]["answers"] = "0" * 64

        def elsewhere(document):
            moved(document)
            document["game"] = "26.2"

        data = self._target(elsewhere)
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out",
                                self.target], counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 0, out)
        self.assertIn("is 26.2's, not " + GAME_VERSION + "'s: the sweeps are held "
                      "only to a fixture of the game asked", out)
        self.assertNotIn("came out", out)
        self._unchanged(data)

    def test_each_way_a_sweep_can_move_is_named(self):
        """``sweeps_moved`` names the first thing each moved sweep parts
        at, of all twenty-three: a record's field, its strata, a committed case's
        field, a case gone, a record gone -- but the record of a sweep of
        ``NEW_SWEEPS``, which is new, and refused once ``NEW_SWEEPS`` no
        longer names it; a sweep that did not move is not named, and a state
        table numbered otherwise moves nothing, since a case holds states
        rather than their numbers."""
        now = self.document
        self.assertEqual(probe.sweeps_moved(now, now), [])

        def committed(edit):
            document = json.loads(self.text)
            edit(document)
            return read_redstone(text=json.dumps(document))

        def renumbered(document):
            order = list(reversed(range(len(document["states"]))))
            document["states"] = [document["states"][n] for n in order]
            number = {old: new for new, old in enumerate(order)}
            for case in document["cases"]:
                for key in ("cells", "written"):
                    for cell in case.get(key) or ():
                        cell[3] = number[cell[3]]

        self.assertEqual(probe.sweeps_moved(now, committed(renumbered)), [])
        update = [case for case in now.cases if case.sweep == "update"]
        settle = [case for case in now.cases if case.sweep == "settle"]
        first, last = update[0], settle[-1]
        analog = [case for case in now.cases if case.sweep == "analog"][0]
        items = [case for case in now.cases if case.sweep == "item_settle"][-1]
        position = {(case.sweep, case.index): n for n, case in enumerate(now.cases)}

        def answered(document):
            case = document["cases"][position[("update", first.index)]]
            case["game"][0] = "changed"

        def gone(document):
            del document["cases"][position[("settle", last.index)]]

        def unrecorded(document):
            document["sweeps"].pop("hand")
            document["cases"] = [case for case in document["cases"]
                                 if case["sweep"] != "hand"]

        def item_answered(document):
            case = document["cases"][position[("analog", analog.index)]]
            case["game"][0] = "changed"

        def item_gone(document):
            del document["cases"][position[("item_settle", items.index)]]

        def item_unrecorded(document):
            document["sweeps"].pop("hand_items")
            document["cases"] = [case for case in document["cases"]
                                 if case["sweep"] != "hand_items"]

        cases = {
            "a count": (lambda d: d["sweeps"]["update"].__setitem__("count", 41),
                        [("update", f"its record's count: 41 committed, "
                                    f"{now.sweeps['update']['count']} now")]),
            "a stratum": (lambda d: d["sweeps"]["wire_shape"]["strata"].pop(),
                          "wire_shape"),
            "an answer": (answered, [("update", f"its committed case {first.index}: "
                                                f"its game")]),
            "a case": (gone, "settle"),
            "a record": (unrecorded,
                         [("hand", "the committed fixture holds no record of it")]),
            "an item count": (lambda d: d["sweeps"]["containers"].__setitem__("count", 41),
                              [("containers", f"its record's count: 41 committed, "
                                              f"{now.sweeps['containers']['count']} now")]),
            "an item stratum": (lambda d: d["sweeps"]["item_update"]["strata"].pop(),
                                "item_update"),
            "an item answer": (item_answered, [("analog", f"its committed case "
                                                          f"{analog.index}: its game")]),
            "an item case": (item_gone, "item_settle"),
            "an item record": (item_unrecorded,
                               [("hand_items",
                                 "the committed fixture holds no record of it")]),
        }
        for what, (edit, expected) in cases.items():
            with self.subTest(what=what):
                found = probe.sweeps_moved(now, committed(edit))
                if isinstance(expected, str):
                    self.assertEqual([name for name, _where in found], [expected])
                else:
                    self.assertEqual(found, expected)
        for name in probe.SWEEPS:
            with self.subTest(gone=name):
                def dropped(document):
                    document["sweeps"].pop(name)
                    document["cases"] = [case for case in document["cases"]
                                         if case["sweep"] != name]

                no_record = [(name, "the committed fixture holds no record of it")]
                self.assertEqual(probe.sweeps_moved(now, committed(dropped)),
                                 [] if name in probe.NEW_SWEEPS else no_record)
                with mock.patch.object(probe, "NEW_SWEEPS", ()):
                    self.assertEqual(probe.sweeps_moved(now, committed(dropped)),
                                     no_record)
        found = probe.sweeps_moved(now, committed(cases["a stratum"][0]))
        self.assertRegex(found[0][1], r"\Aits strata: \d+ committed, \d+ now; new \[")
        found = probe.sweeps_moved(now, committed(gone))
        self.assertRegex(found[0][1], r"\Aits committed cases: \d+ committed, \d+ now, "
                                      r"parting at the sample's case \d+\Z")

    def test_a_new_sweep_the_fixture_lacks_is_new_and_a_committed_one_refused(self):
        """A fixture of the game asked that lacks a sweep ``NEW_SWEEPS``
        names lets it be absent: the run says it is new, holds every other
        as committed and passes. One that lacks a sweep of the others as well
        is refused naming that sweep alone, and so is one lacking a new sweep
        once ``NEW_SWEEPS`` names it no longer; and a new sweep the fixture
        does record is held as any other, a moved one refused. The
        allowance is asked with ``NEW_SWEEPS`` naming the TNT sweep, as it
        does until the fixture holds it, so the test stands once it is
        emptied."""
        self.assertIs(probe.NEW_SWEEPS, redstone_cases.NEW_SWEEPS)
        self.assertIn(probe.NEW_SWEEPS, (TNT_SWEEPS, ()))
        self.assertLessEqual(set(TNT_SWEEPS), set(probe.HELD_SWEEPS))
        self.assertEqual(probe.NEW.format(name="tnt_update"),
                         "gate 4: the sweep tnt_update is new: the committed fixture "
                         "does not hold it yet")
        named = mock.patch.object(probe, "NEW_SWEEPS", TNT_SWEEPS)
        named.start()
        self.addCleanup(named.stop)

        def without(*names):
            def edit(document):
                for name in names:
                    document["sweeps"].pop(name)
                document["cases"] = [case for case in document["cases"]
                                     if case["sweep"] not in names]
            return edit

        def check():
            return _run(["--version", GAME_VERSION, "--check", "--out", self.target],
                        counts=GATE_COUNTS, caps=GATE_COUNTS)

        data = self._target(without(*probe.NEW_SWEEPS))
        code, out, _err = check()
        self.assertEqual(code, 0, out)
        for name in probe.HELD_SWEEPS:
            if name in probe.NEW_SWEEPS:
                self.assertIn(probe.NEW.format(name=name) + "\n", out)
                self.assertNotIn(f"the sweep {name} came out", out)
            else:
                self.assertIn(f"gate 4: the sweep {name} came out as committed\n", out)
        self.assertIn("nothing written", out)
        self._unchanged(data)

        data = self._target(without("signal", *probe.NEW_SWEEPS))
        code, out, _err = check()
        self.assertEqual(code, 1, out)
        self.assertIn(probe.MOVED.format(name="signal")
                      + "\n  the committed fixture holds no record of it\n", out)
        for name in probe.NEW_SWEEPS:
            self.assertNotIn(probe.MOVED.format(name=name), out)
        self.assertNotIn("came out as committed", out)
        self._unchanged(data)

        data = self._target(without("note_settle"))
        with mock.patch.object(probe, "NEW_SWEEPS", ()):
            code, out, _err = check()
        self.assertEqual(code, 1, out)
        self.assertIn(probe.MOVED.format(name="note_settle")
                      + "\n  the committed fixture holds no record of it\n", out)
        self.assertNotIn("is new", out)
        self._unchanged(data)

        def moved(document):
            document["sweeps"]["note_update"]["answers"] = "0" * 64

        data = self._target(moved)
        code, out, _err = check()
        self.assertEqual(code, 1, out)
        self.assertIn(probe.MOVED.format(name="note_update") + "\n  its record's "
                      "answers: '" + "0" * 64 + "' committed", out)
        self.assertNotIn("is new", out)
        self._unchanged(data)

    def test_a_fixture_it_cannot_read_refuses_and_none_or_another_games_holds_nothing(self):
        held, note = probe.held_fixture(os.path.join(self.dir, "none.json"), GAME_VERSION)
        self.assertIsNone(held)
        self.assertIn("so nothing holds the sweeps", note)
        self._target(lambda document: document.__setitem__("game", "26.1"))
        held, note = probe.held_fixture(self.target, GAME_VERSION)
        self.assertIsNone(held)
        self.assertIn("is 26.1's", note)
        self._target()
        held, note = probe.held_fixture(self.target, GAME_VERSION)
        self.assertEqual((held, note), (self.document, None))
        unrecorded = json.loads(self.text)
        unrecorded["sweeps"]["hand"] = 5
        unreadable = {
            "not JSON": b"the fixture as it was\n",
            "no game": json.dumps({"premises": {}}).encode("utf-8"),
            "no mapping": b"[]",
            "the game's, a sweep's record no mapping":
                json.dumps(unrecorded).encode("utf-8"),
            "the game's, not reading back":
                json.dumps({"game": GAME_VERSION, "cases": []}).encode("utf-8"),
        }
        for what, data in unreadable.items():
            with self.subTest(what=what):
                with open(self.target, "wb") as handle:
                    handle.write(data)
                with self.assertRaises(probe.Unheld) as caught:
                    probe.held_fixture(self.target, GAME_VERSION)
                self.assertIn("nothing written", str(caught.exception))
                if "record" in what:
                    self.assertIn("does not read back (the redstone fixture: the hand "
                                  "sweep's record is int, not a mapping)",
                                  str(caught.exception))
        code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                               counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1, out)
        self.assertIn("does not read back", out)
        self.assertIn("nothing written", out)
        self._unchanged(unreadable["the game's, not reading back"])

    def test_a_tile_the_games_loader_makes_nothing_of_is_exit_2_with_its_words(self):
        words = ('case hand 40, the tile at 0,0,0: BlockEntity.loadStatic made no block '
                 'entity of {id:"minecraft:hopper"} for minecraft:chest[facing=north,'
                 'type=single,waterlogged=false]')

        def refuse(command, cwd, **_kwargs):
            with open(os.path.join(cwd, "answers.tsv.failed"), "w",
                      encoding="utf-8") as handle:
                handle.write(words + "\n")
            return subprocess.CompletedProcess(command, 3, "", "")

        self.assertIn(": BlockEntity.loadStatic made no block entity of ", probe.PROBE)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(probe.COUNTS, GATE_COUNTS), \
                mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", refuse), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(["--version", GAME_VERSION, "--out", self.target])
        self.assertEqual(code, 2)
        self.assertIn(words, err.getvalue())
        self.assertFalse(os.path.exists(self.target))


# --------------------------------------------------------------------------
# The freeze gate 4 rests on
# --------------------------------------------------------------------------

#: The families the model judges once it grows by the comparator, the
#: hopper, the dispenser and the dropper, each by its block's own class.
TEN_FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust", "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch", "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp", "LeverBlock": "lever",
    "ComparatorBlock": "comparator", "HopperBlock": "hopper",
    "DispenserBlock": "dispenser", "DropperBlock": "dropper",
})
#: The containers it judges at rest beside them, by the same rule.
CONTAINER_RESTS = MappingProxyType({
    "ChestBlock": "chest", "BarrelBlock": "barrel", "FurnaceBlock": "furnace",
    "SmokerBlock": "smoker", "BlastFurnaceBlock": "blast furnace",
})


class FreezeTests(unittest.TestCase):
    """The phase 1 sweeps classify their cells by ``PHASE1_FAMILIES``,
    written out in the probe, so every committed phase 1 case's stratum and
    questions come out as the vendored fixture holds them whatever families
    the model judges: here with ``redstone.FAMILIES`` grown to the ten
    classes and the container rests beside them, and grown to all fifteen.
    A probe that read the model's table would move the committed ``signal``
    cases centered on a hopper, ``inert`` when they were vendored, into a
    stratum of their own the fixture does not record. The phase 2 sweeps
    classify theirs by ``PHASE2_FAMILIES``, written out the same way, so a
    family the model gains after them -- the piston -- moves none of them
    either."""

    @classmethod
    def setUpClass(cls):
        cls.document = _vendored()

    def _sweep(self, name):
        return [case for case in self.document.cases if case.sweep == name]

    def assertAsCommitted(self, where):
        """Every committed phase 1 case's stratum is one its sweep records,
        each recorded stratum is some committed case's, and every case's
        questions are the ones the probe asks of it."""
        for sweep in ("wire_shape", "signal", "update"):
            recorded = self.document.sweeps[sweep]["strata"]
            found = set()
            for case in self._sweep(sweep):
                stratum = probe.stratum(case, case.game)
                if stratum not in recorded:
                    self.fail(f"{where}: {sweep} {case.index} comes out {stratum!r}, a "
                              f"stratum the fixture does not record")
                found.add(stratum)
            self.assertEqual(sorted(found), sorted(recorded), f"{where}: {sweep}")
        hand = probe.hand_cases()
        asked = {"wire_shape": lambda case: probe.WIRE_SHAPE_ASKS,
                 "signal": lambda case: probe.SIGNAL_ASKS,
                 "update": lambda case: probe.UPDATE_ASKS[probe._family_word(case.cells[O])],
                 "settle": lambda case: probe.settle_asks(case.cells),
                 "hand": lambda case: hand[case.index].asks}
        for sweep, asks in asked.items():
            for case in self._sweep(sweep):
                assert_sequences_equal(self, asks(case), case.asks,
                                       f"{where}: {sweep} {case.index}'s questions")

    def test_the_committed_sample_holds_centers_a_grown_table_would_move(self):
        grown = []
        for case in self._sweep("signal"):
            chain = classes_of(case.cells[O].name) if O in case.cells else ()
            if chain and chain[0] in TEN_FAMILIES and chain[0] not in probe.PHASE1_FAMILIES:
                grown.append(case.index)
        self.assertTrue(grown, "no committed signal case would move, so the freeze "
                               "would hold nothing")

    def test_the_phase_1_sweeps_stand_as_committed_whatever_the_model_judges(self):
        self.assertAsCommitted("the model's own families")
        for what, families in (("ten families and the container rests", TEN_FAMILIES),
                               ("all fifteen as families",
                                MappingProxyType({**TEN_FAMILIES, **CONTAINER_RESTS}))):
            with self.subTest(what=what), \
                    mock.patch.object(redstone, "FAMILIES", families), \
                    mock.patch.object(redstone, "CONTAINER_RESTS", CONTAINER_RESTS,
                                      create=True):
                self.assertIs(redstone.FAMILIES, families)
                self.assertAsCommitted(what)

    def test_the_frozen_families_are_the_ones_the_committed_sweeps_name(self):
        """``PHASE1_FAMILIES`` is a copy written out, not the model's table,
        and its words are the families the vendored ``update`` strata
        name, the sweep whose centers are the families' own blocks."""
        self.assertIsNot(probe.PHASE1_FAMILIES, redstone.FAMILIES)
        named = {stratum.split(",")[0] for stratum in self.document.sweeps["update"]["strata"]}
        self.assertEqual(named, set(probe.PHASE1_FAMILIES.values()))
        self.assertEqual({probe._family_word(probe._state(block))
                          for _family, block, _weight in probe.UPDATE_CENTERS},
                         set(probe.PHASE1_FAMILIES.values()))

    def test_the_phase_2_families_are_a_copy_written_out(self):
        """``PHASE2_FAMILIES`` is a copy written out, the ten classes of the
        nine families and the five container rests with their words, not the
        model's tables; ``ITEM_FAMILIES`` is it; each entry is what the model
        judges that class by today, and its words are the ones the vendored
        ``item_update`` strata name. And no line of the probe's code reads
        the model's family tables (its docstrings may name them), which is
        what keeps a family the model gains out of the phase 2 sweeps."""
        frozen = probe.PHASE2_FAMILIES
        self.assertIsNot(frozen, redstone.FAMILIES)
        self.assertIs(probe.ITEM_FAMILIES, frozen)
        self.assertEqual(sorted(frozen), sorted([*TEN_FAMILIES, *CONTAINER_RESTS]))
        self.assertEqual(dict(frozen), {**TEN_FAMILIES, **CONTAINER_RESTS})
        self.assertEqual(sorted(probe.PHASE2_CONTAINERS), sorted(CONTAINER_RESTS))
        for name, word in frozen.items():
            self.assertEqual(redstone.FAMILIES.get(name, redstone.CONTAINER_RESTS.get(name)),
                             word, name)
        named = {stratum.split(",")[0]
                 for stratum in self.document.sweeps["item_update"]["strata"]}
        self.assertEqual(named, {word for word in frozen.values()
                                 if word in {kind for kind, _block, _w in probe.ITEM_CENTERS}})
        with open(os.path.join(_TOOLS, "probe_redstone.py"), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        reads = sorted(node.lineno for node in ast.walk(tree)
                       if isinstance(node, ast.Attribute)
                       and isinstance(node.value, ast.Name) and node.value.id == "redstone"
                       and node.attr in ("FAMILIES", "CONTAINER_RESTS"))
        self.assertEqual(reads, [], "tools/probe_redstone.py reads the model's family "
                                    "tables at these lines")

    def test_the_phase_2_sweeps_stand_as_committed_whatever_the_model_judges(self):
        """With the model's tables grown -- by the piston and by a class the
        committed item settle cells hold (glass, ``TransparentBlock``), so
        that a table read from the model would move them -- a copy of the
        probe made while they stand grown, and asked while they still do,
        classifies every committed phase 2 case as the vendored fixture holds
        it: each stratum one its sweep records and each recorded stratum some
        committed case's, and every case's questions the ones the probe asks
        of it (an item settle case by its cells, a hand case by the hand
        list, a drawn case made again from its index and the stored pools).
        One table holding both is asked, the check being most of what this
        costs: a probe that read either at import or at a call would move."""
        grown = MappingProxyType({**TEN_FAMILIES, "PistonBaseBlock": "piston",
                                  "TransparentBlock": "glass"})
        self.assertTrue(any(classes_of(state.name)[:1] == ("TransparentBlock",)
                            for case in self._sweep("item_settle")
                            for state in case.cells.values()),
                        "no committed item settle cell is glass, so the grown table "
                        "would move nothing")
        with mock.patch.object(redstone, "FAMILIES", grown), \
                mock.patch.object(redstone, "CONTAINER_RESTS", CONTAINER_RESTS):
            fresh = _fresh_probe()
            self.assertNotIn("PistonBaseBlock", fresh.ITEM_FAMILIES)
            self.assertNotIn("TransparentBlock", fresh.ITEM_FAMILIES)
            self.assertAsCommittedItems(fresh, "the piston and glass")

    def assertAsCommittedItems(self, fresh, where):
        for sweep in ("analog", "item_update", "containers"):
            recorded = self.document.sweeps[sweep]["strata"]
            found = set()
            for case in self._sweep(sweep):
                stratum = fresh.stratum(case, case.game)
                if stratum not in recorded:
                    self.fail(f"{where}: {sweep} {case.index} comes out {stratum!r}, a "
                              f"stratum the fixture does not record")
                found.add(stratum)
            self.assertEqual(sorted(found), sorted(recorded), f"{where}: {sweep}")
        pools = fresh.pools_from_json(self.document.pools)
        hand = fresh.hand_item_cases()
        asked = {"analog": lambda case: fresh.case("analog", case.index, pools).asks,
                 "item_update": lambda case: fresh.case("item_update", case.index,
                                                        pools).asks,
                 "containers": lambda case: fresh.case("containers", case.index,
                                                       pools).asks,
                 "item_settle": lambda case: fresh.item_settle_asks(case.cells),
                 "hand_items": lambda case: hand[case.index].asks}
        for sweep, asks in asked.items():
            cases = self._sweep(sweep)
            self.assertTrue(cases, sweep)
            for case in cases:
                assert_sequences_equal(self, asks(case), case.asks,
                                       f"{where}: {sweep} {case.index}'s questions")


# --------------------------------------------------------------------------
# The hand cases of the items
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# The sweeps a committed fixture holds, and the two that ask of the sensors
# --------------------------------------------------------------------------


#: The two sweeps that ask of the trapdoor, which the committed fixture has
#: held since 2026-11-30.
TRAPDOOR_SWEEPS = ("trapdoor_update", "trapdoor_settle")
#: The three that ask of the lectern and the waxed copper bulb.
GROUP5_SWEEPS = ("lectern_analog", "lectern_settle", "bulb_update")
#: The two that ask of the note block, which the committed fixture has
#: held since 2026-12-11.
NOTE_SWEEPS = ("note_update", "note_settle")
#: The three that ask of the rails, which the committed fixture has held
#: since 2026-12-15.
RAIL_SWEEPS = ("rail_update", "rail_settle", "rail_turn")
#: The one that asks of the TNT, last, which ``NEW_SWEEPS`` names until
#: ``python tools/probe_redstone.py --version 26.4`` vendors it and is
#: emptied after it: the tests hold both states.
TNT_SWEEPS = ("tnt_update",)


class HeldSweepTests(unittest.TestCase):
    """The committed fixture holds every sweep the code names but a sweep of
    ``NEW_SWEEPS`` it does not hold yet (``expected_sweeps``): so the test
    is green before the run that vendors a new sweep and after it, and a
    committed sweep gone from the fixture is red. Gate 4 holds all
    twenty-three. ``NEW_SWEEPS`` names the TNT sweep or nothing, and every
    test here holds both."""

    def test_the_committed_fixture_holds_every_sweep_but_a_new_one_it_lacks(self):
        held = _vendored().sweeps
        self.assertIn(probe.NEW_SWEEPS, (TNT_SWEEPS, ()))
        self.assertEqual(list(held), list(redstone_cases.expected_sweeps(held)))
        self.assertLessEqual(set(probe.SWEEPS) - set(held), set(probe.NEW_SWEEPS))
        self.assertIs(probe.HELD_SWEEPS, probe.SWEEPS)
        self.assertEqual(len(probe.HELD_SWEEPS), 23)
        self.assertEqual(probe.SWEEPS[12:14], TRAPDOOR_SWEEPS)
        self.assertEqual(probe.SWEEPS[14:17], GROUP5_SWEEPS)
        self.assertEqual(probe.SWEEPS[17:19], NOTE_SWEEPS)
        self.assertEqual(probe.SWEEPS[19:22], RAIL_SWEEPS)
        self.assertEqual(probe.SWEEPS[-1:], TNT_SWEEPS)
        self.assertLessEqual(set(probe.SWEEPS) - set(TNT_SWEEPS), set(held))
        # Both states: naming the TNT sweep, the fixture as it stands and as
        # the run that vendors it leaves it; emptied, only the latter.
        vendored = tuple(held) + tuple(name for name in TNT_SWEEPS if name not in held)
        self.assertEqual(vendored, probe.SWEEPS)
        for new in (TNT_SWEEPS, ()):
            with self.subTest(new=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                expected = redstone_cases.expected_sweeps
                self.assertEqual(expected(vendored), vendored)
                if new:
                    self.assertEqual(expected(held), tuple(held))
                elif set(TNT_SWEEPS) - set(held):
                    self.assertNotEqual(expected(held), tuple(held))

    def test_expected_sweeps_leaves_out_a_new_sweep_alone_and_only_where_it_is_not_held(self):
        sweeps = redstone_cases.SWEEPS
        for new in (TNT_SWEEPS, RAIL_SWEEPS, NOTE_SWEEPS, TRAPDOOR_SWEEPS):
            with self.subTest(new=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                others = tuple(name for name in sweeps if name not in new)
                self.assertEqual(len(others), 23 - len(new))
                expected = redstone_cases.expected_sweeps
                self.assertEqual(expected(others), others)
                self.assertEqual(expected(sweeps), sweeps)
                self.assertEqual(expected(reversed(sweeps)), sweeps)
                self.assertEqual(expected(("hand",)), others)
                self.assertEqual(expected(()), others)
                self.assertEqual(expected((*others, new[-1])),
                                 tuple(name for name in sweeps
                                       if name not in new or name == new[-1]))
                self.assertEqual(expected((*others, "no_such_sweep")), others)
                with mock.patch.object(redstone_cases, "NEW_SWEEPS", ()):
                    self.assertEqual(expected(others), sweeps)


def _observer(facing: str, powered: bool = False) -> BlockState:
    return loads_as(f"minecraft:observer[facing={facing},powered={str(powered).lower()}]")


class SensorSweepTests(unittest.TestCase):
    """The two sweeps that ask of the observer and the daylight detector:
    ``sensor_update``, a sensor at the center of a ball of radius 2, its
    neighbors drawn most often from what reads it; ``sensor_settle``, the
    settle grammar with a detector for each lever and an observer tapped
    beside the line; the watched shape update written as the grid writes it;
    gate 2 taking an observer's watched pulse as rest and nothing else; the
    table they classify by written out; and their premises."""

    @classmethod
    def setUpClass(cls):
        cls.pools = probe.make_pools()
        cls.updates = _first_cases("sensor_update", 64)

    def test_an_unpowered_observer_schedules_its_pulse_from_the_side_it_faces(self):
        """The grid writes the tick a shape update schedules at the asked
        cell with no cell: an unpowered observer's from the side it faces is
        ``same+tick:2:NORMAL``, from any other side ``same``; a powered one
        schedules nothing, nor does a detector."""
        for facing in redstone.SIDES:
            for powered in (False, True):
                view = redstone_cases.view_of({O: _observer(facing, powered)})
                for side in redstone.SIDES:
                    found = answer(view, f"shape:{side}", O)
                    wanted = ("same+tick:2:NORMAL" if side == facing and not powered
                              else "same")
                    self.assertEqual(found, wanted, (facing, powered, side))
                self.assertEqual(answer(view, "neighbor", O), "none")
        # Asked at another cell, the asked cell is still the observer's own.
        view = redstone_cases.view_of({(1, 0, 0): _observer("up")})
        self.assertEqual(answer(view, "shape:up@1,0,0", O), "same+tick:2:NORMAL")
        view = redstone_cases.view_of(
            {O: loads_as("minecraft:daylight_detector[inverted=true,power=4]")})
        self.assertEqual([answer(view, f"shape:{side}", O) for side in redstone.SIDES],
                         ["same"] * 6)

    def test_a_case_is_made_the_same_twice_and_the_sweeps_differ(self):
        for index in (0, 7, 131):
            first = probe.case("sensor_update", index, self.pools)
            assert_same_case(self, first, probe.case("sensor_update", index, self.pools),
                             f"sensor_update {index}")
            self.assertEqual(redstone_cases.tile_items(first.tiles), redstone_cases.tile_items(
                probe.case("sensor_update", index, self.pools).tiles))
        self.assertNotEqual(probe.case("sensor_update", 3, self.pools).cells,
                            probe.case("sensor_update", 4, self.pools).cells)
        self.assertNotEqual(probe.sensor_circuit(0).cells, probe.sensor_circuit(1).cells)
        self.assertNotEqual(probe.sensor_circuit(0).cells, probe.circuit(0).cells)
        self.assertEqual(probe.SWEEP_IDS["sensor_update"], 9)
        self.assertEqual(probe.SWEEP_IDS["sensor_settle"], 10)
        self.assertEqual((probe.COUNTS["sensor_update"], probe.COUNTS["sensor_settle"]),
                         (4096, 256))
        self.assertEqual((probe.CAPS["sensor_update"], probe.CAPS["sensor_settle"]),
                         (100, 30))

    def test_a_sensor_update_case_is_a_sensor_in_a_ball_of_radius_2(self):
        """Its center an observer or a detector, every cell within taxicab 2,
        every block that holds a block entity given its tile, its questions
        the center's -- six shape updates, its neighbor update, whether it
        survives, its own signals weak and strong each way -- then each
        neighbor's, by its family; and over the first cases both sensors,
        both observers' powers, and each reader beside one."""
        centers, beside = set(), set()
        for made in self.updates:
            center = made.cells[O]
            word = probe._family_word(center, probe.GROUP1_FAMILIES)
            self.assertIn(word, ("observer", "daylight detector"))
            centers.add((word, center.properties.get("powered")))
            self.assertTrue(all(sum(map(abs, cell)) <= 2 for cell in made.cells))
            holders = {cell for cell, state in made.cells.items()
                       if probe.block_entity_of(state.name) is not None}
            self.assertEqual(set(made.tiles or {}), holders, made.index)
            asks = [*(f"shape:{side}" for side in redstone.SIDES), "neighbor", "survives",
                    *(f"own:{side}" for side in redstone.SIDES),
                    *(f"owns:{side}" for side in redstone.SIDES)]
            for side in redstone.SIDES:
                cell = redstone.STEP[side]
                at = "@" + ",".join(map(str, cell))
                asks += [f"into{at}", f"best{at}", f"has{at}", f"own:{side}{at}",
                         f"owns:{side}{at}"]
                state = made.cells.get(cell)
                family = None if state is None else probe._family_word(
                    state, probe.GROUP1_FAMILIES)
                beside.add(family)
                if family == "dust":
                    asks += [f"conn{at}", *(f"side:{each}{at}" for each in
                                            redstone.HORIZONTAL), f"target{at}"]
                elif family in ("repeater", "comparator"):
                    asks.append(f"input{at}")
                elif family == "lamp":
                    asks.append(f"fed{at}")
            assert_sequences_equal(self, made.asks, asks, f"sensor_update {made.index}")
        self.assertEqual(centers, {("observer", "false"), ("observer", "true"),
                                   ("daylight detector", None)})
        self.assertLessEqual({"dust", "repeater", "comparator", "lamp"}, beside)

    def test_a_sensor_update_case_is_named_by_its_sensor_and_what_it_powers(self):
        for made in self.updates:
            said = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                           made.center)
            found = probe.stratum(made, said)
            center = made.cells[O]
            powered = any(token.startswith("has@") and value == "1"
                          for token, value in zip(made.asks, said))
            tail = "a neighbor powered" if powered else "no neighbor powered"
            if center.name == "minecraft:observer":
                self.assertRegex(found, r"\Aobserver, (powered|unpowered), back [a-z ]+, ")
            else:
                self.assertRegex(found, r"\Adaylight detector, (inverted|plain), power "
                                        r"(0|1-14|15), ")
            self.assertTrue(found.endswith(tail), found)

    def test_a_sensor_circuit_holds_a_detector_and_an_observer_watching_its_line(self):
        """Each spine's lever is a detector at a power of
        ``DETECTOR_POWERS``, and beside its line an unpowered observer
        faces the cell it watches -- a dust of the line or its end lamp --
        on stone, a column clear of every tap and spur either side; so the
        sweep holds every power, both kinds of watch and both spine counts,
        and nothing but the lever and the tap differs from the settle
        grammar's spine of the same draws."""
        kinds = set()
        for number in range(48):
            made = probe.sensor_circuit(number)
            for spine in made.spines:
                z = spine.lever[2]
                away = -1 if z == 0 else 1
                detector = made.cells[spine.lever]
                self.assertEqual(detector.name, "minecraft:daylight_detector")
                self.assertIn(int(detector.properties["power"]), probe.DETECTOR_POWERS)
                kinds |= spine.kinds
                observers = [cell for cell, state in made.cells.items()
                             if state.name == "minecraft:observer" and cell[2] == z + away]
                self.assertLessEqual(len(observers), 1)
                if not observers:
                    self.assertFalse({"observer dust", "observer lamp"} & spine.kinds)
                    continue
                cell = observers[0]
                state = made.cells[cell]
                self.assertEqual(state.properties["powered"], "false")
                facing = state.properties["facing"]
                watched = probe._at(cell, facing)
                self.assertEqual(watched, (cell[0], 0, z))
                kind = ("observer lamp" if watched == spine.end else "observer dust")
                self.assertIn(kind, spine.kinds)
                if kind == "observer dust":
                    self.assertEqual(made.cells[watched].name, "minecraft:redstone_wire")
                self.assertEqual(state_text(made.cells[(cell[0], -1, cell[2])]),
                                 "minecraft:stone")
                row = [x for (x, y, at) in made.cells
                       if y == 0 and at == z + away and (x, y, at) != cell]
                self.assertTrue(all(abs(x - cell[0]) >= 2 for x in row), number)
            kinds.add(f"spines {len(made.spines)}")
        self.assertLessEqual({"detector 0", "detector 1", "detector 15", "observer dust",
                              "observer lamp", "spines 1", "spines 2"}, kinds)

    def test_its_configurations_are_the_rest_and_a_twin_a_spine_and_pass_gate_2(self):
        """Settled by the model with every detector held as stored, each
        circuit is its rest and, for each spine, a twin: the rest with that
        spine's end lamp flipped, its driver the spine's detector, at the
        index a twin has in the settle grammar; every configuration asks
        every cell of ``GROUP1_FAMILIES`` -- its observers' and detectors'
        among them -- and carries each detector's tile; and the model's own
        answers pass gate 2."""
        for number in range(24):
            made = probe.sensor_settle_cases(number)
            spines = probe.sensor_circuit(number).spines
            self.assertEqual([(each.index, each.kind) for each in made],
                             [(5 * number, "rest"), *((5 * number + 2 + 2 * slot, "twin")
                                                     for slot in range(len(spines)))])
            rest = made[0]
            for slot, twin in enumerate(made[1:]):
                spine = spines[slot]
                self.assertEqual((twin.driver, twin.lamp), (spine.lever, spine.end))
                parted = sorted(cell for cell in rest.cells
                                if rest.cells[cell] != twin.cells[cell])
                self.assertEqual(parted, [spine.end])
            for each in made:
                asked = {token.partition("@")[2] for token in each.asks}
                families = {",".join(map(str, cell)) for cell, state in each.cells.items()
                            if probe._family_word(state, probe.GROUP1_FAMILIES)}
                self.assertEqual(asked, families)
                self.assertEqual(sorted(each.tiles or {}), sorted(
                    cell for cell, state in each.cells.items()
                    if state.name == "minecraft:daylight_detector"))
            said = [answers(PlanView.of(each.cells, block_entities=each.tiles), each.asks,
                            each.center) for each in made]
            self.assertEqual(probe.check_cases(made, said), [], number)

    def test_gate_2_takes_an_observers_watched_pulse_as_rest_and_nothing_else(self):
        made = next(cases for cases in map(probe.sensor_settle_cases, range(32))
                    if any(state.name == "minecraft:observer"
                           for state in cases[0].cells.values()))
        rest = made[0]
        said = list(answers(PlanView.of(rest.cells, block_entities=rest.tiles), rest.asks,
                            rest.center))
        watched = sorted(probe._watched_tokens(rest.cells))
        self.assertTrue(watched)
        for token in watched:
            self.assertEqual(said[rest.asks.index(token)], probe.WATCHED)
        self.assertEqual(probe.check_cases([rest], [tuple(said)]), [])
        # At the watched token itself, any answer but the watched pulse is a
        # cell the game does not find at rest: a longer tick, another
        # priority, a state set.
        cell = watched[0].partition("@")[2]
        for other_answer in ("same+tick:4:NORMAL", "same+tick:2:HIGH",
                             "set:minecraft:stone"):
            moved = list(said)
            moved[rest.asks.index(watched[0])] = other_answer
            faults = probe.check_cases([rest], [tuple(moved)])
            self.assertEqual(len(faults), 1, other_answer)
            self.assertIn(f"sensor settle circuit {rest.circuit} (rest): the game does not "
                          f"find @{cell} at rest", faults[0])
        # The same pulse from a side the observer does not face, or at a
        # dust, is a cell the game does not find at rest.
        observer = watched[0].partition("@")[2]
        other = next(token for token in rest.asks
                     if token.endswith("@" + observer) and token.startswith("shape:")
                     and token not in watched)
        dust = next(token for token in rest.asks if token.startswith("shape:")
                    and rest.cells[tuple(map(int, token.partition("@")[2].split(",")))]
                    .name == "minecraft:redstone_wire")
        for token in (other, dust):
            moved = list(said)
            moved[rest.asks.index(token)] = probe.WATCHED
            faults = probe.check_cases([rest], [tuple(moved)])
            self.assertEqual(len(faults), 1, token)
            self.assertIn(f"sensor settle circuit {rest.circuit} (rest): the game does not "
                          f"find @{token.partition('@')[2]} at rest", faults[0])
        # A twin whose flipped lamp the game finds at rest proves nothing.
        twin = made[1]
        quiet = list(answers(PlanView.of(twin.cells, block_entities=twin.tiles), twin.asks,
                             twin.center))
        lamp = ",".join(map(str, twin.lamp))
        quiet[twin.asks.index(f"neighbor@{lamp}")] = "none"
        faults = probe.check_cases([twin], [tuple(quiet)])
        self.assertEqual(len(faults), 1)
        self.assertIn("proves nothing", faults[0])

    def test_the_sensor_families_are_a_copy_written_out(self):
        """``GROUP1_FAMILIES`` is a table written out, not the model's: the
        six classes of phase 1, the comparator, the observer and the
        daylight detector, each word the one the model judges that class by
        today -- ``FAMILIES`` for the signal readers, ``SENSOR_RESTS`` for
        the two that read no signal."""
        frozen = probe.GROUP1_FAMILIES
        self.assertIsNot(frozen, redstone.FAMILIES)
        self.assertIsNot(frozen, redstone.SENSOR_RESTS)
        self.assertEqual(set(frozen), {*probe.PHASE1_FAMILIES, "ComparatorBlock",
                                       "ObserverBlock", "DaylightDetectorBlock"})
        for name, word in frozen.items():
            self.assertEqual(redstone.FAMILIES.get(name, redstone.SENSOR_RESTS.get(name)),
                             word, name)

    def test_no_detector_is_asked_whether_it_ticks_and_no_observer_its_tick(self):
        """A detector's ``ticks`` asks the level for its dimension type and
        an observer's ``tick`` takes a server's level, so no case of either
        sweep asks them: their methods are held by the premises."""
        cases = [*self.updates, *(each for number in range(16)
                                  for each in probe.sensor_settle_cases(number))]
        for made in cases:
            for token in made.asks:
                kind = token.split("@")[0].split(":")[0]
                self.assertNotIn(kind, ("ticks", "tick"), f"{made.sweep} {made.index}")
        named = {f"{owner}.{method}" for owner, methods in probe.PREMISES
                 for method in methods}
        sensors = {f"net.minecraft.world.level.block.{owner}.{method}"
                   for owner, methods in (
                       ("ObserverBlock", ("updateShape", "startSignal", "tick", "getSignal",
                                          "getDirectSignal", "onPlace")),
                       ("DaylightDetectorBlock", ("ownSignal", "updateSignalStrength",
                                                  "tickEntity", "getTicker")))
                   for method in methods}
        self.assertLessEqual(sensors, named)
        self.assertLessEqual(sensors, {f"{owner}.{method}"
                                       for owner, methods in probe.SENSOR_PREMISES
                                       for method in methods})
        self.assertEqual(probe.PREMISES[-len(probe.SENSOR_PREMISES)
                                        - len(probe.TRAPDOOR_PREMISES)
                                        - len(probe.GROUP5_PREMISES)
                                        - len(probe.GROUP8_PREMISES)
                                        - len(probe.GROUP10_PREMISES)
                                        - len(probe.GROUP11_PREMISES):],
                         (*probe.SENSOR_PREMISES, *probe.TRAPDOOR_PREMISES,
                          *probe.GROUP5_PREMISES, *probe.GROUP8_PREMISES,
                          *probe.GROUP10_PREMISES, *probe.GROUP11_PREMISES))


class TrapdoorSweepTests(unittest.TestCase):
    """The two sweeps that ask of the trapdoor: ``trapdoor_update``, a
    trapdoor at the center of a ball of radius 2 in each of four poses of
    ``open`` and ``powered``, its neighbor update left unasked just where
    the model says it would move both, since the game plays a sound there
    that the grid refuses; ``trapdoor_settle``, the settle grammar with a
    trapdoor for each end lamp, its twin the end's ``powered`` flipped with
    ``open`` as the signal has it, and in one circuit in four a dust of the
    first spine's line standing on a top trapdoor its line opens, which the
    model must refuse to settle thrown and the game is asked only whether
    that dust survives; gate 2 over both; the table they classify by
    written out; and their premises."""

    @classmethod
    def setUpClass(cls):
        cls.pools = probe.make_pools()
        cls.updates = _first_cases("trapdoor_update", 64)

    def test_a_case_is_made_the_same_twice_and_the_sweeps_differ(self):
        for index in (0, 7, 131):
            first = probe.case("trapdoor_update", index, self.pools)
            assert_same_case(self, first, probe.case("trapdoor_update", index, self.pools),
                             f"trapdoor_update {index}")
        for index in (0, 1, 6, 7):
            afresh = {each.index: each
                      for each in probe.trapdoor_settle_cases.__wrapped__(index // 5)}
            assert_same_case(self, probe.case("trapdoor_settle", index), afresh[index],
                             f"trapdoor_settle {index}")
        self.assertNotEqual(probe.case("trapdoor_update", 3, self.pools).cells,
                            probe.case("trapdoor_update", 4, self.pools).cells)
        self.assertNotEqual(probe.trapdoor_circuit(1).cells, probe.trapdoor_circuit(2).cells)
        self.assertEqual((probe.SWEEP_IDS["trapdoor_update"],
                          probe.SWEEP_IDS["trapdoor_settle"]), (11, 12))
        self.assertEqual((probe.COUNTS["trapdoor_update"], probe.COUNTS["trapdoor_settle"]),
                         (4096, 256))
        self.assertEqual((probe.CAPS["trapdoor_update"], probe.CAPS["trapdoor_settle"]),
                         (96, 12))
        self.assertFalse(set(redstone_cases.NEW_SWEEPS) & set(TRAPDOOR_SWEEPS))
        self.assertIn("trapdoor_settle", redstone_cases.SETTLE_SWEEPS)
        self.assertIn("stood", redstone_cases.SETTLE_KINDS)
        self.assertLessEqual({"open", "shut"}, set(redstone_cases.LOAD_READINGS))

    def test_a_neighborhood_is_one_ball_in_four_poses_of_its_trapdoor(self):
        """The four cases of a neighborhood hold the same cells and tiles
        but at the center, a dry iron or oak trapdoor of one facing and half
        in each pose of ``TRAPDOOR_POSES`` in index order; every cell within
        taxicab 2; every block holding a block entity given its tile; and
        the questions the center's six shape updates, whether it survives
        and, but where the model says it would move both ``open`` and
        ``powered``, its neighbor update -- so three cases of four ask it,
        the one left being the pose whose ``open`` and ``powered`` are both
        not the signal the model reads."""
        blocks, halves = set(), set()
        for start in range(0, len(self.updates), 4):
            four = self.updates[start:start + 4]
            centers = [made.cells[O] for made in four]
            first = centers[0]
            blocks.add(first.name)
            halves.add(first.properties["half"])
            self.assertIn(first.name, probe.TRAPDOOR_BLOCKS)
            for made, center, (opened, powered) in zip(four, centers, probe.TRAPDOOR_POSES):
                self.assertEqual(center.name, first.name)
                self.assertEqual(
                    {key: center.properties[key] for key in ("facing", "half")},
                    {key: first.properties[key] for key in ("facing", "half")})
                self.assertEqual((center.properties["open"], center.properties["powered"],
                                  center.properties["waterlogged"]),
                                 (str(opened).lower(), str(powered).lower(), "false"))
                rest = {cell: state for cell, state in made.cells.items() if cell != O}
                self.assertEqual(rest, {cell: state for cell, state
                                        in four[0].cells.items() if cell != O})
                self.assertEqual(redstone_cases.tile_items(made.tiles),
                                 redstone_cases.tile_items(four[0].tiles))
                self.assertTrue(all(sum(map(abs, cell)) <= 2 for cell in made.cells))
                holders = {cell for cell, state in made.cells.items()
                           if probe.block_entity_of(state.name) is not None}
                self.assertEqual(set(made.tiles or {}), holders, made.index)
            view = PlanView.of(four[0].cells, block_entities=four[0].tiles)
            signal = redstone.powered(view, O)
            self.assertIsInstance(signal, bool)
            for made, (opened, powered) in zip(four, probe.TRAPDOOR_POSES):
                asks = [*(f"shape:{side}" for side in redstone.SIDES), "survives"]
                if not (opened != signal and powered != signal):
                    asks.append("neighbor")
                assert_sequences_equal(self, made.asks, asks, f"trapdoor_update "
                                                              f"{made.index}")
            self.assertEqual(sum("neighbor" in made.asks for made in four), 3)
        self.assertEqual(blocks, set(probe.TRAPDOOR_BLOCKS))
        self.assertEqual(halves, set(probe.TRAPDOOR_HALVES))

    def test_the_update_left_unasked_is_the_one_that_moves_open(self):
        """The model's neighbor update of a case asked it sets nothing or
        sets ``powered`` alone, which the game does with no sound; of the
        case left unasked it would set both, where the game's
        ``neighborChanged`` plays a sound that reads ``level.getRandom()``,
        which the grid refuses. And an update the model cannot give is
        asked, so that the game says what it is."""
        for made in self.updates:
            view = PlanView.of(made.cells, block_entities=made.tiles)
            update = redstone.next_update(view, O)
            stored = made.cells[O].properties
            moved = ({key for key in ("open", "powered")
                      if update.neighbor[1].properties[key] != stored[key]}
                     if update.neighbor else set())
            if "neighbor" in made.asks:
                self.assertIn(moved, (set(), {"powered"}), made.index)
                self.assertFalse(probe._sounds(made.cells, made.tiles))
            else:
                self.assertEqual(moved, {"open", "powered"}, made.index)
                self.assertTrue(probe._sounds(made.cells, made.tiles))
        made = self.updates[0]
        unknown = redstone.Unknown("a read the model cannot make")
        with mock.patch.object(probe.redstone, "next_update", lambda view, cell: unknown):
            self.assertFalse(probe._sounds(made.cells, made.tiles))
        self.assertEqual(probe.UNASKED.format(count=1024, cases=4096),
                         "trapdoor_update: 1024 of 4096 neighbor updates not asked, where "
                         "the model says both open and powered would change: the game plays "
                         "a sound there, through level.getRandom(), which the grid refuses "
                         "as a read; held by the premises and by the hatch's game runs")

    def test_a_trapdoor_update_case_is_named_by_its_pose_and_its_neighbor_update(self):
        found = set()
        for made in self.updates:
            said = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                           made.center)
            stratum = probe.stratum(made, said)
            found.add(stratum)
            self.assertRegex(stratum, r"\A(iron|oak) trapdoor, (bottom|top), (open|shut), "
                                      r"(powered|unpowered), neighbor (none|set|not asked)\Z")
            self.assertEqual(stratum.endswith("not asked"), "neighbor" not in made.asks)
        self.assertTrue(any(each.endswith("neighbor set") for each in found))
        self.assertTrue(any(each.endswith("neighbor none") for each in found))

    def test_a_trapdoor_circuit_ends_each_spine_in_a_trapdoor_and_stands_one_in_four(self):
        """Each spine's end is a dry trapdoor of ``TRAPDOOR_BLOCKS``, shut and
        unpowered as written, its kinds naming its block and half; in every
        circuit whose number is a multiple of ``STOOD_EVERY``, and in no
        other, the first spine's line stands a dust at its own height on a
        top trapdoor in place of the stone under it, shut and unpowered,
        and its kinds say ``stood``."""
        kinds = set()
        for number in range(48):
            made = probe.trapdoor_circuit(number)
            for slot, spine in enumerate(made.spines):
                end = made.cells[spine.end]
                self.assertIn(end.name, probe.TRAPDOOR_BLOCKS)
                self.assertEqual((end.properties["open"], end.properties["powered"],
                                  end.properties["waterlogged"]), ("false", "false", "false"))
                word = end.name.split(":")[1].split("_")[0]
                self.assertIn(f"trapdoor {word} {end.properties['half']}", spine.kinds)
                kinds |= spine.kinds
                if slot or number % probe.STOOD_EVERY:
                    self.assertIsNone(spine.stood, number)
                    self.assertNotIn("stood", spine.kinds)
                    continue
                self.assertIsNotNone(spine.stood, number)
                self.assertIn("stood", spine.kinds)
                x, y, z = spine.stood
                self.assertEqual((y, z), (0, spine.lever[2]))
                self.assertEqual(spine.floor, (x, -1, z))
                self.assertEqual(made.cells[spine.stood].name, redstone.WIRE)
                floor = made.cells[spine.floor]
                self.assertIn(floor.name, probe.TRAPDOOR_BLOCKS)
                self.assertEqual((floor.properties["half"], floor.properties["open"],
                                  floor.properties["powered"]), ("top", "false", "false"))
        self.assertIn("stood", kinds)
        self.assertLessEqual({f"trapdoor {word} {half}" for word in ("iron", "oak")
                              for half in probe.TRAPDOOR_HALVES}, kinds)

    def test_its_configurations_and_their_loads_pass_gate_2(self):
        """A circuit is its rest, and for each spine its lever thrown and a
        twin -- the thrown configuration with the end trapdoor's
        ``powered`` alone flipped -- or, for a stood spine, one case of kind
        ``stood`` at the thrown configuration's index: its rest with the
        lever thrown and the trapdoor under the dust open and powered,
        asking only whether that dust survives, its loads read none. Every
        other configuration asks every cell of ``TRAPDOOR_FAMILIES``, and
        reads each load ``lit``, ``dark``, ``open`` or ``shut``; the model's
        own answers pass gate 2, the stood dust's ``0``."""
        stood = 0
        for number in range(16):
            made = probe.trapdoor_settle_cases(number)
            circuit = probe.trapdoor_circuit(number)
            expected = [(5 * number, "rest")]
            for slot, spine in enumerate(circuit.spines):
                if spine.stood is not None:
                    expected.append((5 * number + 1 + 2 * slot, "stood"))
                else:
                    expected += [(5 * number + 1 + 2 * slot, "worked"),
                                 (5 * number + 2 + 2 * slot, "twin")]
            self.assertEqual([(each.index, each.kind) for each in made], expected)
            rest = made[0]
            by_index = {each.index: each for each in made}
            for each in made:
                if each.kind == "stood":
                    stood += 1
                    spine = next(s for s in circuit.spines if s.lever == each.driver)
                    dust = ",".join(map(str, spine.stood))
                    self.assertEqual(each.asks, (f"survives@{dust}",))
                    self.assertEqual(each.loads, {})
                    parted = sorted(cell for cell in set(rest.cells) | set(each.cells)
                                    if rest.cells.get(cell) != each.cells.get(cell))
                    self.assertEqual(parted, sorted([spine.lever, spine.floor]))
                    self.assertEqual(each.cells[spine.lever], redstone.worked(
                        rest.cells[spine.lever]))
                    floor = each.cells[spine.floor].properties
                    self.assertEqual((floor["open"], floor["powered"]), ("true", "true"))
                    continue
                asked = {token.partition("@")[2] for token in each.asks}
                families = {",".join(map(str, cell)) for cell, state in each.cells.items()
                            if probe._family_word(state, probe.TRAPDOOR_FAMILIES)}
                self.assertEqual(asked, families)
                self.assertTrue(set(each.loads.values()) <= {"lit", "dark", "open", "shut"})
                if each.kind == "twin":
                    worked = by_index[each.index - 1]
                    parted = sorted(cell for cell in each.cells
                                    if each.cells[cell] != worked.cells[cell])
                    self.assertEqual(parted, [each.lamp])
                    was, now = worked.cells[each.lamp], each.cells[each.lamp]
                    self.assertEqual(now.properties["open"], was.properties["open"])
                    self.assertNotEqual(now.properties["powered"], was.properties["powered"])
                    self.assertEqual(was.properties["open"], was.properties["powered"])
            said = [answers(PlanView.of(each.cells), each.asks, each.center)
                    for each in made]
            self.assertEqual(probe.check_cases(made, said), [], number)
        self.assertEqual(stood, 4)

    def test_gate_2_wants_the_stood_dust_dropped_and_each_twin_not_at_rest(self):
        made = probe.trapdoor_settle_cases(0)
        said = [answers(PlanView.of(each.cells), each.asks, each.center) for each in made]
        stood = next(n for n, each in enumerate(made) if each.kind == "stood")
        self.assertEqual(said[stood], ("0",))
        kept = [*said[:stood], ("1",), *said[stood + 1:]]
        faults = probe.check_cases(made, kept)
        self.assertEqual(len(faults), 1)
        self.assertIn("trapdoor settle circuit 0 (stood): the game keeps the dust @",
                      faults[0])
        self.assertIn("= 1, where it must drop it", faults[0])
        made = next(cases for cases in map(probe.trapdoor_settle_cases, range(1, 16))
                    if any(each.kind == "twin" for each in cases))
        said = [answers(PlanView.of(each.cells), each.asks, each.center) for each in made]
        twin = next(n for n, each in enumerate(made) if each.kind == "twin")
        end = ",".join(map(str, made[twin].lamp))
        self.assertRegex(said[twin][made[twin].asks.index(f"neighbor@{end}")],
                         r"\Aset:minecraft:(iron|oak)_trapdoor\[")
        quiet = list(said[twin])
        quiet[made[twin].asks.index(f"neighbor@{end}")] = "none"
        faults = probe.check_cases(made, [*said[:twin], tuple(quiet), *said[twin + 1:]])
        self.assertEqual(len(faults), 1)
        self.assertIn("trapdoor settle circuit", faults[0])
        self.assertIn("proves nothing", faults[0])

    def test_the_model_refuses_every_thrown_stood_circuit_naming_the_trapdoor(self):
        """With the lever of a stood spine thrown, the model's settle gives
        the dust, and every cell it feeds, an ``Unknown`` naming the
        trapdoor under it; where it gives any of them a state the tool
        refuses the circuit (``Unrefused``), and a run refuses whole, exit
        1, asking the game nothing."""
        fed_any = 0
        for number in range(0, 64, probe.STOOD_EVERY):
            spine = probe.trapdoor_circuit(number).spines[0]
            rest = dict(probe.trapdoor_settle_cases(number)[0].cells)
            thrown = redstone.worked(rest[spine.lever])
            found = redstone.settle(PlanView.of(rest), list(rest),
                                    forced={spine.lever: thrown})
            fed = probe._fed_by(rest, spine, thrown)
            fed_any += bool(fed)
            for cell in (spine.stood, *fed):
                self.assertTrue(probe._names(found.states[cell], spine.floor),
                                (number, cell, found.states[cell]))
        self.assertGreater(fed_any, 8)
        spine = probe.trapdoor_circuit(0).spines[0]
        other = (spine.floor[0] + 1, spine.floor[1], spine.floor[2])
        self.assertTrue(probe._names(redstone.Unknown("x", cells=(spine.floor,)),
                                     spine.floor))
        self.assertTrue(probe._names(redstone.Unknown(f"the trapdoor at {spine.floor}"),
                                     spine.floor))
        self.assertFalse(probe._names(redstone.Unknown("x", cells=(other,)), spine.floor))
        self.assertFalse(probe._names(redstone.Unknown(f"the cell at {other}"),
                                      spine.floor))
        self.assertFalse(probe._names(probe._state("minecraft:stone"), spine.floor))
        real = redstone.settle

        def elsewhere(view, cells, **kwargs):
            found = real(view, cells, **kwargs)
            states = {cell: (redstone.Unknown("a read elsewhere", cells=(other,))
                             if isinstance(value, redstone.Unknown) else value)
                      for cell, value in found.states.items()}
            return found._replace(states=states)

        with mock.patch.object(probe.redstone, "settle", elsewhere):
            with self.assertRaisesRegex(probe.Unrefused, r"trapdoor settle circuit 0: "):
                probe.trapdoor_settle_cases.__wrapped__(0)

        def judging(view, cells, **kwargs):
            found = real(view, cells, **kwargs)
            states = {cell: (view.state(cell) if isinstance(value, redstone.Unknown)
                             else value) for cell, value in found.states.items()}
            return found._replace(states=states)

        with mock.patch.object(probe.redstone, "settle", judging):
            with self.assertRaisesRegex(probe.Unrefused,
                                        r"trapdoor settle circuit 0: with its lever at .* "
                                        r"thrown, the dust at .* stands on the trapdoor at "
                                        r".*, which its line opens, and the model gives"):
                probe.trapdoor_settle_cases.__wrapped__(0)
        probe.trapdoor_settle_cases.cache_clear()
        self.addCleanup(probe.trapdoor_settle_cases.cache_clear)
        game = _Game()
        scratch = tempfile.mkdtemp(prefix="probe-redstone-trapdoor-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        with mock.patch.object(probe, "_names", lambda value, door: False):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertFalse(os.path.exists(target))
        self.assertEqual(code, 1)
        self.assertIn("the model judged what a trapdoor its circuit opens drops: "
                      "trapdoor settle circuit 0", err)
        self.assertIn("nothing asked", err)
        self.assertEqual(game.asked, [])

    def test_a_run_says_what_it_did_not_ask_and_what_the_stood_circuits_showed(self):
        scratch = tempfile.mkdtemp(prefix="probe-redstone-trapdoor-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out", target],
                               counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(target))
        updates = [probe.case("trapdoor_update", index, self.pools)
                   for index in range(GATE_COUNTS["trapdoor_update"])]
        skipped = sum("neighbor" not in made.asks for made in updates)
        self.assertEqual(skipped, 1)
        self.assertIn(probe.UNASKED.format(count=skipped, cases=len(updates)) + "\n", out)
        self.assertIn(probe.STOOD.format(count=1, circuits=1) + "\n", out)
        self.assertIn("trapdoor_settle: 1 stood-on circuits of 1: with the lever thrown the "
                      "model refuses each", out)

    def test_an_update_left_unasked_where_the_game_plays_no_sound_refuses_the_run(self):
        """Of a ball's four poses one at most is left unasked, and that one
        holds ``open`` and ``powered`` equal; a model that says both change
        anywhere else leaves updates unasked that the game would answer, so
        the run refuses, exit 1, asking the game nothing."""
        updates = [probe.case("trapdoor_update", index, self.pools) for index in range(64)]
        self.assertEqual(probe.unasked_faults(updates), [])
        with mock.patch.object(probe, "_sounds", lambda cells, tiles: True):
            loud = [probe.case("trapdoor_update", index, self.pools) for index in range(8)]
            faults = probe.unasked_faults(loud)
            self.assertEqual(len(faults), 4 + 2, faults)
            self.assertIn("trapdoor_update neighborhood 0: 4 of its 4 poses leave the "
                          "neighbor update unasked (0, 1, 2, 3)", faults[4])
            self.assertIn("trapdoor_update 1: its neighbor update is left unasked with "
                          "open=false and powered=true", faults[0])
            game = _Game()
            scratch = tempfile.mkdtemp(prefix="probe-redstone-trapdoor-")
            self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
            target = os.path.join(scratch, "redstone.json")
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(target))
        self.assertIn("trapdoor updates unasked that the game would answer without a "
                      "sound; nothing asked", err)
        self.assertEqual(game.asked, [])

    def test_the_trapdoor_families_are_a_copy_written_out(self):
        """``GROUP2_FAMILIES`` is the trapdoor alone, written out, not the
        model's table, its word the one the model judges it by today; a
        trapdoor settle configuration asks of it and the six classes of
        phase 1 (``TRAPDOOR_FAMILIES``)."""
        self.assertEqual(dict(probe.GROUP2_FAMILIES), {"TrapDoorBlock": "trapdoor"})
        self.assertIsNot(probe.GROUP2_FAMILIES, redstone.FAMILIES)
        self.assertEqual(dict(probe.TRAPDOOR_FAMILIES),
                         {**probe.PHASE1_FAMILIES, "TrapDoorBlock": "trapdoor"})
        for name, word in probe.TRAPDOOR_FAMILIES.items():
            self.assertEqual(redstone.FAMILIES.get(name), word, name)
        for block in probe.TRAPDOOR_BLOCKS:
            self.assertEqual(classes_of(block)[0], "TrapDoorBlock", block)

    def test_the_trapdoors_methods_are_among_the_premises_and_the_unasked_named(self):
        named = {f"{owner}.{method}" for owner, methods in probe.PREMISES
                 for method in methods}
        trapdoor = {f"net.minecraft.world.level.block.TrapDoorBlock.{method}"
                    for method in ("neighborChanged", "updateShape", "useWithoutItem",
                                   "toggle", "getShape")}
        trapdoor |= {"net.minecraft.world.level.block.LadderBlock.getShape",
                     "net.minecraft.world.entity.LivingEntity.trapdoorUsableAsLadder"}
        self.assertEqual({f"{owner}.{method}" for owner, methods in probe.TRAPDOOR_PREMISES
                          for method in methods}, trapdoor)
        self.assertLessEqual(trapdoor, named)
        unasked = {f"{owner}.{method}" for owner, method in probe.UNASKED_PREMISES}
        self.assertEqual(trapdoor & unasked, trapdoor - {
            "net.minecraft.world.level.block.TrapDoorBlock.neighborChanged",
            "net.minecraft.world.level.block.TrapDoorBlock.updateShape"})


NOTE = "minecraft:note_block"


def _blind_north(original):
    """``redstone._powered`` with a note block blind to the signal from its
    north side: a mutation of the note block's signal reading, every other
    block read as ``original`` reads it."""
    def powered(view, cell):
        state = view.state(cell)
        if state is None or state.name != NOTE:
            return original(view, cell)
        x, y, z = cell
        return redstone._any_positive(
            redstone._signal(view, (x + dx, y + dy, z + dz), back, False)
            for side, (dx, dy, dz), back in redstone._AROUND if side != "north")
    return powered


def _below_only(original):
    """``redstone._note_instrument`` with a head over a note block giving it
    nothing: a mutation of the instrument rule, the block under it read
    whatever stands over it."""
    def instrument(view, cell):
        x, y, z = cell
        under = view.state((x, y - 1, z))
        if under is None:
            return original(view, cell)
        if probe.works_above_note_block(under.name):
            return "harp", "a head under it"
        return probe.instrument_of(under.name), "the block under it"
    return instrument


def _grid_refusal(made) -> str:
    """The read the game's grid refuses a note update case at that asks its
    neighbor update where the note block would change: a rise whose stored
    instrument is a head's, or under air, sounds the note first
    (``NoteBlock.playNote``, javap 26.4, 0-37), refused at
    ``Level.blockEvent``; any other change writes ``powered`` through
    ``Level.setBlockAndUpdate``."""
    center = made.cells[O]
    if center.properties["powered"] == "false":
        heads = {probe.instrument_of(head) for head in probe.NOTE_HEADS}
        over = made.cells.get((0, 1, 0))
        if center.properties["instrument"] in heads or over is None \
                or over.name in AIR_BLOCKS:
            return "Level.blockEvent"
    return "Level.setBlockAndUpdate"


class _GridGame(_Game):
    """The model as it stands unpatched, answering as the game's grid does:
    every case of every sweep answered by the model with ``patched``'s
    patches lifted, and a note update case that asks its neighbor update
    where the unpatched model reads the note block changing refused at the
    read the grid refuses (:func:`_grid_refusal`), and a rail update case
    that asks it where the unpatched model reads the rail's ``powered``
    moving refused at ``Level.setBlockAndUpdate`` -- the game side
    refusing, exit 2. ``patched`` is the patch objects to lift while it answers."""

    def __init__(self, *patched):
        super().__init__()
        self.patched = patched

    def __call__(self, cases, classpath, work):
        for patch in self.patched:
            patch.stop()
        try:
            for made in cases:
                if made.sweep == "note_update" and "neighbor" in made.asks \
                        and not probe._note_rests(made.cells, made.tiles):
                    raise probe.GameFailed(
                        f"the game side refused note_update {made.index}: a read the "
                        f"grid does not answer: {_grid_refusal(made)}")
                if made.sweep == "rail_update" and "neighbor" in made.asks \
                        and probe.rail_pose(made.cells, made.tiles) in ("rising",
                                                                        "falling"):
                    raise probe.GameFailed(
                        f"the game side refused rail_update {made.index}: a read the "
                        f"grid does not answer: Level.setBlockAndUpdate")
            said = [answers(PlanView.of(made.cells, block_entities=made.tiles),
                            made.asks, made.center) for made in cases]
        finally:
            for patch in self.patched:
                patch.start()
        self.asked.append(len(cases))
        self.answered.extend(zip(cases, said))
        return probe.Asked(said, {"net.minecraft.Probe.method()V": "0" * 64}, 224)


class NoteSweepTests(unittest.TestCase):
    """The two sweeps that ask of the note block: ``note_update``, a note
    block at the center of a ball of radius 2 in each of four poses of its
    ``powered`` and its ``instrument``, its six shape updates and its
    signal asked everywhere and its neighbor update only where the model
    reads it at rest, since the grid answers no write of ``powered``;
    ``note_settle``, a line powering a note block and the one beside it,
    its twin the end lamp flipped and never a note block; the three counts
    a run prints; the draw refused before the game is asked where it is not
    what the sweep must be; a mutation of the note block's signal reading
    and one of its instrument rule, each caught; the table they classify
    by, written out; and their premises."""

    @classmethod
    def setUpClass(cls):
        cls.pools = probe.make_pools()

    def test_a_case_is_made_the_same_twice_and_the_sweeps_differ(self):
        for index in (0, 7, 131):
            first = probe.case("note_update", index, self.pools)
            assert_same_case(self, first, probe.case("note_update", index, self.pools),
                             f"note_update {index}")
        for index in (0, 1, 2, 6, 7):
            afresh = {each.index: each
                      for each in probe.note_settle_cases.__wrapped__(index // 5)}
            assert_same_case(self, probe.case("note_settle", index), afresh[index],
                             f"note_settle {index}")
        self.assertIsNone(probe.case("note_settle", 3))
        self.assertNotEqual(probe.case("note_update", 3, self.pools).cells,
                            probe.case("note_update", 4, self.pools).cells)
        self.assertNotEqual(probe.note_circuit(1)[0].cells, probe.note_circuit(2)[0].cells)
        self.assertEqual((probe.SWEEP_IDS["note_update"], probe.SWEEP_IDS["note_settle"]),
                         (16, 17))
        self.assertEqual((probe.COUNTS["note_update"], probe.COUNTS["note_settle"]),
                         (4096, 256))
        self.assertEqual((probe.CAPS["note_update"], probe.CAPS["note_settle"]),
                         (80, 24))
        self.assertIn("note_settle", redstone_cases.SETTLE_SWEEPS)
        self.assertEqual(redstone_cases.SWEEPS[17:19], NOTE_SWEEPS)
        self.assertFalse(set(NOTE_SWEEPS) & set(redstone_cases.NEW_SWEEPS))

    def test_each_neighborhood_holds_four_poses_of_powered_and_instrument(self):
        """A neighborhood's four cases share every cell but the note block's
        own state, which takes each of :data:`NOTE_POSES` by ``index % 4``:
        ``powered`` false and true, the instrument the blocks over and under
        give it (the probe's own reading of the facts) and another. Every
        case asks the six shape updates and ``has``."""
        for neighborhood in (0, 5, 117):
            made = [probe.case("note_update", 4 * neighborhood + pose, self.pools)
                    for pose in range(4)]
            rest = [{cell: state for cell, state in each.cells.items() if cell != O}
                    for each in made]
            self.assertTrue(all(cells == rest[0] for cells in rest), neighborhood)
            given = probe._given_instrument(made[0].cells.get((0, 1, 0)),
                                            made[0].cells.get((0, -1, 0)))
            for pose, each in enumerate(made):
                powered, tuned = probe.NOTE_POSES[pose]
                props = each.cells[O].properties
                self.assertEqual(each.cells[O].name, NOTE)
                self.assertEqual(props["powered"], str(powered).lower())
                self.assertEqual(props["instrument"] == given, tuned)
                self.assertEqual(each.asks[:7], (*(f"shape:{side}" for side in probe.SIDES),
                                                 "has"))
                self.assertIn(each.asks[7:], ((), ("neighbor",)))

    def test_the_probes_instrument_rule_is_the_models_on_every_drawn_case(self):
        """The probe writes the instrument the blocks give by its own
        reading of the facts, never the model's, and the two agree over the
        sweep's first thousand cases: every tuned pose rests in its shape
        updates by the model, and every other is stale from below and above
        alone."""
        for made in _first_cases("note_update", 1000):
            view = PlanView.of(made.cells, block_entities=made.tiles)
            found = redstone.next_update(view, O)
            props = made.cells[O].properties
            tuned = probe.NOTE_POSES[made.index % 4][1]
            moved = {side for side, _state in found.shape}
            self.assertEqual(moved, set() if tuned else {"down", "up"}, made.index)

    def test_the_write_is_not_asked(self):
        """``NoteBlock.neighborChanged`` writes ``powered`` through
        ``Level.setBlockAndUpdate``, which the grid does not answer, so no
        case of either sweep asks a neighbor update of a note block the
        model reads changing: a note update case asks it exactly where the
        model reads it at rest, and every note settle configuration's note
        blocks are at rest, a twin's flipped cell a lamp."""
        for made in _first_cases("note_update", 400):
            rests = probe._note_rests(made.cells, made.tiles)
            self.assertIsNotNone(rests, made.index)
            self.assertEqual("neighbor" in made.asks, rests, made.index)
            if "neighbor" in made.asks:
                view = PlanView.of(made.cells, block_entities=made.tiles)
                self.assertEqual(answer(view, "neighbor", O), "none", made.index)
        for number in range(12):
            for made in probe.note_settle_cases(number):
                view = PlanView.of(made.cells, block_entities=made.tiles)
                notes = [cell for cell, state in made.cells.items() if state.name == NOTE]
                self.assertEqual(len(notes), 2, number)
                for cell in notes:
                    token = "neighbor@" + ",".join(map(str, cell))
                    self.assertEqual(answer(view, token, O), "none",
                                     (number, made.kind, cell))
                if made.kind == "twin":
                    self.assertEqual(made.cells[made.lamp].name, "minecraft:redstone_lamp")
        self.assertIn("left unasked", probe.NOTE_UNASKED)
        self.assertIn("Level.setBlockAndUpdate", probe.NOTE_UNASKED)

    def test_the_whole_sweep_counts_its_poses_and_draws_what_it_must(self):
        """Over all 4,096 cases half rest, a neighborhood's two ``powered``
        poses one at rest and one not; the rising and falling are the
        rest, the counts a run prints, summing to the cases; each pose rests
        in at least a quarter of its cells; and nothing is wrong with the
        draw."""
        made = _first_cases("note_update", 4096)
        poses = probe.note_poses(made)
        self.assertEqual(poses, {"resting": 2048, "rising": 1302, "falling": 746,
                                 "unknown": 0})
        self.assertEqual(sum(poses.values()), 4096)
        self.assertEqual(probe.note_faults(made), [])
        unpowered = [each for each in made
                     if each.cells[O].properties["powered"] == "false"]
        asked = sum("neighbor" in each.asks for each in unpowered)
        self.assertEqual((len(unpowered), asked), (2048, poses["falling"]))
        self.assertGreaterEqual(4 * asked, len(unpowered))
        self.assertGreaterEqual(4 * (2048 - poses["falling"]), 2048)

    def test_a_run_prints_the_three_counts(self):
        scratch = tempfile.mkdtemp(prefix="probe-redstone-note-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out", target],
                               counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(target))
        made = _first_cases("note_update", GATE_COUNTS["note_update"])
        poses = probe.note_poses(made)
        self.assertEqual(sum(poses[key] for key in ("resting", "rising", "falling")),
                         len(made))
        self.assertTrue(poses["rising"] and poses["resting"])
        line = probe.NOTE_UNASKED.format(cases=len(made), **poses)
        self.assertIn(line + "\n", out)
        self.assertRegex(line, r"\Anote_update: 32 cases, \d+ asked their neighbor update, "
                               r"where the model reads them at rest; \d+ rise and \d+ fall")

    def test_a_draw_that_asks_a_changing_pose_is_refused_before_the_game(self):
        """A probe whose rest test said every pose rests would ask the
        game the write it cannot answer: the draw is refused first, exit 1,
        naming the cases, and nothing is asked; and so is one that leaves a
        resting pose unasked, or counts that do not match the draw."""
        made = list(_first_cases("note_update", 32))
        self.assertEqual(probe.note_faults(made), [])
        with mock.patch.object(probe, "_note_rests", lambda cells, tiles: True):
            loud = [probe.case("note_update", index, self.pools) for index in range(32)]
        faults = probe.note_faults(loud)
        self.assertTrue(any("its neighbor update is asked, where the model reads it "
                            "changing" in fault for fault in faults), faults)
        quiet = [each._replace(asks=each.asks[:7]) for each in made]
        self.assertTrue(any("left unasked, where the model reads it at rest" in fault
                            for fault in probe.note_faults(quiet)))
        self.assertTrue(any("half" in fault for fault in probe.note_faults(made[:-1])))
        game = _Game()
        scratch = tempfile.mkdtemp(prefix="probe-redstone-note-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        with mock.patch.object(probe, "_note_rests", lambda cells, tiles: True):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1)
        self.assertIn("the note update sweep's draw is not what it must be", err)
        self.assertEqual(game.asked, [])
        self.assertFalse(os.path.exists(target))

    def test_a_mutation_of_the_note_blocks_signal_reading_is_caught(self):
        """A note block blind to the signal from its north reads the
        neighborhood of cases 64 to 67 otherwise than the game: the sweep
        then asks a neighbor update of a pose the game finds changing,
        which the grid refuses (exit 2) -- case 64 a rise, refused at
        ``Level.blockEvent``, as the game's grid refused it -- and ``has``
        disagrees there; the unmutated run over the same cases passes."""
        counts = {**GATE_COUNTS, "note_update": 68}
        made = probe.case("note_update", 64, self.pools)
        view = PlanView.of(made.cells, block_entities=made.tiles)
        truth = answer(view, "has", O)
        blind = mock.patch.object(redstone, "_powered", _blind_north(redstone._powered))
        blind.start()
        try:
            self.assertNotEqual(answer(view, "has", O), truth)
            mutated = [probe.case("note_update", index, self.pools)
                       for index in range(64, 68)]
        finally:
            blind.stop()
        honest = [probe.case("note_update", index, self.pools) for index in range(64, 68)]
        self.assertNotEqual([each.asks for each in mutated], [each.asks for each in honest])
        scratch = tempfile.mkdtemp(prefix="probe-redstone-note-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out", target],
                               game=_GridGame(), counts=counts, caps=counts)
        self.assertEqual(code, 0, out)
        blind = mock.patch.object(redstone, "_powered", _blind_north(redstone._powered))
        blind.start()
        try:
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=_GridGame(blind), counts=counts, caps=counts)
        finally:
            blind.stop()
        self.assertEqual(code, 2)
        self.assertIn("note_update 64: a read the grid does not answer: "
                      "Level.blockEvent", err)
        self.assertFalse(os.path.exists(target))

    def test_a_mutation_of_the_instrument_rule_is_caught_by_a_shape_update(self):
        """A model whose note block takes no instrument from a head over it
        answers a shape update from below or above otherwise than the game
        for every case with a head there -- the first, 0 to 3 -- so the run
        refuses, exit 1, naming a shape update, and writes nothing."""
        made = probe.case("note_update", 0, self.pools)
        self.assertTrue(probe.works_above_note_block(made.cells[(0, 1, 0)].name))
        scratch = tempfile.mkdtemp(prefix="probe-redstone-note-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        deaf = mock.patch.object(redstone, "_note_instrument",
                                 _below_only(redstone._note_instrument))
        deaf.start()
        try:
            code, out, _err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=_GridGame(deaf), counts=GATE_COUNTS,
                                   caps=GATE_COUNTS)
        finally:
            deaf.stop()
        self.assertEqual(code, 1, out)
        self.assertIn("answers disagree", out)
        self.assertRegex(out, r"note_update 0\b")
        self.assertRegex(out, r"shape:(down|up): the game same, the model "
                              r"minecraft:note_block\[instrument=harp,")
        self.assertFalse(os.path.exists(target))

    def test_a_settle_configuration_is_at_rest_but_its_flipped_lamp(self):
        """Gate 2 over the model's own answers: every note block, repeater,
        dust, lever and lamp of a note settle configuration is at rest,
        the thrown lever powering the first note block and so the one
        beside it, and a twin's flipped lamp is not; and a twin whose lamp
        the game found at rest is refused."""
        made = [each for number in range(8) for each in probe.note_settle_cases(number)]
        said = [_model_answers(each) for each in made]
        self.assertEqual(probe.check_cases(made, said), [])
        worked = [each for each in made if each.kind == "worked"]
        for each in worked:
            notes = sorted(cell for cell, state in each.cells.items() if state.name == NOTE)
            self.assertEqual({each.cells[cell].properties["powered"] for cell in notes},
                             {"true"}, each.circuit)
        twin = next(each for each in made if each.kind == "twin")
        lamp = ",".join(map(str, twin.lamp))
        rested = [("none" if token.endswith("@" + lamp) and token.startswith("neighbor")
                   else answer_) for token, answer_ in zip(twin.asks, _model_answers(twin))]
        faults = probe.check_cases([twin], [rested])
        self.assertTrue(any("the twin's flipped lamp" in fault for fault in faults), faults)

    def test_the_note_families_are_a_copy_written_out(self):
        """``GROUP8_FAMILIES`` is the note block alone, written out, not the
        model's table, its word the one the model judges it by today; a note
        settle configuration asks of it and the six classes of phase 1
        (``NOTE_FAMILIES``)."""
        self.assertEqual(dict(probe.GROUP8_FAMILIES), {"NoteBlock": "note"})
        self.assertIsNot(probe.GROUP8_FAMILIES, redstone.FAMILIES)
        self.assertEqual(dict(probe.NOTE_FAMILIES),
                         {**probe.PHASE1_FAMILIES, "NoteBlock": "note"})
        for name, word in probe.NOTE_FAMILIES.items():
            self.assertEqual(redstone.FAMILIES.get(name), word, name)
        self.assertEqual(classes_of(NOTE)[0], "NoteBlock")
        made = probe.note_settle_cases(0)[0]
        asked = {token.partition("@")[2] for token in made.asks}
        for cell in made.cells:
            word = probe._family_word(made.cells[cell], probe.NOTE_FAMILIES)
            self.assertEqual(",".join(map(str, cell)) in asked, word is not None, cell)
        note = next(state for state in made.cells.values() if state.name == NOTE)
        with mock.patch.object(redstone, "FAMILIES",
                               MappingProxyType({**redstone.FAMILIES,
                                                 "NoteBlock": "changed"})):
            self.assertEqual(probe._family_word(note, probe.NOTE_FAMILIES), "note")

    def test_the_note_blocks_methods_are_among_the_premises_and_the_unasked_named(self):
        named = {f"{owner}.{method}" for owner, methods in probe.PREMISES
                 for method in methods}
        note = {f"net.minecraft.world.level.block.NoteBlock.{method}"
                for method in ("neighborChanged", "playNote", "updateShape",
                               "setInstrument", "triggerEvent")}
        self.assertEqual({f"{owner}.{method}" for owner, methods in probe.GROUP8_PREMISES
                          for method in methods}, note)
        self.assertLessEqual(note, named)
        unasked = {f"{owner}.{method}" for owner, method in probe.UNASKED_PREMISES}
        self.assertEqual(note & unasked, {
            "net.minecraft.world.level.block.NoteBlock.playNote",
            "net.minecraft.world.level.block.NoteBlock.triggerEvent"})
        # ``neighborChanged`` is asked only where the note block rests, so a
        # moved digest of it is the sweep's and the game runs' both.
        partly = {f"{owner}.{method}" for owner, method in probe.PARTLY_ASKED_PREMISES}
        self.assertEqual(note & partly, {
            "net.minecraft.world.level.block.NoteBlock.neighborChanged"})


RAILS = ("minecraft:rail", "minecraft:powered_rail", "minecraft:activator_rail",
         "minecraft:detector_rail")


def _blind_back(original):
    """``redstone._find_rail_signal`` with a powered rail's chain blind
    backward: a mutation of the chain, the forward walk as ``original``
    walks it."""
    def find(view, cell, state, forward, depth):
        if not forward:
            return False
        return original(view, cell, state, forward, depth)
    return find


class RailSweepTests(unittest.TestCase):
    """The three sweeps that ask of the rails: ``rail_update``, a powered
    or an activator rail at the center of a ball of radius 2, stored
    unpowered and powered, its shape updates, its signal, its chain either
    way and whether it survives asked everywhere and its neighbor update
    only where the model reads it at rest or removed, since the grid
    answers no write of ``powered``; ``rail_settle``, a lever feeding a
    run of 1 to 12 rails, a quarter of them broken inside, its twin the
    last rail flipped; ``rail_turn``, every state of the four rail blocks
    turned five ways; no waterlogged rail in the two that read a level;
    the counts a run prints; the draw refused before the game is asked
    where it is not what the sweep must be; a mutation of the chain caught;
    the table they classify by, written out; and their premises."""

    @classmethod
    def setUpClass(cls):
        cls.pools = probe.make_pools()

    def test_the_sweeps_are_numbered_counted_capped_and_made_the_same_twice(self):
        self.assertEqual(redstone_cases.SWEEPS[19:22], RAIL_SWEEPS)
        self.assertEqual(len(redstone_cases.SWEEPS), 23)
        self.assertIn("rail_settle", redstone_cases.SETTLE_SWEEPS)
        self.assertEqual(tuple(probe.SWEEP_IDS[name] for name in RAIL_SWEEPS),
                         (18, 19, 20))
        self.assertEqual(tuple(probe.COUNTS[name] for name in RAIL_SWEEPS),
                         (4096, 256, 92))
        self.assertEqual(tuple(probe.CAPS[name] for name in RAIL_SWEEPS), (100, 24, 92))
        self.assertFalse(set(RAIL_SWEEPS) & set(redstone_cases.NEW_SWEEPS))
        for index in (0, 7, 131, 4095):
            assert_same_case(self, probe.case("rail_update", index, self.pools),
                             probe.case("rail_update", index, self.pools),
                             f"rail_update {index}")
        for index in (0, 1, 2, 6, 7):
            afresh = {each.index: each
                      for each in probe.rail_settle_cases.__wrapped__(index // 5)}
            assert_same_case(self, probe.case("rail_settle", index), afresh[index],
                             f"rail_settle {index}")
        self.assertIsNone(probe.case("rail_settle", 3))
        self.assertNotEqual(probe.case("rail_update", 2, self.pools).cells,
                            probe.case("rail_update", 4, self.pools).cells)
        self.assertNotEqual(probe.rail_circuit(1).cells, probe.rail_circuit(2).cells)

    def test_every_state_of_the_four_rails_is_turned_and_the_count_is_the_registry_s(self):
        """``rail_turn`` is every state of the four rail blocks, counted off
        the registry -- the plain rail's ten shapes and the other three's six
        each, powered and not, dry and wet: 92 -- the waterlogged among
        them, each alone at the center asked its five turns."""
        made = probe.sweep_cases("rail_turn", self.pools)
        self.assertEqual(len(made), 92)
        states = [each.cells[O] for each in made]
        self.assertEqual(len(set(map(str, states))), 92)
        self.assertEqual({state.name for state in states}, set(RAILS))
        self.assertEqual(sum(state.name == "minecraft:rail" for state in states), 20)
        self.assertEqual(sum(state.properties["waterlogged"] == "true"
                             for state in states), 46)
        for each in made:
            self.assertEqual(list(each.cells), [O])
            self.assertEqual(each.asks, tuple(f"turn:{turn}" for turn in redstone_cases.TURNS))

    def test_a_turn_is_the_schematic_vocabularys_and_composes_as_the_games_does(self):
        """The model's turn of every rail state: four quarter turns and two
        mirrors come back to the state; three quarter turns are the one
        counterclockwise; the two mirrors together are the half turn; and
        the turns the game's ``RailShape`` rules give, case by case --
        ``LEFT_RIGHT`` turning north into south, ``FRONT_BACK`` east into
        west -- with ``powered`` and ``waterlogged`` kept."""
        def turned(state, turn):
            return BlockState.parse(answer(PlanView.of({O: state}), f"turn:{turn}", O))

        self.assertEqual(dict(redstone_cases.TURN_OPS), {
            "clockwise_90": ("rotate", 1), "clockwise_180": ("rotate", 2),
            "counterclockwise_90": ("rotate", 3), "left_right": ("mirror", "z"),
            "front_back": ("mirror", "x")})
        for state in probe.rail_turn_states():
            once = turned(state, "clockwise_90")
            for turn in ("clockwise_90", "clockwise_180", "counterclockwise_90",
                         "left_right", "front_back"):
                self.assertEqual({key: value for key, value in turned(state, turn)
                                  .properties.items() if key != "shape"},
                                 {key: value for key, value in state.properties.items()
                                  if key != "shape"}, (state, turn))
            self.assertEqual(str(turned(turned(turned(once, "clockwise_90"),
                                               "clockwise_90"), "clockwise_90")),
                             str(loads_as(state)), state)
            self.assertEqual(str(turned(turned(once, "clockwise_90"), "clockwise_90")),
                             str(turned(state, "counterclockwise_90")), state)
            self.assertEqual(str(turned(turned(state, "left_right"), "left_right")),
                             str(loads_as(state)), state)
            self.assertEqual(str(turned(turned(state, "left_right"), "front_back")),
                             str(turned(state, "clockwise_180")), state)
        cases = {
            ("north_south", "clockwise_90"): "east_west",
            ("ascending_east", "clockwise_90"): "ascending_south",
            ("ascending_north", "counterclockwise_90"): "ascending_west",
            ("ascending_east", "left_right"): "ascending_east",
            ("ascending_north", "left_right"): "ascending_south",
            ("ascending_east", "front_back"): "ascending_west",
            ("ascending_north", "front_back"): "ascending_north",
            ("south_east", "clockwise_90"): "south_west",
            ("south_east", "left_right"): "north_east",
            ("south_east", "front_back"): "south_west",
            ("north_west", "clockwise_180"): "south_east",
        }
        for (shape, turn), wanted in cases.items():
            state = loads_as(f"minecraft:rail[shape={shape},waterlogged=false]")
            self.assertEqual(turned(state, turn).properties["shape"], wanted,
                             (shape, turn))

    def test_no_waterlogged_rail_is_drawn_where_a_level_is_read(self):
        """A waterlogged rail's updates schedule the water's tick, which the
        grid refuses: neither ``rail_update`` nor ``rail_settle`` draws one,
        anywhere in a case; and a draw holding one is refused by name."""
        updates = _first_cases("rail_update", 4096)
        settles = probe.sweep_cases("rail_settle", self.pools)
        self.assertEqual(len(settles), 768)
        self.assertEqual(len({each.circuit for each in settles}), 256)
        for each in (*updates, *settles):
            for state in each.cells.values():
                self.assertFalse(probe._wet_rail(state), (each.sweep, each.index))
        self.assertEqual(probe.wet_rails((*updates, *settles)), [])
        wet = updates[0]._replace(cells={**updates[0].cells, O: loads_as(
            str(updates[0].cells[O]).replace("waterlogged=false", "waterlogged=true"))})
        self.assertTrue(probe._wet_rail(wet.cells[O]))
        self.assertEqual(len(probe.wet_rails([wet])), 1)
        self.assertTrue(any("waterlogged" in fault for fault in probe.rail_faults([wet])))

    def test_the_whole_update_sweep_counts_its_poses_and_draws_what_it_must(self):
        """Over all 4,096 cases: each center a powered or an activator rail
        in each of the six straight shapes, half stored unpowered and half
        powered; the poses the model reads -- the counts a run prints --
        summing to the cases, each stored pose at rest in at least a
        quarter of its own cases; the neighbor update asked exactly at rest
        or removed; and nothing wrong with the draw."""
        made = _first_cases("rail_update", 4096)
        poses = probe.rail_poses(made)
        self.assertEqual(poses, {"resting": 1827, "rising": 1039, "falling": 788,
                                 "removed": 442, "unknown": 0})
        self.assertEqual(sum(poses.values()), 4096)
        self.assertEqual(probe.rail_faults(made), [])
        self.assertEqual(sum("neighbor" in each.asks for each in made),
                         poses["resting"] + poses["removed"])
        centers = collections.Counter((each.cells[O].name, each.cells[O].properties["shape"],
                                       each.cells[O].properties["powered"])
                                      for each in made)
        self.assertEqual(len(centers), 24)
        self.assertEqual(set(centers.values()), {4096 // 24, 4096 // 24 + 1})
        for each in made:
            self.assertEqual(each.asks[:10], (*(f"shape:{side}" for side in probe.SIDES),
                                              "has", "chain:f", "chain:b", "survives"))
            self.assertIn(each.asks[10:], ((), ("neighbor",)))

    def test_the_write_is_not_asked(self):
        """``PoweredRailBlock.updateState`` writes ``powered`` through
        ``Level.setBlockAndUpdate``, which the grid does not answer, so a
        rail update case asks its neighbor update exactly where the model
        reads the rail at rest -- the answer ``none`` -- or removed --
        ``remove``; and the line a run prints says so."""
        for made in _first_cases("rail_update", 400):
            pose = probe.rail_pose(made.cells, made.tiles)
            self.assertEqual("neighbor" in made.asks, pose in ("resting", "removed"),
                             made.index)
            if "neighbor" in made.asks:
                view = PlanView.of(made.cells, block_entities=made.tiles)
                self.assertEqual(answer(view, "neighbor", O),
                                 "none" if pose == "resting" else "remove", made.index)
        self.assertIn("left unasked", probe.RAIL_UNASKED)
        self.assertIn("Level.setBlockAndUpdate", probe.RAIL_UNASKED)

    def test_a_run_prints_the_counts(self):
        scratch = tempfile.mkdtemp(prefix="probe-redstone-rail-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out", target],
                               counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(target))
        made = _first_cases("rail_update", GATE_COUNTS["rail_update"])
        poses = probe.rail_poses(made)
        self.assertTrue(poses["rising"] and poses["falling"] and poses["resting"])
        line = probe.RAIL_UNASKED.format(
            cases=len(made), asked=sum("neighbor" in each.asks for each in made), **poses)
        self.assertIn(line + "\n", out)
        self.assertRegex(line, r"\Arail_update: 40 cases, \d+ asked their neighbor "
                               r"update, \d+ where the model reads them at rest and \d+ "
                               r"removed; \d+ rise and \d+ fall, left unasked")

    def test_a_draw_that_asks_a_changing_pose_is_refused_before_the_game(self):
        """A probe whose rest test said every pose rests would ask the
        game the write it cannot answer: the draw is refused first, exit 1,
        and nothing is asked; and so is one that leaves a resting pose
        unasked, or stores the two poses unevenly."""
        made = list(_first_cases("rail_update", 40))
        self.assertEqual(probe.rail_faults(made), [])
        with mock.patch.object(probe, "_rail_asks_neighbor", lambda cells, tiles: True):
            loud = [probe.case("rail_update", index, self.pools) for index in range(40)]
        faults = probe.rail_faults(loud)
        self.assertTrue(any("its neighbor update is asked, where the model reads it "
                            "rising" in fault for fault in faults), faults)
        quiet = [each._replace(asks=each.asks[:10]) for each in made]
        self.assertTrue(any("left unasked, where the model reads it resting" in fault
                            for fault in probe.rail_faults(quiet)))
        self.assertTrue(any("where the draw stores each in half" in fault
                            for fault in probe.rail_faults(made[:-1])))
        game = _Game()
        scratch = tempfile.mkdtemp(prefix="probe-redstone-rail-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        with mock.patch.object(probe, "_rail_asks_neighbor", lambda cells, tiles: True):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1)
        self.assertIn("the rail sweeps' draw is not what it must be", err)
        self.assertEqual(game.asked, [])
        self.assertFalse(os.path.exists(target))

    def test_a_waterlogged_settle_rail_refuses_the_run_before_the_game(self):
        """A rail settle configuration holding a waterlogged rail refuses the
        run, exit 1, before the game is asked anything and with nothing
        written: the run's own refusal, not only the draw's."""
        drawn = probe._CONFIGURATIONS["rail_settle"]

        def wet(number):
            made = drawn(number)
            if number:
                return made
            first = made[0]
            cell = next(cell for cell, state in sorted(first.cells.items())
                        if state.name in probe.RAIL_BLOCKS)
            soaked = loads_as(str(first.cells[cell]).replace("waterlogged=false",
                                                              "waterlogged=true"))
            self.assertTrue(probe._wet_rail(soaked))
            return (first._replace(cells={**first.cells, cell: soaked}), *made[1:])

        game = _Game()
        scratch = tempfile.mkdtemp(prefix="probe-redstone-rail-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        with mock.patch.dict(probe._CONFIGURATIONS, {"rail_settle": wet}):
            code, _out, err = _run(["--version", GAME_VERSION, "--out", target],
                                   game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1, err)
        self.assertIn("the rail sweeps' draw is not what it must be", err)
        self.assertIn("rail_settle 0: a waterlogged rail at", err)
        self.assertEqual(game.asked, [])
        self.assertFalse(os.path.exists(target))

    def test_gate_2_holds_each_pose_to_the_games_own_answers(self):
        """Which poses go unasked is the model's reading alone, so gate 2
        holds it to the answers every case does ask: a rail left unasked must
        survive and its stored ``powered`` must not be what the game computes
        of ``has``, ``chain:f`` and ``chain:b``; one asked and answered
        ``none`` must be. The model's own answers pass; each departure is a
        fault; and a run whose rest test reads one resting rail as rising is
        refused by the gate, exit 1 and nothing written."""
        made = _first_cases("rail_update", 40)
        said = [list(_model_answers(each)) for each in made]
        self.assertEqual(probe.check_cases(made, said), [])
        poses = [probe.rail_pose(each.cells, each.tiles) for each in made]
        rest = poses.index("resting")
        moving = next(at for at, pose in enumerate(poses)
                      if pose in ("rising", "falling"))

        def answered(at, **change):
            asks = list(made[at].asks)
            found = list(said[at])
            for token, value in change.items():
                found[asks.index(token.replace("_", ":"))] = value
            return found

        unasked = made[rest]._replace(asks=made[rest].asks[:10])
        faults = probe.check_cases([unasked], [said[rest][:10]])
        self.assertTrue(any("at rest in the game, where the model read its powered "
                            "moving" in fault for fault in faults), faults)
        stored = made[moving].cells[O].properties["powered"] == "true"
        still = answered(moving, has="1" if stored else "0", chain_f="0", chain_b="0")
        faults = probe.check_cases([made[moving]], [still])
        self.assertTrue(any("at rest in the game" in fault for fault in faults), faults)
        faults = probe.check_cases([made[moving]], [answered(moving, survives="0")])
        self.assertTrue(any("does not survive there" in fault for fault in faults), faults)
        stored = made[rest].cells[O].properties["powered"] == "true"
        flipped = answered(rest, has="0" if stored else "1", chain_f="0", chain_b="0")
        faults = probe.check_cases([made[rest]], [flipped])
        self.assertTrue(any("answered none" in fault for fault in faults), faults)
        target_cells = made[rest].cells
        reading = probe.rail_pose

        def misread(cells, tiles):
            found = reading(cells, tiles)
            if cells == target_cells:
                return "rising" if found == "resting" else found
            return found

        game = _Game()
        scratch = tempfile.mkdtemp(prefix="probe-redstone-rail-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        with mock.patch.object(probe, "rail_pose", misread):
            code, out, err = _run(["--version", GAME_VERSION, "--out", target],
                                  game=game, counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"rail update {made[rest].index}: stored powered=", out)
        self.assertIn("where the model read its powered moving", out)
        self.assertFalse(os.path.exists(target))

    def test_a_mutation_of_the_chain_is_caught(self):
        """A chain blind backward reads otherwise than the game wherever a
        rail is carried only from behind: the run over the same cases with
        the model as it stands passes, and the mutated one refuses, nonzero
        and nothing written -- the game side refusing a neighbor update the
        mutated model reads at rest where the rail's ``powered`` moves, or
        the answers disagreeing at ``chain:b``."""
        counts = {**GATE_COUNTS, "rail_update": 40}
        made = _first_cases("rail_update", 40)
        backed = [each for each in made
                  if answer(PlanView.of(each.cells, block_entities=each.tiles),
                            "chain:b", O) == "1"]
        self.assertTrue(backed)
        scratch = tempfile.mkdtemp(prefix="probe-redstone-rail-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = _run(["--version", GAME_VERSION, "--check", "--out", target],
                               game=_GridGame(), counts=counts, caps=counts)
        self.assertEqual(code, 0, out)
        blind = mock.patch.object(redstone, "_find_rail_signal",
                                  _blind_back(redstone._find_rail_signal))
        blind.start()
        try:
            code, out, err = _run(["--version", GAME_VERSION, "--out", target],
                                  game=_GridGame(blind), counts=counts, caps=counts)
        finally:
            blind.stop()
        self.assertIn(code, (1, 2), out + err)
        self.assertTrue("chain:b" in out or "Level.setBlockAndUpdate" in err, out + err)
        self.assertFalse(os.path.exists(target))

    def test_a_settle_configuration_is_at_rest_but_its_flipped_rail(self):
        """Gate 2 over the model's own answers: every powered or activator
        rail of a rail settle configuration is stored as the game computes
        it, the thrown lever carrying an unbroken run nine rails and no
        further, and a twin's flipped last rail is not; and a twin whose
        flipped rail the game found at rest is refused, as is a rail the
        game reads otherwise than it is stored."""
        made = [each for number in range(24) for each in probe.rail_settle_cases(number)]
        said = [_model_answers(each) for each in made]
        self.assertEqual(probe.check_cases(made, said), [])
        for number in range(256):
            circuit = probe.rail_circuit(number)
            spine = circuit.spines[0]
            if "unbroken" not in spine.kinds:
                continue
            worked = probe.rail_settle_cases(number)[1]
            self.assertEqual([worked.loads[rail] for rail in spine.lamps],
                             ["powered"] * min(9, len(spine.lamps))
                             + ["unpowered"] * max(0, len(spine.lamps) - 9), number)
        twin = next(each for each in made if each.kind == "twin")
        cell = ",".join(map(str, twin.lamp))
        stored = twin.cells[twin.lamp].properties["powered"] == "true"
        rested = [("1" if stored else "0") if token == f"has@{cell}" else
                  ("0" if token in (f"chain:f@{cell}", f"chain:b@{cell}") else answer_)
                  for token, answer_ in zip(twin.asks, _model_answers(twin))]
        faults = probe.check_cases([twin], [rested])
        self.assertTrue(any("the twin's flipped rail" in fault for fault in faults), faults)
        worked = next(each for each in made if each.kind == "worked")
        first = ",".join(map(str, probe.rail_circuit(worked.circuit).spines[0].lamps[0]))
        wrong = [("0" if token == f"has@{first}" else answer_)
                 for token, answer_ in zip(worked.asks, _model_answers(worked))]
        faults = probe.check_cases([worked], [wrong])
        self.assertTrue(any(f"does not find the rail @{first} at rest" in fault
                            for fault in faults), faults)

    def test_a_quarter_of_the_runs_are_broken_inside(self):
        """Every circuit's run is 1 to 12 rails of one block along one of
        four ways from its lever, each on stone; about a quarter of those
        three or more long break inside with a rail of the other block, a
        plain rail or a rail across the line, never at either end; the
        strata cover every way, both blocks, every kind of break and the
        lengths about the chain's reach of nine."""
        kinds = collections.Counter()
        for number in range(256):
            circuit = probe.rail_circuit(number)
            spine = circuit.spines[0]
            kinds.update(spine.kinds)
            rails = [cell for cell, state in circuit.cells.items()
                     if "BaseRailBlock" in classes_of(state.name)]
            self.assertTrue(1 <= len(rails) <= 12, number)
            for cell in rails:
                self.assertEqual(circuit.cells[(cell[0], -1, cell[2])].name,
                                 "minecraft:stone", number)
            broken = set(rails) - set(spine.lamps)
            self.assertEqual(len(broken), 0 if "unbroken" in spine.kinds else 1, number)
            self.assertNotIn(spine.end, broken)
        self.assertEqual(kinds["unbroken"] + sum(kinds[f"broken by {kind}"]
                                                 for kind in probe.RAIL_BREAKS), 256)
        self.assertTrue(40 <= 256 - kinds["unbroken"] <= 80, kinds)
        for word in ("runs east", "runs west", "runs south", "runs north",
                     "block powered_rail", "block activator_rail", "run 1",
                     "run 2 to 8", "run 9", "run 10 to 12", "broken by other",
                     "broken by plain", "broken by across"):
            self.assertTrue(kinds[word], word)

    def test_the_rail_families_are_a_copy_written_out(self):
        """``GROUP10_FAMILIES`` is the two rail classes, written out, not the
        model's table, their words the ones the model judges them by today;
        a rail settle configuration asks of every rail of them and nothing
        else."""
        self.assertEqual(dict(probe.GROUP10_FAMILIES),
                         {"PoweredRailBlock": "powered rail", "RailBlock": "rail"})
        self.assertIsNot(probe.GROUP10_FAMILIES, redstone.FAMILIES)
        for name, word in probe.GROUP10_FAMILIES.items():
            self.assertEqual(redstone.FAMILIES.get(name), word, name)
        made = probe.rail_settle_cases(0)[0]
        asked = {token.partition("@")[2] for token in made.asks}
        for cell in made.cells:
            word = probe._family_word(made.cells[cell], probe.GROUP10_FAMILIES)
            self.assertEqual(",".join(map(str, cell)) in asked, word is not None, cell)
        rail = next(state for state in made.cells.values()
                    if state.name in probe.RAIL_BLOCKS)
        with mock.patch.object(redstone, "FAMILIES",
                               MappingProxyType({**redstone.FAMILIES,
                                                 "PoweredRailBlock": "changed"})):
            self.assertEqual(probe._family_word(rail, probe.GROUP10_FAMILIES),
                             "powered rail")

    def test_the_rails_methods_are_among_the_premises_and_the_unasked_named(self):
        named = {f"{owner}.{method}" for owner, methods in probe.PREMISES
                 for method in methods}
        block = "net.minecraft.world.level.block."
        rails = {block + method for method in (
            "PoweredRailBlock.updateState", "PoweredRailBlock.findPoweredRailSignal",
            "PoweredRailBlock.isSameRailWithPower", "PoweredRailBlock.rotate",
            "PoweredRailBlock.mirror", "BaseRailBlock.neighborChanged",
            "BaseRailBlock.shouldBeRemoved", "BaseRailBlock.canSurvive",
            "BaseRailBlock.updateShape", "BaseRailBlock.rotate", "BaseRailBlock.mirror",
            "RailBlock.updateState", "RailBlock.rotate", "RailBlock.mirror",
            "DetectorRailBlock.rotate", "DetectorRailBlock.mirror")}
        self.assertEqual({f"{owner}.{method}" for owner, methods in probe.GROUP10_PREMISES
                          for method in methods}, rails)
        self.assertLessEqual(rails, named)
        self.assertEqual(probe.PREMISES[-len(probe.GROUP10_PREMISES)
                                        - len(probe.GROUP11_PREMISES):
                                        -len(probe.GROUP11_PREMISES)],
                         probe.GROUP10_PREMISES)
        unasked = {f"{owner}.{method}" for owner, method in probe.UNASKED_PREMISES}
        self.assertEqual(rails & unasked, {block + "RailBlock.updateState"})
        partly = {f"{owner}.{method}" for owner, method in probe.PARTLY_ASKED_PREMISES}
        self.assertEqual(rails & partly, {block + "PoweredRailBlock.updateState",
                                          block + "BaseRailBlock.neighborChanged"})

    def test_the_java_asks_the_chain_by_reflection_and_turns_by_the_games_enums(self):
        """``chain`` is ``findPoweredRailSignal`` at depth 0, reached by
        reflection, since it is protected, asked of a powered rail alone;
        ``turn`` is ``BlockState.rotate`` and ``mirror`` by the game's own
        ``Rotation`` and ``Mirror``; neither is a kind that writes."""
        for text in ('case "chain":', 'case "turn":',
                     'reflect(PoweredRailBlock.class, "findPoweredRailSignal", Level.class,',
                     'BlockPos.class, BlockState.class, boolean.class, int.class)',
                     'flag(parts[1], "f", "b", token), 0)',
                     "s.rotate(Rotation.valueOf(turn))", "s.mirror(Mirror.valueOf(turn))",
                     "import net.minecraft.world.level.block.PoweredRailBlock;",
                     "import net.minecraft.world.level.block.Rotation;",
                     "import net.minecraft.world.level.block.Mirror;"):
            self.assertIn(text, probe.PROBE, text)
        writing = re.search(r"WRITING\s*=\s*Set\.of\(([^)]*)\)", probe.PROBE)
        self.assertEqual(writing.group(1), '"shape", "neighbor", "tick"')


class HandItemTests(unittest.TestCase):
    """The hand cases of the items are written down whole: each named once,
    each expectation one of its questions, each block that holds a block
    entity given its tile, each twin otherwise than its named case; and the
    chest's pairing asked condition by condition at every facing."""

    @classmethod
    def setUpClass(cls):
        cls.cases = probe.hand_item_cases()

    def test_each_case_is_named_once_and_expects_only_what_it_asks(self):
        names = [made.name for made in self.cases]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(self.cases), 76)
        self.assertEqual([made.index for made in self.cases], list(range(76)))
        for made in self.cases:
            with self.subTest(case=made.name):
                self.assertTrue(made.expect)
                self.assertLessEqual(set(made.expect), set(made.asks))
                holders = {cell for cell, state in made.cells.items()
                           if probe.block_entity_of(state.name) is not None}
                self.assertEqual(set(made.tiles), holders)
                for token in made.asks:
                    parse_ask(token)

    def test_each_twin_is_otherwise_than_its_named_case(self):
        by_name = {made.name: made for made in self.cases}
        twins = 0
        for name, made in by_name.items():
            if not name.endswith("_twin"):
                continue
            named = by_name[name[:-len("_twin")]]
            self.assertNotEqual((made.cells, made.tiles), (named.cells, named.tiles), name)
            twins += 1
        self.assertEqual(twins, 26)

    def test_the_chests_pairing_is_asked_condition_by_condition_at_every_facing(self):
        """At each facing a single chest pairs with the half beside it whose
        other half's side points back at it, of its block and its facing --
        the shape update from that side makes it the other half -- and four
        near misses, each breaking one condition alone, leave it as it is."""
        pairing = [made for made in self.cases if "single_chest" in made.name]
        self.assertEqual(len(pairing), 20)
        for facing in redstone.HORIZONTAL:
            side = redstone.CLOCKWISE[facing]
            ask = f"shape:{side}"
            these = [made for made in pairing if f"_{facing}" in made.name]
            self.assertEqual(len(these), 5, facing)
            pairs = [made for made in these if made.expect[ask] != "same"]
            self.assertEqual(len(pairs), 1, facing)
            self.assertEqual(BlockState.parse(pairs[0].expect[ask]).properties["type"],
                             "left")
            beside = pairs[0].cells[redstone.STEP[side]]
            for made in these:
                if made is pairs[0]:
                    continue
                other = made.cells[redstone.STEP[side]]
                differs = [key for key in ("name", "type", "facing")
                           if (other.name if key == "name" else other.properties[key])
                           != (beside.name if key == "name" else beside.properties[key])]
                self.assertTrue(differs, made.name)
                self.assertEqual(made.expect, {ask: "same", "neighbor": "none"}, made.name)

    def test_the_float32_product_is_asked_where_it_decides_the_reading(self):
        """The two cases whose reading the float32 rounding of the product
        decides, before it is floored: unrounded, each would read one less
        than the game does, and their twins read alike either way."""
        import math
        import struct

        def f32(value):
            return struct.unpack("<f", struct.pack("<f", value))[0]

        def unrounded(stacks, slots):
            total = 0.0
            for count, size in stacks:
                total = f32(total + f32(f32(count) / f32(min(99, size))))
            total = f32(total / slots)
            return math.floor(total * 14.0) + (1 if total > 0 else 0)

        cases = {made.name: made for made in self.cases}
        for name, slots in (("the_product_rounds_to_a_float_before_it_is_floored", 5),
                            ("a_furnace_reads_past_15_where_its_stack_overfills", 3)):
            made = cases[name]
            tile = made.tiles[(0, 0, -1)]
            stacks = [(int(entry["count"]), int(entry["components"]
                                                ["minecraft:max_stack_size"]))
                      for entry in tile["Items"]]
            self.assertEqual(redstone.container_strength(stacks, slots),
                             int(made.expect["input"]), name)
            self.assertEqual(unrounded(stacks, slots), int(made.expect["input"]) - 1, name)


# --------------------------------------------------------------------------
# The strata of the item sweeps
# --------------------------------------------------------------------------


def _laid(cells):
    return probe._laid(cells)


class ItemStratumTests(unittest.TestCase):
    """Each item sweep's stratum, read off its cells and the game's
    answers: what stands behind an analog case's comparator; a chest's
    neighbors by how they stand to it, a barrel's or a furnace's by the
    block entities over and beside it; a container case's class and the
    kind of container a hopper finds."""

    COMPARATOR = "minecraft:comparator[facing=north,mode=compare,powered=false]"

    def rear(self, cells):
        return probe._rear_kind(_laid({O: self.COMPARATOR, **cells}), "north")

    def test_a_comparators_rear_is_named_by_how_a_comparator_reads_it(self):
        right = "minecraft:chest[facing=east,type=right,waterlogged=false]"
        left = "minecraft:chest[facing=east,type=left,waterlogged=false]"
        single = "minecraft:chest[facing=north,type=single,waterlogged=false]"
        hopper = "minecraft:hopper[enabled=true,facing=down]"
        rears = {
            "container": [{probe.P1: hopper}, {probe.P1: single},
                          {probe.P1: right, probe.P2: right}],
            "double chest": [{probe.P1: right, probe.P2: left}],
            "blocked chest": [{probe.P1: single, (0, 1, -1): "minecraft:stone"},
                              {probe.P1: right, probe.P2: left,
                               (0, 1, -2): "minecraft:stone"}],
            "state": [{probe.P1: "minecraft:cake[bites=2]"}],
            "bulb": [{probe.P1: "minecraft:copper_bulb[lit=true,powered=false]"}],
            "conductor with an analog block past it": [{probe.P1: "minecraft:stone",
                                                       probe.P2: hopper}],
            "conductor without": [{probe.P1: "minecraft:stone",
                                   probe.P2: "minecraft:glass"}],
            "other": [{}, {probe.P1: "minecraft:glass"}],
        }
        for kind, scenes in rears.items():
            for cells in scenes:
                self.assertEqual(self.rear(cells), kind, cells)
        self.assertEqual(self.rear({probe.P1: single, (0, 1, -1): "minecraft:glass"}),
                         "container")

    def test_an_analog_case_is_its_rear_its_output_band_and_its_neighbor_update(self):
        made = probe.Generated("analog", 0, O, _laid({O: self.COMPARATOR,
                                                     probe.P1: "minecraft:stone"}),
                               ("cout", "neighbor"))
        for cout, neighbor, stratum in (
                ("0", "none", "rear conductor without, cout 0, neighbor none"),
                ("7+saw:ItemFrame@0,0,-2", "tick:2:NORMAL+saw:ItemFrame@0,0,-2",
                 "rear conductor without, cout 1-14, neighbor tick"),
                ("15", "none", "rear conductor without, cout 15, neighbor none"),
                ("19", "tick:2:HIGH", "rear conductor without, cout past 15, neighbor tick")):
            self.assertEqual(probe.stratum(made, (cout, neighbor)), stratum)

    def test_a_chests_neighbors_are_named_by_how_they_stand_to_it(self):
        center = loads_as("minecraft:chest[facing=north,type=single,waterlogged=false]")
        relations = {
            None: "none",
            "minecraft:stone": "none",
            "minecraft:trapped_chest[facing=north,type=right,waterlogged=false]":
                "another block's",
            "minecraft:chest[facing=west,type=single,waterlogged=false]": "single",
            "minecraft:chest[facing=north,type=right,waterlogged=false]":
                "pointing back, facing alike",
            "minecraft:chest[facing=north,type=left,waterlogged=false]":
                "pointing away, facing alike",
            "minecraft:chest[facing=south,type=left,waterlogged=false]":
                "pointing back, facing otherwise",
            "minecraft:chest[facing=south,type=right,waterlogged=false]":
                "pointing away, facing otherwise",
        }
        for neighbor, word in relations.items():
            found = probe._relation(center, "east",
                                    None if neighbor is None else loads_as(neighbor))
            self.assertEqual(found, word, neighbor)
        # Pointing back facing alike is the pairing: the game pairs them.
        view = PlanView.of({O: center, (1, 0, 0): "minecraft:chest[facing=north,type=right,"
                                                  "waterlogged=false]"})
        self.assertEqual(answer(view, "shape:east", O),
                         "minecraft:chest[facing=north,type=left,waterlogged=false]")

    def test_an_item_update_case_is_named_by_its_center_and_what_stands_by_it(self):
        def stratum(cells, said):
            made = probe.Generated("item_update", 0, O, _laid(cells),
                                   tuple(token for token, _answer in said))
            return probe.stratum(made, tuple(answer_ for _token, answer_ in said))

        shapes = [(f"shape:{side}", "same") for side in redstone.SIDES]
        self.assertEqual(
            stratum({O: "minecraft:barrel[facing=up,open=false]",
                     (0, 1, 0): "minecraft:hopper[enabled=true,facing=down]"},
                    [*shapes, ("neighbor", "none")]),
            "barrel, at rest, block entity over it yes, beside it no")
        self.assertEqual(
            stratum({O: "minecraft:chest[facing=north,type=single,waterlogged=false]",
                     (1, 0, 0): "minecraft:chest[facing=north,type=right,waterlogged=false]"},
                    [*shapes[:4], ("shape:west", "same"),
                     ("shape:east", "minecraft:chest[facing=north,type=left,"
                                    "waterlogged=false]"), ("neighbor", "none")]),
            "chest, changes, beside it pointing back, facing alike")
        self.assertEqual(
            stratum({O: "minecraft:hopper[enabled=true,facing=down]"},
                    [*shapes, ("neighbor", "set:minecraft:hopper[enabled=false,facing=down]")]),
            "hopper, changes, neighbor set, shape same")

    def test_a_containers_case_is_its_class_and_the_kind_a_hopper_finds(self):
        def stratum(cells, said):
            made = probe.Generated("containers", 0, O, _laid(cells), ("cont",))
            return probe.stratum(made, (said,))

        self.assertEqual(stratum({}, "none+saw:Entity@0,0,0"), "air, none")
        self.assertEqual(stratum({O: "minecraft:composter[level=8]"},
                                 "worldly:OutputContainer"),
                         "ComposterBlock, worldly:OutputContainer")
        self.assertEqual(stratum({O: "minecraft:trapped_chest[facing=north,type=left,"
                                     "waterlogged=false]"}, "double:0,0,1;0,0,0"),
                         "TrappedChestBlock, double")


# --------------------------------------------------------------------------
# The item settle circuits
# --------------------------------------------------------------------------


class ItemSettleTests(unittest.TestCase):
    """The item settle grammar: every circuit settles, its comparators'
    outputs carried in their tiles; no comparator tap stands beside a run
    of dust the stage after it, which would loop its output back; each
    configuration's loads read as its states say, a twin's end load alone
    flipped; and the sample is raised past its cap only as far as its
    features need, and refused past that."""

    @classmethod
    def setUpClass(cls):
        cls.circuits = {number: probe.item_settle_cases(number) for number in range(6)}

    def test_every_circuit_settles_and_reads_its_loads(self):
        kinds = {kind for number in range(64) for spine in probe.item_circuit(number).spines
                 for kind in spine.kinds}
        for number, made in self.circuits.items():
            rest = made[0]
            self.assertEqual(rest.kind, "rest")
            for case in made:
                for load, reading in case.loads.items():
                    self.assertIn(reading, redstone_cases.LOAD_READINGS)
                    self.assertEqual(reading, probe._load_reading(case.cells[load]))
                comparators = [cell for cell, state in case.cells.items()
                               if state.name == "minecraft:comparator"]
                for cell in comparators:
                    self.assertIn("OutputSignal", case.tiles[cell], f"{number} {cell}")
                if case.kind == "twin":
                    active = next(each for each in made if each.index == case.index - 1)
                    self.assertEqual([cell for cell in case.cells
                                      if case.cells[cell] != active.cells[cell]], [case.lamp])
            written = probe.written_tiles(rest)
            for cell, tile in written.items():
                if rest.cells[cell].name == "minecraft:comparator":
                    self.assertEqual(int(tile["OutputSignal"]), 0)
        self.assertLessEqual({"comparator", "comparator_tap", "hopper_floor", "dropper_end"},
                             kinds)

    def test_no_comparator_tap_stands_beside_dust_the_next_stage_lays(self):
        for number in range(64):
            circuit = probe.item_circuit(number)
            for spine in circuit.spines:
                z = spine.lever[2]
                for (x, y, cz), state in spine.cells.items():
                    if state != probe.LAMP or y != 0 or cz == z:
                        continue
                    reader = spine.cells.get((x - 1, 0, cz))
                    if reader is None or not str(reader).startswith("minecraft:comparator"):
                        continue
                    nxt = spine.cells.get((x, 0, z))
                    self.assertFalse(nxt is not None and str(probe._state(nxt)).startswith(
                        "minecraft:redstone_wire"), f"circuit {number}, the tap at {x - 1}")

    def test_the_sample_raises_its_cap_only_as_far_as_its_features_need(self):
        cases = tuple(case for made in self.circuits.values() for case in made)
        game = [answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                        made.center) for made in cases]
        with mock.patch.dict(probe.CAPS, {"item_settle": 1}):
            chosen, strata = probe.sample("item_settle", cases, game)
        circuits = sorted({cases[p].circuit for p in chosen})
        self.assertGreater(len(circuits), 1)
        self.assertLessEqual(len(circuits), probe.COVER_MOST["item_settle"])
        covered = set()
        for number in circuits:
            covered.update(probe.settle_features(self.circuits[number]))
        self.assertEqual(covered, set(strata))
        most = len(circuits) - 1
        raised = f", raised as far as {most}" if most > 1 else ""
        with mock.patch.dict(probe.CAPS, {"item_settle": 1}), \
                mock.patch.dict(probe.COVER_MOST, {"item_settle": most}), \
                self.assertRaisesRegex(SystemExit, rf"\Aitem_settle: {len(circuits)} circuits "
                                                   rf"cover its {len(strata)} strata, past "
                                                   rf"its cap of 1{raised}\Z"):
            probe.sample("item_settle", cases, game)


# --------------------------------------------------------------------------
# Gates 2 and 3 of the items
# --------------------------------------------------------------------------


class ItemGateTests(_Scratch):
    """Gate 2 holds every cell of an item settle configuration at rest in
    the game -- a comparator's lone tick that changes nothing among rest --
    and a twin's flipped load not; gate 3 holds the container formula over
    a committed analog case's tile to the game's answer, apart from the
    comparator that reads it, and a run it refuses writes nothing."""

    COMPARATOR = "minecraft:comparator[facing=north,mode=subtract,powered=true]"

    def test_a_lone_tick_that_changes_nothing_is_at_rest_and_one_that_does_is_not(self):
        cell = "0,0,0"
        asks = (*(f"shape:{side}@{cell}" for side in redstone.SIDES), f"neighbor@{cell}",
                f"tick@{cell}")
        made = probe.Generated("item_settle", 0, O, {O: loads_as(self.COMPARATOR)}, asks,
                               circuit=0, kind="rest")
        same = ("same",) * 6
        for neighbor, tick, faults in (
                ("none", "out:3", 0), ("none+saw:Cat@0,1,-2", "same", 0),
                ("tick:2:NORMAL", "same", 0), ("tick:2:NORMAL+saw:Cat@0,1,-2", "same", 0),
                ("tick:2:NORMAL", "out:3", 1), ("tick:2:HIGH+set:minecraft:stone", "same", 1),
                ("remove", "same", 1)):
            found = probe.check_cases([made], [(*same, neighbor, tick)])
            self.assertEqual(len(found), faults, (neighbor, tick, found))
        twin = made._replace(kind="twin", lamp=O)
        self.assertEqual(len(probe.check_cases([twin], [(*same, "none", "same")])), 1)
        self.assertIn("proves nothing", probe.check_cases([twin], [(*same, "none", "same")])[0])
        self.assertEqual(probe.check_cases([twin], [(*same, "tick:2:NORMAL", "out:3")]), [])

    def test_every_item_settle_configuration_the_model_settles_passes_gate_2(self):
        made = [case for number in range(2) for case in probe.item_settle_cases(number)]
        said = [answers(PlanView.of(case.cells, block_entities=case.tiles), case.asks,
                        case.center) for case in made]
        self.assertEqual(probe.check_cases(made, said), [])

    def _analog(self, game):
        cells = {(0, -1, 0): "minecraft:stone", O: self.COMPARATOR,
                 (0, 0, -1): "minecraft:hopper[enabled=true,facing=down]",
                 (0, 0, -2): "minecraft:chest[facing=north,type=single,waterlogged=false]",
                 (0, 1, -2): "minecraft:stone"}
        tiles = {(0, 0, -1): parse_snbt('{Items:[{Slot:0b,count:46,'
                                        'id:"minecraft:iron_ingot"}],id:"minecraft:hopper"}'),
                 (0, 0, -2): parse_snbt('{Items:[{Slot:0b,count:64,id:"minecraft:stone"}],'
                                        'id:"minecraft:chest"}')}
        return redstone_cases.Case("analog", 7, O, probe._laid(cells),
                                   ("analog:south@0,0,-1", "analog:south@0,0,-2"), game,
                                   tiles=tiles)

    def test_gate_3_holds_the_formula_over_the_tile_to_the_games_answer(self):
        self.assertEqual(probe.arithmetic_faults([self._analog(("3", "0"))]), [])
        faults = probe.arithmetic_faults([self._analog(("4", "0"))])
        self.assertEqual(faults, ["gate 3: analog 7, analog:south@0,0,-1: the game read 4, "
                                  "the container formula over the tile 3"])
        # A chest blocked by the stone over it is the chest's rule, not the
        # formula's: its 0 is gate 1's to hold.
        self.assertEqual(probe.arithmetic_faults([self._analog(("3", "9"))]), [])

    def test_a_run_gate_3_refuses_writes_nothing(self):
        with mock.patch.object(probe, "arithmetic_faults",
                               lambda cases: ["gate 3: analog 0, planted"]):
            code, out, _err = _run(["--version", GAME_VERSION, "--out", self.target],
                                   counts=GATE_COUNTS, caps=GATE_COUNTS)
        self.assertEqual(code, 1, out)
        self.assertIn("gate 3: analog 0, planted", out)
        self.assertIn("nothing written", out)
        self.assertFalse(os.path.exists(self.target))


# --------------------------------------------------------------------------
# What the grid cannot answer
# --------------------------------------------------------------------------


class PremiseTests(unittest.TestCase):
    """Every method the model's rules for the items port is among the
    premises, its bytecode digested at every run and a change printed: for
    what no question asks of the grid, the only hold the probe has. A
    furnace's, a smoker's and a blast furnace's block entity ticks on its
    own on a server, and the grid cannot say so: each block's
    ``getTicker`` calls ``AbstractFurnaceBlock.createFurnaceTicker``, which
    gives no ticker to a level that is no ``ServerLevel`` (javap, 26.3),
    and the grid is a ``Level`` generated at run time. So no case asks one
    of them ``ticks``, and the model's yes for them is held by these
    premises and by the game's test server, never by the grid. The methods
    are held here by name, since the committed fixture's premises are only
    what a run of this probe wrote."""

    #: Each method the model's rules for the items port, by its class under
    #: ``net.minecraft``: the comparator, the hopper, the dispenser, what a
    #: comparator reads of a container and of a block by its state, the
    #: container a hopper finds, the chest's pairing, and each block's
    #: ``getTicker`` that ``redstone.ticker`` follows, the furnaces' among them.
    PORTED = {
        "world.level.block.ComparatorBlock": (
            "getInputSignal", "calculateOutputSignal", "shouldTurnOn", "checkTickOnNeighbor",
            "refreshOutputState", "updateShape", "getOutputSignal", "getItemFrame"),
        "world.level.block.HopperBlock": (
            "neighborChanged", "checkPoweredState", "getTicker", "getAnalogOutputSignal"),
        "world.level.block.DispenserBlock": ("neighborChanged", "getAnalogOutputSignal"),
        "world.level.block.ChestBlock": (
            "getAnalogOutputSignal", "getContainer", "combine", "isChestBlockedAt",
            "isBlockedChestByBlock", "isCatSittingOnChest", "getBlockType",
            "getConnectedDirection", "updateShape", "getTicker"),
        "world.level.block.DoubleBlockCombiner": ("combineWithNeigbour",),
        "world.level.block.BarrelBlock": ("getAnalogOutputSignal",),
        "world.level.block.ShulkerBoxBlock": ("getAnalogOutputSignal",),
        "world.level.block.BrewingStandBlock": ("getAnalogOutputSignal",),
        "world.level.block.CopperBulbBlock": ("getAnalogOutputSignal",),
        "world.level.block.ComposterBlock": ("getContainer",),
        "world.level.block.AbstractFurnaceBlock": (
            "getAnalogOutputSignal", "createFurnaceTicker"),
        "world.level.block.FurnaceBlock": ("getTicker",),
        "world.level.block.SmokerBlock": ("getTicker",),
        "world.level.block.BlastFurnaceBlock": ("getTicker",),
        "world.inventory.AbstractContainerMenu": (
            "getRedstoneSignalFromBlockEntity", "getRedstoneSignalFromContainer"),
        "util.Mth": ("lerpDiscrete",),
        "world.ContainerHelper": ("loadAllItems",),
        "world.level.block.entity.HopperBlockEntity": (
            "getContainerAt", "getBlockContainer", "getEntityContainer", "tryMoveItems"),
    }
    #: The blocks of the furnace family, by their own classes.
    FURNACES = ("FurnaceBlock", "SmokerBlock", "BlastFurnaceBlock")

    def test_every_method_the_item_rules_port_is_among_the_premises(self):
        named = {f"{owner}.{method}" for owner, methods in probe.PREMISES
                 for method in methods}
        missing = sorted(f"net.minecraft.{owner}.{method}"
                         for owner, methods in self.PORTED.items() for method in methods
                         if f"net.minecraft.{owner}.{method}" not in named)
        self.assertEqual(missing, [])

    def test_no_furnace_is_asked_whether_it_ticks(self):
        """Over the hand cases of the items and the first forty cases of
        the item update sweep, which center a case on each of the three: no
        ``ticks`` is asked of a furnace, a smoker or a blast furnace, and
        every other center of the item update sweep is asked it."""
        def furnace(state) -> bool:
            chain = classes_of(state.name)
            return bool(chain) and chain[0] in self.FURNACES

        centered = set()
        for made in (*probe.hand_item_cases(), *_first_cases("item_update", 40)):
            for token in made.asks:
                ask = parse_ask(token)
                if ask.kind == "ticks":
                    state = made.cells.get(made.center if ask.cell is None else ask.cell)
                    self.assertFalse(state is not None and furnace(state),
                                     f"{made.sweep} {made.index} asks {token}")
            if made.sweep == "item_update":
                center = made.cells[made.center]
                if furnace(center):
                    centered.add(classes_of(center.name)[0])
                else:
                    self.assertIn("ticks", made.asks, f"item_update {made.index}")
        self.assertEqual(centered, set(self.FURNACES))


# --------------------------------------------------------------------------
# Citations
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# The Java half, a file of its own, and the level it asks in
# --------------------------------------------------------------------------


class JavaFileTests(_Scratch):
    """The Java half is ``tools/gametest/RedstoneProbe.java``: the probe
    reads its text whole at import and runs the file itself, its work
    directory the exchange's and no copy of the source written there. And
    it is grown, read off its text, which no test here can run: the
    piston's three questions -- ``push``, ``resolve`` with both of its lists
    whether or not it resolved, ``quasi`` -- a block event recorded as a
    write, the world border and the level's floor and height answered from
    ``level.txt``, every cell a token names written in the case's own
    coordinates, and one loop, ``askAll``, that the grid asks through."""

    def test_the_java_is_the_files_text(self):
        self.assertEqual(os.path.relpath(probe.PROBE_JAVA, _ROOT),
                         os.path.join("tools", "gametest", "RedstoneProbe.java"))
        with open(probe.PROBE_JAVA, "rb") as handle:
            data = handle.read()
        self.assertEqual(probe.PROBE.encode("utf-8"), data)
        self.assertNotIn(b"\r", data)
        self.assertTrue(probe.PROBE.startswith("import java.io.BufferedWriter;\n"))
        self.assertIn("public class RedstoneProbe {", probe.PROBE)
        with open(os.path.join(_TOOLS, "probe_redstone.py"), encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("public class RedstoneProbe", source)
        # It names no other source file's class, so the launcher compiles it
        # alone.
        self.assertIsNone(re.search(r"\b(?:Bench|LevelStage)\.(?!java)", probe.PROBE))

    def test_ask_game_runs_the_file_and_writes_no_copy(self):
        seen = {}

        def run(command, cwd, **_kwargs):
            seen["command"], seen["cwd"] = command, cwd
            seen["files"] = sorted(os.listdir(cwd))
            for name, body in (("answers.tsv", "virtual\t0\t1\n"),
                               ("premises.tsv", "a.b()V\tabc\n"),
                               ("overridden.txt", "getBlockState\n")):
                with open(os.path.join(cwd, name), "w", encoding="utf-8") as handle:
                    handle.write(body)
            return subprocess.CompletedProcess(command, 0, "", "")

        made = probe.Generated("virtual", 0, O, {O: BlockState.parse("minecraft:stone")},
                               ("push:east:0:east",))
        with mock.patch.object(probe.subprocess, "run", run):
            asked = probe.ask_game([made], ["a.jar"], self.dir, world=_World(-64, 319),
                                   virtual=("virtual",))
        self.assertEqual(asked, probe.Asked([("1",)], {"a.b()V": "abc"}, 1))
        self.assertEqual(seen["cwd"], self.dir)
        self.assertEqual(seen["command"][-2:], [probe.PROBE_JAVA, self.dir])
        self.assertEqual(seen["command"][0], probe.JRE)
        self.assertEqual(seen["files"], ["cases.tsv", "level.txt", "premises.txt",
                                         "states.txt", "tiles.tsv", "virtual.txt"])

    def test_the_piston_is_asked_its_three_questions(self):
        for java in ('case "push":', 'case "resolve": {', 'case "quasi": {',
                     "PistonBaseBlock.isPushable(s, L, c, direction(parts[1]),\n"
                     '                    flag(parts[2], "1", "0", token), direction(parts[3]))',
                     "new PistonStructureResolver(\n"
                     '                    L, c, direction(parts[1]), flag(parts[2], "e", "r", token))',
                     "boolean moves = resolver.resolve();",
                     'quasi = reflect(PistonBaseBlock.class, "getNeighborSignal",\n'
                     "                        SignalGetter.class, BlockPos.class, Direction.class);",
                     "quasi.invoke(s.getBlock(), L, c, direction(parts[1]))"):
            self.assertIn(java, probe.PROBE)

    def test_a_resolve_answer_gives_both_lists_whether_or_not_it_resolved(self):
        """The answer is ``1|pushed|destroyed`` or ``0|pushed|destroyed``:
        one return, after the resolve, with no branch on what it found."""
        body = probe.PROBE.split('case "resolve": {', 1)[1].split('case "quasi"', 1)[0]
        self.assertEqual(body.count("return "), 1)
        self.assertIn('return yes(moves) + "|" + cells(resolver.getToPush()) + "|"\n'
                      "                    + cells(resolver.getToDestroy());", body)
        self.assertNotIn("if (", body)
        self.assertNotIn("?", body)

    def test_the_grid_answers_its_border_and_records_a_block_event(self):
        for java in ('"getWorldBorder", "scheduleTick"', '"blockEvent", "updateNeighborsAt"',
                     "if (args.length == 0) return border;",
                     "if (args.length == 0) return Integer.valueOf(minY);",
                     "if (args.length == 0) return Integer.valueOf(height);",
                     'writes.add("event" + where(pos) + ":" + type + ":"\n'
                     "                               + Direction.from3DDataValue(data).getName());",
                     "&& args[1] instanceof PistonBaseBlock && args[2] instanceof Integer type\n"
                     "                        && args[3] instanceof Integer data && data >= 0 "
                     "&& data < 6) {",
                     "border = new WorldBorder();", "border.setCenter(centerX, centerZ);",
                     "border.setSize(size);", "minY = -64;", "height = 384;",
                     'Path file = dir.resolve("level.txt");',
                     'Path file = dir.resolve("virtual.txt");'):
            self.assertIn(java, probe.PROBE)

    def test_a_cell_a_token_names_is_the_cases_own(self):
        for java in ("static String rel(BlockPos pos) {",
                     'return pos.equals(asked) ? "" : "@" + rel(pos);',
                     "return rel(entity.getBlockPos());", "out.append(rel(pos));",
                     "return parse(text).offset(origin);",
                     "BlockPos center = asked.center().offset(origin);",
                     "static BlockPos origin = BlockPos.ZERO;"):
            self.assertIn(java, probe.PROBE)
        # No cell is written from its own coordinates but by rel.
        self.assertEqual(re.findall(r"getX\(\) \+ \",\"", probe.PROBE), [])

    def test_the_grid_asks_through_one_loop(self):
        for java in ("static void askAll(Path dir, Hooks hooks) throws Throwable {",
                     "interface Hooks {", "void place(Case asked);",
                     "Map<BlockPos, BlockEntity> tiles(Case asked, Level level);",
                     "void clear(Case asked);", "hooks.place(asked);", "hooks.clear(asked);",
                     "static final Hooks GRID = new Hooks() {", "askAll(dir, GRID);"):
            self.assertIn(java, probe.PROBE)
        self.assertEqual(probe.PROBE.count("askAll("), 2)


class _World(NamedTuple):
    """A level as a run states it: what ``write_exchange`` reads of one."""

    floor: int
    top: int
    border: tuple = (0.0, 0.0, 59999968.0)


class ExchangeTests(_Scratch):
    """The exchange a run states its level in: ``level.txt``, one line of
    the floor, the height and the border, and ``virtual.txt``, a sweep a
    line; with no world and no virtual sweep neither is written, so the
    getter stage's exchange is the four files it always was."""

    def _files(self):
        return sorted(os.listdir(self.dir))

    def _read(self, name):
        with open(os.path.join(self.dir, name), "rb") as handle:
            return handle.read().decode("utf-8")

    def test_no_world_writes_neither(self):
        probe.write_exchange(self.dir, probe.hand_cases())
        self.assertEqual(self._files(), ["cases.tsv", "premises.txt", "states.txt",
                                         "tiles.tsv"])
        self.assertEqual(self._read("premises.txt"),
                         "".join(f"{owner} {name}\n" for owner, names in probe.PREMISES
                                 for name in names))

    def test_a_world_or_a_virtual_sweep_an_earlier_exchange_left_is_removed(self):
        stone = {O: BlockState.parse("minecraft:stone")}
        pushes = [probe.Generated("rows", 0, O, stone, ("push:east:0:east",))]
        probe.write_exchange(self.dir, pushes, world=_World(0, 255, (0.5, 0.5, 5.0)),
                             virtual=("rows",))
        self.assertIn("level.txt", self._files())
        probe.write_exchange(self.dir, pushes, virtual=("rows",))
        self.assertNotIn("level.txt", self._files())
        self.assertEqual(self._read("virtual.txt"), "rows\n")
        probe.write_exchange(self.dir, probe.hand_cases())
        self.assertEqual(self._files(), ["cases.tsv", "premises.txt", "states.txt",
                                         "tiles.tsv"])

    def test_virtual_sweeps_are_names(self):
        for virtual in ("rows", b"rows", ("rows", ""), ("rows", 3), ("ro\nws",),
                        ("ro\tws",)):
            with self.subTest(virtual=virtual):
                with self.assertRaises(SystemExit) as caught:
                    probe.write_exchange(self.dir, probe.hand_cases()[:1], virtual=virtual)
                self.assertIn("virtual sweeps", str(caught.exception))
                self.assertEqual(self._files(), [])

    def test_each_world_is_its_floor_its_height_and_its_border(self):
        for world, line in ((_World(-64, 319), "-64 384 0.0 0.0 59999968.0"),
                            (_World(0, 255), "0 256 0.0 0.0 59999968.0"),
                            (_World(-64, 319, (0.5, 0.5, 5.0)), "-64 384 0.5 0.5 5.0"),
                            (_World(16, 16, (-3, 7, 1)), "16 1 -3.0 7.0 1.0")):
            with self.subTest(world=world):
                self.assertEqual(probe.level_line(world), line)
                probe.write_exchange(self.dir, probe.hand_cases()[:1], world=world)
                self.assertEqual(self._read("level.txt"), line + "\n")
                self.assertEqual(self._read("virtual.txt"), "")
                fields = line.split(" ")
                self.assertEqual(len(fields), 5)
                int(fields[0]), int(fields[1])
                for figure in fields[2:]:
                    self.assertEqual(repr(float(figure)), figure)

    def test_the_virtual_sweeps_are_a_sweep_a_line_and_ask_push_alone(self):
        stone = {O: BlockState.parse("minecraft:stone")}
        pushes = [probe.Generated("pushable", 0, O, stone,
                                  ("push:east:0:east", "push:up:1:down")),
                  probe.Generated("rows", 3, O, stone, ("push:west:0:west",))]
        probe.write_exchange(self.dir, pushes, virtual=("pushable", "rows"))
        self.assertEqual(self._read("virtual.txt"), "pushable\nrows\n")
        self.assertNotIn("level.txt", self._files())
        asking = probe.Generated("rows", 4, O, stone, ("push:west:0:west", "resolve:east:e"))
        with self.assertRaises(SystemExit) as caught:
            probe.write_exchange(self.dir, [*pushes, asking], virtual=("rows",))
        self.assertEqual(str(caught.exception),
                         "rows 4: a virtual case asks resolve:east:e: only push is asked "
                         "of a state nothing placed")
        # A case of a sweep that is not virtual asks what it asks.
        probe.write_exchange(self.dir, [asking], virtual=("pushable",))

    def test_the_premises_given_are_the_ones_written(self):
        premises = (("net.minecraft.world.level.block.piston.PistonBaseBlock",
                     ("isPushable", "getNeighborSignal")),)
        probe.write_exchange(self.dir, probe.hand_cases()[:1], premises=premises)
        self.assertEqual(self._read("premises.txt"),
                         "net.minecraft.world.level.block.piston.PistonBaseBlock isPushable\n"
                         "net.minecraft.world.level.block.piston.PistonBaseBlock "
                         "getNeighborSignal\n")

    def test_a_world_that_is_none_refuses(self):
        for world in (_World(5, 4), _World(0.0, 255), _World(0, 255, (0.0, 0.0, 0.0)),
                      _World(0, 255, (0.0, 0.0)), _World(0, 255, (float("nan"), 0.0, 1.0)),
                      _World(0, 255, (0.0, float("inf"), 1.0)),
                      _World(0, 255, (True, 0.0, 1.0)), _World(0, 255, ("0", 0.0, 1.0)),
                      _World(0, 255, (0, 0, 10 ** 400)), _World(0, 255, (-10 ** 400, 0, 1))):
            with self.subTest(world=world):
                with self.assertRaises(SystemExit) as caught:
                    probe.write_exchange(self.dir, probe.hand_cases()[:1], world=world)
                self.assertIn("the border's center x, center z and size, three numbers",
                              str(caught.exception))
                self.assertNotIn("level.txt", self._files())


class CitationTests(unittest.TestCase):
    """The probe, its reader and the tests of both cite nothing outside the
    repository -- no phase's design notes, their sections or paths, no
    scratch path -- in a comment, a docstring, a string or a fixture note:
    a rule is cited where the repository states it (the probe's docstring,
    ``redstone_cases.KINDS``, ``tools/README.md``, ``CLAUDE.md``) or to the
    jar (javap). The fixture's ``stages`` take their words from the probe,
    so they follow it."""

    FILES = ("tools/probe_redstone.py", "tools/gametest/RedstoneProbe.java",
             "fixtures/redstone_cases.py", "tests/test_redstone.py",
             "tests/test_probe_redstone.py")

    #: What a citation of a document outside the repository looks like:
    #: a phase's notes by their name (``<phase><part> spec``) or by a part
    #: and a section of them alone (a digit, a letter a to e and a dotted
    #: section number), a path into them or to a scratch directory, a notes
    #: file by name, and the words that point at one -- among them a section
    #: cited after the word for a document of terms, by number or by
    #: possession ("(<word> 5.4)", "<word>'s 3.5"), with no article before it.
    BARRED = tuple(re.compile(pattern) for pattern in (
        r"\b[0-9][a-e] spec\b", r"\b[0-9][a-e] [0-9]+\.[0-9]", r"\bspecs?/",
        r"machines-note[s]",
        r"\b(?:CONTRACT|PLAN|REPORT)\.md\b", r"/tm[p]/", r"\bthe\s+spec\b",
        r"(?i:\b(?:the|this)\s+contract\b)", r"(?i:\bdesign\s+documents?\b)",
        r"(?i:\bcontract(?:'s)?\s+[0-9])", r"(?i:\bcontract's\b)"))
    #: The same patterns as one, so that each line is searched once: a line
    #: matches it exactly where it matches one of them.
    ANY = re.compile("|".join(f"(?:{pattern.pattern})" for pattern in BARRED))
    #: A word whatever each pattern matches holds, lowered: a line that holds
    #: none of them, lowered, matches no pattern, so it is not searched.
    #: A part and a section alone hold no fixed word, so each part's name
    #: and the space after it is one: ``0a `` to ``9e ``.
    WORDS = ("spec", "machines-note", ".md", "/tm" + "p/", "contract", "document",
             *(f"{digit}{letter} " for digit in "0123456789" for letter in "abcde"))

    def test_no_file_cites_a_document_outside_the_repository(self):
        for path in self.FILES:
            with open(os.path.join(_ROOT, path), encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            for number, line in enumerate(lines, 1):
                lowered = line.lower()
                if any(word in lowered for word in self.WORDS) and self.ANY.search(line):
                    self.fail(f"{path}:{number} cites a document outside the "
                              f"repository: {line.strip()}")

    def test_the_scan_finds_what_it_is_for(self):
        """Each kind of citation is found; the samples are put together
        here, since written out whole they would be citations in this
        file."""
        spec, notes, word = " spec", "s/", "con" + "tract"
        for cited in (f"the 1d{spec}, 6.2", f"see phase1/spec{notes}1d.md",
                      "CONTRACT" + ".md 1.4", f"as the{spec} says",
                      "/" + "tmp/claude-501/phase2/c5", "this " + "contract",
                      "The " + "Contract", "the design " + "Documents",
                      "heaton-voxel-machines-note" + "s/phase2", "REPORT" + ".md",
                      '"""3' + 'b 3.3, 5.1 to 5.4', "(3" + "a 3.6)", "9" + "e 12.40",
                      f"Setup only ({word} 5.4)", f"as {word}'s 3.5 says",
                      f"the rule is {word}'s", f"{word.upper()} 1.13"):
            self.assertTrue(any(pattern.search(cited) for pattern in self.BARRED), cited)
            self.assertTrue(self.ANY.search(cited), cited)
            for pattern in self.BARRED:
                for found in pattern.finditer(cited):
                    self.assertTrue(any(word in found.group().lower() for word in self.WORDS),
                                    (pattern.pattern, found.group()))
        for plain in ("a contract of the game's", "the spectator", "design notes",
                      "phase 1d", "phase 3b, 3.3 blocks", "0x3b 3.5", "a 2f 3.5",
                      "3b 35", "1.13.6", f"1 to {word} and 2 to {word} where",
                      f"{word}ing", f"{word}s 3"):
            self.assertFalse(self.ANY.search(plain), plain)
        self.assertFalse(any(pattern.search(probe.GETTER_WHY) for pattern in self.BARRED))
        self.assertFalse(self.ANY.search(probe.GETTER_WHY))


#: ``PoweredRailBlock.findPoweredRailSignal``'s step for each straight shape
#: (javap, 26.4, 51-229), written out here apart from the model's table, so
#: that what the sweep must draw is not read off what it tests:
#: ``(forward, back)``, each ``(dx, dy, dz, flat)`` -- the cell the walk
#: looks at, and whether it looks at the cell under that one too -- and the
#: line the next rail is tested against.
_RAIL_LOOKS = MappingProxyType({
    "north_south": (((0, 0, 1, True), (0, 0, -1, True)), "north_south"),
    "east_west": (((-1, 0, 0, True), (1, 0, 0, True)), "east_west"),
    "ascending_east": (((-1, 0, 0, True), (1, 1, 0, False)), "east_west"),
    "ascending_west": (((-1, 1, 0, False), (1, 0, 0, True)), "east_west"),
    "ascending_north": (((0, 0, 1, True), (0, 1, -1, False)), "north_south"),
    "ascending_south": (((0, 1, 1, False), (0, 0, -1, True)), "north_south"),
})

#: The shapes lying across each line (``isSameRailWithPower``, javap, 26.4,
#: 31-98): flat, and climbing either way across it.
_RAIL_ACROSS = MappingProxyType({
    "north_south": ("east_west", "ascending_east", "ascending_west"),
    "east_west": ("north_south", "ascending_north", "ascending_south"),
})

_SLOPES = ("ascending_east", "ascending_west", "ascending_north", "ascending_south")


@unittest.skipUnless("rail_update" in probe.SWEEP_IDS,
                     "rail_update is not drawn yet: these hold what it must draw "
                     "once it is")
class RailUpdateDrawTests(unittest.TestCase):
    """What ``rail_update`` must draw for the game to hold the rail chain's
    step and shape test, skipped until the sweep is drawn and red from then
    on if it does not draw them.

    A rail of the center's own block lying across the center's line, at a
    cell the center's chain looks at, is refused by its shape alone only
    where it is stored powered and has a neighbor signal of its own:
    unpowered, its stored ``powered`` refuses it first, and powered with no
    signal and nothing in line, the walk past it finds nothing either way.
    So the sweep draws that pose for each line, the across rail flat and
    climbing either way across it -- six poses, where nothing else asks the
    game the across test. And each of the four slopes stands at the center
    carried by its chain each way, so that each slope's step is asked of the
    game both ways, the way up included, where the walk looks a level up
    and not under the cell.

    The plain rail's rule is no part of this sweep, whose center is a
    powered or an activator rail: the model judges a plain rail at rest
    where it has a signal source beside it and three potential connections,
    and calls that unjudged, while the game re-shapes it only where the
    block whose change updates it is a signal source
    (``RailBlock.updateState``, javap, 26.4). No sweep holds that rule."""

    @classmethod
    def setUpClass(cls):
        cls.made = _first_cases("rail_update", probe.COUNTS["rail_update"])

    @staticmethod
    def _looks(center, cell):
        """Every cell the chain of the straight rail ``center`` at ``cell``
        looks at, at depth 0, with the line it tests a rail there against:
        ``(forward, look, line)``."""
        steps, line = _RAIL_LOOKS[center.properties["shape"]]
        for forward, (dx, dy, dz, flat) in zip((True, False), steps):
            at = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
            yield forward, at, line
            if flat:
                yield forward, (at[0], at[1] - 1, at[2]), line

    def _centers(self):
        """``(case, its center's state, a view of it)`` for each case whose
        center holds a powered or an activator rail of a straight shape."""
        for made in self.made:
            center = made.cells.get(made.center)
            if center is None or center.name not in ("minecraft:powered_rail",
                                                     "minecraft:activator_rail"):
                continue
            if center.properties.get("shape") not in _RAIL_LOOKS:
                continue
            yield made, center, PlanView.of(made.cells, block_entities=made.tiles)

    def test_an_across_rail_with_its_own_neighbor_signal_is_drawn_flat_and_on_both_slopes(self):
        wanted = {(line, shape) for line, shapes in _RAIL_ACROSS.items() for shape in shapes}
        found: dict = {}
        for made, center, view in self._centers():
            for _forward, at, line in self._looks(center, made.center):
                other = made.cells.get(at)
                if (other is None or other.name != center.name
                        or other.properties.get("powered") != "true"
                        or other.properties.get("shape") not in _RAIL_ACROSS[line]):
                    continue
                if redstone.powered(view, at) is True:
                    found.setdefault((line, other.properties["shape"]), made.index)
        self.assertEqual(sorted(wanted - set(found)), [],
                         "rail_update draws no rail of the center's own block, powered and "
                         "with a neighbor signal of its own, lying across the center's line "
                         "where its chain looks, for these (line, shape) poses")

    def test_every_slope_is_carried_by_its_chain_each_way(self):
        wanted = {(slope, forward) for slope in _SLOPES for forward in (True, False)}
        found: dict = {}
        for made, center, view in self._centers():
            shape = center.properties["shape"]
            if shape not in _SLOPES:
                continue
            for forward in (True, False):
                if redstone.rail_chain(view, made.center, forward) is True:
                    found.setdefault((shape, forward), made.index)
        self.assertEqual(sorted(wanted - set(found)), [],
                         "rail_update stands no slope at its center carried by its chain "
                         "these (shape, forward) ways")

    def test_every_slope_stands_at_the_center_of_both_blocks(self):
        found = {(center.name, center.properties["shape"])
                 for _made, center, _view in self._centers()}
        wanted = {(name, slope) for name in ("minecraft:powered_rail",
                                             "minecraft:activator_rail")
                  for slope in _SLOPES}
        self.assertEqual(sorted(wanted - found), [])


if __name__ == "__main__":
    unittest.main()
