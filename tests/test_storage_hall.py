"""StorageHall, the later track's group 11 rule of the family ``stores``
(DESIGN.md 4.2): the hall of the catalog's "storage hall, unloading
station", the unloading stop of ``UnloadStation`` joined to
``ItemSorter``'s slices.

Held here, with no game: the join cell for cell against 4.2's list,
transcribed here state by state; the hall's cells inside the sorter's box
equal to ``ItemSorter(kinds, casing).circuit()``'s, but for the two join
cells 4.2 itself puts there; its ports, nets, volume, entities and block
entities; the twin's difference, the slices' repeaters turned round; the
static signal model, the oracle here: the hall at rest in every frame,
nothing powered beside an open hopper (the lead, the stream, the
filters) and each gate locked, and the detector settled with the lead
empty and holding one item; the cart's load one at every number of kinds;
one tiling digest at 1, 2, 3 and 5 kinds, and ``proof_of`` giving
``tiled`` at 5 over a table made here holding that tiling at 1, 2 and 3;
the ``store`` scenario's counts at 1, 2, 3 and 5 kinds; the refusals; and
``StorageHall.read`` of a hall written into a stone scene, giving back its
rule, and refusing one with a filter emptied, short, or labeled with
another kind. The family was run in the game on 2026-12-20
(``fixtures/machines/stores.json``), and its measures are that run's.
"""

from __future__ import annotations

import copy
import os
import pickle
import re
import subprocess
import sys
import unittest
from typing import NamedTuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.craft import Builder, item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import (proven, scenario,  # noqa: E402
                                               stock, storage)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
    Tiles,
)
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    ItemSorter,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    proof_of,
    unit_fillings,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Holds,
    Present,
    Press,
    Snapshot,
    Still,
    Unchanged,
    Wake,
)
from heaton_voxel.craft.build.machines.storage import (  # noqa: E402
    StorageHall,
)
from heaton_voxel.craft.contents import Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import IllegalItem, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
REDSTONE = "minecraft:redstone_block"
IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
DUST = "minecraft:redstone"
COAL = "minecraft:coal"
FLINT = "minecraft:flint"
NUGGET = "minecraft:iron_nugget"
STOP = ("minecraft:powered_rail[powered=false,shape=north_south,"
        "waterlogged=false]")
BOOST = ("minecraft:powered_rail[powered=true,shape=north_south,"
         "waterlogged=false]")
RAIL = "minecraft:rail[shape=north_south,waterlogged=false]"
K1 = "minecraft:comparator[facing=east,mode=compare,powered=false]"
K2 = "minecraft:comparator[facing=west,mode=subtract,powered=false]"
K3 = "minecraft:comparator[facing=south,mode=subtract,powered=true]"
TORCH = "minecraft:redstone_wall_torch[facing=east,lit=false]"

#: The sorter's three sample kinds, and two more that stack to 64, as the
#: design's seeded world names them (6.6).
SAMPLE = (IRON, GOLD, DUST)
FIVE = SAMPLE + (FLINT, NUGGET)

#: The cart's type, as the contents value names it: never spelled here.
CART = Occupant.minecart("chest").kind
KEY = f"placed:-1,4,-6:{CART}"

#: The load the cart is written holding at every number of bays (4.2).
LOAD = (Stack(IRON, 16), Stack(GOLD, 8), Stack(DUST, 3), Stack(COAL, 3))


def repeater(facing, delay=1) -> str:
    """A repeater as the game spells it: ``facing`` its input side."""
    return (f"minecraft:repeater[delay={delay},facing={facing},locked=false,"
            f"powered=false]")


def button(facing) -> str:
    return f"minecraft:stone_button[face=wall,facing={facing},powered=false]"


def hall(n=3, **given) -> StorageHall:
    return StorageHall(FIVE[:n], **given)


