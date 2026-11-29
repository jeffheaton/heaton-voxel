"""Casing roles: the one home of a casing's fitness.

A rule's casing is a plain block it may swap for another the generated
facts cannot tell from it (``Circuit.class_digest``). What a casing must be
depends on what it does in the rule, so each cell names a **role** from a
closed vocabulary, :data:`ROLES`, and each role is an ordered list of
**rows**, one test a key shared by every role, with the role's own words:

* ``line`` -- a floor course carrying dust, a repeater and a floor lever
  (``LampSwitch``): something to stand dust on, a sturdy rigid full top,
  and nothing that gives, reads or changes by itself;
* ``course`` -- a floor course that only has to stand as written
  (``HopperRun``): no top asked of it, but it must stand by itself,
  whatever stands round it;
* ``leaf`` -- a block a piston carries: ``course``'s rows, then what a
  block must be to be moved at all -- pushed and pulled, not sticky, not
  unbreakable -- and to arrive as it left: a moving piston sets the block
  down with its ``onPlace`` called, which a block written offline never
  meets, so a block whose ``onPlace`` changes it (:data:`ARRIVAL`) is
  refused. Whether a stroke moves it where it stands is the motion
  model's to say, never this module's.

:func:`unfit` says why a state cannot play a role, the first row that
applies; :func:`keep` is what a rule's constructor calls, and says it in
the rule's words; :func:`at_cell` gives one casing cell's block, a Mix
picked at the world cell; :func:`cross_of` the second member of a casing's
class a rule's cross-run stands on.

**Where the rows come from.** Every row but four is read off the generated
facts (:mod:`~heaton_voxel.craft.block_facts`,
:mod:`~heaton_voxel.craft.blockinfo`). The four are :data:`SET_BY_NEIGHBORS`,
the snowy row, :data:`CHANGED` and :data:`ARRIVAL`, and they are name lists
read off the game's bytecode (javap, 26.3), each method named beside its
entry: no run asks the game which blocks change on their own in a course,
or as a piston sets them down, so an update that adds such a block is not
caught by any probe. The tests hold every name in them to the registry, so
one the game drops fails by name.

Part of :mod:`heaton_voxel.craft.build.machines`. It imports nothing of
``.parts`` or ``.circuit`` at module level, since they import it:
:func:`keep` and :func:`cross_of` import what they need inside.
"""

from __future__ import annotations

from ....blocks import BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID
from ..._plan import refuse_many
from ...block_facts import (
    classes_of,
    facts,
    family_of,
    footing,
    holds_fluid,
    mechanics,
)
from ...blockinfo import check_state, falls
from ...style import FROM_PALETTE, Material, Mix
from .._common import _derived, _empty

__all__ = ["ARRIVAL", "CHANGED", "ROLES", "SET_BY_NEIGHBORS", "at_cell", "cross_of",
           "keep", "rows", "unfit"]

#: The closed vocabulary of casing roles.
ROLES = ("line", "course", "leaf")

#: What each role's words call the thing it is casing for.
_WHAT = {"line": "the line", "course": "the run", "leaf": "the stroke"}

#: The properties a state's neighbors set at a block update, each mapped
#: to the word a refusal says for it: the six sides -- a huge mushroom
#: block's faces, each set false toward one of its own kind
#: (``HugeMushroomBlock.updateShape``), a tripwire's joins
#: (``TripWireBlock.updateShape``), the joins of bars
#: (``IronBarsBlock.updateShape``) -- and a leaf's distance from a log,
#: which ``LeavesBlock.updateShape`` schedules the tick to set from the
#: logs and leaves round it, as scaffolding's distance, which
#: ``ScaffoldingBlock.tick`` rewrites from ``getDistance`` (javap 26.3). A
#: property :func:`~.._common._derived` names for its block -- a fence's,
#: a pane's, a wall's or bars' sides, iron or copper -- is the circuit's to
#: settle, as the lower tier's ``connect_blocks`` settles it, and refuses
#: nothing.
SET_BY_NEIGHBORS = {"north": "sides", "south": "sides", "west": "sides",
                    "east": "sides", "up": "sides", "down": "sides",
                    "distance": "distance"}

