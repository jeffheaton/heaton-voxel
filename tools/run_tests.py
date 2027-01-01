"""The test suite, several test files at a time.

    python tools/run_tests.py                 # everything, on 8 processes
    python tools/run_tests.py -j 4            # on 4
    python tools/run_tests.py test_city test_design
    python tools/run_tests.py --slowest 20    # and say what took longest

It runs what ``python -m unittest discover -s tests`` runs, every test of
every ``tests/test_*.py``, and prints each failure as unittest does, in a
fraction of the time. A test file is run whole, in one process, so a
``setUpClass`` is made once as ever; a process runs one file after another,
so what the files share (``tests/machine_records.py``'s compiled cases and
parsed records, the scenes) is worked out once a process and not once a
file. The files that read the machine records go to a few of the processes
and the rest to the others, since each process that reads them compiles them.

It exits 1 on any failure, on a file that could not be loaded, on a process
that died -- naming the file it was running -- and on a file that ran no
test, so nothing goes missing quietly. Standard library only.
"""

from __future__ import annotations

import argparse
import collections
import io
import json
import os
import subprocess
import sys
import threading
import time
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TESTS = os.path.join(_ROOT, "tests")

#: The files that take longest, started first so none is left running alone
#: at the end. Only an order: a name that is gone costs nothing, and one
#: missing here costs seconds.
SLOW_FIRST = ("test_design", "test_city", "test_streets", "test_machine_catalog",
              "test_probe_machines", "test_group18_examples", "test_group18_seeded",
              "test_alu", "test_group18_runs", "test_bench_machine", "test_examples",
              "test_group10_runs", "test_probe_redstone", "test_group16_examples",
              "test_build", "test_seven_segment", "test_group17_examples")

#: What a file's source holds when it reads the machine records.
READS_RECORDS = ("machine_records", "test_probe_machines")

#: The share of the processes that take the files that read them.
RECORD_SHARE = 0.4


def test_files() -> list:
    """Every test file's module name, in name order."""
    return sorted(name[:-3] for name in os.listdir(_TESTS)
                  if name.startswith("test_") and name.endswith(".py"))


def reads_records(name: str) -> bool:
    if name == "test_probe_machines":
        return True
    with open(os.path.join(_TESTS, f"{name}.py"), encoding="utf-8") as handle:
        source = handle.read()
    return any(word in source for word in READS_RECORDS)


def queues(names) -> tuple:
    """``names`` as two queues, those that read the machine records and the
    rest, each the slowest known first and then by name."""
    rank = {name: at for at, name in enumerate(SLOW_FIRST)}
    ordered = sorted(names, key=lambda name: (rank.get(name, len(rank)), name))
    return (collections.deque(name for name in ordered if reads_records(name)),
            collections.deque(name for name in ordered if not reads_records(name)))


# -- one process ------------------------------------------------------------


def run_file(name: str) -> dict:
    """One test file run in this process, as JSON can hold it."""
    began = time.perf_counter()
    said = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromName(f"tests.{name}")
    result = unittest.TextTestRunner(stream=said, verbosity=0).run(suite)
    return {"file": name, "ran": result.testsRun, "skipped": len(result.skipped),
            "ok": result.wasSuccessful(), "seconds": time.perf_counter() - began,
            "failed": [(str(test), text) for test, text in result.failures + result.errors]
                      + [(str(test), "unexpected success\n")
                         for test in result.unexpectedSuccesses]}


def work() -> int:
    """A process of the run: a file's name a line in, its result a line out.
    What a test prints is no result, so it goes where nobody reads it."""
    answers = os.fdopen(os.dup(1), "w", encoding="utf-8")
    nowhere = os.open(os.devnull, os.O_WRONLY)
    os.dup2(nowhere, 1)
    sys.path.insert(0, _ROOT)
    for line in sys.stdin:
        answers.write(json.dumps(run_file(line.strip())) + "\n")
        answers.flush()
    return 0


# -- the run ----------------------------------------------------------------


def run(names, jobs: int) -> list:
    """Every file of ``names`` run on ``jobs`` processes, one result a file."""
    records, others = queues(names)
    lock = threading.Lock()
    results: list = []
    total = len(names)

    def take(first, second):
        with lock:
            for queue in (first, second):
                if queue:
                    return queue.popleft()
        return None

    def drive(first, second):
        process = None
        while (name := take(first, second)) is not None:
            if process is None:
                process = subprocess.Popen(
                    [sys.executable, os.path.abspath(__file__), "--worker"], cwd=_ROOT,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
            try:
                process.stdin.write(name + "\n")
                process.stdin.flush()
                answer = process.stdout.readline()
            except BrokenPipeError:
                answer = ""
            if answer:
                result = json.loads(answer)
            else:
                result = {"file": name, "ran": 0, "skipped": 0, "ok": False, "seconds": 0.0,
                          "failed": [(name, f"the process running it died, exit "
                                            f"{process.wait()}\n")]}
                process = None
            if result["ok"] and not result["ran"]:
                result.update(ok=False, failed=[(name, "it ran no test\n")])
            with lock:
                results.append(result)
                if not result["ok"]:
                    print(f"[{len(results)}/{total}] {name}: "
                          f"{len(result['failed'])} failed", flush=True)
        if process is not None:
            process.stdin.close()
            process.wait()

    readers = min(len(records), max(1, round(jobs * RECORD_SHARE)) if others else jobs)
    empty: collections.deque = collections.deque()
    threads = [threading.Thread(target=drive, daemon=True,
                                args=(records, others) if at < readers else (others, empty))
               for at in range(min(jobs, total))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the test suite, several files at a time.")
    parser.add_argument("files", nargs="*", help="test files by name; all of them by default")
    parser.add_argument("-j", "--jobs", type=int,
                        default=max(1, min(8, (os.cpu_count() or 2) // 2)),
                        help="processes to run on (default: half the cores, 8 at most)")
    parser.add_argument("--slowest", type=int, default=0, metavar="N",
                        help="say which N files took longest")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    if options.worker:
        return work()
    known = test_files()
    names = [os.path.basename(name).removesuffix(".py") for name in options.files] or known
    unknown = sorted(set(names) - set(known))
    if unknown:
        parser.error(f"no such test file: {', '.join(unknown)}")
    if options.jobs < 1:
        parser.error("--jobs is 1 or more")
    names = list(dict.fromkeys(names))
    began = time.perf_counter()
    results = run(names, options.jobs)
    seconds = time.perf_counter() - began
    results.sort(key=lambda result: result["file"])
    for result in results:
        for test, text in result["failed"]:
            print("=" * 70, f"FAIL: {test}", "-" * 70, text, sep="\n")
    for result in sorted(results, key=lambda result: -result["seconds"])[:options.slowest]:
        print(f"{result['seconds']:7.1f} s  {result['file']}")
    failed = sum(len(result["failed"]) for result in results)
    missing = sorted(set(names) - {result["file"] for result in results})
    if missing:
        print(f"never ran: {', '.join(missing)}")
    print(f"Ran {sum(result['ran'] for result in results)} tests in {len(results)} files "
          f"in {seconds:.1f}s on {min(options.jobs, len(names))} processes "
          f"({sum(result['seconds'] for result in results):.0f}s of work)")
    skipped = sum(result["skipped"] for result in results)
    passed = not missing and all(result["ok"] for result in results)
    print(("OK" if passed else f"FAILED ({failed})")
          + (f" (skipped={skipped})" if skipped else ""))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
