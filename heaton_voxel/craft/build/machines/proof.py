"""Proof: what the game was asked about a layout, and what it answered.

Every machine result names a proof level and the game whose verdicts were
read for it. The levels, strongest first (:data:`PROOF_LEVELS`):

===============  ==========================================================
level            what it says
===============  ==========================================================
``run``          this exact layout ran in the game's own test server, at
                 this turn and hand, over the hash classes or at a site
                 like this one, and did what its rule says
``equivalent``   a layout equal to it ran: casing swapped between blocks
                 the generated facts cannot tell apart, or an item for
                 another of its class (phase M3, with its item sorter)
``tiled``        every unit and unit pair of a tiled rule ran, at counts
                 1, 2 and 3; this count did not (phase M3)
``model``        a world-routed line the planner agrees with the game on,
                 over a sampled corpus of routes (phase M1)
``static``       nothing ran: the static checks alone
===============  ==========================================================

A result is its weakest part. Phases 1 and 2 made only ``run`` and
``static``; phase 3 adds ``equivalent`` for casing (the class path, below).
A rule written in a casing the game did not run is ``equivalent`` where
its casing class is open, and ``static`` otherwise, unless a bench run
records its own verdict (below).

**The lookup** (:func:`proof_of`) is world-free: it reads the generated
verdict table, ``proven.VERDICTS`` -- read when called, never bound at
import, so a test may patch it -- and the generated class table,
``proven.CLASSES``, read the same way, and nothing else. The exact answer
is the first of these that applies, each naming its :attr:`Proof.reason`
(:data:`REASONS`):

1. no verdict pins the layout's digest: ``static``, ``unknown``;
2. none at this turn and hand: ``static``, ``frame``, naming the turns it
   ran at;
3. the verdict at this turn and hand ran another turned layout than the one
   that would stand here -- craft's turn of a state has moved since -- and
   says nothing of this one, pass or fail: ``static``, ``turned``, naming
   both digests and the command that runs it again --
   ``tools/probe_machines.py`` for a shipped verdict, and
   ``tools/bench_machine.py`` for one a bench file holds (family
   ``"local"``), reading the layout's box in the frame it was written by,
   at this turn and hand, with the verdict's scenarios;
4. the game failed it: ``static``, ``failed``, with :attr:`Proof.failed`
   set to the game's failure, which the writer refuses whatever ``proof=``
   says;
5. the verdict does not cover the site (``scenario.covers``): a layout
   holding dust meets the game's wire evaluator, which updates neighbors
   in an order the site's position fixes, so a verdict speaks for the
   hash classes and seamed residues it ran at -- ``static``, ``site``,
   naming the classes it ran at and this site's, or, at a seamed site, the
   shifts that put it on an interior one (``scenario.nearest_interior``);
6. the world's ``level.dat`` is at another DataVersion than the game that
   ran it: ``static``, ``newer_world`` where a newer game saved it,
   ``older_world`` where an older one did, and ``unversioned_world``
   where it names none;
7. a chunk the machine stands in is at another DataVersion: ``static``,
   ``chunk``, naming the first such chunk in sorted order and how many,
   since nothing here has shown the game's own fixer turns that chunk into
   the case that ran. ``contents_facts.carried`` says whether the newest
   game's fixer turned every case of a block entity's kind read at an
   older DataVersion into its own: that is what a block entity holds, and
   nothing of the chunk's blocks, so it lifts nothing here, and a
   machine's result names it after the proof line
   (``MachineResult.describe``);
8. otherwise ``run``, its reason ``""``.

A static proof says why, and which game's table it read: ``static, 26.3:
nothing here has run this layout in the game (layout a3f9c0e1d2b4...)``.

**The class path.** Where the exact answer is ``static`` for ``unknown``,
``frame`` or ``site``, and the lookup was given the layout's casing class
digests -- ``Circuit.class_digest()``, unturned, and
``placed_class_digest()``, as placed -- for a class the class table holds,
the layouts of that class the game ran are asked: its ``members``' verdicts
at this turn and hand, in member order, the layout's own among them where
it is one. The first of these answers:

c1. a member's verdict is no pass: ``static``, ``class`` -- the class is
    closed, since the generated facts do not tell its casings apart and the
    game did; :attr:`Proof.failed` stays None, since the game did not fail
    this layout;
c2. fewer than two passed: ``static``, ``class``: a class opens only once
    a second member has passed at this turn and hand;
c3. the class as placed here is not the class the game ran at this turn and
    hand (the class table's ``placed``): ``static``, ``turned``;
c4. no pass covers the site: ``static``, ``site``, step 5's sentence over
    the union of the passes' classes;
c5, c6. steps 6 and 7, their sentences and reasons;
c7. otherwise ``equivalent``, its reason ``""``, over the union of the
    passes' classes and seamed residues, with the first pass's scenarios.
    The class is open by every pass agreeing at the hash classes and
    residues each ran at; at this site the grant rests on the passes whose
    verdict covers it, and where only some do, the words name them and
    how many of the passes they are, and never the union's count as if one
    run had stood at all of it. The words end with whether this casing
    itself ran: not at all, not at this turn and hand, or at this turn and
    hand but not at this site.

The answer is the class path's where it is ``equivalent``, or where the
exact answer's reason is ``unknown`` (the class path says more), and the
exact answer otherwise; an exact pin wins over its class. A class table
holds a class only once two or more pins of it ran, and a table generated
before phase 3 holds none, so then no class is open. A ``Mix`` is picked at
the world cell, so a Mix-cased layout pins nothing and ``equivalent`` is
the most it earns, where every pick is of one class the table holds open.

**Feature flags.** The verdicts ran with the test server's flags --
every flag the game has but ``redstone_experiments`` and
``minecart_improvements`` (``GameTestServer.ENABLED_FEATURES``, javap,
26.3), which ``proven.FEATURES`` and ``proven.DISABLED`` record -- so they
ran with ``trade_rebalance`` on, which a vanilla world does not enable. It
changes villager trades alone and no block a phase-1 machine holds, so the
lookup compares no flag: a world that enables ``redstone_experiments`` is
the writer's own to refuse, at its check 4 (``PlanView.experimental``),
right after the first lookup. The first rule a flag changes -- a villager
rule, in phase M4 -- names its flags, and the lookup then gives ``static``
where the world and ``proven.FEATURES`` disagree on one of them; a keyword
added for it then moves no phase-1 call.

**The refusal** (:func:`refuse_proof`) is the one home of the words the
writer refuses a proof in: a layout the game failed whatever ``proof=``
says, and one below ``proof=``, with what to do by the proof's reason. It
never suggests opening a world in a newer game, which converts the
player's chunks one way.

**Verdict files** (:func:`merged_verdicts`). A session may read verdicts
beside the shipped table: a family file ``tools/probe_machines.py`` wrote,
or a bench file ``tools/bench_machine.py --record`` wrote for a session's
own layout (family ``"local"``, read by ``scenario.read_local_verdicts``,
which holds it to the shipped table's game, flags and driver, and to
passes alone) -- handed to ``Builder(verdicts=)``, or set on
``Builder.verdicts``. They are united
with the shipped table frame by frame of each layout: a frame only one side
holds is taken; a frame both hold is one verdict where the two agree on
everything the game was given and how it ran -- the turn and hand, the
outcome, the layout placed, the scenarios and their digests, whether it is
positional, the game and its DataVersion, the launches and the repeats --
its hash classes and seamed residues the union of both sides', and
deterministic where both are, keeping the shipped verdict's rule and
family; any other difference is refused, since a verdict file adds layouts
the game ran, and never overrides one it ran. So a bench run of a layout at
a seamed residue the shipped verdict never stood at earns ``run`` there,
and nowhere else it did not run.

Only this module's text may say that a layout ran -- the word scan of
``tests/test_machine_words.py`` holds every other machine module to that:
its words quote the verdict it read. A proof is a value, and printing one
-- ``str(proof)``, ``"<level>, <game>: <why>"`` -- is how a session says
what the game was asked.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import json
import os
import shlex
from collections.abc import Mapping
from typing import NamedTuple

from ....nbt import NBTError
from ...errors import Refused
from . import proven
from .scenario import (FACINGS, FRAMES, LOCAL_FAMILY, covers, hash_class,
                       nearest_interior, read_local_verdicts, read_verdicts)

__all__ = ["PROOF_LEVELS", "Proof", "REASONS", "merged_verdicts", "proof_of",
           "refuse_proof"]

#: The proof levels, strongest first. A result is its weakest part.
PROOF_LEVELS = ("run", "equivalent", "tiled", "model", "static")

#: Why a static proof is static (:attr:`Proof.reason`), and ``""`` for a
#: proof that is not: ``unknown`` (no verdict pins the layout), ``frame``
#: (none at this turn and hand), ``turned`` (the verdict ran another turned
#: layout or class), ``failed`` (the game failed it), ``site`` (no verdict
#: covers the site), ``class`` (its casing class is closed, or not yet
#: open), ``newer_world``, ``older_world`` and ``unversioned_world`` (a
#: newer game saved the world, an older one did, or ``level.dat`` names no
#: DataVersion), and ``chunk`` (a chunk it stands in is at another
#: DataVersion).
REASONS = ("", "unknown", "frame", "turned", "failed", "site", "class",
           "newer_world", "older_world", "unversioned_world", "chunk")


def _rank(level, what: str) -> int:
    """``level``'s place in :data:`PROOF_LEVELS`, 0 the strongest, or an
    ``NBTError`` naming ``what`` and the five."""
    if not isinstance(level, str) or level not in PROOF_LEVELS:
        raise NBTError(f"{what} is one of {', '.join(PROOF_LEVELS)} -- "
                       f"strongest first -- not {level!r}")
    return PROOF_LEVELS.index(level)


class Proof(NamedTuple):
    """How far the game has borne out one layout as it would stand at one
    site: its level, the game whose verdicts were read, the turn and hand,
    the digest looked up, the site's hash class, why, and the reason a
    static proof is static."""

    #: One of :data:`PROOF_LEVELS`; phase 3 makes ``"run"``,
    #: ``"equivalent"`` and ``"static"``.
    level: str
    #: ``proven.GAME_VERSION``, at every level: the game whose verdicts
    #: were read.
    game: str
    #: The placed frame's facing.
    facing: str
    #: Whether the placed frame mirrors.
    mirrored: bool
    #: The layout digest looked up: the unturned layout's.
    digest: str
    #: The site's interior hash class (``scenario.site_class``), or None at
    #: a seamed site.
    site_class: int | None
    #: How many hash classes the verdict found at this turn and hand
    #: covers -- for an answer of the class path, the union of the passing
    #: members' -- and 0 where none was found.
    classes: int
    #: That verdict's scenario names -- for an answer of the class path,
    #: the first passing member's -- and () where none was found.
    scenarios: tuple
    #: The game's failure, where the verdict at this turn and hand is a
    #: fail; None otherwise.
    failed: str | None
    #: One sentence: why this is the level.
    why: str
    #: Why a static proof is static, one of :data:`REASONS`; ``""`` for
    #: ``run`` and ``equivalent``.
    reason: str = ""

    def at_least(self, level: str) -> bool:
        """Whether this proof is ``level`` or stronger, by place in
        :data:`PROOF_LEVELS`. ``NBTError`` for a word that is none of the
        five."""
        return (_rank(self.level, "a proof's level")
                <= _rank(level, "a proof level"))

    def __str__(self) -> str:
        return f"{self.level}, {self.game}: {self.why}"


def _turn(facing: str, mirrored: bool) -> str:
    """A turn and hand in words: ``facing west``, ``facing west
    mirrored``."""
    return f"facing {facing} mirrored" if mirrored else f"facing {facing}"


def _listed(words: list) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


def _turns(entries) -> str:
    """The turns and hands a layout's verdicts ran at, in the order the
    table holds them: ``facing south and facing east mirrored``."""
    return _listed([_turn(v.facing, v.mirrored) for v in entries])


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _shifts(shifts) -> str:
    """Shifts in words: ``(3, 0, 0), (-1, 0, 0) or (0, 2, 0)``."""
    words = [str(shift) for shift in shifts]
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} or {words[-1]}"


def _scenarios(names) -> str:
    """A verdict's scenarios in words: ``its scenario on_off``."""
    names = list(names)
    if len(names) == 1:
        return f"its scenario {names[0]}"
    return f"its scenarios {_listed(names)}" if names else "its scenarios"


