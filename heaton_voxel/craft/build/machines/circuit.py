"""Circuits: a machine's parts, the ports it is met by, the nets its signal
must reach and the space it keeps clear, as one value.

A :class:`Circuit` gathers :class:`~.parts.Part` values -- each one cell,
named by what it does -- into a machine in its own coordinates: local
``(across, up, out)``, as a :class:`~heaton_voxel.craft.geometry.Frame`'s
identity takes them, across +x, up +y and out +z. ``up=0`` is the cell the
machine's feet stand in, and ``up=-1`` its floor course, which a machine,
unlike a piece of furniture, may write. Beside its cells a circuit
declares:

* its **ports** (:class:`Port`): where a player or another machine meets
  it -- a cell of the circuit, the face of that cell the outside meets it
  by, what goes through there (:data:`PORT_KINDS`), and for a port worked
  by hand (:data:`HAND`) the floor block a player stands on to work it;
* its **nets** (:class:`Net`), each of a kind (:data:`NET_KINDS`), where
  what it carries starts and what it must reach: for a signal net the
  cells its signal starts from -- a signal source, or the cell of an in
  port -- the cells it must reach while one of them is on, and the least
  strength they must reach, if any; for an items net the containers its
  items start from -- or the cell of an ``item_in`` port -- and the
  containers they must reach, each one a hopper's route runs through
  (:data:`~heaton_voxel.craft.redstone.ROUTED_CONTAINERS`);
* its **volume**: the cells it keeps clear, each for one of
  :data:`VOLUMES`;
* its **strokes** (:class:`Stroke`): for a piston of it, the cells whose
  blocks its extension pushes one cell on, and whether its retraction
  brings them back;
* its **flights** (:class:`Flight`): for a flying machine, the travels of
  one cycle of its engine, the step each cycle carries its blocks on, how
  many cycles to its stop, and the hand port that starts it;
* its **growth** (``grows``): for a cell it keeps clear or one of its own
  blocks, the blocks that may stand there besides what the rule lays, by
  block id whatever their properties -- the cane that grows into a farm's
  clear cells, the attached stem the game swaps a stem for, a crop's
  own plant in its cell (:meth:`~.parts.Part.crop`), and a sapling and its
  tree's log in a sapling's (:meth:`~.parts.Part.sapling`), which the
  circuit names itself;
* its **tiles** (:class:`Tiles`): the copies of one unit it is made of,
  each a step on from the last, between a head and a tail.

**Growth and tiles are intent** too, as a stroke is: no layout text and
no layout digest reads either. A circuit holds its growth, as it is made,
to its own cells -- each a cell of its blocks or of its volume, each block
one the game has and one that keeps no block entity -- and its tiles to
what they say: every copy ``k`` holds, cell for cell, what copy 0 holds --
each part's kind and its state as the part was given it, never as settled,
since a dust's shape at a row's end is the end's; what its block entity
holds, each stack of an item the tiles name (``Tiles.items``) said as
``~`` and its stack size, so two units holding different items of that
class are one unit; each entity likewise; the volume kind; the growth.
:meth:`Circuit.tiling_text` writes the tiling -- the step, then the head,
the unit and the tail, the tail less ``(count - 1)`` steps -- so its text
is one at every count, and :meth:`Circuit.tiling_digest` and
:meth:`Circuit.placed_tiling_digest` are what a tiled verdict is pinned to.

**A stroke is intent**, as a port, a net and the volume are: no layout
text and no digest reads one. A circuit holds each stroke, as it is made,
to its own cells alone -- every cell its extension enters is a cell it
moves, one the volume keeps clear for ``sweep`` or a crop's, which the
stroke cuts (:meth:`Circuit.cuts`), and it moves no more than a piston
pushes -- and asks nothing of whether the game would move
those blocks, which is the writer's check against the motion model. A
piston with no stroke is allowed, and said: a circuit read off a world or
a file cannot know its strokes. :meth:`Circuit.pose` is the geometry of a
stroke out -- the base extended, its arm before it and each block it moves
one cell on -- and no model of the game's.

**A flight is intent** too, as a stroke is: no layout text and no digest
reads one. A circuit holds each flight, as it is made, to its own cells
alone: what a flight from rest carries is blocks of the circuit, and one
started ``after`` another carries what that one carried from where it
ends; every carried cell ``k`` steps on, ``k`` 1 to its cycles, is a
carried cell or a volume cell kept for ``flight``; every travel of its
cycle is made by a carried piston, where the cycle has moved it -- the
first before anything has moved, each later one at its start cell or a
step on from it; a ``"drop"`` or a ``"retract"`` follows an ``"extend"``
of the same piston; and its port is a hand port. Nothing here asks
whether the game flies it: that is the writer's check, against the motion
model, and the game's runs. :meth:`Circuit.flight_pose` is the geometry
of a flight ``k`` cycles along, and a circuit declaring a flight is
:attr:`~Circuit.destructive`, as is one holding a charge
(:meth:`~.parts.Part.tnt`). A flight may **spend** a charge it carries
(:attr:`Flight.spends`): its last cycle leaves the charge primed, so its
last pose holds no block where the charge landed, no flight after it
carries one, and the circuit needs that cell to fall from
(``("fall", cell)`` among :attr:`~Circuit.needs`).

**Its shelled form** (:meth:`Circuit.shelled`) is the bench's alone: a
circuit holding a charge inside a hollow box of obsidian, reaching
:data:`SHELL_SHAFT` cells under its lowest fall cell, so what a charge
does stays the case's. No Builder writes one.

**A bin, and pens.** A track of one rail whose cart is a hopper cart is a
**bin** (:attr:`Circuit.bins`): nothing travels on it, so it claims no cell
over its rail -- a slab or turf may stand there, which the cart takes what lies
on through -- and what its cart holds is play, the harvest it gathers. A chest
cart on one rail, and a hopper cart on a track of two rails or more, is a track
as any is, claiming the cell over every rail. A circuit's **pens** (``pens``,
``{cell: entity type}``) are intent, as its growth is: the cells where the
owner's own animals of a kind stand -- a mob no layout holds, brought by the
owner -- each a cell it puts a block in or keeps clear, a villager among them
where the circuit lays none of its own, since a stall is for a villager that
stays in one cell and a pen for those that walk a room; no digest reads them,
and a schematic carries them as ``Pens`` only where a circuit declares some.
Its **turf** (:meth:`~.parts.Part.turf`) is a grass block to every digest, and
a schematic names its cells as ``Turf`` only where a circuit holds some, so one
read back with its intent knows its turf again; read off a world, or a
schematic without its intent, a grass block is a plain block.

**A spawner, and catches.** Two more intents, which no digest reads and a
schematic carries, as ``Spawners`` and ``Catches``, only where a circuit
declares some. Its **spawners** (``spawners``, ``{cell: (entity type,
...)}``) are cells it neither lays nor keeps clear, where a spawner of one
of those kinds must already stand: the world's, so a write leaves the cell
as it is, and the circuit needs it there (``("spawner", cell)`` among
:attr:`~Circuit.needs`). Its **catches** (``catches``, cells) are where its
own work brings monsters -- each a cell it keeps clear, lays as water, or a
hopper's, in whose bowl a mob stands, or a portal's -- so a monster found
there is the machine at work, and one anywhere else is not. What its catches
hold is :data:`~.ecology.MONSTERS`, or, where the circuit names them, its
**quarry** (``quarry``, entity types): an iron farm's golems, a portal's
piglins.

**Where golems are summoned.** A circuit that pens villagers may say which
feet cells they may summon an iron golem into, its **summons** (``summons``,
cells), and is held to it as it is made: over its own cells alone they are
every floor the game's rule finds and no other
(:func:`~.ecology.golem_floors`), so a wall top nobody thought of is refused
by its cell. What the world adds round it is the writer's to judge, at each
``("golems", cell)`` need, one for each cell it pens a villager in. Quarry
and summons are intent as its catches are: no digest reads either, and a
schematic carries them, as ``Quarry`` and ``Summons``, only where a circuit
declares some.

**A port nobody walks to.** A hand port names the floor block a player
stands on to work it, or says nobody walks to it, ``walked=False``, with
no stand: a lever left hanging in the air at a flying machine's top dock.
The writer's walk leaves such a port out and says so.

**What its blocks hold, and what stands in it.** A part whose block keeps
a block entity carries its contents -- what a hopper, a chest or a furnace
holds, the signal a comparator gives, the book a lectern holds open at a
page -- and an entity part puts an item
frame, a painting or a minecart in a cell of its own and writes no block
there. A
circuit keeps both, :attr:`~Circuit.block_entities` and
:attr:`~Circuit.occupants`, and holds each entity to what the game asks of
the circuit's own blocks round it: its cell clear of the circuit's blocks
and volume; a frame hung on a block of the circuit that is solid
(``BlockState.isSolid``, the generated facts' ``solid``), or on the side of
a repeater or a comparator, with no block of the circuit rising into the
frame's cell to meet it -- a fence, a wall or a shut gate under the frame
stands half a block into that cell, and ``ItemFrame.survives`` drops a
frame a block's collision meets before it asks what the frame hangs on
(javap 26.3); a painting, one block square, hung as a frame is on a side
of the compass, held the same two ways, since ``HangingEntity.survives``
asks the same of it -- nothing colliding in its box, and every block of
its support box, the one cell behind it, solid or a repeater or a
comparator; a cart on a block of the circuit whose collision ends at the
top of its cell, so the cart rests where it is written, at the floor of
its own. A circuit sees its own cells alone: what the world stands round
it is not the circuit's to judge.

**A bed whole, and a portal framed.** Two blocks the game keeps only with
the rest of what they are part of, held over the circuit's own cells as it
is made. Each half of a bed has its other half, of its block and facing its
way, on the side the bed says (:func:`_beds`): the game makes air of a half
whose other is gone (``AbstractBedBlock.updateShape``, javap 26.4.1). And
each sheet of portal cells is one whole rectangle, 2 to 21 wide and 3 to 21
high, in a frame of the circuit's own obsidian
(:data:`~.ecology.PORTAL_FRAME`), its four corners among it
(:func:`_portals`): the game makes air of a portal's cell at a change on
its plane unless its frame is complete (``NetherPortalBlock.updateShape``).
Who sleeps in a bed is play: a red bed read ``occupied`` is the bed a rule
lays, empty.

**What its neighbors decide, a circuit settles over itself alone.** A
fence's, a wall's, a pane's and bars' sides, iron or copper, a wall's
post, a gate's ``in_wall`` and a stair's corner shape are what the game's
block update derives from the neighbors, and a circuit settles each by the
lower tier's own rule -- :func:`~heaton_voxel.connect.connect_blocks`'s,
in its order, top down, then out, then across, again until a pass changes
nothing -- reading every cell outside it as air. So ``finish()``'s connect
pass finds nothing of the circuit's own to change. A dust's sides and
power are the game's wire rule's (:mod:`heaton_voxel.craft.redstone`),
settled over the circuit alone in the same way once the shapes are: each
dust's four sides as the rule derives them -- a dot only where its part
was made one and nothing joins it, which a dot something joins is refused
for -- and then the one power every dust comes to with every other cell as
declared, each block entity holding what its part declares: a comparator
gives the output its contents hold, so dust beside one settles to it. So a
circuit is never written with the provisional cross or dot its part
carries, which the game would redraw at its first block update.
``powered``, ``lit``, ``locked``, ``enabled``, ``triggered`` and a
comparator's output stay as each part declared them: they are the rest
values a rule states, and the writer's rest check judges them.

**Placed**, a circuit is a rule laid in the world, as a piece of furniture
is laid: :meth:`Circuit.at` stands it on a floor block unturned, and
:meth:`Circuit.turned` lays it by a frame whose origin is the floor block
under local ``(0, 0, 0)``, local ``(a, u, o)`` landing on ``frame.cell(a,
u, o)`` one row up and every state turned with it, then made canonical. A
placed circuit answers in world cells: :meth:`~Circuit.world_cells`,
:meth:`~Circuit.world_block_entities`, :meth:`~Circuit.world_entities`,
:meth:`~Circuit.world_ports`, :meth:`~Circuit.world_nets`,
:meth:`~Circuit.world_needs` (the sky over each daylight detector, the
fall under each cell a flight spends a charge in, the light at each
crop on farmland, the box round each lava source, and the spawner at each
cell that must hold one),
:meth:`~Circuit.claim`, :meth:`~Circuit.box`. Placing turns an entity's
side with the cells -- an item frame's or a painting's ``on`` by the
frame's heading --
and never what anything holds: neither a container's contents nor how far
an item frame turns its item (``HangingEntity.rotate`` and ``mirror`` turn
a hanging entity's direction alone, and ``ItemFrame`` overrides neither,
javap 26.3).

**Composed**, before it is placed: :meth:`~Circuit.mirrored` is the other
hand, :meth:`~Circuit.moved` the same rule shifted, :meth:`~Circuit.joined`
several circuits as one -- out ports met face to face with in ports of
their kind, and the nets either side made one -- :meth:`~Circuit.tiled` a
unit repeated, each copy's out port meeting the next copy's in port, and
:meth:`~Circuit.relabeled` its ports and nets renamed. Each settles afresh,
so dust and shapes at a seam join as the game would join them.

**As a schematic** (:meth:`~Circuit.to_schematic`) a circuit is its box of
cells, its volume and every cell an entity of it stands or hangs in as
air, and every other cell a structure void, which a paste and the game's
structure placement leave as the world has it. Each block entity is what
its contents store at the schematic's DataVersion, and each entity what
its occupant stores at its cell there, under a placeholder ``UUID`` that a
paste replaces with a fresh one. Its offset lays it as the circuit places
it, and its metadata carries its intent -- name, casing and the role each
casing cell names, volume, ports, nets, strokes and flights -- which
:meth:`~Circuit.from_schematic` takes back while the cells and offset are
the ones written. :meth:`~Circuit.read` takes the machine
standing in a world box as its circuit, and refuses one whose dust does
not stand as the wire rule derives it over the box: a cut connection, a
moved cell, dust written with no block update. Both read what a block
entity or an entity holds as the game reads it
(:meth:`~heaton_voxel.craft.contents.Contents.read`,
:meth:`~heaton_voxel.craft.contents.Occupant.read`), each at the
DataVersion it is stored at -- the schematic's own, or in a world the
chunk's that stores it -- and refuse what no part holds: a value read raw,
a block entity under a block that keeps none of its type, one stored at a
DataVersion nothing was read from the game at, two entities in one cell.

**Its digests** are what a verdict is pinned to, each the sha256 of a text
:mod:`.layout` writes: :meth:`Circuit.layout_digest`, of the rule's own
cells, the same placed or unplaced; :meth:`Circuit.placed_digest`, of the
layout as placed -- what a structure in the game is; and
:meth:`Circuit.class_digest`, with each casing cell said as its facts class
(:func:`casing_class`), so a casing swapped for a block the generated facts
cannot tell from it keeps the class digest and moves the layout one;
:meth:`Circuit.placed_class_digest` is the class text of the layout as
placed, to the class digest what the placed digest is to the layout one.
A casing cell's role (:attr:`Circuit.roles`) is in none of these texts: it says
what the casing must be, which :mod:`.casing` holds the block to as the circuit
is made, and the game is never asked it; nor is a stroke in any of them. A
circuit holding block entities or entities is written in the layout's format 2,
a line for each after its cells: a block entity's type and the canonical text
of its contents, an entity's type, the side of its cell a frame or a painting
hangs on (``-`` for a cart) and the canonical text of the occupant -- what
each is meant to hold, never the bytes a game version renders from it. With
neither, the text is format 1's, byte for byte.

**In words and as text**, :meth:`Circuit.describe` says a circuit one fact
a line, and :meth:`Circuit.text` draws one row of it alone as
:func:`~heaton_voxel.craft.render.machine_text` draws a world, two
characters a cell: what stands in each and which way it points, the signal
each shows, or what would change at its next update.

Immutable and hashable, as every rule value in craft is: two circuits are
equal when their names, settled cells, casing, roles, volume, ports, nets,
strokes, flights, block entities, occupants and frames are, and how one
was made -- joined, tiled, read -- is history, not value. A copy is the
circuit itself, and a pickle rebuilds it through its constructor.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import BlockState
from ....connect import _derived_state
from ....connect_faces import full_sides
from ....nbt import (NBTError, TAG_COMPOUND, TAG_END, TAG_INT_ARRAY,
                     TAG_STRING, TagByte, TagCompound, TagInt, TagIntArray,
                     TagList, TagString)
from ....schem import Schematic
from ....schem.structure import STRUCTURE_VOID
from ....snbt import to_snbt
from ....wall_cover import wall_cover
from ...block_facts import (analog_of, block_entity_of, classes_of, FACES,
                            facts, footing, holds_fluid, holds_water,
                            in_heightmap, instrument_of, MAX_PUSH_DEPTH,
                            mechanics, works_above_note_block)
from ...block_registry import (BLOCK_IDS, FALLS, FLUIDS, properties_of,
                               WATER_FLUIDS)
from ...blockinfo import check_state, is_natural_ground, is_vegetation
from ...contents import (Contents, ENTITY_KINDS, entity_version_fault,
                         kind_of, LIVESTOCK, noun, Occupant, version_fault)
from ...errors import Refused
from ...geometry import CLOCKWISE, Frame
from ...iteminfo import check_entity, check_item, stack_size
from ...redstone import ROUTED_CONTAINERS
from ..._plan import PlanView
from .._common import _derived, _empty
from .casing import ROLES, unfit as _unfit_as
from .ecology import golem_floors, MONSTERS, PORTAL_FRAME
from .layout import (CONTENTS_FORMAT, LAYOUT_FORMAT, layout_digest,
                     layout_format, layout_text, state_text)
from .parts import (_bare, _BED_COLORS, _bed_colors_said, _BED_HALVES,
                    _CART_WORDS, _cell, _contents_part,
                    _entity_part, _inferred, _keeper, _LAVA, _LAVA_SOURCE,
                    _planted, _PORTAL, _rebuilt_part, _stacks_said,
                    _TURF_STATE,
                    _WATER, Part, PART_KINDS)
from .stock import VILLAGER

__all__ = ["Circuit", "Flight", "Found", "HAND", "Joined", "LAYOUT_FORMAT",
           "Net", "NET_KINDS", "Port", "PORT_KINDS", "Stroke", "Tiled",
           "Tiles", "Track", "VOLUMES", "casing_class", "casing_members"]

#: The minecarts' entity types: what a circuit stands on a rail part, in
#: the rail's own cell.
_CART_KINDS = frozenset(_CART_WORDS)

#: What a claim keeps clear: the cell over every rail of a track, and the
#: cell over each villager in its stall.
_CLAIMED = "access"

#: A hopper cart's entity type, read off the contents value so that no
#: entity id is spelled here: the cart of a bin (:func:`_is_bin`).
_HOPPER_CART = Occupant.minecart("hopper").kind

#: The entity types a part of a circuit puts in a cell, by id, in the
#: order of their ids -- the minecarts, the two item frames, a painting and
#: a villager: every kind an occupant is but the owner's animals
#: (:data:`~heaton_voxel.craft.contents.LIVESTOCK`), which a scenario
#: spawns and a pen holds (:attr:`Circuit.pens`), and which no part lays.
#: No pen holds one, since each is the rule's own, never the owner's stock --
#: but a villager, in a circuit that lays none (:func:`_penned`) -- and a
#: reader refuses any other entity (:func:`_entity_read`).
_PART_ENTITIES = tuple(kind for kind in ENTITY_KINDS if kind not in LIVESTOCK)

#: The kinds of part a cell monsters are brought into may hold
#: (:attr:`Circuit.catches`): still or flowing water, a hopper, in whose
#: bowl a mob stands, and a portal, which makes them.
_CATCHING = frozenset(("water", "stream", "hopper", "portal"))

#: What goes through a port: power in or out, items in or out, entities in
#: or out, or a player's hand.
PORT_KINDS = ("power_in", "power_out", "item_in", "item_out",
              "entity_in", "entity_out", "hand")

#: A port used by hand -- a lever pulled, a button pressed, a chest reached
#: -- whose :attr:`Port.stand` is the floor block a player stands on.
HAND = "hand"

#: What a cell of a circuit's volume is kept clear for: ``sweep`` a piston
#: moves through, ``drop`` a mob falls through, ``flight`` a flying machine
#: travels, ``flow`` water runs into, ``access`` a player stands or reaches
#: in, ``spawn`` a mob spawns in, and ``clear`` kept empty for a reason not
#: said (what an air cell of a schematic is read as).
VOLUMES = ("sweep", "drop", "flight", "flow", "access", "spawn", "clear")

#: What a travel of a flight's cycle is: a piston's ``extend``; a ``drop``,
#: its return while its own extension is still under way, which takes its
#: arm and leaves what it pushed; or a ``retract``, its ordinary return.
TRAVELS = ("extend", "drop", "retract")

#: What a net carries: ``signal``, the power its sources give, which must
#: reach its sinks while one of them is on; or ``items``, which must reach
#: its sinks' containers from its sources' along the hoppers' routes.
NET_KINDS = ("signal", "items")

#: The words a class text's header puts before its format: a layout text
#: with each casing cell said as its class, in the format its layout is.
_CLASS_WORDS = "heaton-voxel circuit class"

#: The first line of a tiling text (:meth:`Circuit.tiling_text`). A change
#: to what the text holds is a new number, and every tiling pinned to the
#: old one runs again.
_TILING_HEADER = "heaton-voxel circuit tiling 1"

#: The ``item_in`` port's kind: the one port an items net may start at.
_ITEM_IN = "item_in"

#: What a container an items net starts or ends at is, by the classes a
#: hopper's route runs through, said in its refusal.
_ROUTED_SAID = "a hopper, a chest, a barrel, a dropper or a dispenser"

#: The local step across each face: across is +x, up +y and out +z, so
#: south is +out.
_STEP = MappingProxyType({
    "down": (0, -1, 0), "up": (0, 1, 0),
    "north": (0, 0, -1), "south": (0, 0, 1),
    "west": (-1, 0, 0), "east": (1, 0, 0),
})

#: Redstone dust, whose sides and power the wire rule settles.
_WIRE = "minecraft:redstone_wire"

#: A dust's four sides.
_SIDES = ("north", "south", "east", "west")

#: What a cell outside the circuit reads as while it settles: the circuit
#: alone in empty space, as the game's test server judges a structure.
_OUTSIDE = BlockState("minecraft:air")

#: A connection pass that has not settled after this many rounds is no
#: rule this tier has: a second pass takes what read a stair before the
#: stair was settled, and a third changes nothing.
_PASSES = 4

#: What a part's count is said as in :meth:`Circuit.describe`, singular and
#: plural, for the kinds counted by kind: every one of :data:`PART_KINDS` but
#: ``block``, ``dust`` and ``found``, which are said in words of their own. A
#: bed's and a portal's part is one cell of it, and is said so.
_KIND_WORDS = {
    "repeater": ("repeater", "repeaters"),
    "torch": ("torch", "torches"),
    "lever": ("lever", "levers"),
    "button": ("button", "buttons"),
    "plate": ("plate", "plates"),
    "lamp": ("lamp", "lamps"),
    "hopper": ("hopper", "hoppers"),
    "dropper": ("dropper", "droppers"),
    "dispenser": ("dispenser", "dispensers"),
    "chest": ("chest", "chests"),
    "barrel": ("barrel", "barrels"),
    "furnace": ("furnace", "furnaces"),
    "comparator": ("comparator", "comparators"),
    "frame": ("frame", "frames"),
    "cart": ("cart", "carts"),
    "painting": ("painting", "paintings"),
    "piston": ("piston", "pistons"),
    "slime": ("slime block", "slime blocks"),
    "honey": ("honey block", "honey blocks"),
    "observer": ("observer", "observers"),
    "detector": ("daylight detector", "daylight detectors"),
    "trapdoor": ("trapdoor", "trapdoors"),
    "water": ("water source", "water sources"),
    "lectern": ("lectern", "lecterns"),
    "bulb": ("copper bulb", "copper bulbs"),
    "note": ("note block", "note blocks"),
    "crop": ("crop", "crops"),
    "rail": ("rail", "rails"),
    "villager": ("villager", "villagers"),
    "tnt": ("TNT", "TNT"),
    "stream": ("stream cell", "stream cells"),
    "bubbles": ("bubble column", "bubble columns"),
    "lava": ("lava source", "lava sources"),
    "turf": ("turf block", "turf blocks"),
    "hive": ("beehive", "beehives"),
    "sapling": ("sapling", "saplings"),
    "bed": ("bed half", "bed halves"),
    "portal": ("portal cell", "portal cells"),
}

#: Every bed the game has, by the class whose ``updateShape`` takes a lone
#: half away -- the sixteen colors, ``BedBlock``, and the straw bed,
#: ``StrawBedBlock``, which is no color of it (javap 26.4.1): the blocks a
#: circuit holds only whole (:func:`_beds`).
_BED_BLOCKS = frozenset(block for block in BLOCK_IDS
                        if "AbstractBedBlock" in classes_of(block))

#: How wide and how high the game lets a portal stand, cells of the sheet
#: inside its frame (``PortalShape``'s ``MIN_WIDTH`` to ``MAX_HEIGHT``, javap
#: 26.4.1).
_PORTAL_WIDTHS = (2, 21)
_PORTAL_HEIGHTS = (3, 21)

#: The local step along a portal's sheet, by its ``axis``: across for ``x``
#: and out for ``z``.
_PORTAL_ALONG = MappingProxyType({"x": (1, 0, 0), "z": (0, 0, 1)})

#: The memo entries that do not depend on where a circuit is placed, which
#: a placed copy keeps.
_UNPLACED_MEMO = frozenset(("layout_text", "layout_digest", "class_text",
                            "class_digest", "tiling_text", "tiling_digest"))

#: What leaving an argument of :meth:`Circuit._copy` out keeps.
_KEEP = object()

#: The frame a circuit is mirrored by: the identity's other hand, every
#: cell ``(-a, u, o)``.
_MIRROR = Frame((0, 0, 0), "south", mirrored=True)

#: Each out port's kind, and the in port's it meets.
_MEETS = MappingProxyType({"power_out": "power_in", "item_out": "item_in",
                           "entity_out": "entity_in"})

#: A piston's and a sticky piston's own class: the block a stroke is a
#: piston's by.
_PISTON_BASE = "PistonBaseBlock"

#: A piston's arm, which stands before its piston while it is out.
_ARM = "minecraft:piston_head"

#: The two pistons, by the ``type`` of the arm each puts out.
_ARM_TYPES = MappingProxyType({"minecraft:piston": "normal",
                               "minecraft:sticky_piston": "sticky"})

#: How many cells a shelled circuit's box (:meth:`Circuit.shelled`) reaches
#: under its lowest fall cell: the cells of air a spent charge falls through
#: before the shell's floor, counted from the cell it falls from, never from
#: the claim's lowest cell -- 3, which the bench's runs stood the bomber's
#: charge over (group 11's ``bomb1`` and ``bomb2``), its fuse repeater's
#: obsidian a cell under the charge's level standing within them.
SHELL_SHAFT = 3

#: The block a shelled circuit's walls are of: obsidian, which no blast of
#: a charge breaks and the probe's rule for an explosive case asks
#: (``probe_machines.unshelled``).
_SHELL_BLOCK = "minecraft:obsidian"

#: The block :meth:`~.parts.Part.tnt` writes: a charge.
_TNT = "minecraft:tnt"

#: A hopper's own class: what takes from a container cart over it.
_HOPPER = "HopperBlock"

#: Each face's opposite.
_FACING_BACK = MappingProxyType({
    "down": "up", "up": "down", "north": "south", "south": "north",
    "west": "east", "east": "west",
})


class Port(NamedTuple):
    """Where a player or another machine meets a circuit."""

    #: Its name, unique in its circuit.
    name: str
    #: A cell of the circuit: one it puts a block in, or one an entity of
    #: it stands or hangs in.
    cell: tuple
    #: The face of ``cell`` the outside meets it by, one of the six.
    face: str
    #: What goes through there, one of :data:`PORT_KINDS`.
    kind: str
    #: For a hand port, the floor block a player stands on to work it;
    #: None for none.
    stand: tuple | None = None
    #: Whether a player walks to it: False only for a hand port with no
    #: stand, which the writer's walk leaves out and names.
    walked: bool = True


class Net(NamedTuple):
    """A signal, or items, a circuit declares: where it starts and what it
    must reach. Cells only, so a net can be read as plain tuples."""

    #: Its name, unique in its circuit.
    name: str
    #: The cells it starts from: for a signal net each a signal source, or
    #: the cell of an in port; for an items net each a container a hopper's
    #: route runs through, or the cell of an ``item_in`` port.
    sources: tuple
    #: The cells it must reach: for a signal net the cells that must be
    #: powered while a source is on; for an items net the containers its
    #: items must come to.
    sinks: tuple
    #: The least strength every sink must reach, 1 to 15; None for any, and
    #: always None for an items net, which carries no strength.
    level: int | None = None
    #: What it carries, one of :data:`NET_KINDS`.
    kind: str = "signal"


class Stroke(NamedTuple):
    """What a circuit declares of one of its pistons: the blocks its
    extension pushes one cell on, and whether its retraction brings them
    back. Intent alone: no layout text and no digest reads one. Cells
    only, so a stroke can be read as plain tuples."""

    #: Its name, unique among its circuit's strokes.
    name: str
    #: The cell of a piston of the circuit, whose stroke this is.
    piston: tuple
    #: The cells whose blocks its extension pushes one cell on, each a
    #: block of the circuit; ``()`` where it pushes nothing.
    moves: tuple = ()
    #: Whether its retraction brings every one of them back, as only a
    #: sticky piston pulls.
    returns: bool = True


class Flight(NamedTuple):
    """What a circuit declares of a flying machine's flight: the travels of
    one cycle of its engine, in order, the step each cycle carries its
    blocks on, how many cycles until its stop holds it, and the hand port
    whose use starts it. Intent alone: no layout text and no digest reads
    one. Cells only, so a flight can be read as plain tuples."""

    #: Its name, unique among its circuit's flights: ``"out"``, ``"back"``.
    name: str
    #: The hand port whose use starts it.
    port: str
    #: ``((piston cell, travel), ...)``: each travel of one cycle in order,
    #: one of :data:`TRAVELS`, each cell where that piston stands when its
    #: travel is made in the flight's first cycle.
    cycle: tuple
    #: A unit step, one block along one axis: where one cycle leaves every
    #: block it carries.
    step: tuple
    #: How many cycles until the stop holds it, 1 or more.
    cycles: int
    #: The cells of the blocks it carries, at its start: block cells of the
    #: circuit for a flight from rest; ``()`` for one started ``after``
    #: another, which carries what that one carried.
    carries: tuple = ()
    #: The flight declared before it that it starts from the end of; None
    #: for a flight from rest.
    after: str | None = None
    #: The rest cells of carried charges (:meth:`~.parts.Part.tnt`) that
    #: its last cycle leaves primed, which no later pose holds: ``()`` for
    #: a flight that spends nothing.
    spends: tuple = ()


class Tiles(NamedTuple):
    """What a circuit declares of the copies of one unit it is made of:
    copy ``k`` is copy 0 moved ``k`` steps, between a head that stands
    once and a tail that moves on with the count. Intent alone: no layout
    text and no layout digest reads it, and the circuit holds every copy to
    copy 0 as it is made. Cells only, so tiles can be read as plain
    tuples."""

    #: How many copies, 1 or more.
    count: int
    #: The local step from one copy to the next, three whole numbers, not
    #: all 0.
    step: tuple
    #: The cells of copy 0: each a cell a part of the circuit writes, an
    #: entity of it stands or hangs in, or it keeps clear.
    unit: tuple
    #: The cells that move on with the count, after the last copy; every
    #: cell of the circuit in no copy and not in the tail is the head.
    tail: tuple = ()
    #: The item ids of one class: a stack of any of them in a unit is said
    #: as ``~`` and its stack size, so units that hold different ones are
    #: one unit.
    items: tuple = ()


class Track(NamedTuple):
    """A cart's track, derived from a circuit's parts and never declared:
    the run of rail parts joined through the cell a cart stands in, each
    rail joined to the next by the sides both name, and its stops, the
    run's dead ends -- a rail joined to fewer than two others. A cart rests
    at a stop, so a track's cart is at one of them. In the circuit's own
    cells, or a placed circuit's world cells (:meth:`Circuit.world_tracks`).
    Nothing of it is written into a schematic: a circuit read back derives
    it again from its parts.

    A stop is a dead end of the circuit's own flat rail parts and nothing
    more: a rail beyond it that is no such part -- a sloping rail, an
    activator or detector rail, kept as found -- or a rail that does not
    name the side back, is no rail of the track, though a cart in the game
    may run on onto it. What stands beyond a stop is the rule's to block,
    as a block of its casing does."""

    #: The cell its cart rests in, a stop of the track.
    cart: tuple
    #: Every rail of the run, in order from the cart's stop to the other.
    rails: tuple
    #: The run's dead ends, the cart's first: two cells, or one where the
    #: track is one rail.
    stops: tuple


class Joined(NamedTuple):
    """How a joined circuit was made: its members and how they met."""

    #: The unplaced member circuits, in the order they were joined.
    members: tuple
    #: ``((out port, in port), ...)`` as given, sorted.
    connect: tuple


class Tiled(NamedTuple):
    """How a tiled circuit was made: one unit, repeated."""

    #: The unplaced circuit repeated.
    unit: "Circuit"
    #: How many copies.
    count: int
    #: The local step from one copy to the next.
    step: tuple
    #: ``((out port, in port), ...)`` of the unit met copy to copy, sorted.
    chain: tuple


class Found(NamedTuple):
    """How a circuit read off a world or a file was made: where it was
    read, and what of a schematic's intent came with it."""

    #: ``"the world box (x0, y0, z0)..(x1, y1, z1)"``, ``"a structure
    #: file"`` or ``"a schematic"``.
    source: str
    #: What a schematic's metadata gave the circuit, in this order: its
    #: ``"name"`` (where no ``name=`` was given), and its ``"casing"``,
    #: ``"roles"``, ``"volume"``, ``"ports"``, ``"nets"``, ``"strokes"``,
    #: ``"flights"`` and ``"shell"``, each where it holds one;
    #: ``()`` where nothing came, as from a world, a structure file or a
    #: schematic read for its cells alone.
    taken: tuple = ()


# --------------------------------------------------------------------------
# The facts class of a casing
# --------------------------------------------------------------------------

#: Fingerprints by canonical state, ``(name, properties in name order)``.
_FINGERPRINTS: dict = {}


def _record(name: str, properties: dict) -> list:
    """Every generated record of ``name[properties]``, a complete
    canonical state: what two blocks must agree on, all of it, for one to
    stand in for the other as casing."""
    return [
        "facts", list(facts(name, properties)),
        "mechanics", list(mechanics(name, properties)),
        "analog", analog_of(name, properties),
        "footing", footing(name, properties),
        "fluid", [holds_fluid(name, properties),
                  holds_water(name, properties)],
        "heightmap", [in_heightmap(name), in_heightmap(name, leaves=False)],
        "block_entity", block_entity_of(name),
        "classes", list(classes_of(name)),
        "instrument", [instrument_of(name), works_above_note_block(name)],
        "registry", [name in FALLS, name in FLUIDS, name in WATER_FLUIDS],
        "connect", [wall_cover(name, properties),
                    full_sides(name, properties)],
    ]


def _block_record(name: str) -> tuple:
    """The part of :func:`_record` a block's name alone decides: two blocks
    that differ here share no state's class."""
    return (in_heightmap(name), in_heightmap(name, leaves=False),
            block_entity_of(name), classes_of(name), instrument_of(name),
            works_above_note_block(name), name in FALLS, name in FLUIDS,
            name in WATER_FLUIDS)


def _fingerprint(name: str, properties: dict) -> str:
    """The class of a complete canonical state, memoized."""
    key = (name, tuple(properties.items()))
    found = _FINGERPRINTS.get(key)
    if found is None:
        text = json.dumps(_record(name, properties), separators=(",", ":"))
        found = hashlib.sha256(text.encode("utf-8")).hexdigest()
        _FINGERPRINTS[key] = found
    return found


def casing_class(state) -> str:
    """The facts class of ``state`` -- an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)`` --
    as 64 hex: the sha256 of every generated per-state and per-block record
    of its canonical state (its facts, mechanics, analog signal, footing,
    fluid, heightmaps, block entity, classes, instrument, registry flags,
    what a wall reads of it and which of its sides are full), as compact
    JSON. Two states share a class exactly when every one of those records
    agrees: ``minecraft:stone`` and ``minecraft:smooth_stone`` do, sand
    (which falls) does not, nor does glass.

    A regenerated table for the same game gives the same classes, and a
    game update moves them, staling every verdict that leans on one. A
    block the game lacks, or a property or value it does not take, is an
    :class:`~heaton_voxel.craft.errors.IllegalBlock`."""
    found = check_state(state).canonical()
    return _fingerprint(found.name, found.properties)


