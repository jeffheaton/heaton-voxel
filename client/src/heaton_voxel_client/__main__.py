"""Validate a synthetic replay and world without a connection."""

from argparse import ArgumentParser
from pathlib import Path

from . import CONTRACT_VERSION
from .replay import load_course, load_replay, replay
from .testing import ManualClock
from .wire import TARGET


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path, help="directory containing the v1 fixtures")
    directory = parser.parse_args().fixtures
    clock = ManualClock()
    try:
        frames = load_replay(directory / "status-v1.json")
        course = load_course(directory / "course-v1.json")
        count = sum(1 for _ in replay(frames, clock))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Synthetic v{CONTRACT_VERSION} | {TARGET.release} protocol {TARGET.protocol} | "
          f"{count} events in {clock.now_ms} ms | {len(course.collision_cases)} collision cases")


if __name__ == "__main__":
    main()
