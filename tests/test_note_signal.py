"""The note block in the static signal model: the twelfth family
(``redstone.FAMILIES``' ``NoteBlock``, its thirteenth class), its rest rule
and its place in a settle.

``NoteBlock`` (javap, 26.4): ``neighborChanged`` reads
``hasNeighborSignal`` and, where that is not the block's ``powered``, sets
``powered`` to it through ``setBlockAndUpdate`` in the tick of the update,
with no tick scheduled, sounding its note first where the signal rises;
``updateShape`` along y alone runs ``setInstrument``, which takes the block
above's instrument where a note block sounds it from above (a head), else
the block below's, or the harp where that one is sounded only from above.
So a note block rests where its ``powered`` is what reaches it and its
``instrument`` is what the blocks above and below give; a wrong stored
instrument is a fault at rest. The sound is play, and nothing follows it.
"""

import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import (
    classes_of,
    instrument_of,
    works_above_note_block,
)
from heaton_voxel.craft.block_registry import properties_of
from heaton_voxel.craft.redstone import (
    FAMILIES,
    RestFault,
    Unjudged,
    Unknown,
    next_update,
    reach,
    rest_state,
    rest_states,
    settle,
    unreached,
    Driver,
    Trial,
)
from heaton_voxel.snbt import parse_snbt

O = (0, 0, 0)
ABOVE = (0, 1, 0)
BELOW = (0, -1, 0)
STONE = "minecraft:stone"
AIR = "minecraft:air"
REDSTONE_BLOCK = "minecraft:redstone_block"
ZOMBIE_HEAD = "minecraft:zombie_head[powered=false,rotation=0]"

#: One block for each of the twenty instruments a note block sounds from
#: below (DESIGN.md section 2), as the rule lays them, with its instrument.
INSTRUMENT_BLOCKS = (
    ("minecraft:dirt", "harp"),
    ("minecraft:stone", "basedrum"),
    ("minecraft:oak_planks", "bass"),
    ("minecraft:sand", "snare"),
    ("minecraft:glass", "hat"),
    ("minecraft:gold_block", "bell"),
    ("minecraft:clay", "flute"),
    ("minecraft:packed_ice", "chime"),
    ("minecraft:white_wool", "guitar"),
    ("minecraft:bone_block[axis=y]", "xylophone"),
    ("minecraft:iron_block", "iron_xylophone"),
    ("minecraft:soul_sand", "cow_bell"),
    ("minecraft:pumpkin", "didgeridoo"),
    ("minecraft:emerald_block", "bit"),
    ("minecraft:hay_block[axis=y]", "banjo"),
    ("minecraft:glowstone", "pling"),
    ("minecraft:waxed_copper_block", "trumpet"),
    ("minecraft:waxed_exposed_copper", "trumpet_exposed"),
    ("minecraft:waxed_weathered_copper", "trumpet_weathered"),
    ("minecraft:waxed_oxidized_copper", "trumpet_oxidized"),
)

#: The seven heads a note block sounds from above, with their instruments.
HEADS = (
    ("minecraft:zombie_head", "zombie"),
    ("minecraft:skeleton_skull", "skeleton"),
    ("minecraft:creeper_head", "creeper"),
    ("minecraft:wither_skeleton_skull", "wither_skeleton"),
    ("minecraft:dragon_head", "dragon"),
    ("minecraft:piglin_head", "piglin"),
    ("minecraft:player_head", "custom_head"),
)

#: What stands over the note block in each case: air, a block that gives
#: nothing from above, and a head, which gives its own instrument.
OVER = (("air", AIR, None), ("a block", "minecraft:cobblestone", None),
        ("a head", ZOMBIE_HEAD, "zombie"))


def note(instrument: str = "harp", powered: bool = False, pitch: int = 0) -> str:
    return (f"minecraft:note_block[instrument={instrument},note={pitch},"
            f"powered={str(powered).lower()}]")


def state(text: str) -> BlockState:
    return BlockState.parse(text)


def name_of(block: str) -> str:
    return block.partition("[")[0]


