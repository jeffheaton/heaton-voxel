"""Parts: the cells a machine is made of, each named by what it does.

A machine is built of parts -- a lever, dust, a repeater, a lamp, a hopper,
the plain blocks they stand on -- and a :class:`Part` is one of them: one
cell in the circuit's own coordinates, holding one complete canonical state
(every property its block has, defaults filled, in name order, as
:meth:`~heaton_voxel.blocks.BlockState.canonical` writes it), what its block
entity holds where its block keeps one, and the intent it was named by; or
one entity, an item frame, a painting, a minecart or a villager, standing or
hanging in a cell.
:class:`~.circuit.Circuit` gathers parts into a machine, settles what its
neighbors decide -- a dust's sides and power, a fence's or a stair's shape
-- and places it.

**No part takes a raw facing.** A wrong facing is invisible in every
render, and the game's word for a direction is not always the word a
builder means: a repeater's and a comparator's ``facing`` is its *input*
side (``DiodeBlock.getInputSignal`` reads ``pos.relative(FACING)``, javap
26.3), and a wall torch, a wall lever, a wall button and an item frame each
face *away* from the block they hang on. So each constructor takes its
direction by intent, and a raw property keyword (``facing=``, ``face=``,
``axis=``, ``rotation=``, ``orientation=``, ``shape=``, ``half=``,
``hinge=``, ``type=``, ``attachment=``, ``north=`` to ``down=``) is a
``TypeError`` naming the intent argument to use. Three of those words are
themselves what a builder means, and are the intent argument of the part
that takes them: a villager's ``type=``, which of a bed's two cells a part
is, ``half=``, and the way a portal's sheet runs, ``axis=``.

* ``Part.block(at, block, casing=False)``: ``block``, every property it
  does not name at its default -- casing, a carrier, a floor, glass;
  ``casing=`` True marks it casing, and a role of
  :data:`~.casing.ROLES` marks it casing in that role;
* ``Part.dust(at, dot=False)``: ``minecraft:redstone_wire``, power 0, all
  four sides ``side`` -- a cross -- or ``none`` with ``dot=True``; the
  circuit derives the sides and settles the power;
* ``Part.repeater(at, toward=d, delay=1, powered=False, locked=False)``:
  ``minecraft:repeater`` whose ``facing`` is the side opposite ``d``, so
  its signal leaves by ``d``;
* ``Part.torch(at, on=x, lit=True)``: ``minecraft:redstone_torch`` on the
  block below (``on="down"``), or ``minecraft:redstone_wall_torch`` on the
  block to its side ``x``, facing away from it;
* ``Part.lever(at, on=x, handle=None, powered=False)``:
  ``minecraft:lever``, ``face=floor`` on ``down``, ``ceiling`` on ``up``,
  and ``wall`` on a block beside it, facing away from that block;
* ``Part.button(at, on=x, block=b, handle=None)``: the button ``b``, hung
  as the lever, unpressed;
* ``Part.plate(at, block=b)``: the pressure plate ``b``, unpressed;
* ``Part.lamp(at, lit=False)``: ``minecraft:redstone_lamp``;
* ``Part.hopper(at, into=d, items=(), enabled=True)``:
  ``minecraft:hopper`` facing ``d``, the side it sends items to -- down or
  one of the four sides, never up, a facing the game's hopper does not
  have (``HopperBlock.FACING`` is ``FACING_HOPPER``, javap 26.3);
* ``Part.dropper(at, firing=d, items=(), triggered=False)`` and
  ``Part.dispenser(...)`` alike: ``minecraft:dropper`` or
  ``minecraft:dispenser`` facing ``d``, the side it fires out of, any of
  the six;
* ``Part.chest(at, front=d, items=())``: a single, dry
  ``minecraft:chest`` whose front faces ``d``;
* ``Part.barrel(at, lid=d, items=())``: a closed ``minecraft:barrel``, its
  lid on its side ``d``, any of the six;
* ``Part.furnace(at, front=d, kind="furnace", items=())``: an unlit
  ``minecraft:furnace``, ``minecraft:smoker`` or
  ``minecraft:blast_furnace`` (``kind``) whose front faces ``d``;
* ``Part.comparator(at, toward=d, mode="compare", powered=False,
  output=0)``: ``minecraft:comparator`` whose ``facing`` is the side
  opposite ``d``, as a repeater's, its block entity holding ``output``,
  the signal it gives;
* ``Part.frame(at, on=x, item=None, turns=0, glow=False)``: an item frame,
  a glow item frame with ``glow``, hung on the block to its side ``x`` and
  facing away from it, holding ``item`` turned ``turns`` eighths;
* ``Part.painting(at, variant=v, on=x)``: a painting one block square
  showing ``v``, one of
  :data:`~heaton_voxel.craft.contents.PAINTING_VARIANTS`, hung on the block
  to its side ``x``, one of the four of the compass, and facing away from
  it, as a frame hangs;
* ``Part.cart(at, kind=k, items=())``: a minecart -- ``"plain"``,
  ``"chest"`` or ``"hopper"`` -- standing in ``at``, a chest or a hopper
  cart holding ``items``;
* ``Part.piston(at, pushing=d, sticky=False)``: ``minecraft:piston``, or
  ``minecraft:sticky_piston`` with ``sticky``, ``extended=false``, facing
  ``d``, the side its arm pushes out of, any of the six: the game's
  ``facing`` is that side (``PistonBaseBlock.checkIfExtend`` resolves the
  push from ``pos.relative(FACING)``, javap 26.3), so it is the one
  direction a part takes in the game's own sense, under its own name;
* ``Part.slime(at)`` and ``Part.honey(at)``: ``minecraft:slime_block`` and
  ``minecraft:honey_block``, the two blocks that drag what stands beside
  them when a piston moves them;
* ``Part.observer(at, watching=d)``: ``minecraft:observer`` facing ``d``,
  the side it watches, any of the six, ``powered=false``: the game's
  ``facing`` is the side whose shape update it answers
  (``ObserverBlock.updateShape``), and its signal leaves by the side
  opposite (``getSignal``, javap 26.3) -- a repeater's trap, so the
  argument is named for what it does;
* ``Part.detector(at, inverted=False, power=0)``:
  ``minecraft:daylight_detector``, inverted or not, its ``power`` 0 to 15
  a declared rest value, holding the empty block entity its block keeps;
* ``Part.trapdoor(at, block, against=d, top=True)``: the trapdoor
  ``block``, any whose own class is ``TrapDoorBlock`` -- iron, the woods
  and the four waxed coppers -- written shut, unpowered and dry, its
  ``facing`` the side opposite ``d``, the side of its cell its panel stands
  against once open, which is where a ladder under it hangs (the open
  shape is ``TrapDoorBlock.SHAPES.get(FACING)``, a panel on the side
  opposite ``facing``, the shape a ladder of that facing has, javap 26.3)
  -- a repeater's trap again, so the argument is named for what it does --
  and its ``half`` ``top`` with ``top``, flush with the top of its cell;
* ``Part.water(at)``: one still source, ``minecraft:water[level=0]``, in a
  cell of its own -- the water a cane stands beside, the water that keeps
  farmland moist. A source written in a cell flows from it once the game
  ticks it wherever a side is open, so the writer holds a circuit's water
  in by its one water check (``_contain_plan``), which refuses a source
  that runs and every flow; no part writes a waterlogged block, lava but
  as ``Part.lava``, or a flow but as the game settled it, ``Part.stream``;
* ``Part.lectern(at, contents=c, reader=d)``: ``minecraft:lectern`` holding
  ``c`` -- :meth:`~heaton_voxel.craft.contents.Contents.lectern`, a book
  open at a page, or ``Contents.empty("minecraft:lectern")``, no book --
  its ``has_book`` written from ``c`` and ``powered=false``, facing ``d``,
  the side its reader stands on: the game's ``facing`` is that side
  (``LecternBlock.getStateForPlacement`` sets the opposite of the way the
  player placing it looks, javap 26.3);
* ``Part.bulb(at, block=b, lit=False)``: a waxed copper bulb ``b``, any of
  the four waxed stages and ``minecraft:waxed_copper_bulb`` when left out,
  ``lit`` or not, ``powered=false``;
* ``Part.note(at, pitch=p, instrument=i)``: ``minecraft:note_block`` at
  ``note`` ``p``, 0 to 24, its ``instrument`` ``i``, one of the twenty the
  block under a note block gives, and ``powered=false``. A head's
  instrument is refused: a note block sounds one only with the head
  standing over it, a cell the rule keeps clear;
* ``Part.crop(at, plant, age=None)``: one plant of :data:`CROPS` -- nether
  wart on soul sand, and wheat, carrots, potatoes and beetroots on
  farmland -- at ``age``, ripe (its last age) when left out: a plant the
  writer lays and the machine's own work removes;
* ``Part.rail(at, joins, kind="plain", powered=False)``:
  ``minecraft:rail``, or ``minecraft:powered_rail`` with ``kind="powered"``,
  lying flat and dry, its ``shape`` the two sides of its cell ``joins``
  names -- straight, or a corner for a plain rail -- and a powered rail's
  ``powered`` its rest value. A minecart may stand in a rail's cell;
* ``Part.villager(at, type="plains")``: a villager of ``type`` standing in
  ``at``, written unemployed: an entity part, as a cart is;
* ``Part.tnt(at)``: ``minecraft:tnt[unstable=false]``, a charge, which a
  machine's own work spends: a circuit holding one is destructive;
* ``Part.stream(at, unit=u, cell=c)``: one cell of flowing water, its
  state the one the game settled at cell ``c`` of the captured unit ``u``
  (:mod:`.captured`), read from the captured table when the part is made
  and never given: a level alone does not say which layout of sources
  made it, so the game is asked (``python tools/probe_machines.py
  --version 26.4 --family captures``). Never a source, which is
  ``Part.water``, and never a bubble column, which is ``Part.bubbles``;
* ``Part.bubbles(at, drag=False)``:
  ``minecraft:bubble_column[drag=...]``, a column pushing up, or dragging
  down with ``drag``, written itself, since a column's state is its
  floor's alone: soul sand under a column that pushes up, a magma block
  under one that drags down;
* ``Part.lava(at)``: one still source, ``minecraft:lava[level=0]``, in a
  cell of its own -- the blade of a cooker -- and the only way a circuit
  holds lava: ``Part.block`` refuses lava and points here, a circuit read
  off a world or a file reads a source as this part, and flowing lava is
  refused. A circuit holding one needs ``("box", cell)`` where it stands
  (:attr:`~.circuit.Circuit.needs`), a need of its own kind, which the
  writer judges: the lava walled in on every side and under it, and
  nothing within its reach for fire to take;
* ``Part.turf(at)``: ``minecraft:grass_block[snowy=false]``, the grass a
  sheep bites. Its cell found as the other block of its pair,
  ``minecraft:dirt``, is the turf bitten, which is at rest, and the writer
  lays it again as grass. A sheep bites a grass block laid with
  ``Part.block`` all the same -- the game asks the block alone
  (``EatBlockGoal``, javap 26.4.1) -- but the circuit does not know it as
  turf, so its cell found dirt is not taken as at rest. A schematic keeps
  its turf as ``Turf`` in its intent; a circuit read off a world, which
  has none, reads every grass block as a plain block;
* ``Part.hive(at, front=)``: ``minecraft:beehive`` at ``honey_level`` 0,
  facing ``front``, the side its bees fly in and out by, holding the empty
  beehive's block entity. What fills it is play: its bees and their flower
  are read as the empty hive (``Contents.read``), and its level is the
  bees' and the shears'. A bee nest, the same class, is refused;
* ``Part.sapling(at, tree="birch")``: a sapling of :data:`SAPLINGS`,
  ``minecraft:birch_sapling[stage=0]``, which stands to its tree as a crop
  does to its plant: its cell grows the sapling at any stage and the
  trunk's log without being told;
* ``Part.bed(at, head=d, half="foot", color="red")``: one half of a bed,
  ``minecraft:red_bed`` facing ``d``, ``occupied=false``, its ``part`` the
  ``half``. ``d`` is the side of the *foot's* cell the pillow lies on, for
  both halves alike, so the two halves of one bed take one ``head=``: that
  side is the game's own ``facing`` (``AbstractBedBlock.
  getConnectedDirection`` is ``FACING`` from the foot and its opposite
  from the head, javap 26.4.1). ``color`` is one of :data:`BEDS`, red
  alone, the one color a run has slept in. A bed keeps no block entity in
  any game read here, so a half is a plain block and holds nothing. It is
  laid with nobody in it, always: ``occupied`` is play, a sleeper's;
* ``Part.portal(at, axis=a)``: one cell of a lit portal,
  ``minecraft:nether_portal[axis=a]``, ``a`` the way its sheet runs: ``x``
  east to west, ``z`` north to south. The game keeps a cell only inside a
  complete frame of obsidian (``PortalShape``), which one cell cannot see:
  the frame is the rule's to lay.

A piston is written retracted, at rest, always: no argument names its
``extended``, and no part writes a piston's arm or a moving piston. Its arm
comes out when it is powered, which is play. An observer is written
unpowered, always: one written into a chunk ``powered=true``, with no tick
scheduled, is never cleared -- only its own tick clears it
(``ObserverBlock.tick``), or ``ObserverBlock.onPlace`` when the game itself
places one over another block (javap 26.3), and an offline write runs
neither -- so no argument names it, as a button's press.
A lectern is written unpowered, always: a page turn powers it and
schedules the tick 2 on that clears it (``LecternBlock.signalPageChange``
and ``tick``, javap 26.3), so one stored ``powered=true`` with no tick
scheduled stays powered, as an observer would; its ``has_book`` follows
from what it holds, so no argument names either. A copper bulb is written
unpowered, always: the game sets its ``powered`` to the signal that reaches
it in the update that may flip it (``CopperBulbBlock.checkAndFlip``, javap
26.3), so a rule declares its ``lit`` alone, a rest value. A copper bulb
that is not waxed is refused: its own class,
``WeatheringCopperBulbBlock``, is none the signal model judges, and each
stage of it but the oxidized one turns into the next on a random tick, so
its waxed form is the one to name.
A note block is written unpowered, always: the game sets its ``powered`` to
the signal that reaches it at its neighbor update, in that tick and with no
tick scheduled (``NoteBlock.neighborChanged``, javap 26.4), so no argument
names it. Its ``instrument`` is what the block under it gives
(``NoteBlock.setInstrument``), which one cell cannot see: a rule lays the
right block under each note, and a note block stored with another
instrument is not at rest, which the writer's rest check refuses.
A crop is the one part a machine's own work takes away: a piston's arm
pops it (its push reaction is ``POPPED``), and its drop is the harvest. So
a circuit holding one keeps its cell's growth without being told -- its
own plant, at any age (:attr:`~.circuit.Circuit.grows`) -- lets a stroke's
arm enter its cell and cut it (:meth:`~.circuit.Circuit.cuts`), and reads
the cell empty, the row after a harvest, as at rest. Its ``age`` is the
age the writer plants it at; what it grows to after is play.
A sapling is planted the same way and taken away twice over: the tree puts
its log in the sapling's cell, and what fells the tree empties it. So its
cell found empty is at rest, said ``cut:`` and planted again by the writer;
found holding the log, or the sapling at its next stage, it is grown and
left as it stands. It declares no light: a sapling survives in the dark,
and only its growth asks for light (``SaplingBlock.randomTick``, javap
26.4.1), which the rule brings. Only its own cell is its part's to name: the
trunk, the leaves and wherever a rule pushes the logs are the rule's, by
``Circuit(grows=)``.
TNT is another: a charge is primed where a signal reaches the cell it is
set down in (``TntBlock.onPlace`` and ``neighborChanged`` call ``prime``
and remove the block, javap 26.4), and a primed charge is an entity, no
block. So its cell found empty is the charge spent, as a crop's cell found
empty is the plant cut, and a flight that leaves it primed says so
(``Flight.spends``). It is written stable, ``unstable=false``, always: an
unstable TNT primes when it is broken, which no rule here asks, so no
argument names it.
A detector's ``power`` is what the sky and the clock give it, re-read every
20 game ticks (``DaylightDetectorBlock.tickEntity``), so it is declared as
a lamp's ``lit`` is, and it needs the sky over it (:attr:`.Circuit.needs`).
A trapdoor is written shut and unpowered, always: no argument names its
``open`` or ``powered``, since the game sets both from the signal it reads
(``TrapDoorBlock.neighborChanged``, javap 26.3), and an open one is play.
A copper trapdoor that is not waxed is refused: its own class,
``WeatheringCopperTrapDoorBlock``, is none the signal model judges, and
each stage of it but the oxidized one turns into the next on a random tick
(its ``isRandomlyTicking`` is ``WeatheringCopper.getNext(block)``, javap
26.3), another block, so its waxed form is the one to name.

``on=`` is the block a part stands or hangs on. ``handle=`` is which way a
lever or a button on a floor or ceiling lies, the four compass words,
north when left out (the block's own default): its ``facing`` there
decides no signal and no footing, only the shape
(``FaceAttachedHorizontalDirectionalBlock.getConnectedDirection`` reads
``facing`` only for a wall), yet it turns with a frame, so without it a
part could not be turned and stay a part. On a wall the facing follows
from ``on=`` and ``handle=`` is refused.

``powered``, ``locked``, ``lit``, ``enabled``, ``triggered``, a
comparator's ``output`` and a detector's ``power`` are the part's **rest
values**: play properties a
rule declares, which the circuit keeps as given and the writer's rest
check judges. A button and a plate are written unpressed, always: a
pressed one with no scheduled tick never releases, and a machine is
written with none. A barrel is written closed, a furnace unlit and a chest
single and dry, always: no argument names a barrel's ``open``, a furnace's
``lit`` or a chest's ``type``. Dust power is the one play value the circuit
settles itself, since no rule can be asked to spell it cell by cell.

**What a block holds, and what stands in a cell.** A block part whose block
keeps a block entity holds its contents (:attr:`Part.contents`), a
:class:`~heaton_voxel.craft.contents.Contents`: a container's ``items`` --
:class:`~heaton_voxel.craft.contents.Stack` values in a list, slot k the
k-th and None an empty slot, or a mapping ``{slot: Stack}``, as
``Contents.container`` takes them -- and a comparator's ``output``. A
hopper is written at ``TransferCooldown`` 0, what every idle hopper holds
once the game has ticked it: ``HopperBlockEntity.pushItemsTick`` sets 0
wherever the hopper is not counting down (javap, 26.3), so a written
machine holds still at rest. An entity part writes no block: its ``cells``
are empty, its :attr:`Part.occupant` is an
:class:`~heaton_voxel.craft.contents.Occupant`, and ``at`` is the cell it
stands or hangs in, which a circuit keeps clear. ``Part.cart`` takes no
facing, though a cart's yaw decides two things under
``OldMinecartBehavior``, the rules a world's carts follow unless it
enables ``minecart_improvements``
(``AbstractMinecart.useExperimentalMovement``; javap, 26.3). One is
whether it and another cart push each other. Each cart's tick, on rails
or off, finds the carts in its box grown by 0.2 each way in x and z
(``OldMinecartBehavior.pushAndPickupEntities``), which takes in a cart
written in any of the eight cells round its own on its level, a minecart
being 0.98 wide (``EntityTypes``); and the two push each other only where
the line between them lies within about 37 degrees of the found cart's
yaw line, (cos yaw, 0, sin yaw): an absolute dot product of at least 0.8
(``AbstractMinecart.pushOtherMinecart``). So either one's yaw can set
both moving. The other is where a rider gets off
(``AbstractMinecart.getDismountLocationForPassenger``, through
``getMotionDirection``). With no other cart in reach and no rider, a
cart's yaw decides nothing under those rules.

**What ``Part.block`` takes** is a plain block. The first of these that
applies to a block is why it is not one (:func:`_plain`): any of the game's
airs (a cell kept empty is volume); ``minecraft:structure_void``; a block
that keeps a block entity (a moving piston, a piston's stroke in progress;
a block one of the parts above writes, named by that part; a trapped chest,
whose part comes with M4; or any other, which no part writes yet); one that
holds fluid, a waterlogged state included, still water sent to
``Part.water``, a bubble column to ``Part.bubbles``, and lava, flowing
water and every other wet state refused, naming it; a
block a part here writes -- a piston, slime, honey, an observer, a plain
and a powered rail and TNT among them; any other block that reads a signal
-- a door, an activator or a detector rail -- which is a part with a rest
rule of its own when its phase brings one; a signal source the game aims (a
lightning rod, a tripwire hook); a target holding the power a hit leaves
it, which only a scheduled tick takes away again, so a target is written at
power 0 as a button is written unpressed; a sticky block no part writes; a
piston's arm, which stands only while its piston is out; and a block naming
a property a block update derives -- a fence's sides, a stair's shape --
which the circuit settles from its neighbors.

Each mapping is held three ways: to the generated facts of
:mod:`~heaton_voxel.craft.block_facts` (what each state gives off, which
way, what it stands on, what dust joins), to every frame a circuit is
placed by, and to the game itself, by a rig per heading run in its test
server with a twin built to fail (:mod:`.rigs`) -- but for the observer and
the detector, which no rig holds: they meet the game in the catalog slices
built on them, the observer in ``ObserverTap`` and the detector in
``NightLights`` and ``DaylightClock``; and for the trapdoor, which no rig
holds either and which meets the game in ``HatchEntrance``, the catalog's
"trapdoor and lever", whose vendored ``entrances`` records
``tests/test_group2_runs.py`` holds it to -- an iron and an oak trapdoor
opened by a lever, and nothing else; and for the lectern, the waxed copper
bulb and the painting, which no rig holds and which meet the game in group
5's rules: the bulb in ``JebDoor``, the lectern in ``BookKey`` and the
painting in ``PaintingDoor``, besides the contents cases the probe asks of
the lectern and the painting; and for the note block, which no rig holds
and which meets the game in group 8's ``NoteSequencer``; and for the crop,
which no rig holds and which meets the game in group 9's
``PistonHarvester``; and for the rail and the villager, which no rig holds
and which meet the game in group 10's rules, the rail in ``CartStation``
and the villager in ``TradingHall``; and for TNT, which no rig holds and
which meets the game in group 11's ``Bomber``; and for the stream and the
bubble column, which no rig holds and which meet the game in group 12's
rules, the stream in ``ItemStream`` and ``BubbleLift`` and the column in
``BubbleLift``; and for lava and turf, which no rig holds and which meet
the game in group 14's rules, the lava in ``ChickenCooker`` and the turf in
``ShearStation``; and for the hive and the sapling, which no rig holds and
which meet the game in group 15's rules, the hive in ``HoneyStation`` and
the sapling in ``TreeFarm``; and for the bed and the portal, which no rig
holds and which meet the game in group 17's rules, the bed in ``IronFarm``
and the portal in ``PortalGoldFarm``.

A part read off a world or a schematic is the part its state is, with its
contents where its block keeps a block entity (:func:`_inferred`), and an
entity read back is the entity part it is (:func:`_entity_part`); a legal
state no constructor names -- a pressed button, a door, a powered
observer -- is kept **as found** (:func:`_found`), a part no session
types, which never holds a block entity. A circuit is read at rest: a
retracted piston is its part, while a piston with its arm out and a
piston's arm are refused, never kept as found; and a waterlogged rail,
which has no rest rule, is refused too, never kept as found. A flat, dry
plain or powered rail is :meth:`Part.rail`; a sloping one, an activator
and a detector rail are kept as found. A bubble column is
:meth:`Part.bubbles`, by its class, ``BubbleColumnBlock``; flowing water
is kept as found by the part it is, since a level alone does not say which
capture made it: a circuit read off a world refuses it
(``Circuit.read``), and one read out of a schematic is a stream only where
the schematic's intent names its capture (``Circuit.from_schematic``). A
half of a red bed with nobody in it is :meth:`Part.bed` and a portal's cell
:meth:`Part.portal`; a bed somebody sleeps in and a bed of another color or
of straw, which no part writes, are kept as found.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID
from ..._plan import as_state, refuse_many
from ...block_facts import (block_entity_of, classes_of, family_of,
                            holds_fluid, instrument_of, mechanics,
                            works_above_note_block)
from ...block_registry import BLOCK_IDS, GAME_VERSION, properties_of
from ...blockinfo import check_state
from ...contents import (MINECART_KINDS, Contents, Occupant, Stack, kind_of,
                         noun)
from ...geometry import COMPASS, OPPOSITE
from ...style import FROM_PALETTE
from .._common import _derived, _empty
from .casing import rows as _role_rows

__all__ = ["BEDS", "CROPS", "PART_KINDS", "Part", "SAPLINGS"]

#: Every kind of part, in the order :meth:`Circuit.describe` counts them.
#: Append-only: a later phase adds a kind at the end.
PART_KINDS = ("block", "dust", "repeater", "torch", "lever", "button",
              "plate", "lamp", "found",
              "hopper", "dropper", "dispenser", "chest", "barrel", "furnace",
              "comparator", "frame", "cart",
              "piston", "slime", "honey",
              "observer", "detector",
              "trapdoor",
              "water",
              "lectern", "bulb", "painting",
              "note",
              "crop",
              "rail", "villager",
              "tnt",
              "stream", "bubbles",
              "lava", "turf",
              "hive", "sapling",
              "bed", "portal")

#: What a torch stands or hangs on: the block below it, or one beside it.
_TORCH_ON = ("down", "north", "south", "east", "west")

#: What a lever, a button or an item frame hangs on: any of the six.
_HUNG_ON = ("down", "up", "north", "south", "east", "west")

#: The six sides, in the order a refusal names them: where a dropper or a
#: dispenser fires and where a barrel's lid is.
_SIX = _HUNG_ON

#: Where a piston's arm pushes out: any of the six.
_PUSHING = _HUNG_ON

#: The side an observer watches: any of the six.
_WATCHING = _HUNG_ON

#: The four sides, in the order a refusal names them: where a chest's or a
#: furnace's front faces, and the side an open trapdoor stands against.
_FOUR = ("north", "south", "east", "west")

#: Where a hopper sends items: down, or one of the four sides. The game's
#: hopper has no facing up (``HopperBlock.FACING`` is
#: ``BlockStateProperties.FACING_HOPPER``, javap 26.3).
_HOPPER_INTO = ("down", "north", "south", "east", "west")

#: What ``Part.furnace``'s kind= names: the three blocks of the furnace
#: family, by their ids without the namespace.
_FURNACE_KINDS = ("furnace", "smoker", "blast_furnace")

#: A comparator's two modes, as its block's ``mode`` names them.
_MODES = ("compare", "subtract")

#: The game's own properties a part sets from its intent, refused as
#: keywords so that no direction is ever given in the game's words -- but
#: where the game's word is the intent itself: a villager's ``type=``, a
#: bed's ``half=`` and a portal's ``axis=``, each an argument its own
#: constructor names.
_RAW = frozenset(("facing", "face", "axis", "rotation", "orientation",
                  "shape", "half", "hinge", "type", "attachment", "north",
                  "south", "east", "west", "up", "down"))

#: For each constructor: what it takes, said in its refusal; why a raw
#: property is no argument of it; and its arguments, for any other word.
_TAKES = {
    "block": (
        "the block, its own properties written in it, and casing=",
        "a block's own properties go in the block itself, as "
        "minecraft:oak_stairs[facing=east] names its facing, and the ones "
        "a block update derives -- a fence's sides, a stair's shape -- the "
        "circuit settles from its neighbors",
        "the block and casing="),
    "dust": (
        "dot=, whether a lone dust stays a dot",
        "the circuit derives a dust's sides and power from its neighbors",
        "dot="),
    "repeater": (
        "toward=, the side its signal leaves by",
        "a repeater's facing is its input side in the game, which a facing "
        "given by hand gets backwards",
        "toward=, delay=, powered= and locked="),
    "torch": (
        "on=, the block it stands on or hangs on",
        "a wall torch's facing points away from the block it hangs on, "
        "which a facing given by hand gets backwards",
        "on= and lit="),
    "lever": (
        "on=, the block it hangs on, and handle=, which way it lies on a "
        "floor or ceiling",
        "a lever's face and facing follow from the block it hangs on, and "
        "on a wall it faces away from it, which a facing given by hand gets "
        "backwards",
        "on=, handle= and powered="),
    "button": (
        "on=, the block it hangs on, and handle=, which way it lies on a "
        "floor or ceiling",
        "a button's face and facing follow from the block it hangs on, and "
        "on a wall it faces away from it, which a facing given by hand gets "
        "backwards",
        "on=, block= and handle="),
    "plate": (
        "block=, one of the game's pressure plates",
        "a plate stands on the block below it and has no side to aim",
        "block="),
    "lamp": (
        "lit=, its rest value",
        "a lamp has no side to aim",
        "lit="),
    "hopper": (
        "into=, the side it sends items to",
        "a hopper's facing is the side it sends items to, which into= "
        "names, and never up",
        "into=, items= and enabled="),
    "dropper": (
        "firing=, the side it fires out of",
        "a dropper's facing is the side it fires out of, which firing= "
        "names",
        "firing=, items= and triggered="),
    "dispenser": (
        "firing=, the side it fires out of",
        "a dispenser's facing is the side it fires out of, which firing= "
        "names",
        "firing=, items= and triggered="),
    "chest": (
        "front=, the side its front faces",
        "a chest's facing is the side its front faces, which front= names, "
        "and a part writes a single chest, dry",
        "front= and items="),
    "barrel": (
        "lid=, the side its lid is on",
        "a barrel's facing is the side its lid is on, which lid= names, and "
        "a part writes it closed",
        "lid= and items="),
    "furnace": (
        "front=, the side its front faces, and kind=",
        "a furnace's facing is the side its front faces, which front= "
        "names, and a part writes it unlit",
        "front=, kind= and items="),
    "comparator": (
        "toward=, the side its signal leaves by",
        "a comparator's facing is its input side in the game, which a "
        "facing given by hand gets backwards",
        "toward=, mode=, powered= and output="),
    "frame": (
        "on=, the block it hangs on, and turns=, the eighth turns of what "
        "it holds",
        "an item frame faces away from the block it hangs on, which a "
        "facing given by hand gets backwards, and what it holds is turned "
        "by turns=",
        "on=, item=, turns= and glow="),
    "painting": (
        "variant=, what it shows, and on=, the block it hangs on",
        "a painting faces away from the block it hangs on, which a facing "
        "given by hand gets backwards",
        "variant= and on="),
    "cart": (
        "kind=, which minecart it is",
        "a minecart off a rail faces nothing a part names",
        "kind= and items="),
    "piston": (
        "pushing=, the side its arm pushes out of",
        "a piston's facing is the side its arm pushes out of, which "
        "pushing= names",
        "pushing= and sticky="),
    "slime": (
        "its cell alone",
        "a slime block has no side to aim",
        None),
    "honey": (
        "its cell alone",
        "a honey block has no side to aim",
        None),
    "observer": (
        "watching=, the side it watches",
        "an observer's facing is the side it watches, and its signal leaves "
        "by the side opposite, which a facing given by hand gets backwards",
        "watching="),
    "detector": (
        "inverted= and power=, its rest value",
        "a daylight detector has no side to aim",
        "inverted= and power="),
    "trapdoor": (
        "the block, against=, the side its open panel stands against, and "
        "top=",
        "a trapdoor's facing is the side opposite the one its open panel "
        "stands against, which a facing given by hand gets backwards, and "
        "its half is top=",
        "the block, against= and top="),
    "water": (
        "its cell alone",
        "a part writes still water, a source at level 0, which has no side "
        "to aim",
        None),
    "lectern": (
        "contents=, what it holds, and reader=, the side its reader stands "
        "on",
        "a lectern's facing is the side its reader stands on, which reader= "
        "names",
        "contents= and reader="),
    "bulb": (
        "the block, a waxed copper bulb, and lit=, its rest value",
        "a copper bulb has no side to aim",
        "the block and lit="),
    "note": (
        "pitch=, its note, and instrument=, the instrument the block under "
        "it gives",
        "a note block has no side to aim",
        "pitch= and instrument="),
    "crop": (
        "the plant, one of the crops a machine cuts, and age=",
        "a crop stands on the block below it and has no side to aim, and "
        "its age is age=",
        "the plant and age="),
    "rail": (
        "the joins, the two sides it joins, kind= and powered=",
        "a rail's shape is the two sides it joins, which the joins name, "
        "and a part writes it flat and dry",
        "the joins, kind= and powered="),
    "villager": (
        "type=, the villager's type",
        "a villager stands in its cell and has no side to aim, and its "
        "type is type=",
        "type="),
    "tnt": (
        "its cell alone",
        "TNT has no side to aim",
        None),
    "stream": (
        "unit= and cell=, the captured unit and its cell the game settled "
        "its water at",
        "flowing water has no side a part aims: its level is the one the "
        "game settled, read from the captured table",
        "unit= and cell="),
    "bubbles": (
        "drag=, whether it drags down",
        "a bubble column has no side to aim, and its drag is its floor's",
        "drag="),
    "lava": (
        "its cell alone",
        "a part writes still lava, a source at level 0, which has no side "
        "to aim",
        None),
    "turf": (
        "its cell alone",
        "a part writes turf as a grass block with no snow on it, which has "
        "no side to aim",
        None),
    "hive": (
        "front=, the side its bees fly in and out by",
        "a beehive's facing is the side its bees fly in and out by, which "
        "front= names",
        "front="),
    "sapling": (
        "tree=, the tree it grows into",
        "a sapling stands on the block below it and has no side to aim",
        "tree="),
    "bed": (
        "head=, the side of its foot's cell the pillow lies on, half= and "
        "color=",
        "a bed's facing is the side of its foot's cell the pillow lies on, "
        "which head= names for both halves alike, and its part is half=",
        "head=, half= and color="),
    "portal": (
        "axis=, the way its sheet runs",
        "a portal has no side to aim, and the way its sheet runs is axis=",
        "axis="),
}

#: Each intent argument at the default a part's repr leaves out: the rest
#: values each constructor takes as a flag, a container's empty items, and
#: the furnace's, the comparator's and the frame's other defaults.
_REST = {
    ("block", "casing"): False,
    ("dust", "dot"): False,
    ("repeater", "powered"): False,
    ("repeater", "locked"): False,
    ("torch", "lit"): True,
    ("lever", "powered"): False,
    ("lamp", "lit"): False,
    ("hopper", "items"): (),
    ("hopper", "enabled"): True,
    ("dropper", "items"): (),
    ("dropper", "triggered"): False,
    ("dispenser", "items"): (),
    ("dispenser", "triggered"): False,
    ("chest", "items"): (),
    ("barrel", "items"): (),
    ("furnace", "kind"): "furnace",
    ("furnace", "items"): (),
    ("comparator", "mode"): "compare",
    ("comparator", "powered"): False,
    ("comparator", "output"): 0,
    ("frame", "item"): None,
    ("frame", "turns"): 0,
    ("frame", "glow"): False,
    ("cart", "items"): (),
    ("piston", "sticky"): False,
    ("detector", "inverted"): False,
    ("detector", "power"): 0,
    ("trapdoor", "top"): True,
    ("bulb", "block"): "minecraft:waxed_copper_bulb",
    ("bulb", "lit"): False,
    ("rail", "kind"): "plain",
    ("rail", "powered"): False,
    ("bubbles", "drag"): False,
    ("sapling", "tree"): "birch",
    ("bed", "half"): "foot",
    ("bed", "color"): "red",
}

#: The default of an intent argument :data:`_REST` names none for: equal
#: to no value, so a part's repr always shows that argument.
_NO_DEFAULT = object()

#: The classes whose blocks a part here writes, each to the part that
#: writes it: what Part.block sends to that part instead. A class anywhere
#: in a block's chain: every button's and every plate's.
_PART_CLASSES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "torch",
    "LeverBlock": "lever",
    "ButtonBlock": "button",
    "BasePressurePlateBlock": "plate",
    "RedstoneLampBlock": "lamp",
    "PistonBaseBlock": "piston",
    "SlimeBlock": "slime",
    "HoneyBlock": "honey",
    "ObserverBlock": "observer",
    "TrapDoorBlock": "trapdoor",
    "CopperBulbBlock": "bulb",
    "NoteBlock": "note",
    "TntBlock": "tnt",
    "AbstractBedBlock": "bed",
    "NetherPortalBlock": "portal",
})

#: A trapdoor's own class: the blocks :meth:`Part.trapdoor` writes. Only by
#: the own class, since the four copper trapdoors that are not waxed carry
#: it behind their own (:data:`_WEATHERING_TRAPDOOR`).
_TRAPDOOR = "TrapDoorBlock"

#: The own class of the four copper trapdoors that are not waxed, with
#: ``TrapDoorBlock`` behind it in their chain: turned away by it before
#: :data:`_PART_CLASSES` is looked up through that chain.
_WEATHERING_TRAPDOOR = "WeatheringCopperTrapDoorBlock"

#: The blocks that keep a block entity and that a part here writes, by the
#: block's own class (the first of ``classes_of``), each to the part that
#: writes it: what Part.block sends to that part instead. By the own class,
#: so a dropper, whose chain holds ``DispenserBlock`` too, is the
#: dropper's, and a copper chest, whose chain holds ``ChestBlock``, is no
#: chest part's: Part.chest writes ``minecraft:chest`` alone.
_CONTENTS_CLASSES = MappingProxyType({
    "HopperBlock": "hopper",
    "DropperBlock": "dropper",
    "DispenserBlock": "dispenser",
    "ChestBlock": "chest",
    "BarrelBlock": "barrel",
    "FurnaceBlock": "furnace",
    "SmokerBlock": "furnace",
    "BlastFurnaceBlock": "furnace",
    "ComparatorBlock": "comparator",
    "DaylightDetectorBlock": "detector",
    "LecternBlock": "lectern",
    "BeehiveBlock": "hive",
})

#: A moving piston's class: a travel in progress, which no circuit holds
#: as a block. Its block entity comes only with the travel that places it,
#: holding the block the travel sets down there.
_MOVING_PISTON = "MovingPistonBlock"

#: A trapped chest's own class: a signal source while it is open, whose
#: part comes with M4.
_TRAPPED_CHEST = "TrappedChestBlock"

#: A piston's arm, which stands only while its piston is out.
_PISTON_HEAD = "PistonHeadBlock"

#: A piston's and a sticky piston's own class: what a circuit read back
#: refuses with its arm out.
_PISTON_BASE = "PistonBaseBlock"

#: The two blocks :meth:`Part.piston` writes, plain and sticky.
_PISTON = "minecraft:piston"
_STICKY_PISTON = "minecraft:sticky_piston"

#: The block :meth:`Part.detector` writes.
_DETECTOR = "minecraft:daylight_detector"

#: The block :meth:`Part.lectern` writes.
_LECTERN = "minecraft:lectern"

#: The block :meth:`Part.hive` writes, and its own class, which a bee nest
#: shares and no part writes: known apart by id.
_HIVE = "minecraft:beehive"
_HIVE_CLASS = "BeehiveBlock"

#: The own class of the four waxed copper bulbs, the blocks
#: :meth:`Part.bulb` writes: by the own class only, since the four that are
#: not waxed carry it behind their own (:data:`_WEATHERING_BULB`).
_BULB_CLASS = "CopperBulbBlock"

#: The own class of the four copper bulbs that are not waxed, with
#: ``CopperBulbBlock`` behind it in their chain: turned away by it before
#: :data:`_PART_CLASSES` is looked up through that chain, as a copper
#: trapdoor that is not waxed is.
_WEATHERING_BULB = "WeatheringCopperBulbBlock"

#: The bulb :meth:`Part.bulb` writes when no block is named.
_BULB = "minecraft:waxed_copper_bulb"

#: The block :meth:`Part.tnt` writes, and the one state it writes of it:
#: stable, ``unstable=false``.
_TNT = "minecraft:tnt"
_STABLE_TNT = BlockState(_TNT, {"unstable": "false"}).canonical()

#: The block :meth:`Part.water` writes, and the one state it writes of it:
#: still water, a source, ``level`` 0 (``LiquidBlock.getFluidState`` reads
#: a level of 0 as a source; javap 26.3).
_WATER = "minecraft:water"
_SOURCE = BlockState(_WATER, {"level": "0"}).canonical()

#: Lava, and the one state of it a part writes: still lava, a source,
#: ``level`` 0, which :meth:`Part.lava` alone writes.
_LAVA = "minecraft:lava"
_LAVA_SOURCE = BlockState(_LAVA, {"level": "0"}).canonical()

#: What :meth:`Part.block` adds to :func:`_plain`'s words for lava, which
#: name still water alone: the one way a circuit holds lava.
_LAVA_SAID = ("-- but for one still source of lava, in a box, which "
              "Part.lava writes and no other part")

#: Turf, the block :meth:`Part.turf` writes, and the one state of it it
#: writes, no snow on it; and the other block of its pair, what a sheep's
#: bite leaves (``EatBlockGoal``, javap 26.4.1), which stands at rest in a
#: turf's cell.
_TURF = "minecraft:grass_block"
_TURF_STATE = BlockState(_TURF, {"snowy": "false"}).canonical()
_BITTEN = "minecraft:dirt"

#: The block :meth:`Part.bubbles` writes, and its class, by which a column
#: read back is that part.
_BUBBLE_COLUMN = "minecraft:bubble_column"
_BUBBLE_CLASS = "BubbleColumnBlock"

#: The run that settles the captured table :meth:`Part.stream` reads, said
#: in every refusal of a unit or a cell the table lacks: at the game the
#: block registry was generated from, the one every verdict is run at.
_CAPTURES_RUN = (f"python tools/probe_machines.py --version {GAME_VERSION} "
                 f"--family captures")

#: The block :meth:`Part.note` writes, and its class.
_NOTE_BLOCK = "minecraft:note_block"
_NOTE_CLASS = "NoteBlock"

#: The instruments a note block sounds a head's, from a head standing over
#: it (``worksAboveNoteBlock``), derived from the generated facts: no part
#: writes one, since a rule keeps the cell over a note clear.
_HEAD_INSTRUMENTS = frozenset(instrument_of(name) for name in BLOCK_IDS
                              if works_above_note_block(name))

#: The instruments :meth:`Part.note` takes, in the order the game's
#: registry lists a note block's ``instrument`` values: every one but a
#: head's, the twenty a block under a note block gives it.
_NOTE_INSTRUMENTS = tuple(
    value for value in properties_of(_NOTE_BLOCK)["instrument"]
    if value not in _HEAD_INSTRUMENTS)

#: The pitches a note block holds, its ``note``: two octaves of semitones.
_PITCHES = range(25)


class _Crop(tuple):
    """What a crop of :data:`CROPS` is: ``(ripe, soil)``, its last age and
    the block it stands on."""

    __slots__ = ()

    def __new__(cls, ripe: int, soil: str):
        return tuple.__new__(cls, (ripe, soil))

    @property
    def ripe(self) -> int:
        """Its last age: what ``Part.crop`` plants when no age is given."""
        return self[0]

    @property
    def soil(self) -> str:
        """The block it stands on, by the game's own footing tag."""
        return self[1]

    def __repr__(self) -> str:
        return f"Crop(ripe={self[0]}, soil={self[1]!r})"


