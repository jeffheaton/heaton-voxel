"""Tests for the three examples that lay the later track's eighth group,
music, fireworks and bamboo: ``examples/note_sequencer.py``,
``firework_show.py`` and ``bamboo_farm.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its doorstep, its first line,
its line after the result, written out literally where it names world
cells and read from the rule's own ``describe()`` where it says how the
machine is worked -- and that each session, over
``tests/machine_scene.py``'s 5136 stone scene at the column (8, 8), reads
the shipped verdict table as the writer does, nothing patched:

* the sequencer's sample tune and the show's sample are ``proof: run,
  26.4``, dry run and written, read back at rest; any other tune or show
  is passed ``proof="static"`` by the example itself, its first line
  saying so, ``proof: static, 26.4.1`` in the result;
* the farm of three is ``proof: run, 26.4.1``, of four ``proof: tiled,
  26.4`` and of seven ``proof: run, 26.4.1``; a count above seven is
  refused in the rule's own words, exit 2, nothing written; and a second
  session over a farm the test has grown, under another name with ``--y``
  the floor the first stood on, saves and writes nothing new, the grown
  piece counted grown and left standing;
* the show refuses a site with anything over a dispenser, before its first
  line, exit 2, nothing written;
* a tune or a show that does not parse, and one the rule refuses, are exit
  2 in the parser's and the rule's words;
* a ``--name`` that is no plain name is refused, exit 2, nothing written.

The sequencer and the show hold neither dust nor a piston, so a verdict of
either covers every site; the farm holds both, and (8, 8) stands it on an
interior site, hash class 13, at every count.
"""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import bamboo_farm  # noqa: E402
import firework_show  # noqa: E402
import lamp_switch  # noqa: E402
import note_sequencer  # noqa: E402

from heaton_voxel.craft.build.machines.bamboo import BambooFarm  # noqa: E402
from heaton_voxel.craft.build.machines.fireworks import (  # noqa: E402
    FireworkShow, Volley)
from heaton_voxel.craft.build.machines.music import (  # noqa: E402
    Beat, Note, NoteSequencer)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.stock import ROCKET  # noqa: E402
from heaton_voxel.craft.contents import Fireworks, Stack, Star  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"

#: The column ``--at`` names.
AT = (8, 8)

#: What the shipped table says of a layout the game ran, and of a count of
#: a tiling it did not, first in the proof line; and of a layout written at
#: ``proof="static"``.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"
STATIC = "static, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"


