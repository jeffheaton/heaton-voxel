"""Tests for the pure-Python half of tools/probe_contents.py.

The probe's Java half needs the launcher's JDK and the installed jars, so
it runs on Jeff's machine after a game update and nowhere else. Everything
around it is plain Python, and that is where a refusal could quietly turn
into a run or a write: the command line (fewer than two games, two at one
DataVersion, or a game not installed is exit 2, before any game is
started), the requests (an entry missing a field, holding another, typed
otherwise or named twice is refused), the runs (each game in a temporary
directory of its own, oldest first, the newest handed every older game's
saves for its fixer, a refusal of the game side or a failed run raised in
its own words), the answers read back (an answer missing, out of order,
under another name or holding other fields is refused), and the run's end
(a fault writes nothing; ``--check`` writes nothing and exits 1 naming
each file whose composition differs).

Past the runs, the corpus and the gates: the request every game is asked
is the corpus's (``RequestTests``); the entities are asked through the
harness as one sweep, read back whole or refused (``EntitySweepTests``);
each of gates C1 to C12 names its fault on an answer changed for it, alone
and through ``judge``, and one fault of any gate gives no file to write
(``GateTests``); the fixture and the module are a function of the answers
alone, answer what they hold and say no barred word (``ComposeTests``);
the fixture reads back, and what it could only half read is refused
(``FixtureReadTests``); for the same games every committed section comes
out as it stands, but the driver's digest and the cases ``--replace``
names, a ``--replace`` naming no committed case of these games is refused,
and so is a committed fixture not shaped as one, and a committed fixture
or ``contents_facts.py`` that is not UTF-8, by name (``StabilityTests``); and
``main`` run through writes nothing on ``--check`` or a refusal, the
fixture before the module otherwise, the driver's digest alone after a
change to ``Bench.java``, and keeps the committed entity answers under
``--skip-entities`` (``MainTests``).

The answers here are written in the tests, in the shape the Java half
writes them. Those the gates judge come from a game written in the test,
which answers every request as the corpus predicts, so that every gate
holds on it: test input, never the game's answer, which is the vendored
fixture's alone. A fault's words are the probe's own, held here as its
words. The Java's own text is read, never run, and pinned: to the fields
the reader expects, to the round trip every answer is judged by, to the
game's chunk path for the fixer and to the calls a container's route is
asked by, which no answer shows.
Nothing here starts a JVM: ``game_classpath``, the Java run and the test
server are patched wherever a call reaches them, and fail the test where
none should.
"""

from __future__ import annotations

import contextlib
import functools
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from fixtures import contents_cases
from heaton_voxel.craft import block_facts, contents, redstone
from heaton_voxel.craft import item_registry as _item_registry_read
from heaton_voxel.nbt import (
    TAG_FLOAT,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagFloat,
    TagInt,
    TagList,
    TagString,
)
from heaton_voxel.snbt import parse_snbt, to_snbt

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load_probe():
    # The probe imports its siblings generate_block_defaults and
    # probe_block_shapes by bare name, as it does when run as a script;
    # tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_contents")
    finally:
        sys.path.remove(_TOOLS)


probe = _load_probe()
#: The probe's own writer, before any test patches it.
_REAL_WRITE_ALL = probe.write_all

#: The games installed here, by version, with the DataVersion each
#: ``version.json`` gives; ``26.3-copy`` is a second install of one game.
_INSTALLED = {"26.1": 4786, "26.2": 4903, "26.3": 5023, "26.3-copy": 5023}


class _RegistryAsRead:
    """The item registry as a run whose newest game is DataVersion
    ``newest`` would have written it, read off the committed one: its own
    answers at each game it read up to ``newest``, the ids ``newest`` has,
    and what each older game lacks of those. The game written in the test
    below is two games, 26.2 and 26.3, and its gates are held to the
    registry those two games would give, never to the committed one, which
    moves to the newer game each update reads: so a game update changes
    nothing here, so long as ``generate_item_registry.py`` still reads the
    two (its ``--also``). It answers what the probe and this file ask of a
    registry, and nothing else."""

    def __init__(self, newest: int):
        read = _item_registry_read
        if newest not in read.VERSIONS:
            raise AssertionError(f"the item registry was not read at DataVersion "
                                 f"{newest}: rerun python tools/generate_item_registry.py "
                                 f"with that game's --also")
        dropped = {kind: sorted(name for name, last in read._LAST_HELD[kind].items()
                                if last >= newest) for kind in read.KINDS}
        if any(dropped.values()):
            raise AssertionError(f"ids DataVersion {newest} had and the committed "
                                 f"registry's game does not, whose stacks it cannot "
                                 f"give: {dropped}")
        self.DATA_VERSION = newest
        self.GAME_VERSION = read.game_of(newest)
        self.VERSIONS = tuple(version for version in read.VERSIONS if version <= newest)
        self.KINDS = read.KINDS
        self._newer = {kind: read.lacks(newest, kind) for kind in read.KINDS}
        self.ITEM_IDS = read.ITEM_IDS - self._newer["item"]

    def lacks(self, data_version: int, kind: str):
        if data_version == self.DATA_VERSION:
            return frozenset()
        if data_version not in self.VERSIONS:
            return None
        return _item_registry_read.lacks(data_version, kind) - self._newer[kind]

    def max_stack_size(self, item: str, data_version: int | None = None):
        version = self.DATA_VERSION if data_version is None else data_version
        if version not in self.VERSIONS or item in self._newer["item"]:
            return None
        return _item_registry_read.max_stack_size(item, version)


#: The registry the game written here is held to: as read at its newest
#: game, 26.3. ``setUpModule`` hands it to the probe for this module's run,
#: and ``tearDownModule`` takes it back.
item_registry = _RegistryAsRead(_INSTALLED["26.3"])
_HANDED = mock.patch.object(probe, "item_registry", item_registry)


def setUpModule():
    _HANDED.start()


def tearDownModule():
    _HANDED.stop()


def _installed(version):
    """What ``game_classpath`` answers for a game of :data:`_INSTALLED`: its
    jar and a library, and its jar's id and DataVersion. Any other version
    is refused as ``game_classpath`` refuses one."""
    if version not in _INSTALLED:
        raise SystemExit("not installed: "
                         + os.path.join("versions", version, f"{version}.jar"))
    return ([os.path.join("versions", version, f"{version}.jar"),
             os.path.join("libraries", "gson-2.14.0.jar")],
            {"id": version, "world_version": _INSTALLED[version]})


def _game(version):
    classpath, info = _installed(version)
    return probe.Game(version, info["id"], info["world_version"], tuple(classpath))


def _no_game(*_args, **_kwargs):
    raise AssertionError("a game was started")


def _no_writing(*_args, **_kwargs):
    raise AssertionError("a file was written")


_HOPPER = "minecraft:hopper"
#: The items a kind's slots are asked of, in the requests written here.
_ITEMS = ["minecraft:iron_ingot", "minecraft:shulker_box"]
_EMPTY_HOPPER = ('{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper",'
                 'x:0,y:0,z:0}')
_ONE_STACK = '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}],id:"minecraft:hopper"}'
_ONE_STACK_SAVED = ('{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}],'
                    'TransferCooldown:-1,components:{},id:"minecraft:hopper",x:0,y:0,z:0}')


def _request(**sections):
    """A small request of every section, each section replaceable."""
    every = {
        "kinds": [{"kind": _HOPPER, "blocks": [_HOPPER], "items": _ITEMS},
                  {"kind": "minecraft:chest",
                   "blocks": ["minecraft:chest", "minecraft:copper_chest"],
                   "items": _ITEMS}],
        "cases": [{"name": "empty.hopper", "kind": _HOPPER, "block": _HOPPER,
                   "given": '{id:"minecraft:hopper"}'},
                  {"name": "hopper.one_stack", "kind": _HOPPER, "block": _HOPPER,
                   "given": _ONE_STACK}],
        "stacks": [{"name": "stack.ingot", "given": '{count:5,id:"minecraft:iron_ingot"}'}],
        "signals": [{"name": "minecraft:hopper minecraft:iron_ingot 23", "kind": _HOPPER,
                     "block": _HOPPER, "item": "minecraft:iron_ingot", "total": 23}],
        "witnesses": [{"name": "w.unknown_key", "block": _HOPPER,
                       "given": '{Bogus:1b,id:"minecraft:hopper"}'}],
    }
    every.update(sections)
    return probe.make_request(**every)


def _trip(name, once, signal=0):
    """A round trip as the Java answers one: saved, and saved again alike."""
    return {"name": name, "type": _HOPPER, "once": once, "twice": once,
            "problems": [], "problems_twice": [], "signal": signal, "error": None}


def _answer(request, version="26.3"):
    """What a game's run writes for ``request``, written out here field by
    field in the shape the Java half writes it."""
    saves = {"empty.hopper": _EMPTY_HOPPER, "hopper.one_stack": _ONE_STACK_SAVED}
    return {
        "game": version, "data_version": _INSTALLED[version],
        "bootstrap": {"pack": "fullResources", "tag_registries": 7, "tags": 608,
                      "lookup": "createWorldLookup", "component_sets": 146},
        "kinds": [{"kind": entry["kind"], "registered": True,
                   "blocks": [{"block": block, "present": True, "is_valid": True,
                               "once": _EMPTY_HOPPER, "twice": _EMPTY_HOPPER,
                               "problems": [], "problems_twice": [],
                               "fresh": _EMPTY_HOPPER, "fresh_type": entry["kind"],
                               "slots": 5, "worldly": False, "takes": True,
                               "gives": True, "unanswered": [], "error": None}
                              for block in entry["blocks"]]}
                  for entry in request["kinds"]],
        "cases": [_trip(case["name"], saves.get(case["name"], _EMPTY_HOPPER),
                        signal=2 if case["name"] == "hopper.one_stack" else 0)
                  for case in request["cases"]],
        "stacks": [{"name": stack["name"], "once": stack["given"], "max": 64,
                    "error": None} for stack in request["stacks"]],
        "plain_stacks": {"asked": 2, "held": 2, "faults": [],
                         "maxima": {"minecraft:iron_ingot": 64, "minecraft:stick": 64}},
        "signals": [{"name": row["name"], "laid": [[0, row["total"]]], "full": 64,
                     "signal": 2, "error": None} for row in request["signals"]],
        "witnesses": [_trip(witness["name"], _EMPTY_HOPPER)
                      for witness in request["witnesses"]],
        "fix": [{"from": group["from"], "to": _INSTALLED[version],
                 "context": '{dimension:"minecraft:overworld",generator:"minecraft:noise"}',
                 "cases": [{"fixed": case["stored"], **_trip(case["name"], case["stored"])}
                           for case in group["cases"]],
                 "error": None} for group in request["fix"]],
    }


class _Long(unittest.TestCase):
    """Long sequences and texts held equal, a failure naming where they
    first differ rather than spelling out a diff nobody reads."""

    def assertSequencesEqual(self, actual, expected, msg=""):
        actual, expected = list(actual), list(expected)
        if actual == expected:
            return
        prefix = f"{msg}: " if msg else ""
        for index, (one, other) in enumerate(zip(actual, expected)):
            if one != other:
                self.fail(f"{prefix}first difference at index {index}: {one!r} != {other!r}")
        self.fail(f"{prefix}length {len(actual)} != {len(expected)}")

    def assertSameText(self, actual, expected, msg=""):
        if actual != expected:
            self.assertSequencesEqual(str(actual).split("\n"), str(expected).split("\n"),
                                      msg or "the texts differ, line by line")


