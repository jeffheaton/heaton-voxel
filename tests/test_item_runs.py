"""What the game did with items, as the probe vendored it: HopperRun and its
twin, the item rigs, the hopper race, what they played, and the static
model's reading of every part rig set beside the game's own wakes.

``tools/probe_machines.py --all`` ran every family in the game's own test
server and vendored what each copy did under ``fixtures/machines/``:
``itemways.json``, HopperRun -- five hoppers round a corner into a chest --
and its twin, the corner turned away, in all eight frames;
``sorters.json``, ItemSorter's three catalog samples and its twin, in all
eight frames, which ``python tools/probe_machines.py --version 26.3
--family sorters`` vendored on 2026-11-29 and ``--version 26.4 --all``
vendored again in 26.4; ``parts.json``,
the 146 part rigs and their twins; and ``bench.json``, the bench's own
self-tests, the race of two hoppers for one slot among them. Every record
read here is judged again from the trace it keeps, against the case the
code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``: once a process, the judgment ``PinTests`` holds each
record to, so a number held here is what the game's trace says, never a
record taken on the strength of its digest; a record that keeps no trace, a
pass whose copies may differ by chance, is refused by name. Nothing here
starts the game.

* ``ItemRunTests``: ``itemways.json`` as its loaders read it, twenty-four
  cases, the run, its twin and its cross-run in eight frames each, on three
  pins; the run passing in every frame, every copy holding, one trace, its wake
  changing nothing; its two measures, the first item in the chest and the
  sixty-fourth, one number each across the frames, eight ticks an item
  apart (``HopperBlockEntity.MOVE_ITEM_SPEED``, javap 26.3), and 29 and 533
  ticks after the put, where the bytecode's arithmetic puts them; the twin
  failing in every frame, no copy holding, the chest never reached while
  the corner piles up; the twin refused by the static check of its items
  net, nothing written, where the run, its corner turned toward the chest,
  is written; and neither a layout whose behavior the order the game ticks
  block entities in decides.
* ``SorterRunTests``: ``sorters.json``, ItemSorter of one, two and three
  kinds and its one slice's twin, each in eight frames, thirty-two cases
  on four pins, every one positional at every class and sixteen seamed
  residues; each sorter passing in every frame, every copy holding, one
  trace, its wake changing nothing; its measures, in every frame, the
  table of the design's section 1.3 -- the first and the whole of each
  kind in its chest and every stray in the overflow chest, the ticks the
  bytecode's arithmetic gives and ``ItemSorter.measures`` computes -- and
  in that tick order; the twin failing in every frame, no copy holding,
  first at ``first_0``, its chest empty while its kind piles up in the
  filter and spills to the overflow chest; and none of the thirty-two a
  layout whose behavior the order the game ticks block entities in
  decides.
* ``ItemRigTests``: the nine rigs that put a hopper's pull and its lock, a
  comparator reading a chest a stone short of a level, and a dropper's
  spill to the game -- each rig held in every copy and each twin in none,
  failing where it was built to; their measures; and no part rig a layout
  ticker order decides.
* ``RaceTests``: the race passing in all eight frames, every copy's middle
  hopper taking the item of the side hopper the structure places first.
* ``SmelterAndFarmTests``: the third group's item machines --
  ``smelters.json``, ``canes.json`` and ``gourds.json``, 136 cases -- none
  a layout whose behavior the order the game ticks block entities in
  decides: each furnace fed by a hopper over it and one behind it and
  emptied by one under it, which reach slots no other does, and each farm's
  hoppers one line to one chest; and none of them a case the play table's
  hopper, dropper or button entries were taught by.
* ``PlayTests``: the shipped play table's entries for a hopper's lock, a
  dropper's trigger and a stone button's press, each exactly the one
  property of its block that is not the build and each taught by the
  passing cases whose traces show it -- the button's by the spill rig
  alone, whose last snapshot comes while its press holds the button down
  -- and the writer taking a pressed stone button for play by that entry
  alone.
* ``RigReadingTests``: for every part rig, ``tools/bench_machine.py``'s
  ``compare`` of the static model's reading over the box alone and the
  game's judgment finds no disagreement; a cell the game moved is left
  unjudged only at a comparator reading an item frame, which the model
  answers as unknown, or at a furnace holding both fuel and raw iron, which
  the game lights in the wake; and each hopper rig's items net is reached
  exactly where the game carried its item into the chest.
"""

from __future__ import annotations

import functools
import importlib
import os
import sys
import unittest
from unittest import mock

from heaton_voxel.craft import redstone
from heaton_voxel.craft.block_registry import properties_of
from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import proven, rigs, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.itemways import HopperRun, ItemSorter
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect
from heaton_voxel.craft.build.machines.standing import played
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.redstone import Finding
from tests.machine_scene import FLOOR, MachineSceneCase, regions

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module -- ``tests.test_probe_machines``
# beside ``tests.test_item_runs``, as ``python -m unittest tests.<module>``
# and pytest name them, and ``test_probe_machines`` where unittest's
# discovery from ``tests/`` names each module alone -- so this module and
# ``PinTests`` read the one module the runner loads, and its one memo.
if __package__:
    from tests import test_probe_machines as probe_tests
else:
    import test_probe_machines as probe_tests

MACHINES = probe_tests.MACHINES
FAMILIES = probe_tests.FAMILIES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


bm = _load("bench_machine")

#: The family fixtures read here.
ITEMWAYS = os.path.join(MACHINES, "itemways.json")
PARTS = os.path.join(MACHINES, "parts.json")
SORTERS = os.path.join(MACHINES, "sorters.json")
BENCH = os.path.join(MACHINES, "bench.json")

#: HopperRun as the catalog's sample builds it, on a stone casing: the rule
#: whose cases ``itemways.json`` records.
RUN = HopperRun(casing="minecraft:stone")

#: ItemSorter as the catalog's three samples build it, by the count of
#: kinds it sorts, on a stone casing: the rules whose cases
#: ``sorters.json`` records.
SORTERS_BY_KINDS = {n: ItemSorter(ItemSorter.SAMPLE[:n], casing="minecraft:stone")
                    for n in ItemSorter.KINDS}

#: The sorter's measures for each count of kinds, in tick order, as the
#: design's section 1.3 tables them: ``first_<i>`` the tick the first of
#: kind ``i`` lands in its chest, ``all_<i>`` the tick its whole feed has,
#: and ``overflow`` the tick every stray lies in the overflow chest, each
#: counted from the last put. Written out here, never read from the code.
SORT_TABLE = {
    1: (("first_0", 32), ("all_0", 728), ("overflow", 856)),
    2: (("first_0", 32), ("first_1", 551), ("all_1", 671), ("all_0", 728),
        ("overflow", 863)),
    3: (("first_0", 32), ("overflow", 38), ("first_1", 551), ("all_1", 671),
        ("all_0", 728), ("first_2", 750), ("all_2", 870)),
}

#: Every positional case's copies: 256 interior classes and 16 seamed
#: residues an execution, two launches of five repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: What the run carries, and the item every item rig holds.
CARGO = stock.CARGO
HELD = stock.HELD

#: A copy a launch stands for a case that meets no collection a site's
#: position orders: one an execution, two launches of five repeats.
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The nine rigs that put a hopper's pull and lock, a comparator's reading
#: of a filling chest and a dropper's spill to the game, each with what it
#: measured in the game. A twin measured nothing; the three fills are one
#: another's twins, each holding its own levels.
NINE = {
    "part_hopper_pulls": {"pulled": 1},
    "part_hopper_pulls_twin": {"pulled": None},
    "part_hopper_locked": {"unlocked": 0, "drained": 1},
    "part_hopper_locked_twin": {"unlocked": None, "drained": None},
    "part_comparator_fill_124": {"raised": 2},
    "part_comparator_fill_864": {"raised": 2},
    "part_comparator_fill_1728": {"raised": 2},
    "part_dropper_spills": {"spilled": 4},
    "part_dropper_spills_twin": {"spilled": None},
}

