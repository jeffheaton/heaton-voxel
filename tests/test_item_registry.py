"""Tests for the item registry, ``heaton_voxel/craft/item_registry.py``,
and for ``tools/generate_item_registry.py``, which writes it.

The registry is generated, and ``fixtures/items.json`` beside it is what
the same tool vendored of the games' own answers: the data generator's
reports and a few lines of Java, for the current game and each older one
read. So the module is held to the fixture answer by answer -- every item a
stack can hold and its stack size at every game read, the entity types,
block entity types and data components with the ones the game never saves,
what each older game lacks and the newest older game that held an id the
current one has not, the item each block makes, and the games read -- and
both files' texts to what the tool composes from the fixture, so a hand
edit to either alone is found (``RegistryTests``). The registry and the
block tables (``block_registry``, ``block_facts``, ``block_defaults`` and
``fixtures/block_shapes.json``) must be one game, and where they meet, two
runs of it by two tools must agree: every block the registry names is a
block the game has, and its block entity types are exactly the ones the
shape probe found the game's blocks making (``OneGameTests``). A few stack
sizes, an entity type the game never saves and two blocks' items are held
besides to what javap reads off the jar, witnesses the tool that wrote both
files had no hand in.

The tool's two runs of the game -- the data generator and a few lines of
Java -- need the launcher's JDK and the installed jars, so they run on
Jeff's machine after a game update and nowhere else. Everything after them
is plain Python over the files they write, and that half is where a
refusal could quietly become a silent drop: a report and a run that
disagree on an id, a stack size the game could not give, a default
component the game never saves, a line of the Java run read as something
it is not. Each of those readers is driven here over a game in miniature,
written as the two runs would write it in a temporary directory, and so is
the code that starts the runs, each start of a JVM recorded rather than
made (``ReadRunTests``); the composer is held to give the same bytes for the
same games, whatever order they come in, and its module to give back every
answer of its fixture (``ComposeTests``); the fixture's reader is held to
read back what the composer writes and to refuse by name what it could
only half read (``FixtureReadTests``); and the same-game discipline -- no
write unless every old statement, fixture value and answer stands -- is
held with the module and fixture paths moved to a temporary directory and
``main`` run end to end with the runs of the game replaced by the
miniature's files and any start of a JVM made to fail the test
(``UnchangedTests``, ``MainTests``).
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import MappingProxyType
from typing import NamedTuple
from unittest import mock

from fixtures import FIXTURE_BLOCK_SHAPES
from fixtures.items import (
    FIXTURE_ITEMS,
    ItemFixture,
    ItemGame,
    item_fixture,
    parse_item_fixture,
)
from heaton_voxel import block_defaults
from heaton_voxel.craft import block_facts, block_registry, item_registry
from tests.test_machine_words import scan_source

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load_tool():
    # The tool imports its siblings probe_block_shapes and
    # generate_block_defaults by bare name, as it does when run as a
    # script; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("generate_item_registry")
    finally:
        sys.path.remove(_TOOLS)


tool = _load_tool()

AIR = "minecraft:air"


class World(NamedTuple):
    """One game in miniature: what its data generator and its registry
    probe would write."""

    game: str
    data_version: int
    #: Every item, the default included, with its stack size.
    items: dict
    #: Every entity type, "saved" or "unsaved".
    entities: dict
    block_entities: tuple
    #: Every data component, "persistent" or "transient".
    components: dict
    #: Every block, with the item the game makes of it.
    blocks: dict
    default: str = AIR


#: Three items a stack can hold, two entity types.
MINI = World(
    "26.3", 5023,
    items={AIR: 64, "minecraft:ender_pearl": 16, "minecraft:iron_sword": 1,
           "minecraft:redstone": 64},
    entities={"minecraft:pig": "saved", "minecraft:player": "unsaved"},
    block_entities=("minecraft:chest",),
    components={"minecraft:creative_slot_lock": "transient",
                "minecraft:max_stack_size": "persistent"},
    blocks={AIR: AIR, "minecraft:cave_air": AIR,
            "minecraft:redstone_wire": "minecraft:redstone"})

#: The current game of a two-game registry.
NOW = World(
    "26.3", 5023,
    items={AIR: 64, "minecraft:chest": 64, "minecraft:ender_pearl": 16,
           "minecraft:iron_sword": 1, "minecraft:poplar_boat": 1,
           "minecraft:redstone": 64, "minecraft:stick": 64},
    entities={"minecraft:pig": "saved", "minecraft:player": "unsaved",
              "minecraft:poplar_boat": "saved"},
    block_entities=("minecraft:chest", "minecraft:mob_spawner"),
    components={"minecraft:creative_slot_lock": "transient",
                "minecraft:cushion/color": "persistent",
                "minecraft:lore": "persistent",
                "minecraft:max_stack_size": "persistent"},
    blocks={AIR: AIR, "minecraft:cave_air": AIR,
            "minecraft:chest": "minecraft:chest",
            "minecraft:redstone_wire": "minecraft:redstone",
            "minecraft:water": AIR})

#: The older game: it lacks the poplar boat (an item and an entity) and the
#: cushion's color, has a component the current game does not, and stacks
#: its sticks to 16.
OLD = World(
    "26.2", 4903,
    items={AIR: 64, "minecraft:chest": 64, "minecraft:ender_pearl": 16,
           "minecraft:iron_sword": 1, "minecraft:redstone": 64,
           "minecraft:stick": 16},
    entities={"minecraft:pig": "saved", "minecraft:player": "unsaved"},
    block_entities=("minecraft:chest", "minecraft:mob_spawner"),
    components={"minecraft:creative_slot_lock": "transient",
                "minecraft:lore": "persistent",
                "minecraft:max_stack_size": "persistent",
                "minecraft:swing_animation": "persistent"},
    blocks=dict(NOW.blocks))


def write_text(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def write_json(path: str, document) -> None:
    write_text(path, json.dumps(document, indent=2))


def write_reports(world: World, work: str, *, default=None,
                  defaults=None) -> str:
    """The reports ``world``'s data generator would write under
    ``work/generated``, as the tool runs it; returns that directory.
    ``defaults`` gives an item other default components than its stack
    size alone."""
    generated = os.path.join(work, "generated")
    reports = os.path.join(generated, "reports")

    def entries(ids):
        return {name: {"protocol_id": at} for at, name in enumerate(ids)}

    write_json(os.path.join(reports, "registries.json"), {
        "minecraft:block": {"protocol_id": 4, "entries": entries(world.blocks)},
        "minecraft:block_entity_type": {
            "protocol_id": 10, "entries": entries(world.block_entities)},
        "minecraft:data_component_type": {
            "protocol_id": 67, "entries": entries(world.components)},
        "minecraft:entity_type": {
            "default": "minecraft:pig", "protocol_id": 5,
            "entries": entries(world.entities)},
        "minecraft:item": {
            "default": world.default if default is None else default,
            "protocol_id": 6, "entries": entries(world.items)},
        "minecraft:sound_event": {
            "protocol_id": 1, "entries": entries(["minecraft:ui.toast.in"])},
    })
    for item, size in world.items.items():
        namespace, path = item.split(":", 1)
        components = (defaults or {}).get(
            item, {"minecraft:max_stack_size": size})
        write_json(os.path.join(reports, namespace, "components", "item",
                                *path.split("/")) + ".json",
                   {"components": components})
    # A report the tool reads nothing of.
    write_json(os.path.join(reports, "blocks.json"), {})
    return generated


def write_table(world: World, work: str, *, extra=()) -> str:
    """The table ``world``'s registry probe would write in ``work``, as
    the tool runs it, with ``extra`` lines after; returns its path."""
    lines = [f"item\t{name}" for name in world.items]
    lines += [f"entity\t{name}\t{flag}" for name, flag in world.entities.items()]
    lines += [f"block_entity\t{name}" for name in world.block_entities]
    lines += [f"component\t{name}\t{flag}"
              for name, flag in world.components.items()]
    lines += [f"block\t{name}\t{item}" for name, item in world.blocks.items()]
    path = os.path.join(work, "registry.tsv")
    write_text(path, "\n".join([*lines, *extra]) + "\n")
    return path


def item_game(world: World, *, current: bool) -> ItemGame:
    """What the fixture holds of ``world``: the block items -- every block
    whose item is not the item of its own name, with that item, or None
    where it is the empty stack's -- for the current game alone."""
    block_items = None
    if current:
        block_items = {block: None if item == world.default else item
                       for block, item in world.blocks.items()
                       if item != block}
    return ItemGame(world.game, world.data_version, world.default,
                    dict(world.items), dict(world.entities),
                    frozenset(world.block_entities), dict(world.components),
                    block_items)


def two_games() -> ItemFixture:
    return ItemFixture("26.3", 5023, (item_game(OLD, current=False),
                                      item_game(NOW, current=True)))


def wide_games(count: int = 24) -> ItemFixture:
    """Two games whose every set holds many ids, each kind given in a
    scrambled order: the current game has ``count`` of each kind, every
    third entity and component never saved, and the older lacks the half
    of each kind numbered evenly."""
    order = sorted(range(count), key=lambda at: (at * 7) % count)

    def named(kind):
        return [f"minecraft:{kind}_{at:02d}" for at in order]

    def number(name):
        return int(name.rsplit("_", 1)[1])

    def flagged(kind, never, kept):
        return {name: never if number(name) % 3 == 0 else kept
                for name in named(kind)}

    def odd(mapping):
        return {name: value for name, value in mapping.items()
                if name == AIR or number(name) % 2}

    items = {AIR: 64, **dict.fromkeys(named("item"), 64)}
    entities = flagged("entity", "unsaved", "saved")
    components = flagged("component", "transient", "persistent")
    block_entities = named("block_entity")
    current = ItemGame("26.3", 5023, AIR, items, entities,
                       frozenset(block_entities), components, {})
    older = ItemGame("26.2", 4903, AIR, odd(items), odd(entities),
                     frozenset(odd(dict.fromkeys(block_entities))),
                     odd(components), None)
    return ItemFixture("26.3", 5023, (older, current))