#: The plants :meth:`Part.crop` lays, by block id, each with its last age
#: and the block it stands on: nether wart, 0 to 3 on soul sand (the game's
#: ``supports_nether_wart``, 26.4), and for tranche C's fields wheat,
#: carrots and potatoes, 0 to 7, and beetroots, 0 to 3, on farmland
#: (``supports_crops``). By id, never by class: ``CropBlock`` is also the
#: torchflower crop's class, which is no crop here, and the pitcher crop is
#: a double plant; both are read back as the plain blocks they are. A
#: farmland crop is never cut by an arm or a block left over its farmland,
#: which turns it to dirt (``Part.crop``).
CROPS = MappingProxyType({
    "minecraft:nether_wart": _Crop(3, "minecraft:soul_sand"),
    "minecraft:wheat": _Crop(7, "minecraft:farmland"),
    "minecraft:carrots": _Crop(7, "minecraft:farmland"),
    "minecraft:potatoes": _Crop(7, "minecraft:farmland"),
    "minecraft:beetroots": _Crop(3, "minecraft:farmland"),
})


class _Sapling(tuple):
    """What a tree of :data:`SAPLINGS` is: ``(sapling, log, leaves, soil,
    trunk)``, its blocks by id, the block a rule plants it on, and the
    fewest and most logs its trunk stands."""

    __slots__ = ()

    def __new__(cls, sapling: str, log: str, leaves: str, soil: str,
                trunk: tuple):
        return tuple.__new__(cls, (sapling, log, leaves, soil, trunk))

    @property
    def sapling(self) -> str:
        """The sapling's block: what ``Part.sapling`` plants."""
        return self[0]

    @property
    def log(self) -> str:
        """The trunk's block, which the tree puts in the sapling's cell."""
        return self[1]

    @property
    def leaves(self) -> str:
        """The foliage's block."""
        return self[2]

    @property
    def soil(self) -> str:
        """The block a rule plants it on: one the tree does not turn to
        dirt and no grass spreads to."""
        return self[3]

    @property
    def trunk(self) -> tuple:
        """``(fewest, most)``: how many logs its trunk stands, the one in
        the sapling's cell among them."""
        return self[4]

    def __repr__(self) -> str:
        return (f"Sapling(sapling={self[0]!r}, log={self[1]!r}, "
                f"leaves={self[2]!r}, soil={self[3]!r}, trunk={self[4]!r})")


