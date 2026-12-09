"""JebDoor: the catalog's "vault and Jeb doors, repeater cascade" for its
Jeb half, a flush 2x2 door across a passage two high
(``craft/build/machines/flush.py``).

* ``RuleTests`` hold the rule as a value: the 85 cells of the design's
  table, pinned by the layout digest the development run of 2026-12-03
  ran, its twin differing in the low west piston alone, its ports, net,
  volume, strokes and casing roles, the ``clear`` list as computed, what
  it refuses as it is made, its arithmetic, and the scenario the game is
  asked, step for step.
* ``FrameTests`` hold its eight turns: eight layouts, one rule.
* ``SignalTests`` hold the layout to the static signal model: at rest, a
  press carried to the bulb, and the bulb lit powering every piston.
* ``MotionTests`` hold the motion check over it and its twin, and
  ``JebDoor.passage`` over the stone scene, whole and broken.
* ``WriterTests`` hold ``Builder.machine`` over it: written at ``run``
  under a verdict table made here (``Builder(verdicts=)``), set into the
  ground with ``dig=True``, in all eight frames; refused at
  ``proof="static"``; and its twin refused by check 13 whatever a table
  says.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_hidden_door.py`` does, so a run of the game
that vendors the ``jebs`` family moves nothing here.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import flush, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Stroke,
)
from heaton_voxel.craft.build.machines.flush import JebDoor  # noqa: E402
from heaton_voxel.craft.build.machines.hidden import HiddenDoor  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Press,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Wait,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

AIR = "minecraft:air"
STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
DIRT = "minecraft:dirt"
WIRE = "minecraft:redstone_wire"
BULB_UNLIT = "minecraft:waxed_copper_bulb[lit=false,powered=false]"
BUTTON = "minecraft:stone_button[face=wall,facing=east,powered=false]"
STICKY_UP = "minecraft:sticky_piston[extended=false,facing=up]"
PLAIN_UP = "minecraft:piston[extended=false,facing=up]"
STICKY_DOWN = "minecraft:sticky_piston[extended=false,facing=down]"
REPEATER = ("minecraft:repeater[delay=1,facing=north,locked=false,"
            "powered=false]")
COMPARATORS_TEXT = {
    (-4, 1, -1): "minecraft:comparator[facing=south,mode=compare,"
                 "powered=false]",
    (-4, 1, 1): "minecraft:comparator[facing=north,mode=compare,"
                "powered=false]"}

#: The named cells, local (across, up, out), designed facing south.
DOORWAY = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
PISTONS = {"low_west": (0, -2, 0), "low_east": (1, -2, 0),
           "high_west": (0, 3, 0), "high_east": (1, 3, 0)}
HOMES = {"low_west": (0, -1, 0), "low_east": (1, -1, 0),
         "high_west": (0, 2, 0), "high_east": (1, 2, 0)}
SHUT = {"low_west": (0, 0, 0), "low_east": (1, 0, 0),
        "high_west": (0, 1, 0), "high_east": (1, 1, 0)}
BUTTONS = {"near": (0, 1, -1), "far": (0, 1, 1)}
MOUNTS = {"near": (-1, 1, -1), "far": (-1, 1, 1)}
BULB = (-4, 1, 0)
REPEATERS = ((0, -2, -1), (1, -2, -1))
LINE = ((-2, 1, -1), (-2, 1, 0), (-2, 1, 1), (-3, 1, 0))
DOWN = ((-4, 1, -2), (-3, 0, -2), (-2, -1, -2), (-1, -2, -2), (0, -2, -2),
        (1, -2, -2))
UP = ((-4, 1, 2), (-3, 2, 2), (-2, 3, 2), (-1, 4, 2), (-1, 4, 1),
      (-1, 4, 0), (0, 4, 0), (1, 4, 0))
CLEAR = ((-3, 1, -2), (-2, 0, -2), (-1, -1, -2), (-4, 2, 2), (-3, 3, 2),
         (-2, 4, 2))
NEAR, FAR = (0, -1, -2), (0, -1, 2)

#: The courses: the floor and the ceiling, less the leaves' homes, and the
#: two walls.
COURSES = tuple(
    (across, up, out) for across in range(-1, 3) for up in (-1, 2)
    for out in (-1, 0, 1)
    if (across, up, out) not in HOMES.values()) + tuple(
    (across, up, out) for across in (-1, 2) for up in (0, 1)
    for out in (-1, 0, 1))
#: The casing under every dust, comparator and repeater, but the two dust
#: on the pistons.
UNDER = tuple(
    (across, up - 1, out)
    for across, up, out in LINE + DOWN + UP + tuple(COMPARATORS_TEXT)
    + REPEATERS
    if (across, up - 1, out) not in PISTONS.values())

#: What the game ran: the layout digests of the development run of
#: 2026-12-03 (``probe_machines.py`` through a scratch driver, ``--quick``,
#: writing nothing), which held the door in all eight frames and failed
#: its twin in every one. A change to either is a layout the game has not
#: run.
LAYOUT_DIGEST = ("d4192761c4152395f80458e30db689f9"
                 "c428f85087a9d9494368f507585f3c6f")
TWIN_DIGEST = ("de1f03c4913db2ebc750c9b09e33796f"
               "ad8026e8768a92799ca08e7051451ef2")
#: That run's ``toggle`` for smooth stone leaves (``Scenario.digest``).
TOGGLE_DIGEST = ("d58754444bfdcf85404f49f70bd8a1d0"
                 "9b17ad9f27ee09535d94170cea39ba86")


def local_cells(leaf: str = SMOOTH, casing: str = STONE,
                low_west: str = STICKY_UP) -> dict:
    """The 85 local cells of the design's table, as state text."""
    cells = dict.fromkeys(COURSES + UNDER, casing)
    for name, piston in PISTONS.items():
        cells[piston] = (low_west if name == "low_west"
                         else STICKY_UP if name.startswith("low")
                         else STICKY_DOWN)
        cells[HOMES[name]] = leaf
    cells.update(dict.fromkeys(BUTTONS.values(), BUTTON))
    cells.update(dict.fromkeys(REPEATERS, REPEATER))
    cells.update(COMPARATORS_TEXT)
    cells[BULB] = BULB_UNLIT
    return cells


