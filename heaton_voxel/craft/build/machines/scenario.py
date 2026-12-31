"""Scenarios: what the game is asked about a machine, and how its answers
are looked up.

The game's own test server is the oracle for whether a machine behaves:
``tools/probe_machines.py`` places a layout, gives it the steps of a
:class:`Scenario` and vendors what the game did as a verdict. This module
is that loop's vocabulary, with no game and no world in it:

* **steps and scenarios** -- the stimuli (:class:`Use`, :class:`Press`,
  :class:`Pulse`, :class:`Drop`, :class:`SetTime`, :class:`Put`,
  :class:`Grow`), the holds
  (:class:`Wait`, :class:`Wake`) and the observations (:class:`Snapshot`,
  :class:`Expect`, :class:`Unchanged`, :class:`WaitUntil`, :class:`Delay`,
  :class:`Sample`, :class:`Holds`, :class:`Lying`, :class:`Still`), as
  immutable values
  that write themselves as JSON and digest to the same hex on every
  platform, and a rig's neutral steps compiled into them
  (:func:`compile_rig_steps`);
* **cases** -- a layout and its scenarios turned through the eight turns
  and hands (:data:`FRAMES`), one :class:`Case` a frame and scenario, each
  pinned to the digest of the unturned layout (:func:`schematic_digest`,
  the one layout text ``layout.py`` writes), its blocks and what its block
  entities and entities hold;
* **hash classes** -- the default wire evaluator meets its neighbors in a
  ``HashSet<BlockPos>``'s order, which a site's position fixes, so a
  verdict says which sites it covers (:func:`hash_class`, :func:`covers`);
* **ticker order** -- a hopper acts when the game ticks its block entity,
  in an order a world sets as it loads a chunk and no site's hash fixes,
  so a layout where that order decides what happens is named
  (:func:`ticker_ordered`);
* **verdicts** -- what the game answered, looked up by pin and frame in the
  generated ``proven.py`` (:func:`verdict_for`) or read from a family
  fixture under ``fixtures/machines/`` (:func:`read_verdicts`,
  :func:`read_cases`), or from a bench file a session recorded for its own
  layout (:func:`read_local_verdicts`);
* :data:`NEVER_PLAY`, the properties that are the build, never play.

**Steps.** Each step is a value: equal and hashable by its fields, its
cells ``(x, y, z)`` tuples of whole numbers. Before :meth:`Scenario.resolved`
a port's name -- ``[a-z][a-z0-9_]*`` -- may stand for a cell.
``to_json()`` writes ``[op, params]``, and a parameter at its default is
left out (``Wake()`` is ``["wake", {}]``), so a later format can add a step
or a defaulted parameter without moving any digest; a default, once
written, never changes. Format 2 is format 1's steps and three more:
:class:`Put`, :class:`Holds` and :class:`Lying`; format 3 is format 2's and
:class:`Still`, which holds until no piston of the box is moving, and whose
snapshots taken at once after it are the scenario's poses
(:meth:`Scenario.poses`); format 4 is format 3's and :class:`Grow`, random
ticks for a box; format 5 is format 4's, sixteen steps more -- the
entities' (:class:`Spawn`, :class:`Present`, :class:`Entities`,
:class:`Follow`, :class:`Discard`), a player's (:class:`Stand`,
:class:`Hurt`, :class:`UseItem`, :class:`Ride`, :class:`Effect`,
:class:`Raid`), the world's (:class:`Place`, :class:`Biome`,
:class:`Structure`), the clock's (:class:`AwaitClock`) and one read
(:class:`Read`) -- and new keywords on old steps, each at its default
leaving the step's JSON as it was: a range (``at_least``, ``at_most``) on
:class:`Holds` and :class:`Lying`, a keyed entity's container on
:class:`Holds` (``entity=``), the entities on :class:`Snapshot`,
:class:`Still` and :class:`Unchanged`, an ``until`` state on
:class:`Grow`, and ``since="step"`` on :class:`Expect`,
:class:`WaitUntil`, :class:`Holds` and :class:`Lying`. Every item a step
names is held by the item checks (``craft.iteminfo``) and kept as the
whole id they give back, a bare name being minecraft's. No op is
reserved any more: ``spawn`` and ``player`` are :class:`Spawn` and
:class:`Stand`.

**A scenario's plan** (:class:`Plan`) says what the case needs of the
bench beside its steps: the environment it runs in, its dimension, the
reach past its box its new steps may name, whether it may hold an
explosive, the entity types the end sweep may find fresh and the
containment findings it is built to meet. Three more are derived, never
stated: :attr:`Scenario.entities` (a step compiling to an op or keyword of
:data:`ENTITY_OPS`, or an explosive plan), :attr:`Scenario.clock` (an
:class:`AwaitClock`, or the ``turning`` environment) and
:attr:`Scenario.players` (a :class:`Stand`). A plan turns with nothing,
since it holds no cell.

===============  ============  ============================================
step             op            what it does
===============  ============  ============================================
``Use``          use           pull the lever at ``at``; a stimulus
``Press``        press         press the button at ``at``; a stimulus
``Drop``         drop          ``count`` of ``item``, a stack at most, at
                               rest at the cell's center; a stimulus, and
                               the case is judged on its expectations alone
``Pulse``        pulse         a redstone block at ``at`` for ``ticks``,
                               then what stood there put back; a stimulus
``SetTime``      time          the overworld clock set; a stimulus,
                               and outside the bench only as step 0
``Put``          put           ``count`` of ``item`` into slot ``slot`` of
                               the container at ``at``, as a player puts
                               them; a stimulus
``Wait``         wait          hold the steps ``ticks`` ticks
``Wake``         wake          one update for every cell of the box, then
                               ``settle`` ticks watched; holds when exactly
                               ``changes`` cells changed, a cell counting
                               for its state or for a block entity neither
                               a container nor ticked by its block
``Snapshot``     snapshot      every state and block entity of the box
``Expect``       expect        the cell holds ``block`` and ``props`` now,
                               or by ``within`` ticks after the last
                               stimulus; named, a measure
``Unchanged``    expect        every state of the box (and block entity,
                               asked) as snapshot ``since`` held it
``WaitUntil``    wait_until    hold until the cell holds them, or
                               ``timeout`` ticks after the last stimulus;
                               a measure, never an assertion
``Delay``        delay         after the last stimulus, ``then`` first
                               holds exactly ``ticks`` after ``first``
                               first holds; named, a measure
``Sample``       sample        those cells recorded every ``every`` ticks,
                               in the background
``Holds``        holds         the container at ``at`` holds exactly
                               ``count`` of ``item`` (of every item, for
                               None) now, or by ``within`` ticks after the
                               last stimulus; named, a measure
``Lying``        lying         the item entities in a box of cells hold
                               exactly ``count`` of ``item``, as ``Holds``
                               asks of a container; named, a measure
``Still``        still         hold until no cell of the box holds a moving
                               piston and no scheduled tick is pending in
                               it, two readings running, or ``timeout``
                               ticks after the last stimulus; an
                               assertion, and named, a measure
``Grow``         random_tick   every cell of a box that ticks at random
                               given a random tick once a game tick, for
                               ``ticks`` or ``until`` a cell holds a
                               block, in the background; a stimulus, and
                               the case is judged on its expectations alone
``Spawn``        spawn         ``count`` entities of a tag made at a cell
                               and keyed ``spawned:<name>``; a stimulus
``Present``      present       the entities in a box counted, exactly or
                               in a range, at once or by ``within`` ticks
                               after the step; named, a measure
``Entities``     entities      the entities in a box counted and recorded,
                               never judged
``Follow``       follow        one keyed entity recorded every ``every``
                               ticks, in the background, its brain's
                               bits judged by ``expect``
``Discard``      discard       the entities in a box taken away; a stimulus
``Stand``        player        the copy's one player stood at a cell;
                               setup, before the wake
``Hurt``         hurt          the entities in a box hurt; a stimulus
``UseItem``      use_item      the player uses an item at a cell; a
                               stimulus
``Ride``         ride          the player rides a keyed entity; a stimulus
``Effect``       effect        an effect given the player; a stimulus
``Raid``         raid          a raid begun at a cell; a stimulus
``Place``        place         a block state placed with a full update; a
                               stimulus
``Biome``        biome         a box filled with a biome; setup; with
                               ``expect``, the cells it sets judged
``Structure``    structure     a structure's start laid over a box; setup
``AwaitClock``   await_clock   hold until the clock reads ``at_least``, or
                               ``within`` ticks after the step; named, a
                               measure
``Read``         read          one read the driver records -- a fluid, a
                               biome, a raid, the player, the mobs that
                               spawn at a cell -- and what it must hold
===============  ============  ============================================

**A scenario's digest** is the hex sha256 of ``b"heaton-voxel scenario
1\\n"`` and the canonical JSON of ``{"steps": [...]}`` (keys sorted, no
spaces, ASCII): the scenario's own name is not in it, so renaming one
reruns nothing, while a step's name is, since it names an observation. The
header has said ``scenario 1`` since format 1, and formats 2, 3, 4 and 5
only add steps and defaulted parameters, so no scenario written in an
earlier format's steps digests otherwise. A plan that is not the default
appends ``\\nplan `` and the canonical JSON of its fields that are not at
their defaults; a scenario with the default plan digests as it always
did.

**Cases.** :func:`compile_cases` turns a layout schematic and its
scenarios through each frame -- the layout flipped along x when mirrored,
then rotated a quarter turn clockwise per quarter of the facing (south 0,
west 1, north 2, east 3), the lower tier's flip-then-rotate, which
``geometry.Frame`` holds equal to a frame's turn, its block entities and
entities turning with it -- and maps every cell and every property
mapping the scenarios name with it (:meth:`Scenario.mapped`). A circuit is
turned through its own ``turned`` by the probe instead
(``probe_machines.compile_circuit_cases``), which maps the scenarios
through the same :meth:`Scenario.mapped`. A put or a count is made of a
container of the layout, so a case refuses one at any other cell.

**Contents.** A layout's block entities and entities are pinned by what
they hold, read as the game reads them (``craft.contents``:
``Contents.read`` and ``Occupant.read`` at the schematic's DataVersion):
each line of the layout text a block entity's kind and canonical text, or
an entity's kind, the side a frame or a painting hangs on and its
canonical text. So a
pin says what a layout is meant to hold, never the bytes one game version
renders from it -- a verdict names the game that ran it -- and what the
game was handed is a digest of its own (:func:`rendering_digest`), which a
family fixture records for each case whose layout holds either. A block
entity or an entity that reads raw, or one stored at a DataVersion nothing
was read from the game at, is refused: no layout pins what nothing here
reads. So is a block that keeps a block entity with none stored, since
the game makes it a fresh one as it places the layout, which no pin
would say -- but a moving piston, which it makes none.

**Hash classes.** ``Vec3i.hashCode`` is ``(y + 31 z) 31 + x`` as a Java
int, and a 16-bucket ``HashMap`` puts a position in bucket ``(h ^ h >>>
16) & 15``: bits 0-3 of its hash xor bits 16-19. The hash is linear, so a
machine whose reference -- the low corner of its cells -- hashes to ``h``
meets every bucket order its cells can meet as a function of ``h mod
2**20``, its residue; and where no cell of its footprint (its cells' box
grown by one) carries across a multiple of ``2**16``, an interior site, as
a function of the 256 classes ``low + 16 * high``. A site whose footprint
crosses a carry is seamed, and in none of them (:func:`seamed_fraction`).
Only a layout holding dust or a piston reaches such a collection, so only
its verdicts depend on the site at all. A piston's ``moveBlocks`` keeps the
cells a travel vacates in a ``HashMap`` and walks them in its buckets'
order (:func:`map_order`), and since a push set is at most 12 cells
(``MAX_PUSH_DEPTH``) and such a map grows only at its 13th entry or at a
ninth in one bucket, its order is a function of the 16-bucket index alone,
which a site's class fixes -- at a seamed site, of its residue, for every
push set phase 3 writes (a line, or a carrier with one or two blocks), no
site putting more than two of a line's cells in one bucket.

**Verdicts.** A verdict aggregates one rule's scenarios at one turn and
hand: a pass only where every scenario's case passed. It names them in name
order, the one order a fixture keeps: its cases are sorted by rule, hand,
facing and scenario name, so the order a rule gave its scenarios in is not
in it. ``proven.VERDICTS``
is read when :func:`verdicts` or :func:`verdict_for` is called, never bound
at import, so a test may patch it.

Nothing here reads a world, and this module itself imports neither the
Builder, its world checks nor the signal model: the probe and the proof
lookup read it without them.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import AIR_BLOCKS, BlockState
from ....nbt import (NBTError, TagByteArray, TagCompound, TagIntArray, TagList,
                     TagLongArray, TagString)
from ....schem import (Schematic, directional_leftovers, properties_mirrored,
                       properties_rotated_cw)
from ....schem.structure import STRUCTURE_VOID
from ....snbt import parse_snbt, to_snbt
from ...block_facts import MAX_PUSH_DEPTH, block_entity_of, classes_of
from ...blockinfo import check_state
from ...contents import (Contents, Occupant, entity_version_fault, kind_of, noun,
                         version_fault)
from ...errors import IllegalBlock, IllegalItem
from ...geometry import COMPASS, turn
from ...iteminfo import check_entity, check_item, stack_size
from . import proven
from .layout import cells_box, layout_digest

__all__ = [
    "AwaitClock", "Biome", "Case", "CaseRecord", "DIMENSIONS", "Delay", "Discard",
    "Drop", "ENTITY_OPS", "ENVIRONMENT_NAMES", "EXPLOSIVES", "Effect", "Entities",
    "Expect", "FACINGS", "FIXTURE_FORMAT", "FOOTPRINT_LOW", "FRAMES", "Follow",
    "HashClass", "Holds", "Hurt", "INTERIOR_CLASSES", "LOCAL_FAMILY", "Lying",
    "MOB_CATEGORIES", "NEVER_PLAY", "POSITIONAL_BLOCKS", "Place", "Plan", "Present",
    "Press", "Pulse", "Raid", "Read", "Ride", "Grow", "Put", "SCENARIO_FORMAT",
    "Sample", "Scenario", "SetTime", "Snapshot", "Spawn", "Stand", "Step",
    "STIMULI", "Still", "Structure", "TRAVELS", "Unchanged", "Use", "UseItem",
    "Wait", "WaitUntil", "Wake",
    "bucket", "compile_cases", "compile_rig_steps", "covers",
    "failed_text", "fixture_cases", "fixture_verdicts", "hash_class",
    "layout_block_entities", "layout_cells", "layout_entities", "layout_explosives",
    "map_order",
    "nearest_interior", "pin_message", "position_hash", "read_cases",
    "read_local_verdicts", "read_verdicts", "rendering_digest",
    "schematic_digest", "seamed_fraction", "site_class", "ticker_ordered",
    "verdict_for", "verdicts", "wire_set_order",
]

#: The scenario format this module writes and reads: format 1's steps,
#: :class:`Put`, :class:`Holds` and :class:`Lying` (format 2),
#: :class:`Still` (format 3), :class:`Grow` (format 4), and the entities',
#: the player's, the world's and the clock's steps, the new keywords on
#: old steps and a scenario's :class:`Plan` (format 5). A format that only
#: adds steps or defaulted parameters moves no digest, since the digest's
#: header stays format 1's; a change to what a step already means is a new
#: format, and every verdict pinned to the old one reruns.
SCENARIO_FORMAT = 5

#: The words a fixture record's ``travels`` gives each travel it saw: one
#: extension or one retraction of the piston in a cell.
TRAVELS = ("extend", "retract")

#: What a scenario's digest is taken after: fixed since format 1, so a
#: format that adds a step moves no digest.
_DIGEST_HEADER = b"heaton-voxel scenario 1\n"

#: A scenario's, a snapshot's, a measure's and a port's name.
_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")

#: An item or block id, ``namespace:path``.
_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")

_HEX64 = re.compile(r"[0-9a-f]{64}\Z")

#: The longest any step holds the steps: 240,000 ticks, ten of the game's
#: days, the driver's ``MAX_TICKS`` -- one bound for every step, where
#: format 4 held each to 72,000.
_MAX_TICKS = 240000

#: The slots a :class:`Put` may name: the most any one block's container
#: has, a chest's, a barrel's or a shulker box's 27 (``block_facts``'
#: ``block_entity_of``, read off the jar).
_SLOTS = 27

#: The most items a :class:`Holds` or a :class:`Lying` counts: the bound the
#: bench's driver (``tools/gametest/Bench.java``) holds a ``holds`` or
#: ``loose`` condition's count to.
_MOST_ITEMS = 100000


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _cell(value, what: str) -> tuple[int, int, int]:
    """``value`` as a cell, three whole numbers, or an NBTError naming it."""
    if isinstance(value, (str, bytes)):
        raise NBTError(f"{what} is a cell, three whole numbers (x, y, z), "
                       f"not {value!r}")
    try:
        x, y, z = value
    except (TypeError, ValueError):
        raise NBTError(f"{what} is a cell, three whole numbers (x, y, z), "
                       f"not {value!r}") from None
    if not all(_whole(v) for v in (x, y, z)):
        raise NBTError(f"{what} is a cell, three whole numbers (x, y, z), "
                       f"not {value!r}")
    return (x, y, z)


def _place(value, what: str):
    """A cell, or a port's name standing for one until the scenario is
    resolved."""
    if isinstance(value, str):
        if not _NAME.match(value):
            raise NBTError(f"{what} is a cell (x, y, z) or a port's name "
                           f"([a-z][a-z0-9_]*), not {value!r}")
        return value
    return _cell(value, what)


def _ranged(value, low: int, high: int, what: str) -> int:
    if not _whole(value) or not low <= value <= high:
        raise NBTError(f"{what} is a whole number from {low} to {high}, "
                       f"not {value!r}")
    return value


def _named(value, what: str) -> str:
    if not isinstance(value, str) or not _NAME.match(value):
        raise NBTError(f"{what} is a name of the form [a-z][a-z0-9_]*, "
                       f"not {value!r}")
    return value


def _maybe_named(value, what: str):
    return None if value is None else _named(value, what)


def _an_id(value, what: str) -> str:
    if not isinstance(value, str) or not _ID.match(value):
        raise NBTError(f"{what} is an id of the form namespace:path, "
                       f"not {value!r}")
    return value


def _a_block(value, what: str) -> str:
    """``value`` as the whole id of a block the game has: an id of the form
    namespace:path (:func:`_an_id`, an NBTError otherwise), held to the
    generated registry by ``blockinfo.check_state`` -- an
    :class:`~heaton_voxel.craft.errors.IllegalBlock` naming the step and
    field first and the nearest real spellings, which the driver would
    otherwise refuse only inside a launched game."""
    value = _an_id(value, what)
    try:
        check_state(value)
    except IllegalBlock as refused:
        near = ", ".join(refused.suggestions)
        raise IllegalBlock(f"{what}: {value} is not a block the game has"
                           + (f"; nearest: {near}" if near else ""),
                           suggestions=refused.suggestions) from None
    return value


def _item(value, what: str) -> str:
    """``value`` held by the item checks (``iteminfo.check_item``) as the
    whole id of an item a stack can hold: a bare name is minecraft's, and
    what comes back is the whole id, which the step keeps and writes.

    Refused in the checks' own words, an
    :class:`~heaton_voxel.craft.errors.IllegalItem` with their kind and
    suggestions, its message naming the step and field first; a value that
    is no text, an NBTError."""
    if not isinstance(value, str):
        raise NBTError(f"{what} is an item's id, not {value!r}")
    try:
        return check_item(value)
    except IllegalItem as refused:
        raise IllegalItem(f"{what}: {refused}", refused.faults, kind=refused.kind,
                          suggestions=refused.suggestions) from None


def _stacked(count, item: str, what: str) -> int:
    """``count`` of ``item``: a whole number from 1 to as many as one stack
    of it holds (``iteminfo.stack_size``), or an NBTError naming the stack."""
    size = stack_size(item)
    if not _whole(count) or not 1 <= count <= size:
        raise NBTError(f"{what} is 1 to {size} for {item}, a stack of it "
                       f"holding {size}, not {count!r}")
    return count


def _props(value, what: str) -> tuple:
    """A props mapping as sorted ``(name, value)`` pairs, from a mapping or
    from pairs, every name and value a non-empty str and no name twice."""
    if isinstance(value, Mapping):
        pairs = list(value.items())
    elif isinstance(value, (str, bytes)):
        pairs = None
    else:
        try:
            pairs = [tuple(pair) for pair in value]
        except TypeError:
            pairs = None
        if pairs is not None and any(len(pair) != 2 for pair in pairs):
            pairs = None
    if pairs is None:
        raise NBTError(f"{what} is a mapping of property names to values, "
                       f"not {value!r}")
    seen = set()
    for key, given in pairs:
        if not (isinstance(key, str) and key and isinstance(given, str) and given):
            raise NBTError(f"{what} maps property names to values, each a "
                           f"non-empty str, and holds {key!r}: {given!r}")
        if key in seen:
            raise NBTError(f"{what} names the property {key!r} twice")
        seen.add(key)
    return tuple(sorted(pairs))


def _json_place(place):
    return place if isinstance(place, str) else list(place)


def _params(data, op: str, allowed: tuple, required: tuple) -> dict:
    """A step's params read from ``[op, params]``, refusing a name the
    step does not take in this format and one it needs that is missing."""
    params = data[1]
    if not isinstance(params, Mapping):
        raise NBTError(f"step {op!r}: its params are a JSON object, not {params!r}")
    unknown = sorted(set(params) - set(allowed))
    if unknown:
        raise NBTError(f"step {op!r} has no parameter {unknown[0]!r} in "
                       f"scenario format {SCENARIO_FORMAT}: it takes "
                       f"{', '.join(allowed)}")
    missing = [name for name in required if name not in params]
    if missing:
        raise NBTError(f"step {op!r} needs the parameter {missing[0]!r}")
    return dict(params)


# --------------------------------------------------------------------------
# Format 5's tables and the values its steps take
# --------------------------------------------------------------------------

#: The game's mob categories, ``MobCategory``'s eight in 26.4 (javap), by
#: the names the game gives them: what :class:`Read`'s ``mobs`` names, and
#: what an entity type ``category:<name>`` names in a :class:`Present`.
MOB_CATEGORIES = ("monster", "creature", "ambient", "axolotls",
                  "underground_water_creature", "water_creature", "water_ambient",
                  "misc")

#: The environments a :class:`Plan` may name, ``bench`` first: the names
#: ``tools/game_harness.py``'s ``ENVIRONMENTS`` gives, each on top of the
#: bench's own rules.
ENVIRONMENT_NAMES = ("bench", "night_spawn", "noon_spawn", "turning", "ticking",
                     "no_conversion")

#: The dimensions a :class:`Plan` may name, the overworld first.
DIMENSIONS = ("minecraft:overworld", "minecraft:the_nether", "minecraft:the_end")

#: The driver's ops that read or make entities, and so need its
#: ``"entities": true``: each op with the keywords of its step that do, an
#: empty set where the op itself does (``needsEntities`` in
#: ``tools/gametest/Bench.java``). A step compiling to any of them makes
#: its scenario's :attr:`Scenario.entities` true.
ENTITY_OPS = MappingProxyType({
    "count": frozenset(), "discard": frozenset(), "hurt": frozenset(),
    "ride": frozenset(), "spawn": frozenset(), "use_item": frozenset(),
    "player": frozenset(), "raid": frozenset(),
    "sample": frozenset({"entity"}), "snapshot": frozenset({"entities"}),
    "still": frozenset({"entities"}), "wait_until": frozenset({"entities", "entity"}),
    "watch": frozenset({"entities"}), "record": frozenset({"entity"}),
})

#: What explodes, as the driver lists it (``EXPLOSIVE_TYPES``,
#: ``EXPLOSIVE_BLOCKS``, ``EXPLOSIVE_ITEMS``): a :class:`Spawn` of an
#: entity type of ``types`` (its riders' too), a :class:`Place` of a block
#: of ``blocks`` and a :class:`UseItem` of an item of ``items`` need a
#: :class:`Plan` with ``explosive=True``; so do a :class:`Put` or a
#: :class:`Drop` of an item of ``items``, and a layout whose block entities
#: or entities hold one (:func:`layout_explosives`, which :class:`Case`
#: refuses): a dispenser makes primed TNT of ``tnt``, a TNT minecart of
#: ``tnt_minecart`` on a rail and a mob of a spawn egg, and a hopper may
#: carry a dropped or a put item into one. Written as bare names, each
#: minecraft's: the entity types and items are held to the game's
#: registries by ``tests/test_scenario_format5.py``, and all three lists to
#: the driver's by ``tests/test_bench_driver.py``.
EXPLOSIVES = MappingProxyType({
    kind: frozenset("minecraft:" + name for name in names)
    for kind, names in (
        ("types", ("tnt", "tnt_minecart", "creeper", "end_crystal", "wither",
                   "fireball", "wither_skull", "ghast")),
        ("blocks", ("tnt",)),
        ("items", ("tnt", "tnt_minecart", "end_crystal", "creeper_spawn_egg",
                   "ghast_spawn_egg", "wither_spawn_egg", "fire_charge")))})

#: The most entities a :class:`Present` counts: the driver's bound on an
#: entities condition's count.
_MOST_ENTITIES = 1000000

#: The furthest past its box a plan may reach: the driver's bound.
_MOST_REACH = 192

#: What may hurt an entity in a :class:`Hurt`.
_HURT_BY = ("player", "fall", "generic")

#: The flags a :class:`Follow` may record of a living entity.
_FOLLOW_FLAGS = ("panic", "sleeping")

#: The faces a :class:`UseItem` may click.
_FACES = ("down", "up", "north", "south", "west", "east")

#: What a window counts from: the last stimulus, or the step itself.
_SINCE = ("stimulus", "step")

#: A keyed entity: one the layout placed, ``placed:<x>,<y>,<z>:<type>``;
#: one a :class:`UseItem` made, ``used:<x>,<y>,<z>:<type>``, each a second
#: of one type in one cell ``#2`` and one bound again at a later tick
#: ``@<tick>``; or one a :class:`Spawn` made, ``spawned:<name>``, or
#: ``spawned:<name>:<i>`` of a count over one.
_CELL_KEY = re.compile(r"(placed|used):(-?[0-9]+),(-?[0-9]+),(-?[0-9]+):"
                       r"([a-z0-9_.-]+:[a-z0-9_./-]+)(#[2-9][0-9]*|#[1-9][0-9]+)?"
                       r"(@[0-9]+)?\Z")
_SPAWN_KEY = re.compile(r"spawned:([a-z][a-z0-9_]*)(?::([1-9][0-9]*))?\Z")


def _flag(value, what: str) -> bool:
    if not isinstance(value, bool):
        raise NBTError(f"{what} is True or False, not {value!r}")
    return value


def _since(value, what: str) -> str:
    if value not in _SINCE:
        raise NBTError(f"{what} is 'stimulus' (the last stimulus, the default) or "
                       f"'step' (the step itself), not {value!r}")
    return value


def _windowed(since, within: int, what: str) -> str:
    """An observation's ``since``, held to its window: an observation read
    at once (``within=0``) has none to count, so takes the default alone."""
    since = _since(since, f"{what}: since")
    if since == "step" and within == 0:
        raise NBTError(f"{what}: since='step' counts a window from the step, and "
                       f"one read at once (within=0) has no window")
    return since


def _json_text(value) -> str:
    """``value``'s canonical JSON: keys sorted, no spaces, ASCII."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _key(value, what: str) -> str:
    """``value`` as a keyed entity's key (:data:`_CELL_KEY`,
    :data:`_SPAWN_KEY`), or an NBTError naming it."""
    if not isinstance(value, str) or not (_CELL_KEY.match(value)
                                          or _SPAWN_KEY.match(value)):
        raise NBTError(f"{what} is a keyed entity's key -- placed:<x>,<y>,<z>:<type>, "
                       f"used:<x>,<y>,<z>:<type> or spawned:<name>[:<i>] -- not "
                       f"{value!r}")
    return value


def _mapped_key(key: str, cell) -> str:
    """A key turned with its scenario: a placed or used key's cell through
    ``cell``, a spawned key as it is."""
    found = _CELL_KEY.match(key)
    if found is None:
        return key
    kind, x, y, z, kind_id, second, rebound = found.groups()
    mx, my, mz = cell((int(x), int(y), int(z)))
    return f"{kind}:{mx},{my},{mz}:{kind_id}{second or ''}{rebound or ''}"


def _entity_type(value, what: str, *, anything: bool = True) -> str:
    """An entity type as a step names one: an id the game saves
    (``iteminfo.check_entity``, a bare name being minecraft's), a ``#tag``
    of the form ``#namespace:path``, ``category:<name>`` of
    :data:`MOB_CATEGORIES`, or ``*`` for any, where ``anything``."""
    if not isinstance(value, str):
        raise NBTError(f"{what} is an entity type, not {value!r}")
    if value == "*":
        if anything:
            return value
        raise NBTError(f"{what} names entity types, and '*' names them all")
    if value.startswith("category:"):
        name = value[len("category:"):]
        if name not in MOB_CATEGORIES:
            raise NBTError(f"{what}: {value} names a mob category the game lacks: "
                           f"it has {', '.join(MOB_CATEGORIES)}")
        return value
    if value.startswith("#"):
        _an_id(value[1:], f"{what}'s tag")
        return value
    try:
        return check_entity(value)
    except IllegalItem as refused:
        raise IllegalItem(f"{what}: {refused}", refused.faults, kind=refused.kind,
                          suggestions=refused.suggestions) from None
    except TypeError:
        raise NBTError(f"{what} is an entity type, not {value!r}") from None


def _corners(low, high, what: str) -> tuple:
    """Two corners as a box's low and high, each a cell or a port's name;
    while either is a port's name the two are kept as given."""
    low = _place(low, f"{what}: low")
    high = _place(high, f"{what}: high")
    if not isinstance(low, str) and not isinstance(high, str):
        low, high = tuple(map(min, low, high)), tuple(map(max, low, high))
    return low, high


def _number(value, what: str) -> float | int:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value)):
        raise NBTError(f"{what} is a number, not {value!r}")
    return value


def _range(count, at_least, at_most, most: int, what: str) -> tuple:
    """``(count, at_least, at_most)``: a count, or a range of one or both
    bounds, never both a count and a range; each 0 to ``most``."""
    if count is not None and (at_least is not None or at_most is not None):
        raise NBTError(f"{what} asks a count or a range (at_least, at_most), "
                       f"never both")
    if count is None and at_least is None and at_most is None:
        raise NBTError(f"{what} asks nothing: give it a count, or at_least, at_most "
                       f"or both")
    count = None if count is None else _ranged(count, 0, most, f"{what}: count")
    at_least = None if at_least is None else _ranged(at_least, 0, most, f"{what}: at_least")
    at_most = None if at_most is None else _ranged(at_most, 0, most, f"{what}: at_most")
    if at_least is not None and at_most is not None and at_least > at_most:
        raise NBTError(f"{what}: at_least is {at_least} and at_most {at_most}, a "
                       f"range nothing is in")
    return count, at_least, at_most


def _names(values, what: str, check) -> tuple:
    """A sequence of names, each held by ``check``, none twice, kept in its
    order."""
    if isinstance(values, (str, bytes, Mapping)):
        raise NBTError(f"{what} is a sequence, not {values!r}")
    try:
        given = list(values)
    except TypeError:
        raise NBTError(f"{what} is a sequence, not {values!r}") from None
    out = tuple(check(value, f"{what}: an entry") for value in given)
    if len(set(out)) != len(out):
        raise NBTError(f"{what} names one entry twice: {list(out)}")
    return out


def _path(value, what: str) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise NBTError(f"{what} is a path, a non-empty str, not {value!r}")
    return value


def _predicate(value, what: str):
    """What an nbt path or a read's path must hold: a value (a str, a whole
    number, a number or True or False), ``{"present": bool}``, or one or
    both of ``{"at_least": n, "at_most": n}``. As canonical JSON's value."""
    if isinstance(value, (str, bool, int, float)) and not (
            isinstance(value, float) and not math.isfinite(value)):
        return value
    if not isinstance(value, Mapping) or not value:
        raise NBTError(f"{what} is a value, {{'present': True or False}} or "
                       f"{{'at_least': n, 'at_most': n}}, not {value!r}")
    keys = set(value)
    if keys == {"present"}:
        return {"present": _flag(value["present"], f"{what}: present")}
    if keys <= {"at_least", "at_most"}:
        return {key: _number(value[key], f"{what}: {key}") for key in sorted(keys)}
    raise NBTError(f"{what} asks present, or at_least and at_most, not "
                   f"{sorted(keys)}")


