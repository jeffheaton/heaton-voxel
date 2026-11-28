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
| `generate_item_registry.py` | `fixtures/items.json` and `heaton_voxel/craft/item_registry.py`, from each game's own data generator (`reports/registries.json`, every item's default components) and a few lines of Java against each jar (the components and entity types the game never saves, the item each block makes), the two held to each other id for id; composed in memory, and written -- the fixture first, the module last -- only when, for the same game, every statement and section already there comes out as it stood and every old answer reads back |
| `probe_redstone.py` | `fixtures/redstone.json`, written only when `craft.redstone` gives the game's own answer to every one of the questions it asks (below) |
| `probe_contents.py` | `fixtures/contents.json` and `heaton_voxel/craft/contents_facts.py`, from 26.2 and 26.3: what each block-entity kind holds empty, every case of the corpus parsed and saved twice, the comparator sweep, the 26.3 fixer's reading of every 26.2 case, and, in the test server, item frames and minecarts; written only when every gate holds, `contents_facts.py` last (below) |
| `probe_machines.py` | `fixtures/machines/<family>.json` and `heaton_voxel/craft/build/machines/proven.py`, from machines run in the game's test server, written only when every gate holds (the machine bench, below), and, with `--canned`, `fixtures/machines/canned/` |
| `bench_machine.py` | `fixtures/machines/seeded/`, with `--seeded --vendor`; otherwise nothing of the repository: a machine standing in a world, or a schematic, run in the test server beside the signal model's reading of it, and with `--record` a bench file a session's Builder reads (the machine bench, below) |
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
  its cases in one execution that places nothing: the driver answers the
  kind `entities` (`SWEEP_ANSWERS`), which `probe_contents.py` asks, and
  refuses any other by name, phase 3's level stage among them until then.

```bash
python tools/game_harness.py --version 26.3 --smoke
```

runs the game's own `minecraft:always_pass` and says how long the server
ran, start to exit (4.2 to 4.8 s on 2026-11-23, and 9.8 s that evening at a
load average of about 30), the first thing to know on a new machine; it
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
`_placed` snapshot records its own. `bench_machine.py --seeded` reads a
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
- **`sweep`**: the kind `entities` answered, for `probe_contents.py` --
  each case an entity compound, loaded as the game loads an entity from a
  chunk (`EntityType.loadEntityRecursive`, never added to the level),
  saved, then loaded and saved again, with every problem the game reported
  and what a comparator reads off a frame or a container cart -- and any
  other kind refused by name until phase 3 brings it.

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
`drop` an item entity at rest, `time` the overworld clock, and `put` a
player's put into a container, made as `Slot.set` makes one -- the
container's `setItem`, then its `setChanged`, which tells a comparator
beside it -- the stimuli, each copy's last stimulus the tick a window counts
from, and a use or press that finds no lever or button, a pulse at a block
entity, or a put that finds no container or one that does not take the
stack, recorded as not done (a put saying why), the machine's failure and
never the harness's; `wait`; `sample` cells in the background; and `loose`,
the item entities in a box counted by item. Items are counted by their ids,
components aside. `spawn`, `player` and `random_tick` are reserved for the
phases that bring them.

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

### `probe_machines.py`

The steward's tool: it compiles the cases, plans where every copy stands,
runs the harness, judges every copy, holds the whole run to seven gates, and
only then writes. A fault anywhere stops the run with every other fault
listed, and nothing is written.