def _text(value, what: str) -> str:
    if not isinstance(value, str) or not value:
        raise NBTError(f"{what} is a layout digest, the hex text of its "
                       f"sha256, not {value!r}")
    return value


def _class_text(value, what: str) -> str | None:
    """A class digest as given: the hex text of its sha256, or None."""
    if value is not None and (not isinstance(value, str) or not value):
        raise NBTError(f"{what} is a casing class digest, the hex text of its "
                       f"sha256, or None where the layout marks no casing "
                       f"cell, not {value!r}")
    return value


def _at_frame(entries, facing: str, mirrored: bool):
    """The verdict of ``entries`` -- one layout's -- at the turn ``facing``
    and the hand ``mirrored``, or None where none is."""
    return next((v for v in entries
                 if v.facing == facing and v.mirrored == mirrored), None)


def _bench_held(found: Proof, verdicts=None) -> bool:
    """Whether the verdict a table holds for the layout and frame ``found``
    was looked up at is a bench file's (family ``"local"``), which
    ``tools/bench_machine.py`` runs again and ``tools/probe_machines.py``
    knows nothing of: the writer's refusals name the tool by it.
    ``verdicts`` is the table the lookup read, ``proven.VERDICTS`` -- read
    now -- where None. False where the table holds no verdict there."""
    table = proven.VERDICTS if verdicts is None else verdicts
    verdict = _at_frame(tuple(table.get(found.digest) or ()), found.facing,
                        found.mirrored)
    return verdict is not None and verdict.family == LOCAL_FAMILY