def _where(value, what: str):
    """A :class:`Present`'s ``where``: a mapping of ``key`` (a key),
    ``resting`` and ``baby`` (True or False) and ``nbt`` (paths to what
    each must hold), as canonical JSON; None or an empty mapping is none."""
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise NBTError(f"{what} is a mapping of key, resting, baby and nbt, not "
                       f"{value!r}")
    unknown = sorted(set(value) - {"key", "resting", "baby", "nbt"})
    if unknown:
        raise NBTError(f"{what} asks key, resting, baby and nbt, not {unknown[0]!r}")
    out: dict = {}
    if "key" in value:
        out["key"] = _key(value["key"], f"{what}: key")
    for flag in ("resting", "baby"):
        if flag in value:
            out[flag] = _flag(value[flag], f"{what}: {flag}")
    if "nbt" in value:
        paths = value["nbt"]
        if not isinstance(paths, Mapping) or not paths:
            raise NBTError(f"{what}: nbt maps paths to what each holds, not {paths!r}")
        out["nbt"] = {_path(path, f"{what}: an nbt path"):
                      _predicate(want, f"{what}: nbt {path}")
                      for path, want in paths.items()}
    return _json_text(out) if out else None


# --------------------------------------------------------------------------
# Steps
# --------------------------------------------------------------------------


class Step:
    """One step of a :class:`Scenario`: an immutable value, equal and
    hashable by its fields.

    ``to_json()`` writes ``[op, params]``, a parameter at its default left
    out; :meth:`from_json` reads one back, as this class or, called on
    :class:`Step` itself, as whichever step its op names.
    :attr:`stimulus` is true of the steps a machine is worked by.
    """

    __slots__ = ()

    #: The step's JSON op.
    op = ""
    #: Whether the step works the machine: the last one before an
    #: observation is what its window counts from.
    stimulus = False
    #: Field names, in constructor order.
    _fields: tuple = ()
    #: Whether its cells may lie within its plan's reach (format 5's steps)
    #: or only within the layout's box and its margin (every step before).
    _reaches = False
    #: Whether it acts through the copy's player, so needs a :class:`Stand`
    #: before it.
    _needs_player = False

    def _values(self) -> tuple:
        return tuple(getattr(self, "_" + name) for name in self._fields)

    def _set(self, **values) -> None:
        for name, value in values.items():
            object.__setattr__(self, "_" + name, value)

    def __setattr__(self, name, value):
        raise AttributeError(f"a {type(self).__name__} is immutable")

    def __delattr__(self, name):
        raise AttributeError(f"a {type(self).__name__} is immutable")

    def __eq__(self, other) -> bool:
        if not isinstance(other, Step):
            return NotImplemented
        return type(self) is type(other) and self._values() == other._values()

    def __hash__(self) -> int:
        return hash((type(self).__name__, self._values()))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return _step_from_json, (self.to_json(),)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({', '.join(self._repr_parts())})"

    def _repr_parts(self) -> list:
        return [repr(value) for value in self._values()]

    def to_json(self) -> list:
        """``[op, params]``, the parameters at their defaults left out and
        the keys sorted."""
        return [self.op, dict(sorted(self._params().items()))]

    def _params(self) -> dict:
        raise NotImplementedError

    @classmethod
    def from_json(cls, data) -> "Step":
        """The step ``[op, params]`` describes. Raises :class:`NBTError` for
        a reserved op (naming the phase that brings it), an op this format
        does not have, a parameter it does not take, a missing one, and any
        value the step's constructor refuses -- and, called on a subclass,
        for data describing another kind of step."""
        step = _step_from_json(data)
        if cls is not Step and not isinstance(step, cls):
            raise NBTError(f"{data!r} describes a {type(step).__name__}, "
                           f"not a {cls.__name__}")
        return step

    def cells(self) -> tuple:
        """Every cell (or port name) the step names, in field order."""
        return ()

    @property
    def measure(self):
        """The name of the measure the step records, or None."""
        return None

    def _mapped(self, cell, props) -> "Step":
        return self

    def _resolved(self, lookup) -> "Step":
        return self

    def _span(self) -> tuple[int, int]:
        """``(hold, background)``: the most ticks the step holds the steps,
        and the most it runs beside them."""
        return (0, 0)

    def _ops(self) -> tuple:
        """``((op, keywords), ...)``: the driver's ops the step compiles to,
        each with the keywords of its step that decide what it asks, by
        which :data:`ENTITY_OPS` is read."""
        return ((self.op, frozenset()),)

    def keys(self) -> tuple:
        """Every keyed entity's key the step names, in field order."""
        return ()


class _AtStep(Step):
    """A step at one cell."""

    __slots__ = ("_at",)
    _fields = ("at",)

    def __init__(self, at):
        self._set(at=_place(at, f"{type(self).__name__}: at"))

    @property
    def at(self):
        """The cell, or a port's name until resolved."""
        return self._at

    def _params(self) -> dict:
        return {"at": _json_place(self._at)}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at",), ("at",))
        return cls(params["at"])

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        return type(self)(cell(self._at))

    def _resolved(self, lookup):
        return type(self)(lookup(self._at))


class Use(_AtStep):
    """Pull the lever at ``at``. A stimulus. The game finding anything but a
    lever there is the case's failure, never the harness's: the machine may
    have moved it."""

    __slots__ = ()
    op = "use"
    stimulus = True


class Press(_AtStep):
    """Press the button at ``at``; it releases on its own scheduled tick. A
    stimulus; no button there is the case's failure, as for :class:`Use`."""

    __slots__ = ()
    op = "press"
    stimulus = True


class Drop(Step):
    """An item entity of ``count`` x ``item`` at rest at the center of
    ``at``. A stimulus, and a case that drops anything is judged on its
    expectations alone, never on identical traces.

    ``item`` is held by the item checks (``iteminfo.check_item``), which
    refuse an item the game lacks before the game is asked, and kept as the
    whole id they give back, a bare name being minecraft's; ``count`` is 1
    to as many as one stack of it holds (``iteminfo.stack_size``). An item
    of :data:`EXPLOSIVES` needs an explosive plan, since a hopper may carry
    it into a dispenser, which makes an explosive of it."""

    __slots__ = ("_at", "_item", "_count")
    op = "drop"
    stimulus = True
    _fields = ("at", "item", "count")

    def __init__(self, at, item, count=1):
        at = _place(at, "Drop: at")
        item = _item(item, "Drop: item")
        self._set(at=at, item=item, count=_stacked(count, item, "Drop: count"))

    at = property(lambda self: self._at, doc="The cell, or a port's name.")
    item = property(lambda self: self._item, doc="The item's whole id.")
    count = property(lambda self: self._count, doc="How many, 1 to a stack of it.")

    def _repr_parts(self) -> list:
        parts = [repr(self._at), repr(self._item)]
        if self._count != 1:
            parts.append(repr(self._count))
        return parts

    def _params(self) -> dict:
        params = {"at": _json_place(self._at), "item": self._item}
        if self._count != 1:
            params["count"] = self._count
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "count", "item"), ("at", "item"))
        return cls(params["at"], params["item"], params.get("count", 1))

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        return Drop(cell(self._at), self._item, self._count)

    def _resolved(self, lookup):
        return Drop(lookup(self._at), self._item, self._count)


class Put(Step):
    """A player's put: ``count`` of ``item`` into slot ``slot`` of the
    container at ``at``, made as ``Slot.set`` makes one -- the container's
    ``setItem``, then its ``setChanged``, which is what tells a comparator
    beside it (javap, 26.3). A stimulus.

    ``item`` is held by the item checks and kept as the whole id, as
    :class:`Drop`'s is; ``count`` is 1 to as many as one stack of it holds;
    ``slot`` is 0 to 26, the 27 slots of a chest, a barrel or a shulker box
    being the most any one block's container has (``block_facts``). The
    slot must be empty, or hold the same item with room for ``count`` more:
    a put the game cannot make -- no container there, a slot past its
    size, another item in it, more than it takes, an item it refuses --
    changes nothing and is the case's failure, never the harness's. An item
    of :data:`EXPLOSIVES` needs an explosive plan, whatever the container:
    a dispenser makes an explosive of it, and a hopper may carry it into
    one."""

    __slots__ = ("_at", "_item", "_count", "_slot")
    op = "put"
    stimulus = True
    _fields = ("at", "item", "count", "slot")

    def __init__(self, at, item, count=1, *, slot=0):
        at = _place(at, "Put: at")
        item = _item(item, "Put: item")
        self._set(at=at, item=item, count=_stacked(count, item, "Put: count"),
                  slot=_ranged(slot, 0, _SLOTS - 1, "Put: slot"))

    at = property(lambda self: self._at,
                  doc="The container's cell, or a port's name.")
    item = property(lambda self: self._item, doc="The item's whole id.")
    count = property(lambda self: self._count, doc="How many, 1 to a stack of it.")
    slot = property(lambda self: self._slot, doc="The slot, 0 to 26.")

    def _repr_parts(self) -> list:
        parts = [repr(self._at), repr(self._item)]
        if self._count != 1:
            parts.append(repr(self._count))
        if self._slot:
            parts.append(f"slot={self._slot!r}")
        return parts

    def _params(self) -> dict:
        params = {"at": _json_place(self._at), "item": self._item}
        if self._count != 1:
            params["count"] = self._count
        if self._slot:
            params["slot"] = self._slot
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "count", "item", "slot"), ("at", "item"))
        return cls(params["at"], params["item"], params.get("count", 1),
                   slot=params.get("slot", 0))

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        return Put(cell(self._at), self._item, self._count, slot=self._slot)

    def _resolved(self, lookup):
        return Put(lookup(self._at), self._item, self._count, slot=self._slot)


class Pulse(Step):
    """A redstone block at ``at`` for ``ticks`` ticks (1 to 1200), set with
    a full update, then what stood there put back with a full update. A
    stimulus; a block entity at ``at`` is the case's failure."""

    __slots__ = ("_at", "_ticks")
    op = "pulse"
    stimulus = True
    _fields = ("at", "ticks")

    def __init__(self, at, ticks):
        self._set(at=_place(at, "Pulse: at"),
                  ticks=_ranged(ticks, 1, 1200, "Pulse: ticks"))

    at = property(lambda self: self._at, doc="The cell, or a port's name.")
    ticks = property(lambda self: self._ticks, doc="How long, 1 to 1200.")

    def _params(self) -> dict:
        return {"at": _json_place(self._at), "ticks": self._ticks}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "ticks"), ("at", "ticks"))
        return cls(params["at"], params["ticks"])

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        return Pulse(cell(self._at), self._ticks)

    def _resolved(self, lookup):
        return Pulse(lookup(self._at), self._ticks)

    def _span(self):
        return (0, self._ticks)


class SetTime(Step):
    """The overworld clock set to ``time`` (0 to 24000). A stimulus."""

    __slots__ = ("_time",)
    op = "time"
    stimulus = True
    _fields = ("time",)

    def __init__(self, time):
        self._set(time=_ranged(time, 0, 24000, "SetTime: time"))

    time = property(lambda self: self._time, doc="The day time set.")

    def _params(self) -> dict:
        return {"time": self._time}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("time",), ("time",))
        return cls(params["time"])


class Wait(Step):
    """Hold the steps ``ticks`` ticks (1 to 240000)."""

    __slots__ = ("_ticks",)
    op = "wait"
    _fields = ("ticks",)

    def __init__(self, ticks):
        self._set(ticks=_ranged(ticks, 1, _MAX_TICKS, "Wait: ticks"))

    ticks = property(lambda self: self._ticks, doc="How long.")

    def _params(self) -> dict:
        return {"ticks": self._ticks}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("ticks",), ("ticks",))
        return cls(params["ticks"])

    def _span(self):
        return (self._ticks, 0)


class Wake(Step):
    """One update for every cell of the box, then ``settle`` ticks (0 to
    1200) watched. It holds when exactly ``changes`` distinct cells changed,
    in the passes or the settle, and no scheduled tick is still pending: 0
    for a machine at rest. ``changes=None`` records without judging, for the
    harness's own self-tests only. Not a stimulus.

    A cell counts when its state changed, or when its block entity's saved
    data changed and that block entity is neither a container nor ticked by
    its block -- which the driver decides in the game, by the game's own
    ``Container`` and the block's ticker -- so a comparator stored with
    another output than its inputs give counts, while a container's contents
    moving at rest, a hopper's into a chest, do not; a cell whose state
    changed counts once, whatever its block entity did. A layout holding no
    block entity is judged as it always was."""

    __slots__ = ("_settle", "_changes")
    op = "wake"
    _fields = ("settle", "changes")

    def __init__(self, settle=20, changes=0):
        if changes is not None and (not _whole(changes) or changes < 0):
            raise NBTError(f"Wake: changes is a whole number of cells, 0 or "
                           f"more, or None, not {changes!r}")
        self._set(settle=_ranged(settle, 0, 1200, "Wake: settle"),
                  changes=changes)

    settle = property(lambda self: self._settle, doc="The ticks watched.")
    changes = property(lambda self: self._changes,
                       doc="The cells that must change, or None.")

    def _repr_parts(self) -> list:
        parts = []
        if self._settle != 20:
            parts.append(f"settle={self._settle!r}")
        if self._changes != 0:
            parts.append(f"changes={self._changes!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {}
        if self._settle != 20:
            params["settle"] = self._settle
        if self._changes != 0:
            params["changes"] = self._changes
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("changes", "settle"), ())
        return cls(params.get("settle", 20), params.get("changes", 0))

    def _span(self):
        return (self._settle, 0)


class Snapshot(Step):
    """Every state and block entity of the box, under ``name``.

    With ``entities=True`` (format 5), every entity of the copy's claim
    besides -- its key, type, cell, whether it rests, its vehicle -- and,
    of each, the NBT at the paths ``nbt`` names and the live brain's
    memories ``brain`` names (each ``namespace:path``); ``nbt`` and
    ``brain`` ask nothing without ``entities``. A snapshot of entities is
    what an :class:`Unchanged` with ``entities=True`` compares with."""

    __slots__ = ("_name", "_entities", "_nbt", "_brain")
    op = "snapshot"
    _fields = ("name", "entities", "nbt", "brain")

    def __init__(self, name, entities=False, nbt=(), brain=()):
        entities = _flag(entities, "Snapshot: entities")
        nbt = _names(nbt, "Snapshot: nbt", _path)
        brain = _names(brain, "Snapshot: brain", _an_id)
        if (nbt or brain) and not entities:
            raise NBTError("Snapshot: nbt and brain are read of its entities, and "
                           "it takes none: give it entities=True")
        self._set(name=_named(name, "Snapshot: name"), entities=entities, nbt=nbt,
                  brain=brain)

    name = property(lambda self: self._name, doc="The snapshot's name.")
    entities = property(lambda self: self._entities,
                        doc="Whether the claim's entities are taken too.")
    nbt = property(lambda self: self._nbt, doc="The NBT paths read of each entity.")
    brain = property(lambda self: self._brain, doc="The memories read of each entity.")

    def _repr_parts(self) -> list:
        parts = [repr(self._name)]
        if self._entities:
            parts.append("entities=True")
        if self._nbt:
            parts.append(f"nbt={self._nbt!r}")
        if self._brain:
            parts.append(f"brain={self._brain!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"name": self._name}
        if self._entities:
            params["entities"] = True
        if self._nbt:
            params["nbt"] = list(self._nbt)
        if self._brain:
            params["brain"] = list(self._brain)
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("brain", "entities", "name", "nbt"), ("name",))
        return cls(params["name"], params.get("entities", False), params.get("nbt", ()),
                   params.get("brain", ()))

    def _ops(self):
        return (("snapshot", frozenset({"entities"} if self._entities else ())),)


class _StateCheck(Step):
    """What :class:`Expect` and :class:`WaitUntil` share: a cell, the block
    it holds and the properties it has."""

    __slots__ = ()

    @property
    def at(self):
        """The cell, or a port's name until resolved."""
        return self._at

    @property
    def props(self):
        """The properties asked, as a new dict in name order, or None."""
        return None if self._props is None else dict(self._props)

    @property
    def block(self):
        """The block id asked, or None."""
        return self._block

    def cells(self) -> tuple:
        return (self._at,)

    def _turned(self, props):
        if self._props is None or props is None:
            return self.props
        return props(dict(self._props), self._block)


def _check_props(props, block, what: str):
    """An Expect's or WaitUntil's props, an empty mapping read as none, and
    at least one of them and a block."""
    pairs = None if props is None else _props(props, f"{what}: props")
    if pairs == ():
        pairs = None
    block = None if block is None else _an_id(block, f"{what}: block")
    if pairs is None and block is None:
        raise NBTError(f"{what} asks nothing: give it props, a block, or both")
    return pairs, block


class Expect(_StateCheck):
    """An assertion: the cell holds ``block`` (if given) and every
    ``props`` value, at once (``within=0``) or by the tick ``within`` (0 to
    240000) after the **last stimulus** before this step -- the scenario's
    tick 0 if none has run. Named, its count of ticks from that stimulus is
    a measure.

    ``since="step"`` (format 5) counts the window from this step instead of
    the last stimulus, the driver's ``"window": "step"``; an assertion read
    at once has no window, so it takes the default alone."""

    __slots__ = ("_at", "_props", "_block", "_within", "_name", "_since")
    op = "expect"
    _fields = ("at", "props", "block", "within", "name", "since")

    def __init__(self, at, props=None, *, block=None, within=0, name=None,
                 since="stimulus"):
        pairs, block = _check_props(props, block, "Expect")
        within = _ranged(within, 0, _MAX_TICKS, "Expect: within")
        since = _windowed(since, within, "Expect")
        self._set(at=_place(at, "Expect: at"), props=pairs, block=block,
                  within=within, name=_maybe_named(name, "Expect: name"),
                  since=since)

    within = property(lambda self: self._within,
                      doc="Ticks after the last stimulus it may take.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")
    since = property(lambda self: self._since,
                     doc="What its window counts from: 'stimulus' or 'step'.")

    @property
    def measure(self):
        return self._name

    def _repr_parts(self) -> list:
        parts = [repr(self._at)]
        if self._props is not None:
            parts.append(repr(dict(self._props)))
        if self._block is not None:
            parts.append(f"block={self._block!r}")
        if self._within:
            parts.append(f"within={self._within!r}")
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        if self._since != "stimulus":
            parts.append(f"since={self._since!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"at": _json_place(self._at)}
        if self._props is not None:
            params["props"] = dict(self._props)
        if self._block is not None:
            params["block"] = self._block
        if self._within:
            params["within"] = self._within
        if self._name is not None:
            params["name"] = self._name
        if self._since != "stimulus":
            params["since"] = self._since
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "block", "name", "props", "since",
                                        "within"), ("at",))
        return cls(params["at"], params.get("props"), block=params.get("block"),
                   within=params.get("within", 0), name=params.get("name"),
                   since=params.get("since", "stimulus"))

    def _mapped(self, cell, props):
        return Expect(cell(self._at), self._turned(props), block=self._block,
                      within=self._within, name=self._name, since=self._since)

    def _resolved(self, lookup):
        return Expect(lookup(self._at), self.props, block=self._block,
                      within=self._within, name=self._name, since=self._since)

    def _span(self):
        return (self._within, 0)

    def _ops(self):
        return (("record" if self._within == 0 else "wait_until", frozenset()),)


class Unchanged(Step):
    """An assertion: every state of the box -- and every block entity's
    SNBT, its whole text, with ``block_entities=True`` -- equals snapshot
    ``since``, which an earlier :class:`Snapshot` of the scenario took: a
    container's contents, and a hopper's ``TransferCooldown``, are in that
    text. Written as an ``expect`` with ``unchanged_since``. A rig's
    ``("unchanged", since)`` compiles to one comparing block entities
    (:func:`compile_rig_steps`).

    With ``entities=True`` (format 5) the claim's entities are compared
    too, as a :class:`Snapshot` with ``entities=True`` takes them, so the
    snapshot ``since`` names must have taken them."""

    __slots__ = ("_since", "_block_entities", "_name", "_entities")
    op = "expect"
    _fields = ("since", "block_entities", "name", "entities")

    def __init__(self, since, *, block_entities=False, name=None, entities=False):
        if not isinstance(block_entities, bool):
            raise NBTError(f"Unchanged: block_entities is True or False, "
                           f"not {block_entities!r}")
        self._set(since=_named(since, "Unchanged: since"),
                  block_entities=block_entities,
                  name=_maybe_named(name, "Unchanged: name"),
                  entities=_flag(entities, "Unchanged: entities"))

    since = property(lambda self: self._since, doc="The snapshot compared.")
    block_entities = property(lambda self: self._block_entities,
                              doc="Whether block entities are compared too.")
    name = property(lambda self: self._name, doc="Its name, or None.")
    entities = property(lambda self: self._entities,
                        doc="Whether the claim's entities are compared too.")

    def _repr_parts(self) -> list:
        parts = [repr(self._since)]
        if self._block_entities:
            parts.append("block_entities=True")
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        if self._entities:
            parts.append("entities=True")
        return parts

    def _params(self) -> dict:
        params: dict = {"unchanged_since": self._since}
        if self._block_entities:
            params["block_entities"] = True
        if self._name is not None:
            params["name"] = self._name
        if self._entities:
            params["entities"] = True
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("block_entities", "entities", "name",
                                        "unchanged_since"), ("unchanged_since",))
        return cls(params["unchanged_since"],
                   block_entities=params.get("block_entities", False),
                   name=params.get("name"), entities=params.get("entities", False))

    def _ops(self):
        # Compiled to a snapshot the judge compares with ``since``.
        return (("snapshot", frozenset({"entities"} if self._entities else ())),)


class WaitUntil(_StateCheck):
    """Hold the steps until the cell holds ``block`` and ``props``, or until
    ``timeout`` ticks (0 to 240000) after the last stimulus. Never an
    assertion: its count of ticks from that stimulus, or none, is the
    measure ``name``. ``since="step"`` (format 5) counts the timeout from
    this step instead."""

    __slots__ = ("_at", "_props", "_timeout", "_name", "_block", "_since")
    op = "wait_until"
    _fields = ("at", "props", "timeout", "name", "block", "since")

    def __init__(self, at, props, *, timeout, name, block=None, since="stimulus"):
        pairs, block = _check_props(props, block, "WaitUntil")
        self._set(at=_place(at, "WaitUntil: at"), props=pairs,
                  timeout=_ranged(timeout, 0, _MAX_TICKS, "WaitUntil: timeout"),
                  name=_named(name, "WaitUntil: name"), block=block,
                  since=_since(since, "WaitUntil: since"))

    timeout = property(lambda self: self._timeout,
                       doc="Ticks after the last stimulus it waits at most.")
    name = property(lambda self: self._name, doc="Its measure's name.")
    since = property(lambda self: self._since,
                     doc="What its timeout counts from: 'stimulus' or 'step'.")

    @property
    def measure(self):
        return self._name

    def _repr_parts(self) -> list:
        parts = [repr(self._at),
                 repr(None if self._props is None else dict(self._props)),
                 f"timeout={self._timeout!r}", f"name={self._name!r}"]
        if self._block is not None:
            parts.append(f"block={self._block!r}")
        if self._since != "stimulus":
            parts.append(f"since={self._since!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"at": _json_place(self._at), "timeout": self._timeout,
                        "name": self._name}
        if self._props is not None:
            params["props"] = dict(self._props)
        if self._block is not None:
            params["block"] = self._block
        if self._since != "stimulus":
            params["since"] = self._since
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "block", "name", "props", "since",
                                        "timeout"), ("at", "name", "timeout"))
        return cls(params["at"], params.get("props"), timeout=params["timeout"],
                   name=params["name"], block=params.get("block"),
                   since=params.get("since", "stimulus"))

    def _mapped(self, cell, props):
        return WaitUntil(cell(self._at), self._turned(props), timeout=self._timeout,
                         name=self._name, block=self._block, since=self._since)

    def _resolved(self, lookup):
        return WaitUntil(lookup(self._at), self.props, timeout=self._timeout,
                         name=self._name, block=self._block, since=self._since)

    def _span(self):
        return (self._timeout, 0)


def _half(value, what: str) -> tuple:
    """One half of a :class:`Delay`: ``(cell, props)``, the props a
    non-empty mapping."""
    try:
        at, props = value
    except (TypeError, ValueError):
        raise NBTError(f"{what} is a pair (cell, props), not {value!r}") from None
    pairs = _props(props, f"{what}: props")
    if not pairs:
        raise NBTError(f"{what} asks no property: a condition that always "
                       f"holds measures nothing")
    return (_place(at, f"{what}: cell"), pairs)


class Delay(Step):
    """An assertion: after the last stimulus, the first tick ``then`` holds
    is exactly ``ticks`` (0 to 240000) after the first tick ``first`` holds,
    each half a pair ``(cell, props)``; ``timeout`` (1 to 240000) bounds the
    wait. Named, the difference is a measure: a repeater's delay is read
    this way."""

    __slots__ = ("_first", "_then", "_ticks", "_timeout", "_name")
    op = "delay"
    _fields = ("first", "then", "ticks", "timeout", "name")

    def __init__(self, first, then, ticks, *, timeout, name=None):
        self._set(first=_half(first, "Delay: first"),
                  then=_half(then, "Delay: then"),
                  ticks=_ranged(ticks, 0, _MAX_TICKS, "Delay: ticks"),
                  timeout=_ranged(timeout, 1, _MAX_TICKS, "Delay: timeout"),
                  name=_maybe_named(name, "Delay: name"))

    @property
    def first(self) -> tuple:
        """``(cell, props)``: the condition counted from."""
        return (self._first[0], dict(self._first[1]))

    @property
    def then(self) -> tuple:
        """``(cell, props)``: the condition counted to."""
        return (self._then[0], dict(self._then[1]))

    ticks = property(lambda self: self._ticks, doc="The delay asked.")
    timeout = property(lambda self: self._timeout, doc="The longest wait.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")

    @property
    def measure(self):
        return self._name

    def _repr_parts(self) -> list:
        parts = [repr(self.first), repr(self.then), repr(self._ticks),
                 f"timeout={self._timeout!r}"]
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {
            "first": {"at": _json_place(self._first[0]), "props": dict(self._first[1])},
            "then": {"at": _json_place(self._then[0]), "props": dict(self._then[1])},
            "ticks": self._ticks, "timeout": self._timeout}
        if self._name is not None:
            params["name"] = self._name
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("first", "name", "then", "ticks", "timeout"),
                         ("first", "then", "ticks", "timeout"))
        halves = []
        for key in ("first", "then"):
            half = params[key]
            if not isinstance(half, Mapping) or set(half) != {"at", "props"}:
                raise NBTError(f"step 'delay': {key} is an object of 'at' and "
                               f"'props', not {half!r}")
            halves.append((half["at"], half["props"]))
        return cls(halves[0], halves[1], params["ticks"], timeout=params["timeout"],
                   name=params.get("name"))

    def cells(self) -> tuple:
        return (self._first[0], self._then[0])

    def _mapped(self, cell, props):
        halves = []
        for at, pairs in (self._first, self._then):
            given = dict(pairs)
            halves.append((cell(at), given if props is None else props(given, None)))
        return Delay(halves[0], halves[1], self._ticks, timeout=self._timeout,
                     name=self._name)

    def _resolved(self, lookup):
        return Delay((lookup(self._first[0]), dict(self._first[1])),
                     (lookup(self._then[0]), dict(self._then[1])), self._ticks,
                     timeout=self._timeout, name=self._name)

    def _span(self):
        return (self._timeout, 0)


class Sample(Step):
    """Those cells' states recorded every ``every`` ticks (1 to 1200) for
    ``ticks`` ticks (1 to 240000), in the background: the next step runs at
    once. For clocks; never an assertion."""

    __slots__ = ("_cells", "_every", "_ticks", "_name")
    op = "sample"
    _fields = ("cells", "every", "ticks", "name")

    def __init__(self, cells, *, every, ticks, name):
        if isinstance(cells, (str, bytes)):
            raise NBTError(f"Sample: cells is a list of cells, not {cells!r}")
        try:
            given = list(cells)
        except TypeError:
            raise NBTError(f"Sample: cells is a list of cells, not {cells!r}") from None
        if not 1 <= len(given) <= 64:
            raise NBTError(f"Sample: cells holds 1 to 64 cells, not {len(given)}")
        self._set(cells=tuple(_place(c, "Sample: a cell") for c in given),
                  every=_ranged(every, 1, 1200, "Sample: every"),
                  ticks=_ranged(ticks, 1, _MAX_TICKS, "Sample: ticks"),
                  name=_named(name, "Sample: name"))

    every = property(lambda self: self._every, doc="Ticks between rows.")
    ticks = property(lambda self: self._ticks, doc="How long it records.")
    name = property(lambda self: self._name, doc="The sample's name.")

    def _repr_parts(self) -> list:
        return [repr(list(self._cells)), f"every={self._every!r}",
                f"ticks={self._ticks!r}", f"name={self._name!r}"]

    def _params(self) -> dict:
        return {"cells": [_json_place(c) for c in self._cells], "every": self._every,
                "ticks": self._ticks, "name": self._name}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("cells", "every", "name", "ticks"),
                         ("cells", "every", "name", "ticks"))
        return cls(params["cells"], every=params["every"], ticks=params["ticks"],
                   name=params["name"])

    def cells(self) -> tuple:
        return self._cells

    def _mapped(self, cell, props):
        return Sample([cell(c) for c in self._cells], every=self._every,
                      ticks=self._ticks, name=self._name)

    def _resolved(self, lookup):
        return Sample([lookup(c) for c in self._cells], every=self._every,
                      ticks=self._ticks, name=self._name)

    def _span(self):
        return (0, self._ticks)


def _counted(item, count, within, name, what: str, *, at_least=None, at_most=None,
             since="stimulus") -> dict:
    """What :class:`Holds` and :class:`Lying` share, held: an item held by
    the item checks or None for every item together, a count of 0 to
    100000 or a range (``at_least``, ``at_most``, one or both, never with a
    count), a window of 0 to 240000 ticks, an optional name and what the
    window counts from."""
    count, at_least, at_most = _range(count, at_least, at_most, _MOST_ITEMS, what)
    within = _ranged(within, 0, _MAX_TICKS, f"{what}: within")
    return {"item": None if item is None else _item(item, f"{what}: item"),
            "count": count, "at_least": at_least, "at_most": at_most,
            "within": within, "name": _maybe_named(name, f"{what}: name"),
            "since": _windowed(since, within, what)}


class _CountStep(Step):
    """What :class:`Holds` and :class:`Lying` share: an item or None, a
    count or a range, a window, a name and what the window counts from,
    and how their JSON and their reprs write them."""

    __slots__ = ()

    item = property(lambda self: self._item,
                    doc="The item's whole id, or None for every item together.")
    count = property(lambda self: self._count,
                     doc="How many, exactly, or None where a range is asked.")
    at_least = property(lambda self: self._at_least,
                        doc="The fewest the range takes, or None.")
    at_most = property(lambda self: self._at_most,
                       doc="The most the range takes, or None.")
    within = property(lambda self: self._within,
                      doc="Ticks after the last stimulus it may take.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")
    since = property(lambda self: self._since,
                     doc="What its window counts from: 'stimulus' or 'step'.")

    @property
    def measure(self):
        return self._name

    def _counted_values(self) -> dict:
        return {"count": self._count, "within": self._within, "name": self._name,
                "at_least": self._at_least, "at_most": self._at_most,
                "since": self._since}

    def _counted_repr(self) -> list:
        parts = [repr(self._item), repr(self._count)]
        if self._at_least is not None:
            parts.append(f"at_least={self._at_least!r}")
        if self._at_most is not None:
            parts.append(f"at_most={self._at_most!r}")
        if self._within:
            parts.append(f"within={self._within!r}")
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        if self._since != "stimulus":
            parts.append(f"since={self._since!r}")
        return parts

    def _counted_params(self) -> dict:
        params: dict = {}
        if self._count is not None:
            params["count"] = self._count
        if self._at_least is not None:
            params["at_least"] = self._at_least
        if self._at_most is not None:
            params["at_most"] = self._at_most
        if self._item is not None:
            params["item"] = self._item
        if self._within:
            params["within"] = self._within
        if self._name is not None:
            params["name"] = self._name
        if self._since != "stimulus":
            params["since"] = self._since
        return params

    @staticmethod
    def _counted_from(params) -> dict:
        return {"within": params.get("within", 0), "name": params.get("name"),
                "at_least": params.get("at_least"), "at_most": params.get("at_most"),
                "since": params.get("since", "stimulus")}

    def _span(self):
        return (self._within, 0)


_COUNTED_PARAMS = ("at_least", "at_most", "count", "item", "name", "since", "within")


def _count_given(params, op: str) -> None:
    """A count, or a range, in a :class:`Holds`' or a :class:`Lying`'s JSON."""
    if not {"count", "at_least", "at_most"} & set(params):
        raise NBTError(f"step {op!r} needs the parameter 'count' (or 'at_least', "
                       f"'at_most' or both, in scenario format {SCENARIO_FORMAT})")