#: 4.2's list, cell by cell, as the game spells each state: the track on
#: its deck, the end blocks and their buttons, and the detector on its
#: deck west of the lead, every cell of the station's detector through the
#: map (x, u, z) -> (z - 1, u + 4, x - L), its sides turned through it.
JOIN = {
    # The deck under every rail but the far stop's, a block of redstone
    # under the booster.
    (-1, 3, -6): STONE, (-1, 3, -5): STONE, (-1, 3, -4): STONE,
    (-1, 3, -3): REDSTONE, (-1, 3, -2): STONE, (-1, 3, -1): STONE,
    # Seven rails north from the lead.
    (-1, 4, -6): STOP, (-1, 4, -5): RAIL, (-1, 4, -4): RAIL,
    (-1, 4, -3): BOOST, (-1, 4, -2): RAIL, (-1, 4, -1): RAIL,
    (-1, 4, 0): STOP,
    # The end blocks, and a button on each one's outer face.
    (-1, 4, -7): STONE, (-1, 4, 1): STONE,
    (-1, 4, -8): button("north"), (-1, 4, 2): button("south"),
    # The detector: K1, X, U, K3 and its redstone, K2, Ra, Rc, Rd, Rb,
    # and the blocks the repeaters feed.
    (-2, 3, 0): K1, (-3, 3, 0): STONE, (-3, 3, 1): repeater("north"),
    (-4, 3, 0): repeater("east"), (-5, 3, 0): STONE,
    (-5, 3, 1): repeater("north"), (-5, 3, 2): STONE,
    (-4, 3, 2): repeater("west", 4), (-3, 3, 2): K2, (-2, 3, 3): REDSTONE,
    (-2, 3, 2): K3, (-2, 3, 1): STONE, (-1, 3, 1): TORCH,
    # The detector's deck, under each of its seven diodes.
    (-2, 2, 0): STONE, (-3, 2, 1): STONE, (-4, 2, 0): STONE,
    (-5, 2, 1): STONE, (-4, 2, 2): STONE, (-3, 2, 2): STONE,
    (-2, 2, 2): STONE,
}

#: The station's detector cells (4.1) at a line of L rails, and where the
#: map puts each in the hall (4.2's list).
DETECTOR = {
    "hopper": (-1, 3, 0), "k1": (-2, 3, 0), "x": (-2, 3, 1),
    "torch": (-1, 3, 1), "k3": (-2, 3, 2), "redstone": (-2, 3, 3),
    "k2": (-3, 3, 2), "ra": (-3, 3, 1), "rc": (-4, 3, 0),
    "rd": (-5, 3, 1), "rb": (-4, 3, 2), "fed": (-3, 3, 0),
    "turn": (-5, 3, 0), "corner": (-5, 3, 2)}


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def view(placed, *, lead=None, stream=True) -> PlanView:
    """The placed circuit alone in air, its block entities as written, the
    lead holding ``lead`` where given; with ``stream=False``, the first
    stream hopper left out, so that the lead feeds nothing."""
    cells = placed.world_cells()
    tiles = {cell: held.tag()
             for cell, held in placed.world_block_entities().items()}
    if not stream:
        first = placed.world_cell((0, 3, 0))
        del cells[first]
        tiles.pop(first, None)
    if lead is not None:
        tiles[placed.world_cell(ItemSorter.LEAD)] = Contents.hopper(
            lead, cooldown=0).tag()
    return PlanView.of(cells, block_entities=tiles)