#: What the game does to a block of each of these classes standing in a
#: casing course -- more of itself beside it, what the rule stands on it,
#: no water of the rule's anywhere -- at the block update that reaches it,
#: which no generated fact says, each read off the jar (javap 26.3). These
#: are the blocks that stand anywhere (``block_facts.footing`` gives them
#: ``()``) and still change in a course; the others of their kind -- a
#: tall plant's lower half, an attached stem, live coral on a floor or a
#: wall -- need something to stand on, and a role that asks for footing
#: refuses them before this is read. ``{what}`` is the role's own word for
#: what it is casing for.
CHANGED = {
    "AbstractBedBlock": ("it is one half of a bed, which the game takes "
                         "away without its other half beside it "
                         "(AbstractBedBlock.updateShape)"),
    "CoralBlock": ("it is live coral, which the game turns dead with no "
                   "water beside it (CoralBlock.updateShape schedules the "
                   "tick), and {what} holds none"),
    "FrostedIceBlock": ("it melts when frosted ice beside it changes and "
                        "fewer than two stand beside it "
                        "(FrostedIceBlock.neighborChanged), as at either "
                        "end of the course"),
    "SpongeBlock": ("a change beside it makes it soak up any water near it "
                    "and turn wet (SpongeBlock.neighborChanged)"),
}

#: What a moving piston's block entity does to a block of each of these
#: classes as it sets the block down at the end of a stroke:
#: ``PistonMovingBlockEntity.tick`` sets it with flags 67, which do not
#: hold back ``onPlace`` (``LevelChunk.setBlockState`` skips it only under
#: flag 512), and these classes' ``onPlace`` changes the block, or
#: schedules the tick that will (javap, 26.3). Of the 32 classes that
#: declare an ``onPlace`` there, these are the ones a block ``leaf``'s other
#: rows take is made of. Each entry is ``(properties, words)``: the block
#: is refused where its state holds every one of ``properties``. A block
#: written offline is set with no ``onPlace``, so ``course`` and ``line``
#: ask none of this.
ARRIVAL = {
    "ComposterBlock": ({"level": "7"}, (
        "a piston setting it down calls its onPlace, which at level 7 "
        "schedules the tick that fills it to level 8 "
        "(ComposterBlock.onPlace)")),
    "SnifferEggBlock": ({}, (
        "a piston setting it down calls its onPlace, which schedules its "
        "hatching (SnifferEggBlock.onPlace), so it changes by itself once "
        "the stroke has moved it")),
    "WetSpongeBlock": ({}, (
        "a piston setting it down calls its onPlace, which dries it to a "
        "sponge where water evaporates, as in the nether "
        "(WetSpongeBlock.onPlace)")),
}

#: Where the block a footing's side names stands, from the block it holds.
_WHERE = {"down": "the block under it", "up": "the block over it",
          "north": "the block to its north", "south": "the block to its south",
          "west": "the block to its west", "east": "the block to its east"}


# --------------------------------------------------------------------------
# The rows: one test a key
# --------------------------------------------------------------------------

def _nothing(name, properties, state, found):
    return _empty(state) or name == STRUCTURE_VOID


def _fluid(name, properties, state, found):
    return holds_fluid(name, properties)


def _dust(name, properties, state, found):
    return not found.dust & 1


def _rigid(name, properties, state, found):
    return not found.rigid


def _full_top(name, properties, state, found):
    return not facts(name, properties).holds("up")


def _source(name, properties, state, found):
    return found.source


def _reader(name, properties, state, found):
    return family_of(name)


def _block_entity(name, properties, state, found):
    return found.block_entity


def _falls(name, properties, state, found):
    return falls(name)


def _random_ticks(name, properties, state, found):
    return found.random_ticks


