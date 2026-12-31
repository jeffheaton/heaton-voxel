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
                 the generated facts cannot tell apart, or a tiled rule's
                 count that ran, an item of its item class for another
``tiled``        every unit and unit pair of a tiled rule ran, at counts
                 1, 2 and 3; this count did not (the tiled path, below)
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

**The tiled path.** A rule made of copies of one unit (``Circuit.tiles``)
is run by the game at counts 1, 2 and 3, and its tiling -- head, unit and
tail, the same text at every count (``Circuit.tiling_text``) -- is pinned
by its tiling digest in the generated tiling table, ``proven.TILINGS``,
read when called as the class table is: ``{tiling digest: Tiling(counts,
placed, fillings)}``, where ``counts`` is ``((count, layout digest),
...)``, each count's pin, sorted by count; ``placed`` is ``(facing,
mirrored, placed tiling digest)`` at each turn and hand the tiling stood
in, in FRAMES order; and ``fillings`` the distinct unit fillings
(:func:`unit_fillings`) of the passes, each a sorted tuple of item ids,
sorted. A table generated before the tiled rules holds no ``TILINGS``,
and reads as an empty table. Where the answer so far -- the exact one and
the class path's -- is not ``equivalent``, the exact answer is ``static``
for ``unknown``, ``frame`` or ``site``, and the lookup was given the
layout's tiling digests and tiles for a tiling the table holds, the counts
the game ran of it are asked: each count's verdict at this turn and hand.
The first of these answers:

t1. a count's verdict is no pass: ``static``, ``tiling`` --
    :attr:`Proof.failed` stays None, since the game did not fail this
    layout;
t2. counts 1, 2 and 3 have not each passed: ``static``, ``tiling``,
    naming the counts that have;
