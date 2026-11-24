"""The static signal model, held to the game's own rules with no game.

``craft.redstone`` ports the game's signal code for five families. What is
held here: :class:`Unknown`, a value that refuses to be read as a number;
the compass and the families; local power (``SignalGetter``'s defaults,
which ``Level`` overrides none of); and the wire (``RedstoneWireBlock``'s
connection rule and its default evaluator's power rule), the one rule dust
settles by.

The answers the game gave when the cases were run against it (26.3, the
1d spec's Appendix A.3) are asserted here as numbers, case by case, each
beside the twin that must come out the other way. ``tools/probe_redstone.py``
holds the whole rule to the game over generated sweeps, and vendors a
sample of them with the game's answers, ``fixtures/redstone.json``, read
here once (``_committed``): ``CommittedSampleTests`` holds every committed
case to the game's answers token for token, and the sample to the sweeps
it was drawn from; ``HandTests`` says each hand case in words, as the game
answered it; ``PerturbationTests`` holds the rest rule from the other
side, every play property it constrains moved off what the game found at
rest.

Every class is defined once: a later task adds methods to the class that
holds its subject, and ``DefinedOnceTests`` fails if a second class of one
name would silently replace the first.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import functools
import importlib
import importlib.util
import inspect
import io
import itertools
import os
import pickle
import random
import re
import shutil
import sys
import tempfile
import unittest
from types import MappingProxyType
from typing import NamedTuple

from fixtures import MODERN_LEVEL_DAT, MODERN_REGION, machine_facts, redstone_cases
from heaton_voxel.blocks import AIR_BLOCKS, BlockState
from heaton_voxel.nbt import TAG_STRING, NBTError, TagList, TagString
from heaton_voxel.world import OVERWORLD, MinecraftSave
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import VANILLA_FLAGS, PlanView, WorldFlags, loads_as
from heaton_voxel.craft.block_facts import (
    DATA_VERSION,
    FACES,
    GAME_VERSION,
    WIRE_SIDES,
    block_entity_of,
    classes_of,
    family_of,
    footing,
    mechanics,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.redstone import (
    CLOCKWISE,
    FAMILIES,
    HORIZONTAL,
    OPPOSITE,
    SIDES,
    STEP,
    WIRE,
    Driver,
    Finding,
    Reach,
    ReachReport,
    RestFault,
    RestReport,
    Settled,
    Trial,
    Unjudged,
    Unknown,
    Update,
    _any_positive,
    _family,
    _minus_one,
    _not,
    _positive,
    _text,
    _top,
    alternate,
    considered,
    control_input,
    diode_input,
    emission,
    incoming_wire,
    known,
    locked,
    next_update,
    output_sides,
    power_into,
    power_level,
    powered,
    prioritized,
    reach,
    rest_state,
    rest_states,
    settle,
    settle_wires,
    signal,
    strong,
    strong_into,
    survives,
    torch_fed,
    unreached,
    wire_side,
    wire_sides,
    wire_target,
    worked,
)
from heaton_voxel.craft.style import Mix
from tests.test_machine_words import barred_words
from tests.test_world import make_save

O = (0, 0, 0)
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
AIR = "minecraft:air"
LAMP = "minecraft:redstone_lamp[lit=false]"
LAMP_LIT = "minecraft:redstone_lamp[lit=true]"
BLOCK = "minecraft:redstone_block"
LEVER_ON = "minecraft:lever[face=floor,facing=north,powered=true]"
#: The lever each spine of the settle grammar starts with (the 1d spec,
#: 6.3), at rest.
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
TORCH = "minecraft:redstone_torch[lit=true]"
#: A lit wall torch facing east: it hangs on the block west of it.
WALL_TORCH_EAST = "minecraft:redstone_wall_torch[facing=east,lit=true]"

#: The six blocks of the five families.
FAMILY_IDS = ("minecraft:redstone_wire", "minecraft:repeater",
              "minecraft:redstone_torch", "minecraft:redstone_wall_torch",
              "minecraft:redstone_lamp", "minecraft:lever")

#: A world that runs the experimental redstone, as level.dat would say it.
EXPERIMENTAL = WorldFlags(VANILLA_FLAGS.features,
                          ("vanilla", "redstone_experiments"), ())


def dust(power=0, *, north="side", south="side", west="side", east="side"):
    """Dust stored with these sides: a cross unless told otherwise."""
    return (f"minecraft:redstone_wire[east={east},north={north},power={power},"
            f"south={south},west={west}]")


def dot(power=0):
    """Dust stored as a dot, all four sides ``none``."""
    return dust(power, north="none", south="none", west="none", east="none")


def repeater(facing, *, delay=1, locked=False, powered=False):
    """A repeater facing ``facing``: its input side (it gives out of the
    opposite one)."""
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked={_text(locked)},powered={_text(powered)}]")


def floored(cells):
    """``cells`` with stone under every cell at ``y = 0`` that has nothing
    under it: the hand cases' "floor"."""
    out = dict(cells)
    for (x, y, z) in cells:
        if y == 0:
            out.setdefault((x, -1, z), STONE)
    return out


def view_of(cells, **kwargs) -> PlanView:
    return PlanView.of(cells, **kwargs)


_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools")


@functools.lru_cache(maxsize=None)
def _probe():
    """``tools/probe_redstone.py``, for its hand cases and its drawing of
    the sweeps, imported as ``tests/test_probe_redstone.py`` imports it:
    ``tools/`` on the path for the import alone, since the probe imports
    its sibling ``generate_block_defaults`` by bare name."""
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_redstone")
    finally:
        sys.path.remove(_TOOLS)


class _Spy:
    """A view that records every cell it is asked for, in order."""

    def __init__(self, view):
        self.view = view
        self.asked: list = []

    @property
    def experimental(self):
        return self.view.experimental

    def state(self, cell):
        self.asked.append(cell)
        return self.view.state(cell)

    def why(self, cell):
        return self.view.why(cell)


class DefinedOnceTests(unittest.TestCase):
    """A second class of one name replaces the first without a word, and
    its tests stop running; this file is written by several tasks."""

    def test_every_class_here_is_defined_once(self):
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
        twice = sorted({name for name in names if names.count(name) > 1})
        self.assertEqual(twice, [], "add methods to the class that is there")


class ConstantTests(unittest.TestCase):
    """The compass: the game's ``Direction`` and its order."""

    def test_the_sides_are_the_games_direction_order(self):
        self.assertIs(SIDES, FACES)
        self.assertEqual(SIDES, ("down", "up", "north", "south", "west", "east"))

    def test_each_step_is_one_block_and_its_opposite_steps_back(self):
        self.assertEqual(STEP["north"], (0, 0, -1))
        self.assertEqual(STEP["east"], (1, 0, 0))
        self.assertEqual(STEP["up"], (0, 1, 0))
        for side in SIDES:
            with self.subTest(side=side):
                step, back = STEP[side], STEP[OPPOSITE[side]]
                self.assertEqual(sorted(map(abs, step)), [0, 0, 1])
                self.assertEqual(tuple(a + b for a, b in zip(step, back)), (0, 0, 0))
                self.assertNotEqual(OPPOSITE[side], side)
                self.assertEqual(OPPOSITE[OPPOSITE[side]], side)
        self.assertEqual(set(STEP), set(SIDES))

    def test_the_horizontal_sides_are_the_wires_without_its_climb(self):
        self.assertEqual(HORIZONTAL, ("north", "south", "west", "east"))
        self.assertEqual(HORIZONTAL, tuple(side for side in WIRE_SIDES if side))

    def test_clockwise_turns_north_to_east_seen_from_above(self):
        self.assertEqual(CLOCKWISE["north"], "east")
        self.assertEqual(CLOCKWISE["east"], "south")
        for side in HORIZONTAL:
            with self.subTest(side=side):
                dx, _, dz = STEP[side]
                # A quarter turn clockwise seen from above, x east, z south.
                self.assertEqual(STEP[CLOCKWISE[side]], (-dz, 0, dx))
                turned = side
                for _ in range(4):
                    turned = CLOCKWISE[turned]
                self.assertEqual(turned, side)

    def test_the_tables_cannot_be_changed(self):
        for table in (STEP, OPPOSITE, CLOCKWISE, FAMILIES):
            self.assertIsInstance(table, MappingProxyType)
            with self.assertRaises(TypeError):
                table["north"] = "south"

    def test_dust_is_the_block_the_game_names(self):
        self.assertEqual(WIRE, "minecraft:redstone_wire")
        self.assertIn(WIRE, BLOCK_IDS)
        self.assertEqual(classes_of(WIRE)[0], "RedstoneWireBlock")

    def test_every_public_name_is_there_once(self):
        self.assertEqual(len(redstone.__all__), len(set(redstone.__all__)))
        for name in redstone.__all__:
            self.assertTrue(hasattr(redstone, name), name)