def _bench_rerun(verdict, game: str) -> str:
    """The command that runs the layout of ``verdict`` -- a bench file's,
    family ``"local"`` -- again, as ``tools/bench_machine.py`` takes it:
    the layout's box read in the frame it was written by, at the verdict's
    turn and hand, since read in the bench's default frame, facing south, a
    box written facing any other way pins another layout; ``--scenario``
    with the verdict's scenarios, since the bench records no run of its
    default ``idle``, which puts a machine to no work; and the verdict's
    rule as ``--name``, quoted for a shell as the bench quotes the command
    it records, since a bench file holds a layout at a frame under one
    rule. What a lookup with no world cannot know -- the world, the box,
    the frame's origin, the scenario files and the file recorded into --
    stands in angle brackets."""
    hand = " --mirrored" if verdict.mirrored else ""
    return (f"python tools/bench_machine.py <world> --box <its box> --frame "
            f"<its frame origin> {verdict.facing}{hand} --scenario <a file "
            f"holding {_scenarios(verdict.scenarios)}> --name "
            f"{shlex.quote(str(verdict.rule))} --version {game} --record <a "
            f"verdict file>")


def _uncovered(subject: str, turn: str, ran: int, site, reference,
               size) -> str:
    """Step 5's sentence: the game ran ``subject`` -- ``this layout``, or
    ``this casing class`` on the class path -- at ``ran`` hash classes, and
    not at this site's, or not at this seamed site."""
    if site.interior:
        count = _count(ran, "hash class", "hash classes")
        return (f"the game ran {subject} {turn} at {count}, "
                f"not at this site's ({site.index}): a layout holding "
                f"dust or a piston meets the game's updates in an order a "
                f"site's position fixes")
    shifts = nearest_interior(reference, size)
    moves = (f"moved by {_shifts(shifts)} it stands on an interior "
             f"site" if shifts else
             "and no site of this size is interior")
    return (f"this site is {site}: its footprint crosses a hash seam, "
            f"where the game did not run {subject} {turn}; {moves}")