class TableTests(unittest.TestCase):

    def test_the_note_block_is_the_thirteenth_class_of_the_families(self):
        """The thirteenth, ahead of the rails' two, which group 10 added."""
        self.assertEqual(len(FAMILIES), 15)
        self.assertEqual(len(set(FAMILIES.values())), 15)
        self.assertEqual(list(FAMILIES)[12], "NoteBlock")
        self.assertEqual(FAMILIES["NoteBlock"], "note")
        self.assertEqual(classes_of("minecraft:note_block")[0], "NoteBlock")
        self.assertEqual(redstone._kind_of(state(note())), "note")
        for table in (redstone.CONTAINER_RESTS, redstone.ARM_RESTS,
                      redstone.SENSOR_RESTS, redstone.LECTERN_RESTS,
                      redstone.BULB_RESTS):
            self.assertNotIn("NoteBlock", table)
            self.assertNotIn("note", set(table.values()))

    def test_it_is_judged_counted_and_read_as_a_load(self):
        self.assertIn("note", redstone._READABLE)
        self.assertIn(", a note block or a powered", redstone._LOAD_WORDS)
        self.assertIn(", a note block, a powered", redstone._JUDGED_WORDS)
        self.assertIn(("note", "note block", "note blocks"), redstone._COUNTED)
        self.assertIn("note", redstone._NEXT)
        # A hand works a lever alone: a note block's pitch is not a driver.
        with self.assertRaises(Exception):
            redstone.worked(note())

    def test_the_twenty_instrument_blocks_are_what_the_generated_facts_give(self):
        """The premise of every case below, read off ``instrument_of``: each
        block gives its instrument from below, none is a head's, and the
        twenty are every instrument a note block takes but the heads'."""
        for block, instrument in INSTRUMENT_BLOCKS:
            with self.subTest(block=block):
                self.assertEqual(instrument_of(name_of(block)), instrument)
                self.assertFalse(works_above_note_block(name_of(block)))
        for head, instrument in HEADS:
            with self.subTest(head=head):
                self.assertEqual(instrument_of(head), instrument)
                self.assertTrue(works_above_note_block(head))
        taken = set(properties_of("minecraft:note_block")["instrument"])
        self.assertEqual(taken, {instrument for _b, instrument in INSTRUMENT_BLOCKS}
                         | {instrument for _h, instrument in HEADS})


