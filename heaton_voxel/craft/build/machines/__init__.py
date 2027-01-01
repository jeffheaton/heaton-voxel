"""Machines: redstone built as checked rules.

A machine is a circuit of parts -- a lever, dust, a repeater, a lamp, a
hopper -- with the ports a player or another machine meets it by, the
nets its signal or its items must reach and the space it keeps clear. It
is written at rest, as one checked plan, and the game's own test server
runs it to the depth its rule states. This package holds the values, the
scenarios the game is asked, what it answered, and the rules.

The values a session names -- :class:`Part`, :class:`Circuit` with its
ports, nets, strokes (:class:`Stroke`) and flights (:class:`Flight`), the
tiles it declares
(:class:`Tiles`), the tracks it derives (:class:`Track`) and the kinds a
net carries (``NET_KINDS``), the rules
(:class:`LampSwitch`, :class:`HopperRun`, :class:`ItemSorter`,
:class:`RetractableBridge`, :class:`PistonDoor`, and the lighting and
clocks of the core set's first group,
:class:`ObserverTap`, :class:`NightLights`, :class:`SwitchedLights`,
:class:`RepeaterClock`, :class:`HopperClock` and :class:`DaylightClock`,
the doors and lock of its second group, :class:`HatchEntrance`,
:class:`HiddenDoor`, :class:`PistonDoor3` and :class:`CombinationLock`,
the smelter and farms of its third group, :class:`SmelterArray`,
:class:`CaneFarm` and :class:`GourdFarm`, and the flying machine and the
display of its fourth, :class:`FlyingMachine` and :class:`SevenSegment`,
and the rest of the doors of the later track's fifth group,
:class:`JebDoor`, :class:`VaultDoor`, :class:`PaintingDoor` and
:class:`BookKey`, and the memory and arithmetic of its sixth group,
:class:`TFlipFlop`, :class:`MemoryArray`, :class:`Ram` and
:class:`Calculator`, and the elevator, the 4x4 door and the bolt of its
seventh, :class:`PistonElevator`, :class:`PistonDoor4` and
:class:`PistonBolt`, and the music, the fireworks and the bamboo farm of
its eighth, :class:`NoteSequencer`, :class:`FireworkShow` and
:class:`BambooFarm`, and the item elevator and the harvester of its ninth,
:class:`DropperElevator` and :class:`PistonHarvester`, and the cart
station and the trading hall of its tenth, :class:`CartStation` and
:class:`TradingHall`, and the unload station, the storage hall and the
bomber of its eleventh, :class:`UnloadStation`, :class:`StorageHall` and
:class:`Bomber`, and the water stream and the bubble lift of its twelfth,
:class:`ItemStream` and :class:`BubbleLift`, and the water elevator and
the field the water harvests of its thirteenth, :class:`BubbleElevator`
and :class:`WaterHarvestField`, and the chicken cooker, the cramming pen
and the shear station of its fourteenth, :class:`ChickenCooker`,
:class:`CrammingPen` and :class:`ShearStation`, and the honey station and
the tree farm of its fifteenth, :class:`HoneyStation` and
:class:`TreeFarm`, and the spawner grinder and the mob tower of its
sixteenth, :class:`SpawnerGrinder` and :class:`MobTower`, and the iron farm
and the portal gold farm of its seventeenth, :class:`IronFarm` and
:class:`PortalGoldFarm`, and the arithmetic unit of its eighteenth,
:class:`Alu`)
and the proof levels -- are
exported from here; the rest is imported from its module:

* ``layout`` -- the layout text every verdict is pinned to, and its
  digest.
* ``parts`` and ``circuit`` -- the parts, named by what they do, and the
  circuit they make: its ports, nets and kept space, its digests, its
  schematics, and reading one that stands.
* ``casing`` -- the roles a casing plays, and whether a block fits one.
* ``stock`` -- the item ids the rules and rigs carry: the one hand-written
  machine file that names them.
* ``analog`` -- the comparator's arithmetic as a machine is built on it.
* ``catalog`` -- the plan's machines, and each rule's entry.
* ``rigs`` -- each part's rig and the twin built to fail beside it.
* ``scenario`` -- the scenarios the game is asked, the hash classes and
  what a verdict covers, and the verdict lookup.
* ``proven`` -- **generated** by ``tools/probe_machines.py``: what the game
  has run, and the properties it changes in play.
* ``proof`` -- what the game was asked of a layout, as a level.
* ``standing`` -- what a machine is held to before it is written and
  after: its play, its signals and its surroundings.
* ``mixin`` -- ``Builder.machine``, the writer, and ``MachineResult``.
* ``amenities`` -- the rules of the catalog's last category:
  ``LampSwitch``, ``NightLights``, ``SwitchedLights``.
* ``itemways`` -- item routes: ``HopperRun``, ``ItemSorter``,
  ``HopperClock``.
* ``pistons`` -- pistons: ``RetractableBridge``, ``PistonDoor``.
* ``sensors`` -- machines that answer a change in the world:
  ``ObserverTap``.
* ``timing`` -- clocks: ``RepeaterClock``, ``DaylightClock``.
* ``hatches`` -- the hatch entrance: ``HatchEntrance``.
* ``hidden`` -- the hidden door: ``HiddenDoor``.
* ``door3`` -- the 3x3 piston door: ``PistonDoor3``.
* ``locks`` -- machines that answer whether two settings agree:
  ``CombinationLock``.
* ``smelters`` -- machines that feed furnaces: ``SmelterArray``.
* ``canes`` -- the farms of a plant that grows up out of its own block:
  ``CaneFarm``.
* ``gourds`` -- the gourd farm: ``GourdFarm``.
* ``flying`` -- the machines that move themselves: ``FlyingMachine``.
* ``displays`` -- the machines that show a number: ``SevenSegment``.
* ``flush`` -- the flush 2x2 door: ``JebDoor``.
* ``staged`` -- the vault door, shut and opened in stages: ``VaultDoor``.
* ``gallery`` -- the painting door: ``PaintingDoor``.
* ``bookkey`` -- the door a lectern's page opens: ``BookKey``.
* ``flipflops`` -- the button that turns a light on and the next press
  off: ``TFlipFlop``, and the row of its units, ``toggle_row``.
* ``memory`` -- a row of one-bit cells, toggles or latches:
  ``MemoryArray``.
* ``ram`` -- four words of four bits, set by levers and a write button
  and shown on four lamps: ``Ram``.
* ``adders`` -- the machine that adds two numbers: ``Calculator``.
* ``lifts`` -- the machines that carry a rider between floors:
  ``PistonElevator``.
* ``door4`` -- the 4x4 piston door: ``PistonDoor4``.
* ``bolts`` -- the machines that send a cart down a track fast:
  ``PistonBolt``.
* ``sequence`` -- the spine two rules share: a floor lever and one line
  of repeaters whose stations change at the ticks its delays say.
* ``music`` -- a tune played by note blocks standing in the line:
  ``NoteSequencer``.
* ``fireworks`` -- a show of rockets fired up by dispensers standing in
  the line: ``FireworkShow``.
* ``bamboo`` -- the farm of a plant cut by a lever, a row of pistons at
  once: ``BambooFarm``.
* ``droppers`` -- a column of droppers that lifts items up into a chest:
  ``DropperElevator``.
* ``harvester`` -- a row of nether wart, every plant cut at once by one
  lever: ``PistonHarvester``.
* ``stations`` -- a line of rails whose cart a button sends to the other
  stop and home again: ``CartStation``.
* ``halls`` -- a row of villagers, each walled in behind its workstation
  with a window to trade through: ``TradingHall``.
* ``unload`` -- a cart station whose far stop empties its chest cart into
  a chest and sends it home when it is empty: ``UnloadStation``.
* ``storage`` -- that stop laid over an item sorter's lead, so the cart it
  empties is sorted into a chest a kind: ``StorageHall``.
* ``bomber`` -- a flying machine that carries one charge to a fuse and
  comes home without it: ``Bomber``.
* ``captured`` -- **generated** by ``tools/probe_machines.py --family
  captures``: the water the game made of each water rule's sources.
* ``streams`` -- rows of flowing water stepping down to a hopper and a
  chest, carrying what is dropped in: ``ItemStream``.
* ``bubbles`` -- a shaft of bubble columns over soul sand that carries
  what is thrown in up to a chest: ``BubbleLift``.
* ``shafts`` -- two shafts of bubble columns side by side that carry a
  body up one and down the other: ``BubbleElevator``.
* ``fields`` -- a bed of ripe crops the water eight dispensers lay at one
  lever's pull harvests into a chest: ``WaterHarvestField``.
* ``ecology`` -- what a machine asks of the lava and the mobs round it: the
  writer's box rule for a lava source, ``lava_faults``; the spawner a
  circuit needs where it stands, ``spawner_at``; the floors a villager may
  summon a golem onto, ``golem_floors``; and the monsters a farm's catches
  may hold and what a worked farm leaves about, ``MONSTERS`` and
  ``LEAVINGS``.
* ``cooker`` -- hens over a hopper, a dispenser throwing their eggs into a
  run of water, and lava over a slab that cooks what hatches once it has
  grown: ``ChickenCooker``.
* ``pens`` -- a cell of glass over a hopper into a chest, where the owner
  keeps cows and the game culls the 25th: ``CrammingPen``.
* ``shears`` -- a sheep on a block of turf, an observer watching it, and a
  dispenser of shears that shears the sheep each time it eats:
  ``ShearStation``.
* ``apiary`` -- a beehive a comparator reads, and a dispenser of shears
  that cuts its comb into a chest each time the bees have filled it:
  ``HoneyStation``.
* ``timber`` -- a birch whose grown trunk switches a bank of pistons that
  push it whole into a rack beside it: ``TreeFarm``.
* ``grinder`` -- a dungeon's spawner whose mobs a sweep of water drops to
  within a blow of death, at a slit the owner hits them through:
  ``SpawnerGrinder``.
* ``mobtower`` -- two dark platforms in the air that dispensers on a hopper
  clock flush into a drop that kills, over hoppers and a chest:
  ``MobTower``.
* ``ironfarm`` -- three villagers a zombie frightens into summoning iron
  golems onto water that carries them into lava over a chest's hoppers:
  ``IronFarm``.
* ``goldfarm`` -- a lit portal whose zombified piglins walk off its beam
  after a turtle egg and fall to their deaths over hoppers and a chest:
  ``PortalGoldFarm``.
* ``alu`` -- an arithmetic unit, two numbers on levers added, subtracted or
  combined bit by bit as four more levers say, the answer on lamps with a
  carry and a zero beside it, and no dust in it: ``Alu``.
* ``logic`` -- logic with no dust, and no rule in it: a reader of drawn
  levels into parts, ``deck``; the faults such a layout can hold,
  ``faults``; its slowest way, ``longest``; what a player sees from a
  stand, ``sight``; and how often each torch goes out, ``turnoffs``.

Where each design came from
---------------------------

+------------------------+----------------------------------------------------+
| rule                   | where it came from                                 |
+========================+====================================================+
| ``LampSwitch``         | a floor lever's 15 carried by dust, one repeater   |
|                        | restoring it past 15 cells, a redstone lamp lit    |
|                        | where the line ends (the game's                    |
|                        | ``RedstoneWireBlock``, ``RepeaterBlock``,          |
|                        | ``RedstoneLampBlock``); ours: the L layout and its |
|                        | casing course; fixture                             |
|                        | ``fixtures/machines/amenities.json``               |
+------------------------+----------------------------------------------------+
| ``HopperRun``          | hoppers carrying what is put in the first, one     |
|                        | item each 8 game ticks                             |
|                        | (``HopperBlockEntity.MOVE_ITEM_SPEED``), into a    |
|                        | chest (the game's ``HopperBlock``,                 |
|                        | ``HopperBlockEntity``); ours: the L and its casing |
|                        | course; fixture                                    |
|                        | ``fixtures/machines/itemways.json``                |
+------------------------+----------------------------------------------------+
| ``RetractableBridge``  | a sticky piston lifting one block into a walkway   |
|                        | and pulling it back (the game's                    |
|                        | ``PistonBaseBlock``, ``PistonStructureResolver``,  |
|                        | ``PistonMovingBlockEntity``); ours: the dot feed   |
|                        | beside the piston and the uneven banks; fixture    |
|                        | ``fixtures/machines/pistons.json``                 |
+------------------------+----------------------------------------------------+
| ``ItemSorter``         | a line of filter slices under a stream of hoppers, |
|                        | each sorting one kind into its chest and passing   |
|                        | the rest on to an overflow chest. The slice -- a   |
|                        | filter hopper read by a comparator, two dust on    |
|                        | blocks and a third a step down, a repeater back    |
|                        | under them into the block that holds a torch, the  |
|                        | torch under the block beside the lower hopper --   |
|                        | is the long-standing community item sorter         |
|                        | (Minecraft Wiki, "Tutorial: Hopper", item sorter), |
|                        | recalled by the design's review as the standard    |
|                        | tileable slice cell for cell. Nothing was          |
|                        | downloaded or copied for it: it was rebuilt from   |
|                        | the game's own rules (``HopperBlockEntity``,       |
|                        | ``ComparatorBlock``, ``RedstoneTorchBlock``,       |
|                        | ``HopperBlock``) and is run by the harness; ours:  |
|                        | the lead hopper, the gate hopper kept loaded, the  |
|                        | chest beside the gate, the plinth and the filter's |
|                        | count, derived from ``analog.items_for`` and never |
|                        | a literal. Whether a re-derived standard           |
|                        | arrangement meets the rule against copied grids is |
|                        | the owner's to say; fixture                        |
|                        | ``fixtures/machines/sorters.json``                 |
+------------------------+----------------------------------------------------+
| ``PistonDoor``         | two stacked pairs of sticky pistons, one pair each |
|                        | side of a doorway two wide and two high, the upper |
|                        | piston of each pair under a lintel line of powered |
|                        | dust and the lower one powered by                  |
|                        | quasi-connectivity alone (the game's               |
|                        | ``PistonBaseBlock.getNeighborSignal``); the        |
|                        | stacked sticky pair with a quasi-powered lower     |
|                        | piston is the common 2x2 door feed (Minecraft      |
|                        | Wiki, "Tutorial: Piston uses", piston doors);      |
|                        | ours: the layout, the top line and the single post |
|                        | the lever hangs on; fixture                        |
|                        | ``fixtures/machines/doors.json``                   |
+------------------------+----------------------------------------------------+
| ``ObserverTap``        | a floor lever in the cell an observer watches and  |
|                        | a redstone lamp behind it, lit by the observer's   |
|                        | 2-tick pulse (the game's ``ObserverBlock``,        |
|                        | ``LeverBlock``, ``RedstoneLampBlock``); a slice,   |
|                        | the observer's own rig; ours: the three layouts,   |
|                        | watching north, up and down; fixture               |
|                        | ``fixtures/machines/sensors.json``                 |
+------------------------+----------------------------------------------------+
| ``NightLights``        | redstone lamps under and beside an inverted        |
|                        | daylight detector, lit while the sky is darker     |
|                        | than full day (the game's                          |
|                        | ``DaylightDetectorBlock``,                         |
|                        | ``RedstoneLampBlock``); the lamp by an inverted    |
|                        | sensor is the commonest night light there is,      |
|                        | re-expressed from those two classes; ours: the     |
|                        | one- and five-lamp layouts; fixture                |
|                        | ``fixtures/machines/lights.json``                  |
+------------------------+----------------------------------------------------+
| ``SwitchedLights``     | a wall lever powering its block, a wall torch on   |
|                        | the far side and a second torch over it carrying   |
|                        | the level up the wall, dust on the ceiling and a   |
|                        | lamp under each dust (the game's ``LeverBlock``,   |
|                        | ``RedstoneWallTorchBlock``,                        |
|                        | ``RedstoneTorchBlock``, ``RedstoneWireBlock``,     |
|                        | ``RedstoneLampBlock``); the two-torch tower is the |
|                        | standard way up a wall, re-expressed from them; no |
|                        | observer, whose output is a pulse and never a      |
|                        | level; ours: the ceiling layout; fixture           |
|                        | ``fixtures/machines/lights.json``                  |
+------------------------+----------------------------------------------------+
| ``RepeaterClock``      | a torch on a block, two repeaters and a ring of    |
|                        | dust back into that block, the torch's signal      |
|                        | going round and putting it out (the game's         |
|                        | ``RedstoneTorchBlock``, ``RepeaterBlock``); the    |
|                        | torch-and-repeater loop is a standard clock,       |
|                        | re-expressed from them; ours: the hold, a second   |
|                        | torch the enable lever puts out; fixture           |
|                        | ``fixtures/machines/clocks.json``                  |
+------------------------+----------------------------------------------------+
| ``HopperClock``        | two hoppers passing items back and forth, each     |
|                        | read by a subtract comparator whose side input is  |
|                        | its own hopper's lock line, the line the other     |
|                        | comparator drives, so the two comparators are the  |
|                        | latch (the game's ``HopperBlockEntity``,           |
|                        | ``HopperBlock``, ``ComparatorBlock``); the         |
|                        | well-known hopper clock keeps its direction in a   |
|                        | redstone block between two sticky pistons, which   |
|                        | cannot be written at rest, so this latch and its   |
|                        | hold are ours; fixture                             |
|                        | ``fixtures/machines/clocks.json``                  |
+------------------------+----------------------------------------------------+
| ``DaylightClock``      | an inverted daylight detector, a repeater reading  |
|                        | it and an observer watching the repeater, which    |
|                        | turns once at dusk and once at dawn, so the lamp   |
|                        | behind the observer blinks at each (the game's     |
|                        | ``DaylightDetectorBlock``, ``RepeaterBlock``,      |
|                        | ``ObserverBlock``); ours; fixture                  |
|                        | ``fixtures/machines/clocks.json``                  |
+------------------------+----------------------------------------------------+
| ``HatchEntrance``      | a trapdoor in a floor over a ladder shaft, shut at |
|                        | rest, and a floor lever beside it powering the     |
|                        | block it stands on, which powers the trapdoor      |
|                        | beside it, or at width 2 two dust on the rim each  |
|                        | powering the rim block under it (the game's        |
|                        | ``TrapDoorBlock``, ``LeverBlock``); a lever beside |
|                        | a hatch is as old as the trapdoor, re-expressed    |
|                        | from those two classes; ours: the layout, the      |
|                        | shaft and its rims, and the dust along the rim of  |
|                        | a hatch two wide; fixture                          |
|                        | ``fixtures/machines/entrances.json``               |
+------------------------+----------------------------------------------------+
| ``HiddenDoor``         | a wall face one block thick with an opening one    |
|                        | wide and two high, and directly behind the face    |
|                        | two stacked sticky pistons pushing two leaves      |
|                        | sideways across the back of the opening, the lever |
|                        | hung on the face block before the upper piston     |
|                        | powering it through that block and the lower one   |
|                        | by quasi-connectivity (the game's                  |
|                        | ``PistonBaseBlock``,                               |
|                        | ``PistonBaseBlock.getNeighborSignal``); the        |
|                        | stacked sticky pair with a quasi-powered lower     |
|                        | piston is the common door feed, the 2x2 door's,    |
|                        | half of it turned behind a face; ours: the face,   |
|                        | the recess and the lever through the face; fixture |
|                        | ``fixtures/machines/entrances.json``               |
+------------------------+----------------------------------------------------+
| ``PistonDoor3``        | a doorway three wide and three high, seven of its  |
|                        | eight edge cells each filled by one sticky piston  |
|                        | from the frame, and the west middle cell and the   |
|                        | center by a double piston extender in the middle   |
|                        | row, a back sticky piston pushing a front one, a   |
|                        | honey block, which stands in the west middle cell  |
|                        | once the door is shut, and the center leaf, the    |
|                        | honey dragging the leaf home and four obsidian     |
|                        | beside its cells, which it cannot drag; an         |
|                        | observer watching the back piston pulses the front |
|                        | one out and back to fetch them (the game's         |
|                        | ``PistonBaseBlock``, ``PistonStructureResolver``,  |
|                        | ``HoneyBlock``, ``ObserverBlock``); the double     |
|                        | extender and a sticky block carrying a second one  |
|                        | are standard piston-door technique (Minecraft      |
|                        | Wiki, "Tutorial: Piston uses"); ours: the layout,  |
|                        | the feed that depends on where the front piston    |
|                        | stands, the delays and the observer's pull;        |
|                        | fixture ``fixtures/machines/doors3.json``          |
+------------------------+----------------------------------------------------+
| ``CombinationLock``    | two item frames, a dial and a key, each read by a  |
|                        | comparator through the block it hangs on (the      |
|                        | game's ``ItemFrame.getAnalogOutput``,              |
|                        | ``ComparatorBlock.getInputSignal``), and two       |
|                        | comparators in subtract mode facing one block from |
|                        | either side, each fed the other frame's signal at  |
|                        | its side                                           |
|                        | (``ComparatorBlock.calculateOutputSignal``), so a  |
|                        | torch on that block lights the lamp over it only   |
|                        | where the two signals are equal; comparing two     |
|                        | analog signals with two cross-fed subtracting      |
|                        | comparators is standard, re-expressed from those   |
|                        | classes; ours: each signal relayed halfway round   |
|                        | the block by comparators, with no dust; fixture    |
|                        | ``fixtures/machines/locks.json``                   |
+------------------------+----------------------------------------------------+
| ``SmelterArray``       | a hopper on each face of a furnace -- over it      |
|                        | pushing down into what it smelts, behind it        |
|                        | pushing in its fuel, under it pulling what came    |
|                        | out -- the standard furnace arrangement any player |
|                        | would name (the game's                             |
|                        | ``AbstractFurnaceBlockEntity``,                    |
|                        | ``HopperBlockEntity``; Minecraft Wiki,             |
|                        | "Smelting"), rebuilt from the game's rules and run |
|                        | by the harness; ours: the shared collecting line   |
|                        | under the row, the chest at its end, the casing    |
|                        | under each fuel hopper and the tiling; fixture     |
|                        | ``fixtures/machines/smelters.json``                |
+------------------------+----------------------------------------------------+
| ``CaneFarm``           | an observer watching the third cell of each cane   |
|                        | over a piston, dust behind the observer feeding    |
|                        | the block beside the piston, the cane on mud       |
|                        | beside still water over hoppers that carry the     |
|                        | harvest to a chest: the standard sugar cane farm   |
|                        | (the game's ``SugarCaneBlock``, ``ObserverBlock``, |
|                        | ``PistonBaseBlock``, ``HopperBlockEntity``;        |
|                        | Minecraft Wiki, "Tutorials/Sugar cane farming"),   |
|                        | no grid consulted, grown from the parts' code by   |
|                        | runs; ours: the empty buffer column at each end of |
|                        | the row, the lamp over each column's water, the    |
|                        | levels and the tiling; fixture                     |
|                        | ``fixtures/machines/canes.json``                   |
+------------------------+----------------------------------------------------+
| ``GourdFarm``          | a stem on moist farmland with one side open to its |
|                        | fruit, an observer watching the stem and a piston  |
|                        | beyond the fruit cutting it: the standard pumpkin  |
|                        | and melon farm (the game's ``StemBlock``,          |
|                        | ``AttachedStemBlock``, ``ObserverBlock``,          |
|                        | ``PistonBaseBlock``; Minecraft Wiki,               |
|                        | "Tutorials/Pumpkin and melon farming"), grown from |
|                        | the parts' code by runs; ours: the push toward the |
|                        | stem, the hopper under the farmland, the wiring    |
|                        | that stops at the next unit, the lamp, the one     |
|                        | shell of glass the sky reaches the stem through,   |
|                        | and the tiling; fixture                            |
|                        | ``fixtures/machines/gourds.json``                  |
+------------------------+----------------------------------------------------+
| ``FlyingMachine``      | two halves, each two slime or two honey blocks in  |
|                        | line, a sticky piston beside one and an observer   |
|                        | behind that piston, each piston's face on the      |
|                        | other half's sticky block, so each observer that   |
|                        | lands pulses its piston, which pushes the lead     |
|                        | half and, its pulse shorter than a stroke, leaves  |
|                        | it, or reaches back and pulls the trailing half    |
|                        | up, until a push meets obsidian and fails whole:   |
|                        | the standard two-way engine of observers and       |
|                        | sticky pistons (the game's ``ObserverBlock``,      |
|                        | ``PistonBaseBlock``, ``PistonStructureResolver``,  |
|                        | ``SlimeBlock``, ``HoneyBlock``; Minecraft Wiki,    |
|                        | "Tutorial:Flying machines"), no grid of it         |
|                        | consulted or copied; ours: the flat eight-block    |
|                        | engine with each observer behind its own piston,   |
|                        | so no sticky block is ever powered, the obsidian   |
|                        | docks and a lever at each, the lamp the top        |
|                        | observer of an upright machine watches, and the    |
|                        | tiling; fixture ``fixtures/machines/flyers.json``  |
+------------------------+----------------------------------------------------+
| ``SevenSegment``       | a decoder of redstone torches, each a NOR of the   |
|                        | block it stands or hangs on (the game's            |
|                        | ``RedstoneTorchBlock``,                            |
|                        | ``RedstoneWallTorchBlock``,                        |
|                        | ``RedstoneWireBlock``, ``RedstoneLampBlock``,      |
|                        | ``LeverBlock``); a seven-segment decoder of        |
|                        | inverters, terms and outputs is textbook logic;    |
|                        | ours: the netlist of twenty torches, four          |
|                        | inverters, nine terms and seven outputs, checked   |
|                        | as boolean logic, and the layout, found by scratch |
|                        | search and routing tools of the build and          |
|                        | committed as a table; fixture                      |
|                        | ``fixtures/machines/displays.json``                |
+------------------------+----------------------------------------------------+
| ``JebDoor``            | four sticky pistons drawing a 2x2 door's leaves    |
|                        | into the floor and the ceiling of a passage two    |
|                        | high, flush in both poses, toggled by a copper     |
|                        | bulb read by a comparator, the game's one-block    |
|                        | toggle (the game's ``PistonBaseBlock``,            |
|                        | ``CopperBulbBlock``, ``ComparatorBlock``,          |
|                        | ``ButtonBlock``); the flush door that hides its    |
|                        | pistons is the community's "Jeb door"; ours: the   |
|                        | passage, the two buttons, the two dust stairs and  |
|                        | the delays; fixture                                |
|                        | ``fixtures/machines/jebs.json``                    |
+------------------------+----------------------------------------------------+
| ``VaultDoor``          | two layers of ``PistonDoor``'s stacked sticky      |
|                        | pairs in a wall three thick, one lever working     |
|                        | both through a cascade of repeaters, inner layer   |
|                        | first shutting and last opening (the game's        |
|                        | ``PistonBaseBlock``, ``PistonMovingBlockEntity``,  |
|                        | ``RepeaterBlock``); each layer is the common 2x2   |
|                        | door feed (Minecraft Wiki, "Tutorial: Piston       |
|                        | uses", piston doors), and a line fed through a     |
|                        | short delay and a long one, ORed by dust, is the   |
|                        | standard way to give a signal edges of two         |
|                        | lengths; ours: the layout, the node, the delays    |
|                        | and the stage order; fixture                       |
|                        | ``fixtures/machines/vaults.json``                  |
+------------------------+----------------------------------------------------+
| ``PaintingDoor``       | a doorway with a painting hung across it on each   |
|                        | face, which a walker passes through (the game's    |
|                        | ``HangingEntity``, ``Painting``,                   |
|                        | ``BlockAttachedEntity``); a painting over a        |
|                        | doorway is community knowledge, usually hung on    |
|                        | wall signs, re-expressed here on dead coral wall   |
|                        | fans, which the generated facts give a sign's      |
|                        | solidity and empty collision; ours: the layout,    |
|                        | the fans and the paintings' variants; fixture      |
|                        | ``fixtures/machines/paintings.json``               |
+------------------------+----------------------------------------------------+
| ``BookKey``            | the comparator core of ``CombinationLock`` with a  |
|                        | lectern standing where each frame hung, its        |
|                        | difference shutting ``HiddenDoor``'s door at every |
|                        | page but the key's (the game's                     |
|                        | ``LecternBlockEntity``,                            |
|                        | ``LecternBlock.getAnalogOutputSignal``,            |
|                        | ``ComparatorBlock.getInputSignal``); the core is   |
|                        | the lock's and the door the hidden door's; ours:   |
|                        | the feed between them, a repeater restoring the    |
|                        | lock's level to 15 and a run of dust to the block  |
|                        | beside the high piston; fixture                    |
|                        | ``fixtures/machines/bookkeys.json``                |
+------------------------+----------------------------------------------------+
| ``TFlipFlop``          | the game's one-block toggle, a copper bulb read    |
|                        | by a comparator: the bulb flips its light on a     |
|                        | rising signal and a comparator reads 15 of a lit   |
|                        | one (the game's ``CopperBulbBlock``,               |
|                        | ``ButtonBlock``, ``ComparatorBlock``,              |
|                        | ``RedstoneLampBlock``), described on the           |
|                        | Minecraft Wiki's copper bulb page; ours: the       |
|                        | layout, the bulb-alone sample and the toggle row   |
|                        | it is one unit of; fixture                         |
|                        | ``fixtures/machines/flipflops.json``               |
+------------------------+----------------------------------------------------+
| ``MemoryArray``        | a row of one-bit cells, each the copper-bulb       |
|                        | toggle or a ring of repeaters held by its own      |
|                        | signal, which a subtracting comparator lets go     |
|                        | (the game's ``RepeaterBlock``,                     |
|                        | ``ComparatorBlock``, ``ButtonBlock``,              |
|                        | ``CopperBulbBlock``), described on the Minecraft   |
|                        | Wiki's repeater, comparator and copper bulb pages  |
|                        | and its memory-circuit tutorial; ours: the latch's |
|                        | layout and the row of either kind; fixture         |
|                        | ``fixtures/machines/memories.json``                |
+------------------------+----------------------------------------------------+
| ``Ram``                | a repeater locked by a diode facing into its side  |
|                        | holds what it last read, and a redstone torch      |
|                        | inverts the block it is attached to, so it is a    |
|                        | NOR of what powers that block (the game's          |
|                        | ``RepeaterBlock``, ``RedstoneTorchBlock``),        |
|                        | described on the Minecraft Wiki's repeater page    |
|                        | and its memory-circuit tutorials; ours: the        |
|                        | layout, drawn whole from the game's facts, and its |
|                        | address decoding and write gating; fixture         |
|                        | ``fixtures/machines/rams.json``                    |
+------------------------+----------------------------------------------------+
| ``Calculator``         | a ripple-carry adder of subtracting comparators:   |
|                        | one in subtract mode is "rear and not side" where  |
|                        | the side is no weaker, and two facing one block an |
|                        | exclusive or (the game's ``ComparatorBlock``,      |
|                        | ``RepeaterBlock``, ``LeverBlock``), described on   |
|                        | the Minecraft Wiki's comparator page and its       |
|                        | logic-circuit tutorials; ours: the slice, laid     |
|                        | four times, drawn from the game's facts; fixture   |
|                        | ``fixtures/machines/adders.json``                  |
+------------------------+----------------------------------------------------+
| ``PistonElevator``     | an upright slime flying engine with a deck stuck   |
|                        | to its lowest slime, flown between two obsidian    |
|                        | docks; a moving block carries what stands on it    |
|                        | (the game's ``PistonBaseBlock``,                   |
|                        | ``PistonStructureResolver``,                       |
|                        | ``PistonMovingBlockEntity``, ``ObserverBlock``,    |
|                        | ``ButtonBlock``); ours: the engine                 |
|                        | (``FlyingMachine``'s), the deck, the dock          |
|                        | triggers, the observer wires, the buttons and the  |
|                        | plugs; fixture ``fixtures/machines/lifts.json``    |
+------------------------+----------------------------------------------------+
| ``PistonDoor4``        | a doorway four wide and four high: eight side      |
|                        | sticky pistons filling its west and east columns,  |
|                        | and four double extenders, two from above and two  |
|                        | from below, each carrying a leaf on a honey or a   |
|                        | slime carrier between obsidian anchors it cannot   |
|                        | drag, an observer watching each back piston        |
|                        | pulsing its front one out and back to fetch them;  |
|                        | obsidian before and behind each carrier, since     |
|                        | honey and slime drag any other block (the game's   |
|                        | ``PistonBaseBlock``, ``PistonStructureResolver``,  |
|                        | ``HoneyBlock``, ``SlimeBlock``, ``ObserverBlock``, |
|                        | ``RedstoneWireBlock``); ours: ``PistonDoor3``'s    |
|                        | extender four times over, the power map, the       |
|                        | threshold and face, the delays and the one lever's |
|                        | wiring; fixture ``fixtures/machines/doors4.json``  |
+------------------------+----------------------------------------------------+
| ``PistonBolt``         | a diagonal staircase of plain pistons pushing a    |
|                        | chest minecart a block a tick, an observer over    |
|                        | the first arm firing the east pushers between the  |
|                        | lever's own; a moving block carries what it meets  |
|                        | by its own progress, and a cart's own speed is     |
|                        | clamped to 0.4 a tick (the game's                  |
|                        | ``PistonMovingBlockEntity``, ``ObserverBlock``,    |
|                        | ``OldMinecartBehavior``, ``AbstractMinecart``);    |
|                        | ours: the staircase, its two wires, its feeds and  |
|                        | its timing; fixture                                |
|                        | ``fixtures/machines/bolts.json``                   |
+------------------------+----------------------------------------------------+
| ``NoteSequencer``      | note blocks along a repeater line, the common      |
|                        | practice of anyone who has played a tune in the    |
|                        | game, each note block a block of the line, so the  |
|                        | repeater before it powers it and the one after it  |
|                        | reads it (the game's ``NoteBlock``,                |
|                        | ``RepeaterBlock``, ``LeverBlock``); ours: the      |
|                        | spine, the stations beside the line, the clear     |
|                        | cell over each and the sample tune; fixture        |
|                        | ``fixtures/machines/notes.json``                   |
+------------------------+----------------------------------------------------+
| ``FireworkShow``       | the same spine with a dispenser firing up where a  |
|                        | note block would stand, each holding one stack of  |
|                        | rockets whose fireworks component says the burst   |
|                        | (the game's ``DispenserBlock``,                    |
|                        | ``FireworkRocketEntity``, ``RepeaterBlock``,       |
|                        | ``LeverBlock``); ours: the stations, the three     |
|                        | clear cells over each and the sample show; fixture |
|                        | ``fixtures/machines/shows.json``                   |
+------------------------+----------------------------------------------------+
| ``BambooFarm``         | a row of plain pistons over a row of bamboo        |
|                        | stalks capped two high by glass, so one piece a    |
|                        | column grows, every arm fired at once by one floor |
|                        | lever's dust line lying on glass and popping its   |
|                        | piece into a drop shaft over hoppers (the game's   |
|                        | ``BambooStalkBlock``, ``PistonBaseBlock``,         |
|                        | ``RedstoneWireBlock``, ``HopperBlockEntity``); a   |
|                        | row of pistons over a row of plants over hoppers   |
|                        | is the common shape of a player's crop farm; ours: |
|                        | the cap, the glass bed beside every quasi cell,    |
|                        | the serpentine hopper line and the seven-unit      |
|                        | limit; fixture ``fixtures/machines/bamboos.json``  |
+------------------------+----------------------------------------------------+
| ``DropperElevator``    | a column of droppers clocked to pass items up,     |
|                        | each dropper firing at its tap's rising edge, is   |
|                        | common knowledge of the game (the Minecraft Wiki's |
|                        | "Tutorials/Item transportation" describes one in   |
|                        | words; the game's ``DropperBlock``,                |
|                        | ``DispenserBlock``, ``DiodeBlock``,                |
|                        | ``RedstoneTorchBlock``); ours: the taps, the       |
|                        | three-phase feed climbing round the column 8 ticks |
|                        | a level from a held ``RepeaterClock((1, 1))``, the |
|                        | return run kept from every dropper, and the        |
|                        | refusals that hold it so; fixture                  |
|                        | ``fixtures/machines/droppers.json``                |
+------------------------+----------------------------------------------------+
| ``PistonHarvester``    | a piston sweeping a crop into hoppers is common    |
|                        | knowledge of the game (the Minecraft Wiki's        |
|                        | "Tutorials/Crop farming" describes one in words;   |
|                        | the game's ``NetherWartBlock``,                    |
|                        | ``PistonBaseBlock``, ``RedstoneWireBlock``,        |
|                        | ``HopperBlockEntity``); ours: nether wart on soul  |
|                        | sand under a glowstone roof, ``BambooFarm``'s      |
|                        | glass-bed feed, the gutter over one line of        |
|                        | hoppers, and the fourteen-plant limit; fixture     |
|                        | ``fixtures/machines/harvesters.json``              |
+------------------------+----------------------------------------------------+
| ``CartStation``        | a minecart sent between two stops along a line of  |
|                        | rails with a booster over a block of redstone, its |
|                        | stops powered rails a button beside them powers,   |
|                        | is common knowledge of the game (the game's        |
|                        | ``PoweredRailBlock``, ``BaseRailBlock``,           |
|                        | ``ButtonBlock``, ``OldMinecartBehavior``); ours:   |
|                        | the dead-end stops against a conductor, the one    |
|                        | booster a unit of five rails, the twelve-unit      |
|                        | limit and the boxes a resting cart is read in;     |
|                        | fixture ``fixtures/machines/stations.json``        |
+------------------------+----------------------------------------------------+
| ``TradingHall``        | villagers walled in a cell apiece behind their     |
|                        | workstations, traded with through the cell over    |
|                        | each, is a common player design (the game's        |
|                        | ``Villager``, ``AcquirePoi``, the ``PoiTypes`` of  |
|                        | each job site); ours: the stall of one cell with   |
|                        | its window, the glowstone at its back, the walls   |
|                        | between stalls and the samples run; fixture        |
|                        | ``fixtures/machines/halls.json``                   |
+------------------------+----------------------------------------------------+
| ``UnloadStation``      | a hopper under a rail read by a comparator is the  |
|                        | long-standing minecart unloader (Minecraft Wiki,   |
|                        | "Tutorial:Storage minecarts", unloading), which    |
|                        | holds its rail powered through a torch while the   |
|                        | hopper is empty (the game's ``HopperBlockEntity``, |
|                        | ``ComparatorBlock``, ``OldMinecartBehavior``), no  |
|                        | grid of it copied; ours: ``CartStation``'s line    |
|                        | whose far stop rests unpowered, the edge detector  |
|                        | under it that powers the stop for ten ticks when   |
|                        | the hopper empties, and the twelve-unit limit;     |
|                        | fixture ``fixtures/machines/unloads.json``         |
+------------------------+----------------------------------------------------+
| ``StorageHall``        | a storage hall fed by a cart unloaded into an item |
|                        | sorter is a common player design; ours: the stop   |
|                        | and detector of ``UnloadStation`` laid over the    |
|                        | lead of ``ItemSorter`` on a deck four over the     |
|                        | hall's floor, its fixed load at every number of    |
|                        | bays, and a frame a bay naming its kind; fixture   |
|                        | ``fixtures/machines/stores.json``                  |
+------------------------+----------------------------------------------------+
| ``Bomber``             | a flying machine that drops TNT is a long-standing |
|                        | design (Minecraft Wiki, "Tutorial:Flying           |
|                        | machines", TNT bombers), usually by a dispenser or |
|                        | a duplicator (the game's ``TntBlock``,             |
|                        | ``PrimedTnt``, ``ServerExplosion``), no grid of it |
|                        | consulted or copied; ours: ``FlyingMachine``'s     |
|                        | level slime engine carrying one TNT under its lead |
|                        | half's far slime, primed as it is set down beside  |
|                        | a powered obsidian fuse at the far dock, the       |
|                        | hollow box of obsidian the game runs it in, and    |
|                        | the tiling; fixture                                |
|                        | ``fixtures/machines/bombers.json``                 |
+------------------------+----------------------------------------------------+
| ``ItemStream``         | a channel of flowing water carrying items into a   |
|                        | hopper is the long-standing water stream           |
|                        | (Minecraft Wiki, item transportation tutorials),   |
|                        | its rules the game's own (``FlowingFluid``,        |
|                        | ``ItemEntity``, ``HopperBlockEntity``), no grid of |
|                        | it copied; ours: the rows of seven flows stepping  |
|                        | down a block each, the one-cell fall under every   |
|                        | row, the source under a glass lid, the cheeks, the |
|                        | bed's rows and the sixteen-unit limit, its water   |
|                        | the game's own from the family ``captures``;       |
|                        | fixture ``fixtures/machines/streams.json``         |
+------------------------+----------------------------------------------------+
| ``BubbleLift``         | a soul sand bubble elevator for items is common    |
|                        | knowledge of the game (Minecraft Wiki,             |
|                        | "Tutorials/Item transportation", in words; the     |
|                        | game's ``BubbleColumnBlock``, ``FlowingFluid``,    |
|                        | ``ItemEntity``, ``TrapDoorBlock``), no grid of it  |
|                        | consulted; ours: the iron trapdoor's sill a block  |
|                        | over the ground, the glass round the soul sand,    |
|                        | the ceiling over the head, the one flow that       |
|                        | carries what rises onto the hopper, the tiling and |
|                        | the limit of 48, its water the game's own from the |
|                        | family ``captures``; fixture                       |
|                        | ``fixtures/machines/bubbles.json``                 |
+------------------------+----------------------------------------------------+
| ``BubbleElevator``     | a pair of bubble columns, one over soul sand and   |
|                        | one over a magma block, is common knowledge of the |
|                        | game (its ``BubbleColumnBlock``, ``LivingEntity``, |
|                        | ``FlowingFluid``, ``LadderBlock``,                 |
|                        | ``MagmaBlock``), no grid of it consulted; ours:    |
|                        | the two ladders in each opening that keep the      |
|                        | water in, the wall between the shafts they hang    |
|                        | on, the glass thresholds, ceilings and landing,    |
|                        | and the tiling; fixture                            |
|                        | ``fixtures/machines/elevators.json``               |
+------------------------+----------------------------------------------------+
| ``WaterHarvestField``  | a field flooded from one edge so that the water    |
|                        | breaks every crop and carries the drops to a row   |
|                        | of hoppers is common knowledge of the game (its    |
|                        | ``DispenserBlock``, ``BucketItem``,                |
|                        | ``LiquidBlock``, ``FlowingFluid``,                 |
|                        | ``FarmlandBlock``, ``CropBlock``,                  |
|                        | ``HopperBlockEntity``), no grid of                 |
|                        | it consulted; ours: the eight dispensers on one    |
|                        | line of dust that lay the water and take it back,  |
|                        | the side walls two high, the two sources in the    |
|                        | side strips that keep the bed moist, and the step  |
|                        | in over the south wall; fixture                    |
|                        | ``fixtures/machines/fields.json``                  |
+------------------------+----------------------------------------------------+
| ``CrammingPen``        | the entity-cramming cow crusher is a standard      |
|                        | mechanism (Minecraft Wiki, "Tutorials/Cow          |
|                        | farming", the name alone; the game's               |
|                        | ``LivingEntity.pushEntities``, ``Entity.push``,    |
|                        | ``HopperBlockEntity.suckInItems``), no grid of it  |
|                        | consulted; ours: the cell one wide and two high of |
|                        | glass over the hopper and the chest, the cell over |
|                        | it kept clear, and the twin's hopper turned west;  |
|                        | fixture ``fixtures/machines/pens.json``            |
+------------------------+----------------------------------------------------+
| ``ChickenCooker``      | the egg-dispenser chicken cooker is a standard     |
|                        | mechanism players have built since 1.8 (Minecraft  |
|                        | Wiki, "Tutorials/Chicken farming", the name alone; |
|                        | the game's ``DispenserBlock``, ``ThrownEgg``,      |
|                        | ``Chicken``, ``LavaFluid``,                        |
|                        | ``HopperBlockEntity``), no grid of it consulted;   |
|                        | ours: the comparator ring that beats while the     |
|                        | dispenser holds an egg and locks the hen hopper,   |
|                        | the source and its one flow onto a slab under the  |
|                        | lava, diagonal to the water, and the hopper cart   |
|                        | under the slab; family ``captures`` for its flow;  |
|                        | fixture ``fixtures/machines/cookers.json``         |
+------------------------+----------------------------------------------------+
| ``ShearStation``       | the observer-and-dispenser shearer is a standard   |
|                        | mechanism (Minecraft Wiki, "Tutorials/Wool         |
|                        | farming", the name alone; the game's ``Sheep``,    |
|                        | ``EatBlockGoal``, ``ObserverBlock``,               |
|                        | ``ShearDispenseBehavior``,                         |
|                        | ``SpreadingSnowyBlock``), no grid of it consulted; |
|                        | ours: the turf ringed by seven grass blocks that a |
|                        | glowstone lights by night, the observer under the  |
|                        | dispenser, and the hopper cart under the turf;     |
|                        | fixture ``fixtures/machines/shears.json``          |
+------------------------+----------------------------------------------------+
| ``HoneyStation``       | a comparator on a beehive with a dispenser of      |
|                        | shears is a standard mechanism (the game's         |
|                        | ``ShearDispenseBehavior``, ``BeehiveBlock``,       |
|                        | ``BeehiveBlockEntity``, ``ComparatorBlock``,       |
|                        | ``RedstoneWireBlock``), no grid of it consulted;   |
|                        | ours: the line of five dusts whose last holds the  |
|                        | hive's level less four, so the dispenser fires at  |
|                        | level 5 and at none below, the hopper and the      |
|                        | chest under the hive, and the twin's line one dust |
|                        | too long; fixture                                  |
|                        | ``fixtures/machines/apiaries.json``                |
+------------------------+----------------------------------------------------+
| ``TreeFarm``           | a bank of pistons pushing a trunk aside is a       |
|                        | standard mechanism of the game's tree farms (the   |
|                        | game's ``SaplingBlock``, ``TreeGrower``,           |
|                        | ``TreeFeature``, ``PistonBaseBlock``,              |
|                        | ``RepeaterBlock``, ``ComparatorBlock``), no grid   |
|                        | of it consulted; ours: the grown trunk as the      |
|                        | switch between two repeaters, the six logs beside  |
|                        | it that a tree grows beside and sticky pistons     |
|                        | push, the pulse that brings the bank home over a   |
|                        | full rack, and the rack three trunks deep; fixture |
|                        | ``fixtures/machines/timbers.json``                 |
+------------------------+----------------------------------------------------+
| ``SpawnerGrinder``     | a water sweep over a dungeon's spawner into a      |
|                        | measured drop is a standard mechanism (Minecraft   |
|                        | Wiki, its mob farm pages, the name alone; the      |
|                        | game's ``BaseSpawner``, ``LivingEntity``,          |
|                        | ``FlowingFluid``, ``HopperBlockEntity``), no grid  |
|                        | of it consulted; ours: the trench that feeds a     |
|                        | hole one cell wide, the drop of 22 blocks onto the |
|                        | hopper, the slit over the chest, the post halfway  |
|                        | up the ladder and the alcove off it, its water the |
|                        | game's own from the family ``captures``; fixture   |
|                        | ``fixtures/machines/grinders.json``                |
+------------------------+----------------------------------------------------+
| ``MobTower``           | dark platforms flushed by dispensers on a timer    |
|                        | are a long-standing mob farm (Minecraft Wiki, its  |
|                        | mob farming tutorials, the name alone; the game's  |
|                        | ``NaturalSpawner``, ``Monster``,                   |
|                        | ``DispenserBlock``, ``FlowingFluid``), no grid of  |
|                        | it copied; ours: the lanes two wide and eight      |
|                        | long, ``HopperClock`` on the roof fired at both    |
|                        | its edges so that the platforms rest dry, the      |
|                        | repeater that keeps two edges from merging, and    |
|                        | the drop of 30 over the hoppers; fixture           |
|                        | ``fixtures/machines/towers.json``                  |
+------------------------+----------------------------------------------------+
| ``IronFarm``           | villagers a zombie frightens summoning golems onto |
|                        | a floor that takes them away is the mechanism of   |
|                        | every iron farm since 1.14 (Minecraft Wiki, its    |
|                        | iron golem farming tutorial, the name alone; the   |
|                        | game's ``VillagerPanicTrigger``, ``Villager``,     |
|                        | ``SpawnUtil``, ``IronGolem``), no grid of it       |
|                        | copied; ours: the one room of three beds under a   |
|                        | platform of four lanes, two of them over glass,    |
|                        | the slot, the lava held up on dead coral fans, the |
|                        | glass over every wall top so that no golem stands  |
|                        | on one, and its water the game's own from the      |
|                        | family ``captures``; fixture                       |
|                        | ``fixtures/machines/ironworks.json``               |
+------------------------+----------------------------------------------------+
| ``PortalGoldFarm``     | a big portal ticking out zombified piglins, a      |
|                        | turtle egg to draw them off it and a fall to kill  |
|                        | them are a standard mechanism (Minecraft Wiki, its |
|                        | gold farm pages, the name alone; the game's        |
|                        | ``NetherPortalBlock``, ``PortalShape``,            |
|                        | ``MoveToBlockGoal``, ``LivingEntity``), no grid of |
|                        | it copied; ours: the sheet of water under the      |
|                        | beam, the walls flush before and behind the        |
|                        | portal, the egg across the slot out of reach, the  |
|                        | fall of 24 blocks, and its water the game's own    |
|                        | from the family ``captures``; fixture              |
|                        | ``fixtures/machines/portals.json``                 |
+------------------------+----------------------------------------------------+
| ``Alu``                | a ripple adder by generate and kill, subtraction   |
|                        | by inverting one number and carrying in 1, and a   |
|                        | bitwise unit that gates the adder's own terms are  |
|                        | the standard mechanisms (the game's                |
|                        | ``ComparatorBlock``, ``RepeaterBlock``,            |
|                        | ``RedstoneTorchBlock``, ``LeverBlock``), no grid   |
|                        | copied; ours: no dust in it, the slice of nine     |
|                        | subtracting comparators on three levels, found by  |
|                        | a search over one slice, laid once a bit between a |
|                        | head and a tail; fixture                           |
|                        | ``fixtures/machines/alus.json``                    |
+------------------------+----------------------------------------------------+
"""

