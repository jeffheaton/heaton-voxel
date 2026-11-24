# tools/

Two kinds of script live here.

## Library tooling

These write or check files this repo commits. Most of them ask the game
itself, so they need a Minecraft Java Edition install and its launcher's
runtime.

| script | what it writes or checks |
| --- | --- |
| `generate_block_defaults.py` | `heaton_voxel/block_defaults.py` and `csharp/HeatonVoxel/Blocks/BlockDefaults.generated.cs`, from the game's own block report |
| `probe_block_shapes.py` | `fixtures/block_shapes.json`, `heaton_voxel/craft/block_facts.py` and `heaton_voxel/craft/block_registry.py`, from the jar: shapes, light, spawning, water, and how every state takes part in a redstone machine (signals, wire joins, pistons, analog signals, footing and the shape updates beside it, block entities, instruments, signal-reading classes), each refused where the run's own checks disagree with the game; composed in memory, held to what the committed tables answer as well as to their text, and written -- each file whole beside its target, then renamed over it, `block_facts.py` last -- only when every statement and section already there comes out byte for byte |
| `probe_redstone.py` | `fixtures/redstone.json`, written only when `craft.redstone` gives the game's own answer to every one of the questions it asks (below) |
| `probe_machines.py` | `fixtures/machines/<family>.json` and `heaton_voxel/craft/build/machines/proven.py`, from machines run in the game's test server, written only when every gate holds (the machine bench, below), and, with `--canned`, `fixtures/machines/canned/` |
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
each case's steps as plain JSON, launches the server once over them (the
JVM with a 4 GB heap, `-Xmx4G`), and reads back the JUnit report and one
result file per execution, holding the run to them (`check_run`): the
server's exit, one result and one report entry per execution, matched by
exact name, every fault the driver met, and the copies or clusters as
planned. Each test function writes a result file and always passes, so a
misbehaving machine is data and only a missing result is the harness
failing. Two protocols share the driver:

- **protocol 1**, phase 0's and kept as it ran: a `Case` is a structure the
  runner places itself, and one execution performs its steps on it;
- **protocol 2**, the bench's: a `CopiesCase` is a token test -- its
  instance names the jar's 1 x 1 x 1 `minecraft:empty` -- whose copies the
  driver places itself, as many as the plan lists, at absolute positions
  worked out before the launch, since the runner draws its own corner at
  random each launch and only planned positions can walk a layout through
  the hash classes; a `CalibrationCase` forces clusters of fresh chunks,
  stands mock players and times how long each cluster takes to pass the
  runner's readiness test; and a `SweepCase` is phase 3's level stage,
  refused by name until then.

```bash
python tools/game_harness.py --version 26.3 --smoke
```

runs the game's own `minecraft:always_pass` and says how long the server
ran, start to exit (4.2 to 4.8 s on 2026-11-23, and 9.8 s that evening at a
load average of about 30), the first thing to know on a new machine; it
keeps its work directory and prints where it is. Exit 0 when the server
exited 0 with a report, 1 otherwise.

