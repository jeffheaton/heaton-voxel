"""Tests for craft.build.machines.bookkey: ``BookKey``, the lectern whose page
is a key, and its twin.

A book key is CombinationLock's comparator core with a lectern standing
where each frame hung -- the dial lectern in the room, read through the
face, and a key lectern hidden behind it -- its difference carried by a
repeater and a run of dust to the block beside HiddenDoor's high piston,
so the door stands open only while the dial is at the key page. Its lamp
layout, the core with the lock's torch and lamp, is the truth table the
game is asked. What it lays is written out here literally from the
group's design -- its cells, its rest
values by the lock's arithmetic over fact 1's readings, its cases and
scenarios -- never read back from the code under test.

* ``LampTests`` hold the seventeen lamp layouts to the design's table cell
  for cell, and settle each under the static model's lectern rule (L3):
  every comparator, the two readers among them, at its table output, the
  torch and the lamp lit only at the key page, nothing faulted or
  unjudged, unplaced and in all eight frames.
* ``DoorSettleTests`` settle the door with the dial at every page of its
  book and the key at 7: the block beside the high piston powered, and
  both pistons powered by ``redstone.quasi_powered``, at every page but 7,
  and neither at 7 -- what no lamp table can see, a level that dies in the
  dust.
* ``DoorTests`` hold the door's added cells, its net, its want of a
  stroke, ports and volume, and that HiddenDoor's own layout is
  untouched.
* ``TwinTests`` and ``CaseTests`` hold the twin and the cases the probe
  runs.
* ``WriteTests`` write the door sample on the stone scene at ``run`` under
  verdicts made for the test and verify it, and refuse it at
  ``proof="static"``; and write a lamp at a pair the game has not run at
  ``proof="static"`` -- its net judged by the dial lectern tried at every
  other reading of its book -- and at ``run`` under a verdict made for the
  test, and verify each.
* ``RefusalTests`` hold what it refuses as it is made: a door at a wrong
  page, a door the game has not run, and the rest, in words.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.bookkey import BookKey  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Net, Port)
from heaton_voxel.craft.build.machines.hidden import HiddenDoor  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Expect, Scenario, Snapshot, Unchanged, Wait, Wake, site_class)
from heaton_voxel.craft.contents import Book, Contents  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
SHELF = "minecraft:bookshelf"
AIR = "minecraft:air"
GLASS = "minecraft:glass"

DATA_VERSION = proven.DATA_VERSION

#: The seventeen (page, key) pairs of the lamp's truth table, in their
#: order: equal at 0, 7 and 14; adjacent both ways at 0/1, 6/7, 7/8 and
#: 13/14; then 3/4, 10/11 and 0/14 both ways.
PAIRS = ((0, 0), (7, 7), (14, 14), (0, 1), (1, 0), (6, 7), (7, 6), (7, 8),
         (8, 7), (13, 14), (14, 13), (3, 4), (4, 3), (10, 11), (11, 10),
         (0, 14), (14, 0))

#: The design's table (4.4), local (across, up, out) in HiddenDoor's
#: frame: the lock's comparators laid at (-5 + a, 0, 4 + o), each
#: ``(cell, the side its signal leaves by, mode, which value it rests at)``.
COMPARATORS = (
    ((-5, 0, 1), "south", "compare", "a"),      # the dial's reader
    ((-5, 0, 7), "north", "compare", "b"),      # the key's reader
    ((-5, 0, 3), "south", "subtract", "a-b"),
    ((-5, 0, 5), "north", "subtract", "b-a"),
    ((-6, 0, 2), "west", "compare", "a"),       # a round the west
    ((-7, 0, 3), "south", "compare", "a"),
    ((-7, 0, 4), "south", "compare", "a"),
    ((-6, 0, 5), "east", "compare", "a"),
    ((-4, 0, 6), "east", "compare", "b"),       # b round the east
    ((-3, 0, 5), "north", "compare", "b"),
    ((-3, 0, 4), "north", "compare", "b"),
    ((-4, 0, 3), "west", "compare", "b"),
)
#: The core's casing cells at feet level: X, Na, the key's read-through,
#: Nb, and the four corners.
CORE_BLOCKS = ((-5, 0, 4), (-5, 0, 2), (-5, 0, 8), (-5, 0, 6), (-7, 0, 2),
               (-7, 0, 5), (-3, 0, 6), (-3, 0, 3))
DIAL, DIAL_FACE, KEY = (-5, 0, -1), (-5, 0, 0), (-5, 0, 9)
DIAL_STAND = (-5, -1, -2)
DIAL_READER, KEY_READER = (-5, 0, 1), (-5, 0, 7)
X, TORCH, LAMP = (-5, 0, 4), (-5, 1, 4), (-5, 2, 4)
TWIN_RELAY, SOUTH_SUBTRACTOR = (-6, 0, 5), (-5, 0, 5)
X_DUST, REPEATER, REPEATER_BLOCK = (-5, 1, 4), (-4, 1, 4), (-4, 0, 4)
FEED, MOUNT = (-3, 1, 4), (-3, 1, 1)
RUN = ((-3, 2, 4), (-3, 2, 3), (-3, 2, 2), (-3, 2, 1))
RUN_BLOCKS = ((-3, 1, 3), (-3, 1, 2), (-3, 1, 1))
OPENING = ((0, 0, 0), (0, 1, 0))
SWEEP = ((0, 0, 1), (0, 1, 1))
PISTONS = {"low": (-2, 0, 1), "high": (-2, 1, 1)}
HOMES = {"low": (-1, 0, 1), "high": (-1, 1, 1)}
LECTERN_CLEARS = ((-5, 1, -1), (-4, 0, -1), (-6, 0, -1))
X_CLEARS = ((-5, 1, 3), (-5, 1, 5), (-6, 1, 4))

#: The game's ``facing`` of a comparator whose signal leaves by a side: its
#: input side, the opposite one.
FACING = {"north": "south", "south": "north", "east": "west",
          "west": "east"}

#: HiddenDoor's layout digest, as tests/test_hidden_door.py pins it: the
#: door the game ran in the ``entrances`` family, which BookKey reuses and
#: must leave as it is.
HIDDEN_DIGEST = ("2dd3f2fdd52dd4878501e4c6033af5ae"
                 "7997d7b5a177f4af5b65936554a38465")


def lamp(page=7, key=7, pages=15, casing=STONE, face=SHELF) -> BookKey:
    return BookKey("lamp", pages=pages, page=page, key=key, casing=casing,
                   face=face)


def door(casing=STONE, face=SHELF, leaf=SHELF) -> BookKey:
    return BookKey(casing=casing, face=face, leaf=leaf)


def reading(page: int, pages: int = 15) -> int:
    """Fact 1, written out: ``floor(14 page / (pages - 1)) + 1``, which at
    15 pages is ``page + 1``."""
    return (14 * page) // (pages - 1) + 1


def rest_values(page: int, key: int, twin: bool = False) -> dict:
    """The lock's arithmetic over the two readings at 15 pages: each
    comparator's rest output by the design's table; for the twin, its
    turned relay at 0 and the south subtracting comparator at ``b``."""
    a, b = reading(page), reading(key)
    value = {"a": a, "b": b, "a-b": max(a - b, 0), "b-a": max(b - a, 0)}
    found = {cell: value[which] for cell, _, _, which in COMPARATORS}
    if twin:
        found[TWIN_RELAY] = 0
        found[SOUTH_SUBTRACTOR] = b
    return found


def lamp_cells(page: int, key: int, twin: bool = False) -> dict:
    """The design's lamp table as block states, ``{local cell: text}``."""
    outputs = rest_values(page, key, twin)
    cells = dict.fromkeys(CORE_BLOCKS, STONE)
    cells[DIAL_FACE] = SHELF
    floor = list(CORE_BLOCKS)
    for cell, toward, mode, _ in COMPARATORS:
        if twin and cell == TWIN_RELAY:
            toward = "west"
        powered = "true" if outputs[cell] > 0 else "false"
        cells[cell] = (f"minecraft:comparator[facing={FACING[toward]},"
                       f"mode={mode},powered={powered}]")
        floor.append(cell)
    cells[DIAL] = "minecraft:lectern[facing=north,has_book=true,powered=false]"
    cells[KEY] = "minecraft:lectern[facing=south,has_book=true,powered=false]"
    floor += [DIAL, KEY]
    for across, _, out in floor:
        cells[(across, -1, out)] = STONE
    lit = "true" if page == key and not twin else "false"
    cells[TORCH] = f"minecraft:redstone_torch[lit={lit}]"
    cells[LAMP] = f"minecraft:redstone_lamp[lit={lit}]"
    return cells