from . import catalog, logic  # noqa: F401
from .adders import Calculator  # noqa: F401
from .alu import Alu  # noqa: F401
from .amenities import LampSwitch, NightLights, SwitchedLights  # noqa: F401
from .apiary import HoneyStation  # noqa: F401
from .bamboo import BambooFarm  # noqa: F401
from .bolts import PistonBolt  # noqa: F401
from .bomber import Bomber  # noqa: F401
from .bookkey import BookKey  # noqa: F401
from .bubbles import BubbleLift  # noqa: F401
from .canes import CaneFarm  # noqa: F401
from .circuit import (HAND, LAYOUT_FORMAT, NET_KINDS, PORT_KINDS,  # noqa: F401
                      VOLUMES, Circuit, Flight, Found, Joined, Net, Port,
                      Stroke, Tiled, Tiles, Track, casing_class,
                      casing_members)
from .cooker import ChickenCooker  # noqa: F401
from .displays import SevenSegment  # noqa: F401
from .door3 import PistonDoor3  # noqa: F401
from .door4 import PistonDoor4  # noqa: F401
from .droppers import DropperElevator  # noqa: F401
from .fields import WaterHarvestField  # noqa: F401
from .fireworks import FireworkShow  # noqa: F401
from .flipflops import TFlipFlop  # noqa: F401
from .flush import JebDoor  # noqa: F401
from .flying import FlyingMachine  # noqa: F401
from .gallery import PaintingDoor  # noqa: F401
from .goldfarm import PortalGoldFarm  # noqa: F401
from .gourds import GourdFarm  # noqa: F401
from .grinder import SpawnerGrinder  # noqa: F401
from .halls import TradingHall  # noqa: F401
from .harvester import PistonHarvester  # noqa: F401
from .hatches import HatchEntrance  # noqa: F401
from .hidden import HiddenDoor  # noqa: F401
from .ironfarm import IronFarm  # noqa: F401
from .itemways import HopperClock, HopperRun, ItemSorter  # noqa: F401
from .lifts import PistonElevator  # noqa: F401
from .locks import CombinationLock  # noqa: F401
from .memory import MemoryArray  # noqa: F401
from .mobtower import MobTower  # noqa: F401
from .music import NoteSequencer  # noqa: F401
from .parts import PART_KINDS, Part  # noqa: F401
from .pens import CrammingPen  # noqa: F401
from .pistons import PistonDoor, RetractableBridge  # noqa: F401
from .proof import PROOF_LEVELS, Proof, proof_of  # noqa: F401
from .ram import Ram  # noqa: F401
from .sensors import ObserverTap  # noqa: F401
from .shafts import BubbleElevator  # noqa: F401
from .shears import ShearStation  # noqa: F401
from .smelters import SmelterArray  # noqa: F401
from .staged import VaultDoor  # noqa: F401
from .stations import CartStation  # noqa: F401
from .standing import played  # noqa: F401
from .storage import StorageHall  # noqa: F401
from .streams import ItemStream  # noqa: F401
from .timber import TreeFarm  # noqa: F401
from .timing import DaylightClock, RepeaterClock  # noqa: F401
from .unload import UnloadStation  # noqa: F401

