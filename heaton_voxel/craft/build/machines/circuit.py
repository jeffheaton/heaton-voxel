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
* its **nets** (:class:`Net`): the cells its signal starts from -- a
  signal source, or the cell of an in port -- the cells it must reach while
  one of them is on, and the least strength they must reach, if any;
* its **volume**: the cells it keeps clear, each for one of
  :data:`VOLUMES`.

**What its neighbors decide, a circuit settles over itself alone.** A
fence's, a wall's, a pane's and iron bars' sides, a wall's post, a gate's
``in_wall`` and a stair's corner shape are what the game's block update
derives from the neighbors, and a circuit settles each by the lower tier's
own rule -- :func:`~heaton_voxel.connect.connect_blocks`'s, in its order,
top down, then out, then across, again until a pass changes nothing --
reading every cell outside it as air. So ``finish()``'s connect pass finds
nothing of the circuit's own to change. A dust's sides and power are the
game's wire rule's (:mod:`heaton_voxel.craft.redstone`), settled over the
circuit alone in the same way once the shapes are: each dust's four sides
as the rule derives them -- a dot only where its part was made one and
nothing joins it, which a dot something joins is refused for -- and then
the one power every dust comes to with every other cell as declared. So a
circuit is never written with the provisional cross or dot its part
carries, which the game would redraw at its first block update.
``powered``, ``lit`` and ``locked`` stay as each part declared them: they
are the rest values a rule states, and the writer's rest check judges
them.

**Placed**, a circuit is a rule laid in the world, as a piece of furniture
is laid: :meth:`Circuit.at` stands it on a floor block unturned, and
:meth:`Circuit.turned` lays it by a frame whose origin is the floor block
under local ``(0, 0, 0)``, local ``(a, u, o)`` landing on ``frame.cell(a,
u, o)`` one row up and every state turned with it, then made canonical. A
placed circuit answers in world cells: :meth:`~Circuit.world_cells`,
:meth:`~Circuit.world_ports`, :meth:`~Circuit.world_nets`,
:meth:`~Circuit.claim`, :meth:`~Circuit.box`.

**Composed**, before it is placed: :meth:`~Circuit.mirrored` is the other
hand, :meth:`~Circuit.moved` the same rule shifted, :meth:`~Circuit.joined`
several circuits as one -- out ports met face to face with in ports of
their kind, and the nets either side made one -- :meth:`~Circuit.tiled` a
unit repeated, each copy's out port meeting the next copy's in port, and
:meth:`~Circuit.relabeled` its ports and nets renamed. Each settles afresh,
so dust and shapes at a seam join as the game would join them.

**As a schematic** (:meth:`~Circuit.to_schematic`) a circuit is its box of
cells, its volume as air and every other cell a structure void, which a
paste and the game's structure placement leave as the world has it; its
offset lays it as the circuit places it, and its metadata carries its
intent -- name, casing, volume, ports and nets -- which
:meth:`~Circuit.from_schematic` takes back while the cells and offset are
the ones written. :meth:`~Circuit.read` takes the machine standing in a
world box as its circuit, and refuses one whose dust does not stand as the
wire rule derives it over the box: a cut connection, a moved cell, dust
written with no block update.

**Its digests** are what a verdict is pinned to, each the sha256 of a text
:mod:`.layout` writes: :meth:`Circuit.layout_digest`, of the rule's own
cells, the same placed or unplaced; :meth:`Circuit.placed_digest`, of the
layout as placed -- what a structure in the game is; and
:meth:`Circuit.class_digest`, with each casing cell said as its facts class
(:func:`casing_class`), so a casing swapped for a block the generated facts
cannot tell from it keeps the class digest and moves the layout one.

**In words and as text**, :meth:`Circuit.describe` says a circuit one fact
a line, and :meth:`Circuit.text` draws one row of it alone as
:func:`~heaton_voxel.craft.render.machine_text` draws a world, two
characters a cell: what stands in each and which way it points, the signal
each shows, or what would change at its next update.

Immutable and hashable, as every rule value in craft is: two circuits are
equal when their names, settled cells, casing, volume, ports, nets and
frames are, and how one was made -- joined, tiled, read -- is history, not
value. A copy is the circuit itself, and a pickle rebuilds it through its
constructor.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import BlockState
from ....connect import _derived_state
from ....connect_faces import full_sides
from ....nbt import (NBTError, TAG_COMPOUND, TAG_END, TAG_INT_ARRAY,
                     TagCompound, TagInt, TagIntArray, TagList, TagString)
from ....schem import Schematic
from ....schem.structure import STRUCTURE_VOID
from ....wall_cover import wall_cover
from ...block_facts import (analog_of, block_entity_of, classes_of, FACES,
                            facts, footing, holds_fluid, holds_water,
                            in_heightmap, instrument_of, mechanics,
                            works_above_note_block)
from ...block_registry import (BLOCK_IDS, FALLS, FLUIDS, properties_of,
                               WATER_FLUIDS)
from ...blockinfo import check_state, is_natural_ground, is_vegetation
from ...errors import Refused
from ...geometry import CLOCKWISE, Frame
from .._common import _derived, _empty
from .layout import LAYOUT_FORMAT, layout_digest, layout_text, state_text
from .parts import (_bare, _cell, _inferred, _rebuilt_part, Part,
                    PART_KINDS)

__all__ = ["Circuit", "Found", "HAND", "Joined", "LAYOUT_FORMAT", "Net",
           "Port", "PORT_KINDS", "Tiled", "VOLUMES", "casing_class",
           "casing_members"]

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

#: The header of a class text: a layout text with each casing cell said as
#: its class.
_CLASS_HEADER = f"heaton-voxel circuit class {LAYOUT_FORMAT}"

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
#: plural, for the kinds counted by kind.
_KIND_WORDS = {
    "repeater": ("repeater", "repeaters"),
    "torch": ("torch", "torches"),
    "lever": ("lever", "levers"),
    "button": ("button", "buttons"),
    "plate": ("plate", "plates"),
    "lamp": ("lamp", "lamps"),
}

#: The memo entries that do not depend on where a circuit is placed, which
#: a placed copy keeps.
_UNPLACED_MEMO = frozenset(("layout_text", "layout_digest", "class_text",
                            "class_digest"))

#: What leaving an argument of :meth:`Circuit._copy` out keeps.
_KEEP = object()