#: The power the dust in front of each fill rig's comparator stands at, the
#: chest one stone short of a level and then with that stone put in: what
#: a comparator reads of a chest of 27 slots of 64, in float32 at every
#: step (``AbstractContainerMenu.getRedstoneSignalFromContainer``, javap
#: 26.3) -- 123 and 124 stones, 863 and 864, 1727 and 1728.
FILL_LEVELS = {"part_comparator_fill_124": ("1", "2"),
               "part_comparator_fill_864": ("7", "8"),
               "part_comparator_fill_1728": ("14", "15")}

#: Which item the race's middle hopper takes in each frame: the side
#: hopper's that the structure places first, by y, then x, then z of the
#: turned layout (``StructureTemplate.buildInfoList``, javap 26.3) -- the
#: stone hopper facing south, west, north mirrored and east mirrored, the
#: dirt one in the other four.
RACE_WINNERS = {("south", False): "minecraft:stone", ("west", False): "minecraft:stone",
                ("north", False): "minecraft:dirt", ("east", False): "minecraft:dirt",
                ("south", True): "minecraft:dirt", ("west", True): "minecraft:dirt",
                ("north", True): "minecraft:stone", ("east", True): "minecraft:stone"}

#: The button the rigs press -- each button rig's, and the spill rig's on
#: its dropper -- and the spill rig's as its traces find it: up, as its
#: press finds it, and down.
BUTTON = "minecraft:stone_button"
BUTTON_UP = f"{BUTTON}[face=floor,facing=north,powered=false]"
BUTTON_DOWN = f"{BUTTON}[face=floor,facing=north,powered=true]"

#: The ticks a stone button stays down once pressed: ``ButtonBlock.press``
#: sets it powered and schedules its tick ``ticksToStayPressed`` later,
#: which ``Blocks.STONE_BUTTON`` is built with as 20 (javap 26.3).
STAYS_PRESSED = 20

#: Each play the item cases added to the shipped play table, with every
#: passing case whose traces, judged again, show it changing after the
#: wake: a hopper's ``enabled``, by the lock rig, by both races in every
#: frame -- ``bench.ticker_race`` and phase 3's ``bench.ticker_race_2``,
#: whose side hoppers each unlock as their levers are thrown -- and by the
#: hopper clock's two samples in every frame, ``hopper_clock_1`` and
#: ``hopper_clock_5`` in ``clocks.json``, whose two hoppers lock and unlock
#: in turn as the latch flips (group 1's run, which taught the table
#: nothing new: the hopper's entry was phase 2's); and a dropper's
#: ``triggered`` and a stone button's ``powered``, by the spill rig alone,
#: whose button fires its dropper. The core set's second group's families,
#: ``entrances``, ``doors3`` and ``locks``, walked with the rest, show none
#: of the three: what they taught the table is the iron and the oak
#: trapdoor's ``open`` and ``powered``, by the hatch's traces
#: (``tests/test_group2_runs.py``), no item case's. The third group's,
#: ``smelters``, ``canes`` and ``gourds``, are walked too and show none of
#: the three either: the smelter's twin keeps the one trace a fail does,
#: and every farm's twin its own, and no hopper of theirs is locked; their
#: passing farm records keep no trace, a pass whose copies may differ by
#: chance (``judged``), and what they played is in their records alone --
#: the cane's ``age`` (``tests/test_group3_runs.py``). The fourth group's,
#: ``flyers`` and ``displays``, are walked too and show none of the three:
#: they hold no hopper, dropper or button, and what their traces show
#: played is a lever's ``powered`` and a lamp's ``lit``, which the table
#: already held (``tests/test_group4_runs.py``). Of the later track's fifth
#: group's, ``jebs``, ``vaults``, ``paintings`` and ``bookkeys``, walked
#: with the rest, the Jeb door shows a stone button's ``powered`` in every
#: one of its eight frames, since its scenario presses a stone button on
#: either side of the door (``Press``) and the button stands down in the
#: trace's snapshots inside the 20 ticks it stays pressed; it holds no
#: hopper or dropper, and the vault door, the painting door and the book
#: key show none of the three. What that group taught the table is the
#: waxed copper bulb's ``lit`` and ``powered`` (``tests/test_group5_runs.py``),
#: the button's entry being phase 2's. The sixth group's, ``flipflops``,
#: ``memories``, ``rams`` and ``adders``, are walked too and show none of
#: the three: the flip-flop, the memory rows and the RAM press stone
#: buttons, but no trace of theirs reads a button's cell, only the bulbs
#: and lamps their scenarios ask, and none holds a hopper or a dropper;
#: what their traces show played is a lever's ``powered``, a lamp's
#: ``lit``, a bulb's ``lit`` and ``powered``, a comparator's and a
#: repeater's ``powered``, which the table already held
#: (``tests/test_group6_runs.py``). The seventh group's, ``lifts``,
#: ``doors4`` and ``bolts``, are walked too and show none of the three: the
#: elevator presses stone buttons, but no trace of its reads a button's
#: cell, only the engine's, the deck's and the item's; the door holds no
#: hopper, dropper or button; and the bolt's hopper under its last cell
#: stands enabled throughout, taking the cart's item, with no lock to
#: show. What their traces show played is a lever's ``powered``, a
#: piston's ``extended``, a dust's ``power`` and a repeater's ``powered``,
#: which the table already held (``tests/test_group7_runs.py``). The
#: eighth group's, ``notes``, ``shows`` and ``bamboos``, are walked too and
#: show none of the three: the sequencer holds none of them; the show's
#: dispensers are no droppers, and what its traces show played is a
#: lever's ``powered`` and a dispenser's ``triggered``; and the farm's
#: hoppers stand enabled throughout, its passing records keeping no trace,
#: a ``Grow`` making it chance. What that group taught the table is the
#: note block's ``powered`` and the dispenser's ``triggered``
#: (``tests/test_group8_runs.py``). The ninth group's, ``droppers`` and
#: ``harvesters``, are walked too. The dropper elevator's ``lift`` traces
#: show a dropper's ``triggered`` at 1, 2 and 3 units in every one of its
#: eight frames, since each dropper of the column fires once a period of
#: the clock and its ``Holds`` read the column between; its ``restart``,
#: read with the same three keys, shows the lever alone. It holds no
#: hopper or button. The harvester's hoppers stand enabled throughout, its
#: passing records keeping no trace, a ``Grow`` making it chance. That
#: group taught the table nothing new: the dropper's entry was phase 2's
#: (``tests/test_group9_runs.py``). The tenth group's, ``stations`` and
#: ``halls``, are walked too and show none of the three: the station
#: presses stone buttons, but no trace of its reads a button's cell, only
#: its two stops and its cart, and it holds no hopper or dropper; the hall
#: holds a barrel, a blast furnace, a smoker and a lectern and no hopper,
#: dropper or button. What the station's traces show played is a powered
#: rail's ``powered``, which that group taught the table; the hall's show
#: nothing played (``tests/test_group10_runs.py``). The eleventh group's,
#: ``unloads``, ``stores`` and ``bombers``, are walked too and show none of
#: the three: the unload station's hopper under its far stop and the hall's
#: lead show no ``enabled`` played -- the torch beside each is lit only
#: while it is empty, and the station's scenario asks its hopper enabled at
#: the end -- and neither's traces read a button's cell; the bomber holds
#: no hopper, dropper or button. What their traces show played
#: is a lever's ``powered``, the bomber's, which the table already held; the
#: station's and the hall's show nothing played
#: (``tests/test_group11_runs.py``). The twelfth group's, ``streams`` and
#: ``bubbles``, are walked too and show none of the three: each holds one
#: hopper under its water, which nothing locks, and no dropper or button;
#: their traces show nothing played (``tests/test_group12_runs.py``). The
#: capture family that group's water was read off is no family of
#: :data:`FAMILIES` and is not walked. The thirteenth group's,
#: ``elevators`` and ``fields``, are walked too and show none of the three:
#: the elevator holds no hopper, dropper or button, and its traces show
#: nothing played; the field's eight hoppers along its south edge are never
#: locked, its dispensers are no droppers and it holds no button, and its
#: passing records keep no trace -- what its drops count and where they
#: lie is chance -- so they are let by, judged of nothing; what its records
#: say played is a lever's ``powered``, which the table already held
#: (``tests/test_group13_runs.py``). The fourteenth group's, ``cookers``,
#: ``pens`` and ``shears``, are walked too and show none of the three: the
#: cooker's hen hopper feeds a dispenser, never a dropper, and nothing locks
#: it, nor the hoppers of the pen and the shear station, and none of the
#: three holds a dropper or a button; what the cooker's and the station's
#: traces show played is a dispenser's ``triggered``, which the table
#: already held, and the passing records of the pen, of the station's two
#: stages and of the cooker's ``cooks`` and ``brood`` keep no trace -- what
#: their mobs do and drop is chance -- so they are let by, judged of
#: nothing (``tests/test_group14_runs.py``). The fifteenth group's,
#: ``apiaries`` and ``timbers``, are walked too and show none of the three:
#: the honey station's hopper, under its hive, is never locked, and the
#: tree farm holds none, and neither holds a dropper or a button. What
#: their traces show played is a beehive's ``honey_level``, which that
#: group taught the table, and a dispenser's ``triggered`` and a piston's
#: and a sticky piston's ``extended``, which the table already held
#: (``tests/test_group15_runs.py``). The sixteenth group's, ``grinders``
#: and ``towers``, show none of the three either: nothing locks a hopper of
#: the grinder, which holds no redstone, and the only traces the tower's
#: passing records keep are its ``flushes``', which read no hopper of its
#: clock, while its three stages, whose mobs are chance, keep none and are
#: let by, judged of nothing; and neither holds a dropper or a button
#: (``tests/test_group16_runs.py``). The seventeenth group's, ``ironworks``
#: and ``portals``, hold no redstone, so nothing locks a hopper of either,
#: and neither holds a dropper or a button; their passing records keep no
#: trace, what their golems and piglins do being chance, and are let by,
#: judged of nothing (``tests/test_group17_runs.py``). The eighteenth
#: group's, ``alus``, is walked too and shows none of the three: the
#: arithmetic unit holds no hopper, dropper or button, and each of its
#: passing records keeps the one trace its copies left, which shows a
#: lever's ``powered`` and a lamp's ``lit`` played, both of which the table
#: already held (``tests/test_group18_runs.py``).
TAUGHT = {
    ("minecraft:hopper", "enabled"): frozenset(
        {("part_hopper_locked", "south", False)}
        | {(case, facing, mirrored)
           for case in ("bench.ticker_race", "bench.ticker_race_2",
                        "hopper_clock_1", "hopper_clock_5")
           for facing, mirrored in FRAMES}),
    ("minecraft:dropper", "triggered"): frozenset(
        {("part_dropper_spills", "south", False)}
        | {(f"dropper_elevator_{n}", facing, mirrored)
           for n in (1, 2, 3) for facing, mirrored in FRAMES}),
    (BUTTON, "powered"): frozenset(
        {("part_dropper_spills", "south", False)}
        | {("jeb_door", facing, mirrored) for facing, mirrored in FRAMES}),
}

