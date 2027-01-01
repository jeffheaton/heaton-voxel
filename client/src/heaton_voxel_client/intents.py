"""Player requests and outcomes, independent of the wire protocol."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal, Protocol

from .model import Cell, RegistryEntry


def _ids(*values: int) -> None:
    if any(type(v) is not int or not 0 <= v < 2**63 for v in values):
        raise ValueError("expected a nonnegative 63-bit integer")


@dataclass(frozen=True)
class Move:
    forward: float
    strafe: float
    jump: bool = False
    sneak: bool = False
    sprint: bool = False

    def __post_init__(self) -> None:
        if any(type(flag) is not bool for flag in (self.jump, self.sneak, self.sprint)):
            raise ValueError("invalid movement flag")
        if not (-1 <= self.forward <= 1 and -1 <= self.strafe <= 1):
            raise ValueError("movement inputs must be in [-1, 1]")


@dataclass(frozen=True)
class Look:
    yaw: float
    pitch: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.yaw) or not -90 <= self.pitch <= 90:
            raise ValueError("invalid rotation")


@dataclass(frozen=True)
class BlockFace:
    cell: Cell
    face: Literal["up", "down", "east", "west", "north", "south"]

    def __post_init__(self) -> None:
        if (not isinstance(self.cell, tuple) or len(self.cell) != 3
                or any(type(v) is not int or not -(2**31) <= v < 2**31 for v in self.cell)
                or self.face not in ("up", "down", "east", "west", "north", "south")):
            raise ValueError("invalid target cell or face")


@dataclass(frozen=True)
class Dig:
    target: BlockFace

    def __post_init__(self) -> None:
        if not isinstance(self.target, BlockFace):
            raise ValueError("dig requires a block face")


@dataclass(frozen=True)
class Use:
    target: BlockFace | None  # cell and face, or use in air
    hand: Literal["main", "off"] = "main"

    def __post_init__(self) -> None:
        if self.target is not None and not isinstance(self.target, BlockFace):
            raise ValueError("invalid use target")
        if self.hand not in ("main", "off"):
            raise ValueError("invalid hand")


@dataclass(frozen=True)
class Click:
    session: int
    container: int
    revision: int
    slot: int
    button: Literal[0, 1] = 0

    def __post_init__(self) -> None:
        _ids(self.session, self.container, self.revision, self.slot, self.button)
        if self.button not in (0, 1):
            raise ValueError("invalid click button")


@dataclass(frozen=True)
class Select:
    hotbar: int

    def __post_init__(self) -> None:
        _ids(self.hotbar)
        if self.hotbar >= 9:
            raise ValueError("hotbar index outside 0..8")


@dataclass(frozen=True)
class Craft:
    recipe: RegistryEntry

    def __post_init__(self) -> None:
        if not isinstance(self.recipe, RegistryEntry):
            raise ValueError("expected a recipe key")


@dataclass(frozen=True)
class PlayerIntent:
    action_id: int
    base_revision: int
    deadline_ms: int  # absolute, on the injected monotonic clock
    command: Move | Look | Dig | Use | Click | Select | Craft

    def __post_init__(self) -> None:
        _ids(self.action_id, self.base_revision, self.deadline_ms)
        if not isinstance(self.command, (Move, Look, Dig, Use, Click, Select, Craft)):
            raise ValueError("unsupported player command")


class Outcome(Enum):
    CONFIRMED = "confirmed"
    REFUSED = "refused"
    TIMED_OUT = "timed_out"
    DISCONNECTED = "disconnected"
    CANCELED = "canceled"


@dataclass(frozen=True)
class ActionResult:
    action_id: int
    outcome: Outcome
    confirmed_revision: int | None = None
    reason: str = ""  # public diagnostic code only

    def __post_init__(self) -> None:
        _ids(self.action_id)
        if not isinstance(self.outcome, Outcome):
            raise ValueError("unknown outcome")
        if (self.outcome is Outcome.CONFIRMED) != (self.confirmed_revision is not None):
            raise ValueError("only confirmation carries an observed revision")
        if self.confirmed_revision is not None:
            _ids(self.confirmed_revision)


class Clock(Protocol):
    @property
    def now_ms(self) -> int: ...


class ActionPort(Protocol):
    async def submit(self, intent: PlayerIntent) -> ActionResult: ...
    def cancel(self, action_id: int) -> None: ...
