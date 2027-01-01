"""Logic with no dust: the idioms such a machine is drawn from, settled in the
static model, and the checks ``machines/logic.py`` holds a layout to.

Nothing here has run in the game: every answer is ``craft.redstone``'s, which
its own fixture holds to the jar, or the replay's, which is held to that.
"""

from __future__ import annotations

import itertools
import unittest
from unittest import mock

from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.build.machines import logic
from heaton_voxel.craft.build.machines.circuit import Circuit
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.scenario import POSITIONAL_BLOCKS
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError


def drawn(*levels, at=(0, 0, 0), casing="minecraft:stone"):
    """Decks one over another, the lowest first, all from one corner."""
    x, y, z = at
    return tuple(part for up, rows in enumerate(levels)
                 for part in logic.deck(rows, (x, y + up, z), casing=casing))


def without(parts, *cells):
    return tuple(part for part in parts if part.at not in cells)


class Settled:
    """Parts settled with some levers thrown."""

    def __init__(self, parts):
        self.cells = {part.at: next(iter(part.cells.values()))
                      for part in parts}
        self.view = PlanView.of(self.cells, block_entities={
            part.at: part.contents.tag() for part in parts
            if part.contents is not None})

    def with_thrown(self, *levers):
        found = redstone.settle(self.view, sorted(self.cells), forced={
            lever: redstone.worked(self.cells[lever]) for lever in levers})
        self.settled = found
        return self

    def unknown(self):
        return [cell for cell, state in self.settled.states.items()
                if isinstance(state, redstone.Unknown)]

    def lit(self, cell):
        return self.settled.states[cell].properties["lit"] == "true"

    def power(self, cell):
        """The strong power reaching a block, which is what it hands on."""
        view = PlanView.of({**self.cells, **self.settled.states},
                           block_entities={
                               at: Part.comparator(at, toward="north",
                                                   output=out).contents.tag()
                               for at, out in self.settled.outputs})
        return redstone.strong_into(view, cell)


def rest_faults(parts):
    what = Settled(parts)
    return redstone.rest_state(what.view, sorted(what.cells)).faults


FLOOR = ("#########",)

#: Stage 1, the lift, the pinwheel and both its outputs carried back, the
#: propagate term, the AND term and their join: the front half of the
#: arithmetic unit's slice, 75 parts, drawn at the rest with every lever off.
#: The levers of the lowest level stand in for the lines that run the
#: machine's length.
FRONT_AT = (-2, 0, -6)
FRONT = (
    (
        "........",
        "....2...",
        "....#...",
        ".26#....",
        ".#......",
        ".#......",
        ".#.#....",
        ".##.....",
        "..#.....",
        "..8.....",
    ),
    (
        "........",
        "...##...",
        "..##*##.",
        "..#*#..#",
        ".*.#....",
        ".V..#..#",
        "#e#}#r#.",
        "8>N.###.",
        "..*..##.",
        "........",
    ),
    (
        "....#...",
        "..#eN...",
        "..^A#<<#",
        "..^#^..^",
        "..#<#..#",
        "....^..^",
        "....##e#",
        "....^v^.",
        "....#w5.",
        "........",
    ),
)
A, B = (4, 2, 2), (-2, 1, 1)
NOT_SUB = ((0, 0, 3), (-1, 0, -3))
XOR, AND = (2, 0, -5), (0, 0, -3)
#: The blocks over its torches that are those torches' outputs: the lift, and
#: the xor and the and line's taps.
FRONT_OUTPUTS = ((3, 2, 0), (2, 2, -4), (1, 2, -3))
#: Where Y, G and K are read.
Y, G, K = (2, 2, -6), (0, 2, -5), (5, 2, -4)


def front():
    return drawn(*FRONT, at=FRONT_AT)


def front_levers(a, b, not_sub, xor, and_):
    return ((A,) * a + (B,) * b + NOT_SUB * not_sub + (XOR,) * xor
            + (AND,) * and_)