t3. the tiling as placed here is not the one the game ran at this turn and
    hand (the table's ``placed``): ``static``, ``turned``;
t4. the passes are positional and one of the three did not stand at all
    256 hash classes, or this site is seamed: ``static``, ``site``, the
    second naming the shifts onto an interior site
    (``scenario.nearest_interior``) -- a count that did not run stood at no
    residue, and a longer row is seamed more often;
t5. steps 6 and 7, their sentences and reasons;
t6. its units hold items of the tiling's item class (``Tiles.items``)
    that no passing unit held, and fewer than two distinct fillings
    holding any of the class passed: ``static``, ``class`` -- the item
    class opens, as a casing class does, on its second filling;
t7. its count ran and passed here, at this site, so only which items of
    the class its units hold differs: ``equivalent``;
t8. otherwise ``tiled``: the game ran this tiling at 1, 2 and 3 units, and
    this count did not run -- or, where this layout or its count was run at
    this turn and hand but not at this site, says so.

The answer is the tiled path's where it is ``tiled`` or ``equivalent``, or
where the answer so far is the exact one and its reason ``unknown``, and
the answer so far otherwise. A layout that declares no tiles is never
asked it, so no answer of a layout before the tiled rules moves.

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

**The proof's subject** (:func:`proof_subject`). A machine whose flight
spends a charge is run by the game only in its obsidian shell
(``Circuit.shelled()``), so its proof is the shell's: the writer looks up
the shelled layout, at the site of the shell's box, with ``shell=True``,
and :attr:`Proof.shell` says so -- ``str(proof)`` ends ``, in an obsidian
shell``, and :func:`refuse_proof` names the shell where it names the
layout. Every other machine is its own subject.

**A staged proof.** A rule whose mobs no copy stood sixteen a row at every
hash class could carry declares stages (its ``stages()``): scenarios the
probe runs one copy an execution at ten interior classes, each stimulus of
which a signal scenario that ran at every class holds too, its record
marked ``"stage": true`` and its frame named in the generated
``proven.STAGED``. Its proof is still ``run`` where the eight steps give
``run``, :attr:`Proof.staged` the stage names, said ``run, staged,
<game>: ...``; ``PROOF_LEVELS`` is as it was, so the default ``proof=``
takes a staged machine (``staged=``, read with ``getattr(proven,
"STAGED", {})``).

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

__all__ = ["PROOF_LEVELS", "Proof", "REASONS", "TILED_COUNTS",
           "merged_verdicts", "proof_of", "proof_subject", "refuse_proof",
           "unit_fillings"]

#: The proof levels, strongest first. A result is its weakest part.
PROOF_LEVELS = ("run", "equivalent", "tiled", "model", "static")

#: Why a static proof is static (:attr:`Proof.reason`), and ``""`` for a
#: proof that is not: ``unknown`` (no verdict pins the layout), ``frame``
#: (none at this turn and hand), ``turned`` (the verdict ran another turned
#: layout or class), ``failed`` (the game failed it), ``site`` (no verdict
#: covers the site), ``class`` (its casing class is closed, or not yet
#: open), ``newer_world``, ``older_world`` and ``unversioned_world`` (a
#: newer game saved the world, an older one did, or ``level.dat`` names no
#: DataVersion), ``chunk`` (a chunk it stands in is at another
#: DataVersion), and ``tiling`` (a count of its tiling failed, or counts 1,
#: 2 and 3 have not each passed, at this turn and hand). A tiling's item
#: class not yet open is ``class``, as a casing class's is.
REASONS = ("", "unknown", "frame", "turned", "failed", "site", "class",
           "newer_world", "older_world", "unversioned_world", "chunk",
           "tiling")

#: The counts a tiling must have passed at a turn and hand before any other
#: count of it is ``tiled`` there: every unit alone, beside one other, and
#: between two.
TILED_COUNTS = (1, 2, 3)

#: What the words of a ``class`` proof the tiled path gives say, and a
#: casing class's never do: how :func:`refuse_proof` tells the two apart.
_ITEM_CLASS = "item class"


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

    #: One of :data:`PROOF_LEVELS`; the lookup makes ``"run"``,
    #: ``"equivalent"``, ``"tiled"`` and ``"static"``.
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
    #: members', and of the tiled path, of the passing counts', or at a
    #: count that ran, that count's own -- and 0 where none was found.
    classes: int
    #: That verdict's scenario names -- for an answer of the class path,
    #: the first passing member's, and of the tiled path, every passing
    #: count's, each once in count order, or at a count that ran, that
    #: count's own -- and () where none was found.
    scenarios: tuple
    #: The game's failure, where the verdict at this turn and hand is a
    #: fail; None otherwise.
    failed: str | None
    #: One sentence: why this is the level.
    why: str
    #: Why a static proof is static, one of :data:`REASONS`; ``""`` for
    #: ``run`` and ``equivalent``.
    reason: str = ""
    #: The names of the stages that stand in this verdict at this turn and
    #: hand (``proven.STAGED``), sorted, where the proof is ``run`` and its
    #: rule declares stages: scenarios whose mobs no copy stood at every
    #: class could carry, run one copy an execution at ten interior classes,
    #: their stimuli met by the signal scenarios that ran at every class.
    #: ``()`` for every other proof. Before :attr:`shell`, which is last.
    staged: tuple = ()
    #: Whether the layout looked up is a shelled one
    #: (``Circuit.shelled()``), the obsidian box the game runs a machine
    #: in whose flight spends a charge (:func:`proof_subject`): its
    #: verdicts are of that box, and its site the box's. False for every
    #: other layout.
    shell: bool = False

    def at_least(self, level: str) -> bool:
        """Whether this proof is ``level`` or stronger, by place in
        :data:`PROOF_LEVELS`. ``NBTError`` for a word that is none of the
        five."""
        return (_rank(self.level, "a proof's level")
                <= _rank(level, "a proof level"))

    def __str__(self) -> str:
        shell = ", in an obsidian shell" if self.shell else ""
        staged = ", staged" if self.staged else ""
        return f"{self.level}{staged}, {self.game}: {self.why}{shell}"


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


def _came_out(passes) -> str:
    """What a tiling's passes, one for each of :data:`TILED_COUNTS` in its
    order, showed: ``its scenarios falls and walks came out as the rule says
    at 1 unit, and spawns at each``. A rule may ask one count what it does
    not ask another, so each scenario is said at the counts that ran it."""
    ran: dict = {}
    for name in dict.fromkeys(name for v in passes for name in v.scenarios):
        at = tuple(count for count, v in zip(TILED_COUNTS, passes)
                   if name in v.scenarios)
        ran.setdefault(at, []).append(name)
    said = []
    for at, names in ran.items():
        where = ("each" if at == TILED_COUNTS else
                 f"{_listed([str(n) for n in at])} "
                 f"{'unit' if at == (1,) else 'units'}")
        said.append(f"{_scenarios(names)} came out as the rule says at "
                    f"{where}" if not said else f"{_listed(names)} at {where}")
    return ", and ".join(said) or "its scenarios came out as the rule says " \
        "at each"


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


def _tiling_text(value, what: str) -> str | None:
    """A tiling digest as given: the hex text of its sha256, or None."""
    if value is not None and (not isinstance(value, str) or not value):
        raise NBTError(f"{what} is a tiling digest, the hex text of its "
                       f"sha256, or None where the layout declares no tiles, "
                       f"not {value!r}")
    return value


def _tiles_given(value) -> tuple | None:
    """``tiles=`` as given -- ``(count, fillings)``, the layout's count of
    units and :func:`unit_fillings` of it -- with its fillings as tuples,
    or None."""
    if value is None:
        return None
    words = (f"tiles= is the layout's count of units and its unit fillings, "
             f"(count, fillings) -- (circuit.tiles.count, "
             f"unit_fillings(circuit)) -- not {value!r}")
    if isinstance(value, (str, bytes, Mapping)):
        raise NBTError(words)
    try:
        count, fillings = value
    except (TypeError, ValueError):
        raise NBTError(words) from None
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise NBTError(words)
    if isinstance(fillings, (str, bytes, Mapping)) or not hasattr(
            fillings, "__iter__"):
        raise NBTError(words)
    held = []
    for filling in fillings:
        if isinstance(filling, (str, bytes, Mapping)) or not hasattr(
                filling, "__iter__"):
            raise NBTError(words)
        filling = tuple(filling)
        if not all(isinstance(item, str) and item for item in filling):
            raise NBTError(words)
        held.append(filling)
    if len(held) not in (0, count):
        raise NBTError(f"tiles= holds a filling for each of its {count} "
                       f"units, or none where its tiles name no item class "
                       f"(unit_fillings), not {len(held)}")
    return count, tuple(held)


def _tiling_entry(entry, tiling: str):
    """A ``proven.TILINGS`` entry as read: ``(counts, placed, fillings)``,
    its counts a dict of count to layout digest, its placed tiling digests
    ``(facing, mirrored, digest)`` triples and its fillings tuples of item
    ids. ``NBTError`` naming the shape where it is not one."""
    words = (f"tilings= holds, for the tiling {tiling[:12]}..., a "
             f"Tiling(counts, placed, fillings) as proven.TILINGS does -- "
             f"counts ((count, layout digest), ...), placed ((facing, "
             f"mirrored, placed tiling digest), ...) and fillings ((item id, "
             f"...), ...) -- not {entry!r}")
    try:
        counts, placed, fillings = (entry.counts, entry.placed,
                                    entry.fillings)
    except AttributeError:
        raise NBTError(words) from None
    try:
        counts = dict(counts)
        placed = tuple(tuple(item) for item in placed)
        fillings = tuple(tuple(filling) for filling in fillings)
    except (TypeError, ValueError):
        raise NBTError(words) from None
    if not all(isinstance(n, int) and not isinstance(n, bool) and n >= 1
               and isinstance(d, str) and d for n, d in counts.items()):
        raise NBTError(words)
    if not all(len(item) == 3 and isinstance(item[0], str)
               and isinstance(item[1], bool) and isinstance(item[2], str)
               for item in placed):
        raise NBTError(words)
    if not all(isinstance(item, str) and item
               for filling in fillings for item in filling):
        raise NBTError(words)
    return counts, placed, fillings


def _units(n: int) -> str:
    return _count(n, "unit", "units")


def _at_frame(entries, facing: str, mirrored: bool):
    """The verdict of ``entries`` -- one layout's -- at the turn ``facing``
    and the hand ``mirrored``, or None where none is."""
    return next((v for v in entries
                 if v.facing == facing and v.mirrored == mirrored), None)


def _stages_at(entries, facing: str, mirrored: bool) -> tuple:
    """The stage names a ``STAGED`` entry -- ``((facing, mirrored, (names,
    ...)), ...)``, or None where the table names no such layout -- holds
    at this turn and hand, sorted, or ``()``. ``NBTError`` for an entry
    otherwise shaped."""
    if entries is None:
        return ()
    shaped = isinstance(entries, tuple) and all(
        isinstance(entry, tuple) and len(entry) == 3
        and entry[0] in FACINGS and isinstance(entry[1], bool)
        and isinstance(entry[2], tuple) and entry[2]
        and all(isinstance(name, str) and name for name in entry[2])
        for entry in entries)
    if not shaped:
        raise NBTError(f"a STAGED entry is a tuple of (facing, mirrored, "
                       f"(stage names, ...)), not {entries!r}")
    for entry_facing, entry_mirrored, names in entries:
        if (entry_facing, entry_mirrored) == (facing, mirrored):
            return tuple(sorted(names))
    return ()


def _staged_why(turn: str, where: str, scenarios, stages) -> str:
    """Step 8's sentence for a staged run: the signal scenarios -- the
    verdict's scenarios that are no stage -- at ``where``, which is all
    the classes and residues the verdict ran at, and the stages
    ``stages`` apart, since each ran one copy an execution at ten
    interior classes, ten copies a frame, its stimuli held met by a
    signal scenario's (``tools/probe_machines.py``'s gate 11)."""
    signals = [name for name in scenarios if name not in stages]
    said = (f"its signal scenario {signals[0]}" if len(signals) == 1 else
            f"its signal scenarios {_listed(signals)}")
    kind = "stage" if len(stages) == 1 else "stages"
    return (f"the game ran this exact layout {turn}, {where}, and {said} "
            f"came out as the rule says; its {kind} {_listed(list(stages))} "
            f"ran apart, one copy an execution at ten interior classes, ten "
            f"copies a frame, and came out as the rule says, each of "
            f"{'its' if len(stages) == 1 else 'their'} stimuli met by a "
            f"signal scenario's")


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
             class_digest=None, placed_class=None, classes=None,
             tiling=None, placed_tiling=None, tiles=None,
             tilings=None, staged=None, shell=False) -> Proof:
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

    ``tiling``, ``placed_tiling`` and ``tiles`` are a tiled layout's, given
    together or not at all: its tiling digests, unturned and as placed
    (``placed.tiling_digest()``, ``placed.placed_tiling_digest()``), and
    ``(count, fillings)``, its count of units and what each unit holds of
    the item class (``(placed.tiles.count, unit_fillings(placed))``).
    ``tilings`` is a table of ``proven.TILINGS``'s shape, ``{tiling digest:
    Tiling(counts, placed, fillings)}``, and where None ``getattr(proven,
    "TILINGS", {})``, read when this is called, so a table generated before
    the tiled rules, which holds none, tiles nothing.

    The first of the eight steps the module docstring lists that applies
    gives the exact answer, and the class path and the tiled path are asked
    after it where the module docstring says; ``game`` is
    ``proven.GAME_VERSION`` at every level, and :attr:`Proof.reason` says
    why a static answer is static. ``NBTError`` for a facing that is no
    compass word, a ``mirrored`` that is no bool, a digest that is no text,
    a reference or a size that is no cell (``scenario.hash_class``'s
    refusal), a ``world_version`` that is neither a whole number nor None,
    a ``chunk_versions``, a ``verdicts``, a ``classes`` or a ``tilings``
    that is no mapping, a class or a tiling digest that is no text, one
    class digest given without the other, a ``tiles`` that is no count of
    one or more and fillings of item ids, a filling for each unit or none,
    the tiling's three given other than together, an entry of ``tilings``
    asked that is no ``Tiling(counts, placed, fillings)`` of that shape,
    and a ``shell`` that is no bool.

    ``shell`` says the layout is a shelled one (``Circuit.shelled()``,
    which :func:`proof_subject` gives for a circuit whose flight spends a
    charge): every argument above is then the shelled layout's -- its
    digests, the low corner and size of its cells' box, which takes in
    the obsidian walls, and so its hash class, its seam and the shifts
    :func:`~.scenario.nearest_interior` names -- but ``chunk_versions``,
    the chunks the machine itself stands in. The lookup is the same at
    every step; :attr:`Proof.shell` is set, and ``str(proof)`` ends ``,
    in an obsidian shell``.

    ``staged`` is a table of ``proven.STAGED``'s shape, ``{digest:
    ((facing, mirrored, (stage names, ...)), ...)}``, and where None
    ``getattr(proven, "STAGED", {})``, read when this is called, so a table
    generated before any rule declared a stage stages nothing. Where the
    eight steps give ``run`` and the table names this digest at this turn
    and hand, the proof is still ``run``, its :attr:`Proof.staged` the
    stage names, and ``str(proof)`` begins ``run, staged, <game>``, its
    why naming the split: the signal scenarios where the verdict ran, and
    the stages apart, one copy an execution at ten interior classes, their
    stimuli met by a signal scenario's. The default ``proof=`` takes it as
    it takes any ``run``. No other answer
    reads the table. ``NBTError`` for a table that is no mapping, and for
    an entry asked that is no tuple of ``(facing, mirrored, names)``."""
    digest = _text(digest, "digest=")
    placed = _text(placed, "placed=")
    if not isinstance(facing, str) or facing not in FACINGS:
        raise NBTError(f"facing= is a compass word, one of "
                       f"{', '.join(FACINGS)}, not {facing!r}")
    if not isinstance(mirrored, bool):
        raise NBTError(f"mirrored= is True or False, not {mirrored!r}")
    if not isinstance(shell, bool):
        raise NBTError(f"shell= is True for a shelled layout and False "
                       f"otherwise, not {shell!r}")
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
    tiling = _tiling_text(tiling, "tiling=")
    placed_tiling = _tiling_text(placed_tiling, "placed_tiling=")
    tiles = _tiles_given(tiles)
    given = [word for word, value in (("tiling=", tiling),
                                      ("placed_tiling=", placed_tiling),
                                      ("tiles=", tiles)) if value is not None]
    if given and len(given) != 3:
        raise NBTError(f"tiling=, placed_tiling= and tiles= are a tiled "
                       f"layout's tiling digests, unturned and as placed, and "
                       f"its count and unit fillings, given together: only "
                       f"{_listed(given)} came")
    tiled_table = (getattr(proven, "TILINGS", {}) if tilings is None
                   else tilings)
    if not hasattr(tiled_table, "get"):
        raise NBTError(f"tilings= is a table of tilings by tiling digest, as "
                       f"proven.TILINGS is, not {type(tiled_table).__name__}")
    stages_table = (getattr(proven, "STAGED", {}) if staged is None
                    else staged)
    if not hasattr(stages_table, "get"):
        raise NBTError(f"staged= is a table of staged frames by layout "
                       f"digest, as proven.STAGED is, not "
                       f"{type(stages_table).__name__}")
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
                     failed, why, reason, shell=shell)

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
        stages = _stages_at(stages_table.get(digest), facing, mirrored)
        if stages:
            return proof("run", _staged_why(turn, where, verdict.scenarios,
                                            stages), "",
                         verdict)._replace(staged=stages)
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

    def by_tiling(entry, pinned) -> Proof | None:
        """The tiled path, t1 to t8, over the tiling ``entry`` holds; None
        where it holds no placed tiling digest at this turn and hand, and
        so does not hold this frame. ``pinned`` is the exact answer, which
        says whether this layout itself ran, and where."""
        counts, placed_tilings, entry_fillings = _tiling_entry(entry, tiling)
        ran = {}
        for count in sorted(counts):
            found = _at_frame(tuple(table.get(counts[count]) or ()), facing,
                              mirrored)
            if found is not None:
                ran[count] = found
        failing = next((count for count in sorted(ran)
                        if ran[count].outcome != "pass"), None)
        if failing is not None:
            closed = ran[failing]
            failed = closed.failed or (f"the verdict says "
                                       f"{closed.outcome!r} and names no "
                                       f"observation")
            return proof("static", (
                f"the game ran this tiling {turn} at {_units(failing)}, and "
                f"it failed {failed} ({closed.rule}), so no other count of it "
                f"stands on its runs there"), "tiling")
        passed = [count for count in TILED_COUNTS if count in ran]
        if len(passed) < len(TILED_COUNTS):
            which = (f"at {_listed([str(n) for n in passed])} "
                     f"{'unit' if passed == [1] else 'units'}"
                     if passed else "at no count")
            return proof("static", (
                f"the game has passed this tiling {turn} {which}, and a "
                f"tiling stands past the counts it ran only once counts "
                f"{_listed([str(n) for n in TILED_COUNTS])} have each passed "
                f"there"), "tiling",
                ran=len(frozenset().union(*(ran[n].classes for n in passed))),
                scenarios=list(dict.fromkeys(
                    name for n in passed for name in ran[n].scenarios)))
        passes = [ran[count] for count in TILED_COUNTS]
        union = frozenset().union(*(v.classes for v in passes))
        names = list(dict.fromkeys(name for v in passes
                                   for name in v.scenarios))
        turned = next((item[2] for item in placed_tilings
                       if (item[0], item[1]) == (facing, mirrored)), None)
        if turned is None:
            return None
        if turned != placed_tiling:
            return proof("static", (
                f"the game ran this tiling {turn} as {turned[:12]}..., and "
                f"here it would stand as {placed_tiling[:12]}...: craft's "
                f"turn of a state has moved since, so those verdicts say "
                f"nothing of this layout; to run it again: python "
                f"tools/probe_machines.py --version {game} --rule "
                f"{passes[0].rule}"), "turned", ran=len(union),
                scenarios=names)
        positional = any(v.positional for v in passes)
        short = next((count for count, v in zip(TILED_COUNTS, passes)
                      if v.positional
                      and len(v.classes) < len(proven.ALL_CLASSES)), None)
        if positional and short is not None:
            few = _count(len(ran[short].classes), "hash class",
                         "hash classes")
            return proof("static", (
                f"the game ran this tiling {turn} at {_units(short)} at "
                f"{few}, and a layout of it the game did not run stands on "
                f"its runs only where each of counts "
                f"{_listed([str(n) for n in TILED_COUNTS])} ran at all "
                f"{len(proven.ALL_CLASSES)}, since a layout holding dust or a "
                f"piston meets the game's updates in an order a site's "
                f"position fixes"), "site", ran=len(union), scenarios=names)
        if positional and not site.interior:
            shifts = nearest_interior(reference, size)
            moves = (f"moved by {_shifts(shifts)} it stands on an interior "
                     f"site" if shifts else
                     "and no site of this size is interior")
            return proof("static", (
                f"this site is {site}: its footprint crosses a hash seam, and "
                f"a layout of this tiling the game did not run itself stands "
                f"on the tiling's runs only at an interior site, each count "
                f"holding dust or a piston having run {turn} at all "
                f"{len(proven.ALL_CLASSES)} hash classes; {moves}"), "site",
                ran=len(union), scenarios=names)
        stale = _versions(world_version, chunk_versions, game, data_version)
        if stale is not None:
            reason, why = stale
            return proof("static", why, reason, ran=len(union),
                         scenarios=names)
        count, fillings = tiles
        held = sorted(set().union(*map(set, fillings)))
        known = {f for f in entry_fillings if f}
        seen = set().union(*map(set, known))
        new = [item for item in held if item not in seen]
        if new and len(known) < 2:
            filled = _count(len(known), "filling", "fillings")
            return proof("static", (
                f"its units hold {_listed(new)}, of this tiling's "
                f"{_ITEM_CLASS}, which no unit of it that passed held, and "
                f"an {_ITEM_CLASS} opens only once units of two fillings of "
                f"it have passed; {filled} of it passed"), "class",
                ran=len(union), scenarios=names)
        extra = (f"; no unit that passed held {_listed(new)}, which its "
                 f"units hold, and {len(known)} fillings of the "
                 f"{_ITEM_CLASS} passed" if new else "")
        where = _where(positional, proven.ALL_CLASSES, (), site)
        own = ran.get(count)
        if own is not None and covers(own, reference, size):
            there = _where(own.positional, own.classes, own.seams, site)
            return proof("equivalent", (
                f"the game ran this tiling {turn} at {_units(count)}, "
                f"{there}, and {_scenarios(own.scenarios)} came out as the "
                f"rule says; this layout differs from that one only in which "
                f"items of the tiling's {_ITEM_CLASS} its units hold{extra}"),
                "", own)
        counted = _listed([str(n) for n in TILED_COUNTS])
        if pinned.reason == "site":
            itself = (f"this layout itself was run {turn}, but not at "
                      f"{_spot(site)}")
        elif own is not None:
            itself = (f"this count, {count}, was run {turn}, but not at "
                      f"{_spot(site)}")
        elif pinned.reason == "frame":
            itself = f"this layout itself was not run {turn}"
        elif count in counts:
            itself = f"this count, {count}, was not run {turn}"
        else:
            itself = f"this count, {count}, did not run"
        return proof("tiled", (
            f"the game ran this tiling {turn} at {counted} units, {where}, "
            f"and {_came_out(passes)}; {itself}{extra}"), "", ran=len(union),
            scenarios=names)

    found = exact()
    if found.level == "run":
        return found
    if (found.level != "static" or found.reason not in ("unknown", "frame",
                                                        "site")):
        return found
    answer = found
    if class_digest is not None:
        kind = kinds.get(class_digest)
        classed = None if kind is None else by_class(kind, found)
        if classed is not None and (classed.level == "equivalent"
                                    or found.reason == "unknown"):
            answer = classed
    if tiling is None or answer.level == "equivalent":
        return answer
    entry = tiled_table.get(tiling)
    if entry is None:
        return answer
    tiled = by_tiling(entry, found)
    if tiled is None:
        return answer
    if tiled.level in ("tiled", "equivalent") or answer is found and \
            found.reason == "unknown":
        return tiled
    return answer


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
_HOW["tiling"] = (
    "A tiled rule stands past the counts the game ran only at a turn and "
    "hand where the game has passed its counts 1, 2 and 3 and failed none "
    "(tools/probe_machines.py runs the catalog's); run this one with "
    "tools/bench_machine.py --record, its verdict file handed to "
    "Builder(verdicts=), or pass proof='static' to build it on the static "
    "checks alone")

#: How a shelled layout is named in :func:`refuse_proof`'s words: the form
#: of the rule the game runs a machine whose flight spends a charge in.
_SHELL_FORM = "Circuit.shelled()"

#: What :func:`refuse_proof` adds for a shelled layout (:attr:`Proof.shell`)
#: below the level asked for: the layout looked up is the shell's, and a
#: run of the machine as it stands in a world, unshelled, is no verdict of
#: it.
_SHELL_HOW = (
    "A machine whose flight spends a charge is run in the game only in its "
    "obsidian shell (" + _SHELL_FORM + ", the bench's form of its rule, "
    "which no Builder writes), so its proof is the shell's: its layout, "
    "and its site, the low corner and size of the shell's box")

#: What :func:`refuse_proof` says to do for a tiling's item class not yet
#: open, reason ``class`` as a casing class's is, told apart by its words.
_ITEM_HOW = (
    "An item class is open at a turn and hand only while the game has "
    "passed units of the tiling holding two fillings of it there "
    "(tools/probe_machines.py runs the catalog's); run this one with "
    "tools/bench_machine.py --record, its verdict file handed to "
    "Builder(verdicts=), or pass proof='static' to build it on the static "
    "checks alone")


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
    reason -- and the bench to run this one; for a tiling's item class
    not yet open (reason ``class``, its words naming the item class), that
    it opens on its second filling, and the bench; for a tiling whose
    counts 1, 2 and 3 have not all passed, or one of which failed, that a
    tiled rule stands only on all three, and the bench; for a world or a
    chunk another game saved, ``proof='static'``, and for a newer game the
    steps after a game update in ``CLAUDE.md``. It never suggests opening a
    world in a newer game: that converts the player's chunks one way.

    Where ``found`` is a shelled layout's (:attr:`Proof.shell`, a machine
    whose flight spends a charge, looked up through :func:`proof_subject`),
    the words name the shell wherever they name the layout: the game runs
    such a machine in its obsidian shell alone (:data:`_SHELL_HOW`)."""
    bench = _bench_held(found, table)
    shell = bool(getattr(found, "shell", False))
    if found.failed is not None:
        tool = ("tools/bench_machine.py" if bench
                else "tools/probe_machines.py")
        layout = (f"The layout, in the obsidian shell the game runs it in "
                  f"({_SHELL_FORM}), does" if shell else "The layout does")
        raise Refused(
            f"{what} failed in the game: {found.failed}. {layout} "
            f"not do what its rule says, and proof= does not reach a "
            f"layout the game has failed; {tool} runs it again. Nothing "
            f"was written", faults=[found.failed])
    if found.at_least(level):
        return
    reason = getattr(found, "reason", "")
    if reason == "class" and _ITEM_CLASS in found.why:
        how = _ITEM_HOW
    elif reason in _HOW:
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
    if shell:
        how = f"{how}. {_SHELL_HOW}"
    stands = ("as it would stand here, in the obsidian shell the game runs "
              "it in" if shell else "as it would stand here")
    raise Refused(
        f"{what} has not been run in the game {stands} "
        f"-- {found}. {how}. Nothing was written", faults=[str(found)])