def _footing(name, properties, state, found):
    held = footing(name, properties)
    return None if held == () else held


def _neighbors(name, properties, state, found):
    settled = _derived(name)
    words = sorted({SET_BY_NEIGHBORS[key] for key in properties
                    if key in SET_BY_NEIGHBORS and key not in settled})
    return words or None


def _snowy(name, properties, state, found):
    return properties.get("snowy") == "true"


def _changed(name, properties, state, found):
    for kind in classes_of(name):
        if kind in CHANGED:
            return kind
    return None


def _push(name, properties, state, found):
    reaction = found.push
    return None if reaction == "PUSH_PULL" else reaction


def _sticky(name, properties, state, found):
    return found.sticky


def _unbreakable(name, properties, state, found):
    return found.unbreakable


def _arrival(name, properties, state, found):
    for kind in classes_of(name):
        entry = ARRIVAL.get(kind)
        if entry is not None and all(properties.get(key) == value
                                     for key, value in entry[0].items()):
            return kind
    return None


#: Each row's test, by key, given the state and its mechanics: what it
#: gives is falsy where the row does not apply, and otherwise what the
#: row's words say (a family, a footing, the words for the properties
#: neighbors set, a class, a push reaction).
_TESTS = {
    "nothing": _nothing, "fluid": _fluid, "dust": _dust, "rigid": _rigid,
    "full_top": _full_top, "source": _source, "reader": _reader,
    "block_entity": _block_entity, "falls": _falls,
    "random_ticks": _random_ticks, "footing": _footing,
    "neighbors": _neighbors, "snowy": _snowy, "changed": _changed,
    "push": _push, "sticky": _sticky, "unbreakable": _unbreakable,
    "arrival": _arrival,
}


# --------------------------------------------------------------------------
# The roles: their rows, in order, and their words
# --------------------------------------------------------------------------

_COURSE = ("nothing", "fluid", "source", "reader", "block_entity", "falls",
           "random_ticks", "footing", "neighbors", "snowy", "changed")

_ROWS = {
    "line": ("nothing", "fluid", "dust", "rigid", "full_top", "source",
             "reader", "block_entity", "falls", "random_ticks", "neighbors",
             "snowy", "changed"),
    "course": _COURSE,
    "leaf": _COURSE + ("push", "sticky", "unbreakable", "arrival"),
}

#: Each role's place in :data:`ROLES`, which is where :func:`unfit`'s memo
#: keeps its answer.
_INDEX = {role: index for index, role in enumerate(ROLES)}


def _held_by(held, stands: str) -> str:
    """The words for a state whose footing is not ``()``: the sides it
    names, any one of which holds the block, or the rule the generated
    facts do not model; ``stands`` what the role asks instead."""
    if isinstance(held, str):
        return (f"what holds it up is a rule the generated facts do not "
                f"model (block_facts.footing: {held.partition(':')[2]}), "
                f"and {stands}")
    where = " or ".join(_WHERE[side] for side, _ in held)
    return (f"it stands only where {where} holds it (block_facts.footing), "
            f"and {stands}")


def _set_by(found, tail: str) -> str:
    """The words for the properties a state's neighbors set."""
    verb = "is" if found == ["distance"] else "are"
    return (f"its {' and '.join(found)} {verb} set by its neighbors at a "
            f"block update, {tail}")


_SHARED = {
    "block_entity": lambda found: "it holds a block entity",
    "falls": lambda found: "it falls where nothing holds it up",
    "random_ticks": lambda found: "it changes by itself (it takes random "
                                  "ticks)",
}

