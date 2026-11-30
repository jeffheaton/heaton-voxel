"""The catalog: every machine asked for, and the rules that answer it.

Data, and nothing a family module defines: importing this imports no rule.
It imports :mod:`.stock`'s item names, the kinds the sorter's samples sort,
since a machine file spells no item id itself; ``stock`` is data too, names
no rule and imports nothing.

:data:`CATALOG` is the plan's catalog of requested machines, transcribed row
for row -- the fifty requests in six :data:`CATEGORIES`, each with the rule
expressions that answer it, the phases that build them, the depth the game
is to run them to and the plan's status -- so that a session can ask what
was requested and how far it is meant to go (:func:`row`, :func:`rows`).
A rule expression is the plan's own: a class name, with its arguments
where a row asks for one of several (``PistonDoor(3,3)``,
``HiddenDoor("bookshelf")``, ``TreeFarm(tnt)``). :data:`DEPTHS` says what a
depth letter means; ``"(tiled)"`` is run at counts 1 to 3.

:data:`RULES` is the registry of rules written so far -- the one place a
rule says which module holds it, which verdict fixture its family's runs go
to (``fixtures/machines/<family>.json``), and the sample instances the
probe builds and runs (``tools/probe_machines.py``): :func:`rule_class`
and :func:`samples` reach a rule's module only when asked. A slice -- a
rule that proves an axis rather than answering a request, ``LampSwitch``
for the signal and ``HopperRun`` for items -- names no request.
``RetractableBridge``, phase 3's rule, is the first entry that answers a
row: "retractable bridges", built at span 1 and widened in M2.
``ItemSorter`` answers "item sorter, overflow, chained", in a family of
its own, ``sorters``, at one, two and three kinds -- the plan's "(tiled)"
counts -- of :data:`.stock.SORTED_FIRST`, :data:`.stock.SORTED_SECOND` and
:data:`.stock.SORTED_THIRD`, in that order, on stone; and ``PistonDoor``
answers "piston door 2×2", at that one size, in a family of its own,
``doors``. Each new family leaves the fixtures of the families before it
as they are.

The core set's first group, lighting and clocks, adds six entries in three
families, every sample on stone but the night lights', which have no
casing. ``ObserverTap`` is a slice, family ``sensors``, answering no
request: the observer's own rig, watching north, up and down, a lever in
the cell it watches and a lamp behind it, so the catalog's ``--family``
path runs it. Family ``lights`` holds ``NightLights``, which answers
"automatic lighting" at one and five lamps under and beside an inverted
daylight detector, with no port, the sky its stimulus; and ``SwitchedLights``,
which answers "concealed lighting with observers" at four lamps in a
ceiling fed through blocks and two torches from a lever on a wall -- with
no observer in it, since an observer gives a pulse and never a level: the
row's observers are ``ObserverTap``'s and ``DaylightClock``'s. Family
``clocks`` holds ``RepeaterClock``, which answers "repeater-loop clock" at
delays (1, 1) and (4, 4); ``HopperClock``, in the sorter's module, which
answers "hopper clock" at one and five of :data:`.stock.COUNTER`, the item
its default names; and ``DaylightClock``, which answers "daylight clock,
dusk and dawn" with one lamp blinking at both, run as it stands by day and
as it stands at night. Both lever clocks are written held by their enable
lever; the daylight clock has no enable, the day holds it. Any other size,
delay, count or casing is ``static`` until a run records it.

:data:`UNPROVEN` is a requested rule the game has not passed, refused by
name, with its last trace. A row goes there only by the owner's decision,
recorded with the date and in the owner's words; none has.

:data:`READ_RULES` are the rules the plan gives a ``read``;
:data:`OPTIONAL_BLOCKS`, the building blocks dropped if their first rig
fails.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import importlib
import re
from types import MappingProxyType
from typing import NamedTuple

from ....nbt import NBTError
from .stock import SORTED_FIRST, SORTED_SECOND, SORTED_THIRD

__all__ = ["CATALOG", "CATEGORIES", "CatalogRow", "DEPTHS", "OPTIONAL_BLOCKS",
           "PHASES", "READ_RULES", "RULES", "RuleEntry", "UNPROVEN",
           "Unproven", "row", "rows", "rule_class", "samples"]

#: The plan's six categories of request, in its order.
CATEGORIES = ("Doors and gates", "Item transport and sorting", "Farms",
              "Flying machines and piston contraptions", "Logic and timing",
              "Quality of life and decorative")

#: What a depth letter means: how far the game runs a rule.
DEPTHS = MappingProxyType({
    "F": "game-run functional",
    "Y": "game-run yield",
    "S": "static only",
})

#: The program's phases, in the order the plan runs them.
PHASES = ("0", "1a", "1b", "1c", "1d", "1e", "2", "3", "4", "5", "M1", "M2",
          "M3", "MC", "M4", "M5", "M6", "M7", "S", "M8")


class CatalogRow(NamedTuple):
    """One requested machine, as the plan's catalog has it."""

    #: One of :data:`CATEGORIES`.
    category: str
    #: The request's words, as the plan's table has them.
    requested: str
    #: The plan's rule expressions, e.g. ``('HiddenDoor("bookshelf")',
    #: "BookKey")``.
    rules: tuple
    #: The phases that build it, each one of :data:`PHASES`.
    phases: tuple
    #: The plan's depth text: ``"F"``, ``"F (tiled)"``, ``"Y, pending phase
    #: 5 (villager brains with no player)"``, ...
    depth: str
    #: The plan's status text.
    status: str


