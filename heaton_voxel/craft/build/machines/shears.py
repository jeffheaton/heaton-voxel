"""Shears: a sheep on a block of turf, an observer watching the turf, and a
dispenser of shears that shears the sheep each time it eats.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule ShearStation``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`ShearStation`, of the family ``shears``, which answers the
sheep half of the catalog's request "cow and sheep farms".

**Where the design came from.** The observer-and-dispenser shearer is a
standard mechanism (the Minecraft Wiki's "Tutorials/Wool farming" names
it; its cells are not taken from there). This layout is the later track's
group 14 design's (``later/group14/DESIGN.md`` 4.3), drawn from the game's
own ``EatBlockGoal``, ``Sheep``, ``ShearDispenseBehavior``,
``SpreadingSnowyBlock``, ``ObserverBlock``, ``DispenserBlock`` and
``MinecartHopper`` (javap 26.4.1, facts 9 to 11 and 14), and held by its
development runs of 2026-12-23: ``farm1`` (the ``Place`` that arms the
dispenser 2 ticks on and shears the sheep at 6, the wool reaching the chest
through a hopper cart under the grass, the observer turned away never
firing), ``farm2`` (a sheep with its goals biting within 5,000 ticks in 160
of 160 and shorn again, the grass back within 13 ticks of a ``Grow``) and
the review's ``rv4`` (``fires`` as :meth:`ShearStation.scenarios` writes
it, 32 of 32 in all eight frames, ``armed`` and ``armed_again`` 2, the twin
failing at ``armed``). The cells those runs laid are ``later/group14/
proto/cases/farm.py``'s ``station``; this rule lays them but for two:
glowstone over the dispenser where they had glass, which keeps the turf's
ring lit by night, and glass over the chest where they had stone, which a
block that conducts shuts (``ChestBlock``). No grid was consulted. Ours:
the hopper cart under the turf.

**What makes it work, and what stops it.** A sheep's bite turns the turf
to dirt with flag 2 and regrows its wool (``EatBlockGoal``, ``Sheep.ate``);
the observer answers the turf's change; the dispenser shears **one**
shearable sheep in the cell before it and returns (``ShearDispenseBehavior.
tryShearEntity``), so a station keeps one sheep. Each shearing wears the
pair it used by 1 (``hurtAndBreak``), which the game stores as the stack's
damage component and :meth:`~heaton_voxel.craft.contents.Contents.read`
reads as play in a dispenser, so a station that has shorn is still at rest
and laid again over itself writes none of its shears. A firing first cuts loose
any leashed entity in that cell (``shearOffAllLeashConnections``), which
costs the shears a use and shears nothing. And where the world's
``mob_griefing`` is off the bite still runs ``ate()`` -- the sheep eats and
its wool grows back -- but the turf is never written, so the observer never
fires and nothing is shorn: the writer refuses such a world.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Occupant, Stack
from .casing import keep
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Holds,
    Place,
    Plan,
    Present,
    Scenario,
    Snapshot,
    Spawn,
    Unchanged,
    Wait,
    Wake,
)
from .stock import SHEARS, SHEEP, WOOL

__all__ = ["ShearStation"]

#: The rule's name, as its refusals say it.
_RULE = "ShearStation"

#: The circuit's name and its twin's.
_NAME = "shear station"
_TWIN_NAME = "shear station, its observer turned away"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

#: The blocks of the mechanism, never the caller's.
_GLASS = "minecraft:glass"
_GLOWSTONE = "minecraft:glowstone"
_GRASS = "minecraft:grass_block[snowy=false]"
#: The turf as a sheep's bite leaves it, the other block of its pair.
_DIRT = "minecraft:dirt"
#: The turf's block, as a ``Grow``'s ``until`` and an ``Expect`` name it.
_GRASS_BLOCK = "minecraft:grass_block"

#: The entity type of a dropped item, by its bare name, which the plan's
#: ``leaves`` takes as the game's (``iteminfo.check_entity``).
_ITEM_ENTITY = "item"

#: A sheep's saved fleece flag, the one save key a step here reads: 1
#: where it is shorn (``Sheep.addAdditionalSaveData``).
_SHEARED_KEY = "Sheared"

#: How many pairs of shears the dispenser may hold, one a slot: shears
#: stack to 1, and a dispenser has nine slots.
_MOST_SHEARS = 9

#: The windows and waits of the scenarios (DESIGN.md 4.3).
_ARMED_WITHIN = 20
_ARMED_WAIT = 20
_SHORN_WITHIN = 40
_WOOL_AFTER = 200
_STAYS_AFTER = 40
_BITTEN_WITHIN = 20000
_SHORN_AFTER = 20
_REGROWN_WITHIN = 2000

#: What the game gave, game ticks after each ``Place``, in every copy of
#: every frame of the review's ``rv4`` (32 copies a frame, ``--quick``, a
#: development run): the dispenser armed after the turf is made dirt, and
#: again after it is made grass. The family's run (``fixtures/machines/
#: shears.json``, 2,720 copies a frame) gave the same in every copy.
_MEASURED = {"fires": {"armed": 2, "armed_again": 2}}

#: Why a casing that carries no signal is refused.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the observer powers the block behind it, "
    "B, whose dust powers the dispenser: a block that conducts nothing "
    "gives the dust nothing")

#: Why a casing of plain dirt is refused.
_GROWN_OVER = (
    "the ring's grass spreads onto dirt (SpreadingSnowyBlock.randomTick: a "
    "grass block lit to 9 over it turns plain dirt within one across, three "
    "down and one up to grass), and B stands one across and one out from "
    "two ring blocks under dust, which shuts out no light, so the casing "
    "cell would not stay what the rule laid")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the station keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays, then to the station's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its dust stands on and its observer powers",
                probe=ShearStation.B)
    written = _written(casing)
    if written.name == _DIRT:
        raise NBTError(f"{_RULE} refuses casing={written}: {_GROWN_OVER}")
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _kept_shears(shears) -> int:
    """``shears``, a whole number of pairs, 1 to 9, or the refusal."""
    if isinstance(shears, bool) or not isinstance(shears, int):
        raise TypeError(f"{_RULE}'s shears is a whole number of pairs, 1 to "
                        f"{_MOST_SHEARS}, not {shears!r}")
    if not 1 <= shears <= _MOST_SHEARS:
        raise NBTError(f"{_RULE} refuses shears={shears}: the dispenser "
                       f"holds 1 to {_MOST_SHEARS} pairs, one a slot, since "
                       f"shears stack to 1 and a dispenser has nine slots")
    return shears


def _layout(casing: BlockState, shears: int, twin: bool) -> tuple:
    """The parts and volume of :class:`ShearStation`'s table on ``casing``
    with ``shears`` pairs, its observer turned away where ``twin``."""
    s = ShearStation
    parts = []

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_LINE))

    # up 0: the hopper under the rail, into the chest.
    parts.append(Part.hopper(s.HOPPER, into="east"))
    parts.append(Part.chest(s.CHEST, front="south"))
    # up 1: the bin, a hopper cart on one rail, walled round; glass over
    # the chest, which a block that conducts would shut.
    parts.append(Part.rail(s.BIN, ("north", "south")))
    parts.append(Part.cart(s.BIN, kind="hopper"))
    for cell in s.BIN_WALLS:
        course(cell)
    glass(s.OVER_CHEST)
    # up 2: the turf in its ring of grass, the observer watching it, and
    # B behind the observer.
    parts.append(Part.turf(s.TURF))
    for cell in s.RING:
        parts.append(Part.block(cell, _GRASS))
    parts.append(Part.observer(s.OBSERVER,
                               watching="north" if twin else "south"))
    course(s.B)
    # up 3: the dust on B, the dispenser firing into the sheep cell, and
    # glass round the cell.
    parts.append(Part.dust(s.DUST))
    parts.append(Part.dispenser(s.DISPENSER, firing="south",
                                items=[Stack(SHEARS, 1)] * shears))
    # up 3 and 4: glass round the sheep cell; glowstone over the dispenser.
    for cell in s.GLASS_ROUND:
        glass(cell)
    parts.append(Part.block(s.GLOWSTONE, _GLOWSTONE))
    volume = {cell: "clear"
              for cell in s.SHEEP_CELL + s.CHEST_ROOM + s.OVER_RING}
    return parts, volume


class ShearStation:
    """A sheep on a block of turf ringed by grass, an observer watching the
    turf, and a dispenser of shears before the sheep, which it fires each
    time the sheep eats; a hopper cart under the turf takes the wool into a
    chest: the sheep half of the catalog's "cow and sheep farms". Fixed
    size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``.
    ``shears`` is how many pairs the dispenser holds, 1 to 9, one a slot;
    one pair is 238 fleeces. The grass, the glass, the glowstone, the
    observer, the dispenser, the hopper, the rail, the cart and the chest
    are the mechanism's, never the caller's.

    **The mechanism.** The sheep stands on the turf. Its bite turns the
    turf to dirt and regrows its wool; the observer sees the turf change
    and pulses B behind it; the dust on B powers the dispenser, which
    shears the sheep 6 ticks after the bite. The wool lies on the turf and
    the cart under it takes it through the block, and the hopper under the
    rail empties the cart into the chest. The ring of grass regrows the
    turf (``SpreadingSnowyBlock.randomTick``: raw brightness 9 over a grass
    block), the glowstone keeping it lit by night; the observer then fires
    again at a shorn sheep, which costs the shears nothing. Dirt is the
    turf's ordinary state between a bite and its regrowth, and the station
    names no growth there: its turf found dirt is at rest
    (``parts._turf_rests``), and a session laying the station again writes
    it back as grass, as ``Part.turf`` says the writer does -- the one block
    such a session writes over a working station, which gives the observer
    no update, since an offline write sends none.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``; nothing is written at ``up=-1``:

    ===========================================  ==========================
    cells                                        part
    ===========================================  ==========================
    ``(1, 0, 2)``; ``(2, 0, 2)``                 a hopper into east; the
                                                 chest, its front south
    ``(1, 1, 2)``                                a rail north and south and
                                                 a hopper cart on it, a bin
    ``(0, 1, 2)``, ``(1, 1, 1)``, ``(1, 1, 3)``  casing round the rail
    ``(2, 1, 2)``                                glass over the chest
    ``(1, 2, 2)``                                the turf (``Part.turf``)
    ``(0, 2, 1..3)``, ``(2, 2, 1..3)``,          seven grass blocks round it
    ``(1, 2, 3)``
    ``(1, 2, 1)``                                the observer, watching south
    ``(1, 2, 0)``; ``(1, 3, 0)``                 casing B; dust on it
    ``(1, 3, 1)``                                the dispenser, firing south,
                                                 holding the shears
    ``(0, 3..4, 2)``, ``(2, 3..4, 2)``,          glass round the sheep cell
    ``(1, 3..4, 3)``                             ``(1, 3..4, 2)``, open above
    ``(1, 4, 1)``                                glowstone
    ===========================================  ==========================

    26 blocks and the cart in a box 3 by 5 by 4, ``(0, 0, 0)`` to ``(2, 4,
    3)``. Kept ``clear``: the sheep cell's two cells, the two cells over
    the chest's stand, and the four cells over the ring's corners, since a
    block there that shuts out light turns that grass to dirt at its next
    random tick (``SpreadingSnowyBlock.canBeGrass``), and one of them,
    ``(2, 3, 1)``, is where the shears are put in. **Ports.** ``sheep``, ``entity_in``, on the turf's
    cell, met from above through the sheep cell -- a port names a cell that
    holds a block of its circuit; ``chest``, by hand from its stand ``(2,
    -1, 3)`` south of it; ``shears``, by hand at the dispenser's east side,
    which stands three over the floor beside the ring, so nobody walks to
    it (``walked=False``). **Pens.** The owner's sheep may stand in the
    sheep cell's two cells. **Nets.** ``shear``, the observer to the
    dispenser, a signal the observer's pulse carries, which is play and the
    static checks do not judge; ``wool``, items, the hopper under the rail
    to the chest, the cart that feeds it play. **Block entities**: the
    dispenser holding ``shears`` pairs, the hopper, the chest and the cart
    empty.

    **The twin** (:meth:`twin`) is the observer turned away, watching
    north: the turf's change reaches nothing. No static check refuses it;
    it fails ``fires`` at ``armed``.

    **Proof.** It holds dust, so its signal scenario runs at all 256 hash
    classes and 16 seamed residues, and the scenarios its sheep needs run
    as declared stages (:meth:`stages`) at ten copies a frame: written at
    ``run, staged`` alone, ``proof="static"`` writing none, and with no
    cross-run no other casing ``equivalent``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or is no plain block, one that
    carries no signal, and plain dirt, which the ring's grass grows over. For ``shears``, anything that is no whole number
    (a ``TypeError``) and a number outside 1 to 9 (an ``NBTError``).

    Immutable and hashable: equal to another when its casing and its
    shears are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The sheep cell, two high, open above, where the owner's sheep comes
    #: in and stands.
    SHEEP_CELL = ((1, 3, 2), (1, 4, 2))
    #: The turf the sheep stands on and bites: the port ``sheep``.
    TURF = (1, 2, 2)
    #: The seven grass blocks round the turf, which grow it back.
    RING = ((0, 2, 1), (0, 2, 2), (0, 2, 3), (1, 2, 3), (2, 2, 1), (2, 2, 2),
            (2, 2, 3))
    #: The observer, watching the turf; the block B behind it, which it
    #: powers; the dust on B; the dispenser the dust powers, firing into
    #: the sheep cell.
    OBSERVER = (1, 2, 1)
    B = (1, 2, 0)
    DUST = (1, 3, 0)
    DISPENSER = (1, 3, 1)
    #: The glowstone over the dispenser, which lights the ring.
    GLOWSTONE = (1, 4, 1)
    #: The glass round the sheep cell.
    GLASS_ROUND = ((0, 3, 2), (2, 3, 2), (1, 3, 3), (0, 4, 2), (2, 4, 2),
                   (1, 4, 3))
    #: The bin's rail and cart, under the turf; the casing round it; the
    #: hopper under it; the chest; the glass over the chest.
    BIN = (1, 1, 2)
    BIN_WALLS = ((0, 1, 2), (1, 1, 1), (1, 1, 3))
    HOPPER = (1, 0, 2)
    CHEST = (2, 0, 2)
    OVER_CHEST = (2, 1, 2)
    #: The floor block a player stands on to open the chest, south of it,
    #: and the two cells over it kept clear.
    CHEST_STAND = (2, -1, 3)
    CHEST_ROOM = ((2, 0, 3), (2, 1, 3))
    #: The cells over the ring's four corner grass blocks, kept clear so
    #: that nothing shuts their light out.
    OVER_RING = ((0, 3, 1), (0, 3, 3), (2, 3, 1), (2, 3, 3))
    #: The station's box, unplaced.
    LOW = (0, 0, 0)
    HIGH = (2, 4, 3)

    __slots__ = ("_casing", "_shears", "_memo")

    def __init__(self, casing="minecraft:stone", shears=1):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_shears", _kept_shears(shears))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a ShearStation is immutable")

    def __delattr__(self, name):
        raise AttributeError("a ShearStation is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "ShearStation":
        return self

    def __deepcopy__(self, memo) -> "ShearStation":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._shears)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def shears(self) -> int:
        """How many pairs of shears the dispenser holds, 1 to 9."""
        return self._shears

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())),
                self._shears)

    def __eq__(self, other) -> bool:
        if not isinstance(other, ShearStation):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((ShearStation, self._key()))

    def __repr__(self) -> str:
        return f"<ShearStation casing={self._casing} shears={self._shears}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        parts, volume = _layout(self._casing, self._shears, twin)
        s = ShearStation
        return Circuit(
            parts, name=name,
            ports=[Port("sheep", s.TURF, "up", "entity_in"),
                   Port("chest", s.CHEST, "south", HAND, stand=s.CHEST_STAND),
                   Port("shears", s.DISPENSER, "east", HAND, walked=False)],
            nets=[Net("shear", (s.OBSERVER,), (s.DISPENSER,)),
                  Net("wool", (s.HOPPER,), (s.CHEST,), kind="items")],
            volume=volume,
            pens={cell: SHEEP for cell in s.SHEEP_CELL})

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The station, unplaced, named ``"shear station"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"shear station, its
        observer turned away"``: the observer watching north, away from the
        turf."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{scenario: {measure: ticks}}``, counted
        from each ``Place``: ``fires``' ``armed`` 2 and ``armed_again`` 2,
        the review's ``rv4`` at 32 copies a frame, which the family's run
        repeats. The stage ``shears``' ``shorn``, 6 in ``farm1``, is a
        stage's, run at ten copies a frame, and not claimed here."""
        return MappingProxyType({
            name: MappingProxyType(dict(found))
            for name, found in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s, whatever the casing and the
        shears."""
        return {name: dict(found) for name, found in _MEASURED.items()}

    def stages(self) -> dict:
        """The scenarios its sheep needs, each declared a stage, ``{name:
        (the steps its sheep stands for, ...)}``: ``shears`` stands for
        nothing -- its own two ``Place``s of the turf are ``fires``' two, by
        cell and state; ``grazes`` stands for the sheep's bite and the
        grass's regrowth, the turf made dirt and made grass again, which
        ``fires`` runs at every class."""
        return {"shears": (),
                "grazes": (Place(self.TURF, _DIRT), Place(self.TURF, _GRASS))}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(fires,
        shears, grazes)``, each opening ``Snapshot("rest")``, ``Wake()`` and
        ``Unchanged("rest", name="at_rest")``.

        ``fires``, signal: the turf made dirt; the dispenser armed within
        20 (``armed``); 20 on, disarmed; the turf made grass; armed again
        within 20 (``armed_again``); 20 on, disarmed; the dispenser still
        holding its shears, since there was nothing to shear;
        ``Unchanged("rest")``.

        ``shears``, a stage: a sheep spawned with no goals in the sheep
        cell; the turf made dirt; the sheep shorn within 40 of that step
        (``shorn``); 200 on, 1 to 3 white wool in the chest; the turf made
        grass; 40 on, the sheep still there. ``grazes``, a stage: a shorn
        sheep spawned with its goals; the turf bitten to dirt within 20,000
        (``bitten``: in ``farm2`` within 5,000 in 160 of 160, and no bite in
        20,000 has chance about e^-20); 20 on, the sheep shorn again; 200
        on, 1 to 3 wool in the chest; the ring given random ticks until the
        turf is grass again, within 2,000 (``regrown``). Its count is a
        bound, never a trace: it waits on the sheep's own goal, on purpose,
        the one case that shows the game's own bite fires the observer.
        Both let the sweep find dropped items."""
        return (_fires(self._shears), _shears(), _grazes())

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(fires,)``, which it fails at
        ``armed``."""
        return (_fires(self._shears),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``shear_station``, which must pass in every frame; and
        ``shear_station_twin``, its twin, asked :meth:`twin_scenarios`,
        which must fail."""
        return (("shear_station", self.circuit(), self.scenarios(), "pass"),
                ("shear_station_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the station asks of whoever keeps it, one sentence a line."""
        return "\n".join((
            "A shear station: a sheep stands on the grass block in the "
            "glass cell, and each time it eats that grass the observer "
            "under the dispenser sees it turn to dirt and the dispenser "
            "shears the sheep, and the wool goes into the chest through "
            "the hopper cart under the grass.",
            "Keep one sheep a station: a firing shears one sheep and no "
            "more.",
            "Bring the sheep in from above into the glass cell, then take "
            "the lead off: a firing at a leashed sheep cuts it loose, costs "
            "the shears a use and shears nothing.",
            "One pair of shears is 238 fleeces; put more in the dispenser, "
            "up to nine pairs. A worn pair is still the station's shears: "
            "a check of it at rest says nothing of the wear, and a session "
            "that lays it again keeps them as they are; a pair that breaks "
            "leaves the dispenser short, which that check names and a "
            "session leaves as it stands, so put a fresh pair in. A white "
            "sheep gives white wool, and a dyed sheep gives wool of its "
            "color.",
            "The ring of grass grows the bitten block back, and the "
            "glowstone keeps it lit by night; the observer fires again then "
            "at a shorn sheep, which costs the shears nothing; a session "
            "that lays the station again over a bitten block writes it back "
            "as grass, the one block it writes there, which gives the "
            "observer no update and costs nothing.",
            "With the game rule mob_griefing off the sheep still eats and "
            "its wool grows back, but the grass never turns to dirt, so the "
            "observer never fires and nothing is shorn: the writer refuses "
            "such a world.",
            "Open the chest from the floor south of it. The cart under the "
            "grass is the machine's: leave it on its rail.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Lead one sheep into the glass cell on top and take the lead "
            "off: each time it eats the grass it stands on it is shorn and "
            "the wool comes out in the chest; keep one sheep a station, and "
            "with mob_griefing off nothing is ever shorn.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The station stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The station placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


def _opening() -> tuple:
    """Every scenario's first three steps: the default wake, since the
    station holds no lava (``rv4``)."""
    return (Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"))


def _items() -> Plan:
    """The plan of a scenario with a sheep in it: the sweep may find
    dropped items."""
    return Plan(leaves=(_ITEM_ENTITY,))


def _sheep_box() -> tuple:
    """The corners of the sheep cell."""
    cells = ShearStation.SHEEP_CELL
    return cells[0], cells[-1]


def _shorn() -> dict:
    """A ``Present``'s narrowing to a shorn sheep."""
    return {"nbt": {_SHEARED_KEY: 1}}


_FIRES: dict = {}


def _fires(shears: int) -> Scenario:
    found = _FIRES.get(shears)
    if found is not None:
        return found
    s = ShearStation
    found = _FIRES[shears] = Scenario("fires", _opening() + (
        Place(s.TURF, _DIRT),
        Expect(s.DISPENSER, {"triggered": "true"}, within=_ARMED_WITHIN,
               name="armed"),
        Wait(_ARMED_WAIT),
        Expect(s.DISPENSER, {"triggered": "false"}, name="disarmed"),
        Place(s.TURF, _GRASS),
        Expect(s.DISPENSER, {"triggered": "true"}, within=_ARMED_WITHIN,
               name="armed_again"),
        Wait(_ARMED_WAIT),
        Expect(s.DISPENSER, {"triggered": "false"}, name="disarmed_again"),
        Holds(s.DISPENSER, SHEARS, shears, name="shears_kept"),
        Unchanged("rest", name="rest_again"),
    ))
    return found


_STAGES: dict = {}


def _shears() -> Scenario:
    found = _STAGES.get("shears")
    if found is not None:
        return found
    s = ShearStation
    low, high = _sheep_box()
    found = _STAGES["shears"] = Scenario("shears", _opening() + (
        Spawn("ewe", s.SHEEP_CELL[0], Occupant.sheep().summon(),
              free_will=False),
        Place(s.TURF, _DIRT),
        Present(SHEEP, low, high, _shorn(), count=1, within=_SHORN_WITHIN,
                name="shorn"),
        Wait(_WOOL_AFTER),
        Holds(s.CHEST, WOOL, at_least=1, at_most=3, name="wool"),
        Place(s.TURF, _GRASS),
        Wait(_STAYS_AFTER),
        Present(SHEEP, low, high, count=1, name="stays"),
    ), plan=_items())
    return found


def _grazes() -> Scenario:
    found = _STAGES.get("grazes")
    if found is not None:
        return found
    s = ShearStation
    low, high = _sheep_box()
    ring = s.RING
    found = _STAGES["grazes"] = Scenario("grazes", _opening() + (
        Spawn("ewe", s.SHEEP_CELL[0], Occupant.sheep(sheared=True).summon()),
        Expect(s.TURF, block=_DIRT, within=_BITTEN_WITHIN, name="bitten"),
        Wait(_SHORN_AFTER),
        Present(SHEEP, low, high, _shorn(), count=1, name="shorn"),
        Wait(_WOOL_AFTER),
        Holds(s.CHEST, WOOL, at_least=1, at_most=3, name="wool"),
        Grow(ring[0], ring[-1], _REGROWN_WITHIN,
             until=(s.TURF, _GRASS_BLOCK)),
        Expect(s.TURF, block=_GRASS_BLOCK, within=_REGROWN_WITHIN,
               name="regrown"),
    ), plan=_items())
    return found


def _rebuilt(casing, shears) -> ShearStation:
    """A station rebuilt through its constructor, which is how one
    unpickles."""
    return ShearStation(casing=casing, shears=shears)
