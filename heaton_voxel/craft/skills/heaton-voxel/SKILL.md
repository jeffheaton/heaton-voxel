---
name: heaton-voxel
description: "Use Heaton Voxel Craft to inspect, map, build in, repair or audit local Minecraft Java Edition saves, including structures, terrain, paths, redstone machines, and schematic placement. Use for Python construction plans and previews as well as authorized edits."
---

# Heaton Voxel Craft

Use the installed `heaton_voxel` Python package. This skill works outside the
source repository. Resolve the links and script paths below relative to this
file. Run scripts with the Python environment containing the package.
If unsure, check `python -c "import heaton_voxel as hv; print(hv.__version__, hv.__file__)"`.
Use `python -m heaton_voxel --help` for the CLI in that same environment.

## Start with the user's goal

- For a world question, locate the requested save directory containing
  `level.dat`. Resolve ambiguous worlds or dimensions before changing anything.
  Run [the survey](scripts/inspect_world.py) with the world path to see saved
  player coordinates, terrain and gaps. See [worlds](references/worlds.md)
  for locations, explicit coordinates, rendering, audits, backups and recovery.
- For a build, choose a site based on the survey, existing structures and
  access. Read [building](references/building.md) and adapt
  [the preview script](scripts/preview_build.py) to the request. Use Python
  to compose Craft operations. Before changing the terrain, record any one-way
  routes and block faults. Repeat the same checks after construction. Report
  existing hazards separately and fix any new ones before saving. Always
  verify round trips to required destinations, even on a site with hazards.
  Inspect the installed signatures and docstrings
  before using unfamiliar calls. Keep the plan reproducible.
- For automation, look up the installed rules and sample designs in
  [machines](references/machines.md). Check inputs, outputs, orientation and
  clearance. Distinguish recorded game tests from modeled or static checks.

## Keep the save recoverable

A request to investigate or preview ends with a report or render. Only write
the requested changes when authorized. Keep previews and their snapshots
outside the world. Respect world locks, read-only formats and refusals.
Never treat missing terrain as an empty lot.

For an authorized build, ensure the world is closed first. Take any requested
backup before editing. Use a persistent `Worksite`, protect the surroundings,
build through `site.builder()`, finish, check the diff and validate access.
Check the result after saving by reopening the world. Report the location,
changes, verification limits, and where to find the preview and recovery files.
If the world has changed since the preview, reassess before applying it.
