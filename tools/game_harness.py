#!/usr/bin/env python3
"""Run machines in the game's own headless test server and read back what it did.

The 26.3 jar ships the game's test framework: ``net.minecraft.gametest``
starts a real server with no window and no network, places structures from
a data pack, runs a test function on each, and reports. This module is the
Python half of a harness built on it; ``tools/gametest/Bench.java`` is the
game half. A *case* is a structure this library writes (a
:class:`~heaton_voxel.schem.Schematic`, saved as a vanilla structure file)
and a list of *steps* the driver performs on it tick by tick: snapshot the
structure, wake it (one block update everywhere), pull a lever, wait, record
a cell, and so on. The driver writes one result file per execution and
always lets the test pass, so a misbehaving machine is data and only a
missing result is the harness failing.

It is development tooling, like the probes beside it: it needs the game
installed, and nothing in the test suite or the package runs it.

What the test runner does to a structure, read off the 26.3 bytecode and
the reason for the shape of every case:

* the structure's cells are placed as an offline write leaves a chunk -- no
  neighbor update, no shape update, no ``onPlace`` -- and its block
  entities are loaded from the file;
* the runner then fences the structure with barrier blocks (which conduct)
  using full updates, so every cell on the structure's six faces gets a
  neighbor and a shape update; calls ``setChanged`` on every block entity
  (which notifies a comparator beside it); deletes every scheduled tick and
  block event in the box; and starts the function ``setup_ticks + 2`` ticks
  later.

So a case keeps one inert cell on all six sides of what it judges, and its
first step records every state.

Usage::

    python tools/game_harness.py --version 26.3 --smoke

runs the game's own ``minecraft:always_pass`` test and reports how long the
server took to start, which is the first thing to know on a new machine.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
# The only XML read is the game's own report, written moments ago.
import xml.etree.ElementTree as ElementTree  # nosec B405
from dataclasses import dataclass, field

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))

from generate_block_defaults import JRE, game_classpath  # noqa: E402

BENCH_JAVA = os.path.join(REPO_ROOT, "tools", "gametest", "Bench.java")
NAMESPACE = "heaton_voxel"
PACK = "heaton_voxel_bench"


@dataclass
class Case:
    """One structure and what to do with it.

    ``id`` names the test function, the structure and the test instance
    (``heaton_voxel:<id>``), so it is lowercase letters, digits and
    underscores. ``steps`` are the driver's, in order (see Bench.java);
    ``max_ticks`` must outlast them, or the test times out and the run is a
    harness failure. ``dimension`` is a dimension id, or None for the
    overworld. ``sky_access`` leaves the barrier ceiling off.
    """

    id: str
    schematic: object
    steps: list
    max_ticks: int = 200
    setup_ticks: int = 0
    dimension: str | None = None
    sky_access: bool = False
    padding: int = 0
    required: bool = True
    environment: str = "minecraft:default"

    def instance(self) -> dict:
        """The test instance, as the jar's own ``always_pass.json`` is shaped."""
        data = {
            "type": "minecraft:function",
            "environment": self.environment,
            "function": f"{NAMESPACE}:{self.id}",
            "structure": f"{NAMESPACE}:{self.id}",
            "max_ticks": self.max_ticks,
            "setup_ticks": self.setup_ticks,
            "required": self.required,
        }
        if self.dimension is not None:
            data["dimension"] = self.dimension
        if self.sky_access:
            data["sky_access"] = True
        if self.padding:
            data["padding"] = self.padding
        return data

    def scenario(self) -> dict:
        width, height, length = self.schematic.size
        return {"id": self.id, "size": [width, height, length],
                "max_ticks": self.max_ticks, "steps": self.steps}


@dataclass
class TestReport:
    """One test case of the game's JUnit-like report."""

    name: str
    seconds: float
    failure: str | None = None
    skipped: str | None = None


@dataclass
class HarnessRun:
    """What one launch of the test server produced."""

    returncode: int
    seconds: float
    workdir: str
    report: list[TestReport] = field(default_factory=list)
    results: dict[str, list[dict]] = field(default_factory=dict)
    faults: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when the harness itself worked: the server exited cleanly
        and every case left its result files. Says nothing of the machines."""
        return not self.faults

    def log(self) -> str:
        path = os.path.join(self.workdir, "server.log")
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()


def pack_metadata(version_info: dict) -> dict:
    """``pack.mcmeta`` for the installed game's data pack format: the same
    ``min_format``/``max_format`` pair the jar's own feature packs carry."""
    major = int(version_info["pack_version"]["data_major"])
    return {"pack": {"description": "heaton-voxel machine bench",
                     "min_format": major, "max_format": major}}


def write_pack(directory: str, cases, version_info: dict) -> str:
    """Write the data pack the server copies into its test world."""
    root = os.path.join(directory, "packs", PACK)
    data = os.path.join(root, "data", NAMESPACE)
    os.makedirs(os.path.join(data, "structure"))
    os.makedirs(os.path.join(data, "test_instance"))
    with open(os.path.join(root, "pack.mcmeta"), "w", encoding="utf-8") as handle:
        json.dump(pack_metadata(version_info), handle, indent=1)
    for case in cases:
        case.schematic.save(os.path.join(data, "structure", f"{case.id}.nbt"),
                            format="structure")
        with open(os.path.join(data, "test_instance", f"{case.id}.json"), "w",
                  encoding="utf-8") as handle:
            json.dump(case.instance(), handle, indent=1)
    return os.path.join(directory, "packs")