def door_cells() -> dict:
    """The design's door table as block states: the core at its key page,
    HiddenDoor's cells less the lever, the face continued west to -6, and
    the feed."""
    cells = lamp_cells(7, 7)
    del cells[TORCH], cells[LAMP]
    cells[(REPEATER_BLOCK[0], -1, REPEATER_BLOCK[2])] = STONE
    for across in range(-2, 2):
        for out in (0, 1):
            cells[(across, -1, out)] = STONE
    for across in range(-6, 2):
        for up in range(3):
            if (across, up, 0) not in OPENING:
                cells[(across, up, 0)] = SHELF
    for cell in PISTONS.values():
        cells[cell] = "minecraft:sticky_piston[extended=false,facing=east]"
    for cell in HOMES.values():
        cells[cell] = SHELF
    cells[X_DUST] = ("minecraft:redstone_wire[east=side,north=none,power=0,"
                     "south=none,west=side]")
    cells[REPEATER_BLOCK] = STONE
    cells[REPEATER] = ("minecraft:repeater[delay=1,facing=west,locked=false,"
                       "powered=false]")
    cells[FEED] = STONE
    for cell in RUN:
        cells[cell] = ("minecraft:redstone_wire[east=none,north=side,power=0,"
                       "south=side,west=none]")
    for cell in RUN_BLOCKS:
        cells[cell] = STONE
    return cells


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