def _versions(world_version, chunk_versions, game: str,
              data_version: int):
    """Steps 6 and 7: ``(reason, why)`` where ``level.dat`` or a chunk the
    machine stands in is at another DataVersion than ``data_version``, the
    game's that ran it, or None where neither is."""
    if world_version != data_version:
        if world_version is None:
            reason, saved = "unversioned_world", "names no DataVersion"
        else:
            reason = ("newer_world" if world_version > data_version
                      else "older_world")
            saved = f"was last saved by DataVersion {world_version}"
        return reason, (f"the world {saved}, and the game that ran this "
                        f"layout is {game} ({data_version})")
    if chunk_versions:
        other = sorted(chunk for chunk, version in chunk_versions.items()
                       if version != data_version)
        if other:
            first = other[0]
            more = ("" if len(other) == 1 else
                    f", one of {len(other)} chunks it stands in not at "
                    f"{data_version}")
            return "chunk", (
                f"chunk {first} is at DataVersion {chunk_versions[first]}"
                f"{more}, and the game ran this layout in {data_version} "
                f"chunks; nothing here has shown the {game} fixer turns that "
                f"chunk into the case that ran")
    return None


def _where(positional: bool, classes, seams, site) -> str:
    """Step 8's clause: where a run speaks for -- every site alike, the
    hash classes ``classes``, or this seamed site's residue among
    ``seams``."""
    if not positional:
        return ("at every site alike, since it holds no dust and no piston, "
                "whose updates go in an order a site's position fixes")
    if site.interior:
        ran = len(classes)
        return (f"at all {ran} hash classes (this site's is {site.index})"
                if ran == len(proven.ALL_CLASSES) else
                f"at {_count(ran, 'hash class', 'hash classes')}, this "
                f"site's ({site.index}) among them")
    count = len(seams)
    return (f"at this seamed site's residue (0x{site.residue:05x}), "
            + ("the one residue it ran at" if count == 1 else
               f"one of the {count} residues it ran at"))


def _spot(site) -> str:
    """This site, as a clause names it: its hash class where it is
    interior, and its residue where it is seamed."""
    if site.interior:
        return f"this site's hash class ({site.index})"
    return f"this seamed site's residue (0x{site.residue:05x})"


def _class_where(passes, covering, site) -> tuple:
    """Step c7's clauses, ``(where, which)``: where the passes ``passes`` of
    an open class speak for the site, and, where only some of them do --
    ``covering``, those whose verdict covers it -- which, else ``""``. The
    class opens by every pass agreeing at its own hash classes and
    residues; at this site the grant rests on the passes that stood
    there, and the words name them rather than the union."""
    if not all(v.positional for v in passes):
        return _where(False, (), (), site), ""
    if len(covering) == len(passes):
        if site.interior and all(len(v.classes) == len(proven.ALL_CLASSES)
                                 for v in passes):
            return _where(True, proven.ALL_CLASSES, (), site), ""
        return f"each of them at {_spot(site)}", ""
    names = _listed(list(dict.fromkeys(str(v.rule) for v in covering)))
    return "", (f"of these, only {names} ran at {_spot(site)}, "
                f"{len(covering)} of the {len(passes)} passes")