class _Scratch(_Long):
    """A temporary directory per test, removed after it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="probe-contents-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as handle:
            handle.write(text.encode("utf-8"))
        return path

    def read(self, path):
        with open(path, "rb") as handle:
            return handle.read().decode("utf-8")


# --------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------


class MainTests(_Scratch):
    """The command line refused before any game is started or any file
    written: exit 2, naming the cause. And ``main`` run through, the games
    and the test server the ones written here, the fixture and the module
    in a directory of the test's own: ``--check`` writes nothing and names
    each file that differs, a refusal writes nothing -- a committed fixture
    that is not UTF-8 among them, named as such -- a write writes the
    fixture first and ``contents_facts.py`` last, a rerun after the driver
    changed writes its digest alone, and ``--skip-entities`` launches no
    server and keeps the committed entity answers."""

    def _main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", _no_game), \
                mock.patch.object(probe, "ask_game", _no_game), \
                mock.patch.object(probe, "ask_entities", _no_game), \
                mock.patch.object(probe, "write_all", _no_writing), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_one_game_is_refused_since_the_fixer_needs_an_older_one(self):
        code, _out, err = self._main(["--version", "26.3"])
        self.assertEqual(code, 2)
        self.assertIn("pass --version twice", err)

    def test_no_game_at_all_is_a_usage_error(self):
        code, _out, err = self._main([])
        self.assertEqual(code, 2)
        self.assertIn("--version", err)

    def test_one_game_named_twice_is_one_data_version(self):
        code, _out, err = self._main(["--version", "26.3", "--version", "26.3"])
        self.assertEqual(code, 2)
        self.assertIn("--version 26.3 and --version 26.3 are one game, "
                      "DataVersion 5023", err)

    def test_two_installs_of_one_data_version_are_refused(self):
        code, _out, err = self._main(["--version", "26.3", "--version", "26.2",
                                      "--version", "26.3-copy"])
        self.assertEqual(code, 2)
        self.assertIn("--version 26.3 and --version 26.3-copy are one game", err)

    def test_a_game_not_installed_is_refused_in_the_launchers_words(self):
        code, _out, err = self._main(["--version", "26.3", "--version", "25.9"])
        self.assertEqual(code, 2)
        self.assertIn("--version 25.9: not installed: "
                      + os.path.join("versions", "25.9", "25.9.jar"), err)

    def test_an_option_the_probe_does_not_take_is_a_usage_error(self):
        code, _out, err = self._main(["--version", "26.3", "--version", "26.2", "--write"])
        self.assertEqual(code, 2)
        self.assertIn("--write", err)

    def test_replace_names_at_least_one_case(self):
        code, _out, err = self._main(["--version", "26.3", "--version", "26.2", "--replace"])
        self.assertEqual(code, 2)
        self.assertIn("--replace", err)

    def test_help_names_every_option_and_exits_0(self):
        code, out, _err = self._main(["--help"])
        self.assertEqual(code, 0)
        for option in ("--version", "--check", "--skip-entities", "--replace", "--keep"):
            self.assertIn(option, out)

    def test_the_games_are_sorted_oldest_first_whatever_the_order_named(self):
        with mock.patch.object(probe, "game_classpath", _installed):
            games = probe.installed(["26.3", "26.1", "26.2"])
        self.assertEqual([game.data_version for game in games], [4786, 4903, 5023])
        self.assertEqual(games[-1], _game("26.3"))

    # -- run through ----------------------------------------------------

    def _run(self, argv, *, change=None, harness=None, write=_no_writing,
             bench=None):
        """``(exit, printed)`` of ``main(argv)``; ``change`` may change the
        answers each game gives before they are read."""
        played = _played()
        self.fixture = os.path.join(self.dir, "contents.json")
        self.facts = os.path.join(self.dir, "contents_facts.py")

        def ask(game, asked, *, keep=False):
            said = played[1][game.data_version]
            if change is not None:
                change(game.data_version, said)
            return probe.read_answer(json.dumps(said), asked)

        def run(cases, version, *, keep=False):
            if harness is not None:
                return harness(cases, version)
            result = {"protocol": 2, "id": probe.SWEEP_ID, "run": 1, "mode": "sweep",
                      "game": "26.3", "data_version": _NEW, "faults": [],
                      "answers": _entity_answers(cases[0].cases)["answers"]}
            return probe.game_harness.HarnessRun(returncode=0, seconds=4.0,
                                                 workdir="unused",
                                                 results={probe.SWEEP_ID: [result]})

        out = io.StringIO()
        with mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", _no_game), \
                mock.patch.object(probe, "ask_game", ask), \
                mock.patch.object(probe.game_harness, "run", run), \
                mock.patch.object(probe, "bench_digest",
                                  lambda: _BENCH if bench is None else bench), \
                mock.patch.object(probe, "FIXTURE_CONTENTS", self.fixture), \
                mock.patch.object(probe, "FACTS_OUT", self.facts), \
                mock.patch.object(probe, "write_all", write), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = probe.main(argv)
        return code, out.getvalue()

    def _written(self):
        """A recording ``write_all``, writing as the real one does."""
        handed = []

        def write(outputs):
            outputs = list(outputs)
            handed.append([path for path, _text in outputs])
            _REAL_WRITE_ALL(outputs)

        return handed, write

    _BOTH = ["--version", "26.3", "--version", "26.2"]

    def test_a_first_run_writes_the_fixture_then_the_module_and_a_second_nothing(self):
        handed, write = self._written()
        code, printed = self._run(self._BOTH, write=write)
        self.assertEqual(code, 0, printed)
        self.assertEqual(handed, [[self.fixture, self.facts]])
        self.assertSameText(self.read(self.fixture), _composed_text()[0])
        self.assertSameText(self.read(self.facts), _composed_text()[1])
        self.assertIn("asking 26.2 (DataVersion 4903), then 26.3 (DataVersion 5023)", printed)
        self.assertIn("carried from 4903: 82 of 82", printed)
        code, printed = self._run(self._BOTH)
        self.assertEqual(code, 0, printed)
        self.assertIn("every committed answer as it stood", printed)
        self.assertIn("every file already as composed: nothing written", printed)
        code, printed = self._run([*self._BOTH, "--check"])
        self.assertEqual(code, 0, printed)

    def test_check_writes_nothing_and_names_each_file_that_differs(self):
        code, printed = self._run([*self._BOTH, "--check"])
        self.assertEqual(code, 1)
        self.assertIn("differs: " + probe._shown(self.fixture), printed)
        self.assertIn("differs: " + probe._shown(self.facts), printed)
        self.assertFalse(os.path.exists(self.fixture) or os.path.exists(self.facts))

    def test_check_with_one_byte_off_exits_1_naming_that_file_alone(self):
        fixture, facts = _composed_text()
        self.write("contents.json", fixture)
        self.write("contents_facts.py", facts.replace("NEWEST = 5023", "NEWEST = 5023 "))
        code, printed = self._run([*self._BOTH, "--check"])
        self.assertEqual(code, 1)
        self.assertIn("differs: " + probe._shown(self.facts), printed)
        self.assertNotIn("differs: " + probe._shown(self.fixture), printed)

    def test_a_refusal_writes_nothing(self):
        def change(version, said):
            if version == _NEW:
                _named(said["cases"], "hopper.one_stack")["signal"] = 4

        code, printed = self._run(self._BOTH, change=change)
        self.assertEqual(code, 1)
        self.assertIn("fault: C5: hopper.one_stack at DataVersion 5023: a comparator reads "
                      "4 of it", printed)
        self.assertIn("nothing written", printed)
        self.assertFalse(os.path.exists(self.fixture))

    def test_a_committed_fixture_that_is_not_utf8_is_refused_by_name_and_kept(self):
        """One byte that is not UTF-8 inside a stack's answer in the
        committed fixture refuses the run with the file's own fault, never
        as that answer moved for the same games, and both files stand as
        they were (``StabilityTests``)."""
        fixture, facts = _composed_text()
        data = fixture.encode("utf-8")
        at = data.index(b"minecraft:", data.index(b'"stacks"'))
        data = data[:at] + b"\xff" + data[at + 1:]
        with open(os.path.join(self.dir, "contents.json"), "wb") as handle:
            handle.write(data)
        self.write("contents_facts.py", facts)
        code, printed = self._run(self._BOTH)
        self.assertEqual(code, 1, printed)
        self.assertIn("  fault: C11: the committed fixtures/contents.json is not UTF-8 (",
                      printed)
        self.assertIn("refused: 1 faults, nothing written", printed)
        self.assertNotIn("moved for the same games", printed)
        with open(self.fixture, "rb") as handle:
            self.assertTrue(handle.read() == data, "the committed fixture moved")
        self.assertSameText(self.read(self.facts), facts)

    def test_a_harness_fault_writes_nothing(self):
        def failed(cases, version):
            return probe.game_harness.HarnessRun(
                returncode=1, seconds=1.0, workdir="unused",
                faults=["the server exited 1"])

        code, printed = self._run(self._BOTH, harness=failed)
        self.assertEqual(code, 1)
        self.assertIn("refused: 26.3's test server: the server exited 1", printed)
        self.assertFalse(os.path.exists(self.fixture))

    def test_skip_entities_launches_no_server_and_keeps_the_committed_entities(self):
        fixture, facts = _composed_text()
        self.write("contents.json", fixture)
        self.write("contents_facts.py", facts)
        code, printed = self._run([*self._BOTH, "--skip-entities"], harness=_no_game)
        self.assertEqual(code, 0, printed)
        self.assertIn("every file already as composed: nothing written", printed)
        self.assertEqual(json.loads(self.read(self.fixture))["entities"]["bench"], _BENCH)

    def test_a_rerun_after_the_driver_changed_writes_its_digest_alone(self):
        """A rerun after a change to ``tools/gametest/Bench.java``, for the
        same games: the entities' ``bench`` and ``BENCH`` move, and every
        answer stands, so the rerun writes both files and nothing else in
        them."""
        fixture, facts = _composed_text()
        self.write("contents.json", fixture)
        self.write("contents_facts.py", facts)
        handed, write = self._written()
        code, printed = self._run(self._BOTH, write=write, bench="cd" * 32)
        self.assertEqual(code, 0, printed)
        self.assertEqual(handed, [[self.fixture, self.facts]])
        self.assertSameText(self.read(self.fixture), fixture.replace(_BENCH, "cd" * 32))
        self.assertSameText(self.read(self.facts), facts.replace(_BENCH, "cd" * 32))


# --------------------------------------------------------------------------
# The request
# --------------------------------------------------------------------------


class RequestShapeTests(unittest.TestCase):
    """A request holds every section, each entry exactly its fields."""

    def test_a_request_holds_every_section_in_the_order_the_java_answers_them(self):
        request = _request()
        self.assertEqual(list(request),
                         ["kinds", "cases", "stacks", "signals", "witnesses", "fix"])
        self.assertEqual(request["fix"], [])
        self.assertEqual(request["kinds"][1]["blocks"],
                         ["minecraft:chest", "minecraft:copper_chest"])

    def test_a_request_is_a_copy_of_what_it_was_given(self):
        blocks = [_HOPPER]
        request = probe.make_request(kinds=[{"kind": _HOPPER, "blocks": blocks,
                                             "items": _ITEMS}])
        blocks.append("minecraft:stone")
        self.assertEqual(request["kinds"][0]["blocks"], [_HOPPER])

    def test_an_entry_missing_a_field_or_holding_another_is_refused_naming_it(self):
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(stacks=[{"name": "stack.ingot"}])
        self.assertIn("stacks entry 0 holds name, given; it lacks given",
                      str(caught.exception))
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(stacks=[{"name": "s", "given": "{}", "max": 64}])
        self.assertIn("it also holds max", str(caught.exception))
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(stacks=["{count:1}"])
        self.assertIn("stacks entry 0 is a mapping of name, given", str(caught.exception))

    def test_a_field_of_another_type_is_refused(self):
        row = {"name": "row", "kind": _HOPPER, "block": _HOPPER,
               "item": "minecraft:iron_ingot", "total": 23}
        for field, value in (("total", True), ("total", "23"), ("name", 5),
                             ("item", None)):
            with self.subTest(field=field, value=value):
                with self.assertRaises(probe.Refusal) as caught:
                    probe.make_request(signals=[dict(row, **{field: value})])
                self.assertIn(f"signals entry 0: {field} is", str(caught.exception))
        with self.assertRaises(probe.Refusal):
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": _HOPPER,
                                       "items": _ITEMS}])
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER, 7],
                                       "items": _ITEMS}])
        self.assertIn("a block is an id, not 7", str(caught.exception))
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER],
                                       "items": [_ITEMS[0], 7]}])
        self.assertIn("an item is an id, not 7", str(caught.exception))

    def test_two_entries_under_one_name_are_refused(self):
        case = {"name": "empty.hopper", "kind": _HOPPER, "block": _HOPPER,
                "given": '{id:"minecraft:hopper"}'}
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(cases=[case, dict(case)])
        self.assertIn("cases names 'empty.hopper' twice", str(caught.exception))
        with self.assertRaises(probe.Refusal):
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER],
                                       "items": _ITEMS},
                                      {"kind": _HOPPER, "blocks": [_HOPPER],
                                       "items": _ITEMS}])
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER, _HOPPER],
                                       "items": _ITEMS}])
        self.assertIn("blocks names 'minecraft:hopper' twice", str(caught.exception))
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER],
                                       "items": _ITEMS + _ITEMS[:1]}])
        self.assertIn("items names 'minecraft:iron_ingot' twice", str(caught.exception))
        save = {"name": "empty.hopper", "block": _HOPPER, "stored": _EMPTY_HOPPER}
        with self.assertRaises(probe.Refusal):
            probe.make_request(fix=[{"from": 4903, "cases": [save, dict(save)]}])
        with self.assertRaises(probe.Refusal):
            probe.make_request(fix=[{"from": 4903, "cases": []},
                                    {"from": 4903, "cases": []}])

    def test_a_kind_on_no_block_and_a_total_below_none_are_refused(self):
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [], "items": _ITEMS}])
        self.assertIn("read on no block", str(caught.exception))
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(kinds=[{"kind": _HOPPER, "blocks": [_HOPPER], "items": []}])
        self.assertIn("asks its slots of no item", str(caught.exception))
        with self.assertRaises(probe.Refusal):
            probe.make_request(signals=[{"name": "row", "kind": _HOPPER, "block": _HOPPER,
                                         "item": "minecraft:iron_ingot", "total": -1}])

    def test_a_fix_save_holds_its_case_its_block_and_the_older_games_save(self):
        with self.assertRaises(probe.Refusal) as caught:
            probe.make_request(fix=[{"from": 4903, "cases": [{"name": "empty.hopper",
                                                              "block": _HOPPER}]}])
        self.assertIn("fix 4903, case 0 holds name, block, stored; it lacks stored",
                      str(caught.exception))

    def test_the_request_is_written_as_json_with_its_text_as_given(self):
        request = _request(stacks=[{"name": "stack.named",
                                    "given": '{components:{"minecraft:custom_name":'
                                             '"Filtre é ☃"},count:1,id:"minecraft:paper"}'}])
        text = probe.request_text(request)
        self.assertTrue(text.endswith("}\n"))
        self.assertIn("Filtre é ☃", text)
        self.assertEqual(json.loads(text), request)


# --------------------------------------------------------------------------
# The answer
# --------------------------------------------------------------------------


class AnswerTests(unittest.TestCase):
    """An answer read back whole, or refused naming where it is not."""

    def _refused(self, answer, request=None):
        with self.assertRaises(probe.GameFailed) as caught:
            probe.read_answer(json.dumps(answer), request or _request())
        return str(caught.exception)

    def test_an_answer_that_fits_its_request_reads_back_as_written(self):
        request = _request(fix=[{"from": 4903, "cases": [
            {"name": "empty.hopper", "block": _HOPPER, "stored": _EMPTY_HOPPER}]}])
        answer = _answer(request)
        self.assertEqual(probe.read_answer(json.dumps(answer), request), answer)

    def test_an_answer_short_long_or_out_of_order_is_refused_naming_the_section(self):
        answer = _answer(_request())
        short = dict(answer, cases=answer["cases"][:1])
        self.assertIn("cases: the game answered 1 of 2", self._refused(short))
        long = dict(answer, cases=answer["cases"] + [_trip("extra", _EMPTY_HOPPER)])
        self.assertIn("cases: the game answered 3 of 2", self._refused(long))
        swapped = dict(answer, cases=answer["cases"][::-1])
        self.assertIn("cases: the answer for 'hopper.one_stack' stands where "
                      "'empty.hopper' belongs", self._refused(swapped))
        renamed = dict(answer, stacks=[dict(answer["stacks"][0], name="stack.pearl")])
        self.assertIn("stacks: the answer for 'stack.pearl' stands where 'stack.ingot'",
                      self._refused(renamed))

    def test_an_answer_missing_a_field_or_holding_another_is_refused(self):
        answer = _answer(_request())
        lacking = json.loads(json.dumps(answer))
        del lacking["cases"][1]["twice"]
        self.assertIn("cases hopper.one_stack: the Java and this reader disagree on its "
                      "fields; it lacks twice", self._refused(lacking))
        holding = json.loads(json.dumps(answer))
        holding["signals"][0]["slots"] = 5
        self.assertIn("it also holds slots", self._refused(holding))
        headless = dict(answer)
        del headless["bootstrap"]
        self.assertIn("the answer: the Java and this reader disagree on its fields; "
                      "it lacks bootstrap", self._refused(headless))
        sectionless = dict(answer)
        del sectionless["fix"]
        self.assertIn("it lacks fix", self._refused(sectionless))
        bare = json.loads(json.dumps(answer))
        del bare["bootstrap"]["component_sets"]
        self.assertIn("the answer's bootstrap", self._refused(bare))

    def test_a_field_of_another_kind_is_refused(self):
        answer = _answer(_request())
        for section, index, field, value in (
                ("cases", 0, "signal", True), ("cases", 0, "once", 5),
                ("cases", 0, "problems", ["load: a problem", 3]),
                ("witnesses", 0, "error", ["why"]), ("signals", 0, "laid", [[0]]),
                ("signals", 0, "laid", [[0, "23"]]), ("kinds", 0, "registered", None),
                ("stacks", 0, "max", 64.0)):
            with self.subTest(section=section, field=field, value=value):
                changed = json.loads(json.dumps(answer))
                changed[section][index][field] = value
                self.assertIn(f": {field} is", self._refused(changed))
        changed = json.loads(json.dumps(answer))
        changed["data_version"] = "5023"
        self.assertIn("data_version is a whole number", self._refused(changed))
        changed = json.loads(json.dumps(answer))
        changed["plain_stacks"]["maxima"]["minecraft:stick"] = "64"
        self.assertIn("minecraft:stick's most is a whole number", self._refused(changed))

    def test_a_kinds_blocks_are_matched_by_name_and_order_and_hold_their_fields(self):
        answer = _answer(_request())
        changed = json.loads(json.dumps(answer))
        changed["kinds"][1]["blocks"].reverse()
        self.assertIn("kinds minecraft:chest's blocks: the answer for "
                      "'minecraft:copper_chest' stands where 'minecraft:chest' belongs",
                      self._refused(changed))
        changed = json.loads(json.dumps(answer))
        changed["kinds"][1]["blocks"][1]["slots"] = "27"
        self.assertIn("kinds minecraft:chest on minecraft:copper_chest: slots is",
                      self._refused(changed))

    def test_a_fixs_saves_are_matched_by_name_and_hold_the_fixers_output(self):
        request = _request(fix=[{"from": 4903, "cases": [
            {"name": "empty.hopper", "block": _HOPPER, "stored": _EMPTY_HOPPER}]}])
        answer = _answer(request)
        changed = json.loads(json.dumps(answer))
        changed["fix"][0]["cases"][0]["name"] = "hopper.one_stack"
        self.assertIn("fix 4903: the answer for 'hopper.one_stack' stands where "
                      "'empty.hopper' belongs", self._refused(changed, request))
        changed = json.loads(json.dumps(answer))
        del changed["fix"][0]["cases"][0]["fixed"]
        self.assertIn("fix 4903, empty.hopper", self._refused(changed, request))
        changed = json.loads(json.dumps(answer))
        changed["fix"][0]["from"] = 4671
        self.assertIn("fix: the answer for 4671 stands where 4903 belongs",
                      self._refused(changed, request))

    def test_a_fix_group_the_game_could_not_turn_is_refused_in_its_words(self):
        """A group the newest game cannot turn at all -- one from a
        DataVersion no older than its own, or with no context to give the
        fixer -- comes back with the game's reason in the group's ``error``,
        and the refusal quotes that reason, never the count of saves it
        lacks."""
        request = _request(fix=[{"from": 5023, "cases": [
            {"name": "empty.hopper", "block": _HOPPER, "stored": _EMPTY_HOPPER}]}])
        why = ("java.lang.IllegalArgumentException: the fixer turns an older "
               "DataVersion into this game's 5023, and 5023 is not older")
        for cases in ([], _answer(request)["fix"][0]["cases"]):
            with self.subTest(answered=len(cases)):
                answer = _answer(request)
                answer["fix"][0].update(context=None, cases=cases, error=why)
                refused = self._refused(answer, request)
                self.assertIn("fix 5023: the game could not turn this group's saves: "
                              + why, refused)
                self.assertNotIn("answered 0 of 1", refused)

    def test_what_is_not_json_is_refused(self):
        with self.assertRaises(probe.GameFailed) as caught:
            probe.read_answer('{"game": "26.3",', _request())
        self.assertIn("does not parse as JSON", str(caught.exception))
        with self.assertRaises(probe.GameFailed):
            probe.read_answer("[]", _request())


# --------------------------------------------------------------------------
# Running the games
# --------------------------------------------------------------------------


class _Run:
    """A stand-in for ``subprocess.run``: it records what it was handed and
    what the work directory held, then writes ``answer`` (or does what
    ``act`` does) as the Java run would."""

    def __init__(self, answer=None, act=None):
        self.answer = answer
        self.act = act
        self.calls = []

    def __call__(self, command, cwd, **kwargs):
        with open(os.path.join(cwd, "ContentsProbe.java"), encoding="utf-8") as handle:
            source = handle.read()
        with open(os.path.join(cwd, "in.json"), encoding="utf-8") as handle:
            request = json.load(handle)
        self.calls.append({"command": command, "cwd": cwd, "kwargs": kwargs,
                           "listing": sorted(os.listdir(cwd)), "source": source,
                           "request": request})
        if self.act is not None:
            return self.act(command, cwd)
        with open(command[-1], "w", encoding="utf-8") as handle:
            json.dump(self.answer(request) if callable(self.answer) else self.answer,
                      handle)
        return subprocess.CompletedProcess(command, 0, "", None)


class RunnerTests(unittest.TestCase):
    """One game's run: the launcher's runtime on the game's classpath, in a
    temporary directory of its own, read back or refused in its words."""

    def _ask(self, run, request=None, keep=False):
        out = io.StringIO()
        with mock.patch.object(probe.subprocess, "run", run), \
                contextlib.redirect_stdout(out):
            answer = probe.ask_game(_game("26.3"), request or _request(), keep=keep)
        return answer, out.getvalue()

    def test_a_run_is_the_launchers_runtime_on_the_games_classpath_in_its_own_directory(self):
        request = _request()
        run = _Run(_answer(request))
        answer, _out = self._ask(run, request)
        self.assertEqual(answer, _answer(request))
        call = run.calls[0]
        work = call["cwd"]
        self.assertEqual(call["command"], [
            probe.JRE, "-Xmx2G", "-XX:-OmitStackTraceInFastThrow", "-cp",
            os.pathsep.join(_game("26.3").classpath),
            os.path.join(work, "ContentsProbe.java"), os.path.join(work, "in.json"),
            os.path.join(work, "out.json")])
        # A fresh directory: the source and the request, nothing else, until
        # the game writes its answer and its logs there.
        self.assertEqual(call["listing"], ["ContentsProbe.java", "in.json"])
        self.assertEqual(call["source"], probe.PROBE)
        self.assertEqual(call["request"], request)
        self.assertEqual(call["kwargs"]["timeout"], probe.RUN_SECONDS)
        # Its output captured as text, the compiler's with it: the source
        # launcher prints a failed compile on stderr ("error: compilation
        # failed"), and a failed run is refused quoting that output.
        self.assertIs(call["kwargs"]["stdout"], subprocess.PIPE)
        self.assertIs(call["kwargs"]["stderr"], subprocess.STDOUT)
        self.assertEqual((call["kwargs"]["encoding"], call["kwargs"]["errors"]),
                         ("utf-8", "replace"))
        self.assertFalse(os.path.exists(work), "the work directory outlived its run")

    def test_each_run_has_a_directory_of_its_own(self):
        request = _request()
        run = _Run(_answer(request))
        self._ask(run, request)
        self._ask(run, request)
        first, second = run.calls[0]["cwd"], run.calls[1]["cwd"]
        self.assertNotEqual(first, second)
        self.assertFalse(os.path.exists(first) or os.path.exists(second))

    def test_keep_leaves_the_directory_and_says_where(self):
        request = _request()
        run = _Run(_answer(request))
        _answer_read, out = self._ask(run, request, keep=True)
        work = run.calls[0]["cwd"]
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        self.assertTrue(os.path.isfile(os.path.join(work, "out.json")))
        self.assertIn(work, out)

    def test_the_game_sides_refusal_is_raised_in_its_words(self):
        def refuse(command, cwd):
            with open(command[-1] + ".failed", "w", encoding="utf-8") as handle:
                handle.write("java.lang.IllegalStateException: Game version not set\n")
            return subprocess.CompletedProcess(command, 3, "", None)

        run = _Run(act=refuse)
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(run)
        self.assertIn("26.3: the game side refused: java.lang.IllegalStateException: "
                      "Game version not set", str(caught.exception))
        self.assertFalse(os.path.exists(run.calls[0]["cwd"]))

    def test_a_failed_run_is_raised_with_the_end_of_its_output(self):
        run = _Run(act=lambda command, cwd: subprocess.CompletedProcess(
            command, 1, "error: no JDK here", None))
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(run)
        self.assertIn("the Java run failed (exit 1)", str(caught.exception))
        self.assertIn("error: no JDK here", str(caught.exception))

    def test_a_run_that_writes_no_answer_is_raised(self):
        run = _Run(act=lambda command, cwd: subprocess.CompletedProcess(command, 0, "", None))
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(run)
        self.assertIn("26.3: the Java run wrote no answer", str(caught.exception))

    def test_a_hung_run_is_stopped_and_raised(self):
        def hang(command, cwd):
            raise subprocess.TimeoutExpired(command, probe.RUN_SECONDS)

        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(_Run(act=hang))
        self.assertIn(f"still going after {probe.RUN_SECONDS} s", str(caught.exception))

    def test_an_answer_that_does_not_fit_its_request_is_raised_naming_the_game(self):
        request = _request()
        answer = _answer(request)
        answer["stacks"] = []
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(_Run(answer), request)
        self.assertIn("26.3: stacks: the game answered 0 of 1", str(caught.exception))


class AskGamesTests(unittest.TestCase):
    """Every game asked, oldest first; the newest handed every older game's
    saves for its fixer."""

    def _asked(self, versions, request, answer=_answer):
        calls = []

        def ask(game, asked, *, keep=False):
            calls.append((game.data_version, asked, keep))
            said = answer(asked, game.version)
            return probe.read_answer(json.dumps(said), asked)

        with mock.patch.object(probe, "ask_game", ask):
            answers = probe.ask_games([_game(version) for version in versions], request,
                                      keep=True)
        return answers, calls

    def test_the_newest_is_asked_last_with_a_fix_group_for_each_older_game(self):
        request = _request()
        answers, calls = self._asked(["26.1", "26.2", "26.3"], request)
        self.assertEqual([dv for dv, _asked, _keep in calls], [4786, 4903, 5023])
        self.assertTrue(all(keep for _dv, _asked, keep in calls))
        for _dv, asked, _keep in calls[:-1]:
            self.assertEqual(asked["fix"], [])
            self.assertEqual(asked["cases"], request["cases"])
        fix = calls[-1][1]["fix"]
        self.assertEqual([group["from"] for group in fix], [4786, 4903])
        self.assertEqual(fix[1], {"from": 4903, "cases": [
            {"name": "empty.hopper", "block": _HOPPER, "stored": _EMPTY_HOPPER},
            {"name": "hopper.one_stack", "block": _HOPPER, "stored": _ONE_STACK_SAVED}]})
        self.assertEqual(sorted(answers), [4786, 4903, 5023])
        self.assertEqual(answers[5023]["fix"][1]["cases"][1]["fixed"], _ONE_STACK_SAVED)

    def test_a_case_the_older_game_saved_nothing_of_is_not_handed_to_the_fixer(self):
        def unsaved(asked, version):
            said = _answer(asked, version)
            if version == "26.2":
                said["cases"][0].update(type=None, once=None, twice=None,
                                        error="the game fails to load it")
            return said

        _answers, calls = self._asked(["26.2", "26.3"], _request(), answer=unsaved)
        self.assertEqual([case["name"] for case in calls[-1][1]["fix"][0]["cases"]],
                         ["hopper.one_stack"])

    def test_the_fixer_is_handed_each_older_games_first_save(self):
        """What an older game stores is its first save, ``once``; ``twice``
        is that loaded and saved again, a check of the first, and is never
        what the fixer is handed."""
        def resaved(asked, version):
            said = _answer(asked, version)
            if version == "26.2":
                for case in said["cases"]:
                    case["twice"] = case["once"].replace("TransferCooldown:-1",
                                                         "TransferCooldown:0")
            return said

        _answers, calls = self._asked(["26.2", "26.3"], _request(), answer=resaved)
        self.assertEqual([case["stored"] for case in calls[-1][1]["fix"][0]["cases"]],
                         [_EMPTY_HOPPER, _ONE_STACK_SAVED])

    def test_a_case_with_a_save_is_handed_to_the_fixer_whatever_failed_after_it(self):
        """A case whose second round failed still has the older game's save,
        and the fixer is asked about it: only a case with no save is left
        out."""
        def second_round_failed(asked, version):
            said = _answer(asked, version)
            if version == "26.2":
                said["cases"][0].update(twice=None, error="the game fails to load it")
            return said

        _answers, calls = self._asked(["26.2", "26.3"], _request(),
                                      answer=second_round_failed)
        self.assertEqual([case["name"] for case in calls[-1][1]["fix"][0]["cases"]],
                         ["empty.hopper", "hopper.one_stack"])

    def test_a_requests_own_fix_is_asked_of_no_game(self):
        """The fixer's asks are made from the older games' answers alone: a
        fix the request carries is asked of no game."""
        request = _request(fix=[{"from": 4786, "cases": []}])
        _answers, calls = self._asked(["26.2", "26.3"], request)
        self.assertEqual(calls[0][1]["fix"], [])
        self.assertEqual([group["from"] for group in calls[-1][1]["fix"]], [4903])

    def test_a_fix_group_puts_each_save_on_the_block_its_case_names(self):
        request = _request(cases=[{"name": "chest.copper", "kind": "minecraft:chest",
                                   "block": "minecraft:copper_chest",
                                   "given": '{id:"minecraft:chest"}'}])
        older = {"cases": [_trip("chest.copper", '{Items:[],id:"minecraft:chest"}')]}
        self.assertEqual(probe.fix_group(4903, request, older), {
            "from": 4903, "cases": [{"name": "chest.copper",
                                     "block": "minecraft:copper_chest",
                                     "stored": '{Items:[],id:"minecraft:chest"}'}]})


# --------------------------------------------------------------------------
# The run's end
# --------------------------------------------------------------------------


class ConcludeTests(_Scratch):
    """A fault writes nothing; ``--check`` writes nothing and names each file
    whose composition differs; a write writes what differs, in order."""

    def _conclude(self, outputs, faults=(), *, check, write=_no_writing):
        out = io.StringIO()
        with mock.patch.object(probe, "write_all", write), contextlib.redirect_stdout(out):
            code = probe.conclude(outputs, list(faults), check=check)
        return code, out.getvalue()

    def test_a_fault_is_printed_and_nothing_written_with_check_or_without(self):
        fixture = self.write("contents.json", "{}\n")
        for check in (False, True):
            code, out = self._conclude([(fixture, '{"format": 1}\n')],
                                       ["empty.hopper at 5023: twice is not once"],
                                       check=check)
            self.assertEqual(code, 1)
            self.assertIn("fault: empty.hopper at 5023: twice is not once", out)
            self.assertIn("refused: 1 faults, nothing written", out)
        self.assertEqual(self.read(fixture), "{}\n")

    def test_check_with_every_file_as_composed_exits_0_writing_nothing(self):
        fixture = self.write("contents.json", '{"format": 1}\n')
        facts = self.write("contents_facts.py", "GAMES = ()\n")
        code, out = self._conclude([(fixture, '{"format": 1}\n'), (facts, "GAMES = ()\n")],
                                   check=True)
        self.assertEqual(code, 0)
        self.assertIn("every file already as composed: nothing written", out)

    def test_check_with_one_byte_off_exits_1_naming_that_file_alone(self):
        fixture = self.write("contents.json", '{"format": 1}\n')
        facts = self.write("contents_facts.py", "GAMES = ()\n")
        code, out = self._conclude([(fixture, '{"format": 1}\n'), (facts, "GAMES = ( )\n")],
                                   check=True)
        self.assertEqual(code, 1)
        self.assertIn("differs: " + probe._shown(facts), out)
        self.assertNotIn(probe._shown(fixture), out)
        self.assertIn("1 of 2 files differ", out)
        self.assertEqual(self.read(facts), "GAMES = ()\n")

    def test_a_missing_file_and_a_line_ending_both_differ(self):
        fixture = self.write("contents.json", '{"format": 1}\r\n')
        facts = os.path.join(self.dir, "contents_facts.py")
        code, out = self._conclude([(fixture, '{"format": 1}\n'), (facts, "GAMES = ()\n")],
                                   check=True)
        self.assertEqual(code, 1)
        self.assertIn("differs: " + probe._shown(fixture), out)
        self.assertIn("differs: " + probe._shown(facts), out)
        self.assertFalse(os.path.exists(facts))

    def test_a_write_writes_what_differs_in_the_order_composed_and_leaves_the_rest(self):
        fixture = self.write("contents.json", '{"format": 1}\n')
        facts = self.write("contents_facts.py", "GAMES = ()\n")
        handed = []
        write_all = probe.write_all

        def recorded(outputs):
            outputs = list(outputs)
            handed.append(outputs)
            write_all(outputs)

        code, out = self._conclude(
            [(fixture, '{"format": 1, "games": []}\n'), (facts, "GAMES = ()\n")],
            check=False, write=recorded)
        self.assertEqual(code, 0)
        self.assertEqual(handed, [[(fixture, '{"format": 1, "games": []}\n')]])
        self.assertEqual(self.read(fixture), '{"format": 1, "games": []}\n')
        self.assertIn("wrote " + probe._shown(fixture), out)
        self.assertNotIn("wrote " + probe._shown(facts), out)
        code, out = self._conclude(
            [(fixture, '{"format": 1, "games": []}\n'), (facts, "GAMES = ()\n")],
            check=False)
        self.assertEqual(code, 0)
        self.assertIn("every file already as composed: nothing written", out)

    def test_two_changed_files_are_handed_to_write_all_fixture_first(self):
        fixture = os.path.join(self.dir, "contents.json")
        facts = os.path.join(self.dir, "contents_facts.py")
        handed = []
        code, _out = self._conclude([(fixture, "{}\n"), (facts, "GAMES = ()\n")],
                                    check=False, write=lambda outputs: handed.append(
                                        [path for path, _text in outputs]))
        self.assertEqual(code, 0)
        self.assertEqual(handed, [[fixture, facts]])


class FlowTests(_Scratch):
    """``main`` past its command line, with the corpus, the games and the
    gates stood in for: what is asked of whom, and what is written."""

    def _main(self, argv, *, outputs, faults=(), game=None, entities=None):
        self.asked = []
        self.kept = []
        self.judged = []
        request = _request()

        def ask(game_, asked, *, keep=False):
            self.asked.append((game_.data_version, asked))
            self.kept.append(("game", game_.data_version, keep))
            if game is not None:
                return game(game_, asked)
            return probe.read_answer(json.dumps(_answer(asked, game_.version)), asked)

        def judge(games, request_, answers, entities_, *, replace=(),
                  skip_entities=False):
            self.judged.append({"games": games, "answers": answers,
                                "entities": entities_, "replace": replace,
                                "skip_entities": skip_entities})
            return list(faults), list(outputs)

        def sweep(game_, *, keep=False):
            self.kept.append(("entities", game_.data_version, keep))
            return {"game": game_}

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(probe, "game_classpath", _installed), \
                mock.patch.object(probe.subprocess, "run", _no_game), \
                mock.patch.object(probe, "corpus_request", lambda games: request), \
                mock.patch.object(probe, "ask_game", ask), \
                mock.patch.object(probe, "ask_entities", entities or sweep), \
                mock.patch.object(probe, "judge", judge), \
                mock.patch.object(probe, "write_all", _no_writing), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = probe.main(argv)
        return code, out.getvalue()

    def test_check_asks_every_game_oldest_first_and_writes_nothing(self):
        fixture = self.write("contents.json", "{}\n")
        code, out = self._main(["--version", "26.3", "--version", "26.2", "--check"],
                               outputs=[(fixture, "{}\n")])
        self.assertEqual(code, 0)
        self.assertEqual([dv for dv, _asked in self.asked], [4903, 5023])
        self.assertEqual(self.asked[0][1]["fix"], [])
        self.assertEqual(self.asked[1][1]["fix"][0]["from"], 4903)
        judged = self.judged[0]
        self.assertEqual([game.data_version for game in judged["games"]], [4903, 5023])
        self.assertEqual(sorted(judged["answers"]), [4903, 5023])
        self.assertEqual(judged["entities"], {"game": _game("26.3")})
        self.assertEqual(judged["replace"], [])
        self.assertFalse(judged["skip_entities"])
        self.assertIn("asking 26.2 (DataVersion 4903), then 26.3 (DataVersion 5023)", out)
        self.assertIn("every file already as composed: nothing written", out)

    def test_check_with_a_composition_that_differs_exits_1_naming_it(self):
        fixture = self.write("contents.json", "{}\n")
        code, out = self._main(["--version", "26.2", "--version", "26.3", "--check"],
                               outputs=[(fixture, '{"format": 1}\n')])
        self.assertEqual(code, 1)
        self.assertIn("differs: " + probe._shown(fixture), out)
        self.assertEqual(self.read(fixture), "{}\n")

    def test_a_fault_writes_nothing(self):
        fixture = self.write("contents.json", "{}\n")
        code, out = self._main(["--version", "26.2", "--version", "26.3"],
                               outputs=[(fixture, '{"format": 1}\n')],
                               faults=["hopper.one_stack at 4903: TransferCooldown "
                                       "came back retyped"])
        self.assertEqual(code, 1)
        self.assertIn("fault: hopper.one_stack at 4903", out)
        self.assertEqual(self.read(fixture), "{}\n")

    def test_skip_entities_starts_no_test_server(self):
        fixture = self.write("contents.json", "{}\n")
        code, _out = self._main(["--version", "26.2", "--version", "26.3", "--check",
                                 "--skip-entities"],
                                outputs=[(fixture, "{}\n")], entities=_no_game)
        self.assertEqual(code, 0)
        self.assertIsNone(self.judged[0]["entities"])
        self.assertTrue(self.judged[0]["skip_entities"])

    def test_replace_is_handed_to_the_gates(self):
        fixture = self.write("contents.json", "{}\n")
        code, _out = self._main(["--version", "26.2", "--version", "26.3", "--check",
                                 "--replace", "hopper.full", "chest.spread"],
                                outputs=[(fixture, "{}\n")])
        self.assertEqual(code, 0)
        self.assertEqual(self.judged[0]["replace"], ["hopper.full", "chest.spread"])

    def test_replace_given_twice_hands_every_name_to_the_gates(self):
        fixture = self.write("contents.json", "{}\n")
        code, _out = self._main(["--version", "26.2", "--version", "26.3", "--check",
                                 "--replace", "hopper.full", "--replace", "chest.spread",
                                 "barrel.mixed"],
                                outputs=[(fixture, "{}\n")])
        self.assertEqual(code, 0)
        self.assertEqual(self.judged[0]["replace"],
                         ["hopper.full", "chest.spread", "barrel.mixed"])

    def test_keep_reaches_every_run_and_without_it_none_keeps(self):
        fixture = self.write("contents.json", "{}\n")
        for given, kept in ((["--keep"], True), ([], False)):
            with self.subTest(keep=kept):
                code, _out = self._main(["--version", "26.2", "--version", "26.3",
                                         "--check", *given], outputs=[(fixture, "{}\n")])
                self.assertEqual(code, 0)
                self.assertEqual(self.kept, [("game", 4903, kept), ("game", 5023, kept),
                                             ("entities", 5023, kept)])

    def test_a_game_that_fails_writes_nothing_and_asks_no_newer_game(self):
        def fails(game, asked):
            raise probe.GameFailed(f"{game.game}: the game side refused: no lookup")

        fixture = self.write("contents.json", "{}\n")
        code, out = self._main(["--version", "26.2", "--version", "26.3"],
                               outputs=[(fixture, '{"format": 1}\n')], game=fails)
        self.assertEqual(code, 1)
        self.assertIn("refused: 26.2: the game side refused: no lookup", out)
        self.assertIn("nothing written", out)
        self.assertEqual([dv for dv, _asked in self.asked], [4903])
        self.assertEqual(self.judged, [])


# --------------------------------------------------------------------------
# The Java half, read and never run
# --------------------------------------------------------------------------


def _flat(text):
    """``text`` with every space and line break taken out, so that a Java
    call is found however its arguments are wrapped."""
    return "".join(text.split())


class ProbeSourceTests(unittest.TestCase):
    """The Java's own text, pinned here since the suite never runs it: it
    writes every field the reader holds it to, reads every section a request
    holds, binds the tags and the item components before it asks anything,
    saves again what it loads back from its first save, asks the fixer along
    the game's own chunk path, asks a container's route of the game as a
    hopper asks it, and reaches by reflection what the two jars spell
    otherwise."""

    def _in_order(self, steps):
        """Each of ``steps`` in the Java, spaces and line breaks aside, each
        after the one before it."""
        source = _flat(probe.PROBE)
        at = [source.find(_flat(step)) for step in steps]
        self.assertNotIn(-1, at, dict(zip(steps, at)))
        self.assertEqual(at, sorted(at), dict(zip(steps, at)))

    def test_every_field_the_reader_holds_the_java_writes(self):
        tables = (probe.HEADER, probe.BOOTSTRAP, probe.PLAIN, probe.KIND_BLOCK,
                  probe.FIX_ANSWER, *probe.ANSWER.values())
        for table in tables:
            for field in table:
                with self.subTest(field=field):
                    self.assertIn(f'"{field}"', probe.PROBE)

    def test_every_section_and_field_a_request_holds_the_java_reads(self):
        for section in probe.REQUEST:
            with self.subTest(section=section):
                self.assertIn(f'request.getAsJsonArray("{section}")', probe.PROBE)
        fields = {name for fields in probe.REQUEST.values() for name, _kind in fields}
        fields |= {name for name, _kind in probe.FIX_CASE}
        for field in sorted(fields - {"kind"}):
            with self.subTest(field=field):
                self.assertTrue(f'.get("{field}")' in probe.PROBE
                                or f'.getAsJsonArray("{field}")' in probe.PROBE, field)
        self.assertIn('entry.get("kind")', probe.PROBE)

    def test_the_fixer_is_asked_along_the_games_own_chunk_path(self):
        """As ``ChunkMap.upgradeChunkTag`` turns a stored chunk (javap, 26.3):
        the context of the overworld's chunks in a noise generator's world
        (``getChunkDataFixContextTag`` of the dimension and the key
        ``getTypeNameForDataFixer`` gives for the generator), put under
        ``__context``, the chunk fixer run from the chunk's DataVersion to
        the game's, and the context taken out, as
        ``SimpleRegionStorage.upgradeChunkTag`` does; then the save the fixer
        gives back is what is loaded. The arguments are pinned because no
        answer can show them where the fixer changes nothing it is given: it
        then answers alike from any DataVersion and with any context."""
        self._in_order((
            "ChunkMap.getChunkDataFixContextTag(Level.OVERWORLD, Optional.ofNullable("
            "BuiltInRegistries.CHUNK_GENERATOR.getKey(NoiseBasedChunkGenerator.CODEC)))",
            'stored.putBoolean("keepPacked", false);',
            '"{DataVersion:" + from + ",',
            "entities.add(stored);",
            'chunk.put("block_entities", entities);',
            "SimpleRegionStorage.injectDatafixingContext(chunk, context.copy());",
            "DataFixTypes.CHUNK.update(DataFixers.getDataFixer(), chunk, from, current);",
            'upgraded.remove("__context");',
            "CompoundTag fixed = (CompoundTag) turned.get(0);",
            "BlockEntity first = roundTrip(state, fixed, answer, problems, again);"))

    def test_twice_is_a_save_of_what_loads_back_from_the_first_save(self):
        """A round trip: ``given`` loaded and saved (``once``), then ``once``
        loaded into a second block entity and saved (``twice``), each round's
        problems kept apart, so that ``twice`` equal to ``once`` says the
        game keeps its own save as it stands."""
        self._in_order((
            "BlockEntity first = load(state, given.copy(), problems);",
            'CompoundTag once = save(first, problems, "save");',
            'answer.addProperty("once", once.toString());',
            "BlockEntity second = load(state, once.copy(), again);",
            'answer.addProperty("twice", save(second, again, "save").toString());'))

    def test_the_tags_and_the_item_components_are_bound_before_anything_is_asked(self):
        """The bootstrap a server makes: the game's version detected first,
        every pending tag set applied as it is counted, the lookup made, and
        every pending component set built on that lookup and applied, before
        the serialization context every ask reads and writes with is made
        from it."""
        self._in_order((
            "SharedConstants.tryDetectVersion(); Bootstrap.bootStrap();",
            "TagLoader.loadTagsForExistingRegistries(resources, "
            "RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY))",
            "tags += pending.size(); pending.apply();",
            "lookup = (HolderLookup.Provider) made.invoke(null);",
            "BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup);",
            "for (DataComponentInitializers.PendingComponents<?> pending : components)"
            " pending.apply();",
            'said.addProperty("component_sets", components.size());',
            "ops = lookup.createSerializationContext(NbtOps.INSTANCE);"))

    def test_what_the_two_jars_spell_otherwise_is_reached_by_reflection(self):
        for name in ('"fullResources"', '"createWorldLookup"', '"createLookup"'):
            self.assertIn(name, probe.PROBE)
        for call in (".fullResources()", "VanillaRegistries.createWorldLookup(",
                     "VanillaRegistries.createLookup("):
            self.assertNotIn(call, probe.PROBE)

    def test_a_block_entity_is_loaded_and_saved_with_every_problem_kept(self):
        for step in ("tag.read(\"id\", typeCodec)", "type.create(BlockPos.ZERO, state)",
                     "new ProblemReporter.Collector(made.problemPath())",
                     "TagValueInput.create(collector, lookup, tag)",
                     "TagValueOutput.createWithContext(collector, lookup)",
                     "entity.saveWithFullMetadata(output)"):
            with self.subTest(step=step):
                self.assertIn(step, probe.PROBE)

    def test_a_containers_route_is_asked_of_the_game_as_a_hopper_asks_it(self):
        """A container's routed facts are the game's own answers, asked of
        the block entity the empty case loaded: whether it is a
        ``WorldlyContainer``, and for every item asked and every slot,
        ``canPlaceItem(slot, stack)`` and ``canTakeItem(hopper, slot,
        stack)`` with a hopper block entity as the taker -- the two calls
        ``HopperBlockEntity.canPlaceItemInContainer`` and
        ``canTakeItemFromContainer`` make before a ``WorldlyContainer``'s
        faces (javap, 26.3). A refusal settles a fact false, and a call that
        throws leaves it null with its reason kept, never false. Pinned
        because no answer shows where a fact came from: one the Java made up
        would read exactly as the game's."""
        self._in_order((
            'answer.addProperty("worldly", container instanceof WorldlyContainer);',
            'BlockState hopper = block("minecraft:hopper").defaultBlockState();',
            'Container taker = (Container) type("minecraft:hopper").create(BlockPos.ZERO, '
            'hopper);',
            "for (JsonElement id : items) {",
            "Item item = item(id.getAsString());",
            "for (int slot = 0; slot < container.getContainerSize(); slot++) {",
            "takes = asked(takes, () -> container.canPlaceItem(at, new ItemStack(item, 1)),",
            "gives = asked(gives, () -> container.canTakeItem(taker, at, "
            "new ItemStack(item, 1)),",
            'answer.addProperty("takes", takes);',
            'answer.addProperty("gives", gives);',
            "if (Boolean.FALSE.equals(sofar)) return sofar;",
            "return call.getAsBoolean() ? sofar : Boolean.FALSE;",
            'unanswered.add(what + ": " + said(thrown)); return null;',
            "BlockEntity first = roundTrip(state, empty, trip, problems, again);",
            "if (first instanceof Container container) {",
            'answer.addProperty("slots", container.getContainerSize());',
            "routed(container, items, answer);"))