**What it runs.** `--family bench` is the harness's own self-tests, each
with what it must come out as: `bench.lamp_line` in all eight turns and
hands, its twin with the repeater turned round, an observer at rest under
the wake (`bench.observer_rest`) and one the wake makes fire
(`bench.observer_fires`), `bench.locational`, two pistons racing for one
cell, which must split by site exactly as the hash model says,
`bench.ticker_race`, two locked hoppers unlocked in one tick racing to push
into a third's one free slot, whose winner in every copy must be the one
`predict_ticker` names from the `(y, x, z)` order a placed structure ticks
its block entities in -- its two racers stand apart along one axis alone,
so its copies show only that the two tick in ascending order along it, and
that x sorts before z rests on javap (`StructureTemplate.buildInfoList`) --
and the cooldown pair: an idle hopper written at the
template's `TransferCooldown` of -1, which must fail its wake's
block-entity comparison since the game rewrites it to 0 at its first tick
(`bench.hopper_cooldown`), and one written at 0, which must pass
(`bench.hopper_cooldown_rest`). `--family parts` is
`craft.build.machines.rigs`, the 146 rig cases, rigs and twins together, in
the identity frame: the 54 of the parts that carry a signal and the 92 of
those that hold or carry items. `--rule NAME` is a catalog rule's samples,
all its cases in all eight turns and hands (`--rule LampSwitch`, `--rule
HopperRun`), or every case whose rule id is NAME (a rig, `bench.lamp_line`,
`lamp_switch`), `--facing` and `--mirrored` narrowing its frames; `--family`
of a catalog family runs that family (`amenities`, `itemways`); `--all`
runs every family.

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
cells asked; a put the game would not take from a player is the case's
failure, as a use that met no lever is, a `Holds` holds where the
container's items, totaled by id, give its count, and a `Lying` the same of
the item entities in its box. A case passes when every copy of every
execution held and their traces are one -- or several, where the case may
differ by chance, as `deterministic_required` reads it, each state as the
game loads it: its layout holds an entity; its scenario drops an item; a
dispenser holds an item or is put one; a dropper faces no container (it
spawns its item, with a random motion); a hopper pushes into a dropper or a
dispenser; or a dropper has more than one slot filled or put
(`getRandomSlot` draws among them) -- varies when every copy held but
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
   `bench.ticker_race` whose middle hopper took another item than
   `predict_ticker` names, and in any family a case expected to fail in
   which any copy held. A catalog case expected to
   pass that fails is no fault: it is vendored as the fail it is and printed
   first, under "findings";
4. calibration: the bench's own calibration launches no longer supporting
   `PLAYER_REACH`;
5. same game, same case: a committed case of the game being run whose
   verdict or trace moved, unless `--replace RULE:FACING[:mirrored]:SCENARIO`
   names it;
6. one game, one driver: every fixture composed naming one game, one
   DataVersion, one set of feature flags, one `Bench.java` digest and one
   protocol -- so a change to the driver is a rerun of every family, and of
   `probe_contents.py` before it. A run that vendors nothing prints this
   gate's faults as notes, since it writes none of the fixtures;
7. readback: the composed `proven.py` imported answering every composed case,
   its play table the union of the fixtures', and its text, names included,
   free of the words `tests/test_machine_words.py` bars.

Before any launch it refuses a case the protocol cannot run -- a layout
brought in at another DataVersion than the running game's; a layout holding
an entity no contents value reads, naming the phase that brings it; and
outside the bench a layout holding a piston, whose footprint phase 3's
motion model computes, and one whose hoppers act on one container in the
order the game ticks block entities (`scenario.ticker_ordered`), which a
world sets as it loads a chunk and no hash class covers -- and a plan no
stand of players covers. Every case is built at the running game's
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
cell it was taken at. Exit 0 when written, or when a development run met no
fault, or every canned file a check captured stands as it is; 1 when
refused.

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

### `bench_machine.py`

```bash
python tools/bench_machine.py <world> --box X0 Y0 Z0 X1 Y1 Z1 [--frame X Y Z FACING [--mirrored]]
python tools/bench_machine.py --schematic FILE
    [--scenario FILE ...] [--frames identity|all] [--site X Y Z]
    [--name NAME] [--dimension DIM] [--record OUT.json] [--repro DIR]
    [--version 26.3] [--quick] [--dry-run] [--keep]
python tools/bench_machine.py <world> --seeded --box ... [--box ...]
    [--put X Y Z ITEM COUNT [SLOT] ...] [--wait TICKS]
    [--holds X Y Z ITEM COUNT ...] [--vendor PATH]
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
alone, as a box cutting through a machine leaves one. The box is read in the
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

**Running.** The cases compile as `probe_machines.py` compiles a catalog
rule's, under the rule `--name` (`bench` unless named), family `"local"`,
each expecting a pass, at `--frames identity` (the read frame, the default)
or `all` (the eight turns and hands). A case the protocol cannot run is
refused before any launch, as the probe refuses it in every family but its
own self-tests: a piston, until phase 3's motion model computes its
footprint; hoppers acting on one container in the order the game ticks block
entities, which a world sets as it loads a chunk; an entity no contents
value reads. Where the read frame's case is positional -- it holds dust or a
piston, whose updates go in an order a site's position fixes -- and the site
it will stand at is seamed, the planner stands one more copy an execution at
that site's residue, so a verdict recorded covers it: the site is
`--site X Y Z`, the frame origin it will stand at in the read frame's turn
and hand, and for a world box with none, where it stands; a schematic with
none names no site. Then every launch, gates 1 and 2 and the judge as the
probe holds them, and the game's verdict printed for every case with its
measures, a case that does not pass printed as a finding too; a harness
fault -- a gate, the run's header, a copy that did not come back -- refuses
the run, and nothing is judged. `--quick` is one launch of one repeat, a
positional case at the diagonal's sixteen classes and its seams.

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
`scenario.read_local_verdicts`, are refused, and nothing is written. A case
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
and placed layouts -- never `equivalent`, `tiled` or `model`. Where the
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
would pass. Each box is refused as a read refuses one, and so is a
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
(`SeededTests`): `hopper_run.json` was written on 2026-11-28 by `--seeded
... --vendor fixtures/machines/seeded/hopper_run.json`, over the run
below. The file names no game: once
`probe_machines.py --all` has written a new game's table, it is the old
game's answer still and `tests/test_bench_machine.py`'s `SeededTests` is
red, and CLAUDE.md's "Verifying" section says how it is made again.

**Exit** 0: every case passed, the model agrees with the game wherever it
judges, and every case `--record` was asked for is written; a dry run that
read and planned; seeded, nothing found. 1: a case whose verdict is not a
pass, a disagreement (its reproduction written), or a case `--record` did
not write; seeded, what `seeded_faults` found, nothing vendored. 2: refused,
no bench file written -- before anything is run; on a harness fault, which
leaves nothing judged; or where `--record` refuses after the run, as above.

A rule in another casing earns `run` this way. Write the rule out as a
schematic and its scenario as JSON

```python
import json
from heaton_voxel.craft.build.machines import LampSwitch