#: The trees :meth:`Part.sapling` plants, by the word ``tree=`` takes:
#: birch alone, on coarse dirt, which the tree keeps where it turns grass
#: to dirt. ``TreeGrower.BIRCH`` (javap 26.4.1) grows one of two features,
#: ``birch``, or ``birch_bees_005`` where a flower stands within 2 across
#: and 1 up or down of the sapling. Each is one straight trunk of 5 to 7
#: logs (``straight_trunk_placer``, ``base_height`` 5 and ``height_rand_a``
#: 2, in the jar's ``data/minecraft/worldgen/feature/``), and the second
#: carries a bee nest one time in 20, so a rule keeps flowers away. Every
#: other sapling stays a plain block, one whose tree no rule here fells.
SAPLINGS = MappingProxyType({
    "birch": _Sapling("minecraft:birch_sapling", "minecraft:birch_log",
                      "minecraft:birch_leaves", "minecraft:coarse_dirt",
                      (5, 7)),
})

#: Each tree's word by its sapling's block, the other way round.
_SAPLING_TREES = MappingProxyType({tree.sapling: word
                                   for word, tree in SAPLINGS.items()})

#: The beds :meth:`Part.bed` lays, by the word ``color=`` takes, each to its
#: block: red alone, the one color villagers have slept in in a run of the
#: game's, as :data:`SAPLINGS` is birch alone. A bed of any other color is no
#: part's, and neither is the straw bed (``StrawBedBlock``), which has none.
BEDS = MappingProxyType({"red": "minecraft:red_bed"})

#: Each bed's color by its block, the other way round.
_BED_COLORS = MappingProxyType({block: word for word, block in BEDS.items()})

#: The two halves of a bed, as the game's ``part`` names them: the foot,
#: which a bed is placed by, and the head, where the pillow lies.
_BED_HALVES = ("foot", "head")

#: The block :meth:`Part.portal` writes, and the two ways its sheet runs, as
#: the game's ``axis`` names them: ``x`` east to west, ``z`` north to south.
_PORTAL = "minecraft:nether_portal"
_PORTAL_AXES = ("x", "z")

#: The signal readers a later phase brings a part for, by a class in each
#: one's chain: the part and the phase. A plain and a powered rail have
#: their part since group 10 (:meth:`Part.rail`), and the other two rails
#: are named by their ids (:data:`_RAILS_LATER`), so no rail row stands;
#: TNT has its part since group 11 (:meth:`Part.tnt`), so its row went.
_READERS_PLANNED = MappingProxyType({
    "DoorBlock": "doors and gates, phase M1",
    "FenceGateBlock": "doors and gates, phase M1",
})

#: The two rails :meth:`Part.rail` writes, by its ``kind=`` word: the plain
#: rail (``RailBlock``) and the powered rail, whose own class,
#: ``PoweredRailBlock``, the activator rail shares -- so by id, never by
#: class.
_RAIL_BLOCKS = MappingProxyType({"plain": "minecraft:rail",
                                 "powered": "minecraft:powered_rail"})

#: Each rail's ``kind=`` word by its block, the other way round.
_RAIL_KINDS = MappingProxyType({block: kind
                                for kind, block in _RAIL_BLOCKS.items()})

#: The two rails no part writes, by id: the activator rail and the detector
#: rail, which ``Part.rail`` and ``Part.block`` both turn away, saying no
#: rule here builds one yet.
_RAILS_LATER = MappingProxyType({"activator": "minecraft:activator_rail",
                                 "detector": "minecraft:detector_rail"})

#: Every rail's class: what a waterlogged rail is known by, which no part
#: writes and a circuit read back refuses.
_BASE_RAIL = "BaseRailBlock"

#: What :meth:`Part.rail` and :meth:`Part.block` say of an activator or a
#: detector rail.
_RAIL_LATER_SAID = ("no rule here builds an activator or a detector rail "
                    "yet, and Part.rail lays a plain or a powered rail")

#: Why a rail is written dry: what :meth:`Part.rail` says of
#: ``waterlogged=`` and a circuit read back of a waterlogged rail.
_RAIL_DRY_SAID = ("a waterlogged rail's updates schedule the water, which "
                  "nothing here follows, so no part writes one")

#: The aimed signal sources a later phase brings a part for: none since
#: the observer's part came (core set, group 1); a lightning rod and a
#: tripwire hook are refused as aimed sources with no part planned.
_SOURCES_PLANNED: Mapping = MappingProxyType({})

#: The properties that aim a block: a signal source that has one gives
#: its signal some way, which only an intent can name.
_AIMED = frozenset(("facing", "face", "axis", "rotation", "orientation"))

#: A target's class. Its ``power`` is what a projectile's hit leaves it,
#: and only the tick the hit schedules takes it away (``TargetBlock.tick``;
#: ``onPlace`` clears it too, telling no neighbor, where no tick is
#: scheduled; javap 26.3). So a target written here with power stays
#: powered, since no tick is written with it, while the game's own
#: structure placement puts it at 0: a circuit writes one at rest, at power
#: 0. It is the one plain signal source with a state that gives another
#: signal than its block does at rest.
_TARGET = "TargetBlock"

#: The glow item frame's entity type and each minecart's word by its entity
#: type, read off the contents values themselves, so that no entity id is
#: spelled here.
_GLOW_FRAME = Occupant.item_frame(on="down", glow=True).kind
_CART_WORDS = MappingProxyType({Occupant.minecart(word).kind: word
                                for word in MINECART_KINDS})

#: A villager's entity type, and the type :meth:`Part.villager` stands one
#: of when none is named, read off the contents value, so that no entity
#: or villager type id is spelled here.
_VILLAGER = Occupant.villager().kind
_PLAINS = Occupant.villager().villager_type

# A villager's type at its default is left out of its repr, as a rest
# value at its default is.
_REST[("villager", "type")] = _PLAINS


class _Needed:
    """The default of an intent argument a constructor cannot do without,
    so that leaving it out says which one it is."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "<needed>"


_NEEDED = _Needed()


def _cell(value, what: str) -> tuple[int, int, int]:
    """``value`` as three whole numbers, or an NBTError naming ``what``
    (a bool is no whole number)."""
    try:
        a, b, c = value
    except (TypeError, ValueError):
        raise NBTError(f"{what} must be three whole numbers, got "
                       f"{value!r}") from None
    for part in (a, b, c):
        if isinstance(part, bool) or not isinstance(part, int):
            raise NBTError(f"{what} must be three whole numbers, got "
                           f"{value!r}")
    return a, b, c


def _flag(value, what: str) -> bool:
    """``value`` if it is True or False, else an NBTError naming ``what``."""
    if not isinstance(value, bool):
        raise NBTError(f"{what} must be True or False, got {value!r}")
    return value


def _text(flag: bool) -> str:
    """A flag as the game writes it in a state."""
    return "true" if flag else "false"


def _bare(text: str) -> str:
    """A block's text without the ``minecraft:`` namespace, as a circuit
    says it in words."""
    return text[len("minecraft:"):] if text.startswith("minecraft:") else text


def _refuse_raw(kind: str, raw: dict) -> None:
    """Refuse every keyword a constructor does not take, a raw property
    above all, naming the intent argument to use instead."""
    if not raw:
        return
    keys = sorted(raw)
    takes, why, arguments = _TAKES[kind]
    named = " or ".join(f"{key}=" for key in keys)
    if not _RAW.intersection(keys):
        why = (f"Part.{kind}'s one argument is its cell" if arguments is None
               else f"Part.{kind}'s arguments are {arguments}")
    raise TypeError(f"Part.{kind} takes {takes}, and no {named}: {why}")


def _needed(value, kind: str, argument: str, what: str) -> None:
    """Refuse an intent argument left out, saying what it is for."""
    if value is _NEEDED:
        raise TypeError(f"Part.{kind} needs {argument}=, {what}")


def _toward(value, kind: str) -> str:
    """``value`` if it is a compass word, the side a signal leaves by."""
    if not isinstance(value, str) or value not in COMPASS:
        raise NBTError(f"Part.{kind}'s toward is one of north, south, east, "
                       f"west -- the side its signal leaves by -- not "
                       f"{value!r}")
    return value


def _side(value, kind: str, argument: str, sides, what: str) -> str:
    """``value`` if it is one of ``sides``, else the refusal naming them
    and what the argument says."""
    if not isinstance(value, str) or value not in sides:
        raise NBTError(f"Part.{kind}'s {argument} is one of "
                       f"{', '.join(sides)} -- {what} -- not {value!r}")
    return value


def _hung(on, handle, noun: str) -> tuple[str, str, str | None]:
    """``(face, facing, handle)`` for a lever or a button hung ``on`` a
    block: ``handle`` the way it lies on a floor or ceiling (north if left
    out), and None on a wall, where it faces away from the block."""
    if not isinstance(on, str) or on not in _HUNG_ON:
        raise NBTError(f"a {noun} hangs on the block below it, above it or "
                       f"beside it, so on= is down, up, north, south, east "
                       f"or west, not {on!r}")
    if on in ("down", "up"):
        if handle is None:
            handle = "north"
        elif not isinstance(handle, str) or handle not in COMPASS:
            raise NBTError(f"handle= is one of north, south, east, west -- "
                           f"which way a {noun} on a floor or ceiling lies "
                           f"-- not {handle!r}")
        return ("floor" if on == "down" else "ceiling"), handle, handle
    if handle is not None:
        raise NBTError("handle= says which way a lever or button on a floor "
                       "or ceiling lies; one on a wall faces away from it, "
                       "so leave handle out")
    return "wall", OPPOSITE[on], None


def _given(block, where: str) -> BlockState:
    """One exact block, as a caller names it: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    held to the game's own registry (:func:`~heaton_voxel.craft.blockinfo.
    check_state`, whose IllegalBlock names what is wrong and the nearest
    real spellings). A :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material`, ``FROM_PALETTE`` and None
    are a TypeError: a part is one block, named at the call. Malformed
    text raises the parser's ValueError."""
    if block is FROM_PALETTE:
        raise TypeError(f"{where} is named at the call, not read from a "
                        f"Builder's palette: pass the block's id")
    if block is None:
        raise TypeError(f"{where} is None, which names no block")
    refuse_many(block)
    if not isinstance(block, (str, BlockState, tuple)):
        raise TypeError(f"{where} is a block -- an id, a BlockState or "
                        f"(name, properties) -- not {block!r}")
    return check_state(block)


def _unsaid(state: BlockState, keys, where: str, why: str) -> None:
    """Refuse a block naming a property the part sets itself."""
    named = [key for key in keys if key in state.properties]
    if named:
        raise NBTError(f"{where} {state} names {', '.join(named)}, which the "
                       f"part sets: {why}")


def _without_derived(state: BlockState) -> BlockState:
    """``state`` less the properties a block update derives
    (:func:`~heaton_voxel.craft.build._common._derived`), which a circuit
    settles from its neighbors."""
    skip = _derived(state.name)
    if not skip:
        return state
    return BlockState(state.name, {key: value for key, value
                                   in state.properties.items()
                                   if key not in skip})


def _keeper(name: str, classes) -> str | None:
    """Why a block that keeps a block entity is no plain block -- rule 3
    of :func:`_plain`, in whose words :func:`_found` and :func:`_inferred`
    refuse one too -- or None for a block that keeps none:

    a. a moving piston: a travel in progress, which no circuit holds;
    b. a trapped chest, a signal source while it is open, whose part comes
       with M4;
    c. a bee nest, which shares a beehive's own class and no part writes;
    d. a block a part here writes, by its own class
       (:data:`_CONTENTS_CLASSES`), named by the part to use;
    e. any other, which no part writes yet."""
    if _MOVING_PISTON in classes:
        return ("a moving piston is a travel in progress, never a block a "
                "circuit holds")
    if block_entity_of(name) is None:
        return None
    own = classes[0] if classes else None
    if own == _TRAPPED_CHEST:
        return ("a trapped chest is a signal source while it is open: a part "
                "for it comes with M4")
    if own == _HIVE_CLASS and name != _HIVE:
        return (f"no part writes a bee nest: a machine's hive is {_HIVE}, "
                f"Part.hive")
    part = _CONTENTS_CLASSES.get(own)
    if part is not None:
        return f"use Part.{part}"
    return "it holds a block entity, and no part writes one for it yet"


def _contents_part(name: str, classes) -> str | None:
    """The part that writes block ``name``, which keeps a block entity, by
    its own class (:data:`_CONTENTS_CLASSES`), or None where none does: a
    moving piston, a bee nest, a trapped chest, a jukebox -- what
    :func:`_keeper` says of each."""
    if _MOVING_PISTON in classes:
        return None
    own = classes[0] if classes else None
    if own == _HIVE_CLASS and name != _HIVE:
        return None
    return _CONTENTS_CLASSES.get(own)


def _weathering(name: str, classes) -> str | None:
    """Why a copper trapdoor or a copper bulb that is not waxed is no part,
    or None for any other block: its own class is
    ``WeatheringCopperTrapDoorBlock`` or ``WeatheringCopperBulbBlock``,
    with ``TrapDoorBlock`` or ``CopperBulbBlock`` behind it in its chain,
    so it is turned away by that own class before a part is looked up
    through the chain -- in :func:`_plain`, :meth:`Part.trapdoor`,
    :meth:`Part.bulb` and :func:`_inferred` alike."""
    if not classes or classes[0] not in (_WEATHERING_TRAPDOOR,
                                         _WEATHERING_BULB):
        return None
    waxed = name.replace(":", ":waxed_", 1)
    if classes[0] == _WEATHERING_BULB:
        return (f"a copper bulb that is not waxed has its own class, "
                f"{_WEATHERING_BULB}, which is none the signal model "
                f"judges, and each stage of it but the oxidized one turns "
                f"into the next on a random tick: use Part.bulb with its "
                f"waxed form, {waxed}")
    return (f"a copper trapdoor that is not waxed has its own class, "
            f"{_WEATHERING_TRAPDOOR}, which is none the signal model "
            f"judges, and each stage of it but the oxidized one turns into "
            f"the next on a random tick: use Part.trapdoor with its waxed "
            f"form, {waxed}")


def _wet(state: BlockState) -> str:
    """Why :meth:`Part.block` refuses ``state``, which holds fluid --
    rule 4 of :func:`_plain`, in whose words :func:`_unwritten` refuses a
    waterlogged chest too -- naming a part that writes water every time:
    still water, a source, is sent to :meth:`Part.water` and a bubble
    column to :meth:`Part.bubbles`; lava is refused, which
    :meth:`Part.block` points to :meth:`Part.lava`; flowing water
    runs, which is play, but where the game settled it in a capture,
    :meth:`Part.stream`; and any other wet state -- a waterlogged block,
    seagrass -- holds water no part writes in it."""
    if state.canonical() == _SOURCE:
        return "use Part.water"
    if state.name == _BUBBLE_COLUMN:
        return "use Part.bubbles"
    if state.name == _LAVA:
        return ("lava, never: the one fluid a circuit holds is still water, "
                "Part.water")
    if state.name == _WATER:
        return ("flowing water runs, which is play: a circuit holds still "
                "water, a source, with Part.water, and flowing water only as "
                "the game settled it in a capture, with Part.stream")
    return (f"{_bare(state.name)} holds water, and no part writes water in a "
            f"block: still water is Part.water, a source in a cell of its "
            f"own")


