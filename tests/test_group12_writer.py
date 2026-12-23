"""The later track's twelfth group, segment S4: the writer over a stream of
flowing water the game settled (DESIGN.md, section 3 W4).

In a 26.4 stone scene (``tests.machine_scene``), with ``captured.UNITS``
patched to a table of this file's own -- one unit, a source and seven
flows of falling level in a glass channel -- since the shipped table is
written by the game and never read here. Check 2 writes a stream part's
cell where it stands as the captured table gives it, looked up again for
its unit and cell, and refuses every other flowing cell as before: a flow
read back off a schematic with ``intent=False``, or with its ``Streams``
taken out, is a found flow and refused in ``_fluid_unlaid``'s words, and
a stream whose table no longer gives the state it was made with is
refused by cell. A circuit of captured cells is written, written again
over itself writing nothing, and ``finish()`` names nothing of it at
rest; water run into a cell of it is refused at check 9, as it always
was. Check 11 asks ``survey.settled`` of a plan holding a stream or a
bubble column, and of no other: a flow off the level its neighbors give
it, a source over soul sand and a column off its floor are each refused
by cell, nothing written, and a wall out is ``_contain_plan``'s leak, as
before. ``MachineResult.unjudged`` names the ride below ``run`` and each
chunk border the water crosses at every proof, and ``verify(at_rest=
True)`` holds a stream cell to its state. Nothing here starts the
game."""

from __future__ import annotations

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.survey import settled  # noqa: E402
from heaton_voxel.craft.build.machines import captured, mixin  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit, Net  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import regions  # noqa: E402
from tests import test_machine  # noqa: E402

STONE = "minecraft:stone"
GLASS = "minecraft:glass"

#: The captured unit this file's table holds: no layout the game settled,
#: only a 64-hex digest the table is keyed by.
UNIT = "ab" * 32

#: Its captured cells: a flow at each of across 1 to 7, level 1 to 7,
#: beside a source at across 0.
SETTLED = {(a, 0, 0): f"minecraft:water[level={a}]" for a in range(1, 8)}

#: The captured table every test hands the parts and the writer.
TABLE = {UNIT: ("ItemStream", (7, 1, 0), (1,), SETTLED)}

#: Where the channel is laid: the floor block under its source.
AT = (8, 63, 8)

#: The world cell of the source, and of the flow at across 3.
SOURCE = (8, 64, 8)
FLOW_3 = (11, 64, 8)

#: A glass wall beside the flow at across 2.
WALL = (10, 64, 9)

#: The words check 2 refuses a found flow in: ``_fluid_unlaid``'s.
FOUND_FLOW = ("minecraft:water[level=1] is flowing water, which the game "
              "re-reads from the sources feeding it the first time anything "
              "updates beside it: write the sources (minecraft:water[level=0]) "
              "and let the game make the flow")


def channel() -> Circuit:
    """A source at ``(0, 0, 0)`` and the seven captured flows east of it,
    a stream part each, in a channel of glass closed at both ends, on a
    stone casing course. Made under :data:`TABLE`."""
    parts = [Part.block((a, -1, o), STONE, casing=True)
             for a in range(-1, 9) for o in (-1, 0, 1)]
    parts += [Part.block((a, 0, o), GLASS)
              for a in range(-1, 9) for o in (-1, 1)]
    parts += [Part.block((a, 0, 0), GLASS) for a in (-1, 8)]
    parts.append(Part.water((0, 0, 0)))
    parts += [Part.stream((a, 0, 0), unit=UNIT, cell=(a, 0, 0))
              for a in range(1, 8)]
    return Circuit(parts, name="stream")