class DeckTests(unittest.TestCase):

    def test_every_glyph_is_the_part_it_says(self):
        rows = ["".join(logic.GLYPHS)]
        parts = logic.deck(rows, (10, 3, -2))
        self.assertEqual(len(parts), len(logic.GLYPHS))
        for dx, (part, (kind, how)) in enumerate(zip(parts,
                                                     logic.GLYPHS.values())):
            self.assertEqual(part.at, (10 + dx, 3, -2))
            want = (Part.block(part.at, "minecraft:stone", casing="line")
                    if kind == "block" else getattr(Part, kind)(part.at, **how))
            self.assertEqual(part, want)
        self.assertEqual(len({(part.kind, str(part.intent)) for part in parts}),
                         len(logic.GLYPHS), "two glyphs for one part")

    def test_a_glyph_points_the_way_it_looks(self):
        def state(char):
            (part,) = logic.deck([char])
            return next(iter(part.cells.values())).properties
        # A diode's facing is its input side.
        for char, facing in zip("^v><AV}{nsewNSEW",
                                ("south", "north", "west", "east") * 4):
            self.assertEqual(state(char)["facing"], facing, char)
        # A wall torch and a wall lever face away from what they hang on.
        for char, facing in zip("udrlUDRL", ("north", "south", "east",
                                             "west") * 2):
            self.assertEqual(state(char)["facing"], facing, char)
        for char, facing in zip("82649137", ("south", "north", "west",
                                             "east") * 2):
            self.assertEqual((state(char)["face"], state(char)["facing"]),
                             ("wall", facing), char)
        for char in "50":
            self.assertEqual(state(char)["face"], "floor")

    def test_lit_and_unlit_are_apart(self):
        for dark, on in (("^v><nsew", "AV}{NSEW"), ("oudrl", "*UDRL"),
                         ("58264", "09137"), ("%", "@")):
            for off, lit in zip(dark, on):
                (one,), (two,) = logic.deck([off]), logic.deck([lit])
                first = next(iter(one.cells.values())).properties
                second = next(iter(two.cells.values())).properties
                differ = {key for key in first if first[key] != second[key]}
                self.assertEqual(differ, {"powered"} if "powered" in first
                                 else {"lit"}, (off, lit))
                self.assertIn("false", first.values())
        self.assertEqual(logic.deck(["N"])[0].intent["output"], 15)
        self.assertEqual(logic.deck(["n"])[0].intent["output"], 0)

    def test_rows_run_south_and_empty_cells_are_left_out(self):
        parts = logic.deck(["#", ". #"], (1, 2, 3), casing="minecraft:andesite",
                           role=False)
        self.assertEqual([part.at for part in parts], [(1, 2, 3), (3, 2, 4)])
        self.assertEqual([part.describe() for part in parts],
                         [Part.block(part.at, "minecraft:andesite").describe()
                          for part in parts])
        self.assertFalse(parts[0].casing)
        self.assertEqual(logic.deck(["#"])[0].role, "line")

    def test_what_is_no_deck_is_refused(self):
        with self.assertRaisesRegex(NBTError, r"'\+' at \(1, 0, 1\)"):
            logic.deck(["#", "#+"])
        with self.assertRaisesRegex(NBTError, "one string a row"):
            logic.deck("#>#")
        with self.assertRaisesRegex(NBTError, "row 1 of the deck is 7"):
            logic.deck(["#", 7])


class IdiomTests(unittest.TestCase):
    """Each way of carrying a signal with no dust, as the model settles it."""

    def assertLamp(self, parts, lamp, want):
        """``want``: ``{levers thrown: whether the lamp is lit}``."""
        what = Settled(parts)
        for levers, lit in want.items():
            what.with_thrown(*levers)
            self.assertEqual(what.unknown(), [])
            self.assertEqual(what.settled.unjudged, ())
            self.assertIs(what.lit(lamp), lit, levers)

    def test_a_wire_is_repeater_block_repeater(self):
        parts = drawn(FLOOR, ("#>#>%",), ("5",))
        self.assertLamp(parts, (4, 1, 0), {(): False, ((0, 2, 0),): True})
        # A block powers no block, so a wire of blocks carries nothing past
        # the one the lever stands on.
        self.assertLamp(drawn(FLOOR, ("##>#%",), ("5",)), (4, 1, 0),
                        {((0, 2, 0),): False})

    def test_two_diodes_facing_one_block_are_an_or(self):
        parts = drawn(("#####",), ("5>#<5",)) + (
            Part.lamp((2, 1, 1)),)
        west, east = (0, 1, 0), (4, 1, 0)
        self.assertLamp(parts, (2, 1, 1), {
            (): False, (west,): True, (east,): True, (west, east): True})

    def test_a_standing_torch_lifts_a_signal_inverted(self):
        parts = drawn(FLOOR, ("5>#",), ("..*#",), ("..#}@",))
        self.assertLamp(parts, (4, 3, 0), {(): True, ((0, 1, 0),): False})

    def test_a_wall_torch_powers_the_block_over_it(self):
        parts = drawn(FLOOR, ("5>#R#",), ("...#}@",))
        self.assertLamp(parts, (5, 2, 0), {(): True, ((0, 1, 0),): False})

    def test_a_torch_in_line_is_a_not(self):
        parts = drawn(FLOOR, ("5>#R}#@",))
        self.assertLamp(parts, (6, 1, 0), {(): True, ((0, 1, 0),): False})

    def test_a_comparator_is_its_rear_and_neither_side(self):
        parts = drawn(("..#..", "..#..", "#####", "..#..", "..#.."),
                      ("..#..", "..v..", ".5e#%", "..^..", "..#.."),
                      ("..5..", ".....", ".....", ".....", "..5.."))
        self.assertEqual(logic.faults(parts, feeds={(4, 1, 2): [(3, 1, 2)]}),
                         ())
        rear, north, south = (1, 1, 2), (2, 2, 0), (2, 2, 4)
        want = {}
        for r, n, s in itertools.product((0, 1), repeat=3):
            want[(rear,) * r + (north,) * n + (south,) * s] = \
                bool(r and not n and not s)
        self.assertEqual(len(want), 8)
        self.assertLamp(parts, (4, 1, 2), want)

    def test_a_comparators_side_reads_no_block_and_no_torch(self):
        rear, over = (1, 1, 1), (2, 2, 0)
        parts = drawn(("..#", "#####"), ("..#", ".5e#%"), ("..5",))
        self.assertLamp(parts, (4, 1, 1), {(rear, over): True, (rear,): True,
                                           (over,): False})
        parts = drawn(("..#", "#####"), ("..*", ".5e#%"))
        self.assertLamp(parts, (4, 1, 1), {(rear,): True, (): False})

    def test_a_comparators_rear_reads_a_torchs_cell(self):
        parts = drawn(FLOOR, ("#RE#@",), ("5",))
        self.assertLamp(parts, (4, 1, 0), {(): True, ((0, 2, 0),): False})
        self.assertEqual(rest_faults(parts), ())

    def test_the_chain_cell(self):
        """``(nc - g) + k``, or on whatever they are while the line is off."""
        nc, g, k, line = (2, 3, 0), (1, 3, 2), (0, 3, 2), (0, 0, 1)
        parts = drawn(("..#", "..8"), ("..*",), (".{#w#", "..^^", "..##"),
                      ("....5", "", "..55"), at=(-2, 0, 0)) + (
            Part.lamp((-2, 2, 0)), Part.block((-1, 1, 0), "minecraft:stone"),
            Part.block((1, 1, 0), "minecraft:stone"),
            Part.block((0, 1, 1), "minecraft:stone"),
            Part.block((1, 1, 1), "minecraft:stone"))
        self.assertEqual(logic.faults(parts, outputs=[(0, 2, 0)], feeds={
            (-2, 2, 0): [(-1, 2, 0)]}), ())
        want = {}
        for on in itertools.product((0, 1), repeat=4):
            thrown = tuple(cell for cell, each in zip((nc, g, k, line), on)
                           if each)
            want[thrown] = bool((on[0] and not on[1]) or on[2] or not on[3])
        self.assertLamp(parts, (-2, 2, 0), want)

    #: Two pads -- a block with a torch on it and torches on its sides, each
    #: a source of its inversion a level up -- feeding a cross-fed pair of
    #: comparators, whose or is the exclusive or of the two.
    PADS = (("..2..", "..#..", "..#..", "6##..", ".D##.", "...#.", "...8."),
            (".....", "..*..", "..V..", ".*e#%", ".#}n.", "...*."))

    def test_two_pads_and_a_cross_fed_pair_are_an_exclusive_or(self):
        parts = drawn(*self.PADS, at=(-3, 2, -3))
        self.assertEqual(rest_faults(parts), ())
        self.assertEqual(logic.faults(parts, outputs=[(-2, 3, 1)], feeds={
            (1, 3, 0): [(0, 3, 0)]}), ())
        p, q = ((-3, 2, 0),), ((0, 2, 3), (-1, 2, -3))
        self.assertLamp(parts, (1, 3, 0),
                        {(): False, p: True, q: True, p + q: False})

    def test_the_front_half_at_every_input(self):
        """The pinwheel among it: ``G`` is a and b', ``K`` is neither, and
        both leave by the back."""
        parts = front()
        self.assertEqual(len(parts), 75)
        self.assertEqual(rest_faults(parts), ())
        what = Settled(parts)
        for a, b, not_sub, xor, and_ in itertools.product((0, 1), repeat=5):
            what.with_thrown(*front_levers(a, b, not_sub, xor, and_))
            self.assertEqual((what.unknown(), what.settled.unjudged), ([], ()))
            other = b ^ (1 - not_sub)
            generate, kill = a & other, (1 - a) & (1 - other)
            propagates_not = generate | kill | (1 - xor)
            self.assertEqual(
                (what.power(Y), what.power(G), what.power(K)),
                (15 * (propagates_not & (1 - (generate & and_))),
                 15 * generate, 15 * kill), (a, b, not_sub, xor, and_))