class LayoutTests(unittest.TestCase):

    def test_the_join_is_4_2s_list_cell_for_cell(self):
        for n in (1, 2, 3, 5):
            made = hall(n)
            sorter = ItemSorter(FIVE[:n], casing=STONE).circuit()
            with self.subTest(n=n):
                joined = {cell: text for cell, text in texts(made.circuit())
                          .items() if cell not in sorter.blocks}
                self.assertEqual(joined, JOIN)
                self.assertEqual(len(made.circuit().blocks),
                                 18 * n + 4 + len(JOIN))

    def test_the_detector_is_the_stations_through_the_map(self):
        # (x, u, z) -> (z - 1, u + 4, x - L), at every line length.
        from heaton_voxel.craft.build.machines.unload import UnloadStation
        for count in (1, 3):
            station = UnloadStation(count)
            L = station.rails
            for name, (x, u, z) in station.detector.items():
                if name == "chest":
                    continue
                with self.subTest(count=count, name=name):
                    self.assertEqual((z - 1, u + 4, x - L), DETECTOR[name])
        self.assertEqual(StorageHall.DETECTOR, DETECTOR)

    def test_inside_the_sorters_box_it_is_the_sorter(self):
        """Every cell of the sorter as the sorter settles it, with what its
        block entity holds; and inside the sorter's box of blocks only the
        two cells of 4.2's own list that stand there: U under the far end
        block and the deck under the rail beside the lead."""
        for kinds in (FIVE[:1], FIVE[:2], SAMPLE, FIVE):
            made = StorageHall(kinds, casing=STONE).circuit()
            sorter = ItemSorter(kinds, casing=STONE).circuit()
            with self.subTest(n=len(kinds)):
                for cell, state in sorter.blocks.items():
                    self.assertEqual(made.blocks[cell], state, cell)
                self.assertEqual(
                    {cell: held for cell, held
                     in made.block_entities.items() if cell in sorter.blocks},
                    dict(sorter.block_entities))
                (low, high) = sorter.bounds(volume=False)
                inside = {cell for cell in made.blocks
                          if all(low[i] <= cell[i] <= high[i]
                                 for i in range(3))}
                self.assertEqual(inside - set(sorter.blocks),
                                 {(-1, 3, 1), (-1, 3, -1)})
                self.assertEqual(dict(made.roles).keys() & sorter.blocks,
                                 dict(sorter.roles).keys())

    def test_its_box(self):
        for n in (1, 2, 3, 5):
            with self.subTest(n=n):
                self.assertEqual(hall(n).circuit().bounds(),
                                 ((-5, -1, -8), (n, 5, 4)))
                self.assertEqual(storage._bounds(n),
                                 hall(n).circuit().bounds())

    def test_its_ports_nets_volume_and_entities(self):
        rule = hall(3)
        made = rule.circuit()
        self.assertEqual(
            tuple(made.ports["send_away"]),
            ("send_away", (-1, 4, -8), "north", HAND, (-1, -1, -9), True))
        self.assertEqual(
            tuple(made.ports["send_home"]),
            ("send_home", (-1, 4, 2), "south", HAND, (-1, -1, 4), True))
        self.assertNotIn("in", made.ports)
        chests = ((0, 1, -1), (1, 1, -1), (2, 1, -1), (3, 3, 0))
        self.assertEqual(sorted(tuple(net) for net in made.nets), [
            ("cargo", ((-1, 3, 0),), chests, None, "items"),
            ("send_away", ((-1, 4, -8),), ((-1, 4, -6),), None, "signal"),
            ("send_home", ((-1, 4, 2),), ((-1, 4, 0),), None, "signal")])
        self.assertEqual(made.strokes, ())
        sorter = ItemSorter(SAMPLE, casing=STONE).circuit()
        expected = dict(sorter.volume)
        del expected[(-1, 4, 0)]
        expected.update({(-1, 5, out): "access" for out in range(-6, 1)})
        expected.update({(a, 4, o): "clear" for name, (a, _, o)
                         in DETECTOR.items()
                         if name not in ("hopper", "torch")})
        self.assertEqual(dict(made.volume), expected)
        self.assertEqual(dict(made.occupants), {
            (-1, 4, -6): Occupant.minecart("chest", list(LOAD)),
            (0, 0, -2): Occupant.item_frame(Stack(IRON), on="south"),
            (1, 0, -2): Occupant.item_frame(Stack(GOLD), on="south"),
            (2, 0, -2): Occupant.item_frame(Stack(DUST), on="south")})
        (track,) = made.tracks
        self.assertEqual((track.cart, track.stops),
                         ((-1, 4, -6), ((-1, 4, -6), (-1, 4, 0))))
        self.assertEqual(made.block_entities[(-2, 3, 0)],
                         Contents.comparator(0))
        self.assertEqual(made.block_entities[(-3, 3, 2)],
                         Contents.comparator(0))
        self.assertEqual(made.block_entities[(-2, 3, 2)],
                         Contents.comparator(15))
        self.assertEqual(made.block_entities[(-1, 3, 0)],
                         Contents.hopper((), cooldown=0))
        self.assertEqual((rule.cart, rule.key), (CART, KEY))
        self.assertEqual((rule.HOME, rule.FAR, rule.LEAD, rule.torch),
                         ((-1, 4, -6), (-1, 4, 0), (-1, 3, 0), (-1, 3, 1)))
        self.assertEqual(rule.labels, ((0, 0, -2), (1, 0, -2), (2, 0, -2)))

    def test_its_cart_holds_one_load_at_every_number_of_kinds(self):
        for n in (1, 2, 3, 5):
            with self.subTest(n=n):
                self.assertEqual(
                    hall(n).circuit().occupants[(-1, 4, -6)],
                    Occupant.minecart("chest", list(LOAD)))
        self.assertEqual(StorageHall.LOAD, LOAD)
        self.assertEqual(sum(stack.count for stack in LOAD), 30)

    def test_its_twin_turns_the_slices_repeaters_alone(self):
        rule, twin = hall(1).circuit(), hall(1).twin()
        mine, theirs = texts(rule), texts(twin)
        self.assertEqual(set(mine), set(theirs))
        self.assertEqual([cell for cell in mine
                          if mine[cell] != theirs[cell]], [(0, 0, 3)])
        self.assertEqual(theirs[(0, 0, 3)], repeater("north"))
        self.assertEqual(mine[(0, 0, 3)], repeater("south"))
        self.assertIsNone(twin.tiles)
        self.assertEqual((twin.nets, twin.ports, dict(twin.volume),
                          dict(twin.occupants)),
                         (rule.nets, rule.ports, dict(rule.volume),
                          dict(rule.occupants)))
        self.assertEqual(twin.name, "storage hall, lock never lifts")


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def test_rule_and_twin_at_rest_in_every_frame(self):
        for circuit in (hall(1).circuit(), hall(3).circuit(),
                        hall(1).twin()):
            for frame in frames()[::3]:
                placed = circuit.turned(frame)
                report = redstone.rest_state(view(placed))
                cells = placed.world_cells()
                with self.subTest(circuit=circuit.name, frame=frame):
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    self.assertEqual(
                        sorted({cells[entry.cell].name
                                for entry in report.unjudged}),
                        [REDSTONE, "minecraft:stone_button"])

    def test_nothing_powered_beside_an_open_hopper_at_rest(self):
        """At rest -- each cell where the next round of updates leaves it,
        which the test above holds -- no neighbor gives the lead, a stream
        hopper or a filter a signal, and each gate is locked by its
        slice's torch, as the sorter writes it."""
        for n in (1, 3):
            rule = hall(n)
            for frame in frames():
                placed = rule.circuit().turned(frame)
                seen = view(placed)
                with self.subTest(n=n, frame=frame):
                    for cell in ((-1, 3, 0),) + rule.sorter.streams \
                            + rule.filters:
                        self.assertIs(redstone.has_neighbor_signal(
                            seen, placed.world_cell(cell)), False, cell)
                        self.assertEqual(placed.world_cells()[
                            placed.world_cell(cell)].properties["enabled"],
                            "true")
                    for cell in rule.gates:
                        self.assertIs(redstone.has_neighbor_signal(
                            seen, placed.world_cell(cell)), True, cell)

    def test_the_detector_settles_dark_with_the_lead_empty_and_holding_one(
            self):
        # The first stream hopper is left out: the model counts no items,
        # so a hopper facing a container moves items "on its own" and K1
        # reading it is unknown; with nothing to feed, the lead's contents
        # stand still and K1 reads them, as UnloadStation's test does.
        rule = hall(3)
        for frame in frames()[::2]:
            placed = rule.circuit().turned(frame)
            at = {name: placed.world_cell(cell)
                  for name, cell in DETECTOR.items()}
            cells = [placed.world_cell(cell) for cell in DETECTOR.values()]
            cells += [placed.world_cell((-1, 4, out))
                      for out in range(-8, 3)]
            for lead, k1 in (((), 0), ([Stack(IRON, 1)], 1)):
                found = redstone.settle(
                    view(placed, lead=lead, stream=False), cells)
                outputs = dict(found.outputs)
                states = found.states
                with self.subTest(frame=frame, lead=lead):
                    self.assertEqual(outputs[at["k1"]], k1)
                    self.assertEqual(outputs[at["k2"]], 0)
                    self.assertEqual(outputs[at["k3"]], 15)
                    self.assertEqual(states[at["torch"]].properties["lit"],
                                     "false")
                    self.assertEqual(
                        states[at["hopper"]].properties["enabled"], "true")
                    self.assertEqual(
                        states[placed.world_cell(rule.FAR)]
                        .properties["powered"], "false")
                    for name in ("ra", "rc", "rd", "rb"):
                        self.assertEqual(
                            states[at[name]].properties["powered"],
                            "true" if k1 else "false")
                    settled = dict(placed.world_cells())
                    settled.update(states)
                    self.assertIs(redstone.has_neighbor_signal(
                        PlanView.of(settled), at["hopper"]), False)

    def test_a_button_pressed_by_the_model_powers_its_stop_alone(self):
        rule = hall(1)
        cells = dict(rule.circuit().blocks)
        track = [(-1, 4, out) for out in range(-8, 3)]
        for pressed_at, stop, other in ((rule.HOME_BUTTON, rule.HOME,
                                         rule.FAR),
                                        (rule.FAR_BUTTON, rule.FAR,
                                         rule.HOME)):
            pressed = dict(cells)
            pressed[pressed_at] = cells[pressed_at].with_properties(
                powered="true")
            states = redstone.settle(PlanView.of(pressed), track).states
            with self.subTest(button=pressed_at):
                self.assertEqual(states[stop].properties["powered"], "true")
                self.assertEqual(states[other].properties["powered"],
                                 "false")


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it
    (``proof.py``'s module docstring)."""

    counts: tuple
    placed: tuple
    fillings: tuple


def made_verdicts(n: int) -> dict:
    """A pass of ``store`` for the hall of the first ``n`` sample kinds at
    each of the eight frames and all 256 hash classes, positional as a
    layout holding dust is, each pinned to its turned layout's own digest,
    as a run of the game would pin it -- made here, never read."""
    made = hall(n).circuit()
    store, = hall(n).scenarios()
    found = []
    for frame in frames():
        found.append(proven.Verdict(
            facing=frame.facing, mirrored=frame.mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("store",), scenario_digests=(store.digest(),),
            failed=None, rule=f"storage_hall_{n}", family="stores",
            placed=made.turned(frame).placed_digest(), deterministic=True,
            launches=2, repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def made_tilings() -> dict:
    """The tiling of one, two and three kinds as a run of each would record
    it: each count's pin, each frame's placed tiling digest, and the three
    fillings that passed, one a sample kind."""
    made = hall(1).circuit()
    placed = tuple((frame.facing, frame.mirrored,
                    made.turned(frame).placed_tiling_digest())
                   for frame in frames())
    counts = tuple((n, hall(n).circuit().layout_digest())
                   for n in StorageHall.KINDS)
    fillings = tuple(sorted({filling for n in StorageHall.KINDS
                             for filling in unit_fillings(hall(n).circuit())}))
    return {made.tiling_digest(): Tiling(counts, placed, fillings)}


class TilingTests(unittest.TestCase):

    def test_one_tiling_digest_at_1_2_3_and_5_kinds(self):
        found = {n: hall(n).circuit().tiling_digest() for n in (1, 2, 3, 5)}
        self.assertEqual(len(set(found.values())), 1, found)
        self.assertIsNotNone(found[1])
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                self.assertEqual(
                    len({hall(n).circuit().turned(frame)
                         .placed_tiling_digest() for n in (1, 2, 3, 5)}), 1)

    def test_its_tiles_are_the_sorters_slice_with_its_frame(self):
        for n in (1, 3, 5):
            made = hall(n).circuit()
            sorter = ItemSorter(FIVE[:n], casing=STONE).circuit()
            with self.subTest(n=n):
                self.assertEqual(made.tiles, Tiles(
                    n, (1, 0, 0),
                    tuple(sorted(sorter.tiles.unit + ((0, 0, -2),))),
                    sorter.tiles.tail, tuple(sorted(FIVE[:n]))))
                self.assertEqual(unit_fillings(made),
                                 tuple((kind,) for kind in FIVE[:n]))

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(hall(1).circuit().tiling_digest(),
                            hall(1, casing=ANDESITE).circuit()
                            .tiling_digest())

    def look(self, rule: StorageHall, frame: Frame, tilings: dict):
        """``proof_of`` for ``rule`` placed by ``frame``'s turn at an
        interior site, over the verdicts of one, two and three kinds and
        ``tilings``, as the writer asks it."""
        corner = (65536 * 8 + 2000 + 9 - 31 * 64, 64, 0)
        at_origin = rule.circuit().turned(frame)
        origin = tuple(want - have
                       for want, have in zip(corner, at_origin.corner()))
        placed = rule.circuit().turned(Frame(origin, frame.facing,
                                             mirrored=frame.mirrored))
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        self.assertIsNotNone(scenario.site_class(placed.corner(), size))
        verdicts = {}
        for n in StorageHall.KINDS:
            verdicts.update(made_verdicts(n))
        return proof_of(
            placed.layout_digest(), facing=frame.facing,
            mirrored=frame.mirrored, placed=placed.placed_digest(),
            reference=placed.corner(), size=size,
            world_version=proven.DATA_VERSION, verdicts=verdicts,
            classes={}, tiling=placed.tiling_digest(),
            placed_tiling=placed.placed_tiling_digest(),
            tiles=(placed.tiles.count, unit_fillings(placed)),
            tilings=tilings)

    def test_five_kinds_are_tiled_in_every_frame(self):
        rule = hall(5)
        for frame in frames():
            with self.subTest(frame=frame):
                found = self.look(rule, frame, made_tilings())
                self.assertEqual((found.level, found.reason), ("tiled", ""),
                                 str(found))
                self.assertIn("this count, 5, did not run", str(found))

    def test_with_no_tiling_in_the_table_five_kinds_are_static(self):
        found = self.look(hall(5), frames()[0], {})
        self.assertEqual(found.level, "static", str(found))

    def test_a_count_that_ran_is_run(self):
        found = self.look(hall(2), frames()[0], made_tilings())
        self.assertEqual(found.level, "run", str(found))


class ScenarioTests(unittest.TestCase):

    def expected(self, n) -> list:
        rule = hall(n)
        within = rule.bound()
        resting = {"key": KEY, "resting": True}
        kinds = FIVE[:n]
        chests = {kind: (i, 1, -1) for i, kind in enumerate(kinds)}
        overflow = (n, 3, 0)
        steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
                 Press((-1, 4, -8))]
        steps += [Holds(chests[stack.item], stack.item, stack.count,
                        within=within)
                  for stack in LOAD if stack.item in chests]
        strays = [stack for stack in LOAD if stack.item not in chests]
        steps += [Holds(overflow, stack.item, stack.count, within=within,
                        name="overflow" if stack is strays[-1] else None)
                  for stack in strays]
        steps += [Still(timeout=within, name="home", entities=(CART,)),
                  Present(CART, (-1, 4, -6), (-1, 4, -6), resting, count=1,
                          name="home_again")]
        steps += [Holds(None, stack.item, 0, entity=KEY) for stack in LOAD]
        for i, kind in enumerate(kinds):
            steps += [Holds((i, 2, 0), kind, 41), Holds((i, 1, 0), kind, 1)]
        steps += [Holds((i, 1, -1), None, 0) for i, kind in enumerate(kinds)
                  if kind not in (IRON, GOLD, DUST, COAL)]
        steps.append(Expect((-1, 3, 1), {"lit": "false"}, name="torch_dark"))
        return steps

    def test_store_step_for_step_in_4_2s_order(self):
        for n in (1, 2, 3, 5):
            (store,) = hall(n).scenarios()
            with self.subTest(n=n):
                self.assertEqual(store.name, "store")
                self.assertEqual(list(store.steps), self.expected(n))

    def test_the_overflow_takes_14_6_and_3(self):
        """At one sample kind the overflow chest takes 8, 3 and 3; at two,
        3 and 3; at three, the 3 strays; at five, the 3 strays and the two
        bays the load holds nothing of gain nothing."""
        for n, total, empty in ((1, 14, 0), (2, 6, 0), (3, 3, 0), (5, 3, 2)):
            (store,) = hall(n).scenarios()
            overflow = (n, 3, 0)
            counted = [step for step in store.steps
                       if isinstance(step, Holds) and step.at == overflow]
            bays = {(i, 1, -1): step.count for i in range(n)
                    for step in store.steps
                    if isinstance(step, Holds) and step.at == (i, 1, -1)}
            with self.subTest(n=n):
                self.assertEqual(sum(step.count for step in counted), total)
                self.assertEqual(counted[-1].item, COAL)
                self.assertEqual(counted[-1].name, "overflow")
                self.assertEqual(sum(bays.values()) + total, 30)
                self.assertEqual(sum(1 for count in bays.values()
                                     if count == 0), empty)

    def test_the_twin_is_asked_the_same(self):
        rule = hall(1)
        self.assertEqual(
            [(case, expect) for case, _, _, expect in rule.cases()],
            [("storage_hall_1", "pass"), ("storage_hall_1_twin", "fail")])
        (_, made, scenarios, _), (_, twin, theirs, _) = rule.cases()
        self.assertEqual((made, twin), (rule.circuit(), rule.twin()))
        self.assertEqual(scenarios, theirs)
        for n in (2, 3):
            self.assertEqual([(case, expect) for case, _, _, expect
                              in hall(n).cases()],
                             [(f"storage_hall_{n}", "pass")])

    def test_no_twin_at_one_kind_the_load_does_not_hold(self):
        # With no item of its kind sent, the twin's gate is never asked to
        # open and it would pass as the rule does.
        for kind in (FLINT, NUGGET):
            with self.subTest(kind=kind):
                self.assertEqual(
                    [(case, expect) for case, _, _, expect
                     in StorageHall((kind,)).cases()],
                    [("storage_hall_1", "pass")])
        for kind in (IRON, GOLD, DUST):
            with self.subTest(kind=kind):
                self.assertEqual(
                    [case for case, _, _, _ in StorageHall((kind,)).cases()],
                    ["storage_hall_1", "storage_hall_1_twin"])

    def test_its_plan_names_no_field(self):
        (store,) = hall(1).scenarios()
        plan = store.plan
        self.assertEqual((plan.environment, plan.dimension, plan.reach,
                          plan.explosive, plan.leaves, plan.trips),
                         ("bench", "minecraft:overworld", 0, False, (), ()))

    def test_its_bound_is_a_wait_over_the_station_and_the_sorter(self):
        # 19 to arrive, 8 an item of 30, 7 a bay of stream and 7 more, the
        # station's 33 from its last item to home, and 60 to spare.
        for n in (1, 3, 5):
            self.assertEqual(hall(n).bound(),
                             19 + 8 * 30 + 7 * (n + 1) + 33 + 60)


class RefusalTests(unittest.TestCase):

    def test_a_load_is_no_parameter(self):
        with self.assertRaises(TypeError) as caught:
            hall(1, load=LOAD)
        self.assertTrue(str(caught.exception).startswith(
            "StorageHall takes no load=: its cart is always written holding "
            "StorageHall.LOAD"), str(caught.exception))
        with self.assertRaises(TypeError) as caught:
            hall(1, count=3)
        self.assertIn("'count'", str(caught.exception))

    def test_kinds_refused_as_the_sorter_refuses_them_in_the_halls_name(
            self):
        for kinds, error in (((), NBTError), ((IRON, IRON), NBTError),
                             ((stock.FILTER,), NBTError),
                             (("minecraft:ender_pearl",), NBTError),
                             (IRON, TypeError), ({IRON}, TypeError)):
            with self.subTest(kinds=kinds):
                with self.assertRaises(error) as caught:
                    StorageHall(kinds)
                self.assertIn("StorageHall", str(caught.exception))
                self.assertNotIn("ItemSorter", str(caught.exception))

    def test_an_item_the_game_lacks_is_refused_with_its_suggestions(self):
        for rule in (lambda kinds: ItemSorter(kinds, casing=STONE),
                     StorageHall):
            with self.subTest(rule=rule):
                with self.assertRaises(IllegalItem) as caught:
                    rule(("minecraft:iron",))
                refused = caught.exception
                self.assertEqual(refused.kind, "item")
                self.assertEqual(refused.suggestions[0], "minecraft:raw_iron")
                self.assertEqual(len(refused.faults), 1)
                self.assertNotIn("ItemSorter", str(refused))

    def test_a_casing_that_carries_no_signal_is_refused_by_name(self):
        for casing in ("minecraft:glass", "minecraft:glowstone"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    hall(1, casing=casing)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    f"StorageHall refuses casing={casing}"), words)

    def test_a_casing_that_cannot_play_the_line_is_refused(self):
        for casing in ("minecraft:oak_stairs", "minecraft:sand", REDSTONE):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    hall(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"StorageHall refuses casing={casing}"),
                    str(caught.exception))

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    hall(1, casing=casing)

    def test_the_samples_and_stone_unless_said(self):
        self.assertEqual(StorageHall().kinds, SAMPLE)
        self.assertEqual(StorageHall().casing.name, STONE)
        self.assertEqual(hall(1, casing=ANDESITE).casing.name, ANDESITE)