def set_blocks(module_text: str) -> list[list[str]]:
    """The ids of every ``frozenset((...))`` block of a composed module, in
    the order it lists them, block by block."""
    blocks, ids = [], None
    for line in module_text.split("\n"):
        stripped = line.strip()
        if ids is None:
            if stripped.endswith("frozenset(("):
                ids = []
        elif stripped in ("))", ")),"):
            blocks.append(ids)
            ids = None
        else:
            ids.append(ast.literal_eval(stripped.rstrip(",")))
    return blocks


def text_of(path: str) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def block_registry_text(game: str, blocks) -> str:
    """A block registry as the shape probe writes one: its game line and
    its block list."""
    return (f'"""Every block the game has. GENERATED."""\n\n'
            f"from __future__ import annotations\n\n"
            f'GAME_VERSION = "{game}"\nDATA_VERSION = 5023\n\n'
            f"BLOCK_IDS = frozenset((\n"
            + "".join(f"    {block!r},\n" for block in sorted(blocks))
            + "))\n")


class Assertions:
    """Assertions that say where two long things part rather than print
    them whole: a text's first differing line, the ids each of two sets
    holds alone, and the first few of a list of faults."""

    def assertSameText(self, found: str, expected: str, what: str = "text"):
        """Two texts equal, or the first line where they part."""
        if found == expected:
            return
        found_lines, expected_lines = found.split("\n"), expected.split("\n")
        for number, (a, b) in enumerate(zip(found_lines, expected_lines), 1):
            if a != b:
                self.fail(f"{what} parts at line {number}: {a!r} != {b!r}")
        self.fail(f"{what}: {len(found_lines)} lines, expected "
                  f"{len(expected_lines)}")

    def assertSameIds(self, found, expected, what: str):
        """Two sets of ids equal, or how many each holds alone, and the
        first few. It compares what each holds, whatever holds it, so a
        caller holding an answer typed ``frozenset`` checks its type
        beside it."""
        found, expected = frozenset(found), frozenset(expected)
        if found == expected:
            return
        extra, missing = sorted(found - expected), sorted(expected - found)
        self.fail(f"{what}: {len(extra)} found and not expected, first "
                  f"{extra[:5]}; {len(missing)} expected and not found, "
                  f"first {missing[:5]}")

    def assertNoFaults(self, faults: list, what: str):
        """No faults, or how many and the first few."""
        if faults:
            self.fail(f"{len(faults)} {what}, first {faults[:5]}")


class TemporaryTests(Assertions, unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="heaton-voxel-test-items-")
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)

    def refused(self, call, *args, **kwargs) -> str:
        with self.assertRaises(SystemExit) as caught:
            call(*args, **kwargs)
        self.assertIsInstance(caught.exception.code, str)
        return caught.exception.code