def proof_of(digest, *, facing, mirrored, placed, reference, size,
             world_version, chunk_versions=None, verdicts=None,
             class_digest=None, placed_class=None, classes=None) -> Proof:
    """The proof of the layout ``digest`` -- the unturned layout's,
    ``Circuit.layout_digest()``, which every verdict is pinned to -- as it
    would stand placed by a frame of ``facing`` and ``mirrored``.

    ``placed`` is the digest of the turned layout about to be written
    (``placed.placed_digest()``); ``reference`` and ``size`` are its site,
    the world cell of the low corner of its cells (``placed.corner()``)
    and the size of the cells' box. ``world_version`` is the DataVersion
    ``level.dat`` names (None where it names none); ``chunk_versions``, a
    mapping of chunk ``(x, z)`` to DataVersion, the chunks the machine
    stands in, or None before any is read. ``verdicts`` is a table of
    ``proven.VERDICTS``'s shape, ``{digest: (Verdict, ...)}`` -- a
    Builder's, the shipped table with its verdict files merged in
    (:func:`merged_verdicts`) -- and ``proven.VERDICTS`` is read when this
    is called where none is given.

    ``class_digest`` and ``placed_class`` are the layout's casing class
    digests, unturned and as placed (``placed.class_digest()``,
    ``placed.placed_class_digest()``), given together or not at all;
    ``classes`` is a table of ``proven.CLASSES``'s shape, ``{class digest:
    CasingClass(members, placed)}``, and where None
    ``getattr(proven, "CLASSES", {})``, read when this is called, so a
    table generated before phase 3, which holds none, opens no class.

    The first of the eight steps the module docstring lists that applies
    gives the exact answer, and the class path is asked after it where the
    module docstring says; ``game`` is ``proven.GAME_VERSION`` at every
    level, and :attr:`Proof.reason` says why a static answer is static.
    ``NBTError`` for a facing that is no compass word, a ``mirrored`` that
    is no bool, a digest that is no text, a reference or a size that is no
    cell (``scenario.hash_class``'s refusal), a ``world_version`` that is
    neither a whole number nor None, a ``chunk_versions``, a ``verdicts``
    or a ``classes`` that is no mapping, a class digest that is no text,
    and one class digest given without the other."""
    digest = _text(digest, "digest=")
    placed = _text(placed, "placed=")
    if not isinstance(facing, str) or facing not in FACINGS:
        raise NBTError(f"facing= is a compass word, one of "
                       f"{', '.join(FACINGS)}, not {facing!r}")
    if not isinstance(mirrored, bool):
        raise NBTError(f"mirrored= is True or False, not {mirrored!r}")
    site = hash_class(reference, size)
    if world_version is not None and (isinstance(world_version, bool)
                                      or not isinstance(world_version, int)):
        raise NBTError(f"world_version= is the DataVersion level.dat names, "
                       f"a whole number, or None where it names none, not "
                       f"{world_version!r}")
    if chunk_versions is not None and not hasattr(chunk_versions, "items"):
        raise NBTError(f"chunk_versions= maps each chunk (x, z) the machine "
                       f"stands in to its DataVersion, not "
                       f"{type(chunk_versions).__name__}")
    table = proven.VERDICTS if verdicts is None else verdicts
    if not hasattr(table, "get"):
        raise NBTError(f"verdicts= is a table of verdicts by layout digest, "
                       f"as proven.VERDICTS is, not {type(table).__name__}")
    class_digest = _class_text(class_digest, "class_digest=")
    placed_class = _class_text(placed_class, "placed_class=")
    if (class_digest is None) != (placed_class is None):
        which = "class_digest=" if placed_class is None else "placed_class="
        raise NBTError(f"class_digest= and placed_class= are the layout's "
                       f"class digests, unturned and as placed, given "
                       f"together: {which} came alone")
    kinds = getattr(proven, "CLASSES", {}) if classes is None else classes
    if not hasattr(kinds, "get"):
        raise NBTError(f"classes= is a table of casing classes by class "
                       f"digest, as proven.CLASSES is, not "
                       f"{type(kinds).__name__}")
    game = proven.GAME_VERSION
    data_version = proven.DATA_VERSION
    turn = _turn(facing, mirrored)

    def proof(level: str, why: str, reason: str, verdict=None, failed=None,
              ran=None, scenarios=None) -> Proof:
        return Proof(level, game, facing, mirrored, digest, site.index,
                     (0 if verdict is None else len(verdict.classes))
                     if ran is None else ran,
                     (() if verdict is None else tuple(verdict.scenarios))
                     if scenarios is None else tuple(scenarios),
                     failed, why, reason)

    def exact() -> Proof:
        """Steps 1 to 8, each ``why`` as it has always been."""
        entries = tuple(table.get(digest) or ())
        if not entries:
            return proof("static", f"nothing here has run this layout in "
                                   f"the game (layout {digest[:12]}...)",
                         "unknown")
        verdict = _at_frame(entries, facing, mirrored)
        if verdict is None:
            return proof("static", f"the game ran this layout "
                                   f"{_turns(entries)}, and never {turn}",
                         "frame")
        if verdict.placed != placed:
            if verdict.family == LOCAL_FAMILY:
                command = _bench_rerun(verdict, game)
            else:
                command = (f"python tools/probe_machines.py --version {game} "
                           f"--rule {verdict.rule}")
            return proof("static", (
                f"the game ran this layout {turn} as "
                f"{verdict.placed[:12]}..., and here it would stand as "
                f"{placed[:12]}...: craft's turn of a state has moved since, "
                f"so that verdict says nothing of this layout; to run it "
                f"again: {command}"), "turned",
                verdict)
        if verdict.outcome != "pass":
            failed = verdict.failed or (f"the verdict says "
                                        f"{verdict.outcome!r} and names no "
                                        f"observation")
            return proof("static", f"the game ran this layout {turn}, and it "
                                   f"failed {failed}", "failed", verdict,
                         failed)
        if not covers(verdict, reference, size):
            return proof("static", _uncovered(
                "this layout", turn, len(verdict.classes), site, reference,
                size), "site", verdict)
        stale = _versions(world_version, chunk_versions, game, data_version)
        if stale is not None:
            reason, why = stale
            return proof("static", why, reason, verdict)
        where = _where(verdict.positional, verdict.classes, verdict.seams,
                       site)
        return proof("run", (f"the game ran this exact layout {turn}, "
                             f"{where}, and {_scenarios(verdict.scenarios)} "
                             f"came out as the rule says"), "", verdict)

    def by_class(kind, pinned) -> Proof | None:
        """The class path, c1 to c7, over the class ``kind`` holds; None
        where it holds no turned class digest at this turn and hand, and so
        does not hold this frame open. ``pinned`` is the exact answer, which
        says whether this casing itself ran, and where."""
        ran = []
        for member in kind.members:
            found = _at_frame(tuple(table.get(member) or ()), facing,
                              mirrored)
            if found is not None:
                ran.append(found)
        closed = next((v for v in ran if v.outcome != "pass"), None)
        if closed is not None:
            failed = closed.failed or (f"the verdict says "
                                       f"{closed.outcome!r} and names no "
                                       f"observation")
            return proof("static", (
                f"a layout of this one's casing class failed in the game "
                f"{turn} ({closed.rule}: {failed}), so the class is closed: "
                f"the generated facts do not tell its casings apart, and the "
                f"game did"), "class")
        passes = ran
        union = frozenset().union(*(v.classes for v in passes))
        first = passes[0].scenarios if passes else ()
        if len(passes) < 2:
            return proof("static", (
                f"the game ran {_count(len(passes), 'layout', 'layouts')} of "
                f"this one's casing class {turn}, and a class opens only once "
                f"a second has passed there"), "class", ran=len(union),
                scenarios=first)
        turned = next((entry[2] for entry in kind.placed
                       if (entry[0], entry[1]) == (facing, mirrored)), None)
        if turned is None:
            return None
        if turned != placed_class:
            return proof("static", (
                f"the game ran this casing class {turn} as {turned[:12]}..., "
                f"and here it would stand as {placed_class[:12]}...: craft's "
                f"turn of a state has moved since, so those verdicts say "
                f"nothing of this layout; to run it again: python "
                f"tools/probe_machines.py --version {game} --rule "
                f"{passes[0].rule}"), "turned", ran=len(union),
                scenarios=first)
        if not any(covers(v, reference, size) for v in passes):
            return proof("static", _uncovered(
                "this casing class", turn, len(union), site, reference, size),
                "site", ran=len(union), scenarios=first)
        stale = _versions(world_version, chunk_versions, game, data_version)
        if stale is not None:
            reason, why = stale
            return proof("static", why, reason, ran=len(union),
                         scenarios=first)
        rules = _listed(list(dict.fromkeys(str(v.rule) for v in passes)))
        covering = [v for v in passes if covers(v, reference, size)]
        where, which = _class_where(passes, covering, site)
        if pinned.reason == "site":
            own = (f"this casing itself was run {turn}, but not at "
                   f"{_spot(site)}")
        elif pinned.reason == "frame":
            own = f"this casing itself was not run {turn}"
        else:
            own = "this casing itself was not run"
        head = (f"the game ran {len(passes)} layouts equal to this one in "
                f"every generated record but their casing ({rules}) {turn}")
        said = f"{_scenarios(first)} came out as each rule says"
        why = (f"{head}, {where}, and {said}; {own}" if not which else
               f"{head}, and {said}; {which}; {own}")
        return proof("equivalent", why, "", ran=len(union),
                     scenarios=first)

    found = exact()
    if (found.level != "static" or found.reason not in ("unknown", "frame",
                                                        "site")
            or class_digest is None):
        return found
    kind = kinds.get(class_digest)
    if kind is None:
        return found
    classed = by_class(kind, found)
    if classed is None:
        return found
    if classed.level == "equivalent" or found.reason == "unknown":
        return classed
    return found