#: The frame a circuit is mirrored by: the identity's other hand, every
#: cell ``(-a, u, o)``.
_MIRROR = Frame((0, 0, 0), "south", mirrored=True)

#: Each out port's kind, and the in port's it meets.
_MEETS = MappingProxyType({"power_out": "power_in", "item_out": "item_in",
                           "entity_out": "entity_in"})

#: Each face's opposite.
_FACING_BACK = MappingProxyType({
    "down": "up", "up": "down", "north": "south", "south": "north",
    "west": "east", "east": "west",
})


class Port(NamedTuple):
    """Where a player or another machine meets a circuit."""

    #: Its name, unique in its circuit.
    name: str
    #: A cell of the circuit.
    cell: tuple
    #: The face of ``cell`` the outside meets it by, one of the six.
    face: str
    #: What goes through there, one of :data:`PORT_KINDS`.
    kind: str
    #: For a hand port, the floor block a player stands on to work it;
    #: None for none.
    stand: tuple | None = None


class Net(NamedTuple):
    """A signal a circuit declares: where it starts and what it must
    reach. Cells only, so a net can be read as plain tuples."""

    #: Its name, unique in its circuit.
    name: str
    #: The cells its signal starts from: each a signal source, or the cell
    #: of an in port.
    sources: tuple
    #: The cells that must be powered while a source is on.
    sinks: tuple
    #: The least strength every sink must reach, 1 to 15; None for any.
    level: int | None = None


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
    #: ``"volume"``, ``"ports"`` and ``"nets"``, each where it holds one;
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
    """The cells of ``given`` and which of them are casing, refusing two
    parts that put different states in one cell, and the parts with each
    set of identical ones kept once. A cell is casing only where every part
    in it says so, and the part kept for it is then one that says what the
    cell is."""
    cells: dict = {}
    owners: dict = {}
    casing: dict = {}
    for part in given:
        for cell, state in part.cells.items():
            held = cells.get(cell)
            if held is None:
                cells[cell] = state
                owners[cell] = part
                casing[cell] = part.casing
            elif held != state:
                raise NBTError(f"circuit {name!r} puts two things in {cell}: "
                               f"{owners[cell]!r} and {part!r}")
            else:
                casing[cell] = casing[cell] and part.casing
    kept: dict = {}
    for part in given:
        key = (part.kind, part.at, tuple(part.cells.items()))
        held = kept.get(key)
        if held is None or (held.casing and not part.casing):
            kept[key] = part
    parts = tuple(sorted(kept.values(), key=_anchor_order))
    marked = frozenset(cell for cell, flag in casing.items() if flag)
    return cells, marked, parts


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


def _settle_dust(name: str, cells: dict, wire: list) -> dict:
    """The circuit's dust, settled by the game's wire rule over the circuit
    alone (:mod:`heaton_voxel.craft.redstone`), every cell outside it read
    as air: each dust's four sides as the rule derives them from its
    neighbors, which reads one thing of the dust itself, whether it was
    made a dot; then the one power every dust comes to once every other
    cell stands as declared. ``wire`` is the dust cells in ``(y, z, x)``
    order.

    Refused: a dust made a dot that the rule joins to something, since a
    dot is a dust nothing joins; and a dust the rule cannot settle, naming
    the rule's reason."""
    from ..._plan import PlanView
    from ...redstone import Unknown, settle_wires, wire_sides

    view = PlanView.of(cells)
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
    powers = settle_wires(PlanView.of(cells), wire)
    for cell in wire:
        if isinstance(powers[cell], Unknown):
            raise NBTError(f"circuit {name!r} cannot settle the power of the "
                           f"dust at {cell}: {powers[cell].reason}")
    return {**cells, **{cell: shaped[cell].with_properties(
        power=str(powers[cell])).canonical() for cell in wire}}


def _settled(name: str, cells: dict) -> dict:
    """``cells`` settled: connection shapes, then dust; in cell order."""
    cells = _shapes(cells)
    wire = sorted((cell for cell, state in cells.items()
                   if state.name == _WIRE),
                  key=lambda cell: (cell[1], cell[2], cell[0]))
    if wire:
        cells = _settle_dust(name, cells, wire)
    return dict(sorted(cells.items()))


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
    """What a part puts in its cell, said in a refusal."""
    if part.kind in ("block", "found"):
        return str(state)
    if part.kind == "dust":
        return "dust"
    return f"a {part.kind}"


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


def _ports(ports, cells: dict, name: str):
    """``ports`` as a read-only ``{name: Port}`` in name order, each cell a
    tuple of three whole numbers. Refused: a value that is no Port; a name
    that is no non-empty string, or one taken; a kind or a face outside the
    vocabulary; a cell that holds nothing of the circuit, or whose face
    looks into another cell of it; a hand port with no stand."""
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
        if cell not in cells:
            raise NBTError(f"port {label!r} names {cell}, which holds nothing "
                           f"of circuit {name!r}")
        da, du, do = _STEP[port.face]
        across = (cell[0] + da, cell[1] + du, cell[2] + do)
        if across in cells:
            raise NBTError(f"port {label!r} faces {port.face} into {across}, "
                           f"which the circuit holds: a port faces out of it")
        stand = port.stand
        if stand is None:
            if port.kind == HAND:
                raise NBTError(f"hand port {label!r} has no stand: name the "
                               f"floor block a player stands on to work it, "
                               f"stand=(a, u, o)")
        else:
            stand = _cell(stand, f"the stand of port {label!r}")
        found[label] = Port(label, cell, port.face, port.kind, stand)
    return MappingProxyType(dict(sorted(found.items())))


def _net_cells(values, what: str, label: str, cells: dict, name: str) -> tuple:
    """A net's sources or sinks as a sorted tuple of cells of the circuit,
    refusing none, one named twice and one that holds nothing of it."""
    if (isinstance(values, (tuple, list)) and len(values) == 3
            and all(isinstance(v, int) and not isinstance(v, bool)
                    for v in values)):
        raise NBTError(f"the {what} of net {label!r} are a tuple of cells, "
                       f"and {tuple(values)!r} is one cell: pass "
                       f"({tuple(values)!r},)")
    found = []
    for value in _iterated(values, f"the {what} of net {label!r}"):
        cell = _cell(value, f"a cell among the {what} of net {label!r}")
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


