#!/usr/bin/env python3
"""Ask the game what items, entity types, block entity types and data
components it has, and vendor the answer.

A container's stacks, a block entity and an entity are each saved under an
id, and the game reads an id it does not have as nothing: given a container
holding a stack of an item it lacks, it leaves that stack out and logs it.
So every such id the judged tier writes is held to the game's own
registries, and this is where they come from. For each game named it runs
two things, each in a temporary directory of its own, since the game writes
``logs/`` into its working directory:

* the game's own data generator (``net.minecraft.data.Main --reports``),
  whose ``reports/registries.json`` lists every built-in registry and whose
  ``reports/<namespace>/components/item/`` holds every item's default
  components, ``minecraft:max_stack_size`` among them -- how many of the
  item one stack holds when the stack says nothing else;
* a few lines of Java against the jar (``ItemRegistryProbe``, run as a
  single source file through the launcher's own runtime, a full JDK) for
  what no report says: which data components the game never saves
  (``DataComponentType.isTransient``), which entity types it never saves
  (``EntityType.canSerialize``) and the item each block makes
  (``Item.byBlock``), with every key of the five registries read besides, so
  that the two readings are held to each other id for id.

Each reading is refused rather than half read: a report missing, a stack
size the game could not give (a whole number 1 to 99), an item with no
default components file or such a file for no item, a default component
the run calls transient or does not know, a line the Java run does not
write, the report and the run disagreeing in any of the five registries, a
block making an item the item registry does not hold, and, for the game the
registry is written from, a block list other than ``block_registry.py``'s,
which must name the same game.

It writes ``fixtures/items.json``, every game's answers, and the generated
``heaton_voxel/craft/item_registry.py``, the run-time tables -- the newest
game's ids, stack sizes and block items, and what each older game lacks of
them. Both are composed in memory and held to the games' answers before
anything is written: the fixture must read back as the answers, and the
module, run, must give every one of them. When the module was last written
from the game being run -- its ``GAME_VERSION`` line says which, as
``tools/probe_block_shapes.py``'s modules say it -- nothing is written
unless every top-level statement of the module but its docstring comes out
verbatim, comments and all, in its order, with every name it binds bound
exactly once; every key the fixture holds, at its top and in each game's
section, comes out with an equal value, new keys only being added; and
every answer the old module gives, the new one gives too. So a later
version of this tool adds a fact as a new statement and a new key, and
every old one stands; and a run asking other DataVersions of the game the
module was written from is refused before the game runs. A module gone, or
without its ``GAME_VERSION`` line, while the fixture names the game being
run, is refused as well: the tables can no longer say what they keep.

Then each file is written whole to a temporary file beside its target and
renamed over it, the fixture first and the module last, whose
``GAME_VERSION`` line says which game the tables were written from; a file
already as composed is not written, and where both are, nothing is.

Usage::

    python tools/generate_item_registry.py --version 26.3 --also 26.2
    python tools/generate_item_registry.py --version 26.3 --also 26.2 --check

``--version`` is the game the registry is written from, which must be the
game ``block_registry.py`` was written from (after an update, run
``tools/probe_block_shapes.py`` first); each ``--also`` is an older game,
read for what it lacks. ``--check`` composes and compares with the files,
writing nothing: exit 0 where both are already as composed, 1 where either
would change. A refusal exits 1, naming its cause, and writes nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import types
from collections import Counter
from types import MappingProxyType
from typing import Mapping, NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from fixtures.items import (  # noqa: E402
    FIXTURE_ITEMS,
    ID,
    STACK_SIZES,
    ItemFixture,
    ItemGame,
    parse_item_fixture,
)
from generate_block_defaults import JRE, game_classpath  # noqa: E402
from probe_block_shapes import (  # noqa: E402
    changed_tables,
    fixture_game,
    write_all,
    written_from,
)

#: The generated run-time tables.
MODULE_OUT = os.path.join(REPO_ROOT, "heaton_voxel", "craft",
                          "item_registry.py")

#: The block registry, whose game the item registry must be written from
#: and whose blocks the run's must be.
BLOCK_REGISTRY = os.path.join(REPO_ROOT, "heaton_voxel", "craft",
                              "block_registry.py")

#: The fixture's ``generator``.
GENERATOR = "tools/generate_item_registry.py"

#: The four kinds of id, in the module's order, each with the registry it
#: is read from.
REGISTRIES = {
    "item": "minecraft:item",
    "entity": "minecraft:entity_type",
    "block_entity": "minecraft:block_entity_type",
    "component": "minecraft:data_component_type",
}
KINDS = tuple(REGISTRIES)

#: The block registry, the fifth the run is held to.
BLOCKS = "minecraft:block"

#: The default component a stack's size is read from.
MAX_STACK_SIZE = "minecraft:max_stack_size"

#: The lines the Java run writes: each kind's field count, and the flags it
#: takes where it has one.
PROBE_FIELDS = {"item": 2, "entity": 3, "block_entity": 2, "component": 3,
                "block": 3}
PROBE_FLAGS = {"entity": ("saved", "unsaved"),
               "component": ("persistent", "transient")}

#: How long either run of the game may take, in seconds: each takes about
#: three.
TIMEOUT = 600

#: The module's constants, in the order it binds them, and the functions
#: it answers by.
CONSTANTS = ("GAME_VERSION", "DATA_VERSION", "VERSIONS", "KINDS",
             "EMPTY_ITEM", "ITEM_IDS", "ENTITY_IDS", "UNSAVED_ENTITIES",
             "BLOCK_ENTITY_IDS", "COMPONENT_IDS", "TRANSIENT_COMPONENTS")
FUNCTIONS = ("ids", "max_stack_size", "lacks", "last_held", "item_of",
             "game_of")

PROBE = """\
// What no report of the data generator says, read from the bound registries
// with a bare bootstrap: which data components the game never saves, which
// entity types it never saves, and the item each block makes. One line a
// fact, written to the file named first; the registries' own keys besides,
// so the run is held to registries.json id for id.
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import net.minecraft.SharedConstants;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.item.Item;

