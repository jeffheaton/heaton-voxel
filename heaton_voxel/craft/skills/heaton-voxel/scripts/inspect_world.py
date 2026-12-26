"""Survey saved terrain around the player or an explicit center, read-only."""

import argparse
import json
from collections import Counter
from pathlib import Path

from heaton_voxel import MinecraftSave, NBTError, world_is_open
from heaton_voxel.craft import survey


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path, help="directory containing level.dat")
    parser.add_argument("--at", type=int, nargs=2, metavar=("X", "Z"),
                        help="center on this location instead of the saved player")
    parser.add_argument("--dimension", help="dimension ID (requires --at)")
    parser.add_argument("--radius", type=int, default=16, help="blocks in each direction")
    parser.add_argument("--step", type=int, default=1, help="sample every N blocks")
    args = parser.parse_args()
    if args.radius < 0 or args.step < 1:
        parser.error("use a nonnegative radius and a positive step")
    if args.dimension and not args.at:
        parser.error("supply --at X Z for an explicit dimension")
    world = args.world.expanduser().resolve()
    try:
        save = MinecraftSave.load(world)
        if args.at:
            x, z = args.at
            dimension = save.dimension(args.dimension).name
            player = None
        else:
            player = save.player_block_position()
            x, _, z = player
            dimension = save.player_dimension()
        r = args.radius
        area = survey(save, (x - r, z - r), (x + r, z + r),
                      dimension=dimension, step=args.step)
        heights = area.heights()
        print(json.dumps({
            "world": str(world), "data_version": save.data_version,
            "read_only_reason": save.read_only, "locked": world_is_open(world),
            "dimension": dimension, "player_block": player,
            "center_xz": [x, z], "radius": r, "step": args.step,
            "surface_counts": area.counts, "missing": Counter(area.missing.values()),
            "ground_y": [min(heights), max(heights)] if heights else None,
        }, indent=2))
    except (NBTError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