# --------------------------------------------------------------------------
# A game written in the test
# --------------------------------------------------------------------------
#
# What follows answers the probe's requests in the shape the games' runs
# answer them, built from the corpus so that every gate holds on it: each
# case a fixed point, its save the kind's empty laid with what was given,
# each reading the static model's. It is test input, never the game's
# answer -- the games' answers are the vendored fixture's -- and each test
# below changes one answer and holds the gate that must name it.

_OLD, _NEW = 4903, 5023
_GAMES = (_game("26.2"), _game("26.3"))
_FURNACES = ("minecraft:furnace", "minecraft:smoker", "minecraft:blast_furnace")
_BREWING = "minecraft:brewing_stand"


def _block_empties() -> dict:
    """``{(kind, DataVersion): SNBT}``: each kind's empty block entity, less
    ``x``, ``y``, ``z``, shaped as the two games save one -- test input."""
    shapes = {
        "minecraft:beehive": '{bees:[],components:{},id:"%s"}',
        "minecraft:chiseled_bookshelf":
            '{Items:[],components:{},id:"%s",last_interacted_slot:-1}',
        "minecraft:comparator": '{OutputSignal:0,components:{},id:"%s"}',
        "minecraft:crafter": ('{Items:[],components:{},crafting_ticks_remaining:0,'
                              'disabled_slots:[I;],id:"%s",triggered:0}'),
        "minecraft:hopper": '{Items:[],TransferCooldown:-1,components:{},id:"%s"}',
    }
    furnace = {_OLD: ('{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,'
                      'cooking_total_time:0s,id:"%s",lit_time_remaining:0s,'
                      'lit_total_time:0s}'),
               _NEW: ('{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,'
                      'cooking_total_time:0,id:"%s",lit_time_remaining:0,'
                      'lit_total_time:0,speed_multiplier:1.0f}')}
    brewing = {_OLD: '{BrewTime:0s,Fuel:0b,Items:[],components:{},id:"%s"}',
               _NEW: ('{BrewTime:0,Fuel:0,Items:[],components:{},id:"%s",'
                      'speed_multiplier:1.0f,total_brew_time:400,total_fuel:20}')}
    table = {}
    for kind in contents.KINDS:
        for version in (_OLD, _NEW):
            if kind in _FURNACES:
                shape = furnace[version]
            elif kind == _BREWING:
                shape = brewing[version]
            elif kind in shapes:
                shape = shapes[kind]
            elif contents._SLOTS[kind] is not None:
                shape = '{Items:[],components:{},id:"%s"}'
            else:
                shape = '{components:{},id:"%s"}'
            table[(kind, version)] = shape % kind
    return table


