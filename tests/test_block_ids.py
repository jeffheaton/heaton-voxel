"""Every id the library and its examples name is one the game has.

The game does not refuse a name it does not know. A chunk saved after the
rename that retired a name loads it as air, logs a line nobody reads, and
writes air back. ``minecraft:chain`` became ``minecraft:iron_chain`` at
DataVersion 4541, and ``Builder.hang_lamps`` kept writing the old name as
its default: every chain it hung in a 26.x chunk was gone the moment the
game loaded it, leaving the lantern under it with nothing to hang from.
Nothing raised, and every render drew the chain.

So every ``minecraft:`` id in ``heaton_voxel/`` and ``examples/`` is held
to ``fixtures/block_shapes.json``, which is the game's own block list. The
renames themselves are ``craft.blockinfo.RENAMED``, the one table of them,
which ``blockinfo.check_state`` refuses an old name by.

The game's other registries are held the same way. An id that is no block
-- an item, an entity type, a block entity type or a data component, the
four kinds of ``craft.item_registry.KINDS`` -- passes only in a file
:data:`NAMES_ITEMS` lists, as a kind listed for it, held to that kind's
registry or to an older game's the registry was read at
(``item_registry.last_held``); anywhere else it is a fault, as a misspelled
block is. A kind listed for a hand-written file that names no id of it is
stale, and so is a listed file that does not exist, since an entry
misspelled or left behind by a renamed module would otherwise excuse
nothing without a word. A file a tool writes from what the game answered
(:data:`GENERATED`) names what the game's answers name, so a kind listed
for one is never stale while the file stands. An id is read whole: a data component's
holds a ``/`` (``minecraft:painting/variant``), and the period that ends a
sentence is no part of one.
"""

from __future__ import annotations

import os
import posixpath
import re
import unittest

from fixtures import block_shapes
from heaton_voxel.craft import item_registry
from heaton_voxel.craft.biomes import (
    BIOME_COLORS,
    FREEZING_BIOMES,
    VILLAGER_KINDS,
)
from heaton_voxel.craft.blockinfo import RENAMED
from heaton_voxel.craft.contents import PROFESSIONS, profession_id
from heaton_voxel.world import END, NETHER, OVERWORLD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: An id read whole: ``/`` and ``.`` only between the segments of its path,
#: so a component's ``minecraft:painting/variant`` is one id and a
#: sentence's last period is not read into the id before it.
_ID = re.compile(r"minecraft:([a-z0-9_]+(?:[/.][a-z0-9_]+)*)")

#: A villager's professions, by id (``contents.profession_id`` of each of
#: ``contents.PROFESSIONS``, ``none`` among them): ids of no registry the
#: scan reads. A hand-written file joins one from its word, and spells
#: none whole; a generated file names what the game answered -- the halls'
#: verdicts print the profession a step asked for -- which
#: ``test_a_profession_id_is_spelled_in_generated_files_alone`` holds.
PROFESSION_IDS = frozenset(profession_id(word) for word in PROFESSIONS)

#: Ids in the code that name something other than a block: biomes,
#: villager types (``minecraft:snow`` is one as well as a block),
#: villager professions and dimensions.
NOT_BLOCKS = (set(BIOME_COLORS) | set(FREEZING_BIOMES) | set(VILLAGER_KINDS)
              | PROFESSION_IDS | {OVERWORLD, NETHER, END})
OTHER_IDS = {
    "minecraft:full": "a chunk status",
    "minecraft:biomes": "a chunk status",
    "minecraft:carvers": "a chunk status",
    "minecraft:freeze_top_layer": "a placed feature",
    "minecraft:vanilla": "a feature flag",
    # The game saves a chicken's and a cow's sound_variant, its default
    # this, in every one it makes, so the generated empty entities in
    # contents_facts.py carry it; no registry the scan reads holds it.
    "minecraft:classic": "a chicken's and a cow's sound variant",
}

#: Where each retired name (``RENAMED``) may still be named. Chunks saved
#: before the rename still hold it, so a table that *reads* blocks names it
#: beside the new one. Allowed only in the files listed; anywhere else an
#: old name is a write the game drops.
READS_OLD_NAMES = {
    # blockinfo holds the rename table itself, and reads an old name as the
    # block it became.
    "minecraft:chain": {"heaton_voxel/craft/blockinfo.py"},
    # The heightmap table too, since a chunk the game has not rewritten
    # still holds the old name, and no map counts short grass.
    "minecraft:grass": {"heaton_voxel/craft/blockinfo.py",
                        "heaton_voxel/heightmap_blocks.py",
                        "examples/castle.py"},
}

