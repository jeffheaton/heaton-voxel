"""Boundaries for transport, session authentication and versioned logical packets."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

MAX_PAYLOAD = 1 << 20  # P0 resource policy, not a claim about the game's limit


class State(Enum):
    HANDSHAKE = "handshake"
    STATUS = "status"
    LOGIN = "login"
    CONFIGURATION = "configuration"
    PLAY = "play"


class Direction(Enum):
    SERVERBOUND = "serverbound"
    CLIENTBOUND = "clientbound"


@dataclass(frozen=True)
class PacketEnvelope:
    protocol: int
    state: State
    direction: Direction
    packet_id: int
    payload: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.packet_id) is not int or not 0 <= self.packet_id < 2**31:
            raise ValueError("invalid packet ID")
        if not isinstance(self.payload, bytes) or len(self.payload) > MAX_PAYLOAD:
            raise ValueError("invalid or oversized payload")


@dataclass(frozen=True)
class PacketSpec:
    state: State
    direction: Direction
    packet_id: int
    name: str
    fields: tuple[tuple[str, str], ...]
    size: int | None  # exact bytes if fixed


@dataclass(frozen=True)
class VersionSpec:
    release: str
    protocol: int
    packets: tuple[PacketSpec, ...]

    def describe(self, packet: PacketEnvelope) -> PacketSpec:
        if packet.protocol != self.protocol:
            raise ValueError(f"unsupported protocol {packet.protocol}, expected {self.protocol}")
        for spec in self.packets:
            if (packet.state, packet.direction, packet.packet_id) == (
                spec.state, spec.direction, spec.packet_id
            ):
                if spec.size is not None and len(packet.payload) != spec.size:
                    raise ValueError(f"{spec.name} requires {spec.size} bytes")
                return spec
        raise ValueError("unsupported packet for state and direction")


# Only the three independently probed fixture layouts. See docs/client/ADR-002.md.
TARGET = VersionSpec("26.4.1", 779, (
    PacketSpec(State.STATUS, Direction.SERVERBOUND, 0, "minecraft:status_request", (), 0),
    PacketSpec(State.STATUS, Direction.SERVERBOUND, 1, "minecraft:ping_request",
               (("time", "i64be"),), 8),
    PacketSpec(State.STATUS, Direction.CLIENTBOUND, 1, "minecraft:pong_response",
               (("time", "i64be"),), 8),
))


@dataclass(frozen=True)
class DecodedPacket:
    """Post-codec event. Fields may include immutable blobs such as section data."""

    sequence: int
    at_ms: int
    name: str
    fields: tuple[tuple[str, int | float | str | bytes | bool], ...] = field(repr=False)


class Transport(Protocol):
    """One reader. A short read is normal, empty bytes mean EOF. Write all or raise."""

    async def read(self, limit: int) -> bytes: ...
    async def write(self, data: bytes) -> None: ...
    async def close(self) -> None: ...


@dataclass(frozen=True)
class Profile:
    uuid: str = field(repr=False)
    name: str = field(repr=False)


class AuthProvider(Protocol):
    """Keep credentials inside the provider. Join uses the server digest, never a token."""

    async def profile(self) -> Profile: ...
    async def join(self, server_digest: str) -> None: ...
    async def close(self) -> None: ...