def _plain(state) -> str | None:
    """Why :meth:`Part.block` refuses ``state``, or None for a plain block
    it takes: the first of these that applies, read off the generated
    facts.

    1. any of the game's airs: a cell kept empty is volume;
    2. ``minecraft:structure_void``;
    3. a block that keeps a block entity (:func:`_keeper`): a moving
       piston, a travel in progress; a trapped chest, whose part
       comes with M4; a bee nest; a block a part here writes -- a hopper, a
       dropper, a dispenser, a chest, a barrel, a furnace, a smoker, a blast
       furnace, a comparator, a daylight detector, a lectern, a beehive --
       named by the part to use; and any other, which no part writes yet;
    4. a state that holds fluid, a waterlogged one included
       (:func:`_wet`): still water sent to :meth:`Part.water`, a bubble
       column to :meth:`Part.bubbles`, and lava, flowing water and every
       other wet state refused, each naming the part that writes water;
    5. a block a part here writes, named by the part to use: a piston, a
       sticky piston, slime, honey, an observer, a trapdoor and a waxed
       copper bulb among them -- a piston with its arm out told first that
       a part writes a piston retracted, and a copper trapdoor or a copper
       bulb that is not waxed told, by its own class and before the part is
       looked up through its chain, why no part writes it
       (:func:`_weathering`), and a crop of :data:`CROPS` and a sapling of
       :data:`SAPLINGS`, by its id;
       a plain or a powered rail, by its id, sent to :meth:`Part.rail`,
       TNT, by its class, sent to :meth:`Part.tnt`, a bed of any color or
       of straw, by the class every bed has behind its own
       (``AbstractBedBlock``), and a portal's cell, by its class, sent to
       :meth:`Part.bed`, which says the colors it lays and that it lays
       one with nobody in it, and :meth:`Part.portal`, and an activator or
       a detector rail, by its id, refused as no rule here builds one yet;
    6. any other block that reads a signal (``family_of``), with the part
       and phase that bring one where one is planned;
    7. a signal source the game aims: one with a ``facing``, ``face``,
       ``axis``, ``rotation`` or ``orientation`` among its block's
       properties (a lightning rod, a tripwire hook);
    8. a target with power: what a hit leaves it, which only a scheduled
       tick takes away, and a circuit writes none, as a button is written
       unpressed;
    9. a sticky block no part writes (slime and honey are parts' at rule 5,
       and 26.3 has no other);
    10. a piston's arm, which stands only while its piston is out, and a
        part writes a piston retracted;
    11. a state naming a property a block update derives
        (:func:`~heaton_voxel.craft.build._common._derived`): the circuit
        settles those from its neighbors.

    A signal source with nothing to aim -- a block of redstone, a target
    at power 0 -- is plain, and so are a block that takes random ticks and
    one that falls: whether it stands is the writer's audit."""
    state = as_state(state)
    name = state.name
    if _empty(state):
        return "a cell kept empty is volume"
    if name == STRUCTURE_VOID:
        return ("a circuit leaves no cell to the world: a cell kept empty "
                "is volume, and one the world must hold waits for expects")
    classes = classes_of(name)
    kept = _keeper(name, classes)
    if kept is not None:
        return kept
    if holds_fluid(name, state.properties):
        return _wet(state)
    weathers = _weathering(name, classes)
    if weathers is not None:
        return weathers
    if name in CROPS:
        return "use Part.crop"
    if name in _SAPLING_TREES:
        return "use Part.sapling"
    if name in _RAIL_KINDS:
        return "use Part.rail"
    if name in _RAILS_LATER.values():
        return ("a block that reads a signal is a part with a rest rule; "
                f"none for it yet: {_RAIL_LATER_SAID}")
    part = next((_PART_CLASSES[simple] for simple in classes
                 if simple in _PART_CLASSES), None)
    if part is not None:
        if (_PISTON_BASE in classes
                and state.canonical().properties.get("extended") == "true"):
            return ("a part writes a piston retracted, and its arm comes out "
                    "when it is powered: use Part.piston")
        if part == "bed" and name not in _BED_COLORS:
            return (f"use Part.bed, which lays a {_bed_colors_said()} bed and "
                    f"no other")
        if (part == "bed"
                and state.canonical().properties.get("occupied") == "true"):
            return "use Part.bed, which lays it with nobody in it"
        return f"use Part.{part}"
    if family_of(name) is not None:
        why = ("a block that reads a signal is a part with a rest rule; "
               "none for it yet")
        planned = next((_READERS_PLANNED[simple] for simple in classes
                        if simple in _READERS_PLANNED), None)
        return why if planned is None else f"{why}: {planned}"
    found = mechanics(name, state.properties)
    if found.source and _AIMED.intersection(properties_of(name) or ()):
        why = ("a signal source with a facing is named by intent; not a "
               "part yet")
        planned = next((_SOURCES_PLANNED[simple] for simple in classes
                        if simple in _SOURCES_PLANNED), None)
        return why if planned is None else f"{why}: {planned}"
    if (_TARGET in classes
            and state.canonical().properties.get("power") != "0"):
        return ("a target's power is what a hit leaves it, and with no "
                "scheduled tick it stays powered: write it at power 0")
    if found.sticky:
        return ("a sticky block drags what stands beside it, and no part "
                "writes this one")
    if _PISTON_HEAD in classes:
        return ("a piston's arm stands only while its piston is out, and a "
                "part writes a piston retracted")
    derived = _derived(name)
    named = sorted(key for key in state.properties if key in derived)
    if named:
        return (f"it names {', '.join(named)}, which the circuit derives "
                f"from its neighbors")
    return None


def _bed_colors_said() -> str:
    """The colors of :data:`BEDS`, in words."""
    return " or ".join(BEDS)


def _holds_any(items) -> bool:
    """Whether ``items``, as a container takes them, names a stack: a
    mapping with an entry, or a list or tuple with an entry that is not
    None. Anything else is no stack here, and the contents value refuses
    its type."""
    if isinstance(items, Mapping):
        return bool(items)
    if isinstance(items, (list, tuple)):
        return any(stack is not None for stack in items)
    return False


def _items_shown(pairs) -> str:
    """``(slot, Stack)`` pairs as a constructor call spells them, a mapping
    ``{slot: Stack(...)}``."""
    return "{" + ", ".join(f"{slot}: {stack!r}" for slot, stack in pairs) + "}"


def _stacks_said(pairs) -> str:
    """``(slot, Stack)`` pairs in words, as a container's contents say
    them: ``"64 iron_ingot in slot 0"``."""
    return ", ".join(f"{stack.describe()} in slot {slot}"
                     for slot, stack in pairs)


def _defaulted(kind: str, key: str, value) -> bool:
    """Whether intent ``key`` of a ``kind`` part is at the default its
    repr leaves out: equal to it, and of its type, so a 0 never stands
    for a False."""
    default = _REST.get((kind, key), _NO_DEFAULT)
    return type(default) is type(value) and default == value