#: Each role's words for each of its rows, given what the row's test gave.
#: ``line``'s first ten are the words ``LampSwitch`` refused in before roles,
#: and ``course``'s all ``HopperRun``'s, so that no refusal either rule made
#: changes its words.
_WORDS = {
    "line": {
        "nothing": lambda found: "it is nothing to stand dust on",
        "fluid": lambda found: ("it holds fluid, which is nothing to stand "
                                "dust on"),
        "dust": lambda found: ("dust does not stand on it "
                               "(RedstoneWireBlock.canSurviveOn: a sturdy "
                               "top, or a hopper)"),
        "rigid": lambda found: ("a repeater does not stand on it: its top "
                                "is not rigid"),
        "full_top": lambda found: ("a floor lever does not stand on it: it "
                                   "needs a full top"),
        "source": lambda found: ("it gives a signal of its own, which would "
                                 "power the line"),
        "reader": lambda found: (f"it reads a signal ({found}), so powering "
                                 f"the line would change it"),
        **_SHARED,
        "neighbors": lambda found: _set_by(
            found, "which the circuit does not settle"),
        "snowy": lambda found: ("the block over it sets snowy "
                                "(SnowyBlock.updateShape), and nothing a "
                                "line stands on it is snow"),
    },
    "course": {
        "nothing": lambda found: "it is nothing for the run to stand on",
        "fluid": lambda found: ("it holds fluid, which is nothing for the "
                                "run to stand on"),
        "source": lambda found: ("it gives a signal of its own, and a hopper "
                                 "it powers is locked "
                                 "(HopperBlock.checkPoweredState)"),
        "reader": lambda found: (f"it reads a signal ({found}), so a signal "
                                 f"reaching the casing would change it"),
        **_SHARED,
        "footing": lambda found: _held_by(
            found, "a casing must stand by itself, whatever stands round it"),
        "neighbors": lambda found: _set_by(
            found, "which the circuit does not settle"),
        "snowy": lambda found: ("the block over it sets snowy "
                                "(SnowyBlock.updateShape), and a hopper or a "
                                "chest is no snow"),
    },
    "leaf": {
        "nothing": lambda found: "it is nothing for the stroke to move",
        "fluid": lambda found: ("it holds fluid, which is nothing for the "
                                "stroke to move"),
        "source": lambda found: ("it gives a signal of its own, which the "
                                 "stroke would carry with it"),
        "reader": lambda found: (f"it reads a signal ({found}), so a signal "
                                 f"reaching it would change it"),
        **_SHARED,
        "footing": lambda found: _held_by(
            found, "what the stroke moves must stand by itself, wherever it "
                   "is moved"),
        "neighbors": lambda found: _set_by(
            found, "which change as the stroke moves it"),
        "snowy": lambda found: ("the block over it sets snowy "
                                "(SnowyBlock.updateShape), and what stands "
                                "over it changes as the stroke moves it"),
        "push": lambda found: (f"a piston does not push and pull it: its "
                               f"push reaction is {found} (PushReaction)"),
        "sticky": lambda found: ("it is sticky, and would carry what stands "
                                 "beside it"),
        "unbreakable": lambda found: "no piston moves it: it is unbreakable",
        "arrival": lambda found: ARRIVAL[found][1],
    },
}


def _role(role) -> str:
    """``role`` if it is one of :data:`ROLES`, else the NBTError naming
    them."""
    if not isinstance(role, str) or role not in ROLES:
        raise NBTError(f"a casing's role is one of {', '.join(ROLES)}, not "
                       f"{role!r}")
    return role


def rows(role) -> tuple:
    """The keys of ``role``'s rows, in the order :func:`unfit` asks them."""
    return _ROWS[_role(role)]


#: What :func:`unfit` has answered, by name and properties: every role's
#: answer at once, in :data:`ROLES` order.
_MEMO: dict = {}


def _judge(state: BlockState) -> tuple:
    """For each of :data:`ROLES`, in order, the words of the first of its
    rows to apply to ``state``, or None. The roles share their rows'
    tests, so each test is asked at most once of a state, and the state's
    mechanics read once."""
    name, properties = state.name, state.properties
    found = mechanics(name, properties)
    asked: dict = {}
    answers = []
    for role in ROLES:
        answer = None
        for key in _ROWS[role]:
            if key in asked:
                given = asked[key]
            else:
                given = asked[key] = _TESTS[key](name, properties, state,
                                                 found)
            if given:
                if key == "changed":
                    answer = CHANGED[given].format(what=_WHAT[role])
                else:
                    answer = _WORDS[role][key](given)
                break
        answers.append(answer)
    return tuple(answers)


