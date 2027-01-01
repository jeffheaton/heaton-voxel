"""Immutable, dimension-scoped observations and the queries available to a player."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol

Cell = tuple[int, int, int]
Position = tuple[float, float, float]
Properties = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RegistryEntry:
    """Namespaced key and canonical properties in the current registry."""

    key: str
    properties: Properties = ()

    def __post_init__(self) -> None:
        if self.key.count(":") != 1 or not all(self.key.split(":")):
            raise ValueError("expected a namespaced key")
        if tuple(sorted(self.properties)) != self.properties or (
            len(dict(self.properties)) != len(self.properties)
        ):
            raise ValueError("properties must be unique and sorted")


class Availability(Enum):
    KNOWN = "known"
    UNKNOWN = "unknown"
    UNLOADED = "unloaded"
    OUT_OF_BOUNDS = "out_of_bounds"


@dataclass(frozen=True)
class BlockObservation:
    availability: Availability
    state: RegistryEntry | None = None

    def __post_init__(self) -> None:
        if (self.availability is Availability.KNOWN) != (self.state is not None):
            raise ValueError("only known blocks carry a state, including known air")


@dataclass(frozen=True)
class Dimension:
    key: str
    min_y: int
    end_y: int  # exclusive

    def __post_init__(self) -> None:
        if self.min_y >= self.end_y:
            raise ValueError("empty dimension")


@dataclass(frozen=True)
class Chunk:
    x: int
    z: int
    availability: Availability
    sections: tuple[int, ...] = ()  # observed section Y indices, possibly partial

    def __post_init__(self) -> None:
        if self.availability is Availability.OUT_OF_BOUNDS:
            raise ValueError("vertical bounds apply to cells")
        if self.sections and self.availability is not Availability.KNOWN:
            raise ValueError("unavailable chunk carries sections")
        if len(set(self.sections)) != len(self.sections):
            raise ValueError("duplicate section")


@dataclass(frozen=True)
class Section:
    """A sparse section. Omitted cells remain unknown even when the section is known."""

    availability: Availability
    cells: tuple[tuple[Cell, RegistryEntry], ...] = ()  # absolute coordinates


@dataclass(frozen=True)
class Entity:
    entity_id: int
    generation: int
    kind: RegistryEntry
    position: Position


@dataclass(frozen=True)
class Player:
    position: Position
    yaw: float
    pitch: float
    health: float
    hunger: int
    on_ground: bool


@dataclass(frozen=True)
class ItemStack:
    item: RegistryEntry
    count: int
    components: tuple[tuple[str, bytes], ...] = ()

    def __post_init__(self) -> None:
        if self.count <= 0:
            raise ValueError("use None for an empty slot")


@dataclass(frozen=True)
class InventoryView:
    session: int
    container: int
    revision: int
    slots: tuple[ItemStack | None, ...]  # index is the container slot ID
    hotbar: int
    pending: tuple[int, ...] = ()  # action IDs

    def __post_init__(self) -> None:
        if min(self.session, self.container, self.revision) < 0 or not 0 <= self.hotbar < 9:
            raise ValueError("invalid inventory identity or selection")


@dataclass(frozen=True)
class Observation:
    sequence: int
    revision: int
    tick: int | None
    dimension: Dimension
    registry_revision: int
    player: Player
    inventory: InventoryView
    chunks: tuple[Chunk, ...]
    entities: tuple[Entity, ...] = ()

    def __post_init__(self) -> None:
        dim = self.dimension
        for chunk in self.chunks:
            if any(not dim.min_y // 16 <= y <= (dim.end_y - 1) // 16 for y in chunk.sections):
                raise ValueError("section outside dimension")


class WorldView(Protocol):
    """One stable, server-confirmed snapshot. A dimension change publishes another view."""

    @property
    def observation(self) -> Observation: ...
    def chunk(self, dimension: str, x: int, z: int) -> Chunk: ...
    def section(self, dimension: str, x: int, y: int, z: int) -> Section: ...
    def block(self, dimension: str, cell: Cell) -> BlockObservation: ...
    def nearby(self, dimension: str, center: Position, radius: float) -> tuple[Entity, ...]: ...


@dataclass(frozen=True)
class TargetCell:
    cell: Cell
    state: RegistryEntry
    depends_on: tuple[Cell, ...] = ()
    alternatives: tuple[RegistryEntry, ...] = ()


@dataclass(frozen=True)
class Blueprint:
    """Data only. No executor or conversion from Craft in contract v1."""

    dimension: str
    bounds: tuple[Cell, Cell]
    targets: tuple[TargetCell, ...]
    protected: tuple[tuple[Cell, Cell], ...]
    materials: tuple[ItemStack, ...]
    version: int = 1

    def __post_init__(self) -> None:
        if self.version != 1:
            raise ValueError("unsupported blueprint version")
