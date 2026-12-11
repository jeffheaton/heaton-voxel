"""Lay a note sequencer -- a floor lever and one line of repeaters in which
every note block is a block of the line, each beat played at its tick --
the guarded way.

    python examples/note_sequencer.py <world> --at X Z            # a dry run
    python examples/note_sequencer.py <world> --at X Z --write
    python examples/note_sequencer.py <world> --at X Z \\
        --tune "2:harp/6 2:bass/10+bell/13 4:pling/18"
    python -m heaton_voxel worksite rollback <world> note-sequencer

``--at X Z`` is the lever's column and ``--y`` the floor block under it, by
default the ground there: the sequencer stands on the ground as it is, its
lever, repeaters and note blocks a block high, each note block over the
block that gives its instrument. ``--facing`` and ``--mirrored`` turn the
sequencer as a ``Frame`` does: designed facing south, the line runs east
from the lever, a beat's second note block south of the line and its third
north, and the player stands west of the lever.

``--tune`` is the tune, a line of beats, each ``after:note`` or
``after:note+note`` or ``after:note+note+note`` -- ``after`` the redstone
ticks since the beat before (since the lever, for the first), 1 or more,
and each note ``instrument/pitch``, an instrument a block under a note
block gives it (``harp``, ``bass``, ``basedrum``, ``snare``, ``bell``,
``pling``, ``iron_xylophone``, ``cow_bell``, ...: ``music.INSTRUMENTS``)
and a pitch 0 to 24, two octaves of semitones from F sharp, one note block
each. Left out, the tune is the rule's sample (``NoteSequencer.SAMPLE``,
:data:`SAMPLE_TUNE` in this grammar): eight beats of eleven note blocks,
the tune the game has run, written at the writer's default proof. Any
other tune is a layout the game has not run, so this example passes
``proof="static"`` for it itself, and its first line says so: written on
the static signal model alone, no tick counted, nothing heard.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the sequencer and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves, the cell over every note block kept clear among them, since
anything standing there silences it -- the aftercare, the checks, and only
then the save. A dry run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is
the worksite's directory under the world's ``worksites`` and the machine's
name, ``note-sequencer`` by default, refused where it would not be one
plain name on every system.

Right after its result the session says where the lever stands, at which
end of the line in the compass words of the sequencer as it is placed,
where to stand to pull it and where the first and the last beat's note
blocks in the line stand, and then the rule's own words for how it is
played (``NoteSequencer.describe``): pull the lever and listen, push it
back to re-arm it in silence, and that retuning a note block by hand makes
it another tune than the one written.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a tune that does not parse or that
the rule refuses, or a site the verdicts do not cover, among them -- with
the reason on stderr.

The sequencer holds neither dust nor a piston, so a verdict of it covers
every site, and the first line says so.
"""

from __future__ import annotations

import argparse
import os
import sys

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.craft.build.machines.music import (  # noqa: E402
    Beat, Note, NoteSequencer)
from heaton_voxel.nbt import NBTError  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "note sequencer"

#: What the first line says of a tune other than the sample.
STATIC = ("a tune other than the sample is a layout the game has not run, "
          "so it is written at proof='static', on the static signal model "
          "alone: no tick is counted, and nothing here hears a note")


def tune_line(tune) -> str:
    """``tune``, a sequence of :class:`Beat`, as a ``--tune`` line: each
    beat ``after:instrument/pitch[+instrument/pitch]``, separated by a
    space. :func:`parse_tune` reads it back as the same tune."""
    return " ".join(
        f"{beat.after}:" + "+".join(f"{note.instrument}/{note.pitch}"
                                    for note in beat.notes)
        for beat in tune)


#: The rule's sample, :attr:`NoteSequencer.SAMPLE`, as a ``--tune`` line.
SAMPLE_TUNE = tune_line(NoteSequencer.SAMPLE)