_EMPTIES = _block_empties()
#: The block entity 26.3 makes fresh where it saves otherwise than the one
#: it reads -- test input.
_FRESH = {(_BREWING, _NEW): ('{BrewTime:0,Fuel:0,Items:[],components:{},'
                             'id:"minecraft:brewing_stand",speed_multiplier:1.0f,'
                             'total_brew_time:0,total_fuel:0}')}
_FRAME_EMPTY = ('{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:0b,'
                'ItemDropChance:1.0f,ItemRotation:0b,Motion:[0.0d,0.0d,0.0d],'
                'OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:"%s"}')
_CART_EMPTY = ('{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,'
               'Motion:[0.0d,0.0d,0.0d],PortalCooldown:0,Rotation:[0.0f,0.0f],'
               'fall_distance:0.0d,id:"%s"%s}')
#: Each entity kind's empty entity at 26.3, less its placement -- test input.
#: An animal's empty entity as the game written here saves one, less what
#: every one is written with (``contents._ALWAYS_INTENT``) -- its ``Age``
#: and ``CanPickUpLoot``, a chicken's ``EggLayTime`` and ``variant``, a
#: cow's ``variant``, a sheep's ``Color`` and ``Sheared`` -- as 26.4.1's
#: test server saved the chicken, the cow and the sheep: its ``Health``, a
#: chicken's ``IsChickenJockey`` and the ``sound_variant`` a chicken and a
#: cow hold -- test input.
_ANIMAL_EMPTY = ('{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},'
                 'DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:%s,HurtTime:0s,'
                 'InLove:0,Invulnerable:0b,%sLeftHanded:0b,Motion:[0.0d,0.0d,0.0d],'
                 'OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],'
                 'current_impulse_context_reset_grace_time:0,fall_distance:0.0d,'
                 'id:"%s"%s}')
_CLASSIC = ',sound_variant:"minecraft:classic"'
_ENTITY_EMPTIES = {
    "minecraft:item_frame": _FRAME_EMPTY % "minecraft:item_frame",
    "minecraft:glow_item_frame": _FRAME_EMPTY % "minecraft:glow_item_frame",
    "minecraft:minecart": _CART_EMPTY % ("minecraft:minecart", ""),
    "minecraft:chest_minecart": _CART_EMPTY % ("minecraft:chest_minecart", ",Items:[]"),
    "minecraft:hopper_minecart": _CART_EMPTY % ("minecraft:hopper_minecart",
                                                ",Enabled:1b,Items:[]"),
    "minecraft:painting": ('{Air:300s,Fire:0s,Invulnerable:0b,Motion:[0.0d,0.0d,0.0d],'
                           'OnGround:0b,PortalCooldown:0,fall_distance:0.0d,'
                           'id:"minecraft:painting"}'),
    "minecraft:villager": ('{AbsorptionAmount:0.0f,Age:0,AgeLocked:0b,Air:300s,'
                           'Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,'
                           'FoodLevel:0b,ForcedAge:0,Gossips:[],Health:20.0f,HurtTime:0s,'
                           'Inventory:[],Invulnerable:0b,LastGossipDecay:0L,'
                           'LastRestock:0L,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],'
                           'OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,'
                           'RestocksToday:0,VillagerDataFinalized:1b,Xp:0,attributes:[],'
                           'current_impulse_context_reset_grace_time:0,'
                           'fall_distance:0.0d,id:"minecraft:villager"}'),
    "minecraft:chicken": _ANIMAL_EMPTY % ("4.0f", "IsChickenJockey:0b,", "minecraft:chicken",
                                          _CLASSIC),
    "minecraft:cow": _ANIMAL_EMPTY % ("10.0f", "", "minecraft:cow", _CLASSIC),
    "minecraft:sheep": _ANIMAL_EMPTY % ("8.0f", "", "minecraft:sheep", ""),
}
_ORIGIN = (("x", TagInt(0)), ("y", TagInt(0)), ("z", TagInt(0)))
_CASES = {case.name: case for case in contents_cases.BLOCK_ENTITY_CASES}
_WITNESSES = {witness.name: witness for witness in contents_cases.WITNESSES}
_OCCUPANTS = {case.name: case for case in contents_cases.ENTITY_CASES}


def _routed(kind) -> tuple:
    """``(worldly, takes, gives)`` of a kind's block entity in the game
    written here: no container answers none -- test input."""
    if contents._SLOTS[kind] is None:
        return None, None, None
    if kind in _FURNACES or kind == _BREWING:
        return True, False, True
    if kind == "minecraft:chiseled_bookshelf":
        return False, False, True
    return False, True, True


def _laid(template: str, given, adds=()) -> str:
    """``template`` with ``given`` laid over it, then ``adds``, as text."""
    tag = parse_snbt(template)
    tag.update(given)
    tag.update(adds)
    return to_snbt(tag)


def _shown(witness, given):
    """``given`` with the witness's effect done to it, as the game shows it:
    the path dropped or set; kept, it is as it was."""
    verb, path, value = witness.effect
    if verb == "kept":
        return given
    *steps, last = path.split("/")
    parent = given
    for step in steps:
        parent = parent[int(step)] if isinstance(parent, list) else parent[step]
    if verb == "dropped":
        del parent[int(last) if isinstance(parent, list) else last]
    else:
        parent[last] = parse_snbt("{v:" + value + "}")["v"]
    return given


def _round_trip(name, once, signal, kind=_HOPPER):
    """A round trip as the Java answers one: saved, and saved again alike."""
    return {"name": name, "type": kind, "once": once, "twice": once, "problems": [],
            "problems_twice": [], "signal": signal, "error": None}


