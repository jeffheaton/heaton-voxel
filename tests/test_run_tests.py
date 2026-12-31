"""``tools/run_tests.py``: that running the suite in parts runs all of it.

A runner that loses a file, or reads a process that died as one that passed,
would say OK of a broken tree, so each way it could is tried here, with the
processes stood in for; one small file is run for real.
"""

from __future__ import annotations

import collections
import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _path in (_ROOT, os.path.join(_ROOT, "tools")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import run_tests  # noqa: E402


class Stream:
    """A pipe's end that keeps what is written and answers what it is told."""

    def __init__(self, process):
        self.process = process

    def write(self, text):
        self.process.asked.append(text.strip())

    def flush(self):
        pass

    def close(self):
        pass

    def readline(self):
        return self.process.answer(self.process.asked[-1])


class Process:
    """A stand-in process of the run: every file it is handed passes three
    tests, but for the ones told to do otherwise."""

    made: list = []
    failing: frozenset = frozenset()
    dying: frozenset = frozenset()
    empty: frozenset = frozenset()

    def __init__(self, *args, **kwargs):
        self.asked: list = []
        self.stdin = self.stdout = Stream(self)
        Process.made.append(self)

    def wait(self):
        return 9

    def answer(self, name):
        if name in self.dying:
            return ""
        failed = [(f"test_it ({name})", "it broke\n")] if name in self.failing else []
        return json.dumps({"file": name, "ran": 0 if name in self.empty else 3,
                           "skipped": 0, "ok": not failed, "seconds": 0.1,
                           "failed": failed}) + "\n"


class RunnerTests(unittest.TestCase):
    def said(self, *argv, **told):
        Process.made = []
        told = {**dict.fromkeys(("failing", "dying", "empty"), ()), **told}
        out = io.StringIO()
        with mock.patch.object(run_tests.subprocess, "Popen", Process), \
                mock.patch.multiple(Process, **{k: frozenset(v) for k, v in told.items()}), \
                contextlib.redirect_stdout(out):
            code = run_tests.main(list(argv))
        return code, out.getvalue()

    def test_the_two_queues_hold_every_test_file_once(self):
        names = run_tests.test_files()
        on_disk = {name for name in os.listdir(os.path.join(_ROOT, "tests"))
                   if name.startswith("test_") and name.endswith(".py")}
        self.assertEqual({f"{name}.py" for name in names}, on_disk)
        records, others = run_tests.queues(names)
        self.assertEqual(collections.Counter([*records, *others]),
                         collections.Counter(names))
        self.assertIn("test_probe_machines", records)
        self.assertIn("test_group17_runs", records)
        self.assertIn("test_nbt", others)

    def test_every_file_said_to_be_slow_is_there(self):
        self.assertEqual(set(run_tests.SLOW_FIRST) - set(run_tests.test_files()), set())

    def test_every_file_is_handed_to_one_process_whatever_their_number(self):
        names = run_tests.test_files()
        for jobs in (1, 2, 3, 8, 500):
            with self.subTest(jobs=jobs):
                code, said = self.said("-j", str(jobs))
                self.assertEqual(code, 0, said)
                self.assertEqual(sorted(n for p in Process.made for n in p.asked), names)
                self.assertLessEqual(len(Process.made), jobs)
                self.assertIn(f"Ran {3 * len(names)} tests in {len(names)} files", said)
                self.assertTrue(said.endswith("OK\n"))

    def test_a_failure_is_printed_and_fails_the_run(self):
        code, said = self.said(failing=["test_nbt"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL: test_it (test_nbt)", said)
        self.assertIn("it broke", said)
        self.assertTrue(said.endswith("FAILED (1)\n"))

    def test_a_process_that_dies_is_named_and_the_rest_still_run(self):
        names = run_tests.test_files()
        code, said = self.said("-j", "1", dying=["test_nbt"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL: test_nbt", said)
        self.assertIn("the process running it died, exit 9", said)
        self.assertIn(f"Ran {3 * (len(names) - 1)} tests in {len(names)} files", said)
        self.assertEqual(len(Process.made), 2)

    def test_a_file_that_ran_nothing_fails_the_run(self):
        code, said = self.said(empty=["test_nbt"])
        self.assertEqual(code, 1)
        self.assertIn("it ran no test", said)

    def test_a_name_that_is_no_test_file_is_refused(self):
        with self.assertRaises(SystemExit) as caught, \
                contextlib.redirect_stderr(io.StringIO()) as said:
            run_tests.main(["test_nbt", "test_no_such_file"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("no such test file: test_no_such_file", said.getvalue())

    def test_a_file_run_for_real_runs_all_its_tests(self):
        result, = run_tests.run(["test_noise"], 1)
        want = unittest.defaultTestLoader.loadTestsFromName("tests.test_noise")
        self.assertEqual((result["ran"], result["ok"], result["failed"]),
                         (want.countTestCases(), True, []))


if __name__ == "__main__":
    unittest.main()