def casing_members(state) -> tuple:
    """Every state the game has whose :func:`casing_class` is ``state``'s:
    every block of the registry, each with every combination of the values
    its properties take, as complete canonical
    :class:`~heaton_voxel.blocks.BlockState` values sorted by name and then
    properties. ``state`` itself is among them. It reads the registry, so
    it is a tool's call, for choosing the second member a class is run
    with, not a check to make per cell."""
    found = check_state(state).canonical()
    target = _fingerprint(found.name, found.properties)
    kin = _block_record(found.name)
    members = []
    for name in sorted(BLOCK_IDS):
        if _block_record(name) != kin:
            continue
        domains = properties_of(name)
        keys = sorted(domains)
        for values in itertools.product(*(domains[key] for key in keys)):
            properties = dict(zip(keys, values))
            if _fingerprint(name, properties) == target:
                members.append(BlockState(name, properties))
    return tuple(sorted(members, key=lambda member: (
        member.name, tuple(member.properties.items()))))


# --------------------------------------------------------------------------
# Building one
# --------------------------------------------------------------------------

def _named(name) -> str:
    """``name`` if it can name a circuit, else an NBTError."""
    if not isinstance(name, str) or not name or "\n" in name:
        raise NBTError(f"a circuit is named by a non-empty string with no "
                       f"newline in it, not {name!r}")
    return name


def _given_parts(parts, name: str) -> list:
    """``parts`` as a list of :class:`~.parts.Part`, or the TypeError
    saying what a circuit is made of."""
    if isinstance(parts, Part):
        raise TypeError(f"circuit {name!r} is made of Part values given "
                        f"together, and {parts!r} came alone: pass "
                        f"[{parts!r}]")
    if isinstance(parts, (str, bytes)):
        raise TypeError(f"a circuit is made of Part values, and {parts!r} is "
                        f"not one: Part.block(at, block) names a plain block")
    try:
        given = list(parts)
    except TypeError:
        raise TypeError(f"a circuit is made of Part values, given as a list "
                        f"or another iterable, not {parts!r}") from None
    for part in given:
        if not isinstance(part, Part):
            raise TypeError(f"a circuit is made of Part values, and {part!r} "
                            f"is not one: Part.block(at, block) names a plain "
                            f"block")
    if not given:
        raise NBTError(f"circuit {name!r} has no parts")
    return given


def _anchor_order(part: Part) -> tuple:
    """A part's place in a circuit's parts: its anchor ``(u, o, a)``, then
    its kind, then its text, so no two parts tie."""
    a, u, o = part.at
    return (u, o, a, PART_KINDS.index(part.kind), repr(part))


def _collect(given: list, name: str):
    """The cells of ``given``, which of them are casing, the role each
    casing cell names, the parts with each set of identical ones kept
    once, what each block cell's block entity holds and the entity part in
    each cell an entity stands or hangs in: ``(cells, casing, roles,
    parts, contents, hung)``.

    Refused: two parts that put different things in one cell -- two
    states, or one state holding two contents -- and two entity parts in
    one cell that differ, an entity part being keyed by what it puts there
    as well as its kind and cell, since it writes no block a merge could
    compare. A cell is casing only where every part in it says so, and the
    part kept for it is then one that says what the cell is. Parts sharing
    a cell name one role or none, and a casing cell plays the role any of
    them names; two roles for one cell are refused. A plain grass block
    sharing a cell with :meth:`~.parts.Part.turf`, which writes the same
    state, gives way to it: the cell is turf, and found dirt it is at
    rest."""
    cells: dict = {}
    held: dict = {}
    owners: dict = {}
    casing: dict = {}
    named: dict = {}
    hung: dict = {}
    for part in given:
        if part.occupant is not None:
            there = hung.get(part.at)
            if there is None:
                hung[part.at] = part
            elif there != part:
                raise NBTError(f"circuit {name!r} puts two things in "
                               f"{part.at}: {there!r} and {part!r}")
            continue
        for cell, state in part.cells.items():
            if cell not in cells:
                cells[cell] = state
                held[cell] = part.contents
                owners[cell] = part
                casing[cell] = part.casing
            elif cells[cell] != state or held[cell] != part.contents:
                raise NBTError(f"circuit {name!r} puts two things in {cell}: "
                               f"{owners[cell]!r} and {part!r}")
            else:
                casing[cell] = casing[cell] and part.casing
            role = part.role
            if role is not None:
                other = named.setdefault(cell, role)
                if other != role:
                    raise NBTError(f"circuit {name!r} names {cell} casing in "
                                   f"two roles, {other} and {role}")
    kept: dict = {}
    for part in given:
        key = (part.kind, part.at, tuple(part.cells.items()), part.contents,
               part.occupant)
        found = kept.get(key)
        if found is None or _says_less(part) < _says_less(found):
            kept[key] = part
    turfed = {part.at for part in kept.values() if part.kind == "turf"}
    parts = tuple(sorted((part for part in kept.values()
                          if not (part.kind == "block" and part.at in turfed)),
                         key=_anchor_order))
    marked = frozenset(cell for cell, flag in casing.items() if flag)
    roles = {cell: named[cell] for cell in sorted(marked) if cell in named}
    contents = {cell: value for cell, value in sorted(held.items())
                if value is not None}
    return cells, marked, roles, parts, contents, hung


def _says_less(part: Part) -> int:
    """Which of identical parts in one cell a circuit keeps, the least
    first: one not casing, which makes the cell no casing; then one naming
    the role the cell plays; then one marked casing alone."""
    if not part.casing:
        return 0
    return 1 if part.role is not None else 2


def _shapes(cells: dict) -> dict:
    """``cells`` with every property a block update derives from the
    neighbors -- a fence's, wall's, pane's or bars' sides, a wall's post, a
    gate's ``in_wall``, a stair's corner shape -- settled by the lower
    tier's own rule over the circuit alone, every cell outside it read as
    air: each cell in :func:`~heaton_voxel.connect.connect_blocks`' order,
    top down, then out, then across, settled in place so the ones after it
    read it settled, and the whole pass again until one changes nothing."""
    order = sorted((cell for cell, state in cells.items()
                    if _derived(state.name)),
                   key=lambda cell: (-cell[1], cell[2], cell[0]))
    if not order:
        return cells
    cells = dict(cells)

    def block_at(x: int, y: int, z: int) -> BlockState:
        return cells.get((x, y, z), _OUTSIDE)

    for _ in range(_PASSES):
        changed = False
        for cell in order:
            state = cells[cell]
            derived = _derived_state(state, block_at, *cell, stairs=True)
            if derived is None:
                continue
            derived = derived.canonical()
            if derived != state:
                cells[cell] = derived
                changed = True
        if not changed:
            return cells
    raise NBTError(f"the connection shapes of {len(order)} cells did not "
                   f"settle in {_PASSES} rounds, which cannot happen under "
                   f"the lower tier's rule: a bug here")


def _joins(view, cell) -> str:
    """The sides the wire rule joins the dust at ``cell`` by, in words:
    ``"east and west"``, a climb said as one."""
    from ...redstone import Unknown, wire_side

    said = []
    for side in ("north", "south", "east", "west"):
        found = wire_side(view, cell, side)
        if isinstance(found, Unknown) or found == "none":
            continue
        said.append(f"{side}, climbing" if found == "up" else side)
    return _listed(said)


def _settle_dust(name: str, cells: dict, wire: list, tiles: dict) -> dict:
    """The circuit's dust, settled by the game's wire rule over the circuit
    alone (:mod:`heaton_voxel.craft.redstone`), every cell outside it read
    as air: each dust's four sides as the rule derives them from its
    neighbors, which reads one thing of the dust itself, whether it was
    made a dot; then the one power every dust comes to once every other
    cell stands as declared, each block entity holding what ``tiles`` --
    ``{cell: TagCompound}``, each contents' :meth:`~heaton_voxel.craft.
    contents.Contents.tag` -- says, so a comparator gives the output its
    part declares. ``wire`` is the dust cells in ``(y, z, x)`` order.

    Refused: a dust made a dot that the rule joins to something, since a
    dot is a dust nothing joins; and a dust the rule cannot settle, naming
    the rule's reason."""
    from ..._plan import PlanView
    from ...redstone import Unknown, settle_wires, wire_sides

    view = PlanView.of(cells, block_entities=tiles)
    shaped = {}
    for cell in wire:
        found = wire_sides(view, cell)
        if isinstance(found, Unknown):
            raise NBTError(f"circuit {name!r} cannot settle the dust at "
                           f"{cell}: {found.reason}")
        shaped[cell] = found.canonical()
    for cell in wire:
        made = cells[cell].properties
        sides = shaped[cell].properties
        if (all(made[side] == "none" for side in _SIDES)
                and any(sides[side] != "none" for side in _SIDES)):
            raise NBTError(f"circuit {name!r} holds a dot at {cell}, and "
                           f"the wire rule joins it {_joins(view, cell)}: a "
                           f"dot is a dust nothing joins, so drop dot=True")
    cells = {**cells, **shaped}
    powers = settle_wires(PlanView.of(cells, block_entities=tiles), wire)
    for cell in wire:
        if isinstance(powers[cell], Unknown):
            raise NBTError(f"circuit {name!r} cannot settle the power of the "
                           f"dust at {cell}: {powers[cell].reason}")
    return {**cells, **{cell: shaped[cell].with_properties(
        power=str(powers[cell])).canonical() for cell in wire}}


def _settled(name: str, cells: dict, contents=None) -> dict:
    """``cells`` settled: connection shapes, then dust, with ``contents``
    (``{cell: Contents}``) as each block cell's block entity holds it --
    the plan carries each as its :meth:`~heaton_voxel.craft.contents.
    Contents.tag`, which needs no version's template; in cell order."""
    cells = _shapes(cells)
    wire = sorted((cell for cell, state in cells.items()
                   if state.name == _WIRE),
                  key=lambda cell: (cell[1], cell[2], cell[0]))
    if wire:
        tiles = {cell: held.tag() for cell, held in (contents or {}).items()}
        cells = _settle_dust(name, cells, wire, tiles)
    return dict(sorted(cells.items()))


def _stands(blocks: dict, cell) -> str:
    """What a circuit's settled ``blocks`` hold at ``cell``, in words."""
    state = blocks.get(cell)
    return "no block of the circuit" if state is None else str(state)


def _beds(blocks: dict, name: str) -> None:
    """Refuse a half of a bed in ``blocks`` (settled, ``{cell: state}``)
    with no other half of its block, facing its way, where the bed says it
    is -- on the side a foot faces, on the side opposite for a head -- the
    first in ``(y, z, x)`` order. Whether somebody sleeps in either is not
    asked. The game keeps a half beside any other half of its block
    (``AbstractBedBlock.updateShape``, javap 26.4.1); a circuit holds the two
    to one bed, facing one way."""
    for cell in sorted((at for at, state in blocks.items()
                        if state.name in _BED_BLOCKS), key=_yzx):
        state = blocks[cell]
        half, head = state.properties["part"], state.properties["facing"]
        other = _BED_HALVES[1 - _BED_HALVES.index(half)]
        side = head if half == "foot" else _FACING_BACK[head]
        there = _plus(cell, _STEP[side])
        beside = blocks.get(there)
        if (beside is None or beside.name != state.name
                or beside.properties["part"] != other
                or beside.properties["facing"] != head):
            raise NBTError(f"circuit {name!r} holds the {half} of a "
                           f"{_bare(state.name)} at {cell}, its head to the "
                           f"{head}, whose {other} belongs at {there}, where "
                           f"it holds {_stands(blocks, there)}: the game "
                           f"takes a lone half away at its next update, so "
                           f"lay both, each with head={head!r}")


def _portals(blocks: dict, name: str) -> None:
    """Refuse a sheet of portal cells in ``blocks`` (settled, ``{cell:
    state}``) the game would not keep, or one with a corner of its frame
    missing. A sheet is every cell of one axis joined on one plane, along
    it or up; each is taken in ``(y, z, x)`` order of its first cell, and
    the first of these it fails is refused:

    * a cell of the sheet's rectangle that is no portal cell of its axis,
      named with what stands there -- a cell of the other axis among them;
    * a rectangle less than 2 or more than 21 wide, or less than 3 or more
      than 21 high (:data:`_PORTAL_WIDTHS`, :data:`_PORTAL_HEIGHTS`);
    * a cell round it on its plane, a corner among them, that is none of the
      circuit's own :data:`~.ecology.PORTAL_FRAME`. The corners are asked
      beyond the game, whose ``PortalShape`` (javap 26.4.1) reads the sides
      alone."""
    left = {cell: state.properties["axis"] for cell, state in blocks.items()
            if state.name == _PORTAL}
    for start in sorted(left, key=_yzx):
        if start not in left:
            continue
        axis = left.pop(start)
        across = _PORTAL_ALONG[axis]
        steps = (across, tuple(-value for value in across), _STEP["up"],
                 _STEP["down"])
        sheet, todo = {start}, [start]
        while todo:
            cell = todo.pop()
            for step in steps:
                there = _plus(cell, step)
                if left.get(there) == axis:
                    del left[there]
                    sheet.add(there)
                    todo.append(there)
        # Its cells as (along, up) on its plane, and back.
        run = 0 if axis == "x" else 2
        alongs = [cell[run] for cell in sheet]
        ups = [cell[1] for cell in sheet]
        a0, a1, u0, u1 = min(alongs), max(alongs), min(ups), max(ups)

        def at(along: int, up: int) -> tuple:
            return ((along, up, start[2]) if axis == "x"
                    else (start[0], up, along))

        said = (f"circuit {name!r} holds a portal along {axis} from "
                f"{at(a0, u0)} to {at(a1, u1)}")
        for up in range(u0, u1 + 1):
            for along in range(a0, a1 + 1):
                cell = at(along, up)
                if cell not in sheet:
                    raise NBTError(f"{said}, and {cell} in it holds "
                                   f"{_stands(blocks, cell)}: a portal is one "
                                   f"whole rectangle of cells of one axis")
        wide, high = a1 - a0 + 1, u1 - u0 + 1
        for size, (least, most), word in (
                (wide, _PORTAL_WIDTHS, "wide"),
                (high, _PORTAL_HEIGHTS, "high")):
            if not least <= size <= most:
                raise NBTError(f"{said}, {size} {word}: the game keeps a "
                               f"portal {least} to {most} {word} inside its "
                               f"frame")
        for up in range(u0 - 1, u1 + 2):
            for along in range(a0 - 1, a1 + 2):
                cell = at(along, up)
                if cell in sheet:
                    continue
                state = blocks.get(cell)
                if state is None or state.name not in PORTAL_FRAME:
                    raise NBTError(f"{said}, and {cell} of its frame holds "
                                   f"{_stands(blocks, cell)}: a portal stands "
                                   f"in a whole frame of the circuit's own "
                                   f"{_listed(PORTAL_FRAME)}, its corners "
                                   f"among it")


def _iterated(values, what: str) -> list:
    """``values`` as a list, or the TypeError naming ``what`` they are."""
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{what} are given as a list or another iterable, "
                        f"not {values!r}")
    try:
        return list(values)
    except TypeError:
        raise TypeError(f"{what} are given as a list or another iterable, "
                        f"not {values!r}") from None


def _noun(part: Part, state: BlockState) -> str:
    """What a part puts in its cell, said in a refusal: a part holding
    contents by its block entity's kind, ``a blast furnace``."""
    if part.kind in ("block", "found"):
        return str(state)
    if part.kind == "dust":
        return "dust"
    if part.kind == "water":
        return "a water source"
    if part.kind == "stream":
        return "flowing water"
    if part.kind == "bubbles":
        return "a bubble column"
    if part.kind == "note":
        return "a note block"
    if part.kind == "crop":
        return f"a crop of {_bare(part.intent['plant'])}"
    if part.kind == "lava":
        return "a lava source"
    if part.kind == "turf":
        return "turf"
    if part.kind == "sapling":
        return f"a {part.intent['tree']} sapling"
    if part.contents is not None:
        return noun(part.contents.kind)
    article = "an" if part.kind[0] in "aeiou" else "a"
    return f"{article} {part.kind}"


def _entity_word(occupant) -> str:
    """What an occupant is, with no article: ``item frame``, ``glow item
    frame``, ``painting``, ``minecart``, ``hopper minecart``."""
    return noun(occupant.kind).split(" ", 1)[1]


def _rests(occupant) -> str:
    """How an occupant takes its cell: a frame and a painting hang, a cart
    stands."""
    return "hangs" if occupant.hangs else "stands"


def _hung_word(occupant) -> str:
    """What a hanging occupant is called where a circuit refuses its cell:
    ``frame`` for an item frame or a glow item frame, ``painting`` for a
    painting."""
    return "frame" if occupant.variant is None else "painting"


def _hung_noun(occupant) -> str:
    """What the game drops of a hanging occupant, said in a refusal: ``an
    item frame`` for either frame, ``a painting`` for a painting."""
    return "an item frame" if occupant.variant is None else "a painting"


def _holds_frame(state: BlockState, on: str) -> bool:
    """Whether ``state``'s block bears an item frame hung on it, on the
    side ``on`` of the frame's own cell: a solid block
    (``BlockState.isSolid``, the generated facts' ``solid``), or a repeater
    or a comparator behind a frame that faces a side -- the part of
    ``ItemFrame.survives`` that asks what a frame hangs on, its
    ``DiodeBlock`` test among it (javap 26.3). The game asks it second of
    three: first whether a block's collision meets the frame where it
    lies, which is :func:`_meets_frame`'s question, and last
    ``canCoexist(true)``, whether a painting or another frame facing the
    frame's way meets it there -- which no frame of a circuit does to
    another, the world's being the writer's to judge, as
    :func:`_meets_frame` says. A part never writes a fixed frame, which
    stays anywhere.

    It is a painting's question too, ``on`` always a side of the compass:
    ``HangingEntity.survives`` asks every block of a painting's support
    box -- its box moved half a block against the way it faces, shrunk by
    1e-7, for a painting one block square the one cell behind it -- to be
    ``isSolid`` or a ``DiodeBlock`` (javap 26.3), the answer this gives
    for a frame hung on a side."""
    if facts(state.name, state.properties).solid:
        return True
    return on not in ("up", "down") and "DiodeBlock" in classes_of(state.name)


#: The classes whose collision rises past the top of their own cell: a
#: fence, a wall and a shut fence gate stand a block and a half tall, every
#: box of each rising from the floor of its cell (javap 26.3:
#: ``CrossCollisionBlock.makeShapes``, ``WallBlock.makeShapes`` and
#: ``FenceGateBlock``'s ``Block.column(16, 4, 0, 24)``), so each stands half
#: a block into the cell above it. The one other block whose collision
#: rises past the top of its cell is a piston's arm facing down, into its
#: own piston's cell, which holds the piston.
_RISERS = ("FenceBlock", "WallBlock", "FenceGateBlock")

#: The horizontal axis each side lies across.
_AXIS = MappingProxyType({"north": "z", "south": "z", "east": "x",
                          "west": "x"})


def _meets_frame(state: BlockState, on: str) -> bool:
    """Whether ``state``, standing in the cell under an item frame's own,
    meets the frame where it lies. ``ItemFrame.survives`` first asks the
    level for any block's collision in the frame's pop box -- three
    quarters of a block square and a sixteenth deep, centered against the
    side ``on`` of the frame's cell -- and the game drops a frame something
    collides with there (javap 26.3: ``getPopBox``, ``hasLevelCollision``).
    A block reaches into the frame's cell only where its collision leaves
    its own, and under the frame that is a fence, a wall or a shut fence
    gate (:data:`_RISERS`), each half a block up into it -- a piston's arm,
    the one other block rising past its cell, rises only into its own
    piston's, which holds the piston and never a frame. So one of the three
    under a frame lying on it meets the frame, its post, its arms or its
    bar crossing the box's middle; one under a frame hung on a side meets
    it where its own collision reaches that side of its cell -- a fence's
    or a wall's arm toward the side, or a gate shut across it; and a frame
    under a ceiling lies at the top of its cell, which none of them
    reaches. Last, once what the frame hangs on holds it
    (:func:`_holds_frame`), ``ItemFrame.survives`` asks
    ``canCoexist(true)``: that no other hanging entity facing the frame's
    way -- a painting, an item frame or a glow item frame -- meets the pop
    box (javap 26.3: ``HangingEntity.canCoexist``, ``Level.hasEntities``).
    No two frames of a circuit meet that way: each hangs in a cell of its
    own, and the box the game gives a frame lies inside its cell -- a
    sixteenth deep against the side it hangs on, three quarters of a block
    square or, round a map, a whole one (``createBoundingBox``) -- so two
    frames' boxes touch at most, and a touch is no meeting
    (``AABB.intersects`` is strict). A painting may span several cells, so
    one of the world's can reach into the frame's cell from beside it.
    What of the world's meets the box -- such a painting, or a frame in
    the frame's own cell -- is not the circuit's to judge: the writer's
    check 9, which reads what stands in a machine's cells, is the place
    for it. ``state`` is complete, as every state a circuit holds is.

    It is a painting's question too: ``HangingEntity.survives`` asks first
    that nothing colliding meets a painting's box (javap 26.3), which for
    one block square is the whole of the side ``on`` of its cell, a
    sixteenth deep. Every block that rises into the cell meets that side
    across the middle of it if at all -- a fence's arm, a wall's arm, a
    gate's bar -- so it meets the painting's box where it meets a frame's,
    and a painting never hangs on a floor or a ceiling."""
    classes = classes_of(state.name)
    if on == "up" or not any(simple in classes for simple in _RISERS):
        return False
    p = state.properties
    if "FenceGateBlock" in classes:
        return p["open"] == "false" and (
            on == "down" or _AXIS[on] != _AXIS[p["facing"]])
    if "FenceBlock" in classes:
        return on == "down" or p[on] == "true"
    if on == "down":
        return p["up"] == "true" or any(p[side] != "none" for side in _SIDES)
    return p[on] != "none"


def _bears_cart(state: BlockState) -> bool:
    """Whether a cart off a rail comes to rest on ``state``'s block at the
    floor of the cell above it, where a cart is written: the block's
    collision ends at the top of its own cell, the generated facts' up face
    of it not empty -- a hopper's rim, a full block, a top slab. A chest, a
    bottom slab or soul sand stops short of that top, so a cart sinks into
    the block's own cell, and a fence or a wall runs past it, so a cart
    rests above the floor it was written at; the up face of each is
    empty."""
    return facts(state.name, state.properties).collision[
        FACES.index("up")] != 0


def _on_rail(part, occupant) -> bool:
    """Whether ``occupant`` stands in the cell of ``part`` as a cart on a
    rail: a minecart in a :meth:`~.parts.Part.rail`'s cell, the one entity
    a circuit stands in a cell holding a block of its own."""
    return (part is not None and part.kind == "rail"
            and occupant.kind in _CART_KINDS)


def _full_top(state: BlockState) -> bool:
    """Whether ``state``'s top face is full, sturdy for whatever stands on
    it (the generated facts' ``sturdy`` up): what a villager is stood on,
    at the floor of the cell above it."""
    return bool(facts(state.name, state.properties).sturdy
                & (1 << FACES.index("up")))


def _occupants(hung: dict, cells: dict, owners: dict, space, name: str):
    """``hung`` (``{cell: entity part}``) as a read-only ``{cell:
    Occupant}`` in cell order, each held to what the game asks of the
    circuit's own blocks round it. Refused, in cell order: an entity's cell
    the circuit puts a block in -- but a cart's on a rail part, which
    stands in the rail's cell -- or keeps clear as volume; a frame or a
    painting whose support -- its cell stepped toward ``on`` -- holds no
    block of the circuit, or one it does not stay on
    (:func:`_holds_frame`), or whose cell a block of the circuit under it
    rises into to meet it (:func:`_meets_frame`); a cart off a rail whose
    cell below holds no block of the circuit, or one it does not rest on
    (:func:`_bears_cart`) -- a cart on a rail stands on the rail's own
    footing, which is the writer's survival audit's; and a villager whose
    cell over it holds a block of the circuit, a villager standing two
    cells tall, or whose cell below holds no block of the circuit, or one
    whose top is not full (:func:`_full_top`)."""
    found: dict = {}
    for cell in sorted(hung):
        occupant = hung[cell].occupant
        word = _entity_word(occupant)
        railed = _on_rail(owners.get(cell), occupant)
        if cell in cells and not railed:
            raise NBTError(f"circuit {name!r} puts "
                           f"{_noun(owners[cell], cells[cell])} in {cell}, "
                           f"where its {word} {_rests(occupant)}: an "
                           f"entity's cell is kept clear")
        if cell in space:
            raise NBTError(f"circuit {name!r} keeps {cell} clear for "
                           f"{space[cell]} and puts its {word} there")
        if occupant.hangs:
            hung_word, dropped = _hung_word(occupant), _hung_noun(occupant)
            support = _plus(cell, _STEP[occupant.on])
            state = cells.get(support)
            if state is None:
                raise NBTError(f"circuit {name!r} hangs a {hung_word} at "
                               f"{cell} on {support}, which holds nothing of "
                               f"the circuit: what a {hung_word} hangs on is "
                               f"the circuit's own")
            if not _holds_frame(state, occupant.on):
                raise NBTError(f"circuit {name!r} hangs a {hung_word} at "
                               f"{cell} on {support}, which holds {state}: "
                               f"{dropped} hangs on a solid block, or on the "
                               f"side of a repeater or a comparator")
            under = (cell[0], cell[1] - 1, cell[2])
            rising = cells.get(under)
            if rising is not None and _meets_frame(rising, occupant.on):
                raise NBTError(f"circuit {name!r} hangs a {hung_word} at "
                               f"{cell} over {under}, which holds {rising}: "
                               f"its collision rises half a block into the "
                               f"{hung_word}'s cell and meets the "
                               f"{hung_word}, and the game drops {dropped} "
                               f"that a block's collision meets")
        elif railed:
            pass
        elif occupant.villager_type is not None:
            over = (cell[0], cell[1] + 1, cell[2])
            if over in cells:
                raise NBTError(f"circuit {name!r} puts "
                               f"{_noun(owners[over], cells[over])} in "
                               f"{over}, over its villager at {cell}: a "
                               f"villager stands two cells tall")
            below = (cell[0], cell[1] - 1, cell[2])
            state = cells.get(below)
            if state is None:
                raise NBTError(f"circuit {name!r} stands a villager at "
                               f"{cell} on {below}, which holds nothing of "
                               f"the circuit: what a villager stands on is "
                               f"the circuit's own")
            if not _full_top(state):
                raise NBTError(f"circuit {name!r} stands a villager at "
                               f"{cell} on {below}, which holds {state}: a "
                               f"villager stands on a block whose top is "
                               f"full")
        else:
            below = (cell[0], cell[1] - 1, cell[2])
            state = cells.get(below)
            if state is None:
                raise NBTError(f"circuit {name!r} stands a cart at {cell} on "
                               f"{below}, which holds nothing of the circuit: "
                               f"what a cart stands on is the circuit's own")
            if not _bears_cart(state):
                raise NBTError(f"circuit {name!r} stands a cart at {cell} on "
                               f"{below}, which holds {state}: a cart rests "
                               f"on a block whose collision reaches the top "
                               f"of its cell, so it stands in its own")
        found[cell] = occupant
    return MappingProxyType(found)


def _rails(parts) -> dict:
    """``{cell: joins}`` of every rail part among ``parts``: the two sides
    each joins, in its circuit's own terms."""
    return {part.at: part.intent["joins"] for part in parts
            if part.kind == "rail"}


def _linked(rails: dict, cell) -> list:
    """The rails of ``rails`` joined to the one at ``cell``: each beside it
    on a side it joins, which joins that side back. A rail joins two sides
    and a flat rail's neighbors stand at its level, so a rail has two
    links at most, and a run of linked rails is a line or a ring."""
    linked = []
    for side in rails[cell]:
        there = _plus(cell, _STEP[side])
        if there in rails and _FACING_BACK[side] in rails[there]:
            linked.append(there)
    return linked


def _run(rails: dict, cell) -> tuple:
    """The run of rails linked through ``cell``, ``(rails, ends)``: every
    rail of it in order from one end to the other -- from ``cell`` where it
    is an end -- and its dead ends, in that order; a ring, which has none,
    in cell order with no ends."""
    found = {cell}
    todo = [cell]
    while todo:
        for there in _linked(rails, todo.pop()):
            if there not in found:
                found.add(there)
                todo.append(there)
    ends = sorted(spot for spot in found if len(_linked(rails, spot)) < 2)
    if not ends:
        return tuple(sorted(found)), ()
    start = cell if cell in ends else ends[0]
    ordered = [start]
    while True:
        step = [there for there in _linked(rails, ordered[-1])
                if there not in ordered]
        if not step:
            break
        ordered.append(step[0])
    tail = ordered[-1]
    return tuple(ordered), (start,) if tail == start else (start, tail)


def _over(cell) -> tuple:
    """The cell over ``cell``."""
    return (cell[0], cell[1] + 1, cell[2])


def _carts_on_rails(parts) -> list:
    """The cells of ``parts`` where a minecart stands on a rail part, in
    cell order."""
    rails = _rails(parts)
    return sorted(part.at for part in parts
                  if part.occupant is not None and part.at in rails
                  and part.occupant.kind in _CART_KINDS)


def _is_bin(run, occupant) -> bool:
    """Whether a cart's ``run`` of rails and the ``occupant`` on it are a
    bin: one rail, and a hopper cart on it. Nothing travels on a bin, so it
    claims no cell over its rail, and what its cart holds is play."""
    return len(run) == 1 and occupant.kind == _HOPPER_CART


def _claimed(parts) -> list:
    """The cells the tracks and stalls of ``parts`` claim, in cell order:
    the cell over every rail of each run a cart stands on, but a bin's
    (:func:`_is_bin`), and the cell over each villager. Asked of parts
    before they are a circuit, by the readers, which keep each such cell
    they read empty as ``access``; a run that is no track -- a ring, two
    carts -- the circuit refuses."""
    rails = _rails(parts)
    standing = {part.at: part.occupant for part in parts
                if part.occupant is not None}
    cells = set()
    for cart in _carts_on_rails(parts):
        run = _run(rails, cart)[0]
        if not _is_bin(run, standing[cart]):
            cells.update(_over(rail) for rail in run)
    cells.update(_over(part.at) for part in parts
                 if part.occupant is not None
                 and part.occupant.villager_type is not None)
    return sorted(cells)


def _claims_read(parts, empty) -> dict:
    """``empty`` -- the ``{cell: kind}`` a reader keeps clear, every cell it
    read empty -- with each cell the tracks and stalls of ``parts`` claim
    (:func:`_claimed`) kept as ``access``: what a circuit read back keeps
    clear. A claimed cell the reader did not read empty is left out, which
    the circuit refuses, naming it."""
    kept = dict(empty)
    for cell in _claimed(parts):
        if cell in kept:
            kept[cell] = _CLAIMED
    return kept


def _tracks(parts, blocks: dict, owners: dict, space, occupants,
            name: str) -> tuple:
    """The :class:`Track` of each cart on a rail of ``parts``, in the order
    of their carts' cells, each held as it is made. Refused, in cart
    order: a cart on a ring of rails, which has no stop to rest at; two
    carts on one run; a cart standing on its run but at none of its stops;
    a rail of a track whose cell over it is not kept clear as ``access``
    -- a cell the circuit puts a block in, one it keeps clear for something
    else, or one it leaves out of its volume; and a cart holding items on a
    rail over an enabled hopper of the circuit's, which takes from it
    while it has room (``HopperBlockEntity.getSourceContainer`` finds a
    container entity in the cell over a hopper, javap 26.4), so it is not
    at rest. The refusal is made whenever a circuit is, so a world or a
    file read back holding such a cart is refused too, a hopper that is
    full and keeps one at rest among them.

    A bin (:func:`_is_bin`) -- a hopper cart on a track of one rail -- is a
    track that claims nothing: nothing travels on it, so the cell over its
    rail may hold a block, a slab or turf it gathers through, and what its
    cart holds is play, the harvest a hopper under its rail empties, so a
    loaded one over a hopper is no refusal."""
    rails = _rails(parts)
    carts = [cell for cell in sorted(occupants)
             if cell in rails and occupants[cell].kind in _CART_KINDS]
    made = []
    for cart in carts:
        run, ends = _run(rails, cart)
        if not ends:
            raise NBTError(f"circuit {name!r} stands a cart at {cart} on a "
                           f"ring of {_count(len(run), 'rail')} with no stop: "
                           f"a cart rests at a stop, a dead end of its rails, "
                           f"and a ring has none")
        others = [cell for cell in carts if cell != cart and cell in run]
        if others:
            raise NBTError(f"circuit {name!r} stands two carts on one run of "
                           f"rails, at {cart} and {others[0]}: a track holds "
                           f"one cart, which rests at one of its stops")
        if cart not in ends:
            raise NBTError(f"circuit {name!r} stands a cart at {cart}, "
                           f"mid-track: a cart rests at a stop of its track, "
                           f"a dead end of its rails -- here "
                           f"{_listed(str(end) for end in ends)}")
        if _is_bin(run, occupants[cart]):
            made.append(Track(cart, run, ends))
            continue
        under = (cart[0], cart[1] - 1, cart[2])
        below = blocks.get(under)
        if (occupants[cart].items and below is not None
                and _HOPPER in classes_of(below.name)
                and below.properties.get("enabled") == "true"):
            raise NBTError(f"circuit {name!r} stands "
                           f"{noun(occupants[cart].kind)} at {cart}, "
                           f"holding {_stacks_said(occupants[cart].items)}, "
                           f"on a rail over the enabled hopper at {under}, "
                           f"which takes from it while it has room "
                           f"(HopperBlockEntity.getSourceContainer): a "
                           f"loaded cart is not at rest over a hopper, so "
                           f"stand it at a stop with no hopper under its "
                           f"rail")
        for rail in run:
            over = _over(rail)
            why = (f"over the rail at {rail} its cart runs on: the cell over "
                   f"every rail of a track is kept clear as {_CLAIMED}, for "
                   f"a rider's head")
            _claim(over, why, blocks, owners, space, name)
        made.append(Track(cart, run, ends))
    return tuple(made)


def _stalls(occupants, blocks: dict, owners: dict, space,
            name: str) -> tuple:
    """The cell of each villager of ``occupants``, in cell order: its
    stall, whose cell over the villager must be kept clear as ``access``,
    or it is refused naming the cell."""
    stalls = []
    for cell in sorted(occupants):
        if occupants[cell].villager_type is None:
            continue
        _claim(_over(cell), f"over its villager at {cell}: the cell over a "
               f"villager in its stall is kept clear as {_CLAIMED}",
               blocks, owners, space, name)
        stalls.append(cell)
    return tuple(stalls)


def _claim(cell, why: str, blocks: dict, owners: dict, space,
           name: str) -> None:
    """Refuse ``cell`` unless the circuit keeps it clear as ``access``,
    saying ``why`` it must."""
    if cell in blocks:
        raise NBTError(f"circuit {name!r} puts "
                       f"{_noun(owners[cell], blocks[cell])} in {cell}, "
                       f"{why}")
    kind = space.get(cell)
    if kind is None:
        raise NBTError(f"circuit {name!r} leaves {cell} out of its volume, "
                       f"{why}")
    if kind != _CLAIMED:
        raise NBTError(f"circuit {name!r} keeps {cell} clear as {kind}, "
                       f"{why}")


def _volume(volume, cells: dict, owners: dict, name: str):
    """``volume`` as a read-only ``{cell: kind}`` in cell order, refusing a
    malformed cell, a kind outside :data:`VOLUMES` and a cell the circuit
    puts a block in."""
    if volume is None:
        return MappingProxyType({})
    try:
        items = list(volume.items())
    except AttributeError:
        raise NBTError(f"the volume of circuit {name!r} is a mapping of local "
                       f"cells to what each is kept clear for, one of "
                       f"{', '.join(VOLUMES)}, not "
                       f"{type(volume).__name__}") from None
    found: dict = {}
    for key, kind in items:
        cell = _cell(key, f"a volume cell of circuit {name!r}")
        if not isinstance(kind, str) or kind not in VOLUMES:
            raise NBTError(f"circuit {name!r} keeps {cell} clear for "
                           f"{kind!r}, which is none of {', '.join(VOLUMES)}")
        if cell in cells:
            raise NBTError(f"circuit {name!r} keeps {cell} clear for {kind} "
                           f"and puts {_noun(owners[cell], cells[cell])} "
                           f"there")
        if cell in found:
            raise NBTError(f"circuit {name!r} names {cell} twice in its "
                           f"volume")
        found[cell] = kind
    return MappingProxyType(dict(sorted(found.items())))


