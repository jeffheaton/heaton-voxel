"""Tests for craft.render's machine text: one height of a machine as text,
two characters a cell.

The kind view draws a block by the game's own classes, never by its id, so
its table is held to the classes the generated facts read out of the jar:
every class a row names is one some block has, every row draws some block,
and every block the game has is drawn by the first row naming one of its
classes, or else by the first fallback it meets -- each written out here
from the table's words, not read back from the code. A part's arrow is held
to the facts too: the way a repeater's strong signal leaves, the side a
lever, button or torch hangs on.

The power and fault views are 1d's static model, printed: their texts for
the sample lamp line are written out literally, unplaced and placed facing
west, with and without the legend, beside the same line with its lever
pulled; a stale dust and a lamp lit with nothing to light it are marked as
cells that would change, a block no rule here judges is marked as not
judged, and a piston powered and held back by what it cannot push is
marked ``#``, counted and said only where the report holds one. Both views end saying what they read and that nothing has run the
machine, and both refuse a world that runs the experimental redstone,
which the kind view still draws. Over a save, the world round a machine is
drawn with it, a chunk that is not there as ``??``, a plan not yet written
over the world it will stand in, and the machine the game made itself in
the 26.3 fixture as it stands.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from circuits import SAMPLES  # noqa: E402
from fixtures import MODERN_LEVEL_DAT, MODERN_REGION  # noqa: E402
from heaton_voxel.block_defaults import default_properties  # noqa: E402
from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView, WorldFlags  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    classes_of,
    FACES,
    facts,
    family_of,
    footing,
    mechanics,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS, FLUIDS  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.render import (  # noqa: E402
    MACHINE_GLYPHS,
    MACHINE_MODES,
    machine_text,
)
from heaton_voxel.nbt import (  # noqa: E402
    NBTError,
    TAG_STRING,
    TagList,
    TagString,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import STRUCTURE_VOID  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402
from tests.test_machine_words import barred_words  # noqa: E402

AT = (0, 0, 0)
SIDES = ("north", "south", "east", "west")
OPPOSITE6 = {"down": "up", "up": "down", "north": "south",
             "south": "north", "east": "west", "west": "east"}
FLAGS = (False, True)

#: The arrow for each of the six directions, as the table's words give it.
ARROW = {"north": "^", "south": "v", "east": ">", "west": "<", "up": "u",
         "down": "d"}

#: 4.6's rows, written out from the table: the class each names and the
#: first character it draws, in the table's order. A default dust is a
#: dot, a default comparator compares, and a sticky piston is the one
#: block drawn by its id (``Q``).
ROW_CHARS = (
    ("RedstoneWireBlock", "."), ("RepeaterBlock", "R"),
    ("ComparatorBlock", "C"), ("RedstoneWallTorchBlock", "T"),
    ("RedstoneTorchBlock", "T"), ("LeverBlock", "L"), ("ButtonBlock", "B"),
    ("BasePressurePlateBlock", "_"), ("RedstoneLampBlock", "O"),
    ("ObserverBlock", "E"), ("PistonBaseBlock", "P"),
    ("PistonHeadBlock", "="), ("MovingPistonBlock", "M"),
    ("HopperBlock", "H"), ("DropperBlock", "D"), ("DispenserBlock", "X"),
    ("CrafterBlock", "F"), ("NoteBlock", "N"), ("CopperBulbBlock", "U"),
    ("TntBlock", "&"), ("DaylightDetectorBlock", "Y"), ("TargetBlock", "@"),
    ("PoweredBlock", "*"), ("SlimeBlock", "s"), ("HoneyBlock", "h"),
    ("DoorBlock", "/"), ("TrapDoorBlock", "t"), ("FenceGateBlock", "g"),
    ("BaseRailBlock", "r"), ("ChestBlock", "c"), ("BarrelBlock", "b"),
    ("AbstractFurnaceBlock", "f"),
)

#: The fallbacks, in the order they are tried, with both characters each
#: draws: a fluid, a block entity, a signal source, a block that reads a
#: signal, a conductor, anything else.
FALLBACKS = (("fluid", "~~"), ("block entity", "e "), ("source", "$ "),
             ("reader", "% "), ("conductor", "##"), ("other", "::"))

#: The sample lamp line placed facing west: its line runs south along z.
WEST = Frame((12, 63, -3), "west")

#: The D7 sentence every static view ends with.
D7 = "This says it sits as written. Nothing here has run it."

_RULERS = "   0 0 0 0 0\n   0 1 2 3 4\n"
_WEST_RULERS = "    1\n    2\n"
_KIND_LEGEND = (
    "\n.-|+ dust: . a dot, - along x, | along z, + both ways"
    "\nR repeater, arrow its output"
    "\nL lever, arrow the block it is on"
    "\nO redstone lamp"
    "\narrows: ^ north, v south, > east, < west, u up, d down")
_LEVELS = "\nlevels: . none, 1 to f the signal in hex, ? not judged"
_MARKS = "\nmarks: ! would change at its next update, ? not judged"

#: Appendix B's lamp line, ``text(up=0)`` in every mode, unplaced and
#: placed by :data:`WEST`, without and with its legend: a floor lever, two
#: dust joined along x, a repeater whose signal leaves east, and a lamp,
#: the lever off and so nothing powered.
GOLDEN = {
    ("kind", "unplaced"): _RULERS + "0 Ld----R>O\ny=0, kind",
    ("power", "unplaced"): (
        _RULERS + "0  . . . . .\ny=0, power\n"
        "5 cells read, 0 not judged. " + D7),
    ("fault", "unplaced"): (
        _RULERS + "0 L - - R O\ny=0, fault\n"
        "5 cells read, 5 judged, 0 would change, 0 not judged. " + D7),
    ("kind", "west"): (
        _WEST_RULERS + "-3 Ld\n-2 |\n-1 |\n 0 Rv\n 1 O\ny=64, kind"),
    ("power", "west"): (
        _WEST_RULERS + "-3  .\n-2  .\n-1  .\n 0  .\n 1  .\ny=64, power\n"
        "5 cells read, 0 not judged. " + D7),
    ("fault", "west"): (
        _WEST_RULERS + "-3 L\n-2 |\n-1 |\n 0 R\n 1 O\ny=64, fault\n"
        "5 cells read, 5 judged, 0 would change, 0 not judged. " + D7),
}

#: The legend each mode adds under its text.
LEGEND = {"kind": _KIND_LEGEND, "power": _LEVELS, "fault": _MARKS}


def drawn(state) -> str:
    """The two characters the kind view draws one block with, alone in a
    plan, a smooth stone east of it so a space it ends in is not
    stripped."""
    view = PlanView.of({AT: state, (1, 0, 0): "minecraft:smooth_stone"})
    return machine_text(view, 0, AT, (1, 0, 0)).splitlines()[2][2:4]


def toward(signals) -> frozenset:
    """The directions a signal goes: the neighbor in direction ``d`` asks
    the face opposite ``d`` (``Mechanics.weak``'s docstring)."""
    return frozenset(d for d in FACES
                     if signals[FACES.index(OPPOSITE6[d])] != 0)


def worked(state: BlockState) -> BlockState:
    """A part's state powered or lit: what gives off its signal."""
    for prop, value in (("powered", "true"), ("lit", "true")):
        if prop in state.properties:
            return state.with_properties(**{prop: value})
    return state


BUTTONS = sorted(name for name in BLOCK_IDS
                 if "ButtonBlock" in classes_of(name))
PLATES = sorted(name for name in BLOCK_IDS
                if "BasePressurePlateBlock" in classes_of(name))


def every_part():
    """Every phase-1 part with every value of every intent that aims it or
    sets what it declares, as its constructor writes it."""
    for toward_ in SIDES:
        for delay in (1, 2, 3, 4):
            for powered in FLAGS:
                for locked in FLAGS:
                    yield Part.repeater(AT, toward=toward_, delay=delay,
                                        powered=powered, locked=locked)
    for lit in FLAGS:
        yield Part.torch(AT, on="down", lit=lit)
        for on in SIDES:
            yield Part.torch(AT, on=on, lit=lit)
        yield Part.lamp(AT, lit=lit)
    for powered in FLAGS:
        for on in ("down", "up"):
            for handle in SIDES:
                yield Part.lever(AT, on=on, handle=handle, powered=powered)
        for on in SIDES:
            yield Part.lever(AT, on=on, powered=powered)
    for block in BUTTONS:
        for on in ("down", "up"):
            for handle in SIDES:
                yield Part.button(AT, on=on, handle=handle, block=block)
        for on in SIDES:
            yield Part.button(AT, on=on, block=block)
    for block in PLATES:
        yield Part.plate(AT, block=block)


class TableTests(unittest.TestCase):
    """The kind view's table, held to the game's own classes."""

    def test_the_modes(self):
        self.assertEqual(MACHINE_MODES, ("kind", "power", "fault"))

    def test_the_rows_are_the_tables(self):
        self.assertEqual([(row[0], row[1][0]) for row in MACHINE_GLYPHS
                          if row[0] is not None], list(ROW_CHARS))
        self.assertEqual([(row[0], row[1] + row[2]) for row in MACHINE_GLYPHS
                          if row[0] is None],
                         [(None, chars) for _, chars in FALLBACKS],
                         "the six fallbacks, in their order, last")
        self.assertEqual(MACHINE_GLYPHS[-6][0], None)
        for row in MACHINE_GLYPHS:
            with self.subTest(row=row):
                self.assertEqual(len(row), 4)
                cls, chars, arrow, words = row
                self.assertTrue(chars and words)
                self.assertTrue(len(arrow) == 1 or arrow in (
                    "output", "on", "facing", "front", "east"), arrow)
                self.assertEqual(barred_words(words), [])
                self.assertNotIn("minecraft:", words)

    def test_every_class_a_row_names_is_one_some_block_has(self):
        chains = [set(classes_of(name)) for name in BLOCK_IDS]
        for cls, _ in ROW_CHARS:
            with self.subTest(cls=cls):
                self.assertTrue(any(cls in chain for chain in chains),
                                f"no block of the game is a {cls}: the row "
                                f"is stale")

    def test_the_first_characters_are_unique_but_for_the_two_torch_rows(self):
        seen: dict = {}
        for cls, chars, _, _ in MACHINE_GLYPHS:
            for char in chars:
                seen.setdefault(char, []).append(cls)
        shared = {char: rows for char, rows in seen.items() if len(rows) > 1}
        self.assertEqual(shared, {"T": ["RedstoneWallTorchBlock",
                                        "RedstoneTorchBlock"]})
        self.assertNotIn("?", seen, "?? is a cell that could not be read")
        self.assertNotIn(" ", seen, "two spaces are air")

    def test_every_block_is_drawn_by_its_first_row_or_fallback(self):
        names = sorted(name for name in BLOCK_IDS
                       if name not in AIR_BLOCKS and name != STRUCTURE_VOID)
        states = {(i, 0, 0): BlockState(name, default_properties(name))
                  for i, name in enumerate(names)}
        row = machine_text(PlanView.of(states), 0, (0, 0, 0),
                           (len(names) - 1, 0, 0)).splitlines()[2][2:]
        row = row.ljust(2 * len(names))
        rows_drawn = {cls: 0 for cls, _ in ROW_CHARS}
        for i, name in enumerate(names):
            chain = classes_of(name)
            cls = next((cls for cls, _ in ROW_CHARS if cls in chain), None)
            if cls is not None:
                rows_drawn[cls] += 1
                want = "Q" if name == "minecraft:sticky_piston" else dict(
                    ROW_CHARS)[cls]
                got = row[2 * i]
            else:
                properties = default_properties(name)
                record = mechanics(name, properties)
                tests = (name in FLUIDS, record.block_entity, record.source,
                         family_of(name) is not None,
                         facts(name, properties).conductor, True)
                want = FALLBACKS[tests.index(True)][1]
                got = row[2 * i:2 * i + 2]
            if got != want:
                self.fail(f"{name} is drawn {got!r}, not {want!r}")
        self.assertEqual([cls for cls, n in rows_drawn.items() if not n], [],
                         "a row an earlier row shadows draws nothing")
        self.assertGreater(len(names), 1200)

    def test_the_fallbacks_are_tried_in_their_order(self):
        # Each block meets the test of its fallback and every one after it
        # its facts name, so a fallback tried out of order draws it wrong.
        for name, want, also in (
                ("minecraft:water", "~~", ()),
                ("minecraft:lava", "~~", ()),
                ("minecraft:kelp", "~~", ()),
                ("minecraft:lectern", "e ", ("source",)),
                ("minecraft:bell", "e ", ("reader",)),
                ("minecraft:jukebox", "e ", ("source", "conductor")),
                ("minecraft:command_block", "e ", ("reader", "conductor")),
                ("minecraft:lightning_rod", "$ ", ()),
                ("minecraft:tripwire_hook", "$ ", ()),
                ("minecraft:big_dripleaf", "% ", ()),
                ("minecraft:stone", "##", ()),
                ("minecraft:glass", "::", ())):
            with self.subTest(name=name):
                self.assertEqual(drawn(name), want)
                record = mechanics(name)
                met = {"source": record.source,
                       "reader": family_of(name) is not None,
                       "conductor": facts(name).conductor}
                for test in also:
                    self.assertTrue(met[test], f"{name} is a {test} too")

    def test_a_state_picks_its_character_where_its_row_has_several(self):
        for state, want in (
                ("minecraft:comparator[facing=north,mode=compare]", "Cv"),
                ("minecraft:comparator[facing=north,mode=subtract]", "Sv"),
                ("minecraft:piston[facing=up]", "Pu"),
                ("minecraft:sticky_piston[facing=up]", "Qu")):
            with self.subTest(state=state):
                self.assertEqual(drawn(state), want)

    def test_the_legend_says_each_row_drawn_once_in_table_order(self):
        view = PlanView.of({
            (0, 0, 0): "minecraft:water",
            (1, 0, 0): "minecraft:redstone_torch",
            (2, 0, 0): "minecraft:redstone_wall_torch[facing=north]",
            (3, 0, 0): "minecraft:glass", (0, 0, 1): "minecraft:stone",
            (1, 0, 1): "minecraft:redstone_wire[east=none,north=none,"
                       "power=0,south=none,west=none]",
            (2, 0, 1): "minecraft:lectern"})
        self.assertEqual(machine_text(view, 0, (0, 0, 0), (3, 0, 1),
                                      legend=True), "\n".join([
            "   0 0 0 0", "   0 1 2 3", "0 ~~TdTv::", "1 ##. e", "y=0, kind",
            ".-|+ dust: . a dot, - along x, | along z, + both ways",
            "T redstone torch, arrow the block it is on",
            "~ water or lava, or a block that always holds water",
            "e a block entity no row names",
            "# a block that conducts",
            ": a block that does not conduct",
            "arrows: ^ north, v south, > east, < west, u up, d down"]))
        plain = PlanView.of({(0, 0, 0): "minecraft:glass",
                             (2, 0, 0): "minecraft:glass"})
        self.assertEqual(machine_text(plain, 0, (0, 0, 0), (2, 0, 0),
                                      legend=True),
                         "   0 0 0\n   0 1 2\n0 ::  ::\ny=0, kind\n"
                         ": a block that does not conduct",
                         "no arrow drawn, no arrows said")

    def test_dust_is_drawn_by_its_shape_and_runs_on_east(self):
        def dust(north, south, east, west):
            return (f"minecraft:redstone_wire[east={east},north={north},"
                    f"power=0,south={south},west={west}]")

        for state, want in (
                (dust("none", "none", "none", "none"), ". "),
                (dust("side", "side", "side", "side"), "+-"),
                (dust("none", "none", "side", "side"), "--"),
                (dust("none", "none", "up", "side"), "--"),
                (dust("none", "none", "none", "side"), "- "),
                (dust("none", "none", "side", "none"), "--"),
                (dust("side", "side", "none", "none"), "| "),
                (dust("up", "none", "none", "none"), "| "),
                (dust("side", "none", "side", "none"), "+-"),
                (dust("none", "side", "none", "side"), "+ "),
                (dust("side", "side", "none", "side"), "+ ")):
            with self.subTest(state=state):
                self.assertEqual(drawn(state), want)


class ArrowTests(unittest.TestCase):
    """A part's arrow is where its facts say it gives off or hangs, and the
    other rows' arrows are their states' words."""

    def test_every_part_points_where_its_facts_say(self):
        checked = 0
        for part in every_part():
            state = part.cells[AT]
            facts_ = mechanics(state.name, worked(state).properties)
            with self.subTest(part=part):
                if part.kind == "repeater":
                    (side,) = toward(facts_.strong)
                    want = "R" + ARROW[side]
                elif part.kind in ("lever", "button"):
                    (side,) = toward(facts_.strong)
                    want = "LB"[part.kind == "button"] + ARROW[side]
                elif part.kind == "torch":
                    ((side, _),) = footing(state.name, state.properties)
                    want = "T" + ARROW[side]
                elif part.kind == "plate":
                    ((side, _),) = footing(state.name, state.properties)
                    self.assertEqual(side, "down")
                    want = "_d"
                else:
                    want = "O "
                self.assertEqual(drawn(state), want)
                checked += 1
        self.assertGreater(checked, 280)

    def test_an_observer_points_where_its_signal_leaves(self):
        for facing in FACES:
            state = f"minecraft:observer[facing={facing},powered=true]"
            (side,) = toward(mechanics(
                "minecraft:observer", {"facing": facing,
                                       "powered": "true"}).strong)
            with self.subTest(facing=facing):
                self.assertEqual(side, OPPOSITE6[facing])
                self.assertEqual(drawn(state), "E" + ARROW[side])

    def test_the_other_rows_arrows_written_out(self):
        for state, want in (
                ("minecraft:comparator[facing=west]", "C>"),
                ("minecraft:piston[facing=down]", "Pd"),
                ("minecraft:sticky_piston[facing=west]", "Q<"),
                ("minecraft:piston_head[facing=east]", "=>"),
                ("minecraft:moving_piston[facing=east]", "M "),
                ("minecraft:hopper[facing=down]", "Hd"),
                ("minecraft:hopper[facing=south]", "Hv"),
                ("minecraft:dropper[facing=up]", "Du"),
                ("minecraft:dispenser[facing=north]", "X^"),
                ("minecraft:crafter[orientation=east_up]", "F>"),
                ("minecraft:crafter[orientation=down_north]", "Fd"),
                ("minecraft:note_block", "N "),
                ("minecraft:copper_bulb", "U "),
                ("minecraft:tnt", "& "),
                ("minecraft:daylight_detector", "Y "),
                ("minecraft:target", "@ "),
                ("minecraft:redstone_block", "* "),
                ("minecraft:slime_block", "s "),
                ("minecraft:honey_block", "h "),
                ("minecraft:iron_door[facing=east]", "/>"),
                ("minecraft:oak_trapdoor[facing=north]", "t^"),
                ("minecraft:oak_fence_gate[facing=south]", "gv"),
                ("minecraft:powered_rail", "r "),
                ("minecraft:trapped_chest[facing=west]", "c<"),
                ("minecraft:barrel[facing=up]", "bu"),
                ("minecraft:blast_furnace[facing=east]", "f>")):
            with self.subTest(state=state):
                self.assertEqual(drawn(state), want)

    def test_a_cells_kind_reads_no_model(self):
        with mock.patch.object(redstone, "power_level",
                               side_effect=AssertionError("asked")), \
                mock.patch.object(redstone, "rest_state",
                                  side_effect=AssertionError("asked")):
            text = SAMPLES["lamp line"].text(0)
        self.assertEqual(text, GOLDEN[("kind", "unplaced")])


def pulled() -> Circuit:
    """The sample lamp line with its lever declared pulled: the circuit
    settles its dust from the lever, and keeps the repeater and the lamp as
    declared, unpowered and dark."""
    return Circuit(
        [Part.block((a, -1, 0), "minecraft:smooth_stone", casing=True)
         for a in range(5)]
        + [Part.lever((0, 0, 0), on="down", powered=True),
           Part.dust((1, 0, 0)), Part.dust((2, 0, 0)),
           Part.repeater((3, 0, 0), toward="east"), Part.lamp((4, 0, 0))],
        name="pulled")


class GoldenTests(unittest.TestCase):
    """Appendix B's lamp line, in all three modes, unplaced and placed,
    without and with the legend: literal text."""

    def test_the_lamp_line_in_every_mode(self):
        line = SAMPLES["lamp line"]
        for (mode, where), want in GOLDEN.items():
            circuit = line if where == "unplaced" else line.turned(WEST)
            for legend in FLAGS:
                with self.subTest(mode=mode, where=where, legend=legend):
                    text = circuit.text(0, mode=mode, legend=legend)
                    self.assertEqual(
                        text, want + (LEGEND[mode] if legend else ""))
                    self.assertEqual(barred_words(text), [])
                    self.assertNotIn("minecraft:", text)

    def test_the_view_of_a_plan_alone_is_the_circuits_text(self):
        placed = SAMPLES["lamp line"].turned(WEST)
        view = PlanView.of(placed.world_cells())
        for mode in MACHINE_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(
                    machine_text(view, 64, (12, 7, -3), (12, -9, 1),
                                 mode=mode), GOLDEN[(mode, "west")])

    def test_a_circuits_text_spans_its_volume_too(self):
        self.assertEqual(SAMPLES["switch and lamp"].text(0), "\n".join([
            "    0 0 0", "    0 1 2", "-1", " 0 Ld--+", " 1     |",
            " 2     O", "y=0, kind"]), "the row its access is kept clear in")

    def test_the_floor_course(self):
        self.assertEqual(SAMPLES["lamp line"].text(-1),
                         _RULERS + "0 ##########\ny=-1, kind")
        self.assertEqual(SAMPLES["lamp line"].text(-1, legend=True),
                         _RULERS + "0 ##########\ny=-1, kind\n"
                         "# a block that conducts")

    def test_pulled_the_signal_shows_and_the_repeater_would_turn_on(self):
        line = pulled()
        self.assertEqual(line.text(0), GOLDEN[("kind", "unplaced")])
        self.assertEqual(line.text(0, mode="power", legend=True), (
            _RULERS + "0  f f e . .\ny=0, power\n"
            "5 cells read, 0 not judged. " + D7 + _LEVELS))
        self.assertEqual(line.text(0, mode="fault", legend=True), (
            _RULERS + "0 L - - R!O\ny=0, fault\n"
            "5 cells read, 5 judged, 1 would change, 0 not judged. " + D7
            + _MARKS + "\n(3, 0, 0) repeater: would turn on 2 ticks after "
            "its next neighbor update: its input is 14"))
        self.assertEqual(line.text(-1, mode="power"), (
            _RULERS + "0  f f e . .\ny=-1, power\n"
            "5 cells read, 0 not judged. " + D7),
            "a conductor shows the strong power it hands on: the lever's "
            "under it, each dust's under it")

    def test_a_row_of_nothing_says_it_read_nothing(self):
        self.assertEqual(SAMPLES["lamp line"].text(3, mode="fault"), (
            _RULERS + "0\ny=3, fault\n"
            "0 cells read, 0 judged, 0 would change, 0 not judged. " + D7))
        one = Circuit([Part.lamp((0, 0, 0))], name="one")
        self.assertEqual(one.text(0, mode="power"), (
            "   0\n   0\n0  .\ny=0, power\n1 cell read, 0 not judged. " + D7))


#: A stone button on the floor, unpressed: a signal source no rule here
#: judges, which the fault view marks ``?``.
BUTTON = "minecraft:stone_button[face=floor,facing=north,powered=false]"


class FaultTests(MachineSceneCase):
    """A scene stamped with what no circuit settles: a dust stored a dot
    where the wire rule joins a line, a lamp lit with nothing to light it,
    and a stone button, which no rule here judges."""

    def stamped(self):
        directory, save = self.scene()
        stale = Schematic.new(6, 1, 1, 5023)
        stale.set_block(0, 0, 0, "minecraft:lever[face=floor,facing=north,"
                                 "powered=false]")
        stale.set_block(1, 0, 0, "minecraft:redstone_wire[east=none,"
                                 "north=none,power=0,south=none,west=none]")
        stale.set_block(3, 0, 0, "minecraft:redstone_lamp[lit=true]")
        stale.set_block(5, 0, 0, "minecraft:stone_button[face=floor,"
                                 "facing=north,powered=false]")
        Builder(save).stamp(stale, (4, 64, 4))
        return save

    def test_what_would_change_and_what_no_rule_judges(self):
        save = self.stamped()
        rulers = "   0 0 0 0 0 0 0 1\n   3 4 5 6 7 8 9 0\n"
        footer = ("4 cells read, 3 judged, 2 would change, 1 not judged. "
                  + D7)
        text = machine_text(save, 64, (3, 0, 3), (10, 0, 5), mode="fault")
        self.assertEqual(text, rulers + "3\n4   L .!  O!  B?\n5\ny=64, "
                         "fault\n" + footer)
        self.assertEqual(
            machine_text(save, 64, (3, 0, 3), (10, 0, 5), mode="fault",
                         legend=True),
            text + _MARKS
            + "\n(5, 64, 4) redstone_wire: would reshape to joined west and "
              "east at a shape update from up"
              "\n(7, 64, 4) redstone_lamp: would go dark 4 ticks after its "
              "next neighbor update: nothing powers it"
              "\n(9, 64, 4) stone_button: not judged (no rest rule for a "
              "stone button before phase 4)")
        self.assertTrue(text.endswith(D7))
        self.assertEqual(barred_words(text), [])

    def test_the_legend_says_every_cell_in_cell_order(self):
        """Cells that would change and cells not judged are said in one
        list, in cell order, each where it falls: a button no rule judges
        before a lamp that would go dark, and after one."""
        cells = {(0, 0, 0): BUTTON,
                 (1, 0, 0): "minecraft:redstone_lamp[lit=true]",
                 (0, 0, 1): "minecraft:redstone_lamp[lit=true]",
                 (1, 0, 1): BUTTON}
        view = PlanView.of({cell: BlockState.parse(state)
                            for cell, state in cells.items()})
        dark = ("redstone_lamp: would go dark 4 ticks after its next "
                "neighbor update: nothing powers it")
        unjudged = ("stone_button: not judged (no rest rule for a stone "
                    "button before phase 4)")
        self.assertEqual(
            machine_text(view, 0, (0, 0, 0), (1, 0, 1), mode="fault",
                         legend=True),
            "   0 0\n   0 1\n0 B?O!\n1 O!B?\ny=0, fault\n"
            "4 cells read, 2 judged, 2 would change, 2 not judged. " + D7
            + _MARKS
            + f"\n(0, 0, 0) {unjudged}\n(0, 0, 1) {dark}"
              f"\n(1, 0, 0) {dark}\n(1, 0, 1) {unjudged}")

    def test_the_marks_are_the_rest_reports(self):
        save = self.stamped()
        report = redstone.rest_state(PlanView.over(save), [
            (x, 64, 4) for x in (4, 5, 7, 9)])
        self.assertEqual([fault.cell for fault in report.faults],
                         [(5, 64, 4), (7, 64, 4)])
        self.assertEqual([entry.cell for entry in report.unjudged],
                         [(9, 64, 4)])
        self.assertEqual((report.read, report.judged), (4, 3))
        kind = machine_text(save, 64, (3, 0, 3), (10, 0, 5))
        self.assertIn("4   Ld.   O   Bd", kind.splitlines(),
                      "the kind view draws the stale dot as the dot it is")


#: What the fault view's legend says of ``#``, written out here and held
#: equal to ``render._JAM_WORDS`` by the legend texts below, which print it
#: only where the report holds a jam.
_JAM = ("\n# a piston powered and held back: it extends at its next update "
        "once what holds it has gone")


def jammed() -> Circuit:
    """A lever pulled beside a piston that pushes east into obsidian, which
    is IMMOVEABLE: the piston is powered and its structure does not
    resolve, so the game leaves it retracted, at rest and held back."""
    return Circuit(
        [Part.block((a, -1, 0), "minecraft:smooth_stone", casing=True)
         for a in range(3)]
        + [Part.lever((0, 0, 0), on="down", powered=True),
           Part.piston((1, 0, 0), pushing="east"),
           Part.block((2, 0, 0), "minecraft:obsidian")],
        name="jammed")


class JamTests(unittest.TestCase):
    """A jammed piston in the fault view: drawn ``#``, counted in the
    footer as held back, and said in the legend, each only where the rest
    report holds a jam, so a report with none prints as it always did."""

    held = ("is powered and stays retracted: the piston at {at} cannot push "
            "minecraft:obsidian at {by}: it is IMMOVEABLE")

    def test_a_jammed_piston_is_drawn_with_its_line(self):
        cells = {(0, 0, 0): BUTTON,
                 (1, 0, 0): "minecraft:redstone_block",
                 (2, 0, 0): "minecraft:sticky_piston[facing=east,"
                            "extended=false]",
                 (3, 0, 0): "minecraft:obsidian",
                 (0, 0, 1): "minecraft:redstone_lamp[lit=true]",
                 (3, 0, 1): "minecraft:piston[facing=south,extended=false]",
                 (1, 0, 2): "minecraft:piston[facing=down,extended=false]"}
        view = PlanView.of({cell: BlockState.parse(state)
                            for cell, state in cells.items()})
        text = machine_text(view, 0, (0, 0, 0), (3, 0, 2), mode="fault")
        footer = ("7 cells read, 4 judged, 1 would change, 2 not judged, "
                  "1 held back. " + D7)
        self.assertEqual(text, "   0 0 0 0\n   0 1 2 3\n0 B?*?Q##\n"
                               "1 O!    P\n2   P\ny=0, fault\n" + footer,
                         "the sticky piston is marked #, the obsidian "
                         "holding it unmarked, the pistons at rest bare")
        self.assertEqual(
            machine_text(view, 0, (0, 0, 0), (3, 0, 2), mode="fault",
                         legend=True),
            text + _MARKS + _JAM
            + "\n(0, 0, 0) stone_button: not judged (no rest rule for a "
              "stone button before phase 4)"
              "\n(0, 0, 1) redstone_lamp: would go dark 4 ticks after its "
              "next neighbor update: nothing powers it"
              "\n(1, 0, 0) redstone_block: not judged (no rest rule for a "
              "redstone block before phase 4)"
              "\n(2, 0, 0) sticky_piston: "
            + self.held.format(at=(2, 0, 0), by=(3, 0, 0)),
            "the jam is said in cell order among the rest, its cell and "
            "what holds it")
        self.assertEqual(barred_words(text), [])

    def test_the_marks_are_the_rest_reports_jams(self):
        view = PlanView.of({
            (0, 0, 0): BlockState.parse("minecraft:redstone_block"),
            (1, 0, 0): BlockState.parse("minecraft:piston[facing=east,"
                                        "extended=false]"),
            (2, 0, 0): BlockState.parse("minecraft:obsidian")})
        report = redstone.rest_state(view, [(0, 0, 0), (1, 0, 0),
                                            (2, 0, 0)])
        self.assertEqual([(jam.cell, jam.at) for jam in report.jammed],
                         [((1, 0, 0), (2, 0, 0))])
        self.assertEqual((report.faults, len(report.unjudged)), ((), 1))
        row = machine_text(view, 0, (0, 0, 0), (2, 0, 0),
                           mode="fault").splitlines()[2]
        self.assertEqual(row, "0 *?P##", "the second # is the obsidian's "
                         "kind, a conductor; the first, the piston's mark")

    def test_a_report_with_none_prints_what_it_printed(self):
        """A piston at rest and one that would extend: no ``#`` mark, no
        ``held back`` and no line for ``#``, the footer and the legend
        word for word as they read before pistons were judged."""
        cases = {
            "at rest": ({(1, 0, 0): "minecraft:piston[facing=east,"
                                    "extended=false]",
                         (2, 0, 0): "minecraft:obsidian"},
                        "0   P #",
                        "2 cells read, 1 judged, 0 would change, 0 not "
                        "judged. ", ""),
            "would extend": ({(0, 0, 0): "minecraft:redstone_block",
                              (1, 0, 0): "minecraft:piston[facing=east,"
                                         "extended=false]"},
                             "0 *?P!",
                             "2 cells read, 1 judged, 1 would change, 1 not "
                             "judged. ",
                             "\n(0, 0, 0) redstone_block: not judged (no "
                             "rest rule for a redstone block before phase "
                             "4)\n(1, 0, 0) piston: would extend at its "
                             "next neighbor update: it is powered"),
        }
        for name, (cells, row, footer, said) in cases.items():
            with self.subTest(name):
                view = PlanView.of({cell: BlockState.parse(state)
                                    for cell, state in cells.items()})
                self.assertEqual(
                    machine_text(view, 0, (0, 0, 0), (2, 0, 0), mode="fault",
                                 legend=True),
                    "   0 0 0\n   0 1 2\n" + row + "\ny=0, fault\n" + footer
                    + D7 + _MARKS + said)
        for (mode, where), want in GOLDEN.items():
            with self.subTest(mode=mode, where=where):
                self.assertNotIn("held back", want)

    def test_a_circuits_text_of_a_jammed_circuit(self):
        circuit = jammed()
        line = self.held.format(at=(1, 0, 0), by=(2, 0, 0))
        self.assertEqual(circuit.text(0, mode="fault", legend=True), (
            "   0 0 0\n   0 1 2\n0 L P##\ny=0, fault\n"
            "3 cells read, 2 judged, 0 would change, 0 not judged, 1 held "
            "back. " + D7 + _MARKS + _JAM + "\n(1, 0, 0) piston: " + line))
        placed = circuit.turned(WEST)
        line = self.held.format(at=(12, 64, -2), by=(12, 64, -1))
        self.assertEqual(placed.text(0, mode="fault", legend=True), (
            _WEST_RULERS + "-3 L\n-2 P#\n-1 #\ny=64, fault\n"
            "3 cells read, 2 judged, 0 would change, 0 not judged, 1 held "
            "back. " + D7 + _MARKS + _JAM + "\n(12, 64, -2) piston: "
            + line), "placed, in world cells, the line along z")
        self.assertEqual(circuit.text(0), "   0 0 0\n   0 1 2\n0 LdP>##\n"
                                          "y=0, kind",
                         "the kind view marks nothing: a jam is the fault "
                         "view's")
        self.assertEqual(circuit.text(-1, mode="fault"), (
            "   0 0 0\n   0 1 2\n0 # # #\ny=-1, fault\n"
            "3 cells read, 0 judged, 0 would change, 0 not judged. " + D7),
            "a row with no jam says none")


class SensorTests(unittest.TestCase):
    """The observer and the daylight detector in the fault view, as the
    rest report takes them (``redstone.SENSOR_RESTS``): an observer judged,
    drawn bare at rest and ``!`` stored powered, which nothing clears once
    written into a chunk; a
    detector never judged, ``?``, its power the world's."""

    def test_an_observer_is_judged_and_a_detector_is_the_worlds(self):
        cells = {(0, 0, 0): "minecraft:observer[facing=east,powered=false]",
                 (1, 0, 0): "minecraft:observer[facing=up,powered=true]",
                 (2, 0, 0): "minecraft:daylight_detector[inverted=true,power=0]"}
        view = PlanView.of({cell: BlockState.parse(state)
                            for cell, state in cells.items()})
        text = machine_text(view, 0, (0, 0, 0), (2, 0, 0), mode="fault")
        self.assertEqual(text, "   0 0 0\n   0 1 2\n0 E E!Y?\ny=0, fault\n"
                               "3 cells read, 2 judged, 1 would change, 1 not "
                               "judged. " + D7)
        self.assertEqual(
            machine_text(view, 0, (0, 0, 0), (2, 0, 0), mode="fault",
                         legend=True),
            text + _MARKS
            + "\n(1, 0, 0) observer: is stored powered with no tick to clear "
              "it: no update turns it off, so, written into a chunk, it gives "
              "15 out of its back toward down for good (only the game's own "
              "placing of it over another block clears it, "
              "ObserverBlock.onPlace), and starts no pulse while it is powered"
              "\n(2, 0, 0) daylight_detector: not judged (its power is the "
              "sky's and the clock's, read again every 20 game ticks: what it "
              "reads is the world's, which no rule here follows)")
        self.assertEqual(machine_text(view, 0, (0, 0, 0), (2, 0, 0)),
                         "   0 0 0\n   0 1 2\n0 E<EdY\ny=0, kind",
                         "the kind view draws them as it always did")
        self.assertEqual(barred_words(text), [])


class TrapdoorTests(unittest.TestCase):
    """A trapdoor in the power and fault views, as the rest report takes it
    (``redstone.FAMILIES``' ``TrapDoorBlock``): the power reaching it, and
    judged by its own rule -- ``!`` where its ``powered`` is not what
    reaches it, bare where it is, even open with nothing powering it, as a
    hand leaves a wooden one, and ``?`` waterlogged."""

    def test_a_trapdoor_in_the_power_and_fault_views(self):
        cells = {(0, 0, 0): "minecraft:redstone_block",
                 (1, 0, 0): "minecraft:iron_trapdoor[facing=north,half=bottom,"
                            "open=false,powered=false,waterlogged=false]",
                 (2, 0, 0): "minecraft:oak_trapdoor[facing=north,half=bottom,"
                            "open=true,powered=false,waterlogged=false]",
                 (3, 0, 0): "minecraft:iron_trapdoor[facing=north,half=bottom,"
                            "open=false,powered=false,waterlogged=true]"}
        view = PlanView.of({cell: BlockState.parse(state)
                            for cell, state in cells.items()})
        power = machine_text(view, 0, (0, 0, 0), (3, 0, 0), mode="power")
        self.assertEqual(power, "   0 0 0 0\n   0 1 2 3\n0  f f . .\ny=0, power\n"
                                "4 cells read, 0 not judged. " + D7,
                         "the iron trapdoor reads the block beside it")
        text = machine_text(view, 0, (0, 0, 0), (3, 0, 0), mode="fault")
        self.assertEqual(text, "   0 0 0 0\n   0 1 2 3\n0 *?t!t t?\ny=0, fault\n"
                               "4 cells read, 2 judged, 1 would change, 2 not "
                               "judged. " + D7)
        self.assertEqual(
            machine_text(view, 0, (0, 0, 0), (3, 0, 0), mode="fault",
                         legend=True),
            text + _MARKS
            + "\n(0, 0, 0) redstone_block: not judged (no rest rule for a "
              "redstone block before phase 4)"
              "\n(1, 0, 0) iron_trapdoor: would open at its next neighbor "
              "update: it is powered"
              "\n(3, 0, 0) iron_trapdoor: not judged (no rest rule for a "
              "waterlogged trapdoor before phase 4: its updates schedule the "
              "water's tick, which nothing here follows)")
        self.assertEqual(barred_words(power + text), [])


class RefusalTests(MachineSceneCase):
    """What the view will not draw, and the world it will not judge."""

    def test_the_arguments(self):
        view = PlanView.of({AT: "minecraft:redstone_lamp"})
        with self.assertRaises(ValueError) as caught:
            machine_text(view, 0, AT, AT, mode="pictures")
        self.assertEqual(str(caught.exception),
                         "unknown machine view mode 'pictures': use 'kind', "
                         "'power' or 'fault'")
        for y in ("0", 0.0, True, None):
            with self.subTest(y=y):
                with self.assertRaises(NBTError) as caught:
                    machine_text(view, y, AT, AT)
                self.assertIn(f"y={y!r} is not a whole number",
                              str(caught.exception))
        for corner in ((0, 0), (0, 0, "0"), (0, 0, 0.5), (0, True, 0), None,
                       "0 0 0"):
            with self.subTest(corner=corner):
                with self.assertRaises(NBTError) as caught:
                    machine_text(view, 0, AT, corner)
                self.assertIn("corner2=", str(caught.exception))
                with self.assertRaises(NBTError):
                    machine_text(view, 0, corner, AT)
        with self.assertRaises(NBTError) as caught:
            machine_text(view, 0, AT, AT, legend="yes")
        self.assertIn("legend='yes'", str(caught.exception))
        for given in ({"overlay": {AT: "minecraft:stone"}},
                      {"dimension": "minecraft:overworld"}):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    machine_text(view, 0, AT, AT, **given)
                self.assertIn("with a PlanView that already carries its own",
                              str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            machine_text("not a world", 0, AT, AT)
        self.assertIn("nothing is loaded", str(caught.exception))

    def test_a_circuits_text_refuses_as_the_view_does(self):
        line = SAMPLES["lamp line"]
        for up in ("0", 0.5, True):
            with self.subTest(up=up):
                with self.assertRaises(NBTError) as caught:
                    line.text(up)
                self.assertIn(f"up={up!r} is not a whole number",
                              str(caught.exception))
        with self.assertRaises(ValueError):
            line.text(0, mode="power view")
        with self.assertRaises(NBTError):
            line.text(0, legend=1)

    def test_an_experimental_world_is_drawn_and_never_judged(self):
        experimental = WorldFlags(frozenset({"minecraft:vanilla"}),
                                  ("vanilla", "redstone_experiments"), ())
        view = PlanView.of(SAMPLES["lamp line"].at(0, -1, 0).world_cells(),
                           flags=experimental)
        self.assertEqual(machine_text(view, 0, (0, 0, 0), (4, 0, 0)),
                         GOLDEN[("kind", "unplaced")])
        with mock.patch.object(redstone, "power_level",
                               side_effect=AssertionError("asked")), \
                mock.patch.object(redstone, "rest_state",
                                  side_effect=AssertionError("asked")):
            for mode in ("power", "fault"):
                with self.subTest(mode=mode):
                    with self.assertRaises(Refused) as caught:
                        machine_text(view, 0, (0, 0, 0), (4, 0, 0),
                                     mode=mode)
                    self.assertEqual(
                        str(caught.exception),
                        "the world runs redstone_experiments, whose wire "
                        "evaluator the static model does not read: the power "
                        "and fault views refuse it, and the kind view draws "
                        "it")

    def test_a_scene_whose_level_dat_enables_the_experiment(self):
        directory, save = self.scene()
        line = SAMPLES["lamp line"]
        Builder(save).stamp(line.to_schematic(5023), (4, 63, 4))
        packs = save.level.root["Data"]["DataPacks"]
        packs["Enabled"] = TagList([TagString("vanilla"),
                                    TagString("redstone_experiments")],
                                   element_type=TAG_STRING)
        packs["Disabled"] = TagList([TagString("minecart_improvements"),
                                     TagString("trade_rebalance")],
                                    element_type=TAG_STRING)
        save.save()
        save = MinecraftSave.load(directory)
        self.assertTrue(PlanView.over(save).experimental)
        self.assertEqual(
            machine_text(save, 64, (4, 0, 4), (8, 0, 4)).splitlines()[2],
            "4 Ld----R>O")
        for mode in ("power", "fault"):
            with self.subTest(mode=mode):
                with self.assertRaises(Refused):
                    machine_text(save, 64, (4, 0, 4), (8, 0, 4), mode=mode)
                with self.assertRaises(Refused):
                    machine_text(PlanView.over(save), 64, (4, 0, 4),
                                 (8, 0, 4), mode=mode)


class WorldTests(MachineSceneCase):
    """The view over a save: the world round a machine drawn with it, a
    chunk that is not there, a plan laid over the world before it is
    written, and a machine the game made itself."""

    def test_a_machine_the_game_made_is_drawn_as_it_stands(self):
        """The 26.3 fixture's lit wall torch at (-196, 54, 318), hung on
        the stone east of it over a powered rail it lights: the game
        settled it, so its view shows the torch at rest, the rail's 15, and
        the rails as blocks no rule here judges."""
        folder = tempfile.mkdtemp(prefix="machine-text-modern-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        region = os.path.join(folder, "dimensions", "minecraft", "overworld",
                              "region")
        os.makedirs(region)
        shutil.copyfile(MODERN_REGION, os.path.join(region, "r.-1.0.mca"))
        shutil.copyfile(MODERN_LEVEL_DAT, os.path.join(folder, "level.dat"))
        save = MinecraftSave.load(folder, dimensions=[OVERWORLD])
        corners = ((-197, 0, 317), (-195, 0, 319))
        rulers = "     9 9 9\n     7 6 5\n"
        self.assertEqual(machine_text(save, 54, *corners), (
            rulers + "317 ##  ##\n318 ##T>##\n319 ##  ##\ny=54, kind"))
        self.assertEqual(machine_text(save, 54, *corners, mode="fault"), (
            rulers + "317 #   #\n318 # T #\n319 #   #\ny=54, fault\n"
            "7 cells read, 1 judged, 0 would change, 0 not judged. " + D7))
        self.assertEqual(machine_text(save, 53, *corners), (
            rulers + "317 ##r ##\n318 ##r ##\n319 ##r ##\ny=53, kind"))
        # The row at z=319 borders a chunk nobody generated, so what reaches
        # its cells cannot be said.
        self.assertEqual(machine_text(save, 53, *corners, mode="power"), (
            rulers + "317  . . .\n318  . f .\n319  ? ? ?\ny=53, power\n"
            "9 cells read, 3 not judged. " + D7))
        self.assertIn("(-196, 53, 318) powered_rail: not judged (no rest rule "
                      "for a powered rail before phase 4)",
                      machine_text(save, 53, *corners, mode="fault",
                                   legend=True).splitlines())

    def test_the_world_round_a_machine_is_drawn_with_it(self):
        directory, save = self.scene()
        Builder(save).stamp(SAMPLES["lamp line"].to_schematic(5023),
                            (4, 63, 12))
        save.set_block(3, 64, 12, "minecraft:stone")
        save.set_block(9, 64, 12, "minecraft:glass")
        rulers = "    0 0 0 0 0 0 0 0 1\n    2 3 4 5 6 7 8 9 0\n"
        corners = ((2, 0, 11), (10, 0, 13))
        self.assertEqual(machine_text(save, 64, *corners, legend=True), (
            rulers + "11\n12   ##Ld----R>O ::\n13\ny=64, kind"
            "\n.-|+ dust: . a dot, - along x, | along z, + both ways"
            "\nR repeater, arrow its output"
            "\nL lever, arrow the block it is on"
            "\nO redstone lamp"
            "\n# a block that conducts"
            "\n: a block that does not conduct"
            "\narrows: ^ north, v south, > east, < west, u up, d down"))
        self.assertEqual(machine_text(save, 64, *corners, mode="power"), (
            rulers + "11\n12    . . . . . . .\n13\ny=64, power\n"
            "7 cells read, 0 not judged. " + D7))
        self.assertEqual(machine_text(save, 64, *corners, mode="fault"), (
            rulers + "11\n12   # L - - R O :\n13\ny=64, fault\n"
            "7 cells read, 5 judged, 0 would change, 0 not judged. " + D7))
        self.assertEqual(
            machine_text(save, 64, *corners,
                         dimension="minecraft:overworld"),
            machine_text(save, 64, *corners))

    def test_a_cut_past_the_world_is_drawn_unread_and_judged_as_nothing(self):
        directory, save = self.scene()
        rulers = "   4 4 4 4 4 4 5\n   4 5 6 7 8 9 0\n"
        grid = "4         ??????\n5         ??????\n"
        corners = ((44, 0, 4), (50, 0, 5))
        self.assertEqual(machine_text(save, 64, *corners, legend=True), (
            rulers + grid + "y=64, kind\n?? a cell that could not be read"))
        self.assertEqual(machine_text(save, 64, *corners, mode="power"), (
            rulers + grid + "y=64, power\n0 cells read, 6 not judged. " + D7))
        fault = machine_text(save, 64, *corners, mode="fault", legend=True)
        self.assertEqual(fault.splitlines()[:6], (
            rulers + grid + "y=64, fault\n0 cells read, 0 judged, 0 would "
            "change, 6 not judged. " + D7).splitlines())
        self.assertEqual(fault.splitlines()[6:8], [
            "?? a cell that could not be read",
            "marks: ! would change at its next update, ? not judged"])
        self.assertEqual(fault.splitlines()[8:], [
            f"{(x, 64, z)}: not judged (chunk (3, 0) is not generated)"
            for x in (48, 49, 50) for z in (4, 5)])

    def test_a_plan_is_drawn_over_the_world_before_it_is_written(self):
        directory, save = self.scene()
        placed = SAMPLES["switch and lamp"].at(20, 63, 20)
        self.assertEqual(placed.world_volume(), {(20, 64, 19): "access",
                                                 (20, 65, 19): "access"})
        save.set_block(20, 64, 19, "minecraft:glass")
        box = placed.box()
        rulers = "    2 2 2\n    0 1 2\n"
        self.assertEqual(machine_text(save, 64, *box), (
            rulers + "19 ::\n20\n21\n22\ny=64, kind"))
        laid = rulers + "19 ::\n20 Ld--+\n21     |\n22     O\ny=64, kind"
        self.assertEqual(machine_text(save, 64, *box,
                                     overlay=placed.world_cells()), laid)
        cleared = {**placed.world_cells(),
                   **dict.fromkeys(placed.world_volume(), "minecraft:air")}
        self.assertEqual(machine_text(save, 64, *box, overlay=cleared),
                         laid.replace("19 ::", "19"),
                         "a cell the plan clears is the air it lays there")
        self.assertEqual(
            machine_text(save, 64, *box, overlay=cleared, mode="fault"),
            rulers + "19\n20 L - +\n21     |\n22     O\ny=64, fault\n"
            "5 cells read, 5 judged, 0 would change, 0 not judged. " + D7)
        self.assertEqual(save.get_block(20, 64, 20).name, "minecraft:air",
                         "nothing was written")


if __name__ == "__main__":
    unittest.main()