#: A cell's six neighbors.
SIDES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


@functools.lru_cache(maxsize=None)
def records(path: str) -> tuple:
    """Every case of a family fixture as ``scenario.read_cases`` reads it,
    the file read once a module: a test changes no record's ``measures``."""
    return sc.read_cases(path)


def judged(family: str, record):
    """``record``'s judgment from its own trace, made once a process
    (``vendored_judgment``). A record that keeps no trace because it is a
    pass whose copies may differ by chance -- DaylightClock's ``dusk`` and
    ``dawn`` -- is let by (``VendoredJudgment.traced``) with no outcomes, so
    a walk over every record's outcomes passes over it and what it did is
    in its record alone; any other record that keeps none is refused by
    name, never read as one whose traces showed nothing."""
    return vendored_judgment(family, record.rule, record.facing, record.mirrored,
                             record.scenario_name).traced()


def run_records(rule: str) -> list:
    """``itemways.json``'s records of ``rule``, the run or its twin."""
    return [record for record in records(ITEMWAYS) if record.rule == rule]


@functools.lru_cache(maxsize=None)
def taught() -> dict:
    """``{(block, property): frozenset({(rule, facing, mirrored), ...})}``:
    for each play :data:`TAUGHT` names, every passing case of every family
    whose traces, judged again (:func:`judged`), show it changing after the
    wake -- once a process, for each test that reads it."""
    found: dict = {pair: set() for pair in TAUGHT}
    for family in FAMILIES:
        for record in records(os.path.join(MACHINES, f"{family}.json")):
            if record.verdict != "pass":
                continue
            for outcome in judged(family, record).outcomes:
                for pair, cases in found.items():
                    if pair in outcome.played:
                        cases.add((record.rule, record.facing, record.mirrored))
    return {pair: frozenset(cases) for pair, cases in found.items()}


def _beside(cell) -> list:
    return [tuple(c + d for c, d in zip(cell, side)) for side in SIDES]


