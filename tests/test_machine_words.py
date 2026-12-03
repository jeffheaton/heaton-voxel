"""D7, held by a scan: silence is never approval, and only a verdict may say
a machine ran.

``Audit.clean`` meant "nothing found", and a reader took it for "nothing
wrong". The machine program keeps the two apart in what it prints: a static
report says what it read and what it did not judge, and only the game's
verdict, quoted, may say that a machine ran or that it works. This file
holds that to the program's own text.

**What is read** -- messages and reprs, never identifiers or docs:

* every string constant and every literal part of an f-string that holds
  whitespace, but a docstring (the first statement of a module, class or
  function);
* every string constant and f-string part, whitespace or not, inside a
  function named ``__repr__``, ``__str__``, ``__format__``, ``describe``,
  ``report``, ``text``, ``summary`` or ``explain``;
* the field names of a ``NamedTuple`` class or a ``@dataclass``, an
  underscore read as a space, since their reprs print them.

**The words** are :data:`SILENCE` and :data:`CLAIMS`, case-insensitive and
whole: ``unsafe`` and ``untested`` are other words, and a word after a
``.`` or a ``/``, or before a ``.`` and a letter, is a path or an
attribute (``proven.py``, ``Audit.clean``), never a claim. A hyphen is no
part of a word, so ``re-verified`` is barred with ``verified``.

**The files** (:func:`scanned_files`): every module under
``craft/build/machines/``, ``proven.py`` included -- whose composed text
``tools/probe_machines.py`` holds to :func:`scan_source` before it writes
one, so a barred word in a vendored ``failed`` line stops the run that
would have written it; ``craft/redstone.py``, ``craft/_plan.py`` and the
plan-entry reader split out of it, ``craft/_plan_entry.py``,
``craft/render.py``, ``contents.py``, ``item_registry.py``,
``iteminfo.py``, ``contents_facts.py`` and ``motion.py``; the
examples that print the static reports and the machines' results, and
``tools/bench_machine.py``, which prints what the bench read beside what
the game did, whole; and of the two Builder files only the
definitions the machine program adds or changes there, each of which must
still be found where it is named, so D7 reaches the program's text without
becoming the Builder's rule and a definition moved out of its scope fails
by name rather than going unread. A listed file that does not exist yet is
not scanned.

:data:`QUOTES_A_VERDICT` lets one module use one claim word, because its
text is built from a verdict it read; an entry whose module exists and no
longer uses the word is stale.

The tool imports this module as ``tests.test_machine_words``: its
:func:`scan_source` and :func:`unexcused` are the gate's own scanner, and
:func:`barred_words` the one it reads the composed table's names with.
"""

from __future__ import annotations

import ast
import os
import re
import unittest
from typing import NamedTuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Approval by silence: what a report says when it found nothing.
SILENCE = ("clean", "ok", "okay", "safe", "fine", "healthy", "correct",
           "correctly", "valid", "all good", "looks good", "no problems",
           "no issues", "nothing wrong")

#: The claims only a verdict may make.
CLAIMS = ("proven", "proved", "verified", "validated", "guaranteed",
          "confirmed", "tested", "works", "worked", "working", "succeeded",
          "succeeds", "ran")

BARRED = SILENCE + CLAIMS

#: Functions whose every string is what a reader sees.
REPORTERS = frozenset({"__repr__", "__str__", "__format__", "describe",
                       "report", "text", "summary", "explain"})

#: ``{(path, word): reason}``: a module whose text quotes a verdict it read
#: may use one claim word.
QUOTES_A_VERDICT = {
    ("heaton_voxel/craft/build/machines/proof.py", "ran"):
        "a proof's words quote the verdict it read: the game ran this "
        "exact layout, at this turn and hand",
}

#: The machine program's modules, read whole.
MACHINES = "heaton_voxel/craft/build/machines"

