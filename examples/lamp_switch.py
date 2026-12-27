"""Lay a lamp switch -- a floor lever lighting a redstone lamp twenty cells
of wire away, round a corner -- the guarded way.

    python examples/lamp_switch.py <world> --at X Z            # a dry run
    python examples/lamp_switch.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> lamp-switch

``--at X Z`` is the column of the lever; ``--y`` the floor block under it,
by default the ground there. ``--facing`` and ``--mirrored`` turn the
switch as a ``Frame`` does: designed facing south, its line runs south
from the lever and turns east into the lamp. ``--casing`` names the block
its line stands on, ``minecraft:stone`` by default, which on a stone floor
is already there. A player works the lever from the floor block in front
of it, and comes to it from the block three in front: the doorstep.

The session runs in the order every real one should: a worksite over the
switch and four blocks round it, a protected ring three to four blocks out
(clear of the one block ``finish()`` settles beside a write), the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves -- the aftercare, the checks, and only then the save. The
site's hash class is printed first, before anything is opened: the game's
own update order of the switch's dust depends on it, and a site whose
footprint crosses a hash seam is almost always one no verdict covers -- a
verdict covers one only at a residue it ran at -- so the default proof
refuses it, and the line says how far to move.

Each check is printed: what ``finish()`` found checking the machine again,
what the game will not keep, the box's audit (water, moving water, stale
maps) and the worksite's own. A dry run keeps even its snapshot out of the
world, and a write that saves nothing -- refused, interrupted, or a check
found something -- takes back the snapshot it took, so the world is left
as it was found and the same ``--name`` may be tried again at another
site. It takes back only what it made, its manifest first, so that what
it cannot take back -- which it names -- is never a worksite over part of
a snapshot. A worksite an earlier session left under that name is never
taken out (a write at its own site resumes it, as ``Worksite.open``
resumes one), and a directory under that name that holds no worksite --
a backup somebody made by hand, even one made while the world was read
-- refuses a write, which neither takes its snapshot into it nor removes
it. A save that stops short keeps its snapshot, the way back, and says
so. ``--name`` is that directory's, under the world's ``worksites``, so
it is refused anywhere it would not be one plain name on every system
the world is copied to -- a device Windows keeps, or a character it
refuses, among them -- or where the worksite tools would read it as no
worksite. Exit 0 when it saved, or when a dry run found nothing; 1 when
a check found something, and nothing was saved -- unless what reached
the disk is not what was built, a save left unaccepted beside its
snapshot; 2 when the writer refused or something failed -- a casing the
game has no such block for among them -- with the reason on stderr.

The session is :func:`lay`, which lays any machine rule this way --
``examples/hopper_run.py`` lays a hopper run through it -- so the worksite,
the protected ring, the name guards, the take-out and the exit status
(:func:`exit_status`) are one implementation for every example that lays a
machine; :func:`run` is a lamp switch laid by it.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile

# Make the modules importable when run from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.craft import Worksite, audit  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    POSITIONAL_BLOCKS, hash_class, nearest_interior)
from heaton_voxel.craft.build.machines.standing import played  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError, encode, world_is_open  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402

#: How far round the switch the worksite reaches, in blocks.
MARGIN = 4

#: The doorstep: the floor block three in front of the lever, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, -3)

#: What a worksite's name holds on no system, since it is one directory
#: under the world's worksites and a world is copied from one system to
#: another: a separator of either kind; a colon, which on Windows makes a
#: name a path on a drive -- ``C:x`` the directory x in drive C's current
#: one, wherever the world is, and ``C:`` that one itself -- or, after a
#: name, a stream of a file; a NUL, which no path holds; and what else
#: Windows refuses in a name, ``<>"|?*`` and the other control characters.
NOT_IN_A_NAME = ("/", "\\", ":", "\0", "<", ">", '"', "|", "?",
                 "*") + tuple(chr(code) for code in range(1, 32))

#: The names Windows keeps for its devices, read in any case and whatever
#: follows a period: ``worksites\aux`` there is the auxiliary device,
#: wherever the world is, and ``nul.txt`` the null one. They are the
#: standard library's, which ``ntpath.isreserved`` reads from Python 3.13
#: on, and the tests hold them to it.
DEVICES = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {port + digit for port in ("COM", "LPT")
       for digit in "123456789\u00b9\u00b2\u00b3"})

#: What ``Worksite.retire`` renames a worksite to before it deletes it.
#: The worksite tools read a directory so named as a retire cut short and
#: never a worksite: ``worksite list`` offers to finish deleting it, and a
#: retire of the name after it deletes it, naming it in its look first.
#: Spelled in another case it is no worksite's name to them either:
#: ``list`` calls it misnamed, and a retire that finds one where it
#: renames to, on a system that ignores case, refuses and leaves it.
RETIRING = ".retiring-"


def worksite_directory(world: str, name, *, example: str = "lamp-switch",
                       path=os.path) -> str:
    """``<world>/worksites/<name>``: the directory a write takes its
    snapshot into, and the one directory it may take out again.

    Refused (an ``NBTError`` saying why) unless ``name`` is a plain name,
    one directory directly under the world's worksites on every system,
    and a worksite to the tools that read them: not empty, ``.`` or
    ``..``; none of :data:`NOT_IN_A_NAME`; not ending in a space or a
    period, which Windows drops, so that ``lamp-switch.`` is another
    session's ``lamp-switch`` there and ``.. `` the world itself; not one
    of the :data:`DEVICES` Windows keeps; not beginning
    :data:`RETIRING`; and, whatever else a system makes of a name,
    resolving directly under the worksites. ``example`` is the plain name
    the refusal offers in its place, the example's own default: a session
    of :func:`lay` passes its label hyphenated, so a hopper run's says
    ``hopper-run``. ``path`` is the path module that joins and resolves
    it, the system's own unless a caller asks what another makes of a
    name -- ``ntpath`` what Windows does, though only Windows itself
    resolves a device."""
    home = path.join(world, "worksites")
    if not isinstance(name, str) or name in ("", ".", ".."):
        why = ""
    elif any(mark in name for mark in NOT_IN_A_NAME):
        mark = next(mark for mark in name if mark in NOT_IN_A_NAME)
        why = f", which holds {mark!r}"
    elif name.endswith((" ", ".")):
        why = ", which Windows reads without the space or period it ends in"
    elif name.partition(".")[0].rstrip(" ").upper() in DEVICES:
        why = ", which Windows reads as one of its devices"
    elif name.casefold().startswith(RETIRING):
        why = (", which the worksite tools read as a retire cut short, "
               "never a worksite")
    elif (path.dirname(path.abspath(path.join(home, name)))
          != path.abspath(home)):
        why = ", which resolves elsewhere"
    else:
        return path.join(home, name)
    raise NBTError(f"the name is the worksite's directory under the "
                   f"world's worksites, so a plain name such as "
                   f"{example}, not {name!r}{why}")


#: How the writer begins what it names of a clock -- a loop the signal
#: model finds, or a daylight detector -- for each chunk border the box of
#: its cells crosses (``Builder.machine``, PLAN.md's chunk-border finding).
BORDER = "it crosses the chunk border "


def crossings(result) -> list:
    """What ``result``, a machine's result, names of each chunk border the
    machine crosses, in the writer's own words and order: empty for a
    machine in one chunk, and for one that is no clock."""
    return [entry for entry in result.unjudged if entry.startswith(BORDER)]


def refuse_unless_a_worksite(target: str) -> None:
    """Refuse a write under ``target``, which is there, unless it holds a
    worksite's manifest: anything else there -- a backup somebody made by
    hand -- is theirs, and a write neither takes its snapshot into it nor
    removes it."""
    if not os.path.isfile(os.path.join(target, "manifest.json")):
        raise NBTError(f"{target} holds no manifest.json, so it is no "
                       f"worksite: what somebody made there by hand, a "
                       f"backup perhaps, is theirs, and a write neither "
                       f"takes its snapshot into it nor removes it -- give "
                       f"this one another name")


def take_out(target: str) -> str | None:
    """Take out ``target``, a snapshot directory this call made and saved
    nothing over: None once it is gone, and otherwise what is left of it,
    said for a person to remove by hand.

    Its manifest goes first, since a manifest is what makes a directory a
    worksite: a take-out cut short -- an interrupt, or a file another
    process holds open, as Windows' indexer and Defender hold a file just
    written -- leaves the whole snapshot or no worksite, never a manifest
    over part of a snapshot, which a write at the same site would resume
    and then find its copies gone."""
    try:
        os.unlink(os.path.join(target, "manifest.json"))
    except FileNotFoundError:
        pass    # the snapshot stopped short of its manifest, or never began
    except OSError as exc:
        return (f"{target} stays whole, the snapshot of a write that saved "
                f"nothing, since its manifest.json could not be taken out "
                f"({exc}): remove it by hand")
    shutil.rmtree(target, ignore_errors=True)
    if os.path.lexists(target):
        return (f"part of {target} stays, which could not be taken out; it "
                f"holds no manifest.json, so it is no worksite: remove it "
                f"by hand")
    return None


def ring(low, high, y0: int, y1: int) -> dict:
    """The four strips three to four blocks outside the box ``low``..``high``
    on x and z, from ``y0`` to ``y1``, by side: what the session must leave
    as it found it."""
    (x0, _, z0), (x1, _, z1) = low, high
    return {
        "north": ((x0 - 4, y0, z0 - 4), (x1 + 4, y1, z0 - 3)),
        "south": ((x0 - 4, y0, z1 + 3), (x1 + 4, y1, z1 + 4)),
        "west": ((x0 - 4, y0, z0 - 4), (x0 - 3, y1, z1 + 4)),
        "east": ((x1 + 3, y0, z0 - 4), (x1 + 4, y1, z1 + 4)),
    }


def stored_block_entities(save, box, *, dimension: str | None = None,
                          less=("x", "y", "z")) -> dict:
    """Every block entity ``save`` stores in ``box``, ``(low, high)``, each
    encoded without the keys ``less`` names, its place unless said:
    ``{cell: [bytes, ...]}``, in cell order. A list a cell, since a block
    set over a chest leaves the chest's block entity stored, whatever
    stands there now. A chunk that is not there stores none; one that does
    not read raises."""
    (x0, y0, z0), (x1, y1, z1) = box
    dim = save.dimension(dimension)
    found: dict = {}
    for chunk_x in range(x0 >> 4, (x1 >> 4) + 1):
        for chunk_z in range(z0 >> 4, (z1 >> 4) + 1):
            chunk = dim.chunk(chunk_x, chunk_z)
            if chunk is None:
                continue
            for tag in chunk.data.get("block_entities") or ():
                x, y, z = cell = tuple(int(tag[axis]) for axis in "xyz")
                if x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1:
                    kept = type(tag)({key: value for key, value in tag.items()
                                      if key not in less})
                    found.setdefault(cell, []).append(encode(kept))
    return dict(sorted(found.items()))


def as_laid(found, want) -> bool:
    """Whether ``found``, a cell's state or None, is the rule's ``want``
    there, but for the properties play moves (``standing.played``): what a
    session asks of a machine that may stand already."""
    if found is None or want is None or found.name != want.name:
        return False
    moves = played(want.name)
    given, asked = found.canonical().properties, want.canonical().properties
    return all(given.get(key) == value for key, value in asked.items()
               if key not in moves)


def _worked_boxes(given) -> tuple:
    """What ``before`` returned, as boxes ``((low, high), ...)`` with each
    low corner under its high one, or the ``TypeError``: a session that
    cannot say where it worked cannot be read back."""
    try:
        boxes = []
        for corner1, corner2 in given:
            (ax, ay, az), (bx, by, bz) = corner1, corner2
            boxes.append((tuple(map(min, corner1, corner2)),
                          tuple(map(max, corner1, corner2))))
    except (TypeError, ValueError):
        raise TypeError(f"before returns the boxes it wrote in, "
                        f"((low, high), ...), empty where it did nothing, "
                        f"not {given!r}") from None
    return tuple(boxes)


def _astray(site, save, boxes, built, *, dimension) -> str | None:
    """The first way ``save``, the world read back, differs from what stood
    in ``boxes`` before the save, said for a person, or None: ``built`` is
    ``(diff, block entities)`` a box, as the session's own world gave
    them."""
    for box, (diff, held) in zip(boxes, built):
        found = site.diff(*box, save=save)
        if found != diff:
            cell = min(cell for cell in {*found, *diff}
                       if found.get(cell) != diff.get(cell))
            return (f"{cell} holds "
                    f"{save.get_block(*cell, dimension=dimension)}, which is "
                    f"not what the session left there")
        stored = stored_block_entities(save, box, dimension=dimension)
        if stored != held:
            cell = min(cell for cell in {*stored, *held}
                       if stored.get(cell) != held.get(cell))
            return (f"the block entity stored at {cell} is not the one the "
                    f"session left there")
    return None


def checks(b, placed, site, report, dimension, boxes=()) -> list:
    """Every check after the aftercare, as the problems it found: the
    machine's own box audited, and each of ``boxes``, where a session worked
    before the machine."""
    problems = [f"finish(): {fault}" for fault in report.machines]
    problems += [f"the game will not keep {fault}"
                 for fault in report.unsupported
                 if fault.kind != "one-way door"]
    # Water the machine lays moving -- a stream's flows, a lift's head
    # flow -- is the machine working; a body that moves anywhere else is
    # still a problem.
    own = {cell for cell, state in placed.world_cells().items()
           if state.name == "minecraft:water"}
    for box in (placed.box(), *boxes):
        found = audit(b.save, *box, dimension=dimension)
        said = [f"audit: the game will not keep {fault}"
                for fault in found.unsupported
                if fault.kind != "one-way door"]
        said += [f"audit: {leak}" for leak in found.leaks]
        said += [f"audit: moving water from {body.seed}"
                 for body in found.flowing if not body.flowing <= own]
        said += [f"audit: stale heightmaps in chunk {chunk}"
                 for chunk in found.heightmaps]
        # Two boxes may overlap, and one fault is said once.
        problems += [fault for fault in said if fault not in problems]
    if site.check():
        problems.append(f"site.check() found {list(site.check())}")
    return problems


def lay(world, rule, x: int, z: int, *, label: str, doorstep=None,
        y: int | None = None, facing: str = "south", mirrored: bool = False,
        write: bool = False, name: str, dimension: str | None = None,
        out=print, then=None, then_result=None,
        allow_destruction: bool = False, proof: str | None = None,
        before=None) -> dict:
    """One session laying a machine rule: worksite, machine, finish,
    checks, and a save only with ``write`` and nothing found.

    ``rule`` is the rule -- a value with ``turned(frame)`` and ``casing``,
    as ``LampSwitch`` and ``HopperRun`` are -- or a function of no
    arguments that makes it, called once the world and the name are
    checked, so that a refusal of either comes before any of the rule's
    own, as :func:`run` has it. ``(x, z)`` is the column of the rule's
    local ``(0, 0, 0)`` -- a lamp switch's lever, a hopper run's intake --
    and ``y`` the floor block under it, the ground there by default; the
    rule is turned by ``Frame((x, y, z), facing, mirrored=mirrored)``.
    ``label`` names it in the first line said, as ``"lamp switch"`` does,
    and its last word the strips of the protected ring round it
    (``"beside the switch, north"``). ``doorstep`` is the local cell --
    ``(across, up, out)``, designed facing south -- of the floor block a
    player comes to its hand controls from, which the writer walks from,
    or None for a rule worked by no hand; or a function of the placed
    circuit giving that cell, asked once ``before`` has run, for a doorstep
    only the world can say. ``then``, where given, is a
    function of the placed circuit giving one more line, said right after
    the result is described: what a person does with the machine.
    ``then_result``, where given, is the same of the placed circuit and
    the writer's ``MachineResult``, for a line that says what the result
    names -- a chunk border a clock crosses (:func:`crossings`), say --
    and is refused with ``then``: a session says one line after its
    result. ``name`` is the worksite's and the machine's, held to
    :func:`worksite_directory`, whose refusal offers the label hyphenated
    as the plain name to give -- ``lamp-switch``, ``hopper-run`` -- which
    is each example's default ``--name``. ``allow_destruction`` is handed
    to ``Builder.machine`` as it is: a machine that moves itself or
    destroys what it reaches -- a flying machine -- is written only with
    it True, and only from a worksite's builder, which this session's is;
    every other machine leaves it False. ``proof``, where given, is handed
    to ``Builder.machine`` as its ``proof=`` -- ``"static"`` for a layout
    the game has not run, which the example calling ``lay`` says in its
    own first line -- and None, the default, leaves the writer's own
    default, so every example that names none is written as it always
    was.

    ``before``, where given, is a function of the session's Builder and the
    placed circuit, for the work a site needs that is no part of the
    machine: a dungeon taken down, a ladder hung. It runs once the ring is
    protected and before the machine is written, writes through that
    Builder alone, so the guard admits every cell of it, and returns the
    boxes it worked in, ``((low, high), ...)``, world corners, empty where
    it did nothing. Each of those boxes is held as the machine's own is: one
    line says how much changed in it, it is audited with the machine's, and
    before a save is accepted its blocks, and every block entity stored in
    it, are read back from the disk against what the session left there. It
    is no way to write over what somebody built: the machine itself is
    written with ``dig=True`` and never ``overwrite=True``, which would
    empty a chest a later session finds full.

    The first line, said before anything is opened, is where it stands,
    its casing where the rule has one (``rule.casing`` None, as night
    lights' is, says none), and the hash class of its site: for a rule holding dust or a piston,
    whose updates the game takes in an order the site's position fixes,
    a site whose footprint crosses a hash seam is almost always one no
    verdict covers -- a verdict covers one only at a residue it ran at --
    and the line says how far to move; for any other, a verdict of it
    covers every site, interior or seamed, and the line says so.

    Returns ``{"result", "report", "problems", "saved", "diff"}``; a
    refusal is the writer's own ``Refused``, raised with nothing written
    -- and with ``write``, the worksite this call took its snapshot for
    taken out again whenever nothing was saved, so nothing of the session
    is left in the world. Only what the call made is taken out, and what
    of it cannot be is said through ``out``. A write under a name whose
    directory is there and holds no worksite is refused before anything
    is opened, and so is one whose directory somebody makes there while
    the world is read: the call makes the snapshot's directory itself, in
    one step nothing can come between. A save that stops short keeps the
    snapshot, the way back, and says so through ``out``.

    A save is read back from the disk before it is accepted: the box
    block by block against what the session changed, and what the rule
    holds -- its block entities and what they hold, its occupants, and
    whatever else stands in its claim -- as the placed circuit's
    ``verify`` reads it at rest, against the same reading of the session's
    world taken before the save, so that a machine the session left
    standing as it was played is held to how it was left. Where either
    differs, what reached the disk is not what was built: a problem, said
    with the first complaint the disk adds where the rule's reading finds
    one, and the save left unaccepted beside its snapshot."""
    if then is not None and then_result is not None:
        raise TypeError("lay says one line after the result: give then or "
                        "then_result, not both")
    world = os.path.abspath(os.path.expanduser(os.fspath(world)))
    if world_is_open(world):
        raise NBTError(f"{world} is open in Minecraft: quit to the title "
                       f"screen first, or the game overwrites this build")
    target = worksite_directory(world, name,
                                example=label.replace(" ", "-"))
    if write and os.path.lexists(target):
        refuse_unless_a_worksite(target)
    if callable(rule):
        rule = rule()
    # Where it stands, and the hash class of its site, before anything is
    # opened: its floor the ground under the rule's (0, 0, 0), read from
    # the world as it stands -- which a path that is no save refuses here,
    # before a write makes anything in it.
    save = MinecraftSave.load(world)
    if y is None:
        y = Builder(save, dimension=dimension).ground(x, z)
    placed = rule.turned(Frame((x, y, z), facing, mirrored=mirrored))
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    site_of = hash_class(placed.corner(), size)
    if not any(state.name in POSITIONAL_BLOCKS
               for state in placed.world_cells().values()):
        moves = ("; it holds no dust and no piston, so a verdict of it "
                 "covers every site")
    elif site_of.interior:
        moves = ""
    else:
        shifts = nearest_interior(placed.corner(), size)
        moves = (f"; moved by any of {list(shifts)} it stands on an interior "
                 f"site, which a verdict can cover")
    # A rule with no casing -- night lights, whose lamps stand on what the
    # world puts under them -- is said without one.
    on = "" if rule.casing is None else f", on {rule.casing}"
    out(f"{label} at {placed.box()}, facing {facing}"
        f"{' mirrored' if mirrored else ''}{on}: hash {site_of}{moves}")
    (x0, _, z0), (x1, _, z1) = placed.box()
    scratch = (None if write else
               tempfile.mkdtemp(prefix=f"{label.replace(' ', '-')}-"))
    # A write's snapshot lives in the world, at target. What this call
    # makes there -- that directory, and the worksites directory if the
    # world had none -- is taken out again unless the build is saved: it
    # would hold the world as it still stands, and would refuse the same
    # name at any other site. What was there before the call stays, link
    # or file or directory, whatever it holds; so each is made here by
    # os.mkdir, which makes a directory or finds one there in one step,
    # and what was found -- made since the check above, perhaps -- is
    # never written into unless it is a worksite, nor taken out.
    home = os.path.dirname(target)
    made_home = fresh = saving = saved = accepted = False
    try:
        if write:
            try:
                os.mkdir(home)
                made_home = True
            except FileExistsError:
                pass
            try:
                os.mkdir(target)
                fresh = True
            except FileExistsError:
                refuse_unless_a_worksite(target)
        directory = None if write else os.path.join(scratch, name)
        site = Worksite.open(world, (x0 - MARGIN, z0 - MARGIN),
                             (x1 + MARGIN, z1 + MARGIN), name=name,
                             dimension=dimension, directory=directory)
        b = site.builder()
        beside = label.rsplit(" ", 1)[-1]
        for side, corners in ring(*placed.box(), y - 4, y + 4).items():
            site.protect(*corners, name=f"beside the {beside}, {side}")
        boxes = (() if before is None else
                 _worked_boxes(before(b, placed)))
        if callable(doorstep):
            doorstep = doorstep(placed)
        if doorstep is not None:
            doorstep = placed.world_cell(doorstep)
        result = b.machine(placed, doorstep=doorstep, dig=True, name=name,
                           allow_destruction=allow_destruction,
                           **({} if proof is None else {"proof": proof}))
        out(result.describe())
        if then is not None:
            out(then(placed))
        if then_result is not None:
            out(then_result(placed, result))
        report = b.finish()
        out(f"  {report!r}")
        problems = checks(b, placed, site, report, dimension, boxes)
        diff = site.diff(*placed.box())
        out(f"the session changed {len(diff):,} blocks")
        worked = [site.diff(*box) for box in boxes]
        for box, changed in zip(boxes, worked):
            out(f"  before the machine, in {box}: {len(changed):,} "
                f"block{'' if len(changed) == 1 else 's'} changed")
        if problems:
            for problem in problems[:12]:
                out(f"FOUND: {problem}")
            out(f"nothing was saved ({len(problems)} found)")
        elif write:
            # What reached the disk is read back before it is accepted: the
            # blocks by the diff, which compares block states only, and what
            # the rule holds -- its block entities and what they hold, its
            # occupants, whatever else stands in its claim -- by its own
            # reading at rest, held to the same reading of the session's
            # world taken before the save rather than to no complaint at
            # all, since a machine the session left standing as it was
            # played -- a hopper keeping what it held -- reads so on the
            # disk too.
            built = placed.verify(b.save, at_rest=True, dimension=dimension)
            stood = [(changed, stored_block_entities(b.save, box,
                                                     dimension=dimension))
                     for box, changed in zip(boxes, worked)]
            saving = True
            site.save.save()
            saved = True
            reread = MinecraftSave.load(world)
            if site.diff(*placed.box(), save=reread) != diff:
                problems.append("what reached the disk is not what was built")
            else:
                landed = placed.verify(reread, at_rest=True,
                                       dimension=dimension)
                if landed != built:
                    added = [complaint for complaint in landed
                             if complaint not in built]
                    problems.append(
                        "what reached the disk is not what was built"
                        + (f": {added[0]}" if added else ""))
                else:
                    astray = _astray(site, reread, boxes, stood,
                                     dimension=dimension)
                    if astray is not None:
                        problems.append("what reached the disk is not what "
                                        f"was built: {astray}")
            if problems:
                out(f"FOUND: {problems[-1]}")
            else:
                site.accept()
                accepted = True
                out(f"saved and accepted; Worksite.rollback(world, {name!r}) "
                    f"undoes it")
        else:
            out("dry run: nothing was saved")
        return {"result": result, "report": report, "problems": problems,
                "saved": saved, "diff": diff}
    finally:
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)
        if saving:
            # Once the save has begun the snapshot is the way back from
            # whatever of the world it wrote, so it stays, and is named.
            if not saved:
                out(f"the save stopped short: {target} stays, not "
                    f"accepted, and Worksite.rollback(world, {name!r}) puts "
                    f"back whatever of the world it wrote")
            elif not accepted:
                out(f"{target} stays, not accepted: Worksite.rollback("
                    f"world, {name!r}) puts back what was saved")
        else:
            left = take_out(target) if fresh else None
            if made_home:
                try:
                    os.rmdir(home)
                except OSError:
                    pass    # it holds what was left, or what others put there
            if left is not None:
                out(left)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "lamp-switch", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a lamp switch on ``casing``, its lever in the
    column ``(x, z)``: :func:`lay` with ``LampSwitch(casing=casing)``,
    made once the world and the name are checked, the label ``"lamp
    switch"`` and the player's :data:`DOORSTEP`, every other argument
    handed on. What it says, returns and raises is :func:`lay`'s."""
    return lay(world, lambda: LampSwitch(casing=casing), x, z,
               label="lamp switch", doorstep=DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out)


def exit_status(session) -> int:
    """The exit status of ``session()``, one call of :func:`lay` -- or of a
    function laying through it, as :func:`run` is: 0 when it saved, or
    when a dry run found nothing; 1 when a check found something, and
    nothing was saved -- unless what reached the disk is not what was
    built, a save left unaccepted beside its snapshot; 2 when the writer
    refused or something failed -- a refusal, a casing that does not
    parse, or a world that cannot be read or written -- with the reason on
    stderr, never a traceback."""
    try:
        found = session()
    except (NBTError, ValueError, OSError) as exc:
        # A refusal, a casing that does not parse, or a world that cannot
        # be read or written: each said, never a traceback, and never the
        # exit status of a check that found something. What was printed
        # goes out first -- stdout is held in a buffer when it is a pipe or
        # a file, and stderr is not -- so a log that takes both reads in
        # the order it was said, the site's class before the reason.
        sys.stdout.flush()
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1 if found["problems"] else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"), help="the lever's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the lever; the ground "
                             "there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the switch faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the line turns the other way")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block the line stands on")
    parser.add_argument("--name", default="lamp-switch",
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
