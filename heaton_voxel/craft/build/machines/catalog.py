"""The catalog: every machine asked for, and the rules that answer it.

Data, and nothing a family module defines: importing this imports no rule.
It imports :mod:`.stock`'s item names, the kinds the sorter's samples sort,
since a machine file spells no item id itself; ``stock`` is data too, names
no rule and imports nothing.

:data:`CATALOG` is the plan's catalog of requested machines, transcribed row
for row -- the fifty requests in six :data:`CATEGORIES`, each with the rule
expressions that answer it, the phases that build them, the depth the game
is to run them to and the plan's status -- so that a session can ask what
was requested and how far it is meant to go (:func:`row`, :func:`rows`).
A rule expression is the plan's own: a class name, with its arguments
where a row asks for one of several (``PistonDoor(3,3)``,
``HiddenDoor("bookshelf")``, ``TreeFarm(tnt)``). :data:`DEPTHS` says what a
depth letter means; ``"(tiled)"`` is run at counts 1 to 3.

:data:`RULES` is the registry of rules written so far -- the one place a
rule says which module holds it, which verdict fixture its family's runs go
to (``fixtures/machines/<family>.json``), and the sample instances the
probe builds and runs (``tools/probe_machines.py``): :func:`rule_class`
and :func:`samples` reach a rule's module only when asked. A slice -- a
rule that proves an axis rather than answering a request, ``LampSwitch``
for the signal and ``HopperRun`` for items -- names no request.
``RetractableBridge``, phase 3's rule, is the first entry that answers a
row: "retractable bridges", built at span 1 and widened in M2.
``ItemSorter`` answers "item sorter, overflow, chained", in a family of
its own, ``sorters``, at one, two and three kinds -- the plan's "(tiled)"
counts -- of :data:`.stock.SORTED_FIRST`, :data:`.stock.SORTED_SECOND` and
:data:`.stock.SORTED_THIRD`, in that order, on stone; and ``PistonDoor``
answers "piston door 2×2", at that one size, in a family of its own,
``doors``. Each new family leaves the fixtures of the families before it
as they are.

The core set's first group, lighting and clocks, adds six entries in three
families, every sample on stone but the night lights', which have no
casing. ``ObserverTap`` is a slice, family ``sensors``, answering no
request: the observer's own rig, watching north, up and down, a lever in
the cell it watches and a lamp behind it, so the catalog's ``--family``
path runs it. Family ``lights`` holds ``NightLights``, which answers
"automatic lighting" at one and five lamps under and beside an inverted
daylight detector, with no port, the sky its stimulus; and ``SwitchedLights``,
which answers "concealed lighting with observers" at four lamps in a
ceiling fed through blocks and two torches from a lever on a wall -- with
no observer in it, since an observer gives a pulse and never a level: the
row's observers are ``ObserverTap``'s and ``DaylightClock``'s. Family
``clocks`` holds ``RepeaterClock``, which answers "repeater-loop clock" at
delays (1, 1) and (4, 4); ``HopperClock``, in the sorter's module, which
answers "hopper clock" at one and five of :data:`.stock.COUNTER`, the item
its default names; and ``DaylightClock``, which answers "daylight clock,
dusk and dawn" with one lamp blinking at both, run as it stands by day and
as it stands at night. Both lever clocks are written held by their enable
lever; the daylight clock has no enable, the day holds it. Any other size,
delay, count or casing is ``static`` until a run records it.

The core set's second group, doors and lock, adds four entries in three
families of its own, every sample cased in stone. ``HatchEntrance``, in
the module ``hatches`` and the family ``entrances``, answers "trapdoor and
lever", whose row names it: a trapdoor in a floor over a ladder shaft, shut
at rest and opened by a floor lever beside it, at width 1 in iron and in
oak and at width 2 in iron. It is the one rule of the group the static
checks judge, its net the lever to every trapdoor; a wooden trapdoor opened
by hand is not game-run, since no bench step but a lever's turns one. Any
other width, trapdoor or casing is ``static`` until a run records it.

``HiddenDoor``, in the module ``hidden`` and the same family, answers
"bookshelf door" by the row's ``HiddenDoor("bookshelf")``, at one size --
an opening one wide and two high in a wall face, shut from behind by two
stacked sticky pistons -- with face and leaves of bookshelf on stone. It is
written only at ``run``: the static checks leave its net unjudged, since
either piston may travel as the circuit settles, so ``proof="static"``
refuses it.
The same row's ``BookKey``, in the module ``bookkey`` and the family
``bookkeys``, answers it for its book half: HiddenDoor's door, shut by
:class:`~.locks.CombinationLock`'s comparator core with a lectern standing
where each frame hung, so it stands open only while the room's lectern is
at the key page. Its one sample is the door at its defaults, a book of 15
pages and key page 7, bookshelf face and leaves on stone; its cases are
the lamp's truth table at seventeen (page, key) pairs, the lamp's twin and
that door at rest. No bench step turns a page, so the door is written only
at ``run`` and only at its key page, and that it shuts at any other page
rests on the static model's settle of it at every page, the lamp table,
HiddenDoor's own verdicts and the owner's hand test.

``PistonDoor3``, in the module ``door3`` and the family ``doors3``, answers
"piston door 3×3", whose row writes it ``PistonDoor(3,3)``: its layout
shares nothing with ``PistonDoor``'s 2x2, so it is a class of its own, and
:data:`ANSWERS` records it as that row's ``PistonDoor(3,3)``, which
``PistonDoor(3, 3, ...)`` refuses naming it. It is built at that one size,
casing stone and leaves of smooth stone, a honey block one of the nine
doorway cells, open at rest. It is written only at ``run``: the static
checks leave its net unjudged, since another piston of the door's may
travel as the circuit settles and its front piston's second feed is an
observer's pulse, so ``proof="static"`` refuses it; and it declares no
stroke, the scenario's ``Expect`` lines its proof.

``CombinationLock``, in the family ``locks``, on stone, is one tumbler: a
dial frame and a key frame, each read by a comparator, compared by two
cross-fed subtracting comparators, and a lamp lit where the two stand at
the same turn. It answers "combination locks", whose row names it, and
"item-frame keys", whose row names ``FrameLock``: its key is an item frame,
so :data:`ANSWERS` records it as that row's ``FrameLock``, and no
``FrameLock`` of its own is built. The lock row's ``BookKey`` is the book
key above, a lectern for a dial, which the row names, so :data:`ANSWERS`
gains nothing for it. No bench step turns a frame, so the lock is
proven as a truth table of written layouts -- its ``cases()`` are
seventeen (dial, key) pairs, the three equal at 0, 3 and 7 and the
fourteen adjacent both ways, and the twin -- and its two frame readers are
unjudged by the static model, so it is written only at ``run``; a pair
outside the seventeen is ``static``.

The core set's third group, the smelter and the farms, adds three entries
in three families of its own, ``smelters``, ``canes`` and ``gourds``, each
a module of the same name, every sample cased in stone, each at depth
``"F (tiled)"``: the first rules built as tilings of one unit, run at
counts 1, 2 and 3 (:attr:`UNITS` of each), whose proof at any other count
is ``tiled`` (``proof.proof_of``'s tiled path). At the writer's default
proof each is written only at ``run`` or ``tiled``, since nothing else of
it has run and no casing class opens for any of them. The two farms are
refused at ``proof="static"`` as well: they declare no net, the static
checks leaving an observer's pulse unjudged, so nothing says what reaches
what. The smelter is written there, its unjudged route from a furnace to
the chest named in the result. ``SmelterArray`` answers "auto-smelters",
which names it, at 1, 2 and 3 furnaces in a row, each fed at its own two
hoppers and emptied into one line of hoppers to a chest, unit ``k`` of
its scenario smelting the ``k mod 3``-th recipe of :data:`.stock.SMELTS`
whatever ore the value names, so the three counts together smelt all
three.
``CaneFarm`` answers "sugar cane, bamboo", which names it, for sugar cane
alone, at 1, 2 and 3 columns, its scenarios ``harvest`` at each count and
``staggered`` at 2 and 3, the cane grown by the bench's growth step;
``CaneFarm`` builds no bamboo -- the row's "bamboo" is left to a rule of
its own, ``BambooFarm``, which the later track's group 8 adds below.
``GourdFarm``
answers "melon, pumpkin", which names it, for a pumpkin and for a melon
each at 1, 2 and 3 units, the fruit grown by the same step until the stem
has fruited; the row's
depth is the plan's "F" and the entry's ``"F (tiled)"``, since the farm is
built tiled and the row's text stays the plan's. Its pumpkin verdicts show
the chest holding exactly one pumpkin a fruit; its melon verdicts show
each fruit grown and cut, every hopper empty at the end and no item left
within a cell of the farm, and not how many slices the chest holds, since
a melon drops 3 to 7 and no step reads a count on its way up in copies
that fruit at their own ticks. The twin of each is its count of one alone
(the gourd farm's a pumpkin's): a twin declares no tiles.

``ItemSorter`` declares its tiles too, its kinds their item class, so its
three samples are the counts 1, 2 and 3 of one tiling: a sorter of four or
more kinds is ``tiled`` and one of other kinds stacking to 64 at a count
that ran ``equivalent``, once its family's run records the tiling.

The core set's fourth group, the flying machine and the display, adds two
entries in two families of their own. ``FlyingMachine``, in the module
``flying`` and the family ``flyers``, answers "slime and honey flying
machines", which names it: an engine of eight blocks -- two observers, two
sticky pistons and four slime or four honey -- that flies between two
docks of obsidian, the lever at each dock sending it to the other. Its
samples are every heading, ``level``, ``up`` and ``down``, by both sticky
blocks, by distances 1, 2 and 3, eighteen layouts; its twin is the level
slime machine at distance 3 alone, its lead piston plain. It is built as a
tiling of one block of corridor, so its entry's depth is ``"F (tiled)"``
where the row keeps the plan's "F", and a flight of any other distance is
``tiled`` at an interior site. It declares no net, an observer's pulse
being play, so it is written only at ``run`` or ``tiled``, and it is
destructive: written only with ``allow_destruction=True``, from a
worksite's builder. It is honest about three things. The top lever of an
upright machine hangs ``distance + 6`` up with nothing to stand on: its
port is not walked to, the writer's walk leaves it out and its result says
so, and resting high that lever is the launch lever, reached from the air
or the owner's own way up. Its corridor is kept empty: a movable block
left in it strands the engine one block short of the far dock, where
neither lever reaches it, or is pushed into the far lever and pops it, so
the writer refuses one. And its hash class is taken of the whole layout,
dock to dock, so the longer a flight along z the more of its sites are
seamed: a level flight of 62 blocks or more heading north or south is
seamed wherever it stands, and is refused by the default proof, and
``proof="static"`` is no way past it, since a flyer's starts are never
judged. The one way is a verdict recorded at the site
(``tools/bench_machine.py --schematic ... --site ... --record``), open
because a flyer's schematic carries its flights; no run has taken that
route.

``SevenSegment``, in the module ``displays`` and the family ``displays``,
answers "7-segment displays", which names it, as one digit on stone: four
floor levers, 8, 4, 2 and 1, and seven redstone lamps, decoded by a fixed
network of twenty torches. Its entry's depth is ``"F"`` where the row keeps
the plan's "F (tiled)": one digit is built, and a second is the same
circuit laid again with its own levers, nothing joining them. Every cell is
one the static model judges, so its truth table is held with no game and
it is written at ``proof="static"`` in another casing; the game runs all
sixteen codes on stone along a Gray path, each read once its lamps have
settled, and its twin, segment ``g``'s output block of glass, fails at the
read at rest. It is honest about two things: codes 10 to 15 show 2 to 7,
since the decoder does not test the 8 lever where the 4 or the 2 is set;
and a segment may blink for a fraction of a second while a lever changes
-- ``f`` between 1 and 3, 3 and 7, or 11 and 15 -- a static hazard of the
netlist, which no read falls inside and which is no fault. It gets no
``read``, though :data:`READ_RULES`, the plan's text, lists it. And
:data:`ANSWERS` gains nothing for either: both rows name their classes.

The later track's group 5, the rest of the doors, adds four entries in
four families of their own, each sample at its defaults on stone.
``JebDoor``, in the module ``flush`` and the family ``jebs``, and
``VaultDoor``, in the module ``staged`` and the family ``vaults``, both
answer "vault and Jeb doors, repeater cascade", which names them both.
``JebDoor`` is a flush 2x2 door across a passage two high, with leaves of
smooth stone: four sticky pistons buried under the floor and over the
ceiling draw its leaves into both, so neither face shows a piston, open or
shut, and a stone button on each side toggles it through one waxed copper
bulb that two comparators read. It withdraws its leaves into the floor and
the ceiling, not sideways into a full-height wall as the community's
twelve-piston door does. ``VaultDoor`` is two layers of ``PistonDoor``'s
geometry in a wall three thick, with leaves of smooth stone, one lever
driving both through a cascade of repeaters: shutting, the inner layer
moves first and the outer one after it, and opening, the outer one first
and the inner one last. It is built at two layers, the one count run. The
static checks leave each door's net unjudged -- the one through a bulb's
flip, the other through pistons that may travel as the circuit settles --
so each is written only at ``run``. JebDoor's twin, its low west piston
not sticky, leaves a leaf in the doorway, which the motion check refuses;
VaultDoor's, a repeater of its inner layer's long way turned round, opens
the inner layer before the outer one, which no static check refuses and
the game fails.

``PaintingDoor``, in the module ``gallery`` and the family ``paintings``,
answers "painting door", which names it: a doorway one wide and two high
in a wall one thick, hidden by two paintings one block square on each
face, each hung on a dead coral wall fan in the doorway, which a walker
walks through as through the paintings. Its sample hangs ``kebab`` low
and ``aztec`` high on dead tube coral wall fans, on stone. There is no
redstone and nothing moves, so it is run one copy an execution; its layout
holds four paintings, which are entities, so each case is judged on its
assertions alone, and records one trace only where its copies left one.
What keeps a painting hung is a static check, so another casing, fan or
pair of variants is written at ``proof="static"``. Its twin, the upper
fan a repeater standing on nothing, drops the two upper paintings at
their first check; each drops as an item the game sets moving at random,
so a rerun holds the twin to its verdict and not its trace. ``BookKey``, the same group's fourth entry, is above,
beside ``HiddenDoor``. :data:`ANSWERS` gains nothing for any of the four:
each row names its class.

The later track's group 6, memory and arithmetic, adds its entries each in
a family of its own, every sample on stone. ``TFlipFlop``, in the module
``flipflops`` and the family ``flipflops``, answers "T flip-flops", whose
expression ``TFlipFlop (bulb; dropper)`` it starts: a stone button hung on
a block, a waxed copper bulb beside the block, a comparator reading the
bulb and a redstone lamp, so each press of the button flips the lamp. Its
two samples are the flip-flop with its lamp and without it, the bulb then
the read-out. With its lamp it is one unit of the toggle row, and it owns
that layout: its circuit declares the toggle tiling at a count of 1, and
no other family runs a toggle row of one, since the probe refuses one
layout pinned at one frame by two families. The row's "(bulb; dropper)" is
answered by the bulb alone: the dropper form is not built, since two
droppers pulsed together both fire 4 ticks on in a fixed order, so from one
of the two states the item is passed and passed back in one tick and a
bare pair does not toggle, and the forms that do need a shaped pulse or a
gate on which dropper holds the item -- a second machine, not a second
form. No dust and no piston, so a verdict covers every site; the net runs
through the bulb's flip, which is play, so it is written only at ``run``.
Its twin, the button's block of glass, never lights the bulb, which no
static check refuses and the game fails. :data:`ANSWERS` gains nothing for
it: its row names its class.

``MemoryArray``, in the module ``memory`` and the family ``memories``,
answers the memory cells and the T flip-flop arrays of "memory cells, T
flip-flop arrays, RAM", whose expression ``MemoryArray`` is its name: a
row of one-bit cells nothing joins, declared as tiles, each a toggle --
the flip-flop's unit, laid by the same row function -- or a latch, a ring
of three repeaters and a subtracting comparator set and reset by two
buttons. Its samples are toggle rows of 2 and 3 and latch rows of 1, 2
and 3, on stone, so its entry's depth is ``"F (tiled)"``, the row's own,
and a longer row is ``tiled`` at any site. No sample is a toggle row of
one: that row's layout is ``TFlipFlop``'s with its lamp, which the family
``flipflops`` runs and owns, and the probe refuses one layout pinned at
one frame by two families; a toggle row of one finds the flip-flop's
verdict by its layout, and the toggle tiling is gathered across the two
families, its count of 1 from ``flipflops`` and its counts of 2 and 3 from
``memories``. No dust and no piston, so a verdict covers every site;
every net starts at a button, which is play, so it is written only at
``run`` or ``tiled``. Its one twin is the latch of one with its reset
repeater turned round, so reset never reaches the comparator and the lamp
stays lit, which no static check refuses and the game fails; the toggle
row's twin is the flip-flop's. :data:`ANSWERS` gains nothing for it: its
row names its class.

``Ram``, in the module ``ram`` and the family ``rams``, answers the RAM of
"memory cells, T flip-flop arrays, RAM", whose expression ``Ram`` it is:
four words of four bits, each bit a repeater locked by a diode facing into
its side, a word unlocked only while its address is set and the write
button held, and a torch a bit gating the read onto four lamps. Its one
sample is the RAM on stone, ``Ram(casing="minecraft:stone")``: its casing
is named at the call, since a machine has no material default, and the
words and bits are 4 and 4, the one size built. It is no tiling, so it is
written at "F" under a row at "F (tiled)". Its dust makes it positional,
so a verdict covers the classes and residues it ran at; the write moves a
lock, which is play, so it is written only at ``run``. Its twin, one lock
repeater turned round and its latch written unlocked, stores what its data
lever says without a write, which no static check refuses and the game
fails. :data:`ANSWERS` gains nothing for it: its row names its class.

``Calculator``, in the module ``adders`` and the family ``adders``,
answers "calculators", whose expression ``Calculator(4)`` it is: a
four-bit ripple adder of subtracting comparators, eight floor levers
setting two numbers and five lamps showing their sum, 0 to 30. Its one
sample is ``Calculator(bits=4, casing="minecraft:stone")``, the one width
built. Every cell is one the static model judges, so its nets are judged
and it is written at ``proof="static"`` in another casing; on stone the
game runs all 256 sums along a Gray path, each read once its lamps have
settled. Its dust makes it positional, so a verdict covers the classes
and residues it ran at. Its twin, bit 1's carry repeater turned round,
reads wrong at the first sum whose carry leaves bit 1, which no static
check refuses, since no lever's own net crosses a carry, and the game
fails. It is honest that a lamp may blink while a carry ripples, and that
there is no carry-in lever and no subtraction. :data:`ANSWERS` gains
nothing for it: its row names its class.

The later track's group 7 adds ``PistonElevator``, in the module
``lifts`` and the family ``lifts``, which answers "piston elevators",
whose row names it: :class:`~.flying.FlyingMachine`'s upright slime engine
with a deck stuck to its lowest slime, flown between two floors ``rise``
blocks apart by stone buttons, a go and a call at each floor. Its samples
are rises 1, 2 and 3, its :attr:`~.lifts.PistonElevator.RISES`, each cased
in stone with a deck of smooth stone; its twin, at rise 3 alone, has a deck
of white glazed terracotta, which slime does not drag, so the engine flies
and leaves it. It is built as a tiling of one slice of shaft, so its
entry's depth is ``"F (tiled)"`` where the row keeps the plan's "F", and a
lift of any other rise is ``tiled`` at an interior site. Rise 1 is kept,
and with it the rises the game is asked: below rise 3 the upper landing
stands in the lower one's way -- in the feet cell of a body on it at rise
1, in the head cell at rise 2 -- and the rule says so and boards the deck
from the side there, where a rule refusing a rise under 3 would have asked
the game 3, 4 and 5. It declares no net, what starts a travel being an
observer's pulse, so it is written only at ``run`` or ``tiled``, and it
declares two flights, so it is destructive: written only with
``allow_destruction=True``, from a worksite's builder. Slime only.
:data:`ANSWERS` gains nothing for it: its row names its class.

The same group adds ``PistonDoor4``, in the module ``door4`` and the
family ``doors4``, which answers "piston door 4×4", whose row writes it
``PistonDoor(4,4)``: :class:`~.door3.PistonDoor3`'s double extender four
times over and eight side pistons, one lever shutting a doorway four wide
and four high, open at rest. Its layout shares nothing with
``PistonDoor``'s 2x2, so it is a class of its own, and :data:`ANSWERS`
records it as that row's ``PistonDoor(4,4)``, which ``PistonDoor(4, 4,
...)`` refuses naming it. It is built at that one size, casing stone and
leaves of smooth stone, its four carriers two honey and two slime, and the
threshold and face round its middle columns obsidian whatever the casing,
since honey and slime drag any other block there. Its one sample's cases
are the door and its twin, the lower east front piston not sticky; the
door's pistons and dust make it positional, so the game is asked it at all
256 hash classes and 16 seamed residues, and its development runs shut it
15 ticks after the pull and opened it 16 after the push back. It is
written only at ``run``: the static checks leave its net unjudged, since
another piston of the door's may travel as the circuit settles and each
front piston's second feed is an observer's pulse, so ``proof="static"``
refuses it; and it declares no stroke, the scenario's ``Expect`` lines its
proof.

The same group adds ``PistonBolt``, in the module ``bolts`` and the family
``bolts``, which answers "piston bolts", whose row names it, rail-less: a
chest minecart holding one item pushed down a diagonal staircase of plain
pistons on a floor of casing, a block east and a block south in turn, each
by its own arm, one pusher a game tick from one floor lever, a hopper
under the last cell taking the item ``length + 1`` ticks after the pull,
where a powered-rail diagonal's 0.8 block a tick would take ``1.25
length``. It is built as a tiling of four pushers, so its lengths 8, 12
and 16, its :attr:`~.bolts.PistonBolt.LENGTHS`, are the tiling's counts
1, 2 and 3, and its samples are those three lengths cased in stone: the
8 and the 16 the design asked the game to run are among them, so the
tick that admitted it is a vendored record and not a ``tiled`` promise,
and a bolt of any other length is ``tiled`` at an interior site. Its
twin, at length 8 alone, has its second east pusher turned away from the
track, and leaves the cart a block along it. Its dust makes it
positional, and the cart it holds makes each case judged on its
assertions alone. It declares one net, the lever to every pusher, which
the writer's net check leaves unjudged, since every pusher may travel as
the circuit settles and every east pusher after the first is fired by an
observer's pulse: so it is written only at ``run`` or ``tiled``, and
``proof="static"`` refuses it. :data:`ANSWERS` gains nothing for it: its
row names its class.

The later track's group 8 adds ``NoteSequencer``, in the module
``music`` and the family ``notes``, which answers "note block music",
whose row names it: a floor lever and one line of repeaters in which every
note block is a block of the line, up to three notes a beat, each over the
block that gives its instrument; pull the lever and the tune plays once,
push it back and it re-arms in silence. Its one sample is the rule's own
:attr:`~.music.NoteSequencer.SAMPLE`, an original figure of eight beats,
cased in stone, which its entry names as ``Own("SAMPLE")`` (:class:`Own`),
since the catalog imports no rule; its cases are the tune and its twin,
the line with the repeater before beat 4 turned round, so that beat and
every one after it never play. Its entry's depth is the row's, "F for
timing; sound is unobservable": the game is asked the tick each note block
is powered after the pull and unpowered after the push back, and nothing
here hears a note. It holds no dust and no piston, so one copy an
execution covers every site. Every cell is a family the static model
judges, the note block among them, so the sample is written at ``run`` and
any other tune at ``proof="static"``. It gets no ``read``, as no rule of
the program has one, though :data:`READ_RULES`, the plan's text, lists it.
:data:`ANSWERS` gains nothing for it: its row names its class.

The same group adds ``FireworkShow``, in the module ``fireworks`` and the
family ``shows``, which answers "fireworks displays", whose row names it:
the sequencer's spine (:mod:`.sequence`) with dispensers firing up in
place of note blocks, each written holding firework rockets whose
fireworks component says the burst. Its one sample is the
rule's own :attr:`~.fireworks.FireworkShow.SAMPLE`, five volleys of ten
dispensers cased in stone, named ``Own("SAMPLE")`` too, since its rockets
are contents values the catalog cannot spell; its cases are the show and
its twin, the line with the repeater before volley 3 turned round, so that
volley and every one after it never fire. The game is asked, on each of
two pulls, the tick each dispenser is triggered and the tick it holds one
rocket fewer, 4 later; the rockets in the air are not counted, since no
scenario step counts an entity that is not an item. No dust and no
piston: one copy an execution covers every site. The sample is written at
``run`` and any other show at ``proof="static"``. :data:`ANSWERS` gains
nothing for it: its row names its class.

The same group adds ``BambooFarm``, in the module ``bamboo``
and the family ``bamboos``, which answers "sugar cane, bamboo" for bamboo,
beside ``CaneFarm``: a row of plain pistons over a row of bamboo stalks
capped two high, every piston fired at once by one floor lever's dust line
lying on glass, each arm cutting one piece a column into a drop shaft over
one line of hoppers to a chest. The row names ``CaneFarm`` alone and its
text does not move, so :data:`ANSWERS` records ``BambooFarm`` as that
row's ``CaneFarm``, and the row is answered by the two together; ``row``
finds it by either name. It is built as a tiling of one unit of two
columns, its samples the rule's :attr:`~.bamboo.BambooFarm.UNITS`, 1, 2, 3
and 7 units cased in stone: the units are alike but for the strength of
the dust over them, so the far end, 7, the most one lever's line carries
(:attr:`~.bamboo.BambooFarm.MOST`), is a run sample and not argued, and
4, 5 and 6 are ``tiled``. Each sample's cases are the rule's own
``cases()``: the farm asked ``harvest``, three rounds of growing and
cutting with a pose of every arm out and home in each round, and at 1
unit alone its twin, its line one dust short of the lever, asked
``twin_scenarios()``, the same steps less the six poses, since a twin's
arms never move and a pose would show the stalk's growth with no piston
seen to travel, which gate 8 refuses. Its dust makes every case
positional, and the ``Grow`` in its scenario makes each judged on its
assertions alone. ``proof="static"`` writes it at 1 unit only: from 2
units the static check cannot judge a net with another piston of the
machine's in it, so it is written only at ``run`` or ``tiled``. The farm
fired by an observer watching each stalk, which the row's request first
suggested, was measured by the group's prototype -- a piece lost about
once in 1,940 harvests, since an observer cannot watch the cell its own
arm cuts and the second piece falls onto the arm -- and is not built.

The later track's group 9 adds ``DropperElevator``, in the module
``droppers`` and the family ``droppers``, which answers "water streams,
item elevators" for the item elevator: a column of droppers, three levels a
unit, each dropper fired by a tap of casing beside it from a held
``RepeaterClock((1, 1))`` whose wave climbs round the column 8 ticks a
level, passing one item up a level each period into a chest at the top.
The row names it, so :data:`ANSWERS` gains nothing for it: its row names
its class. Its ``ItemStream`` and ``BubbleLift`` need captured water,
which is tranche C's: tranche C began with the later track's group 12,
and both are answered, below. It is built as a tiling of one unit of three
levels, so its entry's depth is ``"F (tiled)"`` where the row keeps the
plan's "F"; its samples are the rule's
:attr:`~.droppers.DropperElevator.UNITS`, 1, 2 and 3 units cased in stone,
and any other count up to :attr:`~.droppers.DropperElevator.MOST`, 20, is
``tiled``. Each sample's cases are the rule's own ``cases()``: the lift
asked ``lift``, at 2 units alone ``restart`` beside it -- the clock
stopped with items in the column and started again -- and at 1 unit alone
its twin, unit 0's first chain repeater turned round, asked
``twin_scenarios()``, which fails at ``first``. Its dust makes every case
positional. Neither of its nets is judged by the static checks, one
running through the clock's loop and the other through droppers, so it is
written only at ``run`` or ``tiled``.

The same group adds ``PistonHarvester``, in the module ``harvester`` and
the family ``harvesters``, which answers "piston over a row", whose row
names it: a row of nether wart on soul sand, a plain piston beside each
plant, every piston fired at once by one floor lever's dust line lying on
glass, as ``BambooFarm``'s is, each arm cutting its plant into a gutter
over one line of hoppers to a chest. :data:`ANSWERS` gains nothing for it:
its row names its class. It is built as a tiling of one plant, so its
entry's depth is ``"F (tiled)"`` where the row keeps the plan's "F"; its
samples are the rule's :attr:`~.harvester.PistonHarvester.UNITS`, 1, 2, 3
and 14 plants cased in stone: the far end, 14, the most one lever's line
carries (:attr:`~.harvester.PistonHarvester.MOST`), is a run sample and not
argued, and 4 to 13 are ``tiled``. Each sample's cases are the rule's own
``cases()``: the row asked ``harvest``, two rounds of young plants counted
exactly and one ripe round held to a range, with a pose of every arm out
and home in each, and at 1 plant alone its twin, its piston pushing away
from the row, asked ``twin_scenarios()``, the same steps less the six
poses. A farmland crop is refused by name, since the arm turns its
farmland to dirt, and replanting is by laying the machine again over
itself. ``proof="static"`` writes it at 1 plant only.

The later track's group 10 adds ``CartStation``, in the module
``stations`` and the family ``stations``, which answers "minecart station,
auto-return", whose row names it: a straight, level line of rails between
two dead-end stops, each an unpowered powered rail against a block of
casing with a stone button on top, a plain minecart resting at the home
stop and sent to the other by a press of the button at the stop it rests
at, a booster over a block of redstone in each unit of five rails.
:data:`ANSWERS` gains nothing for it: its row names its class. It is built
as a tiling of one unit, so its entry's depth is ``"F (tiled)"`` where the
row keeps the plan's "F"; its samples are the rule's
:attr:`~.stations.CartStation.UNITS`, 1, 2, 3 and 12 units cased in stone:
the far end, 12, the most it lays (:attr:`~.stations.CartStation.MOST`),
is a run sample and not argued, and 4 to 11 are ``tiled``. Each sample's
cases are the rule's own ``cases()``: the station asked ``trips``, the
cart sent away and home twice, at 1 and 2 units ``ridden`` beside it, a
player riding it one trip each way, and at 1 unit alone its twin, its away
stop held powered over a block of redstone, asked ``twin_scenarios()``,
``trips`` less the two steps that read the far stop unpowered in the tick
of a press, which the twin's away stop would fail before the cart moved:
so it fails where the cart does, pushed back from the powered stop to rest
at home, at ``at_away_0``. It holds no dust and no piston, so none of its
cases is positional; and a mirrored frame lays what the opposite facing
lays, so each sample's eight frames place four layouts. Neither of its
nets is judged by the static checks, a button being a source no rule
throws, so it is written only at ``run`` or ``tiled``.

The same group adds ``TradingHall``, in the module ``halls`` and the
family ``halls``, which answers "villager trading hall", whose row names
it: a row of stalls one cell wide, each a villager written unemployed and
walled in behind its workstation, the cell over the workstation open as
its trading window. :data:`ANSWERS` gains nothing for it: its row names
its class. Its entry keeps the row's depth, "F for stalls; trades S": the
game runs whether each villager takes its stall's profession and keeps
it, and no trade. Its samples are the rule's
:attr:`~.halls.TradingHall.SAMPLES`, six halls cased in stone: librarian
rows of :attr:`~.halls.TradingHall.ROWS`, 1, 2, 3 and 8 stalls, the mixed
three (:attr:`~.halls.TradingHall.MIXED`) and the twelve, one stall of
each profession (:attr:`~.halls.TradingHall.TWELVE`), the last two named
by :class:`Own`; a librarian row of any other length is ``tiled``. Each
sample's cases are the rule's own ``cases()``: the hall asked ``stays``,
the mixed three ``night`` beside it, through a night and a day, and the
mixed three alone its twin, its middle stall's workstation moved into the
aisle, asked ``twin_scenarios()``, ``stays``, which it fails at that
stall's claim. None of its cases is positional. Any other hall, casing or
type is written at ``proof="static"``, but for a hall holding a farmer, a
leatherworker or a librarian, written only as the game has run it: the
static signal model has no rest rule for a farmer's composter or a
leatherworker's cauldron (:attr:`~.halls.TradingHall.RUN_ONLY`), and a
librarian's lectern is a signal source in a hall that declares no net, so
what it reaches is not judged (:attr:`~.halls.TradingHall.NO_NET`). So a
librarian is written only in a sample or, on stone with plains villagers,
a librarian row at ``tiled``, and a farmer or a leatherworker only in the
mixed three or the twelve.

The later track's group 11 adds ``UnloadStation``, in the module
``unload`` and the family ``unloads``, which answers "storage hall,
unloading station" for its station, the row naming it beside
``StorageHall``: ``CartStation``'s line with a hopper under its far stop's
rail, a chest beside it and a detector under it, which empties a chest
cart written loaded into the chest and sends it home when the hopper has
passed its last item. :data:`ANSWERS` gains nothing for it: its row names
its class. Its entry keeps the row's depth, "F (tiled)". Its samples are
the rule's :attr:`~.unload.UnloadStation.UNITS`, 1, 2, 3 and 12 units
cased in stone: the far end, 12, the most it lays
(:attr:`~.unload.UnloadStation.MOST`), is a run sample, and 4 to 11 are
``tiled``. Its cart's load is no parameter: written holding
:attr:`~.unload.UnloadStation.SAMPLE` at every count, it is in the
layout. Each sample's cases are the rule's own ``cases()``: the station
asked ``unload``, the loaded trip and then the empty one, and at 1 unit
alone its twin, its late repeater turned round, asked the same
``unload``, which it fails at ``home_again``, its cart left emptied at the
far stop. It holds no dust and no piston, so none of its cases is
positional. Its button nets and its cart's hop into the hopper are not
judged by the static checks, so it is written only at ``run`` or
``tiled``.

The same group adds ``StorageHall``, in the module ``storage`` and the
family ``stores``, which answers the same row for its hall: the
station's far stop laid over an ``ItemSorter``'s lead, so the cart it
empties is sorted into a chest a bay and the overflow chest.
:data:`ANSWERS` gains nothing for it: its row names its class. Its entry
keeps the row's depth, "F (tiled)". Its samples are halls of
:attr:`~.storage.StorageHall.KINDS`, 1, 2 and 3 kinds, the first that
many of ``ItemSorter``'s sample kinds, cased in stone, and a hall of 4
kinds or more is ``tiled``. Its cart's load,
:attr:`~.storage.StorageHall.LOAD`, is the same at every number of bays,
so the three samples are one tiling. Each sample's cases are the rule's
own ``cases()``: the hall asked ``store``, and at 1 kind alone its twin,
the sorter's, every repeater of the slices turned round, asked the same
``store``, which it fails at its first bay's chest. The sorter holds dust,
so its cases are positional. It is written only at ``run``,
``equivalent`` -- one, two or three bays of other kinds stacking to 64,
its item class open -- or ``tiled``.

And the group adds ``Bomber``, in the module ``bomber`` and
the family ``bombers``, which answers "TNT payloads", whose row names it:
``FlyingMachine``'s level slime engine carrying one TNT hung under its
lead half to a far dock, where a powered obsidian fuse primes it as it is
set down, and flying home without it. :data:`ANSWERS` gains nothing for
it: its row names its class. It is built as a tiling of one slice of
corridor, so its entry's depth is ``"F (tiled)"`` where the row keeps the
plan's "F"; its samples are the rule's
:attr:`~.bomber.Bomber.DISTANCES`, flights of 2, 3 and 4 blocks, and any
longer flight is ``tiled``. It has no casing: its docks and its fuse are
obsidian. Each sample's cases are the rule's own ``cases()``, every
circuit shelled -- :meth:`~.bomber.Bomber.bench`, the bomber in a hollow
box of obsidian, which no Builder writes -- asked ``sortie`` under
``Plan(explosive=True)``, so each case stands alone in its batch, and at
3 blocks alone its twin, the fuse's repeater turned round, asked the same
``sortie``, which it fails at ``primed``. Its flights make it
destructive, so it is written only with ``allow_destruction=True`` from a
worksite's builder, and ``proof="static"`` writes no flyer: it is written
only at ``run`` or ``tiled``. Where its charge falls and what its blast
reaches are rule S, a static rule the game never ran.

The later track's group 12, the first of tranche C, adds ``ItemStream``,
in the module ``streams`` and the family ``streams``, which answers "water
streams, item elevators" for the water stream: rows of seven flows over a
bed of casing between glass, each row a block below the one before and fed
by one cell of falling water, from one source under a glass lid down to a
hopper and a chest. The row names it, so :data:`ANSWERS` gains nothing for
it: its row names its class. It is built as a tiling of one row, so its
entry's depth is ``"F (tiled)"`` where the row keeps the plan's "F"; its
samples are the rule's :attr:`~.streams.ItemStream.UNITS`, 1, 2 and 3
units cased in stone, and any other count up to
:attr:`~.streams.ItemStream.MOST`, 16, is ``tiled``. Each sample's cases
are the rule's own ``cases()``: the stream asked ``ride``, a stack dropped
at its inlet and counted into the chest, and at 1 unit alone its twin, the
row's source over the well, asked ``twin_scenarios()``, which fails at
``first``. It holds no dust and no piston, so none of its cases is
positional. It is written at ``run`` or ``tiled`` on stone, and at
``proof="static"`` on another bed, the ride named not judged.

The same group adds ``BubbleLift``, in the module ``bubbles`` and the
family ``bubbles``, which answers the same row for the bubble lift: a
shaft of bubble columns over soul sand, an iron trapdoor's sill in the
wall of its foot cell, over which a thrown stack goes in, and at its head a
source and one flow under a glass ceiling carrying what rises onto a hopper
into a chest.
:data:`ANSWERS` gains nothing for it: its row names its class. It is built
as a tiling of one shaft cell, so its entry's depth is ``"F (tiled)"``;
its samples are the rule's :attr:`~.bubbles.BubbleLift.UNITS`, rises 3, 4
and 5, its tiling's counts 1, 2 and 3, and any rise up to
:attr:`~.bubbles.BubbleLift.MOST`, 48, is ``tiled``. It has no casing.
Each sample's cases are the rule's own ``cases()``: the lift asked
``rise``, a stack dropped in its foot cell and counted into the chest, and
at rise 3 alone its twin, on a magma block, its columns dragging down,
asked ``twin_scenarios()``, which fails at ``first``. None of its cases is
positional. It is written at ``run`` at rises 3, 4 and 5 and at ``tiled``
at any other rise up to 48, and ``proof="static"`` writes it too, the ride
named not judged.

So the row "water streams, item elevators" is answered by all three of its
rules. The water of both is the game's: each flowing cell is a
:meth:`~.parts.Part.stream` read from the captured table
(:mod:`.captured`), which the family ``captures`` makes by laying each
rule's sources alone and letting the game settle them. That family is no
entry's: ``tools/probe_machines.py`` reaches its rules by module, never
through the catalog, so no sample here is a capture layout and none of its
runs is a verdict.

The later track's group 13 adds ``BubbleElevator``, in the module
``shafts`` and the family ``elevators``, which answers "water elevator":
two shafts of bubble columns side by side, one over soul sand that carries
a body up ``rise`` blocks to the stub of an upper floor and one over a
magma block that carries it down again, each opening two ladders hung on
the glass between the shafts, which keep the water in while a body walks
through them. The row names it, so :data:`ANSWERS` gains nothing for it:
its row names its class. It is built as a tiling of one level of the
shafts, so its entry's depth is ``"F (tiled)"`` where the row keeps the
plan's "F"; its samples are the rule's
:attr:`~.shafts.BubbleElevator.UNITS`, rises 3, 4 and 5, its tiling's
counts 1, 2 and 3, and any rise up to
:attr:`~.shafts.BubbleElevator.MOST`, 32, is ``tiled``. It has no casing.
Each sample's cases are the rule's own ``cases()``: the elevator asked
``ride``, a rider spawned at the foot of the up shaft and counted at its
head and a second spawned at the top of the down shaft and counted at its
foot, and at rise 3 alone its twin, its up shaft on a magma block, both
its columns dragging down, asked ``twin_scenarios()``, which fails at
``risen``. It holds no dust and no piston, so no case of it is
positional. It is written at ``run`` at rises 3, 4 and 5 and at ``tiled``
at any other rise up to 32, and ``proof="static"`` writes it too, the ride
named not judged. Its landing has no rail.

The same group adds ``WaterHarvestField``, in the module ``fields`` and
the family ``fields``, which answers "wheat, carrot, potato by water": an
8 by 8 bed of ripe crops on moist farmland between glass walls, flooded
from one edge by eight dispensers at one floor lever's pull, the water
breaking every crop and carrying what it drops onto a row of hoppers into
a chest, and taken back by the dispensers at the next pull. The row names
it, so :data:`ANSWERS` gains nothing for it: its row names its class. It
is one size with no tiling, so its entry's depth is the row's "F"; its
samples are the rule's :attr:`~.fields.WaterHarvestField.SAMPLES`, wheat,
carrots and potatoes, each cased in stone, the rule's default. Each
sample's cases are the rule's own ``cases()``: each plant asked
``harvest``, the bed flooded, drained and its chest counted, wheat asked
``unconverted`` too, the same steps under
``Plan(environment="no_conversion")``, and for wheat alone its twin,
every dispenser holding an empty bucket, asked ``twin_scenarios()``,
which fails at ``flooded``. It holds dust, so every case of it is
positional, run at all 256 hash classes and 16 seamed residues; and each
scenario sets the clock and awaits it, so each case stands alone in its
batch and its executions take turns. It is written at ``run`` on stone in
those three plants, and at ``proof="static"`` in another casing that
carries a signal or in beetroots, the flood named not judged; nether wart
it refuses, which stands on soul sand and is ``PistonHarvester``'s.

The later track's group 14 adds ``ChickenCooker``, in the module
``cooker`` and the family ``cookers``, which answers "chicken cooker":
hens standing in a hopper's bowl, a dispenser under it that a comparator
ring fires each 12 ticks while it holds anything, throwing their eggs
down into a source and its one flow, which carries what hatches onto a
slab under lava, where it grows up, burns and drops cooked chicken through
a hopper cart into a chest. The row names it, so :data:`ANSWERS` gains
nothing for it: its row names its class. It is one size with no tiling,
so its entry's depth is the row's "F"; its one sample is cased in stone,
the rule's default. Its cases are the rule's own ``cases()``: the cooker
asked ``fires`` and ``loaded``, 16 eggs put in the hen hopper and in the
dispenser, the signal scenarios, and ``lays``, ``cooks``, ``brood`` and
``boxed``, the scenarios its mobs need, each declared a stage by the
rule's ``stages()`` -- ``boxed`` standing a player in the hen cell before
its wake -- and its twin, its first repeater turned round so the ring
never closes, asked ``twin_scenarios()``, which fails at ``first_fire``.
It holds dust, so every case of it is positional: its signal scenarios
run at all 256 hash classes and 16 seamed residues, and its four stages
one copy an execution at ten interior classes. Its flow is captured
water, read from :mod:`.captured`, so it builds only once the family
``captures`` has settled its trough (``chicken_cooker_capture``), which is
no sample here. It is written at ``run, staged`` alone, ``proof="static"``
writing none, and with no cross-run no other casing ``equivalent``; the
lava is real, and the writer holds it to its box.

The same group adds ``CrammingPen``, in the module ``pens``
and the family ``pens``, which answers "cow and sheep farms" for its cows,
breeding by hand: a cell one wide and two high of glass, open above, over a
hopper into a chest, where the owner keeps cows and the game's
``max_entity_cramming`` culls the 25th, its beef and leather falling into
the hopper. The row names it, so :data:`ANSWERS` gains nothing for it: its
row names its class. It takes no parameter, so its one sample is the rule
with no keyword, and its entry's depth is the row's "F". Its cases are the
rule's own ``cases()``: the pen asked ``crammed``, 24 cows spawned on its
floor and one more, the herd counted 24 again and the chest holding the
cull's beef, and its twin, its hopper turned west, away from the chest,
asked ``twin_scenarios()``, which fails at ``beef``. It holds no dust and
no piston, so no case of it is positional. It is written at ``run`` and at
``proof="static"``, the cull named not judged.

And it adds ``ShearStation``, in the module ``shears`` and the family
``shears``, which answers "cow and sheep farms" for its sheep: a sheep on
a block of turf ringed by grass a glowstone lights, an observer watching
the turf and a dispenser of shears before the sheep, which shears it each
time it eats the turf, a hopper cart under the turf taking the wool into a
chest. The row names it, so :data:`ANSWERS` gains nothing for it: its row
names its class. It is one size with no tiling, so its entry's depth is
the row's "F"; its one sample is cased in stone with one pair of shears,
the rule's defaults. Its cases are the rule's own ``cases()``: the station
asked ``fires``, the turf placed dirt and grass again, the signal
scenario, and ``shears`` and ``grazes``, a sheep spawned in its cell, each
declared a stage by the rule's ``stages()``, and its twin, its observer
turned away, watching north, asked ``twin_scenarios()``, which fails at
``armed``. It holds dust, so every case of it is positional: ``fires``
runs at all 256 hash classes and 16 seamed residues, and its two stages
one copy an execution at ten interior classes. It is written at ``run,
staged`` alone, ``proof="static"`` writing none, and with no cross-run no
other casing ``equivalent``.

So the row "cow and sheep farms" is answered by both of its rules.

The later track's group 15 adds ``HoneyStation``, in the module ``apiary``
and the family ``apiaries``, which answers "honey and bee farms" for its
harvest: a beehive a comparator reads, and a dispenser of shears beside it
that a line of five dusts fires at honey level 5 and at no level below,
the honeycomb falling through a hopper into a chest. The row names it, so
:data:`ANSWERS` gains nothing for it: its row names its class. It is one
size with no tiling, so its entry's depth is the row's, "F for harvest;
bee production S": no case holds a bee, and the owner brings them. Its one
sample is the rule with no keyword, cased in stone with one pair of
shears. Its cases are the rule's own ``cases()``: the station asked
``fills``, the hive placed at each level from 1 to 4 and left alone, then
twice at 5 and cut, and its twin, the block its comparator powers a dust,
so the line is one dust too long, asked ``twin_scenarios()``, which fails
at ``armed_1``. It holds dust, so every case of it is positional, run at
all 256 hash classes and 16 seamed residues, and none is a stage. It is
written at ``run`` alone, ``proof="static"`` writing none, since no rest
rule judges a hive, and with no cross-run no other casing ``equivalent``.

The same group adds ``TreeFarm``, in the module ``timber`` and the family
``timbers``, which answers "tree farm" in its piston form, the row's
``TreeFarm(pistons)``: a birch on one spot whose grown trunk is itself the
switch, carrying an always-lit repeater's signal on where a sapling carries
none, so that seven pistons push the whole trunk one column west into a
rack three trunks deep and go home, and a player plants the next. The row's
other form, ``TreeFarm(tnt)``, is not written and stays open. The row names
the rule, so :data:`ANSWERS` gains nothing for it: its row names its class.
It is one size with no tiling, so its entry's depth is the row's "F"; its
one sample is the rule with no keyword, cased in stone. Its cases are the
rule's own ``cases()``: the farm asked ``fells``, trunks of 5, 7 and 6 set
by hand, ``full``, a fourth tree over a full rack left standing with every
piston home and the farm then started again, and ``grows``, three trees
grown by random ticks; and its twin, its receiver turned round, asked
``twin_scenarios()``, which fails at ``out_0``. It holds dust and pistons,
so every case of it is positional, run at all 256 hash classes and 16
seamed residues, its real growth among them: random ticks need no mob and
no player, so none is a stage. The three scenarios of a frame are handed to
the probe together, so no batch of a launch holds two ``grows``. It is
written at ``run`` on stone alone, ``proof="static"`` writing none, and
with no cross-run no other casing ``equivalent``.

The later track's group 16 adds ``SpawnerGrinder``, in the module
``grinder`` and the family ``grinders``, which answers "spawner XP farm":
water sweeps what a dungeon's spawner makes into a hole one cell wide and
drops it 22 blocks onto a hopper, which leaves it 1 or 2 health behind a
slit its owner hits it through. The spawner is a need and no part: the rule
never lays or claims its cell, and the writer refuses a site with no zombie
or skeleton spawner there, which is the row's "needs a surveyed spawner".
The row names it, so :data:`ANSWERS` gains nothing for it: its row names its
class. It is one size with no tiling, so its entry's depth is the row's "Y";
its one sample is the rule with no keyword, cased in stone. Its cases are
the rule's own ``cases()``: the grinder asked ``falls``, ten mobs swept and
dropped, ``grinds_zombie`` and ``grinds_skeleton``, a spawner placed and set
by an egg, and ``kept``, babies and chicken jockeys held behind the slit;
and its twin, its drop two blocks deeper so that nothing lives, asked
``twin_scenarios()``, which fails at ``landed``. It holds no dust and no
piston, so no case of it is positional and none is a stage: ten copies a
frame, mobs and all, and a verdict covers every site. Its flows are captured
water, read from :mod:`.captured`, so it builds only once the family
``captures`` has settled its sump (``spawner_grinder_capture``), which is no
sample here. It is written at ``run`` on stone, and in another casing at
``proof="static"``, the ride and the drop named not judged.

The same group adds ``MobTower``, in the module ``mobtower`` and the family
``towers``, which answers "dark-room platforms": two platforms of dark lanes
in the air, flushed by twelve dispensers of water on a hopper clock into a
drop that kills, over a row of hoppers and a chest. The row names it, so
:data:`ANSWERS` gains nothing for it: its row names its class. It is one
size with no tiling, so its entry's depth is the row's "Y"; its one sample
is the rule with no keyword, cased in stone. Its cases are the rule's own
``cases()``: the tower asked ``flushes``, the lever pulled, both platforms
flooded and dry again at the clock's two edges and the lever pushed back,
the signal scenario; ``sweeps``, zombies stood on the platforms and swept to
their deaths; and ``noon`` and ``midnight``, a player on the deck and the
yield asked, one item or more, each of the three declared a stage by the
rule's ``stages()``; and its twin, the comparator of the falling edge turned
round, asked ``twin_scenarios()``, which fails at ``back``. It holds dust,
so every case of it is positional: ``flushes`` runs at all 256 hash classes
and 16 seamed residues, and its three stages one copy an execution at ten
interior classes. ``flushes`` sets the clock under the ``turning``
environment and awaits none, ``sweeps`` awaits the clock it sets, and
``noon`` and ``midnight`` fill a biome round them, so each stands alone in
its batch. It is written at ``run, staged`` on stone alone,
``proof="static"`` writing none, and with no cross-run no other casing
``equivalent``.

The later track's group 17 adds ``IronFarm``, in the module ``ironfarm``
and the family ``ironworks``, which answers "iron farm": three villagers in
a closed room of three beds, frightened by a zombie they see through a
slot, summon iron golems onto a platform of water that carries them into
lava over a row of hoppers and a chest. It is laid empty, its pens naming
who lives in it, so no case's layout holds a mob: each case spawns its own.
The row names it, so :data:`ANSWERS` gains nothing for it: its row names
its class. It is one size with no tiling, and its entry's depth is "Y":
what the row was "pending phase 5 (villager brains with no player)" is
settled, since a villager in the game's test server sleeps, panics and
summons with no player by. Its one sample is the rule with no keyword,
cased in stone. Its cases are the rule's own ``cases()``: the farm asked
``golems``, villagers just rested and one of them held in the zombie's
sight by glass the farm never lays, and ``nights``, the farm as it is laid,
its clock running through two nights and the days after them; and its twin,
its slot shut so that no villager sees the zombie, asked
``twin_scenarios()``, which fails at ``made``. It holds no dust and no
piston, so no case of it is positional and none is a stage: ten copies a
frame, mobs and all, and a verdict covers every site. ``nights`` sets the
clock and awaits it, so it stands alone in its batch and its executions
take turns. Its flows are captured water, read from :mod:`.captured`, so it
builds only once the family ``captures`` has settled its sluice
(``iron_farm_capture``), which is no sample here. It is written at ``run``
on stone, and in another casing at ``proof="static"``, the summoning named
not judged.

The same group adds ``PortalGoldFarm``, in the module ``goldfarm`` and the
family ``portals``, which answers "gold farm" by the second of the two
rules its row names, the one that needs no site: a lit portal in the
overworld whose zombified piglins walk off its beam after a turtle egg,
onto a sheet of water that carries them off its edge to their deaths over a
row of hoppers and a chest. The row's other rule, ``NetherGoldFarm``, is
not written and stays open. The row names it, so :data:`ANSWERS` gains
nothing for it: its row names its class. It is built as a tiling of one
lane, its count the width less one, so its entry's depth is ``"F (tiled)"``
where the row keeps the plan's "F; nether spawning S unless a nether test
spawns"; its samples are the rule's
:attr:`~.goldfarm.PortalGoldFarm.WIDTHS`, 2, 3, 4 and 21 wide, each cased
in stone: 21, the widest portal the game keeps, is a run sample and not
argued, and 5 to 20 are ``tiled``. Each sample's cases are the rule's own
``cases()``: at 2 wide the farm asked ``falls``, piglins set on the sheet,
``walks``, piglins with their goals set furthest from the egg, and
``spawns``, the portal's own made by random ticks with a player stood by;
at 3 and 4 ``spawns`` alone; at 21 ``walks`` and ``spawns``; and at 2 alone
its twin, its sheet two blocks lower so that every piglin lives, asked
``twin_scenarios()``, which fails at ``dead``. It holds no dust and no
piston, so no case of it is positional and none is a stage, and none sets
the clock. Its flows are captured water too, the race the family
``captures`` settles at 1, 2 and 3 lanes (``portal_gold_farm_race_1`` to
``_3``), none a sample here. It is written at ``run`` at those four widths
on stone, at ``tiled`` at any width between, and in another casing at
``proof="static"``, the spawns, the walk and the fall named not judged.

The later track's group 18 adds ``Alu``, in the module ``alu`` and the
family ``alus``, which answers "ALU, redstone computer" by the first of the
two rules its row names: two numbers of ``bits`` bits on levers, four
function levers that make it add, subtract or combine them bit by bit, the
answer on a lamp a bit, and a carry and a zero lamp. The row's other rule,
``Computer``, is not written and stays open, so the row is half answered.
The row names it, so :data:`ANSWERS` gains nothing for it: its row names its
class. It is built as a tiling of one slice a bit, so its entry's depth is
``"F (tiled)"`` where the row keeps the plan's "F"; its samples are the
rule's :attr:`~.alu.Alu.SAMPLES`, 1, 2, 3 and 8 bits, each cased in stone: 8
is the widest it is built, :attr:`~.alu.Alu.MOST`, and a run sample, and 4
to 7 are ``tiled``. Each sample's cases are the rule's own ``cases()``: at
1, 2 and 3 bits the unit asked ``table``, at 8 ``vectors``, one scenario a
width; and at 1 bit alone its twin, bit 0's result block of glass, asked the
same ``table``, which fails at the first read that asks ``r0`` lit. It holds
no dust and no piston, so no case of it is positional: one copy an
execution, and a verdict covers every site. None is a stage, sets the clock
or plans an entity. Its cells are ones the static model judges, so its nets
are judged: it is written at ``run`` at those four widths on stone, at
``tiled`` between them, and in another casing at ``proof="static"``.

:data:`ANSWERS` is where a written rule answers a row that writes it under
another name: :data:`CATALOG` is the plan's text and does not move, so a
class a row does not name says there which of the row's expressions it is,
and :func:`row` finds the class by it.

:data:`UNPROVEN` is a requested rule the game has not passed, refused by
name, with its last trace. A row goes there only by the owner's decision,
recorded with the date and in the owner's words; none has.

:class:`Own` names, in a sample's keyword arguments, a value its rule
holds as a class attribute -- ``Own("SAMPLE")`` -- which :func:`samples`
reads off the class when it builds the sample: a value such as a stack of
firework rockets is made of the judged tier's contents, which the catalog
does not import, and a value spelled twice could drift from the one the
rule's tests hold.

:data:`READ_RULES` are the rules the plan gives a ``read``;
:data:`OPTIONAL_BLOCKS`, the building blocks dropped if their first rig
fails.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import importlib
import re
from types import MappingProxyType
from typing import NamedTuple

from ....nbt import NBTError
from .stock import SORTED_FIRST, SORTED_SECOND, SORTED_THIRD

__all__ = ["ANSWERS", "CATALOG", "CATEGORIES", "CatalogRow", "DEPTHS",
           "OPTIONAL_BLOCKS", "Own", "PHASES", "READ_RULES", "RULES",
           "RuleEntry", "UNPROVEN", "Unproven", "row", "rows", "rule_class",
           "samples"]

#: The plan's six categories of request, in its order.
CATEGORIES = ("Doors and gates", "Item transport and sorting", "Farms",
              "Flying machines and piston contraptions", "Logic and timing",
              "Quality of life and decorative")

#: What a depth letter means: how far the game runs a rule.
DEPTHS = MappingProxyType({
    "F": "game-run functional",
    "Y": "game-run yield",
    "S": "static only",
})

#: The program's phases, in the order the plan runs them.
PHASES = ("0", "1a", "1b", "1c", "1d", "1e", "2", "3", "4", "5", "M1", "M2",
          "M3", "MC", "M4", "M5", "M6", "M7", "S", "M8")


class CatalogRow(NamedTuple):
    """One requested machine, as the plan's catalog has it."""

    #: One of :data:`CATEGORIES`.
    category: str
    #: The request's words, as the plan's table has them.
    requested: str
    #: The plan's rule expressions, e.g. ``('HiddenDoor("bookshelf")',
    #: "BookKey")``.
    rules: tuple
    #: The phases that build it, each one of :data:`PHASES`.
    phases: tuple
    #: The plan's depth text: ``"F"``, ``"F (tiled)"``, ``"Y, pending phase
    #: 5 (villager brains with no player)"``, ...
    depth: str
    #: The plan's status text.
    status: str


