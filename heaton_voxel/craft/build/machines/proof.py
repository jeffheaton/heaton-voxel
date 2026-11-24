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
                 the generated facts cannot tell apart (phase 2)
``tiled``        every unit and unit pair of a tiled rule ran, at counts
                 1, 2 and 3; this count did not (phase M3)
``model``        a world-routed line the planner agrees with the game on,
                 over a sampled corpus of routes (phase M1)
``static``       nothing ran: the static checks alone
===============  ==========================================================

A result is its weakest part. Phase 1 makes only ``run`` and ``static``.

**The lookup** (:func:`proof_of`) is world-free: it reads the generated
verdict table, ``proven.VERDICTS`` -- read when called, never bound at
import, so a test may patch it -- and nothing else, and answers with the
first of these that applies:

1. no verdict pins the layout's digest: ``static``;
2. none at this turn and hand: ``static``, naming the turns it ran at;
3. the verdict at this turn and hand ran another turned layout than the one
   that would stand here -- craft's turn of a state has moved since -- and
   says nothing of this one, pass or fail: ``static``, naming both
   digests and the command that runs it again;
4. the game failed it: ``static``, with :attr:`Proof.failed` set to the
   game's failure, which the writer refuses whatever ``proof=`` says;
5. the verdict does not cover the site (``scenario.covers``): a layout
   holding dust meets the game's wire evaluator, which updates neighbors
   in an order the site's position fixes, so a verdict speaks for the
   hash classes and seamed residues it ran at -- ``static``, naming the
   classes it ran at and this site's, or, at a seamed site, the shifts
   that put it on an interior one (``scenario.nearest_interior``);
6. the world's ``level.dat`` is at another DataVersion than the game that
   ran it: ``static``;
7. a chunk the machine stands in is at another DataVersion: ``static``,
   naming the first such chunk in sorted order and how many, since nothing
   here has shown the game's own fixer turns that chunk into the case
   that ran;
8. otherwise ``run``.

A static proof says why, and which game's table it read: ``static, 26.3:
nothing here has run this layout in the game (layout a3f9c0e1d2b4...)``.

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

Only this module's text may say that a layout ran (D7): its words quote
the verdict it read. A proof is a value, and printing one --
``str(proof)``, ``"<level>, <game>: <why>"`` -- is how a session says what
the game was asked.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from typing import NamedTuple

from ....nbt import NBTError
from . import proven
from .scenario import FACINGS, covers, hash_class, nearest_interior

__all__ = ["PROOF_LEVELS", "Proof", "proof_of"]

#: The proof levels, strongest first. A result is its weakest part.
PROOF_LEVELS = ("run", "equivalent", "tiled", "model", "static")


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
    the digest looked up, the site's hash class, and why."""

    #: One of :data:`PROOF_LEVELS`; phase 1 makes only ``"run"`` and
    #: ``"static"``.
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
    #: covers; 0 where none was found.
    classes: int
    #: That verdict's scenario names; () where none was found.
    scenarios: tuple
    #: The game's failure, where the verdict at this turn and hand is a
    #: fail; None otherwise.
    failed: str | None
    #: One sentence: why this is the level.
    why: str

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