def parse_tune(text: str) -> tuple:
    """``text``, a ``--tune`` line, as the beats it names: a tuple of
    :class:`Beat`, each holding a tuple of :class:`Note`. Beats are
    separated by white space; a beat is ``after:note[+note[+note]]`` and a
    note ``instrument/pitch``.

    Refused (a ``ValueError`` naming the beat) where a beat or a note is
    not of that form or its ``after`` or pitch is no whole number; what the
    values themselves may be -- an ``after`` of 1 or more, one to three
    notes, a pitch of 0 to 24, an instrument of ``music.INSTRUMENTS`` -- is
    the rule's to refuse, in its own words."""
    words = text.split()
    if not words:
        raise ValueError("--tune names no beat: give one or more "
                         "after:instrument/pitch[+instrument/pitch]")
    beats = []
    for k, word in enumerate(words):
        what = f"--tune's beat {k}, {word!r}"
        after, colon, notes = word.partition(":")
        if not colon or not notes:
            raise ValueError(f"{what} is after:instrument/pitch"
                             f"[+instrument/pitch], as 2:harp/6")
        try:
            after = int(after)
        except ValueError:
            raise ValueError(f"{what}: its after is a whole number of "
                             f"redstone ticks, not {after!r}") from None
        played = []
        for note in notes.split("+"):
            instrument, slash, pitch = note.partition("/")
            if not slash or not instrument or "/" in pitch:
                raise ValueError(f"{what}: each note is instrument/pitch, "
                                 f"as bell/13, not {note!r}")
            try:
                pitch = int(pitch)
            except ValueError:
                raise ValueError(f"{what}: a note's pitch is a whole "
                                 f"number, 0 to 24, not {pitch!r}") from None
            played.append(Note(pitch, instrument))
        beats.append(Beat(after, tuple(played)))
    return tuple(beats)


def make(tune: str | None = None) -> NoteSequencer:
    """The rule a session lays: :attr:`NoteSequencer.SAMPLE` where
    ``tune`` is None, and otherwise the tune :func:`parse_tune` reads off
    it, on stone either way."""
    if tune is None:
        return NoteSequencer(NoteSequencer.SAMPLE)
    return NoteSequencer(parse_tune(tune))


def sample(rule) -> bool:
    """Whether ``rule`` is the tune the game has run: the sample on
    stone."""
    return rule == NoteSequencer(NoteSequencer.SAMPLE)


def use(placed, rule) -> str:
    """How the placed sequencer is played, said right after its result:
    where the lever of ``rule`` -- the :class:`NoteSequencer` that
    ``placed`` is a turn of -- stands and at which end of the line, in the
    compass words of the sequencer as placed (``describe`` names none,
    since they are the frame's), where to stand to pull it, where the first
    and the last beat's note blocks in the line stand; then the rule's own
    words, :meth:`NoteSequencer.describe`'s sentences on one line, which
    say how it is played, what silences it and what retuning by hand
    does."""
    port = placed.world_ports()["start"]
    side = port.face
    line = [placed.world_cell(cells[0]) for cells in rule.notes]
    if len(line) == 1:
        where = f"the beat's note block in the line stands at {line[0]}"
    else:
        where = (f"the first beat's note block in the line stands at "
                 f"{line[0]} and the last beat's at {line[-1]}, the line "
                 f"running away from the lever")
    return (f"the lever stands at {port.cell}, at the {side} end of the "
            f"line: stand on {port.stand}, {side} of it, pull it and "
            f"listen, then push it back to re-arm it; {where}. "
            + " ".join(rule.describe().splitlines()))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        tune: str | None = None, write: bool = False,
        name: str = "note-sequencer", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a note sequencer, its lever in the column ``(x,
    z)``: ``lamp_switch.lay`` with :func:`make` of ``tune``, made once the
    world and the name are checked, the label ``"note sequencer"``, the
    rule's doorstep and, right after its result is described, :func:`use`'s
    line, every other argument handed on. The sample (:func:`sample`) is
    written at the writer's default proof, which is ``run`` where the game
    has run it; any other tune at ``proof="static"``, the first line saying
    so (:data:`STATIC`). What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a refusal --
    the writer's, the rule's or :func:`parse_tune`'s -- with nothing
    written."""
    made = []

    def rule() -> NoteSequencer:
        made.append(make(tune))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the sequencer stands; a tune
        # other than the sample says there that it is written at static.
        if not said:
            said.append(line)
            if made and not sample(made[-1]):
                line = f"{line}; {STATIC}"
        out(line)

    def proof() -> dict:
        # The rule is made inside lay, after the world and the name are
        # checked; whether it is the sample is decided here from the
        # arguments alone, by the same value the rule will be.
        try:
            given = make(tune)
        except (TypeError, ValueError, NBTError):
            return {}   # refused inside lay, in its own words
        return {} if sample(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL,
               doorstep=NoteSequencer.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then=lambda placed: use(placed, made[-1]), **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"), help="the lever's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the lever; the ground "
                             "there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the sequencer faces; south by "
                             "default, the line running east from the lever")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the line running the other "
                             "way from the lever")
    parser.add_argument("--tune", nargs="+", default=None,
                        metavar="AFTER:INSTRUMENT/PITCH[+...]",
                        help=f"the beats, by default the sample, "
                             f"{SAMPLE_TUNE!r}; any other tune is written "
                             f"at proof='static'")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    tune = None if args.tune is None else " ".join(args.tune)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, tune=tune, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