def _game_answer(request, game) -> dict:
    """What the game written here answers ``request`` with at ``game``."""
    version = game.data_version

    def saved(kind, given):
        return _laid(_EMPTIES[(kind, version)], given, _ORIGIN)

    kinds = []
    for entry in request["kinds"]:
        kind = entry["kind"]
        once = saved(kind, {"id": TagString(kind)})
        fresh = _laid(_FRESH.get((kind, version), _EMPTIES[(kind, version)]), {}, _ORIGIN)
        worldly, takes, gives = _routed(kind)
        kinds.append({"kind": kind, "registered": True, "blocks": [
            {"block": block, "present": True, "is_valid": True, "once": once,
             "twice": once, "problems": [], "problems_twice": [], "fresh": fresh,
             "fresh_type": kind, "slots": contents._SLOTS[kind], "worldly": worldly,
             "takes": takes, "gives": gives, "unanswered": [], "error": None}
            for block in entry["blocks"]]})
    cases = [_round_trip(entry["name"], saved(entry["kind"], parse_snbt(entry["given"])),
                   _CASES[entry["name"]].make().signal(), entry["kind"])
             for entry in request["cases"]]
    stacks = [{"name": entry["name"], "once": entry["given"],
               "max": item_registry.max_stack_size(
                   str(parse_snbt(entry["given"])["id"]), version), "error": None}
              for entry in request["stacks"]]
    held = sorted(item_registry.ITEM_IDS - (item_registry.lacks(version, "item")
                                            or frozenset()))
    plain = {"asked": len(held), "held": len(held), "faults": [],
             "maxima": {item: item_registry.max_stack_size(item, version) for item in held}}
    signals = []
    for entry in request["signals"]:
        full = min(99, item_registry.max_stack_size(entry["item"], version))
        laid, left = [], entry["total"]
        while left:
            laid.append([len(laid), min(full, left)])
            left -= laid[-1][1]
        signals.append({"name": entry["name"], "laid": laid, "full": full,
                        "signal": redstone.container_strength(
                            [(count, full) for _, count in laid],
                            contents._SLOTS[entry["kind"]]),
                        "error": None})
    witnesses = [_round_trip(entry["name"], saved(_HOPPER, _shown(
        _WITNESSES[entry["name"]], parse_snbt(entry["given"]))), 0)
        for entry in request["witnesses"]]
    givens = {entry["name"]: entry["given"] for entry in request["cases"]}
    fix = []
    for group in request["fix"]:
        turned = []
        for case in group["cases"]:
            stored = parse_snbt(case["stored"])
            stored["keepPacked"] = TagByte(0)
            kind = str(stored["id"])
            answer = _round_trip(case["name"], saved(kind, parse_snbt(givens[case["name"]])),
                           _CASES[case["name"]].make().signal(), kind)
            turned.append({"fixed": to_snbt(stored), **answer})
        fix.append({"from": group["from"], "to": version,
                    "context": '{dimension:"minecraft:overworld",generator:"minecraft:noise"}',
                    "cases": turned, "error": None})
    return {"game": game.game, "data_version": version,
            "bootstrap": {"pack": "fullResources", "tag_registries": 7, "tags": 608,
                          "lookup": "createWorldLookup", "component_sets": 146},
            "kinds": kinds, "cases": cases, "stacks": stacks, "plain_stacks": plain,
            "signals": signals, "witnesses": witnesses, "fix": fix}


_BENCH = "ab" * 32


def _entity_answers(cases, *, bench=_BENCH) -> dict:
    """The newest game's entity sweep, as :func:`probe.read_entities` reads
    it, answered by the game written here: a copy of its own, built once a
    process for the cases asked."""
    return json.loads(_entity_answers_text(json.dumps(cases), bench))


@functools.lru_cache(maxsize=None)
def _entity_answers_text(asked: str, bench: str) -> str:
    cases = json.loads(asked)
    answers = []
    for entry in cases:
        given = parse_snbt(entry["given"])
        witness = _WITNESSES.get(entry["name"])
        if witness is not None:
            given = _shown(witness, given)
        signal = 0 if witness is not None else _OCCUPANTS[entry["name"]].make().signal()
        once = _laid(_ENTITY_EMPTIES[str(given["id"])], given)
        answers.append({"name": entry["name"], "once": once, "twice": once, "saved": True,
                        "problems": [], "signal": signal, "error": None})
    return json.dumps({"game": "26.3", "data_version": _NEW, "protocol": 2, "bench": bench,
                       "answers": answers})


@functools.lru_cache(maxsize=None)
def _played_text() -> tuple:
    """The request, both games' answers and the entity answers of the game
    written here, as JSON text -- but each game's plain sweep, ``{version:
    maxima}``, which no test changes in place: built once a process, and
    read afresh by :func:`_played` for each test to change as it likes."""
    request = probe.corpus_request(_GAMES)
    old = _game_answer(request, _GAMES[0])
    fix = [probe.fix_group(_OLD, request, old)]
    new = _game_answer(dict(request, fix=fix), _GAMES[1])
    entities = _entity_answers(probe.entity_request())
    maxima = {}
    for version, answer in ((_OLD, old), (_NEW, new)):
        maxima[version] = answer["plain_stacks"].pop("maxima")
    return json.dumps({"request": request, "answers": {str(_OLD): old, str(_NEW): new},
                       "entities": entities}), maxima


def _played():
    """``(request, answers, entities)`` of the game written here, a copy of
    its own but for each plain sweep's ``maxima``, shared: a test changes
    those only in a copy it makes."""
    text, maxima = _played_text()
    played = json.loads(text)
    answers = {int(key): value for key, value in played["answers"].items()}
    for version, answer in answers.items():
        answer["plain_stacks"]["maxima"] = maxima[version]
    return played["request"], answers, played["entities"]


def _judged(request=None, answers=None, entities=None, *, committed=probe.Committed(None, ()),
            replace=(), skip=False):
    """``(faults, outputs, printed)`` of :func:`probe.judge` over the game
    written here, any part of it given in its place."""
    played = _played()
    request = played[0] if request is None else request
    answers = played[1] if answers is None else answers
    if entities is None and not skip:
        entities = played[2]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        faults, outputs = probe.judge(list(_GAMES), request, answers, entities,
                                      replace=replace, skip_entities=skip,
                                      committed=committed)
    return faults, outputs, out.getvalue()


@functools.lru_cache(maxsize=None)
def _composed_text() -> tuple:
    """The fixture and module text the game written here composes to, built
    once a process."""
    faults, outputs, _printed = _judged()
    assert faults == [], faults
    return tuple(text for _path, text in outputs)


def _document() -> dict:
    """The fixture document the game written here composes to, a copy of
    its own."""
    return json.loads(_composed_text()[0])


def _named(entries, name):
    return next(entry for entry in entries if entry["name"] == name)


# --------------------------------------------------------------------------
# The corpus asked
# --------------------------------------------------------------------------


class RequestTests(_Long):
    """The request every game is asked is the corpus's: every case by its
    name, on the block ``contents`` writes its kind on, given as the code
    writes it; every kind on every block holding it; every signal row."""

    @classmethod
    def setUpClass(cls):
        cls.request = probe.corpus_request(_GAMES)

    def test_every_block_entity_case_is_asked_as_the_corpus_gives_it(self):
        asked = {entry["name"]: entry for entry in self.request["cases"]}
        self.assertSequencesEqual(asked, [case.name
                                          for case in contents_cases.BLOCK_ENTITY_CASES])
        for case in contents_cases.BLOCK_ENTITY_CASES:
            with self.subTest(case=case.name):
                value = case.make()
                self.assertEqual(asked[case.name], {
                    "name": case.name, "kind": value.kind,
                    "block": contents._KIND_BLOCK[value.kind],
                    "given": to_snbt(contents_cases.given(case))})
        self.assertEqual(asked["hopper.rest"]["given"],
                         '{TransferCooldown:0,id:"minecraft:hopper"}')
        self.assertEqual(asked["empty.skull"]["block"], "minecraft:skeleton_skull")

    def test_every_kind_is_read_on_every_block_holding_it_and_asked_of_the_routed_items(self):
        kinds = {entry["kind"]: entry for entry in self.request["kinds"]}
        self.assertEqual(list(kinds), list(contents.KINDS))
        for kind, entry in kinds.items():
            with self.subTest(kind=kind):
                self.assertEqual(entry["items"], list(contents_cases.ROUTED_ITEMS))
                self.assertIn(contents._KIND_BLOCK[kind], entry["blocks"])
                self.assertEqual(entry["blocks"], sorted(entry["blocks"]))
                for block in entry["blocks"]:
                    self.assertEqual(block_facts.block_entity_of(block)[0], kind)
        self.assertEqual(len(kinds["minecraft:chest"]["blocks"]), 9)
        self.assertIn("minecraft:waxed_oxidized_copper_chest",
                      kinds["minecraft:chest"]["blocks"])
        self.assertIn("minecraft:bee_nest", kinds["minecraft:beehive"]["blocks"])
        self.assertIn("minecraft:player_wall_head", kinds["minecraft:skull"]["blocks"])
        self.assertIn("minecraft:shulker_box", contents_cases.ROUTED_ITEMS)

    def test_every_stack_witness_and_signal_row_is_asked(self):
        self.assertSequencesEqual(self.request["stacks"], [
            {"name": case.name, "given": case.make().canonical()}
            for case in contents_cases.STACK_CASES])
        self.assertSequencesEqual(self.request["witnesses"], [
            {"name": witness.name, "block": witness.block, "given": witness.given}
            for witness in contents_cases.WITNESSES if witness.section == "block_entity"])
        rows = contents_cases.signal_rows()
        self.assertSequencesEqual([(row["kind"], row["item"], row["total"])
                                   for row in self.request["signals"]], rows)
        self.assertEqual(self.request["signals"][1], {
            "name": "minecraft:hopper minecraft:iron_ingot 1", "kind": _HOPPER,
            "block": _HOPPER, "item": "minecraft:iron_ingot", "total": 1})
        self.assertEqual(self.request["fix"], [])

    def test_every_game_is_asked_alike(self):
        self.assertTrue(probe.corpus_request(_GAMES[:1]) == self.request,
                        "a game is asked otherwise than another")

    def test_the_entity_sweep_asks_every_entity_case_then_every_entity_witness(self):
        asked = probe.entity_request()
        names = [case.name for case in contents_cases.ENTITY_CASES]
        names += [witness.name for witness in contents_cases.WITNESSES
                  if witness.section == "entity"]
        self.assertSequencesEqual([entry["name"] for entry in asked], names)
        given = {entry["name"]: entry["given"] for entry in asked}
        self.assertEqual(given["frame.item"],
                         to_snbt(contents_cases.entity_given(_OCCUPANTS["frame.item"])))
        self.assertEqual(given["w.frame_rotation"], _WITNESSES["w.frame_rotation"].given)
        self.assertIn("Pos:[3.5d,64.0d,-4.5d]", given["cart.hopper_items"])
        self.assertIn("OnGround:1b", given["cart.hopper_items"])

    def test_every_entity_witness_stands_where_a_case_places_its_kind(self):
        """An entity witness is written by hand, and placed as a case of its
        kind is: every key of its kind's placement holds what one entity
        case's ``entity_given`` holds there, so what the game does with it
        is what it does with an entity ``contents`` places."""
        cases = [contents_cases.entity_given(case) for case in contents_cases.ENTITY_CASES]
        for witness in contents_cases.WITNESSES:
            if witness.section != "entity":
                continue
            with self.subTest(witness=witness.name):
                given = parse_snbt(witness.given)
                keys = contents._PLACEMENT[str(given["id"])]
                self.assertTrue(any(
                    str(case["id"]) == str(given["id"])
                    and all(to_snbt(case[key]) == to_snbt(given[key]) for key in keys)
                    for case in cases), witness.given)


# --------------------------------------------------------------------------
# The entity sweep
# --------------------------------------------------------------------------


class EntitySweepTests(_Long):
    """The entities asked in the newest game's test server through the
    harness, read back whole or refused."""

    def _ask(self, run, digests=None):
        calls = []

        def harness_run(cases, version, *, keep=False):
            calls.append((cases, version, keep))
            return run(cases)

        digests = iter(digests or [_BENCH, _BENCH])
        out = io.StringIO()
        with mock.patch.object(probe.game_harness, "run", harness_run), \
                mock.patch.object(probe, "bench_digest", lambda: next(digests)), \
                contextlib.redirect_stdout(out):
            found = probe.ask_entities(_game("26.3"))
        return found, calls

    @staticmethod
    def _ran(answers=None, faults=(), **header):
        def run(cases):
            result = {"protocol": 2, "id": probe.SWEEP_ID, "run": 1, "mode": "sweep",
                      "game": "26.3", "data_version": _NEW, "faults": [],
                      "answers": (_entity_answers(cases[0].cases)["answers"]
                                  if answers is None else answers(cases[0].cases))}
            result.update(header)
            return probe.game_harness.HarnessRun(
                returncode=0, seconds=4.0, workdir="unused",
                results={probe.SWEEP_ID: [result]}, faults=list(faults))
        return run

    def test_the_sweep_is_one_sweep_case_of_kind_entities_in_the_newest_game(self):
        found, calls = self._ask(self._ran())
        (cases, version, keep), = calls
        self.assertEqual(version, "26.3")
        self.assertFalse(keep)
        (sweep,) = cases
        self.assertIsInstance(sweep, probe.game_harness.SweepCase)
        self.assertEqual((sweep.id, sweep.kind, sweep.environment),
                         ("contents_entities", "entities", "heaton_voxel:contents"))
        self.assertSequencesEqual(sweep.cases, probe.entity_request())
        self.assertEqual((found["game"], found["data_version"], found["protocol"],
                          found["bench"]), ("26.3", _NEW, 2, _BENCH))
        self.assertEqual([answer["name"] for answer in found["answers"]],
                         [case["name"] for case in sweep.cases])

    def test_a_harness_fault_is_raised_in_its_words(self):
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(self._ran(faults=["contents_entities: 0 result files, expected 1"]))
        self.assertIn("26.3's test server: contents_entities: 0 result files",
                      str(caught.exception))

    def test_bench_java_changing_during_the_sweep_is_refused(self):
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(self._ran(), digests=[_BENCH, "cd" * 32])
        self.assertIn("Bench.java changed while the entity sweep was asked",
                      str(caught.exception))

    def test_an_answer_lacking_a_field_or_of_another_kind_is_refused(self):
        def lacking(cases):
            answers = _entity_answers(cases)["answers"]
            del answers[0]["saved"]
            return answers

        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(self._ran(lacking))
        self.assertIn("frame.empty.down: the Java and this reader disagree on its fields; "
                      "it lacks saved", str(caught.exception))

        def retyped(cases):
            answers = _entity_answers(cases)["answers"]
            answers[2]["signal"] = "0"
            return answers

        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(self._ran(retyped))
        self.assertIn("signal is a whole number or null", str(caught.exception))
        with self.assertRaises(probe.GameFailed) as caught:
            self._ask(self._ran(data_version="5023"))
        self.assertIn("data_version is a whole number", str(caught.exception))


# --------------------------------------------------------------------------
# The gates
# --------------------------------------------------------------------------