class ReadRunTests(TemporaryTests):
    """The readers over what the two runs of a game in miniature write,
    and each refusal of what they could only half read."""

    def read(self, world=MINI, *, block_ids=None, current=True, extra=(),
             default=None, defaults=None):
        generated = write_reports(world, self.work, default=default,
                                  defaults=defaults)
        table = write_table(world, self.work, extra=extra)
        reports = tool.read_reports(generated, world.game)
        probe = tool.read_probe(table, world.game)
        if current and block_ids is None:
            block_ids = frozenset(world.blocks)
        return tool.read_game(world.game, world.data_version, reports, probe,
                              block_ids=block_ids if current else None)

    def test_a_report_and_a_run_that_agree_are_read(self):
        self.assertEqual(self.read(), item_game(MINI, current=True))
        found = self.read()
        self.assertEqual(dict(found.block_items), {
            "minecraft:cave_air": None,
            "minecraft:redstone_wire": "minecraft:redstone"},
            "a block making the item of its own name is left out, and one "
            "making the empty stack's is None")
        self.assertEqual(found.items[AIR], 64,
                         "the registry's default is among the items")
        older = self.read(current=False)
        self.assertIsNone(older.block_items,
                          "an older game's block items are read, not kept")
        self.assertEqual(older._replace(block_items=None),
                         item_game(MINI, current=False))

    def test_the_components_tree_is_read_by_namespace_and_path(self):
        generated = write_reports(MINI, self.work)
        reports = os.path.join(generated, "reports")
        write_json(os.path.join(reports, "other", "components", "item", "sub",
                                "thing.json"),
                   {"components": {"minecraft:max_stack_size": 8}})
        write_json(os.path.join(reports, "minecraft", "components", "block",
                                "stone.json"),
                   {"components": {"minecraft:max_stack_size": 99}})
        write_text(os.path.join(reports, "minecraft", "components", "item",
                                "notes.txt"), "not a report")
        found = tool.read_reports(generated, "26.3")
        self.assertEqual(dict(found.stacks), {
            AIR: 64, "minecraft:ender_pearl": 16, "minecraft:iron_sword": 1,
            "minecraft:redstone": 64, "other:sub/thing": 8})
        self.assertEqual(dict(found.default_keys),
                         {"minecraft:max_stack_size": AIR},
                         "each key with the first item whose defaults hold it")

    def test_a_report_the_generator_did_not_write_is_refused(self):
        generated = write_reports(MINI, self.work)
        os.remove(os.path.join(generated, "reports", "registries.json"))
        self.assertEqual(self.refused(tool.read_reports, generated, "26.3"),
                         "the 26.3 data generator wrote no "
                         "reports/registries.json")
        generated = write_reports(MINI, self.work)
        shutil.rmtree(os.path.join(generated, "reports", "minecraft"))
        self.assertEqual(self.refused(tool.read_reports, generated, "26.3"),
                         "the 26.3 data generator wrote no "
                         "reports/minecraft/components/item/")

    def test_an_item_without_defaults_and_defaults_of_no_item_are_refused(self):
        generated = write_reports(MINI, self.work)
        table = write_table(MINI, self.work)
        os.remove(os.path.join(generated, "reports", "minecraft", "components",
                               "item", "ender_pearl.json"))
        reports = tool.read_reports(generated, "26.3")
        probe = tool.read_probe(table, "26.3")
        self.assertEqual(
            self.refused(tool.read_game, "26.3", 5023, reports, probe),
            "26.3: 1 item has no default components file, first "
            "['minecraft:ender_pearl']")
        generated = write_reports(MINI, self.work)
        write_json(os.path.join(generated, "reports", "minecraft",
                                "components", "item", "ghost.json"),
                   {"components": {"minecraft:max_stack_size": 64}})
        reports = tool.read_reports(generated, "26.3")
        self.assertEqual(
            self.refused(tool.read_game, "26.3", 5023, reports, probe),
            "26.3: 1 default components file names no item: "
            "['minecraft:ghost']")

    def test_a_stack_size_the_game_could_not_give_is_refused(self):
        for size, shown in ((0, "0"), (100, "100"), ("64", '"64"'),
                            (True, "true")):
            with self.subTest(size=size):
                generated = write_reports(MINI, self.work, defaults={
                    "minecraft:redstone": {"minecraft:max_stack_size": size}})
                self.assertEqual(
                    self.refused(tool.read_reports, generated, "26.3"),
                    f"26.3: minecraft:redstone's max_stack_size is {shown}, "
                    f"which is no stack size the game gives (a whole number "
                    f"1 to 99)")
        generated = write_reports(MINI, self.work, defaults={
            "minecraft:redstone": {"minecraft:lore": []}})
        self.assertEqual(self.refused(tool.read_reports, generated, "26.3"),
                         "26.3: minecraft:redstone's default components hold "
                         "no minecraft:max_stack_size")
        generated = write_reports(MINI, self.work)
        write_json(os.path.join(generated, "reports", "minecraft",
                                "components", "item", "redstone.json"),
                   {"components": {"minecraft:max_stack_size": 64},
                    "extra": 1})
        self.assertIn("is not a default components file",
                      self.refused(tool.read_reports, generated, "26.3"))

    def test_the_report_and_the_run_disagreeing_in_any_registry_is_refused(self):
        cases = {
            "minecraft:item": MINI._replace(
                items={**MINI.items, "minecraft:stick": 64}),
            "minecraft:entity_type": MINI._replace(
                entities={**MINI.entities, "minecraft:cow": "saved"}),
            "minecraft:block_entity_type": MINI._replace(
                block_entities=(*MINI.block_entities, "minecraft:barrel")),
            "minecraft:data_component_type": MINI._replace(
                components={**MINI.components, "minecraft:lore": "persistent"}),
            "minecraft:block": MINI._replace(
                blocks={**MINI.blocks, "minecraft:stone": AIR}),
        }
        for registry, bound in cases.items():
            with self.subTest(registry=registry):
                generated = write_reports(MINI, self.work)
                table = write_table(bound, self.work)
                reports = tool.read_reports(generated, "26.3")
                probe = tool.read_probe(table, "26.3")
                found = self.refused(tool.read_game, "26.3", 5023, reports,
                                     probe)
                self.assertTrue(found.startswith(
                    f"26.3 {registry}: the data generator lists "), found)
                self.assertIn("only in the report: [], only bound: "
                              "['minecraft:", found)
                # And the other way: an id the report lists and the run
                # does not.
                generated = write_reports(bound, self.work)
                table = write_table(MINI, self.work)
                found = self.refused(
                    tool.read_game, "26.3", 5023,
                    tool.read_reports(generated, "26.3"),
                    tool.read_probe(table, "26.3"))
                self.assertIn("only in the report: ['minecraft:", found)

    def test_the_words_of_a_disagreement_name_the_counts_and_the_ids(self):
        generated = write_reports(MINI, self.work)
        table = write_table(MINI._replace(
            items={**MINI.items, "minecraft:stick": 64}), self.work)
        self.assertEqual(
            self.refused(tool.read_game, "26.3", 5023,
                         tool.read_reports(generated, "26.3"),
                         tool.read_probe(table, "26.3")),
            "26.3 minecraft:item: the data generator lists 4 ids, the bound "
            "registry 5; only in the report: [], only bound: "
            "['minecraft:stick']")

    def test_a_line_the_probe_does_not_write_is_refused(self):
        count = (len(MINI.items) + len(MINI.entities) + len(MINI.block_entities)
                 + len(MINI.components) + len(MINI.blocks))
        cases = {
            "fluid\tminecraft:water": "is not a line the probe writes",
            "entity\tminecraft:zombie": "is not a line the probe writes",
            "entity\tminecraft:zombie\tmaybe": "is not a line the probe writes",
            "component\tminecraft:lore\tkept": "is not a line the probe writes",
            "item\tminecraft:stick\t64": "is not a line the probe writes",
            "item\tminecraft:redstone": "item minecraft:redstone a second time",
            "item\tMinecraft:Stick": "'Minecraft:Stick' is no id the game can "
                                     "read",
            "block\tminecraft:stone\tstone": "'stone' is no id the game can "
                                             "read",
        }
        for line, words in cases.items():
            with self.subTest(line=line):
                table = write_table(MINI, self.work, extra=[line])
                found = self.refused(tool.read_probe, table, "26.3")
                self.assertEqual(found.split(": ", 1)[0],
                                 f"26.3 registry probe line {count + 1}")
                self.assertTrue(found.endswith(words), found)
        table = write_table(MINI, self.work, extra=["entity\tminecraft:zombie"])
        self.assertEqual(self.refused(tool.read_probe, table, "26.3"),
                         f"26.3 registry probe line {count + 1}: "
                         f"'entity\\tminecraft:zombie' is not a line the "
                         f"probe writes")
        write_text(table, "")
        self.assertEqual(self.refused(tool.read_probe, table, "26.3"),
                         "the 26.3 item registry probe wrote nothing")
        os.remove(table)
        self.assertEqual(self.refused(tool.read_probe, table, "26.3"),
                         "the 26.3 item registry probe wrote no registry.tsv")

    def test_a_block_making_an_item_the_run_lacks_is_refused(self):
        world = MINI._replace(blocks={**MINI.blocks,
                                      "minecraft:tripwire": "minecraft:string"})
        self.assertEqual(self.refused(self.read, world),
                         "26.3: minecraft:tripwire makes minecraft:string, "
                         "which the item registry does not hold")

    def test_a_default_component_the_run_does_not_keep_is_refused(self):
        self.assertEqual(
            self.refused(self.read, defaults={"minecraft:redstone": {
                "minecraft:max_stack_size": 64,
                "minecraft:creative_slot_lock": {}}}),
            "26.3: minecraft:redstone's default components hold "
            "minecraft:creative_slot_lock, which the run lists as transient")
        self.assertEqual(
            self.refused(self.read, defaults={"minecraft:redstone": {
                "minecraft:max_stack_size": 64, "minecraft:nonesuch": 1}}),
            "26.3: minecraft:redstone's default components hold "
            "minecraft:nonesuch, which the run lists as no component")

    def test_a_default_that_is_no_item_is_refused(self):
        self.assertEqual(self.refused(self.read, default="minecraft:ghost"),
                         "26.3: the item registry's default minecraft:ghost "
                         "is none of its items")

    def test_the_current_games_blocks_must_be_block_registrys(self):
        # Each way alone, then both at once.
        self.assertEqual(
            self.refused(self.read, block_ids=frozenset(MINI.blocks)
                         | {"minecraft:stone"}),
            "26.3: the bound block registry holds 3 blocks and "
            "block_registry.py 4; only bound: [], only in block_registry.py: "
            "['minecraft:stone']")
        self.assertEqual(
            self.refused(self.read, block_ids=frozenset(MINI.blocks)
                         - {"minecraft:cave_air"}),
            "26.3: the bound block registry holds 3 blocks and "
            "block_registry.py 2; only bound: ['minecraft:cave_air'], only in "
            "block_registry.py: []")
        self.assertEqual(
            self.refused(self.read, block_ids=frozenset(
                {*MINI.blocks, "minecraft:stone"} - {"minecraft:cave_air"})),
            "26.3: the bound block registry holds 3 blocks and "
            "block_registry.py 3; only bound: ['minecraft:cave_air'], only in "
            "block_registry.py: ['minecraft:stone']")
        self.assertIsNone(self.read(block_ids=frozenset({"minecraft:stone"}),
                                    current=False).block_items,
                          "an older game's blocks are held to nothing but "
                          "its own items")

    def test_a_registry_the_report_does_not_list_is_refused(self):
        generated = write_reports(MINI, self.work)
        path = os.path.join(generated, "reports", "registries.json")
        with open(path, encoding="utf-8") as handle:
            document = json.load(handle)
        del document["minecraft:block_entity_type"]
        write_json(path, document)
        self.assertEqual(
            self.refused(tool.read_game, "26.3", 5023,
                         tool.read_reports(generated, "26.3"),
                         tool.read_probe(write_table(MINI, self.work), "26.3")),
            "26.3: reports/registries.json lists no "
            "minecraft:block_entity_type entries")

    def test_both_runs_start_in_one_fresh_directory_removed_after(self):
        """``read_run`` with each start of a JVM recorded rather than made,
        the miniature's files written where its command line says: the
        data generator's command and then the probe's, both run in one
        directory of their own under the system's temporary directory --
        the game writes ``logs/`` into its working directory -- empty when
        the first starts and gone once the runs are read or refused, what
        each prints captured, and each bounded by ``TIMEOUT``, the tool's
        own 600 s. A run that exits otherwise than 0 is refused with the
        last 2,000 characters it printed, and one that does not finish in
        time as such."""
        classpath = [os.path.join(self.work, "26.3.jar"),
                     os.path.join(self.work, "library.jar")]
        joined = os.pathsep.join(classpath)
        printed = "".join(f"line {at} of what the run printed\n"
                          for at in range(100))
        self.assertGreater(len(printed), 2000)
        calls = []

        def recorded(failing=None, late=None):
            def run(command, **options):
                generator = "net.minecraft.data.Main" in command
                cwd = options.get("cwd")
                if cwd is not None:
                    self.addCleanup(shutil.rmtree, cwd, ignore_errors=True)
                calls.append({
                    "command": list(command), "options": dict(options),
                    "there": (sorted(os.listdir(cwd))
                              if cwd is not None and os.path.isdir(cwd)
                              else None),
                    "source": None if generator else text_of(command[-2])})
                which = "generator" if generator else "probe"
                if late == which:
                    raise subprocess.TimeoutExpired(command,
                                                    options.get("timeout"))
                if failing == which:
                    return subprocess.CompletedProcess(
                        command, 3, stdout=printed.encode("utf-8"))
                if generator:
                    write_reports(MINI, os.path.dirname(command[-1]))
                else:
                    write_table(MINI, os.path.dirname(command[-1]))
                return subprocess.CompletedProcess(command, 0, stdout=b"")
            return run

        with mock.patch.object(tool.subprocess, "run", recorded()):
            found, blocks = tool.read_run("26.3", 5023, classpath,
                                          block_ids=frozenset(MINI.blocks))
        self.assertEqual(found, item_game(MINI, current=True))
        self.assertEqual(dict(blocks), MINI.blocks)
        self.assertEqual(len(calls), 2)
        generator, probe = calls
        work = generator["options"].get("cwd")
        self.assertIsNotNone(work, "the generator runs in its own directory")
        self.assertEqual(os.path.dirname(work), tempfile.gettempdir())
        self.assertTrue(os.path.basename(work).startswith(
            "heaton-voxel-items-"), work)
        self.assertEqual(generator["command"], [
            tool.JRE, "-Xmx2G", "-cp", joined, "net.minecraft.data.Main",
            "--reports", "--output", os.path.join(work, "generated")])
        self.assertEqual(probe["command"], [
            tool.JRE, "-Xmx2G", "-cp", joined,
            os.path.join(work, "ItemRegistryProbe.java"),
            os.path.join(work, "registry.tsv")])
        self.assertEqual(tool.TIMEOUT, 600, "each run takes about 3 s")
        for call in calls:
            self.assertEqual(call["options"], {
                "cwd": work, "stdout": subprocess.PIPE,
                "stderr": subprocess.STDOUT, "timeout": tool.TIMEOUT})
        self.assertEqual(generator["there"], [], "a fresh directory")
        self.assertEqual(probe["there"], ["ItemRegistryProbe.java",
                                          "generated"])
        self.assertEqual(probe["source"], tool.PROBE)
        self.assertFalse(os.path.exists(work), "removed once read")

        tail = printed[-2000:]
        cases = {
            ("generator", None):
                f"the 26.3 data generator failed (exit 3):\n{tail}",
            ("probe", None):
                f"the 26.3 item registry probe failed -- it needs a JDK, "
                f"which the launcher's runtime is:\n{tail}",
            (None, "generator"):
                "the 26.3 data generator did not finish in 600 s",
            (None, "probe"):
                "the 26.3 item registry probe did not finish in 600 s",
        }
        for (failing, late), words in cases.items():
            with self.subTest(failing=failing, late=late):
                calls.clear()
                with mock.patch.object(tool.subprocess, "run",
                                       recorded(failing, late)):
                    self.assertEqual(self.refused(tool.read_run, "26.3",
                                                  5023, classpath), words)
                self.assertEqual(
                    len(calls), 1 if "generator" in (failing, late) else 2,
                    "the probe runs only after the generator succeeds")
                work = calls[0]["options"].get("cwd")
                self.assertIsNotNone(work)
                self.assertFalse(os.path.exists(work),
                                 "removed after a refusal too")