def read_report(path: str) -> list[TestReport]:
    """The game's report: one entry per test case, failures and skips kept."""
    if not os.path.exists(path):
        return []
    tree = ElementTree.parse(path)  # nosec B314 - the game's own report
    reports = []
    for case in tree.getroot().iter("testcase"):
        failure = case.find("failure")
        skipped = case.find("skipped")
        reports.append(TestReport(
            name=case.get("name", ""),
            seconds=float(case.get("time", "0") or 0),
            failure=None if failure is None else failure.get("message", ""),
            skipped=None if skipped is None else skipped.get("message", "")))
    return reports


def read_results(directory: str) -> dict[str, list[dict]]:
    """Every result file the driver wrote, by case id, in run order."""
    results: dict[str, list[dict]] = {}
    if not os.path.isdir(directory):
        return results
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(directory, name), encoding="utf-8") as handle:
            result = json.load(handle)
        results.setdefault(result["id"], []).append(result)
    for runs in results.values():
        runs.sort(key=lambda r: r["run"])
    return results


def run(cases, version: str = "26.3", *, tests: str | None = None,
        repeat: int = 1, seed: str | None = None, keep: bool = False,
        timeout: float = 900.0, memory: str = "2G") -> HarnessRun:
    """Launch the test server once over ``cases`` and read back what it did.

    ``tests`` selects which test instances run (the server's own selector,
    wildcards allowed); by default every case here. ``repeat`` runs each that
    many times. ``seed`` is a directory of world files copied into the test
    world before it opens -- region files under ``dimensions/...`` -- so the
    game loads chunks this library wrote. The work directory is a fresh
    temporary one, also the server's working directory (the game writes
    ``logs/`` into its working directory and deletes and recreates the
    universe it is given), and is removed afterwards unless ``keep``.
    """
    cases = list(cases)
    ids = [case.id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("two cases share an id")
    classpath, version_info = game_classpath(version)
    workdir = tempfile.mkdtemp(prefix="heaton-voxel-gametest-")
    try:
        packs = write_pack(workdir, cases, version_info)
        scenarios = os.path.join(workdir, "in")
        os.makedirs(scenarios)
        for case in cases:
            with open(os.path.join(scenarios, f"{case.id}.json"), "w",
                      encoding="utf-8") as handle:
                json.dump(case.scenario(), handle)
        out = os.path.join(workdir, "out")
        report = os.path.join(workdir, "report.xml")
        command = [JRE, f"-Xmx{memory}", "-Djava.awt.headless=true",
                   f"-Dheaton.bench.in={scenarios}",
                   f"-Dheaton.bench.out={out}"]
        if seed is not None:
            command.append(f"-Dheaton.bench.seed={os.path.abspath(seed)}")
        command += ["-cp", os.pathsep.join(classpath), BENCH_JAVA,
                    "--universe", os.path.join(workdir, "universe"),
                    "--packs", packs, "--report", report,
                    "--tests", tests or f"{NAMESPACE}:*"]
        if repeat != 1:
            command += ["--repeatCount", str(repeat)]
        started = time.monotonic()
        with open(os.path.join(workdir, "server.log"), "w", encoding="utf-8") as log:
            completed = subprocess.run(command, cwd=workdir, stdout=log,
                                       stderr=subprocess.STDOUT,
                                       timeout=timeout, check=False)
        seconds = time.monotonic() - started
        harness = HarnessRun(returncode=completed.returncode, seconds=seconds,
                             workdir=workdir, report=read_report(report),
                             results=read_results(out))
        if completed.returncode != 0:
            harness.faults.append(f"the server exited {completed.returncode}")
        selected = ids if tests is None else []
        for case_id in selected:
            found = len(harness.results.get(case_id, []))
            if found != repeat:
                harness.faults.append(
                    f"{case_id}: {found} result files, expected {repeat}")
        reported = {r.name for r in harness.report}
        for case_id in selected:
            if not any(case_id in name for name in reported):
                harness.faults.append(f"{case_id}: not in the server's report")
        for entry in harness.report:
            if entry.failure is not None:
                harness.faults.append(f"{entry.name}: {entry.failure}")
        return harness
    finally:
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)


def smoke(version: str) -> int:
    """Run the game's own always-passing test and say how long it took."""
    harness = run([], version, tests="minecraft:always_pass", keep=True)
    print(f"server exit {harness.returncode} after {harness.seconds:.1f} s")
    for entry in harness.report:
        state = ("failed: " + entry.failure if entry.failure is not None
                 else "skipped" if entry.skipped is not None else "passed")
        print(f"  {entry.name}: {state}")
    print(f"work directory kept: {harness.workdir}")
    return 0 if harness.returncode == 0 and harness.report else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--smoke", action="store_true",
                        help="run the game's own always_pass test")
    args = parser.parse_args()
    if args.smoke:
        return smoke(args.version)
    parser.error("nothing to do: pass --smoke")
    return 2


if __name__ == "__main__":
    sys.exit(main())