public class ItemRegistryProbe {
    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        try (PrintWriter out = new PrintWriter(args[0], StandardCharsets.UTF_8)) {
            for (Identifier key : BuiltInRegistries.ITEM.keySet()) {
                out.println("item\\t" + key);
            }
            for (Identifier key : BuiltInRegistries.ENTITY_TYPE.keySet()) {
                boolean saved = BuiltInRegistries.ENTITY_TYPE.getValue(key).canSerialize();
                out.println("entity\\t" + key + "\\t" + (saved ? "saved" : "unsaved"));
            }
            for (Identifier key : BuiltInRegistries.BLOCK_ENTITY_TYPE.keySet()) {
                out.println("block_entity\\t" + key);
            }
            for (Identifier key : BuiltInRegistries.DATA_COMPONENT_TYPE.keySet()) {
                boolean kept = !BuiltInRegistries.DATA_COMPONENT_TYPE.getValue(key).isTransient();
                out.println("component\\t" + key + "\\t" + (kept ? "persistent" : "transient"));
            }
            for (Identifier key : BuiltInRegistries.BLOCK.keySet()) {
                Item item = Item.byBlock(BuiltInRegistries.BLOCK.getValue(key));
                out.println("block\\t" + key + "\\t" + BuiltInRegistries.ITEM.getKey(item));
            }
        }
    }
}
"""


# --------------------------------------------------------------------------
# Running the game
# --------------------------------------------------------------------------


class Game(NamedTuple):
    """An installed game named on the command line."""

    #: The version directory it was named by.
    version: str
    #: Its ``version.json`` id.
    game: str
    #: Its ``version.json`` ``world_version``.
    data_version: int
    #: Its jar and every library the launcher puts beside it.
    classpath: list


def _tail(output: bytes) -> str:
    return output.decode("utf-8", "replace")[-2000:]


def run_generator(game: str, classpath, work: str) -> str:
    """Run the game's data generator in ``work``, its reports under
    ``work/generated``, and return that directory."""
    out = os.path.join(work, "generated")
    command = [JRE, "-Xmx2G", "-cp", os.pathsep.join(classpath),
               "net.minecraft.data.Main", "--reports", "--output", out]
    try:
        done = subprocess.run(command, cwd=work, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"the {game} data generator did not finish in "
                         f"{TIMEOUT} s") from None
    if done.returncode != 0:
        raise SystemExit(f"the {game} data generator failed (exit "
                         f"{done.returncode}):\n{_tail(done.stdout)}")
    return out


def run_probe(game: str, classpath, work: str) -> str:
    """Run ``ItemRegistryProbe`` against the game in ``work`` and return the
    table it wrote."""
    source = os.path.join(work, "ItemRegistryProbe.java")
    with open(source, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(PROBE)
    table = os.path.join(work, "registry.tsv")
    command = [JRE, "-Xmx2G", "-cp", os.pathsep.join(classpath), source,
               table]
    failed = (f"the {game} item registry probe failed -- it needs a JDK, "
              f"which the launcher's runtime is:")
    try:
        done = subprocess.run(command, cwd=work, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"the {game} item registry probe did not finish in "
                         f"{TIMEOUT} s") from None
    if done.returncode != 0:
        raise SystemExit(f"{failed}\n{_tail(done.stdout)}")
    return table


# --------------------------------------------------------------------------
# Reading what the game wrote
# --------------------------------------------------------------------------


class Reports(NamedTuple):
    """What the data generator's reports say."""

    #: ``reports/registries.json``: every built-in registry,
    #: ``{registry: {"default"?, "protocol_id", "entries": {id: ...}}}``.
    registries: Mapping[str, object]
    #: Every item with a default components file, by its id, with the
    #: ``minecraft:max_stack_size`` it holds.
    stacks: Mapping[str, int]
    #: Every component key any item's defaults hold, with the first item,
    #: by id, whose defaults hold it.
    default_keys: Mapping[str, str]


class Probe(NamedTuple):
    """What ``ItemRegistryProbe`` read from the bound registries."""

    #: Every key of the item registry, its default among them.
    items: frozenset[str]
    #: Every entity type, ``"saved"`` or ``"unsaved"``.
    entities: Mapping[str, str]
    #: Every block entity type.
    block_entities: frozenset[str]
    #: Every data component type, ``"persistent"`` or ``"transient"``.
    components: Mapping[str, str]
    #: Every block, with the item the game makes of it.
    blocks: Mapping[str, str]


def _json(path: str, shown: str, game: str):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except ValueError as error:
        raise SystemExit(f"{game}: {shown} is no JSON document ({error})") \
            from None


def _plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def read_reports(directory: str, game: str) -> Reports:
    """The reports the data generator wrote under ``directory``: the
    registries, and every item's stack size read from its default
    components -- ``reports/<namespace>/components/item/<path>.json`` for the
    item ``<namespace>:<path>``, each a JSON object whose one key is
    ``components``, holding ``minecraft:max_stack_size``, a whole number 1 to
    99. Refuses what it cannot read whole."""
    reports = os.path.join(directory, "reports")
    path = os.path.join(reports, "registries.json")
    if not os.path.isfile(path):
        raise SystemExit(f"the {game} data generator wrote no "
                         f"reports/registries.json")
    registries = _json(path, "reports/registries.json", game)
    if not isinstance(registries, dict):
        raise SystemExit(f"{game}: reports/registries.json is no JSON object")
    if not os.path.isdir(os.path.join(reports, "minecraft", "components",
                                      "item")):
        raise SystemExit(f"the {game} data generator wrote no "
                         f"reports/minecraft/components/item/")
    defaults = {}
    for namespace in sorted(os.listdir(reports)):
        folder = os.path.join(reports, namespace, "components", "item")
        if not os.path.isdir(folder):
            continue
        for base, dirs, names in os.walk(folder):
            dirs.sort()
            for name in sorted(names):
                if not name.endswith(".json"):
                    continue
                file = os.path.join(base, name)
                relative = os.path.relpath(file, folder).replace(os.sep, "/")
                item = f"{namespace}:{relative[:-len('.json')]}"
                shown = (f"reports/{namespace}/components/item/"
                         f"{relative}")
                document = _json(file, shown, game)
                if not (isinstance(document, dict)
                        and list(document) == ["components"]
                        and isinstance(document["components"], dict)):
                    raise SystemExit(
                        f"{game}: {shown} is not a default components file: "
                        f"a JSON object whose one key, \"components\", holds "
                        f"an object")
                defaults[item] = document["components"]
    stacks, keys = {}, {}
    for item in sorted(defaults):
        components = defaults[item]
        if MAX_STACK_SIZE not in components:
            raise SystemExit(f"{game}: {item}'s default components hold no "
                             f"{MAX_STACK_SIZE}")
        size = components[MAX_STACK_SIZE]
        if type(size) is not int or size not in STACK_SIZES:
            raise SystemExit(
                f"{game}: {item}'s max_stack_size is {json.dumps(size)}, "
                f"which is no stack size the game gives (a whole number 1 "
                f"to 99)")
        stacks[item] = size
        for key in components:
            keys.setdefault(key, item)
    return Reports(MappingProxyType(registries), MappingProxyType(stacks),
                   MappingProxyType(dict(sorted(keys.items()))))