class ItemRunTests(MachineSceneCase):
    """HopperRun and its twin, as the game ran them in all eight frames and
    as ``itemways.json`` keeps what it did: the run passing, every copy
    holding, its measures; the twin failing, refused by the static check
    too; and neither ticker-ordered."""

    #: Where the twin and the run are laid in a scene: the floor block
    #: under the intake, on the scene's stone, room every way.
    AT = (20, FLOOR, 20)

    def test_the_fixture_reads_as_the_run_and_its_twin_in_eight_frames_each(self):
        """``itemways.json`` through both loaders: twenty-four cases, the
        run, its twin and its cross-run -- the same run on the second
        member of its casing's class, andesite for the sample's stone -- in
        each of the eight frames, each the case the catalog's sample
        compiles now -- the unturned layout its pin, three pins in all, its
        frame's placed, scenario ``carry``, run in 26.4 -- and its verdicts
        one a frame of each pin, none positional, so each covers every
        site: two launches of five repeats, the run's and the cross-run's
        a pass in every frame and the twin's a fail."""
        found = records(ITEMWAYS)
        self.assertEqual(len(found), 24)
        compiled = compiled_cases()
        self.assertEqual(str(RUN.cross()), "minecraft:andesite")
        pins = {"hopper_run": RUN.circuit().layout_digest(),
                "hopper_run_twin": RUN.twin().layout_digest(),
                "hopper_run_cross": HopperRun(casing=RUN.cross()).circuit().layout_digest()}
        self.assertEqual(len(set(pins.values())), 3)
        for rule, pin in pins.items():
            frames = [(record.facing, record.mirrored) for record in found
                      if record.rule == rule]
            self.assertEqual(sorted(frames), sorted(FRAMES), rule)
        for record in found:
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                case = compiled[(record.rule, record.facing, record.mirrored,
                                 record.scenario_name)]
                self.assertEqual(
                    (record.pin, record.placed, record.scenario_name, record.scenario,
                     record.game, record.copies),
                    (pins[record.rule], case.placed, "carry", case.local.digest(),
                     "26.4.1", ONE_A_RUN))
                self.assertFalse(case.positional)
        table = sc.read_verdicts(ITEMWAYS)
        self.assertEqual(sorted(table), sorted(pins.values()))
        for rule, outcome in (("hopper_run", "pass"), ("hopper_run_twin", "fail"),
                              ("hopper_run_cross", "pass")):
            verdicts = table[pins[rule]]
            self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
            for verdict in verdicts:
                with self.subTest(rule=rule, frame=(verdict.facing, verdict.mirrored)):
                    self.assertEqual(
                        (verdict.rule, verdict.family, verdict.outcome,
                         verdict.positional, verdict.classes, verdict.seams,
                         verdict.deterministic, verdict.scenarios, verdict.launches,
                         verdict.repeats, verdict.game, verdict.data_version),
                        (rule, "itemways", outcome, False, proven.ALL_CLASSES,
                         frozenset(), True, ("carry",), pm.LAUNCHES, pm.REPEATS,
                         "26.4.1", 5141))

    def test_the_run_passes_in_every_frame_every_copy_holding(self):
        """64 items in, 64 out: in each of the eight frames every copy of
        the run held -- the 64 put in the intake all in the chest, no hopper
        holding one, every state of the box as it stood at rest -- and
        every copy left one trace, whose wake changed no cell. Its record
        and its trace, judged again, say so alike."""
        found = run_records("hopper_run")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged("itemways", record)
                self.assertEqual(
                    (record.verdict, record.deterministic, record.held,
                     record.wake_changes),
                    ("pass", True, record.copies, 0))
                self.assertEqual(
                    (judgment.verdict, judgment.deterministic, judgment.copies,
                     judgment.held, judgment.wake_changes),
                    ("pass", True, record.copies, record.copies, 0))
                self.assertEqual([outcome.failures for outcome in judgment.outcomes],
                                 [()])

    def test_its_two_measures_are_one_number_each_eight_ticks_an_item_apart(self):
        """The first item in the chest and the sixty-fourth, as each frame's
        trace measured them from the put: one number each across the eight
        frames, since every item passes from hopper to hopper into one that
        holds nothing, which no order of the game's block-entity ticks can
        hasten or delay; the last 504 ticks after the first, 8 for each of
        the 63 after it -- the line's throughput, a hopper waiting
        ``HopperBlockEntity.MOVE_ITEM_SPEED``, 8 ticks, after each item it
        moves; and the first 29 ticks after the put -- the line's latency:
        the intake passes the item on at the first tick after the put, and
        each of the four hoppers after it, empty when it comes, passes it on
        7 ticks later (``tryMoveInItem`` sets an empty receiver's cooldown
        to ``8 - k``, which ``pushItemsTick`` counts down before it acts) --
        so the 64th at 533 (javap 26.3). That arithmetic set HopperRun's
        windows (``tests/test_hopper_run.py``) before the game was asked,
        and HopperRun's docstring states that the game measured the same two
        numbers: here the numbers are the game's, from its traces, and the
        arithmetic is computed from the run's hoppers, so a game that moves
        either number fails here, naming it."""
        firsts, lasts = set(), set()
        for record in run_records("hopper_run"):
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged("itemways", record)
                (outcome,) = judgment.outcomes
                first = outcome.measures["first_in_chest"]
                last = outcome.measures["all_in_chest"]
                self.assertEqual(record.measures,
                                 {"first_in_chest": first, "all_in_chest": last})
                self.assertEqual(judgment.measures, record.measures)
                firsts.add(first)
                lasts.add(last)
        self.assertEqual(len(firsts), 1, sorted(firsts))
        self.assertEqual(len(lasts), 1, sorted(lasts))
        (first,), (last,) = firsts, lasts
        self.assertEqual(last - first, 8 * 63)
        hops = len(HopperRun.HOPPERS) - 1
        self.assertEqual(hops, 4)
        self.assertEqual({"first_in_chest": first, "all_in_chest": last},
                         {"first_in_chest": 1 + (8 - 1) * hops,
                          "all_in_chest": 1 + (8 - 1) * hops + 8 * (64 - 1)})

    def test_the_twin_fails_in_every_frame_holding_in_no_copy(self):
        """The twin, its corner hopper sending west where no container
        stands, failed in each of the eight frames with no copy holding,
        every copy one trace: the chest held none of the 64 when the first
        was due, and the corner hopper held all 64 at the end, piled up
        where the run turns -- the twin failing by its turned corner, as it
        was built to. Its record and its trace, judged again, say so
        alike."""
        found = run_records("hopper_run_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged("itemways", record)
                self.assertEqual((record.verdict, record.held, record.copies),
                                 ("fail", 0, ONE_A_RUN))
                self.assertEqual((judgment.verdict, judgment.held, judgment.copies),
                                 ("fail", 0, ONE_A_RUN))
                for outcome in judgment.outcomes:
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.cell, first.found),
                                     ("first_in_chest", HopperRun.CHEST,
                                      f"holds 0 {CARGO}"))
                    self.assertIn((HopperRun.CORNER, f"holds 64 {CARGO}"),
                                  [(failure.cell, failure.found)
                                   for failure in outcome.failures])

    def test_the_twin_is_refused_statically(self):
        """Over an empty verdict table, written at ``proof="static"``, the
        twin is refused in every frame by the static check of its items
        net -- the chest it should feed unreached, the four hoppers from
        the intake to the corner stranded, and nothing else -- and nothing
        is written: what the game failed in every copy, the static checks
        refuse alone. The run, its corner turned toward the chest, is
        written at the same site on the same checks."""
        table = mock.patch.object(proven, "VERDICTS", {})
        table.start()
        self.addCleanup(table.stop)
        directory, save = self.scene()
        b = Builder(save)
        before = regions(directory)
        drawn = b.rng.getstate()
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                placed = RUN.twin().turned(Frame(self.AT, facing, mirrored=mirrored))
                chest = placed.world_cell(HopperRun.CHEST)
                with self.assertRaises(Refused) as caught:
                    b.machine(placed, proof="static")
                message = str(caught.exception)
                self.assertTrue(message.startswith(
                    f"machine '{placed.name}' would not be wired as its rule says -- "),
                    message)
                self.assertTrue(message.endswith("Nothing was written"), message)
                faults = caught.exception.faults
                self.assertTrue(all(isinstance(fault, Finding) and fault.net == "items"
                                    for fault in faults), faults)
                self.assertEqual(
                    sorted((fault.kind, fault.cell) for fault in faults),
                    sorted([("unreached", chest)]
                           + [("stranded", placed.world_cell(hopper))
                              for hopper in HopperRun.HOPPERS[:4]]))
                (unreached,) = [fault for fault in faults if fault.kind == "unreached"]
                self.assertIn(f"never the chest at {chest}", unreached.reason)
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)
        result = b.machine(RUN.at(*self.AT), proof="static")
        self.assertEqual((result.proof.level, result.written), ("static", 6))

    def test_neither_is_a_layout_ticker_order_decides(self):
        """No container of the run, its twin or its cross-run, in any of the
        eight frames, is acted on by two hoppers, nor is a hopper's own push
        raced by a hopper pulling from it: each hopper is pushed into by the
        one before it alone and drains itself, so every item lands on one
        tick whichever hopper the game ticks first, and the probe ran all
        three outside the bench."""
        compiled = compiled_cases()
        cases = [compiled[(record.rule, record.facing, record.mirrored,
                           record.scenario_name)] for record in records(ITEMWAYS)]
        self.assertEqual(len(cases), 24)
        for case in cases:
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                self.assertIsNone(sc.ticker_ordered(case.layout))