(_DOORS, _ITEMS, _FARMS, _FLYING, _LOGIC, _LIFE) = CATEGORIES

#: The plan's fifty requested machines, in its order.
CATALOG = (
    CatalogRow(_DOORS, "piston door 2×2", ("PistonDoor(2,2)",), ("M2",), "F",
               "included"),
    CatalogRow(_DOORS, "piston door 3×3", ("PistonDoor(3,3)",), ("M2",), "F",
               "included; its scheme is admitted by the harness"),
    CatalogRow(_DOORS, "piston door 4×4", ("PistonDoor(4,4)",), ("M8",), "F",
               "megaproject, one fixed layout"),
    CatalogRow(_DOORS, "bookshelf door",
               ('HiddenDoor("bookshelf")', "BookKey"), ("M2", "M3"), "F",
               "included"),
    CatalogRow(_DOORS, "painting door", ("PaintingDoor",), ("M4",), "F",
               "included"),
    CatalogRow(_DOORS, "trapdoor and lever", ("HatchEntrance",), ("M1",), "F",
               "included"),
    CatalogRow(_DOORS, "item-frame keys", ("FrameLock",), ("M3",), "F",
               "included"),
    CatalogRow(_DOORS, "vault and Jeb doors, repeater cascade",
               ("JebDoor", "VaultDoor"), ("M2",), "F", "included"),

    CatalogRow(_ITEMS, "item sorter, overflow, chained", ("ItemSorter",),
               ("M3",), "F (tiled)", "included"),
    CatalogRow(_ITEMS, "hopper clock", ("HopperClock",), ("M3",), "F",
               "included; serves both list items (transport and logic)"),
    CatalogRow(_ITEMS, "water streams, item elevators",
               ("ItemStream", "DropperElevator", "BubbleLift"), ("M3",), "F",
               "included; needs captured water. A hopper cannot face up, so "
               "dropper towers do that job."),
    CatalogRow(_ITEMS, "storage hall, unloading station",
               ("StorageHall", "UnloadStation"), ("M4",), "F (tiled)",
               "included"),

    CatalogRow(_FARMS, "spawner XP farm", ("SpawnerGrinder",), ("M5",), "Y",
               "needs a surveyed spawner"),
    CatalogRow(_FARMS, "dark-room platforms", ("MobTower",), ("M5",), "Y",
               "included"),
    CatalogRow(_FARMS, "iron farm", ("IronFarm",), ("M5",),
               "Y, pending phase 5 (villager brains with no player)",
               "included"),
    CatalogRow(_FARMS, "guardian farm", ("GuardianFarm",), ("M8",),
               "F for one module; spawning S; the site build is never run "
               "whole", "needs a monument"),
    CatalogRow(_FARMS, "wheat, carrot, potato by water",
               ("WaterHarvestField",), ("MC",), "F",
               "harvest by machine, replanting by hand"),
    CatalogRow(_FARMS, "piston over a row", ("PistonHarvester",), ("MC",),
               "F", "harvest by machine, replanting by hand"),
    CatalogRow(_FARMS, "sugar cane, bamboo", ("CaneFarm",), ("MC",),
               "F (tiled)", "included, hands-free"),
    CatalogRow(_FARMS, "melon, pumpkin", ("GourdFarm",), ("MC",), "F",
               "included, hands-free"),
    CatalogRow(_FARMS, "chicken cooker", ("ChickenCooker",), ("M5",), "F",
               "included"),
    CatalogRow(_FARMS, "cow and sheep farms", ("CrammingPen", "ShearStation"),
               ("M5",), "F", "breeding by hand"),
    CatalogRow(_FARMS, "honey and bee farms", ("HoneyStation",), ("M5",),
               "F for harvest; bee production S", "included"),
    CatalogRow(_FARMS, "villager trading hall", ("TradingHall",), ("M4",),
               "F for stalls; trades S", "included"),
    CatalogRow(_FARMS, "raid farm", ("RaidFarm",), ("M8",),
               "F for kill and collection; waves and trigger S unless phase "
               "5 starts a raid", "megaproject"),
    CatalogRow(_FARMS, "wither skeleton farm", ("WitherSkeletonFarm",),
               ("M8",), "F for one module; spawning S", "needs a fortress"),
    CatalogRow(_FARMS, "gold farm", ("NetherGoldFarm", "PortalGoldFarm"),
               ("M8",), "F; nether spawning S unless a nether test spawns",
               "the portal variant needs no site"),
    CatalogRow(_FARMS, "tree farm", ("TreeFarm(pistons)", "TreeFarm(tnt)"),
               ("M5", "M8"), "F", "replanting by a player"),

    CatalogRow(_FLYING, "slime and honey flying machines", ("FlyingMachine",),
               ("M6",), "F", "per admitted heading"),
    CatalogRow(_FLYING, "TNT payloads", ("Bomber",), ("M6",), "F",
               "`allow_destruction=True` and a worksite"),
    CatalogRow(_FLYING, "tunnel bores, quarries", ("TunnelBore", "Quarry"),
               ("M8",), "none until the experiment",
               "contingent on `duplication_exists`"),
    CatalogRow(_FLYING, "piston bolts", ("PistonBolt",), ("M6",), "F",
               "contingent on its own run"),
    CatalogRow(_FLYING, "piston elevators", ("PistonElevator",), ("M6",), "F",
               "included"),
    CatalogRow(_FLYING, "retractable bridges", ("RetractableBridge",),
               ("3", "M2"), "F", "included"),
    CatalogRow(_FLYING, "perimeter TNT duplicators",
               ("TntDuper", "PerimeterClearer"), ("M8",),
               "none until the experiment",
               "version-contingent exploit; your opt-in"),

    CatalogRow(_LOGIC, "repeater-loop clock", ("RepeaterClock",), ("M1",),
               "F", "included"),
    CatalogRow(_LOGIC, "daylight clock, dusk and dawn", ("DaylightClock",),
               ("M1",), "F", "included"),
    CatalogRow(_LOGIC, "T flip-flops", ("TFlipFlop (bulb; dropper)",),
               ("M1", "M3"), "F", "included"),
    CatalogRow(_LOGIC, "combination locks",
               ("CombinationLock", "FrameLock", "BookKey"), ("M3", "M7"), "F",
               "included"),
    CatalogRow(_LOGIC, "calculators", ("Calculator(4)",), ("M7",), "F",
               "included"),
    CatalogRow(_LOGIC, "7-segment displays", ("SevenSegment",), ("M7",),
               "F (tiled)", "included"),
    CatalogRow(_LOGIC, "ALU, redstone computer", ("Alu", "Computer"), ("M8",),
               "F", "megaproject"),
    CatalogRow(_LOGIC, "memory cells, T flip-flop arrays, RAM",
               ("MemoryArray", "Ram"), ("M7",), "F (tiled)", "included"),

    CatalogRow(_LIFE, "automatic lighting", ("NightLights",), ("M1",), "F",
               "included"),
    CatalogRow(_LIFE, "auto-smelters", ("SmelterArray",), ("M3",),
               "F (tiled)", "included"),
    CatalogRow(_LIFE, "water elevator", ("BubbleElevator",), ("M4",), "F",
               "included; piston elevator above"),
    CatalogRow(_LIFE, "minecart station, auto-return", ("CartStation",),
               ("M4",), "F", "included"),
    CatalogRow(_LIFE, "note block music", ("NoteSequencer",), ("M1",),
               "F for timing; sound is unobservable", "included"),
    CatalogRow(_LIFE, "fireworks displays", ("FireworkShow",), ("M3",), "F",
               "included"),
    CatalogRow(_LIFE, "concealed lighting with observers", ("SwitchedLights",),
               ("M1",), "F", "included"),
)