# --------------------------------------------------------------------------
# The proof's subject
# --------------------------------------------------------------------------

def proof_subject(placed) -> tuple:
    """``(subject, shell)``: the layout whose proof stands for the placed
    circuit ``placed``, and whether it is a shelled one. :func:`proof_of`
    takes digests and a site, never a circuit, so the substitution is made
    here, where its arguments are: every argument the writer hands it --
    ``layout_digest()``, ``placed_digest()``, the low corner and size of
    ``box(volume=False)``, the class and tiling digests and
    :func:`unit_fillings` -- is taken from ``subject``, and ``shell`` is
    its ``shell=``.

    A circuit no flight of which spends a charge (``Flight.spends``) is its
    own subject: ``(placed, False)``. One whose flight spends one is run by
    the game only inside its obsidian shell (``Circuit.shelled()``), so its
    subject is that shell, placed by the same frame:
    ``(placed.unplaced().shelled().turned(placed.frame), True)``. The
    shell's box is larger than the machine's, so its site -- the hash
    class, the seam test and the shifts ``scenario.nearest_interior``
    names -- is the shell's, and more sites are seamed; the chunks the
    machine stands in are its own, never the shell's. The shell is
    surroundings the game ran it in: what stands round the machine in a
    world is the writer's to judge.

    A circuit that holds a charge and spends none -- the bomber's twin,
    whose ``out`` flight declares no ``spends`` -- is its own subject too,
    unshelled: it declares no fall cell, and a shell is made only round
    the fall cells it is given or declares, so nothing here could name the
    box the game ran it in. The game ran it only in its rule's shell
    (``twin.shelled(falls=<the rule's fall cell>)``), and its failing
    verdicts are pinned to that shell's digest, where the probe's gates
    hold them; a Builder writing the twin finds no verdict of its own
    layout, so it is refused as not run -- never as failed, as
    LampSwitch's twin is -- and ``proof='static'`` writes no flyer, so no
    proof writes it.

    ``NBTError`` for a circuit not placed, and for one shelled already,
    which is the bench's form of a rule and never a subject of its own."""
    frame = getattr(placed, "frame", None)
    if frame is None:
        raise NBTError(f"the proof's subject is that of a placed circuit, "
                       f"and {getattr(placed, 'name', placed)!r} is not "
                       f"placed: put it on a floor with .at(x, y, z) or "
                       f".turned(Frame(...)) first")
    if placed.shell:
        raise NBTError(f"circuit {placed.name!r} is shelled already: a "
                       f"shelled circuit is the bench's form of a rule, "
                       f"and the proof's subject is asked of the rule")
    if not any(flight.spends for flight in placed.flights):
        return placed, False
    return placed.unplaced().shelled().turned(frame), True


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