class Part:
    """One cell of a machine, named by what it does.

    Made by its constructors -- :meth:`block`, :meth:`dust`,
    :meth:`repeater`, :meth:`torch`, :meth:`lever`, :meth:`button`,
    :meth:`plate`, :meth:`lamp`, :meth:`hopper`, :meth:`dropper`,
    :meth:`dispenser`, :meth:`chest`, :meth:`barrel`, :meth:`furnace`,
    :meth:`comparator`, :meth:`frame`, :meth:`cart`, :meth:`piston`,
    :meth:`slime`, :meth:`honey`, :meth:`observer`, :meth:`detector`,
    :meth:`trapdoor`, :meth:`water`, :meth:`lectern`, :meth:`bulb`,
    :meth:`painting`, :meth:`note`, :meth:`crop`, :meth:`rail`,
    :meth:`villager`, :meth:`tnt`, :meth:`stream`, :meth:`bubbles`,
    :meth:`lava`, :meth:`turf`, :meth:`hive`, :meth:`sapling`, :meth:`bed`
    and :meth:`portal` -- each writing
    exactly one cell, ``at``, a local ``(across, up, out)`` of the circuit,
    with one complete canonical state, or, for :meth:`frame`,
    :meth:`painting`, :meth:`cart` and :meth:`villager`, putting one entity
    in that cell and writing no block; the
    module docstring has what each writes. ``at`` is positional and every
    intent argument keyword-only. A cell that is not three whole numbers is
    an ``NBTError``; a raw property keyword, any other keyword, and an
    intent argument left out are a ``TypeError`` naming the intent argument
    to use; a word, a number or a flag a part does not take -- a delay, a
    comparator's output, a frame's turns -- is an ``NBTError`` naming the
    ones it does; a block the game lacks, or a
    property or value its block does not take, is an
    :class:`~heaton_voxel.craft.errors.IllegalBlock`; what a contents value
    refuses -- items that are no :class:`~heaton_voxel.craft.contents.
    Stack` values, a slot past the container -- it refuses in its own
    words.

    ``kind`` is one of :data:`PART_KINDS`; ``cells`` maps ``at`` to the
    state written, read-only, and is empty for an entity part; ``casing``
    marks a plain block as the casing a rule may swap for another of its
    class, and ``role`` names the casing role it plays where one was
    given; ``contents`` is what its block entity holds and ``occupant`` the
    entity it puts in its cell, each None where it has none; ``intent`` is
    the intent arguments, as given and defaulted, read-only -- ``handle``
    only for a lever or a button on a floor or ceiling, a plain block's
    ``block`` as the state it writes, less the properties the circuit
    derives, and a container's or a cart's ``items`` as the ``(slot,
    Stack)`` pairs its contents keep, in slot order, so two spellings of
    one block or one contents are one part.

    Immutable and hashable: two parts are equal when their kind, cell,
    cells, casing and intent are. A copy is the part itself, and a pickle
    rebuilds it through its constructor.
    """

    __slots__ = ("_kind", "_at", "_cells", "_casing", "_intent", "_contents",
                 "_occupant")

    def __init__(self, *args, **kwargs):
        raise TypeError("a part is made by what it does: Part.block, "
                        "Part.dust, Part.repeater, Part.torch, Part.lever, "
                        "Part.button, Part.plate, Part.lamp, Part.hopper, "
                        "Part.dropper, Part.dispenser, Part.chest, "
                        "Part.barrel, Part.furnace, Part.comparator, "
                        "Part.frame, Part.cart, Part.piston, Part.slime, "
                        "Part.honey, Part.observer, Part.detector, "
                        "Part.trapdoor, Part.water, Part.lectern, "
                        "Part.bulb, Part.painting, Part.note, Part.crop, "
                        "Part.rail, Part.villager, Part.tnt, Part.stream, "
                        "Part.bubbles, Part.lava, Part.turf, Part.hive, "
                        "Part.sapling, Part.bed or Part.portal")

    def __setattr__(self, name, value):
        raise AttributeError("a Part is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Part is immutable")

    # A value copies as itself, and pickles through its constructor.
    def __copy__(self) -> "Part":
        return self

    def __deepcopy__(self, memo) -> "Part":
        return self

    def __reduce__(self):
        return _rebuilt_part, (self._kind, self._at,
                               tuple(self._intent.items()))

    # -- what it is ----------------------------------------------------------

    @property
    def kind(self) -> str:
        """Which constructor made it: one of :data:`PART_KINDS`."""
        return self._kind

    @property
    def at(self) -> tuple[int, int, int]:
        """The cell it was made at, local to its circuit: the cell it
        writes, or the one its entity stands or hangs in."""
        return self._at

    @property
    def cells(self):
        """``{local cell: BlockState}``: the one cell it writes, with its
        complete canonical state; empty for an entity part, which writes
        no block. Read-only."""
        return self._cells

    @property
    def casing(self) -> bool:
        """Whether its cell is casing: a plain block a rule may swap for
        another the generated facts cannot tell from it."""
        return self._casing

    @property
    def role(self) -> str | None:
        """The casing role its cell plays, one of
        :data:`~.casing.ROLES`, where ``Part.block`` was given one; None
        for a cell marked ``casing=True`` or not casing, and for every
        other part."""
        return self._intent.get("role")

    @property
    def intent(self):
        """The intent arguments it was made with, as given and defaulted.
        Read-only."""
        return self._intent

    @property
    def contents(self) -> Contents | None:
        """What its block entity holds, a
        :class:`~heaton_voxel.craft.contents.Contents`: a container's
        items, a hopper's at ``TransferCooldown`` 0, a comparator's output,
        an empty beehive's nothing.
        None for a part whose block keeps no block entity, and for an
        entity part."""
        return self._contents

    @property
    def occupant(self) -> Occupant | None:
        """The entity an entity part puts in its cell, an
        :class:`~heaton_voxel.craft.contents.Occupant`: an item frame or a
        painting hanging there, or a minecart or a villager standing there.
        None for a block part."""
        return self._occupant

    # -- comparing -----------------------------------------------------------

    def _key(self) -> tuple:
        return (self._kind, self._at, tuple(self._cells.items()),
                self._casing, tuple(sorted(self._intent.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Part):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Part, self._key()))

    # -- words ---------------------------------------------------------------

    def describe(self) -> str:
        """The part in words, its block without the ``minecraft:``
        namespace: ``"repeater at (3, 0, 0) toward east, delay 1"``,
        ``"chest at (2, 0, 3) front north, 64 iron_ingot in slot 0"``."""
        at, intent, kind = self._at, self._intent, self._kind
        if kind == "block":
            text = f"{_bare(intent['block'])} at {at}"
            if "role" in intent:
                return f"{text}, casing, {intent['role']}"
            return f"{text}, casing" if self._casing else text
        if kind == "dust":
            text = f"dust at {at}"
            return f"{text}, kept a dot" if intent["dot"] else text
        if kind == "repeater":
            text = (f"repeater at {at} toward {intent['toward']}, "
                    f"delay {intent['delay']}")
            if intent["powered"]:
                text += ", powered"
            if intent["locked"]:
                text += ", locked"
            return text
        if kind == "torch":
            text = f"torch at {at} {_resting(intent['on'])}"
            return text if intent["lit"] else f"{text}, unlit"
        if kind == "lever":
            text = f"lever at {at} {_resting(intent['on'])}"
            if "handle" in intent:
                text += f", handle {intent['handle']}"
            return f"{text}, on" if intent["powered"] else f"{text}, off"
        if kind == "button":
            text = f"{_bare(intent['block'])} at {at} {_resting(intent['on'])}"
            if "handle" in intent:
                text += f", handle {intent['handle']}"
            return text
        if kind == "plate":
            return f"{_bare(intent['block'])} at {at}"
        if kind == "lamp":
            return f"lamp at {at}, lit" if intent["lit"] else f"lamp at {at}"
        if kind == "hopper":
            # Every part's hopper rests at TransferCooldown 0, so its items
            # are said alone, in the contents value's own words.
            text = f"hopper at {at} into {intent['into']}"
            if not intent["enabled"]:
                text += ", disabled"
            held = Contents.hopper(dict(intent["items"])).describe()
            return f"{text}, {held}"
        if kind in ("dropper", "dispenser"):
            text = f"{kind} at {at} firing {intent['firing']}"
            if intent["triggered"]:
                text += ", triggered"
            return f"{text}, {self._contents.describe()}"
        if kind == "chest":
            return (f"chest at {at} front {intent['front']}, "
                    f"{self._contents.describe()}")
        if kind == "barrel":
            return (f"barrel at {at} lid {intent['lid']}, "
                    f"{self._contents.describe()}")
        if kind == "furnace":
            return (f"{intent['kind']} at {at} front {intent['front']}, "
                    f"{self._contents.describe()}")
        if kind == "comparator":
            text = (f"comparator at {at} toward {intent['toward']}, "
                    f"{intent['mode']}")
            if intent["powered"]:
                text += ", powered"
            return f"{text}, {self._contents.describe()}"
        if kind == "frame":
            glow = "glow " if intent["glow"] else ""
            text = f"{glow}item frame at {at} {_resting(intent['on'])}"
            item = intent["item"]
            text += (f", holding {item.describe()}" if item is not None
                     else ", empty")
            if intent["turns"]:
                text += f", turned {intent['turns']}"
            return text
        if kind == "painting":
            return (f"painting of {_bare(intent['variant'])} at {at} "
                    f"{_resting(intent['on'])}")
        if kind == "cart":
            word = intent["kind"]
            text = (f"minecart at {at}" if word == "plain"
                    else f"{word} minecart at {at}")
            if intent["items"]:
                return f"{text}, holding {_stacks_said(intent['items'])}"
            return text if word == "plain" else f"{text}, empty"
        if kind == "piston":
            word = "sticky piston" if intent["sticky"] else "piston"
            return f"{word} at {at} pushing {intent['pushing']}"
        if kind == "slime":
            return f"slime block at {at}"
        if kind == "honey":
            return f"honey block at {at}"
        if kind == "observer":
            return f"observer at {at} watching {intent['watching']}"
        if kind == "detector":
            text = f"daylight detector at {at}"
            if intent["inverted"]:
                text += ", inverted"
            return f"{text}, power {intent['power']}"
        if kind == "trapdoor":
            half = "top" if intent["top"] else "bottom"
            return (f"{_bare(intent['block'])} at {at} against "
                    f"{intent['against']}, {half} half")
        if kind == "water":
            return f"water source at {at}"
        if kind == "lectern":
            return (f"lectern at {at} read from its {intent['reader']}, "
                    f"{self._contents.describe()}")
        if kind == "bulb":
            text = f"{_bare(intent['block'])} at {at}"
            return f"{text}, lit" if intent["lit"] else text
        if kind == "note":
            return (f"note block at {at}, {intent['instrument']}, pitch "
                    f"{intent['pitch']}")
        if kind == "crop":
            word = _bare(intent["plant"]).replace("_", " ")
            ripe = CROPS[intent["plant"]].ripe
            if intent["age"] == ripe:
                return f"ripe {word} at {at}"
            return f"{word} at {at}, age {intent['age']} of {ripe}"
        if kind == "rail":
            word = "rail" if intent["kind"] == "plain" else "powered rail"
            first, second = intent["joins"]
            text = f"{word} at {at} joining {first} and {second}"
            return f"{text}, powered" if intent["powered"] else text
        if kind == "villager":
            return f"{_bare(intent['type'])} villager at {at}"
        if kind == "tnt":
            return f"TNT at {at}"
        if kind == "stream":
            level = int(self._cells[at].properties["level"])
            text = (f"flowing water at {at}, level {level}" if level < 8
                    else f"falling water at {at}" if level == 8
                    else f"falling water at {at}, level {level}")
            return (f"{text}, cell {intent['cell']} of capture "
                    f"{intent['unit'][:12]}")
        if kind == "bubbles":
            way = "dragging down" if intent["drag"] else "pushing up"
            return f"bubble column at {at}, {way}"
        if kind == "lava":
            return f"lava source at {at}"
        if kind == "turf":
            return f"turf at {at}"
        if kind == "hive":
            return (f"beehive at {at} front {intent['front']}, "
                    f"{self._contents.describe()}")
        if kind == "sapling":
            return f"{intent['tree']} sapling at {at}"
        if kind == "bed":
            return (f"{intent['color']} bed's {intent['half']} at {at}, head "
                    f"{intent['head']}")
        if kind == "portal":
            return f"portal at {at} along {intent['axis']}"
        return f"{_bare(intent['state'])} at {at}, as found"

    def __repr__(self) -> str:
        if self._kind == "found":
            return f"<Part as found at {self._at}: {self._intent['state']}>"
        shown = [repr(self._at)]
        for key, value in self._intent.items():
            if _defaulted(self._kind, key, value):
                continue
            if self._kind in ("block", "trapdoor", "bulb") and key == "block":
                shown.append(repr(value))
            elif self._kind == "crop" and key == "plant":
                shown.append(repr(value))
            elif self._kind == "rail" and key == "joins":
                shown.append(repr(value))
            elif (self._kind == "crop" and key == "age"
                  and value == CROPS[self._intent["plant"]].ripe):
                continue
            elif self._kind == "block" and key == "role":
                continue
            elif (self._kind == "block" and key == "casing"
                  and "role" in self._intent):
                shown.append(f"casing={self._intent['role']!r}")
            elif key == "items":
                shown.append(f"items={_items_shown(value)}")
            else:
                shown.append(f"{key}={value!r}")
        return f"Part.{self._kind}({', '.join(shown)})"

    # -- the constructors ----------------------------------------------------

    @classmethod
    def block(cls, at, block=_NEEDED, *, casing: bool | str = False,
              **raw) -> "Part":
        """A plain block -- casing, a carrier, a floor, glass -- at ``at``:
        ``block``, an id, a :class:`~heaton_voxel.blocks.BlockState` or
        ``(name, properties)``, with every property it does not name at
        its default. A property a block update derives -- a fence's sides,
        a stair's shape -- is the circuit's to settle, so the block may not
        name one. ``casing=True`` marks the cell as casing: a rule's
        declaration that any block the generated facts cannot tell from
        this one would do (``Circuit.class_digest``). ``casing=`` a role of
        :data:`~.casing.ROLES` -- ``"line"``, ``"course"``, ``"leaf"`` --
        marks it casing and names what the casing does, which the circuit
        holds the block to (:func:`~.casing.unfit`); the role is kept in
        ``intent["role"]`` only where one is named, so a part marked
        ``casing=True`` or not at all has the intent it always had. Any
        other string is the ``NBTError`` naming the roles.

        A block that is not plain is an ``NBTError`` saying why and which
        part to use instead (the module docstring lists them): lava among
        them, pointed to :meth:`lava`, the one way a circuit holds it. A
        grass block is plain, and laid this way it is no :meth:`turf`: a
        sheep bites it all the same, but its cell found dirt is not taken
        as at rest."""
        _refuse_raw("block", raw)
        if block is _NEEDED:
            raise TypeError("Part.block needs the block it writes: "
                            "Part.block(at, block)")
        cell = _cell(at, "a part's cell")
        role = None
        if isinstance(casing, str):
            _role_rows(casing)
            role, casing = casing, True
        casing = _flag(casing, "casing")
        state = _given(block, "Part.block's block")
        why = _plain(state)
        if why is not None and state.name == _LAVA:
            why = f"{why} {_LAVA_SAID}"
        if why is not None:
            raise NBTError(f"Part.block takes a plain block -- casing, a "
                           f"carrier, a floor, glass -- and {state} is not "
                           f"one: {why}")
        written = state.canonical()
        intent = {"block": str(_without_derived(written)), "casing": casing}
        if role is not None:
            intent["role"] = role
        return _made("block", cell, written, intent, casing=casing)

    @classmethod
    def dust(cls, at, *, dot: bool = False, **raw) -> "Part":
        """Redstone dust at ``at``, written provisionally: power 0, and all
        four sides ``side`` -- a cross, which powers the blocks beside it
        -- or, with ``dot=True``, all four ``none``, the game's own default
        and a dust that powers nothing beside it. The circuit derives the
        sides from its neighbors by the game's wire rule and settles the
        power; a dot that anything joins is refused there."""
        _refuse_raw("dust", raw)
        cell = _cell(at, "a part's cell")
        dot = _flag(dot, "dot")
        side = "none" if dot else "side"
        state = BlockState("minecraft:redstone_wire", {
            "east": side, "north": side, "power": "0", "south": side,
            "west": side}).canonical()
        return _made("dust", cell, state, {"dot": dot})

    @classmethod
    def repeater(cls, at, *, toward=_NEEDED, delay: int = 1,
                 powered: bool = False, locked: bool = False,
                 **raw) -> "Part":
        """A repeater at ``at`` whose signal leaves by ``toward``, one of
        the four compass words: its ``facing`` is the side opposite, since
        the game's ``facing`` is a repeater's input side. ``delay`` is 1
        to 4, two to eight game ticks; ``powered`` and ``locked`` are rest
        values, kept as given."""
        _refuse_raw("repeater", raw)
        _needed(toward, "repeater", "toward", "the side its signal leaves by")
        cell = _cell(at, "a part's cell")
        toward = _toward(toward, "repeater")
        if isinstance(delay, bool) or not isinstance(delay, int) \
                or not 1 <= delay <= 4:
            raise NBTError(f"a repeater's delay is 1 to 4 -- two to eight "
                           f"game ticks -- not {delay!r}")
        powered = _flag(powered, "powered")
        locked = _flag(locked, "locked")
        state = BlockState("minecraft:repeater", {
            "delay": str(delay), "facing": OPPOSITE[toward],
            "locked": _text(locked), "powered": _text(powered)}).canonical()
        return _made("repeater", cell, state,
                     {"toward": toward, "delay": delay, "powered": powered,
                      "locked": locked})

    @classmethod
    def torch(cls, at, *, on=_NEEDED, lit: bool = True, **raw) -> "Part":
        """A redstone torch at ``at``, standing on the block below it
        (``on="down"``, ``minecraft:redstone_torch``) or hanging on the
        block to its side ``on`` (``minecraft:redstone_wall_torch``, facing
        away from it). ``lit`` is its rest value, kept as given."""
        _refuse_raw("torch", raw)
        _needed(on, "torch", "on", "the block it stands on or hangs on")
        cell = _cell(at, "a part's cell")
        if not isinstance(on, str) or on not in _TORCH_ON:
            raise NBTError(f"a redstone torch stands on the block below it "
                           f"or hangs on the side of one, so on= is down, "
                           f"north, south, east or west, not {on!r}")
        lit = _flag(lit, "lit")
        if on == "down":
            state = BlockState("minecraft:redstone_torch", {"lit": _text(lit)})
        else:
            state = BlockState("minecraft:redstone_wall_torch", {
                "facing": OPPOSITE[on], "lit": _text(lit)})
        return _made("torch", cell, state.canonical(), {"on": on, "lit": lit})

    @classmethod
    def lever(cls, at, *, on=_NEEDED, handle: str | None = None,
              powered: bool = False, **raw) -> "Part":
        """A lever at ``at``, hanging on the block ``on`` -- below it on a
        floor, above it on a ceiling, or on the side of one, facing away
        from it. ``handle`` is which way a floor or ceiling lever lies,
        north if left out, and refused on a wall. ``powered`` is its rest
        value: off unless said."""
        _refuse_raw("lever", raw)
        _needed(on, "lever", "on", "the block it hangs on")
        cell = _cell(at, "a part's cell")
        face, facing, handle = _hung(on, handle, "lever")
        powered = _flag(powered, "powered")
        state = BlockState("minecraft:lever", {
            "face": face, "facing": facing,
            "powered": _text(powered)}).canonical()
        intent = {"on": on}
        if handle is not None:
            intent["handle"] = handle
        intent["powered"] = powered
        return _made("lever", cell, state, intent)

    @classmethod
    def button(cls, at, *, on=_NEEDED, block=_NEEDED,
               handle: str | None = None, **raw) -> "Part":
        """A button at ``at``: ``block``, one of the game's buttons, hung
        as :meth:`lever` hangs, on ``on`` with ``handle``. It is written
        unpressed, always: a pressed button with no scheduled tick never
        releases."""
        _refuse_raw("button", raw)
        _needed(on, "button", "on", "the block it hangs on")
        _needed(block, "button", "block", "one of the game's buttons")
        cell = _cell(at, "a part's cell")
        face, facing, handle = _hung(on, handle, "button")
        given = _given(block, "Part.button's block")
        if "ButtonBlock" not in classes_of(given.name):
            raise NBTError(f"Part.button's block is a button, and "
                           f"{given.name} is not one")
        _unsaid(given, ("face", "facing", "powered"), "Part.button's block",
                "on= says where it hangs, and a button is written unpressed")
        state = BlockState(given.name, {
            "face": face, "facing": facing, "powered": "false"}).canonical()
        intent = {"on": on, "block": given.name}
        if handle is not None:
            intent["handle"] = handle
        return _made("button", cell, state, intent)

    @classmethod
    def plate(cls, at, *, block=_NEEDED, **raw) -> "Part":
        """A pressure plate at ``at``, standing on the block below it:
        ``block``, one of the game's pressure plates, at its block's
        defaults -- unpressed, ``powered=false`` or ``power=0``."""
        _refuse_raw("plate", raw)
        _needed(block, "plate", "block", "one of the game's pressure plates")
        cell = _cell(at, "a part's cell")
        given = _given(block, "Part.plate's block")
        if "BasePressurePlateBlock" not in classes_of(given.name):
            raise NBTError(f"Part.plate's block is a pressure plate, and "
                           f"{given.name} is not one")
        _unsaid(given, ("powered", "power"), "Part.plate's block",
                "a plate is written unpressed, at its block's defaults")
        state = BlockState(given.name).canonical()
        return _made("plate", cell, state, {"block": given.name})

    @classmethod
    def lamp(cls, at, *, lit: bool = False, **raw) -> "Part":
        """A redstone lamp at ``at``. ``lit`` is its rest value, kept as
        given: unlit unless said."""
        _refuse_raw("lamp", raw)
        cell = _cell(at, "a part's cell")
        lit = _flag(lit, "lit")
        state = BlockState("minecraft:redstone_lamp", {"lit": _text(lit)})
        return _made("lamp", cell, state.canonical(), {"lit": lit})

    @classmethod
    def hopper(cls, at, *, into=_NEEDED, items=(), enabled: bool = True,
               **raw) -> "Part":
        """A hopper at ``at`` sending items ``into`` -- down, or one of the
        four sides, never up -- holding ``items``, a list of
        :class:`~heaton_voxel.craft.contents.Stack` values (slot k the
        k-th, None an empty slot) or a mapping ``{slot: Stack}``, in its
        five slots. Its block entity is written at ``TransferCooldown`` 0,
        what every idle hopper holds once the game has ticked it.
        ``enabled`` is its rest value: a powered hopper is locked, and
        written ``enabled=False``."""
        _refuse_raw("hopper", raw)
        _needed(into, "hopper", "into", "the side it sends items to")
        cell = _cell(at, "a part's cell")
        if into == "up":
            raise NBTError(f"a hopper sends items down or to one side -- "
                           f"into= is down, north, south, east or west -- "
                           f"and never up: the game's hopper has no facing "
                           f"up, and a dropper firing up lifts items, not "
                           f"{into!r}")
        into = _side(into, "hopper", "into", _HOPPER_INTO,
                     "the side it sends items to")
        enabled = _flag(enabled, "enabled")
        contents = Contents.hopper(items, cooldown=0)
        state = BlockState("minecraft:hopper", {
            "enabled": _text(enabled), "facing": into}).canonical()
        return _made("hopper", cell, state,
                     {"into": into, "items": contents.items,
                      "enabled": enabled}, contents=contents)

    @classmethod
    def dropper(cls, at, *, firing=_NEEDED, items=(),
                triggered: bool = False, **raw) -> "Part":
        """A dropper at ``at`` firing out of its side ``firing``, any of
        the six, holding ``items`` as :meth:`hopper` takes them, in its
        nine slots. ``triggered`` is its rest value."""
        return _firing("dropper", raw, at, firing, items, triggered)

    @classmethod
    def dispenser(cls, at, *, firing=_NEEDED, items=(),
                  triggered: bool = False, **raw) -> "Part":
        """A dispenser at ``at`` firing out of its side ``firing``, any of
        the six, holding ``items`` as :meth:`hopper` takes them, in its
        nine slots. ``triggered`` is its rest value."""
        return _firing("dispenser", raw, at, firing, items, triggered)

    @classmethod
    def chest(cls, at, *, front=_NEEDED, items=(), **raw) -> "Part":
        """A single, dry chest at ``at`` whose front faces ``front``, one
        of the four compass words, holding ``items`` as :meth:`hopper`
        takes them, in its 27 slots. A double chest pairs by its
        neighbors, and its part comes with M4."""
        _refuse_raw("chest", raw)
        _needed(front, "chest", "front", "the side its front faces")
        cell = _cell(at, "a part's cell")
        front = _side(front, "chest", "front", _FOUR,
                      "the side its front faces")
        contents = Contents.container("minecraft:chest", items)
        state = BlockState("minecraft:chest", {
            "facing": front, "type": "single",
            "waterlogged": "false"}).canonical()
        return _made("chest", cell, state,
                     {"front": front, "items": contents.items},
                     contents=contents)

    @classmethod
    def barrel(cls, at, *, lid=_NEEDED, items=(), **raw) -> "Part":
        """A closed barrel at ``at``, its lid on its side ``lid``, any of
        the six, holding ``items`` as :meth:`hopper` takes them, in its 27
        slots."""
        _refuse_raw("barrel", raw)
        _needed(lid, "barrel", "lid", "the side its lid is on")
        cell = _cell(at, "a part's cell")
        lid = _side(lid, "barrel", "lid", _SIX, "the side its lid is on")
        contents = Contents.container("minecraft:barrel", items)
        state = BlockState("minecraft:barrel", {
            "facing": lid, "open": "false"}).canonical()
        return _made("barrel", cell, state,
                     {"lid": lid, "items": contents.items},
                     contents=contents)

    @classmethod
    def furnace(cls, at, *, front=_NEEDED, kind: str = "furnace", items=(),
                **raw) -> "Part":
        """An unlit furnace at ``at`` whose front faces ``front``, one of
        the four compass words: ``kind`` ``"furnace"``, ``"smoker"`` or
        ``"blast_furnace"``, the block it is, holding ``items`` as
        :meth:`hopper` takes them -- slot 0 what it smelts, slot 1 its
        fuel, slot 2 what came out."""
        _refuse_raw("furnace", raw)
        _needed(front, "furnace", "front", "the side its front faces")
        cell = _cell(at, "a part's cell")
        front = _side(front, "furnace", "front", _FOUR,
                      "the side its front faces")
        if not isinstance(kind, str) or kind not in _FURNACE_KINDS:
            raise NBTError(f"Part.furnace's kind is furnace, smoker or "
                           f"blast_furnace, not {kind!r}")
        block = f"minecraft:{kind}"
        contents = Contents.container(block, items)
        state = BlockState(block, {"facing": front,
                                   "lit": "false"}).canonical()
        return _made("furnace", cell, state,
                     {"front": front, "kind": kind, "items": contents.items},
                     contents=contents)

    @classmethod
    def comparator(cls, at, *, toward=_NEEDED, mode: str = "compare",
                   powered: bool = False, output: int = 0,
                   **raw) -> "Part":
        """A comparator at ``at`` whose signal leaves by ``toward``, one of
        the four compass words: its ``facing`` is the side opposite, since
        the game's ``facing`` is a comparator's input side
        (``ComparatorBlock.getInputSignal`` reads ``pos.relative(FACING)``,
        javap 26.3). ``mode`` is ``"compare"`` or ``"subtract"``;
        ``powered`` and ``output``, the signal its block entity holds, 0 to
        15, are rest values, kept as given."""
        _refuse_raw("comparator", raw)
        _needed(toward, "comparator", "toward",
                "the side its signal leaves by")
        cell = _cell(at, "a part's cell")
        toward = _toward(toward, "comparator")
        if not isinstance(mode, str) or mode not in _MODES:
            raise NBTError(f"a comparator's mode is compare or subtract, not "
                           f"{mode!r}")
        powered = _flag(powered, "powered")
        if isinstance(output, bool) or not isinstance(output, int) \
                or not 0 <= output <= 15:
            raise NBTError(f"a comparator's output is its rest signal, 0 to "
                           f"15, not {output!r}")
        contents = Contents.comparator(output)
        state = BlockState("minecraft:comparator", {
            "facing": OPPOSITE[toward], "mode": mode,
            "powered": _text(powered)}).canonical()
        return _made("comparator", cell, state,
                     {"toward": toward, "mode": mode, "powered": powered,
                      "output": output}, contents=contents)

    @classmethod
    def frame(cls, at, *, on=_NEEDED, item=None, turns: int = 0,
              glow: bool = False, **raw) -> "Part":
        """An item frame hanging in ``at`` on the block to its side ``on``,
        any of the six, facing away from it (``ItemFrame.survives`` reads
        the block behind its direction, javap 26.3): a glow item frame
        with ``glow``, holding ``item``, a
        :class:`~heaton_voxel.craft.contents.Stack` of one or None, turned
        ``turns`` eighths, 0 to 7 (the game's ``ItemRotation``). It writes
        no block: ``at`` is the cell it hangs in, which a circuit keeps
        clear."""
        _refuse_raw("frame", raw)
        _needed(on, "frame", "on", "the block it hangs on")
        cell = _cell(at, "a part's cell")
        if not isinstance(on, str) or on not in _HUNG_ON:
            raise NBTError(f"an item frame hangs on the block below it, above "
                           f"it or beside it, so on= is down, up, north, "
                           f"south, east or west, not {on!r}")
        if item is not None and not isinstance(item, Stack):
            if isinstance(item, str):
                raise TypeError(f"Part.frame's item is a Stack or None, not "
                                f"{item!r}: pass Stack({item!r})")
            raise TypeError(f"Part.frame's item is a Stack or None, not "
                            f"{item!r}")
        if isinstance(turns, bool) or not isinstance(turns, int) \
                or not 0 <= turns <= 7:
            raise NBTError(f"an item frame's turns are 0 to 7, eighth turns "
                           f"of what it holds, not {turns!r}")
        glow = _flag(glow, "glow")
        occupant = Occupant.item_frame(item, on=on, rotation=turns, glow=glow)
        return _made("frame", cell, None,
                     {"on": on, "item": item, "turns": turns, "glow": glow},
                     occupant=occupant)

    @classmethod
    def painting(cls, at, *, variant=_NEEDED, on=_NEEDED, **raw) -> "Part":
        """A painting hanging in ``at`` on the block to its side ``on``,
        one of the four of the compass, facing away from it, as a frame
        hangs: the game turns a painting about the vertical alone
        (``HangingEntity.setDirection``, javap 26.3), so it hangs on no
        floor and no ceiling. It shows ``variant``, one of
        :data:`~heaton_voxel.craft.contents.PAINTING_VARIANTS`, the
        paintings one block square, by id or by bare name (``"kebab"``),
        kept in its intent as its whole id: a structure places a painting
        with an even side a block off the cell it was saved at, and the
        game's bench places by structure. It writes no block: ``at`` is
        the cell it hangs in, which a circuit keeps clear, and what keeps
        it hung -- the block behind it solid, a repeater or a comparator,
        and nothing colliding in its cell -- the circuit holds as it holds
        a frame's. A variant that is no id is the ``TypeError``, and one
        that is none of them the ``NBTError``, the contents value gives."""
        _refuse_raw("painting", raw)
        _needed(variant, "painting", "variant", "what it shows, one of the "
                "paintings one block square")
        _needed(on, "painting", "on", "the block it hangs on")
        cell = _cell(at, "a part's cell")
        if not isinstance(on, str) or on not in _FOUR:
            raise NBTError(f"a painting hangs on the block beside it, never "
                           f"on a floor or a ceiling, so on= is north, south, "
                           f"east or west, not {on!r}")
        occupant = Occupant.painting(variant, on=on)
        return _made("painting", cell, None,
                     {"variant": occupant.variant, "on": on},
                     occupant=occupant)

    @classmethod
    def cart(cls, at, *, kind=_NEEDED, items=(), **raw) -> "Part":
        """A minecart standing in ``at``, on the block below it: ``kind``
        ``"plain"``, ``"chest"`` or ``"hopper"``, a chest or a hopper cart
        holding ``items`` as :meth:`hopper` takes them. It writes no block
        and faces nothing: ``at`` is the cell it stands in, which a circuit
        keeps clear."""
        _refuse_raw("cart", raw)
        _needed(kind, "cart", "kind",
                "which minecart it is: plain, chest or hopper")
        cell = _cell(at, "a part's cell")
        if not isinstance(kind, str) or kind not in MINECART_KINDS:
            raise NBTError(f"Part.cart's kind is plain, chest or hopper, not "
                           f"{kind!r}: no rule here builds a TNT cart -- a "
                           f"bomber carries a TNT block, Part.tnt -- and a "
                           f"furnace cart moves itself (M4)")
        if kind == "plain" and _holds_any(items):
            raise NBTError("a plain minecart holds nothing: items= is for a "
                           "chest or a hopper cart")
        occupant = Occupant.minecart(kind, items)
        return _made("cart", cell, None,
                     {"kind": kind, "items": occupant.items},
                     occupant=occupant)

    @classmethod
    def piston(cls, at, *, pushing=_NEEDED, sticky: bool = False,
               **raw) -> "Part":
        """A piston at ``at`` whose arm pushes out of its side ``pushing``,
        any of the six: ``minecraft:sticky_piston`` with ``sticky``, else
        ``minecraft:piston``, written retracted, ``extended=false``. The
        game's ``facing`` is the side the arm leaves by
        (``PistonBaseBlock.checkIfExtend`` resolves the push from
        ``pos.relative(FACING)``, javap 26.3), so ``pushing`` is that
        facing, under the name of what it does. There is no
        ``extended=``: a machine is written at rest, and a piston's arm
        comes out when it is powered."""
        if "extended" in raw:
            raise TypeError("Part.piston takes no extended=: a piston is "
                            "written retracted, at rest, and its arm comes "
                            "out when it is powered")
        _refuse_raw("piston", raw)
        _needed(pushing, "piston", "pushing", "the side its arm pushes out of")
        cell = _cell(at, "a part's cell")
        pushing = _side(pushing, "piston", "pushing", _PUSHING,
                        "the side its arm pushes out of")
        sticky = _flag(sticky, "sticky")
        state = BlockState(_STICKY_PISTON if sticky else _PISTON, {
            "extended": "false", "facing": pushing}).canonical()
        return _made("piston", cell, state,
                     {"pushing": pushing, "sticky": sticky})

    @classmethod
    def slime(cls, at, **raw) -> "Part":
        """A slime block at ``at``: ``minecraft:slime_block``, which drags
        what stands beside it when a piston moves it. It has no side to
        aim, and takes its cell alone."""
        return _sticky("slime", "minecraft:slime_block", at, raw)

    @classmethod
    def honey(cls, at, **raw) -> "Part":
        """A honey block at ``at``: ``minecraft:honey_block``, which drags
        what stands beside it when a piston moves it, and never a slime
        block. It has no side to aim, and takes its cell alone."""
        return _sticky("honey", "minecraft:honey_block", at, raw)

    @classmethod
    def observer(cls, at, *, watching=_NEEDED, **raw) -> "Part":
        """An observer at ``at`` watching its side ``watching``, any of the
        six: ``minecraft:observer`` facing ``watching``, since the game's
        ``facing`` is the side whose shape update it answers
        (``ObserverBlock.updateShape`` starts its pulse only for an update
        from ``FACING``), while its signal leaves by the side opposite
        (``getSignal`` and ``getDirectSignal`` give 15 only toward
        ``FACING``'s opposite, javap 26.3) -- the repeater's trap, so the
        argument is named for what it does. Written unpowered, always: no
        argument names its ``powered``, since one written into a chunk
        powered, with no tick scheduled, is never cleared: only its own
        tick clears it, or ``ObserverBlock.onPlace`` when the game itself
        places one (javap 26.3), and an offline write runs neither -- as a
        button is written unpressed."""
        if "powered" in raw:
            raise TypeError("Part.observer takes no powered=: an observer is "
                            "written unpowered, and one written into a chunk "
                            "powered with no tick scheduled is never "
                            "cleared, since only its own tick or the game's "
                            "own placement clears it")
        _refuse_raw("observer", raw)
        _needed(watching, "observer", "watching", "the side it watches")
        cell = _cell(at, "a part's cell")
        watching = _side(watching, "observer", "watching", _WATCHING,
                         "the side it watches")
        state = BlockState("minecraft:observer", {
            "facing": watching, "powered": "false"}).canonical()
        return _made("observer", cell, state, {"watching": watching})

    @classmethod
    def detector(cls, at, *, inverted: bool = False, power: int = 0,
                 **raw) -> "Part":
        """A daylight detector at ``at``: ``minecraft:daylight_detector``,
        inverted with ``inverted``, at ``power``, 0 to 15, its rest value:
        what the sky and the clock give it where it stands, re-read every 20
        game ticks (``DaylightDetectorBlock.tickEntity``, javap 26.3), which
        a rule declares as a lamp's ``lit``. Its block keeps a block entity,
        written empty (``Contents.empty``), as the game makes one. It has no
        side to aim, and a circuit holding one needs the sky over it
        (:attr:`.Circuit.needs`)."""
        _refuse_raw("detector", raw)
        cell = _cell(at, "a part's cell")
        inverted = _flag(inverted, "inverted")
        if isinstance(power, bool) or not isinstance(power, int) \
                or not 0 <= power <= 15:
            raise NBTError(f"a daylight detector's power is its rest signal, "
                           f"0 to 15, not {power!r}")
        contents = Contents.empty(_DETECTOR)
        state = BlockState(_DETECTOR, {"inverted": _text(inverted),
                                       "power": str(power)}).canonical()
        return _made("detector", cell, state,
                     {"inverted": inverted, "power": power},
                     contents=contents)

    @classmethod
    def trapdoor(cls, at, block=_NEEDED, *, against=_NEEDED,
                 top: bool = True, **raw) -> "Part":
        """A trapdoor at ``at``: ``block``, any trapdoor whose own class is
        ``TrapDoorBlock`` -- iron, the woods and the four waxed coppers --
        always named, written shut, unpowered and dry. ``against``, one of
        the four sides, is the side of its cell its panel stands against
        once it is open, which is where a ladder under it hangs: the game's
        open shape is ``TrapDoorBlock.SHAPES.get(FACING)``, a panel on the
        side opposite ``facing``, the shape a ladder of that ``facing`` has
        (javap 26.3), so the state's ``facing`` is the side opposite
        ``against`` -- a repeater's trap, so the argument is named for what
        it does. ``top`` puts it flush with the top of its cell,
        ``half=top``, and False at the bottom, ``half=bottom``.

        There is no ``open=`` or ``powered=``: the game sets both from the
        signal it reads (``TrapDoorBlock.neighborChanged``), so a machine
        writes one shut and unpowered, at rest, and an open one is play. A
        copper trapdoor that is not waxed is refused, saying why: its own
        class is none the signal model judges, and each stage of it but the
        oxidized one turns into the next on a random tick; its waxed form is
        the one to name."""
        unsaid = sorted(key for key in ("open", "powered", "waterlogged")
                        if key in raw)
        if unsaid:
            named = " or ".join(f"{key}=" for key in unsaid)
            raise TypeError(f"Part.trapdoor takes no {named}: a trapdoor is "
                            f"written shut, unpowered and dry, at rest, and "
                            f"the game opens it when it is powered")
        _refuse_raw("trapdoor", raw)
        if block is _NEEDED:
            raise TypeError("Part.trapdoor needs the trapdoor it writes: "
                            "Part.trapdoor(at, block, against=...)")
        _needed(against, "trapdoor", "against",
                "the side its open panel stands against")
        cell = _cell(at, "a part's cell")
        against = _side(against, "trapdoor", "against", _FOUR,
                        "the side its open panel stands against")
        top = _flag(top, "top")
        given = _given(block, "Part.trapdoor's block")
        classes = classes_of(given.name)
        weathers = _weathering(given.name, classes)
        if weathers is not None:
            raise NBTError(f"Part.trapdoor's block is a trapdoor whose own "
                           f"class is {_TRAPDOOR}, and {given.name} is not "
                           f"one: {weathers}")
        if not classes or classes[0] != _TRAPDOOR:
            raise NBTError(f"Part.trapdoor's block is a trapdoor, and "
                           f"{given.name} is not one")
        _unsaid(given, ("facing", "half", "open", "powered", "waterlogged"),
                "Part.trapdoor's block",
                "against= and top= say where it stands, and a trapdoor is "
                "written shut, unpowered and dry")
        state = BlockState(given.name, {
            "facing": OPPOSITE[against], "half": "top" if top else "bottom",
            "open": "false", "powered": "false",
            "waterlogged": "false"}).canonical()
        return _made("trapdoor", cell, state,
                     {"block": given.name, "against": against, "top": top})


    @classmethod
    def water(cls, at, **raw) -> "Part":
        """Still water at ``at``: one source, ``minecraft:water[level=0]``,
        in a cell of its own -- what a cane stands beside and what keeps
        farmland moist. It has no side to aim and takes its cell alone. A
        source flows from its cell once the game ticks it wherever a side
        lets water in, so the writer holds a circuit's water in by its
        water check, which refuses a source that runs; no part writes a
        flow, lava or a waterlogged block, and :meth:`block` refuses each,
        naming this part."""
        _refuse_raw("water", raw)
        cell = _cell(at, "a part's cell")
        return _made("water", cell, _SOURCE, {})

    @classmethod
    def lectern(cls, at, *, contents=_NEEDED, reader=_NEEDED,
                **raw) -> "Part":
        """A lectern at ``at`` holding ``contents``: a
        :meth:`~heaton_voxel.craft.contents.Contents.lectern` value, a book
        open at a page, or ``Contents.empty("minecraft:lectern")``, a
        lectern with no book. ``reader``, one of the four sides, is the side
        its reader stands on, which is the game's ``facing``: a lectern
        placed faces the player placing it
        (``LecternBlock.getStateForPlacement`` takes the opposite of the way
        the player looks, javap 26.3).

        Its ``has_book`` is written from ``contents`` -- true with a book,
        false without -- since a comparator reads the book only where the
        state says it holds one (``LecternBlock.getAnalogOutputSignal``),
        and its ``powered`` false: a page turn powers a lectern and
        schedules the tick 2 on that clears it (``signalPageChange``,
        ``tick``), so one stored powered with no tick scheduled stays
        powered. No argument names either. Contents that are no
        ``Contents`` are a ``TypeError``; another kind's, or one read raw,
        an ``NBTError``."""
        unsaid = sorted(key for key in ("has_book", "powered") if key in raw)
        if unsaid:
            named = " or ".join(f"{key}=" for key in unsaid)
            raise TypeError(f"Part.lectern takes no {named}: its has_book "
                            f"follows from contents=, and a lectern is "
                            f"written unpowered, since one stored powered "
                            f"with no tick scheduled stays powered")
        _refuse_raw("lectern", raw)
        _needed(contents, "lectern", "contents", "what it holds, "
                "Contents.lectern(...) or Contents.empty(\"minecraft:"
                "lectern\")")
        _needed(reader, "lectern", "reader", "the side its reader stands on")
        cell = _cell(at, "a part's cell")
        reader = _side(reader, "lectern", "reader", _FOUR,
                       "the side its reader stands on")
        if not isinstance(contents, Contents):
            raise TypeError(f"Part.lectern's contents= is a Contents value, "
                            f"Contents.lectern(...) or Contents.empty("
                            f"\"minecraft:lectern\"), not {contents!r}")
        if contents.kind != _LECTERN or contents.raw:
            raise NBTError(f"Part.lectern holds a lectern's contents, "
                           f"Contents.lectern(...) or Contents.empty("
                           f"\"minecraft:lectern\"), not "
                           f"{contents.describe()} ({noun(contents.kind)})")
        state = BlockState(_LECTERN, {
            "facing": reader,
            "has_book": _text(contents.book is not None),
            "powered": "false"}).canonical()
        return _made("lectern", cell, state,
                     {"contents": contents, "reader": reader},
                     contents=contents)

    @classmethod
    def bulb(cls, at, block=_BULB, *, lit: bool = False, **raw) -> "Part":
        """A copper bulb at ``at``: ``block``, any of the four waxed copper
        bulbs, ``minecraft:waxed_copper_bulb`` when left out, written
        ``powered=false``. ``lit`` is its rest value, kept as given: unlit
        unless said.

        There is no ``powered=``: the game sets a bulb's ``powered`` to the
        signal that reaches it, in the same update that flips its light
        where the signal rises (``CopperBulbBlock.checkAndFlip``, javap
        26.3), so a machine writes one unpowered and the writer's rest
        check judges it. A copper bulb that is not waxed is refused, saying
        why: its own class is none the signal model judges, and each stage
        of it but the oxidized one turns into the next on a random tick; its
        waxed form is the one to name."""
        if "powered" in raw:
            raise TypeError("Part.bulb takes no powered=: a copper bulb is "
                            "written unpowered, and the game sets powered "
                            "from the signal that reaches it")
        _refuse_raw("bulb", raw)
        cell = _cell(at, "a part's cell")
        lit = _flag(lit, "lit")
        given = _given(block, "Part.bulb's block")
        classes = classes_of(given.name)
        weathers = _weathering(given.name, classes)
        if weathers is not None:
            raise NBTError(f"Part.bulb's block is a copper bulb whose own "
                           f"class is {_BULB_CLASS}, and {given.name} is not "
                           f"one: {weathers}")
        if not classes or classes[0] != _BULB_CLASS:
            raise NBTError(f"Part.bulb's block is a waxed copper bulb, and "
                           f"{given.name} is not one")
        _unsaid(given, ("lit", "powered"), "Part.bulb's block",
                "lit= is its rest value, and a bulb is written unpowered")
        state = BlockState(given.name, {"lit": _text(lit),
                                        "powered": "false"}).canonical()
        return _made("bulb", cell, state, {"block": given.name, "lit": lit})

    @classmethod
    def note(cls, at, *, pitch=_NEEDED, instrument=_NEEDED,
             **raw) -> "Part":
        """A note block at ``at``: ``minecraft:note_block`` holding
        ``pitch``, 0 to 24, as its ``note``, and ``instrument``, one of
        :data:`_NOTE_INSTRUMENTS` -- the twenty instruments the block under
        a note block gives it -- written ``powered=false``.

        There is no ``powered=``: the game sets a note block's ``powered``
        to the signal that reaches it at its neighbor update, in that tick
        with no tick scheduled (``NoteBlock.neighborChanged``, javap 26.4),
        so a machine writes one unpowered and the writer's rest check
        judges it; and no ``note=``, which is ``pitch``. A head's
        instrument is refused: a note block sounds one only with the head
        standing over it (``setInstrument`` reads the block above first
        where it ``worksAboveNoteBlock``), and a rule keeps the cell over a
        note clear. A part knows one cell, so it cannot see the block under
        it: the rule lays the block that gives ``instrument`` there, and a
        note block stored with another instrument is not at rest, which the
        writer refuses (``redstone``'s rest rule for the note block)."""
        unsaid = sorted(key for key in ("note", "powered") if key in raw)
        if unsaid:
            named = " or ".join(f"{key}=" for key in unsaid)
            raise TypeError(f"Part.note takes no {named}: its note is "
                            f"pitch=, and a note block is written unpowered, "
                            f"since the game sets powered from the signal "
                            f"that reaches it")
        _refuse_raw("note", raw)
        _needed(pitch, "note", "pitch", "its note, 0 to 24")
        _needed(instrument, "note", "instrument",
                "the instrument the block under it gives")
        cell = _cell(at, "a part's cell")
        if isinstance(pitch, bool) or not isinstance(pitch, int) \
                or pitch not in _PITCHES:
            raise NBTError(f"a note block's pitch is its note, 0 to 24 -- two "
                           f"octaves of semitones -- not {pitch!r}")
        if isinstance(instrument, str) and instrument in _HEAD_INSTRUMENTS:
            raise NBTError(f"Part.note's instrument is one the block under a "
                           f"note block gives, and {instrument!r} is a "
                           f"head's: a note block sounds it only with the "
                           f"head standing over it, a cell a rule keeps "
                           f"clear")
        if (not isinstance(instrument, str)
                or instrument not in _NOTE_INSTRUMENTS):
            raise NBTError(f"Part.note's instrument is one of "
                           f"{', '.join(_NOTE_INSTRUMENTS)} -- the "
                           f"instrument the block under it gives -- not "
                           f"{instrument!r}")
        state = BlockState(_NOTE_BLOCK, {
            "instrument": instrument, "note": str(pitch),
            "powered": "false"}).canonical()
        return _made("note", cell, state,
                     {"pitch": pitch, "instrument": instrument})

    @classmethod
    def crop(cls, at, plant=_NEEDED, *, age=None, **raw) -> "Part":
        """A crop at ``at``: ``plant``, one of :data:`CROPS` by its id --
        ``minecraft:nether_wart``, or ``nether_wart`` -- at ``age``, a
        whole number from 0 to its last age, or None, the default, for
        ripe, its last age. Its state is complete,
        ``minecraft:nether_wart[age=3]``, and its intent the plant, by its
        whole id, and the age, so a ripe plant named either way is one
        part.

        A crop is the plant a machine's own work cuts: a circuit holding
        one lets it grow in its cell at any age, lets a stroke's arm cut
        it, and reads its cell empty as at rest (the module docstring). A
        part knows one cell, so it cannot see the block under it: the rule
        lays the crop's :attr:`~_Crop.soil` there, and the writer's
        footing audit judges it. A farmland crop is cut by something that
        never stands over its farmland -- an arm or a block left in its
        cell is solid and no block ``maintains_farmland`` names, so the
        game turns the farmland to dirt (read off the tag, not run), which
        neither the motion check nor a footing audit of the rest sees --
        while nether wart on soul sand asks nothing of what stands in its
        cell.

        Refused: a plant that is no crop of the table -- the torchflower
        crop and the pitcher crop among them, which a machine here cuts
        none of -- and one given with its properties, whose age is age=
        (``NBTError``); an age that is no whole number in its plant's range
        (``NBTError``); and any other keyword, ``facing=`` among them
        (``TypeError``), as every part refuses one."""
        _refuse_raw("crop", raw)
        _needed(plant, "crop", "plant", f"one of {_listed_crops()}")
        cell = _cell(at, "a part's cell")
        if isinstance(plant, BlockState) or (isinstance(plant, str)
                                             and "[" in plant):
            raise NBTError(f"Part.crop's plant is a crop by its id, and "
                           f"{str(plant)!r} names its properties: a crop's "
                           f"age is age=")
        if not isinstance(plant, str):
            raise NBTError(f"Part.crop's plant is one of {_listed_crops()} "
                           f"-- a crop a machine cuts, by its id -- not "
                           f"{plant!r}")
        name = plant if ":" in plant else f"minecraft:{plant}"
        if name not in CROPS:
            raise NBTError(f"Part.crop's plant is one of {_listed_crops()} "
                           f"-- a crop a machine cuts, by its id -- not "
                           f"{plant!r}")
        ripe = CROPS[name].ripe
        if age is None:
            age = ripe
        elif isinstance(age, bool) or not isinstance(age, int) \
                or not 0 <= age <= ripe:
            raise NBTError(f"{_bare(name)} grows from age 0 to {ripe}, so "
                           f"Part.crop's age is a whole number in that "
                           f"range, or None for ripe, not {age!r}")
        state = BlockState(name, {"age": str(age)}).canonical()
        return _made("crop", cell, state, {"plant": name, "age": age})

    @classmethod
    def rail(cls, at, joins=_NEEDED, *, kind: str = "plain",
             powered: bool = False, **raw) -> "Part":
        """A rail at ``at``, lying flat on the block below it: ``joins``
        the two sides of its cell it joins, two of north, south, east and
        west in either order -- ``("east", "west")`` -- never a shape word;
        ``kind`` ``"plain"``, ``minecraft:rail``, or ``"powered"``,
        ``minecraft:powered_rail``. A plain rail runs straight or turns a
        corner, ``("south", "east")``; a powered rail runs straight alone,
        as the game's own shapes for it do. ``powered`` is a powered rail's
        rest value, what the rail chain gives it at rest
        (``craft.redstone``'s rail family), and no plain rail's. Its state
        is complete -- ``minecraft:rail[shape=east_west,
        waterlogged=false]`` -- and its intent the joins in the order its
        shape names them, its kind and ``powered``, so two spellings of one
        rail are one part.

        It lies flat: a slope's footing is unmodeled, so no part writes an
        ascending rail. It is written dry, ``waterlogged=false``, always: a
        waterlogged rail's updates schedule the water, which nothing here
        follows, so it has no rest rule, and a circuit read back refuses
        one. A minecart may stand in a rail part's cell (:meth:`cart`),
        which a circuit takes as a cart on a rail: the rail's own footing
        is the cart's.

        Refused: joins that are no two different sides of the compass --
        ``up`` or ``down`` among them, since it lies flat -- or a shape
        word given for them (``NBTError``); a powered rail turning a corner
        and ``powered`` on a plain rail (``NBTError``); ``kind``
        ``"activator"`` or ``"detector"``, rails no rule here builds yet,
        and any other word (``NBTError``); ``powered`` that is no bool
        (``NBTError``); and ``waterlogged=``, ``shape=`` or any other
        keyword (``TypeError``)."""
        if "waterlogged" in raw:
            raise TypeError(f"Part.rail writes a rail dry, waterlogged=false, "
                            f"and takes no waterlogged=: {_RAIL_DRY_SAID}")
        _refuse_raw("rail", raw)
        _needed(joins, "rail", "joins", "the two sides it joins, as "
                "(\"east\", \"west\")")
        cell = _cell(at, "a part's cell")
        if not isinstance(kind, str) or kind not in _RAIL_BLOCKS:
            if isinstance(kind, str) and kind in _RAILS_LATER:
                raise NBTError(f"Part.rail's kind is plain or powered, not "
                               f"{kind!r}: {_RAIL_LATER_SAID}")
            raise NBTError(f"Part.rail's kind is plain or powered, not "
                           f"{kind!r}")
        powered = _flag(powered, "powered")
        if kind == "plain" and powered:
            raise NBTError("a plain rail is never powered: powered= is a "
                           "powered rail's rest value")
        sides = _rail_joins(joins)
        block = _RAIL_BLOCKS[kind]
        shape = next((shape for shape in properties_of(block)["shape"]
                      if not shape.startswith("ascending")
                      and set(shape.split("_")) == set(sides)), None)
        if shape is None:
            raise NBTError(f"a powered rail runs straight, north and south or "
                           f"east and west, and joins "
                           f"{sides[0]} and {sides[1]} turn a corner: only a "
                           f"plain rail turns one")
        properties = {"shape": shape, "waterlogged": "false"}
        if kind == "powered":
            properties["powered"] = _text(powered)
        state = BlockState(block, properties).canonical()
        return _made("rail", cell, state,
                     {"joins": tuple(shape.split("_")), "kind": kind,
                      "powered": powered})

    @classmethod
    def villager(cls, at, *, type=_PLAINS, **raw) -> "Part":  # noqa: A002 -- the game's word
        """A villager standing in ``at``, of ``type``: one of the seven
        types the game gives a villager, by id or by bare name
        (``"taiga"``), plains when left out, kept in its intent as its
        whole id. It is written unemployed, holding nothing, as
        :meth:`~heaton_voxel.craft.contents.Occupant.villager` writes one,
        and takes the profession of the job site it reaches, which is play.
        It writes no block: ``at`` is the cell it stands in, which a
        circuit keeps clear, and a villager stands two cells tall, so a
        circuit keeps the cell over it clear as well, as ``access``, and
        stands it on a block of its own whose top is full. A type the game
        lacks is the ``NBTError`` the contents value gives, since the game
        would read one as plains without a word; a type that is no string
        its ``TypeError``; any other keyword, ``facing=`` among them, a
        ``TypeError``."""
        _refuse_raw("villager", raw)
        cell = _cell(at, "a part's cell")
        occupant = Occupant.villager(type)
        return _made("villager", cell, None,
                     {"type": occupant.villager_type}, occupant=occupant)

    @classmethod
    def tnt(cls, at, **raw) -> "Part":
        """A charge at ``at``: ``minecraft:tnt[unstable=false]``, which has
        no side to aim and takes its cell alone, with no intent.

        TNT is a part a machine's own work takes away, as a crop is: set
        down beside a signal it is primed (``TntBlock.onPlace`` and
        ``neighborChanged`` call ``prime`` and remove the block where it
        answered true, javap 26.4), and a primed charge is an entity, no
        block. So its cell found empty is the charge spent, and a flight
        that leaves it primed declares so (``Flight.spends``). A circuit
        holding one is :attr:`~.circuit.Circuit.destructive` whether it
        flies or not.

        Refused: ``unstable=`` (``TypeError``) -- a part writes TNT stable,
        and an unstable TNT primes when it is broken, which no rule here
        asks -- and any other keyword, ``facing=`` among them
        (``TypeError``), as every part refuses one."""
        if "unstable" in raw:
            raise TypeError("Part.tnt takes no unstable=: a part writes TNT "
                            "stable, unstable=false, and an unstable TNT "
                            "primes when it is broken, which no rule here "
                            "asks")
        _refuse_raw("tnt", raw)
        cell = _cell(at, "a part's cell")
        return _made("tnt", cell, _STABLE_TNT, {})

    @classmethod
    def stream(cls, at, *, unit=_NEEDED, cell=_NEEDED, **raw) -> "Part":
        """One cell of flowing water at ``at``, its state the one the game
        settled: ``unit`` is the 64-hex layout digest of a sources-only
        layout the game was given to settle -- a rule's sources and walls,
        every flowing cell left air -- and ``cell`` a cell of that layout,
        ``(across, up, out)`` in its own terms. The state is
        ``captured.UNITS[unit][3][cell]`` (:mod:`.captured`), read from the
        captured table when the part is made and never an argument, since a
        level alone does not say which layout of sources made it: the level
        written is the game's, never worked out here. Water's state has no
        side to aim, so a stream turns and mirrors as it is, and its intent
        -- the unit and the cell -- goes with it into a schematic.

        Refused: a unit that is no 64-hex digest, or one the captured table
        lacks, and a cell that is no three whole numbers, or one the unit
        lacks (``NBTError``, the last two naming ``python
        tools/probe_machines.py --version 26.4 --family captures``, the run
        that settles the table); a unit whose entry is no ``(rule, step,
        counts, cells)``, or a captured value that is no text, which only a
        damaged table holds (``NBTError``, naming that run too); a captured
        state that is a source, which is
        :meth:`water`, a bubble column, which is :meth:`bubbles`, or
        anything but flowing water (``NBTError``); an argument left out, a
        raw property and any other keyword (``TypeError``)."""
        _refuse_raw("stream", raw)
        _needed(unit, "stream", "unit",
                "the layout digest of the captured unit its water was "
                "settled in")
        _needed(cell, "stream", "cell",
                "the cell of that unit whose settled water it is")
        at = _cell(at, "a part's cell")
        if (not isinstance(unit, str) or len(unit) != 64
                or any(ch not in "0123456789abcdef" for ch in unit)):
            raise NBTError(f"Part.stream's unit is the 64-hex layout digest "
                           f"of a captured unit, not {unit!r}")
        spot = _cell(cell, "Part.stream's cell")
        # Read when the part is made, so a table a test hands in, or the one
        # a capture run wrote since, is the one asked.
        from . import captured
        found = captured.UNITS.get(unit)
        if found is None:
            table = ("the captured table is empty" if captured.GAME is None
                     else f"the captured table, settled in {captured.GAME}, "
                          f"does not hold it")
            raise NBTError(f"Part.stream's unit {unit} is no captured unit: "
                           f"{table}, and {_CAPTURES_RUN} settles it")
        # The same guard the writer's _stream_unlaid gives an entry, so a
        # damaged table is refused by name, never a raw IndexError.
        if not (isinstance(found, tuple) and len(found) == 4
                and isinstance(found[3], dict)):
            raise NBTError(f"Part.stream's unit {unit[:12]} has an entry in "
                           f"the captured table that is damaged -- not the "
                           f"(rule, step, counts, cells) the table writes "
                           f"-- and {_CAPTURES_RUN} settles it again")
        text = found[3].get(spot)
        if text is None:
            raise NBTError(f"Part.stream's cell {spot} is no cell the game "
                           f"settled in captured unit {unit[:12]}, "
                           f"captured for {found[0]}: its cells are "
                           f"{_cells_said(found[3])}, and {_CAPTURES_RUN} "
                           f"settles them")
        if not isinstance(text, str):
            raise NBTError(f"the captured table gives cell {spot} of unit "
                           f"{unit[:12]} as {text!r}, which is no block "
                           f"state's text: the table is damaged, and "
                           f"{_CAPTURES_RUN} settles it again")
        state = check_state(text).canonical()
        said = (f"the captured state of cell {spot} of unit {unit[:12]}, "
                f"{state}, is")
        if state == _SOURCE:
            raise NBTError(f"{said} still water, a source, which is "
                           f"Part.water, never a stream")
        if state.name == _BUBBLE_COLUMN:
            raise NBTError(f"{said} a bubble column, which is Part.bubbles, "
                           f"never a stream")
        if state.name != _WATER:
            raise NBTError(f"{said} no flowing water, and a stream is "
                           f"flowing water")
        return _made("stream", at, state, {"unit": unit, "cell": spot})

    @classmethod
    def bubbles(cls, at, *, drag=False, **raw) -> "Part":
        """A bubble column at ``at``: ``minecraft:bubble_column``, pushing
        up, or with ``drag`` dragging down. Written itself, since a column's
        state is its floor's alone (``BubbleColumnBlock.getColumnState``,
        javap 26.4): soul sand under a column that pushes up, a magma block
        under one that drags down, or another column of its own drag. What
        it stands over is the rule's to lay; nothing here reads its floor.
        Read back, a column is this part by its class,
        ``BubbleColumnBlock``.

        Refused: a ``drag`` that is not True or False (``NBTError``), a raw
        property and any other keyword (``TypeError``)."""
        _refuse_raw("bubbles", raw)
        at = _cell(at, "a part's cell")
        drag = _flag(drag, "Part.bubbles's drag")
        state = BlockState(_BUBBLE_COLUMN,
                           {"drag": "true" if drag else "false"}).canonical()
        return _made("bubbles", at, state, {"drag": drag})

    @classmethod
    def lava(cls, at, **raw) -> "Part":
        """Still lava at ``at``: one source, ``minecraft:lava[level=0]``,
        in a cell of its own -- a cooker's blade, which burns what stands
        in it. It has no side to aim and takes its cell alone, with no
        intent.

        The only way a circuit holds lava: :meth:`block` refuses lava,
        naming this part, :meth:`~.circuit.Circuit.read` and
        :meth:`~.circuit.Circuit.from_schematic` read a source as this
        part, and both refuse flowing lava, which runs. A circuit holding
        one needs ``("box", cell)`` where it stands
        (:attr:`~.circuit.Circuit.needs`): lava sets fire to what it
        reaches at its random tick (``LavaFluid.randomTick``) and runs
        where a side lets it, so the writer holds its box -- every side of
        it and the cell under it walled, no water beside it, nothing for
        fire to take within its reach -- before anything is written.

        Refused: ``level=`` and any other keyword, ``facing=`` among them
        (``TypeError``), as every part refuses one."""
        _refuse_raw("lava", raw)
        cell = _cell(at, "a part's cell")
        return _made("lava", cell, _LAVA_SOURCE, {})

    @classmethod
    def turf(cls, at, **raw) -> "Part":
        """Turf at ``at``: ``minecraft:grass_block[snowy=false]``, the
        grass a sheep bites. It has no side to aim and takes its cell
        alone, with no intent.

        A sheep that eats it turns it to the other block of its pair,
        ``minecraft:dirt`` (``EatBlockGoal``, javap 26.4.1), and the grass
        round it grows it back (``SpreadingSnowyBlock.randomTick``), so its
        cell found as dirt is the turf bitten, at rest -- as a crop's cell
        found empty is the plant cut -- and the writer lays it again as
        grass. A part knows one cell: the light that regrows it and what
        stands round it are the rule's to lay. A sheep bites a grass
        block laid with :meth:`block` all the same, since the game asks
        the block alone, but the circuit does not know it as turf, so its
        cell found dirt is not taken as at rest.

        Refused: ``snowy=`` and any other keyword, ``facing=`` among them
        (``TypeError``), as every part refuses one."""
        _refuse_raw("turf", raw)
        cell = _cell(at, "a part's cell")
        return _made("turf", cell, _TURF_STATE, {})

    @classmethod
    def hive(cls, at, *, front=_NEEDED, **raw) -> "Part":
        """A beehive at ``at`` whose front faces ``front``, one of the four
        compass words, the side its bees fly in and out by, whose cell a
        rule keeps clear: ``minecraft:beehive[facing=..., honey_level=0]``,
        holding what an empty one holds.

        It is laid empty and at level 0, and no argument names either: the
        bees are the owner's to bring, and what they make of it is play.
        A hive with bees in it, or with the flower they last worked, reads
        as the empty one (``Contents.read``), so the writer leaves a hive
        standing with its bees, and its level changes as a bee comes home
        and as shears cut it (``BeehiveBlock``, javap 26.4.1). Read back as
        a part, a hive is this one only at level 0.

        Refused: a ``front`` that is no side of the four (``NBTError``),
        and any other keyword, ``honey_level=`` and ``facing=`` among them
        (``TypeError``). A bee nest is no part's: :meth:`block` refuses it,
        naming this one."""
        if "honey_level" in raw:
            raise TypeError("Part.hive takes no honey_level=: a hive is laid "
                            "at level 0, and what fills it is its bees'")
        _refuse_raw("hive", raw)
        _needed(front, "hive", "front", "the side its bees fly in and out by")
        cell = _cell(at, "a part's cell")
        front = _side(front, "hive", "front", _FOUR,
                      "the side its bees fly in and out by")
        state = BlockState(_HIVE, {"facing": front,
                                   "honey_level": "0"}).canonical()
        return _made("hive", cell, state, {"front": front},
                     contents=Contents.empty(_HIVE))

    @classmethod
    def sapling(cls, at, tree: str = "birch", **raw) -> "Part":
        """A sapling at ``at`` that grows into ``tree``, a word of
        :data:`SAPLINGS`: ``minecraft:birch_sapling[stage=0]``.

        A circuit holding one lets its cell grow the sapling at any stage
        and the tree's log, reads the cell empty as at rest, the tree
        felled, and the writer plants it again (the module docstring). A
        part knows one cell: the soil under it, the room the tree asks
        round it, its light, and what may stand in the cells its trunk and
        leaves reach are the rule's to lay and to name. No light is
        declared as a need: a sapling survives in the dark.

        Refused: a tree the table lacks (``NBTError``); ``stage=`` and any
        other keyword, ``facing=`` among them (``TypeError``)."""
        _refuse_raw("sapling", raw)
        cell = _cell(at, "a part's cell")
        if not isinstance(tree, str) or tree not in SAPLINGS:
            raise NBTError(f"Part.sapling's tree is one of "
                           f"{', '.join(SAPLINGS)} -- a tree a machine here "
                           f"fells -- not {tree!r}")
        state = BlockState(SAPLINGS[tree].sapling, {"stage": "0"}).canonical()
        return _made("sapling", cell, state, {"tree": tree})

    @classmethod
    def bed(cls, at, *, head=_NEEDED, half: str = "foot",
            color: str = "red", **raw) -> "Part":
        """One half of a bed at ``at``: its ``half``, ``"foot"`` or
        ``"head"``, of the bed whose pillow lies on the side ``head`` of its
        foot's cell, one of the four compass words.

        Both halves of one bed take the same ``head=``: a bed with its foot
        at ``(0, 0, 4)`` and ``head="north"`` has its other half,
        ``half="head"``, at ``(0, 0, 3)``. That side is the game's own
        ``facing`` in both (the module docstring). ``color`` is a word of
        :data:`BEDS`. A half is a plain block and holds nothing: no game
        read here keeps a block entity for a bed. One half alone is what the
        game takes away at its next update, so a circuit holds both.

        Refused: a ``head`` that is no side of the four, a ``half`` that is
        neither, a color the table lacks (``NBTError``); ``occupied=``,
        since who sleeps in a bed is play and a part lays one empty, and any
        other keyword, ``facing=`` and ``part=`` among them
        (``TypeError``)."""
        if "occupied" in raw:
            raise TypeError("Part.bed takes no occupied=: a bed is laid with "
                            "nobody in it, and who sleeps there is play")
        _refuse_raw("bed", raw)
        said = "the side of its foot's cell the pillow lies on"
        _needed(head, "bed", "head", said)
        cell = _cell(at, "a part's cell")
        head = _side(head, "bed", "head", _FOUR, said)
        half = _side(half, "bed", "half", _BED_HALVES,
                     "which of a bed's two cells it is")
        if not isinstance(color, str) or color not in BEDS:
            raise NBTError(f"Part.bed's color is one of {', '.join(BEDS)} -- "
                           f"a bed the game has been run with -- not "
                           f"{color!r}")
        state = BlockState(BEDS[color], {"facing": head, "occupied": "false",
                                         "part": half}).canonical()
        return _made("bed", cell, state,
                     {"head": head, "half": half, "color": color})

    @classmethod
    def portal(cls, at, *, axis=_NEEDED, **raw) -> "Part":
        """One cell of a lit nether portal at ``at``, its sheet running
        along ``axis``: ``"x"``, east to west, or ``"z"``, north to south:
        ``minecraft:nether_portal[axis=...]``.

        A part knows one cell. The game makes air of a portal's cell at a
        change on its plane unless a complete frame of obsidian stands round
        the sheet (``NetherPortalBlock.updateShape``, javap 26.4.1), and
        that frame is the rule's to lay.

        Refused: an ``axis`` that is neither (``NBTError``), ``y`` among
        them; and any other keyword, ``facing=`` among them
        (``TypeError``)."""
        _refuse_raw("portal", raw)
        _needed(axis, "portal", "axis", "the way its sheet runs")
        cell = _cell(at, "a part's cell")
        axis = _side(axis, "portal", "axis", _PORTAL_AXES,
                     "the way its sheet runs, east to west or north to south")
        state = BlockState(_PORTAL, {"axis": axis}).canonical()
        return _made("portal", cell, state, {"axis": axis})