def unfit(state, role) -> str | None:
    """Why ``state``, a complete canonical
    :class:`~heaton_voxel.blocks.BlockState`, cannot play ``role``, or None:
    the words of the first of the role's rows (:func:`rows`) that applies.
    A role that is none of :data:`ROLES` is an ``NBTError`` naming them,
    whatever ``state`` is. Memoized by name and properties, every role's
    answer worked out at the first call for any."""
    role = _role(role)
    key = (state.name, tuple(sorted(state.properties.items())))
    answers = _MEMO.get(key)
    if answers is None:
        answers = _MEMO[key] = _judge(state)
    return answers[_INDEX[role]]


def _settled(state: BlockState) -> BlockState:
    """``state`` less the properties a block update derives, which a
    circuit settles: so two spellings of one block are one casing."""
    skip = _derived(state.name)
    return BlockState(state.name, {key: value for key, value
                                   in state.properties.items()
                                   if key not in skip})


def _pair(given) -> bool:
    """Whether ``given`` is a block named as ``(name, properties)``: a
    tuple of two, its name text and its properties None or what ``dict``
    reads. Any other tuple -- ``("minecraft:stone",)``, one of three, a
    name that is no text, properties that are no mapping -- is no block,
    and :func:`keep` refuses it in its own words rather than letting the
    parser's unpacking say it."""
    if not isinstance(given, tuple) or len(given) != 2:
        return False
    name, properties = given
    if not isinstance(name, str):
        return False
    try:
        dict(properties or {})
    except (TypeError, ValueError):
        return False
    return True


def _held(block, role, rule, argument, probe, refused) -> BlockState:
    """One block held to ``role`` as :func:`keep` holds it: the game has it,
    it fits the role and it is a plain block; kept as its canonical state
    less its derived properties. ``refused(written, why)`` words the
    refusal."""
    from .parts import Part

    given = check_state(block)
    written = given.canonical()
    why = unfit(written, role)
    if why is not None:
        raise NBTError(refused(written, why))
    try:
        # The role itself is held above by unfit, so the refusal is the
        # role's own words; Part.block, marked in the role, asks whether
        # the block is a plain one.
        Part.block(probe, given, casing=role)
    except NBTError as error:
        raise NBTError(refused(written, str(error))) from None
    return _settled(written)


def keep(casing, role, *, rule, stands, probe=(0, -1, 0),
         argument="casing") -> BlockState | Mix:
    """``casing`` as ``rule`` keeps it in ``role``, or the refusal saying
    why it cannot: what a rule's constructor calls.

    ``casing`` is a block named at the call -- an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)`` --
    a :class:`~heaton_voxel.craft.style.Material`, kept as its block form,
    or a :class:`~heaton_voxel.craft.style.Mix`, every entry held as a block
    is and the Mix itself kept. A block must be one the game has
    (:func:`~heaton_voxel.craft.blockinfo.check_state`), fit to play the
    role (:func:`unfit`) and a plain block (``Part.block`` at ``probe``),
    and is kept as its canonical state less the properties a block update
    derives. ``stands`` says, in the rule's words, what stands on the
    casing; ``argument`` is the name the rule takes it by, so the words of
    a refusal, ``{rule} refuses {argument}={written}: {why}``, name the
    argument the caller gave."""
    role = _role(role)
    if casing is FROM_PALETTE:
        raise TypeError(f"{rule}'s {argument} is named at the call, not read "
                        f"from a Builder's palette: a machine has no material "
                        f"default, so pass the block's id")
    if casing is None:
        raise TypeError(f"{rule}'s {argument} is None, which names no block: "
                        f"name the block {stands}, as "
                        f"{argument}='minecraft:stone'")
    if isinstance(casing, Material):
        casing = casing.form("block")
    if isinstance(casing, Mix):
        mix = casing
        for block, _ in mix.entries:
            _held(block, role, rule, argument, probe,
                  lambda written, why: (f"{rule} refuses {argument}={mix!r}: "
                                        f"its entry {written}: {why}"))
        return mix
    if not (isinstance(casing, (str, BlockState)) or _pair(casing)):
        refuse_many(casing)
        raise TypeError(f"{rule}'s {argument} is a block -- an id, a "
                        f"BlockState or (name, properties) -- a Mix of them "
                        f"or a Material, not {casing!r}")
    return _held(casing, role, rule, argument, probe,
                 lambda written, why: (f"{rule} refuses {argument}={written}: "
                                       f"{why}"))


