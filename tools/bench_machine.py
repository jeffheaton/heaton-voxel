#!/usr/bin/env python3
"""Run a box of a world, or a schematic, in the game's own test server beside
the static model's reading of it, and record a session's own verdicts.

The shipped verdict table (``craft.build.machines.proven``) holds the layouts
``tools/probe_machines.py`` vendored. A session that lays a layout the table
lacks -- another casing, a machine of its own -- earns ``run`` for it here:
the bench reads the box (or the schematic) as a circuit, hands the layout to
the game's test server through the same planner, driver and judge the probe
uses, sets the model's reading of the box beside what the game did in the
wake, and with ``--record`` writes a bench file, a family fixture whose
family is ``"local"``, that ``Builder(verdicts=)`` reads beside the shipped
table (``scenario.read_local_verdicts``, ``proof.merged_verdicts``).

**Reading** (nothing is written to the world). Refused before anything is
run (:func:`box_faults`): the world open in the game, since a read may tear;
a box chunk never generated, or not finished; a chunk older than 26.2's
4903, the oldest game whose block entities and items this library read from
the game, or newer than the running game; a block entity or an entity in a
chunk not at the running game's DataVersion, which the game's fixer would
upgrade as it loads it, so the run would judge another layout than the one
standing; a block entity stored where no read here can place it, and
entity storage that cannot be read; a structure void standing in the box;
and whatever ``Circuit.read`` refuses. ``--frame X Y Z FACING [--mirrored]`` reads the
box in the frame it was written by, so its pin is the unturned layout a
later ``Builder.machine`` looks up; with none, ``Frame((x0, y0 - 1, z0))``
facing south. Every non-air cell of the box is the layout: a box holding
terrain pins a layout with terrain. The bench prints the pin, which names
every circuit a recorded file then serves (``layout_digest()`` equal).
``--schematic FILE`` reads a schematic instead
(``Circuit.from_schematic(intent=True)``), its ports kept.

**Scenarios.** Each ``--scenario`` file holds one scenario's JSON
(``Scenario.to_json``) or a list of them, in the circuit's own local cells,
a port name resolved against the circuit's ports -- a schematic's that
carries them; a box read from a world has none. With none given the bench
runs :func:`idle`: at rest through its wake and two hundred ticks after,
block entities and all.

**Running** (:func:`bench_cases`). The cases are compiled as
``probe_machines.compile_circuit_cases`` compiles a catalog rule's, family
``"local"``, expecting a pass, at ``--frames identity`` (the read frame, the
default) or ``all`` (the eight), at the shipped table's DataVersion. A case
the protocol cannot run is refused before any launch
(``probe_machines.runnable_faults``: a layout at another DataVersion than
the game's, hoppers acting on one container in block-entity ticker order,
an entity no contents value reads); a piston is run as any block is. Where the read frame's case is positional -- it holds dust or a
piston, whose updates go in an order a site's position fixes -- and the
site it will stand at is seamed, the planner stands one more copy an
execution at that site's residue (``plan_launch(residues=)``), so a verdict
recorded covers it: the site is ``--site X Y Z``, the frame origin it will
stand at, and for a world box with none, where it stands. Then every
launch, gates 1 and 2, the judge and the expectations as the probe holds
them; a harness fault refuses the run. Then gate 8, as the probe holds a
vendored case to it (``probe_machines.motion_faults``, over every case
judged): where a case's scenario reads poses, the motion model is replayed
between each two the game left, every fault is printed and the run exits
1, and the run ends with the probe's own closing line
(``probe_machines.account_line``) saying what it compared; a case whose
scenario reads no pose gives gate 8 nothing to compare and no closing
line, and where the layout holds a piston the run says so, once a
scenario, since it then earns a verdict of a moving layout the motion
model never followed; that refuses nothing.

**Comparing** (:func:`compare`), over the box alone, as the test server
places it in air: per trace group of the read frame's case, the cells the
first wake moved -- states, and the block entities the game counts -- each
against the model's reading of the layout
(``redstone.rest_state``, :func:`model_reading`). A model fault at a cell
the game left standing, no neighbor of it moved: ``model_moves``. A cell
the game moved that the model judged at rest, no neighbor moved:
``game_moves``. A moved cell the model does not judge: ``not_judged``. A
disagreement whose neighbor moved: ``not_compared``. Every disagreement is
a model fault, printed with a reproduction directory (:func:`write_repro`,
``--repro DIR``, else a new temporary directory). For a world box the
model's reading over the world as it stands round the box is printed
beside it (:func:`world_reading`): what the world round the box changes in
the model's answer is named, and was not given to the game.

**Recording** (``--record OUT.json``, :func:`compose_local`). Only a run of
two launches, five repeats and sixteen seams writes one, as for every
vendored fixture, never a run in which gate 8 found a fault -- a verdict
is held to the motion model as a vendored one is -- and never a scenario
that puts the machine to no work --
the default ``idle`` among them, whose pass says nothing the machine does:
a scenario recorded holds a stimulus followed by an observation. A case is
written only where the game's verdict is a pass whose copies left one
trace; any other is reported and never written, and where the file already
holds a pass of that layout, frame and scenario, that earlier pass stands
as it is and the run says so. The file names the game,
DataVersion, feature flags and ``Bench.java`` digest the shipped table
names -- a bench file is read beside that table, so a run of another driver
is refused before it is launched -- and a ``source``: what was read, the
frame, the chunks' DataVersions, the site and the command, every path as
its last part, so no directory of the user's is written. Cases are merged
over a bench file already at the path whose header names the same game,
digest and flags, a case of the same layout, frame and scenario replaced;
any other file there is refused. The composed text is read back through
``scenario.read_local_verdicts`` before it is written. What ``proof_of``
grants from the file is what its steps grant from a shipped verdict:
``run`` at a covered site, in the file's game, at its frames and placed
layouts -- never ``equivalent``, ``tiled`` or ``model``.

**Seeded** (``--seeded``): a world copy -- the region, entity and POI files
holding each ``--box`` -- seeded into the test world and run in place by
protocol 1, as ``tools/game_harness.py`` reads one back
(:func:`seeded_steps`): every box's chunks forced, a mock player stood
beside them, the chunks awaited until they tick, a snapshot and an entity
read of every box; each ``--put``; each ``--then`` step in the order given
-- ``use X Y Z``, a lever there worked as a player works it, ``wait N``
ticks, ``read NAME``, a snapshot ``NAME_<i>`` and an entity read of
every box, ``time N``, the overworld clock set to ``N`` (0 to 24000),
as a scenario's ``SetTime`` sets it, the bench's rules then holding it
there, and ``grow X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]``, the box, which
lies inside one ``--box``, given random ticks as a scenario's ``Grow``
gives them (``random_tick_abs``): every cell of it that ticks at random
ticked once a game tick from the next tick, the growth ending ``TICKS``
ticks after the step, as a wait of ``TICKS`` ends -- ``TICKS - 1``
random ticks in all -- or sooner, in the first tick the cell ``X Y Z``
holds ``BLOCK``, a whole id; it runs beside the steps after it, which
wait for what it grows; and ``press X Y Z``, the button the world stores
there pressed, held as long as it holds itself and let go
(:func:`press_steps`): protocol 1 presses no button at an absolute cell,
so a lever, off, is stood in the button's place, pulled on, pulled off
after the button's hold and the button put back, which gives the cells
round it what a press and its release give them; and ``drop X Y Z ITEM
COUNT``, one item entity of ``COUNT`` of ``ITEM`` -- 1 to a stack of it --
set at rest at the floor center of the cell, which lies in a ``--box``,
through protocol 1's ``spawn_abs`` (:func:`drop_step`), as a scenario's
``Drop`` sets one at a copy's cell: nothing is thrown, and the driver is
asked nothing new; ``spawn X Y Z TYPE [NBT] [no-free-will]``, one entity
of ``TYPE`` made from ``NBT`` at the floor center of the cell, which lies
in a ``--box``, with no free will where ``no-free-will`` is said, through
protocol 1's ``spawn_abs`` (:func:`spawn_step`), as a scenario's
``Spawn`` makes one; and ``discard TYPE X0 Y0 Z0 X1 Y1 Z1``, every entity
of ``TYPE`` whose box meets the box, which lies inside one ``--box``,
taken out of the level through ``discard_abs`` (:func:`discard_step`);
``--wait`` ticks; then a snapshot and an entity read again.
:func:`seeded_faults` holds it: every cell of each box in the game's first
snapshot, taken before any put or step, the state the world stores there;
every stored block entity of each box typed-equal (``Contents.read``) to
that snapshot; every stored entity found by id in its cell with an equal
``Occupant.read`` in the first entity read and in the last, which follows
every tick of the run, and none extra; every use finding a lever; each
``--holds`` count in the last snapshot, of a container there; each
``--holds-at NAME X Y Z ITEM COUNT`` the same in the read ``NAME``; each
``--expect NAME X Y Z STATE``, the block the read ``NAME`` holds there
with every property ``STATE`` names as named; and each ``--same NAME
OTHER X0 Y0 Z0 X1 Y1 Z1``, the box, one of the ``--box`` boxes, the same
in the two reads, cell for cell, block entities and entities with them.
The run's own reads are ``first`` and ``last``. The boxes are read, seeded, run
and judged in one dimension: the one ``--dimension`` names, else the one
the save's player stands in, else the overworld. ``--vendor PATH`` writes
the result less its timings and the corner the test server drew for its own
test, once nothing is found. The seeded route reads no box as a machine:
neither :func:`read_box` nor ``Circuit.read`` is asked of a box, before
the run or after it, every cell being held to the state the world stores
there and no more. So a box holding flowing water -- a stream's flows, a
water machine's settled cells -- is seeded and judged as any box is, where
``Circuit.read`` refuses every cell of flowing water by its world cell (a
level alone does not say which capture the game settled it in), and the
read above, ``--box`` without ``--seeded``, refuses that box at the read.

**Making the seeded world** (``--make-seeded DIR [--away]``,
:func:`seeded_world`): a padded copy of ``fixtures/v26_4_1/`` holding a
hopper run written by ``Builder.machine`` at ``run`` and
``examples/circuits.py``'s frame-and-cart sample, made in a new directory,
each box printed with the ``--seeded`` command that runs it -- the one
``fixtures/machines/seeded/hopper_run.json`` is vendored by. The suite makes
the same world with the same function, so what it judges a vendored result
against is the world the run was handed. ``--away`` then stands the
sample's frame and cart away from rest (:func:`stand_away`): the frame at
its cell's center with its yaw turned a quarter, the cart lifted
:data:`AWAY_LIFT` within its cell and off the ground, each still reading as
the occupant it stored; the command it prints, over the sample's box alone,
asks the game what it makes of them, and is the one
``fixtures/machines/seeded/away.json`` is vendored by.

**Making the slices' world** (``--make-slices DIR``, :func:`slices_world`):
a padded copy of ``fixtures/v26_4_1/`` into which the catalog's three
slices -- ``HopperRun``, ``RetractableBridge`` and ``LampSwitch``, each its
catalog sample -- are written by ``Builder.machine`` at the default
``proof=``, each at ``run`` or refused as the writer refuses, then
``finish()``, made in a new directory; each box and the cells its run works
printed, with the ``--seeded`` command that works the three in place: a
stack put into the run's intake; the switch's lever used and the switch
read ``lit`` at its vendored ``lit_after``; the bridge's lever used, the
bridge read ``mid`` a tick on and ``out`` at its ``extended``, its lever
used again and the bridge read ``back`` at its ``retracted``
(:func:`slice_measures`, from each family's fixture); every ingot asked of
the chest; the lamp lit, the deck's cell a moving piston, then the deck
block and the piston extended, and the bridge's box at ``back`` as at
``first`` -- the one ``fixtures/machines/seeded/slices.json`` is vendored
by. It is the one run that hands the game the writer's own bytes of a
machine that moves, and works it there.

**Making the machines' world** (``--make-machines DIR``,
:func:`machines_world`): a padded copy of ``fixtures/v26_4_1/`` into which
the catalog's item sorter of three kinds and its 2x2 piston door are written
by ``Builder.machine`` at the default ``proof=``, each at ``run`` at an
interior site or refused as the writer refuses, then ``finish()``, made in a
new directory; each box and the cells its run works printed, with the
``--seeded`` command that works the two in place: the sort feed put into the
sorter's lead, slot by slot, as its scenario puts it (:func:`sort_feed`);
the door's lever used and the door read ``shut`` at its vendored
``closed``, its lever used again and the door read ``open`` at its
``opened`` (:func:`machine_measures`); the sort waited out; every chest's
count, the overflow chest's, each filter's 41 and each gate's one asked of
the last read; the doorway shut and open; and the door's box at ``open`` as
at ``first`` -- the one ``fixtures/machines/seeded/machines.json`` is
vendored by. It reads counts and states and no tick of the sort, so it says
nothing of the order the game ticks the sorter's hoppers in.

**Making the clocks' world** (``--make-clocks DIR``, :func:`clocks_world`):
a padded copy of ``fixtures/v26_4_1/`` into which the catalog's switched
lights of four lamps, repeater clock at delays (4, 4), hopper clock of five
items, night lights of five lamps and daylight clock are written by
``Builder.machine`` at the default ``proof=``, each at ``run`` at an
interior site, under open sky and inside one chunk, or refused as the
writer refuses, then ``finish()``, made in a new directory; each box and
the cells its run works printed, with the ``--seeded`` command that works
them in place (:func:`clocks_command`): each levered machine through its
own scenario, its lever used and its lamps read at that scenario's ticks
(:func:`clock_steps`), its box at rest again as at ``first`` and the
hopper clock's items home; then ``--then time 18000`` and the read
``night``, every night light lit and the daylight clock as its night stand
holds it, and ``--then time 6000`` and the read ``day``, both as at
``first`` -- the one ``fixtures/machines/seeded/clocks.json`` is vendored
by. A detector turns on the 20-tick beat of the launch's game time, so the
sky's machines are read two beats after each change of the clock, never at
a tick of their own.

**Making the doors' world** (``--make-doors DIR``, :func:`doors_world`): a
padded copy of ``fixtures/v26_4_1/`` into which the catalog's iron hatch of
width 1, its hidden door, its 3x3 piston door and its combination lock at
dial 0 and key 0 are written by ``Builder.machine`` at the default
``proof=``, each at ``run`` -- the two piston doors at interior sites,
chosen and checked by ``scenario.site_class`` -- in air and apart, or
refused as the writer refuses, then ``finish()``, made in a new directory;
each box, the cells its run works and its site printed, with the
``--seeded`` command that works them in place (:func:`doors_command`):
each machine through its own scenario (:func:`doors_steps`), every read at
that scenario's ticks and each piston door's at its vendored ``closed``
and ``opened`` (:func:`doors_measures`) -- the hatch open in the tick of
its lever and shut in the tick of the second; each door shut, then open
with its box as at ``first``; the lock's lamp lit -- and every box at
``last`` as at ``first``: the one ``fixtures/machines/seeded/doors.json``
is vendored by. The lock is read as it is stored: its lamp, torch, twelve
comparators and two frames stand as written for the run's length, and no
seeded step -- a lever, a wait, a read, the clock -- makes a comparator
read a frame again, so a wrong key reads lit as well. That the lock reads
its key is ``fixtures/machines/locks.json``'s, whose scenario wakes the
box; the seeded run shows only that the game keeps it as written.

**Making the farms' world** (``--make-farms DIR``, :func:`farms_world`):
a padded copy of ``fixtures/v26_4_1/`` into which the catalog's smelter
array of three units, its cane farm of three columns and its pumpkin farm
of one unit are written by ``Builder.machine`` at the default ``proof=``,
each at ``run`` -- the two farms at interior sites, chosen and checked by
``scenario.site_class`` -- in air and apart, or refused as the writer
refuses, then ``finish()``, made in a new directory; each box, the cells
its run works and its site printed, with the ``--seeded`` command that
feeds and grows them in place (:func:`farms_command`, :func:`farms_steps`):
the smelter fed at its hoppers as its scenario feeds it and its chest read
holding one ingot at its vendored ``first`` and all nine at its ``all``,
and at the last read three of each ingot, every hopper and furnace empty
and every furnace unlit, the last read taken once every coal has burned
out; the cane grown by ``--then grow`` for its scenario's ticks, read
three high at its vendored ``grown``, then cut with its canes in the chest
at the end of its scenario's window, twice -- nothing replanted between;
and the pumpkin's stem and farmland grown until the stem holds its
attached stem, then read cut, the fruit's cell air, the farmland moist and
the pumpkin in the chest: the one ``fixtures/machines/seeded/farms.json``
is vendored by. When a stem fruits is the level's random, and so is where
each cane's item goes, so the run reads each harvest at the end of its
scenario's window, never at a tick of its own; a run of the world made
again need not repeat the one vendored tick for tick, and is held only to
what the command asks.

**Making the flyers' world** (``--make-flyers DIR``, :func:`flyers_world`):
a copy of ``fixtures/v26_4_1/`` padded wider than the others
(:data:`FLYERS_PADDING`), a worksite opened over it, and through that
worksite's ``site.builder()`` the catalog's level flying machine of
distance 3 in slime, its upright one of distance 3 in honey, resting low,
and its seven-segment display on stone written by ``Builder.machine`` at the
default ``proof=``, each at ``run`` at an interior site, chosen and checked
by ``scenario.site_class``, in air and apart -- the flyers with
``allow_destruction=True``, since a flyer is destructive and the writer
refuses one from a Builder no worksite made -- or refused as the writer
refuses, then ``finish()``, the save and the worksite accepted, made in a
new directory. The worksite's snapshot stays under ``worksites/``, which
the seeded run does not seed: :func:`seed_files` names region, entity and
POI files alone. Each box, the cells its run works and its site are
printed, with the ``--seeded`` command that works them in place
(:func:`flyers_command`, :func:`flyers_steps`), the verbs every seeded run
uses and no other: each flyer's own ``trip``, its launch lever used and the
engine read whole at its far dock at its vendored ``out`` measure, its
recall lever used -- the upright flyer's where it hangs, which has no stand
-- and the engine read at rest at its ``back`` measure, twice, its box at
the end as at ``first``; the display set to each code of
:data:`DISPLAY_CODES` in turn, the Gray path's first eight and back at 0
by 8 (:func:`display_scenario`), its seven lamps read ``SETTLE`` ticks
after each lever, and its box back at 0 as at ``first``: the one
``fixtures/machines/seeded/flyers.json`` is vendored by.

**Making the passages' world** (``--make-passages DIR``,
:func:`passages_world`): a copy of ``fixtures/v26_4_1/`` padded as the
others are, and the catalog's Jeb door, vault door, painting door and book
key's door, with a lamp of the book key's whose dial lectern stands at a
wrong page, written by ``Builder.machine`` at the default ``proof=``, each
at ``run`` -- those holding dust or a piston at an interior site, chosen
and checked by ``scenario.site_class`` -- in air and apart, or refused as
the writer refuses, then ``finish()`` and the save, made in a new
directory. Each box, the cells its run works and its site are printed,
with the ``--seeded`` command that works them in place
(:func:`passages_command`, :func:`passages_steps`): the Jeb door's near
button pressed (``--then press``) and the door read shut, its far one
pressed and the door read open and its box as at ``first``, each read once
the press and the vendored measure it waits on are past; the vault door's
lever used and the door read at each of its vendored ``inner_shut``,
``outer_shut`` and ``closed``, used again and read at its ``outer_open``
and ``inner_open``; the painting door left :data:`PASSAGES_PAINTING_WAIT`
ticks and read with its box, its four paintings among it, as at
``first``; the book key's door read open at rest 40 ticks on and the lamp
read dark 30 ticks on, each box as at ``first``; then every box at
``last`` as at ``first`` -- each lectern's book and each painting held
there as the world stores it: the one
``fixtures/machines/seeded/passages.json`` is vendored by. The book key's
two reads ask only that the game keeps what was stored: each comparator is
written at the rule's own output, the scenarios' ``Wake`` is left out
(:func:`clock_steps`), and no step makes a comparator read a lectern
again, so the lamp would read dark at the right page too. That the lamp
refuses a wrong page rests on ``fixtures/machines/bookkeys.json``
(``book_key_p6_k7``, whose scenario wakes it).

**Making the memories' world** (``--make-memories DIR``,
:func:`memories_world`): a copy of ``fixtures/v26_4_1/`` padded with a
chunk more round each machine (:data:`MEMORIES_PADDING`), and the
catalog's flip-flop with its lamp, a latch row of three, the RAM and the
calculator, written by ``Builder.machine`` at the default ``proof=``, each
at ``run`` -- the RAM and the calculator, which hold dust, at interior
sites, chosen and checked by ``scenario.site_class`` -- in air and apart,
or refused as the writer refuses, then ``finish()`` and the save, made in
a new directory. Each box, the cells its run works and its site are
printed, with the ``--seeded`` command that works them in place
(:func:`memories_command`, :func:`memories_steps`): the flip-flop pressed
and read on, pressed again and read off with its box as at ``first``;
each latch set in turn and every lamp read, then each reset and read, its
box as at ``first``; the RAM written at addresses 0 and 3 as its scenario
writes, read back at both, cleared and returned; the calculator set to 7 +
9 and to 15 + 15 and returned, a lever at a time, its lamps read
``SETTLE`` ticks after each; then every box at ``last`` as at ``first``:
the one ``fixtures/machines/seeded/memories.json`` is vendored by. The
RAM's and the calculator's whole boxes are read only at ``first`` and
``last`` (``--box-ends``), and each read between asks the box round
their lamps alone, which keeps the file small.

**Making the lifts' world** (``--make-lifts DIR``, :func:`lifts_world`): a
copy of ``fixtures/v26_4_1/`` padded as the memories' world is
(:data:`LIFTS_PADDING`), a worksite opened over it, and through that
worksite's ``site.builder()`` the catalog's piston elevator of rise 3,
written at ``run``, the same rule at rise 8, written at ``tiled`` on its
tiling's verdicts, and the 4x4 piston door, written at ``run``, each by
``Builder.machine`` at the default ``proof=`` at an interior site, chosen
and checked by ``scenario.site_class``, in air and apart -- the lifts with
``allow_destruction=True``, since a lift declares flights and the writer
refuses one from a Builder no worksite made -- or refused as the writer
refuses, then ``finish()``, the save and the worksite accepted, made in a
new directory. The piston bolt is not among them: its cart leaves the cell
it stands in and gives up its item, and a seeded run holds every entity a
box stores to its cell and its contents at ``first`` and at ``last``
(:data:`LIFTS_NO_BOLT`). Each box, the cells its run works and its site
are printed, with the ``--seeded`` command that works them in place
(:func:`lifts_command`, :func:`lifts_steps`): each lift through its rule's
``trip`` with no rider -- every one of its four buttons pressed by
``--then press``, sent up, sent down, called where it stands, up again,
called where it stands, called down, up and down -- the engine and the
deck read whole at the floor each leg leaves them at, and air where they
were, at each leg's measure, the vendored records' for the lift of rise 3
and its rule's ``arithmetic()`` for the lift of rise 8, which the game's
records of its tiling met to the tick at rises 1, 2 and 3; and the door's
lever used and the door read shut at its vendored ``closed`` and open at
its ``opened``; then every box at ``last`` as at ``first``: the one
``fixtures/machines/seeded/lifts.json`` is vendored by. No observer
watches any of the lifts' buttons -- each powers the block it hangs on --
so a press's stand-in lever is exact for them (:func:`press_steps`).

**Making the shows' world** (``--make-shows DIR``, :func:`shows_world`): a
copy of ``fixtures/v26_4_1/`` padded as the lifts' world is
(:data:`SHOWS_PADDING`), and the catalog's note sequencer playing its
sample tune, its firework show of the sample show and its bamboo farm of
three units, written by ``Builder.machine`` at the default ``proof=``, each
at ``run`` -- the farm, which holds dust and pistons, at an interior site,
its origin checked by ``scenario.site_class`` before anything is written --
in air and apart, nothing over the show, or refused as the writer refuses,
then ``finish()`` and the save, made in a new directory. Each box, the
cells its run works and its site are printed, with the ``--seeded``
command that works them in place (:func:`shows_command`,
:func:`shows_steps`): the sequencer's lever pulled and every note block
read powered at the vendored tick of its last beat, then pushed back after
its scenario's hold and every note block read unpowered at that beat's
``off``, its box as at ``first``; the show's lever pulled and pushed back
twice, every dispenser read triggered and a rocket down the scenario's
hold after the vendored tick its last volley fires, the lever pushed back
in that tick, and no longer triggered at that volley's ``off``, each
dispenser two rockets down and holding nothing else at ``last``; the farm
grown by ``--then grow`` over every column's base and
cut cell for its scenario's growth and the wait after it, read with every
cut cell bamboo, cut by its lever and read with every piston extended at
the vendored ``cut_<r>``, the lever pushed back and every cut cell read air
at ``back_<r>``, and its chest read with three pieces and nothing else,
every hopper empty, at the end of the scenario's window -- twice, six
pieces at ``last``; then the sequencer's box at ``last`` as at ``first``:
the one ``fixtures/machines/seeded/shows.json`` is vendored by. No new
``--then`` verb: a lever, a wait, a read and a growth. No read of the show
stores a rocket in the air, each read a hold after its volley, by when every
rocket has left the box. The farm's reads at ``cut_<r>`` and ``back_<r>``
(``farm_2``, ``farm_3``, ``farm_6`` and ``farm_7``) do store the harvest's
pieces falling to the hoppers, which no step judges, so ``shows.json``
differs from run to run in exactly those entity reads, their positions,
motion and UUIDs being the level's random; ``first`` and ``last``, which
hold every entity a box stores to what it stores, find none in flight.

**Making the harvests' world** (``--make-harvests DIR``,
:func:`harvests_world`): a copy of ``fixtures/v26_4_1/`` padded as the shows'
world is (:data:`HARVESTS_PADDING`), and the catalog's dropper elevator of
2 units, written at ``run``, the same rule at 5 units, written at
``tiled`` on its tiling's verdicts, its piston harvester of 3 plants,
written at ``run``, and the same rule at 6 plants, written at ``tiled``,
each by ``Builder.machine`` at the default ``proof=`` at an interior site,
chosen and checked by ``scenario.site_class``, in air and apart, or
refused as the writer refuses, then ``finish()`` and the save, made in a
new directory. Each box, the cells its run works and its site are
printed, with the ``--seeded`` command that works them in place
(:func:`harvests_command`, :func:`harvests_steps`): each lift fed 16 iron
ingots at its bottom dropper (``--put``), its lever pulled and its chest
read holding 15 a tick before its rule's ``arithmetic()`` says the
sixteenth arrives and 16 at that tick, both reads moved by
:data:`HARVESTS_OFFSET`, then the lever pushed back and, once its
scenario's ``stopped`` window is past, every dropper read untriggered and
empty and the clock's box as at ``first``; each row, written ripe, cut by
its lever and read with every piston out, the lever pushed back and every
plant cell read air, and, once its scenario's wait for a ripe harvest is
past, its chest read holding ``2 n`` to ``4 n`` wart (``--holds-between``,
since a ripe plant drops 2 to 4) and every hopper empty: the one
``fixtures/machines/seeded/harvests.json`` is vendored by. A lift is three
boxes, as the memories' world gives its large machines theirs: its whole
box read only at ``first`` and ``last`` (``--box-ends``), and its clock's
cells and its column -- the droppers and the chest -- each a ``--box``
read at every read, since ``--same`` takes only a ``--box`` box between.
The lift of 5 units stands where no record holds it, so its two reads are
what hold its arithmetic in the game to the tick. No row is replanted: a
seeded run places no block at a cell (protocol 1), and replanting is the
bench's scenario's. How many wart a ripe row drops is chance by its loot
table, so the rows' chests are held to a range (``--holds-between``),
though the three runs of 2026-12-14 wrote the same bytes, the chests 11
and 14 in each and no entity in any read.

**Asking an entity where it stands** (``--entity-at``, ``--mover``,
``--same-blocks``): judged in Python off the entity reads every seeded run
takes, so the driver is asked nothing new. ``--entity-at NAME X Y Z TYPE
[resting] [PATH=VALUE ...]`` holds that the read ``NAME`` has exactly one
entity of ``TYPE`` whose ``Pos`` lies in the cell, wherever in the cell it
stands, so a cart resting short of its stop's end block or off-center is
still in its stop. With ``resting``, its horizontal ``Motion`` is under
:data:`RESTING_MOTION`, the driver's own rule. Each ``PATH=VALUE`` holds a
value at a dotted path of its saved text, such as
``VillagerData.profession=minecraft:librarian``, matched as the driver
matches a leaf. ``--mover TYPE X Y Z X Y Z`` lets the entity the world
stores in the first cell be found, in the last read, in the second cell,
with an equal ``Occupant.read``. Without it, every stored entity stands
in its own cell at first and last. ``--same-blocks`` is ``--same`` over
states and block entities alone, its entities left to those rules, since
a cart's trips rewrite where it stands in its cell and which way it
faces.

**Making the stalls' world** (``--make-stalls DIR``,
:func:`stalls_world`): a copy of ``fixtures/v26_4_1/`` padded as the
harvests' world is (:data:`STALLS_PADDING`). It holds the cart station of
3 units, written at ``run``, the same rule at 6 units, written at
``tiled``, the trading hall of the twelve professions at ``run``, and a
librarian row of 5 at ``tiled``. Each is written by ``Builder.machine`` at
the default ``proof=``, in air and apart, its cart at home and its
villagers unemployed. None holds dust or a piston, so any site is covered.
The printed command (:func:`stalls_command`, :func:`stalls_steps`) waits
the halls' scenario's 400 ticks and reads every stall, then holds a
villager of its stall's profession in each (``--entity-at``), and does the
same 600 ticks on. It presses the station of 3's home button and, the
station's bound after the press, reads its cart resting in its away stop's
cell, then presses its away button and reads the cart resting at home. It
presses the station of 6's home button, reads its cart resting at away,
and leaves it there (``--mover``). Every box's blocks are held the same
at ``last`` as at ``first`` (``--same-blocks``). This is the command
``fixtures/machines/seeded/stalls.json`` is vendored by.

**Asking a container entity back empty** (``--emptied TYPE X Y Z``):
judged in Python off the same entity reads, the driver asked nothing new.
The container entity of ``TYPE`` -- a chest or a hopper minecart, any
other type refused -- that the world stores in the cell is held at
``first`` as every stored entity is, and at ``last`` by its kind and its
place, its own cell or the one ``--mover`` names, holding nothing. Every
other entity keeps the standing rule, under which a cart that has unloaded
is found otherwise than it was stored however well its machine works. A
cell in no box, a cell the world stores none of that type in, or more than
one, and one stored holding nothing already are refused before anything is
seeded.

**Making the cargo world** (``--make-cargo DIR``, :func:`cargo_world`): a
copy of ``fixtures/v26_4_1/`` padded as the stalls' world is
(:data:`CARGO_PADDING`). It holds an unload station of 3 units, written at
``run``, the same rule at 6 units, written at ``tiled``, a storage hall of
the sorter's three sample kinds at ``run``, and one of those and
``stock.STRAY_ELSE`` and ``stock.COUNTER``, whose bays its fixed load
leaves empty, at ``tiled``, each hall at an interior class. Each is written
by ``Builder.machine`` at the default ``proof=``, in air and apart, its
chest cart loaded at home. No bomber stands in it (:data:`CARGO_NO_BOMBER`):
protocol 1 has no fuse guard, and no Builder writes a shelled circuit. The
printed command (:func:`cargo_command`, :func:`cargo_steps`) presses each
machine's home button and, its rule's ``bound()`` after the press, reads
it: each chest, filter, gate and stop's hopper counted (``--holds-at``),
the cart resting at home (``--entity-at``), U dark, the far stop's rail
unpowered and the stop's hopper enabled (``--expect``); and each cart, at
``last``, at home holding nothing (``--emptied``). No sameness is asked of
a box whose chests fill. This is the command
``fixtures/machines/seeded/cargo.json`` is vendored by.

**Making the streams' world** (``--make-streams DIR``,
:func:`streams_world`): a copy of ``fixtures/v26_4_1/`` padded as the cargo
world is (:data:`STREAMS_PADDING`). It holds an item stream of 3 units,
written at ``run``, the same rule at 5 units, written at ``tiled``, a
bubble lift of rise 3 at ``run`` and one of rise 8 at ``tiled``, each
written by ``Builder.machine`` at the default ``proof=``, in air and apart,
its water the captured table's. The printed command (:func:`streams_command`,
:func:`streams_steps`) feeds each machine :data:`STREAMS_FED` iron ingots by
``--then drop`` -- a stream at its inlet's flow cell, the top row's first
flow, and a lift in its foot cell -- and reads it its wait after the drop
(:func:`streams_measures`: a stream's ``bound()`` and a hopper beat an
item, a lift's :data:`STREAMS_LIFT_FIRST` and the same): the chest holding
all of them and the hopper empty (``--holds-at``), and every cell of water
and of bubble column as the world stores it (``--expect``). No sameness is
asked of a box whose chest fills, and the last entity read, which finds
every item left lying in a box, says that none rode short. This is the
command ``fixtures/machines/seeded/streams.json`` is vendored by.

**Asking a spawned entity where it rests** (``--then spawn``, ``--then
discard``, ``--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1``): judged in Python
off the events and the entity reads every seeded run takes, the driver
asked nothing new -- ``spawn_abs``, which takes ``free_will``, and
``discard_abs`` are protocol 1's since harness H1. A spawn is found that
made other than its one entity of its type, or with another free will
than it was asked with, and a discard that took none of its type away;
each that left no event, unless the driver stopped on an error first,
which says why. ``--entity-in`` holds that the read ``NAME`` has exactly
one entity of ``TYPE`` whose ``Pos`` lies in the box, wherever in it, its
text one that reads: a rider resting somewhere in two cells. An entity
spawned and taken away between the first read and the last stands in
neither, which is what lets the standing rule -- every stored entity in
its own cell at first and last, and none extra -- hold over a run that
rides one. A spawn at a cell in no box, a discard over a box inside no
one ``--box`` and an ``--entity-in`` over a box inside no one box its
read takes are refused before anything is seeded.

**Making the floods' world** (``--make-floods DIR``,
:func:`floods_world`): a copy of ``fixtures/v26_4_1/`` padded as the
streams' world is (:data:`FLOODS_PADDING`). It holds the water harvest
field in wheat, written at ``run`` at an interior hash class -- asked of
``scenario.site_class`` before anything is written -- under open sky, and
the bubble elevator of rise 3 at ``run`` and of rise 8 at ``tiled``, each
written by ``Builder.machine`` at the default ``proof=``, in air and
apart. The printed command (:func:`floods_command`, :func:`floods_steps`)
uses the field's lever four times, as its scenario ``harvest`` does,
waiting after each what that scenario waits or allows (:func:`field_plan`:
800, 10, 600 and 3,200 ticks), and reads its chest holding 64 wheat
(``--holds-at``) and 64 to 256 seeds (``--holds-between``), each
dispenser one water bucket, each hopper nothing and the bed every crop
cell air and every farmland cell moist (``--expect``). Each elevator is
ridden by a rider of ``stock.RIDER``, spawned with no free will at the
foot of its up shaft and read its rule's ``bound()`` on resting under the
ceiling (``--entity-in``), then taken away, and another spawned at the top
of its down shaft, read on the magma block and taken away; the lift of
rise 8 stands where no record holds it, so its two reads are what hold its
rule's bound in the game. ``--same-blocks`` holds each elevator's box.
This is the command ``fixtures/machines/seeded/floods.json`` is vendored
by.

**Placing a block and counting a herd** (``--then place X Y Z STATE``,
``--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1``): judged in Python
off the events and the entity reads every seeded run takes, the driver
asked nothing new -- ``place_abs`` is protocol 1's own, which a press
already stands its lever in by. A place writes a state at a cell with a
full update, as a scenario's ``Place`` writes one; it is found where it
left no event, unless the driver stopped first, and where the game holds
another block there after it, or a property the state names at another
value. A place at a cell in no box, or at a press's cell, is refused before
anything is seeded, and so is a state that keeps a block entity -- but for
a ``minecraft:beehive`` where the world stores one already and no place
before it took it away: the game keeps a block entity through a change of
its block's state alone, so the hive keeps what it holds and only its
``honey_level`` moves, as a bee coming home moves it.
``--entities-in`` holds that the read ``NAME`` has ``LOW`` to ``HIGH``
entities of ``TYPE``, both counted, whose ``Pos`` lies in the box, each
counted once and each one whose text reads; a box inside no one box its
read takes is refused before anything is seeded.

**Making the herds' world** (``--make-herds DIR``, :func:`herds_world`):
a copy of ``fixtures/v26_4_1/`` padded as the floods' world is
(:data:`HERDS_PADDING`). It holds the chicken cooker, the cramming pen and
the shear station, each its catalog sample written by ``Builder.machine``
at the default ``proof=`` -- the cooker and the station ``run, staged`` at
interior hash classes, asked before anything is written, the pen ``run``
-- in air and apart, and no animal. The printed command
(:func:`herds_command`, :func:`herds_steps`) puts :data:`HERDS_FED` iron
ingots in the cooker's hen hopper, which its clock drops into the flow and
its cart takes, and counts them in its chest :data:`HERDS_FED_WAIT` ticks
on (``--holds-at``); spawns a chick with no free will in its flow, reads it
on the slab (``--entity-in``) and its cooked chicken in the chest
(``--holds-at``, feathers ``--holds-between``) -- the lava takes the chick,
and the last read finds it gone; spawns :data:`HERDS_COWS` cows in the pen,
counts 24 (``--entities-in``) and 1 to 3 beef (``--holds-between``), and
takes the herd away; and spawns a sheep in the station, places its turf
dirt (``--then place``), reads it shorn (``--entity-at``), places the turf
grass again, counts 1 to 3 wool, and takes the sheep away. No egg is put or
thrown, since a hatchling would stand in the last read by chance. Every
wait is :data:`HERDS_SETTLE` or more, the run's last among them, so the
cooker's box is at rest past the lava's fluid tick. No sameness is asked:
every box's chest fills. This is the command
``fixtures/machines/seeded/herds.json`` is vendored by.

**Making the grove's world** (``--make-grove DIR``, :func:`grove_world`):
a copy of ``fixtures/v26_4_1/`` padded as the herds' world is
(:data:`GROVE_PADDING`). It holds the honey station and the tree farm,
each its catalog sample written by ``Builder.machine`` at ``run`` at an
interior hash class, asked before anything is written, in air and apart,
and no bee. The printed command (:func:`grove_command`,
:func:`grove_steps`) places the hive at level 5 twice (``--then place``),
as bees fill it, and reads 3 and then 6 honeycomb in the chest
(``--holds-at``), the hive at 0 and the line dark (``--expect``); then
twice gives the sapling's cell random ticks until a birch stands there
(``--then grow``), reads the trunk's rows 0 to 4 in the rack, the trunk's
column empty and the bank home, a sapling placed between the two. A leaf
the bank breaks drops a sapling or a stick now and then, which would lie
in the last read by chance, so the run's last wait outlasts an item's
life (:data:`GROVE_LAST_WAIT`). No sameness is asked: the chest and the
rack fill. This is the command ``fixtures/machines/seeded/grove.json`` is
vendored by.

**Making the dungeon's world** (``--make-dungeon DIR``,
:func:`dungeon_world`): a copy of ``fixtures/v26_4_1/`` padded as the herds'
world is (:data:`DUNGEON_PADDING`). It holds the mob tower, in air at an
interior hash class, and the spawner grinder, dug into stone the maker lays
round a zombie's spawner, each its catalog sample written by
``Builder.machine`` at the default ``proof=`` -- the tower ``run, staged``,
the grinder ``run`` -- and no monster. The printed command
(:func:`dungeon_command`, :func:`dungeon_steps`) spawns eight zombies with
no free will on the tower's platforms, uses its lever, reads its lanes
flooded and then dry (``--expect``), its dispensers' buckets emptied and
filled again (``--holds-at``), no zombie left in it (``--entities-in``) and
their flesh in its chest (``--holds-between``), and pushes the lever back in
its second flood; then spawns six zombies in the grinder's room, counts them
in its window, 6 to 24 of them (``--entities-in``), and takes them away. The
count is a range, since a spawner that woke would add its own; the machines
stand so that the run's player is too far off to wake it, or the command is
refused, since an awake one counts its delay down. The run's last wait
outlasts an item's life (:data:`DUNGEON_LAST_WAIT`), as the grove's does.
This is the command ``fixtures/machines/seeded/dungeon.json`` is vendored
by.

**Making the foundry's world** (``--make-foundry DIR``,
:func:`foundry_world`): a copy of ``fixtures/v26_4_1/`` padded as the herds'
world is (:data:`FOUNDRY_PADDING`). It holds the iron farm and the portal
gold farm 3 wide, each written by ``Builder.machine`` at ``run``, and the
portal gold farm 6 wide at ``tiled``, in air and apart, and no mob. The
printed command (:func:`foundry_command`, :func:`foundry_steps`) spawns the
farm's zombie and its three plain villagers; a seeded run's clock stands
where it is set, so twice over it sets the clock to dusk (``--then time``)
for long enough that every villager sleeps, then to noon for the rest of
that day; reads three villagers in the room, the zombie in its cell
(``--entities-in``) and 3 to 400 iron in the chest (``--holds-between``);
and takes the four away. Then it spawns twelve zombified piglins with their
goals in each portal's bottom cells furthest from the egg, and once they
have walked off and fallen reads none in either box (``--entities-in``), 1
to 12 gold nuggets in each chest (``--holds-between``) and every portal cell
and each egg as stored (``--expect``). The run's last wait outlasts an
item's life (:data:`FOUNDRY_LAST_WAIT`), as the grove's does. No sameness is
asked: each box's chest fills. This is the command
``fixtures/machines/seeded/foundry.json`` is vendored by.

**Making the ALUs' world** (``--make-alu DIR``, :func:`alu_world`): a copy
of ``fixtures/v26_4_1/`` with finished air chunks made where it has none
(:data:`ALU_PADDING`), and the arithmetic unit twice, written by
``Builder.machine`` in air, one over the other: 8 bits wide at ``run`` and 5
bits wide, which no record of the game holds, at ``tiled``, each laid
adding. The printed command (:func:`alu_command`, :func:`alu_steps`) sets
each to the sums, differences and bitwise answers of :data:`ALU_SETTINGS` in
turn and back to its rest, every lever of a setting a ``--then use`` with no
wait between, so all are thrown in one tick; reads every lamp the rule's own
``settle`` after (``--expect``), the answer's, the carry's and the zero's;
and holds both machines whole at ``last`` as at ``first`` (``--same``,
``--box-ends``). The 5-bit one is what asks the tiling's arithmetic of the
game at a width its family did not run. The steps are replayed through
``logic.turnoffs`` before they are printed, and refused where a torch would
burn out. This is the command ``fixtures/machines/seeded/alu.json`` is
vendored by.

Usage::

    python tools/bench_machine.py <world> --box X0 Y0 Z0 X1 Y1 Z1 \\
        [--frame X Y Z FACING [--mirrored]]
    python tools/bench_machine.py --schematic FILE
        [--scenario FILE ...] [--frames identity|all] [--site X Y Z]
        [--name NAME] [--dimension DIM] [--record OUT.json] [--repro DIR]
        [--version 26.3] [--quick] [--dry-run] [--keep]
    python tools/bench_machine.py <world> --seeded --box ... [--box ...]
        [--put X Y Z ITEM COUNT [SLOT] ...]
        [--then use X Y Z | --then wait N | --then read NAME | --then time N
         | --then grow X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]
         | --then press X Y Z | --then drop X Y Z ITEM COUNT
         | --then spawn X Y Z TYPE [NBT] [no-free-will]
         | --then discard TYPE X0 Y0 Z0 X1 Y1 Z1
         | --then place X Y Z STATE ...]
        [--wait TICKS] [--holds X Y Z ITEM COUNT ...]
        [--holds-at NAME X Y Z ITEM COUNT ...]
        [--holds-between NAME X Y Z ITEM LOW HIGH ...]
        [--expect NAME X Y Z STATE ...] [--same NAME OTHER X0 Y0 Z0 X1 Y1 Z1 ...]
        [--same-blocks NAME OTHER X0 Y0 Z0 X1 Y1 Z1 ...]
        [--entity-at NAME X Y Z TYPE [resting] [PATH=VALUE ...] ...]
        [--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1 ...]
        [--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1 ...]
        [--mover TYPE X Y Z X Y Z ...] [--emptied TYPE X Y Z ...]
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

Exit 0: every scenario held in every copy and the model agrees with the game
where it judges (seeded: nothing found); 1: a disagreement (its reproduction
written), a fault gate 8 found, a scenario that did not hold, or one
``--record`` could not write
(seeded: what :func:`seeded_faults` found); 2: refused, nothing run or
nothing judged (``--make-seeded``, ``--make-slices``, ``--make-machines``,
``--make-clocks``, ``--make-doors``, ``--make-farms``, ``--make-flyers``,
``--make-passages``, ``--make-memories``, ``--make-lifts``,
``--make-shows``, ``--make-harvests``, ``--make-stalls``, ``--make-cargo``,
``--make-streams``, ``--make-floods``, ``--make-herds``, ``--make-grove``,
``--make-dungeon``, ``--make-foundry``, ``--make-alu``: a directory that is
there and holds something, or a refusal while the world was made).

Development tooling, as the probes beside it: it needs the game installed,
and nothing in the test suite or the package runs it; ``--quick`` (one
launch, one repeat, the diagonal's sixteen classes) and ``--dry-run`` write
nothing.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shlex
import shutil
import sys
import tempfile
from collections.abc import Mapping
from types import SimpleNamespace
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))

import game_harness  # noqa: E402
import probe_machines as pm  # noqa: E402

from heaton_voxel import nbt  # noqa: E402
from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft import Builder, contents_facts, iteminfo, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.blockinfo import check_state, is_block  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, logic, proven  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import LampSwitch  # noqa: E402
from heaton_voxel.craft.build.machines.adders import (  # noqa: E402
    shown as calculator_shown)
from heaton_voxel.craft.build.machines.alu import Alu  # noqa: E402
from heaton_voxel.craft.build.machines.bookkey import BookKey  # noqa: E402
from heaton_voxel.craft.build.machines.bubbles import BubbleLift  # noqa: E402
from heaton_voxel.craft.build.machines.droppers import DropperElevator  # noqa: E402
from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm  # noqa: E402
from heaton_voxel.craft.build.machines.halls import TradingHall  # noqa: E402
from heaton_voxel.craft.build.machines.harvester import PistonHarvester  # noqa: E402
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    HopperClock, HopperRun, ItemSorter)
from heaton_voxel.craft.build.machines.memory import MemoryArray  # noqa: E402
from heaton_voxel.craft.build.machines.parts import SAPLINGS  # noqa: E402
from heaton_voxel.craft.build.machines.pistons import (  # noqa: E402
    PistonDoor, RetractableBridge)
from heaton_voxel.craft.build.machines.ram import (  # noqa: E402
    RECALL_DATA as RAM_RECALL_DATA, Ram)
from heaton_voxel.craft.build.machines.shafts import BubbleElevator  # noqa: E402
from heaton_voxel.craft.build.machines.stations import CartStation  # noqa: E402
from heaton_voxel.craft.build.machines.storage import StorageHall  # noqa: E402
from heaton_voxel.craft.build.machines.streams import ItemStream  # noqa: E402
from heaton_voxel.craft.build.machines.unload import UnloadStation  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FACINGS, FRAMES, LOCAL_FAMILY, Drop, Expect, Grow, Holds, Lying, Press, Put, Sample,
    Scenario, Snapshot, Still, Unchanged, Use, Wait, Wake, hash_class, layout_cells,
    read_local_verdicts)
from heaton_voxel.craft.build.machines.displays import GRAY, LEVER_VALUES  # noqa: E402
from heaton_voxel.craft.build.machines.timing import (  # noqa: E402
    DaylightClock, RepeaterClock)
from heaton_voxel.craft.contents import (  # noqa: E402
    MINECART_KINDS, Contents, Occupant, kind_of, profession_id)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_DOUBLE, TAG_FLOAT, NBTError, TagByte, TagCompound, TagDouble, TagFloat, TagList,
    TagString)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import STRUCTURE_VOID  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402

#: The rule a case is named by when no ``--name`` is given.
DEFAULT_NAME = "bench"
#: The oldest DataVersion a box may stand in: 26.2's, the oldest game whose
#: block entities and items this library read from the game
#: (``contents_facts.PROBED_VERSIONS``, ``item_registry.VERSIONS``).
OLDEST = 4903
#: The ticks :func:`idle` holds a box at rest after its wake.
IDLE_WAIT = 200
#: What ``--record`` says of a run that would not vendor.
_NOT_VENDORING = ("--record writes only after two launches of five repeats and "
                  "sixteen seams, as every vendored verdict: drop --quick")
#: The id of the seeded run's protocol-1 case, its test environment, and the
#: token structure the test server places and fences for it.
SEEDED_ID = "seeded"
SEEDED_ENVIRONMENT = f"{game_harness.NAMESPACE}:seeded"
TOKEN = (3, 3, 3)
#: Ticks a seeded box's chunks may take to tick, each: a seeded region took
#: 648 and 532 in the runs ``CLAUDE.md`` records, and a protocol-1 wait is
#: bounded in ticks.
AWAIT_TICKS = 6000
#: Ticks a seeded run waits after its puts when ``--wait`` names none.
SEEDED_WAIT = 20
#: How far outside the boxes, west and north, the seeded run's mock player
#: stands, one block over their top.
STAND_OFF = 3
#: The result keys a vendored seeded result leaves out: the corner the test
#: server drew for its own token test, which it draws anew each launch.
_DRAWN = ("origin",)
#: The event and snapshot keys a vendored seeded result leaves out: when
#: each happened, and how long a wait waited.
_TIMINGS = ("tick", "waited")
#: A cell's six neighbors.
_SIDES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _box(corner1, corner2) -> tuple:
    """``(low, high)`` of two corners, any order, each three ints."""
    try:
        a = tuple(int(v) for v in corner1)
        b = tuple(int(v) for v in corner2)
    except (TypeError, ValueError):
        raise NBTError(f"a box is two corners of three whole numbers each, not "
                       f"{corner1!r} and {corner2!r}") from None
    if len(a) != 3 or len(b) != 3:
        raise NBTError(f"a box is two corners of three whole numbers each, not "
                       f"{corner1!r} and {corner2!r}")
    return (tuple(min(p, q) for p, q in zip(a, b)),
            tuple(max(p, q) for p, q in zip(a, b)))


def _inside(cell, low, high) -> bool:
    return all(bottom <= value <= top for bottom, value, top in zip(low, cell, high))


def _chunks(low, high) -> list:
    """The chunks a box touches, sorted."""
    return [(cx, cz) for cx in range(low[0] >> 4, (high[0] >> 4) + 1)
            for cz in range(low[2] >> 4, (high[2] >> 4) + 1)]


def _game_of(data_version: int) -> str:
    """The game a DataVersion is, by the games this library read; the
    DataVersion itself in words for any other."""
    games = dict(contents_facts.GAMES)
    games.setdefault(proven.DATA_VERSION, proven.GAME_VERSION)
    return games.get(data_version, f"DataVersion {data_version}")


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _section(title: str, lines) -> list:
    """``N title:`` and its lines, or ``0 title``."""
    lines = list(lines)
    if not lines:
        return [f"0 {title}"]
    return [f"{len(lines)} {title}:"] + [f"  {line}" for line in lines]


def _frame_words(facing: str, mirrored: bool) -> str:
    return f"facing {facing}{', mirrored' if mirrored else ''}"


def _floor_cell(position):
    """The cell a position falls in, or None where it is no list of three
    finite numbers: a number written as text, a truth value, or a position
    that is no list names no cell, since nothing here coerces one."""
    if not isinstance(position, list) or len(position) != 3 \
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                       for v in position):
        return None
    values = [float(v) for v in position]
    if not all(math.isfinite(v) for v in values):
        return None
    return tuple(math.floor(v) for v in values)


def _floor_of(tag):
    """The cell an entity's ``Pos`` falls in, read as :func:`_floor_cell`
    reads a position, or None where it names none."""
    return _floor_cell(tag.get("Pos") if isinstance(tag, dict) else None)


#: The bounds of a Java ``int``, the values a block entity's stored ``x``,
#: ``y`` and ``z`` are read in.
_INT_LOW, _INT_HIGH = -2 ** 31, 2 ** 31


def _whole_tag(value) -> bool:
    """Whether ``value`` is a whole-number tag in an ``int``'s range. A tag
    is an ``int`` subclass, so the bounds are compared, never searched as a
    ``range``, which walks its values for any value but a plain ``int``."""
    return isinstance(value, int) and not isinstance(value, bool) \
        and _INT_LOW <= value < _INT_HIGH


def level_version(save) -> int | None:
    """The DataVersion ``level.dat`` records, or None where it records
    none, read as ``Builder._world_version`` reads it."""
    level = getattr(save, "level", None)
    if level is None:
        return None
    stamp = level.root["Data"].get("DataVersion")
    return None if stamp is None else int(stamp)


def _entity_cell(tag, data_version):
    """The cell a stored entity stands in, as ``Occupant.read`` reads one --
    a frame's ``block_pos``, otherwise the floor of its ``Pos`` -- or the
    floor of its ``Pos`` where it reads no occupant; None where it stands
    nowhere."""
    try:
        return tuple(Occupant.read(tag, data_version).cell)
    except (NBTError, TypeError, ValueError):
        return _floor_of(tag)


# --------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------


def box_versions(save, low, high, dimension=None) -> dict:
    """``{(cx, cz): DataVersion}`` of every chunk the box ``low``..``high``
    touches, in sorted order, None for a chunk never generated. A chunk that
    exists and cannot be read raises the lower tier's ``NBTError``, which
    never reads as a chunk with nothing in it."""
    low, high = _box(low, high)
    dim = save.dimension(dimension)
    found = {}
    for chunk in _chunks(low, high):
        accessor = dim.blocks(*chunk)
        found[chunk] = None if accessor is None else accessor.data_version
    return found


def _stored_block_entities(dim, chunk, low, high) -> tuple:
    """``([(cell, tag), ...], faults)``: the block entities ``chunk`` stores
    inside the box, in ``(y, z, x)`` order, and, each naming the chunk, why
    any it stores cannot be placed by a read here, which never reads as a
    box with no block entity in it.

    The game places a stored block entity at its ``x``, ``y`` and ``z`` as
    ``CompoundTag.getIntOr`` reads them -- a number as its ``intValue``,
    and 0 for one written as text or left out -- and moves one whose ``x``
    and ``z`` lie outside the chunk storing it into that chunk
    (``BlockEntity.getPosFromTag``, javap, 26.3). So an entry whose three
    are not whole-number tags in an ``int``'s range, or whose cell lies
    outside its own chunk, is a fault, never read in a way of this code's
    own; so is a chunk that cannot be read, a store that is no list, and an
    entry that is no compound."""
    stored = dim.chunk(*chunk)
    if stored is None:
        return [], []
    if stored.data is None:
        return [], [f"chunk {chunk} cannot be read ({stored.parse_error}): the "
                    f"block entities it stores are not read"]
    held = stored.data.get("block_entities")
    if held is None:
        return [], []
    if not isinstance(held, list):
        return [], [f"chunk {chunk} stores its block entities as a "
                    f"{type(held).__name__}, not a list: what they hold is not read"]
    found, faults = [], []
    for entry in held:
        if not isinstance(entry, TagCompound):
            faults.append(f"chunk {chunk} stores a {type(entry).__name__} among its "
                          f"block entities, not a block entity's compound: what it "
                          f"holds is not read")
            continue
        where = tuple(entry.get(key) for key in ("x", "y", "z"))
        if not all(_whole_tag(value) for value in where):
            said = ", ".join(f"{key} {'left out' if value is None else to_snbt(value)}"
                             for key, value in zip("xyz", where))
            faults.append(f"chunk {chunk} stores a block entity ({entry.get('id')}) "
                          f"whose {said} are no three whole numbers, which the game "
                          f"reads its own way: what it holds is not read")
            continue
        cell = tuple(int(value) for value in where)
        if (cell[0] >> 4, cell[2] >> 4) != tuple(chunk):
            faults.append(f"chunk {chunk} stores a block entity ({entry.get('id')}) "
                          f"at {cell}, outside it: the game moves it into the chunk "
                          f"as it loads it, so what it holds is not read")
            continue
        if _inside(cell, low, high):
            found.append((cell, entry))
    return sorted(found, key=lambda pair: _yzx(pair[0])), faults


def _stored_entities(dim, chunk, low, high) -> tuple:
    """``(version, [(cell, tag), ...], fault)``: the entities the entity
    chunk ``chunk`` stores whose ``Pos`` falls inside the box, in the order
    stored, with the entity chunk's DataVersion (None where it records
    none); ``fault`` says why storage that exists cannot be read -- an
    entity in it whose ``Pos`` names no cell among the reasons -- which
    never reads as a box with nobody in it."""
    storage = dim.entity_chunk(*chunk)
    if storage is None:
        return None, [], None
    if storage.data is None:
        return None, [], (f"entity storage for chunk {chunk} cannot be read "
                          f"({storage.parse_error}); entities may be standing "
                          f"there")
    listed = storage.data.get("Entities")
    if listed is None:
        listed = ()
    elif not isinstance(listed, list):
        return None, [], (f"entity storage for chunk {chunk} cannot be read (its "
                          f"Entities is a {type(listed).__name__}, not a list); "
                          f"entities may be standing there")
    stamp = storage.data.get("DataVersion")
    version = int(stamp) if isinstance(stamp, int) and not isinstance(stamp, bool) \
        else None
    found = []
    for tag in listed:
        if not isinstance(tag, TagCompound):
            return version, [], (f"entity storage for chunk {chunk} cannot be read "
                                 f"(its Entities holds a {type(tag).__name__}, not "
                                 f"an entity's compound); entities may be standing "
                                 f"there")
        spot = _floor_of(tag)
        if spot is None:
            return version, [], (f"entity storage for chunk {chunk} holds an entity "
                                 f"({tag.get('id')}) whose Pos is no three finite "
                                 f"numbers, so the cell it stands in cannot be read; "
                                 f"entities may be standing there")
        if _inside(spot, low, high):
            found.append((spot, tag))
    return version, found, None


def box_faults(save, low, high, dimension, versions, *, data_version=None,
               game=None) -> list:
    """Why the box ``low``..``high`` of ``save`` cannot be benched as it
    stands, each in words, before anything is read as a machine: the world
    open in the game (alone, since nothing else is read then); each chunk
    of ``versions`` (:func:`box_versions`) never generated, not finished,
    older than :data:`OLDEST` or newer than the running game; a block
    entity or an entity stored in a chunk at another DataVersion than the
    running game's, which its fixer would upgrade as it loads the chunk, so
    the run would judge another layout; a block entity a chunk stores that
    no read here can place (:func:`_stored_block_entities`), and entity
    storage that cannot be read, an entity whose ``Pos`` names no cell
    among it (:func:`_stored_entities`); and every structure void standing
    in the box. ``data_version`` and
    ``game`` are the running game's, the shipped table's where not given.
    Empty where the box can be read."""
    low, high = _box(low, high)
    version = proven.DATA_VERSION if data_version is None else data_version
    game = _game_of(version) if game is None else game
    world = os.path.basename(os.path.normpath(save.path)) or save.path
    if nbt.world_is_open(save.path):
        return [f"{world} is open in Minecraft: a read may tear, and the layout "
                f"pinned would be one the world never held; quit to the title "
                f"screen, or bench a copy"]
    dim = save.dimension(dimension)
    faults = []
    for chunk, stamp in sorted(versions.items()):
        accessor = None if stamp is None else dim.blocks(*chunk)
        if accessor is None:
            faults.append(f"chunk {chunk} of the box {low}..{high} was never "
                          f"generated: no machine stands there to read")
            continue
        if not accessor.finished:
            faults.append(f"chunk {chunk} is one the game has not finished "
                          f"generating (its status is {accessor.status}), whose "
                          f"blocks are no machine")
            continue
        if stamp < OLDEST:
            faults.append(f"chunk {chunk} is at DataVersion {stamp}, older than "
                          f"26.2's {OLDEST}, the oldest game whose block entities "
                          f"and items this library read: copy the box into a "
                          f"{game} world")
            continue
        if stamp > version:
            faults.append(f"chunk {chunk} is at DataVersion {stamp}, newer than "
                          f"the {game} game's {version}, which cannot load it "
                          f"as it stands")
            continue
        held, unplaced = _stored_block_entities(dim, chunk, low, high)
        faults += unplaced
        if stamp != version and held:
            faults.append(f"chunk {chunk} is at DataVersion {stamp} and holds "
                          f"a {held[0][1].get('id')} block entity, which the "
                          f"{game} game would upgrade before running: copy "
                          f"the box into a {game} world")
        entity_version, standing, unread = _stored_entities(dim, chunk, low, high)
        if unread is not None:
            faults.append(unread)
        elif standing and entity_version != version:
            stamped = (f"is at DataVersion {entity_version}"
                       if entity_version is not None else "records no DataVersion")
            faults.append(f"entity chunk {chunk} {stamped} and holds a "
                          f"{standing[0][1].get('id')}, which the {game} game "
                          f"would upgrade before running: copy the box into a "
                          f"{game} world")
    # The search passes over a chunk never generated, which is named above.
    voids = save.find_blocks(low, high, STRUCTURE_VOID, dimension=dimension,
                             keep_loaded=True)
    for x, y, z, _ in sorted(voids.matches, key=lambda m: _yzx(m[:3])):
        faults.append(f"a structure void stands at {(x, y, z)}: the bench reads "
                      f"every cell of the box as the machine, and a void is a "
                      f"paste's hole, never a block of one")
    return faults


def read_box(save, low, high, *, frame=None, name=None, dimension=None) -> Circuit:
    """The machine standing in the world box ``low``..``high`` as a circuit,
    unplaced: ``Circuit.read`` in ``frame`` (by default ``Frame((x0, y0 - 1,
    z0))``, facing south), each block entity read at its own chunk's
    DataVersion and each entity at its entity chunk's, then
    :meth:`~Circuit.unplaced`. Raises what ``Circuit.read`` raises, so a
    box holding flowing water is refused here, cell by cell; the seeded
    route never calls it (:func:`run_seeded`)."""
    low, high = _box(low, high)
    return Circuit.read(save, low, high, frame=frame, name=name,
                        dimension=dimension).unplaced()


def read_schematic(path, *, name=None) -> Circuit:
    """The circuit a schematic file holds, unplaced, its intent -- ports,
    nets, casing and volume -- given back where ``Circuit.to_schematic``
    wrote it: ``Circuit.from_schematic(Schematic.load(path),
    intent=True)``."""
    return Circuit.from_schematic(Schematic.load(path), name=name, intent=True)


def idle() -> Scenario:
    """The bench's default scenario: the box at rest through its wake, block
    entities and all, and still so :data:`IDLE_WAIT` ticks later. It puts
    the machine to no work, so its pass says only that the box stands as
    written, and ``--record`` never records it."""
    return Scenario("idle", (
        Snapshot("rest"), Wake(), Unchanged("rest", block_entities=True),
        Wait(IDLE_WAIT), Unchanged("rest", block_entities=True)))


def load_scenarios(paths, circuit) -> tuple:
    """The scenarios of the files ``paths``, each file one scenario's JSON
    (``Scenario.to_json``) or a list of them, in order, every port name
    resolved against ``circuit``'s ports; :func:`idle` alone where none is
    given. Raises ``NBTError`` naming the file for one that does not read,
    is no scenario, names a port ``circuit`` lacks -- a box read from a
    world has no ports -- or a scenario name given twice."""
    if not paths:
        return (idle(),)
    found = []
    names = set()
    for path in paths:
        shown = os.path.basename(path)
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except OSError as error:
            raise NBTError(f"{shown}: the scenario file does not open: "
                           f"{error.strerror or error}") from None
        except ValueError as error:
            raise NBTError(f"{shown}: a scenario file is JSON, and this does "
                           f"not read: {error}") from None
        entries = data if isinstance(data, list) else [data]
        if not entries:
            raise NBTError(f"{shown}: a scenario file holds one scenario or a "
                           f"list of them, and this list is empty")
        for entry in entries:
            try:
                scenario = Scenario.from_json(entry)
            except (NBTError, TypeError) as error:
                raise NBTError(f"{shown}: {error}") from None
            if scenario.ports():
                try:
                    scenario = scenario.resolved(circuit.ports.values())
                except NBTError as error:
                    hint = ("" if circuit.ports else
                            ": a box read from a world has no ports, so name "
                            "its cells")
                    raise NBTError(f"{shown}: {error}{hint}") from None
            if scenario.name in names:
                raise NBTError(f"{shown}: two scenarios are named "
                               f"{scenario.name!r}, and a case is told apart "
                               f"by its scenario's name")
            names.add(scenario.name)
            found.append(scenario)
    return tuple(found)


def puts_to_work(scenario) -> bool:
    """Whether ``scenario``'s steps, as the driver is handed them, hold a
    stimulus followed by an observation -- what
    ``scenario.read_local_verdicts`` asks of every trace a bench file
    vendors, since a pass of rest alone says nothing a machine does."""
    stimulated = False
    for step in pm.protocol_steps(scenario):
        if step["op"] in sc._STIMULUS_OPS:
            stimulated = True
        elif stimulated and step["op"] in sc._OBSERVATION_OPS:
            return True
    return False


def bench_cases(circuit, scenarios, *, name, frames) -> tuple:
    """The cases the bench runs: ``probe_machines.compile_circuit_cases``
    over ``circuit`` (unplaced) and ``scenarios``, rule ``name``, family
    ``"local"``, each expecting a pass, at ``frames`` -- ``(facing,
    mirrored)`` pairs -- built at the shipped table's DataVersion."""
    return pm.compile_circuit_cases(name, LOCAL_FAMILY, circuit, scenarios,
                                    expect="pass", frames=frames,
                                    data_version=proven.DATA_VERSION)


def at_layout(circuit, facing: str, mirrored: bool) -> Circuit:
    """``circuit`` (unplaced) placed by the turn ``facing`` and hand
    ``mirrored`` so that its world cells are the cells of the case that
    frame compiles to: the low corner of its box, volume and entities
    included, at ``(0, 0, 0)``."""
    unplaced = circuit.unplaced() if circuit.frame is not None else circuit
    low = unplaced.turned(Frame((0, 0, 0), facing, mirrored=mirrored)).box()[0]
    return unplaced.turned(Frame((-low[0], -low[1], -low[2]), facing,
                                 mirrored=mirrored))


def _view_of(circuit) -> tuple:
    """``(view, cells)``: ``circuit`` alone as a plan with no world under
    it, air elsewhere, as the test server places a copy, and its cells --
    placed, its world cells, else its local ones. Its block entities are
    laid as their contents' version-free tags (``Contents.tag``) and its
    entities rendered at the shipped table's DataVersion."""
    if circuit.frame is not None:
        cells = circuit.world_cells()
        contents = circuit.world_block_entities()
        occupants = circuit.world_entities()
    else:
        cells = dict(circuit.blocks)
        contents = dict(circuit.block_entities)
        occupants = dict(circuit.occupants)
    block_entities = {cell: held.tag() for cell, held in contents.items()}
    entities = [occupant.nbt(proven.DATA_VERSION, cell=cell)
                for cell, occupant in sorted(occupants.items(),
                                             key=lambda item: _yzx(item[0]))]
    return PlanView.of(cells, block_entities=block_entities,
                       entities=entities), cells


def model_reading(circuit) -> redstone.RestReport:
    """The static model's reading of ``circuit`` over the box alone:
    ``redstone.rest_state`` of its cells, with nothing but air round them
    (:func:`_view_of`) -- placed, at its world cells; unplaced, at its local
    ones."""
    view, cells = _view_of(circuit)
    return redstone.rest_state(view, list(cells))


def world_reading(save, placed, dimension=None) -> redstone.RestReport:
    """The same reading over the world as it stands round the placed
    circuit ``placed``: ``redstone.rest_state`` of its world cells over
    ``save`` with nothing laid. Raises what ``PlanView.over`` and
    ``rest_state`` raise (a world that enables ``redstone_experiments``)."""
    view = PlanView.over(save, dimension=dimension)
    return redstone.rest_state(view, list(placed.world_cells()))


# --------------------------------------------------------------------------
# Comparing
# --------------------------------------------------------------------------


class Disagreement(NamedTuple):
    """One cell where the model and the game's wake part ways."""

    #: ``"model_moves"``: the model says the cell changes, and the game left
    #: it standing; ``"game_moves"``: the game moved a cell the model judged
    #: at rest.
    kind: str
    #: The cell, local to the scenario as written.
    cell: tuple
    #: The model's fault, or ``"judged at rest"``.
    model: str
    #: ``"stood through the wake"``, or ``"<was> to <now> at tick <t>"``.
    game: str
    #: The trace group's hash classes and residues.
    sites: str


class Comparison(NamedTuple):
    """The model's reading of a layout over the box alone, set beside what
    the game's first wake did with it, trace group by trace group of one
    case: ``compared`` cells counted once a group, ``agree`` of them where
    the two say the same, a :class:`Disagreement` for each other, and the
    cells set aside -- ``not_judged``, a moved cell the model does not
    judge, and ``not_compared``, a disagreement whose neighbor moved in the
    wake -- each ``(cell, why)``, in cell order."""

    compared: int
    agree: int
    disagreements: tuple
    not_judged: tuple
    not_compared: tuple

    def text(self) -> str:
        """The counts first, then each disagreement, the cells not judged and
        the cells not compared, and last the sentence every static reading
        ends with."""
        held = len(self.disagreements)
        lines = [f"compared at {self.compared} cells: the model and the game "
                 f"agree at {self.agree}; {held} "
                 f"{'disagreement' if held == 1 else 'disagreements'}"]
        for found in self.disagreements:
            lines.append(f"  {found.kind} at {found.cell}: the model, "
                         f"{found.model}; the game, {found.game} ({found.sites})")
        lines += _section("not judged", [f"{cell}: {why}"
                                         for cell, why in self.not_judged])
        lines += _section("not compared", [f"{cell}: {why}"
                                           for cell, why in self.not_compared])
        lines.append(redstone._D7)
        return "\n".join(lines)


def _together(comparisons) -> Comparison:
    """Several scenarios' comparisons as one: the counts summed, each list
    the lists joined in order, a cell set aside once."""
    comparisons = list(comparisons)
    not_judged: dict = {}
    not_compared: dict = {}
    for comparison in comparisons:
        for cell, why in comparison.not_judged:
            not_judged.setdefault(cell, why)
        for cell, why in comparison.not_compared:
            not_compared.setdefault(cell, why)
    return Comparison(sum(c.compared for c in comparisons),
                      sum(c.agree for c in comparisons),
                      tuple(d for c in comparisons for d in c.disagreements),
                      tuple(sorted(not_judged.items(), key=lambda item: _yzx(item[0]))),
                      tuple(sorted(not_compared.items(), key=lambda item: _yzx(item[0]))))


def _rule_kind(state) -> str | None:
    """The rest rule the model judges ``state``'s block by, by its own
    class: a family of ``redstone.FAMILIES`` (the piston base among them),
    a container of ``redstone.CONTAINER_RESTS``, a piston's arm or a
    moving piston of ``redstone.ARM_RESTS``, an observer or a daylight
    detector of ``redstone.SENSOR_RESTS``, or the TNT of
    ``redstone.CHARGE_RESTS``, or None -- the five tables in the order
    ``redstone._kind_of`` reads them, the TNT's last. The lectern's and the
    waxed copper bulb's, which ``_kind_of`` reads between the sensors' and
    the TNT's, are not read here."""
    chain = classes_of(state.name)
    if not chain:
        return None
    return (redstone.FAMILIES.get(chain[0]) or redstone.CONTAINER_RESTS.get(chain[0])
            or redstone.ARM_RESTS.get(chain[0]) or redstone.SENSOR_RESTS.get(chain[0])
            or redstone.CHARGE_RESTS.get(chain[0]))


def wake_moves(trace):
    """``{cell: (was, now, tick)}``: every cell the first wake of a
    normalized trace moved -- a state it changed, at once or in its settle,
    its first ``was`` and last ``now``, and a block entity the game counted
    (a cell whose state also moved is the state's) -- or None where the
    trace holds no wake. Cells are the layout's."""
    for tick, op, payload in trace["events"]:
        if op != "wake":
            continue
        moved: dict = {}
        for change in list(payload.get("immediate") or ()) + list(payload.get("settle") or ()):
            cell = tuple(change["at"])
            if cell in moved:
                moved[cell][1] = change["now"]
            else:
                moved[cell] = [change["was"], change["now"], change.get("tick", tick)]
        for change in payload.get("contents") or ():
            cell = tuple(change["at"])
            if change.get("counted") and cell not in moved:
                moved[cell] = [f"a block entity {change['was']}",
                               f"a block entity {change['now']}", tick]
        return {cell: tuple(values) for cell, values in moved.items()}
    return None


def _sites(group) -> str:
    return (f"classes {sc._ranges(sorted(group.classes))} and residues "
            f"{sc._residues(sorted(group.seams))}")


def compare(report, judgment, case) -> Comparison:
    """``report`` -- the model's reading of ``case``'s layout over the box
    alone, its cells the layout's own (:func:`model_reading` of
    :func:`at_layout`) -- against ``judgment``, the game's judgment of
    ``case``, over each of its trace groups (``judgment.groups``, each
    trace in ``judgment.traces``): the cells the first wake moved
    (:func:`wake_moves`), each cell with its six neighbors.

    A cell the model faults that the game moved, and one it judged at rest
    that the game left standing, agree; a fault the game left standing is
    ``model_moves`` and a cell judged at rest that the game moved is
    ``game_moves`` -- each ``not_compared`` instead where a neighbor of it
    moved, since that move may be what the cell answered; a moved cell no
    rule of the model judged -- unjudged, no family's, or no block of the
    layout -- is ``not_judged``. A group whose trace holds no wake compares
    nothing. Every cell is given local to the scenario as written
    (``probe_machines.local_cell``)."""
    states = layout_cells(case.layout)
    faults = {fault.cell: fault for fault in report.faults}
    unjudged = {entry.cell: entry for entry in report.unjudged}
    rested = {cell for cell, state in states.items()
              if _rule_kind(state) is not None and cell not in faults
              and cell not in unjudged}
    compared = agree = 0
    disagreements = []
    not_judged: dict = {}
    not_compared: dict = {}

    def local(cell) -> tuple:
        return tuple(pm.local_cell(case, cell))

    for group in judgment.groups:
        trace = judgment.traces.get(group.trace)
        moved = None if trace is None else wake_moves(trace)
        if moved is None:
            continue
        sites = _sites(group)
        for cell in sorted(set(faults) | rested | set(moved), key=_yzx):
            near = [tuple(c + d for c, d in zip(cell, side)) for side in _SIDES]
            beside = sorted((n for n in near if n in moved), key=_yzx)
            if cell in faults:
                if cell in moved:
                    compared += 1
                    agree += 1
                elif beside:
                    not_compared.setdefault(local(cell), (
                        f"the model says it changes, and the game left it while "
                        f"its neighbor {local(beside[0])} moved in the wake"))
                else:
                    compared += 1
                    disagreements.append(Disagreement(
                        "model_moves", local(cell), faults[cell].reason,
                        "stood through the wake", sites))
            elif cell in rested:
                if cell not in moved:
                    compared += 1
                    agree += 1
                elif beside:
                    not_compared.setdefault(local(cell), (
                        f"the model judged it at rest, and the game moved it "
                        f"after its neighbor {local(beside[0])} moved in the "
                        f"wake"))
                else:
                    compared += 1
                    was, now, tick = moved[cell]
                    disagreements.append(Disagreement(
                        "game_moves", local(cell), "judged at rest",
                        f"{was} to {now} at tick {tick}", sites))
            else:
                if cell in unjudged:
                    why = unjudged[cell].reason
                elif cell in states:
                    why = f"no rest rule reads {states[cell]}"
                else:
                    why = "the layout holds no block there"
                not_judged.setdefault(local(cell), why)
    disagreements.sort(key=lambda found: (_yzx(found.cell), found.kind, found.sites))
    return Comparison(compared, agree, tuple(disagreements),
                      tuple(sorted(not_judged.items(), key=lambda item: _yzx(item[0]))),
                      tuple(sorted(not_compared.items(),
                                   key=lambda item: _yzx(item[0]))))


# --------------------------------------------------------------------------
# Recording
# --------------------------------------------------------------------------


def _header_of(data) -> dict:
    return {key: data.get(key) for key in pm._HEADER_KEYS}


def _same_header(one, other) -> bool:
    """Whether two headers name one game, DataVersion, set of flags,
    driver and protocol."""
    def said(header):
        return (header.get("game"), header.get("data_version"),
                sorted(header.get("features") or ()),
                sorted(header.get("disabled") or ()),
                header.get("bench"), header.get("protocol"))
    return said(one) == said(other)


def recordable(judgment) -> str | None:
    """Why ``judgment`` is not written into a bench file, or None: a bench
    file holds passes alone, each of copies that left one trace, which the
    file vendors -- a verdict other than a pass, or a pass whose copies
    split by chance, is reported and never written."""
    case = judgment.case
    name = case.local.name
    if judgment.verdict == "fail":
        first = judgment.failures[0] if judgment.failures else None
        said = f"; first, {first['expect']}" if first else ""
        return (f"{name}: the game's verdict is fail, held in {judgment.held} "
                f"of {judgment.copies} copies{said}")
    if judgment.verdict != "pass":
        return (f"{name}: the game's verdict is {judgment.verdict}: every copy "
                f"held, and their traces split by site into "
                f"{len(judgment.groups)} groups")
    if judgment.trace is None:
        return (f"{name}: every copy held, and their traces split into "
                f"{len(judgment.groups)} groups, which a case that may differ by "
                f"chance may do; a bench file records a pass whose copies give "
                f"one trace")
    return None


def compose_local(judgments, header, source, existing=None) -> str:
    """The text of a bench file: a family fixture (format 1) whose family is
    ``"local"``, its header -- the game, DataVersion, feature flags,
    ``Bench.java`` digest and protocol -- and ``source``, the cases of
    ``judgments`` merged over ``existing`` (a bench file's parsed JSON, or
    None): every case of ``existing`` but one of the same layout, frame and
    scenario name as a judgment's, and but one at a frame where this run
    placed the layout otherwise, which no longer stands for it.

    Refused (``NBTError``): a judgment of another family, or one
    :func:`recordable` names; an ``existing`` that is no bench file or names
    another game, DataVersion, set of flags, driver or protocol; and
    whatever ``probe_machines.compose_family`` refuses."""
    judgments = list(judgments)
    for judgment in judgments:
        case = judgment.case
        if case.family != LOCAL_FAMILY:
            raise NBTError(f"case {case.rule} is of the family {case.family!r}, "
                           f"and a bench file holds the family "
                           f"{LOCAL_FAMILY!r} alone")
        why = recordable(judgment)
        if why is not None:
            raise NBTError(f"case {case.rule} ({_frame_words(case.facing, case.mirrored)}) "
                           f"is not written: {why}")
    kept = []
    if existing is not None:
        if not isinstance(existing, Mapping) or existing.get("family") != LOCAL_FAMILY \
                or not isinstance(existing.get("cases"), list) \
                or not isinstance(existing.get("traces"), Mapping):
            raise NBTError("the file there holds no bench file's verdicts")
        if not _same_header(_header_of(existing), header):
            raise NBTError("the file there holds the verdicts of another bench: "
                           "another game, DataVersion, set of feature flags, "
                           "driver or protocol")
        replaced = {(j.case.pin, j.case.facing, j.case.mirrored, j.case.local.name)
                    for j in judgments}
        placed = {(j.case.pin, j.case.facing, j.case.mirrored): j.case.placed
                  for j in judgments}
        traces = existing["traces"]
        for record in existing["cases"]:
            frame = (record["pin"], record["facing"], record["mirrored"])
            if (*frame, record["scenario_name"]) in replaced:
                continue
            if frame in placed and placed[frame] != record["placed"]:
                continue
            kept.append((record, {digest: traces[digest]
                                  for digest in pm._traces_of(record)
                                  if digest in traces}))
    return pm.compose_family(LOCAL_FAMILY, {**header, "source": source},
                             judgments, kept)


def _read_existing(path):
    """``(data, why)`` for the file at ``path``: its parsed JSON where it is
    a bench file, else ``why`` it is not one; ``(None, None)`` where no
    file is there."""
    if not os.path.exists(path):
        return None, None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        sc.fixture_verdicts(data, source=os.path.basename(path))
    except (OSError, ValueError, NBTError, KeyError, TypeError):
        return None, "is no verdict file"
    if data.get("family") != LOCAL_FAMILY:
        return None, "is no bench file"
    return data, None


def _another_bench(path) -> str:
    return (f"{os.path.basename(path)} holds verdicts of another bench (or is no "
            f"verdict file): name another path")


def _read_back(text: str):
    """``scenario.read_local_verdicts`` of ``text``, written to a temporary
    file: what a Builder handed the file will read."""
    handle, path = tempfile.mkstemp(prefix="heaton-voxel-bench-", suffix=".json")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        return read_local_verdicts(path)
    finally:
        os.unlink(path)


def _command(args) -> str:
    """The command that records again what ``args`` recorded, every path as
    its last part, so no directory of the user's is written."""
    parts = ["python", "tools/bench_machine.py"]
    if args.schematic:
        parts += ["--schematic", os.path.basename(args.schematic)]
    else:
        parts.append(os.path.basename(os.path.normpath(args.world)))
        parts += ["--box", *(str(v) for v in args.box[0])]
        if args.frame:
            parts += ["--frame", *(str(v) for v in args.frame)]
            if args.mirrored:
                parts.append("--mirrored")
    for path in args.scenario or ():
        parts += ["--scenario", os.path.basename(path)]
    if args.frames != "identity":
        parts += ["--frames", args.frames]
    if args.site:
        parts += ["--site", *(str(v) for v in args.site)]
    if args.name:
        parts += ["--name", args.name]
    if args.dimension:
        parts += ["--dimension", args.dimension]
    parts += ["--version", args.version]
    if args.record:
        parts += ["--record", os.path.basename(args.record)]
    return shlex.join(parts)


def source_of(args, *, frame, chunks, level_dat, site) -> dict:
    """A bench file's ``source``: what was read -- ``"world"`` or
    ``"schematic"`` and its folder's or file's name -- the box, the frame it
    was read in (a schematic's own, facing south at its origin, where
    ``frame`` is None), each chunk's DataVersion, ``level.dat``'s, the site
    a residue was named for, and the command (:func:`_command`)."""
    if args.schematic:
        read, name, box = "schematic", os.path.basename(args.schematic), None
    else:
        low, high = _box(args.box[0][:3], args.box[0][3:])
        read = "world"
        name = os.path.basename(os.path.normpath(args.world))
        box = [list(low), list(high)]
    frame = Frame((0, 0, 0)) if frame is None else frame
    return {"read": read, "name": name, "box": box,
            "frame": {"origin": list(frame.origin), "facing": frame.facing,
                      "mirrored": frame.mirrored},
            "chunks": {f"{cx},{cz}": version
                       for (cx, cz), version in sorted(chunks.items())},
            "level_dat": level_dat, "site": None if site is None else list(site),
            "command": _command(args)}


# --------------------------------------------------------------------------
# Reproducing
# --------------------------------------------------------------------------


def _fault_entry(cell, block, reason) -> dict:
    return {"cell": list(cell), "block": None if block is None else str(block),
            "reason": reason}


def write_repro(directory, circuit, scenarios, comparison, judgments) -> str:
    """Write the reproduction of a disagreement into ``directory`` (made where
    it is not there) and return it: ``layout.schem``, the read frame's
    case's layout (``Schematic.save``); ``scenario-<name>.json`` for each of
    ``scenarios``, as written; and ``report.json`` -- the layout's digest
    as it ran, the frame it was read in (``circuit``'s, placed; facing
    south at the origin for a circuit not placed), the model's reading of
    the layout over the box alone (its cells local), the game's verdict for
    each of ``judgments`` -- the read frame's, one a scenario -- with each
    trace group's sites and the cells its first wake moved, and the
    disagreements of ``comparison``."""
    judgments = list(judgments)
    if not judgments:
        raise NBTError("a reproduction is of a case the game judged, and none "
                       "is given")
    case = judgments[0].case
    os.makedirs(directory, exist_ok=True)
    case.layout.save(os.path.join(directory, "layout.schem"))
    for scenario in scenarios:
        with open(os.path.join(directory, f"scenario-{scenario.name}.json"), "w",
                  encoding="utf-8", newline="\n") as out:
            json.dump(scenario.to_json(), out, indent=1, sort_keys=True)
            out.write("\n")
    frame = circuit.frame if circuit.frame is not None else Frame((0, 0, 0))
    report = model_reading(at_layout(circuit, case.facing, case.mirrored))

    def local(cell) -> list:
        return list(pm.local_cell(case, cell))

    game = []
    for judgment in judgments:
        groups = []
        for group in judgment.groups:
            trace = judgment.traces.get(group.trace)
            moved = None if trace is None else wake_moves(trace)
            groups.append({
                "trace": group.trace, "copies": group.copies, "sites": _sites(group),
                "moved": None if moved is None else [
                    {"cell": local(cell), "was": was, "now": now, "tick": tick}
                    for cell, (was, now, tick) in sorted(moved.items(),
                                                         key=lambda item: _yzx(item[0]))]})
        game.append({"scenario": judgment.case.local.name,
                     "verdict": judgment.verdict, "held": judgment.held,
                     "copies": judgment.copies, "groups": groups})
    data = {
        "layout": case.placed, "pin": case.pin,
        "frame": {"origin": list(frame.origin), "facing": frame.facing,
                  "mirrored": frame.mirrored},
        "model": {"read": report.read, "judged": report.judged,
                  "faults": [_fault_entry(local(f.cell), f.block, f.reason)
                             for f in report.faults],
                  "unjudged": [_fault_entry(local(u.cell), u.block, u.reason)
                               for u in report.unjudged]},
        "game": game,
        "disagreements": [{"kind": d.kind, "cell": list(d.cell), "model": d.model,
                           "game": d.game, "sites": d.sites}
                          for d in comparison.disagreements]}
    with open(os.path.join(directory, "report.json"), "w", encoding="utf-8",
              newline="\n") as out:
        json.dump(data, out, indent=1, sort_keys=True)
        out.write("\n")
    return directory


# --------------------------------------------------------------------------
# Seeded: a world this library wrote, run in place
# --------------------------------------------------------------------------


def seed_files(save, boxes, dimension=None) -> list:
    """The files a seeded run copies into the test world, each relative to
    the world's folder, sorted: the region, entity and POI files of every
    region a box's chunks fall in, where the world holds one."""
    dim = save.dimension(dimension)
    regions = sorted({(cx >> 5, cz >> 5) for low, high in boxes
                      for cx, cz in _chunks(low, high)})
    found = set()
    for region in regions:
        for table in (dim.available, dim.entity_available, dim.poi_available):
            path = table.get(region)
            if path is not None:
                found.add(os.path.relpath(path, save.path))
    return sorted(found)


def stand_of(boxes) -> tuple:
    """Where a seeded run's mock player stands: :data:`STAND_OFF` blocks west
    and north of every box, one block over the highest of them."""
    return (min(low[0] for low, _ in boxes) - STAND_OFF,
            max(high[1] for _, high in boxes) + 1,
            min(low[2] for low, _ in boxes) - STAND_OFF)


#: The verbs of a seeded run's ``then`` steps, as :func:`seeded_steps` takes
#: them and ``--then`` spells them.
THEN_VERBS = ("use", "wait", "read", "time", "grow", "press", "drop", "place",
              "spawn", "discard")
#: The one block keeping a block entity a ``("place", ...)`` step may
#: write, and only where one stands: a beehive, whose level a place moves
#: as a bee coming home does (:func:`place_step`).
HIVE_BLOCK = "minecraft:beehive"
#: The entity type a ``("drop", ...)`` step spawns: an item entity.
DROP_TYPE = "minecraft:item"
#: The word of a ``--then spawn`` that asks the entity spawned with no free
#: will (``Mob.removeFreeWill``), as a scenario's ``Spawn(free_will=False)``
#: spawns BubbleElevator's rider.
NO_FREE_WILL = "no-free-will"
#: How long a button stays pressed, in game ticks, by its block:
#: ``ButtonBlock``'s ``ticksToStayPressed``, which ``Blocks`` gives the two
#: buttons of ``BlockSetType.STONE`` -- the stone and the polished
#: blackstone one -- as 20 and every wooden one as 30 (javap 26.3, the 15
#: buttons the game has). A ``("press", cell)`` step holds its button that
#: long (:func:`press_steps`).
BUTTON_HOLDS = {"minecraft:stone_button": 20,
                "minecraft:polished_blackstone_button": 20}
#: Every other button's hold: a wooden button's.
WOODEN_BUTTON_HOLD = 30
#: The clock a ``("time", clock)`` step may set, as a scenario's ``SetTime``
#: may: 0 to 24000, a day's game ticks.
TIME_RANGE = (0, 24000)
#: The ticks a ``("grow", ...)`` step may run for: 1 to 72000, the bound
#: ``Bench.java``'s ``random_tick_abs`` held before harness H1. The driver
#: takes up to ``MAX_TICKS``, 240,000, since then; a seeded run keeps the
#: narrower range, which every seeded file's growth stands well inside.
GROW_RANGE = (1, 72000)
#: The reads every seeded run takes, before its puts and after its wait;
#: a ``("read", name)`` step names another.
SEEDED_READS = ("first", "last")
#: How many reads a box, in words, as a fault counts them.
_HOW_MANY = ("no", "one", "two", "three", "four", "five", "six", "seven",
             "eight", "nine", "ten", "eleven", "twelve")


def read_names(then=()) -> tuple:
    """The reads a seeded run takes, in the order it takes them:
    ``first``, the name of each ``("read", name)`` of ``then`` in its
    order, and ``last``."""
    return ("first", *(step[1] for step in then if step[0] == "read"), "last")


def read_boxes(boxes, ends, name) -> list:
    """The boxes the read ``name`` of a seeded run takes, ``[(index,
    box), ...]`` in the order it takes them: every one of ``boxes``, and at
    ``first`` and ``last`` alone every one of ``ends`` after them, an end's
    index counting on from the last of ``boxes``'. So a snapshot
    ``<name>_<i>`` names one box whatever the read, and a box of ``ends``
    is read whole only before the run's first step and after its wait --
    which keeps a large machine's box out of every read between, where the
    cells it asks lie in a small box of ``boxes`` inside it."""
    found = list(enumerate(boxes))
    if name in SEEDED_READS:
        found += [(len(found) + order, box) for order, box in enumerate(ends)]
    return found


def _read_index(boxes, ends, name, cell):
    """The index of the first box the read ``name`` takes
    (:func:`read_boxes`) that holds ``cell``, or None."""
    return next((index for index, (low, high) in read_boxes(boxes, ends, name)
                 if _inside(cell, low, high)), None)


def _end_only(boxes, ends, name, cell) -> bool:
    """Whether ``cell`` lies in a box of ``ends`` and in none of ``boxes``,
    and ``name`` is a read between the run's first and last, which takes
    no box of ``ends``: so a cell asked there lies in no box that read
    takes."""
    return (name not in SEEDED_READS and _box_index(boxes, cell) is None
            and _box_index(ends, cell) is not None)


def seeded_steps(boxes, *, puts=(), then=(), wait=SEEDED_WAIT, player=None,
                 buttons=None, ends=(), hives=()) -> list:
    """The protocol-1 steps of a seeded run, every cell absolute: each box's
    chunks forced (``force_abs``), a mock player stood at ``player``
    (:func:`stand_of` where None, ``player_abs``), each box awaited until its
    chunks tick (``await_ticking``, :data:`AWAIT_TICKS`), a snapshot
    ``first_<i>`` of each box and an entity read of each (``snapshot_abs``,
    ``entities_abs``); each of ``puts``, ``(at, item, count, slot)``
    (``put_abs``); each of ``then`` in the order given -- ``("use", cell)``
    a lever worked there as a player works it (``pull_abs``), ``("wait",
    ticks)`` that many ticks (``wait``), ``("read", name)`` a snapshot
    ``<name>_<i>`` of each box and an entity read of each, as the first
    reads are taken, ``("time", clock)`` the overworld clock set to
    ``clock`` (``set_time``, the protocol-1 step ``Bench.java`` performs as
    a scenario's ``SetTime`` is performed: the test helper's ``setTime``),
    the bench's rules holding it there, and ``("grow", (low, high, ticks,
    until))`` the box ``low..high`` given random ticks (``random_tick_abs``,
    protocol 2's growth step at absolute cells: from the next tick, every
    cell of the box that ticks at random ticked once a game tick, the
    growth ending ``ticks`` ticks after the step, 1 to 72000, as a wait of
    ``ticks`` ends -- ``ticks - 1`` random ticks in all -- or sooner, in
    the first tick ``until``, ``(cell, block)`` or None, holds that block,
    a whole id) -- a growth runs beside the steps
    after it, as a scenario's ``Grow`` does, so the steps after it wait for
    what it grows -- and ``("press", cell)`` the button there pressed and
    released, as a player presses it and the button lets go, through a
    lever stood in its place (:func:`press_steps`), ``buttons`` ``{cell:
    state}`` naming the button the world stores at each press's cell; and
    ``("drop", (cell, item, count))`` one item entity of ``count`` of
    ``item`` set at rest at the cell's floor center (:func:`drop_step`,
    ``spawn_abs``); ``("spawn", (cell, kind, nbt, free_will))`` one entity
    of ``kind`` spawned at the cell's floor center, with no free will where
    ``free_will`` is false (:func:`spawn_step`, ``spawn_abs``); and
    ``("discard", (kind, low, high))`` every entity of ``kind`` whose box
    meets the box ``low..high`` taken out of the level
    (:func:`discard_step`, ``discard_abs``); and ``("place", (cell,
    state))`` the state written at the cell with a full update, as a
    player's placement settles it (:func:`place_step`, ``place_abs``),
    ``hives`` the cells the world stores a beehive at, where alone one may
    be placed, and there only until a place of another block takes it away;
    ``wait`` ticks; then a
    snapshot ``last_<i>`` and an entity read of each box again.

    ``ends`` are boxes read whole only at ``first`` and ``last``, after
    ``boxes``, each forced and awaited as every box is: a ``("read",
    name)`` step reads ``boxes`` alone (:func:`read_boxes`). With none,
    every read takes every box."""
    boxes = [_box(low, high) for low, high in boxes]
    ends = [_box(low, high) for low, high in ends]
    every = boxes + ends
    steps = [{"op": "force_abs", "from": list(low), "to": list(high)}
             for low, high in every]
    steps.append({"op": "player_abs",
                  "at": list(stand_of(every) if player is None else player)})
    steps += [{"op": "await_ticking", "from": list(low), "to": list(high),
               "timeout": AWAIT_TICKS} for low, high in every]

    def reads(word):
        taken = read_boxes(boxes, ends, word)
        return ([{"op": "snapshot_abs", "name": f"{word}_{index}", "from": list(low),
                  "to": list(high)} for index, (low, high) in taken]
                + [{"op": "entities_abs", "from": list(low), "to": list(high)}
                   for _, (low, high) in taken])

    standing = {tuple(cell) for cell in hives}
    for verb, value in then:
        if verb == "wait" and not (type(value) is int and value >= 1):
            raise NBTError(f"a seeded run's wait is a whole number of ticks, 1 or "
                           f"more, not {value!r}")
        if verb == "use" and not (isinstance(value, (tuple, list)) and len(value) == 3
                                  and all(type(v) is int for v in value)):
            raise NBTError(f"a seeded run's use is at a cell, three whole numbers, "
                           f"not {value!r}")
        if verb == "time" and not (type(value) is int
                                   and TIME_RANGE[0] <= value <= TIME_RANGE[1]):
            raise NBTError(f"a seeded run's time is a whole number of game ticks, "
                           f"{TIME_RANGE[0]} to {TIME_RANGE[1]}, not {value!r}")
        if verb == "grow":
            _grow_step(value)
        if verb == "press":
            if not _whole_cell(value):
                raise NBTError(f"a seeded run's press is at a cell, three whole "
                               f"numbers, not {value!r}")
            if tuple(value) not in (buttons or {}):
                raise NBTError(f"a seeded run's press at {tuple(value)} is made of "
                               f"the button the world stores there, and none is "
                               f"named at that cell (buttons=)")
            press_steps(tuple(value), buttons[tuple(value)])
        if verb == "drop":
            drop_step(value)
        if verb == "spawn":
            spawn_step(value)
        if verb == "discard":
            discard_step(value)
        if verb == "place":
            step = place_step(value, standing)
            if BlockState.parse(step["state"]).name != HIVE_BLOCK:
                standing.discard(tuple(step["at"]))
    named = [value for verb, value in then if verb == "read"]
    for name in named:
        if not _read_name(str(name)) or name in SEEDED_READS or named.count(name) > 1:
            raise NBTError(f"a seeded run's read is named once, {_READ_NAME}, and "
                           f"neither first nor last, which the run takes whatever "
                           f"its steps: not {name!r} among {named}")
    steps += reads("first")
    steps += [{"op": "put_abs", "at": list(at), "item": item, "count": count,
               "slot": slot} for at, item, count, slot in puts]
    for verb, value in then:
        if verb == "use":
            steps.append({"op": "pull_abs", "at": list(value)})
        elif verb == "wait":
            steps.append({"op": "wait", "ticks": value})
        elif verb == "read":
            steps += reads(value)
        elif verb == "time":
            steps.append({"op": "set_time", "time": value})
        elif verb == "grow":
            steps.append(_grow_step(value))
        elif verb == "press":
            steps += press_steps(tuple(value), buttons[tuple(value)])
        elif verb == "drop":
            steps.append(drop_step(value))
        elif verb == "spawn":
            steps.append(spawn_step(value))
        elif verb == "discard":
            steps.append(discard_step(value))
        elif verb == "place":
            steps.append(place_step(value, hives))
        else:
            raise NBTError(f"a seeded run's step is one of {', '.join(THEN_VERBS)}, "
                           f"not {verb!r}")
    if wait:
        steps.append({"op": "wait", "ticks": wait})
    steps += reads("last")
    return steps


def _whole_cell(value) -> bool:
    return (isinstance(value, (tuple, list)) and len(value) == 3
            and all(type(v) is int for v in value))


def _grow_step(value) -> dict:
    """The protocol-1 ``random_tick_abs`` step of a seeded run's ``("grow",
    (low, high, ticks, until))``: ``low`` and ``high`` two cells, the box
    between them, whichever way round; ``ticks`` a whole number of ticks,
    :data:`GROW_RANGE`; ``until`` None, or ``(cell, block)``, ``block`` a
    block the game has, by its whole id, as the driver compares it (an id
    with no namespace, or with properties, is refused: the driver would
    refuse it in the game, as a step it could not perform). Refused
    (``NBTError``) otherwise, in words."""
    if not (isinstance(value, (tuple, list)) and len(value) == 4):
        raise NBTError(f"a seeded run's grow is (low, high, ticks, until), not "
                       f"{value!r}")
    low, high, ticks, until = value
    if not (_whole_cell(low) and _whole_cell(high)):
        raise NBTError(f"a seeded run's grow is over a box, two cells of three whole "
                       f"numbers each, not {low!r} and {high!r}")
    if not (type(ticks) is int and GROW_RANGE[0] <= ticks <= GROW_RANGE[1]):
        raise NBTError(f"a seeded run's grow runs a whole number of ticks, "
                       f"{GROW_RANGE[0]} to {GROW_RANGE[1]}, not {ticks!r}")
    low, high = _box(low, high)
    step = {"op": "random_tick_abs", "from": list(low), "to": list(high), "ticks": ticks}
    if until is not None:
        if not (isinstance(until, (tuple, list)) and len(until) == 2
                and _whole_cell(until[0]) and isinstance(until[1], str)):
            raise NBTError(f"a seeded run's grow stops at a cell holding a block, "
                           f"(cell, block), not {until!r}")
        cell, block = until
        if ":" not in block or not is_block(block):
            raise NBTError(f"a seeded run's grow stops at a block the game has, by its "
                           f"whole id, as the driver compares it: not {block!r}")
        step["until"] = {"at": list(cell), "block": block}
    return step


def drop_step(value) -> dict:
    """The protocol-1 ``spawn_abs`` step of a seeded run's ``("drop",
    (cell, item, count))``: one entity of :data:`DROP_TYPE` at ``cell``,
    holding a stack of ``count`` of ``item`` (``{Item:{id:...,count:...}}``),
    which the driver loads with no ``Motion`` and snaps to the cell's floor
    center (``Copies.spawnAt``), so it is set there at rest, as a
    scenario's ``Drop`` sets one at a copy's cell, and never thrown. The
    driver is asked nothing it does not do: ``spawn_abs`` is protocol 1's
    since harness H1, and H1's P-abs ran it.

    ``cell`` three whole numbers; ``item`` an item the game has
    (``iteminfo.check_item``, whose ``IllegalItem`` names it and its
    nearest spellings), kept as its whole id; ``count`` 1 to a stack of it
    (``iteminfo.stack_size``). Refused (``NBTError``) otherwise, in
    words."""
    if not (isinstance(value, (tuple, list)) and len(value) == 3):
        raise NBTError(f"a seeded run's drop is (cell, item, count), not {value!r}")
    cell, item, count = value
    if not _whole_cell(cell):
        raise NBTError(f"a seeded run's drop is at a cell, three whole numbers, "
                       f"not {cell!r}")
    if not isinstance(item, str):
        raise NBTError(f"a seeded run's drop names an item by its id, not {item!r}")
    item = iteminfo.check_item(item)
    most = iteminfo.stack_size(item)
    if type(count) is not int or not 1 <= count <= most:
        raise NBTError(f"a seeded run's drop of {item} is 1 to {most}, a stack of it "
                       f"holding that many, not {count!r}")
    return {"op": "spawn_abs", "type": DROP_TYPE, "at": list(cell),
            "nbt": f'{{Item:{{id:"{item}",count:{count}}}}}'}


def _entity_ids(tag) -> list:
    """Every entity id ``tag``, an entity's SNBT read, names: its own
    ``id``, where it names one, and each rider's under ``Passengers``, as
    the driver's ``explosiveEntities`` walks them."""
    found = []
    if isinstance(tag, dict):
        ident = tag.get("id")
        if isinstance(ident, TagString):
            name = str(ident)
            found.append(name if ":" in name else f"minecraft:{name}")
        riders = tag.get("Passengers")
        if isinstance(riders, list):
            for rider in riders:
                found += _entity_ids(rider)
    return found


def spawn_step(value) -> dict:
    """The protocol-1 ``spawn_abs`` step of a seeded run's ``("spawn",
    (cell, kind, nbt, free_will))``: one entity of ``kind`` at ``cell``,
    made from ``nbt`` -- its SNBT text, or None for none -- which the
    driver loads, snaps to the cell's floor center (``Copies.spawnAt``)
    and, where ``free_will`` is false, takes the free will of
    (``Mob.removeFreeWill``), as a scenario's ``Spawn`` spawns one at a
    copy's cell. The driver is asked nothing it does not do:
    ``spawn_abs`` is protocol 1's since harness H1, and takes
    ``free_will``.

    ``cell`` three whole numbers; ``kind`` an entity type the game saves,
    by its whole id (``iteminfo.check_entity``, whose ``IllegalItem``
    names it and its nearest spellings), and none of an item entity, which
    ``drop`` sets down, nor one of ``scenario.EXPLOSIVES``, which protocol
    1, with no fuse guard, refuses; ``nbt`` a compound's text that reads
    (``parse_snbt``), naming no ``id`` but ``kind``'s, and no rider that
    explodes; ``free_will`` a bool. Refused (``NBTError``) otherwise, in
    words."""
    if not (isinstance(value, (tuple, list)) and len(value) == 4):
        raise NBTError(f"a seeded run's spawn is (cell, type, nbt, free_will), not "
                       f"{value!r}")
    cell, kind, text, free_will = value
    if not _whole_cell(cell):
        raise NBTError(f"a seeded run's spawn is at a cell, three whole numbers, "
                       f"not {cell!r}")
    if not isinstance(kind, str):
        raise NBTError(f"a seeded run's spawn names an entity type by its id, not "
                       f"{kind!r}")
    kind = iteminfo.check_entity(kind)
    if kind == DROP_TYPE:
        raise NBTError(f"a seeded run's spawn of {kind}: an item entity is set down "
                       f"by drop X Y Z ITEM COUNT, which names the stack it holds")
    explosives = sc.EXPLOSIVES["types"]
    if kind in explosives:
        raise NBTError(f"a seeded run's spawn of {kind}: it explodes, and protocol 1 "
                       f"has no fuse guard")
    if not isinstance(free_will, bool):
        raise NBTError(f"a seeded run's spawn's free will is true or false, not "
                       f"{free_will!r}")
    step = {"op": "spawn_abs", "type": kind, "at": list(cell), "free_will": free_will}
    if text is not None:
        if not isinstance(text, str):
            raise NBTError(f"a seeded run's spawn's NBT is an entity's SNBT text, not "
                           f"{text!r}")
        try:
            tag = parse_snbt(text)
        except NBTError as error:
            raise NBTError(f"a seeded run's spawn of {kind}: its NBT {text} does not "
                           f"read: {error}") from None
        if not isinstance(tag, TagCompound):
            raise NBTError(f"a seeded run's spawn of {kind}: its NBT is a compound, "
                           f"{{...}}, not {text}")
        ids = _entity_ids(tag)
        if "id" in tag and ids[:1] != [kind]:
            raise NBTError(f"a seeded run's spawn of {kind}: its NBT names the id "
                           f"{tag['id']}, and the driver spawns the type the step names")
        riders = sorted(set(ids[1:] if "id" in tag else ids) & explosives)
        if riders:
            raise NBTError(f"a seeded run's spawn of {kind}: its NBT carries "
                           f"{', '.join(riders)}, which explode, and protocol 1 has "
                           f"no fuse guard")
        step["nbt"] = text
    return step


def discard_step(value) -> dict:
    """The protocol-1 ``discard_abs`` step of a seeded run's ``("discard",
    (kind, low, high))``: every live entity of ``kind`` but a player whose
    box meets the box ``low..high`` taken out of the level
    (``Entity.discard``), as a scenario's ``Discard`` does at a copy's
    cells, the driver recording how many. The driver is asked nothing it
    does not do: ``discard_abs`` is protocol 1's since harness H1.

    ``kind`` an entity type the game saves, by its whole id
    (``iteminfo.check_entity``); ``low`` and ``high`` two cells, the box
    between them, whichever way round. Refused (``NBTError``) otherwise, in
    words."""
    if not (isinstance(value, (tuple, list)) and len(value) == 3):
        raise NBTError(f"a seeded run's discard is (type, low, high), not {value!r}")
    kind, low, high = value
    if not isinstance(kind, str):
        raise NBTError(f"a seeded run's discard names an entity type by its id, not "
                       f"{kind!r}")
    kind = iteminfo.check_entity(kind)
    if not (_whole_cell(low) and _whole_cell(high)):
        raise NBTError(f"a seeded run's discard is over a box, two cells of three "
                       f"whole numbers each, not {low!r} and {high!r}")
    low, high = _box(low, high)
    return {"op": "discard_abs", "type": kind, "from": list(low), "to": list(high)}


def place_step(value, hives=()) -> dict:
    """The protocol-1 ``place_abs`` step of a seeded run's ``("place",
    (cell, state))``: the state written at ``cell`` with a full update
    (``Level.setBlock`` with ``Block.UPDATE_ALL``), as a player's placement
    settles it and as a scenario's ``Place`` writes one at a copy's cell --
    the shear station's turf placed dirt, as a sheep's bite leaves it, and
    grass again. The driver is asked nothing it does not do: ``place_abs``
    is protocol 1's since phase 0, and a press stands its lever in by it
    (:func:`press_steps`).

    ``cell`` three whole numbers; ``state`` a state's text the game has
    (``check_state``, whose ``IllegalBlock`` names what it lacks), kept as
    given, and of a block that keeps no block entity, since the driver's
    write makes one empty and nothing here would say what it then holds --
    but for a :data:`HIVE_BLOCK` at a cell of ``hives``, the cells one
    stands at, since a change of state alone keeps the block entity there
    (``LevelChunk.setBlockState`` takes it away only with its block): the
    honey station's hive at another level, as its scenario ``fills`` places
    it -- nor one of ``scenario.EXPLOSIVES``' blocks, which a signal beside it
    primes as it is placed and protocol 1, with no fuse guard, would let
    burst (:func:`spawn_step` refuses the entities). Refused (``NBTError``)
    otherwise, in words, a text that does not parse among it."""
    if not (isinstance(value, (tuple, list)) and len(value) == 2):
        raise NBTError(f"a seeded run's place is (cell, state), not {value!r}")
    cell, text = value
    if not _whole_cell(cell):
        raise NBTError(f"a seeded run's place is at a cell, three whole numbers, "
                       f"not {cell!r}")
    if not isinstance(text, str):
        raise NBTError(f"a seeded run's place writes a block state named by its "
                       f"text, not {text!r}")
    try:
        state = check_state(text)
    except ValueError as error:
        raise NBTError(f"a seeded run's place of {text!r}: {error}") from None
    if state.name in sc.EXPLOSIVES["blocks"]:
        raise NBTError(f"a seeded run's place of {state.name}: it explodes, and "
                       f"protocol 1 has no fuse guard")
    if state.name == HIVE_BLOCK:
        if tuple(cell) not in {tuple(at) for at in hives}:
            raise NBTError(f"a seeded run's place of {state} at {tuple(cell)}: no "
                           f"{HIVE_BLOCK} stands there, and a place changes the state "
                           f"of one that does, which keeps what it holds; one "
                           f"written new would be the driver's, empty")
    elif kind_of(state.name) is not None:
        raise NBTError(f"a seeded run's place of {state}: it keeps a block entity, "
                       f"which the driver's write makes empty, and a place writes "
                       f"a block alone")
    return {"op": "place_abs", "at": list(cell), "state": str(state)}


def placed_hives(save, then, *, dimension=None) -> tuple:
    """``(hives, faults)``: the cells of ``then`` a beehive is placed at
    where the world stores one, a set, which :func:`seeded_steps` takes; and
    each place of one, in words, where the world stores another block, or
    nothing that can be read, and where a place before it in ``then`` wrote
    another block over the hive, which took its block entity away. A bee
    nest is no beehive: placing one for the other changes the block."""
    hives, faults, gone = set(), [], {}
    for verb, value in then:
        if verb != "place":
            continue
        cell, text = tuple(value[0]), value[1]
        state = check_state(text)
        if state.name != HIVE_BLOCK:
            gone[cell] = state
            continue
        said = f"--then place of {text} at {cell}"
        if cell in gone:
            faults.append(f"{said}: the place of {gone[cell]} before it takes the hive "
                          f"there away, and what it holds with it")
            continue
        standing = save.get_block(*cell, dimension=dimension)
        if standing is None or standing.name != HIVE_BLOCK:
            stored = ("nothing that can be read" if standing is None else str(standing))
            faults.append(f"{said}: the world stores {stored} there, and a place "
                          f"changes the state of a hive that stands, which keeps what "
                          f"it holds; one written new would be the driver's, empty")
            continue
        hives.add(cell)
    return hives, faults


def button_hold(button) -> int:
    """The game ticks ``button``, a button's state, stays pressed
    (:data:`BUTTON_HOLDS`, else :data:`WOODEN_BUTTON_HOLD`)."""
    return BUTTON_HOLDS.get(button.name, WOODEN_BUTTON_HOLD)


def press_fault(button) -> str | None:
    """Why ``button``, the state a world stores at a press's cell (None
    where it stores none that can be read), is no button a seeded run can
    press, in words; None where it is one: a button of the game's, by its
    whole id, unpressed, hung by a face and a facing."""
    if button is None:
        return "no block that can be read"
    if not (button.name.endswith("_button") and is_block(button.name)):
        return f"{button.canonical()}, which is no button"
    if button.properties.get("powered", "false") != "false":
        return f"{button.canonical()}, a button already pressed"
    if not ({"face", "facing"} <= set(button.properties)):
        return f"{button.canonical()}, a button that names no face or no facing"
    return None


#: The cell a block's ``facing`` names, as a step from it.
_FACING_STEPS = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
                 "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def press_watchers(save, cell, dimension=None) -> list:
    """The cells beside ``cell`` holding an observer that watches it (an
    observer watches the cell its ``facing`` names), in the order of
    :data:`_FACING_STEPS`: what a press's stand-in lever would pulse, since
    it changes the cell's state more often than a press does
    (:func:`press_steps`)."""
    found = []
    for step in _FACING_STEPS.values():
        beside = tuple(a + b for a, b in zip(cell, step))
        state = save.get_block(*beside, dimension=dimension)
        if state is None or state.name != "minecraft:observer":
            continue
        facing = state.canonical().properties.get("facing")
        if _FACING_STEPS.get(facing) == tuple(-a for a in step):
            found.append(beside)
    return found


def press_steps(cell, button) -> list:
    """The protocol-1 steps of a seeded run's ``("press", cell)``,
    ``button`` the unpressed button the world stores at ``cell``: a lever
    stood in its place, hung by the button's face and facing and off
    (``place_abs``, a full update); the lever pulled on (``pull_abs``);
    the button's hold waited (:func:`button_hold`); the lever pulled off;
    and the button put back as the world stores it (``place_abs``).

    Protocol 1 presses no button at an absolute cell -- ``Bench.java``'s
    ``press`` is the test helper's ``pressButton``, at a cell counted from
    the test's own origin, which the server draws anew each launch -- and a
    lever stands in for it exactly: ``ButtonBlock.press`` and
    ``LeverBlock.pull`` each set the block powered with
    ``setBlockAndUpdate`` and update the neighbors of its own cell and of
    the block it hangs on (``updateNeighbours``), as the button's release
    does at the end of its hold, and the lever pulled off does then; both
    blocks are ``FaceAttachedHorizontalDirectionalBlock``s whose face and
    facing mean one thing, and an unpowered lever put in an unpowered
    button's place, or the button put back, powers nothing (javap 26.3).
    It is exact for what reads the cell's power or its mount, and not for
    what reads the cell's state: the cell changes four times where a press
    changes it twice, and an observer watching it would pulse on the two
    more, so a seeded run refuses a press whose cell an observer watches
    (:func:`press_watchers`). What a player's press does besides -- a sound
    and its game event, and the button's own scheduled tick -- no machine
    of this library reads.
    The steps run in the driver's call, after the level's tick, where the
    button's release would run in its scheduled ticks: so a read of the
    same tick as the press or its release is not one the game's own
    order shows, and every read a seeded run takes after a press waits
    for its hold. Refused (``NBTError``) where ``button`` is no button a
    run can press (:func:`press_fault`)."""
    fault = press_fault(button)
    if fault is not None:
        raise NBTError(f"a seeded run's press at {tuple(cell)} finds {fault}")
    lever = BlockState("minecraft:lever", {"face": button.properties["face"],
                                           "facing": button.properties["facing"],
                                           "powered": "false"})
    at = list(cell)
    return [{"op": "place_abs", "at": at, "state": str(lever.canonical())},
            {"op": "pull_abs", "at": at},
            {"op": "wait", "ticks": button_hold(button)},
            {"op": "pull_abs", "at": at},
            {"op": "place_abs", "at": at, "state": str(button.canonical())}]


def seeded_case(boxes, *, puts=(), then=(), wait=SEEDED_WAIT, dimension=None,
                data_version=None, buttons=None, ends=(),
                hives=()) -> game_harness.Case:
    """The protocol-1 case of a seeded run: a token structure of air the
    test server places and fences wherever it draws, the bench's test
    environment, and :func:`seeded_steps`, its ticks bounded by every
    await, every wait, every growth's ticks -- the run does not end while
    one runs -- and two hundred more. It runs in ``dimension``, and in the
    overworld where that is None, as the test server reads a test that
    names none -- so a run names the dimension its boxes are read in.
    ``buttons`` names the button the world stores at each press's cell, and
    each press's hold is among the waits that bound it. ``ends`` are boxes
    read whole only at ``first`` and ``last`` (:func:`seeded_steps`), each
    awaited as every box is. ``hives`` names the cells the world stores a
    beehive at that the steps place one over (:func:`placed_hives`)."""
    version = proven.DATA_VERSION if data_version is None else data_version
    steps = seeded_steps(boxes, puts=puts, then=then, wait=wait, buttons=buttons,
                         ends=ends, hives=hives)
    waited = sum(step["ticks"] for step in steps if step["op"] == "wait") - wait
    grown = sum(value[2] for verb, value in then if verb == "grow")
    return game_harness.Case(
        SEEDED_ID, Schematic.new(*TOKEN, version), steps,
        max_ticks=AWAIT_TICKS * (len(boxes) + len(ends)) + wait + waited + grown + 200,
        dimension=dimension, environment=SEEDED_ENVIRONMENT)


def _snapshot_cells(snapshot) -> dict:
    """``{cell: state text}`` of a protocol-1 box snapshot, its cells
    absolute, in ``(y, z, x)`` order."""
    low = tuple(snapshot["from"])
    high = tuple(snapshot["to"])
    palette = snapshot["palette"]
    cells = snapshot["cells"]
    found = {}
    index = 0
    for y in range(low[1], high[1] + 1):
        for z in range(low[2], high[2] + 1):
            for x in range(low[0], high[0] + 1):
                found[(x, y, z)] = palette[cells[index]]
                index += 1
    return found


def _entity_reads(result, boxes, names=SEEDED_READS, ends=()) -> tuple:
    """``(reads, faults)``: the entity reads of a seeded result, ``reads``
    ``{name: [read, ...]}`` for each of the run's reads ``names``, in the
    order it took them (:func:`read_names`), one read a box in box order --
    each box the read took (:func:`read_boxes`), so ``ends``, the boxes
    read only at ``first`` and ``last``, only in those two --
    every read ``[(id, spot, tag, error, text), ...]``, one an entity the
    driver recorded, in its order. ``tag`` is the entity's text, read;
    None where the driver records no text, its encoding of an entity the
    game would not save, and None too where the text does not read,
    ``error`` then saying why -- so a text this code cannot read is never
    taken for an entity the game would not save (``probe_machines`` gate 2
    keeps the two apart alike). ``spot`` is the cell the text's ``Pos``
    falls in, else the cell the driver's ``pos`` falls in, each read only
    as three finite numbers (:func:`_floor_cell`); None where neither names
    one. ``text`` is the driver's text as it stands, or None."""
    reads = [event for event in result.get("events") or ()
             if event.get("op") == "entities_abs"]
    count = len(boxes)
    taken = {name: [box for _, box in read_boxes(boxes, ends, name)] for name in names}
    expected = sum(len(read) for read in taken.values())
    if len(reads) != expected:
        many = (_HOW_MANY[len(names)] if len(names) < len(_HOW_MANY)
                else str(len(names)))
        run = "a seeded run" if tuple(names) == SEEDED_READS else \
            "a seeded run of these steps"
        if not ends:
            return {}, [f"the run made {len(reads)} entity reads, and {run} makes "
                        f"{len(names) * count}, {many} a box"]
        return {}, [f"the run made {len(reads)} entity reads, and {run} makes "
                    f"{expected}, {many} of each of {_count(count, 'box', 'boxes')} "
                    f"and two of each of {_count(len(ends), 'box', 'boxes')} read "
                    f"only first and last"]
    faults = []

    def entries(event, low, high):
        if [list(low), list(high)] != [list(event.get("from") or ()),
                                       list(event.get("to") or ())]:
            faults.append(f"an entity read of {event.get('from')}..{event.get('to')} "
                          f"stands where the box {low}..{high} was asked")
        found = []
        for entry in event.get("entities") or ():
            ident = entry.get("id")
            text = entry.get("nbt")
            tag = error = None
            if isinstance(text, str):
                try:
                    tag = parse_snbt(text)
                except NBTError as caught:
                    error = str(caught)
            spot = None if tag is None else _floor_of(tag)
            if spot is None:
                spot = _floor_cell(entry.get("pos"))
            found.append((ident, spot, tag, error, text if isinstance(text, str) else None))
        return found

    found = {}
    start = 0
    for name in names:
        events = reads[start:start + len(taken[name])]
        start += len(taken[name])
        found[name] = [entries(event, low, high)
                       for event, (low, high) in zip(events, taken[name])]
    return found, faults


def _game_cell(tag, spot, data_version):
    """Where an entity the game saved stands, as a stored one is read."""
    if tag is None:
        return spot
    found = _entity_cell(tag, data_version)
    return spot if found is None else found


def _entities_version(standing) -> int:
    """The DataVersion the game's own entities in a box are read at: the
    entity chunk's of the first entity the world stores there -- the
    running game's, which a seeded run requires -- or the shipped table's
    where it stores none."""
    for _, version in standing:
        if version is not None:
            return version
    return proven.DATA_VERSION


def _press_faults(events, save, dimension, cells=None) -> list:
    """Each placement of a press (``place_abs``, :func:`press_steps`)
    found holding otherwise than it was put, in words: at each cell, every
    first of two the lever, off, by its whole id and its ``powered``, and
    every second the state the world stores there, each property
    compared with its block's defaults filled in. ``cells``, where given,
    are the cells pressed, and a placement at any other is no press's --
    a ``("place", ...)`` step's, which :func:`_place_faults` judges."""
    faults = []
    made = {}
    for event in events:
        if event.get("op") != "place_abs":
            continue
        cell = tuple(event.get("at") or ())
        if cells is not None and cell not in cells:
            continue
        text = event.get("state")
        order = made.get(cell, 0)
        made[cell] = order + 1
        try:
            found = BlockState.parse(text).canonical() if isinstance(text, str) else None
        except (TypeError, ValueError, AttributeError, NBTError):
            found = None
        if order % 2 == 0:
            if (found is None or found.name != "minecraft:lever"
                    or found.properties.get("powered") != "false"):
                faults.append(f"the press at {cell} stood a lever, off, in the "
                              f"button's place, and the game holds {text} there")
            continue
        stored = save.get_block(*cell, dimension=dimension) if len(cell) == 3 else None
        if stored is None or found is None or found != stored.canonical():
            kept = "nothing that can be read" if stored is None else stored.canonical()
            faults.append(f"the press at {cell} put the button back as the world "
                          f"stores it, {kept}, and the game holds {text} there")
    return faults


def _place_faults(events, then, stopped) -> list:
    """Each ``("place", (cell, state))`` of ``then`` matched, in order, to
    the ``place_abs`` event at its cell, a press's placements left out (a
    press's cell is never a place's, :func:`run_seeded` refuses it): one
    that left none is found where the driver did not stop (where it did, that
    error already says why the steps after it left nothing), and one whose
    event holds another block there than ``state`` names, or a property
    ``state`` names at another value, is found -- the event's state is the
    game's own read of the cell straight after its write, so a placement
    the game took otherwise, or that a block of the world's turned at once,
    is said. What ``state`` leaves out is not asked."""
    faults = []
    pressed = {tuple(value) for verb, value in then if verb == "press"}
    placed = [(tuple(event.get("at") or ()), event) for event in events
              if event.get("op") == "place_abs"
              and tuple(event.get("at") or ()) not in pressed]
    for verb, value in then:
        if verb != "place":
            continue
        cell, text = tuple(value[0]), value[1]
        match = next((i for i, (at, _) in enumerate(placed) if at == cell), None)
        if match is None:
            if not stopped:
                faults.append(f"the place of {text} at {cell} left no place_abs "
                              f"event: the driver wrote nothing there")
            continue
        event = placed[match][1]
        placed = placed[match + 1:]
        found = event.get("state")
        try:
            asked = BlockState.parse(text)
            game = (BlockState.parse(found).canonical() if isinstance(found, str)
                    else None)
        except (TypeError, ValueError, AttributeError, NBTError):
            game = None
        if game is None:
            faults.append(f"the place of {text} at {cell}: what the game holds there "
                          f"after it, {found!r}, does not read")
            continue
        if game.name != asked.name or any(game.properties.get(key) != wanted
                                          for key, wanted in asked.properties.items()):
            faults.append(f"the place of {text} at {cell}: the game holds {game} "
                          f"there after it")
    return faults


def seeded_faults(result, save, boxes, *, holds=(), dimension=None, then=(),
                  expects=(), same=(), counts=(), ends=(), ranges=(), entities_at=(),
                  movers=(), same_blocks=(), emptied=(), entities_in=(),
                  entities_counted=()) -> list:
    """What a seeded run's protocol-1 ``result`` shows standing otherwise
    than ``save`` stores it, or otherwise than it was asked to, each in
    words; empty where nothing differs.

    ``boxes`` are ``(low, high)`` pairs in the order the run read them;
    ``holds`` ``(cell, item, count)`` triples, ``item`` None for every item
    together; ``then`` the steps the run took after its puts, as
    :func:`seeded_steps` took them, which say what reads it took and in
    what order (:func:`read_names`); ``expects`` ``(name, cell, state)``
    triples, ``state`` a :class:`~heaton_voxel.blocks.BlockState`; ``same``
    ``(name, other, box)`` triples, ``box`` one of ``boxes``; ``counts``
    ``(name, cell, item, count)``, a count as ``holds`` asks one, of the
    read ``name`` in place of the last; ``ranges`` ``(name, cell, item, low,
    high)``, a count in the read ``name`` held to ``low`` to ``high``, both
    counted, as a count that is chance is asked (``--holds-between``);
    ``ends`` the boxes read whole only at ``first`` and ``last``
    (:func:`read_boxes`), every one judged as a box of ``boxes`` is at
    those two reads, and a read between asked nothing of one. Each stored
    thing is read at the DataVersion of the chunk that stores it, the
    running game's, which the run required.

    * a step the driver could not perform (an ``error`` event), a put the
      game would not take from a player, a drop that did not make its one
      item entity (``spawn_abs``'s ``uuids`` and ``failed``) or, where no
      step stopped the driver, left no ``spawn_abs`` event at its cell,
      each drop of ``then`` matched in order -- and a spawn so, its one
      entity of its type, and spawned with the free will it was asked
      with, or without it (``spawn_abs``'s ``free_will``); a discard that
      took none of its type away (``discard_abs``'s ``by_type``) or, where
      no step stopped the driver, left no ``discard_abs`` event over its
      box -- and a use
      that found no lever --
      a press's two pulls among them (:func:`press_steps`) -- and each of a
      press's placements found holding otherwise than it was put: the
      lever, off, at each first of a cell's two, and the button as the
      world stores it at each second;
    * a box with no snapshot of one of the run's reads, ``<name>_<i>``;
    * as many entity reads as the run's reads ask, one a box each;
    * every cell of a box in the game's first snapshot, taken before any
      put or step: a state other than the one the world stores there, each
      read with its block's defaults filled in (``BlockState.canonical``),
      as the game names every property;
    * every block entity stored in a box, against the game's first
      snapshot, taken before any put: one the game holds none of at its
      cell, and one whose contents ``Contents.read`` reads otherwise --
      typed, so what the game rewrites as it loads is read as it reads it;
      and a block entity the game holds where the world stores none; and
      what a chunk the box touches stores that no read here can place
      (:func:`_stored_block_entities`), or entity storage that cannot be
      read (:func:`_stored_entities`);
    * every entity stored in a box, found by its id in its cell, with an
      equal ``Occupant.read``, in the first entity read and in the last,
      which follows every tick of the run -- so a cart's play state and a
      frame's stored ``Rotation``, which the game rewrites, are read as it
      reads them; one there the game would not save, and one there whose
      text does not read, each said as what it is (:func:`_entity_reads`);
      an entity the game holds in a box that the world does not store, in
      either read; and one an entity read holds that neither its text nor
      the driver's ``pos`` places in a cell, which never drops out unsaid;
    * each of ``holds`` counted in the game's last snapshot: a cell in no
      box; one holding no container -- no block entity there, or one of a
      block that holds no container (``block_facts``' slots, one or more,
      as ``probe_machines`` tells a container), so a comparator's or any
      other block entity with no ``Items`` is never read as a container
      holding nothing -- and a count other than the one asked;
    * where the result keeps the corner the test server drew for its own
      token test, a token that meets a box, since its fence would stand
      in the machine;
    * each of ``expects``, ``same``, ``counts`` and ``ranges`` naming a
      read the steps do not take, which is judged no further: a name no
      step takes is counted nowhere else, and an expectation nothing
      judged never passes;
    * each of ``counts``, as each of ``holds`` is, in the game's snapshot
      of the read it names, and each of ``ranges`` so, its count outside
      its range found;
    * each of ``expects``: the cell in no box the read takes -- a cell
      only a box of ``ends`` holds, asked of a read between, said so -- and
      the block the read ``name`` holds there another than ``state``
      names, or a property ``state`` names at another value -- what
      ``state`` leaves out is not asked;
    * each of ``same``: the box in the read ``other`` not as in the read
      ``name``, cell for cell -- each state, each block entity's text and
      each entity's, with the cell it stands in -- every difference named
      (:func:`_same_faults`), a box of ``ends`` only of ``first`` and
      ``last``; and each of ``same_blocks`` so, its states and block
      entities alone;
    * each of ``entities_at``, ``(name, cell, kind, resting, paths)``: in
      the read ``name``, exactly one entity of ``kind`` with its ``Pos`` in
      ``cell``, wherever in it, resting where ``resting`` and each of
      ``paths`` as asked (:func:`_entity_at_faults`) -- read off the
      entity reads the run takes already, the driver asked nothing new;
    * each of ``movers``, ``(kind, cell, to)``: the entity of ``kind``
      the world stores in ``cell`` looked for, in the last entity read, in
      ``to`` in its place, with an equal ``Occupant.read`` -- a cart sent
      along its track and left at its other stop -- and none stored there
      found as that; in the first read it stands in its own cell, as every
      stored entity does. Without one, the rule stands: every stored
      entity in its own cell first and last;
    * each of ``emptied``, ``(kind, cell)``: the container entity of
      ``kind`` the world stores in ``cell`` held in the first read as
      every stored entity is, and in the last by its kind and its place --
      its own cell, or the one a ``movers`` entry from that cell names --
      holding nothing, whatever else of it moved: one there whose text
      reads as no entity a case here reads, so what it holds is not
      counted, and one still holding anything, are found, and none stored
      there as that. The game is asked nothing new
      (``--emptied``);
    * each of ``entities_in``, ``(name, kind, low, high)``: in the read
      ``name``, exactly one entity of ``kind`` whose ``Pos`` lies in the
      box ``low..high``, wherever in it (:func:`_entity_in_faults`) -- a
      rider that rests somewhere in two cells -- read off the entity reads
      the run takes already (``--entity-in``);
    * each of ``entities_counted``, ``(name, kind, fewest, most, low,
      high)``: in the read ``name``, ``fewest`` to ``most`` entities of
      ``kind`` whose ``Pos`` lies in the box, each one that reads
      (:func:`_entities_counted_faults`) -- a herd counted, off the entity
      reads the run takes already (``--entities-in``);
    * each ``("place", (cell, state))`` of ``then`` matched to its
      ``place_abs`` event and the state the game holds after it held to
      ``state`` (:func:`_place_faults`), a press's own placements left to
      the press."""
    boxes = [_box(low, high) for low, high in boxes]
    ends = [_box(low, high) for low, high in ends]
    every = boxes + ends
    dim = save.dimension(dimension)
    faults = []
    events = list(result.get("events") or ())
    for event in events:
        if event.get("op") == "error":
            faults.append(f"the driver could not perform a step: "
                          f"{event.get('error')} ({event.get('step', 'await_ticking')})")
        elif event.get("op") == "put_abs" and not event.get("done"):
            faults.append(f"the put at {tuple(event.get('at') or ())} found "
                          f"{event.get('found')}: {event.get('why')}")
        elif event.get("op") == "pull_abs" and event.get("pulled") is not True:
            faults.append(f"the use at {tuple(event.get('at') or ())} found "
                          f"{event.get('state')}, which is no lever: nothing was "
                          f"pulled there")
        elif event.get("op") == "spawn_abs" and (
                event.get("failed") or len(event.get("uuids") or ()) != 1):
            why = "; ".join(str(reason) for reason in event.get("failed") or ())
            what = ("drop" if event.get("type") == DROP_TYPE
                    else f"spawn of {event.get('type')}")
            faults.append(f"the {what} at {tuple(event.get('at') or ())} made "
                          f"{len(event.get('uuids') or ())} {event.get('type')} "
                          f"entities, where it makes one"
                          + (f": {why}" if why else ""))
    stopped = any(event.get("op") == "error" for event in events)
    # Each drop and spawn of ``then`` is matched, in order, to the
    # ``spawn_abs`` event at its cell of its type, and each discard to the
    # ``discard_abs`` event over its box: one that left none is found where
    # no step stopped the driver -- where one did, that error already says
    # why the steps after it left nothing.
    spawned = [(tuple(event.get("at") or ()), event.get("type"), event)
               for event in events if event.get("op") == "spawn_abs"]
    discarded = [((tuple(event.get("from") or ()), tuple(event.get("to") or ())), event)
                 for event in events if event.get("op") == "discard_abs"]
    for verb, value in then:
        if verb in ("drop", "spawn"):
            cell = tuple(value[0])
            kind = DROP_TYPE if verb == "drop" else iteminfo.check_entity(value[1])
            match = next((i for i, (at, ident, _) in enumerate(spawned)
                          if at == cell and ident == kind), None)
            if match is None:
                if stopped:
                    continue
                if verb == "drop":
                    faults.append(f"the drop at {cell} left no spawn_abs event: the "
                                  f"driver made no item there")
                else:
                    faults.append(f"the spawn of {kind} at {cell} left no spawn_abs "
                                  f"event: the driver made no {kind} there")
                continue
            event = spawned[match][2]
            spawned = spawned[match + 1:]
            if verb == "spawn" and event.get("free_will") is not value[3]:
                asked = "with free will" if value[3] else "with no free will"
                given = ("with free will" if event.get("free_will") is True
                         else "with no free will" if event.get("free_will") is False
                         else f"its free will {event.get('free_will')!r}")
                faults.append(f"the spawn of {kind} at {cell} was asked {asked}, and "
                              f"the driver spawned it {given}")
        elif verb == "discard":
            kind = iteminfo.check_entity(value[0])
            box = tuple(tuple(corner) for corner in _box(value[1], value[2]))
            match = next((i for i, (over, _) in enumerate(discarded) if over == box),
                         None)
            if match is None:
                if not stopped:
                    faults.append(f"the discard of {kind} over {box[0]}..{box[1]} left "
                                  f"no discard_abs event: the driver took nothing "
                                  f"away there")
                continue
            event = discarded[match][1]
            discarded = discarded[match + 1:]
            by_type = event.get("by_type") if isinstance(event.get("by_type"), dict) else {}
            took = by_type.get(kind, 0)
            if not isinstance(took, int) or isinstance(took, bool) or took < 1:
                faults.append(f"the discard of {kind} over {box[0]}..{box[1]} found "
                              f"none there: no {kind} stood in the box to be taken "
                              f"away")
    faults += _press_faults(events, save, dim.name,
                            cells={tuple(value) for verb, value in then
                                   if verb == "press"}
                            if any(verb == "place" for verb, _ in then) else None)
    faults += _place_faults(events, then, stopped)
    origin = result.get("origin")
    if isinstance(origin, list) and len(origin) == 3:
        fence = (tuple(int(v) - 1 for v in origin),
                 tuple(int(v) + size for v, size in zip(origin, TOKEN)))
        for low, high in every:
            if all(fence[0][i] <= high[i] and low[i] <= fence[1][i] for i in range(3)):
                faults.append(f"the test server stood its own test at "
                              f"{tuple(origin)}, whose fence meets the box "
                              f"{low}..{high}")
    snapshots = result.get("snapshots") or {}
    names = read_names(then)
    entity_reads, read_faults = _entity_reads(result, boxes, names, ends)
    first_reads = entity_reads.get("first", [])
    last_reads = entity_reads.get("last", [])
    faults += read_faults
    movers_met = set()
    emptying = {(kind, tuple(cell)) for kind, cell in emptied}
    emptied_met = set()
    for index, (low, high) in enumerate(every):
        shots = [snapshots.get(f"{word}_{index}") for word in ("first", "last")]
        if None in shots:
            faults.append(f"the run took no {'first' if shots[0] is None else 'last'} "
                          f"snapshot of the box {low}..{high}")
            continue
        first, _ = shots
        states = _snapshot_cells(first)
        for cell in sorted(states, key=_yzx):
            standing = save.get_block(*cell, dimension=dim.name)
            try:
                game_state = BlockState.parse(states[cell]).canonical()
            except (TypeError, ValueError, AttributeError) as error:
                faults.append(f"{cell}: what the game's first snapshot holds there "
                              f"does not read: {error}")
                continue
            if standing is None:
                faults.append(f"{cell}: the world stores no block that can be read "
                              f"there, and the game's first snapshot holds "
                              f"{game_state}")
            elif standing.canonical() != game_state:
                faults.append(f"{cell}: the world stores {standing.canonical()} there, "
                              f"and the game's first snapshot holds {game_state}")
        held = dict(first.get("block_entities") or {})
        stored = {}
        for chunk in _chunks(low, high):
            accessor = dim.blocks(*chunk)
            version = accessor.data_version if accessor is not None else None
            placed, unplaced = _stored_block_entities(dim, chunk, low, high)
            faults += unplaced
            for cell, tag in placed:
                stored[cell] = (tag, version)
        for cell in sorted(stored, key=_yzx):
            tag, version = stored[cell]
            key = ",".join(str(c) for c in cell)
            text = held.pop(key, None)
            kind = tag.get("id")
            if text is None:
                faults.append(f"{cell}: the world stores a {kind} block entity "
                              f"there, and the game's first snapshot holds none")
                continue
            try:
                game_tag = parse_snbt(text)
                game_kind = kind_of(BlockState.parse(states[cell]).name)
                if game_kind is None:
                    raise NBTError(f"the game holds {states[cell]} there, which "
                                   f"keeps no block entity")
                game_tag = TagCompound([("id", TagString(game_kind)),
                                        *((k, v) for k, v in game_tag.items()
                                          if k != "id")])
                written = Contents.read(tag, version)
                found = Contents.read(game_tag, version)
            except (NBTError, TypeError, ValueError, KeyError) as error:
                faults.append(f"{cell}: what the game holds there does not read "
                              f"beside what the world stores: {error}")
                continue
            if written != found:
                faults.append(f"{cell}: the world stores a {kind} holding "
                              f"{written.describe()}, and the game's first snapshot "
                              f"holds {found.describe()}")
        for key in sorted(held, key=lambda k: _yzx(tuple(int(c) for c in k.split(",")))):
            faults.append(f"({key.replace(',', ', ')}): the game holds a block "
                          f"entity there, {held[key]}, and the world stores none")
        standing = []
        for chunk in _chunks(low, high):
            version, found, unread = _stored_entities(dim, chunk, low, high)
            if unread is not None:
                faults.append(unread)
                continue
            for _, tag in found:
                standing.append((tag, version))
        for word, reads in (("first", first_reads), ("last", last_reads)):
            if index >= len(reads):
                continue
            read_version = _entities_version(standing)
            seen = []
            for ident, spot, tag, unparsed, _ in reads[index]:
                at = _game_cell(tag, spot, read_version)
                if at is None:
                    why = "" if unparsed is None else f" (its text does not read: {unparsed})"
                    faults.append(f"the game's {word} entity read of the box "
                                  f"{low}..{high} holds a {ident} that neither its "
                                  f"text nor its pos places in a cell{why}")
                elif _inside(at, low, high):
                    seen.append((ident, at, tag, unparsed))
            for tag, version in standing:
                ident = tag.get("id")
                cell = _entity_cell(tag, version)
                # A mover (--mover) stored here is looked for, in the last
                # read, in the cell it was asked to come to instead.
                moved = None
                if word == "last":
                    moved = next((tuple(to) for kind, at, to in movers
                                  if kind == ident and tuple(at) == cell), None)
                    if moved is not None:
                        movers_met.add((ident, cell))
                wanted = cell if moved is None else moved
                # An entity --emptied names is held in the last read by its
                # kind and its place, holding nothing, and not to what it
                # was stored holding.
                empties = word == "last" and (ident, cell) in emptying
                if empties:
                    emptied_met.add((ident, cell))
                match = next((i for i, (other, at, _, _) in enumerate(seen)
                              if other == ident and at == wanted), None)
                if match is None:
                    if moved is None:
                        faults.append(f"{cell}: the world stores a {ident} there, and "
                                      f"the game's {word} entity read holds none there")
                    else:
                        faults.append(f"{cell}: the world stores a {ident} there, "
                                      f"which --mover asks at {moved} in the last read, "
                                      f"and the game's last entity read holds none at "
                                      f"{moved}")
                    continue
                _, _, game_tag, unparsed = seen.pop(match)
                if unparsed is not None:
                    faults.append(f"{cell}: the game's {word} entity read holds a "
                                  f"{ident} there whose text does not read: {unparsed}")
                    continue
                if game_tag is None:
                    faults.append(f"{cell}: the game would not save the {ident} "
                                  f"there in its {word} entity read")
                    continue
                try:
                    written = Occupant.read(tag, version).occupant
                    found = Occupant.read(game_tag, version).occupant
                except (NBTError, TypeError, ValueError) as error:
                    faults.append(f"{cell}: the {ident} there does not read beside "
                                  f"what the world stores: {error}")
                    continue
                if empties:
                    asked = (f"--emptied asks the {ident} the world stores at {cell} "
                             f"empty in the last read")
                    if found.raw:
                        faults.append(f"{wanted}: {asked}, and the game's last entity "
                                      f"read holds one at {wanted} that reads as no "
                                      f"entity a case here reads, so what it holds is "
                                      f"not counted")
                    elif found.count():
                        faults.append(f"{wanted}: {asked}, and the game's last entity "
                                      f"read holds {found.describe()} at {wanted}")
                    continue
                if written != found:
                    if moved is None:
                        faults.append(f"{cell}: the world stores {written.describe()}, "
                                      f"and the game's {word} entity read holds "
                                      f"{found.describe()}")
                    else:
                        faults.append(f"{moved}: the world stores {written.describe()} "
                                      f"at {cell}, which --mover asks here in the last "
                                      f"read, and the game's last entity read holds "
                                      f"{found.describe()} here")
            for ident, cell, _, _ in seen:
                faults.append(f"{cell}: the game's {word} entity read holds a "
                              f"{ident} there, which the world does not store")
    if last_reads:
        for kind, at, to in movers:
            if (kind, tuple(at)) not in movers_met:
                faults.append(f"--mover asks the {kind} the world stores at "
                              f"{tuple(at)} at {tuple(to)} in the last read, and the "
                              f"world stores none at {tuple(at)} in a box the run read")
        for kind, at in sorted(emptying - emptied_met, key=lambda pair: _yzx(pair[1])):
            faults.append(f"--emptied asks the {kind} the world stores at {at} empty "
                          f"in the last read, and the world stores none at {at} in a "
                          f"box the run read")
    for name in names:
        if name in SEEDED_READS:
            continue
        for index, (low, high) in enumerate(boxes):
            if f"{name}_{index}" not in snapshots:
                faults.append(f"the run took no {name} snapshot of the box "
                              f"{low}..{high}")
    # A name the steps do not take is counted nowhere above, so it is
    # refused here, by name, rather than judging nothing without a word.
    taken = f"its reads are {', '.join(names)}"
    asked = []
    for name, cell, state in expects:
        if name not in names:
            faults.append(f"--expect asks the read {name!r}, which the run's steps "
                          f"do not take: {taken}")
        else:
            asked.append((name, cell, state))
    faults += _expect_faults(snapshots, boxes, asked, ends)
    for name, other, box in same:
        unknown = [word for word in (name, other) if word not in names]
        for word in unknown:
            faults.append(f"--same asks the read {word!r}, which the run's steps "
                          f"do not take: {taken}")
        if not unknown:
            faults += _same_faults(snapshots, entity_reads, boxes, name, other, box,
                                   ends)
    for name, other, box in same_blocks:
        unknown = [word for word in (name, other) if word not in names]
        for word in unknown:
            faults.append(f"--same-blocks asks the read {word!r}, which the run's "
                          f"steps do not take: {taken}")
        if not unknown:
            faults += _same_faults(snapshots, entity_reads, boxes, name, other, box,
                                   ends, entities=False)
    asked_at = []
    for name, cell, kind, resting, paths in entities_at:
        if name not in names:
            faults.append(f"--entity-at asks the read {name!r}, which the run's steps "
                          f"do not take: {taken}")
        else:
            asked_at.append((name, cell, kind, resting, paths))
    faults += _entity_at_faults(entity_reads, boxes, asked_at, ends)
    asked_in = []
    for name, kind, low, high in entities_in:
        if name not in names:
            faults.append(f"--entity-in asks the read {name!r}, which the run's steps "
                          f"do not take: {taken}")
        else:
            asked_in.append((name, kind, low, high))
    faults += _entity_in_faults(entity_reads, boxes, asked_in, ends)
    asked_counted = []
    for name, kind, fewest, most, low, high in entities_counted:
        if name not in names:
            faults.append(f"--entities-in asks the read {name!r}, which the run's "
                          f"steps do not take: {taken}")
        else:
            asked_counted.append((name, kind, fewest, most, low, high))
    faults += _entities_counted_faults(entity_reads, boxes, asked_counted, ends)
    asked_counts = [("last", cell, item, count) for cell, item, count in holds]
    for name, cell, item, count in counts:
        if name not in names:
            faults.append(f"--holds-at asks the read {name!r}, which the run's steps "
                          f"do not take: {taken}")
        else:
            asked_counts.append((name, cell, item, count))
    for name, cell, item, low, high in ranges:
        if name not in names:
            faults.append(f"--holds-between asks the read {name!r}, which the run's "
                          f"steps do not take: {taken}")
        else:
            asked_counts.append((name, cell, item, (low, high)))
    faults += _count_faults(snapshots, boxes, asked_counts, ends)
    return faults


def _box_index(boxes, cell):
    """The index of the first of ``boxes`` that holds ``cell``, or None."""
    return next((index for index, (low, high) in enumerate(boxes)
                 if _inside(cell, low, high)), None)


def _count_faults(snapshots, boxes, counts, ends=()) -> list:
    """Each of ``counts``, ``(name, cell, item, count)``, counted in the
    game's snapshot of the read ``name`` of the box holding ``cell``: a
    cell in no box; one holding no container there -- no block entity, or
    one of a block that holds no container (``block_facts``' slots, one or
    more, as ``probe_machines`` tells a container), so a comparator's or
    any other block entity with no ``Items`` is never read as a container
    holding nothing -- and a count other than the one asked, ``item`` None
    for every item together; a count given as ``(low, high)`` is a range,
    both counted, and a count outside it is found. A snapshot the run did
    not take is found once, where the run's reads are counted, and not
    again here. ``ends`` are the boxes read only at ``first`` and ``last``
    (:func:`read_boxes`)."""
    faults = []
    read_states = {}
    for name, cell, item, count in counts:
        cell = tuple(cell)
        where = _read_index(boxes, ends, name, cell)
        if where is None:
            if _end_only(boxes, ends, name, cell):
                faults.append(f"{cell}: a count is asked in the read {name} of a cell "
                              f"only a box read at first and last holds")
            else:
                faults.append(f"{cell}: a count is asked of a cell in no box")
            continue
        shot = snapshots.get(f"{name}_{where}")
        if shot is None:
            continue
        text = (shot.get("block_entities") or {}).get(",".join(str(c) for c in cell))
        bounds = count if isinstance(count, tuple) else (count, count)
        asked = (f"{count[0]} to {count[1]}" if isinstance(count, tuple) else f"{count}")
        asked += f" {'of any item' if item is None else item}"
        try:
            if (name, where) not in read_states:
                read_states[(name, where)] = _snapshot_cells(shot)
            state = BlockState.parse(read_states[(name, where)][cell])
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
            faults.append(f"{cell}: what the game holds there does not read: {error}")
            continue
        # A count is of a container: a block whose block entity has slots,
        # as the probe tells one. Any other block entity -- a comparator's,
        # which keeps no Items -- is no container, never one holding nothing.
        if text is None or not pm._has_slots(state):
            faults.append(f"{cell}: {asked} was asked, and the game's {name} "
                          f"snapshot holds no container there")
            continue
        try:
            stacks = parse_snbt(text).get("Items") or []
            total = sum(int(stack.get("count", 1)) for stack in stacks
                        if item is None or str(stack.get("id")) == item)
        except (NBTError, TypeError, ValueError, AttributeError) as error:
            faults.append(f"{cell}: what the game holds there does not read: {error}")
            continue
        if not bounds[0] <= total <= bounds[1]:
            faults.append(f"{cell}: {asked} was asked, and the game's {name} snapshot "
                          f"holds {total}")
    return faults


def _expect_faults(snapshots, boxes, expects, ends=()) -> list:
    """Each of ``expects``, ``(name, cell, state)``, the read ``name``'s
    snapshot of the box holding ``cell`` held to ``state``: its block, and
    each property ``state`` names. A snapshot the run did not take is
    found once, where the run's reads are counted, and not again here.
    ``ends`` are the boxes read only at ``first`` and ``last``
    (:func:`read_boxes`): a cell only one of them holds, asked of a read
    between, is said so."""
    faults = []
    read = {}           # each snapshot asked, its cells read once
    for name, cell, state in expects:
        cell = tuple(cell)
        index = _read_index(boxes, ends, name, cell)
        if index is None:
            if _end_only(boxes, ends, name, cell):
                faults.append(f"{cell}: --expect asks the read {name} of a cell only "
                              f"a box read at first and last holds")
            else:
                faults.append(f"{cell}: --expect asks the read {name} of a cell in "
                              f"no box")
            continue
        shot = snapshots.get(f"{name}_{index}")
        if shot is None:
            continue
        try:
            if (name, index) not in read:
                read[name, index] = _snapshot_cells(shot)
            held = BlockState.parse(read[name, index][cell])
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
            faults.append(f"{cell}: what the game held there in the read {name} does "
                          f"not read: {error}")
            continue
        wrong = held.name != state.name or any(
            held.properties.get(key) != value for key, value in state.properties.items())
        if wrong:
            faults.append(f"{cell}: --expect asked {state} in the read {name}, and the "
                          f"game held {held} there")
    return faults


#: How many differences a ``--same`` fault names before it counts the rest.
_SAME_SHOWN = 8


def _same_faults(snapshots, entity_reads, boxes, name, other, box, ends=(), *,
                 entities=True) -> list:
    """The box ``box`` in the read ``other`` held to the read ``name``, cell
    for cell: every state, every block entity's text, and every entity's
    text with the cell it stands in, as the driver recorded them. One fault
    naming the differences, the first :data:`_SAME_SHOWN` of them and how
    many more; none where the two are equal, or where a snapshot or an
    entity read is missing, which is found where the run's reads are
    counted. A box of ``ends``, read only at ``first`` and ``last``
    (:func:`read_boxes`), is compared only between those two. With
    ``entities`` false (``--same-blocks``) its states and block entities
    alone are compared, and its entities are left to what judges them --
    the first and last reads' rule, ``--entity-at`` and ``--mover`` -- so
    a cart sent away and back, whose place in its cell and yaw its trips
    rewrite, leaves its box the same."""
    option = "--same" if entities else "--same-blocks"
    box = _box(*box)
    every = list(boxes) + [_box(*end) for end in ends]
    if box not in every:
        return [f"{option} asks of the box {box[0]}..{box[1]}, which the run did not "
                f"read"]
    index = every.index(box)
    if index >= len(boxes):
        between = [word for word in (name, other) if word not in SEEDED_READS]
        if between:
            return [f"{option} asks of the box {box[0]}..{box[1]} in the read "
                    f"{between[0]}, and the run reads that box only at first and "
                    f"last"]
    shots = [snapshots.get(f"{word}_{index}") for word in (name, other)]
    if None in shots:
        return []
    try:
        cells = [_snapshot_cells(shot) for shot in shots]
    except (KeyError, IndexError, TypeError, ValueError) as error:
        return [f"the box {box[0]}..{box[1]} in the reads {name} and {other} does not "
                f"read: {error}"]
    differences = []
    for cell in sorted(set(cells[0]) | set(cells[1]), key=_yzx):
        one, two = cells[0].get(cell), cells[1].get(cell)
        if one != two:
            differences.append(f"{cell} {one} in {name}, {two} in {other}")
    held = [dict(shot.get("block_entities") or {}) for shot in shots]
    for key in sorted(set(held[0]) | set(held[1]),
                      key=lambda k: _yzx(tuple(int(c) for c in k.split(",")))):
        one, two = held[0].get(key), held[1].get(key)
        if one != two:
            cell = f"({key.replace(',', ', ')})"
            if one is None or two is None:
                where = name if one is not None else other
                differences.append(f"{cell} a block entity in {where} alone")
            else:
                differences.append(f"{cell} its block entity {one} in {name}, {two} "
                                   f"in {other}")
    if entities and name in entity_reads and other in entity_reads:
        def standing(word):
            return sorted((str(ident), str(spot), str(text))
                          for ident, spot, _, _, text in entity_reads[word][index])
        ones, twos = standing(name), standing(other)
        for ident, spot, text in ones:
            if (ident, spot, text) in twos:
                twos.remove((ident, spot, text))
            else:
                differences.append(f"{spot} a {ident} in {name} that {other} does not "
                                   f"hold as it stood")
        for ident, spot, _ in twos:
            differences.append(f"{spot} a {ident} in {other} that {name} does not hold "
                               f"as it stands there")
    if not differences:
        return []
    shown = "; ".join(differences[:_SAME_SHOWN])
    more = len(differences) - _SAME_SHOWN
    if more > 0:
        shown += f"; and {_count(more, 'difference', 'differences')} more"
    return [f"the box {box[0]}..{box[1]} in the read {other} is not as in the read "
            f"{name}: {shown}"]


#: How far a resting entity may move across in a tick, squared: the
#: driver's own rule for ``resting`` (``Bench.java``'s ``resting``, D2's
#: rule), horizontal motion squared under 1e-8, which leaves out the fall a
#: standing mob's ``Motion`` carries every tick.
RESTING_MOTION = 1e-8


def _leaf(tag, path: str):
    """The tag at the dotted ``path`` of keys in ``tag``, or None where it
    names nothing: as the driver's ``leaf`` reads one."""
    found = tag
    for part in path.split("."):
        if not isinstance(found, dict):
            return None
        found = found.get(part)
        if found is None:
            return None
    return found


def _leaf_text(leaf) -> str:
    """A leaf as a ``PATH=VALUE`` names it: a string tag's text, any other
    tag's SNBT."""
    if isinstance(leaf, TagString):
        return str(leaf)
    return to_snbt(leaf)


def _leaf_matches(leaf, text: str) -> bool:
    """Whether ``leaf`` is the value ``text`` names, as the driver's
    ``leafMatches`` takes a string: a string tag whose text it is, or any
    tag whose SNBT text it is."""
    if leaf is None:
        return False
    if isinstance(leaf, TagString) and str(leaf) == text:
        return True
    return to_snbt(leaf) == text


def _motion_across(tag):
    """The square of an entity's horizontal ``Motion``, or None where its
    ``Motion`` is no list of three finite numbers."""
    motion = tag.get("Motion") if isinstance(tag, dict) else None
    if not isinstance(motion, list) or len(motion) != 3:
        return None
    try:
        values = [float(v) for v in motion]
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in values):
        return None
    return values[0] * values[0] + values[2] * values[2]


def _read_entities(entity_reads, boxes, ends, name) -> list:
    """Every entity the read ``name`` holds, once each, in the order the
    run took its boxes' reads (:func:`read_boxes`): an entity whose box
    meets two boxes is in the read of each, and is counted once, by the
    text the driver recorded of it (by its id and cell where it recorded
    none)."""
    found, seen = [], set()
    for read in entity_reads.get(name) or ():
        for ident, spot, tag, error, text in read:
            mark = ("text", text) if text is not None else ("spot", ident, spot)
            if mark in seen:
                continue
            seen.add(mark)
            found.append((ident, spot, tag, error, text))
    return found


def _entity_at_faults(entity_reads, boxes, asked, ends=()) -> list:
    """Each of ``asked``, ``(name, cell, kind, resting, paths)``, held to
    the read ``name``: exactly one entity of ``kind`` with its ``Pos`` in
    ``cell``, wherever in the cell it stands -- a cart resting a little
    short of its stop's end block, or off-center, is in its stop -- with
    its horizontal ``Motion`` under :data:`RESTING_MOTION` where
    ``resting``, and each of ``paths``, ``(path, value)``, the value at
    that dotted path of its saved text (:func:`_leaf_matches`). Found, in
    words: a cell in no box the read takes (a cell only a box of ``ends``
    holds, asked of a read between, said so); none there, or more than
    one; one whose text does not read, or that the game would not save;
    one moving; and one whose path holds nothing or another value. A read
    the run did not take is found where the run's reads are counted, and
    not again here."""
    faults = []
    for name, cell, kind, resting, paths in asked:
        cell = tuple(cell)
        if _read_index(boxes, ends, name, cell) is None:
            if _end_only(boxes, ends, name, cell):
                faults.append(f"{cell}: --entity-at asks the read {name} of a cell "
                              f"only a box read at first and last holds")
            else:
                faults.append(f"{cell}: --entity-at asks the read {name} of a cell in "
                              f"no box")
            continue
        if name not in entity_reads:
            continue
        there = [entry for entry in _read_entities(entity_reads, boxes, ends, name)
                 if entry[0] == kind and entry[1] == cell]
        asked_words = f"--entity-at asks one {kind} in the read {name}"
        if len(there) != 1:
            held = "none" if not there else f"{len(there)}"
            faults.append(f"{cell}: {asked_words}, and the game's {name} entity read "
                          f"holds {held} there")
            continue
        ((_, _, tag, error, text),) = there
        if tag is None:
            why = (f"whose text does not read: {error}" if error is not None
                   else "that the game would not save")
            faults.append(f"{cell}: {asked_words}, and the game's {name} entity read "
                          f"holds one there {why}")
            continue
        if resting:
            across = _motion_across(tag)
            if across is None or across >= RESTING_MOTION:
                motion = tag.get("Motion")
                shown = "no Motion" if motion is None else f"Motion {to_snbt(motion)}"
                faults.append(f"{cell}: {asked_words}, resting, and the game's {name} "
                              f"entity read holds one there moving, its {shown}")
        for path, value in paths:
            leaf = _leaf(tag, path)
            if leaf is None:
                faults.append(f"{cell}: {asked_words} with {path} {value}, and the "
                              f"game's {name} entity read holds one there with nothing "
                              f"at {path}")
            elif not _leaf_matches(leaf, value):
                faults.append(f"{cell}: {asked_words} with {path} {value}, and the "
                              f"game's {name} entity read holds one there with {path} "
                              f"{_leaf_text(leaf)}")
    return faults


def _in_read_box(boxes, ends, name, low, high) -> bool:
    """Whether the box ``low..high`` lies whole inside one box the read
    ``name`` takes (:func:`read_boxes`), so every entity in it is in that
    box's entity read."""
    return any(_inside(low, *box) and _inside(high, *box)
               for _, box in read_boxes(boxes, ends, name))


def _entity_in_faults(entity_reads, boxes, asked, ends=()) -> list:
    """Each of ``asked``, ``(name, kind, low, high)``, held to the read
    ``name``: exactly one entity of ``kind`` whose ``Pos`` falls in a cell
    of the box ``low..high``, wherever in it -- BubbleElevator's rider
    rests somewhere in the two cells under the head of its shaft, and
    which was not read -- its text one that reads. Found, in words: a box
    that lies inside no one box the read takes (one only a box of ``ends``
    holds, asked of a read between, said so); none there, or more than
    one; and one whose text does not read, or that the game would not
    save. A read the run did not take is found where the run's reads are
    counted, and not again here."""
    faults = []
    for name, kind, low, high in asked:
        low, high = _box(low, high)
        shown = f"{low}..{high}"
        if not _in_read_box(boxes, ends, name, low, high):
            if (name not in SEEDED_READS and any(_inside(low, *box) and _inside(high, *box)
                                                 for box in ends)):
                faults.append(f"{shown}: --entity-in asks the read {name} of a box only "
                              f"a box read at first and last holds")
            else:
                faults.append(f"{shown}: --entity-in asks the read {name} of a box that "
                              f"lies inside no one box it takes")
            continue
        if name not in entity_reads:
            continue
        there = [entry for entry in _read_entities(entity_reads, boxes, ends, name)
                 if entry[0] == kind and entry[1] is not None
                 and _inside(entry[1], low, high)]
        asked_words = f"--entity-in asks one {kind} in the read {name}"
        if len(there) != 1:
            held = "none" if not there else f"{len(there)}"
            faults.append(f"{shown}: {asked_words}, and the game's {name} entity read "
                          f"holds {held} in the box")
            continue
        ((_, spot, tag, error, _),) = there
        if tag is None:
            why = (f"whose text does not read: {error}" if error is not None
                   else "that the game would not save")
            faults.append(f"{shown}: {asked_words}, and the game's {name} entity read "
                          f"holds one at {spot} {why}")
    return faults


def _entities_counted_faults(entity_reads, boxes, asked, ends=()) -> list:
    """Each of ``asked``, ``(name, kind, fewest, most, low, high)``, held to
    the read ``name``: ``fewest`` to ``most`` entities of ``kind``, both
    counted, whose ``Pos`` falls in a cell of the box ``low..high``,
    wherever in it -- a herd of 24 cows crowded on a pen's hopper, after
    the game culled the 25th -- each counted once however many boxes' reads
    hold it, every one's text one that reads. Found, in words: a box that
    lies inside no one box the read takes (one only a box of ``ends``
    holds, asked of a read between, said so); a count outside the range;
    and each counted whose text does not read, or that the game would not
    save. A read the run did not take is found where the run's reads are
    counted, and not again here."""
    faults = []
    for name, kind, fewest, most, low, high in asked:
        low, high = _box(low, high)
        shown = f"{low}..{high}"
        if not _in_read_box(boxes, ends, name, low, high):
            if (name not in SEEDED_READS and any(_inside(low, *box) and _inside(high, *box)
                                                 for box in ends)):
                faults.append(f"{shown}: --entities-in asks the read {name} of a box "
                              f"only a box read at first and last holds")
            else:
                faults.append(f"{shown}: --entities-in asks the read {name} of a box "
                              f"that lies inside no one box it takes")
            continue
        if name not in entity_reads:
            continue
        there = [entry for entry in _read_entities(entity_reads, boxes, ends, name)
                 if entry[0] == kind and entry[1] is not None
                 and _inside(entry[1], low, high)]
        wanted = f"{fewest}" if fewest == most else f"{fewest} to {most}"
        if not fewest <= len(there) <= most:
            faults.append(f"{shown}: --entities-in asks {wanted} {kind} in the read "
                          f"{name}, and the game's {name} entity read holds "
                          f"{len(there)} in the box")
        for _, spot, tag, error, _ in there:
            if tag is None:
                why = (f"whose text does not read: {error}" if error is not None
                       else "that the game would not save")
                faults.append(f"{shown}: --entities-in asks {wanted} {kind} in the read "
                              f"{name}, and the game's {name} entity read holds one "
                              f"at {spot} {why}")
    return faults


def mover_faults(save, boxes, movers, *, dimension=None, ends=()) -> list:
    """Why each of ``movers``, ``(kind, cell, to)``, cannot be asked of a
    seeded run over ``save``, in words, before anything is seeded: the two
    cells one cell; ``cell`` in no box; a box that holds one of the two
    cells and not the other, named, since the entity is read box by box --
    each box that stores it looks for it at ``to`` in its own last read,
    and each box that holds ``to`` finds there an entity it does not
    store -- so a run of overlapping boxes would find a trip made as
    asked a fault; the world storing no entity of ``kind`` with ``cell``
    its cell, or more than one; and a cell named by two movers. Empty
    where each can be asked."""
    every = [_box(low, high) for low, high in boxes] + [_box(low, high)
                                                        for low, high in ends]
    dim = save.dimension(dimension)
    faults = []
    froms = [tuple(cell) for _, cell, _ in movers]
    for kind, cell, to in movers:
        cell, to = tuple(cell), tuple(to)
        shown = f"--mover {kind} from {cell} to {to}"
        if cell == to:
            faults.append(f"{shown}: the two cells are one, and an entity that "
                          f"stays in its cell is the rule without --mover")
            continue
        if froms.count(cell) > 1:
            faults.append(f"{shown}: {cell} is named by more than one --mover")
            continue
        index = _box_index(every, cell)
        if index is None:
            faults.append(f"{shown}: {cell} lies in no box")
            continue
        split = []
        for other_low, other_high in every:
            holds_cell = _inside(cell, other_low, other_high)
            if holds_cell and not _inside(to, other_low, other_high):
                split.append(f"{shown}: {to} lies outside the box "
                             f"{other_low}..{other_high} that holds {cell}, where "
                             f"the entity is read")
            elif not holds_cell and _inside(to, other_low, other_high):
                split.append(f"{shown}: {cell} lies outside the box "
                             f"{other_low}..{other_high} that holds {to}, which "
                             f"would read the entity there as one the world does "
                             f"not store")
        if split:
            faults += split
            continue
        low, high = every[index]
        found = 0
        for chunk in _chunks(low, high):
            version, stored, unread = _stored_entities(dim, chunk, low, high)
            if unread is not None:
                faults.append(f"{shown}: {unread}")
                found = None
                break
            found += sum(1 for _, tag in stored
                         if tag.get("id") == kind and _entity_cell(tag, version) == cell)
        if found is None:
            continue
        if found != 1:
            held = "none" if found == 0 else str(found)
            faults.append(f"{shown}: the world stores {held} of {kind} there, and "
                          f"--mover asks one")
    return faults


def emptied_faults(save, boxes, emptied, *, dimension=None, ends=()) -> list:
    """Why each of ``emptied``, ``(kind, cell)``, cannot be asked of a
    seeded run over ``save``, in words, before anything is seeded: a cell
    named twice; ``cell`` in no box; the world storing no entity of
    ``kind`` with ``cell`` its cell, or more than one; and the one it
    stores holding nothing already, or reading as no entity a case here
    reads, so that what it holds is not counted -- an entity stored empty
    that comes back empty is the rule without ``--emptied``. A cell named
    twice is said once. Where a ``--mover`` leaves from ``cell``, the run
    looks for the entity empty at the mover's second cell, which
    :func:`seeded_faults` judges and :func:`mover_faults` checks. Empty
    where each can be asked."""
    every = [_box(low, high) for low, high in boxes] + [_box(low, high)
                                                        for low, high in ends]
    dim = save.dimension(dimension)
    faults = []
    cells = [tuple(cell) for _, cell in emptied]
    said = set()
    for kind, cell in emptied:
        cell = tuple(cell)
        shown = f"--emptied {kind} at {cell}"
        if cells.count(cell) > 1:
            if cell not in said:
                said.add(cell)
                faults.append(f"--emptied at {cell}: {cell} is named by more than one "
                              f"--emptied")
            continue
        index = _box_index(every, cell)
        if index is None:
            faults.append(f"{shown}: {cell} lies in no box")
            continue
        low, high = every[index]
        found = []
        unread = None
        for chunk in _chunks(low, high):
            version, stored, unread = _stored_entities(dim, chunk, low, high)
            if unread is not None:
                break
            found += [(tag, version) for _, tag in stored
                      if tag.get("id") == kind and _entity_cell(tag, version) == cell]
        if unread is not None:
            faults.append(f"{shown}: {unread}")
            continue
        if len(found) != 1:
            held = "none" if not found else str(len(found))
            faults.append(f"{shown}: the world stores {held} of {kind} there, and "
                          f"--emptied asks one")
            continue
        ((tag, version),) = found
        try:
            occupant = Occupant.read(tag, version).occupant
        except (NBTError, TypeError, ValueError) as error:
            faults.append(f"{shown}: the {kind} the world stores there does not read: "
                          f"{error}")
            continue
        if occupant.raw:
            faults.append(f"{shown}: the {kind} the world stores there reads as no "
                          f"entity a case here reads, so what it holds is not counted")
        elif not occupant.count():
            faults.append(f"{shown}: the world stores it holding nothing, and an "
                          f"entity that comes back as it is stored is the rule without "
                          f"--emptied")
    return faults


def seeded_record(result) -> dict:
    """A seeded result as ``--vendor`` writes it: the driver's own, less its
    timings -- each event's and each snapshot's ``tick`` and a wait's
    ``waited`` -- and less the corner the test server drew for its own
    token test, so two runs of one world that did the same write one
    file."""
    record = {key: value for key, value in result.items() if key not in _DRAWN}
    record["events"] = [{key: value for key, value in event.items()
                         if key not in _TIMINGS}
                        for event in result.get("events") or ()]
    record["snapshots"] = {name: {key: value for key, value in shot.items()
                                  if key not in _TIMINGS}
                           for name, shot in sorted((result.get("snapshots") or {}).items())}
    return record


# --------------------------------------------------------------------------
# The seeded world: made here, so the run's world and the suite's are one
# --------------------------------------------------------------------------

#: The floor blocks the seeded world's two machines stand on, unturned: a
#: hopper run cased in stone, and ``examples/circuits.py``'s frame-and-cart
#: sample five blocks east of its chest, four blocks of air between them,
#: so no hopper of the run reaches the cart. Both stand in the 26.3
#: fixture's finished chunk (-30, 0), each casing course laid on its grass,
#: whose top is y=62, so every cell of each box that a machine does not
#: write is air.
SEEDED_RUN_AT = (-474, 63, 9)
SEEDED_PAIR_AT = (-467, 63, 10)
#: The finished air chunks the seeded world is padded with round the
#: fixture's own: x -32..-29, z -1..1.
SEEDED_PADDING = ((-512, 0, -16), (-449, 0, 31))
#: The stack the seeded run puts into the hopper run's intake, as a player
#: puts one, after its first reads, and the ticks it waits after the put:
#: the 533 the bytecode gives the 64th ingot to reach the chest, and more.
SEEDED_PUT = 64
SEEDED_RUN_WAIT = 600
#: How far :func:`stand_away` lifts a minecart within its cell, and the
#: ticks the run of a world stood away waits after its first reads.
AWAY_LIFT = 0.5
AWAY_WAIT = 100
#: Where each seeded run's result is vendored, from the repository's root.
SEEDED_VENDOR = "fixtures/machines/seeded/hopper_run.json"
AWAY_VENDOR = "fixtures/machines/seeded/away.json"
#: The 26.4.1 fixture the seeded worlds are padded copies of: four chunks
#: JeffWorld saved, the same four as ``fixtures/v26_4/`` and
#: ``fixtures/modern/`` hold as 26.4 and 26.3 saved them, whose ground
#: every seeded site stands on unchanged.
_MODERN = os.path.join(REPO_ROOT, "fixtures", "v26_4_1")
#: The entity types :func:`stand_away` moves, each an occupant's: the two
#: item frames, and the minecarts.
_FRAME_KINDS = tuple(Occupant.item_frame(None, on="north", glow=glow).kind
                     for glow in (False, True))
_CART_KINDS = tuple(Occupant.minecart(word).kind for word in MINECART_KINDS)


def _not_new(directory, what: str = "a seeded world") -> str | None:
    """Why ``what`` cannot be made in ``directory``, or None where it is not
    there, or is an empty directory."""
    if not os.path.exists(directory):
        return None
    if os.path.isdir(directory) and not os.listdir(directory):
        return None
    return (f"{directory} is there and is not empty: {what} is made in a new "
            f"directory")


def _frame_and_cart() -> Circuit:
    """``examples/circuits.py``'s frame-and-cart sample. The examples are
    scripts, so their directory is on the path only for the import."""
    examples = os.path.join(REPO_ROOT, "examples")
    sys.path.insert(0, examples)
    try:
        import circuits
    finally:
        sys.path.remove(examples)
    return circuits.SAMPLES["frame and cart"]


def seeded_world(directory, *, away=False) -> tuple:
    """The seeded world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, a
    hopper run cased in stone written by ``Builder.machine`` on
    :data:`SEEDED_RUN_AT` at ``run``, from the shipped table, and
    ``examples/circuits.py``'s frame-and-cart sample on
    :data:`SEEDED_PAIR_AT` with ``proof="static"``, since no verdict pins
    it; the session finished, and saved. With ``away``, loaded afresh once
    more, the sample's entities stood away from rest (:func:`stand_away`)
    and saved.

    Gives ``(run, pair, results, finished)``: the two placed, their two
    machine results and what ``finish()`` found; with ``away``, what
    :func:`stand_away` moved after them."""
    fault = _not_new(directory)
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    run = HopperRun(casing="minecraft:stone").at(*SEEDED_RUN_AT)
    pair = _frame_and_cart().at(*SEEDED_PAIR_AT)
    b = Builder(save, dimension=OVERWORLD)
    results = (b.machine(run, proof="run"), b.machine(pair, proof="static"))
    finished = b.finish()
    save.save()
    if not away:
        return run, pair, results, finished
    save = MinecraftSave.load(directory)
    moved = stand_away(save, [pair.box()], OVERWORLD)
    save.save()
    return run, pair, results, finished, moved


def _numbers(values) -> str:
    return "[" + ", ".join(f"{float(v):g}" for v in values) + "]"


def _away_plan(save, dim, tag, kind: str, spot, version) -> tuple:
    """``(cell, {key: tag}, words)``: what :func:`stand_away` writes over
    the stored entity ``tag``, or the refusal of it."""
    def refused(cell, why):
        return NBTError(f"the {kind} at {cell} does not read as an occupant "
                        f"once moved: {why}")

    try:
        before = Occupant.read(tag, version)
    except (NBTError, TypeError, ValueError) as error:
        raise refused(spot, error) from None
    cell = tuple(before.cell)
    if before.occupant.raw:
        raise refused(cell, "it reads raw, kept as stored")
    if kind in _FRAME_KINDS:
        try:
            angles = [float(angle) for angle in tag.get("Rotation", ())]
        except (TypeError, ValueError):
            angles = []
        # The game loads such a frame and discards the angle: setYRot and
        # setXRot log a non-finite one and keep what the entity held, and
        # ItemFrame's setDirection then sets the rotation from Facing
        # (javap, 26.3). A non-finite yaw turned a quarter is still not
        # finite, so the run would ask the game about no frame turned away.
        if len(angles) != 2 or not all(math.isfinite(a) for a in angles):
            raise refused(cell, "its Rotation is not two finite numbers, which the "
                                "game discards as it loads it")
        yaw, pitch = angles
        turned = (yaw + 90.0 + 180.0) % 360.0 - 180.0
        center = [value + 0.5 for value in cell]
        changes = {
            "Rotation": TagList([TagFloat(turned), TagFloat(pitch)],
                                element_type=TAG_FLOAT),
            "Pos": TagList([TagDouble(value) for value in center],
                           element_type=TAG_DOUBLE)}
        words = (f"{cell}: the {kind} stood at its cell's center, "
                 f"{_numbers(center)}, its Rotation {_numbers((yaw, pitch))} "
                 f"turned to {_numbers((turned, pitch))}")
    else:
        above = (cell[0], cell[1] + 1, cell[2])
        block = save.get_block(*above, dimension=dim.name)
        if block is None or block.name not in AIR_BLOCKS:
            said = "no block that can be read" if block is None else str(block)
            # The refusal stands on what is certain: a cart inside a block
            # is no state play leaves, and no run here has read one. It
            # claims nothing of what the game would do with such a cart: no
            # minecart class in 26.3 calls moveTowardsClosestSpace (javap),
            # and what Entity.move does to a cart already in a block is
            # unread.
            raise NBTError(f"the {kind} at {cell} has {said} over it, and a cart "
                           f"lifted into a block stands inside it, which no play "
                           f"leaves and no run here has read")
        x, y, z = (float(value) for value in tag["Pos"])
        changes = {
            "Pos": TagList([TagDouble(x), TagDouble(y + AWAY_LIFT), TagDouble(z)],
                           element_type=TAG_DOUBLE),
            "OnGround": TagByte(0)}
        words = (f"{cell}: the {kind} lifted {AWAY_LIFT:g} within its cell, its "
                 f"Pos y {y:g} to {y + AWAY_LIFT:g}, OnGround 0b")
    moved = TagCompound(tag)
    for key, value in changes.items():
        moved[key] = value
    try:
        after = Occupant.read(moved, version)
    except (NBTError, TypeError, ValueError) as error:
        raise refused(cell, error) from None
    if tuple(after.cell) != cell:
        raise refused(cell, f"it stands in {tuple(after.cell)}, not {cell}")
    if after.occupant.raw:
        raise refused(cell, "it reads raw, kept as stored")
    if after.occupant != before.occupant:
        raise refused(cell, f"it reads as {after.occupant.describe()}, not "
                            f"{before.occupant.describe()}")
    return cell, changes, words


def stand_away(save, boxes, dimension=None) -> list:
    """Every item frame, glow item frame and minecart ``save`` stores in
    ``boxes`` stood away from rest, as the game would never leave one, in
    what the save holds in memory: it saves nothing itself.

    A frame is given ``Pos`` the center of its ``block_pos`` cell and a
    ``Rotation`` whose yaw is turned a quarter, wrapped into [-180, 180),
    its pitch kept; a minecart's ``Pos`` y is raised :data:`AWAY_LIFT`
    within its cell and its ``OnGround`` made ``0b``. Each still reads as
    the occupant it stored, typed, in its own cell (``Occupant.read``), so
    a seeded run of the world asks what the game makes of an occupant
    stored otherwise than at rest. Entities are visited in entity-chunk
    order, then the order each chunk lists them.

    Gives what it moved, one line an entity in words, in cell order.
    Refused (``NBTError``), with nothing changed: a box holding no item
    frame and no minecart; a cart whose cell above is not air, since a cart
    lifted into a block stands inside it, which no play leaves and no run
    here has read; a frame whose ``Rotation`` is not two finite numbers,
    which the game discards as it loads the frame, setting its rotation
    from ``Facing``, so no turn of it stands the frame away; an entity that does not read typed, as the occupant it stored
    in the cell it stored it in, once moved; and entity storage that cannot
    be read."""
    dim = save.dimension(dimension)
    plans = []
    seen = set()
    for corner1, corner2 in boxes:
        low, high = _box(corner1, corner2)
        found_any = False
        for chunk in _chunks(low, high):
            version, found, unread = _stored_entities(dim, chunk, low, high)
            if unread is not None:
                raise NBTError(unread)
            for spot, tag in found:
                kind = str(tag.get("id"))
                if kind not in _FRAME_KINDS + _CART_KINDS:
                    continue
                found_any = True
                if id(tag) in seen:
                    continue
                seen.add(id(tag))
                plans.append((tag, _away_plan(save, dim, tag, kind, spot, version)))
        if not found_any:
            raise NBTError(f"the box {low}..{high} holds no item frame and no "
                           f"minecart to stand away")
    for tag, (_, changes, _) in plans:
        for key, value in changes.items():
            tag[key] = value
    order = sorted(range(len(plans)), key=lambda i: (_yzx(plans[i][1][0]), i))
    return [plans[i][1][2] for i in order]


# --------------------------------------------------------------------------
# The slices' world: the three slices as the writer writes them, worked in
# place by the game
# --------------------------------------------------------------------------

#: Each slice the slices' world holds, in the order it is written -- the
#: order the owner's hand test writes them in -- by its catalog name, with
#: the floor block it stands on, unturned: every one floats over the 26.3
#: fixture's two finished chunks of ground, (-31, 0) and (-30, 0), whose
#: ground tops out at y=65, so every cell of a slice's box that the slice
#: does not write is air and a bench read of the box pins the rule's own
#: layout; every chunk round them is stored (:data:`SEEDED_PADDING`), so
#: no slice reaches a chunk the world lacks; and each stands at an interior
#: hash class -- HopperRun's 0, which no verdict of it needs, the bridge's
#: 13 and the switch's 12 -- where the positional verdicts ran.
SLICES_AT = (("HopperRun", (-474, 72, 2)),
             ("RetractableBridge", (-479, 72, 4)),
             ("LampSwitch", (-494, 72, 2)))
#: Where the slices' seeded run is vendored, from the repository's root.
SLICES_VENDOR = "fixtures/machines/seeded/slices.json"
#: The family fixtures the slices' measures are read from.
_FIXTURES = os.path.join(REPO_ROOT, "fixtures", "machines")
#: The measures the slices' run waits by, each its rule's scenario's own:
#: the switch's lamp lit after its lever, and the bridge out after its
#: lever and back after the second pull.
SLICE_MEASURES = {"LampSwitch": ("lit_after",),
                  "RetractableBridge": ("extended", "retracted")}
#: The reads the slices' run takes after its puts, by name.
SLICE_READS = ("lit", "mid", "out", "back")


def _slice_cells(name: str, placed) -> dict:
    """The world cells of a placed slice its seeded run names, by role."""
    if name == "HopperRun":
        local = {"intake": HopperRun.INTAKE, "chest": HopperRun.CHEST}
    elif name == "LampSwitch":
        local = {"lever": LampSwitch.LEVER, "lamp": LampSwitch.LAMP}
    else:
        local = {"lever": RetractableBridge.LEVER, "deck": RetractableBridge.DECK,
                 "home": RetractableBridge.HOME, "piston": RetractableBridge.PISTON}
    return {role: placed.world_cell(cell) for role, cell in local.items()}


def slices_world(directory) -> dict:
    """The slices' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh,
    each slice of the catalog -- its sample, ``catalog.samples`` -- written
    by ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`SLICES_AT`, unturned, its walk left out (no doorstep stands in
    the air round it, and the walk is the hand test's question); the
    session finished, and saved.

    Gives ``{name: slice}`` in :data:`SLICES_AT` order, each slice a dict:
    ``rule`` the sample, ``placed`` the placed circuit, ``result`` the
    writer's result, ``box`` the placed circuit's box, volume and all, and
    ``cells`` the world cells its seeded run names (:func:`_slice_cells`).

    Refused as the writer refuses -- a slice the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    a slice written at a level below ``run``, since the run that works it
    in place asks the game of what the game ran, and anything ``finish()``
    found: a block the game will not keep, or a machine fault, one not
    judged or one not at rest. A refusal leaves what was made before it in
    ``directory``, and no slice saved."""
    fault = _not_new(directory, "the slices' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    entries = {entry.rule: entry for entry in catalog.RULES}
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for name, at in SLICES_AT:
        rule = catalog.samples(entries[name])[0]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False)
        if result.proof.level != "run":
            raise NBTError(f"the {name} slice was written at {result.proof}, and the "
                           f"slices' seeded run is asked only of a slice written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--all)")
        made[name] = {"rule": rule, "placed": placed, "result": result,
                      "box": placed.box(), "cells": _slice_cells(name, placed)}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not judged: {fault}" for fault in finished.machines_unjudged),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    if found:
        raise NBTError("finish() found what a slices' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    return made


def _family_cases(family: str, rerun: str = "--all") -> tuple:
    """The vendored records of a catalog family (``scenario.read_cases``),
    refused where its fixture is not there, the refusal naming the probe
    run that vendors it: ``rerun``, ``--all`` unless a caller names the
    family's own (``--family sorters``)."""
    path = os.path.join(_FIXTURES, f"{family}.json")
    if not os.path.exists(path):
        raise NBTError(f"fixtures/machines/{family}.json is not there: the family has "
                       f"not been vendored, so no measure of it is known (python "
                       f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                       f"{rerun})")
    return sc.read_cases(path)


def case_scenario(rule, name: str) -> tuple:
    """``(case id, unplaced circuit, scenario)``: the scenario named
    ``name`` among the cases ``rule`` passes (``rule.cases()``, each
    ``(case id, circuit, scenarios, expect)``, those whose ``expect`` is
    ``"pass"``), with the case and the circuit it is asked of.

    The seeded runs of the clocks pick a scenario this way, never by
    unpacking ``rule.scenarios()``: ``DaylightClock.scenarios()`` is the
    pair ``(noon, dusk)``, and its ``midnight`` and ``dawn`` are asked of
    another circuit, ``night()``, through ``night_scenarios()`` -- both in
    its ``cases()``, which is what the probe runs and so what a vendored
    record is of. A twin's case is never read, though it may share a
    scenario's name (``dusk``). Refused (``NBTError``): no passing case
    holds a scenario of that name, the refusal naming those they hold, and
    more than one does, naming them (``LampSwitch``'s cross-run asks its
    rule's own ``on_off``)."""
    found = [(case_id, circuit, scenario)
             for case_id, circuit, scenarios, expect in rule.cases()
             if expect == "pass"
             for scenario in scenarios if scenario.name == name]
    if not found:
        held = sorted({scenario.name for _, _, scenarios, expect in rule.cases()
                       if expect == "pass" for scenario in scenarios})
        raise NBTError(f"no case {rule!r} passes asks a scenario named {name!r}: "
                       f"its passing cases ask {', '.join(held) or 'none'}")
    if len(found) > 1:
        raise NBTError(f"more than one case {rule!r} passes asks a scenario named "
                       f"{name!r}: {', '.join(case_id for case_id, _, _ in found)}")
    return found[0]


def slice_measures(made) -> dict:
    """``{name: {measure: ticks}}``: what the vendored record of each slice
    of :data:`SLICE_MEASURES` measured, the record of its layout, at the
    turn and hand it stands at, of its rule's scenario. Refused
    (``NBTError``): a family not vendored, no such record, a record that is
    no pass, and a measure it lacks or timed out."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    found = {}
    for name, wanted in SLICE_MEASURES.items():
        made_slice = made[name]
        placed = made_slice["placed"]
        (scenario,) = made_slice["rule"].scenarios()
        frame = placed.frame
        pin = placed.layout_digest()
        family = entries[name].family
        record = next((r for r in _family_cases(family)
                       if (r.pin, r.facing, r.mirrored, r.scenario_name)
                       == (pin, frame.facing, frame.mirrored, scenario.name)), None)
        where = (f"fixtures/machines/{family}.json holds no record of the {name} "
                 f"slice's layout {pin[:12]}... {_frame_words(frame.facing, frame.mirrored)}"
                 f" in its scenario {scenario.name}")
        if record is None:
            raise NBTError(where)
        if record.verdict != "pass":
            raise NBTError(f"fixtures/machines/{family}.json records the {name} "
                           f"slice's scenario {scenario.name} as {record.verdict}, "
                           f"not a pass")
        measures = {}
        for measure in wanted:
            ticks = record.measures.get(measure)
            if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 1:
                raise NBTError(f"fixtures/machines/{family}.json measures {measure} "
                               f"of the {name} slice as {ticks!r}, and its run waits "
                               f"a whole number of ticks, 1 or more, by it")
            measures[measure] = ticks
        found[name] = measures
    return found


def slices_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the slices' run over the world in
    ``directory`` (:func:`slices_world` gave ``made``; :func:`slice_measures`
    ``measures``): every slice's box; a stack of :data:`SEEDED_PUT` put
    into the hopper run's intake; the switch's lever used and the switch
    read ``lit`` its ``lit_after`` on; the bridge's lever used, the bridge
    read ``mid`` a tick on and ``out`` at its ``extended``, its lever used
    again and the bridge read ``back`` at its ``retracted``; a wait of
    :data:`SEEDED_RUN_WAIT`; every ingot in the chest; the lamp lit at
    ``lit``, the deck's cell a moving piston at ``mid``, the deck block
    there and the piston extended at ``out``, and the bridge's box at
    ``back`` as at ``first``; vendored at :data:`SLICES_VENDOR`."""
    run = made["HopperRun"]["cells"]
    switch = made["LampSwitch"]["cells"]
    bridge = made["RetractableBridge"]
    lit = measures["LampSwitch"]["lit_after"]
    out = measures["RetractableBridge"]["extended"]
    back = measures["RetractableBridge"]["retracted"]
    deck = str(bridge["rule"].deck)
    words = ["--put", *run["intake"], stock.CARGO, SEEDED_PUT,
             "--then", "use", *switch["lever"], "--then", "wait", lit,
             "--then", "read", "lit",
             "--then", "use", *bridge["cells"]["lever"], "--then", "wait", 1,
             "--then", "read", "mid", "--then", "wait", out - 1,
             "--then", "read", "out",
             "--then", "use", *bridge["cells"]["lever"], "--then", "wait", back,
             "--then", "read", "back",
             "--wait", SEEDED_RUN_WAIT,
             "--holds", *run["chest"], "any", SEEDED_PUT,
             "--expect", "lit", *switch["lamp"], "minecraft:redstone_lamp[lit=true]",
             "--expect", "mid", *bridge["cells"]["deck"], "minecraft:moving_piston",
             "--expect", "out", *bridge["cells"]["deck"], deck,
             "--expect", "out", *bridge["cells"]["piston"],
             "minecraft:sticky_piston[extended=true]",
             "--same", "first", "back", *bridge["box"][0], *bridge["box"][1],
             "--vendor", SLICES_VENDOR]
    return _seeded_command(directory, [made[name]["box"] for name, _ in SLICES_AT],
                           *words)


# --------------------------------------------------------------------------
# The machines' world: the item sorter and the piston door as the writer
# writes them, worked in place by the game
# --------------------------------------------------------------------------

#: Each machine the machines' world holds, in the order it is written, by
#: its catalog name, with the floor block it stands on, unturned. Both float
#: over the 26.3 fixture's two finished chunks of ground, (-31, 0) and
#: (-30, 0), whose ground tops out at y=65, as the slices do, so every cell
#: of a machine's box that the machine does not write is air and a bench
#: read of the box pins the rule's own layout; every chunk round them is
#: stored (:data:`SEEDED_PADDING`); three cells of air lie between the boxes;
#: and each stands at an interior hash class -- the sorter's 2, the door's
#: 13 -- where the positional verdicts were made.
MACHINES_AT = (("ItemSorter", (-488, 72, 4)), ("PistonDoor", (-478, 72, 6)))
#: How many kinds the machines' world's sorter sorts: its catalog sample of
#: three, the line with every slice's neighbors on both sides.
MACHINES_KINDS = 3
#: Where the machines' seeded run is vendored, from the repository's root.
MACHINES_VENDOR = "fixtures/machines/seeded/machines.json"
#: The measures the door's part of the machines' run waits by: the door
#: shut after its lever, and open again after the second pull. The sorter's
#: are every measure its rule names (``ItemSorter.measures``), the longest
#: of which its run waits out.
DOOR_MEASURES = ("closed", "opened")
#: The reads the machines' run takes after its puts, by name.
MACHINE_READS = ("shut", "open")


def _machine_rule(entry):
    """The catalog sample of a :data:`MACHINES_AT` entry's rule the
    machines' world writes: the sorter of :data:`MACHINES_KINDS` kinds, and
    the door's one sample."""
    found = catalog.samples(entry)
    if entry.rule == "ItemSorter":
        found = [rule for rule in found if len(rule.items) == MACHINES_KINDS]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"machines' world could write, and it writes one")
    return found[0]


def _machine_cells(name: str, placed, rule) -> dict:
    """The world cells of a placed machine its seeded run names, by role:
    the sorter's lead, stream hoppers, filters, gates, chests and overflow
    chest, the door's lever, doorway, pistons and leaves' homes. A role of
    several cells is a tuple, in the rule's order."""
    if name == "ItemSorter":
        local = {"lead": rule.LEAD, "streams": rule.streams, "filters": rule.filters,
                 "gates": rule.gates, "chests": rule.chests, "overflow": rule.overflow}
    else:
        local = {"lever": PistonDoor.LEVER, "doorway": PistonDoor.DOORWAY,
                 "pistons": tuple(PistonDoor.PISTONS.values()),
                 "homes": tuple(PistonDoor.HOMES.values())}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def machines_world(directory) -> dict:
    """The machines' world, made in ``directory``, which must not be there
    or must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, the
    item sorter of :data:`MACHINES_KINDS` kinds and the 2x2 piston door --
    each its catalog sample (:func:`_machine_rule`) -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`MACHINES_AT`, unturned, its walk left out (the door's walk is its
    own ``passage``, and the hand test's question); the session finished,
    and saved.

    Gives ``{name: machine}`` in :data:`MACHINES_AT` order, each machine a
    dict: ``rule`` the sample, ``placed`` the placed circuit, ``result`` the
    writer's result, ``box`` the placed circuit's box, volume and all,
    ``cells`` the world cells its seeded run names (:func:`_machine_cells`),
    and ``unjudged`` what ``finish()`` left not judged of it, each finding
    in words: a net the static checks leave to the game -- the sorter's
    items, which a comparator's changing reading decides, and the door's
    switch, whose pistons carry blocks the signal model does not follow.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    a machine written at a level below ``run``, since the run that works it
    in place asks the game of what the game was handed, and anything
    ``finish()`` found but a net not judged: a block the game will not keep,
    a machine fault, one not at rest, and a finding not judged that is no
    net of one of the two. A refusal leaves what was made before it in
    ``directory``, and no machine saved."""
    fault = _not_new(directory, "the machines' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    entries = {entry.rule: entry for entry in catalog.RULES}
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for name, at in MACHINES_AT:
        rule = _machine_rule(entries[name])
        placed = rule.at(*at)
        result = b.machine(placed, walk=False)
        if result.proof.level != "run":
            raise NBTError(f"the {name} machine was written at {result.proof}, and the "
                           f"machines' seeded run is asked only of a machine written "
                           f"at run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entries[name].family})")
        made[name] = {"rule": rule, "placed": placed, "result": result,
                      "box": placed.box(), "cells": _machine_cells(name, placed, rule),
                      "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((name for name, _ in MACHINES_AT
                      if line.startswith(f"machine {made[name]['placed'].name!r}: "
                                         f"not judged: net ")), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a machines' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def machine_measures(made) -> dict:
    """``{name: {measure: ticks}}``: what the vendored record of each
    machine measured, the record of its layout, at the turn and hand it
    stands at, of its rule's scenario -- the sorter's every measure its
    rule names (``ItemSorter.measures``), the door's
    :data:`DOOR_MEASURES`. Refused (``NBTError``): a family not vendored,
    no such record, a record that is no pass, and a measure it lacks or
    timed out."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    found = {}
    for name, _ in MACHINES_AT:
        machine = made[name]
        (scenario,) = machine["rule"].scenarios()
        wanted = (tuple(machine["rule"].measures()) if name == "ItemSorter"
                  else DOOR_MEASURES)
        found[name] = _vendored_measures(name, machine["placed"], scenario,
                                         entries[name].family, wanted)
    return found


def _vendored_record(name: str, placed, scenario, family: str):
    """The vendored record of ``placed``'s layout, at the turn and hand it
    stands at, of ``scenario`` -- the record in
    ``fixtures/machines/<family>.json``. Refused (``NBTError``), in the
    words :func:`machine_measures` gives: a family not vendored, no such
    record, and a record that is no pass."""
    frame = placed.frame
    pin = placed.layout_digest()
    record = next((r for r in _family_cases(family, f"--family {family}")
                   if (r.pin, r.facing, r.mirrored, r.scenario_name)
                   == (pin, frame.facing, frame.mirrored, scenario.name)), None)
    if record is None:
        raise NBTError(f"fixtures/machines/{family}.json holds no record of the "
                       f"{name} machine's layout {pin[:12]}... "
                       f"{_frame_words(frame.facing, frame.mirrored)} in its "
                       f"scenario {scenario.name}")
    if record.verdict != "pass":
        raise NBTError(f"fixtures/machines/{family}.json records the {name} "
                       f"machine's scenario {scenario.name} as {record.verdict}, "
                       f"not a pass")
    return record


def _vendored_measures(name: str, placed, scenario, family: str, wanted) -> dict:
    """``{measure: ticks}`` of each of ``wanted``: what the vendored record
    of ``placed``'s layout, at the turn and hand it stands at, measured of
    ``scenario`` (:func:`_vendored_record`). Refused (``NBTError``), in the
    words :func:`machine_measures` gives: a family not vendored, no such
    record, a record that is no pass, and a measure it lacks or timed out."""
    record = _vendored_record(name, placed, scenario, family)
    measures = {}
    for measure in wanted:
        ticks = record.measures.get(measure)
        if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 1:
            raise NBTError(f"fixtures/machines/{family}.json measures {measure} "
                           f"of the {name} machine as {ticks!r}, and its run waits "
                           f"a whole number of ticks, 1 or more, by it")
        measures[measure] = ticks
    return measures


def _vendored_spans(name: str, placed, scenario, family: str, wanted) -> dict:
    """``{measure: (earliest, latest)}`` of each of ``wanted``: the ticks
    the vendored record of ``placed``'s layout, at the turn and hand it
    stands at, measured of ``scenario`` (:func:`_vendored_record`), over
    all its copies. A record keeps a measure in ``measures`` only where
    every copy gave it alike, and its least and greatest in ``spread``
    whatever they gave -- where a measure is chance, as a cull's tick is,
    one is there and the other may not be -- so the span is read from
    ``spread`` where it holds the measure, and is ``(ticks, ticks)`` of
    ``measures`` otherwise. Refused (``NBTError``), in the words
    :func:`machine_measures` gives: a family not vendored, no such record,
    a record that is no pass, and a measure it lacks, or timed out in
    some copy."""
    record = _vendored_record(name, placed, scenario, family)
    spreads = _record_spread(family, record)
    spans = {}
    for measure in wanted:
        spread = spreads.get(measure)
        if spread is None:
            ticks = record.measures.get(measure)
            spread = [ticks, ticks]
        if not (isinstance(spread, (list, tuple)) and len(spread) == 2
                and all(isinstance(ticks, int) and not isinstance(ticks, bool)
                        and ticks >= 1 for ticks in spread)
                and spread[0] <= spread[1]):
            raise NBTError(f"fixtures/machines/{family}.json measures {measure} "
                           f"of the {name} machine as {spread!r}, and its run waits "
                           f"a whole number of ticks, 1 or more, by it")
        spans[measure] = (spread[0], spread[1])
    return spans


def _record_spread(family: str, record) -> dict:
    """The ``spread`` the case of ``fixtures/machines/<family>.json`` that
    ``record`` reads keeps: ``{measure: [least, greatest]}`` over its
    copies, ``{}`` where it keeps none. ``scenario.read_cases`` drops it,
    so it is read off the fixture's own case, found by the record's layout,
    frame and scenario, which no two cases of a fixture share."""
    path = os.path.join(_FIXTURES, f"{family}.json")
    with open(path, encoding="utf-8") as handle:
        cases = json.load(handle)["cases"]
    key = (record.pin, record.facing, record.mirrored, record.scenario_name)
    found = [case for case in cases
             if (case.get("pin"), case.get("facing"), case.get("mirrored"),
                 case.get("scenario_name")) == key]
    if len(found) != 1:
        raise NBTError(f"fixtures/machines/{family}.json holds {len(found)} cases "
                       f"of the layout {record.pin[:12]}... "
                       f"{_frame_words(record.facing, record.mirrored)} in its "
                       f"scenario {record.scenario_name}, and its spread is read "
                       f"off one")
    spread = found[0].get("spread")
    if spread is None:
        return {}
    if not isinstance(spread, dict):
        raise NBTError(f"fixtures/machines/{family}.json keeps {spread!r} as the "
                       f"spread of a case, which is a mapping of measures")
    return spread


def _span_words(span) -> str:
    """``span``, ``(earliest, latest)``, as the words of its ticks: one
    number where the two agree, else ``"<earliest> to <latest>"``."""
    earliest, latest = span
    return str(earliest) if earliest == latest else f"{earliest} to {latest}"


def sort_feed(rule) -> tuple:
    """``(puts, holds, rest)`` of the sorter's own scenario, in its
    unturned cells: every ``Put`` as ``(cell, item, count, slot)``; every
    count the scenario asks that still holds once the sort is done --
    each kind's whole feed in its chest, every stray in the overflow chest,
    and the rest the scenario holds the line to (each chest its feed and
    nothing else, each filter 41 of its kind and 45 in all, each gate 1,
    each stream hopper and the lead none) -- as ``(cell, item, count)``,
    ``item`` None for every item, in the scenario's order, each once; the
    ``first_<i>`` counts, which hold for a moment and then pass, left out;
    and ``rest``, the ticks the scenario waits after its last measure
    before it holds the line to rest."""
    (scenario,) = rule.scenarios()
    puts = [(step.at, step.item, step.count, step.slot)
            for step in scenario.steps if isinstance(step, Put)]
    holds = []
    for step in scenario.steps:
        if not isinstance(step, Holds) or (step.name or "").startswith("first_"):
            continue
        held = (step.at, step.item, step.count)
        if held not in holds:
            holds.append(held)
    waits = [step.ticks for step in scenario.steps if isinstance(step, Wait)]
    if not puts or not holds or not waits:
        raise NBTError(f"the {rule!r} scenario {scenario.name} has no puts, counts "
                       f"or rest wait for the machines' run to ask")
    return puts, holds, waits[-1]


def machines_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the machines' run over the world in
    ``directory`` (:func:`machines_world` gave ``made``;
    :func:`machine_measures` ``measures``): both boxes; the sort feed put
    into the sorter's lead, slot by slot, as its scenario puts it
    (:func:`sort_feed`); the door's lever used and the boxes read ``shut``
    at its ``closed``, its lever used again and the boxes read ``open`` at
    its ``opened``; a wait of the sorter's longest measure and its
    scenario's rest wait, which waits out the sort; every count of
    :func:`sort_feed` asked of the last read; each doorway cell the leaf
    block and each piston extended at ``shut``, each doorway cell air and
    each leaf at home at ``open``, and the door's box at ``open`` as at
    ``first``; vendored at :data:`MACHINES_VENDOR`. It reads counts and
    states, and no tick of the sort: which of the sorter's hoppers the
    game ticks first is not asked."""
    sorter, door = made["ItemSorter"], made["PistonDoor"]
    placed = sorter["placed"]
    puts, holds, rest = sort_feed(sorter["rule"])
    closed = measures["PistonDoor"]["closed"]
    opened = measures["PistonDoor"]["opened"]
    wait = max(measures["ItemSorter"].values()) + rest
    leaf = str(door["rule"].leaf)
    lever = door["cells"]["lever"]
    words = []
    for at, item, count, slot in puts:
        words += ["--put", *placed.world_cell(at), item, count, slot]
    words += ["--then", "use", *lever, "--then", "wait", closed,
              "--then", "read", "shut",
              "--then", "use", *lever, "--then", "wait", opened,
              "--then", "read", "open",
              "--wait", wait]
    for at, item, count in holds:
        words += ["--holds", *placed.world_cell(at), "any" if item is None else item,
                  count]
    for cell in door["cells"]["doorway"]:
        words += ["--expect", "shut", *cell, leaf]
    for cell in door["cells"]["pistons"]:
        words += ["--expect", "shut", *cell, "minecraft:sticky_piston[extended=true]"]
    for cell in door["cells"]["doorway"]:
        words += ["--expect", "open", *cell, "minecraft:air"]
    for cell in door["cells"]["homes"]:
        words += ["--expect", "open", *cell, leaf]
    words += ["--same", "first", "open", *door["box"][0], *door["box"][1],
              "--vendor", MACHINES_VENDOR]
    return _seeded_command(directory, [made[name]["box"] for name, _ in MACHINES_AT],
                           *words)


# --------------------------------------------------------------------------
# The clocks' world: the lights and clocks as the writer writes them, worked
# in place by the game, by day and then by night
# --------------------------------------------------------------------------

#: Each machine the clocks' world holds, in the order it is written and
#: worked, by its catalog name, with the floor block it stands on, unturned.
#: Every one floats over the 26.3 fixture's two finished chunks of ground,
#: (-31, 0) and (-30, 0), whose ground tops out at y=65, as the slices do,
#: so every cell of a box the machine does not write is air and nothing
#: stands over a daylight detector to the world's top: each is under open
#: sky. Each lies inside one chunk -- a clock astride a chunk border is
#: what the writer names as not run (PLAN.md's chunk-border finding) --
#: three cells of air or more lie between the boxes, and each stands at an
#: interior hash class -- the switched lights' 6, the repeater clock's 12
#: and the hopper clock's 10, each of which holds dust, and the night
#: lights' and the daylight clock's 8, whose verdicts cover every site --
#: where the positional verdicts were made.
CLOCKS_AT = (("SwitchedLights", (-484, 72, 4)),
             ("RepeaterClock", (-478, 72, 6)),
             ("HopperClock", (-491, 72, 3)),
             ("NightLights", (-490, 72, 13)),
             ("DaylightClock", (-476, 72, 12)))
#: Which catalog sample of each the clocks' world writes, by the attribute
#: that tells its samples apart; the daylight clock has one.
CLOCK_SAMPLES = {"SwitchedLights": ("lamps", 4), "RepeaterClock": ("delays", (4, 4)),
                 "HopperClock": ("items", 5), "NightLights": ("lamps", 5)}
#: The machines a lever works, each through its own scenario
#: (:func:`clock_steps`), in the order the run works them, with that
#: scenario's name and the prefix of the reads it takes.
CLOCKS_LEVERED = (("SwitchedLights", "on_off", "lights"),
                  ("RepeaterClock", "run", "repeater"),
                  ("HopperClock", "run", "hopper"))
#: The machines the sky works, read after the clock is set to night and
#: again after it is set back to day.
CLOCKS_SKY = ("NightLights", "DaylightClock")
#: Where the clocks' seeded run is vendored, from the repository's root.
CLOCKS_VENDOR = "fixtures/machines/seeded/clocks.json"
#: The clock the run sets for its night read -- the daylight clock's own
#: night, at which an inverted detector under open sky reads
#: ``DaylightClock.NIGHT_POWER`` -- and the one it sets back for its day
#: read, the bench's noon, at which every machine was written.
CLOCKS_NIGHT = DaylightClock.NIGHT_TIME
CLOCKS_DAY = game_harness.BENCH_CLOCK
#: Ticks the run waits after each change of the clock before it reads the
#: sky's machines: two of the detector's beats. A detector reads the sky
#: only on a game tick that is a multiple of 20, at a tick the launch's
#: game time decides, so it has turned within the first 20; the daylight
#: clock's lamp is dark again ``DARK_AFTER_BEAT`` after that, 30 at most,
#: and the night lights' lamps go dark 4 ticks after it at dawn.
CLOCKS_SKY_WAIT = 2 * DaylightClock.BEAT
#: The reads the clocks' run takes after the levered machines', by name.
CLOCKS_SKY_READS = ("night", "day")


def _clock_rule(entry):
    """The catalog sample of a :data:`CLOCKS_AT` entry's rule the clocks'
    world writes (:data:`CLOCK_SAMPLES`)."""
    found = catalog.samples(entry)
    if entry.rule in CLOCK_SAMPLES:
        attribute, value = CLOCK_SAMPLES[entry.rule]
        found = [rule for rule in found if getattr(rule, attribute) == value]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"clocks' world could write, and it writes one")
    return found[0]


def _clock_cells(name: str, placed, rule) -> dict:
    """The world cells of a placed machine of the clocks' world its seeded
    run names, by role: each one's lever and lamp or lamps, the hopper
    clock's two hoppers, and each detector, with the daylight clock's
    repeater and observer. A role of several cells is a tuple, in the
    rule's order."""
    if name == "SwitchedLights":
        local = {"lever": rule.LEVER, "lamps": rule.lamp_cells}
    elif name == "RepeaterClock":
        local = {"lever": rule.LEVER, "lamp": rule.LAMP}
    elif name == "HopperClock":
        local = {"lever": rule.LEVER, "lamp": rule.LAMP, "a": rule.A, "b": rule.B}
    elif name == "NightLights":
        local = {"detector": rule.DETECTOR, "lamps": rule.lamp_cells}
    else:
        local = {"detector": rule.DETECTOR, "repeater": rule.REPEATER,
                 "observer": rule.OBSERVER, "lamp": rule.LAMP}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def clocks_world(directory) -> dict:
    """The clocks' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, the
    switched lights of four lamps, the repeater clock at delays (4, 4), the
    hopper clock of five items, the night lights of five lamps and the
    daylight clock -- each its catalog sample (:func:`_clock_rule`) --
    written by ``Builder.machine`` at the default ``proof=`` on its floor
    block of :data:`CLOCKS_AT`, unturned, its walk left out (the walk to a
    lever is the hand test's question); the session finished, and saved.

    Gives ``{name: machine}`` in :data:`CLOCKS_AT` order, each machine a
    dict: ``rule`` the sample, ``placed`` the placed circuit, ``result``
    the writer's result, ``box`` the placed circuit's box, volume and all,
    ``cells`` the world cells its seeded run names (:func:`_clock_cells`),
    and ``unjudged`` what ``finish()`` left not judged of it, each finding
    in words (:func:`_clock_unjudged`): a net the static checks leave to
    the game -- a clock's, through the loop the signal model finds in it --
    and each daylight detector's cell, whose power is the sky's and the
    clock's.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes, or a detector without
    open sky over it, is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an
    ``NBTError``, a machine written at a level below ``run``, since the run
    that works it in place asks the game of what the game ran; a machine
    the writer names as crossing a chunk border, since every clock here
    lies in one chunk; and anything ``finish()`` found but a net not
    judged: a block the game will not keep, a machine fault, one not at
    rest, and a finding not judged that is neither a net nor a detector of
    one of the five. A
    refusal leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the clocks' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    entries = {entry.rule: entry for entry in catalog.RULES}
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for name, at in CLOCKS_AT:
        rule = _clock_rule(entries[name])
        placed = rule.at(*at)
        result = b.machine(placed, walk=False)
        if result.proof.level != "run":
            raise NBTError(f"the {name} machine was written at {result.proof}, and the "
                           f"clocks' seeded run is asked only of a machine written "
                           f"at run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entries[name].family})")
        borders = [line for line in result.unjudged if "chunk border" in line]
        if borders:
            raise NBTError(f"the {name} machine stands where the writer names "
                           f"{'; '.join(borders)}, and every machine of the clocks' "
                           f"world lies in one chunk")
        made[name] = {"rule": rule, "placed": placed, "result": result,
                      "box": placed.box(), "cells": _clock_cells(name, placed, rule),
                      "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((name for name, _ in CLOCKS_AT
                      if _clock_unjudged(line, made[name])), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a clocks' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def _clock_unjudged(line: str, machine) -> bool:
    """Whether ``line``, a finding ``finish()`` left not judged, is one the
    clocks' world leaves to the game for ``machine``: a net of it, or one
    of its daylight detectors, whose power is the sky's and the clock's."""
    prefix = f"machine {machine['placed'].name!r}: not judged: "
    if not line.startswith(prefix):
        return False
    rest = line[len(prefix):]
    detectors = [cell for cell, state in machine["placed"].world_cells().items()
                 if state.name == "minecraft:daylight_detector"]
    return rest.startswith("net ") or any(
        rest.startswith(f"{cell} minecraft:daylight_detector[") for cell in detectors)


def _expected(state, props) -> str:
    """The ``--expect`` text of ``state``'s block with ``props``, the
    properties a scenario's ``Expect`` names, in its order."""
    if not props:
        return state.name
    return f"{state.name}[{','.join(f'{key}={value}' for key, value in props.items())}]"


def clock_steps(prefix: str, placed, scenario, *, measures=None, poses=None,
                run: str = "clocks'") -> tuple:
    """``(then, expects, same, holds)``: ``scenario``, a levered machine's
    own -- what the probe ran of its layout -- as the steps of a seeded run
    over ``placed``, the machine stood unturned, each at the scenario's own
    ticks, in the forms the bench's readers give (:func:`_then`,
    :func:`_expects` less the state's parse, :func:`_sames`,
    :func:`_holds`):

    * ``Use`` a ``("use", cell)`` at the cell it names, and ``Wait`` the
      ticks the next step waits;
    * ``Still`` named by a measure of ``measures`` (``{name: ticks}``, the
      vendored record's), a wait to that many ticks after the last use --
      the tick the game's box was found still at, counted as the probe
      counts it from the stimulus before it -- and a read there if the
      steps after it ask one; a ``Still`` that ``measures`` does not name
      is refused, as is one whose measure falls before ticks already
      waited since the use;
    * the ``Expect`` steps of one tick, a read ``<prefix>_<k>`` taken
      there, ``k`` counting from 1, with an expectation of each: the block
      it names, or else the block the machine holds there -- by
      ``poses`` (``{measure: {world cell: state}}``, the cells the rule
      says stand otherwise than as written once that ``Still`` is read,
      until the next use) where the last ``Still`` names one, and the
      block the machine writes otherwise -- with the properties the step
      names;
    * ``Snapshot``, the read it is, and ``Unchanged``, a read and the
      machine's box the same in it as in the snapshot it names, cell for
      cell, block entities and entities with them, which is stricter than
      an ``Unchanged`` that leaves block entities out, and true of a
      machine whose box holds none; an ``Unchanged`` of the read its
      snapshot is -- before any use or wait, a ``Wake`` between, which is
      left out -- is the same read and asks nothing;
    * a step of the tick a read was taken at -- no use and no wait since --
      asked of that read, ``first`` before any use or wait, which the run
      takes before its steps;
    * ``Holds`` after the scenario's last use, a count asked of the run's
      ``last`` read, by which the machine has stood at rest since, once
      however often the scenario asks it; one before it is left out, since
      the run counts nothing but at its last read;
    * ``Wake`` before any use or wait, and ``Sample``, left out: the world
      is held to what it stores at ``first`` (:func:`seeded_faults`), and a
      sample is a record no read here keeps.

    Refused (``NBTError``): ``placed`` turned or mirrored, since a
    scenario's cells and properties are the unturned machine's; an
    ``Expect`` that waits (``within``), or names a cell by its port; a
    ``Wake`` after a use or a wait, whatever was read between, which no
    seeded step gives; two counts of one cell and item after the last use
    that differ, which the one ``last`` read cannot both hold; an
    ``Unchanged`` of a snapshot it has not taken; an expectation naming a
    property its block does not take; and any other step, a ``Still`` that
    ``measures`` does not name among them. ``run`` names the seeded run in
    that last refusal."""
    frame = placed.frame
    if (frame.facing, frame.mirrored) != ("south", False):
        raise NBTError(f"a clock's steps are its scenario's, in the cells of the "
                       f"unturned machine: {placed.name!r} stands "
                       f"{_frame_words(frame.facing, frame.mirrored)}")
    states = placed.world_cells()
    box = _box(*placed.box())
    steps = scenario.steps
    last_use = max((index for index, step in enumerate(steps) if isinstance(step, Use)),
                   default=-1)
    then, expects, same, holds = [], [], [], []
    snapshots = {}
    group = []
    # The read the machine was last read at, and whether a use or a wait has
    # come since: a step of the tick a read was taken at is asked of it.
    # ``touched`` is whether a use or a wait has come at all, which a read
    # never resets: a wake after one is refused whatever was read between.
    # ``since`` counts the ticks waited since the last use, which a Still's
    # measure counts from; ``pose`` is what the last Still's measure names
    # in ``poses``, until the next use.
    state = {"waited": 0, "moved": False, "touched": False, "reads": 0,
             "current": "first", "since": 0, "pose": {}}
    measures = dict(measures or {})
    poses = dict(poses or {})

    def cell_of(step, what: str):
        at = step.at
        if not (isinstance(at, tuple) and len(at) == 3):
            raise NBTError(f"the {prefix} scenario {scenario.name}'s {what} names "
                           f"{at!r}, not a cell")
        return placed.world_cell(at)

    def read() -> str:
        if not state["moved"]:
            return state["current"]
        if state["waited"]:
            then.append(("wait", state["waited"]))
            state["waited"] = 0
        state["reads"] += 1
        state["current"] = f"{prefix}_{state['reads']}"
        state["moved"] = False
        then.append(("read", state["current"]))
        return state["current"]

    def flush():
        if not group:
            return
        name = read()
        for step in group:
            cell = cell_of(step, "expect")
            block = BlockState.parse(step.block) if step.block else state["pose"].get(
                cell, states.get(cell, BlockState.parse("minecraft:air")))
            text = _expected(block, step.props or {})
            try:
                check_state(text)
            except NBTError:
                raise NBTError(f"the {prefix} scenario {scenario.name} expects "
                               f"{dict(step.props or {})} at {cell}, which {block.name}, "
                               f"the block the machine holds there, does not take") \
                    from None
            expects.append((name, cell, text))
        group.clear()

    for index, step in enumerate(steps):
        if isinstance(step, Expect):
            if step.within:
                raise NBTError(f"the {prefix} scenario {scenario.name} asks a state "
                               f"within {step.within} ticks, and a seeded read is "
                               f"taken at one tick")
            group.append(step)
            continue
        flush()
        if isinstance(step, Wait):
            state["waited"] += step.ticks
            state["since"] += step.ticks
            state["moved"] = state["touched"] = True
        elif isinstance(step, Use):
            if state["waited"]:
                then.append(("wait", state["waited"]))
                state["waited"] = 0
            then.append(("use", cell_of(step, "use")))
            state["moved"] = state["touched"] = True
            state["since"], state["pose"] = 0, {}
        elif isinstance(step, Still) and step.name in measures:
            remaining = measures[step.name] - state["since"]
            if remaining < 0:
                raise NBTError(f"the {prefix} scenario {scenario.name} waits "
                               f"{state['since']} ticks after its use before its "
                               f"{step.name}, which the game measured at "
                               f"{measures[step.name]}")
            if remaining:
                state["waited"] += remaining
                state["since"] += remaining
                state["moved"] = state["touched"] = True
            state["pose"] = dict(poses.get(step.name) or {})
        elif isinstance(step, Snapshot):
            snapshots[step.name] = read()
        elif isinstance(step, Unchanged):
            if step.since not in snapshots:
                raise NBTError(f"the {prefix} scenario {scenario.name} holds its box "
                               f"to the snapshot {step.since!r}, which it has not "
                               f"taken")
            now = read()
            if snapshots[step.since] != now:
                same.append((snapshots[step.since], now, box))
        elif isinstance(step, Holds):
            if index > last_use:
                cell = cell_of(step, "count")
                for other, item, count in holds:
                    if (other, item) == (cell, step.item) and count != step.count:
                        raise NBTError(
                            f"the {prefix} scenario {scenario.name} counts "
                            f"{step.item or 'any item'} at {cell} as {count} and as "
                            f"{step.count} after its last use, and the run counts "
                            f"only at its last read")
                held = (cell, step.item, step.count)
                if held not in holds:
                    holds.append(held)
        elif isinstance(step, Wake):
            if state["touched"]:
                raise NBTError(f"the {prefix} scenario {scenario.name} wakes its box "
                               f"after a use or a wait, which no seeded step does")
        elif not isinstance(step, Sample):
            raise NBTError(f"the {prefix} scenario {scenario.name} takes a "
                           f"{type(step).__name__} step, which the {run} seeded "
                           f"run does not take")
    flush()
    if state["waited"]:
        then.append(("wait", state["waited"]))
    return then, expects, same, holds


def clocks_command(directory, made) -> str:
    """The ``--seeded`` command of the clocks' run over the world in
    ``directory`` (:func:`clocks_world` gave ``made``): every machine's
    box; each levered machine worked through its own scenario
    (:data:`CLOCKS_LEVERED`, :func:`clock_steps`), its lever used, its
    lamps read lit and dark at the scenario's ticks, its box held at rest
    to its first read, and the hopper clock's every item home in A and
    none in B at the last read; then the clock set to
    :data:`CLOCKS_NIGHT`, :data:`CLOCKS_SKY_WAIT` ticks, and the read
    ``night`` -- every night light lit and its detector at
    ``DaylightClock.NIGHT_POWER``, and every cell of the daylight clock as
    its ``night()`` stand holds it -- then the clock set back to
    :data:`CLOCKS_DAY`, as long again, and the read ``day`` -- every lamp
    dark and both detectors at 0, and both boxes as at ``first``; a wait of
    :data:`SEEDED_WAIT`; vendored at :data:`CLOCKS_VENDOR`."""
    words = []
    then, expects, same, holds = [], [], [], []
    for name, scenario_name, prefix in CLOCKS_LEVERED:
        machine = made[name]
        _, _, scenario = case_scenario(machine["rule"], scenario_name)
        steps = clock_steps(prefix, machine["placed"], scenario)
        for found, more in zip((then, expects, same, holds), steps):
            found += more
    lights, daylight = made["NightLights"], made["DaylightClock"]
    power = DaylightClock.NIGHT_POWER
    then += [("time", CLOCKS_NIGHT), ("wait", CLOCKS_SKY_WAIT), ("read", "night"),
             ("time", CLOCKS_DAY), ("wait", CLOCKS_SKY_WAIT), ("read", "day")]
    detector = "minecraft:daylight_detector[inverted=true,power={}]"
    for word, lit, now in (("night", "true", power), ("day", "false", 0)):
        expects.append((word, lights["cells"]["detector"], detector.format(now)))
        expects += [(word, cell, f"minecraft:redstone_lamp[lit={lit}]")
                    for cell in lights["cells"]["lamps"]]
    night = daylight["rule"].night().at(*dict(CLOCKS_AT)["DaylightClock"])
    expects += [("night", cell, str(state))
                for cell, state in sorted(night.world_cells().items(),
                                          key=lambda item: _yzx(item[0]))]
    expects += [("day", daylight["cells"]["detector"], detector.format(0)),
                ("day", daylight["cells"]["repeater"], "minecraft:repeater[powered=false]"),
                ("day", daylight["cells"]["lamp"], "minecraft:redstone_lamp[lit=false]")]
    same += [("first", "day", _box(*made[name]["box"])) for name in CLOCKS_SKY]
    for verb, value in then:
        words += ["--then", verb, *(value if verb == "use" else (value,))]
    words += ["--wait", SEEDED_WAIT]
    for cell, item, count in holds:
        words += ["--holds", *cell, "any" if item is None else item, count]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", CLOCKS_VENDOR]
    return _seeded_command(directory, [made[name]["box"] for name, _ in CLOCKS_AT],
                           *words)


# --------------------------------------------------------------------------
# The doors' world: the entrances, the 3x3 door and the lock as the writer
# writes them, worked in place by the game
# --------------------------------------------------------------------------

#: Each machine the doors' world holds, in the order it is written and
#: worked, by its catalog name, with the floor block it stands on, unturned.
#: Every one floats over the 26.3 fixture's two finished chunks of ground,
#: (-31, 0) and (-30, 0), whose ground tops out at y=65, so every cell of a
#: box the machine does not write is air, and stands far enough inside them
#: that what the writer reads round a machine -- a calibrated sculk sensor
#: hears a lever 16 blocks off -- lies in chunks the copy stores
#: (:data:`SEEDED_PADDING`); three cells of air or more lie between the
#: boxes; and each machine holding dust or a piston stands at an interior
#: hash class -- the hidden door's 15 and the 3x3 door's 11 -- where its
#: verdicts, run at all 256, cover it. The hatch of width 1 and the lock
#: hold neither, so their verdicts cover every site.
DOORS_AT = (("HatchEntrance", (-475, 72, 2)),
            ("HiddenDoor", (-480, 72, 10)),
            ("PistonDoor3", (-489, 72, 1)),
            ("CombinationLock", (-468, 72, 8)))
#: Which catalog sample of each the doors' world writes, by the attributes
#: that tell its samples apart, a block by its id: the iron hatch of width
#: 1. The others have one each, the lock's at dial 0 and key 0.
DOOR_SAMPLES = {"HatchEntrance": (("width", 1), ("trapdoor", "minecraft:iron_trapdoor"))}
#: The prefix of the reads each machine's own scenario takes
#: (:func:`clock_steps`), by name.
DOORS_PREFIXES = {"HatchEntrance": "hatch", "HiddenDoor": "hidden",
                  "PistonDoor3": "door3", "CombinationLock": "lock"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_door_finding`): the hatch, which the static checks judge,
#: nothing; each piston door its net, the 3x3's pistons, which declare no
#: stroke, besides; and the lock its two readers, each a comparator reading
#: an item frame, and its nets, which it declares none of.
DOORS_LEFT = {"HatchEntrance": (), "HiddenDoor": ("net",),
              "PistonDoor3": ("net", "piston"),
              "CombinationLock": ("reader", "nets")}
#: Where the doors' seeded run is vendored, from the repository's root.
DOORS_VENDOR = "fixtures/machines/seeded/doors.json"


def _door_rule(entry):
    """The catalog sample of a :data:`DOORS_AT` entry's rule the doors'
    world writes (:data:`DOOR_SAMPLES`)."""
    found = catalog.samples(entry)
    for attribute, value in DOOR_SAMPLES.get(entry.rule, ()):
        found = [rule for rule in found
                 if getattr(getattr(rule, attribute), "name", getattr(rule, attribute))
                 == value]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"doors' world could write, and it writes one")
    return found[0]


def _door_cells(name: str, placed, rule) -> dict:
    """The world cells of a placed machine of the doors' world its seeded
    run names, by role: the hatch's lever and trapdoors; the hidden door's
    lever, the cells behind its opening its leaves are pushed into, its
    pistons and its leaves' homes; the 3x3 door's lever, doorway, pistons,
    leaves' homes and the honey's home; and the lock's lamp, torch, the two
    comparators that read its frames and the frames' cells. A role of
    several cells is a tuple, in the rule's order."""
    if name == "HatchEntrance":
        local = {"lever": rule.lever, "trapdoors": rule.trapdoors}
    elif name == "HiddenDoor":
        local = {"lever": rule.LEVER, "sweep": rule.SWEEP,
                 "pistons": tuple(rule.PISTONS.values()),
                 "homes": tuple(rule.HOMES.values())}
    elif name == "PistonDoor3":
        local = {"lever": rule.LEVER, "doorway": rule.DOORWAY,
                 "pistons": tuple(rule.PISTONS.values()),
                 "homes": tuple(rule.HOMES.values()), "carrier": rule.CARRIER}
    else:
        local = {"lamp": rule.LAMP, "torch": rule.TORCH,
                 "readers": tuple(rule.READERS.values()),
                 "frames": (rule.DIAL, rule.KEY)}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def _door_finding(line: str, machine) -> str | None:
    """The kind of ``line``, a finding ``finish()`` left not judged, where
    it is ``machine``'s own and of a kind :data:`DOORS_LEFT` names: ``net``,
    a net of it; ``piston``, a piston of it that declares no stroke, or two
    that move through one cell; ``reader``, a comparator of its reading an
    item frame; ``nets``, its saying it declares none. None otherwise. A
    machine written under a ``name=`` of its own carries it as ``label``,
    which its findings name it by."""
    prefix = f"machine {machine.get('label') or machine['placed'].name!r}: not judged: "
    if not line.startswith(prefix):
        return None
    rest = line[len(prefix):]
    if rest.startswith("net "):
        return "net"
    if rest.startswith("the piston at "):
        return "piston"
    if rest.startswith("declared nets: none"):
        return "nets"
    if any(rest.startswith(f"{cell} minecraft:comparator[")
           for cell in machine["cells"].get("readers", ())):
        return "reader"
    return None


def _site_of(placed) -> tuple:
    """``(positional, site)`` of a placed machine: whether it holds dust or
    a piston (``scenario.POSITIONAL_BLOCKS``), and its site's hash class
    (``scenario.site_class``), None at a seamed site."""
    cells_low, cells_high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(cells_low, cells_high))
    return (any(state.name in sc.POSITIONAL_BLOCKS
                for state in placed.world_cells().values()),
            sc.site_class(placed.corner(), size))


def _check_sites(save, planned, world: str) -> None:
    """Refuse (``NBTError``), before any machine of ``world`` is written to
    ``save``, each of ``planned``, ``(name, at, placed)`` in the order they
    are written: one holding dust or a piston at a seamed site, naming the
    shifts onto an interior one; one whose box overlaps an earlier one's;
    and one whose box reaches a chunk the copy does not store or holds
    anything but air there."""
    boxes = []
    for name, at, placed in planned:
        positional, site = _site_of(placed)
        if positional and site is None:
            cells_low, cells_high = placed.box(volume=False)
            size = tuple(top - bottom + 1 for bottom, top in zip(cells_low, cells_high))
            shifts = ", ".join(str(shift) for shift in
                               sc.nearest_interior(placed.corner(), size)[:3])
            raise NBTError(f"the {name} machine holds dust or a piston and stands at "
                           f"{at}, a seamed site, and every such machine of {world} "
                           f"stands at an interior hash class: shift it by one of "
                           f"{shifts}")
        (low, high) = box = placed.box()
        for other, (olow, ohigh) in boxes:
            if all(low[k] <= ohigh[k] and olow[k] <= high[k] for k in range(3)):
                raise NBTError(f"the {name} machine's box {low}..{high} overlaps the "
                               f"{other} machine's, {olow}..{ohigh}")
        for y in range(low[1], high[1] + 1):
            for z in range(low[2], high[2] + 1):
                for x in range(low[0], high[0] + 1):
                    standing = save.get_block(x, y, z, dimension=OVERWORLD)
                    if standing is None:
                        raise NBTError(f"the {name} machine's box {low}..{high} "
                                       f"reaches {(x, y, z)}, in a chunk the copy "
                                       f"does not store")
                    if standing.name not in AIR_BLOCKS:
                        raise NBTError(f"the {name} machine's box {low}..{high} holds "
                                       f"{standing} at {(x, y, z)} in the copy, and "
                                       f"every machine of {world} stands in air")
        boxes.append((name, box))


def doors_world(directory) -> dict:
    """The doors' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, the
    iron hatch of width 1, the hidden door, the 3x3 piston door and the
    combination lock at dial 0 and key 0 -- each its catalog sample
    (:func:`_door_rule`) -- written by ``Builder.machine`` at the default
    ``proof=`` on its floor block of :data:`DOORS_AT`, unturned, its walk
    left out (each passage, and the walk to a lever or a frame, is the hand
    test's question); the session finished, and saved.

    Gives ``{name: machine}`` in :data:`DOORS_AT` order, each machine a
    dict: ``rule`` the sample, ``placed`` the placed circuit, ``result``
    the writer's result, ``box`` the placed circuit's box, volume, frames
    and all, ``cells`` the world cells its seeded run names
    (:func:`_door_cells`), ``positional`` whether it holds dust or a piston
    (``scenario.POSITIONAL_BLOCKS``), ``site`` its site's hash class
    (``scenario.site_class``), and ``unjudged`` what ``finish()`` left not
    judged of it, each finding in words, of the kinds :data:`DOORS_LEFT`
    names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an
    ``NBTError``, before any machine is written: one holding dust or a
    piston at a seamed site, naming the shifts onto an interior one, and
    one whose box overlaps another's, reaches a chunk the copy does not
    store or holds anything but air there; then a machine written at a
    level below ``run``, since the run that works it in place asks the
    game of what the game ran; and
    anything ``finish()`` found but what it leaves not judged of a kind
    :data:`DOORS_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the doors' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    entries = {entry.rule: entry for entry in catalog.RULES}
    _check_sites(save, [(name, at, _door_rule(entries[name]).at(*at))
                        for name, at in DOORS_AT], "the doors' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for name, at in DOORS_AT:
        rule = _door_rule(entries[name])
        placed = rule.at(*at)
        result = b.machine(placed, walk=False)
        if result.proof.level != "run":
            raise NBTError(f"the {name} machine was written at {result.proof}, and the "
                           f"doors' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entries[name].family})")
        cells_low, cells_high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(cells_low, cells_high))
        made[name] = {"rule": rule, "placed": placed, "result": result,
                      "box": placed.box(), "cells": _door_cells(name, placed, rule),
                      "positional": any(state.name in sc.POSITIONAL_BLOCKS
                                        for state in placed.world_cells().values()),
                      "site": sc.site_class(placed.corner(), size), "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((name for name, _ in DOORS_AT
                      if _door_finding(line, made[name]) in DOORS_LEFT[name]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a doors' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def _still_names(scenario) -> tuple:
    """The measures ``scenario``'s ``Still`` steps name, in its order."""
    return tuple(step.name for step in scenario.steps
                 if isinstance(step, Still) and step.name is not None)


def doors_measures(made) -> dict:
    """``{name: {measure: ticks}}``: for each machine of the doors' world
    (:func:`doors_world` gave ``made``), what the vendored record of its
    layout, at the turn and hand it stands at, measured of each ``Still``
    its own scenario names -- the hidden door's and the 3x3 door's
    ``closed`` and ``opened`` -- and ``{}`` for the hatch and the lock,
    whose scenarios wait fixed ticks and measure nothing. Refused
    (``NBTError``) as :func:`machine_measures` refuses."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    found = {}
    for name, _ in DOORS_AT:
        machine = made[name]
        (scenario,) = machine["rule"].scenarios()
        wanted = _still_names(scenario)
        found[name] = (_vendored_measures(name, machine["placed"], scenario,
                                          entries[name].family, wanted)
                       if wanted else {})
    return found


def doors_steps(made, measures) -> tuple:
    """``(then, expects, same)`` of the doors' run: each machine of
    :data:`DOORS_AT` worked through its own scenario in turn
    (:func:`clock_steps`, its reads prefixed by :data:`DOORS_PREFIXES`),
    each ``Still`` a wait to its vendored measure (:func:`doors_measures`),
    and the 3x3 door's ``closed`` read in its shut pose, which the rule
    lays (``PistonDoor3.shut``), so the piston that rides the honey's line
    is asked for at the honey's home; then every box held to ``first`` at
    ``last``. The scenarios ask no count."""
    then, expects, same = [], [], []
    for name, _ in DOORS_AT:
        machine = made[name]
        rule, placed = machine["rule"], machine["placed"]
        (scenario,) = rule.scenarios()
        poses = {"closed": rule.shut(placed)} if name == "PistonDoor3" else None
        steps = clock_steps(DOORS_PREFIXES[name], placed, scenario,
                            measures=measures.get(name), poses=poses, run="doors'")
        if steps[3]:
            raise NBTError(f"the {name} scenario {scenario.name} counts what a "
                           f"container holds, which the doors' run does not ask")
        then += steps[0]
        expects += steps[1]
        same += steps[2]
    same += [("first", "last", _box(*made[name]["box"])) for name, _ in DOORS_AT]
    return then, expects, same


def doors_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the doors' run over the world in
    ``directory`` (:func:`doors_world` gave ``made``;
    :func:`doors_measures` ``measures``): every machine's box; the steps of
    :func:`doors_steps` -- the hatch's lever used and each trapdoor read
    open in that tick, four ticks on used again and read shut in that tick,
    and its box read four ticks on as at ``first``; the hidden door's lever
    used, a tick on its upper sweep cell read a moving piston, at its
    ``closed`` both leaves read behind the opening and both pistons
    extended, its lever used again and at its ``opened`` both leaves read
    home, its box as at ``first``; the 3x3 door's lever used and at its
    ``closed`` the honey and the leaves read in the doorway and every
    piston extended, used again and at its ``opened`` the doorway read air,
    every leaf and the honey home, its box as at ``first``; the lock's lamp
    and torch read lit 30 ticks on and its box as at ``first``; then a wait
    of :data:`SEEDED_WAIT` and every box at ``last`` as at ``first``;
    vendored at :data:`DOORS_VENDOR`.

    The lock's reads ask only that the game keeps it as stored: its
    scenario's ``Wake`` is left out (:func:`clock_steps`), and no step here
    makes a comparator read a frame again, so the lamp would read lit with
    a wrong key too. Its reading of its key rests on
    ``fixtures/machines/locks.json``, whose scenario wakes it."""
    then, expects, same = doors_steps(made, measures)
    words = []
    for verb, value in then:
        words += ["--then", verb, *(value if verb == "use" else (value,))]
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", DOORS_VENDOR]
    return _seeded_command(directory, [made[name]["box"] for name, _ in DOORS_AT],
                           *words)


# --------------------------------------------------------------------------
# The farms' world: the smelter array, the cane farm and the pumpkin farm as
# the writer writes them, fed and grown in place by the game
# --------------------------------------------------------------------------

#: Each machine the farms' world holds, in the order it is written and
#: worked, by its catalog name, with the floor block it stands on, unturned.
#: Every one floats over the 26.3 fixture's two finished chunks of ground,
#: (-31, 0) and (-30, 0), whose ground tops out at y=65, so every cell of a
#: box the machine does not write is air and nothing stands over a farm to
#: the world's top; each lies inside one chunk, far enough inside the two
#: that what the writer reads round it lies in chunks the copy stores
#: (:data:`SEEDED_PADDING`); three cells of air or more lie between the
#: boxes; and each farm, which holds dust and pistons, stands at an interior
#: hash class -- the cane farm's 12 and the pumpkin farm's 3 -- where its
#: verdicts, run at all 256, cover it. The smelter array holds neither, so
#: its verdicts cover every site.
FARMS_AT = (("SmelterArray", (-474, 72, 3)),
            ("CaneFarm", (-491, 72, 4)),
            ("GourdFarm", (-485, 72, 3)))
#: Which catalog sample of each the farms' world writes, by the attributes
#: that tell its samples apart: the smelter array of three units, whose
#: three furnaces smelt all three recipes of ``stock.SMELTS``; the cane farm
#: of three columns, each with a neighbor; and the pumpkin farm of one unit.
FARM_SAMPLES = {"SmelterArray": (("count", 3),), "CaneFarm": (("count", 3),),
                "GourdFarm": (("count", 1), ("gourd", "pumpkin"))}
#: The scenario each machine's run follows, and the measures of it the run
#: waits by, each read off the family's vendored record: the smelter's
#: first ingot and every ingot in its chest, and the cane's third cell
#: grown. A gourd's fruit comes when the level's random lets it, so its
#: farm measures nothing.
FARM_MEASURES = {"SmelterArray": ("smelt", ("first", "all")),
                 "CaneFarm": ("harvest", ("grown",)), "GourdFarm": ("harvest", ())}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_door_finding`): the smelter array nothing; each farm its saying
#: it declares no net, an observer's pulse being what carries its signal,
#: and each of its pistons, which declare no stroke.
FARMS_LEFT = {"SmelterArray": (), "CaneFarm": ("nets", "piston"),
              "GourdFarm": ("nets", "piston")}
#: Where the farms' seeded run is vendored, from the repository's root.
FARMS_VENDOR = "fixtures/machines/seeded/farms.json"


def _farm_rule(entry):
    """The catalog sample of a :data:`FARMS_AT` entry's rule the farms'
    world writes (:data:`FARM_SAMPLES`)."""
    found = catalog.samples(entry)
    for attribute, value in FARM_SAMPLES.get(entry.rule, ()):
        found = [rule for rule in found if getattr(rule, attribute) == value]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"farms' world could write, and it writes one")
    return found[0]


def _farm_cells(name: str, placed, rule) -> dict:
    """The world cells of a placed machine of the farms' world its seeded
    run names, by role: the smelter array's ore and fuel hoppers, furnaces,
    collecting line and chest; the cane farm's first, second and third cell
    of each column and its chest; and the pumpkin farm's stems, fruit
    cells, farmland, hoppers and chest. A role of several cells is a
    tuple, in the rule's order."""
    if name == "SmelterArray":
        local = {"ore_hoppers": rule.ore_hoppers, "fuel_hoppers": rule.fuel_hoppers,
                 "furnaces": rule.furnaces, "line": rule.line, "chest": rule.chest}
    elif name == "CaneFarm":
        local = {"canes": rule.canes,
                 "seconds": tuple((across, up + 1, out) for across, up, out in rule.canes),
                 "tops": tuple((across, up + 2, out) for across, up, out in rule.canes),
                 "chest": rule.chest}
    else:
        local = {"stems": rule.stems, "fruits": rule.fruits, "soils": rule.soils,
                 "hoppers": rule.hoppers, "chest": rule.chest}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def farms_world(directory) -> dict:
    """The farms' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, the
    smelter array of three units, the cane farm of three columns and the
    pumpkin farm of one unit -- each its catalog sample (:func:`_farm_rule`)
    -- written by ``Builder.machine`` at the default ``proof=`` on its floor
    block of :data:`FARMS_AT`, unturned, its walk left out (the walk to a
    chest or a hopper is the hand test's question); the session finished,
    and saved.

    Gives ``{name: machine}`` in :data:`FARMS_AT` order, each machine a
    dict: ``rule`` the sample, ``placed`` the placed circuit, ``result``
    the writer's result, ``box`` the placed circuit's box, volume and all,
    ``cells`` the world cells its seeded run names (:func:`_farm_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`FARMS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an
    ``NBTError``, before any machine is written: one holding dust or a
    piston at a seamed site, naming the shifts onto an interior one, and
    one whose box overlaps another's, reaches a chunk the copy does not
    store or holds anything but air there (:func:`_check_sites`); then a
    machine written at a level below ``run``, since the run that works it
    in place asks the game of what the game ran; and anything ``finish()``
    found but what it leaves not judged of a kind :data:`FARMS_LEFT` names:
    a block the game will not keep, a machine fault, one not at rest -- a
    farm found grown among them -- and any other finding not judged. A
    refusal leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the farms' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    entries = {entry.rule: entry for entry in catalog.RULES}
    _check_sites(save, [(name, at, _farm_rule(entries[name]).at(*at))
                        for name, at in FARMS_AT], "the farms' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for name, at in FARMS_AT:
        rule = _farm_rule(entries[name])
        placed = rule.at(*at)
        result = b.machine(placed, walk=False)
        if result.proof.level != "run":
            raise NBTError(f"the {name} machine was written at {result.proof}, and the "
                           f"farms' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entries[name].family})")
        positional, site = _site_of(placed)
        made[name] = {"rule": rule, "placed": placed, "result": result,
                      "box": placed.box(), "cells": _farm_cells(name, placed, rule),
                      "positional": positional, "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((name for name, _ in FARMS_AT
                      if _door_finding(line, made[name]) in FARMS_LEFT[name]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a farms' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def farms_measures(made) -> dict:
    """``{name: {measure: ticks}}``: for each machine of the farms' world
    (:func:`farms_world` gave ``made``), what the vendored record of its
    layout, at the turn and hand it stands at, measured of the scenario
    :data:`FARM_MEASURES` names -- the smelter's ``first`` and ``all``, the
    cane's ``grown`` -- and ``{}`` for the pumpkin farm, which measures
    nothing. Refused (``NBTError``) as :func:`machine_measures` refuses."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    found = {}
    for name, _ in FARMS_AT:
        machine = made[name]
        scenario_name, wanted = FARM_MEASURES[name]
        _, _, scenario = case_scenario(machine["rule"], scenario_name)
        found[name] = (_vendored_measures(name, machine["placed"], scenario,
                                          entries[name].family, wanted)
                       if wanted else {})
    return found


def _asked(step) -> str:
    """The ``--expect`` text of an ``Expect`` that names its block."""
    return _expected(BlockState.parse(step.block), step.props or {})


def _uncounted(holds, cell, item, count) -> None:
    """``(cell, item, count)`` added to ``holds`` once."""
    if (cell, item, count) not in holds:
        holds.append((cell, item, count))


def farms_steps(made, measures) -> tuple:
    """``(puts, then, expects, counts, holds, wait)`` of the farms' run,
    each machine worked through its own scenario (:data:`FARM_MEASURES`),
    in the cells its circuit stands at, the forms the bench's readers give
    (:func:`_puts`, :func:`_then`, :func:`_expects` less the state's parse,
    :func:`_holds_at`, :func:`_holds`), and the run's last ``--wait``:

    * the smelter array: its scenario's puts, one coal and three of an ore
      into each unit's two hoppers; a read ``smelter_first`` at its vendored
      ``first`` and ``smelter_all`` at its ``all``, each with the count its
      scenario asks there of the chest; the counts its scenario asks once
      every coal has burned out asked of the run's ``last`` read -- three
      of each ingot in the chest and nothing else, every hopper and furnace
      empty -- with every furnace unlit, the last read taken no sooner
      than ``all`` and the scenario's burn-out wait after the puts. The
      reads at the vendored measures hold with a tick to spare: a
      development run over a fresh world of :func:`farms_world` on
      2026-12-01, the chest read after every wait from 208 to 211 and
      622 to 626, found its first ingot from the read after 209 and its
      ninth from the read after 625, each a tick ahead of the read the run
      makes at ``first`` (210 in every frame of the family's record) and
      ``all`` (626 at the turn and hand the array stands at, as in three
      other frames, the record's other four measuring 624), so neither
      read lands on the tick an ingot arrives;
    * the cane farm: its ``harvest``'s growth twice, each over every
      column's three cells for the scenario's ticks (``--then grow``); after
      the first, a read ``cane_grown`` at the vendored ``grown``, every
      column's third cell cane -- the growth ticks every column alike, so
      what the record measured of column 0 stands in each -- and after
      each, a read ``cane_cut_<r>`` at the end of the scenario's window for
      that harvest, counted from the growth as the probe counts it, with
      the count the scenario asks there (``2 n`` cane, then ``4 n``) and
      what it asks of each column once cut: the second cell air, the first
      cane; and at ``last`` the chest holding the ``4 n`` canes and nothing
      else;
    * the pumpkin farm: its ``harvest``'s first round alone, each unit's
      stem and farmland grown until the stem holds its attached stem
      (``--then grow`` with a stop), the next unit's after the cut's window,
      then a read ``gourd_cut`` at the end of the scenario's window for the
      round's fruit, counted from the last growth, with the count it asks
      there and what it asks of each unit once cut -- the stem at ``age`` 7,
      the fruit cell air, the farmland at ``moisture`` 7 -- and at ``last``
      the chest holding those ``n`` pumpkins and nothing else and every
      hopper empty.

    Refused (``NBTError``): a scenario not shaped so -- the steps named
    here missing, or a measure that falls before ticks already waited."""
    then, expects, counts, holds = [], [], [], []
    # The smelter array.
    smelter = made["SmelterArray"]
    rule, placed = smelter["rule"], smelter["placed"]
    _, _, scenario = case_scenario(rule, FARM_MEASURES["SmelterArray"][0])
    steps = scenario.steps
    puts = [(placed.world_cell(step.at), step.item, step.count, step.slot)
            for step in steps if isinstance(step, Put)]
    named = {step.name: index for index, step in enumerate(steps)
             if isinstance(step, Holds) and step.name}
    burn = next((step.ticks for step in steps[named.get("all", len(steps)):]
                 if isinstance(step, Wait)), None)
    if not puts or set(named) != {"first", "all"} or burn is None:
        raise NBTError(f"the {rule!r} scenario {scenario.name} has no puts, no first "
                       f"and all counts or no burn-out wait for the farms' run to ask")
    first, every = (measures["SmelterArray"][word] for word in ("first", "all"))
    if every < first:
        raise NBTError(f"the {rule!r} scenario {scenario.name} measures all at {every}, "
                       f"before its first at {first}")
    then += [("wait", first), ("read", "smelter_first")]
    if every > first:
        then.append(("wait", every - first))
    then.append(("read", "smelter_all"))
    for word, read in (("first", "smelter_first"), ("all", "smelter_all")):
        step = steps[named[word]]
        counts.append((read, placed.world_cell(step.at), step.item, step.count))
    after = next(index for index in range(named["all"], len(steps))
                 if isinstance(steps[index], Wait))
    for step in steps[after:]:
        if isinstance(step, Holds):
            _uncounted(holds, placed.world_cell(step.at), step.item, step.count)
    expects += [("last", cell, "minecraft:furnace[lit=false]")
                for cell in smelter["cells"]["furnaces"]]
    elapsed = sum(value for verb, value in then if verb == "wait")
    # The cane farm.
    cane = made["CaneFarm"]
    rule, placed = cane["rule"], cane["placed"]
    _, _, scenario = case_scenario(rule, FARM_MEASURES["CaneFarm"][0])
    steps = scenario.steps
    grows = [index for index, step in enumerate(steps) if isinstance(step, Grow)]
    harvests = [index for index, step in enumerate(steps)
                if isinstance(step, Holds) and step.within]
    grown = measures["CaneFarm"]["grown"]
    if len(grows) != 2 or len(harvests) != 2:
        raise NBTError(f"the {rule!r} scenario {scenario.name} grows {len(grows)} times "
                       f"and counts {len(harvests)} harvests, and the farms' run grows "
                       f"and reads two")
    # What the scenario asks of each column once its first harvest is in,
    # asked of each harvest here: the second cell air, the first cane.
    cut = [(placed.world_cell(other.at), _asked(other))
           for other in steps[harvests[0] + 1:grows[1]]
           if isinstance(other, Expect) and not other.within and other.block]
    for round_, (grow, held) in enumerate(zip(grows, harvests), 1):
        step, harvest = steps[grow], steps[held]
        then.append(("grow", (placed.world_cell(step.low), placed.world_cell(step.high),
                              step.ticks, None)))
        waited = 0
        if round_ == 1:
            then += [("wait", grown), ("read", "cane_grown")]
            expects += [("cane_grown", cell, "minecraft:sugar_cane")
                        for cell in cane["cells"]["tops"]]
            waited = grown
        if harvest.within <= waited:
            raise NBTError(f"the {rule!r} scenario {scenario.name} counts its harvest "
                           f"within {harvest.within} ticks of the growth, by when the "
                           f"run has waited {waited}")
        read = f"cane_cut_{round_}"
        then += [("wait", harvest.within - waited), ("read", read)]
        counts.append((read, placed.world_cell(harvest.at), harvest.item, harvest.count))
        expects += [(read, cell, text) for cell, text in cut]
    for step in steps[harvests[-1] + 1:]:
        if isinstance(step, Holds):
            _uncounted(holds, placed.world_cell(step.at), step.item, step.count)
    last = steps[harvests[-1]]
    _uncounted(holds, placed.world_cell(last.at), last.item, last.count)
    # The pumpkin farm: the first round alone.
    gourd = made["GourdFarm"]
    rule, placed = gourd["rule"], gourd["placed"]
    _, _, scenario = case_scenario(rule, FARM_MEASURES["GourdFarm"][0])
    steps = scenario.steps
    collected = next((index for index, step in enumerate(steps)
                      if isinstance(step, Holds) and step.name == "collected_0"), None)
    if collected is None:
        raise NBTError(f"the {rule!r} scenario {scenario.name} counts no collected_0, "
                       f"and the farms' run reads its first round's fruit")
    grows = [steps[index] for index in range(collected) if isinstance(steps[index], Grow)]
    cuts = [step for step in steps[:collected] if isinstance(step, Expect)
            and (step.name or "").startswith("cut")]
    if not grows or len(cuts) != len(grows) or any(step.until is None for step in grows):
        raise NBTError(f"the {rule!r} scenario {scenario.name} has no growth until a "
                       f"stem fruits, each cut, in its first round")
    for order, step in enumerate(grows):
        cell, block = step.until
        then.append(("grow", (placed.world_cell(step.low), placed.world_cell(step.high),
                              step.ticks, (placed.world_cell(cell), block))))
        if order < len(grows) - 1:
            then.append(("wait", cuts[order].within))
    fruit = steps[collected]
    then += [("wait", fruit.within), ("read", "gourd_cut")]
    counts.append(("gourd_cut", placed.world_cell(fruit.at), fruit.item, fruit.count))
    expects += [("gourd_cut", placed.world_cell(step.at), _asked(step)) for step in cuts]
    end = next((index for index in range(collected + 1, len(steps))
                if isinstance(steps[index], Grow)), len(steps))
    expects += [("gourd_cut", placed.world_cell(step.at), _asked(step))
                for step in steps[collected + 1:end]
                if isinstance(step, Expect) and not step.within and step.block]
    _uncounted(holds, placed.world_cell(fruit.at), fruit.item, fruit.count)
    _uncounted(holds, placed.world_cell(fruit.at), None, fruit.count)
    for cell in gourd["cells"]["hoppers"]:
        _uncounted(holds, cell, None, 0)
    elapsed = sum(value for verb, value in then if verb == "wait")
    wait = max(SEEDED_WAIT, every + burn - elapsed)
    return puts, then, expects, counts, holds, wait


def _then_words(then) -> list:
    """``--then`` words of ``then``, as :func:`_then` reads them back."""
    words = []
    for verb, value in then:
        if verb in ("use", "press"):
            words += ["--then", verb, *value]
        elif verb == "grow":
            low, high, ticks, until = value
            words += ["--then", verb, *low, *high, ticks]
            if until is not None:
                words += [*until[0], until[1]]
        elif verb == "drop":
            cell, item, count = value
            words += ["--then", verb, *cell, item, count]
        elif verb == "spawn":
            cell, kind, text, free_will = value
            words += ["--then", verb, *cell, kind]
            if text is not None:
                words.append(text)
            if not free_will:
                words.append(NO_FREE_WILL)
        elif verb == "discard":
            kind, low, high = value
            words += ["--then", verb, kind, *low, *high]
        elif verb == "place":
            cell, state = value
            words += ["--then", verb, *cell, state]
        else:
            words += ["--then", verb, value]
    return words


def farms_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the farms' run over the world in
    ``directory`` (:func:`farms_world` gave ``made``; :func:`farms_measures`
    ``measures``): every machine's box; the smelter's puts; the steps of
    :func:`farms_steps` -- the smelter's chest read at its vendored
    ``first`` and ``all``; the cane grown by ``--then grow``, read grown at
    its vendored ``grown`` and cut with its canes in the chest, twice; the
    pumpkin's stem grown until it holds its attached stem, read cut with
    the pumpkin in the chest -- and their counts, expectations and last
    wait; vendored at :data:`FARMS_VENDOR`."""
    puts, then, expects, counts, holds, wait = farms_steps(made, measures)
    words = []
    for cell, item, count, slot in puts:
        words += ["--put", *cell, item, count, slot]
    words += _then_words(then)
    words += ["--wait", wait]
    for cell, item, count in holds:
        words += ["--holds", *cell, "any" if item is None else item, count]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    words += ["--vendor", FARMS_VENDOR]
    return _seeded_command(directory, [made[name]["box"] for name, _ in FARMS_AT],
                           *words)


# --------------------------------------------------------------------------
# The flyers' world: two flying machines and the seven-segment display as
# the writer writes them through a worksite's builder, worked in place
# --------------------------------------------------------------------------

#: Each machine the flyers' world holds, in the order it is written and
#: worked, by the label it is written under (``Builder.machine(name=)``),
#: with the floor block it stands on, unturned. The two flyers are one rule
#: whose circuits share a name, so each is written under a label of its own,
#: which ``finish()`` names it by. Every one floats in air, over the 26.3
#: fixture's two chunks of ground, whose ground tops out at y=65, or over
#: the padding round them (:data:`FLYERS_PADDING`); each stands 16 blocks
#: or more inside the chunks the copy stores, since the writer reads that
#: far round a machine whose lever a calibrated sculk sensor could hear;
#: each flyer inside one chunk, so its flight crosses no chunk border;
#: three cells of air or more lie between the boxes; and each, holding dust
#: or a piston, stands at an interior hash class -- both flyers' 4 and the
#: display's 9 -- where its verdicts, run at all 256, cover it.
FLYERS_AT = (("level flyer", (-490, 72, 40)),
             ("upright flyer", (-475, 72, 40)),
             ("seven-segment display", (-476, 72, 22)))
#: The catalog sample each label writes: its rule, and the attributes that
#: tell its samples apart. Both flyers at distance 3, the longest the game
#: ran; the level one in slime and the upright one, resting low, in honey,
#: so each sticky block is worked in place; the display its one sample, on
#: stone.
FLYER_SAMPLES = {
    "level flyer": ("FlyingMachine", (("distance", 3), ("heading", "level"),
                                      ("sticky", "slime"))),
    "upright flyer": ("FlyingMachine", (("distance", 3), ("heading", "up"),
                                        ("sticky", "honey"))),
    "seven-segment display": ("SevenSegment", ())}
#: The prefix of the reads each machine's steps take (:func:`clock_steps`),
#: by label.
FLYERS_PREFIXES = {"level flyer": "level", "upright flyer": "upright",
                   "seven-segment display": "display"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_door_finding`): each flyer its saying it declares no net, an
#: observer's pulse being what carries its signal; the display, whose four
#: nets the static checks judge, nothing.
FLYERS_LEFT = {"level flyer": ("nets",), "upright flyer": ("nets",),
               "seven-segment display": ()}
#: The corners of the finished air chunks the flyers' world pads the
#: fixture with: wider than :data:`SEEDED_PADDING`, so the display, 29 by
#: 22, stands 16 blocks inside them: its box starts at z=1, so its reach
#: ends at z=-15, and one row of chunks north of z=0 is all it needs.
#: Every chunk lies in the regions ``r.-1.-1`` and ``r.-1.0``; the
#: worksite is opened over all of it.
FLYERS_PADDING = ((-512, 0, -16), (-449, 0, 63))
#: The worksite the flyers' world is written under. A flyer is destructive,
#: and the writer refuses a destructive circuit from a Builder no worksite
#: made; its snapshot sits under ``worksites/``, which a seeded run does
#: not seed (:func:`seed_files` names region, entity and POI files alone).
FLYERS_WORKSITE = "seeded-flyers"
#: The codes the display is set to in the seeded run, in order, one lever a
#: step: the first eight of the Gray path after 0, the scenario's own --
#: 1, 3, 2, 6, 7, 5, 4 and 12, every lever thrown on once -- then 8, the
#: four lever thrown back, and 0, the path's own last step: every lamp lit
#: at 8, and the box back at rest.
DISPLAY_CODES = (*GRAY[:9], 8, 0)
#: Where the flyers' seeded run is vendored, from the repository's root.
FLYERS_VENDOR = "fixtures/machines/seeded/flyers.json"


def _flyer_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry and the sample of it the label
    ``label`` of :data:`FLYERS_AT` writes (:data:`FLYER_SAMPLES`)."""
    rule_name, attributes = FLYER_SAMPLES[label]
    entry = next(entry for entry in catalog.RULES if entry.rule == rule_name)
    found = catalog.samples(entry)
    for attribute, value in attributes:
        found = [rule for rule in found if getattr(rule, attribute) == value]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {rule_name} the "
                       f"flyers' world could write as the {label}, and it writes one")
    return entry, found[0]


def _flyer_cells(placed, rule) -> dict:
    """The world cells of a placed machine of the flyers' world its seeded
    run names, by role: a flyer's ``launch`` and ``recall`` levers, the
    eight cells of its engine at rest (``rest``) and at its other dock
    (``far``); the display's four ``levers``, ``d`` to ``a``, and seven
    ``lamps``, ``a`` to ``g``. A role of several cells is a tuple, in that
    order."""
    if type(rule).__name__ == "FlyingMachine":
        ports = rule.circuit().ports
        far = rule.distance - rule.rest
        local = {"launch": ports["launch"].cell, "recall": ports["recall"].cell,
                 "rest": rule.engine(rule.rest), "far": rule.engine(far)}
    else:
        local = {"levers": tuple(rule.LEVERS[name] for name in "dcba"),
                 "lamps": tuple(rule.LAMPS[segment] for segment in "abcdefg")}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def flyers_world(directory) -> dict:
    """The flyers' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`FLYERS_PADDING`) and saved; then a worksite,
    :data:`FLYERS_WORKSITE`, opened over the padding, and through its
    ``site.builder()`` the level flyer of distance 3 in slime, the upright
    flyer of distance 3 in honey, resting low, and the seven-segment display
    on stone -- each its catalog sample (:func:`_flyer_rule`) -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`FLYERS_AT`, unturned, under its label (``name=``), each flyer
    with ``allow_destruction=True``, since a flyer is destructive and the
    writer refuses one without it or from a Builder no worksite made; its
    walk left out (the walk to a lever is the hand test's question, and the
    upright flyer's top lever has no stand); the session finished, saved,
    and the worksite accepted. The worksite's snapshot stays under
    ``worksites/``, which the seeded run does not seed.

    Gives ``{label: machine}`` in :data:`FLYERS_AT` order, each machine a
    dict: ``label``, ``rule`` the sample, ``family`` its catalog family,
    ``placed`` the placed circuit, ``result`` the writer's result, ``box``
    the placed circuit's box, volume and all, ``cells`` the world cells its
    seeded run names (:func:`_flyer_cells`), ``positional`` whether it holds
    dust or a piston, ``site`` its site's hash class, and ``unjudged`` what
    ``finish()`` left not judged of it, each finding in words, of the kinds
    :data:`FLYERS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and as the worksite's
    ``open`` refuses; and, as an ``NBTError``, before any machine is
    written: one holding dust or a piston at a seamed site, naming the
    shifts onto an interior one, and one whose box overlaps another's,
    reaches a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at a level below
    ``run``, since the run that works it in place asks the game of what the
    game ran; and anything ``finish()`` found but what it leaves not judged
    of a kind :data:`FLYERS_LEFT` names: a block the game will not keep, a
    machine fault, one not at rest -- a flyer away from its rest dock among
    them -- and any other finding not judged. A refusal leaves what was made
    before it in ``directory`` -- the padded world, and the worksite's
    snapshot once it is opened -- no machine saved, and the worksite not
    accepted."""
    fault = _not_new(directory, "the flyers' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*FLYERS_PADDING, dimension=OVERWORLD)
    save.save()
    (x0, _, z0), (x1, _, z1) = FLYERS_PADDING
    worksite = Worksite.open(directory, (x0, z0), (x1, z1), name=FLYERS_WORKSITE,
                             dimension=OVERWORLD)
    save = worksite.save
    chosen = {label: _flyer_rule(label) for label, _ in FLYERS_AT}
    _check_sites(save, [(label, at, chosen[label][1].at(*at)) for label, at in FLYERS_AT],
                 "the flyers' world")
    b = worksite.builder()
    made = {}
    for label, at in FLYERS_AT:
        entry, rule = chosen[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label,
                           allow_destruction=placed.destructive)
        if result.proof.level != "run":
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"flyers' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _flyer_cells(placed, rule), "positional": positional,
                       "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in FLYERS_AT
                      if _door_finding(line, made[label]) in FLYERS_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a flyers' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    worksite.accept()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def flyers_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each flyer of the flyers' world
    (:func:`flyers_world` gave ``made``), what the vendored record of its
    layout, at the turn and hand it stands at, measured of each leg of its
    ``trip`` -- ``out_1``, ``back_1``, ``out_2`` and ``back_2``, its rule's
    ``arithmetic()`` -- and ``{}`` for the display, whose reads each wait
    its rule's ``SETTLE`` and measure nothing. Refused (``NBTError``) as
    :func:`machine_measures` refuses."""
    found = {}
    for label, _ in FLYERS_AT:
        machine = made[label]
        rule = machine["rule"]
        if FLYER_SAMPLES[label][0] != "FlyingMachine":
            found[label] = {}
            continue
        _, _, scenario = case_scenario(rule, "trip")
        found[label] = _vendored_measures(label, machine["placed"], scenario,
                                          machine["family"], tuple(rule.arithmetic()))
    return found


def display_scenario(rule) -> Scenario:
    """The display's steps in the flyers' seeded run, as a scenario of the
    unturned display ``rule`` (a ``SevenSegment``), named ``seeded``: its
    own scenario's opening -- ``Snapshot("rest")``, ``Wake()``,
    ``Unchanged("rest")`` and its seven lamps as code 0 shows them -- then,
    for each step of :data:`DISPLAY_CODES`, a ``Use`` of the one lever that
    changes, ``Wait(rule.SETTLE)`` and the seven lamps as ``rule.TABLE``
    shows the new code, read at that tick; then ``Unchanged("rest",
    name="restored")``. Its steps up to code 12 are the rule's own
    ``count``'s. Refused (``NBTError``): a step of :data:`DISPLAY_CODES`
    that changes no lever or more than one."""
    def reads(code: int) -> list:
        lit = rule.TABLE[code]
        return [Expect(rule.LAMPS[segment],
                       {"lit": "true" if segment in lit else "false"})
                for segment in "abcdefg"]

    steps = [Snapshot("rest"), Wake(), Unchanged("rest"), *reads(DISPLAY_CODES[0])]
    for before, after in zip(DISPLAY_CODES, DISPLAY_CODES[1:]):
        lever = next((name for name, value in LEVER_VALUES.items()
                      if value == before ^ after), None)
        if lever is None:
            raise NBTError(f"the display's seeded codes go from {before} to {after}, "
                           f"which is no one lever's throw")
        steps += [Use(rule.LEVERS[lever]), Wait(rule.SETTLE), *reads(after)]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("seeded", tuple(steps))


def flyers_steps(made, measures) -> tuple:
    """``(then, expects, same)`` of the flyers' run, in the forms the
    bench's readers give (:func:`_then`, :func:`_expects` less the state's
    parse, :func:`_sames`): each machine of :data:`FLYERS_AT` worked in turn
    through its steps (:func:`clock_steps`, its reads prefixed by
    :data:`FLYERS_PREFIXES`) -- each flyer through its rule's ``trip``, each
    ``Still`` a wait to its vendored measure (:func:`flyers_measures`): its
    launch lever used and the engine read whole at its far dock, the rest
    cells it left air; its recall lever used and the engine read at rest;
    the same again; and its box at the end as at ``first`` -- and the
    display through :func:`display_scenario`, each read its rule's
    ``SETTLE`` ticks after its lever, its box at the last code, 0, as at
    ``first``; then every box held to ``first`` at ``last``. Refused
    (``NBTError``) as :func:`clock_steps` refuses, and a scenario that
    counts what a container holds, which none of these machines has."""
    then, expects, same = [], [], []
    for label, _ in FLYERS_AT:
        machine = made[label]
        rule, placed = machine["rule"], machine["placed"]
        if FLYER_SAMPLES[label][0] == "FlyingMachine":
            _, _, scenario = case_scenario(rule, "trip")
        else:
            scenario = display_scenario(rule)
        steps = clock_steps(FLYERS_PREFIXES[label], placed, scenario,
                            measures=measures.get(label), run="flyers'")
        if steps[3]:
            raise NBTError(f"the {label} scenario {scenario.name} counts what a "
                           f"container holds, which the flyers' run does not ask")
        then += steps[0]
        expects += steps[1]
        same += steps[2]
    same += [("first", "last", _box(*made[label]["box"])) for label, _ in FLYERS_AT]
    return then, expects, same


def flyers_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the flyers' run over the world in
    ``directory`` (:func:`flyers_world` gave ``made``;
    :func:`flyers_measures` ``measures``): every machine's box; the steps of
    :func:`flyers_steps` -- the level flyer out and back twice, read whole
    at its far dock at each ``out`` measure and at rest at each ``back``,
    its box at the end as at ``first``; the upright flyer the same, its top
    lever used where it hangs, which has no stand; the display set to each
    code of :data:`DISPLAY_CODES` in turn, its seven lamps read
    ``SETTLE`` ticks after each lever, and its box back at 0 as at
    ``first`` -- with their expectations; a wait of :data:`SEEDED_WAIT` and
    every box at ``last`` as at ``first``; vendored at
    :data:`FLYERS_VENDOR`. It uses the verbs every seeded run uses:
    ``use``, ``wait`` and ``read``, ``--expect`` and ``--same``."""
    then, expects, same = flyers_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", FLYERS_VENDOR]
    return _seeded_command(directory, [made[label]["box"] for label, _ in FLYERS_AT],
                           *words)


# --------------------------------------------------------------------------
# The passages' world: the rest of the doors -- the Jeb door, the vault door,
# the painting door and the book key's door, with a lamp of the book key's
# at a wrong page -- as the writer writes them, worked in place by the game
# --------------------------------------------------------------------------

#: Each machine the passages' world holds, in the order it is written and
#: worked, by label, with the floor block it stands on, unturned. Every one
#: floats over the 26.3 fixture's two finished chunks of ground, (-31, 0)
#: and (-30, 0), whose ground tops out at y=65, so every cell of a box the
#: machine does not write is air: the three doors of the lower row on floors
#: at y=72, the Jeb door's pistons and its way down reaching to y=70, and
#: the painting door and the lamp on floors at y=84, over them. Each stands
#: far enough inside the padded copy (:data:`SEEDED_PADDING`) that what the
#: writer reads round a machine lies in chunks the copy stores; three cells
#: of air or more lie between the boxes; and each machine holding dust or a
#: piston stands at an interior hash class -- the Jeb door's 7, the vault
#: door's 6 and the book key's door's 9 -- where its verdicts, run at all
#: 256, cover it. The painting door and the lamp hold neither, so their
#: verdicts cover every site.
PASSAGES_AT = (("jeb door", (-467, 72, 6)),
               ("vault door", (-478, 72, 3)),
               ("painting door", (-477, 84, 6)),
               ("book key door", (-489, 72, 2)),
               ("wrong-page lamp", (-489, 84, 2)))
#: The rule each label writes, by its catalog name: each its catalog
#: sample, and the lamp the book key's lamp in the sample's casing and face,
#: its dial lectern open at :data:`PASSAGES_LAMP_PAGE` and its key the
#: sample's, a pair of ``BookKey.PAIRS`` the game runs and one the lamp
#: refuses at.
PASSAGE_RULES = {"jeb door": "JebDoor", "vault door": "VaultDoor",
                 "painting door": "PaintingDoor", "book key door": "BookKey",
                 "wrong-page lamp": "BookKey"}
#: The page the lamp's dial lectern is written open at: one before the key,
#: the book's 7 of 15 on its own screen against the key's 8.
PASSAGES_LAMP_PAGE = 6
#: The prefix of the reads each machine's steps take, by label.
PASSAGES_PREFIXES = {"jeb door": "jeb", "vault door": "vault",
                     "painting door": "painting", "book key door": "book",
                     "wrong-page lamp": "lamp"}
#: The measures of each levered or buttoned door's vendored record its
#: steps wait by, by label: the Jeb door's of ``toggle``, the vault door's
#: of ``stages``; the painting door, the book key's door and the lamp wait
#: fixed ticks and measure nothing.
PASSAGE_MEASURES = {"jeb door": ("shut", "opened", "home"),
                    "vault door": ("inner_shut", "outer_shut", "closed",
                                   "outer_open", "inner_open")}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_passage_finding`): the Jeb door its net and its two buttons,
#: which no rule of the signal model's works and no rest rule judges; the
#: vault door its net; the book key's door its net and its two pistons,
#: which declare no stroke; the painting door and the lamp nothing.
PASSAGES_LEFT = {"jeb door": ("net", "button"), "vault door": ("net",),
                 "painting door": (), "book key door": ("net", "piston"),
                 "wrong-page lamp": ()}
#: The ticks the painting door stands before it is read again: past its
#: scenario's 210, two of each painting's survival checks, and more.
PASSAGES_PAINTING_WAIT = 300
#: Where the passages' seeded run is vendored, from the repository's root.
PASSAGES_VENDOR = "fixtures/machines/seeded/passages.json"


def passage_rule(label: str):
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`PASSAGE_RULES`), and the rule -- its one catalog sample, and
    for the lamp the book key's lamp at :data:`PASSAGES_LAMP_PAGE` in the
    sample's casing, face, pages and key. Refused (``NBTError``): an entry
    with other than one sample, and a lamp page that is the key or makes a
    pair the rule's cases do not run (``BookKey.PAIRS``)."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    entry = entries[PASSAGE_RULES[label]]
    found = catalog.samples(entry)
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"passages' world could write as its {label}, and it writes one")
    (rule,) = found
    if label == "wrong-page lamp":
        pair = (PASSAGES_LAMP_PAGE, rule.key)
        if PASSAGES_LAMP_PAGE == rule.key or pair not in BookKey.PAIRS:
            raise NBTError(f"the passages' lamp is written open at a wrong page of a "
                           f"pair the game runs, and page {PASSAGES_LAMP_PAGE} with "
                           f"key {rule.key} is "
                           + ("the key" if PASSAGES_LAMP_PAGE == rule.key
                              else "no pair of BookKey.PAIRS"))
        rule = BookKey("lamp", pages=rule.pages, key=rule.key, page=PASSAGES_LAMP_PAGE,
                       casing=rule.casing, face=rule.face)
    return entry, rule


def _passage_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the passages' world its seeded
    run names, by role: the Jeb door's two buttons, its doorway, pistons and
    leaves' homes; the vault door's lever, its outer and inner doorways,
    pistons and homes; the painting door's paintings and the doorway its
    fans fill; the book key's door's dial and key lecterns, opening and
    pistons; and the lamp's two lecterns, its lamp and its torch. A role of
    several cells is a tuple, in the rule's order."""
    if label == "jeb door":
        local = {"buttons": tuple(rule.BUTTONS.values()), "doorway": rule.DOORWAY,
                 "pistons": tuple(rule.PISTONS.values()),
                 "homes": tuple(rule.HOMES.values())}
    elif label == "vault door":
        local = {"lever": rule.LEVER, "outer": rule.DOORWAYS["outer"],
                 "inner": rule.DOORWAYS["inner"],
                 "pistons": tuple(rule.PISTONS.values()),
                 "homes": tuple(rule.HOMES.values())}
    elif label == "painting door":
        local = {"paintings": tuple(rule.PAINTINGS.values()), "doorway": rule.DOORWAY}
    elif label == "book key door":
        local = {"dial": rule.DIAL, "key": rule.KEY, "opening": rule.OPENING,
                 "pistons": tuple(rule.PISTONS.values())}
    else:
        local = {"dial": rule.DIAL, "key": rule.KEY, "lamp": rule.LAMP,
                 "torch": rule.TORCH}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def _passage_finding(line: str, machine) -> str | None:
    """The kind of ``line``, a finding ``finish()`` left not judged, where
    it is ``machine``'s own: the kinds :func:`_door_finding` names, and
    ``button``, one of its buttons the rest model has no rule for. None
    otherwise."""
    found = _door_finding(line, machine)
    if found is not None:
        return found
    prefix = f"machine {machine.get('label') or machine['placed'].name!r}: not judged: "
    if not line.startswith(prefix):
        return None
    rest = line[len(prefix):]
    if any(rest.startswith(f"{cell} ")
           and rest[len(f"{cell} "):].split("[", 1)[0].endswith("_button")
           for cell in machine["cells"].get("buttons", ())):
        return "button"
    return None


def passages_world(directory) -> dict:
    """The passages' world, made in ``directory``, which must not be there
    or must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SEEDED_PADDING`) and saved; then, loaded afresh, the
    Jeb door, the vault door, the painting door, the book key's door and
    the book key's lamp at a wrong page -- each its rule of
    :func:`passage_rule` -- written by ``Builder.machine`` at the default
    ``proof=`` under its label on its floor block of :data:`PASSAGES_AT`,
    unturned, its walk left out (each passage, and the walk to a button, a
    lever or a lectern, is the hand test's question); the session
    finished, and saved.

    Gives ``{label: machine}`` in :data:`PASSAGES_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, ``cells`` the world cells its seeded run names
    (:func:`_passage_cells`), ``positional`` whether it holds dust or a
    piston, ``site`` its site's hash class, and ``unjudged`` what
    ``finish()`` left not judged of it, of the kinds :data:`PASSAGES_LEFT`
    names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    as :func:`doors_world` refuses: a site that is seamed, taken or not in
    air before any machine is written (:func:`_check_sites`); a machine
    written below ``run``, naming the family to vendor; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`PASSAGES_LEFT` names. A refusal leaves what was made before it in
    ``directory``, and no machine saved."""
    fault = _not_new(directory, "the passages' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: passage_rule(label) for label, _ in PASSAGES_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in PASSAGES_AT],
                 "the passages' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in PASSAGES_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        if result.proof.level != "run":
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"passages' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _passage_cells(label, placed, rule),
                       "positional": positional, "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in PASSAGES_AT
                      if _passage_finding(line, made[label]) in PASSAGES_LEFT[label]),
                     None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a passages' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def passages_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for the Jeb door and the vault door of
    the passages' world (:func:`passages_world` gave ``made``), what the
    vendored record of its layout, at the turn and hand it stands at,
    measured of each of :data:`PASSAGE_MEASURES` in its own scenario; and
    ``{}`` for the painting door, the book key's door and the lamp, whose
    scenarios wait fixed ticks. Refused (``NBTError``) as
    :func:`machine_measures` refuses, a family not vendored among it."""
    found = {}
    for label, _ in PASSAGES_AT:
        machine = made[label]
        wanted = PASSAGE_MEASURES.get(label, ())
        if not wanted:
            found[label] = {}
            continue
        (scenario,) = machine["rule"].scenarios()
        found[label] = _vendored_measures(label, machine["placed"], scenario,
                                          machine["family"], wanted)
    return found


def _timed_reads(prefix: str, count: int, elapsed: int, stages, then, expects) -> int:
    """The reads of one stimulus's measures, appended to ``then`` and
    ``expects``: ``stages`` ``[(ticks, [(cell, text), ...]), ...]``, each
    the ticks after the stimulus its expectations are asked at, in order;
    ``elapsed`` the ticks the stimulus itself has taken, so a stage it
    has passed is asked at once. Each stage later than the one before it
    waits to its ticks and takes a read ``<prefix>_<k>``; one at the same
    ticks is asked of the read before it. Gives the reads taken in all,
    ``count`` before."""
    current = None
    for ticks, asked in stages:
        wait = ticks - elapsed
        if wait > 0:
            then.append(("wait", wait))
            elapsed = ticks
        if wait > 0 or current is None:
            count += 1
            current = f"{prefix}_{count}"
            then.append(("read", current))
        expects += [(current, cell, text) for cell, text in asked]
    return count


def _jeb_steps(machine, measures, then, expects, same) -> None:
    """The Jeb door's steps: its near button pressed and the door read shut
    once the press and its ``shut`` are both past -- every doorway cell the
    leaf and every piston extended -- then its far button pressed and the
    door read open once the press, its ``opened`` and its ``home`` are
    past -- every doorway cell air, every home the leaf, and its box as at
    ``first``."""
    rule, placed = machine["rule"], machine["placed"]
    states = placed.world_cells()
    cells = machine["cells"]
    near, far = cells["buttons"]
    leaf = rule.leaf.name
    air = "minecraft:air"
    pistons = [(cell, _expected(states[cell], {"extended": "true"}))
               for cell in cells["pistons"]]
    count = 0
    for button, measure, asked in (
            (near, measures["shut"], [(cell, leaf) for cell in cells["doorway"]] + pistons),
            (far, max(measures["opened"], measures["home"]),
             [(cell, air) for cell in cells["doorway"]]
             + [(cell, leaf) for cell in cells["homes"]])):
        then.append(("press", button))
        count = _timed_reads("jeb", count, button_hold(states[button]),
                             [(measure, asked)], then, expects)
    same.append(("first", f"jeb_{count}", _box(*machine["box"])))


def _vault_steps(machine, measures, then, expects) -> None:
    """The vault door's steps: its lever used, the door read at its
    ``inner_shut`` -- the inner doorway the leaf, the outer one still air
    -- at its ``outer_shut`` -- the outer doorway the leaf -- and at its
    ``closed``, every piston extended; then its lever used again and the
    door read at its ``outer_open`` -- the outer homes the leaf, the outer
    doorway air, the inner doorway still the leaf -- and at its
    ``inner_open`` -- the inner homes the leaf and the inner doorway air.
    Refused (``NBTError``) where the measures do not come in that order,
    which the reads' expectations would contradict."""
    if not (0 < measures["inner_shut"] < measures["outer_shut"] <= measures["closed"]
            and 0 < measures["outer_open"] < measures["inner_open"]):
        raise NBTError(f"the vault door's measures are inner_shut, outer_shut and "
                       f"closed in that order, and outer_open before inner_open, and "
                       f"the vendored record gives {measures}")
    rule, placed = machine["rule"], machine["placed"]
    states = placed.world_cells()
    cells = machine["cells"]
    leaf = rule.leaf.name
    air = "minecraft:air"
    homes = dict(zip(rule.HOMES, cells["homes"]))
    outer_homes = [cell for stroke, cell in homes.items() if stroke.startswith("outer")]
    inner_homes = [cell for stroke, cell in homes.items() if stroke.startswith("inner")]
    then.append(("use", cells["lever"]))
    count = _timed_reads("vault", 0, 0, [
        (measures["inner_shut"], [(cell, leaf) for cell in cells["inner"]]
         + [(cell, air) for cell in cells["outer"]]),
        (measures["outer_shut"], [(cell, leaf) for cell in cells["outer"]]),
        (measures["closed"], [(cell, _expected(states[cell], {"extended": "true"}))
                              for cell in cells["pistons"]])], then, expects)
    then.append(("use", cells["lever"]))
    _timed_reads("vault", count, 0, [
        (measures["outer_open"], [(cell, leaf) for cell in outer_homes]
         + [(cell, air) for cell in cells["outer"]]
         + [(cell, leaf) for cell in cells["inner"]]),
        (measures["inner_open"], [(cell, leaf) for cell in inner_homes]
         + [(cell, air) for cell in cells["inner"]])], then, expects)


def passages_steps(made, measures) -> tuple:
    """``(then, expects, same)`` of the passages' run, each machine of
    :data:`PASSAGES_AT` worked in turn, its reads prefixed by
    :data:`PASSAGES_PREFIXES`: the Jeb door pressed shut and open
    (:func:`_jeb_steps`, ``--then press``, its button held as long as it
    holds itself), the vault door used shut and open, read at each of its
    measures (:func:`_vault_steps`), the painting door left
    :data:`PASSAGES_PAINTING_WAIT` ticks and read with its box as at
    ``first``, paintings and all, and the book key's door and the lamp
    through their own scenarios (:func:`clock_steps`): the door's opening
    air 40 ticks on and its box as at ``first``, the lamp and its torch
    dark 30 ticks on and its box as at ``first``; then every box held to
    ``first`` at ``last`` -- the book key's reads showing only that the game
    keeps what was stored, as :func:`passages_command` says. Every wait of
    the two doors' is from its
    vendored measures (:func:`passages_measures`); a measure a press has
    already passed is read once the press is done. Refused (``NBTError``)
    as :func:`_vault_steps` and :func:`clock_steps` refuse."""
    then, expects, same = [], [], []
    for label, _ in PASSAGES_AT:
        machine = made[label]
        if label == "jeb door":
            _jeb_steps(machine, measures[label], then, expects, same)
        elif label == "vault door":
            _vault_steps(machine, measures[label], then, expects)
        elif label == "painting door":
            then += [("wait", PASSAGES_PAINTING_WAIT), ("read", "painting_1")]
            same.append(("first", "painting_1", _box(*machine["box"])))
        else:
            (scenario,) = machine["rule"].scenarios()
            steps = clock_steps(PASSAGES_PREFIXES[label], machine["placed"], scenario,
                                run="passages'")
            if steps[3]:
                raise NBTError(f"the {label} scenario {scenario.name} counts what a "
                               f"container holds, which the passages' run does not ask")
            then += steps[0]
            expects += steps[1]
            same += steps[2]
    same += [("first", "last", _box(*made[label]["box"])) for label, _ in PASSAGES_AT]
    return then, expects, same


def passages_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the passages' run over the world in
    ``directory`` (:func:`passages_world` gave ``made``;
    :func:`passages_measures` ``measures``): every machine's box; the steps
    of :func:`passages_steps` and their expectations and sameness; a wait
    of :data:`SEEDED_WAIT` and every box at ``last`` as at ``first``;
    vendored at :data:`PASSAGES_VENDOR`. Beside the verbs every seeded run
    uses it presses the Jeb door's buttons (``--then press``). What the run
    holds of the book key's lecterns and the painting door's paintings is
    what every seeded run holds of a box's block entities and entities:
    each as the world stores it at ``first`` and at ``last``.

    The book key's door's and the lamp's reads ask only that the game keeps
    them as stored: their scenarios' ``Wake`` is left out
    (:func:`clock_steps`), every comparator is written at the rule's own
    output, and no step here makes a comparator read a lectern again, so
    the lamp would read dark at the right page too. Its refusing a wrong
    page rests on ``fixtures/machines/bookkeys.json`` (``book_key_p6_k7``,
    whose scenario wakes it)."""
    then, expects, same = passages_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", PASSAGES_VENDOR]
    return _seeded_command(directory, [made[label]["box"] for label, _ in PASSAGES_AT],
                           *words)


#: Each machine the memories' world holds, in the order it is written and
#: worked, by label, with the floor block it stands on, unturned. Every one
#: floats over the 26.3 fixture's ground, whose top is y=65, so every cell of
#: a box the machine does not write is air: the RAM on a floor at y=72,
#: its box to y=76, and over it, on floors at y=82, the calculator and,
#: south of it, the latch row and the flip-flop. Each stands inside the
#: chunks the padded copy stores (:data:`MEMORIES_PADDING`) with a chunk
#: of them round it, since the writer reads the whole chunk beside a cell
#: it reads round; three cells of air or more lie between the boxes; and
#: the RAM and the calculator, which hold dust, stand at interior hash
#: classes -- the RAM's 8 and the calculator's 0 -- where their verdicts,
#: run at all 256, cover them. The flip-flop and the latch row hold
#: neither dust nor a piston, so their verdicts cover every site. Every box
#: lies in the region ``r.-1.0``, the one file a run seeds; the padding's
#: other regions are the made world's alone. So the chunk margin is the
#: writer's, not the run's: the RAM's box starts at z=0, the region's north
#: edge, and the run's test server generates the chunks north of it itself,
#: flat with no structures (``GameTestServer``: ``FLAT_ALL_DIMENSIONS``,
#: ``WorldOptions`` with structures off, javap 26.3), air at the RAM's rows
#: as the padding is -- which the game's run of the printed command shows.
MEMORIES_AT = (("flip-flop", (-478, 82, 24)),
               ("latch row", (-500, 82, 24)),
               ("ram", (-487, 72, 2)),
               ("calculator", (-496, 82, 2)))
#: The rule each label writes, by its catalog name, and which of its catalog
#: samples, by the attributes that tell them apart: the flip-flop with its
#: lamp and the latch row of three. The RAM and the calculator have one
#: each, on stone.
MEMORY_RULES = {"flip-flop": "TFlipFlop", "latch row": "MemoryArray", "ram": "Ram",
                "calculator": "Calculator"}
MEMORY_SAMPLES = {"flip-flop": (("lamp", True),),
                  "latch row": (("cell", "latch"), ("count", 3))}
#: The finished air chunks the memories' world is padded with round the
#: fixture's own: x -33..-28, z -1..3, so each machine has a stored chunk
#: round the chunks it stands in.
MEMORIES_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The prefix of the reads each machine's steps take, by label.
MEMORIES_PREFIXES = {"flip-flop": "flip", "latch row": "latch", "ram": "ram",
                     "calculator": "calc"}
#: The machines whose box the run reads whole only at ``first`` and
#: ``last`` (``--box-ends``), each read between at the box round its lamps
#: alone: the two large ones.
MEMORIES_ENDS = ("ram", "calculator")
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_passage_finding`): the flip-flop, the latch row and the RAM
#: each its nets, every one sourced by a button, and its buttons, which no
#: rest rule judges; the calculator, which the static checks judge whole,
#: nothing.
MEMORIES_LEFT = {"flip-flop": ("net", "button"), "latch row": ("net", "button"),
                 "ram": ("net", "button"), "calculator": ()}
#: The ticks after a press the flip-flop's and the latch row's lamps are
#: read: past the button's 20, as their scenarios read every cell but the
#: first (``MemoryArray.SETTLE``).
MEMORIES_PRESS_READ = MemoryArray.SETTLE
#: The two words the RAM's run stores, at addresses 0 and 3, each its
#: scenario's (``Ram.PATTERNS``), and the data its levers are moved to
#: before both are read back, which is neither.
MEMORIES_RAM_WORDS = {0: Ram.PATTERNS[0], 3: Ram.PATTERNS[3]}
MEMORIES_RAM_RECALL = RAM_RECALL_DATA
#: The sums the calculator's run sets, ``(a, b)`` in turn, a lever at a
#: time and read after each, then 0 + 0.
MEMORIES_SUMS = ((7, 9), (15, 15), (0, 0))
#: Where the memories' seeded run is vendored, from the repository's root.
MEMORIES_VENDOR = "fixtures/machines/seeded/memories.json"


def memory_rule(label: str):
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`MEMORY_RULES`), and its one catalog sample
    :data:`MEMORY_SAMPLES` picks. Refused (``NBTError``) where the catalog
    has another number of them."""
    entries = {entry.rule: entry for entry in catalog.RULES}
    entry = entries[MEMORY_RULES[label]]
    found = catalog.samples(entry)
    for attribute, value in MEMORY_SAMPLES.get(label, ()):
        found = [rule for rule in found if getattr(rule, attribute) == value]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {entry.rule} the "
                       f"memories' world could write as its {label}, and it writes one")
    return entry, found[0]


def _memory_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the memories' world its
    seeded run names, by role: the flip-flop's button, bulb and lamp; the
    latch row's set and reset buttons and lamps, cell by cell; the RAM's
    address levers ``a0`` and ``a1``, data levers ``d0`` to ``d3``, write
    button and lamps ``q0`` to ``q3``, each role in that order, bit ``i``
    at index ``i``; and the calculator's levers ``a0`` to ``a3`` and ``b0``
    to ``b3`` and its lamps ``s0`` to ``s3`` and ``c``, each lamp at the
    index of the power of two it shows. ``buttons`` names every button a
    machine has, which :func:`_passage_finding` reads. A role of several
    cells is a tuple."""
    if label == "flip-flop":
        local = {"buttons": (rule.BUTTON,), "bulb": rule.BULB, "lamp": rule.LAMP}
    elif label == "latch row":
        ports = dict(rule.buttons)
        count = rule.count
        local = {"buttons": tuple(cell for _, cell in rule.buttons),
                 "set": tuple(ports[f"set_{k}"] for k in range(count)),
                 "reset": tuple(ports[f"reset_{k}"] for k in range(count)),
                 "lamps": rule.lamps}
    elif label == "ram":
        local = {"buttons": (rule.PORTS["write"],),
                 "address": (rule.PORTS["a0"], rule.PORTS["a1"]),
                 "data": tuple(rule.PORTS[f"d{i}"] for i in range(rule.BITS)),
                 "lamps": tuple(rule.LAMPS[f"q{i}"] for i in range(rule.BITS))}
    else:
        local = {"a": tuple(rule.LEVERS[f"a{k}"] for k in range(rule.BITS)),
                 "b": tuple(rule.LEVERS[f"b{k}"] for k in range(rule.BITS)),
                 "lamps": tuple(rule.LAMPS[f"s{k}"] for k in range(rule.BITS))
                 + (rule.LAMPS["c"],)}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def _lamps_box(cells) -> tuple:
    """The smallest box holding every one of ``cells``."""
    return (tuple(min(cell[k] for cell in cells) for k in range(3)),
            tuple(max(cell[k] for cell in cells) for k in range(3)))


def memories_world(directory) -> dict:
    """The memories' world, made in ``directory``, which must not be there
    or must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`MEMORIES_PADDING`) and saved; then, loaded afresh,
    the flip-flop, a latch row of three, the RAM and the calculator --
    each its rule of :func:`memory_rule` -- written by ``Builder.machine``
    at the default ``proof=`` under its label on its floor block of
    :data:`MEMORIES_AT`, unturned, its walk left out (the walk to a button
    or a lever is the hand test's question); the session finished, and
    saved.

    Gives ``{label: machine}`` in :data:`MEMORIES_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, ``read`` the box the run reads at every read -- the
    whole box, or for each of :data:`MEMORIES_ENDS` the box round its
    lamps, its whole box then read only at ``first`` and ``last`` --
    ``cells`` the world cells its seeded run names
    (:func:`_memory_cells`), ``positional`` whether it holds dust or a
    piston, ``site`` its site's hash class, and ``unjudged`` what
    ``finish()`` left not judged of it, of the kinds :data:`MEMORIES_LEFT`
    names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    as :func:`passages_world` refuses: a site that is seamed, taken or not
    in air before any machine is written (:func:`_check_sites`); a machine
    written below ``run``, naming the family to vendor; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`MEMORIES_LEFT` names. A refusal leaves what was made before it
    in ``directory``, and no machine saved."""
    fault = _not_new(directory, "the memories' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*MEMORIES_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: memory_rule(label) for label, _ in MEMORIES_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in MEMORIES_AT],
                 "the memories' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in MEMORIES_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        if result.proof.level != "run":
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"memories' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        cells = _memory_cells(label, placed, rule)
        box = placed.box()
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": box,
                       "read": _lamps_box(cells["lamps"]) if label in MEMORIES_ENDS
                       else box,
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in MEMORIES_AT
                      if _passage_finding(line, made[label]) in MEMORIES_LEFT[label]),
                     None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a memories' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def _lamp_text(machine, cell, lit: bool) -> str:
    """The ``--expect`` text of the lamp ``machine`` writes at ``cell``,
    lit or dark."""
    state = machine["placed"].world_cells()[cell]
    return _expected(state, {"lit": "true" if lit else "false"})


def _flip_flop_steps(machine, then, expects, same) -> None:
    """The flip-flop's steps: its button pressed and, once
    :data:`MEMORIES_PRESS_READ` ticks are past the press, its bulb read
    ``lit=true, powered=false`` and its lamp lit; pressed again and read
    as many ticks on, its bulb ``lit=false, powered=false`` and its lamp
    dark, and its box as at ``first``."""
    states = machine["placed"].world_cells()
    cells = machine["cells"]
    (button,) = cells["buttons"]
    bulb = states[cells["bulb"]]
    count = 0
    for lit in (True, False):
        then.append(("press", button))
        word = "true" if lit else "false"
        count = _timed_reads("flip", count, button_hold(states[button]), [
            (MEMORIES_PRESS_READ,
             [(cells["bulb"], _expected(bulb, {"lit": word, "powered": "false"})),
              (cells["lamp"], _lamp_text(machine, cells["lamp"], lit))])],
            then, expects)
    same.append(("first", f"flip_{count}", _box(*machine["box"])))


def _latch_steps(machine, then, expects, same) -> None:
    """The latch row's steps: each cell's set button pressed in turn and,
    once :data:`MEMORIES_PRESS_READ` ticks are past the press, every lamp
    read -- that cell's and those before it lit, those after it dark; then
    each cell's reset button pressed in turn and every lamp read as many
    ticks on -- that cell's and those before it dark, those after it lit;
    and its box as at ``first``."""
    states = machine["placed"].world_cells()
    cells = machine["cells"]
    lamps = cells["lamps"]
    count = 0
    for role, lit_before in (("set", True), ("reset", False)):
        for k, button in enumerate(cells[role]):
            then.append(("press", button))
            asked = [(lamp, _lamp_text(machine, lamp, lit_before if j <= k
                                       else not lit_before))
                     for j, lamp in enumerate(lamps)]
            count = _timed_reads("latch", count, button_hold(states[button]),
                                 [(MEMORIES_PRESS_READ, asked)], then, expects)
    same.append(("first", f"latch_{count}", _box(*machine["box"])))


def _ram_steps(machine, then, expects) -> None:
    """The RAM's steps, as its scenario ``store`` works it, every lever
    used and then ``Ram.SETTLE`` ticks waited, every press read
    ``Ram.WRITE`` ticks on: each word of :data:`MEMORIES_RAM_WORDS` written
    -- its address set, a1 then a0, its data set, the lamps read showing
    what the address held before, since data with no write stores nothing,
    the button pressed and the lamps read showing the word; then the data
    levers moved to :data:`MEMORIES_RAM_RECALL` and the word at address 3
    read back, and the address moved to 0 and its word read back; then 0
    written at 0 and at 3, as the scenario ends, and the address returned
    to 0, every lamp dark, so its box at ``last`` is as at ``first``."""
    rule = machine["rule"]
    states = machine["placed"].world_cells()
    cells = machine["cells"]
    (button,) = cells["buttons"]
    hold = button_hold(states[button])
    held = [0] * rule.WORDS
    now = {"addr": 0, "data": 0, "count": 0}

    def read(value):
        now["count"] += 1
        name = f"ram_{now['count']}"
        then.append(("read", name))
        expects.extend((name, lamp, _lamp_text(machine, lamp, bool(value >> i & 1)))
                       for i, lamp in enumerate(cells["lamps"]))

    def address(to):
        for bit in (1, 0):
            if (now["addr"] ^ to) >> bit & 1:
                then.extend([("use", cells["address"][bit]), ("wait", rule.SETTLE)])
        now["addr"] = to

    def data(value):
        changed = [i for i in reversed(range(rule.BITS)) if (now["data"] ^ value) >> i & 1]
        then.extend(("use", cells["data"][i]) for i in changed)
        if changed:
            then.append(("wait", rule.SETTLE))
        now["data"] = value

    def write(to, value):
        address(to)
        data(value)
        read(held[to])
        then.append(("press", button))
        if rule.WRITE > hold:
            then.append(("wait", rule.WRITE - hold))
        read(value)
        held[to] = value

    for to, value in MEMORIES_RAM_WORDS.items():
        write(to, value)
    data(MEMORIES_RAM_RECALL)
    read(held[now["addr"]])
    address(0)
    read(held[0])
    for to in (0, 3):
        write(to, 0)
    address(0)
    data(0)
    read(held[0])


def _calculator_steps(machine, then, expects) -> None:
    """The calculator's steps, as its scenario ``sums`` works it, one lever
    at a time: for each sum of :data:`MEMORIES_SUMS` in turn, each lever
    that changes used, ``a0`` to ``a3`` then ``b0`` to ``b3``, then
    ``Calculator.SETTLE`` ticks waited and its five lamps read as the
    levers then stand say (``adders.shown``) -- never two levers inside
    one ``SETTLE``, which keeps every torch far under its burnout -- the
    last at 0 + 0, every lamp dark."""
    rule = machine["rule"]
    cells = machine["cells"]
    levers = cells["a"] + cells["b"]
    names = [f"s{k}" for k in range(rule.BITS)] + ["c"]
    word = 0
    count = 0
    for a, b in MEMORIES_SUMS:
        after = a | b << rule.BITS
        for k, lever in enumerate(levers):
            if not (word ^ after) >> k & 1:
                continue
            word ^= 1 << k
            count += 1
            then.extend([("use", lever), ("wait", rule.SETTLE),
                         ("read", f"calc_{count}")])
            lit = calculator_shown(word & (1 << rule.BITS) - 1, word >> rule.BITS)
            expects.extend((f"calc_{count}", lamp, _lamp_text(machine, lamp, lit[name]))
                           for name, lamp in zip(names, cells["lamps"]))


def memories_steps(made) -> tuple:
    """``(then, expects, same)`` of the memories' run, each machine of
    :data:`MEMORIES_AT` worked in turn, its reads prefixed by
    :data:`MEMORIES_PREFIXES`: the flip-flop pressed twice
    (:func:`_flip_flop_steps`, ``--then press``, its button held as long as
    it holds itself), the latch row set and reset cell by cell
    (:func:`_latch_steps`), the RAM written at addresses 0 and 3, read back
    at both and cleared (:func:`_ram_steps`), and the calculator set to
    each sum of :data:`MEMORIES_SUMS` (:func:`_calculator_steps`); then
    every box held to ``first`` at ``last``, the RAM's and the
    calculator's whole. Every read of the RAM and the calculator between
    asks their lamps alone, which lie in the box :func:`memories_world`
    names ``read``; their whole boxes are read only at ``first`` and
    ``last``."""
    then, expects, same = [], [], []
    for label, _ in MEMORIES_AT:
        machine = made[label]
        if label == "flip-flop":
            _flip_flop_steps(machine, then, expects, same)
        elif label == "latch row":
            _latch_steps(machine, then, expects, same)
        elif label == "ram":
            _ram_steps(machine, then, expects)
        else:
            _calculator_steps(machine, then, expects)
    boxes, ends = memories_boxes(made)
    same += [("first", "last", box) for box in boxes + ends]
    return then, expects, same


def memories_boxes(made) -> tuple:
    """``(boxes, ends)`` of the memories' run: the box each machine of
    :data:`MEMORIES_AT` is read at at every read, in order, and the whole
    boxes of :data:`MEMORIES_ENDS`, read only at ``first`` and ``last``
    (``--box-ends``)."""
    return ([made[label]["read"] for label, _ in MEMORIES_AT],
            [made[label]["box"] for label, _ in MEMORIES_AT if label in MEMORIES_ENDS])


def memories_command(directory, made) -> str:
    """The ``--seeded`` command of the memories' run over the world in
    ``directory`` (:func:`memories_world` gave ``made``): the box each
    machine is read at at every read, and the RAM's and the calculator's
    whole boxes read only at ``first`` and ``last`` (``--box-ends``); the
    steps of :func:`memories_steps` and their expectations and sameness; a
    wait of :data:`SEEDED_WAIT` and every box at ``last`` as at ``first``;
    vendored at :data:`MEMORIES_VENDOR`. Beside the verbs every seeded run
    uses it presses the flip-flop's, the latch row's and the RAM's buttons
    (``--then press``). Every wait is the rule's own figure, none a
    vendored measure: no scenario of these four records one."""
    then, expects, same = memories_steps(made)
    boxes, ends = memories_boxes(made)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", MEMORIES_VENDOR]
    return _seeded_command(directory, boxes, *words, ends=ends)


# --------------------------------------------------------------------------
# The lifts' world: two piston elevators and the 4x4 piston door as the
# writer writes them through a worksite's builder, worked in place
# --------------------------------------------------------------------------

#: Each machine the lifts' world holds, in the order it is written and
#: worked, by the label it is written under (``Builder.machine(name=)``),
#: with the floor block it stands on, unturned. The two lifts are one rule
#: whose circuits share a name, so each is written under a label of its
#: own, which ``finish()`` names it by. Every one floats in air over the
#: padding north of the 26.4.1 fixture's ground (:data:`LIFTS_PADDING`): each
#: box lies at z 19 to 25, in chunks the fixture does not hold, at y 67 or
#: more; each stands 16 blocks or more inside the chunks the copy stores,
#: since the writer reads that far round a machine whose lever or button a
#: calibrated sculk sensor could hear; each inside one chunk; three cells
#: of air or more lie between the boxes; and each, holding pistons, stands
#: at an interior hash class -- the lift of rise 3's 7, the lift of rise
#: 8's 3 and the door's 6 -- where its verdicts, run at all 256, cover it,
#: the lift of rise 8 by its tiling's. Every box lies in the region
#: ``r.-1.0``, the one file a run seeds.
LIFTS_AT = (("lift of rise 3", (-500, 72, 20)),
            ("lift of rise 8", (-488, 72, 20)),
            ("4x4 door", (-472, 72, 22)))
#: The rule each label writes, by its catalog name, and the rise of each
#: lift: the lift of rise 3 the catalog's sample, the longest rise the game
#: ran, and the lift of rise 8 the same rule in that sample's casing and
#: deck at a rise the game did not run, which the writer writes at
#: ``tiled``; the door its one sample, on stone.
LIFT_RULES = {"lift of rise 3": ("PistonElevator", 3),
              "lift of rise 8": ("PistonElevator", 8),
              "4x4 door": ("PistonDoor4", None)}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, and ``tiled`` for the lift of rise 8, whose tiling the
#: game ran at rises 1, 2 and 3 (``proven.TILINGS``). No record holds the
#: lift of rise 8, so its legs are read at its rule's ``arithmetic()``
#: (:func:`lifts_measures`), not at a vendored measure: the seeded run is
#: what holds that arithmetic in the game at rise 8.
LIFTS_LEVELS = {"lift of rise 3": "run", "lift of rise 8": "tiled", "4x4 door": "run"}
#: The prefix of the reads each machine's steps take, by label.
LIFTS_PREFIXES = {"lift of rise 3": "lift3", "lift of rise 8": "lift8",
                  "4x4 door": "door"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_passage_finding`): each lift its four buttons, which no rest
#: rule judges, and its saying it declares no net, an observer's pulse
#: carrying its signal; the door its net and the pistons that declare no
#: stroke or move through one cell.
LIFTS_LEFT = {"lift of rise 3": ("button", "nets"), "lift of rise 8": ("button", "nets"),
              "4x4 door": ("net", "piston")}
#: The finished air chunks the lifts' world is padded with round the
#: fixture's own: as the memories' world's, so each box stands 16 blocks or
#: more inside them. Its chunks lie in the regions ``r.-2.-1``, ``r.-2.0``,
#: ``r.-1.-1`` and ``r.-1.0``; the worksite is opened over all of it.
LIFTS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The worksite the lifts' world is written under. A lift is destructive
#: -- it declares flights -- and the writer refuses a destructive circuit
#: from a Builder no worksite made; its snapshot sits under
#: ``worksites/``, which a seeded run does not seed (:func:`seed_files`
#: names region, entity and POI files alone).
LIFTS_WORKSITE = "seeded-lifts"
#: Why the lifts' world holds no piston bolt, though the group built one:
#: the bolt sends its chest minecart from the cell it stands in to the far
#: end of its track and its hopper takes the cart's item, and every seeded
#: run holds each entity a box stores to its cell and its contents at
#: ``first`` and at ``last`` (:func:`seeded_faults`), which a cart that has
#: moved and been emptied fails however the run goes. The bolt's run is
#: ``fixtures/machines/bolts.json``'s.
LIFTS_NO_BOLT = ("the piston bolt is not seeded: its cart leaves the cell it "
                 "stands in and gives up its item, and a seeded run holds every "
                 "entity a box stores to its cell and its contents at first and "
                 "at last")
#: Where the lifts' seeded run is vendored, from the repository's root.
LIFTS_VENDOR = "fixtures/machines/seeded/lifts.json"


def lift_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`LIFT_RULES`), and the rule -- for the door its one catalog
    sample, for a lift the catalog's sample of rise 3 at the rise
    :data:`LIFT_RULES` names, in that sample's casing and deck. Refused
    (``NBTError``): an entry with no such sample, or more than one."""
    rule_name, rise = LIFT_RULES[label]
    entry = next(entry for entry in catalog.RULES if entry.rule == rule_name)
    found = catalog.samples(entry)
    if rise is not None:
        found = [rule for rule in found if rule.rise == 3]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {rule_name} the "
                       f"lifts' world could write as its {label}, and it writes one")
    (rule,) = found
    if rise is not None and rise != rule.rise:
        rule = type(rule)(rise, casing=rule.casing, deck=rule.deck)
    return entry, rule


def _lift_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the lifts' world its seeded
    run names, by role: a lift's four ``buttons`` -- ``go_low``,
    ``call_low``, ``go_high`` and ``call_high``, in that order -- and its
    engine's eight cells and its deck at rest (``rest``) and at the upper
    floor (``top``), the deck last; the door's ``lever``, its sixteen
    doorway cells, its sixteen pistons and its twelve leaves' homes, in the
    rule's order. ``buttons`` names every button a machine has, which
    :func:`_passage_finding` reads. A role of several cells is a tuple."""
    if LIFT_RULES[label][0] == "PistonElevator":
        local = {"buttons": (rule.GO_LOW, rule.CALL_LOW, rule.go_high(),
                             rule.call_high()),
                 "rest": rule.engine(0) + (rule.deck_at(0),),
                 "top": rule.engine(rule.rise) + (rule.deck_at(rule.rise),)}
    else:
        local = {"lever": rule.LEVER, "doorway": rule.DOORWAY,
                 "pistons": tuple(rule.PISTONS.values()),
                 "homes": tuple(rule.HOMES.values())}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def lifts_world(directory) -> dict:
    """The lifts' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`LIFTS_PADDING`) and saved; then a worksite,
    :data:`LIFTS_WORKSITE`, opened over the padding, and through its
    ``site.builder()`` the piston elevator of rise 3, the one of rise 8 and
    the 4x4 piston door -- each its rule of :func:`lift_rule` -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`LIFTS_AT`, unturned, under its label (``name=``), each lift
    with ``allow_destruction=True``, since a lift declares flights and the
    writer refuses one without it or from a Builder no worksite made; its
    walk left out (the walk to a button, onto the deck and through the
    door is the hand test's question, and the upper floor's buttons have no
    stand); the session finished, saved, and the worksite accepted. The
    worksite's snapshot stays under ``worksites/``, which the seeded run
    does not seed. No piston bolt (:data:`LIFTS_NO_BOLT`).

    Gives ``{label: machine}`` in :data:`LIFTS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, ``cells`` the world cells its seeded run
    names (:func:`_lift_cells`), ``positional`` whether it holds dust or a
    piston, ``site`` its site's hash class, and ``unjudged`` what
    ``finish()`` left not judged of it, each finding in words, of the kinds
    :data:`LIFTS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and as the worksite's
    ``open`` refuses; and, as an ``NBTError``, before any machine is
    written: one holding dust or a piston at a seamed site, naming the
    shifts onto an interior one, and one whose box overlaps another's,
    reaches a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`LIFTS_LEVELS` names, naming the family to vendor, since the run
    that works it in place asks the game of what the game ran -- the lift
    of rise 8 of its tiling; and anything ``finish()`` found but what it
    leaves not judged of a kind :data:`LIFTS_LEFT` names: a block the game
    will not keep, a machine fault, one not at rest -- a lift away from its
    lower floor among them -- and any other finding not judged. A refusal
    leaves what was made before it in ``directory`` -- the padded world,
    and the worksite's snapshot once it is opened -- no machine saved, and
    the worksite not accepted."""
    fault = _not_new(directory, "the lifts' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*LIFTS_PADDING, dimension=OVERWORLD)
    save.save()
    (x0, _, z0), (x1, _, z1) = LIFTS_PADDING
    worksite = Worksite.open(directory, (x0, z0), (x1, z1), name=LIFTS_WORKSITE,
                             dimension=OVERWORLD)
    save = worksite.save
    rules = {label: lift_rule(label) for label, _ in LIFTS_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in LIFTS_AT],
                 "the lifts' world")
    b = worksite.builder()
    made = {}
    for label, at in LIFTS_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label,
                           allow_destruction=placed.destructive)
        wanted = LIFTS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"lifts' seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _lift_cells(label, placed, rule),
                       "positional": positional, "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in LIFTS_AT
                      if _passage_finding(line, made[label]) in LIFTS_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a lifts' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    worksite.accept()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def lifts_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the lifts' world
    (:func:`lifts_world` gave ``made``) the ticks its steps wait by: for
    the lift of rise 3 and the door, what the vendored record of its
    layout, at the turn and hand it stands at, measured of its own scenario
    -- each leg of the lift's ``trip``, its rule's ``arithmetic()``, and
    the door's ``closed`` and ``opened``; for the lift of rise 8, written
    at ``tiled``, which no record holds, its rule's own ``arithmetic()``,
    the figures the game's records of its tiling at rises 1, 2 and 3 each
    met to the tick. Refused (``NBTError``) as :func:`machine_measures`
    refuses, a family not vendored among it."""
    found = {}
    for label, _ in LIFTS_AT:
        machine = made[label]
        rule = machine["rule"]
        (scenario,) = rule.scenarios()
        if LIFT_RULES[label][0] != "PistonElevator":
            wanted = _still_names(scenario)
        elif LIFTS_LEVELS[label] == "run":
            wanted = tuple(rule.arithmetic())
        else:
            found[label] = dict(rule.arithmetic())
            continue
        found[label] = _vendored_measures(label, machine["placed"], scenario,
                                          machine["family"], wanted)
    return found


def _lift_steps(machine, measures, prefix: str, then, expects, same) -> None:
    """A lift's steps: its rule's ``trip`` (:meth:`PistonElevator.
    scenarios`), each ``Press`` a ``--then press`` of the button's world
    cell, held as long as the button holds itself, and each leg read at
    its ``Still``'s measure of ``measures`` -- a read ``<prefix>_<k>``
    there, once the press is past, with the scenario's own expectations of
    the engine and the deck whole where the leg leaves them and air where
    they rested, and air too in each cell of the other floor's pose that
    they left; then ``Unchanged("rest", name="restored")``, its box at the
    last read as at ``first``. The item's steps -- its drop, the waits for
    it to settle and its readings -- are left out: no seeded verb drops an
    item, and the rider's ride is the vendored records' (``lifts.json``).
    Refused (``NBTError``): the lift turned or mirrored, a ``Still``
    ``measures`` does not name, an expectation that waits or names no
    block, an ``Unchanged`` of no snapshot the run takes, and any other
    step."""
    rule, placed = machine["rule"], machine["placed"]
    frame = placed.frame
    if (frame.facing, frame.mirrored) != ("south", False):
        raise NBTError(f"a lift's steps are its scenario's, in the cells of the "
                       f"unturned lift: {placed.name!r} stands "
                       f"{_frame_words(frame.facing, frame.mirrored)}")
    (scenario,) = rule.scenarios()
    states = placed.world_cells()
    rest = tuple(machine["cells"]["rest"])
    top = tuple(machine["cells"]["top"])
    air = "minecraft:air"
    legs = []
    for step in scenario.steps:
        if isinstance(step, Press):
            legs.append(["press", placed.world_cell(step.at), None, []])
        elif isinstance(step, Still):
            if step.name not in measures:
                raise NBTError(f"the {prefix} scenario {scenario.name}'s still "
                               f"{step.name!r} is no measure the run waits by: it "
                               f"has {', '.join(sorted(measures))}")
            if not legs or legs[-1][0] != "press" or legs[-1][2] is not None:
                raise NBTError(f"the {prefix} scenario {scenario.name}'s still "
                               f"{step.name!r} follows no press")
            legs[-1][2] = measures[step.name]
        elif isinstance(step, Expect):
            if not legs or legs[-1][2] is None:
                continue
            if step.within or not step.block:
                raise NBTError(f"the {prefix} scenario {scenario.name} expects "
                               f"{step.at} by tick {step.within} or of no block, and "
                               f"a seeded read is taken at one tick of a named block")
            cell = placed.world_cell(step.at)
            legs[-1][3].append((cell, _expected(BlockState.parse(step.block),
                                                dict(step.props or {}))))
        elif isinstance(step, Unchanged):
            if step.since != "rest":
                raise NBTError(f"the {prefix} scenario {scenario.name} holds its box "
                               f"to the snapshot {step.since!r}, and the run holds it "
                               f"only to first")
            if legs:
                legs.append(["restored", None, None, []])
        elif not isinstance(step, (Snapshot, Wake, Drop, Wait, Lying)):
            raise NBTError(f"the {prefix} scenario {scenario.name} takes a "
                           f"{type(step).__name__} step, which the lifts' seeded run "
                           f"does not take")
    count = 0
    for kind, cell, measure, asked in legs:
        if kind == "restored":
            same.append(("first", f"{prefix}_{count}", _box(*machine["box"])))
            continue
        if measure is None:
            raise NBTError(f"the {prefix} scenario {scenario.name} presses {cell} and "
                           f"waits for no still after it")
        named = {at for at, _ in asked}
        low = set(rest) <= named
        left = [at for at in (top if low else rest) if at not in named
                and at not in (rest if low else top)]
        asked = asked + [(at, air) for at in left]
        then.append(("press", cell))
        count = _timed_reads(prefix, count, button_hold(states[cell]),
                             [(measure, asked)], then, expects)


def lifts_steps(made, measures) -> tuple:
    """``(then, expects, same)`` of the lifts' run, each machine of
    :data:`LIFTS_AT` worked in turn, its reads prefixed by
    :data:`LIFTS_PREFIXES`: each lift through its rule's ``trip``
    (:func:`_lift_steps`), every button pressed by ``--then press`` and
    each leg read at its measure (:func:`lifts_measures`); the door through
    its own scenario (:func:`clock_steps`), its lever used and the door
    read at its vendored ``closed``, used again and read at its
    ``opened``, its box as at ``first`` -- every cell the scenario asks
    after ``closed`` naming its block, so no pose of the shut door is
    handed in (``PistonDoor4.shut``, which the lifts' tests hold those
    blocks to); then every box held to ``first`` at ``last``. Refused
    (``NBTError``) as :func:`_lift_steps` and :func:`clock_steps`
    refuse."""
    then, expects, same = [], [], []
    for label, _ in LIFTS_AT:
        machine = made[label]
        rule, placed = machine["rule"], machine["placed"]
        if LIFT_RULES[label][0] == "PistonElevator":
            _lift_steps(machine, measures[label], LIFTS_PREFIXES[label], then, expects,
                        same)
            continue
        (scenario,) = rule.scenarios()
        steps = clock_steps(LIFTS_PREFIXES[label], placed, scenario,
                            measures=measures.get(label), run="lifts'")
        if steps[3]:
            raise NBTError(f"the {label} scenario {scenario.name} counts what a "
                           f"container holds, which the lifts' run does not ask")
        then += steps[0]
        expects += steps[1]
        same += steps[2]
    same += [("first", "last", _box(*made[label]["box"])) for label, _ in LIFTS_AT]
    return then, expects, same


def lifts_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the lifts' run over the world in
    ``directory`` (:func:`lifts_world` gave ``made``;
    :func:`lifts_measures` ``measures``): every machine's box; the steps of
    :func:`lifts_steps` -- each lift sent up by ``go_low``, down by
    ``go_high``, called where it stands by ``call_low``, up again, called
    where it stands by ``call_high``, called down by ``call_low``, up by
    ``call_high`` and down by ``call_low``, every button pressed by
    ``--then press`` and the engine and deck read whole at the floor each
    leg leaves them at, at its measure, and each box at the end as at
    ``first``; the door shut and opened by its lever and read at its
    ``closed`` and ``opened`` -- with their expectations; a wait of
    :data:`SEEDED_WAIT` and every box at ``last`` as at ``first``; vendored
    at :data:`LIFTS_VENDOR`. Beside the verbs every seeded run uses it
    presses the lifts' buttons (``--then press``): each button powers the
    block it hangs on and no observer watches one, so a press's stand-in
    lever is exact for them (:func:`press_steps`)."""
    then, expects, same = lifts_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", LIFTS_VENDOR]
    return _seeded_command(directory, [made[label]["box"] for label, _ in LIFTS_AT],
                           *words)


# --------------------------------------------------------------------------
# The shows' world: the note sequencer, the firework show and the bamboo
# farm as the writer writes them, played, fired and grown in place
# --------------------------------------------------------------------------

#: Each machine the shows' world holds, in the order it is written and
#: worked, by the label it is written under (``Builder.machine(name=)``),
#: with the floor block it stands on, unturned -- for the farm, which writes
#: nothing at ``up=-1``, the block under column 0's east hopper. Every one
#: floats in air over the padding south of the 26.4.1 fixture's ground
#: (:data:`SHOWS_PADDING`): each box lies at z 19 to 35, in chunks the
#: fixture does not hold, at y 71 or more; each stands 16 blocks or more
#: inside the chunks the copy stores, since the writer reads that far round
#: a machine whose lever a calibrated sculk sensor could hear; three cells
#: of air or more lie between the boxes, and nothing stands over the show,
#: whose rockets fly straight up and burst 10 to 26 blocks over it, the
#: sequencer 9 cells north of it and the farm 8 cells west of the
#: sequencer. The sequencer and the show hold neither dust nor a piston, so
#: their verdicts cover every site; the farm holds both and stands at an
#: interior hash class, 7, where its verdicts, run at all 256, cover it.
#: Every box lies in the region ``r.-1.0``, the one file a run seeds.
SHOWS_AT = (("note sequencer", (-490, 72, 22)),
            ("firework show", (-490, 72, 34)),
            ("bamboo farm", (-500, 71, 22)))
#: The rule each label writes, by its catalog name, and for the farm the
#: count of its catalog sample: the sequencer's and the show's one sample
#: each, the rule's ``SAMPLE``, and the farm of three units.
SHOW_RULES = {"note sequencer": ("NoteSequencer", None),
              "firework show": ("FireworkShow", None),
              "bamboo farm": ("BambooFarm", 3)}
#: The prefix of the reads each machine's steps take, by label.
SHOWS_PREFIXES = {"note sequencer": "notes", "firework show": "show",
                  "bamboo farm": "farm"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_passage_finding`): the sequencer and the show nothing, every
#: cell of each a family the static model judges and every sink reached;
#: the farm its net, which from 2 units holds another piston of the
#: machine's, so the seeded run asks it of the game.
SHOWS_LEFT = {"note sequencer": (), "firework show": (), "bamboo farm": ("net",)}
#: The finished air chunks the shows' world is padded with round the
#: fixture's own: as the lifts' world's, so each box stands 16 blocks or
#: more inside them.
SHOWS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: How often the seeded run pulls the show's lever, as its scenario does:
#: every dispenser is read two rockets down at ``last``.
SHOWS_PULLS = 2
#: How many harvests the seeded run grows and cuts of the farm: the first
#: two of its scenario's three, three pieces in the chest after the first
#: and six after the second.
SHOWS_ROUNDS = 2
#: Where the shows' seeded run is vendored, from the repository's root.
SHOWS_VENDOR = "fixtures/machines/seeded/shows.json"


def show_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`SHOW_RULES`), and its catalog sample -- for the farm the one of
    the count :data:`SHOW_RULES` names. Refused (``NBTError``): an entry
    with no such sample, or more than one."""
    rule_name, count = SHOW_RULES[label]
    entry = next(entry for entry in catalog.RULES if entry.rule == rule_name)
    found = catalog.samples(entry)
    if count is not None:
        found = [rule for rule in found if rule.count == count]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {rule_name} the "
                       f"shows' world could write as its {label}, and it writes one")
    return entry, found[0]


def _show_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the shows' world its seeded
    run names, by role: the sequencer's ``lever`` and its ``notes``, every
    note block, beat 0's first, each beat's in the line before the ones
    beside it; the show's ``lever`` and its ``dispensers`` in the same
    order; the farm's ``lever``, its ``bases``, ``cuts`` and ``pistons``,
    unit 0's first, its ``hoppers`` in the order an item passes them and
    its ``chest``. A role of several cells is a tuple."""
    rule_name = SHOW_RULES[label][0]
    if rule_name == "NoteSequencer":
        local = {"lever": rule.LEVER,
                 "notes": tuple(cell for cells in rule.notes for cell in cells)}
    elif rule_name == "FireworkShow":
        local = {"lever": rule.LEVER,
                 "dispensers": tuple(cell for cells in rule.dispensers for cell in cells)}
    else:
        local = {"lever": rule.lever, "bases": rule.bases, "cuts": rule.cuts,
                 "pistons": rule.pistons, "hoppers": rule.hoppers,
                 "chest": rule.chest}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def shows_world(directory) -> dict:
    """The shows' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`SHOWS_PADDING`) and saved; then, loaded afresh, the
    note sequencer's sample tune, the firework show's sample show and the
    bamboo farm of three units -- each its rule of :func:`show_rule` --
    written by ``Builder.machine`` at the default ``proof=`` on its floor
    block of :data:`SHOWS_AT`, unturned, under its label (``name=``), its
    walk left out (the walk to a lever, to the farm's lever on its roof
    among them, is the hand test's question); the session finished, and
    saved.

    Gives ``{label: machine}`` in :data:`SHOWS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, ``cells`` the world cells its seeded run
    names (:func:`_show_cells`), ``positional`` whether it holds dust or a
    piston, ``site`` its site's hash class, and ``unjudged`` what
    ``finish()`` left not judged of it, each finding in words, of the kinds
    :data:`SHOWS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    before any machine is written: one holding dust or a piston at a seamed
    site -- the farm's origin is checked with ``scenario.site_class`` --
    naming the shifts onto an interior one, and one whose box overlaps
    another's, reaches a chunk the copy does not store or holds anything
    but air there (:func:`_check_sites`); then a machine written at a level
    below ``run``, naming the family to vendor, since the run that works it
    in place asks the game of what the game ran; and anything ``finish()``
    found but what it leaves not judged of a kind :data:`SHOWS_LEFT` names:
    a block the game will not keep, a machine fault, one not at rest -- a
    farm found grown or cut among them -- and any other finding not judged.
    A refusal leaves what was made before it in ``directory``, and no
    machine saved."""
    fault = _not_new(directory, "the shows' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SHOWS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: show_rule(label) for label, _ in SHOWS_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in SHOWS_AT],
                 "the shows' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in SHOWS_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        if result.proof.level != "run":
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"shows' seeded run is asked only of a machine written at "
                           f"run: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _show_cells(label, placed, rule),
                       "positional": positional, "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in SHOWS_AT
                      if _passage_finding(line, made[label]) in SHOWS_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a shows' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def _show_wanted(label: str, rule) -> tuple:
    """The measures of its own scenario the run of ``label`` waits by: the
    sequencer's last beat's ``beat_<k>`` and ``off_<k>``; the show's last
    volley's ``shot_<k>`` and ``off_<k>`` at each of its
    :data:`SHOWS_PULLS` pulls (the second's with a ``2``); the farm's
    ``cut_<r>`` and ``back_<r>`` of each of its :data:`SHOWS_ROUNDS`
    harvests."""
    rule_name = SHOW_RULES[label][0]
    if rule_name == "NoteSequencer":
        last = len(rule.tune) - 1
        return (f"beat_{last}", f"off_{last}")
    if rule_name == "FireworkShow":
        last = len(rule.volleys) - 1
        marks = ["" if pull == 1 else str(pull) for pull in range(1, SHOWS_PULLS + 1)]
        return tuple(f"{word}{mark}_{last}" for mark in marks for word in ("shot", "off"))
    return tuple(f"{word}_{r}" for r in range(SHOWS_ROUNDS) for word in ("cut", "back"))


def shows_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the shows' world
    (:func:`shows_world` gave ``made``), what the vendored record of its
    layout, at the turn and hand it stands at, measured of its own scenario
    -- each of :func:`_show_wanted`. Refused (``NBTError``) as
    :func:`machine_measures` refuses, a family not vendored among it."""
    found = {}
    for label, _ in SHOWS_AT:
        machine = made[label]
        (scenario,) = machine["rule"].scenarios()
        found[label] = _vendored_measures(label, machine["placed"], scenario,
                                          machine["family"],
                                          _show_wanted(label, machine["rule"]))
    return found


def _unturned(label: str, placed) -> None:
    """Refuse (``NBTError``) ``placed`` turned or mirrored: a show's steps
    are read off its rule in the cells of the unturned machine."""
    frame = placed.frame
    if (frame.facing, frame.mirrored) != ("south", False):
        raise NBTError(f"the {label}'s steps are its rule's, in the cells of the "
                       f"unturned machine: {placed.name!r} stands "
                       f"{_frame_words(frame.facing, frame.mirrored)}")


def _hold_of(label: str, scenario) -> int:
    """The ticks of ``scenario``'s one ``Wait``, the hold between a pull
    and the push back. Refused (``NBTError``): none, or more than one
    length."""
    holds = {step.ticks for step in scenario.steps if isinstance(step, Wait)}
    if len(holds) != 1:
        raise NBTError(f"the {label} scenario {scenario.name} waits "
                       f"{sorted(holds) or 'never'} between a pull and the push back, "
                       f"and the shows' run holds its lever one length of ticks")
    (hold,) = holds
    return hold


def _sequencer_steps(machine, measures, then, expects, same) -> None:
    """The sequencer's steps: its lever used and the tune read at its last
    beat's ``beat_<k>``, every note block powered (each beat's held since
    its own tick, the lever still on); the scenario's hold; the lever used
    again and the line read at that beat's ``off_<k>``, every note block
    unpowered and its box as at ``first``."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], SHOWS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    (scenario,) = rule.scenarios()
    hold = _hold_of(label, scenario)
    states = placed.world_cells()
    lever, notes = machine["cells"]["lever"], machine["cells"]["notes"]
    on, off = _show_wanted(label, rule)
    then += [("use", lever), ("wait", measures[on]), ("read", f"{prefix}_1"),
             ("wait", hold), ("use", lever), ("wait", measures[off]),
             ("read", f"{prefix}_2")]
    for read, powered in ((f"{prefix}_1", "true"), (f"{prefix}_2", "false")):
        expects += [(read, cell, _expected(states[cell], {"powered": powered}))
                    for cell in notes]
    same.append(("first", f"{prefix}_2", _box(*machine["box"])))


def _show_steps(machine, measures, then, expects, counts, holds) -> None:
    """The show's steps, :data:`SHOWS_PULLS` times over: its lever used and
    the show read the scenario's hold after its last volley's shot
    (``shot_<k>``, then ``shot2_<k>``), every dispenser still triggered and
    holding one rocket fewer for each pull so far; the lever used again in
    that tick and the show read at that volley's ``off``, every dispenser
    no longer triggered. At ``last`` each dispenser holds its rockets less
    :data:`SHOWS_PULLS`, and nothing else. The lever is pushed back at the
    tick it would be were the show read at the shot; read there, the read
    would store the last volley's rockets a tick out of their dispensers,
    each with the level's random in its motion, life and UUID, where the
    hold later every rocket is above the box (one leaves at half a block a
    tick and speeds up), so no read of the show stores an entity. Refused
    (``NBTError``): a dispenser holding fewer rockets than the run fires
    from it."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], SHOWS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    (scenario,) = rule.scenarios()
    hold = _hold_of(label, scenario)
    states = placed.world_cells()
    lever, dispensers = machine["cells"]["lever"], machine["cells"]["dispensers"]
    loaded = [load.count for volley in rule.volleys for load in volley.loads]
    if min(loaded) < SHOWS_PULLS:
        raise NBTError(f"the {label} fires {SHOWS_PULLS} rockets from every dispenser, "
                       f"and one holds {min(loaded)}")
    wanted = iter(_show_wanted(label, rule))
    rocket = stock.ROCKET
    for pull in range(1, SHOWS_PULLS + 1):
        shot, off = next(wanted), next(wanted)
        fired, idle = f"{prefix}_{2 * pull - 1}", f"{prefix}_{2 * pull}"
        then += [("use", lever), ("wait", measures[shot] + hold), ("read", fired),
                 ("use", lever), ("wait", measures[off]), ("read", idle)]
        for read, triggered in ((fired, "true"), (idle, "false")):
            expects += [(read, cell, _expected(states[cell], {"triggered": triggered}))
                        for cell in dispensers]
        counts += [(fired, cell, rocket, count - pull)
                   for cell, count in zip(dispensers, loaded)]
    for cell, count in zip(dispensers, loaded):
        _uncounted(holds, cell, rocket, count - SHOWS_PULLS)
        _uncounted(holds, cell, None, count - SHOWS_PULLS)


def _farm_steps(machine, measures, then, expects, counts, holds) -> None:
    """The farm's steps, :data:`SHOWS_ROUNDS` harvests: its scenario's
    growth over every column's base and cut cell (``--then grow``) and the
    wait after it, the farm read with every cut cell bamboo; the lever used
    and the farm read at that harvest's ``cut_<r>``, every piston extended;
    the lever used again and the farm read at its ``back_<r>``, every cut
    cell air; then the farm read at the end of the scenario's window for
    the harvest's pieces (``chest_<r>``), counted from that read as the
    probe counts it, the chest holding ``count x (r + 1)`` bamboo and
    nothing else, every hopper empty. At ``last`` the chest holds the
    ``count x`` :data:`SHOWS_ROUNDS` pieces and nothing else, every hopper
    empty. The reads at ``cut_<r>`` and ``back_<r>`` store the harvest's
    pieces in the air on their way to the hoppers, each with the level's
    random in its position, motion and UUID, which no step judges and no
    other read can avoid, since each read is the tick a piston's travel
    ends; the read at the window's end stores none, every piece in the
    chest. Refused (``NBTError``): a scenario with no growth followed by a
    wait, or no ``chest_<r>`` count with a window, for a harvest the run
    reads."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], SHOWS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    (scenario,) = rule.scenarios()
    steps = scenario.steps
    grows = [index for index, step in enumerate(steps) if isinstance(step, Grow)]
    chests = {step.name: step for step in steps
              if isinstance(step, Holds) and step.within and step.name}
    if (len(grows) < SHOWS_ROUNDS
            or any(index + 1 >= len(steps) or not isinstance(steps[index + 1], Wait)
                   for index in grows[:SHOWS_ROUNDS])
            or any(f"chest_{r}" not in chests for r in range(SHOWS_ROUNDS))):
        raise NBTError(f"the {label} scenario {scenario.name} has no growth followed "
                       f"by a wait, or no chest count with a window, for each of the "
                       f"{SHOWS_ROUNDS} harvests the shows' run reads")
    states = placed.world_cells()
    cells = machine["cells"]
    lever, chest = cells["lever"], cells["chest"]
    bamboo = stock.BAMBOO
    count = 0
    for r in range(SHOWS_ROUNDS):
        grow, settle = steps[grows[r]], steps[grows[r] + 1]
        harvest = chests[f"chest_{r}"]
        reads = [f"{prefix}_{count + k}" for k in range(1, 5)]
        count += 4
        then += [("grow", (placed.world_cell(grow.low), placed.world_cell(grow.high),
                           grow.ticks, None)),
                 ("wait", settle.ticks), ("read", reads[0]),
                 ("use", lever), ("wait", measures[f"cut_{r}"]), ("read", reads[1]),
                 ("use", lever), ("wait", measures[f"back_{r}"]), ("read", reads[2]),
                 ("wait", harvest.within), ("read", reads[3])]
        expects += [(reads[0], cell, "minecraft:bamboo") for cell in cells["cuts"]]
        expects += [(reads[1], cell, _expected(states[cell], {"extended": "true"}))
                    for cell in cells["pistons"]]
        expects += [(reads[2], cell, "minecraft:air") for cell in cells["cuts"]]
        counts += [(reads[3], chest, bamboo, harvest.count),
                   (reads[3], chest, None, harvest.count)]
        counts += [(reads[3], cell, None, 0) for cell in cells["hoppers"]]
    last = chests[f"chest_{SHOWS_ROUNDS - 1}"].count
    _uncounted(holds, chest, bamboo, last)
    _uncounted(holds, chest, None, last)
    for cell in cells["hoppers"]:
        _uncounted(holds, cell, None, 0)


def shows_steps(made, measures) -> tuple:
    """``(then, expects, counts, holds, same)`` of the shows' run, each
    machine of :data:`SHOWS_AT` worked in turn, its reads prefixed by
    :data:`SHOWS_PREFIXES`, in the forms the bench's readers give
    (:func:`_then`, :func:`_expects` less the state's parse,
    :func:`_holds_at`, :func:`_holds`, :func:`_sames`): the sequencer
    played and silenced (:func:`_sequencer_steps`), the show pulled twice
    (:func:`_show_steps`) and the farm grown and cut twice
    (:func:`_farm_steps`), every wait for a measure the vendored record's
    (:func:`shows_measures`); then the sequencer's box at ``last`` as at
    ``first``. The show's and the farm's boxes are held to no read, since
    the show's dispensers are two rockets down and the farm's chest holds
    its harvest and its stalks have grown. Refused (``NBTError``) as each
    of the three refuses."""
    then, expects, counts, holds, same = [], [], [], [], []
    _sequencer_steps(made["note sequencer"], measures["note sequencer"], then, expects,
                     same)
    _show_steps(made["firework show"], measures["firework show"], then, expects, counts,
                holds)
    _farm_steps(made["bamboo farm"], measures["bamboo farm"], then, expects, counts,
                holds)
    same.append(("first", "last", _box(*made["note sequencer"]["box"])))
    return then, expects, counts, holds, same


def shows_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the shows' run over the world in
    ``directory`` (:func:`shows_world` gave ``made``;
    :func:`shows_measures` ``measures``): every machine's box; the steps of
    :func:`shows_steps` -- the sequencer's lever pulled and its last note
    read powered at its tick, then pushed back and every note read
    unpowered; the show's lever pulled twice, each dispenser read a rocket
    down at its last volley's shot each time; the farm grown by ``--then
    grow``, cut and read with three pieces in its chest, twice -- with
    their counts, expectations and sameness; a wait of
    :data:`SEEDED_WAIT`; vendored at :data:`SHOWS_VENDOR`. It takes no verb
    a seeded run did not take before."""
    then, expects, counts, holds, same = shows_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for cell, item, count in holds:
        words += ["--holds", *cell, "any" if item is None else item, count]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", SHOWS_VENDOR]
    return _seeded_command(directory, [made[label]["box"] for label, _ in SHOWS_AT],
                           *words)


# --------------------------------------------------------------------------
# The harvests' world: two dropper elevators and two piston harvesters as
# the writer writes them, fed, lifted and cut in place
# --------------------------------------------------------------------------

#: Each machine the harvests' world holds, in the order it is written and
#: worked, by the label it is written under (``Builder.machine(name=)``),
#: with the floor block it stands on, unturned -- for a row, which writes
#: nothing at ``up=-1``, the block under plant 0's soul sand. The two lifts
#: are one rule whose circuits share a name, and so are the two rows, so
#: each is written under a label of its own, which ``finish()`` names it
#: by. Every one floats in air over the padding south of the 26.4.1
#: fixture's ground (:data:`HARVESTS_PADDING`): each box lies at z 18 to
#: 42, in chunks the fixture does not hold, at y 72 or more; each stands 16
#: blocks or more inside the chunks the copy stores, since the writer reads
#: that far round a machine whose lever a calibrated sculk sensor could
#: hear; three cells of air or more lie between the boxes; and each, holding
#: dust and the rows pistons too, stands at an interior hash class -- the
#: lift of 2 units' 1, the lift of 5 units' 5, the row of 3 plants' 4 and
#: the row of 6 plants' 3 -- where its verdicts, run at all 256, cover it,
#: the lift of 5 and the row of 6 by their tilings'. Every box lies in the
#: region ``r.-1.0``, the one file a run seeds.
HARVESTS_AT = (("lift of 2", (-495, 72, 22)),
               ("lift of 5", (-475, 72, 22)),
               ("row of 3", (-500, 72, 36)),
               ("row of 6", (-485, 72, 36)))
#: The rule each label writes, by its catalog name, the count of the
#: catalog sample it is read off, and the count it is written at: the lift
#: of 2 units and the row of 3 plants are catalog samples the game ran, and
#: the lift of 5 and the row of 6 the same rules in those samples' casing
#: (and crop) at a count the game did not run, which the writer writes at
#: ``tiled``.
HARVEST_RULES = {"lift of 2": ("DropperElevator", 2, 2),
                 "lift of 5": ("DropperElevator", 2, 5),
                 "row of 3": ("PistonHarvester", 3, 3),
                 "row of 6": ("PistonHarvester", 3, 6)}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, ``tiled`` where it ran the tiling at 1, 2 and 3 units
#: (the lift, ``proven.TILINGS``) or at 1, 2, 3 and 14 plants (the row).
HARVESTS_LEVELS = {"lift of 2": "run", "lift of 5": "tiled", "row of 3": "run",
                   "row of 6": "tiled"}
#: The prefix of the reads each machine's steps take, by label.
HARVESTS_PREFIXES = {"lift of 2": "lift2", "lift of 5": "lift5", "row of 3": "row3",
                     "row of 6": "row6"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_passage_finding`): a lift's two nets, ``wave`` through the
#: clock's loop, a line a dropper, and ``lift`` through droppers, which the
#: static checks do not follow; a row's net, which from 2 plants holds
#: another piston of the machine's. The seeded run asks each of the game.
HARVESTS_LEFT = {"lift of 2": ("net",), "lift of 5": ("net",), "row of 3": ("net",),
                 "row of 6": ("net",)}
#: The finished air chunks the harvests' world is padded with round the
#: fixture's own: as the shows' world's, so each box stands 16 blocks or
#: more inside them.
HARVESTS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The delays of the clock a lift holds at its head, its rule's
#: ``RepeaterClock((1, 1))``: what :func:`_lift_clock_box` places to find
#: the clock's own cells, which the lift's tests hold to the lift's.
HARVESTS_CLOCK_DELAYS = (1, 1)
#: The ticks the seeded run's reads of a lift's chest stand from its rule's
#: ``arithmetic()``: the chest is read holding 15 at ``all + offset - 1``
#: and 16 at ``all + offset``, ticks after the pull. A seeded run counts its
#: ticks from its own ``--then use``, and the smelter's seeded reads once
#: came a tick apart from the bench's measures, so the development run of
#: the printed command (G-D2) is what fixes it; one offset for both lifts.
HARVESTS_OFFSET = 0
#: Where the harvests' seeded run is vendored, from the repository's root.
HARVESTS_VENDOR = "fixtures/machines/seeded/harvests.json"


def harvest_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`HARVEST_RULES`), and the rule -- the catalog's sample of the
    count :data:`HARVEST_RULES` reads it off, rebuilt at the count it is
    written at in that sample's casing (and, for a row, its crop). Refused
    (``NBTError``): a rule the catalog has no entry for, or an entry with
    no such sample, or more than one."""
    rule_name, sample, count = HARVEST_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"harvests' world writes as its {label}")
    found = [rule for rule in catalog.samples(entry) if rule.count == sample]
    if len(found) != 1:
        raise NBTError(f"the catalog has {len(found)} samples of {rule_name} the "
                       f"harvests' world could write as its {label}, and it writes one")
    (rule,) = found
    if count != rule.count:
        if isinstance(rule, PistonHarvester):
            rule = PistonHarvester(count, casing=rule.casing, crop=rule.crop)
        else:
            rule = DropperElevator(count, casing=rule.casing)
    return entry, rule


def _is_lift(label: str) -> bool:
    return HARVEST_RULES[label][0] == "DropperElevator"


def _lift_clock_box(rule, placed) -> tuple:
    """The box of a placed lift's clock: the smallest box holding the cells
    of ``RepeaterClock(HARVESTS_CLOCK_DELAYS)`` in the lift's casing, placed
    where the lift's head stands it -- its lamp the lift's lamp. Every cell
    of it is the lift's, and no other cell of the lift lies in the box
    (the harvests' tests hold both)."""
    clock = RepeaterClock(HARVESTS_CLOCK_DELAYS, casing=rule.casing)
    x, y, z = placed.world_cell(tuple(a - b for a, b in zip(rule.LAMP,
                                                            RepeaterClock.LAMP)))
    return clock.at(x, y - 1, z).box(volume=False)


def _harvest_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the harvests' world its seeded
    run names, by role: a lift's ``lever``, its ``bottom`` dropper, every
    dropper (``droppers``, the bottom one first) and its ``chest``; a row's
    ``lever``, its ``plants``, ``pistons`` and ``hoppers``, plant 0's first,
    and its ``chest``. A role of several cells is a tuple."""
    if _is_lift(label):
        local = {"lever": rule.LEVER, "bottom": rule.BOTTOM, "droppers": rule.droppers,
                 "chest": rule.chest}
    else:
        local = {"lever": rule.lever, "plants": rule.plants, "pistons": rule.pistons,
                 "hoppers": rule.hoppers, "chest": rule.chest}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def harvests_world(directory) -> dict:
    """The harvests' world, made in ``directory``, which must not be there
    or must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`HARVESTS_PADDING`) and saved; then, loaded afresh,
    the dropper elevator of 2 units and of 5 and the piston harvester of 3
    plants and of 6 -- each its rule of :func:`harvest_rule` -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`HARVESTS_AT`, unturned, under its label (``name=``), its walk
    left out (the walk to a lever, and into the pocket south of a lift's
    bottom dropper, is the hand test's question); the session finished, and
    saved.

    Gives ``{label: machine}`` in :data:`HARVESTS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, ``read`` the boxes the run reads at
    every read -- for a lift its clock's box (:func:`_lift_clock_box`) and
    its column's, the bottom dropper to the chest, its whole box then read
    only at ``first`` and ``last``; for a row its whole box -- ``cells``
    the world cells its seeded run names (:func:`_harvest_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`HARVESTS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    before any machine is written: one holding dust or a piston at a seamed
    site, naming the shifts onto an interior one, and one whose box
    overlaps another's, reaches a chunk the copy does not store or holds
    anything but air there (:func:`_check_sites`); then a machine written
    at another level than :data:`HARVESTS_LEVELS` names, naming the family
    to vendor, since the run that works it in place asks the game of what
    the game ran -- the lift of 5 and the row of 6 of their tilings; and
    anything ``finish()`` found but what it leaves not judged of a kind
    :data:`HARVESTS_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the harvests' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*HARVESTS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: harvest_rule(label) for label, _ in HARVESTS_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in HARVESTS_AT],
                 "the harvests' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in HARVESTS_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        wanted = HARVESTS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"harvests' seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        cells = _harvest_cells(label, placed, rule)
        box = placed.box()
        if _is_lift(label):
            read = (_lift_clock_box(rule, placed), (cells["bottom"], cells["chest"]))
        else:
            read = (box,)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": box, "read": read,
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in HARVESTS_AT
                      if _passage_finding(line, made[label]) in HARVESTS_LEFT[label]),
                     None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a harvests' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


#: The measures of its own scenario a row's run waits by: its ripe round's
#: cut and return, the third of its scenario's.
_ROW_MEASURES = ("cut_2", "back_2")


def harvests_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the harvests'
    world (:func:`harvests_world` gave ``made``) the ticks its steps wait
    by: for each lift its rule's own ``arithmetic()``, at 2 units the
    figures the vendored record of its layout measured to the tick and at
    5, which no record holds, the figures the records of its tiling met at
    1, 2 and 3; for the row of 3 plants what the vendored record of its
    layout, at the turn and hand it stands at, measured of the ripe round's
    stroke, ``cut_2`` and ``back_2``; for the row of 6, written at
    ``tiled``, its rule's own ``measures()`` of the same two. Refused
    (``NBTError``) as :func:`machine_measures` refuses, a family not
    vendored among it."""
    found = {}
    for label, _ in HARVESTS_AT:
        machine = made[label]
        rule = machine["rule"]
        if _is_lift(label):
            found[label] = dict(rule.arithmetic())
        elif HARVESTS_LEVELS[label] == "tiled":
            (scenario,) = rule.scenarios()
            own = rule.measures()[scenario.name]
            found[label] = {measure: own[measure] for measure in _ROW_MEASURES}
        else:
            (scenario,) = rule.scenarios()
            found[label] = _vendored_measures(label, machine["placed"], scenario,
                                              machine["family"], _ROW_MEASURES)
    return found


def _lift_harvest_steps(machine, measures, puts, then, expects, counts, holds,
                        same) -> None:
    """A lift's steps, from its scenario ``lift``: its stack put in the
    bottom dropper (``--put``, the scenario's own item and count); the
    lever used and the chest read a tick before the arithmetic's ``all``
    and at it, each moved by :data:`HARVESTS_OFFSET` -- holding one fewer
    than the stack, then the stack, of the item and of any; the lever used
    again and, once the scenario's ``stopped`` window is past (by when the
    clock rests in whatever phase it was stopped), every dropper read
    untriggered and empty and the clock's box as at ``first``. At
    ``last`` the chest holds the stack and every dropper nothing, and the
    clock's box is as at ``first``. Refused (``NBTError``): the lift turned
    or mirrored; a scenario with no one put, no ``all`` count of the whole
    stack or no ``stopped`` window; and a read that would come before the
    pull."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], HARVESTS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    scenario = next(scenario for scenario in rule.scenarios() if scenario.name == "lift")
    steps = scenario.steps
    fed = [step for step in steps if isinstance(step, Put)]
    every = [step for step in steps if isinstance(step, Holds) and step.name == "all"]
    stopped = [step for step in steps
               if isinstance(step, Still) and step.name == "stopped"]
    if (len(fed) != 1 or len(every) != 1 or len(stopped) != 1
            or every[0].count != fed[0].count or every[0].item != fed[0].item):
        raise NBTError(f"the {label} scenario {scenario.name} has no one put, no all "
                       f"count of the whole put or no stopped window for the harvests' "
                       f"run to ask")
    (put,), (window,) = fed, stopped
    item, count = put.item, put.count
    arrived = measures["all"] + HARVESTS_OFFSET
    if arrived - 1 < 1:
        raise NBTError(f"the {label}'s chest would be read {arrived - 1} ticks after "
                       f"the pull, and a read comes 1 tick after it or later")
    states = placed.world_cells()
    cells = machine["cells"]
    lever, chest, droppers = cells["lever"], cells["chest"], cells["droppers"]
    clock = machine["read"][0]
    puts.append((placed.world_cell(put.at), item, count, put.slot))
    before, at, still = (f"{prefix}_{k}" for k in (1, 2, 3))
    then += [("use", lever), ("wait", arrived - 1), ("read", before),
             ("wait", 1), ("read", at),
             ("use", lever), ("wait", window.timeout), ("read", still)]
    for read, held in ((before, count - 1), (at, count)):
        counts += [(read, chest, item, held), (read, chest, None, held)]
    counts += [(still, cell, None, 0) for cell in droppers]
    expects += [(still, cell, _expected(states[cell], {"triggered": "false"}))
                for cell in droppers]
    same += [("first", still, clock), ("first", "last", clock)]
    _uncounted(holds, chest, item, count)
    _uncounted(holds, chest, None, count)
    for cell in droppers:
        _uncounted(holds, cell, None, 0)


def _row_harvest_steps(machine, measures, then, expects, counts, ranges,
                       holds) -> None:
    """A row's steps, from its scenario ``harvest``'s ripe round, the row
    cut as written, ripe: the lever used and the row read at ``cut_2``,
    every piston extended; used again and read at ``back_2``, every plant
    cell air; then, once the scenario's wait before its ``ripe`` count is
    past, the chest read holding what one ripe harvest drops -- the
    scenario's range less its young rounds' exact count, ``2 n`` to ``4
    n`` wart, of the item and of any (``--holds-between``, the count being
    chance) -- and every hopper empty, as at ``last``. Nothing is
    replanted. Refused (``NBTError``): the row turned or mirrored, and a
    scenario with no ``counted`` count, no ``ripe`` range or no wait just
    before it."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], HARVESTS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    (scenario,) = rule.scenarios()
    steps = scenario.steps
    named = {step.name: index for index, step in enumerate(steps)
             if isinstance(step, Holds) and step.name}
    ripe = named.get("ripe")
    if ("counted" not in named or ripe is None or ripe == 0
            or not isinstance(steps[ripe - 1], Wait)
            or steps[ripe].at_least is None or steps[ripe].at_most is None):
        raise NBTError(f"the {label} scenario {scenario.name} has no counted count, no "
                       f"ripe range or no wait before it for the harvests' run to ask")
    young = steps[named["counted"]].count
    harvest, settle = steps[ripe], steps[ripe - 1]
    low, high = harvest.at_least - young, harvest.at_most - young
    states = placed.world_cells()
    cells = machine["cells"]
    lever, chest = cells["lever"], cells["chest"]
    out, back, counted = (f"{prefix}_{k}" for k in (1, 2, 3))
    then += [("use", lever), ("wait", measures["cut_2"]), ("read", out),
             ("use", lever), ("wait", measures["back_2"]), ("read", back),
             ("wait", settle.ticks), ("read", counted)]
    expects += [(out, cell, _expected(states[cell], {"extended": "true"}))
                for cell in cells["pistons"]]
    expects += [(back, cell, "minecraft:air") for cell in cells["plants"]]
    ranges += [(counted, chest, harvest.item, low, high),
               (counted, chest, None, low, high)]
    counts += [(counted, cell, None, 0) for cell in cells["hoppers"]]
    for cell in cells["hoppers"]:
        _uncounted(holds, cell, None, 0)


def harvests_steps(made, measures) -> tuple:
    """``(puts, then, expects, counts, ranges, holds, same)`` of the
    harvests' run, each machine of :data:`HARVESTS_AT` worked in turn, its
    reads prefixed by :data:`HARVESTS_PREFIXES`, in the forms the bench's
    readers give (:func:`_puts`, :func:`_then`, :func:`_expects` less the
    state's parse, :func:`_holds_at`, :func:`_holds_between`,
    :func:`_holds`, :func:`_sames`): each lift fed, lifted, read and
    stopped (:func:`_lift_harvest_steps`), then each row cut and counted
    (:func:`_row_harvest_steps`), every tick its rule's arithmetic, its
    scenario's own or a vendored measure (:func:`harvests_measures`).
    Refused (``NBTError``) as each of the two refuses."""
    puts, then, expects, counts, ranges, holds, same = [], [], [], [], [], [], []
    for label, _ in HARVESTS_AT:
        machine = made[label]
        if _is_lift(label):
            _lift_harvest_steps(machine, measures[label], puts, then, expects, counts,
                                holds, same)
        else:
            _row_harvest_steps(machine, measures[label], then, expects, counts, ranges,
                               holds)
    return puts, then, expects, counts, ranges, holds, same


def harvests_boxes(made) -> tuple:
    """``(boxes, ends)`` of the harvests' run: the boxes each machine of
    :data:`HARVESTS_AT` is read at at every read, in order -- a lift's
    clock and column, a row's whole box -- and each lift's whole box, read
    only at ``first`` and ``last`` (``--box-ends``)."""
    return ([box for label, _ in HARVESTS_AT for box in made[label]["read"]],
            [made[label]["box"] for label, _ in HARVESTS_AT if _is_lift(label)])


def harvests_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the harvests' run over the world in
    ``directory`` (:func:`harvests_world` gave ``made``;
    :func:`harvests_measures` ``measures``): the boxes of
    :func:`harvests_boxes`, each lift's whole box read only at ``first``
    and ``last``; each lift's stack put in; the steps of
    :func:`harvests_steps` -- each lift's lever pulled, its chest read a
    tick before its sixteenth item and at it, the lever pushed back and the
    lift read stopped; each row's lever pulled, the row read out, pushed
    back, read cut and, after its wait, its chest read -- with their
    counts, ranges, expectations and sameness; a wait of
    :data:`SEEDED_WAIT`; vendored at :data:`HARVESTS_VENDOR`. Beside the
    verbs every seeded run uses it asks ``--holds-between``, a count held
    to a range."""
    puts, then, expects, counts, ranges, holds, same = harvests_steps(made, measures)
    boxes, ends = harvests_boxes(made)
    words = []
    for cell, item, count, slot in puts:
        words += ["--put", *cell, item, count, slot]
    words += _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for cell, item, count in holds:
        words += ["--holds", *cell, "any" if item is None else item, count]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, item, low, high in ranges:
        words += ["--holds-between", name, *cell, "any" if item is None else item,
                  low, high]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", HARVESTS_VENDOR]
    return _seeded_command(directory, boxes, *words, ends=ends)


# --------------------------------------------------------------------------
# The stalls' world: two cart stations and two trading halls
# --------------------------------------------------------------------------

#: The floor block each machine of the stalls' world stands on, unturned,
#: in air over the fixture's terrain, each box three blocks or more from the
#: next and 16 or more inside the padding, every one in the region
#: ``r.-1.0``, the one file a run seeds: a cart station of 3 units and one of
#: 6, each its line running east from its home stop, and the trading hall of
#: all twelve professions and a librarian row of 5, each its aisle on its
#: north side. None holds dust or a piston, so a verdict of each covers
#: every site.
STALLS_AT = (("station of 3", (-500, 72, 22)),
             ("station of 6", (-500, 72, 28)),
             ("hall of twelve", (-500, 72, 34)),
             ("row of 5", (-470, 72, 34)))
#: The rule each label writes, by its catalog name, and what it is written
#: with: a station's count, a hall's professions. The station of 3 and the
#: hall of twelve are catalog samples the game ran; the station of 6 and the
#: librarian row of 5 the same rules in the samples' casing (and villager
#: type) at a count the game did not run, which the writer writes at
#: ``tiled``.
STALL_RULES = {"station of 3": ("CartStation", 3),
               "station of 6": ("CartStation", 6),
               "hall of twelve": ("TradingHall", TradingHall.TWELVE),
               "row of 5": ("TradingHall", ("librarian",) * 5)}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, ``tiled`` where it ran the tiling (the station's at 1,
#: 2, 3 and 12 units, the librarian row's at 1, 2, 3 and 8 stalls).
STALLS_LEVELS = {"station of 3": "run", "station of 6": "tiled",
                 "hall of twelve": "run", "row of 5": "tiled"}
#: The prefix of the reads each station's steps take, by label. The halls'
#: two reads are shared, :data:`STALLS_HALL_READS`.
STALLS_PREFIXES = {"station of 3": "st3", "station of 6": "st6"}
#: The reads the halls' villagers are asked at: after the first wait of a
#: hall's ``stays`` and after its second.
STALLS_HALL_READS = ("halls_1", "halls_2")
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_stall_finding`): a station's two nets, which a button starts,
#: its buttons and the blocks of redstone under its boosters, which the rest
#: model has no rule for; a hall's saying it declares no net, and the
#: twelve's composter and cauldron, which the rest model has no rule for.
#: The seeded run asks each of the game.
STALLS_LEFT = {"station of 3": ("net", "button", "redstone"),
               "station of 6": ("net", "button", "redstone"),
               "hall of twelve": ("nets", "workstation"),
               "row of 5": ("nets",)}
#: The finished air chunks the stalls' world is padded with round the
#: fixture's own: as the harvests' world's.
STALLS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The NBT path a villager's profession is read at.
STALLS_PROFESSION = "VillagerData.profession"
#: Where the stalls' seeded run is vendored, from the repository's root.
STALLS_VENDOR = "fixtures/machines/seeded/stalls.json"


def stall_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`STALL_RULES`), and the rule -- the catalog's sample a station
    of 1 unit or a hall of the twelve is, rebuilt at the count or the
    professions :data:`STALL_RULES` names in that sample's casing (and a
    hall's villager type). Refused (``NBTError``): a rule the catalog has no
    entry for, or an entry with no sample to read the casing off."""
    rule_name, given = STALL_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"stalls' world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the stalls' world "
                       f"could read the {label}'s casing off")
    sample = found[0]
    if isinstance(sample, CartStation):
        rule = CartStation(given, casing=sample.casing)
    else:
        rule = TradingHall(given, casing=sample.casing, type=sample.type)
    return entry, rule


def _is_station(label: str) -> bool:
    return STALL_RULES[label][0] == "CartStation"


def _stall_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the stalls' world its seeded
    run names, by role: a station's ``home`` and ``away`` stops, its
    ``home_button`` and ``away_button``, both as ``buttons``, and the blocks
    of redstone under its boosters (``redstones``); a hall's villagers'
    cells (``stalls``) and its ``workstations``, stall 0's first. A role of
    several cells is a tuple."""
    if _is_station(label):
        local = {"home": rule.HOME, "away": rule.away,
                 "home_button": rule.HOME_BUTTON, "away_button": rule.away_button,
                 "buttons": (rule.HOME_BUTTON, rule.away_button),
                 "redstones": tuple((x, y - 1, z) for x, y, z in rule.boosters)}
    else:
        local = {"stalls": rule.stalls, "workstations": rule.workstations}
    return {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                   else tuple(placed.world_cell(cell) for cell in cells))
            for role, cells in local.items()}


def _stall_finding(line: str, machine) -> str | None:
    """The kind of ``line``, a finding ``finish()`` left not judged, where
    it is ``machine``'s own: the kinds :func:`_passage_finding` names, and
    ``redstone``, one of a station's blocks of redstone under a booster, or
    ``workstation``, one of a hall's workstations, each a block the rest
    model has no rule for. None otherwise."""
    found = _passage_finding(line, machine)
    if found is not None:
        return found
    prefix = f"machine {machine.get('label') or machine['placed'].name!r}: not judged: "
    if not line.startswith(prefix):
        return None
    rest = line[len(prefix):]
    cells = machine["cells"]
    if any(rest.startswith(f"{cell} minecraft:redstone_block")
           for cell in cells.get("redstones", ())):
        return "redstone"
    if any(rest.startswith(f"{cell} ") for cell in cells.get("workstations", ())):
        return "workstation"
    return None


def stalls_world(directory) -> dict:
    """The stalls' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`STALLS_PADDING`) and saved; then, loaded afresh, the
    cart station of 3 units and of 6 and the trading hall of the twelve and
    a librarian row of 5 -- each its rule of :func:`stall_rule` -- written
    by ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`STALLS_AT`, unturned, under its label (``name=``), its walk left
    out (the walk to a button and along an aisle is the hand test's
    question); the session finished, and saved. Each station's cart is
    written at its home stop, and each hall's villagers unemployed: which
    job site each takes is the seeded run's to ask, a workstation written
    offline being a job site once the game scans its chunk.

    Gives ``{label: machine}`` in :data:`STALLS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_stall_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`STALLS_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    before any machine is written: one whose box overlaps another's,
    reaches a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`STALLS_LEVELS` names, naming the family to vendor, and a station
    whose cart the writer did not write at its home stop; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`STALLS_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the stalls' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*STALLS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: stall_rule(label) for label, _ in STALLS_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in STALLS_AT],
                 "the stalls' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in STALLS_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        wanted = STALLS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"stalls' seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        cells = _stall_cells(label, placed, rule)
        if _is_station(label) and tuple(result.carts) != ((cells["home"], "written"),):
            raise NBTError(f"the {label} machine's cart was to be written at its home "
                           f"stop {cells['home']}, and the writer says "
                           f"{tuple(result.carts)!r}")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in STALLS_AT
                      if _stall_finding(line, made[label]) in STALLS_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a stalls' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


#: The measures of a run station's own scenario its run names beside its
#: bound: its first trip each way.
_STATION_MEASURES = ("away_0", "home_0")


def stalls_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the stalls' world
    (:func:`stalls_world` gave ``made``) the ticks its steps wait by: for
    each station its rule's ``bound``, ``40 + 6 L``, the most a trip's
    ``Still`` waits, which its reads wait after each press, and for the
    station of 3, written at ``run``, what the vendored record of its
    layout, at the turn and hand it stands at, measured of its ``trips``'
    first trip each way, ``away_0`` and ``home_0``, each under the bound;
    for each hall its ``stays``' two waits, ``first`` and ``stay``. Refused
    (``NBTError``) as :func:`machine_measures` refuses, a family not
    vendored among it, and a vendored trip past the bound, or a ``stays``
    that is not two waits before its reads."""
    found = {}
    for label, _ in STALLS_AT:
        machine = made[label]
        rule = machine["rule"]
        if _is_station(label):
            measures = {"bound": rule.bound}
            if STALLS_LEVELS[label] == "run":
                trips = next(scenario for scenario in rule.scenarios()
                             if scenario.name == "trips")
                measures.update(_vendored_measures(label, machine["placed"], trips,
                                                   machine["family"], _STATION_MEASURES))
                late = [measure for measure in _STATION_MEASURES
                        if measures[measure] > rule.bound]
                if late:
                    raise NBTError(f"fixtures/machines/{machine['family']}.json measures "
                                   f"{late[0]} of the {label} as {measures[late[0]]} "
                                   f"ticks, past its bound of {rule.bound}, which its "
                                   f"run reads at")
        else:
            (stays,) = [scenario for scenario in rule.scenarios()
                        if scenario.name == "stays"]
            waits = [step.ticks for step in stays.steps if isinstance(step, Wait)]
            if len(waits) != 2:
                raise NBTError(f"the {label} scenario stays waits {len(waits)} times, "
                               f"and the stalls' run reads its villagers after each of "
                               f"two waits")
            measures = {"first": waits[0], "stay": waits[1]}
        found[label] = measures
    return found


def _station_steps(machine, measures, then, entities_at, movers, same_blocks) -> None:
    """A station's steps, from its scenario ``trips``: its home button
    pressed (``--then press``, a lever stood in its place for the button's
    hold) and, its ``bound`` after the press, the cart read resting in the
    away stop's cell (``--entity-at``, the cell and never an offset); for
    the station of 3 its away button pressed and, its ``bound`` after that,
    the cart read resting in the home stop's cell, the cart then at ``last``
    in its own cell as stored; for the station of 6 the cart left at its
    away stop, read resting there at ``last`` too, and found there in the
    last read in place of its home (``--mover``). The station's box at
    ``last`` as at ``first``, its states and block entities
    (``--same-blocks``), its cart judged as above. Refused (``NBTError``):
    the station turned or mirrored, and a hold that is not the rule's."""
    rule, placed = machine["rule"], machine["placed"]
    label, prefix = machine["label"], STALLS_PREFIXES[machine["label"]]
    _unturned(label, placed)
    cells = machine["cells"]
    hold = button_hold(BlockState(rule.BUTTON))
    if hold != rule.HOLD or measures["bound"] - hold < 1:
        raise NBTError(f"the {label}'s button holds {hold} ticks, and its rule's "
                       f"{rule.HOLD} under its bound of {measures['bound']}")
    after = measures["bound"] - hold
    away, home = f"{prefix}_away", f"{prefix}_home"
    then += [("press", cells["home_button"]), ("wait", after), ("read", away)]
    entities_at.append((away, cells["away"], rule.cart, True, ()))
    if STALLS_LEVELS[label] == "run":
        then += [("press", cells["away_button"]), ("wait", after), ("read", home)]
        entities_at.append((home, cells["home"], rule.cart, True, ()))
    else:
        entities_at.append(("last", cells["away"], rule.cart, True, ()))
        movers.append((rule.cart, cells["home"], cells["away"]))
    same_blocks.append(("first", "last", machine["box"]))


def _hall_steps(machine, measures, entities_at, same_blocks) -> None:
    """A hall's asks, from its scenario ``stays``, at the shared reads of
    :data:`STALLS_HALL_READS`: at each, every stall read holding exactly
    one villager, its cell its own, of its stall's profession
    (``--entity-at`` with ``VillagerData.profession``); and the hall's box
    at ``last`` as at ``first``, its states and block entities
    (``--same-blocks``), each villager at ``last`` in its own cell as
    stored. Refused (``NBTError``): the hall turned or mirrored."""
    rule, placed = machine["rule"], machine["placed"]
    _unturned(machine["label"], placed)
    kind = Occupant.villager(rule.type).kind
    for read in STALLS_HALL_READS:
        for cell, word in zip(machine["cells"]["stalls"], rule.professions):
            entities_at.append((read, cell, kind, False,
                                ((STALLS_PROFESSION, profession_id(word)),)))
    same_blocks.append(("first", "last", machine["box"]))


def stalls_steps(made, measures) -> tuple:
    """``(then, entities_at, movers, same_blocks)`` of the stalls' run, in
    the forms the bench's readers give (:func:`_then`,
    :func:`_entities_at`, :func:`_movers`, :func:`_sames`): the halls first,
    so their villagers are read as their scenario reads them, the
    ``stays``' first wait after the run's first read and its second wait
    after that, both halls at once (:func:`_hall_steps`); then each station
    pressed, waited and read (:func:`_station_steps`). The halls' two waits
    must be the same in both. Refused (``NBTError``) as each of the two
    refuses."""
    then, entities_at, movers, same_blocks = [], [], [], []
    halls = [label for label, _ in STALLS_AT if not _is_station(label)]
    waits = {(measures[label]["first"], measures[label]["stay"]) for label in halls}
    if len(waits) != 1:
        raise NBTError(f"the stalls' halls are read together, and their scenarios "
                       f"wait {sorted(waits)}")
    ((first, stay),) = waits
    then += [("wait", first), ("read", STALLS_HALL_READS[0]),
             ("wait", stay), ("read", STALLS_HALL_READS[1])]
    for label in halls:
        _hall_steps(made[label], measures[label], entities_at, same_blocks)
    for label, _ in STALLS_AT:
        if _is_station(label):
            _station_steps(made[label], measures[label], then, entities_at, movers,
                           same_blocks)
    return then, entities_at, movers, same_blocks


def stalls_boxes(made) -> list:
    """The boxes of the stalls' run, each machine's whole box, read at every
    read, in :data:`STALLS_AT` order."""
    return [made[label]["box"] for label, _ in STALLS_AT]


def stalls_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the stalls' run over the world in
    ``directory`` (:func:`stalls_world` gave ``made``;
    :func:`stalls_measures` ``measures``): the boxes of
    :func:`stalls_boxes`; the steps of :func:`stalls_steps` -- the halls
    waited and read twice, each station's home button pressed and the
    station read, the station of 3's away button pressed and read again --
    with their ``--entity-at``s, ``--mover`` and ``--same-blocks``; a wait
    of :data:`SEEDED_WAIT`; vendored at :data:`STALLS_VENDOR`. Beside the
    verbs every seeded run uses it asks ``--entity-at``, ``--mover`` and
    ``--same-blocks``, judged off the entity reads every run takes."""
    then, entities_at, movers, same_blocks = stalls_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, kind, resting, paths in entities_at:
        words += ["--entity-at", name, *cell, kind]
        if resting:
            words.append(RESTING)
        words += [f"{path}={value}" for path, value in paths]
    for kind, cell, to in movers:
        words += ["--mover", kind, *cell, *to]
    for name, other, (low, high) in same_blocks:
        words += ["--same-blocks", name, other, *low, *high]
    words += ["--vendor", STALLS_VENDOR]
    return _seeded_command(directory, stalls_boxes(made), *words)


#: Where each machine of the cargo world stands, by label: its floor block,
#: unturned, every box three cells or more from the next and 16 or more
#: inside the padding, every one in the region ``r.-1.0``, the one file a
#: run seeds: an unload station of 3 units and one of 6, each its line
#: running east from its home stop, and a storage hall of 3 kinds and one of
#: 5, each its track running north to south over its lead. A station holds
#: no dust or piston, so a verdict of it covers every site; a hall's sorter
#: holds dust, so each hall stands at an interior class (15 and 3).
CARGO_AT = (("station of 3", (-500, 72, 6)),
            ("station of 6", (-500, 72, 14)),
            ("hall of 3", (-490, 72, 30)),
            ("hall of 5", (-470, 72, 30)))
#: The rule each label writes, by its catalog name, and what it is written
#: with: a station's count, a hall's kinds. The station of 3 and the hall of
#: ``ItemSorter.SAMPLE`` are catalog samples the game ran; the station of 6
#: and the hall of 5 -- the sample's kinds, then ``stock.STRAY_ELSE`` and
#: ``stock.COUNTER``, whose bays the hall's fixed load leaves empty -- the
#: same rules in the samples' casing at a count the game did not run, which
#: the writer writes at ``tiled``.
CARGO_RULES = {"station of 3": ("UnloadStation", 3),
               "station of 6": ("UnloadStation", 6),
               "hall of 3": ("StorageHall", ItemSorter.SAMPLE),
               "hall of 5": ("StorageHall", (*ItemSorter.SAMPLE, stock.STRAY_ELSE,
                                             stock.COUNTER))}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, ``tiled`` where it ran the tiling (the station's at 1,
#: 2, 3 and 12 units, the hall's at 1, 2 and 3 kinds).
CARGO_LEVELS = {"station of 3": "run", "station of 6": "tiled",
                "hall of 3": "run", "hall of 5": "tiled"}
#: The prefix of each machine's read, by label: its read is
#: ``<prefix>_home``, taken its bound after its home button's press.
CARGO_PREFIXES = {"station of 3": "un3", "station of 6": "un6",
                  "hall of 3": "hall3", "hall of 5": "hall5"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_stall_finding`): its nets -- the two a button starts, and its
#: cargo, whose hopper a comparator reads -- its buttons, and its blocks of
#: redstone, under its boosters and behind its detector, which the rest
#: model has no rule for. The seeded run asks each of the game.
CARGO_LEFT = {label: ("net", "button", "redstone") for label, _ in CARGO_AT}
#: The finished air chunks the cargo world is padded with round the
#: fixture's own: as the stalls' world's.
CARGO_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: Why the cargo world holds no bomber, which the command ``--make-cargo``
#: prints: the bomber of the same group is seeded nowhere.
CARGO_NO_BOMBER = ("the bomber is not seeded: protocol 1 has no fuse guard, so a "
                   "seeded charge would have to stand in its shell, and no Builder "
                   "writes a shelled circuit; its runs are "
                   "fixtures/machines/bombers.json's and the seamed-site route's")
#: Where the cargo world's seeded run is vendored, from the repository's
#: root.
CARGO_VENDOR = "fixtures/machines/seeded/cargo.json"
#: How many items a sorter's gate hopper holds at rest: one of its kind.
CARGO_GATE_COUNT = 1


def cargo_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`CARGO_RULES`), and the rule -- the catalog's sample an unload
    station or a storage hall is, rebuilt at the count or the kinds
    :data:`CARGO_RULES` names in that sample's casing. Refused
    (``NBTError``): a rule the catalog has no entry for, or an entry with no
    sample to read the casing off."""
    rule_name, given = CARGO_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"cargo world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the cargo world "
                       f"could read the {label}'s casing off")
    sample = found[0]
    if isinstance(sample, UnloadStation):
        rule = UnloadStation(given, casing=sample.casing)
    else:
        rule = StorageHall(given, casing=sample.casing)
    return entry, rule


def _is_unload(label: str) -> bool:
    return CARGO_RULES[label][0] == "UnloadStation"


def _cargo_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the cargo world its seeded
    run names, by role: its ``home`` and ``away`` stops, its
    ``home_button`` and ``away_button``, both as ``buttons``, the stop's
    ``hopper`` -- a station's H, a hall's lead -- and its ``torch``, U; a
    station's ``chest``; a hall's ``chests``, ``filters`` and ``gates``, bay
    0's first, and its ``overflow`` chest; and every block of redstone it
    holds (``redstones``), under a booster or behind the detector. A role of
    several cells is a tuple."""
    if _is_unload(label):
        local = {"home": rule.HOME, "away": rule.away,
                 "home_button": rule.HOME_BUTTON, "away_button": rule.away_button,
                 "buttons": (rule.HOME_BUTTON, rule.away_button),
                 "hopper": rule.hopper, "torch": rule.torch, "chest": rule.chest}
    else:
        local = {"home": rule.HOME, "away": rule.FAR,
                 "home_button": rule.HOME_BUTTON, "away_button": rule.FAR_BUTTON,
                 "buttons": (rule.HOME_BUTTON, rule.FAR_BUTTON),
                 "hopper": rule.LEAD, "torch": rule.torch, "chests": rule.chests,
                 "filters": rule.filters, "gates": rule.gates,
                 "overflow": rule.overflow}
    cells = {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                    else tuple(placed.world_cell(cell) for cell in cells))
             for role, cells in local.items()}
    cells["redstones"] = tuple(sorted(
        (cell for cell, state in placed.world_cells().items()
         if state.name == "minecraft:redstone_block"), key=_yzx))
    return cells


def cargo_world(directory) -> dict:
    """The cargo world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`CARGO_PADDING`) and saved; then, loaded afresh, the
    unload station of 3 units and of 6 and the storage hall of 3 kinds and
    of 5 -- each its rule of :func:`cargo_rule` -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`CARGO_AT`, unturned, under its label (``name=``), its walk left
    out (the walk to a button and to a chest is the hand test's question);
    the session finished, and saved. Each machine's chest cart is written
    loaded at its home stop -- a station's holding ``UnloadStation.SAMPLE``,
    a hall's ``StorageHall.LOAD`` -- and every chest, the hoppers under the
    stops and each hall's filters and gates as its rule keeps them. No
    bomber (:data:`CARGO_NO_BOMBER`).

    Gives ``{label: machine}`` in :data:`CARGO_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_cargo_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`CARGO_LEFT` names.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` -- and, as an ``NBTError``,
    before any machine is written: one holding dust at a seamed site, one
    whose box overlaps another's, reaches a chunk the copy does not store or
    holds anything but air there (:func:`_check_sites`); then a machine
    written at another level than :data:`CARGO_LEVELS` names, naming the
    family to vendor, and one whose cart the writer did not write at its
    home stop; and anything ``finish()`` found but what it leaves not judged
    of a kind :data:`CARGO_LEFT` names: a block the game will not keep, a
    machine fault, one not at rest, and any other finding not judged. A
    refusal leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the cargo world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*CARGO_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: cargo_rule(label) for label, _ in CARGO_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at)) for label, at in CARGO_AT],
                 "the cargo world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in CARGO_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        wanted = CARGO_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"cargo world's seeded run asks it of the game only written "
                           f"at {wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        cells = _cargo_cells(label, placed, rule)
        if tuple(result.carts) != ((cells["home"], "written"),):
            raise NBTError(f"the {label} machine's cart was to be written at its home "
                           f"stop {cells['home']}, and the writer says "
                           f"{tuple(result.carts)!r}")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in CARGO_AT
                      if _stall_finding(line, made[label]) in CARGO_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a cargo world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def cargo_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the cargo world
    (:func:`cargo_world` gave ``made``) its rule's ``bound``, the ticks from
    its home button's press until its loaded cart is home again as a wait,
    which its read waits after the press; and for each machine written at
    ``run`` what the vendored record of its layout, at the turn and hand it
    stands at, measured of its own scenario's ``home``, the cart at rest at
    home again, which must be under the bound. Refused (``NBTError``) as
    :func:`machine_measures` refuses, a family not vendored among it, and a
    vendored ``home`` past the bound."""
    found = {}
    for label, _ in CARGO_AT:
        machine = made[label]
        rule = machine["rule"]
        measures = {"bound": rule.bound()}
        if CARGO_LEVELS[label] == "run":
            (scenario,) = rule.scenarios()
            measures.update(_vendored_measures(label, machine["placed"], scenario,
                                               machine["family"], ("home",)))
            if measures["home"] > measures["bound"]:
                raise NBTError(f"fixtures/machines/{machine['family']}.json measures "
                               f"home of the {label} as {measures['home']} ticks, past "
                               f"its bound of {measures['bound']}, which its run reads "
                               f"at")
        found[label] = measures
    return found


def _cargo_loaded(rule) -> tuple:
    """``((container, item, count), ...)`` in the unturned machine's cells:
    where its cart's load goes -- a station's chest each stack of
    ``SAMPLE``, a hall's ``delivered()`` -- and, in a hall, each bay whose
    kind the load does not hold, its chest empty (``item`` None, every
    item), each filter ``ItemSorter.FILTER_COUNT`` of its kind and each
    gate :data:`CARGO_GATE_COUNT`; then the stop's hopper empty."""
    if isinstance(rule, UnloadStation):
        found = [(rule.chest, stack.item, stack.count) for stack in rule.SAMPLE]
        return (*found, (rule.hopper, None, 0))
    loaded = {stack.item for stack in rule.LOAD}
    found = list(rule.delivered())
    found += [(chest, None, 0) for kind, chest in zip(rule.kinds, rule.chests)
              if kind not in loaded]
    found += [(cell, kind, ItemSorter.FILTER_COUNT)
              for kind, cell in zip(rule.kinds, rule.filters)]
    found += [(cell, kind, CARGO_GATE_COUNT) for kind, cell in zip(rule.kinds, rule.gates)]
    return (*found, (rule.LEAD, None, 0))


def _cargo_steps(machine, measures, then, counts, expects, entities_at,
                 emptied) -> None:
    """A machine's steps, from its scenario: its home button pressed
    (``--then press``, a lever stood in its place for the button's hold)
    and, its ``bound`` after the press, a read ``<prefix>_home``, in which
    each container :func:`_cargo_loaded` names holds what it names
    (``--holds-at``), the cart rests in its home stop's cell
    (``--entity-at``, the cell and never an offset), U is dark, the far
    stop's rail unpowered and the stop's hopper enabled (``--expect``); and
    the cart, at ``last``, in its own cell holding nothing (``--emptied``).
    No sameness is asked: its chests fill. Refused (``NBTError``): the
    machine turned or mirrored, and a hold that is not the rule's, or one
    not under its bound."""
    rule, placed = machine["rule"], machine["placed"]
    label = machine["label"]
    _unturned(label, placed)
    cells = machine["cells"]
    hold = button_hold(BlockState(rule.BUTTON))
    if hold != rule.HOLD or measures["bound"] - hold < 1:
        raise NBTError(f"the {label}'s button holds {hold} ticks, and its rule's "
                       f"{rule.HOLD} under its bound of {measures['bound']}")
    read = f"{CARGO_PREFIXES[label]}_home"
    then += [("press", cells["home_button"]), ("wait", measures["bound"] - hold),
             ("read", read)]
    for cell, item, count in _cargo_loaded(rule):
        counts.append((read, placed.world_cell(cell), item, count))
    states = placed.world_cells()
    for role, props in (("torch", {"lit": "false"}), ("away", {"powered": "false"}),
                        ("hopper", {"enabled": "true"})):
        cell = cells[role]
        expects.append((read, cell, check_state(_expected(states[cell], props))))
    entities_at.append((read, cells["home"], rule.cart, True, ()))
    emptied.append((rule.cart, cells["home"]))


def cargo_steps(made, measures) -> tuple:
    """``(then, counts, expects, entities_at, emptied)`` of the cargo run,
    in the forms the bench's readers give (:func:`_then`,
    :func:`_holds_at`, :func:`_expects`, :func:`_entities_at`,
    :func:`_emptied`): each machine in :data:`CARGO_AT` order pressed,
    waited and read (:func:`_cargo_steps`). Refused (``NBTError``) as that
    refuses."""
    then, counts, expects, entities_at, emptied = [], [], [], [], []
    for label, _ in CARGO_AT:
        _cargo_steps(made[label], measures[label], then, counts, expects,
                     entities_at, emptied)
    return then, counts, expects, entities_at, emptied


def cargo_boxes(made) -> list:
    """The boxes of the cargo run, each machine's whole box, read at every
    read, in :data:`CARGO_AT` order."""
    return [made[label]["box"] for label, _ in CARGO_AT]


def cargo_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the cargo run over the world in
    ``directory`` (:func:`cargo_world` gave ``made``;
    :func:`cargo_measures` ``measures``): the boxes of
    :func:`cargo_boxes`; the steps of :func:`cargo_steps` -- each machine's
    home button pressed and its read taken its bound after -- with their
    ``--holds-at``s, ``--expect``s, ``--entity-at``s and ``--emptied``s; a
    wait of :data:`SEEDED_WAIT`; vendored at :data:`CARGO_VENDOR`. No
    sameness, and no bomber (:data:`CARGO_NO_BOMBER`)."""
    then, counts, expects, entities_at, emptied = cargo_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, state in expects:
        words += ["--expect", name, *cell, str(state)]
    for name, cell, kind, resting, paths in entities_at:
        words += ["--entity-at", name, *cell, kind]
        if resting:
            words.append(RESTING)
        words += [f"{path}={value}" for path, value in paths]
    for kind, cell in emptied:
        words += ["--emptied", kind, *cell]
    words += ["--vendor", CARGO_VENDOR]
    return _seeded_command(directory, cargo_boxes(made), *words)


STREAMS_AT = (("stream of 3", (-500, 72, 6)),
              ("stream of 5", (-500, 72, 14)),
              ("lift of rise 3", (-490, 72, 30)),
              ("lift of rise 8", (-475, 72, 30)))
#: The rule each label writes, by its catalog name, and its size: a
#: stream's count of units, a lift's rise. The stream of 3 and the lift of
#: rise 3 are catalog samples the game ran; the stream of 5 and the lift of
#: rise 8 the same rules -- the stream on the sample's bed -- at a size the
#: game did not run, which the writer writes at ``tiled``.
STREAM_RULES = {"stream of 3": ("ItemStream", 3),
                "stream of 5": ("ItemStream", 5),
                "lift of rise 3": ("BubbleLift", 3),
                "lift of rise 8": ("BubbleLift", 8)}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, ``tiled`` where it ran the tiling (the stream's at 1, 2
#: and 3 units, the lift's at rises 3, 4 and 5).
STREAMS_LEVELS = {"stream of 3": "run", "stream of 5": "tiled",
                  "lift of rise 3": "run", "lift of rise 8": "tiled"}
#: The prefix of each machine's read, by label: its read is
#: ``<prefix>_fed``, taken its wait after its drop.
STREAMS_PREFIXES = {"stream of 3": "stream3", "stream of 5": "stream5",
                    "lift of rise 3": "lift3", "lift of rise 8": "lift8"}
#: The finished air chunks the streams' world is padded with round the
#: fixture's own: as the cargo world's.
STREAMS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: How many items each machine is fed, one stack of ``stock.SORTED_FIRST``
#: dropped at once.
STREAMS_FED = 16
#: The item the streams' run feeds: an iron ingot, as the families' rides
#: drop.
STREAMS_ITEM = stock.SORTED_FIRST
#: The ticks a lift's read waits for its first item, whatever its rise: above
#: ``BubbleLift.bound()`` at every rise the world holds (22 and 32 at rises
#: 3 and 8), as DESIGN.md section 6 sets it.
STREAMS_LIFT_FIRST = 60
#: Game ticks a hopper waits after it moves an item
#: (``HopperBlockEntity.MOVE_ITEM_SPEED``): each item after the first is
#: one beat behind it.
STREAMS_BEAT = ItemStream.PERIOD
#: Where the streams' world's seeded run is vendored, from the repository's
#: root.
STREAMS_VENDOR = "fixtures/machines/seeded/streams.json"
#: The blocks a machine's cells of water are, which its read holds as the
#: world stores them: water, flowing or still, and a bubble column.
STREAMS_WET = ("minecraft:water", "minecraft:bubble_column")


def stream_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`STREAM_RULES`), and the rule -- an item stream of the count it
    names on the catalog sample's bed, or a bubble lift of the rise it
    names. Refused (``NBTError``): a rule the catalog has no entry for, or
    an entry with no sample."""
    rule_name, size = STREAM_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"streams' world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the streams' "
                       f"world could read the {label} off")
    sample = found[0]
    if isinstance(sample, ItemStream):
        return entry, ItemStream(size, casing=sample.casing)
    return entry, BubbleLift(size)


def _is_stream(label: str) -> bool:
    return STREAM_RULES[label][0] == "ItemStream"


def _stream_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the streams' world its seeded
    run names, by role: ``drop``, where it is fed -- a stream's inlet's
    flow cell, the top row's first flow (``ItemStream.first_flow``, the
    port ``in``'s cell), and a lift's foot cell (``BubbleLift.FOOT``, never
    the port's, which is the sill's); its ``hopper`` and ``chest``; and
    ``water``, every cell of it that holds water or a bubble column
    (:data:`STREAMS_WET`), in ``(y, z, x)`` order."""
    if _is_stream(label):
        local = {"drop": rule.first_flow, "hopper": rule.HOPPER, "chest": rule.CHEST}
    else:
        local = {"drop": rule.FOOT, "hopper": rule.hopper, "chest": rule.chest}
    cells = {role: placed.world_cell(cell) for role, cell in local.items()}
    cells["water"] = tuple(sorted(
        (cell for cell, state in placed.world_cells().items()
         if state.name in STREAMS_WET), key=_yzx))
    return cells


def streams_world(directory) -> dict:
    """The streams' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`STREAMS_PADDING`) and saved; then, loaded afresh, the
    item stream of 3 units and of 5 and the bubble lift of rise 3 and of
    rise 8 -- each its rule of :func:`stream_rule` -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`STREAMS_AT`, unturned, under its label (``name=``), its walk left
    out (the walk to a stream's inlet, which is fed from above, and to a
    lift's chest, which serves the floor over it, is the hand test's); the
    session finished, and saved. Every flow is the captured table's, every
    chest and hopper empty.

    Gives ``{label: machine}`` in :data:`STREAMS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_stream_cells`),
    ``positional`` whether it holds dust or a piston -- neither does -- and
    ``site`` its site's hash class.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes, or a stream whose
    captured table is not written, is the writer's
    :class:`~heaton_voxel.craft.errors.Refused` or the rule's ``NBTError``
    -- and, as an ``NBTError``, before any machine is written: one whose box
    overlaps another's, reaches a chunk the copy does not store or holds
    anything but air there (:func:`_check_sites`); then a machine written
    at another level than :data:`STREAMS_LEVELS` names, naming the family
    to vendor; and anything ``finish()`` found: a block the game will not
    keep, a machine fault, one not at rest, and any finding it left not
    judged. A refusal leaves what was made before it in ``directory``, and
    no machine saved."""
    fault = _not_new(directory, "the streams' world")
    if fault is not None:
        raise NBTError(fault)
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*STREAMS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    rules = {label: stream_rule(label) for label, _ in STREAMS_AT}
    _check_sites(save, [(label, at, rules[label][1].at(*at))
                        for label, at in STREAMS_AT], "the streams' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at in STREAMS_AT:
        entry, rule = rules[label]
        placed = rule.at(*at)
        result = b.machine(placed, walk=False, name=label)
        wanted = STREAMS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"streams' world's seeded run asks it of the game only "
                           f"written at {wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _stream_cells(label, placed, rule),
                       "positional": positional, "site": site}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest),
             *(f"not judged: {fault}" for fault in finished.machines_unjudged)]
    if found:
        raise NBTError("finish() found what a streams' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    return made


def streams_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for each machine of the streams' world
    (:func:`streams_world` gave ``made``) ``first``, the ticks its read
    allows the first item from the drop -- a stream's rule's ``bound()``,
    ``20 n + 20``, and a lift's :data:`STREAMS_LIFT_FIRST` -- and ``wait``,
    its read's wait after the drop, ``first`` and a hopper beat
    (:data:`STREAMS_BEAT`) for each of the :data:`STREAMS_FED` items; and
    for each machine written at ``run`` ``measured``, what the vendored
    record of its layout, at the turn and hand it stands at, measured of
    its own scenario's ``first``, which must be within ``first``. Refused
    (``NBTError``): a lift whose rule's bound is past
    :data:`STREAMS_LIFT_FIRST`, as :func:`machine_measures` refuses, a
    family not vendored among it, and a vendored ``first`` past the
    machine's."""
    found = {}
    for label, _ in STREAMS_AT:
        machine = made[label]
        rule = machine["rule"]
        if _is_stream(label):
            first = rule.bound()
        else:
            if rule.bound() > STREAMS_LIFT_FIRST:
                raise NBTError(f"the {label}'s rule bounds its first item at "
                               f"{rule.bound()} ticks, past the {STREAMS_LIFT_FIRST} "
                               f"its read allows")
            first = STREAMS_LIFT_FIRST
        measures = {"first": first, "wait": first + STREAMS_BEAT * STREAMS_FED}
        if STREAMS_LEVELS[label] == "run":
            (scenario,) = rule.scenarios()
            measured = _vendored_measures(label, machine["placed"], scenario,
                                          machine["family"], ("first",))["first"]
            if measured > first:
                raise NBTError(f"fixtures/machines/{machine['family']}.json measures "
                               f"first of the {label} as {measured} ticks, past the "
                               f"{first} its read allows")
            measures["measured"] = measured
        found[label] = measures
    return found


def _stream_steps(machine, measures, then, counts, expects) -> None:
    """A machine's steps: :data:`STREAMS_FED` of :data:`STREAMS_ITEM`
    dropped at its ``drop`` cell (``--then drop``) and, its ``wait`` after
    the drop, a read ``<prefix>_fed``, in which its chest holds all of them
    and its hopper nothing (``--holds-at``), and every cell of its water
    and bubble column the state the world stores there (``--expect``, each
    property named). No sameness is asked: its chest fills. Refused
    (``NBTError``): the machine turned or mirrored."""
    label, placed = machine["label"], machine["placed"]
    _unturned(label, placed)
    cells = machine["cells"]
    read = f"{STREAMS_PREFIXES[label]}_fed"
    then += [("drop", (cells["drop"], STREAMS_ITEM, STREAMS_FED)),
             ("wait", measures["wait"]), ("read", read)]
    counts += [(read, cells["chest"], STREAMS_ITEM, STREAMS_FED),
               (read, cells["hopper"], None, 0)]
    states = placed.world_cells()
    expects += [(read, cell, check_state(str(states[cell].canonical())))
                for cell in cells["water"]]


def streams_steps(made, measures) -> tuple:
    """``(then, counts, expects)`` of the streams' run, in the forms the
    bench's readers give (:func:`_then`, :func:`_holds_at`,
    :func:`_expects`): each machine in :data:`STREAMS_AT` order fed, waited
    and read (:func:`_stream_steps`). Refused (``NBTError``) as that
    refuses."""
    then, counts, expects = [], [], []
    for label, _ in STREAMS_AT:
        _stream_steps(made[label], measures[label], then, counts, expects)
    return then, counts, expects


def streams_boxes(made) -> list:
    """The boxes of the streams' run, each machine's whole box, read at
    every read, in :data:`STREAMS_AT` order."""
    return [made[label]["box"] for label, _ in STREAMS_AT]


def streams_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the streams' run over the world in
    ``directory`` (:func:`streams_world` gave ``made``;
    :func:`streams_measures` ``measures``): the boxes of
    :func:`streams_boxes`; the steps of :func:`streams_steps` -- each
    machine fed by ``--then drop`` and read its wait after -- with their
    ``--holds-at``s and ``--expect``s; a wait of :data:`SEEDED_WAIT`;
    vendored at :data:`STREAMS_VENDOR`. No sameness."""
    then, counts, expects = streams_steps(made, measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, state in expects:
        words += ["--expect", name, *cell, str(state)]
    words += ["--vendor", STREAMS_VENDOR]
    return _seeded_command(directory, streams_boxes(made), *words)


#: Where each machine of the floods' world stands, by label: its floor
#: block, unturned, every box three cells or more from the next and 16 or
#: more inside the padding, every one in the region ``r.-1.0``, the one file
#: a run seeds, and none crossing a chunk border: the water harvest field in
#: wheat, which holds dust, at interior hash class 12, and the bubble
#: elevator of rise 3 and of rise 8, which hold neither dust nor a piston,
#: so any site is covered. All three stand under open sky, in the padding's
#: finished air chunks.
FLOODS_AT = (("wheat field", (-508, 72, 4)),
             ("elevator of rise 3", (-478, 72, 10)),
             ("elevator of rise 8", (-470, 72, 10)))
#: The rule each label writes, by its catalog name, and its size: the
#: field's plant, an elevator's rise. The field in wheat and the elevator of
#: rise 3 are catalog samples the game ran; the elevator of rise 8 the same
#: rule at a rise the game did not run, which the writer writes at
#: ``tiled``.
FLOOD_RULES = {"wheat field": ("WaterHarvestField", "minecraft:wheat"),
               "elevator of rise 3": ("BubbleElevator", 3),
               "elevator of rise 8": ("BubbleElevator", 8)}
#: The proof each machine is written at, by label: ``run`` where the game
#: ran its layout, ``tiled`` where it ran the tiling (the elevator's at
#: rises 3, 4 and 5).
FLOODS_LEVELS = {"wheat field": "run", "elevator of rise 3": "run",
                 "elevator of rise 8": "tiled"}
#: The prefix of each machine's reads, by label: the field's
#: ``field_harvested``, taken its scenario's wait after its lever's fourth
#: use, and an elevator's ``<prefix>_risen`` and ``<prefix>_sunk``, each its
#: rule's ``bound()`` after a rider is spawned.
FLOODS_PREFIXES = {"wheat field": "field", "elevator of rise 3": "lift3",
                   "elevator of rise 8": "lift8"}
#: The finished air chunks the floods' world is padded with round the
#: fixture's own: as the streams' world's.
FLOODS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The SNBT an elevator's rider is spawned from, its type ``stock.RIDER``
#: named by the step and never here: invulnerable, as the rule's scenario
#: spawns it, since the one that rides down stands on the magma block.
FLOODS_RIDER_NBT = "{Invulnerable:1b}"
#: The uses of the field's lever its scenario makes, in order: pulled,
#: pushed back, pulled, pushed back.
FLOODS_USES = 4
#: Where the floods' world's seeded run is vendored, from the repository's
#: root.
FLOODS_VENDOR = "fixtures/machines/seeded/floods.json"
#: The measures of the field's own scenario its run is held to: each must
#: fall within the wait the run gives it.
_FIELD_MEASURES = ("flooded", "reached", "taken", "dry")


def flood_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`FLOOD_RULES`), and the rule -- the catalog's field sample in
    the plant it names, or a bubble elevator of the rise it names. Refused
    (``NBTError``): a rule the catalog has no entry for, or a field with no
    sample in that plant."""
    rule_name, size = FLOOD_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"floods' world writes as its {label}")
    if rule_name == "BubbleElevator":
        return entry, BubbleElevator(size)
    sample = next((rule for rule in catalog.samples(entry)
                   if getattr(rule, "plant", None) == size), None)
    if sample is None:
        raise NBTError(f"the catalog has no sample of {rule_name} in {size} the "
                       f"floods' world could read the {label} off")
    return entry, sample


def _is_field(label: str) -> bool:
    return FLOOD_RULES[label][0] == "WaterHarvestField"


def _flood_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the floods' world its seeded
    run names, by role. The field's: ``lever``, ``chest``, its eight
    ``dispensers`` and ``hoppers``, its 64 ``crops`` and the 64 farmland
    cells under them, ``bed``, each in its rule's order. An elevator's:
    ``up``, where its rider up is spawned, the foot of the up shaft
    (``BubbleElevator.UP_FOOT``); ``head``, the box of the two cells under
    the up shaft's ceiling, where that rider rests; ``down``, the top cell
    of the down shaft, where its rider down is spawned; and ``foot``, the
    box of the down shaft's foot cell, over the magma block, where that
    rider rests -- each as its rule's scenario spawns and counts them."""
    if _is_field(label):
        return {"lever": placed.world_cell(rule.LEVER),
                "chest": placed.world_cell(rule.CHEST),
                "dispensers": tuple(placed.world_cell(cell) for cell in rule.dispensers),
                "hoppers": tuple(placed.world_cell(cell) for cell in rule.hoppers),
                "crops": tuple(placed.world_cell(cell) for cell in rule.crops),
                "bed": tuple(placed.world_cell(cell) for cell in rule.bed)}
    rise = rule.rise
    return {"up": placed.world_cell(rule.UP_FOOT),
            "head": _box(placed.world_cell((0, rise, 0)),
                         placed.world_cell((0, rise + 1, 0))),
            "down": placed.world_cell((2, rise, 0)),
            "foot": _box(placed.world_cell((2, 0, 0)), placed.world_cell((2, 0, 0)))}


def floods_world(directory) -> dict:
    """The floods' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`FLOODS_PADDING`) and saved; then, loaded afresh, the
    water harvest field in wheat and the bubble elevator of rise 3 and of
    rise 8 -- each its rule of :func:`flood_rule` -- written by
    ``Builder.machine`` at the default ``proof=`` on its floor block of
    :data:`FLOODS_AT`, unturned, under its label (``name=``), its walk left
    out (the field's way in over its step and the elevator's ride are the
    hand test's); the session finished, and saved. The field is written
    ripe, its dispensers each holding one water bucket and its chest empty,
    under open sky -- every cell over each crop to the world's top empty,
    the writer's light need -- and each elevator's columns at rest.

    Gives ``{label: machine}`` in :data:`FLOODS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed``
    the placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_flood_cells`),
    ``positional`` whether it holds dust or a piston -- the field does, its
    lever's line -- and ``site`` its site's hash class.

    Refused as the writer refuses -- a machine the verdict table does not
    hold at a level the default ``proof=`` takes, or a crop whose sky is
    not open, is the writer's :class:`~heaton_voxel.craft.errors.Refused`
    -- and, as an ``NBTError``, before any machine is written: the field at
    a seamed site, which ``scenario.site_class`` names, with the shifts onto
    an interior one, and any machine whose box overlaps another's, reaches
    a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`FLOODS_LEVELS` names, naming the family to vendor; and anything
    ``finish()`` found: a block the game will not keep, a machine fault,
    one not at rest, and any finding it left not judged. A refusal leaves
    what was made before it in ``directory``, and no machine saved."""
    fault = _not_new(directory, "the floods' world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: flood_rule(label) for label, _ in FLOODS_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in FLOODS_AT]
    for label, at, placed in planned:
        # The field holds dust, so its verdicts name the hash classes they
        # ran at: it stands at an interior one, asked before anything is
        # written -- _check_sites asks it again of every positional machine.
        if _is_field(label) and _site_of(placed)[1] is None:
            cells_low, cells_high = placed.box(volume=False)
            size = tuple(top - bottom + 1 for bottom, top in zip(cells_low, cells_high))
            shifts = ", ".join(str(shift) for shift in
                               sc.nearest_interior(placed.corner(), size)[:3])
            raise NBTError(f"the {label} stands at {at}, a seamed site, and the "
                           f"floods' world writes it at run at an interior hash "
                           f"class: shift it by one of {shifts}")
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*FLOODS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the floods' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at, placed in planned:
        entry, rule = rules[label]
        result = b.machine(placed, walk=False, name=label)
        wanted = FLOODS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"floods' world's seeded run asks it of the game only "
                           f"written at {wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _flood_cells(label, placed, rule),
                       "positional": positional, "site": site}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest),
             *(f"not judged: {fault}" for fault in finished.machines_unjudged)]
    if found:
        raise NBTError("finish() found what a floods' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    return made


def field_plan(rule) -> tuple:
    """``(uses, waits, checks)`` of the field's own scenario ``harvest``,
    read off its steps from its lever's first use, in its unturned cells:
    ``uses`` the cells each use works, in order, :data:`FLOODS_USES` of
    them, every one the rule's lever; ``waits`` the ticks the seeded run
    waits after each use -- the explicit ``Wait``s before the next use (or,
    after the last, before the chest is read), and beside them the longest
    window of a check that waits on that use (an ``Expect``'s or a
    ``Lying``'s ``within``, a ``Still``'s ``timeout``), which a seeded run,
    with no window, waits out whole; and ``checks`` every check the
    scenario makes after the last use at once: each ``Holds`` as ``(cell,
    item, count, at_least, at_most)`` and each ``Expect`` as ``(cell,
    state)``, ``state`` its block with the properties it names. Every
    window is read as counted from the use before it, which is how
    ``Expect``, ``Lying``, ``Holds`` and ``Still`` count by default
    (``since="stimulus"``; a ``Still``'s ``timeout`` counts from the last
    stimulus too). Refused (``NBTError``): a scenario that uses the lever
    another number of times or somewhere else, a step whose window counts
    from its own step (``since="step"``), which a wait from the use does
    not cover, or a step this reading does not know."""
    (scenario,) = (s for s in rule.scenarios() if s.name == "harvest")
    steps = list(scenario.steps)
    first = next((i for i, step in enumerate(steps) if isinstance(step, sc.Use)), None)
    if first is None:
        raise NBTError(f"the field's scenario {scenario.name} never uses its lever")
    uses, waits, checks = [], [], []
    explicit, window = 0, 0
    for step in steps[first:]:
        if getattr(step, "since", "stimulus") != "stimulus":
            raise NBTError(f"the field's scenario {scenario.name} holds a "
                           f"{type(step).__name__} counted from its own step "
                           f"(since={step.since!r}), and the floods' run reads every "
                           f"window as counted from the lever's use before it")
        if isinstance(step, sc.Use):
            if uses:
                waits.append(explicit + window)
            uses.append(tuple(step.at))
            explicit, window = 0, 0
        elif isinstance(step, Wait):
            explicit += step.ticks
        elif isinstance(step, (sc.Expect, sc.Lying)):
            window = max(window, step.within)
            if len(uses) == FLOODS_USES and step.within == 0 and isinstance(step, sc.Expect):
                text = step.block
                if step.props:
                    text += "[" + ",".join(f"{k}={v}"
                                           for k, v in sorted(step.props.items())) + "]"
                checks.append((tuple(step.at), check_state(text)))
        elif isinstance(step, sc.Still):
            window = max(window, step.timeout)
        elif isinstance(step, sc.Holds):
            window = max(window, step.within)
            if len(uses) == FLOODS_USES:
                checks.append((tuple(step.at), step.item, step.count, step.at_least,
                               step.at_most))
        else:
            raise NBTError(f"the field's scenario {scenario.name} holds a "
                           f"{type(step).__name__} after its lever's first use, which "
                           f"the floods' run does not read")
    waits.append(explicit + window)
    if len(uses) != FLOODS_USES or set(uses) != {tuple(rule.LEVER)}:
        raise NBTError(f"the field's scenario {scenario.name} uses {uses}, and the "
                       f"floods' run uses its lever {rule.LEVER} {FLOODS_USES} times")
    return tuple(uses), tuple(waits), tuple(checks)


def floods_measures(made) -> dict:
    """``{label: {measure: ticks}}``: for the field ``waits``, the ticks its
    run waits after each use of its lever (:func:`field_plan`), and, since
    it is written at ``run``, each of :data:`_FIELD_MEASURES` as the
    vendored record of its layout, at the turn and hand it stands at,
    measured it of its scenario ``harvest`` -- ``flooded`` and ``reached``
    within the wait after the first use, ``taken`` and ``dry`` within the
    wait after the third; and for each elevator ``bound``, its rule's
    ``bound()``, the ticks its run waits after each spawn, and, for each
    written at ``run``, ``risen`` and ``sunk`` as its vendored record
    measured them, each within ``bound``. The elevator of rise 8 stands
    where no record holds it, so its two reads are what hold its rule's
    bound in the game. Refused (``NBTError``): a family not vendored among
    it, as :func:`machine_measures` refuses, and a vendored measure past
    the wait the run gives it."""
    found = {}
    for label, _ in FLOODS_AT:
        machine = made[label]
        rule, placed, family = machine["rule"], machine["placed"], machine["family"]
        if _is_field(label):
            _, waits, _ = field_plan(rule)
            measures = {"waits": waits}
            if FLOODS_LEVELS[label] == "run":
                (scenario,) = (s for s in rule.scenarios() if s.name == "harvest")
                measured = _vendored_measures(label, placed, scenario, family,
                                              _FIELD_MEASURES)
                for measure, after in (("flooded", 0), ("reached", 0), ("taken", 2),
                                       ("dry", 2)):
                    if measured[measure] > waits[after]:
                        raise NBTError(f"fixtures/machines/{family}.json measures "
                                       f"{measure} of the {label} as "
                                       f"{measured[measure]} ticks, past the "
                                       f"{waits[after]} its run waits after that use")
                measures.update(measured)
        else:
            bound = rule.bound()
            measures = {"bound": bound}
            if FLOODS_LEVELS[label] == "run":
                (scenario,) = rule.scenarios()
                measured = _vendored_measures(label, placed, scenario, family,
                                              ("risen", "sunk"))
                for measure, ticks in measured.items():
                    if ticks > bound:
                        raise NBTError(f"fixtures/machines/{family}.json measures "
                                       f"{measure} of the {label} as {ticks} ticks, "
                                       f"past the {bound} its read allows")
                measures.update(measured)
        found[label] = measures
    return found


def _field_steps(machine, measures, then, counts, ranges, expects) -> None:
    """The field's steps, read off its scenario ``harvest``
    (:func:`field_plan`): its lever used four times (``--then use``) --
    pulled, so its dispensers lay their water and the flood breaks every
    crop; pushed back; pulled, so they take it back; pushed back -- with
    the scenario's wait after each, the last its wait before the chest is
    read; then a read ``field_harvested``, in which the chest holds 64
    wheat (``--holds-at``) and 64 to 256 seeds (``--holds-between``), each
    dispenser one water bucket and each hopper nothing (``--holds-at``),
    and the bed is as the scenario leaves it, every crop cell air and every
    farmland cell farmland at ``moisture`` 7 (``--expect``, each property
    named). No sameness is asked: its crops are broken and its chest fills.
    Refused (``NBTError``): the field turned or mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    uses, _, checks = field_plan(rule)
    read = f"{FLOODS_PREFIXES[label]}_harvested"
    for cell, wait in zip(uses, measures["waits"]):
        then += [("use", placed.world_cell(cell)), ("wait", wait)]
    then.append(("read", read))
    for check in checks:
        cell = placed.world_cell(check[0])
        if len(check) == 2:
            expects.append((read, cell, check[1]))
            continue
        _, item, count, at_least, at_most = check
        if count is None:
            if at_most is None:
                raise NBTError(f"the {label}'s scenario counts {item} at {check[0]} "
                               f"from {at_least} with no most, and the floods' run "
                               f"holds a count that is chance to a range")
            ranges.append((read, cell, item, 0 if at_least is None else at_least,
                           at_most))
        else:
            counts.append((read, cell, item, count))


def _elevator_steps(machine, measures, then, entities_in, same_blocks) -> None:
    """An elevator's steps, from its scenario ``ride``: a rider of
    ``stock.RIDER`` spawned with no free will at the foot of the up shaft
    from :data:`FLOODS_RIDER_NBT` (``--then spawn``), its rule's ``bound()``
    waited and a read ``<prefix>_risen``, in which one rider rests in the
    two cells under the up shaft's ceiling (``--entity-in``), and every
    rider in the elevator's box taken away (``--then discard``); then a
    rider spawned so in the top cell of the down shaft, the bound waited, a
    read ``<prefix>_sunk``, one rider in the down shaft's foot cell, and the
    rider taken away. The elevator's box at ``last`` as at ``first``, its
    states and block entities (``--same-blocks``): its columns at rest, its
    riders gone. Refused (``NBTError``): the elevator turned or mirrored."""
    label, placed = machine["label"], machine["placed"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    prefix, bound = FLOODS_PREFIXES[label], measures["bound"]
    for spawn, rest, word in (("up", "head", "risen"), ("down", "foot", "sunk")):
        read = f"{prefix}_{word}"
        then += [("spawn", (cells[spawn], stock.RIDER, FLOODS_RIDER_NBT, False)),
                 ("wait", bound), ("read", read),
                 ("discard", (stock.RIDER, low, high))]
        entities_in.append((read, stock.RIDER, *cells[rest]))
    same_blocks.append(("first", "last", machine["box"]))


def floods_steps(made, measures) -> tuple:
    """``(then, counts, ranges, expects, entities_in, same_blocks)`` of the
    floods' run, in the forms the bench's readers give (:func:`_then`,
    :func:`_holds_at`, :func:`_holds_between`, :func:`_expects`,
    :func:`_entities_in`, :func:`_sames`): the field flooded, drained and
    read (:func:`_field_steps`), then each elevator ridden up and down
    (:func:`_elevator_steps`), in :data:`FLOODS_AT` order. Refused
    (``NBTError``) as those refuse."""
    then, counts, ranges, expects, entities_in, same_blocks = [], [], [], [], [], []
    for label, _ in FLOODS_AT:
        if _is_field(label):
            _field_steps(made[label], measures[label], then, counts, ranges, expects)
        else:
            _elevator_steps(made[label], measures[label], then, entities_in,
                            same_blocks)
    return then, counts, ranges, expects, entities_in, same_blocks


def floods_boxes(made) -> list:
    """The boxes of the floods' run, each machine's whole box, read at every
    read, in :data:`FLOODS_AT` order."""
    return [made[label]["box"] for label, _ in FLOODS_AT]


def floods_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the floods' run over the world in
    ``directory`` (:func:`floods_world` gave ``made``;
    :func:`floods_measures` ``measures``): the boxes of
    :func:`floods_boxes`; the steps of :func:`floods_steps` -- the field's
    lever used four times and its chest read, each elevator ridden by a
    spawned rider read at its bound and taken away -- with their
    ``--holds-at``s, ``--holds-between``, ``--expect``s, ``--entity-in``s
    and ``--same-blocks``; a wait of :data:`SEEDED_WAIT`; vendored at
    :data:`FLOODS_VENDOR`. Beside the verbs every seeded run uses it asks
    ``--then spawn``, ``--then discard`` and ``--entity-in``, judged off
    the events and the entity reads every run takes, the driver asked
    nothing new."""
    then, counts, ranges, expects, entities_in, same_blocks = floods_steps(made,
                                                                           measures)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, item, count in counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, item, low, high in ranges:
        words += ["--holds-between", name, *cell, "any" if item is None else item,
                  low, high]
    for name, cell, state in expects:
        words += ["--expect", name, *cell, str(state)]
    for name, kind, low, high in entities_in:
        words += ["--entity-in", name, kind, *low, *high]
    for name, other, (low, high) in same_blocks:
        words += ["--same-blocks", name, other, *low, *high]
    words += ["--vendor", FLOODS_VENDOR]
    return _seeded_command(directory, floods_boxes(made), *words)


HERDS_AT = (("cooker", (-508, 72, 4)),
            ("pen", (-490, 72, 10)),
            ("station", (-478, 72, 10)))
#: The rule each label writes, by its catalog name: each its catalog sample,
#: which the game ran -- the chicken cooker and the shear station on stone,
#: the station with one pair of shears, and the cramming pen, which has no
#: parameter.
HERD_RULES = {"cooker": "ChickenCooker", "pen": "CrammingPen",
              "station": "ShearStation"}
#: The proof each machine is written at, by label: ``run`` -- the cooker
#: and the station ``run, staged``, the pen a plain ``run``.
HERDS_LEVELS = {"cooker": "run", "pen": "run", "station": "run"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_door_finding`): the cooker's three nets (its clock's, through a
#: comparator reading a container, and its eggs' and drops', the drops' past
#: its cart) and the station's two (its observer's pulse, and its wool's past
#: its cart). The pen leaves none. The seeded run asks each of the game.
HERDS_LEFT = {"cooker": ("net",), "pen": (), "station": ("net",)}
#: The finished air chunks the herds' world is padded with round the
#: fixture's own: as the floods' world's.
HERDS_PADDING = ((-528, 0, -16), (-433, 0, 63))
#: The item the cooker is fed at its hen hopper, the run's opening put, and
#: how many: three iron ingots, which its clock drops into the flow, the flow
#: carries onto the slab and the cart takes to the chest (the design's
#: ``rv2``: 3 in the chest in 32 copies of 32). No egg is put or thrown, since
#: one in eight hatches and a hatchling would stand in the last read by
#: chance.
HERDS_ITEM = stock.SORTED_FIRST
HERDS_FED = 3
#: The ticks the run waits after its put before it reads the cooker fed: at
#: least ``rv2``'s 293 (thrown at 33, then 60 and 200 ticks).
HERDS_FED_WAIT = 300
#: The ticks after the chick's spawn the run reads it on the slab: past its
#: rule's ``on_slab`` and short of its ``gone``, each by :data:`HERDS_SETTLE`
#: at least (:func:`herds_measures` holds both).
HERDS_ON_SLAB_READ = 200
#: The age the chick is spawned at, as the cooker's scenario ``cooks``
#: spawns it: 400 ticks short of grown, when it meets the lava.
HERDS_CHICK_AGE = -400
#: The cows spawned in the pen: one past the test server's cramming count,
#: 24, the game's default, which the bench's rules leave as it is (the pens
#: family's ``crammed`` ran under the same); a seeded run seeds only region,
#: entity and POI files, so the fixture world's own game rules play no part.
HERDS_COWS = 25
#: The ticks the run waits after the last cow's spawn before it counts the
#: herd: the pen's scenario's 600 for the cull and its 200 after.
HERDS_CULL_WAIT = 800
#: The ticks the run waits after the turf is placed dirt before it reads the
#: sheep shorn (the station's scenario ``shears``' window), and after that
#: before the turf is placed grass again (its wait for the wool).
HERDS_SHORN_WAIT = 40
HERDS_WOOL_WAIT = 200
#: What a sheep's bite leaves its turf as, and what the run places there to
#: stand in for one (``EatBlockGoal``, ``Part.turf``): dirt.
HERDS_BITTEN = "minecraft:dirt"
#: The ticks every wait of the run that leaves the cooker's box to come to
#: rest lasts at least, the run's own last wait among them: a neighbor update
#: makes the lava schedule its fluid tick 30 ticks on, and 40 covers it (the
#: cooker's scenarios settle their wakes 40 for the same reason).
HERDS_SETTLE = 40
#: Where the herds' world's seeded run is vendored, from the repository's
#: root.
HERDS_VENDOR = "fixtures/machines/seeded/herds.json"


def herd_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`HERD_RULES`), and the rule, the entry's first sample. Refused
    (``NBTError``): a rule the catalog has no entry for, or one with no
    sample."""
    rule_name = HERD_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"herds' world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the herds' world "
                       f"could write as its {label}")
    return entry, found[0]


def _herd_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the herds' world its seeded run
    names, by role. The cooker's: ``hen_hopper``, ``dispenser``,
    ``comparator``, ``flow``, ``slab``, ``bin`` and ``chest``. The pen's:
    ``floor``, where its cows are spawned, and ``chest``. The station's:
    ``sheep``, the lower cell of its sheep cell, where its sheep is
    spawned, ``turf``, ``dispenser``, ``bin`` and ``chest``."""
    roles = {"cooker": ("HEN_HOPPER", "DISPENSER", "COMPARATOR", "FLOW", "SLAB",
                        "BIN", "CHEST"),
             "pen": ("FLOOR", "CHEST"),
             "station": ("TURF", "DISPENSER", "BIN", "CHEST")}[label]
    found = {name.lower(): placed.world_cell(getattr(rule, name)) for name in roles}
    if label == "station":
        found["sheep"] = placed.world_cell(rule.SHEEP_CELL[0])
    return found


def herds_world(directory) -> dict:
    """The herds' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`HERDS_PADDING`) and saved; then, loaded afresh, the
    chicken cooker, the cramming pen and the shear station -- each its
    catalog sample (:func:`herd_rule`) -- written by ``Builder.machine`` at
    the default ``proof=`` on its floor block of :data:`HERDS_AT`,
    unturned, under its label (``name=``), its walk left out; the session
    finished, and saved. No animal is written: the run spawns each. The
    cooker and the station each hold dust, so each stands at an interior
    hash class, asked before anything is written (:func:`_check_sites`);
    the pen holds none, and a verdict of it covers every site.

    Gives ``{label: machine}`` in :data:`HERDS_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed`` the
    placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_herd_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`HERDS_LEFT` names.

    Refused as the writer refuses, and, as an ``NBTError``, before any
    machine is written: one holding dust at a seamed site, naming the shifts
    onto an interior one, one whose box overlaps another's, reaches a chunk
    the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`HERDS_LEVELS` names, naming the family to vendor, and a cooker or
    station whose cart the writer did not write at its bin; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`HERDS_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the herds' world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: herd_rule(label) for label, _ in HERDS_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in HERDS_AT]
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*HERDS_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the herds' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at, placed in planned:
        entry, rule = rules[label]
        result = b.machine(placed, walk=False, name=label)
        wanted = HERDS_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"herds' seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        cells = _herd_cells(label, placed, rule)
        if "bin" in cells and tuple(result.carts) != ((cells["bin"], "written"),):
            raise NBTError(f"the {label} machine's cart was to be written at its bin "
                           f"{cells['bin']}, and the writer says "
                           f"{tuple(result.carts)!r}")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in HERDS_AT
                      if _door_finding(line, made[label]) in HERDS_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a herds' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def herds_measures(made) -> dict:
    """``{label: {measure: ticks}}``: what each machine's vendored record, of
    its layout at the turn and hand it stands at, measured of the scenario
    its run follows, the latest any of its copies gave (each measure's
    span, :func:`_vendored_spans`), and the waits the run makes of them.
    The cooker's ``cooks``: ``on_slab``, ``gone`` (counted from
    ``on_slab``'s step) and ``cooked`` (from the spawn), and beside them
    ``on_slab_read``, :data:`HERDS_ON_SLAB_READ`, and ``cooked_read``, the
    latest ``cooked`` or ``gone`` and :data:`HERDS_SETTLE` -- each counted
    from the chick's spawn. The pen's ``crammed``: ``culled``. The
    station's ``shears``: ``shorn``. Each is read from the record's spread
    where it has one, since a record keeps in ``measures`` only what every
    copy gave alike: the pen's cull falls on a chance tick, 11 to 13 over
    its copies, and of the pen's eight frames only one carries it there.

    Refused (``NBTError``): a family not vendored among it, as
    :func:`machine_measures` refuses; the chick read on the slab less than
    :data:`HERDS_SETTLE` after its record's latest ``on_slab``, or less than
    that before its earliest gone; a cull its record measured within less
    than the pen's 200 ticks of :data:`HERDS_CULL_WAIT` in any copy; and a
    shearing past :data:`HERDS_SHORN_WAIT` in any copy."""
    found = {}
    for label, _ in HERDS_AT:
        machine = made[label]
        rule, placed, family = machine["rule"], machine["placed"], machine["family"]
        name = {"cooker": "cooks", "pen": "crammed", "station": "shears"}[label]
        wanted = {"cooker": ("on_slab", "gone", "cooked"), "pen": ("culled",),
                  "station": ("shorn",)}[label]
        (scenario,) = (s for s in rule.scenarios() if s.name == name)
        spans = _vendored_spans(label, placed, scenario, family, wanted)
        measures = {measure: latest for measure, (_, latest) in spans.items()}
        if label == "cooker":
            on_slab, gone = spans["on_slab"], spans["gone"]
            gone = (on_slab[0] + gone[0], on_slab[1] + gone[1])
            if not (on_slab[1] + HERDS_SETTLE <= HERDS_ON_SLAB_READ
                    <= gone[0] - HERDS_SETTLE):
                raise NBTError(f"fixtures/machines/{family}.json measures the {label}'s "
                               f"chick on the slab at {_span_words(on_slab)} ticks "
                               f"and gone at {_span_words(gone)}, and its run reads "
                               f"it on the slab at {HERDS_ON_SLAB_READ}, which must "
                               f"stand {HERDS_SETTLE} or more from each")
            measures["on_slab_read"] = HERDS_ON_SLAB_READ
            measures["cooked_read"] = max(spans["cooked"][1], gone[1]) + HERDS_SETTLE
        elif label == "pen":
            if spans["culled"][1] + 200 > HERDS_CULL_WAIT:
                raise NBTError(f"fixtures/machines/{family}.json measures the {label}'s "
                               f"cull at {_span_words(spans['culled'])} ticks, and its "
                               f"run counts the herd {HERDS_CULL_WAIT} ticks on, which "
                               f"leaves the pen's 200 for its drops")
        elif spans["shorn"][1] > HERDS_SHORN_WAIT:
            raise NBTError(f"fixtures/machines/{family}.json measures the {label}'s "
                           f"sheep shorn at {_span_words(spans['shorn'])} ticks, past "
                           f"the {HERDS_SHORN_WAIT} its run waits")
        found[label] = measures
    return found


def _herd_state(placed, cell, props) -> BlockState:
    """The state the placed machine lays at the world ``cell``, by block,
    with only ``props`` named: what an ``--expect`` asks of it."""
    state = placed.world_cells()[tuple(cell)]
    return check_state(f"{state.name}[" + ",".join(f"{k}={v}" for k, v in
                                                     sorted(props.items())) + "]")


def _cooker_steps(machine, measures, puts, then, counts, ranges, expects,
                  entities_in) -> None:
    """The cooker's steps: :data:`HERDS_FED` of :data:`HERDS_ITEM` put in its
    hen hopper (the run's opening put), :data:`HERDS_FED_WAIT` waited and a
    read ``cooker_fed`` -- the chest holding all of them and the hen hopper
    and the dispenser nothing (``--holds-at``), the dispenser untriggered
    and the comparator off (``--expect``); then a chick of
    :data:`HERDS_CHICK_AGE` spawned with no free will in the flow, read on
    the slab at :data:`HERDS_ON_SLAB_READ` after it (``--entity-in``,
    ``cooker_on_slab``), and its cooked chicken read in the chest at the
    measures' ``cooked_read`` (``cooker_cooked``: 1 cooked chicken and the
    ingots, ``--holds-at``, and 0 to 2 feathers, ``--holds-between``). The
    chick is not taken away: the lava takes it, and the last read, which
    finds every entity the world does not store, says it went. Refused
    (``NBTError``): the cooker turned or mirrored."""
    label, placed = machine["label"], machine["placed"]
    _unturned(label, placed)
    cells = machine["cells"]
    puts.append((cells["hen_hopper"], HERDS_ITEM, HERDS_FED, 0))
    then += [("wait", HERDS_FED_WAIT), ("read", "cooker_fed")]
    counts += [("cooker_fed", cells["chest"], HERDS_ITEM, HERDS_FED),
               ("cooker_fed", cells["hen_hopper"], None, 0),
               ("cooker_fed", cells["dispenser"], None, 0)]
    expects += [("cooker_fed", cells["dispenser"],
                 _herd_state(placed, cells["dispenser"], {"triggered": "false"})),
                ("cooker_fed", cells["comparator"],
                 _herd_state(placed, cells["comparator"], {"powered": "false"}))]
    chick = Occupant.chicken(age=HERDS_CHICK_AGE).summon()
    on_slab = measures["on_slab_read"]
    then += [("spawn", (cells["flow"], stock.HEN, chick, False)),
             ("wait", on_slab), ("read", "cooker_on_slab"),
             ("wait", measures["cooked_read"] - on_slab), ("read", "cooker_cooked")]
    entities_in.append(("cooker_on_slab", stock.HEN, cells["slab"], cells["slab"]))
    counts += [("cooker_cooked", cells["chest"], stock.COOKED_CHICKEN, 1),
               ("cooker_cooked", cells["chest"], HERDS_ITEM, HERDS_FED)]
    ranges.append(("cooker_cooked", cells["chest"], stock.FEATHER, 0, 2))


def _pen_steps(machine, then, ranges, entities_counted) -> None:
    """The pen's steps: :data:`HERDS_COWS` cows spawned with no free will on
    its floor, :data:`HERDS_CULL_WAIT` waited and a read ``pen_culled``, in
    which 24 cows stand in its box (``--entities-in``) and its chest holds 1
    to 3 beef and 0 to 2 leather (``--holds-between``); then every cow in
    its box taken away (``--then discard``). Refused (``NBTError``): the
    pen turned or mirrored."""
    label, placed = machine["label"], machine["placed"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    cow = Occupant.cow().summon()
    then += [("spawn", (cells["floor"], stock.COW, cow, False))] * HERDS_COWS
    then += [("wait", HERDS_CULL_WAIT), ("read", "pen_culled"),
             ("discard", (stock.COW, low, high))]
    kept = HERDS_COWS - 1
    entities_counted.append(("pen_culled", stock.COW, kept, kept, low, high))
    ranges += [("pen_culled", cells["chest"], stock.BEEF, 1, 3),
               ("pen_culled", cells["chest"], stock.LEATHER, 0, 2)]


def _shear_steps(machine, then, counts, ranges, expects, entities_at) -> None:
    """The station's steps: a sheep spawned with no free will in its sheep
    cell, its turf placed dirt (``--then place``) -- as a bite leaves it --
    :data:`HERDS_SHORN_WAIT` waited and a read ``station_shorn``, the sheep
    shorn (``--entity-at``, ``Sheared`` 1b); :data:`HERDS_WOOL_WAIT` waited,
    the turf placed grass again, :data:`HERDS_SETTLE` waited and a read
    ``station_wool``, in which the chest holds 1 to 3 wool
    (``--holds-between``), the dispenser its shears (``--holds-at``), the
    turf is grass (``--expect``) and the sheep still stands, one (``--entity-
    at``); then the sheep taken away (``--then discard``). Refused
    (``NBTError``): the station turned or mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    sheep = Occupant.sheep().summon()
    turf = placed.world_cells()[cells["turf"]]
    dirt = check_state(HERDS_BITTEN)
    then += [("spawn", (cells["sheep"], stock.SHEEP, sheep, False)),
             ("place", (cells["turf"], str(dirt))),
             ("wait", HERDS_SHORN_WAIT), ("read", "station_shorn"),
             ("wait", HERDS_WOOL_WAIT),
             ("place", (cells["turf"], str(turf))),
             ("wait", HERDS_SETTLE), ("read", "station_wool"),
             ("discard", (stock.SHEEP, low, high))]
    entities_at += [("station_shorn", cells["sheep"], stock.SHEEP, False,
                     (("Sheared", "1b"),)),
                    ("station_wool", cells["sheep"], stock.SHEEP, False, ())]
    ranges.append(("station_wool", cells["chest"], stock.WOOL, 1, 3))
    counts.append(("station_wool", cells["dispenser"], stock.SHEARS, rule.shears))
    expects.append(("station_wool", cells["turf"], turf))


def herds_steps(made, measures) -> SimpleNamespace:
    """The herds' run, in the forms the bench's readers give (:func:`_puts`,
    :func:`_then`, :func:`_holds_at`, :func:`_holds_between`,
    :func:`_expects`, :func:`_entities_at`, :func:`_entities_in`,
    :func:`_entities_counted`): ``puts``, ``then``, ``counts``, ``ranges``,
    ``expects``, ``entities_at``, ``entities_in`` and ``entities_counted``
    -- the cooker fed and a chick cooked (:func:`_cooker_steps`), the pen
    stocked past its count and culled (:func:`_pen_steps`), and the
    station's sheep shorn (:func:`_shear_steps`), in :data:`HERDS_AT`
    order. Every wait is :data:`HERDS_SETTLE` or more. Refused
    (``NBTError``) as those refuse."""
    found = SimpleNamespace(puts=[], then=[], counts=[], ranges=[], expects=[],
                            entities_at=[], entities_in=[], entities_counted=[])
    _cooker_steps(made["cooker"], measures["cooker"], found.puts, found.then,
                  found.counts, found.ranges, found.expects, found.entities_in)
    _pen_steps(made["pen"], found.then, found.ranges, found.entities_counted)
    _shear_steps(made["station"], found.then, found.counts, found.ranges,
                 found.expects, found.entities_at)
    return found


def herds_boxes(made) -> list:
    """The boxes of the herds' run, each machine's whole box, read at every
    read, in :data:`HERDS_AT` order."""
    return [made[label]["box"] for label, _ in HERDS_AT]


def herds_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the herds' run over the world in
    ``directory`` (:func:`herds_world` gave ``made``; :func:`herds_measures`
    ``measures``): the boxes of :func:`herds_boxes`; the cooker's put and the
    steps of :func:`herds_steps` with their ``--holds-at``s,
    ``--holds-between``s, ``--expect``s, ``--entity-at``s, ``--entity-in``
    and ``--entities-in``; a last wait of :data:`HERDS_SETTLE`; vendored at
    :data:`HERDS_VENDOR`. Beside the verbs every seeded run uses it asks
    ``--then place`` (protocol 1's ``place_abs``) and ``--entities-in``,
    judged off the events and the entity reads every run takes, the driver
    asked nothing new. No sameness is asked: every box's chest fills."""
    steps = herds_steps(made, measures)
    words = []
    for at, item, count, slot in steps.puts:
        words += ["--put", *at, item, count, slot]
    words += _then_words(steps.then)
    words += ["--wait", HERDS_SETTLE]
    for name, cell, item, count in steps.counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, item, low, high in steps.ranges:
        words += ["--holds-between", name, *cell, "any" if item is None else item,
                  low, high]
    for name, cell, state in steps.expects:
        words += ["--expect", name, *cell, str(state)]
    for name, cell, kind, resting, paths in steps.entities_at:
        words += ["--entity-at", name, *cell, kind]
        if resting:
            words.append(RESTING)
        words += [f"{path}={value}" for path, value in paths]
    for name, kind, low, high in steps.entities_in:
        words += ["--entity-in", name, kind, *low, *high]
    for name, kind, fewest, most, low, high in steps.entities_counted:
        words += ["--entities-in", name, kind, fewest, most, *low, *high]
    words += ["--vendor", HERDS_VENDOR]
    return _seeded_command(directory, herds_boxes(made), *words)


# --------------------------------------------------------------------------
# The grove's world: honey and timber
# --------------------------------------------------------------------------

#: Where each machine of the grove's world stands, by label, in the order
#: written and worked: the floor block of each frame's origin, the tree
#: farm's its soil. Each is in air, in one chunk, at an interior hash class
#: (14 and 0), and the two stand apart.
GROVE_AT = (("station", (-509, 72, 4)),
            ("farm", (-488, 72, 6)))
#: The rule each label writes, by its catalog name: each its catalog sample,
#: which the game ran, on stone, the station with one pair of shears.
GROVE_RULES = {"station": "HoneyStation", "farm": "TreeFarm"}
#: The proof each machine is written at, by label.
GROVE_LEVELS = {"station": "run", "farm": "run"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_grove_finding`): each its saying it declares no net and one cell
#: with no rest rule, the station's hive and the farm's block of redstone;
#: and the farm's seven pistons, which declare no stroke. The seeded run
#: asks each of the game.
GROVE_LEFT = {"station": ("nets", "unruled"), "farm": ("nets", "unruled", "piston")}
#: The finished air chunks the grove's world is padded with round the
#: fixture's own: as the herds' world's.
GROVE_PADDING = HERDS_PADDING
#: How many times the hive is filled, and the honeycomb one cut drops
#: (``loot_table/harvest/beehive``): 3 in the chest, then 6.
GROVE_CUTS = 2
GROVE_COMB = 3
#: The level a hive is full at, where the shears cut.
GROVE_FULL = 5
#: The ticks the run waits past the latest its vendored record measured the
#: comb in the chest, as the station's scenario waits after each cut.
GROVE_SETTLE = 40
#: How many birches are grown, a sapling placed after each but the last:
#: the writer lays the first.
GROVE_TREES = 2
#: The random ticks the sapling's cell is given a tree, at most, and the
#: ticks waited from there, which outlast them and the felling: the farm's
#: scenario ``grows``' own (:func:`grove_measures` holds both to it). No
#: tree in 400 has chance about 1 in 10^25.
GROVE_GROW = 400
GROVE_GROWN = 440
#: The rows of the rack every birch fills: the shortest trunk's, 5 logs.
GROVE_ROWS = 5
#: The run's last wait. A leaf the bank breaks drops a sapling or a stick
#: now and then, an item that would lie in the last read, where the world
#: stores none, by chance; an item 6,000 ticks old is gone
#: (``ItemEntity.tick``, ``LIFETIME``, javap 26.4.1; two that merge keep the
#: younger's age), and the last leaf broken is broken before this wait
#: begins.
GROVE_LAST_WAIT = 6000 + GROVE_SETTLE
#: Where the grove's world's seeded run is vendored, from the repository's
#: root.
GROVE_VENDOR = "fixtures/machines/seeded/grove.json"


def grove_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`GROVE_RULES`), and the rule, the entry's first sample. Refused
    (``NBTError``): a rule the catalog has no entry for, or one with no
    sample."""
    rule_name = GROVE_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"grove's world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the grove's world "
                       f"could write as its {label}")
    return entry, found[0]


def _grove_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the grove's world its seeded
    run names, by role. The station's: ``hive``, ``hopper``, ``chest``,
    ``comparator``, ``dispenser`` and ``last``, the line's last dust. The
    farm's: ``sapling``; ``trunk``, the column over it a birch's logs stand
    in; ``rack``, its three columns, the one a trunk is pushed into first,
    each from row 0; ``rams`` and ``pistons``; ``receiver``; and ``line``,
    the bank's first dust. And of each ``unruled``, the one cell the rest
    model has no rule for: the hive, and the farm's block of redstone."""
    if label == "station":
        local = {"hive": rule.HIVE, "hopper": rule.HOPPER, "chest": rule.CHEST,
                 "comparator": rule.COMPARATOR, "dispenser": rule.DISPENSER,
                 "last": rule.LAST, "unruled": (rule.HIVE,)}
    else:
        # The trunk's top row is a leaf's alone, over the tallest birch.
        local = {"sapling": rule.SAPLING, "trunk": rule.TRUNK[:-1],
                 "rams": rule.RAMS, "pistons": rule.PISTONS,
                 "receiver": rule.RECEIVER, "line": rule.BANK_LINE[0],
                 "unruled": (rule.SOURCE,)}
    found = {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                    else tuple(placed.world_cell(cell) for cell in cells))
             for role, cells in local.items()}
    if label == "farm":
        found["rack"] = tuple(tuple(placed.world_cell(cell) for cell in column)
                              for column in rule.RACK)
    return found


def _grove_finding(line: str, machine) -> str | None:
    """The kind of ``line``, a finding ``finish()`` left not judged, where
    it is ``machine``'s own: the kinds :func:`_door_finding` names, and
    ``unruled``, its one cell the rest model has no rule for. None
    otherwise."""
    found = _door_finding(line, machine)
    if found is not None:
        return found
    prefix = f"machine {machine['label']!r}: not judged: "
    if line.startswith(prefix) and any(
            line[len(prefix):].startswith(f"{cell} ") and ": no rest rule for " in line
            for cell in machine["cells"]["unruled"]):
        return "unruled"
    return None


def grove_world(directory) -> dict:
    """The grove's world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`GROVE_PADDING`) and saved; then, loaded afresh, the
    honey station and the tree farm -- each its catalog sample
    (:func:`grove_rule`) -- written by ``Builder.machine`` at the default
    ``proof=`` on its floor block of :data:`GROVE_AT`, unturned, under its
    label (``name=``), its walk left out; the session finished, and saved.
    No bee is written: the run places the hive full. Both hold dust, so
    each stands at an interior hash class, asked before anything is written
    (:func:`_check_sites`).

    Gives ``{label: machine}`` in :data:`GROVE_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed`` the
    placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_grove_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`GROVE_LEFT` names.

    Refused as the writer refuses, and, as an ``NBTError``, before any
    machine is written: one at a seamed site, naming the shifts onto an
    interior one, one whose box overlaps the other's, reaches a chunk the
    copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`GROVE_LEVELS` names, naming the family to vendor; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`GROVE_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the grove's world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: grove_rule(label) for label, _ in GROVE_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in GROVE_AT]
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*GROVE_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the grove's world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at, placed in planned:
        entry, rule = rules[label]
        result = b.machine(placed, walk=False, name=label)
        wanted = GROVE_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"grove's seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _grove_cells(label, placed, rule),
                       "positional": positional, "site": site, "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in GROVE_AT
                      if _grove_finding(line, made[label]) in GROVE_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a grove's world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def grove_measures(made) -> dict:
    """``{label: {measure: ticks}}``: the ticks the grove's run waits. The
    station's: ``comb_1`` and ``comb_2``, the latest any copy of its
    vendored record of ``fills`` gave from the hive placed full to the comb
    in the chest (:func:`_vendored_spans`), and ``comb_read``, the later of
    the two and :data:`GROVE_SETTLE`. The farm's: ``grow``,
    :data:`GROVE_GROW`, and ``grown_read``, :data:`GROVE_GROWN`, the random
    ticks its scenario ``grows`` gives a sapling and the ticks it waits from
    there, whose record at the turn and hand it stands at must be a pass.

    Refused (``NBTError``): a family not vendored, as
    :func:`machine_measures` refuses; and a scenario ``grows`` that gives
    its sapling other ticks, or waits others, than the run does."""
    station, farm = made["station"], made["farm"]
    (fills,) = (s for s in station["rule"].scenarios() if s.name == "fills")
    names = tuple(f"comb_{cut}" for cut in range(1, GROVE_CUTS + 1))
    spans = _vendored_spans("station", station["placed"], fills, station["family"],
                            names)
    combs = {name: spans[name][1] for name in names}
    (grows,) = (s for s in farm["rule"].scenarios() if s.name == "grows")
    _vendored_record("farm", farm["placed"], grows, farm["family"])
    at = next(i for i, step in enumerate(grows.steps) if isinstance(step, Grow))
    asked = (grows.steps[at].ticks, grows.steps[at + 1].ticks)
    if asked != (GROVE_GROW, GROVE_GROWN):
        raise NBTError(f"the farm's scenario grows gives its sapling {asked[0]} ticks "
                       f"and waits {asked[1]}, and its seeded run gives {GROVE_GROW} "
                       f"and waits {GROVE_GROWN}, which its record says nothing of")
    return {"station": {**combs, "comb_read": max(combs.values()) + GROVE_SETTLE},
            "farm": {"grow": GROVE_GROW, "grown_read": GROVE_GROWN}}


def _honey_steps(machine, measures, then, counts, expects) -> None:
    """The station's steps: twice its hive placed at level 5 (``--then
    place``), as its bees fill it, the measures' ``comb_read`` waited and a
    read ``station_cut_<n>`` -- the chest holding 3 and then 6 honeycomb,
    the hopper nothing and the dispenser its shears (``--holds-at``), the
    hive at level 0, the dispenser untriggered, and the comparator and the
    line's last dust dark (``--expect``). Refused (``NBTError``): the
    station turned or mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    cells = machine["cells"]
    laid = placed.world_cells()[cells["hive"]]
    full = check_state(f"{laid.name}[facing={laid.properties['facing']},"
                       f"honey_level={GROVE_FULL}]")
    for cut in range(1, GROVE_CUTS + 1):
        name = f"{label}_cut_{cut}"
        then += [("place", (cells["hive"], str(full))),
                 ("wait", measures["comb_read"]), ("read", name)]
        counts += [(name, cells["chest"], stock.HONEYCOMB, GROVE_COMB * cut),
                   (name, cells["hopper"], None, 0),
                   (name, cells["dispenser"], stock.SHEARS, rule.shears)]
        expects += [(name, cells[role], _herd_state(placed, cells[role], props))
                    for role, props in (("hive", {"honey_level": "0"}),
                                        ("dispenser", {"triggered": "false"}),
                                        ("comparator", {"powered": "false"}),
                                        ("last", {"power": "0"}))]


def _timber_steps(machine, measures, then, expects) -> None:
    """The farm's steps, :data:`GROVE_TREES` times: random ticks given the
    sapling's cell until its birch stands there (``--then grow``), the
    measures' ``grown_read`` waited, which outlasts them, and a read
    ``farm_felled_<n>`` -- ``n`` columns of the rack holding logs in rows 0
    to 4, the sapling's cell and the trunk's column over it air, every ram
    in its cell, every piston in, the receiver and the bank's line dark
    (``--expect``), the leaves not asked; and between two trees a sapling
    placed as the rule lays it (``--then place``). Refused (``NBTError``):
    the farm turned or mirrored."""
    label, placed = machine["label"], machine["placed"]
    _unturned(label, placed)
    cells = machine["cells"]
    laid = placed.world_cells()
    sapling = cells["sapling"]
    grove_log = SAPLINGS["birch"].log
    log, air = check_state(grove_log), check_state("minecraft:air")
    for tree in range(1, GROVE_TREES + 1):
        name = f"{label}_felled_{tree}"
        if tree > 1:
            then.append(("place", (sapling, str(laid[sapling]))))
        then += [("grow", (sapling, sapling, measures["grow"], (sapling, grove_log))),
                 ("wait", measures["grown_read"]), ("read", name)]
        expects += [(name, cell, log) for column in cells["rack"][:tree]
                    for cell in column[:GROVE_ROWS]]
        expects += [(name, cell, air) for cell in (sapling, *cells["trunk"])]
        expects += [(name, cell, check_state(laid[cell].name)) for cell in cells["rams"]]
        expects += [(name, cell, _herd_state(placed, cell, {"extended": "false"}))
                    for cell in cells["pistons"]]
        expects += [(name, cells["receiver"],
                     _herd_state(placed, cells["receiver"], {"powered": "false"})),
                    (name, cells["line"],
                     _herd_state(placed, cells["line"], {"power": "0"}))]


def grove_steps(made, measures) -> SimpleNamespace:
    """The grove's run, in the forms the bench's readers give
    (:func:`_then`, :func:`_holds_at`, :func:`_expects`): ``then``,
    ``counts`` and ``expects`` -- the station's hive filled and cut twice
    (:func:`_honey_steps`) and the farm's two birches grown and felled
    (:func:`_timber_steps`), in :data:`GROVE_AT` order. Refused
    (``NBTError``) as those refuse."""
    found = SimpleNamespace(then=[], counts=[], expects=[])
    _honey_steps(made["station"], measures["station"], found.then, found.counts,
                 found.expects)
    _timber_steps(made["farm"], measures["farm"], found.then, found.expects)
    return found


def grove_boxes(made) -> list:
    """The boxes of the grove's run, each machine's whole box, read at every
    read, in :data:`GROVE_AT` order."""
    return [made[label]["box"] for label, _ in GROVE_AT]


def grove_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the grove's run over the world in
    ``directory`` (:func:`grove_world` gave ``made``; :func:`grove_measures`
    ``measures``): the boxes of :func:`grove_boxes`; the steps of
    :func:`grove_steps` with their ``--holds-at``s and ``--expect``s; a last
    wait of :data:`GROVE_LAST_WAIT`, past which nothing a broken leaf
    dropped lies there; vendored at :data:`GROVE_VENDOR`. The driver is
    asked nothing new, and no sameness is asked: the chest and the rack
    fill."""
    steps = grove_steps(made, measures)
    words = _then_words(steps.then)
    words += ["--wait", GROVE_LAST_WAIT]
    for name, cell, item, count in steps.counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, state in steps.expects:
        words += ["--expect", name, *cell, str(state)]
    words += ["--vendor", GROVE_VENDOR]
    return _seeded_command(directory, grove_boxes(made), *words)


# --------------------------------------------------------------------------
# The dungeon's world: a spawner's grinder and a mob tower
# --------------------------------------------------------------------------

#: Where each machine of the dungeon's world stands, by label, in the order
#: written and worked: the block each frame's origin names, the tower's one
#: of its deck's course. The tower is in air at an interior hash class (0);
#: the grinder is in one chunk, in the stone the maker lays round it, and a
#: verdict of it covers every site. The tower stands west, so that the run's
#: player (:func:`stand_of`) stands far from the spawner
#: (:data:`DUNGEON_WAKES`).
DUNGEON_AT = (("tower", (-508, 72, 14)),
              ("grinder", (-479, 72, 17)))
#: The rule each label writes, by its catalog name: each its catalog sample,
#: which the game ran, on stone.
DUNGEON_RULES = {"tower": "MobTower", "grinder": "SpawnerGrinder"}
#: The proof each machine is written at, by label: the tower's ``run,
#: staged``, the grinder's a plain ``run``.
DUNGEON_LEVELS = {"tower": "run", "grinder": "run"}
#: What ``finish()`` may leave not judged of each machine, by kind
#: (:func:`_door_finding`): the tower's saying it declares no net. The
#: grinder leaves none.
DUNGEON_LEFT = {"tower": ("nets",), "grinder": ()}
#: The finished air chunks the dungeon's world is padded with round the
#: fixture's own: as the herds' world's.
DUNGEON_PADDING = HERDS_PADDING
#: What the grinder is dug into, and how far it reaches past the grinder's
#: box on every side.
DUNGEON_STONE = "minecraft:stone"
DUNGEON_MARGIN = 2
#: What stands in the grinder's spawner cell: a zombie's spawner, as the
#: game stored the untouched one of a dungeon it had saved at DataVersion
#: 5141 (read 2026-12-24). Written so, a read of it with no player by is
#: the same text.
DUNGEON_SPAWNER = "minecraft:spawner"
DUNGEON_SPAWNER_NBT = (
    '{Delay:20s,MaxNearbyEntities:6s,MaxSpawnDelay:800s,MinSpawnDelay:200s,'
    'RequiredPlayerRange:16s,SpawnCount:4s,SpawnData:{entity:{id:"'
    + stock.ZOMBIE + '"}},SpawnPotentials:[],SpawnRange:4s,components:{}}')
#: How near a player wakes that spawner, its ``RequiredPlayerRange``. Awake,
#: it counts its ``Delay`` down, so no read of it is as the world stores it,
#: and it may bring a mob between the run's last discard and its last read:
#: a run whose player would stand so near is refused
#: (:func:`dungeon_command`).
DUNGEON_WAKES = 16
#: Of the ten zombies the tower's scenario ``sweeps`` stands on each
#: platform, every how many-th the run spawns: four a platform, eight in
#: all, one or more in every lane.
DUNGEON_EVERY = 3
#: The flesh the eight may leave: 0 to 2 each (``loot_table/entities/
#: zombie``), so at least 1 but one time in 6,561, and 16 at most.
DUNGEON_FLESH = (1, 16)
#: How many zombies are spawned in the grinder's room, three from each end
#: of the ten its scenario ``falls`` spawns: the sweep's far edge, its near
#: corner and the trench.
DUNGEON_DROPPED = 6
#: The most the window may hold at the read: the count past which the game
#: crowds some to death, its default, which the bench's rules leave as it
#: is. A range, since a spawner that woke would add its own.
DUNGEON_MOST = 24
#: The ticks between a read and each vendored measure it must stand clear
#: of, on either side.
DUNGEON_SETTLE = 40
#: The run's last wait. What a zombie drops may leave the tower by its slit
#: and lie on the deck, where the last read would find an item the world
#: does not store, by chance; an item 6,000 ticks old is gone
#: (``ItemEntity.tick``, ``LIFETIME``). It outlasts too the ticks the tower
#: takes to come to rest once its lever is back.
DUNGEON_LAST_WAIT = 6000 + DUNGEON_SETTLE
#: Where the dungeon's world's seeded run is vendored, from the
#: repository's root.
DUNGEON_VENDOR = "fixtures/machines/seeded/dungeon.json"


def dungeon_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`DUNGEON_RULES`), and the rule, the entry's first sample. Refused
    (``NBTError``): a rule the catalog has no entry for, or one with no
    sample."""
    rule_name = DUNGEON_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"dungeon's world writes as its {label}")
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the dungeon's "
                       f"world could write as its {label}")
    return entry, found[0]


def _dungeon_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the dungeon's world its seeded
    run names, by role. The tower's: ``lever``, ``chest``, ``hoppers``,
    ``dispensers``; ``heads``, each lane's cell before its dispenser, where
    its source is laid; ``ends``, each lane's last cell, where its flow is
    at its lowest; and ``clock``, the clock's hopper that holds its items at
    rest. The grinder's: ``spawner``, ``hopper``, ``chest``; and ``window``,
    two corners, the box the mobs wait at the slit in."""
    if label == "tower":
        lanes = sorted({(across, up) for across, up, _ in rule.spawn_cells})
        last = max(out for _, _, out in rule.spawn_cells)
        clock = tuple(lever - own + hopper for lever, own, hopper
                      in zip(rule.LEVER, HopperClock.LEVER, HopperClock.A))
        local = {"lever": rule.LEVER, "chest": rule.CHEST, "hoppers": rule.hoppers,
                 "dispensers": rule.dispensers,
                 "heads": tuple((across, up, 0) for across, up in lanes),
                 "ends": tuple((across, up, last) for across, up in lanes),
                 "clock": clock}
    else:
        local = {"spawner": rule.SPAWNER, "hopper": rule.HOPPER, "chest": rule.CHEST}
    found = {role: (placed.world_cell(cells) if isinstance(cells[0], int)
                    else tuple(placed.world_cell(cell) for cell in cells))
             for role, cells in local.items()}
    if label == "grinder":
        found["window"] = _box(*(placed.world_cell(cell) for cell in rule.WINDOW))
    return found


def _set_in_stone(b, placed, cell) -> None:
    """The dungeon the grinder is written round, written through ``b``:
    :data:`DUNGEON_STONE` over ``placed``'s box and :data:`DUNGEON_MARGIN`
    past it, and in it at the world ``cell`` a zombie's spawner, stamped
    with the block entity the game stores of one
    (:data:`DUNGEON_SPAWNER_NBT`)."""
    low, high = placed.box()
    b.fill(tuple(v - DUNGEON_MARGIN for v in low),
           tuple(v + DUNGEON_MARGIN for v in high), DUNGEON_STONE)
    one = Schematic.new(1, 1, 1, proven.DATA_VERSION)
    one.set_block(0, 0, 0, DUNGEON_SPAWNER)
    data = parse_snbt(DUNGEON_SPAWNER_NBT)
    data["id"] = TagString(kind_of(DUNGEON_SPAWNER))
    one.set_block_entity(0, 0, 0, data)
    b.stamp(one, cell)


def dungeon_world(directory) -> dict:
    """The dungeon's world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`DUNGEON_PADDING`) and saved; then, loaded afresh, the
    mob tower and the spawner grinder -- each its catalog sample
    (:func:`dungeon_rule`) -- written by ``Builder.machine`` at the default
    ``proof=`` at its place of :data:`DUNGEON_AT`, unturned, under its label
    (``name=``), its walk left out, the grinder with ``dig=True`` into stone
    the maker lays round a zombie's spawner first (:func:`_set_in_stone`);
    the session finished, and saved. No monster is written: the run spawns
    each. The tower holds dust, so it stands at an interior hash class,
    asked before anything is written (:func:`_check_sites`); the grinder
    holds none, and a verdict of it covers every site.

    Gives ``{label: machine}`` in :data:`DUNGEON_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed`` the
    placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read,
    ``cells`` the world cells its seeded run names (:func:`_dungeon_cells`),
    ``positional`` whether it holds dust or a piston, ``site`` its site's
    hash class, and ``unjudged`` what ``finish()`` left not judged of it,
    each finding in words, of the kinds :data:`DUNGEON_LEFT` names.

    Refused as the writer refuses -- a spawner that is none of the
    grinder's, a peaceful world, a rule off -- and, as an ``NBTError``,
    before anything is written: the tower at a seamed site, naming the
    shifts onto an interior one, a machine whose box overlaps the other's,
    reaches a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`DUNGEON_LEVELS` names, naming the family to vendor; and anything
    ``finish()`` found but what it leaves not judged of a kind
    :data:`DUNGEON_LEFT` names: a block the game will not keep, a machine
    fault, one not at rest, and any other finding not judged. A refusal
    leaves what was made before it in ``directory``, and no machine
    saved."""
    fault = _not_new(directory, "the dungeon's world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: dungeon_rule(label) for label, _ in DUNGEON_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in DUNGEON_AT]
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*DUNGEON_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the dungeon's world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at, placed in planned:
        entry, rule = rules[label]
        cells = _dungeon_cells(label, placed, rule)
        if label == "grinder":
            _set_in_stone(b, placed, cells["spawner"])
        result = b.machine(placed, walk=False, name=label, dig=label == "grinder")
        wanted = DUNGEON_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"dungeon's seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        positional, site = _site_of(placed)
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": cells, "positional": positional, "site": site,
                       "unjudged": []}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest)]
    for line in (str(fault) for fault in finished.machines_unjudged):
        owner = next((label for label, _ in DUNGEON_AT
                      if _door_finding(line, made[label]) in DUNGEON_LEFT[label]), None)
        if owner is None:
            found.append(f"not judged: {line}")
        else:
            made[owner]["unjudged"].append(line)
    if found:
        raise NBTError("finish() found what a dungeon's world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    for machine in made.values():
        machine["unjudged"] = tuple(machine["unjudged"])
    return made


def dungeon_measures(made) -> dict:
    """``{label: {measure: ticks}}``: when the dungeon's run reads and works
    each machine, by its vendored records at the turn and hand it stands at
    (:func:`_vendored_spans`). The tower's, each counted from its lever's
    first use: ``flooded_read``, :data:`DUNGEON_SETTLE` past the latest
    ``far`` of its scenario ``flushes``; ``dry_read``, as long past the
    latest of that scenario's ``dry`` and ``sweeps``' ``dead``; and
    ``stop``, when the lever is pushed back, the ticks ``flushes`` runs into
    its second flood (its last wait before its last use) past the latest
    ``again``, so the run stops the clock where the record did. The
    grinder's: ``landed_read``, :data:`DUNGEON_SETTLE` past the latest
    ``landed`` of its ``falls``, counted from the last zombie spawned: the
    last mob is counted while it still falls.

    Refused (``NBTError``): a family not vendored, as
    :func:`machine_measures` refuses; a ``flushes`` with no wait before its
    last use of the lever; and a read that would not stand
    :data:`DUNGEON_SETTLE` clear of the flood's ``back`` or of the next
    one's ``again``."""
    tower, grinder = made["tower"], made["grinder"]
    placed, family = tower["placed"], tower["family"]
    scenarios = {s.name: s for s in tower["rule"].scenarios()}
    flushes = scenarios["flushes"]
    spans = _vendored_spans("tower", placed, flushes, family,
                            ("far", "back", "dry", "again"))
    dead = _vendored_spans("tower", placed, scenarios["sweeps"], family,
                           ("dead",))["dead"]
    last = max(i for i, step in enumerate(flushes.steps) if isinstance(step, Use))
    before = flushes.steps[last - 1]
    if not isinstance(before, Wait):
        raise NBTError(f"the tower's scenario flushes uses its lever last after a "
                       f"{type(before).__name__}, and its seeded run waits what the "
                       f"scenario waits there")
    found = {"flooded_read": spans["far"][1] + DUNGEON_SETTLE,
             "dry_read": max(spans["dry"][1], dead[1]) + DUNGEON_SETTLE,
             "stop": spans["again"][1] + before.ticks}
    for read, measure in (("flooded_read", "back"), ("dry_read", "again")):
        if found[read] + DUNGEON_SETTLE > spans[measure][0]:
            raise NBTError(f"fixtures/machines/{family}.json measures the tower's "
                           f"{measure} at {_span_words(spans[measure])} ticks, and its "
                           f"run reads at {found[read]}, which must stand "
                           f"{DUNGEON_SETTLE} or more before it")
    (falls,) = (s for s in grinder["rule"].scenarios() if s.name == "falls")
    landed = _vendored_spans("grinder", grinder["placed"], falls, grinder["family"],
                             ("landed",))["landed"]
    return {"tower": found,
            "grinder": {"landed_read": landed[1] + DUNGEON_SETTLE}}


def _spawned(rule, scenario: str) -> tuple:
    """The ``Spawn`` steps of the ``rule``'s ``scenario``, in order: where
    and as what the game was shown its mobs."""
    (found,) = (s for s in rule.scenarios() if s.name == scenario)
    return tuple(step for step in found.steps if isinstance(step, sc.Spawn))


def _tower_steps(machine, measures, then, counts, ranges, expects,
                 entities_counted) -> None:
    """The tower's steps: eight zombies with no free will spawned on its
    platforms, every :data:`DUNGEON_EVERY`-th of those its scenario
    ``sweeps`` stands on each; the lever used, and at the measures'
    ``flooded_read`` a read ``tower_flooded``, a source at every lane's head
    and level 7 at its end (``--expect``) and every dispenser holding its
    emptied bucket (``--holds-at``); at ``dry_read`` a read ``tower_dry``,
    every one of those cells air, every dispenser untriggered and holding
    its water bucket again, no zombie anywhere in the tower's box
    (``--entities-in``) and :data:`DUNGEON_FLESH` rotten flesh in the chest
    (``--holds-between``); at ``stop`` the lever pushed back. And in the
    last read, the tower at rest: the lever off, the lanes air, every
    dispenser untriggered with its water bucket, the clock's hopper holding
    every item it counts, each hopper of the line empty and the chest
    holding flesh and nothing else. Refused (``NBTError``): the tower
    turned or mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    stood = _spawned(rule, "sweeps")
    for floor in rule.FLOORS:
        platform = [step for step in stood if step.at[1] == floor + 1]
        then += [("spawn", (placed.world_cell(step.at), stock.ZOMBIE, step.nbt,
                            step.free_will)) for step in platform[::DUNGEON_EVERY]]
    flooded, dry = measures["flooded_read"], measures["dry_read"]
    then += [("use", cells["lever"]), ("wait", flooded), ("read", "tower_flooded"),
             ("wait", dry - flooded), ("read", "tower_dry"),
             ("wait", measures["stop"] - dry), ("use", cells["lever"])]
    air = check_state("minecraft:air")
    for role, level in (("heads", 0), ("ends", 7)):
        expects += [("tower_flooded", cell, check_state(f"minecraft:water[level={level}]"))
                    for cell in cells[role]]
    counts += [("tower_flooded", cell, stock.BUCKET, 1) for cell in cells["dispensers"]]
    for name in ("tower_dry", "last"):
        expects += [(name, cell, air) for cell in (*cells["heads"], *cells["ends"])]
        expects += [(name, cell, _herd_state(placed, cell, {"triggered": "false"}))
                    for cell in cells["dispensers"]]
        counts += [(name, cell, stock.WATER_BUCKET, 1) for cell in cells["dispensers"]]
        ranges.append((name, cells["chest"], stock.ROTTEN_FLESH, *DUNGEON_FLESH))
    entities_counted.append(("tower_dry", stock.ZOMBIE, 0, 0, low, high))
    expects.append(("last", cells["lever"],
                    _herd_state(placed, cells["lever"], {"powered": "false"})))
    held = placed.world_block_entities()[cells["clock"]]
    counts.append(("last", cells["clock"], stock.COUNTER, held.count()))
    counts += [("last", cell, None, 0) for cell in cells["hoppers"]]
    ranges.append(("last", cells["chest"], None, *DUNGEON_FLESH))


def _grinder_steps(machine, measures, then, counts, expects, same_blocks,
                   entities_counted) -> None:
    """The grinder's steps: :data:`DUNGEON_DROPPED` zombies with no free will
    spawned in its room, where the first and the last of its scenario
    ``falls`` are; the measures' ``landed_read`` waited and a read
    ``grinder_landed``, in which that many or more, to
    :data:`DUNGEON_MOST`, stand in the window (``--entities-in``) and the
    spawner still in its cell (``--expect``); then every zombie in its box
    taken away (``--then discard``). In the last read its chest and hopper
    hold nothing, and its box is as at first, states and block entities
    (``--same-blocks``), the spawner's among them. Refused (``NBTError``):
    the grinder turned or mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    dropped = _spawned(rule, "falls")
    zombie = next(step for step in dropped
                  if parse_snbt(step.nbt)["id"] == stock.ZOMBIE)
    half = DUNGEON_DROPPED // 2
    then += [("spawn", (placed.world_cell(step.at), stock.ZOMBIE, zombie.nbt,
                        zombie.free_will))
             for step in (*dropped[:half], *dropped[-half:])]
    then += [("wait", measures["landed_read"]), ("read", "grinder_landed"),
             ("discard", (stock.ZOMBIE, low, high))]
    entities_counted.append(("grinder_landed", stock.ZOMBIE, DUNGEON_DROPPED,
                             DUNGEON_MOST, *cells["window"]))
    expects.append(("grinder_landed", cells["spawner"], check_state(DUNGEON_SPAWNER)))
    counts += [("last", cells[role], None, 0) for role in ("hopper", "chest")]
    same_blocks.append(("first", "last", (low, high)))


def dungeon_steps(made, measures) -> SimpleNamespace:
    """The dungeon's run, in the forms the bench's readers give
    (:func:`_then`, :func:`_holds_at`, :func:`_holds_between`,
    :func:`_expects`, :func:`_sames`, :func:`_entities_counted`): ``then``,
    ``counts``, ``ranges``, ``expects``, ``same_blocks`` and
    ``entities_counted`` -- the tower flooded, dried and stopped
    (:func:`_tower_steps`), then the grinder's zombies dropped to its window
    (:func:`_grinder_steps`), in :data:`DUNGEON_AT` order. Refused
    (``NBTError``) as those refuse."""
    found = SimpleNamespace(then=[], counts=[], ranges=[], expects=[],
                            same_blocks=[], entities_counted=[])
    _tower_steps(made["tower"], measures["tower"], found.then, found.counts,
                 found.ranges, found.expects, found.entities_counted)
    _grinder_steps(made["grinder"], measures["grinder"], found.then, found.counts,
                   found.expects, found.same_blocks, found.entities_counted)
    return found


def dungeon_boxes(made) -> list:
    """The boxes of the dungeon's run, each machine's whole box, read at every
    read, in :data:`DUNGEON_AT` order."""
    return [made[label]["box"] for label, _ in DUNGEON_AT]


def dungeon_command(directory, made, measures) -> str:
    """The ``--seeded`` command of the dungeon's run over the world in
    ``directory`` (:func:`dungeon_world` gave ``made``;
    :func:`dungeon_measures` ``measures``): the boxes of
    :func:`dungeon_boxes`; the steps of :func:`dungeon_steps` with their
    ``--holds-at``s, ``--holds-between``s, ``--expect``s, ``--same-blocks``
    and ``--entities-in``s; a last wait of :data:`DUNGEON_LAST_WAIT`;
    vendored at :data:`DUNGEON_VENDOR`. The driver is asked nothing new, and
    no sameness is asked of the tower, whose chest fills.

    Refused (``NBTError``): the run's player (:func:`stand_of`) within
    :data:`DUNGEON_WAKES` of the spawner."""
    boxes = dungeon_boxes(made)
    player, spawner = stand_of(boxes), made["grinder"]["cells"]["spawner"]
    if math.dist(player, spawner) <= DUNGEON_WAKES + 1:
        raise NBTError(f"the run's player would stand at {player}, within "
                       f"{DUNGEON_WAKES} blocks or a step of it of the grinder's "
                       f"spawner at {spawner}: awake, the spawner counts its delay "
                       f"down and may bring a mob between the run's last discard and "
                       f"its last read: move the machines apart")
    steps = dungeon_steps(made, measures)
    words = _then_words(steps.then)
    words += ["--wait", DUNGEON_LAST_WAIT]
    for name, cell, item, count in steps.counts:
        words += ["--holds-at", name, *cell, "any" if item is None else item, count]
    for name, cell, item, low, high in steps.ranges:
        words += ["--holds-between", name, *cell, "any" if item is None else item,
                  low, high]
    for name, cell, state in steps.expects:
        words += ["--expect", name, *cell, str(state)]
    for name, other, (low, high) in steps.same_blocks:
        words += ["--same-blocks", name, other, *low, *high]
    for name, kind, fewest, most, low, high in steps.entities_counted:
        words += ["--entities-in", name, kind, fewest, most, *low, *high]
    words += ["--vendor", DUNGEON_VENDOR]
    return _seeded_command(directory, boxes, *words)


# --------------------------------------------------------------------------
# The foundry's world: an iron farm and two portal gold farms
# --------------------------------------------------------------------------

#: Where each machine of the foundry's world stands, by label, in the order
#: written and worked: the floor block each frame's origin names. None holds
#: dust or a piston, so a verdict covers every site. The portals stand more
#: than 23 blocks apart, further than a piglin goes for an egg
#: (``MoveToBlockGoal``, the egg goal's reach), so each walks after its
#: own; and nothing stands within 8 blocks of the iron farm's room, where a
#: golem could be summoned onto it.
FOUNDRY_AT = (("iron", (-460, 72, 4)),
              ("portal_3", (-510, 72, 4)),
              ("portal_6", (-479, 72, 4)))
#: The rule each label writes, by its catalog name, and its width: the iron
#: farm's one sample, which has none; the portal gold farm at 3, which the
#: catalog samples, and at 6, which it does not.
FOUNDRY_RULES = {"iron": ("IronFarm", None),
                 "portal_3": ("PortalGoldFarm", 3),
                 "portal_6": ("PortalGoldFarm", 6)}
#: The proof each machine is written at, by label.
FOUNDRY_LEVELS = {"iron": "run", "portal_3": "run", "portal_6": "tiled"}
#: The finished air chunks the foundry's world is padded with round the
#: fixture's own: as the herds' world's.
FOUNDRY_PADDING = HERDS_PADDING
#: The clock of the run's nights and of its days. A seeded run's clock
#: stands where it is set, so each is as long as the wait after it.
FOUNDRY_DUSK, FOUNDRY_NOON = 12000, 6000
#: How long a night and a day the run keeps, game ticks, and how many of the
#: pair. In the design's run ``R4`` (2026-12-27) every villager had slept
#: within the 6,000 after dusk; and a night's sleep counts for 24,000 ticks,
#: which the 22,000 of the pair end inside. Two, since about one day in
#: forty gives no golem.
FOUNDRY_NIGHT, FOUNDRY_DAY, FOUNDRY_DAYS = 6000, 16000, 2
#: The iron the two days may leave: one golem's least, and more than a golem
#: every 600 ticks of the whole pair of days would leave at 5 each.
FOUNDRY_IRON = (3, 400)
#: The zombified piglins spawned in each portal, in how many of its columns,
#: the furthest from the egg.
FOUNDRY_PIGLINS, FOUNDRY_COLUMNS = 12, 3
#: How long they are given to walk off, fall and die: the window of the
#: rule's own scenario ``walks``.
FOUNDRY_WALK = 3000
#: The gold nuggets twelve may leave, 0 or 1 each (``loot_table/entities/
#: zombified_piglin``): none at all in one world in 4,096. The least, 1, is
#: also what says that piglins died, since one gone through the portal is not
#: in the box either. The table draws from a ``random_sequence`` of its own
#: and the test server's world seed is 0 (``GameTestServer``, javap 26.4.1),
#: so runs of this world are no fresh samples: six on 2026-12-27 each gave 8
#: nuggets at width 3 and 7 at width 6.
FOUNDRY_NUGGETS = (1, FOUNDRY_PIGLINS)
#: The run's last wait. What the dead leave where no hopper reaches it would
#: be found in the last read as an item the world does not store, by chance;
#: an item 6,000 ticks old is gone (``ItemEntity.tick``, ``LIFETIME``). It
#: outlasts too any golem alive when the villagers are taken away: in ``R4``
#: a golem's iron was in the chest 524 ticks after its summoning at most.
FOUNDRY_LAST_WAIT = 6000 + 40
#: Where the foundry's world's seeded run is vendored, from the repository's
#: root.
FOUNDRY_VENDOR = "fixtures/machines/seeded/foundry.json"


def foundry_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog entry of the rule ``label`` writes
    (:data:`FOUNDRY_RULES`), and the rule -- the iron farm's first sample, or
    a portal gold farm of the width it names. Refused (``NBTError``): a rule
    the catalog has no entry for, or one with no sample."""
    rule_name, width = FOUNDRY_RULES[label]
    entry = next((entry for entry in catalog.RULES if entry.rule == rule_name), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {rule_name}, which the "
                       f"foundry's world writes as its {label}")
    if width is not None:
        return entry, PortalGoldFarm(width)
    found = catalog.samples(entry)
    if not found:
        raise NBTError(f"the catalog has no sample of {rule_name} the foundry's "
                       f"world could write as its {label}")
    return entry, found[0]


def _foundry_cells(label: str, placed, rule) -> dict:
    """The world cells of a placed machine of the foundry's world its seeded
    run names, by role. The iron farm's: ``chest``; and ``room`` and
    ``post``, two corners each, the boxes its villagers and its zombie live
    in. A portal gold farm's: ``chest``; ``egg``; ``portal``, every portal
    cell; and ``columns``, the bottom cells its piglins are spawned in, the
    furthest from the egg first (``PortalGoldFarm.far_corner``)."""
    if FOUNDRY_RULES[label][1] is None:
        def held(cells):
            spots = [placed.world_cell(cell) for cell in cells]
            return (tuple(map(min, zip(*spots))), tuple(map(max, zip(*spots))))
        return {"chest": placed.world_cell(rule.CHEST), "room": held(rule.ROOM),
                "post": held(rule.ZOMBIE_CELLS)}
    across, up, out = rule.far_corner
    return {"chest": placed.world_cell(rule.chest),
            "egg": placed.world_cell(rule.EGG),
            "portal": tuple(placed.world_cell(cell) for cell in rule.portal),
            "columns": tuple(placed.world_cell((across - step, up, out))
                             for step in range(min(rule.width, FOUNDRY_COLUMNS)))}


def foundry_world(directory) -> dict:
    """The foundry's world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, padded with finished
    air chunks (:data:`FOUNDRY_PADDING`) and saved; then, loaded afresh, the
    iron farm and the portal gold farms 3 and 6 wide -- each its rule of
    :func:`foundry_rule` -- written by ``Builder.machine`` at the default
    ``proof=`` on its floor block of :data:`FOUNDRY_AT`, unturned, under its
    label (``name=``), its walk left out; the session finished, and saved.
    No mob is written: the run spawns each.

    Gives ``{label: machine}`` in :data:`FOUNDRY_AT` order, each machine a
    dict: ``label``, ``rule``, ``family`` its catalog family, ``placed`` the
    placed circuit, ``result`` the writer's result, ``box`` the placed
    circuit's box, volume and all, which the run reads at every read, and
    ``cells`` the world cells its seeded run names (:func:`_foundry_cells`).

    Refused as the writer refuses -- a peaceful world, a rule off, a floor of
    the world's a golem could be summoned onto -- and, as an ``NBTError``,
    before anything is written: a machine whose box overlaps another's,
    reaches a chunk the copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`FOUNDRY_LEVELS` names, naming the family to vendor; and anything
    ``finish()`` found: a block the game will not keep, a machine fault, one
    not at rest, and any finding it left not judged. A refusal leaves what
    was made before it in ``directory``, and no machine saved."""
    fault = _not_new(directory, "the foundry's world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: foundry_rule(label) for label, _ in FOUNDRY_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in FOUNDRY_AT]
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*FOUNDRY_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the foundry's world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, at, placed in planned:
        entry, rule = rules[label]
        result = b.machine(placed, walk=False, name=label)
        wanted = FOUNDRY_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"foundry's seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "cells": _foundry_cells(label, placed, rule)}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest),
             *(f"not judged: {fault}" for fault in finished.machines_unjudged)]
    if found:
        raise NBTError("finish() found what a foundry's world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    return made


def _iron_steps(machine, then, ranges, entities_counted) -> None:
    """The iron farm's steps: its zombie and its three villagers spawned as
    its scenario ``nights`` brings them, who have never slept; then
    :data:`FOUNDRY_DAYS` times the clock set to dusk and
    :data:`FOUNDRY_NIGHT` waited, and set to noon and :data:`FOUNDRY_DAY`
    waited; a read ``iron_kept``, three villagers in the room and one zombie
    in its cell (``--entities-in``) and :data:`FOUNDRY_IRON` iron ingots in
    the chest (``--holds-between``); and the four taken away (``--then
    discard``), since the world stores none and the last read finds whatever
    it does not store. Refused (``NBTError``): the farm turned or
    mirrored."""
    label, placed, rule = machine["label"], machine["placed"], machine["rule"]
    _unturned(label, placed)
    cells, (low, high) = machine["cells"], machine["box"]
    brought = [(str(parse_snbt(step.nbt)["id"]), step)
               for step in _spawned(rule, "nights")]
    then += [("spawn", (placed.world_cell(step.at), kind, step.nbt, step.free_will))
             for kind, step in brought]
    for _ in range(FOUNDRY_DAYS):
        then += [("time", FOUNDRY_DUSK), ("wait", FOUNDRY_NIGHT),
                 ("time", FOUNDRY_NOON), ("wait", FOUNDRY_DAY)]
    then.append(("read", "iron_kept"))
    for kind, role in ((stock.VILLAGER, "room"), (stock.ZOMBIE, "post")):
        count = sum(other == kind for other, _ in brought)
        entities_counted.append(("iron_kept", kind, count, count, *cells[role]))
        then.append(("discard", (kind, low, high)))
    ranges.append(("iron_kept", cells["chest"], stock.IRON, *FOUNDRY_IRON))


def _gold_steps(machines, then, ranges, expects, entities_counted) -> None:
    """The portal gold farms' steps, both together: in each,
    :data:`FOUNDRY_PIGLINS` zombified piglins spawned round and round the
    portal's bottom cells furthest from its egg, with their goals and as its
    scenario ``walks`` makes them; :data:`FOUNDRY_WALK` waited; and a read
    ``gold_fallen``, no piglin anywhere in either box (``--entities-in``),
    :data:`FOUNDRY_NUGGETS` gold nuggets in each chest
    (``--holds-between``), and every portal cell and each egg as the world
    stores it (``--expect``). Refused (``NBTError``): a farm turned or
    mirrored."""
    walker = _spawned(PortalGoldFarm(PortalGoldFarm.TWIN_WIDTH), "walks")[0]
    for machine in machines:
        _unturned(machine["label"], machine["placed"])
        columns = machine["cells"]["columns"]
        then += [("spawn", (columns[i % len(columns)], stock.ZOMBIFIED_PIGLIN,
                            walker.nbt, walker.free_will))
                 for i in range(FOUNDRY_PIGLINS)]
    then += [("wait", FOUNDRY_WALK), ("read", "gold_fallen")]
    for machine in machines:
        cells, states = machine["cells"], machine["placed"].world_cells()
        entities_counted.append(("gold_fallen", stock.ZOMBIFIED_PIGLIN, 0, 0,
                                 *machine["box"]))
        ranges.append(("gold_fallen", cells["chest"], stock.GOLD_NUGGET,
                       *FOUNDRY_NUGGETS))
        expects += [("gold_fallen", cell, states[cell].canonical())
                    for cell in (*cells["portal"], cells["egg"])]


def foundry_steps(made) -> SimpleNamespace:
    """The foundry's run, in the forms the bench's readers give
    (:func:`_then`, :func:`_holds_between`, :func:`_expects`,
    :func:`_entities_counted`): ``then``, ``ranges``, ``expects`` and
    ``entities_counted`` -- the iron farm's two days (:func:`_iron_steps`),
    then the piglins of both portals (:func:`_gold_steps`). Refused
    (``NBTError``) as those refuse."""
    found = SimpleNamespace(then=[], ranges=[], expects=[], entities_counted=[])
    _iron_steps(made["iron"], found.then, found.ranges, found.entities_counted)
    _gold_steps([made[label] for label, _ in FOUNDRY_AT if label != "iron"],
                found.then, found.ranges, found.expects, found.entities_counted)
    return found


def foundry_boxes(made) -> list:
    """The boxes of the foundry's run, each machine's whole box, read at every
    read, in :data:`FOUNDRY_AT` order."""
    return [made[label]["box"] for label, _ in FOUNDRY_AT]


def foundry_command(directory, made) -> str:
    """The ``--seeded`` command of the foundry's run over the world in
    ``directory`` (:func:`foundry_world` gave ``made``): the boxes of
    :func:`foundry_boxes`; the steps of :func:`foundry_steps` with their
    ``--holds-between``s, ``--expect``s and ``--entities-in``s; a last wait
    of :data:`FOUNDRY_LAST_WAIT`; vendored at :data:`FOUNDRY_VENDOR`. The
    driver is asked nothing new, and no sameness is asked of any box, since
    each one's chest fills."""
    steps = foundry_steps(made)
    words = _then_words(steps.then)
    words += ["--wait", FOUNDRY_LAST_WAIT]
    for name, cell, item, low, high in steps.ranges:
        words += ["--holds-between", name, *cell, item, low, high]
    for name, cell, state in steps.expects:
        words += ["--expect", name, *cell, str(state)]
    for name, kind, fewest, most, low, high in steps.entities_counted:
        words += ["--entities-in", name, kind, fewest, most, *low, *high]
    words += ["--vendor", FOUNDRY_VENDOR]
    return _seeded_command(directory, foundry_boxes(made), *words)


# --------------------------------------------------------------------------
# The ALUs' world: an arithmetic unit at a width the game ran and at one it
# did not
# --------------------------------------------------------------------------

#: Where each machine of the ALUs' world stands, by label, in the order
#: written and worked: the floor block under its back west corner. The
#: narrower floats over the wider, four rows of air between them, both in the
#: chunks of air :data:`ALU_PADDING` makes at z 16..31, so every cell of a box
#: the machine does not write is air. Neither holds dust or a piston, so a
#: verdict covers every site.
ALU_AT = (("alu of 8", (-496, 72, 16)),
          ("alu of 5", (-496, 82, 16)))
#: How wide each is, by label: 8 bits, which the catalog samples, and 5,
#: which it does not, so that one stands on the tiling.
ALU_BITS = {"alu of 8": 8, "alu of 5": 5}
#: The proof each machine is written at, by label.
ALU_LEVELS = {"alu of 8": "run", "alu of 5": "tiled"}
#: The finished air chunks the ALUs' world is given where the fixture has
#: none: x -32..-26, z 0..2, so each machine has a stored chunk round the
#: chunks it stands in, all in the region ``r.-1.0``, the one file the run
#: seeds.
ALU_PADDING = ((-512, 0, 0), (-401, 0, 47))
#: The prefix of the reads each machine's settings take, by label.
ALU_PREFIXES = {"alu of 8": "alu8", "alu of 5": "alu5"}
#: What each machine is set to in turn, by label: a function of
#: ``Alu.FUNCTIONS`` and its two numbers. At 8 bits a plain sum, a carry the
#: whole way, a borrow the whole way, and the two numbers that share no bit
#: under each bitwise function; at 5 the same carry and borrow and one
#: exclusive or. Then each goes back to its rest.
ALU_SETTINGS = {
    "alu of 8": (("add", 100, 55), ("add", 255, 1), ("subtract", 0, 1),
                 ("and", 170, 85), ("or", 170, 85), ("xor", 170, 85)),
    "alu of 5": (("add", 31, 1), ("subtract", 0, 1), ("xor", 21, 10))}
#: Where the ALUs' seeded run is vendored, from the repository's root.
ALU_VENDOR = "fixtures/machines/seeded/alu.json"


def alu_rule(label: str) -> tuple:
    """``(entry, rule)``: the catalog's entry for ``Alu``, and the unit
    ``label`` writes, :data:`ALU_BITS` wide on stone. Refused
    (``NBTError``): a catalog with no entry for it."""
    entry = next((entry for entry in catalog.RULES if entry.rule == Alu.__name__), None)
    if entry is None:
        raise NBTError(f"the catalog has no entry for {Alu.__name__}, which the ALUs' "
                       f"world writes as its {label}")
    return entry, Alu(ALU_BITS[label])


def alu_world(directory) -> dict:
    """The ALUs' world, made in ``directory``, which must not be there or
    must be an empty directory (``NBTError`` otherwise):
    ``fixtures/v26_4_1/``'s ``level.dat`` and region, finished air chunks
    made where it has none (:data:`ALU_PADDING`), and saved; then, loaded
    afresh, each unit of :data:`ALU_AT` -- its rule of :func:`alu_rule` --
    written by ``Builder.machine`` at the default ``proof=`` on its floor
    block, unturned, under its label (``name=``), its walk left out (the walk
    to the levers is the hand test's question); the session finished, and
    saved.

    Gives ``{label: machine}`` in :data:`ALU_AT` order, each machine a dict:
    ``label``, ``rule``, ``family`` its catalog family, ``placed`` the placed
    circuit, ``result`` the writer's result, ``box`` the placed circuit's
    box, ``read`` the box round its lamps, which the run reads at every read,
    its whole box only at ``first`` and ``last``, and ``cells`` the world
    cells its seeded run names: ``levers`` and ``lamps``, each ``{name:
    cell}`` in the rule's order.

    Refused as the writer refuses and, as an ``NBTError``, before anything is
    written: a machine whose box overlaps the other's, reaches a chunk the
    copy does not store or holds anything but air there
    (:func:`_check_sites`); then a machine written at another level than
    :data:`ALU_LEVELS` names, naming the family to vendor; and anything
    ``finish()`` found: a block the game will not keep, a machine fault, one
    not at rest, and any finding it left not judged, since the static checks
    judge a unit whole. A refusal leaves what was made before it in
    ``directory``, and no machine saved."""
    fault = _not_new(directory, "the ALUs' world")
    if fault is not None:
        raise NBTError(fault)
    rules = {label: alu_rule(label) for label, _ in ALU_AT}
    planned = [(label, at, rules[label][1].at(*at)) for label, at in ALU_AT]
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(os.path.join(_MODERN, "level.dat"),
                    os.path.join(directory, "level.dat"))
    shutil.copyfile(os.path.join(_MODERN, "r.-1.0.mca"),
                    os.path.join(region, "r.-1.0.mca"))
    save = MinecraftSave.load(directory)
    save.create_chunks(*ALU_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    _check_sites(save, planned, "the ALUs' world")
    b = Builder(save, dimension=OVERWORLD)
    made = {}
    for label, _, placed in planned:
        entry, rule = rules[label]
        result = b.machine(placed, walk=False, name=label)
        wanted = ALU_LEVELS[label]
        if result.proof.level != wanted:
            raise NBTError(f"the {label} machine was written at {result.proof}, and the "
                           f"ALUs' seeded run asks it of the game only written at "
                           f"{wanted}: vendor its family first (python "
                           f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                           f"--family {entry.family})")
        cells = {role: {name: placed.world_cell(cell) for name, cell in named.items()}
                 for role, named in (("levers", rule.levers), ("lamps", rule.lamps))}
        made[label] = {"label": label, "rule": rule, "family": entry.family,
                       "placed": placed, "result": result, "box": placed.box(),
                       "read": _lamps_box(tuple(cells["lamps"].values())),
                       "cells": cells}
    finished = b.finish()
    found = [*(f"the game will not keep {fault}" for fault in finished.unsupported),
             *(f"a machine fault: {fault}" for fault in finished.machines),
             *(f"not at rest: {fault}" for fault in finished.machines_not_at_rest),
             *(f"not judged: {fault}" for fault in finished.machines_unjudged)]
    if found:
        raise NBTError("finish() found what an ALUs' world must not hold: "
                       + "; ".join(str(line) for line in found))
    save.save()
    return made


def _alu_settings(machine) -> list:
    """``[(thrown, lit), ...]`` of ``machine``'s run: for each of its
    :data:`ALU_SETTINGS` and then its rest, as it is laid, the levers that
    differ from the setting before, by name in the rule's order, and
    ``{lamp: bool}`` the rule says the setting shows (``Alu.shown``)."""
    rule, states = machine["rule"], machine["placed"].world_cells()
    levers = machine["cells"]["levers"]
    rest = before = frozenset(name for name, cell in levers.items()
                              if states[cell].properties["powered"] == "true")
    asked = [rule.setting(*setting) for setting in ALU_SETTINGS[machine["label"]]]
    found = []
    for on in asked + [rest]:
        a, b = (sum(1 << bit for bit in range(rule.bits) if f"{number}{bit}" in on)
                for number in "ab")
        shown = rule.shown(a, b, sub="sub" in on, carry="carry" in on,
                           xor="xor" in on, and_="and" in on)
        lit = {f"r{bit}": bool(shown.answer >> bit & 1) for bit in range(rule.bits)}
        lit.update(carry=shown.carry, zero=shown.zero)
        found.append(([name for name in levers if name in on ^ before], lit))
        before = on
    return found


def _alu_burnout(machine, settings) -> None:
    """Refuse (``NBTError``) ``settings``, :func:`_alu_settings`' of
    ``machine``, where ``logic.turnoffs`` replays them to a torch going out
    often enough to burn out, or to a read before every lamp has settled."""
    rule, label = machine["rule"], machine["label"]
    wait = rule.settle(rule.bits)
    counted = logic.turnoffs(rule.circuit(),
                             [([rule.levers[name] for name in thrown], wait)
                              for thrown, _ in settings])
    if counted.worst >= logic.BURNOUT:
        raise NBTError(f"the {label}'s run puts a torch out {counted.worst} times in "
                       f"{logic.BURNOUT_TICKS} ticks, and the game burns one out at "
                       f"{logic.BURNOUT}")
    if counted.unsettled:
        raise NBTError(f"the {label}'s run reads its lamps {wait} ticks after setting "
                       f"{counted.unsettled[0] + 1}, before they have settled")


def alu_steps(made) -> tuple:
    """``(then, expects, same)`` of the ALUs' run, each machine of
    :data:`ALU_AT` worked in turn: for each of its :data:`ALU_SETTINGS` and
    then its rest, every lever that differs used, one ``--then use`` after
    another with no wait between, so the driver throws them in one tick;
    ``Alu.settle`` of its width waited, the rule's own; and every lamp read
    as the rule says the setting shows, under its :data:`ALU_PREFIXES` and
    the setting's number; then every box held to ``first`` at ``last``, each
    machine whole. Every read between asks the lamps alone, which lie in the
    box :func:`alu_world` names ``read``. Refused (``NBTError``): a machine
    turned or mirrored, and steps that would burn out a torch or read a lamp
    too soon (:func:`_alu_burnout`)."""
    then, expects = [], []
    for label, _ in ALU_AT:
        machine = made[label]
        _unturned(label, machine["placed"])
        rule, cells = machine["rule"], machine["cells"]
        settings = _alu_settings(machine)
        _alu_burnout(machine, settings)
        for count, (thrown, lit) in enumerate(settings, 1):
            name = f"{ALU_PREFIXES[label]}_{count}"
            then += [("use", cells["levers"][lever]) for lever in thrown]
            then += [("wait", rule.settle(rule.bits)), ("read", name)]
            expects += [(name, cells["lamps"][lamp],
                         _lamp_text(machine, cells["lamps"][lamp], on))
                        for lamp, on in lit.items()]
    boxes, ends = alu_boxes(made)
    return then, expects, [("first", "last", box) for box in boxes + ends]


def alu_boxes(made) -> tuple:
    """``(boxes, ends)`` of the ALUs' run: the box round each machine's lamps,
    read at every read, in :data:`ALU_AT` order, and each machine's whole
    box, read only at ``first`` and ``last`` (``--box-ends``)."""
    return ([made[label]["read"] for label, _ in ALU_AT],
            [made[label]["box"] for label, _ in ALU_AT])


def alu_command(directory, made) -> str:
    """The ``--seeded`` command of the ALUs' run over the world in
    ``directory`` (:func:`alu_world` gave ``made``): the boxes of
    :func:`alu_boxes`; the steps of :func:`alu_steps` with their expectations
    and sameness; a last wait of :data:`SEEDED_WAIT`; vendored at
    :data:`ALU_VENDOR`. Every wait is the rule's own figure, none a vendored
    measure, and the driver is asked nothing new."""
    then, expects, same = alu_steps(made)
    boxes, ends = alu_boxes(made)
    words = _then_words(then)
    words += ["--wait", SEEDED_WAIT]
    for name, cell, text in expects:
        words += ["--expect", name, *cell, text]
    for name, other, (low, high) in same:
        words += ["--same", name, other, *low, *high]
    words += ["--vendor", ALU_VENDOR]
    return _seeded_command(directory, boxes, *words, ends=ends)


# --------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------
#
# tests/test_machine.py holds the command ``proof_of`` prints to run a bench
# file's verdict again to this command line: it parses that command with
# ``_parser``, checks it with ``_check_arguments`` and reads its frame with
# ``_frame_of``, each by name, so a rename of any of the three, or a change
# to what one takes or gives, goes together with that test.


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("world", nargs="?", help="a world folder (a copy)")
    parser.add_argument("--box", nargs=6, type=int, action="append",
                        metavar=("X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="the box to read; with --seeded, each box to read")
    parser.add_argument("--box-ends", nargs=6, type=int, action="append",
                        metavar=("X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="with --seeded: a box read whole only at the first "
                             "and the last reads, after every --box; a 'read NAME' "
                             "between reads the --box boxes alone")
    parser.add_argument("--frame", nargs=4, metavar=("X", "Y", "Z", "FACING"),
                        help="the frame the box was written by")
    parser.add_argument("--mirrored", action="store_true",
                        help="with --frame: the frame is mirrored")
    parser.add_argument("--schematic", help="a schematic file to bench in place "
                                            "of a world box")
    parser.add_argument("--scenario", nargs="+", action="extend", default=[],
                        metavar="FILE", help="scenario files (default: idle)")
    parser.add_argument("--frames", choices=("identity", "all"), default="identity",
                        help="the read frame alone, or all eight")
    parser.add_argument("--site", nargs=3, type=int, metavar=("X", "Y", "Z"),
                        help="the frame origin the layout will stand at")
    parser.add_argument("--name", help=f"the rule its cases are named by "
                                       f"(default {DEFAULT_NAME})")
    parser.add_argument("--dimension", help="the dimension the box stands in")
    parser.add_argument("--record", metavar="OUT", help="write a bench file of "
                                                        "the passes")
    parser.add_argument("--repro", metavar="DIR",
                        help="where to write a disagreement's reproduction")
    parser.add_argument("--version", default=proven.GAME_VERSION,
                        help="an installed game version")
    parser.add_argument("--quick", action="store_true",
                        help="one launch, one repeat, sixteen classes; records "
                             "nothing")
    parser.add_argument("--dry-run", action="store_true",
                        help="read and plan, run nothing, write nothing")
    parser.add_argument("--keep", action="store_true",
                        help="keep the harness's work directories")
    parser.add_argument("--seeded", action="store_true",
                        help="seed the world's files into the test world and "
                             "read every --box back in place")
    parser.add_argument("--put", nargs="+", action="append", default=[],
                        metavar="X Y Z ITEM COUNT [SLOT]",
                        help="with --seeded: a player's put, after the first reads")
    parser.add_argument("--wait", type=int, default=None,
                        help=f"with --seeded: ticks after the puts "
                             f"(default {SEEDED_WAIT})")
    parser.add_argument("--holds", nargs=5, action="append", default=[],
                        metavar=("X", "Y", "Z", "ITEM", "COUNT"),
                        help="with --seeded: a container's count in the last "
                             "snapshot, ITEM 'any' for every item")
    parser.add_argument("--then", nargs="+", action="append", default=[],
                        metavar="STEP",
                        help="with --seeded: after the puts, in the order given: "
                             "'use X Y Z' (a lever pulled), 'wait N' (ticks), "
                             "'read NAME' (a snapshot and an entity read of each box), "
                             "'time N' (the overworld clock set) or 'grow X0 Y0 Z0 X1 "
                             "Y1 Z1 TICKS [X Y Z BLOCK]' (the box random-ticked once a "
                             "tick from the next one, ending TICKS ticks after the step "
                             "as a wait of TICKS ends, TICKS - 1 random ticks, or once "
                             "the cell holds BLOCK; beside the steps after it) or "
                             "'press X Y Z' (the button there pressed, held as long "
                             "as it holds itself and let go, through a lever stood "
                             "in its place) or 'drop X Y Z ITEM COUNT' (one item "
                             "entity of COUNT of ITEM set at rest at the cell's "
                             "floor center) or 'spawn X Y Z TYPE [NBT] "
                             f"[{NO_FREE_WILL}]' (one entity of TYPE spawned at the "
                             "cell's floor center, from NBT, with no free will "
                             f"where {NO_FREE_WILL} is said) or 'discard TYPE X0 Y0 "
                             "Z0 X1 Y1 Z1' (every entity of TYPE meeting the box "
                             "taken out of the level) or 'place X Y Z STATE' (the "
                             "state written at the cell with a full update)")
    parser.add_argument("--holds-at", nargs=6, action="append", default=[],
                        metavar=("NAME", "X", "Y", "Z", "ITEM", "COUNT"),
                        help="with --seeded: a container's count in the read NAME, "
                             "ITEM 'any' for every item")
    parser.add_argument("--holds-between", nargs=7, action="append", default=[],
                        metavar=("NAME", "X", "Y", "Z", "ITEM", "LOW", "HIGH"),
                        help="with --seeded: a container's count in the read NAME, "
                             "LOW to HIGH, both counted, ITEM 'any' for every item: "
                             "a count that is chance")
    parser.add_argument("--expect", nargs=5, action="append", default=[],
                        metavar=("NAME", "X", "Y", "Z", "STATE"),
                        help="with --seeded: the cell holds that block in the read "
                             "NAME, each property STATE names as named")
    parser.add_argument("--same", nargs=8, action="append", default=[],
                        metavar=("NAME", "OTHER", "X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="with --seeded: the box, one of the --box boxes, the same "
                             "in the reads NAME and OTHER, cell for cell, block "
                             "entities and entities with them")
    parser.add_argument("--same-blocks", nargs=8, action="append", default=[],
                        metavar=("NAME", "OTHER", "X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="with --seeded: as --same, its states and block entities "
                             "alone, its entities left to the first and last reads' "
                             "rule, --entity-at and --mover")
    parser.add_argument("--entity-at", nargs="+", action="append", default=[],
                        metavar="NAME X Y Z TYPE [resting] [PATH=VALUE]",
                        help="with --seeded: in the read NAME exactly one entity of "
                             "TYPE has its Pos in the cell, wherever in it, its "
                             "horizontal Motion none where 'resting' is said, and "
                             "each dotted NBT path holding its value")
    parser.add_argument("--entity-in", nargs=8, action="append", default=[],
                        metavar=("NAME", "TYPE", "X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="with --seeded: in the read NAME exactly one entity of "
                             "TYPE has its Pos in the box, wherever in it")
    parser.add_argument("--entities-in", nargs=10, action="append", default=[],
                        metavar=("NAME", "TYPE", "LOW", "HIGH", "X0", "Y0", "Z0", "X1",
                                 "Y1", "Z1"),
                        help="with --seeded: in the read NAME LOW to HIGH entities of "
                             "TYPE, both counted, have their Pos in the box, "
                             "wherever in it")
    parser.add_argument("--mover", nargs=7, action="append", default=[],
                        metavar=("TYPE", "X", "Y", "Z", "X2", "Y2", "Z2"),
                        help="with --seeded: the entity of TYPE the world stores in "
                             "the first cell is found, in the last read, in the "
                             "second, reading as it was stored")
    parser.add_argument("--emptied", nargs=4, action="append", default=[],
                        metavar=("TYPE", "X", "Y", "Z"),
                        help="with --seeded: the container entity of TYPE the world "
                             "stores in the cell is held at first as stored, and at "
                             "last by its kind and its place -- its own cell, or "
                             "--mover's -- holding nothing")
    parser.add_argument("--vendor", metavar="PATH",
                        help="with --seeded: write the result less its timings")
    parser.add_argument("--make-seeded", metavar="DIR",
                        help="make the seeded world in DIR, a new directory, and "
                             "print the --seeded command that runs it")
    parser.add_argument("--away", action="store_true",
                        help="with --make-seeded: stand the frame-and-cart "
                             "sample's entities away from rest")
    parser.add_argument("--make-slices", metavar="DIR",
                        help="make the slices' world in DIR, a new directory, and "
                             "print the --seeded command that puts them to work in place")
    parser.add_argument("--make-machines", metavar="DIR",
                        help="make the machines' world in DIR, a new directory, and "
                             "print the --seeded command that puts the item sorter "
                             "and the piston door to work in place")
    parser.add_argument("--make-clocks", metavar="DIR",
                        help="make the clocks' world in DIR, a new directory, and "
                             "print the --seeded command that puts the lights and "
                             "clocks to work in place, by day and then by night")
    parser.add_argument("--make-doors", metavar="DIR",
                        help="make the doors' world in DIR, a new directory, and "
                             "print the --seeded command that puts the hatch, the "
                             "hidden door, the 3x3 door and the lock to work in place")
    parser.add_argument("--make-farms", metavar="DIR",
                        help="make the farms' world in DIR, a new directory, and "
                             "print the --seeded command that puts the smelter array, "
                             "the cane farm and the pumpkin farm to work in place")
    parser.add_argument("--make-flyers", metavar="DIR",
                        help="make the flyers' world in DIR, a new directory, through "
                             "a worksite's builder, and print the --seeded command "
                             "that flies the two flying machines and sets the "
                             "seven-segment display in place")
    parser.add_argument("--make-passages", metavar="DIR",
                        help="make the passages' world in DIR, a new directory, and "
                             "print the --seeded command that puts the Jeb door, the "
                             "vault door, the painting door, the book key's door and a "
                             "lamp of the book key's at a wrong page to work in place")
    parser.add_argument("--make-memories", metavar="DIR",
                        help="make the memories' world in DIR, a new directory, and "
                             "print the --seeded command that presses the flip-flop "
                             "and the latch row, writes and reads the RAM and sets "
                             "the calculator in place")
    parser.add_argument("--make-lifts", metavar="DIR",
                        help="make the lifts' world in DIR, a new directory, through "
                             "a worksite's builder, and print the --seeded command "
                             "that rides the two piston elevators between their "
                             "floors by their buttons and shuts and opens the 4x4 "
                             "piston door in place")
    parser.add_argument("--make-shows", metavar="DIR",
                        help="make the shows' world in DIR, a new directory, and "
                             "print the --seeded command that plays the note "
                             "sequencer, fires the firework show twice and grows and "
                             "cuts the bamboo farm twice in place")
    parser.add_argument("--make-harvests", metavar="DIR",
                        help="make the harvests' world in DIR, a new directory, and "
                             "print the --seeded command that lifts a stack up each "
                             "of the two dropper elevators and cuts each of the two "
                             "piston harvesters in place")
    parser.add_argument("--make-cargo", metavar="DIR",
                        help="make the cargo world in DIR, a new directory, and "
                             "print the --seeded command that sends the two unload "
                             "stations' and the two storage halls' loaded carts by "
                             "their buttons and asks each come home empty in place")
    parser.add_argument("--make-streams", metavar="DIR",
                        help="make the streams' world in DIR, a new directory, and "
                             "print the --seeded command that feeds the two item "
                             "streams and the two bubble lifts a stack each and "
                             "counts what reaches each chest in place")
    parser.add_argument("--make-floods", metavar="DIR",
                        help="make the floods' world in DIR, a new directory, and "
                             "print the --seeded command that floods and drains the "
                             "water harvest field and counts its chest, and rides "
                             "each of the two bubble elevators up and down with a "
                             "spawned rider in place")
    parser.add_argument("--make-herds", metavar="DIR",
                        help="make the herds' world in DIR, a new directory, and "
                             "print the --seeded command that feeds the chicken "
                             "cooker and cooks a chick in it, stocks the cramming "
                             "pen past its count and counts the herd, and shears "
                             "the shear station's sheep in place")
    parser.add_argument("--make-grove", metavar="DIR",
                        help="make the grove's world in DIR, a new directory, and "
                             "print the --seeded command that fills the honey "
                             "station's hive twice and counts its comb, and grows "
                             "two birches in the tree farm and reads each felled "
                             "into the rack in place")
    parser.add_argument("--make-dungeon", metavar="DIR",
                        help="make the dungeon's world in DIR, a new directory, and "
                             "print the --seeded command that floods the mob tower "
                             "over eight zombies and counts their flesh, and drops "
                             "six zombies down the spawner grinder and counts them "
                             "at its window in place")
    parser.add_argument("--make-foundry", metavar="DIR",
                        help="make the foundry's world in DIR, a new directory, and "
                             "print the --seeded command that keeps the iron farm's "
                             "villagers through two nights and counts its iron, and "
                             "walks twelve piglins off each of the two portal gold "
                             "farms' beams and counts their gold in place")
    parser.add_argument("--make-alu", metavar="DIR",
                        help="make the ALUs' world in DIR, a new directory, and "
                             "print the --seeded command that sets the two "
                             "arithmetic units, 8 bits wide and 5, to sums, "
                             "differences and bitwise answers and reads every lamp "
                             "in place")
    parser.add_argument("--make-stalls", metavar="DIR",
                        help="make the stalls' world in DIR, a new directory, and "
                             "print the --seeded command that sends the two cart "
                             "stations' carts by their buttons and asks every "
                             "villager of the two trading halls its profession in "
                             "place")
    return parser


def _refused(lines) -> int:
    for line in lines:
        print(f"refused: {line}")
    print("nothing run, nothing written")
    return 2


def _frame_of(args, low) -> Frame:
    """The frame the box is read in: ``--frame``'s, else ``Frame((x0, y0 -
    1, z0))`` facing south."""
    if args.frame is None:
        return Frame((low[0], low[1] - 1, low[2]))
    x, y, z, facing = args.frame
    try:
        origin = (int(x), int(y), int(z))
    except ValueError:
        raise NBTError(f"--frame takes X Y Z FACING, three whole numbers and a "
                       f"facing, not {' '.join(args.frame)}") from None
    if facing not in FACINGS:
        raise NBTError(f"--frame's facing is one of {', '.join(FACINGS)}, not "
                       f"{facing!r}")
    return Frame(origin, facing, mirrored=args.mirrored)


def _checked_item(text: str, what: str):
    if text == "any":
        return None
    return iteminfo.check_item(text)


def _whole_number(text: str, what: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise NBTError(f"{what} is a whole number, not {text!r}") from None


def _puts(values) -> list:
    found = []
    for given in values:
        if len(given) not in (5, 6):
            raise NBTError(f"--put takes X Y Z ITEM COUNT [SLOT], not "
                           f"{' '.join(given)}")
        cell = tuple(_whole_number(v, "--put's cell") for v in given[:3])
        item = iteminfo.check_item(given[3])
        count = _whole_number(given[4], "--put's count")
        slot = _whole_number(given[5], "--put's slot") if len(given) == 6 else 0
        if not 1 <= count <= iteminfo.stack_size(item):
            raise NBTError(f"--put: count is 1 to {iteminfo.stack_size(item)} for "
                           f"{item}, a stack of it holding that many, not {count}")
        if not 0 <= slot <= 255:
            raise NBTError(f"--put: slot is 0 to 255, not {slot}")
        found.append((cell, item, count, slot))
    return found


def _holds(values) -> list:
    found = []
    for given in values:
        cell = tuple(_whole_number(v, "--holds' cell") for v in given[:3])
        item = _checked_item(given[3], "--holds")
        count = _whole_number(given[4], "--holds' count")
        if count < 0:
            raise NBTError(f"--holds: a count is 0 or more, not {count}")
        found.append((cell, item, count))
    return found


#: What a read's name is: a snapshot is named ``<name>_<i>``.
_READ_NAME = "a letter, then letters, digits and underscores"


def _read_name(text: str) -> bool:
    return (bool(text) and text[0].isascii() and text[0].islower()
            and all(c.isascii() and (c.islower() or c.isdigit() or c == "_")
                    for c in text))


def _then(values, parser) -> list:
    """``--then`` steps as :func:`seeded_steps` takes them, in the order
    given; a malformed one is a parser error, as is a read named as the
    run's own first or last read, or twice, a drop of an item the game
    lacks or of more than a stack of it (:func:`drop_step`), a spawn of a
    type :func:`spawn_step` refuses or with NBT it refuses, and a discard
    of a type :func:`discard_step` refuses, and a place of a state
    :func:`place_step` refuses, each named -- a place of a beehive passes
    here, whatever stands at its cell, which :func:`run_seeded` asks the
    world (:func:`placed_hives`). A spawn's words are
    ``X Y Z TYPE [NBT] [no-free-will]``, read from the end: the last word
    :data:`NO_FREE_WILL` or not, then NBT where one word is left after
    TYPE."""
    found = []
    named = set()
    for given in values:
        verb, rest = given[0], given[1:]
        shown = " ".join(given)
        if verb == "use":
            if len(rest) != 3:
                parser.error(f"--then use takes X Y Z, the lever's cell, not {shown}")
            try:
                found.append(("use", tuple(int(v) for v in rest)))
            except ValueError:
                parser.error(f"--then use takes X Y Z, three whole numbers, not {shown}")
        elif verb == "wait":
            if len(rest) != 1:
                parser.error(f"--then wait takes N, a number of ticks, not {shown}")
            try:
                ticks = int(rest[0])
            except ValueError:
                parser.error(f"--then wait takes N, a whole number of ticks, not {shown}")
            if ticks < 1:
                parser.error(f"--then wait is 1 tick or more, not {ticks}")
            found.append(("wait", ticks))
        elif verb == "read":
            if len(rest) != 1:
                parser.error(f"--then read takes NAME, the read's name, not {shown}")
            name = rest[0]
            if not _read_name(name):
                parser.error(f"--then read: a read's name is {_READ_NAME}, not "
                             f"{name!r}")
            if name in SEEDED_READS:
                parser.error(f"--then read: first and last are the seeded run's own "
                             f"reads, taken whatever the steps; name another, not "
                             f"{name!r}")
            if name in named:
                parser.error(f"--then read: the read {name!r} is named twice")
            named.add(name)
            found.append(("read", name))
        elif verb == "time":
            if len(rest) != 1:
                parser.error(f"--then time takes N, the clock in game ticks, not {shown}")
            try:
                clock = int(rest[0])
            except ValueError:
                parser.error(f"--then time takes N, a whole number of game ticks, not "
                             f"{shown}")
            if not TIME_RANGE[0] <= clock <= TIME_RANGE[1]:
                parser.error(f"--then time is {TIME_RANGE[0]} to {TIME_RANGE[1]} game "
                             f"ticks, not {clock}")
            found.append(("time", clock))
        elif verb == "grow":
            if len(rest) not in (7, 11):
                parser.error(f"--then grow takes X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK], "
                             f"the box, its ticks and the cell and block it stops at, "
                             f"not {shown}")
            try:
                numbers = [int(v) for v in rest[:7] + rest[7:10]]
            except ValueError:
                parser.error(f"--then grow takes whole numbers for its box, its ticks "
                             f"and the cell it stops at, not {shown}")
            until = None if len(rest) == 7 else (tuple(numbers[7:10]), rest[10])
            value = (tuple(numbers[:3]), tuple(numbers[3:6]), numbers[6], until)
            try:
                _grow_step(value)
            except NBTError as error:
                parser.error(f"--then grow: {error}")
            found.append(("grow", (*_box(value[0], value[1]), value[2], until)))
        elif verb == "press":
            if len(rest) != 3:
                parser.error(f"--then press takes X Y Z, the button's cell, not {shown}")
            try:
                found.append(("press", tuple(int(v) for v in rest)))
            except ValueError:
                parser.error(f"--then press takes X Y Z, three whole numbers, not "
                             f"{shown}")
        elif verb == "drop":
            if len(rest) != 5:
                parser.error(f"--then drop takes X Y Z ITEM COUNT, the cell, the item "
                             f"and how many, not {shown}")
            try:
                numbers = [int(v) for v in (*rest[:3], rest[4])]
            except ValueError:
                parser.error(f"--then drop takes whole numbers for its cell and its "
                             f"count, not {shown}")
            value = (tuple(numbers[:3]), rest[3], numbers[3])
            try:
                drop_step(value)
                # The item as its whole id, as the step names it.
                item = iteminfo.check_item(value[1])
            except NBTError as error:
                parser.error(f"--then drop: {error}")
            found.append(("drop", (value[0], item, value[2])))
        elif verb == "spawn":
            free_will = not (rest and rest[-1] == NO_FREE_WILL)
            words = rest if free_will else rest[:-1]
            if len(words) not in (4, 5):
                parser.error(f"--then spawn takes X Y Z TYPE [NBT] [{NO_FREE_WILL}], "
                             f"the cell, the entity type, its SNBT and whether it "
                             f"spawns with no free will, not {shown}")
            try:
                cell = tuple(int(v) for v in words[:3])
            except ValueError:
                parser.error(f"--then spawn takes whole numbers for its cell, not "
                             f"{shown}")
            text = words[4] if len(words) == 5 else None
            try:
                step = spawn_step((cell, words[3], text, free_will))
            except NBTError as error:
                parser.error(f"--then spawn: {error}")
            found.append(("spawn", (cell, step["type"], text, free_will)))
        elif verb == "discard":
            if len(rest) != 7:
                parser.error(f"--then discard takes TYPE X0 Y0 Z0 X1 Y1 Z1, the entity "
                             f"type and the box, not {shown}")
            try:
                numbers = [int(v) for v in rest[1:]]
            except ValueError:
                parser.error(f"--then discard takes whole numbers for its box, not "
                             f"{shown}")
            try:
                step = discard_step((rest[0], tuple(numbers[:3]), tuple(numbers[3:])))
            except NBTError as error:
                parser.error(f"--then discard: {error}")
            found.append(("discard", (step["type"], tuple(step["from"]),
                                      tuple(step["to"]))))
        elif verb == "place":
            if len(rest) != 4:
                parser.error(f"--then place takes X Y Z STATE, the cell and the block "
                             f"state written there, not {shown}")
            try:
                cell = tuple(int(v) for v in rest[:3])
            except ValueError:
                parser.error(f"--then place takes whole numbers for its cell, not "
                             f"{shown}")
            try:
                step = place_step((cell, rest[3]), hives=(cell,))
            except NBTError as error:
                parser.error(f"--then place: {error}")
            found.append(("place", (cell, step["state"])))
        else:
            parser.error(f"--then is 'use X Y Z', 'wait N', 'read NAME', 'time N', "
                         f"'grow X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]', 'press X Y "
                         f"Z', 'drop X Y Z ITEM COUNT', 'spawn X Y Z TYPE [NBT] "
                         f"[{NO_FREE_WILL}]' or 'discard TYPE X0 Y0 Z0 X1 Y1 Z1', "
                         f"not {shown}")
    return found


def _holds_at(values, names, parser) -> list:
    """``--holds-at`` quadruples ``(name, cell, item, count)``, ``item``
    None for ``any``. A read the run does not take is a parser error; an
    item the game does not have, or a count below 0, is refused."""
    found = []
    for name, *given in values:
        if name not in names:
            parser.error(f"--holds-at names the read {name!r}, which the run does not "
                         f"take: its reads are {', '.join(names)}")
        ((cell, item, count),) = _holds([given])
        found.append((name, cell, item, count))
    return found


def _holds_between(values, names, parser) -> list:
    """``--holds-between`` quintuples ``(name, cell, item, low, high)``,
    ``item`` None for ``any``: a count held to the range ``low`` to
    ``high``, both counted. A read the run does not take is a parser error;
    an item the game does not have, a bound that is no whole number, a low
    bound below 0 and a high one below the low are refused."""
    found = []
    for name, *given in values:
        if name not in names:
            parser.error(f"--holds-between names the read {name!r}, which the run does "
                         f"not take: its reads are {', '.join(names)}")
        cell = tuple(_whole_number(v, "--holds-between's cell") for v in given[:3])
        item = _checked_item(given[3], "--holds-between")
        low = _whole_number(given[4], "--holds-between's low count")
        high = _whole_number(given[5], "--holds-between's high count")
        if not 0 <= low <= high:
            raise NBTError(f"--holds-between: a range is LOW to HIGH, 0 or more and the "
                           f"high one no lower than the low, not {low} to {high}")
        found.append((name, cell, item, low, high))
    return found


def _expects(values, names, parser) -> list:
    """``--expect`` triples ``(name, cell, state)``. A read the run does not
    take is a parser error; a state the game does not have is refused
    (``check_state``)."""
    found = []
    for name, x, y, z, text in values:
        if name not in names:
            parser.error(f"--expect names the read {name!r}, which the run does not "
                         f"take: its reads are {', '.join(names)}")
        cell = tuple(_whole_number(v, "--expect's cell") for v in (x, y, z))
        found.append((name, cell, check_state(text)))
    return found


def _sames(values, names, parser, option: str = "--same") -> list:
    """``--same`` (or ``--same-blocks``, ``option``) triples ``(name,
    other, box)``. A read the run does not take, or one read named twice,
    is a parser error."""
    found = []
    for given in values:
        name, other = given[:2]
        for word in (name, other):
            if word not in names:
                parser.error(f"{option} names the read {word!r}, which the run does not "
                             f"take: its reads are {', '.join(names)}")
        if name == other:
            parser.error(f"{option} compares two reads, not {name!r} with itself")
        corners = [_whole_number(v, f"{option}'s box") for v in given[2:]]
        found.append((name, other, _box(corners[:3], corners[3:])))
    return found


#: The word of an ``--entity-at`` that asks the entity resting.
RESTING = "resting"


def _entities_at(values, names, parser) -> list:
    """``--entity-at`` quintuples ``(name, cell, kind, resting, paths)``,
    ``paths`` ``((path, value), ...)`` in the order given. A read the run
    does not take, fewer than NAME X Y Z TYPE, a word after TYPE that is
    neither ``resting`` nor ``PATH=VALUE`` with a path of dotted keys, and
    ``resting`` or a path named twice are parser errors; an entity type
    the game does not save is refused (``iteminfo.check_entity``)."""
    found = []
    for given in values:
        shown = " ".join(given)
        if len(given) < 5:
            parser.error(f"--entity-at takes NAME X Y Z TYPE [resting] "
                         f"[PATH=VALUE ...], not {shown}")
        name, *corner = given[:4]
        if name not in names:
            parser.error(f"--entity-at names the read {name!r}, which the run does "
                         f"not take: its reads are {', '.join(names)}")
        cell = tuple(_whole_number(v, "--entity-at's cell") for v in corner)
        kind = iteminfo.check_entity(given[4])
        resting = False
        paths = []
        for word in given[5:]:
            if word == RESTING:
                if resting:
                    parser.error(f"--entity-at names {RESTING} twice: {shown}")
                resting = True
                continue
            path, equals, value = word.partition("=")
            if not equals or not path or any(not part for part in path.split(".")):
                parser.error(f"--entity-at: after TYPE comes {RESTING} or PATH=VALUE, "
                             f"a path of dotted keys and the value at it, not {word!r}")
            if path in (seen for seen, _ in paths):
                parser.error(f"--entity-at names the path {path} twice: {shown}")
            paths.append((path, value))
        found.append((name, cell, kind, resting, tuple(paths)))
    return found


def _entities_in(values, names, parser) -> list:
    """``--entity-in`` quadruples ``(name, kind, low, high)``, the box's
    corners low and high. A read the run does not take is a parser error;
    an entity type the game does not save is refused
    (``iteminfo.check_entity``), and a box that is no six whole numbers."""
    found = []
    for name, kind, *corners in values:
        if name not in names:
            parser.error(f"--entity-in names the read {name!r}, which the run does "
                         f"not take: its reads are {', '.join(names)}")
        numbers = [_whole_number(v, "--entity-in's box") for v in corners]
        low, high = _box(numbers[:3], numbers[3:])
        found.append((name, iteminfo.check_entity(kind), low, high))
    return found


def _entities_counted(values, names, parser) -> list:
    """``--entities-in`` sextuples ``(name, kind, fewest, most, low,
    high)``, the box's corners low and high. A read the run does not take
    is a parser error; an entity type the game does not save is refused
    (``iteminfo.check_entity``), and counts that are no whole numbers, a
    fewest below 0, a most below the fewest and a box that is no six whole
    numbers."""
    found = []
    for name, kind, fewest, most, *corners in values:
        if name not in names:
            parser.error(f"--entities-in names the read {name!r}, which the run "
                         f"does not take: its reads are {', '.join(names)}")
        fewest = _whole_number(fewest, "--entities-in's fewest")
        most = _whole_number(most, "--entities-in's most")
        if not 0 <= fewest <= most:
            raise NBTError(f"--entities-in: a count is LOW to HIGH, 0 or more and the "
                           f"high one no lower than the low, not {fewest} to {most}")
        numbers = [_whole_number(v, "--entities-in's box") for v in corners]
        low, high = _box(numbers[:3], numbers[3:])
        found.append((name, iteminfo.check_entity(kind), fewest, most, low, high))
    return found


#: The entity types ``--emptied`` takes: the minecarts that hold items, a
#: chest minecart and a hopper minecart, by the slots each holds.
_CONTAINER_CARTS = tuple(Occupant.minecart(word).kind for word in MINECART_KINDS
                         if Occupant.minecart(word).slots)


def _emptied(values) -> list:
    """``--emptied`` pairs ``(kind, cell)``; refused (``NBTError``): an
    entity type the game does not save (``iteminfo.check_entity``), one that
    holds no items -- any but a minecart of :data:`_CONTAINER_CARTS` -- and
    a cell that is no three whole numbers."""
    found = []
    for kind, *numbers in values:
        kind = iteminfo.check_entity(kind)
        if kind not in _CONTAINER_CARTS:
            raise NBTError(f"--emptied {kind}: an entity of that type holds no "
                           f"items, and --emptied asks a container entity back "
                           f"empty: {' or '.join(_CONTAINER_CARTS)}")
        found.append((kind, tuple(_whole_number(v, "--emptied's cell")
                                  for v in numbers)))
    return found


def _movers(values) -> list:
    """``--mover`` triples ``(kind, cell, to)``; an entity type the game
    does not save is refused (``iteminfo.check_entity``), and a cell that is
    no three whole numbers."""
    found = []
    for kind, *numbers in values:
        corners = [_whole_number(v, "--mover's cells") for v in numbers]
        found.append((iteminfo.check_entity(kind), tuple(corners[:3]),
                      tuple(corners[3:])))
    return found


def _seeded_command(directory, boxes, *more, ends=()) -> str:
    """The ``--seeded`` command over ``boxes`` of the world in
    ``directory``, and ``ends``, the boxes read only at ``first`` and
    ``last`` (``--box-ends``), then ``more``, quoted for a shell."""
    words = ["python", "tools/bench_machine.py", directory, "--seeded"]
    for low, high in boxes:
        words += ["--box", *(str(v) for v in (*low, *high))]
    for low, high in ends:
        words += ["--box-ends", *(str(v) for v in (*low, *high))]
    words += [str(word) for word in more]
    return " ".join(shlex.quote(word) for word in words)


def run_make_seeded(args, parser) -> int:
    """``--make-seeded DIR [--away]``: the seeded world made in ``DIR``
    (:func:`seeded_world`), each box printed with the ``--seeded`` command
    that runs it, from the repository's root. Alone, the hopper run's box
    and the frame-and-cart sample's, the command putting
    :data:`SEEDED_PUT` ingots into the run's intake, waiting
    :data:`SEEDED_RUN_WAIT` ticks and asking every ingot of the chest and
    none of a hopper; with ``--away``, the sample's entities stood away from
    rest (:func:`stand_away`), what moved, and the sample's box alone,
    waiting :data:`AWAY_WAIT` ticks. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_seeded", "away"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-seeded makes a world and goes with --away "
                         f"alone, not {given}")
    directory = args.make_seeded
    fault = _not_new(directory)
    if fault is not None:
        return _refused([fault])
    try:
        made = seeded_world(directory, away=args.away)
    except NBTError as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    run, pair, results, finished = made[:4]
    kept = _count(len(finished.unsupported), "block the game will not keep",
                  "blocks the game will not keep")
    machines = _count(len(finished.machines), "machine fault", "machine faults")
    print(f"made the seeded world in {directory}: a hopper run written at "
          f"{results[0].proof.level} and the frame-and-cart sample at "
          f"{results[1].proof.level}; finish() found {kept} and {machines}")
    pair_box = pair.box()
    if args.away:
        print("the frame-and-cart sample's entities stood away from rest:")
        for line in made[4]:
            print(f"  {line}")
        print(f"  the frame-and-cart sample: --box "
              f"{' '.join(str(v) for v in (*pair_box[0], *pair_box[1]))}")
        command = _seeded_command(directory, [pair_box], "--wait", AWAY_WAIT,
                                  "--vendor", AWAY_VENDOR)
    else:
        run_box = run.box()
        for label, (low, high) in (("the hopper run", run_box),
                                   ("the frame-and-cart sample", pair_box)):
            print(f"  {label}: --box {' '.join(str(v) for v in (*low, *high))}")
        intake = run.world_cell(HopperRun.INTAKE)
        chest = run.world_cell(HopperRun.CHEST)
        holds = [("--holds", *chest, stock.CARGO, SEEDED_PUT)] + [
            ("--holds", *run.world_cell(h), stock.CARGO, 0) for h in HopperRun.HOPPERS]
        command = _seeded_command(
            directory, [run_box, pair_box], "--put", *intake, stock.CARGO, SEEDED_PUT,
            "--wait", SEEDED_RUN_WAIT, *(word for held in holds for word in held),
            "--vendor", SEEDED_VENDOR)
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_slices(args, parser) -> int:
    """``--make-slices DIR``: the slices' world made in ``DIR``
    (:func:`slices_world`), each slice's box and the cells its run works
    printed, and the ``--seeded`` command that works them in place
    (:func:`slices_command`), from the repository's root, its ticks the
    vendored measures (:func:`slice_measures`). It goes with no other mode
    or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_slices"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-slices makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_slices
    fault = _not_new(directory, "the slices' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = slices_world(directory)
        measures = slice_measures(made)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    levels = ", ".join(f"{name} at {made[name]['result'].proof.level}"
                       for name, _ in SLICES_AT)
    print(f"made the slices' world in {directory}: {levels}; finish() found "
          f"nothing")
    labels = {"HopperRun": "the hopper run", "LampSwitch": "the lamp switch",
              "RetractableBridge": "the retractable bridge"}
    for name, _ in SLICES_AT:
        low, high = made[name]["box"]
        cells = ", ".join(f"its {role} at {cell}"
                          for role, cell in made[name]["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(name, {}).items())
        print(f"  {labels[name]}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}" + (f"; measured {ticks} ticks" if ticks else ""))
    print("run it in the game's test server, from the repository's root:")
    print(f"  {slices_command(directory, made, measures)}")
    return 0


def run_make_machines(args, parser) -> int:
    """``--make-machines DIR``: the machines' world made in ``DIR``
    (:func:`machines_world`), each machine's box and the cells its run
    works printed, with what ``finish()`` left to the game, and the
    ``--seeded`` command that works them in place
    (:func:`machines_command`), from the repository's root, its ticks the
    vendored measures (:func:`machine_measures`). It goes with no other
    mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_machines"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-machines makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_machines
    fault = _not_new(directory, "the machines' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = machines_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = machine_measures(made)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the machines' world is made and saved in {directory}, both "
              f"machines in it; only the --seeded command, whose ticks are the "
              f"vendored measures, is not printed")
        return 2
    levels = ", ".join(f"{name} at {made[name]['result'].proof.level}"
                       for name, _ in MACHINES_AT)
    unjudged = sum(len(made[name]["unjudged"]) for name, _ in MACHINES_AT)
    print(f"made the machines' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left "
          f"{_count(unjudged, 'net finding', 'net findings')} not judged, which "
          f"the seeded run asks of the game")
    labels = {"ItemSorter": "the item sorter", "PistonDoor": "the piston door"}
    for name, _ in MACHINES_AT:
        low, high = made[name]["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in made[name]["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(name, {}).items())
        nets = _count(len(made[name]["unjudged"]), "net finding", "net findings")
        print(f"  {labels[name]}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; measured {ticks} ticks; {nets} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {machines_command(directory, made, measures)}")
    return 0


def run_make_clocks(args, parser) -> int:
    """``--make-clocks DIR``: the clocks' world made in ``DIR``
    (:func:`clocks_world`), each machine's box and the cells its run works
    printed, with what ``finish()`` left to the game, and the ``--seeded``
    command that works them in place (:func:`clocks_command`), from the
    repository's root, its ticks each levered machine's own scenario's. It
    goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_clocks"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-clocks makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_clocks
    fault = _not_new(directory, "the clocks' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = clocks_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        command = clocks_command(directory, made)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the clocks' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command is not printed")
        return 2
    levels = ", ".join(f"{name} at {made[name]['result'].proof.level}"
                       for name, _ in CLOCKS_AT)
    unjudged = sum(len(made[name]["unjudged"]) for name, _ in CLOCKS_AT)
    print(f"made the clocks' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left "
          f"{_count(unjudged, 'finding', 'findings')} not judged, a clock's net or "
          f"a detector's power, which the seeded run asks of the game")
    labels = {"SwitchedLights": "the switched lights",
              "RepeaterClock": "the repeater clock", "HopperClock": "the hopper clock",
              "NightLights": "the night lights", "DaylightClock": "the daylight clock"}
    for name, _ in CLOCKS_AT:
        low, high = made[name]["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in made[name]["cells"].items())
        left = _count(len(made[name]["unjudged"]), "finding", "findings")
        print(f"  {labels[name]}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_doors(args, parser) -> int:
    """``--make-doors DIR``: the doors' world made in ``DIR``
    (:func:`doors_world`), each machine's box, the cells its run works,
    its site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that works them in place (:func:`doors_command`),
    from the repository's root, its ticks each machine's own scenario's and
    the doors' vendored measures (:func:`doors_measures`). It goes with no
    other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_doors"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-doors makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_doors
    fault = _not_new(directory, "the doors' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = doors_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = doors_measures(made)
        command = doors_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the doors' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"{name} at {made[name]['result'].proof.level}"
                       for name, _ in DOORS_AT)
    unjudged = sum(len(made[name]["unjudged"]) for name, _ in DOORS_AT)
    print(f"made the doors' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left "
          f"{_count(unjudged, 'finding', 'findings')} not judged: a door's net or "
          f"piston, which the seeded run asks of the game, and a reader of the "
          f"lock's frames, which it does not, since no seeded step makes a "
          f"comparator read a frame again -- the lock's reading of its key is "
          f"locks.json's, and the seeded run reads it as stored")
    labels = {"HatchEntrance": "the hatch", "HiddenDoor": "the hidden door",
              "PistonDoor3": "the 3x3 door", "CombinationLock": "the lock"}
    for name, _ in DOORS_AT:
        machine = made[name]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        site = (f"hash class {machine['site']}" if machine["positional"]
                else "any site, holding no dust and no piston")
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(name, {}).items())
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  {labels[name]}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; {site}" + (f"; measured {ticks} ticks" if ticks else "")
              + f"; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_farms(args, parser) -> int:
    """``--make-farms DIR``: the farms' world made in ``DIR``
    (:func:`farms_world`), each machine's box, the cells its run works,
    its site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that feeds and grows them in place
    (:func:`farms_command`), from the repository's root, its ticks each
    machine's own scenario's and the farms' vendored measures
    (:func:`farms_measures`). It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_farms"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-farms makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_farms
    fault = _not_new(directory, "the farms' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = farms_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = farms_measures(made)
        command = farms_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the farms' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"{name} at {made[name]['result'].proof.level}"
                       for name, _ in FARMS_AT)
    unjudged = sum(len(made[name]["unjudged"]) for name, _ in FARMS_AT)
    print(f"made the farms' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left "
          f"{_count(unjudged, 'finding', 'findings')} not judged: a farm's nets, "
          f"which an observer's pulse carries, and its pistons, which declare no "
          f"stroke, all of which the seeded run asks of the game")
    labels = {"SmelterArray": "the smelter array", "CaneFarm": "the cane farm",
              "GourdFarm": "the pumpkin farm"}
    for name, _ in FARMS_AT:
        machine = made[name]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role.replace('_', ' ')} at {cell}" if isinstance(cell[0], int)
            else f"its {role.replace('_', ' ')} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        site = (f"hash class {machine['site']}" if machine["positional"]
                else "any site, holding no dust and no piston")
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(name, {}).items())
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  {labels[name]}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; {site}" + (f"; measured {ticks} ticks" if ticks else "")
              + f"; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0

def run_make_flyers(args, parser) -> int:
    """``--make-flyers DIR``: the flyers' world made in ``DIR``
    (:func:`flyers_world`), through a worksite's builder, each machine's
    box, the cells its run works, its site and what ``finish()`` left to
    the game printed, and the ``--seeded`` command that works them in place
    (:func:`flyers_command`), from the repository's root, its ticks each
    flyer's vendored measures (:func:`flyers_measures`) and the display's
    ``SETTLE``. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_flyers"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-flyers makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_flyers
    fault = _not_new(directory, "the flyers' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = flyers_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = flyers_measures(made)
        command = flyers_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the flyers' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in FLYERS_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in FLYERS_AT)
    print(f"made the flyers' world in {directory} through worksite "
          f"{FLYERS_WORKSITE!r}, accepted: {levels}; finish() found nothing it "
          f"refuses, and left {_count(unjudged, 'finding', 'findings')} not judged: "
          f"a flyer's nets, which an observer's pulse carries, which the seeded "
          f"run asks of the game; the worksite's snapshot is not seeded")
    for label, _ in FLYERS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(label, {}).items())
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; hash class {machine['site']}"
              + (f"; measured {ticks} ticks" if ticks else "")
              + f"; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_passages(args, parser) -> int:
    """``--make-passages DIR``: the passages' world made in ``DIR``
    (:func:`passages_world`), each machine's box, the cells its run works,
    its site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that works them in place
    (:func:`passages_command`), from the repository's root, its ticks the
    Jeb door's and the vault door's vendored measures
    (:func:`passages_measures`). It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_passages"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-passages makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_passages
    fault = _not_new(directory, "the passages' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = passages_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = passages_measures(made)
        command = passages_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the passages' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in PASSAGES_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in PASSAGES_AT)
    print(f"made the passages' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: a door's nets, its buttons and the pistons that declare no "
          f"stroke, which the seeded run asks of the game")
    for label, _ in PASSAGES_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        site = (f"hash class {machine['site']}" if machine["positional"]
                else "any site, holding no dust and no piston")
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(label, {}).items())
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; {site}" + (f"; measured {ticks} ticks" if ticks else "")
              + f"; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_memories(args, parser) -> int:
    """``--make-memories DIR``: the memories' world made in ``DIR``
    (:func:`memories_world`), each machine's box, the box it is read at
    between ``first`` and ``last``, the cells its run works, its site and
    what ``finish()`` left to the game printed, and the ``--seeded``
    command that works them in place (:func:`memories_command`), from the
    repository's root, its ticks every rule's own figures. It goes with no
    other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_memories"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-memories makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_memories
    fault = _not_new(directory, "the memories' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = memories_world(directory)
        command = memories_command(directory, made)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in MEMORIES_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in MEMORIES_AT)
    print(f"made the memories' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: the nets a button sources and the buttons, which the "
          f"seeded run asks of the game")
    for label, _ in MEMORIES_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        site = (f"hash class {machine['site']}" if machine["positional"]
                else "any site, holding no dust and no piston")
        if label in MEMORIES_ENDS:
            read_low, read_high = machine["read"]
            boxes = (f"--box-ends {' '.join(str(v) for v in (*low, *high))}, read "
                     f"whole only first and last, and --box "
                     f"{' '.join(str(v) for v in (*read_low, *read_high))} round "
                     f"its lamps")
        else:
            boxes = f"--box {' '.join(str(v) for v in (*low, *high))}"
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: {boxes}; {cells}; {site}; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_lifts(args, parser) -> int:
    """``--make-lifts DIR``: the lifts' world made in ``DIR``
    (:func:`lifts_world`), through a worksite's builder, each machine's
    box, the cells its run works, its site and what ``finish()`` left to
    the game printed, and the ``--seeded`` command that works them in place
    (:func:`lifts_command`), from the repository's root, its ticks each
    machine's measures (:func:`lifts_measures`). It goes with no other mode
    or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_lifts"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-lifts makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_lifts
    fault = _not_new(directory, "the lifts' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = lifts_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = lifts_measures(made)
        command = lifts_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the lifts' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in LIFTS_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in LIFTS_AT)
    print(f"made the lifts' world in {directory} through worksite "
          f"{LIFTS_WORKSITE!r}, accepted: {levels}; finish() found nothing it "
          f"refuses, and left {_count(unjudged, 'finding', 'findings')} not judged: "
          f"a lift's buttons and its nets, which an observer's pulse carries, and "
          f"the door's net and its pistons, which the seeded run asks of the game; "
          f"the worksite's snapshot is not seeded; {LIFTS_NO_BOLT}")
    for label, _ in LIFTS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures.get(label, {}).items())
        source = ("its rule's arithmetic" if LIFTS_LEVELS[label] == "tiled"
                  else "measured")
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; hash class {machine['site']}; {source} {ticks} ticks; "
              f"{left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_shows(args, parser) -> int:
    """``--make-shows DIR``: the shows' world made in ``DIR``
    (:func:`shows_world`), each machine's box, the cells its run works, its
    site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that works them in place (:func:`shows_command`),
    from the repository's root, its ticks each machine's vendored measures
    (:func:`shows_measures`). It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_shows"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-shows makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_shows
    fault = _not_new(directory, "the shows' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = shows_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = shows_measures(made)
        command = shows_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the shows' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in SHOWS_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in SHOWS_AT)
    print(f"made the shows' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: the farm's net, which holds more than one of its pistons "
          f"and which the seeded run asks of the game")
    for label, _ in SHOWS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        site = (f"hash class {machine['site']}" if machine["positional"]
                else "any site, holding no dust and no piston")
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures[label].items())
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; {site}; measured {ticks} ticks; {left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_harvests(args, parser) -> int:
    """``--make-harvests DIR``: the harvests' world made in ``DIR``
    (:func:`harvests_world`), each machine's boxes, the cells its run
    works, its site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that works them in place
    (:func:`harvests_command`), from the repository's root, its ticks each
    machine's measures (:func:`harvests_measures`). It goes with no other
    mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_harvests"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-harvests makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_harvests
    fault = _not_new(directory, "the harvests' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = harvests_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = harvests_measures(made)
        command = harvests_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the harvests' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in HARVESTS_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in HARVESTS_AT)
    print(f"made the harvests' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: a lift's nets, through its clock's loop and through "
          f"droppers, and a row's net, which holds more than one of its pistons, "
          f"all of which the seeded run asks of the game")
    for label, _ in HARVESTS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        if _is_lift(label):
            clock, column = machine["read"]
            boxes = (f"--box-ends {' '.join(str(v) for v in (*low, *high))}, read "
                     f"whole only first and last, --box "
                     f"{' '.join(str(v) for v in (*clock[0], *clock[1]))} its clock "
                     f"and --box {' '.join(str(v) for v in (*column[0], *column[1]))} "
                     f"its column")
        else:
            boxes = f"--box {' '.join(str(v) for v in (*low, *high))}"
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures[label].items())
        source = ("its rule's arithmetic" if _is_lift(label)
                  else "its rule's own" if HARVESTS_LEVELS[label] == "tiled"
                  else "measured")
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: {boxes}; {cells}; hash class {machine['site']}; "
              f"{source} {ticks} ticks; {left} not judged")
    if HARVESTS_OFFSET:
        print(f"  each lift's chest is read {HARVESTS_OFFSET:+d} ticks from its "
              f"arithmetic (HARVESTS_OFFSET)")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_stalls(args, parser) -> int:
    """``--make-stalls DIR``: the stalls' world made in ``DIR``
    (:func:`stalls_world`), each machine's box, the cells its run works,
    its site and what ``finish()`` left to the game printed, and the
    ``--seeded`` command that works them in place (:func:`stalls_command`),
    from the repository's root, its ticks each machine's measures
    (:func:`stalls_measures`). It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_stalls"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-stalls makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_stalls
    fault = _not_new(directory, "the stalls' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = stalls_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = stalls_measures(made)
        command = stalls_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the stalls' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the vendored "
              f"measures, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in STALLS_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in STALLS_AT)
    print(f"made the stalls' world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: a station's nets, which a button starts, its buttons and "
          f"its boosters' blocks of redstone, and a hall's undeclared nets and the "
          f"twelve's composter and cauldron, all of which the seeded run asks of "
          f"the game")
    for label, _ in STALLS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures[label].items())
        source = ("its rule's and its record's" if _is_station(label)
                  and STALLS_LEVELS[label] == "run"
                  else "its rule's" if _is_station(label) else "its scenario's")
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; hash class {machine['site']}; {source} {ticks} ticks; "
              f"{left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_cargo(args, parser) -> int:
    """``--make-cargo DIR``: the cargo world made in ``DIR``
    (:func:`cargo_world`), each machine's box, the cells its run works, its
    site and what ``finish()`` left to the game printed, with why no bomber
    stands in it (:data:`CARGO_NO_BOMBER`), and the ``--seeded`` command
    that works them in place (:func:`cargo_command`), from the repository's
    root, its ticks each machine's bound (:func:`cargo_measures`). It goes
    with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_cargo"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-cargo makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_cargo
    fault = _not_new(directory, "the cargo world")
    if fault is not None:
        return _refused([fault])
    try:
        made = cargo_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = cargo_measures(made)
        command = cargo_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the cargo world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"bounds, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in CARGO_AT)
    unjudged = sum(len(made[label]["unjudged"]) for label, _ in CARGO_AT)
    print(f"made the cargo world in {directory}: {levels}; finish() found "
          f"nothing it refuses, and left {_count(unjudged, 'finding', 'findings')} "
          f"not judged: each machine's nets, which a button starts or a hopper "
          f"a comparator reads carries, its buttons and its blocks of redstone, "
          f"all of which the seeded run asks of the game")
    print(f"no bomber: {CARGO_NO_BOMBER}")
    for label, _ in CARGO_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = ", ".join(
            f"its {role} at {cell}" if isinstance(cell[0], int)
            else f"its {role} at {', '.join(str(c) for c in cell)}"
            for role, cell in machine["cells"].items())
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures[label].items())
        source = ("its rule's and its record's" if CARGO_LEVELS[label] == "run"
                  else "its rule's")
        left = _count(len(machine["unjudged"]), "finding", "findings")
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"{cells}; hash class {machine['site']}; {source} {ticks} ticks; "
              f"{left} not judged")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_streams(args, parser) -> int:
    """``--make-streams DIR``: the streams' world made in ``DIR``
    (:func:`streams_world`), each machine's box, the cells its run works,
    its site and its ticks printed, and the ``--seeded`` command that feeds
    and reads them in place (:func:`streams_command`), from the
    repository's root, its waits :func:`streams_measures`'. It goes with no
    other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_streams"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-streams makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_streams
    fault = _not_new(directory, "the streams' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = streams_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = streams_measures(made)
        command = streams_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the streams' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"waits, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in STREAMS_AT)
    print(f"made the streams' world in {directory}: {levels}; finish() found "
          f"nothing, and left nothing not judged")
    for label, _ in STREAMS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = machine["cells"]
        ticks = ", ".join(f"{measure} {value}"
                          for measure, value in measures[label].items())
        print(f"  the {label}: --box {' '.join(str(v) for v in (*low, *high))}; "
              f"fed at {cells['drop']}, its hopper at {cells['hopper']} and its "
              f"chest at {cells['chest']}; "
              f"{_count(len(cells['water']), 'cell', 'cells')} of water and "
              f"bubble column; hash class {machine['site']}; {ticks} ticks")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_floods(args, parser) -> int:
    """``--make-floods DIR``: the floods' world made in ``DIR``
    (:func:`floods_world`), each machine's box, the cells its run works,
    its site and its ticks printed, and the ``--seeded`` command that
    floods and drains the field and rides each elevator in place
    (:func:`floods_command`), from the repository's root, its waits
    :func:`floods_measures`'. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_floods"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-floods makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_floods
    fault = _not_new(directory, "the floods' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = floods_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = floods_measures(made)
        command = floods_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the floods' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"waits, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in FLOODS_AT)
    print(f"made the floods' world in {directory}: {levels}; finish() found "
          f"nothing, and left nothing not judged")
    for label, _ in FLOODS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = machine["cells"]
        box = f"--box {' '.join(str(v) for v in (*low, *high))}"
        site = ("any site alike" if machine["site"] is None or not machine["positional"]
                else f"hash class {machine['site']}")
        if _is_field(label):
            waits = ", ".join(str(wait) for wait in measures[label]["waits"])
            print(f"  the {label}: {box}; its lever at {cells['lever']}, used "
                  f"{FLOODS_USES} times, waited {waits} ticks after each; its chest "
                  f"at {cells['chest']}; {site}")
        else:
            print(f"  the {label}: {box}; a rider of {stock.RIDER} spawned at "
                  f"{cells['up']} and read in {cells['head'][0]}..{cells['head'][1]}, "
                  f"another at {cells['down']} and read at {cells['foot'][0]}, each "
                  f"{measures[label]['bound']} ticks on; {site}")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_herds(args, parser) -> int:
    """``--make-herds DIR``: the herds' world made in ``DIR``
    (:func:`herds_world`), each machine's box, the cells its run works, its
    site and its ticks printed, and the ``--seeded`` command that feeds the
    cooker and cooks a chick in it, stocks and culls the pen and shears the
    station's sheep in place (:func:`herds_command`), from the repository's
    root, its waits :func:`herds_measures`'. It goes with no other mode or
    option."""
    for action in parser._actions:
        if action.dest in ("help", "make_herds"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-herds makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_herds
    fault = _not_new(directory, "the herds' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = herds_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = herds_measures(made)
        command = herds_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the herds' world is made and saved in {directory}, every machine "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"waits, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       + (", staged" if made[label]["result"].proof.staged else "")
                       for label, _ in HERDS_AT)
    left = sum(len(made[label]["unjudged"]) for label, _ in HERDS_AT)
    print(f"made the herds' world in {directory}: {levels}; finish() found "
          f"nothing, and left {_count(left, 'net', 'nets')} not judged, which the "
          f"run asks of the game")
    for label, _ in HERDS_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = machine["cells"]
        box = f"--box {' '.join(str(v) for v in (*low, *high))}"
        site = ("any site alike" if machine["site"] is None or not machine["positional"]
                else f"hash class {machine['site']}")
        if label == "cooker":
            print(f"  the {label}: {box}; {HERDS_FED} {HERDS_ITEM} put at its hen "
                  f"hopper {cells['hen_hopper']} and read in its chest "
                  f"{cells['chest']} {HERDS_FED_WAIT} ticks on; a chick spawned at "
                  f"{cells['flow']}, read on the slab {cells['slab']} "
                  f"{measures[label]['on_slab_read']} ticks on and cooked "
                  f"{measures[label]['cooked_read']}; {site}")
        elif label == "pen":
            print(f"  the {label}: {box}; {HERDS_COWS} cows spawned at "
                  f"{cells['floor']}, {HERDS_COWS - 1} counted {HERDS_CULL_WAIT} ticks "
                  f"on and taken away; its chest at {cells['chest']}; {site}")
        else:
            print(f"  the {label}: {box}; a sheep spawned at {cells['sheep']}, its "
                  f"turf {cells['turf']} placed dirt and read shorn "
                  f"{HERDS_SHORN_WAIT} ticks on, then grass; its chest at "
                  f"{cells['chest']}; {site}")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_grove(args, parser) -> int:
    """``--make-grove DIR``: the grove's world made in ``DIR``
    (:func:`grove_world`), each machine's box, the cells its run works, its
    site and its ticks printed, and the ``--seeded`` command that fills the
    station's hive twice and grows the farm two birches in place
    (:func:`grove_command`), from the repository's root, its waits
    :func:`grove_measures`'. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_grove"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-grove makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_grove
    fault = _not_new(directory, "the grove's world")
    if fault is not None:
        return _refused([fault])
    try:
        made = grove_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = grove_measures(made)
        command = grove_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the grove's world is made and saved in {directory}, both machines "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"waits, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in GROVE_AT)
    left = sum(len(made[label]["unjudged"]) for label, _ in GROVE_AT)
    print(f"made the grove's world in {directory}: {levels}; finish() found "
          f"nothing, and left {_count(left, 'finding', 'findings')} not judged, "
          f"which the run asks of the game")
    for label, _ in GROVE_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = machine["cells"]
        box = f"--box {' '.join(str(v) for v in (*low, *high))}"
        if label == "station":
            print(f"  the {label}: {box}; its hive {cells['hive']} placed at level "
                  f"{GROVE_FULL} {GROVE_CUTS} times, its chest {cells['chest']} read "
                  f"{measures[label]['comb_read']} ticks after each; hash class "
                  f"{machine['site']}")
        else:
            print(f"  the {label}: {box}; its sapling's cell {cells['sapling']} given "
                  f"{measures[label]['grow']} random ticks or fewer {GROVE_TREES} "
                  f"times, its rack read {measures[label]['grown_read']} ticks after "
                  f"each, from {cells['rack'][0][0]} west; hash class "
                  f"{machine['site']}")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_dungeon(args, parser) -> int:
    """``--make-dungeon DIR``: the dungeon's world made in ``DIR``
    (:func:`dungeon_world`), each machine's box, the cells its run works, its
    site and its ticks printed, and the ``--seeded`` command that floods the
    tower over eight zombies and drops six down the grinder in place
    (:func:`dungeon_command`), from the repository's root, its waits
    :func:`dungeon_measures`'. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_dungeon"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-dungeon makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_dungeon
    fault = _not_new(directory, "the dungeon's world")
    if fault is not None:
        return _refused([fault])
    try:
        made = dungeon_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    try:
        measures = dungeon_measures(made)
        command = dungeon_command(directory, made, measures)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"the dungeon's world is made and saved in {directory}, both machines "
              f"in it; only the --seeded command, whose ticks are the machines' "
              f"waits, is not printed")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       + (", staged" if made[label]["result"].proof.staged else "")
                       for label, _ in DUNGEON_AT)
    left = sum(len(made[label]["unjudged"]) for label, _ in DUNGEON_AT)
    print(f"made the dungeon's world in {directory}: {levels}; finish() found "
          f"nothing, and left {_count(left, 'finding', 'findings')} not judged, "
          f"which the run asks of the game")
    for label, _ in DUNGEON_AT:
        machine = made[label]
        low, high = machine["box"]
        cells, ticks = machine["cells"], measures[label]
        box = f"--box {' '.join(str(v) for v in (*low, *high))}"
        if label == "tower":
            print(f"  the {label}: {box}; eight zombies on its platforms, its lever "
                  f"{cells['lever']} used, read flooded {ticks['flooded_read']} ticks "
                  f"on and dry {ticks['dry_read']}, and pushed back at "
                  f"{ticks['stop']}; its chest {cells['chest']}; hash class "
                  f"{machine['site']}")
        else:
            window_low, window_high = cells["window"]
            print(f"  the {label}: {box}; in stone round a zombie's spawner "
                  f"{cells['spawner']}; {DUNGEON_DROPPED} zombies spawned in its room "
                  f"and counted in {window_low}..{window_high} "
                  f"{ticks['landed_read']} ticks on, then taken away; any site alike")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_foundry(args, parser) -> int:
    """``--make-foundry DIR``: the foundry's world made in ``DIR``
    (:func:`foundry_world`), each machine's box and what its run does with it
    printed, and the ``--seeded`` command that keeps the iron farm two days
    and drops the piglins of both portals in place (:func:`foundry_command`),
    from the repository's root. It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_foundry"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-foundry makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_foundry
    fault = _not_new(directory, "the foundry's world")
    if fault is not None:
        return _refused([fault])
    try:
        made = foundry_world(directory)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    command = foundry_command(directory, made)
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in FOUNDRY_AT)
    print(f"made the foundry's world in {directory}: {levels}; finish() found "
          f"nothing and left nothing not judged")
    for label, _ in FOUNDRY_AT:
        machine = made[label]
        low, high = machine["box"]
        cells = machine["cells"]
        box = f"--box {' '.join(str(v) for v in (*low, *high))}"
        if label == "iron":
            print(f"  the {label}: {box}; its zombie and three villagers spawned, "
                  f"{FOUNDRY_DAYS} nights of {FOUNDRY_NIGHT} ticks and days of "
                  f"{FOUNDRY_DAY} kept, its chest {cells['chest']} read, and the four "
                  f"taken away")
        else:
            print(f"  the {label}: {box}; {FOUNDRY_PIGLINS} piglins spawned from "
                  f"{cells['columns'][0]} on, its chest {cells['chest']}, its portal "
                  f"and its egg {cells['egg']} read {FOUNDRY_WALK} ticks after")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_make_alu(args, parser) -> int:
    """``--make-alu DIR``: the ALUs' world made in ``DIR``
    (:func:`alu_world`), each machine's whole box, the box round its lamps
    and what its run sets it to printed, and the ``--seeded`` command that
    works both in place (:func:`alu_command`), from the repository's root.
    It goes with no other mode or option."""
    for action in parser._actions:
        if action.dest in ("help", "make_alu"):
            continue
        if getattr(args, action.dest) != parser.get_default(action.dest):
            given = (action.dest if not action.option_strings
                     else action.option_strings[0])
            parser.error(f"--make-alu makes a world and goes with nothing else, "
                         f"not {given}")
    directory = args.make_alu
    fault = _not_new(directory, "the ALUs' world")
    if fault is not None:
        return _refused([fault])
    try:
        made = alu_world(directory)
        command = alu_command(directory, made)
    except (NBTError, Refused) as error:
        print(f"refused: {error}")
        print(f"what was made before the refusal is in {directory}; nothing "
              f"else written")
        return 2
    levels = ", ".join(f"the {label} at {made[label]['result'].proof.level}"
                       for label, _ in ALU_AT)
    print(f"made the ALUs' world in {directory}: {levels}; finish() found "
          f"nothing and left nothing not judged")
    for label, _ in ALU_AT:
        machine = made[label]
        rule = machine["rule"]
        whole, lamps = (" ".join(str(v) for v in (*low, *high))
                        for low, high in (machine["box"], machine["read"]))
        asked = ", ".join(f"{function} {a} {b}"
                          for function, a, b in ALU_SETTINGS[label])
        print(f"  the {label}: --box-ends {whole}; its lamps --box {lamps}; set to "
              f"{asked} and back to its rest, every lamp read "
              f"{rule.settle(rule.bits)} ticks after each")
    print("run it in the game's test server, from the repository's root:")
    print(f"  {command}")
    return 0


def run_seeded(args, parser) -> int:
    """``--seeded``: the world's files seeded into the test world, every box
    read back in place (:func:`seeded_case`), and the result held by
    :func:`seeded_faults`; ``--vendor`` writes it, less its timings, only
    where nothing is found. Every box is read, seeded, run and judged in
    one dimension, worked out once: the one ``--dimension`` names, else the
    one the save's player stands in, else the overworld, as every read of a
    save chooses (``MinecraftSave.dimension``). Each ``--box-ends`` box is
    read whole only at ``first`` and ``last`` (:func:`read_boxes`): a put,
    a use, a press or a growth may lie in it, and an expectation, a count
    or a sameness asks of it only at those two reads. No box is read as a
    machine here (:func:`read_box`, ``Circuit.read``): those refuse every
    cell of flowing water, and a stream's box is benched by this route."""
    if not args.world:
        parser.error("--seeded reads a world: name its folder")
    if not args.box:
        parser.error("--seeded reads each --box back: name at least one")
    for flag in ("schematic", "frame", "site", "record", "repro", "name", "away"):
        if getattr(args, flag):
            parser.error(f"--{flag} does not go with --seeded")
    if args.scenario or args.mirrored or args.quick or args.frames != "identity":
        parser.error("--scenario, --mirrored, --quick and --frames do not go "
                     "with --seeded")
    wait = SEEDED_WAIT if args.wait is None else args.wait
    if wait < 0:
        parser.error("--wait is 0 or more ticks")
    then = _then(args.then, parser)
    names = read_names(then)
    try:
        boxes = [_box(box[:3], box[3:]) for box in args.box]
        ends = [_box(box[:3], box[3:]) for box in args.box_ends or ()]
        puts = _puts(args.put)
        holds = _holds(args.holds)
        expects = _expects(args.expect, names, parser)
        same = _sames(args.same, names, parser)
        counts = _holds_at(args.holds_at, names, parser)
        ranges = _holds_between(args.holds_between, names, parser)
        same_blocks = _sames(args.same_blocks, names, parser, "--same-blocks")
        entities_at = _entities_at(args.entity_at, names, parser)
        entities_in = _entities_in(args.entity_in, names, parser)
        entities_counted = _entities_counted(args.entities_in, names, parser)
        movers = _movers(args.mover)
        emptied = _emptied(args.emptied)
    except (NBTError, Refused, ValueError) as error:
        return _refused([str(error)])
    every = boxes + ends
    for box in ends:
        if box in boxes or ends.count(box) > 1:
            return _refused([f"--box-ends {box[0]}..{box[1]}: the box is named "
                             f"twice; a box is read at every read or only at "
                             f"first and last"])
    for cell, *_ in puts:
        if not any(_inside(cell, low, high) for low, high in every):
            return _refused([f"--put at {cell}: the cell lies in no box"])
    for verb, value in then:
        if verb in ("use", "press") and _box_index(every, value) is None:
            return _refused([f"--then {verb} at {value}: the cell lies in no box"])
        if verb == "drop" and _box_index(every, value[0]) is None:
            # An item set down where no read looks would ride, or lie, unseen.
            return _refused([f"--then drop of {value[2]} {value[1]} at {value[0]}: "
                             f"the cell lies in no box"])
        if verb == "place":
            # A block written where no read looks would change what no read
            # shows; and a press's cell is the press's to write.
            if _box_index(every, value[0]) is None:
                return _refused([f"--then place of {value[1]} at {value[0]}: the cell "
                                 f"lies in no box"])
            if any(other == "press" and tuple(cell) == tuple(value[0])
                   for other, cell in then):
                return _refused([f"--then place of {value[1]} at {value[0]}: a press "
                                 f"stands its lever in that cell, and a place there "
                                 f"would be read as one of its placements"])
        if verb == "spawn" and _box_index(every, value[0]) is None:
            # An entity spawned where no read looks would walk, or ride, unseen,
            # and nothing would ask it back.
            return _refused([f"--then spawn of {value[1]} at {value[0]}: the cell "
                             f"lies in no box"])
        if verb == "discard":
            # A discard takes away only what the run's reads can show was there.
            kind, low, high = value
            if not any(_inside(low, *box) and _inside(high, *box) for box in every):
                return _refused([f"--then discard of {kind} over {low}..{high}: the "
                                 f"box lies inside no one --box"])
        if verb == "grow":
            # A growth ticks every cell of its box, so the whole box is one
            # the run reads: random ticks outside it would change what no
            # read shows.
            low, high, _, until = value
            if not any(_inside(low, *box) and _inside(high, *box) for box in every):
                return _refused([f"--then grow over {low}..{high}: the box lies inside "
                                 f"no one --box"])
            if until is not None and _box_index(every, until[0]) is None:
                return _refused([f"--then grow until {until[1]} at {until[0]}: the "
                                 f"cell lies in no box"])
    for name, cell, _, _ in counts:
        if _read_index(boxes, ends, name, cell) is None:
            if _end_only(boxes, ends, name, cell):
                return _refused([f"--holds-at {name} at {cell}: the cell lies only in "
                                 f"a --box-ends box, which the run reads only at "
                                 f"first and last"])
            return _refused([f"--holds-at {name} at {cell}: the cell lies in no box"])
    for name, cell, *_ in ranges:
        if _read_index(boxes, ends, name, cell) is None:
            if _end_only(boxes, ends, name, cell):
                return _refused([f"--holds-between {name} at {cell}: the cell lies only "
                                 f"in a --box-ends box, which the run reads only at "
                                 f"first and last"])
            return _refused([f"--holds-between {name} at {cell}: the cell lies in no "
                             f"box"])
    for name, cell, _ in expects:
        if _read_index(boxes, ends, name, cell) is None:
            if _end_only(boxes, ends, name, cell):
                return _refused([f"--expect {name} at {cell}: the cell lies only in "
                                 f"a --box-ends box, which the run reads only at "
                                 f"first and last"])
            return _refused([f"--expect {name} at {cell}: the cell lies in no box"])
    for option, asked in (("--same", same), ("--same-blocks", same_blocks)):
        for name, other, box in asked:
            if box not in every:
                return _refused([f"{option} {name} {other}: the box {box[0]}..{box[1]} "
                                 f"is none of the --box boxes"])
            if box in ends and not {name, other} <= set(SEEDED_READS):
                return _refused([f"{option} {name} {other}: the box {box[0]}..{box[1]} "
                                 f"is a --box-ends box, which the run reads only at "
                                 f"first and last"])
    for name, cell, *_ in entities_at:
        if _read_index(boxes, ends, name, cell) is None:
            if _end_only(boxes, ends, name, cell):
                return _refused([f"--entity-at {name} at {cell}: the cell lies only in "
                                 f"a --box-ends box, which the run reads only at "
                                 f"first and last"])
            return _refused([f"--entity-at {name} at {cell}: the cell lies in no box"])
    for name, _, low, high in entities_in:
        if not _in_read_box(boxes, ends, name, low, high):
            if name not in SEEDED_READS and any(_inside(low, *box) and _inside(high, *box)
                                                for box in ends):
                return _refused([f"--entity-in {name} over {low}..{high}: the box lies "
                                 f"only in a --box-ends box, which the run reads only "
                                 f"at first and last"])
            return _refused([f"--entity-in {name} over {low}..{high}: the box lies "
                             f"inside no one box the read takes"])
    for name, _, _, _, low, high in entities_counted:
        if not _in_read_box(boxes, ends, name, low, high):
            if name not in SEEDED_READS and any(_inside(low, *box) and _inside(high, *box)
                                                for box in ends):
                return _refused([f"--entities-in {name} over {low}..{high}: the box "
                                 f"lies only in a --box-ends box, which the run reads "
                                 f"only at first and last"])
            return _refused([f"--entities-in {name} over {low}..{high}: the box lies "
                             f"inside no one box the read takes"])
    version_info = pm.read_version(args.version)
    game, data_version = str(version_info["id"]), int(version_info["world_version"])
    try:
        save = MinecraftSave.load(args.world)
        if save.layout != "current":
            return _refused([f"{os.path.basename(os.path.normpath(args.world))} is "
                             f"in the save layout before 26.1, which the test "
                             f"world is not: seed a copy the game has opened since"])
        # One dimension for the reads, the seed, the test and the judgment,
        # and the case names it outright: a test that names none runs in the
        # overworld (TestData.CODEC's default, javap 26.3) wherever the
        # save's player stands, so a save whose player stands elsewhere
        # would be seeded into one dimension and read back from another.
        dimension = save.dimension(args.dimension).name
        faults = []
        for low, high in every:
            versions = box_versions(save, low, high, dimension)
            faults += box_faults(save, low, high, dimension, versions,
                                 data_version=data_version, game=game)
        # Each press is made of the button the world stores at its cell.
        buttons = {}
        for verb, value in then:
            if verb == "press" and value not in buttons:
                button = save.get_block(*value, dimension=dimension)
                fault = press_fault(button)
                if fault is not None:
                    faults.append(f"--then press at {value}: the world stores {fault} "
                                  f"there")
                    continue
                buttons[value] = button
                for watcher in press_watchers(save, value, dimension):
                    faults.append(f"--then press at {value}: the observer at {watcher} "
                                  f"watches the button's cell, and the press's stand-in "
                                  f"lever changes it more often than a press would")
        # Each place of a beehive moves the level of one the world stores.
        hives, hive_faults = placed_hives(save, then, dimension=dimension)
        faults += hive_faults
        faults += mover_faults(save, boxes, movers, dimension=dimension, ends=ends)
        faults += emptied_faults(save, boxes, emptied, dimension=dimension, ends=ends)
    except NBTError as error:
        return _refused([str(error)])
    if faults:
        return _refused(faults)
    case = seeded_case(boxes, puts=puts, then=then, wait=wait, dimension=dimension,
                       data_version=data_version, buttons=buttons, ends=ends,
                       hives=hives)
    files = seed_files(save, every, dimension)
    ended = f" ({len(ends)} read only first and last)" if ends else ""
    print(f"seeded: {_count(len(every), 'box', 'boxes')}{ended} in {dimension}, "
          f"{_count(len(files), 'file', 'files')} seeded, "
          f"{_count(len(puts), 'put', 'puts')}, "
          + (f"{_count(len(then), 'step', 'steps')} after them, " if then else "")
          + f"a wait of {wait} ticks")
    if args.dry_run:
        for step in case.steps:
            print(f"  {json.dumps(step, sort_keys=True)}")
        print("a dry run: nothing run, nothing written")
        return 0
    seed = tempfile.mkdtemp(prefix="heaton-voxel-seed-")
    try:
        for relative in files:
            target = os.path.join(seed, relative)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(os.path.join(save.path, relative), target)
        harness = game_harness.run([case], args.version, seed=seed, keep=args.keep)
    finally:
        shutil.rmtree(seed, ignore_errors=True)
    print(f"  {harness.seconds:.1f} s, server exit {harness.returncode}"
          + (f", work directory {harness.workdir}" if args.keep else ""))
    faults = list(harness.faults)
    results = harness.results.get(case.id) or []
    if len(results) != 1:
        faults.append(f"{len(results)} results came back, and a seeded run "
                      f"writes one")
    else:
        faults += seeded_faults(results[0], save, boxes, holds=holds,
                                dimension=dimension, then=then, expects=expects,
                                same=same, counts=counts, ends=ends, ranges=ranges,
                                entities_at=entities_at, movers=movers,
                                same_blocks=same_blocks, emptied=emptied,
                                entities_in=entities_in,
                                entities_counted=entities_counted)
    if faults:
        for fault in faults:
            print(f"  found: {fault}")
        print(f"{_count(len(faults), 'thing', 'things')} found: nothing vendored")
        return 1
    print("every block entity and entity of each box stands as the world stores "
          "it, and every count, block and sameness asked is held"
          + (", and every entity asked where it stands" if entities_at or movers
             or emptied or entities_in or entities_counted else ""))
    if args.vendor:
        text = json.dumps(seeded_record(results[0]), indent=1, sort_keys=True) + "\n"
        pm.write_files([(args.vendor, text)])
        print(f"wrote {args.vendor}")
    return 0


def _check_arguments(args, parser) -> None:
    if args.schematic and args.world:
        parser.error("name a world with --box, or --schematic, not both")
    if not args.schematic and not args.world:
        parser.error("name a world folder and --box, or --schematic FILE")
    if args.world and (not args.box or len(args.box) != 1):
        parser.error("a world is read in one --box X0 Y0 Z0 X1 Y1 Z1")
    if args.schematic and (args.box or args.frame):
        parser.error("--box and --frame read a world; a schematic carries its "
                     "own frame")
    if args.mirrored and not args.frame:
        parser.error("--mirrored goes with --frame")
    for flag in ("put", "holds", "holds_at", "holds_between", "then", "expect", "same",
                 "same_blocks", "entity_at", "entity_in", "entities_in", "mover",
                 "emptied"):
        if getattr(args, flag):
            parser.error(f"--{flag.replace('_', '-')} goes with --seeded")
    if args.wait is not None or args.vendor:
        parser.error("--wait and --vendor go with --seeded")
    if args.box_ends:
        parser.error("--box-ends goes with --seeded")
    if args.away:
        parser.error("--away goes with --make-seeded")


def _record_faults(args, scenarios, game: str, data_version: int, bench: str) -> list:
    """Why ``--record`` cannot write what this run would make, before
    anything is launched: a run that would not vendor; a scenario that puts
    the machine to no work, the default idle among them; a shipped table of
    another game or driver, beside which no Builder reads the file; and a
    file at the path that is no bench file of this game and driver."""
    faults = []
    if args.quick:
        faults.append(_NOT_VENDORING)
    if not args.scenario:
        faults.append("--record with no --scenario records the default scenario "
                      "idle, which puts the machine to no work -- it holds no "
                      "stimulus followed by an observation -- so its pass says "
                      "nothing the machine does: name a --scenario that puts it "
                      "to work")
    else:
        for scenario in scenarios:
            if not puts_to_work(scenario):
                faults.append(f"its scenario {scenario.name} puts the machine to "
                              f"no work -- it holds no stimulus followed by an "
                              f"observation -- so its pass says nothing the "
                              f"machine does: record a scenario that puts it to "
                              f"work")
    if (game, data_version, bench) != (proven.GAME_VERSION, proven.DATA_VERSION,
                                       proven.BENCH):
        faults.append(f"a bench file is read beside the shipped table, whose "
                      f"verdicts are of {proven.GAME_VERSION} "
                      f"({proven.DATA_VERSION}) and Bench.java "
                      f"{proven.BENCH[:12]}..., and this run would be of {game} "
                      f"({data_version}) and Bench.java {bench[:12]}...: vendor the "
                      f"table again first (python tools/probe_machines.py "
                      f"--version {game} --all)")
    existing, why = _read_existing(args.record)
    if why is not None:
        faults.append(_another_bench(args.record))
    elif existing is not None:
        if (existing.get("game"), existing.get("data_version"), existing.get("bench"),
                existing.get("protocol")) != (game, data_version, bench, pm.PROTOCOL):
            faults.append(_another_bench(args.record))
    return faults


def _rule_faults(existing, cases, path) -> list:
    """A layout at a frame the file at ``path`` already holds under another
    rule: one layout at one frame is one rule's in a fixture."""
    if not existing:
        return []
    held = {(record["pin"], record["facing"], record["mirrored"]): record["rule"]
            for record in existing.get("cases") or ()}
    faults = []
    for case in cases:
        rule = held.get((case.pin, case.facing, case.mirrored))
        if rule is not None and rule != case.rule:
            faults.append(f"{os.path.basename(path)} holds the layout "
                          f"{case.pin[:12]}... {_frame_words(case.facing, case.mirrored)} "
                          f"under the rule {rule}, and this run names it "
                          f"{case.rule}: pass --name {rule}")
    return sorted(set(faults))


def _classes_words(classes) -> str:
    if len(classes) == 256:
        return "all 256 hash classes"
    return _count(len(classes), "hash class", "hash classes")


def main(argv=None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.make_seeded is not None:
        return run_make_seeded(args, parser)
    if args.make_slices is not None:
        return run_make_slices(args, parser)
    if args.make_machines is not None:
        return run_make_machines(args, parser)
    if args.make_clocks is not None:
        return run_make_clocks(args, parser)
    if args.make_doors is not None:
        return run_make_doors(args, parser)
    if args.make_farms is not None:
        return run_make_farms(args, parser)
    if args.make_flyers is not None:
        return run_make_flyers(args, parser)
    if args.make_passages is not None:
        return run_make_passages(args, parser)
    if args.make_memories is not None:
        return run_make_memories(args, parser)
    if args.make_lifts is not None:
        return run_make_lifts(args, parser)
    if args.make_shows is not None:
        return run_make_shows(args, parser)
    if args.make_harvests is not None:
        return run_make_harvests(args, parser)
    if args.make_stalls is not None:
        return run_make_stalls(args, parser)
    if args.make_cargo is not None:
        return run_make_cargo(args, parser)
    if args.make_streams is not None:
        return run_make_streams(args, parser)
    if args.make_floods is not None:
        return run_make_floods(args, parser)
    if args.make_herds is not None:
        return run_make_herds(args, parser)
    if args.make_grove is not None:
        return run_make_grove(args, parser)
    if args.make_dungeon is not None:
        return run_make_dungeon(args, parser)
    if args.make_foundry is not None:
        return run_make_foundry(args, parser)
    if args.make_alu is not None:
        return run_make_alu(args, parser)
    if args.seeded:
        return run_seeded(args, parser)
    _check_arguments(args, parser)
    name = args.name or DEFAULT_NAME
    version_info = pm.read_version(args.version)
    game = str(version_info["id"])
    data_version = int(version_info["world_version"])
    bench = pm.bench_digest()

    # Reading.
    save = None
    try:
        if args.schematic:
            circuit = read_schematic(args.schematic, name=None)
            frame = None
            chunks, level_dat = {}, None
        else:
            low, high = _box(args.box[0][:3], args.box[0][3:])
            save = MinecraftSave.load(args.world)
            chunks = box_versions(save, low, high, args.dimension)
            faults = box_faults(save, low, high, args.dimension, chunks,
                                data_version=data_version, game=game)
            if faults:
                return _refused(faults)
            frame = _frame_of(args, low)
            circuit = read_box(save, low, high, frame=frame, dimension=args.dimension)
            level_dat = level_version(save)
        scenarios = load_scenarios(args.scenario, circuit)
    except (NBTError, Refused, OSError) as error:
        return _refused([str(error)])
    pin = circuit.layout_digest()
    facing, mirrored = ("south", False) if frame is None else (frame.facing, frame.mirrored)
    frames = ((facing, mirrored),) if args.frames == "identity" else FRAMES
    print(f"the layout: {pin} -- every cell of the box that holds a block, terrain "
          f"included; a verdict recorded of it serves a circuit whose "
          f"layout_digest() is that, at the frames it is recorded at")
    if args.record:
        faults = _record_faults(args, scenarios, game, data_version, bench)
        if faults:
            return _refused(faults)
    try:
        cases = bench_cases(circuit, scenarios, name=name, frames=frames)
    except (NBTError, Refused) as error:
        return _refused([str(error)])
    refusals = [fault for case in cases
                for fault in pm.runnable_faults(case, data_version)]
    existing = None
    if args.record:
        existing, _ = _read_existing(args.record)
        refusals += _rule_faults(existing, cases, args.record)
    if refusals:
        return _refused(refusals)
    read_cases = [case for case in cases if (case.facing, case.mirrored) == (facing, mirrored)]

    # Where it will stand, and the residue named for it.
    site_origin = None
    if args.site:
        site_origin = tuple(args.site)
    elif frame is not None:
        site_origin = frame.origin
    residues = {}
    site = None
    if site_origin is not None:
        placed = circuit.turned(Frame(site_origin, facing, mirrored=mirrored))
        low_cell, high_cell = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low_cell, high_cell))
        site = hash_class(low_cell, size)
        if not site.interior:
            residues = {case.id: (site.residue,) for case in read_cases
                        if case.positional}
        print(f"the site: the frame origin {site_origin}, {site}"
              + ("" if site.interior or not residues else
                 ", a residue every execution stands one more copy at"))

    # The model's reading, over the box alone and over the world round it.
    model = model_reading(at_layout(circuit, facing, mirrored))
    print("the model, over the box alone: " + model.text().replace("\n", "\n  "))
    if save is not None:
        _print_world(save, circuit, frame, model, args.dimension)

    # Running.
    launches = 1 if args.quick else pm.LAUNCHES
    repeats = 1 if args.quick else pm.REPEATS
    classes = pm.DIAGONAL if args.quick else None
    reach = pm.PLAYER_REACH
    try:
        plans = [pm.plan_launch(cases, launch, repeats=repeats, reach=reach,
                                classes=classes, seams=pm.SEAMS, residues=residues)
                 for launch in range(1, launches + 1)]
    except NBTError as error:
        return _refused([str(error)])
    if args.dry_run:
        for launch, (tests, plan) in enumerate(plans, 1):
            print(f"launch {launch}: {_count(len(tests), 'case', 'cases')}, "
                  f"{plan['chunks']} chunks, {plan['players']} players")
            for planned in plan["cases"].values():
                print(f"  {pm._what(planned.case)} {planned.case.local.name}: "
                      f"{len(planned.runs[0])} copies an execution")
        print("a dry run: nothing run, nothing written")
        return 0
    ran = pm.run_launches(cases, SimpleNamespace(version=args.version), version_info,
                          reach, launches=launches, repeats=repeats, classes=classes,
                          seams=pm.SEAMS, keep=args.keep, plans=plans)
    faults = list(ran["faults"])
    header, header_faults = pm.run_header(ran["results"], version_info, bench)
    faults += header_faults
    judgments = {}
    findings = []
    for case in cases:
        judging = ran["judges"][case.id]
        if not judging.observed:
            faults.append(f"{pm._what(case)}: no copy came back")
            continue
        judgment = judging.judgment()
        judgments[case.id] = judgment
        faults += pm.count_faults(judgment, ran["planned"][case.id], launches, repeats)
        _, found = pm.expectation_faults(judgment)
        findings += found
    if faults:
        for fault in faults:
            print(f"  fault: {fault}")
        print(f"refused: {_count(len(faults), 'fault', 'faults')} of the harness, so "
              f"nothing is judged and nothing written")
        return 2

    # Gate 8: the motion model held to every pose the game left, over every
    # case judged, as the probe holds a vendored case.
    account: dict = {}
    motion = [fault for case in cases
              for fault in pm.motion_faults(judgments[case.id], account)[0]]
    # Gate 9: containment, held as the probe holds it over every case judged
    # -- a planned case's trips exactly its plan's, its sweep recorded with
    # nothing keyed left alive and nothing made by a discard, and rule 2 over
    # a case that plans nothing -- so a verdict of a layout that plans
    # entities or a charge is recorded only from a run that held it.
    containment = [fault for case in cases
                   for fault in pm.gate9_faults(ran["judges"][case.id], account)]

    # What the game did.
    status = 0
    for case in cases:
        judgment = judgments[case.id]
        if (case.facing, case.mirrored) == (facing, mirrored) and case is read_cases[0]:
            named = residues.get(case.id, ())
            here = ""
            if site is not None and named:
                among = "among them" if named[0] in judgment.seams else "not among them"
                here = f" (this site's 0x{named[0]:05x} {among})"
            elif site is not None and site.interior and case.positional:
                among = ("among them" if site.index in judgment.classes
                         else "not among them")
                here = f" (this site's class {site.index} {among})"
            where = (f"{_classes_words(judgment.classes)} and "
                     f"{_count(len(judgment.seams), 'residue', 'residues')}{here}"
                     if case.positional else
                     "every site alike, since it holds no dust and no piston")
            print(f"the game: {_count(judgment.launches, 'launch', 'launches')} of "
                  f"{_count(judgment.repeats, 'repeat', 'repeats')}, "
                  f"{_count(judgment.copies, 'copy', 'copies')}, at {where}")
        measures = ", ".join(f"{key} {value}" for key, value in sorted(judgment.measures.items()))
        print(f"{case.local.name} ({_frame_words(case.facing, case.mirrored)}): "
              f"{judgment.verdict} in {judgment.held} of {judgment.copies} copies"
              + (f"; measures {measures}" if measures else ""))
        if judgment.verdict != "pass":
            status = 1
    for finding in findings:
        print(f"  finding: {finding}")

    # The model beside the game.
    comparisons = []
    for case in read_cases:
        comparison = compare(model, judgments[case.id], case)
        comparisons.append(comparison)
        print(f"{case.local.name}: " + comparison.text().replace("\n", "\n  "))
    if any(comparison.disagreements for comparison in comparisons):
        status = 1
        directory = args.repro or tempfile.mkdtemp(prefix="heaton-voxel-repro-")
        placed_read = circuit if frame is None else circuit.turned(frame)
        write_repro(directory, placed_read, scenarios, _together(comparisons),
                    [judgments[c.id] for c in read_cases])
        print(f"a model fault: its reproduction is in {directory}")
    for fault in motion:
        print(f"  gate 8: {fault}")
    if motion:
        status = 1
    for fault in containment:
        print(f"  {fault}" if fault.startswith("gate 9:") else f"  gate 9: {fault}")
    if containment:
        status = 1
    # A layout that moves, under a scenario that reads no pose, is replayed
    # by nothing in gate 8: said, so such a run does not read as one with no
    # piston in it. The note itself refuses nothing. Where the circuit
    # declares a stroke (a catalog rule such as RetractableBridge, expected
    # to pass), gate 8 has already refused the case above with fault 8.9,
    # since no pose shows the stroke's piston go out
    # (`probe_machines.motion_faults`, fault 8.9), and the run exits 1; a circuit read from a world declares no stroke, so for it the
    # note is all there is.
    if any(state.name in pm._PISTON_BASES for state in circuit.blocks.values()):
        unposed = dict.fromkeys(case.local.name for case in cases
                                if not case.scenario.poses())
        for scenario_name in unposed:
            print(f"  gate 8: the layout holds a piston and {scenario_name} reads no "
                  f"pose, so the motion model was held to nothing in it")

    # Recording.
    if args.record and motion:
        print(f"not recorded: gate 8 found {_count(len(motion), 'fault', 'faults')} in "
              f"this run, and a verdict is recorded only where the motion model "
              f"follows every pose the game left; {os.path.basename(args.record)} "
              f"left as it stands")
    elif args.record and containment:
        print(f"not recorded: gate 9 found {_count(len(containment), 'fault', 'faults')} "
              f"in this run, and a verdict is recorded only where every copy was held "
              f"contained; {os.path.basename(args.record)} left as it stands")
    elif args.record:
        status = max(status, _record(args, cases, judgments, header, existing,
                                     frame=frame, chunks=chunks, level_dat=level_dat,
                                     site=site_origin if residues else None))
    if account.get("cases"):
        print(pm.account_line(account))
    if account.get("planned"):
        print(pm.gate9_line(account))
    return status


def _print_world(save, circuit, frame, alone, dimension) -> None:
    """The model's reading over the world as it stands round the box, and
    every cell where the world round it changes the model's answer, local:
    printed, never given to the game."""
    placed = circuit.turned(frame)
    try:
        world = world_reading(save, placed, dimension)
    except NBTError as error:
        print(f"the model, over the world round the box: not read: {error}")
        return
    low = placed.box()[0]
    alone_faults = {tuple(c + l for c, l in zip(f.cell, low)) for f in alone.faults}
    alone_unjudged = {tuple(c + l for c, l in zip(u.cell, low)) for u in alone.unjudged}
    world_faults = {f.cell: f for f in world.faults}
    world_unjudged = {u.cell: u for u in world.unjudged}

    def local(cell) -> tuple:
        return frame.local(cell[0], cell[1] - 1, cell[2])

    lines = []
    for cell in sorted(set(world_faults) | alone_faults | set(world_unjudged)
                       | alone_unjudged, key=_yzx):
        if (cell in world_faults) != (cell in alone_faults):
            if cell in world_faults:
                lines.append(f"{local(cell)}: in the world round it, "
                             f"{world_faults[cell].reason}; alone, at rest")
            else:
                lines.append(f"{local(cell)}: alone it would change; in the "
                             f"world round it, at rest")
        elif (cell in world_unjudged) != (cell in alone_unjudged):
            if cell in world_unjudged:
                lines.append(f"{local(cell)}: in the world round it, not judged: "
                             f"{world_unjudged[cell].reason}")
            else:
                lines.append(f"{local(cell)}: alone, not judged; in the world "
                             f"round it, judged")
    if not lines:
        print("the model, over the world round the box: the world round it "
              "changes nothing in its answer")
        return
    print("the model, over the world round the box -- given to no game, which "
          "has the box alone:")
    for line in lines:
        print(f"  {line}")


def _record(args, cases, judgments, header, existing, *, frame, chunks, level_dat,
            site) -> int:
    """Write the passes of this run into the bench file ``--record`` names,
    merged over the file there; report every case not written, and each of
    them the file already holds a pass of -- the same layout, frame and
    scenario -- since that earlier pass stands as it is, granting ``run``
    where it covers, though the game failed the case in this run or its
    copies' traces split. 0 where every case was written, 1 where one was
    not, 2 where nothing could be."""
    path = args.record
    if not _same_header(header, {**header, "features": list(proven.FEATURES),
                                 "disabled": list(proven.DISABLED)}):
        print(f"refused: the test server held {', '.join(header['features'])} "
              f"on and {', '.join(header['disabled'])} off, and the shipped table's "
              f"verdicts are of one holding {', '.join(proven.FEATURES)} on and "
              f"{', '.join(proven.DISABLED)} off: nothing written")
        return 2
    if existing is not None and not _same_header(_header_of(existing), header):
        print(f"refused: {_another_bench(path)}; nothing written")
        return 2
    shown = os.path.basename(path)
    # A pass the file holds of a case this run judged, at the placing this
    # run made: one at another placing stands for no layout ``proof_of``
    # would grant it for, and is dropped when a pass at the frame is written.
    held = {(record["pin"], record["facing"], record["mirrored"], record["scenario_name"],
             record["placed"]) for record in (existing or {}).get("cases") or ()}
    written, skipped, standing = [], [], []
    for case in cases:
        judgment = judgments[case.id]
        why = recordable(judgment)
        if why is None:
            written.append(judgment)
            continue
        skipped.append(f"{pm._what(case)}: {why}")
        if (case.pin, case.facing, case.mirrored, case.local.name, case.placed) in held:
            said = ("the game failed it in this run" if judgment.verdict == "fail"
                    else "its copies held in this run, and their traces split")
            standing.append(f"{shown} still holds an earlier pass of {pm._what(case)} "
                            f"{case.local.name}, and {said}: that pass stands, "
                            f"granting run at the sites it covers, until a pass of "
                            f"this case replaces it")
    for line in skipped:
        print(f"  not recorded: {line}")
    for line in standing:
        print(f"  still recorded: {line}")
    if not written:
        print(f"nothing recorded: no case of this run is a pass whose copies give "
              f"one trace; {os.path.basename(path)} left as it stands")
        return 1
    try:
        text = compose_local(written, header, source_of(
            args, frame=frame, chunks=chunks, level_dat=level_dat, site=site),
            existing)
        _read_back(text)
    except NBTError as error:
        print(f"refused: the bench file would not read back: {error}; nothing "
              f"written")
        return 2
    try:
        with open(path, encoding="utf-8") as handle:
            same = handle.read() == text
    except OSError:
        same = False
    if same:
        print(f"{os.path.basename(path)} already holds every case as composed: "
              f"nothing written")
    else:
        pm.write_files([(path, text)])
        print(f"wrote {_count(len(written), 'case', 'cases')} to "
              f"{os.path.basename(path)}")
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