class UpdateTests(unittest.TestCase):
    """A note block over each of the twenty instrument blocks, under air,
    under a block and under a head."""

    def cases(self):
        for block, instrument in INSTRUMENT_BLOCKS:
            for words, over, from_above in OVER:
                yield block, over, words, from_above or instrument

    def test_at_rest_unpowered_or_powered_with_its_instrument(self):
        for block, over, words, instrument in self.cases():
            with self.subTest(block=block, over=words):
                cells = {O: note(instrument), BELOW: block, ABOVE: over}
                found = next_update(PlanView.of(cells), O)
                self.assertTrue(found.at_rest)
                self.assertEqual((found.shape, found.neighbor), ((), ()))
                self.assertEqual(found.after, state(note(instrument)))
                powered = {**cells, O: note(instrument, True),
                           (1, 0, 0): REDSTONE_BLOCK}
                self.assertTrue(next_update(PlanView.of(powered), O).at_rest)
                self.assertEqual(rest_state(PlanView.of(cells)).faults, ())

    def test_a_neighbor_update_sets_powered_in_its_tick(self):
        """Rising and falling alike: ``("set", ...)``, no tick scheduled,
        and no shape update changes it; the pitch is kept."""
        for block, over, words, instrument in self.cases():
            with self.subTest(block=block, over=words):
                rising = {O: note(instrument, False, 7), BELOW: block,
                          ABOVE: over, (-1, 0, 0): REDSTONE_BLOCK}
                found = next_update(PlanView.of(rising), O)
                self.assertFalse(found.at_rest)
                self.assertEqual(found.shape, ())
                self.assertEqual(found.neighbor, ("set", state(note(instrument, True, 7))))
                self.assertEqual(found.after, state(note(instrument, True, 7)))
                falling = {O: note(instrument, True, 7), BELOW: block, ABOVE: over}
                found = next_update(PlanView.of(falling), O)
                self.assertEqual(found.neighbor, ("set", state(note(instrument, False, 7))))
                self.assertEqual(found.after, state(note(instrument, False, 7)))

    def test_a_shape_update_from_above_or_below_sets_its_instrument(self):
        """Stored with every other instrument the block takes: from below
        and from above it comes to what the two blocks give, and from the
        four sides nothing changes it."""
        taken = properties_of("minecraft:note_block")["instrument"]
        for block, over, words, instrument in self.cases():
            for wrong in (each for each in taken if each != instrument):
                with self.subTest(block=block, over=words, stored=wrong):
                    cells = {O: note(wrong, False, 3), BELOW: block, ABOVE: over}
                    found = next_update(PlanView.of(cells), O)
                    tuned = state(note(instrument, False, 3))
                    self.assertFalse(found.at_rest)
                    self.assertEqual(found.shape, (("down", tuned), ("up", tuned)))
                    self.assertEqual(found.neighbor, ())
                    self.assertEqual(found.after, tuned)

    def test_both_at_once(self):
        cells = {O: note("bell"), BELOW: STONE, (0, 0, 1): REDSTONE_BLOCK}
        found = next_update(PlanView.of(cells), O)
        self.assertEqual(found.shape, (("down", state(note("basedrum"))),
                                       ("up", state(note("basedrum")))))
        self.assertEqual(found.neighbor, ("set", state(note("bell", True))))
        self.assertEqual(found.after, state(note("basedrum", True)))

    def test_every_head_over_it_gives_its_own_instrument_whatever_is_under_it(self):
        for head, instrument in HEADS:
            for block, _below in INSTRUMENT_BLOCKS[:4]:
                with self.subTest(head=head, block=block):
                    cells = {O: note(instrument), BELOW: block,
                             ABOVE: f"{head}[powered=false,rotation=4]"}
                    self.assertTrue(next_update(PlanView.of(cells), O).at_rest)
                    cells[O] = note("harp")
                    found = next_update(PlanView.of(cells), O)
                    self.assertEqual(found.after, state(note(instrument)))

    def test_a_head_under_it_gives_the_harp(self):
        """``setInstrument``: a block below that is sounded only from above
        gives ``DEFAULT_INSTRUMENT``, the harp; and a wall head is no head
        to a note block, its instrument the harp."""
        for head, instrument in HEADS:
            with self.subTest(head=head):
                cells = {O: note(instrument), BELOW: f"{head}[powered=false,rotation=0]"}
                found = next_update(PlanView.of(cells), O)
                self.assertEqual(found.after, state(note("harp")))
                self.assertIn("only from above", rest_state(
                    PlanView.of(cells)).faults[0].reason)
        cells = {O: note("harp"), BELOW: STONE,
                 ABOVE: "minecraft:zombie_wall_head[facing=north,powered=false]"}
        self.assertEqual(next_update(PlanView.of(cells), O).after, state(note("basedrum")))

    def test_a_cell_above_or_below_not_read_is_not_judged(self):
        for missing in (ABOVE, BELOW):
            with self.subTest(missing=missing):
                cells = {O: note("basedrum"), (0, 2, 0): AIR, (0, -2, 0): STONE}
                cells.update({cell: (AIR if cell == ABOVE else STONE)
                              for cell in (ABOVE, BELOW) if cell != missing})
                found = next_update(PlanView.of(cells, elsewhere=None), O)
                self.assertIsInstance(found, Unjudged)
                self.assertIn(str(missing), found.reason)
        # Under a head, the cell below is never read for the instrument
        # (the signal still reads it, so a lever there says so).
        cells = {O: note("zombie"), ABOVE: ZOMBIE_HEAD}
        self.assertEqual(redstone._note_instrument(
            PlanView.of(cells, elsewhere=None), O)[0], "zombie")

    def test_a_wrong_stored_instrument_is_a_fault_at_rest(self):
        cells = {O: note("harp", False, 12), BELOW: STONE}
        report = rest_state(PlanView.of(cells))
        self.assertEqual(len(report.faults), 1)
        fault = report.faults[0]
        self.assertIsInstance(fault, RestFault)
        self.assertEqual((fault.cell, fault.kind, fault.props, fault.by),
                         (O, "stale", ("instrument",), "shape:down"))
        self.assertEqual(fault.derived, state(note("basedrum", False, 12)))
        self.assertIn("would take the instrument basedrum at a shape update "
                      "from down (it holds harp)", fault.reason)
        self.assertIn("stone under it gives it", fault.reason)
        text = report.text()
        self.assertTrue(text.startswith("read 2 cells: 1 note block; 1 other"), text)

    def test_a_report_names_a_signal_that_moves_it(self):
        cells = {O: note("basedrum"), BELOW: STONE, (1, 0, 0): REDSTONE_BLOCK,
                 (4, 0, 0): note("basedrum", True), (4, -1, 0): STONE}
        words = {fault.cell: fault.reason for fault in
                 rest_state(PlanView.of(cells)).faults}
        self.assertIn("would set powered=true at its next neighbor update, "
                      "sounding its note", words[O])
        self.assertIn("would set powered=false", words[(4, 0, 0)])
        for reason in words.values():
            for barred in ("works", "ran", "correct", "verified"):
                self.assertNotRegex(reason, rf"\b{barred}\b")

    def test_a_rising_signal_under_a_block_sounds_no_note(self):
        """``playNote`` (javap, 26.4, 0-50) sounds only where the stored
        instrument is a head's or the cell above is air: under a block the
        note block is powered silently, and the report says so."""
        cells = {O: note("basedrum"), BELOW: STONE,
                 ABOVE: "minecraft:cobblestone", (1, 0, 0): REDSTONE_BLOCK}
        (fault,) = rest_state(PlanView.of(cells)).faults
        self.assertIn("would set powered=true at its next neighbor update, "
                      "sounding no note, with the cobblestone over it", fault.reason)
        self.assertNotIn("sounding its note", fault.reason)
        for over in (AIR, "minecraft:cave_air"):
            cells[ABOVE] = over
            (fault,) = rest_state(PlanView.of(cells)).faults
            self.assertIn("sounding its note: something powers it",
                          fault.reason, over)

    def test_a_head_s_instrument_sounds_under_its_head(self):
        """A note block holding a head's instrument sounds it whatever is
        over it -- the head itself, which is no air."""
        cells = {O: note("zombie"), BELOW: STONE, ABOVE: ZOMBIE_HEAD,
                 (1, 0, 0): REDSTONE_BLOCK}
        (fault,) = rest_state(PlanView.of(cells)).faults
        self.assertIn("sounding its note: something powers it", fault.reason)

    def test_the_head_instruments_are_the_seven_heads(self):
        self.assertEqual(redstone._HEAD_INSTRUMENTS,
                         frozenset(instrument for _, instrument in HEADS))


