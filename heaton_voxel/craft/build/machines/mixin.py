"""The machine writer: :meth:`MachineMixin.machine`, a placed circuit judged
and then written at rest, as one checked plan.

A machine is a :class:`~.circuit.Circuit` placed in the world -- a rule's
``.at(x, y, z)``, or ``circuit.turned(Frame(...))`` -- and
:meth:`MachineMixin.machine` writes it the way every craft writer writes
its rule: every check over the whole plan first, every fault named, and
then one write, or none. What it checks, in order, is the plan's fourteen
checks as phase 1 can make them (the method's docstring has each); what
phase 1 cannot judge yet -- what a block holds, an entity, a piston, a
rail, a machine that needs the sky or the dark -- it refuses by name rather
than writes unjudged.

It writes one paste a chunk, at that chunk's own DataVersion, through
:meth:`~heaton_voxel.craft.build.Builder._paste_of` and
:meth:`~heaton_voxel.craft.build.Builder._commit`, so a stale block entity
under a machine cell goes with the block it belonged to, as a stamp's
does. A cell already holding its block -- the casing course of a machine
set on its own stone, the lamp of a machine already standing and lit -- is
left as it stands.

Each machine a session writes is recorded (:class:`_MachineRecord`) and its
cells claimed by its name, apart from the cells the flights and approaches
claim until every writer that reads a claim has a machine branch (phase 4).
:meth:`~heaton_voxel.craft.build.Builder.finish` checks every recorded
machine again over the world as it then stands -- its cells, its volume
and its signals -- and lists what it finds in ``BuildFinish.machines``.

Nothing here imports the Builder or the build package: the Builder takes
:class:`MachineMixin` among its bases, and the mixin reaches the Builder's
write path through ``self``, as every other writer's mixin does.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ....schem import Schematic
from ....schem.structure import STRUCTURE_VOID
from ..._plan import read_flags
from ...block_facts import (block_entity_of, classes_of, holds_fluid,
                            holds_water)
from ...errors import Refused
from ...survey import StepSpace, reachable
from .._common import (AIR, HEAD_ROOM, _empty, _fluid_unlaid, _same_crown,
                       _same_standing, _spill, _state_matches, _takes)
from .circuit import HAND, Circuit
from .parts import _cell, _flag
from .proof import PROOF_LEVELS, proof_of
from .standing import played, signal_check

__all__ = ["MachineMixin", "MachineResult"]

#: Air, as a machine writes it into a cell of its volume.
_AIR = BlockState(AIR)

#: The proof levels at which a cell the static model does not judge is
#: named and passed, the game having run the layout: below them, each is a
#: fault.
_TRUSTED = ("run", "equivalent")

#: What every machine result names as not judged, whatever its proof: the
#: declared nets say which sinks a control must reach, and nothing yet says
#: that it reaches nothing else.
_ASPECT = ("what a control powers inside the machine beyond its declared "
           "nets: not judged until phase 4 (the surroundings rule judges the "
           "world beside it)")

#: What describe() always says it did not judge.
_PLAY = ("what the machine does once a control is used: the proof line says "
         "whether the game has run it")

#: The classes of the blocks that move other blocks.
_MOVERS = ("PistonBaseBlock", "PistonHeadBlock", "MovingPistonBlock")


def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _first(faults, noun: str = "faults") -> str:
    """The one fault, or how many there are and the first."""
    if len(faults) == 1:
        return str(faults[0])
    return f"{len(faults)} {noun}, first: {faults[0]}"


def _where(found) -> str:
    """``[(name, cell), ...]`` in words: the first, and how many more."""
    (name, cell), more = found[0], len(found) - 1
    return f"the {name} at {cell}" + (f" (and {more} more)" if more else "")


def _position(entity) -> str:
    """Where an entity stands, as its ``Pos`` says, in words."""
    pos = entity.get("Pos") if hasattr(entity, "get") else None
    try:
        x, y, z = (float(value) for value in pos)
    except (TypeError, ValueError):
        return "a place it does not say"
    return f"({x:g}, {y:g}, {z:g})"


class _MachineRecord(NamedTuple):
    """One machine a session wrote, as :meth:`MachineMixin.machine` keeps
    it for ``finish()`` to check again: its name, the placed circuit, the
    world cells it wrote, those it found already standing, the volume cells
    it cleared, its proof, and the cells its water and the world's may run
    into -- the call's ``spill=`` and the volume it keeps for a flow, which
    the write excused as well."""

    name: str
    placed: Circuit
    written: frozenset
    already: frozenset
    cleared: frozenset
    proof: object
    spill: frozenset


class MachineResult:
    """What :meth:`MachineMixin.machine` did, and what it did not judge.

    ``name`` is the machine's word in every message (the call's ``name=``,
    or the circuit's); ``circuit`` the placed circuit written, ``frame``
    its frame, ``box`` its world box (cells and volume), ``ports`` its
    ports in world terms and ``claim`` every world cell it takes.
    ``written`` counts the machine blocks written, ``already`` the cells
    that held their block and were left as they stand, ``cleared`` the
    volume cells written air, and ``removed`` what ``dig=`` or
    ``overwrite=`` took, by block. ``proof`` is the
    :class:`~.proof.Proof` it was written at. ``unjudged`` names, as
    ``"<cell or aspect>: <why>"``, everything the static checks read and
    did not judge -- always at least what a control powers beyond the
    declared nets. ``reach`` is the walk to its controls and back, or None
    where nothing was walked; ``pasted`` the lower tier's result of each
    paste, in the order written.

    :meth:`describe` says it one fact a line. Nothing in it says a machine
    does what its rule says: the proof line says what the game has run.
    """

    __slots__ = ("name", "circuit", "frame", "box", "ports", "claim",
                 "written", "already", "cleared", "removed", "proof",
                 "unjudged", "reach", "pasted", "_checks")

    def __init__(self, name, circuit, *, written=0, already=0, cleared=0,
                 removed=None, proof=None, unjudged=(), reach=None,
                 pasted=(), checks=()):
        self.name = name
        self.circuit = circuit
        self.frame = circuit.frame
        self.box = circuit.box()
        self.ports = circuit.world_ports()
        self.claim = circuit.claim()
        self.written = written
        self.already = already
        self.cleared = cleared
        self.removed = dict(removed or {})
        self.proof = proof
        self.unjudged = tuple(unjudged)
        self.reach = reach
        self.pasted = list(pasted)
        # The names of the checks made, in the order made, for describe().
        self._checks = tuple(checks)

    def __repr__(self) -> str:
        proof = ("no proof" if self.proof is None
                 else f"{self.proof.level}, {self.proof.game}")
        return (f"<MachineResult {self.name!r}: {self.written} written, "
                f"{self.already} already, {self.cleared} cleared; {proof}; "
                f"{len(self.unjudged)} not judged>")

    def describe(self) -> str:
        """The result one fact a line: what was written, left and cleared,
        what was taken, the proof, the checks made, and what was not
        judged, which is never nothing."""
        low, high = self.box
        frame = self.frame
        hand = " mirrored" if frame.mirrored else ""
        lines = [f"machine {self.name!r} at {low}..{high}, facing "
                 f"{frame.facing}{hand}: {self.written} written, "
                 f"{self.already} already standing, {self.cleared} cleared"]
        if self.removed:
            taken = ", ".join(f"{count} {name}" for name, count
                              in sorted(self.removed.items()))
            lines.append(f"taken out of its way: {taken}")
        else:
            lines.append("taken out of its way: nothing")
        lines.append(f"proof: {self.proof}")
        lines.append(f"checks made: {', '.join(self._checks)}")
        lines.append(_PLAY)
        lines.append(f"not judged by the static checks "
                     f"({len(self.unjudged)}):")
        lines += [f"  {entry}" for entry in self.unjudged]
        return "\n".join(lines)


class MachineMixin:
    """:meth:`machine` and what ``finish()`` asks of the machines a session
    wrote (:meth:`_machine_faults`, :meth:`_machines_checked_again`): a base
    of :class:`~heaton_voxel.craft.build.Builder`."""

    def machine(self, placed, *, doorstep=None, walk: bool = True,
                dig: bool = False, overwrite: bool = False, spill=(),
                name: str | None = None, proof: str = "model",
                allow_destruction: bool = False) -> MachineResult:
        """Write the placed circuit ``placed`` at rest, every check over the
        whole of it first, or refuse it and write nothing.

        ``placed`` is a :class:`~.circuit.Circuit` placed in the world -- a
        rule's ``.at(x, y, z)``, or ``circuit.turned(Frame(...))``, whose
        frame's origin is the floor block under the circuit's ``(0, 0,
        0)``. Its every cell is written as the circuit settled it, its
        volume kept empty, and nothing else touched.

        **The checks**, in the order they are made. Every refusal before the
        write names every fault of its check, and leaves the save, the
        journal, the claims, the records, the reservations and :attr:`rng`
        as they were:

        0. a session whose worksite was restored: a plain ``NBTError``;
        1. the arguments, before anything is read -- ``placed`` not a
           placed Circuit; a flag not a bool; a ``doorstep`` not three whole
           numbers, or missing while the circuit has a control worked by
           hand and ``walk`` is on; ``spill`` not world cells; ``proof`` not
           one of the five levels; ``name`` not a non-empty string, or one
           a pad or a reservation already has -- each an ``NBTError``;
        2. what phase 1 does not write yet, read off the circuit and the
           generated facts: a block that holds a block entity, an entity, a
           rail, a piston, a machine that needs something of where it
           stands -- one :class:`~heaton_voxel.craft.errors.Refused` naming
           each; a machine that destroys what it reaches, an ``NBTError``
           without ``allow_destruction=True`` and refused from a Builder no
           worksite made, since only a worksite's ``restore()`` takes it
           back; and lava or flowing water among its cells, an
           ``NBTError``;
        3. the proof (:func:`~.proof.proof_of`): the layout looked up by
           its digest, turn, hand and site in the generated verdict table,
           against ``level.dat``. A layout the game failed is refused
           whatever ``proof=`` says; one below ``proof=`` is refused,
           saying why and how to earn it;
        4. a world that enables the redstone_experiments pack, whose wire
           the game's test server does not run: refused;
        5. every state one the game has, every chunk it reaches generated
           and finished, every height inside the world, as
           ``_commit`` refuses them;
        6. every chunk it writes in no newer than ``level.dat``: the lower
           tier refuses such a paste only when its turn comes, after the
           pastes before it have landed;
        7. the proof again, with the DataVersion of each chunk it stands in;
        8. no cell of its claim claimed already: by a flight, an approach,
           or an earlier machine of the session, named;
        9. what stands in its cells: each holds its block already, which is
           left as it stands (a running machine's lamp stays lit), or air;
           ``dig=True`` takes what an earthwork writer takes -- natural
           ground, cover, a tree, an ore -- and ``overwrite=True`` anything
           but water or lava, which no machine is written into;
        10. what the plan would leave that the game will not keep
            (``_audit_plan``);
        11. water the plan would let out (``_contain_plan``), but into the
            cells ``spill=`` names and the volume kept for a flow;
        12. its signals (``standing.signal_check``): the surroundings rule
            -- two blocks clear of every signal source and reader it does
            not own, and clear of what its play would power past a
            conductor, set off by the sound of a control, melt, wake or
            drop -- then its rest, every cell of the model's five families
            as its next update leaves it, and its declared nets, each sink
            reached from its levers. A cell or a net the model cannot judge
            is named in the result, and is a fault unless the game has run
            the layout (``run`` or ``equivalent``). One refusal names every
            fault of the check, the surroundings first;
        13. motion: nothing left, pistons being refused at 2;
        14. the walk from ``doorstep`` to the cell a player stands on to
            work each control it is worked by hand, and back, with the plan
            laid (``walk=False`` skips it, and says so);
        15. the write: one paste a chunk at that chunk's DataVersion, its
            box tight to the cells it writes and a structure void in every
            other cell, so nothing else in the box is touched, written by
            ``_commit`` -- whose last check, a worksite's guard, may still
            refuse it whole.

        Then, written: the record kept and the claim taken under the
        machine's name, every cell and its signals read back -- a cell that
        does not stand as planned there is a fault in this writer, never a
        judgment of the machine, so it raises an ``NBTError`` saying not to
        save, and ``finish()`` lists the same faults -- and, with ``name``,
        a reservation over its columns, which :meth:`road`,
        :meth:`railway` and :meth:`approach` keep out of. No other writer
        reads a machine's claim yet: ``finish()`` checks every machine the
        session wrote again, and lists what a later write did to one.

        ``doorstep`` is ``(x, y, z)``, the block a player stands on to come
        to the controls. ``spill`` is world cells the machine's own water
        may run into, and water or lava beside it may run into when play
        updates it; the volume it keeps for a flow is excused the same
        way, at check 11, at 12, and whenever ``finish()`` checks it
        again. ``proof`` is the least proof level accepted, one of
        ``PROOF_LEVELS``: the default, ``"model"``, accepts anything but
        ``"static"``, which says nothing has run the layout and must be
        asked for. Returns a :class:`MachineResult`; draws nothing from
        :attr:`rng`.
        """
        self._alive()
        # 1. The arguments, before anything is read.
        if not isinstance(placed, Circuit):
            raise NBTError(f"machine takes a placed Circuit -- a rule's "
                           f".at(x, y, z) or circuit.turned(Frame(...)) gives "
                           f"one, not {type(placed).__name__}")
        if name is not None and (not isinstance(name, str) or not name):
            raise NBTError(f"a machine's name= is a non-empty string, or None "
                           f"for the circuit's own, not {name!r}")
        label = name or placed.name
        what = f"machine {label!r}"
        if placed.frame is None:
            raise NBTError(f"{what} is not placed: put it on a floor with "
                           f".at(x, y, z) or .turned(Frame((x, y, z), "
                           f"facing)), y the floor block under its (0, 0, 0)")
        for flag, value in (("walk", walk), ("dig", dig),
                            ("overwrite", overwrite),
                            ("allow_destruction", allow_destruction)):
            _flag(value, flag)
        if doorstep is not None:
            doorstep = _cell(doorstep, "the doorstep")
        spill = frozenset(_spill(spill, "spill="))
        if not isinstance(proof, str) or proof not in PROOF_LEVELS:
            raise NBTError(f"proof= is the least proof level a machine is "
                           f"written at, one of {', '.join(PROOF_LEVELS)} -- "
                           f"strongest first -- not {proof!r}")
        if name is not None and (name in self._pads or name in self._reserved):
            kind = "pad" if name in self._pads else "reservation"
            raise NBTError(f"{name!r} is already a {kind}; give the machine a "
                           f"name of its own")
        hands = [port for port in placed.world_ports().values()
                 if port.kind == HAND]
        if walk and hands and doorstep is None:
            controls = (f"{len(hands)} controls" if len(hands) > 1
                        else "a control")
            raise NBTError(
                f"{what} has {controls} a player uses by hand (port "
                f"{hands[0].name!r}, stood at {hands[0].stand}): name the "
                f"doorstep= a player comes from -- the block their feet are "
                f"on -- or pass walk=False")
        checks = ["arguments"]

        # 2. What phase 1 does not write yet.
        cells = placed.world_cells()
        volume = placed.world_volume()
        expects = placed.world_expects()
        self._deferred(placed, cells, what, allow_destruction)
        checks.append("what it holds")

        # 3. The proof from the layout, against level.dat.
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        world_version = self._world_version()
        frame = placed.frame

        def looked_up(chunk_versions=None):
            return proof_of(placed.layout_digest(), facing=frame.facing,
                            mirrored=frame.mirrored,
                            placed=placed.placed_digest(), reference=low,
                            size=size, world_version=world_version,
                            chunk_versions=chunk_versions)

        found = looked_up()
        self._proof_refused(found, proof, what)
        checks.append("proof")

        # 4. The world runs what the verdict ran.
        if read_flags(self.save).experimental:
            fault = ("the world enables the redstone_experiments pack, whose "
                     "wire the game's test server does not run and nothing "
                     "here models")
            raise Refused(f"{what} cannot be written: {fault}. Nothing was "
                          f"written", faults=[fault])
        checks.append("world features")

        # 5. States, chunks and heights.
        ops = [("set", cell, cells[cell]) for cell in sorted(cells, key=_yzx)]
        ops += [("set", cell, _AIR) for cell in sorted(volume, key=_yzx)]
        self._vet_plan(ops, what=what)
        if expects:
            self._reach([("set", cell, None)
                         for cell in sorted(expects, key=_yzx)], what=what)
        checks.append("states, chunks and heights")

        # 6. Versions: no chunk it writes in newer than level.dat.
        dim = self.save.dimension(self.dimension)
        versions = {chunk: dim.blocks(*chunk).data_version
                    for chunk in sorted({(x >> 4, z >> 4)
                                         for x, _, z in [*cells, *volume]})}
        if world_version is not None:
            newer = [f"chunk {chunk} is at DataVersion {stamped}, newer than "
                     f"the world's level.dat ({world_version}), and a paste "
                     f"into it would be refused after the pastes before it "
                     f"had landed"
                     for chunk, stamped in versions.items()
                     if stamped is not None and stamped > world_version]
            if newer:
                raise Refused(f"{what} cannot be written: "
                              f"{_first(newer, 'chunks')}. Nothing was "
                              f"written", faults=newer)
        checks.append("chunk versions")

        # 7. The proof again, with the chunks it stands in.
        found = looked_up(versions)
        self._proof_refused(found, proof, what)

        # 8. Claims.
        claim = placed.claim()
        claimed = []
        for cell in sorted(claim):
            if cell in self._machined:
                claimed.append(f"{cell} is claimed by machine "
                               f"{self._machined[cell]!r}, which this "
                               f"session wrote")
            elif cell in self._claimed:
                claimed.append(f"{cell} is claimed by {self._claimant(cell)} "
                               f"this session built")
        if claimed:
            raise Refused(f"{what} would stand where another writer of this "
                          f"session claims: {_first(claimed, 'cells')}. Move "
                          f"it. Nothing was written", faults=claimed)
        checks.append("claims")

        # 9. What stands in its cells.
        writes, written, already, cleared, removed = self._occupancy(
            placed, cells, volume, expects, what, dig=dig,
            overwrite=overwrite)
        checks.append("occupancy")
        write_ops = [("set", cell, writes[cell])
                     for cell in sorted(writes, key=_yzx)]

        # The cells water may run into: spill= and the volume the machine
        # keeps for a flow -- one set, so steps 11, 12 and 16 and finish()
        # excuse the same water.
        excused = spill | {cell for cell, kind in volume.items()
                           if kind == "flow"}

        # 10. Footing and attachment, and 11. the water.
        if write_ops:
            self._audit_plan(write_ops, what=what)
            self._contain_plan(write_ops, what=what, spill=sorted(excused),
                               sealing=False, spilling="spill=")
            checks += ["footing", "water"]

        # 12. Signals over the world with the plan laid.
        check = signal_check(placed, self.save, overlay=writes or None,
                             dimension=self.dimension, spill=excused)
        unjudged = self._signal_refused(check, found, what)
        checks += list(check.judged)

        # 13. Motion: pistons were refused at 2. 14. The walk.
        reach = None
        if not walk:
            unjudged.append("the walk to its controls: walk=False")
        elif hands:
            reach = self._machine_walk(placed, hands, doorstep, writes, what)
            checks.append("walk")

        # 15. The write.
        pasted = []
        if writes:
            pastes = self._machine_pastes(writes, versions, what)
            for paste in pastes:
                self._stamp_versions(paste, what=what)
            pasted = self._commit([("paste", paste) for paste in pastes],
                                  what=what)

        # 16. Written: the record and the claim kept, then read back.
        record = _MachineRecord(label, placed, frozenset(written),
                                frozenset(already), frozenset(cleared),
                                found, excused)
        for cell in claim:
            self._machined[cell] = label
        self._machines.append(record)
        faults, _ = self._machine_faults(record, exact=True)
        if faults:
            raise NBTError(
                f"{what} was written but does not stand as planned -- "
                f"{_first(faults)}. The plan and the world disagree, which is "
                f"a bug here: do not save; finish() lists the faults, and "
                f"finish(strict=True) refuses")
        checks.append("written as planned")
        if name is not None:
            xs = [cell[0] for cell in claim]
            zs = [cell[2] for cell in claim]
            self.reserve(min(xs), min(zs), max(xs), max(zs), name=name)
        unjudged.append(_ASPECT)
        return MachineResult(label, placed, written=len(written),
                             already=len(already), cleared=len(cleared),
                             removed=removed, proof=found, unjudged=unjudged,
                             reach=reach, pasted=pasted, checks=checks)

    # -- the checks -----------------------------------------------------------

    def _deferred(self, placed, cells: dict, what: str,
                  allow_destruction: bool) -> None:
        """Refuse what phase 1 does not write yet (:meth:`machine`'s check
        2), read off the circuit and the generated facts alone: a
        destructive machine without ``allow_destruction=True`` and lava or
        flowing water, each an ``NBTError``; then one
        :class:`~heaton_voxel.craft.errors.Refused` naming what it holds
        -- a block entity, an entity -- a destructive machine from a
        Builder no worksite made, a rail, a piston, and what it needs of
        where it stands."""
        order = sorted(cells, key=_yzx)
        blasts = [(cells[cell].name, cell) for cell in order
                  if "TntBlock" in classes_of(cells[cell].name)]
        destructive = bool(blasts) or bool(placed.destructive)
        if destructive and not allow_destruction:
            named = _where(blasts) if blasts else "its rule says it does"
            raise NBTError(
                f"{what} would destroy what it reaches -- {named} -- so it "
                f"is written only with allow_destruction=True, from a "
                f"worksite's site.builder(), whose restore() can take it back")
        for cell in order:
            why = _fluid_unlaid(cells[cell])
            if why is not None:
                raise NBTError(f"{what} cannot be written: {why}")
        faults = []
        # A block that keeps one, by its own name, and a block entity the
        # circuit writes, by its id: each cell once.
        keeps = {cell: cells[cell].name for cell in order
                 if block_entity_of(cells[cell].name) is not None}
        for cell, tile in placed.world_block_entities().items():
            keeps.setdefault(cell, str(tile.get("id", "?"))
                             if hasattr(tile, "get") else "?")
        holding = [(keeps[cell], cell) for cell in sorted(keeps, key=_yzx)]
        if holding:
            faults.append(f"it holds a block entity -- {_where(holding)} -- "
                          f"and nothing here writes what a block holds yet")
        entities = list(placed.world_entities())
        if entities:
            first = entities[0]
            identity = (first.get("id", "?") if hasattr(first, "get")
                        else "?")
            more = len(entities) - 1
            faults.append(f"it holds an entity -- the {identity} at "
                          f"{_position(first)}"
                          + (f" (and {more} more)" if more else "")
                          + " -- and nothing here writes an entity yet")
        if destructive and self.guard is None:
            faults.append("a destructive machine is built only from a "
                          "worksite's site.builder(), so restore() can take "
                          "it back")
        rails = [(cells[cell].name, cell) for cell in order
                 if "BaseRailBlock" in classes_of(cells[cell].name)]
        if rails:
            faults.append(f"it holds a rail -- {_where(rails)} -- and rails "
                          f"and what a cart does on them are not judged yet")
        movers = [(cells[cell].name, cell) for cell in order
                  if any(mover in classes_of(cells[cell].name)
                         for mover in _MOVERS)]
        if movers:
            faults.append(f"it holds a piston -- {_where(movers)} -- and a "
                          f"piston moves blocks, and what a stroke moves is "
                          f"not judged yet")
        needs = tuple(placed.needs)
        if needs:
            faults.append(f"it needs {', '.join(str(need) for need in needs)} "
                          f"where it stands, which nothing here judges yet")
        if faults:
            raise Refused(f"{what} cannot be written yet: {_first(faults)}. "
                          f"Nothing was written", faults=faults)

    @staticmethod
    def _proof_refused(found, level: str, what: str) -> None:
        """Refuse a proof (:meth:`machine`'s checks 3 and 7): a layout the
        game failed whatever ``level`` says, and one below ``level``."""
        if found.failed is not None:
            raise Refused(
                f"{what} failed in the game: {found.failed}. The layout does "
                f"not do what its rule says, and proof= does not reach a "
                f"layout the game has failed; tools/probe_machines.py runs "
                f"it again. Nothing was written", faults=[found.failed])
        if not found.at_least(level):
            raise Refused(
                f"{what} has not been run in the game as it would stand here "
                f"-- {found}. Run it with tools/probe_machines.py, or pass "
                f"proof='static' to build it on the static checks alone. "
                f"Nothing was written", faults=[str(found)])

    def _occupancy(self, placed, cells: dict, volume: dict, expects: dict,
                   what: str, *, dig: bool, overwrite: bool):
        """What stands in the machine's cells (:meth:`machine`'s check 9):
        ``(writes, written, already, cleared, removed)`` -- the cells to
        write with their states, the machine cells written, those already
        holding their block, the volume cells written air, and what is
        taken, by block -- or one refusal naming every cell taken."""
        writes: dict = {}
        written, already, cleared = [], [], []
        removed: dict = {}
        faults = []

        def taken(found) -> None:
            if not _empty(found):
                removed[found.name] = removed.get(found.name, 0) + 1

        def wet(cell, found) -> str:
            if holds_water(found.name, found.properties):
                return (f"{cell} holds {found}, and a machine is not written "
                        f"into water: drain it first with grade(drain=True)")
            return (f"{cell} holds {found}, and a machine is not written "
                    f"into lava")

        for cell in sorted(cells):
            want = cells[cell]
            found = self._read(cell)
            if _same_standing(found, want, played(want.name)):
                already.append(cell)
            elif holds_fluid(found.name, found.properties):
                faults.append(wet(cell, found))
            elif (_empty(found) or (dig and _takes(found)) or overwrite):
                taken(found)
                writes[cell] = want
                written.append(cell)
            else:
                advice = ("pass dig=True to set it into the ground"
                          if _takes(found) else
                          "pass overwrite=True to write over it")
                faults.append(f"{cell} holds {found}, where the machine needs "
                              f"{want}: {advice}")
        for cell in sorted(volume):
            found = self._read(cell)
            if _empty(found):
                continue
            if holds_fluid(found.name, found.properties):
                faults.append(wet(cell, found))
            elif (dig and _takes(found)) or overwrite:
                taken(found)
                writes[cell] = _AIR
                cleared.append(cell)
            else:
                faults.append(f"{cell} holds {found}, in the space the "
                              f"machine keeps clear ({volume[cell]})")
        for cell in sorted(expects):
            found = self._read(cell)
            if not _state_matches(found, expects[cell]):
                faults.append(f"{cell} holds {found}, where the machine "
                              f"expects {expects[cell]}")
        if faults:
            taken_cells = _first(faults, "cells are taken")
            raise Refused(f"{what} cannot be written: {taken_cells}. Nothing "
                          f"was written", faults=faults)
        return writes, written, already, cleared, removed

    @staticmethod
    def _signal_refused(check, found, what: str) -> list:
        """Refuse what the signal check found (:meth:`machine`'s check 12),
        every fault of it in one refusal: the surroundings rule's, then the
        model's -- a cell its next update would change, a declared sink no
        lever reaches -- and every entry the model did not judge, a fault
        unless the game has run the layout. The message is the
        surroundings rule's where it found anything, naming the wiring's
        faults after it, and the wiring's otherwise. Returns the entries not
        judged, for the result."""
        around = [fault for fault in check.faults if isinstance(fault, str)]
        wired = [fault for fault in check.faults if not isinstance(fault, str)]
        if found.level not in _TRUSTED:
            wired += [f"not judged, and the game has not run this layout: "
                      f"{entry}" for entry in check.unjudged]
        if around:
            things = ("a thing beside it is" if len(around) == 1
                      else f"{len(around)} things beside it are")
            besides = (f" It would not be wired as its rule says either -- "
                       f"{_first(wired)}." if wired else "")
            raise Refused(
                f"{what} would stand where {things} not its own to change, "
                f"first: {around[0]}; what goes between a machine and the "
                f"world is not judged yet, so a machine is written two blocks "
                f"clear of any signal source or reader it does not own, and "
                f"clear of what its play would power past a conductor, set "
                f"off, melt, wake or drop -- move it, or move them.{besides} "
                f"Nothing was written", faults=around + wired)
        if wired:
            raise Refused(f"{what} would not be wired as its rule says -- "
                          f"{_first(wired)}. Nothing was written",
                          faults=wired)
        return list(check.unjudged)

    def _machine_walk(self, placed, hands, doorstep, writes: dict, what: str):
        """The walk from ``doorstep`` to every hand port's stand and back,
        with the plan laid (:meth:`machine`'s check 14), or a refusal
        naming every control nobody can come to and leave. Returns the
        walk."""
        space = StepSpace(self.save, overlay=writes or None,
                          dimension=self.dimension)
        if space.stand_top(*doorstep) is None:
            if StepSpace(self.save, dimension=self.dimension
                         ).stand_top(*doorstep) is None:
                raise NBTError(f"there is nothing to stand on at {doorstep}, "
                               f"or no room above it -- give the block your "
                               f"feet are on, not the air you are in")
            fault = (f"the doorstep {doorstep} would be covered by the "
                     f"machine: nobody could stand there to come to its "
                     f"controls")
            raise Refused(f"{what} cannot be written: {fault}. Nothing was "
                          f"written", faults=[fault])
        corner1, corner2 = placed.box()
        points = [corner1, corner2, doorstep] + [port.stand for port in hands]
        low = (min(p[0] for p in points) - 2, min(p[1] for p in points) - 1,
               min(p[2] for p in points) - 2)
        high = (max(p[0] for p in points) + 2,
                max(p[1] for p in points) + HEAD_ROOM,
                max(p[2] for p in points) + 2)
        walked = reachable(space, doorstep, low, high)
        faults = []
        for port in hands:
            if port.stand not in walked.reached:
                faults.append(f"nobody can get from the doorstep {doorstep} "
                              f"to {port.stand}, where a player stands to "
                              f"work port {port.name!r}")
            elif port.stand in walked.stranded:
                faults.append(f"{port.stand}, where a player stands to work "
                              f"port {port.name!r}, is one-way: you get there "
                              f"and not back")
        if faults:
            raise Refused(f"{what} cannot be written: a player cannot come "
                          f"to its controls from the doorstep and go back -- "
                          f"{_first(faults)}. Nothing was written",
                          faults=faults)
        return walked

    def _machine_pastes(self, writes: dict, versions: dict, what: str) -> list:
        """The write (:meth:`machine`'s check 15): one paste a chunk, in
        chunk order, each at its chunk's DataVersion, its box tight to the
        cells written there and a structure void in every other cell, its
        cells set in ``(y, z, x)`` order -- then held to the plan, every
        cell the pastes write being one the plan writes, with its state,
        and no other, or an ``NBTError``: a bug here, before any write."""
        by_chunk: dict = {}
        for cell, state in writes.items():
            by_chunk.setdefault((cell[0] >> 4, cell[2] >> 4), {})[cell] = state
        pastes = []
        for chunk in sorted(by_chunk):
            part = by_chunk[chunk]
            low = tuple(min(cell[i] for cell in part) for i in range(3))
            high = tuple(max(cell[i] for cell in part) for i in range(3))
            made = Schematic.new(*(top - bottom + 1
                                   for bottom, top in zip(low, high)),
                                 versions[chunk], fill=STRUCTURE_VOID)
            for cell in sorted(part, key=_yzx):
                made.set_block(cell[0] - low[0], cell[1] - low[1],
                               cell[2] - low[2], part[cell])
            pastes.append(self._paste_of(made, low, paste_air=True,
                                         entities=False))
        held: dict = {}
        count = 0
        for paste in pastes:
            made = paste.schematic
            width, height, length = made.size
            palette = made.palette
            slots = made.indices()
            x0, y0, z0 = paste.corner
            for y in range(height):
                for z in range(length):
                    for x in range(width):
                        state = palette[slots[(y * length + z) * width + x]]
                        if state.name == STRUCTURE_VOID:
                            continue
                        count += 1
                        held[(x0 + x, y0 + y, z0 + z)] = state
        astray = sorted(cell for cell in set(held) | set(writes)
                        if held.get(cell) != writes.get(cell))
        if count != len(writes) or astray:
            where = (f"first at {astray[0]}, where they hold "
                     f"{held.get(astray[0])} and the plan "
                     f"{writes.get(astray[0])}" if astray else
                     "a cell in two of them")
            raise NBTError(f"{what}: its pastes write {count} cells and its "
                           f"plan {len(writes)}, {where} -- a bug here; "
                           f"nothing was written")
        return pastes

    # -- what finish() asks ---------------------------------------------------

    def _machine_faults(self, record: _MachineRecord, *, exact: bool):
        """Every way the machine ``record`` holds does not stand as it was
        written, over the world as it stands, and what of it was not
        judged: ``(faults, unjudged)``, each a list of strings.

        Written cells are held to the states written -- exactly, with
        ``exact`` (right after the write, which nothing has touched), and
        otherwise but for what a block update derives (``_same_crown``);
        cells that stood already, as they may stand in play
        (``_same_standing`` with ``standing.played``); the volume empty;
        the expects as expected; and its signals by ``standing.
        signal_check`` with the cells the write excused (the record's
        ``spill``: the call's ``spill=`` and the volume kept for a flow).
        An entry the signal check
        did not judge is a fault where the record's proof is below
        ``equivalent``, and is returned as not judged otherwise -- never
        dropped. Reads only."""
        placed = record.placed
        faults = []
        cells = placed.world_cells()
        for cell in sorted(cells):
            want = cells[cell]
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, where the "
                              f"machine has {want}")
                continue
            if cell in record.written:
                same = (found.canonical() == want.canonical() if exact
                        else _same_crown(found, want))
            else:
                same = _same_standing(found, want, played(want.name))
            if not same:
                faults.append(f"{cell} holds {found}, where the machine has "
                              f"{want}")
        for cell in sorted(set(record.cleared) | set(placed.world_volume())):
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, in the space "
                              f"the machine keeps clear")
            elif not _empty(found):
                faults.append(f"{cell} holds {found}, in the space the "
                              f"machine keeps clear")
        for cell, want in sorted(placed.world_expects().items()):
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, where the "
                              f"machine expects {want}")
            elif not _state_matches(found, want):
                faults.append(f"{cell} holds {found}, where the machine "
                              f"expects {want}")
        try:
            check = signal_check(placed, self.save, dimension=self.dimension,
                                 spill=record.spill)
        except Refused as refused:
            faults.append(f"its signals cannot be judged: {refused}")
            return faults, []
        faults += [str(fault) for fault in check.faults]
        if record.proof.level in _TRUSTED:
            return faults, list(check.unjudged)
        faults += [f"not judged, and the game has not run this layout: "
                   f"{entry}" for entry in check.unjudged]
        return faults, []

    @staticmethod
    def _machines_refused(machines, strict: bool) -> None:
        """With ``strict``, refuse the machine faults ``finish()`` found
        (:meth:`_machines_checked_again`): the build is in memory and
        unsaved, and the caller fixes them or finishes without it."""
        if strict and machines:
            body = (f"{len(machines)} machine faults, first: {machines[0]}"
                    if len(machines) > 1 else
                    f"a machine fault: {machines[0]}")
            raise Refused(f"{body}. The build is in memory and unsaved; fix "
                          f"them, or finish without strict=True to save it "
                          f"as it is", faults=machines)

    def _machines_checked_again(self):
        """``finish()``'s machine pass: every machine this session wrote,
        in the order written, checked again over the world as it now
        stands (:meth:`_machine_faults`). Returns ``(faults, unjudged)``,
        each entry opened ``machine '<name>': ``."""
        machines, unjudged = [], []
        for record in self._machines:
            faults, notes = self._machine_faults(record, exact=False)
            machines += [f"machine {record.name!r}: {fault}"
                         for fault in faults]
            unjudged += [f"machine {record.name!r}: not judged: {note}"
                         for note in notes]
        return machines, unjudged
