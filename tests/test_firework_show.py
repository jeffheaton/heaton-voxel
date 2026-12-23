"""FireworkShow: the catalog's "fireworks displays", a floor lever and one
line of repeaters in which every dispenser, firing up, is a block of the
line (``craft/build/machines/fireworks.py``), on the spine it shares with
the note sequencer (``craft/build/machines/sequence.py``).

* ``RuleTests`` hold the rule as a value: the sample's cells (a line 13
  long and 3 wide, seven repeaters, ten dispensers, the five ticks), each
  station a dispenser firing up over casing with three clear cells over
  it, its port, net and volume, its twin differing in the one repeater
  before volley 3, the scenario step for step, its measures, and what it
  refuses as it is made.
* ``GapTests`` hold the gaps of 1 and 2 after the first volley: the sample
  has none, and a show with one is still a show, its arming of that
  volley left out of its measures and the show refused as a sample.
* ``BlockEntityTests`` hold each dispenser's block entity, rendered at the
  26.2, 26.3 and 26.4 DataVersions as ``contents_facts`` gives the empty
  dispenser, its one stack of rockets in slot 0, and the first written out
  as the game itself saved such a case.
* ``SignalTests`` hold the sample to the static signal model: at rest in
  every frame with no fault and nothing unjudged, every dispenser reached,
  and the twin leaving every dispenser from volley 3 on unreached.
* ``WriterTests`` hold ``Builder.machine`` over a show of this file's own,
  not the sample: written at ``proof="static"`` and held at rest by
  ``verify``, refused by name at the default proof, and its twin refused
  as unreached.
* ``ImportTests``: the module imports alone.

Nothing here reads a shipped verdict, so a run of the game that vendors
the ``shows`` family moves nothing here.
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

from heaton_voxel.craft import contents_facts, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import fireworks, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Net, Port  # noqa: E402
from heaton_voxel.craft.build.machines.fireworks import (  # noqa: E402
    FireworkShow,
    Volley,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Holds,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.stock import ROCKET  # noqa: E402
from heaton_voxel.craft.contents import Fireworks, Stack, Star  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
SAND = "minecraft:sand"
DISPENSER = "minecraft:dispenser"

#: The sample's ticks, as the design works them out: 2 x the summed
#: afters 2, 3, 5, 4, 7.
SAMPLE_TICKS = (4, 10, 20, 28, 42)
#: Each volley's shot: 4 ticks after it is triggered.
SAMPLE_SHOTS = (8, 14, 24, 32, 46)

#: The sample's line, written out by hand: each volley's repeaters as
#: ``(across, delay)`` and its stations' across, and how many dispensers
#: it fires.
SAMPLE_REPEATERS = (((1, 2),), ((3, 3),), ((5, 4), (6, 1)), ((8, 4),),
                    ((10, 4), (11, 3)))
SAMPLE_STATIONS = (2, 4, 7, 9, 12)
SAMPLE_WIDTHS = (1, 1, 3, 2, 3)

#: The game's own save of a dispenser holding a rocket of flight 1 with
#: one small red ball (``fixtures/contents.json``'s
#: ``dispenser.rocket_small_ball`` at every game read), with the count the
#: sample's first dispenser holds.
FIRST_BLOCK_ENTITY = (
    '{Items:[{Slot:0b,components:{"minecraft:fireworks":{explosions:'
    '[{colors:[11743532],shape:"small_ball"}],flight_duration:1b}},'
    'count:16,id:"minecraft:firework_rocket"}],components:{},'
    'id:"minecraft:dispenser"}')


def rockets(count, flight=1, *stars) -> Stack:
    return Stack(ROCKET, count, fireworks=Fireworks(flight=flight,
                                                    stars=stars))


#: A show of this file's own, not the sample: a plain rocket, a first
#: volley 1 tick behind the lever, a gap of 2 (whose arming carries no
#: measure), and a full volley.
SHOW = (
    Volley(1, (Stack(ROCKET, 8),)),
    Volley(4, (rockets(5, 2, Star("creeper", ("green",))),
               rockets(5, 3, Star("burst", ("red", "black"))))),
    Volley(2, (rockets(6, 1, Star("star", ("white",), twinkle=True)),)),
    Volley(6, (rockets(4, 2, Star("small_ball", ("gray",))),
               rockets(4, 2, Star("small_ball", ("gray",))),
               rockets(9, 3, Star("large_ball", ("purple",),
                                  fade=("pink",))))),
)


def frames(origin=(8, FLOOR, 8)) -> list:
    """The eight frames, each with its origin the floor block
    ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def repeater_text(delay: int, facing: str = "west") -> str:
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked=false,powered=false]")