class StreamWriterCase(test_machine.WriterCase):
    """A writer test with :data:`TABLE` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", TABLE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, b, circuit=None, *, at=AT, **options):
        options.setdefault("proof", "static")
        return b.machine((circuit or channel()).at(*at), walk=False,
                         **options)


class CheckTwoTests(StreamWriterCase):
    """Check 2: a stream part's cell, and every other flow."""

    def test_a_captured_stream_is_written_and_again_writes_nothing(self):
        """The channel is written, each flow at its captured level, and
        written again over itself in a later session writes nothing and
        leaves every region file as it was."""
        directory, save, b = self.session()
        result = self.write(b)
        self.assertGreater(result.written, 0)
        save.save()
        save = MinecraftSave.load(directory)
        for a in range(8):
            self.assertEqual(
                save.get_block(SOURCE[0] + a, SOURCE[1], SOURCE[2]),
                BlockState("minecraft:water", {"level": str(a)}))
        before = regions(directory)
        b = Builder(save)
        again = self.write(b)
        self.assertEqual(again.written, 0)
        save.save()
        self.assertEqual(regions(directory), before)

    def test_finish_names_nothing_of_a_stream_at_rest(self):
        directory, save, b = self.session()
        self.write(b)
        done = b.finish()
        self.assertEqual((done.machines_checked, list(done.machines),
                          list(done.machines_not_at_rest)), (1, [], []))
        self.assertFalse([line for line in done.machines_unjudged
                          if "water" in str(line)])

    def test_a_schematic_naming_its_streams_is_written(self):
        """Read back off its schematic with its intent, the channel's flows
        are stream parts again, and it is written."""
        schematic = channel().at(*AT).to_schematic(5136)
        back = Circuit.from_schematic(schematic)
        self.assertEqual(sum(part.kind == "stream" for part in back.parts),
                         7)
        directory, save, b = self.session()
        self.assertGreater(self.write(b, back).written, 0)

    def test_a_found_flow_is_refused_as_before(self):
        """The same cells read with ``intent=False``, or with ``Streams``
        taken out of the schematic's intent, are found flows, never
        streams, and check 2 refuses the first in ``_fluid_unlaid``'s
        words, nothing written."""
        schematic = channel().at(*AT).to_schematic(5136)
        blind = Circuit.from_schematic(schematic, intent=False)
        stripped = channel().at(*AT).to_schematic(5136)
        del stripped.metadata["HeatonVoxel"]["Streams"]
        unnamed = Circuit.from_schematic(stripped)
        for circuit in (blind, unnamed):
            with self.subTest(circuit=circuit.name):
                self.assertFalse([part for part in circuit.parts
                                  if part.kind == "stream"])
                directory, save, b = self.session()
                self.assertRefused(
                    b, directory, save, lambda: self.write(b, circuit),
                    "cannot be written: " + FOUND_FLOW, kind=NBTError)

    def test_a_stream_the_table_no_longer_gives_is_refused_by_cell(self):
        """A stream made under one table and written under another -- its
        cell settled at another level, its cell gone, its unit gone -- is
        refused by cell in check 2, the table looked up again, nothing
        written; and so is one whose entry is damaged, no longer the
        table's own shape, never a raw error."""
        made = channel()
        moved = dict(SETTLED)
        moved[(3, 0, 0)] = "minecraft:water[level=4]"
        gone = {cell: text for cell, text in SETTLED.items()
                if cell != (3, 0, 0)}
        cases = (
            ({UNIT: TABLE[UNIT][:3] + (moved,)},
             "minecraft:water[level=3] is a stream at cell (3, 0, 0) of "
             "captured unit abababababab, which the game settled as "
             "minecraft:water[level=4]: flowing water is written only as the "
             "game settled it"),
            ({UNIT: TABLE[UNIT][:3] + (gone,)},
             "minecraft:water[level=3] is a stream at cell (3, 0, 0) of "
             "captured unit abababababab, which the captured table no longer "
             "gives as a block state, and python tools/probe_machines.py "
             "--version 26.4.1 --family captures settles it"),
            ({},
             "minecraft:water[level=1] is a stream of captured unit "
             "abababababab, which the captured table no longer holds"),
            ({UNIT: ("ItemStream",)},
             "minecraft:water[level=1] is a stream of captured unit "
             "abababababab, whose entry in the captured table is damaged"),
            ({UNIT: TABLE[UNIT][:3] + (None,)},
             "minecraft:water[level=1] is a stream of captured unit "
             "abababababab, whose entry in the captured table is damaged"),
            ({UNIT: 5},
             "minecraft:water[level=1] is a stream of captured unit "
             "abababababab, whose entry in the captured table is damaged"),
        )
        for table, words in cases:
            with self.subTest(words=words[:40]):
                directory, save, b = self.session()
                with mock.patch.object(captured, "UNITS", table):
                    self.assertRefused(
                        b, directory, save, lambda: self.write(b, made),
                        "machine 'stream' cannot be written: " + words,
                        kind=NBTError)

    def test_water_run_into_a_cell_of_it_is_refused_as_before(self):
        """With a flow run into one of its glass walls, a rerun is refused
        at check 9, the standing refusal of what stands in a machine's
        cell, and nothing written."""
        directory, save, b = self.session()
        self.write(b)
        save.save()
        save = MinecraftSave.load(directory)
        save.set_block(*WALL, BlockState("minecraft:water", {"level": "2"}))
        b = Builder(save)
        self.assertRefused(b, directory, save, lambda: self.write(b),
                           "(10, 64, 9)", "minecraft:water[level=2]")