class FamilyTests(unittest.TestCase):
    """The five families, by their block's own class."""

    def test_each_family_class_makes_exactly_one_block(self):
        found = {}
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in FAMILIES:
                found.setdefault(chain[0], []).append(name)
        self.assertEqual(found, {
            "RedstoneWireBlock": ["minecraft:redstone_wire"],
            "RepeaterBlock": ["minecraft:repeater"],
            "RedstoneTorchBlock": ["minecraft:redstone_torch"],
            "RedstoneWallTorchBlock": ["minecraft:redstone_wall_torch"],
            "RedstoneLampBlock": ["minecraft:redstone_lamp"],
            "LeverBlock": ["minecraft:lever"],
        })

    def test_no_other_block_is_made_by_a_family_class(self):
        """A block whose classes hold a family's, its own class being none
        of them, would be judged by a family's rule it may not keep: a game
        update that adds one fails here by name. (The wall torch's own
        class is a family's, and its chain holds the standing torch's.)"""
        strays = sorted(
            name for name in BLOCK_IDS
            if classes_of(name) and classes_of(name)[0] not in FAMILIES
            and set(classes_of(name)) & set(FAMILIES))
        self.assertEqual(strays, [])

    def test_none_of_the_six_ticks_at_random_or_holds_a_block_entity(self):
        """So nothing but an update changes them (D6's exception list has
        nothing to except among them)."""
        for name in FAMILY_IDS:
            for props in _states_of(name):
                with self.subTest(block=name, props=props):
                    record = mechanics(name, props)
                    self.assertFalse(record.random_ticks)
                    self.assertFalse(record.block_entity)
            self.assertIsNone(block_entity_of(name))

    def test_every_footing_of_the_six_is_one_the_model_reads(self):
        """``survives`` reads four kinds, and a game update that gives one
        of the six another kind fails here by name."""
        for name in FAMILY_IDS:
            for props in _states_of(name):
                rule = footing(name, props)
                with self.subTest(block=name, props=props, rule=rule):
                    self.assertIsInstance(rule, tuple)
                    self.assertLessEqual(len(rule), 1)
                    for side, kind in rule:
                        self.assertIn(kind, ("dust", "rigid", "center", "full"))
                        if kind in ("dust", "rigid"):
                            self.assertEqual(side, "down")

    def test_survival_agrees_with_surveys_footing_verdict(self):
        """``survives`` and ``survey.unsupported``'s footing check judge the
        same thing two ways (the generated footing, and survey's adopted and
        hand rules): every footing the six take, against every neighbor of
        a pool that holds them some ways and not others."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        checked = 0
        for name, props in _FOOTED:
            state = BlockState(name, props)
            (side, _kind), = footing(name, props)
            for neighbor in _NEIGHBORS:
                cells = {O: state, STEP[side]: neighbor}
                view = view_of(cells)
                found = survey._check(lambda x, y, z: view.state((x, y, z)), O,
                                      view.state(O))
                footless = any(each.kind == "no footing" for each in found)
                with self.subTest(block=str(state), neighbor=neighbor):
                    self.assertIs(survives(view, O), not footless)
                checked += 1
        self.assertGreater(checked, 400)
        # A lamp stands anywhere, as survey has it.
        self.assertIs(survives(view_of({O: LAMP}), O), True)

    def test_survival_agrees_with_survey_over_the_hand_and_update_cases(self):
        """The same two verdicts over every cell of the five families in
        the hand cases (the 1d spec, 6.4), and over the center of each of
        the update sweep's first 512 cases as the probe draws them -- its
        neighbors drawn from the side, signal and footing pools. The
        committed cases, where the game's own answer joins them, are the
        next test's."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        probe = _probe()
        pools = probe.make_pools()
        asked = [(made, sorted(made.cells)) for made in probe.hand_cases()]
        asked += [(made, [made.center]) for made in
                  (probe.update_case(index, pools) for index in range(512))]
        checked = 0
        for made, cells in asked:
            view = view_of(made.cells)
            for cell in cells:
                state = view.state(cell)
                if _family(state) is None:
                    continue
                found = survey._check(lambda x, y, z: view.state((x, y, z)), cell, state)
                footless = any(each.kind == "no footing" for each in found)
                with self.subTest(case=f"{made.sweep} {made.index}", cell=cell):
                    self.assertIs(survives(view, cell), not footless, str(state))
                checked += 1
        self.assertGreater(checked, 550)

    def test_survival_agrees_with_survey_and_the_game_over_the_committed_cases(self):
        """Over the committed sample: every cell of the five families in
        each hand case, and the center of each update case, which the game
        was asked about -- there the game's answer to ``survives``, the
        model's and survey's footing verdict (no ``"no footing"`` fault)
        are one answer, and elsewhere the model's and survey's."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        checked = asked = 0
        for case in _sweep("hand") + _sweep("update"):
            view = view_of(case.cells)
            game = {}
            for token, said in zip(case.asks, case.game):
                ask = redstone_cases.parse_ask(token)
                if ask.kind == "survives":
                    game[ask.cell or case.center] = said
            if case.sweep == "update":
                cells = [case.center]
            else:
                cells = [cell for cell, state in _ordered_items(case.cells)
                         if _family(state) is not None]
            for cell in cells:
                state = view.state(cell)
                found = survey._check(lambda x, y, z: view.state((x, y, z)), cell, state)
                held = not any(each.kind == "no footing" for each in found)
                with self.subTest(case=f"{case.sweep} {case.index}", cell=cell):
                    self.assertIs(survives(view, cell), held, _shown(case))
                    if cell in game:
                        self.assertEqual(game[cell], "1" if held else "0", _shown(case))
                checked += 1
                asked += cell in game
        self.assertGreaterEqual(asked, len(_sweep("update")))
        self.assertGreater(checked, asked)


class UnknownTests(unittest.TestCase):
    """A value the model cannot give, and the rules it combines by."""

    def test_it_refuses_to_be_read_as_a_number(self):
        value = Unknown("chunk (3, -1) is not generated")
        reads = {
            "bool": lambda: bool(value),
            "int": lambda: int(value),
            "float": lambda: float(value),
            "index": lambda: [0, 1][value],
            "<": lambda: value < 3, "<=": lambda: value <= 3,
            ">": lambda: value > 3, ">=": lambda: value >= 3,
            "3 <": lambda: 3 < value,
            "+": lambda: value + 1, "radd": lambda: 1 + value,
            "-": lambda: value - 1, "rsub": lambda: 15 - value,
            "max": lambda: max(value, 3),
            "if": lambda: 1 if value else 0,
        }
        for name, read in reads.items():
            with self.subTest(read=name):
                with self.assertRaises(TypeError) as caught:
                    read()
                self.assertIn("chunk (3, -1) is not generated", str(caught.exception))
                self.assertIn("known()", str(caught.exception))

    def test_it_never_equals_a_number_and_equals_its_twin(self):
        value = Unknown("why", cells=[(1, 2, 3)], low=2, high=9)
        for number in (0, 2, 9, 15, False, True):
            self.assertFalse(value == number)
            self.assertTrue(value != number)
            self.assertFalse(number == value)
        twin = Unknown(("why",), cells=((1, 2, 3),), low=2, high=9)
        self.assertEqual(value, twin)
        self.assertEqual(hash(value), hash(twin))
        for other in (Unknown("why", cells=[(1, 2, 3)], low=1, high=9),
                      Unknown("why", cells=[(1, 2, 3)], low=2, high=8),
                      Unknown("why", low=2, high=9),
                      Unknown("other", cells=[(1, 2, 3)], low=2, high=9)):
            self.assertNotEqual(value, other)
        self.assertEqual(len({value, twin}), 1)

    def test_its_reasons_and_cells_are_sorted_and_kept_once(self):
        value = Unknown(("b", "a", "b"), cells=[(2, 0, 0), [1, 0, 0], (2, 0, 0)])
        self.assertEqual(value.reasons, ("a", "b"))
        self.assertEqual(value.cells, ((1, 0, 0), (2, 0, 0)))
        self.assertEqual(value.reason, "a; b")
        self.assertEqual((value.low, value.high), (0, 15))

    def test_its_bounds_are_a_range_and_never_a_point(self):
        for low, high in ((3, 3), (4, 3), (-1, 5), (0, 16), (True, 5), (0, 2.0)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    Unknown("why", low=low, high=high)
        self.assertEqual(Unknown("why", low=0, high=1).high, 1)

    def test_it_says_why_and_where_in_its_own_terms(self):
        with self.assertRaises(ValueError):
            Unknown("")
        with self.assertRaises(ValueError):
            Unknown(())
        with self.assertRaises(TypeError):
            Unknown(("why", 3))
        with self.assertRaises(NBTError):
            Unknown("why", cells=[(1, 2)])

    def test_it_cannot_be_changed(self):
        value = Unknown("why")
        with self.assertRaises(AttributeError):
            value.low = 3
        with self.assertRaises(AttributeError):
            del value.high
        self.assertIs(copy.copy(value), value)
        self.assertIs(copy.deepcopy(value), value)
        again = pickle.loads(pickle.dumps(value))
        self.assertEqual(again, value)
        self.assertIsInstance(again, Unknown)

    def test_its_repr_names_its_bounds_and_its_first_reason(self):
        self.assertEqual(repr(Unknown("chunk (3, -1) is not generated")),
                         "Unknown(0..15: chunk (3, -1) is not generated)")
        self.assertEqual(repr(Unknown(("c", "a", "b"), low=2, high=4)),
                         "Unknown(2..4: a (+2 more))")

    def test_known_is_anything_but_an_unknown(self):
        for value in (0, 15, True, False, BlockState(WIRE), "side"):
            self.assertTrue(known(value), value)
        self.assertFalse(known(Unknown("why")))

    def test_the_largest_keeps_what_it_cannot_say(self):
        self.assertEqual(_top(), 0)
        self.assertEqual(_top(3, 9, 4), 9)
        unsure = Unknown("u", low=3, high=9)
        self.assertEqual(_top(unsure, 15), 15, "a known 15 dominates")
        self.assertEqual(_top(unsure, 5), Unknown("u", low=5, high=9))
        self.assertEqual(_top(unsure, 12), 12, "past its high it decides nothing")
        self.assertEqual(_top(unsure), unsure)
        other = Unknown("v", cells=[(1, 0, 0)], low=0, high=12)
        merged = _top(unsure, other, 4)
        self.assertEqual((merged.low, merged.high, merged.reasons, merged.cells),
                         (4, 12, ("u", "v"), ((1, 0, 0),)))
        # An unknown that cannot reach the low bound adds no reason.
        self.assertEqual(_top(Unknown("low", high=2), Unknown("high", low=5, high=9)),
                         Unknown("high", low=5, high=9))

    def test_one_less_floors_at_nothing(self):
        self.assertEqual(_minus_one(0), 0)
        self.assertEqual(_minus_one(15), 14)
        self.assertEqual(_minus_one(Unknown("u", low=3, high=9)),
                         Unknown("u", low=2, high=8))
        self.assertEqual(_minus_one(Unknown("u", low=0, high=1)), 0)

    def test_above_nothing_is_known_where_the_bounds_say(self):
        self.assertIs(_positive(Unknown("u", low=2)), True)
        self.assertIs(_positive(3), True)
        self.assertIs(_positive(0), False)
        self.assertEqual(_positive(Unknown("u", low=0, high=7)),
                         Unknown("u", low=0, high=1))

    def test_any_above_nothing_stops_at_the_first_known_yes(self):
        asked = []

        def values():
            for value in (Unknown("u"), 0, 4, Unknown("never asked")):
                asked.append(value)
                yield value

        self.assertIs(_any_positive(values()), True)
        self.assertEqual(len(asked), 3)
        self.assertIs(_any_positive([0, 0]), False)
        self.assertEqual(_any_positive([0, Unknown("u", low=0, high=3)]),
                         Unknown("u", low=0, high=1))
        self.assertIs(_any_positive([Unknown("u", low=1, high=3)]), True)

    def test_not_of_an_unknown_stays_unknown(self):
        self.assertIs(_not(True), False)
        self.assertIs(_not(False), True)
        unsure = Unknown("u", low=0, high=1)
        self.assertEqual(_not(unsure), unsure)

    def test_a_lamp_beside_a_comparator_is_not_judged_unless_a_lever_decides(self):
        """A comparator's signal reads its block entity, so a lamp it points
        at has no rest here; a powered lever beside the lamp lights it
        whatever the comparator gives, and the lamp is judged."""
        comparator = "minecraft:comparator[facing=south,mode=compare,powered=true]"
        cells = floored({O: LAMP, (0, 0, 1): comparator})
        found = next_update(view_of(cells), O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("a comparator", found.reason)
        report = rest_state(view_of(cells))
        self.assertEqual([each.cell for each in report.unjudged], [O, (0, 0, 1)])
        self.assertIn("a comparator reads its block entity", report.unjudged[0].reason)
        cells = floored({**cells, (1, 0, 0): LEVER_ON})
        found = next_update(view_of(cells), O)
        self.assertIsInstance(found, Update)
        self.assertEqual(found.neighbor, ("set", BlockState.parse(LAMP_LIT)))
        report = rest_state(view_of(cells))
        self.assertEqual([each.cell for each in report.faults], [O])
        self.assertEqual([each.cell for each in report.unjudged], [(0, 0, 1)])

    def test_dust_beside_a_chunk_not_generated_is_not_judged_saying_why(self):
        folder = tempfile.mkdtemp(prefix="redstone-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        save.set_block(15, 63, 5, STONE)
        view = PlanView.over(save, overlay={(15, 64, 5): dust(0)})
        why = view.why((16, 64, 5))
        self.assertEqual(why, "chunk (1, 0) is not generated")
        for found in (next_update(view, (15, 64, 5)),
                      rest_state(view).unjudged[0]):
            self.assertIsInstance(found, Unjudged)
            self.assertEqual(found.cell, (15, 64, 5))
            self.assertEqual(found.block, BlockState.parse(dust(0)))
            self.assertIn(why, found.reason)
        report = rest_state(view)
        self.assertEqual((report.read, report.judged, report.faults),
                         (1, 0, ()))
        # A load nobody can read is unjudged, never unreached.
        cells = {(12, 64, 5): LEVER_OFF, (12, 63, 5): STONE, (13, 64, 5): dust(0),
                 (13, 63, 5): STONE, (14, 64, 5): dust(0), (14, 63, 5): STONE}
        load = (16, 64, 5)
        view = PlanView.over(save, overlay=cells)
        report = reach(view, list(cells) + [load],
                       [Trial("edge", (Driver((12, 64, 5), _worked_lever()),), (load,))])
        self.assertEqual([(each.kind, each.cell) for each in report.findings],
                         [("unjudged", load)])
        self.assertIn(why, report.findings[0].reason)
        self.assertIsInstance(report.reaches[0].reached, Unknown)
        self.assertEqual([(each.kind, each.cell) for each in unreached(
            view, [("edge", [(12, 64, 5)], [load])], cells=list(cells) + [load])],
            [("unjudged", load)])
        # Dust two cells in reads nothing of that chunk, and is judged.
        view = PlanView.over(save, overlay={(13, 64, 5): dust(0),
                                            (13, 63, 5): STONE})
        self.assertIsInstance(next_update(view, (13, 64, 5)), Update)


class LocalPowerTests(unittest.TestCase):
    """``SignalGetter``'s defaults over a plan: what each block gives each
    way, what a conductor hands on, and what reaches a cell."""

    def test_a_signal_names_the_side_the_receiver_is_on(self):
        """The game asks with ``OPPOSITE[toward]``: a lit torch gives the
        block it stands on nothing, every other side 15, and strong power
        only up."""
        view = view_of({O: "minecraft:redstone_torch[lit=true]"})
        self.assertEqual([emission(view, O, side) for side in SIDES],
                         [0, 15, 15, 15, 15, 15])
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 15, 0, 0, 0, 0])
        view = view_of({O: "minecraft:redstone_torch[lit=false]"})
        self.assertEqual({emission(view, O, side) for side in SIDES}, {0})

    def test_attached_blocks_give_by_what_they_hang_on(self):
        # A wall torch facing west hangs on the block east of it.
        view = view_of({O: "minecraft:redstone_wall_torch[facing=west,lit=true]"})
        self.assertEqual(emission(view, O, "east"), 0)
        self.assertEqual(emission(view, O, "west"), 15)
        self.assertEqual(strong(view, O, "up"), 15)
        # A powered wall lever facing east strongly powers the block west of
        # it, which it hangs on, and nothing else; weakly every side.
        view = view_of({O: "minecraft:lever[face=wall,facing=east,powered=true]"})
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 15, 0])
        self.assertEqual({emission(view, O, side) for side in SIDES}, {15})
        # A powered repeater facing west takes its input from the west and
        # gives out of its east side only.
        view = view_of({O: "minecraft:repeater[facing=west,powered=true]"})
        self.assertEqual([emission(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 0, 15])
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 0, 15])

    def test_a_conductor_passes_on_strong_power_and_never_weak(self):
        """``a_lever_strongly_powers_what_it_hangs_on`` and its twin."""
        cells = floored({O: STONE, (1, 0, 0): "minecraft:lever[face=wall,"
                         "facing=east,powered=true]", (-1, 0, 0): LAMP})
        view = view_of(cells)
        self.assertEqual(strong_into(view, O), 15)
        self.assertEqual(signal(view, O, "west"), 15)
        self.assertIs(powered(view, (-1, 0, 0)), True)
        # Hung north, on the stone south of it, the lever gives the stone
        # at O weak power only, which a conductor does not hand on.
        cells = floored({O: STONE, (1, 0, 0): "minecraft:lever[face=wall,"
                         "facing=north,powered=true]", (1, 0, 1): STONE,
                         (-1, 0, 0): LAMP})
        view = view_of(cells)
        self.assertEqual(signal(view, O, "west"), 0)
        self.assertIs(powered(view, (-1, 0, 0)), False)

    def test_a_torch_on_a_strongly_powered_block_is_fed(self):
        """``a_torch_on_a_strongly_powered_block_goes_dark``: what the
        torch's block gives it, up."""
        cells = floored({O: STONE, (0, 1, 0): "minecraft:redstone_torch[lit=true]",
                         (1, 0, 0): "minecraft:lever[face=wall,facing=east,"
                                    "powered=true]"})
        self.assertEqual(signal(view_of(cells), O, "up"), 15)
        cells[O] = GLASS
        self.assertEqual(signal(view_of(cells), O, "up"), 0)

    def test_a_dot_gives_nothing_sideways(self):
        """``dot_gives_nothing_sideways``, run in the game: the stored dot
        bit decides, and a cross gives its power to the side."""
        view = view_of({(0, -1, 0): STONE, O: dot(15), (1, 0, 0): GLASS})
        self.assertEqual(emission(view, O, "east"), 0)     # own:west
        self.assertEqual(emission(view, O, "down"), 15)    # own:up
        self.assertEqual(emission(view, O, "up"), 0)       # own:down
        self.assertEqual(strong(view, O, "east"), 0)
        view = view_of({(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS})
        self.assertEqual(emission(view, O, "east"), 15)    # cross_gives_sideways
        self.assertEqual(strong(view, O, "east"), 15)

    def test_dust_powers_the_block_under_it(self):
        """``dust_powers_the_block_under_it``, run: and not through glass."""
        cells = floored({O: STONE, (0, 1, 0): dust(15), (1, 0, 0): LAMP})
        self.assertIs(powered(view_of(cells), (1, 0, 0)), True)
        cells[O] = GLASS
        self.assertIs(powered(view_of(cells), (1, 0, 0)), False)

    def test_dust_powers_the_block_it_points_into(self):
        """``dust_powers_the_block_it_points_into``: a line ending at a
        block points into it; with two more joins it points elsewhere."""
        line = dust(14, north="none", south="none")
        cells = floored({(-3, 0, 0): LEVER_ON, (-2, 0, 0): dust(15, north="none",
                         south="none"), (-1, 0, 0): line, O: STONE,
                         (1, 0, 0): LAMP})
        self.assertEqual(strong(view_of(cells), (-1, 0, 0), "east"), 14)
        self.assertIs(powered(view_of(cells), (1, 0, 0)), True)
        cells = floored({**cells, (-1, 0, 1): dust(14), (-1, 0, -1): dust(14)})
        self.assertEqual(strong(view_of(cells), (-1, 0, 0), "east"), 0)
        self.assertIs(powered(view_of(cells), (1, 0, 0)), False)

    def test_dust_gives_nothing_up_and_nothing_at_no_power(self):
        view = view_of({(0, -1, 0): STONE, O: dust(9)})
        self.assertEqual(emission(view, O, "up"), 0)
        self.assertEqual(emission(view, O, "down"), 9)
        view = view_of({(0, -1, 0): STONE, O: dust(0)})
        self.assertEqual({emission(view, O, side) for side in SIDES}, {0})

    def test_the_wire_asks_with_every_dust_silenced(self):
        """``a_conductor_hides_dust_from_dust``, run: through a block, dust
        powers what it does not power with the guard down, and a repeater
        powers both ways."""
        cells = floored({(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        view = view_of(cells)
        self.assertEqual(power_into(view, (1, 0, 0)), 15)               # best
        self.assertEqual(power_into(view, (1, 0, 0), for_wire=True), 0)  # block
        self.assertEqual(strong(view, (-1, 0, 0), "east"), 15)
        self.assertEqual(strong(view, (-1, 0, 0), "east", for_wire=True), 0)
        self.assertEqual(emission(view, (-1, 0, 0), "down", for_wire=True), 0)
        cells[O] = "minecraft:repeater[facing=west,powered=true]"
        view = view_of(cells)
        self.assertEqual(power_into(view, (1, 0, 0), for_wire=True), 15)
        self.assertEqual(emission(view, O, "east", for_wire=True), 15)

    def test_the_readers_stop_where_the_game_stops(self):
        """``getDirectSignalTo`` and ``getBestNeighborSignal`` return at a
        known 15, ``hasNeighborSignal`` at the first signal: a cell after
        it is never asked, so it is never unknown."""
        # A floor lever on top of O strongly powers O: above is read second.
        cells = {O: STONE, (0, 1, 0): LEVER_ON}
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertEqual(strong_into(spy, O), 15)
        self.assertEqual(spy.asked, [(0, -1, 0), (0, 1, 0)])
        # Below is unread, and does not decide it.
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertEqual(power_into(spy, O), 15)
        self.assertNotIn((0, 0, -1), spy.asked)
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertIs(powered(spy, O), True)
        self.assertNotIn((0, 0, -1), spy.asked)
        # With the lever off, every unread neighbor stays in the answer.
        cells[(0, 1, 0)] = "minecraft:lever[face=floor,facing=north,powered=false]"
        view = view_of(cells, elsewhere=None)
        answer = power_into(view, O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high), (0, 15))
        self.assertEqual(answer.cells, tuple(sorted(
            (x, y, z) for x, y, z in (STEP[side] for side in SIDES)
            if (x, y, z) != (0, 1, 0))))
        self.assertIn("not in the plan", answer.reason)
        verdict = powered(view, O)
        self.assertEqual((verdict.low, verdict.high), (0, 1))

    def test_a_diodes_side_input(self):
        """``a_powered_diode_beside_locks_a_repeater``, run: a repeater's
        side input takes a diode's strong signal alone; a comparator's
        takes dust's power, a block of redstone's 15 and a source's strong
        signal too."""
        cells = floored({O: "minecraft:repeater[facing=north]",
                         (1, 0, 0): "minecraft:repeater[facing=east,powered=true]"})
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 15)
        self.assertEqual(control_input(view, (1, 0, 0), "east", diodes_only=True), 0)
        cells[(1, 0, 0)] = dust(15)
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 0)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        cells[(1, 0, 0)] = dust(6)
        self.assertEqual(control_input(view_of(cells), (1, 0, 0), "west",
                                       diodes_only=False), 6)
        cells[(1, 0, 0)] = BLOCK
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 0)
        # A powered wall lever's strong signal goes only to its own block.
        cells[(1, 0, 0)] = "minecraft:lever[face=wall,facing=east,powered=true]"
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        cells[(1, 0, 0)] = "minecraft:lever[face=wall,facing=north,powered=true]"
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 0)
        cells[(1, 0, 0)] = STONE
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 0)

    def test_a_signal_that_reads_the_world_is_unknown_naming_the_block(self):
        """In 26.3: a powered comparator, a trapped chest, a jukebox and the
        test block read their block entity for a signal. Each is named with
        the phase the plan brings a rule for it in: the comparator's with
        its rest rule in phase 2, the other three's in phase 4."""
        cases = (
            ("minecraft:comparator[facing=north,mode=compare,powered=true]",
             "south", "a comparator", 2),
            ("minecraft:trapped_chest[facing=north,type=single]", "north",
             "a trapped chest", 4),
            ("minecraft:jukebox[has_record=true]", "up", "a jukebox", 4),
            ("minecraft:test_block", "east", "a test block", 4),
        )
        for state, toward, noun, phase in cases:
            with self.subTest(block=state):
                answer = emission(view_of({O: state}), O, toward)
                self.assertIsInstance(answer, Unknown)
                self.assertEqual(answer.cells, (O,))
                self.assertEqual(answer.reason, f"{noun} reads its block entity "
                                 f"for its signal; no rule for it before phase {phase}")
        # Where the record is a number, it is given: an unpowered
        # comparator gives nothing.
        view = view_of({O: "minecraft:comparator[facing=north,mode=compare,"
                           "powered=false]"})
        self.assertEqual(emission(view, O, "south"), 0)
        # A lamp a comparator points at is undecided, and a lever beside it
        # decides it. (A diode's facing is its input side: facing south it
        # gives out of its north side.)
        cells = floored({O: LAMP, (0, 0, 1): "minecraft:comparator[facing=south,"
                         "mode=compare,powered=true]"})
        verdict = powered(view_of(cells), O)
        self.assertIsInstance(verdict, Unknown)
        self.assertIn("a comparator", verdict.reason)
        cells[(1, 0, 0)] = LEVER_ON
        self.assertIs(powered(view_of(cells), O), True)
        # Facing north, it gives the lamp nothing.
        cells = floored({O: LAMP, (0, 0, 1): "minecraft:comparator[facing=north,"
                         "mode=compare,powered=true]"})
        self.assertIs(powered(view_of(cells), O), False)

    def test_a_cell_not_read_is_unknown_saying_why(self):
        view = view_of({O: STONE}, elsewhere=None)
        for answer in (emission(view, (5, 0, 0), "east"),
                       signal(view, (5, 0, 0), "east"),
                       control_input(view, (5, 0, 0), "east", diodes_only=True)):
            self.assertIsInstance(answer, Unknown)
            self.assertEqual(answer.cells, ((5, 0, 0),))
            self.assertEqual(answer.reason, view.why((5, 0, 0)))

    def test_a_chunk_not_generated_is_named(self):
        """Dust at the edge of the world as generated: what it gives the
        chunk beyond, and what the cells beside it get, wait on a chunk
        nobody generated, and say so."""
        folder = tempfile.mkdtemp(prefix="redstone-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        save.set_block(15, 63, 5, STONE)
        save.set_block(14, 63, 5, STONE)
        view = PlanView.over(save, overlay={(15, 64, 5): dust(9),
                                            (14, 64, 5): LAMP})
        edge, lamp = (15, 64, 5), (14, 64, 5)
        why = "chunk (1, 0) is not generated"
        side = wire_side(view, edge, "east")
        self.assertEqual((side.reason, side.cells), (why, ((16, 64, 5),)))
        self.assertEqual(emission(view, edge, "west"),
                         Unknown(why, cells=[(16, 64, 5)], low=0, high=9))
        self.assertEqual(emission(view, edge, "down"), 9)
        self.assertEqual(powered(view, lamp),
                         Unknown(why, cells=[(16, 64, 5)], low=0, high=1))
        # The stone under the dust hands its strong power back: at least 9.
        # Beside it, and beside the stone, the chunk beyond was not read.
        self.assertEqual(power_into(view, edge),
                         Unknown(why, cells=[(16, 63, 5), (16, 64, 5)], low=9,
                                 high=15))
        # Lit from the other side, the lamp is decided.
        view = PlanView.over(save, overlay={(15, 64, 5): dust(9), lamp: LAMP,
                                            (13, 64, 5): LEVER_ON})
        self.assertIs(powered(view, lamp), True)


class GameWrittenTests(unittest.TestCase):
    """A machine the game generated, in the 26.3 fixture: a lit redstone
    wall torch at (-196, 54, 318), hung west on stone, over a powered rail.
    The game keeps a lit torch only where the block it hangs on gives it
    nothing, and it powered the rail; local power must agree with both."""

    TORCH = (-196, 54, 318)

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="redstone-modern-")
        region = os.path.join(cls.folder, "dimensions", "minecraft", "overworld",
                              "region")
        os.makedirs(region)
        shutil.copyfile(MODERN_REGION, os.path.join(region, "r.-1.0.mca"))
        shutil.copyfile(MODERN_LEVEL_DAT, os.path.join(cls.folder, "level.dat"))
        cls.view = PlanView.over(MinecraftSave.load(cls.folder,
                                                    dimensions=[OVERWORLD]))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_the_torch_and_the_rail_it_powers(self):
        x, y, z = self.TORCH
        self.assertEqual(str(self.view.state(self.TORCH)),
                         "minecraft:redstone_wall_torch[facing=west,lit=true]")
        self.assertEqual(str(self.view.state((x, y - 1, z))),
                         "minecraft:powered_rail[powered=true,shape=north_south,"
                         "waterlogged=false]")
        self.assertEqual(signal(self.view, (x + 1, y, z), "west"), 0)
        self.assertIs(powered(self.view, (x, y - 1, z)), True)
        self.assertEqual(emission(self.view, self.TORCH, "down"), 15)
        self.assertEqual(emission(self.view, self.TORCH, "east"), 0)

    def test_the_game_left_the_torch_at_rest(self):
        """The game settled this machine itself: the torch is at rest, and
        the rails, which no rule here judges, are named."""
        x, y, z = self.TORCH
        found = next_update(self.view, self.TORCH)
        self.assertIsInstance(found, Update)
        self.assertTrue(found.at_rest)
        box = [(x + dx, y + dy, z + dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
               for dz in (-1, 0, 1)]
        report = rest_state(self.view, box)
        self.assertEqual((report.read, report.judged, report.faults), (27, 1, ()))
        self.assertEqual([(each.cell, each.reason) for each in report.unjudged], [
            ((x, y - 1, z - 1), "no rest rule for a rail before phase 4"),
            ((x, y - 1, z), "no rest rule for a powered rail before phase 4"),
            ((x, y - 1, z + 1), "no rest rule for a rail before phase 4")])
        self.assertEqual(settle(self.view, box).changed, ())


class WireTests(unittest.TestCase):
    """``RedstoneWireBlock``'s connection rule and its evaluator's power
    rule, held to the game's answers case by case."""

    def test_dust_climbs_onto_glass_and_takes_nothing_back_down(self):
        """``dust_climbs_onto_glass`` and its twins, all run in the game."""
        cells = {(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS,
                 (1, 1, 0): dust(0)}
        self.assertEqual(incoming_wire(view_of(cells), (1, 1, 0)), 14)
        cells.update({O: dust(0), (1, 1, 0): dust(15)})
        self.assertEqual(incoming_wire(view_of(cells), O), 0)
        cells[(1, 0, 0)] = STONE
        self.assertEqual(incoming_wire(view_of(cells), O), 14)

    def test_a_conductor_over_the_dust_cuts_the_climb(self):
        """``a_conductor_over_the_dust_cuts_the_climb``, run."""
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): STONE,
                 (1, 1, 0): dust(15), (0, 1, 0): STONE}
        self.assertEqual(incoming_wire(view_of(cells), O), 0)

    def test_the_climb_over_an_unread_cell_is_unknown_up_to_what_it_would_give(self):
        """The game reads the dust on the conductor beside a dust only when
        the cell over that dust is no conductor. With that cell not read,
        the climb gives 0 or the far dust's power less one, so the answer is
        unknown between them, naming the cell; read as air it is the power
        less one, read as stone 0."""
        cells = {O: dust(0), (0, -1, 0): STONE, (1, 0, 0): STONE, (1, 1, 0): dust(9)}
        for side in ("north", "south", "west"):
            dx, _dy, dz = STEP[side]
            cells.update({(dx, 0, dz): AIR, (dx, -1, dz): STONE})
        found = incoming_wire(view_of(cells, elsewhere=None), O)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high, found.cells), (0, 8, ((0, 1, 0),)))
        self.assertEqual(incoming_wire(view_of({**cells, (0, 1, 0): AIR},
                                               elsewhere=None), O), 8)
        self.assertEqual(incoming_wire(view_of({**cells, (0, 1, 0): STONE},
                                               elsewhere=None), O), 0)

    def test_a_conductor_hides_dust_from_dust(self):
        """``a_conductor_hides_dust_from_dust``, run: the target is 0
        through stone and 15 through a powered repeater."""
        cells = floored({(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        self.assertEqual(wire_target(view_of(cells), (1, 0, 0)), 0)
        cells[O] = "minecraft:repeater[facing=west,powered=true]"
        self.assertEqual(wire_target(view_of(cells), (1, 0, 0)), 15)

    def test_a_block_of_redstone_gives_15_with_no_dust(self):
        """``block_power_15_needs_no_dust``."""
        cells = floored({O: dust(3), (1, 0, 0): BLOCK, (-1, 0, 0): dust(15)})
        view = view_of(cells)
        self.assertEqual(wire_target(view, O), 15)
        self.assertEqual(power_into(view, O, for_wire=True), 15)
        self.assertEqual(incoming_wire(view, O), 14)

    def test_dust_climbs_a_trapdoor_side_on(self):
        """``dust_climbs_a_trapdoor_side_on`` and its twins, run."""
        trapdoor = "minecraft:oak_trapdoor[facing=north,half=bottom,open=false]"
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): trapdoor,
                 (1, 1, 0): dust(0)}
        self.assertEqual(wire_side(view_of(cells), O, "east"), "side")
        cells[(1, 0, 0)] = GLASS
        self.assertEqual(wire_side(view_of(cells), O, "east"), "up")
        cells.update({(1, 0, 0): trapdoor, (0, 1, 0): STONE})
        self.assertEqual(wire_side(view_of(cells), O, "east"), "none")

    def test_what_dust_climbs_and_what_it_joins(self):
        """Dust climbs what it stands on, ``up`` where the face toward it is
        whole; a bottom slab it neither stands on nor climbs."""
        cases = (
            ("minecraft:soul_sand", "up"),
            ("minecraft:oak_slab[type=top,waterlogged=false]", "side"),
            ("minecraft:hopper[enabled=true,facing=down]", "side"),
            ("minecraft:oak_slab[type=bottom,waterlogged=false]", "none"),
        )
        for beside, expected in cases:
            with self.subTest(beside=beside):
                cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): beside,
                         (1, 1, 0): dust(0)}
                self.assertEqual(wire_side(view_of(cells), O, "east"), expected)
        joins = (
            (BLOCK, "side"), (STONE, "none"), (GLASS, "none"),
            ("minecraft:repeater[facing=east]", "side"),
            ("minecraft:repeater[facing=north]", "none"),
            # An observer joins dust at its back only: facing east, its
            # back is west, toward the dust west of it.
            ("minecraft:observer[facing=east]", "side"),
            ("minecraft:observer[facing=west]", "none"),
        )
        for beside, expected in joins:
            with self.subTest(beside=beside):
                cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): beside}
                self.assertEqual(wire_side(view_of(cells), O, "east"), expected)
        # Dust a step down joins past what does not conduct, and not past
        # what does.
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): GLASS,
                 (1, -1, 0): dust(0)}
        self.assertEqual(wire_side(view_of(cells), O, "east"), "side")
        cells[(1, 0, 0)] = STONE
        self.assertEqual(wire_side(view_of(cells), O, "east"), "none")

    def test_the_shape_follows_from_the_joins_and_the_stored_dot(self):
        """Every pattern of the four joins (none by air, side by dust
        beside, up by dust on stone beside), and four stored shapes. The
        rule in words: a stored dot with nothing joining stays a dot;
        anything else with nothing joining is a cross; one join makes a
        line through the dust; two or more leave the joined sides."""
        stored_shapes = {
            "dot": dot(4),
            "cross": dust(4),
            "line": dust(4, east="none", west="none"),
            "odd": dust(4, north="up", south="none", west="none"),
        }
        made = {"none": None, "side": dust(1), "up": None}
        checked = 0
        for pattern in _patterns(HORIZONTAL, ("none", "side", "up")):
            for kind, stored in stored_shapes.items():
                cells = {(0, -1, 0): STONE, O: stored}
                for side, join in pattern.items():
                    x, _, z = STEP[side]
                    if join == "side":
                        cells[(x, 0, z)] = made["side"]
                        cells[(x, -1, z)] = STONE
                    elif join == "up":
                        cells[(x, 0, z)] = STONE
                        cells[(x, 1, z)] = dust(1)
                joined = [side for side in HORIZONTAL if pattern[side] != "none"]
                expected = dict(pattern)
                if not joined:
                    fill = "none" if kind == "dot" else "side"
                    expected = dict.fromkeys(HORIZONTAL, fill)
                elif len(joined) == 1:
                    expected[OPPOSITE[joined[0]]] = "side"
                got = wire_sides(view_of(cells), O)
                with self.subTest(pattern=pattern, stored=kind):
                    self.assertEqual(got, BlockState(WIRE, {
                        **expected, "power": "4"}))
                    self.assertEqual(list(got.properties),
                                     sorted(got.properties), "complete, in order")
                checked += 1
        self.assertEqual(checked, 81 * 4)

    def test_a_dot_beside_a_lever_becomes_a_line_and_takes_15(self):
        """``a_dot_with_nothing_round_it_rests`` and its twin, run: the
        dot's shape from above and its target."""
        cells = {(0, -1, 0): STONE, O: dot(0)}
        self.assertEqual(wire_sides(view_of(cells), O), BlockState.parse(dot(0)))
        self.assertEqual(wire_target(view_of(cells), O), 0)
        cells = floored({O: dot(0), (1, 0, 0): LEVER_ON})
        self.assertEqual(str(wire_sides(view_of(cells), O)),
                         "minecraft:redstone_wire[east=side,north=none,power=0,"
                         "south=none,west=side]")
        self.assertEqual(wire_target(view_of(cells), O), 15)
        # A dot of power 5 with nothing round it falls to 0, still a dot.
        cells = {(0, -1, 0): STONE, O: dot(5)}
        self.assertEqual(wire_target(view_of(cells), O), 0)
        self.assertEqual(wire_sides(view_of(cells), O), BlockState.parse(dot(5)))

    def test_power_plays_no_part_in_the_shape_and_the_shape_none_in_power(self):
        """Dust beside at 9, and dust at 12 on top of stone beside: whatever
        the dust at O stores, it is a corner, east and up the north side,
        and comes to 11. Dust on top of glass beside would give it nothing:
        past a block that does not conduct the game reads a step down."""
        around = floored({(1, 0, 0): dust(9), (0, 0, -1): STONE,
                          (0, 1, -1): dust(12)})
        shapes, targets, incomings = set(), set(), set()
        for stored in (dot(0), dot(7), dust(0), dust(15),
                       dust(3, north="up", east="none")):
            view = view_of(floored({**around, O: stored}))
            shape = wire_sides(view, O)
            shapes.add(str(shape.with_properties(power="0")))
            targets.add(wire_target(view, O))
            incomings.add(incoming_wire(view, O))
        self.assertEqual(shapes, {"minecraft:redstone_wire[east=side,north=up,"
                                  "power=0,south=none,west=none]"})
        self.assertEqual(targets, {11})
        self.assertEqual(incomings, {11})
        around[(0, 0, -1)] = GLASS
        view = view_of(floored({**around, O: dust(0)}))
        self.assertEqual(incoming_wire(view, O), 8)