DISPENSER_TEXT = "minecraft:dispenser[facing=up,triggered=false]"


def sample_cells() -> dict:
    """The sample's cells, written out by hand from the design's 4.2."""
    cells = {(0, -1, 0): STONE,
             (0, 0, 0): "minecraft:lever[face=floor,facing=north,"
                        "powered=false]"}
    for chain in SAMPLE_REPEATERS:
        for x, delay in chain:
            cells[(x, -1, 0)] = STONE
            cells[(x, 0, 0)] = repeater_text(delay)
    for x, width in zip(SAMPLE_STATIONS, SAMPLE_WIDTHS):
        for out in (0, 1, -1)[:width]:
            cells[(x, 0, out)] = DISPENSER_TEXT
            cells[(x, -1, out)] = STONE
    return cells


def stations() -> tuple:
    """The sample's dispensers, by hand: each volley's, the one in the line
    first, then out +1, then out -1."""
    return tuple(tuple((x, 0, out) for out in (0, 1, -1)[:width])
                 for x, width in zip(SAMPLE_STATIONS, SAMPLE_WIDTHS))


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


SAMPLE = FireworkShow(FireworkShow.SAMPLE)
OWN = FireworkShow(SHOW)


def with_gap(volley: int, after: int) -> tuple:
    """The sample with volley ``volley`` coming ``after`` redstone ticks
    behind the one before."""
    found = list(FireworkShow.SAMPLE)
    found[volley] = Volley(after, found[volley].loads)
    return tuple(found)