class RoundLimitTests(unittest.TestCase):

    @staticmethod
    def wire(repeaters):
        length = 2 * repeaters + 2
        return (drawn(("#" * (length + 1),), ("6" + "#>" * repeaters + "#%",),
                      at=(-1, 0, 0)), (length - 1, 1, 0))

    def test_the_settle_follows_63_elements_and_no_more(self):
        self.assertEqual(logic.SETTLED_ELEMENTS, 63)
        parts, lamp = self.wire(63)
        what = Settled(parts).with_thrown((-1, 1, 0))
        self.assertEqual((what.unknown(), what.lit(lamp)), ([], True))
        self.assertEqual(what.settled.rounds, 64)
        self.assertEqual(logic.longest(parts, [(-1, 1, 0)], [lamp])[:2],
                         (126, 63))
        parts, lamp = self.wire(64)
        what = Settled(parts).with_thrown((-1, 1, 0))
        self.assertIn(lamp, what.unknown())
        self.assertIn("64 rounds", str(what.settled.unjudged))
        self.assertEqual(logic.longest(parts, [(-1, 1, 0)], [lamp]).elements, 64)


class LeverStoredOnTests(unittest.TestCase):
    """A gate held open by a lever written on leaves its net reached."""

    @staticmethod
    def gated(on):
        """``a`` through a comparator to a lamp, its side fed from a torch
        that is dark while the gating lever is on."""
        torch, repeater, lever = "dv0" if on else "DV5"
        return drawn(("..#", "..#", "..#", "#####"),
                     ("..#", ".." + torch, ".." + repeater, "5>e#%"),
                     (".." + lever,))

    def test_a_lever_stored_on_is_at_rest_and_its_net_reached(self):
        a, gate, lamp = (0, 1, 3), (2, 2, 0), (4, 1, 3)
        for on, kinds in ((True, []), (False, ["unreached"])):
            parts = self.gated(on)
            self.assertEqual(rest_faults(parts), ())
            what = Settled(parts)
            found = redstone.unreached(what.view, [("r", (a,), (lamp,))],
                                       cells=sorted(what.cells))
            self.assertEqual([each.kind for each in found], kinds)
        # The gating lever alone moves the lamp from neither rest.
        found = redstone.unreached(what.view, [("r", (gate,), (lamp,))],
                                   cells=sorted(what.cells))
        self.assertEqual([each.kind for each in found], ["unreached"])