__all__ = ["Alu", "BambooFarm", "Bomber", "BookKey", "BubbleElevator",
           "BubbleLift", "Calculator",
           "CaneFarm",
           "CartStation", "ChickenCooker", "Circuit",
           "CombinationLock", "CrammingPen",
           "DaylightClock", "DropperElevator", "FireworkShow", "Flight",
           "FlyingMachine",
           "Found", "GourdFarm",
           "HAND", "HatchEntrance", "HiddenDoor", "HoneyStation",
           "HopperClock", "HopperRun",
           "IronFarm",
           "ItemSorter", "ItemStream", "JebDoor", "Joined", "LAYOUT_FORMAT",
           "LampSwitch",
           "MemoryArray", "MobTower",
           "NET_KINDS", "Net", "NightLights", "NoteSequencer", "ObserverTap",
           "PART_KINDS",
           "PORT_KINDS", "PROOF_LEVELS", "PaintingDoor", "Part", "PistonBolt",
           "PistonDoor", "PistonDoor3", "PistonDoor4", "PistonElevator",
           "PistonHarvester",
           "Port", "PortalGoldFarm", "Proof", "Ram", "RepeaterClock",
           "RetractableBridge", "SevenSegment", "ShearStation",
           "SmelterArray", "SpawnerGrinder",
           "StorageHall", "Stroke",
           "SwitchedLights", "TFlipFlop", "Tiled", "Tiles", "Track",
           "TradingHall", "TreeFarm", "UnloadStation",
           "VOLUMES",
           "VaultDoor", "WaterHarvestField",
           "casing_class", "casing_members", "catalog", "logic", "played",
           "proof_of"]