def _ports(ports, cells: dict, occupants, name: str):
    """``ports`` as a read-only ``{name: Port}`` in name order, each cell a
    tuple of three whole numbers. Refused: a value that is no Port; a name
    that is no non-empty string, or one taken; a kind or a face outside the
    vocabulary; a cell that holds nothing of the circuit -- neither a block
    of it nor an entity of it (``occupants``) -- or whose face looks into
    another cell of it; a hand port with no stand that does not say nobody
    walks to it, ``walked=False``; ``walked`` other than True or False; and
    ``walked=False`` on a port that is no hand port, or one with a
    stand."""
    found: dict = {}
    for port in _iterated(ports, f"the ports of circuit {name!r}"):
        if not isinstance(port, Port):
            raise TypeError(f"the ports of circuit {name!r} are Port values, "
                            f"Port(name, cell, face, kind), and {port!r} is "
                            f"not one")
        label = port.name
        if not isinstance(label, str) or not label:
            raise NBTError(f"a port of circuit {name!r} is named by a "
                           f"non-empty string, not {label!r}")
        if label in found:
            raise NBTError(f"circuit {name!r} names two ports {label!r}: a "
                           f"port's name is unique in its circuit")
        if not isinstance(port.kind, str) or port.kind not in PORT_KINDS:
            raise NBTError(f"the kind of port {label!r} is one of "
                           f"{', '.join(PORT_KINDS)}, not {port.kind!r}")
        if not isinstance(port.face, str) or port.face not in FACES:
            raise NBTError(f"port {label!r} meets the outside by one of the "
                           f"six faces, {', '.join(FACES)}, not "
                           f"{port.face!r}")
        cell = _cell(port.cell, f"the cell of port {label!r}")
        if cell not in cells and cell not in occupants:
            raise NBTError(f"port {label!r} names {cell}, which holds nothing "
                           f"of circuit {name!r}")
        da, du, do = _STEP[port.face]
        across = (cell[0] + da, cell[1] + du, cell[2] + do)
        if across in cells or across in occupants:
            raise NBTError(f"port {label!r} faces {port.face} into {across}, "
                           f"which the circuit holds: a port faces out of it")
        walked = port.walked
        if not isinstance(walked, bool):
            raise NBTError(f"port {label!r} says whether a player walks to it "
                           f"with walked=True or walked=False, not "
                           f"{walked!r}")
        stand = port.stand
        if not walked:
            if port.kind != HAND:
                raise NBTError(f"port {label!r} is a {port.kind} port and "
                               f"says walked=False: only a hand port is "
                               f"walked to, so only a hand port says nobody "
                               f"is")
            if stand is not None:
                raise NBTError(f"hand port {label!r} names a stand and says "
                               f"walked=False: a port nobody walks to has no "
                               f"stand, stand=None")
        if stand is None:
            if port.kind == HAND and walked:
                raise NBTError(f"hand port {label!r} has no stand: name the "
                               f"floor block a player stands on to work it, "
                               f"stand=(a, u, o), or say nobody walks to it, "
                               f"walked=False")
        else:
            stand = _cell(stand, f"the stand of port {label!r}")
        found[label] = Port(label, cell, port.face, port.kind, stand, walked)
    return MappingProxyType(dict(sorted(found.items())))


def _net_cells(values, what: str, label: str, cells: dict, occupants,
               name: str) -> tuple:
    """A net's sources or sinks as a sorted tuple of block cells of the
    circuit, refusing none, one named twice, one where an entity of it
    stands or hangs (``occupants``) in a cell that holds no block of it,
    and one that holds nothing of it. A cell holding both -- a minecart on
    a rail part, as a station's stop is -- is a block cell, and taken."""
    if (isinstance(values, (tuple, list)) and len(values) == 3
            and all(isinstance(v, int) and not isinstance(v, bool)
                    for v in values)):
        raise NBTError(f"the {what} of net {label!r} are a tuple of cells, "
                       f"and {tuple(values)!r} is one cell: pass "
                       f"({tuple(values)!r},)")
    found = []
    for value in _iterated(values, f"the {what} of net {label!r}"):
        cell = _cell(value, f"a cell among the {what} of net {label!r}")
        if cell in occupants and cell not in cells:
            raise NBTError(f"net {label!r} names {cell} among its {what}, "
                           f"where circuit {name!r} puts its "
                           f"{_entity_word(occupants[cell])}: a net's cells "
                           f"are blocks of the circuit")
        if cell not in cells:
            raise NBTError(f"net {label!r} names {cell} among its {what}, "
                           f"which holds nothing of circuit {name!r}")
        if cell in found:
            raise NBTError(f"net {label!r} names {cell} twice among its "
                           f"{what}")
        found.append(cell)
    if not found:
        raise NBTError(f"net {label!r} names no {what[:-1]}: a net's signal "
                       f"starts at one cell or more and must reach one or "
                       f"more")
    return tuple(sorted(found))


def _routed(state: BlockState) -> bool:
    """Whether ``state``'s block is a container a hopper's route runs
    through, by a class anywhere in its chain
    (:data:`~heaton_voxel.craft.redstone.ROUTED_CONTAINERS`)."""
    return any(simple in ROUTED_CONTAINERS
               for simple in classes_of(state.name))


def _nets(nets, cells: dict, occupants, ports, name: str) -> tuple:
    """``nets`` as a tuple of :class:`Net` in name order, each one's cells
    sorted. Refused: a value that is no Net; a name that is no non-empty
    string, or one taken; a kind outside :data:`NET_KINDS`; no source or no
    sink; a cell that holds no block of the circuit; for a signal net, a
    source that is neither a signal source nor the cell of an in port, and
    a level that is neither None nor 1 to 15; for an items net, a source
    that is neither a container a hopper's route runs through
    (:func:`_routed`) nor the cell of an ``item_in`` port, a sink that is
    no such container, and any level, since items carry no strength."""
    inward = {port.cell for port in ports.values()
              if port.kind.endswith("_in")}
    fed = {port.cell for port in ports.values() if port.kind == _ITEM_IN}
    found: dict = {}
    for net in _iterated(nets, f"the nets of circuit {name!r}"):
        if not isinstance(net, Net):
            raise TypeError(f"the nets of circuit {name!r} are Net values, "
                            f"Net(name, sources, sinks), and {net!r} is not "
                            f"one")
        label = net.name
        if not isinstance(label, str) or not label:
            raise NBTError(f"a net of circuit {name!r} is named by a "
                           f"non-empty string, not {label!r}")
        if label in found:
            raise NBTError(f"circuit {name!r} names two nets {label!r}: a "
                           f"net's name is unique in its circuit")
        kind = net.kind
        if not isinstance(kind, str) or kind not in NET_KINDS:
            raise NBTError(f"the kind of net {label!r} is one of "
                           f"{', '.join(NET_KINDS)}, not {kind!r}")
        sources = _net_cells(net.sources, "sources", label, cells, occupants,
                             name)
        sinks = _net_cells(net.sinks, "sinks", label, cells, occupants, name)
        level = net.level
        if kind == "items":
            for cell in sources:
                if not (_routed(cells[cell]) or cell in fed):
                    raise NBTError(
                        f"items net {label!r} starts at {cell}, which holds "
                        f"{cells[cell]}: an items net starts at a container "
                        f"a hopper's route runs through -- {_ROUTED_SAID} "
                        f"-- or at the cell of an item_in port")
            for cell in sinks:
                if not _routed(cells[cell]):
                    raise NBTError(
                        f"items net {label!r} ends at {cell}, which holds "
                        f"{cells[cell]}: an items net ends at a container a "
                        f"hopper's route runs through -- {_ROUTED_SAID}")
            if level is not None:
                raise NBTError(f"items net {label!r} has the level "
                               f"{level!r}, and items carry no strength: a "
                               f"level is the least a signal net's sinks "
                               f"must reach, so leave it out")
        else:
            for cell in sources:
                state = cells[cell]
                if not (mechanics(state.name, state.properties).source
                        or cell in inward):
                    raise NBTError(f"net {label!r} starts at {cell}, which "
                                   f"holds {state}: a source is a signal "
                                   f"source, or the cell of an in port")
            if level is not None and (isinstance(level, bool)
                                      or not isinstance(level, int)
                                      or not 1 <= level <= 15):
                raise NBTError(f"the level of net {label!r} is the least "
                               f"strength its sinks must reach, 1 to 15, or "
                               f"None for any, not {level!r}")
        found[label] = Net(label, sources, sinks, level, kind)
    return tuple(found[label] for label in sorted(found))


def _facing_step(state: BlockState) -> tuple:
    """The local step a piston's arm leaves it by: its ``facing``."""
    return _STEP[state.properties["facing"]]


def _strokes(strokes, blocks: dict, space, name: str,
             crops=frozenset()) -> tuple:
    """``strokes`` as a tuple of :class:`Stroke` in name order, each one's
    piston a tuple of three whole numbers and its moves sorted. Refused: a
    value that is no Stroke (a ``TypeError``); a name that is no non-empty
    line of text, or one taken; a piston cell that holds no block of the
    circuit, or no piston (``PistonBaseBlock``), or one another stroke
    has; a move that is no block cell of the circuit, one named twice or
    the piston itself, a single cell given for the moves, and more moves
    than a piston pushes (``MAX_PUSH_DEPTH``); ``returns`` not a bool; and
    the closure: with ``f`` the step of the piston's ``facing``, the cell
    ``piston + f`` and each ``move + f`` is a cell of the moves, a volume
    cell kept for ``sweep`` or a plant's cell (``crops``,
    :func:`_crop_cells`), which the stroke cuts; and a plant's cell among
    the moves, since a stroke cuts a crop or a sapling and never moves one.
    Nothing here asks whether the game would move those blocks: that is the
    writer's check, against the motion model."""
    found: dict = {}
    owned: dict = {}
    for stroke in _iterated(strokes, f"the strokes of circuit {name!r}"):
        if not isinstance(stroke, Stroke):
            raise TypeError(f"the strokes of circuit {name!r} are Stroke "
                            f"values, Stroke(name, piston, moves), and "
                            f"{stroke!r} is not one")
        label = stroke.name
        if not isinstance(label, str) or not label or "\n" in label:
            raise NBTError(f"a stroke of circuit {name!r} is named by a "
                           f"non-empty string with no newline in it, not "
                           f"{label!r}")
        if label in found:
            raise NBTError(f"circuit {name!r} names stroke {label!r} twice")
        piston = _cell(stroke.piston, f"the piston of stroke {label!r}")
        state = blocks.get(piston)
        if state is None:
            raise NBTError(f"circuit {name!r} gives stroke {label!r} the "
                           f"piston at {piston}, which is no cell of the "
                           f"circuit")
        if _PISTON_BASE not in classes_of(state.name):
            raise NBTError(f"circuit {name!r} gives stroke {label!r} the "
                           f"piston at {piston}, which holds {state}: a "
                           f"stroke is a piston's")
        if piston in owned:
            first, second = sorted((owned[piston], label))
            raise NBTError(f"circuit {name!r} gives the piston at {piston} "
                           f"two strokes, {first!r} and {second!r}: a piston "
                           f"has one")
        values = stroke.moves
        if (isinstance(values, (tuple, list)) and len(values) == 3
                and all(isinstance(v, int) and not isinstance(v, bool)
                        for v in values)):
            raise NBTError(f"the moves of stroke {label!r} are a tuple of "
                           f"cells, and {tuple(values)!r} is one cell: pass "
                           f"({tuple(values)!r},)")
        moves = []
        for value in _iterated(values, f"the moves of stroke {label!r}"):
            cell = _cell(value, f"a cell among the moves of stroke "
                                f"{label!r}")
            if cell == piston:
                raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                               f"{cell}, its own piston: a stroke moves what "
                               f"stands before its piston")
            if cell not in blocks:
                raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                               f"{cell}, which is no block of the circuit: a "
                               f"stroke moves the machine's own blocks")
            if cell in moves:
                raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                               f"{cell} twice")
            if cell in crops:
                word = _plant_word(crops[cell])
                raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                               f"{cell}, which holds {blocks[cell]}, a "
                               f"{word}: a stroke cuts a {word} and never "
                               f"moves one, so leave it out of the moves")
            moves.append(cell)
        if len(moves) > MAX_PUSH_DEPTH:
            raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                           f"{len(moves)} blocks, and a piston pushes "
                           f"{MAX_PUSH_DEPTH} at most "
                           f"(PistonStructureResolver.MAX_PUSH_DEPTH)")
        returns = stroke.returns
        if not isinstance(returns, bool):
            raise NBTError(f"circuit {name!r} gives stroke {label!r} "
                           f"returns={returns!r}: whether its retraction "
                           f"brings its blocks back is True or False")
        moves.sort()
        step = _facing_step(state)
        for cell in [piston] + moves:
            into = _plus(cell, step)
            if into in moves:
                continue
            kind = space.get(into)
            if kind == "sweep" or into in crops:
                continue
            if into == piston:
                raise NBTError(f"circuit {name!r} has stroke {label!r} move "
                               f"{cell}, which stands behind its own piston "
                               f"and would be pushed into it: a stroke moves "
                               f"what stands before its piston")
            if into in blocks:
                raise NBTError(f"circuit {name!r} has stroke {label!r} push "
                               f"into {into}, which holds {blocks[into]} of "
                               f"the circuit and is none of its moves: name "
                               f"it among them")
            if kind is not None:
                raise NBTError(f"circuit {name!r} has stroke {label!r} push "
                               f"into {into}, which it keeps clear for "
                               f"{kind}: make it 'sweep' in the volume")
            raise NBTError(f"circuit {name!r} has stroke {label!r} push into "
                           f"{into}, which it neither moves nor keeps clear: "
                           f"add it to the volume as 'sweep'")
        owned[piston] = label
        found[label] = Stroke(label, piston, tuple(moves), returns)
    return tuple(found[label] for label in sorted(found))


def _stroke_cells(stroke: Stroke, blocks) -> tuple:
    """The cells ``stroke`` touches, sorted: its piston, the cell its arm
    enters, each move and the cell each lands in."""
    step = _facing_step(blocks[stroke.piston])
    cells = {stroke.piston, _plus(stroke.piston, step)}
    for cell in stroke.moves:
        cells.add(cell)
        cells.add(_plus(cell, step))
    return tuple(sorted(cells))


def _cuts(stroke: Stroke, blocks, crops) -> tuple:
    """The plants' cells ``stroke`` enters, sorted: each of ``crops`` that
    its arm or a block it moves goes into, which the extension cuts. None
    is among the moves: :func:`_strokes` refuses one."""
    step = _facing_step(blocks[stroke.piston])
    entered = {_plus(cell, step) for cell in (stroke.piston, *stroke.moves)}
    return tuple(sorted(cell for cell in entered if cell in crops))


def _crop_cells(parts) -> dict:
    """``{local cell: (block id, ...)}`` of every plant among ``parts`` a
    machine's own work takes away, in cell order: what may stand in its
    cell, the block it plants first (:func:`~.parts._planted`) -- a crop's
    plant alone, or a sapling and then its tree's log."""
    return {cell: ids for cell, ids in sorted(
        (part.at, _planted(part)) for part in parts) if ids}


def _plant_word(ids) -> str:
    """What the plant of a cell of :func:`_crop_cells` is called, by what
    may stand there: ``crop``, which grows itself alone, or ``sapling``,
    which grows into another block."""
    return "crop" if len(ids) == 1 else "sapling"


#: Each unit step, a flight's ``step`` one block along one axis.
_UNIT_STEPS = frozenset(_STEP.values())

#: The words the writer and ``verify`` name a flying machine's other poses
#: by (``standing.flight_poses``), which no flight is named.
_POSE_WORDS = ("rest", "moving", "neither")


def _flight_start(found: dict, flight: Flight) -> tuple:
    """``(carries, shift, spent)``: the rest cells of what ``flight``'s
    chain carries -- its own for a flight from rest, the first in its
    chain's otherwise -- how far from them it starts, the steps of every
    cycle of each flight before it in its chain, summed, and the rest cells
    of the charges a flight before it spent, which it carries no more.
    ``found`` holds every flight its chain names, by name."""
    shift = (0, 0, 0)
    spent: set = set()
    while flight.after is not None:
        flight = found[flight.after]
        shift = _plus(shift, tuple(flight.cycles * value
                                   for value in flight.step))
        spent.update(flight.spends)
    return flight.carries, shift, frozenset(spent)


def _spent_at(found: dict, flight: Flight) -> tuple:
    """Where each charge ``flight`` spends is spent, sorted: its rest cell
    moved by the steps of every cycle of each flight before it in its
    chain and of its own. ``found`` holds every flight its chain names."""
    _, shift, _ = _flight_start(found, flight)
    shift = _plus(shift, tuple(flight.cycles * value
                               for value in flight.step))
    return tuple(sorted(_plus(cell, shift) for cell in flight.spends))


def _flights(flights, blocks: dict, space, ports, name: str,
             charges=frozenset()) -> tuple:
    """``flights`` as a tuple of :class:`Flight` in the order given, each
    cell a tuple of three whole numbers, each cycle a tuple of ``(cell,
    travel)`` pairs and each flight's carries sorted. Refused: a value that
    is no Flight (a ``TypeError``); a name that is no non-empty line of
    text, one of :data:`_POSE_WORDS` -- ``"rest"``, ``"moving"`` and
    ``"neither"``, the words the engine's other poses are named by -- or
    one taken; a port that is no port of the circuit, or no hand
    port; a step that is no unit step, one block along one axis; cycles
    that are no whole number, 1 or more; an empty cycle, a travel that is
    no pair of a cell and one of :data:`TRAVELS`; ``after`` that names no
    flight declared before it; a flight from rest that carries nothing, a
    single cell given for its carries, a carried cell that is no block of
    the circuit or one named twice, and carries given beside ``after``;
    and the geometry: every cell carried, ``k`` steps on for ``k`` 1 to
    its cycles, is a carried cell at rest or a volume cell kept for
    ``flight``; every travel is made by a piston it carries, where the
    cycle has moved it -- the first at its start cell, each later one at
    its start cell or a step on -- a ``"drop"`` or a ``"retract"``
    follows an ``"extend"`` of the same piston, no piston extends twice
    without one between, and none is left out when the cycle ends, since a
    cycle repeats. A flight's ``spends`` are rest cells of charges its
    chain carries (``charges``, the cells of the circuit's
    :meth:`~.parts.Part.tnt` parts), none spent by a flight before it:
    refused, a single cell given for them, a cell named twice, a cell its
    chain does not carry, or carries no more, and a carried block that is
    no charge. Nothing here asks whether
    the game flies it: that is the writer's check, against the motion
    model, and the game's runs."""
    found: dict = {}
    for flight in _iterated(flights, f"the flights of circuit {name!r}"):
        if not isinstance(flight, Flight):
            raise TypeError(f"the flights of circuit {name!r} are Flight "
                            f"values, Flight(name, port, cycle, step, "
                            f"cycles, carries=, after=), and {flight!r} is "
                            f"not one")
        label = flight.name
        if not isinstance(label, str) or not label or "\n" in label:
            raise NBTError(f"a flight of circuit {name!r} is named by a "
                           f"non-empty string with no newline in it, not "
                           f"{label!r}")
        if label in _POSE_WORDS:
            words = _listed(repr(word) for word in _POSE_WORDS)
            raise NBTError(f"circuit {name!r} names a flight {label!r}, one "
                           f"of {words}: those name the engine's other "
                           f"poses, and no flight takes one")
        if label in found:
            raise NBTError(f"circuit {name!r} names flight {label!r} twice")
        port = ports.get(flight.port) if isinstance(flight.port, str) else None
        if port is None:
            raise NBTError(f"circuit {name!r} starts flight {label!r} from "
                           f"port {flight.port!r}, which it does not have")
        if port.kind != HAND:
            raise NBTError(f"circuit {name!r} starts flight {label!r} from "
                           f"port {port.name!r}, a {port.kind} port: a "
                           f"flight is started by hand")
        step = _cell(flight.step, f"the step of flight {label!r}")
        if step not in _UNIT_STEPS:
            raise NBTError(f"circuit {name!r} gives flight {label!r} the step "
                           f"{step}, which is no unit step: one block along "
                           f"one axis, such as (1, 0, 0)")
        cycles = flight.cycles
        if (isinstance(cycles, bool) or not isinstance(cycles, int)
                or cycles < 1):
            raise NBTError(f"circuit {name!r} flies flight {label!r} a whole "
                           f"number of cycles, 1 or more, not {cycles!r}")
        cycle = []
        for entry in _iterated(flight.cycle, f"the travels of the cycle "
                                             f"of flight {label!r}"):
            try:
                at, travel = entry
            except (TypeError, ValueError):
                raise NBTError(f"a travel of flight {label!r} is a pair, "
                               f"(piston cell, one of {', '.join(TRAVELS)}), "
                               f"not {entry!r}") from None
            at = _cell(at, f"the piston of a travel of flight {label!r}")
            if not isinstance(travel, str) or travel not in TRAVELS:
                raise NBTError(f"circuit {name!r} gives flight {label!r} the "
                               f"travel {travel!r} at {at}, which is none of "
                               f"{_listed(TRAVELS)}")
            cycle.append((at, travel))
        if not cycle:
            raise NBTError(f"circuit {name!r} gives flight {label!r} no "
                           f"travel: its cycle is the travels its pistons "
                           f"make, in order")
        after = flight.after
        values = flight.carries
        if after is not None:
            if not isinstance(after, str) or after not in found:
                raise NBTError(f"circuit {name!r} starts flight {label!r} "
                               f"after {after!r}, which is no flight "
                               f"declared before it")
            if isinstance(values, (tuple, list)) and not values:
                carries: tuple = ()
            else:
                raise NBTError(f"circuit {name!r} gives flight {label!r} "
                               f"carries and starts it after {after!r}: it "
                               f"carries what {after!r} carried, from where "
                               f"that flight ends")
        else:
            if (isinstance(values, (tuple, list)) and len(values) == 3
                    and all(isinstance(v, int) and not isinstance(v, bool)
                            for v in values)):
                raise NBTError(f"the carries of flight {label!r} are a tuple "
                               f"of cells, and {tuple(values)!r} is one "
                               f"cell: pass ({tuple(values)!r},)")
            held = []
            for value in _iterated(values,
                                   f"the carries of flight {label!r}"):
                cell = _cell(value, f"a cell flight {label!r} carries")
                if cell not in blocks:
                    raise NBTError(f"circuit {name!r} has flight {label!r} "
                                   f"carry {cell}, which is no block of the "
                                   f"circuit: a flight carries the machine's "
                                   f"own blocks")
                if cell in held:
                    raise NBTError(f"circuit {name!r} has flight {label!r} "
                                   f"carry {cell} twice")
                held.append(cell)
            if not held:
                raise NBTError(f"circuit {name!r} gives flight {label!r} "
                               f"nothing to carry: name the cells of the "
                               f"blocks it carries, carries=(...)")
            carries = tuple(sorted(held))
        given = flight.spends
        if (isinstance(given, (tuple, list)) and len(given) == 3
                and all(isinstance(v, int) and not isinstance(v, bool)
                        for v in given)):
            raise NBTError(f"the spends of flight {label!r} are a tuple of "
                           f"cells, and {tuple(given)!r} is one cell: pass "
                           f"({tuple(given)!r},)")
        spending = []
        for value in _iterated(given, f"the spends of flight {label!r}"):
            cell = _cell(value, f"a cell flight {label!r} spends")
            if cell in spending:
                raise NBTError(f"circuit {name!r} has flight {label!r} spend "
                               f"{cell} twice")
            spending.append(cell)
        made = Flight(label, port.name, tuple(cycle), step, cycles, carries,
                      after, tuple(sorted(spending)))
        root, shift, spent = _flight_start(found, made)
        for cell in made.spends:
            if cell not in root or cell in spent:
                gone = (f", which flight {after!r}'s chain spent before it"
                        if cell in spent else
                        ", which it does not carry")
                raise NBTError(f"circuit {name!r} has flight {label!r} spend "
                               f"{cell}{gone}: a flight spends a charge it "
                               f"carries, named by the charge's rest cell")
            if cell not in charges:
                raise NBTError(f"circuit {name!r} has flight {label!r} spend "
                               f"{cell}, which holds {blocks[cell]}: a flight "
                               f"spends a charge, Part.tnt, and leaves every "
                               f"other block it carries where it lands")
        rest = set(root)
        start = {_plus(cell, shift): cell for cell in root
                 if cell not in spent}
        for k in range(1, cycles + 1):
            for cell in sorted(start):
                into = _plus(cell, tuple(k * value for value in step))
                if into in rest:
                    continue
                kind = space.get(into)
                if kind == "flight":
                    continue
                said = (f"circuit {name!r} flies flight {label!r} into "
                        f"{into}, {k} {'cycle' if k == 1 else 'cycles'} "
                        f"along")
                if into in blocks:
                    raise NBTError(f"{said}, which holds {blocks[into]} of "
                                   f"the circuit and is none of what it "
                                   f"carries")
                if kind is not None:
                    raise NBTError(f"{said}, which it keeps clear for "
                                   f"{kind}: make it 'flight' in the volume")
                raise NBTError(f"{said}, which it neither carries nor keeps "
                               f"clear: add it to the volume as 'flight'")
        last: dict = {}
        for index, (at, travel) in enumerate(cycle, 1):
            reach = [at] if index == 1 else [at, _plus(at, tuple(
                -value for value in step))]
            if not any(cell in start
                       and _PISTON_BASE in classes_of(
                           blocks[start[cell]].name)
                       for cell in reach):
                where = ("at the flight's start" if index == 1 else
                         "at the flight's start or a step on from it")
                raise NBTError(f"circuit {name!r} names {at} in travel "
                               f"{index} of flight {label!r}, where no "
                               f"piston it carries stands {where}: a cycle "
                               f"names each piston where its travel finds "
                               f"it")
            if travel != "extend" and last.get(at) != "extend":
                raise NBTError(f"travel {index} of flight {label!r} of "
                               f"circuit {name!r} is a {travel} of the "
                               f"piston at {at}, and no extend of it comes "
                               f"before: a drop or a retract follows an "
                               f"extend of the same piston")
            if travel == "extend" and last.get(at) == "extend":
                raise NBTError(f"travel {index} of flight {label!r} of "
                               f"circuit {name!r} extends the piston at "
                               f"{at} again, before a drop or a retract of "
                               f"it: a piston out cannot go out")
            last[at] = travel
        still_out = sorted(at for at, travel in last.items()
                           if travel == "extend")
        if still_out:
            raise NBTError(f"flight {label!r} of circuit {name!r} ends its "
                           f"cycle with the "
                           f"{'piston' if len(still_out) == 1 else 'pistons'}"
                           f" at {_listed(str(at) for at in still_out)} "
                           f"still out: a cycle that repeats brings back "
                           f"every piston it extends, by a drop or a "
                           f"retract")
        found[label] = made
    return tuple(found.values())


def _flight_pose(flights, blocks, name: str, label: str, k) -> dict:
    """The cells with what flight ``label`` carries ``k`` cycles along it,
    after the flights before it in its chain: :meth:`Circuit.flight_pose`,
    its refusals among it."""
    found = {flight.name: flight for flight in flights}
    flight = found.get(label)
    if flight is None:
        names = _listed(repr(flight.name) for flight in flights)
        raise NBTError(f"circuit {name!r} has no flight {label!r}: its "
                       f"flights are {names or 'none'}")
    if (isinstance(k, bool) or not isinstance(k, int)
            or not 0 <= k <= flight.cycles):
        raise NBTError(f"flight {label!r} of circuit {name!r} flies "
                       f"{_count(flight.cycles, 'cycle')}, and a pose of it "
                       f"is 0 to {flight.cycles} cycles along, not {k!r}")
    root, shift, spent = _flight_start(found, flight)
    if k == flight.cycles:
        spent = spent | frozenset(flight.spends)
    shift = _plus(shift, tuple(k * value for value in flight.step))
    posed = dict(blocks)
    for cell in root:
        del posed[cell]
    for cell in root:
        if cell not in spent:
            posed[_plus(cell, shift)] = blocks[cell]
    return dict(sorted(posed.items()))


def _span(cells) -> tuple:
    """``((x0, y0, z0), (x1, y1, z1))``: the bounding box of ``cells``."""
    cells = list(cells)
    return (tuple(min(cell[axis] for cell in cells) for axis in range(3)),
            tuple(max(cell[axis] for cell in cells) for axis in range(3)))


def _count(n: int, one: str, many: str | None = None) -> str:
    """``n`` of something, said as a count."""
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _some(cells) -> str:
    """The first eight of ``cells``, and how many more there are."""
    said = [str(cell) for cell in cells[:8]]
    if len(cells) > 8:
        said.append(f"{len(cells) - 8} more")
    return _listed(said)


def _listed(items) -> str:
    """Words joined as a list is said: ``a``, ``a and b``, ``a, b and c``."""
    items = list(items)
    if len(items) < 3:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


# --------------------------------------------------------------------------
# Composing one
# --------------------------------------------------------------------------

def _plus(cell, shift) -> tuple:
    """``cell`` moved by ``shift``."""
    return (cell[0] + shift[0], cell[1] + shift[1], cell[2] + shift[2])


def _flipped(cell) -> tuple:
    """``cell`` in the other hand: ``(-a, u, o)``."""
    return (-cell[0], cell[1], cell[2])


def _mirrored_part(part: Part) -> Part:
    """``part`` in the other hand: its state as :data:`_MIRROR` turns it,
    at its cell mirrored, and the part that state is (``_inferred``) with
    what its block entity holds, its casing mark and role kept. An entity part,
    which writes no state, is made again by its own constructor at its
    cell mirrored, a frame hung on the side :data:`_MIRROR` heads its
    ``on`` to and everything else of its intent -- what it holds, its
    turns, its glow, a cart's kind and items -- as it is, as the game's
    ``HangingEntity.mirror`` turns a frame's direction alone (javap,
    26.3). A stream, whose state no turn moves and which no state alone
    names, is made again by its own constructor at its cell mirrored, its
    unit and captured cell as they are; and so are lava and turf, which no
    turn moves and which a state alone would read back as found and as a
    plain block."""
    if part.kind in ("stream", "lava", "turf"):
        return _rebuilt_part(part.kind, _flipped(part.at),
                             tuple(part.intent.items()))
    if part.occupant is not None:
        intent = dict(part.intent)
        if "on" in intent:
            intent["on"] = _MIRROR.heading(intent["on"])
        return _rebuilt_part(part.kind, _flipped(part.at),
                             tuple(intent.items()))
    (cell, state), = part.cells.items()
    at = _flipped(cell)
    found = _inferred(at, _MIRROR.state(state), contents=part.contents)
    if part.casing:
        return Part.block(at, found.intent["block"],
                          casing=True if part.role is None else part.role)
    return found


def _moved_part(part: Part, shift) -> Part:
    """``part`` made again by its own constructor, its intent as it is, at
    its anchor moved by ``shift``."""
    return _rebuilt_part(part.kind, _plus(part.at, shift),
                         tuple(part.intent.items()))


def _shifted(circuit: "Circuit", shift, *, name: str,
             suffix: str = "", tiles: bool = False) -> "Circuit":
    """``circuit`` with every cell, stand, net cell, volume cell, stroke
    cell, flight cell, growth cell, pen, spawner cell, catch cell and
    summons cell moved by ``shift``, each port's, net's, stroke's and
    flight's name given ``suffix`` (a flight's port and the flight it starts
    after too), and named ``name``: made again through the constructor, so
    settled afresh. Its tiles move with it where ``tiles`` says so, and are
    left out otherwise."""
    return Circuit(
        [_moved_part(part, shift) for part in circuit._parts], name=name,
        ports=[Port(port.name + suffix, _plus(port.cell, shift), port.face,
                    port.kind,
                    None if port.stand is None else _plus(port.stand, shift),
                    port.walked)
               for port in circuit._ports.values()],
        nets=[net._replace(
                  name=net.name + suffix,
                  sources=tuple(_plus(cell, shift) for cell in net.sources),
                  sinks=tuple(_plus(cell, shift) for cell in net.sinks))
              for net in circuit._nets],
        volume={_plus(cell, shift): kind
                for cell, kind in circuit._volume.items()},
        strokes=[stroke._replace(
                     name=stroke.name + suffix,
                     piston=_plus(stroke.piston, shift),
                     moves=tuple(_plus(cell, shift) for cell in stroke.moves))
                 for stroke in circuit._strokes],
        flights=[flight._replace(
                     name=flight.name + suffix, port=flight.port + suffix,
                     cycle=tuple((_plus(cell, shift), travel)
                                 for cell, travel in flight.cycle),
                     carries=tuple(_plus(cell, shift)
                                   for cell in flight.carries),
                     after=(None if flight.after is None
                            else flight.after + suffix),
                     spends=tuple(_plus(cell, shift)
                                  for cell in flight.spends))
                 for flight in circuit._flights],
        grows={_plus(cell, shift): grown
               for cell, grown in circuit._grows.items()},
        tiles=(_moved_tiles(circuit._tiles,
                            lambda cell: _plus(cell, shift))
               if tiles else None),
        pens={_plus(cell, shift): kind
              for cell, kind in circuit._pens.items()},
        spawners={_plus(cell, shift): kinds
                  for cell, kinds in circuit._spawners.items()},
        catches=[_plus(cell, shift) for cell in circuit._catches],
        quarry=circuit._quarry,
        summons=[_plus(cell, shift) for cell in circuit._summons])


def _mirrored_provenance(made):
    """How a circuit was made, told in the other hand: a join of its
    members mirrored, a tiling of its unit mirrored stepping the other way
    across; a circuit read off a world or a file was read there."""
    if isinstance(made, Joined):
        return Joined(tuple(member.mirrored() for member in made.members),
                      made.connect)
    if isinstance(made, Tiled):
        sa, su, so = made.step
        return Tiled(made.unit.mirrored(), made.count, (-sa, su, so),
                     made.chain)
    return made


#: Blocks no growth names, each with why: what a writer would then leave
#: standing in a grown cell as the world has it.
_NEVER_GROWN = {
    "minecraft:lava": "lava grows nowhere, and the writer refuses it",
    "minecraft:structure_void": "a structure void is a paste's mark for a "
                                "cell it leaves alone, never a block that "
                                "stands",
}


def _growth(grows, blocks: dict, space, name: str, crops=None):
    """``grows`` as a read-only ``{cell: (block id, ...)}`` in cell order,
    each cell's ids sorted and once each. Refused (``NBTError``): a value
    that is no mapping; a malformed cell; a cell that is neither one the
    circuit puts a block in nor one it keeps clear -- an entity's cell
    among them; no block named; a block named with its properties, since
    a growth is a block whatever they are; any of the game's airs, since a
    cell left empty is volume; a block that keeps a block entity, which
    no growth brings; and lava or a structure void (``_NEVER_GROWN``). An
    id the game lacks is the registry's
    :class:`~heaton_voxel.craft.errors.IllegalBlock`, which names the
    nearest real ones; a value that is no block id is a ``TypeError``.

    Each plant's cell (``crops``, :func:`_crop_cells`: a crop's own plant,
    or a sapling and its tree's log) grows those without being told, so a
    caller need not name them, and one naming anything else there --
    another block, or its plant beside another, or a sapling with no log --
    is refused (``NBTError``)."""
    crops = crops or {}
    if grows is None:
        grows = {}
    try:
        items = list(grows.items())
    except AttributeError:
        raise NBTError(f"the growth of circuit {name!r} is a mapping of "
                       f"local cells to the block ids that may stand there "
                       f"besides what the rule lays, not "
                       f"{type(grows).__name__}") from None
    found: dict = {}
    for key, ids in items:
        cell = _cell(key, f"a growth cell of circuit {name!r}")
        if cell not in blocks and cell not in space:
            raise NBTError(f"circuit {name!r} names {cell} among the cells a "
                           f"block grows into, and it is neither a cell it "
                           f"puts a block in nor one it keeps clear: a "
                           f"plant grows into the volume, or the game swaps "
                           f"a part's own block")
        if cell in found:
            raise NBTError(f"circuit {name!r} names {cell} twice in its "
                           f"growth")
        if isinstance(ids, str):
            raise TypeError(f"circuit {name!r} gives {cell} the growth "
                            f"{ids!r}, and a growth is a tuple of block ids: "
                            f"({ids!r},)")
        given = _iterated(ids, f"the blocks that grow at {cell} of circuit "
                               f"{name!r}")
        if not given:
            raise NBTError(f"circuit {name!r} names {cell} among the cells a "
                           f"block grows into, and names no block")
        held = set()
        for block in given:
            if not isinstance(block, str):
                raise TypeError(f"circuit {name!r} names {block!r} among the "
                                f"blocks that grow at {cell}, and a growth "
                                f"is a block id")
            if "[" in block:
                raise NBTError(f"circuit {name!r} names {block} among the "
                               f"blocks that grow at {cell}: a growth is a "
                               f"block by its id, whatever its properties, "
                               f"so name it without them")
            whole = check_state(block).name
            if _empty(BlockState(whole)):
                raise NBTError(f"circuit {name!r} names {whole} among the "
                               f"blocks that grow at {cell}, and nothing "
                               f"grows as air: a cell left empty is volume")
            if block_entity_of(whole) is not None:
                raise NBTError(f"circuit {name!r} names {whole} among the "
                               f"blocks that grow at {cell}, which keeps a "
                               f"block entity, and no growth brings one")
            if whole in _NEVER_GROWN:
                raise NBTError(f"circuit {name!r} names {whole} among the "
                               f"blocks that grow at {cell}: "
                               f"{_NEVER_GROWN[whole]}")
            held.add(whole)
        found[cell] = tuple(sorted(held))
    for cell, ids in crops.items():
        named = found.get(cell)
        grown = tuple(sorted(ids))
        if named is not None and named != grown:
            if _plant_word(ids) == "crop":
                holds = (f"a crop of {ids[0]}: a crop's cell grows its own "
                         f"plant and nothing else, and the circuit names it "
                         f"there itself")
            else:
                holds = (f"{ids[0]}: a sapling's cell grows the sapling and "
                         f"its tree's log, {ids[1]}, and nothing else, and "
                         f"the circuit names both there itself")
            raise NBTError(f"circuit {name!r} names {', '.join(named)} among "
                           f"the blocks that grow at {cell}, which holds "
                           f"{holds}")
        found[cell] = grown
    return MappingProxyType(dict(sorted(found.items())))


