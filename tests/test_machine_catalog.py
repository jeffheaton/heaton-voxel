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
``ItemSorter`` and ``tests/test_piston_door.py`` for ``PistonDoor``). That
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
"""

from __future__ import annotations

import ast
import os
import re
import sys
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft.build import machines  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    catalog, rigs, stock)
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.catalog import (  # noqa: E402
    CATALOG,
    CatalogRow,
    CATEGORIES,
    DEPTHS,
    OPTIONAL_BLOCKS,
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

    def test_a_request_an_entry_answers_names_its_rule(self):
        """Each request an entry says it answers is a row of the catalog
        naming that rule, by an expression or the name one starts with. Not
        held of nothing: the bridge answers one."""
        for entry in RULES:
            for requested in entry.requested:
                with self.subTest(rule=entry.rule, requested=requested):
                    found, = [found for found in CATALOG
                              if found.requested == requested]
                    self.assertIn(entry.rule,
                                  {expression.partition("(")[0]
                                   for expression in found.rules})
        self.assertTrue(any(entry.requested for entry in RULES))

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
        fixture. Not held of nothing: five rules."""
        doc = machines.__doc__
        table = doc[doc.index("Where each design came from"):]
        named = re.findall(r"^\| ``([A-Za-z]+)``", table, re.MULTILINE)
        self.assertEqual(len(named), len(set(named)))
        self.assertEqual(set(named), {entry.rule for entry in RULES})
        self.assertGreaterEqual(len(RULES), 5)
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


if __name__ == "__main__":
    unittest.main()