def _nets(nets, cells: dict, ports, name: str) -> tuple:
    """``nets`` as a tuple of :class:`Net` in name order, each one's cells
    sorted. Refused: a value that is no Net; a name that is no non-empty
    string, or one taken; no source or no sink; a cell that holds nothing
    of the circuit; a source that is neither a signal source nor the cell
    of an in port; a level that is neither None nor 1 to 15."""
    inward = {port.cell for port in ports.values()
              if port.kind.endswith("_in")}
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
        sources = _net_cells(net.sources, "sources", label, cells, name)
        sinks = _net_cells(net.sinks, "sinks", label, cells, name)
        for cell in sources:
            state = cells[cell]
            if not (mechanics(state.name, state.properties).source
                    or cell in inward):
                raise NBTError(f"net {label!r} starts at {cell}, which holds "
                               f"{state}: a source is a signal source, or the "
                               f"cell of an in port")
        level = net.level
        if level is not None and (isinstance(level, bool)
                                  or not isinstance(level, int)
                                  or not 1 <= level <= 15):
            raise NBTError(f"the level of net {label!r} is the least strength "
                           f"its sinks must reach, 1 to 15, or None for any, "
                           f"not {level!r}")
        found[label] = Net(label, sources, sinks, level)
    return tuple(found[label] for label in sorted(found))


def _span(cells) -> tuple:
    """``((x0, y0, z0), (x1, y1, z1))``: the bounding box of ``cells``."""
    cells = list(cells)
    return (tuple(min(cell[axis] for cell in cells) for axis in range(3)),
            tuple(max(cell[axis] for cell in cells) for axis in range(3)))


def _count(n: int, one: str, many: str | None = None) -> str:
    """``n`` of something, said as a count."""
    return f"{n} {one if n == 1 else (many or one + 's')}"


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
    at its cell mirrored, and the part that state is (``_inferred``), its
    casing mark kept."""
    (cell, state), = part.cells.items()
    at = _flipped(cell)
    found = _inferred(at, _MIRROR.state(state))
    if part.casing:
        return Part.block(at, found.intent["block"], casing=True)
    return found


def _moved_part(part: Part, shift) -> Part:
    """``part`` made again by its own constructor, its intent as it is, at
    its anchor moved by ``shift``."""
    return _rebuilt_part(part.kind, _plus(part.at, shift),
                         tuple(part.intent.items()))


def _shifted(circuit: "Circuit", shift, *, name: str,
             suffix: str = "") -> "Circuit":
    """``circuit`` with every cell, stand, net cell and volume cell moved by
    ``shift``, each port's and net's name given ``suffix``, and named
    ``name``: made again through the constructor, so settled afresh."""
    return Circuit(
        [_moved_part(part, shift) for part in circuit._parts], name=name,
        ports=[Port(port.name + suffix, _plus(port.cell, shift), port.face,
                    port.kind,
                    None if port.stand is None else _plus(port.stand, shift))
               for port in circuit._ports.values()],
        nets=[Net(net.name + suffix,
                  tuple(_plus(cell, shift) for cell in net.sources),
                  tuple(_plus(cell, shift) for cell in net.sinks), net.level)
              for net in circuit._nets],
        volume={_plus(cell, shift): kind
                for cell, kind in circuit._volume.items()})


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
    net ending at the out port alone is kept as it is; a net starting at
    the in port with none ending at the out port is refused, since nothing
    declared would feed it."""
    nets = dict(nets)
    for out, into in pairs:
        out_cell, in_cell = ports[out][0].cell, ports[into][0].cell
        ends = sorted(label for label, net in nets.items()
                      if out_cell in net.sinks)
        starts = sorted(label for label, net in nets.items()
                        if in_cell in net.sources)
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
                            max(levels) if levels else None)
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


def _told(meta: TagCompound) -> dict:
    """What a circuit's ``HeatonVoxel`` compound says, each field held to
    the form :meth:`Circuit.to_schematic` writes: a refusal names the field
    that is not."""
    form = meta.get("Format")
    if not isinstance(form, TagInt):
        _refuse_intent("gives the circuit no Format")
    if int(form) != LAYOUT_FORMAT:
        _refuse_intent(f"is format {int(form)}, and this library reads format "
                       f"{LAYOUT_FORMAT}")
    told = {"name": _told_text(meta, "Name", "the circuit"),
            "layout": _told_text(meta, "Layout", "the circuit"),
            "size": _told_cell(meta.get("Size"), "a size"),
            "offset": _told_cell(meta.get("Offset"), "an offset"),
            "casing": [_told_cell(tag, "a casing cell")
                       for tag in _told_list(meta, "Casing", "the circuit")],
            "volume": {}, "ports": [], "nets": []}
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
        told["ports"].append(Port(
            label, _told_cell(entry.get("Pos"), f"port {label!r}'s cell"),
            _told_text(entry, "Face", f"port {label!r}"),
            _told_text(entry, "Kind", f"port {label!r}"),
            None if stand is None
            else _told_cell(stand, f"port {label!r}'s stand")))
    for tag in _told_list(meta, "Nets", "the circuit"):
        entry = _told_compound(tag, "a net")
        label = _told_text(entry, "Name", "a net")
        level = entry.get("Level")
        if level is not None and not isinstance(level, TagInt):
            _refuse_intent(f"gives net {label!r} a level that is no number")
        told["nets"].append(Net(
            label,
            tuple(_told_cell(cell, f"a source of net {label!r}")
                  for cell in _told_list(entry, "Sources", f"net {label!r}")),
            tuple(_told_cell(cell, f"a sink of net {label!r}")
                  for cell in _told_list(entry, "Sinks", f"net {label!r}")),
            None if level is None else int(level)))
    return told