def toggle(leaf: str = SMOOTH) -> Scenario:
    """The door's one scenario, written out again by hand, step for
    step."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Press((0, 1, -1)), Wait(3), Snapshot("mid"),
        Expect((0, 1, 0), block=leaf, within=12),
        Expect((1, 1, 0), block=leaf, within=12),
        Expect((0, 0, 0), block=leaf, within=12, name="shut"),
        Expect((1, 0, 0), block=leaf, within=12),
        Still(timeout=40),
        Expect((0, -2, 0), {"extended": "true"}),
        Expect((1, -2, 0), {"extended": "true"}),
        Expect((0, 3, 0), {"extended": "true"}),
        Expect((1, 3, 0), {"extended": "true"}),
        Snapshot("shut"),
        Press((0, 1, 1)),
        Expect((0, 1, 0), block=AIR, within=12),
        Expect((1, 1, 0), block=AIR, within=12),
        Expect((0, 0, 0), block=AIR, within=12, name="opened"),
        Expect((1, 0, 0), block=AIR, within=12),
        Expect((0, -1, 0), block=leaf, within=12, name="home"),
        Still(timeout=40),
        Expect((0, -1, 0), block=leaf), Expect((1, -1, 0), block=leaf),
        Expect((0, 2, 0), block=leaf), Expect((1, 2, 0), block=leaf),
        Unchanged("rest", name="restored"), Snapshot("back"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=(-41, 70, 12)) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def door(casing=STONE, leaf=SMOOTH) -> JebDoor:
    return JebDoor(casing=casing, leaf=leaf)


DOOR = door()


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def refused(self, words: str, error=NBTError, **given):
        """Assert ``JebDoor(**given)`` raises ``error`` in exactly
        ``words``."""
        given.setdefault("casing", STONE)
        given.setdefault("leaf", SMOOTH)
        with self.assertRaises(error) as caught:
            JebDoor(**given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_the_door_lays_the_85_cells_of_its_table(self):
        made = DOOR.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "jeb door")
        self.assertEqual(len(made), 85)
        self.assertEqual((len(COURSES), len(UNDER)), (32, 20))
        found = {cell: str(state) for cell, state in made.blocks.items()
                 if state.name != WIRE}
        self.assertSequencesEqual(sorted(found.items()),
                                  sorted(local_cells().items()))
        self.assertEqual(sorted(cell for cell, state in made.blocks.items()
                                if state.name == WIRE),
                         sorted(LINE + DOWN + UP))
        self.assertEqual(dict(made.occupants), {})

    def test_its_layout_is_the_one_the_development_run_ran(self):
        self.assertEqual(DOOR.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(DOOR.twin().layout_digest(), TWIN_DIGEST)

    def test_its_twin_differs_in_the_low_west_piston_alone(self):
        door_cells = dict(DOOR.circuit().blocks)
        twin_cells = dict(DOOR.twin().blocks)
        self.assertEqual(DOOR.twin().name, "jeb door, a piston not sticky")
        self.assertEqual(
            {cell for cell in door_cells
             if door_cells[cell] != twin_cells[cell]},
            {PISTONS["low_west"]})
        self.assertEqual(str(twin_cells[PISTONS["low_west"]]), PLAIN_UP)
        self.assertEqual(DOOR.twin().strokes, DOOR.circuit().strokes)

    def test_its_ports_net_volume_strokes_and_casing_roles(self):
        made = DOOR.circuit()
        self.assertEqual(dict(made.ports), {
            "near": Port("near", BUTTONS["near"], "east", "hand", NEAR),
            "far": Port("far", BUTTONS["far"], "east", "hand", FAR)})
        self.assertEqual(made.nets, (Net(
            "switch", (BUTTONS["near"], BUTTONS["far"]),
            tuple(sorted(PISTONS.values())), None, "signal"),))
        volume = dict.fromkeys(DOORWAY, "sweep")
        for across, up, _ in DOORWAY:
            for out in (-1, 1):
                if (across, up, out) not in BUTTONS.values():
                    volume[(across, up, out)] = "access"
        volume.update(dict.fromkeys(CLEAR, "clear"))
        self.assertEqual(dict(made.volume), volume)
        self.assertEqual(made.strokes, tuple(
            Stroke(name, piston, (HOMES[name],), True)
            for name, piston in sorted(PISTONS.items())))
        self.assertEqual(dict(made.roles), {
            **dict.fromkeys(COURSES, "course"),
            **dict.fromkeys(UNDER, "line"),
            **dict.fromkeys(HOMES.values(), "leaf")})
        self.assertEqual(dict(JebDoor.PISTONS), PISTONS)
        self.assertEqual(dict(JebDoor.HOMES), HOMES)
        self.assertEqual(dict(JebDoor.SHUT), SHUT)

    def test_the_clear_list_is_the_computed_cuts(self):
        """Stone stood in each empty cell of the box grown by one, each
        dust's shape read again: the cells that change one are the six
        over the steps of the two dust stairs, and they are the clear
        list."""
        blocks = dict(DOOR.circuit().blocks)
        dust = [cell for cell, state in blocks.items() if state.name == WIRE]
        base = PlanView.of(blocks)
        shapes = {cell: redstone._shaped(base, cell, blocks[cell])
                  for cell in dust}
        stone = BlockState(STONE)
        low = [min(cell[i] for cell in blocks) - 1 for i in range(3)]
        high = [max(cell[i] for cell in blocks) + 1 for i in range(3)]
        cuts = []
        for x in range(low[0], high[0] + 1):
            for y in range(low[1], high[1] + 1):
                for z in range(low[2], high[2] + 1):
                    cell = (x, y, z)
                    if cell in blocks:
                        continue
                    view = PlanView.of({**blocks, cell: stone})
                    if any(max(abs(a - b) for a, b in zip(cell, wire)) <= 1
                           and redstone._shaped(view, wire, blocks[wire])
                           != shapes[wire] for wire in dust):
                        cuts.append(cell)
        self.assertEqual(sorted(cuts), sorted(CLEAR))
        self.assertEqual(JebDoor.CLEAR, CLEAR)

    # -- what it takes and refuses -------------------------------------------

    def test_a_casing_that_does_not_conduct_is_refused(self):
        self.refused("JebDoor refuses casing=minecraft:glass: it carries no "
                     "signal, and each button's power must pass through the "
                     "wall block it hangs on to the dust beside it",
                     casing="minecraft:glass")

    def test_a_casing_that_cannot_play_the_line_is_refused(self):
        self.refused("JebDoor refuses casing=minecraft:sand: it falls where "
                     "nothing holds it up", casing="minecraft:sand")

    def test_a_leaf_whose_top_is_not_full_is_refused(self):
        self.refused("JebDoor refuses leaf=minecraft:smooth_stone_slab"
                     "[type=bottom,waterlogged=false]: a walker crosses the "
                     "low leaves, flush in the passage's floor at rest: its "
                     "top is not full", leaf="minecraft:smooth_stone_slab")

    def test_a_leaf_a_piston_does_not_move_is_refused(self):
        self.refused("JebDoor refuses leaf=minecraft:obsidian: a piston does "
                     "not push and pull it: its push reaction is IMMOVEABLE "
                     "(PushReaction)", leaf="minecraft:obsidian")

    def test_a_mix_a_material_and_no_block_are_refused(self):
        for name in ("casing", "leaf"):
            for value in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                          Material("minecraft:stone"), 7):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(TypeError):
                        JebDoor(**{"casing": STONE, "leaf": SMOOTH,
                                   name: value})

    def test_it_is_a_value(self):
        self.assertEqual(door(), DOOR)
        self.assertEqual(hash(door()), hash(DOOR))
        self.assertNotEqual(door(leaf="minecraft:glass"), DOOR)
        self.assertIs(copy.copy(DOOR), DOOR)
        self.assertIs(copy.deepcopy(DOOR), DOOR)
        self.assertEqual(pickle.loads(pickle.dumps(DOOR)), DOOR)
        self.assertEqual(repr(DOOR), "<JebDoor casing=minecraft:stone "
                                     "leaf=minecraft:smooth_stone>")
        with self.assertRaises(AttributeError):
            DOOR.leaf = STONE
        self.assertIs(DOOR.circuit(), DOOR.circuit())

    # -- what it asks the game -----------------------------------------------

    def test_its_arithmetic(self):
        found = JebDoor.arithmetic()
        self.assertEqual(dict(found["measures"]),
                         {"shut": 6, "opened": 4, "home": 6})
        self.assertEqual([tick for tick, _ in found["shutting"]],
                         [0, 2, 4, 6])
        self.assertEqual([tick for tick, _ in found["opening"]],
                         [0, 2, 4, 6])

    def test_the_scenario_is_toggle_step_for_step(self):
        found, = DOOR.scenarios()
        self.assertEqual(found, toggle())
        self.assertEqual(found.digest(), TOGGLE_DIGEST)

    def test_its_poses_are_shut_and_back_and_mid_is_none(self):
        found, = DOOR.scenarios()
        self.assertEqual([name for _, _, name in found.poses()],
                         ["shut", "back"])
        steps = found.steps
        mid = steps.index(Snapshot("mid"))
        self.assertEqual(steps[mid - 2:mid], (Press(BUTTONS["near"]),
                                              Wait(3)))

    def test_every_measure_is_a_windowed_expect_ahead_of_any_still(self):
        """A button releases 20 ticks after a press, and a ``Still`` waits
        on it: so each measure is an ``Expect`` with a window, between its
        press and the half's ``Still``, and no ``Still`` is named."""
        steps = DOOR.scenarios()[0].steps
        measured = {step.measure: index for index, step in enumerate(steps)
                    if step.measure is not None}
        self.assertEqual(set(measured), {"shut", "opened", "home"})
        presses = [index for index, step in enumerate(steps)
                   if isinstance(step, Press)]
        stills = [index for index, step in enumerate(steps)
                  if isinstance(step, Still)]
        self.assertEqual(len(presses), 2)
        self.assertEqual(len(stills), 2)
        for name, index in measured.items():
            step = steps[index]
            self.assertIsInstance(step, Expect, name)
            self.assertGreater(step.within, 0, name)
            half = 0 if index < presses[1] else 1
            self.assertLess(presses[half], index, name)
            self.assertLess(index, stills[half], name)
        for index in stills:
            self.assertIsNone(steps[index].name)
            self.assertGreater(steps[index].timeout, 20)

    def test_the_scenario_is_built_for_the_leaf_it_names(self):
        glass = door(leaf="minecraft:glass").scenarios()[0]
        self.assertEqual(glass, toggle("minecraft:glass"))
        self.assertNotEqual(glass, toggle())
        self.assertIs(door(casing="minecraft:stone_bricks").scenarios()[0],
                      DOOR.scenarios()[0])

    def test_its_cases_are_the_door_to_pass_and_the_twin_to_fail(self):
        cases = DOOR.cases()
        self.assertEqual([(case[0], case[3]) for case in cases],
                         [("jeb_door", "pass"), ("jeb_door_twin", "fail")])
        self.assertEqual(cases[0][1], DOOR.circuit())
        self.assertEqual(cases[1][1], DOOR.twin())
        for case in cases:
            self.assertEqual(case[2], (toggle(),))