(_DOORS, _ITEMS, _FARMS, _FLYING, _LOGIC, _LIFE) = CATEGORIES

#: The plan's fifty requested machines, in its order.
CATALOG = (
    CatalogRow(_DOORS, "piston door 2×2", ("PistonDoor(2,2)",), ("M2",), "F",
               "included"),
    CatalogRow(_DOORS, "piston door 3×3", ("PistonDoor(3,3)",), ("M2",), "F",
               "included; its scheme is admitted by the harness"),
    CatalogRow(_DOORS, "piston door 4×4", ("PistonDoor(4,4)",), ("M8",), "F",
               "megaproject, one fixed layout"),
    CatalogRow(_DOORS, "bookshelf door",
               ('HiddenDoor("bookshelf")', "BookKey"), ("M2", "M3"), "F",
               "included"),
    CatalogRow(_DOORS, "painting door", ("PaintingDoor",), ("M4",), "F",
               "included"),
    CatalogRow(_DOORS, "trapdoor and lever", ("HatchEntrance",), ("M1",), "F",
               "included"),
    CatalogRow(_DOORS, "item-frame keys", ("FrameLock",), ("M3",), "F",
               "included"),
    CatalogRow(_DOORS, "vault and Jeb doors, repeater cascade",
               ("JebDoor", "VaultDoor"), ("M2",), "F", "included"),

    CatalogRow(_ITEMS, "item sorter, overflow, chained", ("ItemSorter",),
               ("M3",), "F (tiled)", "included"),
    CatalogRow(_ITEMS, "hopper clock", ("HopperClock",), ("M3",), "F",
               "included; serves both list items (transport and logic)"),
    CatalogRow(_ITEMS, "water streams, item elevators",
               ("ItemStream", "DropperElevator", "BubbleLift"), ("M3",), "F",
               "included; needs captured water. A hopper cannot face up, so "
               "dropper towers do that job."),
    CatalogRow(_ITEMS, "storage hall, unloading station",
               ("StorageHall", "UnloadStation"), ("M4",), "F (tiled)",
               "included"),

    CatalogRow(_FARMS, "spawner XP farm", ("SpawnerGrinder",), ("M5",), "Y",
               "needs a surveyed spawner"),
    CatalogRow(_FARMS, "dark-room platforms", ("MobTower",), ("M5",), "Y",
               "included"),
    CatalogRow(_FARMS, "iron farm", ("IronFarm",), ("M5",),
               "Y, pending phase 5 (villager brains with no player)",
               "included"),
    CatalogRow(_FARMS, "guardian farm", ("GuardianFarm",), ("M8",),
               "F for one module; spawning S; the site build is never run "
               "whole", "needs a monument"),
    CatalogRow(_FARMS, "wheat, carrot, potato by water",
               ("WaterHarvestField",), ("MC",), "F",
               "harvest by machine, replanting by hand"),
    CatalogRow(_FARMS, "piston over a row", ("PistonHarvester",), ("MC",),
               "F", "harvest by machine, replanting by hand"),
    CatalogRow(_FARMS, "sugar cane, bamboo", ("CaneFarm",), ("MC",),
               "F (tiled)", "included, hands-free"),
    CatalogRow(_FARMS, "melon, pumpkin", ("GourdFarm",), ("MC",), "F",
               "included, hands-free"),
    CatalogRow(_FARMS, "chicken cooker", ("ChickenCooker",), ("M5",), "F",
               "included"),
    CatalogRow(_FARMS, "cow and sheep farms", ("CrammingPen", "ShearStation"),
               ("M5",), "F", "breeding by hand"),
    CatalogRow(_FARMS, "honey and bee farms", ("HoneyStation",), ("M5",),
               "F for harvest; bee production S", "included"),
    CatalogRow(_FARMS, "villager trading hall", ("TradingHall",), ("M4",),
               "F for stalls; trades S", "included"),
    CatalogRow(_FARMS, "raid farm", ("RaidFarm",), ("M8",),
               "F for kill and collection; waves and trigger S unless phase "
               "5 starts a raid", "megaproject"),
    CatalogRow(_FARMS, "wither skeleton farm", ("WitherSkeletonFarm",),
               ("M8",), "F for one module; spawning S", "needs a fortress"),
    CatalogRow(_FARMS, "gold farm", ("NetherGoldFarm", "PortalGoldFarm"),
               ("M8",), "F; nether spawning S unless a nether test spawns",
               "the portal variant needs no site"),
    CatalogRow(_FARMS, "tree farm", ("TreeFarm(pistons)", "TreeFarm(tnt)"),
               ("M5", "M8"), "F", "replanting by a player"),

    CatalogRow(_FLYING, "slime and honey flying machines", ("FlyingMachine",),
               ("M6",), "F", "per admitted heading"),
    CatalogRow(_FLYING, "TNT payloads", ("Bomber",), ("M6",), "F",
               "`allow_destruction=True` and a worksite"),
    CatalogRow(_FLYING, "tunnel bores, quarries", ("TunnelBore", "Quarry"),
               ("M8",), "none until the experiment",
               "contingent on `duplication_exists`"),
    CatalogRow(_FLYING, "piston bolts", ("PistonBolt",), ("M6",), "F",
               "contingent on its own run"),
    CatalogRow(_FLYING, "piston elevators", ("PistonElevator",), ("M6",), "F",
               "included"),
    CatalogRow(_FLYING, "retractable bridges", ("RetractableBridge",),
               ("3", "M2"), "F", "included"),
    CatalogRow(_FLYING, "perimeter TNT duplicators",
               ("TntDuper", "PerimeterClearer"), ("M8",),
               "none until the experiment",
               "version-contingent exploit; your opt-in"),

    CatalogRow(_LOGIC, "repeater-loop clock", ("RepeaterClock",), ("M1",),
               "F", "included"),
    CatalogRow(_LOGIC, "daylight clock, dusk and dawn", ("DaylightClock",),
               ("M1",), "F", "included"),
    CatalogRow(_LOGIC, "T flip-flops", ("TFlipFlop (bulb; dropper)",),
               ("M1", "M3"), "F", "included"),
    CatalogRow(_LOGIC, "combination locks",
               ("CombinationLock", "FrameLock", "BookKey"), ("M3", "M7"), "F",
               "included"),
    CatalogRow(_LOGIC, "calculators", ("Calculator(4)",), ("M7",), "F",
               "included"),
    CatalogRow(_LOGIC, "7-segment displays", ("SevenSegment",), ("M7",),
               "F (tiled)", "included"),
    CatalogRow(_LOGIC, "ALU, redstone computer", ("Alu", "Computer"), ("M8",),
               "F", "megaproject"),
    CatalogRow(_LOGIC, "memory cells, T flip-flop arrays, RAM",
               ("MemoryArray", "Ram"), ("M7",), "F (tiled)", "included"),

    CatalogRow(_LIFE, "automatic lighting", ("NightLights",), ("M1",), "F",
               "included"),
    CatalogRow(_LIFE, "auto-smelters", ("SmelterArray",), ("M3",),
               "F (tiled)", "included"),
    CatalogRow(_LIFE, "water elevator", ("BubbleElevator",), ("M4",), "F",
               "included; piston elevator above"),
    CatalogRow(_LIFE, "minecart station, auto-return", ("CartStation",),
               ("M4",), "F", "included"),
    CatalogRow(_LIFE, "note block music", ("NoteSequencer",), ("M1",),
               "F for timing; sound is unobservable", "included"),
    CatalogRow(_LIFE, "fireworks displays", ("FireworkShow",), ("M3",), "F",
               "included"),
    CatalogRow(_LIFE, "concealed lighting with observers", ("SwitchedLights",),
               ("M1",), "F", "included"),
)

