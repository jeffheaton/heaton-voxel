"""The painting door: a doorway hidden behind a painting on each face,
family ``paintings``.

One rule stands here, :class:`PaintingDoor`, which answers the catalog's
request "painting door" (``catalog.RULES``) in its family's words
(``paintings``), in :class:`~.hatches.HatchEntrance`'s mold.

**Where the design came from.** A painting hung across a doorway, which a
walker passes through, is community knowledge, usually hung on wall
signs; it is re-expressed here from the game's own ``HangingEntity``,
``Painting`` and ``BlockAttachedEntity`` (javap 26.3) on dead coral wall
fans, which the generated facts give the same ``isSolid`` and the same
empty collision as a sign, with no block entity, no ticks and a footing
of one full face (the group's design,
its facts 5 to 7). The layout, the fans and the paintings' variants are
ours. The game's own verdicts are the ``paintings`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...blockinfo import check_state
from ...contents import Occupant
from ...style import FROM_PALETTE
from .casing import keep
from .circuit import Circuit
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import Lying, Scenario, Snapshot, Unchanged, Wait, Wake
from .stock import PAINTING

__all__ = ["PaintingDoor"]

#: The circuit's name, and its twin's.
_NAME = "painting door"
_TWIN_NAME = "painting door, its upper fan a repeater on nothing"

#: The rule's name, as its refusals say it.
_RULE = "PaintingDoor"

#: The casing role (``casing.ROLES``) of every casing cell: the floor, the
#: jambs and the lintel stand as written and carry nothing.
_CASING_ROLE = "course"

#: The five dead coral wall fans, any of which the doorway is hung with:
#: ``isSolid`` with no collision, no block entity and no ticks, held by a
#: full face behind it (``block_facts``: the design's fact 6).
FANS = ("minecraft:dead_brain_coral_wall_fan",
        "minecraft:dead_bubble_coral_wall_fan",
        "minecraft:dead_fire_coral_wall_fan",
        "minecraft:dead_horn_coral_wall_fan",
        "minecraft:dead_tube_coral_wall_fan")

#: The fan the doorway is hung with unless another is named.
_TUBE = FANS[-1]

#: The way the rule's fans face: east, hung on the west jamb.
_FACING = "east"

#: Where the twin's repeater sends its signal: into the east jamb, from the
#: west, so it faces along the wall and the paintings hang on its sides.
_TWIN_TOWARD = "east"

#: The sample's variants, low and high, by bare name.
_LOW = "kebab"
_HIGH = "aztec"

#: The cells, local (across, up, out) designed facing south. The floor
#: reaches two cells either side of the doorway, across and out, so a
#: painting that leaves its wall drops its item onto the rule's own floor,
#: inside the box the scenario counts it in: an item is made with a random
#: motion of up to 0.1 a tick across and along (``ItemEntity``'s
#: constructor; javap 26.3), and two development runs of the twin on
#: 2026-12-09, over a floor three by three and counting over it alone,
#: counted one of its two dropped paintings, not two, in 26 of 80 copies.
_FLOOR = tuple((across, -1, out) for across in (-2, -1, 0, 1, 2)
               for out in (-2, -1, 0, 1, 2))
_JAMBS = ((-1, 0, 0), (-1, 1, 0), (1, 0, 0), (1, 1, 0))
_LINTEL = ((-1, 2, 0), (0, 2, 0), (1, 2, 0))
_FAN_CELLS = ((0, 0, 0), (0, 1, 0))

#: The ticks the scenario waits once the door is awake: two of a hanging
#: entity's survival checks, one every 100 of its own ticks
#: (``BlockAttachedEntity.CHECK_INTERVAL``, which ``HangingEntity``
#: inherits, its count unsaved; javap 26.3), with ten to spare.
_WAIT = 210

#: The box the scenario counts dropped paintings in: the door's own box,
#: across -2 to 2, up -1 to 2 and out -2 to 2, over the whole floor
#: (:data:`_FLOOR`).
_LYING_BOX = ((-2, -1, -2), (2, 2, 2))

#: The door's own row for its casing, beyond the role ``course``.
_NO_FACE = ("the face it turns to the doorway is not sturdy, and each fan "
            "hangs on the west jamb's east face, which must be")

#: The words passage gives its fault.
_FAULT = "nobody walks through the paintings from {near} to {far} and back"


class PaintingDoor:
    """A doorway one wide and two high in a wall one thick, hidden by a
    pair of paintings one block square on each face: the catalog's
    "painting door". There is no redstone and nothing moves: a walker
    passes through the paintings and through the dead coral wall fans they
    hang on.

    ``casing`` names the block of every casing cell -- the floor, the jambs
    and the lintel -- an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``, always named, since a machine has no material
    default, and kept as its canonical state less what a block update
    derives. ``fan`` names the fan of both doorway cells, one of
    :data:`FANS`, the dead tube coral wall fan unless another is named, by
    id alone, since the rule sets its ``facing`` and ``waterlogged``.
    ``low`` and ``high`` name the variant of the lower and the upper
    painting on each face, by id or bare name, each one of
    :data:`~heaton_voxel.craft.contents.PAINTING_VARIANTS`, the paintings
    one block square, ``kebab`` and ``aztec`` unless others are named, and
    kept as their whole ids. Each variant is in the layout's digest, so a
    pair other than the sample's is another layout.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course; the wall stands at ``out`` 0:

    =================================================  ====================
    cells                                              part
    =================================================  ====================
    ``(-2..2, -1, -2..2)``                             casing: the floor
                                                       and sill (``course``)
    ``(-1, 0..1, 0)``, ``(1, 0..1, 0)``                casing: the jambs
                                                       (``course``)
    ``(-1..1, 2, 0)``                                  casing: the lintel
                                                       (``course``)
    ``(0, 0, 0)``, ``(0, 1, 0)``                       the fan,
                                                       ``facing=east,
                                                       waterlogged=false``,
                                                       hung on the west jamb
    ``(0, 0, -1)``, ``(0, 1, -1)``                     air, each holding a
                                                       painting hung on the
                                                       fan to its south
                                                       (``Part.painting(...,
                                                       on="south")``):
                                                       ``low``, then
                                                       ``high``
    ``(0, 0, 1)``, ``(0, 1, 1)``                       the same on the far
                                                       face, ``on="north"``
    =================================================  ====================

    Thirty-four blocks and four paintings in a box five wide, four high
    and five deep: the floor reaches two cells either side of the doorway,
    across and out, so that a painting that leaves its wall drops its item
    on the rule's own floor, where the scenario counts it. No ports, no nets, no volume, no strokes, no block
    entities: what the door does is its walk (:meth:`passage`).

    **What keeps a painting hung** (``HangingEntity.survives``, javap
    26.3): nothing colliding in its own box; every block of its support box
    -- its box moved half a block toward the side it hangs on, drawn in by
    1e-7, for a painting one block square the one cell behind it --
    ``isSolid`` or a diode; and no other hanging entity meeting it. A dead
    coral wall fan is solid and has no collision, so each painting hangs on
    a fan and a body passes both. The circuit holds each painting to its
    fan as it is made, and the writer holds it to the world it is laid
    over: so the door is **judged statically**, and a layout the game did
    not run -- another casing, another fan, another pair of variants -- is
    written at ``proof="static"``.

    **Why one block square.** A structure places a painting with an even
    side a block off the cell it was saved at
    (``StructureTemplate.placeEntities``, ``Painting.snapTo``), and the
    game's bench places by structure, so only the variants one block square
    can have been run.

    **Neither positional nor chiral.** No dust and no piston stand in it,
    so its update orders are no site's, and one copy an execution covers
    every site. A mirrored frame hangs the fans on the east jamb, which is
    the layout the opposite turn lays, so its eight frames are four
    layouts, each mirrored frame the placed digest of the turn opposite it.

    **What it is honest about.**

    * The walk reads blocks alone: a painting is an entity, which
      :func:`~heaton_voxel.craft.survey.reachable` does not read, and a
      fan is air to it (``survey.step_kind``). That a body passes through
      a painting is the community's door and the owner's hand test; no run
      walks it.
    * A painting comes down to a hand, an arrow or an explosion, and drops
      as an item; nothing here judges that, and nothing puts it back.
    * The doorway shows from the side: a wall one thick with a doorway in
      it, which the paintings hide only from the front of each face.

    **The twin** (:meth:`twin`) is the same parts with the upper fan a
    repeater, sending east, which stands on the lower fan: a diode bears a
    painting on its side, but stands only on a rigid top
    (``DiodeBlock.canSurvive``, javap 26.3), and a fan has none, so the
    game takes the repeater away at its first neighbor update
    (``DiodeBlock.neighborChanged``), and the two upper paintings then have
    nothing behind them and drop at their first check. Its scenario
    (:meth:`twin_scenarios`) expects the repeater gone at the wake, then
    counts the paintings lying, which must be none, and fails there: in
    every copy of every frame of ``fixtures/machines/paintings.json``
    (2026-12-09) its wake took the repeater away, the one change, and at
    ``hung`` two paintings lay loose, the two the upper fan bore. The
    writer refuses it at ``proof="static"`` by its footing audit, the
    repeater standing on nothing a repeater stands on.

    The design's twin, the fans taken out, is no circuit: a circuit holds
    each painting to a block of its own that bears it, the writer's own
    rule, so a painting hung on air is refused as it is made and could be
    neither run nor written. A fan turned away from its jamb would hang
    the paintings on nothing too once the game took it away at the wake,
    but no static check reads a fan's footing (``survey.unsupported``
    judges none), so the writer would write that twin; the repeater is the
    one block behind a painting that the circuit takes, the game drops and
    the writer refuses. It differs from :meth:`circuit` in that one cell
    alone.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read, in the order ``casing``,
    ``fan``, ``low``, ``high``: for ``casing`` and ``fan`` each,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``course`` (:func:`.casing.unfit`), whose face toward the doorway is not
    sturdy, or that the circuit refuses -- a block rising into a painting's
    cell from under it -- and a fan that is none of :data:`FANS` or names a
    property. A variant that is no text is the ``TypeError``, and one that
    is none of the paintings one block square the ``NBTError``, the
    contents value gives, each in the rule's words.

    Immutable and hashable: equal to another when its casing, fan and
    variants are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The floor block in front of the near face, local (across, up, out)
    #: designed facing south: where :meth:`passage` walks from.
    NEAR = (0, -1, -2)
    #: The floor block in front of the far face, where it walks to.
    FAR = (0, -1, 2)
    #: The doorway's two cells, each holding the fan.
    DOORWAY = _FAN_CELLS
    #: The paintings' cells, ``{name: cell}``: ``near_low``, ``near_high``,
    #: ``far_low`` and ``far_high``.
    PAINTINGS = {"near_low": (0, 0, -1), "near_high": (0, 1, -1),
                 "far_low": (0, 0, 1), "far_high": (0, 1, 1)}

    __slots__ = ("_casing", "_fan", "_low", "_high", "_memo")

    def __init__(self, *, casing, fan=_TUBE, low=_LOW, high=_HIGH):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_fan", _kept_fan(fan))
        set_(self, "_low", _kept_variant(low, "low"))
        set_(self, "_high", _kept_variant(high, "high"))
        set_(self, "_memo", {})
        try:
            self.circuit()
        except NBTError as refused:
            raise NBTError(f"{_RULE} refuses casing={self._casing}: "
                           f"{refused}") from None

    def __setattr__(self, name, value):
        raise AttributeError("a PaintingDoor is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PaintingDoor is immutable")

    # A value copies as itself, and pickles through its constructor, as the
    # hatch does.
    def __copy__(self) -> "PaintingDoor":
        return self

    def __deepcopy__(self, memo) -> "PaintingDoor":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._fan, self._low, self._high)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The block of every casing cell: its canonical state less the
        properties a block update derives."""
        return self._casing

    @property
    def fan(self) -> BlockState:
        """The fan of both doorway cells, as its id alone: the rule sets its
        every property."""
        return self._fan

    @property
    def low(self) -> str:
        """The lower painting's variant on each face, as its id."""
        return self._low

    @property
    def high(self) -> str:
        """The upper painting's variant on each face, as its id."""
        return self._high

    def _key(self) -> tuple:
        return tuple((state.name, tuple(sorted(state.properties.items())))
                     for state in (self._casing, self._fan)) \
            + (self._low, self._high)

    def __eq__(self, other) -> bool:
        if not isinstance(other, PaintingDoor):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PaintingDoor, self._key()))

    def __repr__(self) -> str:
        return (f"<PaintingDoor casing={self._casing} fan={self._fan} "
                f"low={self._low} high={self._high}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The door of :class:`PaintingDoor`'s docstring, or with ``twin``
        its twin, the upper fan a repeater."""
        casing = self._casing
        parts = [Part.block(cell, casing, casing=_CASING_ROLE)
                 for cell in _FLOOR + _JAMBS + _LINTEL]
        fan = BlockState(self._fan.name, {"facing": _FACING,
                                          "waterlogged": "false"})
        low, high = _FAN_CELLS
        parts.append(Part.block(low, fan))
        parts.append(Part.repeater(high, toward=_TWIN_TOWARD) if twin
                     else Part.block(high, fan))
        variants = {"low": self._low, "high": self._high}
        for key, cell in self.PAINTINGS.items():
            face, height = key.split("_")
            parts.append(Part.painting(
                cell, variant=variants[height],
                on="south" if face == "near" else "north"))
        return Circuit(parts, name=name)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The painting door, unplaced, named ``"painting door"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"painting door, its
        upper fan a repeater on nothing"``: the same parts with the upper
        fan a repeater, sending east, standing on the lower fan, which
        bears no repeater, so the game takes it away at its first update
        and the two upper paintings drop. It differs from :meth:`circuit`
        in that cell alone."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(hung,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when no
           cell of the box changes, and every state stands as at rest;
        2. 210 ticks, two of each painting's survival checks;
        3. ``Lying`` over ``(-2, -1, -2)`` to ``(2, 2, 2)``, the door's
           whole box over its floor: no painting item lies there, named
           ``hung`` -- a painting that left its wall drops one, which comes
           to rest on that floor;
        4. every state of the box stands as it did at rest
           (``Unchanged("rest", name="after")``).

        No step needs a player, a lever, the sky or a dimension, and
        nothing is measured."""
        return (_hung(),)

    def twin_scenarios(self) -> tuple:
        """What the game is asked of the twin, ``(hung,)``: the rule's
        scenario with its wake expecting the repeater gone,
        ``Wake(changes=1)``, and nothing held to the rest it was written at
        after it, so that it fails at ``hung``, where the paintings it drops
        lie."""
        return (_twin_hung(),)

    def case_id(self) -> str:
        """The id the probe runs this door under:
        ``painting_door_<fan>_<low>_<high>``, the fan named by its kind of
        coral -- ``tube``, ``brain`` -- and each variant by its bare name;
        its twin's, the same with ``_twin``."""
        kind = self._fan.name.split(":", 1)[-1]
        kind = kind[len("dead_"):-len("_coral_wall_fan")]
        low = self._low.split(":", 1)[-1]
        high = self._high.split(":", 1)[-1]
        return f"painting_door_{kind}_{low}_{high}"

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame. No cross
        case: a door in another casing is ``static``."""
        ident = self.case_id()
        return ((ident, self.circuit(), self.scenarios(), "pass"),
                (f"{ident}_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the sill under the doorway at ``(x,
        y, z)`` itself -- the floor course is ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the sill under the doorway:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, the
        paintings' cells as air -- so it reads the same before the machine
        is written and after. One walk by
        :func:`~heaton_voxel.craft.survey.reachable` from :attr:`NEAR`'s
        world cell, with no jump, in the box of the doorway's one column
        alone -- ``across`` 0, ``out`` -2 to 2, ``up`` -1 to ``HEAD_ROOM``
        -- since the rule answers for its doorway: :attr:`FAR` must be
        reached and the walk come back, else ``"nobody walks through the
        paintings from <near> to <far> and back"``. :attr:`NEAR` and
        :attr:`FAR` are the rule's own floor; the cells over them, in front
        of the faces, are the world's.

        There is no shut pose: the door never shuts, and hides its doorway
        only from sight.

        A painting's cell reads as air whatever the world holds there, as
        it stands once the door is written: a block in one is the writer's
        to judge, never the walk's -- :meth:`Builder.machine` refuses it
        without ``dig=True`` and takes it out with it -- so a walk that
        passes here says nothing of such a block.

        Where nobody can stand on :attr:`NEAR` -- a block over it, inside
        the box -- the walk has nowhere to start, and its fault is the
        answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`.pistons.PistonDoor.passage` refuses them."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((0, up, out))
                   for up in (-1, HEAD_ROOM) for out in (-2, 2)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_entities(), AIR)
        rest.update(placed.world_cells())
        fault = _FAULT.format(near=near, far=far)
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return [fault]
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            return [fault]
        return []


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``course`` (:func:`.casing.keep`), then to the
    door's own row, that the face it turns to the doorway is sturdy, which
    the fans hang on."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _CASING_ROLE, rule=_RULE,
                stands="its fans hang on and a walker stands on",
                probe=(-1, 0, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).holds("east"):
        raise NBTError(f"{_RULE} refuses casing={written}: {_NO_FACE}")
    return kept


def _kept_fan(fan) -> BlockState:
    """``fan`` as the door keeps it, its id alone: refused as a palette's,
    None, a Mix, a Material or no block, held to the game's registry, then
    to the five dead coral wall fans, naming no property."""
    if fan is FROM_PALETTE:
        raise TypeError(f"{_RULE}'s fan is named at the call, not read from "
                        f"a Builder's palette: a machine has no material "
                        f"default, so pass the block's id")
    if fan is None:
        raise TypeError(f"{_RULE}'s fan is None, which names no block: name "
                        f"one of the dead coral wall fans, as "
                        f"fan={_TUBE!r}")
    _one_block(fan, "fan", _RULE)
    given = check_state(fan)
    if given.name not in FANS:
        raise NBTError(f"{_RULE} refuses fan={given}: the doorway is hung "
                       f"with a dead coral wall fan, solid with no collision "
                       f"and no block entity, one of {', '.join(FANS)}")
    if given.properties:
        raise NBTError(f"{_RULE} refuses fan={given}: it names a property, "
                       f"and the rule sets each -- facing east, hung on the "
                       f"west jamb, and not waterlogged -- so name the fan "
                       f"by its id alone")
    return BlockState(given.name)


def _kept_variant(variant, argument: str) -> str:
    """``variant`` as the door keeps it, its whole id: refused as the
    painting value refuses it, in the rule's words."""
    try:
        return Occupant.painting(variant, on="north").variant
    except TypeError as refused:
        raise TypeError(f"{_RULE}'s {argument} is the variant of a painting "
                        f"one block square: {refused}") from None
    except NBTError as refused:
        raise NBTError(f"{_RULE} refuses {argument}={variant!r}: "
                       f"{refused}") from None


@lru_cache(maxsize=None)
def _hung() -> Scenario:
    """PaintingDoor's one scenario (:meth:`PaintingDoor.scenarios`), built
    once."""
    return Scenario("hung", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Wait(_WAIT),
        Lying(*_LYING_BOX, PAINTING, 0, name="hung"),
        Unchanged("rest", name="after"),
    ))


@lru_cache(maxsize=None)
def _twin_hung() -> Scenario:
    """The twin's scenario (:meth:`PaintingDoor.twin_scenarios`), built
    once: its wake expects its repeater gone."""
    return Scenario("hung", (
        Snapshot("rest"),
        Wake(changes=1),
        Wait(_WAIT),
        Lying(*_LYING_BOX, PAINTING, 0, name="hung"),
    ))


def _rebuilt(casing, fan, low, high) -> PaintingDoor:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return PaintingDoor(casing=casing, fan=fan, low=low, high=high)
