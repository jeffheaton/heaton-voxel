"""Tests for craft.build.machines.itemways' ``ItemSorter``: a line of filter
slices under a stream of hoppers, each sorting one item kind into its own
chest, everything else passing on to an overflow chest -- and its twin.

None of these reads a verdict: what the game answered for the sorter is
its family's fixture's, held by the probe's and the item runs' tests. What
it lays is written out here literally -- its cells by the table of the
rule's docstring, what its block entities hold, its port, net and volume,
its layout digests and its scenario's -- never read back from the code
under test, so a change to any of them, which reruns its family in the
game, fails here by name.

* ``RuleTests`` hold the rule: the ``18 n + 4`` cells of its table, the
  filter's count derived from the comparator's arithmetic, every hopper
  idle, the twin differing in its repeaters alone, its refusals of items
  and of casings, its value semantics and its placement.
* ``TilesTests`` hold the tiles it declares (``Circuit.tiles``): slice 0
  stepped east between the lead and the overflow chest, its kinds the
  item class, one tiling digest at every count of kinds and no tiles on
  the twin; a sorter of four or five kinds built, its stray chosen past
  the four candidates where it sorts them all; and ``proof_of``'s tiled
  path over verdicts and a tiling table made here, never the shipped
  ones -- four kinds ``tiled``, three other kinds or the same in another
  order ``equivalent``, and with no tiling in the table each ``static``.
* ``ScenarioTests`` hold the ``sort`` scenario to the arithmetic of the
  rule's docstring (``HopperBlockEntity``'s timing, javap 26.3): its
  measures for one, two and three kinds, the table literally; its steps
  in that tick order; its stray, never a kind it sorts; and its cases.
* ``TickerTests`` hold what ``scenario.ticker_ordered`` reads of its
  structures: None for each circuit and twin, so the probe and the bench
  run it outside the bench; a sentence naming the lead where a filter
  stands under it; and how the sorter rules out a full filter by what it
  stores -- each filter at 41 of its kind, room to spare, and the gate
  under it locked at ``TransferCooldown`` 0, reading as an idle hopper.
"""

from __future__ import annotations

import copy
import pickle
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.block_facts import CUBE
from typing import NamedTuple

