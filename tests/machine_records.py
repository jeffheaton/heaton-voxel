"""The committed machine records and the cases the code compiles for them,
each worked out once a process and shared by every test that reads them.

They are here, and not in the test module that reads them most, because
``python -m unittest discover -s tests`` loads a test module under its bare
name while another module's ``from tests.test_probe_machines import ...``
loads it again as ``tests.test_probe_machines``: two modules, so every memo
of either was kept twice. Until 2026-12-31 one run of the suite compiled the
catalog's cases four times over and judged the records twice. A module no
runner collects has one name however the suite is run.
"""

from __future__ import annotations

import functools
import importlib
import json
import os
import sys
from types import MappingProxyType
from typing import NamedTuple

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from heaton_voxel.craft.build.machines.scenario import FRAMES  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402


def _probe():
    """``tools/probe_machines.py``. The tools import their siblings by bare
    name, as they do when run as scripts, so ``tools/`` is on the path only
    while it is imported."""
    tools = os.path.join(_ROOT, "tools")
    sys.path.insert(0, tools)
    try:
        return importlib.import_module("probe_machines")
    finally:
        sys.path.remove(tools)


pm = _probe()

#: Where the committed family fixtures are.
MACHINES = os.path.join(_ROOT, "fixtures", "machines")

#: The bench's own self-tests, compiled as this module is imported.
SELF_TESTS = pm.self_tests()


@functools.lru_cache(maxsize=None)
def committed(path: str) -> bytes:
    """A committed file's bytes, read once per module."""
    with open(path, "rb") as handle:
        return handle.read()


@functools.lru_cache(maxsize=None)
def catalog_cases() -> tuple:
    """Every catalog case as the probe compiles it -- each entry's samples'
    ``cases()`` in all eight frames, in the entry's own family -- once a
    process, since a case is immutable: every read of its layout is a fresh
    copy, so no reader can change the layout another reads."""
    return pm.catalog_cases(pm.catalog_entries())


@functools.lru_cache(maxsize=None)
def compiled_cases():
    """Every case the code compiles now -- the bench's self-tests, the part
    rigs, the piston rigs, and each catalog rule's cases in all eight
    frames -- by ``(rule, facing, mirrored, scenario name)``: compiled once
    a process, and read as one by every module that judges a record."""
    return MappingProxyType({(case.rule, case.facing, case.mirrored, case.local.name): case
                             for case in SELF_TESTS + pm.rig_cases()
                             + pm.rig_cases(family=pm.MOTION)
                             + catalog_cases()})


@functools.lru_cache(maxsize=None)
def casing_classes() -> MappingProxyType:
    """``{(rule, facing, mirrored): (class, placed_class) or None}`` for
    every circuit the code compiles now -- the part rigs and the piston
    rigs facing south, each catalog rule's cases in all eight frames --
    worked out here from the circuits themselves and not from what the
    probe kept of them: the unturned circuit's ``class_digest()`` and the
    turned one's ``placed_class_digest()`` where the circuit marks any
    casing cell, and None where it marks none. The bench's self-tests are
    layouts with no circuit, so none of theirs is here, and each reads as
    marking no casing cell."""
    found: dict = {}

    def add(rule, circuit, frames):
        for facing, mirrored in frames:
            if not getattr(circuit, "casing", None):
                found[(rule, facing, mirrored)] = None
                continue
            turned = circuit.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found[(rule, facing, mirrored)] = (circuit.class_digest(),
                                               turned.placed_class_digest())

    rigs = pm._module("rigs")
    for rig in rigs.cases() + rigs.motion_cases():
        add(rig.id, rig.circuit, (("south", False),))
    catalog = pm._module("catalog")
    for entry in catalog.RULES:
        for instance in catalog.samples(entry):
            for rule, circuit, _, _ in instance.cases():
                add(rule, circuit, FRAMES)
    return MappingProxyType(found)


@functools.lru_cache(maxsize=None)
def family_fixture(family: str) -> dict:
    """``fixtures/machines/<family>.json`` parsed once a process, the one
    parse every reader shares: read it, never change it. A test that wants
    one to change parses its own (``test_probe_machines.shipped``)."""
    return json.loads(committed(os.path.join(MACHINES, f"{family}.json")).decode("utf-8"))