def _rail_joins(joins) -> tuple:
    """``joins``, two different sides of the compass, as a tuple, or the
    ``NBTError`` naming what :meth:`Part.rail` takes: a shape word given
    whole, ``"east_west"``, is no pair of sides."""
    if isinstance(joins, str):
        raise NBTError(f"Part.rail's joins are the two sides it joins, as "
                       f"(\"east\", \"west\"), never a shape word: not "
                       f"{joins!r}")
    try:
        sides = tuple(joins)
    except TypeError:
        sides = None
    if (sides is None or len(sides) != 2
            or not all(isinstance(side, str) and side in COMPASS
                       for side in sides)):
        raise NBTError(f"Part.rail's joins are two of north, south, east, "
                       f"west -- the sides of its cell it joins, flat, since "
                       f"a slope's footing is unmodeled -- not {joins!r}")
    if sides[0] == sides[1]:
        raise NBTError(f"Part.rail's joins are two different sides, and "
                       f"{joins!r} names {sides[0]} twice")
    return sides


def _turf_rests(found) -> bool:
    """Whether ``found`` -- a turf's cell as the game loads it, or None
    where it could not be read -- stands there at rest: grass, as
    :meth:`Part.turf` lays it, with or without snow on it, or dirt, the
    other block of its pair, which a sheep's bite leaves and the grass
    round it grows back, as a crop's cell found empty is the plant cut.
    Anything else, and a cell not read, is not at rest."""
    if found is None:
        return False
    return as_state(found).name in (_TURF, _BITTEN)