class ComposeTests(TemporaryTests):
    """The composer: byte-stable texts, and a module that gives back every
    answer of its fixture or is refused. The game's answers here are the
    fixtures, built from the worlds in miniature; where a test compares the
    composer's text with itself or pins how it spells a table, it holds
    this library's own text, never the game's, and says so."""

    def test_the_composition_is_byte_stable(self):
        """The composer's text compared with itself: the same games, in
        whatever order they and their tables come, give the same bytes."""
        fixture = two_games()
        module, text = tool.compose_module(fixture), tool.compose_fixture(fixture)
        self.assertEqual(tool.compose_module(fixture), module)
        self.assertEqual(tool.compose_fixture(fixture), text)

        def turned(game):
            def back(mapping):
                return None if mapping is None else dict(
                    reversed(list(mapping.items())))
            return game._replace(items=back(game.items),
                                 entities=back(game.entities),
                                 components=back(game.components),
                                 block_items=back(game.block_items))

        reordered = fixture._replace(games=tuple(
            turned(game) for game in reversed(fixture.games)))
        self.assertSameText(tool.compose_module(reordered), module, "module")
        self.assertSameText(tool.compose_fixture(reordered), text, "fixture")
        self.assertTrue(module.endswith("\n") and not module.endswith("\n\n"))
        self.assertNotIn("\r", module + text)

    def test_every_set_is_written_sorted(self):
        """Pins the composer's own form, not the game's: every frozenset of
        the module and every block entity list of the fixture is written in
        sorted order. A set iterates in an order its process's hash seed
        decides, so a set written as it iterates would give other bytes in
        every run, and the same-game check would refuse a second run for
        writing what the first wrote in another order. The sets here are
        many ids long, so one written as it iterates is all but never
        sorted by chance."""
        fixture = wide_games()
        written = set_blocks(tool.compose_module(fixture))
        # ENTITY_IDS, UNSAVED_ENTITIES, BLOCK_ENTITY_IDS, COMPONENT_IDS,
        # TRANSIENT_COMPONENTS, then what the older game lacks of each kind.
        self.assertEqual([len(ids) for ids in written],
                         [24, 8, 24, 24, 8, 12, 12, 12, 12])
        for at, ids in enumerate(written):
            with self.subTest(block=at):
                self.assertEqual(ids, sorted(ids))
        document = json.loads(tool.compose_fixture(fixture))
        listed = [document[game]["block_entities"]
                  for game in document["games"]]
        self.assertEqual([len(ids) for ids in listed], [12, 24])
        for game, ids in zip(document["games"], listed):
            with self.subTest(game=game):
                self.assertEqual(ids, sorted(ids))

    def test_an_empty_lack_is_an_empty_set(self):
        """Pins the composer's own spelling of an empty table --
        ``frozenset()`` and ``{}``, never an absent entry -- and holds what
        the module answers for it: an older game that lacks nothing lacks
        ``frozenset()``, which is not the None of a game never read."""
        same = item_game(NOW, current=False)._replace(game="26.2",
                                                      data_version=4903)
        fixture = ItemFixture("26.3", 5023, (same, item_game(NOW, current=True)))
        module = tool.compose_module(fixture)
        for block in ("_LACKS: dict[int, dict[str, frozenset[str]]] = {\n"
                      "    4903: {\n"
                      "        'item': frozenset(),\n"
                      "        'entity': frozenset(),\n"
                      "        'block_entity': frozenset(),\n"
                      "        'component': frozenset(),\n"
                      "    },\n"
                      "}\n",
                      "_LAST_HELD: dict[str, dict[str, int]] = {\n"
                      "    'item': {},\n"
                      "    'entity': {},\n"
                      "    'block_entity': {},\n"
                      "    'component': {},\n"
                      "}\n",
                      "_OLDER_STACKS: dict[int, dict[str, int]] = {\n"
                      "    4903: {},\n"
                      "}\n"):
            with self.subTest(block=block.split(":")[0]):
                self.assertIn(block, module)
        found = tool.run_module(module)
        for kind in found.KINDS:
            self.assertEqual(found.lacks(4903, kind), frozenset(),
                             "lacking nothing is not never read")
        self.assertIsNone(found.lacks(4902, "item"))
        alone = tool.compose_module(ItemFixture("26.3", 5023, (
            item_game(NOW, current=True),)))
        self.assertIn("_LACKS: dict[int, dict[str, frozenset[str]]] = {}\n",
                      alone)
        self.assertIn("_OLDER_STACKS: dict[int, dict[str, int]] = {}\n", alone)
        self.assertIsNone(tool.run_module(alone).lacks(4903, "item"))

    def test_the_game_line_is_the_one_the_same_game_check_reads(self):
        """probe_block_shapes' own reader of a module's game, which the
        same-game check reads it with."""
        probe = sys.modules["probe_block_shapes"]
        self.assertIs(tool.written_from, probe.written_from)
        self.assertEqual(probe.written_from(tool.compose_module(two_games())),
                         "26.3")
        self.assertEqual(probe.written_from(tool.compose_module(ItemFixture(
            "26.2", 4903, (item_game(OLD, current=True),)))), "26.2")

    def test_the_composed_module_answers_the_fixture(self):
        fixture = two_games()
        text, module = tool.compose_fixture(fixture), tool.compose_module(fixture)
        tool.check_round_trip(fixture, text, module, NOW.blocks)
        found = tool.run_module(module)
        self.assertEqual(found.max_stack_size("minecraft:stick"), 64)
        self.assertEqual(found.max_stack_size("minecraft:stick", 4903), 16)
        self.assertIsNone(found.max_stack_size("minecraft:poplar_boat", 4903))
        self.assertEqual(found.lacks(4903, "entity"),
                         {"minecraft:poplar_boat"})
        self.assertEqual(found.last_held("component",
                                         "minecraft:swing_animation"), 4903)
        self.assertEqual(found.item_of("minecraft:redstone_wire"),
                         "minecraft:redstone")
        self.assertIsNone(found.item_of("minecraft:water"))
        self.assertIsNone(found.item_of(AIR))
        self.assertEqual(found.item_of("minecraft:chest"), "minecraft:chest")
        # One line of one table changed, each a line no other table holds
        # and no other answer reads, so the refusal names only the answers
        # that table gives.
        changes = (
            ("_STACKS", "    'minecraft:stick': 64,\n",
             "    'minecraft:stick': 32,\n",
             "2 disagreements, first ['max_stack_size minecraft:stick', "
             "'max_stack_size minecraft:stick at 5023']"),
            ("_LACKS", "            'minecraft:cushion/color',\n", "",
             "1 disagreement, first ['lacks component at 4903']"),
            ("_LAST_HELD", "        'minecraft:swing_animation': 4903,",
             "        'minecraft:swing_animation': 4902,",
             "1 disagreement, first ['last_held component "
             "minecraft:swing_animation']"),
            ("_ITEM_OF",
             "    'minecraft:redstone_wire': 'minecraft:redstone',",
             "    'minecraft:redstone_wire': 'minecraft:stick',",
             "1 disagreement, first ['item_of minecraft:redstone_wire']"),
            ("_GAMES", "    4903: '26.2',", "    4903: '26.1',",
             "1 disagreement, first ['game_of 4903']"),
        )
        for table, old, new, wrong in changes:
            with self.subTest(table=table):
                self.assertEqual(module.count(old), 1, old)
                self.assertEqual(
                    self.refused(tool.check_round_trip, fixture, text,
                                 module.replace(old, new), NOW.blocks),
                    f"the composed item_registry.py does not reproduce the "
                    f"games' answers: {wrong}")
        self.assertEqual(
            self.refused(tool.check_round_trip, fixture,
                         text.replace('"minecraft:stick": 16',
                                      '"minecraft:stick": 8'),
                         module, NOW.blocks),
            "the composed fixture does not read back as the games' answers")
        self.assertIn("does not run", self.refused(
            tool.check_round_trip, fixture, text, module + "\n)\n",
            NOW.blocks))

    def test_the_newest_older_game_is_named_for_an_id_only_older_games_have(self):
        oldest = item_game(OLD, current=False)._replace(
            game="26.1", data_version=4700,
            components={**OLD.components, "minecraft:map_color": "persistent"})
        fixture = ItemFixture("26.3", 5023, (oldest, item_game(OLD, current=False),
                                             item_game(NOW, current=True)))
        module = tool.compose_module(fixture)
        tool.check_round_trip(fixture, tool.compose_fixture(fixture), module,
                              NOW.blocks)
        found = tool.run_module(module)
        self.assertEqual(found.VERSIONS, (4700, 4903, 5023))
        self.assertEqual(found.last_held("component", "minecraft:map_color"),
                         4700)
        self.assertEqual(found.last_held("component",
                                         "minecraft:swing_animation"), 4903)
        self.assertIsNone(found.last_held("component", "minecraft:lore"))
        self.assertEqual(found.game_of(4700), "26.1")

    def test_the_provenance_counts_what_the_tables_hold(self):
        """Pins this library's own sentence, whose every count is read off
        the tables."""
        self.assertEqual(
            tool.provenance(two_games()),
            "Written by tools/generate_item_registry.py from Minecraft 26.3 "
            "(DataVersion 5023), and from Minecraft 26.2 (DataVersion 4903) "
            "for what that game lacks of it: 6 items a stack can hold (3 "
            "stack to 64, 1 to 16, 2 to 1), 3 entity types (1 never saved), "
            "2 block entity types and 4 data components (1 never saved); 3 "
            "blocks make no item or one of another name. Regenerate rather "
            "than edit.")

    def test_the_composed_module_is_a_leaf_and_says_no_barred_word(self):
        """The word scan reads the generated module whole and the
        architecture holds it a leaf, so the composer is held to both
        before any run writes one."""
        module = tool.compose_module(two_games())
        imports = set()
        for node in ast.walk(ast.parse(module)):
            if isinstance(node, ast.ImportFrom):
                imports.add(node.module)
            elif isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
        self.assertEqual(imports, {"__future__"})
        self.assertEqual(scan_source(module, path="item_registry.py"), [])
        self.assertEqual(tool.changed_tables(module, module), [],
                         "every name the module binds, bound once")


