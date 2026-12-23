"""Audit a client JAR's static block and item resource references.

Resolve textures on the model selected by a state or an item, after applying
its overrides. An abstract parent (a cube, for example) cannot supply its own
textures. Special items use code for their geometry but still name a base
model. This tests resource references, not pixel decoding or rendering.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from zipfile import ZipFile


def _id(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected a resource name")
    return value if ":" in value else "minecraft:" + value


def _resources(jar: ZipFile, kind: str, suffix: str = ".json") -> dict[str, str]:
    result = {}
    for path in jar.namelist():
        parts = path.split("/", 3)
        if (len(parts) == 4 and parts[0] == "assets" and parts[2] == kind
                and path.endswith(suffix)):
            result[parts[1] + ":" + parts[3][:-len(suffix)]] = path
    return result


def _read(jar: ZipFile, path: str) -> dict:
    obj = json.loads(jar.read(path))
    if not isinstance(obj, dict):
        raise ValueError("expected an object")
    return obj


def _block_models(state: dict) -> Iterator[str]:
    if state.get("variants"):
        options = state["variants"].values()
    elif state.get("multipart"):
        options = (part["apply"] for part in state["multipart"])
    else:
        raise ValueError("unrecognized blockstate format")
    for option in options:
        if not option:
            raise ValueError("empty model selection")
        for variant in option if isinstance(option, list) else [option]:
            yield _id(variant["model"])


def _item_models(node: dict) -> Iterator[str]:
    kind = node["type"].removeprefix("minecraft:")
    if kind == "model":
        yield _id(node["model"])
    elif kind == "special":
        yield _id(node["base"])
    elif kind in ("select", "range_dispatch"):
        for entry in node["cases" if kind == "select" else "entries"]:
            yield from _item_models(entry["model"])
        if "fallback" in node:
            yield from _item_models(node["fallback"])
    elif kind == "condition":
        for key in ("on_true", "on_false"):
            yield from _item_models(node[key])
    elif kind == "composite":
        for model in node["models"]:
            yield from _item_models(model)
    elif kind not in ("bundle/selected_item", "empty"):
        raise ValueError(f"unrecognized item model type {kind}")


def _sprites(source: dict, pngs: set[str]) -> Iterator[str]:
    kind = source["type"].removeprefix("minecraft:")
    if kind == "directory":
        root = source["source"] + "/"
        for texture in pngs:
            namespace, path = texture.split(":", 1)
            if path.startswith(root):
                yield namespace + ":" + source.get("prefix", "") + path[len(root):]
    elif kind == "single":
        if _id(source["resource"]) in pngs:
            yield _id(source.get("sprite", source["resource"]))
    elif kind == "paletted_permutations":
        # Older versions name the PNG directly. Newer ones put palettes
        # in textures/palettes/ and name them relative to that directory.
        def palette_exists(resource: str) -> bool:
            key = _id(resource)
            return key in pngs or key.replace(":", ":palettes/", 1) in pngs

        if palette_exists(source["palette_key"]):
            for texture in map(_id, source["textures"]):
                if texture in pngs:
                    for suffix, color in source["permutations"].items():
                        if palette_exists(color):
                            yield texture + source.get("separator", "_") + suffix
    elif kind == "unstitch":
        if _id(source["resource"]) in pngs:
            for region in source["regions"]:
                yield _id(region["sprite"])
    else:
        raise ValueError(f"unrecognized atlas source {kind}")


def _textures(chain: list[dict]) -> Iterator[str]:
    textures = {}
    elements: list[dict] = []
    for model in reversed(chain):
        for key, value in model.get("textures", {}).items():
            textures[key] = value["sprite"] if isinstance(value, dict) else value
        elements = model.get("elements", elements)
    # Like Unity's BlockModelSet, accept a face naming a variable with or
    # without a leading # (heavy_core uses the latter spelling).
    refs = {"#" + key for key in textures}
    for element in elements:
        for face in element["faces"].values():
            ref = face["texture"]
            refs.add("#" + ref if ref in textures else ref)
    for ref in sorted(refs):
        seen = set()
        while ref.startswith("#") and ref[1:] in textures and ref not in seen:
            seen.add(ref)
            ref = textures[ref[1:]]
        yield ref if ref.startswith("#") else _id(ref)


_INVALID = (ValueError, TypeError, KeyError, AttributeError, RecursionError)
_BUILTINS = {"minecraft:builtin/generated", "minecraft:builtin/entity"}


def audit_models(jar: Path, *, block_ids: Iterable[str] = (),
                 item_ids: Iterable[str] = ()) -> dict[str, list[str]]:
    """Return stable diagnostics for missing models, textures and bad definitions.

    Supplying the client's registry IDs also detects missing root definitions.
    Extra roots are legitimate, including item_frame's blockstate.
    """
    issues: dict[str, set[str]] = {"models": set(), "textures": set(), "definitions": set()}
    bad = issues["definitions"]
    with ZipFile(jar) as client:
        sprites = {"minecraft:missingno"}
        pngs = set(_resources(client, "textures", ".png"))
        atlases = _resources(client, "atlases")
        for atlas in ("minecraft:blocks", "minecraft:items"):
            if atlas not in atlases:
                continue
            path = atlases[atlas]
            try:
                sources = _read(client, path)["sources"]
                if not isinstance(sources, list):
                    raise ValueError("expected an atlas source list")
            except _INVALID as exc:
                bad.add(f"{path}: {exc}")
                continue
            for source in sources:
                try:
                    sprites.update(_sprites(source, pngs))
                except _INVALID as exc:
                    bad.add(f"{path}: {exc}")
        if not atlases:
            sprites.update(pngs)

        files = _resources(client, "models")
        roots = set()
        for folder, expected in (("blockstates", block_ids), ("items", item_ids)):
            entries = _resources(client, folder)
            if not entries:
                bad.add(f"No {folder} definitions")
            for name in set(map(_id, expected)).difference(entries):
                namespace, resource = name.split(":", 1)
                bad.add(f"Missing assets/{namespace}/{folder}/{resource}.json")
            for path in entries.values():
                try:
                    obj = _read(client, path)
                    names = (_block_models(obj) if folder == "blockstates"
                             else _item_models(obj["model"]))
                    for name in names:
                        if name not in files and name not in _BUILTINS:
                            issues["models"].add(f"{path} -> {name}")
                        else:
                            roots.add(name)
                except _INVALID as exc:
                    bad.add(f"{path}: {exc}")

        models: dict[str, dict] = {}

        def inheritance(name: str) -> list[dict] | None:
            chain = []
            seen = set()
            path = files.get(name, name)
            while name not in _BUILTINS:
                if name in seen:
                    issues["models"].add(f"{path} -> {name} (parent cycle)")
                    return None
                if name not in files:
                    issues["models"].add(f"{path} -> {name} (missing parent)")
                    return None
                path = files[name]
                try:
                    if name not in models:
                        models[name] = _read(client, path)
                    seen.add(name)
                    model = models[name]
                    chain.append(model)
                    if "parent" not in model:
                        break
                    name = _id(model["parent"])
                except _INVALID as exc:
                    bad.add(f"{path}: {exc}")
                    return None
            return chain

        for root in sorted(roots):
            chain = inheritance(root)
            if not chain:
                continue
            try:
                for ref in _textures(chain):
                    if ref not in sprites:
                        issues["textures"].add(f"{root} -> {ref}")
            except _INVALID as exc:
                bad.add(f"{files[root]}: {exc}")
    return {category: sorted(entries) for category, entries in issues.items()}