from heaton_voxel.craft.build.machines import itemways, proven, scenario, stock
from heaton_voxel.craft.build.machines.analog import items_for, level_of
from heaton_voxel.craft.build.machines.circuit import Circuit, Net, Port, Tiles
from heaton_voxel.craft.build.machines.itemways import ItemSorter
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import (
    Holds,
    Put,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.contents import Contents, Stack
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError

STONE = "minecraft:stone"
IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
REDSTONE = "minecraft:redstone"
COAL = "minecraft:coal"
COPPER = "minecraft:copper_ingot"
FLINT = "minecraft:flint"
STICK = "minecraft:stick"
KINDS = (IRON, GOLD, REDSTONE)
VERSION = 5023

#: The measures of the rule's docstring, in tick order, written out.
TABLE = {
    1: (("first_0", 32), ("all_0", 728), ("overflow", 856)),
    2: (("first_0", 32), ("first_1", 551), ("all_1", 671), ("all_0", 728),
        ("overflow", 863)),
    3: (("first_0", 32), ("overflow", 38), ("first_1", 551), ("all_1", 671),
        ("all_0", 728), ("first_2", 750), ("all_2", 870)),
}

#: Each circuit's layout digest, and its twin's: a change reruns the
#: family in the game.
DIGESTS = {
    1: ("1d12ebc4ae51c22acf40b47bf28831591f484d0db7c27a5dac92da534c39ea02",
        "bc83617adf46269a1537fb72fd79ed30def6580910b173340ecefc04e0b4bcb9"),
    2: ("cc563fc63ce5af637df1b022ca47784e9fda1d7ca716a4cfcd6d010f439b629b",
        "de5193f62beeaa2b04916a36dd08f0cf100543262ab11f7cc6806c7a8d63ebf1"),
    3: ("f587163b75c11c931a55d6fc5ad30c0229c3420121612c19d42f293049bfaa61",
        "42b60ef5db9271e90b4e682db84730c0447d80dd5d90a28d8a8fd4390c31e29c"),
}

#: The tiling digest every sorter on stone declares, whatever its kinds and
#: however many: its tiles are intent, read by no layout digest, and the
#: tiled proof is pinned to this.
TILING_DIGEST = (
    "085b16eaf6be1b77e82592e2cc361989cbb2b67cc41ea486fdc579a274e95016")

#: Each scenario's digest (``Scenario.digest``), this library's own.
SCENARIO_DIGESTS = {
    1: "e8adfe6fd31e4595865fc3b378ea1925a0da87ca14d81cc8e68f77e271f2b0f0",
    2: "866b702e38c286b16cce3eb9e73b79b2fab8a477b40c64c9199e30a8b2340182",
    3: "0da9d367fccb94f6aadc6f47b99c48d44643208bd1e63f106393ca20da3d135b",
}


def sorter(n: int, casing=STONE) -> ItemSorter:
    return ItemSorter(KINDS[:n], casing=casing)


def table(n: int, twin: bool = False) -> dict:
    """The rule's docstring's table, ``{cell: (block id, properties it
    names)}``, written out for ``n`` kinds."""
    cells = {(-1, 3, 0): ("minecraft:hopper", {"facing": "east",
                                               "enabled": "true"}),
             (-1, 2, 0): (STONE, {}), (n, 2, 0): (STONE, {}),
             (n, 3, 0): ("minecraft:chest", {"facing": "north",
                                             "type": "single"})}
    for i in range(n):
        cells.update({
            (i, 3, 0): ("minecraft:hopper", {"facing": "east",
                                             "enabled": "true"}),
            (i, 2, 0): ("minecraft:hopper", {"facing": "south",
                                             "enabled": "true"}),
            (i, 2, 1): ("minecraft:comparator", {"facing": "north",
                                                 "powered": "true",
                                                 "mode": "compare"}),
            (i, 2, 2): ("minecraft:redstone_wire", {}),
            (i, 2, 3): ("minecraft:redstone_wire", {}),
            (i, 1, 4): ("minecraft:redstone_wire", {}),
            (i, 1, -1): ("minecraft:chest", {"facing": "north",
                                             "type": "single"}),
            (i, 1, 0): ("minecraft:hopper", {"facing": "north",
                                             "enabled": "false"}),
            (i, 1, 1): (STONE, {}), (i, 1, 2): (STONE, {}),
            (i, 1, 3): (STONE, {}), (i, 0, -1): (STONE, {}),
            (i, 0, 0): (STONE, {}),
            (i, 0, 1): ("minecraft:redstone_wall_torch", {"facing": "north",
                                                          "lit": "true"}),
            (i, 0, 2): (STONE, {}),
            (i, 0, 3): ("minecraft:repeater",
                        {"facing": "north" if twin else "south",
                         "delay": "1"}),
            (i, 0, 4): (STONE, {}),
            (i, -1, 3): (STONE, {}),
        })
    return cells


def schematic_cell(circuit, cell) -> tuple:
    """Where ``circuit.to_schematic`` stores local ``cell``."""
    low = circuit.bounds()[0]
    return tuple(c - l for c, l in zip(cell, low))


class RuleTests(unittest.TestCase):

    def test_it_lays_the_cells_of_its_table(self):
        for n in ItemSorter.KINDS:
            for twin in (False, True):
                rule = sorter(n)
                circuit = rule.twin() if twin else rule.circuit()
                with self.subTest(n=n, twin=twin):
                    expected = table(n, twin)
                    self.assertEqual(len(expected), 18 * n + 4)
                    self.assertEqual(sorted(circuit.blocks), sorted(expected))
                    for cell, (name, props) in expected.items():
                        state = circuit.blocks[cell]
                        self.assertEqual(state.name, name, cell)
                        for key, value in props.items():
                            self.assertEqual(state.properties[key], value,
                                             (cell, key))
                    self.assertEqual(circuit.bounds(volume=False),
                                     ((-1, -1, -1), (n, 3, 4)))

    def test_its_layout_digests_are_pinned(self):
        for n, (rule_digest, twin_digest) in DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(sorter(n).circuit().layout_digest(),
                                 rule_digest)
                self.assertEqual(sorter(n).twin().layout_digest(),
                                 twin_digest)

    def test_the_filter_count_is_the_comparators_arithmetic(self):
        """46 is the fewest of one kind a five-slot hopper reads as 3; less
        the four sticks and one more, a filter reads 2 at rest and 3 the
        moment one more of its kind arrives."""
        self.assertEqual(items_for(3, slots=5), 46)
        self.assertEqual(ItemSorter.FILTER_COUNT, 41)
        self.assertEqual(ItemSorter.FILTER_COUNT, items_for(3, slots=5) - 5)
        sticks = [Stack(STICK, 1).named("filter")] * 4
        for count, level in ((41, 2), (42, 3), (64, 3)):
            with self.subTest(count=count):
                held = Contents.hopper([Stack(IRON, count)] + sticks)
                self.assertEqual(held.signal(), level)
        self.assertEqual(level_of(41 + 4, slots=5), 2)

    def test_what_its_block_entities_hold(self):
        rule = sorter(3)
        held = rule.circuit().block_entities
        sticks = tuple((slot, Stack(STICK, 1).named("filter"))
                       for slot in range(1, 5))
        for i, kind in enumerate(KINDS):
            with self.subTest(slice=i):
                self.assertEqual(held[(i, 2, 0)].items,
                                 ((0, Stack(kind, 41)),) + sticks)
                self.assertEqual(held[(i, 1, 0)].items, ((0, Stack(kind, 1)),))
                self.assertEqual(held[(i, 3, 0)].items, ())
                self.assertEqual(held[(i, 1, -1)].items, ())
                self.assertEqual(held[(i, 2, 1)].kind, "minecraft:comparator")
        self.assertEqual(held[ItemSorter.LEAD].items, ())
        self.assertEqual(held[(3, 3, 0)].items, ())
        hoppers = [cell for cell, contents in held.items()
                   if contents.kind == "minecraft:hopper"]
        self.assertEqual(len(hoppers), 10)
        for cell in hoppers:
            self.assertEqual(held[cell].cooldown, 0, cell)

    def test_its_port_net_volume_and_casing_marks(self):
        circuit = sorter(2).circuit()
        self.assertEqual(dict(circuit.ports),
                         {"in": Port("in", (-1, 3, 0), "up", "item_in")})
        self.assertEqual(circuit.nets,
                         (Net("items", ((-1, 3, 0),),
                              ((0, 1, -1), (1, 1, -1), (2, 3, 0)),
                              kind="items"),))
        self.assertEqual(dict(circuit.volume), {
            (-1, 4, 0): "access", (2, 4, 0): "access",
            (0, 2, -1): "access", (1, 2, -1): "access",
            (0, 2, 4): "clear", (1, 2, 4): "clear"})
        stone = sorted(cell for cell, (name, _) in table(2).items()
                       if name == STONE)
        self.assertEqual(sorted(circuit.casing), stone)
        self.assertEqual(circuit.roles, dict.fromkeys(stone, "line"))

    def test_its_named_cells(self):
        rule = sorter(3)
        self.assertEqual(ItemSorter.LEAD, (-1, 3, 0))
        self.assertEqual(rule.streams, ((0, 3, 0), (1, 3, 0), (2, 3, 0)))
        self.assertEqual(rule.filters, ((0, 2, 0), (1, 2, 0), (2, 2, 0)))
        self.assertEqual(rule.gates, ((0, 1, 0), (1, 1, 0), (2, 1, 0)))
        self.assertEqual(rule.chests, ((0, 1, -1), (1, 1, -1), (2, 1, -1)))
        self.assertEqual(rule.overflow, (3, 3, 0))
        self.assertEqual(ItemSorter.SAMPLE, (stock.SORTED_FIRST,
                                             stock.SORTED_SECOND,
                                             stock.SORTED_THIRD))
        self.assertEqual(ItemSorter.SAMPLE, KINDS)
        self.assertEqual(ItemSorter.FILTER_NAME, "filter")
        self.assertEqual(ItemSorter.KINDS, (1, 2, 3))

    def test_the_twin_differs_in_its_repeaters_alone(self):
        for n in ItemSorter.KINDS:
            rule = sorter(n)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(n=n):
                self.assertEqual(sorted(run), sorted(twin))
                differ = sorted(cell for cell in run if run[cell] != twin[cell])
                self.assertEqual(differ, [(i, 0, 3) for i in range(n)])
                self.assertEqual(rule.twin().name,
                                 "item sorter, lock never lifts")
                self.assertEqual(rule.circuit().name, "item sorter")

    def test_items_are_taken_as_whole_ids_in_stream_order(self):
        rule = ItemSorter(["gold_ingot", "minecraft:iron_ingot"], casing=STONE)
        self.assertEqual(rule.items, (GOLD, IRON))
        self.assertEqual(ItemSorter((REDSTONE,), casing=STONE).items,
                         (REDSTONE,))

    def test_items_it_cannot_sort_are_refused(self):
        refused = (
            ((), NBTError, "ItemSorter sorts one kind or more, and was "
                           "given none"),
            ((IRON, "iron_ingot"), NBTError, "names minecraft:iron_ingot twice"),
            ((STICK,), NBTError, "its filters hold four of it"),
            (("minecraft:ender_pearl",), NBTError,
             "stacks to 16: the filter is counted for stacks of 64"),
            (("minecraft:diamond_sword",), NBTError, "stacks to 1"),
            (("minecraft:no_such_thing",), IllegalItem, ""),
            ((IRON, 5), TypeError, "item ids, not 5"),
            (IRON, TypeError, "a sequence of item ids"),
            (None, TypeError, "a sequence of item ids"),
            ({IRON, GOLD}, TypeError, "in stream order"),
            (frozenset((IRON,)), TypeError, "in stream order"),
            (dict.fromkeys((IRON,)), TypeError, "in stream order"),
            ((item for item in (IRON,)), TypeError, "in stream order"),
        )
        for items, error, words in refused:
            with self.subTest(items=items):
                with self.assertRaises(error) as caught:
                    ItemSorter(items, casing=STONE)
                self.assertIn(words, str(caught.exception))

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:smooth_stone", "minecraft:stone_bricks",
                       "minecraft:oak_planks", BlockState(STONE),
                       (STONE, {})):
            with self.subTest(casing=casing):
                self.assertEqual(ItemSorter((IRON,), casing=casing).casing,
                                 BlockState(casing if isinstance(casing, str)
                                            else STONE).canonical())

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        with self.assertRaises(NBTError) as caught:
            ItemSorter((IRON,), casing="minecraft:glass")
        self.assertIn("ItemSorter refuses casing=minecraft:glass: it carries "
                      "no signal", str(caught.exception))

    def test_a_casing_no_wall_torch_hangs_on_is_refused_by_its_own_row(self):
        """No block the game has conducts, plays the role ``line`` and holds
        no torch on its north side, so the row is reached with the facts
        made to say so."""
        lame = CUBE._replace(sturdy=CUBE.sturdy & ~(1 << 2))
        self.assertFalse(lame.holds("north"))
        self.assertTrue(lame.holds("south"))
        with mock.patch.object(itemways, "facts", lambda *a, **k: lame):
            with self.assertRaises(NBTError) as caught:
                ItemSorter((IRON,), casing=STONE)
        self.assertIn("ItemSorter refuses casing=minecraft:stone: a wall "
                      "torch does not hang on it", str(caught.exception))

    def test_a_casing_the_role_line_refuses_is_refused_in_its_words(self):
        for casing in ("minecraft:sand", "minecraft:redstone_block",
                       "minecraft:air"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    ItemSorter((IRON,), casing=casing)
                self.assertIn(f"ItemSorter refuses casing={casing}",
                              str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    ItemSorter((IRON,), casing=casing)

    def test_a_block_the_game_lacks_or_text_that_does_not_parse(self):
        with self.assertRaises(IllegalBlock):
            ItemSorter((IRON,), casing="minecraft:no_such_block")
        with self.assertRaises(ValueError):
            ItemSorter((IRON,), casing="minecraft:stone[")

    def test_equal_by_items_and_casing_however_they_are_spelled(self):
        self.assertEqual(ItemSorter(["iron_ingot"], casing=STONE),
                         ItemSorter((IRON,), casing=BlockState(STONE)))
        self.assertEqual(hash(ItemSorter(["iron_ingot"], casing=STONE)),
                         hash(ItemSorter((IRON,), casing=(STONE, {}))))
        self.assertNotEqual(sorter(2), ItemSorter((GOLD, IRON), casing=STONE))
        self.assertNotEqual(sorter(1),
                            sorter(1, casing="minecraft:smooth_stone"))
        self.assertEqual(repr(sorter(1)),
                         "<ItemSorter items=('minecraft:iron_ingot',) "
                         "casing=minecraft:stone>")

    def test_immutable_and_copied_as_itself(self):
        rule = sorter(2)
        with self.assertRaises(AttributeError):
            rule.items = (IRON,)
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        rule = sorter(3)
        rule.circuit()
        back = pickle.loads(pickle.dumps(rule))
        self.assertEqual(back, rule)
        self.assertEqual(back.circuit().layout_digest(), DIGESTS[3][0])

    def test_its_circuits_are_built_once_a_value(self):
        rule = sorter(1)
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = sorter(2)
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        frame = Frame((5, 64, -7), facing="west", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(ItemSorter.LEAD),
                         (-1, 4, 0))

    def test_the_parts_it_is_made_of_are_parts(self):
        """The filter's hopper as one ``Part.hopper`` writes it: its kind,
        then four sticks, one a slot, at ``TransferCooldown`` 0."""
        rule = sorter(1)
        filter_part = next(part for part in rule.circuit().parts
                           if part.at == (0, 2, 0))
        made = Part.hopper((0, 2, 0), into="south",
                           items=[Stack(IRON, 41)]
                           + [Stack(STICK, 1).named("filter")] * 4)
        self.assertEqual(filter_part, made)

    def test_the_docstring_says_where_it_came_from_and_what_it_is_honest_about(
            self):
        doc = " ".join(ItemSorter.__doc__.split())
        for words in ('Minecraft Wiki, "Tutorial: Hopper", item sorter',
                      "Nothing was downloaded or copied",
                      "javap 26.3",
                      "Ours are five things",
                      "It sorts while the line runs free",
                      "Items go in at the lead only",
                      "Single chests, 27 stacks a kind",
                      "a sorter of four or more kinds is ``tiled``",
                      "the same kinds in another order, ``equivalent``",
                      "The static checks do not judge its items net",
                      "show one ticker order",
                      "No full filter, by what it stores",
                      "written at ``TransferCooldown`` 0 and locked",
                      "behind a full sort chest and a full gate",
                      "the gate beside it fills first",
                      "until it holds 320",
                      "so it keeps what it took",
                      "that slice sorts everything",
                      "Read off the bytecode, not run"):
            with self.subTest(words=words):
                self.assertIn(words, doc)


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it
    (``proof.py``'s module docstring)."""

    counts: tuple
    placed: tuple
    fillings: tuple


#: Kinds past the catalog's three, each stacking to 64.
MORE = (COPPER, COAL)


def frames():
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in scenario.FRAMES]


def made_verdicts(n: int) -> dict:
    """A pass of ``sort`` for the sorter of the first ``n`` sample kinds at
    each of the eight frames and all 256 hash classes, positional as a
    layout holding dust is, each pinned to its turned layout's own digest,
    as a run of the game would pin it -- made here, never read."""
    made = sorter(n).circuit()
    sort, = sorter(n).scenarios()
    found = []
    for frame in frames():
        found.append(proven.Verdict(
            facing=frame.facing, mirrored=frame.mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("sort",), scenario_digests=(sort.digest(),),
            failed=None, rule=f"item_sorter_{n}", family="sorters",
            placed=made.turned(frame).placed_digest(), deterministic=True,
            launches=2, repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def made_tilings() -> dict:
    """The tiling of one, two and three kinds as a run of each would record
    it: each count's pin, each frame's placed tiling digest, and the three
    fillings that passed, one a sample kind."""
    made = sorter(1).circuit()
    placed = tuple((frame.facing, frame.mirrored,
                    made.turned(frame).placed_tiling_digest())
                   for frame in frames())
    counts = tuple((n, sorter(n).circuit().layout_digest())
                   for n in ItemSorter.KINDS)
    fillings = tuple(sorted({filling for n in ItemSorter.KINDS
                             for filling in unit_fillings(
                                 sorter(n).circuit())}))
    return {made.tiling_digest(): Tiling(counts, placed, fillings)}


class TilesTests(unittest.TestCase):

    def test_its_tiles_are_slice_0_stepped_east_between_lead_and_overflow(
            self):
        """The unit is slice 0's 18 cells of the table and the two its
        volume keeps; the tail the overflow chest, the casing under it and
        the access over it; the item class its kinds; so the head is the
        lead, the casing under it and the access over it."""
        unit = tuple(sorted({cell for cell in table(1) if cell[0] == 0}
                            | {(0, 2, -1), (0, 2, 4)}))
        self.assertEqual(len(unit), 20)
        for kinds in (KINDS[:1], KINDS[:2], KINDS, KINDS + MORE):
            n = len(kinds)
            circuit = ItemSorter(kinds, casing=STONE).circuit()
            with self.subTest(n=n):
                self.assertEqual(circuit.tiles, Tiles(
                    n, (1, 0, 0), unit,
                    tuple(sorted(((n, 3, 0), (n, 2, 0), (n, 4, 0)))),
                    tuple(sorted(kinds))))
                copies = {(x + k, y, z) for x, y, z in unit
                          for k in range(n)}
                held = set(circuit.blocks) | set(circuit.volume)
                self.assertEqual(held - copies - set(circuit.tiles.tail),
                                 {(-1, 3, 0), (-1, 2, 0), (-1, 4, 0)})
        self.assertEqual(ItemSorter.STEP, (1, 0, 0))

    def test_the_twin_declares_none(self):
        for n in ItemSorter.KINDS:
            with self.subTest(n=n):
                self.assertIsNone(sorter(n).twin().tiles)
                self.assertIsNone(sorter(n).twin().tiling_digest())

    def test_its_tiling_digest_is_one_at_every_count_and_kind(self):
        """One digest at one to five kinds and whatever kinds they are --
        the class says each as its stack size -- and another on another
        casing, which the tiling text says as itself; the layout digests
        stay the ones the game ran (:data:`DIGESTS`)."""
        for kinds in (KINDS[:1], KINDS[:2], KINDS, KINDS + MORE[:1],
                      KINDS + MORE, (COPPER, REDSTONE),
                      tuple(reversed(KINDS))):
            with self.subTest(kinds=kinds):
                circuit = ItemSorter(kinds, casing=STONE).circuit()
                self.assertEqual(circuit.tiling_digest(), TILING_DIGEST)
                self.assertEqual(circuit.placed_tiling_digest(), TILING_DIGEST)
        bricks = ItemSorter(KINDS, casing="minecraft:stone_bricks").circuit()
        self.assertNotEqual(bricks.tiling_digest(), TILING_DIGEST)
        for n, (rule_digest, _) in DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(sorter(n).circuit().layout_digest(),
                                 rule_digest)

    def test_a_sorter_of_four_or_five_kinds_is_built(self):
        """Past the catalog's three: the cells of the table at that count,
        every hopper's block entity its slice's kind, each unit filled with
        its own kind, and a scenario of the same function of its items."""
        for kinds in (KINDS + MORE[:1], KINDS + MORE):
            n = len(kinds)
            rule = ItemSorter(kinds, casing=STONE)
            circuit = rule.circuit()
            with self.subTest(n=n):
                self.assertEqual(rule.items, kinds)
                self.assertEqual(len(circuit.blocks), 18 * n + 4)
                self.assertEqual(sorted(circuit.blocks), sorted(table(n)))
                self.assertEqual(unit_fillings(circuit),
                                 tuple((kind,) for kind in kinds))
                self.assertEqual(circuit.block_entities[rule.gates[-1]],
                                 Contents.hopper([Stack(kinds[-1], 1)],
                                                 cooldown=0))
                sort, = rule.scenarios()
                self.assertEqual(sort.name, "sort")
                self.assertNotIn(rule.stray, kinds)

    def test_a_sorter_of_every_candidate_strays_with_the_first_item_left(
            self):
        """Sorting all four candidates -- the two strays and the first two
        sample kinds -- its stray is the first item the game has, in id
        order, that stacks to 64 and is neither among its kinds nor the
        filter's stick."""
        kinds = (stock.STRAY, stock.STRAY_ELSE, stock.SORTED_FIRST,
                 stock.SORTED_SECOND)
        rule = ItemSorter(kinds, casing=STONE)
        expected = next(item for item in sorted(itemways.ITEM_IDS)
                        if item not in kinds and item != stock.FILTER
                        and itemways.stack_size(item) == 64)
        self.assertEqual(rule.stray, expected)
        self.assertNotIn(rule.stray, kinds)
        fed = {step.item for step in rule.scenarios()[0].steps
               if isinstance(step, Put)}
        self.assertEqual(fed, {rule.stray} | set(kinds[:3]))
        measured = {name for name in rule.measures() if name != "overflow"}
        self.assertEqual(measured, {f"{which}_{i}" for which in ("first",
                                                                 "all")
                                    for i in range(3)})

    def test_a_sorter_of_every_item_that_stacks_to_64_has_no_stray(self):
        """Sorting every item that stacks to 64 but the filter's stick, it
        has nothing left to feed as a stray, and says so rather than
        raising a bare ``StopIteration``."""
        kinds = [item for item in sorted(itemways.ITEM_IDS)
                 if item != stock.FILTER
                 and itemways.stack_size(item) == 64]
        rule = ItemSorter(kinds, casing=STONE)
        with self.assertRaisesRegex(NBTError, "nothing is left to feed it "
                                              "as a stray"):
            rule.stray

    def look(self, rule: ItemSorter, frame: Frame, tilings: dict):
        """``proof_of`` for ``rule`` placed by ``frame``'s turn at an
        interior site of class 137, over the verdicts of one, two and three
        kinds and ``tilings``, as the writer asks it."""
        corner = (65536 * 8 + 2000 + 9 - 31 * 64, 64, 0)
        at_origin = rule.circuit().turned(frame)
        origin = tuple(want - have
                       for want, have in zip(corner, at_origin.corner()))
        placed = rule.circuit().turned(Frame(origin, frame.facing,
                                             mirrored=frame.mirrored))
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        self.assertEqual(scenario.site_class(placed.corner(), size), 137)
        verdicts = {}
        for n in ItemSorter.KINDS:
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

    def test_four_kinds_are_tiled_in_every_frame(self):
        rule = ItemSorter(KINDS + MORE[:1], casing=STONE)
        for frame in frames():
            with self.subTest(frame=frame):
                found = self.look(rule, frame, made_tilings())
                self.assertEqual((found.level, found.reason), ("tiled", ""),
                                 str(found))
                self.assertIn("this count, 4, did not run", str(found))

    def test_other_kinds_or_order_at_a_count_that_ran_are_equivalent(self):
        """Copper for gold, or the three sample kinds reversed: units of
        the class, three fillings having passed, at a count the game ran."""
        for kinds in ((IRON, COPPER, REDSTONE), tuple(reversed(KINDS))):
            rule = ItemSorter(kinds, casing=STONE)
            for frame in frames()[::3]:
                with self.subTest(kinds=kinds, frame=frame):
                    found = self.look(rule, frame, made_tilings())
                    self.assertEqual(found.level, "equivalent", str(found))

    def test_with_no_tiling_in_the_table_each_is_static(self):
        for kinds in (KINDS + MORE[:1], (IRON, COPPER, REDSTONE)):
            with self.subTest(kinds=kinds):
                found = self.look(ItemSorter(kinds, casing=STONE),
                                  frames()[0], {})
                self.assertEqual(found.level, "static", str(found))


class ScenarioTests(unittest.TestCase):

    def test_its_measures_are_the_arithmetic_of_its_table(self):
        for n, expected in TABLE.items():
            with self.subTest(n=n):
                self.assertEqual(tuple(sorter(n).measures().items()), expected)

    def test_its_one_scenario_is_sort_step_for_step(self):
        for n in ItemSorter.KINDS:
            rule = sorter(n)
            found = rule.scenarios()
            with self.subTest(n=n):
                self.assertEqual(len(found), 1)
                sort = found[0]
                self.assertEqual(sort.name, "sort")
                self.assertEqual(sort.digest(), SCENARIO_DIGESTS[n])
                self.assertIs(found[0], sorter(n).scenarios()[0])
                self.assertEqual(sort.steps, self.written(n))

    @staticmethod
    def written(n: int) -> tuple:
        """The ``sort`` scenario of the design written out by hand for ``n``
        kinds, its measured steps in :data:`TABLE`'s order."""
        lead, overflow = (-1, 3, 0), (n, 3, 0)
        second = KINDS[1] if n >= 2 else COAL
        third = KINDS[2] if n >= 3 else COAL
        feed = ((COAL, 3), (IRON, 64), (second, 16), (IRON, 8), (third, 16))
        strays = sum(count for item, count in feed if item == COAL)
        totals = {IRON: 72, GOLD: 16, REDSTONE: 16}
        within = 1 + 8 * 106 + 7 * (n + 1) + 40
        steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
        steps += [Put(lead, item, count, slot=slot)
                  for slot, (item, count) in enumerate(feed)]
        for name, _ in TABLE[n]:
            if name == "overflow":
                steps.append(Holds(overflow, None, strays, within=within,
                                   name=name))
            else:
                which, i = name.split("_")
                kind = KINDS[int(i)]
                steps.append(Holds((int(i), 1, -1), kind,
                                   1 if which == "first" else totals[kind],
                                   within=within, name=name))
        steps.append(Wait(40))
        steps += [Holds((i, 1, -1), None, totals[KINDS[i]]) for i in range(n)]
        for i in range(n):
            steps += [Holds((i, 2, 0), KINDS[i], 41),
                      Holds((i, 2, 0), None, 45)]
        steps += [Holds((i, 1, 0), None, 1) for i in range(n)]
        steps += [Holds((i, 3, 0), None, 0) for i in range(n)]
        steps += [Holds(lead, None, 0), Holds(overflow, None, strays),
                  Unchanged("rest", name="restored")]
        return tuple(steps)

    def test_every_window_holds_the_last_item_and_forty_ticks_more(self):
        for n, measures in TABLE.items():
            last_push = 1 + 8 * (107 - 1)
            with self.subTest(n=n):
                for name, tick in measures:
                    self.assertLess(tick, last_push + 7 * (n + 1) + 40, name)

    def test_its_stray_is_never_a_kind_it_sorts(self):
        cases = (((IRON,), COAL), ((COAL,), FLINT), ((COAL, FLINT), IRON),
                 ((COAL, FLINT, IRON), GOLD), ((FLINT, COAL), IRON),
                 ((IRON, GOLD, REDSTONE), COAL))
        for items, stray in cases:
            rule = ItemSorter(items, casing=STONE)
            with self.subTest(items=items):
                self.assertEqual(rule.stray, stray)
                self.assertNotIn(rule.stray, rule.items)
                fed = {step.item for step in rule.scenarios()[0].steps
                       if isinstance(step, Put)}
                self.assertIn(stray, fed)
                self.assertLessEqual(fed - set(rule.items), {stray})

    def test_a_sorter_of_both_strays_sorts_them_and_overflows_a_third(self):
        """Fed three of its stray, then its kinds, then 16 of the stray
        again in the third kind's place: 19 in the overflow chest, at the
        times of two kinds."""
        rule = ItemSorter((stock.STRAY, stock.STRAY_ELSE), casing=STONE)
        self.assertEqual(rule.stray, stock.SORTED_FIRST)
        self.assertEqual(tuple(rule.measures().items()), TABLE[2])
        holds = [step for step in rule.scenarios()[0].steps
                 if isinstance(step, Holds) and step.name == "overflow"]
        self.assertEqual([(step.at, step.item, step.count) for step in holds],
                         [((2, 3, 0), None, 19)])

    def test_its_cases_are_the_sorter_to_pass_and_one_slices_twin_to_fail(
            self):
        one = sorter(1)
        self.assertEqual([(case, expect) for case, _, _, expect in one.cases()],
                         [("item_sorter_1", "pass"),
                          ("item_sorter_1_twin", "fail")])
        case = one.cases()
        self.assertIs(case[0][1], one.circuit())
        self.assertIs(case[1][1], one.twin())
        self.assertEqual(case[0][2], one.scenarios())
        self.assertEqual(case[1][2], one.scenarios())
        for n in (2, 3):
            with self.subTest(n=n):
                found = sorter(n).cases()
                self.assertEqual([(c, e) for c, _, _, e in found],
                                 [(f"item_sorter_{n}", "pass")])


class TickerTests(unittest.TestCase):

    def test_its_structures_are_not_ticker_ordered(self):
        for n in ItemSorter.KINDS:
            rule = sorter(n)
            for circuit in (rule.circuit(), rule.twin()):
                with self.subTest(n=n, name=circuit.name):
                    self.assertIsNone(scenario.ticker_ordered(
                        circuit.to_schematic(VERSION)))

    def test_nor_is_one_turned(self):
        frame = Frame((0, 64, 0), facing="east", mirrored=True)
        placed = sorter(3).turned(frame)
        self.assertIsNone(scenario.ticker_ordered(placed.to_schematic(VERSION)))

    def test_a_sorter_whose_lead_has_a_filter_under_it_is_named(self):
        """With a hopper under the lead in place of its casing, the lead's
        own push races that hopper's pull for a stack put in by hand: the
        lead is no tap, and the sentence names it."""
        circuit = sorter(2).circuit()
        parts = [part for part in circuit.parts if part.at != (-1, 2, 0)]
        parts.append(Part.hopper((-1, 2, 0), into="south",
                                 items=[Stack(IRON, 41)]))
        raced = Circuit(parts, name="item sorter, lead over a filter",
                        ports=list(circuit.ports.values()),
                        nets=circuit.nets, volume=dict(circuit.volume))
        schematic = raced.to_schematic(VERSION)
        found = scenario.ticker_ordered(schematic)
        self.assertIsNotNone(found)
        self.assertIn(str(schematic_cell(raced, ItemSorter.LEAD)), found)

    def test_it_rules_out_a_full_filter_by_what_it_stores(self):
        """Each filter is stored with 41 of its kind in its first slot and
        four named sticks, room to spare for its kind; the gate under it is
        stored locked at ``TransferCooldown`` 0, reading as an idle hopper
        holding its one item -- so nothing drains a filter on a stored
        schedule and no filter stands full."""
        for n in ItemSorter.KINDS:
            rule = sorter(n)
            circuit = rule.circuit()
            schematic = circuit.to_schematic(VERSION)
            for i, kind in enumerate(rule.items):
                with self.subTest(n=n, slice=i):
                    stored = schematic.block_entities[
                        schematic_cell(circuit, rule.filters[i])]
                    held = Contents.read(stored, VERSION)
                    self.assertEqual(held.kind, "minecraft:hopper")
                    self.assertFalse(held.raw)
                    self.assertEqual(held.cooldown, 0)
                    first = dict(held.items)[0]
                    self.assertEqual((first.item, first.count), (kind, 41))
                    self.assertLess(first.count, 64)
                    self.assertEqual(len(held.items), 5)

                    gate = schematic_cell(circuit, rule.gates[i])
                    stored = schematic.block_entities[gate]
                    held = Contents.read(stored, VERSION)
                    self.assertEqual(held.kind, "minecraft:hopper")
                    self.assertFalse(held.raw)
                    self.assertEqual(held.cooldown, 0)
                    self.assertEqual(held.items, ((0, Stack(kind, 1)),))
                    self.assertEqual(
                        circuit.blocks[rule.gates[i]].properties["enabled"],
                        "false")
                    self.assertIsNotNone(scenario._idle_hopper(
                        schematic, gate, empty=False))


if __name__ == "__main__":
    unittest.main()