def _penned(pens, blocks: dict, space, stalls: tuple, name: str):
    """``pens`` as a read-only ``{cell: entity type}`` in cell order: for
    each cell the circuit puts a block in or keeps clear, the kind of the
    owner's animal that may stand there, a whole id the game saves. None is
    none. Refused (``NBTError``): pens that are no mapping; a cell that is
    no three whole numbers, or neither a cell of its blocks nor of its
    volume; a kind that is no text, no entity type the game saves (in the
    item registry's words), or one a part of a circuit puts in a cell
    (:data:`_PART_ENTITIES`), which is the rule's own, never the owner's
    stock -- a villager among them only where a part of this circuit lays
    one, at one of ``stalls``: the circuit's villagers are then its own, and
    which of two is whose nothing could say."""
    if pens is None:
        return MappingProxyType({})
    try:
        items = list(pens.items())
    except AttributeError:
        raise NBTError(f"the pens of circuit {name!r} are a mapping of its "
                       f"cells to the kind of animal each holds, not "
                       f"{type(pens).__name__}") from None
    found: dict = {}
    for cell, kind in items:
        cell = _cell(cell, f"a pen cell of circuit {name!r}")
        if cell not in blocks and cell not in space:
            raise NBTError(f"circuit {name!r} pens {kind!r} at {cell}, which "
                           f"is neither a cell it puts a block in nor one it "
                           f"keeps clear: a pen is a cell of the circuit's "
                           f"own")
        if not isinstance(kind, str):
            raise NBTError(f"circuit {name!r} pens {kind!r} at {cell}, and a "
                           f"pen's kind is an entity type by its id")
        try:
            whole = check_entity(kind)
        except Refused as error:
            raise NBTError(f"circuit {name!r} pens {kind!r} at {cell}: "
                           f"{error}") from None
        if whole == VILLAGER:
            if stalls:
                raise NBTError(f"circuit {name!r} pens {whole} at {cell}, and "
                               f"lays a villager of its own at {stalls[0]}, "
                               f"Part.villager: a circuit's villagers stand "
                               f"in its stalls or in the owner's pens, never "
                               f"both")
        elif whole in _PART_ENTITIES:
            raise NBTError(f"circuit {name!r} pens {whole} at {cell}, which "
                           f"a part puts in a circuit: a pen holds the "
                           f"owner's animals, and a part's entity is the "
                           f"rule's own")
        if cell in found:
            raise NBTError(f"circuit {name!r} pens {cell} twice")
        found[cell] = whole
    return MappingProxyType(dict(sorted(found.items())))


def _spawned(spawners, blocks: dict, space, occupants, name: str):
    """``spawners`` as a read-only ``{cell: (entity type, ...)}`` in cell
    order: for each cell a spawner must stand in, the kinds it may be of,
    whole ids in the order given, which is the order a refusal says them
    in. None is none. Refused (``NBTError``): spawners that are no mapping;
    a cell that is no three whole numbers, one named twice, or one the
    circuit puts a block or an entity in or keeps clear, since the spawner
    is the world's and a write would take it away; no kind named, a kind
    named twice, or one that is no entity type the game saves (in the item
    registry's words). A kind that is no text, or one text where a tuple of
    them belongs, is a ``TypeError``."""
    if spawners is None:
        return MappingProxyType({})
    try:
        items = list(spawners.items())
    except AttributeError:
        raise NBTError(f"the spawners of circuit {name!r} are a mapping of "
                       f"local cells to the kinds of mob the spawner there "
                       f"may be of, not {type(spawners).__name__}") from None
    found: dict = {}
    for key, kinds in items:
        cell = _cell(key, f"a spawner cell of circuit {name!r}")
        does = None
        if cell in blocks:
            does = f"puts {_bare(blocks[cell].name)} there"
        elif cell in occupants:
            does = f"puts its {_entity_word(occupants[cell])} there"
        elif cell in space:
            does = f"keeps it clear for {space[cell]}"
        if does is not None:
            raise NBTError(f"circuit {name!r} needs a spawner at {cell}, and "
                           f"{does}: a spawner is the world's, so its cell "
                           f"is one the circuit neither lays nor keeps "
                           f"clear")
        if cell in found:
            raise NBTError(f"circuit {name!r} names a spawner at {cell} "
                           f"twice")
        if isinstance(kinds, str):
            raise TypeError(f"circuit {name!r} gives the spawner at {cell} "
                            f"the kinds {kinds!r}, and they are a tuple of "
                            f"entity types: ({kinds!r},)")
        held: list = []
        for kind in _iterated(kinds, f"the kinds of the spawner at {cell} "
                                     f"of circuit {name!r}"):
            if not isinstance(kind, str):
                raise TypeError(f"circuit {name!r} names {kind!r} among the "
                                f"kinds of the spawner at {cell}, and a kind "
                                f"is an entity type by its id")
            try:
                whole = check_entity(kind)
            except Refused as error:
                raise NBTError(f"circuit {name!r} names {kind!r} among the "
                               f"kinds of the spawner at {cell}: "
                               f"{error}") from None
            if whole in held:
                raise NBTError(f"circuit {name!r} names {whole} twice among "
                               f"the kinds of the spawner at {cell}")
            held.append(whole)
        if not held:
            raise NBTError(f"circuit {name!r} needs a spawner at {cell}, and "
                           f"names no kind of mob it may be of")
        found[cell] = tuple(held)
    return MappingProxyType(dict(sorted(found.items())))


def _caught(catches, blocks: dict, owners: dict, space, name: str) -> tuple:
    """``catches`` as a sorted tuple of cells, each one monsters are
    brought into by the machine's own work. None is none. Refused
    (``NBTError``): a value that is no cells; a cell named twice; and a cell
    that is neither one the circuit keeps clear, nor one it lays as water --
    a source or a stream -- nor a hopper's nor a portal's
    (:data:`_CATCHING`): a mob stands in no other cell of a circuit, one an
    entity of it holds among them."""
    if catches is None:
        return ()
    found = _cell_tuple(catches, f"the catches of circuit {name!r}")
    for cell in found:
        if cell in space:
            continue
        if cell in blocks:
            if owners[cell].kind in _CATCHING:
                continue
            does = f"where it puts {_noun(owners[cell], blocks[cell])}"
        else:
            does = "which it neither lays nor keeps clear"
        raise NBTError(f"circuit {name!r} brings monsters into {cell}, "
                       f"{does}: a catch is a cell it keeps clear, lays as "
                       f"water, or a hopper's or a portal's")
    return found


def _quarried(quarry, caught: tuple, name: str) -> tuple:
    """``quarry`` as a tuple of whole entity types, in the order given, the
    kinds the circuit's catches ``caught`` hold in place of
    :data:`~.ecology.MONSTERS`. None is none, and so is an empty one.
    Refused: a value that is no list of kinds, or a kind that is no text, a
    ``TypeError``; and (``NBTError``) a kind that is no entity type the game
    saves (in the item registry's words), one named twice, and a quarry of a
    circuit that catches nothing, which would say nothing."""
    if quarry is None:
        return ()
    held: list = []
    for kind in _iterated(quarry, f"the kinds in the quarry of circuit "
                                  f"{name!r}"):
        if not isinstance(kind, str):
            raise TypeError(f"circuit {name!r} names {kind!r} in its quarry, "
                            f"and a kind is an entity type by its id")
        try:
            whole = check_entity(kind)
        except Refused as error:
            raise NBTError(f"circuit {name!r} names {kind!r} in its quarry: "
                           f"{error}") from None
        if whole in held:
            raise NBTError(f"circuit {name!r} names {whole} twice in its "
                           f"quarry")
        held.append(whole)
    if held and not caught:
        raise NBTError(f"circuit {name!r} names a quarry, {_listed(held)}, "
                       f"and catches nothing: a quarry is what its catches "
                       f"hold, so name the cells, catches=")
    return tuple(held)


def _summoned(summons, pens, blocks: dict, name: str) -> tuple:
    """``summons`` as a sorted tuple of feet cells, held to the circuit's
    own cells alone: exactly the cells the villagers it pens (``pens``, as
    :func:`_penned` gives them) may summon an iron golem into by the game's
    rule (:func:`~.ecology.golem_floors`), everything it does not lay read
    as air. None is none, and so is an empty one. Refused (``NBTError``): a
    value that is no cells; a cell named twice; summons with no villager
    penned; a cell named that the rule does not give; and one the rule gives
    that is not named."""
    if summons is None:
        return ()
    found = _cell_tuple(summons, f"the summons of circuit {name!r}")
    if not found:
        return ()
    keepers = [cell for cell, kind in pens.items() if kind == VILLAGER]
    if not keepers:
        raise NBTError(f"circuit {name!r} says a golem may be summoned into "
                       f"{found[0]}, and pens no villager: a golem is "
                       f"summoned by a villager that sees a monster, so say "
                       f"where they stand, pens=")
    floors = golem_floors(PlanView.of(blocks), keepers).cells
    wrong = sorted(set(found) - set(floors))
    if wrong:
        raise NBTError(f"circuit {name!r} says a golem may be summoned into "
                       f"{_some(wrong)}, and by the game's rule none is, "
                       f"from any cell it pens a villager in "
                       f"(ecology.golem_floors)")
    left = sorted(set(floors) - set(found))
    if left:
        raise NBTError(f"circuit {name!r} leaves {_some(left)} out of its "
                       f"summons, where a villager it pens may summon a "
                       f"golem by the game's rule (ecology.golem_floors): "
                       f"name it, or lay what no golem is summoned on under "
                       f"it, glass or a bottom slab")
    return found


def _cell_tuple(values, what: str) -> tuple:
    """``values``, an iterable of cells, as a sorted tuple of three whole
    numbers each; a cell named twice is an ``NBTError``."""
    found = []
    for value in _iterated(values, what):
        cell = _cell(value, f"a cell of {what}")
        if cell in found:
            raise NBTError(f"{what} name {cell} twice")
        found.append(cell)
    return tuple(sorted(found))


def _class_stack(entry, items: tuple) -> None:
    """Say a stack's compound ``entry`` as its class: its ``id`` ``~`` and
    the item's stack size where the item is one of ``items``."""
    item = str(entry["id"])
    if item in items:
        entry["id"] = TagString(f"~{stack_size(item)}")


def _held_said(held, items: tuple) -> str:
    """What a block entity or an entity holds (a
    :class:`~heaton_voxel.craft.contents.Contents` or an
    :class:`~heaton_voxel.craft.contents.Occupant`), as its canonical text
    with each stack of an item of ``items`` said as ``~`` and its stack
    size: the same text for two units that hold different items of the
    class. A raw value is said as it is."""
    if not items or held.raw:
        return held.canonical()
    tag = held.intent()
    for entry in tag.get("Items", ()):
        _class_stack(entry, items)
    if "Item" in tag:
        _class_stack(tag["Item"], items)
    return to_snbt(tag)


def _tile_entries(cell, owners, hung, space, grows, items, *,
                  state=None, heading=None) -> tuple:
    """What a cell of a tiled circuit holds, as a tiling text says it: one
    entry a thing, the part in it, its volume kind, its growth. A block
    part is its kind and its state as the part was given it, never as
    settled, with what its block entity holds; an entity part its kind, the
    entity's type, the side of its cell a frame hangs on (``-`` for a cart)
    and what it holds; each stack of an item of ``items`` said as its class
    (:func:`_held_said`). ``state`` and ``heading`` turn a state and a side
    for a placed text; None leaves them as they are."""
    entries = []
    part = owners.get(cell)
    if part is not None:
        given = part.cells[cell]
        if state is not None:
            given = state(given)
        text = f"part {part.kind} {state_text(given)}"
        if part.contents is not None:
            text += (f" {part.contents.kind} "
                     f"{_held_said(part.contents, items)}")
        entries.append(text)
    part = hung.get(cell)
    if part is not None:
        held = part.occupant
        on = held.on
        if on is not None and heading is not None:
            on = heading(on)
        entries.append(f"entity {part.kind} {held.kind} {on or '-'} "
                       f"{_held_said(held, items)}")
    kind = space.get(cell)
    if kind is not None:
        entries.append(f"volume {kind}")
    grown = grows.get(cell)
    if grown is not None:
        entries.append(f"grows {','.join(grown)}")
    return tuple(entries)


def _tile_said(entries: tuple) -> str:
    """A cell's tiling entries in words, for a refusal."""
    return "; ".join(entries) if entries else "nothing"


def _tiling(tiles, owners: dict, hung: dict, space, grows, name: str):
    """``tiles`` as the :class:`Tiles` a circuit keeps, its cells sorted
    and its items whole ids, sorted -- or None for None -- held as made:
    every copy ``k`` holds what copy 0 holds, cell for cell
    (:func:`_tile_entries`).

    Refused (``NBTError``, naming the circuit): a count that is no whole
    number of 1 or more; a step that is not three whole numbers or moves
    nothing; no unit cell; a unit or tail cell named twice, or holding
    nothing of the circuit's; a cell in both the unit and the tail; copies
    that overlap one another or the tail; and a copy that differs from copy
    0, naming the cell and what each holds. An item the game lacks is the
    item checks' ``IllegalItem``; a value that is no :class:`Tiles`, and
    items that are no ids, a ``TypeError``."""
    if tiles is None:
        return None
    if not isinstance(tiles, Tiles):
        raise TypeError(f"the tiles of circuit {name!r} are a Tiles value, "
                        f"not {tiles!r}")
    count = tiles.count
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise NBTError(f"circuit {name!r} tiles a whole number of units, 1 "
                       f"or more, not {count!r}")
    step = _cell(tiles.step, f"the step circuit {name!r} tiles by")
    if step == (0, 0, 0):
        raise NBTError(f"circuit {name!r} tiles by a step that moves each "
                       f"copy, and (0, 0, 0) moves none")
    unit = _cell_tuple(tiles.unit, f"the unit of circuit {name!r}")
    tail = _cell_tuple(tiles.tail, f"the tail of circuit {name!r}")
    if not unit:
        raise NBTError(f"circuit {name!r} tiles a unit of no cells")
    if isinstance(tiles.items, str):
        raise TypeError(f"the items of circuit {name!r}'s tiles are a tuple "
                        f"of item ids: ({tiles.items!r},)")
    items = []
    for item in _iterated(tiles.items, f"the items of circuit {name!r}'s "
                                       f"tiles"):
        if not isinstance(item, str):
            raise TypeError(f"the items of circuit {name!r}'s tiles are item "
                            f"ids, and {item!r} is not one")
        items.append(check_item(item))
    items = tuple(sorted(set(items)))
    for what, cells in (("unit", unit), ("tail", tail)):
        for cell in cells:
            if cell not in owners and cell not in hung and cell not in space:
                raise NBTError(f"circuit {name!r} names {cell} in the {what} "
                               f"of its tiles, and it holds nothing of the "
                               f"circuit's: no part, no entity, no volume")
    both = sorted(set(unit) & set(tail))
    if both:
        raise NBTError(f"circuit {name!r} names {both[0]} in both the unit "
                       f"and the tail of its tiles")
    taken = {cell: "the tail" for cell in tail}
    taken.update((cell, "copy 0") for cell in unit)
    first = {cell: _tile_entries(cell, owners, hung, space, grows, items)
             for cell in unit}
    # One copy at a time, each checked whole before the next is laid out,
    # so a count past what the circuit holds is refused at the first copy
    # that holds nothing rather than after every copy has been counted.
    for k in range(1, count):
        shift = (k * step[0], k * step[1], k * step[2])
        for cell in unit:
            there = _plus(cell, shift)
            other = taken.get(there)
            if other is not None:
                raise NBTError(f"copy {k} of the unit of circuit {name!r} "
                               f"stands at {there}, which is {other}'s: the "
                               f"copies of a unit and its tail do not "
                               f"overlap")
            taken[there] = f"copy {k}"
        for cell in unit:
            there = _plus(cell, shift)
            found = _tile_entries(there, owners, hung, space, grows, items)
            if found != first[cell]:
                raise NBTError(f"copy {k} of the unit of circuit {name!r} "
                               f"differs from copy 0 at {there}: copy 0 holds "
                               f"{_tile_said(first[cell])} at {cell}, and copy {k} "
                               f"holds {_tile_said(found)}")
    return Tiles(count, step, unit, tail, items)


def _moved_tiles(tiles, move, step=None):
    """``tiles`` with each cell through ``move`` and its step ``step`` (its
    own where None); None for None."""
    if tiles is None:
        return None
    return Tiles(tiles.count, tiles.step if step is None else step,
                 tuple(map(move, tiles.unit)), tuple(map(move, tiles.tail)),
                 tiles.items)


def _renames(renames, existing, what: str, name: str) -> dict:
    """``renames``, ``{old: new}`` for ``existing``'s names of one kind, or
    None for none, checked: every old name one ``existing`` holds, no two
    renamed to one, and none to a name another keeps."""
    if renames is None:
        return {}
    try:
        items = list(renames.items())
    except AttributeError:
        raise NBTError(f"the {what} renames of circuit {name!r} are a mapping "
                       f"of old names to new ones, not "
                       f"{type(renames).__name__}") from None
    found: dict = {}
    taken: dict = {}
    for old, new in items:
        if old not in existing:
            names = _listed(repr(label) for label in existing) or "none"
            raise NBTError(f"circuit {name!r} has no {what} {old!r} to "
                           f"rename: its {what}s are {names}")
        if not isinstance(new, str) or not new:
            raise NBTError(f"a {what} of circuit {name!r} is named by a "
                           f"non-empty string, not {new!r}")
        if new in taken:
            raise NBTError(f"circuit {name!r} renames {what}s {taken[new]!r} "
                           f"and {old!r} both to {new!r}")
        taken[new] = old
        found[old] = new
    for new, old in taken.items():
        if new in existing and new not in found:
            raise NBTError(f"circuit {name!r} renames {what} {old!r} to "
                           f"{new!r}, which another {what} of it is named")
    return found


def _meetings(connect, ports: dict, name: str) -> tuple:
    """``connect``, ``{out port: in port}`` among ``ports`` (``{name:
    (Port, member)}``), as sorted pairs, each checked: both ports there, an
    out port meeting the in port of its own kind, face to face in adjacent
    cells, and no in port met twice."""
    if connect is None:
        return ()
    try:
        items = list(connect.items())
    except AttributeError:
        raise NBTError(f"connect is a mapping of out ports to the in ports "
                       f"they meet, not {type(connect).__name__}") from None
    met: dict = {}
    for out, into in sorted(items, key=lambda item: (str(item[0]),
                                                     str(item[1]))):
        for label in (out, into):
            if label not in ports:
                raise NBTError(f"connect names port {label!r}, which no "
                               f"member of circuit {name!r} has")
        source, target = ports[out][0], ports[into][0]
        if source.kind not in _MEETS:
            raise NBTError(f"connect meets port {out!r} to port {into!r}, and "
                           f"{out!r} is a {source.kind} port: connect's keys "
                           f"are out ports, power_out, item_out or "
                           f"entity_out")
        if target.kind != _MEETS[source.kind]:
            raise NBTError(f"port {out!r} gives {source.kind} and port "
                           f"{into!r} takes {target.kind}: an out port meets "
                           f"an in port of its own kind, power_out power_in, "
                           f"item_out item_in, entity_out entity_in")
        if into in met:
            raise NBTError(f"port {into!r} is met twice, by {met[into]!r} and "
                           f"{out!r}: an in port meets one out port")
        if (target.cell != _plus(source.cell, _STEP[source.face])
                or target.face != _FACING_BACK[source.face]):
            raise NBTError(f"port {out!r} is at {source.cell} facing "
                           f"{source.face} and port {into!r} at "
                           f"{target.cell} facing {target.face}: ports meet "
                           f"face to face in adjacent cells")
        met[into] = out
    return tuple(sorted((out, into) for into, out in met.items()))


def _merged_nets(nets: dict, pairs, ports: dict, name: str) -> dict:
    """``nets`` (``{name: Net}``) where each pair of met ports joins them:
    the net the out port's cell ends and the net the in port's cell starts
    become one net, named by the first, from both nets' sources but the in
    port's cell to both nets' sinks, at the larger level either sets. A
    meeting joins nets of what goes through it: items nets where an
    ``item_out`` port meets an ``item_in`` one, and signal nets where power
    or an entity goes through. A net ending at the out port alone is kept
    as it is; a net starting at the in port with none ending at the out
    port is refused, since nothing declared would feed it."""
    nets = dict(nets)
    for out, into in pairs:
        out_cell, in_cell = ports[out][0].cell, ports[into][0].cell
        kind = "items" if ports[out][0].kind == "item_out" else "signal"
        ends = sorted(label for label, net in nets.items()
                      if net.kind == kind and out_cell in net.sinks)
        starts = sorted(label for label, net in nets.items()
                        if net.kind == kind and in_cell in net.sources)
        for found, side, cell in ((ends, "end at", out_cell),
                                  (starts, "start at", in_cell)):
            if len(found) > 1:
                raise NBTError(f"circuit {name!r} meets port {out!r} to "
                               f"{into!r}, and nets "
                               f"{_listed(repr(label) for label in found)} "
                               f"all {side} {cell}: which one goes on through "
                               f"the meeting is not said, so give each its "
                               f"own port")
        if not starts:
            continue
        if not ends:
            raise NBTError(f"port {into!r} feeds net {starts[0]!r}, and the "
                           f"port {out!r} it meets is on no net: declare a "
                           f"net on the out side, or connect nothing")
        first, second = nets[ends[0]], nets[starts[0]]
        if first is second:
            sources = tuple(cell for cell in first.sources if cell != in_cell)
            sinks = first.sinks
        else:
            sources = first.sources + tuple(
                cell for cell in second.sources
                if cell != in_cell and cell not in first.sources)
            sinks = first.sinks + tuple(cell for cell in second.sinks
                                        if cell not in first.sinks)
            del nets[starts[0]]
        levels = [net.level for net in (first, second)
                  if net.level is not None]
        nets[ends[0]] = Net(first.name, sources, sinks,
                            max(levels) if levels else None, kind)
    return nets


# --------------------------------------------------------------------------
# Schematics, and reading what stands
# --------------------------------------------------------------------------

#: The metadata key a circuit's schematic keeps its intent under.
_METADATA = "HeatonVoxel"

#: What a refusal of a schematic's intent tells the caller to do instead.
_CELLS_ALONE = "pass intent=False to read its cells alone"

#: What a cell of a circuit's volume is written as in its schematic.
_CLEARED = BlockState("minecraft:air")

#: The first three words of the placeholder ``UUID`` each entity of a
#: circuit's schematic holds -- ``"hvox"``, ``"elma"`` and ``"ch"`` and two
#: zero bytes, as big-endian ints -- the fourth its place among the
#: circuit's entities in the schematic's ``(y, z, x)`` order, counted from 1.
#: A paste gives every entity holding a ``UUID`` a fresh one, the same for
#: every copy of the old one in what it pastes (``schem/copy.py``'s
#: ``_paste_entities``), so what the placeholders need is to be distinct
#: within a schematic, and nothing else.
_PLACEHOLDER = (1752592248, 1701604705, 1667760128)

#: What becomes of a block entity stored under a block that keeps none of
#: its type, said of a world: the chunk's loader makes each one it stores
#: through ``BlockEntity.loadStatic``, whose new block entity refuses a
#: block not of its type (``BlockEntity.validateBlockState``), and
#: ``loadStatic`` catches that and gives nothing, which the loader sets
#: nowhere (javap, 26.3: ``SerializableChunkData.postLoadChunk``).
_DROPPED = "which the game drops when it loads the chunk"

#: The same, said of a schematic, which no chunk holds yet.
_NOT_ITS_TYPE = "which only a block of its type keeps"


def _yzx(cell) -> tuple:
    """A cell's place in the schematic order, ``(y, z, x)``."""
    return (cell[1], cell[2], cell[0])


def _cell_list(cells) -> TagList:
    """Cells as a list of three-int arrays, ``TAG_END``'s when empty."""
    arrays = [TagIntArray(list(cell)) for cell in cells]
    return TagList(arrays, TAG_INT_ARRAY if arrays else TAG_END)


def _compounds(entries) -> TagList:
    """Compounds as a list, ``TAG_END``'s when empty."""
    entries = list(entries)
    return TagList(entries, TAG_COMPOUND if entries else TAG_END)


def _corners(corner1, corner2, what: str) -> tuple:
    """Two corners of a box in any order, as its low and high corners."""
    first = _cell(corner1, f"a corner of {what}")
    second = _cell(corner2, f"a corner of {what}")
    return (tuple(map(min, first, second)), tuple(map(max, first, second)))


def _refuse_intent(what: str) -> None:
    """Refuse a schematic's intent, saying what is wrong with it."""
    raise Refused(f"the schematic's {_METADATA} metadata {what}: "
                  f"{_CELLS_ALONE}", faults=[what])


def _told_cell(tag, what: str) -> tuple:
    if not isinstance(tag, TagIntArray) or len(tag) != 3:
        _refuse_intent(f"holds {what} that is no three numbers")
    return tuple(int(value) for value in tag)


def _told_text(compound, key: str, what: str) -> str:
    tag = compound.get(key)
    if not isinstance(tag, TagString):
        _refuse_intent(f"gives {what} no {key}")
    return str(tag)


def _told_list(compound, key: str, what: str) -> list:
    tag = compound.get(key)
    if not isinstance(tag, TagList):
        _refuse_intent(f"gives {what} no {key} list")
    return list(tag)


def _told_compound(tag, what: str) -> TagCompound:
    if not isinstance(tag, TagCompound):
        _refuse_intent(f"holds {what} that is no compound")
    return tag


def _intent_of(schematic):
    """The ``HeatonVoxel`` compound of kind ``"circuit"`` in a schematic's
    metadata, or None where it has none: a schematic another tool wrote,
    or one carrying another kind of thing."""
    metadata = schematic.metadata
    if not isinstance(metadata, TagCompound):
        return None
    found = metadata.get(_METADATA)
    if not isinstance(found, TagCompound):
        return None
    kind = found.get("Kind")
    if not isinstance(kind, TagString) or str(kind) != "circuit":
        return None
    return found


def _told_streams(meta: TagCompound) -> dict:
    """What a circuit's ``HeatonVoxel`` compound says of its streams:
    ``{cell: (unit, captured cell)}``, each cell in the schematic's own
    terms. ``Streams`` is written only where a circuit holds a stream, so
    its absence is no fault: it holds none."""
    streams: dict = {}
    if meta.get("Streams") is None:
        return streams
    for tag in _told_list(meta, "Streams", "the circuit"):
        entry = _told_compound(tag, "a stream entry")
        cell = _told_cell(entry.get("Pos"), "a stream cell")
        unit = _told_text(entry, "Unit", f"stream cell {cell}")
        spot = _told_cell(entry.get("Cell"), f"stream cell {cell}'s captured "
                                             f"cell")
        if cell in streams:
            _refuse_intent(f"names a stream at {cell} twice")
        streams[cell] = (unit, spot)
    return streams


def _told(meta: TagCompound) -> dict:
    """What a circuit's ``HeatonVoxel`` compound says, each field held to
    the form :meth:`Circuit.to_schematic` writes: a refusal names the field
    that is not."""
    form = meta.get("Format")
    if not isinstance(form, TagInt):
        _refuse_intent("gives the circuit no Format")
    if int(form) not in (LAYOUT_FORMAT, CONTENTS_FORMAT):
        _refuse_intent(f"is format {int(form)}, and this library reads "
                       f"formats {LAYOUT_FORMAT} and {CONTENTS_FORMAT}")
    told = {"format": int(form),
            "name": _told_text(meta, "Name", "the circuit"),
            "layout": _told_text(meta, "Layout", "the circuit"),
            "size": _told_cell(meta.get("Size"), "a size"),
            "offset": _told_cell(meta.get("Offset"), "an offset"),
            "casing": [_told_cell(tag, "a casing cell")
                       for tag in _told_list(meta, "Casing", "the circuit")],
            "roles": {}, "volume": {}, "ports": [], "nets": [],
            "strokes": [], "flights": [], "shell": False,
            "streams": _told_streams(meta), "pens": {}, "turf": [],
            "spawners": {}, "catches": [], "quarry": (), "summons": []}
    # Turf is written only where a circuit holds some, so its absence is
    # no fault: it holds none.
    if meta.get("Turf") is not None:
        for tag in _told_list(meta, "Turf", "the circuit"):
            cell = _told_cell(tag, "a turf cell")
            if cell in told["turf"]:
                _refuse_intent(f"names turf at {cell} twice")
            told["turf"].append(cell)
    # Pens are written only where a circuit declares some, so their
    # absence is no fault: it pens nothing.
    if meta.get("Pens") is not None:
        for tag in _told_list(meta, "Pens", "the circuit"):
            entry = _told_compound(tag, "a pen entry")
            cell = _told_cell(entry.get("Pos"), "a pen cell")
            kind = _told_text(entry, "Kind", f"pen cell {cell}")
            if cell in told["pens"]:
                _refuse_intent(f"names a pen at {cell} twice")
            told["pens"][cell] = kind
    # Spawners and catches likewise: none is said where none is declared.
    if meta.get("Spawners") is not None:
        for tag in _told_list(meta, "Spawners", "the circuit"):
            entry = _told_compound(tag, "a spawner entry")
            cell = _told_cell(entry.get("Pos"), "a spawner cell")
            kinds = _told_list(entry, "Kinds", f"spawner cell {cell}")
            if not all(isinstance(kind, TagString) for kind in kinds):
                _refuse_intent(f"gives spawner cell {cell} a kind that is no "
                               f"text")
            if cell in told["spawners"]:
                _refuse_intent(f"names a spawner at {cell} twice")
            told["spawners"][cell] = tuple(map(str, kinds))
    if meta.get("Catches") is not None:
        for tag in _told_list(meta, "Catches", "the circuit"):
            cell = _told_cell(tag, "a catch cell")
            if cell in told["catches"]:
                _refuse_intent(f"names a catch at {cell} twice")
            told["catches"].append(cell)
    # What its catches hold and where its golems are summoned, likewise.
    if meta.get("Quarry") is not None:
        kinds = _told_list(meta, "Quarry", "the circuit")
        if not all(isinstance(kind, TagString) for kind in kinds):
            _refuse_intent("names a kind in its quarry that is no text")
        told["quarry"] = tuple(map(str, kinds))
    if meta.get("Summons") is not None:
        for tag in _told_list(meta, "Summons", "the circuit"):
            cell = _told_cell(tag, "a summons cell")
            if cell in told["summons"]:
                _refuse_intent(f"names a summons at {cell} twice")
            told["summons"].append(cell)
    # Shell is written only where a circuit is shelled, so its absence is
    # no fault: it is not.
    shell = meta.get("Shell")
    if shell is not None:
        if not isinstance(shell, TagByte) or int(shell) not in (0, 1):
            _refuse_intent("gives the circuit a Shell that is no byte, 0 or 1")
        told["shell"] = bool(int(shell))
    # Roles are written only where a cell names one, so their absence is
    # no fault: none was named.
    if meta.get("Roles") is not None:
        for tag in _told_list(meta, "Roles", "the circuit"):
            entry = _told_compound(tag, "a role entry")
            cell = _told_cell(entry.get("Pos"), "a role cell")
            role = _told_text(entry, "Role", f"role cell {cell}")
            if role not in ROLES:
                _refuse_intent(f"names the role {role!r}, which is none of "
                               f"{', '.join(ROLES)}")
            if cell in told["roles"]:
                _refuse_intent(f"names a role for {cell} twice")
            if cell not in told["casing"]:
                _refuse_intent(f"marks {cell} as {role} casing, which is no "
                               f"casing cell")
            told["roles"][cell] = role
    for tag in _told_list(meta, "Volume", "the circuit"):
        entry = _told_compound(tag, "a volume entry")
        cell = _told_cell(entry.get("Pos"), "a volume cell")
        if cell in told["volume"]:
            _refuse_intent(f"keeps {cell} clear twice")
        told["volume"][cell] = _told_text(entry, "Kind", f"volume cell {cell}")
    for tag in _told_list(meta, "Ports", "the circuit"):
        entry = _told_compound(tag, "a port")
        label = _told_text(entry, "Name", "a port")
        stand = entry.get("Stand")
        # A port is written with no Walked where a player walks to it, as
        # every port was before ports said it; nobody walking to it is 0.
        walked = entry.get("Walked")
        if walked is not None and (not isinstance(walked, TagByte)
                                   or int(walked) not in (0, 1)):
            _refuse_intent(f"gives port {label!r} a Walked that is no byte, "
                           f"0 or 1")
        told["ports"].append(Port(
            label, _told_cell(entry.get("Pos"), f"port {label!r}'s cell"),
            _told_text(entry, "Face", f"port {label!r}"),
            _told_text(entry, "Kind", f"port {label!r}"),
            None if stand is None
            else _told_cell(stand, f"port {label!r}'s stand"),
            walked is None or bool(int(walked))))
    for tag in _told_list(meta, "Nets", "the circuit"):
        entry = _told_compound(tag, "a net")
        label = _told_text(entry, "Name", "a net")
        level = entry.get("Level")
        if level is not None and not isinstance(level, TagInt):
            _refuse_intent(f"gives net {label!r} a level that is no number")
        # A signal net is written with no kind, as every net was before
        # nets had kinds, so a schematic holding signal nets alone keeps
        # its bytes; any other kind is said.
        kind = ("signal" if entry.get("Kind") is None
                else _told_text(entry, "Kind", f"net {label!r}"))
        told["nets"].append(Net(
            label,
            tuple(_told_cell(cell, f"a source of net {label!r}")
                  for cell in _told_list(entry, "Sources", f"net {label!r}")),
            tuple(_told_cell(cell, f"a sink of net {label!r}")
                  for cell in _told_list(entry, "Sinks", f"net {label!r}")),
            None if level is None else int(level), kind))
    # Strokes are written only where a circuit declares one, so their
    # absence is no fault: none was declared.
    if meta.get("Strokes") is not None:
        for tag in _told_list(meta, "Strokes", "the circuit"):
            entry = _told_compound(tag, "a stroke")
            label = _told_text(entry, "Name", "a stroke")
            returns = entry.get("Returns")
            if not isinstance(returns, TagByte) or int(returns) not in (0, 1):
                _refuse_intent(f"gives stroke {label!r} a Returns that is no "
                               f"byte, 0 or 1")
            told["strokes"].append(Stroke(
                label,
                _told_cell(entry.get("Piston"), f"stroke {label!r}'s piston"),
                tuple(_told_cell(cell, f"a move of stroke {label!r}")
                      for cell in _told_list(entry, "Moves",
                                             f"stroke {label!r}")),
                bool(int(returns))))
    # Flights are written only where a circuit declares one, so their
    # absence is no fault: none was declared.
    if meta.get("Flights") is not None:
        for tag in _told_list(meta, "Flights", "the circuit"):
            entry = _told_compound(tag, "a flight")
            label = _told_text(entry, "Name", "a flight")
            cycles = entry.get("Cycles")
            if not isinstance(cycles, TagInt):
                _refuse_intent(f"gives flight {label!r} Cycles that are no "
                               f"number")
            after = entry.get("After")
            if after is not None and not isinstance(after, TagString):
                _refuse_intent(f"gives flight {label!r} an After that is no "
                               f"text")
            cycle = []
            for travel in _told_list(entry, "Cycle", f"flight {label!r}"):
                travel = _told_compound(travel,
                                        f"a travel of flight {label!r}")
                cycle.append((
                    _told_cell(travel.get("Piston"),
                               f"a travel of flight {label!r}'s piston"),
                    _told_text(travel, "Travel",
                               f"a travel of flight {label!r}")))
            told["flights"].append(Flight(
                label, _told_text(entry, "Port", f"flight {label!r}"),
                tuple(cycle),
                _told_cell(entry.get("Step"), f"flight {label!r}'s step"),
                int(cycles),
                tuple(_told_cell(cell, f"a cell flight {label!r} carries")
                      for cell in _told_list(entry, "Carries",
                                             f"flight {label!r}")),
                None if after is None else str(after),
                # Spends are written only where a flight spends a charge.
                () if entry.get("Spends") is None else tuple(
                    _told_cell(cell, f"a cell flight {label!r} spends")
                    for cell in _told_list(entry, "Spends",
                                           f"flight {label!r}"))))
    return told


