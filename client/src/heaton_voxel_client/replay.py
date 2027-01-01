"""Bounded input for P0 synthetic fixtures. No network framing or packet decoding."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from . import CONTRACT_VERSION
from .model import (
    Availability, Cell, Chunk, Dimension, Entity, InventoryView, ItemStack, Observation,
    Player, Position, RegistryEntry,
)
from .testing import ManualClock, SyntheticWorld
from .wire import TARGET, DecodedPacket, Direction, PacketEnvelope, State

MAX_FILE = 64 * 1024
MAX_EVENTS = 128
MAX_DEPTH = 8


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate key")
    return result


def _keys(value: Any, keys: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise ValueError("unexpected fixture fields")


def _int(value: Any, low: int = 0, high: int = 2**63 - 1) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError("invalid integer")
    return value


def _number(value: Any) -> float:
    if type(value) not in (int, float) or not -1e9 <= value <= 1e9:
        raise ValueError("invalid number")
    return float(value)


def _load(path: Path, keys: str) -> dict[str, Any]:
    with path.open("rb") as stream:
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("oversized fixture")
    # Bound nesting before the JSON decoder allocates containers.
    depth = 0
    quoted = escaped = False
    text = data.decode("utf-8")
    for char in text:
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise ValueError("excessive nesting")
        elif not quoted and char in "]}":
            depth -= 1
    obj: dict[str, Any] = json.loads(text, object_pairs_hook=_object)
    _keys(obj, "schema source " + keys)
    if _int(obj["schema"]) != CONTRACT_VERSION or obj["source"] != "synthetic":
        raise ValueError("unsupported fixture schema or provenance")
    return obj


@dataclass(frozen=True)
class Frame:
    envelope: PacketEnvelope
    expected: DecodedPacket  # independent oracle, never fed to a decoder


def load_replay(path: Path) -> tuple[Frame, ...]:
    doc = _load(path, "policy release protocol events")
    if (doc["policy"] != "protocol" or doc["release"] != TARGET.release
            or _int(doc["protocol"]) != TARGET.protocol):
        raise ValueError("unsupported replay policy, release or protocol")
    events = doc["events"]
    if not isinstance(events, list) or not 1 <= len(events) <= MAX_EVENTS:
        raise ValueError("invalid event count")
    frames: list[Frame] = []
    last_ms = 0
    for index, row in enumerate(events, 1):
        _keys(row, "sequence at_ms state direction id hex expected")
        if _int(row["sequence"]) != index:
            raise ValueError("sequence gap or duplicate")
        last_ms = _int(row["at_ms"], last_ms)
        raw = row["hex"]
        if not isinstance(raw, str) or not re.fullmatch(r"(?:[0-9a-f]{2}){0,8}", raw):
            raise ValueError("invalid or oversized status payload")
        envelope = PacketEnvelope(TARGET.protocol, State(row["state"]), Direction(row["direction"]),
                                  _int(row["id"]), bytes.fromhex(raw))
        spec = TARGET.describe(envelope)
        expected = row["expected"]
        _keys(expected, "name fields")
        if expected["name"] != spec.name:
            raise ValueError("packet name mismatch")
        fields = expected["fields"]
        _keys(fields, " ".join(name for name, _ in spec.fields))
        values = tuple((name, _int(fields[name], -(2**63))) for name, _ in spec.fields)
        frames.append(Frame(envelope, DecodedPacket(index, last_ms, spec.name, values)))
    return tuple(frames)


def replay(frames: tuple[Frame, ...], clock: ManualClock) -> Iterator[Frame]:
    for frame in frames:
        clock.advance_to(frame.expected.at_ms)
        yield frame


@dataclass(frozen=True)
class Course:
    world: SyntheticWorld
    collision_cases: tuple[tuple[Cell, str], ...]


def _array(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("expected a JSON array")
    return value


def _rows(values: Any) -> Iterator[list[Any]]:
    for row in _array(values):
        yield _array(row)


def _position(values: list[float]) -> Position:
    x, y, z = _array(values)
    return _number(x), _number(y), _number(z)


def _coord(value: int) -> int:
    return _int(value, -(2**31), 2**31 - 1)


def _course(d: dict[str, Any]) -> Course:
    low, high = _array(d["bounds"])
    dimension = Dimension(RegistryEntry(d["dimension"]).key, _coord(low), _coord(high))
    chunks = tuple(Chunk(_coord(x), _coord(z), Availability(kind), tuple(map(_coord, _array(sections))))
                   for x, z, kind, sections in _rows(d["chunks"]))
    entities = tuple(Entity(_int(i), _int(g), RegistryEntry(k), _position(pos))
                     for i, g, k, pos in _rows(d["entities"]))
    p = d["player"]
    _keys(p, "position yaw pitch health hunger on_ground")
    if type(p["on_ground"]) is not bool:
        raise ValueError("invalid ground flag")
    player = Player(_position(p["position"]), _number(p["yaw"]), _number(p["pitch"]),
                    _number(p["health"]), _int(p["hunger"], 0, 20), p["on_ground"])
    inv = d["inventory"]
    _keys(inv, "session container revision hotbar slots")
    slots: list[ItemStack | None] = []
    for stack in _array(inv["slots"]):
        if stack is None:
            slots.append(None)
        else:
            item, count = _array(stack)
            slots.append(ItemStack(RegistryEntry(item), _int(count, 1)))
    inventory = InventoryView(_int(inv["session"]), _int(inv["container"]),
                              _int(inv["revision"]), tuple(slots), _int(inv["hotbar"]))
    observation = Observation(1, 1, 0, dimension, 1, player, inventory, chunks, entities)
    cells = []
    for x, z, y, blocks in _rows(d["columns"]):
        if not isinstance(blocks, list):
            raise ValueError("invalid column")
        for offset, block in enumerate(blocks):
            cell = _coord(x), _coord(y) + offset, _coord(z)
            cells.append((cell, RegistryEntry("minecraft:" + block)))
    cases = []
    for case in _array(d["collision_cases"]):
        _keys(case, "feet expected")
        x, y, z = _array(case["feet"])
        if case["expected"] not in ("clear", "blocked", "hazard", "unknown"):
            raise ValueError("unknown collision result")
        cases.append(((_coord(x), _coord(y), _coord(z)), case["expected"]))
    if not cases or not cells:
        raise ValueError("empty course")
    return Course(SyntheticWorld(observation, tuple(cells)), tuple(cases))


def load_course(path: Path) -> Course:
    doc = _load(path, "dimension bounds chunks player inventory entities columns collision_cases")
    try:
        return _course(doc)
    except (AttributeError, KeyError, TypeError) as exc:
        raise ValueError("invalid course") from exc
