"""Tests for craft.build.machines.catalog: every machine asked for.

The catalog is the plan's table of requested machines, transcribed row for
row (``API.md``, "The catalog"). This test holds that table verbatim, in
the markdown it was drawn up in, and parses it here -- the rule column
split on commas outside parentheses, the phase column on commas -- to hold
the module's rows to it field for field.

The registry of rules is held to its form: each entry names a class, a
module, a family and its samples well. Whether an entry's samples build
what its rule lays and its family's fixture is vendored is the rule's own
test (``tests/test_lamp_switch.py`` for ``LampSwitch``,
``tests/test_hopper_run.py`` for ``HopperRun``,
``tests/test_retractable_bridge.py`` for ``RetractableBridge``, the first
entry that answers a request, ``tests/test_item_sorter.py`` for
``ItemSorter`` and ``tests/test_piston_door.py`` for ``PistonDoor``). The
core set's third group, the smelter and the farms, is held here entry for
entry -- three families of their own at depth ``"F (tiled)"``, each
sample's cases, the tiles each declares and its twin does not, and what
the module docstring says of them -- and its rules by their own tests
(``tests/test_smelter_array.py``, ``test_cane_farm.py``,
``test_gourd_farm.py``). So is the fourth, the flying machine and the
display -- two families of their own, the flyer at ``"F (tiled)"`` and the
display at ``"F"``, each sample's cases, the flyer's tiles, the counts the
probe compiles them to, and what the module docstring says each is honest
about -- and its rules by theirs (``tests/test_flying_machine.py``,
``test_seven_segment.py``). That
every entry's rule is exported from the machines package and has its row in
the package's table of where each design came from is held here.

What the rules and the part rigs write is held here
(``ContentsCaseTests``): every block entity and every entity a rule's
circuit, its twin or a rig lays is of a kind the contents corpus has a
case for, its empty template as the game itself saved it at the newest
game read, which ``craft.contents_facts`` holds (``tools/probe_contents.py``
generates it, with ``fixtures/contents.json``). So a rule writing a block
entity or an entity the game was never asked about fails here, naming the
kind and the rule, and a case taken out of the corpus fails it. Each
entry's rule is imported for it, so an entry lands with its rule.

And the catalog's scenarios and cases are held here
(``CatalogScenarioTests``): every scenario begins at rest -- a
``Wake(changes=0)``, with or without a ``Snapshot`` before it, or a
``SetTime`` setting the stage -- but for ``daylight_clock_night``'s ``dawn``
and the painting door's twin, each held by name; and no two cases
``tools/probe_machines.py`` compiles share the key the probe and the pins
file a case under, ``(id, facing, mirrored, scenario name)``.
"""

from __future__ import annotations

import ast
import functools
import importlib
import os
import re
import sys
import types
import unittest
from collections import Counter
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft.build import machines  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    catalog, rigs, stock)
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Biome,
    Delay,
    Plan,
    Scenario,
    SetTime,
    Snapshot,
    Stand,
    Still,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.catalog import (  # noqa: E402
    ANSWERS,
    CATALOG,
    CatalogRow,
    CATEGORIES,
    DEPTHS,
    OPTIONAL_BLOCKS,
    Own,
    PHASES,
    READ_RULES,
    row,
    rows,
    rule_class,
    RuleEntry,
    RULES,
    samples,
    UNPROVEN,
    Unproven,
)
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests import machine_records  # noqa: E402

#: The plan's catalog of requested machines ("Catalog: every requested
#: machine"), verbatim as it was drawn up on 2026-11-22: the one copy of the
#: table in the repository, which ``catalog.CATALOG`` transcribes.
PLAN_CATALOG = """
**1. Doors and gates**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| piston door 2×2 | `PistonDoor(2,2)` | M2 | F | included |
| piston door 3×3 | `PistonDoor(3,3)` | M2 | F | included; its scheme is admitted by the harness |
| piston door 4×4 | `PistonDoor(4,4)` | M8 | F | megaproject, one fixed layout |
| bookshelf door | `HiddenDoor("bookshelf")`, `BookKey` | M2, M3 | F | included |
| painting door | `PaintingDoor` | M4 | F | included |
| trapdoor and lever | `HatchEntrance` | M1 | F | included |
| item-frame keys | `FrameLock` | M3 | F | included |
| vault and Jeb doors, repeater cascade | `JebDoor`, `VaultDoor` | M2 | F | included |

**2. Item transport and sorting**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| item sorter, overflow, chained | `ItemSorter` | M3 | F (tiled) | included |
| hopper clock | `HopperClock` | M3 | F | included; serves both list items (transport and logic) |
| water streams, item elevators | `ItemStream`, `DropperElevator`, `BubbleLift` | M3 | F | included; needs captured water. A hopper cannot face up, so dropper towers do that job. |
| storage hall, unloading station | `StorageHall`, `UnloadStation` | M4 | F (tiled) | included |

**3. Farms**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| spawner XP farm | `SpawnerGrinder` | M5 | Y | needs a surveyed spawner |
| dark-room platforms | `MobTower` | M5 | Y | included |
| iron farm | `IronFarm` | M5 | Y, pending phase 5 (villager brains with no player) | included |
| guardian farm | `GuardianFarm` | M8 | F for one module; spawning S; the site build is never run whole | needs a monument |
| wheat, carrot, potato by water | `WaterHarvestField` | MC | F | harvest by machine, replanting by hand |
| piston over a row | `PistonHarvester` | MC | F | harvest by machine, replanting by hand |
| sugar cane, bamboo | `CaneFarm` | MC | F (tiled) | included, hands-free |
| melon, pumpkin | `GourdFarm` | MC | F | included, hands-free |
| chicken cooker | `ChickenCooker` | M5 | F | included |
| cow and sheep farms | `CrammingPen`, `ShearStation` | M5 | F | breeding by hand |
| honey and bee farms | `HoneyStation` | M5 | F for harvest; bee production S | included |
| villager trading hall | `TradingHall` | M4 | F for stalls; trades S | included |
| raid farm | `RaidFarm` | M8 | F for kill and collection; waves and trigger S unless phase 5 starts a raid | megaproject |
| wither skeleton farm | `WitherSkeletonFarm` | M8 | F for one module; spawning S | needs a fortress |
| gold farm | `NetherGoldFarm`, `PortalGoldFarm` | M8 | F; nether spawning S unless a nether test spawns | the portal variant needs no site |
| tree farm | `TreeFarm(pistons)`, `TreeFarm(tnt)` | M5, M8 | F | replanting by a player |

**4. Flying machines and piston contraptions**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| slime and honey flying machines | `FlyingMachine` | M6 | F | per admitted heading |
| TNT payloads | `Bomber` | M6 | F | `allow_destruction=True` and a worksite |
| tunnel bores, quarries | `TunnelBore`, `Quarry` | M8 | none until the experiment | contingent on `duplication_exists` |
| piston bolts | `PistonBolt` | M6 | F | contingent on its own run |
| piston elevators | `PistonElevator` | M6 | F | included |
| retractable bridges | `RetractableBridge` | 3, M2 | F | included |
| perimeter TNT duplicators | `TntDuper`, `PerimeterClearer` | M8 | none until the experiment | version-contingent exploit; your opt-in |

**5. Logic and timing**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| repeater-loop clock | `RepeaterClock` | M1 | F | included |
| daylight clock, dusk and dawn | `DaylightClock` | M1 | F | included |
| T flip-flops | `TFlipFlop` (bulb; dropper) | M1, M3 | F | included |
| combination locks | `CombinationLock`, `FrameLock`, `BookKey` | M3, M7 | F | included |
| calculators | `Calculator(4)` | M7 | F | included |
| 7-segment displays | `SevenSegment` | M7 | F (tiled) | included |
| ALU, redstone computer | `Alu`, `Computer` | M8 | F | megaproject |
| memory cells, T flip-flop arrays, RAM | `MemoryArray`, `Ram` | M7 | F (tiled) | included |

**6. Quality of life and decorative**

| requested | rule | phase | depth | status |
| --- | --- | --- | --- | --- |
| automatic lighting | `NightLights` | M1 | F | included |
| auto-smelters | `SmelterArray` | M3 | F (tiled) | included |
| water elevator | `BubbleElevator` | M4 | F | included; piston elevator above |
| minecart station, auto-return | `CartStation` | M4 | F | included |
| note block music | `NoteSequencer` | M1 | F for timing; sound is unobservable | included |
| fireworks displays | `FireworkShow` | M3 | F | included |
| concealed lighting with observers | `SwitchedLights` | M1 | F | included |
"""


def _outside_parentheses(text: str) -> list[str]:
    """``text`` split on the commas no parenthesis holds."""
    pieces, depth, current = [], 0, []
    for char in text:
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == "," and depth == 0:
            pieces.append("".join(current))
            current = []
        else:
            current.append(char)
    pieces.append("".join(current))
    return [piece.strip() for piece in pieces]


def _transcribed() -> list[tuple]:
    """The plan's rows, parsed from its text: ``(category, requested,
    rules, phases, depth, status)``."""
    found, category = [], None
    for line in PLAN_CATALOG.splitlines():
        heading = re.fullmatch(r"\*\*\d\. (.+)\*\*", line)
        if heading:
            category = heading.group(1)
            continue
        if not line.startswith("| ") or line.startswith(("| requested",
                                                          "| ---")):
            continue
        requested, rule, phase, depth, status = (
            cell.strip() for cell in line.strip("|").split(" | "))
        found.append((category, requested,
                      tuple(piece.replace("`", "")
                            for piece in _outside_parentheses(rule)),
                      tuple(piece.strip() for piece in phase.split(",")),
                      depth, status))
    return found


def _depth_said(depth: str) -> bool:
    """Whether ``depth`` is a depth as the plan writes one: a letter of
    ``DEPTHS`` first, or nothing run until an experiment."""
    first = depth.split()[0].rstrip(",;")
    return first in DEPTHS or depth == "none until the experiment"


def _answered(rule: str, found: CatalogRow, answers) -> bool:
    """Whether the row ``found`` answers to ``rule``: one of its rule
    expressions starts with the class's name -- the name :func:`row` reads
    first, so ``TFlipFlop (bulb; dropper)`` starts with ``TFlipFlop`` --
    or is one of the expressions ``answers`` (:data:`ANSWERS`, or a copy
    short of a pair) gives it."""
    return (rule in {re.match(r"[A-Za-z_][A-Za-z0-9_]*", expression).group(0)
                     for expression in found.rules}
            or any(expression in found.rules
                   for expression in answers.get(rule, ())))


class CatalogTests(unittest.TestCase):
    """The rows are the plan's, field for field."""

    def test_fifty_rows_in_six_categories(self):
        self.assertEqual(len(CATALOG), 50)
        self.assertEqual(CATEGORIES, (
            "Doors and gates", "Item transport and sorting", "Farms",
            "Flying machines and piston contraptions", "Logic and timing",
            "Quality of life and decorative"))
        self.assertEqual([sum(found.category == category for found in CATALOG)
                          for category in CATEGORIES], [8, 4, 16, 7, 8, 7])
        order = [CATEGORIES.index(found.category) for found in CATALOG]
        self.assertEqual(order, sorted(order), "in the plan's order")

    def test_the_rows_are_the_plans(self):
        plan = _transcribed()
        self.assertEqual(len(plan), 50)
        self.assertEqual(len(CATALOG), len(plan))
        for found, wanted in zip(CATALOG, plan):
            with self.subTest(requested=wanted[1]):
                self.assertIsInstance(found, CatalogRow)
                self.assertEqual(tuple(found), wanted)

    def test_every_field_has_its_form(self):
        for found in CATALOG:
            with self.subTest(requested=found.requested):
                self.assertIn(found.category, CATEGORIES)
                self.assertTrue(found.rules)
                self.assertTrue(found.phases)
                for phase in found.phases:
                    self.assertIn(phase, PHASES)
                for expression in found.rules:
                    self.assertRegex(expression, r"\A[A-Z][A-Za-z0-9_]*")
                self.assertTrue(_depth_said(found.depth), found.depth)
                self.assertTrue(found.status)
        requested = [found.requested for found in CATALOG]
        self.assertEqual(len(requested), len(set(requested)))

    def test_the_words_of_the_tables(self):
        self.assertEqual(dict(DEPTHS), {"F": "game-run functional",
                                        "Y": "game-run yield",
                                        "S": "static only"})
        with self.assertRaises(TypeError):
            DEPTHS["X"] = "another"
        self.assertEqual(PHASES, ("0", "1a", "1b", "1c", "1d", "1e", "2", "3",
                                  "4", "5", "M1", "M2", "M3", "MC", "M4",
                                  "M5", "M6", "M7", "S", "M8"))
        self.assertEqual(CatalogRow._fields, ("category", "requested", "rules",
                                              "phases", "depth", "status"))
        self.assertEqual(OPTIONAL_BLOCKS, ("ComparatorClock", "ObserverClock",
                                           "Link.torch_ladder",
                                           "Link.wall_column"))

    def test_the_rules_given_a_read_are_rules_of_the_catalog(self):
        self.assertEqual(READ_RULES, ("ItemSorter", "SmelterArray",
                                      "StorageHall", "CaneFarm",
                                      "SevenSegment", "Ram", "NoteSequencer"))
        named = {expression for found in CATALOG for expression in found.rules}
        for rule in READ_RULES:
            self.assertIn(rule, named)

    def test_nothing_is_unproven_but_by_the_owners_word(self):
        self.assertIsInstance(UNPROVEN, types.MappingProxyType)
        self.assertEqual(dict(UNPROVEN), {})
        self.assertEqual(Unproven._fields, ("rule", "decided", "reason",
                                            "trace"))
        named = {expression for found in CATALOG for expression in found.rules}
        for rule, entry in UNPROVEN.items():
            self.assertIn(rule, named)
            self.assertIsInstance(entry, Unproven)
            self.assertEqual(entry.rule, rule)
            self.assertRegex(entry.decided, r"\A\d{4}-\d{2}-\d{2}\Z")


class RowTests(unittest.TestCase):
    """A row is found by a rule expression or the name it starts with."""

    def test_by_expression_or_leading_name(self):
        self.assertEqual(row("ItemSorter").requested,
                         "item sorter, overflow, chained")
        self.assertEqual(row('HiddenDoor("bookshelf")').requested,
                         "bookshelf door")
        self.assertEqual(row("HiddenDoor").requested, "bookshelf door")
        self.assertEqual(row("TreeFarm").requested, "tree farm")
        self.assertEqual(row("TreeFarm(tnt)").phases, ("M5", "M8"))
        self.assertEqual(row("PistonDoor(3,3)").requested, "piston door 3×3")
        self.assertEqual(row("TFlipFlop").requested, "T flip-flops")
        self.assertEqual(row("RetractableBridge").phases, ("3", "M2"))

    def test_a_rule_answering_two_requests_is_found_at_the_first(self):
        self.assertEqual(row("FrameLock").requested, "item-frame keys")
        self.assertEqual(row("BookKey").requested, "bookshelf door")
        self.assertEqual([found.requested for found in CATALOG
                          if "FrameLock" in found.rules],
                         ["item-frame keys", "combination locks"])

    def test_no_row_or_more_than_one(self):
        with self.assertRaises(NBTError) as caught:
            row("Nope")
        self.assertIn("'Nope'", str(caught.exception))
        with self.assertRaises(NBTError):
            row("LampSwitch")
        with self.assertRaises(NBTError) as caught:
            row("PistonDoor")
        for expression in ("PistonDoor(2,2)", "PistonDoor(3,3)",
                           "PistonDoor(4,4)"):
            self.assertIn(expression, str(caught.exception))
        for wrong in ("", None, 3, ("ItemSorter",)):
            with self.assertRaises(NBTError):
                row(wrong)

    def test_rows_by_category_and_phase(self):
        self.assertEqual(rows(), CATALOG)
        self.assertEqual(len(rows(category="Farms")), 16)
        self.assertEqual([found.requested for found in rows(phase="M6")],
                         ["slime and honey flying machines", "TNT payloads",
                          "piston bolts", "piston elevators"])
        self.assertEqual([found.requested for found in
                          rows(category="Logic and timing", phase="M3")],
                         ["T flip-flops", "combination locks"])
        self.assertEqual(rows(phase="1c"), ())
        with self.assertRaises(NBTError):
            rows(category="Doors")
        with self.assertRaises(NBTError):
            rows(phase="M9")


