"""The vault door: a doorway two leaves deep, shut and opened in stages,
family ``vaults``.

One rule stands here, :class:`VaultDoor`, which answers the catalog's
request "vault and Jeb doors, repeater cascade" for its vault half: two
layers of :class:`~.pistons.PistonDoor`'s geometry in a wall three thick,
one lever working both through a cascade of repeaters, so that shutting
the inner layer moves first and the outer one after it, and opening the
outer one moves first and the inner one last -- "open 1..k, close k..1"
at k = 2.

**Where the design came from.** The game's own ``PistonBaseBlock``,
``PistonMovingBlockEntity`` and ``RepeaterBlock`` (javap 26.3). Each layer
is PistonDoor's stacked sticky pair with a quasi-powered lower piston, the
common 2x2 door feed (Minecraft Wiki, "Tutorial: Piston uses", piston
doors), and a line fed both through a short delay and a long one, ORed by
dust, is the standard way to give a signal edges of two lengths. The
layout, the node, the delays and the stage order are ours, worked out from
the bytecode (the group's design). Its first
development run, of 2026-12-03 (one launch, 32 copies a frame at 16 hash
classes and 16 seams, writing nothing), measured every stage at the
arithmetic's tick in all eight frames and every copy, and failed the twin
at ``inner_held`` in every copy; the game's own verdicts are the
``vaults`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep
from .circuit import Circuit, HAND, Net, Port, Stroke
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    Expect,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
)

__all__ = ["VaultDoor"]

#: The circuit's name, and its twin's.
_NAME = "vault door"
_TWIN_NAME = "vault door, a repeater turned round"

#: The rule's name, as its refusals say it.
_RULE = "VaultDoor"

#: The casing roles (``casing.ROLES``): the cells that carry or stand under
#: the signal, the courses that only stand, and the leaves.
_LINE_ROLE = "line"
_COURSE_ROLE = "course"
_LEAF_ROLE = "leaf"

#: The door's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must pass "
                    "through the block it hangs on to the node's dust, and "
                    "each post's and lintel's power from the dust on it to "
                    "the pistons beside and under it")


def _arithmetic(outer: int, inner: int, held: int) -> MappingProxyType:
    """The door's arithmetic, in ticks, for repeaters of delay ``outer``
    before the outer line (``RA``), ``inner`` on the inner line's short way
    (``RB1``) and ``held`` in all on its long way (``RB3`` and ``RB2``):
    each stage's tick from the pull (``shutting``) or the push back
    (``opening``), as ``(tick, what happens)``, and ``stages``, the four
    the scenario measures -- ``inner_shut``, ``outer_shut``,
    ``outer_open`` and ``inner_open``, each the tick the layer's leaves are
    set down -- with ``outer_clear`` and ``inner_clear``, the ticks each
    layer's doorway turns to air.

    A repeater of delay ``d`` passes an edge ``2 d`` ticks on; a piston
    powered by a scheduled tick runs its block event in that tick
    (``ServerLevel.runBlockEvents`` runs its queue until it is empty, javap
    26.3), and its block is set down 2 ticks later
    (``PistonMovingBlockEntity``). A retraction clears the doorway cell in
    its block event (``PistonBaseBlock.moveBlocks`` sets every cell it
    leaves to air at once) and sets the leaf down at home 2 ticks later. A
    line fed by both of the inner line's ways rises with the shorter and
    falls with the longer; the outer line, fed only through ``RA``, rises
    and falls with it.

    The order holds, with each stage's at-once check, only for ``inner +
    2 <= outer`` and ``outer + 2 <= held``: the inner layer must be set
    down before the outer one's block event puts a moving piston in the
    outer doorway, and the outer layer home before the inner one's block
    event clears the inner doorway. Any other delays are refused. Only the
    rule's own delays, 4, 1 and 4 + 4, are the design's; the game measures
    them."""
    for name, value in (("outer", outer), ("inner", inner), ("held", held)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise NBTError(f"the vault door's arithmetic takes whole repeater "
                           f"delays of 1 or more, not {name} {value!r}")
    if not (inner + 2 <= outer and outer + 2 <= held):
        raise NBTError(f"the vault door's arithmetic holds only for repeater "
                       f"delays inner + 2 <= outer and outer + 2 <= held, "
                       f"not inner {inner}, outer {outer} and held {held}")
    rise_inner, rise_outer = 2 * inner, 2 * outer
    fall_outer, fall_inner = 2 * outer, 2 * held
    shutting = (
        (rise_inner, "the inner line rises through the short way, and the "
                     "inner pistons go out"),
        (rise_inner + 2, "the inner leaves are set down in the inner "
                         "doorway"),
        (rise_outer, "the outer line rises, and the outer pistons go out"),
        (rise_outer + 2, "the outer leaves are set down in the outer "
                         "doorway"),
        (2 * held, "the long way reaches the inner line, already up"),
    )
    opening = (
        (2 * inner, "the short way falls; the long way holds the inner "
                    "line up"),
        (fall_outer, "the outer line falls: the outer pistons go back and "
                     "the outer doorway is air"),
        (fall_outer + 2, "the outer leaves are home"),
        (fall_inner, "the long way falls: the inner pistons go back and the "
                     "inner doorway is air"),
        (fall_inner + 2, "the inner leaves are home"),
    )
    stages = MappingProxyType({
        "inner_shut": rise_inner + 2, "outer_shut": rise_outer + 2,
        "outer_clear": fall_outer, "outer_open": fall_outer + 2,
        "inner_clear": fall_inner, "inner_open": fall_inner + 2})
    return MappingProxyType({"shutting": shutting, "opening": opening,
                             "stages": stages})


class VaultDoor:
    """A doorway two leaves deep in a wall three thick, shut and opened in
    stages by one lever: the catalog's "vault and Jeb doors, repeater
    cascade" for its vault half.

    ``layers`` is the number of layers, 2, the one size built
    (:attr:`SIZES`). ``casing`` names the block of the casing cells -- the
    sill, the vestibule, the posts, the lintels, the lever's block and the
    node's floor -- and ``leaf`` the block of the eight leaves: each an id,
    a :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. Each layer is PistonDoor's geometry at its own ``out``
    (:attr:`LAYERS`): the outer layer at out 0, the inner at out 2, and the
    vestibule between them at out 1, two high, which a walker passes
    through. For each layer at ``out`` o:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(-2, 0..1, o)``; ``(3, 0..1, o)``         sticky pistons pushing
                                                east; pushing west
    ``(-1, 0..1, o)``, ``(2, 0..1, o)``         the leaves (:attr:`HOMES`)
    ``(-2..3, 2, o)``                           casing: the lintel
    ``(-2..3, 3, o)``                           dust: the layer's line
    ``(-3, 0..1, o)``; ``(-3, 2, o)``           casing: the post; dust on
                                                it, climbing to the line
    ==========================================  ========================

    And once:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(-3..3, -1, 0..2)``                       casing: the sill
    ``(-2..-1, 0..1, 1)``, ``(2..3, 0..1, 1)``, casing: the vestibule's
    ``(-3, 0..1, 1)``, ``(-2..3, 2, 1)``        walls and ceiling
    ``(-6, 2, 0)`` (:attr:`MOUNT`); ``(-6, 2,   casing, the lever's block;
    -1)`` (:attr:`LEVER`)                       a lever on its north face
    ``(-5, 2, 0..5)``, ``(-4, 2, 5)``,          dust: the node, each on
    ``(-3, 2, 5)``                              casing at ``up=1``
    ``(-4, 2, 0)`` toward east, delay 4         ``RA``, into the outer
                                                post's dust
    ``(-4, 2, 2)`` toward east, delay 1         ``RB1``, the inner line's
                                                short way
    ``(-3, 2, 4)``, ``(-3, 2, 3)`` toward       ``RB3``, ``RB2``: its long
    north, delay 4 each                         way, into the inner
                                                post's dust
    ==========================================  ========================

    Each repeater stands on casing. 109 blocks -- 66 casing, 22 dust, 8
    sticky pistons, 8 leaves, 4 repeaters and the lever -- 10 across by 5
    up by 7 out. The posts, lintels, the lever's block and the casing under
    the node and the repeaters are marked ``casing="line"``; the sill and
    the vestibule, which only stand, ``casing="course"``; the leaves
    ``casing="leaf"``.

    **Volume.** Each layer's doorway, ``(0..1, 0..1, 0)`` and ``(0..1, 0..1,
    2)``, ``sweep``; the vestibule's two columns at out 1 and the cells
    before and behind the door, at out -1 and 3, ``access``; and
    ``clear`` (:attr:`CLEAR`) over each post's dust, where a conductor
    would cut its climb to the line -- the two cells found by standing stone
    in every empty cell of the box grown by one and reading each dust's
    shape again -- and over the vestibule's ceiling, ``(-2..3, 3, 1)``,
    which keeps the two lines apart. One port, ``switch``, the lever worked
    by hand from :attr:`STAND`. One net, ``switch``, from the lever to all
    eight pistons, which the writer does not judge, since either piston of
    a layer may travel as the circuit settles, as PistonDoor's: so the
    rule is written only at ``run``. Eight strokes (:attr:`PISTONS`), each
    pushing its one leaf from its home into its doorway and, declared to
    return, pulling it back.

    **The mechanism.** The lever gives its 15 to the block it hangs on, and
    the node's dust takes it and runs past the three repeaters at the head
    of the three ways, 15 down to 8: ``RA`` into the outer post's dust,
    ``RB1`` and the pair ``RB3``, ``RB2`` both into the inner post's dust,
    which joins them. Each post's dust climbs to its layer's line, and each
    layer is PistonDoor's: each upper piston under a powered lintel block,
    each lower one powered by quasi-connectivity alone. The repeaters are
    diodes, so the inner line's long way never holds the node up.

    **The arithmetic** (:meth:`arithmetic`). Pulled: ``RB1`` gives the
    inner line at 2 and the inner leaves are set down at 4
    (``inner_shut``); ``RA`` gives the outer line at 8 and the outer leaves
    are set down at 10 (``outer_shut``). Pushed back: ``RA`` drops the
    outer line at 8, the outer doorway is air then and its leaves home at
    10 (``outer_open``); ``RB1`` drops at 2, but ``RB2`` holds the inner
    line until 16, so the inner doorway is air at 16 and its leaves home at
    18 (``inner_open``). The stages are 6 ticks apart shutting and 8
    opening.

    **Chiral and positional**, as PistonDoor: the node stands on one side,
    so its eight turns are eight layouts, and it holds dust and pistons.

    **What it is honest about.** It is open at rest and the lever shuts it,
    since a piston is written retracted. One lever, on the near side:
    nobody behind the door can work it. Its walk (:meth:`passage`) answers
    for the doorway's west column alone, from two before the door to two
    behind it; the wall it stands in is the builder's. Another casing or
    leaf is ``static`` and refused at the default proof.

    **The twin** (:meth:`twin`) is the same 109 parts with ``RB2`` turned
    round, so the inner line's long way reaches nothing and the inner
    layer opens 4 ticks after the push back, before the outer one. No
    static check refuses it -- every piston is still reached, the inner
    ones through ``RB1`` -- and the strokes are the door's; the scenario's
    stage check after ``outer_open``, ``inner_held``, fails it in the game.

    Refused as it is made, with nothing read: ``layers`` that is no whole
    number of 1 or more, or any but 2 (``NBTError``); for ``casing`` and
    ``leaf`` each, ``FROM_PALETTE``, ``None``, a Mix, a Material or
    anything that is no block (a ``TypeError``); text that does not parse
    (the parser's ``ValueError``); a block, property or value the game does
    not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line`` or
    that is no conductor, and a leaf that cannot play the role ``leaf``.

    Immutable and hashable: equal to another when their sizes, casings and
    leaves are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: Each layer's ``out``: the outer layer in the front plane, the inner
    #: in the back plane.
    LAYERS = MappingProxyType({"outer": 0, "inner": 2})
    #: Each layer's doorway, local (across, up, out), designed facing
    #: south: the west column low and high, then the east.
    DOORWAYS = MappingProxyType({
        layer: ((0, 0, out), (0, 1, out), (1, 0, out), (1, 1, out))
        for layer, out in (("outer", 0), ("inner", 2))})
    #: Each stroke's piston, by the stroke's name, outer layer first: the
    #: eight sinks of the net ``switch``.
    PISTONS = MappingProxyType({
        f"{layer}_{height}_{side}": (across, up, out)
        for layer, out in (("outer", 0), ("inner", 2))
        for side, across in (("left", -2), ("right", 3))
        for height, up in (("low", 0), ("high", 1))})
    #: Each stroke's leaf, where it rests, by the stroke's name.
    HOMES = MappingProxyType({
        f"{layer}_{height}_{side}": (across, up, out)
        for layer, out in (("outer", 0), ("inner", 2))
        for side, across in (("left", -1), ("right", 2))
        for height, up in (("low", 0), ("high", 1))})
    #: The lever, and the block it hangs on.
    LEVER = (-6, 2, -1)
    MOUNT = (-6, 2, 0)
    #: The floor block a player stands on to work the lever.
    STAND = (-6, -1, -3)
    #: The node's dust, from the lever's block on.
    NODE = ((-5, 2, 0), (-5, 2, 1), (-5, 2, 2), (-5, 2, 3), (-5, 2, 4),
            (-5, 2, 5), (-4, 2, 5), (-3, 2, 5))
    #: The repeaters, by name: ``(cell, toward, delay)``.
    REPEATERS = MappingProxyType({
        "RA": ((-4, 2, 0), "east", 4),
        "RB1": ((-4, 2, 2), "east", 1),
        "RB3": ((-3, 2, 4), "north", 4),
        "RB2": ((-3, 2, 3), "north", 4)})
    #: The ``clear`` cells: over each post's dust, then over the
    #: vestibule's ceiling.
    CLEAR = ((-3, 3, 0), (-3, 3, 2)) + tuple((across, 3, 1)
                                             for across in range(-2, 4))
    #: The floor blocks :meth:`passage` walks from and to: two before the
    #: outer doorway's west column, and two behind the inner one's.
    NEAR = (0, -1, -2)
    FAR = (0, -1, 4)
    #: The sizes built so far, in layers.
    SIZES = (2,)

    __slots__ = ("_layers", "_casing", "_leaf", "_memo")

    def __init__(self, layers: int = 2, *, casing, leaf):
        set_ = object.__setattr__
        set_(self, "_layers", _layers(layers))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a VaultDoor is immutable")

    def __delattr__(self, name):
        raise AttributeError("a VaultDoor is immutable")

    def __copy__(self) -> "VaultDoor":
        return self

    def __deepcopy__(self, memo) -> "VaultDoor":
        return self

    def __reduce__(self):
        return _rebuilt, (self._layers, self._casing, self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def layers(self) -> int:
        """The number of layers: 2."""
        return self._layers

    @property
    def casing(self) -> BlockState:
        """The block of the casing cells: its canonical state less the
        properties a block update derives."""
        return self._casing

    @property
    def leaf(self) -> BlockState:
        """The block of the eight leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    def _key(self) -> tuple:
        return (self._layers,
                (self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._leaf.name,
                 tuple(sorted(self._leaf.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, VaultDoor):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((VaultDoor, self._key()))

    def __repr__(self) -> str:
        return (f"<VaultDoor {self._layers} layers casing={self._casing} "
                f"leaf={self._leaf}>")

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The door's arithmetic at its own delays (:func:`_arithmetic`):
        ``inner_shut`` 4, ``outer_shut`` 10, ``outer_open`` 10 and
        ``inner_open`` 18, with each line of both tables."""
        delays = {name: delay for name, (_, _, delay)
                  in cls.REPEATERS.items()}
        return _arithmetic(delays["RA"], delays["RB1"],
                           delays["RB3"] + delays["RB2"])

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, turned: bool) -> Circuit:
        """The door of :class:`VaultDoor`'s docstring, ``RB2`` turned round
        or not."""
        parts = []

        def casing(cell, role=_LINE_ROLE):
            parts.append(Part.block(cell, self._casing, casing=role))

        for layer, out in self.LAYERS.items():
            for stroke, piston in self.PISTONS.items():
                if not stroke.startswith(layer):
                    continue
                parts.append(Part.piston(
                    piston, pushing="east" if piston[0] < 0 else "west",
                    sticky=True))
                parts.append(Part.block(self.HOMES[stroke], self._leaf,
                                        casing=_LEAF_ROLE))
            for across in range(-2, 4):
                casing((across, 2, out))
                parts.append(Part.dust((across, 3, out)))
            casing((-3, 0, out))
            casing((-3, 1, out))
            parts.append(Part.dust((-3, 2, out)))
        for across in range(-3, 4):
            for out in range(3):
                casing((across, -1, out), _COURSE_ROLE)
        for across in (-3, -2, -1, 2, 3):
            for up in (0, 1):
                casing((across, up, 1), _COURSE_ROLE)
        for across in range(-2, 4):
            casing((across, 2, 1), _COURSE_ROLE)
        casing(self.MOUNT)
        parts.append(Part.lever(self.LEVER, on="south"))
        for across, up, out in self.NODE:
            parts.append(Part.dust((across, up, out)))
            casing((across, up - 1, out))
        for repeater, (cell, toward, delay) in self.REPEATERS.items():
            if turned and repeater == "RB2":
                toward = "south"
            parts.append(Part.repeater(cell, toward=toward, delay=delay))
            casing((cell[0], cell[1] - 1, cell[2]))
        volume = {}
        for doorway in self.DOORWAYS.values():
            volume.update(dict.fromkeys(doorway, "sweep"))
        for across, up, _ in self.DOORWAYS["outer"]:
            for out in (-1, 1, 3):
                volume[(across, up, out)] = "access"
        volume.update(dict.fromkeys(self.CLEAR, "clear"))
        return Circuit(
            parts, name=name, volume=volume,
            ports=[Port("switch", self.LEVER, "north", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,), tuple(self.PISTONS.values()))],
            strokes=[Stroke(stroke, piston, (self.HOMES[stroke],))
                     for stroke, piston in self.PISTONS.items()])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The vault door, unplaced, named ``"vault door"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"vault door, a
        repeater turned round"``: it differs from :meth:`circuit` in
        ``RB2``'s state alone, turned to give its signal south, where
        nothing reads it."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(stages,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when no
           cell of the box changes, and every state stands as at rest: the
           door is written at rest, open;
        2. the lever is pulled; each inner doorway cell holds the leaf
           within 8 ticks of the pull, the first measured as ``inner_shut``
           (4 by :meth:`arithmetic`); at once, each outer doorway cell is
           still air (``outer_waits``); each outer doorway cell holds the
           leaf within 16, the first measured as ``outer_shut`` (10); the
           box goes still within 40, measured as ``closed``; at once every
           piston is extended, and ``Snapshot("shut")`` records the pose;
        3. the lever is pushed back; each outer doorway cell is air within
           16, the first measured as ``outer_clear`` (8), and each outer
           home holds its leaf within 16, the first measured as
           ``outer_open`` (10); at once, each inner doorway cell still holds
           the leaf (``inner_held``), the check the twin fails; each inner
           doorway cell is air within 24, the first measured as
           ``inner_clear`` (16), and each inner home holds its leaf within
           24, the first measured as ``inner_open`` (18); the box goes still
           within 40, unmeasured, since it is still by the time the step is
           read; at once every home holds its
           leaf, every state of the box stands as at rest (``restored``),
           and ``Snapshot("back")`` records the pose.

        Every window counts from the lever's use before it. No pose is taken
        between stages: after the inner layer shuts ``RA``'s tick is still
        pending, and after the outer one opens ``RB2``'s, and a ``Still``
        waits on every pending tick. Built for the leaf's id, which its
        steps name."""
        return (_stages(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame."""
        scenarios = self.scenarios()
        return (("vault_door", self.circuit(), scenarios, "pass"),
                ("vault_door_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned: the
        sill's cell under the outer doorway's low west cell at ``(x, y, z)``
        itself."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the outer doorway's low west
        cell."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of this
        door or its twin, laid over the world -- its cells, its volume as
        air -- so it reads the same before the machine is written and after.
        Two walks by :func:`~heaton_voxel.craft.survey.reachable` from
        :attr:`NEAR`'s world cell, in the box of the doorway's west column
        alone -- ``across`` 0, ``out`` -2 to 4, ``up`` -1 to ``HEAD_ROOM``:

        1. at rest, with no jump, :attr:`FAR` must be reached and the walk
           come back, else ``"with the door open nobody walks through from
           <near> to <far> and back"``;
        2. with all eight strokes out, with a jump allowed, :attr:`FAR` must
           not be reached, else ``"with the door shut a walk passes from
           <near> to <far>"``.

        Where nobody can stand on :attr:`NEAR`, the first walk has nowhere
        to start, and its fault is the answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((0, up, out)) for up in (-1, HEAD_ROOM)
                   for out in (-2, 4)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        shut = dict(rest)
        shut.update(placed.world_pose(*self.PISTONS))
        faults = []
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return [f"with the door open nobody walks through from {near} to "
                    f"{far} and back"]
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            faults.append(f"with the door open nobody walks through from "
                          f"{near} to {far} and back")
        # The shut pose changes the doorways and the homes alone, at out 0
        # and 2, so where the open walk could start the shut one can.
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


def _layers(layers) -> int:
    """``layers`` if it is a size built so far, else the ``NBTError``
    saying why not."""
    if isinstance(layers, bool) or not isinstance(layers, int) or layers < 1:
        raise NBTError(f"{_RULE}'s layers is a whole number of 1 or more, the "
                       f"door's depth in leaves, not {layers!r}")
    if layers not in VaultDoor.SIZES:
        raise NBTError(f"{_RULE} is built 2 layers deep: a door {layers} "
                       f"layers deep has not been run in the game")
    return layers


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    door's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE_ROLE, rule=_RULE,
                stands="its lever, its dust and its repeaters stand on",
                probe=VaultDoor.MOUNT)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _kept_leaf(leaf) -> BlockState:
    """``leaf`` as the door keeps it: refused as a Mix or a Material, then
    held to the role ``leaf`` (:func:`.casing.keep`). Nobody walks on a
    leaf, so it has no row of the door's own."""
    _one_block(leaf, "leaf", _RULE)
    return keep(leaf, _LEAF_ROLE, rule=_RULE,
                stands="its pistons push into the doorways",
                probe=VaultDoor.HOMES["outer_low_left"], argument="leaf")


@lru_cache(maxsize=None)
def _stages(leaf: str) -> Scenario:
    """VaultDoor's one scenario (:meth:`VaultDoor.scenarios`) for leaves of
    the block ``leaf``, built once a block."""
    door = VaultDoor
    air = "minecraft:air"
    outer, inner = door.DOORWAYS["outer"], door.DOORWAYS["inner"]
    outer_homes = tuple(home for stroke, home in door.HOMES.items()
                        if stroke.startswith("outer"))
    inner_homes = tuple(home for stroke, home in door.HOMES.items()
                        if stroke.startswith("inner"))

    def each(cells, name, *, block=leaf, within=0):
        return tuple(Expect(cell, block=block, within=within,
                            name=name if index == 0 else None)
                     for index, cell in enumerate(cells))

    return Scenario("stages", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(door.LEVER),
        *each(inner, "inner_shut", within=8),
        *each(outer, "outer_waits", block=air),
        *each(outer, "outer_shut", within=16),
        Still(timeout=40, name="closed"),
        *(Expect(piston, {"extended": "true"})
          for piston in door.PISTONS.values()),
        Snapshot("shut"),
        Use(door.LEVER),
        *each(outer, "outer_clear", block=air, within=16),
        *each(outer_homes, "outer_open", within=16),
        *each(inner, "inner_held"),
        *each(inner, "inner_clear", block=air, within=24),
        *each(inner_homes, "inner_open", within=24),
        Still(timeout=40),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def _rebuilt(layers, casing, leaf) -> VaultDoor:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return VaultDoor(layers, casing=casing, leaf=leaf)