class Holds(_CountStep):
    """An assertion: the container at ``at`` holds exactly ``count`` (0 to
    100000) of ``item``, summed over its slots -- or of every item together
    where ``item`` is None -- at once (``within=0``) or by the tick
    ``within`` (0 to 240000) after the last stimulus before this step, as
    :class:`Expect` counts. Items are counted by their ids, whatever
    components a stack carries, and ``item`` is held by the item checks and
    kept as the whole id, as :class:`Put`'s is. No container at ``at`` is
    the case's failure. Named, its count of ticks from that stimulus is a
    measure.

    Format 5: in place of ``count`` a range, ``at_least`` and ``at_most``
    (one or both), which is how a scenario says a count is chance; in place
    of ``at`` (given as None), ``entity``, the key of a keyed entity that
    holds items (a chest cart's), counted as a block container's are -- a
    key bound to no container is the copy's finding; and ``since="step"``,
    as :class:`Expect` takes it."""

    __slots__ = ("_at", "_item", "_count", "_within", "_name", "_at_least",
                 "_at_most", "_since", "_entity")
    op = "holds"
    _fields = ("at", "item", "count", "within", "name", "at_least", "at_most",
               "since", "entity")

    def __init__(self, at, item, count=None, *, within=0, name=None, at_least=None,
                 at_most=None, entity=None, since="stimulus"):
        if entity is None:
            at = _place(at, "Holds: at")
        else:
            entity = _key(entity, "Holds: entity")
            if at is not None:
                raise NBTError(f"Holds counts what the container at a cell holds, or "
                               f"what a keyed entity holds, and names both: at {at!r} "
                               f"and entity {entity!r}")
        self._set(at=at, entity=entity,
                  **_counted(item, count, within, name, "Holds", at_least=at_least,
                             at_most=at_most, since=since))

    at = property(lambda self: self._at,
                  doc="The container's cell, a port's name, or None for an entity.")
    entity = property(lambda self: self._entity,
                      doc="The key of the entity whose items are counted, or None.")

    def _repr_parts(self) -> list:
        parts = [repr(self._at)] + self._counted_repr()
        if self._entity is not None:
            parts.append(f"entity={self._entity!r}")
        return parts

    def _params(self) -> dict:
        params = self._counted_params()
        if self._entity is None:
            params["at"] = _json_place(self._at)
        else:
            params["entity"] = self._entity
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "entity") + _COUNTED_PARAMS, ())
        if "at" not in params and "entity" not in params:
            raise NBTError(f"step {cls.op!r} needs the parameter 'at' (or "
                           f"'entity', in scenario format {SCENARIO_FORMAT})")
        _count_given(params, cls.op)
        return cls(params.get("at"), params.get("item"), params.get("count"),
                   entity=params.get("entity"), **cls._counted_from(params))

    def cells(self) -> tuple:
        return () if self._at is None else (self._at,)

    def keys(self) -> tuple:
        return () if self._entity is None else (self._entity,)

    def _with(self, at, entity):
        return Holds(at, self._item, entity=entity, **self._counted_values())

    def _mapped(self, cell, props):
        if self._entity is not None:
            return self._with(None, _mapped_key(self._entity, cell))
        return self._with(cell(self._at), None)

    def _resolved(self, lookup):
        if self._entity is not None:
            return self
        return self._with(lookup(self._at), None)

    def _ops(self):
        op = "record" if self._within == 0 else "wait_until"
        return ((op, frozenset({"entity"} if self._entity is not None else ())),)


class Lying(_CountStep):
    """An assertion: the live item entities whose boxes meet the box of
    cells between two corners hold exactly ``count`` (0 to 100000) of
    ``item`` together -- or of every item where ``item`` is None -- at once
    or by the tick ``within`` after the last stimulus, as :class:`Holds`
    asks of a container. Named, a measure. Format 5: a range in place of
    ``count``, and ``since="step"``, as :class:`Holds` takes them.

    The corners are any two cells, kept as the box's ``low`` and ``high``,
    so ``Lying(a, b, ...)`` and ``Lying(b, a, ...)`` are one step and a
    turned box stays a box; while either is a port's name the two are kept
    as given, and taken low and high once the scenario is resolved. Written
    with ``from`` the low corner and ``to`` the high."""

    __slots__ = ("_low", "_high", "_item", "_count", "_within", "_name",
                 "_at_least", "_at_most", "_since")
    op = "lying"
    _fields = ("low", "high", "item", "count", "within", "name", "at_least",
               "at_most", "since")

    def __init__(self, corner1, corner2, item, count=None, *, within=0, name=None,
                 at_least=None, at_most=None, since="stimulus"):
        low = _place(corner1, "Lying: corner1")
        high = _place(corner2, "Lying: corner2")
        if not isinstance(low, str) and not isinstance(high, str):
            low, high = tuple(map(min, low, high)), tuple(map(max, low, high))
        self._set(low=low, high=high,
                  **_counted(item, count, within, name, "Lying", at_least=at_least,
                             at_most=at_most, since=since))

    low = property(lambda self: self._low,
                   doc="The box's low corner, or a port's name until resolved.")
    high = property(lambda self: self._high,
                    doc="The box's high corner, or a port's name until resolved.")

    def _repr_parts(self) -> list:
        return [repr(self._low), repr(self._high)] + self._counted_repr()

    def _params(self) -> dict:
        return {"from": _json_place(self._low), "to": _json_place(self._high),
                **self._counted_params()}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("from", "to") + _COUNTED_PARAMS,
                         ("from", "to"))
        _count_given(params, cls.op)
        return cls(params["from"], params["to"], params.get("item"), params.get("count"),
                   **cls._counted_from(params))

    def cells(self) -> tuple:
        return (self._low, self._high)

    def _mapped(self, cell, props):
        return Lying(cell(self._low), cell(self._high), self._item,
                     **self._counted_values())

    def _resolved(self, lookup):
        return Lying(lookup(self._low), lookup(self._high), self._item,
                     **self._counted_values())

    def _ops(self):
        return (("loose" if self._within == 0 else "wait_until", frozenset()),)


class Still(Step):
    """An assertion: hold the steps until the box is still -- no cell of
    it, its margin included, holds a moving piston and no scheduled block
    or fluid tick is pending in it, on two readings running -- or until
    ``timeout`` ticks (0 to 240000) after the **last stimulus** before this
    step, the scenario's tick 0 if none has run; the box not still by then
    is the case's failure. It names no cell: it asks the whole box. Not a
    stimulus.

    Why two readings: a block event the driver's own stimulus queues, or
    one a block entity queues as it ticks after the level's block events
    have run, is run at the next level tick (``ServerLevel.tick`` drains
    ``runBlockEvents`` once a tick: javap, 26.3), and that queue is a
    private field no reading sees; what it starts shows at the next reading
    as a moving piston or a pending tick, so a still reading followed by
    another is a box nothing is about to move.

    Named, its count of ticks from the last stimulus to the first of the two
    still readings is the measure ``name``. That count is exact wherever the
    step's first reading was taken at or before the stimulus, or showed the
    box not yet still; where the first reading came after the stimulus and
    was itself the first still one, the box may have gone still earlier
    unseen, so the measure is unknown (None) while the step still holds.

    What it does not see: what a container holds or a hopper's cooldown;
    an entity in flight, a pushed block of sand falling as one among them;
    a :class:`Pulse` still standing. A scenario that needs those waits for
    them by their own steps. A :class:`Snapshot` taken at once after it is
    a pose (:meth:`Scenario.poses`).

    ``entities`` (format 5), entity types as :class:`Present` names them,
    asks besides that no entity of those types in the copy's claim moved
    between the two readings: each rests, and stands where the reading
    before found it."""

    __slots__ = ("_timeout", "_name", "_entities")
    op = "still"
    _fields = ("timeout", "name", "entities")

    def __init__(self, *, timeout, name=None, entities=()):
        self._set(timeout=_ranged(timeout, 0, _MAX_TICKS, "Still: timeout"),
                  name=_maybe_named(name, "Still: name"),
                  entities=_names(entities, "Still: entities", _entity_type))

    timeout = property(lambda self: self._timeout,
                       doc="Ticks after the last stimulus it waits at most.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")
    entities = property(lambda self: self._entities,
                        doc="The entity types that must rest too.")

    @property
    def measure(self):
        return self._name

    def _repr_parts(self) -> list:
        parts = [f"timeout={self._timeout!r}"]
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        if self._entities:
            parts.append(f"entities={self._entities!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"timeout": self._timeout}
        if self._name is not None:
            params["name"] = self._name
        if self._entities:
            params["entities"] = list(self._entities)
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("entities", "name", "timeout"), ("timeout",))
        return cls(timeout=params["timeout"], name=params.get("name"),
                   entities=params.get("entities", ()))

    def _ops(self):
        return (("still", frozenset({"entities"} if self._entities else ())),)

    def _span(self):
        # Its last reading may fall one tick past the timeout: the second
        # of two still readings.
        return (self._timeout + 1, 0)


class Grow(Step):
    """Random ticks, a stimulus: from the game tick after the step's, once
    a game tick, every cell of the box between two corners whose state the
    game says ticks at random (``isRandomlyTicking``) is handed its own
    ``randomTick`` with the level's random -- a crop's, a stem's, a cane's
    growth -- for ``ticks`` (2 to 240000), or until ``until``, ``(cell,
    block id)``: the first tick that cell holds that block, read after the
    box was ticked, the block one the game has (``blockinfo.check_state``,
    refused here rather than by the driver inside a launched game). The bench's rules hold the game's own random ticks at
    none (``random_tick_speed`` 0), so these are a case's only ones; a
    fluid is never ticked. Each copy grows on its own: its ``until`` is read
    in that copy and ends that copy's ticking alone.

    The growth ends at the step's tick plus ``ticks``, as a
    :class:`Wait` of ``ticks`` ends, so the box takes ``ticks - 1`` random
    ticks, at the ticks between: a sugar cane on sand beside water, every
    cell of its column ticked, is three high 31 ticks after the step. So a
    ``Grow`` of 1 would tick nothing, and is refused; the driver takes 1
    to 240000. A
    ``Grow(low, high, 8)`` followed by a ``Wait(8)`` puts its box seven ticks
    ahead of a growth begun after the wait. The steps go on beside it: it
    holds nothing, and the execution does not end while it runs.

    **The phase.** The driver gives these ticks in its own call, after the
    level's whole tick, while the game's own random ticks fall inside it,
    after its scheduled ticks and before its block events and block
    entities (``ServerLevel.tick``; ``MinecraftServer.tickChildren`` runs
    the test framework's tick last; javap, 26.3). So a growth and a piston's
    stroke inside one game tick are never shown in the game's own order,
    and a scenario waits ticks between a growth and what it reads.

    **A windowed step after it is the execution's, not the copy's.** Each
    copy grows at its own pace -- a stem fruits on the level's random --
    while a step with a window ends only when every copy of the execution
    has met it or run out its window, and the next step begins for all of
    them together. So a count on its way up cannot be asked of copies that
    run at their own pace: by the time the slowest copy has got there,
    every other may be past it (a melon's slices in its chest, tried on
    2026-12-01, held in about a fifth of the copies).

    A case whose scenario holds one is judged on its assertions alone,
    since it draws on the level's random. The corners are kept as the box's
    ``low`` and ``high``, as :class:`Lying` keeps them; while either is a
    port's name the two are kept as given. Format 5's ``until`` may be
    ``(cell, block id, props)``: the first tick that cell holds that block
    with those properties, each one the block takes (a wart at ``age``
    3), turning with the scenario. Written ``["random_tick", {"from", "to",
    "ticks", "until": {"at", "block", "props"}}]``, ``props`` and ``until`` left out
    where there is none."""

    __slots__ = ("_low", "_high", "_ticks", "_until")
    op = "random_tick"
    stimulus = True
    _fields = ("low", "high", "ticks", "until")

    def __init__(self, low, high, ticks, *, until=None):
        low = _place(low, "Grow: low")
        high = _place(high, "Grow: high")
        if not isinstance(low, str) and not isinstance(high, str):
            low, high = tuple(map(min, low, high)), tuple(map(max, low, high))
        if until is not None:
            if isinstance(until, (str, bytes, Mapping)):
                pair = None
            else:
                try:
                    pair = tuple(until)
                except TypeError:
                    pair = None
            if pair is None or len(pair) not in (2, 3) or (
                    len(pair) == 3 and isinstance(pair[0], (int, float))):
                raise NBTError(f"Grow: until is (cell, block id) or (cell, block id, "
                               f"props), or None, not {until!r}")
            found = (_place(pair[0], "Grow: until's cell"),
                     _a_block(pair[1], "Grow: until's block"))
            if len(pair) == 3:
                props = _props(pair[2], "Grow: until's props")
                if not props:
                    raise NBTError("Grow: until's props ask no property: give a "
                                   "(cell, block id) pair for the block alone")
                try:
                    check_state((found[1], dict(props)))
                except IllegalBlock as refused:
                    raise IllegalBlock(f"Grow: until's props: {refused}",
                                       suggestions=refused.suggestions) from None
                found += (props,)
            until = found
        self._set(low=low, high=high,
                  ticks=_ranged(ticks, 2, _MAX_TICKS, "Grow: ticks"), until=until)

    low = property(lambda self: self._low,
                   doc="The box's low corner, or a port's name until resolved.")
    high = property(lambda self: self._high,
                    doc="The box's high corner, or a port's name until resolved.")
    ticks = property(lambda self: self._ticks, doc="How long, 2 to 240000.")

    @property
    def until(self):
        """``(cell, block id)`` that ends it, ``(cell, block id, props)``
        with the props a new dict in name order, or None."""
        if self._until is None or len(self._until) == 2:
            return self._until
        return (self._until[0], self._until[1], dict(self._until[2]))

    def _repr_parts(self) -> list:
        parts = [repr(self._low), repr(self._high), repr(self._ticks)]
        if self._until is not None:
            parts.append(f"until={self.until!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"from": _json_place(self._low), "to": _json_place(self._high),
                        "ticks": self._ticks}
        if self._until is not None:
            params["until"] = {"at": _json_place(self._until[0]),
                               "block": self._until[1]}
            if len(self._until) == 3:
                params["until"]["props"] = dict(self._until[2])
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("from", "ticks", "to", "until"),
                         ("from", "ticks", "to"))
        until = params.get("until")
        if until is not None:
            if not isinstance(until, Mapping) or not (
                    {"at", "block"} <= set(until) <= {"at", "block", "props"}):
                raise NBTError(f"step {cls.op!r}: its until is a JSON object of "
                               f"'at' and 'block', and 'props' where it asks them, "
                               f"not {until!r}")
            until = ((until["at"], until["block"], until["props"]) if "props" in until
                     else (until["at"], until["block"]))
        return cls(params["from"], params["to"], params["ticks"], until=until)

    def cells(self) -> tuple:
        if self._until is None:
            return (self._low, self._high)
        return (self._low, self._high, self._until[0])

    def _with(self, cell, props=None):
        until = self._until
        if until is not None:
            moved = (cell(until[0]), until[1])
            if len(until) == 3:
                given = dict(until[2])
                moved += (given if props is None else props(given, until[1]),)
            until = moved
        return Grow(cell(self._low), cell(self._high), self._ticks, until=until)

    def _mapped(self, cell, props):
        return self._with(cell, props)

    def _resolved(self, lookup):
        return self._with(lookup)

    def _span(self):
        return (0, self._ticks)


# --------------------------------------------------------------------------
# Format 5's steps
# --------------------------------------------------------------------------


def _entity_tag(value, what: str) -> TagCompound:
    """A :class:`Spawn`'s tag: SNBT text or a compound, parsed
    (``parse_snbt``), holding an ``id`` the item checks know as an entity
    type the game saves (``iteminfo.check_entity``) and that is no player,
    whose id comes back whole."""
    if isinstance(value, TagCompound):
        tag = parse_snbt(to_snbt(value))
    elif isinstance(value, str):
        try:
            tag = parse_snbt(value)
        except (NBTError, ValueError) as error:
            raise NBTError(f"{what} is SNBT the game reads, and {error}") from None
    else:
        raise NBTError(f"{what} is an entity's SNBT, holding its id, not {value!r}")
    if not isinstance(tag, TagCompound):
        raise NBTError(f"{what} is a compound, {{id: ...}}, not {to_snbt(tag)}")
    _whole_ids(tag, what)
    return tag


def _whole_ids(tag: TagCompound, what: str) -> None:
    """The ``id`` of ``tag`` and of every rider in its ``Passengers``, at
    any depth, made whole in place (``iteminfo.check_entity``), each held
    to a type the game saves: the driver refuses an explosive by its whole
    id, so a bare one must never reach it. ``Passengers`` is a list of
    compounds, each holding its id, or the tag holds none."""
    found = tag.get("id")
    if not isinstance(found, TagString):
        raise NBTError(f"{what} names no id: an entity's SNBT holds its type as "
                       f"id, a string")
    kind = _entity_type(str(found), f"{what}: id", anything=False)
    if ":" not in kind or kind.startswith(("#", "category:")):
        raise NBTError(f"{what}: id is an entity type, not {kind!r}")
    tag["id"] = TagString(kind)
    if "Passengers" not in tag:
        return
    riders = tag["Passengers"]
    if not isinstance(riders, TagList) or not all(
            isinstance(rider, TagCompound) for rider in riders):
        raise NBTError(f"{what}: Passengers is a list of the riders' compounds, "
                       f"each holding its id, not {to_snbt(riders)}")
    for index, rider in enumerate(riders):
        _whole_ids(rider, f"{what}: Passengers[{index}]")


def _riders(tag: TagCompound) -> list:
    """The ids of an entity's tag and every rider in its ``Passengers``,
    each whole (a bare name minecraft's, as the game reads it), as the
    driver reads them for explosives."""
    found = []
    kind = tag.get("id")
    if isinstance(kind, TagString):
        kind = str(kind)
        if not kind.startswith(("#", "category:")) and kind != "*":
            kind = "minecraft" + kind if kind.startswith(":") else (
                kind if ":" in kind else "minecraft:" + kind)
        found.append(kind)
    riders = tag.get("Passengers")
    if isinstance(riders, TagList):
        for rider in riders:
            if isinstance(rider, TagCompound):
                found.extend(_riders(rider))
    return found


def _rebase(value, what: str) -> tuple:
    """A :class:`Spawn`'s ``rebase``: ``{"time": [paths], "pos": [paths]}``,
    either or both, as sorted ``(name, paths)`` pairs."""
    if value is None:
        return ()
    if not isinstance(value, Mapping) or not value:
        raise NBTError(f"{what} maps time and pos to paths, not {value!r}")
    unknown = sorted(set(value) - {"time", "pos"})
    if unknown:
        raise NBTError(f"{what} takes time and pos, not {unknown[0]!r}")
    out = []
    for name in sorted(value):
        paths = _names(value[name], f"{what}: {name}", _path)
        if not paths:
            raise NBTError(f"{what}: {name} names no path")
        out.append((name, paths))
    return tuple(out)


class Spawn(Step):
    """``count`` (1 to 64) entities made from ``nbt`` at the floor center of
    the cell ``at``, as the game's ``/summon`` makes one, keyed
    ``spawned:<name>``, or ``spawned:<name>:<i>`` from 1 where ``count`` is
    over one. A stimulus; its cell may lie within the plan's reach.

    ``nbt`` is the entity's SNBT, its type as ``id`` among it
    (``{id:"zombie",PersistenceRequired:1b}``, a bare name minecraft's),
    parsed here (``parse_snbt``) and kept as its canonical text, its id and
    the id of every rider in its ``Passengers``, at any depth, written whole
    and held to the types the game saves (``iteminfo.check_entity``), since
    the driver refuses an explosive by its whole id;
    nothing more of the tag is vouched for, and nothing in it turns with
    the scenario. A
    type of :data:`EXPLOSIVES`, the entity's or a rider's, needs an
    explosive plan.

    **What the flags are.** ``NoAI`` in the tag is the game's own: a mob
    with no AI does not move at all, not even to fall, and hangs exactly
    where it is made (the harness spike's X6: a NoAI pig two cells over a
    floor stood at the same place at tick 1 and tick 200, motion 0, in 10
    copies of 10). ``free_will=False`` is the driver's
    ``Mob.removeFreeWill``: the mob keeps its body -- it falls, is pushed,
    crammed and carried by a bubble column (X6: on the floor 6 ticks after
    it was made two cells over it, in every copy) -- and loses its goals,
    so a passive mob that must still fall is spawned this way.
    ``finalize=True`` hands it ``Mob.finalizeSpawn`` at the cell's
    difficulty, as a natural spawn is handed (its equipment, a villager's
    type). ``rebase`` adds, at the spawn, the game time to the longs at
    the ``time`` paths and the copy's position to the positions at the
    ``pos`` paths. The driver adds nothing to the tag.

    **Persistence.** ``Mob.checkDespawn`` runs for every mob every tick,
    whatever its ``NoAI`` (javap, 26.4). With no player in the level it
    does nothing; with one anywhere in it, a mob that is not persistent
    and whose type is removed when far away -- every monster, and no
    animal, villager or golem -- is discarded at once where the nearest
    player is further than its category's despawn distance (128 for a
    monster), and by a chance of 1 in 800 a tick once it has idled 600
    ticks more than 32 from that player. Regions stand 128 apart and more,
    so to a case that stands no player another case's player in the same
    batch is always further than 128: the planner batches the cases that
    stand a player apart from those that stand none. A case that stands
    its own keeps its monsters within 32 of the player, spawns them with
    ``PersistenceRequired:1b``, or judges them by a range."""

    __slots__ = ("_name", "_at", "_nbt", "_count", "_free_will", "_finalize",
                 "_rebase")
    op = "spawn"
    stimulus = True
    _reaches = True
    _fields = ("name", "at", "nbt", "count", "free_will", "finalize", "rebase")

    def __init__(self, name, at, nbt, count=1, free_will=True, finalize=False,
                 rebase=None):
        tag = _entity_tag(nbt, "Spawn: nbt")
        self._set(name=_named(name, "Spawn: name"), at=_place(at, "Spawn: at"),
                  nbt=to_snbt(tag), count=_ranged(count, 1, 64, "Spawn: count"),
                  free_will=_flag(free_will, "Spawn: free_will"),
                  finalize=_flag(finalize, "Spawn: finalize"),
                  rebase=_rebase(rebase, "Spawn: rebase"))

    name = property(lambda self: self._name, doc="The name its keys carry.")
    at = property(lambda self: self._at, doc="The cell, or a port's name.")
    nbt = property(lambda self: self._nbt, doc="The tag's canonical SNBT.")
    count = property(lambda self: self._count, doc="How many, 1 to 64.")
    free_will = property(lambda self: self._free_will,
                         doc="False where the mob's goals are taken away.")
    finalize = property(lambda self: self._finalize,
                        doc="Whether it is finalized as a natural spawn is.")

    @property
    def type(self) -> str:
        """The entity type's whole id."""
        return str(parse_snbt(self._nbt)["id"])

    @property
    def rebase(self):
        """``{"time": [...], "pos": [...]}``, a new dict, or None."""
        return {name: list(paths) for name, paths in self._rebase} or None

    def riders(self) -> tuple:
        """The type of the entity and of each rider its tag carries."""
        return tuple(_riders(parse_snbt(self._nbt)))

    def spawned_keys(self) -> tuple:
        """The keys the driver binds what it makes to."""
        if self._count == 1:
            return (f"spawned:{self._name}",)
        return tuple(f"spawned:{self._name}:{i}" for i in range(1, self._count + 1))

    def _repr_parts(self) -> list:
        parts = [repr(self._name), repr(self._at), repr(self._nbt)]
        if self._count != 1:
            parts.append(f"count={self._count!r}")
        if not self._free_will:
            parts.append("free_will=False")
        if self._finalize:
            parts.append("finalize=True")
        if self._rebase:
            parts.append(f"rebase={self.rebase!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"name": self._name, "at": _json_place(self._at),
                        "nbt": self._nbt}
        if self._count != 1:
            params["count"] = self._count
        if not self._free_will:
            params["free_will"] = False
        if self._finalize:
            params["finalize"] = True
        if self._rebase:
            params["rebase"] = self.rebase
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "count", "finalize", "free_will", "name",
                                        "nbt", "rebase"), ("at", "name", "nbt"))
        return cls(params["name"], params["at"], params["nbt"], params.get("count", 1),
                   params.get("free_will", True), params.get("finalize", False),
                   params.get("rebase"))

    def cells(self) -> tuple:
        return (self._at,)

    def _with(self, at):
        return Spawn(self._name, at, self._nbt, self._count, self._free_will,
                     self._finalize, self.rebase)

    def _mapped(self, cell, props):
        return self._with(cell(self._at))

    def _resolved(self, lookup):
        return self._with(lookup(self._at))


class _BoxStep(Step):
    """A step over the entities of a type in a box between two corners,
    kept as the box's ``low`` and ``high`` as :class:`Lying` keeps them;
    its corners may lie within the plan's reach."""

    __slots__ = ()
    _reaches = True

    what = property(lambda self: self._what,
                    doc="The entity type: an id, a #tag, category:<name> or *.")
    low = property(lambda self: self._low,
                   doc="The box's low corner, or a port's name until resolved.")
    high = property(lambda self: self._high,
                    doc="The box's high corner, or a port's name until resolved.")

    def cells(self) -> tuple:
        return (self._low, self._high)

    def _box_params(self) -> dict:
        return {"type": self._what, "from": _json_place(self._low),
                "to": _json_place(self._high)}

    def _moved(self, cell, keys) -> dict:
        """The step's fields with its corners through ``cell`` and its keys
        through ``keys``."""
        values = {name: getattr(self, "_" + name) for name in self._fields}
        values["low"], values["high"] = cell(self._low), cell(self._high)
        return values

    def _remade(self, values):
        raise NotImplementedError

    def _mapped(self, cell, props):
        return self._remade(self._moved(cell, lambda key: _mapped_key(key, cell)))

    def _resolved(self, lookup):
        return self._remade(self._moved(lookup, lambda key: key))


class Present(_BoxStep):
    """An assertion: the live entities of type ``what`` -- an id, a
    ``#tag``, ``category:<name>`` of :data:`MOB_CATEGORIES`, or ``*`` --
    whose boxes meet the box between two corners number exactly ``count``,
    or lie in a range (``at_least``, ``at_most``, one or both, how a
    scenario says a count is chance), at once (``within=0``, judged here
    from the driver's count) or by the tick ``within`` after **this step**
    (a window the driver counts from the step). ``where`` narrows them:
    ``key`` (a keyed entity's key), ``resting`` and ``baby`` (True or
    False), and ``nbt``, paths to a value, ``{"present": bool}`` or
    ``{"at_least": n, "at_most": n}``. Never a player. Named, its count of
    ticks from the step is a measure."""

    __slots__ = ("_what", "_low", "_high", "_where", "_count", "_at_least",
                 "_at_most", "_within", "_name")
    op = "present"
    _fields = ("what", "low", "high", "where", "count", "at_least", "at_most",
               "within", "name")

    def __init__(self, what, low, high, where=None, *, count=None, at_least=None,
                 at_most=None, within=0, name=None):
        low, high = _corners(low, high, "Present")
        count, at_least, at_most = _range(count, at_least, at_most, _MOST_ENTITIES,
                                          "Present")
        self._set(what=_entity_type(what, "Present: what"), low=low, high=high,
                  where=_where(where, "Present: where"), count=count,
                  at_least=at_least, at_most=at_most,
                  within=_ranged(within, 0, _MAX_TICKS, "Present: within"),
                  name=_maybe_named(name, "Present: name"))

    count = property(lambda self: self._count, doc="How many, exactly, or None.")
    at_least = property(lambda self: self._at_least, doc="The fewest, or None.")
    at_most = property(lambda self: self._at_most, doc="The most, or None.")
    within = property(lambda self: self._within,
                      doc="Ticks after the step it may take.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")

    @property
    def where(self):
        """The narrowing asked, a new dict, or None."""
        return None if self._where is None else json.loads(self._where)

    @property
    def measure(self):
        return self._name

    def keys(self) -> tuple:
        where = self.where or {}
        return (where["key"],) if "key" in where else ()

    def _repr_parts(self) -> list:
        parts = [repr(self._what), repr(self._low), repr(self._high)]
        if self._where is not None:
            parts.append(repr(self.where))
        for name in ("count", "at_least", "at_most"):
            if getattr(self, "_" + name) is not None:
                parts.append(f"{name}={getattr(self, '_' + name)!r}")
        if self._within:
            parts.append(f"within={self._within!r}")
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        return parts

    def _params(self) -> dict:
        params = self._box_params()
        if self._where is not None:
            params["where"] = self.where
        for name in ("count", "at_least", "at_most"):
            if getattr(self, "_" + name) is not None:
                params[name] = getattr(self, "_" + name)
        if self._within:
            params["within"] = self._within
        if self._name is not None:
            params["name"] = self._name
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at_least", "at_most", "count", "from", "name",
                                        "to", "type", "where", "within"),
                         ("from", "to", "type"))
        return cls(params["type"], params["from"], params["to"], params.get("where"),
                   count=params.get("count"), at_least=params.get("at_least"),
                   at_most=params.get("at_most"), within=params.get("within", 0),
                   name=params.get("name"))

    def _moved(self, cell, keys):
        values = super()._moved(cell, keys)
        where = self.where
        if where is not None and "key" in where:
            where["key"] = keys(where["key"])
        values["where"] = where
        return values

    def _remade(self, values):
        return Present(values["what"], values["low"], values["high"], values["where"],
                       count=values["count"], at_least=values["at_least"],
                       at_most=values["at_most"], within=values["within"],
                       name=values["name"])

    def _span(self):
        return (self._within, 0)

    def _ops(self):
        if self._within == 0:
            return (("count", frozenset()),)
        return (("wait_until", frozenset({"entities"})),)


class Entities(_BoxStep):
    """The live entities of type ``what`` in the box between two corners,
    counted and recorded under ``name``, never judged: with, of each, the
    NBT at the paths ``nbt`` names and the live brain's memories ``brain``
    names (each ``namespace:path``). Read at once; never a player."""

    __slots__ = ("_name", "_what", "_low", "_high", "_nbt", "_brain")
    op = "entities"
    _fields = ("name", "what", "low", "high", "nbt", "brain")

    def __init__(self, name, what, low, high, nbt=(), brain=()):
        low, high = _corners(low, high, "Entities")
        self._set(name=_named(name, "Entities: name"),
                  what=_entity_type(what, "Entities: what"), low=low, high=high,
                  nbt=_names(nbt, "Entities: nbt", _path),
                  brain=_names(brain, "Entities: brain", _an_id))

    name = property(lambda self: self._name, doc="The record's name.")
    nbt = property(lambda self: self._nbt, doc="The NBT paths read of each.")
    brain = property(lambda self: self._brain, doc="The memories read of each.")

    def _repr_parts(self) -> list:
        parts = [repr(self._name), repr(self._what), repr(self._low), repr(self._high)]
        if self._nbt:
            parts.append(f"nbt={self._nbt!r}")
        if self._brain:
            parts.append(f"brain={self._brain!r}")
        return parts

    def _params(self) -> dict:
        params = {"name": self._name, **self._box_params()}
        if self._nbt:
            params["nbt"] = list(self._nbt)
        if self._brain:
            params["brain"] = list(self._brain)
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("brain", "from", "name", "nbt", "to", "type"),
                         ("from", "name", "to", "type"))
        return cls(params["name"], params["type"], params["from"], params["to"],
                   params.get("nbt", ()), params.get("brain", ()))

    def _remade(self, values):
        return Entities(values["name"], values["what"], values["low"], values["high"],
                        values["nbt"], values["brain"])

    def _ops(self):
        return (("count", frozenset()),)