class FrameTests(SequenceAssertions):

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        """Where a frame lays a local cell: its origin is the floor block
        under local ``(0, 0, 0)``."""
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        for name, made in (("door", DOOR.circuit()), ("twin", DOOR.twin())):
            local = {cell: str(state) for cell, state in made.blocks.items()
                     if state.name != WIRE}
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    expected = sorted(
                        (self.laid(frame, cell),
                         str(frame.state(BlockState.parse(text)).canonical()))
                        for cell, text in local.items())
                    found = [(cell, text) for cell, text in
                             texts(made.turned(frame).world_cells())
                             if not text.startswith(WIRE)]
                    self.assertSequencesEqual(found, expected)

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [DOOR.turned(frame) for frame in frames()]
        self.assertEqual({made.layout_digest() for made in placed},
                         {LAYOUT_DIGEST})
        self.assertEqual(len({made.placed_digest() for made in placed}), 8)


class SignalTests(unittest.TestCase):
    """The layout settles by the static signal model -- the oracle here,
    which ``fixtures/redstone.json`` holds to the game: at rest; a press
    carried to the bulb, whose flip the model leaves unknown; and the bulb
    lit powering every piston, unlit none."""

    def test_at_rest_nothing_changes_and_no_piston_is_powered(self):
        for circuit in (DOOR.circuit(), DOOR.twin()):
            for frame in frames((0, 70, 0)):
                with self.subTest(circuit=circuit.name, frame=frame):
                    placed = circuit.turned(frame)
                    cells = dict(placed.world_cells())
                    view = PlanView.of(cells)
                    report = redstone.rest_state(view, list(cells))
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    self.assertEqual(
                        sorted(entry.cell for entry in report.unjudged),
                        sorted(placed.world_cell(cell)
                               for cell in BUTTONS.values()))
                    for local in PISTONS.values():
                        piston = placed.world_cell(local)
                        self.assertIs(redstone.quasi_powered(
                            view, piston,
                            cells[piston].properties["facing"]), False)

    def test_either_press_reaches_the_bulb_whose_flip_is_play(self):
        for name, button in BUTTONS.items():
            for frame in frames((0, 70, 0))[::3]:
                with self.subTest(button=name, frame=frame):
                    placed = DOOR.turned(frame)
                    cells = dict(placed.world_cells())
                    at = placed.world_cell(button)
                    pressed = BlockState(cells[at].name, {
                        **cells[at].properties, "powered": "true"})
                    settled = redstone.settle(PlanView.of(cells),
                                              list(cells),
                                              forced={at: pressed})
                    states = dict(cells)
                    states.update(settled.states)
                    self.assertEqual(
                        states[placed.world_cell(LINE[-1])]
                        .properties["power"], "13")
                    self.assertIsInstance(states[placed.world_cell(BULB)],
                                          redstone.Unknown)

    def test_the_bulb_lit_powers_every_piston(self):
        for frame in frames((0, 70, 0)):
            with self.subTest(frame=frame):
                placed = DOOR.turned(frame)
                cells = dict(placed.world_cells())
                bulb = placed.world_cell(BULB)
                cells[bulb] = BlockState(cells[bulb].name, {
                    **cells[bulb].properties, "lit": "true"})
                settled = redstone.settle(PlanView.of(cells), list(cells))
                states = dict(cells)
                states.update(settled.states)
                self.assertEqual(
                    [states[placed.world_cell(cell)].properties["power"]
                     for cell in DOWN],
                    ["15", "14", "13", "12", "11", "10"])
                self.assertEqual(
                    [states[placed.world_cell(cell)].properties["power"]
                     for cell in UP],
                    ["15", "14", "13", "12", "11", "10", "9", "8"])
                on = PlanView.of(states)
                for name, local in PISTONS.items():
                    piston = placed.world_cell(local)
                    self.assertIs(redstone.quasi_powered(
                        on, piston, cells[piston].properties["facing"]),
                        True, name)