def view_of(circuit, dial=None) -> PlanView:
    """``circuit`` as the writer's static checks read a plan alone, its
    block entities as the game is given them at the shipped table's
    DataVersion; with ``dial``, the dial lectern's held as ``dial``, a
    lectern's contents, in place of its own -- a page turned."""
    held = {cell: each.nbt(DATA_VERSION)
            for cell, each in circuit.block_entities.items()}
    if dial is not None:
        held[DIAL] = dial.nbt(DATA_VERSION)
    return PlanView.of(dict(circuit.blocks), block_entities=held)


def placed_view(placed) -> PlanView:
    return PlanView.of(
        placed.world_cells(),
        block_entities={cell: held.nbt(DATA_VERSION) for cell, held
                        in placed.world_block_entities().items()})


class LampTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table_at_every_pair(self):
        for page, key in PAIRS:
            with self.subTest(page=page, key=key):
                self.assertEqual(texts(lamp(page, key).circuit().blocks),
                                 lamp_cells(page, key))

    def test_each_lectern_holds_the_book_open_at_its_page(self):
        book = Book(15, title="Key")
        for page, key in PAIRS:
            held = lamp(page, key).circuit().block_entities
            with self.subTest(page=page, key=key):
                self.assertEqual(held[DIAL], Contents.lectern(book, page=page))
                self.assertEqual(held[KEY], Contents.lectern(book, page=key))
                for cell, out in rest_values(page, key).items():
                    self.assertEqual(held[cell], Contents.comparator(out))

    def test_every_lamp_layout_settles_to_the_table(self):
        """Under the static model's lectern rule (L3): every comparator,
        the two readers among them, at its table output; the torch and the
        lamp lit only at the key page; nothing faulted or unjudged."""
        for page, key in PAIRS:
            rule = lamp(page, key)
            circuit = rule.circuit()
            view = view_of(circuit)
            cells = sorted(circuit.blocks)
            with self.subTest(page=page, key=key):
                self.assertEqual(rule.readings,
                                 (reading(page), reading(key)))
                for cell, out in rest_values(page, key).items():
                    self.assertEqual(redstone.comparator_output(view, cell),
                                     out, cell)
                settled = redstone.settle(view, cells)
                self.assertEqual(settled.changed, ())
                self.assertEqual(settled.unjudged, ())
                self.assertEqual(dict(settled.outputs),
                                 rest_values(page, key))
                lit = "true" if page == key else "false"
                self.assertEqual(settled.states[LAMP].properties["lit"], lit)
                self.assertEqual(settled.states[TORCH].properties["lit"], lit)
                rest = redstone.rest_state(view)
                self.assertEqual((rest.faults, rest.jammed, rest.unjudged),
                                 ((), (), ()))

    def test_a_dial_turned_off_the_key_settles_the_lamp_out(self):
        """The lamp written at its key page, the dial's book then turned
        to each other page: the readers follow and the lamp goes out."""
        circuit = lamp(7, 7).circuit()
        book = Book(15, title="Key")
        for page in range(15):
            view = view_of(circuit, Contents.lectern(book, page=page))
            settled = redstone.settle(view, sorted(circuit.blocks))
            with self.subTest(page=page):
                self.assertEqual(dict(settled.outputs), rest_values(page, 7))
                self.assertEqual(settled.states[LAMP].properties["lit"],
                                 "true" if page == 7 else "false")

    def test_in_every_frame_it_stands_at_rest_with_nothing_unjudged(self):
        for page, key in ((7, 7), (3, 4)):
            for facing, mirrored in FRAMES:
                placed = lamp(page, key).turned(
                    Frame((0, 63, 0), facing, mirrored=mirrored))
                rest = redstone.rest_state(placed_view(placed))
                with self.subTest(page=page, key=key, facing=facing,
                                  mirrored=mirrored):
                    self.assertEqual((rest.faults, rest.jammed,
                                      rest.unjudged), ((), (), ()))

    def test_a_book_of_eight_pages_reads_every_other_level(self):
        rule = lamp(3, 5, pages=8)
        self.assertEqual(rule.readings, (reading(3, 8), reading(5, 8)))
        self.assertEqual(rule.readings, (7, 11))
        view = view_of(rule.circuit())
        self.assertEqual(redstone.comparator_output(view, DIAL_READER), 7)
        self.assertEqual(redstone.comparator_output(view, KEY_READER), 11)

    def test_its_ports_and_volume(self):
        circuit = lamp().circuit()
        self.assertEqual(
            tuple(circuit.ports.values()),
            (Port("dial", DIAL, "north", HAND, stand=DIAL_STAND),
             Port("key", KEY, "south", HAND, walked=False),
             Port("out", LAMP, "up", "power_out")))
        self.assertEqual(tuple(circuit.nets), (Net("dial", (DIAL,), (LAMP,)),))
        self.assertEqual(dict(circuit.volume),
                         dict.fromkeys(LECTERN_CLEARS, "clear"))


