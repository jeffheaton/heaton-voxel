# Preview a cottage on an existing lot

Use a closed Java Edition save. Choose a surveyed, unoccupied Overworld lot.
Run `python "SKILL/scripts/preview_build.py" "WORLD" X Y Z "OUTPUT_DIR"`
with the Python environment containing `heaton_voxel`. SKILL is the directory
containing `SKILL.md`.
Use a new output directory under an existing parent outside the save.
X, Y, Z mark the northwest floor **block** of a 9×7 house. Allow one more block on each side for the eaves.
This design replaces the floor and clears the interior. It requires flat ground
and ten blocks of air above it. Check for players and mobs separately.

Inspect `front.png` and `floor.png`. Compare `before.png` with `after.png`.
The program discards its temporary snapshot and all in-memory edits.

## Interpret the safety checks

- Compare walks from the same doorstep, in the same box and dimension, before
  the first edit and after `finish()`. Compare `stranded` coordinates separately
  with and without jumping. An unchanged ledge outside the house is reported.
  A new one-way cell blocks the preview even if another one disappeared.
- Require every interior floor cell in `reached - stranded` without jumping.
  An unreachable cell can disappear from the one-way list. Check required
  routes directly before claiming a hazard has been fixed.
- Capture `unsupported` before construction across the planned writes plus a
  two-block margin. Compare findings from `finish()` by coordinate, block state
  and fault kind. An unchanged fault is reported. A new one blocks the build.
- Keep the flat lot, clearance, interior lighting, machine checks and protected
  zones intact. A successful preview can still have hazards nearby. Report
  them separately and leave unrelated repairs to the owner.

## Adapt the plan

Copy the preview script to your workspace before adapting it. Keep the
installed recipe intact. Carry the same seed and geometry into an approved
build. Use `inspect.signature` and `help` on the installed public methods.

- `site.builder()` guards protected zones and snapshot coverage. Writes can
  extend beyond the worksite rectangle. Protect neighboring builds with
  additional `site.protect` calls and include all changes in your review box.
- For uneven terrain, inspect `help(b.grade)` and `help(b.level_pad)` before
  deciding how much to cut or fill. Recheck the water and any exposed caves.
- Add upper floors with `stories` and `floor` on `b.shell`, then `b.flight`.
  After furnishing, test routes to each destination and back. For a lighting
  claim, check `heaton_voxel.craft.spawnable` in the air above the relevant floor blocks.
- Use `b.road` and `b.approach` to connect buildings to paths. Check routes in
  both directions and account for steps, doors, water and overhead clearance.
- For districts, inspect `heaton_voxel.craft.plan_city` and `StreetNetwork`.
  Render streets and lots before committing to individual buildings.

## Save an authorized build

Start again from the unchanged world. Use a fresh worksite name and omit
`directory` so the snapshot persists. Reapply the protections and rebuild.
Check the render, `site.check()` and the full diff against the approved plan.
If the world changed, stop and survey again. Then call `site.save.save()`
once. Reload with `MinecraftSave.load(world)` from `heaton_voxel`, and compare
`site.diff(*box, save=reloaded)` to the pre-save `diff`. This checks block
states in the box only. Verify other edits separately. Call `site.accept()`
only after verification. On read-back failure, report that the world was
written and keep the snapshot. Never restore automatically.