def _planted(part: "Part") -> tuple:
    """The block ids that may stand in the cell of ``part``, a plant its
    machine's own work takes away, the one it plants first: a crop's own
    plant, and a sapling and its tree's log. ``()`` for any other part. Its
    cell grows them without being told, and found empty it is at rest."""
    if part.kind == "crop":
        return (part.intent["plant"],)
    if part.kind == "sapling":
        tree = SAPLINGS[part.intent["tree"]]
        return (tree.sapling, tree.log)
    return ()


def _listed_crops() -> str:
    """The ids of :data:`CROPS`, in words."""
    names = list(CROPS)
    return ", ".join(names[:-1]) + " or " + names[-1]


#: How many of a captured unit's cells a refusal names before it counts
#: the rest.
_CELLS_NAMED = 6


def _cells_said(cells) -> str:
    """A captured unit's cells in words, in ``(y, z, x)`` order: the first
    :data:`_CELLS_NAMED` and how many more."""
    ordered = sorted(cells, key=lambda cell: (cell[1], cell[2], cell[0]))
    if not ordered:
        return "none"
    shown = ", ".join(str(cell) for cell in ordered[:_CELLS_NAMED])
    rest = len(ordered) - _CELLS_NAMED
    return shown if rest <= 0 else f"{shown} and {rest} more"


def _sticky(kind: str, block: str, at, raw: dict) -> Part:
    """A slime or a honey block (``kind``, writing ``block``): the one
    constructor both share, taking a cell alone."""
    _refuse_raw(kind, raw)
    cell = _cell(at, "a part's cell")
    return _made(kind, cell, BlockState(block).canonical(), {})


def _firing(kind: str, raw: dict, at, firing, items, triggered) -> Part:
    """A dropper or a dispenser (``kind``): the one constructor both
    share, firing out of its side ``firing``."""
    _refuse_raw(kind, raw)
    _needed(firing, kind, "firing", "the side it fires out of")
    cell = _cell(at, "a part's cell")
    firing = _side(firing, kind, "firing", _SIX, "the side it fires out of")
    triggered = _flag(triggered, "triggered")
    block = f"minecraft:{kind}"
    contents = Contents.container(block, items)
    state = BlockState(block, {"facing": firing,
                               "triggered": _text(triggered)}).canonical()
    return _made(kind, cell, state,
                 {"firing": firing, "items": contents.items,
                  "triggered": triggered}, contents=contents)


def _resting(on: str) -> str:
    """Where a part stands or hangs, in words."""
    if on == "down":
        return "on the block below it"
    if on == "up":
        return "on the block above it"
    return f"on the block to its {on}"


def _made(kind: str, cell, state: BlockState | None, intent: dict, *,
          casing: bool = False, contents: Contents | None = None,
          occupant: Occupant | None = None) -> Part:
    """A part, its slots set past the immutability guard: a block part
    writing ``state`` at ``cell``, or, with ``state`` None, an entity part
    writing no block."""
    part = object.__new__(Part)
    set_ = object.__setattr__
    set_(part, "_kind", kind)
    set_(part, "_at", cell)
    set_(part, "_cells", MappingProxyType({} if state is None
                                          else {cell: state}))
    set_(part, "_casing", casing)
    set_(part, "_intent", MappingProxyType(dict(intent)))
    set_(part, "_contents", contents)
    set_(part, "_occupant", occupant)
    return part


def _rebuilt_part(kind: str, at, intent) -> Part:
    """A part rebuilt through the constructor named by ``kind``, which is
    how one unpickles: a found part through :func:`_found`, and a
    container's or a cart's ``items`` -- kept as ``(slot, Stack)`` pairs
    -- given back as the mapping ``{slot: Stack}`` its constructor
    takes."""
    intent = dict(intent)
    if kind == "found":
        return _found(at, intent["state"])
    if kind == "block" and "role" in intent:
        intent["casing"] = intent.pop("role")
    if "items" in intent:
        intent["items"] = dict(intent["items"])
    return getattr(Part, kind)(at, **intent)


def _found(at, state) -> Part:
    """A part of kind ``"found"``: ``state``, a block the game has, kept at
    ``at`` as it stands -- what :meth:`Circuit.read` and
    :meth:`Circuit.from_schematic` give a block no constructor names, a
    pressed button, a door, a powered observer. Its state is complete and
    canonical, and its intent ``{"state": <that state's text>}``.

    Not a constructor a session types: the rule against raw facings
    stands. Refused: an id the game lacks, or a property or value its
    block does not take (IllegalBlock); any of the game's airs and a
    structure void (``NBTError``); a block that keeps a block entity
    (``NBTError``, in :func:`_plain`'s words for it): a part as found never
    holds one; and a piston with its arm out and a piston's arm
    (``NBTError``, in :func:`_inferred`'s words): a circuit is read at
    rest, and neither is ever kept as found, a pickle of one made before
    phase 3 included; and a waterlogged rail, any of the four (``NBTError``):
    its updates schedule the water, which nothing here follows, so it has
    no rest rule. A retracted piston is still kept where it is asked,
    though a read names it :meth:`Part.piston`."""
    cell = _cell(at, "a part's cell")
    state = check_state(state).canonical()
    if _empty(state):
        raise NBTError(f"{cell} holds {state.name}, which is no part: a cell "
                       f"kept empty is volume")
    if state.name == STRUCTURE_VOID:
        raise NBTError(f"{cell} holds {state.name}, which is no part: a "
                       f"circuit leaves no cell to the world")
    kept = _keeper(state.name, classes_of(state.name))
    if kept is not None:
        raise NBTError(f"{cell} holds {state}, and a part as found holds no "
                       f"block entity: {kept}")
    _refuse_out(cell, state, classes_of(state.name))
    if (_BASE_RAIL in classes_of(state.name)
            and state.properties.get("waterlogged") == "true"):
        raise NBTError(f"{cell} holds {state}, a waterlogged rail, which is "
                       f"no part: {_RAIL_DRY_SAID}")
    return _made("found", cell, state, {"state": str(state)})