#: What :func:`refuse_proof` says to do, by :attr:`Proof.reason`, where the
#: proof is below the level asked for and the reason is not one whose words
#: name the tool that runs the layout again (``unknown``, ``frame``,
#: ``turned``, ``site`` and ``""``). Each is formatted with ``game`` and
#: ``dv``, the game whose verdicts the library holds and its DataVersion.
_HOW = {
    "class": ("A casing class is open at a turn and hand only while the "
              "game has passed at least two layouts of it there and failed "
              "none (tools/probe_machines.py runs the catalog's); run this "
              "one with tools/bench_machine.py --record, its verdict file "
              "handed to Builder(verdicts=), or pass proof='static' to build "
              "it on the static checks alone"),
    "newer_world": ("This library's verdicts are of Minecraft {game} "
                    "(DataVersion {dv}), and a newer game saved the world: "
                    "until a release carries that game's verdicts, pass "
                    "proof='static' to build it on the static checks alone, "
                    "which are {game}'s too; or, in a checkout with that game "
                    "installed, redo the game runs for it (CLAUDE.md, "
                    "\"Verifying\": the steps after a game update, ending in "
                    "tools/probe_machines.py --all), after which "
                    "tools/bench_machine.py --record records a layout of your "
                    "own"),
    "older_world": ("This library's verdicts are of Minecraft {game} "
                    "(DataVersion {dv}) alone, and no tool here runs a layout "
                    "in another game: pass proof='static' to build it on the "
                    "static checks alone"),
    "chunk": ("The game ran it in DataVersion {dv} chunks alone, and no tool "
              "here runs a layout in a chunk of another: stand it in chunks "
              "at DataVersion {dv}, or pass proof='static' to build it on "
              "the static checks alone"),
}
_HOW["unversioned_world"] = _HOW["older_world"]