def _measured(outcomes, deterministic: bool) -> tuple:
    """``(measures, spread)`` as a record keeps them of ``outcomes``, one a
    kept trace: the one trace's measures and no spread; or of several, each
    measure every trace gave alike, and every measure's least and most,
    None for a least no trace measured and for a most some trace did not
    (``probe_machines.verdict_of``)."""
    if deterministic:
        return dict(outcomes[0].measures), None
    measures, spread = {}, {}
    for name in sorted({name for outcome in outcomes for name in outcome.measures}):
        values = [outcome.measures.get(name) for outcome in outcomes]
        if all(value == values[0] for value in values):
            measures[name] = values[0]
        whole = [value for value in values if value is not None]
        spread[name] = [min(whole) if whole else None,
                        None if None in values or not whole else max(whole)]
    return measures, spread


class VendoredJudgment(NamedTuple):
    """One record of a family fixture, judged again from the traces it
    keeps (:func:`vendored_judgment`): in the shape
    ``tools/bench_machine.py``'s ``compare`` reads the game's judgment in
    (``groups``, ``traces``), with what each trace, judged, says. A record
    that keeps no trace -- a pass whose copies may differ by chance, which
    left several and kept none -- is judged of nothing: its groups,
    outcomes, digests and traces are empty. :meth:`traced` lets it by, so a
    reader walking every record's outcomes passes over it, and every
    property below refuses it by name, since what such a pass did is in its
    record alone and a count of none would read as a pass that showed
    nothing. Its traces and its outcomes' measures are the memo's, shared
    by every reader: read them, never change them."""

    #: The family the record is of, and its key: ``(rule, facing,
    #: mirrored, scenario name)``.
    family: str
    key: tuple
    #: The case the code compiles now for the record.
    case: object
    #: A ``probe_machines.Group`` for each trace the record keeps, in the
    #: record's order -- its groups, or its one trace standing for every
    #: copy at the sites the record names: the trace's digest as the record
    #: names it, the copies it stands for and the classes and seams they
    #: stood at, as the record says, and whether they held, as the trace
    #: judged again says. Empty where it keeps no trace: a pass that may
    #: differ by chance.
    groups: tuple
    #: Each kept trace judged against the case, a
    #: ``probe_machines.Outcome``, one a group.
    outcomes: tuple
    #: Each kept trace's digest taken again of the trace itself, one a
    #: group, so what was judged is known to be the trace the record names.
    digests: tuple
    #: The kept traces, by the digest the record names each by.
    traces: MappingProxyType
    #: The verdict the record gives, as the fixture holds it.
    recorded: str

    def traced(self) -> VendoredJudgment:
        """Itself, where its record keeps a trace, and where it keeps none
        because it is a pass whose copies may differ by chance -- the
        record a pass and its case one ``probe_machines.deterministic_required``
        lets leave several traces, the one record the probe writes with
        none (DaylightClock's ``dusk`` and ``dawn``, whose detector's beat
        falls where the launch's game time puts it). Such a record is judged
        of nothing: its outcomes are none, so a reader walking every
        record's outcomes passes over it, and what it did is in its record
        alone (``played``, ``measures``, ``spread``), while every property
        below still refuses it by name (:meth:`_kept`). Any other record
        that keeps no trace -- a fail, or a case every copy of which must
        leave one trace -- is an ``AssertionError`` naming the record, since
        the probe writes neither."""
        if self.groups:
            return self
        if self.recorded == "pass" and not pm.deterministic_required(self.case):
            return self
        raise AssertionError(
            f"fixtures/machines/{self.family}.json keeps no trace of {self.key}, "
            f"a {self.recorded} the probe writes with one: only a pass whose copies "
            f"may differ by chance keeps none")

    def _kept(self) -> VendoredJudgment:
        """Itself, where its record keeps a trace. Where it keeps none, an
        ``AssertionError`` naming the record, which every property below
        raises: nothing of it can be judged again of a trace, and a count of
        none or a table of nothing would read as a pass that showed
        nothing."""
        if not self.traced().groups:
            raise AssertionError(
                f"fixtures/machines/{self.family}.json keeps no trace of {self.key}, "
                f"a pass whose copies may differ by chance: what it did is in its "
                f"record alone, and nothing of it can be judged again of a trace")
        return self

    @property
    def deterministic(self) -> bool:
        """Whether its copies left one trace."""
        return len(self._kept().groups) == 1

    @property
    def copies(self) -> int:
        """The copies its kept traces stand for."""
        return sum(group.copies for group in self._kept().groups)

    @property
    def held(self) -> int:
        """How many of its copies held, as their traces judged say."""
        return sum(group.copies for group in self._kept().groups if group.held)

    @property
    def verdict(self) -> str:
        """The verdict its traces give, as ``probe_machines.verdict_of``
        gives one: a fail where some copy did not hold; a pass where every
        copy held and left one trace, or the case may differ by chance;
        ``varies`` otherwise."""
        if not all(outcome.held for outcome in self._kept().outcomes):
            return "fail"
        if self.deterministic or not pm.deterministic_required(self.case):
            return "pass"
        return "varies"

    @property
    def measures(self) -> dict:
        """Its measures as its record keeps them (:func:`_measured`)."""
        return _measured(self._kept().outcomes, self.deterministic)[0]

    @property
    def spread(self) -> dict | None:
        """Its measures' spread as its record keeps it, None for one
        trace (:func:`_measured`)."""
        return _measured(self._kept().outcomes, self.deterministic)[1]

    @property
    def wake_changes(self) -> int:
        """The most cells any of its wakes changed."""
        return max(outcome.wake_changes for outcome in self._kept().outcomes)

    @property
    def played(self) -> dict:
        """``{block: [property, ...]}``: what its traces show changing after
        the wake, the build's own properties left out."""
        return pm._by_block(pair for outcome in self._kept().outcomes
                            for pair in outcome.played)

    @property
    def build_changes(self) -> dict:
        """``{block: [property, ...]}``: the build's own properties its
        traces show changing after the wake."""
        return pm._by_block(pair for outcome in self._kept().outcomes
                            for pair in outcome.build_changes)