class GateTests(_Long):
    """Each gate names its fault on an answer changed from the game written
    here, and lets the unchanged game through: the gates are held to
    finding what they are for, never to the game's answers."""

    def assertFault(self, faults, *parts):
        """One of ``faults`` holds every one of ``parts``."""
        self.assertTrue(any(all(part in fault for part in parts) for fault in faults),
                        f"no fault holds {parts}: {faults}")

    def assertGate(self, faults, gate):
        """One of ``faults`` is gate ``gate``'s own, which each gate names
        first."""
        self.assertTrue(any(fault.startswith(f"C{gate}: ") for fault in faults),
                        f"no fault of C{gate}: {faults}")

    def test_the_game_written_here_passes_every_gate_and_composes_both_files(self):
        faults, outputs, printed = _judged()
        self.assertEqual(faults, [])
        self.assertEqual([path for path, _text in outputs],
                         [probe.FIXTURE_CONTENTS, probe.FACTS_OUT])
        self.assertIn("block entity cases: 82 at each game; carried from 4903: 82 of 82",
                      printed)
        self.assertIn("no committed fixture of these games", printed)

    def test_c1_a_run_naming_another_game_is_refused_before_anything_else(self):
        _request_, answers, _entities = _played()
        answers[_OLD]["game"] = "26.1"
        faults, outputs, _printed = _judged(answers=answers)
        self.assertEqual(outputs, [])
        self.assertEqual(faults, ["C1: the run asked of 26.2 (DataVersion 4903) names "
                                  "26.1 (DataVersion 4903)"])

    def test_c2_a_run_that_bound_no_component_or_tag_is_refused(self):
        _request_, answers, _entities = _played()
        answers[_OLD]["bootstrap"]["component_sets"] = 0
        answers[_NEW]["bootstrap"]["tags"] = 0
        faults = probe.binding_faults(_GAMES, answers)
        self.assertFault(faults, "C2: DataVersion 4903", "no item component set")
        self.assertFault(faults, "C2: DataVersion 5023", "no tag was bound")

    def test_c3_a_kind_its_blocks_and_their_slots_and_routes_are_held(self):
        request, answers, _entities = _played()
        chest = [entry["kind"] for entry in request["kinds"]].index("minecraft:chest")
        blocks = answers[_NEW]["kinds"][chest]["blocks"]
        blocks[1]["slots"] = 54
        blocks[2]["fresh_type"] = "minecraft:trapped_chest"
        blocks[3].update(takes=False)
        blocks[4].update(is_valid=False)
        blocks[5].update(takes=None)
        answers[_OLD]["kinds"][chest]["registered"] = False
        hopper = [entry["kind"] for entry in request["kinds"]].index(_HOPPER)
        answers[_OLD]["kinds"][hopper]["blocks"][0]["present"] = False
        faults = probe.kind_faults(_GAMES, request, answers)
        self.assertFault(faults, "C3: minecraft:hopper at DataVersion 4903: minecraft:hopper, "
                                 "the block contents writes the kind on, is no block the "
                                 "game has")
        where = "C3: minecraft:chest at DataVersion 5023 on minecraft:"
        self.assertFault(faults, where + "copper_chest", "has 54 slots, and block_facts "
                                                         "gives 27")
        self.assertFault(faults, where + "exposed_copper_chest",
                         "makes a minecraft:trapped_chest block entity fresh")
        self.assertFault(faults, where + "waxed_copper_chest", "does not take")
        self.assertFault(faults, where + "waxed_exposed_copper_chest",
                         "with 0 calls unanswered")
        self.assertFault(faults, "C3: minecraft:chest at DataVersion 5023: its blocks take "
                                 "part in a route otherwise")
        self.assertFault(faults, "C3: minecraft:chest at DataVersion 4903: the game has no "
                                 "such block entity type")

    def test_c3_a_fact_no_call_could_answer_stands_where_its_reason_is_kept(self):
        request, answers, _entities = _played()
        furnace = [entry["kind"] for entry in request["kinds"]].index("minecraft:furnace")
        block = answers[_OLD]["kinds"][furnace]["blocks"][0]
        block.update(unanswered=["takes slot 1 minecraft:iron_ingot: a level was read"])
        self.assertEqual(probe.kind_faults(_GAMES, request, answers), [])
        block.update(takes=None)
        self.assertEqual(probe.kind_faults(_GAMES, request, answers), [])

    def test_c4_an_empty_that_is_no_fixed_point_or_differs_by_block_is_refused(self):
        request, answers, _entities = _played()
        kinds = [entry["kind"] for entry in request["kinds"]]
        chest = answers[_OLD]["kinds"][kinds.index("minecraft:chest")]["blocks"]
        chest[1]["once"] = chest[1]["twice"] = _laid(chest[1]["once"],
                                                     {"lock": TagCompound()})
        chest[2]["fresh"] = _laid(chest[2]["fresh"], {"lock": TagCompound()})
        skull = answers[_NEW]["kinds"][kinds.index("minecraft:skull")]["blocks"]
        skull[0]["twice"] = skull[0]["once"].replace("components:{}", "components:{a:1}")
        bell = answers[_NEW]["kinds"][kinds.index("minecraft:bell")]["blocks"]
        bell[0]["problems"] = ["load bell: a problem"]
        hopper = answers[_NEW]["kinds"][kinds.index(_HOPPER)]["blocks"]
        hopper[0]["once"] = hopper[0]["twice"] = hopper[0]["once"].replace(
            "TransferCooldown:-1", "TransferCooldown:0").replace("x:0,", "")
        faults = probe.template_faults(_GAMES, request, answers)
        self.assertFault(faults, "C4: minecraft:chest at DataVersion 4903: its blocks give "
                                 "different empties", "lock:{}")
        self.assertFault(faults, "C4: minecraft:chest at DataVersion 4903: its blocks give "
                                 "different block entities made fresh",
                         chest[2]["block"], "lock:{}")
        self.assertFault(faults, "C4: minecraft:skull at DataVersion 5023 on "
                                 "minecraft:creeper_head", "comes back otherwise")
        self.assertFault(faults, "C4: minecraft:bell at DataVersion 5023 on minecraft:bell: "
                                 "the game reported load bell: a problem")
        self.assertFault(faults, "C4: minecraft:hopper at DataVersion 5023: the game's own "
                                 "TransferCooldown is 0, and contents takes -1 for it")
        self.assertFault(faults, "C4: minecraft:hopper at DataVersion 5023 on "
                                 "minecraft:hopper: the save stands otherwise than at x, y "
                                 "and z 0")

    def _cases(self, change):
        request, answers, _entities = _played()
        for version in (_OLD, _NEW):
            for answer in answers[version]["cases"]:
                change(version, answer)
        return probe.case_faults(_GAMES, answers,
                                 probe.read_templates(_GAMES, request, answers))

    def test_c5_a_key_dropped_or_retyped_is_named_with_its_path(self):
        def change(version, answer):
            if answer["name"] == "hopper.cooldown" and version == _NEW:
                answer["once"] = answer["twice"] = answer["once"].replace(
                    "TransferCooldown:8", "TransferCooldown:8s")
            if answer["name"] == "chest.spread" and version == _OLD:
                answer["once"] = answer["twice"] = answer["once"].replace(
                    ',{Slot:26b,count:1,id:"minecraft:water_bucket"}', "")

        faults = self._cases(change)
        self.assertFault(faults, "C5: hopper.cooldown at DataVersion 5023: TransferCooldown "
                                 "came back as 8s, given 8")
        self.assertFault(faults, "C5: chest.spread at DataVersion 4903: Items/2 was dropped")
        self.assertFault(faults, "C5: hopper.cooldown at DataVersion 5023: the save is not "
                                 "the game's own empty laid with what was given: "
                                 "TransferCooldown is 8s, not 8")

    def test_c5_a_position_missing_or_a_key_more_is_named(self):
        def change(version, answer):
            if answer["name"] == "barrel.one_stack" and version == _NEW:
                answer["once"] = answer["twice"] = answer["once"].replace(",y:0", "")
            if answer["name"] == "empty.bell" and version == _OLD:
                answer["once"] = answer["twice"] = _laid(answer["once"], {"w": TagInt(0)})

        faults = self._cases(change)
        self.assertFault(faults, "C5: barrel.one_stack at DataVersion 5023", "y is missing")
        self.assertFault(faults, "C5: empty.bell at DataVersion 4903", "w:0 is more")

    def test_c5_no_fixed_point_a_problem_or_a_reading_off_by_one_is_named(self):
        def change(version, answer):
            if version != _NEW:
                return
            if answer["name"] == "hopper.full":
                answer["twice"] = answer["twice"].replace("count:64", "count:63", 1)
            if answer["name"] == "furnace.loaded":
                answer["problems_twice"] = ["load Items[0]: Unknown registry key"]
            if answer["name"] == "hopper.sorter_2":
                answer["signal"] = 3
            if answer["name"] == "comparator.output_5":
                answer["type"] = "minecraft:hopper"

        faults = self._cases(change)
        self.assertFault(faults, "C5: hopper.full at DataVersion 5023: saved, loaded and "
                                 "saved again, it comes back otherwise")
        self.assertFault(faults, "C5: furnace.loaded at DataVersion 5023: the game reported "
                                 "load Items[0]: Unknown registry key")
        self.assertFault(faults, "C5: hopper.sorter_2 at DataVersion 5023: a comparator "
                                 "reads 3 of it, and contents' signal() gives 2")
        self.assertFault(faults, "C5: comparator.output_5 at DataVersion 5023: the game "
                                 "made a minecraft:hopper block entity of it")
        self.assertEqual(len(faults), 4, faults)

    def test_c5_text_the_library_writes_back_otherwise_is_refused(self):
        def change(version, answer):
            if answer["name"] == "hopper.one_stack" and version == _OLD:
                answer["once"] = answer["twice"] = answer["once"].replace(
                    "Items:[", "Items: [")

        self.assertTrue(any("heaton_voxel.snbt writes the game's" in fault
                            for fault in self._cases(change)))

    def test_c5_two_values_are_the_same_where_to_snbt_writes_them_alike(self):
        """What C5 compares by, ``probe._same``, says of every pair here
        what their ``to_snbt`` texts say: a float as the game stores it --
        a zero of either sign the one zero ``to_snbt`` writes, a float
        given past 32 bits the float it rounds to -- and a value of another
        type another value, down every compound and list. ``to_snbt`` is
        held to the game's own ``Tag.toString()`` by ``fixtures/snbt.json``."""
        def value(text):
            return parse_snbt("{v:" + text + "}")["v"]

        values = [value(text) for text in (
            "0.0f", "1.0f", "0.1f", "-0.5f", "0.0d", "1.0d", "0.1d", "0b", "1b", "1s", "1",
            "1L", '"1"', "[0.0f,1.0f]", "[0.0f,0.0f]", "[1.0f,0.0f]", "[I;1]", "[B;1B]",
            "{a:1b}", "{a:1b,b:0.0f}", "{a:1s,b:0.0f}", "{a:[{c:0.5d}]}", "{a:[{c:0.25d}]}")]
        values += [TagFloat(-0.0), TagDouble(-0.0), TagFloat(0.1), TagFloat(0.1000001),
                   TagList([TagFloat(-0.0), TagFloat(1.0)], TAG_FLOAT),
                   TagCompound(a=TagByte(1), b=TagFloat(-0.0))]
        texts = [to_snbt(one) for one in values]
        wrong = [(texts[i], repr(one), texts[j], repr(other))
                 for i, one in enumerate(values) for j, other in enumerate(values)
                 if probe._same(one, other) != (texts[i] == texts[j])]
        self.assertEqual(wrong, [])
        self.assertTrue(probe._same(TagFloat(-0.0), value("0.0f")))
        self.assertTrue(probe._same(TagFloat(0.1), value("0.1f")))
        self.assertFalse(probe._same(TagFloat(0.1000001), value("0.1f")))

    def test_c6_a_stack_its_most_and_the_plain_sweep_are_held_to_the_registry(self):
        _request_, answers, _entities = _played()
        _named(answers[_OLD]["stacks"], "stack.pearl")["max"] = 64
        _named(answers[_NEW]["stacks"], "stack.ingot")["once"] = \
            '{count:4,id:"minecraft:iron_ingot"}'
        swept = answers[_NEW]["plain_stacks"]
        swept["held"] -= 1
        swept["faults"] = ["minecraft:stick at 64 is written {count:63}"]
        swept["maxima"] = dict(swept["maxima"], **{"minecraft:stick": 16})
        gone = sorted(item_registry.ITEM_IDS - item_registry.lacks(_OLD, "item"))[0]
        del swept["maxima"][gone]
        older = answers[_OLD]["plain_stacks"]["maxima"] = dict(
            answers[_OLD]["plain_stacks"]["maxima"])
        lacked = sorted(item_registry.lacks(_OLD, "item"))[0]
        older[lacked] = 64
        faults = probe.stack_faults(_GAMES, answers)
        self.assertFault(faults, "C6: the newest game's items are not the item registry's: "
                                 f"[] more, [{gone!r}] lacking")
        self.assertFault(faults, "C6: stack.pearl at DataVersion 4903: a stack of "
                                 "minecraft:ender_pearl holds 64, and the item registry "
                                 "gives 16")
        self.assertFault(faults, "C6: stack.ingot at DataVersion 5023: the game writes it "
                                 "{count:4")
        self.assertFault(faults, "C6: the plain sweep at DataVersion 5023", "1656 of 1657",
                         "minecraft:stick at 64")
        self.assertFault(faults, "C6: the plain sweep at DataVersion 5023",
                         "minecraft:stick holds 16, the registry says 64")
        self.assertFault(faults, "C6: what DataVersion 4903 lacks", lacked)

    def test_c6_a_game_the_registry_was_not_read_at_is_refused(self):
        _request_, answers, _entities = _played()
        answers[4786] = answers.pop(_OLD)
        answers[4786]["data_version"] = 4786
        faults = probe.stack_faults((_game("26.1"), _GAMES[1]), answers)
        self.assertFault(faults, "C6: the plain sweep at DataVersion 4786: the item "
                                 "registry was not read at DataVersion 4786")

    def test_c7_a_reading_a_packing_or_a_least_total_off_is_named(self):
        request, answers, _entities = _played()
        rows = [(row["kind"], row["item"], row["total"]) for row in request["signals"]]
        at = rows.index((_HOPPER, "minecraft:iron_ingot", 23))
        answers[_NEW]["signals"][at]["signal"] = 3
        below = rows.index((_HOPPER, "minecraft:iron_ingot", 22))
        answers[_OLD]["signals"][below]["signal"] = 2
        laid = rows.index(("minecraft:chest", "minecraft:ender_pearl", 30))
        answers[_OLD]["signals"][laid]["laid"] = [[0, 30]]
        full = rows.index(("minecraft:furnace", "minecraft:water_bucket", 2))
        answers[_NEW]["signals"][full]["full"] = 16
        faults = probe.signal_faults(_GAMES, request, answers)
        self.assertFault(faults, "C7: minecraft:furnace minecraft:water_bucket 2 at "
                                 "DataVersion 5023: a slot takes 16 of the item, and the "
                                 "item registry gives 1")
        self.assertFault(faults, "C7: minecraft:hopper minecraft:iron_ingot 23 at "
                                 "DataVersion 5023: a comparator reads 3, and the static "
                                 "model 2")
        self.assertFault(faults, "C7: minecraft:hopper of minecraft:iron_ingot at "
                                 "DataVersion 4903: 23, the least total the model says "
                                 "reads 2", "22 reads 2")
        self.assertFault(faults, "C7: minecraft:chest minecraft:ender_pearl 30 at "
                                 "DataVersion 4903: the game laid [[0, 30]], not "
                                 "[[0, 16], [1, 14]]")

    def test_c8_a_fixer_mismatch_is_recorded_as_not_carried_and_refuses_nothing(self):
        _request_, answers, _entities = _played()
        fixed = _named(answers[_NEW]["fix"][0]["cases"], "empty.brewing_stand")
        fixed["once"] = fixed["twice"] = fixed["once"].replace("total_fuel:20",
                                                               "total_fuel:0")
        problem = _named(answers[_NEW]["fix"][0]["cases"], "hopper.cooldown")
        problem["problems"] = ["load: a problem"]
        faults, carried = probe.fix_faults(_GAMES, answers)
        self.assertEqual(faults, [])
        self.assertFalse(carried["empty.brewing_stand"][_OLD])
        self.assertFalse(carried["hopper.cooldown"][_OLD])
        self.assertTrue(carried["hopper.full"][_OLD])
        self.assertSequencesEqual(sorted(carried), sorted(_CASES))

    def test_c8_a_turned_save_that_is_no_fixed_point_is_refused(self):
        _request_, answers, _entities = _played()
        fixed = _named(answers[_NEW]["fix"][0]["cases"], "furnace.loaded")
        fixed["twice"] = fixed["twice"].replace("count:8", "count:7")
        broken = _named(answers[_NEW]["fix"][0]["cases"], "comparator.output_5")
        broken.update(once=None, twice=None, error="the game fails to load it")
        answers[_NEW]["fix"][0]["to"] = _OLD + 1
        faults, carried = probe.fix_faults(_GAMES, answers)
        self.assertFault(faults, "C8: the fixer turned DataVersion 4903 into 4904, not the "
                                 "newest game's 5023")
        self.assertFault(faults, "C8: furnace.loaded from DataVersion 4903", "comes back "
                                                                             "otherwise")
        self.assertFault(faults, "C8: comparator.output_5 from DataVersion 4903", "cannot "
                                                                                  "load")
        self.assertFalse(carried["furnace.loaded"][_OLD])

    def test_c8_a_case_the_older_game_saved_nothing_of_is_not_carried(self):
        _request_, answers, _entities = _played()
        group = answers[_NEW]["fix"][0]
        group["cases"] = [case for case in group["cases"] if case["name"] != "barrel.one_stack"]
        _faults, carried = probe.fix_faults(_GAMES, answers)
        self.assertFalse(carried["barrel.one_stack"][_OLD])

    def test_c9_an_entity_template_that_differs_by_case_is_refused(self):
        _request_, _answers, entities = _played()
        frame = _named(entities["answers"], "frame.empty.west")
        frame["once"] = frame["twice"] = frame["once"].replace("Invulnerable:0b",
                                                               "Invulnerable:1b")
        faults = probe.entity_faults(_GAMES[1], entities)
        self.assertFault(faults, "C9: the empty cases of minecraft:item_frame give "
                                 "different templates", "frame.empty.west")

    def test_c9_a_kinds_template_is_read_from_an_empty_case_whatever_comes_first(self):
        """What the fixture vendors as each entity kind's template is its
        empty cases' save less the placement, never a filled case's, in
        whatever order the corpus lists them."""
        _request_, _answers, entities = _played()
        filled_first = sorted(contents_cases.ENTITY_CASES,
                              key=lambda case: not case.make().intent())
        self.assertTrue(filled_first[0].make().intent())
        with mock.patch.object(contents_cases, "ENTITY_CASES", tuple(filled_first)):
            templates = probe.entity_templates(entities)
        self.assertEqual(templates, {kind: to_snbt(parse_snbt(text))
                                     for kind, text in _ENTITY_EMPTIES.items()})

    def test_c9_each_entity_case_is_held_as_a_block_entity_case_is(self):
        _request_, _answers, entities = _played()
        cart = _named(entities["answers"], "cart.hopper_items")
        cart["once"] = cart["twice"] = cart["once"].replace("OnGround:1b", "OnGround:0b")
        frame = _named(entities["answers"], "frame.named")
        frame["signal"] = 7
        unsaved = _named(entities["answers"], "cart.plain")
        unsaved["saved"] = False
        glow = _named(entities["answers"], "glow_frame.item")
        glow["problems"] = ["Item: Unknown registry key"]
        entities["data_version"] = 4903
        faults = probe.entity_faults(_GAMES[1], entities)
        self.assertFault(faults, "C9: cart.hopper_items at DataVersion 4903: OnGround came "
                                 "back as 0b, given 1b")
        self.assertFault(faults, "C9: frame.named", "reads 7 of it, and contents' signal() "
                                                    "gives 8")
        self.assertFault(faults, "C9: cart.plain", "the game saved nothing of it")
        self.assertFault(faults, "C9: glow_frame.item", "the game reported Item: Unknown "
                                                        "registry key")
        self.assertFault(faults, "C9: the entity sweep ran 26.3 (DataVersion 4903), not "
                                 "the newest game read")

    def test_c9_an_entity_default_or_a_carts_size_not_shown_is_refused(self):
        _request_, _answers, entities = _played()
        for answer in entities["answers"]:
            if answer["name"].startswith("frame.empty."):
                answer["once"] = answer["twice"] = answer["once"].replace(
                    "ItemRotation:0b", "ItemRotation:2b")
        entities["protocol"] = probe.game_harness.PROTOCOL - 1
        corpus = [case for case in contents_cases.ENTITY_CASES
                  if case.name not in ("cart.hopper_last_slot", "glow_frame.empty")]
        witnesses = [witness for witness in contents_cases.WITNESSES
                     if witness.name != "w.chest_cart_slot_past_size"]
        with mock.patch.object(contents_cases, "ENTITY_CASES", tuple(corpus)), \
                mock.patch.object(contents_cases, "WITNESSES", tuple(witnesses)):
            faults = probe.entity_faults(_GAMES[1], entities)
        self.assertFault(faults, "C9: minecraft:item_frame's own ItemRotation is 2b, and "
                                 "contents takes 0b for it")
        self.assertFault(faults, "C9: no entity case lays slot 4 of a "
                                 "minecraft:hopper_minecart")
        self.assertFault(faults, "C9: no witness lays slot 27 of a "
                                 "minecraft:chest_minecart")
        self.assertFault(faults, "C9: minecraft:glow_item_frame has no empty case answered")
        self.assertFault(faults, f"C9: the entity sweep answered in protocol "
                                 f"{probe.game_harness.PROTOCOL - 1}, not "
                                 f"{probe.game_harness.PROTOCOL}")

    def test_c10_a_witness_whose_effect_moved_names_what_it_backs(self):
        _request_, answers, entities = _played()
        key = _named(answers[_OLD]["witnesses"], "w.unknown_key")
        key["once"] = key["twice"] = _laid(key["once"], {"Bogus": TagByte(1)})
        stack = _named(answers[_NEW]["witnesses"], "w.overstack")
        stack["once"] = stack["once"].replace("count:64", "count:16")
        frame = _named(entities["answers"], "w.frame_count")
        frame["once"] = frame["once"].replace("count:1,", "count:5,")
        faults = probe.witness_faults(_GAMES, answers, entities)
        self.assertFault(faults, "C10: w.unknown_key at DataVersion 4903: the game no "
                                 "longer shows dropped Bogus: it saved 1b there",
                         "writes nothing unless every key given comes back")
        self.assertFault(faults, "C10: w.overstack at DataVersion 5023",
                         "kept Items/0/count 64", "is at most 16, not 64")
        self.assertFault(faults, "C10: w.frame_count at DataVersion 5023",
                         "an item frame holds one item, not 5")
        self.assertEqual(len(faults), 3, faults)
        self.assertEqual(probe.witness_faults(_GAMES, answers, None)[:2], faults[:2])

    def test_c10_an_effect_is_shown_only_against_what_was_given(self):
        """A witness shows its effect only where the game did it to what
        it was given: ``dropped`` a path it was given, ``kept`` the value
        given, and ``set`` a value it was not given -- so a witness whose
        effect needs nothing of the game is never read as shown."""
        given = parse_snbt("{a:{b:[1b,2b]},c:1b}")
        for effect, once, shown in (
                (("dropped", "a/b/1", None), "{a:{b:[1b]},c:1b}", True),
                (("dropped", "a/b/1", None), "{a:{b:[1b,2b]},c:1b}", False),
                (("dropped", "d", None), "{a:{b:[1b,2b]},c:1b}", False),
                (("kept", "c", "1b"), "{a:{b:[1b,2b]},c:1b}", True),
                (("kept", "c", "1b"), "{a:{b:[1b,2b]}}", False),
                (("kept", "c", "2b"), "{a:{b:[1b,2b]},c:2b}", False),
                (("set", "c", "2b"), "{a:{b:[1b,2b]},c:2b}", True),
                (("set", "d", "2b"), "{a:{b:[1b,2b]},c:1b,d:2b}", True),
                (("set", "c", "1b"), "{a:{b:[1b,2b]},c:1b}", False),
                (("set", "c", "2b"), "{a:{b:[1b,2b]},c:3b}", False)):
            with self.subTest(effect=effect, once=once):
                self.assertIs(probe._effect_shown(effect, given, parse_snbt(once)), shown)

    def test_a_gate_that_faults_composes_nothing(self):
        _request_, answers, _entities = _played()
        _named(answers[_NEW]["cases"], "hopper.rest")["signal"] = 1
        faults, outputs, printed = _judged(answers=answers)
        self.assertEqual(outputs, [])
        self.assertFault(faults, "C5: hopper.rest at DataVersion 5023")
        self.assertEqual(printed, "")

    def test_judge_runs_every_gate_and_one_fault_of_any_gives_no_file(self):
        """``judge`` runs every gate over what it is given: a change the
        tests above make for each of C2 to C10, all made at once, is named
        by each of those gates through ``judge``, so a gate it stopped
        running or ran over something else would be missed here, and
        nothing is composed of answers they fault -- among them a kind the
        older game read on no block, which has no template to compose. A
        C11 fault alone -- a committed signal row moved -- or a C12 fault
        alone -- a composed module lacking one entity template -- each found
        only once the files are composed, gives no file to write either."""
        request, answers, entities = _played()
        kinds = [entry["kind"] for entry in request["kinds"]]
        chest = kinds.index("minecraft:chest")
        rows = [(row["kind"], row["item"], row["total"]) for row in request["signals"]]
        answers[_OLD]["bootstrap"]["component_sets"] = 0
        answers[_NEW]["kinds"][chest]["blocks"][1]["slots"] = 54
        # No hopper read at 26.2 at all: composed, this would have no template.
        answers[_OLD]["kinds"][kinds.index(_HOPPER)]["blocks"][0]["present"] = False
        locked = answers[_OLD]["kinds"][chest]["blocks"][1]
        locked["once"] = locked["twice"] = _laid(locked["once"], {"lock": TagCompound()})
        _named(answers[_NEW]["cases"], "hopper.rest")["signal"] = 1
        _named(answers[_OLD]["stacks"], "stack.pearl")["max"] = 64
        answers[_NEW]["signals"][rows.index((_HOPPER, "minecraft:iron_ingot", 23))][
            "signal"] = 3
        fixed = _named(answers[_NEW]["fix"][0]["cases"], "furnace.loaded")
        fixed["twice"] = fixed["twice"].replace("count:8", "count:7")
        frame = _named(entities["answers"], "frame.empty.west")
        frame["once"] = frame["twice"] = frame["once"].replace("Invulnerable:0b",
                                                               "Invulnerable:1b")
        count = _named(entities["answers"], "w.frame_count")
        count["once"] = count["once"].replace("count:1,", "count:5,")
        faults, outputs, printed = _judged(request, answers, entities)
        self.assertEqual((outputs, printed), ([], ""))
        for gate in range(2, 11):
            with self.subTest(gate=gate):
                self.assertGate(faults, gate)
        document = _document()
        document["signals"][1] = "minecraft:hopper minecraft:iron_ingot 1 1 2"
        faults, outputs, printed = _judged(committed=probe.Committed(
            probe.compose_fixture(document), tuple(map(tuple, document["games"]))))
        self.assertEqual((outputs, printed), ([], ""))
        self.assertEqual(len(faults), 1, faults)
        self.assertGate(faults, 11)
        composed = probe.compose_facts
        line = "    ('minecraft:minecart', 5023): "

        def lacking(document):
            text = composed(document)
            self.assertIn("\n" + line, text)
            return "".join(kept for kept in text.splitlines(keepends=True)
                           if not kept.startswith(line))

        with mock.patch.object(probe, "compose_facts", lacking):
            faults, outputs, printed = _judged()
        self.assertEqual((outputs, printed), ([], ""))
        self.assertGate(faults, 12)
        self.assertFault(faults, "C12: cart.plain at DataVersion 5023: contents writes "
                                 "a refusal")

    def test_c12_a_composed_module_that_does_not_give_the_cases_back_is_refused(self):
        document = _document()
        fixture, facts = _composed_text()
        moved = facts.replace("'{Items:[],TransferCooldown:-1,components:{},"
                              "id:\"minecraft:hopper\"}'",
                              "'{Items:[],TransferCooldown:-1,id:\"minecraft:hopper\"}'")
        self.assertNotEqual(moved, facts)
        faults = probe.readback_faults(document, fixture, moved)
        self.assertFault(faults, "C12: hopper.one_stack at DataVersion 4903: contents writes")
        self.assertFault(faults, "C12: the composed contents_facts.empty('minecraft:hopper'")
        worded = facts.replace("_SLOTS: dict = {", "_WORDS = 'all good'\n_SLOTS: dict = {")
        self.assertFault(probe.readback_faults(document, fixture, worded),
                         "C12: the composed contents_facts.py says a barred word")
        self.assertFault(probe.readback_faults(document, fixture, "raise ValueError('no')"),
                         "C12: the composed contents_facts.py does not run: ValueError")
        self.assertFault(probe.readback_faults(document, fixture.replace('"format": 1',
                                                                         '"format": 2'),
                                               facts),
                         "C12: the composed fixture does not read back")

    def test_c12_every_table_and_constant_of_the_composed_module_is_read_back(self):
        """Each table and constant the composed module holds, changed in its
        text, is named: an entity template (each entity case written from
        it, and the template itself), a cart's slots, a container's slots,
        a fresh block entity, a ``carried``, the DataVersions read (each
        stack written at one no longer read), the newest game and the
        driver's digest."""
        document = _document()
        fixture, facts = _composed_text()
        frame = "    ('minecraft:item_frame', 5023): "
        moved = facts
        for old, new in (
                (frame + "'{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:0b,",
                 frame + "'{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:1b,"),
                ("    'minecraft:chest_minecart': 27,\n",
                 "    'minecraft:chest_minecart': 26,\n"),
                ("    'minecraft:barrel': 27,\n", "    'minecraft:barrel': 26,\n"),
                ("total_brew_time:0,total_fuel:0}',\n", "total_brew_time:0,total_fuel:1}',\n"),
                ("    ('minecraft:hopper', 4903): True,\n",
                 "    ('minecraft:hopper', 4903): False,\n"),
                ("PROBED_VERSIONS: tuple = (\n    4903,\n    5023,\n)\n",
                 "PROBED_VERSIONS: tuple = (\n    5023,\n)\n"),
                ("NEWEST = 5023\n", "NEWEST = 5024\n"),
                (f"BENCH = '{_BENCH}'\n", f"BENCH = '{'cd' * 32}'\n")):
            self.assertEqual(moved.count(old), 1, old)
            moved = moved.replace(old, new)
        faults = probe.readback_faults(document, fixture, moved)
        for words in (
                "C12: frame.item at DataVersion 5023: contents writes",
                "C12: the composed contents_facts answers minecraft:item_frame's template "
                "or slots otherwise than the fixture",
                "C12: the composed contents_facts answers minecraft:chest_minecart's "
                "template or slots otherwise than the fixture",
                "C12: the composed contents_facts gives minecraft:barrel 26 slots",
                "C12: the composed contents_facts.fresh('minecraft:brewing_stand', 5023) is",
                "C12: the composed contents_facts.carried('minecraft:hopper', 4903) is not "
                "what the cases say",
                "C12: the composed contents_facts.carried('minecraft:barrel', 5023) is not "
                "true",
                "C12: stack.ingot at DataVersion 4903: contents writes a refusal",
                "C12: the composed contents_facts.PROBED_VERSIONS is (5023,), not "
                "(4903, 5023)",
                "C12: the composed contents_facts.NEWEST is 5024, not 5023",
                f"C12: the composed contents_facts.BENCH is '{'cd' * 32}', not "
                f"'{_BENCH}'"):
            with self.subTest(words=words):
                self.assertFault(faults, words)