class DoorSettleTests(unittest.TestCase):
    """The settle that closes the gap no bench step can: the door written
    at its key page, its dial lectern then held open at every page of its
    book, settled under the static model."""

    def test_shut_at_every_page_but_the_key(self):
        rule = door()
        circuit = rule.circuit()
        cells = sorted(circuit.blocks)
        for page in range(15):
            dial = Contents.lectern(rule.book, page=page)
            view = view_of(circuit, dial)
            settled = redstone.settle(view, cells)
            unknown = [cell for cell, state in settled.states.items()
                       if isinstance(state, redstone.Unknown)]
            # The pistons' travel is not followed: read the rest settled
            # over the pistons as laid, which quasi_powered never reads.
            merged = dict(circuit.blocks)
            merged.update((cell, state)
                          for cell, state in settled.states.items()
                          if cell not in PISTONS.values())
            held = {cell: each.nbt(DATA_VERSION)
                    for cell, each in circuit.block_entities.items()}
            held[DIAL] = dial.nbt(DATA_VERSION)
            after = PlanView.of(merged, block_entities=held)
            shut = page != 7
            with self.subTest(page=page):
                self.assertEqual(unknown, [])
                self.assertIs(redstone.powered(after, MOUNT), shut)
                self.assertEqual(redstone.strong_into(after, MOUNT) > 0, shut)
                for piston in PISTONS.values():
                    self.assertIs(
                        redstone.quasi_powered(after, piston, "east"), shut,
                        piston)
                self.assertEqual(redstone.strong_into(after, X),
                                 abs(page - 7))
                travels = sorted(each.cell for each in settled.unjudged
                                 if "piston" in each.reason)
                self.assertEqual(travels,
                                 sorted(PISTONS.values()) if shut else [])

    def test_the_run_carries_fifteen_down_to_twelve(self):
        rule = door()
        circuit = rule.circuit()
        view = view_of(circuit, Contents.lectern(rule.book, page=8))
        settled = redstone.settle(view, sorted(circuit.blocks))
        self.assertEqual(
            [int(settled.states[cell].properties["power"]) for cell in RUN],
            [15, 14, 13, 12])
        self.assertEqual(settled.states[X_DUST].properties["power"], "1")
        self.assertEqual(settled.states[REPEATER].properties["powered"],
                         "true")

    def test_the_runs_end_points_into_the_face_over_the_mount(self):
        """What the docstring says of the shut door: the last dust points
        on north into the face block over the mount, at 12."""
        rule = door()
        circuit = rule.circuit()
        view = view_of(circuit, Contents.lectern(rule.book, page=8))
        settled = redstone.settle(view, sorted(circuit.blocks))
        end = settled.states[RUN[-1]]
        self.assertEqual(RUN[-1], (-3, 2, 1))
        self.assertEqual((end.properties["north"], end.properties["power"]),
                         ("side", "12"))
        self.assertIn((-3, 2, 0), circuit.blocks)
        self.assertNotIn((-3, 2, -1), circuit.blocks)
        self.assertNotIn((-3, 3, 0), circuit.blocks)

    def test_at_rest_nothing_is_faulted(self):
        rest = redstone.rest_state(view_of(door().circuit()))
        self.assertEqual((rest.faults, rest.jammed, rest.unjudged),
                         ((), (), ()))


class DoorTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table(self):
        self.assertEqual(texts(door().circuit().blocks), door_cells())

    def test_its_net_no_stroke_ports_and_volume(self):
        """No stroke: the game's run sees the door only at rest, since no
        bench step turns a page, and a stroke no pose shows is the probe's
        gate 8.9 fault (a ``--quick`` run of 2026-12-03 refused the door
        declaring HiddenDoor's two on it)."""
        circuit = door().circuit()
        self.assertEqual(tuple(circuit.nets),
                         (Net("dial", (DIAL,), (PISTONS["low"],
                                                PISTONS["high"])),))
        self.assertEqual(tuple(circuit.strokes), ())
        self.assertEqual(
            tuple(circuit.ports.values()),
            (Port("dial", DIAL, "north", HAND, stand=DIAL_STAND),
             Port("key", KEY, "south", HAND, walked=False)))
        volume = dict.fromkeys(LECTERN_CLEARS + X_CLEARS, "clear")
        volume.update(dict.fromkeys(SWEEP, "sweep"))
        for up in (0, 1):
            for out in (-1, 0, 2):
                volume[(0, up, out)] = "access"
        self.assertEqual(dict(circuit.volume), volume)

    def test_it_reuses_hidden_doors_cells_and_leaves_its_digest(self):
        hidden = HiddenDoor(face=SHELF, leaf=SHELF, casing=STONE).circuit()
        self.assertEqual(hidden.layout_digest(), HIDDEN_DIGEST)
        mine = door().circuit().blocks
        lever = (-2, 1, -1)
        for cell, state in hidden.blocks.items():
            if cell != lever:
                self.assertEqual(mine[cell], state, cell)
        self.assertNotIn(lever, mine)

    def test_at_its_key_it_stands_open(self):
        rule = door()
        self.assertTrue(rule.unlocked)
        self.assertEqual((rule.pages, rule.key, rule.page), (15, 7, 7))
        self.assertEqual(rule.readings, (8, 8))