class RuleTests(unittest.TestCase):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def test_the_sample_lays_the_cells_of_the_design(self):
        made = SAMPLE.circuit()
        self.assertEqual(made.name, "firework show")
        self.assertEqual(texts(made.blocks), sample_cells())

    def test_the_sample_is_a_line_13_long_3_wide_with_ten_dispensers(self):
        made = SAMPLE.circuit()
        xs = {cell[0] for cell in made.blocks}
        zs = {cell[2] for cell in made.blocks}
        self.assertEqual((min(xs), max(xs)), (0, 12))
        self.assertEqual((min(zs), max(zs)), (-1, 1))
        kinds = [state.name for state in made.blocks.values()]
        self.assertEqual(kinds.count("minecraft:repeater"), 7)
        self.assertEqual(kinds.count(DISPENSER), 10)
        self.assertEqual([volley.after for volley in FireworkShow.SAMPLE],
                         [2, 3, 5, 4, 7])
        self.assertEqual([len(volley.loads)
                          for volley in FireworkShow.SAMPLE],
                         list(SAMPLE_WIDTHS))

    def test_its_ticks_and_dispensers(self):
        self.assertEqual(SAMPLE.ticks, SAMPLE_TICKS)
        self.assertEqual(SAMPLE.dispensers, stations())
        self.assertEqual(SAMPLE.pulls, 16)

    def test_the_sample_holds_sixteen_rockets_a_dispenser_in_kinds(self):
        loads = [load for volley in FireworkShow.SAMPLE
                 for load in volley.loads]
        self.assertEqual({(load.item, load.count) for load in loads},
                         {(ROCKET, 16)})
        self.assertEqual({load.fireworks.flight for load in loads},
                         {1, 2, 3})
        self.assertEqual({star.shape for load in loads
                          for star in load.fireworks.stars},
                         {"small_ball", "large_ball", "star", "creeper",
                          "burst"})
        self.assertTrue(all(load.fireworks.stars for load in loads))

    def test_its_port_net_volume_and_block_entities(self):
        for made in (SAMPLE.circuit(), SAMPLE.twin()):
            with self.subTest(circuit=made.name):
                self.assertEqual(dict(made.ports), {"start": Port(
                    "start", (0, 0, 0), "west", "hand",
                    stand=(-1, -1, 0))})
                cells = tuple(cell for here in stations() for cell in here)
                self.assertEqual(tuple(made.nets), (
                    Net("start", ((0, 0, 0),), tuple(sorted(cells))),))
                self.assertEqual(dict(made.volume), {
                    (x, up, z): "clear" for x, _, z in cells
                    for up in (1, 2, 3)})
                self.assertEqual(tuple(made.strokes), ())
                self.assertEqual(set(made.block_entities), set(cells))
                for volley, here in zip(FireworkShow.SAMPLE, stations()):
                    for load, cell in zip(volley.loads, here):
                        self.assertEqual(made.block_entities[cell].items,
                                         ((0, load),))

    def test_every_casing_cell_plays_the_course(self):
        made = SAMPLE.circuit()
        self.assertEqual(set(made.roles.values()), {"course"})
        # The lever's, the seven repeaters' and the ten dispensers'.
        self.assertEqual(len(made.roles), 1 + 7 + 10)
        for here in stations():
            for x, _, z in here:
                self.assertEqual(made.roles[(x, -1, z)], "course")

    def test_its_twin_differs_in_the_one_repeater_before_volley_3(self):
        made, twin = SAMPLE.circuit(), SAMPLE.twin()
        self.assertEqual(SAMPLE.twin_volley, 3)
        self.assertEqual(set(made.blocks), set(twin.blocks))
        changed = {cell for cell in made.blocks
                   if made.blocks[cell] != twin.blocks[cell]}
        self.assertEqual(changed, {(8, 0, 0)})
        self.assertEqual(str(twin.blocks[(8, 0, 0)]),
                         repeater_text(4, "east"))
        self.assertEqual(twin.name, "firework show, the repeater before "
                                    "volley 3 turned round")
        self.assertEqual(dict(made.block_entities),
                         dict(twin.block_entities))
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())

    def test_a_shorter_show_turns_its_last_volleys_repeater(self):
        one = FireworkShow((Volley(3, (rockets(4),)),))
        self.assertEqual(one.twin_volley, 0)
        self.assertEqual(str(one.twin().blocks[(1, 0, 0)]),
                         repeater_text(3, "east"))
        self.assertEqual(OWN.twin_volley, 3)

    def test_the_scenario_is_show_step_for_step(self):
        """Written out again by hand, from the design's 4.2."""
        armed, idle = {"triggered": "true"}, {"triggered": "false"}
        steps = [Snapshot("rest"), Wake(),
                 Unchanged("rest", block_entities=True)]
        for pull, mark in ((1, ""), (2, "2")):
            steps.append(Use((0, 0, 0)))
            for k, here in enumerate(stations()):
                steps.append(Expect(here[0], armed, within=SAMPLE_TICKS[k],
                                    name=f"arm{mark}_{k}"))
                steps += [Holds(cell, ROCKET, 17 - pull) for cell in here]
                steps.append(Holds(here[0], ROCKET, 16 - pull,
                                   within=SAMPLE_SHOTS[k],
                                   name=f"shot{mark}_{k}"))
                steps += [Holds(cell, ROCKET, 16 - pull)
                          for cell in here[1:]]
            steps += [Wait(10), Use((0, 0, 0))]
            for k, here in enumerate(stations()):
                steps.append(Expect(here[0], idle, within=SAMPLE_TICKS[k],
                                    name=f"off{mark}_{k}"))
                steps += [Expect(cell, idle) for cell in here[1:]]
        steps.append(Unchanged("rest", name="restored"))
        scenario, = SAMPLE.scenarios()
        self.assertEqual(scenario.digest(),
                         Scenario("show", tuple(steps)).digest())

    def test_its_measures_are_each_arming_shot_and_fall_on_both_pulls(self):
        found = SAMPLE.measures()
        self.assertEqual(list(found), ["show"])
        want = {}
        for mark in ("", "2"):
            for k, (tick, shot) in enumerate(zip(SAMPLE_TICKS,
                                                 SAMPLE_SHOTS)):
                want[f"arm{mark}_{k}"] = tick
                want[f"shot{mark}_{k}"] = shot
                want[f"off{mark}_{k}"] = tick
        self.assertEqual(found["show"], want)

    def test_its_cases(self):
        scenarios = SAMPLE.scenarios()
        self.assertEqual(SAMPLE.cases(), (
            ("firework_show", SAMPLE.circuit(), scenarios, "pass"),
            ("firework_show_twin", SAMPLE.twin(), scenarios, "fail")))

    def test_pairs_are_taken_as_volleys(self):
        plain = tuple((volley.after, tuple(volley.loads)) for volley in SHOW)
        self.assertEqual(FireworkShow(plain), OWN)
        listed = [[volley.after, list(volley.loads)] for volley in SHOW]
        self.assertEqual(FireworkShow(listed), OWN)
        for volley in FireworkShow(listed).volleys:
            self.assertIsInstance(volley, Volley)
            self.assertIsInstance(volley.loads, tuple)

    def refused(self, error, volleys=SHOW, **given):
        with self.assertRaises(error) as caught:
            FireworkShow(volleys, **given)
        return caught.exception

    def test_what_a_show_refuses(self):
        one = rockets(4)
        for volleys, error in (("show", TypeError), (7, TypeError),
                               ((), NBTError),
                               ((5,), TypeError),
                               ((Volley(0, (one,)),), NBTError),
                               ((Volley(1.5, (one,)),), TypeError),
                               ((Volley(True, (one,)),), TypeError),
                               ((Volley(1, ()),), NBTError),
                               ((Volley(1, (one,) * 4),), NBTError),
                               ((Volley(1, one),), TypeError),
                               ((Volley(1, "rocket"),), TypeError),
                               ((Volley(1, (ROCKET,)),), TypeError),
                               ((Volley(1, (Stack("minecraft:arrow",
                                                  8),)),), NBTError),
                               (([1],), TypeError),
                               (([1, [one], 2],), TypeError)):
            with self.subTest(volleys=volleys):
                self.refused(error, volleys)

    def test_a_stack_of_anything_but_rockets_is_refused_by_name(self):
        error = self.refused(NBTError, (
            Volley(2, (rockets(3),)),
            Volley(3, (rockets(3), Stack("minecraft:arrow", 8)))))
        self.assertEqual(str(error), (
            "FireworkShow's volley 1, dispenser 1 holds firework rockets, "
            "minecraft:firework_rocket, the one item a dispenser shoots up "
            "as a rocket, not minecraft:arrow"))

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
                    f"FireworkShow refuses casing={casing}"), str(error))

    def test_another_casing_is_laid_under_everything(self):
        made = FireworkShow(SHOW, casing="minecraft:smooth_stone").circuit()
        self.assertEqual({made.blocks[cell].name for cell in made.roles},
                         {"minecraft:smooth_stone"})

    def test_a_dispenser_of_one_rocket_is_written_but_not_pulled_twice(self):
        show = FireworkShow((Volley(3, (rockets(1),)),))
        self.assertEqual(show.pulls, 1)
        self.assertEqual(len(show.circuit().block_entities), 1)
        with self.assertRaises(NBTError) as caught:
            show.scenarios()
        self.assertIn("volley 0's dispenser 0 holds 1", str(caught.exception))

    def test_a_show_past_the_scenario_bound_is_written_but_refused_by_name(self):
        edge = FireworkShow((Volley(35998, (rockets(4),)),))
        self.assertEqual(edge.ticks, (71996,))
        self.assertEqual(len(edge.scenarios()), 1)
        late = FireworkShow((Volley(35999, (rockets(4),)),))
        self.assertEqual(len(late.circuit().block_entities), 1)
        with self.assertRaises(NBTError) as caught:
            late.scenarios()
        words = str(caught.exception)
        self.assertIn("FireworkShow's show scenario waits at most 72000", words)
        self.assertIn("fires 72002 game ticks after the pull", words)

    def test_it_is_a_value(self):
        self.assertEqual(SAMPLE, FireworkShow(FireworkShow.SAMPLE))
        self.assertEqual(hash(SAMPLE), hash(FireworkShow(FireworkShow.SAMPLE)))
        self.assertNotEqual(SAMPLE, OWN)
        self.assertNotEqual(OWN, FireworkShow(SHOW,
                                              casing="minecraft:cobblestone"))
        top = FireworkShow(SHOW, casing="minecraft:oak_slab[type=top]")
        double = FireworkShow(SHOW, casing="minecraft:oak_slab[type=double]")
        self.assertNotEqual(top, double)
        self.assertIs(copy.copy(SAMPLE), SAMPLE)
        self.assertIs(copy.deepcopy(SAMPLE), SAMPLE)
        self.assertEqual(pickle.loads(pickle.dumps(OWN)), OWN)
        with self.assertRaises(AttributeError):
            SAMPLE.volleys = SHOW
        with self.assertRaises(AttributeError):
            del SAMPLE.volleys
        self.assertIs(SAMPLE.circuit(), SAMPLE.circuit())
        self.assertEqual(repr(SAMPLE),
                         "<FireworkShow volleys=5 casing=minecraft:stone>")

    def test_describe_says_the_sky_the_burst_and_what_no_run_sees(self):
        words = SAMPLE.describe()
        self.assertIn("pull it", words)
        self.assertIn("lever (start), at the end of the line,", words)
        for side in ("north", "south", "east", "west"):
            self.assertNotIn(side, words)
        self.assertIn("A sculk sensor hears the lever, every rocket as it "
                      "leaves its dispenser, a dispenser that fires empty, "
                      "and every burst", words)
        self.assertIn("46 game ticks (2.3 s)", words)
        self.assertIn("16 pulls", words)
        self.assertIn("The sky must be open over every dispenser", words)
        self.assertIn("a rocket with stars bursts on the first block it "
                      "meets", words)
        self.assertIn("a rocket with none is stopped there until its "
                      "flight is spent", words)
        self.assertIn("10 to 16 blocks over its dispenser at flight 1, "
                      "15 to 21 at flight 2 and 20 to 26 at flight 3", words)
        self.assertIn("within 5 blocks", words)
        self.assertIn("No run of the game sees a rocket in the air", words)
        self.assertIn("written and its rockets counted, but carries no "
                      "measure", words)
        self.assertIn("proof='static'", words)
        self.assertNotIn("This show has such a gap", words)
        own = OWN.describe()
        self.assertIn("This show has such a gap before volley 2.", own)
        self.assertIn("4 pulls", own)
        self.assertIn("10 to 16 blocks over its dispenser at flight 1, 15 "
                      "to 21 at flight 2 and 20 to 26 at flight 3", own)
        lone = FireworkShow((Volley(3, (rockets(4, 2),)),)).describe()
        self.assertIn("about 15 to 21 blocks over its dispenser at flight "
                      "2;", lone)

    def test_eight_frames_one_layout(self):
        placed = [SAMPLE.turned(frame) for frame in frames()]
        self.assertEqual({made.layout_digest() for made in placed},
                         {SAMPLE.circuit().layout_digest()})
        self.assertEqual(len({made.placed_digest() for made in placed}), 8)