def refuse_proof(found, level, what, table=None) -> None:
    """Refuse a proof, as the writer's checks 3 and 7 do, or return: a
    layout the game failed whatever ``level`` says, and one below
    ``level``, each a ``Refused`` whose one fault is the failure or
    ``str(found)``. ``what`` names the machine (``machine 'lamp
    switch'``); ``table`` is the verdict table the lookup read,
    ``proven.VERDICTS`` -- read now -- where None.

    What to do is said by ``found.reason``: for a layout the game has not
    run as it would stand -- ``unknown``, ``frame``, ``turned``, ``site``
    -- the tool that runs it, ``tools/bench_machine.py`` where the verdict
    at its turn and hand in ``table`` is a bench file's, and
    ``tools/probe_machines.py`` otherwise, with the bench beside it for a
    layout the probe does not know; for a closed casing class, that a
    class is open at a frame only while at least two layouts of it have
    passed there and none has failed -- true alike of a class one of whose
    layouts failed and of one with fewer than two passes, which share the
    reason -- and the bench to run this one; for a world or a
    chunk another game saved, ``proof='static'``, and for a newer game the
    steps after a game update in ``CLAUDE.md``. It never suggests opening a
    world in a newer game: that converts the player's chunks one way."""
    bench = _bench_held(found, table)
    if found.failed is not None:
        tool = ("tools/bench_machine.py" if bench
                else "tools/probe_machines.py")
        raise Refused(
            f"{what} failed in the game: {found.failed}. The layout does "
            f"not do what its rule says, and proof= does not reach a "
            f"layout the game has failed; {tool} runs it again. Nothing "
            f"was written", faults=[found.failed])
    if found.at_least(level):
        return
    reason = getattr(found, "reason", "")
    if reason in _HOW:
        how = _HOW[reason].format(game=found.game, dv=proven.DATA_VERSION)
    elif bench:
        how = ("Run it with tools/bench_machine.py --record, its "
               "verdict file handed to Builder(verdicts=), or pass "
               "proof='static' to build it on the static checks "
               "alone")
    else:
        how = ("Run it with tools/probe_machines.py, or pass "
               "proof='static' to build it on the static checks "
               "alone; a layout the probe does not know -- a "
               "session's own, or a rule in another casing -- is run "
               "with tools/bench_machine.py --record, its verdict "
               "file handed to Builder(verdicts=)")
    raise Refused(
        f"{what} has not been run in the game as it would stand here "
        f"-- {found}. {how}. Nothing was written", faults=[str(found)])


# --------------------------------------------------------------------------
# Verdict files
# --------------------------------------------------------------------------

#: What two verdicts of one layout at one frame must agree on to be one
#: verdict: everything the game was given and how it ran, but the hash
#: classes and seamed residues it ran at. A rule and a family are never
#: compared: a bench file's family is always ``"local"`` and its rule the
#: bench's ``--name``.
_KEY = ("facing", "mirrored", "outcome", "placed", "scenarios",
        "scenario_digests", "positional", "game", "data_version", "launches",
        "repeats")


def _shown(field: str, value) -> str:
    """A verdict's ``field`` in a refusal's words: a digest by its first
    twelve hex digits, scenarios by name."""
    if field == "placed":
        return f"{str(value)[:12]}..."
    if field == "scenario_digests":
        return (", ".join(f"{str(digest)[:12]}..." for digest in value)
                or "none")
    if field == "scenarios":
        return ", ".join(str(name) for name in value) or "none"
    return str(value)