def changed(drop, *added) -> Circuit:
    """:func:`channel` with the parts at the cells ``drop`` names taken out
    and ``added`` put in."""
    return Circuit([part for part in channel().parts if part.at not in drop]
                   + list(added), name="stream")


def box(save, cell) -> None:
    """Set a water source at ``cell`` of ``save``, glass on its four sides
    and over it."""
    x, y, z = cell
    save.set_block(x, y, z, BlockState("minecraft:water", {"level": "0"}))
    for near in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1),
                 (x, y, z + 1), (x, y + 1, z)):
        save.set_block(*near, BlockState(GLASS))


#: The words check 11 opens its refusal with.
UNSETTLED = ("machine 'stream' cannot be written: its water would not stand "
             "as laid, and water is written only as the game leaves it -- ")


class CheckElevenTests(StreamWriterCase):
    """Check 11: ``survey.settled`` over a plan holding a stream or a
    bubble column, each cell the game would change refused by cell with
    what it becomes, before any write."""

    def test_a_flow_off_its_level_is_refused_by_cell(self):
        """A table that captured the flow at across 3 one level too weak
        passes check 2, the part made under it, and check 11 refuses it
        by cell, the level the game gives it named, nothing written."""
        moved = dict(SETTLED)
        moved[(3, 0, 0)] = "minecraft:water[level=4]"
        with mock.patch.object(captured, "UNITS",
                               {UNIT: TABLE[UNIT][:3] + (moved,)}):
            directory, save, b = self.session()
            refused = self.assertRefused(
                b, directory, save, lambda: self.write(b),
                UNSETTLED + "2 cells, first: (11, 64, 8): "
                "minecraft:water[level=4] becomes minecraft:water[level=3] "
                "-- a flow of amount 4 where the water round it makes a "
                "flow of amount 5")
        self.assertEqual([fault.split(":")[0] for fault in refused.faults],
                         ["(11, 64, 8)", "(12, 64, 8)"])

    def test_a_wall_out_is_refused_as_a_leak(self):
        """The glass wall beside the flow at across 2 left out: the flow
        runs into its cell, which ``_contain_plan`` refuses by cell, as it
        refuses any water a plan lets out."""
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: self.write(b, changed({(2, 0, 1)})),
            "machine 'stream' would let water out: (10, 64, 9): the water "
            "at (10, 64, 8) spreads into the minecraft:air")

    def test_a_source_over_soul_sand_is_refused_by_cell(self):
        """The source of the channel laid over soul sand, which the game
        turns into a bubble column, is refused by cell, the column named."""
        circuit = changed({(0, -1, 0)},
                          Part.block((0, -1, 0), "minecraft:soul_sand"))
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: self.write(b, circuit, dig=True),
            UNSETTLED + "(8, 64, 8): minecraft:water[level=0] becomes "
            "minecraft:bubble_column[drag=false] -- a water source over "
            "minecraft:soul_sand")

    def test_a_column_off_its_floor_is_refused_by_cell(self):
        """A bubble column in the source's cell over the stone course is
        refused by cell, the source it becomes named."""
        circuit = changed({(0, 0, 0)}, Part.bubbles((0, 0, 0)))
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save, lambda: self.write(b, circuit),
            UNSETTLED + "(8, 64, 8): minecraft:bubble_column[drag=false] "
            "becomes minecraft:water[level=0] -- a bubble column with "
            "drag=false over minecraft:stone")

    def test_a_column_on_its_floor_feeds_the_stream_and_is_written(self):
        """The same column over soul sand stands, its flows settle from it
        as from a source, and it is written."""
        circuit = changed({(0, 0, 0), (0, -1, 0)}, Part.bubbles((0, 0, 0)),
                          Part.block((0, -1, 0), "minecraft:soul_sand"))
        directory, save, b = self.session()
        self.assertGreater(self.write(b, circuit, dig=True).written, 0)
        self.assertEqual(save.get_block(*SOURCE),
                         BlockState("minecraft:bubble_column",
                                    {"drag": "false"}))

    def test_the_worlds_source_over_its_column_is_refused_by_cell(self):
        """The world's water source over the column the plan lays on soul
        sand, boxed in glass, which ``settled`` does not judge, is refused
        by its cell, the column it becomes named, nothing written."""
        circuit = changed({(0, 0, 0), (0, -1, 0)}, Part.bubbles((0, 0, 0)),
                          Part.block((0, -1, 0), "minecraft:soul_sand"))
        directory, save, b = self.session()
        box(save, (8, 65, 8))
        self.assertRefused(
            b, directory, save,
            lambda: self.write(b, circuit, dig=True),
            UNSETTLED + "(8, 65, 8): minecraft:water[level=0] becomes "
            "minecraft:bubble_column[drag=false] -- the world's water "
            "source over the minecraft:bubble_column[drag=false] the plan "
            "lays at (8, 64, 8)")

    def test_a_rerun_is_held_to_its_standing_cells_too(self):
        """Written, then the world's source set over the flow at across 3,
        boxed in glass: a rerun, which would write nothing, is refused at
        check 11 by that flow's cell, since the check reads the whole plan
        and not only what it writes."""
        directory, save, b = self.session()
        self.write(b)
        save.save()
        save = MinecraftSave.load(directory)
        box(save, (FLOW_3[0], FLOW_3[1] + 1, FLOW_3[2]))
        b = Builder(save)
        self.assertRefused(
            b, directory, save, lambda: self.write(b),
            UNSETTLED, "(11, 64, 8): minecraft:water[level=3] becomes "
            "minecraft:water[level=8]")

    def test_a_plan_with_no_stream_or_column_never_calls_settled(self):
        """A basin of one source in glass, no stream and no column in it,
        is written without ``settled`` asked; the channel asks it once."""
        basin = Circuit(
            [Part.block((a, -1, o), STONE, casing=True)
             for a in (-1, 0, 1) for o in (-1, 0, 1)]
            + [Part.block(at, GLASS) for at in ((-1, 0, 0), (1, 0, 0),
                                                 (0, 0, -1), (0, 0, 1))]
            + [Part.water((0, 0, 0))], name="basin")
        with mock.patch.object(mixin, "settled",
                               wraps=settled) as asked:
            directory, save, b = self.session()
            self.assertGreater(self.write(b, basin).written, 0)
            self.assertEqual(asked.call_count, 0)
            directory, save, b = self.session()
            self.write(b)
            self.assertEqual(asked.call_count, 1)