class FaultTests(unittest.TestCase):

    def assertFaults(self, found, *want):
        self.assertEqual([(each.kind, each.cell) for each in found], list(want),
                         "\n".join(each.reason for each in found))

    def test_the_front_half_keeps_every_rule(self):
        parts = front()
        self.assertEqual(logic.faults(parts, outputs=FRONT_OUTPUTS), ())
        # It holds what the side rule is to pass: a repeater beside a
        # comparator's side and facing past it.
        beside = {part.at: part for part in parts}
        self.assertEqual((beside[(-1, 1, 0)].kind, beside[(-1, 1, 1)].kind,
                          beside[(-1, 1, 1)].intent["toward"]),
                         ("comparator", "repeater", "east"))

    def test_a_circuit_and_its_parts_and_a_mapping_read_alike(self):
        parts = front()
        for what in (Circuit(parts, name="front"),
                     Circuit(parts, name="front").turned(
                         Frame((70, 64, -9), "west", mirrored=True)),
                     {part.at: part for part in parts}, iter(parts)):
            self.assertFaults(logic.faults(what), *sorted(
                ("tap", cell) for cell in FRONT_OUTPUTS))

    def test_dust_and_a_piston_are_positional(self):
        parts = (Part.block((0, 0, 0), "minecraft:stone"),
                 Part.dust((0, 1, 0)), Part.piston((1, 0, 0), pushing="up"),
                 Part.piston((3, 0, 0), pushing="up", sticky=True))
        self.assertFaults(logic.faults(parts), ("positional", (0, 1, 0)),
                          ("positional", (1, 0, 0)), ("positional", (3, 0, 0)))
        self.assertIn("minecraft:redstone_wire", POSITIONAL_BLOCKS)

    def test_a_diode_wants_a_rigid_top_under_it(self):
        held = drawn(("###",), ("#>n",))
        self.assertFaults(logic.faults(held))
        self.assertFaults(logic.faults(without(held, (1, 0, 0), (2, 0, 0))),
                          ("footing", (1, 1, 0)), ("footing", (2, 1, 0)))
        # A diode is no top for the diode over it, and glass is one.
        over = drawn(("###",), ("#>#",), (".>",))
        self.assertFaults(logic.faults(over), ("footing", (1, 2, 0)))
        self.assertFaults(logic.faults(drawn(("###",), ("#>n",),
                                             casing="minecraft:glass")))

    def test_a_torch_and_a_lever_want_what_they_hang_on(self):
        held = drawn(("####",), ("*#R5",))
        self.assertFaults(logic.faults(held))
        self.assertFaults(
            logic.faults(without(held, (0, 0, 0), (1, 1, 0), (3, 0, 0))),
            ("footing", (0, 1, 0)), ("footing", (2, 1, 0)),
            ("footing", (3, 1, 0)))

    def test_a_diode_into_a_repeaters_side_locks_it(self):
        floor = ("###", "###")
        for char in "vs":
            self.assertFaults(
                logic.faults(drawn(floor, ("." + char, "#>#"))),
                ("lock", (1, 1, 1)))
        # Beside it and facing past, along or away is no lock.
        for char in "><^":
            self.assertFaults(logic.faults(drawn(floor, ("." + char, "#>#"))))

    def test_a_comparators_side_reads_a_diode_facing_in_and_nothing_else(self):
        floor = ("###", "###")
        for char in "vs#*><^":
            self.assertFaults(logic.faults(drawn(floor, ("." + char, "#e#"))))
        base = drawn(floor, ("...", "#e#"))
        side = (1, 1, 0)
        dust = logic.faults(base + (Part.dust(side, dot=True),))
        self.assertFaults(dust, ("positional", side), ("side", (1, 1, 1)))
        self.assertFaults(
            logic.faults(base + (Part.block(side, "minecraft:redstone_block"),)),
            ("side", (1, 1, 1)))
        # An observer gives a strong signal out of its back.
        for watching, want in (("north", [("side", (1, 1, 1))]), ("west", [])):
            self.assertFaults(logic.faults(
                base + (Part.observer(side, watching=watching),)), *want)

    def test_a_block_over_a_torch_is_declared_or_named(self):
        for lower in ("#*", "#R"):
            parts = drawn(("##",), (lower,), (".#",))
            self.assertFaults(logic.faults(parts), ("tap", (1, 2, 0)))
            self.assertFaults(logic.faults(parts, outputs=[(1, 2, 0)]))
            # Glass hands no power on.
            self.assertFaults(logic.faults(
                without(parts, (1, 2, 0))
                + (Part.block((1, 2, 0), "minecraft:glass"),)))
        self.assertFaults(logic.faults(drawn(("##",), ("#o",), (".#",))),
                          ("tap", (1, 2, 0)))

    def test_an_output_with_no_torch_under_it_is_stale(self):
        parts = drawn(("##",), ("#*",), (".#",))
        self.assertFaults(logic.faults(parts, outputs=[(1, 2, 0), (0, 1, 0),
                                                       (5, 5, 5)]),
                          ("declared", (0, 1, 0)), ("declared", (5, 5, 5)))

    def test_a_lamp_is_lit_by_its_feeds_alone(self):
        floor = ("####", "####", "####")
        lamp = (2, 1, 1)
        base = drawn(floor, ("....", ">#%.", "...."))
        self.assertFaults(logic.faults(base), ("lamp", lamp))
        fed = {lamp: [(1, 1, 1)]}
        self.assertFaults(logic.faults(base, feeds=fed))
        for extra in ((Part.lever((3, 1, 1), on="down"),),
                      (Part.torch((2, 1, 0), on="down", lit=False),),
                      (Part.repeater((2, 1, 2), toward="north"),),
                      # a block a lever stands on, over the lamp
                      (Part.block((2, 2, 1), "minecraft:stone"),
                       Part.lever((2, 3, 1), on="down"))):
            self.assertFaults(logic.faults(base + extra, feeds=fed),
                              ("lamp", lamp))
        # Nor does a plain block, or a diode that faces another way.
        for extra in ((Part.block((3, 1, 1), "minecraft:stone"),),
                      (Part.repeater((2, 1, 2), toward="south"),)):
            self.assertFaults(logic.faults(base + extra, feeds=fed))

    def test_a_lamp_a_diode_faces_lights_the_lamp_beside_it(self):
        """A lamp is a conductor, so a row of them side by side is one."""
        parts = drawn(("####",), ("#>%%",))
        first, second = (2, 1, 0), (3, 1, 0)
        self.assertFaults(
            logic.faults(parts, feeds={first: [(1, 1, 0)]}),
            ("lamp", second))
        what = Settled(drawn(("####",), ("6#>%%",), at=(-1, 0, 0)))
        what.with_thrown((-1, 1, 0))
        self.assertTrue(what.lit((3, 1, 0)))

    def test_a_lamp_over_a_torch_is_declared_as_fed_by_it(self):
        parts = drawn(("##",), ("#*",), (".@",))
        torch, lamp = (1, 1, 0), (1, 2, 0)
        self.assertFaults(logic.faults(parts), ("lamp", lamp), ("tap", lamp))
        self.assertFaults(logic.faults(parts, feeds={lamp: [torch]}))

    def test_a_feed_that_says_nothing_is_stale(self):
        parts = drawn(("####",), ("#>%#",))
        lamp = (2, 1, 0)
        self.assertFaults(logic.faults(parts, feeds={
            lamp: [(1, 1, 0), (3, 1, 0)]}), ("declared", lamp))
        self.assertFaults(logic.faults(parts, feeds={
            lamp: [(1, 1, 0), (0, 1, 0)]}), ("declared", lamp))
        self.assertFaults(logic.faults(parts, feeds={
            lamp: [(1, 1, 0)], (0, 1, 0): []}), ("declared", (0, 1, 0)))

    def test_what_is_no_layout_is_refused(self):
        with self.assertRaisesRegex(NBTError, "two parts at"):
            logic.faults(drawn(("#",)) + drawn(("*",)))
        with self.assertRaisesRegex(NBTError, "no Part"):
            logic.faults([(0, 0, 0)])
        with self.assertRaisesRegex(NBTError, "put it in a tuple"):
            logic.faults((), outputs=(1, 2, 3))
        with self.assertRaisesRegex(NBTError, "feeds is a mapping"):
            logic.faults((), feeds=[(1, 2, 3)])


