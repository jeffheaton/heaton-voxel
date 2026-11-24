"""Tests for craft.build.machines.catalog: every machine asked for.

The catalog is the plan's table of requested machines, transcribed row for
row. The plan lives outside the repository, so this test holds its tables
verbatim, as the plan writes them in markdown, and parses them here -- the
rule column split on commas outside parentheses, the phase column on
commas -- to hold the module's rows to them field for field.

The registry of rules is held to its form: each entry names a class, a
module, a family and its samples well. Whether an entry's module imports,
its samples build and its family's fixture is vendored is the rule's own
test (``tests/test_lamp_switch.py`` for ``LampSwitch``), since an entry
lands before its rule does.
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

from heaton_voxel.craft.build.machines import catalog  # noqa: E402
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

#: The plan's catalog, as ``PLAN.md`` writes it ("Catalog: every requested
#: machine"), 2026-11-22.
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

    def test_the_lamp_switch_entry(self):
        self.assertIn(self.LAMP_SWITCH, RULES)
        self.assertEqual(RuleEntry._fields, ("rule", "module", "family",
                                             "samples", "depth", "requested"))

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
                                        "types", "typing", "....nbt"})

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


if __name__ == "__main__":
    unittest.main()
