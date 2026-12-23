"""Pens: a cell the owner's animals are kept in, which a game rule culls.

Each rule here is a value, as every machine rule is: it gives the
:class:`~.circuit.Circuit` it lays, the twin built to fail beside it, and
the scenarios the game's test server is asked, so the probe
(``tools/probe_machines.py --rule CrammingPen``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`CrammingPen`, of the family ``pens``, which answers the catalog's
request "cow and sheep farms" for its cows, breeding by hand (decided
2026-11-22); the sheep are ``ShearStation``'s (:mod:`.shears`).

**Where the design came from.** The entity-cramming cow crusher is a
standard mechanism (the Minecraft Wiki's "Tutorials/Cow farming" names it;
its cells are not taken from there). This layout is the later track's
group 14 design's (``later/group14/DESIGN.md`` 4.2), drawn from the game's
own ``LivingEntity.pushEntities``, ``Entity.push``,
``HopperBlockEntity.suckInItems`` and ``loot_table/entities/cow.json``
(javap and data, 26.4.1), and laid as its development run ``farm1`` laid
it on 2026-12-23 (``later/group14/proto/cases/farm.py``'s ``pen``). No
grid was consulted.

**What the game does with it** (the design's fact 8). Where more than
``max_entity_cramming - 1`` pushable entities meet a mob's box, the mob
takes 6.0 of cramming damage at a chance of one in four a tick; a dead
mob is not pushable, so of 25 cows exactly one dies and 24 stand on;
and ``Entity.push`` does nothing between two entities under 0.01 apart, so
cows with no goals set at one point never part. In ``farm1``, 24 cows
lived 200 ticks, the 25th left 24 within 11 or 12 ticks and 24 still 200
ticks on, with 1 to 3 beef and 0 to 2 leather in the chest, in 40 copies
of 40; with no hopper, no beef, in 5 of 5. The family's run then gave
the cull 11 to 13 ticks over its eight frames, a spread and no measure,
since the tick is chance; the scenario holds the window, 600.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ...contents import Occupant
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .scenario import (
    Holds,
    Plan,
    Present,
    Scenario,
    Snapshot,
    Spawn,
    Unchanged,
    Wait,
    Wake,
)
from .stock import BEEF, COW, LEATHER

__all__ = ["CrammingPen"]

#: The circuit's name, and its twin's.
_NAME = "cramming pen"
_TWIN_NAME = "cramming pen, its hopper turned away"

#: The one block of the mechanism that is no container.
_GLASS = "minecraft:glass"

#: The entity type of a dropped item, by its bare name, which the plan's
#: ``leaves`` takes as the game's (``iteminfo.check_entity``).
_ITEM_ENTITY = "item"

#: How many cows the scenario stands first: the game's default
#: ``max_entity_cramming``, under which none is hurt.
_HERD = 24

#: The scenario's waits and its window, game ticks (DESIGN.md 4.2).
_LIVE = 200
_CULL_WITHIN = 600
_AFTER = 200

#: What a cow drops (``loot_table/entities/cow.json``): 1 to 3 beef and 0
#: to 2 leather.
_BEEF = (1, 3)
_LEATHER = (0, 2)


@lru_cache(maxsize=None)
def _made(twin: bool) -> Circuit:
    """The layout of :class:`CrammingPen`'s docstring, its hopper sending
    west, away from the chest, where ``twin``."""
    c = CrammingPen
    parts = [Part.hopper(c.HOPPER, into="west" if twin else "east"),
             Part.chest(c.CHEST, front="south")]
    for up in (1, 2):
        for across, out in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            parts.append(Part.block((across, up, out), _GLASS))
    return Circuit(
        parts, name=_TWIN_NAME if twin else _NAME,
        ports=[Port("herd", c.HOPPER, "up", "entity_in"),
               Port("chest", c.CHEST, "south", HAND, stand=c.CHEST_STAND)],
        nets=[Net("drops", (c.HOPPER,), (c.CHEST,), kind="items")],
        volume=dict.fromkeys(c.CELL + (c.OVER,), "clear"),
        pens=dict.fromkeys((c.HOPPER,) + c.CELL, COW))


class CrammingPen:
    """A cell one wide and two high of glass, open above, over a hopper
    into a chest, where the owner keeps cows and the game culls the 25th:
    the catalog's "cow and sheep farms" for its cows, breeding by hand.
    It takes nothing: every block is the mechanism's.

    **The mechanism.** Cows let down into the cell from above stand on
    the hopper's rim. A cow is 0.9 wide and the cell one, so the boxes of
    every cow in it meet, wherever pushes move them; the scenario's cows,
    set with no goals at the cell's center, are never pushed at all
    (``Entity.push`` does nothing under 0.01 apart). While more than the
    world's ``max_entity_cramming`` less one other mobs meet a cow's box
    -- 24 others, at the game's default of 24 -- each such cow
    takes 6.0 of cramming damage at a chance of one in four a tick
    (``LivingEntity.pushEntities``); a cow has 10 health, so a cow hurt
    twice dies, and since a dead mob is no longer pushed, exactly one of
    25 dies. What it drops, 1 to 3 beef and 0 to 2 leather
    (``loot_table/entities/cow.json``), falls into the hopper, which sends
    it east into the chest. So the herd is kept at 24: breed two of them
    by hand, with wheat from above, and once the calf makes 25 the game
    culls one of the herd, whichever its dice hurt twice. The count is the world's rule, which the writer reads
    (``Builder.machine``'s check 4), never the rule's: the pen takes no
    parameter. Glass walls are no spawn floor, and no monster spawns on
    the hopper's rim.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``; nothing is written at ``up=-1``:

    ========================================  ==============================
    cells                                     part
    ========================================  ==============================
    ``(0, 0, 0)``                             a hopper into east
    ``(1, 0, 0)``                             the chest, its front south
    ``(-1, u, 0)``, ``(1, u, 0)``,            glass, the cell's walls,
    ``(0, u, -1)``, ``(0, u, 1)``, ``u`` 1,   ``(1, 1, 0)`` over the chest
    2
    ========================================  ==============================

    Ten blocks in thirteen cells, no redstone and no dust, so a verdict
    covers every site, ten copies a frame. Volume, all ``clear``: the
    cell, ``(0, 1, 0)`` and ``(0, 2, 0)``, and the cell over it, ``(0, 3,
    0)``, so the pen stays open above, the way its cows come in -- a block
    somebody laid there is refused, and natural ground taken out
    (``dig=True``). No digest reads a volume. Ports: ``herd``, ``entity_in``, the
    hopper met from above, where the cows come in; ``chest``, a hand port
    facing south, its stand the floor block ``(1, -1, 1)``. One net,
    ``drops``, items, from the hopper to the chest, so ``item_routes``
    judges the route at ``proof="static"`` and refuses a hopper that
    leads nowhere. Pens: cows, in the cell's two cells and the hopper's,
    where a calf small enough stands in the bowl. No stroke, no flight, no
    tiles, no stage: the layout is not positional.

    **The twin** (:meth:`twin`) sends its hopper west, away from the
    chest: ``item_routes`` names the chest ``unreached``, and the game is
    expected to fail it at the beef, since the hopper faces an empty cell
    and what the cull drops stays in it -- expected until the family's
    run asks it; ``farm1`` ran a pen with no hopper, never this twin.
    The plan's twin, a cell two wide, cannot fail: cows with no goals set
    at one point never part, so it passes as the rule does (the design's
    owner question 4).

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once;
    :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.
    Immutable and hashable: every pen is equal to every other. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The hopper under the cell, into the chest: the port ``herd``.
    HOPPER = (0, 0, 0)
    #: The chest, east of the hopper.
    CHEST = (1, 0, 0)
    #: The floor block a player stands on to open the chest, south of it.
    CHEST_STAND = (1, -1, 1)
    #: The cell, two high over the hopper, kept clear.
    CELL = ((0, 1, 0), (0, 2, 0))
    #: The cell over the pen, kept clear: the way the cows come in.
    OVER = (0, 3, 0)
    #: Where the scenario spawns its cows: the cell's floor, the hopper's
    #: rim.
    FLOOR = (0, 1, 0)
    #: The box the scenario counts its cows in, unplaced: the cell and its
    #: walls, the hopper's course to one over the cell.
    LOW = (-1, 0, -1)
    HIGH = (1, 3, 1)
    #: How many cows stand at rest under the game's default
    #: ``max_entity_cramming``.
    HERD = _HERD
    #: The ticks from the 25th cow's spawn to the herd counted 24 again,
    #: the spread the family's run gave over every copy of all eight
    #: frames (``fixtures/machines/pens.json``'s ``spread``, 11 to 13;
    #: ``farm1`` gave 11 or 12). The cull's tick is chance -- a hit at one
    #: in four a tick -- so it is no measure: seven of the eight frames
    #: record none, and what is held is the scenario's window,
    #: ``crammed``'s ``culled`` within 600. A rerun may widen this;
    #: nothing pins it, and nothing rests on one tick of it.
    CULLED = (11, 13)

    __slots__ = ()

    def __setattr__(self, name, value):
        raise AttributeError("a CrammingPen is immutable")

    def __delattr__(self, name):
        raise AttributeError("a CrammingPen is immutable")

    def __copy__(self) -> "CrammingPen":
        return self

    def __deepcopy__(self, memo) -> "CrammingPen":
        return self

    def __reduce__(self):
        return CrammingPen, ()

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> None:
        """None: it has no casing, every block of it the mechanism's -- the
        glass, the hopper and the chest -- so ``lamp_switch.lay``'s first
        line names none."""
        return None

    def __eq__(self, other) -> bool:
        if not isinstance(other, CrammingPen):
            return NotImplemented
        return True

    def __hash__(self) -> int:
        return hash(CrammingPen)

    def __repr__(self) -> str:
        return "<CrammingPen>"

    # -- its circuits --------------------------------------------------------

    def circuit(self) -> Circuit:
        """The pen, unplaced, named ``"cramming pen"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return _made(False)

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"cramming pen, its
        hopper turned away"``: its hopper sending west, away from the
        chest."""
        return _made(True)

    # -- what the game is asked ----------------------------------------------

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(crammed,)``.

        ``crammed`` (format 5, a plan with entities, the bench's
        environment, the sweep letting dropped items be found):
        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``; 24 cows, ``Occupant.cow().summon()``, spawned
        with no free will on the cell's floor; 200 ticks on, 24 counted in
        the box (``herd_lives``) and no beef in the chest (``none_yet``);
        one cow more; 24 counted again within 600 of that spawn
        (``culled``, a window and never a measure: the cull's tick is
        chance, 11 to 13 over the family's run, :attr:`CULLED`); 200 on,
        still 24
        (``stays``), and in the chest 1 to 3 beef (``beef``) and 0 to 2
        leather (``leather``)."""
        return (_crammed(),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(crammed,)``, which it fails at
        ``beef``."""
        return (_crammed(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``cramming_pen``, which must pass in every frame; and
        ``cramming_pen_twin``, its twin, which must fail."""
        return (("cramming_pen", self.circuit(), self.scenarios(), "pass"),
                ("cramming_pen_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the pen asks of whoever keeps it, one sentence a line:
        how to stock and breed it, what the cull takes and gives, and what
        is judged."""
        return "\n".join((
            "A cramming pen: cows let down into the glass cell from above "
            "stand crowded on the hopper, and while 25 stand there the game "
            "culls one, whose beef and leather the hopper sends into the "
            "chest.",
            "Bring cows in from above, by lead or by breeding; breed two of "
            "them by hand with wheat from above, and once the calf makes "
            "25 the game culls one of the herd.",
            "Keep the cell over the pen open: it is the way in, and the "
            "writer refuses a block somebody laid there.",
            "Which cow dies is chance, and many of the herd are hurt before "
            "one dies; a calf counts toward the 24 and drops nothing.",
            "How many it keeps is the world's max_entity_cramming, 24 by "
            "default, which the writer reads: at 0 nothing is ever culled, "
            "and the pen is refused.",
            "No redstone and no casing: that the hopper reaches the chest "
            "is judged here; which cow dies, when, and what it drops are "
            "the game's to answer, at run.",
            "Open the chest from the floor south of it.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return ("Let cows down into the glass cell from above and breed "
                "them there with wheat: past 24 the game culls one, and its "
                "beef and leather come out in the chest.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The pen stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The pen placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _crammed() -> Scenario:
    """CrammingPen's ``crammed`` (:meth:`CrammingPen.scenarios`), built
    once."""
    c = CrammingPen
    cow = Occupant.cow().summon()
    return Scenario("crammed", (
        Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
        Spawn("herd", c.FLOOR, cow, count=_HERD, free_will=False),
        Wait(_LIVE),
        Present(COW, c.LOW, c.HIGH, count=_HERD, name="herd_lives"),
        Holds(c.CHEST, BEEF, 0, name="none_yet"),
        Spawn("one", c.FLOOR, cow, free_will=False),
        Present(COW, c.LOW, c.HIGH, count=_HERD, within=_CULL_WITHIN,
                name="culled"),
        Wait(_AFTER),
        Present(COW, c.LOW, c.HIGH, count=_HERD, name="stays"),
        Holds(c.CHEST, BEEF, at_least=_BEEF[0], at_most=_BEEF[1],
              name="beef"),
        Holds(c.CHEST, LEATHER, at_least=_LEATHER[0], at_most=_LEATHER[1],
              name="leather"),
    ), plan=Plan(leaves=(_ITEM_ENTITY,)))