class SettleWiresTests(unittest.TestCase):
    """The one power every dust of a region comes to."""

    def test_a_line_from_a_lever_loses_one_a_block(self):
        cells = {(x, -1, 0): STONE for x in range(20)}
        cells[O] = LEVER_ON
        wires = [(x, 0, 0) for x in range(1, 20)]
        cells.update(dict.fromkeys(wires, dust(0)))
        settled = settle_wires(view_of(cells), wires)
        self.assertEqual(list(settled), wires)
        self.assertEqual(list(settled.values()), [*range(15, -1, -1), 0, 0, 0])

    def test_it_is_the_one_fixed_point_of_the_target(self):
        """Over networks of dust among blocks that feed it, climb it and cut
        it, the target rule iterated from every dust at 0 and from every dust
        at 15 comes to one answer, and it is settle_wires'."""
        rng = random.Random(0x5EED1D)
        tried = 0
        for _ in range(20):
            cells = _network(rng)
            wires = sorted(c for c, s in cells.items() if s.startswith(WIRE))
            if not wires:
                continue
            view = view_of(cells)
            settled = settle_wires(view, wires)
            from_below = _iterate(self, view, wires, 0)
            from_above = _iterate(self, view, wires, 15)
            self.assertEqual(from_below, from_above, "two fixed points")
            self.assertEqual(settled, from_below)
            tried += 1
        self.assertGreater(tried, 15)

    def test_dust_outside_the_region_keeps_its_stored_power(self):
        cells = {(x, -1, 0): STONE for x in range(8)}
        cells[O] = LEVER_ON
        cells.update({(x, 0, 0): dust(0) for x in range(1, 8)})
        cells[(4, 0, 0)] = dust(2)
        region = [(x, 0, 0) for x in range(5, 8)]
        settled = settle_wires(view_of(cells), region)
        self.assertEqual(settled, {(5, 0, 0): 1, (6, 0, 0): 0, (7, 0, 0): 0})
        cells[(4, 0, 0)] = dust(13)
        self.assertEqual(settle_wires(view_of(cells), region),
                         {(5, 0, 0): 12, (6, 0, 0): 11, (7, 0, 0): 10})

    def test_dust_on_glass_takes_power_up_and_gives_none_down(self):
        """The edges are directed: the lower line climbs to the upper, and
        nothing comes back down off the glass."""
        cells = {(x, -1, 0): STONE for x in range(6)}
        cells[O] = LEVER_ON
        cells.update({(1, 0, 0): dust(0), (2, 0, 0): GLASS, (2, 1, 0): dust(0),
                      (3, 0, 0): GLASS, (3, 1, 0): dust(0)})
        wires = [(1, 0, 0), (2, 1, 0), (3, 1, 0)]
        self.assertEqual(list(settle_wires(view_of(cells), wires).values()),
                         [15, 14, 13])
        cells[O] = AIR
        cells[(4, 1, 0)] = BLOCK
        cells[(4, 0, 0)] = GLASS
        self.assertEqual(list(settle_wires(view_of(cells), wires).values()),
                         [0, 14, 15])

    def test_what_holds_no_dust_is_left_out_and_what_was_not_read_says_why(self):
        cells = {(0, -1, 0): STONE, O: dust(3), (1, 0, 0): STONE}
        view = view_of(cells, elsewhere=None)
        settled = settle_wires(view, [(1, 0, 0), O, (9, 9, 9), O])
        self.assertEqual(list(settled), [O, (9, 9, 9)])
        self.assertEqual(settled[(9, 9, 9)].reason, view.why((9, 9, 9)))
        self.assertIsInstance(settled[O], Unknown, "its neighbors were not read")
        self.assertEqual(settle_wires(view, []), {})

    def test_what_was_not_read_bounds_what_it_reaches(self):
        """One cell beside a line of dust is not read: every dust it can
        reach is an Unknown whose bounds hold whatever stood there, and
        every dust it cannot is known."""
        box = {(x, y, z): AIR for x in range(-2, 11) for y in range(-2, 3)
               for z in range(-2, 3)}
        box.update({(x, -1, 0): STONE for x in range(0, 9)})
        box[O] = "minecraft:lever[face=floor,facing=north,powered=false]"
        wires = [(x, 0, 0) for x in range(1, 9)]
        box.update(dict.fromkeys(wires, dust(0)))
        # A glass block cuts the line after the fourth dust: nothing goes
        # back past it from the unread cell.
        box[(5, 0, 0)] = GLASS
        box[(5, 1, 0)] = AIR
        wires.remove((5, 0, 0))
        hole = (3, 0, 1)
        del box[hole]
        view = view_of(box, elsewhere=None)
        settled = settle_wires(view, wires)
        reached = [cell for cell in wires if isinstance(settled[cell], Unknown)]
        self.assertEqual(reached, [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)])
        for cell in reached:
            self.assertIn(view.why(hole), settled[cell].reasons)
            self.assertIn(hole, settled[cell].cells)
        for candidate in (AIR, STONE, GLASS, BLOCK, dust(15), dust(4),
                          "minecraft:redstone_torch[lit=true]", LEVER_ON):
            filled = view_of({**box, hole: candidate}, elsewhere=None)
            truth = _iterate(self, filled, wires, 0)
            with self.subTest(candidate=candidate):
                for cell in wires:
                    answer = settled[cell]
                    if isinstance(answer, Unknown):
                        self.assertLessEqual(answer.low, truth[cell])
                        self.assertLessEqual(truth[cell], answer.high)
                    else:
                        self.assertEqual(answer, truth[cell])

    def test_a_circuit_settles_its_dust_as_the_contract_writes_it(self):
        """The recipe a circuit settles its dust by (the phase 1 contract,
        1.8.3), over a plan alone: the sides first, then the power, every
        other part as declared."""
        cells = {(x, -1, 0): BlockState.parse(STONE) for x in range(5)}
        cells[O] = BlockState.parse(LEVER_ON)
        cells.update({(x, 0, 0): BlockState.parse(dust(0)) for x in (1, 2, 3)})
        cells[(4, 0, 0)] = BlockState.parse(LAMP)
        wire = sorted((c for c, s in cells.items() if s.name == WIRE),
                      key=lambda c: (c[1], c[2], c[0]))
        view = PlanView.of(cells)
        shaped = {c: wire_sides(view, c) for c in wire}
        self.assertFalse(any(isinstance(s, Unknown) for s in shaped.values()))
        shaped = {c: s.canonical() for c, s in shaped.items()}
        cells = {**cells, **shaped}
        powers = settle_wires(PlanView.of(cells), wire)
        cells = {**cells, **{c: shaped[c].with_properties(power=str(powers[c]))
                             .canonical() for c in wire}}
        self.assertEqual([str(cells[c]) for c in wire], [
            "minecraft:redstone_wire[east=side,north=none,power=15,south=none,west=side]",
            "minecraft:redstone_wire[east=side,north=none,power=14,south=none,west=side]",
            "minecraft:redstone_wire[east=side,north=none,power=13,south=none,west=side]",
        ])
        # Pointing into the lamp, the line at its end lights it.
        self.assertIs(powered(PlanView.of(cells), (4, 0, 0)), True)
        for c in wire:
            self.assertIs(cells[c].canonical(), cells[c])


