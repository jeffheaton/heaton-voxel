"""Preview a cottage on a flat Overworld lot without saving the world."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from heaton_voxel import NBTError
from heaton_voxel.craft import (Facade, NO_SPAWNS, Opening, Roof, Worksite,
                                reachable, render_area, render_elevation,
                                render_plan, spawnable, unsupported)
from heaton_voxel.world import OVERWORLD


def walks(save, doorstep, box):
    """Keep the two movement rules separate. A ledge may need a jump to exit."""
    return {jump: reachable(save, doorstep, *box, dimension=OVERWORLD,
                            allow_jump=jump) for jump in (False, True)}


def check_access(before, after, floor):
    """Require round trips inside and reject new one-way routes anywhere."""
    problems = []
    for jump, walk in after.items():
        mode = "with jumping" if jump else "without jumping"
        existing = walk.stranded & before[jump].stranded
        new = walk.stranded - before[jump].stranded
        if existing:
            print(f"Existing one-way cells {mode}: {len(existing)}, first {min(existing)}")
        if new:
            problems.append(f"New one-way cells {mode}: {len(new)}, first {min(new)}")

    # Being stranded on a required floor cell is never acceptable, even if
    # it was already a one-way trip before construction.
    walk = after[False]
    missing = set(floor) - (walk.reached - walk.stranded)
    if missing:
        problems.append(f"No round trip without jumping to {len(missing)} "
                        f"interior cells, first {min(missing)}")
    if problems:
        raise ValueError(". ".join(problems))


def fault_key(fault):
    """A different block or a different fault at the same cell is new."""
    return fault.cell, fault.kind, fault.block


def preview(world, x, y, z, out):
    if out.is_relative_to(world) or out.exists():
        raise ValueError("Choose a new output directory outside the save")
    box = ((x - 2, y - 1, z - 2), (x + 10, y + 10, z + 8))
    with TemporaryDirectory(dir=out.parent) as tmp:
        site = Worksite.open(world, *box, dimension=OVERWORLD, name="cottage",
                             directory=tmp)
        site.protect((x - 2, y, z - 2), (x + 10, y + 10, z - 2), name="north edge")
        b = site.builder(seed=7)
        ground = {"minecraft:stone", "minecraft:grass_block", "minecraft:dirt"}
        for i in range(x - 1, x + 10):
            for k in range(z - 1, z + 8):
                for j in range(y, y + 11):
                    allowed = ground if j == y else {"minecraft:air"}
                    block = site.save.get_block(i, j, k, dimension=OVERWORLD)
                    if block is None or block.name not in allowed:
                        raise ValueError(f"Check lot at {(i, j, k)} before building")
        # Keep the worksite margin for checks, but frame just this lot.
        images = Path(tmp) / "images"
        images.mkdir()

        def overhead(label):
            colors = render_area(site.save, *box, str(images / label),
                                 dimension=OVERWORLD, scale=32)
            if colors.stale_maps:
                raise ValueError(f"Review stale heightmaps in {colors.stale_maps}")

        overhead("before.png")
        door = x + 4
        doorstep = (door, y, z + 7)
        before = walks(site.save, doorstep, box)
        # Builder.finish() checks support up to two blocks beyond each write.
        low = tuple(v - 2 for v in box[0])
        high = tuple(v + 2 for v in box[1])
        prior_faults = {fault_key(f) for f in
                        unsupported(site.save, low, high, dimension=OVERWORLD)}

        walls = Facade("minecraft:oak_planks", corner="minecraft:spruce_log", pitch=4,
                       window=Opening.rect(1, 2, sill=2, fill="minecraft:glass"))
        roof = Roof(eaves=("north", "south"), overhang=1, block="minecraft:spruce_planks",
                    slab="minecraft:spruce_slab", stair="minecraft:spruce_stairs")
        house = b.shell(x, z, x + 8, z + 6, walls, floor_y=y, top=y + 4,
                        ground="minecraft:stone_bricks", roof=roof,
                        attic="minecraft:oak_planks",
                        openings=[("south", Opening.rect(1, 2), door)])
        b.doorway(*house.walls["south"].door(door))
        floor = [(i, y, k) for i in range(x + 1, x + 8) for k in range(z + 1, z + 6)]
        b.light_cells(floor, light_level=NO_SPAWNS)

        report = b.finish()
        issues = site.check()
        existing, new_faults = [], []
        for fault in report.unsupported:
            group = existing if fault_key(fault) in prior_faults else new_faults
            group.append(fault)
        if existing:
            print(f"Existing block faults near the build: {len(existing)}, first {existing[0]}")
        if new_faults:
            raise ValueError(f"New block faults: {len(new_faults)}, first {new_faults[0]}")
        if report.machines or issues:
            raise ValueError(f"Review {report.machines}, {list(issues)}")
        check_access(before, walks(site.save, doorstep, box), floor)
        if spawnable(site.save, (x + 1, y + 1, z + 1), (x + 7, y + 1, z + 5),
                     dimension=OVERWORLD):
            raise ValueError("Check the lighting inside the cottage")
        diff = site.diff(*box)
        overhead("after.png")
        render_elevation(site.save, "south", *box, str(images / "front.png"),
                         dimension=OVERWORLD, scale=32)
        render_plan(site.save, y + 2, *box, str(images / "floor.png"),
                    dimension=OVERWORLD, scale=32)
        images.rename(out)
        print(f"Preview only. {len(diff)} changed blocks in {box}. Images in {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path, help="directory containing level.dat")
    for axis in ("x", "y", "z"):
        parser.add_argument(axis, type=int, help=f"{axis.upper()} of the northwest floor block")
    parser.add_argument("output", type=Path, help="new directory for four PNGs")
    args = parser.parse_args()
    try:
        preview(args.world.expanduser().resolve(), args.x, args.y, args.z,
                args.output.expanduser().resolve())
    except (NBTError, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
