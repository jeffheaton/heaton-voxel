# Inspect and protect a Java Edition world

## Choose the right save

Use the directory with `level.dat`, not the parent `saves` directory. Start
with the user's path or launcher instance. Default Java saves are under
`~/Library/Application Support/minecraft/saves` on macOS,
`%APPDATA%\.minecraft\saves` on Windows and `~/.minecraft/saves` on Linux.
A display name can differ from its folder. Compare the world name, dimension,
player coordinates and a local map if needed.

In the commands below, replace WORLD, SKILL and OUT with actual paths. SKILL
contains this skill's `SKILL.md`. OUT is a working directory outside the save.
Quote paths containing spaces.

```sh
python -m heaton_voxel world "WORLD"
python "SKILL/scripts/inspect_world.py" "WORLD" --radius 24
python "SKILL/scripts/inspect_world.py" "WORLD" --at 100 -80 --dimension minecraft:overworld --radius 64 --step 4
```

The default center comes from the last saved player. If there is no player,
use explicit coordinates and dimension. `player_block` is null when using
`--at`. Locked saves can lag behind gameplay. Close Minecraft or the server
before a consistent snapshot or edit. Respect any read-only reason.

## Read the site

X increases east, Z south and Y up. Player Y is the feet cell. A floor or
walk origin uses the supporting block, often one lower. Use the actual surface
rather than subtracting one when riding, swimming or flying. A survey over
water can return the bed. Inspect depth, ice and the top block too.

```python
from heaton_voxel import MinecraftSave
from heaton_voxel.craft import survey

save = MinecraftSave.load("WORLD")
dim = "minecraft:overworld"
area = survey(save, (90, -90), (110, -70), dimension=dim)
print(area.text(legend=True), area.text("height"), area.missing)
p = area.probe(100, -80)
if p is not None:
    print(p.y, p.block, p.water, p.top_y, p.top)
```

A coarse survey can miss obstacles. Resurvey the lot at step 1. Separate
ungenerated, partial, empty and unreadable columns. Resolve unreadable data
before relying on a plan there. Entity storage is separate from terrain.
Use `save.entities_in(low, high, dimension=dim)` with inclusive XYZ corners
and check `unreadable_chunks`. Inspect the player's position separately.
For repairs, compare findings before and after and respect excluded areas,
including structures or inhabitants above and below the site.

## Render and audit

Use matching bounds for before and after. Replace the example coordinates
with the actual site, including enough room for neighbors and a return path.

```sh
python -m heaton_voxel render "WORLD" --dimension minecraft:overworld --area 90 -90 110 -70 --scale 8 -o "OUT/map.png"
python -m heaton_voxel audit "WORLD" --dimension minecraft:overworld --box 90 60 -90 110 80 -70 --from 100 63 -80 --no-jump
```

Check map warnings for stale heightmaps. Use `render --help` for floor plans,
slices and elevations. Audit exits 0 for no findings, 1 for findings and 2
for an error. Review skipped chunks and intentional flowing water. The walk
checks player movement within the box. It cannot establish villager AI behavior.
For schematic imports, use `schem info`, then `schem import --help`. Review
the placement without `--write` and audit a disposable copy first.

## Backups and undo

For a full backup, close the world, copy the complete save to a new directory
outside it and verify the copy before editing. A worksite only snapshots the
covered files. Use a unique persistent worksite for an authorized build.
Keep the world closed through verification. A changed baseline requires
review. Do not use `resnapshot=True` to silence a conflict.

```sh
python -m heaton_voxel worksite list "WORLD"
python -m heaton_voxel worksite rollback "WORLD" NAME
```

The second command previews the restore. A real rollback replaces whole files
and can undo later gameplay and nearby builds in the same regions. Check the
affected files, back up the current state and get authorization for that scope
before using `Worksite.rollback(world, name)` from Python. Verify by reopening.