def read_probe(path: str, game: str) -> Probe:
    """The table ``ItemRegistryProbe`` wrote at ``path``, one fact a line:
    ``item``, ``entity`` (``saved`` or ``unsaved``), ``block_entity``,
    ``component`` (``persistent`` or ``transient``) and ``block`` (with the
    item it makes), each id one the game could read and none twice within
    its kind. Refuses what it cannot read whole."""
    if not os.path.isfile(path):
        raise SystemExit(f"the {game} item registry probe wrote no "
                         f"{os.path.basename(path)}")
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    if not lines:
        raise SystemExit(f"the {game} item registry probe wrote nothing")
    by_kind: dict[str, dict] = {kind: {} for kind in PROBE_FIELDS}
    for number, line in enumerate(lines, 1):
        where = f"{game} registry probe line {number}"
        fields = line.split("\t")
        kind = fields[0]
        if (PROBE_FIELDS.get(kind) != len(fields)
                or (kind in PROBE_FLAGS
                    and fields[2] not in PROBE_FLAGS[kind])):
            raise SystemExit(f"{where}: {line!r} is not a line the probe "
                             f"writes")
        named = [fields[1]] + ([fields[2]] if kind == "block" else [])
        for found in named:
            if not ID.fullmatch(found):
                raise SystemExit(f"{where}: {found!r} is no id the game can "
                                 f"read")
        table = by_kind[kind]
        if fields[1] in table:
            raise SystemExit(f"{where}: {kind} {fields[1]} a second time")
        table[fields[1]] = fields[2] if len(fields) == 3 else None
    return Probe(frozenset(by_kind["item"]),
                 MappingProxyType(by_kind["entity"]),
                 frozenset(by_kind["block_entity"]),
                 MappingProxyType(by_kind["component"]),
                 MappingProxyType(by_kind["block"]))


def read_game(game: str, data_version: int, reports: Reports, probe: Probe,
              *, block_ids=None) -> ItemGame:
    """One game's registries, the report and the run held to each other:
    the report's entries of each of the five registries the run's keys of
    it, the item registry's default one of its items, the default
    components files exactly the items, every key of every default a
    component the run lists as persistent, and every block's item an item.
    ``block_ids`` -- given for the game the registry is written from,
    ``block_registry.py``'s ``BLOCK_IDS`` -- must be the run's blocks, and
    that game's block items are filled; an older game's are None."""
    bound = {"item": probe.items, "entity": probe.entities,
             "block_entity": probe.block_entities,
             "component": probe.components, "block": probe.blocks}
    for kind, registry in (*REGISTRIES.items(), ("block", BLOCKS)):
        entry = reports.registries.get(registry)
        if not (isinstance(entry, dict)
                and isinstance(entry.get("entries"), dict)):
            raise SystemExit(f"{game}: reports/registries.json lists no "
                             f"{registry} entries")
        listed, keys = set(entry["entries"]), set(bound[kind])
        if listed != keys:
            raise SystemExit(
                f"{game} {registry}: the data generator lists {len(listed)} "
                f"ids, the bound registry {len(keys)}; only in the report: "
                f"{sorted(listed - keys)[:5]}, only bound: "
                f"{sorted(keys - listed)[:5]}")
    default = reports.registries[REGISTRIES["item"]].get("default")
    if not isinstance(default, str) or default not in probe.items:
        raise SystemExit(f"{game}: the item registry's default {default} is "
                         f"none of its items")
    without = sorted(probe.items - set(reports.stacks))
    if without:
        raise SystemExit(f"{game}: "
                         f"{_plural(len(without), 'item has', 'items have')} "
                         f"no default components file, first {without[:5]}")
    stray = sorted(set(reports.stacks) - probe.items)
    if stray:
        files = _plural(len(stray), "default components file names",
                        "default components files name")
        raise SystemExit(f"{game}: {files} no item: {stray[:5]}")
    for key, item in reports.default_keys.items():
        flag = probe.components.get(key)
        if flag != "persistent":
            listed_as = ("as transient" if flag == "transient"
                         else "as no component")
            raise SystemExit(f"{game}: {item}'s default components hold "
                             f"{key}, which the run lists {listed_as}")
    for block, item in sorted(probe.blocks.items()):
        if item not in probe.items:
            raise SystemExit(f"{game}: {block} makes {item}, which the item "
                             f"registry does not hold")
    block_items = None
    if block_ids is not None:
        bound_blocks, written = set(probe.blocks), set(block_ids)
        if bound_blocks != written:
            raise SystemExit(
                f"{game}: the bound block registry holds {len(bound_blocks)} "
                f"blocks and block_registry.py {len(written)}; only bound: "
                f"{sorted(bound_blocks - written)[:5]}, only in "
                f"block_registry.py: {sorted(written - bound_blocks)[:5]}")
        block_items = MappingProxyType({
            block: None if item == default else item
            for block, item in sorted(probe.blocks.items()) if item != block})
    return ItemGame(
        game, data_version, default,
        MappingProxyType(dict(sorted(reports.stacks.items()))),
        MappingProxyType(dict(sorted(probe.entities.items()))),
        frozenset(probe.block_entities),
        MappingProxyType(dict(sorted(probe.components.items()))),
        block_items)


def read_run(game: str, data_version: int, classpath, *, block_ids=None
             ) -> tuple[ItemGame, Mapping[str, str]]:
    """``(the game's registries, its blocks with the item each makes)``:
    both runs of the game in a fresh temporary directory, removed after,
    and what they wrote read and held to each other (:func:`read_game`)."""
    work = tempfile.mkdtemp(prefix="heaton-voxel-items-")
    try:
        generated = run_generator(game, classpath, work)
        table = run_probe(game, classpath, work)
        reports = read_reports(generated, game)
        probe = read_probe(table, game)
        return (read_game(game, data_version, reports, probe,
                          block_ids=block_ids), probe.blocks)
    finally:
        shutil.rmtree(work, ignore_errors=True)


# --------------------------------------------------------------------------
# Composing the fixture and the module
# --------------------------------------------------------------------------


def _ascending(fixture: ItemFixture) -> ItemFixture:
    """The fixture with its games by ascending DataVersion, as written."""
    return fixture._replace(games=tuple(
        sorted(fixture.games, key=lambda game: game.data_version)))