class LongestTests(unittest.TestCase):

    def test_the_front_half_by_hand(self):
        """``b`` to the block ``Y`` faces into: the repeater and the
        comparator of stage 1, the repeater on, the lift, the pinwheel's
        repeater and comparator, two repeaters back, the branch's three, the
        AND term and Y itself."""
        found = logic.longest(front(), [B], [Y])
        self.assertEqual(found.elements, 13)
        self.assertEqual(found.ticks, 26)
        self.assertEqual(found.path, (
            B, (-1, 1, 1), (0, 1, 1), (1, 1, 0), (3, 1, 0), (3, 2, 1),
            (3, 2, 2), (2, 2, 1), (2, 2, -1), (1, 2, -2), (0, 2, -3),
            (0, 2, -4), (1, 2, -5), (2, 2, -5), Y))
        # a's lever is read by the pinwheel's comparator itself, five on.
        self.assertEqual(logic.longest(front(), [A], [Y]).elements, 8)
        self.assertEqual(logic.longest(front(), [A, B], [Y]), found)
        circuit = Circuit(front(), name="front").at(100, 64, 100)
        self.assertEqual(logic.longest(circuit, [B], [Y]), found)

    def test_the_slowest_way_and_the_most_elements_may_be_two(self):
        quick, slow, lamp = (0, 2, 0), (2, 2, 2), (6, 1, 1)
        parts = drawn(("#######",) * 3,
                      ("#>#>#>#", "......%", "..#.#.#"),
                      ("5......", ".......", "..5....")) + tuple(
            Part.repeater((x, 1, 2), toward="east", delay=4) for x in (3, 5))
        # Three repeaters at 2 ticks, and two at 8; the lamp lights at once.
        self.assertEqual(logic.longest(parts, [quick], [lamp])[:2], (6, 3))
        self.assertEqual(logic.longest(parts, [slow], [lamp])[:2], (16, 2))
        both = logic.longest(parts, [quick, slow], [lamp])
        self.assertEqual((both.ticks, both.elements, both.path),
                         (16, 3, (slow, (3, 1, 2), (5, 1, 2), lamp)))

    def test_a_block_is_reached_by_the_slower_of_two(self):
        parts = drawn(("#######",), ("6#>#.#4",)) + (
            Part.repeater((4, 1, 0), toward="west", delay=4),)
        quick, slow, block = (0, 1, 0), (6, 1, 0), (3, 1, 0)
        self.assertEqual(logic.longest(parts, [quick, slow], [block]),
                         (8, 1, (slow, (4, 1, 0), block)))
        self.assertEqual(logic.longest(parts, [quick], [block]).ticks, 2)

    def test_a_source_further_down_the_way_shortens_nothing(self):
        parts, lamp = RoundLimitTests.wire(4)
        lever = (-1, 1, 0)
        self.assertEqual(logic.longest(parts, [lever, (3, 1, 0)], [lamp]),
                         logic.longest(parts, [lever], [lamp]))

    def test_a_slow_repeater_holds_a_hazard_past_the_slowest_way(self):
        """Two levers in one tick, one at a comparator's rear and one through
        a repeater into its side: the comparator is on for 4 ticks, and the
        repeater after it, at delay 4, holds them for 8."""
        def built(delay):
            return drawn(("#####",) * 3, (".5...", ".....", "5e#.%"),
                         at=(0, 0, -1)) + (
                Part.repeater((1, 1, 0), toward="south", delay=2),
                Part.repeater((3, 1, 1), toward="east", delay=delay))
        levers, lamp = ((0, 1, 1), (1, 1, -1)), (4, 1, 1)
        for delay, ticks, dark in ((2, 10, 14), (4, 14, 22)):
            parts = built(delay)
            self.assertEqual(logic.longest(parts, levers, [lamp]).ticks, ticks)
            # The lamp goes dark 4 after the repeater does.
            for wait, want in ((dark - 1, (0,)), (dark, ())):
                self.assertEqual(logic.turnoffs(
                    parts, [(levers, wait)]).unsettled, want, (delay, wait))

    #: A lever's wire into a ring of four repeaters.
    RING = (("######",) * 3, ("6#>#>#", ".^.v..", ".#<#.."))

    def test_a_loop_on_the_way_is_refused_and_one_beside_it_is_not(self):
        ring = drawn(*self.RING)
        with self.assertRaisesRegex(NBTError, "follows no loop"):
            logic.longest(ring, [(0, 1, 0)], [(5, 1, 0)])
        aside = ring + drawn(("###",), ("5>#",), at=(0, 0, 5))
        self.assertEqual(logic.longest(aside, [(0, 1, 5)], [(2, 1, 5)])[:2],
                         (2, 1))

    def test_a_locked_repeater_is_refused(self):
        locked = drawn(("#####", "#####"), ("6#>#.", "..^#."))
        with self.assertRaisesRegex(NBTError, "locked repeater"):
            logic.longest(locked, [(0, 1, 0)], [(3, 1, 0)])

    def test_what_it_does_not_follow_is_refused(self):
        parts = drawn(("####",), ("5>#%",))
        with self.assertRaisesRegex(NBTError, "no way runs"):
            logic.longest(parts + drawn(("#",), ("5",), at=(0, 0, 4)),
                          [(0, 1, 4)], [(3, 1, 0)])
        with self.assertRaisesRegex(NBTError, "a source is a lever"):
            logic.longest(parts, [(2, 1, 0)], [(3, 1, 0)])
        with self.assertRaisesRegex(NBTError, "a sink is a lamp"):
            logic.longest(parts, [(0, 1, 0)], [(0, 1, 0)])
        with self.assertRaisesRegex(NBTError, "redstone_wire"):
            logic.longest(parts + (Part.dust((2, 2, 0)),), [(0, 1, 0)],
                          [(3, 1, 0)])
        with self.assertRaisesRegex(NBTError, "a signal or a reading"):
            logic.longest(parts + (Part.block((2, 2, 0),
                                              "minecraft:redstone_block"),),
                          [(0, 1, 0)], [(3, 1, 0)])


