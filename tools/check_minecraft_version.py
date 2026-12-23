#!/usr/bin/env python3
"""Compare an installed Minecraft Java client with Heaton Voxel's tested release.

Run from the library checkout. Uses the launcher's runtime and the game's own
data generator in a temporary directory. No saves or tables are modified.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import fixtures
from tools import generate_item_registry as items
from tools.generate_block_defaults import default_states, game_classpath
from tools.minecraft_models import audit_models
from tools.probe_block_shapes import HEIGHTMAP_TAGS, read_dimension_types, read_tags
from heaton_voxel import block_defaults, compatibility
from heaton_voxel.craft import biomes, block_registry, colors, item_registry

# Compare content independently of numeric registry order. The shared
# tags affect the editor's terrain calculations and map palette.
SHARED_TAGS = {"air", "stairs", "slabs", "walls", *HEIGHTMAP_TAGS}


def difference(before, after, *, values_only=False):
    """ID changes and before/after values for IDs that survived the update."""
    left, right = set(before), set(after)
    result = {}
    if not values_only:
        if right - left:
            result["added"] = sorted(right - left)
        if left - right:
            result["removed"] = sorted(left - right)
    if isinstance(before, dict):
        changed = {key: {"before": before[key], "after": after[key]}
                   for key in sorted(left & right) if before[key] != after[key]}
        if changed:
            result["changed"] = changed
    return result


def registry_versions():
    """Check the release names as well as their numeric stamps."""
    latest = compatibility.TESTED_RELEASES[-1]
    for table in (block_defaults, block_registry, item_registry):
        actual = (table.GAME_VERSION, table.DATA_VERSION)
        if actual != latest:
            raise ValueError(f"{table.__name__} targets {actual}, expected {latest}")
    versions = tuple((item_registry.game_of(v), v) for v in item_registry.VERSIONS)
    if versions != compatibility.TESTED_RELEASES:
        raise ValueError(f"Item registry releases {versions} disagree with TESTED_RELEASES")


def load_reports(directory, version):
    """Read the block and item reports of the same data generator run."""
    reports = items.read_reports(str(directory), version)
    registries = {}
    for kind, name in {"block": items.BLOCKS, **items.REGISTRIES}.items():
        entry = reports.registries.get(name)
        if not isinstance(entry, dict) or not isinstance(entry.get("entries"), dict) or not entry["entries"]:
            raise ValueError(f"No {name} entries in reports/registries.json")
        registries[kind] = set(entry["entries"])
    blocks = json.loads((Path(directory) / "reports/blocks.json").read_text(encoding="utf-8"))
    if set(blocks) != registries["block"]:
        raise ValueError("blocks.json and the block registry disagree")
    if set(reports.stacks) != registries["item"]:
        raise ValueError("Item components and the item registry disagree")
    empty = reports.registries[items.REGISTRIES["item"]].get("default")
    if empty not in registries["item"]:
        raise ValueError("The item registry has no valid default")
    registries["item"].remove(empty)
    return blocks, registries, reports.stacks, empty


def properties(blocks):
    return {name: {k: sorted(values) for k, values in (block.get("properties") or {}).items()}
            for name, block in blocks.items()}


def covered(info):
    """A reused stamp with an unfamiliar release ID is not a tested build."""
    return (info.get("stable") is True and info.get("series_id") == "main"
            and (info["id"], info["world_version"]) in compatibility.TESTED_RELEASES)


def compare(info, jar, directory):
    registry_versions()
    blocks, registry, stacks, empty = load_reports(directory, info["id"])
    defaults = default_states(blocks)
    old_blocks = block_registry.BLOCK_IDS
    old_props = {name: {k: sorted(values) for k, values in block_registry.properties_of(name).items()}
                 for name in old_blocks}
    rows = []

    def row(label, size, changes, action, scope="editor"):
        rows.append(dict(category=label, scope=scope, total=size, changes=changes,
                         action=action if changes else ""))

    row("Blocks", len(blocks), difference(old_blocks, blocks),
        "Regenerate block registries and review shapes, colors and placement")
    row("Block properties", len(blocks), difference(old_props, properties(blocks), values_only=True),
        "Review allowed states and regenerate block registries")
    row("Block defaults", len(defaults),
        difference({k: block_defaults.default_properties(k) for k in old_blocks},
                   {k: defaults.get(k, {}) for k in blocks}, values_only=True),
        "Review bare palette IDs and regenerate both default-state tables")
    for kind, label, action in (
        ("item", "Items", "Regenerate item registries and check item icons"),
        ("entity", "Entity types", "Check models, spawn choices and entity editing"),
        ("block_entity", "Block entity types", "Review containers and block entity renderers"),
        ("component", "Item components", "Review inventory codecs and component preservation"),
    ):
        row(label, len(registry[kind]), difference(item_registry.ids(kind), registry[kind]), action)
    row("Stack sizes", len(registry["item"]),
        difference({k: item_registry.max_stack_size(k) for k in item_registry.ITEM_IDS},
                   stacks, values_only=True), "Regenerate inventory stack limits")
    row("Empty item", 1, difference({"id": item_registry.EMPTY_ITEM}, {"id": empty}),
        "Review empty-slot handling")

    client = biomes.client_biomes(jar)
    row("Biomes", len(client), difference(set(colors.BIOME_COLORS), client),
        "Update the library's biome colors and regenerate the Unity palette")
    cold = {key for key, frozen in client.items() if frozen}
    row("Freezing biomes", len(cold), difference(biomes.FREEZING_BIOMES, cold),
        "Update freezing rules and the thaw warning")

    issues = audit_models(jar, block_ids=registry["block"], item_ids=registry["item"])
    row("Unresolved assets", None, {k: sorted(v) for k, v in issues.items() if v},
        "Review missing definitions, model parents and textures in the client")

    with zipfile.ZipFile(jar) as archive:
        # Tags used exclusively by construction should not hold up an editor
        # release. A missing or renamed tag is itself a reportable change.
        tags = fixtures.block_tags()
        for label, keys, scope, action in (
            ("Terrain and shape tags", SHARED_TAGS, "editor", "Review heightmaps, air and cut shapes"),
            ("Construction tags", set(tags) - SHARED_TAGS, "craft", "Review plant, terrain and machine rules"),
        ):
            changes = {}
            for key in sorted(keys):
                try:
                    found = read_tags(archive, [key], registry["block"])[key]
                except (SystemExit, ValueError, KeyError, TypeError) as exc:
                    changes[key] = {"unverified": str(exc)}
                else:
                    if found != tags[key]:
                        changes[key] = difference(tags[key], found)
            row(label, len(keys), {"changed": changes} if changes else {}, action, scope)
        try:
            rules = difference(fixtures.dimension_types(), read_dimension_types(archive))
        except (SystemExit, ValueError, KeyError, TypeError) as exc:
            rules = {"unverified": [str(exc)]}
        row("Monster spawn lighting", None, rules, "Review Python spawn and lighting analysis", "craft")

    tested = covered(info)
    latest = compatibility.TESTED_RELEASES[-1]
    current = tested and (info["id"], info["world_version"]) == latest
    return {
        "baseline": {"id": latest[0], "world_version": latest[1]},
        "client": {k: info.get(k) for k in ("id", "world_version", "series_id", "stable", "pack_version")},
        "checks": rows,
        "storage": {
            "chunks": "tested release, run Java save verification" if tested else "unverified, test a game-written save",
            "inventories": "tested release, run inventory regression tests" if tested else "unverified, test inventory round trips",
        },
        "matches_editor": current and not any(r["changes"] for r in rows if r["scope"] == "editor"),
    }


def inspect(version: str):
    if not re.fullmatch(r"[0-9][a-zA-Z0-9._+-]*", version):
        raise ValueError(f"Invalid client version {version!r}")
    cp, info = game_classpath(version)
    if info.get("id") != version or type(info.get("world_version")) is not int:
        raise ValueError(f"The installed JAR does not identify itself as Minecraft {version} with an integer DataVersion")
    with tempfile.TemporaryDirectory(prefix="voxel-report-") as work:
        output = items.run_generator(version, cp, work)
        return compare(info, Path(cp[0]), output)


def format_report(result):
    target, base = result["client"], result["baseline"]
    lines = [f"Minecraft Java {target['id']} ({target['world_version']}) compared with "
             f"Heaton Voxel {base['id']} ({base['world_version']})"]
    for scope, title in (("editor", "Unity and shared library"), ("craft", "Python construction only")):
        lines += ["", title]
        for row in result["checks"]:
            if row["scope"] != scope:
                continue
            changes = row["changes"]
            counts = ", ".join(f"{len(v)} {k}" for k, v in changes.items()) or "OK"
            size = "" if row["total"] is None else f" ({row['total']})"
            lines.append(f"  {row['category'] + size:<36} {counts}  {row['action']}".rstrip())
            for key, entries in changes.items():
                for name in list(entries)[:8]:
                    lines.append(f"    {key}  {name}")
                if len(entries) > 8:
                    lines.append(f"    ... {len(entries) - 8} more, use --json for details")
    lines += ["", "Save formats (not inferred from client assets)"]
    for key, status in result["storage"].items():
        lines.append(f"  {key.capitalize():<16} {status}")
    lines += ["", "Matches the current editor target." if result["matches_editor"]
              else "Review required before synchronizing the editor. The editing limit is unchanged."]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Installed Minecraft Java version ID")
    parser.add_argument("--json", action="store_true", help="Show all changed IDs and values as JSON")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless the editor matches its current target")
    args = parser.parse_args(argv)
    try:
        result = inspect(args.version)
    except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile, SystemExit) as exc:
        parser.exit(2, f"Cannot assess Minecraft {args.version}: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else format_report(result))
    return int(args.strict and not result["matches_editor"])


if __name__ == "__main__":
    sys.exit(main())