#: Where an id of the game's other registries may be named: each file with
#: the kinds of id it names (item_registry.KINDS). Such an id -- an item, an
#: entity type, a block entity type or a data component that is no block --
#: passes only in a file listed here, as a kind listed for it, held to that
#: kind's registry or to an older game's the registry was read at. Anywhere
#: else it is a fault, as a misspelled block is. A kind listed for a file
#: that names no id of it is stale, but for a generated file, and a listed
#: file that does not exist is stale whatever wrote it.
NAMES_ITEMS = {
    # The generated registry: every id of the four kinds.
    "heaton_voxel/craft/item_registry.py": frozenset(item_registry.KINDS),
    # The checks' own examples, in their docstring.
    "heaton_voxel/craft/iteminfo.py": frozenset({"item", "entity", "component"}),
    # The villager a Builder spawns.
    "heaton_voxel/craft/build/builder.py": frozenset({"entity"}),
    # The painting, whose recorded block a structure file's reader keeps.
    "heaton_voxel/schem/structure.py": frozenset({"entity"}),
    # The contents values: the block entities and entities that hold
    # things, the components a stack is read with, and the books a lectern
    # holds (a written and a writable book), which contents cannot take
    # from machines/stock.py, since it imports nothing of craft.build.
    "heaton_voxel/craft/contents.py": frozenset({"block_entity", "entity",
                                                 "component", "item"}),
    # The books a lectern holds and the components its pages are read
    # from, which the signal model's lectern reading counts (_BOOKS): it
    # cannot take them from contents.py, which imports it, nor from the
    # item registry, since SignalModelImportTests bars both from it.
    "heaton_voxel/craft/redstone.py": frozenset({"item", "component"}),
    # The generated contents table: what the game answered for each.
    "heaton_voxel/craft/contents_facts.py": frozenset({"block_entity",
                                                       "entity",
                                                       "component"}),
    # The item ids the machine rules, rigs and examples carry, and the
    # entity types they name -- RIDER, HEN, COW, SHEEP, BEE, the monsters
    # from ZOMBIE to ZOMBIE_HORSE, BAT, ARROW, EXPERIENCE_ORB, ITEM_ENTITY,
    # VILLAGER, IRON_GOLEM, ZOMBIFIED_PIGLIN -- whose spawn tags, pens,
    # spawners and catches are composed from the names, so no other file
    # spells one.
    "heaton_voxel/craft/build/machines/stock.py": frozenset({"item",
                                                             "entity"}),
    # The generated verdict table, which prints what the game's verdicts
    # say, a stack a container held among it.
    "heaton_voxel/craft/build/machines/proven.py": frozenset(item_registry.KINDS),
    # The lower tier's block details: the sign block entities a sign or a
    # hanging sign holds.
    "heaton_voxel/world/block_details.py": frozenset({"block_entity"}),
    # Its block extras: the items a decorated pot, a jukebox and a lectern
    # hold (a brick, the music discs, the books) and the bee a beehive's
    # occupant is.
    "heaton_voxel/world/block_extras.py": frozenset({"item", "entity"}),
    # Nested inventories: the bundle's contents component.
    "heaton_voxel/world/nested.py": frozenset({"component"}),
    # The player's inventory: the stack size component it reads a stack by.
    "heaton_voxel/world/inventory.py": frozenset({"component"}),
    # A mob's inventory: the saddle a mount wears.
    "heaton_voxel/world/entity_inventory.py": frozenset({"item"}),
}

#: Ids of the game's other registries that no game the item registry was
#: read at holds, named where the library reads or writes a save that old,
#: each with the files allowed it and why. Like :data:`READS_OLD_NAMES`,
#: but for an entity type the game retired: anywhere else it is a fault.
OLD_IDS = {
    # The one entity id every chest boat had before BoatSplitFix (DataVersion
    # 4067), which a save that old still holds.
    "minecraft:chest_boat": {"heaton_voxel/world/nested.py"},
}

#: Ids the generated verdict table prints that are no block and no id of
#: the registries above: the words harness H1's driver writes of a mob's
#: brain, a tag and an effect when a self-test's step fails. A failure text
#: is what the game answered, read off the frozen driver, so these pass in
#: that file alone, each by name and what it is.
VERDICT_WORDS = {
    "minecraft:nearest_hostile": "a brain memory",
    "minecraft:last_slept.value": "a brain memory, read at its value",
    "minecraft:raiders": "an entity tag, #minecraft:raiders",
    "minecraft:speed.amplifier": "a status effect, read at its amplifier",
    "minecraft:speed.duration": "a status effect, read at its duration",
}
VERDICT_TABLE = "heaton_voxel/craft/build/machines/proven.py"