def _stored_kind(tag) -> str | None:
    """The type a stored block entity or entity names in its ``id``, or
    None where it names none."""
    kind = tag.get("id") if isinstance(tag, TagCompound) else None
    return str(kind) if isinstance(kind, str) and kind else None


def _spot(tag):
    """The cell a stored entity's ``Pos`` falls in, the floor of each of its
    three numbers, or None where it holds no ``Pos`` of three finite
    numbers: the cell the lower tier's export takes an entity to stand in
    (``Schematic.from_save``), which for every entity a part puts in a
    circuit is the cell it is anchored in, a frame's or a one-block
    painting's ``block_pos`` being the floor of its ``Pos``."""
    pos = tag.get("Pos") if isinstance(tag, TagCompound) else None
    if not isinstance(pos, TagList) or len(pos) != 3:
        return None
    if not all(isinstance(value, (int, float)) and math.isfinite(value)
               for value in pos):
        return None
    return tuple(math.floor(value) for value in pos)


def _block_entity_read(state: BlockState, tag, at, version: int,
                       stored: str, loss: str):
    """``(Contents, None)``: what the block entity ``tag`` stored with
    ``state`` at ``at`` holds, read as the game reads it at ``version``
    (:meth:`~heaton_voxel.craft.contents.Contents.read`) -- ``stored``
    saying where, ``"in chunk (0, 0), at DataVersion 5023"``. Otherwise
    ``(None, fault)``, the first of these that applies:

    * its type is not the one ``state``'s block keeps, or that block keeps
      none: a stale block entity, ``loss`` saying what becomes of it;
    * ``state``'s block is one no part writes -- a moving piston, whose
      block entity is a stroke caught midway, a trapped chest, a bee nest,
      a jukebox --
      in :meth:`~.parts.Part.block`'s words for it;
    * ``version`` is one no block entity was read from the game at
      (:func:`~heaton_voxel.craft.contents.version_fault`);
    * it does not read at all.

    ``state`` is canonical, or one of the game's airs. A value read raw is
    no fault here: its part refuses it (:func:`~.parts._inferred`), with
    whatever else that part does not write as it stands."""
    kind = _stored_kind(tag)
    said = f"a {kind} block entity" if kind else "a block entity"
    own = kind_of(state.name)
    if own is None or own != kind:
        return None, f"{at} holds {state} with {said} stored, {loss}"
    classes = classes_of(state.name)
    if _contents_part(state.name, classes) is None:
        return None, (f"{at} holds {state} with {said} stored: "
                      f"{_keeper(state.name, classes)}")
    unread = version_fault(version, noun(kind))
    if unread is not None:
        return None, (f"{at} holds {noun(kind)} block entity stored "
                      f"{stored}, and {unread}")
    try:
        return Contents.read(tag, version), None
    except NBTError as error:
        return None, (f"{at} holds {said} stored {stored}, which does not "
                      f"read: {error}")


def _either(words) -> str:
    """Words joined as a choice is said: ``a or b``, ``a, b or c``."""
    words = list(words)
    if len(words) < 3:
        return " or ".join(words)
    return ", ".join(words[:-1]) + " or " + words[-1]


#: The entities a part puts in a circuit, said as a choice, in the order
#: of their ids.
_OCCUPANTS_SAID = _either(noun(kind) for kind in _PART_ENTITIES)

#: The game's own namespace, read off an id a part puts in a circuit, so
#: that no entity id is spelled here.
_GAME_SPACE = _PART_ENTITIES[0].partition(":")[0]

#: The entities a later phase brings a part for, by the path of each one's
#: id in the game's own namespace: the part, and the phase that brings it.
#: Empty since the villager's part came (:meth:`~.parts.Part.villager`,
#: group 10), whose row promised it with phase M4.
_ENTITIES_PLANNED = MappingProxyType({})


def _planned_entity(kind: str) -> str:
    """The words that name the part and the phase bringing an entity of
    ``kind`` into a circuit, where a later phase brings one -- ``", and
    Part.x comes with phase y"`` -- or nothing: an id in another
    namespace is no entity of the game's, whatever its path."""
    space, _, path = kind.partition(":")
    planned = _ENTITIES_PLANNED.get(path) if space == _GAME_SPACE else None
    if planned is None:
        return ""
    part, phase = planned
    return f", and {part} comes with {phase}"


def _entity_read(tag, version, stored: str, spot):
    """``(Placed, None)``: what the entity ``tag`` holds and the cell it
    stands in, read as the game reads it at ``version``
    (:meth:`~heaton_voxel.craft.contents.Occupant.read`) -- ``stored``
    saying where it is stored, ``"in the entity chunk (0, 0), at
    DataVersion 5023"``. Otherwise ``(None, fault)``, named at ``spot`` --
    the cell its position falls in, or its entry in a list -- the first of
    these that applies:

    * it names no type;
    * it is no entity a part puts in a circuit, an item frame, a
      painting, a minecart or a villager (:data:`_PART_ENTITIES`: an
      occupant's kinds, :data:`~heaton_voxel.craft.contents.ENTITY_KINDS`,
      less the owner's animals,
      :data:`~heaton_voxel.craft.contents.LIVESTOCK`, which no part
      lays), the part and the phase that bring one named where a later
      phase does (:data:`_ENTITIES_PLANNED`);
    * ``version`` is None, an entity chunk recording none, or one no
      entity was read from the game's test server at
      (:func:`~heaton_voxel.craft.contents.entity_version_fault`);
    * it does not read, standing in no cell.

    A value read raw is no fault here: its part refuses it
    (:func:`~.parts._entity_part`)."""
    kind = _stored_kind(tag)
    if kind is None:
        return None, (f"{spot} holds an entity stored {stored}, which names "
                      f"no type in its id")
    if kind not in _PART_ENTITIES:
        return None, (f"{spot} holds {noun(kind)}, which no part puts in a "
                      f"circuit: a part puts {_OCCUPANTS_SAID} there"
                      f"{_planned_entity(kind)}")
    unread = entity_version_fault(version, noun(kind))
    if unread is not None:
        return None, f"{spot} holds {noun(kind)} stored {stored}, and {unread}"
    try:
        return Occupant.read(tag, version), None
    except NBTError as error:
        return None, (f"{spot} holds {noun(kind)} stored {stored}, which does "
                      f"not read: {error}")


def _two_in_one(at, first, second) -> str:
    """The fault of two entities standing or hanging in one cell, which a
    circuit never holds: an entity part has a cell of its own."""
    return (f"{at} holds {noun(first.kind)} and {noun(second.kind)}: a "
            f"circuit puts one entity in a cell")


def _unheaded(frame: Frame, face: str) -> str:
    """The face of ``frame``'s own terms that it heads to the world's
    ``face``: :meth:`~heaton_voxel.craft.geometry.Frame.heading`,
    inverted."""
    return next(own for own in FACES if frame.heading(own) == face)


#: The moving piston's class: the one block the game never makes a block
#: entity for where none is stored. ``MovingPistonBlock.newBlockEntity``
#: gives none -- the only ``newBlockEntity`` in the 26.3 jar that does --
#: and in play a moving piston's comes only with the stroke that places it
#: (``PistonBaseBlock.moveBlocks`` and ``triggerEvent``, the jar's only
#: callers of ``MovingPistonBlock.newMovingBlockEntity``), holding the
#: block the stroke sets down in that cell -- a retracting piston's own
#: base among them (javap, 26.3). ``block_entity_of`` lists it all the
#: same, since the game's ``piston`` block entity type is declared for it
#: alone.
_MOVING_PISTON = "MovingPistonBlock"


def _keeper_fault(state: BlockState, at) -> str:
    """The fault of ``state`` standing at ``at`` with no block entity
    stored, where its block keeps one -- a chest a script set as a block.

    It is refused, since a part is read with what its block entity holds
    and none is stored. The game makes it one, empty, in play: not on
    loading the chunk, whose loader puts in place only the
    block entities the chunk stores (``SerializableChunkData``'s post-load,
    then ``LevelChunk.postProcessGeneration`` for those it put aside, which
    asks ``LevelChunk.getBlockEntity`` with ``EntityCreationType.CHECK`` and
    so makes none), but the first time something asks the level for it --
    ``Level.getBlockEntity``, which asks with
    ``EntityCreationType.IMMEDIATE`` on the level's own thread -- or changes
    the cell's state (``LevelChunk.setBlockState``), either way through the
    block's ``newBlockEntity``. Nor does any data fixer the game runs on a
    chunk from 1.13 on add one (javap, 26.3).

    A moving piston (:data:`_MOVING_PISTON`) is the exception: the game
    never makes it one, so it moves nothing and nothing draws it -- its
    block is never drawn, and a stroke shows only through its block
    entity's renderer -- and nothing collides with it, its collision shape
    being its block entity's. It is refused in words of its own."""
    if _MOVING_PISTON in classes_of(state.name):
        return (f"{at} holds {state}, a moving piston with no block entity "
                f"stored, and the game never makes it one -- only a piston's "
                f"stroke places a moving piston with one, holding the block "
                f"the stroke sets down there -- so it moves nothing, is "
                f"invisible and collides with nothing; a circuit holds none")
    return (f"{at} holds {state}, whose block keeps a block entity, and none "
            f"is stored: the game makes it one the first time something asks "
            f"the level for it or changes its state, and a part is read with "
            f"what one holds")


def _flowing(state: BlockState) -> bool:
    """Whether ``state`` is flowing water: ``minecraft:water`` at a level
    other than 0, which no part but a stream holds."""
    return (state.name == _WATER
            and state.properties.get("level", "0") != "0")


def _flow_fault(state: BlockState, at) -> str:
    """Why flowing water read at ``at`` is refused: what made its level is
    not in it."""
    return (f"{at} holds {state}, flowing water: a level alone does not say "
            f"which capture the game settled it in, so a circuit holds it "
            f"only as Part.stream, which a schematic's intent names and a "
            f"world's blocks do not")


def _lava_flowing(state: BlockState) -> bool:
    """Whether ``state`` is flowing lava: ``minecraft:lava`` at a level
    other than 0, which no part holds."""
    return (state.name == _LAVA
            and state.properties.get("level", "0") != "0")


def _lava_fault(state: BlockState, at) -> str:
    """Why flowing lava read at ``at`` is refused: it runs, and a circuit
    holds lava only as one still source, :meth:`Part.lava`."""
    return (f"{at} holds {state}, flowing lava, which runs: a circuit holds "
            f"lava only as one still source, Part.lava")


def _other_bed(state: BlockState) -> bool:
    """Whether ``state`` is a half of a bed no part lays: of another
    color, or of straw."""
    return state.name in _BED_BLOCKS and state.name not in _BED_COLORS


def _bed_fault(state: BlockState, at) -> str:
    """Why a bed read at ``at`` that no part lays is refused."""
    return (f"{at} holds {state}, a {_bare(state.name)}: a circuit holds a "
            f"{_bed_colors_said()} bed, Part.bed, and no other")


def _read_part(cell, state: BlockState) -> Part:
    """The part a reader takes ``state`` (canonical) at ``cell`` for: a
    lava source :meth:`Part.lava` -- the one way a circuit holds lava, which
    :func:`~.parts._inferred` alone keeps as found; a half of a bed
    :meth:`Part.bed` lays with somebody asleep in it, which
    :func:`~.parts._inferred` keeps as found too, that half, empty, since
    who sleeps in a bed is play, as a hive's bees are; and anything else
    the part :func:`~.parts._inferred` makes."""
    if state == _LAVA_SOURCE:
        return Part.lava(cell)
    if (state.name in _BED_COLORS
            and state.properties.get("occupied") == "true"):
        state = state.with_properties(occupied="false").canonical()
    return _inferred(cell, state)


def _streamed(cell, state: BlockState, streams: dict) -> Part:
    """The part ``state`` is at ``cell``: :meth:`Part.stream` where
    ``streams`` -- a schematic's intent, ``{cell: (unit, captured cell)}``
    -- names a capture for the cell, held to the state the schematic
    holds there, and otherwise the part :func:`~.parts._inferred` makes.
    A stream the captured table does not give, or gives another state, is
    refused as intent its cells do not hold."""
    told = streams.get(cell)
    if told is None:
        return _read_part(cell, state)
    unit, spot = told
    try:
        made = Part.stream(cell, unit=unit, cell=spot)
    except NBTError as error:
        _refuse_intent(f"names a stream at {cell} that is none: {error}")
    if made.cells[cell] != state:
        _refuse_intent(f"names a stream at {cell}, captured cell {spot} of "
                       f"unit {unit[:12]}, whose water is "
                       f"{made.cells[cell]}, and the schematic holds {state}")
    return made


def _read_cells(schematic, where, local, turn, stored_in, loss: str, *,
                voids: bool, standing, flows=None) -> tuple:
    """Every cell of ``schematic`` as a circuit reads it, in ``(y, z, x)``
    order: ``(found, plain, held, clear, faults)``.

    ``where`` says a schematic cell where it was read -- the schematic's
    own cell, or the world's -- ``local`` gives its cell in the circuit's
    own terms and ``turn`` its state there; ``stored_in(cell)``, the cell
    where it was read, gives ``(DataVersion, words)``: the version a block
    entity stored there is read at, and where it is stored, said. ``found``
    is every block in the circuit's terms, ``plain`` those that keep no
    block entity, ``held`` the part of each that does, read with what its
    block entity holds (:func:`_block_entity_read`, then the part as
    :func:`~.parts._inferred` makes it, refusing what no part writes as it
    stands), ``clear`` every air cell no entity of ``standing`` (keyed by
    where it was read) stands or hangs in, and ``faults`` what is refused,
    named where it was read: a block entity stored where its block keeps
    none of its type (``loss`` saying what becomes of it), a block that
    keeps one standing with none stored (:func:`_keeper_fault`), what
    :func:`_block_entity_read` and the part refuse, and with ``voids`` --
    a box of a world is read, not a file -- a structure void, which stands
    in no world's machine, and a bed no part lays, of another color or of
    straw (:func:`_bed_fault`); and with ``flows``
    -- the cells, in the circuit's terms, that may hold flowing water, as
    a schematic's intent names its streams -- every other cell of flowing
    water (:func:`_flow_fault`). With ``flows`` None, flowing water is not
    asked of here. Flowing lava is refused always (:func:`_lava_fault`): a
    circuit holds lava only as one still source."""
    found: dict = {}
    plain: dict = {}
    clear: dict = {}
    held: list = []
    faults: list = []
    stored = schematic.block_entities
    width, height, length = schematic.size
    for y in range(height):
        for z in range(length):
            for x in range(width):
                state = schematic.get_block(x, y, z)
                tag = stored.get((x, y, z))
                at = where((x, y, z))
                if state.name == STRUCTURE_VOID or _empty(state):
                    if voids and state.name == STRUCTURE_VOID:
                        faults.append(f"{at} holds {STRUCTURE_VOID}, which "
                                      f"stands in no machine: a structure "
                                      f"leaves a cell to the world by "
                                      f"leaving it out")
                    if tag is not None:
                        faults.append(_block_entity_read(
                            state, tag, at, *stored_in(at), loss)[1])
                    elif (state.name != STRUCTURE_VOID
                          and at not in standing):
                        clear[local((x, y, z))] = "clear"
                    continue
                # As the game loads it: a chunk older than 26.3 keeps a
                # state as it was written, and one this library wrote may
                # leave a property at its default unsaid, which a turn
                # would then leave unturned.
                state = check_state(state).canonical()
                cell = local((x, y, z))
                turned = turn(state).canonical()
                found[cell] = turned
                if block_entity_of(state.name) is None:
                    if tag is not None:
                        faults.append(_block_entity_read(
                            state, tag, at, *stored_in(at), loss)[1])
                    elif (flows is not None and _flowing(turned)
                          and cell not in flows):
                        faults.append(_flow_fault(state, at))
                    elif _lava_flowing(turned):
                        faults.append(_lava_fault(state, at))
                    elif voids and _other_bed(turned):
                        faults.append(_bed_fault(state, at))
                    else:
                        plain[cell] = turned
                    continue
                if tag is None:
                    faults.append(_keeper_fault(state, at))
                    continue
                contents, fault = _block_entity_read(
                    state, tag, at, *stored_in(at), loss)
                if fault is not None:
                    faults.append(fault)
                    continue
                # The part as it stands where it was read, so its refusal
                # names that cell; then in the circuit's own terms, which
                # no turn makes another part of.
                try:
                    _inferred(at, state, contents)
                except NBTError as error:
                    faults.append(str(error))
                    continue
                held.append(_inferred(cell, turned, contents))
    return found, plain, held, clear, faults


def _read_entities(entries) -> tuple:
    """Each of ``entries`` -- ``(tag, DataVersion, where it is stored, the
    cell it names a fault at)`` -- read (:func:`_entity_read`):
    ``(standing, faults)``, ``standing`` each occupant at the cell it
    stands or hangs in, in the terms it was stored in, and ``faults`` what
    is refused, in the order of ``entries``: what :func:`_entity_read`
    refuses, a typed read whose cell is not the one it was found at -- a
    frame whose ``block_pos`` the game takes to hang it in another cell
    than its ``Pos`` falls in, which the game moves there as it loads it
    -- a second entity in one cell, and what its part refuses
    (:func:`~.parts._entity_part`): a value read raw, a frame fixed or
    invisible, a hopper cart disabled. Where the cell it names a fault at
    is an entry's words, a schematic entity whose position falls in no
    cell, nothing is compared with it."""
    standing: dict = {}
    faults: list = []
    for tag, version, stored, spot in entries:
        placed, fault = _entity_read(tag, version, stored, spot)
        if fault is not None:
            faults.append(fault)
            continue
        cell = placed.cell
        if (isinstance(spot, tuple) and cell != spot
                and not placed.occupant.raw):
            faults.append(f"{spot} holds {noun(placed.occupant.kind)} stored "
                          f"{stored} whose block_pos hangs it at {cell}: the "
                          f"game moves it there as it loads it, and a circuit "
                          f"reads an entity where it is stored")
            continue
        if cell in standing:
            faults.append(_two_in_one(cell, standing[cell], placed.occupant))
            continue
        standing[cell] = placed.occupant
        try:
            _entity_part(cell, placed.occupant)
        except NBTError as error:
            faults.append(str(error))
    return standing, faults


def _refuse_read(faults: list, name: str) -> None:
    """Refuse what ``name`` holds as a circuit, every fault named, if any
    is."""
    if faults:
        count = (f"{len(faults)} faults, first: {faults[0]}"
                 if len(faults) > 1 else faults[0])
        raise Refused(f"{name} cannot be read as a circuit: {count}",
                      faults=faults)


def _unstuck(parts: list) -> list:
    """``parts`` read off a world or a file, with every dust that stood
    there as a dot the wire rule joins to something taken as a cross: a
    dot something joins never stands where the game has updated it, so it
    is a dust standing other than the rule derives -- which the replay
    names -- not the session's mistake the constructor refuses. The rule
    reads each block entity as its part holds it, as a circuit settles."""
    dots = [part for part in parts
            if part.kind == "dust" and part.intent["dot"]]
    if not dots:
        return parts
    from ..._plan import PlanView
    from ...redstone import Unknown, wire_sides

    cells = _shapes({cell: state for part in parts
                     for cell, state in part.cells.items()})
    view = PlanView.of(cells, block_entities={
        cell: part.contents.tag() for part in parts
        if part.contents is not None for cell in part.cells})
    joined = set()
    for part in dots:
        found = wire_sides(view, part.at)
        if (not isinstance(found, Unknown)
                and any(found.properties[side] != "none" for side in _SIDES)):
            joined.add(part.at)
    return [Part.dust(part.at) if part.at in joined else part
            for part in parts]


def _sides_said(state: BlockState) -> str:
    """A dust's four sides, clockwise from north."""
    return ", ".join(f"{side}={state.properties[side]}" for side in CLOCKWISE)


def _replay(made: "Circuit", found: dict, where, turn, name: str) -> None:
    """Refuse ``made`` where a dust of it settles other than it stood:
    ``found`` holds each cell as it was read, in ``made``'s own terms;
    ``where`` says a cell where it was read, and ``turn`` a state as it
    stood there. Dust power is play and is not compared, nor are the shapes
    a block update derives, which a writer may join to what stands beside
    the box."""
    faults = []
    for cell in made._wire:
        stands, derives = found[cell], made._blocks[cell]
        if any(stands.properties[side] != derives.properties[side]
               for side in _SIDES):
            faults.append(
                f"{where(cell)} {_WIRE} stands with "
                f"{_sides_said(turn(stands))}, where the wire rule derives "
                f"{_sides_said(turn(derives))}: the box cuts a connection, a "
                f"cell beside it moved, or it was written with no block "
                f"update")
    if faults:
        count = (f"{len(faults)} faults, first: {faults[0]}"
                 if len(faults) > 1 else faults[0])
        raise Refused(f"{name} does not stand as its circuit settles: {count}",
                      faults=faults)