def proof_of(digest, *, facing, mirrored, placed, reference, size,
             world_version, chunk_versions=None, verdicts=None) -> Proof:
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
    ``proven.VERDICTS``'s shape, ``{digest: (Verdict, ...)}``, which is
    read when this is called where none is given.

    The first of the eight steps the module docstring lists that applies
    gives the answer; ``game`` is ``proven.GAME_VERSION`` at every level.
    ``NBTError`` for a facing that is no compass word, a ``mirrored`` that
    is no bool, a digest that is no text, a reference or a size that is no
    cell (``scenario.hash_class``'s refusal), a ``world_version`` that is
    neither a whole number nor None, and a ``chunk_versions`` or a
    ``verdicts`` that is no mapping."""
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
    game = proven.GAME_VERSION
    data_version = proven.DATA_VERSION
    turn = _turn(facing, mirrored)

    def proof(level: str, why: str, verdict=None, failed=None) -> Proof:
        return Proof(level, game, facing, mirrored, digest, site.index,
                     0 if verdict is None else len(verdict.classes),
                     () if verdict is None else tuple(verdict.scenarios),
                     failed, why)

    entries = tuple(table.get(digest) or ())
    if not entries:
        return proof("static", f"nothing here has run this layout in the "
                               f"game (layout {digest[:12]}...)")
    verdict = next((v for v in entries
                    if v.facing == facing and v.mirrored == mirrored), None)
    if verdict is None:
        return proof("static", f"the game ran this layout {_turns(entries)}, "
                               f"and never {turn}")
    if verdict.placed != placed:
        command = (f"python tools/probe_machines.py --version {game} "
                   f"--rule {verdict.rule}")
        return proof("static", (
            f"the game ran this layout {turn} as {verdict.placed[:12]}..., "
            f"and here it would stand as {placed[:12]}...: craft's turn of a "
            f"state has moved since, so that verdict says nothing of this "
            f"layout; to run it again: {command}"), verdict)
    if verdict.outcome != "pass":
        failed = verdict.failed or (f"the verdict says {verdict.outcome!r} "
                                    f"and names no observation")
        return proof("static", f"the game ran this layout {turn}, and it "
                               f"failed {failed}", verdict, failed)
    if not covers(verdict, reference, size):
        if site.interior:
            ran = _count(len(verdict.classes), "hash class", "hash classes")
            why = (f"the game ran this layout {turn} at {ran}, "
                   f"not at this site's ({site.index}): a layout holding "
                   f"dust or a piston meets the game's updates in an order a "
                   f"site's position fixes")
        else:
            shifts = nearest_interior(reference, size)
            moves = (f"moved by {_shifts(shifts)} it stands on an interior "
                     f"site" if shifts else
                     "and no site of this size is interior")
            why = (f"this site is {site}: its footprint crosses a hash seam, "
                   f"where the game did not run this layout {turn}; {moves}")
        return proof("static", why, verdict)
    if world_version != data_version:
        saved = ("names no DataVersion" if world_version is None
                 else f"was last saved by DataVersion {world_version}")
        return proof("static", f"the world {saved}, and the game that ran "
                               f"this layout is {game} ({data_version})",
                     verdict)
    if chunk_versions:
        other = sorted(chunk for chunk, version in chunk_versions.items()
                       if version != data_version)
        if other:
            first = other[0]
            more = ("" if len(other) == 1 else
                    f", one of {len(other)} chunks it stands in not at "
                    f"{data_version}")
            return proof("static", (
                f"chunk {first} is at DataVersion {chunk_versions[first]}"
                f"{more}, and the game ran this layout in {data_version} "
                f"chunks; nothing here has shown the {game} fixer turns that "
                f"chunk into the case that ran"), verdict)
    if not verdict.positional:
        where = ("at every site alike, since it holds no dust and no piston, "
                 "whose updates go in an order a site's position fixes")
    elif site.interior:
        ran = len(verdict.classes)
        where = (f"at all {ran} hash classes (this site's is {site.index})"
                 if ran == len(proven.ALL_CLASSES) else
                 f"at {_count(ran, 'hash class', 'hash classes')}, this "
                 f"site's ({site.index}) among them")
    else:
        seams = len(verdict.seams)
        where = (f"at this seamed site's residue (0x{site.residue:05x}), "
                 + ("the one residue it ran at" if seams == 1 else
                    f"one of the {seams} residues it ran at"))
    return proof("run", (f"the game ran this exact layout {turn}, {where}, "
                         f"and {_scenarios(verdict.scenarios)} came out as "
                         f"the rule says"), verdict)