def at_cell(kept, cell) -> BlockState:
    """The block of one casing cell standing at the world cell ``cell``:
    ``kept`` where it is a :class:`~heaton_voxel.blocks.BlockState`; for a
    :class:`~heaton_voxel.craft.style.Mix`, its pick at ``cell``, read by
    :func:`~heaton_voxel.craft.blockinfo.check_state`, canonical, less its
    derived properties. The pick is in the rule's own terms, and the
    circuit's frame turns it, as ``Builder.framed`` turns a Mix's pick."""
    if isinstance(kept, Mix):
        return _settled(check_state(kept.pick(*cell)).canonical())
    return kept


def cross_of(kept, role) -> BlockState | None:
    """The second member of ``kept``'s casing class a rule's cross-run
    stands on: the first state of ``casing_members(kept)``, in its sorted
    order, that is not ``kept``'s own canonical state, fits ``role``
    (:func:`unfit`) and that ``Part.block`` takes, less its derived
    properties, each member asked of ``Part.block`` as it is kept, so a
    block whose connections or shape a block update derives (a fence, a
    wall, a pane, a stair) has its cross as any other. None for a
    :class:`~heaton_voxel.craft.style.Mix`, which has no one class, and for
    a class with no such other member. It reads
    the registry (``casing_members``), so it is a call a rule's ``cases()``
    makes, not a check to make per cell.

    **A member is a state, so a cross may be ``kept``'s own block in
    another state**, where that state comes first in the class:
    ``black_glazed_terracotta[facing=east]`` crosses to
    ``black_glazed_terracotta[facing=north]`` (its class is the sixteen
    glazed terracottas in four facings), while ``flower_pot`` crosses to
    ``potted_acacia_sapling``, another block of its Java class
    (``FlowerPotBlock``), as stone crosses to andesite. Either one is
    member enough. The class is ``casing_class``: equality in every
    generated record, and so in the Java classes a block is made of. It is
    not equality of ids. And this function opens nothing: a class opens in
    ``proven.CLASSES`` where two passing pins of it did the same thing in
    every frame, whichever blocks those pins name. The member is, by
    design, the first other state in sorted order that fits the role, so
    this function picks no other. A cross
    of one block's two states still runs a layout the facts cannot tell
    from the first, which is all an open class claims. What it does not do
    is change the id, and so it never shows the game ignoring an id or a
    tag the records leave out. Neither does stone's cross for any third
    member of the class, which is the "does not show the facts are
    complete" an open class already carries. In phase 3 every class the
    probe opens is stone's, whose cross, andesite, is another block."""
    role = _role(role)
    if isinstance(kept, Mix):
        return None
    from .circuit import casing_members
    from .parts import Part

    own = check_state(kept).canonical()
    mine = _settled(own)
    for member in casing_members(own):
        # A member is asked as the circuit would hold it, less what a block
        # update derives: so another spelling of kept's own block is no
        # cross, and a fence, wall, pane or stair is not refused for
        # naming its connections.
        settled = _settled(member)
        if settled == mine or unfit(member, role) is not None:
            continue
        try:
            Part.block((0, 0, 0), settled)
        except NBTError:
            continue
        return settled
    return None