switch = LampSwitch(casing="minecraft:stone_bricks")
switch.circuit().to_schematic(5023).save("switch.schem")    # 26.3's DataVersion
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

## The signal model's probe: `probe_redstone.py`

```bash
python tools/probe_redstone.py --version 26.3 [--check]
```

`heaton_voxel.craft.redstone` ports the game's signal code for nine
families -- dust, the repeater, the two redstone torches, the lamp, the
lever, the comparator, the hopper, and the dispenser with the dropper --
and the rest of five containers (the chest, the barrel and the three
furnaces), with the arithmetic a comparator reads a container by; and a
port is only a reading of the bytecode, so this asks the bytecode itself.
It runs one Java source file, `RedstoneProbe`, against the installed jar
through the launcher's own runtime, with no server. The questions take a
`Level` -- a wire's target strength, a diode's input, a torch's, every
`neighborChanged` -- which no server makes, so the Java generates a
subclass of `Level` at run time (`java.lang.classfile`), allocates it
without running a constructor, and overrides every method of `Level` it may
but the default methods of `SignalGetter`, `BlockGetter` and
`LevelHeightAccessor`, which are the game's own code under test: 224
methods in 26.3. Each override answers a case's blocks out of a grid, air
elsewhere, records the writes an update makes without making them, and
throws on any other read, so a method that reads more of a world than the
grid answers refuses the run, naming itself. The fixture records it:
`stages.getter.level` is `"grid"`.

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
56,849 cases in ten. Phase 1's five stand as committed: `hand`, 40 cases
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

**What stops it.** Every answer of every case is compared token for token
(gate 1), the first 20 disagreements printed with the case's cells; a hand
case whose stated answer the game does not give, a configuration the model
settled that the game does not find at rest, or a twin it does (gate 2); an
analog answer of a committed case, of a container a comparator reads by the
formula alone, that the formula over the case's tile as the game loads it
does not give -- the arithmetic held to the game apart from the comparator
that reads it (gate 3); and, while the game asked is the one the committed
fixture was asked of, a phase-1 sweep that does not come out as that
fixture holds it -- its record and every committed case read back -- the
sweep and the first thing that parted named (gate 4). Each writes nothing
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
feature; the hand sweeps whole), 1,400 cases in all -- phase 1's 1,108 and
292 new -- read back, answered again and composed again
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
on every case. Phase 1's runs, over its five sweeps alone, took
17 to 19 s on 2026-11-23, the game answering in about 5 s; one that evening
at a load average of 25 to 33 took 77 s.

## The item registry: `generate_item_registry.py`

```bash
python tools/generate_item_registry.py --version 26.3 --also 26.2 [--check]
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
written", and `--check` exited 0. `generate_block_defaults.py` sets
no working directory, so it leaves the game's `logs/` where it is run,
ignored at the repository's root by `.gitignore`.

## The contents probe: `probe_contents.py`

```bash
python tools/probe_contents.py --version 26.3 --version 26.2 [--check]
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
inside its own test server, about item frames and minecarts -- the sweep
kind `entities` of `gametest/Bench.java`, through `game_harness.run` --
whose answers name that driver by its sha256: so the probe reruns after any
change to `Bench.java`.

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
`--check` exited 0.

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