class ArithmeticTests(unittest.TestCase):
    """The arithmetic the rule exposes for its example to quote rather
    than copy: the design's ticks from a page turn (4.4), X lit 4 after a
    page turned up past the key and 12 after one turned down, and the door
    shut 4 after X, 8 and 16 in all."""

    def test_the_designs_ticks(self):
        self.assertEqual(dict(BookKey.arithmetic()), {
            "relays": 4, "x_up": 4, "x_down": 12, "door_after_x": 4,
            "shut_up": 8, "shut_down": 16})

    def test_it_is_read_only_and_the_same_from_any_value(self):
        found = BookKey.arithmetic()
        with self.assertRaises(TypeError):
            found["x_up"] = 5
        self.assertIs(door().arithmetic(), found)
        self.assertIs(lamp(7, 7).arithmetic(), found)

    def test_its_paths_are_the_layouts(self):
        # The down way's relays are the comparators of a's way round the
        # west, the reader left out, and the door's repeater the one the
        # layout lays, at the delay the arithmetic counts.
        rule = door()
        relays = [cell for cell, state in rule.circuit().blocks.items()
                  if state.name == "minecraft:comparator"
                  and cell in ((-6, 0, 2), (-7, 0, 3), (-7, 0, 4),
                               (-6, 0, 5))]
        self.assertEqual(len(relays), BookKey.arithmetic()["relays"])
        repeater = rule.circuit().blocks[(-4, 1, 4)]
        self.assertEqual(repeater.properties["delay"], "1")
        self.assertEqual(BookKey.REPEATER_DELAY, 1)


class TwinTests(unittest.TestCase):

    def test_it_turns_the_one_relay_and_moves_only_rest_values(self):
        rule = door()
        twin = rule.twin()
        self.assertEqual(texts(twin.blocks), lamp_cells(7, 7, twin=True))
        self.assertEqual(twin.name, "book key lamp, 15 pages, page 7, key 7, "
                                    "a relay turned round")
        self.assertEqual(dict(twin.block_entities)[SOUTH_SUBTRACTOR],
                         Contents.comparator(8))
        self.assertEqual(dict(twin.block_entities)[TWIN_RELAY],
                         Contents.comparator(0))

    def test_it_stands_at_its_own_rest_with_the_lamp_out(self):
        view = view_of(door().twin())
        rest = redstone.rest_state(view)
        self.assertEqual((rest.faults, rest.jammed, rest.unjudged),
                         ((), (), ()))
        self.assertTrue(redstone.powered(view, X))


class CaseTests(unittest.TestCase):

    def test_nineteen_cases_with_their_ids_and_expectations(self):
        cases = door().cases()
        ids = [f"book_key_p{page}_k{key}" for page, key in PAIRS]
        ids += ["book_key_twin", "book_key_door"]
        self.assertEqual([case[0] for case in cases], ids)
        self.assertEqual([case[3] for case in cases],
                         ["pass"] * 17 + ["fail", "pass"])
        for (case_id, circuit, scenarios, _), (page, key) in zip(cases,
                                                                PAIRS):
            self.assertEqual(texts(circuit.blocks), lamp_cells(page, key))
        self.assertEqual(cases[-2][1], door().twin())
        self.assertEqual(cases[-1][1], door().circuit())
        self.assertEqual(len({case[1].layout_digest() for case in cases}),
                         19)
        self.assertEqual(len(lamp().cases()), 18)

    def test_the_lamp_scenarios_step_for_step(self):
        for lit in (True, False):
            word = {"lit": "true" if lit else "false"}
            expected = Scenario("opens" if lit else "refuses", (
                Snapshot("rest"), Wake(), Wait(30), Expect(LAMP, word),
                Expect(TORCH, word), Unchanged("rest")))
            rule = lamp(7, 7) if lit else lamp(7, 8)
            self.assertEqual(rule.scenarios(), (expected,))
        self.assertEqual(door().cases()[-2][2], lamp(7, 7).scenarios())

    def test_the_door_rests_step_for_step(self):
        expected = Scenario("rests", (
            Snapshot("rest"), Wake(), Unchanged("rest"), Wait(40),
            Expect((0, 0, 0), block=AIR), Expect((0, 1, 0), block=AIR),
            Unchanged("rest", name="restored")))
        self.assertEqual(door().scenarios(), (expected,))