#: The program's other files, read whole once they exist. ``_plan_entry.py``
#: is the plan-entry reader split out of ``_plan.py``, which the scan read
#: whole before the split.
WHOLE = ("heaton_voxel/craft/redstone.py", "heaton_voxel/craft/_plan.py",
         "heaton_voxel/craft/_plan_entry.py",
         "heaton_voxel/craft/render.py", "heaton_voxel/craft/motion.py",
         "heaton_voxel/craft/contents.py", "heaton_voxel/craft/item_registry.py",
         "heaton_voxel/craft/iteminfo.py",
         "heaton_voxel/craft/contents_facts.py", "examples/lamp_switch.py",
         "examples/circuits.py", "examples/redstone_rest.py",
         "examples/hopper_run.py", "tools/bench_machine.py",
         "examples/retractable_bridge.py", "examples/item_sorter.py",
         "examples/piston_door.py", "examples/night_lights.py",
         "examples/switched_lights.py", "examples/repeater_clock.py",
         "examples/hopper_clock.py", "examples/daylight_clock.py",
         "examples/hatch_entrance.py", "examples/hidden_door.py",
         "examples/piston_door_3x3.py", "examples/combination_lock.py",
         "examples/smelter_array.py", "examples/cane_farm.py",
         "examples/gourd_farm.py", "examples/flying_machine.py",
         "examples/seven_segment.py")

#: The program's text inside files it does not own: only these definitions
#: are read, a method as ``Class.method`` and a module-level helper by its
#: bare name -- ``_verdict_source`` spells what a machine result calls a
#: verdict table handed to ``Builder(verdicts=)``, and ``Builder.verdicts``
#: is that table's property, its setter read beside its getter. Every one
#: must be found where it is named, since a definition renamed or moved
#: would otherwise go unread (``MachineWordTests``).
SCOPED = {
    "heaton_voxel/craft/build/builder.py": (
        "BuildFinish", "_verdict_source", "Builder.__init__", "Builder.verdicts",
        "Builder.finish", "Builder._claimant", "Builder._paste_of"),
    "heaton_voxel/craft/build/_common.py": ("_same_standing",),
}

_PATTERN = re.compile(
    r"(?<![\w./])("
    + "|".join(word.replace(" ", r"\s+")
               for word in sorted(BARRED, key=len, reverse=True))
    + r")(?!\w)(?!\.[A-Za-z])",
    re.IGNORECASE)


class Finding(NamedTuple):
    """One barred word, where it stands."""

    path: str
    line: int
    word: str
    text: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.word!r} in {self.text!r}"


def barred_words(text: str) -> list:
    """Every barred word ``text`` holds, lower case, in order."""
    return [" ".join(match.group(1).lower().split())
            for match in _PATTERN.finditer(text)]