class RuleEntryTests(unittest.TestCase):
    """The registry's entries have their form; a rule's module is reached
    only when asked, and a module or class that is not there is said."""

    LAMP_SWITCH = RuleEntry("LampSwitch", "amenities", "amenities",
                            ((("casing", "minecraft:stone"),),), "F", ())
    HOPPER_RUN = RuleEntry("HopperRun", "itemways", "itemways",
                           ((("casing", "minecraft:stone"),),), "F", ())
    RETRACTABLE_BRIDGE = RuleEntry(
        "RetractableBridge", "pistons", "pistons",
        ((("span", 1), ("casing", "minecraft:stone"),
          ("deck", "minecraft:smooth_stone")),), "F",
        ("retractable bridges",))
    ITEM_SORTER = RuleEntry(
        "ItemSorter", "itemways", "sorters",
        ((("items", ("minecraft:iron_ingot",)),
          ("casing", "minecraft:stone")),
         (("items", ("minecraft:iron_ingot", "minecraft:gold_ingot")),
          ("casing", "minecraft:stone")),
         (("items", ("minecraft:iron_ingot", "minecraft:gold_ingot",
                     "minecraft:redstone")),
          ("casing", "minecraft:stone"))), "F (tiled)",
        ("item sorter, overflow, chained",))
    PISTON_DOOR = RuleEntry(
        "PistonDoor", "pistons", "doors",
        ((("width", 2), ("height", 2), ("casing", "minecraft:stone"),
          ("leaf", "minecraft:smooth_stone")),), "F",
        ("piston door 2×2",))

    def test_the_lamp_switch_entry(self):
        self.assertIn(self.LAMP_SWITCH, RULES)
        self.assertEqual(RuleEntry._fields, ("rule", "module", "family",
                                             "samples", "depth", "requested"))

    def test_the_hopper_run_entry(self):
        """The slice that puts items to the game: one sample on stone, run
        functionally in a family of its own, and, as a slice, answering no
        request -- so no row of the catalog names it."""
        self.assertIn(self.HOPPER_RUN, RULES)
        self.assertEqual([entry for entry in RULES
                          if entry.rule == "HopperRun"], [self.HOPPER_RUN])
        self.assertNotEqual(self.HOPPER_RUN.family, self.LAMP_SWITCH.family)
        with self.assertRaises(NBTError):
            row("HopperRun")

    def test_the_retractable_bridge_entry(self):
        """Phase 3's rule, the first entry that answers a row: one sample,
        span 1 on stone with a smooth-stone deck, run functionally in a
        family no other rule's, ``pistons``, named for its module; the
        request it answers is the row ``row("RetractableBridge")`` names,
        and its samples build the rule."""
        from heaton_voxel.craft.build.machines.pistons import (
            RetractableBridge,
        )

        entry = self.RETRACTABLE_BRIDGE
        self.assertIn(entry, RULES)
        self.assertEqual([found for found in RULES
                          if found.rule == "RetractableBridge"], [entry])
        self.assertEqual([found.rule for found in RULES
                          if found.family == "pistons"],
                         ["RetractableBridge"])
        self.assertEqual(entry.requested,
                         (row("RetractableBridge").requested,))
        self.assertEqual(row("RetractableBridge").depth, entry.depth)
        self.assertIs(rule_class(entry), RetractableBridge)
        self.assertEqual(samples(entry), (RetractableBridge(
            1, casing="minecraft:stone", deck="minecraft:smooth_stone"),))

    def test_the_item_sorter_entry(self):
        """The sorter: three samples on stone, sorting the first one, two
        and three of stock's sorted kinds in stream order -- the "(tiled)"
        counts its row is run at -- in HopperRun's module and a family of
        its own, ``sorters``, so HopperRun's fixture is not written by its
        runs; the request it answers is the row ``row("ItemSorter")``
        names, and its samples build the rule. The ids are spelled here
        and the entry is held to stock's names, so a renamed stock item
        moves the entry and fails this."""
        from heaton_voxel.craft.build.machines.itemways import ItemSorter

        entry = self.ITEM_SORTER
        self.assertIn(entry, RULES)
        self.assertEqual([found for found in RULES
                          if found.rule == "ItemSorter"], [entry])
        self.assertEqual([found.rule for found in RULES
                          if found.family == "sorters"], ["ItemSorter"])
        self.assertEqual(entry.module, self.HOPPER_RUN.module)
        self.assertNotEqual(entry.family, self.HOPPER_RUN.family)
        self.assertEqual(entry.requested, (row("ItemSorter").requested,))
        self.assertEqual(row("ItemSorter").depth, entry.depth)
        self.assertIn("(tiled)", entry.depth)
        kinds = (stock.SORTED_FIRST, stock.SORTED_SECOND, stock.SORTED_THIRD)
        self.assertEqual(ItemSorter.SAMPLE, kinds)
        self.assertEqual([dict(sample)["items"] for sample in entry.samples],
                         [kinds[:count] for count in ItemSorter.KINDS])
        self.assertIs(rule_class(entry), ItemSorter)
        self.assertEqual(samples(entry), tuple(
            ItemSorter(kinds[:count], casing="minecraft:stone")
            for count in (1, 2, 3)))

    def test_the_piston_door_entry(self):
        """The door 2x2: one sample on stone with smooth-stone leaves, in
        the bridge's module and a family of its own, ``doors``, so the
        bridge's fixture is not written by its runs; the request it answers
        is the row ``row("PistonDoor(2,2)")`` names, and its samples build
        the rule."""
        from heaton_voxel.craft.build.machines.pistons import PistonDoor

        entry = self.PISTON_DOOR
        self.assertIn(entry, RULES)
        self.assertEqual([found for found in RULES
                          if found.rule == "PistonDoor"], [entry])
        self.assertEqual([found.rule for found in RULES
                          if found.family == "doors"], ["PistonDoor"])
        self.assertEqual(entry.module, self.RETRACTABLE_BRIDGE.module)
        self.assertEqual(entry.requested,
                         (row("PistonDoor(2,2)").requested,))
        self.assertEqual(row("PistonDoor(2,2)").depth, entry.depth)
        self.assertIs(rule_class(entry), PistonDoor)
        self.assertEqual(samples(entry), (PistonDoor(
            2, 2, casing="minecraft:stone", leaf="minecraft:smooth_stone"),))

    #: The core set's first group, lighting and clocks: six entries in
    #: three families, appended in this order (its design, section 5), every
    #: sample on stone but the night lights', which have no casing.
    GROUP_1 = (
        RuleEntry("ObserverTap", "sensors", "sensors",
                  ((("watching", "north"), ("casing", "minecraft:stone")),
                   (("watching", "up"), ("casing", "minecraft:stone")),
                   (("watching", "down"), ("casing", "minecraft:stone"))),
                  "F", ()),
        RuleEntry("NightLights", "amenities", "lights",
                  ((("lamps", 1),), (("lamps", 5),)), "F",
                  ("automatic lighting",)),
        RuleEntry("SwitchedLights", "amenities", "lights",
                  ((("lamps", 4), ("casing", "minecraft:stone")),), "F",
                  ("concealed lighting with observers",)),
        RuleEntry("RepeaterClock", "timing", "clocks",
                  ((("delays", (1, 1)), ("casing", "minecraft:stone")),
                   (("delays", (4, 4)), ("casing", "minecraft:stone"))), "F",
                  ("repeater-loop clock",)),
        RuleEntry("HopperClock", "itemways", "clocks",
                  ((("items", 1), ("casing", "minecraft:stone")),
                   (("items", 5), ("casing", "minecraft:stone"))), "F",
                  ("hopper clock",)),
        RuleEntry("DaylightClock", "timing", "clocks",
                  ((("casing", "minecraft:stone"),),), "F",
                  ("daylight clock, dusk and dawn",)),
    )

    def test_the_lighting_and_clock_entries(self):
        """The six follow the first two machines, in the design's order, in
        three families no earlier rule writes to: ``sensors`` the observer's
        slice alone, ``lights`` the two lights and ``clocks`` the three
        clocks. Each but the slice answers its row, at that row's depth;
        the slice answers none, so no row names it; and each sample builds
        its rule as the rule's own constructor does."""
        from heaton_voxel.craft.build.machines.amenities import (
            NightLights,
            SwitchedLights,
        )
        from heaton_voxel.craft.build.machines.itemways import HopperClock
        from heaton_voxel.craft.build.machines.sensors import ObserverTap
        from heaton_voxel.craft.build.machines.timing import (
            DaylightClock,
            RepeaterClock,
        )

        names = [entry.rule for entry in RULES]
        start = names.index("PistonDoor") + 1
        self.assertEqual(RULES[start:start + len(self.GROUP_1)], self.GROUP_1)
        before = {entry.family for entry in RULES[:names.index("PistonDoor")
                                                  + 1]}
        self.assertEqual(before & {"sensors", "lights", "clocks"}, set())
        for family, rules in (("sensors", ["ObserverTap"]),
                              ("lights", ["NightLights", "SwitchedLights"]),
                              ("clocks", ["RepeaterClock", "HopperClock",
                                          "DaylightClock"])):
            self.assertEqual([entry.rule for entry in RULES
                              if entry.family == family], rules)
        with self.assertRaises(NBTError):
            row("ObserverTap")
        for entry in self.GROUP_1[1:]:
            with self.subTest(rule=entry.rule):
                self.assertEqual(entry.requested, (row(entry.rule).requested,))
                self.assertEqual(row(entry.rule).depth, entry.depth)
        stone = "minecraft:stone"
        built = {
            "ObserverTap": tuple(ObserverTap(watching, casing=stone)
                                 for watching in ("north", "up", "down")),
            "NightLights": (NightLights(1), NightLights(5)),
            "SwitchedLights": (SwitchedLights(4, casing=stone),),
            "RepeaterClock": (RepeaterClock((1, 1), casing=stone),
                              RepeaterClock((4, 4), casing=stone)),
            "HopperClock": (HopperClock(1, casing=stone),
                            HopperClock(5, casing=stone)),
            "DaylightClock": (DaylightClock(casing=stone),),
        }
        for entry in self.GROUP_1:
            with self.subTest(rule=entry.rule):
                self.assertIs(rule_class(entry), getattr(machines, entry.rule))
                self.assertEqual(samples(entry), built[entry.rule])
        self.assertEqual(built["HopperClock"][0].item, stock.COUNTER)

    def test_the_hatch_entrance_entry(self):
        """The hatch: three samples on stone -- width 1 in iron and in oak,
        width 2 in iron, in that order -- in a module of its own and the
        family ``entrances``, which no earlier rule writes to, straight
        after the first group's six; the request it answers is the row that
        names it, at that row's depth; and each sample builds the rule,
        whose cases are the hatch and its twin."""
        from heaton_voxel.craft.build.machines.hatches import HatchEntrance

        entry, = [found for found in RULES if found.rule == "HatchEntrance"]
        names = [found.rule for found in RULES]
        self.assertEqual(names.index("HatchEntrance"),
                         names.index(self.GROUP_1[-1].rule) + 1)
        self.assertEqual((entry.module, entry.family),
                         ("hatches", "entrances"))
        before = {found.family
                  for found in RULES[:names.index("HatchEntrance")]}
        self.assertNotIn("entrances", before)
        self.assertEqual(entry.requested, ("trapdoor and lever",))
        self.assertEqual(entry.requested, (row("HatchEntrance").requested,))
        self.assertEqual(row("HatchEntrance").depth, entry.depth)
        self.assertNotIn("HatchEntrance", ANSWERS)
        self.assertIs(rule_class(entry), HatchEntrance)
        self.assertIs(machines.HatchEntrance, HatchEntrance)
        self.assertEqual(samples(entry), tuple(
            HatchEntrance(width, trapdoor=trapdoor, casing="minecraft:stone")
            for width, trapdoor in ((1, "minecraft:iron_trapdoor"),
                                    (1, "minecraft:oak_trapdoor"),
                                    (2, "minecraft:iron_trapdoor"))))
        for sample in samples(entry):
            with self.subTest(width=sample.width, trapdoor=sample.trapdoor):
                (case, _, _, expect), (twin, _, _, fails) = sample.cases()
                self.assertEqual((twin, expect, fails),
                                 (f"{case}_twin", "pass", "fail"))

    def test_the_hidden_door_entry(self):
        """The hidden door: one sample, face and leaves of bookshelf on
        stone, in a module of its own and the family ``entrances``, which
        no earlier rule but the hatch writes to, straight after the hatch;
        the request it answers is the row ``HiddenDoor("bookshelf")`` stands
        in, named by its leading name, at that row's depth; and its sample
        builds the rule."""
        from heaton_voxel.craft.build.machines.hidden import HiddenDoor

        entry, = [found for found in RULES if found.rule == "HiddenDoor"]
        names = [found.rule for found in RULES]
        self.assertEqual(names.index("HiddenDoor"),
                         names.index("HatchEntrance") + 1)
        self.assertEqual((entry.module, entry.family), ("hidden", "entrances"))
        before = [found.rule for found in RULES[:names.index("HiddenDoor")]
                  if found.family == "entrances"]
        self.assertEqual(before, ["HatchEntrance"])
        self.assertIs(row("HiddenDoor"), row('HiddenDoor("bookshelf")'))
        self.assertEqual(entry.requested, (row("HiddenDoor").requested,))
        self.assertEqual(entry.requested, ("bookshelf door",))
        self.assertEqual(row("HiddenDoor").depth, entry.depth)
        self.assertIs(rule_class(entry), HiddenDoor)
        self.assertIs(machines.HiddenDoor, HiddenDoor)
        self.assertEqual(samples(entry), (HiddenDoor(
            face="minecraft:bookshelf", leaf="minecraft:bookshelf",
            casing="minecraft:stone"),))

    def test_the_piston_door_3x3_entry(self):
        """The 3x3 door: one sample, casing stone and leaves of smooth
        stone, in a module and the family ``doors3`` of its own, which no
        earlier rule writes to, after the first group's six. It answers the
        row "piston door 3×3", which writes it ``PistonDoor(3,3)`` and which
        :data:`ANSWERS` says it is, at that row's depth, and :func:`row`
        finds that row by its class name; its sample builds the rule, whose
        cases are the door and its twin."""
        from heaton_voxel.craft.build.machines.door3 import PistonDoor3

        entry, = [found for found in RULES if found.rule == "PistonDoor3"]
        names = [found.rule for found in RULES]
        self.assertGreater(names.index("PistonDoor3"),
                           names.index(self.GROUP_1[-1].rule))
        self.assertEqual((entry.module, entry.family), ("door3", "doors3"))
        before = {found.family
                  for found in RULES[:names.index("PistonDoor3")]}
        self.assertNotIn("doors3", before)
        self.assertEqual(entry.requested, ("piston door 3×3",))
        self.assertEqual(ANSWERS["PistonDoor3"], ("PistonDoor(3,3)",))
        self.assertIs(row("PistonDoor3"), row("PistonDoor(3,3)"))
        self.assertEqual(row("PistonDoor3").requested, "piston door 3×3")
        self.assertEqual(row("PistonDoor3").depth, entry.depth)
        self.assertIs(rule_class(entry), PistonDoor3)
        self.assertIs(machines.PistonDoor3, PistonDoor3)
        self.assertEqual(samples(entry), (PistonDoor3(
            casing="minecraft:stone", leaf="minecraft:smooth_stone"),))
        self.assertEqual([(case, expect) for case, _, _, expect
                          in samples(entry)[0].cases()],
                         [("piston_door_3x3", "pass"),
                          ("piston_door_3x3_twin", "fail")])

    def test_the_combination_lock_entry(self):
        """The lock: one sample on stone, in a module and the family
        ``locks`` of its own, which no earlier rule writes to, after the
        first group's six. It answers two rows at their depth: "combination
        locks", which names it, and "item-frame keys", which names
        ``FrameLock`` and which :data:`ANSWERS` says it is; and its sample
        builds the rule, whose cases are the seventeen pairs and the
        twin."""
        from heaton_voxel.craft.build.machines.locks import CombinationLock

        entry, = [found for found in RULES if found.rule == "CombinationLock"]
        names = [found.rule for found in RULES]
        self.assertGreater(names.index("CombinationLock"),
                           names.index(self.GROUP_1[-1].rule))
        self.assertEqual((entry.module, entry.family), ("locks", "locks"))
        before = {found.family
                  for found in RULES[:names.index("CombinationLock")]}
        self.assertNotIn("locks", before)
        self.assertEqual(entry.requested,
                         ("item-frame keys", "combination locks"))
        self.assertEqual(row("CombinationLock").requested, "combination locks")
        self.assertEqual(ANSWERS["CombinationLock"], ("FrameLock",))
        self.assertEqual(row("FrameLock").requested, "item-frame keys")
        for requested in entry.requested:
            found, = [found for found in CATALOG
                      if found.requested == requested]
            self.assertEqual(found.depth, entry.depth)
        self.assertIs(rule_class(entry), CombinationLock)
        self.assertIs(machines.CombinationLock, CombinationLock)
        self.assertEqual(samples(entry),
                         (CombinationLock(casing="minecraft:stone"),))
        cases = samples(entry)[0].cases()
        self.assertEqual(len(cases), 18)
        self.assertEqual([expect for *_, expect in cases],
                         ["pass"] * 17 + ["fail"])

    #: The core set's third group, the smelter and the farms: three entries
    #: in three families, appended in this order after the second group's
    #: four (its design, section 5), every sample on stone.
    GROUP_3 = (
        RuleEntry("SmelterArray", "smelters", "smelters",
                  ((("count", 1), ("casing", "minecraft:stone")),
                   (("count", 2), ("casing", "minecraft:stone")),
                   (("count", 3), ("casing", "minecraft:stone"))),
                  "F (tiled)", ("auto-smelters",)),
        RuleEntry("CaneFarm", "canes", "canes",
                  ((("count", 1), ("casing", "minecraft:stone")),
                   (("count", 2), ("casing", "minecraft:stone")),
                   (("count", 3), ("casing", "minecraft:stone"))),
                  "F (tiled)", ("sugar cane, bamboo",)),
        RuleEntry("GourdFarm", "gourds", "gourds",
                  ((("count", 1), ("gourd", "pumpkin"),
                    ("casing", "minecraft:stone")),
                   (("count", 2), ("gourd", "pumpkin"),
                    ("casing", "minecraft:stone")),
                   (("count", 3), ("gourd", "pumpkin"),
                    ("casing", "minecraft:stone")),
                   (("count", 1), ("gourd", "melon"),
                    ("casing", "minecraft:stone")),
                   (("count", 2), ("gourd", "melon"),
                    ("casing", "minecraft:stone")),
                   (("count", 3), ("gourd", "melon"),
                    ("casing", "minecraft:stone"))),
                  "F (tiled)", ("melon, pumpkin",)),
    )

    def test_the_smelter_and_farm_entries(self):
        """The three follow the lock, in the design's order, each in a
        module and a family of its own that no earlier rule writes to, at
        depth ``"F (tiled)"``, each answering the row that names it: the
        smelter's and the cane farm's at that row's depth, the gourd
        farm's row keeping the plan's "F" while the farm is built tiled.
        Each sample builds its rule as its constructor does."""
        from heaton_voxel.craft.build.machines.canes import CaneFarm
        from heaton_voxel.craft.build.machines.gourds import GourdFarm
        from heaton_voxel.craft.build.machines.smelters import SmelterArray

        names = [entry.rule for entry in RULES]
        start = names.index("CombinationLock") + 1
        self.assertEqual(RULES[start:start + len(self.GROUP_3)], self.GROUP_3)
        before = {entry.family for entry in RULES[:start]}
        self.assertEqual(before & {"smelters", "canes", "gourds"}, set())
        for entry in self.GROUP_3:
            with self.subTest(rule=entry.rule):
                self.assertEqual((entry.module, entry.family),
                                 (entry.family, entry.family))
                self.assertEqual([found.rule for found in RULES
                                  if found.family == entry.family],
                                 [entry.rule])
                self.assertEqual(entry.requested,
                                 (row(entry.rule).requested,))
                self.assertIn(entry.rule, row(entry.rule).rules)
                self.assertIs(rule_class(entry), getattr(machines, entry.rule))
        self.assertEqual(row("SmelterArray").depth, "F (tiled)")
        self.assertEqual(row("CaneFarm").depth, "F (tiled)")
        self.assertEqual(row("GourdFarm").depth, "F")
        self.assertNotIn("SmelterArray", ANSWERS)
        self.assertNotIn("CaneFarm", ANSWERS)
        self.assertNotIn("GourdFarm", ANSWERS)
        stone = "minecraft:stone"
        built = {
            "SmelterArray": tuple(SmelterArray(n, casing=stone)
                                  for n in (1, 2, 3)),
            "CaneFarm": tuple(CaneFarm(n, casing=stone) for n in (1, 2, 3)),
            "GourdFarm": tuple(GourdFarm(n, gourd=gourd, casing=stone)
                               for gourd in ("pumpkin", "melon")
                               for n in (1, 2, 3)),
        }
        for entry in self.GROUP_3:
            with self.subTest(rule=entry.rule):
                self.assertEqual(samples(entry), built[entry.rule])
                self.assertEqual(tuple(rule.count for rule in built[entry.rule]
                                       [:3]), rule_class(entry).UNITS)

    def test_the_smelter_and_farm_cases_and_tiles(self):
        """What the probe runs of the three: each sample its own case to
        pass and the count of one its twin to fail -- the gourd farm's for
        a pumpkin alone -- the cane farm asked ``harvest`` at every count
        and ``staggered`` past one, so its family is 48 cases, the
        smelter's 32 and the gourd farm's 56 in eight frames; every case's
        circuit declares its tiles but a twin's, and each rule's three
        samples share one tiling digest -- the gourd farm's pumpkins one
        and its melons another."""
        expected = {
            "SmelterArray": [("smelter_array_1", "pass", ("smelt",)),
                             ("smelter_array_1_twin", "fail", ("smelt",)),
                             ("smelter_array_2", "pass", ("smelt",)),
                             ("smelter_array_3", "pass", ("smelt",))],
            "CaneFarm": [("cane_farm_1", "pass", ("harvest",)),
                         ("cane_farm_1_twin", "fail", ("harvest",)),
                         ("cane_farm_2", "pass", ("harvest", "staggered")),
                         ("cane_farm_3", "pass", ("harvest", "staggered"))],
            "GourdFarm": [("gourd_farm_pumpkin_1", "pass", ("harvest",)),
                          ("gourd_farm_pumpkin_1_twin", "fail", ("harvest",)),
                          ("gourd_farm_pumpkin_2", "pass", ("harvest",)),
                          ("gourd_farm_pumpkin_3", "pass", ("harvest",)),
                          ("gourd_farm_melon_1", "pass", ("harvest",)),
                          ("gourd_farm_melon_2", "pass", ("harvest",)),
                          ("gourd_farm_melon_3", "pass", ("harvest",))],
        }
        counts = {"SmelterArray": 32, "CaneFarm": 48, "GourdFarm": 56}
        for entry in self.GROUP_3:
            with self.subTest(rule=entry.rule):
                cases = [case for sample in samples(entry)
                         for case in sample.cases()]
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for case, _, scenarios, expect in cases],
                    expected[entry.rule])
                self.assertEqual(8 * sum(len(scenarios)
                                         for _, _, scenarios, _ in cases),
                                 counts[entry.rule])
                for case, made, _, expect in cases:
                    if expect == "fail":
                        self.assertIsNone(made.tiles, case)
                    else:
                        self.assertIsNotNone(made.tiles, case)
                tilings = {}
                for sample in samples(entry):
                    tilings.setdefault(getattr(sample, "gourd", None),
                                       set()).add(
                        sample.circuit().tiling_digest())
                for gourd, found in tilings.items():
                    self.assertEqual(len(found), 1, gourd)
                self.assertEqual(len(set().union(*tilings.values())),
                                 len(tilings))

    def test_the_module_docstring_says_what_the_third_group_answers(self):
        """What each answers and at what proof it is written, what a melon
        verdict shows, that CaneFarm builds no bamboo, and that the sorter
        declares its tiles."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                '``SmelterArray`` answers "auto-smelters"',
                '``CaneFarm`` answers "sugar cane, bamboo", which names it, '
                'for sugar cane alone',
                "``CaneFarm`` builds no bamboo",
                '``GourdFarm`` answers "melon, pumpkin"',
                "At the writer's default proof each is written only at "
                "``run`` or ``tiled``",
                'The two farms are refused at ``proof="static"`` as well',
                "its melon verdicts show each fruit grown and cut",
                "and not how many slices the chest holds",
                "``ItemSorter`` declares its tiles too"):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    #: The core set's fourth group, the flying machine and the display: two
    #: entries in two families, appended in this order after the third
    #: group's three (its design, section 5). The flyer's samples are every
    #: heading by sticky block by distance, eighteen layouts; the display's
    #: one digit on stone.
    GROUP_4 = (
        RuleEntry("FlyingMachine", "flying", "flyers",
                  tuple((("heading", heading), ("sticky", sticky),
                         ("distance", distance))
                        for heading in ("level", "up", "down")
                        for sticky in ("slime", "honey")
                        for distance in (1, 2, 3)),
                  "F (tiled)", ("slime and honey flying machines",)),
        RuleEntry("SevenSegment", "displays", "displays",
                  ((("casing", "minecraft:stone"),),), "F",
                  ("7-segment displays",)),
    )

    def test_the_flying_machine_and_display_entries(self):
        """The two follow the gourd farm, in the design's order, each in a
        family of its own that no earlier rule writes to, answering the row
        that names it, so :data:`ANSWERS` gains nothing for either. The
        flyer's entry is ``"F (tiled)"`` where its row keeps the plan's
        "F", and the display's ``"F"`` where its row keeps the plan's "F
        (tiled)": one digit is built, and a second is the circuit laid
        again. Each sample builds its rule as its constructor does, and
        the display, though the plan gives it a ``read``, gets none, the
        plan's list unmoved."""
        from heaton_voxel.craft.build.machines.displays import SevenSegment
        from heaton_voxel.craft.build.machines.flying import FlyingMachine

        names = [entry.rule for entry in RULES]
        start = names.index("GourdFarm") + 1
        self.assertEqual(RULES[start:start + len(self.GROUP_4)], self.GROUP_4)
        before = {entry.family for entry in RULES[:start]}
        self.assertEqual(before & {"flyers", "displays"}, set())
        for entry in self.GROUP_4:
            with self.subTest(rule=entry.rule):
                self.assertEqual([found.rule for found in RULES
                                  if found.family == entry.family],
                                 [entry.rule])
                self.assertEqual(entry.requested,
                                 (row(entry.rule).requested,))
                self.assertIn(entry.rule, row(entry.rule).rules)
                self.assertNotIn(entry.rule, ANSWERS)
                self.assertIs(rule_class(entry), getattr(machines, entry.rule))
        self.assertEqual(row("FlyingMachine").depth, "F")
        self.assertEqual(row("SevenSegment").depth, "F (tiled)")
        self.assertIn("SevenSegment", READ_RULES)
        self.assertFalse(hasattr(SevenSegment, "read"))
        self.assertIs(machines.FlyingMachine, FlyingMachine)
        self.assertIs(machines.SevenSegment, SevenSegment)
        self.assertEqual(samples(self.GROUP_4[0]), tuple(
            FlyingMachine(distance, heading=heading, sticky=sticky)
            for heading in FlyingMachine.HEADINGS
            for sticky in FlyingMachine.STICKIES
            for distance in FlyingMachine.DISTANCES))
        self.assertEqual(samples(self.GROUP_4[1]),
                         (SevenSegment(casing="minecraft:stone"),))

    def test_the_flying_machine_and_display_cases_and_tiles(self):
        """What the probe runs of the two: each flyer sample its own case
        to pass, asked ``trip``, and the level slime machine at distance 3
        its twin beside it to fail, so the family is 152 cases in eight
        frames; every flyer case's circuit declares its tiles but the
        twin's, and each heading and sticky block's three distances share
        one tiling digest, six tilings in all. The display is its digit to
        pass and its twin to fail, asked ``count``: 16 cases, no tiles."""
        entries = {entry.rule: entry for entry in RULES}
        flying = entries["FlyingMachine"]
        flyers, display = (
            [case for sample in samples(entries[rule])
             for case in sample.cases()]
            for rule in ("FlyingMachine", "SevenSegment"))
        expected = []
        for heading in ("level", "up", "down"):
            for sticky in ("slime", "honey"):
                for distance in (1, 2, 3):
                    case = f"flying_machine_{heading}_{sticky}_{distance}"
                    expected.append((case, "pass", ("trip",)))
                    if (heading, sticky, distance) == ("level", "slime", 3):
                        expected.append((f"{case}_twin", "fail", ("trip",)))
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in flyers], expected)
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in display],
            [("seven_segment", "pass", ("count",)),
             ("seven_segment_twin", "fail", ("count",))])
        for cases, count in ((flyers, 152), (display, 16)):
            self.assertEqual(8 * sum(len(scenarios)
                                     for _, _, scenarios, _ in cases), count)
        for case, made, _, expect in flyers:
            with self.subTest(case=case):
                self.assertEqual(made.tiles is None, expect == "fail")
        for case, made, _, _ in display:
            self.assertIsNone(made.tiles, case)
        tilings = {}
        for sample in samples(flying):
            tilings.setdefault((sample.heading, sample.sticky), set()).add(
                sample.circuit().tiling_digest())
        self.assertEqual(len(tilings), 6)
        for key, found in tilings.items():
            self.assertEqual(len(found), 1, key)
        self.assertEqual(len(set().union(*tilings.values())), 6)

    def test_the_module_docstring_says_what_the_fourth_group_answers(self):
        """What each answers, at what proof each is written, and what each
        is honest about: the flyer's top lever no stand reaches, its
        corridor kept empty and the limit a long flight meets at a seamed
        site; the display's codes 10 to 15 and its blink."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                '``FlyingMachine``, in the module ``flying`` and the family '
                '``flyers``, answers "slime and honey flying machines"',
                "it is written only at ``run`` or ``tiled``",
                "``allow_destruction=True``",
                "nothing to stand on",
                "its port is not walked to",
                "resting high that lever is the launch lever",
                "strands the engine one block short of the far dock",
                "pushed into the far lever and pops it",
                "62 blocks or more heading north or south",
                '``proof="static"`` is no way past it',
                "no run has taken that route",
                '``SevenSegment``, in the module ``displays`` and the family '
                '``displays``, answers "7-segment displays"',
                "codes 10 to 15 show 2 to 7",
                "a segment may blink for a fraction of a second while a "
                "lever changes",
                "It gets no ``read``",
                "both rows name their classes"):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    #: The later track's group 5, the rest of the doors: four entries in
    #: four families, appended in this order after the fourth group's two
    #: (its design, section 5), every sample at its defaults on stone.
    GROUP_5 = (
        RuleEntry("JebDoor", "flush", "jebs",
                  ((("casing", "minecraft:stone"),
                    ("leaf", "minecraft:smooth_stone")),), "F",
                  ("vault and Jeb doors, repeater cascade",)),
        RuleEntry("VaultDoor", "staged", "vaults",
                  ((("layers", 2), ("casing", "minecraft:stone"),
                    ("leaf", "minecraft:smooth_stone")),), "F",
                  ("vault and Jeb doors, repeater cascade",)),
        RuleEntry("PaintingDoor", "gallery", "paintings",
                  ((("casing", "minecraft:stone"),),), "F",
                  ("painting door",)),
        RuleEntry("BookKey", "bookkey", "bookkeys",
                  ((("casing", "minecraft:stone"),
                    ("face", "minecraft:bookshelf"),
                    ("leaf", "minecraft:bookshelf")),), "F",
                  ("bookshelf door", "combination locks")),
    )

    def test_the_fifth_group_entries(self):
        """The four follow the display, in the design's order, each in a
        family of its own that no other entry writes to, each answering
        rows that name it at their depth, so :data:`ANSWERS` gains nothing
        for any; and each sample builds its rule as its constructor does at
        its defaults."""
        from heaton_voxel.craft.build.machines.bookkey import BookKey
        from heaton_voxel.craft.build.machines.flush import JebDoor
        from heaton_voxel.craft.build.machines.gallery import PaintingDoor
        from heaton_voxel.craft.build.machines.staged import VaultDoor

        names = [entry.rule for entry in RULES]
        start = names.index("SevenSegment") + 1
        self.assertEqual(RULES[start:start + len(self.GROUP_5)], self.GROUP_5)
        before = {entry.family for entry in RULES[:start]}
        self.assertEqual(before & {"jebs", "vaults", "paintings", "bookkeys"},
                         set())
        for entry, made in zip(self.GROUP_5,
                               (JebDoor, VaultDoor, PaintingDoor, BookKey)):
            with self.subTest(rule=entry.rule):
                self.assertEqual([found.rule for found in RULES
                                  if found.family == entry.family],
                                 [entry.rule])
                for requested in entry.requested:
                    found, = [found for found in CATALOG
                              if found.requested == requested]
                    self.assertIn(entry.rule, found.rules)
                    self.assertEqual(found.depth, entry.depth)
                self.assertNotIn(entry.rule, ANSWERS)
                self.assertIs(rule_class(entry), made)
        jeb, vault, painting, book = (samples(entry)
                                      for entry in self.GROUP_5)
        self.assertEqual(jeb, (JebDoor(casing="minecraft:stone",
                                       leaf="minecraft:smooth_stone"),))
        self.assertEqual(vault, (VaultDoor(casing="minecraft:stone",
                                           leaf="minecraft:smooth_stone"),))
        self.assertEqual(painting, (PaintingDoor(casing="minecraft:stone"),))
        self.assertEqual(book, (BookKey(casing="minecraft:stone",
                                        face="minecraft:bookshelf",
                                        leaf="minecraft:bookshelf"),))

    def test_the_vault_door_and_painting_door_cases(self):
        """What the probe runs of the two the other tests here leave: the
        vault door to pass and its twin to fail, each asked ``stages``; the
        painting door, its fan and variants named in its id, to pass and
        its twin to fail, each asked ``hung``. Sixteen cases each in eight
        frames, every case of each family the rule's."""
        entries = {entry.rule: entry for entry in RULES}
        for rule, family, cases in (
                ("VaultDoor", "vaults",
                 [("vault_door", "pass", ("stages",)),
                  ("vault_door_twin", "fail", ("stages",))]),
                ("PaintingDoor", "paintings",
                 [("painting_door_tube_kebab_aztec", "pass", ("hung",)),
                  ("painting_door_tube_kebab_aztec_twin", "fail",
                   ("hung",))])):
            with self.subTest(rule=rule):
                sample, = samples(entries[rule])
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for case, _, scenarios, expect in sample.cases()],
                    cases)
                compiled = [case for case in _compiled()
                            if case.family == family]
                self.assertEqual(len(compiled), 16)
                self.assertEqual({case.rule for case in compiled},
                                 {case for case, _, _ in cases})

    def test_the_module_docstring_says_what_the_fifth_group_answers(self):
        """What each of the four answers, at what proof each is written,
        and what each twin does; that BookKey is built, its door written
        only at its key page; and that ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 5, the rest of the doors, adds four "
                "entries in four families of their own",
                '``JebDoor``, in the module ``flush`` and the family '
                '``jebs``, and ``VaultDoor``, in the module ``staged`` and '
                'the family ``vaults``, both answer "vault and Jeb doors, '
                'repeater cascade"',
                "a stone button on each side toggles it through one waxed "
                "copper bulb",
                "so each is written only at ``run``",
                "which the motion check refuses",
                "which no static check refuses and the game fails",
                '``PaintingDoor``, in the module ``gallery`` and the family '
                '``paintings``, answers "painting door"',
                "each case is judged on its assertions alone",
                'pair of variants is written at ``proof="static"``',
                "The same row's ``BookKey``, in the module ``bookkey`` and "
                "the family ``bookkeys``",
                "the door is written only at ``run`` and only at its key page",
                "The lock row's ``BookKey`` is the book key above",
                ":data:`ANSWERS` gains nothing for any of the four"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        self.assertNotIn("``BookKey`` is not built", doc)

    #: The later track's group 6, memory and arithmetic (its design,
    #: section 5): four entries appended after the fifth group's four, in
    #: that order, each in a family of its own, every sample on stone --
    #: the flip-flop with and without its lamp, the memory array's toggle
    #: rows of 2 and 3 and latch rows of 1, 2 and 3, the RAM, and the
    #: four-bit adder.
    GROUP_6 = (
        RuleEntry("TFlipFlop", "flipflops", "flipflops",
                  ((("lamp", True), ("casing", "minecraft:stone")),
                   (("lamp", False), ("casing", "minecraft:stone"))), "F",
                  ("T flip-flops",)),
        RuleEntry("MemoryArray", "memory", "memories",
                  ((("count", 2), ("casing", "minecraft:stone"),
                    ("cell", "toggle")),
                   (("count", 3), ("casing", "minecraft:stone"),
                    ("cell", "toggle")),
                   (("count", 1), ("casing", "minecraft:stone"),
                    ("cell", "latch")),
                   (("count", 2), ("casing", "minecraft:stone"),
                    ("cell", "latch")),
                   (("count", 3), ("casing", "minecraft:stone"),
                    ("cell", "latch"))), "F (tiled)",
                  ("memory cells, T flip-flop arrays, RAM",)),
        RuleEntry("Ram", "ram", "rams",
                  ((("casing", "minecraft:stone"),),), "F",
                  ("memory cells, T flip-flop arrays, RAM",)),
        RuleEntry("Calculator", "adders", "adders",
                  ((("bits", 4), ("casing", "minecraft:stone")),), "F",
                  ("calculators",)),
    )

    #: Each group-6 family's cases in eight frames, and its layouts: three
    #: of the flip-flop's (with its lamp, its twin, without its lamp), six
    #: of the memory array's (five samples and the latch twin), two each
    #: of the RAM's and the adder's (the rule and its twin).
    GROUP_6_CASES = {"flipflops": (24, 3), "memories": (48, 6),
                     "rams": (16, 2), "adders": (16, 2)}

    def test_the_sixth_group_entries(self):
        """The four follow the book key in the design's order, each in a
        family no entry before them writes to and no other entry shares,
        each answering a row whose expression starts with its name, so
        :data:`ANSWERS` gains nothing; the flip-flop's samples build the
        rule as its constructor does with and without its lamp."""
        from heaton_voxel.craft.build.machines.flipflops import TFlipFlop

        names = [entry.rule for entry in RULES]
        start = names.index("BookKey") + 1
        self.assertEqual(RULES[start:start + len(self.GROUP_6)], self.GROUP_6)
        before = {entry.family for entry in RULES[:start]}
        for entry in self.GROUP_6:
            with self.subTest(rule=entry.rule):
                self.assertNotIn(entry.family, before)
                self.assertEqual([found.rule for found in RULES
                                  if found.family == entry.family],
                                 [entry.rule])
                self.assertNotIn(entry.rule, ANSWERS)
                self.assertEqual(rule_class(entry).__name__, entry.rule)
                for requested in entry.requested:
                    self.assertEqual(row(entry.rule).requested, requested)
        entry = self.GROUP_6[0]
        found = row("TFlipFlop")
        self.assertEqual(found.requested, "T flip-flops")
        self.assertEqual(entry.requested, (found.requested,))
        self.assertEqual(found.depth, entry.depth)
        self.assertEqual(found.rules, ("TFlipFlop (bulb; dropper)",))
        self.assertIs(rule_class(entry), TFlipFlop)
        self.assertEqual(samples(entry),
                         (TFlipFlop("minecraft:stone"),
                          TFlipFlop("minecraft:stone", lamp=False)))

    def test_the_sixth_group_case_counts(self):
        """What the probe compiles of each of the four families, in eight
        frames: 24 cases of the flip-flop, 48 of the memory array, 16 of
        the RAM and 16 of the adder, over 3, 6, 2 and 2 layouts."""
        compiled = _compiled()
        for family, (cases, layouts) in self.GROUP_6_CASES.items():
            with self.subTest(family=family):
                found = [case for case in compiled if case.family == family]
                self.assertEqual(len(found), cases)
                self.assertEqual(len({case.pin for case in found}), layouts)

    def test_the_flip_flop_cases_and_tiles(self):
        """What the probe runs of the flip-flop: with its lamp the
        flip-flop to pass and its twin to fail, without it the bulb alone
        to pass, each asked ``toggle``: 24 cases in eight frames over three
        layouts. Only the flip-flop with its lamp declares tiles -- the
        toggle row at a count of 1 -- so the family's one tiling is at that
        count."""
        entry = self.GROUP_6[0]
        lamp, bare = samples(entry)
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for sample in (lamp, bare)
             for case, _, scenarios, expect in sample.cases()],
            [("t_flip_flop", "pass", ("toggle",)),
             ("t_flip_flop_twin", "fail", ("toggle",)),
             ("t_flip_flop_no_lamp", "pass", ("toggle",))])
        made = {case: circuit for sample in (lamp, bare)
                for case, circuit, _, _ in sample.cases()}
        self.assertEqual(made["t_flip_flop"].tiles.count, 1)
        self.assertIsNone(made["t_flip_flop_twin"].tiles)
        self.assertIsNone(made["t_flip_flop_no_lamp"].tiles)
        compiled = [case for case in _compiled()
                    if case.family == "flipflops"]
        self.assertEqual(len(compiled), 24)
        self.assertEqual({case.rule for case in compiled},
                         {"t_flip_flop", "t_flip_flop_twin",
                          "t_flip_flop_no_lamp"})
        self.assertEqual(len({case.pin for case in compiled}), 3)

    def test_the_module_docstring_says_what_the_sixth_group_answers(self):
        """What the flip-flop answers, that it owns the toggle row of one,
        at what proof it is written, what its twin does, that the dropper
        form is not built and why, and that ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 6, memory and arithmetic",
                '``TFlipFlop``, in the module ``flipflops`` and the family '
                '``flipflops``, answers "T flip-flops"',
                "its circuit declares the toggle tiling at a count of 1",
                "no other family runs a toggle row of one",
                "the dropper form is not built",
                "a bare pair does not toggle",
                "so it is written only at ``run``",
                "which no static check refuses and the game fails",
                ":data:`ANSWERS` gains nothing for it"):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    #: The RAM of group 6 (its design, sections 4.3 and 5): in the module
    #: ``ram`` and a family of its own, its one sample on stone.
    RAM = RuleEntry("Ram", "ram", "rams",
                    ((("casing", "minecraft:stone"),),), "F",
                    ("memory cells, T flip-flop arrays, RAM",))

    def test_the_ram_entry(self):
        """The RAM follows the flip-flop, in a family no other entry
        writes to, answering the row "memory cells, T flip-flop arrays,
        RAM", whose expression ``Ram`` is its name, so :data:`ANSWERS`
        gains nothing; written at "F" under that row's "F (tiled)", since
        it is no tiling. Its sample builds ``Ram(casing="minecraft:stone")``
        -- the casing keyword-only and with no default, so ``Ram()`` is a
        ``TypeError`` -- and the package exports the class."""
        from heaton_voxel.craft.build import machines
        from heaton_voxel.craft.build.machines.ram import Ram

        names = [entry.rule for entry in RULES]
        self.assertIn(self.RAM, RULES)
        self.assertGreater(names.index("Ram"), names.index("TFlipFlop"))
        self.assertEqual([found.rule for found in RULES
                          if found.family == "rams"], ["Ram"])
        found = row("Ram")
        self.assertEqual(self.RAM.requested, (found.requested,))
        self.assertIn("Ram", found.rules)
        self.assertEqual(found.depth, "F (tiled)")
        self.assertNotIn("Ram", ANSWERS)
        self.assertIs(rule_class(self.RAM), Ram)
        self.assertEqual(samples(self.RAM), (Ram(casing="minecraft:stone"),))
        with self.assertRaises(TypeError):
            Ram()
        with self.assertRaises(TypeError):
            Ram(4, 4, "minecraft:stone")
        self.assertIs(machines.Ram, Ram)
        self.assertIn("Ram", machines.__all__)

    def test_the_ram_cases(self):
        """What the probe runs of the RAM: the rule to pass and its twin to
        fail, each asked ``store``, in eight frames over two layouts: 16
        cases. It declares no tiles."""
        sample, = samples(self.RAM)
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in sample.cases()],
            [("ram", "pass", ("store",)), ("ram_twin", "fail", ("store",))])
        for _, circuit, _, _ in sample.cases():
            self.assertIsNone(circuit.tiles)
        compiled = [case for case in _compiled() if case.family == "rams"]
        self.assertEqual(len(compiled), 16)
        self.assertEqual({case.rule for case in compiled},
                         {"ram", "ram_twin"})
        self.assertEqual(len({case.pin for case in compiled}), 2)

    def test_the_module_docstring_says_what_the_ram_answers(self):
        """What the RAM answers, its one sample, at what proof it is
        written, what its twin does, and that ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                '``Ram``, in the module ``ram`` and the family ``rams``, '
                'answers the RAM of "memory cells, T flip-flop arrays, RAM"',
                '``Ram(casing="minecraft:stone")``',
                "the one size built",
                "so it is written only at ``run``",
                "which no static check refuses and the game fails. "
                ":data:`ANSWERS` gains nothing for it"):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    def test_the_memory_array_entry_and_cases(self):
        """The memory array answers the RAM's row by its first expression,
        at the row's "F (tiled)", between the flip-flop and the RAM; its
        samples are toggle rows of 2 and 3 and latch rows of 1, 2 and 3 on
        stone, and no toggle row of one, which is the flip-flop's layout.
        Each sample runs ``work``; the latch of one also runs its twin, to
        fail, which declares no tiles where every sample does."""
        from heaton_voxel.craft.build.machines.memory import MemoryArray

        entry = self.GROUP_6[1]
        self.assertEqual(self.GROUP_6[2], self.RAM)
        names = [found.rule for found in RULES]
        self.assertLess(names.index("TFlipFlop"), names.index("MemoryArray"))
        self.assertLess(names.index("MemoryArray"), names.index("Ram"))
        found = row("MemoryArray")
        self.assertIs(found, row("Ram"))
        self.assertEqual(found.rules, ("MemoryArray", "Ram"))
        self.assertEqual(found.depth, entry.depth)
        self.assertIs(rule_class(entry), MemoryArray)
        made = samples(entry)
        self.assertEqual(
            made,
            (MemoryArray(2, "minecraft:stone"),
             MemoryArray(3, "minecraft:stone"),
             MemoryArray(1, "minecraft:stone", cell="latch"),
             MemoryArray(2, "minecraft:stone", cell="latch"),
             MemoryArray(3, "minecraft:stone", cell="latch")))
        self.assertNotIn(MemoryArray(1, "minecraft:stone"), made)
        # A sample whose cases() is empty compiles to nothing, so a toggle
        # row of one listed in the catalog would pass every count unseen:
        # each sample the catalog itself lists, in all four families, must
        # offer a case of its own.
        for listed in RULES:
            if listed.family not in self.GROUP_6_CASES:
                continue
            for sample in samples(listed):
                with self.subTest(sample=sample):
                    self.assertTrue(sample.cases())
        cases = [case for sample in made for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in cases],
            [("memory_array_toggle_2", "pass", ("work",)),
             ("memory_array_toggle_3", "pass", ("work",)),
             ("memory_array_latch_1", "pass", ("work",)),
             ("memory_array_latch_1_twin", "fail", ("work",)),
             ("memory_array_latch_2", "pass", ("work",)),
             ("memory_array_latch_3", "pass", ("work",))])
        for case, circuit, _, expect in cases:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertIsNone(circuit.tiles)
                else:
                    self.assertIsNotNone(circuit.tiles)

    def test_the_toggle_and_latch_tilings_across_families(self):
        """The probe gathers a tiling's counts by its digest across
        families (fact 13), so the four families' samples declare two
        tilings and no more: the toggle row's at a count of 1 from
        ``flipflops`` -- the flip-flop with its lamp -- and at 2 and 3 from
        ``memories``, and the latch row's at 1, 2 and 3 from ``memories``.
        The RAM and the adder declare none, and neither does a twin."""
        tilings = {}
        for entry in RULES:
            if entry.family not in self.GROUP_6_CASES:
                continue
            for sample in samples(entry):
                for case, circuit, _, _ in sample.cases():
                    if circuit.tiles is None:
                        continue
                    tilings.setdefault(circuit.tiling_digest(), []).append(
                        (entry.family, circuit.tiles.count, case))
        self.assertEqual(len(tilings), 2)
        lamp, _ = samples(self.GROUP_6[0])
        digest = lamp.circuit().tiling_digest()
        self.assertEqual(sorted(tilings.pop(digest)),
                         [("flipflops", 1, "t_flip_flop"),
                          ("memories", 2, "memory_array_toggle_2"),
                          ("memories", 3, "memory_array_toggle_3")])
        latch, = tilings.values()
        self.assertEqual(sorted(latch),
                         [("memories", 1, "memory_array_latch_1"),
                          ("memories", 2, "memory_array_latch_2"),
                          ("memories", 3, "memory_array_latch_3")])

    def test_the_calculator_entry_and_cases(self):
        """The adder answers "calculators", whose expression
        ``Calculator(4)`` starts with its name, at the row's "F"; its one
        sample is ``Calculator(bits=4, casing="minecraft:stone")``, the
        rule and its twin each asked ``sums``, and it declares no tiles."""
        from heaton_voxel.craft.build.machines.adders import Calculator

        entry = self.GROUP_6[3]
        names = [found.rule for found in RULES]
        self.assertLess(names.index("Ram"), names.index("Calculator"))
        found = row("Calculator")
        self.assertEqual(found.requested, "calculators")
        self.assertEqual(found.rules, ("Calculator(4)",))
        self.assertEqual(found.depth, entry.depth)
        self.assertIs(rule_class(entry), Calculator)
        self.assertEqual(samples(entry),
                         (Calculator(4, casing="minecraft:stone"),))
        sample, = samples(entry)
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in sample.cases()],
            [("calculator", "pass", ("sums",)),
             ("calculator_twin", "fail", ("sums",))])
        for _, circuit, _, _ in sample.cases():
            self.assertIsNone(circuit.tiles)

    def test_the_package_lists_the_four_modules(self):
        """The machines package imports each of the four rules and exports
        it, and its docstring lists each module with its rule."""
        doc = " ".join(machines.__doc__.split())
        for module, rule in (("flipflops", "TFlipFlop"),
                             ("memory", "MemoryArray"),
                             ("ram", "Ram"), ("adders", "Calculator")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(doc, rf"\* ``{module}`` -- [^*]*``{rule}``")

    def test_the_module_docstring_says_what_the_memory_and_adder_answer(self):
        """What the memory array and the adder answer, why no memory array
        sample is a toggle row of one, at what proof each is written, what
        each twin does, and that ANSWERS gains nothing for either."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                '``MemoryArray``, in the module ``memory`` and the family '
                '``memories``, answers the memory cells and the T flip-flop '
                'arrays of "memory cells, T flip-flop arrays, RAM"',
                "No sample is a toggle row of one: that row's layout is "
                "``TFlipFlop``'s with its lamp, which the family "
                "``flipflops`` runs and owns, and the probe refuses one "
                "layout pinned at one frame by two families",
                "its count of 1 from ``flipflops`` and its counts of 2 and 3 "
                "from ``memories``",
                "so it is written only at ``run`` or ``tiled``",
                "the toggle row's twin is the flip-flop's",
                '``Calculator``, in the module ``adders`` and the family '
                '``adders``, answers "calculators"',
                '``Calculator(bits=4, casing="minecraft:stone")``',
                'it is written at ``proof="static"`` in another casing',
                "reads wrong at the first sum whose carry leaves bit 1",
                "the dropper form is not built"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 6"):
                    doc.index("The later track's group 7")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 4)

    #: The later track's group 7 elevator (its design, sections 4.1 and
    #: 5): in the module ``lifts`` and a family of its own, sampled at the
    #: rises the rule keeps for the game -- 1, 2 and 3, since the rule
    #: keeps rise 1 and says that below rise 3 the upper landing stands in
    #: the lower one's way -- each cased in stone with a smooth stone deck.
    ELEVATOR = RuleEntry("PistonElevator", "lifts", "lifts",
                         tuple((("rise", rise), ("casing", "minecraft:stone"),
                                ("deck", "minecraft:smooth_stone"))
                               for rise in (1, 2, 3)), "F (tiled)",
                         ("piston elevators",))

    def test_the_elevator_entry(self):
        """The elevator follows the adder, in a family no other entry
        writes to, answering "piston elevators", whose row names it, so
        :data:`ANSWERS` gains nothing; built tiled, it is written at
        "F (tiled)" under the row's "F". Its samples are the rule's own
        :attr:`RISES`, which are the tiling's counts: the rule keeps rise 1
        and says what the low landing is below rise 3, so the game is asked
        1, 2 and 3 and not 3, 4 and 5."""
        from heaton_voxel.craft.build.machines.lifts import PistonElevator
        from heaton_voxel.craft.build.machines.proof import TILED_COUNTS

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("PistonElevator"),
                         names.index("Calculator") + 1)
        entry, = [found for found in RULES if found.rule == "PistonElevator"]
        self.assertEqual(entry, self.ELEVATOR)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "lifts"], ["PistonElevator"])
        self.assertNotIn("PistonElevator", ANSWERS)
        found = row("PistonElevator")
        self.assertEqual(found.requested, "piston elevators")
        self.assertEqual(found.rules, ("PistonElevator",))
        self.assertEqual(found.depth, "F")
        self.assertIs(rule_class(entry), PistonElevator)
        self.assertEqual(PistonElevator.RISES, TILED_COUNTS)
        self.assertEqual(
            samples(entry),
            tuple(PistonElevator(rise, casing="minecraft:stone",
                                 deck="minecraft:smooth_stone")
                  for rise in PistonElevator.RISES))
        said = [" ".join(sample.describe().split())
                for sample in samples(entry)]
        for rise, words in zip(PistonElevator.RISES, said):
            with self.subTest(rise=rise):
                self.assertEqual(
                    "the lower landing cannot be stood on" in words,
                    rise < 3)

    def test_the_elevator_cases_and_tiles(self):
        """What the probe runs of the elevator: each rise its own case to
        pass, asked ``trip``, and at rise 3 its twin beside it to fail, so
        the family is 32 cases in eight frames over four layouts; each
        rise's circuit declares the one tiling at a count of its rise, and
        the twin none."""
        entry = self.ELEVATOR
        made = [case for sample in samples(entry) for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("piston_elevator_1", "pass", ("trip",)),
             ("piston_elevator_2", "pass", ("trip",)),
             ("piston_elevator_3", "pass", ("trip",)),
             ("piston_elevator_3_twin", "fail", ("trip",))])
        tilings = set()
        for case, circuit, _, expect in made:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(circuit.tiles.count, int(case[-1]))
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled() if case.family == "lifts"]
        self.assertEqual(len(compiled), 32)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            {(case.facing, case.mirrored) for case in compiled
             if case.rule == "piston_elevator_1"},
            {(case.facing, case.mirrored) for case in compiled
             if case.rule == "piston_elevator_3_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertEqual(
            Counter(case.expect for case in compiled),
            {"pass": 24, "fail": 8})
        self.assertTrue(all(case.positional for case in compiled))
        self.assertEqual({case.local.name for case in compiled}, {"trip"})

    def test_the_package_lists_the_lifts_module(self):
        """The machines package imports the elevator and exports it, and
        its docstring lists the module with its rule."""
        from heaton_voxel.craft.build.machines import lifts

        self.assertIn("PistonElevator", machines.__all__)
        self.assertIs(machines.PistonElevator, lifts.PistonElevator)
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``lifts`` -- [^*]*``PistonElevator``")

    def test_the_module_docstring_says_what_the_elevator_answers(self):
        """What the elevator answers, its samples and twin, why rise 1 is
        kept, at what proof it is written, that it is destructive, and that
        ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 7 adds ``PistonElevator``, in the "
                "module ``lifts`` and the family ``lifts``, which answers "
                '"piston elevators"',
                "Its samples are rises 1, 2 and 3",
                "its twin, at rise 3 alone, has a deck of white glazed "
                "terracotta",
                "a lift of any other rise is ``tiled``",
                "Rise 1 is kept",
                "where a rule refusing a rise under 3 would have asked the "
                "game 3, 4 and 5",
                "so it is written only at ``run`` or ``tiled``",
                "``allow_destruction=True``, from a worksite's builder"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 7"):
                    doc.index(":data:`ANSWERS` is where a written rule")]
        self.assertIn(":data:`ANSWERS` gains nothing for it: its row names "
                      "its class", group)

    #: The later track's group 7 4x4 door (its design, sections 4.2 and
    #: 5): one sample, casing stone and leaves of smooth stone, in the
    #: module ``door4`` and a family of its own.
    DOOR4 = RuleEntry("PistonDoor4", "door4", "doors4",
                      ((("casing", "minecraft:stone"),
                        ("leaf", "minecraft:smooth_stone")),), "F",
                      ("piston door 4×4",))

    #: The 4x4 door's layout digest, the verdicts' key: what its
    #: development runs at 26.4 ran in all eight frames, 32 copies of 32,
    #: shut at ``closed`` 15 and open at ``opened`` 16, and what the
    #: family ``doors4``'s run asks again at every hash class and seamed
    #: residue. A change to the layout moves it, and that is a rerun.
    DOOR4_PIN = ("41c7a5fad0e0ea3878fcb61972919afd84b7790df302ad8d1bd35e7b"
                 "58598e74")

    def test_the_piston_door_4x4_entry(self):
        """The 4x4 door follows the elevator, in a family no other entry
        writes to. It answers the row "piston door 4×4", which writes it
        ``PistonDoor(4,4)`` -- the row's own text, no space, as the 3x3's
        is -- and which :data:`ANSWERS` says it is, at that row's depth,
        and :func:`row` finds that row by its class name; its sample builds
        the rule, whose cases are the door and its twin."""
        from heaton_voxel.craft.build.machines.door4 import PistonDoor4

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("PistonDoor4"),
                         names.index("PistonElevator") + 1)
        entry, = [found for found in RULES if found.rule == "PistonDoor4"]
        self.assertEqual(entry, self.DOOR4)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "doors4"], ["PistonDoor4"])
        self.assertEqual(ANSWERS["PistonDoor4"], ("PistonDoor(4,4)",))
        self.assertIs(row("PistonDoor4"), row("PistonDoor(4,4)"))
        self.assertEqual(row("PistonDoor4").requested, "piston door 4×4")
        self.assertEqual(row("PistonDoor4").depth, entry.depth)
        self.assertIs(rule_class(entry), PistonDoor4)
        self.assertEqual(samples(entry), (PistonDoor4(
            casing="minecraft:stone", leaf="minecraft:smooth_stone"),))
        self.assertEqual([(case, expect) for case, _, _, expect
                          in samples(entry)[0].cases()],
                         [("piston_door_4x4", "pass"),
                          ("piston_door_4x4_twin", "fail")])

    def test_the_door4_cases_pin_the_run_layout(self):
        """What the probe runs of the 4x4 door: the door and its twin in
        eight frames, 16 cases over two layouts, the door's pinned at the
        digest its development runs ran, asked ``toggle`` and measured at
        ``closed`` 15 and ``opened`` 16 by the rule's arithmetic; every
        case positional, so the family's run stands all 256 hash classes."""
        from heaton_voxel.craft.build.machines.door4 import PistonDoor4

        sample, = samples(self.DOOR4)
        self.assertEqual(sample.circuit().layout_digest(), self.DOOR4_PIN)
        self.assertNotEqual(sample.twin().layout_digest(), self.DOOR4_PIN)
        timing = PistonDoor4.arithmetic()
        self.assertEqual((timing["closed"], timing["opened"]), (15, 16))
        self.assertEqual([[step.name for step in scenario.steps
                           if isinstance(step, Still)]
                          for scenario in sample.scenarios()],
                         [["closed", "opened"]])
        compiled = [case for case in _compiled() if case.family == "doors4"]
        self.assertEqual(len(compiled), 16)
        self.assertEqual({case.pin for case in compiled},
                         {self.DOOR4_PIN, sample.twin().layout_digest()})
        self.assertEqual(
            Counter((case.rule, case.expect) for case in compiled),
            {("piston_door_4x4", "pass"): 8,
             ("piston_door_4x4_twin", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))
        self.assertEqual({case.local.name for case in compiled}, {"toggle"})

    def test_the_package_lists_the_door4_module(self):
        """The machines package imports the 4x4 door and exports it, and
        its docstring lists the module with its rule."""
        from heaton_voxel.craft.build.machines import door4

        self.assertIn("PistonDoor4", machines.__all__)
        self.assertIs(machines.PistonDoor4, door4.PistonDoor4)
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``door4`` -- [^*]*``PistonDoor4``")

    def test_the_module_docstring_says_what_the_4x4_door_answers(self):
        """What the 4x4 door answers and under which name, why it is a
        class of its own, its obsidian, its cases and measures, and at what
        proof it is written."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The same group adds ``PistonDoor4``, in the module "
                "``door4`` and the family ``doors4``, which answers "
                '"piston door 4×4", whose row writes it ``PistonDoor(4,4)``',
                ":data:`ANSWERS` records it as that row's "
                "``PistonDoor(4,4)``, which ``PistonDoor(4, 4, ...)`` "
                "refuses naming it",
                "the threshold and face round its middle columns obsidian "
                "whatever the casing",
                "the lower east front piston not sticky",
                "all 256 hash classes and 16 seamed residues",
                "shut it 15 ticks after the pull and opened it 16 after "
                "the push back",
                'so ``proof="static"`` refuses it'):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    #: The later track's group 7 bolt (its design, sections 4.3 and 5): in
    #: the module ``bolts`` and a family of its own, sampled at the rule's
    #: :attr:`LENGTHS`, 8, 12 and 16, cased in stone. Its tile is four
    #: pushers, so those lengths are the tiling's counts 1, 2 and 3, and the
    #: lengths 8 and 16 the design asks the game to run are among them:
    #: four layouts with the twin and 32 cases, where the design's count,
    #: three counts and two lengths besides, was six and 48.
    BOLT = RuleEntry("PistonBolt", "bolts", "bolts",
                     tuple((("length", length), ("casing", "minecraft:stone"))
                           for length in (8, 12, 16)), "F (tiled)",
                     ("piston bolts",))

    #: The bolt's tiling digest, one at every length, as
    #: ``tests/test_piston_bolt.py`` pins it.
    BOLT_TILING = ("512763379a921627f30dee9a233c646577a9d35417e5e1058add67f6"
                   "5a3b456e")

    def test_the_bolt_entry(self):
        """The bolt follows the 4x4 door, in a family no other entry writes
        to, answering "piston bolts", whose row names it, so
        :data:`ANSWERS` gains nothing; built tiled, it is written at
        "F (tiled)" under the row's "F". Its samples are the rule's own
        :attr:`LENGTHS`, the tiling's counts 1, 2 and 3, and hold the
        lengths 8 and 16 the design asks the game to run."""
        from heaton_voxel.craft.build.machines.bolts import PistonBolt

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("PistonBolt"),
                         names.index("PistonDoor4") + 1)
        entry, = [found for found in RULES if found.rule == "PistonBolt"]
        self.assertEqual(entry, self.BOLT)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "bolts"], ["PistonBolt"])
        self.assertNotIn("PistonBolt", ANSWERS)
        found = row("PistonBolt")
        self.assertEqual(found.requested, "piston bolts")
        self.assertEqual(found.rules, ("PistonBolt",))
        self.assertEqual(found.depth, "F")
        self.assertIs(rule_class(entry), PistonBolt)
        self.assertEqual(PistonBolt.LENGTHS, (8, 12, 16))
        self.assertTrue({8, 16} <= set(PistonBolt.LENGTHS))
        self.assertEqual(
            samples(entry),
            tuple(PistonBolt(length, casing="minecraft:stone")
                  for length in PistonBolt.LENGTHS))

    def test_the_bolt_cases_and_tiles(self):
        """What the probe runs of the bolt: each length its own case to
        pass, asked ``bolt``, and at length 8 its twin beside it to fail,
        so the family is 32 cases in eight frames over four layouts; each
        length's circuit declares the one tiling at a count of a quarter of
        its length less one, and the twin none."""
        made = [case for sample in samples(self.BOLT)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("piston_bolt_8", "pass", ("bolt",)),
             ("piston_bolt_8_twin", "fail", ("bolt",)),
             ("piston_bolt_12", "pass", ("bolt",)),
             ("piston_bolt_16", "pass", ("bolt",))])
        tilings = set()
        for case, circuit, _, expect in made:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertIsNone(circuit.tiles)
                    continue
                length = int(case.rsplit("_", 1)[1])
                self.assertEqual(circuit.tiles.count, length // 4 - 1)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        self.assertEqual(tilings, {self.BOLT_TILING})
        compiled = [case for case in _compiled() if case.family == "bolts"]
        self.assertEqual(len(compiled), 32)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter(case.expect for case in compiled),
            {"pass": 24, "fail": 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))
        self.assertEqual({case.local.name for case in compiled}, {"bolt"})

    def test_the_package_lists_the_bolts_module(self):
        """The machines package imports the bolt and exports it, and its
        docstring lists the module with its rule."""
        from heaton_voxel.craft.build.machines import bolts

        self.assertIn("PistonBolt", machines.__all__)
        self.assertIs(machines.PistonBolt, bolts.PistonBolt)
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``bolts`` -- [^*]*``PistonBolt``")

    def test_the_module_docstring_says_what_the_bolt_answers(self):
        """What the bolt answers, its samples and twin, that the lengths it
        was admitted at are run samples, at what proof it is written, and
        that ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The same group adds ``PistonBolt``, in the module "
                "``bolts`` and the family ``bolts``, which answers "
                '"piston bolts", whose row names it, rail-less',
                "its lengths 8, 12 and 16, its "
                ":attr:`~.bolts.PistonBolt.LENGTHS`, are the tiling's "
                "counts 1, 2 and 3",
                "the tick that admitted it is a vendored record and not a "
                "``tiled`` promise",
                "Its twin, at length 8 alone, has its second east pusher "
                "turned away from the track",
                'so it is written only at ``run`` or ``tiled``, and '
                '``proof="static"`` refuses it'):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The same group adds ``PistonBolt``"):
                    doc.index(":data:`ANSWERS` is where a written rule")]
        self.assertIn(":data:`ANSWERS` gains nothing for it: its row names "
                      "its class", group)

    #: The later track's group 8 sequencer (its design, sections 4.1 and
    #: 5): in the module ``music`` and the family ``notes``, its one sample
    #: the rule's own ``SAMPLE`` tune, named by :class:`Own` since the
    #: catalog imports no rule, cased in stone, at the row's own depth.
    NOTES = RuleEntry("NoteSequencer", "music", "notes",
                      ((("tune", Own("SAMPLE")),
                        ("casing", "minecraft:stone")),),
                      "F for timing; sound is unobservable",
                      ("note block music",))

    #: The group's firework show (its design, sections 4.2 and 5): in the
    #: module ``fireworks`` and the family ``shows``, its one sample the
    #: rule's own ``SAMPLE`` show, cased in stone.
    SHOWS = RuleEntry("FireworkShow", "fireworks", "shows",
                      ((("volleys", Own("SAMPLE")),
                        ("casing", "minecraft:stone")),), "F",
                      ("fireworks displays",))

    def test_the_note_sequencer_entry(self):
        """The sequencer follows the bolt, in a family no other entry
        writes to, answering "note block music", whose row names it, so
        :data:`ANSWERS` gains nothing; its depth is the row's own, "F for
        timing; sound is unobservable". Its one sample is the rule's own
        :attr:`SAMPLE` tune on stone, read off the class as the sample is
        built, so the catalog spells no tune of its own."""
        from heaton_voxel.craft.build.machines.music import NoteSequencer

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("NoteSequencer"),
                         names.index("PistonBolt") + 1)
        entry, = [found for found in RULES if found.rule == "NoteSequencer"]
        self.assertEqual(entry, self.NOTES)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "notes"], ["NoteSequencer"])
        self.assertNotIn("NoteSequencer", ANSWERS)
        found = row("NoteSequencer")
        self.assertEqual(found.requested, "note block music")
        self.assertEqual(found.rules, ("NoteSequencer",))
        self.assertEqual(found.depth, entry.depth)
        self.assertIs(rule_class(entry), NoteSequencer)
        sample, = samples(entry)
        self.assertEqual(sample, NoteSequencer(NoteSequencer.SAMPLE,
                                               casing="minecraft:stone"))
        self.assertEqual(sample.tune, NoteSequencer.SAMPLE)
        self.assertEqual(sample.ticks, (2, 6, 14, 20, 32, 34, 50, 60))

    def test_the_firework_show_entry(self):
        """The show follows the sequencer, in a family no other entry
        writes to, answering "fireworks displays", whose row names it, so
        :data:`ANSWERS` gains nothing, at the row's "F". Its one sample is
        the rule's own :attr:`SAMPLE` show on stone, whose rockets are
        contents values the catalog cannot spell."""
        from heaton_voxel.craft.build.machines.fireworks import FireworkShow

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("FireworkShow"),
                         names.index("NoteSequencer") + 1)
        entry, = [found for found in RULES if found.rule == "FireworkShow"]
        self.assertEqual(entry, self.SHOWS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "shows"], ["FireworkShow"])
        self.assertNotIn("FireworkShow", ANSWERS)
        found = row("FireworkShow")
        self.assertEqual(found.requested, "fireworks displays")
        self.assertEqual(found.rules, ("FireworkShow",))
        self.assertEqual(found.depth, entry.depth)
        self.assertIs(rule_class(entry), FireworkShow)
        sample, = samples(entry)
        self.assertEqual(sample, FireworkShow(FireworkShow.SAMPLE,
                                              casing="minecraft:stone"))
        self.assertEqual(sample.volleys, FireworkShow.SAMPLE)
        self.assertEqual(sample.ticks, (4, 10, 20, 28, 42))
        self.assertEqual(sample.unmeasured, ())

    def test_the_sequencer_and_show_cases(self):
        """What the probe runs of each: its sample and its twin in eight
        frames, 16 cases over two layouts a family, the sample's layout its
        own circuit's and the twin's its twin's; neither holds dust or a
        piston, so no case is positional and one copy an execution covers
        every site. The sequencer is asked ``play`` and its twin fails at
        beat 4; the show is asked ``show`` and its twin fails at volley
        3."""
        for entry, family, name, scenario in (
                (self.NOTES, "notes", "note_sequencer", "play"),
                (self.SHOWS, "shows", "firework_show", "show")):
            with self.subTest(family=family):
                sample, = samples(entry)
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for case, _, scenarios, expect in sample.cases()],
                    [(name, "pass", (scenario,)),
                     (f"{name}_twin", "fail", (scenario,))])
                compiled = [case for case in _compiled()
                            if case.family == family]
                self.assertEqual(len(compiled), 16)
                self.assertEqual({case.pin for case in compiled},
                                 {sample.circuit().layout_digest(),
                                  sample.twin().layout_digest()})
                self.assertEqual(
                    Counter((case.rule, case.expect) for case in compiled),
                    {(name, "pass"): 8, (f"{name}_twin", "fail"): 8})
                self.assertEqual(len({(case.facing, case.mirrored)
                                      for case in compiled}), 8)
                self.assertFalse(any(case.positional for case in compiled))
                self.assertEqual({case.local.name for case in compiled},
                                 {scenario})
                for _, circuit, _, _ in sample.cases():
                    self.assertIsNone(circuit.tiles)
        notes, = samples(self.NOTES)
        shows, = samples(self.SHOWS)
        self.assertEqual(notes.twin_beat, 4)
        self.assertEqual(shows.twin_volley, 3)

    def test_the_groups_three_families_are_72_cases_over_9_layouts(self):
        """The group's catalog adds three families, ``notes``, ``shows``
        and ``bamboos``, written to by no other entry: 16, 16 and 40 cases,
        72 in all, over 2, 2 and 5 layouts, 9 in all -- the counts the
        group's design gives its runs."""
        families = ("notes", "shows", "bamboos")
        compiled = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in compiled),
                         {"notes": 16, "shows": 16, "bamboos": 40})
        self.assertEqual(len(compiled), 72)
        self.assertEqual(len({case.pin for case in compiled}), 9)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"notes": ["NoteSequencer"], "shows": ["FireworkShow"],
             "bamboos": ["BambooFarm"]})
        names = [entry.rule for entry in RULES]
        start = names.index("PistonBolt") + 1
        self.assertEqual(names[start:start + 3],
                         ["NoteSequencer", "FireworkShow", "BambooFarm"])

    def test_the_package_lists_the_groups_modules(self):
        """The machines package imports the sequencer and the show and
        exports each, and its docstring lists each module with its rule,
        and the spine they share beside them."""
        doc = " ".join(machines.__doc__.split())
        for module, rule in (("music", "NoteSequencer"),
                             ("fireworks", "FireworkShow")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(doc, rf"\* ``{module}`` -- [^*]*``{rule}``")
        self.assertRegex(doc, r"\* ``sequence`` -- the spine two rules "
                              r"share")

    def test_the_module_docstring_says_what_the_sequencer_and_show_answer(
            self):
        """What the sequencer and the show answer, that each sample is the
        rule's own, named by :class:`Own`, what each twin does, at what
        proof each is written, that the sequencer has no ``read`` though
        :data:`READ_RULES` lists it, and that ANSWERS gains nothing."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 8 adds ``NoteSequencer``, in the "
                "module ``music`` and the family ``notes``, which answers "
                '"note block music"',
                ":attr:`~.music.NoteSequencer.SAMPLE`, an original figure "
                "of eight beats",
                'its entry names as ``Own("SAMPLE")`` (:class:`Own`), '
                "since the catalog imports no rule",
                "the line with the repeater before beat 4 turned round",
                'the row\'s, "F for timing; sound is unobservable"',
                "It gets no ``read``, as no rule of the program has one, "
                "though :data:`READ_RULES`, the plan's text, lists it",
                "The same group adds ``FireworkShow``, in the module "
                "``fireworks`` and the family ``shows``, which answers "
                '"fireworks displays"',
                "the line with the repeater before volley 3 turned round",
                "the rockets in the air are not counted",
                'any other show at ``proof="static"``'):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 8"):
                    doc.index("The same group adds ``BambooFarm``")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)
        self.assertIn("NoteSequencer", READ_RULES)

    def test_an_own_value_is_read_off_the_rule(self):
        """A sample's :class:`Own` value is the rule's class attribute of
        that name, read as the sample is built; any other value is passed
        as it is, and an :class:`Own` the class does not hold is an
        ``NBTError`` naming the rule."""
        name = f"{catalog.__package__}._catalog_test_own"
        module = types.ModuleType(name)

        class Sample:
            TUNE = ("a", "b")
            _HIDDEN = ("d",)
            __slots__ = ("made",)

            class Nested:
                pass

            def __init__(self, *, tune=(), casing="minecraft:smooth_stone"):
                self.made = (tune, casing)

            def cases(self):
                return ()

            @property
            def shown(self):
                return ()

        module.Sample = Sample
        entry = RuleEntry("Sample", "_catalog_test_own", "samples",
                          ((("tune", Own("TUNE")),
                            ("casing", "minecraft:stone")),
                           (("tune", ("c",)),)), "F", ())
        with mock.patch.dict(sys.modules, {name: module}):
            self.assertEqual([made.made for made in samples(entry)],
                             [(("a", "b"), "minecraft:stone"),
                              (("c",), "minecraft:smooth_stone")])
            for missing in (Own("NOPE"), Own("not a name"), Own(3)):
                with self.subTest(missing=missing):
                    with self.assertRaises(NBTError) as caught:
                        samples(entry._replace(
                            samples=((("tune", missing),),)))
                    self.assertIn("'Sample'", str(caught.exception))
                    self.assertIn("no attribute of its class",
                                  str(caught.exception))
            for unfit in (Own("_HIDDEN"), Own("__init__"), Own("cases"),
                          Own("Nested"), Own("made"), Own("shown")):
                with self.subTest(unfit=unfit):
                    with self.assertRaises(NBTError) as caught:
                        samples(entry._replace(
                            samples=((("tune", unfit),),)))
                    self.assertIn("'Sample'", str(caught.exception))
                    self.assertIn("no public data attribute of its class",
                                  str(caught.exception))
        self.assertIn("Own", catalog.__all__)
        hash(self.NOTES.samples)

    #: The later track's group 8 bamboo farm (its design, sections 4.3 and
    #: 5): in the module ``bamboo`` and the family ``bamboos``, sampled at
    #: the rule's :attr:`UNITS`, 1, 2, 3 and 7, cased in stone.
    BAMBOO = RuleEntry("BambooFarm", "bamboo", "bamboos",
                       tuple((("count", count), ("casing", "minecraft:stone"))
                             for count in (1, 2, 3, 7)), "F (tiled)",
                       ("sugar cane, bamboo",))

    def test_the_bamboo_farm_entry(self):
        """The bamboo farm follows the show, in a family no other entry
        writes to. It answers "sugar cane, bamboo" for bamboo, beside the
        cane farm: the row names ``CaneFarm`` alone and its text does not
        move, so :data:`ANSWERS` records ``BambooFarm`` as that row's
        ``CaneFarm``, and :func:`row` finds the one row by either name.
        Built tiled, it is written at "F (tiled)", the row's depth; its
        samples are the rule's own :attr:`UNITS`, the far end 7, its
        :attr:`MOST`, among them."""
        from heaton_voxel.craft.build.machines.bamboo import BambooFarm

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("BambooFarm"),
                         names.index("FireworkShow") + 1)
        entry, = [found for found in RULES if found.rule == "BambooFarm"]
        self.assertEqual(entry, self.BAMBOO)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "bamboos"], ["BambooFarm"])
        self.assertEqual(ANSWERS["BambooFarm"], ("CaneFarm",))
        self.assertIs(row("BambooFarm"), row("CaneFarm"))
        found = row("BambooFarm")
        self.assertEqual(found.requested, "sugar cane, bamboo")
        self.assertEqual(found.rules, ("CaneFarm",))
        self.assertEqual(found.depth, entry.depth)
        self.assertEqual([found.rule for found in RULES
                          if "sugar cane, bamboo" in found.requested],
                         ["CaneFarm", "BambooFarm"])
        self.assertIs(rule_class(entry), BambooFarm)
        self.assertEqual(BambooFarm.UNITS, (1, 2, 3, 7))
        self.assertEqual(BambooFarm.UNITS[-1], BambooFarm.MOST)
        self.assertEqual(
            samples(entry),
            tuple(BambooFarm(count, casing="minecraft:stone")
                  for count in BambooFarm.UNITS))

    def test_the_bamboo_farm_cases_take_the_rules_own(self):
        """What the probe runs of the farm are each sample's own
        ``cases()``: each count its case to pass, asked ``harvest`` with a
        pose of every arm out and home in each of its three rounds, and at
        1 unit its twin beside it to fail, asked the rule's
        ``twin_scenarios()`` -- the same steps less the six poses -- and
        never its ``scenarios()``, whose poses would show the stalk's
        growth with no piston seen to travel, which gate 8 refuses. Each
        count's circuit declares the one tiling at a count of its units,
        and the twin none."""
        made = [(sample, case) for sample in samples(self.BAMBOO)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("bamboo_farm_1", "pass", ("harvest",)),
             ("bamboo_farm_1_twin", "fail", ("harvest",)),
             ("bamboo_farm_2", "pass", ("harvest",)),
             ("bamboo_farm_3", "pass", ("harvest",)),
             ("bamboo_farm_7", "pass", ("harvest",))])
        poses = [f"{kind}_{r}" for r in range(3) for kind in ("out", "home")]
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                taken = [step.name for scenario in scenarios
                         for step in scenario.steps
                         if isinstance(step, Snapshot)]
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertNotEqual(scenarios, sample.scenarios())
                    self.assertEqual(taken, ["rest"])
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(taken, ["rest"] + poses)
                self.assertEqual(circuit.tiles.count, sample.count)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled() if case.family == "bamboos"]
        self.assertEqual(len(compiled), 40)
        self.assertEqual(len({case.pin for case in compiled}), 5)
        self.assertEqual(
            Counter(case.expect for case in compiled),
            {"pass": 32, "fail": 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))
        self.assertEqual({case.local.name for case in compiled}, {"harvest"})
        twin = [case for case in compiled
                if case.rule == "bamboo_farm_1_twin"]
        self.assertEqual(len(twin), 8)
        for case in twin:
            self.assertEqual([step.name for step in case.local.steps
                              if isinstance(step, Snapshot)], ["rest"])

    def test_the_package_lists_the_bamboo_module(self):
        """The machines package imports the bamboo farm and exports it, and
        its docstring lists the module with its rule."""
        from heaton_voxel.craft.build.machines import bamboo

        self.assertIn("BambooFarm", machines.__all__)
        self.assertIs(machines.BambooFarm, bamboo.BambooFarm)
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``bamboo`` -- [^*]*``BambooFarm``")

    def test_the_module_docstring_says_what_the_bamboo_farm_answers(self):
        """What the bamboo farm answers and under which name, its samples,
        that its cases are the rule's own and its twin asked the twin's
        scenarios, at what proof it is written, and that the observer farm
        was measured and is not built."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The same group adds ``BambooFarm``, in the "
                "module ``bamboo`` and the family ``bamboos``, which "
                'answers "sugar cane, bamboo" for bamboo, beside '
                "``CaneFarm``",
                ":data:`ANSWERS` records ``BambooFarm`` as that row's "
                "``CaneFarm``",
                "its samples the rule's :attr:`~.bamboo.BambooFarm.UNITS`, "
                "1, 2, 3 and 7 units cased in stone",
                "4, 5 and 6 are ``tiled``",
                "Each sample's cases are the rule's own ``cases()``",
                "asked ``twin_scenarios()``, the same steps less the six "
                "poses",
                '``proof="static"`` writes it at 1 unit only',
                "The farm fired by an observer watching each stalk",
                "was measured by the group's prototype",
                "and is not built",
                "``CaneFarm`` builds no bamboo -- the row's \"bamboo\" is "
                "left to a rule of its own, ``BambooFarm``"):
            with self.subTest(words=words):
                self.assertIn(words, doc)

    #: The later track's group 9 item elevator (its design, sections 4.1
    #: and 5): in the module ``droppers`` and the family ``droppers``,
    #: sampled at the rule's :attr:`UNITS`, 1, 2 and 3, cased in stone.
    DROPPERS = RuleEntry("DropperElevator", "droppers", "droppers",
                         tuple((("count", count),
                                ("casing", "minecraft:stone"))
                               for count in (1, 2, 3)), "F (tiled)",
                         ("water streams, item elevators",))

    #: The same group's harvester (its design, sections 4.2 and 5): in the
    #: module ``harvester`` and the family ``harvesters``, sampled at the
    #: rule's :attr:`UNITS`, 1, 2, 3 and 14, cased in stone.
    HARVESTER = RuleEntry("PistonHarvester", "harvester", "harvesters",
                          tuple((("count", count),
                                 ("casing", "minecraft:stone"))
                                for count in (1, 2, 3, 14)), "F (tiled)",
                          ("piston over a row",))

    def test_the_dropper_elevator_entry(self):
        """The item elevator follows the bamboo farm, in a family no other
        entry writes to. It answers "water streams, item elevators", whose
        row names it, so :data:`ANSWERS` gains nothing; the row's
        ``ItemStream`` and ``BubbleLift``, tranche C's, are answered by
        entries of their own since the later track's group 12, so the row
        is answered by all three. Built tiled, it is written at "F (tiled)"
        under the row's "F"; its samples are the rule's own
        :attr:`UNITS`."""
        from heaton_voxel.craft.build.machines.droppers import (
            DropperElevator)

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("DropperElevator"),
                         names.index("BambooFarm") + 1)
        entry, = [found for found in RULES
                  if found.rule == "DropperElevator"]
        self.assertEqual(entry, self.DROPPERS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "droppers"], ["DropperElevator"])
        self.assertNotIn("DropperElevator", ANSWERS)
        found = row("DropperElevator")
        self.assertEqual(found.requested, "water streams, item elevators")
        self.assertEqual(found.rules,
                         ("ItemStream", "DropperElevator", "BubbleLift"))
        self.assertEqual(found.depth, "F")
        self.assertIs(row("ItemStream"), found)
        self.assertIs(row("BubbleLift"), found)
        self.assertEqual([found.rule for found in RULES
                          if "water streams, item elevators"
                          in found.requested],
                         ["DropperElevator", "ItemStream", "BubbleLift"])
        for named in ("ItemStream", "BubbleLift"):
            with self.subTest(named=named):
                self.assertNotIn(named, ANSWERS)
                self.assertFalse(any(named in expressions
                                     for expressions in ANSWERS.values()))
        self.assertIs(rule_class(entry), DropperElevator)
        self.assertEqual(DropperElevator.UNITS, (1, 2, 3))
        self.assertEqual(DropperElevator.MOST, 20)
        self.assertEqual(
            samples(entry),
            tuple(DropperElevator(count, casing="minecraft:stone")
                  for count in DropperElevator.UNITS))

    def test_the_dropper_elevator_cases_take_the_rules_own(self):
        """What the probe runs of the lift are each sample's own
        ``cases()``: each count its case to pass, asked ``lift``, at 2
        units alone ``restart`` beside it, and at 1 unit its twin to fail,
        asked the rule's ``twin_scenarios()``. So the family is 24 lift
        cases, 8 restarts and 8 twins, 40 in eight frames over four
        layouts; each count's circuit declares the one tiling at a count of
        its units, and the twin none."""
        made = [(sample, case) for sample in samples(self.DROPPERS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("dropper_elevator_1", "pass", ("lift",)),
             ("dropper_elevator_1_twin", "fail", ("lift",)),
             ("dropper_elevator_2", "pass", ("lift", "restart")),
             ("dropper_elevator_3", "pass", ("lift",))])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(circuit.tiles.count, sample.count)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "droppers"]
        self.assertEqual(len(compiled), 40)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("lift", "pass"): 24, ("restart", "pass"): 8,
             ("lift", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled
             if case.local.name == "restart"}, {"dropper_elevator_2"})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"dropper_elevator_1_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))

    def test_the_harvester_entry(self):
        """The harvester follows the item elevator, in a family no other
        entry writes to, answering "piston over a row", whose row names it,
        so :data:`ANSWERS` gains nothing; built tiled, it is written at
        "F (tiled)" under the row's "F". Its samples are the rule's own
        :attr:`UNITS`, the far end 14, its :attr:`MOST`, among them, each
        of nether wart, the rule's default crop."""
        from heaton_voxel.craft.build.machines.harvester import (
            PistonHarvester)

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("PistonHarvester"),
                         names.index("DropperElevator") + 1)
        entry, = [found for found in RULES
                  if found.rule == "PistonHarvester"]
        self.assertEqual(entry, self.HARVESTER)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "harvesters"],
                         ["PistonHarvester"])
        self.assertNotIn("PistonHarvester", ANSWERS)
        found = row("PistonHarvester")
        self.assertEqual(found.requested, "piston over a row")
        self.assertEqual(found.rules, ("PistonHarvester",))
        self.assertEqual(found.depth, "F")
        self.assertIs(rule_class(entry), PistonHarvester)
        self.assertEqual(PistonHarvester.UNITS, (1, 2, 3, 14))
        self.assertEqual(PistonHarvester.UNITS[-1], PistonHarvester.MOST)
        self.assertEqual(
            samples(entry),
            tuple(PistonHarvester(count, casing="minecraft:stone",
                                  crop="minecraft:nether_wart")
                  for count in PistonHarvester.UNITS))

    def test_the_harvester_cases_take_the_rules_own(self):
        """What the probe runs of the harvester are each sample's own
        ``cases()``: each count its case to pass, asked ``harvest`` with a
        pose of every arm out and home in each of its three rounds, and at
        1 plant its twin to fail, asked the rule's ``twin_scenarios()``,
        the same steps less the six poses. So the family is 32 cases and 8
        twins, 40 in eight frames over five layouts."""
        made = [(sample, case) for sample in samples(self.HARVESTER)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("piston_harvester_1", "pass", ("harvest",)),
             ("piston_harvester_1_twin", "fail", ("harvest",)),
             ("piston_harvester_2", "pass", ("harvest",)),
             ("piston_harvester_3", "pass", ("harvest",)),
             ("piston_harvester_14", "pass", ("harvest",))])
        poses = [f"{kind}_{r}" for r in range(3) for kind in ("out", "home")]
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                taken = [step.name for scenario in scenarios
                         for step in scenario.steps
                         if isinstance(step, Snapshot)]
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertNotEqual(scenarios, sample.scenarios())
                    self.assertEqual(taken, ["rest"])
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(taken, ["rest"] + poses)
                self.assertEqual(circuit.tiles.count, sample.count)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "harvesters"]
        self.assertEqual(len(compiled), 40)
        self.assertEqual(len({case.pin for case in compiled}), 5)
        self.assertEqual(Counter(case.expect for case in compiled),
                         {"pass": 32, "fail": 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))
        self.assertEqual({case.local.name for case in compiled},
                         {"harvest"})

    def test_the_groups_two_families_are_80_cases_over_9_layouts(self):
        """The group's catalog adds two families, ``droppers`` and
        ``harvesters``, written to by no other entry and appended after the
        eighth group's in that order: 40 and 40 cases, 80 in all, over 4
        and 5 layouts, 9 in all -- the counts the group's design gives its
        runs."""
        families = ("droppers", "harvesters")
        compiled = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in compiled),
                         {"droppers": 40, "harvesters": 40})
        self.assertEqual(len(compiled), 80)
        self.assertEqual(len({case.pin for case in compiled}), 9)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"droppers": ["DropperElevator"],
             "harvesters": ["PistonHarvester"]})
        names = [entry.rule for entry in RULES]
        start = names.index("BambooFarm") + 1
        self.assertEqual(names[start:start + 2],
                         ["DropperElevator", "PistonHarvester"])

    def test_the_package_lists_the_ninth_groups_modules(self):
        """The machines package imports the item elevator and the
        harvester and exports each, and its docstring lists each module
        with its rule."""
        for module, rule in (("droppers", "DropperElevator"),
                             ("harvester", "PistonHarvester")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(" ".join(machines.__doc__.split()),
                                 rf"\* ``{module}`` -- [^*]*``{rule}``")

    def test_the_module_docstring_says_what_the_ninth_group_answers(self):
        """What the item elevator and the harvester answer, that the first
        row's other two rules need captured water and are answered since
        tranche C began, their samples, that their cases
        are the rules' own, at what proof each is written, and that
        ANSWERS gains nothing for either."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 9 adds ``DropperElevator``, in the "
                "module ``droppers`` and the family ``droppers``, which "
                'answers "water streams, item elevators" for the item '
                "elevator",
                "Its ``ItemStream`` and ``BubbleLift`` need captured "
                "water, which is tranche C's: tranche C began with the "
                "later track's group 12, and both are answered, below",
                ":attr:`~.droppers.DropperElevator.UNITS`, 1, 2 and 3 "
                "units cased in stone",
                "at 2 units alone ``restart`` beside it",
                "unit 0's first chain repeater turned round",
                "it is written only at ``run`` or ``tiled``",
                "The same group adds ``PistonHarvester``, in the module "
                "``harvester`` and the family ``harvesters``, which "
                'answers "piston over a row"',
                ":attr:`~.harvester.PistonHarvester.UNITS`, 1, 2, 3 and 14 "
                "plants cased in stone",
                "4 to 13 are ``tiled``",
                "its piston pushing away from the row",
                '``proof="static"`` writes it at 1 plant only'):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        self.assertNotIn("no entry answers them yet", doc)
        group = doc[doc.index("The later track's group 9"):
                    doc.index("The later track's group 10")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)

    #: The later track's group 10 cart station (its design, sections 4.1
    #: and 5): in the module ``stations`` and the family ``stations``,
    #: sampled at the rule's :attr:`UNITS`, 1, 2, 3 and 12, cased in stone.
    STATIONS = RuleEntry("CartStation", "stations", "stations",
                         tuple((("count", count),
                                ("casing", "minecraft:stone"))
                               for count in (1, 2, 3, 12)), "F (tiled)",
                         ("minecart station, auto-return",))

    #: The same group's trading hall (its design, sections 4.2 and 5): in
    #: the module ``halls`` and the family ``halls``, its six samples the
    #: rule's :attr:`SAMPLES` -- librarian rows of 1, 2, 3 and 8, then the
    #: mixed three and the twelve, named by :class:`Own` -- cased in stone,
    #: at the row's own depth.
    HALLS = RuleEntry("TradingHall", "halls", "halls",
                      tuple((("professions", ("librarian",) * stalls),
                             ("casing", "minecraft:stone"))
                            for stalls in (1, 2, 3, 8))
                      + ((("professions", Own("MIXED")),
                          ("casing", "minecraft:stone")),
                         (("professions", Own("TWELVE")),
                          ("casing", "minecraft:stone"))),
                      "F for stalls; trades S", ("villager trading hall",))

    def test_the_cart_station_entry(self):
        """The cart station follows the harvester, in a family no other
        entry writes to, answering "minecart station, auto-return", whose
        row names it, so :data:`ANSWERS` gains nothing; built tiled, it is
        written at "F (tiled)" under the row's "F". Its samples are the
        rule's own :attr:`UNITS`, the far end 12, its :attr:`MOST`, among
        them."""
        from heaton_voxel.craft.build.machines.stations import CartStation

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("CartStation"),
                         names.index("PistonHarvester") + 1)
        entry, = [found for found in RULES if found.rule == "CartStation"]
        self.assertEqual(entry, self.STATIONS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "stations"], ["CartStation"])
        self.assertNotIn("CartStation", ANSWERS)
        found = row("CartStation")
        self.assertEqual(found.requested, "minecart station, auto-return")
        self.assertEqual(found.rules, ("CartStation",))
        self.assertEqual(found.depth, "F")
        self.assertIs(rule_class(entry), CartStation)
        self.assertEqual(CartStation.UNITS, (1, 2, 3, 12))
        self.assertEqual(CartStation.UNITS[-1], CartStation.MOST)
        self.assertEqual(
            samples(entry),
            tuple(CartStation(count, casing="minecraft:stone")
                  for count in CartStation.UNITS))

    def test_the_cart_station_cases_take_the_rules_own(self):
        """What the probe runs of the station are each sample's own
        ``cases()``: each count its case to pass, asked ``trips``, at 1 and
        2 units ``ridden`` beside it, and at 1 unit its twin to fail, asked
        the rule's ``twin_scenarios()``: ``trips`` less the two ``Expect``s
        that read the far stop unpowered in the tick of a press, which the
        twin's away stop, held powered, would fail before its cart moved,
        so it fails at ``at_away_0``, the cart's first read at the away
        stop. So the family is 32 trips, 16 rides and 8 twins, 56 in eight
        frames over five layouts, none positional; a mirrored frame lays
        what the opposite facing lays, so each sample places four layouts
        over its eight frames."""
        from heaton_voxel.craft.build.machines.scenario import (
            Expect, Present)

        made = [(sample, case) for sample in samples(self.STATIONS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("cart_station_1", "pass", ("trips", "ridden")),
             ("cart_station_1_twin", "fail", ("trips",)),
             ("cart_station_2", "pass", ("trips", "ridden")),
             ("cart_station_3", "pass", ("trips",)),
             ("cart_station_12", "pass", ("trips",))])
        unpowered = {f"{stop}_unpowered_{r}" for stop in ("away", "home")
                     for r in (0, 1)}
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                trips = scenarios[0]
                named = [getattr(step, "name", None)
                         for step in trips.steps]
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    passing, = [found for found in sample.scenarios()
                                if found.name == "trips"]
                    self.assertEqual(
                        [step for step in passing.steps
                         if not (isinstance(step, Expect)
                                 and getattr(step, "name", None)
                                 in unpowered)],
                        list(trips.steps))
                    self.assertFalse(unpowered & set(named))
                    self.assertIn("at_away_0", named)
                    first, = [step for step in trips.steps
                              if getattr(step, "name", None)
                              == "at_away_0"]
                    self.assertIsInstance(first, Present)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                self.assertLessEqual(unpowered, set(named))
                self.assertEqual(circuit.tiles.count, sample.count)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "stations"]
        self.assertEqual(len(compiled), 56)
        self.assertEqual(len({case.pin for case in compiled}), 5)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("trips", "pass"): 32, ("ridden", "pass"): 16,
             ("trips", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled if case.local.name == "ridden"},
            {"cart_station_1", "cart_station_2"})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"cart_station_1_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertFalse(any(case.positional for case in compiled))
        placed = {}
        for case in compiled:
            placed.setdefault((case.rule, case.local.name),
                              set()).add(case.placed)
        self.assertEqual(len(placed), 7)
        for key, found in placed.items():
            with self.subTest(case=key):
                self.assertEqual(len(found), 4)

    def test_the_trading_hall_entry(self):
        """The trading hall follows the cart station, in a family no other
        entry writes to, answering "villager trading hall", whose row
        names it, so :data:`ANSWERS` gains nothing; it keeps the row's
        depth. Its samples are the rule's own :attr:`SAMPLES`, in their
        order, the mixed three and the twelve read off the class."""
        from heaton_voxel.craft.build.machines.halls import TradingHall

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("TradingHall"),
                         names.index("CartStation") + 1)
        entry, = [found for found in RULES if found.rule == "TradingHall"]
        self.assertEqual(entry, self.HALLS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "halls"], ["TradingHall"])
        self.assertNotIn("TradingHall", ANSWERS)
        found = row("TradingHall")
        self.assertEqual(found.requested, "villager trading hall")
        self.assertEqual(found.rules, ("TradingHall",))
        self.assertEqual(found.depth, "F for stalls; trades S")
        self.assertEqual(entry.depth, found.depth)
        self.assertIs(rule_class(entry), TradingHall)
        self.assertEqual(TradingHall.ROWS, (1, 2, 3, 8))
        self.assertEqual(
            samples(entry),
            tuple(TradingHall(words, casing="minecraft:stone")
                  for words in TradingHall.SAMPLES))
        self.assertEqual(samples(entry)[4].professions, TradingHall.MIXED)
        self.assertEqual(samples(entry)[5].professions, TradingHall.TWELVE)

    def test_the_trading_hall_cases_take_the_rules_own(self):
        """What the probe runs of the hall are each sample's own
        ``cases()``: each hall its case to pass, asked ``stays``, the mixed
        three ``night`` beside it, and the mixed three alone its twin to
        fail, asked the rule's ``twin_scenarios()``. So the family is 48
        stays, 8 nights and 8 twins, 64 in eight frames over seven
        layouts, none positional; a row of one profession declares the
        one tiling at a count of its stalls, and a mixed hall and the twin
        none."""
        made = [(sample, case) for sample in samples(self.HALLS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("trading_hall_librarian_1", "pass", ("stays",)),
             ("trading_hall_librarian_2", "pass", ("stays",)),
             ("trading_hall_librarian_3", "pass", ("stays",)),
             ("trading_hall_librarian_8", "pass", ("stays",)),
             ("trading_hall_mixed", "pass", ("stays", "night")),
             ("trading_hall_mixed_twin", "fail", ("stays",)),
             ("trading_hall_twelve", "pass", ("stays",))])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                if len(set(sample.professions)) == 1:
                    self.assertEqual(circuit.tiles.count, sample.count)
                    tilings.add(circuit.tiling_digest())
                else:
                    self.assertIsNone(circuit.tiles)
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled() if case.family == "halls"]
        self.assertEqual(len(compiled), 64)
        self.assertEqual(len({case.pin for case in compiled}), 7)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("stays", "pass"): 48, ("night", "pass"): 8,
             ("stays", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled if case.local.name == "night"},
            {"trading_hall_mixed"})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"trading_hall_mixed_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertFalse(any(case.positional for case in compiled))

    def test_the_groups_two_families_are_120_cases_over_12_layouts(self):
        """The group's catalog adds two families, ``stations`` and
        ``halls``, written to by no other entry and appended after the
        ninth group's in that order: 56 and 64 cases, 120 in all, over 5
        and 7 layouts, 12 in all -- the counts the group's design gives
        its runs. The station's ``ridden`` stands its rider before its
        wake, the one catalog scenario before the fourteenth group's to
        begin with a ``Stand``, which the rule of a start from rest takes
        as it takes a ``SetTime``."""
        families = ("stations", "halls")
        compiled = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in compiled),
                         {"stations": 56, "halls": 64})
        self.assertEqual(len(compiled), 120)
        self.assertEqual(len({case.pin for case in compiled}), 12)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"stations": ["CartStation"], "halls": ["TradingHall"]})
        names = [entry.rule for entry in RULES]
        start = names.index("PistonHarvester") + 1
        self.assertEqual(names[start:start + 2],
                         ["CartStation", "TradingHall"])
        before = RULES[:names.index("WaterHarvestField") + 1]
        standing = {(rule, scenario.name)
                    for entry in before for instance in samples(entry)
                    for rule, _, scenarios, _ in instance.cases()
                    for scenario in scenarios
                    if isinstance(scenario.steps[0], Stand)}
        self.assertEqual(standing, {("cart_station_1", "ridden"),
                                    ("cart_station_2", "ridden")})
        for _, scenario in _catalog_scenarios():
            if isinstance(scenario.steps[0], Stand):
                self.assertTrue(_starts_at_rest(scenario))

    def test_the_package_lists_the_tenth_groups_modules(self):
        """The machines package imports the cart station and the trading
        hall and exports each, and its docstring lists each module with
        its rule."""
        for module, rule in (("stations", "CartStation"),
                             ("halls", "TradingHall")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(" ".join(machines.__doc__.split()),
                                 rf"\* ``{module}`` -- [^*]*``{rule}``")

    def test_the_package_exports_the_track_a_circuit_derives(self):
        """``Track``, the cart's track a circuit derives from its rail
        parts, is exported from the package, as ``Tiles``, ``Stroke`` and
        ``Flight`` are."""
        self.assertIn("Track", machines.__all__)
        self.assertIs(machines.Track, importlib.import_module(
            "heaton_voxel.craft.build.machines.circuit").Track)

    def test_the_module_docstring_says_what_the_tenth_group_answers(self):
        """What the cart station and the trading hall answer, their
        samples, that their cases are the rules' own, what the station's
        twin is asked and where it fails, at what proof each is written,
        and that ANSWERS gains nothing for either."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 10 adds ``CartStation``, in the "
                "module ``stations`` and the family ``stations``, which "
                'answers "minecart station, auto-return"',
                ":attr:`~.stations.CartStation.UNITS`, 1, 2, 3 and 12 units "
                "cased in stone",
                "4 to 11 are ``tiled``",
                "at 1 and 2 units ``ridden`` beside it",
                "asked ``twin_scenarios()``, ``trips`` less the two steps "
                "that read the far stop unpowered in the tick of a press",
                "at ``at_away_0``",
                "each sample's eight frames place four layouts",
                "it is written only at ``run`` or ``tiled``",
                "The same group adds ``TradingHall``, in the module "
                "``halls`` and the family ``halls``, which answers "
                '"villager trading hall"',
                ':attr:`~.halls.TradingHall.SAMPLES`, six halls cased in '
                "stone",
                "the mixed three ``night`` beside it",
                "its middle stall's workstation moved into the aisle",
                "Any other hall, casing or type is written at "
                '``proof="static"``, but for a hall holding a farmer, a '
                "leatherworker or a librarian"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 10"):
                    doc.index("The later track's group 11")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)

    #: The later track's group 11 bomber (its design, sections 4.3 and 5):
    #: in the module ``bomber`` and the family ``bombers``, sampled at the
    #: rule's :attr:`DISTANCES`, 2, 3 and 4, with no casing, built tiled.
    BOMBERS = RuleEntry("Bomber", "bomber", "bombers",
                        tuple((("distance", distance),)
                              for distance in (2, 3, 4)),
                        "F (tiled)", ("TNT payloads",))

    def test_the_bomber_entry(self):
        """The bomber follows the trading hall, in a family no other entry
        writes to, answering "TNT payloads", whose row names it, so
        :data:`ANSWERS` gains nothing; built tiled, it is written at "F
        (tiled)" under the row's "F". Its samples are the rule's own
        :attr:`DISTANCES`, and it takes no casing."""
        from heaton_voxel.craft.build.machines.bomber import Bomber

        names = [entry.rule for entry in RULES]
        self.assertGreater(names.index("Bomber"), names.index("TradingHall"))
        entry, = [found for found in RULES if found.rule == "Bomber"]
        self.assertEqual(entry, self.BOMBERS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "bombers"], ["Bomber"])
        self.assertNotIn("Bomber", ANSWERS)
        found = row("Bomber")
        self.assertEqual(found.requested, "TNT payloads")
        self.assertEqual(found.rules, ("Bomber",))
        self.assertEqual(found.depth, "F")
        self.assertIs(rule_class(entry), Bomber)
        self.assertEqual(Bomber.DISTANCES, (2, 3, 4))
        self.assertEqual(samples(entry),
                         tuple(Bomber(distance)
                               for distance in Bomber.DISTANCES))
        for sample in samples(entry):
            with self.subTest(distance=sample.distance):
                self.assertIsNone(sample.casing)

    def test_the_bomber_cases_take_the_rules_own(self):
        """What the probe runs of the bomber are each sample's own
        ``cases()``, every circuit the shelled one the game runs
        (:meth:`Bomber.bench`), never the circuit a Builder writes: each
        distance its case to pass, asked ``sortie``, and at
        :attr:`TWIN_DISTANCE` alone its twin to fail, asked the same, on
        :meth:`twin_bench`. Every case plans an explosive, so the probe
        stands each alone in a batch, and its engine holds pistons, so
        every case is positional. So the family is 24
        passes and 8 twins, 32 in eight frames over four layouts; a pass
        declares the corridor's tiling at a count of its distance less
        one, one tiling at every count, and the twin declares none."""
        from heaton_voxel.craft.build.machines.scenario import Plan

        made = [(sample, case) for sample in samples(self.BOMBERS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("bomber_2", "pass", ("sortie",)),
             ("bomber_3", "pass", ("sortie",)),
             ("bomber_3_twin", "fail", ("sortie",)),
             ("bomber_4", "pass", ("sortie",))])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(scenarios[0].plan, Plan(explosive=True))
                if expect == "fail":
                    self.assertEqual(sample.distance, sample.TWIN_DISTANCE)
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin_bench().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(circuit.layout_digest(),
                                 sample.bench().layout_digest())
                self.assertNotEqual(circuit.layout_digest(),
                                    sample.circuit().layout_digest())
                self.assertEqual(circuit.tiles.count, sample.distance - 1)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "bombers"]
        self.assertEqual(len(compiled), 32)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("sortie", "pass"): 24, ("sortie", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"bomber_3_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.plan == Plan(explosive=True)
                            for case in compiled))
        self.assertTrue(all(case.positional for case in compiled))

    def test_the_package_lists_the_bomber_module(self):
        """The machines package imports the bomber and exports it, and its
        docstring lists the module with its rule."""
        self.assertIn("Bomber", machines.__all__)
        self.assertIs(machines.Bomber, importlib.import_module(
            "heaton_voxel.craft.build.machines.bomber").Bomber)
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``bomber`` -- [^*]*``Bomber``")

    def test_the_module_docstring_says_what_the_bomber_answers(self):
        """What the bomber answers, its samples, that its cases are the
        rule's own and shelled, what its twin is and where it fails, at
        what proof it is written, and that ANSWERS gains nothing for it."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "And the group adds ``Bomber``, in the module ``bomber`` "
                "and the family ``bombers``, which answers "
                '"TNT payloads"',
                ":attr:`~.bomber.Bomber.DISTANCES`, flights of 2, 3 and 4 "
                "blocks, and any longer flight is ``tiled``",
                "It has no casing",
                "every circuit shelled",
                "asked ``sortie`` under ``Plan(explosive=True)``, so each "
                "case stands alone in its batch",
                "the fuse's repeater turned round",
                "which it fails at ``primed``",
                "``allow_destruction=True`` from a worksite's builder",
                "it is written only at ``run`` or ``tiled``",
                "rule S"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("And the group adds ``Bomber``"):
                    doc.index("The later track's group 12")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 1)

    #: The later track's group 11 unload station (its design, sections 4.1
    #: and 5): in the module ``unload`` and the family ``unloads``, sampled
    #: at the rule's :attr:`UNITS`, 1, 2, 3 and 12, cased in stone.
    UNLOADS = RuleEntry("UnloadStation", "unload", "unloads",
                        tuple((("count", count),
                               ("casing", "minecraft:stone"))
                              for count in (1, 2, 3, 12)), "F (tiled)",
                        ("storage hall, unloading station",))

    #: The same group's storage hall (its design, sections 4.2 and 5): in
    #: the module ``storage`` and the family ``stores``, sampled at 1, 2
    #: and 3 kinds, the first that many of the sorter's sample kinds,
    #: cased in stone.
    STORES = RuleEntry("StorageHall", "storage", "stores",
                       tuple((("kinds", (stock.SORTED_FIRST,
                                         stock.SORTED_SECOND,
                                         stock.SORTED_THIRD)[:kinds]),
                              ("casing", "minecraft:stone"))
                             for kinds in (1, 2, 3)), "F (tiled)",
                       ("storage hall, unloading station",))

    def test_the_unload_station_entry(self):
        """The unload station follows the trading hall, in a family no
        other entry writes to, answering "storage hall, unloading
        station", whose row names it beside the storage hall, so
        :data:`ANSWERS` gains nothing; it keeps the row's depth, "F
        (tiled)". Its samples are the rule's own :attr:`UNITS`, the far
        end 12, its :attr:`MOST`, among them."""
        from heaton_voxel.craft.build.machines.unload import UnloadStation

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("UnloadStation"),
                         names.index("TradingHall") + 1)
        entry, = [found for found in RULES if found.rule == "UnloadStation"]
        self.assertEqual(entry, self.UNLOADS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "unloads"], ["UnloadStation"])
        self.assertNotIn("UnloadStation", ANSWERS)
        found = row("UnloadStation")
        self.assertEqual(found.requested, "storage hall, unloading station")
        self.assertEqual(found.rules, ("StorageHall", "UnloadStation"))
        self.assertEqual(found.depth, "F (tiled)")
        self.assertEqual(entry.depth, found.depth)
        self.assertIs(rule_class(entry), UnloadStation)
        self.assertEqual(UnloadStation.UNITS, (1, 2, 3, 12))
        self.assertEqual(UnloadStation.UNITS[-1], UnloadStation.MOST)
        self.assertEqual(
            samples(entry),
            tuple(UnloadStation(count, casing="minecraft:stone")
                  for count in UnloadStation.UNITS))

    def test_the_unload_station_cases_take_the_rules_own(self):
        """What the probe runs of the station are each sample's own
        ``cases()``: each count its case to pass, asked ``unload``, and at
        :attr:`TWIN_COUNT`, 1, alone its twin to fail, asked
        ``twin_scenarios()``, the same ``unload``. Every pass declares the
        one tiling at a count of its units, the twin none. So the family
        is 32 passes and 8 twins, 40 in eight frames over five layouts,
        none positional, each case placing a layout a frame."""
        made = [(sample, case) for sample in samples(self.UNLOADS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("unload_station_1", "pass", ("unload",)),
             ("unload_station_1_twin", "fail", ("unload",)),
             ("unload_station_2", "pass", ("unload",)),
             ("unload_station_3", "pass", ("unload",)),
             ("unload_station_12", "pass", ("unload",))])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                if expect == "fail":
                    self.assertEqual(sample.count, sample.TWIN_COUNT)
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(circuit.layout_digest(),
                                 sample.circuit().layout_digest())
                self.assertEqual(circuit.tiles.count, sample.count)
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "unloads"]
        self.assertEqual(len(compiled), 40)
        self.assertEqual(len({case.pin for case in compiled}), 5)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("unload", "pass"): 32, ("unload", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"unload_station_1_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertFalse(any(case.positional for case in compiled))
        placed = {}
        for case in compiled:
            placed.setdefault(case.rule, set()).add(case.placed)
        self.assertEqual(len(placed), 5)
        for rule, found in placed.items():
            with self.subTest(rule=rule):
                self.assertEqual(len(found), 8)

    def test_the_storage_hall_entry(self):
        """The storage hall follows the unload station, in a family no
        other entry writes to, answering the same row, so :data:`ANSWERS`
        gains nothing; it keeps the row's depth. Its samples are halls of
        the rule's :attr:`KINDS`, 1, 2 and 3 kinds, each the first that
        many of the sorter's sample kinds, as the sorter's own entry
        samples it."""
        from heaton_voxel.craft.build.machines.itemways import ItemSorter
        from heaton_voxel.craft.build.machines.storage import StorageHall

        names = [entry.rule for entry in RULES]
        self.assertEqual(names.index("StorageHall"),
                         names.index("UnloadStation") + 1)
        entry, = [found for found in RULES if found.rule == "StorageHall"]
        self.assertEqual(entry, self.STORES)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "stores"], ["StorageHall"])
        self.assertNotIn("StorageHall", ANSWERS)
        found = row("StorageHall")
        self.assertIs(found, row("UnloadStation"))
        self.assertEqual(found.depth, "F (tiled)")
        self.assertEqual(entry.depth, found.depth)
        self.assertIs(rule_class(entry), StorageHall)
        self.assertEqual(StorageHall.KINDS, (1, 2, 3))
        self.assertEqual(
            samples(entry),
            tuple(StorageHall(ItemSorter.SAMPLE[:kinds],
                              casing="minecraft:stone")
                  for kinds in StorageHall.KINDS))
        sorter, = [found for found in RULES if found.rule == "ItemSorter"]
        self.assertEqual([dict(sample)["items"]
                          for sample in sorter.samples],
                         [dict(sample)["kinds"]
                          for sample in entry.samples])

    def test_the_storage_hall_cases_take_the_rules_own(self):
        """What the probe runs of the hall are each sample's own
        ``cases()``: each hall its case to pass, asked ``store``, and at
        :attr:`TWIN_COUNT`, 1 kind, alone its twin to fail, asked the same
        ``store``. Every pass declares the one tiling at a count of its
        bays -- its load the same at every count -- the twin none. The
        sorter holds dust, so every case is positional. So the family is
        24 passes and 8 twins, 32 in eight frames over four layouts."""
        made = [(sample, case) for sample in samples(self.STORES)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("storage_hall_1", "pass", ("store",)),
             ("storage_hall_1_twin", "fail", ("store",)),
             ("storage_hall_2", "pass", ("store",)),
             ("storage_hall_3", "pass", ("store",))])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                self.assertEqual(scenarios, sample.scenarios())
                if expect == "fail":
                    self.assertEqual(len(sample.kinds), sample.TWIN_COUNT)
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(circuit.tiles)
                    continue
                self.assertEqual(circuit.layout_digest(),
                                 sample.circuit().layout_digest())
                self.assertEqual(circuit.tiles.count, len(sample.kinds))
                tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "stores"]
        self.assertEqual(len(compiled), 32)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("store", "pass"): 24, ("store", "fail"): 8})
        self.assertEqual(
            {case.rule for case in compiled if case.expect == "fail"},
            {"storage_hall_1_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))

    def test_the_groups_three_families_are_104_cases_over_13_layouts(self):
        """The group's catalog adds three families, ``unloads``,
        ``stores`` and ``bombers``, written to by no other entry and
        appended after the tenth group's in that order: 40, 32 and 32
        cases, 104 in all, over 5, 4 and 4 layouts, 13 in all -- the
        counts the group's design gives its runs. Only the bomber's plan
        an explosive."""
        from heaton_voxel.craft.build.machines.scenario import Plan

        families = ("unloads", "stores", "bombers")
        compiled = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in compiled),
                         {"unloads": 40, "stores": 32, "bombers": 32})
        self.assertEqual(len(compiled), 104)
        self.assertEqual(len({case.pin for case in compiled}), 13)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"unloads": ["UnloadStation"], "stores": ["StorageHall"],
             "bombers": ["Bomber"]})
        names = [entry.rule for entry in RULES]
        start = names.index("TradingHall") + 1
        self.assertEqual(names[start:start + 3],
                         ["UnloadStation", "StorageHall", "Bomber"])
        self.assertEqual(
            {case.family for case in compiled
             if case.plan == Plan(explosive=True)}, {"bombers"})
        self.assertFalse(any(case.plan.explosive for case in compiled
                             if case.family != "bombers"))

    def test_the_package_lists_the_unload_and_storage_modules(self):
        """The machines package imports the unload station and the storage
        hall and exports each, and its docstring lists each module with
        its rule."""
        for module, rule in (("unload", "UnloadStation"),
                             ("storage", "StorageHall")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(" ".join(machines.__doc__.split()),
                                 rf"\* ``{module}`` -- [^*]*``{rule}``")

    def test_the_module_docstring_says_what_unload_and_storage_answer(self):
        """What the unload station and the storage hall answer, their
        samples, that their cases are the rules' own, what each twin is and
        where it fails, at what proof each is written, and that ANSWERS
        gains nothing for either."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 11 adds ``UnloadStation``, in the "
                "module ``unload`` and the family ``unloads``, which "
                'answers "storage hall, unloading station" for its station',
                ":attr:`~.unload.UnloadStation.UNITS`, 1, 2, 3 and 12 units "
                "cased in stone",
                "4 to 11 are ``tiled``",
                "Its cart's load is no parameter",
                "its late repeater turned round",
                "which it fails at ``home_again``",
                "none of its cases is positional",
                "The same group adds ``StorageHall``, in the module "
                "``storage`` and the family ``stores``, which answers the "
                "same row for its hall",
                ":attr:`~.storage.StorageHall.KINDS`, 1, 2 and 3 kinds",
                "a hall of 4 kinds or more is ``tiled``",
                "so the three samples are one tiling",
                "every repeater of the slices turned round",
                "which it fails at its first bay's chest",
                "its cases are positional",
                "judged by the static checks, so it is written only at "
                "``run`` or ``tiled``",
                "It is written only at ``run``, ``equivalent`` -- one, two "
                "or three bays of other kinds stacking to 64, its item class "
                "open -- or ``tiled``"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 11"):
                    doc.index("And the group adds ``Bomber``")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)

    #: The later track's group 12 water stream (its design, sections 4.1
    #: and 5): in the module ``streams`` and the family ``streams``,
    #: sampled at the rule's :attr:`UNITS`, 1, 2 and 3, cased in stone.
    STREAMS = RuleEntry("ItemStream", "streams", "streams",
                        tuple((("count", count),
                               ("casing", "minecraft:stone"))
                              for count in (1, 2, 3)), "F (tiled)",
                        ("water streams, item elevators",))

    #: The same group's bubble lift (its design, sections 4.2 and 5): in
    #: the module ``bubbles`` and the family ``bubbles``, sampled at the
    #: rule's :attr:`UNITS`, rises 3, 4 and 5, with no casing.
    BUBBLES = RuleEntry("BubbleLift", "bubbles", "bubbles",
                        tuple((("rise", rise),) for rise in (3, 4, 5)),
                        "F (tiled)", ("water streams, item elevators",))

    #: The sha256 of ``repr`` of the forty-one entries that stood before
    #: the twelfth group, read off ``git archive 29b49c5``'s catalog: what
    #: holds that adding the group's two moved no other entry's samples.
    BEFORE_GROUP_12 = ("c49068dc458ba13ff8bbd743af96b444"
                       "bd907d7c231e1dd11fca1ef95376aae3")

    def test_the_stream_and_lift_entries(self):
        """The water stream and the bubble lift follow the bomber, each in
        a family no other entry writes to, both answering "water streams,
        item elevators", whose row names each, so :data:`ANSWERS` gains
        nothing; the row is answered by all three of its rules, and is as
        the plan wrote it, its note and all. Built tiled, each is written
        at "F (tiled)" under the row's "F"; their samples are the rules'
        own :attr:`UNITS`, the stream's cased in stone and the lift's with
        no casing."""
        from heaton_voxel.craft.build.machines.bubbles import BubbleLift
        from heaton_voxel.craft.build.machines.streams import ItemStream

        names = [entry.rule for entry in RULES]
        self.assertEqual(names[names.index("Bomber") + 1:
                               names.index("BubbleLift") + 1],
                         ["ItemStream", "BubbleLift"])
        for expected, rule, family in (
                (self.STREAMS, ItemStream, "streams"),
                (self.BUBBLES, BubbleLift, "bubbles")):
            with self.subTest(rule=expected.rule):
                entry, = [found for found in RULES
                          if found.rule == expected.rule]
                self.assertEqual(entry, expected)
                self.assertEqual([found.rule for found in RULES
                                  if found.family == family],
                                 [expected.rule])
                self.assertNotIn(expected.rule, ANSWERS)
                self.assertIs(rule_class(entry), rule)
        found = row("ItemStream")
        self.assertIs(row("BubbleLift"), found)
        self.assertIs(row("DropperElevator"), found)
        self.assertEqual(
            found, CatalogRow(
                CATEGORIES[1], "water streams, item elevators",
                ("ItemStream", "DropperElevator", "BubbleLift"), ("M3",),
                "F", "included; needs captured water. A hopper cannot face "
                "up, so dropper towers do that job."))
        self.assertEqual(
            sorted(entry.rule for entry in RULES
                   if found.requested in entry.requested),
            sorted(found.rules))
        self.assertEqual(ItemStream.UNITS, (1, 2, 3))
        self.assertEqual(ItemStream.MOST, 16)
        self.assertEqual(BubbleLift.UNITS, (3, 4, 5))
        self.assertEqual(BubbleLift.MOST, 48)
        self.assertEqual(
            samples(self.STREAMS),
            tuple(ItemStream(count, casing="minecraft:stone")
                  for count in ItemStream.UNITS))
        self.assertEqual(samples(self.BUBBLES),
                         tuple(BubbleLift(rise) for rise in BubbleLift.UNITS))

    def test_no_entry_before_the_twelfth_group_moved(self):
        """The forty-one entries before the stream are as they stood before
        the twelfth group, samples and all."""
        import hashlib

        names = [entry.rule for entry in RULES]
        before = RULES[:names.index("ItemStream")]
        self.assertEqual(len(before), 41)
        self.assertEqual(before[-1].rule, "Bomber")
        self.assertEqual(hashlib.sha256(repr(before).encode()).hexdigest(),
                         self.BEFORE_GROUP_12)

    def test_the_stream_and_lift_cases_take_the_rules_own(self):
        """What the probe runs of each is each sample's own ``cases()``:
        each size its case to pass, asked ``ride`` or ``rise``, and at its
        least size alone its twin to fail, asked the rule's
        ``twin_scenarios()``. So each family is 24 rule cases and 8 twins,
        32 in eight frames over four layouts, none positional; each size's
        circuit declares the one tiling at its count, and the twin none."""
        for entry, ids, scenario in (
                (self.STREAMS, ("item_stream_1", "item_stream_1_twin",
                                "item_stream_2", "item_stream_3"), "ride"),
                (self.BUBBLES, ("bubble_lift_3", "bubble_lift_3_twin",
                                "bubble_lift_4", "bubble_lift_5"), "rise")):
            with self.subTest(rule=entry.rule):
                made = [(sample, case) for sample in samples(entry)
                        for case in sample.cases()]
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for _, (case, _, scenarios, expect) in made],
                    [(case, "fail" if case.endswith("_twin") else "pass",
                      (scenario,)) for case in ids])
                tilings = set()
                for sample, (case, circuit, scenarios, expect) in made:
                    if expect == "fail":
                        self.assertEqual(scenarios, sample.twin_scenarios())
                        self.assertEqual(circuit.layout_digest(),
                                         sample.twin().layout_digest())
                        self.assertIsNone(circuit.tiles)
                        continue
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
                    self.assertEqual(
                        circuit.tiles.count,
                        sample.count if entry is self.STREAMS
                        else sample.rise - 2)
                    tilings.add(circuit.tiling_digest())
                self.assertEqual(len(tilings), 1)
                compiled = [case for case in _compiled()
                            if case.family == entry.family]
                self.assertEqual(len(compiled), 32)
                self.assertEqual(len({case.pin for case in compiled}), 4)
                self.assertEqual(
                    Counter((case.local.name, case.expect)
                            for case in compiled),
                    {(scenario, "pass"): 24, (scenario, "fail"): 8})
                self.assertEqual(
                    {case.rule for case in compiled
                     if case.expect == "fail"}, {ids[1]})
                self.assertEqual(len({(case.facing, case.mirrored)
                                      for case in compiled}), 8)
                self.assertFalse(any(case.positional for case in compiled))

    def test_the_catalog_names_no_capture_layout(self):
        """No compiled case of the catalog is a capture: none is of the
        family ``captures``, none is named as one, and no case's layout is
        a sources-only layout -- neither one the captured table holds nor
        any sample's or twin's sources circuit -- since the family
        ``captures`` reaches its rules by module, never through the
        catalog."""
        from heaton_voxel.craft.build.machines import captured

        compiled = _compiled()
        self.assertNotIn("captures", {entry.family for entry in RULES})
        self.assertNotIn("captures", {case.family for case in compiled})
        self.assertFalse(any(case.rule.endswith("_capture")
                             for case in compiled))
        pins = {case.pin for case in compiled}
        sources = set(captured.UNITS)
        for entry in (self.STREAMS, self.BUBBLES):
            for sample in samples(entry):
                sources.add(sample.sources().layout_digest())
                sources.add(sample.twin_sources().layout_digest())
        self.assertTrue(sources)
        self.assertEqual(pins & sources, set())
        water = [case for case in compiled
                 if case.family in ("streams", "bubbles")]
        self.assertEqual(len(water), 64)

    def test_the_groups_two_families_are_64_cases_over_8_layouts(self):
        """The group's catalog adds two families, ``streams`` and
        ``bubbles``, written to by no other entry and appended after the
        eleventh group's in that order: 32 and 32 cases, 64 in all, over 4
        and 4 layouts, 8 in all -- the counts the group's design gives its
        runs. Neither's plan is an explosive."""
        families = ("streams", "bubbles")
        compiled = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in compiled),
                         {"streams": 32, "bubbles": 32})
        self.assertEqual(len({case.pin for case in compiled}), 8)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"streams": ["ItemStream"], "bubbles": ["BubbleLift"]})
        self.assertFalse(any(case.plan.explosive for case in compiled))

    def test_the_package_lists_the_twelfth_groups_modules(self):
        """The machines package imports the stream and the lift and
        exports each, and its docstring lists each module with its rule,
        and the generated table their water is read from."""
        for module, rule in (("streams", "ItemStream"),
                             ("bubbles", "BubbleLift")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(" ".join(machines.__doc__.split()),
                                 rf"\* ``{module}`` -- [^*]*``{rule}``")
        self.assertRegex(" ".join(machines.__doc__.split()),
                         r"\* ``captured`` -- \*\*generated\*\*")

    def test_the_module_docstring_says_what_the_twelfth_group_answers(self):
        """What the stream and the lift answer, that tranche C began with
        them, their samples, that their cases are the rules' own, what
        each twin is and where it fails, at what proof each is written,
        that ANSWERS gains nothing for either, and that the capture family
        is no entry's."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 12, the first of tranche C, adds "
                "``ItemStream``, in the module ``streams`` and the family "
                '``streams``, which answers "water streams, item '
                'elevators" for the water stream',
                ":attr:`~.streams.ItemStream.UNITS`, 1, 2 and 3 units "
                "cased in stone",
                ":attr:`~.streams.ItemStream.MOST`, 16, is ``tiled``",
                "the row's source over the well",
                "which fails at ``first``",
                "at ``proof=\"static\"`` on another bed",
                "The same group adds ``BubbleLift``, in the module "
                "``bubbles`` and the family ``bubbles``, which answers the "
                "same row for the bubble lift",
                ":attr:`~.bubbles.BubbleLift.UNITS`, rises 3, 4 and 5, its "
                "tiling's counts 1, 2 and 3",
                ":attr:`~.bubbles.BubbleLift.MOST`, 48, is ``tiled``",
                "It has no casing",
                "on a magma block, its columns dragging down",
                "It is written at ``run`` at rises 3, 4 and 5 and at "
                "``tiled`` at any other rise up to 48, and "
                "``proof=\"static\"`` writes it too, the ride named not "
                "judged",
                "an iron trapdoor's sill in the wall of its foot cell",
                'So the row "water streams, item elevators" is answered by '
                "all three of its rules",
                "no sample here is a capture layout"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 12"):
                    doc.index("The later track's group 13")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)
        self.assertEqual(group.count("none of its cases is positional"), 1)
        self.assertEqual(group.count("None of its cases is positional"), 1)

    #: The later track's group 13 water elevator (its design, sections 4.1
    #: and 5): in the module ``shafts`` and the family ``elevators``,
    #: sampled at the rule's :attr:`UNITS`, rises 3, 4 and 5, with no
    #: casing.
    ELEVATORS = RuleEntry("BubbleElevator", "shafts", "elevators",
                          tuple((("rise", rise),) for rise in (3, 4, 5)),
                          "F (tiled)", ("water elevator",))

    #: The same group's field (its design, sections 4.2 and 5): in the
    #: module ``fields`` and the family ``fields``, sampled in wheat,
    #: carrots and potatoes on the rule's default casing, stone.
    FIELDS = RuleEntry("WaterHarvestField", "fields", "fields",
                       ((("plant", "minecraft:wheat"),),
                        (("plant", "minecraft:carrots"),),
                        (("plant", "minecraft:potatoes"),)), "F",
                       ("wheat, carrot, potato by water",))

    #: The sha256 of ``repr`` of the forty-three entries that stood before
    #: the thirteenth group, read off ``git archive 774ecb4``'s catalog:
    #: what holds that adding the group's two moved no other entry's
    #: samples.
    BEFORE_GROUP_13 = ("587230782d2753aab155306b85f33d09"
                       "e81435651d3d57dcb451078d34e6e23b")

    def test_the_elevator_and_field_entries(self):
        """The water elevator and the field follow the bubble lift, each in
        a family no other entry writes to, the elevator answering "water
        elevator" and the field "wheat, carrot, potato by water", whose
        rows name each, so :data:`ANSWERS` gains nothing; each row is
        answered by its one rule and is as the plan wrote it. The elevator,
        built tiled, is written at "F (tiled)" under the row's "F", and the
        field, one size, at the row's "F"; their samples are the
        elevator's own :attr:`UNITS` and the field's own :attr:`SAMPLES`
        on its default casing."""
        from heaton_voxel.craft.build.machines.fields import (
            WaterHarvestField)
        from heaton_voxel.craft.build.machines.shafts import BubbleElevator

        names = [entry.rule for entry in RULES]
        self.assertEqual(names[names.index("BubbleLift") + 1:
                               names.index("WaterHarvestField") + 1],
                         ["BubbleElevator", "WaterHarvestField"])
        for expected, rule, family in (
                (self.ELEVATORS, BubbleElevator, "elevators"),
                (self.FIELDS, WaterHarvestField, "fields")):
            with self.subTest(rule=expected.rule):
                entry, = [found for found in RULES
                          if found.rule == expected.rule]
                self.assertEqual(entry, expected)
                self.assertEqual([found.rule for found in RULES
                                  if found.family == family],
                                 [expected.rule])
                self.assertNotIn(expected.rule, ANSWERS)
                self.assertIs(rule_class(entry), rule)
                found = row(expected.rule)
                self.assertEqual(found.rules, (expected.rule,))
                self.assertEqual(
                    [entry.rule for entry in RULES
                     if found.requested in entry.requested],
                    [expected.rule])
        self.assertEqual(
            row("BubbleElevator"),
            CatalogRow(CATEGORIES[5], "water elevator", ("BubbleElevator",),
                       ("M4",), "F", "included; piston elevator above"))
        self.assertEqual(
            row("WaterHarvestField"),
            CatalogRow(CATEGORIES[2], "wheat, carrot, potato by water",
                       ("WaterHarvestField",), ("MC",), "F",
                       "harvest by machine, replanting by hand"))
        self.assertEqual(BubbleElevator.UNITS, (3, 4, 5))
        self.assertEqual(BubbleElevator.MOST, 32)
        self.assertEqual(WaterHarvestField.SAMPLES,
                         ("minecraft:wheat", "minecraft:carrots",
                          "minecraft:potatoes"))
        self.assertEqual(
            samples(self.ELEVATORS),
            tuple(BubbleElevator(rise) for rise in BubbleElevator.UNITS))
        self.assertEqual(
            samples(self.FIELDS),
            tuple(WaterHarvestField(plant, casing="minecraft:stone")
                  for plant in WaterHarvestField.SAMPLES))

    def test_no_entry_before_the_thirteenth_group_moved(self):
        """The forty-three entries before the elevator are as they stood
        before the thirteenth group, samples and all."""
        import hashlib

        names = [entry.rule for entry in RULES]
        before = RULES[:names.index("BubbleElevator")]
        self.assertEqual(len(before), 43)
        self.assertEqual(before[-1].rule, "BubbleLift")
        self.assertEqual(hashlib.sha256(repr(before).encode()).hexdigest(),
                         self.BEFORE_GROUP_13)

    def test_the_elevator_cases_take_the_rules_own(self):
        """What the probe runs of the elevator is each sample's own
        ``cases()``: each rise its case to pass, asked ``ride``, and at
        rise 3 alone its twin to fail, asked the rule's
        ``twin_scenarios()``. So the family is 24 rule cases and 8 twins,
        32 in eight frames over four layouts, none positional and none
        alone in its batch; each rise's circuit declares the one tiling at
        its count, ``rise - 2``, and the twin none."""
        made = [(sample, case) for sample in samples(self.ELEVATORS)
                for case in sample.cases()]
        ids = ("bubble_elevator_3", "bubble_elevator_3_twin",
               "bubble_elevator_4", "bubble_elevator_5")
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [(case, "fail" if case.endswith("_twin") else "pass", ("ride",))
             for case in ids])
        tilings = set()
        for sample, (case, circuit, scenarios, expect) in made:
            if expect == "fail":
                self.assertEqual(scenarios, sample.twin_scenarios())
                self.assertEqual(circuit.layout_digest(),
                                 sample.twin().layout_digest())
                self.assertIsNone(circuit.tiles)
                continue
            self.assertEqual(scenarios, sample.scenarios())
            self.assertEqual(circuit.layout_digest(),
                             sample.circuit().layout_digest())
            self.assertEqual(circuit.tiles.count, sample.rise - 2)
            tilings.add(circuit.tiling_digest())
        self.assertEqual(len(tilings), 1)
        compiled = [case for case in _compiled()
                    if case.family == "elevators"]
        self.assertEqual(len(compiled), 32)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("ride", "pass"): 24, ("ride", "fail"): 8})
        self.assertEqual({case.rule for case in compiled
                          if case.expect == "fail"},
                         {"bubble_elevator_3_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertFalse(any(case.positional for case in compiled))
        probe = _probe()
        self.assertFalse(any(probe._alone(case) for case in compiled))

    def test_the_field_cases_take_the_rules_own(self):
        """What the probe runs of the field is each sample's own
        ``cases()``: each plant its case to pass, asked ``harvest``, wheat
        asked ``unconverted`` too, under ``Plan(environment=
        "no_conversion")``, and for wheat alone its twin to fail, asked the
        rule's ``twin_scenarios()``. So the family is 40 cases in eight
        frames over four layouts -- 32 of them harvests, 8 of them the
        twin's -- every one positional, every one setting the clock and so
        alone in its batch, and none tiled."""
        made = [(sample, case) for sample in samples(self.FIELDS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("water_harvest_field_wheat", "pass",
              ("harvest", "unconverted")),
             ("water_harvest_field_wheat_twin", "fail", ("harvest",)),
             ("water_harvest_field_carrots", "pass", ("harvest",)),
             ("water_harvest_field_potatoes", "pass", ("harvest",))])
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        compiled = [case for case in _compiled() if case.family == "fields"]
        self.assertEqual(len(compiled), 40)
        self.assertEqual(len({case.pin for case in compiled}), 4)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in compiled),
            {("harvest", "pass"): 24, ("unconverted", "pass"): 8,
             ("harvest", "fail"): 8})
        self.assertEqual({case.rule for case in compiled
                          if case.expect == "fail"},
                         {"water_harvest_field_wheat_twin"})
        self.assertEqual(
            Counter(case.plan.environment for case in compiled),
            {"bench": 32, "no_conversion": 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in compiled}), 8)
        self.assertTrue(all(case.positional for case in compiled))
        probe = _probe()
        self.assertTrue(all(probe._alone(case) for case in compiled))

    def test_the_groups_two_families_are_72_cases_over_8_layouts(self):
        """The group's catalog adds two families, ``elevators`` and
        ``fields``, written to by no other entry and appended after the
        twelfth group's in that order: 32 and 40 cases, 72 in all, over 4
        and 4 layouts, 8 in all -- the counts the group's design gives its
        runs. Neither's plan is an explosive, and no layout of either is
        pinned by a case of another family."""
        families = ("elevators", "fields")
        compiled = _compiled()
        ours = [case for case in compiled if case.family in families]
        self.assertEqual(Counter(case.family for case in ours),
                         {"elevators": 32, "fields": 40})
        self.assertEqual(len({case.pin for case in ours}), 8)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"elevators": ["BubbleElevator"],
             "fields": ["WaterHarvestField"]})
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertEqual(
            {case.pin for case in ours}
            & {case.pin for case in compiled if case.family not in families},
            set())
        found = [entry.family for entry in RULES]
        start = found.index("bubbles") + 1
        self.assertEqual(found[start:start + 2], list(families))

    def test_the_package_lists_the_thirteenth_groups_modules(self):
        """The machines package imports the elevator and the field and
        exports each, and its docstring lists each module with its rule."""
        for module, rule in (("shafts", "BubbleElevator"),
                             ("fields", "WaterHarvestField")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(" ".join(machines.__doc__.split()),
                                 rf"\* ``{module}`` -- [^*]*``{rule}``")
        doc = " ".join(machines.__doc__.split())
        self.assertIn("the water elevator and the field the water harvests "
                      "of its thirteenth, :class:`BubbleElevator` and "
                      ":class:`WaterHarvestField`", doc)

    def test_the_module_docstring_says_what_the_thirteenth_group_answers(
            self):
        """What the elevator and the field answer, their samples, that
        their cases are the rules' own, what each twin is and where it
        fails, which is positional and which stands alone in its batch, at
        what proof each is written, and that ANSWERS gains nothing for
        either."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 13 adds ``BubbleElevator``, in the "
                "module ``shafts`` and the family ``elevators``, which "
                'answers "water elevator"',
                ":attr:`~.shafts.BubbleElevator.UNITS`, rises 3, 4 and 5, "
                "its tiling's counts 1, 2 and 3",
                ":attr:`~.shafts.BubbleElevator.MOST`, 32, is ``tiled``",
                "It has no casing",
                "its up shaft on a magma block, both its columns dragging "
                "down",
                "which fails at ``risen``",
                "It holds no dust and no piston, so no case of it is "
                "positional",
                "It is written at ``run`` at rises 3, 4 and 5 and at "
                "``tiled`` at any other rise up to 32, and "
                "``proof=\"static\"`` writes it too, the ride named not "
                "judged",
                "Its landing has no rail",
                "The same group adds ``WaterHarvestField``, in the module "
                "``fields`` and the family ``fields``, which answers "
                '"wheat, carrot, potato by water"',
                "It is one size with no tiling, so its entry's depth is the "
                'row\'s "F"',
                ":attr:`~.fields.WaterHarvestField.SAMPLES`, wheat, carrots "
                "and potatoes, each cased in stone",
                "wheat asked ``unconverted`` too",
                'Plan(environment="no_conversion")',
                "every dispenser holding an empty bucket",
                "which fails at ``flooded``",
                "It holds dust, so every case of it is positional, run at "
                "all 256 hash classes and 16 seamed residues",
                "each case stands alone in its batch and its executions "
                "take turns",
                "at ``proof=\"static\"`` in another casing that carries a "
                "signal or in beetroots, the flood named not judged"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 13"):
                    doc.index("The later track's group 14")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 2)
        self.assertLess(doc.index("no sample here is a capture layout"),
                        doc.index("The later track's group 13"))

    #: The later track's group 14 cramming pen (its design, sections 4.2
    #: and 5): in the module ``pens`` and the family ``pens``, one sample
    #: with no keyword, since the rule takes no parameter.
    PENS = RuleEntry("CrammingPen", "pens", "pens", ((),), "F",
                     ("cow and sheep farms",))

    #: The sha256 of ``repr`` of the forty-five entries that stood before
    #: the fourteenth group, read off ``git archive cc021d3``'s catalog:
    #: what holds that adding the group's entries moved no other entry's
    #: samples.
    BEFORE_GROUP_14 = ("8354ffcbb3067490ddc95621a37b721c"
                       "cd0eb40156e1f3ba042249dcb6a17d3e")

    def test_the_pen_entry(self):
        """The cramming pen follows the field, in a family no other entry
        writes to, answering "cow and sheep farms", whose row names it, so
        :data:`ANSWERS` gains nothing; the row is as the plan wrote it,
        naming the shear station beside it. Its one sample is the rule
        with no keyword."""
        from heaton_voxel.craft.build.machines.pens import CrammingPen

        names = [entry.rule for entry in RULES]
        self.assertGreater(names.index("CrammingPen"),
                           names.index("WaterHarvestField"))
        entry, = [found for found in RULES if found.rule == "CrammingPen"]
        self.assertEqual(entry, self.PENS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "pens"], ["CrammingPen"])
        self.assertNotIn("CrammingPen", ANSWERS)
        self.assertIs(rule_class(entry), CrammingPen)
        self.assertEqual(
            row("CrammingPen"),
            CatalogRow(CATEGORIES[2], "cow and sheep farms",
                       ("CrammingPen", "ShearStation"), ("M5",), "F",
                       "breeding by hand"))
        self.assertEqual(samples(self.PENS), (CrammingPen(),))

    def test_no_entry_before_the_fourteenth_group_moved(self):
        """The forty-five entries before the fourteenth group's are as they
        stood at cc021d3, samples and all."""
        import hashlib

        names = [entry.rule for entry in RULES]
        before = RULES[:names.index("WaterHarvestField") + 1]
        self.assertEqual(len(before), 45)
        self.assertEqual(hashlib.sha256(repr(before).encode()).hexdigest(),
                         self.BEFORE_GROUP_14)

    def test_the_pen_cases_take_the_rules_own(self):
        """What the probe runs of the pen is its own ``cases()``: the pen
        to pass and its twin, its hopper turned west, to fail, each asked
        ``crammed``. So the family is 16 cases in eight frames over two
        layouts, none positional, none tiled and none alone in its batch,
        and no layout of it is pinned by a case of another family."""
        made = [(sample, case) for sample in samples(self.PENS)
                for case in sample.cases()]
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for _, (case, _, scenarios, expect) in made],
            [("cramming_pen", "pass", ("crammed",)),
             ("cramming_pen_twin", "fail", ("crammed",))])
        for sample, (case, circuit, scenarios, expect) in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        compiled = _compiled()
        ours = [case for case in compiled if case.family == "pens"]
        self.assertEqual(len(ours), 16)
        self.assertEqual(len({case.pin for case in ours}), 2)
        self.assertEqual(
            Counter((case.local.name, case.expect) for case in ours),
            {("crammed", "pass"): 8, ("crammed", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertFalse(any(case.positional for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        probe = _probe()
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertEqual(
            {case.pin for case in ours}
            & {case.pin for case in compiled if case.family != "pens"},
            set())

    def test_the_package_exports_the_pen(self):
        """The machines package imports the pen and exports it, and its
        docstring lists its module with its rule."""
        self.assertIn("CrammingPen", machines.__all__)
        self.assertIs(machines.CrammingPen, importlib.import_module(
            "heaton_voxel.craft.build.machines.pens").CrammingPen)
        doc = " ".join(machines.__doc__.split())
        self.assertRegex(doc, r"\* ``pens`` -- [^*]*``CrammingPen``")
        self.assertIn("the chicken cooker, the cramming pen and the shear "
                      "station of its fourteenth, :class:`ChickenCooker`, "
                      ":class:`CrammingPen` and :class:`ShearStation`", doc)

    def test_the_module_docstring_says_what_the_pen_answers(self):
        """What the pen answers, its one sample, that its cases are the
        rule's own, what its twin is and where it fails, that none is
        positional, at what proof it is written, and that ANSWERS gains
        nothing for it."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The same group adds ``CrammingPen``, in the module "
                "``pens`` and the family ``pens``, which answers "
                '"cow and sheep farms" for its cows, breeding by hand',
                "It takes no parameter, so its one sample is the rule with "
                "no keyword",
                "its hopper turned west, away from the chest",
                "which fails at ``beef``",
                "It holds no dust and no piston, so no case of it is "
                "positional",
                "It is written at ``run`` and at ``proof=\"static\"``, the "
                "cull named not judged"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        pen = doc[doc.index("The same group adds ``CrammingPen``"):
                  doc.index("And it adds ``ShearStation``")]
        self.assertEqual(
            pen.count(":data:`ANSWERS` gains nothing for it: its row names "
                      "its class"), 1)

    #: The later track's group 14 chicken cooker (its design, sections 4.1
    #: and 5): in the module ``cooker`` and the family ``cookers``, one
    #: sample cased in stone.
    COOKERS = RuleEntry("ChickenCooker", "cooker", "cookers",
                        ((("casing", "minecraft:stone"),),), "F",
                        ("chicken cooker",))

    #: The later track's group 14 shear station (its design, sections 4.3
    #: and 5): in the module ``shears`` and the family ``shears``, one
    #: sample cased in stone with one pair of shears.
    SHEARS = RuleEntry("ShearStation", "shears", "shears",
                       ((("casing", "minecraft:stone"), ("shears", 1)),),
                       "F", ("cow and sheep farms",))

    def test_the_fourteenth_groups_entries_follow_the_field_in_order(self):
        """The group's three entries follow the field, the cooker, the pen
        and the station, in the catalog's order of their rows; with them
        the catalog holds 48 entries."""
        names = [entry.rule for entry in RULES]
        start = names.index("WaterHarvestField") + 1
        self.assertEqual(names[start:start + 3],
                         ["ChickenCooker", "CrammingPen", "ShearStation"])
        self.assertEqual(start + 3, 48)

    def test_the_cooker_and_station_entries(self):
        """The cooker and the station, each in a family no other entry
        writes to, the cooker answering "chicken cooker" and the station
        "cow and sheep farms" beside the pen, whose rows name each, so
        :data:`ANSWERS` gains nothing; each row is as the plan wrote it,
        "chicken cooker" answered by its one rule and "cow and sheep
        farms" by the pen and the station. Each is one size at the row's
        "F", its one sample the rule's defaults: stone, and for the
        station one pair of shears."""
        from heaton_voxel.craft.build.machines.cooker import ChickenCooker
        from heaton_voxel.craft.build.machines.shears import ShearStation

        for expected, rule, family in (
                (self.COOKERS, ChickenCooker, "cookers"),
                (self.SHEARS, ShearStation, "shears")):
            with self.subTest(rule=expected.rule):
                entry, = [found for found in RULES
                          if found.rule == expected.rule]
                self.assertEqual(entry, expected)
                self.assertEqual([found.rule for found in RULES
                                  if found.family == family],
                                 [expected.rule])
                self.assertNotIn(expected.rule, ANSWERS)
                self.assertIs(rule_class(entry), rule)
        self.assertEqual(
            row("ChickenCooker"),
            CatalogRow(CATEGORIES[2], "chicken cooker", ("ChickenCooker",),
                       ("M5",), "F", "included"))
        self.assertEqual(row("ShearStation"), row("CrammingPen"))
        self.assertEqual(
            [entry.rule for entry in RULES
             if "chicken cooker" in entry.requested], ["ChickenCooker"])
        self.assertEqual(
            [entry.rule for entry in RULES
             if "cow and sheep farms" in entry.requested],
            ["CrammingPen", "ShearStation"])
        self.assertEqual(samples(self.COOKERS),
                         (ChickenCooker("minecraft:stone"),))
        self.assertEqual(samples(self.COOKERS), (ChickenCooker(),))
        self.assertEqual(samples(self.SHEARS),
                         (ShearStation("minecraft:stone", shears=1),))
        self.assertEqual(samples(self.SHEARS), (ShearStation(),))

    def test_the_cooker_cases_take_the_rules_own(self):
        """What the probe runs of the cooker is its own ``cases()``: the
        cooker to pass, asked ``fires`` and ``loaded`` and the four stages
        its ``stages()`` declares, and its twin, its first repeater turned
        round, asked ``fires`` alone, to fail. So the family is 56 cases in
        eight frames over two layouts, every one positional, none tiled,
        none explosive and none alone in its batch; the four stages, and
        no case of the twin, are marked stages, and ``boxed`` alone stands
        a player."""
        probe = _probe()
        sample, = samples(self.COOKERS)
        made = sample.cases()
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("chicken_cooker", "pass",
              ("fires", "loaded", "lays", "cooks", "brood", "boxed")),
             ("chicken_cooker_twin", "fail", ("fires",))])
        for case, circuit, scenarios, expect in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        self.assertEqual(set(sample.stages()),
                         {"lays", "cooks", "brood", "boxed"})
        ours = [case for case in _compiled() if case.family == "cookers"]
        self.assertEqual(len(ours), 56)
        self.assertEqual(len({case.pin for case in ours}), 2)
        self.assertEqual(
            Counter((case.local.name, case.expect, probe.is_stage(case))
                    for case in ours),
            {("fires", "pass", False): 8, ("loaded", "pass", False): 8,
             ("lays", "pass", True): 8, ("cooks", "pass", True): 8,
             ("brood", "pass", True): 8, ("boxed", "pass", True): 8,
             ("fires", "fail", False): 8})
        self.assertEqual({case.rule for case in ours
                          if case.expect == "fail"},
                         {"chicken_cooker_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertTrue(all(case.positional for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertEqual({case.local.name for case in ours
                          if case.scenario.players}, {"boxed"})

    def test_the_station_cases_take_the_rules_own(self):
        """What the probe runs of the station is its own ``cases()``: the
        station to pass, asked ``fires`` and the two stages its
        ``stages()`` declares, ``shears`` and ``grazes``, and its twin, its
        observer turned away, asked ``fires`` alone, to fail. So the family
        is 32 cases in eight frames over two layouts, every one
        positional, none tiled, none explosive and none alone in its
        batch; the two stages, and no case of the twin, are marked
        stages."""
        probe = _probe()
        sample, = samples(self.SHEARS)
        made = sample.cases()
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("shear_station", "pass", ("fires", "shears", "grazes")),
             ("shear_station_twin", "fail", ("fires",))])
        for case, circuit, scenarios, expect in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        self.assertEqual(set(sample.stages()), {"shears", "grazes"})
        ours = [case for case in _compiled() if case.family == "shears"]
        self.assertEqual(len(ours), 32)
        self.assertEqual(len({case.pin for case in ours}), 2)
        self.assertEqual(
            Counter((case.local.name, case.expect, probe.is_stage(case))
                    for case in ours),
            {("fires", "pass", False): 8, ("shears", "pass", True): 8,
             ("grazes", "pass", True): 8, ("fires", "fail", False): 8})
        self.assertEqual({case.rule for case in ours
                          if case.expect == "fail"},
                         {"shear_station_twin"})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertTrue(all(case.positional for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertFalse(any(case.scenario.players for case in ours))

    def test_the_groups_stages_plan_at_one_copy_an_execution(self):
        """The fourteenth group's stages are planned one copy an execution,
        and its signal cases at every class and residue, 272 copies an
        execution, as ``--family cookers --dry-run`` and ``--family shears
        --dry-run`` plan them; the pen, holding no dust, one copy an
        execution. Planned with no player reach, as a development run
        plans; nothing is launched."""
        probe = _probe()
        compiled = _compiled()
        for family, stages, signals in (("cookers", 32, 24),
                                        ("shears", 16, 16),
                                        ("pens", 0, 16)):
            with self.subTest(family=family):
                ours = [case for case in compiled if case.family == family]
                self.assertEqual(probe.stage_faults(ours), [])
                _, plan = probe.plan_launch(ours, 1, repeats=1, reach=None,
                                            classes=None, seams=16)
                copies = Counter(
                    (probe.is_stage(planned.case), len(planned.runs[0]))
                    for planned in plan["cases"].values())
                expected = Counter()
                if stages:
                    expected[(True, 1)] = stages
                expected[(False, 1 if family == "pens" else 272)] = signals
                self.assertEqual(copies, expected)

    def test_the_fourteenth_groups_stand_is_the_cookers_boxed(self):
        """The one scenario of the fourteenth group to begin with a
        ``Stand`` is the cooker's ``boxed``, a player stood in the hen cell
        before its wake, which the rule of a start from rest takes as it
        takes the station's ``ridden``."""
        names = [entry.rule for entry in RULES]
        ours = RULES[names.index("ChickenCooker"):
                     names.index("ShearStation") + 1]
        standing = [(rule, scenario) for entry in ours
                    for instance in samples(entry)
                    for rule, _, scenarios, _ in instance.cases()
                    for scenario in scenarios
                    if isinstance(scenario.steps[0], Stand)]
        self.assertEqual([(rule, scenario.name)
                          for rule, scenario in standing],
                         [("chicken_cooker", "boxed")])
        _, scenario = standing[0]
        self.assertTrue(_starts_at_rest(scenario))

    def test_the_groups_three_families_are_104_cases_over_6_layouts(self):
        """The group's catalog adds three families, ``cookers``, ``pens``
        and ``shears``, written to by no other entry and appended after the
        thirteenth group's in that order: 56, 16 and 32 cases, 104 in all,
        over 2 layouts each, 6 in all -- the counts the group's design
        gives its runs. No plan of them is an explosive, and no layout of
        any is pinned by a case of another family, a capture's among
        them."""
        families = ("cookers", "pens", "shears")
        compiled = _compiled()
        ours = [case for case in compiled if case.family in families]
        self.assertEqual(Counter(case.family for case in ours),
                         {"cookers": 56, "pens": 16, "shears": 32})
        self.assertEqual(len(ours), 104)
        self.assertEqual(len({case.pin for case in ours}), 6)
        self.assertEqual(
            {family: [entry.rule for entry in RULES
                      if entry.family == family] for family in families},
            {"cookers": ["ChickenCooker"], "pens": ["CrammingPen"],
             "shears": ["ShearStation"]})
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertEqual(
            {case.pin for case in ours}
            & {case.pin for case in compiled if case.family not in families},
            set())
        from heaton_voxel.craft.build.machines.cooker import ChickenCooker

        self.assertNotIn(ChickenCooker.sources().layout_digest(),
                         {case.pin for case in ours})
        found = [entry.family for entry in RULES]
        start = found.index("fields") + 1
        self.assertEqual(found[start:start + 3], list(families))

    def test_the_package_exports_the_cooker_and_the_station(self):
        """The machines package imports the cooker and the station and
        exports each, and its docstring lists each module with its rule,
        and the lava's module beside them."""
        doc = " ".join(machines.__doc__.split())
        for module, rule in (("cooker", "ChickenCooker"),
                             ("shears", "ShearStation")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(doc, rf"\* ``{module}`` -- [^*]*``{rule}``")
        self.assertRegex(doc, r"\* ``ecology`` -- [^*]*``lava_faults``")

    def test_the_module_docstring_says_what_the_cooker_and_station_answer(
            self):
        """What the cooker and the station answer, their samples, that
        their cases are the rules' own and which are stages, what each
        twin is and where it fails, which are positional, at what proof
        each is written, that ANSWERS gains nothing for either, and that
        the row "cow and sheep farms" is answered by both its rules."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 14 adds ``ChickenCooker``, in the "
                "module ``cooker`` and the family ``cookers``, which answers "
                '"chicken cooker"',
                "its one sample is cased in stone, the rule's default",
                "the cooker asked ``fires`` and ``loaded``",
                "``lays``, ``cooks``, ``brood`` and ``boxed``, the scenarios "
                "its mobs need, each declared a stage by the rule's "
                "``stages()``",
                "its first repeater turned round so the ring never closes",
                "which fails at ``first_fire``",
                "its signal scenarios run at all 256 hash classes and 16 "
                "seamed residues, and its four stages one copy an execution "
                "at ten interior classes",
                "it builds only once the family ``captures`` has settled its "
                "trough (``chicken_cooker_capture``), which is no sample "
                "here",
                "It is written at ``run, staged`` alone, "
                "``proof=\"static\"`` writing none",
                "And it adds ``ShearStation``, in the module ``shears`` and "
                "the family ``shears``, which answers \"cow and sheep farms\" "
                "for its sheep",
                "its one sample is cased in stone with one pair of shears, "
                "the rule's defaults",
                "``shears`` and ``grazes``, a sheep spawned in its cell, each "
                "declared a stage by the rule's ``stages()``",
                "its observer turned away, watching north",
                "which fails at ``armed``",
                "``fires`` runs at all 256 hash classes and 16 seamed "
                "residues, and its two stages one copy an execution at ten "
                "interior classes",
                'So the row "cow and sheep farms" is answered by both of its '
                "rules."):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        group = doc[doc.index("The later track's group 14"):
                    doc.index("The later track's group 15")]
        self.assertEqual(
            group.count(":data:`ANSWERS` gains nothing for it: its row names "
                        "its class"), 3)
        self.assertLess(doc.index("The later track's group 14 adds "
                                  "``ChickenCooker``"),
                        doc.index("The same group adds ``CrammingPen``"))
        self.assertLess(doc.index("The same group adds ``CrammingPen``"),
                        doc.index("And it adds ``ShearStation``"))

    #: The later track's group 15 honey station (its design, sections 4.1
    #: and 5): in the module ``apiary`` and the family ``apiaries``, one
    #: sample, the rule with no keyword.
    APIARIES = RuleEntry("HoneyStation", "apiary", "apiaries", ((),),
                         "F for harvest; bee production S",
                         ("honey and bee farms",))

    #: The sha256 of ``repr`` of the forty-eight entries that stood before
    #: the fifteenth group, read off ``git archive a1ff2fb``'s catalog.
    BEFORE_GROUP_15 = ("260efe4c400388c44b435d09ca33f9cb"
                       "1e20067fe131c8181951688e9eaeeabb")

    def test_no_entry_before_the_fifteenth_group_moved(self):
        """The forty-eight entries before the fifteenth group's are as they
        stood at a1ff2fb, samples and all, and the honey station follows
        them."""
        import hashlib

        names = [entry.rule for entry in RULES]
        start = names.index("ShearStation") + 1
        self.assertEqual(start, 48)
        self.assertEqual(
            hashlib.sha256(repr(RULES[:start]).encode()).hexdigest(),
            self.BEFORE_GROUP_15)
        self.assertEqual(names[start], "HoneyStation")

    def test_the_honey_station_entry(self):
        """The honey station, in a family no other entry writes to,
        answering "honey and bee farms", whose row names it, so
        :data:`ANSWERS` gains nothing; the row is as the plan wrote it and
        the entry's depth is the row's, since no case holds a bee. Its one
        sample is the rule with no keyword: stone, one pair of shears."""
        from heaton_voxel.craft.build.machines.apiary import HoneyStation

        entry, = [found for found in RULES if found.rule == "HoneyStation"]
        self.assertEqual(entry, self.APIARIES)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "apiaries"], ["HoneyStation"])
        self.assertEqual([found.rule for found in RULES
                          if "honey and bee farms" in found.requested],
                         ["HoneyStation"])
        self.assertNotIn("HoneyStation", ANSWERS)
        self.assertIs(rule_class(entry), HoneyStation)
        self.assertEqual(
            row("HoneyStation"),
            CatalogRow(CATEGORIES[2], "honey and bee farms",
                       ("HoneyStation",), ("M5",),
                       "F for harvest; bee production S", "included"))
        self.assertEqual(entry.depth, row("HoneyStation").depth)
        self.assertEqual(samples(entry),
                         (HoneyStation("minecraft:stone", shears=1),))

    def test_the_honey_station_cases_take_the_rules_own(self):
        """What the probe runs of the honey station is its own ``cases()``:
        the station to pass and its twin, its line one dust too long, to
        fail, each asked ``fills``. So the family is 16 cases in eight
        frames over two layouts, every one positional, none a stage, tiled,
        explosive or alone in its batch, and no layout of it is pinned by a
        case of another family."""
        probe = _probe()
        sample, = samples(self.APIARIES)
        made = sample.cases()
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("honey_station", "pass", ("fills",)),
             ("honey_station_twin", "fail", ("fills",))])
        for case, circuit, scenarios, expect in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        compiled = _compiled()
        ours = [case for case in compiled if case.family == "apiaries"]
        self.assertEqual(len(ours), 16)
        self.assertEqual(len({case.pin for case in ours}), 2)
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect)
                    for case in ours),
            {("honey_station", "fills", "pass"): 8,
             ("honey_station_twin", "fills", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertTrue(all(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertEqual(
            {case.pin for case in ours}
            & {case.pin for case in compiled if case.family != "apiaries"},
            set())

    def test_the_honey_station_plans_at_every_class_and_residue(self):
        """The family is planned at 272 copies an execution, 256 hash
        classes and 16 seamed residues, as ``--family apiaries --dry-run``
        plans it; nothing is launched."""
        probe = _probe()
        ours = [case for case in _compiled() if case.family == "apiaries"]
        self.assertEqual(probe.stage_faults(ours), [])
        _, plan = probe.plan_launch(ours, 1, repeats=1, reach=None,
                                    classes=None, seams=16)
        self.assertEqual(Counter(len(planned.runs[0])
                                 for planned in plan["cases"].values()),
                         {272: 16})

    def test_the_package_exports_the_honey_station(self):
        """The machines package imports the honey station and exports it,
        and its docstring lists its module with its rule."""
        self.assertIn("HoneyStation", machines.__all__)
        self.assertIs(machines.HoneyStation, importlib.import_module(
            "heaton_voxel.craft.build.machines.apiary").HoneyStation)
        doc = " ".join(machines.__doc__.split())
        self.assertRegex(doc, r"\* ``apiary`` -- [^*]*``HoneyStation``")
        self.assertRegex(doc, r"the honey station[^.]* of its fifteenth, "
                              r":class:`HoneyStation` and :class:`TreeFarm`")

    def test_the_module_docstring_says_what_the_honey_station_answers(self):
        """What the honey station answers and for which half, its one
        sample, that its cases are the rule's own, what its twin is and
        where it fails, that every case is positional, at what proof it is
        written, and that ANSWERS gains nothing for it."""
        doc = " ".join(catalog.__doc__.split())
        for words in (
                "The later track's group 15 adds ``HoneyStation``, in the "
                "module ``apiary`` and the family ``apiaries``, which answers "
                '"honey and bee farms" for its harvest',
                "no case holds a bee, and the owner brings them",
                "Its one sample is the rule with no keyword, cased in stone "
                "with one pair of shears",
                "so the line is one dust too long",
                "which fails at ``armed_1``",
                "every case of it is positional, run at all 256 hash classes "
                "and 16 seamed residues, and none is a stage",
                "It is written at ``run`` alone, ``proof=\"static\"`` writing "
                "none, since no rest rule judges a hive"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        station = doc[doc.index("The later track's group 15 adds "
                                "``HoneyStation``"):
                      doc.index("no other casing ``equivalent``.",
                                doc.index("The later track's group 15"))]
        self.assertEqual(
            station.count(":data:`ANSWERS` gains nothing for it: its row "
                          "names its class"), 1)

    #: The later track's group 15 tree farm (its design, sections 4.2 and
    #: 5): in the module ``timber`` and the family ``timbers``, one sample,
    #: the rule with no keyword.
    TIMBERS = RuleEntry("TreeFarm", "timber", "timbers", ((),), "F",
                        ("tree farm",))

    def test_the_fifteenth_group_makes_fifty_entries_and_forty_rows(self):
        """The honey station and the tree farm are the forty-ninth and
        fiftieth entries, and with them the entries answer forty of the
        plan's fifty rows, where they answered thirty-eight before."""
        self.assertEqual([entry.rule for entry in RULES[48:50]],
                         ["HoneyStation", "TreeFarm"])
        self.assertEqual(len(CATALOG), 50)
        for count, answered in ((48, 38), (50, 40)):
            with self.subTest(entries=count):
                self.assertEqual(
                    len({requested for entry in RULES[:count]
                         for requested in entry.requested}), answered)

    def test_the_tree_farm_entry(self):
        """The tree farm, in a family no other entry writes to, answering
        "tree farm", whose row names it twice, by its piston form and its
        TNT form, so :data:`ANSWERS` gains nothing; the row is as the plan
        wrote it. Its one sample is the rule with no keyword, cased in
        stone, and neither it nor any case of it holds a charge: the TNT
        form is not written."""
        from heaton_voxel.craft.build.machines.timber import TreeFarm

        entry, = [found for found in RULES if found.rule == "TreeFarm"]
        self.assertEqual(entry, self.TIMBERS)
        self.assertEqual([found.rule for found in RULES
                          if found.family == "timbers"], ["TreeFarm"])
        self.assertEqual([found.rule for found in RULES
                          if "tree farm" in found.requested], ["TreeFarm"])
        self.assertNotIn("TreeFarm", ANSWERS)
        self.assertIs(rule_class(entry), TreeFarm)
        self.assertEqual(
            row("TreeFarm"),
            CatalogRow(CATEGORIES[2], "tree farm",
                       ("TreeFarm(pistons)", "TreeFarm(tnt)"),
                       ("M5", "M8"), "F", "replanting by a player"))
        self.assertEqual(entry.depth, row("TreeFarm").depth)
        self.assertEqual(samples(entry), (TreeFarm("minecraft:stone"),))
        self.assertFalse([part for part in TreeFarm().circuit().parts
                          if part.kind == "tnt"])

    def test_the_tree_farm_cases_take_the_rules_own(self):
        """What the probe runs of the tree farm is its own ``cases()``: the
        farm asked ``fells``, ``full`` and ``grows``, to pass, and its
        twin, its receiver turned round, asked ``fells`` alone, to fail. So
        the family is 32 cases in eight frames over two layouts, every one
        positional, none a stage, tiled, explosive or alone in its batch,
        and no layout of it is pinned by a case of another family; only a
        ``grows``, which draws on the level's random, has a trace that is
        chance."""
        probe = _probe()
        sample, = samples(self.TIMBERS)
        made = sample.cases()
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made],
            [("tree_farm", "pass", ("fells", "full", "grows")),
             ("tree_farm_twin", "fail", ("fells",))])
        for case, circuit, scenarios, expect in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())
        compiled = _compiled()
        ours = [case for case in compiled if case.family == "timbers"]
        self.assertEqual(len(ours), 32)
        self.assertEqual(len({case.pin for case in ours}), 2)
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect)
                    for case in ours),
            {("tree_farm", "fells", "pass"): 8,
             ("tree_farm", "full", "pass"): 8,
             ("tree_farm", "grows", "pass"): 8,
             ("tree_farm_twin", "fells", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertTrue(all(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertEqual({case.local.name for case in ours
                          if probe.trace_by_chance(case)}, {"grows"})
        self.assertEqual(
            {case.pin for case in ours}
            & {case.pin for case in compiled if case.family != "timbers"},
            set())

    def test_no_batch_of_the_tree_farm_holds_two_that_grow(self):
        """Planned as ``--family timbers`` runs it, each of its two
        launches of five repeats, every execution of every case stands 272
        copies, 256 hash classes and 16 seamed residues, and no batch holds
        two ``grows``: farms are felled at ticks of their own, and the
        design argues that two such cases at once would stay inside a
        tick's scheduled ticks, which no run has shown. Nothing is
        launched. Not held of nothing: every ``grows`` shares its batch
        with a case that does not grow."""
        probe = _probe()
        ours = [case for case in _compiled() if case.family == "timbers"]
        self.assertEqual(probe.stage_faults(ours), [])
        names = {case.id: case.local.name for case in ours}
        for launch in (1, 2):
            with self.subTest(launch=launch):
                _, plan = probe.plan_launch(
                    ours, launch, repeats=5, reach=probe.PLAYER_REACH,
                    classes=None, seams=16)
                self.assertEqual(
                    Counter(len(run) for planned in plan["cases"].values()
                            for run in planned.runs), {272: 160})
                growing = [Counter(names[case] == "grows" for case in batch)
                           for batch in plan["batches"].values()]
                self.assertEqual(sum(batch[True] for batch in growing), 8)
                self.assertEqual(max(batch[True] for batch in growing), 1)
                self.assertTrue(all(batch[False] for batch in growing
                                    if batch[True]))

    def test_the_groups_two_families_are_48_cases_over_4_layouts(self):
        """The fifteenth group's catalog adds two families, ``apiaries``
        and ``timbers``, appended after the fourteenth group's in that
        order: 16 and 32 cases, 48 in all, over 2 layouts each, 4 in all --
        the counts the group's design gives its runs."""
        families = ("apiaries", "timbers")
        ours = [case for case in _compiled() if case.family in families]
        self.assertEqual(Counter(case.family for case in ours),
                         {"apiaries": 16, "timbers": 32})
        self.assertEqual(len({case.pin for case in ours}), 4)
        found = [entry.family for entry in RULES]
        self.assertEqual(found[48:50], list(families))

    def test_the_package_exports_the_tree_farm(self):
        """The machines package imports the tree farm and exports it, and
        its docstring lists its module with its rule."""
        self.assertIn("TreeFarm", machines.__all__)
        self.assertIs(machines.TreeFarm, importlib.import_module(
            "heaton_voxel.craft.build.machines.timber").TreeFarm)
        doc = " ".join(machines.__doc__.split())
        self.assertRegex(doc, r"\* ``timber`` -- [^*]*``TreeFarm``")

    def test_the_module_docstring_says_what_the_tree_farm_answers(self):
        """What the tree farm answers and in which form, that the TNT form
        stays open, its one sample, what its cases ask and where its twin
        fails, that every case is positional and none a stage, that no
        batch holds two that grow, at what proof it is written, and that
        ANSWERS gains nothing for it."""
        doc = " ".join(catalog.__doc__.split())
        farm = doc[doc.index("The same group adds ``TreeFarm``"):
                   doc.index("The later track's group 16")]
        for words in (
                "in the module ``timber`` and the family ``timbers``, which "
                'answers "tree farm" in its piston form, the row\'s '
                "``TreeFarm(pistons)``",
                "The row's other form, ``TreeFarm(tnt)``, is not written and "
                "stays open",
                "its one sample is the rule with no keyword, cased in stone",
                "asked ``fells``, trunks of 5, 7 and 6 set by hand, "
                "``full``,",
                "and ``grows``, three trees grown by random ticks",
                "its receiver turned round, asked ``twin_scenarios()``, "
                "which fails at ``out_0``",
                "every case of it is positional, run at all 256 hash classes "
                "and 16 seamed residues",
                "so none is a stage",
                "no batch of a launch holds two ``grows``",
                "It is written at ``run`` on stone alone, "
                "``proof=\"static\"`` writing none"):
            with self.subTest(words=words):
                self.assertIn(words, farm)
        self.assertEqual(
            farm.count(":data:`ANSWERS` gains nothing for it: its row names "
                       "its class"), 1)
        self.assertLess(doc.index("The later track's group 15 adds "
                                  "``HoneyStation``"),
                        doc.index("The same group adds ``TreeFarm``"))

    #: The later track's group 16 (its design, sections 4 and 5): the
    #: spawner grinder in the module ``grinder`` and the family
    #: ``grinders``, and the mob tower in the module ``mobtower`` and the
    #: family ``towers``, one sample each, the rule with no keyword.
    GRINDERS = RuleEntry("SpawnerGrinder", "grinder", "grinders", ((),), "Y",
                         ("spawner XP farm",))
    TOWERS = RuleEntry("MobTower", "mobtower", "towers", ((),), "Y",
                       ("dark-room platforms",))

    #: The sha256 of ``repr`` of the fifty entries that stood before the
    #: sixteenth group, read off b306f2f's catalog.
    BEFORE_GROUP_16 = ("d08b6211b9258acdf52ac69f713f7cbc"
                       "84ebaffd7f0441d25e3d97232b81e13d")

    def test_the_sixteenth_group_makes_52_entries_and_42_rows(self):
        """The fifty entries before the sixteenth group's are as they stood
        at b306f2f, samples and all; the spawner grinder and the mob tower
        follow them, and with them the entries answer forty-two of the
        plan's fifty rows, where they answered forty before."""
        import hashlib

        self.assertEqual(
            hashlib.sha256(repr(RULES[:50]).encode()).hexdigest(),
            self.BEFORE_GROUP_16)
        self.assertEqual(RULES[50:52], (self.GRINDERS, self.TOWERS))
        for count, answered in ((50, 40), (52, 42)):
            with self.subTest(entries=count):
                self.assertEqual(
                    len({requested for entry in RULES[:count]
                         for requested in entry.requested}), answered)

    def test_the_spawner_grinder_and_mob_tower_entries(self):
        """Each in a family no other entry writes to, answering a row that
        names it, so :data:`ANSWERS` gains nothing; the rows are as the
        plan wrote them and each entry's depth is its row's. The one sample
        of each is the rule with no keyword, cased in stone."""
        from heaton_voxel.craft.build.machines.grinder import SpawnerGrinder
        from heaton_voxel.craft.build.machines.mobtower import MobTower

        for entry, rule, status in (
                (self.GRINDERS, SpawnerGrinder, "needs a surveyed spawner"),
                (self.TOWERS, MobTower, "included")):
            with self.subTest(rule=entry.rule):
                requested, = entry.requested
                self.assertEqual([found for found in RULES
                                  if found.rule == entry.rule
                                  or found.family == entry.family
                                  or requested in found.requested], [entry])
                self.assertNotIn(entry.rule, ANSWERS)
                self.assertIs(rule_class(entry), rule)
                self.assertEqual(
                    row(entry.rule),
                    CatalogRow(CATEGORIES[2], requested, (entry.rule,),
                               ("M5",), "Y", status))
                self.assertEqual(entry.depth, row(entry.rule).depth)
                self.assertEqual(samples(entry), (rule("minecraft:stone"),))

    def _holds_the_rules_own_cases(self, sample, expected) -> None:
        """``sample``'s ``cases()`` are ``expected``, ``(case id, expect,
        scenario names)`` each, over its own circuit and scenarios and its
        twin's, neither tiled."""
        made = sample.cases()
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in made], expected)
        for case, circuit, scenarios, expect in made:
            with self.subTest(case=case):
                self.assertIsNone(circuit.tiles)
                if expect == "fail":
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.twin().layout_digest())
                else:
                    self.assertEqual(scenarios, sample.scenarios())
                    self.assertEqual(circuit.layout_digest(),
                                     sample.circuit().layout_digest())

    def test_the_spawner_grinder_cases_take_the_rules_own(self):
        """What the probe runs of the grinder is its own ``cases()``: the
        grinder to pass its four scenarios and its twin, its drop two
        blocks deeper, to fail ``falls``. So the family is 40 cases in
        eight frames over two layouts. It holds no dust, so none is
        positional and none a stage, though each spawns or places what
        makes its mobs and stands a player; none is alone in its batch, and
        the capture of its water is no sample here."""
        probe = _probe()
        sample, = samples(self.GRINDERS)
        self._holds_the_rules_own_cases(sample, [
            ("spawner_grinder", "pass",
             ("falls", "grinds_zombie", "grinds_skeleton", "kept")),
            ("spawner_grinder_twin", "fail", ("falls",))])
        self.assertFalse(hasattr(sample, "stages"))
        ours = [case for case in _compiled() if case.family == "grinders"]
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect)
                    for case in ours),
            {("spawner_grinder", "falls", "pass"): 8,
             ("spawner_grinder", "grinds_zombie", "pass"): 8,
             ("spawner_grinder", "grinds_skeleton", "pass"): 8,
             ("spawner_grinder", "kept", "pass"): 8,
             ("spawner_grinder_twin", "falls", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertFalse(any(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertTrue(all(case.scenario.players for case in ours))
        self.assertNotIn(type(sample).sources().layout_digest(),
                         {case.pin for case in ours})

    def test_the_mob_tower_cases_take_the_rules_own(self):
        """What the probe runs of the tower is its own ``cases()``: the
        tower to pass ``flushes`` and the three stages its ``stages()``
        declares, and its twin, its falling comparator turned round, to
        fail ``flushes``. So the family is 40 cases in eight frames over
        two layouts, every one positional and alone in its batch; the three
        stages, and no case of the twin, are marked stages, and the two
        yields alone stand a player."""
        probe = _probe()
        sample, = samples(self.TOWERS)
        self._holds_the_rules_own_cases(sample, [
            ("mob_tower", "pass", ("flushes", "sweeps", "noon", "midnight")),
            ("mob_tower_twin", "fail", ("flushes",))])
        self.assertEqual(set(sample.stages()), {"sweeps", "noon", "midnight"})
        ours = [case for case in _compiled() if case.family == "towers"]
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect,
                     probe.is_stage(case)) for case in ours),
            {("mob_tower", "flushes", "pass", False): 8,
             ("mob_tower", "sweeps", "pass", True): 8,
             ("mob_tower", "noon", "pass", True): 8,
             ("mob_tower", "midnight", "pass", True): 8,
             ("mob_tower_twin", "flushes", "fail", False): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertTrue(all(case.positional for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertTrue(all(probe._alone(case) for case in ours))
        self.assertEqual({case.local.name for case in ours
                          if case.scenario.players}, {"noon", "midnight"})

    def test_the_groups_two_families_are_80_cases_over_4_layouts(self):
        """Planned as ``--family grinders --dry-run`` and ``--family towers
        --dry-run`` plan them: 40 cases each, over 2 layouts each that no
        case of another family pins, with no stage fault. Every grinder
        case stands one copy an execution, as the tower's 24 stages do, and
        the tower's 16 signal cases stand 272, 256 hash classes and 16
        seamed residues. Nothing is launched."""
        probe = _probe()
        compiled = _compiled()
        for family, copies in (
                ("grinders", {(False, 1): 40}),
                ("towers", {(True, 1): 24, (False, 272): 16})):
            with self.subTest(family=family):
                ours = [case for case in compiled if case.family == family]
                pins = {case.pin for case in ours}
                self.assertEqual((len(ours), len(pins)), (40, 2))
                self.assertEqual(
                    pins & {case.pin for case in compiled
                            if case.family != family}, set())
                self.assertEqual(probe.stage_faults(ours), [])
                _, plan = probe.plan_launch(
                    ours, 1, repeats=1, reach=probe.PLAYER_REACH,
                    classes=None, seams=16)
                self.assertEqual(
                    Counter((probe.is_stage(planned.case),
                             len(planned.runs[0]))
                            for planned in plan["cases"].values()), copies)

    def test_the_package_exports_the_grinder_and_the_tower(self):
        """The machines package imports the spawner grinder and the mob
        tower and exports each, and its docstring lists each module with
        its rule."""
        doc = " ".join(machines.__doc__.split())
        for module, rule in (("grinder", "SpawnerGrinder"),
                             ("mobtower", "MobTower")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(doc, rf"\* ``{module}`` -- [^*]*``{rule}``")
        self.assertIn("the spawner grinder and the mob tower of its "
                      "sixteenth, :class:`SpawnerGrinder` and "
                      ":class:`MobTower`", doc)

    def test_the_module_docstring_says_what_the_sixteenth_group_answers(
            self):
        """What the grinder and the tower answer, that the grinder's
        spawner is a need, their samples, that their cases are the rules'
        own, what each twin is and where it fails, which are positional and
        which stages, at what proof each is written, and that ANSWERS gains
        nothing for either."""
        doc = " ".join(catalog.__doc__.split())
        start = doc.index("The later track's group 16 adds "
                          "``SpawnerGrinder``")
        middle = doc.index("The same group adds ``MobTower``")
        end = doc.index("The later track's group 17")
        self.assertLess(doc.index("The same group adds ``TreeFarm``"), start)
        for text, said in (
                (doc[start:middle], (
                    "in the module ``grinder`` and the family ``grinders``, "
                    'which answers "spawner XP farm"',
                    "The spawner is a need and no part",
                    "its drop two blocks deeper so that nothing lives",
                    "which fails at ``landed``",
                    "no case of it is positional and none is a stage",
                    "(``spawner_grinder_capture``), which is no sample here",
                    "It is written at ``run`` on stone, and in another "
                    "casing at ``proof=\"static\"``")),
                (doc[middle:end], (
                    "in the module ``mobtower`` and the family ``towers``, "
                    'which answers "dark-room platforms"',
                    "each of the three declared a stage by the rule's "
                    "``stages()``",
                    "the comparator of the falling edge turned round",
                    "which fails at ``back``",
                    "``flushes`` runs at all 256 hash classes and 16 seamed "
                    "residues, and its three stages one copy an execution at "
                    "ten interior classes",
                    "``flushes`` sets the clock under the ``turning`` "
                    "environment and awaits none, ``sweeps`` awaits the "
                    "clock it sets, and ``noon`` and ``midnight`` fill a "
                    "biome round them, so each stands alone in its batch",
                    "It is written at ``run, staged`` on stone alone, "
                    "``proof=\"static\"`` writing none"))):
            for words in said + (
                    "its one sample is the rule with no keyword, cased in "
                    "stone",):
                with self.subTest(words=words):
                    self.assertIn(words, text)
            self.assertEqual(
                text.count(":data:`ANSWERS` gains nothing for it: its row "
                           "names its class"), 1)

    #: The later track's group 17 (its design, sections 4 and 5): the iron
    #: farm in the module ``ironfarm`` and the family ``ironworks``, one
    #: sample, the rule with no keyword; and the portal gold farm in the
    #: module ``goldfarm`` and the family ``portals``, 2, 3, 4 and 21 wide.
    IRONWORKS = RuleEntry("IronFarm", "ironfarm", "ironworks", ((),), "Y",
                          ("iron farm",))
    PORTALS = RuleEntry(
        "PortalGoldFarm", "goldfarm", "portals",
        tuple((("width", width), ("casing", "minecraft:stone"))
              for width in (2, 3, 4, 21)), "F (tiled)", ("gold farm",))

    #: The sha256 of ``repr`` of the fifty-two entries that stood before the
    #: seventeenth group, read off 1410944's catalog.
    BEFORE_GROUP_17 = ("cd31ce4c968e7147f03559f2ead91f8b"
                       "e6f523dd2ed658e36fe61d74ead6dc7c")

    def test_the_seventeenth_group_makes_54_entries_and_44_rows(self):
        """The fifty-two entries before the seventeenth group's are as they
        stood at 1410944, samples and all; the iron farm and the portal
        gold farm follow them, and with them the entries answer forty-four
        of the plan's fifty rows, where they answered forty-two before."""
        import hashlib

        self.assertEqual(
            hashlib.sha256(repr(RULES[:52]).encode()).hexdigest(),
            self.BEFORE_GROUP_17)
        self.assertEqual(RULES[52:54], (self.IRONWORKS, self.PORTALS))
        for count, answered in ((52, 42), (54, 44)):
            with self.subTest(entries=count):
                self.assertEqual(
                    len({requested for entry in RULES[:count]
                         for requested in entry.requested}), answered)

    def test_the_iron_farm_and_portal_gold_farm_entries(self):
        """Each in a family no other entry writes to, answering a row that
        names it, so :data:`ANSWERS` gains nothing; the rows are as the
        plan wrote them. The iron farm is written at "Y", what its row was
        pending being settled, and the portal farm, built tiled, at "F
        (tiled)"; its row names a second rule, for the nether, which no
        entry is. The iron farm's one sample is the rule with no keyword,
        cased in stone, and the portal farm's are its own :attr:`WIDTHS`,
        the narrowest and the widest portal the game keeps among them."""
        from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm
        from heaton_voxel.craft.build.machines.ironfarm import IronFarm

        for entry, rule, expected in (
                (self.IRONWORKS, IronFarm, CatalogRow(
                    CATEGORIES[2], "iron farm", ("IronFarm",), ("M5",),
                    "Y, pending phase 5 (villager brains with no player)",
                    "included")),
                (self.PORTALS, PortalGoldFarm, CatalogRow(
                    CATEGORIES[2], "gold farm",
                    ("NetherGoldFarm", "PortalGoldFarm"), ("M8",),
                    "F; nether spawning S unless a nether test spawns",
                    "the portal variant needs no site"))):
            with self.subTest(rule=entry.rule):
                requested, = entry.requested
                self.assertEqual([found for found in RULES
                                  if found.rule == entry.rule
                                  or found.family == entry.family
                                  or requested in found.requested], [entry])
                self.assertNotIn(entry.rule, ANSWERS)
                self.assertIs(rule_class(entry), rule)
                self.assertEqual(row(entry.rule), expected)
        self.assertNotIn("NetherGoldFarm", {entry.rule for entry in RULES})
        self.assertEqual(samples(self.IRONWORKS),
                         (IronFarm("minecraft:stone"),))
        self.assertEqual(PortalGoldFarm.WIDTHS, (2, 3, 4, 21))
        self.assertEqual((PortalGoldFarm.NARROWEST, PortalGoldFarm.WIDEST),
                         (2, 21))
        self.assertEqual(
            samples(self.PORTALS),
            tuple(PortalGoldFarm(width, casing="minecraft:stone")
                  for width in PortalGoldFarm.WIDTHS))

    def test_the_iron_farm_cases_take_the_rules_own(self):
        """What the probe runs of the iron farm is its own ``cases()``: the
        farm to pass ``golems`` and ``nights`` and its twin, its slot shut,
        to fail ``golems``. So the family is 24 cases in eight frames over
        two layouts. It holds no dust, so none is positional and none a
        stage, though each spawns its mobs; none stands a player, and
        ``nights`` alone, which sets the clock, stands alone in its
        batch."""
        probe = _probe()
        sample, = samples(self.IRONWORKS)
        self._holds_the_rules_own_cases(sample, [
            ("iron_farm", "pass", ("golems", "nights")),
            ("iron_farm_twin", "fail", ("golems",))])
        self.assertFalse(hasattr(sample, "stages"))
        ours = [case for case in _compiled() if case.family == "ironworks"]
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect,
                     probe._alone(case)) for case in ours),
            {("iron_farm", "golems", "pass", False): 8,
             ("iron_farm", "nights", "pass", True): 8,
             ("iron_farm_twin", "golems", "fail", False): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertFalse(any(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(case.scenario.players for case in ours))
        self.assertEqual(
            {case.local.name for case in ours
             if any(isinstance(step, SetTime)
                    for step in case.scenario.steps)}, {"nights"})

    def test_the_portal_gold_farm_cases_take_the_rules_own(self):
        """What the probe runs of the portal farm is each width's own
        ``cases()``: all three scenarios at 2, ``spawns`` alone at 3 and 4,
        ``walks`` and ``spawns`` at 21, and at 2 alone the twin, its sheet
        two lower, to fail ``falls``. So the family is 64 cases in eight
        frames over five layouts, 56 to pass and 8 to fail. None is
        positional, a stage or alone in its batch, and ``spawns`` alone
        stands a player. Each width is a tiling of one unit, its count the
        width less one, and the twin none."""
        probe = _probe()
        asked = {2: ("falls", "walks", "spawns"), 3: ("spawns",),
                 4: ("spawns",), 21: ("walks", "spawns")}
        units = set()
        for sample in samples(self.PORTALS):
            width = sample.width
            with self.subTest(width=width):
                expected = [(f"portal_gold_farm_{width}", "pass",
                             asked[width])]
                if width == 2:
                    expected.append(("portal_gold_farm_2_twin", "fail",
                                     ("falls",)))
                made = sample.cases()
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for case, _, scenarios, expect in made], expected)
                self.assertFalse(hasattr(sample, "stages"))
                _, circuit, scenarios, _ = made[0]
                self.assertEqual(scenarios, sample.scenarios())
                self.assertEqual(circuit.layout_digest(),
                                 sample.circuit().layout_digest())
                self.assertEqual(circuit.tiles.count, width - 1)
                units.add(circuit.tiling_digest())
                for _, twin, scenarios, _ in made[1:]:
                    self.assertEqual(scenarios, sample.twin_scenarios())
                    self.assertEqual(twin.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(twin.tiles)
        self.assertEqual(len(units), 1)
        ours = [case for case in _compiled() if case.family == "portals"]
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect)
                    for case in ours),
            {**{(f"portal_gold_farm_{width}", name, "pass"): 8
                for width, names in asked.items() for name in names},
             ("portal_gold_farm_2_twin", "falls", "fail"): 8})
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertFalse(any(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(case.plan.explosive for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertEqual({case.local.name for case in ours
                          if case.scenario.players}, {"spawns"})

    def test_the_groups_two_families_are_88_cases_over_7_layouts(self):
        """Planned as ``--family ironworks --dry-run`` and ``--family
        portals --dry-run`` plan them, in each of a run's two launches of
        five repeats: 24 cases over 2 layouts and 64 over 5, none of which
        a case of another family pins, with no stage fault, every execution
        one copy. Every case that sets the clock, the eight ``nights``,
        stands alone in its batch, and no batch of either family mixes a
        case that stands a player with one that does not. Nothing is
        launched."""
        probe = _probe()
        compiled = _compiled()
        for family, count, layouts, clocked in (("ironworks", 24, 2, 8),
                                                ("portals", 64, 5, 0)):
            ours = [case for case in compiled if case.family == family]
            pins = {case.pin for case in ours}
            self.assertEqual((len(ours), len(pins)), (count, layouts))
            self.assertEqual(
                pins & {case.pin for case in compiled
                        if case.family != family}, set())
            self.assertEqual(probe.stage_faults(ours), [])
            found = {case.id: case for case in ours}
            clocks = {case.id for case in ours
                      if any(isinstance(step, SetTime)
                             for step in case.scenario.steps)}
            self.assertEqual(len(clocks), clocked)
            for launch in (1, 2):
                with self.subTest(family=family, launch=launch):
                    _, plan = probe.plan_launch(
                        ours, launch, repeats=5, reach=probe.PLAYER_REACH,
                        classes=None, seams=16)
                    self.assertEqual(
                        Counter(len(run) for planned in plan["cases"].values()
                                for run in planned.runs), {1: 5 * count})
                    batches = list(plan["batches"].values())
                    self.assertEqual(sorted(case for batch in batches
                                            for case in batch),
                                     sorted(found))
                    self.assertEqual(
                        {case for batch in batches if clocks & set(batch)
                         for case in batch}, clocks)
                    self.assertTrue(all(len(batch) == 1 for batch in batches
                                        if clocks & set(batch)))
                    for batch in batches:
                        self.assertEqual(
                            len({bool(found[case].scenario.players)
                                 for case in batch}), 1)

    def test_the_catalog_names_neither_farms_capture(self):
        """The iron farm's sluice and the portal farm's races are the
        family ``captures``': no case of the catalog pins one of them,
        though the captured table holds the unit each farm's flows
        name."""
        from heaton_voxel.craft.build.machines import captured
        from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm
        from heaton_voxel.craft.build.machines.ironfarm import IronFarm

        pins = {case.pin for case in _compiled()}
        for rule, count in ((IronFarm, 1), (PortalGoldFarm, 3)):
            with self.subTest(rule=rule.__name__):
                sources = {circuit.layout_digest()
                           for _, circuit, _, _ in rule.captures()}
                self.assertEqual(len(sources), count)
                self.assertEqual(pins & sources, set())
                self.assertIn(rule.unit(), captured.UNITS)

    def test_the_package_exports_the_two_farms(self):
        """The machines package imports the iron farm and the portal gold
        farm and exports each, and its docstring lists each module with its
        rule."""
        doc = " ".join(machines.__doc__.split())
        for module, rule in (("ironfarm", "IronFarm"),
                             ("goldfarm", "PortalGoldFarm")):
            with self.subTest(module=module):
                self.assertIn(rule, machines.__all__)
                self.assertIs(getattr(machines, rule), getattr(
                    importlib.import_module(
                        f"heaton_voxel.craft.build.machines.{module}"), rule))
                self.assertRegex(doc, rf"\* ``{module}`` -- [^*]*``{rule}``")
        self.assertIn("the iron farm and the portal gold farm of its "
                      "seventeenth, :class:`IronFarm` and "
                      ":class:`PortalGoldFarm`", doc)

    def test_the_module_docstring_says_what_the_seventeenth_group_answers(
            self):
        """What the two farms answer, that the iron farm is laid empty and
        the gold farm's nether form stays open, their samples, that their
        cases are the rules' own, what each twin is and where it fails,
        that none is positional or a stage and which stands alone, at what
        proof each is written, and that ANSWERS gains nothing for
        either."""
        doc = " ".join(catalog.__doc__.split())
        start = doc.index("The later track's group 17 adds ``IronFarm``")
        middle = doc.index("The same group adds ``PortalGoldFarm``")
        end = doc.index("The later track's group 18")
        self.assertLess(doc.index("The same group adds ``MobTower``"), start)
        for text, said in (
                (doc[start:middle], (
                    "in the module ``ironfarm`` and the family "
                    '``ironworks``, which answers "iron farm"',
                    "It is laid empty",
                    "its entry's depth is \"Y\"",
                    "Its one sample is the rule with no keyword, cased in "
                    "stone",
                    "its slot shut so that no villager sees the zombie, "
                    "asked ``twin_scenarios()``, which fails at ``made``",
                    "``nights`` sets the clock and awaits it, so it stands "
                    "alone in its batch and its executions take turns",
                    "(``iron_farm_capture``), which is no sample here",
                    "It is written at ``run`` on stone, and in another "
                    "casing at ``proof=\"static\"``")),
                (doc[middle:end], (
                    "in the module ``goldfarm`` and the family ``portals``, "
                    'which answers "gold farm" by the second of the two '
                    "rules its row names",
                    "``NetherGoldFarm``, is not written and stays open",
                    "a tiling of one lane, its count the width less one, so "
                    "its entry's depth is ``\"F (tiled)\"``",
                    "2, 3, 4 and 21 wide, each cased in stone",
                    "and 5 to 20 are ``tiled``",
                    "its sheet two blocks lower so that every piglin lives, "
                    "asked ``twin_scenarios()``, which fails at ``dead``",
                    "none sets the clock",
                    "none a sample here"))):
            for words in said + (
                    "Its cases are the rule's own ``cases()``"
                    if text.startswith("The later") else
                    "Each sample's cases are the rule's own ``cases()``",
                    "no case of it is positional and none is a stage"):
                with self.subTest(words=words):
                    self.assertIn(words, text)
            self.assertEqual(
                text.count(":data:`ANSWERS` gains nothing for it: its row "
                           "names its class"), 1)

    #: The later track's group 18 (its design, section 5.1): the arithmetic
    #: unit in the module ``alu`` and the family ``alus``, at 1, 2, 3 and 8
    #: bits.
    ALUS = RuleEntry(
        "Alu", "alu", "alus",
        tuple((("bits", bits), ("casing", "minecraft:stone"))
              for bits in (1, 2, 3, 8)), "F (tiled)",
        ("ALU, redstone computer",))

    #: The sha256 of ``repr`` of the fifty-four entries that stood before the
    #: eighteenth group, read off 6815b3e's catalog.
    BEFORE_GROUP_18 = ("b566d6e23bd41e2b789e3a0ca021edda"
                       "081a272cd85f241f68f36f292548bdcd")

    def test_the_eighteenth_group_makes_55_entries_and_45_rows(self):
        """The fifty-four entries before the arithmetic unit are as they
        stood at 6815b3e, samples and all; the unit follows them, and with
        it the entries answer forty-five of the plan's fifty rows, where
        they answered forty-four before. The row it answers names a second
        rule, ``Computer``, which no entry is."""
        import hashlib

        self.assertEqual(
            hashlib.sha256(repr(RULES[:54]).encode()).hexdigest(),
            self.BEFORE_GROUP_18)
        self.assertEqual(RULES[54:55], (self.ALUS,))
        for count, answered in ((54, 44), (55, 45)):
            with self.subTest(entries=count):
                self.assertEqual(
                    len({requested for entry in RULES[:count]
                         for requested in entry.requested}), answered)
        self.assertNotIn("Computer", {entry.rule for entry in RULES})

    def test_the_arithmetic_unit_entry(self):
        """In a family no other entry writes to, answering a row that names
        it, so :data:`ANSWERS` gains nothing; the row is as the plan wrote
        it. It is built tiled, at "F (tiled)". Its samples are the rule's
        own :attr:`SAMPLES`, cased in stone, the last the widest it is
        built."""
        from heaton_voxel.craft.build.machines.alu import Alu

        entry, requested = self.ALUS, "ALU, redstone computer"
        self.assertEqual([found for found in RULES
                          if found.rule == "Alu" or found.family == "alus"
                          or requested in found.requested], [entry])
        self.assertNotIn("Alu", ANSWERS)
        self.assertIs(rule_class(entry), Alu)
        self.assertEqual(row("Alu"), CatalogRow(
            CATEGORIES[4], requested, ("Alu", "Computer"), ("M8",), "F",
            "megaproject"))
        self.assertEqual(row("Computer"), row("Alu"))
        self.assertEqual(Alu.SAMPLES, (1, 2, 3, 8))
        self.assertEqual(Alu.MOST, 8)
        self.assertEqual(samples(entry),
                         tuple(Alu(bits, casing="minecraft:stone")
                               for bits in Alu.SAMPLES))

    def test_the_arithmetic_unit_cases_take_the_rules_own(self):
        """What the probe runs of the unit is each width's own ``cases()``:
        ``table`` at 1, 2 and 3 bits and ``vectors`` at 8 to pass, and at 1
        alone the twin, its result block glass, to fail the same ``table``.
        Each width is a tiling of one unit, its count the bits, and the twin
        none."""
        asked = {1: "table", 2: "table", 3: "table", 8: "vectors"}
        units = set()
        entry, = [found for found in RULES if found.rule == "Alu"]
        for sample in samples(entry):
            bits = sample.bits
            with self.subTest(bits=bits):
                expected = [(f"alu_{bits}", "pass", (asked[bits],))]
                if bits == 1:
                    expected.append(("alu_1_twin", "fail", ("table",)))
                made = sample.cases()
                self.assertEqual(
                    [(case, expect, tuple(found.name for found in scenarios))
                     for case, _, scenarios, expect in made], expected)
                self.assertFalse(hasattr(sample, "stages"))
                for _, _, scenarios, _ in made:
                    self.assertEqual(scenarios, sample.scenarios())
                _, circuit, _, _ = made[0]
                self.assertEqual(circuit.layout_digest(),
                                 sample.circuit().layout_digest())
                self.assertEqual(circuit.tiles.count, bits)
                units.add(circuit.tiling_digest())
                for _, twin, _, _ in made[1:]:
                    self.assertEqual(twin.layout_digest(),
                                     sample.twin().layout_digest())
                    self.assertIsNone(twin.tiles)
        self.assertEqual(len(units), 1)

    def test_the_arithmetic_unit_is_40_cases_over_5_layouts(self):
        """Planned as ``--family alus --dry-run`` plans it, in each of a
        run's two launches of five repeats: 40 cases in eight frames, 32 to
        pass and 8 to fail, over five layouts that no case of another family
        pins. None is positional, so every execution is one copy; none is a
        stage, stands a player, sets the clock or plans an entity, and none
        is alone in its batch for what it asks. Nothing is launched."""
        probe = _probe()
        compiled = _compiled()
        ours = [case for case in compiled if case.family == "alus"]
        self.assertEqual(
            Counter((case.rule, case.local.name, case.expect)
                    for case in ours),
            {("alu_1", "table", "pass"): 8,
             ("alu_1_twin", "table", "fail"): 8,
             ("alu_2", "table", "pass"): 8,
             ("alu_3", "table", "pass"): 8,
             ("alu_8", "vectors", "pass"): 8})
        pins = {case.pin for case in ours}
        self.assertEqual((len(ours), len(pins)), (40, 5))
        self.assertEqual(pins & {case.pin for case in compiled
                                 if case.family != "alus"}, set())
        self.assertEqual(len({(case.facing, case.mirrored)
                              for case in ours}), 8)
        self.assertFalse(any(case.positional for case in ours))
        self.assertFalse(any(probe.is_stage(case) for case in ours))
        self.assertFalse(any(probe._alone(case) for case in ours))
        self.assertFalse(any(case.scenario.players for case in ours))
        self.assertEqual({case.plan for case in ours}, {Plan()})
        self.assertEqual(probe.stage_faults(ours), [])
        for launch in (1, 2):
            with self.subTest(launch=launch):
                _, plan = probe.plan_launch(
                    ours, launch, repeats=5, reach=probe.PLAYER_REACH,
                    classes=None, seams=16)
                self.assertEqual(len(plan["cases"]), 40)
                self.assertEqual(
                    Counter(len(run) for planned in plan["cases"].values()
                            for run in planned.runs), {1: 200})

    def test_the_package_exports_the_arithmetic_unit_and_logic(self):
        """The machines package imports the arithmetic unit and exports it,
        and with it the module ``logic`` it is drawn with, which holds no
        rule, so no entry reaches it; the package's docstring lists both."""
        from heaton_voxel.craft.build.machines import alu, logic

        doc = " ".join(machines.__doc__.split())
        self.assertIn("Alu", machines.__all__)
        self.assertIs(machines.Alu, alu.Alu)
        self.assertRegex(doc, r"\* ``alu`` -- [^*]*``Alu``")
        self.assertIn("the arithmetic unit of its eighteenth, :class:`Alu`",
                      doc)
        self.assertIn("logic", machines.__all__)
        self.assertIs(machines.logic, logic)
        self.assertNotIn("logic", {entry.module for entry in RULES})
        listed = re.search(r"\* ``logic`` -- [^*]*", doc).group(0)
        for name in ("deck", "faults", "longest", "sight", "turnoffs"):
            with self.subTest(name=name):
                self.assertTrue(callable(getattr(logic, name)))
                self.assertIn(f"``{name}``", listed)

    def test_the_module_docstring_says_what_the_eighteenth_group_answers(
            self):
        """What the arithmetic unit answers and that the row's computer
        stays open, its samples, that its cases are the rule's own, what its
        twin is and where it fails, that none is positional, at what proof
        it is written, and that ANSWERS gains nothing for it."""
        doc = " ".join(catalog.__doc__.split())
        start = doc.index("The later track's group 18 adds ``Alu``")
        end = doc.index(":data:`ANSWERS` is where a written rule")
        self.assertLess(doc.index("The same group adds ``PortalGoldFarm``"),
                        start)
        text = doc[start:end]
        for words in (
                "in the module ``alu`` and the family ``alus``, which "
                'answers "ALU, redstone computer" by the first of the two '
                "rules its row names",
                "``Computer``, is not written and stays open, so the row is "
                "half answered",
                "a tiling of one slice a bit, so its entry's depth is "
                "``\"F (tiled)\"``",
                "1, 2, 3 and 8 bits, each cased in stone",
                "and 4 to 7 are ``tiled``",
                "Each sample's cases are the rule's own ``cases()``",
                "bit 0's result block of glass, asked the same ``table``, "
                "which fails at the first read that asks ``r0`` lit",
                "no case of it is positional: one copy an execution, and a "
                "verdict covers every site",
                "in another casing at ``proof=\"static\"``"):
            with self.subTest(words=words):
                self.assertIn(words, text)
        self.assertEqual(
            text.count(":data:`ANSWERS` gains nothing for it: its row "
                       "names its class"), 1)

    def test_a_request_an_entry_answers_names_its_rule(self):
        """Each request an entry says it answers is a row of the catalog
        naming that rule, by an expression or the name one starts with, or
        holding one of the expressions :data:`ANSWERS` gives the rule. Not
        held of nothing: the bridge answers one."""
        for entry in RULES:
            for requested in entry.requested:
                with self.subTest(rule=entry.rule, requested=requested):
                    found, = [found for found in CATALOG
                              if found.requested == requested]
                    self.assertTrue(_answered(entry.rule, found, ANSWERS),
                                    f"the row {requested!r} names "
                                    f"{found.rules}, not {entry.rule}, and "
                                    f"catalog.ANSWERS gives it none of them")
        self.assertTrue(any(entry.requested for entry in RULES))

    def test_answers_are_rules_of_rows_and_each_is_needed(self):
        """:data:`ANSWERS` is a read-only mapping of an entry's class to
        rule expressions a row holds, and every pair is needed: some request
        the entry answers is a row that holds the expression and would not
        be answered without it. A pair nothing needs fails as stale. Not
        held of nothing: the lock answers "item-frame keys" by
        ``FrameLock``."""
        self.assertIsInstance(ANSWERS, types.MappingProxyType)
        self.assertTrue(ANSWERS)
        entries = {entry.rule: entry for entry in RULES}
        held = {expression for found in CATALOG for expression in found.rules}
        for rule, expressions in ANSWERS.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, entries, "an answer names no entry")
                self.assertIsInstance(expressions, tuple)
                self.assertTrue(expressions)
                self.assertEqual(len(expressions), len(set(expressions)))
                for expression in expressions:
                    self.assertIn(expression, held,
                                  "no row holds the expression")
                    without = dict(ANSWERS)
                    without[rule] = tuple(other for other in expressions
                                          if other != expression)
                    needed = [requested
                              for requested in entries[rule].requested
                              for found in CATALOG
                              if found.requested == requested
                              and expression in found.rules
                              and not _answered(rule, found, without)]
                    self.assertTrue(needed, f"stale: {rule} as {expression} "
                                            f"answers no request of its "
                                            f"entry the row does not already")

    def test_a_class_no_row_names_is_found_by_its_answer(self):
        """:func:`row` looks a class name no row names up by its first
        :data:`ANSWERS` expression; a name a row does name is found as it
        always was, whatever the answers say, and a name neither has is
        refused as before."""
        answers = types.MappingProxyType({
            "SampleDoor": ("PistonDoor(3,3)", "PistonDoor(4,4)"),
            "ItemSorter": ("FrameLock",),
        })
        with mock.patch.object(catalog, "ANSWERS", answers):
            self.assertEqual(row("SampleDoor").requested, "piston door 3×3")
            self.assertEqual(row("ItemSorter").requested,
                             "item sorter, overflow, chained")
            with self.assertRaises(NBTError):
                row("Nope")
        with self.assertRaises(NBTError):
            row("SampleDoor")

    def test_every_entry_has_its_form(self):
        requested = {found.requested for found in CATALOG}
        for entry in RULES:
            with self.subTest(rule=entry.rule):
                self.assertIsInstance(entry, RuleEntry)
                self.assertRegex(entry.rule, r"\A[A-Z][A-Za-z0-9_]*\Z")
                self.assertRegex(entry.module, r"\A[a-z][a-z0-9_]*\Z")
                self.assertRegex(entry.family, r"\A[a-z][a-z0-9_]*\Z")
                self.assertIsInstance(entry.samples, tuple)
                self.assertTrue(entry.samples, "a rule runs one sample at "
                                               "least")
                for sample in entry.samples:
                    self.assertIsInstance(sample, tuple)
                    hash(sample)
                    keywords = [keyword for keyword, _ in sample]
                    for keyword in keywords:
                        self.assertTrue(keyword.isidentifier(), keyword)
                    self.assertEqual(len(keywords), len(set(keywords)))
                self.assertTrue(_depth_said(entry.depth), entry.depth)
                self.assertIsInstance(entry.requested, tuple)
                self.assertLessEqual(set(entry.requested), requested)
        names = [entry.rule for entry in RULES]
        self.assertEqual(len(names), len(set(names)))

    def test_importing_the_catalog_imports_no_rule(self):
        """The catalog imports the standard library, the lower tier's error
        and :mod:`.stock`'s item names, and nothing else: ``stock`` is
        data -- item-id strings, one name each -- names no rule and imports
        nothing, so importing it imports no rule either, which is held here
        of its own source too."""
        path = catalog.__file__
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        imported = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add("." * node.level + (node.module or ""))
        self.assertLessEqual(imported, {"__future__", "importlib", "re",
                                        "types", "typing", "....nbt",
                                        ".stock"})
        with open(stock.__file__, encoding="utf-8") as handle:
            stocked = ast.parse(handle.read(), filename=stock.__file__)
        self.assertEqual([node for node in ast.walk(stocked)
                          if isinstance(node, (ast.Import, ast.ImportFrom))],
                         [])

    def test_every_rule_is_exported_and_says_where_it_came_from(self):
        """Each entry's rule is a name the machines package exports, the
        class its entry reaches, and has a row of its own in the package's
        table "Where each design came from", which names its family's
        fixture. Not held of nothing: twenty rules."""
        doc = machines.__doc__
        table = doc[doc.index("Where each design came from"):]
        named = re.findall(r"^\| ``([A-Za-z0-9]+)``", table, re.MULTILINE)
        self.assertEqual(len(named), len(set(named)))
        self.assertEqual(set(named), {entry.rule for entry in RULES})
        self.assertGreaterEqual(len(RULES), 20)
        rows_of = re.split(r"^\+[-=+]+\+$", table, flags=re.MULTILINE)
        for entry in RULES:
            with self.subTest(rule=entry.rule):
                self.assertIn(entry.rule, machines.__all__)
                self.assertIs(getattr(machines, entry.rule),
                              rule_class(entry))
                cell, = [text for text in rows_of
                         if f"| ``{entry.rule}``" in text]
                words = " ".join(line[27:].strip(" |")
                                 for line in cell.strip().splitlines())
                self.assertIn(f"``fixtures/machines/{entry.family}.json``",
                              words)

    def test_a_rule_is_reached_when_asked(self):
        name = f"{catalog.__package__}._catalog_test_rules"
        module = types.ModuleType(name)

        class Sample:
            def __init__(self, *, casing="minecraft:smooth_stone", size=1):
                self.made = (casing, size)

        module.Sample = Sample
        module.NOT_A_RULE = "text"
        entry = RuleEntry("Sample", "_catalog_test_rules", "samples",
                          ((("casing", "minecraft:stone"),), (("size", 2),)),
                          "F", ())
        with mock.patch.dict(sys.modules, {name: module}):
            self.assertIs(rule_class(entry), Sample)
            self.assertEqual([made.made for made in samples(entry)],
                             [("minecraft:stone", 1),
                              ("minecraft:smooth_stone", 2)])
            with self.assertRaises(NBTError) as caught:
                rule_class(entry._replace(rule="NOT_A_RULE"))
            self.assertIn("is no class of", str(caught.exception))

    def test_a_module_or_class_that_is_not_there(self):
        with self.assertRaises(NBTError) as caught:
            rule_class(RuleEntry("Nope", "no_such_rules", "nope", ((),), "F",
                                 ()))
        self.assertIn("which is not there", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            rule_class(RuleEntry("Nope", "layout", "nope", ((),), "F", ()))
        self.assertIn("is no class of", str(caught.exception))
        for module in ("..builder", "machines.layout", "", None):
            with self.assertRaises(NBTError):
                rule_class(RuleEntry("Builder", module, "nope", ((),), "F",
                                     ()))
        with self.assertRaises(NBTError):
            rule_class("LampSwitch")
        with self.assertRaises(NBTError):
            samples(RuleEntry("Nope", "no_such_rules", "nope", ((),), "F",
                              ()))

    def test_a_module_that_fails_to_import_says_why(self):
        """Only the rule's own module missing is "not there": a module that
        is there and imports something missing fails as it fails."""
        broken = ModuleNotFoundError("No module named 'elsewhere'",
                                     name="elsewhere")
        with mock.patch.object(catalog.importlib, "import_module",
                               side_effect=broken):
            with self.assertRaises(ModuleNotFoundError):
                rule_class(RuleEntry("Nope", "no_such_rules", "nope", ((),),
                                     "F", ()))


def _has_case(kind: str, *, entity: bool) -> bool:
    """Whether ``kind`` has a contents case: a block-entity type in
    ``contents_facts.KINDS`` whose empty template the game saved at the
    newest game read (``contents_facts.empty``), or, for an entity, an id
    in ``ENTITY_KINDS`` whose empty template was saved there
    (``entity_empty``)."""
    newest = contents_facts.NEWEST
    if entity:
        return (kind in contents_facts.ENTITY_KINDS
                and contents_facts.entity_empty(kind, newest) is not None)
    return (kind in contents_facts.KINDS
            and contents_facts.empty(kind, newest) is not None)


def _laid() -> list:
    """``(who, circuit)`` for every circuit a rule or a rig lays, ``who``
    naming it: each ``RULES`` sample's circuit, its twin and every circuit
    its cases put to the game, then each rig's, in that order."""
    found = []
    for entry in RULES:
        who = f"rule {entry.rule}"
        for sample in samples(entry):
            found += [(who, sample.circuit()), (who, sample.twin())]
            found += [(who, case[1]) for case in sample.cases()]
    found += [(f"rig {case.id}", case.circuit) for case in rigs.cases()]
    return found


def _without_a_case(laid) -> list:
    """Each block-entity type and each entity id a circuit of ``laid``
    writes that has no contents case, said naming the kind and who lays it,
    once each, in the order laid."""
    faults = []
    for who, made in laid:
        written = sorted(
            {(contents.kind, False)
             for contents in made.block_entities.values()}
            | {(occupant.kind, True) for occupant in made.occupants.values()})
        for kind, entity in written:
            if not _has_case(kind, entity=entity):
                faults.append(f"{who} writes {kind}, which has no contents "
                              f"case")
    return list(dict.fromkeys(faults))


def _frame_and_cart() -> Circuit:
    """An item frame lying on a stone block and a hopper minecart standing
    on another, built here, so the entity half of the check is held
    whatever the rules and rigs lay."""
    return Circuit([Part.block((0, -1, 0), "minecraft:stone", casing=True),
                    Part.block((1, -1, 0), "minecraft:stone", casing=True),
                    Part.frame((0, 0, 0), on="down"),
                    Part.cart((1, 0, 0), kind="hopper")],
                   name="frame and cart")


class ContentsCaseTests(unittest.TestCase):
    """A rule naming a block entity or an entity with no contents case
    fails by name. Every kind a rule or a rig writes must be one the game
    was asked about: a case of the contents corpus, whose empty template
    the game itself saved at the newest game read (``craft.contents_facts``,
    generated by ``tools/probe_contents.py``). A case taken out of the
    corpus fails the check, naming the kind and each rule or rig that
    writes it."""

    @staticmethod
    def said(who: str, kind: str) -> str:
        """The fault naming ``kind`` and ``who`` writes it, as the check
        says it."""
        return f"{who} writes {kind}, which has no contents case"

    def test_every_block_entity_a_rule_or_rig_writes_has_a_contents_case(self):
        self.assertEqual(_without_a_case(_laid()), [])

    def test_the_check_reaches_every_rule_and_rig_and_what_they_write(self):
        """Not held of nothing: every rule's circuits and every rig are
        walked, HopperRun's five hoppers and chest among what they write."""
        laid = _laid()
        who = {name for name, _ in laid}
        self.assertLessEqual({f"rule {entry.rule}" for entry in RULES}, who)
        self.assertLessEqual({f"rig {case.id}" for case in rigs.cases()},
                             who)
        written = {contents.kind for _, made in laid
                   for contents in made.block_entities.values()}
        self.assertLessEqual({"minecraft:hopper", "minecraft:chest"},
                             written)

    def test_a_block_entity_taken_out_of_the_corpus_fails_by_name(self):
        """The hopper's case taken out of the corpus's kinds, and apart from
        it the chest's empty template taken away: each fails the check,
        naming the kind and HopperRun, and every fault names that kind
        alone. LampSwitch writes no block entity, so is never named."""
        kinds = tuple(kind for kind in contents_facts.KINDS
                      if kind != "minecraft:hopper")
        self.assertEqual(len(kinds), len(contents_facts.KINDS) - 1)
        with mock.patch.object(contents_facts, "KINDS", kinds):
            faults = _without_a_case(_laid())
        self.assertIn(self.said("rule HopperRun", "minecraft:hopper"), faults)
        self.assertEqual([fault for fault in faults if not fault.endswith(
            " writes minecraft:hopper, which has no contents case")], [])
        self.assertEqual([fault for fault in faults
                          if fault.startswith("rule LampSwitch ")], [])

        real = contents_facts.empty

        def no_chest(kind, data_version):
            return None if kind == "minecraft:chest" else real(kind,
                                                               data_version)

        with mock.patch.object(contents_facts, "empty", no_chest):
            faults = _without_a_case(_laid())
        self.assertIn(self.said("rule HopperRun", "minecraft:chest"), faults)
        self.assertEqual([fault for fault in faults if not fault.endswith(
            " writes minecraft:chest, which has no contents case")], [])

    def test_an_entity_taken_out_of_the_corpus_fails_by_name(self):
        """The entity half, over a frame and a hopper cart laid in a circuit
        built here: each kind has a case, and with the frame's kind taken
        out of the corpus, and apart from it the cart's empty template
        taken away, the check names that kind and who lays it, and nothing
        else."""
        laid = [("rule FrameAndCart", _frame_and_cart())]
        self.assertEqual(_without_a_case(laid), [])
        kinds = tuple(kind for kind in contents_facts.ENTITY_KINDS
                      if kind != "minecraft:item_frame")
        with mock.patch.object(contents_facts, "ENTITY_KINDS", kinds):
            self.assertEqual(_without_a_case(laid), [self.said(
                "rule FrameAndCart", "minecraft:item_frame")])
        real = contents_facts.entity_empty

        def no_cart(kind, data_version):
            return (None if kind == "minecraft:hopper_minecart"
                    else real(kind, data_version))

        with mock.patch.object(contents_facts, "entity_empty", no_cart):
            self.assertEqual(_without_a_case(laid), [self.said(
                "rule FrameAndCart", "minecraft:hopper_minecart")])

    def test_a_block_entity_type_is_no_entity_and_no_entity_a_block_entity(
            self):
        """Each kind is held to its own table: a block-entity type found
        only among the entity kinds, or an entity among the block-entity
        kinds, has no case."""
        self.assertTrue(_has_case("minecraft:hopper", entity=False))
        self.assertFalse(_has_case("minecraft:hopper", entity=True))
        self.assertTrue(_has_case("minecraft:hopper_minecart", entity=True))
        self.assertFalse(_has_case("minecraft:hopper_minecart",
                                   entity=False))
        with mock.patch.object(contents_facts, "NEWEST", None):
            self.assertFalse(_has_case("minecraft:hopper", entity=False))
            self.assertFalse(_has_case("minecraft:item_frame", entity=True))


# -- the catalog's scenarios, and its cases as the probe compiles them -------

_TOOLS = os.path.join(_ROOT, "tools")


@functools.lru_cache(maxsize=None)
def _probe():
    """``tools/probe_machines.py``, imported once a process. The tools
    import their siblings by bare name, as they do when run as scripts, so
    ``tools/`` is on the path only while it is imported."""
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_machines")
    finally:
        sys.path.remove(_TOOLS)


@functools.lru_cache(maxsize=None)
def _compiled() -> tuple:
    """Every catalog case as the probe compiles it -- each entry's samples'
    ``cases()`` in all eight frames, in the entry's own family -- once a
    process for every module that reads them
    (``machine_records.catalog_cases``)."""
    return machine_records.catalog_cases()


def _case_key(case) -> tuple:
    """What the probe and the pins key a compiled case by:
    ``(id, facing, mirrored, scenario name)``."""
    return (case.rule, case.facing, case.mirrored, case.local.name)


def _shared(cases) -> list:
    """Every key two or more of ``cases`` share, in order of first sight."""
    counted = Counter(_case_key(case) for case in cases)
    return [key for key, count in counted.items() if count > 1]


def _starts_at_rest(scenario) -> bool:
    """Whether ``scenario`` begins as a catalog scenario must: with a
    ``Wake(changes=0)`` -- the machine judged at rest before anything works
    it -- or with a ``SetTime``, which sets the stage at the placement tick
    and is no working of the machine. A ``Snapshot`` may stand before the
    wake, for a scenario that holds the box to it later, and need not: the
    wake is what judges, and the iron farm's ``golems`` and the portal
    farm's ``falls`` and ``spawns`` compare no box. A format-5
    ``Stand`` or ``Biome`` before them sets the stage too, as
    ``scenario._at_rest_rule`` lets it, and works nothing: the cart
    station's ``ridden`` stands its rider so before its wake, and the mob
    tower's yields fill the ground round it with a biome that spawns
    nothing."""
    steps = scenario.steps
    if isinstance(steps[0], SetTime):
        return True
    while steps and isinstance(steps[0], (Biome, Stand)):
        steps = steps[1:]
    if steps and isinstance(steps[0], Snapshot):
        steps = steps[1:]
    return (bool(steps) and isinstance(steps[0], Wake)
            and steps[0].changes == 0)


def _catalog_scenarios() -> list:
    """``(case id, scenario)`` for every scenario of every catalog entry's
    samples' cases, in the catalog's order."""
    return [(rule, scenario) for entry in RULES
            for instance in samples(entry)
            for rule, _, scenarios, _ in instance.cases()
            for scenario in scenarios]


class CatalogScenarioTests(unittest.TestCase):
    """Every catalog scenario starts from rest (D6): it begins with a
    ``Wake(changes=0)``, a ``Snapshot`` before it or none, or with a
    ``SetTime`` that sets the stage, but for two cases held by name.
    ``DaylightClock``'s ``dawn`` runs the clock as it stands at night under
    the bench's noon, so it changes with no stimulus and no wake before it
    (the core set's group 1 design, section 3 G5, and its owner question
    11). ``PaintingDoor``'s twin is built to fail at rest: its upper fan is
    a repeater standing on nothing, which its wake, ``Wake(changes=1)``,
    expects the game to take away, and nothing works it after; no machine
    the writer writes starts so, since the writer refuses that repeater by
    its footing audit (the later track's group 5, segment S7). And no two
    cases the probe compiles share the key the probe and the pins file a
    case under, ``(id, facing, mirrored, scenario name)``: a case keyed
    twice would have one record judged for both."""

    #: The ``(case id, scenario name)`` allowed to start away from rest,
    #: by name.
    AWAY_FROM_REST = {("daylight_clock_night", "dawn"),
                      ("painting_door_tube_kebab_aztec_twin", "hung")}

    def test_every_catalog_scenario_starts_at_rest_but_two(self):
        found = _catalog_scenarios()
        away = {(rule, scenario.name) for rule, scenario in found
                if not _starts_at_rest(scenario)}
        self.assertEqual(away, self.AWAY_FROM_REST)
        names = {(rule, scenario.name) for rule, scenario in found}
        # Not held of nothing: the scenarios that set the clock first and
        # those that begin at rest are both there, every rule's among them.
        self.assertTrue(any(isinstance(scenario.steps[0], SetTime)
                            for _, scenario in found))
        self.assertLessEqual({("lamp_switch", "on_off"),
                              ("night_lights_5", "midnight"),
                              ("daylight_clock", "dusk"),
                              ("daylight_clock_night", "midnight"),
                              ("daylight_clock_night", "dawn")}, names)

    def test_dawn_is_held_by_name_and_starts_with_its_delay(self):
        """The exception is that scenario, as the design gives it -- its
        first step the ``Delay`` from the detector's own change -- on the
        night stand's case and on no other; the same steps on any other
        case or scenario name would be refused here."""
        dawn, = [scenario for rule, scenario in _catalog_scenarios()
                 if (rule, scenario.name) == ("daylight_clock_night", "dawn")]
        self.assertIsInstance(dawn.steps[0], Delay)
        self.assertFalse(_starts_at_rest(dawn))

    def test_the_rule_tells_a_start_away_from_rest(self):
        """What the rule passes and what it refuses, so a catalog scenario
        that began otherwise would fail the test above."""
        rest = Snapshot("rest")
        passing = (Scenario("a", [rest, Wake()]),
                   Scenario("b", [SetTime(18000), Wait(21)]),
                   Scenario("c", [SetTime(18000), rest, Wake()]))
        fill = Biome("minecraft:mushroom_fields", (0, 0, 0), (1, 0, 1))
        passing += (Scenario("i", [Stand((1, 0, -1)), rest, Wake()]),
                    Scenario("l", [fill, Stand((1, 0, -1)), rest, Wake()]),
                    Scenario("e", [Wake(), rest]),
                    Scenario("o", [Wake(settle=40), Wait(5)]),
                    Scenario("p", [Stand((1, 0, -1)), Wake()]))
        refused = (Scenario("d", [Wait(5), rest, Wake()]),
                   Scenario("q", [Wake(changes=1), rest]),
                   Scenario("r", [rest, Snapshot("again"), Wake()]),
                   Scenario("s", [Wait(5), Wake()]),
                   Scenario("f", [rest, Wake(changes=1)]),
                   Scenario("g", [rest, Wait(1), Wake()]),
                   Scenario("h", [rest]),
                   Scenario("j", [Stand((1, 0, -1)), Wait(1), rest,
                                  Wake()]),
                   Scenario("k", [rest, Stand((1, 0, -1)), Wake()]),
                   Scenario("m", [fill, Wait(1), rest, Wake()]),
                   Scenario("n", [rest, fill, Wake()]))
        for scenario in passing:
            with self.subTest(scenario=scenario.name):
                self.assertTrue(_starts_at_rest(scenario))
        for scenario in refused:
            with self.subTest(scenario=scenario.name):
                self.assertFalse(_starts_at_rest(scenario))

    def test_no_two_compiled_catalog_cases_share_a_key(self):
        cases = _compiled()
        self.assertEqual(_shared(cases), [])
        families = Counter(case.family for case in cases)
        # The group's three families as its design counts them: 48, 96 and
        # 104 cases, of which 0, 48 and 24 set the clock and so stand alone
        # in a batch.
        clocked = Counter(case.family for case in cases
                          if any(isinstance(step, SetTime)
                                 for step in case.scenario.steps))
        for family, count, alone in (("sensors", 48, 0), ("lights", 96, 48),
                                     ("clocks", 104, 24)):
            with self.subTest(family=family):
                self.assertEqual(families[family], count)
                self.assertEqual(clocked[family], alone)

    def test_the_fourth_group_compiles_to_its_dry_run_counts(self):
        """The probe compiles the fourth group's two families to what
        their dry runs count (its design, section 5): ``flyers`` 152 cases,
        eighteen layouts and the twin in eight frames, and ``displays``
        16, every case of each family its own entry's."""
        cases = _compiled()
        families = Counter(case.family for case in cases)
        for family, count in (("flyers", 152), ("displays", 16)):
            with self.subTest(family=family):
                self.assertEqual(families[family], count)
        self.assertEqual(
            {(case.family, case.rule.rsplit("_twin", 1)[0].startswith(
                {"flyers": "flying_machine_",
                 "displays": "seven_segment"}[case.family]))
             for case in cases if case.family in ("flyers", "displays")},
            {("flyers", True), ("displays", True)})

    def test_the_jeb_door_is_registered_in_a_family_of_its_own(self):
        """``JebDoor``, the later track's group 5 (its design, section 5):
        module ``flush``, family ``jebs``, which no other entry writes to,
        answering the row "vault and Jeb doors, repeater cascade", which
        names it, so :data:`ANSWERS` gains nothing; its one sample on stone
        with leaves of smooth stone. The probe compiles the family to the
        door to pass and its twin to fail, each asked ``toggle``, 16 cases
        in eight frames, every case of the family the door's."""
        from heaton_voxel.craft.build.machines.flush import JebDoor

        entry, = [found for found in RULES if found.rule == "JebDoor"]
        self.assertEqual(entry, RuleEntry(
            "JebDoor", "flush", "jebs",
            ((("casing", "minecraft:stone"),
              ("leaf", "minecraft:smooth_stone")),), "F",
            ("vault and Jeb doors, repeater cascade",)))
        self.assertEqual([found.rule for found in RULES
                          if found.family == "jebs"], ["JebDoor"])
        self.assertEqual(entry.requested, (row("JebDoor").requested,))
        self.assertIn("JebDoor", row("JebDoor").rules)
        self.assertNotIn("JebDoor", ANSWERS)
        self.assertIs(rule_class(entry), JebDoor)
        sample, = samples(entry)
        self.assertEqual(
            [(case, expect, tuple(found.name for found in scenarios))
             for case, _, scenarios, expect in sample.cases()],
            [("jeb_door", "pass", ("toggle",)),
             ("jeb_door_twin", "fail", ("toggle",))])
        compiled = [case for case in _compiled() if case.family == "jebs"]
        self.assertEqual(len(compiled), 16)
        self.assertEqual({case.rule for case in compiled},
                         {"jeb_door", "jeb_door_twin"})

    def test_the_book_key_is_registered_in_a_family_of_its_own(self):
        """``BookKey``, the later track's group 5 (its design, section 5):
        module ``bookkey``, family ``bookkeys``, which no other entry
        writes to, answering "bookshelf door" and "combination locks", both
        rows naming it, so :data:`ANSWERS` gains nothing; its one sample
        the door at its defaults, bookshelf face and leaves on stone. The
        probe compiles the lamp's seventeen pairs to pass, the lamp's twin
        to fail and the door at rest to pass, 152 cases in eight
        frames."""
        from heaton_voxel.craft.build.machines.bookkey import BookKey

        entry, = [found for found in RULES if found.rule == "BookKey"]
        self.assertEqual(entry, RuleEntry(
            "BookKey", "bookkey", "bookkeys",
            ((("casing", "minecraft:stone"), ("face", "minecraft:bookshelf"),
              ("leaf", "minecraft:bookshelf")),), "F",
            ("bookshelf door", "combination locks")))
        self.assertEqual([found.rule for found in RULES
                          if found.family == "bookkeys"], ["BookKey"])
        self.assertEqual(row("BookKey").requested, "bookshelf door")
        for requested in entry.requested:
            found, = [catalog_row for catalog_row in CATALOG
                      if catalog_row.requested == requested]
            self.assertIn("BookKey", found.rules)
        self.assertNotIn("BookKey", ANSWERS)
        self.assertIs(rule_class(entry), BookKey)
        sample, = samples(entry)
        found = [(case, expect, tuple(each.name for each in scenarios))
                 for case, _, scenarios, expect in sample.cases()]
        self.assertEqual(len(found), 19)
        self.assertEqual(found[-2:], [("book_key_twin", "fail", ("opens",)),
                                      ("book_key_door", "pass", ("rests",))])
        self.assertEqual({expect for _, expect, _ in found[:-2]}, {"pass"})
        compiled = [case for case in _compiled()
                    if case.family == "bookkeys"]
        self.assertEqual(len(compiled), 152)
        self.assertEqual(len({case.rule for case in compiled}), 19)

    def test_no_layout_is_pinned_at_one_frame_by_two_cases(self):
        """A layout is one rule's: no two compiled catalog cases pin one
        layout at one frame unless they are one case id of one family, as
        the probe refuses one pinned by two families (``verdict_table``)
        or by two ids of one fixture. So a toggle row of one, which is the
        flip-flop's layout, is run by the family ``flipflops`` alone. Not
        held of nothing: the flip-flop's own layout is among them, at
        every frame."""
        owners = {}
        for case in _compiled():
            owners.setdefault((case.pin, case.facing, case.mirrored),
                              set()).add((case.family, case.rule))
        self.assertEqual({key: found for key, found in owners.items()
                          if len(found) > 1}, {})
        from heaton_voxel.craft.build.machines.flipflops import TFlipFlop
        pin = TFlipFlop("minecraft:stone").circuit().layout_digest()
        held = [key for key in owners if key[0] == pin]
        self.assertEqual(len(held), 8)
        for key in held:
            self.assertEqual(owners[key], {("flipflops", "t_flip_flop")})

    def test_a_key_compiled_twice_is_found(self):
        """Not held of nothing: an entry compiled twice shares every key it
        has, and a sample whose cases name another sample's id shares that
        sample's keys."""
        probe = _probe()
        entry = RULES[[found.rule for found in RULES].index("DaylightClock")]
        twice = probe.catalog_cases((entry, entry))
        self.assertEqual(len(_shared(twice)), len(twice) // 2)
        tap = RULES[[found.rule for found in RULES].index("ObserverTap")]
        north = tap._replace(samples=(tap.samples[0], tap.samples[0]))
        self.assertEqual(len(_shared(probe.catalog_cases((north,)))), 16)


if __name__ == "__main__":
    unittest.main()