def _size(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


class _SessionCase:
    """What the three examples' tests share: running the example's
    ``main``, and the assertions a session's world is held to. A mixin,
    no test case itself."""

    #: The example module under test.
    example = None

    def main(self, *argv) -> tuple:
        """The example's ``main(argv)``: its exit status, and what it
        printed to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            try:
                code = self.example.main(list(argv))
            except SystemExit as exc:   # argparse's own refusal
                code = exc.code
        return code, said.getvalue(), err.getvalue()

    def assertLeftAsFound(self, directory, before):
        """Every region file and entity file the bytes it held, and no
        worksite left in the world."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    def assertSaved(self, directory, said, name):
        """The session's last line says it saved and accepted under
        ``name``, and the worksite's manifest is accepted."""
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

    def assertStandsAtRest(self, directory, placed):
        """Read back from disk in a fresh load, the machine stands as its
        rule says at rest: ``verify`` finds nothing, and every cell is the
        rule's."""
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def assertNameRefused(self, label):
        """``--name a/b``: exit 2 before anything is opened, the refusal
        offering ``label`` hyphenated as a plain name, the world as it
        was."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--name", "a/b", "--write")
        self.assertEqual((code, said), (2, ""))
        plain = label.replace(" ", "-")
        self.assertIn(f"so a plain name such as {plain}, not 'a/b'", err)
        self.assertLeftAsFound(directory, before)


#: A tune other than the sample: two beats, the second a chord of two.
TUNE = "2:harp/6 3:bass/10+bell/13"


class NoteSequencerExampleTests(_SessionCase, MachineSceneCase):
    """``examples/note_sequencer.py``: its lever in the column (8, 8)."""

    example = note_sequencer

    #: What a session of the sample says first at :data:`AT`: the snare's
    #: sand stands on casing two under the feet cell, so its box starts at
    #: y 62.
    FIRST = ("note sequencer at ((8, 62, 7), (27, 65, 9)), facing south, "
             "on minecraft:stone: hash class 1; it holds no dust and no "
             "piston, so a verdict of it covers every site")

    @staticmethod
    def placed(rule=None, frame=None):
        rule = NoteSequencer(NoteSequencer.SAMPLE) if rule is None else rule
        return rule.turned(frame or Frame((AT[0], FLOOR, AT[1]), "south"))

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule, its
        label, the rule's doorstep, every other argument handed on, and no
        ``proof=`` for the sample -- given or spelled out by ``--tune`` --
        and ``proof="static"`` for any other tune; the CLI's default is the
        sample, its ``--tune`` words joined, and its default ``--name`` is
        ``note-sequencer``."""
        self.assertIs(note_sequencer.lay, lamp_switch.lay)
        self.assertIs(note_sequencer.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(note_sequencer, "lay", recorded):
            found = note_sequencer.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                write=True, name="n2", dimension="minecraft:the_nether",
                out=print)
            note_sequencer.run("a world", 3, 4, tune=TUNE)
            note_sequencer.run("a world", 3, 4,
                               tune=note_sequencer.SAMPLE_TUNE)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--tune",
                              *TUNE.split(), "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, other_rule, _, _, other), \
            (_, spelled_rule, _, _, spelled), (_, _, _, _, defaults), \
            (_, cli_rule, _, _, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, NoteSequencer)
        self.assertEqual(rule(), NoteSequencer(NoteSequencer.SAMPLE))
        self.assertTrue(callable(keywords.pop("then")))
        self.assertTrue(callable(keywords.pop("out")))
        self.assertEqual(keywords, {
            "label": "note sequencer", "doorstep": (-2, -1, 0), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether"})
        self.assertEqual(other["proof"], "static")
        self.assertEqual(other_rule(), NoteSequencer((
            Beat(2, (Note(6, "harp"),)),
            Beat(3, (Note(10, "bass"), Note(13, "bell"))))))
        self.assertNotIn("proof", spelled)
        self.assertEqual(spelled_rule(), NoteSequencer(NoteSequencer.SAMPLE))
        self.assertNotIn("proof", defaults)
        self.assertEqual(defaults["name"], "note-sequencer")
        self.assertEqual(cli["proof"], "static")
        self.assertEqual(cli["name"], "n")
        self.assertEqual(cli_rule(), other_rule())

    def test_a_tune_line_is_its_beats(self):
        """``--tune`` reads beats separated by white space, each
        ``after:note[+note]``, each note ``instrument/pitch``; the sample
        spelled that way is :data:`SAMPLE_TUNE` and reads back as the
        sample; what does not parse is refused naming the beat."""
        self.assertEqual(note_sequencer.parse_tune(TUNE), (
            Beat(2, (Note(6, "harp"),)),
            Beat(3, (Note(10, "bass"), Note(13, "bell")))))
        self.assertEqual(note_sequencer.SAMPLE_TUNE, (
            "1:harp/6 2:bass/10 4:basedrum/1 3:bell/13+harp/18 6:snare/4 "
            "1:pling/20 8:bass/8 5:harp/6+bell/13+pling/18"))
        self.assertEqual(note_sequencer.parse_tune(note_sequencer.SAMPLE_TUNE),
                         NoteSequencer.SAMPLE)
        self.assertEqual(note_sequencer.tune_line(
            note_sequencer.parse_tune(TUNE)), TUNE)
        self.assertEqual(note_sequencer.make(),
                         NoteSequencer(NoteSequencer.SAMPLE))
        self.assertTrue(note_sequencer.sample(note_sequencer.make()))
        self.assertTrue(note_sequencer.sample(
            note_sequencer.make(note_sequencer.SAMPLE_TUNE)))
        self.assertFalse(note_sequencer.sample(note_sequencer.make(TUNE)))
        self.assertEqual(note_sequencer.parse_tune(
            "1:iron_xylophone/0 4:cow_bell/24"), (
            Beat(1, (Note(0, "iron_xylophone"),)),
            Beat(4, (Note(24, "cow_bell"),))))
        for text, words in (
                ("", "--tune names no beat"),
                ("3", "is after:instrument/pitch"),
                ("3:", "is after:instrument/pitch"),
                ("x:harp/6", "its after is a whole number"),
                ("3:harp", "each note is instrument/pitch"),
                ("3:/6", "each note is instrument/pitch"),
                ("3:harp/6/7", "each note is instrument/pitch"),
                ("3:harp/high", "a note's pitch is a whole number")):
            with self.subTest(text=text):
                with self.assertRaises(ValueError) as caught:
                    note_sequencer.parse_tune(text)
                self.assertIn(words, str(caught.exception))

    def test_its_use_line_names_the_levers_end_in_world_words(self):
        """At (8, 8) on the scene's floor, facing south: the lever, the
        stand west of it and the first and last beats' note blocks in the
        line by their world cells, the lever at the line's west end, pull,
        listen and push back; then the rule's own words whole, retuning by
        hand among them."""
        rule = NoteSequencer(NoteSequencer.SAMPLE)
        line = note_sequencer.use(self.placed(), rule)
        self.assertEqual(line, (
            "the lever stands at (8, 64, 8), at the west end of the line: "
            "stand on (7, 63, 8), west of it, pull it and listen, then push "
            "it back to re-arm it; the first beat's note block in the line "
            "stands at (10, 64, 8) and the last beat's at (27, 64, 8), the "
            "line running away from the lever. "
            + " ".join(rule.describe().splitlines())))
        self.assertIn("Retuning a note block by hand (using it) makes it "
                      "another tune than the one written", line)
        for word in ("west", "east", "north", "south"):
            self.assertNotIn(f"{word} end", rule.describe())
        one = NoteSequencer((Beat(3, (Note(1, "bit"),)),))
        self.assertIn("the beat's note block in the line stands at "
                      "(10, 64, 8). ",
                      note_sequencer.use(self.placed(one), one))

    def test_its_use_line_in_every_frame(self):
        """In each of the eight frames the end the line says is the one the
        lever stands at in the world: the far end of the line lies the
        other way from it."""
        rule = NoteSequencer(NoteSequencer.SAMPLE)
        away = {(1, 0): "west", (-1, 0): "east", (0, 1): "north",
                (0, -1): "south"}
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                placed = self.placed(rule, Frame((20, FLOOR, 30), facing,
                                                 mirrored=mirrored))
                lever = placed.world_cell(NoteSequencer.LEVER)
                far = placed.world_cell(rule.notes[-1][0])
                step = tuple((b > a) - (b < a)
                             for a, b in ((lever[0], far[0]),
                                          (lever[2], far[2])))
                side = away[step]
                with self.subTest(facing=facing, mirrored=mirrored):
                    line = note_sequencer.use(placed, rule)
                    self.assertTrue(line.startswith(
                        f"the lever stands at {lever}, at the {side} end of "
                        f"the line: stand on "
                        f"{placed.world_cell(NoteSequencer.STAND)}, {side} "
                        f"of it"), line)
                    self.assertIn(f"the last beat's at {far}", line)

    def test_the_sample_is_run_dry_and_written(self):
        """The sample, no ``--tune``: a dry run says its first line, with
        nothing of static in it, ``proof: run, 26.4.1`` and its ``use`` line,
        and leaves the world as it was; ``--write`` saves and accepts, and
        read back the sequencer stands at rest as its rule says."""
        rule = NoteSequencer(NoteSequencer.SAMPLE)
        placed = self.placed()
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(note_sequencer.use(placed, rule), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, "note-sequencer")
        self.assertStandsAtRest(directory, placed)

    def test_another_tune_is_written_at_static_and_says_so(self):
        """``--tune`` with another tune: a dry run at ``proof="static"``,
        the first line saying so, ``proof: static, 26.4.1`` in the result,
        and the world as it was; then written, saved and read back at
        rest."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--tune", *TUNE.split())
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            "note sequencer at ((8, 63, 8), (12, 65, 9)), facing south, on "
            "minecraft:stone: hash class 1; it holds no dust and no piston, "
            "so a verdict of it covers every site; "
            + note_sequencer.STATIC))
        self.assertIn(f"proof: {STATIC}: ", said)
        self.assertIn("at the west end of the line", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--tune", *TUNE.split(), "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(said.splitlines()[0].endswith(
            f"; {note_sequencer.STATIC}"))
        self.assertIn(f"proof: {STATIC}: ", said)
        self.assertSaved(directory, said, "note-sequencer")
        self.assertStandsAtRest(directory, self.placed(
            note_sequencer.make(TUNE)))

    def test_a_tune_the_rule_or_the_parser_refuses_is_exit_2(self):
        """A tune that does not parse, in the parser's words, and one that
        parses into what the rule refuses -- an instrument no block gives,
        a pitch past 24, four notes in a beat -- in the rule's: each exit
        2, nothing said on stdout, the world as it was."""
        directory, _ = self.scene()
        before = regions(directory)
        for tune, words in (
                ("3", "error: --tune's beat 0, '3' is "
                      "after:instrument/pitch"),
                ("2:kazoo/3", "error: NoteSequencer's beat 0, note 0: its "
                              "instrument is one a block under a note "
                              "block gives it"),
                ("2:harp/25", "error: NoteSequencer's beat 0, note 0: its "
                              "pitch is a note block's note, 0 to 24"),
                ("2:harp/1+harp/2+harp/3+harp/4",
                 "error: NoteSequencer's beat 0 plays 1 to 3 notes")):
            with self.subTest(tune=tune):
                code, said, err = self.main(directory, "--at",
                                            *map(str, AT), "--tune", tune,
                                            "--write")
                self.assertEqual((code, said), (2, ""))
                self.assertTrue(err.startswith(words), err)
                self.assertLeftAsFound(directory, before)

    def test_a_name_that_is_no_plain_name_is_refused(self):
        """``--name a/b``: exit 2 before anything is opened, the refusal
        offering ``note-sequencer`` as a plain name, the world as it
        was."""
        self.assertNameRefused("note sequencer")


class BambooFarmExampleTests(_SessionCase, MachineSceneCase):
    """``examples/bamboo_farm.py``: its first column's east hopper in the
    column (8, 8), from (6, 64, 7) to (9, 69, 6 + 2 count)."""

    example = bamboo_farm

    #: What a session of three units says first at :data:`AT`.
    FIRST = ("bamboo farm at ((6, 64, 7), (9, 69, 14)), facing south, on "
             "minecraft:stone: hash class 13")

    @staticmethod
    def placed(count: int = 3):
        return BambooFarm(count).turned(Frame((AT[0], FLOOR, AT[1]),
                                              "south"))

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, its doorstep for the count asked, every
        other argument handed on, and ``then`` making ``use``'s line of the
        placed circuit; the CLI's defaults make a farm of three on stone,
        and its default ``--name`` is ``bamboo-farm``."""
        self.assertIs(bamboo_farm.lay, lamp_switch.lay)
        self.assertIs(bamboo_farm.exit_status, lamp_switch.exit_status)
        for count in (1, 3, 7):
            self.assertEqual(bamboo_farm.doorstep(count),
                             (-3, -1, 2 * count))
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(bamboo_farm, "lay", recorded):
            found = bamboo_farm.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                count=2, casing=BRICKS, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              "--count", "2", "--casing", BRICKS,
                              "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, BambooFarm)
        made = rule()
        self.assertEqual(made, BambooFarm(2, casing=BRICKS))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": "bamboo farm", "doorstep": (-3, -1, 4), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), BambooFarm(3, casing=STONE))
        self.assertEqual(defaults["doorstep"], (-3, -1, 6))
        self.assertEqual(defaults["name"], "bamboo-farm")
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), BambooFarm(2, casing=BRICKS))
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "bamboo farm", "doorstep": (-3, -1, 4), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), bamboo_farm.use(placed, made))

    def test_its_use_line_says_the_lever_stands_on_the_roof(self):
        """At (8, 8) on the scene's floor, facing south: the line names
        the bases, their lamps, the lever and the chest by their world
        cells, says the lever stands on the farm's glass roof, five blocks
        up, its port ``cut`` ``walked=False`` and the walk to it named not
        judged, and the floor a second session names as ``--y``; then the
        rule's own words, less its lever line, which the line has said --
        its earthwork line among them."""
        rule = BambooFarm(3)
        placed = rule.turned(Frame((AT[0], FLOOR, AT[1]), "south"))
        line = bamboo_farm.use(placed, rule)
        self.assertEqual(line, (
            "the bases stand at (8, 66, 8)..(8, 66, 12), behind glass, and "
            "the glowstone lamps beside them at (9, 66, 8)..(9, 66, 12) "
            "light their cut cells and keep monsters off the mud: leave the "
            "lamps where they are; the lever stands at (9, 69, 14), on the "
            "farm's glass roof, five blocks up, with nothing to stand on "
            "beside it: climb onto the roof to reach it -- its port, cut, "
            "is walked=False, so the writer names the walk to it not "
            "judged; the pieces it cuts come out in the chest at "
            "(7, 64, 14), taken from it standing at (6, 64, 14); a second "
            "session over this farm names --y 63, since once it stands the "
            "ground here is its roof. " + bamboo_farm.described(rule)))
        port = placed.world_ports()["cut"]
        self.assertEqual((port.cell, port.stand, port.walked),
                         ((9, 69, 14), None, False))
        # The lever's cell is five over the hopper row, which stands on
        # the floor block.
        self.assertEqual(port.cell[1] - (FLOOR + 1), 5)
        said = bamboo_farm.described(rule)
        lines = rule.describe().splitlines()
        self.assertTrue(lines[0].startswith("A bamboo farm of 3 units: "
                                            "wait for every stalk"))
        self.assertTrue(said.startswith(lines[0]))
        self.assertIn("A later earthwork does not take the bamboo", said)
        self.assertNotIn("The lever stands on top of the farm", said)
        self.assertIn("pull the lever", said)
        self.assertIn("push it back", said)
        # Of the rule's lines, exactly the lever's is left out.
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith("The lever stands on top")])

    def test_its_use_line_in_another_frame(self):
        """Turned west and mirrored, at one unit and at seven, the line
        names each cell it speaks of by its world cell and says the one
        base and the one lamp in the singular."""
        for count in (1, 7):
            rule = BambooFarm(count)
            placed = rule.turned(Frame((20, FLOOR, 30), "west",
                                       mirrored=True))
            with self.subTest(count=count):
                line = bamboo_farm.use(placed, rule)
                for local in (rule.bases[0], rule.bases[-1], rule.chest,
                              rule.lever, (1, 2, 0),
                              (1, 2, 2 * count - 2)):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.assertIn("on the farm's glass roof, five blocks up",
                              line)
                self.assertIn("its port, cut, is walked=False, so the "
                              "writer names the walk to it not judged",
                              line)
                self.assertIn(f"names --y {FLOOR}", line)
                self.assertTrue(line.endswith(
                    " " + bamboo_farm.described(rule)))
                self.assertEqual(line.startswith("the base stands at "),
                                 count == 1)

    def test_eight_units_are_refused_in_the_rules_words(self):
        """``--count 8``: exit 2, the rule's own refusal on stderr, nothing
        said on stdout -- the rule is made before the first line -- and
        the world as it was, with or without ``--write``."""
        directory, _ = self.scene()
        before = regions(directory)
        try:
            BambooFarm(8)
        except Exception as exc:   # the rule's own words
            words = str(exc)
        else:
            self.fail("BambooFarm(8) was not refused")
        self.assertIn("lays 7 units at most, not 8", words)
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                code, said, err = self.main(directory, "--at",
                                            *map(str, AT), "--count", "8",
                                            *write)
                self.assertEqual((code, said), (2, ""))
                self.assertEqual(err, f"error: {words}\n")
                self.assertLeftAsFound(directory, before)

    def test_a_name_that_is_no_plain_name_is_refused(self):
        """``--name a/b``: exit 2 before anything is opened, the refusal
        offering ``bamboo-farm`` as a plain name, the world as it was."""
        self.assertNameRefused("bamboo farm")

    def test_a_casing_the_game_did_not_run_is_refused(self):
        """``--casing minecraft:stone_bricks``: exit 2, the writer's
        refusal that the game has not run the farm as it would stand here,
        nothing written -- with or without ``--write`` -- since only stone
        has been run and this example passes no ``proof="static"``; its
        ``--help`` says so."""
        directory, _ = self.scene()
        before = regions(directory)
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                code, said, err = self.main(directory, "--at",
                                            *map(str, AT), "--casing",
                                            BRICKS, *write)
                self.assertEqual(code, 2)
                self.assertIn("has not been run in the game", err)
                self.assertLeftAsFound(directory, before)
        out = io.StringIO()
        with mock.patch("sys.stdout", out), self.assertRaises(SystemExit):
            bamboo_farm.main(["--help"])
        self.assertIn("only minecraft:stone has been run",
                      " ".join(out.getvalue().split()))

    def test_its_site_here_is_interior_at_every_count(self):
        """(8, 8) stands the farm on an interior site, hash class 13, at
        every count it lays: the column every session here writes at."""
        for count in range(1, BambooFarm.MOST + 1):
            placed = self.placed(count)
            with self.subTest(count=count):
                self.assertEqual(site_class(placed.corner(), _size(placed)),
                                 13)

    def test_a_dry_run_of_three_is_run_and_leaves_the_world(self):
        """The default farm, three units: its first line, ``proof: run,
        26.4``, its ``use`` line, the dry run's last line, and the world's
        files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        placed = self.placed()
        self.assertIn(bamboo_farm.use(placed, BambooFarm(3)), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_four_units_are_tiled_and_seven_are_run(self):
        """``--count 4``, a count of the tiling the game did not run, is
        written at ``tiled, 26.4.1``; ``--count 7``, the far end the game
        ran, at ``run, 26.4.1``: each saved, accepted and read back at
        rest."""
        for count, proof in ((4, TILED), (7, RUN)):
            with self.subTest(count=count):
                directory, _ = self.scene()
                code, said, err = self.main(directory, "--at",
                                            *map(str, AT), "--count",
                                            str(count), "--write")
                self.assertEqual((code, err), (0, ""))
                self.assertIn(f"proof: {proof}: ", said)
                if proof == TILED:
                    self.assertIn("this count, 4, did not run", said)
                self.assertSaved(directory, said, "bamboo-farm")
                self.assertStandsAtRest(directory, self.placed(count))

    def test_a_write_and_a_second_over_the_grown_farm_writes_none(self):
        """``--write`` of three units: ``run, 26.4.1``, saved and accepted,
        read back at rest. Then, a piece of bamboo grown in the first cut
        cell, a session over itself under another name with ``--y`` the
        floor the first stood on: saved and accepted, nothing written --
        no block, no block entity, no entity -- the grown piece counted
        grown and left standing, every other cell already standing."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, "bamboo-farm")
        rule = BambooFarm(3)
        placed = self.placed()
        self.assertStandsAtRest(directory, placed)
        save = MinecraftSave.load(directory)
        cut = placed.world_cell(rule.cuts[0])
        save.set_block(*cut, "minecraft:bamboo")
        save.save()
        grown = str(MinecraftSave.load(directory).get_block(*cut))
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--y", str(FLOOR), "--name",
                                    "bamboo-farm-again", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(f": 0 written, {len(placed.world_cells())} already "
                      f"standing, 0 cleared", said)
        self.assertIn("grown, left as they stand: 1 cell holding what its "
                      "rule lets grow there", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertSaved(directory, said, "bamboo-farm-again")
        found = []
        result = bamboo_farm.run(directory, *AT, y=FLOOR, name="third",
                                 out=found.append)["result"]
        self.assertEqual((result.written, result.grown, result.removed,
                          result.block_entities, result.entities),
                         (0, 1, {}, 0, 0))
        back = MinecraftSave.load(directory)
        self.assertEqual(str(back.get_block(*cut)), grown)
        self.assertEqual(placed.verify(back), [])
        self.assertEqual(placed.verify(back, at_rest=True), [
            f"grown: {cut} holds {grown}, which its rule lets grow there"])

    def test_a_rerun_without_y_stands_on_its_own_roof_and_is_refused(self):
        """Over a farm laid before and with no ``--y``, the ground at the
        column is the farm's top, so the session plans a second farm on
        it, which the writer refuses: exit 2, nothing written -- why the
        ``use`` line names ``--y``."""
        directory, _ = self.scene()
        code, _, err = self.main(directory, "--at", *map(str, AT),
                                 "--write")
        self.assertEqual((code, err), (0, ""))
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--name", "bamboo-farm-again")
        self.assertEqual(code, 2)
        self.assertNotEqual(said.splitlines()[0], self.FIRST)
        self.assertTrue(err.startswith("error: "), err)
        after = regions(directory)
        for name in after:
            self.assertTrue(after[name] == before[name], name)


#: A show other than the sample: two volleys, the second one redstone tick
#: behind the first and of two dispensers.
OTHER = "3:1/burst/red 1:2/star/blue+3/creeper/lime"


class FireworkShowExampleTests(_SessionCase, MachineSceneCase):
    """``examples/firework_show.py``: its lever in the column (8, 8).

    What its ``use`` line says of the lever is the check of S6's: the end
    of the line the lever stands at is said in the compass words of the
    show as placed, since ``FireworkShow.describe`` names no compass word,
    true only unturned; and the line carries the rule's own sculk sentence
    whole."""

    example = firework_show

    #: What a session of the sample says first at :data:`AT`.
    FIRST = ("firework show at ((8, 63, 7), (20, 67, 9)), facing south, on "
             "minecraft:stone: hash class 0; it holds no dust and no "
             "piston, so a verdict of it covers every site")

    @staticmethod
    def placed(rule=None):
        rule = FireworkShow(FireworkShow.SAMPLE) if rule is None else rule
        return rule.turned(Frame((AT[0], FLOOR, AT[1]), "south"))

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule, its
        label, the rule's doorstep, every other argument handed on, and no
        ``proof=`` for the sample, ``proof="static"`` for any other show;
        the CLI's default is the sample, its ``--show`` words joined, and
        its default ``--name`` is ``firework-show``."""
        self.assertIs(firework_show.lay, lamp_switch.lay)
        self.assertIs(firework_show.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(firework_show, "lay", recorded):
            found = firework_show.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                write=True, name="n2", dimension="minecraft:the_nether",
                out=print)
            firework_show.run("a world", 3, 4, show=OTHER)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--show",
                              *OTHER.split(), "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, _, _, _, other), \
            (_, _, _, _, defaults), (_, _, _, _, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, FireworkShow)
        self.assertTrue(callable(keywords.pop("then")))
        self.assertTrue(callable(keywords.pop("out")))
        self.assertEqual(keywords, {
            "label": "firework show", "doorstep": (-2, -1, 0), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether"})
        self.assertEqual(other["proof"], "static")
        self.assertNotIn("proof", defaults)
        self.assertEqual(defaults["name"], "firework-show")
        self.assertEqual(cli["proof"], "static")
        self.assertEqual(cli["name"], "n")

    def test_a_show_line_is_its_volleys(self):
        """``--show`` reads volleys separated by white space, each
        ``after:load[+load]``, each load sixteen rockets of
        ``stock.ROCKET`` -- never a literal id in the example -- of one
        flight carrying one star of one dye; the sample is what is made
        with none, and the only show that is."""
        def load(flight, shape, color):
            return Stack(ROCKET, 16, fireworks=Fireworks(
                flight=flight, stars=(Star(shape, (color,)),)))

        self.assertEqual(firework_show.parse_show(OTHER), (
            Volley(3, (load(1, "burst", "red"),)),
            Volley(1, (load(2, "star", "blue"), load(3, "creeper", "lime")))))
        self.assertEqual(firework_show.make(),
                         FireworkShow(FireworkShow.SAMPLE))
        self.assertTrue(firework_show.sample(firework_show.make()))
        self.assertFalse(firework_show.sample(firework_show.make(OTHER)))
        with open(firework_show.__file__, encoding="utf-8") as handle:
            self.assertNotIn(ROCKET, handle.read())
        for text, words in (
                ("", "--show names no volley"),
                ("3", "is after:flight/shape/color"),
                ("x:1/burst/red", "its after is a whole number"),
                ("3:1/burst", "each load is flight/shape/color"),
                ("3:one/burst/red", "a load's flight is 1, 2 or 3")):
            with self.subTest(text=text):
                with self.assertRaises(ValueError) as caught:
                    firework_show.parse_show(text)
                self.assertIn(words, str(caught.exception))

    def test_its_use_line_names_the_levers_end_in_world_words(self):
        """At (8, 8) on the scene's floor, facing south: the lever, the
        stand west of it and the first and last volleys' dispensers in the
        line by their world cells, the lever at the line's west end, the
        sky read open; then the rule's own words less its sky line, its
        sculk sentence among them whole. ``describe`` itself names no end
        of the line in compass words."""
        rule = FireworkShow(FireworkShow.SAMPLE)
        placed = rule.turned(Frame((AT[0], FLOOR, AT[1]), "south"))
        line = firework_show.use(placed, rule)
        self.assertEqual(line, (
            "the lever stands at (8, 64, 8), at the west end of the line: "
            "stand on (7, 63, 8), west of it, to pull it; the first "
            "volley's dispenser in the line stands at (10, 64, 8) and the "
            "last volley's at (20, 64, 8), the line running away from the "
            "lever; the sky over every dispenser was read open to the "
            "world's top when this session began -- keep it so: a rocket "
            "bursts on the first block it meets, so a roof, a tree or a "
            "ledge built over the show later takes its bursts against it. "
            + firework_show.described(rule)))
        lines = rule.describe().splitlines()
        for word in ("west", "east", "north", "south"):
            self.assertNotIn(f"{word} end", rule.describe())
        sculk = [one for one in lines if one.startswith("A sculk sensor")]
        self.assertEqual(len(sculk), 1)
        self.assertIn(" " + sculk[0] + " ", line)
        self.assertNotIn("The sky must be open over every dispenser", line)
        self.assertIn("10 to 16 blocks over its dispenser", line)
        self.assertIn("within 5 blocks", line)
        self.assertIn("holds 16 pulls", line)
        self.assertIn("1 or 2 redstone ticks behind", line)
        self.assertEqual(len([one for one in lines if one not in line]), 1)

    def test_its_use_line_in_every_frame(self):
        """In each of the eight frames the end the line says is the one the
        lever stands at in the world: the far end of the line lies the
        other way from it."""
        rule = FireworkShow(FireworkShow.SAMPLE)
        away = {(1, 0): "west", (-1, 0): "east", (0, 1): "north",
                (0, -1): "south"}
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                placed = rule.turned(Frame((20, FLOOR, 30), facing,
                                           mirrored=mirrored))
                lever = placed.world_cell(FireworkShow.LEVER)
                far = placed.world_cell(rule.dispensers[-1][0])
                step = tuple((b > a) - (b < a)
                             for a, b in ((lever[0], far[0]),
                                          (lever[2], far[2])))
                side = away[step]
                with self.subTest(facing=facing, mirrored=mirrored):
                    line = firework_show.use(placed, rule)
                    self.assertTrue(line.startswith(
                        f"the lever stands at {lever}, at the {side} end of "
                        f"the line: stand on "
                        f"{placed.world_cell(FireworkShow.STAND)}, {side} "
                        f"of it"), line)
                    self.assertIn(f"last volley's at {far}", line)

    def test_the_sample_is_run_dry_and_written(self):
        """The sample, no ``--show``: a dry run says its first line, with
        nothing of static in it, ``proof: run, 26.4.1`` and its ``use`` line,
        and leaves the world as it was; ``--write`` saves and accepts, its
        ten dispensers written with their rockets, and read back the show
        stands at rest as its rule says."""
        rule = FireworkShow(FireworkShow.SAMPLE)
        placed = self.placed()
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(firework_show.use(placed, rule), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("block entities written: 10; ", said)
        self.assertSaved(directory, said, "firework-show")
        self.assertStandsAtRest(directory, placed)

    def test_another_show_is_written_at_static_and_says_so(self):
        """``--show`` with another show: a dry run in the 26.4 scene at
        ``proof="static"``, the first line saying so, ``proof: static,
        26.4`` in the result, the gap before its second volley said in
        the rule's words, and the world as it was; then written, saved and
        read back at rest."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--show", *OTHER.split())
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertTrue(lines[0].endswith(f"; {firework_show.STATIC}"),
                        lines[0])
        self.assertIn(f"proof: {STATIC}: ", said)
        self.assertIn("This show has such a gap before volley 1.", said)
        self.assertIn("at the west end of the line", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--show", *OTHER.split(), "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(said.splitlines()[0].endswith(
            f"; {firework_show.STATIC}"))
        self.assertIn(f"proof: {STATIC}: ", said)
        self.assertSaved(directory, said, "firework-show")
        self.assertStandsAtRest(directory, self.placed(
            firework_show.make(OTHER)))

    def test_a_site_under_a_roof_is_refused(self):
        """A block anywhere over any dispenser, from the fourth cell up to
        the world's top: exit 2, the block and its cell named, nothing said
        on stdout -- the sky is read before the first line -- and the world
        as it was, with or without ``--write``. Held at the first in-line
        dispenser forty up, at its fourth cell -- the lowest the example
        reads, the three under it the show's own volume -- over a
        dispenser out of the line in the last volley, and at the world's
        top, so a check that read fewer columns or fewer cells fails."""
        fourth = FLOOR + 1 + FireworkShow.CLEAR + 1
        cases = (
            ((10, 64, 8), FLOOR + 40, STONE),
            ((10, 64, 8), fourth, STONE),
            ((20, 64, 7), FLOOR + 40, STONE),
            ((15, 64, 9), 319, "minecraft:glass"),
        )
        for (x, y, z), above, block in cases:
            directory, save = self.scene()
            save.set_block(x, above, z, block)
            save.save()
            before = regions(directory)
            for write in ((), ("--write",)):
                with self.subTest(dispenser=(x, y, z), above=above,
                                  write=write):
                    code, said, err = self.main(directory, "--at",
                                                *map(str, AT), *write)
                    self.assertEqual((code, said), (2, ""))
                    self.assertIn("needs open sky over every dispenser", err)
                    self.assertIn(f"{block} stands over the dispenser at "
                                  f"{(x, y, z)}, at {(x, above, z)}", err)
                    self.assertLeftAsFound(directory, before)

    def test_a_show_that_does_not_parse_is_refused(self):
        """``--show 3``: exit 2 in the parser's words, the world as it
        was."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, AT),
                                    "--show", "3")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("error: --show's volley 0, '3' is "
                      "after:flight/shape/color", err)
        self.assertLeftAsFound(directory, before)

    def test_a_name_that_is_no_plain_name_is_refused(self):
        """``--name a/b``: exit 2 before anything is opened, the refusal
        offering ``firework-show`` as a plain name, the world as it
        was."""
        self.assertNameRefused("firework show")

if __name__ == "__main__":
    unittest.main()