class InputTests(unittest.TestCase):
    """A note block reads its six neighbors (``hasNeighborSignal``), so a
    cell it reads that a lectern's page turn powers makes it unjudged."""

    def test_a_note_block_beside_a_turned_lectern_s_block_is_unjudged(self):
        tile = parse_snbt('{id:"minecraft:lectern",Page:3,Book:{components:'
                          '{"minecraft:written_book_content":{author:"a",'
                          'pages:[' + ",".join(f'{{raw:"{n}"}}' for n in
                                               range(1, 16)) +
                          '],resolved:1b,title:{raw:"Book"}}},count:1,'
                          'id:"minecraft:written_book"}}')
        cells = {O: "minecraft:lectern[facing=north,has_book=true,"
                    "powered=false]",
                 BELOW: STONE, (1, -1, 0): note("basedrum"),
                 (1, -2, 0): STONE, (1, 0, 0): AIR}
        view = PlanView.of(cells, block_entities={O: tile})
        found = unreached(view, [("n", [O], [(1, -1, 0)])], cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (1, -1, 0))])
        self.assertIn("a page turned powers for 2 ticks", found[0].reason)


class LineTests(unittest.TestCase):
    """A floor lever, a repeater, a note block standing in the line with a
    note block beside it, a repeater after it and a lamp, on stone: the
    repeater before the note block powers it strongly, the note block
    beside it reads that, and the repeater after it reads it."""

    LEVER = (0, 0, 0)
    FIRST = (1, 0, 0)
    NOTE = (2, 0, 0)
    SIDE = (2, 0, 1)
    SECOND = (3, 0, 0)
    LAMP = (4, 0, 0)

    def cells(self, lever_on=False, first="west"):
        lever = ("minecraft:lever[face=floor,facing=east,powered="
                 f"{str(lever_on).lower()}]")
        cells = {self.LEVER: lever,
                 self.FIRST: f"minecraft:repeater[delay=1,facing={first},"
                             f"locked=false,powered=false]",
                 self.NOTE: note("basedrum"),
                 self.SIDE: note("bell", pitch=5),
                 self.SECOND: "minecraft:repeater[delay=2,facing=west,"
                              "locked=false,powered=false]",
                 self.LAMP: "minecraft:redstone_lamp[lit=false]"}
        for x in range(5):
            cells[(x, -1, 0)] = STONE
        cells[(2, -1, 1)] = "minecraft:gold_block"
        return cells

    def family_cells(self):
        return [self.LEVER, self.FIRST, self.NOTE, self.SIDE, self.SECOND, self.LAMP]

    def test_at_rest_as_laid(self):
        cells = self.cells()
        view = PlanView.of(cells)
        self.assertEqual(rest_state(view).faults, ())
        rested = rest_states(view, sorted(cells))
        self.assertEqual(rested[self.NOTE], state(note("basedrum")))
        self.assertEqual(rested[self.SIDE], state(note("bell", pitch=5)))

    def test_the_lever_thrown_settles_through_the_note_block(self):
        cells = self.cells()
        found = settle(PlanView.of(cells), sorted(cells),
                       forced={self.LEVER: self.cells(True)[self.LEVER]})
        self.assertEqual(found.unjudged, ())
        self.assertEqual(found.states[self.NOTE], state(note("basedrum", True)))
        self.assertEqual(found.states[self.SIDE], state(note("bell", True, 5)))
        self.assertEqual(found.states[self.SECOND].properties["powered"], "true")
        self.assertEqual(found.states[self.LAMP].properties["lit"], "true")
        # And so settled, with the lever thrown, it is at rest.
        settled = {**cells, **found.states}
        self.assertEqual(rest_state(PlanView.of(settled)).faults, ())

    def test_the_lever_reaches_both_note_blocks_and_the_lamp(self):
        cells = self.cells()
        nets = [("play", [self.LEVER], [self.NOTE, self.SIDE, self.LAMP])]
        self.assertEqual(unreached(PlanView.of(cells), nets, cells=sorted(cells)), [])
        report = reach(PlanView.of(cells), sorted(cells), [Trial(
            "play", (Driver(self.LEVER, state(self.cells(True)[self.LEVER])),),
            (self.NOTE, self.SIDE))])
        readings = {each.load: (each.reached, each.rest, each.active)
                    for each in report.reaches}
        self.assertEqual(readings[self.NOTE], (True, "unpowered", "powered"))
        self.assertEqual(readings[self.SIDE], (True, "unpowered", "powered"))

    def test_the_first_repeater_turned_round_reaches_no_note(self):
        cells = self.cells(first="east")
        nets = [("play", [self.LEVER], [self.NOTE, self.SIDE, self.LAMP])]
        found = unreached(PlanView.of(cells), nets, cells=sorted(cells))
        self.assertEqual({(each.kind, each.cell) for each in found},
                         {("unreached", self.NOTE), ("unreached", self.SIDE),
                          ("unreached", self.LAMP)})
        self.assertIn("unpowered", next(each.reason for each in found
                                        if each.cell == self.NOTE))


if __name__ == "__main__":
    unittest.main()