class WriteTests(MachineSceneCase):
    """``Builder.machine`` writing on the stone scene, over patched
    verdict, play and class tables, empty unless the test fills them."""

    #: An interior site for the door in both frames tried.
    FRAMES = (Frame((20, FLOOR, 20), "south"),
              Frame((20, FLOOR, 20), "west", mirrored=True))

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def table(circuit, scenario, rule_id, positional) -> dict:
        """A pass of ``scenario`` for ``circuit`` at each of the eight
        frames, every class, as a run of the game would pin it."""
        found = []
        for facing, mirrored in FRAMES:
            turned = circuit.turned(Frame((0, 0, 0), facing,
                                          mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=positional, scenarios=(scenario.name,),
                scenario_digests=(scenario.digest(),), failed=None,
                rule=rule_id, family="bookkeys",
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=DATA_VERSION))
        return {circuit.layout_digest(): tuple(found)}

    def test_the_door_sample_writes_at_run_and_verifies(self):
        rule = door()
        scenario, = rule.scenarios()
        self.verdicts.update(self.table(rule.circuit(), scenario,
                                        "book_key_door", True))
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = rule.turned(frame)
                low, high = placed.box(volume=False)
                size = tuple(top - bottom + 1
                             for bottom, top in zip(low, high))
                self.assertIsNotNone(site_class(low, size), "interior")
                b = Builder(save)
                result = b.machine(placed,
                                   doorstep=placed.world_cell(DIAL_STAND))
                self.assertEqual(result.proof.level, "run", str(result.proof))
                self.assertEqual(result.block_entities, 14)
                self.assertEqual(tuple(result.strokes), ())
                self.assertTrue(any(entry.startswith("net dial: ")
                                    for entry in result.unjudged),
                                result.unjudged)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines,
                                  finished.machines_not_at_rest),
                                 ([], []))
                self.assertEqual(rule.passage(placed, save), [])
                dial = save.get_block(*placed.world_cell(DIAL))
                self.assertEqual(dial.properties["has_book"], "true")

    def test_the_door_is_refused_at_static_naming_its_net(self):
        directory, save = self.scene()
        rule = door()
        placed = rule.turned(self.FRAMES[0])
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static",
                      doorstep=placed.world_cell(DIAL_STAND))
        said = str(caught.exception)
        self.assertTrue(said.startswith(
            "machine 'book key door, key 7 of 15' would not be wired as its "
            "rule says"), said)
        self.assertIn("net dial: ", said)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_a_lamp_off_the_run_pairs_is_written_at_static(self):
        """The lamp's readers and core are judged at rest by the lectern
        rule, and its net by the dial lectern tried at every other reading
        of its book (``redstone.other_pages``): a pair the game has not run
        is refused by the default proof, written at ``proof="static"``,
        its net judged, and verifies, the lamp dark off its key."""
        for page, key in ((2, 9), (5, 5)):
            rule = lamp(page, key)
            self.assertNotIn((page, key), PAIRS)
            placed = rule.turned(self.FRAMES[0])
            with self.subTest(page=page, key=key):
                directory, save = self.scene()
                b = Builder(save)
                save.save()
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused):
                    b.machine(placed, doorstep=placed.world_cell(DIAL_STAND))
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)
                _, save = self.scene()
                b = Builder(save)
                result = b.machine(placed, proof="static",
                                   doorstep=placed.world_cell(DIAL_STAND))
                self.assertEqual(result.proof.level, "static",
                                 str(result.proof))
                self.assertFalse(any(entry.startswith("net dial")
                                     for entry in result.unjudged),
                                 result.unjudged)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                lit = save.get_block(*placed.world_cell(LAMP)).properties
                self.assertEqual(lit["lit"],
                                 "true" if page == key else "false")

    def test_a_lamp_is_written_at_run_under_a_verdict(self):
        rule = lamp(2, 9)
        placed = rule.turned(self.FRAMES[0])
        scenario, = rule.scenarios()
        self.verdicts.update(self.table(rule.circuit(), scenario,
                                        "book_key_p2_k9", False))
        _, save = self.scene()
        b = Builder(save)
        result = b.machine(placed, doorstep=placed.world_cell(DIAL_STAND))
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        lit = save.get_block(*placed.world_cell(LAMP)).properties["lit"]
        self.assertEqual(lit, "false")