class FamilyInputTests(unittest.TestCase):
    """What each family reads: a repeater's input, side input and priority,
    a torch's block, and every family's footing -- the hand cases the game
    answered (the 1d spec's Appendix A.3), each beside its twin."""

    def test_a_repeater_takes_its_input_at_its_facing(self):
        """``a_repeater_takes_its_input_at_its_facing``, run: facing west it
        reads the dust west of it; facing east, the air east of it."""
        cells = floored({(-2, 0, 0): LEVER_ON,
                         (-1, 0, 0): dust(15, north="none", south="none"),
                         O: repeater("west")})
        self.assertEqual(diode_input(view_of(cells), O), 15)
        cells[O] = repeater("east")
        self.assertEqual(diode_input(view_of(cells), O), 0)

    def test_dust_at_the_input_gives_its_power_by_identity(self):
        """A.2: ``getInputSignal`` 3 from a dot of 3 -- which the repeater
        joins, so it points at it. The game then reads the dust's power by
        identity, which decides the input where its signal cannot be said:
        the dust's other sides wait on cells not read, its power does not."""
        cells = floored({(-1, 0, 0): dot(3), O: repeater("west")})
        view = view_of(cells)
        self.assertEqual(emission(view, (-1, 0, 0), "east"), 3)
        self.assertEqual(diode_input(view, O), 3)
        view = view_of(cells, elsewhere=None)
        given = emission(view, (-1, 0, 0), "east")
        self.assertEqual((given.low, given.high), (0, 3))
        self.assertEqual(diode_input(view, O), 3)
        # A block's 15 is not topped up by the dust read.
        cells[(-1, 0, 0)] = BLOCK
        self.assertEqual(diode_input(view_of(cells), O), 15)

    def test_a_powered_diode_beside_locks_a_repeater(self):
        """``a_powered_diode_beside_locks_a_repeater``, run, and its twin:
        powered dust beside does not."""
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        view = view_of(cells)
        self.assertEqual(alternate(view, O), 15)
        self.assertIs(locked(view, O), True)
        cells[(1, 0, 0)] = dust(15)
        view = view_of(cells)
        self.assertEqual(alternate(view, O), 0)
        self.assertIs(locked(view, O), False)
        # A diode beside that faces away gives it nothing.
        cells[(1, 0, 0)] = repeater("west", powered=True)
        self.assertIs(locked(view_of(cells), O), False)

    def test_the_side_inputs_are_read_clockwise_first(self):
        cells = floored({O: repeater("north")})
        spy = _Spy(view_of(cells))
        self.assertEqual(alternate(spy, O), 0)
        self.assertEqual(spy.asked[1:], [(1, 0, 0), (-1, 0, 0)])

    def test_a_diode_ahead_facing_on_takes_priority(self):
        """``shouldPrioritize``: the diode a repeater gives into is first
        where it does not face back at it -- a chain, not a pair facing
        each other."""
        cells = floored({O: repeater("west"), (1, 0, 0): repeater("west")})
        self.assertIs(prioritized(view_of(cells), O), True)
        cells[(1, 0, 0)] = repeater("east")
        self.assertIs(prioritized(view_of(cells), O), False)
        cells[(1, 0, 0)] = STONE
        self.assertIs(prioritized(view_of(cells), O), False)
        cells[(1, 0, 0)] = "minecraft:comparator[facing=north,mode=compare,powered=false]"
        self.assertIs(prioritized(view_of(cells), O), True)

    def test_a_torch_reads_the_block_it_stands_or_hangs_on(self):
        """``a_torch_on_a_strongly_powered_block_goes_dark``, run, and its
        twin on glass; a wall torch reads the block behind it alone."""
        cells = floored({O: STONE, (0, 1, 0): TORCH,
                         (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (0, 1, 0)), True)
        cells[O] = GLASS
        self.assertIs(torch_fed(view_of(cells), (0, 1, 0)), False)
        # A wall torch facing east hangs on the block west of it.
        cells = floored({O: STONE, (1, 0, 0): WALL_TORCH_EAST,
                         (0, 1, 0): "minecraft:lever[face=floor,facing=north,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (1, 0, 0)), True)
        cells = floored({O: STONE, (1, 0, 0): WALL_TORCH_EAST,
                         (1, 1, 0): STONE,
                         (1, 2, 0): "minecraft:lever[face=floor,facing=north,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (1, 0, 0)), False)

    def test_what_each_family_stands_on(self):
        """The footing hand cases, run, each with its twin."""
        cases = (
            ("dust_stands_on_a_hopper", dust(0), "minecraft:hopper[enabled=true,facing=down]",
             "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"),
            ("a_repeater_stands_on_glass", repeater("north"), GLASS,
             "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"),
            ("a_torch_does_not_stand_on_a_hopper", TORCH,
             "minecraft:oak_slab[type=top,waterlogged=false]",
             "minecraft:hopper[enabled=true,facing=down]"),
        )
        for name, block, holds, fails in cases:
            with self.subTest(case=name):
                self.assertIs(survives(view_of({O: block, (0, -1, 0): holds}), O), True)
                self.assertIs(survives(view_of({O: block, (0, -1, 0): fails}), O), False)
        lever = "minecraft:lever[face=wall,facing=east,powered=false]"
        self.assertIs(survives(view_of({(1, 0, 0): lever}), (1, 0, 0)), False)
        self.assertIs(survives(view_of({(1, 0, 0): lever, O: STONE}), (1, 0, 0)), True)
        self.assertIs(survives(view_of({O: LAMP}), O), True)

    def test_a_support_not_read_is_unknown_naming_it(self):
        view = view_of({O: dust(0)}, elsewhere=None)
        answer = survives(view, O)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, ((0, -1, 0),)))
        self.assertEqual(answer.reason, view.why((0, -1, 0)))


class UpdateTests(unittest.TestCase):
    """One round of updates: the game's answers on its grid level (the 1d
    spec's Appendix A.2), the hand cases, and what ``after`` means."""

    def test_the_grid_levels_answers(self):
        """A.2, row by row: ``(cells, cell, shape sides, neighbor)``."""
        cross = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
        lever_off = "minecraft:lever[face=floor,facing=north,powered=false]"
        rows = (
            (floored({O: LAMP, (1, 0, 0): LEVER_ON}), O, (),
             ("set", BlockState.parse(LAMP_LIT))),
            (floored({O: LAMP_LIT, (1, 0, 0): LEVER_ON}), O, (), ()),
            (floored({O: LAMP_LIT, (1, 0, 0): lever_off}), O, (), ("tick", 4, "NORMAL")),
            (floored({O: TORCH}), O, (), ()),
            (floored({O: STONE, (0, 1, 0): TORCH,
                      (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"}),
             (0, 1, 0), (), ("tick", 2, "NORMAL")),
            ({(0, -1, 0): STONE, O: dot(5)}, O, (), ("set", BlockState.parse(dot(0)))),
            ({(0, -1, 0): STONE, O: dot(0)}, O, (), ()),
            (floored({O: dot(0), (1, 0, 0): LEVER_ON}), O,
             (("up", cross), ("east", cross)), ("set", BlockState.parse(dot(15)))),
            (floored({O: repeater("north", delay=3), (0, 0, -1): LEVER_ON}), O, (),
             ("tick", 6, "HIGH")),
            ({O: dot(0)}, O, (("down", None),), ("remove",)),
        )
        for index, (cells, cell, shape, neighbor) in enumerate(rows):
            with self.subTest(row=index):
                found = next_update(view_of(cells), cell)
                self.assertIsInstance(found, Update)
                self.assertEqual(found.shape, tuple(
                    (side, None if text is None else BlockState.parse(text))
                    for side, text in shape))
                self.assertEqual(found.neighbor, neighbor)
                self.assertEqual(found.at_rest, not shape and not neighbor)

    def test_a_repeater_ticks_by_its_delay_with_the_games_priority(self):
        """``checkTickOnNeighbor``: two game ticks a delay, ``HIGH`` turning
        on, ``VERY_HIGH`` turning off, ``EXTREMELY_HIGH`` ahead of a chain."""
        for delay in (1, 2, 3, 4):
            cells = floored({(-1, 0, 0): LEVER_ON, O: repeater("west", delay=delay)})
            self.assertEqual(next_update(view_of(cells), O).neighbor,
                             ("tick", 2 * delay, "HIGH"))
        cells = floored({O: repeater("west", powered=True)})
        self.assertEqual(next_update(view_of(cells), O).neighbor, ("tick", 2, "VERY_HIGH"))
        cells[(1, 0, 0)] = repeater("west")
        self.assertEqual(next_update(view_of(cells), O).neighbor,
                         ("tick", 2, "EXTREMELY_HIGH"))

    def test_a_locked_repeater_holds_either_way(self):
        """``a_locked_repeater_holds_either_way``: locked, nothing it reads
        moves it, powered with nothing at its input or unpowered with a
        powered lever there."""
        side = repeater("east", powered=True)
        cells = floored({O: repeater("north", locked=True, powered=True), (1, 0, 0): side})
        found = next_update(view_of(cells), O)
        self.assertEqual((found.shape, found.neighbor), ((), ()))
        cells.update({O: repeater("north", locked=True), (0, 0, -1): LEVER_ON})
        found = next_update(view_of(cells), O)
        self.assertEqual((found.shape, found.neighbor), ((), ()))
        self.assertTrue(found.at_rest)

    def test_a_repeaters_lock_moves_at_every_shape_update_off_its_axis(self):
        """``RepeaterBlock.updateShape``: from below (where it stands), from
        above and from the two sides off its axis it takes the lock the
        world gives it; along its axis nothing."""
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        found = next_update(view_of(cells), O)
        self.assertEqual([side for side, _ in found.shape], ["down", "up", "west", "east"])
        self.assertEqual({str(result) for _, result in found.shape},
                         {"minecraft:repeater[delay=1,facing=north,locked=true,powered=false]"})
        self.assertEqual(found.after, found.shape[0][1])

    def test_dust_that_cannot_stand_breaks_and_a_hopper_holds_it(self):
        """``dust_stands_on_a_hopper``, run, and its twin on a bottom slab."""
        found = next_update(view_of({O: dot(0), (0, -1, 0):
                                     "minecraft:hopper[enabled=true,facing=down]"}), O)
        self.assertTrue(found.at_rest)
        found = next_update(view_of({O: dot(0), (0, -1, 0):
                                     "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"}), O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((("down", None),), ("remove",), None))

    def test_a_torch_and_a_lever_break_from_the_side_they_hold_by(self):
        """``a_torch_does_not_stand_on_a_hopper``, ``a_lever_without_its_
        wall_breaks`` and their twins: no neighbor update asks a torch's
        footing, and a lever has no neighbor rule at all."""
        found = next_update(view_of({O: TORCH, (0, -1, 0):
                                     "minecraft:hopper[enabled=true,facing=down]"}), O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((("down", None),), (), None))
        found = next_update(view_of({O: TORCH, (0, -1, 0):
                                     "minecraft:oak_slab[type=top,waterlogged=false]"}), O)
        self.assertTrue(found.at_rest)
        lever = "minecraft:lever[face=wall,facing=east,powered=true]"
        found = next_update(view_of({(1, 0, 0): lever}), (1, 0, 0))
        self.assertEqual((found.shape, found.neighbor), ((("west", None),), ()))
        self.assertTrue(next_update(view_of({(1, 0, 0): lever, O: STONE}), (1, 0, 0)).at_rest)
        found = next_update(view_of({(1, 0, 0): WALL_TORCH_EAST}), (1, 0, 0))
        self.assertEqual(found.shape, (("west", None),))

    def test_a_torch_whose_dust_returns_to_its_block_never_rests(self):
        """The hand case: lit, the dust it feeds powers its block, so it
        goes dark; dark, nothing powers its block, so it lights."""
        loop = {(2, 0, 0): 15, (2, 0, 1): 14, (2, 0, 2): 13, (1, 0, 2): 12,
                (0, 0, 2): 11}
        for lit, powers in ((True, None), (False, 0)):
            cells = {(x, -1, z): STONE for x in range(3) for z in range(3)}
            cells.update({O: STONE, (1, 0, 0): f"minecraft:redstone_wall_torch"
                          f"[facing=east,lit={_text(lit)}]"})
            for cell, power in loop.items():
                cells[cell] = dust(power if powers is None else powers)
            cells[(0, 0, 1)] = dust(10 if powers is None else powers,
                                    east="none", west="none")
            with self.subTest(lit=lit):
                self.assertEqual(next_update(view_of(cells), (1, 0, 0)).neighbor,
                                 ("tick", 2, "NORMAL"))

    def test_the_dust_answers_each_side_as_the_game_does(self):
        """``updateShape`` from a side keeps the stored state but for that
        side where the side is joined as it was (never on a cross), and
        reconnects the whole dust otherwise."""
        # A line north-south with dust joining it from the east: the east
        # side is newly joined, so the game reconnects; from the west,
        # joined neither way before or after, it keeps the line.
        cells = floored({O: dust(0, east="none", west="none"), (1, 0, 0): dust(0),
                         (0, 0, -1): dust(0), (0, 0, 1): dust(0)})
        found = next_update(view_of(cells), O)
        tee = BlockState.parse(dust(0, west="none"))
        self.assertEqual(found.shape, (("up", tee), ("east", tee)))
        self.assertEqual(found.after, tee)
        # A stored cross with one join: every horizontal update reconnects.
        cells = floored({O: dust(0), (1, 0, 0): dust(0)})
        found = next_update(view_of(cells), O)
        line = BlockState.parse(dust(0, north="none", south="none"))
        self.assertEqual(found.shape, tuple((side, line) for side in
                                            ("up", "north", "south", "west", "east")))
        # Where the stored side is joined another way, the side alone moves.
        cells = floored({O: dust(0, north="none", south="none", east="up"),
                         (1, 0, 0): dust(0), (-1, 0, 0): dust(0)})
        found = next_update(view_of(cells), O)
        joined = BlockState.parse(dust(0, north="none", south="none"))
        self.assertEqual(found.shape, (("up", joined), ("east", joined)))

    def test_after_is_where_the_cell_comes_to_rest(self):
        """Over drawn neighborhoods: a cell is at rest exactly when its
        ``after`` is what it stores, and laid at its ``after`` it is at
        rest -- its own play properties feed none of its inputs."""
        rng = random.Random(0x1D4)
        seen = dict.fromkeys(FAMILIES.values(), 0)
        unrested = 0
        for _ in range(300):
            cells = _network(rng)
            cell = (rng.randrange(9), rng.randrange(2), rng.randrange(3))
            cells[cell] = rng.choice(_CENTERS)(rng)
            view = view_of(cells)
            found = next_update(view, cell)
            if not isinstance(found, Update):
                self.fail(f"{found}: every cell here can be read")
            seen[_family(found.stored)] += 1
            with self.subTest(cells=cells, cell=cell):
                self.assertEqual(found.at_rest, found.after == found.stored)
                if found.after is not None:
                    again = next_update(view.with_cells({cell: found.after}), cell)
                    self.assertTrue(again.at_rest, again)
            unrested += not found.at_rest
        self.assertTrue(all(seen.values()), seen)
        self.assertGreater(unrested, 50)

    def test_any_other_block_is_not_judged_and_says_why(self):
        cells = floored({O: STONE, (1, 0, 0): "minecraft:comparator[facing=north,"
                         "mode=compare,powered=false]", (2, 0, 0):
                         "minecraft:hopper[enabled=true,facing=down]",
                         (3, 0, 0): "minecraft:observer[facing=north,powered=false]"})
        view = view_of(cells)
        reasons = {
            O: "no rule here says what an update does to a stone",
            (1, 0, 0): "no rest rule for a comparator before phase 2",
            (2, 0, 0): "no rest rule for a hopper before phase 2",
            (3, 0, 0): "no rest rule for an observer before phase 4",
        }
        for cell, words in reasons.items():
            found = next_update(view, cell)
            self.assertIsInstance(found, Unjudged)
            self.assertEqual((found.cell, found.block), (cell, view.state(cell)))
            self.assertIn(words, found.reason)
        view = view_of({}, elsewhere=None)
        found = next_update(view, O)
        self.assertEqual(found, Unjudged(O, None, view.why(O)))
        self.assertEqual(str(found), f"{O}: not judged: {view.why(O)}")


class RestReportTests(unittest.TestCase):
    """What ``rest_state`` says, and how it says it (D7: what it read and
    what it did not judge, never that anything is right)."""

    def scene(self):
        """A floor lever with a lamp and a dust stored dark beside it, the
        dust beyond (at rest: it reads the near dust's stored 0), a torch
        on a block a wall lever powers, a comparator, an observer, a
        hopper, stone and air."""
        return floored({
            O: LEVER_ON, (1, 0, 0): dust(0, north="none", south="none"),
            (2, 0, 0): dust(0, north="none", south="none"), (-1, 0, 0): LAMP,
            (0, 0, 2): STONE, (0, 1, 2): TORCH,
            (0, 0, 3): "minecraft:lever[face=wall,facing=south,powered=true]",
            (4, 0, 0): "minecraft:comparator[facing=north,mode=compare,powered=false]",
            (5, 0, 0): "minecraft:observer[facing=up,powered=false]",
            (6, 0, 0): "minecraft:hopper[enabled=true,facing=down]",
            (7, 0, 0): AIR,
        })

    def test_every_fault_says_what_would_change_and_how(self):
        report = rest_state(view_of(self.scene()))
        found = {fault.cell: fault for fault in report.faults}
        self.assertEqual(sorted(found), [(-1, 0, 0), (0, 1, 2), (1, 0, 0)])
        lamp, torch, near = found[(-1, 0, 0)], found[(0, 1, 2)], found[(1, 0, 0)]
        self.assertTrue(all(isinstance(each, RestFault) for each in report.faults))
        self.assertEqual((lamp.kind, lamp.props, lamp.by, lamp.delay),
                         ("stale", ("lit",), "neighbor", 0))
        self.assertEqual(lamp.reason, "would light at its next neighbor update")
        self.assertEqual(lamp.derived, BlockState.parse(LAMP_LIT))
        self.assertEqual((torch.kind, torch.props, torch.by, torch.delay),
                         ("stale", ("lit",), "neighbor", 2))
        self.assertEqual(torch.reason, "would go dark 2 ticks after its next "
                         "neighbor update: the block it stands on is powered")
        self.assertEqual((near.props, near.by, near.delay), (("power",), "neighbor", 0))
        self.assertEqual(near.reason, "would become power 15 at its next "
                         "neighbor update (it is 0)")
        self.assertEqual(near.derived, BlockState.parse(
            dust(15, north="none", south="none")))
        self.assertEqual(str(lamp), "(-1, 0, 0) minecraft:redstone_lamp[lit=false]: "
                         "would light at its next neighbor update")
        # A break, and a lock and a power together, in the same words.
        report = rest_state(view_of({O: dot(0)}))
        self.assertEqual(report.faults[0][:6], (O, BlockState.parse(dot(0)), "breaks",
                                                (), None, "shape:down"))
        self.assertEqual(report.faults[0].reason, "would break at a shape update "
                         "from down: dust needs a sturdy top or a hopper there")
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True),
                         (0, 0, -1): LEVER_ON})
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual((fault.props, fault.by), (("locked",), "shape:down"))
        self.assertEqual(fault.reason, "would lock at a shape update from down: a "
                         "powered diode beside it")
        cells[(1, 0, 0)] = STONE
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual((fault.props, fault.by, fault.delay), (("powered",), "neighbor", 2))
        self.assertEqual(fault.reason, "would turn on 2 ticks after its next neighbor "
                         "update: its input is 15")

    def test_what_is_read_and_what_is_not_judged(self):
        cells = self.scene()
        report = rest_state(view_of(cells))
        self.assertEqual(report.read, len(cells))
        self.assertEqual(report.judged, 6)
        self.assertEqual([each.cell for each in report.unjudged],
                         [(4, 0, 0), (5, 0, 0), (6, 0, 0)])
        self.assertEqual([each.reason for each in report.unjudged], [
            "no rest rule for a comparator before phase 2",
            "no rest rule for an observer before phase 4",
            "no rest rule for a hopper before phase 2"])
        # Stone and air are read, and nothing else.
        report = rest_state(view_of(cells), [(0, 0, 2), (7, 0, 0), (0, -1, 0)])
        self.assertEqual((report.read, report.judged, report.faults,
                          report.intended, report.unjudged), (3, 0, (), (), ()))

    def test_each_block_not_judged_is_named_with_the_phase_that_judges_it(self):
        """The phase each rest rule comes in is the plan's: the comparator,
        hopper, dispenser and dropper in phase 2, the piston and the sticky
        piston in phase 3 (its "Motion" row), every other reader in phase
        4. A block a comparator reads (``Mechanics.analog``: a composter, a
        chest, a cake) is named though it gives no signal and reads none;
        and a cell not judged is printed with the block it holds."""
        comparator = "minecraft:comparator[facing=north,mode=compare,powered=false]"
        cells = floored({
            O: "minecraft:piston[extended=false,facing=up]",
            (1, 0, 0): "minecraft:sticky_piston[extended=false,facing=north]",
            (2, 0, 0): "minecraft:composter[level=3]",
            (3, 0, 0): "minecraft:chest[facing=north,type=single,waterlogged=false]",
            (4, 0, 0): comparator,
            (5, 0, 0): "minecraft:dropper[facing=up,triggered=false]",
            (6, 0, 0): STONE,
        })
        report = rest_state(view_of(cells), sorted(c for c in cells if c[1] == 0))
        self.assertEqual([(each.cell, each.reason) for each in report.unjudged], [
            (O, "no rest rule for a piston before phase 3"),
            ((1, 0, 0), "no rest rule for a sticky piston before phase 3"),
            ((2, 0, 0), "no rest rule for a composter before phase 4"),
            ((3, 0, 0), "no rest rule for a chest before phase 4"),
            ((4, 0, 0), "no rest rule for a comparator before phase 2"),
            ((5, 0, 0), "no rest rule for a dropper before phase 2")])
        self.assertEqual((report.read, report.judged, report.faults), (7, 0, ()))
        self.assertEqual(str(report.unjudged[4]), f"(4, 0, 0) {comparator}: not "
                         f"judged: no rest rule for a comparator before phase 2")
        for name in ("minecraft:composter", "minecraft:chest", "minecraft:cake"):
            with self.subTest(block=name):
                self.assertFalse(mechanics(name, {}).source)
                self.assertIsNone(family_of(name))
                self.assertTrue(mechanics(name, {}).analog)
                self.assertIs(considered(name), True)
        self.assertIs(considered(STONE), False)
        self.assertIs(considered("minecraft:piston"), True)

    def test_one_block_is_named_with_one_phase_in_every_message(self):
        """A block whose signal reads the world is named by a cell that
        reads its signal as well as by its own cell, and each names the
        phase the plan's rows bring its rules in: the comparator's in
        phase 2, its rest rule with ``analog.py``, and the trapped chest's,
        the jukebox's and the test block's in phase 4. So a rest report or
        a reach report with a lamp beside one names one phase for it.
        Every state of each is asked toward every side, weak and strong;
        the blocks are the fixture's ``world_signal`` less dust, so a game
        that adds one fails here by name."""
        phases = {"minecraft:comparator": "2", "minecraft:jukebox": "4",
                  "minecraft:test_block": "4", "minecraft:trapped_chest": "4"}
        self.assertEqual(sorted(machine_facts().world_signal - {WIRE}),
                         sorted(phases))
        for name, phase in sorted(phases.items()):
            beside = []
            for props in _states_of(name):
                state = BlockState(name, props)
                view = view_of({O: state})
                reasons = [next_update(view, O).reason]
                for toward in SIDES:
                    for answer in (emission(view, O, toward),
                                   strong(view, O, toward)):
                        if isinstance(answer, Unknown):
                            reasons.append(answer.reason)
                            if toward in HORIZONTAL:
                                beside.append((state, toward))
                with self.subTest(state=str(state)):
                    self.assertEqual([_phases(reason) for reason in reasons],
                                     [{phase}] * len(reasons))
            self.assertTrue(beside, f"no state of {name} gives a signal that "
                            f"reads the world toward a side")
            # A lamp on the side the block gives toward, and a lever past it.
            state, toward = beside[0]
            dx, _dy, dz = STEP[toward]
            lamp, lever = (dx, 0, dz), (2 * dx, 0, 2 * dz)
            cells = floored({O: state, lamp: LAMP})
            report = rest_state(view_of(cells), [O, lamp])
            with self.subTest(block=name, report="rest"):
                self.assertEqual([each.cell for each in report.unjudged],
                                 sorted([O, lamp]))
                self.assertEqual(_phases(report.text()), {phase})
            cells = floored({**cells, lever: LEVER_OFF})
            found = unreached(view_of(cells), [("lamp", [lever], [lamp])],
                              cells=[O, lamp, lever])
            with self.subTest(block=name, report="reach"):
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [("unjudged", lamp)])
                self.assertEqual(_phases(str(found[0])), {phase})

    def test_no_message_over_the_hand_cases_says_a_word_only_a_verdict_may_say(self):
        """D7 over the hand cases (the 1d spec, 6.4): each case's rest
        report, its repr, every line it lists, and every answer the model
        gives to the case's questions."""
        texts = []
        for made in _probe().hand_cases():
            view = view_of(made.cells)
            report = rest_state(view)
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            texts += redstone_cases.answers(view, made.asks, made.center)
        self.assertGreater(len(texts), 200)
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def test_no_message_over_the_committed_sample_says_a_word_only_a_verdict_may_say(self):
        """D7 over the committed sample: each hand case as the game was
        asked it -- its rest report, the repr, every line the report lists
        and every answer the model gives its questions -- the report on
        each update case's center, which holds every kind of change the
        sweep found for every family, and each settle twin's, which names
        its lamp."""
        texts, reasons = [], set()
        for case in _sweep("hand"):
            view = view_of(case.cells)
            report = rest_state(view)
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            texts += redstone_cases.answers(view, case.asks, case.center)
        for case in _sweep("update"):
            report = rest_state(view_of(case.cells), [case.center])
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            reasons.update((fault.kind, fault.by.split(":")[0], _family(fault.block))
                           for fault in report.faults)
        for case in _sweep("settle"):
            if case.kind == "twin":
                texts.append(rest_state(view_of(case.cells)).text())
        # What the reports say is no handful of lines: every family changes
        # at an update center, and both kinds of change are there, a block
        # that would break and one that would go stale, by a shape update
        # and by a neighbor update.
        self.assertEqual(sorted({family for _kind, _by, family in reasons}),
                         sorted(redstone.FAMILIES.values()))
        self.assertEqual(sorted({kind for kind, _by, _block in reasons}),
                         ["breaks", "stale"])
        self.assertEqual(sorted({by for _kind, by, _block in reasons}),
                         ["neighbor", "shape"])
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def test_a_cell_declared_not_at_rest_is_listed_apart(self):
        cells = self.scene()
        report = rest_state(view_of(cells), intended=[(-1, 0, 0), (9, 9, 9)])
        self.assertEqual([each.cell for each in report.intended], [(-1, 0, 0)])
        self.assertNotIn((-1, 0, 0), [each.cell for each in report.faults])
        self.assertEqual(len(report.faults), 2)

    def test_a_cell_not_read_is_named_and_not_counted_as_read(self):
        view = view_of({O: LAMP}, elsewhere=None)
        report = rest_state(view, [O, (5, 5, 5)])
        self.assertEqual(report.read, 1)
        self.assertEqual([each.cell for each in report.unjudged], [O, (5, 5, 5)])
        self.assertEqual(report.unjudged[1], Unjudged((5, 5, 5), None, view.why((5, 5, 5))))
        self.assertIn("1 more could not be read", report.text())

    def test_the_text_says_what_it_read_and_ends_with_the_sentence(self):
        text = rest_state(view_of(self.scene())).text().splitlines()
        self.assertEqual(text[0], "read 21 cells: 2 dust, 1 torch, 1 lamp, 2 levers; "
                         "15 others")
        self.assertEqual(text[1], "3 would change:")
        self.assertIn("0 declared not at rest", text)
        self.assertIn("3 not judged:", text)
        self.assertEqual(text[-1], "This says it sits as written. Nothing here has run it.")
        quiet = rest_state(view_of({O: STONE})).text().splitlines()
        self.assertEqual(quiet, ["read 1 cell: no dust, repeater, redstone torch, "
                                 "lamp or lever; 1 other", "0 would change",
                                 "0 declared not at rest", "0 not judged",
                                 "This says it sits as written. Nothing here has run it."])

    def test_the_repr_is_counts_alone(self):
        report = rest_state(view_of(self.scene()))
        self.assertIsInstance(report, RestReport)
        self.assertEqual(repr(report), "<RestReport 6 judged, 3 would change, "
                         "3 not judged>")
        self.assertFalse(hasattr(report, "at_rest"))
        self.assertEqual(report, rest_state(view_of(self.scene())))

    def test_no_message_says_a_word_only_a_verdict_may_say(self):
        """D7, over every message a rest report makes here: the scan reads
        the strings of ``redstone.py`` too, and this reads what they make."""
        rng = random.Random(0xD7)
        texts = []
        for _ in range(60):
            cells = _network(rng)
            for cell in list(cells)[:4]:
                cells[cell] = rng.choice(_CENTERS)(rng)
            report = rest_state(view_of(cells))
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
        texts.append(rest_state(view_of(self.scene())).text())
        for text in texts:
            self.assertEqual(barred_words(text), [], text)


class PowerViewTests(unittest.TestCase):
    """The number a power view prints for a cell (the contract's R6), and
    the sides a block could give a signal toward."""

    def test_each_kind_of_block_shows_its_own_number(self):
        lever_wall = "minecraft:lever[face=wall,facing=east,powered=true]"
        cells = floored({
            O: dust(7, north="none", south="none"),       # stored 7
            (2, 0, 0): TORCH,                             # a source: 15
            (2, 0, 2): "minecraft:redstone_torch[lit=false]",
            (4, 0, 0): LAMP,                              # a reader
            (5, 0, 0): LEVER_ON,
            (7, 0, 0): STONE, (8, 0, 0): lever_wall,      # strongly powered
            (7, 0, 2): STONE, (8, 0, 2): LEVER_ON,        # weakly, which no one reads
            (10, 0, 0): GLASS,
            (12, 0, 0): "minecraft:comparator[facing=north,mode=compare,powered=true]",
            (14, 0, 0): "minecraft:cave_air",
        })
        view = view_of(cells)
        shown = {cell: power_level(view, cell) for cell in
                 (O, (2, 0, 0), (2, 0, 2), (4, 0, 0), (5, 0, 0), (7, 0, 0),
                  (7, 0, 2), (10, 0, 0), (16, 0, 0), (14, 0, 0))}
        self.assertEqual(shown[O], 7)
        self.assertEqual(shown[(2, 0, 0)], 15, "a lit torch is no unpowered block")
        self.assertEqual(shown[(2, 0, 2)], 0)
        self.assertEqual(shown[(4, 0, 0)], 15, "the lamp is lit by the lever beside it")
        self.assertEqual(shown[(5, 0, 0)], 15)
        self.assertEqual(shown[(7, 0, 0)], 15)
        self.assertEqual(shown[(7, 0, 2)], 0, "a conductor hands on no weak power")
        self.assertEqual(shown[(10, 0, 0)], 0)
        self.assertIsNone(shown[(16, 0, 0)])
        self.assertIsNone(shown[(14, 0, 0)], "every air of the game's is blank")
        comparator = power_level(view, (12, 0, 0))
        self.assertIsInstance(comparator, Unknown)
        self.assertIn("a comparator", comparator.reason)

    def test_dust_shows_its_stored_power_or_where_it_is_going(self):
        cells = floored({O: dot(0), (1, 0, 0): LEVER_ON})
        view = view_of(cells)
        self.assertEqual(power_level(view, O), 0)
        self.assertEqual(power_level(view, O, derived=True), 15)

    def test_a_cell_not_read_is_unknown_saying_why(self):
        view = view_of({}, elsewhere=None)
        shown = power_level(view, O)
        self.assertEqual((shown.reason, shown.cells), (view.why(O), (O,)))
        self.assertIsInstance(output_sides(view, O), Unknown)

    def test_the_sides_a_block_could_give_toward(self):
        cases = (
            ("minecraft:redstone_torch[lit=false]",
             ("up", "north", "south", "west", "east"), ("up",)),
            (WALL_TORCH_EAST, ("down", "up", "north", "south", "east"), ("up",)),
            (repeater("west"), ("east",), ("east",)),
            ("minecraft:lever[face=wall,facing=east,powered=false]", SIDES, ("west",)),
            ("minecraft:lever[face=floor,facing=north,powered=false]", SIDES, ("down",)),
            ("minecraft:observer[facing=up,powered=false]", ("down",), ("down",)),
            ("minecraft:comparator[facing=north,mode=compare,powered=false]",
             ("south",), ("south",)),
            (BLOCK, SIDES, ()),
            (LAMP, (), ()), (STONE, (), ()), (AIR, (), ()),
        )
        for state, weak, strong_sides in cases:
            with self.subTest(state=state):
                view = view_of({O: state})
                self.assertEqual(output_sides(view, O), weak)
                self.assertEqual(output_sides(view, O, strong=True), strong_sides)

    def test_dust_gives_down_and_where_its_shape_points(self):
        self.assertEqual(output_sides(view_of(floored({O: dot(3)})), O), ("down",))
        self.assertEqual(output_sides(view_of(floored({O: dust(3)})), O),
                         ("down", "north", "south", "west", "east"))
        # A stored cross beside a repeater's input is a line through it.
        cells = floored({O: dust(0), (1, 0, 0): repeater("west")})
        self.assertEqual(output_sides(view_of(cells), O), ("down", "west", "east"))
        self.assertEqual(output_sides(view_of(cells), O, strong=True),
                         ("down", "west", "east"))

    def test_the_sides_hold_every_signal_a_block_gives(self):
        """Every side a state of the six (and of the sources the model
        reads by record) gives a signal toward is among its output sides,
        weak and strong."""
        names = FAMILY_IDS[1:] + ("minecraft:observer", "minecraft:stone_button",
                                  "minecraft:target", "minecraft:redstone_block")
        for name in names:
            for props in _states_of(name)[:200]:
                state = BlockState(name, props)
                view = view_of({O: state})
                for strong_ in (False, True):
                    sides = output_sides(view, O, strong=strong_)
                    giving = (strong if strong_ else emission)
                    for side in SIDES:
                        if giving(view, O, side) != 0:
                            with self.subTest(state=str(state), side=side, strong=strong_):
                                self.assertIn(side, sides)


class SettleTests(unittest.TestCase):
    """Where the five families come to rest, and where no rest can be
    named."""

    def test_one_circuit_settles_to_one_state_from_any_start(self):
        """An acyclic circuit has one fixed point: from every dust dark and
        every part off, from every part on, and from as written, one
        answer, with the lever thrown and without."""
        cells, lamps = _spine([("dust", 3), ("repeater", 2), ("dust", 2), ("inverter",),
                               ("dust", 4), ("climb", "stone"), ("dust", 1)])
        starts = [cells, _every_part(cells, on=False), _every_part(cells, on=True)]
        for forced in (None, {O: _worked_lever()}):
            answers = [settle(view_of(start), list(start), forced=forced).states
                       for start in starts]
            with self.subTest(forced=forced):
                self.assertEqual(answers[1], answers[0])
                self.assertEqual(answers[2], answers[0])
                self.assertFalse(any(isinstance(each, Unknown)
                                     for each in answers[0].values()))
        rest = settle(view_of(cells), list(cells))
        thrown = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        # The inverter lights the lamp at rest, and thrown puts it out.
        self.assertEqual(_lit(rest.states[lamps[-1]]), True)
        self.assertEqual(_lit(thrown.states[lamps[-1]]), False)
        self.assertEqual(thrown.states[O], _worked_lever())
        self.assertIn(O, thrown.changed)
        self.assertEqual((rest.loops, rest.outside, rest.unjudged), ((), (), ()))

    def test_a_torch_loop_is_unknown_naming_its_cells(self):
        """The hand case whose torch never rests: its loop, the torch and
        its five dust, is a clock, and no rest is named for it."""
        cells = _torch_loop()
        found = settle(view_of(cells), list(cells))
        self.assertIsInstance(found, Settled)
        loop = ((0, 0, 1), (0, 0, 2), (1, 0, 0), (1, 0, 2), (2, 0, 0), (2, 0, 1),
                (2, 0, 2))
        self.assertEqual(found.loops, (loop,))
        for cell in loop:
            self.assertIsInstance(found.states[cell], Unknown)
            self.assertEqual(found.states[cell].cells, loop)
            self.assertIn("a loop through (0, 0, 1)", found.states[cell].reason)
        self.assertEqual([each.cell for each in found.unjudged], list(loop))
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(cells), list(cells))
        self.assertIn("no rest this model can name", str(caught.exception))
        self.assertEqual([each.cell for each in caught.exception.faults], list(loop))

    def test_a_latch_nothing_disturbs_keeps_its_states(self):
        """Two torches feeding each other through their blocks, at rest as
        written and out of the forcing's reach: a loop, holding still."""
        cells = _latch()
        found = settle(view_of(cells), list(cells))
        self.assertEqual(len(found.loops), 1)
        self.assertEqual(found.changed, ())
        self.assertEqual(found.rounds, 0)
        self.assertEqual(rest_states(view_of(cells), list(cells)),
                         {cell: BlockState.parse(state) for cell, state in
                          sorted(cells.items()) if _family(BlockState.parse(state))})

    def test_a_latch_a_thrown_lever_reaches_is_unknown_though_nothing_in_it_moves(self):
        """A wall lever on the block the latch's dust already powers: thrown,
        it moves no cell of the loop, since that block was powered before,
        but it reaches the loop, and where a latch settles once it is
        reached is a matter of timing (the 1d spec, 5.6)."""
        lever = (4, 0, 0)
        cells = floored({**_latch(),
                         lever: "minecraft:lever[face=wall,facing=east,powered=false]"})
        thrown = worked(cells[lever])
        at_rest = settle(view_of(cells), list(cells))
        self.assertEqual((at_rest.changed, at_rest.rounds), ((), 0))
        found = settle(view_of(cells), list(cells), forced={lever: thrown})
        (loop,) = found.loops
        self.assertNotIn(lever, loop)
        for cell in loop:
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertIn("a clock or a latch", found.states[cell].reason)
        self.assertEqual(found.states[lever], thrown)
        self.assertEqual(found.changed, tuple(sorted({lever, *loop})))

    def test_a_loop_through_a_repeaters_lock_is_a_loop(self):
        """A repeater whose output locks a second from its side, the
        second's output running round in dust to the first's input: the
        lock is an edge of the loop as much as an input is."""
        cells = floored({O: repeater("west"), (1, 0, 0): repeater("north"),
                         (1, 0, 1): dust(0), (0, 0, 1): dust(0),
                         (-1, 0, 1): dust(0), (-1, 0, 0): dust(0)})
        view = view_of(cells)
        cells.update({cell: wire_sides(view, cell) for cell in
                      ((1, 0, 1), (0, 0, 1), (-1, 0, 1), (-1, 0, 0))})
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.loops, (((-1, 0, 0), (-1, 0, 1), O, (0, 0, 1),
                                        (1, 0, 0), (1, 0, 1)),))
        self.assertEqual((found.changed, found.unjudged), ((), ()))

    def test_a_repeater_locked_and_fed_at_once_is_unknown(self):
        """One lever feeds a repeater's input and the diode that locks it:
        which moves first is a matter of delays."""
        cells = _lock_race()
        found = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        repeater_cell = (3, 0, 0)
        self.assertIsInstance(found.states[repeater_cell], Unknown)
        self.assertIn("locks or unlocks as the circuit settles",
                      found.states[repeater_cell].reason)
        self.assertIsInstance(found.states[(4, 0, 0)], Unknown, "the lamp it feeds")
        at_rest = settle(view_of(cells), list(cells))
        self.assertFalse(any(isinstance(each, Unknown) for each in at_rest.states.values()))

    def test_a_lever_on_one_spine_leaves_the_other_alone(self):
        a, a_lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2)])
        b, b_lamps = _spine([("dust", 2), ("inverter",), ("dust", 2)], z=6)
        cells = {**a, **b}
        rest = settle(view_of(cells), list(cells))
        thrown = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        spine_b = [cell for cell in rest.states if cell[2] == 6]
        self.assertEqual({cell: thrown.states[cell] for cell in spine_b},
                         {cell: rest.states[cell] for cell in spine_b})
        self.assertEqual(thrown.outside, ())
        self.assertNotEqual(thrown.states[a_lamps[-1]], rest.states[a_lamps[-1]])

    def test_a_lamp_outside_the_cells_is_named_when_the_lever_lights_it(self):
        cells, lamps = _spine([("dust", 3)])
        inner = [cell for cell in cells if cell != lamps[-1]]
        rest = settle(view_of(cells), inner)
        self.assertEqual(rest.outside, ())
        thrown = settle(view_of(cells), inner, forced={O: _worked_lever()})
        self.assertEqual([fault.cell for fault in thrown.outside], [lamps[-1]])
        self.assertEqual(thrown.outside[0].reason, "would light at its next neighbor update")
        self.assertNotIn(lamps[-1], thrown.states)

    def test_a_lamp_two_off_through_the_block_the_dust_powers_is_named(self):
        """The end dust points into a stone, and the lamp past the stone,
        two cells from the dust and outside the cells settled, lights: what
        a change powers through a block is as near as it gets."""
        lamp = (5, 0, 0)
        cells = floored({O: LEVER_OFF, (1, 0, 0): dust(0), (2, 0, 0): dust(0),
                         (3, 0, 0): dust(0), (4, 0, 0): STONE, lamp: LAMP})
        inner = [cell for cell in cells if cell != lamp]
        self.assertEqual(settle(view_of(cells), inner).outside, ())
        thrown = settle(view_of(cells), inner, forced={O: _worked_lever()})
        self.assertEqual(min(sum(abs(a - b) for a, b in zip(cell, lamp))
                             for cell in thrown.changed), 2, "the nearest change")
        self.assertEqual([fault.cell for fault in thrown.outside], [lamp])
        self.assertEqual(thrown.outside[0].reason, "would light at its next neighbor update")

    def test_a_circuit_longer_than_its_rounds_does_not_settle(self):
        cells, lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2),
                               ("repeater", 1), ("dust", 2)])
        short = settle(view_of(cells), list(cells), forced={O: _worked_lever()}, rounds=1)
        self.assertEqual(short.rounds, 1)
        lamp = short.states[lamps[-1]]
        self.assertIsInstance(lamp, Unknown)
        self.assertTrue(lamp.reason.startswith("does not settle in 1 rounds"))
        full = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        self.assertEqual(full.rounds, 3)
        self.assertIs(_lit(full.states[lamps[-1]]), True)
        # Asked for no round at all, it says whether the cells stand at rest:
        # laid as they settled, they do.
        settled = {**cells, **full.states}
        again = settle(view_of(settled), list(settled), rounds=0)
        self.assertEqual((again.rounds, again.changed), (0, ()))
        self.assertEqual(again.states, full.states)

    def test_a_cell_that_would_break_is_unknown(self):
        cells, lamps = _spine([("dust", 2)])
        del cells[(1, -1, 0)]
        found = settle(view_of(cells), list(cells))
        self.assertIsInstance(found.states[(1, 0, 0)], Unknown)
        self.assertIn("would break at a shape update from down", found.states[(1, 0, 0)].reason)

    def test_what_settle_cannot_settle_it_names(self):
        cells, lamps = _spine([("dust", 2)])
        cells[(0, 0, 3)] = "minecraft:observer[facing=up,powered=false]"
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.unjudged, (Unjudged(
            (0, 0, 3), BlockState.parse("minecraft:observer[facing=up,powered=false]"),
            "no rest rule for an observer before phase 4"),))
        view = view_of({O: STONE}, elsewhere=None)
        found = settle(view, [O, (9, 9, 9)])
        self.assertEqual(found.unjudged, (Unjudged((9, 9, 9), None, view.why((9, 9, 9))),))
        # A cell outside, two or fewer from one that changed, that cannot be
        # read is named too: it might be a lamp the change lights.
        view = view_of(cells, elsewhere=None)
        found = settle(view, list(cells))
        unread = [each.cell for each in found.unjudged if each.block is None]
        self.assertTrue(unread)
        for cell in unread:
            self.assertNotIn(cell, cells)
            self.assertTrue(any(sum(abs(a - b) for a, b in zip(cell, near)) <= 2
                                for near in found.changed), cell)
            self.assertEqual(view.why(cell), next(each.reason for each in found.unjudged
                                                  if each.cell == cell))