class FixtureReadTests(TemporaryTests):
    """``fixtures/items.py`` over what the composer writes: the reader and
    the composer held to each other, both this library's own, and every
    refusal of what the reader could only half read."""

    def test_the_composed_fixture_reads_back_as_it_was(self):
        fixture = two_games()
        text = tool.compose_fixture(fixture)
        read = parse_item_fixture(text)
        self.assertEqual(read, fixture)
        self.assertIsNone(read.games[0].block_items)
        self.assertIsInstance(read.games[-1].items, MappingProxyType)
        self.assertEqual(tool.compose_fixture(read), text)
        document = json.loads(text)
        self.assertEqual(list(document), ["format", "generator", "game",
                                          "data_version", "games", "26.2",
                                          "26.3"])
        self.assertEqual(list(document["26.3"]), [
            "data_version", "item_default", "items", "entities",
            "block_entities", "components", "block_items"])
        self.assertNotIn("block_items", document["26.2"])

    def test_the_file_is_read_each_call_and_parsed_once_a_content(self):
        path = os.path.join(self.work, "items.json")
        write_text(path, tool.compose_fixture(two_games()))
        first = item_fixture(path)
        self.assertIs(item_fixture(path), first)
        with self.assertRaises(TypeError):
            first.games[-1].items["minecraft:stick"] = 1
        write_text(path, tool.compose_fixture(ItemFixture(
            "26.3", 5023, (item_game(NOW, current=True),))))
        self.assertEqual(len(item_fixture(path).games), 1,
                         "a file rewritten at the same path is read anew")

    def test_what_it_could_only_half_read_is_refused_naming_the_key(self):
        text = tool.compose_fixture(two_games())

        def changed(change):
            document = json.loads(text)
            change(document)
            return json.dumps(document, indent=1)

        def section(name, key, value):
            return lambda document: document[name].__setitem__(key, value)

        def item(name, value):
            return lambda document: document["26.3"]["items"].__setitem__(
                name, value)

        cases = [
            (lambda d: d.__setitem__("format", 2), "'format' is 2"),
            (lambda d: d.__setitem__("format", True), "'format' is true"),
            (lambda d: d.pop("generator"), "has no 'generator'"),
            (lambda d: d.__setitem__("extra", {}), "'extra'"),
            (lambda d: d.__setitem__("games", ["26.3", "26.2"]),
             "'games' lists"),
            (lambda d: d.__setitem__("game", "26.2"),
             "'games' ends with '26.3'"),
            (section("26.2", "data_version", 6000), "not strictly ascending"),
            (lambda d: d.__setitem__("data_version", 5000),
             "'data_version' is 5000"),
            (item("minecraft:stick", "64"), "26.3.items['minecraft:stick']"),
            (item("minecraft:stick", True), "26.3.items['minecraft:stick']"),
            (item("minecraft:stick", 0), "26.3.items['minecraft:stick']"),
            (item("minecraft:stick", 100), "26.3.items['minecraft:stick']"),
            (item("Minecraft:Stick", 64), "26.3.items key"),
            (lambda d: d["26.3"]["entities"].__setitem__("minecraft:pig",
                                                         "maybe"),
             "26.3.entities['minecraft:pig']"),
            (lambda d: d["26.2"]["components"].__setitem__("minecraft:lore",
                                                           "kept"),
             "26.2.components['minecraft:lore']"),
            (section("26.2", "block_items", {}), "26.2.block_items"),
            (lambda d: d["26.3"].pop("block_items"),
             "26.3.block_items is missing"),
            (section("26.3", "item_default", "minecraft:ghost"),
             "26.3.item_default"),
            (section("26.3", "notes", "x"), "26.3.notes"),
            (lambda d: d["26.3"]["block_entities"].append("minecraft:chest"),
             "26.3.block_entities lists an id twice"),
            (lambda d: d["26.3"]["block_items"].__setitem__(
                "minecraft:redstone_wire", "minecraft:ghost"),
             "26.3.block_items['minecraft:redstone_wire']"),
            (lambda d: d["26.3"]["block_items"].__setitem__(
                "minecraft:water", AIR),
             "26.3.block_items['minecraft:water']"),
            # An id the game could not read, wherever the fixture names one.
            (lambda d: d["26.3"]["entities"].__setitem__("Minecraft:Pig",
                                                         "saved"),
             '26.3.entities key is "Minecraft:Pig", which is no id'),
            (lambda d: d["26.2"]["components"].__setitem__("Minecraft:Lore",
                                                           "persistent"),
             '26.2.components key is "Minecraft:Lore", which is no id'),
            (lambda d: d["26.3"]["block_entities"].append("Minecraft:Chest"),
             '26.3.block_entities entry is "Minecraft:Chest", which is no id'),
            (lambda d: d["26.3"]["block_items"].__setitem__("Minecraft:Water",
                                                            None),
             '26.3.block_items key is "Minecraft:Water", which is no id'),
            (section("26.3", "item_default", "Minecraft:Air"),
             '26.3.item_default is "Minecraft:Air", which is no id'),
            # Two games at one DataVersion.
            (section("26.2", "data_version", 5023),
             "at DataVersions [5023, 5023], not strictly ascending"),
            (lambda d: d.__setitem__("game", 5), "'game' is no text"),
            (lambda d: d.__setitem__("generator", 1),
             "'generator' is no text"),
        ]
        for change, words in cases:
            with self.subTest(words=words):
                with self.assertRaises(ValueError) as caught:
                    parse_item_fixture(changed(change))
                self.assertIn(words, str(caught.exception))
        twice = text.replace('"format": 1,', '"format": 1,\n "format": 1,', 1)
        with self.assertRaises(ValueError) as caught:
            parse_item_fixture(twice)
        self.assertIn("holds the key 'format' twice", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            parse_item_fixture(text[:-10])
        self.assertIn("no JSON document", str(caught.exception))


class Patched(TemporaryTests):
    """``main`` and the same-game check with the module, the fixture and
    the block registry moved to a temporary directory, the installed games
    replaced by worlds in miniature, and any start of a JVM a failure."""

    WORLDS = {"26.3": NOW, "26.2": OLD}

    def setUp(self):
        super().setUp()
        self.module = os.path.join(self.work, "item_registry.py")
        self.fixture = os.path.join(self.work, "items.json")
        self.blocks = os.path.join(self.work, "block_registry.py")
        write_text(self.blocks, block_registry_text("26.3", NOW.blocks))
        for name, value in (("MODULE_OUT", self.module),
                            ("FIXTURE_ITEMS", self.fixture),
                            ("BLOCK_REGISTRY", self.blocks)):
            patcher = mock.patch.object(tool, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.writes = []
        write_all = tool.write_all

        def recorded(outputs):
            outputs = list(outputs)
            self.writes.append([path for path, _ in outputs])
            return write_all(outputs)

        for name, value in (
                ("game_classpath", self.classpath),
                ("run_generator", self.generator),
                ("run_probe", self.probe),
                ("write_all", recorded)):
            patcher = mock.patch.object(tool, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(
            tool.subprocess, "run",
            side_effect=AssertionError("a test must start no JVM"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.extra = {}

    def world(self, game: str) -> World:
        return next(world for world in self.WORLDS.values()
                    if world.game == game)

    def classpath(self, version):
        world = self.WORLDS[version]
        return ([os.path.join(self.work, f"{version}.jar")],
                {"id": world.game, "world_version": world.data_version})

    def generator(self, game, classpath, work):
        return write_reports(self.world(game), work)

    def probe(self, game, classpath, work):
        return write_table(self.world(game), work,
                           extra=self.extra.get(game, ()))

    def main(self, *argv) -> tuple[int, str]:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = tool.main(list(argv))
        return code, printed.getvalue()

    def files(self) -> dict[str, bytes]:
        found = {}
        for name in sorted(os.listdir(self.work)):
            with open(os.path.join(self.work, name), "rb") as handle:
                found[name] = handle.read()
        return found

    def write_old(self, fixture: ItemFixture) -> tuple[str, str]:
        texts = tool.compose_fixture(fixture), tool.compose_module(fixture)
        write_text(self.fixture, texts[0])
        write_text(self.module, texts[1])
        return texts


class UnchangedTests(Patched):
    """Nothing written for the game the module was written from unless
    every old statement, fixture value and answer stands; the write itself,
    the fixture first and the module last, and nothing written on any
    refusal, or by ``--check``."""

    def test_the_same_game_keeps_every_statement(self):
        old_text, old_module = self.write_old(two_games())
        changed = two_games()
        changed = changed._replace(games=(changed.games[0], changed.games[1]
                                          ._replace(items={**NOW.items,
                                                           "minecraft:stick": 32})))
        found = self.refused(tool.check_unchanged, "26.3",
                             tool.compose_fixture(changed),
                             tool.compose_module(changed), NOW.blocks)
        self.assertTrue(found.startswith(
            "26.3 is the game the item registry was written from, and the "
            "composition changes what it must keep: _STACKS, "
            "fixtures/items.json 26.3.items, max_stack_size minecraft:stick"),
            found)
        grown = old_module + "\n#: A new table.\n_NEW: dict[str, int] = {}\n"
        self.assertTrue(tool.check_unchanged("26.3", old_text, grown,
                                             NOW.blocks),
                        "a table the old module never had may be added")
        redone = old_module.replace("the game has. GENERATED.",
                                    "the game has. GENERATED; edited.")
        self.assertNotEqual(redone, old_module)
        self.assertTrue(tool.check_unchanged("26.3", old_text, redone,
                                             NOW.blocks),
                        "the docstring is not held")

    def test_the_same_game_keeps_every_fixture_value(self):
        old_text, old_module = self.write_old(two_games())
        document = json.loads(old_text)
        document["26.2"]["items"]["minecraft:stick"] = 8
        self.assertEqual(
            self.refused(tool.check_unchanged, "26.3",
                         json.dumps(document, indent=1), old_module,
                         NOW.blocks),
            "26.3 is the game the item registry was written from, and the "
            "composition changes what it must keep: fixtures/items.json "
            "26.2.items")
        document = json.loads(old_text)
        document["26.2"]["data_version"] = True
        self.assertIn("fixtures/items.json 26.2.data_version", self.refused(
            tool.check_unchanged, "26.3", json.dumps(document), old_module,
            NOW.blocks))
        prefix = ("26.3 is the game the item registry was written from, and "
                  "the composition changes what it must keep: ")
        for what, change, kept in (
                ("a key dropped from a section",
                 lambda d: d["26.2"].pop("entities"),
                 "fixtures/items.json 26.2.entities"),
                ("a key dropped from the top",
                 lambda d: d.pop("generator"),
                 "fixtures/items.json generator"),
                # Equal in Python, another value in JSON.
                ("a stack size of 1 written true",
                 lambda d: d["26.2"]["items"].__setitem__(
                     "minecraft:iron_sword", True),
                 "fixtures/items.json 26.2.items")):
            with self.subTest(what):
                document = json.loads(old_text)
                change(document)
                self.assertEqual(
                    self.refused(tool.check_unchanged, "26.3",
                                 json.dumps(document, indent=1), old_module,
                                 NOW.blocks),
                    prefix + kept)
        document = json.loads(old_text)
        document["26.3"]["notes"] = "a key added"
        document["notes"] = "and another"
        self.assertTrue(tool.check_unchanged("26.3", json.dumps(document),
                                             old_module, NOW.blocks))
        os.remove(self.fixture)
        self.assertIn("fixtures/items.json, which is missing", self.refused(
            tool.check_unchanged, "26.3", old_text, old_module, NOW.blocks))

    def test_the_same_game_keeps_every_answer(self):
        old_text, old_module = self.write_old(two_games())
        mutated = old_module + "\n_STACKS['minecraft:stick'] = 16\n"
        self.assertEqual(tool.changed_tables(old_module, mutated), [],
                         "a subscript store binds no name, so the statements "
                         "alone let it through")
        self.assertEqual(
            self.refused(tool.check_unchanged, "26.3", old_text, mutated,
                         NOW.blocks),
            "26.3 is the game the item registry was written from, and the "
            "composition changes what it must keep: max_stack_size "
            "minecraft:stick, max_stack_size minecraft:stick at 5023")
        # Every other table the answers come from, changed in place, and a
        # constant changed through the module's namespace: none binds a
        # name, and each is named by the one answer it moves.
        for statement, answer in (
                ("_ITEM_OF['minecraft:redstone_wire'] = 'minecraft:stick'",
                 "item_of minecraft:redstone_wire"),
                ("_LACKS[4903]['entity'] = frozenset()",
                 "lacks entity at 4903"),
                ("_LAST_HELD['component']['minecraft:swing_animation'] = 1",
                 "last_held component minecraft:swing_animation"),
                ("_GAMES[4903] = '26.1'", "game_of 4903"),
                ("globals()['GAME_VERSION'] = '26.4'", "GAME_VERSION")):
            with self.subTest(statement=statement):
                mutated = f"{old_module}\n{statement}\n"
                self.assertEqual(tool.changed_tables(old_module, mutated), [])
                self.assertEqual(
                    self.refused(tool.check_unchanged, "26.3", old_text,
                                 mutated, NOW.blocks),
                    "26.3 is the game the item registry was written from, "
                    "and the composition changes what it must keep: "
                    + answer)
        self.assertTrue(tool.check_unchanged("26.3", old_text, old_module,
                                             NOW.blocks))

    def test_another_game_rewrites_the_tables(self):
        self.write_old(ItemFixture("26.2", 4903,
                                   (item_game(OLD, current=True),)))
        fixture = two_games()
        self.assertFalse(tool.check_unchanged(
            "26.3", tool.compose_fixture(fixture), tool.compose_module(fixture),
            NOW.blocks))

    def test_a_missing_module_is_refused_where_the_fixture_names_the_game(self):
        fixture = two_games()
        texts = tool.compose_fixture(fixture), tool.compose_module(fixture)
        self.assertFalse(tool.check_unchanged("26.3", *texts, NOW.blocks),
                         "a first run holds nothing")
        write_text(self.fixture, texts[0])
        self.assertEqual(
            self.refused(tool.check_unchanged, "26.3", *texts, NOW.blocks),
            "item_registry.py is missing, and fixtures/items.json names 26.3: "
            "the tables were written from 26.3 and cannot be held to what "
            "they keep (restore item_registry.py, as git show "
            "HEAD:heaton_voxel/craft/item_registry.py has it)")
        write_text(self.module, texts[1].replace('GAME_VERSION = "26.3"\n', ""))
        self.assertTrue(self.refused(
            tool.check_unchanged, "26.3", *texts, NOW.blocks).startswith(
            "item_registry.py is without its GAME_VERSION line, and "
            "fixtures/items.json names 26.3"))
        self.assertFalse(tool.check_unchanged("26.4", *texts, NOW.blocks),
                         "the fixture names another game")

    def test_other_versions_for_the_same_game_are_refused_before_the_game_runs(self):
        self.write_old(two_games())
        with mock.patch.object(tool, "read_run",
                               side_effect=AssertionError("the game ran")):
            found = self.refused(tool.main, ["--version", "26.3"])
        self.assertEqual(
            found,
            "item_registry.py was written from 26.3 at DataVersions 4903 and "
            "5023, and this run asks 5023: for one game the versions read "
            "stay as written (to read it at others, remove fixtures/items.json "
            "and heaton_voxel/craft/item_registry.py first, and say why in the "
            "commit); nothing written")

    def test_main_writes_the_module_last(self):
        """``main`` writes what the composer makes of what the runs of the
        miniature said -- the composer's own text, which ComposeTests hold
        to the answers -- the fixture first and the module last."""
        code, printed = self.main("--version", "26.3", "--also", "26.2")
        self.assertEqual(code, 0, printed)
        self.assertEqual(self.writes, [[self.fixture, self.module]])
        expected = two_games()
        files = self.files()
        self.assertSameText(files["items.json"].decode("utf-8"),
                            tool.compose_fixture(expected), "fixture")
        self.assertSameText(files["item_registry.py"].decode("utf-8"),
                            tool.compose_module(expected), "module")
        self.assertIn("no tables written before", printed)
        self.assertTrue(printed.startswith(
            "26.3 (DataVersion 5023): 7 items, minecraft:air the default (3 to "
            "64, 1 to 16, 2 to 1); 3 entity types (1 never saved)"), printed)

    def test_a_second_run_writes_nothing(self):
        self.main("--version", "26.3", "--also", "26.2")
        before = self.files()
        code, printed = self.main("--version", "26.3", "--also", "26.2")
        self.assertEqual(code, 0)
        self.assertEqual(self.writes, [[self.fixture, self.module]],
                         "the second run wrote nothing")
        self.assertIn("every old statement, key and answer kept", printed)
        self.assertTrue(printed.endswith(
            "every file already as composed: nothing written\n"), printed)
        self.assertEqual(self.files(), before)

    def test_main_writes_nothing_on_a_refusal(self):
        before = self.files()
        self.extra["26.2"] = ["entity\tminecraft:zombie"]
        found = self.refused(tool.main, ["--version", "26.3", "--also", "26.2"])
        self.assertTrue(found.startswith("26.2 registry probe line "), found)
        self.assertTrue(found.endswith("; nothing written"), found)
        self.assertEqual((self.writes, self.files()), ([], before))
        del self.extra["26.2"]
        # The same game, and a composition that changes what it must keep.
        changed = two_games()
        changed = changed._replace(games=(changed.games[0]._replace(
            items={**OLD.items, "minecraft:stick": 8}), changed.games[1]))
        self.write_old(changed)
        before = self.files()
        found = self.refused(tool.main, ["--version", "26.3", "--also", "26.2"])
        self.assertTrue(found.startswith(
            "26.3 is the game the item registry was written from"), found)
        self.assertTrue(found.endswith("; nothing written"), found)
        self.assertEqual((self.writes, self.files()), ([], before))

    def test_check_writes_nothing(self):
        before = self.files()
        code, printed = self.main("--version", "26.3", "--also", "26.2",
                                  "--check")
        self.assertEqual(code, 1)
        self.assertIn("would change", printed)
        self.assertIn("items.json", printed)
        self.assertIn("item_registry.py", printed)
        self.assertEqual((self.writes, self.files()), ([], before))
        self.main("--version", "26.3", "--also", "26.2")
        code, printed = self.main("--version", "26.3", "--also", "26.2",
                                  "--check")
        self.assertEqual(code, 0, printed)
        self.assertTrue(printed.endswith("every file already as composed\n"),
                        printed)
        # A module whose docstring alone was edited keeps every statement
        # and answer, so the check runs, and names the one file it differs
        # from.
        with open(self.module, encoding="utf-8", newline="") as handle:
            module = handle.read()
        edited = module.replace("the game has. GENERATED.",
                                "the game has. GENERATED; edited.")
        self.assertNotEqual(edited, module)
        write_text(self.module, edited)
        before = self.files()
        code, printed = self.main("--version", "26.3", "--also", "26.2",
                                  "--check")
        self.assertEqual(code, 1)
        last = printed.strip().split("\n")[-1]
        self.assertIn("item_registry.py", last)
        self.assertNotIn("items.json", last)
        self.assertEqual(len(self.writes), 1, "only the first run wrote")
        self.assertEqual(self.files(), before)


class MainTests(Patched):
    """The refusals made before the game runs."""

    def test_help_exits_0(self):
        with self.assertRaises(SystemExit) as caught:
            self.main("--help")
        self.assertEqual(caught.exception.code, 0)

    def test_an_also_game_no_older_than_version_is_refused(self):
        with mock.patch.object(tool, "read_run",
                               side_effect=AssertionError("the game ran")):
            self.assertEqual(
                self.refused(tool.main, ["--version", "26.3", "--also",
                                         "26.3"]),
                "--also 26.3 is DataVersion 5023, not older than --version "
                "26.3 (DataVersion 5023): the registry is written from the "
                "newest game, with what older ones lack of it; nothing "
                "written")
            self.assertEqual(
                self.refused(tool.main, ["--version", "26.3", "--also", "26.2",
                                         "--also", "26.2"]),
                "--also 26.2 names 26.2 (DataVersion 4903) a second time: "
                "each game is read once; nothing written")

    def test_a_block_registry_from_another_game_is_refused(self):
        write_text(self.blocks, block_registry_text("26.2", OLD.blocks))
        with mock.patch.object(tool, "read_run",
                               side_effect=AssertionError("the game ran")):
            self.assertEqual(
                self.refused(tool.main, ["--version", "26.3"]),
                "block_registry.py was written from 26.2, and the item "
                "registry is written from the same game: run "
                "tools/probe_block_shapes.py --version 26.3 first; nothing "
                "written")

    def test_the_older_games_are_read_newest_first_after_the_current(self):
        oldest = OLD._replace(game="26.1", data_version=4700)
        self.WORLDS = {**self.WORLDS, "26.1": oldest}
        seen = []
        read_run = tool.read_run

        def recorded(game, data_version, classpath, *, block_ids=None):
            seen.append((game, block_ids is not None))
            return read_run(game, data_version, classpath,
                            block_ids=block_ids)

        with mock.patch.object(tool, "read_run", recorded):
            code, printed = self.main("--version", "26.3", "--also", "26.1",
                                      "--also", "26.2")
        self.assertEqual(code, 0, printed)
        self.assertEqual(seen, [("26.3", True), ("26.2", False),
                                ("26.1", False)])
        self.assertEqual(item_fixture(self.fixture).games[0].game, "26.1")


# --------------------------------------------------------------------------
# The generated pair
# --------------------------------------------------------------------------

#: The four kinds of id, as the registry names them: this library's own
#: words, one for each of the game's registries it reads.
KINDS = ("item", "entity", "block_entity", "component")

#: The module the tool writes, read back as the bytes it wrote.
ITEM_REGISTRY = os.path.join(_ROOT, "heaton_voxel", "craft",
                             "item_registry.py")

#: A DataVersion a world the library reads may be at (the old-layout
#: fixture, ``fixtures/old_layout.json``, holds one), and no game the
#: registry was read at.
UNREAD = 4671

#: Stack sizes read off the 26.3 jar with javap, witnesses beside the
#: fixture, which the tool that wrote the module wrote too.
#: ``DataComponents.COMMON_ITEM_COMPONENTS`` gives every item a
#: ``max_stack_size`` of 64, which stone's registration in
#: ``Items.<clinit>`` leaves as it is; the ender pearl and the snowball are
#: registered ``stacksTo(16)``; and the iron sword through
#: ``ToolMaterial.applySwordProperties``, whose ``applyCommonProperties``
#: calls ``Item$Properties.durability``, which sets 1.
JAVAP_STACKS = {"minecraft:stone": 64, "minecraft:ender_pearl": 16,
                "minecraft:snowball": 16, "minecraft:iron_sword": 1}


def kinds_of(game: ItemGame) -> dict[str, frozenset[str]]:
    """Each kind's ids in ``game``, as the fixture holds them: every item
    its registry lists but its default, the empty stack's item, and every
    entity type, block entity type and data component."""
    return {"item": frozenset(game.items) - {game.item_default},
            "entity": frozenset(game.entities),
            "block_entity": frozenset(game.block_entities),
            "component": frozenset(game.components)}


def int_or_none(value) -> bool:
    """Whether ``value`` is None or an int, never a float or a bool: an
    equality alone takes ``64.0`` for ``64`` and ``True`` for ``1``, and
    the registry types each stack size and DataVersion it answers
    ``int``."""
    return value is None or type(value) is int


class RegistryTests(Assertions, unittest.TestCase):
    """The generated module held to ``fixtures/items.json`` answer by
    answer, and both files to what the tool composes from the fixture. The
    fixture is the games' answer as the tool vendored it, which every
    expectation here is read off; where a test pins a text of this
    library's own, it says so."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture = item_fixture(FIXTURE_ITEMS)
        cls.games = cls.fixture.games
        cls.current, cls.older = cls.games[-1], cls.games[:-1]
        cls.versions = tuple(game.data_version for game in cls.games)
        cls.kinds = {game.data_version: kinds_of(game) for game in cls.games}
        cls.now = cls.kinds[cls.current.data_version]
        # Versions no game was read at: UNREAD, the one before the oldest
        # game read, and the one after each game read that was not read
        # itself.
        cls.unread = tuple(sorted(
            {UNREAD, cls.versions[0] - 1,
             *(version + 1 for version in cls.versions)}
            - set(cls.versions)))

    def test_every_item_a_stack_can_hold_and_its_stack_size(self):
        """Every item the current game's registry lists but the empty
        stack's is one a stack can hold, and ``max_stack_size`` of every
        item any game read lists is, at each game read, that game's value,
        an int, None where that game lacks the item; with no version, the
        current game's; and None at a version no game was read at. An item
        only an older game has is no item of the registry's at any
        version: ``last_held`` speaks for it."""
        self.assertIsInstance(item_registry.ITEM_IDS, frozenset)
        self.assertSameIds(item_registry.ITEM_IDS, self.now["item"],
                           "ITEM_IDS")
        self.assertIsInstance(item_registry.ids("item"), frozenset)
        self.assertSameIds(item_registry.ids("item"), self.now["item"],
                           "ids('item')")
        wrong = []
        for item in sorted(set().union(*(game.items for game in self.games))):
            held = item in self.now["item"]
            expected = {None: self.current.items[item] if held else None}
            for game in self.games:
                expected[game.data_version] = (
                    game.items[item]
                    if held and item in self.kinds[game.data_version]["item"]
                    else None)
            expected.update(dict.fromkeys(self.unread))
            for version, size in expected.items():
                found = item_registry.max_stack_size(item, version)
                if found != size or not int_or_none(found):
                    wrong.append(f"{item} at {version}: {found!r}, not "
                                 f"{size!r}")
        self.assertNoFaults(wrong, "stack sizes that are not the games'")
        for item, size in JAVAP_STACKS.items():
            with self.subTest(item=item):
                self.assertEqual(item_registry.max_stack_size(item), size)

    def test_the_empty_stack_is_the_registry_default(self):
        """The item of an empty stack is the item registry's default, which
        the game's item codec refuses ("Item must not be minecraft:air",
        javap): every game read lists it, with a stack size, and the module
        names it as ``EMPTY_ITEM`` and in no table -- no stack holds it at
        any version, no older game lacks or last held it, and no block
        makes it."""
        empty = item_registry.EMPTY_ITEM
        for game in self.games:
            with self.subTest(game=game.game):
                self.assertEqual(game.item_default, empty)
                self.assertIn(empty, game.items, "the registry lists it")
        self.assertNotIn(empty, item_registry.ITEM_IDS)
        for version in (None, *self.versions, *self.unread):
            with self.subTest(version=version):
                self.assertIsNone(item_registry.max_stack_size(empty, version))
        for game in self.older:
            self.assertNotIn(empty,
                             item_registry.lacks(game.data_version, "item"))
        self.assertIsNone(item_registry.last_held("item", empty))
        self.assertNoFaults(
            sorted(block for block in block_registry.BLOCK_IDS
                   if item_registry.item_of(block) == empty),
            "blocks said to make the empty stack's item, for which None "
            "stands")

    def test_entities_block_entities_and_components_are_the_games(self):
        """Every entity type, block entity type and data component of the
        current game, each kind as ``ids`` answers it, and the entity types
        and components the game never saves, by their flags in the fixture
        (``EntityType.canSerialize``, ``DataComponentType.isTransient``)."""
        self.assertEqual(item_registry.KINDS, KINDS)
        for name, kind in (("ENTITY_IDS", "entity"),
                           ("BLOCK_ENTITY_IDS", "block_entity"),
                           ("COMPONENT_IDS", "component")):
            with self.subTest(kind=kind):
                found = getattr(item_registry, name)
                self.assertIsInstance(found, frozenset)
                self.assertSameIds(found, self.now[kind], name)
                self.assertIsInstance(item_registry.ids(kind), frozenset)
                self.assertSameIds(item_registry.ids(kind), self.now[kind],
                                   f"ids({kind!r})")
        for name, flags, never in (
                ("UNSAVED_ENTITIES", self.current.entities, "unsaved"),
                ("TRANSIENT_COMPONENTS", self.current.components,
                 "transient")):
            with self.subTest(subset=name):
                found = getattr(item_registry, name)
                self.assertIsInstance(found, frozenset)
                self.assertSameIds(found, {key for key, flag in flags.items()
                                           if flag == never}, name)
        # javap, 26.3: EntityTypes.<clinit> builds the player with
        # EntityType$Builder.noSave() and the pig without it.
        self.assertIn("minecraft:player", item_registry.UNSAVED_ENTITIES)
        self.assertNotIn("minecraft:pig", item_registry.UNSAVED_ENTITIES)
        self.assertIn("minecraft:pig", item_registry.ENTITY_IDS)
        with self.assertRaises(ValueError):
            item_registry.ids("block")

    def test_what_each_older_game_lacks(self):
        """For each older game read and each kind, the ids the current game
        has and that game has not, the empty stack's item in neither;
        ``frozenset()`` at the current game's DataVersion; None at a version
        no game was read at, so lacking nothing and never read never look
        alike; and a ValueError for a kind that is none of the four, at any
        version."""
        for game in self.older:
            theirs = self.kinds[game.data_version]
            for kind in KINDS:
                with self.subTest(game=game.game, kind=kind):
                    found = item_registry.lacks(game.data_version, kind)
                    self.assertIsInstance(found, frozenset)
                    self.assertSameIds(found, self.now[kind] - theirs[kind],
                                       f"lacks({game.data_version}, {kind!r})")
        for kind in KINDS:
            with self.subTest(kind=kind):
                found = item_registry.lacks(self.current.data_version, kind)
                self.assertIsInstance(found, frozenset)
                self.assertEqual(found, frozenset())
                for version in self.unread:
                    self.assertIsNone(item_registry.lacks(version, kind),
                                      version)
        for version in (*self.versions, *self.unread):
            with self.subTest(version=version):
                with self.assertRaises(ValueError):
                    item_registry.lacks(version, "block")

    def test_an_id_only_an_older_game_has_names_that_game(self):
        """``last_held`` of each kind gives every id an older game read has
        of that kind, and the current game has not, the newest such game's
        DataVersion, an int; and None for every other id any game read
        names: each the current game has of that kind, and each a game has
        of another kind alone."""
        expected = {kind: {} for kind in KINDS}
        for game in self.older:  # oldest first, so the newest is kept
            for kind, theirs in self.kinds[game.data_version].items():
                for name in theirs - self.now[kind]:
                    expected[kind][name] = game.data_version
        named = set().union(*(ids for kinds in self.kinds.values()
                              for ids in kinds.values()))
        wrong = []
        for kind in KINDS:
            for name in sorted(named):
                found = item_registry.last_held(kind, name)
                held = expected[kind].get(name)
                if found != held or not int_or_none(found):
                    wrong.append(f"{kind} {name}: {found!r}, not {held!r}")
        self.assertNoFaults(wrong, "last_held answers that are not the "
                                   "games'")
        with self.assertRaises(ValueError):
            item_registry.last_held("block", "minecraft:stone")

    def test_the_item_each_block_makes(self):
        """For every block the game has, the item the game makes of it
        (``Item.byBlock``): the fixture's block item where it names one,
        the item of the block's own name otherwise, and None where that is
        the empty stack's item; and every item named is one a stack can
        hold."""
        block_items = self.current.block_items
        wrong = []
        for block in sorted(block_registry.BLOCK_IDS):
            made = block_items.get(block, block)
            expected = None if made == self.current.item_default else made
            found = item_registry.item_of(block)
            if found != expected:
                wrong.append(f"{block}: {found}, not {expected}")
            elif found is not None and found not in item_registry.ITEM_IDS:
                wrong.append(f"{block}: {found}, which no stack holds")
        self.assertNoFaults(wrong, "blocks whose item is not the game's")
        # javap, 26.3: Items.REDSTONE is made by
        # createBlockItemWithCustomItemName(Blocks.REDSTONE_WIRE), and no
        # item of Items.<clinit> is made of Blocks.WATER.
        self.assertEqual(item_registry.item_of("minecraft:redstone_wire"),
                         "minecraft:redstone")
        self.assertIsNone(item_registry.item_of("minecraft:water"))

    def test_versions_and_games(self):
        """The game the tables were written from and every game read: the
        fixture's game and DataVersion; ``VERSIONS``, its games'
        DataVersions, strictly ascending and the current game's last;
        every DataVersion an int; ``game_of`` each game by its
        DataVersion; and None at a version no game was read at."""
        self.assertEqual(
            (item_registry.GAME_VERSION, item_registry.DATA_VERSION),
            (self.fixture.game, self.fixture.data_version))
        self.assertEqual(item_registry.VERSIONS, self.versions)
        for version in (item_registry.DATA_VERSION, *item_registry.VERSIONS):
            self.assertIs(type(version), int, repr(version))
        self.assertEqual(list(item_registry.VERSIONS),
                         sorted(set(item_registry.VERSIONS)))
        self.assertEqual(item_registry.VERSIONS[-1],
                         item_registry.DATA_VERSION)
        for game in self.games:
            self.assertEqual(item_registry.game_of(game.data_version),
                             game.game)
        for version in self.unread:
            self.assertIsNone(item_registry.game_of(version), version)

    def test_the_module_is_what_the_tool_writes_from_the_fixture(self):
        """Pins this library's own text, never the game's: the module is,
        byte for byte, what the tool composes from the fixture, so a hand
        edit to either file alone is found, and a run that read the same
        games would write the module again as it stands."""
        self.assertTrue(os.path.samefile(item_registry.__file__,
                                         ITEM_REGISTRY),
                        "the module read is the module imported")
        self.assertSameText(text_of(ITEM_REGISTRY),
                            tool.compose_module(self.fixture),
                            "item_registry.py")

    def test_the_fixture_is_in_the_tools_own_form(self):
        """Pins this library's own form of the fixture: its text is what
        the tool composes of what it holds, and the reader reads that text
        back as the same fixture, so a run that read the same games would
        write it again byte for byte."""
        composed = tool.compose_fixture(self.fixture)
        self.assertSameText(text_of(FIXTURE_ITEMS), composed, "items.json")
        self.assertEqual(parse_item_fixture(composed), self.fixture)


class OneGameTests(Assertions, unittest.TestCase):
    """The item registry and the block tables read off one game, and two
    tools' runs of it agreeing where they meet."""

    def test_the_item_and_block_registries_are_one_game(self):
        """The item registry, the block registry, the block facts and the
        default-state table, and the item and shape fixtures beside them,
        name one game at one DataVersion."""
        with open(FIXTURE_BLOCK_SHAPES, "rb") as handle:
            shapes = json.loads(handle.read().decode("utf-8"))
        items = item_fixture(FIXTURE_ITEMS)
        named = {
            "item_registry": (item_registry.GAME_VERSION,
                              item_registry.DATA_VERSION),
            "block_registry": (block_registry.GAME_VERSION,
                               block_registry.DATA_VERSION),
            "block_facts": (block_facts.GAME_VERSION,
                            block_facts.DATA_VERSION),
            "block_defaults": (block_defaults.GAME_VERSION,
                               block_defaults.DATA_VERSION),
            "fixtures/items.json": (items.game, items.data_version),
            "fixtures/block_shapes.json": (shapes["game"],
                                           shapes["data_version"]),
        }
        self.assertEqual(len(set(named.values())), 1, named)

    def test_every_block_the_item_registry_names_is_a_block_the_game_has(self):
        """Every block whose item the registry names is a block of the
        block registry's: held by the tool when it writes, and here after,
        should either registry be written again without the other."""
        block_items = item_fixture(FIXTURE_ITEMS).games[-1].block_items
        self.assertNoFaults(sorted(set(block_items)
                                   - block_registry.BLOCK_IDS),
                            "blocks named that the game does not have")

    def test_the_block_entity_types_are_the_ones_blocks_make(self):
        """The block entity types the item registry read off the game's
        registry are exactly the ones the shape probe found the game's
        blocks making: two runs of the game, by two tools, agreeing."""
        made = {found[0] for block in block_registry.BLOCK_IDS
                if (found := block_facts.block_entity_of(block)) is not None}
        self.assertSameIds(made, item_registry.BLOCK_ENTITY_IDS,
                           "block entity types the blocks make")


if __name__ == "__main__":
    unittest.main()