# --------------------------------------------------------------------------
# Composing
# --------------------------------------------------------------------------


class ComposeTests(_Long):
    """The fixture and the module composed from the answers: a function of
    them alone, answering what they hold, with no barred word."""

    def test_composing_twice_gives_the_same_texts(self):
        fixture, facts = _composed_text()
        document = _document()
        self.assertSameText(probe.compose_fixture(document), fixture)
        self.assertSameText(probe.compose_facts(document), facts)
        self.assertSameText(fixture, json.dumps(json.loads(fixture), indent=1,
                                                sort_keys=True) + "\n")

    def test_the_module_answers_what_the_answers_hold(self):
        module = probe.composed_facts(_composed_text()[1])
        self.assertEqual(module.GAMES, ((_OLD, "26.2"), (_NEW, "26.3")))
        self.assertEqual((module.PROBED_VERSIONS, module.NEWEST, module.ENTITY_VERSIONS,
                          module.BENCH), ((_OLD, _NEW), _NEW, (_NEW,), _BENCH))
        self.assertEqual(module.KINDS, contents.KINDS)
        self.assertEqual(module.ENTITY_KINDS, contents.ENTITY_KINDS)
        self.assertEqual(module.COMPONENTS, contents.COMPONENTS)
        for kind in contents.KINDS:
            for version in (_OLD, _NEW):
                self.assertEqual(to_snbt(module.empty(kind, version)),
                                 to_snbt(parse_snbt(_EMPTIES[(kind, version)])))
                self.assertTrue(module.carried(kind, version))
            self.assertEqual(module.container_slots(kind), contents._SLOTS[kind])
        self.assertEqual(to_snbt(module.fresh(_BREWING, _NEW)),
                         to_snbt(parse_snbt(_FRESH[(_BREWING, _NEW)])))
        self.assertIsNone(module.fresh(_BREWING, _OLD))
        self.assertIsNone(module.empty(_HOPPER, 4786))
        self.assertFalse(module.carried(_HOPPER, 4786))
        for kind, text in _ENTITY_EMPTIES.items():
            self.assertEqual(to_snbt(module.entity_empty(kind, _NEW)),
                             to_snbt(parse_snbt(text)))
        self.assertEqual(module.entity_slots("minecraft:chest_minecart"), 27)
        self.assertEqual(module.entity_slots("minecraft:hopper_minecart"), 5)
        self.assertIsNone(module.entity_slots("minecraft:item_frame"))
        self.assertIsNone(module.entity_empty("minecraft:item_frame", _OLD))
        copied = module.empty(_HOPPER, _NEW)
        copied["Items"].append(TagCompound())
        self.assertEqual(module.empty(_HOPPER, _NEW)["Items"], [])

    def test_a_kind_one_of_whose_cases_was_not_carried_is_not_carried(self):
        document = _document()
        document["block_entities"]["hopper.cooldown"]["carried"][str(_OLD)] = False
        module = probe.composed_facts(probe.compose_facts(document))
        self.assertFalse(module.carried(_HOPPER, _OLD))
        self.assertTrue(module.carried(_HOPPER, _NEW))
        self.assertTrue(module.carried("minecraft:chest", _OLD))

    def test_with_no_entity_read_the_module_reads_none(self):
        document = _document()
        document["entities"] = None
        module = probe.composed_facts(probe.compose_facts(document))
        self.assertEqual((module.ENTITY_VERSIONS, module.BENCH, module.ENTITY_KINDS),
                         ((), None, ()))
        self.assertIsNone(module.entity_empty("minecraft:item_frame", _NEW))

    def test_the_word_scan_finds_nothing_and_the_fixture_reads_back(self):
        from tests.test_machine_words import scan_source, unexcused
        fixture, facts = _composed_text()
        self.assertEqual(unexcused(scan_source(facts, path=probe.FACTS_PATH)), [])
        read = contents_cases.read_contents(text=fixture)
        self.assertEqual(read.games, ((_OLD, "26.2"), (_NEW, "26.3")))
        self.assertEqual(read.kinds[_HOPPER].routed[_NEW],
                         contents_cases.Routed(False, True, True))
        self.assertEqual(read.entities.bench, _BENCH)
        self.assertEqual(len(read.signals), len(contents_cases.signal_rows()))

    def test_the_fixture_holds_each_answer_less_what_a_paste_supplies(self):
        document = _document()
        rest = document["block_entities"]["hopper.rest"]
        self.assertEqual(rest["game"][str(_NEW)],
                         '{Items:[],TransferCooldown:0,components:{},id:"minecraft:hopper"}')
        self.assertEqual(rest["carried"], {str(_OLD): True})
        self.assertEqual(document["kinds"][_BREWING]["fresh"], {str(_NEW): to_snbt(
            _less_origin(_FRESH[(_BREWING, _NEW)]))})
        self.assertEqual(document["kinds"]["minecraft:furnace"]["routed"][str(_OLD)],
                         {"worldly": True, "takes": False, "gives": True})
        self.assertEqual(document["kinds"]["minecraft:bell"]["routed"], {})
        self.assertEqual(document["signals"][1], "minecraft:hopper minecraft:iron_ingot 1 1 1")
        self.assertEqual(document["entities"]["kinds"]["minecraft:hopper_minecart"],
                         {"slots": 5, "empty": to_snbt(parse_snbt(
                             _ENTITY_EMPTIES["minecraft:hopper_minecart"]))})
        cart = document["entities"]["cases"]["cart.hopper_items"]
        self.assertEqual((cart["cell"], cart["on"], cart["uuid"], cart["signal"]),
                         ([3, 64, -5], None, [5, 6, 7, 8], 3))


def _less_origin(text):
    tag = parse_snbt(text)
    for key in ("x", "y", "z"):
        tag.pop(key, None)
    return tag


