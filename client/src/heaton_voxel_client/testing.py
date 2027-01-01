"""Deterministic, offline doubles for development against contract v1."""

from __future__ import annotations

import asyncio
import math
from collections import deque
from dataclasses import dataclass
from typing import Iterable

from .intents import ActionResult, Outcome, PlayerIntent
from .model import (
    Availability, BlockObservation, Cell, Chunk, Entity, Observation, Position, RegistryEntry, Section,
)
from .wire import MAX_PAYLOAD, Profile


@dataclass
class ManualClock:
    now_ms: int = 0

    def advance_to(self, at_ms: int) -> None:
        if at_ms < self.now_ms:
            raise ValueError("time went backward")
        self.now_ms = at_ms


class FakeTransport:
    """One finite script of byte fragments. Closing twice is safe."""

    def __init__(self, fragments: Iterable[bytes] = ()) -> None:
        self._incoming = deque(fragments)
        if not all(self._incoming):
            raise ValueError("empty fragment is reserved for EOF")
        self.sent: list[bytes] = []
        self.closed = False

    async def read(self, limit: int) -> bytes:
        if not 0 < limit <= MAX_PAYLOAD:
            raise ValueError("invalid read limit")
        if self.closed or not self._incoming:
            return b""
        data = self._incoming.popleft()
        if len(data) > limit:
            self._incoming.appendleft(data[limit:])
        return data[:limit]

    async def write(self, data: bytes) -> None:
        if self.closed:
            raise ConnectionError("closed")
        self.sent.append(data)

    async def close(self) -> None:
        self.closed = True
        self._incoming.clear()


class FakeAuth:
    def __init__(self, *, authorized: bool = True) -> None:
        self.authorized = authorized
        self.joins = 0

    async def profile(self) -> Profile:
        if not self.authorized:
            raise PermissionError("no test session")
        return Profile("00000000-0000-0000-0000-000000000000", "Synthetic")

    async def join(self, server_digest: str) -> None:
        await self.profile()
        self.joins += 1

    async def close(self) -> None:
        self.authorized = False


@dataclass(frozen=True)
class SyntheticWorld:
    observation: Observation
    cells: tuple[tuple[Cell, RegistryEntry], ...]

    def __post_init__(self) -> None:
        if len(dict(self.cells)) != len(self.cells):
            raise ValueError("duplicate cell")
        chunks = self.observation.chunks
        if len({(c.x, c.z) for c in chunks}) != len(chunks):
            raise ValueError("duplicate chunk")
        dim = self.observation.dimension
        for (x, y, z), _ in self.cells:
            chunk = self.chunk(dim.key, x // 16, z // 16)
            if not (dim.min_y <= y < dim.end_y and chunk.availability is Availability.KNOWN
                    and y // 16 in chunk.sections):
                raise ValueError("cell outside observed sections")

    def chunk(self, dimension: str, x: int, z: int) -> Chunk:
        if dimension == self.observation.dimension.key:
            for chunk in self.observation.chunks:
                if (chunk.x, chunk.z) == (x, z):
                    return chunk
        return Chunk(x, z, Availability.UNKNOWN)

    def section(self, dimension: str, x: int, y: int, z: int) -> Section:
        dim = self.observation.dimension
        if dimension != dim.key:
            return Section(Availability.UNKNOWN)
        if not dim.min_y // 16 <= y <= (dim.end_y - 1) // 16:
            return Section(Availability.OUT_OF_BOUNDS)
        chunk = self.chunk(dimension, x, z)
        if chunk.availability is Availability.UNLOADED:
            return Section(Availability.UNLOADED)
        if y not in chunk.sections:
            return Section(Availability.UNKNOWN)
        return Section(Availability.KNOWN, tuple(
            (pos, state) for pos, state in self.cells
            if (pos[0] // 16, pos[1] // 16, pos[2] // 16) == (x, y, z)
        ))

    def block(self, dimension: str, cell: Cell) -> BlockObservation:
        x, y, z = cell
        dim = self.observation.dimension
        if dimension != dim.key:
            return BlockObservation(Availability.UNKNOWN)
        if not dim.min_y <= y < dim.end_y:
            return BlockObservation(Availability.OUT_OF_BOUNDS)
        section = self.section(dimension, x // 16, y // 16, z // 16)
        if section.availability is not Availability.KNOWN:
            return BlockObservation(section.availability)
        for pos, block in section.cells:
            if cell == pos:
                return BlockObservation(Availability.KNOWN, block)
        return BlockObservation(Availability.UNKNOWN)

    def nearby(self, dimension: str, center: Position, radius: float) -> tuple[Entity, ...]:
        if not math.isfinite(radius) or radius < 0:
            raise ValueError("invalid radius")
        if dimension != self.observation.dimension.key:
            raise ValueError("unobserved dimension")
        return tuple(e for e in self.observation.entities if math.dist(center, e.position) <= radius)


@dataclass(frozen=True)
class Reply:
    at_ms: int
    result: ActionResult


class ScriptedActions:
    """One outstanding call. Only explicitly scripted evidence can confirm it."""

    def __init__(self, clock: ManualClock, replies: Iterable[Reply]) -> None:
        self.clock = clock
        self.requests: list[PlayerIntent] = []
        self._replies: dict[int, Reply] = {}
        self._canceled: set[int] = set()
        self._active: int | None = None
        for reply in replies:
            key = reply.result.action_id
            if key in self._replies:
                raise ValueError("duplicate reply")
            self._replies[key] = reply

    def cancel(self, action_id: int) -> None:
        self._canceled.add(action_id)

    async def submit(self, intent: PlayerIntent) -> ActionResult:
        if self._active is not None:
            raise RuntimeError("another request is pending")
        key = intent.action_id
        if any(r.action_id == key for r in self.requests):
            raise ValueError("action ID already used")
        self._active = key
        self.requests.append(intent)
        try:
            await asyncio.sleep(0)  # give a caller the chance to cancel without wall time
            if key in self._canceled:
                return ActionResult(key, Outcome.CANCELED)
            reply = self._replies.get(key)
            if (reply is None or reply.at_ms >= intent.deadline_ms
                    or self.clock.now_ms >= intent.deadline_ms):
                self.clock.advance_to(max(self.clock.now_ms, intent.deadline_ms))
                return ActionResult(key, Outcome.TIMED_OUT)
            self.clock.advance_to(reply.at_ms)
            revision = reply.result.confirmed_revision
            if revision is not None and revision <= intent.base_revision:
                raise ValueError("confirmation needs a newer server observation")
            return reply.result
        finally:
            self._active = None
