"""NoteSequencer: the catalog's "note block music", a floor lever and one
line of repeaters in which every note block is a block of the line
(``craft/build/machines/music.py``), on the spine it shares with the
firework show (``craft/build/machines/sequence.py``).

* ``SpineTests`` hold the spine: the delays a beat's repeaters take, the
  tick arithmetic ``T_k = 2 x sum(after)``, where the lever, the
  repeaters, the casing course and the stations stand, the twin's turned
  repeater, and what it refuses.
* ``InstrumentTests`` hold :data:`INSTRUMENTS` to ``instrument_of`` alone:
  each entry gives its name, none works above a note block, none takes a
  random tick, and it names every such instrument the game has.
* ``RuleTests`` hold the rule as a value: the sample's cells (a line 20
  long and 3 wide, eleven repeaters, the eight ticks), each station a note
  block over its instrument's block with the snare's sand on casing, its
  port, net and volume, its twin differing in the one repeater, the
  scenario step for step, and what it refuses as it is made.
* ``SignalTests`` hold the sample to the static signal model: at rest in
  every frame with no fault and nothing unjudged, every note reached, the
  twin leaving every note from beat 4 on unreached, and a note block
  stored with the wrong instrument a fault at rest.
* ``WriterTests`` hold ``Builder.machine`` over a tune of its own, not the
  sample: written at ``proof="static"`` and held at rest by ``verify``,
  refused by name at the default proof, its twin refused as unreached, and
  a note block retuned by hand named by ``verify``.
* ``ImportTests``: both modules import alone.

Nothing here reads a shipped verdict, so a run of the game that vendors
the ``notes`` family moves nothing here.
"""

from __future__ import annotations