class Circuit:
    """A machine's parts, with the ports it is met by, the nets its signal
    must reach and the space it keeps clear: the module docstring has the
    whole of it.

    ``parts`` is an iterable of :class:`~.parts.Part`, each a cell local to
    the circuit; ``name`` a non-empty string with no newline, the
    circuit's word for itself in every refusal; ``ports`` an iterable of
    :class:`Port`; ``nets`` an iterable of :class:`Net`; ``volume`` a
    mapping of local cells to what each is kept clear for, one of
    :data:`VOLUMES`, or None for none; ``strokes`` an iterable of
    :class:`Stroke`, none for a circuit whose pistons declare none;
    ``flights`` an iterable of :class:`Flight`, in the order its chains run
    (:func:`_flights` has its refusals), none for a circuit that flies
    nowhere; ``grows`` a mapping of local cells -- each one it puts a
    block in or keeps clear -- to the block ids that may stand there
    besides what the rule lays, or None for none (:func:`_growth` has its
    refusals); ``tiles`` a :class:`Tiles`, or None for a circuit that
    declares none, every copy held to copy 0 as it is made
    (:func:`_tiling`); ``pens`` a mapping of local cells -- each one it
    puts a block in or keeps clear -- to the entity type of the owner's
    animal that may stand there, or None for none (:func:`_penned` has its
    refusals); ``spawners`` a mapping of local cells -- each one it neither
    puts anything in nor keeps clear -- to the entity types, one or more, a
    spawner standing there may be of, or None for none (:func:`_spawned`
    has its refusals); ``catches`` the local cells its own work brings
    monsters into, each kept clear, laid as water, or a hopper's or a
    portal's (:func:`_caught`); ``quarry`` the entity types those catches
    hold in place of :data:`~.ecology.MONSTERS`, or None for those
    (:func:`_quarried`); and ``summons`` the local feet cells the villagers
    it pens may summon an iron golem into, exactly the ones the game's rule
    gives over the circuit alone, or None for a circuit that says nothing of
    it (:func:`_summoned`).

    Two parts in one cell merge when they write the same state holding the
    same contents, the cell casing only if every one of them says casing,
    and are refused when they do not, or when they name two casing roles; two entity parts in one cell merge
    when they put the same entity there, and are refused when they do not.
    The circuit then settles what its neighbors decide (the module
    docstring), and holds every entity, port, net and volume cell to the
    settled cells: an entity's cell holds no block of the circuit and none
    of its volume, a frame hangs on a block of it the game keeps one on and
    a cart stands on one it rests on; a port names a cell of the circuit --
    a block's or an entity's -- and faces out of it, a hand port names the
    floor block a player stands on; a net's sources and sinks are block
    cells of the circuit, a signal net's sources each a signal source or
    the cell of an in port and an items net's each a container a hopper's
    route runs through or the cell of an ``item_in`` port, its sinks such
    containers; and no volume cell is one the circuit puts a block in. Each
    half of a bed has its other half where the bed says, and each sheet of
    portal cells is a whole rectangle in a whole frame of obsidian
    (:func:`_beds`, :func:`_portals`). Each
    stroke is a piston's of the circuit, one a piston, moving blocks of the
    circuit -- no more than a piston pushes -- into cells it moves or keeps
    clear for ``sweep`` (the closure; :func:`_strokes` has the whole). A
    refusal is an ``NBTError`` naming the circuit, the cell and what to do
    instead; a value that is no part, port, net or stroke is a
    ``TypeError``. Each
    casing cell naming a role is held to it: its settled state must play
    that role (:func:`~.casing.unfit`), and a cell marked ``casing=True``
    alone is held to nothing.

    Immutable and hashable: equal to another when the names, settled
    cells, casing, roles, volume, ports, nets, strokes, flights, block
    entities, occupants and frames are. A copy is the circuit itself, and
    a pickle rebuilds it through its constructor.
    """

    __slots__ = ("_name", "_parts", "_blocks", "_casing", "_roles", "_ports",
                 "_nets", "_volume", "_strokes", "_contents", "_occupants",
                 "_frame", "_provenance", "_wire", "_memo", "_grows",
                 "_tiles", "_flights", "_tracks", "_stalls", "_shell",
                 "_pens", "_spawners", "_catches", "_quarry", "_summons")

    def __init__(self, parts, *, name: str, ports=(), nets=(), volume=None,
                 strokes=(), grows=None, tiles=None, flights=(), pens=None,
                 spawners=None, catches=(), quarry=None, summons=None):
        name = _named(name)
        given = _given_parts(parts, name)
        cells, casing, roles, kept, contents, hung = _collect(given, name)
        owners = {cell: part for part in kept for cell in part.cells}
        blocks = _settled(name, cells, contents)
        _beds(blocks, name)
        _portals(blocks, name)
        for cell, role in roles.items():
            why = _unfit_as(blocks[cell], role)
            if why is not None:
                raise NBTError(f"circuit {name!r} holds {blocks[cell]} at "
                               f"{cell} as {role} casing: {why}")
        space = _volume(volume, blocks, owners, name)
        occupants = _occupants(hung, blocks, owners, space, name)
        tracks = _tracks(kept, blocks, owners, space, occupants, name)
        stalls = _stalls(occupants, blocks, owners, space, name)
        found = _ports(ports, blocks, occupants, name)
        declared = _nets(nets, blocks, occupants, found, name)
        crops = _crop_cells(kept)
        stated = _strokes(strokes, blocks, space, name, crops)
        charges = frozenset(part.at for part in kept if part.kind == "tnt")
        flown = _flights(flights, blocks, space, found, name, charges)
        grown = _growth(grows, blocks, space, name, crops)
        tiled = _tiling(tiles, owners, hung, space, grown, name)
        penned = _penned(pens, blocks, space, stalls, name)
        spawned = _spawned(spawners, blocks, space, occupants, name)
        caught = _caught(catches, blocks, owners, space, name)
        hunted = _quarried(quarry, caught, name)
        summoned = _summoned(summons, penned, blocks, name)
        set_ = object.__setattr__
        set_(self, "_name", name)
        set_(self, "_parts", kept)
        set_(self, "_blocks", MappingProxyType(blocks))
        set_(self, "_casing", casing)
        set_(self, "_roles", tuple(roles.items()))
        set_(self, "_ports", found)
        set_(self, "_nets", declared)
        set_(self, "_volume", space)
        set_(self, "_strokes", stated)
        set_(self, "_contents", MappingProxyType(contents))
        set_(self, "_occupants", occupants)
        set_(self, "_frame", None)
        set_(self, "_provenance", None)
        set_(self, "_wire", tuple(cell for cell, state in blocks.items()
                                  if state.name == _WIRE))
        set_(self, "_memo", {})
        set_(self, "_grows", grown)
        set_(self, "_tiles", tiled)
        set_(self, "_flights", flown)
        set_(self, "_tracks", tracks)
        set_(self, "_stalls", stalls)
        set_(self, "_shell", False)
        set_(self, "_pens", penned)
        set_(self, "_spawners", spawned)
        set_(self, "_catches", caught)
        set_(self, "_quarry", hunted)
        set_(self, "_summons", summoned)

    def __setattr__(self, name, value):
        raise AttributeError("a Circuit is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Circuit is immutable")

    # A value copies as itself, and pickles through its constructor (and
    # its frame and provenance): the default slot-by-slot rebuild would go
    # through __setattr__, and the memo is a cache, not part of the value.
    def __copy__(self) -> "Circuit":
        return self

    def __deepcopy__(self, memo) -> "Circuit":
        return self

    def __reduce__(self):
        return _rebuilt_circuit, (self._parts, self._name,
                                  tuple(self._ports.values()), self._nets,
                                  dict(self._volume), self._frame,
                                  self._provenance, self._strokes,
                                  dict(self._grows), self._tiles,
                                  self._flights, self._shell,
                                  dict(self._pens), dict(self._spawners),
                                  self._catches, self._quarry, self._summons)

    def _copy(self, *, frame=_KEEP, provenance=_KEEP,
              shell=_KEEP) -> "Circuit":
        """This circuit with its frame, its provenance or whether it is
        shelled replaced. A frame given is the one it is placed by, None for
        none; the states are turned for it at once, so a state no frame can
        turn is refused here."""
        made = object.__new__(Circuit)
        set_ = object.__setattr__
        for slot in Circuit.__slots__:
            set_(made, slot, getattr(self, slot))
        if provenance is not _KEEP:
            set_(made, "_provenance", provenance)
        if shell is not _KEEP:
            set_(made, "_shell", shell)
        if frame is _KEEP:
            # The memo's hash is of a key that holds the shell.
            set_(made, "_memo", {key: value
                                 for key, value in self._memo.items()
                                 if shell is _KEEP or key != "hash"})
            return made
        set_(made, "_frame", frame)
        set_(made, "_memo", {key: value for key, value in self._memo.items()
                             if key in _UNPLACED_MEMO})
        if frame is not None:
            made._memo["world"] = tuple(sorted(
                ((made._lay(cell), frame.state(state).canonical())
                 for cell, state in self._blocks.items()),
                key=lambda item: item[0]))
            made._memo["world_volume"] = tuple(sorted(
                (made._lay(cell), kind)
                for cell, kind in self._volume.items()))
            # What a block entity holds turns with nothing, and an item
            # frame turns the side it hangs on alone: the game's own turn of
            # a hanging entity moves its direction and leaves what it holds
            # and how far that is turned (javap, 26.3, HangingEntity.rotate
            # and mirror, which ItemFrame overrides neither of).
            made._memo["world_contents"] = tuple(sorted(
                ((made._lay(cell), held)
                 for cell, held in self._contents.items()),
                key=lambda item: item[0]))
            made._memo["world_occupants"] = tuple(sorted(
                ((made._lay(cell),
                  held if held.on is None
                  else held.with_on(frame.heading(held.on)))
                 for cell, held in self._occupants.items()),
                key=lambda item: item[0]))
        return made

    # -- what it is ----------------------------------------------------------

    @property
    def name(self) -> str:
        """The circuit's word for itself, in every refusal."""
        return self._name

    @property
    def parts(self) -> tuple:
        """Its parts, in anchor order ``(u, o, a)``; parts that wrote the
        same state holding the same contents in one cell, or put the same
        entity in one, kept once."""
        return self._parts

    @property
    def blocks(self):
        """``{local cell: BlockState}``: every cell settled, its state
        complete and canonical, in cell order. Read-only. An entity's cell
        is none of them: an entity part writes no block.

        Every dust stands at the sides and power the wire rule settles it
        to (``wire_sides``, then ``settle_wires``), so these cells are what
        a caller hands the signal model's ``settle``, ``reach``,
        ``unreached`` or ``rest_states``: an observer watching a dust finds
        it at its rest, never at a state the settle would derive anew."""
        return self._blocks

    @property
    def block_entities(self):
        """``{local cell: Contents}``: what the block entity of each block
        that keeps one holds, a
        :class:`~heaton_voxel.craft.contents.Contents` -- a container's
        items, a comparator's output -- in cell order. Read-only."""
        return self._contents

    @property
    def occupants(self):
        """``{local cell: Occupant}``: the entity standing or hanging in
        each cell an entity part puts one in, an
        :class:`~heaton_voxel.craft.contents.Occupant`, a frame's ``on``
        in the circuit's own terms, in cell order. Read-only."""
        return self._occupants

    @property
    def tracks(self) -> tuple:
        """Its :class:`Track` values, one a cart standing on a rail part,
        in the order of their carts' cells, local: derived from its parts,
        never declared, so a circuit read back has them as written. ``()``
        where no cart stands on a rail."""
        return self._tracks

    @property
    def stalls(self) -> tuple:
        """The cell each villager of it stands in, its stall, in cell
        order, local: derived from its parts, never declared, the cell
        over each kept clear as ``access``. ``()`` where it holds no
        villager."""
        return self._stalls

    @property
    def bins(self) -> tuple:
        """The cell of each bin's cart, local, in cell order: each track
        of one rail whose cart is a hopper cart, which claims no cell over
        its rail -- nothing travels on it -- and whose cart holds play.
        Derived from its parts, as its tracks are, and among them. ``()``
        where it has none."""
        return tuple(track.cart for track in self._tracks
                     if _is_bin(track.rails, self._occupants[track.cart]))

    def world_bins(self) -> tuple:
        """:attr:`bins` of the placed circuit, each the world cell the
        frame puts it at, in world cell order. ``NBTError`` for a circuit
        not placed."""
        self._placed()
        return tuple(sorted(self._lay(cell) for cell in self.bins))

    @property
    def pens(self):
        """``{local cell: entity type}`` in cell order: where the owner's
        animals of each kind may stand, a mob no layout holds, a villager
        among them where the circuit lays none of its own. Intent, as
        its growth is: no digest reads it, and a schematic carries it as
        ``Pens`` only where it declares some. Read-only, and empty for a
        circuit that pens nothing."""
        return self._pens

    def world_pens(self) -> dict:
        """:attr:`pens` of the placed circuit, each cell the world cell the
        frame puts it at, in world cell order. ``NBTError`` for a circuit
        not placed."""
        self._placed()
        return dict(sorted((self._lay(cell), kind)
                           for cell, kind in self._pens.items()))

    @property
    def spawners(self):
        """``{local cell: (entity type, ...)}`` in cell order: where a
        spawner of one of those kinds must already stand, a cell it neither
        lays nor keeps clear. Intent, as its pens are: no digest reads it,
        and a schematic carries it as ``Spawners`` only where it declares
        some; each cell is a ``("spawner", cell)`` need (:attr:`needs`).
        Read-only, and empty for a circuit that needs none."""
        return self._spawners

    def world_spawners(self) -> dict:
        """:attr:`spawners` of the placed circuit, each cell the world cell
        the frame puts it at, in world cell order. ``NBTError`` for a
        circuit not placed."""
        self._placed()
        return dict(sorted((self._lay(cell), kinds)
                           for cell, kinds in self._spawners.items()))

    @property
    def catches(self) -> tuple:
        """The local cells its own work brings monsters into, in cell
        order, each one it keeps clear, lays as water or puts a hopper or a
        portal's cell in; what they hold is its :attr:`quarry`. Intent, as
        its pens are: no digest reads it, and a schematic carries it as
        ``Catches`` only where it declares some. ``()`` for a circuit that
        catches nothing."""
        return self._catches

    def world_catches(self) -> tuple:
        """:attr:`catches` of the placed circuit, each the world cell the
        frame puts it at, in world cell order. ``NBTError`` for a circuit
        not placed."""
        self._placed()
        return tuple(sorted(self._lay(cell) for cell in self._catches))

    @property
    def quarry(self) -> tuple:
        """The entity types its catches hold, in the order named, in place
        of :data:`~.ecology.MONSTERS`, which they hold where it names none:
        ``()``. Intent, as its catches are: no digest reads it, and a
        schematic carries it as ``Quarry`` only where it names some."""
        return self._quarry

    @property
    def summons(self) -> tuple:
        """The local feet cells the villagers it pens may summon an iron
        golem into, in cell order: over its own cells alone, every one the
        game's rule gives (:func:`~.ecology.golem_floors`). Intent, as its
        catches are: no digest reads it, and a schematic carries it as
        ``Summons`` only where it declares some; each cell it pens a
        villager in is then a ``("golems", cell)`` need (:attr:`needs`).
        ``()`` for a circuit that says nothing of golems."""
        return self._summons

    def world_summons(self) -> tuple:
        """:attr:`summons` of the placed circuit, each the world cell the
        frame puts it at, in world cell order. ``NBTError`` for a circuit
        not placed."""
        self._placed()
        return tuple(sorted(self._lay(cell) for cell in self._summons))

    @property
    def layout_format(self) -> int:
        """The format its layout text is written in
        (:func:`~.layout.layout_format`): 1 with no block entity and no
        entity, 2 with either."""
        return layout_format(self._contents, self._occupants)

    @property
    def casing(self) -> frozenset:
        """The local cells marked casing."""
        return self._casing

    @property
    def roles(self) -> dict:
        """``{local cell: role}``, in cell order: each casing cell that
        names a role of :data:`~.casing.ROLES`, and no other. A fresh dict
        each time."""
        return dict(self._roles)

    @property
    def ports(self):
        """``{name: Port}`` in name order, local. Read-only."""
        return self._ports

    @property
    def nets(self) -> tuple:
        """Its :class:`Net` values in name order, local, each one's
        sources and sinks sorted."""
        return self._nets

    @property
    def volume(self):
        """``{local cell: kind}`` in cell order: the cells it keeps clear.
        Read-only."""
        return self._volume

    @property
    def strokes(self) -> tuple:
        """Its :class:`Stroke` values in name order, local, each one's moves
        sorted: ``()`` where no piston of it declares one."""
        return self._strokes

    def stroke(self, name: str) -> Stroke:
        """Its stroke named ``name``; an ``NBTError`` for a name it lacks,
        saying which it has."""
        for stroke in self._strokes:
            if stroke.name == name:
                return stroke
        names = _listed(repr(stroke.name) for stroke in self._strokes)
        raise NBTError(f"circuit {self._name!r} has no stroke {name!r}: its "
                       f"strokes are {names or 'none'}")

    def stroke_cells(self, name: str) -> tuple:
        """The local cells stroke ``name`` touches, sorted: its piston, the
        cell its arm enters, each block it moves and the cell each lands
        in."""
        return _stroke_cells(self.stroke(name), self._blocks)

    def cuts(self, name: str) -> tuple:
        """The local cells of crops (:meth:`~.parts.Part.crop`) and
        saplings (:meth:`~.parts.Part.sapling`) stroke ``name`` enters,
        sorted: each its arm or a block it moves goes into, which its
        extension cuts and its return leaves empty. Intent,
        as the stroke is: no digest reads it, though the crop's part is in
        a tiling's text. ``()`` for a stroke that cuts nothing; an
        ``NBTError`` for a name it has no stroke of."""
        return _cuts(self.stroke(name), self._blocks,
                     _crop_cells(self._parts))

    def pose(self, *out: str) -> dict:
        """``{local cell: BlockState}`` in cell order: its blocks with the
        strokes named in ``out`` out, each state complete and canonical --
        for each, its piston's base ``extended=true``, its arm
        (``minecraft:piston_head``, facing the way the piston does,
        ``short=false``, ``type`` ``sticky`` for a sticky piston and
        ``normal`` for a plain one) in the cell before it, the state of each
        block it moves one cell on, and no block in a moved cell nothing
        lands in. Geometry, not the game: what the motion model and the game
        say a stroke does is the writer's and the run's. ``pose()`` is
        ``dict(blocks)``.

        Refused (``NBTError``): a name it has no stroke of, one named twice,
        and two strokes whose cells meet, which cannot both be out."""
        strokes = []
        touched: dict = {}
        for label in out:
            stroke = self.stroke(label)
            if stroke in strokes:
                raise NBTError(f"a pose of circuit {self._name!r} names "
                               f"stroke {label!r} twice")
            for cell in _stroke_cells(stroke, self._blocks):
                other = touched.get(cell)
                if other is not None:
                    first, second = sorted((other, label))
                    raise NBTError(f"strokes {first!r} and {second!r} of "
                                   f"circuit {self._name!r} move through "
                                   f"one cell, {cell}, and cannot both be "
                                   f"out")
                touched[cell] = label
            strokes.append(stroke)
        posed = dict(self._blocks)
        for stroke in strokes:
            base = self._blocks[stroke.piston]
            step = _facing_step(base)
            for cell in stroke.moves:
                del posed[cell]
            for cell in stroke.moves:
                posed[_plus(cell, step)] = self._blocks[cell]
            posed[_plus(stroke.piston, step)] = BlockState(_ARM, {
                "facing": base.properties["facing"], "short": "false",
                "type": _ARM_TYPES[base.name]}).canonical()
            posed[stroke.piston] = BlockState(base.name, {
                **base.properties, "extended": "true"}).canonical()
        return dict(sorted(posed.items()))

    @property
    def flights(self) -> tuple:
        """Its :class:`Flight` values in the order its chains run, local,
        each one's carries sorted: ``()`` where it flies nowhere."""
        return self._flights

    def flight(self, name: str) -> Flight:
        """Its flight named ``name``; an ``NBTError`` for a name it lacks,
        saying which it has."""
        for flight in self._flights:
            if flight.name == name:
                return flight
        names = _listed(repr(flight.name) for flight in self._flights)
        raise NBTError(f"circuit {self._name!r} has no flight {name!r}: its "
                       f"flights are {names or 'none'}")

    def flight_pose(self, name: str, k: int) -> dict:
        """``{local cell: BlockState}`` in cell order: its blocks with what
        flight ``name`` carries ``k`` cycles along it, ``k`` 0 to its
        cycles, after every flight before it in its chain -- each carried
        block's state as the rule lays it, at its rest cell moved by the
        steps of those cycles, and no block in a rest cell nothing lands
        in. A charge the flight spends (:attr:`Flight.spends`) is in every
        pose of it but the last, ``k`` its cycles, and in no pose of a
        flight after it: once primed it is no block. Geometry, not the
        game: what the motion model and the game say a flight does is the
        writer's and the run's. ``flight_pose(name,
        0)`` of a flight from rest is ``dict(blocks)``, and of one started
        after another that one's last pose.

        Refused (``NBTError``): a name it has no flight of, and ``k`` that
        is no whole number from 0 to the flight's cycles."""
        return _flight_pose(self._flights, self._blocks, self._name, name, k)

    @property
    def grows(self):
        """``{local cell: (block id, ...)}`` in cell order: for each cell it
        keeps clear or puts a block in, the blocks that may stand there
        besides what the rule lays, each by its id whatever its properties.
        Intent, as a stroke is: no layout digest reads it, though a
        tiling's text says it (:meth:`tiling_text`), so a crop's own plant,
        which it names, moves a tiling digest as the crop's part does. A
        sapling's cell names the sapling and its tree's log.
        Read-only, and empty for a circuit where nothing grows."""
        return self._grows

    def world_grows(self) -> dict:
        """:attr:`grows` of the placed circuit, each cell the world cell
        the frame puts it at, in world cell order; a block id turns with
        no frame. ``NBTError`` for a circuit not placed."""
        self._placed()
        return dict(sorted((self._lay(cell), grown)
                           for cell, grown in self._grows.items()))

    @property
    def tiles(self) -> Tiles | None:
        """The :class:`Tiles` it declares, its cells sorted and its items
        whole ids, sorted; None where it declares none."""
        return self._tiles

    @property
    def frame(self) -> Frame | None:
        """The :class:`~heaton_voxel.craft.geometry.Frame` placing it --
        its origin the floor block under local ``(0, 0, 0)`` -- or None for
        a circuit not placed yet."""
        return self._frame

    @property
    def provenance(self):
        """How it was made, when that was more than its constructor:
        :class:`Joined`, :class:`Tiled`, :class:`Found`, or None."""
        return self._provenance

    @property
    def wire_cells(self) -> tuple:
        """The local cells holding redstone dust, in cell order: a circuit
        with any is wire-bearing, so where it stands decides the order the
        game updates its dust in."""
        return self._wire

    @property
    def needs(self) -> tuple:
        """What it needs of where it stands, ``(what, local cell)`` pairs
        in cell order: ``("sky", cell)`` for each daylight detector
        (:meth:`~.parts.Part.detector`), whose power is what the sky over
        it gives, ``("fall", cell)`` for each cell a flight of it spends
        a charge in (:attr:`Flight.spends`, the charge's rest cell moved by
        its chain's steps), where a primed charge falls from, and
        ``("light", cell)`` for each crop (:meth:`~.parts.Part.crop`) whose
        soil is farmland -- wheat, carrots, potatoes and beetroots -- which
        asks raw brightness 8 at its own cell before its soil
        (``CropBlock.canSurvive``, javap 26.4): a kind of its own, never the
        detector's ``sky``, since nothing about it is the sky's or the
        clock's to give, and the writer judges it by open sky over the crop.
        Nether wart, on soul sand, asks no light and needs nothing, and
        neither does a sapling, which survives in the dark: the light its
        growth asks for is the rule's to bring.
        ``("box", cell)`` for each lava source (:meth:`~.parts.Part.lava`):
        its box closed round it and nothing within its reach for fire to
        take, a kind of its own, which the writer judges.
        ``("spawner", cell)`` for each cell a spawner must stand in
        (:attr:`spawners`, which has the kinds it may be of).
        ``("golems", cell)`` for each cell a circuit that declares
        :attr:`summons` pens a villager in: from there no golem may be
        summoned onto any floor but those, the world's among them. And
        nothing else yet: no part needs the dark, a dimension or dry ground.
        Empty for a circuit holding no detector, no farmland crop and no
        lava, spending no charge, needing no spawner and declaring no
        summons."""
        from .parts import CROPS
        lit = sorted(part.at for part in self._parts
                     if part.kind == "crop"
                     and CROPS[part.intent["plant"]].soil
                     == "minecraft:farmland")
        return tuple(sorted(
            [("sky", cell) for cell in self._detector_cells()]
            + [("fall", cell) for cell in self._fall_cells()]
            + [("light", cell) for cell in lit]
            + [("box", part.at) for part in self._parts
               if part.kind == "lava"]
            + [("spawner", cell) for cell in self._spawners]
            + [("golems", cell) for cell, kind in self._pens.items()
               if self._summons and kind == VILLAGER],
            key=lambda need: (need[1], need[0])))

    def world_needs(self) -> tuple:
        """:attr:`needs` of the placed circuit, each cell the world cell
        the frame puts it at, in world cell order. ``NBTError`` for a
        circuit not placed."""
        self._placed()
        return tuple(sorted(((what, self._lay(cell))
                             for what, cell in self.needs),
                            key=lambda need: (need[1], need[0])))

    def _detector_cells(self) -> list:
        """The local cells holding a daylight detector, in cell order."""
        return sorted(part.at for part in self._parts
                      if part.kind == "detector")

    def _fall_cells(self) -> list:
        """The local cells a flight of it spends a charge in, in cell
        order (:func:`_spent_at`)."""
        found = {flight.name: flight for flight in self._flights}
        return sorted({cell for flight in self._flights
                       for cell in _spent_at(found, flight)})

    @property
    def destructive(self) -> bool:
        """Whether running it destroys what it reaches: a circuit that
        declares a flight is, since what a flying machine carries goes
        where nobody stands to stop it (PLAN.md's decision 1), and so is
        one holding TNT (:meth:`~.parts.Part.tnt`), whether it flies or
        not, since a charge primed is a blast."""
        return bool(self._flights) or any(state.name == _TNT
                                          for state in self._blocks.values())

    @property
    def shell(self) -> bool:
        """Whether it is a shelled circuit (:meth:`shelled`): the bench's
        form of a circuit that holds a charge, in a hollow box of obsidian,
        which no Builder writes."""
        return self._shell

    def __len__(self) -> int:
        return len(self._blocks)

    # -- comparing -----------------------------------------------------------

    def _key(self) -> tuple:
        return (self._name, tuple(self._blocks.items()),
                tuple(sorted(self._casing)), self._roles,
                tuple(self._volume.items()),
                tuple(self._ports.items()), self._nets, self._strokes,
                tuple(self._contents.items()), tuple(self._occupants.items()),
                self._frame, tuple(self._grows.items()), self._tiles,
                self._flights, self._shell, tuple(self._pens.items()),
                tuple(self._spawners.items()), self._catches,
                self._quarry, self._summons,
                tuple(sorted(part.at for part in self._parts
                             if part.kind == "turf")))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Circuit):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        found = self._memo.get("hash")
        if found is None:
            found = self._memo["hash"] = hash((Circuit, self._key()))
        return found

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> "Circuit":
        """This circuit stood on the floor block ``(x, y, z)``, unturned:
        local ``(a, u, o)`` at ``(x + a, y + 1 + u, z + o)``. That is
        :meth:`turned` by ``Frame((x, y, z))``."""
        return self.turned(Frame((x, y, z)))

    def turned(self, frame) -> "Circuit":
        """This circuit placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``: each cell at
        ``frame.cell(a, u, o)`` one row up, each state turned by
        ``frame.state`` and made canonical, each port's face by
        ``frame.heading``. A circuit placed already is placed again inside
        ``frame``: the two frames compose
        (:meth:`~heaton_voxel.craft.geometry.Frame.within`), as a piece of
        furniture's do.

        Anything but a Frame is an ``NBTError``; a state the schematic
        vocabulary cannot turn is
        :class:`~heaton_voxel.craft.errors.Refused`, in any frame that
        turns."""
        if not isinstance(frame, Frame):
            raise NBTError(f"a circuit is placed by a craft.geometry.Frame, "
                           f"not {frame!r}")
        if self._frame is not None:
            frame = self._frame.within(frame)
        return self._copy(frame=frame)

    def unplaced(self) -> "Circuit":
        """This circuit not placed: the rule alone, its provenance kept."""
        return self._copy(frame=None)

    # -- world answers -------------------------------------------------------

    def _placed(self) -> Frame:
        if self._frame is None:
            raise NBTError(f"circuit {self._name!r} is not placed yet: put it "
                           f"on a floor with .at(x, y, z) or "
                           f".turned(Frame((x, y, z), facing)), y the floor "
                           f"block it stands on")
        return self._frame

    def _lay(self, cell) -> tuple:
        """The world cell of a local cell: ``frame.cell`` one row up."""
        x, y, z = self._frame.cell(*cell)
        return (x, y + 1, z)

    def world_cell(self, cell) -> tuple:
        """The world cell of the local cell ``cell``, any cell: where
        ``frame.cell`` puts it, one row up. ``NBTError`` for a circuit not
        placed, or a cell that is not three whole numbers."""
        self._placed()
        return self._lay(_cell(cell, "a local cell"))

    def world_face(self, face: str) -> str:
        """The world face of the local face ``face``: ``frame.heading``,
        ``up`` and ``down`` unchanged. ``NBTError`` for a circuit not
        placed, or a word that is none of the six faces."""
        frame = self._placed()
        if not isinstance(face, str) or face not in FACES:
            raise NBTError(f"a face is one of {', '.join(FACES)}, not "
                           f"{face!r}")
        return frame.heading(face)

    def world_cells(self) -> dict:
        """``{world cell: BlockState}``: every cell of the placed circuit,
        its state turned by the frame, complete and canonical, in cell
        order. A fresh dict each call."""
        self._placed()
        return dict(self._memo["world"])

    def world_volume(self) -> dict:
        """``{world cell: kind}``: the placed circuit's volume, in cell
        order."""
        self._placed()
        return dict(self._memo["world_volume"])

    def world_expects(self) -> dict:
        """``{world cell: BlockState}`` the world must already hold: none
        yet, since no circuit declares any."""
        self._placed()
        return {}

    def world_block_entities(self) -> dict:
        """``{world cell: Contents}``: what the block entity of each block
        the placed circuit writes that keeps one holds, at the world cell
        the frame puts it, in cell order -- each value
        :attr:`block_entities` holds, since no turn changes what a block
        entity holds. A fresh dict each call."""
        self._placed()
        return dict(self._memo["world_contents"])

    def world_entities(self) -> dict:
        """``{world cell: Occupant}``: each entity the placed circuit puts
        in the world, at the world cell the frame puts its cell, in cell
        order: a frame hung on the side its ``on`` is turned to by the
        frame's heading, ``up`` and ``down`` unchanged, and everything else
        of it -- what it holds, how far that is turned, a cart -- as
        :attr:`occupants` holds it. A fresh dict each call."""
        self._placed()
        return dict(self._memo["world_occupants"])

    def world_tracks(self) -> tuple:
        """Its :attr:`tracks` in world cells, each cart, rail and stop at
        the world cell the frame puts it, in the order the track holds
        them: what the writer, ``verify`` and ``finish()`` read a cart
        found on its track by."""
        self._placed()
        return tuple(Track(self._lay(track.cart),
                           tuple(self._lay(cell) for cell in track.rails),
                           tuple(self._lay(cell) for cell in track.stops))
                     for track in self._tracks)

    def world_stalls(self) -> tuple:
        """Its :attr:`stalls` in world cells, sorted: where each villager
        stands once the circuit is placed."""
        self._placed()
        return tuple(sorted(self._lay(cell) for cell in self._stalls))

    def world_ports(self) -> dict:
        """``{name: Port}`` in name order: each cell and stand where the
        frame puts it, each face turned by it."""
        frame = self._placed()
        return {name: Port(name, self._lay(port.cell),
                           frame.heading(port.face), port.kind,
                           None if port.stand is None
                           else self._lay(port.stand), port.walked)
                for name, port in self._ports.items()}

    def world_nets(self) -> tuple:
        """Its :class:`Net` values in name order, each one's sources and
        sinks the world cells the frame puts them at, sorted, and its kind
        kept."""
        self._placed()
        return tuple(net._replace(sources=tuple(sorted(map(self._lay,
                                                            net.sources))),
                                  sinks=tuple(sorted(map(self._lay,
                                                          net.sinks))))
                     for net in self._nets)

    def world_strokes(self) -> tuple:
        """Its :class:`Stroke` values in name order, each one's piston and
        moves the world cells the frame puts them at, its moves sorted."""
        self._placed()
        return tuple(stroke._replace(
            piston=self._lay(stroke.piston),
            moves=tuple(sorted(map(self._lay, stroke.moves))))
            for stroke in self._strokes)

    def world_cuts(self, name: str) -> tuple:
        """:meth:`cuts` of the placed circuit, each cell the world cell the
        frame puts it at, sorted. ``NBTError`` for a circuit not placed."""
        self._placed()
        return tuple(sorted(self._lay(cell) for cell in self.cuts(name)))

    def world_stroke_cells(self, name: str) -> tuple:
        """The world cells stroke ``name`` touches, sorted:
        :meth:`stroke_cells` where the frame puts them."""
        self._placed()
        return tuple(sorted(map(self._lay, self.stroke_cells(name))))

    def world_pose(self, *out: str) -> dict:
        """``{world cell: BlockState}`` in cell order: :meth:`pose` laid by
        the frame, each cell where the frame puts it and each state turned
        by it and made canonical -- an arm's ``facing`` turned with its
        piston's, its ``type`` the piston's own. ``world_pose()`` is
        :meth:`world_cells`."""
        frame = self._placed()
        return dict(sorted((self._lay(cell), frame.state(state).canonical())
                           for cell, state in self.pose(*out).items()))

    def world_flights(self) -> tuple:
        """Its :class:`Flight` values in the order its chains run, each
        travel's piston and each carried cell the world cell the frame
        puts it at, the carries sorted, and the step the world step the
        frame turns it to."""
        self._placed()
        zero = self._lay((0, 0, 0))
        return tuple(flight._replace(
            cycle=tuple((self._lay(cell), travel)
                        for cell, travel in flight.cycle),
            step=tuple(a - b for a, b in zip(self._lay(flight.step), zero)),
            carries=tuple(sorted(map(self._lay, flight.carries))),
            spends=tuple(sorted(map(self._lay, flight.spends))))
            for flight in self._flights)

    def world_flight_pose(self, name: str, k: int) -> dict:
        """``{world cell: BlockState}`` in cell order: :meth:`flight_pose`
        laid by the frame, each cell where the frame puts it and each state
        turned by it and made canonical. ``world_flight_pose(name, 0)`` of
        a flight from rest is :meth:`world_cells`."""
        frame = self._placed()
        return dict(sorted((self._lay(cell), frame.state(state).canonical())
                           for cell, state
                           in self.flight_pose(name, k).items()))

    def claim(self) -> frozenset:
        """Every world cell the placed circuit takes: its cells, its volume
        and every cell an entity of it stands or hangs in."""
        self._placed()
        return frozenset([cell for cell, _ in self._memo["world"]]
                         + [cell for cell, _ in self._memo["world_volume"]]
                         + [cell for cell, _
                            in self._memo["world_occupants"]])

    def box(self, *, volume: bool = True) -> tuple:
        """``((x0, y0, z0), (x1, y1, z1))``: the world box of the placed
        circuit's cells and, with ``volume``, its volume and every cell an
        entity of it stands or hangs in."""
        self._placed()
        cells = [cell for cell, _ in self._memo["world"]]
        if volume:
            cells += [cell for cell, _ in self._memo["world_volume"]]
            cells += [cell for cell, _ in self._memo["world_occupants"]]
        return _span(cells)

    def corner(self) -> tuple:
        """The low corner of the placed circuit's cells, never of its
        volume nor of where its entities stand: ``box(volume=False)[0]``,
        the point a hash class is taken of."""
        return self.box(volume=False)[0]

    def footprint(self) -> tuple:
        """The ``(x, z)`` columns the placed circuit takes, sorted: every
        column of its :meth:`claim`."""
        return tuple(sorted({(x, z) for x, _, z in self.claim()}))

    def bounds(self, *, volume: bool = True) -> tuple:
        """``((a0, u0, o0), (a1, u1, o1))``: the local box of the cells
        and, with ``volume``, the volume and every cell an entity of it
        stands or hangs in, placed or not."""
        cells = list(self._blocks)
        if volume:
            cells += list(self._volume)
            cells += list(self._occupants)
        return _span(cells)

    # -- composing it --------------------------------------------------------

    def _composable(self) -> None:
        """Refuse to compose a circuit placed already."""
        if self._frame is not None:
            raise NBTError(f"compose before placing: circuit {self._name!r} "
                           f"is placed by {self._frame!r}")

    def _grounded(self) -> None:
        """Refuse to join or tile a circuit that declares a flight, or one
        that is shelled (:meth:`shelled`), the bench's form, laid alone."""
        if self._shell:
            raise NBTError(f"circuit {self._name!r} is shelled, the bench's "
                           f"form of a circuit that holds a charge, and a "
                           f"shelled circuit is neither joined nor tiled: "
                           f"compose the circuit, then shell it")
        if self._flights:
            names = _listed(repr(flight.name) for flight in self._flights)
            which = "a flight" if len(self._flights) == 1 else "flights"
            raise NBTError(f"circuit {self._name!r} declares {which}, "
                           f"{names}, and a flying machine is neither "
                           f"joined nor tiled: lay it alone, and fly it "
                           f"further by a longer corridor")

    def mirrored(self) -> "Circuit":
        """This circuit in the other hand: every cell ``(-a, u, o)``, every
        part the part its state is once a mirror along across has turned it
        (a repeater toward east comes back toward west, a stair corner's
        left its right), each casing mark and role kept and each block entity
        holding what it held, each entity in its cell mirrored -- a frame
        hung on the side the mirror heads its ``on`` to, what it holds and
        how far that is turned kept -- port faces east and west swapped,
        stands, net cells, volume, stroke and flight cells mirrored, a
        flight's step with them -- settled
        afresh, which for a rule the game keeps symmetric is the settled
        circuit mirrored.
        ``c.mirrored().turned(F)`` places what ``c`` placed by ``F`` with
        its hand toggled does. How it was made is mirrored with it: a join
        of the members mirrored, a tiling of the unit mirrored stepping the
        other way across; and its growth cells, its pens, its spawner, catch
        and summons cells and its tiles are mirrored, the tiles stepping the
        other way across."""
        self._composable()
        made = Circuit(
            [_mirrored_part(part) for part in self._parts], name=self._name,
            ports=[Port(port.name, _flipped(port.cell),
                        _MIRROR.heading(port.face), port.kind,
                        None if port.stand is None else _flipped(port.stand),
                        port.walked)
                   for port in self._ports.values()],
            nets=[net._replace(sources=tuple(map(_flipped, net.sources)),
                               sinks=tuple(map(_flipped, net.sinks)))
                  for net in self._nets],
            volume={_flipped(cell): kind
                    for cell, kind in self._volume.items()},
            strokes=[stroke._replace(piston=_flipped(stroke.piston),
                                     moves=tuple(map(_flipped, stroke.moves)))
                     for stroke in self._strokes],
            flights=[flight._replace(
                         cycle=tuple((_flipped(cell), travel)
                                     for cell, travel in flight.cycle),
                         step=_flipped(flight.step),
                         carries=tuple(map(_flipped, flight.carries)),
                         spends=tuple(map(_flipped, flight.spends)))
                     for flight in self._flights],
            grows={_flipped(cell): grown
                   for cell, grown in self._grows.items()},
            tiles=_moved_tiles(self._tiles, _flipped,
                               None if self._tiles is None
                               else _flipped(self._tiles.step)),
            pens={_flipped(cell): kind
                  for cell, kind in self._pens.items()},
            spawners={_flipped(cell): kinds
                      for cell, kinds in self._spawners.items()},
            catches=map(_flipped, self._catches), quarry=self._quarry,
            summons=map(_flipped, self._summons))
        return made._copy(provenance=_mirrored_provenance(self._provenance),
                          shell=self._shell)

    def moved(self, across: int = 0, up: int = 0, out: int = 0) -> "Circuit":
        """This circuit with every cell, stand, net cell, volume cell,
        stroke cell, flight cell, growth cell, pen, spawner cell, catch
        cell, summons cell and tile cell moved by ``(across, up, out)``,
        three whole numbers; how it was made kept. Its digests do not move: a layout's
        lines count from its own corner, and so do a tiling's."""
        self._composable()
        shift = _cell((across, up, out),
                      f"how far circuit {self._name!r} moves")
        made = _shifted(self, shift, name=self._name, tiles=True)
        return made._copy(provenance=self._provenance, shell=self._shell)

    def joined(self, *others, connect=None,
               name: str | None = None) -> "Circuit":
        """One circuit of this one and ``others``, every one unplaced: their
        parts together, settled afresh, so dust and shapes at the seams join
        as the game would join them (a dot a seam joins is refused); their
        volumes together, a cell two keep clear kept for the kind earlier in
        :data:`VOLUMES`; and their ports and nets, but where ``connect``
        (``{out port: in port}``) meets two ports, face to face in adjacent
        cells, an out port with the in port of its own kind. A met pair
        leaves the ports, and the net ending at the out port and the net
        starting at the in port become one, named by the first, from every
        source but the in port's cell to both nets' sinks, at the larger
        level either sets. Their strokes together, each as its member
        declared it, and their growth, a cell two name growing what either
        names, and their pens, a cell two pen holding one kind, their
        spawners, a cell two name needing the same kinds, and their
        catches, holding what any of them holds: every member's quarry
        together, and :data:`~.ecology.MONSTERS` among it where one that
        catches names none beside one that does. Their summons together,
        held over the join as any circuit's are, so a member whose blocks
        give another's villagers a floor is refused. Their tiles are left
        out: a join is no tiling of any one of
        them. A circuit that declares a flight is joined with nothing: what
        it carries flies past whatever stands beside it. Named ``" + "``
        and the members' names unless ``name`` is given; made by
        :class:`Joined`, which says it is a layout of its own: its members'
        verdicts are not its own.

        Refused (``NBTError``, each naming the members): two members putting
        different things in one cell -- two states, one state holding two
        contents, two entities; a member's cell another keeps clear; a member's
        block in a cell another puts an entity in, and a member's entity in a
        cell another keeps clear; two ports, two nets or two strokes of one
        name (rename one with :meth:`relabeled`); a meeting naming a port no
        member has, pairing kinds that do not meet, ports not face to face in
        adjacent cells, or one in port met twice; nets that cannot be told
        apart at a meeting; and a net starting at an in port whose out port is
        on no net, which nothing declared would feed; two members penning
        two kinds in one cell; two needing a spawner of different kinds in
        one; a spawner's cell another member lays or keeps clear; and a
        member that declares a flight. A member that is no Circuit is a
        ``TypeError``."""
        self._composable()
        members = (self,) + others
        for member in others:
            if not isinstance(member, Circuit):
                raise TypeError(f"a circuit is joined with other Circuit "
                                f"values, and {member!r} is not one")
            member._composable()
        for member in members:
            member._grounded()
        name = _named(" + ".join(member._name for member in members)
                      if name is None else name)
        held: dict = {}
        hung: dict = {}
        for member in members:
            for part in member._parts:
                if part.occupant is not None:
                    found = hung.get(part.at)
                    if found is None:
                        hung[part.at] = (part, member)
                    elif found[0] != part:
                        raise NBTError(f"circuit {name!r} puts two things in "
                                       f"{part.at}: {found[0]!r} of "
                                       f"{found[1]._name!r} and {part!r} of "
                                       f"{member._name!r}")
                    continue
                for cell, state in part.cells.items():
                    found = held.get(cell)
                    if found is None:
                        held[cell] = (state, part, member)
                    elif (found[0] != state
                          or found[1].contents != part.contents):
                        raise NBTError(f"circuit {name!r} puts two things in "
                                       f"{cell}: {found[1]!r} of "
                                       f"{found[2]._name!r} and {part!r} of "
                                       f"{member._name!r}")
        for i, member in enumerate(members):
            for j, other in enumerate(members):
                if i == j:
                    continue
                for cell in member._blocks:
                    kind = other._volume.get(cell)
                    there = other._occupants.get(cell)
                    if kind is None and there is None:
                        continue
                    # A cart of one member may stand on a rail of another.
                    if kind is None and _on_rail(member._owner(cell), there):
                        continue
                    said = _noun(member._owner(cell), member._blocks[cell])
                    if kind is not None:
                        raise NBTError(f"circuit {name!r} cannot be made: "
                                       f"{member._name!r} puts {said} at "
                                       f"{cell}, which {other._name!r} keeps "
                                       f"clear for {kind}")
                    raise NBTError(f"circuit {name!r} cannot be made: "
                                   f"{member._name!r} puts {said} at {cell}, "
                                   f"where the {_entity_word(there)} of "
                                   f"{other._name!r} {_rests(there)}: an "
                                   f"entity's cell is kept clear")
                for cell, occupant in member._occupants.items():
                    kind = other._volume.get(cell)
                    if kind is not None:
                        raise NBTError(f"circuit {name!r} cannot be made: "
                                       f"{member._name!r} puts its "
                                       f"{_entity_word(occupant)} at {cell}, "
                                       f"which {other._name!r} keeps clear "
                                       f"for {kind}")
        volume: dict = {}
        for member in members:
            for cell, kind in member._volume.items():
                kept = volume.get(cell)
                if kept is None or VOLUMES.index(kind) < VOLUMES.index(kept):
                    volume[cell] = kind
        ports: dict = {}
        nets: dict = {}
        for member in members:
            for label, port in member._ports.items():
                if label in ports:
                    raise NBTError(f"circuit {name!r} would hold two ports "
                                   f"named {label!r}, of "
                                   f"{ports[label][1]._name!r} and of "
                                   f"{member._name!r}: rename one with "
                                   f"relabeled()")
                ports[label] = (port, member)
            for net in member._nets:
                if net.name in nets:
                    raise NBTError(f"circuit {name!r} would hold two nets "
                                   f"named {net.name!r}, of "
                                   f"{nets[net.name][1]._name!r} and of "
                                   f"{member._name!r}: rename one with "
                                   f"relabeled()")
                nets[net.name] = (net, member)
        strokes: dict = {}
        for member in members:
            for stroke in member._strokes:
                if stroke.name in strokes:
                    raise NBTError(f"circuit {name!r} would hold two strokes "
                                   f"named {stroke.name!r}, of "
                                   f"{strokes[stroke.name][1]._name!r} and of "
                                   f"{member._name!r}: rename one with "
                                   f"relabeled()")
                strokes[stroke.name] = (stroke, member)
        grown: dict = {}
        for member in members:
            for cell, blocks in member._grows.items():
                grown[cell] = tuple(sorted(set(grown.get(cell, ()))
                                           | set(blocks)))
        penned: dict = {}
        for member in members:
            for cell, kind in member._pens.items():
                found = penned.get(cell)
                if found is not None and found[0] != kind:
                    raise NBTError(f"circuit {name!r} pens two kinds at "
                                   f"{cell}: {found[0]} of "
                                   f"{found[1]._name!r} and {kind} of "
                                   f"{member._name!r}")
                penned[cell] = (kind, member)
        spawned: dict = {}
        for member in members:
            for cell, kinds in member._spawners.items():
                found = spawned.setdefault(cell, (kinds, member))
                if set(found[0]) != set(kinds):
                    raise NBTError(f"circuit {name!r} needs two spawners at "
                                   f"{cell}: {' or '.join(found[0])} of "
                                   f"{found[1]._name!r} and "
                                   f"{' or '.join(kinds)} of "
                                   f"{member._name!r}")
        # A member that names no quarry catches MONSTERS, which is said
        # only beside one that names some.
        hunted: list = []
        if any(member._quarry for member in members):
            for member in members:
                for kind in member._quarry or (
                        MONSTERS if member._catches else ()):
                    if kind not in hunted:
                        hunted.append(kind)
        pairs = _meetings(connect, ports, name)
        merged = _merged_nets({label: net for label, (net, _) in nets.items()},
                              pairs, ports, name)
        met = {label for pair in pairs for label in pair}
        made = Circuit(
            [part for member in members for part in member._parts], name=name,
            ports=[port for label, (port, _) in ports.items()
                   if label not in met],
            nets=list(merged.values()), volume=volume,
            strokes=[stroke for stroke, _ in strokes.values()], grows=grown,
            pens={cell: kind for cell, (kind, _) in penned.items()},
            spawners={cell: kinds for cell, (kinds, _) in spawned.items()},
            catches={cell for member in members for cell in member._catches},
            quarry=hunted,
            summons={cell for member in members for cell in member._summons})
        return made._copy(provenance=Joined(members, pairs))

    def tiled(self, count: int, step, *, chain=None,
              name: str | None = None) -> "Circuit":
        """``count`` copies of this circuit, copy ``k`` moved by ``k *
        step`` and its ports, nets and strokes named ``name[k]``, joined
        (:meth:`joined`): ``chain`` (``{out port: in port}`` of this
        circuit) meets copy ``k``'s out port to copy ``k + 1``'s in port.
        Named ``"{name} x{count}"`` unless ``name`` is given; made by
        :class:`Tiled`, whose unit, count, step and chain say which counts
        the game must have run for the tiling to be one it ran. Each copy's
        growth comes with it, and the tiles this circuit declares, if any,
        are left out, as a join leaves them.

        ``count`` is a whole number, 1 or more; ``step`` three whole
        numbers, not all 0; ``chain`` names ports of this circuit. Copies
        that overlap with different things are refused by the join, as is
        a chain whose ports do not meet face to face, and a circuit that
        declares a flight is tiled by nothing: its own corridor is its
        tiles."""
        self._composable()
        self._grounded()
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise NBTError(f"circuit {self._name!r} is tiled a whole number "
                           f"of times, 1 or more, not {count!r}")
        step = _cell(step, f"the step circuit {self._name!r} is tiled by")
        if step == (0, 0, 0):
            raise NBTError(f"circuit {self._name!r} is tiled by a step that "
                           f"moves each copy, and (0, 0, 0) moves none")
        links = []
        if chain is not None:
            try:
                links = list(chain.items())
            except AttributeError:
                raise NBTError(f"the chain of circuit {self._name!r} is a "
                               f"mapping of its out ports to the in ports "
                               f"the next copy meets them by, not "
                               f"{type(chain).__name__}") from None
        for out, into in links:
            for label in (out, into):
                if label not in self._ports:
                    raise NBTError(f"the chain names port {label!r}, which "
                                   f"circuit {self._name!r} does not have")
        copies = [_shifted(self, (k * step[0], k * step[1], k * step[2]),
                           name=f"{self._name}[{k}]", suffix=f"[{k}]")
                  for k in range(count)]
        connect = {f"{out}[{k}]": f"{into}[{k + 1}]"
                   for k in range(count - 1) for out, into in links}
        made = copies[0].joined(
            *copies[1:], connect=connect,
            name=f"{self._name} x{count}" if name is None else name)
        return made._copy(provenance=Tiled(self, count, step,
                                           tuple(sorted(links))))

    def relabeled(self, *, ports=None, nets=None,
                  strokes=None) -> "Circuit":
        """This circuit with its ports, nets and strokes renamed, each by
        ``{old: new}``; a net holds cells, so a port's new name changes no
        net, and a flight started from a renamed port is started from it by
        its new name. Refused: an old name the circuit does not have, two
        old names renamed to one, and a new name another port, net or
        stroke keeps (two names may swap)."""
        self._composable()
        port_names = _renames(ports, self._ports, "port", self._name)
        net_names = _renames(nets, {net.name: net for net in self._nets},
                             "net", self._name)
        stroke_names = _renames(strokes, {stroke.name: stroke
                                          for stroke in self._strokes},
                                "stroke", self._name)
        made = Circuit(
            self._parts, name=self._name,
            ports=[port._replace(name=port_names.get(port.name, port.name))
                   for port in self._ports.values()],
            nets=[net._replace(name=net_names.get(net.name, net.name))
                  for net in self._nets],
            volume=dict(self._volume),
            strokes=[stroke._replace(
                         name=stroke_names.get(stroke.name, stroke.name))
                     for stroke in self._strokes],
            flights=[flight._replace(
                         port=port_names.get(flight.port, flight.port))
                     for flight in self._flights],
            grows=dict(self._grows), tiles=self._tiles,
            pens=dict(self._pens), spawners=dict(self._spawners),
            catches=self._catches, quarry=self._quarry,
            summons=self._summons)
        return made._copy(provenance=self._provenance, shell=self._shell)

    def shelled(self, falls=None) -> "Circuit":
        """The bench's form of this circuit, which holds a charge
        (:meth:`~.parts.Part.tnt`): this circuit, unplaced, inside a hollow
        box of obsidian, so that what a charge does stays the case's. The
        box is the bounds of its claim -- its cells, its volume, the cells
        its entities stand or hang in, and its fall cells -- reaching down
        to :data:`SHELL_SHAFT`, 3, cells under its lowest fall cell, or to
        the claim's lowest cell where that is lower, and grown one cell on
        all six sides for the walls: so a charge spent from the lowest fall
        cell falls through 3 cells of air onto an obsidian floor, as the
        bench's runs had it, whatever of the claim stands lower beside it
        -- a fuse's block a cell under the charge's level is within those
        3, not a cell more of fall -- and so does anything the machine
        carries at that level, along the whole of its flight, since the
        floor runs under the whole box and not under the landing alone.
        The air is counted from the lowest fall cell, not under each: a
        fall cell over a block of the circuit's own falls onto that block,
        and the box has no shaft under it. Every cell inside the box that
        the circuit does not claim is kept ``clear``, but one a spawner must
        stand in, which stays the world's.

        ``falls`` are the fall cells, local, by default the circuit's own
        ``("fall", cell)`` needs (:attr:`needs`); a twin whose flight
        spends nothing is given its rule's, so rule and twin stand in one
        box.
        Named ``"<name>, shelled"``. Its flights, ports, nets, strokes, growth,
        pens, spawners, catches, quarry, summons -- held over the box as well,
        so one whose walls or floor a golem could stand on is refused -- and
        volume are kept, and its tiles too, each
        slice of the box's ring -- the walls and the cells kept clear there --
        taken into the unit, a copy or the tail by the slice it stands at along
        the step, which steps along one axis -- every slice past the last copy
        the tail's, the box's end wall among them, so the tiling is one text at
        every count. :attr:`shell` is True, and a schematic of it says so
        (``Shell``). It is what the game runs, never what stands in a world: no
        Builder writes a shelled circuit.

        Refused (``NBTError``): a circuit placed already, one shelled
        already, one that holds no charge, one with no fall cell given or
        declared, ``falls`` that are no cells, and tiles that step along
        more than one axis."""
        if self._frame is not None:
            raise NBTError(f"shell a circuit before placing it: circuit "
                           f"{self._name!r} is placed by {self._frame!r}, "
                           f"and its shelled form is laid unplaced, then "
                           f"placed")
        if self._shell:
            raise NBTError(f"circuit {self._name!r} is shelled already: a "
                           f"shelled circuit stands in one box of obsidian, "
                           f"never two")
        if not any(part.kind == "tnt" for part in self._parts):
            raise NBTError(f"circuit {self._name!r} holds no charge, "
                           f"Part.tnt: a shelled circuit is the bench's form "
                           f"of one that holds a charge, walled so that its "
                           f"blast stays the case's")
        what = f"the fall cells of circuit {self._name!r}"
        if falls is None:
            cells = tuple(cell for kind, cell in self.needs if kind == "fall")
        else:
            if (isinstance(falls, (tuple, list)) and len(falls) == 3
                    and all(isinstance(v, int) and not isinstance(v, bool)
                            for v in falls)):
                raise NBTError(f"{what} are a tuple of cells, and "
                               f"{tuple(falls)!r} is one cell: pass "
                               f"({tuple(falls)!r},)")
            cells = _cell_tuple(falls, what)
        if not cells:
            raise NBTError(f"circuit {self._name!r} has no fall cell: no "
                           f"flight of it spends a charge, so name where one "
                           f"falls from, falls=((a, u, o),), as a twin's "
                           f"bench is given its rule's")
        # A spawner's cell is no cell of its claim, and stands inside the
        # box all the same, laid and kept clear by neither.
        claimed = (set(self._blocks) | set(self._volume)
                   | set(self._occupants) | set(self._spawners))
        (a0, u0, o0), (a1, u1, o1) = _span([*claimed, *cells])
        # SHELL_SHAFT cells of air under the lowest fall cell, the claim's
        # own cells beside it standing within them, then the walls.
        u0 = min(u0, min(cell[1] for cell in cells) - SHELL_SHAFT)
        a0, u0, o0 = a0 - 1, u0 - 1, o0 - 1
        a1, u1, o1 = a1 + 1, u1 + 1, o1 + 1
        walls = []
        clear = {}
        for u in range(u0, u1 + 1):
            for o in range(o0, o1 + 1):
                for a in range(a0, a1 + 1):
                    cell = (a, u, o)
                    if a in (a0, a1) or u in (u0, u1) or o in (o0, o1):
                        walls.append(cell)
                    elif cell not in claimed:
                        clear[cell] = "clear"
        tiles = self._tiles
        if tiles is not None:
            axes = [axis for axis, value in enumerate(tiles.step) if value]
            if len(axes) != 1:
                raise NBTError(f"circuit {self._name!r} tiles by the step "
                               f"{tuple(tiles.step)}, and a shelled "
                               f"circuit's tiles step along one axis, each "
                               f"slice of its box's ring the unit's, a "
                               f"copy's or the tail's")
            (axis,) = axes
            along = tiles.step[axis]
            unit_at = {cell[axis] for cell in tiles.unit}
            copies_at = {at + k * along for at in unit_at
                         for k in range(1, tiles.count)}
            tail_at = {cell[axis] for cell in tiles.tail}
            # The far end of the last copy along the step: every slice of
            # the ring past it -- the tail's, and the box's end wall one
            # past the tail -- moves on with the count, so it is the tail's,
            # and the tiling is one text at every count.
            last = [at + (tiles.count - 1) * along for at in unit_at]
            last = max(last) if along > 0 else min(last)
            unit, tail = list(tiles.unit), list(tiles.tail)
            for cell in [*walls, *clear]:
                if cell[axis] in unit_at:
                    unit.append(cell)
                elif cell[axis] in copies_at:
                    continue
                elif (cell[axis] in tail_at
                      or (cell[axis] - last) * along > 0):
                    tail.append(cell)
            tiles = Tiles(tiles.count, tiles.step, tuple(unit), tuple(tail),
                          tiles.items)
        made = Circuit(
            list(self._parts) + [Part.block(cell, _SHELL_BLOCK)
                                 for cell in walls],
            name=f"{self._name}, shelled",
            ports=self._ports.values(), nets=self._nets,
            volume={**self._volume, **clear}, strokes=self._strokes,
            grows=dict(self._grows), tiles=tiles, flights=self._flights,
            pens=dict(self._pens), spawners=dict(self._spawners),
            catches=self._catches, quarry=self._quarry,
            summons=self._summons)
        return made._copy(provenance=self._provenance, shell=True)

    # -- schematics ----------------------------------------------------------

    def to_schematic(self, data_version: int, *, void: bool = False,
                     within=None) -> Schematic:
        """This circuit as a :class:`~heaton_voxel.schem.Schematic` stamped
        ``data_version``: the box of its cells, its volume and the cells its
        entities stand or hang in -- :meth:`bounds` unplaced, :meth:`box`
        placed -- with each cell's state, each volume cell and each entity's
        cell ``minecraft:air`` (``minecraft:structure_void`` with
        ``void=True``), and every other cell of the box
        ``minecraft:structure_void``, which a paste and the game's structure
        placement leave as the world has it. Cells are set in ``(y, z, x)``
        order, so the palette is the layout's alone and two equal circuits
        give the same file.

        **What it holds.** Each block that keeps a block entity carries its
        contents as the game stores them at ``data_version``
        (:meth:`~heaton_voxel.craft.contents.Contents.nbt`), and each entity
        is its occupant as the game stores it there
        (:meth:`~heaton_voxel.craft.contents.Occupant.nbt`), its position in
        the schematic's own terms -- a frame or a painting hung on the side
        of its cell the frame placing the circuit turns its own to -- in the
        ``(y, z, x)`` order of its cell. Each entity's ``UUID`` is a
        placeholder, ``[1752592248, 1701604705, 1667760128, k]`` -- the
        words ``"hvox"``, ``"elma"`` and ``"ch"`` and ``k``, the entity's
        place among the circuit's in that order counted from 1 -- which a
        paste replaces with a fresh one, distinct within the schematic so
        the paste mints each its own.

        Its ``offset`` is the box's low corner less the floor block under
        local ``(0, 0, 0)`` -- the frame's origin placed, ``(0, 0, 0)``
        unplaced -- so ``Builder.stamp(s, at)`` and ``import_schem(s, at,
        anchor="origin")`` lay what ``self.at(*at)`` places, and a placed
        circuit's schematic stamped at its frame's origin lays the circuit
        where it is placed. Its metadata is the circuit's intent, under
        ``HeatonVoxel``: kind ``circuit``, the layout format, its name, the
        digest of the layout the schematic holds, the schematic's size and
        offset, and the casing, volume, ports and nets -- each net's kind
        where it is no signal net, a port's ``Walked`` where nobody walks
        to it, each casing cell's role, under ``Roles``, where any names
        one, its strokes, under ``Strokes``, where it declares one, its
        flights, under ``Flights``, where it declares one, each flight's
        ``Spends`` where it spends a charge, ``Shell`` where it is
        shelled, each stream's unit and captured cell, under
        ``Streams``, where it holds one, its pens, under ``Pens``,
        where it declares some, its spawners and its catches, under
        ``Spawners`` and ``Catches``, where it declares some, what those
        catches hold and its summons, under ``Quarry`` and ``Summons``,
        where it declares some, and its turf
        cells, under ``Turf``, where
        it holds some -- in the
        schematic's own terms -- a
        schematic cell ``(x, y, z)`` is local ``(offset_x + x, offset_y + y
        - 1, offset_z + z)`` -- which :meth:`from_schematic` reads back
        while the cells and offset are still the ones written.

        ``within``, two corners of a world box, keeps only what of a placed
        circuit stands inside it -- its cells and their block entities, its
        volume, and each entity whose cell is inside -- the schematic's box
        tight to them and no metadata: a paste of one chunk's share.

        Refused, before a cell is set: a DataVersion that is no whole
        number, or one older than 1.18 (the schematic's own refusal);
        ``void`` other than True or False; ``within`` on a circuit not
        placed, or holding nothing of it -- each an ``NBTError``; and
        (:class:`~heaton_voxel.craft.errors.Refused`, naming each) a block
        entity or an entity that cannot be stored at ``data_version``, at a
        DataVersion nothing was read from the game at or holding an item
        that version's game lacks."""
        if isinstance(data_version, bool) or not isinstance(data_version, int):
            raise NBTError(f"a schematic is stamped with a whole DataVersion, "
                           f"not {data_version!r}")
        if not isinstance(void, bool):
            raise NBTError(f"void= is True or False, not {void!r}")
        if self._frame is None:
            if within is not None:
                raise NBTError(f"within= keeps the part of a placed circuit "
                               f"inside a world box, and circuit "
                               f"{self._name!r} is not placed yet")
            origin = (0, 0, 0)

            def lifted(mapping) -> dict:
                return {(a, u + 1, o): value
                        for (a, u, o), value in mapping.items()}

            cells = lifted(self._blocks)
            space = lifted(self._volume)
            held = lifted(self._contents)
            standing = lifted(self._occupants)
        else:
            origin = self._frame.origin
            cells = dict(self._memo["world"])
            space = dict(self._memo["world_volume"])
            held = dict(self._memo["world_contents"])
            standing = dict(self._memo["world_occupants"])
        # Each entity's place among the circuit's, whatever within= keeps.
        places = {cell: k for k, cell in enumerate(sorted(standing, key=_yzx),
                                                   1)}
        if within is not None:
            try:
                corner1, corner2 = within
            except (TypeError, ValueError):
                raise NBTError(f"within= is a world box, two corners ((x0, "
                               f"y0, z0), (x1, y1, z1)), not "
                               f"{within!r}") from None
            low, high = _corners(corner1, corner2, "within=")

            def inside(cell) -> bool:
                return all(bottom <= value <= top
                           for bottom, value, top in zip(low, cell, high))

            cells = {cell: state for cell, state in cells.items()
                     if inside(cell)}
            space = {cell: kind for cell, kind in space.items()
                     if inside(cell)}
            held = {cell: value for cell, value in held.items()
                    if inside(cell)}
            standing = {cell: value for cell, value in standing.items()
                        if inside(cell)}
            if not cells and not space and not standing:
                raise NBTError(f"within={within!r} holds nothing of circuit "
                               f"{self._name!r}")
        (x0, y0, z0), (x1, y1, z1) = _span([*cells, *space, *standing])
        made = Schematic.new(x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1,
                             data_version, fill=STRUCTURE_VOID)

        def there(cell) -> tuple:
            return (cell[0] - x0, cell[1] - y0, cell[2] - z0)

        def named(cell) -> tuple:
            # The cell in the circuit's terms: local unplaced, the world's
            # placed.
            if self._frame is None:
                return (cell[0], cell[1] - 1, cell[2])
            return cell

        # Everything it holds is rendered before a cell is set, so a version
        # that cannot store one refuses the whole schematic, naming each.
        faults = []
        tiles = []
        for cell in sorted(held, key=_yzx):
            try:
                tiles.append((there(cell), held[cell].nbt(data_version)))
            except Refused as refusal:
                faults.append(f"{named(cell)}: {refusal}")
        entities = []
        for cell in sorted(standing, key=_yzx):
            # A cart stands in a block's cell only on a rail, where it is
            # placed as on one.
            try:
                entities.append(standing[cell].nbt(
                    data_version, cell=there(cell),
                    uuid=(*_PLACEHOLDER, places[cell]),
                    on_rail=cell in cells))
            except Refused as refusal:
                faults.append(f"{named(cell)}: {refusal}")
        if faults:
            count = (f"{len(faults)} faults, first: {faults[0]}"
                     if len(faults) > 1 else faults[0])
            raise Refused(f"circuit {self._name!r} cannot be a schematic at "
                          f"DataVersion {data_version}: {count}",
                          faults=faults)
        for cell in sorted([*cells, *space, *standing], key=_yzx):
            state = cells.get(cell)
            if state is None:
                if void:
                    continue
                state = _CLEARED
            made.set_block(*there(cell), state)
        for at, tag in tiles:
            made.set_block_entity(*at, tag)
        made.entities.extend(entities)
        made.offset = (x0 - origin[0], y0 - origin[1], z0 - origin[2])
        if within is None:
            made.metadata = TagCompound({
                _METADATA: self._intent_tag(made.size, made.offset, origin)})
        return made

    def _intent_tag(self, size, offset, origin) -> TagCompound:
        """The ``HeatonVoxel`` compound of this circuit's schematic: its
        casing, volume, ports, nets, strokes and flights in the schematic's
        own terms, the
        world's less ``origin`` and one row (a circuit not placed is in its
        own terms already)."""
        frame = self._frame
        ox, oy, oz = origin

        def put(cell) -> tuple:
            x, y, z = ((cell[0], cell[1] + 1, cell[2]) if frame is None
                       else self._lay(cell))
            return (x - ox, y - oy - 1, z - oz)

        def facing(face: str) -> str:
            return face if frame is None else frame.heading(face)

        ports = []
        for port in self._ports.values():
            entry = TagCompound({"Name": TagString(port.name),
                                 "Pos": TagIntArray(list(put(port.cell))),
                                 "Face": TagString(facing(port.face)),
                                 "Kind": TagString(port.kind)})
            if port.stand is not None:
                entry["Stand"] = TagIntArray(list(put(port.stand)))
            # Said only where nobody walks to it, so a schematic of ports
            # all walked to keeps the bytes it had before ports said it.
            if not port.walked:
                entry["Walked"] = TagByte(0)
            ports.append(entry)
        nets = []
        for net in self._nets:
            entry = TagCompound({
                "Name": TagString(net.name),
                "Sources": _cell_list(sorted(map(put, net.sources))),
                "Sinks": _cell_list(sorted(map(put, net.sinks)))})
            # A signal net's kind is left unsaid, as it was before nets had
            # kinds, so a schematic of signal nets keeps its bytes.
            if net.kind != "signal":
                entry["Kind"] = TagString(net.kind)
            if net.level is not None:
                entry["Level"] = TagInt(net.level)
            nets.append(entry)
        volume = sorted(((put(cell), kind)
                         for cell, kind in self._volume.items()),
                        key=lambda item: _yzx(item[0]))
        tag = TagCompound({
            "Kind": TagString("circuit"),
            "Format": TagInt(self.layout_format),
            "Name": TagString(self._name),
            "Layout": TagString(self.placed_digest()),
            "Size": TagIntArray(list(size)),
            "Offset": TagIntArray(list(offset)),
            "Casing": _cell_list(sorted(map(put, self._casing), key=_yzx))})
        # Roles are said only where a cell names one, so the schematic of a
        # circuit naming none keeps the bytes it had before roles were.
        if self._roles:
            tag["Roles"] = _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Role": TagString(role)})
                for cell, role in sorted(((put(cell), role)
                                          for cell, role in self._roles),
                                         key=lambda item: _yzx(item[0])))
        tag.update({
            "Volume": _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Kind": TagString(kind)})
                for cell, kind in volume),
            "Ports": _compounds(ports),
            "Nets": _compounds(nets),
        })
        # Strokes are said only where the circuit declares one, so the
        # schematic of a circuit declaring none keeps the bytes it had
        # before strokes were.
        if self._strokes:
            tag["Strokes"] = _compounds(
                TagCompound({
                    "Name": TagString(stroke.name),
                    "Piston": TagIntArray(list(put(stroke.piston))),
                    "Moves": _cell_list(sorted(map(put, stroke.moves))),
                    "Returns": TagByte(1 if stroke.returns else 0)})
                for stroke in self._strokes)
        # Flights likewise: said only where the circuit declares one, so a
        # flying machine sent through a file keeps them -- and with them
        # destructive and the motion check -- and every other schematic
        # keeps its bytes. A step is a direction, laid with no origin.
        if self._flights:
            zero = put((0, 0, 0))
            flights = []
            for flight in self._flights:
                entry = TagCompound({
                    "Name": TagString(flight.name),
                    "Port": TagString(flight.port),
                    "Cycle": _compounds(
                        TagCompound({"Piston": TagIntArray(list(put(cell))),
                                     "Travel": TagString(travel)})
                        for cell, travel in flight.cycle),
                    "Step": TagIntArray([a - b for a, b in
                                         zip(put(flight.step), zero)]),
                    "Cycles": TagInt(flight.cycles),
                    "Carries": _cell_list(sorted(map(put, flight.carries)))})
                if flight.after is not None:
                    entry["After"] = TagString(flight.after)
                # Said only where a flight spends a charge, so a flying
                # machine that spends none keeps its bytes.
                if flight.spends:
                    entry["Spends"] = _cell_list(sorted(map(put,
                                                            flight.spends)))
                flights.append(entry)
            tag["Flights"] = _compounds(flights)
        # Said only where it is shelled, so every other schematic keeps its
        # bytes.
        if self._shell:
            tag["Shell"] = TagByte(1)
        # Each stream's capture, said only where the circuit holds one, so
        # every other schematic keeps its bytes: a level alone does not say
        # which capture made a cell's water, and a schematic read back
        # without it refuses the flow.
        streams = sorted(((put(part.at), part.intent)
                          for part in self._parts if part.kind == "stream"),
                         key=lambda item: _yzx(item[0]))
        if streams:
            tag["Streams"] = _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Unit": TagString(said["unit"]),
                             "Cell": TagIntArray(list(said["cell"]))})
                for cell, said in streams)
        # Its turf cells, said only where it holds some, so every other
        # schematic keeps its bytes: a turf is a grass block to its cells,
        # and only this says the circuit knows it as turf.
        turf = sorted((put(part.at) for part in self._parts
                       if part.kind == "turf"), key=_yzx)
        if turf:
            tag["Turf"] = _cell_list(turf)
        # Its pens, said only where it declares some, so every other
        # schematic keeps its bytes.
        if self._pens:
            tag["Pens"] = _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Kind": TagString(kind)})
                for cell, kind in sorted(((put(cell), kind) for cell, kind
                                          in self._pens.items()),
                                         key=lambda item: _yzx(item[0])))
        # Its spawners and its catches likewise.
        if self._spawners:
            tag["Spawners"] = _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Kinds": TagList(map(TagString, kinds),
                                              TAG_STRING)})
                for cell, kinds in sorted(((put(cell), kinds) for cell, kinds
                                           in self._spawners.items()),
                                          key=lambda item: _yzx(item[0])))
        if self._catches:
            tag["Catches"] = _cell_list(sorted(map(put, self._catches),
                                               key=_yzx))
        # What they hold, and where its golems are summoned, likewise.
        if self._quarry:
            tag["Quarry"] = TagList(map(TagString, self._quarry), TAG_STRING)
        if self._summons:
            tag["Summons"] = _cell_list(sorted(map(put, self._summons),
                                               key=_yzx))
        return tag

    @classmethod
    def from_schematic(cls, schematic, *, name: str | None = None,
                       intent: bool = True) -> "Circuit":
        """The circuit a :class:`~heaton_voxel.schem.Schematic` holds,
        unplaced, in the schematic's own frame: a schematic cell ``(x, y,
        z)`` is local ``(offset_x + x, offset_y + y - 1, offset_z + z)``, so
        its origin is the floor block under local ``(0, 0, 0)``. Every cell
        that is no structure void is read: an air as a volume cell kept
        ``"clear"`` -- but where an entity stands or hangs, which is that
        entity's cell -- any other state as the part it is (a state no
        constructor names kept as found, a bed of a color no part lays among
        them; a red bed somebody sleeps in read empty), and the circuit
        settled over them.

        **What it holds** is read as the game reads it, at the schematic's
        DataVersion: each block entity, under a block that keeps one of its
        type, by :meth:`~heaton_voxel.craft.contents.Contents.read`, the
        block over it read as the part that writes it holding that; and
        each entity by :meth:`~heaton_voxel.craft.contents.Occupant.read`,
        as the entity part it is, anchored in the cell it is read to stand
        or hang in -- a frame's or a painting's ``block_pos``, otherwise the
        floor of its ``Pos``.

        With ``intent`` (the default), a schematic :meth:`to_schematic` wrote
        gives its intent back -- name, casing and each casing cell's role,
        volume kinds, ports, nets, strokes, flights, pens, spawners,
        catches, quarry, summons, its turf -- a
        grass block read as :meth:`Part.turf` only where ``Turf`` names its
        cell, and as a plain block elsewhere -- and each stream's
        capture, its flowing water read as :meth:`Part.stream` only where
        that names it and kept as found elsewhere, since a level alone does
        not say which capture made it -- once its cells,
        size and
        offset are checked to be the ones written: a schematic turned or edited
        since keeps metadata that no longer says it, and is refused naming both
        layouts. (A schematic symmetric under a turn about its own origin keeps
        its digest and its offset, and then its ports' faces are the ones
        before the turn.) ``intent=False`` reads the cells alone, as it does a
        schematic another tool wrote or a structure file, which carries no
        metadata. ``name`` names the circuit, over the metadata's. Made by
        :class:`Found`: ``"a schematic"``, or ``"a structure file"``, and what
        of the intent came with it.

        Refused (:class:`~heaton_voxel.craft.errors.Refused`, every fault
        named by its cell in the schematic -- an entity whose position falls
        in none by its entry in the schematic's list -- the cells' in ``(y,
        z, x)`` order, then the entities' in the schematic's): a block
        entity under a block that keeps none of its type; a block that
        keeps one standing with none stored, which the game makes it the
        first time something asks the level for it or changes its state (a
        moving piston, never), or holding one no part writes as it stands
        -- a block no part writes, a value read raw, a double chest, a
        hopper counting down; an entity that names no type, one no part
        puts in a circuit -- naming the part and the phase that bring one
        where a later phase does, as for a villager or a painting -- one
        read raw, or one no part writes as it stands; a frame stored in one
        cell whose ``block_pos`` the game takes to hang it in another; two
        entities in one cell; a block entity held at a DataVersion no block
        entity was read from the game at, or an entity at one no entity was read at in its
        test server, each named; a dust that stands other than the wire
        rule derives over the schematic's cells; a stream its intent names
        at a cell holding no flowing water, or one the captured table does
        not give or gives at another level; a turf its intent names at a cell
        holding no plain grass block; flowing lava, which runs (a
        lava source is read as :meth:`Part.lava`); and with ``intent``,
        metadata whose layout, format, size or offset is not the
        schematic's, or that is malformed or says something its cells do
        not hold -- a name, a volume kind, a port, a net or a stroke no
        circuit of those cells takes among it -- or a flight -- a role that
        is none of
        :data:`~.casing.ROLES` or names no casing cell, or one its cell's
        block cannot play. A block the game lacks is an
        :class:`~heaton_voxel.craft.errors.IllegalBlock`; a ``name`` that
        names no circuit an ``NBTError``, as is what the constructor
        refuses of the cells and entities read, an entity hanging on
        nothing of the schematic or standing in a block's cell among it,
        but a minecart on a rail part. What its tracks and stalls claim
        (the cell over every rail a cart runs on, and over each villager)
        is kept clear as ``access`` -- read by its cells alone, each such
        cell the schematic holds as air, so one written as a structure
        void is refused, saying so; with ``intent``, as its metadata
        says; anything but a Schematic, a ``TypeError``."""
        if not isinstance(schematic, Schematic):
            raise TypeError(f"Circuit.from_schematic reads a "
                            f"heaton_voxel.schem.Schematic, not {schematic!r}")
        if not isinstance(intent, bool):
            raise NBTError(f"intent= is True or False, not {intent!r}")
        if name is not None:
            _named(name)
        source = ("a structure file" if schematic.source_format == "structure"
                  else "a schematic")
        ox, oy, oz = schematic.offset
        width, height, length = schematic.size
        version = schematic.data_version
        stored = f"in the schematic, at DataVersion {version}"

        def local(cell) -> tuple:
            return (ox + cell[0], oy + cell[1] - 1, oz + cell[2])

        # An entity whose position falls in no cell is named by its entry
        # in the schematic's list.
        standing, entity_faults = _read_entities(
            (tag, version, stored,
             _spot(tag) or f"entry {index} of the schematic's entity list")
            for index, tag in enumerate(schematic.entities, 1))
        meta = _intent_of(schematic) if intent else None
        found, plain, kept, clear, faults = _read_cells(
            schematic, tuple, local, lambda state: state,
            lambda at: (version, stored), _NOT_ITS_TYPE, voids=False,
            standing=standing)
        _refuse_read(faults + entity_faults, source)
        # Every flow is read as found here; the streams its intent names
        # are read as Part.stream only once its metadata is held to its
        # cells below, since a schematic turned or edited after it was
        # written is that, whatever its streams then name. The layout text
        # is blocks alone, so a flow found and a stream read the same.
        states = dict(plain)
        parts = _unstuck(
            [_read_part(cell, state) for cell, state in plain.items()]
            + kept
            + [_entity_part(local(cell), standing[cell])
               for cell in sorted(standing, key=_yzx)])
        taken: tuple = ()
        # What its tracks and stalls claim, of the cells it holds as air,
        # is kept clear as access.
        claims = _claims_read(parts, clear)
        if meta is None:
            for cell in _claimed(parts):
                x, y, z = (cell[0] - ox, cell[1] - oy + 1, cell[2] - oz)
                if (cell not in claims and 0 <= x < width
                        and 0 <= y < height and 0 <= z < length
                        and schematic.get_block(x, y, z).name
                        == STRUCTURE_VOID):
                    raise NBTError(
                        f"{source} holds {cell}, which its tracks and stalls "
                        f"claim as {_CLAIMED} -- the cell over a rail a cart "
                        f"runs on, or over a villager -- as {STRUCTURE_VOID}, "
                        f"which a circuit read by its cells alone does not "
                        f"keep clear: read it with intent=True, whose "
                        f"metadata keeps it, or write it with void=False")
            made = Circuit(parts, name=source if name is None else name,
                           volume=claims)
        else:
            told = _told(meta)
            # Its claims as its parts make them, not as its air does: a
            # schematic written with void=True holds them as voids, and
            # the metadata's volume, laid over it below, keeps them.
            bare = Circuit(parts, name=source, volume={
                cell: _CLAIMED for cell in _claimed(parts)
                if cell not in found} or None)
            said = [f"layout {told['layout']}"]
            held = [f"layout {bare.layout_digest()}"]
            if told["format"] != bare.layout_format:
                said.append(f"format {told['format']}")
                held.append(f"format {bare.layout_format}")
            for word, given, there in (("size", told["size"], schematic.size),
                                       ("offset", told["offset"],
                                        schematic.offset)):
                if tuple(given) != tuple(there):
                    said.append(f"{word} {given}")
                    held.append(f"{word} {tuple(there)}")
            if len(said) > 1 or told["layout"] != bare.layout_digest():
                fault = (f"the schematic's {_METADATA} metadata names "
                         f"{', '.join(said)} and its cells are "
                         f"{', '.join(held)}: it was turned or edited after "
                         f"it was written; {_CELLS_ALONE}")
                raise Refused(fault, faults=[fault])
            # The streams its intent names, the one way flowing water is
            # read as a part; any other flow is kept as found, as it always
            # was, which the writer refuses.
            streams = told["streams"]
            streamed = {}
            for cell in sorted(streams, key=_yzx):
                if cell not in states:
                    _refuse_intent(f"names a stream at {cell}, which holds no "
                                   f"flowing water of the schematic")
                streamed[cell] = _streamed(cell, states[cell], streams)
            parts = [streamed.get(part.at, part) for part in parts]
            # The turf its intent names, the one way a grass block is read
            # as turf; any other is a plain block, as it always was.
            turfed = set(told["turf"])
            for cell in sorted(turfed, key=_yzx):
                if not any(part.kind == "block" and part.at == cell
                           and part.cells[cell] == _TURF_STATE
                           for part in parts):
                    _refuse_intent(f"names turf at {cell}, which holds no "
                                   f"plain {_TURF_STATE} of the schematic")
            parts = [Part.turf(part.at) if part.at in turfed else part
                     for part in parts]
            plain = {part.at: part for part in parts if part.kind == "block"}
            casing = set()
            for cell in told["casing"]:
                if cell not in plain:
                    _refuse_intent(f"marks {cell} casing, which holds no "
                                   f"plain block of the schematic")
                casing.add(cell)
            parts = [Part.block(part.at, part.intent["block"],
                                casing=told["roles"].get(part.at, True))
                     if part.at in casing else part for part in parts]
            for cell in told["volume"]:
                x, y, z = (cell[0] - ox, cell[1] - oy + 1, cell[2] - oz)
                if (cell in found or not (0 <= x < width and 0 <= y < height
                                          and 0 <= z < length)):
                    _refuse_intent(f"keeps {cell} clear, which is no cell of "
                                   f"the schematic's air or voids")
            for cell in clear:
                if cell not in told["volume"]:
                    _refuse_intent(f"leaves out {cell}, which the schematic "
                                   f"holds as air")
            # The cells made a circuit above and the caller's name is one,
            # so what this refuses is the metadata's: its name, a volume
            # kind, a port, a net, a stroke or a flight.
            try:
                made = Circuit(parts,
                               name=told["name"] if name is None else name,
                               ports=told["ports"], nets=told["nets"],
                               volume=told["volume"],
                               strokes=told["strokes"],
                               flights=told["flights"],
                               pens=told["pens"] or None,
                               spawners=told["spawners"] or None,
                               catches=told["catches"],
                               quarry=told["quarry"],
                               summons=told["summons"])
            except Refused:
                raise
            except NBTError as error:
                _refuse_intent(f"makes no circuit of its cells: {error}")
            if told["shell"]:
                # A Shell byte is held to the cells: a charge inside six
                # faces of obsidian, as shelled() lays them.
                if not any(part.kind == "tnt" for part in made.parts):
                    _refuse_intent("says the circuit is shelled, and it holds "
                                   "no charge, Part.tnt")
                (a0, u0, o0), (a1, u1, o1) = made.bounds()
                blocks = made.blocks
                for u in range(u0, u1 + 1):
                    for o in range(o0, o1 + 1):
                        for a in range(a0, a1 + 1):
                            if (a in (a0, a1) or u in (u0, u1)
                                    or o in (o0, o1)) and str(
                                        blocks.get((a, u, o))) != _SHELL_BLOCK:
                                _refuse_intent(
                                    f"says the circuit is shelled, and "
                                    f"{(a, u, o)} on a face of its box holds "
                                    f"no {_SHELL_BLOCK}")
                made = made._copy(shell=True)
            taken = tuple(word for word, came in (
                ("name", name is None), ("casing", told["casing"]),
                ("roles", told["roles"]), ("volume", told["volume"]),
                ("ports", told["ports"]), ("nets", told["nets"]),
                ("strokes", told["strokes"]),
                ("flights", told["flights"]),
                ("shell", told["shell"]), ("pens", told["pens"]),
                ("spawners", told["spawners"]),
                ("catches", told["catches"]),
                ("quarry", told["quarry"]), ("summons", told["summons"]),
                ("turf", told["turf"])) if came)
        _replay(made, found,
                lambda cell: (cell[0] - ox, cell[1] - oy + 1, cell[2] - oz),
                lambda state: state, source)
        return made._copy(provenance=Found(source, taken))

    @classmethod
    def read(cls, save, corner1, corner2, *, frame=None,
             name: str | None = None,
             dimension: str | None = None) -> "Circuit":
        """The machine standing in the world box ``corner1``..``corner2``
        (inclusive, any order) as a circuit: every cell that is not air,
        as the part it is, settled over the box alone -- placed by
        ``frame``, by default ``Frame((x0, y0 - 1, z0))`` so local ``(0, 0,
        0)`` is the box's low corner. Its :meth:`world_cells` are the rule
        of what stands, and :meth:`unplaced` that rule in ``frame``'s own
        terms; named ``name``, by default ``"read at (x0, y0, z0)"``, and
        made by :class:`Found`. Nothing is written.

        **The replay.** Every dust must stand as the wire rule derives it
        over the box: a box cutting through a machine, a cell beside a dust
        moved, or dust written with no block update leaves a dust whose
        sides the rule does not give it, and the read is refused naming
        each. Its power is play and is not compared, nor are the shapes a
        block update derives, which ``finish()`` joins to what stands beside
        the box.

        Every state is read as the game loads it, every property its block
        has filled at its default where a chunk older than 26.3 leaves one
        unsaid, before ``frame`` turns it.

        **What it holds** is read as the game reads it: each block entity
        at the DataVersion of the chunk that stores it, by
        :meth:`~heaton_voxel.craft.contents.Contents.read`, the block over
        it read as the part that writes it holding that; and each entity
        whose position falls in the box at the DataVersion of the entity
        chunk that stores it, by
        :meth:`~heaton_voxel.craft.contents.Occupant.read`, as the entity
        part it is, at the cell it is read to stand or hang in -- a frame's
        ``block_pos``, otherwise the floor of its ``Pos`` -- a frame hung on
        the side of its cell ``frame`` heads to the world's. A box over
        chunks of two versions reads each block entity at its own, never at
        the newest of them, which is the version the lower tier's export
        stamps over the whole box. An entity is found by the cell its
        ``Pos`` falls in, as that export finds one, so a frame stored with
        its ``Pos`` outside the box and its ``block_pos`` inside it is not
        found: no writer here and no save of the game's makes one.

        Refused (:class:`~heaton_voxel.craft.errors.Refused`, every fault
        named by its world cell: the cells' in ``(y, z, x)`` order, then the
        entities' in their chunks' order): a block entity under a block
        that keeps none of its type, which the game drops when it loads the
        chunk; a block that keeps one standing with none stored, which the
        game makes it the first time something asks the level for it or
        changes its state (a moving piston, never), or holding one no part
        writes as it stands -- a block no part writes, a value read raw, a
        double chest, a hopper counting down; an entity that names no type,
        one no part puts in a circuit -- naming the part and the phase that
        bring one where a later phase does, as for a villager or a painting
        -- one read raw, or one no part writes as it stands; a frame stored
        in one cell whose ``block_pos`` the game takes to hang it in
        another, where it moves it as it loads it; two entities in one
        cell; a block entity stored in a chunk at a DataVersion no block
        entity was read from the game at, or an entity in an entity chunk
        at one no entity was read at in its test server, or recording none,
        each named; a structure void standing in the world; flowing water,
        since a level alone does not say which capture the game settled it
        in, so a circuit holding a stream is read off no world (a bubble
        column is read as :meth:`Part.bubbles`); flowing lava, which runs
        (a lava source is read as :meth:`Part.lava`); a bed of a color no
        part lays (a red one is read as :meth:`Part.bed`, empty whoever
        sleeps in it, since that is play); and a dust the replay finds. A
        box reaching a chunk not generated or not readable is the lower
        tier's ``NBTError``; one reaching entity storage that
        exists and cannot be read -- bytes that do not decode, or
        ``Entities`` that is no list of entities' compounds -- or that holds
        an entity whose ``Pos`` is not three finite numbers, so that where
        it stands cannot be said, an ``NBTError`` naming its chunk, never a
        box with no entities in it, since the box's may be stored there
        (the game loads a ``Pos`` it cannot read at the world's origin, and
        throws on one that is not finite: ``Entity.load``, javap, 26.3); and one the game has not
        finished generating an ``NBTError`` too, as is what the constructor
        refuses of the cells and entities read -- an entity hanging on
        nothing of the box, or standing in a block's cell but a minecart on
        a rail part, or a bed or a portal's frame the box cuts through; a
        box stopping short of a cell its tracks and stalls claim, the cell
        over a rail a cart runs on or over a villager, which a read keeps
        clear as ``access`` where it is read empty; a block the game
        lacks, a renamed one included, an
        :class:`~heaton_voxel.craft.errors.IllegalBlock`."""
        low, high = _corners(corner1, corner2, "the box read")
        if frame is None:
            frame = Frame((low[0], low[1] - 1, low[2]))
        elif not isinstance(frame, Frame):
            raise NBTError(f"a circuit is read in a craft.geometry.Frame, not "
                           f"{frame!r}")
        schematic = Schematic.from_save(save, low, high, dimension=dimension)
        dim = save.dimension(dimension)
        chunks = [(chunk_x, chunk_z)
                  for chunk_x in range(low[0] >> 4, (high[0] >> 4) + 1)
                  for chunk_z in range(low[2] >> 4, (high[2] >> 4) + 1)]
        versions: dict = {}
        for chunk in chunks:
            accessor = dim.blocks(*chunk)
            if accessor is not None and not accessor.finished:
                raise NBTError(f"chunk {chunk} in the box {low}..{high} is "
                               f"one the game has not finished generating, "
                               f"whose blocks are no machine")
            if accessor is not None:
                versions[chunk] = accessor.data_version
        box = f"the world box {low}..{high}"

        def inside(cell) -> bool:
            return all(bottom <= value <= top
                       for bottom, value, top in zip(low, cell, high))

        # Each entity in the box, read at its own entity chunk's DataVersion
        # -- the lower tier's export stamps one over a whole box -- found
        # as that export finds one: by the floor of its Pos. Storage that
        # exists and makes no sense is unreadable, never empty, since the
        # box's entities may be in it.
        entries = []
        for chunk in chunks:
            storage = dim.entity_chunk(*chunk)
            if storage is None:
                continue
            if storage.data is None:
                raise NBTError(f"entity storage for chunk {chunk} cannot be "
                               f"read ({storage.parse_error}); entities may "
                               f"be standing there")
            listed = storage.data.get("Entities")
            if listed is None:
                listed = ()
            elif not isinstance(listed, list):
                raise NBTError(f"entity storage for chunk {chunk} cannot be "
                               f"read (its Entities is a "
                               f"{type(listed).__name__}, not a list); "
                               f"entities may be standing there")
            stamp = storage.data.get("DataVersion")
            version = int(stamp) if isinstance(stamp, int) else None
            stored = (f"in the entity chunk {chunk}, at DataVersion {version}"
                      if version is not None else
                      f"in the entity chunk {chunk}, which records no "
                      f"DataVersion")
            for tag in listed:
                if not isinstance(tag, TagCompound):
                    raise NBTError(f"entity storage for chunk {chunk} cannot "
                                   f"be read (its Entities holds a "
                                   f"{type(tag).__name__}, not an entity's "
                                   f"compound); entities may be standing "
                                   f"there")
                spot = _spot(tag)
                if spot is None:
                    kind = _stored_kind(tag)
                    what = ("an entity naming no type" if kind is None
                            else noun(kind))
                    raise NBTError(f"entity storage for chunk {chunk} holds "
                                   f"{what} whose Pos is not three finite "
                                   f"numbers ({tag.get('Pos')!r}), so where "
                                   f"it stands cannot be read; it may be "
                                   f"standing in the box")
                if inside(spot):
                    entries.append((tag, version, stored, spot))
            storage.release()
        standing, entity_faults = _read_entities(entries)

        def at(cell) -> tuple:
            return (low[0] + cell[0], low[1] + cell[1], low[2] + cell[2])

        def local(cell) -> tuple:
            x, y, z = at(cell)
            return frame.local(x, y - 1, z)

        def stored_in(world) -> tuple:
            chunk = (world[0] >> 4, world[2] >> 4)
            version = versions[chunk]
            return version, f"in chunk {chunk}, at DataVersion {version}"

        found, plain, kept, empty, faults = _read_cells(
            schematic, at, local, frame.unstate, stored_in, _DROPPED,
            voids=True, standing=standing, flows=())
        _refuse_read(faults + entity_faults, box)
        hung = []
        for (x, y, z), occupant in sorted(standing.items(),
                                          key=lambda item: _yzx(item[0])):
            if occupant.on is not None:
                occupant = occupant.with_on(_unheaded(frame, occupant.on))
            hung.append(_entity_part(frame.local(x, y - 1, z), occupant))
        parts = _unstuck(
            [_read_part(cell, state) for cell, state in plain.items()] + kept
            + hung)
        # A read keeps nothing clear but what its tracks and stalls claim,
        # each such cell read empty in the box.
        claims = {cell: kind for cell, kind
                  in _claims_read(parts, empty).items() if kind == _CLAIMED}
        for cell in _claimed(parts):
            x, y, z = frame.cell(*cell)
            world = (x, y + 1, z)
            if cell not in claims and not all(
                    low[i] <= world[i] <= high[i] for i in range(3)):
                raise NBTError(
                    f"the box read, {low} to {high}, stops short of {world}, "
                    f"which the machine's tracks and stalls claim as "
                    f"{_CLAIMED} -- the cell over a rail a cart runs on, or "
                    f"over a villager: read a box reaching it, a row taller "
                    f"where the box stops at a rail or a villager's feet")
        made = Circuit(parts, name=(f"read at {low}" if name is None
                                    else name), volume=claims or None)

        def where(cell) -> tuple:
            x, y, z = frame.cell(*cell)
            return (x, y + 1, z)

        _replay(made, found, where, frame.state, box)
        return made._copy(frame=frame, provenance=Found(box))

    # -- digests -------------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def _sections(self, *, placed: bool) -> dict:
        """The two sections a layout text holds past its cells, as
        :func:`~.layout.layout_text` takes them: ``block_entities``, each
        block entity's cell and its tail -- its type, a space and the
        canonical text of its contents -- and ``entities``, each entity's
        cell and its tail -- its type, the side of its cell a frame hangs on
        (``-`` for a cart) and the canonical text of the occupant. In the
        rule's own cells and terms, or with ``placed`` in the world's, an
        item frame's side turned by the frame placing the circuit."""
        if placed:
            contents = self._memo["world_contents"]
            occupants = self._memo["world_occupants"]
        else:
            contents = tuple(self._contents.items())
            occupants = tuple(self._occupants.items())
        return {"block_entities": {cell: f"{held.kind} {held.canonical()}"
                                   for cell, held in contents},
                "entities": [(cell, f"{held.kind} {held.on or '-'} "
                                    f"{held.canonical()}")
                             for cell, held in occupants]}

    def layout_text(self) -> str:
        """The layout text of the rule's own cells (:mod:`.layout`), with
        what its block entities hold and the entities that stand in it in
        its own terms: the same placed or unplaced. With neither, format
        1's text."""
        return self._memoized("layout_text", lambda: layout_text(
            self._blocks, **self._sections(placed=False)))

    def layout_digest(self) -> str:
        """The sha256 of :meth:`layout_text`, in hex: what a verdict is
        pinned to, the turn and hand it ran at beside it."""
        return self._memoized("layout_digest", lambda: layout_digest(
            self._blocks, **self._sections(placed=False)))

    def placed_text(self) -> str:
        """The layout text of the layout as placed, every cell where the
        frame puts it and every state as it turns it, every block entity
        at its world cell and every entity at its world cell, an item frame
        hung on the side the frame turns its own to; unplaced,
        :meth:`layout_text`."""
        if self._frame is None:
            return self.layout_text()
        return self._memoized("placed_text", lambda: layout_text(
            dict(self._memo["world"]), **self._sections(placed=True)))

    def placed_digest(self) -> str:
        """The sha256 of :meth:`placed_text`, in hex: the same for any two
        placed circuits that put the same blocks, block entities and
        entities in the same places relative to one another, whatever rule
        and frame made them."""
        if self._frame is None:
            return self.layout_digest()
        return self._memoized("placed_digest", lambda: layout_digest(
            dict(self._memo["world"]), **self._sections(placed=True)))

    def class_text(self) -> str:
        """:meth:`layout_text` with its header ``heaton-voxel circuit
        class`` and the layout's format -- 1, or 2 with a block entity or
        an entity -- and each casing cell's state said as ``~`` and its
        :func:`casing_class`; what the block entities hold and the entities
        are said as the layout says them, since nothing yet puts an item
        in a class."""
        casing = self._casing

        def said(cell, state) -> str:
            if cell in casing:
                return "~" + casing_class(state)
            return state_text(state)

        return self._memoized("class_text", lambda: layout_text(
            self._blocks, header=f"{_CLASS_WORDS} {self.layout_format}",
            text=said, **self._sections(placed=False)))

    def class_digest(self) -> str:
        """The sha256 of :meth:`class_text`, in hex: unmoved by a casing
        swapped for another of its class."""
        return self._memoized("class_digest", lambda: hashlib.sha256(
            self.class_text().encode("utf-8")).hexdigest())

    def placed_class_text(self) -> str:
        """:meth:`class_text` of the layout as placed: every cell where the
        frame puts it, each casing cell's state said as ``~`` and the
        :func:`casing_class` of the state as the frame turns it, every
        other state as it turns it, and what the block entities hold and
        the entities as :meth:`placed_text` says them; unplaced,
        :meth:`class_text`. A casing state's class can follow its turn --
        a stair's sturdy faces follow its facing -- so this is the text of
        what stands in the game, casing said as its class."""
        if self._frame is None:
            return self.class_text()

        def make() -> str:
            casing = {self._lay(cell) for cell in self._casing}

            def said(cell, state) -> str:
                if cell in casing:
                    return "~" + casing_class(state)
                return state_text(state)

            return layout_text(
                dict(self._memo["world"]),
                header=f"{_CLASS_WORDS} {self.layout_format}", text=said,
                **self._sections(placed=True))

        return self._memoized("placed_class_text", make)

    def placed_class_digest(self) -> str:
        """The sha256 of :meth:`placed_class_text`, in hex: to
        :meth:`class_digest` what :meth:`placed_digest` is to
        :meth:`layout_digest`. Unplaced, :meth:`class_digest`."""
        if self._frame is None:
            return self.class_digest()
        return self._memoized("placed_class_digest", lambda: hashlib.sha256(
            self.placed_class_text().encode("utf-8")).hexdigest())

    def _tiling_lines(self, *, placed: bool) -> list:
        """The lines of the tiling text after its header: the step, then
        ``head``, ``unit`` and ``tail`` each followed by a line a thing
        each of its cells holds (:func:`_tile_entries`), a stack of the
        tiles' items said as its class in the unit alone, in ``(y, z, x)``
        order and then by the line's text, every cell less the low corner of
        the head, the unit and the tail less ``(count - 1)`` steps -- the
        same at every count, and wherever the circuit is moved. ``placed``
        lays every cell, the step and each state by the frame and turns a
        frame's side by its heading."""
        tiles = self._tiles
        owners = self._memoized("owners", lambda: {
            spot: part for part in self._parts for spot in part.cells})
        hung = {part.at: part for part in self._parts
                if part.occupant is not None}
        count, step = tiles.count, tiles.step
        back = tuple(-(count - 1) * value for value in step)
        copies = {_plus(cell, (k * step[0], k * step[1], k * step[2]))
                  for cell in tiles.unit for k in range(count)}
        held = set(owners) | set(hung) | set(self._volume)
        head = sorted(held - copies - set(tiles.tail))
        sections = (("head", [(cell, cell) for cell in head]),
                    ("unit", [(cell, cell) for cell in tiles.unit]),
                    ("tail", [(cell, _plus(cell, back))
                              for cell in tiles.tail]))
        if placed:
            frame = self._frame
            lay = self._lay
            origin = lay((0, 0, 0))
            shown = tuple(a - b for a, b in zip(lay(step), origin))

            def turn(state):
                return frame.state(state).canonical()

            heading = frame.heading
        else:
            def lay(cell):
                return cell

            shown, turn, heading = step, None, None
        laid = [(word, [(lay(at), cell) for cell, at in cells])
                for word, cells in sections]
        corner = tuple(min(spot[axis] for _, cells in laid
                           for spot, _ in cells) for axis in range(3))
        # Only the unit says a stack of the class as its class: what the
        # head and the tail hold is the same in every tiling of a rule, so
        # it is said as itself, and a head or a tail holding another item
        # of the class is another tiling.
        items = {"head": (), "unit": tiles.items, "tail": ()}
        lines = [f"step {shown[0]} {shown[1]} {shown[2]}"]
        for word, cells in laid:
            lines.append(word)
            rows = []
            for spot, cell in cells:
                x, y, z = (a - b for a, b in zip(spot, corner))
                for entry in _tile_entries(cell, owners, hung, self._volume,
                                           self._grows, items[word],
                                           state=turn, heading=heading):
                    rows.append(((y, z, x), entry))
            rows.sort()
            lines += [f"{x} {y} {z} {entry}" for (y, z, x), entry in rows]
        return lines

    def tiling_text(self) -> str | None:
        """The tiling its tiles declare, in the rule's own cells: the line
        ``heaton-voxel circuit tiling 1``, the line ``step a u o``, then
        ``head``, ``unit`` and ``tail``, each followed by one line a thing
        each of its cells holds -- ``x y z part <kind> <state as given>``
        and what its block entity holds, ``x y z entity <kind> <type>
        <side> <held>``, ``x y z volume <kind>``, ``x y z grows <ids>``,
        a stack of an item of the tiles' ``items`` said as ``~`` and its
        stack size in the unit and as itself in the head and the tail --
        in ``(y, z, x)`` order and then by the line's text, every cell
        less the low corner of the head, the unit and the tail less
        ``(count - 1)`` steps, so the text is one at every count and
        wherever the circuit is moved. UTF-8, every line ending in a
        newline. None for a circuit that declares no tiles."""
        if self._tiles is None:
            return None
        return self._memoized("tiling_text", lambda: "\n".join(
            [_TILING_HEADER] + self._tiling_lines(placed=False)) + "\n")

    def tiling_digest(self) -> str | None:
        """The sha256 of :meth:`tiling_text`, in hex: what a tiled verdict
        is pinned to, the same at every count. None for a circuit that
        declares no tiles."""
        if self._tiles is None:
            return None
        return self._memoized("tiling_digest", lambda: hashlib.sha256(
            self.tiling_text().encode("utf-8")).hexdigest())

    def placed_tiling_text(self) -> str | None:
        """:meth:`tiling_text` of the tiling as placed: every cell and the
        step where the frame lays them, every state as it turns it and a
        frame's side by its heading; unplaced, :meth:`tiling_text`. None
        for a circuit that declares no tiles."""
        if self._tiles is None:
            return None
        if self._frame is None:
            return self.tiling_text()
        return self._memoized("placed_tiling_text", lambda: "\n".join(
            [_TILING_HEADER] + self._tiling_lines(placed=True)) + "\n")

    def placed_tiling_digest(self) -> str | None:
        """The sha256 of :meth:`placed_tiling_text`, in hex: to
        :meth:`tiling_digest` what :meth:`placed_digest` is to
        :meth:`layout_digest`. None for a circuit that declares no
        tiles."""
        if self._tiles is None:
            return None
        if self._frame is None:
            return self.tiling_digest()
        return self._memoized("placed_tiling_digest", lambda: hashlib.sha256(
            self.placed_tiling_text().encode("utf-8")).hexdigest())

    # -- words ---------------------------------------------------------------

    def _owner(self, cell) -> Part:
        owners = self._memoized("owners", lambda: {
            spot: part for part in self._parts for spot in part.cells})
        return owners[cell]

    def _said(self, cell) -> str:
        """A cell said as the part in it: ``lever at (0, 0, 0)``, a
        furnace by the block it is, ``smoker at (1, 0, 0)``, and a button,
        a plate, a trapdoor or a copper bulb by its block, ``iron_trapdoor
        at (0, -1, 0)``, and a note block as one, ``note block at (0, 0,
        0)``."""
        part = self._owner(cell)
        if part.kind in ("block", "found", "furnace", "rail"):
            word = _bare(self._blocks[cell].name)
        elif part.kind in ("button", "plate", "trapdoor", "bulb"):
            word = _bare(part.intent["block"])
        elif part.kind == "note":
            word = "note block"
        elif part.kind == "crop":
            word = _bare(part.intent["plant"])
        elif part.kind == "sapling":
            word = f"{part.intent['tree']} sapling"
        elif part.kind == "hive":
            word = "beehive"
        elif part.kind == "stream":
            word = "flowing water"
        elif part.kind == "bubbles":
            word = "bubble column"
        else:
            word = part.kind
        return f"{word} at {cell}"

    def _holdings(self) -> list:
        """How many block entities and entities it holds, each counted only
        where it holds some: ``["3 block entities", "1 entity"]``."""
        counts = ((len(self._contents), "block entity", "block entities"),
                  (len(self._occupants), "entity", "entities"))
        return [_count(n, one, many) for n, one, many in counts if n]

    def _counts(self) -> str:
        """Each kind of part with a count, in :data:`PART_KINDS` order, a
        plain block by its id, whether it is casing and the role it plays:
        ``5 stone (casing)``, ``5 stone (casing, line)``."""
        shown = []
        blocks: dict = {}
        kinds: dict = {}
        roles = dict(self._roles)
        for part in self._parts:
            kinds[part.kind] = kinds.get(part.kind, 0) + 1
            if part.kind == "block":
                key = (self._blocks[part.at].name, part.at in self._casing,
                       roles.get(part.at))
                blocks[key] = blocks.get(key, 0) + 1
        for kind in PART_KINDS:
            n = kinds.get(kind, 0)
            if not n:
                continue
            if kind == "block":
                for (block, casing, role), count in blocks.items():
                    said = ("" if not casing else " (casing)" if role is None
                            else f" (casing, {role})")
                    shown.append(f"{count} {_bare(block)}{said}")
            elif kind == "dust":
                shown.append(f"{n} dust")
            elif kind == "found":
                shown.append(f"{n} as found")
            else:
                shown.append(_count(n, *_KIND_WORDS[kind]))
        return ", ".join(shown)

    def _stroke_lines(self) -> list:
        """Its strokes in words, one a line in name order, then each piston
        that declares none, in cell order: ``stroke deck: the sticky piston
        at (0, -3, 0) pushes up 1 block -- (0, -2, 0) -- and brings it
        back``, a stroke that cuts a crop saying so after, ``stroke cut0:
        the piston at (1, 1, 0) pushes west nothing, and cuts the
        nether_wart at (0, 1, 0)``, and ``the piston at (0, 0, 0) declares
        no stroke: what it moves is not judged``, but for a piston a flight
        carries. A circuit with no piston says nothing."""
        def piston(cell) -> str:
            sticky = _ARM_TYPES[self._blocks[cell].name] == "sticky"
            return f"the {'sticky piston' if sticky else 'piston'} at {cell}"

        lines = []
        for stroke in self._strokes:
            facing = self._blocks[stroke.piston].properties["facing"]
            text = f"stroke {stroke.name}: {piston(stroke.piston)} pushes "
            n = len(stroke.moves)
            if not n:
                text += f"{facing} nothing"
            else:
                which = "it" if n == 1 else "them"
                after = (f"brings {which} back" if stroke.returns
                         else f"leaves {which} there")
                cells = ", ".join(str(cell) for cell in stroke.moves)
                text += (f"{facing} {_count(n, 'block')} -- {cells} -- and "
                         f"{after}")
            cut = _cuts(stroke, self._blocks, _crop_cells(self._parts))
            if cut:
                text += ", and cuts " + ", ".join(
                    f"the {_bare(self._blocks[cell].name)} at {cell}"
                    for cell in cut)
            lines.append(text)
        # A piston a flight carries is the flight's to say, not a stroke's.
        declared = ({stroke.piston for stroke in self._strokes}
                    | {cell for flight in self._flights
                       for cell in flight.carries})
        for cell, state in sorted(self._blocks.items(),
                                  key=lambda item: _yzx(item[0])):
            if (_PISTON_BASE in classes_of(state.name)
                    and cell not in declared):
                lines.append(f"{piston(cell)} declares no stroke: what it "
                             f"moves is not judged")
        return lines

    def _flight_lines(self) -> list:
        """Its flights in words, one a line in the order its chains run:
        ``flight out: from port 'launch', 4 travels a cycle, 3 cycles of
        (1, 0, 0), carrying 8 blocks``, and for one started after another
        ``... , after 'out', carrying what it carried``."""
        lines = []
        for flight in self._flights:
            text = (f"flight {flight.name}: from port {flight.port!r}, "
                    f"{_count(len(flight.cycle), 'travel')} a cycle, "
                    f"{_count(flight.cycles, 'cycle')} of {flight.step}")
            if flight.after is None:
                text += f", carrying {_count(len(flight.carries), 'block')}"
            else:
                text += f", after {flight.after!r}, carrying what it carried"
            if flight.spends:
                text += (", and leaves the TNT at "
                         f"{_listed(str(cell) for cell in flight.spends)} "
                         f"primed")
            lines.append(text)
        return lines

    def _track_lines(self) -> list:
        """Its tracks and stalls in words, one a line: ``track: a cart
        rests at (1, 0, 0); its other stop is (7, 0, 0), 7 rails along``,
        ``track: a cart rests at (1, 0, 0), its track one rail``, ``bin: a
        hopper cart rests at (1, 0, 0) on one rail, which claims no cell
        over it; what it holds is play``, and
        ``stall: a villager stands at (1, 0, 2), the cell over it kept
        clear``."""
        lines = []
        bins = set(self.bins)
        for track in self._tracks:
            if track.cart in bins:
                lines.append(f"bin: a hopper cart rests at {track.cart} on "
                             f"one rail, which claims no cell over it; what "
                             f"it holds is play")
            elif len(track.stops) == 1:
                lines.append(f"track: a cart rests at {track.cart}, its "
                             f"track one rail")
            else:
                lines.append(f"track: a cart rests at {track.cart}; its "
                             f"other stop is {track.stops[1]}, "
                             f"{_count(len(track.rails), 'rail')} along")
        for cell in self._stalls:
            lines.append(f"stall: a villager stands at {cell}, the cell "
                         f"over it kept clear")
        return lines

    def describe(self) -> str:
        """The circuit in words, one fact a line, no ``minecraft:``
        namespace: its size, its parts by kind, each part that is not a
        plain block or dust -- each part holding contents and each entity
        part after the rest, with what it holds -- how many block entities
        and entities it holds, where it holds any, its ports, nets and
        volume, what grows in it where anything does, its pens, its
        spawners, its catches and what they hold, and its summons where it
        declares some, its strokes and each
        piston declaring none, its flights, its tracks and stalls, each
        casing block a later
        earthwork takes without being told, how it was made, its tiles
        where it declares some, and its digests, its tiling's among them
        where it has one."""
        (a0, u0, o0), (a1, u1, o1) = self.bounds(volume=False)
        head = (f"{self._name}: {_count(len(self._blocks), 'block')}, "
                f"{a1 - a0 + 1} across by {u1 - u0 + 1} up by {o1 - o0 + 1} "
                f"out")
        if self._frame is not None:
            head += f", placed by {self._frame!r}"
        lines = [head, "  " + self._counts()]
        for part in sorted((part for part in self._parts
                            if part.kind not in ("block", "dust")),
                           key=lambda part: (PART_KINDS.index(part.kind),
                                             part.at[1], part.at[2],
                                             part.at[0])):
            lines.append("  " + part.describe())
        held = self._holdings()
        if held:
            lines.append(f"holds: {', '.join(held)}")
        if not self._ports:
            lines.append("ports: none")
        else:
            lines.append("ports:")
            for port in self._ports.values():
                text = (f"  {port.name}: {port.kind} at {port.cell}, face "
                        f"{port.face}")
                if port.stand is not None:
                    text += f", stood at {port.stand}"
                if not port.walked:
                    text += ", not walked to"
                lines.append(text)
        if not self._nets:
            lines.append("nets: none")
        else:
            lines.append("nets:")
            for net in self._nets:
                carried = "items from " if net.kind == "items" else ""
                text = (f"  {net.name}: {carried}"
                        f"{_listed(self._said(c) for c in net.sources)} to "
                        f"{_listed(self._said(c) for c in net.sinks)}")
                if net.level is not None:
                    text += f", at least {net.level}"
                lines.append(text)
        if not self._volume:
            lines.append("volume: none")
        else:
            kinds: dict = {}
            for kind in self._volume.values():
                kinds[kind] = kinds.get(kind, 0) + 1
            each = ", ".join(f"{kinds[kind]} {kind}" for kind in VOLUMES
                             if kind in kinds)
            lines.append(f"volume: {_count(len(self._volume), 'cell')} kept "
                         f"clear: {each}")
        if self._grows:
            lines.append("grows:")
            by_blocks: dict = {}
            for cell, grown in self._grows.items():
                by_blocks.setdefault(grown, []).append(cell)
            for grown, cells in by_blocks.items():
                lines.append(f"  {' or '.join(map(_bare, grown))} at "
                             f"{_listed(str(cell) for cell in cells)}")
        if self._pens:
            lines.append("pens:")
            by_kind: dict = {}
            for cell, kind in self._pens.items():
                by_kind.setdefault(kind, []).append(cell)
            for kind, cells in by_kind.items():
                lines.append(f"  {_bare(kind)} at "
                             f"{_listed(str(cell) for cell in cells)}")
        if self._spawners:
            lines.append("needs a spawner:")
            for cell, kinds in self._spawners.items():
                lines.append(f"  {' or '.join(map(_bare, kinds))} at {cell}")
        if self._catches:
            what = " or ".join(map(_bare, self._quarry))
            lines.append(f"catches: {_count(len(self._catches), 'cell')} "
                         + (f"{what} is brought into" if what
                            else "monsters are brought into"))
        if self._summons:
            lines.append(f"summons: {_count(len(self._summons), 'cell')} "
                         f"its villagers may summon a golem into")
        lines.extend(self._stroke_lines())
        lines.extend(self._flight_lines())
        lines.extend(self._track_lines())
        ground: list = []
        for part in self._parts:
            for cell in part.cells:
                block = self._blocks[cell].name
                if cell in self._casing and block not in ground:
                    ground.append(block)
        for block in ground:
            if is_natural_ground(block):
                what = "natural ground"
            elif is_vegetation(block):
                what = "vegetation"
            else:
                continue
            lines.append(f"  {_bare(block)} is {what}, which a later grade, "
                         f"road or cut takes without being told")
        made = self._provenance
        if isinstance(made, Joined):
            names = _listed(repr(member.name) for member in made.members)
            lines.append(f"joined from {_count(len(made.members), 'circuit')}"
                         f": {names}; a join is a layout of its own, and its "
                         f"members' verdicts are not its own")
        elif isinstance(made, Tiled):
            lines.append(f"{made.unit.name!r} tiled "
                         f"{_count(made.count, 'time')}, step "
                         f"{tuple(made.step)}")
        elif isinstance(made, Found):
            if made.taken:
                lines.append(f"read from {made.source}, its "
                             f"{_listed(made.taken)} with it")
            else:
                lines.append(f"read from {made.source}: no ports, nets, "
                             f"casing or name came with it")
        if self._shell:
            lines.append("shelled: the bench's form, in a hollow box of "
                         "obsidian, which no Builder writes")
        tiles = self._tiles
        if tiles is not None:
            text = (f"tiles: {_count(tiles.count, 'unit')} of "
                    f"{_count(len(tiles.unit), 'cell')}, step "
                    f"{tuple(tiles.step)}, a tail of "
                    f"{_count(len(tiles.tail), 'cell')}")
            if tiles.items:
                text += (f"; {_listed(map(_bare, tiles.items))} said as one "
                         f"class")
            lines.append(text)
        digests = (f"layout {self.layout_digest()[:12]}, class "
                   f"{self.class_digest()[:12]}")
        if tiles is not None:
            digests += f", tiling {self.tiling_digest()[:12]}"
        if self._frame is not None and (self._frame.quarters
                                        or self._frame.mirrored):
            digests += f", as placed {self.placed_digest()[:12]}"
        lines.append(digests)
        return "\n".join(lines)

    def text(self, up: int = 0, *, mode: str = "kind",
             legend: bool = False) -> str:
        """Row ``up`` of the circuit alone as text, two characters a cell:
        :func:`~heaton_voxel.craft.render.machine_text` over a view of its
        cells and nothing else, every other cell air, across the ``x`` and
        ``z`` of its :meth:`box` -- its volume's and its entities' columns
        included. The view holds what its block entities hold, each as its
        contents' :meth:`~heaton_voxel.craft.contents.Contents.tag`, and its
        entities where they stand, so a comparator shows the output its part
        declares and a reading the game takes of an entity is not judged.
        Placed, it is drawn in world cells; not placed, in its own, ``x``,
        ``y`` and ``z`` being ``a``, ``u`` and ``o``, as if it stood on the
        floor block ``(0, -1, 0)`` unturned. ``up=0`` is the row its feet
        stand in and ``up=-1`` its floor course; ``mode`` (``"kind"``,
        ``"power"`` or ``"fault"``) and ``legend`` are ``machine_text``'s.
        A ``up`` that is not a whole number is an ``NBTError``."""
        from ..._plan import PlanView
        from ...render import machine_text

        if isinstance(up, bool) or not isinstance(up, int):
            raise NBTError(f"up={up!r} is not a whole number: a row of a "
                           f"circuit is one height, 0 the row its feet "
                           f"stand in and -1 its floor course")
        placed = self if self._frame is not None else self.turned(
            Frame((0, -1, 0)))
        (x0, _, z0), (x1, _, z1) = placed.box()
        y = placed.world_cell((0, up, 0))[1]
        standing = []
        blocks = placed.world_cells()
        for cell, held in placed.world_entities().items():
            stood = held.placement(cell, on_rail=cell in blocks)
            stood["id"] = TagString(held.kind)
            standing.append(stood)
        view = PlanView.of(placed.world_cells(), block_entities={
            cell: held.tag()
            for cell, held in placed.world_block_entities().items()},
            entities=standing)
        return machine_text(view, y, (x0, y, z0), (x1, y, z1), mode=mode,
                            legend=legend)

    def __repr__(self) -> str:
        where = "" if self._frame is None else f" on {self._frame!r}"
        standing = ""
        if self._occupants:
            count = _count(len(self._occupants), "entity", "entities")
            standing = f", {count}"
        return (f"<Circuit {self._name!r}: "
                f"{_count(len(self._blocks), 'block')}, "
                f"{_count(len(self._ports), 'port')}, "
                f"{_count(len(self._nets), 'net')}{standing}{where}>")

    # -- checking it against a world -----------------------------------------

    def verify(self, save, *, overlay=None, block_entities=None,
               entities=None, dimension=None, at_rest=False,
               signals=False, motion=False) -> list[str]:
        """Every reason this placed circuit does not stand as its rule
        says, as readable complaints, against ``save`` -- or, with
        ``overlay`` (``{cell: block}``, any form ``read_overlay`` reads),
        against that plan laid over it -- as ``Railway.verify`` answers.
        ``block_entities`` (``{cell: TagCompound}``) and ``entities`` (the
        entity compounds) are what the plan puts beside its blocks, each
        rendered as it will be stored; each is handed to the standing check
        only where given, and None is none given.

        Each cell of :meth:`world_cells` must hold the block planned there:
        with ``at_rest=True`` the same state but for the properties a block
        update derives and a door's play (``_same_crown``), and with
        ``at_rest=False`` but also for the properties the game changes
        while a machine runs (``_same_standing`` with
        ``standing.played``); a cell with nothing to read is a complaint of
        its own. A cell whose block holds a block entity must hold one of
        its type, and with ``at_rest=True`` one holding what
        :meth:`world_block_entities` has there, typed equal:
        ``Contents.read`` of it, at the DataVersion of the chunk it is
        stored in, equal to the rule's value -- a hopper's
        ``TransferCooldown`` among what is compared, which the rule writes
        at 0, what an idle hopper keeps -- and one this library reads raw,
        or cannot read, is never the rule's. Each declared stroke is read
        by its pose (``standing.stroke_poses``): at rest, or neither, its
        cells are compared as every cell is; out, not against the rest,
        and with ``at_rest=True`` it is one complaint, that it is not at
        rest; moving, its blocks must be conserved -- the blocks standing
        in its cells and those the moving pistons there carry, each read
        by its block entity's ``blockState``, one base, at most one arm and
        the blocks it moves -- a complaint in either mode where they are
        not, and with ``at_rest=True`` one that it is mid-stroke where they
        are. A piston with no stroke is compared cell by cell, its
        ``extended`` a property play moves. A flying machine -- a circuit
        declaring :attr:`flights` -- is read by the whole pose its engine
        stands in (``standing.flight_poses``): in a pose of a flight, its
        cells and its volume are not compared with the rest, which with
        ``at_rest=False`` is no complaint, and with ``at_rest=True`` it is
        one complaint, that the engine stands that
        many blocks out along that flight; moving, or in no pose, one line
        says so before every other complaint, and its cells are compared
        as every cell is. Every :meth:`world_volume` cell must be empty,
        but one of a stroke found out or moving, or of an engine in a pose
        of a flight, and every :meth:`world_expects` cell hold what it
        expects. A crop's cell (:meth:`~.parts.Part.crop`) found empty, the
        row after a harvest, is at rest: with ``at_rest=True`` one line,
        ``"cut: <cell> is empty, where its rule plants <plant>"``, and
        otherwise nothing, as its plant at another age is one ``grown:``
        line or nothing. A sapling's cell (:meth:`~.parts.Part.sapling`) is
        read the same way: empty, its tree felled, it is the ``cut:`` line,
        and holding its tree's log or its next stage a ``grown:`` one.

        Each cell an entity of the rule stands or hangs in
        (:meth:`world_entities`) must hold no block, and exactly one entity
        of its id must stand there, by the cell its ``Pos`` falls in -- an
        item frame facing its way and hung there by its ``block_pos`` --
        and with ``at_rest=True`` one holding what the rule's holds, typed
        equal: ``Occupant.read`` of it, at the DataVersion of the entity
        chunk that stores it, equal to the rule's occupant, what the game
        rewrites -- a frame's ``Rotation``, a cart's motion, its footing
        and where in its cell it stands -- read as the game reads it. Play
        moves items, so with ``at_rest=False`` what a block entity or an
        entity holds is not compared; and with ``at_rest=True`` an entity
        standing in the :meth:`claim` that the rule does not hold -- an
        item, a mob, a cart of nobody's -- is a complaint. With
        ``signals=True`` every fault of the signal check over the world
        (and ``overlay``) is one, and every aspect it did not judge is one
        too, as "not judged: ...". With ``motion=True`` every fault of the
        motion check (``standing.motion_check``) over the world (and
        ``overlay``) is one, and every piston or stroke it did not judge is
        one too, the same way.

        Complaints come in a total order: a flying machine's line where
        its engine is moving or in no pose; cells sorted, each cell's
        complaints together; each stroke found out or moving, by name, and
        an engine in a pose of a flight; the volume; the expects; the blocks in the entities' cells, sorted; the
        entities standing in them, by cell; the entities the rule does not
        hold, by the cell each stands in; the signals; and the motion. An
        empty list says that what the mode compares stands as the rule
        says, and nothing of what the machine does when a control is used:
        that is the game's to answer. An unplaced
        circuit, and a flag that is no bool, are an ``NBTError``; so is
        entity storage it must read and cannot -- the claim's box, for a
        rule with entities or at rest, and with ``signals=True`` what the
        signal check reads round the machine -- which never reads as
        nobody there."""
        from .standing import verify
        given = {}
        if block_entities is not None:
            given["block_entities"] = block_entities
        if entities is not None:
            given["entities"] = entities
        return verify(self, save, overlay=overlay, dimension=dimension,
                      at_rest=at_rest, signals=signals, motion=motion,
                      **given)


def _rebuilt_circuit(parts, name, ports, nets, volume, frame, provenance,
                     strokes=(), grows=None, tiles=None,
                     flights=(), shell=False, pens=None, spawners=None,
                     catches=(), quarry=(), summons=()) -> Circuit:
    """A circuit rebuilt through its constructor, then placed by its frame
    and given its provenance and whether it is shelled, which is how one
    unpickles; a pickle made before circuits had strokes holds seven
    arguments, and rebuilds with none, one made before growth and tiles
    rebuilds with neither, one made before flights with none, one made
    before shells unshelled, one made before pens with none, one made
    before spawners and catches with neither, and one made before quarry and
    summons with neither."""
    made = Circuit(parts, name=name, ports=ports, nets=nets, volume=volume,
                   strokes=strokes, grows=grows, tiles=tiles,
                   flights=flights, pens=pens, spawners=spawners,
                   catches=catches, quarry=quarry, summons=summons)
    return made._copy(frame=frame, provenance=provenance, shell=shell)