class GapTests(unittest.TestCase):
    """A volley 1 or 2 redstone ticks behind the one before, after the
    first: its arming carries no measure, so no sample holds one."""

    def test_the_sample_has_no_gap_of_1_or_2_after_the_first(self):
        self.assertEqual(SAMPLE.unmeasured, ())
        self.assertTrue(all(volley.after >= 3
                            for volley in FireworkShow.SAMPLE[1:]))

    def test_a_gap_of_1_or_2_after_the_first_is_refused_as_a_sample(self):
        for volley in range(1, len(FireworkShow.SAMPLE)):
            for after in (1, 2):
                with self.subTest(volley=volley, after=after):
                    show = FireworkShow(with_gap(volley, after))
                    self.assertEqual(show.unmeasured, (volley,))
                    with self.assertRaises(NBTError) as caught:
                        show.cases()
                    words = str(caught.exception)
                    self.assertTrue(words.startswith(
                        f"FireworkShow refuses this show as a sample of the "
                        f"game's: its volley {volley} comes {after} redstone "
                        f"tick"), words)
                    self.assertIn("carries no measure", words)

    def test_such_a_show_is_still_a_show_with_no_arming_measure_there(self):
        show = FireworkShow(with_gap(3, 2))
        self.assertEqual(show.ticks, (4, 10, 20, 24, 38))
        scenario, = show.scenarios()
        self.assertEqual(scenario.name, "show")
        found = show.measures()["show"]
        for mark in ("", "2"):
            self.assertNotIn(f"arm{mark}_3", found)
            self.assertEqual(found[f"shot{mark}_3"], 28)
            self.assertEqual(found[f"off{mark}_3"], 24)
            self.assertEqual(found[f"arm{mark}_4"], 38)
        self.assertEqual(len(show.circuit().block_entities), 10)

    def test_a_first_volley_of_1_or_2_is_measured(self):
        for after in (1, 2):
            with self.subTest(after=after):
                show = FireworkShow(with_gap(0, after))
                self.assertEqual(show.unmeasured, ())
                self.assertEqual(show.measures()["show"]["arm_0"],
                                 2 * after)
                self.assertEqual(len(show.cases()), 2)

    def test_a_gap_of_3_is_measured(self):
        show = FireworkShow(with_gap(2, 3))
        self.assertEqual(show.unmeasured, ())
        self.assertEqual(len(show.cases()), 2)