class Follow(Step):
    """One keyed entity, ``key``, recorded every ``every`` ticks (1 to 1200)
    for ``ticks`` ticks (1 to 240000) under ``name``, in the background, as
    :class:`Sample` records cells: its cell and motion, and the live brain's
    memories ``brain`` names and the flags ``flags`` names (``panic``,
    ``sleeping``), one bit a row each. It holds where every row found the
    key and, with ``moved`` given, where its rows hold more than one cell
    exactly when ``moved`` is True.

    ``expect`` judges those bits: it maps a memory of ``brain`` or a flag of
    ``flags`` to True, where some row must read it on (the memory present,
    the flag set) within the follow, or False, where no row may; a name it
    gives that the follow does not record is refused. Without it the bits
    are recorded and not judged, and the step's JSON is as it was."""

    __slots__ = ("_name", "_key", "_every", "_ticks", "_moved", "_brain", "_flags",
                 "_expect")
    op = "follow"
    _reaches = True
    _fields = ("name", "key", "every", "ticks", "moved", "brain", "flags", "expect")

    def __init__(self, name, key, every, ticks, moved=None, brain=(), flags=(), *,
                 expect=None):
        if moved is not None:
            _flag(moved, "Follow: moved")
        brain = _names(brain, "Follow: brain", _an_id)
        flags = _names(flags, "Follow: flags", _follow_flag)
        self._set(name=_named(name, "Follow: name"), key=_key(key, "Follow: key"),
                  every=_ranged(every, 1, 1200, "Follow: every"),
                  ticks=_ranged(ticks, 1, _MAX_TICKS, "Follow: ticks"), moved=moved,
                  brain=brain, flags=flags,
                  expect=_follow_expect(expect, brain, flags, "Follow: expect"))

    name = property(lambda self: self._name, doc="The sample's name.")
    key = property(lambda self: self._key, doc="The key followed.")
    every = property(lambda self: self._every, doc="Ticks between rows.")
    ticks = property(lambda self: self._ticks, doc="How long it records.")
    moved = property(lambda self: self._moved,
                     doc="Whether it must move (True), stay (False), or None.")
    brain = property(lambda self: self._brain, doc="The memories recorded.")
    flags = property(lambda self: self._flags, doc="The flags recorded.")

    @property
    def expect(self):
        """What the rows' bits must show, a new dict of a memory or a flag to
        True (on in some row) or False (on in none), or None."""
        return None if self._expect is None else json.loads(self._expect)

    def keys(self) -> tuple:
        return (self._key,)

    def _repr_parts(self) -> list:
        parts = [repr(self._name), repr(self._key), repr(self._every), repr(self._ticks)]
        if self._moved is not None:
            parts.append(f"moved={self._moved!r}")
        if self._brain:
            parts.append(f"brain={self._brain!r}")
        if self._flags:
            parts.append(f"flags={self._flags!r}")
        if self._expect is not None:
            parts.append(f"expect={self.expect!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"name": self._name, "key": self._key, "every": self._every,
                        "ticks": self._ticks}
        if self._moved is not None:
            params["moved"] = self._moved
        if self._brain:
            params["brain"] = list(self._brain)
        if self._flags:
            params["flags"] = list(self._flags)
        if self._expect is not None:
            params["expect"] = self.expect
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("brain", "every", "expect", "flags", "key",
                                        "moved", "name", "ticks"),
                         ("every", "key", "name", "ticks"))
        return cls(params["name"], params["key"], params["every"], params["ticks"],
                   params.get("moved"), params.get("brain", ()), params.get("flags", ()),
                   expect=params.get("expect"))

    def _with(self, key):
        return Follow(self._name, key, self._every, self._ticks, self._moved,
                      self._brain, self._flags, expect=self.expect)

    def _mapped(self, cell, props):
        return self._with(_mapped_key(self._key, cell))

    def _span(self):
        return (0, self._ticks)

    def _ops(self):
        return (("sample", frozenset({"entity"})),)


def _follow_expect(value, brain: tuple, flags: tuple, what: str):
    """A :class:`Follow`'s ``expect``: each memory of ``brain`` or flag of
    ``flags`` it names to True or False, as canonical JSON, or None."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or not value:
        raise NBTError(f"{what} maps a memory or a flag the follow records to True "
                       f"(on in some row) or False (on in none), not {value!r}")
    recorded = (*brain, *flags)
    out = {}
    for name, want in value.items():
        if name not in recorded:
            raise NBTError(f"{what} names {name!r}, which the follow does not record: "
                           f"it records {', '.join(recorded) or 'no memory and no flag'}")
        out[name] = _flag(want, f"{what}: {name}")
    return _json_text(out)


def _follow_flag(value, what: str) -> str:
    if value not in _FOLLOW_FLAGS:
        raise NBTError(f"{what} is one of {', '.join(_FOLLOW_FLAGS)}, not {value!r}")
    return value


class Discard(_BoxStep):
    """The live entities of type ``what`` in the box between two corners
    taken away, never a player. A stimulus; its corners may lie within the
    plan's reach, and no further."""

    __slots__ = ("_what", "_low", "_high")
    op = "discard"
    stimulus = True
    _fields = ("what", "low", "high")

    def __init__(self, what, low, high):
        low, high = _corners(low, high, "Discard")
        self._set(what=_entity_type(what, "Discard: what"), low=low, high=high)

    def _params(self) -> dict:
        return self._box_params()

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("from", "to", "type"), ("from", "to", "type"))
        return cls(params["type"], params["from"], params["to"])

    def _remade(self, values):
        return Discard(values["what"], values["low"], values["high"])


class Stand(_AtStep):
    """The copy's one player stood at the floor center of ``at`` -- the
    test framework's mock player, which is taken away as the execution
    ends. Setup: it stands before the wake, and a scenario stands at most
    one. Its cell may lie within the plan's reach. A player in the level is
    what lets the game take a monster away that is not persistent
    (:class:`Spawn`)."""

    __slots__ = ()
    op = "player"
    _reaches = True


class Hurt(_BoxStep):
    """The live entities of type ``what`` in the box between two corners
    hurt by ``amount`` (a number, 0 or more), ``by`` the copy's player
    (``player``, which needs a :class:`Stand` before it), a fall
    (``fall``) or nothing (``generic``). A stimulus."""

    __slots__ = ("_what", "_low", "_high", "_amount", "_by")
    op = "hurt"
    stimulus = True
    _fields = ("what", "low", "high", "amount", "by")

    def __init__(self, what, low, high, amount, by="player"):
        low, high = _corners(low, high, "Hurt")
        amount = _number(amount, "Hurt: amount")
        if amount < 0:
            raise NBTError(f"Hurt: amount is a number, 0 or more, not {amount!r}")
        if by not in _HURT_BY:
            raise NBTError(f"Hurt: by is one of {', '.join(_HURT_BY)}, not {by!r}")
        self._set(what=_entity_type(what, "Hurt: what"), low=low, high=high,
                  amount=amount, by=by)

    amount = property(lambda self: self._amount, doc="The damage.")
    by = property(lambda self: self._by, doc="player, fall or generic.")

    @property
    def _needs_player(self):
        return self._by == "player"

    def _repr_parts(self) -> list:
        parts = [repr(self._what), repr(self._low), repr(self._high), repr(self._amount)]
        if self._by != "player":
            parts.append(f"by={self._by!r}")
        return parts

    def _params(self) -> dict:
        params = {**self._box_params(), "amount": self._amount}
        if self._by != "player":
            params["by"] = self._by
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("amount", "by", "from", "to", "type"),
                         ("amount", "from", "to", "type"))
        return cls(params["type"], params["from"], params["to"], params["amount"],
                   params.get("by", "player"))

    def _remade(self, values):
        return Hurt(values["what"], values["low"], values["high"], values["amount"],
                    values["by"])


class UseItem(Step):
    """The copy's player uses ``item`` at ``at``: on the face ``face`` of
    the cell beside it that face names (``ItemStack.useOn``), or with no
    face, in the air at ``at`` (``Item.use``). What it makes is keyed
    ``used:<x>,<y>,<z>:<type>``. A stimulus that needs a :class:`Stand`
    before it; an item of :data:`EXPLOSIVES` needs an explosive plan. The
    face turns with the scenario."""

    __slots__ = ("_at", "_item", "_face")
    op = "use_item"
    stimulus = True
    _reaches = True
    _needs_player = True
    _fields = ("at", "item", "face")

    def __init__(self, at, item, face=None):
        if face is not None and face not in _FACES:
            raise NBTError(f"UseItem: face is one of {', '.join(_FACES)}, or None, "
                           f"not {face!r}")
        self._set(at=_place(at, "UseItem: at"), item=_item(item, "UseItem: item"),
                  face=face)

    at = property(lambda self: self._at, doc="The cell, or a port's name.")
    item = property(lambda self: self._item, doc="The item's whole id.")
    face = property(lambda self: self._face, doc="The face clicked, or None.")

    def _repr_parts(self) -> list:
        parts = [repr(self._at), repr(self._item)]
        if self._face is not None:
            parts.append(f"face={self._face!r}")
        return parts

    def _params(self) -> dict:
        params = {"at": _json_place(self._at), "item": self._item}
        if self._face is not None:
            params["face"] = self._face
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "face", "item"), ("at", "item"))
        return cls(params["at"], params["item"], params.get("face"))

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        face = self._face
        if face is not None and props is not None:
            face = props({"facing": face}, None)["facing"]
        return UseItem(cell(self._at), self._item, face)

    def _resolved(self, lookup):
        return UseItem(lookup(self._at), self._item, self._face)


class Ride(Step):
    """The copy's player rides the keyed entity ``key``. A stimulus that
    needs a :class:`Stand` before it."""

    __slots__ = ("_key",)
    op = "ride"
    stimulus = True
    _needs_player = True
    _fields = ("key",)

    def __init__(self, key):
        self._set(key=_key(key, "Ride: key"))

    key = property(lambda self: self._key, doc="The key ridden.")

    def keys(self) -> tuple:
        return (self._key,)

    def _params(self) -> dict:
        return {"key": self._key}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("key",), ("key",))
        return cls(params["key"])

    def _mapped(self, cell, props):
        return Ride(_mapped_key(self._key, cell))


class Effect(Step):
    """The effect ``id`` given the copy's player for ``ticks`` (1 to
    240000) at ``amplifier`` (0 to 255). A stimulus that needs a
    :class:`Stand` before it."""

    __slots__ = ("_id", "_ticks", "_amplifier")
    op = "effect"
    stimulus = True
    _needs_player = True
    _fields = ("id", "ticks", "amplifier")

    def __init__(self, id, ticks, amplifier=0):  # noqa: A002 -- the game's word
        self._set(id=_an_id(id, "Effect: id"),
                  ticks=_ranged(ticks, 1, _MAX_TICKS, "Effect: ticks"),
                  amplifier=_ranged(amplifier, 0, 255, "Effect: amplifier"))

    id = property(lambda self: self._id, doc="The effect's id.")
    ticks = property(lambda self: self._ticks, doc="How long it lasts.")
    amplifier = property(lambda self: self._amplifier, doc="Its amplifier.")

    def _repr_parts(self) -> list:
        parts = [repr(self._id), repr(self._ticks)]
        if self._amplifier:
            parts.append(f"amplifier={self._amplifier!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"id": self._id, "ticks": self._ticks}
        if self._amplifier:
            params["amplifier"] = self._amplifier
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("amplifier", "id", "ticks"), ("id", "ticks"))
        return cls(params["id"], params["ticks"], params.get("amplifier", 0))


class Raid(_AtStep):
    """A raid begun or extended at ``at`` for the copy's player, as the
    level's raids are asked to (``Raids.createOrExtendRaid``), and recorded
    with whether the cell is a village. A stimulus that needs a
    :class:`Stand` before it; its cell may lie within the plan's reach."""

    __slots__ = ()
    op = "raid"
    stimulus = True
    _reaches = True
    _needs_player = True


class Place(Step):
    """The block state ``state`` placed at ``at`` with a full update. A
    stimulus; its cell may lie within the plan's reach. The state is held
    to the game's registry (``blockinfo.check_state``) and kept as written,
    its properties turning with the scenario; a block of
    :data:`EXPLOSIVES` needs an explosive plan."""

    __slots__ = ("_at", "_state")
    op = "place"
    stimulus = True
    _reaches = True
    _fields = ("at", "state")

    def __init__(self, at, state):
        self._set(at=_place(at, "Place: at"), state=_a_state(state, "Place: state"))

    at = property(lambda self: self._at, doc="The cell, or a port's name.")
    state = property(lambda self: self._state, doc="The state's text.")

    @property
    def block(self) -> str:
        """The state's block id."""
        return BlockState.parse(self._state).name

    def _params(self) -> dict:
        return {"at": _json_place(self._at), "state": self._state}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "state"), ("at", "state"))
        return cls(params["at"], params["state"])

    def cells(self) -> tuple:
        return (self._at,)

    def _mapped(self, cell, props):
        state = BlockState.parse(self._state)
        if props is not None and state.properties:
            turned = props(dict(state.properties), state.name)
            state = BlockState(state.name, dict(turned))
        return Place(cell(self._at), str(state))

    def _resolved(self, lookup):
        return Place(lookup(self._at), self._state)


def _a_state(value, what: str) -> str:
    """A block state's text, held to the game's registry: refused as
    :func:`_a_block` refuses, and naming every property or value its block
    does not take."""
    if not isinstance(value, str):
        raise NBTError(f"{what} is a block state's text, not {value!r}")
    try:
        state = BlockState.parse(value)
    except (NBTError, ValueError) as error:
        raise NBTError(f"{what} is a block state's text, and {error}") from None
    _an_id(state.name, what)
    try:
        check_state(state)
    except IllegalBlock as refused:
        raise IllegalBlock(f"{what}: {refused}", suggestions=refused.suggestions) from None
    return str(state)


#: The most cells a :class:`Biome`'s ``expect`` may count: the driver
#: sums a fill's ``set`` in a Java ``int``.
_BIOME_SET_MOST = 2 ** 31 - 1


def _biome_expect(value, what: str):
    """A :class:`Biome`'s ``expect``: ``{"set": n}``, or ``{"set":
    {"at_least": n, "at_most": n}}`` with one or both bounds, each a whole
    number from 0 to 2 ** 31 - 1, the most the driver's Java ``int`` sums,
    as canonical JSON; or None."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or set(value) != {"set"}:
        raise NBTError(f"{what} asks set, the cells its fill sets, and nothing "
                       f"else: {{'set': n}} or {{'set': {{'at_least': n, "
                       f"'at_most': n}}}}, not {value!r}")
    want = value["set"]
    if isinstance(want, Mapping):
        unknown = sorted(set(want) - {"at_least", "at_most"})
        if unknown or not want:
            raise NBTError(f"{what}: set is a count or a range of at_least and "
                           f"at_most, not {dict(want)!r}")
        _, at_least, at_most = _range(None, want.get("at_least"), want.get("at_most"),
                                      _BIOME_SET_MOST, f"{what}: set")
        bounds = {key: bound for key, bound in (("at_least", at_least),
                                                ("at_most", at_most))
                  if bound is not None}
        return _json_text({"set": bounds})
    return _json_text({"set": _ranged(want, 0, _BIOME_SET_MOST, f"{what}: set")})


class Biome(Step):
    """The box between two corners filled with ``biome`` -- or, with no
    corners, the layout's own box, which the probe writes. Setup: it stands
    before the wake. Its corners may lie within the plan's reach, and no
    further.

    ``expect`` asks what the fill's event counts as ``set``, the game's
    quart cells it changed: ``{"set": n}``, or ``{"set": {"at_least": n,
    "at_most": n}}`` with one or both bounds. A fill of the biome its box
    already holds sets none, the driver's reading of the game's
    ``ERROR_NO_BIOMES_SET``. Without it the count is recorded and not
    judged, since the quart cells a box meets move with the copy's site;
    :meth:`holds` is the one test of a count against it. Left out, the
    step's JSON is what it always was."""

    __slots__ = ("_biome", "_low", "_high", "_expect")
    op = "biome"
    _reaches = True
    _fields = ("biome", "low", "high", "expect")

    def __init__(self, biome, low=None, high=None, *, expect=None):
        if (low is None) != (high is None):
            raise NBTError("Biome: give both corners of its box, or neither for the "
                           "layout's own")
        if low is not None:
            low, high = _corners(low, high, "Biome")
        self._set(biome=_an_id(biome, "Biome: biome"), low=low, high=high,
                  expect=_biome_expect(expect, "Biome: expect"))

    biome = property(lambda self: self._biome, doc="The biome's id.")
    low = property(lambda self: self._low, doc="The box's low corner, or None.")
    high = property(lambda self: self._high, doc="The box's high corner, or None.")

    @property
    def expect(self):
        """What the fill must set, a new dict, or None."""
        return None if self._expect is None else json.loads(self._expect)

    def holds(self, set_count) -> bool:
        """Whether a fill that set ``set_count`` cells holds this step's
        ``expect``: always, where it has none. ``set_count`` is a whole
        number from 0, or the step refuses it as no count."""
        if not _whole(set_count) or set_count < 0:
            raise NBTError(f"Biome: a fill sets a whole number of cells from 0, "
                           f"not {set_count!r}")
        if self._expect is None:
            return True
        want = self.expect["set"]
        if isinstance(want, int):
            return set_count == want
        return (want.get("at_least", 0) <= set_count
                and set_count <= want.get("at_most", _BIOME_SET_MOST))

    def _repr_parts(self) -> list:
        parts = [repr(self._biome)]
        if self._low is not None:
            parts += [repr(self._low), repr(self._high)]
        if self._expect is not None:
            parts.append(f"expect={self.expect!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"biome": self._biome}
        if self._low is not None:
            params["from"], params["to"] = _json_place(self._low), _json_place(self._high)
        if self._expect is not None:
            params["expect"] = self.expect
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("biome", "expect", "from", "to"), ("biome",))
        return cls(params["biome"], params.get("from"), params.get("to"),
                   expect=params.get("expect"))

    def cells(self) -> tuple:
        return () if self._low is None else (self._low, self._high)

    def _mapped(self, cell, props):
        if self._low is None:
            return self
        return Biome(self._biome, cell(self._low), cell(self._high), expect=self.expect)

    def _resolved(self, lookup):
        if self._low is None:
            return self
        return Biome(self._biome, lookup(self._low), lookup(self._high),
                     expect=self.expect)


class Structure(Step):
    """The start of the structure ``id`` laid over the box between two
    corners, so the game's spawn rules find the box inside it. Setup: it
    stands before the wake; its corners may lie within the plan's reach."""

    __slots__ = ("_id", "_low", "_high")
    op = "structure"
    _reaches = True
    _fields = ("id", "low", "high")

    def __init__(self, id, low, high):  # noqa: A002 -- the game's word
        low, high = _corners(low, high, "Structure")
        self._set(id=_an_id(id, "Structure: id"), low=low, high=high)

    id = property(lambda self: self._id, doc="The structure's id.")
    low = property(lambda self: self._low, doc="The box's low corner.")
    high = property(lambda self: self._high, doc="The box's high corner.")

    def _params(self) -> dict:
        return {"id": self._id, "from": _json_place(self._low),
                "to": _json_place(self._high)}

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("from", "id", "to"), ("from", "id", "to"))
        return cls(params["id"], params["from"], params["to"])

    def cells(self) -> tuple:
        return (self._low, self._high)

    def _mapped(self, cell, props):
        return Structure(self._id, cell(self._low), cell(self._high))

    def _resolved(self, lookup):
        return Structure(self._id, lookup(self._low), lookup(self._high))


#: The most a clock may be asked to read: a Java int, as the driver reads it.
_MOST_CLOCK = (1 << 31) - 1


class AwaitClock(Step):
    """Hold the steps until the overworld's clock reads ``at_least`` or
    more, or until ``within`` ticks (0 to 240000) after **this step**. The
    clock is absolute: it passes 24000 and never wraps, counted from the
    :class:`SetTime` a scenario that awaits it must set as its step 0.
    Never an assertion: named, its count of ticks from the step, or none,
    is a measure."""

    __slots__ = ("_at_least", "_within", "_name")
    op = "await_clock"
    _fields = ("at_least", "within", "name")

    def __init__(self, at_least, within, name=None):
        self._set(at_least=_ranged(at_least, 0, _MOST_CLOCK, "AwaitClock: at_least"),
                  within=_ranged(within, 0, _MAX_TICKS, "AwaitClock: within"),
                  name=_maybe_named(name, "AwaitClock: name"))

    at_least = property(lambda self: self._at_least, doc="The clock awaited.")
    within = property(lambda self: self._within, doc="Ticks after the step at most.")
    name = property(lambda self: self._name, doc="Its measure's name, or None.")

    @property
    def measure(self):
        return self._name

    def _repr_parts(self) -> list:
        parts = [repr(self._at_least), repr(self._within)]
        if self._name is not None:
            parts.append(f"name={self._name!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"at_least": self._at_least, "within": self._within}
        if self._name is not None:
            params["name"] = self._name
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at_least", "name", "within"),
                         ("at_least", "within"))
        return cls(params["at_least"], params["within"], params.get("name"))

    def _span(self):
        return (self._within, 0)

    def _ops(self):
        return (("wait_until", frozenset({"clock"})),)


#: What a :class:`Read` may read: each at a cell but ``player``.
_READS = ("fluid", "biome", "raid", "player", "mobs")


def _read_expect(value, what: str):
    """A :class:`Read`'s ``expect``: dotted paths of the event to what each
    holds, as canonical JSON, or None."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or not value:
        raise NBTError(f"{what} maps dotted paths of the read to what each holds, "
                       f"not {value!r}")
    return _json_text({_path(path, f"{what}: a path"): _predicate(want, f"{what}: {path}")
                       for path, want in value.items()})


class Read(Step):
    """One read the driver records under ``name``, named by exactly one of
    its keywords: ``fluid`` (the fluid at ``at``: its id, amount and whether
    it is a source), ``biome`` (the biome at ``at``), ``raid`` (the raid at
    ``at``, or none), ``player`` (the copy's player, with its effects; no
    cell, and a :class:`Stand` before it), or ``mobs``, a name of
    :data:`MOB_CATEGORIES` (the mobs of that category, with their weights,
    the generator's ``getMobsAt`` lists at ``at``, structures and biome
    with it). ``expect`` maps a dotted path of the read to a value,
    ``{"at_least": n, "at_most": n}`` or ``{"present": bool}``, and the read
    holds where each does; without it, the read is recorded and not judged.
    Read at once; its cell may lie within the plan's reach."""

    __slots__ = ("_name", "_at", "_read", "_mobs", "_expect")
    op = "read"
    _reaches = True
    _fields = ("name", "at", "read", "mobs", "expect")

    def __init__(self, name, at=None, *, fluid=False, biome=False, raid=False,
                 player=False, mobs=None, expect=None):
        asked = [word for word, given in (("fluid", fluid), ("biome", biome),
                                          ("raid", raid), ("player", player))
                 if _flag(given, f"Read: {word}")]
        if mobs is not None:
            if mobs not in MOB_CATEGORIES:
                raise NBTError(f"Read: mobs names a mob category, one of "
                               f"{', '.join(MOB_CATEGORIES)}, not {mobs!r}")
            asked.append("mobs")
        if len(asked) != 1:
            raise NBTError(f"Read names exactly one read, of {', '.join(_READS)}, "
                           f"and this names {', '.join(asked) or 'none'}")
        read = asked[0]
        if read == "player":
            if at is not None:
                raise NBTError(f"Read: the player is read where it stands, and names "
                               f"no cell, not {at!r}")
        else:
            at = _place(at, f"Read: at ({read} is read at a cell)")
        self._set(name=_named(name, "Read: name"), at=at, read=read, mobs=mobs,
                  expect=_read_expect(expect, "Read: expect"))

    name = property(lambda self: self._name, doc="The read's name.")
    at = property(lambda self: self._at, doc="The cell, a port's name, or None.")
    read = property(lambda self: self._read, doc="Which read: one of fluid, "
                    "biome, raid, player and mobs.")
    mobs = property(lambda self: self._mobs, doc="The mob category, or None.")

    @property
    def _needs_player(self):
        return self._read == "player"

    @property
    def expect(self):
        """What the read must hold, a new dict, or None."""
        return None if self._expect is None else json.loads(self._expect)

    def _repr_parts(self) -> list:
        parts = [repr(self._name)]
        if self._at is not None:
            parts.append(repr(self._at))
        parts.append(f"mobs={self._mobs!r}" if self._read == "mobs"
                     else f"{self._read}=True")
        if self._expect is not None:
            parts.append(f"expect={self.expect!r}")
        return parts

    def _params(self) -> dict:
        params: dict = {"name": self._name,
                        self._read: self._mobs if self._read == "mobs" else True}
        if self._at is not None:
            params["at"] = _json_place(self._at)
        if self._expect is not None:
            params["expect"] = self.expect
        return params

    @classmethod
    def _from_params(cls, data):
        params = _params(data, cls.op, ("at", "biome", "expect", "fluid", "mobs",
                                        "name", "player", "raid"), ("name",))
        return cls(params["name"], params.get("at"), fluid=params.get("fluid", False),
                   biome=params.get("biome", False), raid=params.get("raid", False),
                   player=params.get("player", False), mobs=params.get("mobs"),
                   expect=params.get("expect"))

    def _kwargs(self) -> dict:
        given = {"mobs": self._mobs} if self._read == "mobs" else {self._read: True}
        return {**given, "expect": self.expect}

    def cells(self) -> tuple:
        return () if self._at is None else (self._at,)

    def _mapped(self, cell, props):
        at = None if self._at is None else cell(self._at)
        return Read(self._name, at, **self._kwargs())

    def _resolved(self, lookup):
        at = None if self._at is None else lookup(self._at)
        return Read(self._name, at, **self._kwargs())

    def _ops(self):
        return (("record", frozenset({self._read})),)


#: The steps that work a machine. A window counts from the last of them.
STIMULI = (Use, Press, Pulse, Drop, SetTime, Put, Grow, Spawn, Discard, Hurt, UseItem,
           Ride, Effect, Raid, Place)

#: The steps that set a case up, before the wake: what stands where the
#: machine runs, never a stimulus.
_SETUP = (Stand, Biome, Structure)

#: Ops later formats bring, refused by name until then: none, since
#: format 5 brought ``spawn`` and ``player``.
_RESERVED: dict = {}

_BY_OP = {step.op: step for step in (Use, Press, Drop, Pulse, SetTime, Wait, Wake,
                                     Snapshot, WaitUntil, Delay, Sample, Put, Holds,
                                     Lying, Still, Grow, Spawn, Present, Entities,
                                     Follow, Discard, Stand, Hurt, UseItem, Ride,
                                     Effect, Raid, Place, Biome, Structure, AwaitClock,
                                     Read)}

#: The observations a step's name tells apart, so a scenario names each once.
_OBSERVATIONS = (Expect, Unchanged, WaitUntil, Delay, Holds, Lying, Still, Present,
                 Entities, AwaitClock, Read)

#: What the steps share, which no scenario holds as a step.
_ABSTRACT = (Step, _AtStep, _StateCheck, _CountStep, _BoxStep)

#: The steps a scenario of a positional layout holds only where its rule
#: declares it a stage (``stages()``; ``tools/probe_machines.py``'s
#: ``stage_faults``): each brings a mob, a player or the world's own
#: spawning, which no copy stood sixteen a row at every hash class can
#: carry. No committed positional case holds one.
STAGE_ONLY = (Spawn, Stand, Raid, Structure)

#: The stimuli a stage's stand-ins are, and those of a stage's own that a
#: signal scenario of its layout must hold too: a :class:`Put` matched by
#: its cell and item, a :class:`Place` by its cell and state, and a
#: :class:`Use`, a :class:`Press` and a :class:`Pulse` by their cell.
STAND_INS = (Put, Place, Use, Press, Pulse)


def stand_in_key(step) -> tuple:
    """What a stand-in is matched by (:data:`STAND_INS`): ``("put", at,
    item)``, ``("place", at, state)`` -- the state canonical, its block's
    defaults filled in and its properties in name order, so
    ``minecraft:grass_block`` and ``minecraft:grass_block[snowy=false]``
    are one -- or ``(op, at)``. ``at`` is as the step names it, a local
    cell or a port's name, and a port's name matches only the same name,
    never the cell the port stands at: a stage and its signal scenarios
    name a stimulus one way. A count, a slot and a pulse's length are left
    out, and that is what a match does not hold: that nine full slots, say,
    behave at every class as the one stack that ran there. Raises
    :class:`NBTError` for a step that is none of the five."""
    if isinstance(step, Put):
        return ("put", step.at, step.item)
    if isinstance(step, Place):
        return ("place", step.at, str(BlockState.parse(step.state).canonical()))
    if isinstance(step, (Use, Press, Pulse)):
        return (step.op, step.at)
    raise NBTError(f"a stand-in is a {', '.join(k.__name__ for k in STAND_INS)}, "
                   f"not {step!r}")


def _stand_in_words(step) -> str:
    """A stand-in in words, by what it is matched on."""
    key = stand_in_key(step)
    at = key[1]
    where = f"the port {at!r}" if isinstance(at, str) else str(tuple(at))
    if key[0] == "put":
        return f"a Put of {key[2]} at {where}"
    if key[0] == "place":
        return f"a Place of {key[2]} at {where}"
    return f"a {type(step).__name__} at {where}"


def unmet_stand_ins(stage, declared, signals) -> tuple:
    """What of a stage no signal scenario of its layout runs: each of
    ``declared`` -- the steps its rule says its mobs stand for -- and each
    :data:`STAND_INS` step of ``stage`` itself, a :class:`Scenario`, that no
    step of any of ``signals`` matches by :func:`stand_in_key`, each in
    words, in that order and each once. All in one layout's local cells,
    as each scenario is written. ``()`` where every one is met. Raises
    :class:`NBTError` for a declared step that is no stand-in."""
    if not isinstance(stage, Scenario):
        raise NBTError(f"a stage is a Scenario, not {stage!r}")
    met = {stand_in_key(step) for signal in signals for step in signal.steps
           if isinstance(step, STAND_INS)}
    asked = list(declared) + [step for step in stage.steps
                              if isinstance(step, STAND_INS)]
    unmet = []
    for step in asked:
        key = stand_in_key(step)
        if key not in met:
            words = _stand_in_words(step)
            if words not in unmet:
                unmet.append(words)
    return tuple(unmet)


def _read_at_once(step) -> bool:
    """Whether ``step`` is an observation the driver reads in the tick it
    comes to, holding nothing: an :class:`Expect`, :class:`Holds`,
    :class:`Lying` or :class:`Present` with ``within=0``, an
    :class:`Unchanged`, an :class:`Entities` or a :class:`Read`."""
    if isinstance(step, (Unchanged, Entities, Read)):
        return True
    return isinstance(step, (Expect, Holds, Lying, Present)) and step.within == 0


def _step_from_json(data) -> Step:
    if isinstance(data, (str, bytes, Mapping)) or not isinstance(data, (list, tuple)) \
            or len(data) != 2 or not isinstance(data[0], str):
        raise NBTError(f"a step is written [op, params], not {data!r}")
    op = data[0]
    if op in _RESERVED:
        raise NBTError(f"the step {op!r} is reserved: it arrives with phase "
                       f"{_RESERVED[op]}, and scenario format "
                       f"{SCENARIO_FORMAT} has no such step")
    if op == "expect":
        params = data[1]
        if isinstance(params, Mapping) and "unchanged_since" in params:
            return Unchanged._from_params(data)
        return Expect._from_params(data)
    kind = _BY_OP.get(op)
    if kind is None:
        raise NBTError(f"scenario format {SCENARIO_FORMAT} has no step "
                       f"{op!r}: it has {', '.join(sorted(set(_BY_OP) | {'expect'}))}")
    return kind._from_params(data)


# --------------------------------------------------------------------------
# A scenario's plan
# --------------------------------------------------------------------------

#: The trips a plan may name that carry no text of their own; the others are
#: ``biome: <error>``, ``raid: <error>`` and ``left: <type>``.
_PLAIN_TRIPS = ("escaped", "fuse_guard")
_TEXT_TRIPS = ("biome: ", "raid: ", "left: ")

#: A plan's fields, in constructor order, each with its default.
_PLAN_DEFAULTS = (("environment", "bench"), ("dimension", "minecraft:overworld"),
                  ("reach", 0), ("explosive", False), ("leaves", ()), ("trips", ()))


def _trip(value, what: str) -> str:
    if isinstance(value, str) and (value in _PLAIN_TRIPS or any(
            value.startswith(head) and value[len(head):].strip()
            for head in _TEXT_TRIPS)):
        return value
    raise NBTError(f"{what} is a containment finding -- escaped, fuse_guard, "
                   f"'biome: <error>', 'raid: <error>' or 'left: <type>' -- "
                   f"not {value!r}")


def _leaf(value, what: str) -> str:
    return _entity_type(value, what, anything=False)


