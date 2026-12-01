"""The hidden door: a niche in a wall face that two sticky pistons fill.

One rule stands here, :class:`HiddenDoor`, which answers the catalog's
request "bookshelf door" (``catalog.RULES``) at one size: an opening one
wide and two high in a wall face one block thick, shut from behind by two
leaves pushed sideways across its back. It is :class:`~.pistons.PistonDoor`'s
half turned behind a face, in that rule's mold, and in its family's words
(``entrances``).

**Where the design came from.** The game's own ``PistonBaseBlock``: the
stacked sticky pair with a quasi-powered lower piston is the common door
feed (Minecraft Wiki, "Tutorial: Piston uses", piston doors), which
:mod:`.pistons` cites for the 2x2 door. Ours: the face, the recess, and the
lever through the face. The layout that ran first is the design's scratch
prototype (``core-set/group2/proto/small.py``, ``hidden()``), run in all
eight turns on 2026-11-30 as a development run that wrote nothing; the
game's own verdicts are the ``entrances`` family's fixture's.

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
    Wait,
    Wake,
)

__all__ = ["HiddenDoor"]

#: The circuit's name, and its twin's.
_NAME = "hidden door"
_TWIN_NAME = "hidden door, a piston not sticky"

#: The rule's name, as its refusals say it.
_RULE = "HiddenDoor"

#: The casing roles (``casing.ROLES``): the sill and the face stand as
#: written, and the leaves are carried.
_SILL_ROLE = "course"
_FACE_ROLE = "course"
_LEAF_ROLE = "leaf"

#: The door's own row for its face, beyond the role ``course``: the lever
#: hangs on a face block, whose power reaches the pistons behind it.
_FACE_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must "
                         "pass through the face block it hangs on to the "
                         "pistons behind it")


class HiddenDoor:
    """An opening one wide and two high in a wall face, shut from behind by
    two sticky pistons at the pull of a lever and opened by its push back:
    the catalog's "bookshelf door", built at that one size, the face and
    the leaves of any one block the roles take -- a bookshelf in the sample.

    ``face`` names the block of the ten face cells, ``leaf`` the block of
    the two leaves the pistons push across the back of the opening, and
    ``casing`` the block of the eight sill cells under them: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for all three:
    a door of other blocks than the ones the game ran is ``static``, and
    one picked cell by cell would be another layout at every site. The
    face and the leaf may be the same block, and in the sample are.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. The face runs along ``across`` at ``out`` 0, the room is on its
    north side (``out`` below 0), a walker passes along ``out``, and the
    opening is :attr:`OPENING`, ``(0, 0..1, 0)``:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(-2..1, -1, 0..1)``                       casing: the sill,
                                                ``casing="course"``
    ``(-2..1, 0..2, 0)`` less :attr:`OPENING`   the face, ten cells,
                                                ``casing="course"``
    ``(-2, 1, -1)`` (:attr:`LEVER`)             a lever on the face
                                                block south of it, off
    ``(-2, 0, 1)``, ``(-2, 1, 1)``              sticky pistons pushing
    (:attr:`PISTONS`)                           east, retracted
    ``(-1, 0, 1)``, ``(-1, 1, 1)``              the leaves,
    (:attr:`HOMES`)                             ``casing="leaf"``
    ==========================================  ========================

    Twenty-three blocks in a 4 x 4 x 3 box. Volume: :attr:`SWEEP`,
    ``(0, 0..1, 1)``, kept clear for ``sweep``, where the leaves come to;
    the opening itself, the two cells before it and the two behind the
    sweep, ``(0, 0..1, 0)``, ``(0, 0..1, -1)`` and ``(0, 0..1, 2)``, for
    ``access``, the room a walker passes through in. One port, ``switch``,
    the lever worked by hand from :attr:`STAND`, on the room side; one net,
    ``switch``, from the lever to both pistons; two strokes, ``low`` and
    ``high`` (:attr:`PISTONS`), each pushing its one leaf from its home into
    the sweep behind the opening and, declared to return, pulling it back.

    **The mechanism.** The lever gives its 15 to the face block it hangs
    on, ``(-2, 1, 0)``, strongly, and that block powers what stands beside
    it: the upper piston behind it, a direct input. The lower piston is
    powered by quasi-connectivity alone: ``PistonBaseBlock.getNeighborSignal``
    asks the cells round ``pos.above()`` as well as those round the
    piston's own cell (javap 26.3), and the powered face block is one of
    them, as the static signal model reads it (``redstone.quasi_powered``).
    It hears of it when the piston over it changes. No dust.

    **Timing.** As the 2x2 door's: each stroke out 3 ticks after the pull
    and home 3 after the push back (``PistonMovingBlockEntity.TICKS_TO_EXTEND``
    2; javap 26.3), which :meth:`scenarios` measures as ``closed`` and
    ``opened`` and the scratch prototype's development run found in all
    eight frames and every copy; the game's own verdicts are the family's
    fixture's.

    **Chiral.** The pistons and the lever stand on one side, so a mirror
    image is no turn of it: its eight turns are eight layouts.
    **Positional.** It holds pistons, whose updates meet their neighbors in
    an order a site's position sets, so its verdicts cover the hash classes
    and seamed residues they ran at.

    **Written only at ``run``.** The net is declared as the 2x2 door's is,
    and the writer does not judge it: each piston's reach is named not
    judged, since the other piston of the machine's may travel as the
    circuit settles. So nothing here asserts that the net is reached; the
    game's run is the one answer, and ``proof="static"`` refuses the door,
    naming the net not judged.

    **What it is honest about.** It is **open at rest and the lever hides
    it**, as the 2x2 door is open at rest: a piston is written retracted,
    and no piston pushes a block out of a cell without leaving its arm
    there, so a door shut at rest waits for an extended rest pose. It is
    **recessed one block**, not flush: shut, the opening shows the leaves
    one block in, a niche in the face. **One lever, on the room side, in
    sight**: a concealed switch and a book key -- a lectern's book, which
    no contents value writes and no bench step turns -- are not built, and
    nobody behind the face can work it. Another face, leaf or casing is
    ``static`` and refused at the default proof. And the face seals its own
    opening and nothing round it: on open ground a walk goes round the
    face, and the wall it stands in is the builder's, which is why
    :meth:`passage` walks the opening's one column alone. A leaf a walker
    passes through shuts nothing, and :meth:`passage` says so of the shut
    pose. Nor does the role ``course`` ask that the sill be stood on: a
    casing nobody stands on -- a light block, a cobweb, powder snow -- is
    taken, and :meth:`passage` says so of the open walk.

    **The twin** (:meth:`twin`) is the same twenty-three parts with
    ``low``'s piston not sticky, and the same two strokes, both declared to
    return. It shuts as the door does and, opened, leaves its lower leaf
    behind the opening (``PistonBaseBlock.triggerEvent``: only a sticky
    piston pulls; javap 26.3), so ``toggle`` fails in every turn, and the
    writer's motion check refuses it: ``low`` does not come back as
    declared.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read, in the order ``face``,
    ``leaf``, ``casing``: for each, ``FROM_PALETTE``, ``None``, a Mix, a
    Material or anything that is no block (a ``TypeError``); text that does
    not parse (the parser's ``ValueError``); a block, property or value the
    game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a face that cannot play the role ``course``
    (:func:`.casing.unfit`) or that is no conductor -- glass is refused for
    that -- a leaf that cannot play the role ``leaf`` (obsidian, a sticky
    block, a block entity, a block that falls, among the role's rows), and
    a casing that cannot play the role ``course``. Any of them that is no
    plain block (:meth:`.parts.Part.block`) is refused too.

    Immutable and hashable: equal to another when its face, leaf and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The opening's two cells, local (across, up, out), designed facing
    #: south: low, then high.
    OPENING = ((0, 0, 0), (0, 1, 0))
    #: The two cells behind the opening the leaves are pushed into.
    SWEEP = ((0, 0, 1), (0, 1, 1))
    #: Each stroke's piston, by the stroke's name, in the order the strokes
    #: and the net's sinks are declared.
    PISTONS = MappingProxyType({"low": (-2, 0, 1), "high": (-2, 1, 1)})
    #: Each stroke's leaf, where it rests, by the stroke's name.
    HOMES = MappingProxyType({"low": (-1, 0, 1), "high": (-1, 1, 1)})
    #: The lever, on the room side of the face block in front of the upper
    #: piston.
    LEVER = (-2, 1, -1)
    #: The face block the lever hangs on, which powers the pistons.
    MOUNT = (-2, 1, 0)
    #: The floor block a player stands on to work the lever.
    STAND = (-2, -1, -2)
    #: The floor blocks :meth:`passage` walks from and to: two before the
    #: opening, in the room, and one behind the cells the walker passes
    #: through.
    NEAR = (0, -1, -2)
    FAR = (0, -1, 3)

    __slots__ = ("_face", "_leaf", "_casing", "_memo")

    def __init__(self, *, face, leaf, casing):
        set_ = object.__setattr__
        set_(self, "_face", _kept_face(face))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a HiddenDoor is immutable")

    def __delattr__(self, name):
        raise AttributeError("a HiddenDoor is immutable")

    # A value copies as itself, and pickles through its constructor, as the
    # piston door does.
    def __copy__(self) -> "HiddenDoor":
        return self

    def __deepcopy__(self, memo) -> "HiddenDoor":
        return self

    def __reduce__(self):
        return _rebuilt, (self._face, self._leaf, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def face(self) -> BlockState:
        """The block of the ten face cells: its canonical state less the
        properties a block update derives."""
        return self._face

    @property
    def leaf(self) -> BlockState:
        """The block of the two leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    @property
    def casing(self) -> BlockState:
        """The block of the eight sill cells: its canonical state less the
        properties a block update derives."""
        return self._casing

    def _key(self) -> tuple:
        return tuple((state.name, tuple(sorted(state.properties.items())))
                     for state in (self._face, self._leaf, self._casing))

    def __eq__(self, other) -> bool:
        if not isinstance(other, HiddenDoor):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HiddenDoor, self._key()))

    def __repr__(self) -> str:
        return (f"<HiddenDoor face={self._face} leaf={self._leaf} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, low_sticky: bool) -> Circuit:
        """The door of :class:`HiddenDoor`'s docstring, ``low``'s piston
        sticky or not."""
        parts = [Part.block((across, -1, out), self._casing,
                            casing=_SILL_ROLE)
                 for across in range(-2, 2) for out in (0, 1)]
        parts += [Part.block((across, up, 0), self._face, casing=_FACE_ROLE)
                  for across in range(-2, 2) for up in range(0, 3)
                  if (across, up, 0) not in self.OPENING]
        for stroke, piston in self.PISTONS.items():
            parts.append(Part.piston(piston, pushing="east",
                                     sticky=low_sticky or stroke != "low"))
            parts.append(Part.block(self.HOMES[stroke], self._leaf,
                                    casing=_LEAF_ROLE))
        parts.append(Part.lever(self.LEVER, on="south"))
        volume = dict.fromkeys(self.SWEEP, "sweep")
        for _, up, _ in self.OPENING:
            for out in (-1, 0, 2):
                volume[(0, up, out)] = "access"
        return Circuit(
            parts, name=name,
            ports=[Port("switch", self.LEVER, "north", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,), tuple(self.PISTONS.values()))],
            volume=volume,
            strokes=[Stroke(stroke, piston, (self.HOMES[stroke],))
                     for stroke, piston in self.PISTONS.items()])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The hidden door, unplaced, named ``"hidden door"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"hidden door, a piston
        not sticky"``: the same parts and strokes with ``low``'s piston not
        sticky, which pushes its leaf behind the opening and leaves it
        there. It differs from :meth:`circuit` in that piston's block
        alone."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit -- the 2x2 door's ``toggle`` step for step over
        two strokes:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the door is written at rest, open;
        2. the lever is pulled, and a tick on ``Snapshot("mid")`` records
           the box, the upper sweep cell, ``(0, 1, 1)``, a moving piston --
           which the next step holds, so the game is asked that it moves;
        3. the box goes still within 20 ticks of the pull, the ticks it
           took measured as ``closed`` (3 by the bytecode's arithmetic):
           each sweep cell holds the leaf block, each piston is extended,
           and ``Snapshot("shut")`` records the door shut, a pose;
        4. the lever is pushed back, and the box goes still within 20
           ticks, measured as ``opened`` (3 by the same arithmetic): each
           sweep cell is air, each leaf is home, every state of the box
           stands as it did at rest, and ``Snapshot("back")`` records it,
           a pose.

        Each window counts from the stimulus before it, and no step needs
        a player, the sky or a dimension. Built for the leaf's id, which
        its steps name."""
        return (_toggle(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame. No cross
        case: a door of other blocks is ``static``."""
        scenarios = self.scenarios()
        return (("hidden_door", self.circuit(), scenarios, "pass"),
                ("hidden_door_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the sill's cell under the
        opening's low cell at ``(x, y, z)`` itself -- the floor course is
        ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the opening's low cell:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, its volume
        as air -- so it reads the same before the machine is written and
        after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, in the box of the opening's one
        column alone -- ``across`` 0, ``out`` -2 to 3, ``up`` -1 to
        ``HEAD_ROOM`` -- since the rule answers for its opening: on open
        ground a walk goes round the face, and the wall it stands in is the
        builder's.

        1. at rest, with no jump, :attr:`FAR` must be reached and the walk
           come back, else ``"with the door open nobody walks through from
           <near> to <far> and back"``;
        2. with both strokes out (``placed.world_pose("low", "high")`` laid
           too), with a jump allowed, :attr:`FAR` must not be reached, else
           ``"with the door shut a walk passes from <near> to <far>"``.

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
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((0, up, out))
                   for up in (-1, HEAD_ROOM) for out in (-2, 3)]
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
        # The shut pose changes the sweep and the homes alone, at ``out``
        # 1, and stand_top over NEAR reads ``out`` -2, so where the open
        # walk could start the shut one can. A jump allowed is the stricter
        # claim, that not even a jump passes: the face over the opening
        # leaves no room to rise onto a leaf.
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


def _kept_face(face) -> BlockState:
    """``face`` as the door keeps it: refused as a Mix or a Material, then
    held to the role ``course`` (:func:`.casing.keep`), then to the door's
    own row, that it conducts, since the lever's block is a face cell."""
    _one_block(face, "face", _RULE)
    kept = keep(face, _FACE_ROLE, rule=_RULE,
                stands="its lever hangs on", probe=HiddenDoor.MOUNT,
                argument="face")
    written = _written(face)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses face={written}: "
                       f"{_FACE_NOT_A_CONDUCTOR}")
    return kept


def _kept_leaf(leaf) -> BlockState:
    """``leaf`` as the door keeps it: refused as a Mix or a Material, then
    held to the role ``leaf`` (:func:`.casing.keep`). Nobody walks on a
    leaf, so it has no row of the door's own."""
    _one_block(leaf, "leaf", _RULE)
    return keep(leaf, _LEAF_ROLE, rule=_RULE,
                stands="its pistons push behind the opening",
                probe=HiddenDoor.HOMES["low"], argument="leaf")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``course`` (:func:`.casing.keep`)."""
    _one_block(casing, "casing", _RULE)
    return keep(casing, _SILL_ROLE, rule=_RULE,
                stands="its face, its pistons and its leaves stand on",
                probe=(-2, -1, 0))


@lru_cache(maxsize=None)
def _toggle(leaf: str) -> Scenario:
    """HiddenDoor's one scenario (:meth:`HiddenDoor.scenarios`) for leaves
    of the block ``leaf``, built once a block."""
    door = HiddenDoor
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(door.LEVER),
        Wait(1),
        Snapshot("mid"),
        Expect((0, 1, 1), block="minecraft:moving_piston"),
        Still(timeout=20, name="closed"),
        *(Expect(cell, block=leaf) for cell in door.SWEEP),
        *(Expect(piston, {"extended": "true"})
          for piston in door.PISTONS.values()),
        Snapshot("shut"),
        Use(door.LEVER),
        Still(timeout=20, name="opened"),
        *(Expect(cell, block="minecraft:air") for cell in door.SWEEP),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def _rebuilt(face, leaf, casing) -> HiddenDoor:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return HiddenDoor(face=face, leaf=leaf, casing=casing)
