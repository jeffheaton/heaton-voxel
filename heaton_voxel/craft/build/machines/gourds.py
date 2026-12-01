"""The gourd farm: stems that fruit on their own, an observer on each stem
and a piston that cuts the fruit, hoppers that carry what it drops to a
chest -- the catalog's "melon, pumpkin".

One rule, :class:`GourdFarm`, a value as every machine rule is: named by
its count, its gourd and the materials it asks for, it gives the
:class:`~.circuit.Circuit` it lays, the twin built to fail beside it, and
the scenario the game's test server is asked, so the probe
(``tools/probe_machines.py --rule GourdFarm``) and the writer
(``Builder.machine``) read one description. It is tiled
(:class:`~.circuit.Tiles`): a row of units three blocks apart between a
head and a tail, so a row longer than the game ran is written at
``tiled``.

**Where the design came from.** Watching the stem rather than the fruit
is the standard arrangement any player calls a pumpkin or melon farm: the
game's own ``StemBlock``, ``AttachedStemBlock``, ``ObserverBlock`` and
``PistonBaseBlock`` (Minecraft Wiki, "Tutorials/Pumpkin and melon
farming"). Nothing was downloaded or copied: the layout was grown from the
parts' code by development runs of the game (``core-set/group3`` of the
machine program, 2026-12-01). Ours: the push toward the stem, the hopper
under the farmland, the wiring that stops at the next unit, the lamp and
the one shell of glass the sky reaches the stem through. Whether a
re-derived standard arrangement meets the program's rule against copied
grids is the owner's to say.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from ...geometry import OPPOSITE, Frame, heading_of
from .casing import keep
from .circuit import HAND, Circuit, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (Expect, Grow, Holds, Lying, Scenario, Snapshot,
                       Unchanged, Wait, Wake)

__all__ = ["GourdFarm"]

#: The rule's name, as its refusals say it.
_RULE = "GourdFarm"

#: The casing roles (``casing.ROLES``): the cells the observer's pulse and
#: the dust's power pass through are ``line``; every other casing cell
#: only has to stand, ``course``.
_LINE_ROLE = "line"
_COURSE_ROLE = "course"

#: The farm's own rows for its casing and its wall, beyond the roles.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the observer's pulse must pass through the "
    "block over it to the dust, and the dust's power through the block "
    "over the piston")
_WALL_CONDUCTS = (
    "it conducts, and the wall over the chest must not: the game opens no "
    "chest under a block that conducts")
_WALL_DARK = (
    "it stops light, and the sky reaches each stem through the wall beside "
    "its fruit: a stem fruits only at raw brightness 9 or more")
_WALL_OPEN = (
    "its collision shape is not a whole block, and what a fruit drops is "
    "held to the stem's side by the wall beside the fruit: an item caught "
    "in a block leaves by the nearest side that is no whole block")
_CASING_OPEN = (
    "its collision shape is not a whole block, and what a fruit drops is "
    "held to the stem's side by the casing over the fruit as much as by the "
    "wall beside it: an item caught in a block leaves by the nearest side "
    "that is no whole block")

#: The two gourds it grows, each with its fruit's, its stem's and its
#: attached stem's block ids.
_IDS = {
    "pumpkin": ("minecraft:pumpkin", "minecraft:pumpkin_stem",
                "minecraft:attached_pumpkin_stem"),
    "melon": ("minecraft:melon", "minecraft:melon_stem",
              "minecraft:attached_melon_stem"),
}
_GOURDS = tuple(_IDS)


class GourdFarm:
    """A row of ``count`` stems, each on moist farmland with one side open
    to a fruit, an observer on each stem and a piston beyond each fruit,
    over a line of hoppers into a chest: the catalog's "melon, pumpkin".

    ``count`` is how many units, a whole number of 1 or more: the game ran
    1, 2 and 3 (:attr:`UNITS`), and a longer row is ``tiled``. ``gourd`` is
    ``"pumpkin"`` or ``"melon"``. ``casing`` names the block of every
    casing cell and ``wall`` the block of the glass cells -- the two beside
    each fruit and the one over the chest -- each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    the casing always named, since a machine has no material default, and
    the wall ``minecraft:glass`` unless named; each kept as its canonical
    state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both. The
    farmland (:attr:`FARMLAND`), the mud (:attr:`MUD`) and the lamp
    (:attr:`LAMP`, glowstone) are the mechanism's, not materials.

    **The mechanism.** A stem at ``age`` 7 on moist farmland has one open
    side, east, whose floor is mud, which is in the fruit tag
    (``supports_pumpkin_stem_fruit``, ``supports_melon_stem_fruit``); the
    other three sides are the lamp, casing over the water and the head or
    the unit before. On a random tick it sets the fruit there and becomes
    the attached stem facing it (``StemBlock.randomTick``). The observer
    over the stem sees that change, and its pulse goes up into the block
    ``C`` over it, along two dust, down into the block over the piston east
    of the fruit, which pushes west through the fruit. The fruit breaks; the
    arm squeezes what it dropped toward the stem's cell, the only side of
    the fruit cell that is no whole block, and it lies on the mud or the
    farmland, each with a hopper under it (a hopper picks up items over a
    block whose collision is not whole: mud is 14/16 high, farmland 15/16).
    The hoppers are one line east into the chest. The stem, its fruit gone,
    becomes the stem at ``age`` 7 again at its next update from that side
    (``AttachedStemBlock.updateShape``), and grows again.

    **Why the observer watches the stem.** The arm passes through the fruit
    cell, and an observer watching it would see the arm come and go and
    fire without end (``ObserverBlock.updateShape``; read, not run). The
    stem's cell changes twice a fruit and never for the arm.

    **Why the fruit grows over mud.** Farmland under a solid block that the
    ``maintains_farmland`` tag does not name turns to dirt a tick later
    (``FarmlandBlock.updateShape``), and a pumpkin or a melon is no such
    block. Mud is in the fruit tag and is not farmland.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: the farm stands on the
    ground as it is and writes nothing at ``up=-1``. Unit ``k`` stands at
    across ``x = 3k``:

    ==============================================  ========================
    cells                                           part
    ==============================================  ========================
    ``(x..x+2, 0, 0)``                              hoppers into east
    ``(x, 1, 0)``; ``(x+1, 1, 0)``; ``(x+2, 1, 0)``  farmland, ``moisture``
                                                    7; mud; casing
    ``(x, 1, 1)``                                   still water
                                                    (``Part.water``)
    ``(x, 0, 1)``, ``(x, 1, 2)``, ``(x+1, 1, 1)``,  casing round the water
    ``(x+2, 1, 1)``
    ``(x, 1, -1)``, ``(x+1, 1, -1)``                casing
    ``(x, 2, 0)``                                   the stem, ``age`` 7
    ``(x+2, 2, 0)``                                 a piston pushing west
    ``(x, 2, -1)``; ``(x, 2, 1)``                   the lamp; casing over
                                                    the water
    ``(x+1, 2, -1)``, ``(x+1, 2, 1)``               wall, open to the sky
    ``(x+2, 2, -1)``, ``(x+2, 2, 1)``               casing beside the piston
    ``(x, 3, 0)``                                   an observer watching
                                                    down
    ``(x+1, 3, 0)``, ``(x+2, 3, 0)``; ``(x, 4, 0)``  casing ``line``; ``C``,
                                                    casing ``line``
    ``(x+1, 4, 0)``, ``(x+2, 4, 0)``                dust
    head: ``(-1, 2, 0)``, ``(-1, 1, 0)``,           casing
    ``(-1, 1, 1)``
    tail: ``(3n, 0, 0)``; ``(3n, 1, 0)``;           a chest, its front
    ``(3n, 2, 0)``                                  south; wall; casing
    ==============================================  ========================

    ``27 n + 6`` cells, across ``-1..3n``, up ``0..4``, out ``-1..2``.
    **One shell**: nothing stands at ``(x..x+1, 2, +-2)`` or ``(x..x+2, 3,
    +-1)``, so the two wall cells beside each fruit have nothing over them.
    Its volume keeps the fruit cell ``(x+1, 2, 0)`` for ``sweep`` (the
    arm's) and ``(3n, 0..1, 1)`` for ``access`` (the chest's front). Its
    growth (``grows``) lets the fruit stand in the fruit cell and the
    attached stem in the stem's cell. One port, ``out``, the chest, worked
    by hand from the floor block ``(3n, -1, 1)``. No net: the observer's
    pulse is not judged by the static model, so the farm is written at
    ``run``, ``equivalent`` or ``tiled`` alone. No strokes: a 2-tick pulse
    leaves no still pose with an arm out, so the motion check names each
    piston not judged. Its tiles step ``(3, 0, 0)``, the unit copy 0's 27
    cells and its fruit cell, the tail the chest, the two blocks over it and
    the chest's ``access``; the head the three casing cells at across -1.
    Every casing cell over the water, beside the water and under the dust
    is marked; the line cells ``line``, the rest ``course``.

    **The wiring stops at the next unit.** ``C`` is strongly powered by the
    observer under it; it powers the dust east of it, and the dust powers
    the block over the piston. The second dust points into the next unit's
    ``C``, which takes weak power and passes none on. Going the other way,
    a unit's ``C`` powers the dust west of it, the unit before's: so a fruit
    fires its own piston and its west neighbor's, and no further. Counts 2
    and 3 hold every such pair.

    **Light.** A stem reads raw brightness 9 or more to grow
    (``getRawBrightness(pos, 0)``, so the sky counts at night). The sky
    reaches it through the two wall cells beside its fruit, which are open
    above, at any hour; the lamp beside the stem gives it 14 and the fruit
    cell 13 under a roof, and keeps the farm free of spawns -- mud is a
    spawn floor. The vendored runs stood under open sky, so they do not
    tell a farm with the lamp from one without; two development runs of a
    farm shut off from the sky fruited in every copy with the lamp and in
    none with stone for it.

    **Why the growth stops.** The scenario ticks each unit's stem and
    farmland at random until the stem has fruited, then cuts it. Ticked
    without a stop, a stem fruits again within ticks over what the last
    fruit dropped; that item is then inside a whole block with no side to
    leave by, and rises out of the farm (1 to 5 of 32 copies in a
    development run). In play a stem fruits about once in half an hour at
    the game's ``random_tick_speed`` of 3, and the hoppers are done in a
    second.

    **What it is honest about.** It is :meth:`describe`'s, in full: nothing
    is planted by hand; a melon farm's verdict does not count slices; one
    fruit side a stem and three blocks a unit; a row longer than three is
    ``tiled``; a broken stem is replanted by hand, and farmland a body
    lands on is dirt; a fruit that grows over an item not yet collected
    loses it; a later earthwork takes the mud and the fruit.

    **The twin** (:meth:`twin`) is the same parts with every observer
    watching up, away from its stem: no fruit is ever cut. It declares no
    tiles, since a twin is a rule's fault and not a tiling of another unit.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``) or below 1 (an ``NBTError``); a ``gourd`` that
    is no string (a ``TypeError``) or neither ``"pumpkin"`` nor
    ``"melon"`` (an ``NBTError``). For ``casing``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line`` or
    ``course`` (:func:`.casing.unfit`), that is no plain block, that is
    no conductor or whose collision is not a whole block. For ``wall`` the
    same, but for the role ``course`` alone, and its own rows: a wall that
    conducts, that stops light or whose collision is not a whole block. Stone, smooth stone, stone bricks and
    planks carry the casing; glass and the stained glasses the wall.

    Immutable and hashable: equal to another when their counts, gourds,
    casings and walls are. A copy is the value itself, and a pickle
    rebuilds it through its constructor.
    """

    #: The counts the game ran, and the catalog samples.
    UNITS = (1, 2, 3)
    #: The gourds it grows.
    GOURDS = _GOURDS
    #: The step from one unit to the next.
    STEP = (3, 0, 0)
    #: The mechanism's own blocks: the stem's soil, the fruit's floor and
    #: the lamp beside each stem.
    FARMLAND = "minecraft:farmland[moisture=7]"
    MUD = "minecraft:mud"
    LAMP = "minecraft:glowstone"
    #: The wall unless another is named.
    GLASS = "minecraft:glass"
    #: Random ticks a unit's stem and farmland are given at most, a round:
    #: a stem that has not fruited by then is 3 in ten thousand million
    #: (1 in 28 a tick, with one side open).
    GROW_TICKS = 600
    #: Ticks after its growth began within which a unit's stem must be the
    #: stem at ``age`` 7 again: cut.
    CUT_WITHIN = 640
    #: Rounds of the scenario.
    ROUNDS = 2

    __slots__ = ("_count", "_gourd", "_casing", "_wall", "_memo")

    def __init__(self, count, *, gourd, casing, wall=GLASS):
        set_ = object.__setattr__
        set_(self, "_count", _kept_count(count))
        set_(self, "_gourd", _kept_gourd(gourd))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_wall", _kept_wall(wall))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a GourdFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("a GourdFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "GourdFarm":
        return self

    def __deepcopy__(self, memo) -> "GourdFarm":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._gourd, self._casing, self._wall)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many units."""
        return self._count

    @property
    def gourd(self) -> str:
        """``"pumpkin"`` or ``"melon"``."""
        return self._gourd

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def wall(self) -> BlockState:
        """The wall block, likewise."""
        return self._wall

    @property
    def fruit(self) -> str:
        """The fruit's block id, which is also the item a pumpkin drops."""
        return _IDS[self._gourd][0]

    @property
    def stem(self) -> str:
        """The stem's block id."""
        return _IDS[self._gourd][1]

    @property
    def attached(self) -> str:
        """The attached stem's block id: the stem with a fruit beside it."""
        return _IDS[self._gourd][2]

    @property
    def stems(self) -> tuple:
        """Each unit's stem, in unit order."""
        return tuple((3 * k, 2, 0) for k in range(self._count))

    @property
    def fruits(self) -> tuple:
        """Each unit's fruit cell, in unit order."""
        return tuple((3 * k + 1, 2, 0) for k in range(self._count))

    @property
    def soils(self) -> tuple:
        """Each unit's farmland, under its stem, in unit order."""
        return tuple((3 * k, 1, 0) for k in range(self._count))

    @property
    def floors(self) -> tuple:
        """Each unit's mud, under its fruit cell, in unit order."""
        return tuple((3 * k + 1, 1, 0) for k in range(self._count))

    @property
    def waters(self) -> tuple:
        """Each unit's water source, in unit order."""
        return tuple((3 * k, 1, 1) for k in range(self._count))

    @property
    def lamps(self) -> tuple:
        """Each unit's lamp, beside its stem, in unit order."""
        return tuple((3 * k, 2, -1) for k in range(self._count))

    @property
    def pistons(self) -> tuple:
        """Each unit's piston, in unit order."""
        return tuple((3 * k + 2, 2, 0) for k in range(self._count))

    @property
    def observers(self) -> tuple:
        """Each unit's observer, over its stem, in unit order."""
        return tuple((3 * k, 3, 0) for k in range(self._count))

    @property
    def hoppers(self) -> tuple:
        """Every hopper, west to east in the unturned cells."""
        return tuple((across, 0, 0) for across in range(3 * self._count))

    @property
    def chest(self) -> tuple:
        """The chest at the row's east end, in the unturned cells."""
        return (3 * self._count, 0, 0)

    def _key(self) -> tuple:
        return (self._count, self._gourd) + tuple(
            (block.name, tuple(sorted(block.properties.items())))
            for block in (self._casing, self._wall))

    def __eq__(self, other) -> bool:
        if not isinstance(other, GourdFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((GourdFarm, self._key()))

    def __repr__(self) -> str:
        return (f"<GourdFarm count={self._count} gourd={self._gourd!r} "
                f"casing={self._casing} wall={self._wall}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, watching: str, tiled: bool) -> Circuit:
        """The row of :class:`GourdFarm`'s docstring, every observer
        watching ``watching``, its tiles declared where ``tiled``."""
        n, casing, wall = self._count, self._casing, self._wall

        def block(cell, role=_COURSE_ROLE):
            return Part.block(cell, casing, casing=role)

        parts, volume, grows, unit = [], {}, {}, []
        for k in range(n):
            x = 3 * k
            made = [Part.hopper((x + dx, 0, 0), into="east")
                    for dx in range(3)]
            made += [
                Part.block((x, 1, 0), self.FARMLAND),
                Part.block((x + 1, 1, 0), self.MUD),
                block((x + 2, 1, 0)),
                Part.water((x, 1, 1)),
                block((x, 0, 1)), block((x, 1, 2)), block((x + 1, 1, 1)),
                block((x + 2, 1, 1)),
                block((x, 1, -1)), block((x + 1, 1, -1)),
                Part.block((x, 2, 0), f"{self.stem}[age=7]"),
                Part.piston((x + 2, 2, 0), pushing="west"),
                Part.block((x, 2, -1), self.LAMP), block((x, 2, 1)),
                Part.block((x + 1, 2, -1), wall),
                Part.block((x + 1, 2, 1), wall),
                block((x + 2, 2, -1)), block((x + 2, 2, 1)),
                Part.observer((x, 3, 0), watching=watching),
                block((x + 1, 3, 0), _LINE_ROLE),
                block((x + 2, 3, 0), _LINE_ROLE),
                block((x, 4, 0), _LINE_ROLE),
                Part.dust((x + 1, 4, 0)), Part.dust((x + 2, 4, 0)),
            ]
            parts += made
            volume[(x + 1, 2, 0)] = "sweep"
            grows[(x + 1, 2, 0)] = (self.fruit,)
            grows[(x, 2, 0)] = (self.attached,)
            if k == 0:
                unit = [cell for part in made for cell in part.cells]
                unit.append((x + 1, 2, 0))
        parts += [block((-1, 2, 0)), block((-1, 1, 0)), block((-1, 1, 1))]
        end = 3 * n
        parts += [Part.chest((end, 0, 0), front="south"),
                  Part.block((end, 1, 0), wall), block((end, 2, 0))]
        volume[(end, 0, 1)] = "access"
        volume[(end, 1, 1)] = "access"
        tiles = None
        if tiled:
            tiles = Tiles(n, self.STEP, tuple(unit),
                          ((end, 0, 0), (end, 1, 0), (end, 2, 0),
                           (end, 0, 1), (end, 1, 1)))
        return Circuit(
            parts, name=name,
            ports=[Port("out", (end, 0, 0), "south", HAND,
                        stand=(end, -1, 1))],
            volume=volume, grows=grows, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"pumpkin farm"`` or ``"melon
        farm"``, its tiles declared: what a session places and what the
        game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            f"{self._gourd} farm", "down", True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"<gourd> farm,
        observer turned up"``: the same parts with every observer watching
        up, away from its stem, so no fruit is ever cut. It differs from
        :meth:`circuit` in the observers' cells alone, keeps its growth and
        declares no tiles."""
        return self._memoized("twin", lambda: self._made(
            f"{self._gourd} farm, observer turned up", "up", False))

    def measures(self) -> dict:
        """What :meth:`scenarios` measures by arithmetic: nothing. When a
        stem fruits is the level's random, and every named step of
        ``harvest`` -- ``fruited<k>_<r>``, ``cut<k>_<r>`` and, for a
        pumpkin, ``collected_<r>`` -- is read from the growth that began
        it, so each is a spread over the copies, never one tick: ``{}``."""
        return {}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(harvest,)``, in the cells of
        the unturned circuit -- the probe maps them through each frame as
        it turns the circuit:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``:
           the farm is written at rest;
        2. two rounds, ``r`` 0 and 1; in each, for each unit ``k`` in turn,
           a ``Grow`` of its farmland and its stem for at most
           :attr:`GROW_TICKS` (600) ticks, until the stem's cell holds the
           attached stem; an ``Expect`` of the attached stem within 600
           (``fruited<k>_<r>``); and an ``Expect`` of the stem at ``age`` 7
           within :attr:`CUT_WITHIN` (640) of the growth (``cut<k>_<r>``):
           the fruit was cut. Then, for a pumpkin, the chest holding ``n (r
           + 1)`` pumpkins within ``700 + 24 n`` (``collected_<r>``); for a
           melon, ``Wait(136 + 24 n)``, long enough for seven slices a
           fruit to reach the chest, and no count, since a melon drops 3 to
           7 slices and no step can read a count on its way up in copies
           that fruit at their own ticks. After each round every fruit cell
           is air and every farmland is farmland at ``moisture`` 7;
        3. ``Wait(40)``; every hopper empty; nothing loose in the farm's box
           grown by one (``none_loose``); and, for a pumpkin, the chest
           holding ``2 n`` items in all.

        No step needs a player, the sky or a dimension: the growth is
        random ticks the bench gives (``Grow``), and a case whose scenario
        holds one is judged on its assertions alone."""
        return (_harvest(self._count, self._gourd),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``gourd_farm_<gourd>_<n>``, the farm, which must pass in every
        frame; and, for a pumpkin farm of one unit only,
        ``gourd_farm_pumpkin_1_twin``, its twin, which must fail -- the
        twin is a unit's, the observer turned away, and one pumpkin unit of
        it says what it says. No cross-run: no casing class opens for the
        farm. The twin's stem fruits when the level's random lets it, so
        nearly every copy fails in a trace of its own. Its record keeps the
        traces its listed failures were met in, not all of them
        (``tools/probe_machines.py``, ``recorded_groups``)."""
        n, gourd = self._count, self._gourd
        scenarios = self.scenarios()
        found = ((f"gourd_farm_{gourd}_{n}", self.circuit(), scenarios,
                  "pass"),)
        if n == 1 and gourd == "pumpkin":
            found += ((f"gourd_farm_{gourd}_{n}_twin", self.twin(),
                       scenarios, "fail"),)
        return found

    def describe(self, frame=None) -> str:
        """What the farm does by itself, what is left to a hand and what it
        is honest about, in words: the lines a session's ``use()`` and the
        catalog's entry say. ``frame`` is the
        :class:`~heaton_voxel.craft.geometry.Frame` it is placed by: given,
        the words name the compass side of the row the chest stands at and
        the side of a unit its neighbor stands at; None, they name both by
        the way the hoppers run, with no compass word, since that depends on
        the frame."""
        fruit = self._gourd
        if frame is None:
            end = "the chest at the end of the row the hoppers run to"
            neighbor = "the piston of the unit before it in the row"
        else:
            ahead = _row_side(frame)
            end = f"the chest at the {ahead} end of the row"
            neighbor = f"its {OPPOSITE[ahead]} neighbor's"
        if fruit == "pumpkin":
            verdict = (
                "What its verdict shows: each stem fruited and was cut, "
                "the chest held exactly one pumpkin a fruit, every hopper "
                "was empty at the end and no item lay within one cell of "
                "the farm.")
        else:
            verdict = (
                "What its verdict shows: each fruit grew and was cut; no "
                "item lay within one cell of the farm at the end; every "
                "hopper was empty. So what a fruit dropped is in the chest "
                "or left the farm by more than a cell, and in no pumpkin "
                "copy, where the count is exact, did one leave at all. The "
                "count itself is not asked: a melon drops 3 to 7 slices, "
                "and no step can read a count on its way up in copies that "
                "fruit at their own ticks.")
        return " ".join((
            f"A {fruit} farm of {self._count} "
            f"{'unit' if self._count == 1 else 'units'}: each stem fruits "
            f"on its own, the observer over it fires its piston, and what "
            f"the fruit drops is carried by hoppers into {end}.",
            "Nothing is planted by hand: the writer lays every stem grown, "
            "at age 7, on moist farmland, its water boxed in beside it. "
            "Take the harvest from the chest.",
            verdict,
            "A broken stem is gone until somebody replants it by hand, on "
            "the farmland, and grows it again; farmland a player or a mob "
            "lands on is trampled to dirt, which no stem stands on -- the "
            "stem's cell is boxed in, so only breaking in does it.",
            "A fruit that grows over an item not yet collected leaves that "
            "item inside a whole block with no side to leave by, and it "
            "rises out of the farm and is lost: in play a stem fruits about "
            "once in half an hour and the hoppers clear the floor in a "
            "second, but at a very high random_tick_speed it can happen.",
            "One fruit side a stem, three blocks a unit; the catalog "
            "samples 1, 2 and 3 units, and a longer row is tiled. A fruit "
            f"fires its own piston and {neighbor}, which cuts that "
            "unit's fruit if it has one.",
            "A later earthwork takes some of it without overwrite=: the "
            "mud is natural ground and a grown fruit vegetation, so a "
            "grade or a clear_vegetation over the farm takes them, and "
            "the casing too wherever it is natural ground; the water goes "
            "to a writer told what to do with water."
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _row_side(frame) -> str:
    """The compass word for the way the row runs from unit 0 to its chest,
    the way its hoppers carry, the farm placed by ``frame``: only its
    facing and hand are read."""
    turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
    dx, _, dz = turned.cell(*GourdFarm.STEP)
    return heading_of(dx, dz)


def _kept_count(count) -> int:
    """``count`` as the farm keeps it, or the refusal saying why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, not "
                        f"{count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lays one unit or more, not {count}")
    return count


def _kept_gourd(gourd) -> str:
    """``gourd`` as the farm keeps it, or the refusal saying why not."""
    if not isinstance(gourd, str):
        raise TypeError(f"{_RULE}'s gourd is 'pumpkin' or 'melon', not "
                        f"{gourd!r}")
    if gourd not in _GOURDS:
        raise NBTError(f"{_RULE} grows 'pumpkin' or 'melon', not {gourd!r}")
    return gourd


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material,
    then held to the roles ``line`` and ``course`` (:func:`.casing.keep`),
    then to the farm's own rows: that it conducts and is a whole block."""
    _one_block(casing, "casing", _RULE)
    stands = "its dust stands on and its water is boxed in by"
    kept = keep(casing, _LINE_ROLE, rule=_RULE, stands=stands,
                probe=(0, 4, 0))
    keep(casing, _COURSE_ROLE, rule=_RULE, stands=stands, probe=(0, 1, 2))
    written = _written(casing)
    found = facts(written.name, written.properties)
    for fails, why in ((not found.conductor, _NOT_A_CONDUCTOR),
                       (found.collision != FULL_FACES, _CASING_OPEN)):
        if fails:
            raise NBTError(f"{_RULE} refuses casing={written}: {why}")
    return kept


def _kept_wall(wall) -> BlockState:
    """``wall`` as the farm keeps it: refused as a Mix or a Material, then
    held to the role ``course`` (:func:`.casing.keep`), then to the farm's
    own rows: that it does not conduct, lets the sky through and is a
    whole block."""
    if wall is None:
        raise TypeError(f"{_RULE}'s wall is None, which names no block: "
                        f"name the block that stands beside each fruit and "
                        f"over the chest, as wall='minecraft:glass'")
    _one_block(wall, "wall", _RULE)
    kept = keep(wall, _COURSE_ROLE, rule=_RULE,
                stands="that stands beside each fruit and over the chest",
                probe=(1, 2, -1), argument="wall")
    written = _written(wall)
    found = facts(written.name, written.properties)
    for fails, why in ((found.conductor, _WALL_CONDUCTS),
                       (found.dampening != 0, _WALL_DARK),
                       (found.collision != FULL_FACES, _WALL_OPEN)):
        if fails:
            raise NBTError(f"{_RULE} refuses wall={written}: {why}")
    return kept


@lru_cache(maxsize=None)
def _harvest(n: int, gourd: str) -> Scenario:
    """GourdFarm's one scenario (:meth:`GourdFarm.scenarios`), built once
    a count and a gourd."""
    fruit, stem, attached = _IDS[gourd]
    chest = (3 * n, 0, 0)
    within = GourdFarm.CUT_WITHIN + 24 * n + 60
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    for r in range(GourdFarm.ROUNDS):
        for k in range(n):
            x = 3 * k
            steps += [
                Grow((x, 1, 0), (x, 2, 0), GourdFarm.GROW_TICKS,
                     until=((x, 2, 0), attached)),
                Expect((x, 2, 0), block=attached,
                       within=GourdFarm.GROW_TICKS, name=f"fruited{k}_{r}"),
                Expect((x, 2, 0), {"age": "7"}, block=stem,
                       within=GourdFarm.CUT_WITHIN, name=f"cut{k}_{r}"),
            ]
        if gourd == "pumpkin":
            steps.append(Holds(chest, fruit, n * (r + 1), within=within,
                               name=f"collected_{r}"))
        else:
            # Seven slices a fruit, a hopper hand-off every 8 ticks, and 80
            # ticks more.
            steps.append(Wait(24 * n + 7 * 8 + 80))
        for k in range(n):
            steps += [Expect((3 * k + 1, 2, 0), block="minecraft:air"),
                      Expect((3 * k, 1, 0), {"moisture": "7"},
                             block="minecraft:farmland")]
    steps.append(Wait(40))
    steps += [Holds((across, 0, 0), None, 0) for across in range(3 * n)]
    steps.append(Lying((-2, -1, -2), (3 * n + 1, 5, 3), None, 0,
                       name="none_loose"))
    if gourd == "pumpkin":
        steps.append(Holds(chest, None, n * GourdFarm.ROUNDS))
    return Scenario("harvest", tuple(steps))


def _rebuilt(count, gourd, casing, wall) -> GourdFarm:
    """A gourd farm rebuilt through its constructor, which is how one
    unpickles."""
    return GourdFarm(count, gourd=gourd, casing=casing, wall=wall)