class Plan:
    """What a scenario needs of the bench beside its steps: an immutable
    value with no cell in it, so a turn or a mirror carries it untouched.

    ``environment`` is one of :data:`ENVIRONMENT_NAMES` -- the bench's own
    rules (``bench``), or another set ``tools/game_harness.py`` names, each
    run in a server of its own; ``dimension`` one of :data:`DIMENSIONS`;
    ``reach`` (0 to 192) how far past the layout's box, each way and up and
    ``min(reach, 4)`` down, a format 5 step's cells may lie, which the
    driver forces and sweeps; ``explosive`` whether the scenario may make
    an explosive (:data:`EXPLOSIVES`); ``leaves`` the entity types (an id,
    a ``#tag`` or ``category:<name>``) the end sweep may find fresh without
    a finding; and ``trips`` the containment findings the case is built to
    meet -- ``escaped``, ``fuse_guard``, ``biome: <error>``, ``raid:
    <error>``, ``left: <type>`` -- every copy meeting exactly those. Both
    sequences are kept sorted, each entry once.

    Equal and hashable by its fields. :meth:`to_json` writes the fields
    that are not their defaults, the default plan an empty object."""

    __slots__ = ("_environment", "_dimension", "_reach", "_explosive", "_leaves",
                 "_trips")

    def __init__(self, environment="bench", dimension="minecraft:overworld", reach=0,
                 explosive=False, leaves=(), trips=()):
        if environment not in ENVIRONMENT_NAMES:
            raise NBTError(f"Plan: environment is one of {', '.join(ENVIRONMENT_NAMES)}, "
                           f"not {environment!r}")
        if dimension not in DIMENSIONS:
            raise NBTError(f"Plan: dimension is one of {', '.join(DIMENSIONS)}, "
                           f"not {dimension!r}")
        set_ = object.__setattr__
        set_(self, "_environment", environment)
        set_(self, "_dimension", dimension)
        set_(self, "_reach", _ranged(reach, 0, _MOST_REACH, "Plan: reach"))
        set_(self, "_explosive", _flag(explosive, "Plan: explosive"))
        set_(self, "_leaves", tuple(sorted(_names(leaves, "Plan: leaves", _leaf))))
        set_(self, "_trips", tuple(sorted(_names(trips, "Plan: trips", _trip))))

    def __setattr__(self, name, value):
        raise AttributeError("a Plan is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Plan is immutable")

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return Plan, tuple(getattr(self, "_" + name) for name, _ in _PLAN_DEFAULTS)

    environment = property(lambda self: self._environment, doc="The environment.")
    dimension = property(lambda self: self._dimension, doc="The dimension's id.")
    reach = property(lambda self: self._reach, doc="Blocks past the box, 0 to 192.")
    explosive = property(lambda self: self._explosive,
                         doc="Whether it may make an explosive.")
    leaves = property(lambda self: self._leaves,
                      doc="The entity types the sweep may find fresh, sorted.")
    trips = property(lambda self: self._trips,
                     doc="The containment findings it is built to meet, sorted.")

    def _key(self) -> tuple:
        return tuple(getattr(self, "_" + name) for name, _ in _PLAN_DEFAULTS)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Plan):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Plan,) + self._key())

    def __bool__(self) -> bool:
        """True where any field is not its default."""
        return bool(self.to_json())

    def __repr__(self) -> str:
        given = ", ".join(f"{name}={value!r}" for name, value in self.to_json().items())
        return f"Plan({given})"

    def to_json(self) -> dict:
        """The fields that are not their defaults, the sequences as lists."""
        out: dict = {}
        for name, default in _PLAN_DEFAULTS:
            value = getattr(self, "_" + name)
            if value != default:
                out[name] = list(value) if isinstance(value, tuple) else value
        return out

    @classmethod
    def from_json(cls, data) -> "Plan":
        """The plan :meth:`to_json` wrote. Raises :class:`NBTError` naming
        a field it does not have."""
        if not isinstance(data, Mapping):
            raise NBTError(f"a plan is a JSON object of its fields, not {data!r}")
        known = [name for name, _ in _PLAN_DEFAULTS]
        unknown = sorted(set(data) - set(known))
        if unknown:
            raise NBTError(f"scenario format {SCENARIO_FORMAT}: a plan has the fields "
                           f"{', '.join(known)}, not {unknown[0]!r}")
        return cls(**data)


_DEFAULT_PLAN = Plan()


def _spawned_key(key: str, spawned: Mapping, what: str) -> None:
    """A ``spawned:`` key held to the spawns before it: one named, and an
    index within its count (none where it made one)."""
    found = _SPAWN_KEY.match(key)
    if found is None:
        return
    name, index = found.group(1), found.group(2)
    if name not in spawned:
        raise NBTError(f"{what} names the key {key!r}, and no Spawn before it is "
                       f"named {name!r}")
    count = spawned[name]
    if count == 1 and index is not None:
        raise NBTError(f"{what} names the key {key!r}, and the Spawn {name!r} makes "
                       f"one, keyed spawned:{name}")
    if count > 1 and (index is None or int(index) > count):
        raise NBTError(f"{what} names the key {key!r}, and the Spawn {name!r} makes "
                       f"{count}, keyed spawned:{name}:1 to spawned:{name}:{count}")


def _explosive_check(step, plan: Plan, what: str) -> None:
    """A spawn, a placement or a use of an explosive (:data:`EXPLOSIVES`)
    refused where the plan is not explosive, and a put or a drop of an
    explosive item: a dispenser, or a hopper feeding one, makes an
    explosive of it, which no step names, so the driver's guard for one,
    the fuse sweep, runs only under an explosive plan."""
    if plan.explosive:
        return
    found = None
    if isinstance(step, Spawn):
        found = next((kind for kind in step.riders() if kind in EXPLOSIVES["types"]),
                     None)
    elif isinstance(step, Place) and step.block in EXPLOSIVES["blocks"]:
        found = step.block
    elif isinstance(step, UseItem) and step.item in EXPLOSIVES["items"]:
        found = step.item
    elif isinstance(step, (Put, Drop)) and step.item in EXPLOSIVES["items"]:
        raise NBTError(f"{what}, {step!r}, {'puts' if isinstance(step, Put) else 'drops'}"
                       f" an explosive item, {step.item}, which a dispenser makes an "
                       f"explosive, and the scenario's plan is not explosive: give it "
                       f"Plan(explosive=True)")
    if found is not None:
        raise NBTError(f"{what}, {step!r}, makes an explosive, {found}, and the "
                       f"scenario's plan is not explosive: give it "
                       f"Plan(explosive=True)")


# --------------------------------------------------------------------------
# Scenarios
# --------------------------------------------------------------------------


class Scenario:
    """A named sequence of steps: what the game is asked of a layout.

    ``name`` is ``[a-z][a-z0-9_]*``; ``steps`` a non-empty sequence of
    :class:`Step` values; ``plan`` a :class:`Plan`, or None for the default.
    Refused as made: no steps (an NBTError); a value that is not a step (a
    TypeError); two snapshots of one name; an :class:`Unchanged` naming no
    earlier snapshot, or comparing entities with one that took none; two
    named observations (:class:`Expect`, :class:`Unchanged`,
    :class:`WaitUntil`, :class:`Delay`, :class:`Holds`, :class:`Lying`,
    :class:`Still`, :class:`Present`, :class:`Entities`,
    :class:`AwaitClock`, :class:`Read`) of one name, since a failure is told
    apart by its step's name; two samples (:class:`Sample`,
    :class:`Follow`) of one name. Format 5 refuses besides: two
    :class:`Spawn` of one name, and a ``spawned:`` key naming no earlier
    spawn or past its count; a second :class:`Stand`, and a step that acts
    through the player (:class:`Effect`, :class:`Read` of the player,
    :class:`UseItem`, :class:`Ride`, :class:`Raid`, :class:`Hurt` by the
    player) with no :class:`Stand` before it; an explosive
    (:data:`EXPLOSIVES`) spawned, placed or used, or an explosive item put
    or dropped, without an explosive plan;
    a scenario that reads the clock (:attr:`clock`) without a
    :class:`SetTime` as its step 0; a :class:`SetTime`, or a scenario that
    reads the clock, whose plan's dimension is not the overworld, since the
    driver sets the overworld's clock alone; and ``leaves`` or ``trips`` in the plan
    of a scenario with no entities, which no sweep reads.
    Equal and hashable by name, steps and plan.
    """

    __slots__ = ("_name", "_steps", "_plan")

    def __init__(self, name, steps, plan=None):
        name = _named(name, "a scenario's name")
        if isinstance(steps, (str, bytes, Mapping)):
            raise TypeError(f"scenario {name!r}: steps is a sequence of "
                            f"steps, not {steps!r}")
        if plan is None:
            plan = _DEFAULT_PLAN
        elif not isinstance(plan, Plan):
            raise TypeError(f"scenario {name!r}: plan is a Plan, or None, not {plan!r}")
        steps = tuple(steps)
        if not steps:
            raise NBTError(f"scenario {name!r} has no steps")
        snapshots: dict = {}
        observed: set = set()
        samples: set = set()
        spawned: dict = {}
        stood = None
        for index, step in enumerate(steps):
            if not isinstance(step, Step) or type(step) in _ABSTRACT:
                raise TypeError(f"scenario {name!r}: step {index} is not a "
                                f"step value: {step!r}")
            if isinstance(step, Snapshot):
                if step.name in snapshots:
                    raise NBTError(f"scenario {name!r} takes two snapshots "
                                   f"named {step.name!r}")
                snapshots[step.name] = step
            elif isinstance(step, Unchanged):
                if step.since not in snapshots:
                    raise NBTError(f"scenario {name!r}: step {index} compares "
                                   f"with the snapshot {step.since!r}, which no "
                                   f"earlier step takes")
                if step.entities and not snapshots[step.since].entities:
                    raise NBTError(f"scenario {name!r}: step {index} compares the "
                                   f"entities with the snapshot {step.since!r}, "
                                   f"which took none: give that Snapshot "
                                   f"entities=True")
            if isinstance(step, (Sample, Follow)):
                if step.name in samples:
                    raise NBTError(f"scenario {name!r} takes two samples "
                                   f"named {step.name!r}")
                samples.add(step.name)
            label = step.name if isinstance(step, _OBSERVATIONS) else None
            if label is not None:
                if label in observed:
                    raise NBTError(f"scenario {name!r} names two observations "
                                   f"{label!r}")
                observed.add(label)
            if isinstance(step, Spawn):
                if step.name in spawned:
                    raise NBTError(f"scenario {name!r} spawns twice under the "
                                   f"name {step.name!r}: a spawn's name keys what "
                                   f"it makes")
                spawned[step.name] = step.count
            if isinstance(step, Stand):
                if stood is not None:
                    raise NBTError(f"scenario {name!r}: step {index} stands a "
                                   f"second player, and a copy has one (step "
                                   f"{stood} stood it)")
                stood = index
            if isinstance(step, SetTime) and plan.dimension != "minecraft:overworld":
                raise NBTError(f"scenario {name!r}: step {index}, {step!r}, sets "
                               f"the clock, and the case stands in "
                               f"{plan.dimension}: the driver sets the "
                               f"overworld's clock alone, and refuses a time "
                               f"in any other level")
            if step._needs_player and stood is None:
                raise NBTError(f"scenario {name!r}: step {index}, {step!r}, acts "
                               f"through the copy's player, and no Stand before "
                               f"it stands one")
            for key in step.keys():
                _spawned_key(key, spawned, f"scenario {name!r}: step {index}")
            _explosive_check(step, plan, f"scenario {name!r}: step {index}")
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "_steps", steps)
        object.__setattr__(self, "_plan", plan)
        why = ("its environment turns it" if plan.environment == "turning"
               else "an AwaitClock awaits it")
        if self.clock and plan.dimension != "minecraft:overworld":
            raise NBTError(f"scenario {name!r} reads the clock -- {why} -- and "
                           f"stands in {plan.dimension}: it must set the clock "
                           f"as its step 0, and the driver sets the overworld's "
                           f"clock alone, so it could never run")
        if self.clock and not isinstance(steps[0], SetTime):
            raise NBTError(f"scenario {name!r} reads the clock -- {why} "
                           f"-- and does not set it as its step 0: the clock "
                           f"runs through the chunk wait, so a case that does "
                           f"not set it starts at no known hour")
        if (plan.leaves or plan.trips) and not self.entities:
            raise NBTError(f"scenario {name!r}: its plan names "
                           f"{'leaves' if plan.leaves else 'trips'}, which the "
                           f"end sweep reads, and the scenario holds no entity "
                           f"step, so nothing sweeps it")

    def __setattr__(self, name, value):
        raise AttributeError("a Scenario is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Scenario is immutable")

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        if self._plan == _DEFAULT_PLAN:
            return Scenario, (self._name, self._steps)
        return Scenario, (self._name, self._steps, self._plan)

    @property
    def name(self) -> str:
        """The scenario's name; not in its digest."""
        return self._name

    @property
    def steps(self) -> tuple:
        """The steps, in order."""
        return self._steps

    @property
    def plan(self) -> Plan:
        """Its :class:`Plan`, the default where none was given."""
        return self._plan

    def ops(self) -> tuple:
        """``((op, keywords), ...)``: every driver op its steps compile to,
        with the keywords that decide what each asks, in step order."""
        return tuple(pair for step in self._steps for pair in step._ops())

    @property
    def entities(self) -> bool:
        """Derived: whether any step compiles to an op or keyword of
        :data:`ENTITY_OPS`, or the plan is explosive -- the driver's
        ``"entities": true``, never stated."""
        if self._plan.explosive:
            return True
        for op, keywords in self.ops():
            wanted = ENTITY_OPS.get(op)
            if wanted is not None and (not wanted or wanted & keywords):
                return True
        return False

    @property
    def clock(self) -> bool:
        """Derived: whether it reads the clock -- an :class:`AwaitClock`,
        or the ``turning`` environment."""
        return (self._plan.environment == "turning"
                or any(isinstance(step, AwaitClock) for step in self._steps))

    @property
    def players(self) -> int:
        """Derived: the players it stands, 0 or 1 (a :class:`Stand`)."""
        return sum(isinstance(step, Stand) for step in self._steps)

    def plan_record(self):
        """What a record's ``plan`` field says of it: the plan's fields that
        are not their defaults, and the derived three where each is not
        false; None where there is nothing to say, so a record without
        format 5's plan is written as it was."""
        out = self._plan.to_json()
        if self.entities:
            out["entities"] = True
        if self.clock:
            out["clock"] = True
        if self.players:
            out["players"] = self.players
        return out or None

    def __eq__(self, other) -> bool:
        if not isinstance(other, Scenario):
            return NotImplemented
        return ((self._name, self._steps, self._plan)
                == (other._name, other._steps, other._plan))

    def __hash__(self) -> int:
        if self._plan == _DEFAULT_PLAN:
            return hash((Scenario, self._name, self._steps))
        return hash((Scenario, self._name, self._steps, self._plan))

    def __repr__(self) -> str:
        if self._plan == _DEFAULT_PLAN:
            return f"Scenario({self._name!r}, {len(self._steps)} steps)"
        return f"Scenario({self._name!r}, {len(self._steps)} steps, {self._plan!r})"

    def poses(self) -> tuple:
        """The scenario's poses, ``((still_index, snapshot_index, name),
        ...)`` in step order: each :class:`Snapshot` whose nearest earlier
        step that is neither a snapshot nor an observation read at once --
        an :class:`Expect`, a :class:`Holds` or a :class:`Lying` with
        ``within=0``, or an :class:`Unchanged` -- is a :class:`Still`, with
        that step's index. Every step between the two is performed in the
        tick the ``Still`` ends, so the snapshot is of the still box. A
        scenario with no ``Still`` has none."""
        found = []
        for index, step in enumerate(self._steps):
            if not isinstance(step, Snapshot):
                continue
            for earlier in range(index - 1, -1, -1):
                prior = self._steps[earlier]
                if isinstance(prior, Snapshot) or _read_at_once(prior):
                    continue
                if isinstance(prior, Still):
                    found.append((earlier, index, step.name))
                break
        return tuple(found)

    def ports(self) -> tuple:
        """The port names its steps name, sorted: empty once resolved."""
        return tuple(sorted({c for c in self.cells() if isinstance(c, str)}))

    def resolved(self, ports) -> "Scenario":
        """This scenario with every port name replaced by its cell.

        ``ports`` is a mapping of name to cell, or an iterable of values
        with a ``name`` and a ``cell`` (``Port``). Raises :class:`NBTError`
        naming a port the steps name and ``ports`` does not hold."""
        table = {}
        if isinstance(ports, Mapping):
            items = ports.items()
        else:
            try:
                items = [(port.name, port.cell) for port in ports]
            except (AttributeError, TypeError):
                raise NBTError(f"scenario {self._name!r}: ports is a mapping "
                               f"of name to cell, or ports, not {ports!r}") from None
        for key, cell in items:
            table[key] = _cell(cell, f"port {key!r}")

        def lookup(place):
            if not isinstance(place, str):
                return place
            if place not in table:
                known = ", ".join(sorted(map(str, table))) or "none"
                raise NBTError(f"scenario {self._name!r} names the port "
                               f"{place!r}, and the ports given are {known}")
            return table[place]

        return Scenario(self._name, [step._resolved(lookup) for step in self._steps],
                        self._plan)

    def mapped(self, cell, props=None) -> "Scenario":
        """This scenario with every cell through ``cell(c)`` and every props
        mapping through ``props(p, block)``: an :class:`Expect`'s and a
        :class:`WaitUntil`'s, ``block`` the step's own, and both halves of a
        :class:`Delay`'s, ``block`` None. A props mapping goes in as a new
        dict and must come back a mapping of str to str. A :class:`Put`'s
        and a :class:`Holds`' cell go through ``cell`` as every cell does,
        and both corners of a :class:`Lying` or a :class:`Grow`, taken low
        and high again after, so a turned box stays a box, with a
        ``Grow``'s ``until`` cell; none of the four has props.
        Both of a case's compile paths turn their props here. Raises
        :class:`NBTError` for a scenario whose ports are not yet
        resolved."""
        names = self.ports()
        if names:
            raise NBTError(f"scenario {self._name!r} still names the ports "
                           f"{', '.join(names)}: resolve them before mapping it")

        def to_cell(place):
            return _cell(cell(place), f"scenario {self._name!r}: a mapped cell")

        return Scenario(self._name, [step._mapped(to_cell, props) for step in self._steps],
                        self._plan)

    def cells(self) -> tuple:
        """Every cell (or port name) a step names, in step order."""
        return tuple(c for step in self._steps for c in step.cells())

    def length(self) -> int:
        """The most ticks the steps take: waits, windows, timeouts and
        settles in sequence, and pulses and samples running beside them to
        their end."""
        clock = end = 0
        for step in self._steps:
            hold, background = step._span()
            end = max(end, clock + background)
            clock += hold
        return max(clock, end)

    def to_json(self) -> dict:
        """``{"name": ..., "steps": [[op, params], ...]}``, and ``"plan"``
        where the plan is not the default (:meth:`Plan.to_json`)."""
        out = {"name": self._name, "steps": [step.to_json() for step in self._steps]}
        plan = self._plan.to_json()
        if plan:
            out["plan"] = plan
        return out

    @classmethod
    def from_json(cls, data) -> "Scenario":
        """The scenario :meth:`to_json` wrote. Raises :class:`NBTError` for
        anything else, naming what it found."""
        if not isinstance(data, Mapping):
            raise NBTError(f"a scenario is a JSON object of 'name' and "
                           f"'steps', not {data!r}")
        unknown = sorted(set(data) - {"name", "steps", "plan"})
        if unknown or "name" not in data or "steps" not in data:
            raise NBTError(f"a scenario is a JSON object of 'name' and "
                           f"'steps', and 'plan' where it has one, and this one "
                           f"holds {sorted(data)}")
        steps = data["steps"]
        if not isinstance(steps, list):
            raise NBTError(f"scenario {data['name']!r}: its steps are a "
                           f"JSON list, not {steps!r}")
        plan = Plan.from_json(data["plan"]) if "plan" in data else None
        return cls(data["name"], [Step.from_json(step) for step in steps], plan)

    def digest(self) -> str:
        """The hex sha256 of the scenario's steps, written as canonical
        JSON after ``heaton-voxel scenario 1``, and, where the plan is not
        the default, ``\nplan `` and the canonical JSON of its fields that
        are not their defaults. Its name is not in it, so the digest of a
        scenario with the default plan is what it always was. Raises
        :class:`NBTError` while a port is left unresolved."""
        names = self.ports()
        if names:
            raise NBTError(f"scenario {self._name!r} still names the ports "
                           f"{', '.join(names)}: a digest is of cells")
        text = _json_text({"steps": [step.to_json() for step in self._steps]})
        plan = self._plan.to_json()
        if plan:
            text += "\nplan " + _json_text(plan)
        return hashlib.sha256(_DIGEST_HEADER + text.encode("ascii")).hexdigest()


# --------------------------------------------------------------------------
# A rig's verbs
# --------------------------------------------------------------------------

#: A rig's verbs, in the order ``rigs.STEP_VERBS`` lists them, each with the
#: lengths its tuple may have: a verb that may name its measure is one
#: longer with the name, written last.
_RIG_VERBS = {"wake": (2,), "use": (2,), "press": (2,), "drop": (4,), "delay": (6,),
              "expect": (4, 5), "put": (5,), "holds": (5, 6), "block": (4, 5),
              "lies": (6, 7), "wait": (2,), "snapshot": (2,), "unchanged": (2,),
              "still": (2, 3)}


def compile_rig_steps(steps, *, name: str = "rig") -> Scenario:
    """A rig's neutral steps (``craft.build.machines.rigs``) as a
    :class:`Scenario` named ``name``.

    ==================================================  ===========================
    rig step                                            step
    ==================================================  ===========================
    ``("wake", n)``                                     ``Wake(changes=n)``
    ``("use", c)``                                      ``Use(c)``
    ``("press", c)``                                    ``Press(c)``
    ``("drop", c, item, n)``                            ``Drop(c, item, n)``
    ``("delay", a, pa, b, pb, t)``                      ``Delay((a, pa), (b, pb),
                                                        t, timeout=t + 40,
                                                        name=f"delay_{i}")``
    ``("expect", c, props, w)``, or with ``name``       ``Expect(c, props,
                                                        within=w, name=name)``
    ``("put", c, item, n, slot)``                       ``Put(c, item, n,
                                                        slot=slot)``
    ``("holds", c, item, n, w)``, or with ``name``      ``Holds(c, item, n,
                                                        within=w, name=name)``
    ``("block", c, block, w)``, or with ``name``        ``Expect(c, block=block,
                                                        within=w, name=name)``
    ``("lies", c1, c2, item, n, w)``, or with ``name``  ``Lying(c1, c2, item, n,
                                                        within=w, name=name)``
    ``("wait", t)``                                     ``Wait(t)``
    ``("snapshot", name)``                              ``Snapshot(name)``
    ``("unchanged", since)``                            ``Unchanged(since,
                                                        block_entities=True)``
    ``("still", t)``, or with ``name``                  ``Still(timeout=t,
                                                        name=name)``
    ==================================================  ===========================

    Each verb's tuple is exactly one of its lengths: the five that may name
    their measure take the name last, one longer, and a name given that way
    is a name, never None. ``i`` counts the rig's delay steps from 1, so
    each delay is a recorded measure: a rig's first is ``delay_1``. An
    ``unchanged`` compares every block entity's whole text as well as every
    state, a hopper's ``TransferCooldown`` among it: a machine's hopper is
    written at 0, which is what an idle hopper's ticker sets it to whenever
    it is not cooling down (``HopperBlockEntity.pushItemsTick``, javap,
    26.3), so it holds still through a wake. The six verbs the rigs first
    spoke compile to the steps they always did, so no verdict pinned to a
    rig's scenario moves, and so do the seven format 2 added beside them;
    ``rigs.STEP_VERBS`` lists the fourteen in this table's order. Raises :class:`NBTError` naming a verb it does not have,
    a step of none of its verb's lengths, and anything the step it compiles
    to refuses.
    """
    out = []
    delays = 0
    for index, step in enumerate(steps):
        if isinstance(step, (str, bytes)) or not isinstance(step, (tuple, list)) \
                or not step or not isinstance(step[0], str):
            raise NBTError(f"rig step {index} is a tuple naming its verb, "
                           f"not {step!r}")
        verb = step[0]
        if verb not in _RIG_VERBS:
            raise NBTError(f"rig step {index} names the verb {verb!r}, and a "
                           f"rig's verbs are {', '.join(_RIG_VERBS)}")
        lengths = _RIG_VERBS[verb]
        if len(step) not in lengths:
            raise NBTError(f"rig step {index}, {verb!r}, is "
                           f"{' or '.join(map(str, lengths))} long, not "
                           f"{len(step)}: {step!r}")
        # The long form of a verb that may name its measure: its last item.
        label = (_named(step[-1], f"rig step {index}: name")
                 if len(step) > lengths[0] else None)
        if verb == "wake":
            out.append(Wake(changes=step[1]))
        elif verb == "use":
            out.append(Use(step[1]))
        elif verb == "press":
            out.append(Press(step[1]))
        elif verb == "drop":
            out.append(Drop(step[1], step[2], step[3]))
        elif verb == "delay":
            delays += 1
            _, first, first_props, then, then_props, ticks = step
            ticks = _ranged(ticks, 0, _MAX_TICKS - 40, f"rig step {index}: ticks")
            out.append(Delay((first, first_props), (then, then_props), ticks,
                             timeout=ticks + 40, name=f"delay_{delays}"))
        elif verb == "expect":
            out.append(Expect(step[1], step[2], within=step[3], name=label))
        elif verb == "put":
            out.append(Put(step[1], step[2], step[3], slot=step[4]))
        elif verb == "holds":
            out.append(Holds(step[1], step[2], step[3], within=step[4], name=label))
        elif verb == "block":
            out.append(Expect(step[1], block=step[2], within=step[3], name=label))
        elif verb == "lies":
            out.append(Lying(step[1], step[2], step[3], step[4], within=step[5],
                             name=label))
        elif verb == "wait":
            out.append(Wait(step[1]))
        elif verb == "snapshot":
            out.append(Snapshot(step[1]))
        elif verb == "still":
            out.append(Still(timeout=step[1], name=label))
        else:
            out.append(Unchanged(step[1], block_entities=True))
    return Scenario(name, out)


# --------------------------------------------------------------------------
# Layouts, frames and cases
# --------------------------------------------------------------------------

#: The four facings, in ``Frame``'s words: south is the identity, and each
#: is one more clockwise quarter turn.
FACINGS = ("south", "west", "north", "east")

#: The eight turns and hands, unmirrored first.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True) for facing in FACINGS)

_QUARTERS = {facing: quarter for quarter, facing in enumerate(FACINGS)}

#: The blocks that reach a position-ordered collection: the wire
#: evaluator's set, and the map a piston's stroke clears its cells by.
POSITIONAL_BLOCKS = frozenset({"minecraft:redstone_wire", "minecraft:piston",
                               "minecraft:sticky_piston", "minecraft:piston_head",
                               "minecraft:moving_piston"})

_VERDICT_WORDS = ("pass", "fail", "varies")


def _yzx(cell) -> tuple:
    """A cell's place in ``(y, z, x)`` order, the one order a layout keeps."""
    return (cell[1], cell[2], cell[0])


def _a_layout(schematic) -> Schematic:
    """``schematic`` if it is a Schematic, else a TypeError naming it."""
    if not isinstance(schematic, Schematic):
        raise TypeError(f"a layout is a Schematic, not {schematic!r}")
    return schematic


def _copied_tag(tag):
    """A copy of ``tag`` that shares nothing a caller can change, every tag
    of its own type: a list keeps its element type and an array its
    typecode, which ``copy.deepcopy`` does not keep."""
    if isinstance(tag, TagCompound):
        return TagCompound((key, _copied_tag(value)) for key, value in tag.items())
    if isinstance(tag, TagList):
        return TagList([_copied_tag(item) for item in tag], tag.element_type)
    if isinstance(tag, (TagByteArray, TagIntArray, TagLongArray)):
        return type(tag)(tag)
    return tag


def layout_cells(schematic) -> dict:
    """``{(x, y, z): BlockState}``: every cell of ``schematic`` holding
    neither one of the game's airs nor ``minecraft:structure_void``, keyed by
    the schematic's own coordinates, in ``(y, z, x)`` order. What its block
    entities and entities hold is :func:`layout_block_entities`' and
    :func:`layout_entities`', and :func:`schematic_digest` reads both.

    Raises :class:`NBTError` for a schematic holding no cell at all;
    ``TypeError`` for anything but a
    :class:`~heaton_voxel.schem.Schematic`."""
    _a_layout(schematic)
    palette = schematic.palette
    keep = [state.name not in AIR_BLOCKS and state.name != STRUCTURE_VOID
            for state in palette]
    indices = schematic.indices()
    width, height, length = schematic.size
    cells = {}
    position = 0
    for y in range(height):
        for z in range(length):
            for x in range(width):
                slot = indices[position]
                position += 1
                if keep[slot]:
                    cells[(x, y, z)] = palette[slot]
    if not cells:
        raise NBTError(f"a layout holds at least one block, and this "
                       f"{width}x{height}x{length} schematic holds only air "
                       f"and structure voids")
    return cells


def layout_block_entities(schematic) -> dict:
    """``{(x, y, z): TagCompound}``: every block entity ``schematic`` holds,
    keyed by its own cell in the schematic's coordinates, in ``(y, z, x)``
    order, each a copy, so nothing done to one moves the layout.
    ``TypeError`` for anything but a
    :class:`~heaton_voxel.schem.Schematic`."""
    held = _a_layout(schematic).block_entities
    return {cell: _copied_tag(held[cell]) for cell in sorted(held, key=_yzx)}


def layout_entities(schematic) -> list:
    """Every entity ``schematic`` holds, each a copy, in the schematic's own
    order: its ``Pos``, and a frame's or a painting's ``block_pos``, in the
    schematic's coordinates, as the schematic keeps them. ``TypeError`` for anything
    but a :class:`~heaton_voxel.schem.Schematic`."""
    return [_copied_tag(tag) for tag in _a_layout(schematic).entities]


#: The moving piston's class, whose block entity the game never makes where
#: none is stored: ``MovingPistonBlock.newBlockEntity`` gives none (javap,
#: 26.3).
_MOVING_PISTON = "MovingPistonBlock"


def _keepers_without(schematic, cells) -> list:
    """A fault for each cell of ``cells`` whose block keeps a block entity
    (``block_facts.block_entity_of``) and that ``schematic`` stores none
    for, in ``(y, z, x)`` order.

    The game places a layout through ``StructureTemplate.placeInWorld``,
    which sets such a block with no block entity data, and
    ``LevelChunk.setBlockState`` then makes it a fresh one through its
    block's ``newBlockEntity`` (javap, 26.3) -- a hopper at its fresh
    ``TransferCooldown`` of -1 -- which no line of the layout would say: a
    hopper stored bare and one stored as ``Contents.hopper()`` writes would
    place alike and digest apart. A moving piston (:data:`_MOVING_PISTON`)
    is the exception: the game makes it none, so placed it holds none, as
    its layout says."""
    stored = schematic.block_entities
    faults = []
    for cell, state in cells.items():
        if cell in stored or block_entity_of(state.name) is None \
                or _MOVING_PISTON in classes_of(state.name):
            continue
        faults.append(f"{cell} holds {state}, whose block keeps a block entity, and "
                      f"none is stored: placing the layout makes it a fresh one, and "
                      f"no pin would say what that holds")
    return faults


def _held_ids(tag) -> list:
    """The whole id of every item ``tag`` holds, a stack's under ``Items``
    or ``Item`` at any depth, a bare name minecraft's, in the tag's own
    order."""
    found = []

    def stacks(value):
        if isinstance(value, TagCompound):
            yield value
        elif isinstance(value, TagList):
            for element in value:
                if isinstance(element, TagCompound):
                    yield element

    def walk(compound):
        for key, value in compound.items():
            if key in ("Items", "Item"):
                for stack in stacks(value):
                    item = stack.get("id")
                    if isinstance(item, str):
                        found.append(item if ":" in item else "minecraft:" + item)
            if isinstance(value, TagCompound):
                walk(value)
            elif isinstance(value, TagList):
                for element in value:
                    if isinstance(element, TagCompound):
                        walk(element)

    if isinstance(tag, TagCompound):
        walk(tag)
    return found


def layout_explosives(schematic) -> list:
    """Each explosive item (:data:`EXPLOSIVES` ``items``) that
    ``schematic``'s block entities and entities hold, as a phrase naming
    the item and where it is held -- ``"minecraft:tnt in the block entity
    at (1, 0, 2)"``, ``"minecraft:tnt in entity 0, at (3, 1, 0)"`` -- the
    block entities in ``(y, z, x)`` order, then the entities in the
    schematic's own. A dispenser makes an explosive of such an item --
    primed TNT of ``tnt``, a TNT minecart of ``tnt_minecart`` on a rail, a
    mob of a spawn egg -- and a hopper may carry one into a dispenser, so a
    layout holding one is planned explosive (:class:`Case` refuses it
    otherwise), as one holding an explosive block or entity is. Neither
    the driver's ``checkTemplate`` nor its fuse sweep looks inside a
    container. ``TypeError`` for anything but a
    :class:`~heaton_voxel.schem.Schematic`."""
    schematic = _a_layout(schematic)
    found = []
    stored = schematic.block_entities
    for cell in sorted(stored, key=_yzx):
        found += [f"{item} in the block entity at {cell}"
                  for item in _held_ids(stored[cell]) if item in EXPLOSIVES["items"]]
    for index, tag in enumerate(schematic.entities):
        held = [item for item in _held_ids(tag) if item in EXPLOSIVES["items"]]
        if not held:
            continue
        pos = tag.get("Pos") if isinstance(tag, TagCompound) else None
        where = f"entity {index}"
        if isinstance(pos, TagList) and len(pos) == 3 \
                and all(isinstance(value, (int, float)) for value in pos):
            where += f", at {tuple(math.floor(value) for value in pos)}"
        found += [f"{item} in {where}" for item in held]
    return found