Protocol 1 also runs what a session wrote, where it stands. On 2026-11-23
(the machine program's G7) `examples/lamp_switch.py` wrote a LampSwitch
into a copy of `fixtures/modern/`, padded with finished air chunks so the
writer's surroundings rule could read every chunk round it; the copy's
dimension was seeded into the test world (`run(seed=)`, which passes
`-Dheaton.bench.seed`), the machine's two chunks forced, a registered mock
player stood on its doorstep, and the lever pulled on and off. The game read
all 44 written cells as written and found them at rest, the lamp lit 2 ticks
after the pull and went dark 6 after the second -- the numbers
`amenities.json` holds for that turn -- and the box came back to its rest
state cell for cell. The server ran 5.0 s.

**The game writes `logs/` into its working directory**, and deletes and
recreates the universe it is given, so every run works in a temporary
directory of its own -- the pack, the inputs, the results, the universe, the
game's `logs/` and a `server.log` of the whole run, which a long run grows
to megabytes -- and removes it afterwards unless asked to keep it
(`probe_machines.py --keep`). The untracked `tools/logs/` is what a
one-off probe run from here on 2026-11-20 left behind, and is the owner's to
keep or remove.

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
- **`sweep`**: refused by name until phase 3.

**The pump.** Each execution is one `GameTestSequence` whose one event
throws until the execution has written its result; the sequence retries an
event that throws a `GameTestAssertException` on the next tick, so the pump
runs exactly once a tick, after every level has ticked, and puts nothing in
the runner's map of timed runnables, which runs those due on one tick in no
fixed order.

**The steps** (`game_harness.STEP_OPS`; cells relative to the layout's
`(0, 0, 0)`; a `label` echoed into every event a step makes): `snapshot`
every state and block entity of the box; `wake`, below; `record` a cell's
state and block entity; `wait_until` a cell holds a state, or a timeout past
the last stimulus; `watch` the first tick each of two conditions holds;
`use` a lever, `press` a button, `pulse` a redstone block for some ticks
then what stood there put back, `drop` an item entity at rest, and `time`
the overworld clock -- the stimuli, each copy's last stimulus the tick a
window counts from, and a use or press that finds no lever or button, or a
pulse at a block entity, recorded as not done, the machine's failure and
never the harness's;
`wait`; and `sample` cells in the background. `put`, `spawn`, `player` and
`random_tick` are reserved for the phases that bring them.

**The wake** gives every cell of the box, margin included, in `y, z, x`
order, a shape pass -- the state re-derived from its neighbors' shapes
(`Block.updateFromNeighbourShapes`), set with a full update where it
differs -- and then a neighbor pass, and records what changed at once, every
change of the next `settle` ticks with its tick, and the block and fluid
ticks still pending in the box. A machine at rest wakes with no change. An
observer is left out of the shape pass: `ObserverBlock.updateShape` starts a
pulse on any update from the side it watches, so a blanket pass would fire
every observer, while a real change still reaches one through its
neighbor's `setBlock`.

A guard reads the block and fluid ticks of every copy's chunks after every
call and faults any already past due, since a level drains at most 65,536
scheduled ticks a game tick and a copy's timing must not depend on the
others. Each result, `out/<id>#<run>.json`, is compact JSON written whole:
a header (`protocol`, `id`, `run`, `mode`, `game`, `data_version`,
`features`, `disabled`, `dimension`, `test_origin`, `environment`), every
harness fault, the players, the await, and per mode the copies -- each with
its hash and the wire evaluator's set as the game iterated it at its
reference -- or the clusters.

### `probe_machines.py`

The steward's tool: it compiles the cases, plans where every copy stands,
runs the harness, judges every copy, holds the whole run to seven gates, and
only then writes. A fault anywhere stops the run with every other fault
listed, and nothing is written.

**What it runs.** `--family bench` is the harness's own self-tests, each
with what it must come out as: `bench.lamp_line` in all eight turns and
hands, its twin with the repeater turned round, an observer at rest under
the wake (`bench.observer_rest`) and one the wake makes fire
(`bench.observer_fires`), and `bench.locational`, two pistons racing for one
cell, which must split by site exactly as the hash model says. `--family
parts` is `craft.build.machines.rigs`, the 54 rig cases, rigs and twins
together, in the identity frame. `--rule NAME` is a catalog rule's samples,
all its cases in all eight turns and hands (`--rule LampSwitch`), or every
case whose rule id is NAME (a rig, `bench.lamp_line`, `lamp_switch`),
`--facing` and `--mirrored` narrowing its frames; `--family` of a catalog
family runs that family; `--all` runs every family.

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

**Judgment.** Each copy is normalized to its trace -- what the game did at
each scenario tick, at the layout's cells, its position and the run's
identity left out. A copy holds when every assertion of the scenario holds,
every lever or button it worked was there, and its wake changed exactly the
cells asked. A case passes when every copy of every execution held and their
traces are one (several where a case may differ by chance, as with a dropped
item), varies when every copy held but traces that must be one split, and
fails otherwise. The play table is every property a passing case changed
after its wake, less the build's own (`scenario.NEVER_PLAY`).

**What stops it**, every fault of every gate gathered before it stops:

1. the harness: `check_run`, and the dimension, the bench's game rules, the
   clock (6000) and clear weather as each test recorded them, and every copy
   the plan stood judged, so a verdict's launches, repeats and copies are
   the runs there were;
2. placement: every copy's hash, class and wire-set order as the model says,
   and its placed snapshot the layout in its margin state for state, a
   structure void read as the air the game leaves there;
3. expectations: a bench or parts case whose verdict is not the one it
   expects, `bench.locational` not split as predicted, and in any family a
   case expected to fail in which any copy held. A catalog case expected to
   pass that fails is no fault: it is vendored as the fail it is and printed
   first, under "findings";
4. calibration: the bench's own calibration launches no longer supporting
   `PLAYER_REACH`;
5. same game, same case: a committed case of the game being run whose
   verdict or trace moved, unless `--replace RULE:FACING[:mirrored]:SCENARIO`
   names it;
6. one game, one driver: every fixture composed naming one game, one
   DataVersion, one set of feature flags, one `Bench.java` digest and one
   protocol -- so a change to the driver is a rerun of every family;
7. readback: the composed `proven.py` imported answering every composed case,
   its play table the union of the fixtures', and its text, names included,
   free of the words `tests/test_machine_words.py` bars.

Before any launch it refuses a case the protocol cannot run -- a layout
brought in at another DataVersion than the running game's, and outside the
bench a layout holding a piston, whose footprint phase 3's motion model
computes -- and a plan no stand of players covers; every case is built at the
running game's DataVersion, so a new game's first run needs no hand edit of
`proven.py`.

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
`fixtures/machines/canned/`, the input the parser tests read with no game.
Exit 0 when written, or when a development run met no fault; 1 when refused.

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

## The signal model's probe: `probe_redstone.py`

```bash
python tools/probe_redstone.py --version 26.3 [--check]
```

`heaton_voxel.craft.redstone` ports the game's signal code for five
families -- dust, the repeater, the two redstone torches, the lamp and the
lever -- and a port is only a reading of the bytecode, so this asks the
bytecode itself. It runs one Java source file, `RedstoneProbe`, against the
installed jar through the launcher's own runtime, with no server. The
questions take a `Level` -- a wire's target strength, a diode's input, a
torch's, every `neighborChanged` -- which no server makes, so the Java
generates a subclass of `Level` at run time (`java.lang.classfile`),
allocates it without running a constructor, and overrides every method of
`Level` it may but the default methods of `SignalGetter`, `BlockGetter` and
`LevelHeightAccessor`, which are the game's own code under test: 224 methods
in 26.3. Each override answers blocks out of a grid, air elsewhere, records
the writes an update makes without making them, and throws on any other
read, so a method that reads more of a world than its blocks refuses the
run, naming itself. The fixture records it: `stages.getter.level` is
`"grid"`.

It asks 45,579 cases in five sweeps, drawn with `noise.cell_hash` so every
run asks the same: `hand`, 40 cases written down with the answers expected,
each beside its twin; `wire_shape`, 19,081 dust neighborhoods; `signal`,
8,192 balls of blocks, every local-power question asked at the center;
`update`, 16,384 cells of the five families, every shape and neighbor update
and its family's inputs asked; and `settle`, 512 circuits that are
feed-forward by construction, each settled by the model at rest and with
each lever thrown, 1,882 configurations the game is asked whether every
family cell sits at rest, and a twin of each thrown configuration, its end
lamp flipped, that must not. Every answer is compared token for token,
1,086,765 of them, through `fixtures/redstone_cases.py`, the one dispatcher
the tests read the sample through too.

**It writes `fixtures/redstone.json` and nothing else**, and only after full
agreement: the first case of every stratum of each sweep, then cases in
order up to the sweep's cap (`CAPS`: wire shapes 256, signals 256, updates
512, settle 12 circuits), 1,108 cases in all, read back, answered again and
composed again byte for byte, and written atomically; the game's `logs/`
stays in the temporary directory it runs in. Each ported method's bytecode,
rendered symbolically, is digested, and a change from the committed fixture
is printed, never a gate: the sweep is the gate. Exit 0 when every answer
agrees, written, or with `--check` nothing written; 1 for a disagreement --
the first 20 printed with their cells -- a hand case whose stated answer the
game does not give, a configuration the model settled that the game does not
find at rest, or a twin it does; 2 when the game side refused -- a read of
the world, the wire's guard left down, a state the game does not have -- or
the run failed, or the version or DataVersion is another game's. Exits 1 and
2 write nothing. On 2026-11-23 it took 19 s a run, the game answering in
about 5 s, the model agreeing on every answer, and a second run wrote the
fixture byte for byte; `--check` took 18 s and wrote nothing. Two more runs
after the review's fixes took 17 s each and wrote it byte for byte again;
one that evening, at a load average of 25 to 33 and writing to a temporary
file, took 77 s and composed the committed fixture byte for byte.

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
