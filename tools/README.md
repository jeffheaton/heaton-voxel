# tools/

Two kinds of script live here.

## Checking a Minecraft release

From the library checkout, inspect the installed Java Edition client by
its launcher ID. Use the candidate's ID in place of `26.4.1`. These commands
use the same local macOS launcher installation and Java runtime as the
registry generators. They never download a game or edit a personal save.

```bash
python3 tools/check_minecraft_version.py --version 26.4.1
python3 tools/check_minecraft_version.py --version 26.4.1 --json > report.json
python3 tools/verify_minecraft_saves.py --version 26.4.1
```

The report compares the selected game's own data generator output and
client resources with the library's tested target. Added and removed IDs
are relative to that target. JSON includes every difference, including
before and after values. Check the sections for shared terrain and Unity
changes, then the separate Python construction findings. A static model
audit checks referenced definitions, parents, sprites and textures. Unity
tests exercise actual mesh and map generation.

A completed report exits 0 by default. With `--strict`, a different target,
an untested build or editor drift exits 1. Python construction findings
alone leave this gate open. Missing clients and incomplete reports exit 2.
No report changes the library's editing limit. A registry match alone
cannot establish that a new save format is safe.

The save verifier edits private fixture copies and invokes the selected
client's Java reader. It compares every block and biome of every finished
chunk before and after the edits, including upgrades from earlier releases,
and decodes player inventory and ender chest stacks. The player is synthetic.
Use `--unity ../heaton-voxel-unity` after Unity's `AllChecks` to include the
editor's actual edits from the temporary backups. A successful run with
an unfamiliar client only demonstrates that it can read these older saves.

### Adding a release

1. Assess the candidate and inspect a save written by that version. Update
   the relevant codecs and regenerate the affected library tables using
   the tools below. Include new biome colors and freezing rules.
2. Vendor a small representative `level.dat` and `r.-1.0.mca` under
   `fixtures/v<version with dots replaced by underscores>/`. The two oldest
   samples retain their original paths. Use the fixture coordinates in
   `tools/verify_minecraft_saves.py` and Unity's `CurrentWorldCheck`, or
   update the expected edits to suit the sample. Keep players synthetic.
3. Once verified, update both compatibility tables together. Keep the
   registry versions, game-written fixtures and conformance cases aligned.
   Retest the first unsupported stamp as well as the latest supported one.
4. In the sibling Unity checkout, close the Unity project and run
   `.venv/bin/python tools/sync_minecraft.py`. This stages the embedded
   library, generated registries, palettes and test fixtures, verifies the
   expanded release matrix and asks the game to read both sets of edits.
   Add `--check` to detect stale outputs without replacing project files.

## Running the tests: `run_tests.py`

`python tools/run_tests.py` runs what `python -m unittest discover -s tests`
runs, a test file at a time on several processes: about a minute against six
to eight (2026-12-31, 18 cores, 8 processes). `-j` says how many processes,
`--slowest 20` which files took longest, and names run those files alone. A
file is run whole in one process, and the files that read the machine records
share a few of the processes, since each that reads them compiles every
catalog case. It exits 1 on a failure, on a process that died, naming the
file it was running, and on a file that ran no test.

## Library tooling

These write or check files this repo commits. Most of them ask the game
itself, so they need a Minecraft Java Edition install and its launcher's
runtime.

| script | what it writes or checks |
| --- | --- |
| `generate_block_defaults.py` | `heaton_voxel/block_defaults.py` and `csharp/HeatonVoxel/Blocks/BlockDefaults.generated.cs`, from the game's own block report |
| `probe_block_shapes.py` | `fixtures/block_shapes.json`, `heaton_voxel/craft/block_facts.py` and `heaton_voxel/craft/block_registry.py`, from the jar: shapes, light, spawning, water, and how every state takes part in a redstone machine (signals, wire joins, pistons, analog signals, footing and the shape updates beside it, block entities, instruments, signal-reading classes), each refused where the run's own checks disagree with the game; composed in memory, held to what the committed tables answer as well as to their text, and written -- each file whole beside its target, then renamed over it, `block_facts.py` last -- only when every statement and section already there comes out byte for byte |
| `generate_item_registry.py` | `fixtures/items.json` and `heaton_voxel/craft/item_registry.py`, from each game's own data generator (`reports/registries.json`, every item's default components) and a few lines of Java against each jar (the components and entity types the game never saves, the item each block makes), the two held to each other id for id; composed in memory, and written -- the fixture first, the module last -- only when, for the same game, every statement and section already there comes out as it stood and every old answer reads back |
| `probe_redstone.py` | `fixtures/redstone.json`, written only when `craft.redstone` gives the game's own answer to every one of the questions it asks (below) |
| `probe_level.py` | `fixtures/level_stage.json`, written only when `craft.motion` and the piston's rules in `craft.redstone` give the game's own answer to every question it asks, over the grid level and inside the test server, and the re-asked cases of `fixtures/redstone.json` come back as committed (the level stage, below) |
| `probe_contents.py` | `fixtures/contents.json` and `heaton_voxel/craft/contents_facts.py`, from 26.2, 26.3, 26.4 and 26.4.1: what each block-entity kind holds empty, every case of the corpus parsed and saved twice, the comparator sweep, the newest game's fixer's reading of every older game's case, and, in the newest game's test server, item frames, minecarts and paintings; written only when every gate holds, `contents_facts.py` last (below) |
| `probe_machines.py` | `fixtures/machines/<family>.json` -- `bench`, the rig families `parts` and `motion`, and the catalog's `adders`, `amenities`, `bamboos`, `bolts`, `bookkeys`, `canes`, `clocks`, `displays`, `doors`, `doors3`, `doors4`, `droppers`, `entrances`, `flipflops`, `flyers`, `gourds`, `halls`, `harvesters`, `itemways`, `jebs`, `lifts`, `lights`, `locks`, `memories`, `notes`, `paintings`, `pistons`, `rams`, `sensors`, `shows`, `smelters`, `sorters`, `stations` and `vaults` -- and `heaton_voxel/craft/build/machines/proven.py`, from machines run in the game's test server, written only when every gate holds (the machine bench, below), and, with `--canned`, `fixtures/machines/canned/` |
| `bench_machine.py` | `fixtures/machines/seeded/` (`hopper_run.json`, `away.json`, `slices.json`, `machines.json`, `clocks.json`, `doors.json`, `farms.json`, `flyers.json`, `passages.json`, `memories.json`, `lifts.json`, `shows.json`, `harvests.json`, `stalls.json`, `cargo.json`), with `--seeded --vendor` over a world `--make-seeded`, `--make-slices`, `--make-machines`, `--make-clocks`, `--make-doors`, `--make-farms`, `--make-flyers`, `--make-passages`, `--make-memories`, `--make-lifts`, `--make-shows`, `--make-harvests`, `--make-stalls` or `--make-cargo` made; otherwise nothing of the repository: a machine standing in a world, or a schematic, run in the test server beside the signal model's reading of it, held to gate 8 where it moves, and with `--record` a bench file a session's Builder reads (the machine bench, below) |
| `generate_wall_cover.py` | `heaton_voxel/wall_cover.py` and its C# twin |
| `generate_connect_faces.py` | `heaton_voxel/connect_faces.py` and its C# twin, from the probe's output (no game needed) |
| `generate_heightmap_blocks.py` | `heaton_voxel/heightmap_blocks.py` and its C# twin, from the probe's output (no game needed) |
| `probe_legacy_chunks.py` | `heaton_voxel/legacy_biomes.py`, its C# twin, and `fixtures/legacy/upgraded.nbt` and `older.nbt` |
| `probe_old_layout.py` | `fixtures/old_layout.json` |
| `probe_snbt.py` | `fixtures/snbt.json` |
| `probe_structures.py` | `fixtures/structures.json` |
| `check_litematic.py` | `fixtures/litematic/`, and checks the `.litematic` reader and writer against litemapy |

CLAUDE.md's "Verifying" section gives the order to run them in after a game
update. Run one game at a time: every one of them that starts the game
starts a JVM of its own.

Every one was run at 26.4 on 2026-12-10, and three refused, writing
nothing, until the game's own code under them was followed:

- `probe_block_shapes.py`'s Java did not compile. 26.4 made water one
  fluid with `SOURCE` and `LEVEL` properties: `canPlaceLiquid` takes a
  `FluidState`, and `Fluids.FLOWING_WATER` is gone. It asks
  `Fluids.WATER.getSource()` for the source and every state of
  `Fluids.WATER` that is no source for the flows, where it asked the
  flowing fluid. It then read 37,840 states of 1,311 blocks and rewrote
  the tables for 26.4.
- `probe_level.py`'s older gate refused 26.3 until `OLDER_NAMED` had its
  entry, `()`, read off 26.3's jar -- its `PistonBaseBlock.isPushable`
  names no block but the pistons, which its own branch takes first, as
  26.4's does -- and until `_registry_state` filled a property the newer
  game added since, the jukebox's `playlist_mode`, at its default, as the
  newer game loads the older state (the level stage, below).
- `probe_legacy_chunks.py` found no biome in the game's upgrade of a 1.17
  chunk (`biome 0: section 0 has 0 biomes, not one`) until it read them
  under `noise_biomes`, where 26.4's upgrade leaves an old chunk's biomes
  until the chunk's biomes step, as `blocks` reads them.

`probe_legacy_chunks.py` and `probe_old_layout.py` take `--version 26.4.1` by
default now (26.4 from that update until 26.4.1's), as `game_harness.run`
does; every other tool here that starts the game is told its version.

Every one was run again at 26.4.1 (DataVersion 5141) on 2026-12-20, and
none refused. A diff of its jar against 26.4's found one class added,
`ClearLevelChunkHeightmapsFix`, which removes `WORLD_SURFACE`,
`OCEAN_FLOOR`, `MOTION_BLOCKING` and `MOTION_BLOCKING_NO_LEAVES` from a
chunk's `Heightmaps` as it upgrades the chunk to 5141, and `LevelChunk`'s
copy of a proto chunk's heightmaps now iterating `FULL.heightmapsAfter()`; no
block, item, entity, fluid or redstone class changed, and the Java runtime
is the same. So:

- `generate_block_defaults.py`, `probe_block_shapes.py`,
  `generate_wall_cover.py`, `generate_heightmap_blocks.py` and
  `generate_connect_faces.py` wrote their version stamps alone.
- `generate_item_registry.py --version 26.4.1 --also 26.4 --also 26.3
  --also 26.2` found 26.4.1's registry 26.4's -- 1,685 items, 163 entity
  types, 49 block-entity types and 123 components -- and wrote
  `fixtures/items.json` with 26.4's section added, 222,584 bytes to
  296,575, and the module, 96,670 to 96,899.
- `probe_redstone.py --version 26.4.1` gave the game's answer to all
  87,661 cases and wrote `fixtures/redstone.json` with its stamps alone
  moved, 4,067,922 bytes.
- `probe_level.py --version 26.4.1 --older 26.4 --older 26.3 --older 26.2`
  agreed three ways and wrote `fixtures/level_stage.json`, 337,983 bytes,
  `OLDER_NAMED` given 26.4's entry, `()`: its `isPushable`, read off its
  jar, names no block but the pistons.
- `probe_legacy_chunks.py` rewrote `fixtures/legacy/upgraded.nbt` (68,216
  bytes to 62,085) and `older.nbt` (82,886 to 79,603): 26.4.1's own upgrade
  of an old chunk clears its four maps, so `tests/test_legacy.py` holds the
  reader's stored maps of an old chunk to maps rebuilt from the upgraded
  blocks instead.
- `probe_old_layout.py` and `probe_snbt.py` wrote their fixtures again.
- `probe_contents.py --version 26.4.1 --version 26.4 --version 26.3
  --version 26.2` kept every case and carried every older one into 26.4.1's
  own, and read the entity cases at 5141 alone (`ENTITY_VERSIONS`), so an
  item frame, a minecart, a painting or a villager is written at 26.4.1's
  DataVersion from then on and refused at any other, 26.4's among them
  ("The contents probe", below).
- `probe_machines.py --version 26.4.1 --family captures` wrote its 64
  captures of 4 units, `captured.py` 26.4's but for its `GAME`, and `--all
  --heap 24G` every family ("The 26.4.1 rerun", below).

`probe_block_shapes.py` was run again at 26.4 on 2026-12-14, for the later
track's ninth group, with `supports_nether_wart` appended to
`VENDORED_TAGS`: 69.7 s, 37,840 states of 1,311 blocks, every old table
byte for byte, and `fixtures/block_shapes.json` written with the tag last
of 36 and every other section as it stood. `FOOTING_TAGS` was not touched,
since a footing rule changed for the same game is refused, so
`block_facts.footing` still calls wart's footing unmodeled, and
`craft.survey`'s copy, `_WART_SOIL`, held to the vendored tag, is what
judges it.

Each of those finds the game as the launcher would put it together
(`generate_block_defaults.game_classpath`, which they share): the version's
jar and every library its manifest, `versions/<id>/<id>.json` in the
launcher's directory, names for this machine, refused at the first one
missing -- `library missing from the launcher: <path>` -- before any JVM
starts. The launcher can rewrite a version's manifest without fetching what
the new one names, which it fetches when that version is next started from
it. On 2026-11-27 it rewrote 26.2's to name `lwjgl-freetype`
3.4.1-mojang-2.15.0.3, a font library it had not fetched (a jar and its two
macOS natives), and from then every run naming 26.2 refused --
`generate_item_registry.py --also 26.2` and `probe_contents.py --version
26.2` among them -- with 26.2's jar as it was. Start that version once from
the launcher; nothing here downloads.

## The machine bench

Whether a machine works is asked of the game itself. `game_harness.py` and
`gametest/Bench.java` run structures this library writes in the game's own
headless test server (`net.minecraft.gametest`, which ships in the client
jar) and read back what the game did; `probe_machines.py` drives them, judges
what came back and vendors it. Like the probes, they need the game
installed, and nothing in the test suite runs them. `gametest/` is the
harness's own Java source, not a reference build.

### `game_harness.py`

The Python half. It writes a data pack -- each case a structure this
library saves (`Schematic.save(format="structure")`), a test instance and a
test environment, `pack.mcmeta` from the jar's own `version.json` -- and
each case's steps as plain JSON, launches the server once over them, and
reads back the JUnit report and one result file per execution, holding the
run to them (`check_run`): the server's exit, one result and one report
entry per execution, matched by exact name, every fault the driver met, and
the copies or clusters as planned. Each test function writes a result file
and always passes, so a misbehaving machine is data, and the harness fails
only where it cannot vouch for what came back, as where a result is
missing or the server ran out of memory or stopped without writing its
report (below). Two protocols share the driver:

- **protocol 1**, phase 0's and kept as it ran: a `Case` is a structure the
  runner places itself, and one execution performs its steps on it;
- **protocol 2**, the bench's: a `CopiesCase` is a token test -- its
  instance names the jar's 1 x 1 x 1 `minecraft:empty` -- whose copies the
  driver places itself, as many as the plan lists, at absolute positions
  worked out before the launch, since the runner draws its own corner at
  random each launch and only planned positions can walk a layout through
  the hash classes; a `CalibrationCase` forces clusters of fresh chunks,
  stands mock players and times how long each cluster takes to pass the
  runner's readiness test; and a `SweepCase` asks one question of each of
  its cases in one execution. `SWEEP_ANSWERS` lists the kinds there are,
  each with the keys its answer holds: `entities`, which
  `probe_contents.py` asks and the driver answers itself, placing nothing
  -- each case an entity compound, its answer what the game keeps of it
  (`name`, `once`, `twice`, `saved`, `problems`, `signal`, ...) -- and
  `asks`, the level stage's, which `probe_level.py` asks and
  `gametest/LevelStage.java` answers: each case an exchange directory, its
  answer the level's own floor, top and border, the count of block states
  the game has, the cases answered, the questions asked through the
  recorder and of the level itself, and what was thrown (`name`,
  `dimension`, `floor`, `top`, `border`, `states`, `cases`, `asks`,
  `real`, `error`). Any other kind is refused by name.

```bash
python tools/game_harness.py --version 26.4.1 --smoke
```

runs the game's own `minecraft:always_pass` and says how long the server
ran, start to exit (4.2 to 4.8 s on 2026-11-23, and 9.8 s that evening at a
load average of about 30; 4.0 s on 2026-12-01, the first run of the driver
with the `random_tick` op), the first thing to know on a new machine; it
keeps its work directory and prints where it is. Exit 0 when the server
exited 0 with a report, 1 otherwise.

Protocol 1 also runs what a session wrote, where it stands. On 2026-11-23
`examples/lamp_switch.py` wrote a LampSwitch into a copy of
`fixtures/modern/`, padded with finished air chunks so the writer's
surroundings rule could read every chunk round it; the copy's
dimension was seeded into the test world (`run(seed=)`, which passes
`-Dheaton.bench.seed`), the machine's two chunks forced, a registered mock
player stood on its doorstep, and the lever pulled on and off. The game read
all 44 written cells as written and found them at rest, the lamp lit 2 ticks
after the pull and went dark 6 after the second -- the numbers
`amenities.json` holds for that turn -- and the box came back to its rest
state cell for cell. The server ran 5.0 s.

Two protocol-1 ops at absolute cells read back a world this library wrote,
and change none of the others: `put_abs` (`at`, `item`, `count`, `slot`),
protocol 2's `put` there, recording `done` and, where it was not, `why`;
and `entities_abs` (`from`, `to`), every entity in the box, as a copy's
`_placed` snapshot records its own. The core set's third group added a
third, `random_tick_abs` (`from`, `to`, `ticks`, `until`), protocol 2's
`random_tick` (below) at absolute cells, for growing a farm a session wrote
where it stands; the run does not end while it runs.
`bench_machine.py --seeded` reads a
written machine back with them (below). They were first run on 2026-11-24,
by a scratch script over a copy of `fixtures/modern/` padded the same way,
holding a HopperRun and the frame-and-cart circuit each stamped by
`Builder.stamp(c.to_schematic(5023), ...)` in the fixture's finished chunk
(-31, 0), five blocks apart: one server, one forced chunk and a registered
mock player, the chunk ready after 41 ticks, the run 6.8 s. The put of 64
iron ingots into the intake was done at tick 41; every block entity read
as stamped, each hopper at `TransferCooldown` 0, before the put; the frame
and the cart were in their cells and read as stamped in the first entity
read and in the last, at tick 641; no cell of the 240 round them changed
state; and the 64 were in the chest at the end, every hopper empty. The
resting cart kept every byte as stamped through 600 ticks, `Motion`
`[0.0d,0.0d,0.0d]` and `OnGround` 1b included: off rails and on its cell's
floor, a cart's tick moves it nowhere.

**Environments by name, and a dimension a case** (H1).
`game_harness.ENVIRONMENTS` names each test environment a case may run
in, each `(rules, clock, weather)` on top of `BENCH_RULES`, clear weather
in all:

| name | differs from `bench` by |
| --- | --- |
| `bench` | nothing: no time, weather, random ticks or spawning, the clock at 6000 |
| `night_spawn` | `spawn_mobs` and `spawn_monsters` on; the clock at 18000 |
| `noon_spawn` | the same at 6000 |
| `turning` | `advance_time` on, from 12000 |
| `ticking` | `random_tick_speed` 3 |
| `no_conversion` | `water_source_conversion` off |

A `bench` batch is still named `heaton_voxel:bench_<n>` and its
definition's content is today's; any other is
`heaton_voxel:<environment>_<n>`, and `..._<dimension>_<n>` outside the
overworld (`heaton_voxel:night_spawn_the_nether_26` in the pilot's
P-bench), its definition written by `pack_environments`.
`token_instance(case_id, environment, dimension=None)` and
`CopiesCase.dimension` write `"dimension"` only where it is not the
overworld, and `CopiesCase.plan` merges the four driver plan fields
(`PLAN_FIELDS`: `entities`, `reach`, `explosive`, `clock`) into the input
only where set, so a committed case's input holds exactly its nine keys
and its test instance its seven.

**The game writes `logs/` into its working directory**, and deletes and
recreates the universe it is given, so every run works in a temporary
directory of its own -- the pack, the inputs, the results, the universe, the
game's `logs/` and a `server.log` of the whole run, which a long run grows
to megabytes -- and removes it afterwards unless asked to keep it
(`probe_machines.py --keep`). The untracked `tools/logs/` is what a
one-off probe run from here on 2026-11-20 left behind, and is the owner's to
keep or remove.

**A server's heap is `run(memory=)`**, its `-Xmx`, 4G by default, and every
server starts with `-XX:+ExitOnOutOfMemoryError` (`EXIT_ON_OUT_OF_MEMORY`),
which ends it at its first `OutOfMemoryError`, with exit code 3. Without
that flag a server whose heap ran out goes on with whatever threads the
error met dead, and its exit need not say so. The first launch of an
`--all` run on 2026-11-28, 200 cases at 4G, ran out of memory in its
fourteenth batch, straight after six batches of 4,740 to 5,975 forced
chunks had run one after another: it lost the threads that save chunks and
then its server thread, finished no further test, wrote no report and
exited 0, since the game's test main returns once it has started the
server thread (`GameTestMainUtil.runGameTestServer`, javap 26.3). So a
server whose `server.log` shows it ran out of memory (`log_faults`, which
names its heap) is a harness fault, whatever results it left, and so is
one that stopped of itself without writing its report, which it writes
only once its tests have ended. `probe_machines.py` gives every launch
`SERVER_HEAP`, 16G, measured on 2026-11-28 over the worst order a launch's
batches can run in. The runner draws that order afresh each launch, and
what a launch needs depends on it: the second launch of that run, the same
cases in another order, finished every test at 4G, and the worst order
taken whole, every heavy batch back to back -- `--all`'s 55 positional
cases alone, one launch of 14 batches and 68,892 forced chunks -- finished
every test at 16G, twice.

### `gametest/Bench.java`

The game half, run by `game_harness.py` in single-file source mode with the
game's classpath, never by hand. Its `main` reads every input as plain JSON,
registers one test function per input with a `TestFunctionLoader` before the
server bootstraps the game -- a loader registered after bootstrap is
silently ignored -- and hands over to `runGameTestServer`. An input with no
`protocol`, or 1, runs as phase 0 ran it; one with `"protocol": 2` runs in
one of its modes:

- **`copies`**: force every chunk under every copy's box, and each player's
  own chunk, by ticket alone (`ServerChunkCache.updateChunkForced`), so the
  chunks generate in parallel while the server keeps ticking; stand the
  mock players, each move registered with the chunk map; await the runner's
  own readiness test (`isPositionTicking` and
  `areEntitiesActuallyLoadedAndTicking`) on every one of those chunks within
  a wall-clock bound, never a tick count; then place every copy in one tick
  as the runner places a structure -- flags 818, an offline write, the box's
  scheduled ticks and block events deleted -- but with no barriers and no
  setup ticks, and perform the steps on every copy in lockstep. A case
  stands one inert cell of margin on all six sides of what it judges;
- **`calibrate`**: force the clusters a `CalibrationCase` lists, stand its
  players, and record when each cluster came ready, its tick and its
  seconds, null when never;
- **`sweep`**: the kind `entities` answered here, for `probe_contents.py`
  -- each case an entity compound, loaded as the game loads an entity from
  a chunk (`EntityType.loadEntityRecursive`, never added to the level),
  saved, then loaded and saved again, with every problem the game reported
  and what a comparator reads off a frame or a container cart. Every other
  kind is handed by name to `LevelStage.create` in `gametest/LevelStage.java`
  beside it (`Class.forName("LevelStage")`), so the driver compiles alone
  and a launch that asks no such kind never compiles the level stage; a
  kind that file answers with null, or a launch where it is missing, is
  refused as `sweep kind <kind>: no such kind`. `LevelStage.java` answers
  `asks`, `probe_level.py`'s: it finds a site 48 blocks off the test's own
  origin at y 200, forces its chunks by ticket and awaits them within a
  bound of wall-clock seconds, holds every cell of it to be air, and then,
  a call a tick, hands each exchange to the probe's own Java,
  `gametest/RedstoneProbe.java` (`RedstoneProbe.serve`), which places each
  case in the dimension's level as an offline write, asks it and clears it
  inside one call, so no level tick runs while a case stands. Both files
  are the probes' Java, run by the driver; their digests, with
  `Bench.java`'s, name the drivers in `fixtures/level_stage.json`.

**The pump.** Each execution is one `GameTestSequence` whose one event
throws until the execution has written its result; the sequence retries an
event that throws a `GameTestAssertException` on the next tick, so the pump
runs exactly once a tick, after every level has ticked, and puts nothing in
the runner's map of timed runnables, which runs those due on one tick in no
fixed order.

**The steps** (`game_harness.STEP_OPS`; cells relative to the layout's
`(0, 0, 0)`; a `label` echoed into every event a step makes): `snapshot`
every state and block entity of the box; `wake`, below; `record` a cell's
state and block entity, and a container's items; `wait_until` a cell holds
a state, a container holds a count (`holds`: `{item, count}`, the item null
for every item), or the item entities whose boxes meet a box hold one
(`from`, `to`, `loose`), or a timeout past the last stimulus; `watch` the
first tick each of two conditions holds; `use` a lever, `press` a button,
`pulse` a redstone block for some ticks then what stood there put back,
`drop` an item entity at rest, `time` the overworld clock, `put` a
player's put into a container, made as `Slot.set` makes one -- the
container's `setItem`, then its `setChanged`, which tells a comparator
beside it -- and `random_tick`, below, the stimuli, each copy's last
stimulus the tick a window counts
from, and a use or press that finds no lever or button, a pulse at a block
entity, or a put that finds no container or one that does not take the
stack, recorded as not done (a put saying why), the machine's failure and
never the harness's; `wait`; `sample` cells in the background; `loose`,
the item entities in a box counted by item; and `still` (`timeout`), which
holds until the box reads still twice running, or `timeout` ticks after the
last stimulus. Items are counted by their ids, components aside. These are
the ops every committed case compiles to. The harness change H1
(2026-12-13) added twelve more -- `spawn`, `count`, `discard`, `hurt`,
`use_item`, `ride`, `effect`, `player`, `raid`, `place`, `biome` and
`structure` -- and keywords on the old ones, each run only for an input
that asks for it ("Entities, players, the world and the clock", below);
`RESERVED_OPS` is empty, where `spawn` and `player` were refused by name.

**`random_tick`** (`from`, `to`, `ticks`, and `until`, `{at, block}`,
optional; `scenario.Grow`, scenario format 4) gives a box the random ticks
the bench's rules otherwise hold at none (`random_tick_speed` 0,
`game_harness.BENCH_RULES`): from the call after the step's, once a game
tick and before the samples, every cell of the box in `y, z, x` order whose
state `isRandomlyTicking()` is handed `state.randomTick(level, pos,
level.getRandom())` -- a block's own random tick, never a fluid's. Each
copy's growth ends at the step's tick plus `ticks` (1 to 240000, the
driver's one bound, `MAX_TICKS`, since H1, where it was 72000; `Grow`
asks 2 or more, since 1 ticks nothing), as a `wait` of `ticks` ends, so the
box takes `ticks - 1` random ticks; or sooner, in the tick its `until` cell
holds that block (an id the game has, written whole) and, since H1, the
properties its `props` names, each by the property's own name for the
value (`"3"`, never `"03"` or `"+3"`, which `IntegerProperty.getValue`
would parse to the same 3 and the comparison would never meet), read
after the box was ticked, which ends that copy's ticking alone. Its event is
`random_tick` with the box, `ticks` and `until`, and an execution does not
end while one runs. **When it runs**: in the driver's call, after the
level's whole tick (`MinecraftServer.tickChildren` runs the test
framework's tick last), while the game's own random ticks fall inside the
level's tick, after its scheduled ticks and before its block events and
block entities (`ServerLevel.tick`, javap 26.3). So a growth and a stroke
inside one game tick are never shown in the game's own order, and a
scenario waits ticks between a growth and what it reads. A windowed step
after it is the execution's, not the copy's, as every step is: it ends
when every copy has met it or run out its window, and the next step begins
for all of them together, though each copy grows at its own pace. A case
whose scenario holds one draws on the level's random, so it is judged on
its assertions alone. Protocol 1's `random_tick_abs` is the same at
absolute cells, for growing what a session wrote where it stands (above).

**`still`** reads every copy's box, margin included, once in the call that
performs the step and once each tick after, and counts a reading still
where no cell holds a `moving_piston` and no block or fluid tick is pending
in the box (`Copy.moving`, `Copy.pending`; the wake's count of pending
ticks is the same method). It is satisfied at the first of two still
readings running, if that falls no later than `timeout` ticks after the
copy's last stimulus; the copy is then done a tick after it, and otherwise
a tick past the window, `satisfied` null -- at once where its first reading
already falls past the window. Two readings, because a block event the
stimulus queues -- a piston's, which `checkIfExtend` queues at the
neighbor update a lever sends -- runs at the next level tick, and the queue
is a private field no reading can see: whatever it starts shows at the next
reading as a moving piston or a pending tick, so a still reading followed
by another is a box nothing is about to move. A lever beside a piston,
pulled at tick 20, reads still at 20, moving at 21 and 22, and still at 23
and 24: satisfied at 23. Its event is `{tick, op: "still", label, since,
satisfied, moving, pending}`, the last two the counts at the copy's last
reading; `check` refuses a timeout outside 0 to 240000 (72000 before
H1). With `entities` (a list of types, H1), a reading is still only where,
besides, no entity of those types in the copy's claim moved since the
reading before -- each resting, its horizontal speed squared under 1e-8,
and within 1/1024 of a block of where that reading found it, since a cart
coasting on plain rail falls under the speed test before it stops -- and
the event adds `entities_moving`. It does not see what
a container holds, an entity in flight (a pushed block of sand falling
among them), or a `pulse` still standing.

**The wake** gives every cell of the box, margin included, in `y, z, x`
order, a shape pass -- the state re-derived from its neighbors' shapes
(`Block.updateFromNeighbourShapes`), set with a full update where it
differs -- and then a neighbor pass, and records what changed at once, every
change of the next `settle` ticks with its tick, and the block and fluid
ticks still pending in the box. A machine at rest wakes with no change. An
observer is left out of the shape pass: `ObserverBlock.updateShape` starts a
pulse on any update from the side it watches, so a blanket pass would fire
every observer, while a real change still reaches one through its
neighbor's `setBlock`. A cell counts as changed when its state changed, or
when its block entity's saved data changed and that block entity is neither
a `Container` nor ticked by its block, as the driver decides in the game: a
comparator stored with another output than its inputs give counts, a
hopper's items moving at rest do not. Every block entity whose saved data
the wake changed is recorded under its `contents`, `{at, was, now,
counted}`.

**The tick guard.** A guard reads the block and fluid ticks of every copy's
chunks after every call and faults any already past due, since a level
drains at most 65,536 scheduled ticks a game tick and a copy's timing must
not depend on the others.

**The result.** Each result, `out/<id>#<run>.json`, is compact JSON written
whole: a header (`protocol`, `id`, `run`, `mode`, `game`,
`data_version`, `features`, `disabled`, `dimension`, `test_origin`,
`environment`), every harness fault, the players, the await, and per mode
the copies -- each with its hash and the wire evaluator's set as the game
iterated it at its reference -- the clusters, or a sweep's answers, one a
case in the order asked. A copy's events say what each step found, each key
written only where it has something to say, so a copy holding no block
entity and no entity comes back as it did before items came: a `put` its
`done`, what it `found`, what the slot held `before`, and `why` where it was
not done; a `record` at a container and a `holds` condition the container's
`items`, `{id: count}`; a `loose` and a box condition the box's `loose`; a
`wake` its `contents`; and a copy's `_placed` snapshot the `entities` it
placed, each `{id, pos, nbt}`, as the template places them, each with a
`UUID` the level gave it.

#### Entities, players, the world and the clock (H1)

The harness change H1 (designed 2026-12-13 in the notes,
`later/harness/DESIGN.md`) gave the driver what tranches B to E of the
machine catalog need: entities as things a case makes, keys and counts,
a mock player, the world round a case (a biome, a structure start, a
fluid, another dimension) and a clock that runs. **Rule 2 of the change:
none of it runs for an input that does not ask for it.** An input
(`in/<id>.json`) may carry four plan fields, read once by
`Copies.readPlan` (`game_harness.PLAN_FIELDS`, merged into the input only
where set, so a committed case's input still holds its nine keys):

| field | default | what it turns on |
| --- | --- | --- |
| `entities` | false | entity keys, the entity ops, the per-call escape guard and the end sweep |
| `reach` | 0 | how far a step's cells may lie past the box: `reach` each way and up, `min(reach, 4)` down (the copy's *claim*); 0 to 192 (`MAX_REACH`). The reach's chunks are forced with the copy's, appended after the list the pristine loop makes |
| `explosive` | false | an explosive block, item or entity type in the layout or a step (the driver's three lists, `EXPLOSIVE_TYPES` and the block and item lists beside it, which `scenario.EXPLOSIVES` copies); refused without `entities`, since a charge is an entity and the end sweep takes it |
| `clock` | false | the `clock` condition, every event's `detail` stamped with `clock` and `game_time`, and turn-taking |

Every statement H1 added runs under a plan field, under an op no committed
case names, or under a field no committed step carries; four loosened
refusals and three empty hooks (`sweep()`, `stampClock()`, `handOn()`,
each `Copies` override's first statement its guard, pinned by text in
`tests/test_bench_driver.py`) are the only reach past that, and
`LevelStage.Asks`, which extends `Bench.Execution`, runs none of them.
`PROTOCOL` stays 2. A new op or field named by an input without the field
it needs is refused by name before placement (`needsEntities`); so is an
explosive without `explosive`, a `clock` condition without `clock`, an
entity type that is not a whole id (`zombie` for `minecraft:zombie`), and
a cell past the reach.

The new ops, each documented at its method in `Bench.java`:

| op | what the game is asked | needs |
| --- | --- | --- |
| `spawn` `{name, at, nbt, count, finalize, free_will, rebase}` | entities made from the tag at the cell's floor center, as `/summon` makes one, keyed `spawned:<name>[:i]`; `free_will: false` is `Mob.removeFreeWill` (it keeps its body and loses its goals), `finalize` hands it `finalizeSpawn`, `rebase` adds the game time and the copy's position to the paths it names. The driver adds nothing to the tag. A stimulus | `entities` |
| `count` `{name, entities: filter, xp}` | the live entities a filter matches (type as an id, `#tag` or `category:<name>`; a box; a key; `resting`, `baby`; NBT paths), recorded with `count`, `by_type`, `keys` and `considered`; with `xp`, every experience orb's value summed | `entities` |
| `discard` `{filter}` | what the filter matches discarded, each with its riders. A stimulus | `entities` |
| `player` `{at}`, `{remove: true}` | the copy's one mock player stood at the cell, each move registered with the chunk map, and taken off the server's list as the execution ends (`release()`) | `entities` |
| `hurt` `{filter, amount, by}` | `LivingEntity.hurtServer` for each match, `by` the player's attack, `fall` or `generic`. A stimulus | `entities` |
| `use_item` `{at, item, face}` | the item set in the player's main hand and used as a player uses it, the clicked cell `at.relative(face)`. A stimulus | `entities` |
| `ride` `{key}`, `{dismount: true}` | `Entity.startRiding` of the copy's player. A stimulus | `entities` |
| `effect` `{id, ticks, amplifier}` | a mob effect on the copy's player, a stimulus; a copy with no player stood is a harness fault naming it (`playerOf`) | a stood player |
| `raid` `{at}` | `Raids.createOrExtendRaid` of the copy's player at the cell: the raid or null, and whether the level calls the cell a village. A stimulus | `entities`, a stood player |
| `place` `{at, state}` | a block state set with `Block.UPDATE_ALL`. A stimulus | none |
| `biome` `{biome, from, to}` | the biome filled through `FillBiomeCommand.fill`, a chunk column and 64 rows at a time, `ERROR_NO_BIOMES_SET` read as `set: 0`. Setup | none; a box past the copy needs `reach` |
| `structure` `{id, from, to}` | a `StructureStart` added over the box, so the spawn rules find it (a borrowed `NetherFortressPieces.BridgeStraight`: `StructurePiece.createTag` writes a piece's id from the frozen `BuiltInRegistries.STRUCTURE_PIECE`, so a piece type of the harness's own could not be saved; javap 26.4). Setup | none |

And new fields on old ops: a `wait_until` or `watch` condition
`{entities: filter}` (a count, or `at_least` and `at_most`) and `{clock:
{at_least: T}}` (the overworld clock, absolute, past 24,000 and never
wrapped); `holds` and `loose` with `at_least`/`at_most` beside `count`; a
`wait_until` or `record` naming `entity: <key>` in place of `at`, for a
keyed container entity (a chest minecart), its items totaled as a block
container's are; `snapshot {entities: true, nbt: [paths], brain:
[memories]}`; `sample {entity: <key>}` (the entity's cell and motion, and
the live brain's memories and the flags `panic` and `sleeping`, one bit a
row); `still {entities: [types]}` (above); `record` with exactly one of
`player` (the player, with its `effects`), `raid`, `mobs` (a
`MobCategory` name: the spawn list at the cell), `biome` and `fluid`
(`{id, amount, source}`) -- the spike's `poi` and `spawning` reads were cut,
the owner's list of kept reads naming neither; and `window: "step"` or
`"stimulus"` on any windowed step. An `entities` or `clock` condition
counts its window from its own step, any other from the last stimulus as
before; a step that names `window`, or is such a condition, adds
`window_from`, `timeout` and `expires` to its event, and no other event
changes. The driver counts `spawn`, `hurt`, `use_item`, `ride`,
`effect`, `raid`, `place`, `biome`, `structure` and `discard` as stimuli
(each op's handler sets the copy's `lastStimulus`), and not `player` or
`count`; `scenario.STIMULI` lists `Effect` as one too. The probe's
judgment does not yet agree: its `Effect` branch counts no stimulus,
pinned so in `tests/test_probe_judge_h1.py`, an open fault between the
probe and the driver that no case meets, none having a window right after
an `Effect`.

**Keys.** Under `entities`, an entity the layout placed is keyed
`placed:<x>,<y>,<z>:<type>`, one a step made `spawned:<name>[:i]`, one a
`use_item` made `used:<cell>:<type>`, `#2` on a second match; a copy
writes its `keys` (key to UUID), and an entity bound to no key reads `key:
null`. Only the root of a spawn is bound: its riders are the sweep's
`fresh`, which the probe takes back out (`spawned_riders`).

**Containment.** Each call, under `entities`, each keyed entity still
alive is found by UUID and, the first time it stands outside its copy's
claim, an `escaped` event records its key, cell and tick, the key joins
the copy's `escaped`, and it is discarded there and then with what rides
it (a rider keyed alone outside the claim while its vehicle is inside is
listed and discarded alone, with `riding` naming the vehicle). At the
execution's end the **sweep** discards every entity but a player in the
claim, counted by type under `swept.keyed` or `swept.fresh`; under a
reach, every entity in the copy's forced chunks outside the claim, under
`swept.strays`; every keyed entity still alive anywhere, listed under
`escaped` and discarded; then `swept.alive`, each key looked up again,
which must read 0. Every discard first empties a container entity and
takes what its own discard makes within `MADE_REACH` (2 blocks), up to
`MADE_ROUNDS` (8) rounds, counted under `swept.made`, since
`Entity.discard` drops a chest cart's stacks (`chestVehicleRemoved`,
`Containers.dropContents`, javap 26.4). Under `explosive` a **fuse
guard** scans every primed TNT after each call and again after the steps,
and takes any inside a copy's claim at fuse 10 or less, recording a
`fuse_guard` event (the case's trip, gate 9's to read); one taken outside
every claim is the harness fault `fuse_guard_outside`.

**Turn-taking.** A vendoring run's five repeats start in one batch, and a
later execution's step-0 `time` would rewind the day under the earlier
ones, so the executions of an input planned `clock` run one at a time:
`Copies.TURNS` holds each id's runs not yet finished, an execution is the
turn-holder while its run is the lowest, one not holding the turn waits
before placement (its chunks forced and loading meanwhile, its tick 0 the
tick it is placed), the wait is not charged to its 300 s await
(`await.turn_waited` records it), and `finish()` hands the turn on in a
`finally`, whatever ended the execution.

**Protocol 1** gained `spawn_abs`, `discard_abs` and `hurt_abs`, each the
protocol-2 method handed absolute cells, as `put_abs` is `put`, and
`random_tick_abs`'s bound and `until` props moved with `random_tick`'s.

**The result** gains, per copy and only where there is something to say,
`keys`, `swept` and `escaped`, and per event what each new op found. The
environment's clock is now read by `Level.getOverworldClockTime`, the
clock every environment sets, in any dimension: `getDefaultClockTime`
reads the level's own dimension type's clock, which the nether has none
of, and answers 0 there (javap 26.4; the pilot's P-bench, below).

### `probe_machines.py`

The steward's tool: it compiles the cases, plans where every copy stands,
runs the harness, judges every copy, holds the whole run to eleven gates, and
only then writes. A fault anywhere stops the run with every other fault
listed, and nothing is written.

**What it runs.** `--family bench` is the harness's own self-tests, each
with what it must come out as: `bench.lamp_line` in all eight turns and
hands, its twin with the repeater turned round, an observer at rest under
the wake (`bench.observer_rest`) and one the wake makes fire
(`bench.observer_fires`), `bench.locational`, two pistons racing for one
cell, which must split by site exactly as the hash model says,
`bench.clear_order`, facing south, which must vary exactly as
`predict_clear` says -- a sticky piston pulls a slime block and two granite
on it, the cells they leave are cleared in its `HashMap`'s order, each
observer watching a granite fires as its cell is updated, and the piston
behind the observer whose cell comes first takes the cell between the two,
the other's resolver meeting a moving piston there; the two cells never
share a bucket at an interior site, so the 256 classes split 128 to 128 --
`bench.ticker_race`, two locked hoppers unlocked in one tick racing to push
into a third's one free slot, whose winner in every copy must be the one
`predict_ticker` names from the `(y, x, z)` order a placed structure ticks
its block entities in, its two racers apart along one axis alone, so its
copies show the order along that axis only; `bench.ticker_race_2`, in all
eight turns and hands, which must pass, its racers apart along both axes --
one west of the hopper they race into, one north of it -- so that in four
of its frames `(y, x, z)` and `(y, z, x)` name different winners and every
copy must take the one `(y, x, z)` names, which is what shows that x sorts
before z -- on 2026-11-29, under `--all`, it passed in all eight, ten
copies each, every copy's winner the one `(y, x, z)` names; and the cooldown pair: an idle
hopper written at the
template's `TransferCooldown` of -1, which must fail its wake's
block-entity comparison since the game rewrites it to 0 at its first tick
(`bench.hopper_cooldown`), and one written at 0, which must pass
(`bench.hopper_cooldown_rest`); and the growth pair, facing south, which
the core set's third group added: `bench.random_tick`, which must pass, a
sugar cane on sand beside water grown 40 ticks by `random_tick` -- its
column's third cell still air 30 ticks after the step and a cane at 31,
never before and never after, so a driver that ticked the box twice a
tick, late or seldom fails at `grown`, which nothing else would catch --
then a pumpkin stem grown `until` it has attached, after which nothing in
the box changes for 40 ticks, which shows the growth stopped in the tick
the stem attached (a stop the vendoring run's ten copies witness, one copy
of `--quick` perhaps not); and `bench.random_tick_twin`, the cane alone
with the box grown beside it, which must fail at `grown`. That is 33 cases,
the 31 vendored before the third group and these two.

H1 added 71 more, built in `tools/bench_cases.py` (`builds`, which
`_self_test_builds` appends after the committed 33): **38 rules and 33
twins, 104 cases in all**, every one facing south, each rule a layout of
its own (where a twin differs only in its scenario or environment, or two
rules would share a layout, the later swaps a named inert cell, the floor
under the low corner polished andesite or polished diorite for stone).
Two rules and their twins are positional, `bench.count_range` and
`bench.tnt_duplication`; every other new case runs one copy an execution.
Each holds one thing the change added, and each twin must fail:

| rows | what they hold |
| --- | --- |
| `entity_identity`, `entities_snapshot`, `entity_count`, `free_will`, `entity_holds`, `still_entities`, `entity_sample`, `escape`, `discard_reach` | keys, counts, snapshots and samples of entities, a cart's chest by key, `still {entities}`, an escape discarded where it happened (`escape_twin` planned `trips=("escaped",)`, failing by gate 9 alone), a count and a discard within reach |
| `count_range`, `grow_until_state`, `window`, `long_step` | ranges, a growth's `until` props, a window counted from the step, a wait of 100,000 ticks (`long_step` has a parser twin: 240,001 refused on both sides) |
| `spawn`, `spawn_rebase`, `brain_read` | a spawn read back, a villager's `last_slept` rebased, a villager's live memory `nearest_hostile` and flag `panic` through an open slot (its twin glazes the slot) |
| `discard`, `fuse_guard`, `tnt_duplication` | a primed TNT counted, discarded and its box unchanged; the fuse guard taking it at fuse 10 (`fuse_guard` planned `trips=("fuse_guard",)`, its own twin, expected to fail by gate 9 alone); the duplicator `dup.floor_fan` stroked once in its obsidian shell, at every class |
| `player_near`, `mob_alone`, `player_hurt`, `player_use`, `player_bucket`, `player_ride`, `player_effect`, `raid` | a spawner beside a player; a plain zombie in a playerless case, still there at 200 while the batching rule holds (its twin stands a player 140 off at reach 144 and loses the zombie within 5 ticks); orbs from a player's kill; an item used; a bucket placing a source; a ridden cart; an effect read back with its amplifier; a raid started and read |
| `place`, `place_fluid`, `env_no_conversion`, `biome`, `biome_box`, `nether_copy`, `env_night_spawn`, `env_turning`, `clock_wait`, `structure` | a block placed, a fluid read, `no_conversion` (a source between two sources stays flowing), a biome filled and read, a fill past 32,768 blocks, the lamp line in the nether, a monster at night over `mushroom_fields`, a detector under a turning clock, `AwaitClock(18000)` from 12000 met at tick 6,000, and a fortress start with its wither skeleton in the nether under `night_spawn` |
| `format4_entities` | a dispenser firing a rocket out of the box under format 4's steps alone: gate 9's second clause is its check in every run, and the pilot held its record to the pristine driver's |

The five rules with no game twin are `fuse_guard` (its own),
`discard_reach` and `long_step` (parser twins), `player_ride` (its other
half is in the case) and `format4_entities`. In the pilot's P-bench
(2026-12-13, below) all 104 gave their expected verdict and gate 9 read
`47 cases contained, 2 tripped as built`, the two `fuse_guard` and
`escape_twin`. `--family parts` is `craft.build.machines.rigs`, the 146
rig cases, rigs and twins together, in the identity frame: the 54 of the
parts that carry a signal and the 92 of those that hold or carry items.
`--family motion` is the 50 piston rigs of `rigs.motion_cases()`, rigs and
twins together, in the identity frame -- a piston and a sticky piston
pushing out of each side, a line of twelve and of thirteen, a piston held
by obsidian and by a chest, slime and honey carrying, a piston fed past
its own cell, a jammed piston, and the four outcomes of a sticky piston's
pull in five rigs -- each written on `Still` and `Snapshot`, so its poses
are what gate 8 replays. No motion rig declares a stroke; in its place
three hand tables stand beside the rigs in `craft.build.machines.rigs`,
literals the probe holds a run to before anything is vendored and
`tests/test_motion_runs.py` (`MotionRigTests`, `HeldReplayTests`,
`BridgeRunTests` and their neighbors) holds the vendored records to after:
`MOTION_TRAVELS`, every pose of each of the 50 and the travels the game
must show there (gate 8); `MOTION_HELD`, the travels the game refuses,
each with the reason and cell the model must give, asked of the layout as
placed (gate 8); and `MOTION_TWIN_FAILS`, the step, cell and finding every
copy of each twin must first fail at (gate 3). `--rule NAME` is a catalog
rule's samples, all its cases in all eight turns and hands (`--rule
LampSwitch`, `--rule HopperRun`, `--rule RetractableBridge`, `--rule
ItemSorter`, `--rule PistonDoor`, and the core set's first group, `--rule
ObserverTap`, `--rule NightLights`, `--rule SwitchedLights`, `--rule
RepeaterClock`, `--rule HopperClock`, `--rule DaylightClock`, and its
second, `--rule HatchEntrance`, `--rule HiddenDoor`, `--rule PistonDoor3`,
`--rule CombinationLock`, and its third, `--rule SmelterArray`, `--rule
CaneFarm`, `--rule GourdFarm`, and its fourth, `--rule FlyingMachine`,
`--rule SevenSegment`, and the later track's fifth group, `--rule
JebDoor`, `--rule VaultDoor`, `--rule PaintingDoor`, `--rule BookKey`, and
its sixth, `--rule TFlipFlop`, `--rule MemoryArray`, `--rule Ram`, `--rule
Calculator`, and its seventh, `--rule PistonElevator`, `--rule
PistonDoor4`, `--rule PistonBolt`, and its eighth, `--rule NoteSequencer`,
`--rule FireworkShow`, `--rule BambooFarm`, and its ninth, `--rule
DropperElevator`, `--rule PistonHarvester`, `--rule CartStation`, `--rule
TradingHall`, and its eleventh, `--rule UnloadStation`, `--rule
StorageHall`, `--rule Bomber`, and its twelfth, `--rule ItemStream` and
`--rule BubbleLift`, its thirteenth, `--rule BubbleElevator` and `--rule
WaterHarvestField`, its fourteenth, `--rule ChickenCooker`, `--rule
CrammingPen` and `--rule ShearStation`, its fifteenth, `--rule
HoneyStation` and `--rule TreeFarm`, its sixteenth, `--rule
SpawnerGrinder` and `--rule MobTower`, its seventeenth, `--rule
IronFarm` and `--rule PortalGoldFarm`, and its eighteenth, `--rule
Alu`), or every case whose rule id is NAME (a part or
piston rig, `bench.lamp_line`, `lamp_switch`), `--facing` and `--mirrored`
narrowing its frames; `--family` of a catalog family runs that family
(`adders`, `amenities`, `bamboos`, `canes`, `bolts`, `bookkeys`, `clocks`,
`displays`, `doors`, `doors3`, `doors4`, `droppers`, `entrances`,
`flipflops`, `flyers`, `gourds`, `halls`, `harvesters`, `itemways`,
`jebs`, `lifts`, `lights`, `locks`, `memories`, `notes`, `paintings`,
`pistons`, `rams`, `sensors`, `shows`, `smelters`, `sorters`, `stations`,
`vaults`, and the later track's eleventh and twelfth groups' `bombers`,
`bubbles`, `stores`, `streams` and `unloads`, its thirteenth's
`elevators` and `fields`, its fourteenth's `cookers`, `pens` and
`shears`, its fifteenth's `apiaries` and `timbers`, its sixteenth's
`grinders` and `towers`, its seventeenth's `ironworks` and `portals`, and
its eighteenth's `alus`), vendoring it alone where it
is not a development run: it composes `proven.py` from every committed
fixture with the family it ran, and gate 5 meets no committed record for a
new family, so `--family doors` and `--family sorters` each wrote their
own fixture and left the six before them byte for byte, and `--family
sensors`, `--family lights` and `--family clocks`, in that order on
2026-11-30, theirs, leaving the eight before them byte for byte, and
`--family entrances`, `--family doors3` and `--family locks`, in that
order later that day, theirs, leaving the eleven before them byte for
byte, and on 2026-12-01, once `--all` had run the fourteen committed
families again under the driver the third group's growth step changed,
`--family smelters`, `--family canes` and `--family gourds`, theirs, and
`--family sorters`, which added the sorter's tiling keys to `sorters.json`
and moved no verdict, trace or measure of it, each leaving every other
family byte for byte, and `--family flyers` on 2026-12-01 and `--family
displays`, finishing on 2026-12-02, theirs, leaving the seventeen before
them byte for byte, since the fourth group added no driver step, and on
2026-12-09 `--family jebs`, `--family vaults`, `--family paintings` and
`--family bookkeys`, in that order, theirs, leaving the nineteen before
them byte for byte, since the later track's fifth group added none either,
and later that day `--family flipflops`, `--family memories`, `--family
rams --heap 24G` and `--family adders --heap 24G`, in that order, theirs,
leaving the twenty-three before them byte for byte, since the sixth group
added none either, and on 2026-12-10, after the 26.4 rerun, `--family
lifts`, `--family doors4` and `--family bolts`, in that order, theirs,
leaving the twenty-seven before them byte for byte, since the seventh
group added none either, and on 2026-12-11 `--family notes`, `--family
shows` and `--family bamboos`, in that order, theirs, leaving the thirty
before them byte for byte, since the eighth group added none either, and
on 2026-12-14, after H1's `--all` had run every family under the frozen
driver, `--family droppers` and `--family harvesters`, in that order,
theirs, leaving the thirty-three before them byte for byte, since the
ninth group used the driver as frozen, and on 2026-12-15 `--family
stations` and `--family halls`, in that order, theirs, leaving the
thirty-five before them byte for byte, since the tenth group used it as
frozen too, and on 2026-12-20 `--family unloads`, `--family stores --heap
24G` and `--family bombers --heap 24G`, in that order, theirs, leaving the
thirty-seven before them byte for byte, and later that day `--family
captures`, which wrote the capture fixture and `captured.py` and neither a
family fixture nor `proven.py`, then `--family bubbles` and `--family
streams`, theirs, leaving the forty before them byte for byte, since the
eleventh and the twelfth groups used the driver as frozen too, and on
2026-12-22, after the 26.4.1 rerun, `--family elevators` and `--family
fields --heap 24G`, in that order, theirs, leaving the forty before them
byte for byte, since the thirteenth group used it as frozen too, and on
2026-12-23 `--family captures` again, for the cooker's trough, then
`--family pens`, `--family shears --heap 24G` and `--family cookers --heap
24G`, in that order, theirs, each leaving every other family fixture
byte for byte, the forty-four committed before them among them, since
the fourteenth group used the driver as frozen too, and later that day
`--family apiaries` and then `--family timbers --heap 24G`, theirs, leaving
the forty-seven before them byte for byte, since the fifteenth group did as
well, and on 2026-12-24 `--family captures` again, for the grinder's sump,
then `--family grinders` and `--family towers --heap 24G`, in that order,
theirs, leaving the forty-nine before them byte for byte, since the
sixteenth group did too, and on 2026-12-27 `--family captures` again, for
the iron farm's sluice and the portal farm's race, then `--family ironworks`
and `--family portals`, in that order, theirs, leaving the fifty-one before
them byte for byte, since the seventeenth group did as well, and on
2026-12-31 `--family alus`, its own, leaving the fifty-three before it byte
for byte, since the eighteenth did too. **A driver
change is vendored in that order**: `--family` cannot vendor until every
other fixture names the driver it runs (`prelaunch_faults`), so after a
change to `Bench.java` the committed families go first, together, by
`--all`, and each new family after, by its own run, so a new family that
fails costs its own run and nothing else; `--all` runs every family once:
`bench`, `parts`, then `motion` and the catalog's families in name order.
ItemSorter's cases are its sorters of one, two and three kinds,
`item_sorter_1` to `item_sorter_3`, which must pass, and the one-kind
twin, every repeater turned round, which must fail; PistonDoor's the door
and its twin, its lower west piston not sticky; each in all eight turns
and hands, and neither with a cross. **The three families of the core
set's first group**, lighting and clocks, have no cross either, every
sample on stone (the night lights have no casing), each in all eight turns
and hands: `sensors` is ObserverTap watching north, up and down and their
twins, 48 cases; `lights` is NightLights of one and five lamps, each asked
`noon`, `midnight` and `night`, their twins asked `noon` and `midnight`,
and SwitchedLights of four lamps and its twin, 96 cases; and `clocks` is
RepeaterClock at delays (1, 1) and (4, 4), HopperClock of one and five
items, each with its twin, and DaylightClock's `daylight_clock` (`noon`,
`dusk`), `daylight_clock_night` (`midnight`, `dawn`) and
`daylight_clock_twin` (`dusk`), 104 cases. A scenario sets the clock only
as its first step (`scenario._at_rest_rule`), since a case's executions
run staggered in one level with one clock, and a case that sets it stands
in a batch of its own, every batch's environment putting the clock back at
6000: a dry run plans the `lights` family's 96 cases in 55 batches a
launch and the `clocks` family's 104 in 44. LampSwitch's and HopperRun's
cases are the rule, its twin and its cross (`lamp_switch_cross`,
`hopper_run_cross`: the rule on its casing's second class member, which
must pass as the rule does), and RetractableBridge's the bridge and its
twin, each in all eight turns and hands.

**The three families of the core set's second group**, doors and lock,
have no cross either, every sample on stone, each in all eight turns and
hands: `entrances` is HatchEntrance of width 1 in iron and in oak and of
width 2 in iron, and HiddenDoor, each with its twin, every case asked
`toggle`, 64 cases; `doors3` is PistonDoor3 and its twin, asked `toggle`,
16; and `locks` is CombinationLock at its seventeen (dial, key) pairs --
`opens` at the three equal ones, 0, 3 and 7, and `refuses` at the
fourteen adjacent ones -- and its twin, asked `opens` at (0, 0), 144. No
bench step turns an item frame, so each pair is a layout written at its
turns and the lock's proof a truth table of them. PistonDoor3 declares no
stroke, so its scenario takes no snapshot after a `Still` and gate 8
replays nothing of it; the hidden door's two strokes it replays. A dry
run plans the three in 8, 16 and 15 batches a launch.

**The three families of the core set's third group**, smelter and farms,
have no cross either, every sample on stone, each in all eight turns and
hands and each a tiling at counts 1, 2 and 3: `smelters` is SmelterArray
of one, two and three furnaces and its one-unit twin, asked `smelt`, 32
cases, none positional, one copy an execution; `canes` is CaneFarm of one,
two and three columns asked `harvest`, of two and three asked `staggered`,
and its one-column twin asked `harvest`, 48 cases; and `gourds` is
GourdFarm as a pumpkin and as a melon farm of one, two and three units and
the one-unit pumpkin twin, each asked `harvest`, 56 cases. Every farm case
grows its box by `random_tick`, so it is judged on its assertions alone,
and gate 5 holds its verdict and not its trace. A failing record whose
trace is chance keeps every group of copies it split into up to
`CHANCE_GROUPS`, ten, and past that only the groups its listed failures
were met in (`recorded_groups`), saying how many it split into
(`groups_met`): the gourd farm's twin, whose stem fruits on a random tick,
left 721 to 821 traces a frame of 2,720 copies in the committed run (673
to 809 in the family's first), every one failing at
`cut0_0`, and kept whole they made the first `gourds.json` 72.6 MB, 65.2
MB of it traces that said only when a stem happened to fruit. Every
committed record of that kind before it split into ten or fewer. A dry run
plans the three in 4, 11 and 13 batches a launch.

**The two families of the core set's fourth group**, flying machine and
display, have no cross either, each in all eight turns and hands, every
case at all 256 hash classes and 16 seamed residues, since each holds a
piston or dust: `flyers` is FlyingMachine of every heading -- level, up and
down -- in slime and in honey at distances 1, 2 and 3, eighteen layouts,
and the level slime machine's twin at distance 3, its lead half's piston
plain, every case asked `trip`, 152 cases, the eighteen a tiling at counts
1, 2 and 3 each heading and sticky block, six tilings; and `displays` is
SevenSegment on stone and its twin, segment `g`'s output block of glass,
asked `count`, 16 cases. Every step of either is one the bench had (`Use`,
`Still`, `Snapshot`, `Expect`, `Unchanged`, `Wait`, `Wake`), so the driver
did not change and neither family moved another. A flyer's `trip` takes
`Snapshot("out_1")` and `Snapshot("back_1")` in the tick each `Still` is
met, its **flight poses**, which gate 8 replays the declared flights
between (8.11, above); a display's reads are its `Expect`s, each `SETTLE`
ticks after a lever and never within a window. A dry run plans the two in
37 and 38 batches and in 16 a launch.

**Where the copies stand.** Each case is a token test whose copies the
driver places at planned positions: a layout holding dust or a piston at
each of the 256 interior hash classes -- sixteen rows of sixteen at an odd
pitch -- and 16 seamed residues, 272 copies an execution; any other layout,
which meets no position-ordered collection, once an execution. Every
execution is shifted by `(250, 0, 2182)`, exactly 2^21 of hash, so a class
runs at ten places over five repeats in each of two launches. The copies
stand on the flat test world's floor; cases are batched by test environment,
at most `50 // repeats` cases and 6,000 forced chunks a batch, a case that
sets the clock in a batch of its own. Mock players stand where
`PLAYER_REACH` says fresh chunks need them, which `--calibrate` measures:
`"none"` since 2026-11-23, every cluster having come ready with no player in
the level.

**Planning for entities** (H1; `plan_sweep`, `plan_launch`,
`runnable_faults`, `launch_bound`). A case's scenario plan
(`scenario.Plan`, API.md) says what it needs; the planner reads it so:

- *Batches* are by `(environment, dimension)`. The pass that numbers them
  takes, each in planning order, the cases that set no clock and stand no
  player, then those that stand a player, then those that set the clock,
  so a list with no player case is batched exactly as before. A batch's
  cases **all stand a player or none does**, and at most
  `PLAYERS_PER_BATCH` (16) players stand in one. Why: `Mob.checkDespawn`
  (javap 26.4) runs for every mob every tick, `NoAI` or not; with no
  player in the level it does nothing, and with one anywhere a monster
  that is not persistent is discarded at once where the nearest player is
  more than 128 off (its category's despawn distance), and by a chance of 1
  in 800 a tick once it has idled 600 ticks more than 32 off. Regions
  stand `CASE_GAP` (128) apart and more, so another case's player is
  always "more than 128 off": a plain zombie in a playerless case would be
  gone on its first tick or not by which cases shared its batch.
  `bench.mob_alone` and its twin hold the rule (below). A case that stands
  its own player keeps its monsters within 32 of it, spawns them
  persistent, or counts them by a range.
- Three kinds of case stand **alone in a batch**, as a clock-setting case
  always has: a `turning` case (its executions take turns), an
  `explosive` case (so one guard meets one case's charges), and a case
  that fills a biome past its own box.
- *Reach spaces the copies.* A case's region is its claim, `CASE_GAP`
  measured from the box grown by its reach; the z stride grows by twice
  the widest reach in the launch (unchanged at reach 0, every committed
  case's); two copies whose claims meet, or a reaching copy whose forced
  chunks another copy forces, are refused by name before any launch, since
  the end sweep takes what stands in a reaching copy's forced chunks as its
  own strays. A positional case with a reach, or one that stands a player,
  is refused.
- `runnable_faults` refuses, before any launch: a layout or scenario
  holding an explosive without `plan.explosive`; an explosive case whose
  layout does not wall its charge in obsidian on all six sides of its box
  (the owner's "behind obsidian"); a playerless case whose layout holds a
  monster stored without `PersistenceRequired`; and a clock case whose
  steps' ticks times its repeats pass `TOKEN_MAX_TICKS / 2` (500,000),
  since a waiting execution's ticks count against the runner's own
  timeout.
- `launch_bound` gains `LAUNCH_SECONDS_PER_SERIAL_TICK` (0.05 s, a server
  held to 20 ticks a second) for every tick a clock case's executions run
  one after another, so a launch of serial cases is not stopped as hung.
- `deterministic_required` and `trace_by_chance` are true, beside their
  older clauses, of a scenario holding a `Spawn`, a `Stand`, a `Raid`, a
  `Structure` or a range (`at_least`/`at_most`, how a scenario says a count
  is chance), and of an environment that spawns, turns or ticks: such a
  case is judged on its assertions, and a rerun holds its verdict and not
  its trace. `normalize` leaves every `detail` object out and sorts a
  snapshot's entities by `(key or "", type, cell, the listed paths)`, so
  two unkeyed entities in the level's order make one trace.

**Judgment.** Each copy is normalized to its trace -- what the game did at
each scenario tick, at the layout's cells, its position and the run's
identity left out. A copy holds when every assertion of the scenario holds,
every lever or button it worked was there, and its wake changed exactly the
cells asked; a put the game would not take from a player is the case's
failure, as a use that met no lever is, a `Holds` holds where the
container's items, totaled by id, give its count, and a `Lying` the same of
the item entities in its box; a `Still` holds where the box came still
within its window, and measures the ticks from the stimulus to the first of
its two still readings wherever its first reading was taken at or before
the stimulus or showed the box still moving, its measure unknown where that
first reading came after the stimulus and was already still, and an
unsatisfied one fails as `<n> moving pistons and <p> scheduled ticks` at
its last reading. A case passes when every copy of every
execution held and their traces are one -- or several, where the case may
differ by chance, as `deterministic_required` reads it, each state as the
game loads it: its layout holds an entity; its scenario drops an item,
outside the families of `ONE_TRACE_DROPS`; a
dispenser holds an item or is put one; a dropper faces no container (it
spawns its item, with a random motion); a hopper pushes into a dropper or a
dispenser; a dropper has more than one slot filled or put
(`getRandomSlot` draws among them); or its layout holds a daylight
detector, which reads the sky only on a game tick that is a multiple of 20,
so where that beat falls against the case's ticks is the launch's game time
and a case holds its arithmetic by a `Delay` counted from the detector's
own change; or its scenario grows the box (a `random_tick`), whose random
ticks draw on the level's random -- varies when every copy held but
traces that must be one split, and fails otherwise. The play table is
every property a passing case changed after its wake, less the build's own
(`scenario.NEVER_PLAY`).

**What stops it**, every fault of every gate gathered before it stops:

1. the harness: a server that ran out of memory, as its log says, or
   stopped with no report written; `check_run`, and the dimension, the
   bench's game rules, the clock (6000) and clear weather as each test
   recorded them, and every copy the plan stood judged, so a verdict's
   launches, repeats and copies are the runs there were;
2. placement: every copy's hash, class and wire-set order as the model says,
   and its placed snapshot the layout in its margin state for state, a
   structure void read as the air the game leaves there; every block entity
   the layout holds placed there, readable, with every key and value but its
   `id` as the layout gives it, compared as parsed NBT; and every entity the
   layout holds standing in its cell as `Occupant.read` reads the layout's,
   and no other entity in the box;
3. expectations: a bench or parts case whose verdict is not the one it
   expects, `bench.locational` not split as predicted, a copy of
   `bench.ticker_race` or `bench.ticker_race_2` whose middle hopper took
   another item than `predict_ticker` names, `bench.clear_order` not split
   as `predict_clear` says, a motion rig whose verdict is not the one it
   expects, a motion twin whose first failure in any copy is not the step,
   cell and finding `rigs.MOTION_TWIN_FAILS` names -- `<what>: built to fail
   at <step> on <cell>, and its first failure is <found step> on <found
   cell>: <found>`, since a twin that fails for another reason, a lever that
   popped or a `Still` that timed out, shows nothing of what it was built
   to show -- and in any family a case expected to fail in which any copy
   held. A catalog case expected to
   pass that fails is no fault: it is vendored as the fail it is and printed
   first, under "findings";
4. calibration: the bench's own calibration launches no longer supporting
   `PLAYER_REACH`;
5. same game, same case (`same_case_faults`): a committed case of the
   game being run, at the same pin, frame, scenario and placed layout,
   whose verdict moved, or whose trace moved where that is no chance,
   unless `--replace RULE:FACING[:mirrored]:SCENARIO` names it. The verdict
   is held always; the trace unless `trace_by_chance` is true of the case
   that ran -- its layout holds a daylight detector, or its scenario a
   `random_tick` -- since such a case records one trace where its copies
   happened to agree and none where they did not (`verdict_of`), so its
   trace moving is chance by the tool's own account: the NightLights twins'
   `midnight` records were committed 4 with a trace and 12 without, as the
   detector's beat fell. That is narrower than `deterministic_required`.
   Of the 316 committed records whose case it judges on its assertions
   alone (counted 2026-12-01), the 120 of a detector -- 80 in `lights`, 40
   in `clocks`, 84 of them with a trace before `--all` ran them again
   that day and 81 after -- have their trace free; the other
   196, all of `locks` (144) and `parts`' frame and plate rigs (52), each
   recorded one trace, have never moved, and are held, so a move there is
   news, which `--replace` vendors where it is meant. Every farm case of
   the core set's third group grows its box, and joins the 120;
6. one game, one driver: every fixture composed naming one game, one
   DataVersion, one set of feature flags, one `Bench.java` digest and one
   protocol -- so a change to the driver is a rerun of every family, and of
   `probe_contents.py` before it. A run that vendors nothing prints this
   gate's faults as notes, since it writes none of the fixtures;
7. readback: the composed `proven.py` imported answering every composed case,
   its play table the union of the fixtures', its class table the
   fixtures' classes, and its text, names included, free of the words
   `tests/test_machine_words.py` bars;
8. motion (`motion_faults`), for every case whose scenario has a pose -- a
   `Snapshot` taken in the tick a `Still` ends (`Scenario.poses()`) -- and
   each distinct trace of it: the motion model (`heaton_voxel.craft.motion`,
   imported at the call) is laid on the earlier pose and replays the travels
   the game showed between each two poses -- every piston base whose
   `extended` flipped, `extend` where the later says true, in `(y, z, x)`
   order, by `motion.resolve` and `motion.apply` -- and must leave every
   cell they moved as the game did, the whole canonical state compared (8.3);
   it must call no travel the game made blocked, or unjudged where it
   cannot say (8.2); cells that changed block with no piston seen to move
   are a fault, since a piston that goes out and back between two poses
   shows none (8.1); two travels whose order decides what moves are a
   fault until a rule declares its strokes (8.4); no block may stand
   outside the footprint the hash classes were taken with (8.5) or in the
   inert margin round the layout (8.6); every copy must show the same
   travels at each pose and read the same poses (8.7); a pose whose
   snapshot was not taken one tick after its `Still` was satisfied is a
   fault, since nothing was compared at it (8.8); a motion rig's travels
   must be exactly `rigs.MOTION_TRAVELS`' and a catalog case's declared
   strokes shown, out and, where it returns, back (8.9), which is asked of
   a case whose scenario has no pose too, over no travels, so a
   declaration nothing was compared with fails rather than passing in
   silence (`_unposed_faults`, the motion model not imported); and each travel
   `rigs.MOTION_HELD` says the game refused must be a `Blocked` in the
   model, with its reason and cell, asked of the layout as placed, and its
   partner a `PushSet` (8.10) -- the only hold on `resolve`'s `Blocked`,
   since a travel the game refused leaves nothing to replay; and at a
   **flight pose** -- a pose named for a flight the case's circuit
   declares, `<flight>` or `<flight>_<digits>` -- where no piston flips
   between the poses, so 8.1 to 8.4 do not apply, the declared flight
   replayed by `motion.flight` over a `PlanView` of the pose before, its
   cycle and step, a limit of one cycle more than it declares, compared
   with the game's pose over what 8.3 compares -- the cells whose block
   changed and every cell the model's flight wrote, less the scenario's
   `Pulse` cells, state for state, the first that differs named in `(y, z,
   x)` order with both states, never the whole box, where the lever just
   used and the lamp it lit differ by play -- and, for a case expected to
   pass, the model flying exactly its declared cycles whole to a stop
   (8.11); a twin's torn flight is compared over the same cells, and a
   case expected to pass whose circuit declares a flight no pose shows is
   8.9. The flights travel with a circuit read off a schematic, so the
   bench holds them too. **It never
   passes by comparing nothing**: it counts the poses read, the pairs
   replayed and the travels compared, and a run that judged a case with a
   pose ends `gate 8: <n> travels of <m> cases replayed, <k> still poses
   with none` -- for the motion rigs as written, 79 travels of 50 cases and
   7 still poses with none, and for the bridge 32 travels of 16 cases --
   with `<f> flights, ` before the last count where it replayed one: for
   the flyers, `gate 8: 0 travels of 152 cases replayed, 304 flights, 0
   still poses with none`, both flights of every case; a run
   that judged one and ends with no such line has not run the gate. What
   it does not hold: whether a piston should have moved, which is the rest
   rule's, and a travel the game refused anywhere `MOTION_HELD` does not
   name, which the level stage holds of the resolver. A fault of gate 8
   refuses a vendoring run whatever the case expects, and a twin's poses
   are held as a rig's are.

9. containment (H1; `copy_trips`, `containment_faults`): each copy's
   *trips*, read from its result -- `escaped` (an escaped key, or anything
   under `swept.strays`), `fuse_guard` (an event of that op), `biome:
   <error>` and `raid: <error>` (such an event carrying an error; the
   driver's `raid` writes none today, so the second is reserved), and
   `left: <type>` for each type the sweep found arrive that `plan.leaves`
   does not name (its spawns' riders taken back out). A copy that tripped
   does not hold, its failure `containment: <trip>`. The run is then
   faulted for: a case whose scenario derives `entities` whose copies'
   trips are not exactly `plan.trips`, copy by copy; **a case that names no
   plan field whose copy carries `keys`, `swept` or `escaped`, or any event
   of a new op -- rule 2 as a standing gate over every family, in every
   run, development or not**; a planned copy that recorded no sweep, or
   whose `swept.alive` is not 0; and a planned copy whose discards made
   something (`swept.made`), which the sweep should have emptied first. No
   case is built to meet the last two. A run that judged a planned case
   ends `gate 9: <n> cases contained, <t> tripped as built`; one of the
   families before H1, which plan none, ends as it did.

10. capture (the later track's twelfth group; `capture_faults`,
   `capture_cells`, `tiled_capture`), on every case of the family
   `captures` and no other: each case passes leaving one trace; its
   `settled` snapshot differs from the layout as placed only in cells the
   layout left air or laid as a source, and no cell of its margin is wet
   -- the water left the layout -- or holds anything else than the layout
   left there; every frame's changed cells are frame 0's, each state
   turned by the frame; the frame-0 captures of one rule's tiles -- grouped
   by the rule, its tiles' step and its unit's cells, never by the tiling
   digest alone -- name one tiling digest, or the head or tail says
   something of the count and each count is refused; the least count's
   own copies past the first are its first, since the table keeps copy 0
   alone; and each later count's changed cells are the least count's
   tiled to it by the sources circuit's own `Tiles`. The run ends `gate
   10: <n> captures, <u> units`, a unit each tiling's least count or each
   case with no tiles, and composes the table of them (below).

11. staged (the later track's fourteenth group; `gate11_faults`), on
   every pin and frame a case of which is a declared stage: every stage
   case passed, and every signal case of that layout and frame -- each of
   its scenarios that is no stage -- passed **leaving one trace**, since a
   stage's stimuli are held met by the signal scenario that ran them at
   every class, one trace standing for every copy; a signal case that left
   two refuses to vendor, naming the case (`fires, a signal scenario of a
   staged frame, passed leaving 2 traces`), where running each stage in
   each trace group waits for a rule that needs it (the design's owner
   question 11). A run that judged one ends `gate 11: <n> staged frames,
   <s> stages`, and composes `proven.STAGED` (below).

**Staged proof** (the later track's fourteenth group). A catalog rule whose
mobs no copy stood sixteen a row at every class could carry declares stages,
`stages()`, `{scenario name: (the steps its mobs stand for, ...)}`, which
`catalog_cases` reads off each sample and `compile_circuit_cases(...,
stages=)` marks (`is_stage`); nothing is derived from a scenario's steps.
Before any launch `stage_faults` refuses, by name, a stage that plans no
entities or is no scenario of its instance, a stage of a layout that is not
positional, a scenario of a positional layout that is no stage and holds a
`Spawn`, a `Stand`, a `Raid` or a `Structure` (no committed case does), a
signal scenario that holds an `AwaitClock` where its layout and frame has a
stage (below), a stage whose stand-ins no signal scenario of its layout
holds -- a `Put` by its cell and item, a `Place` by its cell and canonical
state, a `Use`, a `Press` and a `Pulse` by their cell, count and slot
ignored (`scenario.unmet_stand_ins`) -- and a positional layout whose
passing cases are all stages. A stage is planned one copy an execution at
ten interior classes (`plan_staged`), never through `plan_sweep`, and the
dry run's plan says `a stage` beside it; its record says `"stage": true`, a
key written only where true, so no committed record's bytes move;
`scenario.fixture_verdicts` takes a frame's classes and residues from its
records that are no stage; and `staged_table` composes `STAGED = {pin:
((facing, mirrored, (stage names, ...)), ...)}` into `proven.py`, sorted,
only where a record is a stage, so the generated `Verdict` and every
committed verdict stand as they were and the table's first entry came with
`--family shears`. `scenario.read_local_verdicts` refuses a bench file's
record marked a stage.

**The clock guard** (the later track's seventeenth group, in
`stage_faults`). An `AwaitClock`'s event writes the clock and the game time
into the trace, which no two executions share, so a staged frame's signal
scenario that holds one leaves a trace an execution, and gate 11 asks it
one: the sixteenth group's first `towers` run was refused so after 2,781 s.
Such a run is refused before any launch now, naming the case and what to do
instead: wait in ticks, await the clock in a stage, or, to have the case
stand alone in its batch with its executions in turn, give it
`Plan(environment="turning")`. A stage may hold an `AwaitClock`, and so may
any scenario of a layout and frame with no stage. **The guard is stricter
than gate 11 for a development run, on purpose**: it refuses a `--quick` run
of such a case too, which would itself pass gate 11, since its one
execution's copies share one game time and leave one trace, and so would
say nothing of the vendoring run after it. No committed case is refused.

**The family `captures`** (`capture_cases`, `CAPTURE_RULES`) is each rule of
`CAPTURE_RULES`, `(("streams", "ItemStream"), ("bubbles", "BubbleLift"),
("cooker", "ChickenCooker"), ("grinder", "SpawnerGrinder"),
("ironfarm", "IronFarm"), ("goldfarm", "PortalGoldFarm"))`, the third
since the later track's fourteenth group, the fourth since its sixteenth and
the last two since its seventeenth, reached by module and never through the
catalog, laid as its sources --
every `Part.stream` left out and every `Part.bubbles` a plain source, what a
player lays -- by its classmethod `captures()`, each case asked `capture` (a
`Wake` that settles and must change exactly the cells of water the game
makes, `Snapshot("settled")`, a second `Wake` and `Unchanged("settled",
name="rewoken")`), each to pass, in eight frames: the stream's sources at 1,
2 and 3 units and its twin's, and the lift's at rises 3, 4 and 5 and its
twin's, and since the later track's fourteenth group the cooker's trough
(`ChickenCooker.captures()`, its water and what bounds it, no redstone and
no lava, asked with wakes that settle 40), and since the sixteenth the
grinder's sump (`SpawnerGrinder.captures()`, the room's and the trench's
water and what bounds it, 70 flows, settled over 120), 80 cases and 6 units
as vendored on 2026-12-24. The seventeenth group adds two units, each a
farm's water alone with what bounds it, its first wake settling 120 and its
second 40: the iron farm's **sluice** (`IronFarm.sluice()`, the case
`iron_farm_capture`), the four lanes of its platform, a source and seven
flows each, 28 flows, one count and no tiling; and the portal farm's **race**
(`PortalGoldFarm.race(lanes)`, the cases `portal_gold_farm_race_1`, `_2` and
`_3`), its sheet at 1, 2 and 3 lanes, seven flows a lane, a tiling whose unit
is one lane. With them the family is 112 cases and 8 units, as last vendored,
on 2026-12-27, every flow of the two settled by tick 35. It runs alone:
`family_cases` knows
the name, `--all` does not run it, and `prelaunch_faults` does not ask it
the family fixtures' game and driver, since it composes none of them. It
writes
`fixtures/machines/captured/captures.json` (`capture_fixture_path`),
a fixture of the family fixtures' shape in a directory of its own that
`committed_families()` does not list -- so no capture is a verdict and
nothing of it reaches `proven.py` -- then
`heaton_voxel/craft/build/machines/captured.py` (`compose_captured`), both
read back before either is written (`captured_readback_faults`), and
digests `proven.py` and every family fixture before and after, saying
they stood as they were. A vendoring capture run is refused before its
launch where a rule of `CAPTURE_RULES` has no module
(`capture_missing_faults`). Every run that compiles a rule of
`CAPTURE_RULES` -- `--all`, `--family streams`, `--family bubbles`,
`--family cookers`, `--family grinders`, `--family ironworks`, `--family
portals`, their `--rule`s -- is refused before any launch unless the capture fixture
names its game, driver and protocol and `captured.GAME` its game, saying to run
`--family captures` first (`capture_reader_faults`); gate 6 counts the
capture fixture, and gate 5 holds a rerun capture of one game to its
committed trace. So after a game update or a driver change the order is
`probe_contents.py`, `probe_level.py`, `--family captures`, `--all`.
**The families `streams` and `bubbles`** are ItemStream at 1, 2 and 3
units on stone and its one-unit twin, asked `ride`, and BubbleLift at
rises 3, 4 and 5 and its twin, asked `rise`, 32 cases each in all eight
turns and hands, each a tiling at counts 1, 2 and 3, none positional, one
copy an execution. Each drops a stack, which frees every other family's
case of one trace, and is held to one all the same
(`ONE_TRACE_DROPS`): every development run of their cells had left one,
and the vendoring runs did, one trace a case.
**The families `elevators` and `fields`**, the later track's thirteenth
group's, are BubbleElevator at rises 3, 4 and 5 and its twin at 3, asked
`ride`, 32 cases in all eight turns and hands, a tiling at counts 1, 2 and
3, none positional, one copy an execution, each under a plan with
entities -- a pig of `stock.RIDER` spawned with no free will at each
shaft's entry, swept at the end and held by gate 9 -- and
WaterHarvestField in wheat, asked `harvest` and `unconverted`, the second
under `Plan(environment="no_conversion")`, carrots and potatoes, asked
`harvest`, and its wheat twin, 40 cases, positional, since the field
holds dust, at all 256 classes and 16 seamed residues an execution. **Each
field case stands alone in its batch and its five executions take turns**:
its scenarios open `SetTime(6000)` and `AwaitClock(6000, 0)`, met at once,
since a clock-setting scenario stands alone (`_alone`) and a clock-awaiting
one has its executions run one at a time (H1's `Copies.TURNS`), and
nothing else would keep 1,360 fields draining in one tick under the
65,536 fluid ticks a level runs a tick, which the driver reports as
`overdue`, a harness fault. 40 batches a launch, about 52 s a case: the
field adds about 70 minutes to every `--all`. Its range and its clock steps
make each field case judged on its assertions, its trace free on a rerun,
and its failing twin records keep up to `CHANCE_GROUPS` traces.
**The families `pens`, `shears` and `cookers`**, the later track's
fourteenth group's, are CrammingPen and its twin, asked `crammed`, 16
cases, not positional, one copy an execution, 25 cows spawned with no
free will; ShearStation on stone with one pair and its twin, asked
`fires` at all 256 classes and 16 seamed residues an execution and the
stages `shears` and `grazes` at one copy an execution, 32 cases; and
ChickenCooker on stone and its twin, asked `fires` and `loaded` at every
class and residue and the stages `lays`, `cooks`, `brood` and `boxed` at
one copy, 56 cases, `boxed` standing a player. The two staged families
are held by gate 11. The cooker's circuit does not build until the
captured table holds its trough's unit (`Part.stream` refuses its flow
naming the captures run), and its family is refused before its launch
unless the capture fixture names the run's game and driver
(`capture_reader_faults`), so `--family captures` runs first.
**The families `apiaries` and `timbers`**, the later track's fifteenth
group's, are HoneyStation on stone with one pair of shears and its twin,
asked `fills`, 16 cases; and TreeFarm on stone, asked `fells`, `full` and
`grows`, and its twin, asked `fells`, 32 cases; both positional, at all 256
classes and 16 seamed residues an execution, with no plan, no stage and no
tiling. `grows` gives one cell random ticks until a birch stands in it, at
every class, which wants no mob and no player. The farm's three scenarios
are handed to the planner together, frame by frame, so that no batch holds
two `grows`: 1,360 farms growing at once beside 1,360 of another scenario,
and no `overdue` tick in the vendoring run. A `Grow` frees a case's trace
on a rerun (`trace_by_chance`); `grows` left one trace a frame all the
same, since it reads only at fixed waits and never the tick a tree grew.
**The families `grinders` and `towers`**, the later track's sixteenth
group's, are SpawnerGrinder on stone, asked `falls`, `grinds_zombie`,
`grinds_skeleton` and `kept`, and its twin, asked `falls`, 40 cases, not
positional, one copy an execution, each standing a player and planning
entities; and MobTower on stone, asked `flushes` at all 256 classes and 16
seamed residues an execution and its stages `sweeps`, `noon` and `midnight`
at one copy, and its twin, asked `flushes`, 40 cases, held by gate 11. A
grinder's spawner is placed by its scenario and given its mob by a player's
spawn egg, since no layout holds one. **Every tower case stands alone in its
batch**: `flushes` under `Plan(environment="turning")` with a `SetTime` and
no `AwaitClock`, since a clock wait writes the game time into each
execution's trace and gate 11 wants one trace of a staged frame's signal
case, which a run of one execution cannot show; `sweeps` by the clock it
awaits; and `noon` and `midnight` by filling the surface with
`mushroom_fields` for 128 blocks round, under `noon_spawn` and `night_spawn`
at reach 128, a player at the tower's post for 12,000 ticks. 40 batches a
launch, about 76 minutes the family at a load of 20 to 42. The yield stages
ask one item at least in the chest within 12,000 ticks more, 24,000 from the
lever, and keep what a copy held in the snapshot `yield`; the poorest of the
vendoring run's 160 copies held 3 at 12,000. The grinder's circuit does not
build until the captured table holds its sump, so `--family captures` runs
first.
**The families `ironworks` and `portals`**, the later track's seventeenth
group's, are IronFarm on stone, asked `golems` and `nights`, and its twin,
asked `golems`, 24 cases; and PortalGoldFarm on stone at 2 wide, asked
`falls`, `walks` and `spawns`, at 3 and 4, asked `spawns`, and at 21, asked
`walks` and `spawns`, and its twin at 2, asked `falls`, 64 cases, a tiling
whose count is the width less one. All are in eight turns and hands, none
positional and none a stage, one copy an execution, each planning entities.
Every `nights` case stands alone in its batch and its five executions take
turns, since it sets the clock and awaits it, under
`Plan(environment="turning")`; every `spawns` case stands a player, under
`noon_spawn`. Neither circuit builds until the captured table holds its
water, the sluice and the race, so `--family captures` runs first. These
are the plans `--family ironworks --dry-run` and `--family portals
--dry-run` print (2026-12-27), 10 and 15 batches a launch; the vendoring
runs that day took 191 and 186 s, `gate 9: 24 cases contained, 0 tripped as
built` and `gate 9: 64 cases contained, 0 tripped as built`. After every
`walks` the sweep still finds the last walker to die, or the last two, dead
and not yet removed: the count `dead` reads `isAlive`, which a mob at no
health is not, while the sweep takes every keyed entity that is not
`isRemoved`, and the game removes a dead mob only once its death animation
has run. Over the ten copies of a frame it took 10 such piglins in 15 of the
16 frames and 20 in the other, 21 wide east mirrored, and beside them only
loose items.
**The family `alus`**, the later track's eighteenth group's, is Alu, the
arithmetic unit, on stone at 1, 2 and 3 bits, asked `table`, and at 8, asked
`vectors`, and its twin at 1, asked `table`: 40 cases in eight turns and
hands, a tiling whose count is the width. It holds no dust and no piston, so
none is positional, one copy an execution and ten in all; none is a stage or
plans an entity, and every rule case must leave one trace. Every lever of a
setting is a `Use` with no wait between, so all go in one tick, and every
lamp is read at the tick the rule's `settle` ends and never in a window.

Before any launch it refuses a case the protocol cannot run -- a layout
brought in at another DataVersion than the running game's; a layout holding
an entity no contents value reads, naming the phase that brings it; and
outside the bench a layout whose hoppers act on one container in the order
the game ticks block entities (`scenario.ticker_ordered`), which a world
sets as it loads a chunk and no hash class covers, a tap and a furnace fed
on its three faces excepted (API.md: at most one hopper over it pushing
down, one beside it pushing in and one under it pulling, each reaching
slots no other does, so their order moves the tick an item moves on, by
one, and never where it goes) -- and a plan no stand of
players covers. A piston runs in any family: a layout holding one is
positional, runs at the 256 classes and 16 seamed residues an execution,
and must leave one trace, and gate 8 holds from the game's own snapshots
that no block travels outside its footprint. Every case is built at the running game's
DataVersion, so a new game's first run needs no hand edit of `proven.py`,
but for a layout holding a block entity, which builds only at a DataVersion
`probe_contents.py` has read the game's block entities at: at a new game's,
such a case is refused naming that probe to run first, and a family the
run would compose that holds one is refused before any launch by a run that
would vendor, and noted by one that vendors nothing, which runs what it
picked and keeps that family's committed fixture.

**What it writes.** Only a run of at least five repeats in each of at least
two launches, a positional case sampling at least sixteen seamed residues an
execution -- the defaults -- vendors: every family fixture whose text
changed, then `proven.py` last, each whole to a temporary file beside its
target and renamed over it. The modes that write nothing are development
runs: `--quick` (one launch, one repeat, the sixteen classes of the
diagonal, no calibration), `--launches` or `--repeats` below the vendoring
two and five, `--seams` below the vendoring sixteen (which would narrow
every positional verdict it wrote), and `--dry-run`, which prints the plan
and runs nothing. `--calibrate` measures which fresh chunks come ready with
and without a mock player and writes its table to a temporary file, never
the repository. `--canned` captures one small run --
`bench.lamp_line` facing south, two repeats of two copies -- whole under
`fixtures/machines/canned/`, the input the parser tests read with no game;
`--canned --check` captures it, writes nothing, and names each canned file
the capture would change. Each record a family fixture keeps also says,
where its layout holds a block entity or an entity, what the game was
handed of them (`rendered`, `scenario.rendering_digest`), and, where its
layout is positional, the reference cell of each seamed copy
(`seam_refs`), one for each residue it names, so a residue is held to the
cell it was taken at; where its scenario has a pose, the travels the game
showed at each (`travels`, each a cell and `extend` or `retract`); and
where its circuit marks a casing cell, the circuit's class digest and the
placed layout's (the `"class"` and `"placed_class"` keys, which
`CaseRecord.klass` and `.placed_class` read; a bench file writes neither).
`proven.py` gains `CLASSES` after `PLAYED`: each casing class two or more
pins carry, `CasingClass(members, placed)` -- the pins, sorted, and the
turned class digest at each frame -- which `proof_of` opens to
`equivalent` once two members have passed at a frame. It is not written,
the run refused naming both pins, where two members of a class disagree on
a frame's turned class digest, or where two that both passed at a frame
differ there in their scenario digest or any measure (`class <digest>:
<pin> and <pin> both passed facing <frame> and did not do the same thing:
<what>`): two blocks of one Java class with the same facts can show only
that they did the same thing, and the composer asks it before anything is
written. `--heap SIZE` gives every launch's server that `-Xmx` -- a whole
number and `M` or `G`, `SERVER_HEAP` (16G) by default -- and moves no
verdict, so any value vendors. Each launch's server is stopped once it
runs past the bound its plan gives it (`launch_bound`): the harness's own
`game_harness.TIMEOUT`, 1,800 s, inside which every small launch has run,
and 0.03 s a forced chunk and 5 s a batch more, which the launch line and
the dry run print -- a bound against a server that hangs, never a measure,
since a launch that finishes reads the same at any bound. Before it the
harness's fixed 1,800 s stood for every launch, and the first `--all` of
the core set's third group, 194 batches and 363,402 chunks a launch, was
stopped at it in both launches with about half its cases back. Exit 0 when written, or when a development
run met no fault, or every canned file a check captured stands as it is; 1
when refused.

**Times measured** on 2026-11-23, every run through one game lock on an 18-core
machine shared with other work:

| run | took | what ran |
| --- | --- | --- |
| `--calibrate` | 11 s | two calibration launches, 20 fresh chunks forced; every cluster ready |
| `--family bench` | 303 s | two calibration launches, then two of 147.8 s and 142.1 s, 2 batches each, 10,727 and 10,829 chunks, no players (73 to 76 chunks a second, startup and save counted in): 12 cases |
| `--canned` | 6 s | one launch, the server 5.2 to 5.4 s, 7 chunks; byte for byte when captured again |
| `--family parts` | 122 s | two launches of 62.2 s and 58.7 s, 6 batches each, 2,152 and 2,021 chunks: 54 cases, 5,960 copies |
| `--rule LampSwitch` | 637 s | two launches of 322.8 s and 299.6 s, 8 batches each, 38,431 and 38,751 chunks (119 to 129 chunks a second): 16 cases, 43,520 copies |
| `--family bench --quick` | 23.0 s | a development run, 487 chunks, before the calibration set `PLAYER_REACH` |

Run again the same day after the build review's fixes, each composed what
it had written before byte for byte, so nothing was written: `--calibrate`
12 s, every cluster ready; `--family bench` 344 s, launches of 159.4 s and
171.1 s; `--canned` 6 s; `--family parts` 109 s, launches of 55.4 s and
52.3 s; `--rule LampSwitch` 506 s, launches of 228.9 s and 263.6 s.

Phase 2's runs, the same way (2026-11-24 and 2026-11-28; none of the
development runs waited for the lock, and none wrote a file):

| run | took | what ran |
| --- | --- | --- |
| `--family bench --quick` | 22.6 s (11-24), 21.1 s (11-28) | one launch, 1 batch: 22 cases, 363 copies, 527 chunks forced, no players; every execution ready 5.9 to 13.1 s after its first pump |
| `--canned --check` | 7.6 s | one launch, 1 case, two repeats of two copies; every canned file as it stands |
| `--family parts --quick` | 61.0 s | one launch, 3 batches: 146 cases, 1,014 copies, 1,387 chunks |
| `--rule HopperRun --quick` | 7.9 s | one launch, 1 batch: 16 cases, 16 copies, 56 chunks |
| `--all` | 1,191 s | two calibration launches of about 4 s, then two of 570.1 s and 550.5 s, 26 batches each, 69,797 and 69,571 chunks (122 to 126 chunks a second), no players: 200 cases, 151,050 copies; wrote all four families and `proven.py` |
| `--canned` | 5.9 s | one launch, 4 copies; all eight files byte for byte when captured again |

The first `--all`, the same morning, took 1,345 s and wrote nothing: its
first launch ran out of heap at the 4G it was then given, straight after
six heavy batches in a row, exited 0 with no report, and the run refused on
its 396 harness faults. Every launch has had `SERVER_HEAP`, 16G, since, and
neither launch of the second `--all` ran more than four heavy batches in a
row.

Phase 3's runs, all on 2026-11-29 and none waiting for the lock. Each
`--quick` run was made before the build's first review and again after it,
the second set beginning the freeze, and the bench's once more before
those; none wrote a file. No family was run whole on its own: `--all` ran
them together.

| run | took | what ran |
| --- | --- | --- |
| `--family bench --quick` | 31.9 s, 29.7 s, 28.4 s | one launch, 1 batch: 31 cases, 403 copies, 608 chunks forced, no players |
| `--family motion --quick` | 82.3 s, 77.4 s | one launch, 1 batch: 50 cases, 1,600 copies, 1,793 chunks; ending `gate 8: 79 travels of 50 cases replayed, 7 still poses with none` |
| `--rule RetractableBridge --quick` | 29.4 s, 27.0 s | one launch, 1 batch: 16 cases, 512 copies, 602 chunks; ending `gate 8: 32 travels of 16 cases replayed, 0 still poses with none` |
| `--family parts --quick` | 69.4 s, 61.5 s | one launch, 3 batches: 146 cases, 1,014 copies, 1,387 chunks |
| `--rule LampSwitch --quick` | 54.9 s, 51.5 s | one launch, 1 batch: 24 cases, 768 copies, 1,875 chunks |
| `--rule HopperRun --quick` | 11.1 s, 10.2 s | one launch, 1 batch: 24 cases, 24 copies, 88 chunks |
| `--canned --check` | 7.3 s | one launch, the server 6.6 s, 7 chunks, two repeats of two copies; every canned file as it stands |
| `--all` | 2,428.7 s | two calibration launches, every cluster ready, then two of 1,183.7 s and 1,144.8 s, 42 batches each, 144,246 and 144,012 chunks (122 to 126 chunks a second), no players, at the 16G heap with no fault: 291 cases, 355,210 copies; wrote all six families and `proven.py`, ending `gate 8: 111 travels of 66 cases replayed, 7 still poses with none` |
| `--canned` | 11.7 s | one launch, the server 11.0 s, 4 copies, 7 chunks; all eight files byte for byte when captured again |

The first two machines' runs, all on 2026-11-29, each through the game lock
on the same machine, shared with other agents' work. Each family was vendored by its own run, not by `--all`, and no family
fixture before them was written.

| run | took | what ran |
| --- | --- | --- |
| `--family doors --quick` | 79 s | one launch of 77.6 s, 1 batch: 16 cases, 512 copies, 749 chunks; ending `gate 8: 128 travels of 16 cases replayed, 0 still poses with none` |
| `--family sorters --quick` | 141 s | one launch of 137.6 s, 1 batch: 32 cases, 1,024 copies, 1,387 chunks |
| `--family doors` | 844 s | two launches of 395.4 s and 423.3 s, 4 batches each, 18,005 and 18,111 chunks, no players: 16 cases, 43,520 copies; wrote `fixtures/machines/doors.json` (496,614 bytes) and `proven.py`, ending `gate 8: 128 travels of 16 cases replayed, 0 still poses with none`; the design had guessed about 6 minutes |
| `--family sorters` | 2,263 s | two launches of 1,210.4 s and 969.0 s, 9 batches each, 33,876 and 34,063 chunks, no players, at the 16G heap with no fault: 32 cases, 87,040 copies; wrote `fixtures/machines/sorters.json` (911,743 bytes) and `proven.py`, no gate-8 line, since no sorter case has a pose; the design had guessed about 20 minutes |

A sorter case runs about 900 ticks of game time against a door's 30, which
is likely most of why its family took nearly three times the door's for
twice the cases.

The core set's first group's runs, all on 2026-11-30, each through the game
lock on the same machine, shared with other agents' work, none of them
waiting for it. Each family was vendored by its own run, in the order
below, and no family fixture before them was written; the dry runs, which
start no game, planned 48 cases in 5 batches a launch, 96 in 55 and 104 in
44.

| run | took | what ran |
| --- | --- | --- |
| `--family sensors --quick` | 13.5 s | one launch of 12.7 s, 1 batch: 48 cases, 184 chunks |
| `--family lights --quick` | 42.7 s | one launch of 41.6 s, 49 batches: 96 cases, 868 chunks |
| `--family clocks --quick` | 117.3 s | one launch of 115.3 s, 26 batches: 104 cases, 3,727 chunks |
| `--family sensors` | 70.5 s | two launches of 34.4 s and 34.9 s, 5 batches each, 443 and 299 chunks, no players: 48 cases, 480 copies; wrote `fixtures/machines/sensors.json` (246,729 bytes) and `proven.py`; the design had guessed about 3 minutes |
| `--family lights` | 380.8 s | two launches of 183.1 s and 190.0 s, 55 batches each, 14,039 and 13,962 chunks, no players: 96 cases, 44,320 copies; wrote `fixtures/machines/lights.json` (544,992 bytes) and `proven.py`; the design had guessed about 15 minutes |
| `--family clocks` | 1,635.8 s | two launches of 778.3 s and 796.3 s, 44 batches each, 94,415 and 94,623 chunks, no players, at the 16G heap with no fault: 104 cases, 174,480 copies; wrote `fixtures/machines/clocks.json` (1,709,647 bytes) and `proven.py`, which then held 523 verdicts over 243 layouts; the design had guessed 45 to 70 minutes |

No run of the three writes a gate-8 line, since no case of theirs has a
pose. The clocks family's 64 lever-clock cases stand 2,720 copies each,
dust being in every one of them, against the daylight clock's 10 -- most
of its copies and chunks.

The core set's second group's runs, all on 2026-11-30, each through the
game lock on the same machine, shared with other agents' work, none of them
waiting for it. Each family was vendored by its own run, in the order
below, and no family fixture before them was written; the dry runs, which
start no game, planned 64 cases in 8 batches a launch, 16 in 16 and 144 in
15, in 1.2 s, 0.8 s and 2.2 s.

| run | took | what ran |
| --- | --- | --- |
| `--family entrances --quick` | 56.6 s | one launch of 55.3 s, 2 batches: 64 cases, 1,317 chunks; ending `gate 8: 64 travels of 16 cases replayed, 0 still poses with none` |
| `--family doors3 --quick` | 36.2 s | one launch of 35.0 s, 1 batch: 16 cases, 1,062 chunks |
| `--family locks --quick` | 33.0 s | one launch of 30.1 s, 3 batches: 144 cases, 574 chunks |
| `--family doors3 --launches 1 --repeats 1` | 59.3 s | one launch of 56.2 s, 3 batches, 6,078 chunks: 16 cases at all 256 classes and 16 seams, 272 copies each, the door holding in 272 of 272 in every turn and its twin in none; nothing written |
| `--family entrances` | 571.3 s | two launches of 280.7 s and 275.0 s, 8 batches each, 27,934 and 27,861 chunks, no players: 64 cases, 87,360 copies; wrote `fixtures/machines/entrances.json` (924,510 bytes) and `proven.py`, ending `gate 8: 64 travels of 16 cases replayed, 0 still poses with none`; the design had guessed about 12 minutes |
| `--family doors3` | 508.8 s | two launches of 245.5 s and 241.3 s, 16 batches each, 29,988 and 30,265 chunks, no players: 16 cases, 43,520 copies; wrote `fixtures/machines/doors3.json` (844,617 bytes) and `proven.py`, no gate-8 line, since PistonDoor3 declares no stroke; the design had guessed 10 to 15 minutes |
| `--family locks` | 237.9 s | two launches of 118.5 s and 111.7 s, 15 batches each, 1,969 and 1,719 chunks, no players: 144 cases, 1,440 copies; wrote `fixtures/machines/locks.json` (1,188,201 bytes) and `proven.py`, which then held 747 verdicts over 271 layouts (528,751 bytes); the design had guessed about 6 minutes |

The width-2 hatch's, the hidden door's and the 3x3 door's 48 cases stand
2,720 copies each, dust or a piston being in every one of them, against the
width-1 hatches' and the lock's 10: 130,560 of the group's 132,320 copies.

The core set's third group's runs, all on 2026-12-01, each through the
game lock on the same machine, shared with other agents' work, at loads of
2 to 14. The driver changed first (the `random_tick` op), so `--all` ran
the fourteen committed families again before any new family was vendored,
then each new family by its own run, in the order below; the dry runs,
which start no game, planned 813 cases in 194 and 195 batches for `--all`
and 32, 48 and 56 cases in 4, 11 and 13 batches a launch for the new
families.

| run | took | what ran |
| --- | --- | --- |
| `--family bench --quick` | 25.9 s | one launch, 1 batch: 33 cases, 616 chunks; `bench.random_tick` passing, `grown` 31, and its twin failing at `grown` |
| `--all`, first | 3,769.1 s | two calibration launches, every cluster ready, then two stopped at the harness's fixed 1,800 s (server exit -1), 194 and 195 batches, 363,402 and 364,341 chunks planned, about half the cases back: refused on 3,040 faults, nothing written. `launch_bound` came of it |
| `--all` | 7,558.5 s | two calibration launches, then two of 3,480.4 s and 3,740.0 s under bounds of 13,673 s and 13,706 s, the same batches and chunks, no players, at the 16G heap with no fault: 813 cases; wrote all fourteen families and `proven.py`, which then held 749 verdicts over 273 layouts, ending `gate 8: 303 travels of 98 cases replayed, 7 still poses with none`. What moved was every header's `bench` digest, each positional record's `seams` and `seam_refs` and each failing one's `groups`, the bench's two new cases, `PLAYED`'s sugar cane `age`, and only in records whose trace is chance -- the detector cases of `lights` and `clocks` -- their `deterministic`, trace, groups and spread, four NightLights twins' `failed` words at `midnight` and five such twins' count of cells their wake changed |
| `--family smelters --quick` | 14 s | one launch of 12.5 s, 1 batch: 32 cases, 122 chunks |
| `--family canes --quick` | 75 s | one launch of 73.4 s, 1 batch: 48 cases, 2,087 chunks |
| `--family gourds --quick` | 97 s | one launch of 94.3 s, 2 batches: 56 cases, 2,684 chunks |
| `--family smelters --launches 2 --repeats 4` | 44 s | two launches of 21.0 s and 21.4 s, 3 batches each: 32 cases, 8 copies each, one trace a frame, `first` 210 in every frame and count; nothing written |
| `--family smelters` | 54.6 s | two launches of 27.1 s and 26.3 s, 4 batches each, 341 and 238 chunks, no players: 32 cases, 320 copies; wrote `fixtures/machines/smelters.json` (469,496 bytes) and `proven.py`; the design had guessed 2 minutes |
| `--family canes` | 1,136 s | two launches of 529.4 s and 563.3 s, 11 batches each, 51,483 and 51,703 chunks, no players: 48 cases, 130,560 copies; wrote `fixtures/machines/canes.json` (216,233 bytes) and `proven.py`, both written again below; the design had guessed about 20 minutes |
| `--family gourds`, first | 1,753 s | two launches of 780.5 s and 848.5 s, 13 batches each, 67,199 and 67,241 chunks, no players: 56 cases, every one as expected; wrote `fixtures/machines/gourds.json` at 72.6 MB, which `CHANCE_GROUPS` then cut, and the family was run again |
| `--family gourds` | 1,915 s | two launches of 864.5 s and 933.9 s, the same batches and chunks, no players: 56 cases, 152,320 copies, every verdict as the first run's; wrote `fixtures/machines/gourds.json` (340,087 bytes) and `proven.py`; the design had guessed about 25 minutes |
| `--family sorters` | 1,185 s | two launches of 556.0 s and 575.9 s, 9 batches each, 33,876 and 34,063 chunks, no players: 32 cases, 87,040 copies, every verdict, trace and measure as committed; wrote `sorters.json` (918,567 bytes) with its tiling keys and `proven.py`, then 617,923 bytes: 869 verdicts over 288 layouts and five tilings; the design had guessed 38 minutes |
| `--family canes`, again | 1,089 s | two launches of 537.4 s and 512.8 s, 11 batches each, 51,498 and 51,622 chunks, no players: 48 cases, 130,560 copies, every verdict as the first run's, each layout's `harvest` and `staggered` now at one set of sixteen seamed residues; wrote `canes.json` (216,405 bytes) and `proven.py` (620,355 bytes) |

The `--family sorters` run came between the two gourd runs and its
`proven.py` was composed again by the second; `--family canes` ran again
last, after the planner was made to stand a second scenario's seamed
copies at the first's residues, since the first run had stood the cane
farm's `harvest` and `staggered` of two and three columns at disjoint
residues and so left those verdicts none; each run composes every
committed fixture as it stands. No run of the three new families writes a
gate-8 line, since no case of theirs declares a stroke or takes a pose.

The core set's fourth group's runs, on 2026-12-01 into 2026-12-02, each
through the game lock on the same machine, shared with other agents'
work, none of them waiting for it. The driver did not change, so no
committed family ran again: gate 8 was first run over the committed piston
families as the group's changes left it, then each new family was vendored
by its own run, in the order below; the dry runs, which start no game,
planned 152 cases in 37 and 38 batches, 151,659 and 152,468 chunks, in 2.9
s, and 16 cases in 16 batches a launch, 106,273 and 106,777 chunks, in 1.5
s.

| run | took | what ran |
| --- | --- | --- |
| `--family motion --quick` | 66.4 s | one launch of 65.4 s, 1 batch: 50 cases, 1,793 chunks; every case as committed, ending `gate 8: 79 travels of 50 cases replayed, 7 still poses with none`, as before the group |
| `--family pistons --quick` | 24.9 s | one launch of 24.1 s, 1 batch: 16 cases, 602 chunks; ending `gate 8: 32 travels of 16 cases replayed, 0 still poses with none` |
| `--family doors --quick` | 28.1 s | one launch of 27.2 s, 1 batch: 16 cases, 749 chunks; ending `gate 8: 128 travels of 16 cases replayed, 0 still poses with none` |
| `--family flyers --quick` | 201.7 s | one launch of 197.1 s, 4 batches: 152 cases, 6,386 chunks, every rule case 32 of 32 and the twin 0 of 32 in every frame, each leg at its arithmetic's tick; ending `gate 8: 0 travels of 152 cases replayed, 304 flights, 0 still poses with none` |
| `--family displays --quick` | 70.4 s | one launch of 66.7 s, 1 batch: 16 cases, 3,045 chunks, the display 32 of 32 and its twin 0 of 32 in every frame |
| `--family flyers` | 2,987.0 s | two launches of 1,472.8 s and 1,383.9 s under bounds of 6,535 s and 6,565 s, 37 and 38 batches, 151,659 and 152,468 chunks, no players: 152 cases, 413,440 copies, every rule case 2,720 of 2,720, the twin 0, failing at `out_1`; wrote `fixtures/machines/flyers.json` (3,068,517 bytes) and `proven.py`, ending `gate 8: 0 travels of 152 cases replayed, 304 flights, 0 still poses with none`; the design had guessed about 65 minutes |
| `--family displays` | 3,088.7 s | two launches of 1,328.1 s and 1,662.1 s under bounds of 5,069 s and 5,084 s, 16 batches each, 106,273 and 106,777 chunks, no players: 16 cases, 43,520 copies, the display 2,720 of 2,720 in every frame and its twin 0, failing at the read at rest; wrote `fixtures/machines/displays.json` (4,190,530 bytes) and `proven.py`, then 751,982 bytes: 1,037 verdicts over 309 layouts and eleven tilings; no gate-8 line, since no display case takes a pose; the design had guessed about 45 minutes |

The display's family took longer than the flyers' for a tenth of the
cases: its 29 by 8 by 22 box stands 2,720 copies a case, about 1,330
chunks a case and execution against a flyer's about 200, and its reads
store that box whole, so `displays.json` is the larger file. Each run
composes every committed fixture as it stands, so the displays run's
`proven.py` holds the flyers' verdicts as the flyers run wrote them.

**The four families of the later track's fifth group**, the rest of the
doors, have no cross, each in all eight turns and hands: `jebs` is JebDoor
on stone with smooth stone leaves and its twin, its low west piston not
sticky, asked `toggle`, 16 cases; `vaults` is VaultDoor of two layers and
its twin, a repeater of the inner layer's long way turned round, asked
`stages`, 16 cases; `paintings` is PaintingDoor, `kebab` under `aztec` on
dead tube coral wall fans, and its twin, the upper fan a repeater, asked
`hung`, 16 cases; and `bookkeys` is the book key's lamp at seventeen
(page, key) pairs of a 15-page book and its twin, asked `opens`, and its
door at page and key 7, asked `rests`, 152 cases. The Jeb door, the vault
door and the book key's door hold dust or pistons, so each runs at all 256
hash classes and 16 seamed residues, 2,720 copies a case; the painting
door and the lamp hold neither, so each runs one copy an execution, 10 a
case. Every step of theirs is one the bench had (`Press`, `Use`, `Wait`,
`Still`, `Snapshot`, `Expect`, `Unchanged`, `Lying`, `Wake`), so the
driver did not change and no family moved another. A case that hangs a
painting is judged on its assertions alone, and gate 5 holds its trace
like any other's: a dropped painting's item is made moving at random, but
over the door's floor of five by five every one comes to rest inside the
box its `Lying` step counts, and four development runs of the family at
five repeats (`--launches 1 --repeats 5`) left one trace a case, the same
in every run, every twin counting both its paintings, so
`trace_by_chance` names no painting. Over the door's first floor, three
by three, two runs of the twin had counted one of the two in 26 of 80
copies, their traces differing, which is why the floor grew
(`_ENTITY_PHASE`).

The later track's fifth group's runs, on 2026-12-09, each through the
game lock on the same machine, shared with other agents' work. The
development runs, `--quick` and writing nothing, ran first, one after
another in one script (`--family jebs`, `vaults`, `paintings`, `bookkeys`
`--quick`), then each family was vendored by its own run, in the order
below, after `probe_contents.py`, `probe_redstone.py` and
`probe_level.py --check` had held the contents, the signal model and the
level stage as the group left them.

| run | took | what ran |
| --- | --- | --- |
| `--family jebs --quick` | 31.8 s | one launch of 30.4 s, 1 batch: 16 cases, 807 chunks, the door 32 of 32 in every frame at `shut` 6, `opened` 4 and `home` 6, and its twin 0 of 32; ending `gate 8: 128 travels of 16 cases replayed, 0 still poses with none` |
| `--family vaults --quick` | 31.5 s | one launch of 29.9 s, 1 batch: 16 cases, 963 chunks, the door 32 of 32 in every frame and its twin 0 of 32; ending `gate 8: 256 travels of 16 cases replayed, 0 still poses with none` |
| `--family paintings --quick` | 8.7 s | one launch of 7.6 s, 1 batch: 16 cases, 58 chunks, one copy a case, the door holding in every frame and its twin in none, wake 1 |
| `--family bookkeys --quick` | 44.7 s | one launch of 41.9 s, 4 batches: 152 cases, 1,104 chunks, every lamp pair holding in its one copy a frame, the twin in none, and the door 2,720 of 2,720 in every frame -- a layout holding dust or a piston runs every class and residue even under `--quick` |
| `--family jebs` | 394.7 s | two launches of 188.9 s and 185.7 s under bounds of 2,475 s and 2,476 s, 8 batches each, 21,138 and 21,175 chunks, no players: 16 cases, 43,520 copies, the door 2,720 of 2,720 in every frame and its twin 0, failing at `opened`; wrote `fixtures/machines/jebs.json` (879,984 bytes) and `proven.py`, ending `gate 8: 128 travels of 16 cases replayed, 0 still poses with none` |
| `--family vaults` | 428.8 s | two launches of 202.6 s and 204.7 s under bounds of 2,675 s and 2,681 s, 8 batches each, 27,809 and 28,007 chunks, no players: 16 cases, 43,520 copies, the door 2,720 of 2,720 in every frame and its twin 0, failing at `inner_held`; wrote `fixtures/machines/vaults.json` (909,864 bytes) and `proven.py`, ending `gate 8: 256 travels of 16 cases replayed, 0 still poses with none` |
| `--family paintings` | 35.0 s | two launches of 16.3 s and 17.2 s under bounds of 1,816 s, 2 batches each, 194 and 181 chunks, no players: 16 cases, 160 copies, the door 10 of 10 in every frame and its twin 0, two paintings lying loose at `hung`; wrote `fixtures/machines/paintings.json` (94,173 bytes) and `proven.py` |
| `--family bookkeys` | 407.5 s | two launches of 199.7 s and 190.5 s under bounds of 2,470 s and 2,462 s, 22 batches each, 18,653 and 18,400 chunks, no players: 152 cases, every lamp pair 10 of 10 and its twin 0 in every frame, and the door 2,720 of 2,720 in every frame; wrote `fixtures/machines/bookkeys.json` (2,615,936 bytes) and `proven.py`, then 874,356 bytes: 1,237 verdicts over 334 layouts, the 1,037 before them each as it was; no gate-8 line, since no case of the family takes a pose |

The book key's family is the largest file of the four for its 152 cases,
nearly all of it the 144 lamp cases' traces, each pair a layout of its
own; against the design's estimates, `jebs.json` 880 KB against about 550,
`vaults.json` 910 KB against about 650, `paintings.json` 94 KB against
about 120, `bookkeys.json` 2.62 MB against about 1.4 MB, and `proven.py`
122 KB larger against about 150.

**The four families of the later track's sixth group**, memory and
arithmetic, have no cross, each in all eight turns and hands:
`flipflops` is TFlipFlop on stone with its lamp and without it, and the
lamp's twin, its mount of glass, asked `toggle`, 24 cases; `memories` is
MemoryArray's toggle rows of 2 and 3 and latch rows of 1, 2 and 3, and the
latch's twin at 1, its reset repeater turned round, asked `work`, 48
cases -- no toggle row of one, whose layout is TFlipFlop's and is pinned
by `flipflops`, since the probe refuses one layout pinned at one frame by
two families; `rams` is Ram and its twin, one lock repeater turned round
and its latch written unlocked, asked `store`, 16 cases; and `adders` is
Calculator and its twin, bit 1's carry repeater turned round, asked
`sums`, 16 cases. The flip-flop and the rows hold no dust and no piston,
so each runs one copy an execution, 10 a case; the RAM and the
calculator hold dust, so each runs at all 256 hash classes and 16 seamed
residues, 2,720 copies a case. Every step of theirs is one the bench had
(`Press`, `Use`, `Wait`, `Snapshot`, `Expect`, `Unchanged`, `Wake`), so
the driver did not change and no family moved another. The RAM's and the
calculator's batches are large -- the RAM's 8,143 to 8,627 chunks a batch
by its dry run, against the display's 106,273 chunks in 16 -- so the two
long runs name `--heap 24G`, which moves no verdict; neither run's log
names an `OutOfMemoryError`.

The later track's sixth group's runs, on 2026-12-09, each through the game
lock on the same machine, shared with other agents' work. The development
runs, `--quick` and writing nothing, ran twice, one family after another in
one script, the second capturing each run's output (the first's times
below, the second's in brackets); then each family was vendored by its own
run, in the order below.

| run | took | what ran |
| --- | --- | --- |
| `--family flipflops --quick` | 9 s (9) | one launch of 8.1 s (8.1), 1 batch: 24 cases, 88 chunks, one copy a case, every sample holding in every frame and the twin in none |
| `--family memories --quick` | 14 s (14) | one launch of 13.2 s (13.0), 1 batch: 48 cases, 202 chunks, one copy a case, every row holding in every frame and the twin in none |
| `--family rams --quick` | 91 s (94) | one launch of 87.3 s (89.7), 2 batches: 16 cases, 3,815 chunks, the RAM 32 of 32 at 16 classes and 16 seamed residues in every frame and its twin 0 of 32 |
| `--family adders --quick` | 90 s (93) | one launch of 83.6 s (87.4), 2 batches: 16 cases, 3,211 chunks, the calculator 32 of 32 in every frame and its twin 0 of 32 |
| `--family flipflops` | 40.1 s | two launches of 19.4 s and 19.5 s under bounds of 1,823 s and 1,821 s, 3 batches each, 248 and 190 chunks, no players: 24 cases, 240 copies at classes 11, 14, 48, 51, 85, 88, 122, 159, 196 and 233, both samples 10 of 10 in every frame and the twin 0, failing at the first read of the bulb; wrote `fixtures/machines/flipflops.json` (246,393 bytes) and `proven.py`, `TILINGS` twelve |
| `--family memories` | 76.4 s | two launches of 36.9 s and 37.5 s under bounds of 1,845 s and 1,841 s, 5 batches each, 634 and 517 chunks, no players: 48 cases, every row 10 of 10 in every frame and the twin 0, failing at the reset's dark read; wrote `fixtures/machines/memories.json` (1,730,432 bytes) and `proven.py`, `TILINGS` thirteen |
| `--family rams --heap 24G` | 5,595.1 s | two launches of 2,902.1 s and 2,595.9 s under bounds of 5,902 s and 5,913 s, 16 batches each, 134,061 and 134,423 chunks, no players: 16 cases, 43,520 copies, the RAM 2,720 of 2,720 in every frame and its twin 0, failing at the first read with data set and nothing written, `q2` lit; wrote `fixtures/machines/rams.json` (4,045,143 bytes) and `proven.py`; the design had guessed about 65 minutes |
| `--family adders --heap 24G` | 5,438.6 s | two launches of 2,667.0 s and 2,597.2 s under bounds of 5,238 s each, 16 batches each, 111,906 and 111,905 chunks, no players: 16 cases, 43,520 copies, the calculator 2,720 of 2,720 in every frame, all 256 sums, and its twin 0, failing at 11 + 1, its `s2` dark; wrote `fixtures/machines/adders.json` (6,479,836 bytes) and `proven.py`, then 943,860 bytes: 1,341 verdicts over 347 layouts, the 1,237 before them each as it was; the design had guessed about an hour |

No gate-8 line was printed, since no case of the four takes a pose. The
calculator's file is the largest of any family: each of its 16 traces
holds the 1,285 lamp reads of the walk over all 256 sums. Against the
design's estimates, `flipflops.json` 246 KB against about 150,
`memories.json` 1.73 MB against about 350 KB, `rams.json` 4.05 MB against
about 4, `adders.json` 6.48 MB against 2 to 4, and `proven.py` 70 KB
larger against about 90.

**The 26.4 rerun.** On 2026-12-10, once every other probe had been run at
26.4 ("Library tooling", above), `python tools/probe_machines.py --version
26.4 --all --heap 24G` ran every family again, through the game lock: its
calibration, two launches, found every cluster ready, without a player
16, 256 and 4,096 chunks away and with one 0 to 256 away; then two
launches of 1,421 cases in 349 batches, 1,052,196 and 1,054,768 chunks, no
players, took 13,601.2 s and 14,758.6 s under bounds of 35,111 s and
35,189 s, each server exiting 0. Every gate held -- 919 rule cases passing
and 365 twins failing, and `gate 8: 687 travels of 282 cases replayed, 304
flights, 7 still poses with none` -- but gate 5, which holds a case only to
a committed fixture of the same game, had none: every committed fixture
was 26.3's. Held to the 26.3 records afterwards, every verdict, held
count, measure, class set, pin and placed digest came out as it was; only
each record's game and DataVersion, the seamed residues, which each run
plans anew, and what is chance -- spreads, and five NightLights twins'
fields at `midnight` -- moved. It wrote all twenty-seven family fixtures
and `proven.py`, 941,206 bytes: 1,341 verdicts over 347 layouts, `PLAYED`
eighteen entries, `CLASSES` two classes and `TILINGS` thirteen, naming
26.4 at DataVersion 5136. A machine in a world 26.3 saved is `static`
from then on (`older_world`), which the default `proof=` refuses.

The later track's seventh group's runs, on 2026-12-10 after the 26.4
rerun, each through the game lock and each family vendored by its own run,
in the order below, at `--version 26.4`. No driver step was added, so no
family moved another.

| run | took | what ran |
| --- | --- | --- |
| `--family lifts --quick` | 53.7 s | one launch of 50.9 s, 1 batch: 32 cases, 1,384 chunks, every rise 32 of 32 at 16 classes and 16 seamed residues in every frame and its twin 0 of 32; ending `gate 8: 0 travels of 32 cases replayed, 192 flights, 0 still poses with none` |
| `--family doors4 --quick` | 32.0 s | one launch of 30.3 s, 1 batch: 16 cases, 943 chunks, the door 32 of 32 in every frame at `closed` 15 and `opened` 16, and its twin 0 of 32 |
| `--family bolts --quick` | 63.2 s | one launch of 60.1 s, 1 batch: 32 cases, 2,454 chunks, every length 32 of 32 in every frame at `arrived` 9, 13 and 17, and its twin 0 of 32; ending `gate 8: 416 travels of 32 cases replayed, 0 still poses with none` |
| `--family lifts` | 1,168.3 s | two launches of 560.8 s and 546.1 s under bounds of 2,959 s and 2,961 s, 32 batches each, 33,291 and 33,357 chunks, no players: 32 cases, PistonElevator at rises 1, 2 and 3 2,720 of 2,720 in every frame and its twin at 3 0, failing where its deck is asked for and the cell holds air; `gate 8: 0 travels of 32 cases replayed, 192 flights, 0 still poses with none`; wrote `fixtures/machines/lifts.json` (2,528,581 bytes) and `proven.py`, 1,373 verdicts over 351 layouts, `TILINGS` fourteen |
| `--family doors4` | 598.4 s | two launches of 281.2 s and 291.5 s under bounds of 2,680 s and 2,678 s, 16 batches each, 26,645 and 26,590 chunks, no players: 16 cases, PistonDoor4 2,720 of 2,720 in every frame, `closed` 15 and `opened` 16, and its twin 0, a honey block standing in the doorway where it is asked for air; no gate-8 line; wrote `fixtures/machines/doors4.json` (1,001,666 bytes) and `proven.py`, 1,389 verdicts over 353 layouts |
| `--family bolts` | 1,087.7 s | two launches of 488.6 s and 512.7 s under bounds of 4,175 s and 4,179 s, 32 batches each, 73,816 and 73,965 chunks, no players: 32 cases, PistonBolt at lengths 8, 12 and 16 2,720 of 2,720 in every frame, its item in the hopper at `arrived` 9, 13 and 17 ticks, and its twin at 8 0, the hopper holding nothing at `arrived`; `gate 8: 416 travels of 32 cases replayed, 0 still poses with none`; wrote `fixtures/machines/bolts.json` (2,045,195 bytes) and `proven.py`, then 1,003,046 bytes: 1,421 verdicts over 357 layouts, the 1,341 before the group each as it was, `PLAYED` still eighteen entries, `CLASSES` two classes and `TILINGS` fifteen |

The later track's eighth group's runs, on 2026-12-11, each through the
game lock and each family vendored by its own run, in the order below, at
`--version 26.4`. No driver step was added, so no family moved another.
The development runs wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family notes --quick` | 10.3 s | one launch, the server 8.9 s, 91 chunks: 16 cases, one copy a case |
| `--family shows --quick` | 10.1 s | one launch, the server 8.6 s: 16 cases, one copy a case |
| `--family bamboos --launches 1 --repeats 1` | 170.1 s | one launch, the server 131.7 s, 9,529 chunks: 40 cases at all 256 classes and 16 seams, 272 copies each, every sample 272 of 272 in every frame and its twin 0; nothing written |
| `--family notes` | 40.7 s | two launches of 19.8 s and 19.3 s, 296 and 240 chunks, no players: 16 cases, 160 copies at classes 11, 14, 48, 51, 85, 88, 122, 159, 196 and 233, the sample 10 of 10 in every frame, every note block powered at `beat_<k>` 2, 6, 14, 20, 32, 34, 50 and 60 and unpowered at `off_<k>` the same ticks after the push back, and its twin 0, failing at `beat_4`; wrote `fixtures/machines/notes.json` (519,509 bytes) and `proven.py`, `PLAYED` gaining a note block's `powered` |
| `--family shows` | 41.5 s | two launches of 17.7 s and 21.9 s, 216 and 200 chunks, no players: 16 cases, 160 copies, the sample 10 of 10 in every frame, armed at `arm_<k>` 4, 10, 20, 28 and 42, a rocket fewer at `shot_<k>` 8, 14, 24, 32 and 46 and disarmed at `off_<k>` on each of two pulls, and its twin 0, failing at `arm_3`; wrote `fixtures/machines/shows.json` (867,585 bytes) and `proven.py`, `PLAYED` gaining a dispenser's `triggered` |
| `--family bamboos` | 1,644.6 s | two launches of 746.2 s and 764.4 s under bounds of 3,242 s and 3,243 s, 9 batches each, 46,547 and 46,594 chunks, no players: 40 cases, 108,800 copies, the farm of 1, 2, 3 and 7 units 2,720 of 2,720 in every frame, each stroke out and back in 3 ticks and the chest gaining every piece inside `60 + 32 count` ticks of each push back, and its twin at 1 0, its pistons never out; `gate 8: 624 travels of 32 cases replayed, 0 still poses with none`; wrote `fixtures/machines/bamboos.json` (304,047 bytes) and `proven.py`, then 1,053,964 bytes: 1,493 verdicts over 366 layouts, the 1,421 before the group each as it was, `PLAYED` twenty entries, `CLASSES` two classes and `TILINGS` sixteen |

The later track's ninth group's runs, on 2026-12-14, each through the
game lock at `--version 26.4`, the first on the driver H1 froze
(`65a6f7373fb8`), and each family vendored by its own run, `droppers`
first. No driver step was added, so no family moved another: the
steward's digests of the tree before and after each run found only the
files that run writes changed. The development runs wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `probe_redstone.py --check` | 41.1 s | the nineteen sweeps, 78,609 cases, every answer as committed with the dropper's pass in `item_routes`, which no sweep asks; nothing written |
| `probe_block_shapes.py` | 69.7 s | 37,840 states of 1,311 blocks, every old table byte for byte; wrote `fixtures/block_shapes.json` with `supports_nether_wart` appended, 36 tags, 575,651 bytes to 575,702, and `block_facts.py` and `block_registry.py` byte for byte |
| `--family droppers --launches 1 --repeats 1` | 394 s | one launch of 386.8 s under a bound of 2,352 s, 6 batches, 17,387 chunks: 40 cases at all 256 classes and 16 seams, 272 copies each, every rule case 272 of 272 in every frame at `first`, `all` and `stopped` 32, 212 and 30, 56, 236 and 54, and 80, 260 and 78, and its twin 0; nothing written |
| `--family harvesters --launches 1 --repeats 1` | 228 s | one launch of 100.3 s under a bound of 2,121 s, 3 batches, 10,169 chunks: 40 cases, 272 copies each, every rule case 272 of 272 in every frame and its twin 0; `gate 8: 960 travels of 32 cases replayed, 0 still poses with none`; nothing written |
| `--family droppers` | 3,826 s | two launches of 1,923.2 s and 1,841.4 s under bounds of 4,576 s and 4,568 s, 32 batches each, 87,172 and 86,922 chunks, no players: 40 cases, 108,800 copies, the lift of 1, 2 and 3 units 2,720 of 2,720 in every frame, one trace a frame, at the same `first`, `all` and `stopped`, its `restart` at 2 at `all` 68, `halted` 55 and `stopped` 54, and its twin at 1 0, failing at `first`; wrote `fixtures/machines/droppers.json` (2,262,322 bytes) and `proven.py`, 1,128,483 bytes: 1,596 verdicts over 441 layouts, `TILINGS` seventeen |
| `--family harvesters` | 2,608 s | two launches of 763.0 s and 568.2 s under bounds of 3,356 s and 3,353 s, 14 batches each, 49,517 and 49,425 chunks, no players: 40 cases, 108,800 copies, the row of 1, 2, 3 and 14 plants 2,720 of 2,720 in every frame, every stroke out and back in 3 ticks, three rounds, the chest holding exactly `2 n` after the young rounds and `4 n` to `6 n` after the ripe one, its traces differing, and its twin at 1 0, plant 0 still standing where its cell is asked for air; `gate 8: 960 travels of 32 cases replayed, 0 still poses with none`; wrote `fixtures/machines/harvesters.json` (241,362 bytes) and `proven.py`, then 1,159,486 bytes: 1,636 verdicts over 446 layouts, the 1,564 before the group each as it was, `PLAYED` still twenty-one entries, `CLASSES` two classes and `TILINGS` eighteen |
| `bench_machine.py --make-harvests`, then its `--seeded` | 0.66 s and 5.77 s | the world made, then one launch, the server 5.3 s, 8 boxes, 2 puts and 32 steps after them, every count, block and sameness asked holding; 195,226 bytes, to scratch |
| the same, with `--vendor` | 0.67 s and 5.72 s | the server 5.2 s, the same boxes, steps and holds; wrote `fixtures/machines/seeded/harvests.json`, 195,226 bytes, byte for byte the run before it, the rows' chests holding 11 of 3 plants and 14 of 6 |

The later track's tenth group's runs, on 2026-12-14 and 2026-12-15, each
through the game lock at `--version 26.4` on the driver H1 froze
(`65a6f7373fb8`), used as frozen, and each family vendored by its own
run, `stations` first. No driver step was added, so no family moved
another: the steward's digests of the tree before and after each run
found only the files that run writes changed. The development runs wrote
nothing.

| run | took | what ran |
| --- | --- | --- |
| `probe_redstone.py --check`, 2026-12-14 | 36 s | the nineteen sweeps before the group, 78,609 cases, every answer as committed; 3,852,977 bytes composed, nothing written |
| the same, with the three rail sweeps, twice | 37 s each | 83,565 cases in twenty-two sweeps, the game answering in 7.9 and 8.0 s, every answer asked agreeing, the three rail sweeps new; 4,038,877 bytes composed, nothing written |
| `probe_contents.py --check`, then the write | 13 s and 12 s | the check exiting 1 on the two files the villager and the cart on a rail change; the write, 60 entity cases and 14 witnesses, `contents.json` 240,008 bytes and `contents_facts.py` 16,965 (above, "The contents") |
| `probe_redstone.py`, 2026-12-15 | 38 s | the write: 2,480 cases kept, `fixtures/redstone.json` 4,038,877 bytes; its `--check` after it 40 s |
| `probe_level.py --older 26.3 --older 26.2` | 35 s | the level stage written again, the probe's digest alone moved, 337,828 bytes; its `--check` after it 35 s (above, "The level stage") |
| `--family stations --launches 1` | 52 s | one launch of 49.9 s under a bound of 1,879 s, 10 batches, 961 chunks: 56 cases, 5 copies each, every rule case 5 of 5 in every frame at the measures the vendoring run gave, and its twin 0; `gate 9: 56 cases contained, 0 tripped as built`; nothing written |
| `--family halls --launches 1` | 97 s | one launch of 93.5 s under a bound of 53,936 s, 14 batches, 846 chunks: 64 cases, 5 copies each, every rule case 5 of 5 in every frame and its twin 0; `gate 9: 64 cases contained, 0 tripped as built`; nothing written |
| `--family stations` | 101 s | two launches of 49.5 s and 48.6 s under bounds of 1,879 s and 1,875 s, 10 batches each, 961 and 830 chunks, no players: 56 cases, 10 copies each at ten interior classes, one copy an execution, the station of 1, 2, 3 and 12 units 10 of 10 in every frame, one trace a frame, still 28, 41, 56 then 57, and 192, 189, 200 and 189 ticks after each press, ridden 26 at 1 and 40 at 2, and its twin at 1 0, failing at `at_away_0`, tick 72; `gate 9: 56 cases contained, 0 tripped as built`; wrote `fixtures/machines/stations.json` (1,262,394 bytes) and `proven.py`, 1,186,005 bytes: 1,676 verdicts over 451 layouts, `PLAYED` twenty-two, a powered rail's `powered` new, `TILINGS` nineteen |
| `--family halls` | 189 s | two launches of 94.3 s and 89.5 s under bounds of 53,936 s and 53,932 s, 14 batches each, 846 and 731 chunks, no players: 64 cases, 10 copies each, the librarian rows of 1, 2, 3 and 8, the mixed three, its night among them, and the twelve 10 of 10 in every frame, every villager in its stall holding its profession at every read, and the mixed three's twin 0, failing at `claims_1`, tick 420; `gate 9: 64 cases contained, 0 tripped as built`; wrote `fixtures/machines/halls.json` (1,139,107 bytes) and `proven.py`, then 1,221,388 bytes: 1,732 verdicts over 458 layouts, the 1,636 before the group each as it was, `PLAYED` twenty-two entries, `CLASSES` two classes and `TILINGS` twenty |
| `bench_machine.py --make-stalls`, then its `--seeded`, twice | the server 5.4 s and 5.3 s | development runs over two worlds made the same way: one launch each, 4 boxes, 13 steps after no puts, every count, block and sameness asked holding and every entity asked where it stands; 223,013 and 223,198 bytes, to scratch |
| the same, with `--vendor` | 0.46 s and 6.16 s | the server 5.3 s, the same boxes, steps and holds; wrote `fixtures/machines/seeded/stalls.json`, 226,183 bytes |

The later track's eleventh group's runs, on 2026-12-20, each through the
game lock at `--version 26.4` on the driver H1 froze (`65a6f7373fb8`),
used as frozen, and each family vendored by its own run, `unloads` first.
No driver step was added, so no family moved another: the steward's
digests of the tree before and after each run found only the files that
run writes changed. The development runs wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `probe_redstone.py --check` | 61 s | the twenty-two sweeps and `tnt_update`, 87,661 cases, every answer asked agreeing, `tnt_update` new and the twenty-two as committed; 4,067,918 bytes composed, nothing written |
| `probe_redstone.py` | 68 s | the write: 2,544 cases kept, 64 of `tnt_update` over 8 strata, `fixtures/redstone.json` 4,067,918 bytes; its `--check` after it 79 s, the game answering in 18.7 s, every sweep as committed |
| `probe_level.py --older 26.3 --older 26.2 --check` | 81 s | 964,942 answers over the grid and 971,792 inside the test server, 938,696 of them of the `ServerLevel` itself, every one as committed; nothing written |
| `--family unloads --launches 1 --repeats 1` | 35 s | one launch of 31.1 s, 1 batch, 237 chunks: 40 cases, one copy each, every rule case held and its twin failing; `gate 9: 40 cases contained, 0 tripped as built`; nothing written |
| `--family stores --launches 1 --repeats 1` | 67 s | one launch of 63.1 s, 1 batch, 2,328 chunks: 32 cases, one copy each; `gate 9: 32 cases contained, 0 tripped as built`; nothing written |
| `--family bombers --launches 1 --repeats 1` | 61 s | one launch of 57.4 s, 32 batches, 2,098 chunks: 32 cases, one copy each; `gate 8: 0 travels of 32 cases replayed, 64 flights, 0 still poses with none`, `gate 9: 32 cases contained, 0 tripped as built`; nothing written |
| `--family unloads` | 94 s | two launches of 42.9 s and 46.7 s under bounds of 1,845 s and 1,843 s, 4 batches each, 826 and 753 chunks, no players: 40 cases, 10 copies each at ten interior classes, one copy an execution, the station of 1, 2, 3 and 12 units 10 of 10 in every frame, one trace a frame, `arrived` 19, 31, 44 and 156, `all_in_chest` 235, 247, 260 and 372, `home` 268, 291, 317 and 541 and the empty trip 24, 35, 48 and 160 each way, every wake 0, and its twin at 1 0, failing at `home_again`; `gate 9: 40 cases contained, 0 tripped as built`; wrote `fixtures/machines/unloads.json` (1,428,083 bytes) and `proven.py` |
| `--family stores --heap 24G` | 1,684 s | two launches of 657.3 s and 754.2 s under bounds of 4,031 s and 4,038 s, 32 batches each, 69,023 and 69,261 chunks, no players: 32 cases, 2,720 copies each at all 256 classes and 16 seams, the hall of 1, 2 and 3 kinds 2,720 of 2,720 in every frame, `overflow` 266, 273 and 280, `home` 292 and `torch_dark` 293, every wake 0, and its twin at 1 0, its first bay's chest gaining nothing; `gate 9: 32 cases contained, 0 tripped as built`; wrote `fixtures/machines/stores.json` (1,254,958 bytes) and `proven.py` |
| `--family bombers --heap 24G` | 900 s | two launches of 438.0 s and 413.1 s under bounds of 3,795 s and 3,796 s, 32 batches each, one case a batch, 61,155 and 61,196 chunks, no players: 32 cases, 2,720 copies each, the bomber at 2, 3 and 4 2,720 of 2,720 in every frame, `primed` 4, `out_1` 10, `back_1` 24, 34 and 44 and `spent` 25, 35 and 45, every wake 0, and its twin at 3 0, failing at `primed`; `gate 8: 0 travels of 32 cases replayed, 64 flights, 0 still poses with none`, `gate 9: 32 cases contained, 0 tripped as built`; wrote `fixtures/machines/bombers.json` (1,754,945 bytes) and `proven.py`, then 1,297,560 bytes: 1,836 verdicts over 471 layouts, the 1,732 before the group each as it was, `PLAYED` twenty-two entries, `CLASSES` two classes and `TILINGS` twenty-three |
| `bench_machine.py --make-cargo`, then its `--seeded` with `--vendor` | 0.68 s and 5.79 s | the world made, `finish()` leaving 55 findings not judged, the halls at classes 15 and 3; then one launch, the server 5.2 s, 4 boxes over 2 region files, 12 steps after no puts and a wait of 20 ticks, its 36 `--holds-at`, 12 `--expect`, 4 `--entity-at` and 4 `--emptied` holding; wrote `fixtures/machines/seeded/cargo.json`, 262,318 bytes, 49 events and 6 reads of each box |

The later track's twelfth group's runs, on 2026-12-20, each through the
game lock at `--version 26.4` on the frozen driver (`65a6f7373fb8`), used
as frozen: `--family captures` first, then `--family bubbles` and
`--family streams`, each family vendored by its own run. The steward's
digests of the tree before and after each run found only the files that
run writes changed; the development runs wrote nothing. The machine stood
at loads of about 4 to 35 from other agents' work through them, and the
first attempt at `--family streams`, at a load of about 22, came back with
52 executions of 11 cases `bench: running on tick 0`, and its second
launch's server exiting 52, and was refused on 76 harness faults, nothing
written: its chunks were not ready within the driver's await (CLAUDE.md,
"A busy machine starves a large launch"). Run again at a load of 4 to 8,
it came back whole.

| run | took | what ran |
| --- | --- | --- |
| `--family captures --dry-run` | -- | the plan: 64 cases in two launches of 7 batches each, 851 and 704 chunks, under bounds of 1,861 s and 1,857 s, 10 copies a case; nothing run |
| `--family captures --quick` | 24.30 s | one launch of 22.9 s, 2 batches, 282 chunks: 64 cases, one copy each, every first wake changing exactly its cells -- the stream's 8, 16 and 24, its twin's 8, the lift's 4, 5 and 6, its twin's 4 -- and every second wake none; `gate 10: 64 captures, 4 units`; `proven.py` and 40 family fixtures standing as they were; nothing written |
| `--family captures` | 164.46 s | two launches of 71.3 s and 90.4 s under bounds of 1,861 s and 1,857 s, 7 batches each, 851 and 704 chunks, no players: 64 cases, 10 copies of 10 each, at ten interior classes, the first wakes as above in every copy, one trace a case; `gate 10: 64 captures, 4 units`; wrote `fixtures/machines/captured/captures.json` (865,040 bytes) and `captured.py` (2,567 bytes), `proven.py` and 40 family fixtures standing as they were |
| `--family streams --quick` | 20.99 s | one launch of 19.1 s, 1 batch, 154 chunks: 32 cases, one copy each, the stream of 1, 2 and 3 units `first` 35, 52 and 69 and `all` 539, 556 and 573 in every frame, its twin failing at `first`; nothing written |
| `--family bubbles --quick` | 31.48 s | one launch of 29.4 s, 1 batch, 124 chunks: 32 cases, one copy each, the lift of rise 3, 4 and 5 `first` 22, 24 and 25 and `all` 526, 528 and 529 in every frame, its twin failing at `first`; nothing written |
| `--family bubbles` | 54.09 s | two launches of 27.0 s and 25.4 s under bounds of 1,832 s and 1,829 s, 4 batches each, 379 and 283 chunks, no players: 32 cases, 10 copies each at ten interior classes, one copy an execution, the lift of rise 3, 4 and 5 10 of 10 in every frame, one trace a case, `first` 22, 24 and 25, `all` 526, 528 and 529 and `none_left` at the `all` tick, every wake 0, and its twin at 3 0, failing at `first`; wrote `fixtures/machines/bubbles.json` (490,767 bytes) and `proven.py`; run again after `streams` at 56.63 s, two launches of 27.9 s and 27.0 s, every case as before and every file already as composed, nothing written |
| `--family streams` | 58.11 s | two launches of 28.2 s and 27.9 s under bounds of 1,835 s and 1,832 s, 4 batches each, 479 and 390 chunks, no players: 32 cases, 10 copies each at ten interior classes, the stream of 1, 2 and 3 units 10 of 10 in every frame, one trace a case, `first` 35, 52 and 69, `all` 539, 556 and 573 and `none_left` at the `all` tick, every wake 0, and its twin at 1 0, failing at `first`; wrote `fixtures/machines/streams.json` (711,583 bytes) and `proven.py`, then 1,337,578 bytes: 1,900 verdicts over 479 layouts, the 1,836 before the group each as it was, `PLAYED` twenty-two entries, `CLASSES` two classes and `TILINGS` twenty-five |
| `bench_machine.py --make-streams`, then its `--seeded`, twice | the server 8.0 s and 6.3 s | development runs over two worlds made afresh, 0.60 s and 0.54 s each: one launch each, 4 boxes over 1 region file, 12 steps after no puts, each `spawn_abs` making its one item entity, every count, block and sameness asked holding; to scratch |
| the same, with `--vendor` | 0.60 s and 7.88 s | the world made, `finish()` finding nothing and leaving nothing not judged; then one launch, the server 7.1 s, the same boxes and steps -- drops of 16 iron ingots, waits of 208, 248, 188 and 188 ticks and a read after each -- every count, block and sameness asked holding; wrote `fixtures/machines/seeded/streams.json`, 93,757 bytes, 37 events and 24 snapshots |

**The 26.4.1 rerun.** Once every other probe had been run at 26.4.1
("Library tooling", above), `python tools/probe_machines.py --version
26.4.1 --all --heap 24G` ran every family again, through the game lock.
Its first attempt, from 19:38 on 2026-12-20 to 13:29 the next day, 64,244
s, was refused with nothing written: the calibration it runs first, at a
load of about 38 from another project's jobs, timed out
(`calibrate_alone: ... bench: running on tick 0`), and the probe ran its
two launches anyway, 28,976.8 s and 31,110.2 s, in which every one of the
2,012 cases a launch gave its expected verdict, before refusing on that
fault, and kept no work directory. A vendoring run now stops right after a
failed calibration, before any launch (`refused before any launch: the
calibration did not pass; nothing run, nothing written`), and a development
run still runs and names the fault at the end (CLAUDE.md, "A calibration
is the first thing a run does"). The second, `--all --heap 24G --keep`,
from 20:05:32 on 2026-12-21 to 09:18:18 the next morning at a load of 3 to
6, real 47,566 s, found its calibration ready at every distance, then ran
two launches of 2,012 cases in 611 batches, 1,526,086 and 1,524,504
chunks, of 23,230.6 s and 20,305.0 s, ending `gate 8: 2687 travels of 442
cases replayed, 560 flights, 7 still poses with none` and `gate 9: 271
cases contained, 2 tripped as built`. It wrote all forty family fixtures
and `proven.py`, 1,340,041 bytes, naming 26.4.1 at DataVersion 5141. Held
to the 26.4 records, it holds the same 479 layouts and 1,900 verdicts,
every outcome and measure as it was, `PLAYED` twenty-two entries, `CLASSES`
two classes and `TILINGS` twenty-five; the seams were planned anew, and
only what is chance moved: eleven NightLights twins' first failure at
`midnight` and five their `deterministic` flag, wake changes and trace, the
daylight detector's 20-tick beat; the bench's spawn and drop counts in six
containment records; the gourd twin's `groups_met` in eight; and 120
spreads. A machine in a world 26.4 saved is `static` from then on
(`older_world`), which the default `proof=` refuses.

The later track's thirteenth group's runs, on 2026-12-22, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`), used
as frozen and nothing queued for it: `--family elevators`, then `--family
fields --heap 24G`, each family vendored by its own run, the steward's
digests of the tree before and after each finding only the files that run
writes changed, at a load of 2.9 to 7.8 for the elevators and 3.0 at its
start and 1.9 at its end for the fields; the development runs wrote
nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family elevators --quick` | 12.21 s | one launch of 10.7 s, 1 batch, 122 chunks: 32 cases, one copy each, the elevator of rise 3, 4 and 5 `risen` 9, 11 and 13 and `sunk` 12, 15 and 19 in every frame, its twin failing at `risen`; nothing written |
| `--family fields --launches 1 --repeats 1 --heap 24G` | 504.26 s | one launch of 476.2 s, 40 batches, 21,263 chunks: 40 cases, 272 copies each at all 256 classes and 16 seams, every rule case 272 of 272, `flooded` 4, `reached` 39, `taken` 4 and `dry` 44, its only play the lever's `powered`, and the twin failing at `flooded`; nothing written |
| `--family elevators` | 58 s | two launches of 28.6 s and 27.0 s under bounds of 1,832 s and 1,830 s, 4 batches each, 390 and 301 chunks, no players: 32 cases, 10 copies each at ten interior classes, one copy an execution, the elevator of rise 3, 4 and 5 10 of 10 in every frame, one trace a case, `risen` 9, 11 and 13, `sunk` 12, 15 and 19, `stays_up` and `stays_down` 0, every wake 0, nothing played, and its twin at 3 0, failing at `risen`; `gate 9: 32 cases contained, 0 tripped as built`; wrote `fixtures/machines/elevators.json` (518,391 bytes) and `proven.py` |
| `--family fields --heap 24G` | 4,408 s | two launches of 2,079.7 s and 2,102.7 s under bounds of 52,467 s and 52,492 s, 40 batches each, one case a batch, 105,555 and 106,382 chunks, no players: 40 cases, 2,720 copies each at all 256 classes and 16 seams, wheat `harvest` and `unconverted`, carrots and potatoes 2,720 of 2,720 in every frame, traces differing by chance, `flooded` 4, `reached` 39, `taken` 4 and `dry` 44, every wake 0, no `overdue` fault, and its twin 0, failing at `flooded`; wrote `fixtures/machines/fields.json` (4,688,950 bytes) and `proven.py`, then 1,385,896 bytes: 1,964 verdicts over 487 layouts, the 1,900 before the group each as it was, `PLAYED` twenty-two entries, `CLASSES` two classes and `TILINGS` twenty-six |
| `bench_machine.py --make-floods`, then its `--seeded` with `--vendor` | 0.54 s and 5.99 s | the world made, `finish()` finding nothing and leaving nothing not judged, the field at hash class 12; then one launch, the server 5.4 s, 3 boxes over 1 region file, 25 steps after no puts and a wait of 20 ticks, its 17 `--holds-at`, 1 `--holds-between`, 128 `--expect`, 4 `--entity-in` and 2 `--same-blocks` holding, the chest 64 wheat and 172 seeds; wrote `fixtures/machines/seeded/floods.json`, 84,092 bytes, 40 events and 21 snapshots |

The later track's fourteenth group's runs, on 2026-12-23, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`),
used as frozen and nothing queued for it: `probe_contents.py`, for the
livestock's entity cases, then `--family captures` again, for the
cooker's trough, then `--family pens`, `--family shears --heap 24G` and
`--family cookers --heap 24G`, each family vendored by its own run, and
the herds' seeded run; the steward's digests of the tree before and after
each finding only the files that run writes changed, at loads of about 2
to 12 from other agents' work through them; the development runs wrote
nothing.

| run | took | what ran |
| --- | --- | --- |
| `probe_contents.py ... --check`, then the write | 17 s and 16 s | the check finding `2 of 2 files differ from their composition; nothing written`, every committed answer as it stood; the write, 18 kinds, 82 block-entity cases at each game, the plain sweep 1,536, 1,657, 1,685 and 1,685 items, 354 signal rows, 15 witnesses and 87 entity cases at 5141 through `Bench.java` `65a6f7373fb8`, `contents.json` 307,318 bytes and `contents_facts.py` 21,402 ("The contents probe", below) |
| `--family captures --quick` | 18.69 s | one launch of 17.1 s, 2 batches, 314 chunks: 72 cases, one copy each, the trough's first wake changing its one cell; `gate 10: 72 captures, 5 units`; `proven.py` and 44 family fixtures standing as they were; nothing written |
| `--family captures` | 122.11 s | two launches of 61.2 s and 58.1 s under bounds of 1,869 s and 1,864 s, 8 batches each, 947 and 768 chunks, no players: 72 cases, 10 copies of 10 each at ten interior classes, the four committed units' 64 cases byte for byte and the trough's 8 passing in every copy, wake 1, its one cell `water[level=1]` at `(2, 2, 1)`; `gate 10: 72 captures, 5 units`; wrote `fixtures/machines/captured/captures.json` (893,302 bytes) and `captured.py` (2,745 bytes), `proven.py` and 44 family fixtures standing as they were |
| `--family pens --quick` | 16.28 s | one launch of 14.1 s, 1 batch, 56 chunks: 16 cases, one copy each, `crammed` passing in every frame, `culled` 11, and its twin failing at the beef; `gate 9: 16 cases contained, 0 tripped as built`; nothing written |
| `--family shears --quick` | 31.74 s | one launch of 29.7 s, 1 batch, 662 chunks: 32 cases, `fires` at 16 classes and 16 residues, 32 copies, `armed` 2 and `armed_again` 2, the stages one copy each, `shorn` 6, and its twin failing at `armed`; `gate 9: 16 cases contained, 0 tripped as built`, `gate 11: 8 staged frames, 16 stages`; nothing written |
| `--family cookers --launches 1 --repeats 1 --heap 24G` | 103.23 s | one launch of 97.1 s, 2 batches, 5,041 chunks: 56 cases, `fires` and `loaded` at every class and residue, 272 copies, `first_fire` 5 and 4, `fed` 179, `thrown` 189 and 188, the stages one copy each, `fired` 13, `on_slab` 9, `gone` 392, and its twin failing at `first_fire`; `gate 9: 32 cases contained, 0 tripped as built`, `gate 11: 8 staged frames, 32 stages`; nothing written |
| `--family pens` | 49.51 s | two launches of 22.4 s and 25.7 s under bounds of 1,816 s and 1,815 s, 2 batches each, 174 and 138 chunks, no players: 16 cases, 10 copies each at ten interior classes, `crammed` 10 of 10 in every frame, traces differing by chance, `culled` 11 to 13 over the copies, every wake 0, nothing played, and its twin 0, failing at `beef`; `gate 9: 16 cases contained, 0 tripped as built`; wrote `fixtures/machines/pens.json` (639,424 bytes) and `proven.py` |
| `--family shears --heap 24G` | 385.13 s | two launches of 173.9 s and 180.0 s under bounds of 2,241 s and 2,240 s, 4 batches each, 14,011 and 13,982 chunks, no players: 32 cases, `fires` 2,720 of 2,720 in every frame, one trace a frame, `armed` 2 and `armed_again` 2, `shears` and `grazes` 10 of 10, `shorn` 6, `bitten` 39 to 5,322 and `regrown` 1 to 15 over the copies, every wake 0, the only play a dispenser's `triggered`, and its twin 0, failing at `armed`; `gate 9: 16 cases contained, 0 tripped as built`, `gate 11: 8 staged frames, 16 stages`; wrote `fixtures/machines/shears.json` (249,698 bytes) and `proven.py`, `STAGED` new |
| `--family cookers --heap 24G` | 1,002.73 s | two launches of 485.4 s and 471.1 s under bounds of 2,588 s and 2,586 s, 9 batches each, 24,741 and 24,673 chunks: 56 cases, `fires` and `loaded` 2,720 of 2,720 in every frame, one trace a frame, `first_fire` 5 and 4, `fed` 179 and `thrown` 189 and 188, `lays`, `cooks`, `brood` and `boxed` 10 of 10, `fired` 13, `on_slab` 9 and `gone` 392 after it, `brood` leaving a cooked chicken in every copy, every wake 0, the only play a dispenser's `triggered`, and its twin 0, failing at `first_fire`; `gate 9: 32 cases contained, 0 tripped as built`, `gate 11: 8 staged frames, 32 stages`; wrote `fixtures/machines/cookers.json` (707,397 bytes) and `proven.py`, then 1,426,446 bytes: 2,012 verdicts over 493 layouts, the 1,964 before the group each as it was, `PLAYED` twenty-two entries, `CLASSES` two classes, `TILINGS` twenty-six and `STAGED` two pins of eight frames each |
| `bench_machine.py --make-herds`, then its `--seeded` with `--vendor` | 0.40 s and 6.55 s | the world made, `finish()` finding nothing and leaving 8 nets not judged, the cooker at hash class 14 and the station at 3; then one launch, the server 5.8 s, 3 boxes over 2 seeded files, 1 put and 44 steps after it and a wait of 40 ticks, its 6 `--holds-at`, 4 `--holds-between`, 3 `--expect`, 2 `--entity-at`, 1 `--entity-in` and 1 `--entities-in` holding; wrote `fixtures/machines/seeded/herds.json`, 73,948 bytes, 63 events and 24 snapshots |

The later track's fifteenth group's runs, on 2026-12-23, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`), used
as frozen and nothing queued for it: `--family apiaries`, then `--family
timbers --heap 24G`, each family vendored by its own run, and the grove's
seeded run; the steward's digests of the tree before and after each finding
only the files that run writes changed, at loads of about 3 to 6; the
development runs wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family apiaries --quick` | 24.4 s of server | one launch, 1 batch, 686 chunks: 16 cases, 16 classes and 16 residues, 32 copies, the station 32 of 32 in every frame, `armed` 2, `cut` 6, `dark` 8 and `comb` 30, its twin 0; nothing written |
| `--family timbers --quick` | 61.7 s | one launch of 58.3 s, 1 batch, 1,896 chunks: 32 cases, 32 copies each, the first run of the farm's 86 blocks by the probe, `fells`, `full` and `grows` 32 of 32 in every frame, `out` 6, `stored` 8, `cut` 12, `home` 14 and `freed` 8, its twin 0; nothing written |
| `--family apiaries` | 298 s | two launches of 134.4 s and 151.0 s under bounds of 2,289 s, 3 batches each, 15,767 and 15,780 chunks, no players: 16 cases, 2,720 copies each at all 256 classes and 16 seams, `fills` 2,720 of 2,720 in every frame, one trace a frame, `armed` 2, `cut` 6, `dark` 8 and `comb` 30 at both cuts, every wake 0, its play a hive's `honey_level` and a dispenser's `triggered`, and its twin 0, failing at `armed_1`; wrote `fixtures/machines/apiaries.json` (314,218 bytes) and `proven.py`, `PLAYED` twenty-three entries, the hive's new |
| `--family timbers --heap 24G` | 1,179 s | two launches of 539.3 s and 536.9 s under bounds of 3,518 s and 3,519 s, 16 batches each, 54,587 and 54,610 chunks, no players: 32 cases, 2,720 copies each at all 256 classes and 16 seams, `fells`, `full` and `grows` 2,720 of 2,720 in every frame, 65,280 trees grown and felled, one trace a frame, `out` 6, `stored` 8, `cut` 12, `home` 14 and `freed` 8, every wake 0, no `overdue` tick, its play the pistons' `extended`, and its twin 0, failing at `out_0`; wrote `fixtures/machines/timbers.json` (2,526,837 bytes) and `proven.py`, then 1,452,546 bytes: 2,044 verdicts over 497 layouts, the 2,012 before the group each as it was, `CLASSES` two classes, `TILINGS` twenty-six and `STAGED` two pins |
| `bench_machine.py --make-grove`, then its `--seeded` with `--vendor` | 0.49 s and 6.16 s | the world made, `finish()` finding nothing and leaving 11 findings not judged, the station at hash class 14 and the farm at 0; then one launch, the server 5.6 s, 2 boxes over 1 region file, 13 steps after no puts and a wait of 6,040 ticks, its 6 `--holds-at` and 67 `--expect` holding; wrote `fixtures/machines/seeded/grove.json`, 49,254 bytes, 22 events and 12 snapshots |

The later track's sixteenth group's runs, on 2026-12-24, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`), used
as frozen and nothing queued for it: `--family captures`, then `--family
grinders`, then `--family towers --heap 24G`, each family vendored by its
own run, and the dungeon's seeded run; the steward's digests of the tree
before and after each finding only the files that run writes changed; the
development runs, and the first `towers` run, wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family captures --quick` | 24 s | one launch, the server 22.4 s, 2 batches, 346 chunks: 80 cases, the sump settled with 70 cells changed; nothing written |
| `--family captures` | 129 s | two launches of 64.7 s and 61.6 s under bounds of 1,874 s and 1,867 s, 8 batches each, 1,101 and 894 chunks: 80 cases, 10 copies each, six units, the sump's last flow at tick 35, the five committed units byte for byte; `gate 10: 80 captures, 6 units`; wrote `fixtures/machines/captured/captures.json` (1,132,254 bytes) and `captured.py` (6,509) |
| `--family grinders --quick` | 25 s | one launch, the server 20.0 s, 3 batches, 160 chunks: 40 cases, every rule case passing and the twin failing at `landed`; nothing written |
| `--family towers --quick --heap 24G` | 116 s | one launch, the server 105.3 s, 40 batches, 7,253 chunks: 40 cases, `flushes` 32 of 32 in every frame, the stages one copy each; nothing written |
| `--family grinders` | 179 s | two launches of 79.7 s and 87.5 s under a bound of 1,893 s, 14 batches each, 734 and 738 chunks: 40 cases, 10 copies each, `falls`, `grinds_zombie`, `grinds_skeleton` and `kept` 10 of 10 in every frame, `landed` 260, `filled` 852 to 2,914 for zombies and 723 to 2,611 for skeletons over the copies, every wake 0, and its twin 0, failing at `landed`; `gate 9: 40 cases contained, 0 tripped as built`; wrote `fixtures/machines/grinders.json` (2,420,249 bytes) and `proven.py`, 1,464,822 bytes |
| `--family towers --heap 24G`, the first | 2,781 s | two launches of 1,501.0 s and 1,067.9 s: every case its expected verdict, and refused by gate 11, 8 faults, `flushes` having left 10 traces a frame, one an execution, since its `AwaitClock` wrote the game time into each; nothing written |
| `--family towers --heap 24G` | 4,569 s | two launches of 1,933.2 s and 2,367.9 s under bounds of 36,513 s and 36,522 s, 40 batches each, 83,743 and 84,056 chunks, at a load of 20 to 42 for most of it and no harness fault: 40 cases, `flushes` 2,720 of 2,720 in every frame at all 256 classes and 16 seams, one trace a frame, `flood` 24, `far` 59, `back` 536, `dry` 571, `again` 1,052 and `stopped` 26, `sweeps`, `noon` and `midnight` 10 of 10, `dead` 177, 5 to 63 items at noon (mean 31.8) and 3 to 55 at midnight (31.7) over 80 copies each, every wake 0, and its twin 0, failing at `back`; `gate 9: 24 cases contained, 0 tripped as built`, `gate 11: 8 staged frames, 24 stages`; wrote `fixtures/machines/towers.json` (6,001,136 bytes) and `proven.py`, then 1,479,553 bytes: 2,076 verdicts over 501 layouts, the 2,044 before the group each as it was, `PLAYED` twenty-three entries, `CLASSES` two classes, `TILINGS` twenty-six and `STAGED` three pins |
| `bench_machine.py --make-dungeon`, then its `--seeded` with `--vendor` | 1.5 s, and 7 s, the server 6.4 s | the world made, `finish()` finding nothing and leaving 1 finding not judged, the tower at hash class 0; then one launch, 2 boxes over 1 region file, 24 steps after no puts and a wait of 6,040 ticks, its 98 `--expect`, 47 `--holds-at`, 3 `--holds-between`, 2 `--entities-in` and 1 `--same-blocks` holding; wrote `fixtures/machines/seeded/dungeon.json`, 569,723 bytes, 32 events and 10 snapshots |

The later track's seventeenth group's runs, on 2026-12-27, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`), used
as frozen and nothing queued for it: `--family captures`, then the two
families once each as development runs, `--launches 1`, then `--family
ironworks` and `--family portals`, each family vendored by its own run, and
the foundry's seeded run; the steward's digests of the tree before and after
each finding only the files that run writes changed; the development runs
wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family captures` | 173 s | two launches of 89.2 s and 79.6 s under bounds of 1,905 s and 1,899 s, 12 batches each, 1,499 and 1,281 chunks: 112 cases, 10 copies each, eight units, the sluice's 28 flows and the race's seven a lane last settled at tick 35, the six committed units byte for byte; `gate 10: 112 captures, 8 units`; wrote `fixtures/machines/captured/captures.json` (1,333,518 bytes) and `captured.py` (8,583) |
| `--family ironworks --launches 1` | 104 s | one launch, the server 100.9 s, 10 batches, 365 chunks: 24 cases, 5 copies each, every rule case passing and the twin failing at `made`; nothing written |
| `--family portals --launches 1` | 91 s | one launch, the server 79.2 s, 15 batches, 1,074 chunks: 64 cases, 5 copies each, every rule case passing and the twin failing at `dead`; nothing written |
| `--family ironworks` | 191 s | two launches of 93.8 s and 92.5 s under a bound of 200,541 s, which `nights`' waits on the clock set, 10 batches each, 365 and 345 chunks: 24 cases, 10 copies each, `golems` and `nights` 10 of 10 in every frame, `made` 39 to 546, `first` 361 to 932, `second` 1,252 to 2,887 and `day3` 0 to 11,669 over 80 copies, every wake 0, and its twin 0, failing at `made`; `gate 9: 24 cases contained, 0 tripped as built`; wrote `fixtures/machines/ironworks.json` (1,746,689 bytes) and `proven.py`, 1,490,608 bytes |
| `--family portals` | 186 s | two launches of 84.0 s and 81.3 s under bounds of 1,908 s and 1,905 s, 15 batches each, 1,074 and 1,000 chunks: 64 cases, 10 copies each, `falls`, `walks` and `spawns` 10 of 10 in every frame they ran in, `dead` 178 for `falls` and 232 to 452 for `walks`, one piglin left alive on its chicken in 15 of `spawns`' 320 copies and none in the rest, and its twin 0, failing at `dead`, all 24 piglins alive at 1 health in every copy; `gate 9: 64 cases contained, 0 tripped as built`; wrote `fixtures/machines/portals.json` (542,406 bytes) and `proven.py`, 1,518,008 bytes |
| `bench_machine.py --make-foundry`, then its `--seeded` with `--vendor` | 0.7 s, and 28.59 s, the server 27.9 s | the world made, `finish()` finding nothing and leaving nothing not judged; then one launch, 3 boxes over 1 region file, 41 steps after no puts and a wait of 6,040 ticks, its 4 `--entities-in`, 3 `--holds-between` and 191 `--expect` holding; wrote `fixtures/machines/seeded/foundry.json`, 299,733 bytes, 53 events and 12 snapshots |

The later track's eighteenth group's runs, on 2026-12-31, each through the
game lock at `--version 26.4.1` on the frozen driver (`65a6f7373fb8`), used
as frozen and nothing queued for it: `--family alus` as development runs,
twice with `--quick` and twice with `--launches 1`, then whole, and the
arithmetic units' seeded run; the development runs wrote nothing.

| run | took | what ran |
| --- | --- | --- |
| `--family alus --quick`, twice | 22 s each | one launch, the server 15.5 and 15.2 s, 1 batch, 392 chunks: 40 cases, 1 copy each, the unit passing at 1, 2, 3 and 8 bits and the twin failing in every frame; nothing written |
| `--family alus --launches 1`, twice | 53 and 62 s | one launch, the server 46.0 and 54.6 s, 5 batches, 1,417 chunks: 40 cases, 5 copies each, as above; nothing written |
| `--family alus` | 109 s | two launches of 51.5 s and 47.6 s under bounds of 1,868 s and 1,862 s, 5 batches each, 1,417 and 1,205 chunks, at a load of 5 to 8: 40 cases, 10 copies each, the unit 10 of 10 in every frame, one trace a case and every wake 0, `ripple` 42, 50, 58 and 98 and `zero` 56, 64, 72 and 112 at 1, 2, 3 and 8 bits, and its twin 0, its `ripple` 42 and its zero lamp never going dark; wrote `fixtures/machines/alus.json` (7,882,494 bytes) and `proven.py`, 1,542,204 bytes: 2,172 verdicts over 513 layouts, the 2,132 before the group each as it was, `TILINGS` twenty-eight |
| `bench_machine.py --make-alu`, then its `--seeded` with `--vendor` | 11.9 s, and 6.00 s, the server 5.4 s | the world made, `finish()` finding nothing and leaving nothing not judged; then one launch, 4 boxes, 2 of them read only first and last, over 1 region file, 96 steps after no puts and a wait of 20 ticks, its 98 `--expect` and 4 `--same` holding; wrote `fixtures/machines/seeded/alu.json`, 210,356 bytes, 113 events and 30 snapshots |

### `bench_machine.py`

```bash
python tools/bench_machine.py <world> --box X0 Y0 Z0 X1 Y1 Z1 [--frame X Y Z FACING [--mirrored]]
python tools/bench_machine.py --schematic FILE
    [--scenario FILE ...] [--frames identity|all] [--site X Y Z]
    [--name NAME] [--dimension DIM] [--record OUT.json] [--repro DIR]
    [--version 26.4.1] [--quick] [--dry-run] [--keep]
python tools/bench_machine.py <world> --seeded --box ... [--box ...]
    [--put X Y Z ITEM COUNT [SLOT] ...]
    [--then use X Y Z | --then wait N | --then read NAME | --then time N
     | --then grow X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]
     | --then press X Y Z | --then drop X Y Z ITEM COUNT
     | --then spawn X Y Z TYPE [NBT] [no-free-will]
     | --then discard TYPE X0 Y0 Z0 X1 Y1 Z1
     | --then place X Y Z STATE ...]
    [--wait TICKS]
    [--holds X Y Z ITEM COUNT ...] [--holds-at NAME X Y Z ITEM COUNT ...]
    [--holds-between NAME X Y Z ITEM LOW HIGH ...]
    [--expect NAME X Y Z STATE ...]
    [--same NAME NAME X0 Y0 Z0 X1 Y1 Z1 ...]
    [--same-blocks NAME NAME X0 Y0 Z0 X1 Y1 Z1 ...]
    [--entity-at NAME X Y Z TYPE [resting] [PATH=VALUE ...] ...]
    [--mover TYPE X Y Z X Y Z ...] [--emptied TYPE X Y Z ...]
    [--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1 ...]
    [--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1 ...]
    [--box-ends X0 Y0 Z0 X1 Y1 Z1 ...] [--vendor PATH]
python tools/bench_machine.py --make-seeded DIR [--away]
python tools/bench_machine.py --make-slices DIR
python tools/bench_machine.py --make-machines DIR
python tools/bench_machine.py --make-clocks DIR
python tools/bench_machine.py --make-doors DIR
python tools/bench_machine.py --make-farms DIR
python tools/bench_machine.py --make-flyers DIR
python tools/bench_machine.py --make-passages DIR
python tools/bench_machine.py --make-memories DIR
python tools/bench_machine.py --make-lifts DIR
python tools/bench_machine.py --make-shows DIR
python tools/bench_machine.py --make-harvests DIR
python tools/bench_machine.py --make-stalls DIR
python tools/bench_machine.py --make-cargo DIR
python tools/bench_machine.py --make-streams DIR
python tools/bench_machine.py --make-floods DIR
python tools/bench_machine.py --make-herds DIR
python tools/bench_machine.py --make-grove DIR
python tools/bench_machine.py --make-dungeon DIR
python tools/bench_machine.py --make-foundry DIR
python tools/bench_machine.py --make-alu DIR
```

The shipped verdict table holds the layouts `probe_machines.py` vendored. A
session that lays a layout the table lacks -- a rule in another casing, a
machine of its own -- earns `run` for it here: the bench reads the box of a
world (a copy), or a schematic, as a circuit, hands the layout to the test
server through the same planner, driver and judge the probe uses, sets the
static model's reading of the layout beside what the game did in the wake,
and with `--record` writes a bench file that `Builder(verdicts=)` reads
beside the shipped table. The bracketed options after `--schematic FILE` go
with either read. `--version` is the installed game it runs, the shipped
table's by default; every case is built at the shipped table's DataVersion,
so a run of another game is refused before it launches. `--dry-run` reads,
plans and prints the plan, and runs nothing; `--keep` keeps the harness's
work directories.

**Reading** writes nothing to the world. Refused before anything is run,
every reason found printed: the world open in the game, since a read may
tear; a box chunk never generated, or not finished; a chunk older than
26.2's 4903, the oldest game whose block entities and items were read from
the game, or newer than the running game; a block entity or an entity in a
chunk not at the running game's DataVersion -- an entity chunk that records
none among them -- which the game's fixer would upgrade as it loads it, so
the run would judge another layout; a block entity a box chunk stores where
no read can place it, its `x`, `y` and `z` not three whole-number tags in a
Java `int`'s range or its column outside that chunk, since the game places
such a one its own way as it loads the chunk (javap,
`BlockEntity.getPosFromTag`); entity storage that does not read, or that
holds an entity whose `Pos` is not three finite numbers, since entities may
stand there; a structure void standing in the box, a paste's
hole and never a block of a machine; and whatever `Circuit.read` refuses,
among it a dust that does not stand as the wire rule derives it over the box
alone, as a box cutting through a machine leaves one, and, since the later
track's twelfth group, flowing water, which it kept as found before: a
level alone does not say which capture the game settled it in, so a
machine holding a `Part.stream` is benched from its schematic, whose
`Streams` names each stream's capture, never from a box. A bubble column
in the box reads as `Part.bubbles`. The box is read in the
dimension `--dimension` names, and with none in the one the save's player
stands in, else the overworld, as every read of a save chooses
(`MinecraftSave.dimension`). `--frame X Y Z FACING [--mirrored]` reads the
box in the frame it was written by -- the floor block under the rule's local
`(0, 0, 0)`, its turn and its hand -- so its pin is the unturned layout a
later `Builder.machine` looks up; with none, `Frame((x0, y0 - 1, z0))`,
facing south, so local `(0, 0, 0)` is the box's low corner.

**A box holding terrain pins a layout with terrain.** Every non-air cell of
the box is the layout, and air is no cell of one, so a box may run past the
machine through air; but anything else standing in the box is pinned with
the machine, and a box leaving out a block of the machine pins another
layout again, neither of them a layout any Builder looks up. A machine laid
on the ground holds the ground in its box wherever its casing course does
not reach -- 110 of the 132 cells of a LampSwitch's floor course -- so a box
read off one pins the ground with it: bench a machine standing on air, as
`tests/test_bench_machine.py` stamps a HopperRun two blocks over the scene's
stone, or bring a rule in as a schematic. The bench prints the pin before it
runs anything, and a file recorded of it serves every circuit whose
`layout_digest()` is that, at the frames it is recorded at, and nothing
else.

`--schematic FILE` reads a `.schem`, a structure `.nbt` or a `.litematic`
instead (`Circuit.from_schematic(intent=True)`), in its own frame: facing
south, its origin the floor block under local `(0, 0, 0)`. One that
`Circuit.to_schematic` wrote gives its intent back, its ports among it, and
is refused where its cells were turned or edited since; any other is read as
its cells alone.

**Scenarios.** Each `--scenario` file holds one scenario's JSON
(`Scenario.to_json`) or a list of them, its cells the circuit's own local
ones: for a box read in the frame it was written by, the rule's own; with no
`--frame`, counted from the box's low corner. A port's name is resolved only
against a schematic that carries a circuit's intent: a box read from a world
has no ports, nor has a schematic another tool wrote, so a scenario for
either names cells, and one naming a port is refused, saying so. Also
refused, naming the file: one that does not open or read as JSON, an empty
list, an entry that is no scenario, and a scenario's name given a second
time, in one file or another, since a case is told apart by its scenario's
name. With none given it runs `idle`: at rest through its wake and two
hundred ticks after, block entities and all.

**A flight at a seamed site** is benched as it will be placed. A level
flying machine heading north or south, 62 blocks long or more, is seamed
wherever it stands, so no shipped verdict serves it (API.md, "A flight at a
seamed site"). Its rule placed at the site in the frame it will fly in is
written as a schematic by `Circuit.to_schematic`, which carries both its
flights and both its ports turned with it; its `trip`, mapped through the
same frame (`Scenario.mapped`, each cell to the read-back circuit's own and
each state's properties turned as the frame turns them), is saved as the
scenario file; and `--schematic FILE --scenario trip.json --site X Y Z
--record OUT.json`, `--site` the frame origin the read-back circuit stands
at, stands one more copy an execution at the site's residue, gate 8 holding
the flight poses the file carries. The session then writes the circuit read
back from that schematic, under `Builder(verdicts=OUT.json)` from a
worksite's builder with `allow_destruction=True`, since the verdict is
pinned to its digest and not the rule's. For a flyer the route has been
taken as far as a dry run only -- `tests/test_bench_machine.py`'s
`FlyerSchematicTests`, a flyer of distance 70 placed facing west at a
seamed site -- and never run in the game. **It was first run in the game
for the bomber** (the later track's eleventh group's G-5, a development
run on 2026-12-20 whose record is kept in the notes, never here):
`Bomber(6).bench()`, its obsidian shell round it, stood unturned at the
frame origin (8, 64, -8) -- the machine's own box at an interior class,
its shell's box seamed, residue 0xfe1e0 -- saved as a schematic, its
`sortie` as the scenario file, and `--schematic bomber.schem --scenario
sortie.json --site 8 64 -8 --frames identity --name Bomber --record
bomber-site.json`: two launches of one batch each, 2,426 and 2,404
chunks, no players, the servers 55.4 s and 72.8 s and the whole command
132 s, the case passing in 2,730 copies of
2,730 at all 256 classes and 17 residues, the site's among them, ending
`gate 8: 0 travels of 1 cases replayed, 2 flights, 0 still poses with
none` and `gate 9: 1 cases contained, 0 tripped as built`. With that file
merged (`proof.merged_verdicts`), `proof_of` asked through
`proof_subject` of `Bomber(6)` at that origin gives `run, 26.4` at the
seamed residue, where the shipped table gives `static`. `--site` is the frame origin
the layout will stand at, never the low corner of the shelled box: the
route takes the shell's box, and so its residue, from the layout turned by
a frame at that origin, as the writer does. **The route holds
gate 8 and gate 9 both** (above): the first development run of the same
command, before the fix, held gate 8 alone, so until then the record of an
explosive plan was not held to containment, where every run of every
family is; a second, after it, its servers 26.3 s and 27.2 s, held both,
and all three recorded the same bytes.

**Running.** The cases compile as `probe_machines.py` compiles a catalog
rule's, under the rule `--name` (`bench` unless named), family `"local"`,
each expecting a pass, at `--frames identity` (the read frame, the default)
or `all` (the eight turns and hands). A case the protocol cannot run is
refused before any launch, as the probe refuses it in every family but its
own self-tests: hoppers acting on one container in the order the game ticks
block entities, which a world sets as it loads a chunk; an entity no
contents value reads. A piston is run as any block is. Where the read frame's case is positional -- it holds dust or a
piston, whose updates go in an order a site's position fixes -- and the site
it will stand at is seamed, the planner stands one more copy an execution at
that site's residue, so a verdict recorded covers it: the site is
`--site X Y Z`, the frame origin it will stand at in the read frame's turn
and hand, and for a world box with none, where it stands; a schematic with
none names no site. Then every launch, gates 1 and 2 and the judge as the
probe holds them, and the game's verdict printed for every case with its
measures, a case that does not pass printed as a finding too; a harness
fault -- a gate, the run's header, a copy that did not come back -- refuses
the run, and nothing is judged. **Then gate 8**, as the probe holds a
vendored case to it (`probe_machines.motion_faults`, over every case
judged, sharing one account): where a case's scenario reads poses, the
motion model is replayed between each two the game left, each fault printed
as `gate 8: <fault>` and the run exiting 1, and the run ends with the
probe's own line (`probe_machines.account_line`), `gate 8: <n> travels of
<m> cases replayed, <k> still poses with none`, saying what it compared. A
case whose scenario reads no pose gives gate 8 nothing to compare and no
closing line, and where its layout holds a piston the run says so, once a
scenario -- `gate 8: the layout holds a piston and <scenario> reads no
pose, ...` -- since a verdict of it is of a moving layout the motion model
never followed; that refuses nothing. **Then gate 9**, containment, as the
probe holds it over every case judged (`probe_machines.gate9_faults`,
sharing that account): a case whose scenario plans entities or a charge
must trip exactly its plan's `trips` and record its sweep with nothing
keyed left alive and nothing a discard made, and a case that plans
nothing must carry no key, sweep or event of H1's ops (rule 2); each
fault is printed as `gate 9: <fault>` and the run exits 1, and a run that
judged a planned case ends with the probe's own line
(`probe_machines.gate9_line`), `gate 9: <n> cases contained, <t> tripped
as built`. Gate 9 came to the bench with the later track's eleventh
group: before it, a bench record of a layout that plans entities or a
charge was held to gate 8 alone. The bench's rule table for comparing
reads `redstone.ARM_RESTS` beside the families and the containers, so a
piston's arm and a moving piston each have a rest rule. `--quick` is one
launch of one repeat, a positional case at the diagonal's sixteen classes
and its seams.

**Comparing**, for each scenario over the box alone, as the test server
places it in air: per trace group of its case in the read frame, the cells
the first wake moved -- a state it changed, at once or as it settled, and a
block entity the game counts -- against the model's reading of the layout
with nothing round it (`redstone.rest_state`), each cell beside its six
neighbors. A cell the model faults that the game moved, and one it judges at
rest that the game left standing, agree. The four kinds that do not:

- `model_moves`, a model fault at a cell the game left standing;
- `game_moves`, a cell the model judged at rest that the game moved;
- `not_compared`, either of those where a neighbor of the cell moved in the
  wake, since that move may be what the cell answered;
- `not_judged`, a moved cell no rule of the model judges: one it leaves
  unjudged, a block no rest rule reads, a cell where the layout holds no
  block.

It prints `compared at <n> cells: the model and the game agree at <a>; <d>
disagreements`, each disagreement with its sites, and each cell set aside.
Only `model_moves` and `game_moves` are disagreements, and each is a fault
of the model, never the machine's: the run exits 1 and writes a reproduction
directory -- `--repro DIR`, else a new temporary one -- holding the read
frame's layout (`layout.schem`), each scenario (`scenario-<name>.json`) and
`report.json`, the model's reading beside the game's verdicts and the cells
each wake moved; and `--record` writes the game's passes all the same. For a
world box the model's reading over the world as it stands round the box is
printed beside: what the world changes in the model's answer is named, and
was not given to the game.

**Recording** (`--record OUT.json`). Only a run of two launches, five
repeats and sixteen seams writes one, as for every vendored fixture, and
never a scenario that puts the machine to no work: one recorded holds a
stimulus (`use`, `press`, `pulse`, `drop`, `time`, `put`) followed by an
observation (`record`, `wait_until`, `watch`, `loose`), as the driver is
handed its steps, since a pass of rest says nothing a machine does. So these
are refused before anything is launched: `--quick`; no `--scenario`, which
would record `idle`; a scenario that puts the machine to no work; a run of
another game, DataVersion or `Bench.java` than the shipped table's, beside
which no Builder reads the file, naming the probe's rerun; a file at the
path that is no bench file, or one of another game, DataVersion, driver or
protocol ("name another path"); and a layout at a frame the file already
holds under another rule, naming the `--name` to pass. After the run, a test
server that held other feature flags than the shipped table's, and a
composed text that does not read back through
`scenario.read_local_verdicts`, are refused, and nothing is written; and
so is a run in which gate 8 found a fault -- `not recorded: gate 8 found <n>
fault(s) ...`, exit 1 -- since a verdict is held to the motion model as a
vendored one is, and so is one in which gate 9 found a fault -- `not
recorded: gate 9 found <n> fault(s) ...`, exit 1 -- since a verdict is
recorded only where every copy was held contained
(`tests/test_bench_machine.py`'s
`test_a_fault_gate_9_finds_exits_1_and_refuses_record` and
`test_the_real_gate_9_holds_rule_2_over_a_case_that_plans_nothing`). A case
is written only where the game's verdict is a pass whose copies left one
trace; any other is printed as not recorded. The file is a family fixture of
family `"local"`, its header the game, DataVersion, feature flags,
`Bench.java` digest and protocol the shipped table names, and a `source`:
what was read and its name, the box, the frame, each chunk's DataVersion and
`level.dat`'s, the site a residue was named for, and the command that
records it again, every path as its last part, so no directory of the user's
is written. Cases merge over a bench file of the same header at the path: a
case of the same layout, frame and scenario is replaced, and one at a frame
where this run placed the layout otherwise is dropped, since it no longer
stands for it. What a Builder handed the file grants is what a shipped
verdict grants: `run` at a covered site, in the file's game, at its frames
and placed layouts; and a verdict of a member of an open casing class
counts among that member's passes on the class path, so it can widen where
the class's other casings are `equivalent` -- it never opens a class, since
`proven.CLASSES` is the shipped table's, and never grants `tiled` or
`model`. Where the
shipped table holds the same layout at the same frame, a verdict that agrees
with it on everything the game was given and how it ran adds its hash
classes and residues to it -- which is how a catalog rule earns `run` at a
seamed residue the probe never stood at -- and one that differs is refused
(`proof.merged_verdicts`).

**Seeded** (`--seeded`): the region, entity and POI files holding each
`--box` seeded into the test world and run in place by protocol 1 -- every
box's chunks forced, a mock player stood three blocks west and north of the
boxes and a block over the highest, the chunks awaited until they tick (up
to 6,000 ticks a box), a snapshot and an entity read of every box, each
`--put`, `--wait` ticks, then a snapshot and an entity read again -- and
held by `seeded_faults`: every stored block entity of each box typed-equal
(`Contents.read`) to the game's first snapshot, taken before any put; every
stored entity found by id in its cell with an equal `Occupant.read` in the
first entity read and in the last, which follows every tick of the run;
nothing extra; and each `--holds` count in the last snapshot. An entity
whose text does not read is found as such, naming why, and never as one the
game would not save, which the driver records with no text.
`--put X Y Z ITEM COUNT [SLOT]` is a player's put after the first reads,
into a cell of a box, of an item the game has, 1 to its stack size, into
slot 0 unless named; `--wait` is 20 ticks unless named;
`--holds X Y Z ITEM COUNT` is a count the last snapshot must hold, `any` for
every item together, and a count is of a container: one asked of a cell in
no box, or of a cell with no container there -- no block entity, or one
whose block has no slots, such as a comparator's, which keeps no `Items` --
is a fault, never read as a container holding nothing, which a count of 0
would pass. `--then`, repeatable and kept in the order given, works the
machine after the puts: `--then use X Y Z` pulls the lever there (protocol
1's `pull_abs`), `--then wait N` waits, `--then read NAME` takes a
snapshot `<NAME>_<i>` and an entity read of every box, and `--then time N`
sets the overworld clock to `N`, 0 to 24000 game ticks (protocol 1's
`set_time`, the test helper's `setTime`, as a scenario's `SetTime` sets
it), the bench's rules then holding it there, as they hold the noon every
run starts at, and `--then grow X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]`
gives the box between the two corners random ticks (protocol 1's
`random_tick_abs`, the `random_tick` op at absolute cells, above): from the
next tick every cell of it that ticks at random is ticked once a game tick,
the growth ending `TICKS` ticks after the step, 1 to 72000, as `--then wait
TICKS` ends -- `TICKS - 1` random ticks in all -- or sooner, in the first
tick the cell `X Y Z` holds `BLOCK`, a whole id the game has; a growth runs
beside the steps after it, so they wait for what it grows; and `--then
drop X Y Z ITEM COUNT` sets one item entity of `COUNT` of `ITEM` -- an
item the game has, 1 to a stack of it, refused in words otherwise -- at
rest at the floor center of the cell, which must lie in a `--box` (a drop
at a cell in no box is refused before anything is run), through
protocol 1's `spawn_abs` (`drop_step`), as a scenario's `Drop` sets one
at a copy's cell: nothing is thrown, and the driver is asked nothing new;
then come `--wait` and the last reads. A drop that did not make its one
item entity (`spawn_abs`'s `uuids` and `failed`) is a fault, and so is a
drop of `--then` that left no `spawn_abs` event at its cell, each drop
matched to the events in order -- where the driver stopped on an error,
that error already says why the steps after it left nothing. `--expect NAME X Y Z STATE` is a cell that must hold
that block in the read `NAME`, each property the text names as named, and
`--same NAME NAME X0 Y0 Z0 X1 Y1 Z1` two reads of one box that must be
equal cell for cell, block entities and entities with them; each that
fails is a fault, in words. Each box is refused as a read refuses one, and so is a
save in the layout before 26.1, which the test world is not. The boxes are
read, seeded, run and judged in one dimension: the one `--dimension` names,
else the one the save's player stands in, else the overworld, as a read
chooses (above); the case names it to the test server outright, since a test
that names none runs in the overworld. `--schematic`, `--frame`,
`--mirrored`, `--frames`, `--site`, `--scenario`, `--name`, `--record`,
`--repro` and `--quick` do not go with `--seeded`, and `--dry-run` prints
its steps and runs nothing.
`--vendor PATH` writes the result less its timings and the corner the test
server drew for its own test, once nothing is found;
`fixtures/machines/seeded/` is written so, and the suite judges it again
(`SeededTests`, `SeededAwayTests`, `SeededSlicesTests`,
`SeededMachinesTests`, `SeededClocksTests`, `SeededDoorsTests`,
`SeededFarmsTests`): `hopper_run.json` was written on 2026-11-28 by
`--seeded ... --vendor fixtures/machines/seeded/hopper_run.json`, over the
run below; `away.json` and `slices.json` by the commands `--make-seeded
--away` and `--make-slices` print, `away.json` on 2026-11-29 (one launch,
the server 7.8 s, one chunk forced and a mock player beside it) and
`slices.json` the same day over the tree the build's second review left
(one launch, the server 4.9 s, three boxes in two chunks, 35,958 bytes);
and `machines.json` by the command `--make-machines` prints, on
2026-11-29 (one launch, the server 9.2 s, two boxes over the two chunks it
forced and a mock player registered beside them, 29,543 bytes: 20 events
and the snapshots `first`, `shut`, `open` and `last` of each box), which
`SeededMachinesTests` judges against the world `machines_world` makes and
is red, by name, wherever the file is not there; and `clocks.json` by the
command `--make-clocks` prints, which `SeededClocksTests` judges against
the world `clocks_world` makes and is red, by name, wherever the file is
not there. Two development runs of that command on
2026-11-30, writing nothing of the repository, each took one launch, the
server 4.9 s and 4.8 s, five boxes over the two chunks forced and a mock
player registered beside them, and wrote 235,380 bytes alike: 184 events
and 33 reads of each of the 5 boxes -- `first`, the 31 its `--then` steps
name and `last`. The vendoring run, the command `--make-clocks DIR`
printed, run as printed through the game lock that afternoon, took one launch, the server 5.2 s by the harness's clock and
5.65 s for the whole command, 72 steps after no puts -- 6 uses, 33 reads
and 2 time sets -- every count, block and sameness asked holding, and
wrote `fixtures/machines/seeded/clocks.json`, 235,380 bytes; the making
took 0.42 s. And `doors.json` by the command `--make-doors` prints, which
`SeededDoorsTests` judges against the world `doors_world` makes and is
red, by name, wherever the file is not there: a development run of it
on 2026-11-30 took one launch, the server 4.8 s, and its vendoring run
that evening, the command `--make-doors DIR` printed run as printed
through the game lock, one launch, the server 4.7 s by the harness's
clock and 5.18 s for the whole command, four boxes over the two files
it seeded and 24 steps after no puts -- 6 uses, 10 reads and 8 waits --
every block, count and sameness asked holding; it wrote
`fixtures/machines/seeded/doors.json`, 158,341 bytes: 63 events and 12
reads of each of the 4 boxes, `first`, the ten its `--then` steps name
and `last`. The making took 0.40 s. And `farms.json` by the command
`--make-farms` prints, which `SeededFarmsTests` judges against the world
`farms_world` makes and is red, by name, wherever the file is not there.
Its cane is grown by `--then grow ... 40`, which gives the cane's box 39
random ticks, as a wait of 40 ends. A development run of the command on
2026-12-01, the smelter's chest read after every wait from 208 to 211 and
622 to 626 ticks after the puts, found its first ingot from the read after
209 and its ninth from the read after 625, so the run's reads at the
vendored `first` and `all`, 210 and 626, each come a tick after the ingot
it counts; and the development record, 55,877 bytes, came out byte for
byte the same across three runs of two separately made worlds. The
vendoring run, the command `--make-farms DIR` printed, on 2026-12-01 at a
load of about 3, took one launch, the server 5.0 s, and wrote
`fixtures/machines/seeded/farms.json`, 55,877 bytes, 40 events and eight
reads of each of the 3 boxes (`first`, `smelter_first`, `smelter_all`,
`cane_grown`, `cane_cut_1`, `cane_cut_2`, `gourd_cut` and `last`); the
making took 0.40 s. And `flyers.json` by the command `--make-flyers`
prints, which `SeededFlyersTests` judges against the world `flyers_world`
makes and is red, by name, wherever the file is not there. A development
run of the command on 2026-12-02 took one launch, the server 4.7 s, and
wrote 972,141 bytes. The vendoring run, the command `--make-flyers DIR`
printed, run as printed through the game lock that night, took one
launch, the server 4.4 s by the harness's clock and 4.86 s for the whole
command, three boxes over the one region file it seeded and 54 steps
after no puts -- 18 uses, 18 waits and 18 reads -- every block and
sameness asked holding; it wrote `fixtures/machines/seeded/flyers.json`,
972,141 bytes: 85 events and 20 reads of each of the 3 boxes, `first`,
`level_1` to `level_4`, `upright_1` to `upright_4`, `display_1` to
`display_10` and `last`, nearly all of it the display's box of 5,104 cells
stored whole at each read (484,943 bytes of snapshots against the flyers'
16,036 and 17,394), against the 150 KB its design estimated. The making
took 1.02 s. And `memories.json` by the command `--make-memories` prints,
which `tests/test_group6_runs.py`'s `SeededTests` judges and
`tests/test_bench_machine.py`'s `MemoriesWorldTests` holds the world and
the command to: its vendoring run, the command `--make-memories DIR`
printed, run as printed through the game lock on 2026-12-09, took one
launch, the server 5.0 s and 5.44 s for the whole command, 6 boxes over
the one region file it seeded and 119 steps after no puts, every count,
block and sameness asked holding; it wrote
`fixtures/machines/seeded/memories.json`, 314,507 bytes: 245 events and 37
reads, the RAM's and the calculator's whole boxes stored only at `first`
and `last`, against the about 1 MB its design estimated. The making took
1.17 s. And `lifts.json` by the command `--make-lifts` prints, which
`tests/test_bench_machine.py`'s `LiftsWorldTests` holds the world and the
command to: the later track's seventh group's world, the piston elevator
of rise 3 at `run`, the same rule at rise 8 at `tiled`, read at its rule's
arithmetic, and the 4x4 piston door at `run`, written through the
worksite `seeded-lifts`; no piston bolt, for the reason below. Its
vendoring run on 2026-12-10, the command `--make-lifts DIR` printed, run
as printed through the game lock, took one launch, the server 5.0 s and
6 s for the whole command, 3 boxes over the one region file it seeded and
54 steps after no puts, every block and sameness asked holding, and wrote
`fixtures/machines/seeded/lifts.json`, 317,722 bytes: 133 events and 20
reads of each of the 3 boxes, `first`, the eight legs of each lift, the
door shut and open, and `last`. A second run over a second world made the
same way, its `--vendor` sent to scratch, the server 4.9 s, wrote the
same bytes. Each making took 0.58 s. The
files name no game: once `probe_machines.py --all` has written a new game's
table, each is the old game's answer still and the classes that judge them
are red, and CLAUDE.md's "Verifying" section says how they are made again.
For 26.4 that was done on 2026-12-10, after the rerun above: each
`--make-*` mode run over `fixtures/v26_4/` and the `--seeded ... --vendor`
command it printed run as printed, one launch each, the server 4.7 to 5.9
s. Six came out byte for byte -- `slices.json`, `machines.json`,
`clocks.json`, `farms.json`, `flyers.json` and `memories.json` -- and the
other four differ only in the entity UUIDs a paste mints fresh:
`hopper_run.json` 5,588 bytes, `away.json` 3,063, `doors.json` 158,293 and
`passages.json` 243,658. The sizes and server times given above for each
file are its 26.3 vendoring's.

**Making the worlds** the seeded files are vendored from, so the suite's
world and the run's come from one function each. All nine build on the
world `_MODERN` names, `fixtures/v26_4_1/` since 2026-12-20 -- JeffWorld's
same four chunks again, as 26.4.1 re-saved them, their blocks
`fixtures/v26_4/`'s but for 137 cells of chunk (-13, 19), the owner's
building at x -207..-193, z 304..318 -- and `fixtures/v26_4/` from
2026-12-10 before it, the same four chunks as `fixtures/modern/` as 26.4
re-saved them, every block cell the same, so every site and its hash class
carried over; each copies its `level.dat` and `r.-1.0.mca`; `SeededTests`, `SeededAwayTests`, `SlicesWorldTests`,
`MachinesWorldTests`, `SeededMachinesTests`, `ClocksWorldTests`,
`SeededClocksTests`, `DoorsWorldTests`, `SeededDoorsTests`,
`FarmsWorldTests`, `SeededFarmsTests`, `FlyersWorldTests`,
`SeededFlyersTests` and, of the later track, `PassagesWorldTests`,
`SeededPassagesTests` and `MemoriesWorldTests` make their worlds through
the same functions. After a game update, once a
world the new game saved is vendored, point `_MODERN` (and the region file
name copied) at it -- never overwrite `fixtures/modern/`, the 26.3 codec
fixture the lower tier round-trips, nor `fixtures/v26_4/` or
`fixtures/v26_4_1/`, the 26.4 and 26.4.1 ones --
before making any of them: a world the old game saved is `static` once the
table names the new game, and every mode writes at `run`, so each refuses
until then.
`--make-seeded DIR` (`seeded_world(directory, *, away=False)`) makes a
padded copy of `fixtures/v26_4_1/` in a new directory -- one that is there
and holds anything is refused -- holding a HopperRun written by
`Builder.machine` at `run` and `examples/circuits.py`'s frame-and-cart
sample, and prints each box and the `--seeded` command that runs it, the
one `hopper_run.json` is vendored by. With `--away` it then stands the
sample's entities away from rest (`stand_away(save, boxes, dimension=None)`,
which edits what the save stores and saves nothing itself): each item frame
at its cell's center with its yaw turned a quarter, each minecart lifted
`AWAY_LIFT`, half a block, within its cell and off the ground -- refused
for a box holding no such entity, a cart whose cell above is not air, and
an entity that does not read typed once moved, since the run exists to test
the typed read -- and prints only the sample's box, its command the one
`away.json` is vendored by, which asks the game what it makes of a frame
stored off its face and a cart left in the air. `--make-slices DIR`
(`slices_world(directory)`) makes a padded copy of `fixtures/v26_4_1/` into
which a `LampSwitch`, a `HopperRun` and a `RetractableBridge` are each
written by `Builder.machine` at the default `proof=`, `finish()` run and
saved -- refused as the writer refuses where the shipped table does not
hold a slice at `run` -- and prints the `--seeded` command that works the
three in place: a put into the run's first hopper, the switch's lever
pulled and read at its measure, the bridge's lever pulled and read a tick
on, out three ticks on, pulled back and read three ticks on, each held by
`--expect`, `--holds` and `--same`, its ticks taken from the shipped
verdicts' measures, the one `slices.json` is vendored by: the one run that
puts the writer's own bytes for a moving machine through the game.
`--make-machines DIR` (`machines_world(directory)`) makes a padded copy of
`fixtures/v26_4_1/` into which the catalog's item sorter of three kinds and
its 2x2 piston door are each written by `Builder.machine` at the default
`proof=`, unturned, at `MACHINES_AT` -- interior sites, the sorter's of
hash class 2 and the door's of 13, three cells of air between their boxes
-- then `finish()` run and saved. It is refused as the writer refuses where
the shipped table does not hold either at `run` (the error naming the
family to vendor first), and so is a machine written at any level below
`run`, and anything `finish()` finds but what each machine is expected
to leave to the game, its nets not judged -- the sorter's items,
which a comparator's changing reading decides, and the door's switch,
whose pistons carry blocks the signal model does not follow. It prints each
box, the cells the run works by role (the sorter's lead, streams, filters,
gates, chests and overflow; the door's lever, doorway, pistons and the
leaves' homes) and the `--seeded` command that works the two in place, its
ticks the vendored measures of `fixtures/machines/sorters.json` and
`doors.json` (`machine_measures`): the sort feed put into the sorter's
lead slot by slot, as its scenario puts it (`sort_feed`); the door's lever
used and both boxes read `shut` at the door's `closed`, used again and read
`open` at its `opened`; a wait of the sorter's longest measure and its
scenario's rest wait, which waits out the sort; then every count the
scenario holds once the sort is done asked of the last read by `--holds`
-- each kind's feed in its chest, the strays in the overflow chest, each
filter at 41 and each gate at 1, the stream hoppers and the lead empty --
each doorway cell the leaf block and each piston extended at `shut`, each
doorway cell air and each leaf at home at `open`, and the door's box at
`open` as at `first` by `--same`; the one `machines.json` is vendored by.
It reads counts and states and no tick of the sort, so it says nothing of
the order the game ticks the sorter's hoppers in; the probe's runs of the
`sorters` family ask that only in the one order a structure ticks in.
Where the world is made but a family's fixture does not yet hold the
measure its command waits by, the world is left made and saved and the
command is not printed, exit 2.
`--make-clocks DIR` (`clocks_world(directory)`) makes a padded copy of
`fixtures/v26_4_1/` into which the catalog's switched lights of four lamps,
repeater clock at delays (4, 4), hopper clock of five items, night lights
of five lamps and daylight clock are each written by `Builder.machine` at
the default `proof=`, unturned, at `CLOCKS_AT` -- interior sites, each
inside one chunk, floating over the fixture's ground so every detector
stands under open sky, three cells of air or more between the boxes --
then `finish()` run and saved. It is refused as the writer refuses (a
machine the shipped table does not hold at `run`, the error naming the
family to vendor first, or a detector with no sky over it), and so is a
machine written at any level below `run`, one the writer names as
astride a chunk border, and anything `finish()` finds but what each
machine leaves to the game: a clock's net, through the loop the signal
model finds in it, and each daylight detector's power, which is the
sky's. It prints each box, the cells the run works by role (each lever
and lamp, the hopper clock's two hoppers, each detector, and the daylight
clock's repeater and observer) and the `--seeded` command that works the
five in place (`clocks_command`). Each levered machine is worked through
its own catalog scenario, the one the probe ran of its layout
(`case_scenario`, then `clock_steps`): its lever used, each `Expect` of one
tick a read taken at that tick and held by `--expect`, each `Unchanged` a
`--same` of the whole box, block entities and entities with it, and the
hopper clock's counts after its last use asked of the last read by
`--holds`; a turned machine, an `Expect` that waits, and a `Wake` after a
use or a wait are refused, since no seeded step gives them. Then `--then
time 18000`, 40 ticks, and the read `night` -- every night light lit, its
detector at 11, and every cell of the daylight clock as its `night()`
stand holds it -- and `--then time 6000`, 40 ticks, and the read `day`,
every lamp dark, both detectors at 0 and both boxes as at `first`; the one
`clocks.json` is vendored by. A daylight detector reads the sky only on a
game tick that is a multiple of 20, which the launch's game time places,
so the sky's machines are read two of those beats after each change of the
clock, never at a tick of their own. Where the world is made but its
command cannot be composed -- a scenario holding a step no seeded step
gives -- the world is left made and saved and the command is not printed,
exit 2.
`--make-doors DIR` (`doors_world(directory)`) makes a padded copy of
`fixtures/v26_4_1/` into which the catalog's iron hatch of width 1, its
hidden door, its 3x3 piston door and its combination lock at dial 0 and
key 0 are each written by `Builder.machine` at the default `proof=`,
unturned, at `DOORS_AT` -- floating over the fixture's ground, three cells
of air or more between the boxes, the two piston doors at interior sites,
classes 15 and 11, checked by `scenario.site_class` before anything is
written -- then `finish()` run and saved. It is refused as the writer
refuses, and so is a positional machine at a seamed site, naming the shifts
onto an interior one, a box that overlaps another or stands anywhere but in
air the copy stores, a machine written at any level below `run`, and
anything `finish()` finds but what each machine leaves to the game
(`DOORS_LEFT`): nothing of the hatch, which the static checks judge, each
piston door's net, the 3x3 door's pistons, which declare no stroke, and the
lock's two frame readers. The vendoring run's making left 24 such findings:
0, 2, 19 and 3. It prints each box, the cells the run works by role (the
hatch's lever and trapdoors; the hidden door's lever, sweep, pistons and
homes; the 3x3 door's lever, doorway, pistons, homes and the honey's home;
the lock's lamp, torch, readers and frames), each site and the `--seeded`
command that works the four in place (`doors_command`): each machine
through its own catalog scenario (`doors_steps`, through `clock_steps`), the
hatch read open in its lever's tick and shut in the tick of the second use,
each piston door read shut at its vendored `closed` and open at its
`opened` (`doors_measures`, from `entrances.json` and `doors3.json`), and
the lock's lamp and torch read lit 30 ticks on; then every box at `last`
as at `first`; the one `doors.json` is vendored by. The lock is read as it
is stored: its scenario's `Wake` is left out, and no seeded step makes a
comparator read a frame again, so the lamp would read lit with a wrong key
too -- that the lock reads its key is `locks.json`'s. Where the world is
made but its command cannot be composed, the world is left made and saved
and the command is not printed, exit 2.
`--make-farms DIR` (`farms_world(directory)`) makes a padded copy of
`fixtures/v26_4_1/` into which the catalog's smelter array of three units,
its cane farm of three columns and its pumpkin farm of one unit are each
written by `Builder.machine` at the default `proof=`, unturned, at
`FARMS_AT` -- floating over the fixture's ground, three cells of air or
more between the boxes, the two farms at interior sites, classes 12 and 3,
checked by `scenario.site_class` before anything is written -- then
`finish()` run and saved. It is refused as the writer refuses, and so is a
farm at a seamed site, a box that overlaps another or stands anywhere but
in air the copy stores, a machine written at any level below `run`, and
anything `finish()` finds but what each machine leaves to the game
(`FARMS_LEFT`): nothing of the smelter array, and each farm's net, which
an observer's pulse carries, and its pistons, which declare no stroke. It
prints each box, the cells the run works by role and each site, and the
`--seeded` command that feeds and grows the three in place
(`farms_command`, `farms_steps`): the smelter array fed at its hoppers as
its scenario feeds it, its chest read holding one ingot at its vendored
`first` and nine at its `all`, and at the last read three of each ingot,
every hopper and furnace empty and every furnace unlit; the cane grown by
`--then grow` for its scenario's ticks, read three high at its vendored
`grown`, then cut with its canes in the chest at the end of its scenario's
window, twice, nothing replanted between; and the pumpkin's stem and
farmland grown until the stem holds its attached stem, then read cut, the
fruit's cell air, the farmland moist and the pumpkin in the chest -- the
one `farms.json` is vendored by (`farms_measures` reads the measures off
the new `smelters.json` and `canes.json`). When a stem fruits and where
each cane's item goes are the level's random, so each harvest is read at
the end of its scenario's window, never at a tick of its own. Where the
world is made but its command cannot be composed, the world is left made
and saved and the command is not printed, exit 2.
`--make-flyers DIR` (`flyers_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded wider than the others (`FLYERS_PADDING`, so the
display stands 16 blocks inside the chunks the copy stores), opens a
worksite over it (`FLYERS_WORKSITE`, `seeded-flyers`), and through that
worksite's `site.builder()` writes the catalog's level flying machine of
distance 3 in slime, its upright one of distance 3 in honey, resting low,
and its seven-segment display on stone, each by `Builder.machine` at the
default `proof=`, unturned, at `FLYERS_AT` -- floating over the fixture's
ground, three cells of air or more between the boxes, each flyer inside
one chunk so its flight crosses no chunk border, all three at interior
sites, both flyers' class 4 and the display's 9, checked by
`scenario.site_class` before anything is written -- the flyers with
`allow_destruction=True`, since the writer refuses a flyer without it or
from a Builder no worksite made; then `finish()`, the save, and the
worksite accepted. Its snapshot stays under `worksites/`, which the seeded
run does not seed: `seed_files` names region, entity and POI files alone.
It is refused as the writer refuses, and so is a machine at a seamed site,
a box that overlaps another or stands anywhere but in air the copy
stores, a machine written at any level below `run`, and anything
`finish()` finds but what each machine leaves to the game (`FLYERS_LEFT`):
each flyer's saying it declares no net, an observer's pulse being what
carries its signal, and nothing of the display. The vendoring run's making
left those two findings. It prints each box, the cells the run works by
role (a flyer's launch and recall levers, its engine's eight cells at rest
and at its far dock; the display's four levers and seven lamps), each site
and the `--seeded` command that works the three in place
(`flyers_command`, `flyers_steps`): each flyer's own `trip`, its launch
lever used and the engine read whole at its far dock at its vendored
`out` measure, every rest cell air, its recall lever used -- the upright
one's where it hangs, which has no stand -- and the engine read at rest at
its `back` measure, twice, its box at the end as at `first`; and the
display set to each code of `DISPLAY_CODES` in turn -- 1, 3, 2, 6, 7, 5, 4
and 12 of its Gray path, every lever thrown on once, then 8 and 0 --
(`display_scenario`), its seven lamps read `SETTLE` ticks after each lever,
and its box back at 0 as at `first`: the one `flyers.json` is vendored by
(`flyers_measures` reads each leg off the new `flyers.json`). Where the
world is made but its command cannot be composed, the world is left made
and saved and the command is not printed, exit 2.
`--make-passages DIR` (`passages_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks and writes, by
`Builder.machine` at the default `proof=`, unturned, at `PASSAGES_AT`, the
later track's fifth group's Jeb door, vault door, painting door and book
key's door, and a book key lamp whose dial stands at a wrong page; the
three holding dust or pistons at interior sites -- the Jeb door's class 7,
the vault door's 6 and the book key door's 9 -- checked by
`scenario.site_class` before anything is written, the painting door and
the lamp at any site; then `finish()` and the save. It is refused as the
writer refuses, as `--make-doors` is, and for anything `finish()` finds
but what each machine leaves to the game (`PASSAGES_LEFT`): the vendoring
run's making left 20 findings not judged, 8 of the Jeb door's, 8 of the
vault door's and 4 of the book key door's. It prints each box, the cells
the run works, each site and the `--seeded` command that works them in
place (`passages_command`, `passages_steps`): the Jeb door's near button
pressed by `--then press` and the door read shut, its far one pressed and
the door read open and its box as at `first`; the vault door's lever used
and the door read at its vendored `inner_shut`, `outer_shut` and `closed`,
used again and read at its `outer_open` and `inner_open`; the painting
door left 300 ticks and read with its four paintings as at `first`; the
book key's door read open at rest and the lamp read dark, each box as at
`first`; and every box at `last` as at `first`. `--then press X Y Z` is a
button the world stores at that cell, unpressed, pressed and let go:
protocol 1 presses no button at an absolute cell, so the run stands a
lever, off, in the button's place, pulls it on, pulls it off after the
button's hold -- 20 ticks for a stone or polished blackstone button, 30
for a wooden one (`BUTTON_HOLDS`, `ButtonBlock.ticksToStayPressed`) -- and
puts the button back (`press_steps`), which gives the cells round it what
a press and its release give them, and refuses a press whose cell an
observer watches (`press_watchers`), since the cell then changes four
times where a press changes it twice. The book key's two reads ask only
that the game keeps what was stored: no seeded step makes a comparator
read a lectern again, so the lamp would read dark at the right page too,
and that it refuses a wrong page rests on `bookkeys.json`. A development
run of the command on 2026-12-09 took one launch, the server 4.5 s and
4.91 s for the whole command, every count, block and sameness asked
holding. The vendoring run, the command `--make-passages DIR` printed,
run as printed through the game lock that day, took one launch, the
server 4.7 s and 5.16 s for the whole command, 5 boxes over the 2 region
files it seeded and 22 steps after no puts, every count, block and
sameness asked holding; it wrote `fixtures/machines/seeded/passages.json`,
243,634 bytes: 81 events and 12 reads of each of the 5 boxes, `first`,
`jeb_1`, `jeb_2`, `vault_1` to `vault_5`, `painting_1`, `book_1`,
`lamp_1` and `last`, against the 250 KB the group's design estimated
(`SeededPassagesTests`). The making took 0.61 s each time.
`--make-memories DIR` (`memories_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks round each machine
(`MEMORIES_PADDING`) and writes, by `Builder.machine` at the default
`proof=`, unturned, at `MEMORIES_AT`, the later track's sixth group's
flip-flop with its lamp, a latch row of three, the RAM and the
calculator, each at `run`: the RAM and the calculator, which hold dust, at
interior sites -- the RAM's class 8 and the calculator's 0 -- checked by
`scenario.site_class` before anything is written, the flip-flop and the
row at any site; then `finish()` and the save. It is refused as the writer
refuses, as `--make-passages` is, and for anything `finish()` finds but
what each machine leaves to the game (`MEMORIES_LEFT`): the vendoring
run's making left 27 findings not judged, the nets a button sources and
the buttons, 3 of the flip-flop's, 18 of the row's, 6 of the RAM's and
none of the calculator's. It prints each box, the cells the run works,
each site and the `--seeded` command that works them in place
(`memories_command`, `memories_steps`): the flip-flop's button pressed by
`--then press` and its bulb and lamp read on 5 ticks after the button lets
go, pressed again and read off, its box as at `first`; each latch's set
pressed in turn and every lamp read, then each reset, its box as at
`first`; the RAM written at addresses 0 and 3 with 0101 and 1100, each read
before its write and after, the data moved to 1001 and both read back, 0
written at both and the address returned, each read its rule's `SETTLE`,
24 ticks, after a lever or `WRITE`, 40, after the button; and the
calculator set to 7 + 9 and to 15 + 15 and back to 0 + 0, each lever that
differs moved alone, its five lamps read its rule's `SETTLE`, 66 ticks,
after each; and every box at `last` as at `first`. `--box-ends X0 Y0 Z0 X1
Y1 Z1` is new with it: a box the run reads whole only at `first` and
`last` (`read_boxes`), which the RAM's and the calculator's are, each read
between asking only the row round its lamps, given as a `--box`; it goes
with `--seeded`, and an expect, a count or a sameness between `first` and
`last` of a cell only an end box holds is refused, since no read there
takes it. A development run of the command on 2026-12-09 and its vendoring
run, the command `--make-memories DIR` printed, run as printed through the
game lock that night, each took one launch, the server 5.0 s and 5.44 s
for the whole command, 6 boxes, 2 of them read only first and last, over
the one region file it seeded and 119 steps after no puts, every count,
block and sameness asked holding; the second wrote
`fixtures/machines/seeded/memories.json`, 314,507 bytes: 245 events and 37
reads, `first`, `flip_1` and `flip_2`, `latch_1` to `latch_6`, `ram_1` to
`ram_11`, `calc_1` to `calc_16` and `last`, against the about 1 MB the
group's design estimated (`MemoriesWorldTests`, `BoxEndsTests`, and
`tests/test_group6_runs.py`'s `SeededTests`). The making took 1.14 s and
1.17 s.
`--make-lifts DIR` (`lifts_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the memories' world
is (`LIFTS_PADDING`), opens the worksite `seeded-lifts` over it
(`LIFTS_WORKSITE`), and through that worksite's `site.builder()` writes,
by `Builder.machine` at the default `proof=`, unturned, at `LIFTS_AT`, the
later track's seventh group's piston elevator of rise 3 at `run`, the same
rule at rise 8 at `tiled`, on its tiling's verdicts, and the 4x4 piston
door at `run`, each in air at an interior site -- the lift of rise 3's
class 7, the lift of rise 8's 3 and the door's 6 -- checked by
`scenario.site_class` before anything is written, the lifts with
`allow_destruction=True`, since a lift declares flights and the writer
refuses one from a Builder no worksite made; then `finish()`, the save and
the worksite accepted. Its snapshot sits under `worksites/`, which a
seeded run does not seed. It is refused as the writer refuses, and for
anything `finish()` finds but what each machine leaves to the game
(`LIFTS_LEFT`): a development making on 2026-12-10 left 49 findings not
judged, each lift's buttons and its nets, which an observer's pulse
carries (5 a lift), and the door's net and its pistons (39). **The piston
bolt is not seeded** (`LIFTS_NO_BOLT`): its cart leaves the cell it stands
in and gives up its item, and a seeded run holds every entity a box
stores to its cell and its contents at `first` and at `last`
(`seeded_faults`), which a cart that has moved and been emptied fails
however the run goes; the bolt's run is `fixtures/machines/bolts.json`'s.
It prints each box, the cells the run works, each site and the `--seeded`
command that works them in place (`lifts_command`, `lifts_steps`): each
lift through its rule's `trip` with no rider, every one of its four
buttons pressed by `--then press` -- sent up, sent down, called where it
stands, up again, called where it stands, called down, up and down -- the
engine and the deck read whole at the floor each leg leaves them at, and
air where they were, at each leg's measure: the vendored records' for the
lift of rise 3 (`go_up` 36, `go_down` 38 ticks), and for the lift of rise
8, which no record holds, its rule's `arithmetic()` (`go_up` 86,
`go_down` 88), so the seeded run is what holds that arithmetic in the
game at rise 8; then the door's lever used and the door read shut at its
vendored `closed`, 15 ticks, and open at its `opened`, 16; and every box
at `last` as at `first`. No observer watches any of the lifts' buttons,
each of which powers the block it hangs on, so a press's stand-in lever is
exact for them (`press_steps`). A development run of the command on
2026-12-10, its `--vendor` left off, took one launch, the server 5.0 s,
3 boxes over the one region file it seeded and 54 steps after no puts,
every block and sameness asked holding (`LiftsWorldTests`);
`fixtures/machines/seeded/lifts.json` was written by the same command
with `--vendor` that night, 317,722 bytes, and a second run over a second
world gave it byte for byte (`tests/test_group7_runs.py`'s
`SeededTests`).
`--make-shows DIR` (`shows_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the lifts' world is
(`SHOWS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned, at `SHOWS_AT`, the later track's eighth group's note
sequencer playing its sample tune, its firework show of the sample show
and its bamboo farm of three units, each at `run` -- the farm, which holds
dust and pistons, at an interior site, class 7, its origin checked by
`scenario.site_class` before anything is written -- in air and apart,
nothing over the show; then `finish()` and the save. It is refused as the
writer refuses, and for anything `finish()` finds but what each machine
leaves to the game (`SHOWS_LEFT`): a development making on 2026-12-11
left 3 findings not judged, the farm's net, which holds more than one of
its pistons. It prints each box, the cells the run works, each site and
the `--seeded` command that works them in place (`shows_command`,
`shows_steps`): the sequencer's lever pulled and every note block read
powered at its vendored `beat_7`, 60 ticks, then pushed back and every
note block read unpowered at `off_7`, 60; the show's lever pulled and
pushed back twice, every dispenser read triggered after its last volley
(`shot_4` 46 ticks) and no longer triggered at `off_4`, 42, each holding
15 rockets at the first read and 14 at `last`; the farm grown by `--then grow` over
every column's base and cut cell, read with every cut cell bamboo, cut by
its lever and read with every piston extended at `cut_<r>`, 3 ticks, the
lever pushed back and every cut cell read air at `back_<r>`, 3, and its
chest read with three pieces and every hopper empty at the end of the
scenario's window -- twice, six pieces at `last`; and the sequencer's box
at `last` as at `first`. No new `--then` verb. No read of the show stores
a rocket in the air, each a hold after its volley. The farm's reads at
`cut_<r>` and `back_<r>` (`farm_2`, `farm_3`, `farm_6` and `farm_7`) do
store the harvest's pieces falling to the hoppers, which no step judges,
so `shows.json` differs from run to run in the farm's four entity reads
alone, their positions, motion and UUIDs the level's random. Two
development runs of the command on 2026-12-11, each over a world made
afresh, their `--vendor` sent to scratch, each took one launch, the
server 5.5 s and 6.1 s, 3 boxes over the one region file it seeded and 41
steps after no puts, every count, block and sameness asked holding, and
their two records differed in those four reads and nothing else.
`tests/test_bench_machine.py`'s `ShowsWorldTests` holds the world and the
command. `fixtures/machines/seeded/shows.json` is written by
the same command with `--vendor fixtures/machines/seeded/shows.json`
(`SHOWS_VENDOR`), which it was on 2026-12-11: the making 0.64 s, then one
launch, the server 5.4 s and 6.10 s for the whole command, 3 boxes over
the one region file it seeded, 41 steps after no puts and a wait of 20
ticks, its 80 `--expect`s and every count and sameness asked holding,
180,396 bytes (`tests/test_group8_runs.py`'s `SeededTests`).
`--make-harvests DIR` (`harvests_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the shows' world is
(`HARVESTS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned, at `HARVESTS_AT`, the later track's ninth group's
dropper elevator of 2 units at `run`, the same rule at 5 units at
`tiled`, on its tiling's verdicts, its piston harvester of 3 plants at
`run` and the same rule at 6 plants at `tiled`, each in air at an
interior site -- classes 1, 5, 4 and 3 -- checked by
`scenario.site_class` before anything is written; then `finish()` and the
save. It is refused as the writer refuses, and for anything `finish()`
finds but what each machine leaves to the game (`HARVESTS_LEFT`): a
development making on 2026-12-14 left 34 findings not judged, a lift's
nets, through its clock's loop and through droppers (8 and 17), and a
row's net, which holds more than one of its pistons (3 and 6). It prints
each box, the cells the run works, each site and the `--seeded` command
that works them in place (`harvests_command`, `harvests_steps`): each
lift fed 16 iron ingots at its bottom dropper (`--put`), its lever pulled
and its chest read holding 15 a tick before its rule's `arithmetic()`
says the sixteenth arrives and 16 at that tick -- 235 and 236 ticks at 2
units, 307 and 308 at 5, which no record holds, so the seeded run is what
holds the arithmetic at a tiled height to the tick -- both reads moved by
`HARVESTS_OFFSET`, 0, then its lever pushed back and, once its
scenario's `stopped` window is past, every dropper read untriggered and
empty and its clock's box as at `first`; and each row, written ripe, cut
by its lever and read with every piston extended at `cut_2`, 3 ticks,
the lever pushed back and every plant cell read air at `back_2`, 3, and,
once its scenario's wait for a ripe harvest is past, 180 ticks at 3
plants and 300 at 6, its chest read holding `2 n` to `4 n` wart, 6 to 12
and 12 to 24, and every hopper empty. A lift is three boxes, as the
memories' world gives its large machines theirs: its whole box read only
at `first` and `last` (`--box-ends`), and its clock's cells and its
column, the droppers and the chest, each a `--box`, since `--same` takes
only a `--box` box between. No row is replanted: a seeded run places no
block at a cell, and replanting is the bench's scenario's.
`--holds-between NAME X Y Z ITEM LOW HIGH` is new with it: a container's
count in the read `NAME` held to `LOW` to `HIGH`, both counted, `ITEM`
`any` for every item, read off the same stored block entity as
`--holds-at`'s one count, in Python, the driver asked nothing new --
since how many wart a ripe plant drops, 2 to 4, is chance. It goes with
`--seeded`, and is refused naming a read the run does not take, a cell
that lies in no box, an item the game lacks, a count that is no whole
number, or a range whose low count is below 0 or above its high one.
How many wart a ripe row drops is chance by the game's loot table, so
the counts are held to a range, though no run has yet shown them move
(below). A development
run of the command on 2026-12-14, its `--vendor` sent to scratch, took
one launch, the server 6.0 s, 8 boxes, 2 of them read only first and
last, over the one region file it seeded, 2 puts and 32 steps after
them and a wait of 20 ticks, every count, block and sameness asked
holding, both lifts' chests among them at `HARVESTS_OFFSET` 0, and wrote
195,226 bytes: 115 events and 14 reads, `first`, `lift2_1` to
`lift2_3`, `lift5_1` to `lift5_3`, `row3_1` to `row3_3`, `row6_1` to
`row6_3` and `last`. `tests/test_bench_machine.py`'s
`HarvestsWorldTests` holds the world and the command.
`fixtures/machines/seeded/harvests.json` is written by the same command
with `--vendor fixtures/machines/seeded/harvests.json` (`HARVESTS_VENDOR`),
as it was on 2026-12-14 over a world made afresh: one launch, the server
5.2 s and 5.72 s for the whole command, the same 8 boxes and 32 steps,
every count, block and sameness asked holding, 195,226 bytes, byte for
byte what the development run above and a second development run, the
server 5.3 s and its making 0.66 s, wrote -- the rows' chests holding 11 of 3 plants and 14 of 6
in all three, and no entity read in any, which the wart's loot drawn from
a named random sequence in a world made from one fixture would explain,
though nobody has traced it in the bytecode; the rows are held to a range
all the same (`tests/test_group9_runs.py`'s `SeededHarvestsTests`).
Three options ask where an entity stands, new with the later track's tenth
group, each judged in Python off the entity reads every seeded run takes
already (protocol 1's `entities_abs`, at every read of every box), so the
driver is asked nothing new. `--entity-at NAME X Y Z TYPE [resting]
[PATH=VALUE ...]` holds that the read `NAME` has exactly one entity of
`TYPE` whose `Pos` lies in the cell, wherever in the cell it stands: a
cart at rest stands anywhere in its stop's cell, short of its end block
or a hair off its center, and is still in its stop, so the cell is asked
and never an offset. `resting` is the driver's own rule
(`RESTING_MOTION`, `Bench.java`'s `resting`): the entity's *horizontal*
motion squared under 1e-8, never a `Motion` of zero, since a standing
mob's `Motion` carries the fall the game gives it every tick. Each
`PATH=VALUE` holds the value at a dotted path of the entity's saved text,
`VillagerData.profession=minecraft:librarian` among them, matched as the
driver matches a leaf. Found, in words: a cell in no box the read takes,
or in a box read only at `first` and `last`; none there or more than one;
one whose text does not read, or that the game would not save; one
moving; one whose path holds nothing or another value. A read the run
does not take, fewer than five words, a word after `TYPE` that is neither
`resting` nor a `PATH=VALUE`, `resting` or a path named twice, and an
entity type the game does not save are refused before anything runs.
`--mover TYPE X Y Z X Y Z` lets the entity the world stores in the first
cell be found, in the last read, in the second, its `Occupant.read` equal
to what was stored, a cart's place in its cell being play already;
without it every stored entity stands in its own cell at `first` and
`last`, the rule that kept the piston bolt out of a seeded run
(`LIFTS_NO_BOLT`). A mover asked to stay in its own cell and a cell named
by two movers are faults. `--same-blocks NAME NAME X0 Y0 Z0 X1 Y1 Z1` is
`--same` over the box's states and block entities alone, its entities
left to the first and last reads' rule, `--entity-at` and `--mover`. The
stalls' command asks `--same-blocks` and not `--same` because a cart that
goes out and comes home does not come home to the hundredth: in the
development run below the station of 3's cart, stored at x -498.5, rested
home again at x -498.51, in its stop's cell and at rest, so `--same` would
fault a station that worked.
`--make-stalls DIR` (`stalls_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the harvests' world
is (`STALLS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned, in air and apart (`STALLS_AT`), the later track's tenth
group's cart station of 3 units at `run`, the same rule at 6 units at
`tiled`, the trading hall of the twelve professions at `run` and a
librarian row of 5 at `tiled`, its carts at home and its villagers
unemployed; none holds dust or a piston, so any site is covered. Then
`finish()` and the save. It is refused as the writer refuses, and for
anything `finish()` finds but what each machine leaves to the game
(`STALLS_LEFT`): a development making on 2026-12-15 left 25 findings not
judged, a station's nets, which a button starts, its buttons and its
boosters' blocks of redstone (9 at 3 units and 12 at 6), and a hall's
undeclared nets and the twelve's composter and cauldron (3 in the twelve
and 1 in the row). It prints each box, the
cells the run works, each site and the `--seeded` command that works them
in place (`stalls_command`, `stalls_steps`, `stalls_measures`): the
halls' scenario's 400 ticks and every stall read holding exactly one
villager of its stall's profession (`--entity-at` with
`VillagerData.profession`), then 600 more and the same; the station of
3's home button pressed (`--then press`, a lever stood in its place for
the button's 20 ticks), its cart read resting in its away stop's cell its
bound after the press -- 142 ticks, the record's and the rule's, so a
wait of 122 after the hold -- then its away button pressed and its cart
read resting at home; the station of 6's home button pressed, its cart
read resting at away its rule's bound, 232, after the press, and left
there (`--mover`, and `--entity-at last`); and every box's blocks the
same at `last` as at `first` (`--same-blocks`). A development run of the
command on 2026-12-15, its `--vendor` sent to scratch, took one launch,
the server 5.4 s, 4 boxes over the 2 region files it seeded, 13 steps
after no puts and a wait of 20 ticks, every count, block and sameness
asked holding and every entity asked where it stands, and wrote 223,013
bytes: 49 events and 7 reads of each box, `first`, `halls_1`, `halls_2`,
`st3_away`, `st3_home`, `st6_away` and `last`.
`fixtures/machines/seeded/stalls.json` was written by the same command
with `--vendor fixtures/machines/seeded/stalls.json` (`STALLS_VENDOR`)
that day, over a world made afresh in 0.46 s, the four machines at
interior classes 9, 15, 6 and 4 and `finish()` leaving 25 findings not
judged (9, 12, 3 and 1): one launch through the game lock, the server
5.3 s and 6.16 s for the whole command, the same boxes, steps and holds,
226,183 bytes, 49 events and the same 7 reads -- other bytes than the
development run's in its entity reads alone, a villager's and a cart's
motion and place in its cell and every UUID a making mints being the
world's own. `tests/test_bench_machine.py`'s `EntityAskTests` and
`EntityAskArgumentTests` hold the three options against canned entity
reads, and its `StallsWorldTests` the world and its command;
`tests/test_group10_runs.py`'s `SeededStallsTests` judges the vendored
file again over the world `stalls_world` makes now.
`--make-cargo DIR` (`cargo_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the stalls' world is
(`CARGO_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned and apart (`CARGO_AT`), the later track's eleventh
group's unload station of 3 units at `run` and of 6 at `tiled`, and its
storage hall of the sample's three kinds at `run` and of five kinds --
those, `stock.STRAY_ELSE` and `stock.COUNTER`, whose bays the fixed load
leaves empty -- at `tiled`, each hall at an interior class, each cart
loaded at home. **No bomber** (`CARGO_NO_BOMBER`, which the making
prints): protocol 1 has no fuse guard, so a seeded charge would have to
stand in its shell, and no Builder writes a shelled circuit; the bomber's
runs are `bombers.json`'s and the seamed-site route's. Then `finish()`
and the save, refused as the writer refuses and for anything `finish()`
finds but what each machine leaves to the game (`CARGO_LEFT`). It prints
each box, each site and the `--seeded` command that works them in place
(`cargo_command`, `cargo_steps`): each home button pressed by `--then
press`, and each machine read its rule's `bound()` after the press, a
wait after the button's 20-tick hold of 317 and 541 for the stations and
360 and 374 for the halls: every chest, filter, gate and stop's hopper counted
(`--holds-at`), each U dark, each far stop's rail unpowered and each
stop's hopper enabled (`--expect`), each cart resting at home
(`--entity-at ... resting`), and each cart, at `last`, empty
(`--emptied`). No sameness is asked of a box whose chests fill.
**`--emptied TYPE X Y Z`** names a container cart that comes home
emptied, judged in Python off the entity reads every seeded run takes,
the driver asked nothing new: the entity of `TYPE` -- `minecraft:chest_minecart`
or `minecraft:hopper_minecart`, any other refused -- that the world stores
in that cell is held at `first` as every stored entity is, and at `last`
by its kind and its place, its own cell or the one `--mover` names,
holding nothing; every other stored entity keeps the standing rule, under
which a cart that has unloaded fails however well its machine works. A
cell in no box, a cell the world stores none of that type in or more than
one, a cell named twice and a cart stored empty already are refused
before anything is seeded. `fixtures/machines/seeded/cargo.json` was
written by that command with `--vendor fixtures/machines/seeded/cargo.json`
on 2026-12-20, over a world made in 0.68 s whose `finish()` left 55
findings not judged: one launch through the game lock, the server 5.2 s
and 5.79 s for the whole command, 4 boxes over the 2 region files it
seeded, 12 steps after no puts and a wait of 20 ticks, every count, block
and entity asked holding and every cart home empty, 262,318 bytes, 49
events and 6 reads of each box. `tests/test_bench_machine.py`'s
`CargoWorldTests` and the tests of `--emptied` hold the world, its command
and the option against canned entity reads; `tests/test_group11_runs.py`'s
`SeededCargoTests` judges the vendored file again over the world
`cargo_world` makes now.
`--make-streams DIR` (`streams_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the cargo world is
(`STREAMS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned and apart (`STREAMS_AT`), the later track's twelfth
group's item stream of 3 units at `run` and of 5 at `tiled`, and its
bubble lift of rise 3 at `run` and of rise 8 at `tiled`, every flow the
captured table's and every chest and hopper empty, each machine's walk
left out -- the walk to a stream's inlet, which is fed from above, and to
a lift's chest, which serves the floor over it, is the hand test's. Then
`finish()` and the save, refused as the writer refuses -- a machine
written at another level than `STREAMS_LEVELS` names refused naming the
family to vendor -- and for anything `finish()` finds, a finding left not
judged among it. It prints each box, the cell each machine is fed at, its
hopper and chest, its cells of water and bubble column, its site and its
ticks, and the `--seeded` command that works them in place
(`streams_command`, `streams_steps`, `streams_measures`): each machine fed
`STREAMS_FED`, 16, iron ingots (`STREAMS_ITEM`) by `--then drop` -- a
stream at its inlet's flow cell, the top row's first flow, and a lift in
its foot cell -- and read its wait after the drop, a stream's `bound()`
(`20 n + 20`) or a lift's `STREAMS_LIFT_FIRST`, 60, and a hopper's beat
of 8 ticks for each item: the chest holding all 16 and the hopper empty
(`--holds-at`), and every cell of water and of bubble column the state the
world stores there (`--expect`). No sameness is asked of a box whose chest
fills, and the last entity read, which finds every item left lying in a
box, says that none rode short. Its `--vendor` is
`fixtures/machines/seeded/streams.json`. `tests/test_group12_seeded.py`
holds `--then drop`, the two drop faults, the world and its command
against canned events, with no game; `tests/test_bench_machine.py`'s
`StreamsUuidTests` holds the mask the vendored record is judged through,
since each drop mints its item's UUID. `fixtures/machines/seeded/streams.json`
was written by the command `--make-streams DIR` printed, run as printed with
`--vendor fixtures/machines/seeded/streams.json` on 2026-12-20, over a
world made in 0.60 s whose `finish()` found nothing: one launch through the
game lock, the server 7.1 s and 7.88 s for the whole command, 4 boxes over
the one region file it seeded, 12 steps after no puts, the stream of 3 at
hash class 7 fed at its inlet's flow and read 208 ticks later, the stream
of 5 at class 15 read 248 later, and each lift, of rise 3 at class 8 and
of rise 8 at class 7, read 188 later, each chest holding its 16 and each
hopper empty, every cell of water and of bubble column as stored, 93,757
bytes, 37 events -- 4 `force_abs`, 4 `await_ticking`, 1 `player_abs`, 4
`spawn_abs` and 24 `entities_abs` -- and 24 snapshots, `first`,
`stream3_fed`, `stream5_fed`, `lift3_fed`, `lift8_fed` and `last` over the
4 boxes. Two development runs before it, over worlds made afresh, held the
same, their servers 8.0 s and 6.3 s; no two runs write the same bytes,
since each drop mints a new UUID.
`--make-floods DIR` (`floods_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the streams' world
is (`FLOODS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, unturned and apart (`FLOODS_AT`), the later track's thirteenth
group's water harvest field in wheat at `run`, at an interior hash class
-- asked of `scenario.site_class` before anything is written -- under open
sky, and its bubble elevator of rise 3 at `run` and of rise 8 at `tiled`,
each machine's walk left out. Then `finish()` and the save, refused as the
writer refuses -- a machine written at another level than `FLOODS_LEVELS`
names refused naming the family to vendor -- and for anything `finish()`
finds. It prints each box, the field's lever, its uses and waits and its
chest, each elevator's spawn cells, the cells each rider is read in and
its bound, and the `--seeded` command that works them in place
(`floods_command`, `floods_steps`, `floods_measures`): the field's lever
used `FLOODS_USES`, four, times, as its scenario `harvest` uses it,
waiting after each what that scenario waits or allows, 800, 10, 600 and
3,200 ticks (`field_plan`, which refuses, naming the step, any step after
the lever's first use whose window is not counted from the stimulus), and
its chest read holding 64 wheat (`--holds-at`) and 64 to 256 seeds
(`--holds-between`), each dispenser one water bucket and each hopper
nothing (`--holds-at`), and every crop cell of the bed air and every
farmland cell `moisture` 7 (`--expect`); each elevator ridden by a rider
of `stock.RIDER`, `FLOODS_RIDER_NBT` `{Invulnerable:1b}`, spawned with no
free will at the foot of its up shaft and read its rule's `bound()` on
resting under the ceiling, then taken away, and another spawned at the
top of its down shaft, read on the magma block and taken away -- the lift
of rise 8 stands where no record holds it, so its two reads are what hold
its rule's bound in the game -- and `--same-blocks` over each elevator's
box at `first` and `last`. It asks through three options new with it,
judged in Python off the events and the entity reads every seeded run
takes, the driver asked nothing new, `spawn_abs`, which takes
`free_will`, and `discard_abs` being protocol 1's since harness H1:
**`--then spawn X Y Z TYPE [NBT] [no-free-will]`**, one entity of `TYPE`
made from `NBT` at the floor center of the cell, which lies in a `--box`,
with no free will where `no-free-will` is said (`spawn_step`), as a
scenario's `Spawn` makes one; **`--then discard TYPE X0 Y0 Z0 X1 Y1
Z1`**, every entity of `TYPE` whose box meets the box, which lies inside
one `--box`, taken out of the level (`discard_step`); and
**`--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1`**, exactly one entity of
`TYPE` whose `Pos` lies in the box at the read `NAME`, wherever in it --
a rider resting somewhere in two cells -- which goes with `--seeded`
alone. A spawn that made other than its one entity of its type, or with
another free will than it was asked with, and a discard that took none of
its type away, are faults, and so is each that left no event, unless the
driver stopped on an error first, which says why. An entity spawned and
taken away between the first read and the last stands in neither, which
is what lets the standing rule -- every stored entity in its own cell at
`first` and `last`, and none extra -- hold over a run that rides one. A
spawn at a cell in no box, a discard over a box inside no one `--box` and
an `--entity-in` over a box inside no one box its read takes are refused
before anything is seeded. Its `--vendor` is
`fixtures/machines/seeded/floods.json`. `tests/test_group13_seeded.py`
holds the three options, their faults, the world and its command against
canned events, with no game; `tests/test_group13_runs.py`'s
`SeededFloodsTests` judges the vendored file again, each box at every read
as at `first` but for the field's 64 crop cells, air after its harvest.
`fixtures/machines/seeded/floods.json` was written by the command
`--make-floods DIR` printed, run as printed with `--vendor
fixtures/machines/seeded/floods.json` on 2026-12-22, over a world made in
0.54 s whose `finish()` found nothing and left nothing not judged, the
field at hash class 12 and each elevator at any site alike: one launch
through the game lock, the server 5.4 s and 5.99 s for the whole command,
3 boxes over the one region file it seeded, 25 steps after no puts and a
wait of 20 ticks, every count, block and sameness asked holding and every
entity asked where it stands -- the chest 64 wheat and 172 seeds, the
eight hoppers empty, each dispenser one water bucket -- 84,092 bytes, 40
events and 21 snapshots, `first`, `field_harvested`, `lift3_risen`,
`lift3_sunk`, `lift8_risen`, `lift8_sunk` and `last` over the 3 boxes.
`--make-herds DIR` (`herds_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded with finished air chunks as the floods' world
is (`HERDS_PADDING`), and writes, by `Builder.machine` at the default
`proof=`, in air and apart (`HERDS_AT`), the later track's fourteenth
group's three catalog samples and no animal: the chicken cooker and the
shear station at `run, staged`, at interior hash classes asked before
anything is written, and the cramming pen at `run`. The command it prints
(`herds_command`, `herds_steps`, `herds_measures`) feeds the cooker
`HERDS_FED`, 3, iron ingots at its hen hopper and counts them in its
chest, spawns a chick of age `HERDS_CHICK_AGE`, -400, with no free will
in its flow, reads it on the slab (`--entity-in`) and its cooked chicken
in the chest, spawns `HERDS_COWS`, 25, cows in the pen and counts 24 of
them (`--entities-in`) and 1 to 3 beef (`--holds-between`), and spawns a
sheep in the shear station, places its turf dirt (`--then place`), as a
sheep's bite leaves it, reads it shorn, places the turf grass again and
counts 1 to 3 wool; no egg is put or thrown, since a hatchling would stand
in the last read by chance. It asks through two options new with it,
judged in Python off the events and the entity reads every seeded run
takes, the driver asked nothing new, `place_abs` being protocol 1's since
phase 0 and the step a press stands its lever in by:
**`--then place X Y Z STATE`**, the state written at the cell with a full
update, as a scenario's `Place` writes one (`place_step`) -- a fault where
it left no event, unless the driver stopped on an error first, and where
the game holds another block there after it or a property the state names
at another value. A state that does not parse, or that the game does not
have, is a parser error, in `check_state`'s words, and so are a TNT
(`scenario.EXPLOSIVES`' blocks), which a signal beside it primes as it is
placed and protocol 1, with no fuse guard, would let burst, and a block
that keeps a block entity, which the driver's write makes empty -- but for
a `minecraft:beehive` where the world already stores one: the game keeps
a block entity through a change of its block's state alone, so the hive
keeps what it holds and only its state moves, its `honey_level` as a bee
coming home moves it. A place
at a cell in no `--box`, or at a press's cell, is refused before anything
is seeded, and so is a beehive's (`placed_hives`) where the world stores
another block, a bee nest among them, or nothing that can be read, or
where a place before it wrote another block over the hive; and
**`--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1`**, the read `NAME`
holding `LOW` to `HIGH` entities of `TYPE`, both counted, whose `Pos`
lies in the box, each counted once -- a herd where `--entity-in` counts
exactly one -- refused before anything is seeded over a box inside no one
box its read takes. Every wait it makes of a vendored measure is held to
the slowest copy of it: `herds_measures` reads each measure's span from
the `spread` of the case of the machine's layout, frame and scenario in
its family's fixture (`_vendored_spans`), since a record keeps in
`measures` only what every copy gave alike, and waits on the latest, or
refuses a record whose latest outruns the wait; and every wait that leaves
the cooker's box to come to rest lasts `HERDS_SETTLE`, 40 ticks, or more,
the run's last among them, past the 30 ticks after a neighbor update that
the lava's fluid tick is scheduled at. That 24 is the test server's cramming count and
not the copied world's: a seeded run seeds only the world's region, entity
and POI files and runs under the bench's own game rules, which leave
`minecraft:max_entity_cramming` at the game's default, 24, as the `pens`
family's `crammed` ran under it, so the fixture world's own game rules
play no part. And the pen's cull falls on a chance tick: over the passing
records of `fixtures/machines/pens.json` its `culled` spreads from 11 to
13, and only one frame's copies gave it alike, so no record's `culled` is a
fixed measure to wait on. The seeded run counts the herd at a constant
instead, `HERDS_CULL_WAIT`, 800 ticks after the last cow's spawn -- the
pen scenario's window of 600 for the cull and its 200 after -- and
`herds_measures` refuses a record whose latest cull, 13 in the slowest
copy, would leave less than those 200. The cooker's chick is read on the
slab at `HERDS_ON_SLAB_READ`, 200 ticks after its spawn, which must stand
`HERDS_SETTLE` past the latest `on_slab`, 9, and short of the earliest
time it is gone, 401 from the spawn (its `gone`, 392, is counted from the
`on_slab` step it follows), and its chest at the latest `cooked` or gone and
`HERDS_SETTLE` after, 541; the sheep is read shorn `HERDS_SHORN_WAIT`, 40
ticks, after the turf is placed dirt, which the latest `shorn`, 6, must
not pass (every copy of `fixtures/machines/cookers.json`'s `cooks` and
`fixtures/machines/shears.json`'s `shears` gave its measures alike). Its `--vendor` is `fixtures/machines/seeded/herds.json`.
`--make-grove DIR` (`grove_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded as the herds' world is (`GROVE_PADDING`), and
writes, by `Builder.machine` at the default `proof=`, in air and apart
(`GROVE_AT`), the later track's fifteenth group's two catalog samples and
no bee: the honey station, at hash class 14, and the tree farm, at 0, both
at `run` and each class asked before anything is written. The command it
prints (`grove_command`, `grove_steps`, `grove_measures`) places the hive
at level 5 twice (`--then place`), as its bees would fill it, and after
each reads 3 and then 6 honeycomb in the chest, the hopper under the hive
empty and the shears still in the dispenser (`--holds-at`), the hive at
level 0, and the dispenser, the comparator and the line's last dust at
rest (`--expect`). Then twice it gives the sapling's cell random ticks
until a birch log stands there (`--then grow`), `GROVE_GROW`, 400, at most,
and reads `GROVE_GROWN`, 440, ticks after: rows 0 to 4 of the trunk, which
every birch has, in the next column of the rack, the sapling's cell and
the trunk's column over it air, the logs of the bank home, every piston in
and the line dark; a sapling is placed between the two. The leaves are not
asked. The station's wait is the latest its vendored record gives for the
comb in the chest and `GROVE_SETTLE`, 40, more, 70 in all; the farm's are
its scenario `grows`' own, and one that waits otherwise is refused. A leaf
the bank breaks drops a sapling or a stick now and then, which would lie in
the last read by chance, so the run's last wait, `GROVE_LAST_WAIT`, 6,040
ticks, outlasts an item's life, 6,000. No sameness is asked, since the
chest and the rack fill, and the driver is asked nothing new. The world is
made in 0.49 s, `finish()` finding nothing and leaving 11 findings not
judged, the station's 2 and the farm's 9: that each machine declares no
net, its one cell with no rest rule, the hive and the block of redstone,
and the farm's seven pistons, which declare no stroke. Two development runs of the command
on 2026-12-23, their `--vendor` sent to scratch, each took one launch, the
server 6.6 s, 2 boxes over the one region file it seeded, 13 steps after no
puts and the last wait, every one of its 6 `--holds-at` and 67 `--expect`
holding, 22 events and 12 snapshots. Its `--vendor` is
`fixtures/machines/seeded/grove.json`, written by that command later that
day, one launch, the server 5.6 s, as asked and holding alike, 49,254
bytes; a run over another world made the same way writes other bytes, since
how tall each birch grows and which leaves it leaves are the level's random.
`--make-dungeon DIR` (`dungeon_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded as the herds' world is (`DUNGEON_PADDING`), and
writes, by `Builder.machine` at the default `proof=` and apart
(`DUNGEON_AT`), the later track's sixteenth group's two catalog samples and
no monster: the mob tower, in air at hash class 0, asked before anything is
written, at `run, staged`; and the spawner grinder at `run`, with `dig=True`
into stone the maker lays round it and `DUNGEON_MARGIN`, 2, past its box,
where it first sets a zombie's spawner as the game stores an untouched one
(`DUNGEON_SPAWNER_NBT`). The grinder holds no dust and no piston, so a
verdict covers every site and its class is not asked. The command it prints
(`dungeon_command`, `dungeon_steps`, `dungeon_measures`) works the tower
first. It spawns eight zombies with no free will on the platforms (`--then
spawn`), four a platform and one or more in every lane, and uses the lever.
99 ticks on it reads the tower flooded: a source at every lane's head and
level 7 at its end (`--expect`), and an emptied bucket in every dispenser
(`--holds-at`). 611 ticks after the lever it reads the tower dry: those
cells air, every dispenser untriggered and holding its water bucket again,
no zombie anywhere in the tower's box (`--entities-in`, 0 to 0), and 1 to 16
rotten flesh in the chest (`--holds-between`). At 1,252, in the second
flood, it pushes the lever back. Then it spawns six zombies in the grinder's
room, and 300 ticks on reads the spawner in its cell and 6 to 24 zombies in
the window (`--entities-in`), and takes every zombie in its box away
(`--then discard`). The count is a range because a spawner that woke would
add its own, and past 24 the game crowds some to death. A
command whose player would stand within 16 blocks of the spawner, or a step
of it, is refused: awake, the spawner counts its delay down, so no read of
it is as the world stores it, and it could bring a mob between the discard
and the last read. This one stands 43 off. Every wait is worked out from the
vendored records of `fixtures/machines/towers.json` and `grinders.json`,
`DUNGEON_SETTLE`, 40 ticks, clear of the measures round it, and a read that
would not be is refused. What a zombie drops may leave the tower by its slit
and lie on the deck, so the run's last wait, `DUNGEON_LAST_WAIT`, 6,040
ticks, outlasts an item's life, 6,000. The last read finds the tower at
rest: the lever off, the lanes air, every dispenser with its water bucket,
every nugget home in the clock's hopper, the line's hoppers empty and
nothing but flesh in the chest; and the grinder's hopper and chest empty and
its box as at first, states and block entities, the spawner's among them
(`--same-blocks`). No sameness is asked of the tower, whose chest fills, and
the driver is asked nothing new. The command that makes the world took 1.39
s at a load of 24, `finish()` finding nothing and leaving 1 finding not
judged, that the tower declares no net. Three development runs of the
command it prints on 2026-12-24, each over a world made afresh and its
`--vendor` sent to scratch, each took one launch, the server 12.1, 12.3 and
14.1 s, 2 boxes over the one region file it seeded, 24 steps after no puts
and the last wait, every one of its 47 `--holds-at`, 3 `--holds-between`, 98
`--expect`, 2 `--entities-in` and its `--same-blocks` holding, six zombies
in the window and 7 flesh in the chest in all three, 32 events and 10
snapshots. Its `--vendor` is `fixtures/machines/seeded/dungeon.json`; the
three records differ in the UUIDs each spawn mints and in nothing else, so
no two runs write the same bytes. Its vendoring run later that day, over a
world made in 1.5 s, took one launch, the server 6.4 s and 7 s for the whole
command, as asked and holding alike, 7 flesh and six zombies at 1 or 2
health, and wrote 569,723 bytes.
`--make-foundry DIR` (`foundry_world(directory)`) makes a copy of
`fixtures/v26_4_1/` padded as the herds' world is (`FOUNDRY_PADDING`), and
writes, by `Builder.machine` at the default `proof=`, in air and apart
(`FOUNDRY_AT`), the later track's seventeenth group's iron farm at `run` and
its portal gold farms 3 wide at `run` and 6 wide, which the catalog does not
sample, at `tiled`, and no mob. None holds dust or a piston, so a verdict
covers every site and no class is asked. The portals stand further apart
than the 23 blocks a piglin goes for an egg, and nothing stands within 8
blocks of the iron farm's room, where a golem could be summoned onto it. The
command it prints (`foundry_command`, `foundry_steps`) works the iron farm
first. It spawns its zombie and three plain villagers, who have never slept
(`--then spawn`). A seeded run's clock stands where it is set, so twice over
it sets the clock to 12000 and waits 6,000 ticks, then to 6000 and waits
16,000 (`--then time`), the pair ending inside the 24,000 ticks a sleep
counts for. At the read `iron_kept` it asks three villagers in the room and
one zombie in its cell (`--entities-in`) and 3 to 400 iron ingots in the
chest (`--holds-between`), and then takes the villagers and the zombie away
(two `--then discard`). Those asks are made there and not at `last` because
`seeded_faults` finds any entity standing at the last read that the world
does not store: whatever a run brings is asked for at a read of its own and
taken away. Then it spawns twelve zombified piglins with their goals in each
portal, round and round its three bottom cells furthest from the egg, waits
3,000 ticks, and at the read `gold_fallen` asks no piglin anywhere in either
box, 1 to 12 gold nuggets in each chest, and every portal cell and each egg
as the world stores it (`--expect`). The run's last wait,
`FOUNDRY_LAST_WAIT`, 6,040 ticks, outlasts an item's life, 6,000, and any
golem still alive when the villagers go. No sameness is asked, since each
box's chest fills, and the driver is asked nothing new. The iron is chance,
and so is each mob's UUID, so no two runs write the same bytes; the nuggets
are not a fresh sample from run to run, since the piglin's loot table draws
from a `random_sequence` of its own and the test server's world seed is 0.
So the ask's floor of 1 rests on a chance across worlds, 1 in 4,096 that
twelve piglins leave none, and a run made again of this world tests nothing
more of it.
The command that makes the world took 0.69 s, `finish()` finding nothing and
leaving nothing not judged. Six development runs of the command it prints on
2026-12-27, their `--vendor` sent to scratch, each took one launch, the
server 22.2 to 25.6 s, 3 boxes over the one region file it seeded, 41 steps
after no puts and the last wait, every one of its 4 `--entities-in`, 3
`--holds-between` and 191 `--expect` holding, 53 events and 12 snapshots:
35 to 51 iron at `iron_kept`, and in every one of the six the same 8 nuggets
at width 3 and 7 at width 6, one draw and not six. Its `--vendor` is
`fixtures/machines/seeded/foundry.json`. Its vendoring run that evening, over
a world made afresh, took one launch, the server 27.9 s and 28.59 s for the
whole command, as asked and holding alike, 38 iron ingots and 9 poppies at
`iron_kept` and the same 8 and 7 nuggets, and wrote 299,733 bytes.
`--make-alu DIR` (`alu_world(directory)`) makes a copy of
`fixtures/v26_4_1/` with finished air chunks where it has none
(`ALU_PADDING`), and writes, by `Builder.machine` at the default `proof=`, in
air and one over the other (`ALU_AT`), the later track's eighteenth group's
arithmetic unit twice: 8 bits wide at `run`, and 5 bits wide, which the
catalog does not sample, at `tiled`, each laid adding. Neither holds dust or
a piston, so a verdict covers every site and no class is asked. The command
it prints (`alu_command`, `alu_steps`) sets the 8-bit one to 100 + 55, 255 +
1, 0 - 1, and 170 and 85 under AND, OR and XOR, then back to its rest; and
the 5-bit one to 31 + 1, 0 - 1 and 21 XOR 10 and back (`ALU_SETTINGS`),
eleven settings with the two returns to rest. Every lever a setting changes
is a `--then use` with no wait between two of them; the rule's own `settle`
is waited, 132 ticks at 8 bits and 108 at 5, and every lamp is read, the
answer's, the carry's and the zero's (`--expect`). Each machine is read whole
only at `first` and `last` (`--box-ends`), and its lamps' box at every read,
and all four boxes are held at `last` as at `first` (`--same`). So the 5-bit
one is what asks the tiling's arithmetic of the game at a width its family
did not run. Before the command is printed its steps are replayed through
`logic.turnoffs`, and refused where a torch would go out often enough to burn
out or a read would come before the lamps settle. The
driver is asked nothing new.

**That every lever of a setting goes in one tick is not in the vendored
record, and no suite test holds it.** A seeded record keeps no ticks
(`seeded_record` drops each event's and each snapshot's `tick`, so that two
runs that did the same write one file). What the suite holds is that the
command puts no wait between two levers of a setting, and that the record
pulls them in that order. That steps with no wait between them run in one
tick is the driver's step loop (`Run.pump` in `tools/gametest/Bench.java`,
which stops only at a wait), and the raw events of a development run on
2026-12-31, read under `--keep`, showed it: every `pull_abs` of a setting at
one tick, 8, 9, 9, 11, 1, 1 and 9 of them at the 8-bit one's seven settings
and 6, 6, 8 and 6 at the 5-bit one's four, its lamps read 132 or 108 ticks
after.

The command that makes the world took 11.9 s, `finish()` finding nothing and
leaving nothing not judged. That development run, its `--vendor` sent to
scratch, took one launch, the server 5.5 s and 6.10 s for the whole command:
4 boxes, 2 of them read only first and last, over the one region file it
seeded, 96 steps after no puts and a last wait of 20 ticks, every one of its
98 `--expect` and 4 `--same` holding, 113 events and 30 snapshots. Two
development runs before it that evening took the server 5.9 and 6.9 s.
The vendoring run that night, over a world made afresh in 11.9 s, took the
server 5.4 s and 6.00 s for the whole command, as asked and holding alike.
Nothing in it is chance, and all four wrote the same 210,356 bytes. Its
`--vendor` is `fixtures/machines/seeded/alu.json`, judged by
`tests/test_group18_seeded.py` with the world and the command, which needs no
game. The module makes this world once, and its 22 tests took 16 to 24 s run
alone over that evening's runs, not the 4 s the group's design planned.

`--make-seeded` and `--make-slices` go with no other mode, and never with a
world argument that exists and is not empty; `--make-machines`,
`--make-clocks`, `--make-doors`, `--make-farms`, `--make-flyers`,
`--make-passages`, `--make-memories`, `--make-lifts`, `--make-shows`,
`--make-harvests`, `--make-stalls`, `--make-cargo`, `--make-streams`,
`--make-floods`, `--make-herds`, `--make-grove`, `--make-dungeon`,
`--make-foundry` and `--make-alu` go with nothing else at all, a world
argument included.

**Exit** 0: every case passed, the model agrees with the game wherever it
judges, and every case `--record` was asked for is written; a dry run that
read and planned; seeded, nothing found; `--make-seeded`, `--make-slices`,
`--make-machines`, `--make-clocks`, `--make-doors`, `--make-farms`,
`--make-flyers`, `--make-passages`, `--make-memories`, `--make-lifts`, `--make-shows`,
`--make-harvests`, `--make-stalls`, `--make-cargo`, `--make-streams`,
`--make-floods`, `--make-herds`, `--make-grove`, `--make-dungeon`,
`--make-foundry` or `--make-alu`, the world made. 1: a case whose verdict is not a
pass, a disagreement (its reproduction written), a fault gate 8 found, or a
case `--record` did not write; seeded, what `seeded_faults` found, nothing
vendored. 2: refused, no bench file written -- before anything is run; on a
harness fault, which leaves nothing judged; or where `--record` refuses
after the run, as above; `--make-seeded`, `--make-slices`,
`--make-machines`, `--make-clocks`, `--make-doors`, `--make-farms`,
`--make-flyers`, `--make-passages`, `--make-memories`, `--make-lifts`,
`--make-shows`, `--make-harvests`, `--make-stalls`, `--make-cargo`,
`--make-streams`, `--make-floods`, `--make-herds`, `--make-grove`,
`--make-dungeon`, `--make-foundry` or `--make-alu`, a directory that is
there and holds something, or a
refusal while the world was made, the partial world named, and for `--make-machines`,
`--make-clocks`, `--make-doors`, `--make-farms` and `--make-stalls` a world made whose
`--seeded` command could not be printed, as above.

A rule in another casing earns `run` this way. Write the rule out as a
schematic and its scenario as JSON

```python
import json
from heaton_voxel.craft.build.machines import LampSwitch

switch = LampSwitch(casing="minecraft:stone_bricks")
switch.circuit().to_schematic(5136).save("switch.schem")    # 26.4's DataVersion
with open("on_off.json", "w", encoding="utf-8") as out:
    json.dump(switch.scenarios()[0].to_json(), out)         # its own cells
```

and run

```bash
python tools/bench_machine.py --schematic switch.schem --scenario on_off.json \
    --frames all --record $TMPDIR/v.json
```

The pin it prints is the rule's own, `switch.circuit().layout_digest()`. A
session whose Builder is handed the file -- `Builder(save, verdicts=path)`,
or `b.verdicts = path` on a worksite's -- then writes `switch.turned(frame)`
at `run` in any of the eight turns and hands, at an interior site or a
seamed one whose residue the file ran at, its result naming the file beside
its proof line. `--site X Y Z` adds the residue of a seamed site the switch
will stand at facing south; a seamed site in another turn is covered by a
world box holding the switch alone, read in that turn's frame.

**Run on 2026-11-28**, over the two rules the catalog ships, each in a copy
of `fixtures/modern/` padded with finished air chunks:

- A LampSwitch facing east, mirrored, and a HopperRun facing north, each
  written by its example into air chunks so that each box held its machine
  alone and each pin printed was the rule's own digest. `--box -464 62 10
  -453 63 20 --frame -464 62 10 east --mirrored --scenario on_off.json
  --record v.json` took 40.7 s: two launches of 19.6 s and 19.9 s, 2,392
  and 2,381 chunks, no players, 2,720 copies at every hash class and
  sixteen seamed residues, every copy held, `lit_after` 2 and `dark_after`
  6, and the model agreeing with the game at all 22 cells it compares.
  `--box -422 62 37 -420 63 40 --frame -420 62 40 north --scenario
  carry.json --record v.json` took 12.0 s: two launches of 5.8 s and 5.6 s,
  10 copies, every one held, `first_in_chest` 29 and `all_in_chest` 533,
  agreeing at all 6 cells. Each case equaled the shipped verdict of its pin
  and turn in everything but its rule and, for the switch, the residues its
  seamed copies stood at. A session whose Builder was handed `v.json`
  merged each with the shipped verdict -- the switch's sixteen residues in
  that turn became thirty-two -- and wrote both at `run`. The file's
  `source` names the second run alone: a run recorded into a file writes
  its own `source` over the one there, and only a person reads it.
- `--seeded` over a HopperRun written by `Builder.machine` at `run` and the
  frame-and-cart sample (`examples/circuits.py`) written with
  `proof="static"`, five blocks apart, `--put` of 64 iron ingots into the
  intake and `--wait 600`, each hopper and the chest held by `--holds`:
  5.5 s, one launch, one chunk forced, ready after 70 ticks. It found
  nothing -- every block entity as written, each hopper at
  `TransferCooldown` 0, the frame and the cart byte for byte as written in
  both entity reads, 64 in the chest and none behind -- and vendored
  `fixtures/machines/seeded/hopper_run.json`.

Neither run changed this tool. The seeded judge's refusals of an entity
whose text does not read and of a count asked of a cell with no container
came after both, and find nothing in the vendored result still.

### The pilot kit, and a driver change proven before its `--all`

A change to `gametest/Bench.java` moves the driver digest every family
fixture names, so every family is rerun by one `--all`; before that run,
the change is proven by development runs that write nothing here. H1's
kit for it lives in the notes, not in this repository (the owner's
default): `heaton-voxel-machines-notes/later/harness/pilot/` (`K` below),
its raw output under `/tmp/claude-501/harness-h1/` (`R`), every launch
through the game lock. Each script refuses a write under the repository
or the saves (an audit hook), and digests `fixtures/`, `proven.py` and
`contents_facts.py` before and after every launch:

| script | what it does |
| --- | --- |
| `run_pilot.py --cases NAME... [--quick] [--repeats N] [--driver pristine] [--dry-run]` | real cases built by `K/cases/<name>.py` (`tnt`, `turns`, `carts`, `villagers`, `spawning`, `bodies`, `raid`, `yields`, `abs`), compiled, planned, run and judged by the probe's own code, gate 3 and gate 9, one line a case; each case's `needs` lists the event fields its machine's judgment will read, and a missing one is a failure. `--driver pristine` runs the driver of `da829d4`, checked by its sha256 |
| `inputs.py --base da829d4` | no JVM: `--all`'s plan under an archive of the base and under the checkout, compared twice over every committed case's input, test instance, environment and structure -- literally, the new cases left out, and with positions and batch ordinals masked, the new cases in |
| `census.py --families ...` | no JVM: every op and condition form the committed cases compile to, a family, and whether the families named meet them all |
| `ab.py --families ... --quick --records` | one plan, three launches: the pristine driver twice (A, A') and the checkout once (B); lists every path of the results that differs between A and B and not between A and A', and holds each record B gives to its committed one, a chance case's trace and measures aside |
| `seeded.py KIND [--mask-uuids]` | makes a seeded world by `bench_machine.py`'s own `--make-*`, runs the command it prints with `--vendor` sent to `R`, and compares the file with the committed one |
| `hashes.py --snapshot DIR` / `--against DIR`, `accept.py --before DIR` | the cascade's comparisons: which files moved, and in each moved fixture which fields, against what the design allows |

**The pilot, 2026-12-13**, on 26.4, every run a development run and every
guarded file the same after it as before. The runs did not all use one
driver: the driver column is the first twelve hex digits of the sha256
of `Bench.java` each ran on, read from its `code_sha` files or its log's
`driver checkout:` line. `4f303fd5fb45` came before the end sweep gained
`swept.strays` and `swept.made` and before `bench.raid`'s reach became 110
(`bench_cases.RAID_REACH`), so the bench launch, `inputs.py` and `ab.py`
were run again on `623082b50a40` on 2026-12-14 (P-refreeze), its bench
launch forcing 30,999 chunks where P-bench's forced 30,547. The
checkout's driver was then edited once more, at 00:53 that day, and is
`65a6f7373fb8`: it differs from `623082b50a40` in 16 lines, every one a
`//` comment (the stimulus comment near line 1392; replaying over the
driver before it the edit that made `623082b50a40` gives that digest byte
for byte, and its diff against the checkout is those 16 lines), so the
code is the code P-refreeze ran, and `65a6f7373fb8` is the digest to be
frozen; the final review's runs that day were made on it (P-final). It
was frozen that day, at 01:18, before the cascade's first run: the
notes' `later/harness/FREEZE.txt` holds its sha256 whole
(`65a6f7373fb8...`), and from the freeze on nobody edits `Bench.java`,
its comments included, since any byte moves the digest every fixture
names.

| run | driver | command | result |
| --- | --- | --- | --- |
| P-x8 | `b685f18fadc9` | `--rule bench.discard`, `bench.discard_twin` and `bench.fuse_guard` at `--quick`; `run_pilot.py --cases tnt --quick` | X8 (a): one TNT primed at tick 1 (its fuse at most 79), discarded at tick 11 and the box unchanged at tick 201; its twin failing at the count. X8 (b): `bench.fuse_guard` failing by `containment: fuse_guard` alone, gate 9 `1 cases contained, 1 tripped as built`, no `fuse_guard_outside`. X8 (c): the fourth group's slime engine carrying a TNT, a powered obsidian fuse east of, over and south of its landing and none, each 32 of 32 copies held facing south: none primed in flight, exactly one primed at the fuse where there was one, the engine whole at its far dock. The three probe launches 5.6 to 6.1 s each, the kit's 12.1 s |
| P-bench | `4f303fd5fb45` | `--family bench --quick`; `--family bench --launches 1` | all 104 cases their expected verdict both times; gate 5 silent on the 33 committed cases; `gate 9: 47 cases contained, 2 tripped as built`. `--quick` 101 s, 23 batches and 3,697 chunks; `--launches 1` 432 s, its launch 406.1 s, 32 batches and 30,547 chunks, no players at the launch level. Two attempts before it were refused: below |
| P-rule2 | `4f303fd5fb45` | `inputs.py`, `census.py`, seven families at `--quick`, `ab.py` over eight | `1573 committed cases: 0 differ (literal, the new cases left out)`, `... 0 differ beyond position and batch ordinal; 71 new`; 21 forms over the committed cases of 33 families, all met by `bench`, `parts`, `shows`, `canes`, `paintings`, `bolts`, `clocks` and `sensors`; every family `0 paths differ beyond chance` and `0 record fields moved`; `bench.format4_entities` the same trace under both drivers (`593c0e40...`). The family runs 11 to 158 s, `ab.py` 1,261 s |
| P-turns | `4f303fd5fb45` | `run_pilot.py --cases turns --repeats 5` | `pilot.turns_day`: five executions, each placed in the game tick the one before ended, each reading clock 12000 at its own tick 0 and 12400 at tick 400; `pilot.turns_fault` (an await of 0.001 s): five `chunks not ready` faults, none by the runner's timeout, so the turn was handed on after every fault. The server 5.9 s |
| P-abs | `4f303fd5fb45` | `seeded.py hopper_run --mask-uuids`, `lifts`, `farms`; `run_pilot.py --cases abs` | `lifts` and `farms` byte for byte the committed files, `hopper_run` the same with 4 UUIDs masked; `spawn_abs`, `entities_abs`, `hurt_abs` and `discard_abs` over a seeded world counting a pig 1, then 0. Each launch 4.6 to 4.9 s |
| P-spike | `623082b50a40` (attempts 1 and 2: `4f303fd5fb45`, `5fc8384032f1`) | `run_pilot.py --cases carts villagers spawning bodies raid`, and again at `--repeats 5` | the spike's experiments through format-5 steps, every answer SPIKE.md gives: a cart station's stop one trace over 5 copies, a villager keeping its workstation, a golem injected with `rebase` and a penned watcher, a spawner and a kill by `Hurt` with orbs, a pig up a bubble column and a mob with no free will in still water, a raid; `gate 9: 8 cases contained`. The five-repeat launch 14.5 s. Two attempts before it were refused: below |
| P-yield | `623082b50a40` | `run_pilot.py --cases yields` | the mob tower's shell at reach 128 with the surface filled to `mushroom_fields`, a player stood: at night 13.5 monsters on average in the room, 4.5 in the claim outside it (on its roof), 0 past the claim; at noon 13.6, 0 and 0. The launch 9.0 s |
| P-refreeze | `623082b50a40` | `hashes.py --snapshot`; `--family bench --launches 1`; `inputs.py --base da829d4`; `ab.py` over the eight families of P-rule2 at `--quick --records`; `hashes.py --against` (2026-12-14) | all 104 bench cases their expected verdict, `gate 9: 47 cases contained, 2 tripped as built`, the launch 104 cases in 32 batches and 30,999 chunks, no players, its server 211.1 s and the command 225 s; `1573 committed cases: 0 differ (literal, the new cases left out)` and `... 0 differ beyond position and batch ordinal; 71 new`; the census 21 forms, 0 missed; every family `0 paths differ beyond chance` and `0 record fields moved`, `bench.format4_entities` the same trace under both drivers (`593c0e40...`), each launch 7.5 to 110.5 s and `ab.py` 1,092 s; `0 files moved` |
| P-final | `65a6f7373fb8` | `--family bench --launches 1`; `run_pilot.py --cases tnt`, `--cases turns` and again at `--repeats 5`, `--cases abs`; `seeded.py hopper_run --mask-uuids`, `lifts`, `farms` (2026-12-14, the final review's) | all 104 bench cases their expected verdict and gate 9 as P-refreeze's, the launch the same 32 batches and 30,999 chunks, its server 213.1 s; `pilot.bomber_east`, `_above`, `_south` and `_unfused` each 272 of 272, `gate 9: 4 cases contained, 0 tripped as built`; `pilot.turns_day` 5 of 5 executions placed in turn and reading clock 12000 at tick 0, `pilot.turns_fault` 5 `chunks not ready` faults, 0 by the runner's timeout; the pig counted 1, then 0; `lifts` and `farms` byte for byte the committed files, `hopper_run` the same with 4 UUIDs masked. Each seeded launch 4.5 to 4.7 s |

What the refused attempts taught is in CLAUDE.md's lessons, each naming
its run.

**The cascade.** After the freeze (the driver's sha256, `65a6f7373fb8...`,
written whole in the notes' `later/harness/FREEZE.txt`), only the
steward runs, one JVM at a time:
`python3 K/hashes.py --snapshot DIR` and `probe_machines.py --version 26.4
--all --heap 24G --dry-run`; `probe_contents.py --version 26.4 --version
26.3 --version 26.2`; `probe_level.py --version 26.4 --older 26.3 --older
26.2`; `probe_machines.py --version 26.4 --all --heap 24G` in the
background; `seeded.py` for `hopper_run` (masked), `lifts` and `farms`;
then `hashes.py --against DIR` and `accept.py --before DIR`. Accepted
when every committed record is still there with every field equal but
its seams and what `trace_by_chance` frees, each header only `bench`
moved (`bench.json` also its calibration and `hash_samples`, held by
re-deriving each sample's hash), `proven.py`'s committed verdicts as they
were and the new ones each its expected verdict, and exactly the files
those three runs write changed. Measured by H1's cascade on 2026-12-14:

| run | took | wrote |
| --- | --- | --- |
| `--all --dry-run` | 28.1 s | nothing: 1,644 cases, 470 batches and 1,252,589 and 1,255,331 chunks a launch |
| `probe_contents.py` | 13.0 s | `fixtures/contents.json`, `contents_facts.py`, each only its driver digest moved |
| `probe_level.py` | 34.7 s | `fixtures/level_stage.json`, only `drivers.bench` moved |
| `--all --heap 24G` | 32,780 s, two launches of 14,879.5 and 16,140.2 s | 33 family fixtures (1,644 records) and `proven.py` (1,564 verdicts over 437 layouts, 1,102,833 bytes) |
| `seeded.py` | 5.8, 6.4 and 6.0 s of server | nothing here: `hopper_run` as committed with 4 UUIDs masked, `lifts` and `farms` byte for byte |

Its acceptance found five fields its list had not named, and the owner
accepted both kinds the same day, so the list now names them: a chance
record's `wake_changes`, which four NightLights twins at midnight moved
with their trace, as in the `--all` of 2026-12-01; and `PLAYED` gaining
an entry a self-test alone teaches, nether wart's `age` from
`bench.grow_until_state`, since `played_union` takes every passing record,
the bench's among them. A self-test that grows, places or plays a block no
machine does teaches the shipped play table that block; say so in its
design, since every machine then treats that property as play.

## The signal model's probe: `probe_redstone.py`

```bash
python tools/probe_redstone.py --version 26.4.1 [--check]
```

`heaton_voxel.craft.redstone` ports the game's signal code for nine
families -- dust, the repeater, the two redstone torches, the lamp, the
lever, the comparator, the hopper, and the dispenser with the dropper --
and the rest of five containers (the chest, the barrel and the three
furnaces), with the arithmetic a comparator reads a container by; and a
port is only a reading of the bytecode, so this asks the bytecode itself.
(Its tenth family, the piston, with the arm and the moving piston, is asked
by the level stage, below: `fixtures/redstone.json` holds no piston.) It
runs one Java source file, `gametest/RedstoneProbe.java`, a file of its own
beside the driver that the level stage runs too, against the installed jar
through the launcher's own runtime, with no server. The questions take a
`Level` -- a wire's target strength, a diode's input, a torch's, every
`neighborChanged` -- which no server makes, so the Java generates a
subclass of `Level` at run time (`java.lang.classfile`), allocates it
without running a constructor, and overrides every method of `Level` it may
but the default methods of `SignalGetter`, `BlockGetter` and
`LevelHeightAccessor`, which are the game's own code under test: 224
methods in 26.3, 232 in 26.4. Each override answers a case's blocks out of
a grid, air elsewhere, records the writes an update makes without making
them, and throws on any other read, so a method that reads more of a
world than the grid answers refuses the run, naming itself. The fixture records it:
`stages.getter.level` is `"grid"`. The level's floor, height and world
border are -64, 384 and the game's default border, or what an exchange's
`level.txt` states, which this probe never writes and the level stage
does; a piston's block event is recorded as the write `event<where>:<type>:<dir>`
without being made. `fixtures/redstone.json`'s `stages.level` says where
the server half was asked: by `probe_level.py`, which asks the committed
`update`, `item_update` and `analog` cases again inside the test server and
records it in `fixtures/level_stage.json`.

**Two answers reach past the blocks.** `getBlockEntity` answers a case's
**tiles**: a case holding block entities carries the tag of each, sent in
`tiles.tsv` as the game's `Tag.toString()` writes it and parsed by its
`TagParser`, and before each question the Java makes every one afresh with
the game's own `BlockEntity.loadStatic` and gives it the grid as its level,
as `LevelChunk.setBlockEntity` does for a block entity it adds, so a
question that changes one leaves the next one's as given; a tile
`loadStatic` makes nothing of refuses the run, naming the case and the
cell. The item components are bound first, as a server binds them on
start, so a stack in a tag loads with its item's components. And the
entity queries -- `getEntitiesOfClass`, with or without a predicate, and
`getEntities` by an entity -- answer no entity and are recorded: an answer
whose question made any ends with `+saw:<kind>@x,y,z` for each distinct
one, the class's simple name and the floor of the low corner of the box
asked over, so the model is held to asking for entities exactly where the
game does. A type test is no read, so the guard cannot see one: the grid is
never a `ServerLevel`, and every question was read for such tests (javap,
26.3). What they reach moves no answer asked: phase 1's questions reach
`Block.dropResources`' `ServerLevel` test, which makes drops only; a
furnace, a smoker or a blast furnace is never asked whether it ticks, since
`createFurnaceTicker` gives a level that is no `ServerLevel` none -- the
model's answer for them is held by the premises and by the game's test
server, never by the grid.

**The questions** are tokens (`fixtures/redstone_cases.py`, `KINDS`): each
local-power method of `SignalGetter`, a block state's own signals, the
wire's private `getConnectionState` and `getConnectingSide`, its
evaluator's target and incoming strength, a diode's input, side input, lock
and priority, what feeds a torch or a lamp, `canSurvive`, a shape update
from each side and a neighbor update; and of the items, a comparator's
output, whether it turns on, the output its block entity stores and its
tick, a block's analog signal, whether a block entity ticks on its own, and
the container a hopper finds at a cell. `fixtures.redstone_cases.answer`
is the one dispatcher, the run's and the tests' alike.

**The sweeps**, drawn with `noise.cell_hash` so every run asks the same,
83,565 cases in twenty-two: 56,849 in the ten before the core set's first
group, which added two of the observer and the daylight detector, its
second two of the trapdoor, the later track's fifth group three of the
lectern and the waxed copper bulb, its eighth group two of the note
block, and its tenth group three of the powered and the activator rail
(below). Phase 1's five stand as committed: `hand`, 40 cases
written down with the answers expected, each beside its twin;
`wire_shape`, 19,081 dust neighborhoods; `signal`, 8,192 balls of blocks,
every local-power question asked at the center; `update`, 16,384 cells of
the phase-1 families, every shape and neighbor update and its family's
inputs asked; and `settle`, 512 circuits that are feed-forward by
construction, each settled by the model at rest and with each lever
thrown, 1,882 configurations the game is asked whether every family cell
sits at rest, and a twin of each thrown configuration, its end lamp
flipped, that must not. They classify their cells by `PHASE1_FAMILIES`, a
frozen copy of the six phase-1 classes, never by the model's growing
`FAMILIES`, so a family it gains moves none of them. Five more ask of the
items, each case carrying a tile for every block of it that holds a block
entity, since the game's own level makes one fresh where none is stored and
the grid would answer none:

- `hand_items`, 76 cases written down with the answers expected: the
  hopper locking and ticking, the dispenser and the dropper firing at their
  cell or the cell above, what the game loads of a container's `Items` and
  what a comparator reads of it, float32 and all, the chest's rule --
  blocked, double, its right half first -- its pairing condition by
  condition at each facing, and the container a hopper finds;
- `analog`, 4,096 comparators, each in any of its states and outputs,
  reading a container with a fill, a chest alone, double or blocked, a
  block read by its state alone, a copper bulb, or past a conductor, and
  asked everything a comparator works out;
- `item_update`, 4,096 cells of the four item families and the containers
  judged at rest, every shape and neighbor update and its inputs asked, a
  chest's neighbors drawn by how they stand to it;
- `containers`, 2,048 cells -- a container, a composter, a chest half
  beside a partner that pairs or fails on one condition, stone or air --
  asked the container a hopper finds there;
- `item_settle`, 256 circuits from the settle grammar with four stages more
  (a comparator in the line, one tapped beside a run of dust reading a
  chest, a run of dust over a hopper, a dropper at the end), 954
  configurations, settled as the settle sweep's are, their comparators'
  outputs carried in their tiles, every cell of the families and the
  containers asked its updates and a comparator its tick.

And two of the observer and the daylight detector, which read no signal,
classified by a table written out in the tool, `GROUP1_FAMILIES`, as
`PHASE1_FAMILIES` and `PHASE2_FAMILIES` are:

- `sensor_update`, 4,096 cells: the center an observer (six facings,
  powered or not) or a detector (inverted or not, sixteen powers) in a ball
  of radius 2 drawn from the signal pool, its neighbors more often than not
  dust, a repeater, a comparator or a lamp; asked the center's six shape
  updates, its neighbor update, whether it survives and its own signals,
  and at each neighbor what it takes from the center and gives back, a
  dust's joins, sides and target, a diode's input and a lamp's feed. An
  unpowered observer's shape update from the side it faces schedules its
  pulse at the asked cell, which the grid writes `same+tick:2:NORMAL` and
  the model's `Update.watch` says;
- `sensor_settle`, 256 circuits from the settle grammar, 582
  configurations, each spine's lever a detector stored at power 0, 1 or 15,
  and an unpowered observer tapped beside the line watching a dust of it or
  its end lamp: the model settles each with every detector held as stored,
  the game must find every cell of the families at rest, and each twin, its
  end lamp flipped, must not be.

Never asked, and held instead by the premises' digests and by the game runs
of the rules built on them: a detector's ticker (`getTicker` asks the level
for its dimension type, which the grid refuses as a world read) and an
observer's own `tick` (it takes a `ServerLevel`).

And two of the trapdoor, the twelfth class of the model's families,
classified by a table written out in the tool, `GROUP2_FAMILIES`, with the
phase-1 six where a settle circuit holds them:

- `trapdoor_update`, 4,096 cells: 1,024 balls of radius 2 drawn from the
  signal pool as a sensor update's are, each with an iron or an oak
  trapdoor at its center, at one facing and half, in all four of `open`
  and `powered`; asked the center's six shape updates, whether it survives
  and its neighbor update -- but where the model says that update would
  move both `open` and `powered`, since the game plays the trapdoor's sound
  there through `level.getRandom()`, which the grid refuses as a read. So
  of each ball three cases of four are asked it, the two at rest and the
  one that sets `powered` alone, and the run prints how many it did not ask
  (`UNASKED`; 1,024 of 4,096 on 2026-11-30), refusing, asking nothing,
  where a pose left unasked holds `open` and `powered` unequal or a ball
  leaves more than one (`unasked_faults`);
- `trapdoor_settle`, 256 circuits of the settle grammar, 858
  configurations, each spine's end lamp a trapdoor, settled as the settle
  sweep's are, each twin its end trapdoor's `powered` flipped with `open`
  left as the signal has it, so the game answers it by setting `powered`
  alone. In one circuit in four (`STOOD_EVERY`, 64 of the 256) a dust of
  the first spine's line, dark at rest and lit thrown, stands on a top
  trapdoor in place of its stone: asked at rest as any other, and thrown,
  the model must not settle it -- the run refuses unless that dust and
  every cell it feeds come back unknown naming the trapdoor (`Unrefused`)
  -- and the game is asked one thing, whether the dust survives over the
  trapdoor open, which gate 2 holds false (`STOOD`).

Never asked, and held instead by the premises' digests and by the game runs
of the rule built on them, `HatchEntrance`'s: a trapdoor's neighbor update
where it moves `open`, its toggle by hand and its shape open, the ladder's
shape and the climb up an open trapdoor over a ladder
(`TRAPDOOR_PREMISES`: `TrapDoorBlock.neighborChanged`, `updateShape`,
`useWithoutItem`, `toggle` and `getShape`, `LadderBlock.getShape` and
`LivingEntity.trapdoorUsableAsLadder`, each printed new to the fixture by
the run that wrote it).

And two of the note block, classified by a table written out in the tool,
`GROUP8_FAMILIES`, with the phase-1 six where a settle circuit holds them
(`NOTE_FAMILIES`):

- `note_update`, 4,096 cells: 1,024 balls of radius 2 with a note block at
  the center, every other one quiet beside it (`NOTE_QUIET`), the cell over
  it a head, air or a block and the cell under it an instrument's block, a
  head or air, in all four of its `powered` and its `instrument` the one
  those give it or another (`NOTE_POSES`); asked of the center its six
  shape updates and `hasNeighborSignal` at every cell, and its neighbor
  update **only where the model reads it at rest**. Where `powered` would
  move, `NoteBlock.neighborChanged` writes it through
  `Level.setBlockAndUpdate`, which the grid does not answer, and a rise
  whose stored instrument is a head's, or under air, sounds the note first
  through `Level.blockEvent`, which it refuses; so the run counts the cases
  at rest, rising and falling by the model's reading and prints the three
  (`NOTE_UNASKED`; on 2026-12-11, 2,048 asked at rest, 1,302 rising and 746
  falling left unasked), refusing before it asks anything where they do
  not sum to the cases or match the draw, or where either `powered` pose
  rests in fewer than a quarter of its own cells (`note_faults`);
- `note_settle`, 256 circuits, 768 configurations, each a floor lever,
  dust and a repeater powering a note block on an instrument's block, a
  second note block beside it reading it, a repeater behind it reading it
  and a lamp: at rest, thrown, and a twin, its **lamp** flipped, never a
  note block, since a note block flipped away from rest is a pose the grid
  does not answer.

Never asked, and held instead by the premises' digests and by the game run
of the rule built on them, the `notes` family's: the note block's write --
`powered` set in the tick of its neighbor update, with no tick scheduled --
its `playNote` and its `triggerEvent` (`GROUP8_PREMISES`:
`NoteBlock.neighborChanged`, `playNote`, `updateShape`, `setInstrument` and
`triggerEvent`). A model that misread the signal would ask a changing pose,
which the grid refuses naming the case, so the signal reading is held in
full; the instrument is held by the shape updates.

And three of the rails, classified by `GROUP10_FAMILIES`, none of them
ever a waterlogged rail's update, which schedules the water's tick:

- `rail_update`, 4,096 cells: 2,048 balls of radius 2 with a powered or an
  activator rail at the center in each straight shape and slope, stored
  unpowered and powered, the cells its chain looks at rails of both blocks
  powered and not, in line and across, the rest blocks of redstone, levers
  on blocks, conductors and air; asked of the center its six shape
  updates, `hasNeighborSignal`, its chain forward and back
  (`PoweredRailBlock.findPoweredRailSignal` at depth 0, the probe's
  `chain` question) and whether it survives at every cell, and its
  neighbor update **only where the model reads it at rest or removed**.
  Where `powered` would move, `PoweredRailBlock.updateState` writes it
  through `Level.setBlockAndUpdate`, which the grid does not answer; so
  the run counts the cases at rest, removed, rising and falling by the
  model's reading and prints them (`RAIL_UNASKED`; on 2026-12-14, 2,269
  asked their neighbor update, 1,827 at rest and 442 removed, and 1,039
  rising and 788 falling left unasked), refusing before it asks anything
  where they do not match the draw or where either stored pose rests in
  fewer than a quarter of its own cases (`rail_faults`), and gate 2 holds
  that reading to the game's own signal and chain answers
  (`rail_update_faults`);
- `rail_settle`, 256 circuits, 768 configurations, each a floor lever
  beside the first of a run of 1 to 12 powered or activator rails, a
  quarter of the longer runs broken by a rail of the other block, a plain
  rail or a rail across the line: at rest, thrown, and a twin, the run's
  last rail's `powered` flipped, every rail asked `hasNeighborSignal` and
  its chain, from which the game's `powered` follows, the ninth past the
  one the lever feeds unpowered;
- `rail_turn`, every state of the four rail blocks, 92 by the registry,
  the waterlogged among them, each asked `BlockState.rotate` by the three
  turns and `mirror` by the two (the probe's `turn` question), which read
  no level: the game's turn held to the schematic vocabulary a frame turns
  a rail by.

Never asked, and held instead by the premises' digests and by the
`stations` family's game run, where a stop's `powered` is read in the tick
of the press: the powered rail's write (`GROUP10_PREMISES`:
`PoweredRailBlock.updateState`, `findPoweredRailSignal`,
`isSameRailWithPower`, `rotate` and `mirror`, `BaseRailBlock.neighborChanged`,
`shouldBeRemoved`, `canSurvive`, `updateShape`, `rotate` and `mirror`,
`RailBlock.updateState`, `rotate` and `mirror`, and `DetectorRailBlock.rotate`
and `mirror`), and `RailBlock.updateState`, which no sweep asks.

And one of the TNT, the later track's eleventh group's, classified by
`GROUP11_FAMILIES` (`TntBlock` is `"tnt"`):

- `tnt_update`, 4,096 cells: 2,048 balls of radius 2 drawn as a bulb
  update ball is, every other one quiet beside its TNT (`TNT_QUIET`), each
  with a TNT at its center stable and unstable; asked of the center its six
  shape updates and `hasNeighborSignal`, and its neighbor update **only
  where the model reads it at rest**, no neighbor signal reaching it.
  Where one does, `TntBlock.prime` acts only on a `ServerLevel`, which the
  grid is not, and takes the block away through `Level.removeBlock`, so the
  grid would answer `none` where the game primes it. The run counts the
  cases at rest and primed by the model's reading and prints them
  (`TNT_UNASKED`; on 2026-12-20, 1,388 asked their neighbor update and
  2,708 a neighbor signal reaches left unasked), refusing before it asks
  anything where they do not match the draw or either is under a quarter
  of the cases (`tnt_faults`, `TNT_REST_SHARE`), and holds the TNT's rest
  rule to the signal the game is asked, at rest where none reaches it and
  `"primed"`, taken away, where one does (`_tnt_rule_fault`); which cases
  go unasked follows from `has` alone, which gate 1 holds to the game at
  every case.

Never asked, and held instead by the premises' digests and by the
`bombers` family's game run, where exactly one charge is primed under the
landing in every copy: the TNT's priming (`GROUP11_PREMISES`:
`TntBlock.onPlace`, `neighborChanged`, `prime` and `wasExploded`, and
`PrimedTnt.tick` and `explode`, its fall and its blast). `onPlace`, which
a moving piston's landing runs, is asked by no sweep.

**What stops it.** Every answer of every case is compared token for token
(gate 1), the first 30 disagreements (`LISTED`, more than one a sweep,
so a run in which every sweep moved names every one) printed with the
case's cells; a hand
case whose stated answer the game does not give, a configuration the model
settled that the game does not find at rest, or a twin it does (gate 2); an
analog answer of a committed case, of a container a comparator reads by the
formula alone, that the formula over the case's tile as the game loads it
does not give -- the arithmetic held to the game apart from the comparator
that reads it (gate 3); and, while the game asked is the one the committed
fixture was asked of, a phase-1 sweep that does not come out as that
fixture holds it -- its record and every committed case read back -- the
sweep and the first thing that parted named (gate 4). Gate 4 refuses a
sweep the committed fixture does not hold, but for one
`fixtures/redstone_cases.py`'s `NEW_SWEEPS` names, which it prints as `gate
4: the sweep <name> is new: the committed fixture does not hold it yet`:
that let the two sensor sweeps be written on 2026-11-30 and the two
trapdoor sweeps later that day, and `NEW_SWEEPS` was empty after each
write, every one of the fourteen held as committed, until it named the two
note sweeps on 2026-12-11, and was empty again once the write of that day
had vendored them, all nineteen held; it named the three rail sweeps of
the later track's tenth group until the write of 2026-12-15 vendored
them, and has been empty since, all twenty-two held.
Each writes nothing
and exits 1. The game asked must be the one the generated tables were
written from -- the block facts, and the item registry, which sizes every
stack the sweeps draw -- so after a game update `generate_item_registry.py`
runs first. Each ported method's bytecode, rendered symbolically, is
digested, and a change from the committed fixture is printed, never a
gate: the sweep is the gate.

**It writes `fixtures/redstone.json` and nothing else**, and only after full
agreement: the first case of every stratum of each sweep, then cases in
order up to the sweep's cap (`CAPS`: wire shapes 256, signals 256, updates
512, settle 12 circuits, analog 64, item updates 96, containers 40,
item_settle 3 circuits raised as far as 5 where three do not cover every
feature, sensor updates 100, sensor_settle 30 circuits, trapdoor updates
96, trapdoor_settle 12 circuits; the hand sweeps whole), 1,704 cases in
all -- phase 1's 1,108, phase 2's 292, the sensor sweeps' 170 and the
trapdoor sweeps' 134 -- read back, answered again and composed again
byte for byte, and written atomically; the game's `logs/` stays in the
temporary directory it runs in. Exit 0 when every answer agrees, written,
or with `--check` nothing written; 1 for a disagreement or a gate; 2 when
the game side refused -- a read of the world, the wire's guard left down, a
state the game does not have, a tile its loader makes nothing of -- or the
run failed, or the version or DataVersion is another game's. Exits 1 and 2
write nothing. On 2026-11-24, at a load of 6 to 7, `--check`, the write and
the same again took 25.4 s, 25.8 s and 25.6 s, the game answering in 5.8 to
6.0 s of each and the model in about 6 s, over 56,849 cases and 1,425,496
answers, every one agreeing; the write took the file from 1,462,171 bytes
to 1,836,200, and the third run wrote those bytes again, since the probe
writes whatever it composes. A development `--check` the same day at a
load of 8 to 9 took 31 to 33 s, and one on 2026-11-28 took 26 s, agreeing
on every case. On 2026-11-29, over the model as phase 3 left it,
`--check` took 26.7 s, the game answering in 6.9 s, every case agreeing,
and composed 1,836,375 bytes, the file as phase 3 left it; nothing was
written. On 2026-11-30, with the two sensor sweeps, `--check` took 51.5 s
and the write after it 36.4 s, the game answering 61,527 cases in 7.9 s and
10.1 s, every answer agreeing, gate 4 printing the ten committed sweeps as
committed and the two new ones as new; the write took the file from
1,836,375 bytes to 2,542,595, about 700 KB where the design had estimated
200. Later that day, with the two trapdoor sweeps, `--check` took 32.5 s
and the write after it 32.2 s, the game answering 66,481 cases in 6.9 s
and 6.5 s, every answer agreeing, gate 4 printing the twelve committed
sweeps as committed and the two new ones as new, 1,024 trapdoor updates
not asked and the 64 stood-on circuits refused by the model and answered
false by the game; the write took the file from 2,542,595 bytes to
2,789,469, about 247 KB where the design had estimated 300. On 2026-12-01,
after the core set's third group had vendored its families, `--check` took
47.3 s at a load of 9 to 14, the game answering in 10.3 s over a grid
level overriding 224 methods of `Level`, every one of the 66,481 cases of
the fourteen sweeps as committed; nothing was written. On 2026-12-09, with
the later track's fifth group's three sweeps of the lectern and the waxed
copper bulb (`lectern_analog`, 2,400 cases; `lectern_settle`, 768
configurations of 256 circuits; `bulb_update`, 4,096 cells), `--check` took
35.3 s and the write after it 35.3 s, the game answering 73,745 cases over
the seventeen sweeps in 7.9 s over the grid level, every answer agreeing,
gate 4 printing every sweep as committed -- the working tree's file
already held the three, written while the sweeps were built -- and the run
printing what it left unasked: 1,024 trapdoor updates as
before, and every bulb's neighbor update, 1,370 of whose 4,096 poses rise
and would flip, 678 fall and 2,048 rest; and that `LecternBlock.getSignal`
is gone from the game's premises and `isSignalSource` and `ownSignal` new
to them, each decided by the sweep. The file stands at 3,648,487 bytes, a
sample of 2,064 cases, 859,018 bytes more than the core set left it, where
the group's design had estimated about 260 KB. On 2026-12-10, at 26.4, the
write took 34 s, the game answering all 73,745 cases in 7.9 s over a grid
level overriding 232 methods of `Level`, every answer agreeing; gate 4,
which holds the sweeps only to a fixture of the game asked, had none, the
committed one being 26.3's. The run printed the same cases unasked as on
2026-12-09; that `DaylightDetectorBlock.updateSignalStrength` had changed
since the fixture, which no sweep asks, so the rules' game runs decide it
(the night lights and the daylight clock passed at 26.4 in every case);
and that `LecternBlockEntity.loadAdditional` and
`DefaultRedstoneWireEvaluator.updatePowerStrength` had changed, each
decided by the sweep. It wrote the file at 3,648,487 bytes again, its
2,064 cases naming 26.4. On 2026-12-11, with the later track's eighth
group's two sweeps of the note block (`note_update`, 4,096 cells;
`note_settle`, 768 configurations of 256 circuits), `--check` took 37 s,
the game answering 78,609 cases over the nineteen sweeps in 8.5 s over a
grid level overriding 232 methods of `Level`, every answer asked agreeing,
gate 4 printing the seventeen committed sweeps as committed and the two
note sweeps as new; the run printing what it left unasked -- 1,024
trapdoor updates and every bulb's neighbor update as before, and of the
note block's 4,096, 1,302 rising and 746 falling, 2,048 asked at rest --
and that the note block's five premises were new to the fixture: the
sweep decides `updateShape` and `setInstrument`, asks `neighborChanged`
only in part, and asks neither `playNote` nor `triggerEvent`, which the
rules' game runs decide. It composed 3,852,977
bytes and wrote nothing. The write after it, the same day, took 36.9 s,
the game answering in 8.1 s, every answer asked agreeing and the same
cases unasked, and wrote the file at 3,852,977 bytes, a sample of 2,216
cases: 80 of `note_update` over 72 strata and 72 of `note_settle`, 24
circuits over 37 strata. `python tools/probe_level.py --version 26.4
--older 26.3 --older 26.2 --check` then asked the 672 re-asked cases inside
the test server, every answer as committed, in 36.8 s. On 2026-12-14, once
the later track's ninth group had given `item_routes` a dropper's pass --
an edge never judged, designed round and asked of no sweep -- `--check`
took 41 s, the game answering all 78,609 cases again, gate 4 printing the
nineteen sweeps as committed, and wrote nothing. Later that day, with the
later track's tenth group's three rail sweeps (`rail_update`, 4,096
cells; `rail_settle`, 768 configurations of 256 circuits; `rail_turn`, 92
states), `--check` took 37 s, the game answering 83,565 cases over the
twenty-two sweeps in 7.9 and 8.0 s over the same grid level of 232
methods in two runs, every answer asked agreeing, gate 4 printing the
nineteen committed sweeps as committed and the three rail sweeps as new;
the run printing what it left unasked -- 1,024 trapdoor updates, every
bulb's neighbor update and the note block's 1,302 rising and 746 falling
as before, and of the rail's 4,096, 2,269 asked their neighbor update,
1,827 at rest and 442 removed, and 1,039 rising and 788 falling -- and
that the rails' premises were new to the fixture: the sweeps decide all
but `BaseRailBlock.neighborChanged` and `PoweredRailBlock.updateState`,
which they ask only in part, and `RailBlock.updateState`, which none
asks, so the rules' game runs decide those. It composed 4,038,877 bytes
and wrote nothing. The write, on 2026-12-15 (`python
tools/probe_redstone.py --version 26.4`), took 38 s, the game answering in
8.0 s, every answer asked agreeing and the same cases unasked, and wrote
the file at 4,038,877 bytes, a sample of 2,480 cases: 100 of
`rail_update` over 64 strata, 72 of `rail_settle`, 24 circuits over 16
strata, and all 92 of `rail_turn` over 18; its `--check` after it took
40 s, every sweep as committed, and wrote nothing. On 2026-12-20, with
the later track's eleventh group's `tnt_update` (4,096 cells), `--check`
took 61 s, every answer asked agreeing over 87,661 cases in twenty-three
sweeps, gate 4 printing the twenty-two committed sweeps as committed and
`tnt_update` as new, the run printing that the TNT's premises were new to
the fixture -- `TntBlock.neighborChanged`, which the sweep asks only in
part, and `onPlace`, `prime`, `wasExploded`, `PrimedTnt.tick` and
`explode`, which none asks, so the rules' game runs decide those -- and
composed 4,067,918 bytes and wrote nothing. The write (`python
tools/probe_redstone.py --version 26.4`) took 68 s, every answer asked
agreeing and the same cases unasked, and wrote the file at 4,067,918
bytes, a sample of 2,544 cases, 64 of `tnt_update` over 8 strata; its
`--check` after it took 79 s, the game answering in 18.7 s over the same
grid level of 232 methods, every sweep as committed, and wrote nothing.
`python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2
--check` then took 81 s, every answer as committed. Later that day, at
26.4.1 (`python tools/probe_redstone.py --version 26.4.1`), every answer
asked agreed over the 87,661 cases, the fixture's 2,544 as committed and
its stamps alone moved, 4,067,922 bytes. Phase 1's runs, over its five sweeps alone, took
17 to 19 s on 2026-11-23, the game answering in about 5 s; one that evening
at a load average of 25 to 33 took 77 s.

## The level stage: `probe_level.py`

```bash
python tools/probe_level.py --version 26.4.1 [--older 26.4 --older 26.3 --older 26.2] [--check] [--keep]
python tools/probe_level.py --version 26.4.1 --grid [--dump DIR]
```

`heaton_voxel.craft.motion` ports three things of the game's piston code
line by line -- `PistonBaseBlock.isPushable`, `PistonStructureResolver` and
a piston's quasi-power -- and `craft.redstone` a piston's and an arm's
updates. Each takes a `Level`, of which `isPushable` reads only its floor,
its top and its world border, and the resolver only its blocks and
`isPushable` (javap, 26.3). So the questions are asked through the signal
model's own Java, `gametest/RedstoneProbe.java`, three ways, each answered
by the model through `fixtures.level_cases.answer`, the one adapter the
tests read the committed sample through too:

- **over the grid**, the probe's generated `Level`, with no server, its
  floor, height and border the ones an exchange's `level.txt` states;
- **through the recorder**, inside the game's own test server: a `Level`
  that hands the dimension's own `ServerLevel` its reads and records its
  writes without making them, so a case placed in the server as an offline
  write is asked exactly the questions the grid was;
- **of the `ServerLevel` itself**, for each question that writes nothing.

The server half runs in one launch: the sweep kind `asks` of
`gametest/Bench.java`, which hands it by name to `gametest/LevelStage.java`,
which hands each exchange to `RedstoneProbe.serve`. Not asked: what a
travel moves once it starts, any tick, any entity -- a level that records
writes and withholds them would answer a travel's later reads with the
states it had already replaced (`moveBlocks`), so the travel is held by the
game's own runs of the machines (`probe_machines.py`'s gate 8), never here.

**The sweeps**, drawn as the signal model's probe draws them, so every run
asks the same cases:

- `pushable`: every block state the game has, alone at the origin with
  nothing placed, asked six push directions, breaking allowed or not, the
  piston facing the push or its opposite -- a virtual sweep, placed nowhere,
  `isPushable` taking the state as an argument;
- `rows`: one state of each push signature at the overworld's and the
  nether's floor and top and one cell past each, and at the four edges of
  the default border and of a border five wide, which only the grid is
  asked;
- `resolver`: 20,480 configurations round a piston at the origin, in four
  parts -- 5 x 5 x 5 cubes filled at random, slime and honey blobs grown
  from the cell the resolver starts at, strips fifteen long so a line
  reaches the limit of twelve, and U shapes built to walk a line into a
  cell already listed -- each asked `resolve` extending or retracting and
  compared on the result and on both lists in order, whether or not it
  resolved. A case is `reordered` where the pushed list the model gives is
  not the one it gives with `redstone._Resolver.reorder` swapped for a
  method that leaves the list as it stands; the run prints how many of the
  extending U shapes are, and refuses under 256 of them;
- `piston`: 4,096 pistons and arms among sources of power and the motion
  pool, asked quasi-power, the neighbor update, the six shape updates and,
  of a retracted piston, `resolve`; of an arm, `survives`;
- `hand`: 48 cases written down whole with the answers expected, each
  naming a twin that must answer a question they share otherwise, among
  them `a_line_that_meets_its_own_list`, the one hand case whose line meets
  a cell already listed, beside its twin with the block it meets taken
  away, and two that ask what the model says of a moving piston standing
  in the way.

**The gates.** L1: every answer of every case, the game's over the grid
against the model's, token for token, the first 20 disagreements printed
with the case's cells. L2: each hand case's stated answers are the game's,
and a case and its twin answer a question they share otherwise; then each
sweep's required strata must hold a case, and the reordered stratum its
floor. L3: every answer through the recorder is the grid's -- for a
re-asked case of `fixtures/redstone.json`, the committed answer -- token
for token, and every answer of the `ServerLevel` itself is the grid's less
its `+saw:` parts, which only a recorder can note. L4: the server answered
every case and question sent, its levels' floors, tops and borders are the
exchanges', and the game's count of block states is the `pushable`
sweep's. L5: while the fixture the run would replace is of the game asked,
every sweep it holds comes out as committed. L6: the composed text read
back, every committed case answered again by the model, and composed again
byte for byte. L7, below. Each piston method's bytecode, rendered
symbolically and digested, is printed where it changed since the committed
fixture: informational, never a gate.

**An older game** (`--older VERSION`, repeatable). `isPushable` reads three
values of a state -- its push reaction, whether it is unbreakable
(`getDestroySpeed == -1`), whether it holds a block entity -- and an older
jar is asked them of every state it has, with no server, through a few
lines of Java kept in the tool (`OLDER_JAVA`, since `RedstoneProbe.java`
names the newest game's constants and does not compile against an older
one), its constants' names read through `OLDER_NAMES`. The blocks the older
`isPushable` refuses by name are read off that jar's bytecode and must be
the ones `OLDER_NAMED` lists for it -- for 26.2 obsidian, crying obsidian,
the respawn anchor and reinforced deepslate; for 26.3 none, read off its
jar on 2026-12-10, its `isPushable` naming no block but the pistons, whose
own branch it takes first, as 26.4's does; and for 26.4 none, read off its
jar on 2026-12-20, its `isPushable` the same -- and a version with no entry
is refused: `--older <v>: no table of the blocks <v>'s isPushable names;
read PistonBaseBlock.isPushable off its jar and add one`. Gate **L7**: every
state of the older game is a state `block_registry` has, every property at
a value its block takes and a property the newer game gave the block since
taken at its default, as the newer game loads the older state
(`_registry_state`; at 26.4, the jukebox's `playlist_mode`, without which
the gate refused the older games' jukebox states), and the answer `isPushable` takes from its three values is the
one the generated facts give it, the first 20 that part named. The fixture
records it under `older`; a write that does not ask an `older` game the
committed fixture holds is refused (`give --older <v>; nothing written`).

**It writes `fixtures/level_stage.json` and nothing else**, and only when
every gate holds: every hand case, the lowest index of every stratum of
`rows`, `resolver` and `piston` and then index order to its cap,
`isPushable` for every state as a table by block, each sweep's record, the
re-ask's and each older game's, composed in memory, read back and written
whole, or, as composed already, left alone; a driver file that changed
while the game was asked refuses. Its `drivers` name the digests of
`Bench.java`, `LevelStage.java` and `RedstoneProbe.java` and the protocol,
so a change to any of the three, a comment among it, is a rerun.
`--check` runs every gate and writes nothing; `--grid` asks the grid and the
model alone and writes nothing, ending "the test server was not asked:
nothing written"; `--dump DIR` asks the grid alone and compares nothing,
writing every case and the game's answers into a directory of `DIR`, which
must be outside the repository, so the game's answers exist before the
model does; `--keep` keeps the test server's work directory and the
exchanges. Exit 0 on agreement; 1 for a disagreement, a hand fault, a sweep
that moved or an older game that parts from the facts; 2 where the game
side refused or failed, the tables are stale, or the harness faulted. Exits
1 and 2 write nothing.

**Times measured** on 2026-11-29, every run through the game lock on an
18-core machine shared with other work, none of them waiting for it. Each
full run is five JVMs: the three grid worlds (the overworld's 60,503 cases,
the nether's 52 and `small`'s 104), one of the older game, and one test
server answering 61,227 cases -- the overworld's 60,503, the nether's 52
rows and the 672 re-asked -- in one batch. Making the cases takes about 4.5
s, 3.4 to 4.3 of it the resolver's, and the model answers in about 3.5.

| run | took | what ran |
| --- | --- | --- |
| `--grid --dump DIR` | 20.5 s | the grid alone, the game answering in 5.1, 4.1 and 3.8 s a world; 914,134 answers of 60,659 cases, 914 of the resolver's `reordered`, compared with nothing; 30 MB written in `DIR` |
| `--grid` | 24.2 s | the same, compared with the model: every answer agreed; nothing written |
| `--older 26.2` | 42.0 s | the grid worlds 5.1, 3.8 and 3.8 s, the server 12.7 s: 914,134 answers over the grid, 920,984 inside the test server, 887,888 of them of the `ServerLevel` itself, 914 `reordered`, 672 cases re-asked as committed, 32,366 states of 26.2; wrote `fixtures/level_stage.json`, 336,660 bytes |
| `--older 26.2` again | 41.6 s | the same answers; as composed already, nothing written |
| `--older 26.2 --check` | 40 s just after it, 36.5 s after the build's first review, 36.9 s after its second and 35.0 s over the model as phase 3 left it | the same answers each time, the server 10.8 to 12.8 s; 336,660 bytes composed, nothing written |
| `--older 26.2 --check`, 2026-11-30 | 48.5 s | over `fixtures/redstone.json` as the sensor sweeps' write left it: the same answers, the server 15.7 s, the 672 cases re-asked every one as committed; 336,660 bytes composed, nothing written |
| `--older 26.2 --check`, later on 2026-11-30 | 36.0 s | over `fixtures/redstone.json` as the trapdoor sweeps' write left it: the same answers, the server 11.8 s, the 672 cases re-asked every one as committed; 336,660 bytes composed, nothing written |
| `--older 26.2`, 2026-12-01 | 39.9 s | once `Bench.java` had its `random_tick` op: the same answers, the server 13.3 s, gate L5 printing every sweep as committed, the 672 cases re-asked every one as committed; wrote `fixtures/level_stage.json`, 336,660 bytes, of which only the `drivers` line's `bench` digest moved |
| `--older 26.2 --check`, later on 2026-12-01 | 42.7 s | after the four family runs of the third group: the same answers, the 672 cases re-asked every one as committed; 336,660 bytes composed, nothing written |
| `--older 26.2 --check`, 2026-12-09 | 33.3 s | over `fixtures/redstone.json` as the lectern and bulb sweeps' write left it: the same answers, the server 10.3 s, the 672 cases re-asked every one as committed; 336,660 bytes composed, nothing written |
| `--version 26.4 --older 26.3 --older 26.2`, 2026-12-10 | 37 s | at 26.4, over `fixtures/redstone.json` as its 26.4 write left it: the grid worlds' 62,620, 52 and 104 cases answered in 4.1, 3.0 and 3.0 s, the server's 63,344 in 10.6 s; 964,942 answers over the grid, 971,792 inside the test server, 938,696 of them of the `ServerLevel` itself, 914 `reordered`; 37,840 states and 908,160 push answers agreeing three ways, 20,480 configurations agreeing on the result and on both lists in order, the 672 cases re-asked every one as committed; 26.3's 35,723 states each answered as the facts answer it, none differing in the three values, and 26.2's 32,366, 8 differing in 4 blocks it names; gate L5 holding nothing, the committed fixture being 26.3's; `PistonBaseBlock.moveBlocks`, `PistonStructureResolver.<init>` and `reorderListAtCollision` printed as changed since the fixture, the sweeps deciding; wrote `fixtures/level_stage.json`, 337,828 bytes |
| `--version 26.4 --older 26.3 --older 26.2`, 2026-12-15 | 35 s | after the later track's tenth group's rail sweeps had moved `probe_redstone.py`, whose digest the fixture names: the grid worlds' 62,620, 52 and 104 cases answered in 3.9, 2.8 and 2.8 s, the server's 63,344 in 10.1 s; every answer and count as on 2026-12-10, 26.3's states none differing and 26.2's 8 in 4 blocks, gate L5 printing every sweep as committed, the 672 cases re-asked every one as committed; wrote `fixtures/level_stage.json`, 337,828 bytes, of which only the `drivers` line's `probe` digest moved |
| the same with `--check`, after it | 35 s | the same answers, the server 9.8 s; 337,828 bytes composed, nothing written |
| `--version 26.4.1 --older 26.4 --older 26.3 --older 26.2`, 2026-12-20 | -- | at 26.4.1: every sweep agreeing three ways, the 672 cases re-asked as committed, and 26.4's states, under `OLDER_NAMED`'s new entry for it, `()`, each answered as the facts answer it beside 26.3's and 26.2's; wrote `fixtures/level_stage.json`, 337,983 bytes |

## The item registry: `generate_item_registry.py`

```bash
python tools/generate_item_registry.py --version 26.4.1 --also 26.4 --also 26.3 --also 26.2 [--check]
```

`heaton_voxel.craft.iteminfo` refuses an item, an entity type, a block
entity type or a data component the game lacks, or never keeps where it
would be written, by the tables of the generated
`heaton_voxel/craft/item_registry.py`, and this is where they come from.
For each game named -- `--version`, the game the registry is written from,
which must be the one `block_registry.py` was written from (after an update,
run `probe_block_shapes.py` first), and each `--also`, an older game read
for what it lacks -- it runs two things, each in a temporary directory of
its own, since the game writes `logs/` into its working directory: the
game's own data generator (`net.minecraft.data.Main --reports`, whose
`reports/registries.json` lists every built-in registry and whose
`reports/<namespace>/components/item/` holds every item's default
components, `minecraft:max_stack_size` among them), and a few lines of Java
against the jar (`ItemRegistryProbe`, through the launcher's own runtime)
for what no report says -- the data components and entity types the game
never saves and the item each block makes -- with every key of the five
registries read besides, so the two readings are held to each other id for
id. A reading half read is refused, as is a block list other than
`block_registry.py`'s for the game the registry is written from.

It writes `fixtures/items.json`, every game's answers, and then the module,
each composed in memory, held to the answers, written whole to a temporary
file beside its target and renamed over it; for the game the module was
last written from, nothing is written unless every top-level statement of
the module and every key of the fixture comes out as it stood and every old
answer reads back, so a later version adds a fact as a new statement and a
new key. `--check` composes and compares and writes nothing: exit 0 where
both files are already as composed, 1 where either would change; a refusal
exits 1 too, naming its cause. On 2026-11-24 the write, the same again and
`--check`, for 26.3 with 26.2, took 11.6 s, 12.0 s and 11.8 s, four JVM
launches each (the data generator and a few lines of Java, on each game);
the first wrote `fixtures/items.json` (148,599 bytes) and the module
(92,563), the second printed "every file already as composed: nothing
written", and `--check` exited 0. On 2026-12-10 it was run for 26.4 with
26.3 and 26.2 (`--version 26.4 --also 26.3 --also 26.2`), once
`probe_block_shapes.py` had written the block registry from 26.4, and
wrote `fixtures/items.json` (222,584 bytes) and the module (96,670): 26.4's
1,685 items, 163 entity types, 49 block-entity types and 123 components.
On 2026-12-20 it was run for 26.4.1 with 26.4, 26.3 and 26.2
(`--version 26.4.1 --also 26.4 --also 26.3 --also 26.2`), and found
26.4.1's registry 26.4's, the same 1,685 items, 163 entity types, 49
block-entity types and 123 components; it wrote `fixtures/items.json`
(296,575 bytes), 26.4's section added, and the module (96,899).
`generate_block_defaults.py` sets no working directory, so it leaves the game's `logs/` where it is run,
ignored at the repository's root by `.gitignore`.

## The contents probe: `probe_contents.py`

```bash
python tools/probe_contents.py --version 26.4.1 --version 26.4 --version 26.3 --version 26.2 [--check]
    [--skip-entities] [--replace NAME ...] [--keep]
```

`heaton_voxel.craft.contents` writes what a block entity or an entity holds
exactly as the game would store it -- each kind's empty block entity, read
from the game at every DataVersion probed, with the intent laid over it --
and this is where those empties, and every case of the corpus
(`fixtures/contents_cases.py`), are read. It runs one Java source file,
`ContentsProbe`, against each installed jar, oldest first, each in a
temporary directory of its own, in a bare bootstrap with no server: the
game's own data pack binds the tags, the lookup a world is made with binds
the item components, and every block entity is loaded as a chunk's is
(`BlockEntity.loadStatic`'s body, with a collector in its logger's place, so
every problem the game reports is kept beside its case) and saved as a
chunk saves it. Each game is asked every kind's empty block entity on every
block of it, loaded and saved twice, its slots and how a hopper's route
meets it; every case and witness, loaded and saved twice, with what a
comparator reads of it; every stack through `ItemStack.CODEC`, and every
item at 1 and at its most; and a comparator sweep over containers of each
kind. The newest game alone is asked every older game's own save of each
case, put in a chunk of that game's DataVersion and turned by the newest
game's chunk fixer as `ChunkMap` turns a stored chunk, the context the game
gives it included. Unless `--skip-entities`, the newest game is asked too,
inside its own test server, about item frames, minecarts and paintings --
the sweep kind `entities` of `gametest/Bench.java`, through
`game_harness.run` -- whose answers name that driver by its sha256: so the
probe reruns after any change to `Bench.java`.

Twelve gates hold the run, each naming every fault it finds: C1 the games
each run names; C2 the tags and components bound; C3 every kind registered
and taken by every block of it; C4 each kind's empty block entity a fixed
point; C5 every block-entity case kept as given -- every key and value, the
save the kind's empty laid with what was given, a fixed point, no problem
reported, what a comparator reads `signal()`'s; C6 every stack, its most the
item registry's, and the plain sweep; C7 every comparator reading the static
model's, and the least total each level is read at `redstone.least_count`'s;
C8 the newest game's fixer over every older case, recorded as `carried`;
C9 every entity case as C5 holds a block entity, with its placement; C10
every witness still showing what the refusal it backs guards against; C11
every section of the committed fixture, where it names the same games,
coming out as it stands, but the driver's digest and the answers of the
cases `--replace` names; and C12 the composed module, run and handed to the
values, giving back every case and saying none of the words the word scan
bars. Only when every gate holds are `fixtures/contents.json` and
`heaton_voxel/craft/contents_facts.py` written, the fixture first and the
module last, as `probe_block_shapes.py`'s `write_all` writes; a file
already as composed is left alone. `--check` runs, gates and composes
everything and writes nothing, and exits 1 naming each file whose
composition differs from the file as it stands. Exit 0 when every file is
as composed, written now or already so; 1 when refused, every fault printed
and nothing written; 2 when the command line cannot run -- fewer than two
games, two at one DataVersion, one not installed. On 2026-11-24 the write,
the same again and `--check`, for 26.3 with 26.2, took 10.4 s, 10.2 s and
10.4 s, three JVM launches each -- the probe on 26.2, the probe on 26.3
with the fixer's asks, and one test server for the entity sweep, about 4 s
of it -- each printing "the games answered in 10 s". The first wrote
`fixtures/contents.json` (73,215 bytes: 38 block-entity cases at each
game, every one carried by the newest game's fixer, 8 stacks, 354 signal
rows, 8 witnesses and 18 entity cases) and `contents_facts.py` (12,885
bytes, naming `Bench.java`'s digest); the second wrote nothing, and
`--check` exited 0. On 2026-11-29, over the code as phase 3 left it, with
the entity cases read through `Bench.java` `685e694d4d15`, `--check` took
10.9 s, printing "the games answered in 11 s" and "every committed answer
as it stood"; nothing was written. On 2026-12-01, once the core set's
third group had given `Bench.java` its `random_tick` op, the write took
9.8 s, printing "the games answered in 9 s", "the driver's digest moved:
685e694d4d15... to 5bcb6cdd1e74..." and "every committed answer as it
stood": of `fixtures/contents.json` only its `bench` line moved, and of
`contents_facts.py` only its `BENCH`. On 2026-12-09, over the code as the
later track's fifth group left it -- the lectern's cases, a written and a
writable book at the codecs' bounds, and the painting's entity cases among
the corpus -- `--check` took about 10 s and the run after it 9.9 s, each
printing "the games answered in" 10 s and 9 s and "every committed answer
as it stood": 18 kinds on 40 blocks at each game, 54 block-entity cases at
each, every one carried by the newest game's fixer, 8 stacks, 354 signal
rows, 10 witnesses and 50 entity cases through `Bench.java`
`5bcb6cdd1e74`; every file already as composed, nothing written, since the
group's first run had written both on 2026-12-03 before it stopped short.
On 2026-12-10, at 26.4 (`--version 26.4 --version 26.3 --version 26.2`),
the run took 12.85 s, three games answering in 12 s: 18 kinds on 40 blocks
at each of 4903, 5023 and 5136, 54 block-entity cases at each, 26.4's fixer
carrying all 54 from 4903 and all 54 from 5023, 8 stacks, the plain sweep
1,536, 1,657 and 1,685 items, 354 signal rows, 10 witnesses and 50 entity
cases at 5136 through `Bench.java` `5bcb6cdd1e74`; gate C11 had no
committed fixture of those games to hold it to ("every answer is new").
It wrote both files: `PROBED_VERSIONS` `(4903, 5023, 5136)` and
`ENTITY_VERSIONS` `(5136,)`, so an entity is written only at 26.4's
DataVersion from then on. `fixtures/contents.json` then stood at 152,245
bytes and `contents_facts.py` at 16,376. On 2026-12-11, with the later
track's eighth group's rocket cases -- 28 dispensers holding firework
rockets: no star at each flight, one star of each shape, a fade, a trail
and a twinkle, three stars, a stack of 64 and each of the sixteen colors
-- and two witnesses, a flight of 256 and a 257th star each dropped
(`w.flight_past_byte`, `w.stars_past_cap`), the same command, its `--check`
first exiting 1 on the two files it would change, took 13 s: 18 kinds on
40 blocks, 82 block-entity cases at each of 4903, 5023 and 5136, 26.4's
fixer carrying all 82 from each, 8 stacks, the plain sweep 1,536, 1,657
and 1,685 items, 354 signal rows, 12 witnesses and 50 entity cases at
5136 through `Bench.java` `5bcb6cdd1e74`, unmoved. It wrote
`fixtures/contents.json`, 228,036 bytes, and `contents_facts.py`, 16,403,
its `COMPONENTS` gaining `minecraft:fireworks`.
On 2026-12-14, with the later track's tenth group's villager -- among
its cases a villager of each of the seven types, a taiga villager
holding a profession and a turn the game keeps (`villager.kept`), and a
plain and a chest minecart a sixteenth over a rail (`cart.on_rail`,
`cart.on_rail_chest`) -- and two witnesses, a
villager of a type the game lacks read as plains without a word and one
written without `CanPickUpLoot` holding `0b` (`w.villager_type`,
`w.villager_loot`), the same command, its `--check` first exiting 1 on
the two files it would change (13 s), took 12 s: 18 kinds, 82
block-entity cases at each game, 26.4's fixer carrying all 82 from each,
the plain sweep 1,536, 1,657 and 1,685 items, 354 signal rows, 14
witnesses and 60 entity cases at 5136 through `Bench.java`
`65a6f7373fb8`. It wrote `fixtures/contents.json`, 240,008 bytes, and
`contents_facts.py`, 16,965, and its `--check` after it, 13 s, wrote
nothing. On 2026-12-20, at 26.4.1 (`--version 26.4.1 --version 26.4
--version 26.3 --version 26.2`), every case of the four games was kept and
every older one carried into 26.4.1's own, and the entity cases were read
at 5141 alone: `PROBED_VERSIONS` `(4903, 5023, 5136, 5141)` and
`ENTITY_VERSIONS` `(5141,)`, so from then on an entity is written only at
26.4.1's DataVersion, and refused at 26.4's. It wrote
`fixtures/contents.json`, 282,230 bytes, and `contents_facts.py`,
20,008. On 2026-12-23, for the later track's fourteenth group, its 27
livestock cases joined the entity sweep -- a chicken, a cow and a sheep,
adult and baby, each variant, the sixteen colors, shorn and not -- and one
witness, a chicken stored with no `variant`, which the game sets to the
temperate as it loads it (`w.chicken_variant`), with no witness of
`EggLayTime`, which the game draws at random each run. The same four
games, its `--check` first exiting 1 on the two files it would change (17
s), took 16 s: 18 kinds, 82 block-entity cases at each game, every one
carried, 354 signal rows, 15 witnesses and 87 entity cases at 5141, each
kind's empty entity read, a chicken's and a cow's holding the game's
`sound_variant`, every committed answer as it stood. It wrote
`fixtures/contents.json`, 307,318 bytes, and `contents_facts.py`, 21,402.

## The machines as schematics: `make_machine_pack.py`

Writes the machine catalog for somebody who does not use Python: one Sponge
`.schem` a machine, for the Heaton Voxel app's **Import…**, and
`Machines.html`, one page that needs nothing else, saying of each what it
does, how to work it, what to keep in mind and how many rows of it go into
the ground, beside a drawing with its controls marked.

```bash
python tools/make_machine_pack.py dist/HeatonVoxel-machines --zip
python tools/make_machine_pack.py --check
```

Each file is `Circuit.to_schematic` of a layout the game ran in all eight
turns and hands, stamped at the verdicts' own DataVersion, so a world older
than that refuses it. The iron farm's alone holds more than its rule lays:
its three villagers and its zombie. `Bomber` and `SpawnerGrinder` have no
file, and the guide says why: a paste makes none of `Builder.machine`'s
checks of the site, and those two are nothing without them.

`--check` pastes every file into a scratch world in each of the eight, by its
low corner as the app does, and holds what stands to `Circuit.verify`: 56
files, 448 pastes, about 10 s. On 2026-12-31, before the arithmetic unit
joined it, the pack was 55 files, and its 440 pastes were made through the
app's own `HeatonVoxel.dll` too and read back the same, with nothing among
them the game would not keep, and four of those pastes, turned and flipped,
were worked in the test server: the trading hall, the iron farm, the storage
hall and the 3x3 door.

A new rule needs an entry in `PACK` or a reason in `LEFT_OUT`;
`tests/test_machine_pack.py` fails until it has one.

## Reference builds

`roman_city/`, `secret_lab/`, `park/`, `lake/`, `frozen_lake/`,
`suburban_house/` and `yellow_tower/` hold the parts of real world builds
that the tests load, kept byte for byte as they were run. Craft's rules
were promoted out of these scripts, and the tests hold each rule to the
cells its script laid: a disc, a roof, a bench, a smoothing pass, a lake
bed. They are oracles, not tools: they were written against one person's
saves (some name `~/Library/Application Support/minecraft/saves/JeffWorld`
outright), and the scripts that imported them to build those worlds are not
published. Don't run them, and don't edit them: `tests/test_survey.py`
reads two of them by line number.