class ReadTests(MachineSceneCase):
    """``StorageHall.read`` of a hall written into a stone scene by the
    Builder's stamp, which pastes a circuit's schematic whole."""

    FRAMES = (Frame((10, 70, 20), "south"), Frame((30, 70, 10), "west"),
              Frame((4, 70, 30), "north"), Frame((20, 70, 4), "east"))

    def written(self, circuit, frame):
        _, save = self.scene()
        Builder(save).stamp(circuit.to_schematic(5136), frame.origin,
                            rotate=90 * frame.quarters)
        return save

    def test_a_hall_written_is_read_back_as_its_rule(self):
        for rule in (hall(3), hall(1, casing=ANDESITE), hall(5)):
            for frame in self.FRAMES[:2] if rule.kinds != SAMPLE \
                    else self.FRAMES:
                with self.subTest(rule=rule, frame=frame):
                    save = self.written(rule.circuit(), frame)
                    self.assertEqual(StorageHall.read(save, frame), rule)
                    self.assertEqual(
                        rule.turned(frame).verify(save, at_rest=True), [])

    def emptied(self, filler) -> Circuit:
        """The hall of three with bay 1's filter holding ``filler``
        instead of its 41 and four sticks."""
        made = hall(3).circuit()
        parts = [part for part in made.parts if part.at != (1, 2, 0)]
        parts.append(Part.hopper((1, 2, 0), into="south", items=filler))
        return Circuit(parts, name="storage hall", ports=made.ports.values(),
                       nets=made.nets, volume=dict(made.volume))

    def test_a_filter_emptied_is_refused(self):
        frame = self.FRAMES[1]
        save = self.written(self.emptied(()), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        where = frame.cell(1, 2, 0)
        self.assertEqual(caught.exception.faults, [
            f"bay 1's filter at {(where[0], where[1] + 1, where[2])} holds "
            f"nothing in its first slot, where its kind is kept"])

    def test_a_filter_short_of_its_41_is_refused(self):
        frame = self.FRAMES[0]
        sticks = [Stack(stock.FILTER, 1).named(ItemSorter.FILTER_NAME)] * 4
        save = self.written(self.emptied([Stack(GOLD, 40)] + sticks), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        (fault,) = caught.exception.faults
        self.assertTrue(fault.startswith("bay 1's filter at "), fault)
        self.assertIn("where its rule keeps", fault)

    def test_a_filter_of_another_kind_than_its_frame_is_refused(self):
        frame = self.FRAMES[0]
        sticks = [Stack(stock.FILTER, 1).named(ItemSorter.FILTER_NAME)] * 4
        save = self.written(self.emptied([Stack(COAL, 41)] + sticks), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        (fault,) = caught.exception.faults
        self.assertIn("shows minecraft:gold_ingot, and its filter holds "
                      "minecraft:coal", fault)

    def swapped(self, circuit, *parts) -> Circuit:
        """``circuit`` with each of ``parts`` in place of what stood in its
        cell."""
        cells = {part.at for part in parts}
        kept = [part for part in circuit.parts if part.at not in cells]
        return Circuit(kept + list(parts), name="storage hall",
                       ports=circuit.ports.values(), nets=circuit.nets,
                       volume=dict(circuit.volume))

    def at(self, frame, cell) -> tuple:
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_a_cell_off_its_rule_is_refused_by_the_replay(self):
        frame = self.FRAMES[1]
        made = hall(3).circuit()
        save = self.written(self.swapped(
            made, Part.repeater((-4, 3, 2), toward="east", delay=1)), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        (fault,) = caught.exception.faults
        self.assertTrue(fault.startswith(
            f"{self.at(frame, (-4, 3, 2))}: holds minecraft:repeater"
            f"[delay=1,"), fault)
        self.assertIn("where the rule has minecraft:repeater[delay=4,",
                      fault)

    def test_the_twin_is_refused_by_the_replay(self):
        frame = self.FRAMES[0]
        save = self.written(hall(3).twin(), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        faults = caught.exception.faults
        self.assertEqual(len(faults), 3)
        for fault in faults:
            self.assertIn(": holds minecraft:repeater[", fault)

    def test_a_gate_emptied_is_refused(self):
        frame = self.FRAMES[1]
        made = hall(3).circuit()
        save = self.written(self.swapped(
            made, Part.hopper((1, 1, 0), into="north", items=[])), frame)
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, frame)
        (fault,) = caught.exception.faults
        self.assertTrue(fault.startswith(
            f"bay 1's gate at {self.at(frame, (1, 1, 0))} holds empty"),
            fault)
        self.assertIn("where its rule keeps 1 gold_ingot", fault)

    def test_no_hall_there_is_refused(self):
        _, save = self.scene()
        with self.assertRaises(Refused) as caught:
            StorageHall.read(save, self.FRAMES[0])
        self.assertIn("where its first stream hopper stands",
                      str(caught.exception))
        with self.assertRaises(NBTError):
            StorageHall.read(save, (10, 70, 20))


class WordTests(unittest.TestCase):

    def test_describe_and_use(self):
        lines = hall(3).describe().splitlines()
        self.assertTrue(lines[0].startswith(
            "A storage hall of 3 bays on minecraft:stone"), lines[0])
        self.assertIn("leave them there", lines[1])
        self.assertIn("An empty cart sent out stays out", lines[2])
        self.assertIn("at run, equivalent or tiled", lines[4])
        self.assertTrue(hall(1).describe().startswith(
            "A storage hall of 1 bay on"))
        words = hall(1).use()
        self.assertNotIn("\n", words)
        for said in ("Press the button at the home end",
                     "comes home on its own", "Leave the 41"):
            self.assertIn(said, words)

    def test_the_module_spells_no_entitys_id(self):
        with open(storage.__file__, encoding="utf-8") as handle:
            source = handle.read()
        named = set(re.findall(r"minecraft:[a-z0-9_/.]+", source))
        self.assertFalse(named & set(item_registry.ENTITY_IDS), named)
        self.assertNotIn(CART, source)


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        rule = hall(2)
        self.assertEqual(rule, hall(2))
        self.assertNotEqual(rule, hall(3))
        self.assertNotEqual(rule, hall(2, casing=ANDESITE))
        self.assertEqual(hash(rule), hash(hall(2)))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.kinds = SAMPLE
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertEqual(repr(rule),
                         f"<StorageHall kinds={(IRON, GOLD)!r} "
                         f"casing=minecraft:stone>")

    def test_at_and_turned_place_the_circuit(self):
        rule = hall(1)
        self.assertEqual(rule.at(3, 64, 5), rule.circuit().at(3, 64, 5))
        frame = Frame((3, 64, 5), "east", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.storage as m; "
             "print(m.StorageHall.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "StorageHall"), done.stderr)


if __name__ == "__main__":
    unittest.main()