class FixtureReadTests(_Long):
    """``contents_cases.read_contents`` reads the composed fixture back,
    memoized by its bytes, and refuses what it could only half read."""

    def _refused(self, change) -> str:
        document = _document()
        change(document)
        with self.assertRaises(NBTError) as caught:
            contents_cases.read_contents(text=probe.compose_fixture(document))
        return str(caught.exception)

    def test_the_composed_fixture_reads_back_once_a_content(self):
        fixture = _composed_text()[0]
        read = contents_cases.read_contents(text=fixture)
        self.assertIs(contents_cases.read_contents(text=fixture), read)
        self.assertEqual(read.plain_stacks[_NEW], contents_cases.PlainStacks(1657, 1657))
        self.assertEqual(read.block_entities["hopper.rest"].carried, {_OLD: True})
        self.assertEqual(read.signals[1], contents_cases.SignalRow(
            _HOPPER, "minecraft:iron_ingot", 1, (1, 1)))
        self.assertEqual(read.witnesses["w.unknown_key"].effect, ("dropped", "Bogus", None))
        cart = read.entities.cases["cart.hopper_items"]
        self.assertEqual((cart.cell, cart.on, cart.uuid), ((3, 64, -5), None, (5, 6, 7, 8)))
        self.assertEqual(read.kinds[_HOPPER].blocks[_OLD], (_HOPPER,))
        with self.assertRaises(TypeError):
            read.kinds[_HOPPER].empty[_OLD] = "{}"

    def test_a_fixture_with_no_entity_read_lacks_the_entity_witnesses(self):
        def change(document):
            document["entities"] = None
            for witness in contents_cases.WITNESSES:
                if witness.section == "entity":
                    del document["witnesses"][witness.name]

        document = _document()
        change(document)
        read = contents_cases.read_contents(text=probe.compose_fixture(document))
        self.assertIsNone(read.entities)
        self.assertIn("lacks w.frame_count",
                      self._refused(lambda doc: doc["witnesses"].pop("w.frame_count")))

    def test_what_it_could_only_half_read_is_refused_by_name(self):
        def games(document):
            document["games"][1] = [_NEW, "26.2"]

        def case(document):
            document["block_entities"]["hopper.gone"] = document["block_entities"].pop(
                "hopper.full")

        def text(document):
            document["stacks"]["stack.sword"]["game"][str(_OLD)] = "{count:1,"

        def written(document):
            document["kinds"][_HOPPER]["empty"][str(_NEW)] = "{ id:\"minecraft:hopper\"}"

        def row(document):
            document["signals"][3] = "minecraft:hopper minecraft:iron_ingot 23 2"

        def renamed(section, old, new):
            def change(document):
                held = document[section] if section != "entities" \
                    else document["entities"]["cases"]
                held[new] = held.pop(old)
            return change

        def moved(name, **values):
            return lambda document: document["witnesses"][name].update(values)

        for change, words in (
                (renamed("stacks", "stack.sword", "stack.gone"),
                 "stack.gone: no stack case the corpus names"),
                (renamed("entities", "frame.item", "frame.gone"),
                 "frame.gone: no entity case the corpus names"),
                (lambda document: document["entities"]["kinds"].pop("minecraft:minecart"),
                 "kinds lacks minecraft:minecart, which the corpus names"),
                (lambda document: document["entities"]["kinds"].update(
                    {"minecraft:no_such_entity":
                     document["entities"]["kinds"]["minecraft:minecart"]}),
                 "minecraft:no_such_entity: no entity kind the corpus names"),
                (moved("w.overstack", block="minecraft:chest"),
                 "w.overstack is of the section 'block_entity' on 'minecraft:chest', not as "
                 "the corpus names it"),
                (moved("w.frame_count", section="block_entity"),
                 "w.frame_count is of the section 'block_entity' on None, not as the corpus "
                 "names it"),
                (lambda document: document["block_entities"]["hopper.full"].update(
                    carried={}), "hopper.full's carried answers [], not [4903]"),
                (lambda document: document.update(format=2), "format 2"),
                (games, "lists a game twice"),
                (case, "hopper.gone: no block entity case the corpus names"),
                (lambda document: document["kinds"].pop("minecraft:bell"),
                 "lacks minecraft:bell"),
                (text, "stack.sword's game at 4903 does not parse as SNBT"),
                (written, "is not written as the game writes it"),
                (row, "the signal row 'minecraft:hopper minecraft:iron_ingot 23 2'"),
                (lambda document: document["kinds"]["minecraft:bell"]["routed"].update(
                    {"4903": {"gives": True, "takes": True, "worldly": False}}),
                 "minecraft:bell holds no items"),
                (lambda document: document["block_entities"]["hopper.full"].update(
                    signal={"4903": 15}), "hopper.full's signal answers [4903]")):
            with self.subTest(words=words):
                self.assertIn(words, self._refused(change))


# --------------------------------------------------------------------------
# Stability
# --------------------------------------------------------------------------


class StabilityTests(_Long):
    """C11: for the same games, every committed section comes out as it
    stands, but the driver's digest and the cases ``--replace`` names."""

    def _committed(self, change=None, games=None):
        document = _document()
        if change is not None:
            change(document)
        text = probe.compose_fixture(document)
        return probe.Committed(text, tuple(map(tuple, document["games"]))
                               if games is None else games)

    @staticmethod
    def _held(change, replace=()):
        """C11's faults for this run's document against a committed one
        ``change`` changed, and the run's summary beside it."""
        old = _document()
        change(old)
        new = _document()
        return (probe.stability_faults(old, new, replace=replace),
                "\n".join(probe.summary(new, old)))

    def test_the_same_answers_hold_and_say_so(self):
        faults, outputs, printed = _judged(committed=self._committed())
        self.assertEqual(faults, [])
        self.assertIn("every committed answer as it stood", printed)
        for (_path, text), composed in zip(outputs, _composed_text(), strict=True):
            self.assertSameText(text, composed)

    def test_a_committed_template_moved_is_refused_and_replace_cannot_take_it(self):
        def change(document):
            document["kinds"][_HOPPER]["empty"][str(_OLD)] = "{}"
            document["entities"]["kinds"]["minecraft:item_frame"]["empty"] = "{}"

        faults, _summary = self._held(change, replace=(_HOPPER, "minecraft:item_frame"))
        self.assertEqual(faults, [
            "C11: --replace minecraft:hopper names no committed case of these games",
            "C11: --replace minecraft:item_frame names no committed case of these games",
            "C11: entities kind minecraft:item_frame moved for the same games (empty)",
            "C11: kinds minecraft:hopper moved for the same games (empty)"])

    def test_a_committed_case_moved_is_refused_unless_replace_names_it(self):
        def change(document):
            document["block_entities"]["hopper.full"]["signal"][str(_NEW)] = 14
            document["entities"]["cases"]["frame.item"]["game"] = "{}"

        faults, _summary = self._held(change)
        self.assertEqual(faults, ["C11: block_entities hopper.full moved for the same games "
                                  "(signal)",
                                  "C11: entities case frame.item moved for the same games "
                                  "(game)"])
        faults, summary = self._held(change, replace=("hopper.full", "frame.item"))
        self.assertEqual(faults, [])
        self.assertIn("answers replaced: hopper.full, frame.item", summary)

    def test_a_signal_row_or_a_witness_answer_moved_is_refused_whatever_replace_says(self):
        def change(document):
            document["signals"][1] = "minecraft:hopper minecraft:iron_ingot 1 1 2"
            document["witnesses"]["w.overstack"]["game"][str(_OLD)] = "{}"

        faults, _summary = self._held(change, replace=("w.overstack",))
        self.assertEqual(faults, [
            "C11: --replace w.overstack names no committed case of these games",
            "C11: the signal row minecraft:hopper minecraft:iron_ingot 1 moved for the same "
            "games: committed 'minecraft:hopper minecraft:iron_ingot 1 1 2', now "
            "'minecraft:hopper minecraft:iron_ingot 1 1 1'",
            "C11: witnesses w.overstack moved for the same games (game)"])

    def test_a_case_or_kind_added_is_taken_and_one_dropped_is_refused(self):
        def change(document):
            del document["kinds"]["minecraft:bell"]
            del document["block_entities"]["empty.bell"]
            del document["entities"]["cases"]["cart.plain"]
            document["stacks"]["stack.gone"] = document["stacks"]["stack.ingot"]
            document["signals"].append("minecraft:hopper minecraft:stick 1 1 1")

        faults, _summary = self._held(change)
        self.assertEqual(faults, [
            "C11: the signal row minecraft:hopper minecraft:stick 1 moved for the same "
            "games: committed 'minecraft:hopper minecraft:stick 1 1 1', now None",
            "C11: stacks stack.gone is committed, and this run answers none"])

    def test_a_section_or_a_header_moved_is_refused(self):
        def change(document):
            document["bootstrap"][str(_OLD)]["tags"] = 551
            document["plain_stacks"][str(_NEW)]["asked"] = 1656
            document["entities"]["protocol"] = 1

        faults, _summary = self._held(change)
        self.assertEqual(len(faults), 3, faults)
        self.assertTrue(faults[0].startswith("C11: bootstrap moved for the same games"))
        self.assertIn("C11: the entities' protocol moved for the same games: 1, now 2",
                      faults)
        self.assertTrue(faults[2].startswith("C11: plain_stacks moved for the same games"))

    def test_the_drivers_digest_alone_moved_is_taken(self):
        """A rerun after a change to ``tools/gametest/Bench.java``, for the
        same games, holds every answer and takes the entities' ``bench``,
        which ``main`` then writes (``MainTests``)."""
        def change(document):
            document["entities"]["bench"] = "cd" * 32

        faults, summary = self._held(change)
        self.assertEqual(faults, [])
        self.assertIn(f"the driver's digest moved: {'cd' * 32} to {_BENCH}", summary)
        self.assertIn("every committed answer as it stood", summary)

    def test_another_game_holds_nothing(self):
        def change(document):
            document["games"][0] = [4786, "26.1"]
            document["kinds"][_HOPPER]["empty"][str(_OLD)] = "{}"

        faults, summary = self._held(change)
        self.assertEqual(faults, [])
        self.assertIn("no committed fixture of these games", summary)

    def test_replace_with_no_committed_fixture_of_these_games_names_nothing(self):
        """``--replace`` names a committed case of the games this run reads:
        where no committed fixture names them -- a first run, or a new
        game's -- every name it gives is refused, rather than looking
        honored."""
        def change(document):
            document["games"][0] = [4786, "26.1"]

        unknown = ["C11: --replace hopper.full names no committed case of these games",
                   "C11: --replace stack.ingot names no committed case of these games"]
        self.assertEqual(self._held(change, replace=("stack.ingot", "hopper.full"))[0],
                         unknown)
        self.assertEqual(probe.stability_faults(None, _document(),
                                                replace=("hopper.full", "stack.ingot")),
                         unknown)
        self.assertEqual(probe.stability_faults(None, _document()), [])

    def test_a_missing_or_unreadable_committed_fixture_of_these_games_is_refused(self):
        games = ((_OLD, "26.2"), (_NEW, "26.3"))
        read = probe.committed_document
        document, faults = read(probe.Committed(None, games), _GAMES)
        self.assertIsNone(document)
        self.assertTrue(faults[0].startswith("C11: contents_facts.py names the games this "
                                             "run reads, and fixtures/contents.json is "
                                             "missing"), faults)
        for broken in ("{", "[]", '{"games": 3}'):
            with self.subTest(broken=broken):
                document, faults = read(probe.Committed(broken, games), _GAMES)
                self.assertIsNone(document)
                self.assertTrue(faults[0].startswith("C11: the committed "
                                                     "fixtures/contents.json"), faults)
                self.assertIn("git show HEAD:fixtures/contents.json", faults[0])
        self.assertEqual(read(probe.Committed(None, ((4786, "26.1"), (_NEW, "26.3"))),
                              _GAMES), (None, []))
        self.assertEqual(read(probe.Committed(None, ()), _GAMES), (None, []))
        faults, outputs, _printed = _judged(committed=probe.Committed(None, games))
        self.assertEqual(outputs, [])
        self.assertTrue(faults[0].startswith("C11: contents_facts.py names"), faults)

    def test_a_committed_fixture_not_shaped_as_one_is_refused_whatever_its_games(self):
        """A committed fixture lacking a section, holding one more, or
        holding one of another JSON type is no fixture: C11 could hold
        nothing of what it lacks, and git has the one written. Refused
        whatever games it names, as a fixture that does not parse is; the
        entries inside its sections are C11's to hold, since a case the
        corpus has added since is no fault."""
        self.assertEqual(sorted(probe.SECTION_TYPES), sorted(contents_cases.TOP))
        self.assertEqual(probe.committed_document(self._committed(), _GAMES),
                         (_document(), []))

        def other_games(document):
            document["games"][0] = [4786, "26.1"]
            del document["signals"]

        for change, why in (
                (lambda document: [document.pop(key) for key in ("signals", "witnesses")],
                 "it lacks signals, witnesses"),
                (other_games, "it lacks signals"),
                (lambda document: document.update(more={}), "it also holds more"),
                (lambda document: document.update(signals={}),
                 "its signals is not a list"),
                (lambda document: document.update(entities=[], kinds=None),
                 "its entities is not a mapping or null; its kinds is not a mapping"),
                (lambda document: document.update(format=True),
                 "its format is not a whole number")):
            with self.subTest(why=why):
                committed = self._committed(change, games=((_OLD, "26.2"), (_NEW, "26.3")))
                self.assertEqual(probe.committed_document(committed, _GAMES), (None, [
                    f"C11: the committed fixtures/contents.json is no fixture ({why}): "
                    f"restore it as git has it (git show HEAD:fixtures/contents.json)"]))

    def test_a_committed_file_that_is_not_utf8_is_refused_naming_it(self):
        """A committed fixture or ``contents_facts.py`` holding a byte that
        is not UTF-8 is read as no text: a C11 fault names the file, the
        byte where the decoder stopped and git's copy to restore, and
        nothing of either file is held. Read with the byte replaced, one
        byte inside a stack's answer read as that answer moved for the same
        games, and one inside ``contents_facts.py``'s ``GAMES``, beside a
        missing fixture, as a module naming no games, so the run wrote a
        fixture nothing held. The pair as composed, read from disk as
        ``judge`` reads it, reads whole."""
        fixture, facts = (text.encode("utf-8") for text in _composed_text())
        work = tempfile.mkdtemp(prefix="probe-contents-")
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        fixture_path = os.path.join(work, "contents.json")
        facts_path = os.path.join(work, "contents_facts.py")

        def read(fixture_bytes, facts_bytes):
            """``committed_files()`` over the two, None being no file."""
            for path, data in ((fixture_path, fixture_bytes), (facts_path, facts_bytes)):
                if os.path.exists(path):
                    os.remove(path)
                if data is not None:
                    with open(path, "wb") as handle:
                        handle.write(data)
            with mock.patch.object(probe, "FIXTURE_CONTENTS", fixture_path), \
                    mock.patch.object(probe, "FACTS_OUT", facts_path):
                return probe.committed_files()

        def broken(data, at):
            """``data`` with its byte at ``at`` made 0xff, which no UTF-8
            text holds, and the decoder's own words for it."""
            data = data[:at] + b"\xff" + data[at + 1:]
            try:
                data.decode("utf-8")
            except UnicodeDecodeError as error:
                return data, str(error)
            raise AssertionError("0xff decoded as UTF-8")

        games = ((_OLD, "26.2"), (_NEW, "26.3"))
        whole = read(fixture, facts)
        self.assertSameText(whole.fixture, fixture.decode("utf-8"))
        self.assertEqual((whole.games, whole.unread), (games, ()))
        bad_fixture, why = broken(fixture,
                                  fixture.index(b"minecraft:", fixture.index(b'"stacks"')))
        fixture_fault = (f"C11: the committed fixtures/contents.json is not UTF-8 ({why}): "
                         f"restore it as git has it (git show HEAD:fixtures/contents.json)")
        bad_facts, why = broken(facts, facts.index(b"(4903, '26.2')",
                                                   facts.index(b"GAMES: tuple = (")) + 1)
        facts_fault = (f"C11: the committed heaton_voxel/craft/contents_facts.py is not "
                       f"UTF-8 ({why}): restore it as git has it "
                       f"(git show HEAD:heaton_voxel/craft/contents_facts.py)")
        for given, games_read, unread in (
                ((bad_fixture, facts), games, (fixture_fault,)),
                ((None, bad_facts), (), (facts_fault,)),
                ((bad_fixture, bad_facts), (), (fixture_fault, facts_fault))):
            with self.subTest(unread=unread):
                committed = read(*given)
                self.assertEqual(committed, probe.Committed(None, games_read, unread))
                self.assertEqual(probe.committed_document(committed, _GAMES),
                                 (None, list(unread)))
                faults, outputs, _printed = _judged(committed=committed)
                self.assertEqual((faults, outputs), (list(unread), []))

    def test_skip_entities_keeps_the_committed_entity_answers_as_they_stand(self):
        committed = self._committed()
        faults, outputs, printed = _judged(committed=committed, skip=True)
        self.assertEqual(faults, [])
        self.assertIn("--skip-entities: the entity answers kept as committed", printed)
        self.assertSameText(outputs[0][1], committed.fixture)
        faults, outputs, _printed = _judged(committed=probe.Committed(None, ()), skip=True)
        self.assertEqual(faults, [])
        document = json.loads(outputs[0][1])
        self.assertIsNone(document["entities"])
        self.assertEqual(sorted(document["witnesses"]),
                         sorted(witness.name for witness in contents_cases.WITNESSES
                                if witness.section == "block_entity"))
        self.assertIn("ENTITY_VERSIONS: tuple = ()", outputs[1][1])

    def test_the_committed_games_are_read_from_the_module_without_running_it(self):
        self.assertEqual(probe.facts_games(_composed_text()[1]),
                         ((_OLD, "26.2"), (_NEW, "26.3")))
        with open(probe.FACTS_OUT, encoding="utf-8") as handle:
            self.assertIsInstance(probe.facts_games(handle.read()), tuple)
        self.assertEqual(probe.facts_games("GAMES: tuple = ()\n"), ())
        self.assertEqual(probe.facts_games(None), ())
        self.assertEqual(probe.facts_games("GAMES = (\n"), ())
        self.assertEqual(probe.facts_games("GAMES = make()\n"), ())


# --------------------------------------------------------------------------
# The command line, run through
# --------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
