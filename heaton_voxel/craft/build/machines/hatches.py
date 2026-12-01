"""The hatch entrance: a trapdoor in a floor over a ladder shaft, opened by
a lever.

One rule stands here, :class:`HatchEntrance`, which answers the catalog's
request "trapdoor and lever" (``catalog.RULES``) at widths 1 and 2, in its
family's words (``entrances``), in :class:`~.pistons.PistonDoor`'s mold.

**Where the design came from.** The game's own ``TrapDoorBlock`` and
``LeverBlock``: a lever beside a hatch is as old as the trapdoor, and is
re-expressed here from those two classes alone. Ours: the layout, the
shaft and its rims, and the dust along the rim of a hatch two wide. The
layout that ran first is the design's scratch prototype
(``core-set/group2/proto/small.py``, ``hatch()``), raw schematics of the
same cells, run in all eight turns on 2026-11-30 as a development run that
wrote nothing; the game's own verdicts are the ``entrances`` family's
fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...blockinfo import check_state
from ...style import FROM_PALETTE
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    Expect,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["HatchEntrance"]

#: The circuit's name, and its twin's.
_NAME = "hatch entrance"
_TWIN_NAME = "hatch entrance, its power on glass"

#: The rule's name, as its refusals say it.
_RULE = "HatchEntrance"

#: The casing roles (``casing.ROLES``): the cells that carry the lever's
#: power and stand its lever or its dust, and the cells that stand as
#: written -- the shaft's wall and foot and the rims.
_POWER_ROLE = "line"
_WALL_ROLE = "course"

#: The ladder under each trapdoor, hung on the casing wall north of it:
#: the facing an open trapdoor over it shares (``Part.trapdoor``'s
#: ``against="north"``), so a body climbs through the open hatch.
_LADDER = "minecraft:ladder[facing=south]"

#: What the twin carries the lever's power on.
_GLASS = "minecraft:glass"

#: The hatch's own row for its casing, beyond the roles: the lever's power
#: reaches each trapdoor through a casing block beside it.
_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must pass "
                    "through the casing beside each trapdoor: the lever's "
                    "block at width 1, the rim under the dust at width 2")

#: The words passage gives each fault.
_OPEN_FAULT = ("with the hatch open nobody climbs from {near} down to {foot} "
               "and back")
_SHUT_FAULT = "with the hatch shut a walk passes from {near} down to {foot}"


class HatchEntrance:
    """A trapdoor in a floor over a ladder shaft, shut at rest and flush
    with the floor, opened at the pull of a lever and shut by its push
    back: the catalog's "trapdoor and lever", built 1 or 2 wide.

    ``width`` is the hatch's, in blocks, 1 or 2 (:attr:`WIDTHS`).
    ``trapdoor`` names the trapdoor of each hatch column -- any whose own
    class is ``TrapDoorBlock``: iron, the woods, the four waxed coppers --
    and ``casing`` the block of every casing cell: the shaft's wall and
    foot, the rims, and the blocks that carry the lever's power. Each an
    id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, always named, since a machine has no material default; a
    trapdoor names no property, since the rule sets each (``Part.trapdoor``),
    and is kept as its id, a casing as its canonical state less what a
    block update derives. A :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both: a
    hatch of other blocks than the ones the game ran is ``static``, and one
    picked cell by cell would be another layout at every site.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. With ``w`` the width, the hatch columns are ``across`` ``1 - w``
    to 0, the hatch at ``out`` 0 and the near rim, where a walker comes
    from, at ``out`` 1:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(x, -1, 0)`` each column                  the trapdoor, shut, flush
                                                with the floor
                                                (``Part.trapdoor(...,
                                                against="north",
                                                top=True)``)
    ``(x, -2, 0)``, ``(x, -3, 0)``              ``minecraft:ladder
                                                [facing=south]``, hung on
                                                the wall north of it
    ``(x, -2, -1)``, ``(x, -3, -1)``            casing: the wall the
                                                ladder hangs on
                                                (``course``)
    ``(x, -4, 0)``                              casing: the shaft's foot
                                                (``course``)
    ``(x, -1, 1)``                              casing: the near rim
                                                (``course``)
    width 1: ``(0, -1, -1)``                    casing: the far rim
                                                (``course``)
    width 1: ``(1, -1, 0)`` (:attr:`mount`)     casing: the lever's block
                                                (``line``)
    width 1: ``(1, 0, 0)`` (:attr:`lever`)      a floor lever, off
    width 2: ``(x, -1, -1)`` (:attr:`mount`)    casing: the far rim
                                                (``line``)
    width 2: ``(x, 0, -1)``                     dust, along the rim
    width 2: ``(1, -1, -1)``                    casing: the lever's block
                                                (``line``)
    width 2: ``(1, 0, -1)`` (:attr:`lever`)     a floor lever, off
    ==========================================  ========================

    Ten blocks at width 1 and twenty at width 2. Volume: ``(x, 0, 0)``
    and ``(x, 1, 0)`` for ``access``, the room over the hatch a walker
    stands in. One port, ``switch``, the lever worked by hand from
    :attr:`STAND`, the near rim; one net, ``switch``, from the lever to
    every trapdoor. No strokes, no block entities, no entities.

    **The mechanism.** At width 1 the lever gives its 15 to the block it
    stands on, strongly, and that block powers the trapdoor beside it. At
    width 2 the lever powers the dust beside it, the dust its line, and
    each dust the rim block under it, which powers the trapdoor beside it.
    A trapdoor's neighbor update sets ``open`` and ``powered`` to the
    signal it reads, in the tick of the update, with no scheduled tick
    (``TrapDoorBlock.neighborChanged``; javap 26.3), so :meth:`scenarios`
    expects each trapdoor open in the tick of the pull and shut in the tick
    of the push back.

    **Judged statically.** No piston stands in the net, and nothing stands
    on, hangs on or joins a trapdoor the circuit moves: the lever stands on
    casing beside the hatch, never on a trapdoor, and no dust stands on
    one, the rim's dust standing beside the trapdoors and reading nothing
    of their ``open``. So the signal model's settle (``redstone.settle``),
    which opens the trapdoors, finds no cell whose footing or shape that
    moves, leaves nothing unjudged at either width, and reaches every
    trapdoor -- shut at rest, open with the lever thrown -- and the writer
    judges the net reached at ``proof="static"``. A hatch laid with its
    lever or its dust on a trapdoor would meet the settle's two gaps, what
    stands on a trapdoor it moves being play, and is no layout of this
    rule.

    **Positional at width 2 alone.** Width 1 holds no dust and no piston,
    so its update orders are no site's, and one copy an execution covers
    every site; width 2 holds dust, whose updates meet their neighbors in
    an order a site's position sets, so its verdicts cover the hash classes
    and seamed residues they ran at. **Chiral**: the lever stands on one
    side, so its eight turns are eight layouts.

    **What it is honest about.**

    * The bench pulls levers and presses buttons and nothing else, so a
      wooden trapdoor opening **by hand** is not game-run: it is the
      bytecode's (``useWithoutItem`` and ``toggle``, javap 26.3: a hand
      toggles ``open`` whatever the lever says, and the lever's next
      change sets it again) and the owner's hand test. An iron one opens
      by no hand. Nobody below can work the lever: the hatch is an
      entrance, worked from the room above.
    * **A trapdoor is heard and the writer does not count it.** Opening or
      shutting sends ``BLOCK_OPEN`` or ``BLOCK_CLOSE``
      (``TrapDoorBlock.playSound``), which a sculk sensor hears; the
      writer's sensor rule counts the lever, buttons, plates and pistons
      (``standing._HEARD``) and no trapdoor. The lever stands beside the
      hatch, so a sensor within 8 of a trapdoor is nearly always within 8
      of the lever and refused for that; one within 8 of a trapdoor and
      past 8 of its lever is not refused.
    * **Play is taught by block id.** ``proven.PLAYED`` learns a
      trapdoor's ``open`` and ``powered`` from the traces of the blocks
      that ran, iron and oak. A hatch laid with any other trapdoor is
      ``static`` in any case, and once opened it reads as off its rule to
      ``verify`` and to ``finish()``'s second look, by name, until a run
      records it.
    * A shut hatch stops a walk and not a dig: its walls are the casing a
      builder sets into the ground, and :meth:`passage` answers for the
      shaft's own columns alone.

    **The twin** (:meth:`twin`) is the same parts with the blocks that
    carry the lever's power glass -- the lever's block at width 1, the rim
    under the dust at width 2 -- which conducts nothing: the trapdoors never
    open. The static check refuses it (``unreached``) and ``toggle`` fails
    in every turn. It differs from :meth:`circuit` in those cells alone.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read, in the order ``width``,
    ``trapdoor``, ``casing``: a width other than 1 or 2 (``NBTError``; one
    that is no whole number of 1 or more says so); for ``trapdoor`` and
    ``casing`` each, ``FROM_PALETTE``, ``None``, a Mix, a Material or
    anything that is no block (a ``TypeError``); text that does not parse
    (the parser's ``ValueError``); a block, property or value the game does
    not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a trapdoor ``Part.trapdoor`` refuses -- a
    block that is no trapdoor, a trapdoor naming a property the rule sets,
    and a copper trapdoor that is not waxed, whose own class the signal
    model does not judge and which weathers on a random tick -- and a
    casing that cannot play the role ``line`` or the role ``course``
    (:func:`.casing.unfit`) or that is no conductor: glass is refused for
    that. A casing that is no plain block (:meth:`.parts.Part.block`) is
    refused too. Every casing taken holds a ladder on its sides.

    Immutable and hashable: equal to another when its width, trapdoor and
    casing are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The widths built so far.
    WIDTHS = (1, 2)
    #: The near rim's floor block, local (across, up, out) designed facing
    #: south: where :meth:`passage` walks from, and where a player stands
    #: to work the lever.
    NEAR = (0, -1, 1)
    STAND = NEAR
    #: The shaft's foot, the floor block a climb down the ladder ends on.
    FOOT = (0, -4, 0)

    __slots__ = ("_width", "_trapdoor", "_casing", "_memo")

    def __init__(self, width: int = 1, *, trapdoor, casing):
        set_ = object.__setattr__
        set_(self, "_width", _width(width))
        set_(self, "_trapdoor", _kept_trapdoor(trapdoor))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a HatchEntrance is immutable")

    def __delattr__(self, name):
        raise AttributeError("a HatchEntrance is immutable")

    # A value copies as itself, and pickles through its constructor, as the
    # piston door does.
    def __copy__(self) -> "HatchEntrance":
        return self

    def __deepcopy__(self, memo) -> "HatchEntrance":
        return self

    def __reduce__(self):
        return _rebuilt, (self._width, self._trapdoor, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def width(self) -> int:
        """The hatch's width in blocks: 1 or 2."""
        return self._width

    @property
    def trapdoor(self) -> BlockState:
        """The trapdoor of each hatch column, as its id alone: the rule
        sets its every property."""
        return self._trapdoor

    @property
    def casing(self) -> BlockState:
        """The block of every casing cell: its canonical state less the
        properties a block update derives."""
        return self._casing

    @property
    def columns(self) -> tuple:
        """The hatch's ``across`` values, west to east: ``1 - width`` to
        0."""
        return tuple(range(1 - self._width, 1))

    @property
    def trapdoors(self) -> tuple:
        """Each hatch column's trapdoor cell, west to east: the net's
        sinks."""
        return tuple((across, -1, 0) for across in self.columns)

    @property
    def lever(self) -> tuple:
        """The floor lever's cell: ``(1, 0, 0)`` at width 1, beside the
        hatch; ``(1, 0, -1)`` at width 2, at the rim's east end."""
        return (1, 0, 0) if self._width == 1 else (1, 0, -1)

    @property
    def mount(self) -> tuple:
        """The cells that carry the lever's power to the trapdoors, glass
        in the twin: the lever's block at width 1, the rim under the dust
        at width 2."""
        if self._width == 1:
            return ((1, -1, 0),)
        return tuple((across, -1, -1) for across in self.columns)

    def _key(self) -> tuple:
        return (self._width,) + tuple(
            (state.name, tuple(sorted(state.properties.items())))
            for state in (self._trapdoor, self._casing))

    def __eq__(self, other) -> bool:
        if not isinstance(other, HatchEntrance):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HatchEntrance, self._key()))

    def __repr__(self) -> str:
        return (f"<HatchEntrance width={self._width} "
                f"trapdoor={self._trapdoor} casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, mount) -> Circuit:
        """The hatch of :class:`HatchEntrance`'s docstring, the cells of
        :attr:`mount` holding ``mount``."""
        casing = self._casing
        carried = set(self.mount)

        def power(cell):
            return Part.block(cell, mount if cell in carried else casing,
                              casing=_POWER_ROLE)

        parts = []
        for across in self.columns:
            parts.append(Part.trapdoor((across, -1, 0), self._trapdoor,
                                       against="north", top=True))
            for up in (-2, -3):
                parts.append(Part.block((across, up, 0), _LADDER))
                parts.append(Part.block((across, up, -1), casing,
                                        casing=_WALL_ROLE))
            parts.append(Part.block((across, -4, 0), casing,
                                    casing=_WALL_ROLE))
            parts.append(Part.block((across, -1, 1), casing,
                                    casing=_WALL_ROLE))
        lever = self.lever
        if self._width == 1:
            parts.append(Part.block((0, -1, -1), casing, casing=_WALL_ROLE))
            parts.append(power((1, -1, 0)))
        else:
            for across in self.columns:
                parts.append(power((across, -1, -1)))
                parts.append(Part.dust((across, 0, -1)))
            parts.append(power((1, -1, -1)))
        parts.append(Part.lever(lever, on="down"))
        volume = {}
        for across in self.columns:
            volume[(across, 0, 0)] = "access"
            volume[(across, 1, 0)] = "access"
        return Circuit(
            parts, name=name,
            ports=[Port("switch", lever, "south", HAND, stand=self.STAND)],
            nets=[Net("switch", (lever,), self.trapdoors)],
            volume=volume)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The hatch entrance, unplaced, named ``"hatch entrance"``: what
        a session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_NAME, self._casing))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"hatch entrance, its
        power on glass"``: the same parts with the cells of :attr:`mount`
        glass, which carries no signal, so the trapdoors never open. It
        differs from :meth:`circuit` in those cells alone."""
        return self._memoized(
            "twin", lambda: self._made(_TWIN_NAME, BlockState(_GLASS)))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit -- as the prototype ran it:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the hatch is written at rest, shut;
        2. the lever is pulled, and in that tick each trapdoor is
           ``open=true, powered=true`` -- a trapdoor answers its neighbor
           update at once, with no scheduled tick;
        3. four ticks on, ``Snapshot("open")`` records the hatch open;
        4. the lever is pushed back, and in that tick each trapdoor is
           ``open=false, powered=false``;
        5. four ticks on, every state of the box stands as it did at rest
           (``Unchanged("rest", name="restored")``).

        No step needs a player, the sky or a dimension, and nothing is
        measured: each change is expected in the tick of its stimulus.
        Built for the width, whose lever and trapdoors its steps name."""
        return (_toggle(self._width),)

    def case_id(self) -> str:
        """The id the probe runs this hatch under:
        ``hatch_entrance_<trapdoor>_<width>``, the trapdoor named by its id
        less its namespace and ``_trapdoor`` -- ``iron``, ``oak``,
        ``waxed_copper`` -- and its twin's, the same with ``_twin``."""
        bare = self._trapdoor.name.split(":", 1)[-1]
        if bare.endswith("_trapdoor"):
            bare = bare[:-len("_trapdoor")]
        return f"hatch_entrance_{bare}_{self._width}"

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the hatch, which
        must pass, and its twin, which must fail, in every frame. No cross
        case: a hatch in another casing is ``static``."""
        scenarios = self.scenarios()
        ident = self.case_id()
        return ((ident, self.circuit(), scenarios, "pass"),
                (f"{ident}_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The hatch stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the trapdoor of column 0 at ``(x,
        y, z)`` itself -- the floor course is ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The hatch placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the trapdoor of column 0:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this hatch or its twin, laid over the world -- its cells, its
        volume as air -- so it reads the same before the machine is written
        and after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, in the box of the hatch columns and
        the near rim alone -- ``across`` ``1 - width`` to 0, ``out`` 0 to
        1, ``up`` -4 to ``HEAD_ROOM`` -- since the rule answers for its
        shaft:

        1. with the hatch open, with no jump, :attr:`FOOT` must be reached
           and the walk come back, else ``"with the hatch open nobody climbs
           from <near> down to <foot> and back"``;
        2. at rest, shut, with a jump allowed, :attr:`FOOT` must not be
           reached, else ``"with the hatch shut a walk passes from <near>
           down to <foot>"``.

        **The open hatch is the game's own ladder rule.** A body in an open
        trapdoor's cell climbs it where the block below is a ladder of the
        trapdoor's facing (``LivingEntity.trapdoorUsableAsLadder``, javap
        26.3), and an open trapdoor's shape is the panel a ladder of that
        facing has (``TrapDoorBlock.getShape``, ``LadderBlock``). The walk
        reads an open trapdoor as a wall (``survey.step_kind``), the safe
        reading anywhere else, and is not changed for this: the open pose
        lays, in each trapdoor's cell, the ladder under it where that rule
        holds, and the trapdoor open, ``open=true, powered=true``, where it
        does not -- no ladder under it, or one of another facing -- which
        the walk cannot climb through, and the first fault says so.

        Where nobody can stand on :attr:`NEAR` -- a block over it, inside
        the box -- the first walk has nowhere to start, and its fault is
        the answer; the second, which could not pass either, says nothing.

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
        foot = placed.world_cell(self.FOOT)
        corners = [placed.world_cell((across, up, out))
                   for across in (self.columns[0], 0)
                   for up in (-4, HEAD_ROOM) for out in (0, 1)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        space = StepSpace(save, overlay=rest, dimension=dimension)
        opened = dict(rest)
        for cell in self.trapdoors:
            here = placed.world_cell(cell)
            opened[here] = _opened(rest[here], space.block(
                here[0], here[1] - 1, here[2]))
        open_fault = _OPEN_FAULT.format(near=near, foot=foot)
        if space.stand_top(*near) is None:
            return [open_fault]
        faults = []
        walked = reachable(StepSpace(save, overlay=opened,
                                     dimension=dimension),
                           near, low, high, allow_jump=False)
        if foot not in walked.reached or foot in walked.stranded:
            faults.append(open_fault)
        # The open pose changes the trapdoors' cells alone, at ``out`` 0,
        # and stand_top over NEAR reads ``out`` 1, so where the shut walk
        # starts the open one could. A jump allowed is the stricter claim,
        # that not even a jump passes a shut hatch.
        walked = reachable(space, near, low, high, allow_jump=True)
        if foot in walked.reached:
            faults.append(_SHUT_FAULT.format(near=near, foot=foot))
        return faults


def _opened(trapdoor: BlockState, below) -> BlockState:
    """What the open pose lays in a trapdoor's cell: the ladder ``below``
    it where the game climbs an open trapdoor as a ladder -- a
    ``minecraft:ladder`` under it, of the trapdoor's facing
    (``LivingEntity.trapdoorUsableAsLadder``) -- and otherwise the trapdoor
    itself, open and powered as the lever leaves it."""
    if (below is not None and below.name == "minecraft:ladder"
            and below.properties.get("facing")
            == trapdoor.properties.get("facing")):
        return below
    return BlockState(trapdoor.name, {**trapdoor.properties,
                                      "open": "true", "powered": "true"})


def _width(width) -> int:
    """``width`` if it is a width built so far, else the ``NBTError``
    saying why not."""
    if (isinstance(width, bool) or not isinstance(width, int)
            or width < 1):
        raise NBTError(f"{_RULE}'s width is a whole number of 1 or more, the "
                       f"hatch's width in blocks, not {width!r}")
    if width not in HatchEntrance.WIDTHS:
        raise NBTError(f"{_RULE} is built 1 or 2 wide: a hatch {width} wide "
                       f"is a layout the game has not run")
    return width


def _kept_trapdoor(trapdoor) -> BlockState:
    """``trapdoor`` as the hatch keeps it, its id alone: refused as a
    palette's, None, a Mix, a Material or no block, held to the game's
    registry, then to ``Part.trapdoor``'s refusals in the rule's words."""
    if trapdoor is FROM_PALETTE:
        raise TypeError(f"{_RULE}'s trapdoor is named at the call, not read "
                        f"from a Builder's palette: a machine has no material "
                        f"default, so pass the block's id")
    if trapdoor is None:
        raise TypeError(f"{_RULE}'s trapdoor is None, which names no block: "
                        f"name the trapdoor of the hatch, as "
                        f"trapdoor='minecraft:iron_trapdoor'")
    _one_block(trapdoor, "trapdoor", _RULE)
    given = check_state(trapdoor)
    try:
        Part.trapdoor((0, -1, 0), given, against="north", top=True)
    except NBTError as refused:
        raise NBTError(f"{_RULE} refuses trapdoor={given}: {refused}") \
            from None
    return BlockState(given.name)


def _kept_casing(casing) -> BlockState:
    """``casing`` as the hatch keeps it: refused as a Mix or a Material,
    then held to the roles ``line`` and ``course``
    (:func:`.casing.keep`), then to the hatch's own row, that it
    conducts."""
    _one_block(casing, "casing", _RULE)
    stands = "its lever stands on and its ladders hang on"
    kept = keep(casing, _POWER_ROLE, rule=_RULE, stands=stands,
                probe=(1, -1, 0))
    keep(casing, _WALL_ROLE, rule=_RULE, stands=stands, probe=(0, -4, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


@lru_cache(maxsize=None)
def _toggle(width: int) -> Scenario:
    """HatchEntrance's one scenario (:meth:`HatchEntrance.scenarios`) at
    ``width``, built once a width."""
    lever = (1, 0, 0) if width == 1 else (1, 0, -1)
    doors = [(across, -1, 0) for across in range(1 - width, 1)]
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(lever),
        *(Expect(door, {"open": "true", "powered": "true"})
          for door in doors),
        Wait(4),
        Snapshot("open"),
        Use(lever),
        *(Expect(door, {"open": "false", "powered": "false"})
          for door in doors),
        Wait(4),
        Unchanged("rest", name="restored"),
    ))


def _rebuilt(width, trapdoor, casing) -> HatchEntrance:
    """A hatch rebuilt through its constructor, which is how one
    unpickles."""
    return HatchEntrance(width, trapdoor=trapdoor, casing=casing)