class BlockEntityTests(unittest.TestCase):
    """Each dispenser's block entity at every DataVersion the contents were
    read at, as the game would leave it."""

    VERSIONS = (4903, 5023, 5136, 5141)

    def test_the_versions_are_those_contents_facts_read(self):
        self.assertEqual(tuple(contents_facts.PROBED_VERSIONS), self.VERSIONS)
        self.assertIn("minecraft:fireworks", contents_facts.COMPONENTS)

    def test_the_first_dispenser_is_as_the_game_saved_such_a_case(self):
        made = SAMPLE.circuit()
        for version in self.VERSIONS:
            with self.subTest(version=version):
                self.assertEqual(
                    to_snbt(made.block_entities[(2, 0, 0)].nbt(version)),
                    FIRST_BLOCK_ENTITY)

    def test_every_dispenser_is_the_empty_one_holding_its_stack(self):
        made = SAMPLE.circuit()
        for version in self.VERSIONS:
            for volley, here in zip(FireworkShow.SAMPLE, stations()):
                for load, cell in zip(volley.loads, here):
                    with self.subTest(version=version, cell=cell):
                        want = contents_facts.empty(DISPENSER, version)
                        want["Items"] = parse_snbt(
                            f'[{{Slot:0b,components:{{"minecraft:'
                            f'fireworks":{load.fireworks.canonical()}}},'
                            f'count:16,id:"{ROCKET}"}}]')
                        self.assertEqual(
                            to_snbt(made.block_entities[cell].nbt(version)),
                            to_snbt(want))

    def test_a_plain_rocket_writes_no_component(self):
        made = OWN.circuit()
        cell = OWN.dispensers[0][0]
        for version in self.VERSIONS:
            with self.subTest(version=version):
                self.assertEqual(
                    to_snbt(made.block_entities[cell].nbt(version)),
                    '{Items:[{Slot:0b,count:8,id:"minecraft:firework_rocket"}'
                    '],components:{},id:"minecraft:dispenser"}')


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

    def test_the_sample_is_at_rest_and_every_dispenser_is_reached(self):
        for frame in frames():
            with self.subTest(frame=frame):
                _, view, cells, nets = self.read(SAMPLE.circuit(), frame)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual((report.faults, report.jammed,
                                  report.unjudged), ((), (), ()))
                self.assertEqual(
                    redstone.unreached(view, nets, cells=list(cells)), [])

    def test_the_twin_leaves_every_dispenser_from_volley_3_on_unreached(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed, view, cells, nets = self.read(SAMPLE.twin(), frame)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual((report.faults, report.jammed), ((), ()))
                found = redstone.unreached(view, nets, cells=list(cells))
                want = sorted(placed.world_cell(cell)
                              for here in stations()[3:] for cell in here)
                self.assertEqual(sorted(f.cell for f in found), want)
                self.assertEqual({f.kind for f in found}, {"unreached"})


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over a show of this file's own, which no game
    has run."""

    AT = (8, FLOOR, 8)

    def written(self, rule, frame):
        _, save = self.scene()
        placed = rule.turned(frame)
        b = Builder(save)
        result = b.machine(placed, proof="static", dig=True,
                           doorstep=placed.world_cell(rule.DOORSTEP))
        return save, placed, b, result

    def test_any_show_is_written_at_static_and_verify_holds(self):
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

    def test_the_sample_is_written_at_static_too(self):
        save, placed, _, result = self.written(SAMPLE, Frame(self.AT,
                                                             "north"))
        self.assertIn(result.proof.level, ("static", "run"),
                      str(result.proof))
        self.assertEqual(placed.verify(save, at_rest=True), [])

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
            "machine 'firework show' has not been run in the game as it "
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
        self.assertIn("dispenser", str(caught.exception))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.fireworks as m; "
             "print(m.FireworkShow.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "FireworkShow"), done.stderr)

    def test_the_module_exports_what_it_says(self):
        self.assertEqual(fireworks.__all__, ["FireworkShow", "Volley"])


if __name__ == "__main__":
    unittest.main()