#: The rules the plan gives a ``read``. Doors get a ``verify`` of both
#: poses and no ``read``: a retracted door is a solid wall, so a reader
#: pointed at one closed and at the same one open would derive two rules.
READ_RULES = ("ItemSorter", "SmelterArray", "StorageHall", "CaneFarm",
              "SevenSegment", "Ram", "NoteSequencer")

#: The building blocks dropped if their first rig fails.
OPTIONAL_BLOCKS = ("ComparatorClock", "ObserverClock", "Link.torch_ladder",
                   "Link.wall_column")


class Own(NamedTuple):
    """A sample's keyword argument that is a class attribute of its rule,
    by name: ``("tune", Own("SAMPLE"))`` builds the sample with
    ``tune=NoteSequencer.SAMPLE``. :func:`samples` reads it off the class
    as it builds the sample, so the catalog names the value without
    importing the rule or spelling the value again."""

    #: The attribute's name: ``"SAMPLE"``.
    name: str


class RuleEntry(NamedTuple):
    """A rule written so far, as the probe and the writer reach it."""

    #: The class name: ``"LampSwitch"``.
    rule: str
    #: Its module under ``heaton_voxel.craft.build.machines``:
    #: ``"amenities"``.
    module: str
    #: Its verdict fixture: ``fixtures/machines/<family>.json``.
    family: str
    #: Each sample instance the probe builds, as its keyword arguments
    #: ``((keyword, value), ...)``; a value that is an :class:`Own` is the
    #: rule's class attribute of that name.
    samples: tuple
    #: As :attr:`CatalogRow.depth`.
    depth: str
    #: The :attr:`CatalogRow.requested` strings it answers; ``()`` for a
    #: slice.
    requested: tuple