def _read_contents(schematic, cells) -> tuple:
    """``(block_entities, entities)``: the tails ``layout.layout_digest``
    takes for ``schematic``'s block entities, ``{cell: "<kind>
    <canonical>"}``, and for its entities, ``[(anchor, "<kind> <on>
    <canonical>")]``, the side a frame or a painting hangs on its ``on``
    and a cart's written ``-`` -- each read as the
    game reads it, by ``Contents.read`` and ``Occupant.read`` at the
    schematic's DataVersion, an entity anchored at the cell it is read to
    stand in. ``cells`` is the schematic's :func:`layout_cells`. Raises
    :class:`NBTError` naming every one no layout can pin, and every block
    that keeps a block entity with none stored (:func:`_keepers_without`):
    :func:`schematic_digest` lists them."""
    version = schematic.data_version
    faults = []
    block_entities = {}
    for cell in sorted(schematic.block_entities, key=_yzx):
        where = f"the block entity at {cell}"
        state = cells.get(cell)
        if state is None:
            faults.append(f"{where} stands in a cell the layout holds no block "
                          f"in, and a block entity is a block's")
            continue
        try:
            held = Contents.read(schematic.block_entities[cell], version)
        except NBTError as error:
            faults.append(f"{where} does not read: {error}")
            continue
        unread = version_fault(version, noun(held.kind))
        own = kind_of(state.name)
        if unread is not None:
            faults.append(f"{where} is {noun(held.kind)} stored at DataVersion "
                          f"{version}, and {unread}")
        elif held.raw:
            faults.append(f"{where} is {held.describe()}")
        elif own != held.kind:
            faults.append(f"{where} is {noun(held.kind)}, and the {state.name} "
                          f"there holds "
                          f"{'no block entity' if own is None else noun(own)}: "
                          f"a block entity is the one its block holds")
        else:
            block_entities[cell] = f"{held.kind} {held.canonical()}"
    faults += _keepers_without(schematic, cells)
    entities = []
    for index, tag in enumerate(schematic.entities):
        try:
            placed = Occupant.read(tag, version)
        except NBTError as error:
            faults.append(f"entity {index} does not read: {error}")
            continue
        occupant = placed.occupant
        where = f"the entity at {placed.cell}"
        unread = entity_version_fault(version, noun(occupant.kind))
        if unread is not None:
            faults.append(f"{where} is {noun(occupant.kind)} stored at "
                          f"DataVersion {version}, and {unread}")
        elif occupant.raw:
            faults.append(f"{where} is {occupant.describe()}")
        else:
            entities.append((placed.cell, f"{occupant.kind} {occupant.on or '-'} "
                                          f"{occupant.canonical()}"))
    if faults:
        raise NBTError(f"a layout is pinned by what its block entities and "
                       f"entities hold as the game reads them, and in this one "
                       f"{'; '.join(faults)}")
    return block_entities, entities


def schematic_digest(schematic) -> str:
    """The layout digest of ``schematic`` (``layout.layout_digest``): its
    cells (:func:`layout_cells`), each block entity's line ending
    ``"<kind> <canonical>"`` and each entity's ``"<kind> <on>
    <canonical>"``, a cart's ``on`` written ``-`` -- what each holds as
    the game reads it (``Contents.read``, ``Occupant.read``) at the
    schematic's DataVersion, an entity anchored at the cell it is read to
    stand in. A case's ``placed``, and its ``pin`` where no circuit gives
    one. For a circuit ``c``, ``schematic_digest(c.to_schematic(dv))`` is
    ``c.layout_digest()``, and placed, ``placed_digest()``. A layout
    holding no block entity and no entity is written in format 1, so its
    digest is the one it always had.

    Raises :class:`NBTError`, naming every one, for a block entity or an
    entity that reads raw -- its kind one no contents case reads, or what
    it holds other than the value its kind writes would hold; a block
    entity stored at a DataVersion no block entity was read from the game
    at (``contents_facts.PROBED_VERSIONS``) and an entity at one no entity
    was read at (``contents_facts.ENTITY_VERSIONS``); a block entity in a
    cell holding no block, or of another kind than its block holds; one
    that does not read at all, naming no type or standing nowhere; a block
    that keeps a block entity with none stored, which the game makes a
    fresh one as it places the layout -- but a moving piston, which it
    makes none; and for all :func:`layout_cells` refuses."""
    cells = layout_cells(schematic)
    block_entities, entities = _read_contents(schematic, cells)
    return layout_digest(cells, block_entities=block_entities, entities=entities)


def rendering_digest(schematic):
    """What the game is handed of ``schematic``'s block entities and
    entities, as the hex sha256 of a text; None for a schematic holding
    neither.

    A layout's digest says what its block entities and entities are meant
    to hold (:func:`schematic_digest`), never the bytes a game version
    renders from that, so a change to how a value renders would move no
    pin. This digest is of the bytes: a line ``"{x} {y} {z} {snbt}"`` for
    each block entity, in ``(y, z, x)`` order of its cell in the
    schematic's coordinates, then a line ``"{snbt}"`` for each entity in
    the schematic's order, its ``UUID`` left out, since the game's
    structure placement gives every entity a fresh one
    (``StructureTemplate.placeEntities``, javap, 26.3); each ``snbt`` the
    tag as ``to_snbt`` writes it, each line ending in a newline, UTF-8. A
    family fixture records it, as ``rendered``, for each case whose layout
    holds either. The text is this module's own. ``TypeError`` for
    anything but a :class:`~heaton_voxel.schem.Schematic`."""
    held = _a_layout(schematic).block_entities
    if not held and not schematic.entities:
        return None
    lines = [f"{x} {y} {z} {to_snbt(held[(x, y, z)])}"
             for x, y, z in sorted(held, key=_yzx)]
    lines += [to_snbt(TagCompound((key, value) for key, value in tag.items()
                                  if key != "UUID"))
              for tag in schematic.entities]
    text = "".join(f"{line}\n" for line in lines)
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def _content(schematic) -> tuple:
    """What a schematic holds, for comparing two layouts: their size,
    DataVersion and every cell's state, air and voids included, and every
    block entity by its cell and its SNBT and every entity's SNBT, in the
    schematic's order."""
    palette = schematic.palette
    held = schematic.block_entities
    return (schematic.size, schematic.data_version,
            tuple(palette[slot] for slot in schematic.indices()),
            tuple((cell, to_snbt(held[cell])) for cell in sorted(held, key=_yzx)),
            tuple(to_snbt(tag) for tag in schematic.entities))


def _copy(schematic) -> Schematic:
    """A copy of a layout: a turn of no quarters copies every store, and
    the entities are copied again as they stand, since even that turn
    rewrites an entity's yaw into [-180, 180)."""
    copy = schematic.rotated(0)
    copy.entities = [_copied_tag(tag) for tag in schematic.entities]
    return copy


def _canonical(schematic) -> Schematic:
    """A copy of ``schematic`` with every state's defaults filled in, so a
    turn turns the property a state leaves unsaid as it turns the rest, and
    with copies of its block entities and entities, so a turned layout
    keeps them."""
    width, height, length = schematic.size
    copy = Schematic(width, height, length, schematic.data_version,
                     offset=schematic.offset)
    palette = [state.canonical() for state in schematic.palette]
    indices = schematic.indices()
    position = 0
    for y in range(height):
        for z in range(length):
            for x in range(width):
                copy.set_block(x, y, z, palette[indices[position]])
                position += 1
    copy.block_entities = {cell: _copied_tag(tag)
                           for cell, tag in schematic.block_entities.items()}
    copy.entities = [_copied_tag(tag) for tag in schematic.entities]
    return copy


def _frame(facing, mirrored, what: str) -> tuple[str, bool]:
    if (facing, mirrored) not in FRAMES or not isinstance(mirrored, bool):
        raise NBTError(f"{what}: a frame is a facing of {', '.join(FACINGS)} "
                       f"and mirrored True or False, not ({facing!r}, {mirrored!r})")
    return facing, mirrored


def _at_rest_rule(family: str, expect: str, scenario: Scenario, what: str) -> None:
    """The rules a case outside ``bench`` keeps: it expects a pass or a
    fail, it is woken with ``changes=0`` before it is worked, its wake is
    judged, and it sets the clock, if at all, once and first.

    A :class:`SetTime` as step 0 sets the stage and works no part of the
    machine, so it may stand before the first wake: every execution of the
    case sets the same time at its own tick 0, the tick it is placed, and
    none ever lives at another. A :class:`SetTime` anywhere else is
    refused. The runner starts a case's executions in one batch and each
    then waits on its own chunks, so they run staggered in one level with
    one clock, and a clock one of them sets after its start lands mid-step
    in the others (measured on 2026-11-30: a night light and a daylight
    clock, each setting the clock twice in one scenario, failed in six and
    four of their eight frames).

    Format 5's setup steps -- :class:`Stand`, :class:`Biome` and
    :class:`Structure` -- set the stage too, so they may stand before the
    wake beside a step 0 :class:`SetTime`, and only there: once the machine
    is awake the stage is set. Its stimuli need the wake before them as
    the old ones do. A scenario that reads the clock sets it as its step 0,
    which :class:`Scenario` holds of every family."""
    if expect not in _VERDICT_WORDS:
        raise NBTError(f"{what}: expect is one of {', '.join(_VERDICT_WORDS)}, "
                       f"not {expect!r}")
    if family == "bench":
        return
    if expect == "varies":
        raise NBTError(f"{what}: only the harness's own bench cases may "
                       f"expect 'varies'; a machine's case expects 'pass' or "
                       f"'fail'")
    awake = False
    for index, step in enumerate(scenario.steps):
        if isinstance(step, SetTime):
            if index == 0:
                continue
            raise NBTError(f"{what}: step {index}, {step!r}, sets the clock "
                           f"after the scenario has begun: a case's executions "
                           f"run staggered in one level with one clock, so a "
                           f"SetTime one of them reaches mid-scenario lands "
                           f"mid-step in the others; set the clock once, as "
                           f"step 0, and give each time a scenario of its own")
        if isinstance(step, _SETUP):
            if awake:
                raise NBTError(f"{what}: step {index}, {step!r}, sets the stage "
                               f"after the machine is awake: a Stand, a Biome or a "
                               f"Structure stands before the Wake(changes=0)")
            continue
        if isinstance(step, Wake):
            if step.changes is None:
                raise NBTError(f"{what}: step {index} wakes without judging "
                               f"(changes=None), which only the bench may do")
            if step.changes == 0:
                awake = True
        elif step.stimulus and not awake:
            raise NBTError(f"{what}: step {index}, {step!r}, is a stimulus "
                           f"before a Wake(changes=0) has held the machine at "
                           f"rest: a machine is written at rest, and its case "
                           f"wakes it first")


def _inside(cells, size, what: str, reach: int | None = None) -> None:
    """Every cell within the box ``size`` grown by one, the margin -- or,
    given a ``reach``, grown by one and ``reach`` more each way and up and
    ``min(reach, 4)`` more down, where a format 5 step may name cells."""
    if reach is None:
        for cell in cells:
            if not all(-1 <= c <= n for c, n in zip(cell, size)):
                raise NBTError(f"{what}: the cell {cell} lies outside the layout's "
                               f"{size[0]}x{size[1]}x{size[2]} box and the margin "
                               f"of one cell round it")
        return
    down = min(reach, 4)
    lows = (-1 - reach, -1 - down, -1 - reach)
    for cell in cells:
        if not all(low <= c <= n + reach for c, low, n in zip(cell, lows, size)):
            raise NBTError(f"{what}: the cell {cell} lies past the plan's reach, "
                           f"{reach} round the layout's {size[0]}x{size[1]}x{size[2]} "
                           f"box and its margin ({min(reach, 4)} down): name a "
                           f"reach that holds it, at most {_MOST_REACH}")


def _inside_steps(scenario: Scenario, size, what: str, origin=(0, 0, 0)) -> None:
    """Each step's cells, moved by ``origin``, within the layout's margin
    (:func:`_inside`), and a format 5 step's within its plan's reach."""
    reach = scenario.plan.reach
    for index, step in enumerate(scenario.steps):
        cells = [tuple(c + o for c, o in zip(cell, origin)) for cell in step.cells()]
        if step._reaches:
            _inside(cells, size, f"{what}, step {index} ({type(step).__name__})", reach)
        else:
            _inside(cells, size, what)


def _contained(local: Scenario, scenario: Scenario, layout, what: str) -> None:
    """Every :class:`Put` and :class:`Holds` of ``scenario``, compiled into
    ``layout``'s cells, at a container of the layout: a cell of its own box
    -- no margin -- whose block has slots (``block_entity_of``), and a
    put's slot one of them. Each refusal names the step and its cell as
    ``local`` writes them."""
    width, height, length = layout.size
    for index, (written, step) in enumerate(zip(local.steps, scenario.steps)):
        if not isinstance(step, (Put, Holds)) or step.at is None:
            # A Holds of a keyed entity (format 5) counts what the entity
            # holds, which the driver finds by its key.
            continue
        doing = (f"puts into {written.at}" if isinstance(step, Put)
                 else f"counts what {written.at} holds")
        x, y, z = step.at
        if not (0 <= x < width and 0 <= y < height and 0 <= z < length):
            raise NBTError(f"{what}: step {index} {doing}, outside the layout's "
                           f"{width}x{height}x{length} box, where no container "
                           f"of the layout stands")
        state = layout.get_block(x, y, z)
        found = block_entity_of(state.name)
        slots = found[1] if found is not None else None
        if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
            held = ("no block" if state.name in AIR_BLOCKS
                    or state.name == STRUCTURE_VOID
                    else f"{state.name}, which holds no items")
            raise NBTError(f"{what}: step {index} {doing}, where the layout "
                           f"holds {held}")
        if isinstance(step, Put) and step.slot >= slots:
            listed = "0" if slots == 1 else f"0 to {slots - 1}"
            raise NBTError(f"{what}: step {index} puts into slot {step.slot} of "
                           f"the {state.name} at {written.at}, which has "
                           f"{slots} slot{'' if slots == 1 else 's'}, {listed}")


class Case:
    """One layout, at one turn and hand, asked one scenario.

    Fields, each a read-only attribute:

    * ``rule`` -- a catalog rule's case id, a rig's id, or ``bench.<test>``;
    * ``family`` -- ``[a-z][a-z0-9_]*``, the fixture
      ``fixtures/machines/<family>.json`` it is vendored in;
    * ``facing``, ``mirrored`` -- the frame, one of :data:`FRAMES`;
    * ``pin`` -- the digest of the **unturned** layout, the verdict's key;
    * ``layout`` -- the **turned** layout that runs, without its margin,
      its block entities and entities with it: the case holds a copy of the
      schematic it was given, and each read gives a copy of that, so
      nothing done to either moves the layout away from ``placed``;
    * ``placed`` -- :func:`schematic_digest` of ``layout``;
    * ``local`` -- the scenario as written, in local cells;
    * ``scenario`` -- compiled: its cells in ``layout``'s coordinates;
    * ``expect`` -- ``"pass"``, ``"fail"`` or (``bench`` only) ``"varies"``.

    Refused (:class:`NBTError`, naming the rule): a layout that is not a
    schematic, or holds what :func:`schematic_digest` refuses; a frame not
    in :data:`FRAMES`; a ``pin`` that is not 64 hex; a ``placed`` other than
    the layout's digest; a scenario still naming a port, or two that are
    not one scenario turned; a compiled cell outside the layout's box grown
    by one; a :class:`Put` or a :class:`Holds` whose compiled cell is
    outside the layout's own box, or holds a block with no slots, and a put
    into a slot past that block's, each naming the step and its cell as
    written; and, outside ``bench``, an ``expect`` other than pass or fail,
    a stimulus before a ``Wake(changes=0)`` (a :class:`SetTime` as step 0
    excepted), a :class:`SetTime` anywhere but step 0, and a
    ``Wake(changes=None)``; and a layout whose block entities or entities
    hold an explosive item (:func:`layout_explosives`) under a plan that is
    not explosive.

    Immutable, and not hashable: it holds a schematic. Two cases are equal
    when every field is, a layout by what it holds.
    """

    __slots__ = ("_rule", "_family", "_facing", "_mirrored", "_pin", "_layout",
                 "_placed", "_local", "_scenario", "_expect", "_positional",
                 "_reference", "_size")
    __hash__ = None  # type: ignore[assignment]

    def __init__(self, rule, family, facing, mirrored, pin, layout, placed, local,
                 scenario, expect):
        if not isinstance(rule, str) or not rule or any(ch.isspace() for ch in rule):
            raise NBTError(f"a case's rule is a non-empty name with no spaces, "
                           f"not {rule!r}")
        what = f"case {rule}"
        _named(family, f"{what}: family")
        _frame(facing, mirrored, what)
        for label, digest in (("pin", pin), ("placed", placed)):
            if not isinstance(digest, str) or not _HEX64.match(digest):
                raise NBTError(f"{what}: {label} is a layout digest, 64 hex "
                               f"digits, not {digest!r}")
        if not isinstance(layout, Schematic):
            raise NBTError(f"{what}: its layout is a Schematic, not {layout!r}")
        cells = layout_cells(layout)
        try:
            block_entities, entities = _read_contents(layout, cells)
        except NBTError as error:
            raise NBTError(f"{what}: {error}") from None
        found = layout_digest(cells, block_entities=block_entities, entities=entities)
        if placed != found:
            raise NBTError(f"{what}: placed is {placed[:12]}..., and the layout "
                           f"it holds digests to {found[:12]}...")
        for label, value in (("local", local), ("scenario", scenario)):
            if not isinstance(value, Scenario):
                raise NBTError(f"{what}: {label} is a Scenario, not {value!r}")
            if value.ports():
                raise NBTError(f"{what}: its {label} scenario still names the "
                               f"ports {', '.join(value.ports())}")
        if (local.name != scenario.name or len(local.steps) != len(scenario.steps)
                or any(type(a) is not type(b)
                       for a, b in zip(local.steps, scenario.steps))):
            raise NBTError(f"{what}: its compiled scenario {scenario.name!r} is "
                           f"not its scenario {local.name!r} turned")
        if not isinstance(expect, str):
            raise NBTError(f"{what}: expect is one of {', '.join(_VERDICT_WORDS)}, "
                           f"not {expect!r}")
        _at_rest_rule(family, expect, local, what)
        _inside_steps(scenario, layout.size, f"{what}, scenario {scenario.name!r}")
        if local.plan != scenario.plan:
            raise NBTError(f"{what}: its compiled scenario {scenario.name!r} has "
                           f"another plan than its scenario: a turn carries a plan "
                           f"untouched")
        if not scenario.plan.explosive:
            held = layout_explosives(layout)
            if held:
                raise NBTError(f"{what}: its layout holds an explosive item, "
                               f"{'; '.join(held)}, which a dispenser makes an "
                               f"explosive, and its plan is not explosive: give "
                               f"its scenario Plan(explosive=True)")
        _contained(local, scenario, layout, what)
        set_ = object.__setattr__
        set_(self, "_rule", rule)
        set_(self, "_family", family)
        set_(self, "_facing", facing)
        set_(self, "_mirrored", mirrored)
        set_(self, "_pin", pin)
        set_(self, "_layout", _copy(layout))
        set_(self, "_placed", placed)
        set_(self, "_local", local)
        set_(self, "_scenario", scenario)
        set_(self, "_expect", expect)
        set_(self, "_positional",
             any(state.name in POSITIONAL_BLOCKS for state in cells.values()))
        corner, size = cells_box(cells)
        set_(self, "_reference", corner)
        set_(self, "_size", size)

    def __setattr__(self, name, value):
        raise AttributeError("a Case is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Case is immutable")

    def __reduce__(self):
        return Case, (self._rule, self._family, self._facing, self._mirrored,
                      self._pin, self._layout, self._placed, self._local,
                      self._scenario, self._expect)

    rule = property(lambda self: self._rule)
    family = property(lambda self: self._family)
    facing = property(lambda self: self._facing)
    mirrored = property(lambda self: self._mirrored)
    pin = property(lambda self: self._pin)
    layout = property(lambda self: _copy(self._layout))
    #: The size of :attr:`layout`, ``(width, height, length)``, without the
    #: copy a read of the layout itself makes.
    layout_size = property(lambda self: self._layout.size)
    placed = property(lambda self: self._placed)
    local = property(lambda self: self._local)
    scenario = property(lambda self: self._scenario)
    expect = property(lambda self: self._expect)

    @property
    def plan(self) -> "Plan":
        """The scenario's :class:`Plan`, read off it: a case holds no slot
        of its own for it, so no case id moves (the local scenario's digest
        names a plan that is not the default)."""
        return self._scenario.plan

    @property
    def id(self) -> str:
        """``"m"`` and 15 hex of the sha256 of ``rule|facing|mirrored|pin|``
        and the local scenario's digest: the test the runner knows it by."""
        key = (f"{self._rule}|{self._facing}|{self._mirrored}|{self._pin}|"
               f"{self._local.digest()}")
        return "m" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:15]

    @property
    def positional(self) -> bool:
        """Whether the layout holds dust or a piston: whether it reaches a
        position-ordered collection, so its behavior may depend on the
        site."""
        return self._positional

    @property
    def reference(self) -> tuple:
        """The low corner of the layout's cells, in its own coordinates:
        where a site's hash class is taken."""
        return self._reference

    @property
    def size(self) -> tuple:
        """The size of the layout's cells' box, which a hash class is taken
        with."""
        return self._size

    def __eq__(self, other) -> bool:
        if not isinstance(other, Case):
            return NotImplemented
        mine = (self._rule, self._family, self._facing, self._mirrored, self._pin,
                self._placed, self._local, self._scenario, self._expect)
        theirs = (other._rule, other._family, other._facing, other._mirrored,
                  other._pin, other._placed, other._local, other._scenario,
                  other._expect)
        return mine == theirs and _content(self._layout) == _content(other._layout)

    def __repr__(self) -> str:
        hand = ", mirrored" if self._mirrored else ""
        return (f"Case({self._rule!r}, {self._facing}{hand}, "
                f"scenario {self._local.name!r}, placed {self._placed[:12]}...)")


def _turn_props(mirrored: bool, quarters: int):
    """The frame's turn of a props mapping: mirrored along x when the frame
    is, then a clockwise quarter turn per quarter -- ``Frame.state``'s turn
    of the properties a state carries."""
    def turn(props, block):
        if mirrored:
            props = properties_mirrored(props, "x", block=block)
        for _ in range(quarters):
            props = properties_rotated_cw(props)
        return props
    return turn


def _turn_cell(origin, size, mirrored: bool, quarters: int):
    """A local cell's place in the turned layout: plus ``origin``, then
    ``x -> W - 1 - x`` when mirrored, then the map ``Schematic.rotated``
    applies for the quarters -- which holds for margin cells too."""
    ox, oy, oz = origin
    width, _, length = size

    def turn(cell):
        x, y, z = cell[0] + ox, cell[1] + oy, cell[2] + oz
        if mirrored:
            x = width - 1 - x
        if quarters == 1:
            return (length - 1 - z, y, x)
        if quarters == 2:
            return (width - 1 - x, y, length - 1 - z)
        if quarters == 3:
            return (z, y, width - 1 - x)
        return (x, y, z)
    return turn


def compile_cases(rule, family, layout, scenarios, *, origin=(0, 0, 0),
                  expect="pass", frames=FRAMES, pin=None) -> tuple:
    """The cases of a layout that is no circuit: one :class:`Case` a frame
    of ``frames`` and a scenario of ``scenarios``, frames first, each in the
    order given.

    ``layout`` is the unturned layout schematic; ``origin`` is the
    schematic cell where local ``(0, 0, 0)`` stands; ``scenarios`` hold
    local cells, their ports resolved. Each frame's layout is the unturned
    one, its states' defaults filled in, flipped along x when mirrored and
    then rotated a quarter turn clockwise per quarter of its facing (south
    0, west 1, north 2, east 3) -- the lower tier's flip-then-rotate, which
    turns its block entities' cells and its entities with it. Every
    scenario cell goes through the same map, and every props mapping
    through ``properties_mirrored(props, "x")`` when mirrored and then
    ``properties_rotated_cw`` per quarter, by :meth:`Scenario.mapped`.
    ``pin`` is :func:`schematic_digest` of the unturned layout unless given
    (a circuit's ``layout_digest()``, the same text), and ``placed`` each
    turned layout's.

    Refused (:class:`NBTError`, naming the rule): a layout that is not a
    schematic, or holds what :func:`schematic_digest` refuses, unturned or
    in a frame; a frame not in :data:`FRAMES`, or one twice; no scenario, a
    value that is not a scenario, two of one name, or one still naming a
    port; a scenario cell outside the layout's box grown by one, after
    ``origin``; in a frame that turns, a state carrying a direction the
    vocabulary cannot turn (``directional_leftovers``); and every rule
    :class:`Case` keeps.
    """
    if not isinstance(rule, str) or not rule or any(ch.isspace() for ch in rule):
        raise NBTError(f"a case's rule is a non-empty name with no spaces, "
                       f"not {rule!r}")
    what = f"rule {rule}"
    _named(family, f"{what}: family")
    if not isinstance(layout, Schematic):
        raise NBTError(f"{what}: its layout is a Schematic, not {layout!r}")
    cells = layout_cells(layout)
    try:
        block_entities, entities = _read_contents(layout, cells)
    except NBTError as error:
        raise NBTError(f"{what}: {error}") from None
    origin = _cell(origin, f"{what}: origin")
    if isinstance(scenarios, Scenario):
        scenarios = (scenarios,)
    scenarios = tuple(scenarios)
    if not scenarios:
        raise NBTError(f"{what}: a case needs a scenario, and none is given")
    names = set()
    for scenario in scenarios:
        if not isinstance(scenario, Scenario):
            raise NBTError(f"{what}: {scenario!r} is not a Scenario")
        if scenario.name in names:
            raise NBTError(f"{what} has two scenarios named {scenario.name!r}")
        names.add(scenario.name)
        if scenario.ports():
            raise NBTError(f"{what}: scenario {scenario.name!r} still names the "
                           f"ports {', '.join(scenario.ports())}")
        if not isinstance(expect, str):
            raise NBTError(f"{what}: expect is one of {', '.join(_VERDICT_WORDS)}, "
                           f"not {expect!r}")
        _at_rest_rule(family, expect, scenario, f"{what}, scenario {scenario.name!r}")
        _inside_steps(scenario, layout.size, f"{what}, scenario {scenario.name!r}",
                      origin)
    found = layout_digest(cells, block_entities=block_entities, entities=entities)
    if pin is None:
        pin = found
    elif not isinstance(pin, str) or not _HEX64.match(pin):
        raise NBTError(f"{what}: pin is a layout digest, 64 hex digits, not {pin!r}")
    elif pin != found:
        raise NBTError(f"{what}: the pin given, {pin[:12]}..., is not the digest "
                       f"of the layout given, {found[:12]}...: a verdict would be "
                       f"keyed to a layout that did not run")
    frames = tuple(frames)
    if not frames:
        raise NBTError(f"{what}: no frame is given, so no case would be made")
    seen = set()
    for facing, mirrored in frames:
        _frame(facing, mirrored, what)
        if (facing, mirrored) in seen:
            raise NBTError(f"{what}: the frame ({facing}, {mirrored}) is given twice")
        seen.add((facing, mirrored))
    if any(frame != ("south", False) for frame in frames):
        leftovers = directional_leftovers(sorted(
            {state.canonical() for state in cells.values()}, key=str))
        if leftovers:
            raise NBTError(f"{what} cannot be turned: {leftovers[0]}")
    base = _canonical(layout)
    cases = []
    for facing, mirrored in frames:
        quarters = _QUARTERS[facing]
        turned = base.flipped("x") if mirrored else base
        if quarters:
            # A turn of no quarters is none: the lower tier's would still
            # rewrite every entity's yaw into [-180, 180).
            turned = turned.rotated(90 * quarters)
        cell_map = _turn_cell(origin, layout.size, mirrored, quarters)
        props_map = _turn_props(mirrored, quarters)
        try:
            placed = schematic_digest(turned)
        except NBTError as error:
            hand = ", mirrored" if mirrored else ""
            raise NBTError(f"{what}, facing {facing}{hand}: {error}") from None
        for scenario in scenarios:
            cases.append(Case(rule, family, facing, mirrored, pin, turned, placed,
                              scenario, scenario.mapped(cell_map, props_map), expect))
    return tuple(cases)


# --------------------------------------------------------------------------
# Hash classes
# --------------------------------------------------------------------------

#: The classes an interior site falls in: ``low + 16 * high``.
INTERIOR_CLASSES = 256

#: The offset ``dx + 31 dy + 961 dz`` of the footprint's low corner, the
#: cell ``(-1, -1, -1)`` from the reference: ``-1 - 31 - 961``.
FOOTPRINT_LOW = -993

_UINT = 0xFFFFFFFF

#: The wire evaluator's set, filled as it fills it: the wire, then
#: ``Direction.values()``.
_SET_ORDER = (("self", (0, 0, 0)), ("down", (0, -1, 0)), ("up", (0, 1, 0)),
              ("north", (0, 0, -1)), ("south", (0, 0, 1)), ("west", (-1, 0, 0)),
              ("east", (1, 0, 0)))


def position_hash(x: int, y: int, z: int) -> int:
    """``Vec3i.hashCode`` of the cell: ``(y + 31 z) 31 + x`` as a Java int,
    wrapped to 32 bits and signed. Raises :class:`NBTError` for a coordinate
    that is not a whole number."""
    _cell((x, y, z), "a hashed cell")
    h = ((y + 31 * z) * 31 + x) & _UINT
    return h - (1 << 32) if h & 0x80000000 else h


def bucket(x: int, y: int, z: int) -> int:
    """The cell's bucket in a 16-bucket ``HashMap``: ``(h ^ h >>> 16) &
    15``, bits 0-3 of its hash xor bits 16-19."""
    h = position_hash(x, y, z) & _UINT
    return (h ^ (h >> 16)) & 15


def wire_set_order(x: int, y: int, z: int) -> tuple:
    """The default wire evaluator's set at a wire in the cell, as it is
    iterated: ``"self"`` and the six neighbors by name, the 16 buckets in
    ascending order and each bucket's chain in the order the evaluator
    added to it -- the wire, then down, up, north, south, west, east."""
    entries = []
    for index, (name, (dx, dy, dz)) in enumerate(_SET_ORDER):
        entries.append((bucket(x + dx, y + dy, z + dz), index, name))
    return tuple(name for _, _, name in sorted(entries))


#: How many entries one bucket of a ``HashMap`` of fewer than 64 buckets
#: holds before the next one grows the table: ``TREEIFY_THRESHOLD``, 8,
#: under ``MIN_TREEIFY_CAPACITY``, 64 (``java.util.HashMap``, javap, the
#: launcher's JDK).
_CHAIN_MOST = 8


def map_order(cells) -> tuple:
    """The cells in the order a 16-bucket ``HashMap`` filled with them, in
    the order given, is iterated: buckets ascending (:func:`bucket`), each
    bucket's chain in the order added -- the order a piston's
    ``moveBlocks`` walks the cells a travel vacates (javap, 26.3).
    :func:`wire_set_order` is this of a wire's seven cells.

    Raises :class:`NBTError` for a cell that is not three whole numbers, a
    cell given twice (a map holds each key once), more than
    ``MAX_PUSH_DEPTH`` (12) cells, and nine or more cells in one bucket:
    either would grow the table past 16 buckets (its 13th entry passes
    three quarters of 16; a ninth in one bucket resizes it), and its order
    would then be no function of a hash class. A set is refused with the
    rest that are no sequence: its order is nobody's.

    Pass every cell put, in the order put -- ``moveBlocks`` puts each cell
    of its ``getToPush`` before removing any, and the table grows on the
    puts -- and not only the cells left after its removes: those come out
    in the same order relative to one another, but a caller who passes
    only them is not checked for the growth its puts made."""
    if isinstance(cells, (str, bytes, Mapping, set, frozenset)) or not \
            isinstance(cells, Iterable):
        raise NBTError(f"map_order takes a sequence of cells, not {cells!r}")
    given = [_cell(cell, "map_order: a cell") for cell in cells]
    seen: set = set()
    for cell in given:
        if cell in seen:
            raise NBTError(f"map_order: the cell {cell} is given twice, and a "
                           f"map holds each key once")
        seen.add(cell)
    if len(given) > MAX_PUSH_DEPTH:
        raise NBTError(f"a piston's map holds at most {MAX_PUSH_DEPTH} cells "
                       f"(MAX_PUSH_DEPTH), not {len(given)}: past "
                       f"{MAX_PUSH_DEPTH} a HashMap grows beyond the 16 buckets "
                       f"a hash class speaks for")
    entries = [(bucket(*cell), index, cell) for index, cell in enumerate(given)]
    counts: dict = {}
    for number, _, _ in entries:
        counts[number] = counts.get(number, 0) + 1
    for number in sorted(counts):
        if counts[number] > _CHAIN_MOST:
            raise NBTError(f"{counts[number]} of these cells fall in bucket "
                           f"{number}: a HashMap grows at nine, and its order "
                           f"is then no function of a hash class")
    return tuple(cell for _, _, cell in sorted(entries))