#: The rules the plan gives a ``read``. Doors get a ``verify`` of both
#: poses and no ``read``: a retracted door is a solid wall, so a reader
#: pointed at one closed and at the same one open would derive two rules.
READ_RULES = ("ItemSorter", "SmelterArray", "StorageHall", "CaneFarm",
              "SevenSegment", "Ram", "NoteSequencer")

#: The building blocks dropped if their first rig fails.
OPTIONAL_BLOCKS = ("ComparatorClock", "ObserverClock", "Link.torch_ladder",
                   "Link.wall_column")


class RuleEntry(NamedTuple):
    """A rule written so far, as the probe and the writer reach it."""

    #: The class name: ``"LampSwitch"``.
    rule: str
    #: Its module under ``heaton_voxel.craft.build.machines``:
    #: ``"amenities"``.
    module: str
    #: Its verdict fixture: ``fixtures/machines/<family>.json``.
    family: str
    #: Each sample instance the probe builds, as its keyword arguments
    #: ``((keyword, value), ...)``.
    samples: tuple
    #: As :attr:`CatalogRow.depth`.
    depth: str
    #: The :attr:`CatalogRow.requested` strings it answers; ``()`` for a
    #: slice.
    requested: tuple


#: Every rule written so far; each family phase adds its own.
RULES = (
    RuleEntry("LampSwitch", "amenities", "amenities",
              ((("casing", "minecraft:stone"),),), "F", ()),
    RuleEntry("HopperRun", "itemways", "itemways",
              ((("casing", "minecraft:stone"),),), "F", ()),
    RuleEntry("RetractableBridge", "pistons", "pistons",
              ((("span", 1), ("casing", "minecraft:stone"),
                ("deck", "minecraft:smooth_stone")),), "F",
              ("retractable bridges",)),
    RuleEntry("ItemSorter", "itemways", "sorters",
              ((("items", (SORTED_FIRST,)), ("casing", "minecraft:stone")),
               (("items", (SORTED_FIRST, SORTED_SECOND)),
                ("casing", "minecraft:stone")),
               (("items", (SORTED_FIRST, SORTED_SECOND, SORTED_THIRD)),
                ("casing", "minecraft:stone"))), "F (tiled)",
              ("item sorter, overflow, chained",)),
    RuleEntry("PistonDoor", "pistons", "doors",
              ((("width", 2), ("height", 2), ("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("piston door 2×2",)),
    RuleEntry("ObserverTap", "sensors", "sensors",
              tuple((("watching", watching), ("casing", "minecraft:stone"))
                    for watching in ("north", "up", "down")), "F", ()),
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


class Unproven(NamedTuple):
    """A requested rule the game has not passed, by the owner's decision."""

    #: A rule expression of a :class:`CatalogRow`.
    rule: str
    #: The date the owner decided, ISO.
    decided: str
    #: Why, in the owner's words.
    reason: str
    #: The fixture path of the last game trace.
    trace: str


#: The requested rules the game has not passed, by rule expression. Empty:
#: a row ends here only by the owner's decision.
UNPROVEN = MappingProxyType({})

#: The class name a rule expression starts with.
_LEADING = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _leading(expression: str) -> str:
    """The name a rule expression starts with: ``"TreeFarm"`` of
    ``"TreeFarm(tnt)"``."""
    found = _LEADING.match(expression)
    return found.group(0) if found else ""


def row(rule: str) -> CatalogRow:
    """The row of the catalog that names ``rule``: a rule expression as the
    plan writes it (``'HiddenDoor("bookshelf")'``), or the name it starts
    with (``"HiddenDoor"``, ``"TreeFarm"``).

    A rule that answers more than one request -- ``FrameLock``,
    ``BookKey`` -- is found at the first row that names it, in the plan's
    order; :func:`rows` lists every row. A name that starts expressions in
    more than one row (``"PistonDoor"``) is an ``NBTError`` naming them, as
    is a rule no row names: a slice such as ``LampSwitch`` answers no
    request."""
    if not isinstance(rule, str) or not rule:
        raise NBTError(f"a catalog rule is named by a rule expression or its "
                       f"leading name, not {rule!r}")
    for found in CATALOG:
        if rule in found.rules:
            return found
    led = [(found, expression) for found in CATALOG
           for expression in found.rules if _leading(expression) == rule]
    named = list(dict.fromkeys(found for found, _ in led))
    if len(named) == 1:
        return named[0]
    if named:
        raise NBTError(f"{rule} starts {len(led)} rule expressions in "
                       f"{len(named)} rows of the catalog -- "
                       f"{', '.join(expression for _, expression in led)}: "
                       f"name the one meant")
    raise NBTError(f"no row of the catalog names {rule!r}: a rule expression "
                   f"or its leading name, as the plan writes it "
                   f"(catalog.rows() lists them)")


def rows(*, category: str | None = None, phase: str | None = None) -> tuple:
    """The rows of the catalog, in the plan's order: those of one of
    :data:`CATEGORIES`, those a phase of :data:`PHASES` builds, or both.
    An unknown category or phase is an ``NBTError``."""
    if category is not None and category not in CATEGORIES:
        raise NBTError(f"the catalog's categories are "
                       f"{', '.join(CATEGORIES)}, not {category!r}")
    if phase is not None and phase not in PHASES:
        raise NBTError(f"the program's phases are {', '.join(PHASES)}, not "
                       f"{phase!r}")
    return tuple(found for found in CATALOG
                 if (category is None or found.category == category)
                 and (phase is None or phase in found.phases))


def rule_class(entry: RuleEntry) -> type:
    """The class a :class:`RuleEntry` names, imported from its module under
    this package when asked, never before. An ``NBTError`` names a module
    that is not there or a class it does not hold; a module that is there
    and fails to import raises as it fails."""
    if not isinstance(entry, RuleEntry):
        raise NBTError(f"a rule is looked up by its catalog.RuleEntry, not "
                       f"{entry!r}")
    if not isinstance(entry.module, str) or not entry.module.isidentifier():
        raise NBTError(f"rule {entry.rule!r} names its module by a module "
                       f"name under {__package__}, not {entry.module!r}")
    name = f"{__package__}.{entry.module}"
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name != name:
            raise
        raise NBTError(f"rule {entry.rule!r} lives in {name}, which is not "
                       f"there") from None
    found = getattr(module, entry.rule, None) \
        if isinstance(entry.rule, str) else None
    if not isinstance(found, type):
        raise NBTError(f"rule {entry.rule!r} is no class of {name}")
    return found


def samples(entry: RuleEntry) -> tuple:
    """Each sample instance of a :class:`RuleEntry`'s rule, built from its
    keyword arguments, in the entry's order."""
    rule = rule_class(entry)
    return tuple(rule(**dict(sample)) for sample in entry.samples)