class SightTests(unittest.TestCase):

    STAND, LAMP = (0, -1, 3), (0, 3, 0)

    def seen(self, *others):
        return logic.sight((Part.lamp(self.LAMP),) + others, self.STAND,
                           self.LAMP)

    def test_a_block_in_the_way_and_one_that_is_not(self):
        self.assertTrue(self.seen())
        self.assertFalse(self.seen(Part.block((0, 2, 2), "minecraft:stone")))
        self.assertTrue(self.seen(Part.block((0, 1, 2), "minecraft:stone")))
        self.assertTrue(self.seen(Part.block((1, 2, 2), "minecraft:stone")))
        # A lamp hides as any full block does.
        self.assertFalse(self.seen(Part.lamp((0, 2, 2))))

    def test_what_is_seen_through_or_past(self):
        self.assertTrue(self.seen(Part.block((0, 2, 2), "minecraft:glass")))
        self.assertTrue(self.seen(Part.repeater((0, 2, 2), toward="north")))
        self.assertTrue(self.seen(Part.block((0, 2, 2), ("minecraft:stone_slab",
                                                         {"type": "bottom"}))))

    def test_a_block_against_its_face_leaves_the_others(self):
        front = Part.block((0, 3, 1), "minecraft:stone")
        self.assertTrue(self.seen(front))       # from under, by its lower face
        self.assertFalse(self.seen(front, Part.block((0, 2, 0),
                                                     "minecraft:stone")))

    def test_the_eye_is_1_62_over_the_stand(self):
        """A wall two high, its top at 2, hides what a wall whose top is at 1
        does not, looked at level."""
        lamp = Part.lamp((0, 1, 0))
        for top, want in ((0, True), (1, False)):
            wall = [Part.block((x, y, 2), "minecraft:stone")
                    for x in range(-3, 4) for y in range(top + 1)]
            self.assertIs(logic.sight([lamp] + wall, self.STAND, (0, 1, 0)),
                          want)

    def test_the_eye_is_no_higher_and_no_lower(self):
        """Three walls each of which an eye a little off would answer
        otherwise: over 1.62 for the first two, under 1.60 for the third."""
        for lamp, z, rows, want in (((0, 2, -2), 1, range(-4, 2), False),
                                    ((0, 0, -3), 0, range(1, 8), True),
                                    ((0, 3, -2), 2, range(2, 8), False)):
            wall = [Part.block((x, y, z), "minecraft:stone")
                    for x in range(-3, 4) for y in rows]
            self.assertIs(logic.sight([Part.lamp(lamp)] + wall, self.STAND,
                                      lamp), want, lamp)

    def test_a_line_along_an_edge_is_stopped(self):
        # Held apart from sight, whose own lines come to no edge exactly.
        self.assertTrue(logic._crosses((0, 0, 0), (200, 200, 0), (1, 0, 0)))
        self.assertFalse(logic._crosses((0, 0, 0), (200, 201, 0), (1, 0, 0)))

    def test_an_empty_cell_is_refused(self):
        with self.assertRaisesRegex(NBTError, "nothing there to see"):
            logic.sight([Part.lamp(self.LAMP)], self.STAND, (0, 2, 0))