import copy
import os
import pickle
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    instrument_of,
    mechanics,
    works_above_note_block,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    music,
    proven,
    sequence,
)
from heaton_voxel.craft.build.machines.circuit import Net, Port  # noqa: E402
from heaton_voxel.craft.build.machines.music import (  # noqa: E402
    INSTRUMENTS,
    Beat,
    Note,
    NoteSequencer,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.sequence import (  # noqa: E402
    delays,
    kept_casing,
    spine,
    ticks,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
SAND = "minecraft:sand"

#: The sample's ticks, as the design works them out: 2 x the summed
#: afters 1, 2, 4, 3, 6, 1, 8, 5.
SAMPLE_TICKS = (2, 6, 14, 20, 32, 34, 50, 60)

#: The sample's line, written out by hand: each beat's repeaters as
#: ``(across, delay)`` and its stations' across.
SAMPLE_REPEATERS = (((1, 1),), ((3, 2),), ((5, 4),), ((7, 3),),
                    ((9, 4), (10, 2)), ((12, 1),), ((14, 4), (15, 4)),
                    ((17, 4), (18, 1)))
SAMPLE_STATIONS = (2, 4, 6, 8, 11, 13, 16, 19)

#: A tune of this file's own, not the sample: soul sand (no full cube),
#: sand (which falls), waxed copper, a full chord, and every after form.
TUNE = (
    Beat(2, (Note(0, "cow_bell"), Note(24, "trumpet_oxidized"))),
    Beat(5, (Note(12, "snare"),)),
    Beat(1, (Note(3, "chime"), Note(7, "flute"), Note(9, "xylophone"))),
    Beat(4, (Note(16, "didgeridoo"),)),
)


def frames(origin=(8, FLOOR, 8)) -> list:
    """The eight frames, each with its origin the floor block
    ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def note_text(pitch: int, instrument: str) -> str:
    return (f"minecraft:note_block[instrument={instrument},note={pitch},"
            f"powered=false]")


def repeater_text(delay: int, facing: str = "west") -> str:
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked=false,powered=false]")


def sample_cells() -> dict:
    """The sample's cells, written out by hand from the design's 4.1."""
    cells = {(0, -1, 0): STONE,
             (0, 0, 0): "minecraft:lever[face=floor,facing=north,"
                        "powered=false]"}
    for chain in SAMPLE_REPEATERS:
        for x, delay in chain:
            cells[(x, -1, 0)] = STONE
            cells[(x, 0, 0)] = repeater_text(delay)
    for x, beat in zip(SAMPLE_STATIONS, NoteSequencer.SAMPLE):
        for out, note in zip((0, 1, -1), beat.notes):
            cells[(x, 0, out)] = note_text(note.pitch, note.instrument)
            cells[(x, -1, out)] = INSTRUMENTS[note.instrument]
            if note.instrument == "snare":
                cells[(x, -2, out)] = STONE
    return cells


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


SAMPLE = NoteSequencer(NoteSequencer.SAMPLE)
OWN = NoteSequencer(TUNE)


class SpineTests(unittest.TestCase):
    """The spine: delays, ticks, and where it lays everything."""

    def test_a_beat_takes_ceil_after_over_four_repeaters(self):
        for after, want in ((1, (1,)), (3, (3,)), (4, (4,)), (5, (4, 1)),
                            (6, (4, 2)), (8, (4, 4)), (9, (4, 4, 1)),
                            (13, (4, 4, 4, 1))):
            with self.subTest(after=after):
                self.assertEqual(delays(after), want)
                self.assertEqual(len(want), -(-after // 4))
                self.assertEqual(sum(want), after)

    def test_station_k_changes_twice_the_summed_afters(self):
        afters = [beat.after for beat in NoteSequencer.SAMPLE]
        self.assertEqual(afters, [1, 2, 4, 3, 6, 1, 8, 5])
        self.assertEqual(ticks(afters), SAMPLE_TICKS)
        self.assertEqual(ticks((1, 2, 4)), (2, 6, 14))
        self.assertEqual(SAMPLE.ticks, SAMPLE_TICKS)

    def test_it_lays_the_lever_the_repeaters_and_the_course(self):
        laid = spine((1, 6), (1, 3), BlockState(STONE))
        self.assertEqual(texts({cell: state for part in laid.parts
                                for cell, state in part.cells.items()}), {
            (0, -1, 0): STONE,
            (0, 0, 0): "minecraft:lever[face=floor,facing=north,"
                       "powered=false]",
            (1, -1, 0): STONE, (1, 0, 0): repeater_text(1),
            (3, -1, 0): STONE, (3, 0, 0): repeater_text(4),
            (4, -1, 0): STONE, (4, 0, 0): repeater_text(2)})
        self.assertEqual(laid.stations, (((2, 0, 0),),
                                         ((5, 0, 0), (5, 0, 1),
                                          (5, 0, -1))))
        self.assertEqual(laid.repeaters, (((1, 0, 0),),
                                          ((3, 0, 0), (4, 0, 0))))
        self.assertEqual((laid.ticks, laid.end), ((2, 14), 5))

    def test_every_casing_cell_plays_the_course(self):
        laid = spine((2, 5), (1, 1), BlockState(STONE))
        roles = {cell: part.role for part in laid.parts
                 for cell in part.cells if part.role is not None}
        self.assertEqual(roles, {(0, -1, 0): "course", (1, -1, 0): "course",
                                 (3, -1, 0): "course",
                                 (4, -1, 0): "course"})

    def test_turned_turns_only_the_repeater_right_before_the_beat(self):
        plain = spine((1, 2, 6), (1, 1, 1), BlockState(STONE))
        twin = spine((1, 2, 6), (1, 1, 1), BlockState(STONE), turned=2)
        a = {cell: state for part in plain.parts
             for cell, state in part.cells.items()}
        b = {cell: state for part in twin.parts
             for cell, state in part.cells.items()}
        self.assertEqual(set(a), set(b))
        changed = {cell for cell in a if a[cell] != b[cell]}
        self.assertEqual(changed, {(6, 0, 0)})
        self.assertEqual(str(b[(6, 0, 0)]), repeater_text(2, "east"))

    def test_what_a_spine_refuses(self):
        casing = BlockState(STONE)
        for afters, widths, error in (((), (), NBTError),
                                      ((1, 2), (1,), NBTError),
                                      ((0,), (1,), NBTError),
                                      ((1.0,), (1,), TypeError),
                                      ((True,), (1,), TypeError),
                                      ((1,), (0,), NBTError),
                                      ((1,), (4,), NBTError),
                                      ((1,), ("2",), TypeError)):
            with self.subTest(afters=afters, widths=widths):
                with self.assertRaises(error):
                    spine(afters, widths, casing)
        for turned in (2, -1, True, "1"):
            with self.subTest(turned=turned):
                with self.assertRaises(NBTError):
                    spine((1, 1), (1, 1), casing, turned=turned)
        with self.assertRaises(NBTError) as caught:
            delays(0)
        self.assertEqual(str(caught.exception),
                         "a beat's after is 1 redstone tick or more -- each "
                         "beat stands behind a repeater of its own -- not 0")

    def test_kept_casing_holds_the_line_and_the_course(self):
        self.assertEqual(kept_casing(STONE, "X"), BlockState(STONE))
        with self.assertRaises(NBTError) as caught:
            kept_casing(SAND, "X")
        self.assertTrue(str(caught.exception).startswith(
            "X refuses casing=minecraft:sand: "), str(caught.exception))
        # An azalea plays the role ``line`` and not ``course``: the one
        # refusal here that only the course half makes.
        with self.assertRaises(NBTError) as caught:
            kept_casing("minecraft:azalea", "X")
        self.assertTrue(str(caught.exception).startswith(
            "X refuses casing=minecraft:azalea: "), str(caught.exception))


class InstrumentTests(unittest.TestCase):
    """:data:`INSTRUMENTS`, held to ``instrument_of`` alone."""

    def test_each_entry_gives_its_own_name(self):
        for name, block in INSTRUMENTS.items():
            with self.subTest(name=name):
                self.assertEqual(instrument_of(block), name)

    def test_no_entry_works_above_a_note_block(self):
        for name, block in INSTRUMENTS.items():
            with self.subTest(name=name):
                self.assertFalse(works_above_note_block(block))

    def test_no_entry_takes_a_random_tick(self):
        for name, block in INSTRUMENTS.items():
            with self.subTest(name=name):
                self.assertFalse(mechanics(block, {}).random_ticks)

    def test_it_names_every_instrument_the_game_has_under_a_note(self):
        game = {instrument_of(name) for name in BLOCK_IDS
                if not works_above_note_block(name)}
        self.assertEqual(set(INSTRUMENTS), game)
        self.assertEqual(len(INSTRUMENTS), 20)

    def test_it_is_read_only(self):
        with self.assertRaises(TypeError):
            INSTRUMENTS["harp"] = STONE


class RuleTests(unittest.TestCase):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def test_the_sample_lays_the_cells_of_the_design(self):
        made = SAMPLE.circuit()
        self.assertEqual(made.name, "note sequencer")
        self.assertEqual(texts(made.blocks), sample_cells())

    def test_the_sample_is_a_line_20_long_3_wide_with_eleven_repeaters(self):
        made = SAMPLE.circuit()
        xs = {cell[0] for cell in made.blocks}
        zs = {cell[2] for cell in made.blocks}
        self.assertEqual((min(xs), max(xs)), (0, 19))
        self.assertEqual((min(zs), max(zs)), (-1, 1))
        repeaters = [cell for cell, state in made.blocks.items()
                     if state.name == "minecraft:repeater"]
        self.assertEqual(len(repeaters), 11)
        chords = [len(beat.notes) for beat in NoteSequencer.SAMPLE]
        self.assertEqual(chords, [1, 1, 1, 2, 1, 1, 1, 3])
        self.assertEqual(
            {note.instrument for beat in NoteSequencer.SAMPLE
             for note in beat.notes},
            {"harp", "bass", "basedrum", "bell", "snare", "pling"})

    def test_each_note_stands_over_its_instruments_block(self):
        made = OWN.circuit()
        for beat, cells in zip(TUNE, OWN.notes):
            for note, (x, _, z) in zip(beat.notes, cells):
                with self.subTest(note=note):
                    self.assertEqual(str(made.blocks[(x, 0, z)]),
                                     note_text(note.pitch, note.instrument))
                    self.assertEqual(made.blocks[(x, -1, z)].name,
                                     INSTRUMENTS[note.instrument])
                    self.assertEqual(made.volume[(x, 1, z)], "clear")
        # Sand falls, so the snare's lies on casing; nothing else does.
        under = sorted(cell for cell in made.blocks if cell[1] == -2)
        snare = OWN.notes[1][0]
        self.assertEqual(under, [(snare[0], -2, 0)])
        self.assertEqual(made.roles[(snare[0], -2, 0)], "course")

    def test_its_port_net_and_volume(self):
        for made in (SAMPLE.circuit(), SAMPLE.twin()):
            with self.subTest(circuit=made.name):
                self.assertEqual(dict(made.ports), {"start": Port(
                    "start", (0, 0, 0), "west", "hand",
                    stand=(-1, -1, 0))})
                notes = tuple(cell for cells in SAMPLE.notes
                              for cell in cells)
                self.assertEqual(len(notes), 11)
                self.assertEqual(tuple(made.nets), (
                    Net("start", ((0, 0, 0),), tuple(sorted(notes))),))
                self.assertEqual(dict(made.volume), {
                    (x, 1, z): "clear" for x, _, z in notes})
                self.assertEqual(tuple(made.strokes), ())
                self.assertEqual(dict(made.block_entities), {})

    def test_every_casing_cell_plays_the_course(self):
        made = SAMPLE.circuit()
        casing = {cell for cell in made.roles}
        self.assertEqual(set(made.roles.values()), {"course"})
        self.assertIn((0, -1, 0), casing)
        self.assertEqual(len(casing), 1 + 11 + 1)

    def test_its_twin_differs_in_the_one_repeater_before_beat_4(self):
        made, twin = SAMPLE.circuit(), SAMPLE.twin()
        self.assertEqual(SAMPLE.twin_beat, 4)
        self.assertEqual(set(made.blocks), set(twin.blocks))
        changed = {cell for cell in made.blocks
                   if made.blocks[cell] != twin.blocks[cell]}
        self.assertEqual(changed, {(10, 0, 0)})
        self.assertEqual(str(twin.blocks[(10, 0, 0)]),
                         repeater_text(2, "east"))
        self.assertEqual(twin.name, "note sequencer, the repeater before "
                                    "beat 4 turned round")
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())

    def test_a_shorter_tune_turns_its_last_beats_repeater(self):
        self.assertEqual(OWN.twin_beat, 3)
        one = NoteSequencer((Beat(3, (Note(5, "harp"),)),))
        self.assertEqual(one.twin_beat, 0)
        self.assertEqual(str(one.twin().blocks[(1, 0, 0)]),
                         repeater_text(3, "east"))

    def test_the_scenario_is_play_step_for_step(self):
        """Written out again by hand, from the design's 4.1."""
        on, off = {"powered": "true"}, {"powered": "false"}
        steps = [Snapshot("rest"), Wake(), Unchanged("rest"), Use((0, 0, 0))]
        for k, (x, beat) in enumerate(zip(SAMPLE_STATIONS,
                                          NoteSequencer.SAMPLE)):
            steps += [Expect((x, 0, 0), off),
                      Expect((x, 0, 0), on, within=SAMPLE_TICKS[k],
                             name=f"beat_{k}")]
            steps += [Expect((x, 0, out), on)
                      for out in (1, -1)[:len(beat.notes) - 1]]
        steps += [Wait(10), Use((0, 0, 0))]
        for k, (x, beat) in enumerate(zip(SAMPLE_STATIONS,
                                          NoteSequencer.SAMPLE)):
            steps.append(Expect((x, 0, 0), off, within=SAMPLE_TICKS[k],
                                name=f"off_{k}"))
            steps += [Expect((x, 0, out), off)
                      for out in (1, -1)[:len(beat.notes) - 1]]
        steps.append(Unchanged("rest", name="restored"))
        scenario, = SAMPLE.scenarios()
        self.assertEqual(scenario.digest(),
                         Scenario("play", tuple(steps)).digest())

    def test_its_measures_are_each_beat_and_its_fall(self):
        found = SAMPLE.measures()
        self.assertEqual(list(found), ["play"])
        self.assertEqual(found["play"], {
            **{f"beat_{k}": t for k, t in enumerate(SAMPLE_TICKS)},
            **{f"off_{k}": t for k, t in enumerate(SAMPLE_TICKS)}})

    def test_its_cases(self):
        scenarios = SAMPLE.scenarios()
        self.assertEqual(SAMPLE.cases(), (
            ("note_sequencer", SAMPLE.circuit(), scenarios, "pass"),
            ("note_sequencer_twin", SAMPLE.twin(), scenarios, "fail")))

    def test_pairs_are_taken_as_beats_and_notes(self):
        plain = tuple((beat.after, tuple(tuple(note) for note in beat.notes))
                      for beat in TUNE)
        self.assertEqual(NoteSequencer(plain), OWN)
        self.assertEqual(NoteSequencer(list(TUNE)).tune, TUNE)
        # A tune read from JSON: every pair a list of two.
        listed = [[beat.after, [[note.pitch, note.instrument]
                                for note in beat.notes]]
                  for beat in TUNE]
        self.assertEqual(NoteSequencer(listed), OWN)
        for beat in NoteSequencer(plain).tune:
            self.assertIsInstance(beat, Beat)
            for note in beat.notes:
                self.assertIsInstance(note, Note)

    def refused(self, error, tune=TUNE, words=None, **given):
        with self.assertRaises(error) as caught:
            NoteSequencer(tune, **given)
        if words is not None:
            self.assertEqual(str(caught.exception), words)
        return caught.exception

    def test_what_a_tune_refuses(self):
        harp = Note(5, "harp")
        for tune, error in (("harp", TypeError), (7, TypeError),
                            ((), NBTError),
                            ((5,), TypeError),
                            ((Beat(0, (harp,)),), NBTError),
                            ((Beat(1.5, (harp,)),), TypeError),
                            ((Beat(1, ()),), NBTError),
                            ((Beat(1, (harp,) * 4),), NBTError),
                            ((Beat(1, "harp"),), TypeError),
                            ((Beat(1, (Note(25, "harp"),)),), NBTError),
                            ((Beat(1, (Note(-1, "harp"),)),), NBTError),
                            ((Beat(1, (Note(True, "harp"),)),), TypeError),
                            ((Beat(1, (Note(1, "drum"),)),), NBTError),
                            ((Beat(1, (Note(1, None),)),), TypeError),
                            ((Beat(1, ((1,),)),), TypeError),
                            (([1],), TypeError),
                            (([1, [[1, "harp"]], 2],), TypeError),
                            ((Beat(1, ([1, "harp", 2],)),), TypeError)):
            with self.subTest(tune=tune):
                self.refused(error, tune)

    def test_a_heads_instrument_is_refused_by_name(self):
        tune = (Beat(1, (Note(5, "harp"),)), Beat(2, (Note(3, "zombie"),)))
        error = self.refused(NBTError, tune)
        words = str(error)
        self.assertTrue(words.startswith(
            "NoteSequencer's beat 1, note 0: its instrument is one a block "
            "under a note block gives it -- "), words)
        self.assertIn("mob head", words)

    def test_a_mix_a_material_and_no_block_are_refused_as_casing(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                self.refused(TypeError, casing=casing)

    def test_a_casing_that_cannot_play_the_line_or_the_course(self):
        for casing in (SAND, "minecraft:oak_stairs",
                       "minecraft:redstone_block", "minecraft:azalea"):
            with self.subTest(casing=casing):
                error = self.refused(NBTError, casing=casing)
                self.assertTrue(str(error).startswith(
                    f"NoteSequencer refuses casing={casing}"), str(error))

    def test_another_casing_is_laid_under_the_lever_and_repeaters(self):
        made = NoteSequencer(TUNE, casing="minecraft:smooth_stone")
        casing = {cell: made.circuit().blocks[cell].name
                  for cell in made.circuit().roles}
        self.assertEqual(set(casing.values()), {"minecraft:smooth_stone"})

    def test_it_is_a_value(self):
        self.assertEqual(SAMPLE, NoteSequencer(NoteSequencer.SAMPLE))
        self.assertEqual(hash(SAMPLE),
                         hash(NoteSequencer(NoteSequencer.SAMPLE)))
        self.assertNotEqual(SAMPLE, OWN)
        self.assertNotEqual(OWN, NoteSequencer(TUNE,
                                               casing="minecraft:cobblestone"))
        top = NoteSequencer(TUNE, casing="minecraft:oak_slab[type=top]")
        double = NoteSequencer(TUNE,
                               casing="minecraft:oak_slab[type=double]")
        self.assertNotEqual(top, double)
        self.assertNotEqual(hash(top), hash(double))
        self.assertIs(copy.copy(SAMPLE), SAMPLE)
        self.assertIs(copy.deepcopy(SAMPLE), SAMPLE)
        self.assertEqual(pickle.loads(pickle.dumps(OWN)), OWN)
        with self.assertRaises(AttributeError):
            SAMPLE.tune = TUNE
        with self.assertRaises(AttributeError):
            del SAMPLE.tune
        self.assertIs(SAMPLE.circuit(), SAMPLE.circuit())
        self.assertEqual(repr(SAMPLE),
                         "<NoteSequencer beats=8 casing=minecraft:stone>")

    def test_describe_says_how_it_is_played_and_proven(self):
        words = SAMPLE.describe()
        self.assertIn("pull the lever (start)", words)
        self.assertIn("60 game ticks (3 s)", words)
        self.assertIn("cell over every note block empty", words)
        self.assertIn("proof='static'", words)
        self.assertIn("A sculk sensor within 8 blocks of a note block", words)
        self.assertIn("the writer's sensor rule counts the lever and no "
                      "note block", words)
        self.assertIn("of 8 beats and 11 note blocks:", words)

    def test_the_writers_sensor_rule_still_counts_no_note_block(self):
        """``describe`` says the writer will not find a sensor that hears a
        note: true while ``standing._HEARD`` names no note block's class,
        and stale, failing here, once it does."""
        from heaton_voxel.craft.build.machines import standing
        self.assertNotIn("NoteBlock", standing._HEARD)
        self.assertIn("LeverBlock", standing._HEARD)

    def test_describe_counts_one_note_block_in_the_singular(self):
        words = NoteSequencer((Beat(1, (Note(6, "harp"),)),)).describe()
        self.assertIn("A note sequencer of 1 beat and 1 note block:", words)
        self.assertNotIn("note blocks:", words)

    def test_eight_frames_one_layout(self):
        placed = [SAMPLE.turned(frame) for frame in frames()]
        self.assertEqual({made.layout_digest() for made in placed},
                         {SAMPLE.circuit().layout_digest()})
        self.assertEqual(len({made.placed_digest() for made in placed}), 8)


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    @staticmethod
    def read(made, frame):
        placed = made.turned(frame)
        cells = dict(placed.world_cells())
        view = PlanView.of(cells)
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets()]
        return placed, view, cells, nets

    def test_the_sample_is_at_rest_and_every_note_is_reached(self):
        for frame in frames():
            with self.subTest(frame=frame):
                _, view, cells, nets = self.read(SAMPLE.circuit(), frame)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual((report.faults, report.jammed,
                                  report.unjudged), ((), (), ()))
                self.assertEqual(
                    redstone.unreached(view, nets, cells=list(cells)), [])

    def test_the_twin_leaves_every_note_from_beat_4_on_unreached(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed, view, cells, nets = self.read(SAMPLE.twin(), frame)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual((report.faults, report.jammed), ((), ()))
                found = redstone.unreached(view, nets, cells=list(cells))
                want = sorted(placed.world_cell(cell)
                              for cells_ in SAMPLE.notes[4:]
                              for cell in cells_)
                self.assertEqual(sorted(f.cell for f in found), want)
                self.assertEqual({f.kind for f in found}, {"unreached"})

    def test_a_note_stored_with_the_wrong_instrument_is_not_at_rest(self):
        placed = SAMPLE.at(0, FLOOR, 0)
        cells = dict(placed.world_cells())
        first = placed.world_cell(SAMPLE.notes[0][0])
        cells[first] = BlockState("minecraft:note_block", {
            "instrument": "bass", "note": "6", "powered": "false"})
        report = redstone.rest_state(PlanView.of(cells), list(cells))
        self.assertEqual([fault.cell for fault in report.faults], [first])


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over a tune of this file's own, which no game
    has run."""

    AT = (8, FLOOR, 8)

    def written(self, rule, frame):
        _, save = self.scene()
        placed = rule.turned(frame)
        b = Builder(save)
        result = b.machine(placed, proof="static", dig=True,
                           doorstep=placed.world_cell(rule.DOORSTEP))
        return save, placed, b, result

    def test_any_tune_is_written_at_static_and_verify_holds(self):
        for frame in (Frame(self.AT, "south"),
                      Frame((30, FLOOR, 30), "west", mirrored=True)):
            with self.subTest(frame=frame):
                save, placed, b, result = self.written(OWN, frame)
                self.assertEqual(result.proof.level, "static",
                                 str(result.proof))
                self.assertEqual(result.written + result.already,
                                 len(OWN.circuit().blocks))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual(
                    (finished.machines, finished.machines_not_at_rest,
                     finished.machines_checked), ([], [], 1))

    def test_the_default_proof_refuses_it_by_name(self):
        directory, save = self.scene()
        placed = OWN.at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, dig=True,
                      doorstep=placed.world_cell(OWN.DOORSTEP))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        digest = OWN.circuit().layout_digest()
        self.assertEqual(caught.exception.faults, [
            f"static, {proven.GAME_VERSION}: nothing here has run this "
            f"layout in the game (layout {digest[:12]}...)"])
        self.assertTrue(str(caught.exception).startswith(
            "machine 'note sequencer' has not been run in the game as it "
            "would stand here -- "), str(caught.exception))

    def test_the_twin_is_refused_as_unreached(self):
        directory, save = self.scene()
        placed = OWN.twin().at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=placed.world_cell(OWN.DOORSTEP))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        self.assertIn("unreached", str(caught.exception))
        self.assertIn("note block", str(caught.exception))

    def test_a_note_block_retuned_by_hand_is_named_by_verify(self):
        save, placed, _, _ = self.written(OWN, Frame(self.AT, "south"))
        cell = placed.world_cell(OWN.notes[0][0])
        save.set_block(*cell, BlockState("minecraft:note_block", {
            "instrument": "cow_bell", "note": "1", "powered": "false"}))
        self.assertEqual(placed.verify(save, at_rest=True), [
            f"{cell}: holds minecraft:note_block[instrument=cow_bell,"
            f"note=1,powered=false], where the rule has "
            f"minecraft:note_block[instrument=cow_bell,note=0,"
            f"powered=false]"])


class ImportTests(unittest.TestCase):

    def test_both_modules_import_alone(self):
        for module, name in (("music", "NoteSequencer"), ("sequence",
                                                          "Spine")):
            with self.subTest(module=module):
                done = subprocess.run(
                    [sys.executable, "-c",
                     f"import heaton_voxel.craft.build.machines.{module} "
                     f"as m; print(m.{name}.__name__)"],
                    cwd=ROOT, capture_output=True, text=True, timeout=120)
                self.assertEqual((done.returncode, done.stdout.strip()),
                                 (0, name), done.stderr)

    def test_the_modules_export_what_they_say(self):
        self.assertEqual(music.__all__,
                         ["Beat", "INSTRUMENTS", "Note", "NoteSequencer"])
        self.assertEqual(sequence.__all__, [
            "DOORSTEP", "LEVER", "LEVER_BLOCK", "MOST_STATIONS", "STAND",
            "Spine", "delays", "kept_casing", "spine", "ticks"])


if __name__ == "__main__":
    unittest.main()