class ReachTests(unittest.TestCase):
    """Whether a lever reaches its loads, and the twins that must not."""

    def report(self, stages):
        cells, lamps = _spine(stages)
        trial = Trial("switch", (Driver(O, _worked_lever()),), (lamps[-1],))
        return reach(view_of(cells), list(cells), [trial]), lamps[-1]

    def test_a_lever_dust_repeater_and_lamp_reach(self):
        report, lamp = self.report([("dust", 3), ("repeater", 1), ("dust", 2)])
        self.assertEqual(report.findings, ())
        self.assertEqual(report.reaches, (Reach("switch", O, lamp, True, "dark", "lit"),))
        self.assertEqual(repr(report), "<ReachReport 1 net, 1 load, 0 unreached, "
                         "0 not judged>")

    def test_the_repeater_reversed_reaches_nothing(self):
        """LampSwitch's twin: a repeater facing away from the dust takes no
        input (run: the 1d spec's Appendix A.3, H8)."""
        report, lamp = self.report([("dust", 3), ("reversed",), ("dust", 2)])
        self.assertIsInstance(report, ReachReport)
        self.assertEqual(report.findings, (Finding("unreached", "switch", lamp,
                                                   report.findings[0].reason),))
        self.assertEqual(report.findings[0].reason,
                         f"with the lever at {O} thrown the redstone lamp at {lamp} "
                         f"stays dark, as it is at rest")
        self.assertEqual(str(report.findings[0]),
                         f"net switch: {lamp}: unreached: {report.findings[0].reason}")

    def test_an_inverted_lamp_that_goes_dark_is_reached(self):
        report, lamp = self.report([("dust", 2), ("inverter",), ("dust", 2)])
        self.assertEqual(report.findings, ())
        self.assertEqual(report.reaches[0][3:], (True, "lit", "dark"))

    def test_dust_up_onto_glass_never_comes_back_down(self):
        report, lamp = self.report([("dust", 2), ("climb", "glass"), ("dust", 2)])
        self.assertEqual([each.kind for each in report.findings], ["unreached"])
        report, lamp = self.report([("dust", 2), ("climb", "stone"), ("dust", 2)])
        self.assertEqual(report.findings, ())

    def test_each_kind_of_load_is_read_by_its_own_reading(self):
        """Dust and a repeater read powered or unpowered, a redstone torch
        and a lamp lit or dark, each at rest and with the lever thrown, and
        a load is reached wherever its reading changes."""
        cells, lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2),
                               ("inverter",), ("dust", 1)])
        loads = ((1, 0, 0), (3, 0, 0), (7, 0, 0), (8, 0, 0), lamps[-1])
        trial = Trial("switch", (Driver(O, _worked_lever()),), loads)
        report = reach(view_of(cells), list(cells), [trial])
        self.assertEqual(report.findings, ())
        self.assertEqual([each[2:] for each in report.reaches], [
            ((1, 0, 0), True, "unpowered", "powered"),
            ((3, 0, 0), True, "unpowered", "powered"),
            ((7, 0, 0), True, "lit", "dark"),
            ((8, 0, 0), True, "powered", "unpowered"),
            ((9, 0, 0), True, "lit", "dark")])

    def test_a_hand_throws_a_lever_and_nothing_else(self):
        self.assertEqual(worked("minecraft:lever[face=floor,facing=east,powered=false]"),
                         BlockState.parse("minecraft:lever[face=floor,facing=east,"
                                          "powered=true]"))
        self.assertEqual(worked(_worked_lever()), BlockState.parse(LEVER_OFF))
        for block in ("minecraft:stone_button", "minecraft:stone_pressure_plate", STONE):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    worked(block)
                self.assertIn("only to a lever", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            worked("minecraft:stone_button")
        self.assertIn("a stone button", str(caught.exception))

    def test_the_twin_is_unreached_in_the_writers_form(self):
        """``unreached``: plain triples of world cells, a lever thrown for
        each source, and what cannot be tried named, never dropped."""
        cells, lamps = _spine([("dust", 3), ("reversed",), ("dust", 2)])
        lamp = lamps[-1]
        view = view_of(cells)
        self.assertEqual([(each.kind, each.cell) for each in
                          unreached(view, [("switch", [O], [lamp])], cells=list(cells))],
                         [("unreached", lamp)])
        cells, lamps = _spine([("dust", 3), ("repeater", 1), ("dust", 2)])
        view = view_of(cells)
        self.assertEqual(unreached(view, [("switch", [O], [lamps[-1]])], cells=list(cells)),
                         [])
        # A button can be pressed by no rule here, and dust can be read but
        # stone cannot: each is named, and nothing is dropped.
        button = "minecraft:stone_button[face=floor,facing=north,powered=false]"
        cells = {**cells, (1, 0, 1): STONE, (1, 1, 1): button}
        found = unreached(view_of(cells), [("switch", [O, (1, 1, 1)], [lamps[-1], (1, 0, 1)])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found], [
            ("unjudged", (1, 0, 1)), ("unjudged", (1, 1, 1))])
        self.assertIn("no reading for a stone", found[0].reason)
        self.assertIn("a stone button", found[1].reason)
        # On the twin, the lamp the lever misses is not called unreached
        # while a source that could not be thrown might reach it.
        cells, lamps = _spine([("dust", 3), ("reversed",), ("dust", 2)])
        cells = {**cells, (1, 0, 1): STONE, (1, 1, 1): button}
        found = unreached(view_of(cells), [("switch", [O, (1, 1, 1)], [lamps[-1]])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found], [
            ("unjudged", (1, 1, 1)), ("unjudged", lamps[-1])])
        self.assertIn("could not be thrown here", found[1].reason)
        # With no lever at all, every sink is named and none unreached.
        found = unreached(view_of(cells), [("switch", [(1, 1, 1)], [lamps[-1]])],
                          cells=list(cells))
        self.assertEqual([each.kind for each in found], ["unjudged", "unjudged"])

    def test_the_report_says_what_it_found_and_ends_with_the_sentence(self):
        report, lamp = self.report([("dust", 3), ("reversed",), ("dust", 2)])
        text = report.text().splitlines()
        self.assertEqual(text[0], "1 net, 1 driver, 1 load")
        self.assertIn("1 unreached:", text)
        self.assertIn("0 not judged", text)
        self.assertEqual(text[-1], "This says it sits as written. Nothing here has run it.")
        for line in text + [repr(report)] + [str(each) for each in report.findings]:
            self.assertEqual(barred_words(line), [], line)


class ExampleTests(unittest.TestCase):
    """``examples/redstone_rest.py``, run over a world written to disk."""

    @classmethod
    def setUpClass(cls):
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "examples", "redstone_rest.py")
        spec = importlib.util.spec_from_file_location("redstone_rest_example", path)
        cls.example = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.example)

    def world(self, *, experimental: bool = False) -> str:
        """A powered lever on a stone floor, dust beside it stored at power
        0, and a lamp on its other side: written to disk."""
        folder = tempfile.mkdtemp(prefix="redstone-rest-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        for x in range(4, 7):
            save.set_block(x, 63, 4, STONE)
        save.set_block(4, 64, 4, dust(0, north="none", south="none"))
        save.set_block(5, 64, 4, LEVER_ON)
        save.set_block(6, 64, 4, LAMP)
        if experimental:
            save.level.root["Data"]["enabled_features"] = TagList(
                [TagString("minecraft:vanilla"), TagString("minecraft:redstone_experiments")],
                element_type=TAG_STRING)
        save.save()
        return folder

    def run_example(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.example.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_it_names_what_would_change_and_ends_saying_what_it_is(self):
        code, out, err = self.run_example([self.world(), "--box", "4", "63", "4",
                                           "6", "64", "4"])
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], "minecraft:overworld, the box (4, 63, 4) to (6, 64, 4):")
        self.assertEqual(lines[1], "read 6 cells: 1 dust, 1 lamp, 1 lever; 3 others")
        self.assertIn("(4, 64, 4) minecraft:redstone_wire[east=side,north=none,power=0,"
                      "south=none,west=side]: would become power 15 at its next "
                      "neighbor update (it is 0)", out)
        self.assertIn("(6, 64, 4) minecraft:redstone_lamp[lit=false]: would light at "
                      "its next neighbor update", out)
        self.assertIn("0 not judged", lines)
        self.assertEqual(lines[-1], "This says it sits as written. Nothing here has run it.")
        self.assertEqual(barred_words(out), [])

    def test_the_corners_may_come_either_way_round_and_a_missing_chunk_is_named(self):
        world = self.world()
        code, out, _err = self.run_example([world, "--box", "6", "64", "4", "4", "63", "4"])
        self.assertEqual(code, 0)
        self.assertIn("read 6 cells", out)
        code, out, _err = self.run_example([world, "--box", "15", "64", "0", "16", "64", "0"])
        self.assertEqual(code, 0)
        self.assertIn("(16, 64, 0): not judged: chunk (1, 0) is not generated", out)

    def test_an_experimental_world_is_refused(self):
        code, out, err = self.run_example([self.world(experimental=True), "--box",
                                           "4", "63", "4", "6", "64", "4"])
        self.assertEqual((code, out), (3, ""))
        self.assertIn("redstone_experiments", err)
        self.assertIn("nothing here was judged", err)

    def test_a_world_that_cannot_be_read_is_an_error(self):
        folder = tempfile.mkdtemp(prefix="redstone-rest-empty-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        code, out, err = self.run_example([folder, "--box", "0", "0", "0", "1", "1", "1"])
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("error: "))