class HashClass(NamedTuple):
    """Where a site falls among the orders the game's position-ordered
    collections can take. ``str`` gives ``"class 137"`` or ``"seamed,
    residue 0x8f3a1"``."""

    #: Bits 0-3 of the reference's hash.
    low: int
    #: Bits 16-19.
    high: int
    #: The hash mod 2**20, which fixes every bucket of every cell.
    residue: int
    #: Whether no footprint cell carries across a multiple of 2**16.
    interior: bool

    @property
    def index(self):
        """``low + 16 * high`` for an interior site, else None."""
        return self.low + 16 * self.high if self.interior else None

    def __str__(self) -> str:
        if self.interior:
            return f"class {self.index}"
        return f"seamed, residue 0x{self.residue:05x}"


def _size(size, what: str = "a hash class's size") -> tuple[int, int, int]:
    width, height, depth = _cell(size, what)
    if min(width, height, depth) < 1:
        raise NBTError(f"{what} is three whole numbers of 1 or more, "
                       f"not {size!r}")
    return width, height, depth


def _reach(size) -> int:
    """``W + 31 H + 961 D``: the footprint's high corner, ``(W, H, D)``
    from the reference, as an offset in hash."""
    width, height, depth = size
    return width + 31 * height + 961 * depth


def hash_class(reference, size) -> HashClass:
    """The hash class of a site: ``reference`` the world cell of the low
    corner of the layout's cells (``placed.corner()``), ``size`` the cells'
    box. Interior when ``993 <= L`` and ``L + W + 31 H + 961 D <= 65535``,
    ``L`` the low 16 bits of the reference's hash. Raises :class:`NBTError`
    for a reference that is not three whole numbers or a size that is not
    three whole numbers of 1 or more."""
    x, y, z = _cell(reference, "a hash class's reference")
    size = _size(size)
    h = position_hash(x, y, z) & _UINT
    word = h & 0xFFFF
    interior = -FOOTPRINT_LOW <= word and word + _reach(size) <= 0xFFFF
    return HashClass(h & 15, (h >> 16) & 15, h & 0xFFFFF, interior)


def site_class(reference, size):
    """``hash_class(reference, size).index``: the interior class, or None
    for a seamed site."""
    return hash_class(reference, size).index


def covers(verdict, reference, size) -> bool:
    """Whether ``verdict`` speaks for the site: a verdict that is not
    ``positional`` covers every site; another covers an interior site whose
    class it ran at and any site whose residue it ran at."""
    site = hash_class(reference, size)
    if not verdict.positional:
        return True
    return (site.interior and site.index in verdict.classes) or \
        site.residue in verdict.seams


def seamed_fraction(size) -> float:
    """The fraction of sites at which a layout of cells' box ``size`` is
    seamed: ``(W + 31 H + 961 D + 993) / 65536``, and 1 where no interior
    site exists."""
    return min(1.0, (_reach(_size(size)) - FOOTPRINT_LOW) / 65536)


#: The six directions :func:`nearest_interior` steps in, as (axis, sign).
_SHIFTS = ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))
_STEP = (1, 31, 961)


def nearest_interior(reference, size) -> tuple:
    """The shifts ``(dx, dy, dz)`` that move a site onto an interior one:
    for each of +x, -x, +y, -y, +z and -z, the nearest along it, sorted by
    distance (ties in that order). ``((0, 0, 0),)`` for a site that is
    interior already, and ``()`` for a size no interior site exists for."""
    site = hash_class(reference, size)
    if site.interior:
        return ((0, 0, 0),)
    reach = _reach(_size(size))
    top = 0xFFFF - reach
    if top < -FOOTPRINT_LOW:
        return ()
    word = position_hash(*_cell(reference, "a hash class's reference")) & 0xFFFF
    low = -FOOTPRINT_LOW
    found = []
    for order, (axis, sign) in enumerate(_SHIFTS):
        if axis == 0:
            # One block of x is one step of the hash: straight to the band's
            # nearer edge the way it points, round the 2**16 if it must.
            distance = ((low - word) if sign > 0 else (word - top)) % 0x10000
        else:
            step = sign * _STEP[axis]
            distance = next(d for d in range(1, 0x10001)
                            if low <= (word + step * d) & 0xFFFF <= top)
        shift = [0, 0, 0]
        shift[axis] = sign * distance
        found.append((distance, order, tuple(shift)))
    return tuple(shift for _, _, shift in sorted(found))


# --------------------------------------------------------------------------
# Ticker order
# --------------------------------------------------------------------------

_HOPPER = "minecraft:hopper"

#: How many hoppers act on one container, in words: four may push into it
#: from its sides and one from above, and one below it may pull.
_HOW_MANY = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}

#: The ways a hopper faces, and the halves a chest stands as.
_HOPPER_FACES = ("down", "north", "south", "west", "east")
_CHEST_TYPES = ("single", "left", "right")

#: Why a layout whose hoppers race over a container stands only in the
#: bench, the words every such sentence ends in.
_TICKER_WHY = ("in the order the game ticks block entities, which a world sets "
               "as it loads a chunk and no hash class covers; only the bench "
               "runs such a layout until a run can vary that order")


def _states(layout) -> dict:
    """``{cell: BlockState}`` of ``layout``: a Schematic's
    :func:`layout_cells`, or a mapping of cells to states."""
    if isinstance(layout, Schematic):
        cells = layout_cells(layout)
    elif isinstance(layout, Mapping):
        cells = {}
        for cell, state in layout.items():
            if not isinstance(state, BlockState):
                raise TypeError(f"a layout maps cells to block states, and "
                                f"{cell!r} holds {state!r}")
            cells[_cell(cell, "a layout's cell")] = state
    else:
        raise TypeError(f"a layout is a Schematic or a mapping of cells to "
                        f"block states, not {layout!r}")
    return cells


def _taken(state, key: str, values):
    """``state``'s ``key`` as the game loads it: the value given where it
    is one of ``values``, and otherwise its block's default -- a value left
    unsaid, or one the property does not parse, which the game leaves at
    the default state it reads from (``NbtUtils.setValueHelper``, javap,
    26.3)."""
    value = state.properties.get(key)
    if value in values:
        return value
    return BlockState(state.name).canonical().properties.get(key)


def _beside(cell, face: str) -> tuple:
    """The cell beside ``cell`` on its ``face`` side, one of the six."""
    if face in ("down", "up"):
        return (cell[0], cell[1] + (1 if face == "up" else -1), cell[2])
    dx, dz = COMPASS[face]
    return (cell[0] + dx, cell[1], cell[2] + dz)


def _chest_half(cell, states: dict):
    """The other half of the double chest whose one half stands at ``cell``,
    or None, paired as ``DoubleBlockCombiner.combineWithNeigbour`` pairs
    them (javap, 26.3): a chest block's half, ``type`` left or right, and
    beside it on the side ``ChestBlock.getConnectedDirection`` names --
    clockwise of its facing for left, counterclockwise for right -- the
    same block, the other half, facing alike."""
    state = states[cell]
    if "ChestBlock" not in classes_of(state.name):
        return None
    kind = _taken(state, "type", _CHEST_TYPES)
    facing = _taken(state, "facing", tuple(COMPASS))
    if kind not in ("left", "right") or facing not in COMPASS:
        return None
    other_cell = _beside(cell, turn(facing, 1 if kind == "left" else -1))
    other = states.get(other_cell)
    if other is None or other.name != state.name:
        return None
    other_kind = _taken(other, "type", _CHEST_TYPES)
    if (other_kind not in ("left", "right") or other_kind == kind
            or _taken(other, "facing", tuple(COMPASS)) != facing):
        return None
    return other_cell


#: What a hopper's ``enabled`` takes.
_ENABLED = ("true", "false")


def _idle_hopper(layout, cell, *, empty: bool):
    """The block entity ``layout`` stores at ``cell``, read by
    ``Contents.read`` at the layout's DataVersion, where it reads as a
    hopper at a ``TransferCooldown`` of 0 or less (None is the game's fresh
    -1) and, where ``empty``, holding nothing; else None, as wherever it
    cannot be said: no block entity stored, one that does not read or reads
    raw, or one of another kind."""
    tag = layout.block_entities.get(cell)
    if tag is None:
        return None
    try:
        held = Contents.read(tag, layout.data_version)
    except NBTError:
        return None
    if held.raw or held.kind != _HOPPER:
        return None
    if held.cooldown is not None and held.cooldown > 0:
        return None
    if empty and held.items:
        return None
    return held


def _has_room(held) -> bool:
    """Whether the hopper value ``held`` is short of the game's
    ``inventoryFull`` (``HopperBlockEntity``, javap, 26.3): a slot empty, or
    a stack short of its size. False where a stack's size cannot be said."""
    if len(held.items) < held.slots:
        return True
    try:
        return any(stack.count < stack_size(stack.item) for _, stack in held.items)
    except NBTError:
        return False


def _tap(cell, found, states, container, acting, pushes, layout) -> bool:
    """Whether the hopper at ``cell``, S, acted on by ``found``, is a tap
    (:func:`ticker_ordered` says what one is and why): read from a
    Schematic's block entities beside its states, and False for a mapping
    of states, which shows no contents, and wherever a condition fails or
    cannot be read."""
    if not isinstance(layout, Schematic) or states[cell].name != _HOPPER:
        return False
    if len(found) != 2 or sorted(verb for _, verb in found) != [
            "pulls from it", "pushes into it"]:
        return False
    feeder = next(at for at, verb in found if verb == "pulls from it")
    if feeder != _beside(cell, "down") \
            or any(verb == "pushes into it" for _, verb in acting.get(feeder, [])):
        return False
    if pushes.get(cell) not in container or _beside(cell, "up") in container:
        return False
    if pushes.get(feeder) in container:
        return False
    if any(_taken(states[at], "enabled", _ENABLED) != "true" for at in (cell, feeder)):
        return False
    if _idle_hopper(layout, cell, empty=True) is None:
        return False
    stock = _idle_hopper(layout, feeder, empty=False)
    if stock is None:
        return False
    drained = any(verb == "pulls from it" for _, verb in acting.get(feeder, []))
    return not drained or _has_room(stock)


#: The block entities whose container gives each face its own slots, a
#: furnace's, a smoker's and a blast furnace's
#: (``AbstractFurnaceBlockEntity``, javap, 26.3).
_FURNACES = frozenset({"minecraft:furnace", "minecraft:smoker",
                       "minecraft:blast_furnace"})


def _furnace_faces(cell, found, states) -> bool:
    """Whether the hoppers ``found`` acting on the container at ``cell``
    are a furnace's three faces (:func:`ticker_ordered` says why that is no
    race for what it smelts and burns, and why a wet sponge over a bucket
    is): its block entity a furnace's, a smoker's or a blast furnace's,
    and the hoppers at most one over it pushing down, at most one beside it
    pushing in and at most one under it pulling."""
    kind = block_entity_of(states[cell].name)
    if kind is None or kind[0] not in _FURNACES:
        return False
    faces = {"over": 0, "beside": 0, "under": 0}
    for at, verb in found:
        if verb == "pushes into it" and at == _beside(cell, "up"):
            faces["over"] += 1
        elif verb == "pushes into it" and at[1] == cell[1]:
            faces["beside"] += 1
        elif verb == "pulls from it" and at == _beside(cell, "down"):
            faces["under"] += 1
        else:
            return False
    return all(count <= 1 for count in faces.values())


#: The one item whose smelting turns what slot 1 holds: a wet sponge
#: finished over an empty bucket fills it with water
#: (``AbstractFurnaceBlockEntity.burn``, javap, 26.3).
_SLOT_ONE_TURNER = "minecraft:wet_sponge"


def _furnace_slot_one(layout) -> list:
    """The cells, in ``(y, z, x)`` order, of each furnace, smoker or blast
    furnace of ``layout`` that a hopper reaches slot 1 of: one beside it
    pushing in, or one under it, which pulls from it. Where a wet sponge is
    smelted in one, whether a bucket is in slot 1 in the tick it finishes
    can turn on the order the game ticks block entities in
    (:func:`ticker_ordered` says how), so the probe refuses, outside the
    bench, a case that brings a wet sponge to a layout naming one here.
    ``layout`` as :func:`ticker_ordered` takes it."""
    states = _states(layout)
    found = []
    for cell in sorted(states, key=_yzx):
        kind = block_entity_of(states[cell].name)
        if kind is None or kind[0] not in _FURNACES:
            continue
        under = states.get(_beside(cell, "down"))
        reached = under is not None and under.name == _HOPPER
        for face in ("north", "south", "east", "west"):
            at = _beside(cell, face)
            beside = states.get(at)
            if (beside is not None and beside.name == _HOPPER
                    and _beside(at, _taken(beside, "facing", _HOPPER_FACES)) == cell):
                reached = True
        if reached:
            found.append(cell)
    return found


def ticker_ordered(layout):
    """Why ``layout`` behaves as the order the game ticks its block entities
    in decides, or None: a sentence the probe prefixes with the case, which
    refuses such a layout outside the bench.

    A hopper acts when the game ticks its block entity
    (``HopperBlockEntity.pushItemsTick``, javap, 26.3): it pushes into the
    container its ``facing`` points at and pulls from the one above it. A
    copy the bench places ticks its block entities in ``(y, x, z)`` order of
    its turned layout wherever every block-entity block carries a tile, its
    block entity stored with it: a structure places the blocks carrying one
    after all the others, each run sorted ``(y, x, z)``
    (``StructureTemplate.addToLists`` and ``buildInfoList``, javap, 26.3),
    so a block stored with none takes its block entity, and its ticker,
    before every block that carries one. A world loading a chunk ticks them
    in the order its own map of them gives
    (``LevelChunk.registerAllBlockEntitiesAfterLevelLoad``), which no hash
    class reaches. A **container** is a cell whose block has
    slots (``block_facts.block_entity_of``), and a double chest's two
    halves are one: a hopper reaches a chest block's container through
    ``ChestBlock.getContainer``, which joins them
    (``HopperBlockEntity.getBlockContainer``, javap, 26.3). The sentence
    names the first container, in ``(y, z, x)`` order, that

    1. two or more hoppers act on, pushing into it or pulling from it, and
       that is no tap and no furnace fed on its three faces (both below); or
    2. is a hopper whose own push into a container races another hopper
       pulling from it.

    A hopper pushed into by one hopper and drained only by its own push is
    no race: ``tryMoveInItem`` sets an empty receiver's cooldown to ``8 -
    k``, ``k`` one where the receiver has ticked already this game tick
    (javap, 26.3), so its next push lands on one tick in either order, and
    a line of hoppers handing on is None. What a hopper cart, or a block a
    hopper reaches with no block entity (a composter), does is a later
    phase's to classify.

    A hopper's own **pickup** of item entities -- a hopper with no
    container over it takes what lies in the box over its cell
    (``HopperBlockEntity.suckInItems``) -- moves the tick an item enters a
    line of hoppers and never where it goes, wherever every hopper that can
    reach the item is in one line to one container: whichever of them takes
    it, the line hands it on to the same place. Both farms of the core
    set's third group rest on that, each item falling onto the line under
    it. Any other shape of pickup -- two lines that can reach one item, or
    a line and a hopper of another -- stays unclassified: nothing here reads
    where an item will lie, and None does not cover it. A pickup was never a
    refusal, and this sentence changes no answer.

    A **furnace** is no race for what it smelts and burns. A container
    whose block entity is a furnace's, a smoker's or a blast furnace's
    gives each face its own slots (``AbstractFurnaceBlockEntity``, javap,
    26.3): a hopper over it pushing down reaches slot 0 alone, what it
    smelts (``SLOTS_FOR_UP``); a hopper beside it pushing in reaches slot 1
    alone (``SLOTS_FOR_SIDES``), which takes fuel, or an empty bucket while
    it holds none (``canPlaceItem``); and a hopper under it pulls from
    slots 2 and 1 (``SLOTS_FOR_DOWN``), taking through the bottom what came
    out of slot 2 and, of slot 1, only an empty bucket or a water bucket
    (``canTakeItemThroughFace`` and the item tag
    ``furnace_fuel_bottom_takeable``). So where the hoppers acting on it
    are at most one over it pushing down, at most one beside it pushing in
    and at most one under it pulling, each reaches slots no other reaches,
    and for what it smelts and burns the order of their tickers and the
    furnace's own moves the tick an item moves on, by one, and never where
    it goes or how many are made. A bucket in slot 1 is the exception: a
    wet sponge finished while slot 1 holds an empty bucket fills it with
    water (``burn``), so where a bucket enters slot 1 from the side -- or is
    left there by a lava bucket burned (``consumeFuel``, its crafting
    remainder) -- and leaves it through the bottom, whether the bucket is
    there in the tick a sponge finishes, and so whether a water bucket is
    made, can turn on that order. No rule or scenario here smelts a wet
    sponge, and the probe refuses, outside the bench, a case that puts,
    drops or stores one where a hopper reaches a furnace's slot 1
    (:func:`_furnace_slot_one`). The
    smelter array of that group bore it out on 2026-12-01, in scratch, a
    furnace at each of one, two and three units fed so: the first ingot in
    its chest 210 ticks after the puts in every frame and count, all of them
    by 617 or 618 at two units by frame, and one trace in all 8 copies of
    every frame at ``--launches 2 --repeats 4``. Two hoppers on one face --
    two beside it, each pushing fuel into one slot -- or any other shape
    keeps its sentence.

    A **tap** is a hopper S that two hoppers act on where the order decides
    when an item moves and never where it goes. It is read from what a
    :class:`~heaton_voxel.schem.Schematic` stores beside its states, its
    block entities, through ``Contents.read`` at the schematic's
    DataVersion, so a mapping of states, which shows no contents, holds
    none. S is a tap where all of these hold:

    1. the hoppers acting on S are exactly two: one, P, pushing into it,
       and one, F, the hopper under it, pulling from it; and no hopper
       pushes into F;
    2. S's own push finds a container;
    3. no container stands over S, so S draws from nothing itself;
    4. F's own push finds no container, and S and F are each
       ``enabled=true`` as the game loads their states;
    5. S's stored block entity reads as a hopper holding nothing, and F's
       as a hopper, each at a ``TransferCooldown`` of 0 or less. What F
       holds is its own: a filter holds its stock; but where a hopper
       pulls from F, F's stored stacks leave it room, short of the game's
       ``inventoryFull``: a slot empty, or a stack short of its size.

    Wherever one fails or cannot be read -- no block entity stored, one
    that does not read, a mapping of bare states -- the tap's own sentence
    stands. Why, from the bytecode (``HopperBlockEntity``, javap, 26.3): an
    item pushed into an empty S sets S's cooldown to ``8 - k``
    (``tryMoveInItem``, which sets it only on an empty receiver not on a
    cooldown past 8), so S pushes it on 7 ticks later in either order; F,
    idle, pulls it in the tick it arrives or the next, as F ticks after P
    or before it; F then waits 8 (``tryMoveItems``' ``setCooldown(8)``),
    so it is off its cooldown at most 9 ticks after an arrival, while the
    next item comes at least 7 behind -- P is one pusher, which moves one
    item and then waits 8, or 7 where it was emptied and refilled in one
    tick -- and S holds it 7 ticks more. So which hopper takes each item is
    the same in every order, and only the tick of F's pull moves, by one,
    with everything in F's slice after it. Each condition is one the argument leans on. A second
    pusher (1) or a container over S (3) fills S on a schedule of its own:
    a model of ``pushItemsTick``, ``tryMoveItems`` and ``tryMoveInItem`` (a
    model, not the game) gives a chest of 20 over S the filter 21 and the
    line 19 in three tick orders, and 20 and 20 in the other three. With
    nothing to push into (2), S keeps what F does not take, and a head
    hopper nobody pushes into races its own push against the pull for a
    stack put into it by hand. F pushing into a container (4) acts on its
    own push's schedule, and a hopper pushing into an empty F (1) sets F's
    cooldown, either of which can bring F off its cooldown in the very
    tick S pushes on: a race between the two. A hopper locked (4) acts
    again when the lock lifts, which a layout at rest does not say. An S
    stored holding an item (5) goes to the filter in three orders and down
    the line in three, and an F stored at a cooldown of 8 takes four of
    five items in three orders and five in three, by the same model. A
    full F (5) takes nothing until the hopper under it makes room
    (``tryMoveItems`` sucks only where the hopper is not
    ``inventoryFull``), on that hopper's schedule, and where the room comes
    in the tick S pushes on, or the one before, the order of the three
    decides whether the filter or the line takes the item: an F full at 64
    with five more of its item coming, and the hopper under it at a
    cooldown of 7, gives the line none of them in 20 of the 24 orders of
    the four hoppers and one in 4, and at 8 one in 20 and none in 4, by the
    same model widened. That hopper's own cooldown is no answer, since
    where its schedule falls against an arrival is set by when the items
    come, which a layout at rest does not say; so a full F with a hopper
    under it is no tap, and an F with room is one, since what the hopper
    under it takes then never stops F taking an item from S.

    What stays dynamic, which no reading of a layout at rest classifies and
    None does not cover: S or F locked in play, a full line (S not empty
    when an item arrives), a stack put into S by hand, a dropper, a hopper
    cart or item entities feeding S, a hopper cart draining F, and a filter
    whose room for an item changes in play while something drains it --
    one that fills, or one emptied of a whole stack. A rule built on a tap
    says which of these it rules out, and how.

    A placed structure ticks F before P in every frame: P stands level with
    S (a hopper pushes down or sideways, and one over S is a container over
    it), F a block lower, and ``(y, x, z)`` sorts y first, so a vendored run
    shows one order. The other was shown by a development run on
    2026-11-29: the item sorters of three kinds and of one, their empty
    hoppers stored with no tile, so that the game makes those block
    entities, and their tickers, before every stored one, held in 32 of 32
    copies in all eight frames, each slice's measures one tick early (31,
    550 and 749; 727, 670 and 869), and with the lead alone made first,
    slice 0 alone moved (31, 727). No vendored case can hold that order:
    :func:`_keepers_without` refuses a block that keeps a block entity
    stored with none, and that run lifted the refusal in scratch.

    Each state is read as the game loads it: a property left unsaid, or at
    a value its block does not take, at its block's default -- a hopper
    facing down, a chest single. ``layout`` is a
    :class:`~heaton_voxel.schem.Schematic`, its cells named in its own
    coordinates, or a mapping of cells to block states; any other value is
    a ``TypeError``."""
    states = _states(layout)
    container = {}
    for cell in sorted(states, key=_yzx):
        found = block_entity_of(states[cell].name)
        slots = found[1] if found is not None else None
        if isinstance(slots, int) and not isinstance(slots, bool) and slots >= 1:
            container[cell] = cell
    for cell in sorted(container, key=_yzx):
        other = _chest_half(cell, states)
        if other in container:
            container[cell] = container[other] = min(cell, other, key=_yzx)
    acting: dict = {}
    pushes = {}
    for cell in sorted(states, key=_yzx):
        if states[cell].name != _HOPPER:
            continue
        into = _beside(cell, _taken(states[cell], "facing", _HOPPER_FACES))
        pushes[cell] = into
        if into in container:
            acting.setdefault(container[into], []).append((cell, "pushes into it"))
        source = _beside(cell, "up")
        if source in container:
            acting.setdefault(container[source], []).append((cell, "pulls from it"))
    for key in sorted(set(container.values()), key=_yzx):
        found = acting.get(key, [])
        halves = sorted((cell for cell, owner in container.items() if owner == key),
                        key=_yzx)
        name = states[key].name
        what = (f"the {name} at {key}" if len(halves) == 1
                else f"the double {name} at {halves[0]} and {halves[1]}")
        if len(found) >= 2:
            if _tap(key, found, states, container, acting, pushes, layout):
                continue
            if _furnace_faces(key, found, states):
                continue
            listed = ", ".join(f"{cell} {verb}" for cell, verb in found)
            return (f"{_HOW_MANY.get(len(found), len(found))} hoppers act on "
                    f"{what} -- {listed} -- {_TICKER_WHY}")
        target = pushes.get(key)
        if found and found[0][1] == "pulls from it" and target in container:
            return (f"two hoppers act on {what} -- its own push into the "
                    f"{states[target].name} at {target}, and {found[0][0]} "
                    f"pulling from it -- {_TICKER_WHY}")
    return None


# --------------------------------------------------------------------------
# Verdicts
# --------------------------------------------------------------------------

#: The verdict fixture's format.
FIXTURE_FORMAT = 1

#: Properties that are the build, or derived from it, and never play: a
#: vendored trace that changes one records it among the case's build
#: changes and never in ``proven.PLAYED``.
NEVER_PLAY = frozenset({"facing", "axis", "rotation", "half", "hinge", "face",
                        "attachment", "type", "mode", "delay", "inverted", "note",
                        "instrument", "orientation", "part", "shape", "north",
                        "south", "east", "west", "up", "down", "waterlogged"})

_HEADER_FIELDS = ("format", "family", "game", "data_version", "features",
                  "disabled", "bench", "protocol", "cases", "traces")

_CASE_FIELDS = ("rule", "facing", "mirrored", "scenario_name", "pin", "placed",
                "scenario", "compiled", "size", "expect", "verdict",
                "deterministic", "positional", "classes", "seams", "runs",
                "held", "trace", "wake_changes", "measures", "played",
                "build_changes", "groups", "failures", "spread")

_FAILURE_FIELDS = ("scenario", "expect", "launch", "repeat", "copy", "observed",
                   "tick")


class CaseRecord(NamedTuple):
    """One case of a family fixture, as vendored: what an aggregated
    verdict keeps no trace of."""

    rule: str
    facing: str
    mirrored: bool
    scenario_name: str
    pin: str
    placed: str
    #: The local scenario's digest.
    scenario: str
    #: "pass", "fail" or "varies".
    verdict: str
    deterministic: bool
    #: How many copies held, of ``copies``.
    held: int
    copies: int
    wake_changes: int
    #: Measure name to ticks, or None where it timed out; {} for none.
    measures: dict
    #: The fixture header's game.
    game: str
    #: The digest of what the game was handed of the case's block entities
    #: and entities (:func:`rendering_digest`); None where the record holds
    #: none, as no record of a layout holding neither does.
    rendered: str | None = None
    #: The reference cell of each seamed copy the planner stood, one for
    #: each of the record's ``seams`` and in their order; None where the
    #: record holds none.
    seam_refs: tuple | None = None
    #: For each pose of the case's scenario the game brought still, in
    #: order, its name and the travels the game showed since the pose
    #: before: ``((pose, (((x, y, z), word), ...)), ...)``, each cell the
    #: scenario's local one and each word one of :data:`TRAVELS`; None
    #: where the record holds none, as no record of a scenario without a
    #: pose does.
    travels: tuple | None = None
    #: The digest of the casing class of the rule's layout (the record's
    #: ``class``), or None where it holds none.
    klass: str | None = None
    #: The same of the layout as placed at the record's frame (its
    #: ``placed_class``), or None.
    placed_class: str | None = None
    #: The tiling digest of the rule's circuit (``Circuit.tiling_digest``,
    #: the record's ``tiling``), or None where its circuit declares no
    #: tiles.
    tiling: str | None = None
    #: The same of the tiling as placed at the record's frame (its
    #: ``placed_tiling``), or None.
    placed_tiling: str | None = None
    #: How many units the layout holds (its ``tiles``), or None.
    tiles: int | None = None
    #: What each unit holds of the tiles' item class, one sorted tuple of
    #: item ids a unit, or none where the tiles name no class (its
    #: ``items``); None where the record holds no tiling.
    items: tuple | None = None
    #: What the record's ``plan`` says (format 5): the scenario's plan
    #: fields that are not their defaults, and ``entities``, ``clock`` and
    #: ``players`` where each was derived; None where the record holds none,
    #: as no record of a scenario with the default plan and no entity does.
    plan: dict | None = None
    #: The record's ``containment`` (format 5): ``{"trips": [...],
    #: "swept": {...}}`` summed over its copies, or None where it holds
    #: none.
    containment: dict | None = None


def verdicts(pin) -> tuple:
    """Every vendored verdict pinned to ``pin``, one a frame in
    :data:`FRAMES` order: ``proven.VERDICTS.get(pin, ())``, read now."""
    return tuple(proven.VERDICTS.get(pin, ()))


def verdict_for(pin, facing, mirrored, *, verdicts=None):
    """The verdict pinned to ``pin`` at ``(facing, mirrored)``, or None.
    ``verdicts`` is a table of that shape, ``proven.VERDICTS`` (read now)
    when not given. Raises :class:`NBTError` for a frame not in
    :data:`FRAMES`."""
    _frame(facing, mirrored, f"the verdict for {str(pin)[:12]}...")
    table = proven.VERDICTS if verdicts is None else verdicts
    for verdict in table.get(pin, ()):
        if verdict.facing == facing and verdict.mirrored == mirrored:
            return verdict
    return None


def _refuse(source, where: str, message: str):
    raise NBTError(f"{source}: {where}{message}")


def _hex(value) -> bool:
    return isinstance(value, str) and bool(_HEX64.match(value))


def _check_header(data, source) -> None:
    if not isinstance(data, Mapping):
        _refuse(source, "", f"a verdict fixture is a JSON object, not {type(data).__name__}")
    if "format" not in data:
        _refuse(source, "", "the fixture has no field 'format'")
    if not _whole(data["format"]) or data["format"] != FIXTURE_FORMAT:
        _refuse(source, "", f"the fixture's format is {data['format']!r}, and "
                f"this reads format {FIXTURE_FORMAT} alone")
    for field in _HEADER_FIELDS:
        if field not in data:
            _refuse(source, "", f"the fixture has no field {field!r}")
    if not isinstance(data["family"], str) or not _NAME.match(data["family"]):
        _refuse(source, "", f"family is a name, not {data['family']!r}")
    if not isinstance(data["game"], str) or not data["game"]:
        _refuse(source, "", f"game is a version, not {data['game']!r}")
    if not _whole(data["data_version"]):
        _refuse(source, "", f"data_version is a whole number, not {data['data_version']!r}")
    for field in ("features", "disabled"):
        value = data[field]
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            _refuse(source, "", f"{field} is a list of names, not {value!r}")
    if not _hex(data["bench"]):
        _refuse(source, "", f"bench is a sha256, 64 hex digits, not {data['bench']!r}")
    if not _whole(data["protocol"]):
        _refuse(source, "", f"protocol is a whole number, not {data['protocol']!r}")
    if not isinstance(data["cases"], list):
        _refuse(source, "", f"cases is a list, not {data['cases']!r}")
    traces = data["traces"]
    if not isinstance(traces, Mapping) or not all(_hex(key) for key in traces):
        _refuse(source, "", "traces maps trace digests, 64 hex digits, to traces")