#: The listed files a tool writes from what the game answered, never by
#: hand: a kind listed for one is never stale, since which ids it names is
#: the game's to say, and the next run may name none of a kind; the file
#: itself must stand, as every listed file must.
GENERATED = frozenset({
    "heaton_voxel/craft/item_registry.py",
    "heaton_voxel/craft/contents_facts.py",
    "heaton_voxel/craft/build/machines/proven.py",
})


def _kinds(name: str) -> frozenset[str]:
    """The kinds of id ``name`` is, by the registry: those whose ids hold
    it, and those an older game read held it among."""
    return frozenset(kind for kind in item_registry.KINDS
                     if name in item_registry.ids(kind)
                     or item_registry.last_held(kind, name) is not None)


def _listed(parts) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    parts = list(parts)
    if len(parts) < 2:
        return "".join(parts)
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def _sources():
    for top in ("heaton_voxel", "examples"):
        for directory, _, files in os.walk(os.path.join(ROOT, top)):
            for name in sorted(files):
                if name.endswith(".py"):
                    path = os.path.join(directory, name)
                    yield os.path.relpath(path, ROOT), path


def _named_ids():
    """``{id: {file: first line}}`` for every ``minecraft:`` id in the code."""
    found: dict[str, dict[str, int]] = {}
    for relative, path in _sources():
        with open(path, encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                for match in _ID.finditer(line):
                    where = found.setdefault(f"minecraft:{match.group(1)}", {})
                    where.setdefault(relative.replace(os.sep, "/"), number)
    return found


class BlockIdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = {name for name, _, _ in block_shapes()}
        cls.named = _named_ids()

    def _needs_allowance(self, name: str) -> bool:
        """Whether ``name`` passes only where a table lets it: no block, and
        no id the tables above name as something else."""
        return not (name in self.blocks or name in NOT_BLOCKS
                    or name in OTHER_IDS)

    def test_every_id_the_code_names_is_one_the_game_has(self):
        unknown = []
        for name, where in sorted(self.named.items()):
            if not self._needs_allowance(name):
                continue
            old = READS_OLD_NAMES.get(name, set()) | OLD_IDS.get(name, set())
            kinds = _kinds(name)
            for path, line in sorted(where.items()):
                if path in old or kinds & NAMES_ITEMS.get(path, frozenset()):
                    continue
                if path == VERDICT_TABLE and name in VERDICT_WORDS:
                    continue
                hint = ""
                if kinds:
                    which = _listed(kind for kind in item_registry.KINDS
                                    if kind in kinds)
                    hint = (f" ({which}: list the kind for the file in "
                            f"NAMES_ITEMS)" if path in NAMES_ITEMS else
                            f" ({which}: list the file in NAMES_ITEMS)")
                unknown.append(f"{path}:{line} {name}{hint}")
        self.assertEqual(unknown, [], "names the game does not have, or "
                                      "names of a kind their file is not "
                                      "listed for; a retired block name "
                                      "loads as air")

    def test_a_verdict_word_is_no_block_and_no_registry_id(self):
        """Each of :data:`VERDICT_WORDS` is a word of the verdict table's
        failure texts and nothing the scan could read otherwise: no block,
        no id of an item, entity, block entity or component, and named in
        no hand-written file, where it would pass unread."""
        for name in VERDICT_WORDS:
            with self.subTest(name=name):
                self.assertNotIn(name, self.blocks)
                self.assertEqual(_kinds(name), frozenset())
                self.assertTrue(self._needs_allowance(name))
                self.assertLessEqual(set(self.named.get(name, {})), {VERDICT_TABLE})

    def test_every_allowance_to_name_other_ids_still_excuses_one(self):
        used = set()
        for name, where in self.named.items():
            if self._needs_allowance(name):
                used.update((path, kind) for path in where
                            for kind in _kinds(name))
        stale = []
        for path, kinds in sorted(NAMES_ITEMS.items()):
            if not os.path.exists(os.path.join(ROOT, *path.split("/"))):
                stale.append(f"{path}: no such file")
                continue
            if path in GENERATED:
                continue
            stale.extend(f"{path} {kind}" for kind in sorted(kinds)
                         if (path, kind) not in used)
        self.assertEqual(stale, [], "a listed file that does not exist, or a "
                                    "kind listed for a hand-written file that "
                                    "names no id of it, is stale")

    def test_an_allowance_names_a_file_and_kinds_the_registry_has(self):
        for path, kinds in sorted(NAMES_ITEMS.items()):
            with self.subTest(path=path):
                self.assertIsInstance(kinds, frozenset)
                self.assertTrue(kinds, "an entry names at least one kind")
                self.assertLessEqual(kinds, frozenset(item_registry.KINDS))
                self.assertTrue(path.endswith(".py"), "the scan reads .py")
                self.assertIn(path.split("/")[0], ("heaton_voxel", "examples"),
                              "the scan reads heaton_voxel/ and examples/")
                self.assertEqual(posixpath.normpath(path), path,
                                 "a path as the scan spells it, / between "
                                 "its parts")
                self.assertNotIn("\\", path, "a path as the scan spells it")
                self.assertNotIn("..", path.split("/"))
        self.assertLessEqual(GENERATED, set(NAMES_ITEMS),
                             "a generated file is one an entry lists")

    def test_a_profession_id_is_spelled_in_generated_files_alone(self):
        """Each of the fourteen profession ids is no block and no id of the
        item, entity, block entity or component registries, and is named
        in no hand-written file: there it is joined from its word
        (``contents.profession_id``), so a misspelled profession is a
        refusal of the word, never an id the game reads as none. Only a
        file a tool writes from the game's answers may spell one."""
        self.assertEqual(len(PROFESSION_IDS), 14)
        for name in sorted(PROFESSION_IDS):
            with self.subTest(name=name):
                self.assertNotIn(name, self.blocks)
                self.assertEqual(_kinds(name), frozenset())
                self.assertLessEqual(set(self.named.get(name, {})), GENERATED)

    def test_a_profession_id_spelled_by_hand_is_found(self):
        """The scan reads a profession id whole wherever it is spelled, so
        the test above sees one written into a hand-written file."""
        line = f'profession = "{profession_id("librarian")}"'
        self.assertEqual([f"minecraft:{found}" for found in _ID.findall(line)],
                         [profession_id("librarian")])

    def test_no_other_id_listed_is_an_id_the_item_registry_holds(self):
        """The registries' ids are held kind by kind, in the files that name
        them: excusing one wholesale would let any file name it."""
        for name in sorted(OTHER_IDS):
            self.assertEqual(_kinds(name), frozenset(), name)

    def test_an_id_is_read_whole(self):
        self.assertEqual(
            _ID.findall("minecraft:painting/variant and minecraft:stone."),
            ["painting/variant", "stone"])
        self.assertEqual(_ID.findall("(minecraft:a.b/c_d, minecraft:e/)"),
                         ["a.b/c_d", "e"])

    def test_every_rename_has_its_allowances_and_no_more(self):
        self.assertEqual(sorted(READS_OLD_NAMES), sorted(RENAMED),
                         "one allowance list per rename blockinfo knows")

    def test_a_retired_name_is_read_beside_its_replacement(self):
        for old, (new, data_version) in RENAMED.items():
            self.assertIn(new, self.blocks, f"{new} must be the current name")
            self.assertNotIn(old, self.blocks, f"{old} is no longer retired")
            for path in sorted(READS_OLD_NAMES.get(old, ())):
                with self.subTest(old=old, path=path):
                    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
                        text = handle.read()
                    self.assertTrue(old in text,
                                    "a stale allowance excuses nothing")
                    self.assertTrue(new in text,
                                    f"a table that reads {old} (before "
                                    f"DataVersion {data_version}) must read "
                                    f"{new} too")

    def test_every_other_id_listed_is_still_named(self):
        stale = sorted(name for name in OTHER_IDS if name not in self.named)
        self.assertEqual(stale, [], "an exception that excuses nothing is stale")

    def test_a_retired_id_is_one_no_game_read_holds_and_is_still_named(self):
        """Each of :data:`OLD_IDS` is no block and no id of any game the
        item registry was read at -- once one is, its own allowance takes
        over -- and is named in exactly the files listed for it."""
        for name, paths in sorted(OLD_IDS.items()):
            with self.subTest(name=name):
                self.assertNotIn(name, self.blocks)
                self.assertEqual(_kinds(name), frozenset())
                self.assertEqual(set(self.named.get(name, {})), paths,
                                 "an allowance names where the id is named")


if __name__ == "__main__":
    unittest.main()