class TurnoffTests(unittest.TestCase):

    LEVER, TORCH = (0, 1, 0), (2, 1, 0)

    def torch(self):
        return drawn(("###",), ("6#R",))

    def count(self, script):
        return logic.turnoffs(self.torch(), script).most[self.TORCH]

    def throws(self, *waits):
        return [((self.LEVER,), wait) for wait in waits]

    def test_a_torch_pulsed_eight_times_and_once(self):
        once = logic.turnoffs(self.torch(), self.throws(20, 20))
        self.assertEqual((once.most, once.unsettled, once.worst),
                         ({self.TORCH: 1}, (), 1))
        eight = logic.turnoffs(self.torch(), self.throws(*(2,) * 16))
        self.assertEqual(eight.worst, logic.BURNOUT)
        self.assertEqual(logic.turnoffs(self.torch(), []).worst, 0)

    def test_the_eighth_counts_at_60_ticks_and_not_at_61(self):
        """Eight turn-offs, the last 60 and then 61 ticks after the first."""
        self.assertEqual((logic.BURNOUT, logic.BURNOUT_TICKS), (8, 60))
        for last, want in ((12, 8), (13, 7)):
            waits = (4, 4) * 6 + (4, last - 4) + (4, 4)
            self.assertEqual(self.count(self.throws(*waits)), want, last)

    def test_a_pulse_of_one_tick_leaves_a_torch_lit(self):
        self.assertEqual(self.count(self.throws(1, 20)), 0)
        self.assertEqual(self.count(self.throws(2, 20)), 1)

    def test_a_repeater_stretches_a_pulse_to_its_own_delay(self):
        """One tick on at the lever is 2 out of a repeater at delay 1, which
        goes off ahead of the torch it feeds and leaves it lit, and 4 at
        delay 2, which puts it out."""
        for delay, want in ((1, 0), (2, 1)):
            parts = drawn(("#####",), ("6#.#R",)) + (
                Part.repeater((2, 1, 0), toward="east", delay=delay),)
            found = logic.turnoffs(parts, [((self.LEVER,), 1),
                                           ((self.LEVER,), 40)])
            self.assertEqual(found.most, {(4, 1, 0): want}, delay)

    def test_a_repeater_going_off_goes_ahead_of_a_torch(self):
        """Two ticks on at the lever: the repeater comes on as the lever goes
        off, and its own going off is due in the torch's tick, later asked
        for and first run (``TickPriority.VERY_HIGH``)."""
        parts = drawn(("#####",), ("6#>#R",))
        for on, want in ((2, 0), (3, 1)):
            found = logic.turnoffs(parts, [((self.LEVER,), on),
                                           ((self.LEVER,), 40)])
            self.assertEqual(found.most, {(4, 1, 0): want}, on)

    # What one tick leaves waiting tells which of its ticks ran first: a
    # block dark for an instant between two feeds has asked its torch for a
    # tick, though the torch then has nothing to do.

    def unsettled(self, parts, *steps):
        return logic.turnoffs(parts, [*steps, ((), 40)]).unsettled

    def test_a_repeater_going_off_goes_ahead_of_one_going_on(self):
        parts = drawn(("#######",) * 2, ("6#>#<#4", "...D..."))
        west, east = (0, 1, 0), (6, 1, 0)
        for levers in ((west, east), (east, west)):
            self.assertEqual(self.unsettled(parts, ((west,), 20), (levers, 2)),
                             (1,), levers)

    def test_two_of_one_priority_run_in_the_order_they_were_asked(self):
        parts = drawn(("#######",) * 2, ("6#e#w#4", "...D..."))
        west, east = (0, 1, 0), (6, 1, 0)
        for levers, want in (((west, east), (1,)), ((east, west), ())):
            self.assertEqual(self.unsettled(parts, ((west,), 20), (levers, 2)),
                             want, levers)

    def test_a_comparator_with_a_diode_ahead_goes_before_a_torch(self):
        """The last comparator's rear is a torch's cell and its side a
        comparator's, and both come on in one tick, the torch asked first: it
        reads its side before its rear and asks for nothing."""
        parts = drawn(("#####",) * 4, ("...2.", "...#.", "...s.", "3#re#"))
        self.assertEqual(self.unsettled(parts, (((0, 1, 3), (3, 1, 0)), 2)),
                         ())

    def test_a_repeater_with_a_diode_ahead_goes_before_one_without(self):
        """The comparator's side comes on, and goes off, before its rear,
        though asked for later."""
        parts = drawn(("######",) * 4, ("....2.", "....#.", "....v.",
                                        "6#>#e#"))
        both = ((0, 1, 3), (4, 1, 0))
        self.assertEqual(self.unsettled(parts, (both, 2), ((), 40), (both, 2)),
                         (2,))

    def test_one_tick_waits_for_each_and_none_is_asked_in_its_own(self):
        parts = drawn(("###",) * 5, (".2.", "6#R", ".^.", ".#.", ".8."))
        near, west, far = (1, 1, 0), (0, 1, 1), (1, 1, 4)
        # Fed again a tick later, the torch keeps the tick it has.
        self.assertEqual(self.unsettled(parts, ((west,), 1), ((near,), 1)),
                         (0,))
        # Fed again, by a repeater, in the tick its own is due: no other.
        self.assertEqual(self.unsettled(parts, ((west, far), 2)), ())

    def test_a_comparator_that_compares_passes_what_its_side_equals(self):
        torch, both = (4, 1, 3), ((0, 1, 3), (2, 1, 0))
        base = drawn(("#####",) * 4, ("..2..", "..#..", "..v..", "6#.#R"))
        for mode, want in (("compare", 1), ("subtract", 0)):
            parts = base + (Part.comparator((2, 1, 3), toward="east",
                                            mode=mode),)
            self.assertEqual(logic.turnoffs(parts, [(both, 20)]).most,
                             {torch: want}, mode)

    def test_a_lever_beside_a_comparator_is_not_read(self):
        parts = drawn(("####",) * 2, (".5..", "5e#R"))
        beside, rear, torch = (1, 1, 0), (0, 1, 1), (3, 1, 1)
        self.assertEqual(logic.turnoffs(parts, [((beside, rear), 20)]).most,
                         {torch: 1})
        with self.assertRaisesRegex(NBTError, "no way runs"):
            logic.longest(parts, [beside], [torch])

    def test_a_step_too_short_is_named(self):
        parts, lamp = RoundLimitTests.wire(3)
        lever = (-1, 1, 0)
        # Six ticks to the lamp, which lights at once and goes dark 4 later.
        for waits, want in (((6, 10), ()), ((5, 20), (0,)), ((6, 9), (1,))):
            found = logic.turnoffs(parts, [((lever,), wait) for wait in waits])
            self.assertEqual(found.unsettled, want, waits)
        self.assertEqual(logic.longest(parts, [lever], [lamp]).ticks, 6)

    def test_the_front_half_replays_to_where_it_settles(self):
        """Every setting of its levers, each reached by all of a step's
        levers in one tick; ``turnoffs`` refuses where the two part."""
        order = [(0,) * 5] + [
            tuple(i * 11 % 32 >> bit & 1 for bit in range(5))
            for i in range(32)] + [(0,) * 5]
        script, before = [], frozenset()
        for setting in order:
            after = frozenset(front_levers(*setting))
            script.append((sorted(before ^ after), 32))
            before = after
        found = logic.turnoffs(front(), script)
        self.assertEqual(found.unsettled, ())
        self.assertEqual(set(found.most), {part.at for part in front()
                                           if part.kind == "torch"})
        self.assertTrue(0 < found.worst < logic.BURNOUT)

    def test_it_is_held_to_the_settle(self):
        with mock.patch.object(logic._Replay, "_tick", lambda self, cell: None):
            with self.assertRaisesRegex(NBTError, "is left on by the replay"):
                logic.turnoffs(self.torch(), self.throws(20))
        # As laid, too: a circuit not at rest is refused before any step.
        with self.assertRaisesRegex(NBTError, "no lever thrown"):
            logic.turnoffs(drawn(("###",), ("6#r",)), [])
        # And one whose comparator is on but holds the wrong strength.
        with self.assertRaisesRegex(NBTError, "is left on at 7 by the replay"):
            logic.turnoffs(drawn(("####",), ("3#.#",)) + (Part.comparator(
                (2, 1, 0), toward="east", mode="subtract", powered=True,
                output=7),), [])

    def test_each_step_is_held_and_so_is_the_end(self):
        tick = logic._Replay._tick

        def late(replay, cell):
            if replay.now > 10:
                tick(replay, cell)
        with mock.patch.object(logic._Replay, "_tick", late):
            # Wrong after the first step alone: by the last the lever is off
            # and the torch lit, as laid.
            with self.assertRaisesRegex(NBTError, "is left on by the replay"):
                logic.turnoffs(self.torch(), self.throws(8, 20))
            # A step cut short is held to nothing, and the end still is.
            with self.assertRaisesRegex(NBTError, "is left on by the replay"):
                logic.turnoffs(self.torch(), self.throws(1))

    def test_a_script_or_a_circuit_it_cannot_follow_is_refused(self):
        for script, words in (
                ([((self.TORCH,), 4)], "holds minecraft:redstone_wall_torch"),
                ([((self.LEVER,), -1)], "a whole number of ticks"),
                ([((self.LEVER,), True)], "a whole number of ticks"),
                ([(self.LEVER, 4)], "put it in a tuple"),
                ([7], "step 0 of the script is 7")):
            with self.assertRaisesRegex(NBTError, words):
                logic.turnoffs(self.torch(), script)
        with self.assertRaisesRegex(NBTError, "turnoffs follows no loop"):
            logic.turnoffs(drawn(*LongestTests.RING), [])


if __name__ == "__main__":
    unittest.main()