def compose_fixture(fixture: ItemFixture) -> str:
    """``fixtures/items.json``'s text: the keys at the top, then a section a
    game, oldest first, every mapping sorted by key and every list sorted,
    the block items in the current game's alone; UTF-8 text with LF line
    ends, one key or entry a line."""
    document = {"format": 1, "generator": GENERATOR, "game": fixture.game,
                "data_version": fixture.data_version,
                "games": [game.game for game in _ascending(fixture).games]}
    for game in _ascending(fixture).games:
        if game.game in document:
            raise ValueError(f"a game named {game.game!r} would overwrite "
                             f"the fixture's key")
        section = {
            "data_version": game.data_version,
            "item_default": game.item_default,
            "items": dict(sorted(game.items.items())),
            "entities": dict(sorted(game.entities.items())),
            "block_entities": sorted(game.block_entities),
            "components": dict(sorted(game.components.items())),
        }
        if game.block_items is not None:
            section["block_items"] = dict(sorted(game.block_items.items()))
        document[game.game] = section
    return json.dumps(document, indent=1, ensure_ascii=False) + "\n"


def _ids(game: ItemGame) -> dict[str, frozenset[str]]:
    """Each kind's ids in ``game``, the items less its default."""
    return {"item": frozenset(game.items) - {game.item_default},
            "entity": frozenset(game.entities),
            "block_entity": frozenset(game.block_entities),
            "component": frozenset(game.components)}


class Tables(NamedTuple):
    """What the module's tables hold, worked out of a fixture."""

    current: ItemGame
    older: tuple[ItemGame, ...]
    stacks: dict[str, int]
    ids: dict[str, frozenset[str]]
    unsaved: frozenset[str]
    transient: frozenset[str]
    block_items: Mapping[str, str | None]
    lacks: dict[int, dict[str, frozenset[str]]]
    last_held: dict[str, dict[str, int]]
    older_stacks: dict[int, dict[str, int]]


def tables(fixture: ItemFixture) -> Tables:
    """The module's tables for ``fixture``: the current game's stacks, ids
    and block items, and for each older game what it lacks of them (the
    current set less that game's, the empty stack's item left out of both)
    and the stack sizes it gives otherwise; and the ids only an older game
    has, each with the newest such game's DataVersion."""
    games = _ascending(fixture).games
    current, older = games[-1], games[:-1]
    if (current.game, current.data_version) != (fixture.game,
                                                fixture.data_version):
        raise ValueError(f"the newest game read is {current.game} "
                         f"(DataVersion {current.data_version}), not the "
                         f"fixture's {fixture.game} (DataVersion "
                         f"{fixture.data_version})")
    if current.block_items is None:
        raise ValueError(f"{current.game}: the current game's block items "
                         f"are missing")
    now = _ids(current)
    stacks = {item: current.items[item] for item in sorted(now["item"])}
    lacks, last_held, older_stacks = {}, {kind: {} for kind in KINDS}, {}
    for game in older:  # oldest first, so the newest that has an id wins
        theirs = _ids(game)
        lacks[game.data_version] = {kind: now[kind] - theirs[kind]
                                    for kind in KINDS}
        for kind in KINDS:
            for name in theirs[kind] - now[kind]:
                last_held[kind][name] = game.data_version
        older_stacks[game.data_version] = {
            item: game.items[item]
            for item in sorted(now["item"] & theirs["item"])
            if game.items[item] != stacks[item]}
    return Tables(
        current, older, stacks, now,
        frozenset(name for name, flag in current.entities.items()
                  if flag == "unsaved"),
        frozenset(name for name, flag in current.components.items()
                  if flag == "transient"),
        current.block_items, lacks,
        {kind: dict(sorted(held.items())) for kind, held in last_held.items()},
        older_stacks)


def _and(parts) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    parts = [str(part) for part in parts]
    if len(parts) < 2:
        return "".join(parts)
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def provenance(fixture: ItemFixture) -> str:
    """The sentence the module's docstring says where it came from in,
    every count read off the tables."""
    found = tables(fixture)
    current = found.current
    text = (f"Written by {GENERATOR} from Minecraft {current.game} "
            f"(DataVersion {current.data_version})")
    if found.older:
        named = _and(f"Minecraft {game.game} (DataVersion "
                     f"{game.data_version})" for game in found.older)
        lack = ("that game lacks" if len(found.older) == 1
                else "those games lack")
        text += f", and from {named} for what {lack} of it"
    sizes = sorted(Counter(found.stacks.values()).items(), reverse=True)
    stacking = ", ".join(f"{count} stack to {size}" if not at
                         else f"{count} to {size}"
                         for at, (size, count) in enumerate(sizes))
    return (f"{text}: {len(found.stacks)} items a stack can hold"
            + (f" ({stacking})" if stacking else "")
            + f", {len(current.entities)} entity types "
            f"({len(found.unsaved)} never saved), "
            f"{len(current.block_entities)} block entity types and "
            f"{len(current.components)} data components "
            f"({len(found.transient)} never saved); "
            f"{len(found.block_items)} blocks make no item or one of another "
            f"name. Regenerate rather than edit.")


#: The docstring's paragraph after the provenance, the same for every game.
_ABOUT = """\
The game does not refuse an id it does not have out loud: given a
container holding a stack of an item it lacks, it leaves the stack out and
logs it. These are the tables the item checks
(``heaton_voxel.craft.iteminfo``) refuse such an id by, each read from the
game's own registries: the ids of each kind, the entity types and data
components the game never saves, the stack size each item's default
components give it, the item each block makes, and what each older game
read lacks of them. :func:`max_stack_size` is an item's default, which a
stack's own ``max_stack_size`` component may change; ``EMPTY_ITEM``, the
item registry's default, is the item of an empty stack and in no table
here. The judged tier's; the lower tier writes whatever it is given, by
design."""