def _refuse_out(cell, state, classes) -> None:
    """Refuse ``state`` at ``cell`` (``NBTError``) where it is a piston
    with its arm out or a piston's arm: a circuit is read at rest, its
    pistons retracted -- the one refusal :func:`_inferred` and
    :func:`_found` make of a stroke caught standing."""
    if _PISTON_BASE in classes and state.properties["extended"] == "true":
        raise NBTError(f"{cell} holds {state}, a piston with its arm out: a "
                       f"circuit is read at rest, its pistons retracted")
    if _PISTON_HEAD in classes:
        raise NBTError(f"{cell} holds {state}, a piston's arm: a circuit is "
                       f"read at rest, its pistons retracted")


def _hanging(properties: dict) -> dict:
    """The ``on`` and ``handle`` a lever's or a button's state was hung
    by: a floor or ceiling one lies its ``facing`` way, and a wall one
    faces away from the block it hangs on."""
    face, facing = properties["face"], properties["facing"]
    if face == "floor":
        return {"on": "down", "handle": facing}
    if face == "ceiling":
        return {"on": "up", "handle": facing}
    return {"on": OPPOSITE[facing]}


def _named_part(cell, state: BlockState, classes) -> Part | None:
    """The part a constructor makes of ``state`` (canonical), or None for
    a block no part between the repeater and the lamp, nor the piston, the
    slime, the honey, the observer, the trapdoor, the bulb or the note
    block writes -- or one whose
    state that
    part's constructor will not write, a pressed button or a pressed
    plate. An observer is named by the side it watches whether it is
    powered or not, and :func:`_inferred` keeps a powered one as found,
    since the part it names writes another state. A
    piston is named by its facing and whether it is the sticky one; one
    with its arm out names a part that writes another state, and
    :func:`_inferred` refuses it before asking here. A trapdoor is named
    by its block, the side opposite its facing and its half, by its own
    class only, so a copper trapdoor that is not waxed is none: an open, a
    powered or a waterlogged one names a part that writes another state,
    and :func:`_inferred` keeps it as found. A copper bulb is named by its
    block and its ``lit``, by its own class only, so one that is not waxed
    is none; a powered one names a part that writes another state, and
    :func:`_inferred` keeps it as found. A note block is named by its
    pitch and its instrument, by its own class, ``NoteBlock``; a powered
    one names a part that writes another state, and one holding a head's
    instrument is refused by :meth:`Part.note`, so :func:`_inferred` keeps
    both as found. A plain or a powered rail, by its id, is named by the
    two sides its shape joins and, a powered one, its ``powered``; a
    sloping one is refused by :meth:`Part.rail`, and a waterlogged one
    names a part that writes another state, so :func:`_inferred` takes
    each to :func:`_found`, which keeps the first and refuses the second.
    TNT is :meth:`Part.tnt`, which writes it stable: an unstable one names
    a part that writes another state, and :func:`_inferred` keeps it as
    found. A bubble column is :meth:`Part.bubbles`, by its class,
    ``BubbleColumnBlock``, at the drag it stands at. A bed of a color of
    :data:`BEDS` is :meth:`Part.bed`, by its id, and one somebody sleeps in
    names a part that writes another state, which :func:`_inferred` keeps
    as found; a bed of another color or of straw is no part's. A portal's
    cell is :meth:`Part.portal`."""
    p = state.properties
    if "RepeaterBlock" in classes:
        return Part.repeater(cell, toward=OPPOSITE[p["facing"]],
                             delay=int(p["delay"]),
                             powered=p["powered"] == "true",
                             locked=p["locked"] == "true")
    if "RedstoneWallTorchBlock" in classes:
        return Part.torch(cell, on=OPPOSITE[p["facing"]],
                          lit=p["lit"] == "true")
    if "RedstoneTorchBlock" in classes:
        return Part.torch(cell, on="down", lit=p["lit"] == "true")
    if "LeverBlock" in classes:
        return Part.lever(cell, **_hanging(p), powered=p["powered"] == "true")
    if "ButtonBlock" in classes and p.get("powered") == "false":
        return Part.button(cell, block=state.name, **_hanging(p))
    if ("BasePressurePlateBlock" in classes
            and p.get("powered", "false") == "false"
            and p.get("power", "0") == "0"):
        return Part.plate(cell, block=state.name)
    if "RedstoneLampBlock" in classes:
        return Part.lamp(cell, lit=p["lit"] == "true")
    if _PISTON_BASE in classes:
        return Part.piston(cell, pushing=p["facing"],
                           sticky=state.name == _STICKY_PISTON)
    if "SlimeBlock" in classes:
        return Part.slime(cell)
    if "HoneyBlock" in classes:
        return Part.honey(cell)
    if "ObserverBlock" in classes:
        return Part.observer(cell, watching=p["facing"])
    if classes and classes[0] == _TRAPDOOR:
        return Part.trapdoor(cell, state.name, against=OPPOSITE[p["facing"]],
                             top=p["half"] == "top")
    if classes and classes[0] == _BULB_CLASS:
        return Part.bulb(cell, state.name, lit=p["lit"] == "true")
    if classes and classes[0] == _NOTE_CLASS:
        return Part.note(cell, pitch=int(p["note"]),
                         instrument=p["instrument"])
    kind = _RAIL_KINDS.get(state.name)
    if kind is not None:
        return Part.rail(cell, tuple(p["shape"].split("_")), kind=kind,
                         powered=p.get("powered") == "true")
    if "TntBlock" in classes:
        return Part.tnt(cell)
    if _BUBBLE_CLASS in classes:
        return Part.bubbles(cell, drag=p["drag"] == "true")
    if state.name in _BED_COLORS:
        return Part.bed(cell, head=p["facing"], half=p["part"],
                        color=_BED_COLORS[state.name])
    if state.name == _PORTAL:
        return Part.portal(cell, axis=p["axis"])
    return None


def _unwritten(part: str, properties) -> str | None:
    """Why a state of a contents part's block is none that part writes --
    a double chest, a waterlogged one, an open barrel, a lit furnace, a
    hive with honey in it -- or None for one it does."""
    if part == "chest":
        if properties.get("type") != "single":
            return "a double chest: a part for one comes with M4"
        if properties.get("waterlogged") == "true":
            return ("a waterlogged chest: a part writes a chest dry, and "
                    "still water is Part.water, a source in a cell of its "
                    "own")
    if part == "barrel" and properties.get("open") == "true":
        return ("an open barrel: a barrel stands open while a player has it "
                "open, and a part writes one closed")
    if part == "furnace" and properties.get("lit") == "true":
        return ("a lit furnace: what it burns is play, and a part writes one "
                "unlit")
    if part == "lectern" and properties.get("powered") == "true":
        return ("a powered lectern: a page turn powers one and schedules the "
                "tick that clears it, and one stored powered with no tick "
                "scheduled stays powered; a part writes one unpowered")
    if part == "hive" and properties.get("honey_level") != "0":
        return (f"a hive at honey_level {properties.get('honey_level')}: "
                f"what fills one is its bees', which is play, and a part "
                f"writes one at 0")
    return None


def _book_said(state: BlockState, contents: Contents) -> str | None:
    """Why a lectern's ``state`` (canonical) disagrees with ``contents``,
    read with it -- ``has_book`` true with no book, or false with one --
    or None where they agree, or ``state`` is no lectern: a comparator
    reads a lectern's book only where its state says it holds one
    (``LecternBlock.getAnalogOutputSignal``, javap 26.3), so the two are
    one fact a part writes together."""
    if state.name != _LECTERN:
        return None
    says = state.properties.get("has_book") == "true"
    holds = contents.book is not None
    if says == holds:
        return None
    if says:
        return ("its state says has_book=true and its block entity holds no "
                "book, so a comparator reads it at 14, a book it does not "
                "hold")
    return ("its state says has_book=false and its block entity holds a "
            "book, which no comparator reads")


def _rested(cell, contents: Contents) -> None:
    """Refuse a hopper read with any ``TransferCooldown`` but 0: the value
    every idle hopper holds once the game has ticked it, since
    ``HopperBlockEntity.pushItemsTick`` counts the cooldown down and sets
    0 wherever it is not above 0 (javap, 26.3), and the one a part
    writes."""
    held = contents.cooldown
    if held == 0:
        return
    if held is None:
        held = -1
    if held < 0:
        raise NBTError(f"the hopper at {cell} holds TransferCooldown {held}: "
                       f"the game has not ticked it since it was written, and "
                       f"its first tick sets 0 "
                       f"(HopperBlockEntity.pushItemsTick); a part writes 0")
    raise NBTError(f"the hopper at {cell} holds TransferCooldown {held}: it "
                   f"is counting down after an item moved through it "
                   f"(HopperBlockEntity.tryMoveItems and tryMoveInItem), "
                   f"which is play, and an idle hopper holds 0; a part "
                   f"writes 0")


def _read_back(part: str, cell, state: BlockState,
               contents: Contents) -> Part:
    """The ``part`` that ``state`` (canonical) and ``contents`` name at
    ``cell``, its intent read off the state and its items or output off
    the contents."""
    p = state.properties
    items = dict(contents.items)
    if part == "hopper":
        return Part.hopper(cell, into=p["facing"], items=items,
                           enabled=p["enabled"] == "true")
    if part in ("dropper", "dispenser"):
        return getattr(Part, part)(cell, firing=p["facing"], items=items,
                                   triggered=p["triggered"] == "true")
    if part == "chest":
        return Part.chest(cell, front=p["facing"], items=items)
    if part == "barrel":
        return Part.barrel(cell, lid=p["facing"], items=items)
    if part == "furnace":
        return Part.furnace(cell, front=p["facing"], kind=_bare(state.name),
                            items=items)
    if part == "detector":
        return Part.detector(cell, inverted=p["inverted"] == "true",
                             power=int(p["power"]))
    if part == "lectern":
        return Part.lectern(cell, contents=contents, reader=p["facing"])
    if part == "hive":
        return Part.hive(cell, front=p["facing"])
    return Part.comparator(cell, toward=OPPOSITE[p["facing"]],
                           mode=p["mode"], powered=p["powered"] == "true",
                           output=contents.output)


def _kept(cell, state: BlockState, classes, contents) -> Part:
    """The contents part ``state`` (canonical) is at ``cell``, read with
    ``contents``, or the refusal of it: :func:`_inferred`'s first rule."""
    part = _contents_part(state.name, classes)
    if part is None:
        raise NBTError(f"{cell} holds {state}, which is no part: "
                       f"{_keeper(state.name, classes)}")
    if contents is None:
        raise NBTError(f"{cell} holds {state}, whose block keeps a block "
                       f"entity, and nothing was read with it: a part for it "
                       f"is read with what it holds")
    if contents.raw:
        raise NBTError(f"{cell} holds {state} with {contents.describe()}: a "
                       f"part holds only what a contents case reads")
    kind = kind_of(state.name)
    if contents.kind != kind:
        raise NBTError(f"{cell} holds {state}, which keeps {noun(kind)} block "
                       f"entity, and what was read with it is "
                       f"{noun(contents.kind)}'s")
    why = _unwritten(part, state.properties)
    if why is not None:
        raise NBTError(f"{cell} holds {state}, which is no part: {why}")
    why = _book_said(state, contents)
    if why is not None:
        raise NBTError(f"{cell} holds {state} with {contents.describe()}, "
                       f"which is no part: {why}")
    if part == "hopper":
        _rested(cell, contents)
    made = _read_back(part, cell, state, contents)
    if made.cells.get(cell) != state or made.contents != contents:
        raise NBTError(f"{cell} holds {state} with {contents.describe()}, "
                       f"which Part.{part} does not write as it stands")
    return made


def _inferred(at, state, contents=None) -> Part:
    """The part ``state`` is, at ``at``, with ``contents`` -- the
    :class:`~heaton_voxel.craft.contents.Contents` read with it, where its
    block keeps a block entity: the first of these that applies.

    1. a block that keeps a block entity: the part that writes its block
       (a hopper, a dropper, a dispenser, a single dry chest, a closed
       barrel, an unlit furnace, smoker or blast furnace, a comparator, a
       daylight detector, an unpowered lectern, a beehive at level 0,
       whatever bees are in it),
       its intent read off the state and its items, output or book off
       ``contents``, taken only where that part writes ``state`` and
       ``contents`` exactly -- and refused otherwise, never kept as found:
       a double chest, a waterlogged one, an open barrel, a lit furnace, a
       powered lectern, one whose ``has_book`` disagrees with what it
       holds (:func:`_book_said`) and a hive with honey in it are no
       part's; a hopper is read only at
       ``TransferCooldown`` 0, the value a part writes and the game's
       first tick sets; nothing read
       with it, a raw value and another kind's block entity are refused;
       and a block no part writes -- a moving piston, a trapped chest, a
       bee nest, a jukebox -- is refused in :func:`_plain`'s words for it;
    2. dust: :meth:`Part.dust`, a dot where all four of its sides are
       ``none``. Its sides and power are the circuit's to settle.
    3. a piston with its arm out (``extended=true``) and a piston's arm:
       refused, never kept as found -- a circuit is read at rest, its
       pistons retracted;
    4. to 10. a repeater, a wall torch, a standing torch, a lever, an
       unpressed button, an unpressed plate, a lamp, a retracted piston,
       slime, honey, an unpowered observer, a shut, unpowered, dry
       trapdoor whose own class is ``TrapDoorBlock``, an unpowered copper
       bulb whose own class is ``CopperBulbBlock`` or an unpowered note
       block whose own class is ``NoteBlock`` and whose instrument is no
       head's: the constructor that
       writes it, its intent read off the state -- taken only when what the
       constructor writes is ``state`` exactly, so a state no constructor
       writes, a powered observer and an open trapdoor among them, is kept
       as found, never forced -- a powered bulb among them, and a powered
       note block or one holding a head's instrument. A copper
       trapdoor or a copper bulb that is not waxed is turned away by its own
       class before this (:func:`_weathering`), and :func:`_plain` refuses
       it for the same reason, so it is kept as found too, never inferred a
       trapdoor or a bulb.
    10a. still water, a source: :meth:`Part.water`. Flowing water, lava and
        a wet state of any other block are no part's here, and kept as
        found. A source of lava is made :meth:`Part.lava` by the readers
        (``circuit._read_part``), not here, and flowing lava they refuse.
    10b. a crop of :data:`CROPS`, by its block id and never its class:
        :meth:`Part.crop` at the age it stands at. A torchflower crop and a
        pitcher crop are no crop of the table, and stay what they were. And
        a sapling of :data:`SAPLINGS`, by its block id, at stage 0:
        :meth:`Part.sapling`. One at its next stage, which no part writes,
        is kept as found, and any other sapling is a plain block.
    10c. a plain or a powered rail, by its block id, lying flat and dry:
        :meth:`Part.rail` joining the two sides its shape names, a powered
        rail at the ``powered`` it stands at. A sloping rail is no part's,
        and is kept as found, as are an activator and a detector rail; a
        waterlogged rail of any of the four is refused (:func:`_found`):
        its updates schedule the water, which nothing here follows.
    10d. TNT, stable: :meth:`Part.tnt`. An unstable one is kept as found.
    10e. a bubble column, by its class: :meth:`Part.bubbles` at the drag it
        stands at. Flowing water stays as found (10a): a level alone does not
        say which capture made it, so no stream is inferred: a circuit read
        off a world refuses it, and one read out of a schematic is a stream
        only where the schematic's intent names its capture.
    10f. a half of a bed of a color of :data:`BEDS`, by its block id, with
        nobody in it: :meth:`Part.bed`, its head the side it faces. One
        ``occupied`` is kept as found, as a pressed button is, and so is a
        bed of another color or of straw, which :meth:`Part.block` does not
        take either.
    10g. a portal's cell: :meth:`Part.portal` along its axis.
    11. a plain block (:func:`_plain`), once the properties a block update
        derives are left to the circuit: :meth:`Part.block`.
    12. anything else: :func:`_found`.

    ``state`` is held to the game's registry first (IllegalBlock); an air
    or a structure void is the ``NBTError`` of :func:`_found`; contents
    given with a block that keeps no block entity are an ``NBTError``, and
    contents that are no ``Contents`` a ``TypeError``."""
    cell = _cell(at, "a part's cell")
    state = check_state(state).canonical()
    if contents is not None and not isinstance(contents, Contents):
        raise TypeError(f"what is read with a part is a Contents value, not "
                        f"{contents!r}")
    classes = classes_of(state.name)
    if _MOVING_PISTON in classes or block_entity_of(state.name) is not None:
        return _kept(cell, state, classes, contents)
    if contents is not None:
        raise NBTError(f"{cell} holds {state}, whose block keeps no block "
                       f"entity, and {noun(contents.kind)} block entity was "
                       f"read with it ({contents.describe()})")
    _refuse_out(cell, state, classes)
    if state == _SOURCE:
        return Part.water(cell)
    if state.name in CROPS:
        return Part.crop(cell, state.name, age=int(state.properties["age"]))
    if state.name in _SAPLING_TREES and state.properties["stage"] == "0":
        return Part.sapling(cell, _SAPLING_TREES[state.name])
    if "RedstoneWireBlock" in classes:
        properties = state.properties
        return Part.dust(cell, dot=all(properties[side] == "none"
                                       for side in COMPASS))
    try:
        named = _named_part(cell, state, classes)
    except NBTError:
        named = None
    if named is not None:
        return named if named.cells[cell] == state else _found(cell, state)
    reset = _without_derived(state)
    if _plain(reset) is None:
        return Part.block(cell, reset)
    return _found(cell, state)


def _entity_part(at, occupant) -> Part:
    """The entity part ``occupant`` -- an
    :class:`~heaton_voxel.craft.contents.Occupant`, as read back -- is at
    ``at``: :meth:`Part.frame` hung on its ``on`` side, holding its item
    turned as it is, a glow frame where it is one; :meth:`Part.painting`
    hung on its ``on`` side, showing its variant; :meth:`Part.villager` of
    its type; or :meth:`Part.cart` of
    its kind, holding its items -- taken only where that part puts
    ``occupant`` in ``at`` exactly, as :func:`_inferred` takes a contents
    part only where it writes what was read.

    Refused (``NBTError``): a raw occupant, which no case here reads; a
    frame fixed or invisible, and a hopper cart disabled, which no part
    writes; any occupant that stands in its cell and is neither a villager
    nor a minecart, which no part writes, named, never taken for a cart;
    an occupant the part would put there otherwise, never made into the
    part's; and an occupant that is no ``Occupant`` (``TypeError``).
    A villager is :meth:`Part.villager` of its type, whatever the game has
    made of it since -- its profession, its trades, where it stands in its
    cell -- which ``Occupant.read`` reads as play."""
    cell = _cell(at, "a part's cell")
    if not isinstance(occupant, Occupant):
        raise TypeError(f"what stands in a part's cell is an Occupant value, "
                        f"not {occupant!r}")
    if occupant.raw:
        raise NBTError(f"{cell} holds {occupant.describe()}: an entity part "
                       f"holds only what a contents case reads")
    if occupant.variant is not None:
        part = "painting"
        made = Part.painting(cell, variant=occupant.variant, on=occupant.on)
    elif occupant.hangs:
        if occupant.fixed or occupant.invisible:
            raise NBTError(f"{cell} holds {noun(occupant.kind)} no part "
                           f"writes ({occupant.describe()}): Part.frame hangs "
                           f"a frame neither fixed nor invisible")
        part = "frame"
        made = Part.frame(cell, on=occupant.on, item=occupant.item,
                          turns=occupant.rotation,
                          glow=occupant.kind == _GLOW_FRAME)
    elif occupant.villager_type is not None:
        part = "villager"
        made = Part.villager(cell, type=occupant.villager_type)
    elif occupant.kind not in _CART_WORDS:
        raise NBTError(f"{cell} holds {noun(occupant.kind)}, which no "
                       f"part writes: an entity standing in its cell is a "
                       f"part's only where it is a minecart or a villager")
    else:
        if occupant.enabled is False:
            raise NBTError(f"{cell} holds {noun(occupant.kind)} no part "
                           f"writes ({occupant.describe()}): Part.cart stands "
                           f"a hopper cart enabled")
        part = "cart"
        made = Part.cart(cell, kind=_CART_WORDS[occupant.kind],
                         items=dict(occupant.items))
    if made.at != cell or made.occupant != occupant:
        raise NBTError(f"{cell} holds {noun(occupant.kind)} "
                       f"({occupant.describe()}), which Part.{part} does not "
                       f"write as it stands")
    return made