def _contents_faults(block_entities, entities, where) -> list:
    """Every block entity and entity in what a circuit is read from, each
    named by where it stands: a circuit carries neither in phase 1."""
    faults = [f"a {data.get('id', 'block entity')} at {where(cell)} holds a "
              f"block entity, which a circuit carries from phase 2"
              for cell, data in sorted(block_entities.items())]
    for entity in entities:
        position = tuple(float(value) for value in entity.get("Pos", ()))
        faults.append(f"a {entity.get('id', 'entity')} stands at "
                      f"{where(position)}, and an entity is carried by a "
                      f"circuit from phase 2")
    return faults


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

    It is refused as a stored one is, because the game makes it one in
    play: not on loading the chunk, whose loader puts in place only the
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
    return (f"{at} holds {state}, whose block keeps a block entity, which a "
            f"circuit carries from phase 2; none is stored, and the game "
            f"makes it one the first time something asks the level for it "
            f"or changes its state")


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
    names -- not the session's mistake the constructor refuses."""
    dots = [part for part in parts
            if part.kind == "dust" and part.intent["dot"]]
    if not dots:
        return parts
    from ..._plan import PlanView
    from ...redstone import Unknown, wire_sides

    cells = _shapes({cell: state for part in parts
                     for cell, state in part.cells.items()})
    view = PlanView.of(cells)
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
    :data:`VOLUMES`, or None for none.

    Two parts in one cell merge when they write the same state, the cell
    casing only if every one of them says casing, and are refused when
    they do not. The circuit then settles what its neighbors decide (the
    module docstring), and holds every port, net and volume cell to the
    settled cells: a port names a cell of the circuit and faces out of it,
    a hand port names the floor block a player stands on, a net's sources
    and sinks are cells of the circuit, each source a signal source or the
    cell of an in port, and no volume cell is one the circuit puts a block
    in. A refusal is an ``NBTError`` naming the circuit, the cell and what
    to do instead; a value that is no part, port or net is a
    ``TypeError``.

    Immutable and hashable: equal to another when the names, settled
    cells, casing, volume, ports, nets and frames are. A copy is the
    circuit itself, and a pickle rebuilds it through its constructor.
    """

    __slots__ = ("_name", "_parts", "_blocks", "_casing", "_ports", "_nets",
                 "_volume", "_frame", "_provenance", "_wire", "_memo")

    def __init__(self, parts, *, name: str, ports=(), nets=(), volume=None):
        name = _named(name)
        given = _given_parts(parts, name)
        cells, casing, kept = _collect(given, name)
        owners = {cell: part for part in kept for cell in part.cells}
        blocks = _settled(name, cells)
        space = _volume(volume, blocks, owners, name)
        found = _ports(ports, blocks, name)
        declared = _nets(nets, blocks, found, name)
        set_ = object.__setattr__
        set_(self, "_name", name)
        set_(self, "_parts", kept)
        set_(self, "_blocks", MappingProxyType(blocks))
        set_(self, "_casing", casing)
        set_(self, "_ports", found)
        set_(self, "_nets", declared)
        set_(self, "_volume", space)
        set_(self, "_frame", None)
        set_(self, "_provenance", None)
        set_(self, "_wire", tuple(cell for cell, state in blocks.items()
                                  if state.name == _WIRE))
        set_(self, "_memo", {})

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
                                  self._provenance)

    def _copy(self, *, frame=_KEEP, provenance=_KEEP) -> "Circuit":
        """This circuit with its frame or its provenance replaced. A frame
        given is the one it is placed by, None for none; the states are
        turned for it at once, so a state no frame can turn is refused
        here."""
        made = object.__new__(Circuit)
        set_ = object.__setattr__
        for slot in Circuit.__slots__:
            set_(made, slot, getattr(self, slot))
        if provenance is not _KEEP:
            set_(made, "_provenance", provenance)
        if frame is _KEEP:
            set_(made, "_memo", dict(self._memo))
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
        return made

    # -- what it is ----------------------------------------------------------

    @property
    def name(self) -> str:
        """The circuit's word for itself, in every refusal."""
        return self._name

    @property
    def parts(self) -> tuple:
        """Its parts, in anchor order ``(u, o, a)``; parts that wrote the
        same state in one cell kept once."""
        return self._parts

    @property
    def blocks(self):
        """``{local cell: BlockState}``: every cell settled, its state
        complete and canonical, in cell order. Read-only."""
        return self._blocks

    @property
    def casing(self) -> frozenset:
        """The local cells marked casing."""
        return self._casing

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
        """What it needs of where it stands -- sky, dark, light, a
        dimension, dry ground: none yet, since no part needs any."""
        return ()

    @property
    def destructive(self) -> bool:
        """Whether running it destroys what it reaches: no part yet does."""
        return False

    def __len__(self) -> int:
        return len(self._blocks)

    # -- comparing -----------------------------------------------------------

    def _key(self) -> tuple:
        return (self._name, tuple(self._blocks.items()),
                tuple(sorted(self._casing)), tuple(self._volume.items()),
                tuple(self._ports.items()), self._nets, self._frame)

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
        """``{world cell: block entity}`` the circuit writes: none yet,
        since no part holds one."""
        self._placed()
        return {}

    def world_entities(self) -> tuple:
        """The entities the circuit writes: none yet, since no part is
        one."""
        self._placed()
        return ()

    def world_ports(self) -> dict:
        """``{name: Port}`` in name order: each cell and stand where the
        frame puts it, each face turned by it."""
        frame = self._placed()
        return {name: Port(name, self._lay(port.cell),
                           frame.heading(port.face), port.kind,
                           None if port.stand is None
                           else self._lay(port.stand))
                for name, port in self._ports.items()}

    def world_nets(self) -> tuple:
        """Its :class:`Net` values in name order, each one's sources and
        sinks the world cells the frame puts them at, sorted."""
        self._placed()
        return tuple(Net(net.name,
                         tuple(sorted(map(self._lay, net.sources))),
                         tuple(sorted(map(self._lay, net.sinks))),
                         net.level)
                     for net in self._nets)

    def claim(self) -> frozenset:
        """Every world cell the placed circuit takes: its cells and its
        volume."""
        self._placed()
        return frozenset([cell for cell, _ in self._memo["world"]]
                         + [cell for cell, _ in self._memo["world_volume"]])

    def box(self, *, volume: bool = True) -> tuple:
        """``((x0, y0, z0), (x1, y1, z1))``: the world box of the placed
        circuit's cells and, with ``volume``, its volume."""
        self._placed()
        cells = [cell for cell, _ in self._memo["world"]]
        if volume:
            cells += [cell for cell, _ in self._memo["world_volume"]]
        return _span(cells)

    def corner(self) -> tuple:
        """The low corner of the placed circuit's cells, never of its
        volume: ``box(volume=False)[0]``, the point a hash class is taken
        of."""
        return self.box(volume=False)[0]

    def footprint(self) -> tuple:
        """The ``(x, z)`` columns the placed circuit takes, sorted."""
        return tuple(sorted({(x, z) for x, _, z in self.claim()}))

    def bounds(self, *, volume: bool = True) -> tuple:
        """``((a0, u0, o0), (a1, u1, o1))``: the local box of the cells
        and, with ``volume``, the volume, placed or not."""
        cells = list(self._blocks)
        if volume:
            cells += list(self._volume)
        return _span(cells)

    # -- composing it --------------------------------------------------------

    def _composable(self) -> None:
        """Refuse to compose a circuit placed already."""
        if self._frame is not None:
            raise NBTError(f"compose before placing: circuit {self._name!r} "
                           f"is placed by {self._frame!r}")

    def mirrored(self) -> "Circuit":
        """This circuit in the other hand: every cell ``(-a, u, o)``, every
        part the part its state is once a mirror along across has turned it
        (a repeater toward east comes back toward west, a stair corner's
        left its right), each casing mark kept, port faces east and west
        swapped, stands, net cells and volume mirrored -- settled afresh,
        which for a rule the game keeps symmetric is the settled circuit
        mirrored. ``c.mirrored().turned(F)`` places what ``c`` placed by
        ``F`` with its hand toggled does. How it was made is mirrored with
        it: a join of the members mirrored, a tiling of the unit mirrored
        stepping the other way across."""
        self._composable()
        made = Circuit(
            [_mirrored_part(part) for part in self._parts], name=self._name,
            ports=[Port(port.name, _flipped(port.cell),
                        _MIRROR.heading(port.face), port.kind,
                        None if port.stand is None else _flipped(port.stand))
                   for port in self._ports.values()],
            nets=[Net(net.name, tuple(map(_flipped, net.sources)),
                      tuple(map(_flipped, net.sinks)), net.level)
                  for net in self._nets],
            volume={_flipped(cell): kind
                    for cell, kind in self._volume.items()})
        return made._copy(provenance=_mirrored_provenance(self._provenance))

    def moved(self, across: int = 0, up: int = 0, out: int = 0) -> "Circuit":
        """This circuit with every cell, stand, net cell and volume cell
        moved by ``(across, up, out)``, three whole numbers; how it was made
        kept. Its digests do not move: a layout's lines count from its own
        corner."""
        self._composable()
        shift = _cell((across, up, out),
                      f"how far circuit {self._name!r} moves")
        made = _shifted(self, shift, name=self._name)
        return made._copy(provenance=self._provenance)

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
        level either sets. Named ``" + "`` and the members' names unless
        ``name`` is given; made by :class:`Joined`, which says it is a
        layout of its own: its members' verdicts are not its own.

        Refused (``NBTError``, each naming the members): two members putting
        different things in one cell; a member's cell another keeps clear;
        two ports or two nets of one name (rename one with
        :meth:`relabeled`); a meeting naming a port no member has, pairing
        kinds that do not meet, ports not face to face in adjacent cells, or
        one in port met twice; nets that cannot be told apart at a meeting;
        and a net starting at an in port whose out port is on no net, which
        nothing declared would feed. A member that is no Circuit is a
        ``TypeError``."""
        self._composable()
        members = (self,) + others
        for member in others:
            if not isinstance(member, Circuit):
                raise TypeError(f"a circuit is joined with other Circuit "
                                f"values, and {member!r} is not one")
            member._composable()
        name = _named(" + ".join(member._name for member in members)
                      if name is None else name)
        held: dict = {}
        for member in members:
            for part in member._parts:
                for cell, state in part.cells.items():
                    found = held.get(cell)
                    if found is None:
                        held[cell] = (state, part, member)
                    elif found[0] != state:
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
                    if kind is not None:
                        noun = _noun(member._owner(cell), member._blocks[cell])
                        raise NBTError(f"circuit {name!r} cannot be made: "
                                       f"{member._name!r} puts {noun} at "
                                       f"{cell}, which {other._name!r} keeps "
                                       f"clear for {kind}")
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
        pairs = _meetings(connect, ports, name)
        merged = _merged_nets({label: net for label, (net, _) in nets.items()},
                              pairs, ports, name)
        met = {label for pair in pairs for label in pair}
        made = Circuit(
            [part for member in members for part in member._parts], name=name,
            ports=[port for label, (port, _) in ports.items()
                   if label not in met],
            nets=list(merged.values()), volume=volume)
        return made._copy(provenance=Joined(members, pairs))

    def tiled(self, count: int, step, *, chain=None,
              name: str | None = None) -> "Circuit":
        """``count`` copies of this circuit, copy ``k`` moved by ``k *
        step`` and its ports and nets named ``name[k]``, joined
        (:meth:`joined`): ``chain`` (``{out port: in port}`` of this
        circuit) meets copy ``k``'s out port to copy ``k + 1``'s in port.
        Named ``"{name} x{count}"`` unless ``name`` is given; made by
        :class:`Tiled`, whose unit, count, step and chain say which counts
        the game must have run for the tiling to be one it ran.

        ``count`` is a whole number, 1 or more; ``step`` three whole
        numbers, not all 0; ``chain`` names ports of this circuit. Copies
        that overlap with different things are refused by the join, as is
        a chain whose ports do not meet face to face."""
        self._composable()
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

    def relabeled(self, *, ports=None, nets=None) -> "Circuit":
        """This circuit with its ports and nets renamed, each by ``{old:
        new}``; a net holds cells, so a port's new name changes no net.
        Refused: an old name the circuit does not have, two old names
        renamed to one, and a new name another port or net keeps (two names
        may swap)."""
        self._composable()
        port_names = _renames(ports, self._ports, "port", self._name)
        net_names = _renames(nets, {net.name: net for net in self._nets},
                             "net", self._name)
        made = Circuit(
            self._parts, name=self._name,
            ports=[port._replace(name=port_names.get(port.name, port.name))
                   for port in self._ports.values()],
            nets=[net._replace(name=net_names.get(net.name, net.name))
                  for net in self._nets],
            volume=dict(self._volume))
        return made._copy(provenance=self._provenance)

    # -- schematics ----------------------------------------------------------

    def to_schematic(self, data_version: int, *, void: bool = False,
                     within=None) -> Schematic:
        """This circuit as a :class:`~heaton_voxel.schem.Schematic` stamped
        ``data_version``: the box of its cells and volume -- :meth:`bounds`
        unplaced, :meth:`box` placed -- with each cell's state, each volume
        cell ``minecraft:air`` (``minecraft:structure_void`` with
        ``void=True``), and every other cell of the box
        ``minecraft:structure_void``, which a paste and the game's structure
        placement leave as the world has it. Cells are set in ``(y, z, x)``
        order, so the palette is the layout's alone and two equal circuits
        give the same file.

        Its ``offset`` is the box's low corner less the floor block under
        local ``(0, 0, 0)`` -- the frame's origin placed, ``(0, 0, 0)``
        unplaced -- so ``Builder.stamp(s, at)`` and ``import_schem(s, at,
        anchor="origin")`` lay what ``self.at(*at)`` places, and a placed
        circuit's schematic stamped at its frame's origin lays the circuit
        where it is placed. Its metadata is the circuit's intent, under
        ``HeatonVoxel``: kind ``circuit``, the layout format, its name, the
        digest of the layout the schematic holds, the schematic's size and
        offset, and the casing, volume, ports and nets in the schematic's
        own terms -- a schematic cell ``(x, y, z)`` is local ``(offset_x +
        x, offset_y + y - 1, offset_z + z)`` -- which
        :meth:`from_schematic` reads back while the cells and offset are
        still the ones written.

        ``within``, two corners of a world box, keeps only a placed
        circuit's cells and volume inside it, the schematic's box tight to
        them and no metadata: a paste of one chunk's share. Refused
        (``NBTError``): a DataVersion that is no whole number, or one older
        than 1.18 (the schematic's own refusal); ``void`` other than True
        or False; ``within`` on a circuit not placed, or holding nothing of
        it."""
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
            cells = {(a, u + 1, o): state
                     for (a, u, o), state in self._blocks.items()}
            space = {(a, u + 1, o): kind
                     for (a, u, o), kind in self._volume.items()}
        else:
            origin = self._frame.origin
            cells = dict(self._memo["world"])
            space = dict(self._memo["world_volume"])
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
            if not cells and not space:
                raise NBTError(f"within={within!r} holds nothing of circuit "
                               f"{self._name!r}")
        (x0, y0, z0), (x1, y1, z1) = _span(list(cells) + list(space))
        made = Schematic.new(x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1,
                             data_version, fill=STRUCTURE_VOID)
        for cell in sorted([*cells, *space], key=_yzx):
            state = cells.get(cell)
            if state is None:
                if void:
                    continue
                state = _CLEARED
            made.set_block(cell[0] - x0, cell[1] - y0, cell[2] - z0, state)
        made.offset = (x0 - origin[0], y0 - origin[1], z0 - origin[2])
        if within is None:
            made.metadata = TagCompound({
                _METADATA: self._intent_tag(made.size, made.offset, origin)})
        return made

    def _intent_tag(self, size, offset, origin) -> TagCompound:
        """The ``HeatonVoxel`` compound of this circuit's schematic: its
        casing, volume, ports and nets in the schematic's own terms, the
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
            ports.append(entry)
        nets = []
        for net in self._nets:
            entry = TagCompound({
                "Name": TagString(net.name),
                "Sources": _cell_list(sorted(map(put, net.sources))),
                "Sinks": _cell_list(sorted(map(put, net.sinks)))})
            if net.level is not None:
                entry["Level"] = TagInt(net.level)
            nets.append(entry)
        volume = sorted(((put(cell), kind)
                         for cell, kind in self._volume.items()),
                        key=lambda item: _yzx(item[0]))
        return TagCompound({
            "Kind": TagString("circuit"),
            "Format": TagInt(LAYOUT_FORMAT),
            "Name": TagString(self._name),
            "Layout": TagString(self.placed_digest()),
            "Size": TagIntArray(list(size)),
            "Offset": TagIntArray(list(offset)),
            "Casing": _cell_list(sorted(map(put, self._casing), key=_yzx)),
            "Volume": _compounds(
                TagCompound({"Pos": TagIntArray(list(cell)),
                             "Kind": TagString(kind)})
                for cell, kind in volume),
            "Ports": _compounds(ports),
            "Nets": _compounds(nets),
        })

    @classmethod
    def from_schematic(cls, schematic, *, name: str | None = None,
                       intent: bool = True) -> "Circuit":
        """The circuit a :class:`~heaton_voxel.schem.Schematic` holds,
        unplaced, in the schematic's own frame: a schematic cell ``(x, y,
        z)`` is local ``(offset_x + x, offset_y + y - 1, offset_z + z)``, so
        its origin is the floor block under local ``(0, 0, 0)``. Every cell
        that is no structure void is read: an air as a volume cell kept
        ``"clear"``, any other state as the part it is (a state no
        constructor names kept as found), and the circuit settled over them.

        With ``intent`` (the default), a schematic :meth:`to_schematic`
        wrote gives its intent back -- name, casing, volume kinds, ports and
        nets -- once its cells, size and offset are checked to be the ones
        written: a schematic turned or edited since keeps metadata that no
        longer says it, and is refused naming both layouts. (A schematic
        symmetric under a turn about its own origin keeps its digest and its
        offset, and then its ports' faces are the ones before the turn.)
        ``intent=False`` reads the cells alone, as it does a schematic
        another tool wrote or a structure file, which carries no metadata.
        ``name`` names the circuit, over the metadata's. Made by
        :class:`Found`: ``"a schematic"``, or ``"a structure file"``, and
        what of the intent came with it.

        Refused (:class:`~heaton_voxel.craft.errors.Refused`, every fault):
        a block entity or an entity, which a circuit carries from phase 2;
        a block that keeps one standing with none stored, which the game
        makes it the first time something asks the level for it or changes
        its state, and a moving piston with none, which the game never
        makes it, so it moves nothing; a dust that stands other than the
        wire rule derives over the schematic's cells;
        and with ``intent``, metadata whose layout, size or offset is not
        the schematic's, or that is malformed or says something its cells do
        not hold -- a name, a volume kind, a port or a net no circuit of
        those cells takes among it. A block the game lacks is an
        :class:`~heaton_voxel.craft.errors.IllegalBlock`; a ``name`` that
        names no circuit, an ``NBTError``; anything but a Schematic, a
        ``TypeError``."""
        if not isinstance(schematic, Schematic):
            raise TypeError(f"Circuit.from_schematic reads a "
                            f"heaton_voxel.schem.Schematic, not {schematic!r}")
        if not isinstance(intent, bool):
            raise NBTError(f"intent= is True or False, not {intent!r}")
        if name is not None:
            _named(name)
        source = ("a structure file" if schematic.source_format == "structure"
                  else "a schematic")
        faults = _contents_faults(schematic.block_entities,
                                  schematic.entities, lambda cell: tuple(cell))
        ox, oy, oz = schematic.offset
        width, height, length = schematic.size
        found: dict = {}
        clear: dict = {}
        for y in range(height):
            for z in range(length):
                for x in range(width):
                    state = schematic.get_block(x, y, z)
                    if state.name == STRUCTURE_VOID:
                        continue
                    cell = (ox + x, oy + y - 1, oz + z)
                    if _empty(state):
                        clear[cell] = "clear"
                        continue
                    state = check_state(state).canonical()
                    if block_entity_of(state.name) is not None:
                        if (x, y, z) not in schematic.block_entities:
                            faults.append(_keeper_fault(state, (x, y, z)))
                        continue
                    found[cell] = state
        _refuse_read(faults, source)
        parts = _unstuck([_inferred(cell, state)
                          for cell, state in found.items()])
        meta = _intent_of(schematic) if intent else None
        taken: tuple = ()
        if meta is None:
            made = Circuit(parts, name=source if name is None else name,
                           volume=clear)
        else:
            told = _told(meta)
            bare = Circuit(parts, name=source)
            said = [f"layout {told['layout']}"]
            held = [f"layout {bare.layout_digest()}"]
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
            plain = {part.at: part for part in parts if part.kind == "block"}
            casing = set()
            for cell in told["casing"]:
                if cell not in plain:
                    _refuse_intent(f"marks {cell} casing, which holds no "
                                   f"plain block of the schematic")
                casing.add(cell)
            parts = [Part.block(part.at, part.intent["block"], casing=True)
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
            # kind, a port or a net.
            try:
                made = Circuit(parts,
                               name=told["name"] if name is None else name,
                               ports=told["ports"], nets=told["nets"],
                               volume=told["volume"])
            except Refused:
                raise
            except NBTError as error:
                _refuse_intent(f"makes no circuit of its cells: {error}")
            taken = tuple(word for word, came in (
                ("name", name is None), ("casing", told["casing"]),
                ("volume", told["volume"]), ("ports", told["ports"]),
                ("nets", told["nets"])) if came)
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

        Refused (:class:`~heaton_voxel.craft.errors.Refused`, every fault):
        a block entity or an entity in the box, which a circuit carries from
        phase 2; a block that keeps one standing with none stored, which the
        game makes it the first time something asks the level for it or
        changes its state, and a moving piston with none, which the game
        never makes it, so it moves nothing; a structure void standing in
        the world; and a dust the replay finds. A box reaching a chunk not
        generated or not readable is the ``NBTError`` of
        :meth:`~heaton_voxel.schem.Schematic.from_save`, and one the game
        has not finished generating an ``NBTError`` too; a block the game
        lacks, a renamed one included, an
        :class:`~heaton_voxel.craft.errors.IllegalBlock`."""
        low, high = _corners(corner1, corner2, "the box read")
        if frame is None:
            frame = Frame((low[0], low[1] - 1, low[2]))
        elif not isinstance(frame, Frame):
            raise NBTError(f"a circuit is read in a craft.geometry.Frame, not "
                           f"{frame!r}")
        schematic = Schematic.from_save(save, low, high, entities=True,
                                        dimension=dimension)
        dim = save.dimension(dimension)
        for chunk_x in range(low[0] >> 4, (high[0] >> 4) + 1):
            for chunk_z in range(low[2] >> 4, (high[2] >> 4) + 1):
                accessor = dim.blocks(chunk_x, chunk_z)
                if accessor is not None and not accessor.finished:
                    raise NBTError(f"chunk ({chunk_x}, {chunk_z}) in the box "
                                   f"{low}..{high} is one the game has not "
                                   f"finished generating, whose blocks are "
                                   f"no machine")
        box = f"the world box {low}..{high}"
        faults = _contents_faults(
            schematic.block_entities, schematic.entities,
            lambda cell: tuple(value + corner
                               for value, corner in zip(cell, low)))
        found: dict = {}
        width, height, length = schematic.size
        for y in range(height):
            for z in range(length):
                for x in range(width):
                    state = schematic.get_block(x, y, z)
                    world = (low[0] + x, low[1] + y, low[2] + z)
                    if state.name == STRUCTURE_VOID:
                        faults.append(f"{world} holds {STRUCTURE_VOID}, which "
                                      f"stands in no machine: a structure "
                                      f"leaves a cell to the world by "
                                      f"leaving it out")
                        continue
                    if _empty(state):
                        continue
                    # As the game loads it: a chunk older than 26.3 keeps a
                    # state as it was written, and one this library wrote
                    # may leave a property at its default unsaid, which a
                    # turn would then leave unturned.
                    state = check_state(state).canonical()
                    if block_entity_of(state.name) is not None:
                        if (x, y, z) not in schematic.block_entities:
                            faults.append(_keeper_fault(state, world))
                        continue
                    cell = frame.local(world[0], world[1] - 1, world[2])
                    found[cell] = frame.unstate(state).canonical()
        _refuse_read(faults, box)
        parts = _unstuck([_inferred(cell, state)
                          for cell, state in found.items()])
        made = Circuit(parts, name=(f"read at {low}" if name is None
                                    else name))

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

    def layout_text(self) -> str:
        """The layout text of the rule's own cells (:mod:`.layout`): the
        same placed or unplaced."""
        return self._memoized("layout_text",
                              lambda: layout_text(self._blocks))

    def layout_digest(self) -> str:
        """The sha256 of :meth:`layout_text`, in hex: what a verdict is
        pinned to, the turn and hand it ran at beside it."""
        return self._memoized("layout_digest",
                              lambda: layout_digest(self._blocks))

    def placed_text(self) -> str:
        """The layout text of the layout as placed, every cell where the
        frame puts it and every state as it turns it; unplaced,
        :meth:`layout_text`."""
        if self._frame is None:
            return self.layout_text()
        return self._memoized("placed_text",
                              lambda: layout_text(dict(self._memo["world"])))

    def placed_digest(self) -> str:
        """The sha256 of :meth:`placed_text`, in hex: the same for any two
        placed circuits that put the same blocks in the same places
        relative to one another, whatever rule and frame made them."""
        if self._frame is None:
            return self.layout_digest()
        return self._memoized(
            "placed_digest", lambda: layout_digest(dict(self._memo["world"])))

    def class_text(self) -> str:
        """:meth:`layout_text` with its header ``heaton-voxel circuit
        class 1`` and each casing cell's state said as ``~`` and its
        :func:`casing_class`."""
        casing = self._casing

        def said(cell, state) -> str:
            if cell in casing:
                return "~" + casing_class(state)
            return state_text(state)

        return self._memoized("class_text", lambda: layout_text(
            self._blocks, header=_CLASS_HEADER, text=said))

    def class_digest(self) -> str:
        """The sha256 of :meth:`class_text`, in hex: unmoved by a casing
        swapped for another of its class."""
        return self._memoized("class_digest", lambda: hashlib.sha256(
            self.class_text().encode("utf-8")).hexdigest())

    # -- words ---------------------------------------------------------------

    def _owner(self, cell) -> Part:
        owners = self._memoized("owners", lambda: {
            spot: part for part in self._parts for spot in part.cells})
        return owners[cell]

    def _said(self, cell) -> str:
        """A cell said as the part in it: ``lever at (0, 0, 0)``."""
        part = self._owner(cell)
        if part.kind in ("block", "found"):
            word = _bare(self._blocks[cell].name)
        elif part.kind in ("button", "plate"):
            word = _bare(part.intent["block"])
        else:
            word = part.kind
        return f"{word} at {cell}"

    def _counts(self) -> str:
        """Each kind of part with a count, in :data:`PART_KINDS` order, a
        plain block by its id and whether it is casing."""
        shown = []
        blocks: dict = {}
        kinds: dict = {}
        for part in self._parts:
            kinds[part.kind] = kinds.get(part.kind, 0) + 1
            if part.kind == "block":
                key = (self._blocks[part.at].name, part.at in self._casing)
                blocks[key] = blocks.get(key, 0) + 1
        for kind in PART_KINDS:
            n = kinds.get(kind, 0)
            if not n:
                continue
            if kind == "block":
                for (block, casing), count in blocks.items():
                    shown.append(f"{count} {_bare(block)}"
                                 + (" (casing)" if casing else ""))
            elif kind == "dust":
                shown.append(f"{n} dust")
            elif kind == "found":
                shown.append(f"{n} as found")
            else:
                shown.append(_count(n, *_KIND_WORDS[kind]))
        return ", ".join(shown)

    def describe(self) -> str:
        """The circuit in words, one fact a line, no ``minecraft:``
        namespace: its size, its parts by kind, each part that is not a
        plain block or dust, its ports, nets and volume, each casing block
        a later earthwork takes without being told, how it was made, and
        its digests."""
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
        if not self._ports:
            lines.append("ports: none")
        else:
            lines.append("ports:")
            for port in self._ports.values():
                text = (f"  {port.name}: {port.kind} at {port.cell}, face "
                        f"{port.face}")
                if port.stand is not None:
                    text += f", stood at {port.stand}"
                lines.append(text)
        if not self._nets:
            lines.append("nets: none")
        else:
            lines.append("nets:")
            for net in self._nets:
                text = (f"  {net.name}: "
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
        digests = (f"layout {self.layout_digest()[:12]}, class "
                   f"{self.class_digest()[:12]}")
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
        ``z`` of its :meth:`box` -- its volume's columns included. Placed,
        it is drawn in world cells; not placed, in its own, ``x``, ``y``
        and ``z`` being ``a``, ``u`` and ``o``, as if it stood on the floor
        block ``(0, -1, 0)`` unturned. ``up=0`` is the row its feet stand
        in and ``up=-1`` its floor course; ``mode`` (``"kind"``,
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
        return machine_text(PlanView.of(placed.world_cells()), y,
                            (x0, y, z0), (x1, y, z1), mode=mode,
                            legend=legend)

    def __repr__(self) -> str:
        where = "" if self._frame is None else f" on {self._frame!r}"
        return (f"<Circuit {self._name!r}: "
                f"{_count(len(self._blocks), 'block')}, "
                f"{_count(len(self._ports), 'port')}, "
                f"{_count(len(self._nets), 'net')}{where}>")

    # -- checking it against a world -----------------------------------------

    def verify(self, save, *, overlay=None, dimension=None, at_rest=False,
               signals=False) -> list[str]:
        """Every reason this placed circuit does not stand as its rule
        says, as readable complaints, against ``save`` -- or, with
        ``overlay`` (``{cell: block}``, any form ``read_overlay`` reads),
        against that plan laid over it -- as ``Railway.verify`` answers.

        Each cell of :meth:`world_cells` must hold the block planned there:
        with ``at_rest=True`` the same state but for the properties a block
        update derives and a door's play (``_same_crown``), and with
        ``at_rest=False`` but also for the properties the game changes
        while a machine runs (``_same_standing`` with
        ``standing.played``); a cell with nothing to read is a complaint of
        its own. A cell whose block holds a block entity must hold one of
        its type; every :meth:`world_volume` cell must be empty and every
        :meth:`world_expects` cell hold what it expects; a piston base, arm
        or moving piston is the complaint that motion is not judged yet;
        and with ``signals=True`` every fault of the signal check over the
        world (and ``overlay``) is one, and every aspect it did not judge
        is one too, as "not judged: ...".

        Complaints come in a total order: cells sorted, then volume,
        expects and signals. An empty list says the cells stand as the
        rule says, and nothing of what the machine does when a control is
        used: that is the game's to answer. An unplaced circuit is an
        ``NBTError``."""
        from .standing import verify
        return verify(self, save, overlay=overlay, dimension=dimension,
                      at_rest=at_rest, signals=signals)


def _rebuilt_circuit(parts, name, ports, nets, volume, frame,
                     provenance) -> Circuit:
    """A circuit rebuilt through its constructor, then placed by its frame
    and given its provenance, which is how one unpickles."""
    made = Circuit(parts, name=name, ports=ports, nets=nets, volume=volume)
    return made._copy(frame=frame, provenance=provenance)