class UnjudgedTests(StreamWriterCase):
    """What the result names of the water: the ride below ``run`` and
    ``tiled``, and each chunk border the water crosses at every proof."""

    #: The channel laid with its flows across the border at x=16.
    ACROSS = (12, 63, 8)

    BORDER = ("it crosses the chunk border x=16 in its water: the game's "
              "test server force-loads chunks, and an item stops where a "
              "chunk nobody is near does not tick entities, so a ride "
              "across it is not judged")

    def test_static_names_the_ride_and_the_border(self):
        directory, save, b = self.session()
        result = self.write(b, at=self.ACROSS)
        self.assertEqual(result.proof.level, "static")
        self.assertIn(mixin._RIDE_ASPECT, result.unjudged)
        self.assertEqual(result.unjudged[-2:],
                         (mixin._RIDE_ASPECT, self.BORDER))

    def test_in_one_chunk_no_border_is_named(self):
        directory, save, b = self.session()
        result = self.write(b)
        self.assertEqual(result.unjudged[-1], mixin._RIDE_ASPECT)
        self.assertFalse([entry for entry in result.unjudged
                          if "chunk border" in entry])

    def test_run_names_the_border_and_not_the_ride(self):
        self.verdicts.update(test_machine.switch_verdicts(channel()))
        directory, save, b = self.session()
        result = self.write(b, at=self.ACROSS, proof="run")
        self.assertEqual(result.proof.level, "run")
        self.assertNotIn(mixin._RIDE_ASPECT, result.unjudged)
        self.assertEqual(result.unjudged[-1], self.BORDER)

    def test_the_cell_over_an_items_nets_hopper_is_in_the_ride(self):
        """Where the ride ends counts: a hopper beside the channel's far
        end, its items net to a chest beyond it, stands the cell over it
        across x=16 from every water cell, and that border is named."""
        circuit = channel()
        catch = Circuit(
            list(circuit.parts)
            + [Part.hopper((9, 0, 0), into="east"),
               Part.chest((10, 0, 0), front="south")],
            name="stream",
            nets=[Net("catch", ((9, 0, 0),), ((10, 0, 0),), kind="items")])
        placed = catch.at(*AT)
        water = [placed.world_cell(part.at) for part in placed.parts
                 if part.kind in mixin._WATER_KINDS]
        self.assertEqual(mixin._chunk_borders(water), [])
        self.assertEqual(placed.world_cell((9, 1, 0))[0], 17)
        directory, save, b = self.session()
        result = self.write(b, catch)
        self.assertEqual(result.unjudged[-2:],
                         (mixin._RIDE_ASPECT, self.BORDER))

    def test_a_plan_with_no_stream_names_neither(self):
        basin = Circuit(
            [Part.block((a, -1, o), STONE, casing=True)
             for a in (-1, 0, 1) for o in (-1, 0, 1)]
            + [Part.block(at, GLASS) for at in ((-1, 0, 0), (1, 0, 0),
                                                 (0, 0, -1), (0, 0, 1))]
            + [Part.water((0, 0, 0))], name="basin")
        directory, save, b = self.session()
        result = self.write(b, basin, at=(16, 63, 8))
        self.assertFalse([entry for entry in result.unjudged
                          if "water" in entry])


class AtRestTests(StreamWriterCase):
    """``verify(at_rest=True)`` holds a stream cell as any cell."""

    def test_a_written_stream_verifies_and_a_moved_flow_does_not(self):
        directory, save, b = self.session()
        self.write(b)
        placed = channel().at(*AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        save.set_block(*FLOW_3, BlockState("minecraft:water",
                                           {"level": "5"}))
        complaints = placed.verify(save, at_rest=True)
        self.assertEqual(len(complaints), 1)
        self.assertIn(str(FLOW_3), complaints[0])
        self.assertIn("minecraft:water[level=5]", complaints[0])


if __name__ == "__main__":
    unittest.main()