class RefusalTests(unittest.TestCase):

    def test_a_door_at_a_wrong_page_is_refused_in_words(self):
        for page in (0, 6, 8, 14):
            with self.subTest(page=page):
                with self.assertRaises(NBTError) as caught:
                    BookKey(page=page, casing=STONE, face=SHELF, leaf=SHELF)
                self.assertEqual(
                    str(caught.exception),
                    f"BookKey's door is written at its key page, page=7, not "
                    f"page={page}: at any other page the door stands shut, "
                    f"its pistons out, and a machine is written at rest; "
                    f"turn the page in play once it stands")

    def test_a_door_the_game_has_not_run_is_refused_naming_the_run(self):
        for pages, key in ((15, 3), (8, 7), (14, 0)):
            with self.subTest(pages=pages, key=key):
                with self.assertRaises(NBTError) as caught:
                    BookKey(pages=pages, key=key, casing=STONE, face=SHELF,
                            leaf=SHELF)
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    f"BookKey's door at pages={pages}, key={key} has not "
                    f"been run in the game: its pages and key are in its "
                    f"layout, and the one door the game has run is "
                    f"pages=15, key=7 (page 8 of 15 on the book's "
                    f"screen)."), said)
                self.assertIn("waits on a run of its own", said)
                self.assertIn("2,720 copies a turn", said)
        # The lamp at the same book and key is no door, and is made.
        self.assertEqual(lamp(3, 3).key, 3)

    def test_pages_keys_pages_and_opens_out_of_range(self):
        for bad in (1, 16, 100, 15.0, True, None):
            with self.subTest(pages=bad):
                with self.assertRaises(NBTError):
                    BookKey("lamp", pages=bad, key=0, casing=STONE,
                            face=SHELF)
        for argument in ("key", "page"):
            for bad in (-1, 15, 7.0, False):
                with self.subTest(argument=argument, bad=bad):
                    with self.assertRaises(NBTError):
                        BookKey("lamp", **{argument: bad}, casing=STONE,
                                face=SHELF)
        with self.assertRaises(NBTError):
            BookKey("hatch", casing=STONE, face=SHELF, leaf=SHELF)

    def test_a_door_needs_a_leaf_and_a_lamp_takes_none(self):
        with self.assertRaises(TypeError):
            BookKey(casing=STONE, face=SHELF)
        with self.assertRaises(NBTError):
            BookKey("lamp", casing=STONE, face=SHELF, leaf=SHELF)

    def test_blocks_that_cannot_carry_it(self):
        with self.assertRaises(NBTError) as caught:
            door(face=GLASS)
        self.assertIn("refuses face=minecraft:glass", str(caught.exception))
        with self.assertRaises(NBTError):
            door(casing=GLASS)
        with self.assertRaises(TypeError):
            door(casing=Mix([(STONE, 1), ("minecraft:andesite", 1)]))


class ValueTests(unittest.TestCase):

    def test_equal_immutable_copied_and_pickled(self):
        rule = door()
        self.assertEqual(rule, door())
        self.assertEqual(hash(rule), hash(door()))
        self.assertNotEqual(lamp(7, 7), lamp(6, 7))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertEqual(pickle.loads(pickle.dumps(lamp(3, 4))), lamp(3, 4))
        with self.assertRaises(AttributeError):
            rule.key = 3
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertEqual(rule.casing, BlockState.parse(STONE))

    def test_a_lamp_has_no_passage(self):
        with self.assertRaises(NBTError):
            lamp().passage(lamp().circuit().at(0, 63, 0), None)


if __name__ == "__main__":
    unittest.main()