class SorterRunTests(unittest.TestCase):
    """ItemSorter and its twin, as the game ran them in all eight frames and
    as ``sorters.json`` keeps what it did: each sorter passing, every copy
    holding, its measures section 1.3's table; the twin failing; and none
    ticker-ordered."""

    #: Each case id by the pin of the circuit it was compiled from.
    PINS = {**{f"item_sorter_{n}": sorter.circuit().layout_digest()
               for n, sorter in SORTERS_BY_KINDS.items()},
            "item_sorter_1_twin": SORTERS_BY_KINDS[1].twin().layout_digest()}

    def by_rule(self, rule: str) -> list:
        return [record for record in records(SORTERS) if record.rule == rule]

    def test_the_fixture_reads_as_the_three_sorters_and_the_twin_in_eight_frames(self):
        """``sorters.json`` through both loaders: thirty-two cases, the
        sorter of one, two and three kinds and the one-kind twin in each of
        the eight frames, each the case the catalog's sample compiles now --
        the unturned layout its pin, four pins in all, its frame's placed,
        scenario ``sort``, run in 26.4 -- positional, so each ran at every
        class and sixteen seamed residues, two launches of five repeats;
        and its verdicts one a frame of each pin, a pass for every sorter
        and a fail for the twin."""
        found = records(SORTERS)
        self.assertEqual(len(found), 32)
        self.assertEqual(len(set(self.PINS.values())), 4)
        compiled = compiled_cases()
        for rule in self.PINS:
            self.assertEqual(sorted((r.facing, r.mirrored) for r in self.by_rule(rule)),
                             sorted(FRAMES), rule)
        for record in found:
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                case = compiled[(record.rule, record.facing, record.mirrored,
                                 record.scenario_name)]
                self.assertEqual(
                    (record.pin, record.placed, record.scenario_name, record.scenario,
                     record.game, record.copies, case.positional),
                    (self.PINS[record.rule], case.placed, "sort", case.local.digest(),
                     "26.4.1", POSITIONAL_COPIES, True))
        table = sc.read_verdicts(SORTERS)
        self.assertEqual(sorted(table), sorted(self.PINS.values()))
        for rule, pin in self.PINS.items():
            outcome = "fail" if rule.endswith("_twin") else "pass"
            verdicts = table[pin]
            self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
            for verdict in verdicts:
                with self.subTest(rule=rule, frame=(verdict.facing, verdict.mirrored)):
                    self.assertEqual(
                        (verdict.rule, verdict.family, verdict.outcome,
                         verdict.positional, verdict.classes, len(verdict.seams),
                         verdict.deterministic, verdict.scenarios, verdict.launches,
                         verdict.repeats, verdict.game, verdict.data_version),
                        (rule, "sorters", outcome, True, proven.ALL_CLASSES, pm.SEAMS,
                         True, ("sort",), pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141))

    def test_each_sorter_passes_in_every_frame_every_copy_holding(self):
        """Each of the three sorters, in each of the eight frames: every one
        of its 2,720 copies held -- each kind's chest its whole feed and
        nothing else, each filter back at 41 of its kind, each gate holding
        one, the stream empty, the strays in the overflow chest and every
        state as it stood at rest -- and every copy left one trace, whose
        wake changed no cell. Its record and its trace, judged again, say
        so alike."""
        for n in ItemSorter.KINDS:
            found = self.by_rule(f"item_sorter_{n}")
            self.assertEqual(len(found), 8)
            for record in found:
                with self.subTest(kinds=n, frame=(record.facing, record.mirrored)):
                    judgment = judged("sorters", record)
                    self.assertEqual(
                        (record.verdict, record.deterministic, record.held,
                         record.copies, record.wake_changes),
                        ("pass", True, POSITIONAL_COPIES, POSITIONAL_COPIES, 0))
                    self.assertEqual(
                        (judgment.verdict, judgment.deterministic, judgment.copies,
                         judgment.held, judgment.wake_changes),
                        ("pass", True, POSITIONAL_COPIES, POSITIONAL_COPIES, 0))
                    self.assertEqual([outcome.failures for outcome in judgment.outcomes],
                                     [()])

    def test_its_measures_are_section_1_3s_table_in_every_frame(self):
        """Each sorter's measures, as each frame's trace measured them from
        the last put: the row of section 1.3's table for its count of kinds
        (:data:`SORT_TABLE`), every tick of it, in every frame and in that
        tick order -- the lead pushing its k-th item at ``1 + 8 (k - 1)``,
        an item of kind ``i`` landing in its chest ``7 i + 7`` ticks after
        that and a stray in the overflow chest ``7 n`` after
        (``HopperBlockEntity.tryMoveInItem`` and ``MOVE_ITEM_SPEED``, the
        comparator, the repeater and the torch; javap 26.3). The record and
        its trace, judged again, say so alike, and ``ItemSorter.measures``,
        the arithmetic the rule's windows were set by before the game was
        asked, is the same row: so a game that moves any of these ticks
        fails here, naming it. The one ticker order the run showed is the
        one the table is for; the other would put every ``first_<i>`` and
        ``all_<i>`` a tick earlier."""
        for n, sorter in SORTERS_BY_KINDS.items():
            row = SORT_TABLE[n]
            self.assertEqual(list(sorter.measures().items()), list(row), n)
            for record in self.by_rule(f"item_sorter_{n}"):
                with self.subTest(kinds=n, frame=(record.facing, record.mirrored)):
                    judgment = judged("sorters", record)
                    self.assertEqual(record.measures, dict(row))
                    self.assertEqual(judgment.measures, dict(row))
                    (outcome,) = judgment.outcomes
                    self.assertEqual(list(outcome.measures.items()), list(row))

    def test_the_twin_fails_in_every_frame_its_kind_piling_up_and_spilling(self):
        """The twin, every repeater turned round so that no gate unlocks,
        failed in each of the eight frames with no copy holding, every copy
        one trace, its wake changing nothing: first at ``first_0``, its
        chest holding none of its kind when the window closed, and then its
        filter holding 64 of its kind, 23 past the 41 it rests at, and the
        overflow chest 84 of any item -- the 35 strays and the 49 of its kind
        the full filter passed on -- the twin failing by its lock never
        lifting, as it was built to. Its record and its trace, judged
        again, say so alike."""
        sorter = SORTERS_BY_KINDS[1]
        kind = sorter.items[0]
        (chest,), (filter_,) = sorter.chests, sorter.filters
        found = self.by_rule("item_sorter_1_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged("sorters", record)
                self.assertEqual((record.verdict, record.held, record.copies,
                                  record.wake_changes),
                                 ("fail", 0, POSITIONAL_COPIES, 0))
                self.assertEqual((judgment.verdict, judgment.held, judgment.copies),
                                 ("fail", 0, POSITIONAL_COPIES))
                for outcome in judgment.outcomes:
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.cell, first.found),
                                     ("first_0", chest, f"holds 0 {kind}"))
                    seen = [(failure.cell, failure.found) for failure in outcome.failures]
                    self.assertIn((filter_, f"holds 64 {kind}"), seen)
                    self.assertIn((sorter.overflow, "holds 84 of any item"), seen)

    def test_none_is_a_layout_ticker_order_decides(self):
        """None of the thirty-two cases, in any frame, is a layout the order
        the game ticks block entities in decides
        (``scenario.ticker_ordered``): each stream hopper, pushed into by
        the hopper before it and pulled from by the filter under it, is a
        tap, that function's word for a hopper two act on where the order
        decides when an item moves and never where it goes, and the probe
        ran every one outside the bench."""
        compiled = compiled_cases()
        cases = [compiled[(record.rule, record.facing, record.mirrored,
                           record.scenario_name)] for record in records(SORTERS)]
        self.assertEqual(len(cases), 32)
        for case in cases:
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                self.assertIsNone(sc.ticker_ordered(case.layout))