class RefusalTests(unittest.TestCase):
    """What the model will not answer, and how it says so."""

    #: A value for every parameter a public function asks for without a
    #: default: a later function with another parameter adds it here.
    ARGUMENTS = {"cell": O, "toward": "north", "side": "north", "cells": [O],
                 "diodes_only": False, "trials": [], "nets": []}

    def test_an_experimental_world_is_refused_by_every_public_function(self):
        view = view_of(floored({O: dust(3)}), flags=EXPERIMENTAL)
        self.assertTrue(view.experimental)
        checked = []
        for name in redstone.__all__:
            function = getattr(redstone, name)
            if not inspect.isfunction(function):
                continue
            parameters = list(inspect.signature(function).parameters.values())
            if not parameters or parameters[0].name != "view":
                continue
            args, kwargs = [], {}
            for parameter in parameters[1:]:
                if parameter.default is not inspect.Parameter.empty:
                    continue
                self.assertIn(parameter.name, self.ARGUMENTS,
                              f"{name} asks for {parameter.name}: give this "
                              f"test a value for it")
                if parameter.kind is inspect.Parameter.KEYWORD_ONLY:
                    kwargs[parameter.name] = self.ARGUMENTS[parameter.name]
                else:
                    args.append(self.ARGUMENTS[parameter.name])
            with self.subTest(function=name):
                with self.assertRaises(Refused) as caught:
                    function(view, *args, **kwargs)
                self.assertIn("redstone_experiments", str(caught.exception))
                self.assertIn("nothing here was judged", str(caught.exception))
            checked.append(name)
        self.assertGreaterEqual(len(checked), 12)

    def test_a_malformed_cell_is_refused_naming_it(self):
        view = view_of({O: dust(3)})
        for cell in ((0, 0), (0, 0, 0.5), "0,0,0", (True, 0, 0)):
            with self.subTest(cell=cell):
                for call in (lambda: signal(view, cell, "up"),
                             lambda: power_into(view, cell),
                             lambda: wire_sides(view, cell),
                             lambda: settle_wires(view, [cell])):
                    with self.assertRaises(NBTError) as caught:
                        call()
                    self.assertIn(repr(cell), str(caught.exception))

    def test_an_unknown_side_is_refused_naming_it(self):
        view = view_of({O: dust(3)})
        for side in ("North", "above", None, 2):
            with self.subTest(side=side):
                with self.assertRaises(NBTError) as caught:
                    emission(view, O, side)
                self.assertIn(repr(side), str(caught.exception))
                with self.assertRaises(NBTError):
                    control_input(view, O, side, diodes_only=False)
        for side in ("up", "down"):
            with self.subTest(side=side):
                with self.assertRaises(NBTError) as caught:
                    wire_side(view, O, side)
                self.assertIn("north, south, west, east", str(caught.exception))

    def test_the_wire_rule_is_asked_of_dust_alone(self):
        view = view_of({O: STONE, (1, 0, 0): dust(2)})
        for call in (wire_sides, incoming_wire, wire_target,
                     lambda v, c: wire_side(v, c, "east")):
            with self.assertRaises(NBTError) as caught:
                call(view, O)
            self.assertIn("minecraft:stone", str(caught.exception))
            self.assertIn("(0, 0, 0)", str(caught.exception))
        # A cell nothing could be read at is unknown, not refused.
        view = view_of({}, elsewhere=None)
        self.assertIsInstance(wire_sides(view, O), Unknown)
        self.assertIsInstance(wire_target(view, O), Unknown)

    def test_each_familys_rule_is_asked_of_its_own_blocks(self):
        view = view_of(floored({O: STONE, (1, 0, 0): LAMP, (2, 0, 0): dust(0)}))
        cases = ((alternate, O, "not a repeater"), (locked, (1, 0, 0), "not a repeater"),
                 (diode_input, (2, 0, 0), "not a repeater"),
                 (prioritized, O, "not a repeater"),
                 (torch_fed, (1, 0, 0), "not a redstone torch"),
                 (survives, O, "not dust, a repeater, a redstone torch, a lamp or a lever"))
        for function, cell, words in cases:
            with self.subTest(function=function.__name__):
                with self.assertRaises(NBTError) as caught:
                    function(view, cell)
                self.assertIn(str(cell), str(caught.exception))
                self.assertIn(str(view.state(cell)), str(caught.exception))
                self.assertIn(words, str(caught.exception))
        # A cell nothing could be read at is unknown, a yes or no where the
        # rule answers one.
        view = view_of({}, elsewhere=None)
        for function in (locked, prioritized, torch_fed, survives):
            answer = function(view, O)
            self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, (O,)))
        for function in (alternate, diode_input):
            self.assertEqual(function(view, O).high, 15)

    def test_a_mix_is_refused_wherever_a_state_is_given(self):
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        with self.assertRaises(TypeError):
            view_of({O: mix})
        with self.assertRaises(TypeError):
            considered(mix)

    def test_cells_must_be_cells(self):
        view = view_of({O: dust(3)})
        for cells in ("0,0,0", 3, [(0, 0)]):
            with self.subTest(cells=cells):
                with self.assertRaises(NBTError):
                    rest_state(view, cells)
        with self.assertRaises(NBTError):
            rest_state(view, [O], intended=[(1, 2)])

    def test_a_forced_cell_is_held_among_the_cells_settled(self):
        cells, lamps = _spine([("dust", 2)])
        view = view_of(cells)
        with self.assertRaises(NBTError) as caught:
            settle(view, [O, (1, 0, 0)], forced={(9, 9, 9): _worked_lever()})
        self.assertIn("(9, 9, 9)", str(caught.exception))
        for rounds in (-1, 1.5, True, "64"):
            with self.subTest(rounds=rounds):
                with self.assertRaises(NBTError):
                    settle(view, list(cells), rounds=rounds)
        with self.assertRaises(NBTError):
            settle(view, list(cells), forced=[O])
        with self.assertRaises(TypeError):
            settle(view, list(cells), forced={O: Mix([(STONE, 1), (GLASS, 1)])})

    def test_a_driver_and_a_load_are_among_the_cells_and_a_load_is_readable(self):
        cells, lamps = _spine([("dust", 2)])
        view = view_of(cells)
        lever = Driver(O, _worked_lever())
        cases = {
            "the driver at (9, 9, 9) is not among the cells":
                [Trial("n", (Driver((9, 9, 9), _worked_lever()),), (lamps[-1],))],
            "the load at (9, 9, 9) is not among the cells":
                [Trial("n", (lever,), ((9, 9, 9),))],
            "no reading for a stone at (0, -1, 0)":
                [Trial("n", (lever,), ((0, -1, 0),))],
            "two nets to try are named 'n'":
                [Trial("n", (lever,), ()), Trial("n", (lever,), ())],
            "is not a net to try": [("n", (lever,))],
            "is not a driver": [("n", (O,), ())],
        }
        for words, trials in cases.items():
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    reach(view, list(cells), trials)
                self.assertIn(words, str(caught.exception))
        for nets, words in (([("n", [(9, 9, 9)], [])], "(9, 9, 9) is not among the cells"),
                            ([("n", [O], [(9, 9, 9)])], "(9, 9, 9) is not among the cells"),
                            ([("n", [O])], "is not a net"),
                            ([("n", [O], [], 3)], "is not a net"),
                            ([("n", [O], []), ("n", [O], [])], "two nets are named 'n'")):
            with self.subTest(nets=nets):
                with self.assertRaises(NBTError) as caught:
                    unreached(view, nets, cells=list(cells))
                self.assertIn(words, str(caught.exception))


class CommittedSampleTests(unittest.TestCase):
    """``fixtures/redstone.json``: the sample ``tools/probe_redstone.py``
    vendored once the model agreed with the game on the whole of its five
    sweeps, held here with no game. What it says it is; every answer of
    every committed case, which the model gives token for token as the game
    gave it; every stratum of each sweep in it, kept by the probe's rule;
    each case made again from its sweep and index; each settle configuration
    settled again from what it was settled from; and its text the probe's
    own composition of it."""

    def assertSameInputs(self, case, again):
        """``again``, a case the probe made, is the committed ``case``: its
        center, cells and questions, a hand case's name and stated answers,
        a settle case's circuit, kind, lever, circuit as written and lamp
        readings."""
        where = f"{case.sweep} {case.index}"
        self.assertIsNotNone(again, f"{where}: the probe makes no such case")
        self.assertEqual((again.sweep, again.index, tuple(again.center)),
                         (case.sweep, case.index, case.center), where)
        _assert_same(self, _ordered_items(again.cells), _ordered_items(case.cells),
                     f"{where}: cells")
        _assert_same(self, again.asks, case.asks, f"{where}: questions")
        self.assertEqual((again.name, again.expect, again.circuit, again.kind,
                          again.driver),
                         (case.name, case.expect, case.circuit, case.kind,
                          case.driver), where)
        for field in ("written", "loads"):
            one, other = getattr(again, field), getattr(case, field)
            if one is None or other is None:
                self.assertIs(one, other, f"{where}: {field}")
            else:
                _assert_same(self, _ordered_items(one), _ordered_items(other),
                             f"{where}: {field}")

    def assertSettled(self, found, start, case, what):
        """``found``, a :func:`settle` from the cells ``start``, names every
        cell's state, finds no loop, nothing outside the cells it settled
        and nothing it could not judge, and comes to ``case``'s cells."""
        unknown = {cell: value for cell, value in found.states.items()
                   if isinstance(value, Unknown)}
        self.assertEqual(unknown, {}, what)
        self.assertEqual((found.loops, found.outside, found.unjudged), ((), (), ()), what)
        _assert_same(self, _ordered_items({**start, **found.states}),
                     _ordered_items(case.cells), what)

    def test_the_memo_is_the_file_and_the_file_the_probes_composition(self):
        """The module reads the fixture once (``_committed``), as the
        suite's other fixture readers read theirs, and what it holds is the
        file as it is now: its text the file's, and the fixture it read back,
        composed again by the probe's own composer, that text line for line
        -- its keys in their order, its state table the cases' own states
        sorted, a case to a line. So the memo stands for the file, and the
        file's form is the tool's: an edit that moves an order, a space or
        a state the cases no longer use parts from it here."""
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            text = handle.read()
        sample = _committed()
        self.assertTrue(text.endswith("\n"))
        _assert_same(self, sample.text.splitlines(), text.splitlines(),
                     "the module's text against the file's")
        _assert_same(self, _probe().compose(sample.document).splitlines(),
                     text.splitlines(), "the fixture composed again, against the file")

    def test_it_names_the_game_it_asked_and_the_stages_that_ran(self):
        """It was asked of the game the generated facts are, and says how:
        the getter stage ran over the grid level -- a ``Level`` that answers
        blocks and nothing else, with no server -- and says so with its why,
        the probe's own words, which name the phase that asks its update
        sweep again inside the test server; the level stage did not run, and
        says what waits for it."""
        document = _committed().document
        probe = _probe()
        self.assertEqual((document.game, document.data_version, document.facts_game),
                         (GAME_VERSION, DATA_VERSION, GAME_VERSION))
        self.assertEqual(sorted(document.stages), ["getter", "level"])
        getter, level = document.stages["getter"], document.stages["level"]
        self.assertEqual(getter, {"ran": True, "level": "grid", "why": probe.GETTER_WHY})
        self.assertEqual(level, {"ran": False, "why": probe.LEVEL_WHY})
        self.assertIn("phase 3", getter["why"])
        self.assertIn("update sweep", getter["why"])
        self.assertIn("phase 3", level["why"])

    def test_the_premises_digest_every_method_the_model_ports(self):
        """``premises`` holds a sha256 of the bytecode of every overload of
        every method the probe names as ported (``PREMISES``), and nothing
        else: what the next run prints as moved, never a gate."""
        premises = _committed().document.premises
        named = {f"{owner}.{method}" for owner, methods in _probe().PREMISES
                 for method in methods}
        self.assertEqual(sorted({key.split("(")[0] for key in premises}), sorted(named))
        for key, found in sorted(premises.items()):
            self.assertRegex(found, r"\A[0-9a-f]{64}\Z", key)

    def test_every_committed_case_answers_as_the_game_did(self):
        """The model's answer to every question of every committed case is
        the game's, token for token, through the one dispatcher the probe
        asked it through (``fixtures.redstone_cases.answers``), each case
        over its own cells with air round them, as the game's grid level
        held it. A failure names the first question that parts, its case and
        the case's cells, and how many more part."""
        parted, first, asked = 0, None, 0
        cases = _committed().document.cases
        for case in cases:
            found = redstone_cases.answers(view_of(case.cells), case.asks, case.center)
            asked += len(case.asks)
            for token, game, model in itertools.zip_longest(case.asks, case.game, found):
                if game != model:
                    parted += 1
                    first = first or (case, token, game, model)
        self.assertEqual(sorted({case.sweep for case in cases}),
                         sorted(redstone_cases.SWEEPS))
        if first is not None:
            case, token, game, model = first
            self.fail(f"{parted} of {asked} answers part from the game's; the first, "
                      f"{token}: the game {game}, the model {model}, in {_shown(case)}")

    def test_every_stratum_of_each_sweep_is_in_the_sample(self):
        """Each sweep records every stratum its whole run had -- a case's
        read off the game's answers (``probe.stratum``), a settle circuit's
        off its stage kinds, its spines and whether a thrown lever left a
        lamp of its own as it was (``probe.settle_features``) -- and the
        committed cases hold every one: no stratum the game was asked about
        is left out of CI. The settle strata are the grammar's whole: every
        stage kind, one spine and two, and a load left unreached."""
        probe = _probe()
        document = _committed().document
        for sweep in ("wire_shape", "signal", "update"):
            recorded = document.sweeps[sweep]["strata"]
            found = {probe.stratum(case, case.game) for case in _sweep(sweep)}
            with self.subTest(sweep=sweep):
                self.assertEqual(len(set(recorded)), len(recorded))
                self.assertEqual(sorted(found), sorted(recorded))
        found = set()
        for cases in _circuits().values():
            found.update(probe.settle_features(cases))
        recorded = document.sweeps["settle"]["strata"]
        self.assertEqual(sorted(found), sorted(recorded))
        self.assertEqual(sorted(recorded), sorted(
            {f"stage {kind}" for kind, _weight in probe.STAGES}
            | {"stage tap", "stage branch", "spines 1", "spines 2", "unreached"}))
        self.assertEqual(document.sweeps["hand"]["strata"], [])

    def test_the_sample_is_each_stratums_first_case_then_index_order(self):
        """The probe keeps the hand sweep whole, and of each drawn sweep the
        lowest-index case of every stratum, then cases in index order up to
        its cap (for settle, whole circuits): so every committed case past
        the unbroken run from index 0 is the first of a stratum no earlier
        committed case holds. Each sweep's record counts what it drew and
        what it kept, and every circuit kept has all its configurations: at
        rest, then each spine's lever thrown and its twin."""
        probe = _probe()
        document = _committed().document
        hand = _sweep("hand")
        self.assertEqual([case.index for case in hand], list(range(len(probe.hand_cases()))))
        record = document.sweeps["hand"]
        self.assertEqual((record["seed"], record["count"], record["sample"]),
                         (None, len(hand), len(hand)))
        for sweep in ("wire_shape", "signal", "update"):
            cases = _sweep(sweep)
            indices = [case.index for case in cases]
            record = document.sweeps[sweep]
            with self.subTest(sweep=sweep):
                self.assertEqual(indices, sorted(set(indices)))
                self.assertEqual(len(cases), probe.CAPS[sweep])
                self.assertEqual((record["seed"], record["count"], record["sample"]),
                                 (probe.SWEEP_IDS[sweep], probe.COUNTS[sweep], len(cases)))
                run = next(n for n in itertools.count() if n not in set(indices))
                earlier = set()
                for case in cases:
                    stratum = probe.stratum(case, case.game)
                    if case.index >= run:
                        self.assertNotIn(stratum, earlier, f"{sweep} {case.index}, past "
                                         f"the run from 0 to {run - 1}")
                    earlier.add(stratum)
        circuits = _circuits()
        record = document.sweeps["settle"]
        self.assertEqual(len(circuits), probe.CAPS["settle"])
        self.assertEqual((record["seed"], record["count"], record["sample"]),
                         (probe.SWEEP_IDS["settle"], probe.COUNTS["settle"], len(circuits)))
        self.assertGreaterEqual(record["configurations"], len(_sweep("settle")))
        run = next(n for n in itertools.count() if n not in circuits)
        earlier = set()
        for number, cases in circuits.items():
            features = set(probe.settle_features(cases))
            if number >= run:
                self.assertTrue(features - earlier, f"circuit {number}, past the run "
                                f"from 0 to {run - 1}, holds no feature of its own")
            earlier |= features
            first = probe.SETTLE_SLOTS * number
            expected = [(first, "rest")]
            for spine in range(len(probe.circuit(number).spines)):
                expected += [(first + 1 + 2 * spine, "worked"), (first + 2 + 2 * spine, "twin")]
            self.assertEqual([(case.index, case.kind) for case in cases], expected,
                             f"circuit {number}")

    def test_each_committed_case_is_made_again_from_its_sweep_and_index(self):
        """Each committed case's inputs come out of the probe again from its
        sweep, its index and the pools the fixture stores (a settle case's
        from its circuit, ``index // 5``, the model settling it as it did),
        and the pools stored are the pools the probe draws from the
        generated facts today: so the sample is the sweeps' own, case for
        case, and a case edited in the fixture, or a draw moved in the
        probe, fails here by name."""
        probe = _probe()
        document = _committed().document
        stored, drawn = document.pools, probe.pools_json(probe.make_pools())
        self.assertEqual(sorted(stored), sorted(drawn))
        self.assertEqual(sorted(stored["footing"]), sorted(drawn["footing"]))
        for name, one, other in (("side", stored["side"], drawn["side"]),
                                 ("signal", stored["signal"], drawn["signal"]),
                                 *((f"{kind} footing", stored["footing"][kind],
                                    drawn["footing"][kind]) for kind in sorted(drawn["footing"]))):
            _assert_same(self, one, other, f"the {name} pool stored, against today's")
        pools = probe.pools_from_json(stored)
        for case in document.cases:
            if case.sweep != "settle":
                self.assertSameInputs(case, probe.case(case.sweep, case.index, pools))
        for number, cases in _circuits().items():
            made = {each.index: each for each in probe.settle_cases(number)}
            self.assertEqual(sorted(made), [case.index for case in cases], f"circuit {number}")
            for case in cases:
                self.assertSameInputs(case, made[case.index])

    def test_the_hand_sweep_committed_whole_is_its_own_digests(self):
        """The hand sweep is committed whole, so its record's digests -- of
        every case's inputs, and of every answer as the probe took it from
        the game -- are taken again over the committed cases: a hand case or
        a game answer edited in the fixture parts from them."""
        hand = sorted(_sweep("hand"), key=lambda case: case.index)
        record = _committed().document.sweeps["hand"]
        self.assertEqual(redstone_cases.digest(
            redstone_cases.inputs_line(case.sweep, case.index, case.center, case.cells,
                                       case.asks) for case in hand), record["inputs"])
        self.assertEqual(redstone_cases.digest(
            redstone_cases.answers_line(case.sweep, case.index, case.game)
            for case in hand), record["answers"])

    def test_a_circuit_as_written_settles_to_its_committed_rest(self):
        """``settle`` over each circuit as the grammar wrote it, every cell
        of it settled, comes to the configuration the game found at rest."""
        for number, cases in _circuits().items():
            rest = cases[0]
            self.assertEqual(rest.kind, "rest", f"circuit {number}")
            found = settle(view_of(rest.written), sorted(rest.written))
            self.assertSettled(found, rest.written, rest, f"circuit {number} at rest")

    def test_a_thrown_lever_settles_to_its_committed_configuration(self):
        """``settle`` from the rest configuration with a spine's lever forced
        thrown comes to the configuration the game found at rest with it
        thrown."""
        thrown = 0
        for number, cases in _circuits().items():
            rest = cases[0]
            for case in cases:
                if case.kind != "worked":
                    continue
                lever = rest.cells[case.driver]
                self.assertEqual(_family(lever), "lever")
                self.assertEqual(case.cells[case.driver], worked(lever))
                found = settle(view_of(rest.cells), sorted(rest.cells),
                               forced={case.driver: worked(lever)})
                self.assertSettled(found, rest.cells, case, f"circuit {number}, the "
                                   f"lever at {case.driver} thrown")
                thrown += 1
        self.assertGreater(thrown, len(_circuits()))

    def test_a_twin_is_its_thrown_configuration_with_the_end_lamp_flipped(self):
        """Each twin is the configuration before it -- its lever thrown --
        with that spine's end lamp alone flipped, its readings with it, and
        ``rest_state`` names that lamp and nothing else, where over the
        thrown configuration it names nothing."""
        probe = _probe()
        twins = 0
        for number, cases in _circuits().items():
            spines = probe.circuit(number).spines
            by_index = {case.index: case for case in cases}
            for case in cases:
                if case.kind != "twin":
                    continue
                active = by_index[case.index - 1]
                self.assertEqual((active.kind, active.driver), ("worked", case.driver))
                lamp = next(spine.end for spine in spines if spine.lever == case.driver)
                where = f"circuit {number}, the lever at {case.driver} thrown"
                self.assertEqual(_parted(case.cells, active.cells), [lamp], where)
                was = active.cells[lamp]
                self.assertEqual(case.cells[lamp], was.with_properties(lit=_text(not _lit(was))),
                                 where)
                self.assertEqual(_parted(case.loads, active.loads), [lamp], where)
                faults = rest_state(view_of(case.cells)).faults
                self.assertEqual([(fault.cell, fault.props) for fault in faults],
                                 [(lamp, ("lit",))], where)
                self.assertEqual(rest_state(view_of(active.cells)).faults, (), where)
                twins += 1
        self.assertEqual(twins, sum(case.kind == "worked" for case in _sweep("settle")))

    def test_the_game_found_each_configuration_at_rest_and_each_twins_lamp_not(self):
        """What the probe required of the game beyond agreeing with the
        model, as the committed answers keep it: every cell of the five
        families asked of, and in a rest or thrown configuration every one
        at rest (each shape update ``same``, the neighbor update ``none``);
        in a twin every one but its flipped lamp, which is not -- or the
        twin would show nothing."""
        for number, cases in _circuits().items():
            by_index = {case.index: case for case in cases}
            for case in cases:
                where = f"circuit {number} ({case.kind}, index {case.index})"
                asked = {_asked_at(token, case.center) for token in case.asks}
                self.assertEqual(sorted(asked), sorted(cell for cell, state in case.cells.items()
                                                       if _family(state) is not None), where)
                restless = sorted({_asked_at(token, case.center)
                                   for token, said in zip(case.asks, case.game)
                                   if not _said_at_rest(token, said)})
                if case.kind == "twin":
                    self.assertEqual(restless, _parted(case.cells,
                                                       by_index[case.index - 1].cells), where)
                else:
                    self.assertEqual(restless, [], where)