def _given(given) -> dict:
    """The verdicts ``given`` holds, by layout digest: a file's, read as
    its family is -- a bench file by ``scenario.read_local_verdicts``, any
    other by ``scenario.read_verdicts`` -- or a table's, each entry held to
    a table's shape."""
    if isinstance(given, (str, os.PathLike)):
        source = os.fspath(given)
        try:
            with open(source, encoding="utf-8") as handle:
                data = json.load(handle)
        except ValueError:
            data = None     # read_verdicts names what does not read
        family = data.get("family") if isinstance(data, Mapping) else None
        if family == LOCAL_FAMILY:
            return read_local_verdicts(source)
        return read_verdicts(source)
    if not isinstance(given, Mapping):
        raise NBTError(f"verdicts= is a verdict file tools/probe_machines.py "
                       f"or tools/bench_machine.py --record wrote, or a table "
                       f"of verdicts by layout digest, not "
                       f"{type(given).__name__}")
    found = {}
    for pin, entries in given.items():
        if not isinstance(pin, str) or not pin:
            raise NBTError(f"verdicts= holds {pin!r} as a layout digest: a "
                           f"table of verdicts is keyed by the hex text of "
                           f"each layout's sha256")
        if isinstance(entries, (str, bytes, Mapping)) or not hasattr(
                entries, "__iter__"):
            raise NBTError(f"verdicts= holds {entries!r} for layout "
                           f"{pin[:12]}...: a table of verdicts maps each "
                           f"layout digest to a tuple of its verdicts")
        entries = tuple(entries)
        for entry in entries:
            if not isinstance(entry, proven.Verdict):
                raise NBTError(f"verdicts= holds {entry!r} for layout "
                               f"{pin[:12]}...: a table of verdicts holds "
                               f"proven.Verdict values")
        found[pin] = entries
    return found


def merged_verdicts(given, *, onto=None) -> dict | None:
    """The verdict table a Builder handed ``given`` reads: ``given`` united
    with ``proven.VERDICTS`` as it stands at the call -- or, with
    ``onto``, with that table instead, which is how a Builder takes one
    more file into what it holds -- or None where ``given`` is None: the
    shipped table, read when each lookup is made.

    ``given`` is a path to a family-format verdict file -- one
    ``tools/probe_machines.py`` wrote, read by ``scenario.read_verdicts``,
    or a bench file ``tools/bench_machine.py --record`` wrote, whose family
    is ``"local"``, read by ``scenario.read_local_verdicts`` with every
    check it makes -- or a table ``{layout digest: (Verdict, ...)}``,
    taken as given. Every verdict must name ``proven.GAME_VERSION`` and
    ``proven.DATA_VERSION``.

    Merged frame by frame of each layout (the module docstring has the
    rule): a frame only one side holds is taken, a frame both hold equally
    is one, and two verdicts of one frame that agree on everything the
    game was given and how it ran are one, keeping the held verdict's rule,
    family and failure, its hash classes and seamed residues the union of
    both and deterministic where both are. The result maps every layout
    either side pins to its verdicts in ``scenario.FRAMES`` order: a new
    dict each call, and nothing given or held is changed.

    Refused, each an ``NBTError``: a value that is no path, no table and
    not None; a table holding anything but ``proven.Verdict`` values by
    layout digest; a file the readers refuse (their words); a verdict of
    another game; and a verdict for a frame the other side holds
    otherwise, naming the first field of the two that differs."""
    if given is None:
        return None
    found = _given(given)
    game, version = proven.GAME_VERSION, proven.DATA_VERSION
    for pin in sorted(found):
        for verdict in found[pin]:
            if verdict.game != game or verdict.data_version != version:
                raise NBTError(f"verdicts= holds verdicts of game "
                               f"{verdict.game} (DataVersion "
                               f"{verdict.data_version}), and this library's "
                               f"are {game}'s: a verdict names its game")
    base = proven.VERDICTS if onto is None else onto
    if not isinstance(base, Mapping):
        raise NBTError(f"onto= is a table of verdicts by layout digest, as "
                       f"proven.VERDICTS is, not {type(base).__name__}")
    holder = "the shipped table" if onto is None else "the table it joins"
    merged = {pin: list(entries) for pin, entries in base.items()}
    for pin in sorted(found):
        held = merged.setdefault(pin, [])
        for verdict in found[pin]:
            frame = (verdict.facing, verdict.mirrored)
            at = next((index for index, have in enumerate(held)
                       if (have.facing, have.mirrored) == frame), None)
            if at is None:
                held.append(verdict)
                continue
            have = held[at]
            if have == verdict:
                continue
            differs = next((field for field in _KEY
                            if getattr(have, field)
                            != getattr(verdict, field)), None)
            if differs is not None:
                hand = " mirrored" if verdict.mirrored else ""
                raise NBTError(
                    f"verdicts= holds a verdict for layout {pin[:12]}... "
                    f"facing {verdict.facing}{hand} that {holder} holds "
                    f"otherwise ({differs} "
                    f"{_shown(differs, getattr(verdict, differs))} against "
                    f"{_shown(differs, getattr(have, differs))}): a verdict "
                    f"file adds layouts the game ran, and never overrides one "
                    f"it ran")
            held[at] = have._replace(
                classes=frozenset(have.classes) | frozenset(verdict.classes),
                seams=frozenset(have.seams) | frozenset(verdict.seams),
                deterministic=have.deterministic and verdict.deterministic)
    order = {frame: index for index, frame in enumerate(FRAMES)}
    return {pin: tuple(sorted(entries, key=lambda v: order.get(
                (v.facing, v.mirrored), len(order))))
            for pin, entries in sorted(merged.items())}