class ItemRigTests(unittest.TestCase):
    """The nine rigs of a hopper's pull and its lock, a comparator reading a
    chest one stone short of each of three levels, and a dropper's spill,
    as ``parts.json`` keeps what the game did with each; and every part
    rig's layout, none ticker-ordered."""

    def nine(self) -> dict:
        found = {record.rule: record for record in records(PARTS)
                 if record.rule in NINE}
        self.assertEqual(sorted(found), sorted(NINE))
        return found

    def test_each_rig_held_in_every_copy_and_each_twin_in_none(self):
        """Each of the nine: a rig held in every copy and a twin in none,
        every copy of each one trace, its wake changing nothing -- its
        record and its trace, judged again, alike. The fills hold dust, so
        each ran at every hash class and sixteen seamed residues; the rest
        a copy an execution."""
        for rule, record in sorted(self.nine().items()):
            with self.subTest(rule=rule):
                judgment = judged("parts", record)
                rig = not rule.endswith("_twin")
                held = record.copies if rig else 0
                self.assertEqual(
                    (record.verdict, record.held, record.deterministic,
                     record.wake_changes),
                    ("pass" if rig else "fail", held, True, 0))
                self.assertEqual(
                    (judgment.verdict, judgment.copies, judgment.held,
                     judgment.wake_changes),
                    (record.verdict, record.copies, held, 0))
                fill = rule.startswith("part_comparator_fill_")
                self.assertEqual(judgment.case.positional, fill)
                self.assertEqual(record.copies, ONE_A_RUN * (256 + pm.SEAMS)
                                 if fill else ONE_A_RUN)

    def test_their_measures_are_the_ticks_the_game_took(self):
        """In every copy: the hopper took the item put in the chest above it
        at its next tick, 1 (``HopperBlockEntity.suckInItems``, javap 26.3);
        the locked hopper was unlocked as the lever was thrown back, 0, and
        drained into the chest below at its next tick, 1
        (``HopperBlock.checkPoweredState``); each fill's dust rose 2 ticks
        after the stone went in (``ComparatorBlock.getDelay``); and the
        dropped stone lay in the box 4 ticks after the press, the dispense
        4 ticks after its rising edge (``DispenserBlock.neighborChanged``),
        spawned 0.7 from the dropper's center, inside the box already
        (``DispenserBlock.getDispensePosition``). A twin measured nothing.
        The record and every trace it keeps say so alike."""
        for rule, record in sorted(self.nine().items()):
            with self.subTest(rule=rule):
                judgment = judged("parts", record)
                self.assertEqual(record.measures, NINE[rule])
                self.assertEqual([dict(outcome.measures) for outcome in judgment.outcomes],
                                 [NINE[rule]] * len(judgment.outcomes))

    def test_each_fill_held_the_levels_the_games_arithmetic_gives(self):
        """Each fill rig expects its dust at the level a chest one stone
        short reads before the put and at the next level after it --
        (1, 2), (7, 8) and (14, 15) -- and the game held both in every copy
        (above): the levels its declared output and its measure were
        written to are the game's."""
        compiled = compiled_cases()
        for rule, levels in sorted(FILL_LEVELS.items()):
            with self.subTest(rule=rule):
                case = compiled[(rule, "south", False, "rig")]
                expects = [step for step in case.local.steps if isinstance(step, Expect)]
                self.assertEqual(tuple(step.props["power"] for step in expects), levels)
                self.assertEqual([step.name for step in expects], [None, "raised"])
                record = self.nine()[rule]
                self.assertEqual((record.verdict, record.held), ("pass", record.copies))

    def test_the_spill_may_differ_by_chance_and_left_one_trace(self):
        """A dropper facing no container spawns what it fires with a motion
        the level's random draws, so the spill rig is judged on its
        assertions alone, where a dropper firing into a chest is held to one
        trace; it came out one trace all the same, its stone lying in the
        box within the 40 ticks it was given in every copy."""
        compiled = compiled_cases()
        for rule in ("part_dropper_spills", "part_dropper_spills_twin"):
            self.assertFalse(pm.deterministic_required(compiled[(rule, "south", False, "rig")]))
        self.assertTrue(pm.deterministic_required(
            compiled[("part_dropper_firing_east", "south", False, "rig")]))
        record = self.nine()["part_dropper_spills"]
        judgment = judged("parts", record)
        self.assertTrue(record.deterministic)
        for outcome in judgment.outcomes:
            self.assertLessEqual(outcome.measures["spilled"], 40)

    def test_each_twin_fails_where_it_was_built_to(self):
        """The puller's twin, its chest beside the hopper, failed at
        ``pulled``, the hopper holding none; the locked hopper's twin,
        written unlocked, at its wake, the chest below holding the item that
        left the hopper while the rig was woken; the spill's twin, firing
        west, at ``spilled``, none of it lying in the box -- each in every
        copy, as its first failure."""
        expected = {
            "part_hopper_pulls_twin": ("pulled", "assertion", (0, 0, 0),
                                       f"holds 0 {HELD}"),
            "part_hopper_locked_twin": ("expect #2", "unchanged", (0, -1, 0), None),
            "part_dropper_spills_twin": ("spilled", "assertion", (1, 0, -2),
                                         f"0 {HELD} lying loose"),
        }
        for rule, (step, kind, cell, found) in sorted(expected.items()):
            with self.subTest(rule=rule):
                judgment = judged("parts", self.nine()[rule])
                for outcome in judgment.outcomes:
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.kind, first.cell),
                                     (step, kind, cell))
                    if found is not None:
                        self.assertEqual(first.found, found)
                    else:
                        self.assertIn(HELD, first.found)

    def test_no_part_rig_is_a_layout_ticker_order_decides(self):
        """Every part rig's layout, the 92 that hold or carry items among
        them: no container two hoppers act on, and no hopper whose own push
        a puller races, so the probe ran each outside the bench. Rigs among
        them do hold a hopper and a container."""
        compiled = compiled_cases()
        cases = [compiled[(rig.id, "south", False, "rig")] for rig in rigs.cases()]
        self.assertEqual(len(cases), 146)
        with_hoppers = 0
        for case in cases:
            with self.subTest(rule=case.rule):
                self.assertIsNone(sc.ticker_ordered(case.layout))
            names = {state.name for state in sc.layout_cells(case.layout).values()}
            with_hoppers += {"minecraft:hopper", "minecraft:chest"} <= names
        self.assertGreater(with_hoppers, 0)


class RaceTests(unittest.TestCase):
    """``bench.ticker_race``: two locked hoppers pushing, once both are
    unlocked in one tick, into the one slot a hopper between them has free,
    as ``bench.json`` keeps what the game did in each of the eight frames."""

    def races(self) -> list:
        found = [record for record in records(BENCH) if record.rule == "bench.ticker_race"]
        self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
        return found

    def test_the_race_passes_in_every_frame_every_copy_holding(self):
        """In each of the eight frames every copy held, one trace, its wake
        changing nothing, so the race stood at rest, block entities and all,
        until the levers were thrown -- its record and its trace alike, and
        the shipped table's verdict a pass at every frame."""
        for record in self.races():
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged("bench", record)
                self.assertEqual(
                    (record.verdict, record.deterministic, record.held,
                     record.wake_changes),
                    ("pass", True, record.copies, 0))
                self.assertEqual(
                    (judgment.verdict, judgment.held, judgment.wake_changes),
                    ("pass", record.copies, 0))
                verdict = sc.verdict_for(record.pin, record.facing, record.mirrored)
                self.assertEqual(verdict.outcome, "pass")

    def test_every_copy_took_the_item_the_structure_places_first(self):
        """In each frame, every copy's middle hopper took into its last slot
        the item of the side hopper first in y, then x, then z of the turned
        layout -- the stone hopper's facing south, west, north mirrored and
        east mirrored, the dirt one's in the other four -- read off the
        trace's ``after`` snapshot, which is what ``predict_ticker`` names
        too. The two stand apart along one axis alone in every frame, so the
        race bears out that the one lower along it ticks first; that the
        structure sorts x before z is the bytecode's alone."""
        compiled = compiled_cases()
        for record in self.races():
            frame = (record.facing, record.mirrored)
            with self.subTest(frame=frame):
                case = compiled[(record.rule, record.facing, record.mirrored,
                                 record.scenario_name)]
                judgment = judged("bench", record)
                winners = [pm.ticker_winner(judgment.traces[group.trace], case)
                           for group in judgment.groups]
                self.assertEqual(winners, [RACE_WINNERS[frame]] * len(judgment.groups))
                self.assertEqual(pm.predict_ticker(case), RACE_WINNERS[frame])