#: The module's functions, written verbatim after its tables. The same-game
#: check holds each one whole, docstring and all, so their words wait for
#: the next game the registry is written from, and one change is due then:
#: max_stack_size's "None for an id no stack of that game holds" reads as
#: promising an older game's size for an id only that game has, where the
#: body answers None, since no table keeps such a size. Say "None for an id
#: this game's stacks do not hold or that game lacks". The words stand true
#: of every id until an older game read has an item this game lacks (at
#: 26.3, the items of _LAST_HELD are empty).
_FUNCTIONS = '''\
#: Refuses a kind that is none of KINDS.
def _kind(kind: str) -> str:
    """``kind``, or a ValueError where it is none of ``KINDS``."""
    if kind not in _IDS:
        raise ValueError(f"a kind is one of {', '.join(KINDS)}, not {kind!r}")
    return kind


#: The ids of a kind.
def ids(kind: str) -> frozenset[str]:
    """The set of ``kind``, one of ``KINDS``; a ValueError for another
    kind."""
    return _IDS[_kind(kind)]


#: How many of an item one stack holds.
def max_stack_size(item: str, data_version: int | None = None) -> int | None:
    """How many of ``item`` one stack holds when the stack says nothing
    else -- its ``max_stack_size`` default component -- in the game of
    ``data_version``, this game when None. None for an id no stack of that
    game holds, ``EMPTY_ITEM`` among them, and for a DataVersion not in
    ``VERSIONS``."""
    if data_version is None or data_version == DATA_VERSION:
        return _STACKS.get(item)
    lacking = _LACKS.get(data_version)
    if lacking is None or item in lacking['item'] or item not in _STACKS:
        return None
    return _OLDER_STACKS[data_version].get(item, _STACKS[item])


#: What an older game lacks of a kind.
def lacks(data_version: int, kind: str) -> frozenset[str] | None:
    """The ids of ``kind`` this game has and the game of ``data_version``
    does not: ``frozenset()`` for ``DATA_VERSION``, and None for a
    DataVersion not in ``VERSIONS``, so "lacks nothing" and "never read"
    never look alike. A ValueError for a kind not in ``KINDS``."""
    _kind(kind)
    if data_version == DATA_VERSION:
        return frozenset()
    lacking = _LACKS.get(data_version)
    return None if lacking is None else lacking[kind]


#: The newest older game that has an id this game does not.
def last_held(kind: str, name: str) -> int | None:
    """The newest DataVersion read whose game has ``name`` among its
    ``kind`` while this game does not; None for an id this game has, and
    for one no game read had."""
    return _LAST_HELD[_kind(kind)].get(name)


#: The item the game makes of a block.
def item_of(block: str) -> str | None:
    """The item the game makes of ``block`` (``Item.byBlock``), for a
    block this game has: the item of the same name unless the table names
    another, and None for a block the game makes no item of, and for the
    block the empty stack's item is named for. For an id that is no block
    the answer means nothing."""
    if block in _ITEM_OF:
        return _ITEM_OF[block]
    return block if block in _STACKS else None


#: The game read at a DataVersion.
def game_of(data_version: int) -> str | None:
    """The game read at ``data_version``, by its ``version.json`` id; None
    for a DataVersion not in ``VERSIONS``."""
    return _GAMES.get(data_version)
'''


def _set_lines(head: str, names, indent: str = "") -> list[str]:
    """``head`` followed by a frozenset of ``names``, one a line."""
    if not names:
        return [f"{head}frozenset()"]
    inner = indent + "    "
    return ([f"{head}frozenset(("]
            + [f"{inner}{name!r}," for name in sorted(names)]
            + [f"{indent}))"])


def _dict_lines(head: str, entries: list[str], indent: str = "") -> list[str]:
    """``head`` followed by a dict of ``entries``, one a line, or ``{}``."""
    if not entries:
        return [f"{head}{{}}"]
    return [f"{head}{{", *entries, f"{indent}}}"]