class HandTests(unittest.TestCase):
    """The hand cases (the 1d spec, 6.4) as the game answered them in the
    committed sample, one test a case, named for it. Each says in words the
    cells that make the case (``holds``), what the game answered there and
    the model answers through the probe's dispatcher, the value written out
    (``says``), and each twin as the case with the cells it names changed
    (``twin``), answering the other way. The last test holds the class to
    the fixture: every hand case named here, every answer a person stated
    for one written out."""

    #: The floor lever the hand cases throw.
    THROWN = "minecraft:lever[face=floor,facing=east,powered=true]"
    #: A thrown lever hung on the block west of it.
    HUNG = "minecraft:lever[face=wall,facing=east,powered=true]"
    HOPPER = "minecraft:hopper[enabled=true,facing=down]"
    BOTTOM_SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
    TOP_SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
    TRAPDOOR = ("minecraft:oak_trapdoor[facing=north,half=bottom,open=false,"
                "powered=false,waterlogged=false]")

    def case(self, name):
        """The committed hand case called ``name``."""
        for case in _sweep("hand"):
            if case.name == name:
                return case
        self.fail(f"no committed hand case is called {name}")

    def holds(self, name, cells):
        """The committed case ``name`` holds each of ``cells`` as the game
        loads it, air meaning that nothing is listed there."""
        found = self.case(name).cells
        for cell, text in cells.items():
            state = loads_as(text)
            if state.name in AIR_BLOCKS:
                self.assertNotIn(cell, found, f"{name}: {cell}")
            else:
                self.assertEqual(found.get(cell), state, f"{name}: {cell}")

    def twin(self, name, of, changed):
        """The committed case ``name`` is the case ``of`` with ``changed``
        laid over it, and nothing else (air: the cell left empty)."""
        laid = dict(self.case(of).cells)
        for cell, text in changed.items():
            state = loads_as(text)
            if state.name in AIR_BLOCKS:
                laid.pop(cell, None)
            else:
                laid[cell] = state
        _assert_same(self, _ordered_items(self.case(name).cells), _ordered_items(laid),
                     f"{name}, against {of} changed at {sorted(changed)}")

    def says(self, name, token, value):
        """In the committed case ``name`` the game answered ``token`` with
        ``value``, a person's statement of it (``expect``) where there is
        one says the same, and the model answers ``value`` over the case's
        cells."""
        case = self.case(name)
        self.assertIn(token, case.asks, f"{name} does not ask {token}")
        self.assertEqual(case.game[case.asks.index(token)], value, f"the game: {name}, {token}")
        if token in case.expect:
            self.assertEqual(case.expect[token], value, f"the statement: {name}, {token}")
        self.assertEqual(redstone_cases.answer(view_of(case.cells), token, case.center),
                         value, f"the model: {name}, {token}")

    def test_dot_gives_nothing_sideways(self):
        """A dot gives its power to the block under it and nothing beside it
        or over it; a cross gives it beside it too. (``own:<d>`` is what the
        block gives the cell on the side opposite ``d``.)"""
        self.holds("dot_gives_nothing_sideways",
                   {(0, -1, 0): STONE, O: dot(15), (1, 0, 0): GLASS})
        self.says("dot_gives_nothing_sideways", "own:west", "0")
        self.says("dot_gives_nothing_sideways", "own:up", "15")
        self.says("dot_gives_nothing_sideways", "own:down", "0")
        self.twin("cross_gives_sideways", "dot_gives_nothing_sideways", {O: dust(15)})
        self.says("cross_gives_sideways", "own:west", "15")
        self.says("cross_gives_sideways", "own:up", "15")
        self.says("cross_gives_sideways", "own:down", "0")

    def test_dust_powers_the_block_under_it(self):
        """Dust powers the block it stands on strongly, and the block a lamp
        beside it; glass under the dust passes nothing on."""
        self.holds("dust_powers_the_block_under_it",
                   {O: STONE, (0, 1, 0): dust(15), (1, 0, 0): LAMP, (1, -1, 0): STONE})
        self.says("dust_powers_the_block_under_it", "has@1,0,0", "1")
        self.twin("dust_on_glass_powers_nothing_beside_it", "dust_powers_the_block_under_it",
                  {O: GLASS})
        self.says("dust_on_glass_powers_nothing_beside_it", "has@1,0,0", "0")

    def test_dust_powers_the_block_it_points_into(self):
        """A line of dust from a thrown lever points into a stone block and
        powers it, and the block the lamp past it; with dust beside its last
        cell on both sides, that cell points ahead no longer."""
        self.holds("dust_powers_the_block_it_points_into", {
            (-3, 0, 0): self.THROWN, (-2, 0, 0): dust(15, north="none", south="none"),
            (-1, 0, 0): dust(14, north="none", south="none"), O: STONE, (1, 0, 0): LAMP})
        self.says("dust_powers_the_block_it_points_into", "has@1,0,0", "1")
        self.twin("dust_that_turns_aside_powers_nothing_ahead",
                  "dust_powers_the_block_it_points_into",
                  {(-1, 0, 1): dust(14), (-1, 0, -1): dust(14), (-1, -1, 1): STONE,
                   (-1, -1, -1): STONE})
        self.says("dust_that_turns_aside_powers_nothing_ahead", "has@1,0,0", "0")

    def test_dust_climbs_onto_glass(self):
        """Dust reaches the dust on the glass block beside it, one less; the
        dust on the glass does not come down to it, and off stone it does."""
        self.holds("dust_climbs_onto_glass",
                   {(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS, (1, 1, 0): dust(0)})
        self.says("dust_climbs_onto_glass", "incoming@1,1,0", "14")
        self.twin("dust_does_not_come_down_off_glass", "dust_climbs_onto_glass",
                  {O: dust(0), (1, 1, 0): dust(15)})
        self.says("dust_does_not_come_down_off_glass", "incoming@0,0,0", "0")
        self.twin("dust_comes_down_off_stone", "dust_does_not_come_down_off_glass",
                  {(1, 0, 0): STONE})
        self.says("dust_comes_down_off_stone", "incoming@0,0,0", "14")

    def test_a_conductor_over_the_dust_cuts_the_climb(self):
        """A block that conducts, over the low dust, cuts the step down off
        the stone: 0, where without it the dust comes down at 14."""
        self.twin("a_conductor_over_the_dust_cuts_the_climb", "dust_comes_down_off_stone",
                  {(0, 1, 0): STONE})
        self.says("a_conductor_over_the_dust_cuts_the_climb", "incoming@0,0,0", "0")
        self.says("dust_comes_down_off_stone", "incoming@0,0,0", "14")

    def test_a_conductor_hides_dust_from_dust(self):
        """Dust past a stone block that dust powers reads 15 off the block
        (``best``), but the wire's own read (``block``) lowers dust's signal
        while it asks, so the block gives it nothing and its target is 0; a
        powered repeater in the stone's place gives it 15."""
        self.holds("a_conductor_hides_dust_from_dust",
                   {(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        self.says("a_conductor_hides_dust_from_dust", "block@1,0,0", "0")
        self.says("a_conductor_hides_dust_from_dust", "best@1,0,0", "15")
        self.says("a_conductor_hides_dust_from_dust", "target@1,0,0", "0")
        self.twin("a_repeater_passes_what_dust_cannot", "a_conductor_hides_dust_from_dust",
                  {O: repeater("west", powered=True)})
        self.says("a_repeater_passes_what_dust_cannot", "block@1,0,0", "15")
        self.says("a_repeater_passes_what_dust_cannot", "best@1,0,0", "15")
        self.says("a_repeater_passes_what_dust_cannot", "target@1,0,0", "15")

    def test_a_torch_on_a_strongly_powered_block_goes_dark(self):
        """A thrown lever hung on a torch's stone powers it strongly: the
        torch is fed, and goes dark two ticks after its next neighbor update;
        hung on glass, which no lever powers, it leaves the torch lit."""
        self.holds("a_torch_on_a_strongly_powered_block_goes_dark",
                   {O: STONE, (0, 1, 0): TORCH, (1, 0, 0): self.HUNG})
        self.says("a_torch_on_a_strongly_powered_block_goes_dark", "fed@0,1,0", "1")
        self.says("a_torch_on_a_strongly_powered_block_goes_dark", "neighbor@0,1,0",
                  "tick:2:NORMAL")
        self.twin("a_torch_on_glass_stays_lit", "a_torch_on_a_strongly_powered_block_goes_dark",
                  {O: GLASS})
        self.says("a_torch_on_glass_stays_lit", "fed@0,1,0", "0")
        self.says("a_torch_on_glass_stays_lit", "neighbor@0,1,0", "none")

    def test_a_repeater_takes_its_input_at_its_facing(self):
        """A repeater facing west takes the dust west of it, 15, and turns on
        two ticks after its next neighbor update, at the priority ``HIGH``;
        facing east it takes nothing and stays as it is."""
        self.holds("a_repeater_takes_its_input_at_its_facing", {
            (-2, 0, 0): self.THROWN, (-1, 0, 0): dust(15, north="none", south="none"),
            O: repeater("west")})
        self.says("a_repeater_takes_its_input_at_its_facing", "input", "15")
        self.says("a_repeater_takes_its_input_at_its_facing", "neighbor", "tick:2:HIGH")
        self.twin("a_repeater_facing_away_takes_nothing",
                  "a_repeater_takes_its_input_at_its_facing", {O: repeater("east")})
        self.says("a_repeater_facing_away_takes_nothing", "input", "0")
        self.says("a_repeater_facing_away_takes_nothing", "neighbor", "none")

    def test_a_powered_diode_beside_locks_a_repeater(self):
        """A powered repeater pointing into a repeater's side locks it, and a
        shape update from that side writes the lock; powered dust there locks
        nothing, a repeater's side reading diodes alone."""
        self.holds("a_powered_diode_beside_locks_a_repeater",
                   {O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        self.says("a_powered_diode_beside_locks_a_repeater", "locked", "1")
        self.says("a_powered_diode_beside_locks_a_repeater", "shape:east",
                  "minecraft:repeater[delay=1,facing=north,locked=true,powered=false]")
        self.twin("powered_dust_beside_does_not_lock", "a_powered_diode_beside_locks_a_repeater",
                  {(1, 0, 0): dust(15)})
        self.says("powered_dust_beside_does_not_lock", "locked", "0")
        self.says("powered_dust_beside_does_not_lock", "shape:east", "same")

    def test_a_locked_repeater_holds_either_way(self):
        """A repeater locked by a powered repeater at its side holds:
        powered with nothing at its input, or unpowered with a thrown lever
        feeding it, its neighbor update does nothing."""
        self.holds("a_locked_repeater_holds_either_way", {
            O: repeater("north", locked=True, powered=True),
            (1, 0, 0): repeater("east", powered=True)})
        self.says("a_locked_repeater_holds_either_way", "neighbor", "none")
        self.twin("a_locked_repeater_holds_unpowered", "a_locked_repeater_holds_either_way",
                  {O: repeater("north", locked=True), (0, 0, -1): self.THROWN})
        self.says("a_locked_repeater_holds_unpowered", "neighbor", "none")

    def test_a_lamp_lights_at_once(self):
        """A lamp a thrown lever powers lights at its next neighbor update; a
        lit lamp whose lever is off goes dark four ticks after it."""
        self.holds("a_lamp_lights_at_once", {O: LAMP, (1, 0, 0): self.THROWN})
        self.says("a_lamp_lights_at_once", "neighbor", "set:minecraft:redstone_lamp[lit=true]")
        self.twin("a_lamp_goes_dark_after_4", "a_lamp_lights_at_once",
                  {O: LAMP_LIT, (1, 0, 0): LEVER_OFF})
        self.says("a_lamp_goes_dark_after_4", "neighbor", "tick:4:NORMAL")

    def test_block_power_15_needs_no_dust(self):
        """Dust beside a block of redstone takes 15 from the block itself,
        not 14 from the dust at 15 on its other side."""
        self.holds("block_power_15_needs_no_dust",
                   {O: dust(3), (1, 0, 0): BLOCK, (-1, 0, 0): dust(15)})
        self.says("block_power_15_needs_no_dust", "target", "15")
        self.says("block_power_15_needs_no_dust", "block", "15")

    def test_a_lever_strongly_powers_what_it_hangs_on(self):
        """A thrown lever powers the block it hangs on strongly, and the
        block a lamp beside it; hung on another block beside the stone, it
        gives the stone weak power, which no block hands on."""
        self.holds("a_lever_strongly_powers_what_it_hangs_on",
                   {O: STONE, (1, 0, 0): self.HUNG, (-1, 0, 0): LAMP})
        self.says("a_lever_strongly_powers_what_it_hangs_on", "has@-1,0,0", "1")
        self.twin("a_lever_beside_a_block_powers_it_weakly",
                  "a_lever_strongly_powers_what_it_hangs_on",
                  {(1, 0, 0): "minecraft:lever[face=wall,facing=north,powered=true]",
                   (1, 0, 1): STONE})
        self.says("a_lever_beside_a_block_powers_it_weakly", "has@-1,0,0", "0")

    def test_dust_climbs_a_trapdoor_side_on(self):
        """Dust beside a closed bottom trapdoor with dust on it joins that
        dust to the side, the trapdoor showing it no full face; glass shows
        one, and the dust climbs it; a block that conducts over the low dust
        cuts the join off."""
        self.holds("dust_climbs_a_trapdoor_side_on", {
            (0, -1, 0): STONE, O: dust(0), (1, 0, 0): self.TRAPDOOR, (1, 1, 0): dust(0)})
        self.says("dust_climbs_a_trapdoor_side_on", "side:east", "side")
        self.twin("dust_climbs_glass_up", "dust_climbs_a_trapdoor_side_on", {(1, 0, 0): GLASS})
        self.says("dust_climbs_glass_up", "side:east", "up")
        self.twin("a_conductor_over_the_dust_stops_the_trapdoor_climb",
                  "dust_climbs_a_trapdoor_side_on", {(0, 1, 0): STONE})
        self.says("a_conductor_over_the_dust_stops_the_trapdoor_climb", "side:east", "none")

    def test_dust_stands_on_a_hopper(self):
        """Dust stands on a hopper, and rests; on a bottom slab it cannot,
        and a shape update from below or its neighbor update takes it."""
        self.holds("dust_stands_on_a_hopper", {(0, -1, 0): self.HOPPER, O: dust(0)})
        self.says("dust_stands_on_a_hopper", "survives", "1")
        self.says("dust_stands_on_a_hopper", "shape:down", "same")
        self.says("dust_stands_on_a_hopper", "neighbor", "none")
        self.twin("dust_falls_off_a_bottom_slab", "dust_stands_on_a_hopper",
                  {(0, -1, 0): self.BOTTOM_SLAB})
        self.says("dust_falls_off_a_bottom_slab", "survives", "0")
        self.says("dust_falls_off_a_bottom_slab", "shape:down", "air")
        self.says("dust_falls_off_a_bottom_slab", "neighbor", "remove")

    def test_a_torch_whose_dust_returns_to_its_block_never_rests(self):
        """A wall torch whose dust runs round back into the block it hangs
        on has no rest: lit, the block is powered and the torch would go
        dark, and dark, nothing powers it and it would light, two ticks
        after its next neighbor update either way. ``settle`` finds the
        loop and names no state for it (the model's alone: the game was
        asked one update)."""
        loop = ((2, 0, 0), (2, 0, 1), (2, 0, 2), (1, 0, 2), (0, 0, 2), (0, 0, 1))
        self.holds("a_torch_whose_dust_returns_to_its_block_never_rests", {
            O: STONE, (1, 0, 0): WALL_TORCH_EAST,
            **{cell: dust(power) for cell, power in zip(loop, range(15, 9, -1))}})
        self.says("a_torch_whose_dust_returns_to_its_block_never_rests", "neighbor@1,0,0",
                  "tick:2:NORMAL")
        self.twin("the_torch_loop_unlit_has_no_rest",
                  "a_torch_whose_dust_returns_to_its_block_never_rests", {
                      (1, 0, 0): "minecraft:redstone_wall_torch[facing=east,lit=false]",
                      **{cell: dust(0) for cell in loop}})
        self.says("the_torch_loop_unlit_has_no_rest", "neighbor@1,0,0", "tick:2:NORMAL")
        for name in ("a_torch_whose_dust_returns_to_its_block_never_rests",
                     "the_torch_loop_unlit_has_no_rest"):
            cells = self.case(name).cells
            settled = settle(view_of(cells), sorted(cells))
            with self.subTest(case=name):
                self.assertIsInstance(settled.states[(1, 0, 0)], Unknown)
                self.assertEqual(settled.loops, (tuple(sorted(((1, 0, 0),) + loop)),))

    def test_a_lever_without_its_wall_breaks(self):
        """A wall lever with nothing behind it breaks at a shape update from
        that side; on stone it stays."""
        self.holds("a_lever_without_its_wall_breaks",
                   {O: AIR, (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=false]"})
        self.says("a_lever_without_its_wall_breaks", "shape:west@1,0,0", "air")
        self.twin("a_lever_on_its_wall_stays", "a_lever_without_its_wall_breaks", {O: STONE})
        self.says("a_lever_on_its_wall_stays", "shape:west@1,0,0", "same")

    def test_a_repeater_stands_on_glass(self):
        """A repeater stands on glass, whose top is rigid; a bottom slab's
        top is not, and a repeater there does not."""
        self.holds("a_repeater_stands_on_glass", {(0, -1, 0): GLASS, O: repeater("north")})
        self.says("a_repeater_stands_on_glass", "survives", "1")
        self.twin("a_repeater_falls_off_a_bottom_slab", "a_repeater_stands_on_glass",
                  {(0, -1, 0): self.BOTTOM_SLAB})
        self.says("a_repeater_falls_off_a_bottom_slab", "survives", "0")

    def test_a_torch_does_not_stand_on_a_hopper(self):
        """A torch needs the middle of the top under it: a hopper's is open,
        and a shape update from below takes the torch; a top slab's is
        whole, and it stands."""
        self.holds("a_torch_does_not_stand_on_a_hopper", {(0, -1, 0): self.HOPPER, O: TORCH})
        self.says("a_torch_does_not_stand_on_a_hopper", "survives", "0")
        self.says("a_torch_does_not_stand_on_a_hopper", "shape:down", "air")
        self.twin("a_torch_stands_on_a_top_slab", "a_torch_does_not_stand_on_a_hopper",
                  {(0, -1, 0): self.TOP_SLAB})
        self.says("a_torch_stands_on_a_top_slab", "survives", "1")
        self.says("a_torch_stands_on_a_top_slab", "shape:down", "same")

    def test_a_dot_with_nothing_round_it_rests(self):
        """A dot on stone with nothing round it rests: no shape update
        changes it and its neighbor update does nothing. Beside a thrown
        lever it would become a line toward the lever at a shape update from
        over it or from the lever's side, and take 15 at its neighbor update,
        a dot as stored still."""
        self.holds("a_dot_with_nothing_round_it_rests", {(0, -1, 0): STONE, O: dot(0)})
        self.says("a_dot_with_nothing_round_it_rests", "shape:down", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:up", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:north", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:south", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:west", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:east", "same")
        self.says("a_dot_with_nothing_round_it_rests", "neighbor", "none")
        self.twin("a_dot_beside_a_lever_becomes_a_line", "a_dot_with_nothing_round_it_rests",
                  {(1, 0, 0): self.THROWN, (1, -1, 0): STONE})
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:down", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:up",
                  "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:north", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:south", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:west", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:east",
                  "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]")
        self.says("a_dot_beside_a_lever_becomes_a_line", "neighbor",
                  "set:minecraft:redstone_wire[east=none,north=none,power=15,south=none,"
                  "west=none]")

    def test_every_hand_case_is_held_here_in_words(self):
        """The class against the fixture: every committed hand case is named
        by a test here, every question one asks is asserted with the game's
        answer written out, every answer a person stated among them, and
        every test is named for a committed case, once."""
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        body = next(node for node in tree.body
                    if isinstance(node, ast.ClassDef) and node.name == "HandTests")
        named, said = set(), set()
        for node in ast.walk(body):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
                    and node.func.attr in ("holds", "twin", "says")):
                continue
            written = [arg.value if isinstance(arg, ast.Constant) else None
                       for arg in node.args]
            named.update(written[:2] if node.func.attr == "twin" else written[:1])
            if node.func.attr == "says":
                said.add(tuple(written))
        self.assertNotIn(None, named, "a case named by its name written out")
        self.assertEqual([each for each in said if None in each], [],
                         "a question and its answer written out")
        cases = {case.name: case for case in _sweep("hand")}
        self.assertEqual(sorted(named), sorted(cases))
        answered = sorted((name, token, game) for name, case in cases.items()
                          for token, game in zip(case.asks, case.game))
        self.assertEqual([each for each in answered if each not in said], [])
        self.assertEqual(sorted(each for each in said if each not in answered), [])
        stated = sorted((name, token, value) for name, case in cases.items()
                        for token, value in case.expect.items())
        self.assertEqual([each for each in stated if each not in said], [])
        tests = [node.name[len("test_"):] for node in body.body
                 if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
                 and node.name != "test_every_hand_case_is_held_here_in_words"]
        self.assertEqual([name for name in tests if name not in cases], [])
        self.assertEqual(len(tests), len(set(tests)))


class PerturbationTests(unittest.TestCase):
    """The rest rule from the other side, over the committed sample (the 1d
    spec, 7.1 and 7.4): what the game found at rest stops being at rest
    once the one play property its family's rule constrains is moved, and
    the update that would follow puts it back. So the model's agreement with
    the game over the sample is not a model that finds everything at rest."""

    def test_an_update_case_at_rest_is_not_once_its_play_property_moves(self):
        """Each committed update case the game found at rest: a dust's power
        moved by one, a repeater's lock or a torch's or a lamp's light
        flipped, and ``next_update`` is no longer at rest, coming back to
        the state committed. A lever's ``powered`` is free -- no rule of a
        lever reads it -- so a lever thrown is at rest still, and is left
        out of what is moved."""
        moved, free = {}, 0
        for case in _sweep("update"):
            if not all(_said_at_rest(token, said) for token, said in zip(case.asks, case.game)
                       if token.startswith(("shape:", "neighbor"))):
                continue
            state = case.cells[case.center]
            family = _family(state)
            view = view_of(case.cells)
            found = next_update(view, case.center)
            with self.subTest(case=case.index):
                self.assertTrue(isinstance(found, Update) and found.at_rest, _shown(case))
                if family == "lever":
                    self.assertTrue(next_update(view.with_cells({case.center: worked(state)}),
                                                case.center).at_rest, _shown(case))
                    free += 1
                    continue
                changed = _moved(state)
                found = next_update(view.with_cells({case.center: changed}), case.center)
                self.assertIsInstance(found, Update, _shown(case))
                self.assertFalse(found.at_rest, f"{changed}, in {_shown(case)}")
                self.assertEqual(found.after, state, _shown(case))
                moved[family] = moved.get(family, 0) + 1
        self.assertLessEqual({"repeater", "torch", "wall torch", "lamp"}, set(moved))
        self.assertGreater(free, 0)

    def test_a_lamp_flipped_in_a_settled_circuit_is_the_one_cell_that_would_change(self):
        """In every rest configuration, each lamp lit where it was dark or
        dark where it was lit: ``rest_state`` names that lamp, its light,
        and nothing else, since a lamp gives no signal for anything to
        read."""
        flipped = 0
        for number, cases in _circuits().items():
            rest = cases[0]
            view = view_of(rest.cells)
            for cell, state in _ordered_items(rest.cells):
                if _family(state) != "lamp":
                    continue
                report = rest_state(view.with_cells({cell: _moved(state)}))
                self.assertEqual([(fault.cell, fault.props) for fault in report.faults],
                                 [(cell, ("lit",))], f"circuit {number}, the lamp at {cell}")
                flipped += 1
        self.assertGreaterEqual(flipped, len(_circuits()))

    def test_a_torch_flipped_in_a_settled_circuit_is_among_what_would_change(self):
        """In every rest configuration, each torch flipped: ``rest_state``
        names it among what would change -- what reads it may be named too,
        since a torch gives a signal."""
        flipped = 0
        for number, cases in _circuits().items():
            rest = cases[0]
            view = view_of(rest.cells)
            for cell, state in _ordered_items(rest.cells):
                if _family(state) not in ("torch", "wall torch"):
                    continue
                report = rest_state(view.with_cells({cell: _moved(state)}))
                self.assertIn(cell, [fault.cell for fault in report.faults],
                              f"circuit {number}, the torch at {cell}")
                flipped += 1
        self.assertGreater(flipped, 0)

    def test_every_play_property_of_a_settled_configuration_is_held(self):
        """Every dust, repeater, torch and lamp of every rest and thrown
        configuration, each alone: a dust's power moved by one, a repeater's
        lock, a torch's or a lamp's light flipped, and its next update is no
        longer at rest and puts it back as it was settled -- the dust above
        all, which the update sweep seldom finds at rest."""
        moved = {}
        for number, cases in _circuits().items():
            for case in cases:
                if case.kind == "twin":
                    continue
                view = view_of(case.cells)
                for cell, state in _ordered_items(case.cells):
                    family = _family(state)
                    if family in (None, "lever"):
                        continue
                    found = next_update(view.with_cells({cell: _moved(state)}), cell)
                    where = f"circuit {number} ({case.kind}), {state} at {cell}"
                    self.assertIsInstance(found, Update, where)
                    self.assertFalse(found.at_rest, where)
                    self.assertEqual(found.after, state, where)
                    moved[family] = moved.get(family, 0) + 1
        self.assertGreater(moved.get("dust", 0), 100)
        self.assertLessEqual({"dust", "repeater", "wall torch", "lamp"}, set(moved))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


class _Sample(NamedTuple):
    """``fixtures/redstone.json`` as this module reads it: its text, and the
    fixture read back (``fixtures.redstone_cases.read_redstone``)."""

    text: str
    document: redstone_cases.Redstone


@functools.lru_cache(maxsize=None)
def _committed() -> _Sample:
    """The committed sample, read once for the module, as the suite's other
    fixture readers read theirs (``CommittedSampleTests`` holds it to the
    file read afresh). A test reads what it holds and changes none of it: a
    case's cells are copied, or laid over by ``with_cells``, before anything
    is changed."""
    with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
        text = handle.read()
    return _Sample(text, redstone_cases.read_redstone(text=text))


def _sweep(name: str) -> tuple:
    """The committed cases of one sweep, in the fixture's order."""
    return tuple(case for case in _committed().document.cases if case.sweep == name)


def _circuits() -> dict:
    """The committed settle cases by circuit, in circuit order, each
    circuit's in index order: its rest case first."""
    found: dict = {}
    for case in _sweep("settle"):
        found.setdefault(case.circuit, []).append(case)
    return {number: sorted(found[number], key=lambda case: case.index)
            for number in sorted(found)}


def _ordered_items(cells: dict) -> list:
    """A mapping keyed by cell, as ``(cell, value)`` pairs in ``(y, z, x)``
    order."""
    return sorted(cells.items(), key=lambda item: (item[0][1], item[0][2], item[0][0]))


def _shown(case) -> str:
    """A committed case in a failure message: which it is, and its cells."""
    named = f" ({case.name})" if case.name else ""
    cells = ", ".join(f"{cell} {state}" for cell, state in _ordered_items(case.cells))
    return f"{case.sweep} {case.index}{named}: {cells}"


def _assert_same(test, first, second, what: str) -> None:
    """``first`` and ``second`` item for item, or ``test`` fails naming the
    first item they part at: ``assertEqual`` on two long sequences that
    differ spends its time on a diff that names nothing."""
    end = object()
    for index, (one, other) in enumerate(itertools.zip_longest(first, second,
                                                               fillvalue=end)):
        if one != other:
            test.fail(f"{what}: they part at item {index}: "
                      f"{'nothing' if one is end else repr(one)} against "
                      f"{'nothing' if other is end else repr(other)}")


def _parted(one: dict, other: dict) -> list:
    """The keys at which two mappings differ, a key one lacks among them,
    sorted."""
    return sorted(key for key in set(one) | set(other) if one.get(key) != other.get(key))


def _said_at_rest(token: str, said: str) -> bool:
    """Whether the answer ``said`` to an update question ``token`` changes
    nothing: ``none`` to a neighbor update, ``same`` to a shape update."""
    return said == ("none" if token.startswith("neighbor") else "same")


def _asked_at(token: str, center) -> tuple:
    """The cell a question is asked at: the one it names, or the center."""
    return redstone_cases.parse_ask(token).cell or tuple(center)


def _moved(state) -> BlockState:
    """``state`` with the one play property its family's rest rule
    constrains moved: a dust's power by one (down from 15), a repeater's
    lock, a torch's or a lamp's light. A lever has none: no rule of a lever
    reads its ``powered``."""
    family = _family(state)
    if family == "dust":
        power = int(state.properties["power"])
        return state.with_properties(power=str(power + 1 if power < 15 else power - 1))
    if family == "repeater":
        return state.with_properties(locked=_text(state.properties["locked"] != "true"))
    if family in ("torch", "wall torch", "lamp"):
        return state.with_properties(lit=_text(state.properties["lit"] != "true"))
    raise ValueError(f"{state}: no play property of it is held by a rest rule")


def _states_of(name: str) -> list:
    """Every state of a block, as property mappings."""
    takes = properties_of(name) or {}
    keys = sorted(takes)
    return [dict(zip(keys, combo))
            for combo in itertools.product(*(takes[key] for key in keys))]


def _phases(text: str) -> set:
    """Every phase a message names, "before phase 2", as it spells it."""
    return set(re.findall(r"before phase (\w+)", text))


#: One state of the six for each footing they take: every way each one is
#: held up.
_FOOTED = (
    ("minecraft:redstone_wire", {}),
    ("minecraft:repeater", {}),
    ("minecraft:redstone_torch", {}),
    *(("minecraft:redstone_wall_torch", {"facing": side}) for side in HORIZONTAL),
    ("minecraft:lever", {"face": "floor"}),
    ("minecraft:lever", {"face": "ceiling"}),
    *(("minecraft:lever", {"face": "wall", "facing": side}) for side in HORIZONTAL),
)

#: Neighbors that hold the six up some ways and not others: whole cubes,
#: halves, rims, centers, faces open on one side, a hopper, and air.
_NEIGHBORS = (
    AIR, STONE, GLASS, "minecraft:oak_leaves[persistent=true]", "minecraft:soul_sand",
    "minecraft:dirt_path", "minecraft:farmland", "minecraft:mud", "minecraft:ice",
    "minecraft:oak_slab[type=top]", "minecraft:oak_slab[type=bottom]",
    "minecraft:oak_slab[type=double]", "minecraft:smooth_stone_slab[type=bottom]",
    "minecraft:oak_stairs[facing=east,half=bottom]",
    "minecraft:oak_stairs[facing=west,half=top]",
    "minecraft:oak_stairs[facing=north,half=bottom]",
    "minecraft:oak_stairs[facing=south,half=top]",
    "minecraft:oak_trapdoor[half=top,open=false]",
    "minecraft:oak_trapdoor[half=bottom,open=false]",
    "minecraft:oak_trapdoor[facing=east,open=true]",
    "minecraft:oak_trapdoor[facing=north,open=true]",
    "minecraft:hopper[facing=down]", "minecraft:hopper[facing=east]",
    "minecraft:oak_fence", "minecraft:cobblestone_wall", "minecraft:glass_pane",
    "minecraft:iron_bars", "minecraft:scaffolding", "minecraft:composter",
    "minecraft:cauldron", "minecraft:bell", "minecraft:iron_chain[axis=y]",
    "minecraft:lantern", "minecraft:piston_head[facing=up]",
    "minecraft:piston_head[facing=east]", "minecraft:piston[extended=true,facing=up]",
    "minecraft:sticky_piston[extended=true,facing=west]", "minecraft:snow[layers=1]",
    "minecraft:snow[layers=8]", "minecraft:azalea", "minecraft:end_rod[facing=up]",
    "minecraft:lightning_rod", BLOCK, "minecraft:observer[facing=up]", LAMP,
    "minecraft:repeater[facing=north]", "minecraft:daylight_detector",
    "minecraft:oak_door[half=lower]", "minecraft:white_carpet",
    "minecraft:stone_pressure_plate", "minecraft:honey_block", "minecraft:slime_block",
    "minecraft:barrier", "minecraft:grindstone[face=floor]", "minecraft:anvil",
    "minecraft:enchanting_table", "minecraft:chest",
)


def _drawn_dust(rng):
    return dust(rng.randrange(16), **{side: rng.choice(("none", "side", "up"))
                                      for side in HORIZONTAL})


#: Draw a state of each family, every play property free.
_CENTERS = (
    _drawn_dust,
    lambda rng: repeater(rng.choice(HORIZONTAL), delay=rng.randrange(1, 5),
                         locked=rng.random() < 0.5, powered=rng.random() < 0.5),
    lambda rng: f"minecraft:redstone_torch[lit={_text(rng.random() < 0.5)}]",
    lambda rng: (f"minecraft:redstone_wall_torch[facing={rng.choice(HORIZONTAL)},"
                 f"lit={_text(rng.random() < 0.5)}]"),
    lambda rng: f"minecraft:redstone_lamp[lit={_text(rng.random() < 0.5)}]",
    lambda rng: (f"minecraft:lever[face={rng.choice(('floor', 'wall', 'ceiling'))},"
                 f"facing={rng.choice(HORIZONTAL)},powered={_text(rng.random() < 0.5)}]"),
)


def _worked_lever() -> BlockState:
    """The spines' lever, thrown."""
    return BlockState.parse("minecraft:lever[face=floor,facing=east,powered=true]")


def _lit(state) -> bool:
    return state.properties["lit"] == "true"


def _spine(stages, z: int = 0):
    """A spine of the settle grammar (the 1d spec, 6.3) at ``z``: a floor
    lever at ``x = 0``, then each stage in its own run of ``x``, then a
    lamp, all on a stone floor. ``(cells, [the lamp's cell])``."""
    cells = {(0, 0, z): LEVER_OFF}
    x = 1
    for stage in stages:
        kind = stage[0]
        if kind == "dust":
            for _ in range(stage[1]):
                cells[(x, 0, z)] = dust(0)
                x += 1
        elif kind == "repeater":
            cells[(x, 0, z)] = repeater("west", delay=stage[1])
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = WALL_TORCH_EAST
            x += 2
        elif kind == "climb":
            cells[(x, 0, z)] = dust(0)
            cells[(x + 1, 0, z)] = f"minecraft:{stage[1]}"
            cells[(x + 1, 1, z)] = dust(0)
            cells[(x + 2, 0, z)] = dust(0)
            x += 3
    cells[(x, 0, z)] = LAMP
    for floor_x in range(-1, x + 2):
        cells.setdefault((floor_x, -1, z), STONE)
    return cells, [(x, 0, z)]


def _every_part(cells, *, on: bool) -> dict:
    """``cells`` with every dust, repeater, torch and lamp all on or all
    off, every other property as it was."""
    out = {}
    for cell, text in cells.items():
        state = BlockState.parse(text) if isinstance(text, str) else text
        family = _family(state)
        if family == "dust":
            state = state.with_properties(power="15" if on else "0")
        elif family == "repeater":
            state = state.with_properties(powered=_text(on))
        elif family in ("torch", "wall torch", "lamp"):
            state = state.with_properties(lit=_text(on))
        out[cell] = state
    return out


def _torch_loop() -> dict:
    """The hand case ``a_torch_whose_dust_returns_to_its_block_never_rests``:
    a lit wall torch on stone, its dust running round to point back into
    the stone."""
    cells = {(x, -1, z): STONE for x in range(3) for z in range(3)}
    cells.update({O: STONE, (1, 0, 0): WALL_TORCH_EAST})
    for cell, power in {(2, 0, 0): 15, (2, 0, 1): 14, (2, 0, 2): 13, (1, 0, 2): 12,
                        (0, 0, 2): 11}.items():
        cells[cell] = dust(power)
    cells[(0, 0, 1)] = dust(10, east="none", west="none")
    return cells


def _latch() -> dict:
    """Two wall torches, each on a block the other's dust powers: a latch,
    written at rest with the first lit and the second dark."""
    return floored({
        O: STONE, (1, 0, 0): WALL_TORCH_EAST,
        (2, 0, 0): dust(15, north="none", south="none"),
        (3, 0, 0): STONE, (3, 0, 1): "minecraft:redstone_wall_torch[facing=south,lit=false]",
        (3, 0, 2): dust(0, south="none", east="none"),
        (2, 0, 2): dust(0, north="none", south="none"),
        (1, 0, 2): dust(0, north="none", south="none"),
        (0, 0, 2): dust(0, south="none", west="none"),
        (0, 0, 1): dust(0, east="none", west="none"),
    })


def _lock_race() -> dict:
    """One lever feeding a repeater's input through dust, and through more
    dust the repeater beside it that locks it, and a lamp after it."""
    cells = {(x, -1, z): STONE for x in range(-1, 6) for z in range(-1, 4)}
    cells.update({O: LEVER_OFF, (1, 0, 0): dust(0), (2, 0, 0): dust(0),
                  (3, 0, 0): repeater("west"), (3, 0, 1): repeater("south"),
                  (0, 0, 1): dust(0), (0, 0, 2): dust(0), (1, 0, 2): dust(0),
                  (2, 0, 2): dust(0), (3, 0, 2): dust(0), (4, 0, 0): LAMP})
    return cells


def _patterns(keys, values):
    """Every assignment of ``values`` to ``keys``."""
    patterns = [{}]
    for key in keys:
        patterns = [{**pattern, key: value} for pattern in patterns
                    for value in values]
    return patterns


def _network(rng: random.Random) -> dict:
    """Dust among blocks that feed, climb and cut it, two layers on a
    stone floor, drawn by ``rng``: some networks thick with sources, some
    with hardly any, so dust settles anywhere from 15 down to 0."""
    cells = {(x, -1, z): STONE for x in range(-1, 10) for z in range(-1, 4)}
    sources = rng.choice((1, 3, 12))
    choices = (
        ("dust", 80), (AIR, 40), (STONE, 16), (GLASS, 10),
        ("minecraft:redstone_lamp[lit=true]", 4),
        ("minecraft:oak_trapdoor[facing=north,half=bottom,open=false]", 4),
        (BLOCK, sources), (LEVER_ON, sources),
        ("minecraft:redstone_torch[lit=true]", sources), ("repeater", sources),
    )
    total = sum(weight for _, weight in choices)
    for y in (0, 1):
        for z in range(0, 3):
            for x in range(0, 9):
                roll = rng.randrange(total)
                for name, weight in choices:
                    if roll < weight:
                        break
                    roll -= weight
                if name == "dust":
                    name = dust(rng.randrange(16),
                                **{side: rng.choice(("none", "side"))
                                   for side in HORIZONTAL})
                elif name == "repeater":
                    name = (f"minecraft:repeater[facing="
                            f"{rng.choice(HORIZONTAL)},powered=true]")
                cells[(x, y, z)] = name
    return cells


def _iterate(test, view, wires, start: int) -> dict:
    """Every dust in ``wires`` set to ``start``, then all set to their
    target at once, round after round, until a round changes nothing."""
    current = view.with_cells({
        cell: view.state(cell).with_properties(power=str(start)) for cell in wires})
    for _ in range(16 * len(wires) + 2):
        targets = {cell: wire_target(current, cell) for cell in wires}
        if all(int(current.state(cell).properties["power"]) == power
               for cell, power in targets.items()):
            return targets
        current = current.with_cells({
            cell: current.state(cell).with_properties(power=str(power))
            for cell, power in targets.items()})
    test.fail(f"the dust of {wires} did not settle")


if __name__ == "__main__":
    unittest.main()