def _check_case(case, index: int, source) -> None:
    """The fields every reader of a fixture case relies on, and what its
    counts say of its verdict."""
    if not isinstance(case, Mapping):
        _refuse(source, f"case {index}: ", f"a case is a JSON object, not {case!r}")
    for field in _CASE_FIELDS:
        if field not in case:
            _refuse(source, f"case {index}: ", f"the case has no field {field!r}")
    where = f"case {index} ({case['rule']!r}): "

    def need(ok, message):
        if not ok:
            _refuse(source, where, message)

    need(isinstance(case["rule"], str) and case["rule"], f"rule is a name, not {case['rule']!r}")
    need(case["facing"] in FACINGS, f"facing is one of {', '.join(FACINGS)}, "
         f"not {case['facing']!r}")
    need(isinstance(case["mirrored"], bool), f"mirrored is true or false, not "
         f"{case['mirrored']!r}")
    need(isinstance(case["scenario_name"], str) and _NAME.match(case["scenario_name"]),
         f"scenario_name is a name, not {case['scenario_name']!r}")
    for field in ("pin", "placed", "scenario", "compiled"):
        need(_hex(case[field]), f"{field} is a digest, 64 hex digits, not {case[field]!r}")
    need(case["trace"] is None or _hex(case["trace"]),
         f"trace is a digest, 64 hex digits, or null, not {case['trace']!r}")
    size = case["size"]
    need(isinstance(size, list) and len(size) == 3
         and all(_whole(v) and v >= 1 for v in size),
         f"size is three whole numbers of 1 or more, not {size!r}")
    for field in ("expect", "verdict"):
        need(case[field] in _VERDICT_WORDS, f"{field} is one of "
             f"{', '.join(_VERDICT_WORDS)}, not {case[field]!r}")
    for field in ("deterministic", "positional"):
        need(isinstance(case[field], bool), f"{field} is true or false, not {case[field]!r}")
    classes = case["classes"]
    if classes != "all":
        need(isinstance(classes, list) and all(_whole(c) for c in classes),
             f"classes is \"all\" or a list of classes, not {classes!r}")
        bad = [c for c in classes if not 0 <= c < INTERIOR_CLASSES]
        need(not bad, f"classes holds {bad[0] if bad else None}, and a class is "
             f"0 to {INTERIOR_CLASSES - 1}")
        need(classes == sorted(set(classes)), "classes is sorted, each class once")
    seams = case["seams"]
    need(isinstance(seams, list) and all(_whole(s) for s in seams),
         f"seams is a list of residues, not {seams!r}")
    bad = [s for s in seams if not 0 <= s < 1 << 20]
    need(not bad, f"seams holds {bad[0] if bad else None}, and a residue is 0 "
         f"to {(1 << 20) - 1}")
    need(seams == sorted(set(seams)), "seams is sorted, each residue once")
    rendered = case.get("rendered")
    need(rendered is None or _hex(rendered), f"rendered is a digest, 64 hex "
         f"digits, or absent, not {rendered!r}")
    refs = case.get("seam_refs")
    if refs is not None:
        need(isinstance(refs, list) and all(
            isinstance(ref, list) and len(ref) == 3 and all(_whole(v) for v in ref)
            for ref in refs),
            f"seam_refs is a list of cells, three whole numbers each, not {refs!r}")
        need(len(refs) == len(seams), f"seam_refs names {len(refs)} cells and "
             f"seams {len(seams)} residues, and each seamed residue has the one "
             f"reference cell its copy stood at")
    need(classes or seams, "the case names no class and no seam, and every copy "
         "stood at an interior class or a seamed residue")
    for field in ("class", "placed_class"):
        value = case.get(field)
        need(value is None or _hex(value), f"{field} is a digest, 64 hex "
             f"digits, or absent, not {value!r}")
    need((case.get("class") is None) == (case.get("placed_class") is None),
         "class and placed_class are written together, or neither is: a "
         "class is looked up by both")
    _check_tiling(case, need)
    _check_plan_fields(case, need)
    stage = case.get("stage")
    need(stage is None or stage is True, f"stage is written true, or left "
         f"out, not {stage!r}: a record says it is a stage only where it is one")
    need(stage is None or case["positional"], "the case is a stage, and its "
         "layout is not positional: a layout with no dust or piston runs one "
         "copy an execution already, so no scenario of it is a stage")
    if case.get("travels") is not None:
        need(_travels_shaped(case["travels"]), f"travels is a list of [pose, "
             f"[[x, y, z, \"extend\" or \"retract\"], ...]], not "
             f"{case['travels']!r}")
        poses = [pose for pose, _ in case["travels"]]
        need(len(poses) == len(set(poses)), f"travels names a pose twice, in "
             f"{poses}, and it holds one entry a pose, in order")
    runs = case["runs"]
    need(isinstance(runs, Mapping) and all(_whole(runs.get(k)) for k in
                                           ("launches", "repeats", "copies")),
         f"runs holds whole numbers of launches, repeats and copies, not {runs!r}")
    for field in ("held", "wake_changes"):
        need(_whole(case[field]), f"{field} is a whole number, not {case[field]!r}")
    copies, held = runs["copies"], case["held"]
    need(copies >= 1, f"runs.copies is {copies}, and a vendored case placed "
         f"at least one copy")
    need(0 <= held <= copies, f"held is {held}, outside 0 to its {copies} copies")
    for field in ("measures", "played", "build_changes", "spread"):
        need(case[field] is None or isinstance(case[field], Mapping),
             f"{field} is an object or null, not {case[field]!r}")
    measures = case["measures"] or {}
    need(all(isinstance(k, str) for k in measures), "measures are named")
    for field in ("groups", "failures"):
        need(case[field] is None or isinstance(case[field], list),
             f"{field} is a list or null, not {case[field]!r}")
    if case["verdict"] == "fail":
        failures = case["failures"] or []
        need(failures and all(isinstance(f, Mapping) and set(_FAILURE_FIELDS) <= set(f)
                              for f in failures),
             f"a case that failed names its failures, each of "
             f"{', '.join(_FAILURE_FIELDS)}")
    if case["verdict"] == "varies":
        groups = case["groups"] or []
        need(len(groups) >= 2 and all(isinstance(g, Mapping) and {"classes", "seams"}
                                      <= set(g) for g in groups),
             "a case that varied names at least two groups, each with its "
             "classes and seams")
    _check_groups_met(case, need)
    # What the counts say of the verdict. A copy holds where nothing it was
    # asked failed: a pass, and a case whose traces split, held in every
    # copy and name no failure; a failure is a copy that did not hold; and
    # a case expected to fail held in none, since the run that wrote the
    # fixture stops on one that held anywhere (gate 3).
    named = case["failures"] or []
    if case["verdict"] == "pass":
        need(held == copies, f"the case passed, and held in {held} of its "
             f"{copies} copies: a pass holds in every copy")
        need(not named, f"the case passed, and names {len(named)} failures: a "
             f"pass names none")
    elif case["verdict"] == "varies":
        need(held == copies, f"the case varied, and held in {held} of its "
             f"{copies} copies: a case varies only where every copy held and "
             f"the traces split")
        need(not named, f"the case varied, and names {len(named)} failures: "
             f"every copy of a case that varies held")
    else:
        need(held < copies, f"the case failed, and held in all {copies} of its "
             f"copies: a failure is a copy that did not hold")
    if case["expect"] == "fail":
        need(held == 0, f"the case was expected to fail, and held in {held} of "
             f"its {copies} copies: a case expected to fail holds in none, and "
             f"the run that wrote this would have stopped on it")


def _check_groups_met(case, need) -> None:
    """A record's ``groups_met``, absent unless it keeps fewer groups than
    its copies split into, which only a failing case whose trace is chance
    does (``tools/probe_machines.py``, ``recorded_groups``): then a failure,
    keeping at least one group and fewer than ``groups_met``, and those it
    keeps standing for fewer copies than it ran, at least one copy for
    each group it left out."""
    met = case.get("groups_met")
    if met is None:
        return
    need(_whole(met), f"groups_met is a whole number, or absent, not {met!r}")
    need(case["verdict"] == "fail", f"the case is a {case['verdict']}, and names "
         f"groups_met {met}: only a failure keeps fewer groups than it met")
    groups = case["groups"]
    need(isinstance(groups, list) and groups
         and all(isinstance(g, Mapping) and _whole(g.get("copies")) for g in groups),
         "a case that names groups_met keeps at least one group, each with its "
         "count of copies")
    need(len(groups) < met, f"the case keeps {len(groups)} groups and names "
         f"groups_met {met}: groups_met is written only where it keeps fewer")
    copies = case["runs"]["copies"]
    kept = sum(g["copies"] for g in groups)
    need(kept + met - len(groups) <= copies, f"the {len(groups)} groups it keeps "
         f"stand for {kept} copies, and the {met - len(groups)} it left out for "
         f"at least one each, which is more than its {copies} copies")


#: The derived fields a record's ``plan`` may hold beside a plan's own.
_DERIVED_PLAN = ("entities", "clock", "players")


def _check_plan_fields(case, need) -> None:
    """A record's optional ``plan`` and ``containment`` (format 5), each
    written only where there is something to say: ``plan`` a non-empty
    object of a :class:`Plan`'s fields that are not their defaults and the
    derived ``entities`` and ``clock`` (true) and ``players`` (1);
    ``containment`` ``{"trips": [...], "swept": {...}}``, its trips the
    findings a plan names."""
    plan = case.get("plan")
    if plan is not None:
        need(isinstance(plan, Mapping) and plan, f"plan is a non-empty object of "
             f"the plan's fields, or absent, not {plan!r}")
        own = {key: value for key, value in plan.items() if key not in _DERIVED_PLAN}
        try:
            written = Plan.from_json(own).to_json()
        except (NBTError, TypeError) as error:
            need(False, f"plan holds {own!r}, which is no plan: {error}")
        need(written == own, f"plan holds {own!r}, and a record writes a plan's "
             f"fields that are not their defaults, as {written!r}")
        for key in ("entities", "clock"):
            need(plan.get(key, True) is True, f"plan's {key} is written true, or "
                 f"left out, not {plan.get(key)!r}")
        players = plan.get("players", 1)
        need(type(players) is int and players == 1,
             f"plan's players is 1, or left out, not {plan.get('players')!r}")
        # What a scenario derives from its plan and steps, held as
        # plan_record writes it: an explosive plan, leaves, trips or a
        # player each make its entities true, and a turning environment
        # its clock.
        implied = [key for key in ("explosive", "leaves", "trips", "players")
                   if key in plan]
        need(not implied or plan.get("entities") is True,
             f"plan holds {implied[0] if implied else ''}, which makes a "
             f"scenario's entities true, and writes no entities: true")
        need(own.get("environment") != "turning" or plan.get("clock") is True,
             "plan's environment turns the clock, and it writes no clock: true")
    held = case.get("containment")
    if held is not None:
        need(isinstance(held, Mapping) and set(held) == {"trips", "swept"},
             f"containment is an object of trips and swept, not {held!r}")
        trips = held["trips"]
        need(isinstance(trips, list), f"containment's trips is a list, not {trips!r}")
        try:
            for trip in trips:
                _trip(trip, "containment: a trip")
        except NBTError as error:
            need(False, str(error))
        need(isinstance(held["swept"], Mapping), f"containment's swept is an "
             f"object, not {held['swept']!r}")


#: The four keys a record of a tiled circuit's case carries, together or
#: not at all: its tiling digest, the placed one, its count of units and
#: what each unit holds of the tiles' item class.
_TILING_FIELDS = ("tiling", "placed_tiling", "tiles", "items")


def _check_tiling(case, need) -> None:
    """A record's tiling keys (:data:`_TILING_FIELDS`), which a record of a
    circuit that declares no tiles holds none of: all four or none;
    ``tiling`` and ``placed_tiling`` digests; ``tiles`` a whole number of 1
    or more; and ``items`` a list of fillings, one a unit or none where the
    tiles name no item class, each a list of item ids sorted, each id
    once."""
    given = [field for field in _TILING_FIELDS if case.get(field) is not None]
    need(len(given) in (0, len(_TILING_FIELDS)),
         f"{', '.join(_TILING_FIELDS[:-1])} and {_TILING_FIELDS[-1]} are "
         f"written together, or none is: a tiling is looked up by all four, "
         f"and this case holds {', '.join(given)} alone")
    if not given:
        return
    for field in ("tiling", "placed_tiling"):
        need(_hex(case[field]), f"{field} is a digest, 64 hex digits, or "
             f"absent, not {case[field]!r}")
    count = case["tiles"]
    need(_whole(count) and count >= 1, f"tiles is the count of units, a "
         f"whole number of 1 or more, not {count!r}")
    items = case["items"]
    need(isinstance(items, list) and all(
        isinstance(filling, list)
        and all(isinstance(item, str) and item for item in filling)
        and filling == sorted(set(filling)) for filling in items),
        f"items is a list of fillings, each a list of item ids sorted and "
        f"each id once, not {items!r}")
    need(len(items) in (0, count), f"items holds {len(items)} fillings, and "
         f"a tiling of {count} units holds one a unit, or none where its "
         f"tiles name no item class")


def _travels_shaped(value) -> bool:
    """Whether a record's ``travels`` is a list of ``[pose, [[x, y, z,
    word], ...]]``, each pose a name and each word one of
    :data:`TRAVELS`."""
    if not isinstance(value, list):
        return False
    for pose in value:
        if not (isinstance(pose, list) and len(pose) == 2
                and isinstance(pose[0], str) and _NAME.match(pose[0])
                and isinstance(pose[1], list)):
            return False
        for seen in pose[1]:
            if not (isinstance(seen, list) and len(seen) == 4
                    and all(_whole(v) for v in seen[:3]) and seen[3] in TRAVELS):
                return False
    return True


def _check_poses(case, index: int, source, traces) -> None:
    """Every pose a record's ``travels`` names is a snapshot of the trace
    they were read off: the first, in digest order, of the traces the
    record vendors (its ``trace``, and each group's) that the fixture
    holds, as the probe reads them (``tools/probe_machines.py``,
    ``record_travels``), so a record holding travels vendors at least one.
    The other traces are not asked: copies that
    showed different travels at a pose are the probe's fault 8.7, and a
    case whose copies split may have reached different poses. A record
    holds no scenario, so any snapshot passes for a pose here; that it is
    one :meth:`Scenario.poses` names is the probe's to hold."""
    found = case.get("travels")
    if found is None:
        return
    where = f"case {index} ({case['rule']!r}): "
    named = [case["trace"]] if case["trace"] is not None else []
    named += [group.get("trace") for group in case["groups"] or ()
              if isinstance(group, Mapping) and group.get("trace") is not None]
    held = sorted(digest for digest in named
                  if isinstance(digest, str) and isinstance(traces.get(digest), Mapping))
    if not held:
        _refuse(source, where, "it holds travels and vendors no trace the "
                "fixture holds, and travels are what a trace's poses show")
    snapshots = traces[held[0]].get("snapshots")
    snapshots = snapshots if isinstance(snapshots, Mapping) else {}
    for name, _ in found:
        if name not in snapshots:
            _refuse(source, where, f"travels names the pose {name!r}, and "
                    f"no snapshot of that name is in the case's trace: a "
                    f"pose is a snapshot its compiled scenario took")


def _check_record(case, index: int, source) -> None:
    """What :func:`read_cases` reads besides."""
    where = f"case {index} ({case['rule']!r}): "
    if case["wake_changes"] < 0:
        _refuse(source, where, f"wake_changes is {case['wake_changes']}, and a "
                f"wake changes 0 cells or more")
    for name, ticks in sorted((case["measures"] or {}).items()):
        if ticks is not None and (not _whole(ticks) or ticks < 0):
            _refuse(source, where, f"the measure {name!r} is {ticks!r}, and a "
                    f"measure is a whole number of ticks, 0 or more, or null")


def _fixture(data, source) -> dict:
    """The cases of a fixture held to format 1, grouped by pin and frame:
    ``{(pin, facing, mirrored): [(index, case), ...]}`` in the fixture's
    order. Within a frame of one pin every case must name one rule, one
    layout that ran and each scenario once: the composer refuses two rule
    ids pinning one layout at one frame, and so does every reader."""
    _check_header(data, source)
    grouped: dict = {}
    for index, case in enumerate(data["cases"]):
        _check_case(case, index, source)
        _check_poses(case, index, source, data["traces"])
        grouped.setdefault((case["pin"], case["facing"], case["mirrored"]),
                           []).append((index, case))
    for (pin, facing, mirrored), members in grouped.items():
        first_index, first = members[0]
        where = f"case {first_index} ({first['rule']!r}): "
        names = set()
        for index, case in members:
            if case["rule"] != first["rule"]:
                _refuse(source, where, f"the rules {first['rule']!r} and "
                        f"{case['rule']!r} pin one layout ({pin[:12]}...) at "
                        f"one frame ({facing}{', mirrored' if mirrored else ''})")
            if case["placed"] != first["placed"] or case["positional"] != first["positional"]:
                _refuse(source, where, f"the cases of {first['rule']!r} at one "
                        f"frame disagree on the layout placed")
            if case["scenario_name"] in names:
                _refuse(source, where, f"{first['rule']!r} holds two cases of "
                        f"the scenario {case['scenario_name']!r} at one frame")
            names.add(case["scenario_name"])
    return grouped


def _ranges(numbers) -> str:
    """``0-3, 5, 7-9``; ``all`` and ``none`` for the two ends."""
    if numbers == "all":
        return "all"
    numbers = sorted(numbers)
    if not numbers:
        return "none"
    runs = []
    start = previous = numbers[0]
    for number in numbers[1:] + [None]:
        if number is not None and number == previous + 1:
            previous = number
            continue
        runs.append(str(start) if start == previous else f"{start}-{previous}")
        if number is not None:
            start = previous = number
    return ", ".join(runs)


def _residues(seams) -> str:
    return ", ".join(f"0x{s:05x}" for s in seams) if seams else "none"


def _part(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, sort_keys=True)


def failed_text(case):
    """The ``failed`` line a vendored case gives its verdict: None for a
    pass. For a case that failed, its first failure, ``"<scenario>:
    <expect>, found <observed> at tick <tick>"``, the ``found`` part left out
    where ``observed`` is null and the ``at tick`` part where ``tick`` is --
    so ``expect`` says what the step asked and where, in local cells (``"lit
    at (5, 1, 2) asked {lit: true}"``, ``"the use at (0, 1, 1)"``, ``"the
    wake changed 2 cells, first (1, 1, 0) from <was> to <now>"``) and
    ``observed`` what stood. For a case that varied, ``"<scenario>: every
    copy held, and the traces split into <k> groups by site: classes <...>
    and residues <...>; ..."``. ``case`` is a fixture case's JSON object;
    ``tools/probe_machines.py`` composes ``proven.py``'s ``failed`` with
    this, so a fixture read back gives the verdicts ``proven.py`` holds."""
    if case["verdict"] == "pass":
        return None
    scenario = case["scenario_name"]
    if case["verdict"] == "varies":
        groups = case["groups"]
        sites = "; ".join(f"classes {_ranges(g['classes'])} and residues "
                          f"{_residues(g['seams'])}" for g in groups)
        return (f"{scenario}: every copy held, and the traces split into "
                f"{len(groups)} groups by site: {sites}")
    first = case["failures"][0]
    text = f"{_part(first.get('scenario', scenario))}: {_part(first['expect'])}"
    if first.get("observed") is not None:
        text += f", found {_part(first['observed'])}"
    if first.get("tick") is not None:
        text += f" at tick {_part(first['tick'])}"
    return text


def fixture_verdicts(data, *, source="a verdict fixture") -> dict:
    """``{pin: (Verdict, ...)}`` from a family fixture's parsed JSON,
    aggregated as ``proven.py`` aggregates it: one verdict a pin and frame,
    in :data:`FRAMES` order, over that frame's cases in scenario-name order
    -- the one order a fixture keeps, since it sorts its cases by rule,
    hand, facing and scenario name -- so a verdict's ``scenarios`` and
    ``scenario_digests`` are in name order, not the order the rule gave.

    A verdict's outcome is ``pass`` only where every case passed (one that
    varied makes it ``fail``), its ``failed`` the first other case's
    :func:`failed_text`; its classes and seams those every case ran at, and
    for a layout that is not positional every class and no seam (it holds
    at every site) -- a record marked ``"stage": true``, a declared stage
    run one copy an execution at ten interior classes, counted in its
    outcome and its scenarios and never in its classes or seams, which are
    the other cases' alone, so a positional frame whose cases are all
    stages is refused; deterministic where every case was; launches and
    repeats the fewest any case ran. Raises :class:`NBTError` naming
    ``source`` and the field for anything format 1 does not hold; for a
    case whose counts say otherwise than its verdict -- ``runs.copies``
    below 1, ``held`` outside 0 to it, a pass or a split that did not hold
    in every copy or that names a failure, a failure that held in every
    copy, a case expected to fail that held in any; for a ``class`` or a
    ``placed_class`` that is no digest, or one written without the other;
    for the four tiling keys -- ``tiling`` and ``placed_tiling``, digests,
    ``tiles``, a count of 1 or more, and ``items``, a filling of sorted
    item ids a unit or none -- written without the others or otherwise
    shaped; for a ``travels`` that is no list of ``[pose, [[x, y, z, word], ...]]``
    with each word one of :data:`TRAVELS`, that names a pose twice, or that
    names a pose the trace it was read off (:func:`_check_poses`) holds no
    snapshot of; and for two rule ids pinning one layout at one frame."""
    grouped = _fixture(data, source)
    every = frozenset(range(INTERIOR_CLASSES))
    table: dict = {}
    for (pin, facing, mirrored), members in grouped.items():
        first = members[0][1]
        ordered = [case for _, case in sorted(members, key=lambda m: (
            m[1]["scenario_name"], m[0]))]
        positional = first["positional"]
        if positional:
            classes = every
            seams = None
            signals = [case for case in ordered if case.get("stage") is not True]
            if not signals:
                _refuse(source, f"case {members[0][0]} ({first['rule']!r}): ",
                        f"every case of {first['rule']!r} at facing {facing}"
                        f"{', mirrored' if mirrored else ''} is a stage, and a "
                        f"stage runs at ten classes: a verdict takes its "
                        f"classes and seams from the scenarios that are no "
                        f"stage, and this frame has none")
            for case in signals:
                ran = every if case["classes"] == "all" else frozenset(case["classes"])
                classes = classes & ran
                ran_seams = frozenset(case["seams"])
                seams = ran_seams if seams is None else seams & ran_seams
        else:
            classes, seams = every, frozenset()
        failed = next((failed_text(case) for case in ordered
                       if case["verdict"] != "pass"), None)
        verdict = proven.Verdict(
            facing=facing, mirrored=mirrored,
            outcome="pass" if failed is None else "fail",
            classes=classes, seams=frozenset(seams or ()), positional=positional,
            scenarios=tuple(case["scenario_name"] for case in ordered),
            scenario_digests=tuple(case["scenario"] for case in ordered),
            failed=failed, rule=first["rule"], family=data["family"],
            placed=first["placed"],
            deterministic=all(case["deterministic"] for case in ordered),
            launches=min(case["runs"]["launches"] for case in ordered),
            repeats=min(case["runs"]["repeats"] for case in ordered),
            game=data["game"], data_version=data["data_version"])
        table.setdefault(pin, []).append(verdict)
    order = {frame: index for index, frame in enumerate(FRAMES)}
    return {pin: tuple(sorted(found, key=lambda v: order[(v.facing, v.mirrored)]))
            for pin, found in sorted(table.items())}


def fixture_cases(data, *, source="a verdict fixture") -> tuple:
    """One :class:`CaseRecord` a case of a family fixture's parsed JSON, in
    the fixture's order. Refuses all :func:`fixture_verdicts` refuses --
    ``held`` outside 0 to ``runs.copies`` and ``copies`` below 1 among it --
    and besides: a negative ``wake_changes``, and a measure neither a whole
    number of 0 or more nor null."""
    _fixture(data, source)
    cases = data["cases"]
    for index, case in enumerate(cases):
        _check_record(case, index, source)
    return tuple(CaseRecord(
        rule=case["rule"], facing=case["facing"], mirrored=case["mirrored"],
        scenario_name=case["scenario_name"], pin=case["pin"], placed=case["placed"],
        scenario=case["scenario"], verdict=case["verdict"],
        deterministic=case["deterministic"], held=case["held"],
        copies=case["runs"]["copies"], wake_changes=case["wake_changes"],
        measures=dict(case["measures"] or {}), game=data["game"],
        rendered=case.get("rendered"), seam_refs=_refs(case.get("seam_refs")),
        travels=_travels(case.get("travels")), klass=case.get("class"),
        placed_class=case.get("placed_class"), tiling=case.get("tiling"),
        placed_tiling=case.get("placed_tiling"), tiles=case.get("tiles"),
        items=(None if case.get("items") is None
               else tuple(tuple(filling) for filling in case["items"])),
        plan=None if case.get("plan") is None else dict(case["plan"]),
        containment=(None if case.get("containment") is None
                     else dict(case["containment"])))
        for case in cases)


def _refs(refs):
    """A record's ``seam_refs`` as cells, or None where it holds none."""
    return None if refs is None else tuple(tuple(ref) for ref in refs)


def _travels(found):
    """A record's ``travels`` as ``((pose, (((x, y, z), word), ...)),
    ...)``, or None where it holds none."""
    if found is None:
        return None
    return tuple((name, tuple(((x, y, z), word) for x, y, z, word in seen))
                 for name, seen in found)


def _load(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    try:
        return json.loads(text)
    except ValueError as error:
        raise NBTError(f"{path}: a verdict fixture is JSON, and this does not "
                       f"read: {error}") from None


def read_verdicts(path) -> dict:
    """``{pin: (Verdict, ...)}``, the family fixture at ``path`` aggregated
    as ``proven.py`` aggregates it (:func:`fixture_verdicts`): what a test
    that reads a fixture uses, and a Builder handed a verdict file."""
    return fixture_verdicts(_load(path), source=str(path))


def read_cases(path) -> tuple:
    """The family fixture at ``path``, one :class:`CaseRecord` a case in
    the fixture's order (:func:`fixture_cases`): the per-case evidence an
    aggregated verdict drops -- how many copies held, what the wake
    changed, what each measure counted."""
    return fixture_cases(_load(path), source=str(path))


# --------------------------------------------------------------------------
# Local verdict files
# --------------------------------------------------------------------------

#: The family of a verdict file the bench records for a session's own
#: layout (``tools/bench_machine.py --record``), which no shipped family is.
LOCAL_FAMILY = "local"

#: The trace events that work a machine, and those that observe it: a pass
#: says what a machine does only where an observation follows a stimulus.
_STIMULUS_OPS = frozenset({"use", "press", "pulse", "drop", "time", "put",
                           "random_tick", "spawn", "discard", "hurt", "use_item",
                           "ride", "effect", "raid", "place"})
_OBSERVATION_OPS = frozenset({"record", "wait_until", "watch", "loose", "still",
                              "count"})


def _flags(names) -> str:
    """Feature flags in words, sorted: ``none`` for none."""
    return ", ".join(sorted(names)) or "none"


def _stirred(events, refuse) -> bool:
    """Whether a trace's ``events`` hold an observation after a stimulus;
    ``refuse(message)`` where they are no list of ``[tick, op, ...]``."""
    if not isinstance(events, list):
        refuse(f"holds {events!r} as its events, and a trace's events are a "
               f"list of [tick, op, ...]")
    stimulated = False
    for event in events:
        if not isinstance(event, list) or len(event) < 2 or not isinstance(event[1], str):
            refuse(f"holds the event {event!r}, and an event is [tick, op, ...]")
        if event[1] in _STIMULUS_OPS:
            stimulated = True
        elif stimulated and event[1] in _OBSERVATION_OPS:
            return True
    return False


def read_local_verdicts(path) -> dict:
    """``{pin: (Verdict, ...)}``, a bench file -- the verdicts the bench
    recorded for a session's own layout (``tools/bench_machine.py
    --record``), a family fixture whose family is :data:`LOCAL_FAMILY` --
    read through :func:`fixture_verdicts`, every check the loaders make,
    and then held to the shipped table, beside whose verdicts a Builder
    handed the file reads them.

    Refused (:class:`NBTError`, naming the file): another family; no
    ``source`` header naming the command that recorded it; a ``game`` or
    ``data_version`` other than ``proven.GAME_VERSION`` and
    ``DATA_VERSION``; ``features`` or ``disabled`` other than
    ``proven.FEATURES`` and ``DISABLED``; a ``bench`` other than
    ``proven.BENCH``, naming both digests' first twelve hex and the file's
    own command to run again; a case whose ``expect`` is not ``"pass"``;
    a case whose ``verdict`` is not ``"pass"``, naming its first failure
    and how many of its copies held, or how many groups its traces split
    into by site, since a bench file holds passes alone -- the verdicts a
    session writes its own layouts by -- and a failure taken beside the
    shipped table would stand as the game's verdict for a layout the table
    lacks (the loaders read a failure in any family: this refusal is the
    bench file's own); a case marked ``"stage": true``, since a bench file
    holds the steps a session ran, signal scenarios alone, and a stage is
    a catalog rule's, declared by its ``stages()`` (a local verdict that
    covers a seamed residue of a staged rule is merged as any is, and the
    frame's ``STAGED`` entry is the shipped one); and a case that does
    not show its machine put to work: it must vendor a trace, every trace it names must be in the
    file, and each must hold an observation (``record``, ``wait_until``,
    ``watch``, ``loose``, ``still``) after a stimulus (``use``, ``press``, ``pulse``,
    ``drop``, ``time``, ``put``), since a pass of rest alone -- the
    bench's default ``idle`` -- says nothing a machine does, and a case
    that vendors no trace (a pass whose copies split) shows nothing.
    ``proven`` is read when this is called, so a test may patch it."""
    source = str(path)
    data = _load(path)
    table = fixture_verdicts(data, source=source)
    family = data["family"]
    if family != LOCAL_FAMILY:
        _refuse(source, "", f"a bench file's family is {LOCAL_FAMILY!r}, not "
                f"{family!r}")
    recorded = data.get("source")
    command = recorded.get("command") if isinstance(recorded, Mapping) else None
    if not isinstance(command, str) or not command.strip():
        _refuse(source, "", "a bench file names its source, the box or "
                "schematic it read and the command that recorded it, and this "
                "one names no command")
    game, version = proven.GAME_VERSION, proven.DATA_VERSION
    if data["game"] != game or data["data_version"] != version:
        _refuse(source, "", f"its verdicts are of {data['game']} "
                f"({data['data_version']}), and this library reads verdicts of "
                f"{game} ({version})")
    if (sorted(data["features"]) != sorted(proven.FEATURES)
            or sorted(data["disabled"]) != sorted(proven.DISABLED)):
        _refuse(source, "", f"its verdicts are of a test server with "
                f"{_flags(data['features'])} on and {_flags(data['disabled'])} "
                f"off, and the shipped table's with {_flags(proven.FEATURES)} on "
                f"and {_flags(proven.DISABLED)} off: run the bench again: "
                f"{command}")
    if data["bench"] != proven.BENCH:
        _refuse(source, "", f"its verdicts are of Bench.java "
                f"{data['bench'][:12]}..., and the shipped table's of "
                f"{proven.BENCH[:12]}...: run the bench again: {command}")
    traces = data["traces"]
    for case in data["cases"]:
        hand = ", mirrored" if case["mirrored"] else ""
        where = f"case {case['rule']} ({case['facing']}{hand}): "
        if case["expect"] != "pass":
            _refuse(source, where, f"a bench file's case expects 'pass', not "
                    f"{case['expect']!r}")
        name = case["scenario_name"]
        if case.get("stage") is True:
            _refuse(source, where, f"its scenario {name} is marked a stage, and "
                    f"a bench file holds what a session's own run asked, "
                    f"signal scenarios alone: a stage is a catalog rule's, declared by "
                    f"its stages() and vendored by tools/probe_machines.py")
        if case["verdict"] != "pass":
            copies = case["runs"]["copies"]
            if case["verdict"] == "varies":
                found = (f"{name}: every one of its {copies} copies held, and "
                         f"their traces split by site into "
                         f"{len(case['groups'])} groups")
            else:
                found = (f"{failed_text(case)}; held in {case['held']} of its "
                         f"{copies} copies")
            _refuse(source, where, f"its verdict is {case['verdict']!r} "
                    f"({found}), and a bench file holds passes alone, the "
                    f"verdicts a session writes its own layouts by")
        named = [case["trace"]] if case["trace"] is not None else []
        named += [group["trace"] for group in case["groups"] or ()
                  if isinstance(group, Mapping) and group.get("trace") is not None]
        if not named:
            _refuse(source, where, f"its scenario {name} vendors no trace, so "
                    f"nothing in the file shows a stimulus followed by an "
                    f"observation, and its pass says nothing the machine does: "
                    f"a bench file records a pass whose copies give one trace")
        for digest in named:
            trace = traces.get(digest) if isinstance(digest, str) else None
            if not isinstance(trace, Mapping):
                _refuse(source, where, f"it names the trace {str(digest)[:12]}..., "
                        f"which the file does not hold")

            def refuse(message, digest=digest):
                _refuse(source, where, f"its trace {digest[:12]}... {message}")

            if not _stirred(trace.get("events"), refuse):
                _refuse(source, where, f"its scenario {name} puts the machine to "
                        f"no work -- its trace holds no stimulus followed by an "
                        f"observation -- so its pass says nothing the machine "
                        f"does: record a scenario that puts it to work")
    return table


def pin_message(case) -> str:
    """Why no verdict pins ``case`` (a :class:`Case`, or anything with its
    ``rule``, ``facing``, ``mirrored`` and ``pin``) at its frame, and the
    command that would vendor one."""
    hand = ", mirrored" if case.mirrored else ""
    frame = f"facing {case.facing}{hand}"
    found = verdicts(case.pin)
    command = (f"python tools/probe_machines.py --version {proven.GAME_VERSION} "
               f"--rule {case.rule}")
    head = f"{case.rule} {frame}, layout {case.pin[:12]}...: "
    standing = [v for v in found if (v.facing, v.mirrored) == (case.facing, case.mirrored)]
    if standing:
        return (f"{head}the game's verdict for this layout at this frame is "
                f"{standing[0].outcome}; to run it again: {command}")
    if found:
        frames = "; ".join(f"facing {v.facing}{', mirrored' if v.mirrored else ''}"
                           for v in found)
        return (f"{head}the game has a verdict for this layout at {frames}, and "
                f"none at this frame; to run it: {command}")
    return (f"{head}no verdict pins this layout, so nothing in the game has "
            f"run it at any frame; to run it: {command}")