def _docstrings(tree) -> set:
    """The ids of the constants that are docstrings."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                found.add(id(first.value))
    return found


def _named(node, name: str) -> bool:
    return (isinstance(node, ast.Name) and node.id == name) or \
        (isinstance(node, ast.Attribute) and node.attr == name)


def _is_record(node) -> bool:
    """A ``NamedTuple`` class or a ``@dataclass``: its fields print."""
    if any(_named(base, "NamedTuple") for base in node.bases):
        return True
    return any(_named(decorator.func if isinstance(decorator, ast.Call)
                      else decorator, "dataclass")
               for decorator in node.decorator_list)


def _visit(node, reporting: bool, docs: set, path: str, out: list) -> None:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        reporting = reporting or node.name in REPORTERS
    if isinstance(node, ast.ClassDef) and _is_record(node):
        for statement in node.body:
            if isinstance(statement, ast.AnnAssign) and \
                    isinstance(statement.target, ast.Name):
                field = statement.target.id
                for word in barred_words(field.replace("_", " ")):
                    out.append(Finding(path, statement.lineno, word, field))
    if isinstance(node, ast.Constant) and isinstance(node.value, str) \
            and id(node) not in docs \
            and (reporting or any(ch.isspace() for ch in node.value)):
        for word in barred_words(node.value):
            out.append(Finding(path, node.lineno, word, node.value))
    for child in ast.iter_child_nodes(node):
        _visit(child, reporting, docs, path, out)


def _definitions(tree, scope) -> list:
    """``[(name, node)]`` for each name of ``scope`` the module defines: a
    top-level class or function, or ``Class.method``. Every definition of
    the name is read, so a property's setter is read beside its getter."""
    found = []
    for name in scope:
        *outer, last = name.split(".")
        nodes = tree.body
        for part in outer:
            node = next((n for n in nodes if isinstance(n, ast.ClassDef)
                         and n.name == part), None)
            nodes = node.body if node is not None else []
        found.extend((name, n) for n in nodes if isinstance(
            n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and n.name == last)
    return found


def scan_source(source: str, *, path: str = "<source>", scope=None) -> list:
    """Every barred word ``source`` says, as :class:`Finding`; ``scope``,
    when given, the only definitions read."""
    tree = ast.parse(source, filename=path)
    docs = _docstrings(tree)
    out: list = []
    if scope is None:
        _visit(tree, False, docs, path, out)
    else:
        for _, node in _definitions(tree, scope):
            _visit(node, False, docs, path, out)
    return out


def _read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def scan_file(path: str, *, scope=None) -> list:
    """:func:`scan_source` over the file at ``path``, relative to the
    repository's root."""
    return scan_source(_read(path), path=path, scope=scope)


def scoped_definitions(path: str, scope) -> tuple:
    """The names of ``scope`` the file at ``path`` defines."""
    tree = ast.parse(_read(path), filename=path)
    return tuple(dict.fromkeys(name for name, _ in _definitions(tree, scope)))


def scanned_files() -> list:
    """``[(path, scope)]``: every file of the machine program that exists,
    ``scope`` None for one read whole."""
    files = []
    for folder, dirs, names in os.walk(os.path.join(ROOT, MACHINES)):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(names):
            if name.endswith(".py"):
                path = os.path.relpath(os.path.join(folder, name), ROOT)
                files.append((path.replace(os.sep, "/"), None))
    for path in WHOLE:
        if os.path.exists(os.path.join(ROOT, path)):
            files.append((path, None))
    for path, scope in SCOPED.items():
        if os.path.exists(os.path.join(ROOT, path)):
            files.append((path, scope))
    return files


def unexcused(findings) -> list:
    """The findings :data:`QUOTES_A_VERDICT` does not allow."""
    return [found for found in findings
            if (found.path, found.word) not in QUOTES_A_VERDICT]


class ScannerTests(unittest.TestCase):
    """The scanner on small sources in memory."""

    def found(self, source: str, **kwargs) -> list:
        return [f.word for f in scan_source(source, **kwargs)]

    def test_each_word_is_found_in_a_message(self):
        for word in BARRED:
            with self.subTest(word=word):
                self.assertEqual(self.found(f'raise ValueError("the box is {word} now")\n'),
                                 [word])

    def test_each_word_is_found_in_an_f_string_part(self):
        for word in BARRED:
            with self.subTest(word=word):
                source = 'message = f"{count} cells are ' + word + ' here"\n'
                self.assertEqual(self.found(source), [word])

    def test_each_word_is_found_in_a_reporters_constants_without_whitespace(self):
        for reporter in sorted(REPORTERS):
            for word in BARRED:
                with self.subTest(reporter=reporter, word=word):
                    source = (f'class Report:\n    def {reporter}(self):\n'
                              f'        """Docs."""\n'
                              f'        return "<" + {word!r} + ">"\n')
                    self.assertEqual(self.found(source), [word])
        self.assertEqual(self.found('def other():\n    return "<" + "ok" + ">"\n'), [])
        self.assertEqual(self.found('def describe():\n    return f"{a}:ok"\n'), ["ok"])

    def test_a_function_inside_a_reporter_reports_too(self):
        # What a helper nested in describe returns is what describe prints.
        nested = ('class Report:\n    def describe(self):\n'
                  '        def line(cell):\n            return "<" + "ok" + ">"\n'
                  '        return line(1)\n')
        self.assertEqual(self.found(nested), ["ok"])
        self.assertEqual(self.found(nested.replace("describe", "helper")), [])

    def test_each_word_is_found_in_a_record_field(self):
        for word in BARRED:
            field = word.replace(" ", "_")
            for record in (f"class Row(NamedTuple):\n    {field}: bool\n",
                           f"class Row(typing.NamedTuple):\n    {field}: bool\n",
                           f"@dataclass\nclass Row:\n    {field}: bool\n",
                           f"@dataclasses.dataclass(frozen=True)\nclass Row:\n"
                           f"    {field}: bool = False\n"):
                with self.subTest(word=word, record=record.split(":")[0]):
                    self.assertEqual(self.found(record), [word])
        self.assertEqual(self.found("class Plain:\n    clean: bool\n"), [])

    def test_a_docstring_is_prose(self):
        source = ('"""This module is clean and tested."""\n'
                  'class A:\n    """It works, and it ran."""\n'
                  '    def describe(self):\n        """All good."""\n'
                  '        return 1\n'
                  'def b():\n    """No problems."""\n')
        self.assertEqual(self.found(source), [])
        self.assertEqual(self.found('x = 1\n"""a bare string, it works"""\n'), ["works"])

    def test_an_identifier_is_no_message(self):
        source = ('state = {"powered": "true", "clean": 1, "ok": 2}\n'
                  'key = "minecraft:lever"\n')
        self.assertEqual(self.found(source), [])

    def test_whole_words_paths_and_attributes(self):
        quiet = ("this is unsafe and untested", "see proven.py for them",
                 "call Audit.clean to ask", "under tools/proven now",
                 "a cleaner box", "a token of it", "a brand new grant",
                 "it was finely made", "validity is not asked",
                 "is_ok stays an identifier")
        for text in quiet:
            with self.subTest(text=text):
                self.assertEqual(barred_words(text), [])
        loud = {"it is Clean.": ["clean"], "OK then": ["ok"], "it WORKS": ["works"],
                "checked and re-verified": ["verified"], "all   good": ["all good"],
                "looks\ngood": ["looks good"], "ran, then ran": ["ran", "ran"],
                "(correct)": ["correct"], "safe/": ["safe"]}
        for text, words in loud.items():
            with self.subTest(text=text):
                self.assertEqual(barred_words(text), words)

    def test_a_scope_reads_only_the_definitions_it_names(self):
        source = ('class Builder:\n'
                  '    def finish(self):\n        return "it ran"\n'
                  '    def other(self):\n        return "it works"\n'
                  'class BuildFinish:\n'
                  '    def __repr__(self):\n        return "ok"\n'
                  'def helper():\n    return "all good"\n')
        self.assertEqual(self.found(source), ["ran", "works", "ok", "all good"])
        self.assertEqual(self.found(source, scope=("Builder.finish",)), ["ran"])
        self.assertEqual(self.found(source, scope=("BuildFinish", "helper")),
                         ["ok", "all good"])
        self.assertEqual(self.found(source, scope=("Builder.missing", "Gone")), [])

    def test_a_scope_reads_every_definition_of_a_name(self):
        # A property's setter is defined under its getter's name, and the
        # words it refuses with are the program's text as much as the
        # getter's: both are read, in the order they stand.
        source = ('class Builder:\n'
                  '    @property\n'
                  '    def verdicts(self):\n        return "it ran"\n'
                  '    @verdicts.setter\n'
                  '    def verdicts(self, value):\n'
                  '        raise ValueError("all good")\n'
                  '    def other(self):\n        return "it works"\n')
        self.assertEqual(self.found(source, scope=("Builder.verdicts",)),
                         ["ran", "all good"])

    def test_a_finding_says_where(self):
        found = scan_source('x = 1\ny = "a safe bet"\n', path="a.py")
        self.assertEqual(found, [Finding("a.py", 2, "safe", "a safe bet")])
        self.assertEqual(str(found[0]), "a.py:2: 'safe' in 'a safe bet'")
        allowed = Finding("heaton_voxel/craft/build/machines/proof.py", 1, "ran", "it ran")
        self.assertEqual(unexcused([allowed, found[0]]), [found[0]])


class MachineWordTests(unittest.TestCase):
    """The scan over the machine program's own files."""

    def test_the_words_are_the_contracts(self):
        # The barred list, literally: a word dropped from either
        # tuple would leave every test above green and the rule narrower.
        self.assertEqual(set(SILENCE), {
            "clean", "ok", "okay", "safe", "fine", "healthy", "correct",
            "correctly", "valid", "all good", "looks good", "no problems",
            "no issues", "nothing wrong"})
        self.assertEqual(set(CLAIMS), {
            "proven", "proved", "verified", "validated", "guaranteed", "confirmed",
            "tested", "works", "worked", "working", "succeeded", "succeeds", "ran"})
        self.assertEqual(len(set(BARRED)), len(BARRED))

    def test_the_files_are_the_contracts(self):
        self.assertEqual(set(WHOLE), {
            "heaton_voxel/craft/redstone.py", "heaton_voxel/craft/_plan.py",
            "heaton_voxel/craft/_plan_entry.py", "heaton_voxel/craft/render.py",
            "heaton_voxel/craft/motion.py", "heaton_voxel/craft/contents.py",
            "heaton_voxel/craft/item_registry.py",
            "heaton_voxel/craft/iteminfo.py",
            "heaton_voxel/craft/contents_facts.py", "examples/lamp_switch.py",
            "examples/circuits.py", "examples/redstone_rest.py",
            "examples/hopper_run.py", "tools/bench_machine.py",
            "examples/retractable_bridge.py", "examples/item_sorter.py",
            "examples/piston_door.py", "examples/night_lights.py",
            "examples/switched_lights.py", "examples/repeater_clock.py",
            "examples/hopper_clock.py", "examples/daylight_clock.py",
            "examples/hatch_entrance.py", "examples/hidden_door.py",
            "examples/piston_door_3x3.py", "examples/combination_lock.py",
            "examples/smelter_array.py", "examples/cane_farm.py",
            "examples/gourd_farm.py", "examples/flying_machine.py",
            "examples/seven_segment.py"})
        self.assertEqual(SCOPED, {
            "heaton_voxel/craft/build/builder.py": (
                "BuildFinish", "_verdict_source", "Builder.__init__",
                "Builder.verdicts", "Builder.finish", "Builder._claimant",
                "Builder._paste_of"),
            "heaton_voxel/craft/build/_common.py": ("_same_standing",)})

    def test_the_machine_program_says_none_of_the_words(self):
        findings = []
        for path, scope in scanned_files():
            findings.extend(unexcused(scan_file(path, scope=scope)))
        self.assertEqual([str(f) for f in findings], [],
                         "D7: a static report says what it read and what it "
                         "did not judge, never that a machine is fine or "
                         "that it ran")

    def test_every_allowance_still_quotes_a_verdict(self):
        stale = []
        for (path, word), reason in sorted(QUOTES_A_VERDICT.items()):
            self.assertTrue(reason)
            if not os.path.exists(os.path.join(ROOT, path)):
                continue
            if word not in {f.word for f in scan_file(path)}:
                stale.append(f"{path}: {word!r}")
        self.assertEqual(stale, [], "an allowance that excuses nothing is stale")

    def test_the_scenarios_and_the_verdict_table_are_read(self):
        files = scanned_files()
        paths = {path for path, _ in files}
        for name in ("scenario.py", "proven.py", "layout.py"):
            self.assertIn(f"{MACHINES}/{name}", paths)
        for path in WHOLE:
            if os.path.exists(os.path.join(ROOT, path)):
                self.assertIn((path, None), files)
        # The files read whole at this checkout, whichever later ones exist:
        # every one phases 1 to 3, the first two machines after them and
        # the core set's first three groups landed, so a file moved, renamed
        # or split out of the list fails here by name rather than going
        # unread.
        for path in ("heaton_voxel/craft/redstone.py", "heaton_voxel/craft/_plan.py",
                     "heaton_voxel/craft/_plan_entry.py", "heaton_voxel/craft/render.py",
                     "examples/lamp_switch.py", "examples/circuits.py",
                     "examples/redstone_rest.py",
                     "heaton_voxel/craft/contents.py",
                     "heaton_voxel/craft/item_registry.py",
                     "heaton_voxel/craft/contents_facts.py",
                     "heaton_voxel/craft/iteminfo.py",
                     "examples/hopper_run.py", "tools/bench_machine.py",
                     "heaton_voxel/craft/motion.py",
                     "examples/retractable_bridge.py",
                     "examples/item_sorter.py", "examples/piston_door.py",
                     "examples/night_lights.py",
                     "examples/switched_lights.py",
                     "examples/repeater_clock.py",
                     "examples/hopper_clock.py",
                     "examples/daylight_clock.py",
                     "examples/hatch_entrance.py",
                     "examples/hidden_door.py",
                     "examples/piston_door_3x3.py",
                     "examples/combination_lock.py",
                     "examples/smelter_array.py",
                     "examples/cane_farm.py",
                     "examples/gourd_farm.py"):
            self.assertIn((path, None), files)
        for path, scope in SCOPED.items():
            self.assertIn((path, scope), files)

    def test_every_scoped_definition_is_still_found(self):
        for path, names in SCOPED.items():
            with self.subTest(path=path):
                self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)
                self.assertEqual(scoped_definitions(path, names), names,
                                 "a scoped definition renamed or moved is no "
                                 "longer read")


if __name__ == "__main__":
    unittest.main()