def compose_module(fixture: ItemFixture) -> str:
    """``heaton_voxel/craft/item_registry.py``'s text, byte for byte the
    same for the same fixture: its docstring, then every statement with a
    ``#:`` comment saying what it is, each table sorted, ``repr`` quoting,
    one entry a line, the functions last, verbatim."""
    found = tables(fixture)
    current = found.current
    game = current.game
    if any(ch in game for ch in '"\\\n'):
        raise ValueError(f"{game!r} cannot stand in a GAME_VERSION line")
    versions = tuple(sorted({older.data_version for older in found.older}
                            | {current.data_version}))
    games = {older.data_version: older.game for older in found.older}
    games[current.data_version] = game
    lines = [
        '"""Every item, entity, block entity and data component the game '
        'has. GENERATED.',
        "",
        *textwrap.wrap(provenance(fixture), 76),
        "",
        *_ABOUT.split("\n"),
        '"""',
        "",
        "#: Annotations stay text, so the module imports nothing else: a "
        "leaf.",
        "from __future__ import annotations",
        "",
        "#: The game the tables were written from, by its version.json id:",
        "#: the line the generator's same-game check reads.",
        f'GAME_VERSION = "{game}"',
        "#: Its DataVersion, version.json's world_version.",
        f"DATA_VERSION = {current.data_version}",
        "#: Every DataVersion the registry was read at, ascending; the last "
        "is",
        "#: DATA_VERSION.",
        f"VERSIONS = {versions!r}",
        "#: The game read at each DataVersion, by its version.json id.",
        *_dict_lines("_GAMES: dict[int, str] = ",
                     [f"    {version}: {games[version]!r},"
                      for version in versions]),
        "#: The four kinds of id: the item, entity type, block entity type "
        "and",
        "#: data component type registries.",
        f"KINDS = {KINDS!r}",
        "#: The item registry's default: the item of an empty stack, which "
        "no",
        "#: slot holds, and so in no table here.",
        f"EMPTY_ITEM = {current.item_default!r}",
        "",
        "#: Every item a stack can hold, with how many of it one stack "
        "holds:",
        "#: the max_stack_size its default components give it.",
        *_dict_lines("_STACKS: dict[str, int] = ",
                     [f"    {item!r}: {size},"
                      for item, size in sorted(found.stacks.items())]),
        "#: Every item a stack can hold: the item registry less EMPTY_ITEM.",
        "ITEM_IDS = frozenset(_STACKS)",
        "",
        "#: Every entity type.",
        *_set_lines("ENTITY_IDS = ", found.ids["entity"]),
        "#: The entity types the game never saves in a chunk "
        "(EntityType.canSerialize).",
        *_set_lines("UNSAVED_ENTITIES = ", found.unsaved),
        "#: Every block entity type: the id a block entity is saved with.",
        *_set_lines("BLOCK_ENTITY_IDS = ", found.ids["block_entity"]),
        "#: Every data component type, the transient ones among them.",
        *_set_lines("COMPONENT_IDS = ", found.ids["component"]),
        "#: The data components the game never saves: transient, with no "
        "codec.",
        *_set_lines("TRANSIENT_COMPONENTS = ", found.transient),
        "",
        "#: Every block whose item is not the item of its own name "
        "(Item.byBlock),",
        "#: with that item, or None where the game makes no item of it.",
        *_dict_lines("_ITEM_OF: dict[str, str | None] = ",
                     [f"    {block!r}: {item!r},"
                      for block, item in sorted(found.block_items.items())]),
        "",
        "#: For each older game read, by DataVersion, the ids of each kind "
        "this",
        "#: game has and that game does not.",
    ]
    lacking = []
    for version in sorted(found.lacks):
        lacking.append(f"    {version}: {{")
        for kind in KINDS:
            lacking += _set_lines(f"        {kind!r}: ",
                                  found.lacks[version][kind], "        ")
            lacking[-1] += ","
        lacking.append("    },")
    lines += _dict_lines("_LACKS: dict[int, dict[str, frozenset[str]]] = ",
                         lacking)
    lines += [
        "#: For each kind, every id an older game read has and this game "
        "does not,",
        "#: with the newest such game's DataVersion.",
    ]
    held = []
    for kind in KINDS:
        held += _dict_lines(
            f"    {kind!r}: ",
            [f"        {name!r}: {version},"
             for name, version in sorted(found.last_held[kind].items())],
            "    ")
        held[-1] += ","
    lines += _dict_lines("_LAST_HELD: dict[str, dict[str, int]] = ", held)
    lines += [
        "#: For each older game read, by DataVersion, the stack sizes it "
        "gives",
        "#: otherwise than this game.",
    ]
    otherwise = []
    for version in sorted(found.older_stacks):
        otherwise += _dict_lines(
            f"    {version}: ",
            [f"        {item!r}: {size},"
             for item, size in sorted(found.older_stacks[version].items())],
            "    ")
        otherwise[-1] += ","
    lines += _dict_lines("_OLDER_STACKS: dict[int, dict[str, int]] = ",
                         otherwise)
    lines += [
        "",
        "#: Each kind's ids, as ids() answers them.",
        "_IDS: dict[str, frozenset[str]] = {",
        "    'item': ITEM_IDS,",
        "    'entity': ENTITY_IDS,",
        "    'block_entity': BLOCK_ENTITY_IDS,",
        "    'component': COMPONENT_IDS,",
        "}",
        "",
        "",
        *_FUNCTIONS.rstrip("\n").split("\n"),
    ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Holding the composition
# --------------------------------------------------------------------------


class Raised(NamedTuple):
    """An answer that is an exception, by its class's name."""

    error: str


def run_module(text: str, name: str = "item_registry") -> types.ModuleType:
    """The module ``text`` run in a fresh namespace of its own: the item
    registry imports nothing, so nothing else is run."""
    module = types.ModuleType(f"heaton_voxel._composed.{name}")
    exec(compile(text, f"<composed {name}>", "exec"), module.__dict__)
    return module


def ask(module, question: tuple):
    """What ``module`` answers to ``question``: a constant's value by its
    name alone, or a function's result for the arguments that follow its
    name; an exception is an answer too, :class:`Raised`."""
    name, *arguments = question
    try:
        found = getattr(module, name)
        return found(*arguments) if name in FUNCTIONS else found
    except Exception as error:  # an answer like any other
        return Raised(type(error).__name__)


def question_name(question: tuple) -> str:
    """A question as a refusal names it: ``max_stack_size minecraft:stick
    at 4903``, ``lacks entity at 4903``, ``item_of minecraft:water``."""
    name, *arguments = question
    if name == "max_stack_size":
        item, version = arguments
        return f"max_stack_size {item}" + (
            "" if version is None else f" at {version}")
    if name == "lacks":
        version, kind = arguments
        return f"lacks {kind} at {version}"
    return " ".join(str(part) for part in question)


def fixture_answers(fixture: ItemFixture, blocks) -> dict[tuple, object]:
    """Every answer the module composed from ``fixture`` must give, read
    off the fixture and the run's current ``blocks`` (each with the item it
    makes): the constants and each kind's ids; ``max_stack_size`` of every
    item of every game at every game read, with no version and at one not
    read; ``lacks`` of every game read and kind, and at a version not read;
    ``last_held`` of every id an older game has and the current one does
    not, and of every current id; ``item_of`` of every block; and
    ``game_of``."""
    found = tables(fixture)
    current = found.current
    games = (*found.older, current)
    versions = tuple(game.data_version for game in games)
    unread = versions[0] - 1
    now = found.ids
    answers: dict[tuple, object] = {
        ("GAME_VERSION",): fixture.game,
        ("DATA_VERSION",): fixture.data_version,
        ("VERSIONS",): versions,
        ("KINDS",): KINDS,
        ("EMPTY_ITEM",): current.item_default,
        ("ITEM_IDS",): now["item"],
        ("ENTITY_IDS",): now["entity"],
        ("UNSAVED_ENTITIES",): found.unsaved,
        ("BLOCK_ENTITY_IDS",): now["block_entity"],
        ("COMPONENT_IDS",): now["component"],
        ("TRANSIENT_COMPONENTS",): found.transient,
        ("ids", "block"): Raised("ValueError"),
        ("lacks", current.data_version, "block"): Raised("ValueError"),
        ("last_held", "block", current.item_default): Raised("ValueError"),
    }
    for kind in KINDS:
        answers[("ids", kind)] = now[kind]
    stackable = {game.data_version: _ids(game)["item"] for game in games}
    every = sorted(set().union(*(game.items for game in games)))
    for item in every:
        held = item in now["item"]
        answers[("max_stack_size", item, None)] = (
            current.items[item] if held else None)
        for game in games:
            answers[("max_stack_size", item, game.data_version)] = (
                game.items[item]
                if held and item in stackable[game.data_version] else None)
        answers[("max_stack_size", item, unread)] = None
    for game in games:
        theirs = _ids(game)
        for kind in KINDS:
            answers[("lacks", game.data_version, kind)] = (
                frozenset() if game is current else now[kind] - theirs[kind])
    for kind in KINDS:
        answers[("lacks", unread, kind)] = None
        for name in now[kind]:
            answers[("last_held", kind, name)] = None
    for game in found.older:  # oldest first, so the newest is kept
        for kind, theirs in _ids(game).items():
            for name in theirs - now[kind]:
                answers[("last_held", kind, name)] = game.data_version
    for block, item in blocks.items():
        answers[("item_of", block)] = (
            None if item == current.item_default else item)
    for game in games:
        answers[("game_of", game.data_version)] = game.game
    answers[("game_of", unread)] = None
    return answers


def check_round_trip(fixture: ItemFixture, fixture_text: str,
                     module_text: str, blocks) -> None:
    """Refuse a composition that does not give back what the games
    answered: the composed fixture must read back as ``fixture``, and the
    composed module, run, must give every answer of
    :func:`fixture_answers` -- since the tests would otherwise be holding
    the tables to something the game never said."""
    try:
        read = parse_item_fixture(fixture_text)
    except ValueError as error:
        raise SystemExit(f"the composed fixture does not read back as the "
                         f"games' answers: {error}") from None
    if read != _ascending(fixture):
        raise SystemExit("the composed fixture does not read back as the "
                         "games' answers")
    try:
        module = run_module(module_text)
    except Exception as error:  # the composed text is the fault
        raise SystemExit(f"the composed item_registry.py does not run: "
                         f"{type(error).__name__}: {error}") from None
    wrong = [question_name(question)
             for question, answer in fixture_answers(fixture, blocks).items()
             if ask(module, question) != answer]
    if wrong:
        count = _plural(len(wrong), "disagreement", "disagreements")
        raise SystemExit(f"the composed item_registry.py does not reproduce "
                         f"the games' answers: {count}, first {wrong[:5]}")


def module_answers(text: str, blocks) -> dict[tuple, object]:
    """Every answer the module ``text`` gives, to the questions it raises
    itself: its constants; ``ids`` of each of its kinds and of a kind it
    lacks; ``max_stack_size`` of each of its items and ``EMPTY_ITEM``, with
    no version, at each of its ``VERSIONS`` and at one it was not read at;
    ``lacks`` at each of those versions and kinds; ``last_held`` of every id
    an older game has and of every current one; ``item_of`` of every block
    of ``blocks`` and of its own table; and ``game_of``."""
    module = run_module(text)
    questions: list[tuple] = [(name,) for name in CONSTANTS]
    kinds = tuple(module.KINDS)
    questions += [("ids", kind) for kind in (*kinds, "block")]
    versions = tuple(module.VERSIONS)
    unread = min(versions) - 1
    items = sorted(set(module.ITEM_IDS) | {module.EMPTY_ITEM})
    questions += [("max_stack_size", item, version) for item in items
                  for version in (None, *versions, unread)]
    questions += [("lacks", version, kind) for version in (*versions, unread)
                  for kind in kinds]
    named = {(kind, name) for kind, held in module._LAST_HELD.items()
             for name in held}
    named |= {(kind, name) for kind in kinds for name in module.ids(kind)}
    questions += [("last_held", kind, name) for kind, name in sorted(named)]
    questions += [("item_of", block)
                  for block in sorted(set(blocks) | set(module._ITEM_OF))]
    questions += [("game_of", version) for version in (*versions, unread)]
    return {question: ask(module, question) for question in questions}


def _read(path: str) -> str | None:
    """A file's text, or None where there is no file."""
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def _canonical(value) -> str:
    """A JSON value as one text, so ``1`` and ``true`` are not equal."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def changed_values(old_text: str | None, new_text: str) -> list[str]:
    """Each key of the old fixture, at its top and in each game's section,
    the new one does not hold with an equal value, as ``fixtures/items.json
    26.2.items``: a key may be added, and none changed or dropped."""
    if old_text is None:
        return ["fixtures/items.json, which is missing"]
    try:
        old, new = json.loads(old_text), json.loads(new_text)
    except ValueError:
        return ["fixtures/items.json, which is no JSON document"]
    if not (isinstance(old, dict) and isinstance(new, dict)):
        return ["fixtures/items.json, which is no JSON object"]
    sections = old.get("games") if isinstance(old.get("games"), list) else []
    changed = []
    for key, value in old.items():
        if key in sections and isinstance(value, dict):
            theirs = new.get(key)
            theirs = theirs if isinstance(theirs, dict) else {}
            changed += [f"fixtures/items.json {key}.{inner}"
                        for inner, held in value.items()
                        if inner not in theirs
                        or _canonical(theirs[inner]) != _canonical(held)]
        elif key not in new or _canonical(new[key]) != _canonical(value):
            changed.append(f"fixtures/items.json {key}")
    return changed


def check_unchanged(game: str, fixture_text: str, module_text: str,
                    blocks) -> bool:
    """Refuse, when ``game`` is the one the module was last written from, a
    composition that does not keep what the old files hold: every
    top-level statement of the old module but its docstring, verbatim and
    in order, each name it binds bound once (``changed_tables``); every
    key of the old fixture with an equal value (:func:`changed_values`);
    and every answer of the old module (:func:`module_answers`). Returns
    whether the check ran.

    Which game the module was written from is its ``GAME_VERSION`` line,
    three cases, as in ``tools/probe_block_shapes.py``. It names ``game``:
    the check runs. It names another game: nothing is held, since a run for
    another game rewrites the tables, which is the point of it; and since
    the module is renamed over its target last, a write interrupted before
    it leaves the line naming the old game. The module is missing, or holds
    no such line: where the fixture's ``"game"`` names ``game``, the tables
    were written from this game and can no longer say what they keep, which
    is no reason to let them go unheld, so this refuses; otherwise it is a
    first run, and nothing is held."""
    old_module = _read(MODULE_OUT)
    old_fixture = _read(FIXTURE_ITEMS)
    found = written_from(old_module)
    if found is None:
        if fixture_game(old_fixture) == game:
            state = ("missing" if old_module is None
                     else "without its GAME_VERSION line")
            raise SystemExit(
                f"item_registry.py is {state}, and fixtures/items.json names "
                f"{game}: the tables were written from {game} and cannot be "
                f"held to what they keep (restore item_registry.py, as git "
                f"show HEAD:heaton_voxel/craft/item_registry.py has it)")
        return False
    if found != game:
        return False
    try:
        before = module_answers(old_module, blocks)
    except Exception as error:  # the old module is the fault
        raise SystemExit(
            f"item_registry.py was written from {game} and does not run, so "
            f"what it keeps cannot be held ({type(error).__name__}: "
            f"{error})") from None
    changed = list(changed_tables(old_module, module_text))
    changed += changed_values(old_fixture, fixture_text)
    after = run_module(module_text)
    moved = [question_name(question) for question, answer in before.items()
             if ask(after, question) != answer]
    changed += moved[:5]
    if len(moved) > 5:
        changed.append(_plural(len(moved) - 5, "more answer", "more answers"))
    if changed:
        raise SystemExit(f"{game} is the game the item registry was written "
                         f"from, and the composition changes what it must "
                         f"keep: {', '.join(changed)}")
    return True


# --------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------


def _shown(path: str) -> str:
    """``path`` from the repository's root, where it is under it."""
    try:
        relative = os.path.relpath(path, REPO_ROOT)
    except ValueError:  # another drive, on Windows
        return path
    return path if relative.startswith("..") else relative.replace(os.sep, "/")


def _games(args) -> list[Game]:
    """Every game named, the newest first: ``--version``, then each
    ``--also`` by descending DataVersion, refusing an ``--also`` that is no
    older than ``--version`` or names a game a second time."""
    named = []
    for version in (args.version, *args.also):
        classpath, info = game_classpath(version)
        named.append(Game(version, str(info["id"]), int(info["world_version"]),
                          classpath))
    newest, seen = named[0], {named[0].game, named[0].data_version}
    for older in named[1:]:
        if older.data_version >= newest.data_version:
            raise SystemExit(
                f"--also {older.version} is DataVersion {older.data_version}, "
                f"not older than --version {newest.version} (DataVersion "
                f"{newest.data_version}): the registry is written from the "
                f"newest game, with what older ones lack of it")
        if older.game in seen or older.data_version in seen:
            raise SystemExit(
                f"--also {older.version} names {older.game} (DataVersion "
                f"{older.data_version}) a second time: each game is read once")
        seen |= {older.game, older.data_version}
    return [newest, *sorted(named[1:], key=lambda game: -game.data_version)]


def _block_ids(game: Game) -> frozenset[str]:
    """``block_registry.py``'s ``BLOCK_IDS``, from its text, refusing a
    block registry written from another game than ``game``."""
    text = _read(BLOCK_REGISTRY)
    found = written_from(text)
    if found != game.game:
        written = ("is missing" if text is None
                   else "names no game it was written from" if found is None
                   else f"was written from {found}")
        raise SystemExit(
            f"block_registry.py {written}, and the item registry is written "
            f"from the same game: run tools/probe_block_shapes.py --version "
            f"{game.version} first")
    try:
        return frozenset(run_module(text, "block_registry").BLOCK_IDS)
    except Exception as error:  # the block registry is the fault
        raise SystemExit(f"block_registry.py gives no BLOCK_IDS "
                         f"({type(error).__name__}: {error})") from None


def _check_versions(game: Game, versions: tuple[int, ...]) -> None:
    """Refuse a run asking other DataVersions of the game the module was
    written from than the module was read at."""
    text = _read(MODULE_OUT)
    if written_from(text) != game.game:
        return
    try:
        held = tuple(run_module(text).VERSIONS)
    except Exception as error:  # the old module is the fault
        raise SystemExit(
            f"item_registry.py was written from {game.game} and does not "
            f"run, so the DataVersions it was read at cannot be held "
            f"({type(error).__name__}: {error})") from None
    if held != versions:
        raise SystemExit(
            f"item_registry.py was written from {game.game} at DataVersions "
            f"{_and(held)}, and this run asks {_and(versions)}: for one game "
            f"the versions read stay as written (to read it at others, "
            f"remove fixtures/items.json and heaton_voxel/craft/"
            f"item_registry.py first, and say why in the commit)")


def _summary(game: ItemGame, blocks: Mapping[str, str]) -> str:
    """One line of what was read of a game."""
    sizes = sorted(Counter(size for item, size in game.items.items()
                           if item != game.item_default).items(),
                   reverse=True)
    other = sum(1 for block, item in blocks.items()
                if item != block and item != game.item_default)
    none = sum(1 for block, item in blocks.items()
               if item != block and item == game.item_default)
    unsaved = sum(1 for flag in game.entities.values() if flag == "unsaved")
    transient = sum(1 for flag in game.components.values()
                    if flag == "transient")
    stacking = ", ".join(f"{count} to {size}" for size, count in sizes)
    return (f"{game.game} (DataVersion {game.data_version}): "
            f"{len(game.items)} items, {game.item_default} the default "
            f"({stacking}); {len(game.entities)} entity types ({unsaved} "
            f"never saved), {len(game.block_entities)} block entity types, "
            f"{len(game.components)} data components ({transient} never "
            f"saved); {len(blocks)} blocks, {other} making an item of another "
            f"name and {none} none")


def _compose(args):
    """Everything up to the write: the games named, the runs read, the
    texts composed and held. Raises SystemExit on any refusal."""
    games = _games(args)
    current = games[0]
    block_ids = _block_ids(current)
    versions = tuple(sorted(game.data_version for game in games))
    _check_versions(current, versions)
    read, lines = [], []
    for game in games:  # newest first
        found, blocks = read_run(
            game.game, game.data_version, game.classpath,
            block_ids=block_ids if game is current else None)
        read.append((found, blocks))
        lines.append(_summary(found, blocks))
    fixture = ItemFixture(current.game, current.data_version, tuple(
        sorted((found for found, _ in read),
               key=lambda found: found.data_version)))
    fixture_text = compose_fixture(fixture)
    module_text = compose_module(fixture)
    blocks = read[0][1]
    check_round_trip(fixture, fixture_text, module_text, blocks)
    unchanged = check_unchanged(current.game, fixture_text, module_text,
                                blocks)
    return current, fixture_text, module_text, lines, unchanged


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="the installed game the registry is written "
                             "from, e.g. 26.3")
    parser.add_argument("--also", action="append", default=[],
                        metavar="VERSION",
                        help="an installed older game, read for what it "
                             "lacks, e.g. 26.2; repeatable")
    parser.add_argument("--check", action="store_true",
                        help="compose and compare with the files, writing "
                             "nothing: exit 0 where both are already as "
                             "composed, 1 where either would change")
    return parser


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    previous = written_from(_read(MODULE_OUT))
    try:
        current, fixture_text, module_text, lines, unchanged = _compose(args)
    except SystemExit as refusal:
        if isinstance(refusal.code, str):
            raise SystemExit(f"{refusal.code}; nothing written") from None
        raise
    for line in lines:
        print(line)
    if unchanged:
        print(f"  {current.game} is the game the tables were written from: "
              f"every old statement, key and answer kept")
    elif previous is None:
        print("  no tables written before: nothing to hold them to")
    else:
        print(f"  tables rewritten for {current.game}, which they were not "
              f"written from")
    outputs = []
    for path, text in ((FIXTURE_ITEMS, fixture_text),
                       (MODULE_OUT, module_text)):
        try:
            with open(path, "rb") as handle:
                same = handle.read() == text.encode("utf-8")
        except FileNotFoundError:
            same = False
        if not same:
            outputs.append((path, text))
    if args.check:
        if not outputs:
            print("every file already as composed")
            return 0
        print(f"would change {_and(_shown(path) for path, _ in outputs)}; "
              f"nothing written")
        return 1
    if not outputs:
        print("every file already as composed: nothing written")
        return 0
    # The module last: its GAME_VERSION line says which game the tables
    # were written from (see check_unchanged).
    write_all(outputs)
    for path, text in outputs:
        print(f"  wrote {_shown(path)} ({len(text.encode('utf-8')):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