class PlayTests(unittest.TestCase):
    """What phase 2's item cases taught the play table -- an entry each for
    a hopper, a dropper and a stone button, each exactly the one property
    of its block that is not the build (``scenario.NEVER_PLAY``) and each
    taught by the passing cases whose traces show it, the hopper's since
    by group 1's hopper clock too -- and what the writer takes for play by
    them."""

    def assertTaught(self, block: str, prop: str) -> None:
        """The shipped table's entry for ``block`` is exactly ``prop``, the
        one property the game's registry gives the block that is not the
        build, and the passing cases whose traces, judged again, show it
        changing after the wake are the ones :data:`TAUGHT` names."""
        self.assertEqual(proven.PLAYED.get(block), frozenset({prop}))
        self.assertEqual(set(properties_of(block)) - sc.NEVER_PLAY, {prop})
        self.assertEqual(taught()[(block, prop)], TAUGHT[(block, prop)])

    def test_the_lock_the_race_and_the_spill_teach_the_hopper_and_the_dropper(self):
        """The shipped play table's entry for a hopper is exactly its
        ``enabled`` and its entry for a dropper exactly its ``triggered``:
        play, never a fault, where a machine's hopper is locked and
        unlocked, or its dropper fired. Of every passing case of every
        family, judged again from its trace, the lock rig, and the two
        races and the hopper clock's two samples in every frame, show a
        hopper's ``enabled`` changing after the wake, and the spill rig and
        the dropper elevator's three samples in every frame a dropper's
        ``triggered``; no other case shows either."""
        for block, prop in (("minecraft:hopper", "enabled"),
                            ("minecraft:dropper", "triggered")):
            with self.subTest(block=block):
                self.assertTaught(block, prop)

    def test_the_spill_rigs_press_teaches_a_stone_buttons_powered(self):
        """The shipped play table's entry for a stone button is exactly its
        ``powered``, and the spill rig is the one part rig whose traces
        show it (the Jeb door, which presses a stone button by each side,
        shows it too, in every frame: :data:`TAUGHT`). The rig's trace
        finds the button on its dropper up at the press, and down in the
        rig's last snapshot of its whole box, taken as its stone lies loose
        4 ticks later, inside the 20 ticks a stone button
        stays down (``ButtonBlock.press``, javap 26.3) -- the twin's last
        snapshot, taken as the 40 ticks its stone was given run out, finds
        the button up again. The button rigs press the same button and
        watch only their lamps. That entry alone makes the writer's
        ``played`` -- what ``Builder.machine``, ``finish()`` and ``verify``
        take for play in a machine at work -- name a stone button's
        ``powered``, so a stone button standing pressed there is play,
        never a fault; without it, ``played`` names nothing of the
        button."""
        self.assertTaught(BUTTON, "powered")
        rig = next(each for each in rigs.cases() if each.id == "part_dropper_spills")
        (button,) = [part.at for part in rig.circuit.parts if part.kind == "button"]
        spills = {record.rule: record for record in records(PARTS)
                  if record.rule in ("part_dropper_spills", "part_dropper_spills_twin")}
        self.assertEqual(sorted(spills), ["part_dropper_spills", "part_dropper_spills_twin"])
        for rule, gap in (("part_dropper_spills", NINE["part_dropper_spills"]["spilled"]),
                          ("part_dropper_spills_twin", 40)):
            with self.subTest(rule=rule):
                judgment = judged("parts", spills[rule])
                case = judgment.case
                size = pm._structure_size(case)
                for group in judgment.groups:
                    trace = judgment.traces[group.trace]
                    (event,) = [step for step in trace["events"] if step[1] == "press"]
                    pressed, _, press = event
                    at = tuple(press["at"])
                    self.assertEqual((pm.local_cell(case, at), press["found"]),
                                     (button, BUTTON_UP))
                    after = trace["snapshots"]["after"]
                    states = {cell: state for _, _, cell, state
                              in pm._snapshot_observations(after, size, 0)}
                    waited = after["tick"] - pressed
                    self.assertEqual(waited, gap)
                    self.assertEqual(states[at], BUTTON_DOWN if waited < STAYS_PRESSED
                                     else BUTTON_UP)
        self.assertEqual(played(BUTTON), frozenset({"powered"}))
        with mock.patch.object(proven, "PLAYED", {}):
            self.assertEqual(played(BUTTON), frozenset())


# -- the static model against the game's wakes --------------------------------


def _allowed_unjudged(rig) -> set:
    """The local cells of ``rig`` the model may leave unjudged where the
    game moved them: each comparator of a frame rig, which reads an item
    frame -- an entity standing where the game looks for one, which the
    model answers as unknown -- and each furnace holding both something in
    its input slot and fuel, whose block entity's ticker lights it, which
    the model does not follow."""
    allowed = set()
    for part in rig.circuit.parts:
        if part.kind == "comparator" and rig.part == "frame":
            allowed.add(part.at)
        if part.kind == "furnace" and part.contents is not None:
            if {0, 1} <= {slot for slot, _ in part.contents.items}:
                allowed.add(part.at)
    return allowed


@functools.lru_cache(maxsize=None)
def reading(rule: str) -> tuple:
    """``(rig, case, report, judgment, comparison)`` for the part rig
    ``rule``, once a process: the case the code compiles now, the static
    model's reading of its layout over the box alone
    (``bench_machine.model_reading``), the game's judgment of it from its
    vendored traces, a record that keeps none refused by name, and
    ``bench_machine.compare`` of the two."""
    rig = next(each for each in rigs.cases() if each.id == rule)
    case = compiled_cases()[(rule, "south", False, "rig")]
    report = bm.model_reading(bm.at_layout(rig.circuit, "south", False))
    judgment = vendored_judgment("parts", rule, "south", False, "rig").traced()
    return rig, case, report, judgment, bm.compare(report, judgment, case)


def wake_moved(case, judgment) -> set:
    """The local cells any first wake of ``judgment``'s traces moved."""
    moved = set()
    for group in judgment.groups:
        moves = bm.wake_moves(judgment.traces[group.trace]) or {}
        moved |= {tuple(pm.local_cell(case, cell)) for cell in moves}
    return moved