# --------------------------------------------------------------------------
# The item class of a tiling
# --------------------------------------------------------------------------

def unit_fillings(circuit) -> tuple:
    """What each unit of a tiled circuit holds of its tiles' item class,
    copy by copy: for copy ``k``, the ids of ``Tiles.items`` that the block
    entities and entities in copy ``k``'s cells hold, each once and sorted
    -- ``()`` for a copy that holds none of them. ``()`` for a circuit that
    declares no tiles, or whose tiles name no items: with no class, every
    stack is said as itself in its tiling text, and its digest is its one
    filling.

    Only the units are read. The tiling text says a stack of the class as
    its class in the unit alone, and as itself in the head and the tail
    (``Circuit.tiling_text``), so a head or a tail holding another item of
    the class is another tiling digest, never another filling: the
    ``items`` a family fixture records of a tiled case are the ids these
    fillings hold, and a tiled proof compares a layout's fillings with the
    fillings that passed, the head's and the tail's in neither. A value
    stored raw is not read, since the tiling text says it as it is; nor is
    a stack of an item outside the class, which the text says as itself.
    The cells are the circuit's own, so the answer is one wherever it is
    placed and however it is turned."""
    tiles = circuit.tiles
    if tiles is None or not tiles.items:
        return ()
    held = circuit.block_entities
    standing = circuit.occupants
    fillings = []
    for k in range(tiles.count):
        move = tuple(k * value for value in tiles.step)
        found = set()
        for cell in tiles.unit:
            spot = tuple(a + b for a, b in zip(cell, move))
            for value in (held.get(spot), standing.get(spot)):
                if value is None or value.raw:
                    continue
                tag = value.intent()
                stacks = list(tag.get("Items", ()))
                if "Item" in tag:
                    stacks.append(tag["Item"])
                found.update(item for item in (str(stack["id"])
                                               for stack in stacks)
                             if item in tiles.items)
        fillings.append(tuple(sorted(found)))
    return tuple(fillings)