class MotionTests(MachineSceneCase):
    """What moves, by the motion check, and who passes, by
    ``JebDoor.passage``, which reads the plan laid over the world: the
    same before the door is written and after."""

    #: Where the scenes' doors stand: the floor block under the doorway's
    #: low west cell, on the scene's stone.
    AT = (8, FLOOR, 8)

    #: The fault words of ``JebDoor.passage``, this library's own.
    OPEN = ("with the door open nobody walks through from {near} to {far} "
            "and back")
    SHUT_WORDS = "with the door shut a walk passes from {near} to {far}"

    def passage(self, frame=None, *, prepare=None, made=None) -> tuple:
        rule = made or DOOR
        placed = rule.circuit().turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return rule.passage(placed, save), placed

    @staticmethod
    def words(template: str, placed) -> str:
        return template.format(near=placed.world_cell(NEAR),
                               far=placed.world_cell(FAR))

    def test_the_door_moves_what_it_declares(self):
        for frame in frames():
            with self.subTest(frame=frame):
                placed = DOOR.turned(frame)
                found = motion_check(placed)
                self.assertEqual(
                    (found.faults, found.unjudged, found.poses),
                    ((), (), tuple((name, "rest")
                                   for name in sorted(PISTONS))))

    def test_check_13_refuses_the_twin_by_low_west(self):
        prefix = "stroke 'low_west' does not come back as its rule declares: "
        for frame in frames():
            with self.subTest(frame=frame):
                placed = DOOR.twin().turned(frame)
                home = placed.world_cell(HOMES["low_west"])
                left = placed.world_cell(SHUT["low_west"])
                said = {home: (f"{prefix}pulled back, {home} holds {AIR}, "
                               f"where its rest has {SMOOTH}"),
                        left: (f"{prefix}pulled back, {left} holds "
                               f"{SMOOTH}, where its rest has nothing")}
                found = motion_check(placed)
                self.assertEqual(found.faults, (said[min(said)],))

    def test_on_flat_stone_it_passes_open_and_not_shut(self):
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                faults, _ = self.passage(frame)
                self.assertEqual(faults, [])
        twin = DOOR.twin().turned(Frame(self.AT, "south"))
        _, save = self.scene()
        self.assertEqual(DOOR.passage(twin, save), [])

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, 2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_leaf_a_walker_passes_through_is_the_second(self):
        """A door of powder snow leaves is no door: its leaves have no top
        to stand on, so its constructor refuses it; with glass leaves --
        whole -- the shut pose blocks. The second fault is held here by a
        shut pose whose leaves are taken out of the world as it is read."""
        with self.assertRaises(NBTError) as caught:
            JebDoor(casing=STONE, leaf="minecraft:powder_snow")
        self.assertEqual(str(caught.exception),
                         "JebDoor refuses leaf=minecraft:powder_snow: a "
                         "walker crosses the low leaves, flush in the "
                         "passage's floor at rest: its top is not full")
        placed = DOOR.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        real = placed.world_pose

        def hollow(*names):
            pose = dict(real(*names))
            for name in ("low_west", "high_west"):
                pose[placed.world_cell(SHUT[name])] = BlockState(AIR)
            return pose

        with mock.patch.object(type(placed), "world_pose",
                               lambda self, *names: hollow(*names)):
            faults = DOOR.passage(placed, save)
        self.assertEqual(faults, [self.words(self.SHUT_WORDS, placed)])

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        for given in (door(leaf="minecraft:glass").at(*self.AT),
                      HiddenDoor(face="minecraft:bookshelf",
                                 leaf="minecraft:bookshelf",
                                 casing=STONE).at(*self.AT),
                      "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <JebDoor "
                    "casing=minecraft:stone leaf=minecraft:smooth_stone>"),
                    str(caught.exception))

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        _, save = self.scene()
        with self.assertRaises(NBTError) as caught:
            DOOR.passage(DOOR.at(100000, FLOOR, 8), save)
        self.assertEqual(
            str(caught.exception),
            "passage walks blocks that are not there yet, which it would "
            "read as air: chunk (6250, 0) has never been generated")


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the door, the shipped verdict, play and
    class tables patched empty: written at ``run`` under a table made here,
    refused at ``proof="static"``, and its twin refused by the motion
    check."""

    #: Where the door stands: the floor block under the doorway's low west
    #: cell, on the scene's top course, at an interior site in every frame.
    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def table(circuit=None) -> dict:
        """A pass of ``toggle`` for ``circuit`` (the door unless told) at
        each of the eight frames, over every class, each pinned to its
        turned layout's own digest, as a run of the game would pin it."""
        made = circuit or DOOR.circuit()
        scenario, = DOOR.scenarios()
        found = []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=True, scenarios=("toggle",),
                scenario_digests=(scenario.digest(),), failed=None,
                rule="jeb_door", family="jebs",
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=proven.DATA_VERSION))
        return {made.layout_digest(): tuple(found)}

    @staticmethod
    def doorstep(placed) -> tuple:
        """The floor block one out from the near button's stand."""
        return placed.world_cell((0, -1, -3))

    def test_it_is_written_at_run_dug_in_in_all_eight_frames(self):
        """Set into the scene's stone with ``dig=True`` in each frame:
        written at ``run`` at the site's class, every cell as planned, every
        stroke at rest; ``verify`` holds it at rest, ``finish()`` finds no
        fault and finds it at rest, and ``passage`` holds over the world
        written."""
        table = self.table()
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = DOOR.turned(frame)
                low, high = placed.box(volume=False)
                size = tuple(top - bottom + 1
                             for bottom, top in zip(low, high))
                index = site_class(low, size)
                self.assertIsNotNone(index, "an interior site")
                for cell in COURSES:
                    save.set_block(*placed.world_cell(cell), DIRT)
                b = Builder(save, verdicts=table)
                result = b.machine(placed, dig=True,
                                   doorstep=self.doorstep(placed))
                self.assertEqual(
                    (result.proof.level, result.proof.site_class,
                     result.proof.digest),
                    ("run", index, LAYOUT_DIGEST), str(result.proof))
                self.assertEqual(result.written + result.already, 85)
                self.assertEqual(result.removed.get(DIRT), len(COURSES))
                self.assertEqual(result.strokes, tuple(
                    (name, "rest") for name in sorted(PISTONS)))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual(
                    (finished.machines, finished.machines_not_at_rest,
                     finished.machines_checked), ([], [], 1))
                self.assertEqual(DOOR.passage(placed, save), [])

    def test_at_static_it_is_refused_with_nothing_written(self):
        """With no game's run, its buttons and its net are not judged, and
        so a fault: refused at ``proof="static"``, nothing written."""
        directory, save = self.scene()
        placed = DOOR.at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=self.doorstep(placed))
        said = str(caught.exception)
        self.assertTrue(said.startswith(
            "machine 'jeb door' would not be wired as its rule says -- 8 "
            "faults, first: not judged, and the game has not run this "
            "layout: "), said)
        net = [fault for fault in caught.exception.faults
               if "net switch: " in fault]
        self.assertEqual(len(net), 6)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_the_twin_is_refused_by_check_13_whatever_a_table_says(self):
        """The twin under a table made here that says it passed: the net is
        then the game's, and the writer's motion check refuses it, the
        stroke ``low_west`` not coming back, nothing written."""
        directory, save = self.scene()
        twin = DOOR.twin()
        placed = twin.at(*self.AT)
        b = Builder(save, verdicts=self.table(twin))
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, dig=True, doorstep=self.doorstep(placed))
        home = placed.world_cell(HOMES["low_west"])
        self.assertEqual(
            str(caught.exception),
            f"machine 'jeb door, a piston not sticky' cannot be written: "
            f"its pistons would not move as its rule says -- stroke "
            f"'low_west' does not come back as its rule declares: pulled "
            f"back, {home} holds {AIR}, where its rest has {SMOOTH}. "
            f"Nothing was written")
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(flush.__all__, ["JebDoor"])


if __name__ == "__main__":
    unittest.main()