class RigReadingTests(unittest.TestCase):
    """The static model's reading of every part rig over the box alone,
    against what the game's first wake did with it in every trace
    ``parts.json`` keeps, through ``tools/bench_machine.py``'s ``compare``:
    no disagreement, a cell left unjudged only where the model says it
    cannot judge one, a cell set aside only beside a move the model saw
    coming or left unjudged, and the hopper rigs' items nets reached
    exactly where the game carried the item."""

    def every(self) -> list:
        """:func:`reading` of every part rig: the 146 of ``rigs.cases()``,
        each a case ``parts.json`` records and no record left over -- the
        rules either side holds that the other does not, named."""
        found = [reading(rig.id) for rig in rigs.cases()]
        self.assertEqual(len(found), 146)
        self.assertEqual({rig.id for rig, *_ in found}
                         ^ {record.rule for record in records(PARTS)}, set())
        return found

    def test_no_cell_where_the_model_and_the_game_disagree(self):
        """In every part rig, no cell the model says its next update changes
        stood through the game's wake with nothing beside it moving, and no
        cell it judges at rest did the game move with nothing beside it
        moving; and in every rig the game passed, each cell the model
        judges stood, as the model said, and nothing was set aside."""
        for rig, case, report, judgment, comparison in self.every():
            with self.subTest(rule=rig.id):
                self.assertEqual(comparison.disagreements, (), comparison.text())
                if judgment.verdict == "pass":
                    self.assertGreater(comparison.compared, 0)
                    self.assertEqual(
                        (comparison.agree, comparison.not_judged,
                         comparison.not_compared),
                        (comparison.compared, (), ()), comparison.text())

    def test_a_moved_cell_is_left_unjudged_only_at_a_framed_comparator_or_a_loaded_furnace(self):
        """A cell the game moved that the model does not judge is a
        comparator of a frame rig, which reads an item frame, or a furnace
        holding fuel and raw iron both, and nowhere else; and the twin
        holding both is just that: its furnace, which the model leaves
        unjudged for what its block entity's ticker burns, the game lit in
        the wake."""
        for rig, case, report, judgment, comparison in self.every():
            with self.subTest(rule=rig.id):
                left = {cell for cell, _ in comparison.not_judged}
                self.assertLessEqual(left, _allowed_unjudged(rig), comparison.text())
        rig, case, report, judgment, comparison = reading("part_furnace_rests_twin")
        self.assertEqual([cell for cell, _ in comparison.not_judged], [(0, 0, 0)])
        (unjudged,) = report.unjudged
        self.assertEqual(comparison.not_judged, (((0, 0, 0), unjudged.reason),))
        self.assertEqual(wake_moved(case, judgment), {(0, 0, 0)})
        (group,) = judgment.groups
        (was, now, _), = bm.wake_moves(judgment.traces[group.trace]).values()
        self.assertEqual((was, now), ("minecraft:furnace[facing=north,lit=false]",
                                      "minecraft:furnace[facing=north,lit=true]"))
        for held in ("fuel", "input"):
            rig, case, report, judgment, comparison = reading(f"part_furnace_rests_{held}")
            self.assertEqual((comparison.compared, comparison.agree), (1, 1))

    def test_a_cell_is_set_aside_only_beside_a_move_the_model_saw_or_left_unjudged(self):
        """A cell the comparison sets aside, a disagreement whose neighbor
        moved in the wake, stands beside a moved cell the model said would
        change or does not judge: never beside one alone that it judged at
        rest, which would hide a disagreement in a pair. And the model saw
        moves coming: the lamp twin's lamp, written lit with nothing
        powering it, and the chest's and the barrel's twins' comparators,
        reading an empty container at the output one item gives, are the
        cells the model said change, and the cells the game moved."""
        for rig, case, report, judgment, comparison in self.every():
            with self.subTest(rule=rig.id):
                moved = wake_moved(case, judgment)
                faulted = {tuple(pm.local_cell(case, fault.cell))
                           for fault in report.faults}
                left = {cell for cell, _ in comparison.not_judged}
                for cell, why in comparison.not_compared:
                    explained = [near for near in _beside(cell)
                                 if near in moved and (near in faulted or near in left)]
                    self.assertTrue(explained, f"{cell}: {why}")
        for rule, cell in (("part_lamp_twin", (0, 0, 0)), ("part_chest_twin", (1, 0, 0)),
                           ("part_barrel_twin", (1, 0, 0))):
            with self.subTest(rule=rule):
                rig, case, report, judgment, comparison = reading(rule)
                faulted = {tuple(pm.local_cell(case, fault.cell))
                           for fault in report.faults}
                self.assertEqual(faulted, {cell})
                self.assertIn(cell, wake_moved(case, judgment))

    def test_each_hopper_rigs_items_net_is_reached_where_the_game_carried_its_item(self):
        """The ten hopper rigs, a hopper sending into the chest on each of
        five sides and each twin facing away, declare the items net from
        the hopper to that chest, and no other rig declares one. Over the
        box alone, the model's item routes reach the chest, and find
        nothing else, exactly where the game carried the item put in the
        hopper into it in every copy; where the game failed the twin, the
        chest is unreached."""
        verdicts = {record.rule: record.verdict for record in records(PARTS)}
        netted = 0
        for rig, case, report, judgment, comparison in self.every():
            nets = [net for net in rig.circuit.nets if net.kind == "items"]
            if not nets:
                continue
            netted += 1
            with self.subTest(rule=rig.id):
                self.assertTrue(rig.id.startswith("part_hopper_into_"), rig.id)
                self.assertEqual(judgment.verdict, verdicts[rig.id])
                placed = bm.at_layout(rig.circuit, "south", False)
                view, cells = bm._view_of(placed)
                found = redstone.unreached_items(
                    view, [(net.name, net.sources, net.sinks)
                           for net in placed.world_nets() if net.kind == "items"],
                    cells=list(cells))
                (net,) = nets
                sink = placed.world_cell(net.sinks[0])
                unreached = [each.cell for each in found if each.kind == "unreached"]
                if verdicts[rig.id] == "pass":
                    self.assertEqual(judgment.held, judgment.copies)
                    self.assertEqual(found, [])
                else:
                    self.assertEqual(judgment.held, 0)
                    self.assertEqual(unreached, [sink])
        self.assertEqual(netted, 10)


#: The third group's item machines' families, and how many records each
#: holds.
GROUP3_FAMILIES = {"smelters": 32, "canes": 48, "gourds": 56}


class SmelterAndFarmTests(unittest.TestCase):
    """The third group's item machines -- the smelter, whose furnaces three
    hoppers act on, and the farms, whose hoppers pick up what is cut -- as
    their fixtures keep what the game did with them."""

    def test_none_is_a_layout_ticker_order_decides(self):
        """None of the 136 cases of ``smelters``, ``canes`` and ``gourds``,
        in any frame, is a layout the order the game ticks block entities
        in decides (``scenario.ticker_ordered``): each furnace has at most
        one hopper over it pushing down, one beside it pushing in and one
        under it pulling, each reaching slots no other does, which moves
        the tick an item moves on and never where it goes; and each farm's
        hoppers are one line into one chest. So the probe ran every one
        outside the bench, as the records show."""
        compiled = compiled_cases()
        counted = {}
        for family, count in GROUP3_FAMILIES.items():
            found = records(os.path.join(MACHINES, f"{family}.json"))
            counted[family] = len(found)
            for record in found:
                case = compiled[(record.rule, record.facing, record.mirrored,
                                 record.scenario_name)]
                with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored),
                                  scenario=case.local.name):
                    self.assertEqual(case.family, family)
                    self.assertIsNone(sc.ticker_ordered(case.layout))
        self.assertEqual(counted, GROUP3_FAMILIES)

    def test_none_of_them_taught_the_hopper_the_dropper_or_the_button(self):
        """Of every passing case of the three families whose traces, judged
        again, show what changed after the wake -- the smelter's three
        counts in every frame -- none is among the cases the play table's
        hopper, dropper and button entries were taught by: the smelter's
        hoppers are never locked and nothing of it is pressed. Every
        passing farm record keeps no trace and is let by, judged of
        nothing."""
        names = {record.rule for family in GROUP3_FAMILIES
                 for record in records(os.path.join(MACHINES, f"{family}.json"))}
        for cases in taught().values():
            self.assertFalse({rule for rule, _, _ in cases} & names)
        traced = 0
        for family in GROUP3_FAMILIES:
            for record in records(os.path.join(MACHINES, f"{family}.json")):
                if record.verdict != "pass":
                    continue
                with self.subTest(family=family, rule=record.rule,
                                  frame=(record.facing, record.mirrored),
                                  scenario=record.scenario_name):
                    outcomes = judged(family, record).outcomes
                    if family == "smelters":
                        self.assertEqual(len(outcomes), 1)
                        traced += 1
                    else:
                        self.assertEqual(outcomes, ())
                    for outcome in outcomes:
                        self.assertEqual(outcome.played, frozenset())
        self.assertEqual(traced, 24)


if __name__ == "__main__":
    unittest.main()