#: Every rule written so far; each family phase adds its own.
RULES = (
    RuleEntry("LampSwitch", "amenities", "amenities",
              ((("casing", "minecraft:stone"),),), "F", ()),
    RuleEntry("HopperRun", "itemways", "itemways",
              ((("casing", "minecraft:stone"),),), "F", ()),
    RuleEntry("RetractableBridge", "pistons", "pistons",
              ((("span", 1), ("casing", "minecraft:stone"),
                ("deck", "minecraft:smooth_stone")),), "F",
              ("retractable bridges",)),
    RuleEntry("ItemSorter", "itemways", "sorters",
              ((("items", (SORTED_FIRST,)), ("casing", "minecraft:stone")),
               (("items", (SORTED_FIRST, SORTED_SECOND)),
                ("casing", "minecraft:stone")),
               (("items", (SORTED_FIRST, SORTED_SECOND, SORTED_THIRD)),
                ("casing", "minecraft:stone"))), "F (tiled)",
              ("item sorter, overflow, chained",)),
    RuleEntry("PistonDoor", "pistons", "doors",
              ((("width", 2), ("height", 2), ("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("piston door 2×2",)),
    RuleEntry("ObserverTap", "sensors", "sensors",
              tuple((("watching", watching), ("casing", "minecraft:stone"))
                    for watching in ("north", "up", "down")), "F", ()),
    RuleEntry("NightLights", "amenities", "lights",
              ((("lamps", 1),), (("lamps", 5),)), "F",
              ("automatic lighting",)),
    RuleEntry("SwitchedLights", "amenities", "lights",
              ((("lamps", 4), ("casing", "minecraft:stone")),), "F",
              ("concealed lighting with observers",)),
    RuleEntry("RepeaterClock", "timing", "clocks",
              ((("delays", (1, 1)), ("casing", "minecraft:stone")),
               (("delays", (4, 4)), ("casing", "minecraft:stone"))), "F",
              ("repeater-loop clock",)),
    RuleEntry("HopperClock", "itemways", "clocks",
              ((("items", 1), ("casing", "minecraft:stone")),
               (("items", 5), ("casing", "minecraft:stone"))), "F",
              ("hopper clock",)),
    RuleEntry("DaylightClock", "timing", "clocks",
              ((("casing", "minecraft:stone"),),), "F",
              ("daylight clock, dusk and dawn",)),
    RuleEntry("HatchEntrance", "hatches", "entrances",
              tuple((("width", width), ("trapdoor", trapdoor),
                     ("casing", "minecraft:stone"))
                    for width, trapdoor in
                    ((1, "minecraft:iron_trapdoor"),
                     (1, "minecraft:oak_trapdoor"),
                     (2, "minecraft:iron_trapdoor"))), "F",
              ("trapdoor and lever",)),
    RuleEntry("HiddenDoor", "hidden", "entrances",
              ((("face", "minecraft:bookshelf"),
                ("leaf", "minecraft:bookshelf"),
                ("casing", "minecraft:stone")),), "F",
              ("bookshelf door",)),
    RuleEntry("PistonDoor3", "door3", "doors3",
              ((("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("piston door 3×3",)),
    RuleEntry("CombinationLock", "locks", "locks",
              ((("casing", "minecraft:stone"),),), "F",
              ("item-frame keys", "combination locks")),
    RuleEntry("SmelterArray", "smelters", "smelters",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3)), "F (tiled)",
              ("auto-smelters",)),
    RuleEntry("CaneFarm", "canes", "canes",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3)), "F (tiled)",
              ("sugar cane, bamboo",)),
    RuleEntry("GourdFarm", "gourds", "gourds",
              tuple((("count", count), ("gourd", gourd),
                     ("casing", "minecraft:stone"))
                    for gourd in ("pumpkin", "melon")
                    for count in (1, 2, 3)), "F (tiled)",
              ("melon, pumpkin",)),
    RuleEntry("FlyingMachine", "flying", "flyers",
              tuple((("heading", heading), ("sticky", sticky),
                     ("distance", distance))
                    for heading in ("level", "up", "down")
                    for sticky in ("slime", "honey")
                    for distance in (1, 2, 3)), "F (tiled)",
              ("slime and honey flying machines",)),
    RuleEntry("SevenSegment", "displays", "displays",
              ((("casing", "minecraft:stone"),),), "F",
              ("7-segment displays",)),
    RuleEntry("JebDoor", "flush", "jebs",
              ((("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("vault and Jeb doors, repeater cascade",)),
    RuleEntry("VaultDoor", "staged", "vaults",
              ((("layers", 2), ("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("vault and Jeb doors, repeater cascade",)),
    RuleEntry("PaintingDoor", "gallery", "paintings",
              ((("casing", "minecraft:stone"),),), "F",
              ("painting door",)),
    RuleEntry("BookKey", "bookkey", "bookkeys",
              ((("casing", "minecraft:stone"),
                ("face", "minecraft:bookshelf"),
                ("leaf", "minecraft:bookshelf")),), "F",
              ("bookshelf door", "combination locks")),
    RuleEntry("TFlipFlop", "flipflops", "flipflops",
              tuple((("lamp", lamp), ("casing", "minecraft:stone"))
                    for lamp in (True, False)), "F",
              ("T flip-flops",)),
    RuleEntry("MemoryArray", "memory", "memories",
              tuple((("count", count), ("casing", "minecraft:stone"),
                     ("cell", cell))
                    for cell, counts in (("toggle", (2, 3)),
                                         ("latch", (1, 2, 3)))
                    for count in counts), "F (tiled)",
              ("memory cells, T flip-flop arrays, RAM",)),
    RuleEntry("Ram", "ram", "rams",
              ((("casing", "minecraft:stone"),),), "F",
              ("memory cells, T flip-flop arrays, RAM",)),
    RuleEntry("Calculator", "adders", "adders",
              ((("bits", 4), ("casing", "minecraft:stone")),), "F",
              ("calculators",)),
    RuleEntry("PistonElevator", "lifts", "lifts",
              tuple((("rise", rise), ("casing", "minecraft:stone"),
                     ("deck", "minecraft:smooth_stone"))
                    for rise in (1, 2, 3)), "F (tiled)",
              ("piston elevators",)),
    RuleEntry("PistonDoor4", "door4", "doors4",
              ((("casing", "minecraft:stone"),
                ("leaf", "minecraft:smooth_stone")),), "F",
              ("piston door 4×4",)),
    RuleEntry("PistonBolt", "bolts", "bolts",
              tuple((("length", length), ("casing", "minecraft:stone"))
                    for length in (8, 12, 16)), "F (tiled)",
              ("piston bolts",)),
    RuleEntry("NoteSequencer", "music", "notes",
              ((("tune", Own("SAMPLE")), ("casing", "minecraft:stone")),),
              "F for timing; sound is unobservable", ("note block music",)),
    RuleEntry("FireworkShow", "fireworks", "shows",
              ((("volleys", Own("SAMPLE")), ("casing", "minecraft:stone")),),
              "F", ("fireworks displays",)),
    RuleEntry("BambooFarm", "bamboo", "bamboos",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3, 7)), "F (tiled)",
              ("sugar cane, bamboo",)),
    RuleEntry("DropperElevator", "droppers", "droppers",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3)), "F (tiled)",
              ("water streams, item elevators",)),
    RuleEntry("PistonHarvester", "harvester", "harvesters",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3, 14)), "F (tiled)",
              ("piston over a row",)),
    RuleEntry("CartStation", "stations", "stations",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3, 12)), "F (tiled)",
              ("minecart station, auto-return",)),
    RuleEntry("TradingHall", "halls", "halls",
              tuple((("professions", ("librarian",) * stalls),
                     ("casing", "minecraft:stone"))
                    for stalls in (1, 2, 3, 8))
              + ((("professions", Own("MIXED")),
                  ("casing", "minecraft:stone")),
                 (("professions", Own("TWELVE")),
                  ("casing", "minecraft:stone"))),
              "F for stalls; trades S", ("villager trading hall",)),
    RuleEntry("UnloadStation", "unload", "unloads",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3, 12)), "F (tiled)",
              ("storage hall, unloading station",)),
    RuleEntry("StorageHall", "storage", "stores",
              tuple((("kinds", (SORTED_FIRST, SORTED_SECOND,
                                SORTED_THIRD)[:kinds]),
                     ("casing", "minecraft:stone"))
                    for kinds in (1, 2, 3)), "F (tiled)",
              ("storage hall, unloading station",)),
    RuleEntry("Bomber", "bomber", "bombers",
              tuple((("distance", distance),) for distance in (2, 3, 4)),
              "F (tiled)", ("TNT payloads",)),
    RuleEntry("ItemStream", "streams", "streams",
              tuple((("count", count), ("casing", "minecraft:stone"))
                    for count in (1, 2, 3)), "F (tiled)",
              ("water streams, item elevators",)),
    RuleEntry("BubbleLift", "bubbles", "bubbles",
              tuple((("rise", rise),) for rise in (3, 4, 5)), "F (tiled)",
              ("water streams, item elevators",)),
    RuleEntry("BubbleElevator", "shafts", "elevators",
              tuple((("rise", rise),) for rise in (3, 4, 5)), "F (tiled)",
              ("water elevator",)),
    RuleEntry("WaterHarvestField", "fields", "fields",
              ((("plant", "minecraft:wheat"),),
               (("plant", "minecraft:carrots"),),
               (("plant", "minecraft:potatoes"),)), "F",
              ("wheat, carrot, potato by water",)),
    RuleEntry("ChickenCooker", "cooker", "cookers",
              ((("casing", "minecraft:stone"),),), "F",
              ("chicken cooker",)),
    RuleEntry("CrammingPen", "pens", "pens", ((),), "F",
              ("cow and sheep farms",)),
    RuleEntry("ShearStation", "shears", "shears",
              ((("casing", "minecraft:stone"), ("shears", 1)),), "F",
              ("cow and sheep farms",)),
    RuleEntry("HoneyStation", "apiary", "apiaries", ((),),
              "F for harvest; bee production S", ("honey and bee farms",)),
    # The row's piston form; its TreeFarm(tnt) is not written and stays open.
    RuleEntry("TreeFarm", "timber", "timbers", ((),), "F", ("tree farm",)),
    RuleEntry("SpawnerGrinder", "grinder", "grinders", ((),), "Y",
              ("spawner XP farm",)),
    RuleEntry("MobTower", "mobtower", "towers", ((),), "Y",
              ("dark-room platforms",)),
    RuleEntry("IronFarm", "ironfarm", "ironworks", ((),), "Y",
              ("iron farm",)),
    # The row's overworld form; its NetherGoldFarm is not written and stays
    # open.
    RuleEntry("PortalGoldFarm", "goldfarm", "portals",
              tuple((("width", width), ("casing", "minecraft:stone"))
                    for width in (2, 3, 4, 21)), "F (tiled)",
              ("gold farm",)),
    # The row's first rule; its Computer is not written and stays open.
    RuleEntry("Alu", "alu", "alus",
              tuple((("bits", bits), ("casing", "minecraft:stone"))
                    for bits in (1, 2, 3, 8)), "F (tiled)",
              ("ALU, redstone computer",)),
)

#: A written rule's class where a row of the plan writes it under another
#: name: {class name: (rule expression, ...)}. Each expression is one a row
#: of :data:`CATALOG` holds, and each pair is needed: a request its rule's
#: entry answers is a row that holds the expression and does not name the
#: class.
ANSWERS = MappingProxyType({
    "PistonDoor3": ("PistonDoor(3,3)",),
    "PistonDoor4": ("PistonDoor(4,4)",),
    "CombinationLock": ("FrameLock",),
    "BambooFarm": ("CaneFarm",),
})


class Unproven(NamedTuple):
    """A requested rule the game has not passed, by the owner's decision."""

    #: A rule expression of a :class:`CatalogRow`.
    rule: str
    #: The date the owner decided, ISO.
    decided: str
    #: Why, in the owner's words.
    reason: str
    #: The fixture path of the last game trace.
    trace: str


#: The requested rules the game has not passed, by rule expression. Empty:
#: a row ends here only by the owner's decision.
UNPROVEN = MappingProxyType({})

#: The class name a rule expression starts with.
_LEADING = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _leading(expression: str) -> str:
    """The name a rule expression starts with: ``"TreeFarm"`` of
    ``"TreeFarm(tnt)"``."""
    found = _LEADING.match(expression)
    return found.group(0) if found else ""


def row(rule: str) -> CatalogRow:
    """The row of the catalog that names ``rule``: a rule expression as the
    plan writes it (``'HiddenDoor("bookshelf")'``), or the name it starts
    with (``"HiddenDoor"``, ``"TreeFarm"``).

    A rule that answers more than one request -- ``FrameLock``,
    ``BookKey`` -- is found at the first row that names it, in the plan's
    order; :func:`rows` lists every row. A name that starts expressions in
    more than one row (``"PistonDoor"``) is an ``NBTError`` naming them. A
    class name no row names is looked up by its first :data:`ANSWERS`
    expression, the row that writes it under another name; any other rule
    no row names is an ``NBTError``: a slice such as ``LampSwitch`` answers
    no request."""
    if not isinstance(rule, str) or not rule:
        raise NBTError(f"a catalog rule is named by a rule expression or its "
                       f"leading name, not {rule!r}")
    for found in CATALOG:
        if rule in found.rules:
            return found
    led = [(found, expression) for found in CATALOG
           for expression in found.rules if _leading(expression) == rule]
    named = list(dict.fromkeys(found for found, _ in led))
    if len(named) == 1:
        return named[0]
    if named:
        raise NBTError(f"{rule} starts {len(led)} rule expressions in "
                       f"{len(named)} rows of the catalog -- "
                       f"{', '.join(expression for _, expression in led)}: "
                       f"name the one meant")
    if rule in ANSWERS:
        return row(ANSWERS[rule][0])
    raise NBTError(f"no row of the catalog names {rule!r}: a rule expression "
                   f"or its leading name, as the plan writes it "
                   f"(catalog.rows() lists them)")


def rows(*, category: str | None = None, phase: str | None = None) -> tuple:
    """The rows of the catalog, in the plan's order: those of one of
    :data:`CATEGORIES`, those a phase of :data:`PHASES` builds, or both.
    An unknown category or phase is an ``NBTError``."""
    if category is not None and category not in CATEGORIES:
        raise NBTError(f"the catalog's categories are "
                       f"{', '.join(CATEGORIES)}, not {category!r}")
    if phase is not None and phase not in PHASES:
        raise NBTError(f"the program's phases are {', '.join(PHASES)}, not "
                       f"{phase!r}")
    return tuple(found for found in CATALOG
                 if (category is None or found.category == category)
                 and (phase is None or phase in found.phases))


def rule_class(entry: RuleEntry) -> type:
    """The class a :class:`RuleEntry` names, imported from its module under
    this package when asked, never before. An ``NBTError`` names a module
    that is not there or a class it does not hold; a module that is there
    and fails to import raises as it fails."""
    if not isinstance(entry, RuleEntry):
        raise NBTError(f"a rule is looked up by its catalog.RuleEntry, not "
                       f"{entry!r}")
    if not isinstance(entry.module, str) or not entry.module.isidentifier():
        raise NBTError(f"rule {entry.rule!r} names its module by a module "
                       f"name under {__package__}, not {entry.module!r}")
    name = f"{__package__}.{entry.module}"
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name != name:
            raise
        raise NBTError(f"rule {entry.rule!r} lives in {name}, which is not "
                       f"there") from None
    found = getattr(module, entry.rule, None) \
        if isinstance(entry.rule, str) else None
    if not isinstance(found, type):
        raise NBTError(f"rule {entry.rule!r} is no class of {name}")
    return found


def samples(entry: RuleEntry) -> tuple:
    """Each sample instance of a :class:`RuleEntry`'s rule, built from its
    keyword arguments, in the entry's order, each :class:`Own` among them
    read off the rule's class. An ``NBTError`` names an :class:`Own` that
    is no public data attribute of the class: one it does not hold, a
    private name, or a method, a class or a descriptor."""
    rule = rule_class(entry)
    return tuple(rule(**{keyword: _own(entry, rule, value)
                         for keyword, value in sample})
                 for sample in entry.samples)


def _own(entry: RuleEntry, rule: type, value):
    """``value`` as a sample of ``rule`` is built with it: an
    :class:`Own`'s attribute of the class, anything else as it is. The
    attribute must be a public name holding data, so a method, a nested
    class, a slot or a property is refused here, naming the entry, rather
    than handed to the rule to refuse in its own words."""
    if not isinstance(value, Own):
        return value
    name = value.name
    if not isinstance(name, str) or not name.isidentifier() \
            or not hasattr(rule, name):
        raise NBTError(f"rule {entry.rule!r} names a sample value "
                       f"{value!r}, which is no attribute of its class")
    found = getattr(rule, name)
    if name.startswith("_") or callable(found) \
            or hasattr(type(found), "__get__"):
        raise NBTError(f"rule {entry.rule!r} names a sample value "
                       f"{value!r}, which is no public data attribute of "
                       f"its class")
    return found