@functools.lru_cache(maxsize=None)
def vendored_judgment(family: str, rule: str, facing: str, mirrored: bool,
                      scenario_name: str) -> VendoredJudgment:
    """The record of ``(rule, facing, mirrored, scenario_name)`` in
    ``fixtures/machines/<family>.json``, judged again from the traces it
    keeps against the case the code compiles now for it
    (:func:`compiled_cases`): once a process, so :class:`PinTests` and
    ``tests/test_item_runs.py`` read one judgment of each record. No record
    is taken on the strength of a digest: each trace it names is judged,
    and its digest taken again of what was judged (``digests``), for the
    caller to hold equal. A record that keeps no trace, a pass that may
    differ by chance, comes back judged of nothing, which
    :meth:`VendoredJudgment.traced` lets by and every property that would
    read a trace refuses by name.
    A key the family holds no record of, or two, a record no case the code
    compiles now answers, and a trace the fixture does not hold are each an
    ``AssertionError`` naming it."""
    data = family_fixture(family)
    key = (rule, facing, mirrored, scenario_name)
    found = [record for record in data["cases"]
             if (record["rule"], record["facing"], record["mirrored"],
                 record["scenario_name"]) == key]
    if len(found) != 1:
        raise AssertionError(f"fixtures/machines/{family}.json holds {len(found)} "
                             f"records of {key}, and a case is recorded once")
    record, = found
    case = compiled_cases().get(key)
    if case is None:
        raise AssertionError(f"fixtures/machines/{family}.json records {key}, and no "
                             f"case the code compiles now is it")
    every = frozenset(range(256))

    def sites(classes) -> frozenset:
        return every if classes == "all" else frozenset(classes)

    if record["groups"]:
        kept = [(group["trace"], group["copies"], sites(group["classes"]),
                 frozenset(group["seams"]),
                 tuple(tuple(execution) for execution in group["executions"]))
                for group in record["groups"]]
    elif record["trace"] is not None:
        kept = [(record["trace"], record["runs"]["copies"], sites(record["classes"]),
                 frozenset(record["seams"]), ())]
    else:
        kept = []
    missing = [digest for digest, *_ in kept if digest not in data["traces"]]
    if missing:
        raise AssertionError(f"fixtures/machines/{family}.json records {key} with the "
                             f"trace {missing[0][:12]}..., which the fixture does not hold")
    traces = {digest: data["traces"][digest] for digest, *_ in kept}
    outcomes = tuple(pm._outcome(case, traces[digest], digest, None) for digest, *_ in kept)
    groups = tuple(pm.Group(digest, copies, classes, seams, executions, outcome.held)
                   for (digest, copies, classes, seams, executions), outcome
                   in zip(kept, outcomes))
    digests = tuple(pm.trace_digest(traces[digest]) for digest, *_ in kept)
    return VendoredJudgment(family, key, case, groups, outcomes, digests,
                            MappingProxyType(traces), record["verdict"])
