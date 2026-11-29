"""The casing roles (``craft.build.machines.casing``): the one home of a
casing's fitness, held to the generated facts over every state the game
has, and to the two rules' own checks as they stood before roles.

The oracles are the generated facts (``block_facts``, ``block_registry``)
and two frozen copies kept here of the checks the roles replace,
``LampSwitch``'s and ``HopperRun``'s ``_unfit`` as they stood at
``1eae6ce``: wherever a role says what one of them said, it must say it
word for word, so no refusal either rule made changes its words. The rows
the roles add, and the words of the ``leaf`` role, are this library's own
words, pinned here as words, not read as anything the game answered.

``KeepTests`` hold what a rule's constructor calls, ``keep``, row by row
of its table, in both rules' words and in a third argument's; ``MixTests``
a Mix kept whole, each entry held as a block is, and ``at_cell`` picking it
per cell. Their words are this library's own, pinned as words.
"""

from __future__ import annotations

import itertools
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem.structure import STRUCTURE_VOID
from heaton_voxel.craft.block_facts import (
    classes_of,
    facts,
    family_of,
    footing,
    holds_fluid,
    mechanics,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.blockinfo import check_state, falls
from heaton_voxel.craft.errors import IllegalBlock
from heaton_voxel.craft.build._common import _derived, _empty
from heaton_voxel.craft.build.machines import casing
from heaton_voxel.craft.build.machines.circuit import (casing_class,
                                                       casing_members)
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix

_STATES: list = []


def every_state() -> list:
    """Every state the game has, complete and canonical, built once."""
    if not _STATES:
        for name in sorted(BLOCK_IDS):
            domains = properties_of(name)
            keys = sorted(domains)
            for values in itertools.product(*(domains[key] for key in keys)):
                _STATES.append(BlockState(name, dict(zip(keys, values))))
    return _STATES


def state(text: str) -> BlockState:
    return check_state(text).canonical()


# --------------------------------------------------------------------------
# The frozen oracles: the two checks as they stood at 1eae6ce, verbatim
# --------------------------------------------------------------------------

def frozen_line_unfit(state: BlockState) -> str | None:
    """``amenities._unfit`` at ``1eae6ce``."""
    name, properties = state.name, state.properties
    if _empty(state) or name == STRUCTURE_VOID:
        return "it is nothing to stand dust on"
    if holds_fluid(name, properties):
        return "it holds fluid, which is nothing to stand dust on"
    found = mechanics(name, properties)
    if not found.dust & 1:
        return ("dust does not stand on it (RedstoneWireBlock.canSurviveOn: "
                "a sturdy top, or a hopper)")
    if not found.rigid:
        return "a repeater does not stand on it: its top is not rigid"
    if not facts(name, properties).holds("up"):
        return "a floor lever does not stand on it: it needs a full top"
    if found.source:
        return "it gives a signal of its own, which would power the line"
    family = family_of(name)
    if family is not None:
        return (f"it reads a signal ({family}), so powering the line would "
                f"change it")
    if found.block_entity:
        return "it holds a block entity"
    if falls(name):
        return "it falls where nothing holds it up"
    if found.random_ticks:
        return "it changes by itself (it takes random ticks)"
    return None


_FROZEN_WHERE = {
    "down": "the block under it", "up": "the block over it",
    "north": "the block to its north", "south": "the block to its south",
    "west": "the block to its west", "east": "the block to its east"}

_FROZEN_SET_BY_NEIGHBORS = {"north": "sides", "south": "sides",
                            "west": "sides", "east": "sides", "up": "sides",
                            "down": "sides", "distance": "distance"}

_FROZEN_CHANGED = {
    "AbstractBedBlock": ("it is one half of a bed, which the game takes "
                         "away without its other half beside it "
                         "(AbstractBedBlock.updateShape)"),
    "CoralBlock": ("it is live coral, which the game turns dead with no "
                   "water beside it (CoralBlock.updateShape schedules the "
                   "tick), and the run holds none"),
    "FrostedIceBlock": ("it melts when frosted ice beside it changes and "
                        "fewer than two stand beside it "
                        "(FrostedIceBlock.neighborChanged), as at either "
                        "end of the course"),
    "SpongeBlock": ("a change beside it makes it soak up any water near it "
                    "and turn wet (SpongeBlock.neighborChanged)"),
}


def _frozen_held_by(held) -> str:
    if isinstance(held, str):
        return (f"what holds it up is a rule the generated facts do not "
                f"model (block_facts.footing: {held.partition(':')[2]}), "
                f"and a casing must stand by itself, whatever stands round "
                f"it")
    where = " or ".join(_FROZEN_WHERE[side] for side, _ in held)
    return (f"it stands only where {where} holds it (block_facts.footing), "
            f"and a casing must stand by itself, whatever stands round it")


def frozen_course_unfit(state: BlockState) -> str | None:
    """``itemways._unfit`` at ``1eae6ce``."""
    name, properties = state.name, state.properties
    if _empty(state) or name == STRUCTURE_VOID:
        return "it is nothing for the run to stand on"
    if holds_fluid(name, properties):
        return "it holds fluid, which is nothing for the run to stand on"
    found = mechanics(name, properties)
    if found.source:
        return ("it gives a signal of its own, and a hopper it powers is "
                "locked (HopperBlock.checkPoweredState)")
    family = family_of(name)
    if family is not None:
        return (f"it reads a signal ({family}), so a signal reaching the "
                f"casing would change it")
    if found.block_entity:
        return "it holds a block entity"
    if falls(name):
        return "it falls where nothing holds it up"
    if found.random_ticks:
        return "it changes by itself (it takes random ticks)"
    held = footing(name, properties)
    if held != ():
        return _frozen_held_by(held)
    settled = _derived(name)
    neighbors = sorted({_FROZEN_SET_BY_NEIGHBORS[key] for key in properties
                        if key in _FROZEN_SET_BY_NEIGHBORS
                        and key not in settled})
    if neighbors:
        verb = "is" if neighbors == ["distance"] else "are"
        return (f"its {' and '.join(neighbors)} {verb} set by its neighbors "
                f"at a block update, which the circuit does not settle")
    if properties.get("snowy") == "true":
        return ("the block over it sets snowy (SnowyBlock.updateShape), and "
                "a hopper or a chest is no snow")
    for kind in classes_of(name):
        why = _FROZEN_CHANGED.get(kind)
        if why is not None:
            return why
    return None


# --------------------------------------------------------------------------
# Words shared by the witnesses
# --------------------------------------------------------------------------

_BLOCK_ENTITY = "it holds a block entity"
_FALLS = "it falls where nothing holds it up"
_RANDOM = "it changes by itself (it takes random ticks)"
_SIDES = ("its sides are set by its neighbors at a block update, which the "
          "circuit does not settle")
_CORAL = ("it is live coral, which the game turns dead with no water beside "
          "it (CoralBlock.updateShape schedules the tick), and {} holds none")
_TORCH = ("it stands only where the block under it holds it "
          "(block_facts.footing), and {}")

#: ``{role: ((key, state, words), ...)}``: one state a row, each the first
#: row of its role to apply to it, with the words that row says. ``line``'s
#: ``rigid`` has none: over the game's states a top dust stands on is a
#: rigid one, as ``LampSwitch``'s check said (the sweep holds it).
WITNESSES = {
    "line": (
        ("nothing", "minecraft:air", "it is nothing to stand dust on"),
        ("fluid", "minecraft:water",
         "it holds fluid, which is nothing to stand dust on"),
        ("dust", "minecraft:oak_slab[type=bottom]",
         "dust does not stand on it (RedstoneWireBlock.canSurviveOn: a "
         "sturdy top, or a hopper)"),
        ("full_top", "minecraft:hopper",
         "a floor lever does not stand on it: it needs a full top"),
        ("source", "minecraft:redstone_block",
         "it gives a signal of its own, which would power the line"),
        ("reader", "minecraft:oak_trapdoor[half=top]",
         "it reads a signal (TrapDoorBlock), so powering the line would "
         "change it"),
        ("block_entity", "minecraft:barrel", _BLOCK_ENTITY),
        ("falls", "minecraft:sand", _FALLS),
        ("random_ticks", "minecraft:grass_block", _RANDOM),
        ("neighbors", "minecraft:mushroom_stem", _SIDES),
        ("snowy", "minecraft:podzol[snowy=true]",
         "the block over it sets snowy (SnowyBlock.updateShape), and nothing "
         "a line stands on it is snow"),
        ("changed", "minecraft:tube_coral_block", _CORAL.format("the line")),
    ),
    "course": (
        ("nothing", STRUCTURE_VOID, "it is nothing for the run to stand on"),
        ("fluid", "minecraft:water",
         "it holds fluid, which is nothing for the run to stand on"),
        ("source", "minecraft:redstone_block",
         "it gives a signal of its own, and a hopper it powers is locked "
         "(HopperBlock.checkPoweredState)"),
        ("reader", "minecraft:hopper",
         "it reads a signal (HopperBlock), so a signal reaching the casing "
         "would change it"),
        ("block_entity", "minecraft:chest", _BLOCK_ENTITY),
        ("falls", "minecraft:sand", _FALLS),
        ("random_ticks", "minecraft:grass_block", _RANDOM),
        ("footing", "minecraft:torch",
         _TORCH.format("a casing must stand by itself, whatever stands round "
                       "it")),
        ("neighbors", "minecraft:oak_leaves[distance=1,persistent=true]",
         "its distance is set by its neighbors at a block update, which the "
         "circuit does not settle"),
        ("snowy", "minecraft:podzol[snowy=true]",
         "the block over it sets snowy (SnowyBlock.updateShape), and a "
         "hopper or a chest is no snow"),
        ("changed", "minecraft:white_bed",
         "it is one half of a bed, which the game takes away without its "
         "other half beside it (AbstractBedBlock.updateShape)"),
    ),
    "leaf": (
        ("nothing", "minecraft:cave_air",
         "it is nothing for the stroke to move"),
        ("fluid", "minecraft:water",
         "it holds fluid, which is nothing for the stroke to move"),
        ("source", "minecraft:redstone_block",
         "it gives a signal of its own, which the stroke would carry with "
         "it"),
        ("reader", "minecraft:hopper",
         "it reads a signal (HopperBlock), so a signal reaching it would "
         "change it"),
        ("block_entity", "minecraft:chest", _BLOCK_ENTITY),
        ("falls", "minecraft:sand", _FALLS),
        ("random_ticks", "minecraft:grass_block", _RANDOM),
        ("footing", "minecraft:torch",
         _TORCH.format("what the stroke moves must stand by itself, wherever "
                       "it is moved")),
        ("neighbors", "minecraft:mushroom_stem",
         "its sides are set by its neighbors at a block update, which change "
         "as the stroke moves it"),
        ("snowy", "minecraft:podzol[snowy=true]",
         "the block over it sets snowy (SnowyBlock.updateShape), and what "
         "stands over it changes as the stroke moves it"),
        ("changed", "minecraft:tube_coral_block", _CORAL.format("the stroke")),
        ("push", "minecraft:obsidian",
         "a piston does not push and pull it: its push reaction is "
         "IMMOVEABLE (PushReaction)"),
        ("sticky", "minecraft:slime_block",
         "it is sticky, and would carry what stands beside it"),
        ("unbreakable", "minecraft:bedrock",
         "no piston moves it: it is unbreakable"),
        ("arrival", "minecraft:sniffer_egg",
         "a piston setting it down calls its onPlace, which schedules its "
         "hatching (SnifferEggBlock.onPlace), so it changes by itself once "
         "the stroke has moved it"),
    ),
}


class RoleTests(unittest.TestCase):
    """The vocabulary, each role's rows, and one witness a row."""

    def test_the_roles_are_three(self):
        self.assertEqual(casing.ROLES, ("line", "course", "leaf"))

    def test_each_role_asks_its_rows_in_order(self):
        course = ("nothing", "fluid", "source", "reader", "block_entity",
                  "falls", "random_ticks", "footing", "neighbors", "snowy",
                  "changed")
        self.assertEqual(casing.rows("line"), (
            "nothing", "fluid", "dust", "rigid", "full_top", "source",
            "reader", "block_entity", "falls", "random_ticks", "neighbors",
            "snowy", "changed"))
        self.assertEqual(casing.rows("course"), course)
        self.assertEqual(casing.rows("leaf"),
                         course + ("push", "sticky", "unbreakable",
                                   "arrival"))

    def test_a_role_outside_the_vocabulary_is_refused(self):
        words = "a casing's role is one of line, course, leaf, not {}"
        for role in ("floor", "Line", "", None, 1):
            with self.subTest(role=role):
                with self.assertRaises(NBTError) as caught:
                    casing.unfit(state("minecraft:stone"), role)
                self.assertEqual(str(caught.exception),
                                 words.format(repr(role)))
                with self.assertRaises(NBTError):
                    casing.rows(role)

    def test_stone_plays_every_role(self):
        for role in casing.ROLES:
            with self.subTest(role=role):
                self.assertIsNone(casing.unfit(state("minecraft:stone"), role))

    def test_each_row_has_a_witness_in_its_words(self):
        for role, witnesses in WITNESSES.items():
            keys = [key for key, _, _ in witnesses]
            expected = [key for key in casing.rows(role)
                        if not (role == "line" and key == "rigid")]
            self.assertEqual(keys, expected, role)
            for key, text, words in witnesses:
                with self.subTest(role=role, row=key, state=text):
                    self.assertEqual(casing.unfit(state(text), role), words)

    def test_the_rigid_row_says_what_the_lamp_switch_said(self):
        """No state of 26.3 reaches ``line``'s ``rigid`` row, so it is
        reached here by a stone whose top dust stands on and is not rigid,
        through the module's own memo-free judgment, and held to the frozen
        check's sentence under the same stand-in."""
        stone = state("minecraft:stone")
        real = mechanics(stone.name, stone.properties)
        self.assertTrue(real.dust & 1)
        stub = real._replace(rigid=False)
        words = "a repeater does not stand on it: its top is not rigid"
        with mock.patch.object(casing, "mechanics", lambda *a, **k: stub):
            self.assertEqual(casing._judge(stone)[casing.ROLES.index("line")],
                             words)
        with mock.patch(f"{__name__}.mechanics", lambda *a, **k: stub):
            self.assertEqual(frozen_line_unfit(stone), words)

    def test_the_other_witnesses_of_the_leaf_rows(self):
        for text, words in (
                ("minecraft:white_glazed_terracotta",
                 "a piston does not push and pull it: its push reaction is "
                 "PUSH (PushReaction)"),
                ("minecraft:honey_block",
                 "it is sticky, and would carry what stands beside it")):
            with self.subTest(state=text):
                self.assertEqual(casing.unfit(state(text), "leaf"), words)

    def test_leaf_refuses_what_its_onplace_changes_on_arrival(self):
        """A moving piston sets a block down with its ``onPlace`` called,
        which an offline write never does: ``leaf`` refuses the three
        blocks whose ``onPlace`` changes them, each by its own words, and
        ``course`` takes each, written once and never moved. A composter
        changes on arrival at level 7 alone."""
        for text, words in (
                ("minecraft:sniffer_egg[hatch=2]",
                 "a piston setting it down calls its onPlace, which "
                 "schedules its hatching (SnifferEggBlock.onPlace), so it "
                 "changes by itself once the stroke has moved it"),
                ("minecraft:composter[level=7]",
                 "a piston setting it down calls its onPlace, which at level "
                 "7 schedules the tick that fills it to level 8 "
                 "(ComposterBlock.onPlace)"),
                ("minecraft:wet_sponge",
                 "a piston setting it down calls its onPlace, which dries it "
                 "to a sponge where water evaporates, as in the nether "
                 "(WetSpongeBlock.onPlace)")):
            with self.subTest(state=text):
                self.assertEqual(casing.unfit(state(text), "leaf"), words)
                self.assertIsNone(casing.unfit(state(text), "course"))
        for level in ("0", "6", "8"):
            with self.subTest(level=level):
                self.assertIsNone(casing.unfit(
                    state(f"minecraft:composter[level={level}]"), "leaf"))

    def test_keep_asks_part_block_in_the_role_it_holds(self):
        # A block kept in a role is asked of Part.block marked in
        # that role, not merely as casing.
        from heaton_voxel.craft.build.machines.parts import Part
        for role in casing.ROLES:
            with self.subTest(role=role):
                with mock.patch.object(Part, "block",
                                       wraps=Part.block) as asked:
                    kept = casing.keep("minecraft:stone", role,
                                       rule="LampSwitch",
                                       stands="its line stands on")
                self.assertEqual(kept, state("minecraft:stone"))
                self.assertEqual(asked.call_count, 1)
                self.assertEqual(asked.call_args.kwargs, {"casing": role})


class SweepTests(unittest.TestCase):
    """Every state the game has, once a role."""

    def test_there_are_the_games_states(self):
        self.assertEqual(len(every_state()), 35723)

    def test_line_says_what_the_lamp_switch_said_and_refuses_twelve_more(self):
        """Wherever ``LampSwitch``'s own check refused, ``line`` refuses in
        its words; where it took a state, ``line`` takes it but for 219
        states of twelve blocks, each for the row named here."""
        newly: dict = {}
        counts: dict = {}
        for found in every_state():
            old = frozen_line_unfit(found)
            new = casing.unfit(found, "line")
            if old is not None:
                if new != old:
                    self.fail(f"{found}: line says {new!r}, LampSwitch said "
                              f"{old!r}")
            elif new is not None:
                newly.setdefault(found.name, set()).add(new)
                counts[found.name] = counts.get(found.name, 0) + 1
        sides = _SIDES
        distance = ("its distance is set by its neighbors at a block update, "
                    "which the circuit does not settle")
        coral = _CORAL.format("the line")
        expected = {
            "minecraft:brown_mushroom_block": (64, sides),
            "minecraft:red_mushroom_block": (64, sides),
            "minecraft:mushroom_stem": (64, sides),
            "minecraft:podzol": (
                1, "the block over it sets snowy (SnowyBlock.updateShape), "
                   "and nothing a line stands on it is snow"),
            "minecraft:brain_coral_block": (1, coral),
            "minecraft:bubble_coral_block": (1, coral),
            "minecraft:fire_coral_block": (1, coral),
            "minecraft:horn_coral_block": (1, coral),
            "minecraft:tube_coral_block": (1, coral),
            "minecraft:frosted_ice": (
                4, "it melts when frosted ice beside it changes and fewer "
                   "than two stand beside it "
                   "(FrostedIceBlock.neighborChanged), as at either end of "
                   "the course"),
            "minecraft:sponge": (
                1, "a change beside it makes it soak up any water near it "
                   "and turn wet (SpongeBlock.neighborChanged)"),
            "minecraft:scaffolding": (16, distance),
        }
        self.assertEqual(sorted(counts), sorted(expected))
        self.assertEqual(sum(counts.values()), 219)
        for name, (count, words) in expected.items():
            with self.subTest(block=name):
                self.assertEqual(counts[name], count)
                self.assertEqual(newly[name], {words})

    def test_course_says_what_the_hopper_run_said(self):
        for found in every_state():
            old = frozen_course_unfit(found)
            new = casing.unfit(found, "course")
            if new != old:
                self.fail(f"{found}: course says {new!r}, HopperRun said "
                          f"{old!r}")

    def test_line_takes_what_stands_on_soil_and_course_does_not(self):
        for text in ("minecraft:azalea", "minecraft:flowering_azalea"):
            with self.subTest(block=text):
                self.assertIsNone(casing.unfit(state(text), "line"))
                self.assertIsNotNone(casing.unfit(state(text), "course"))

    def test_leaf_takes_only_what_a_piston_moves_whole(self):
        taken = 0
        for found in every_state():
            if casing.unfit(found, "leaf") is not None:
                continue
            taken += 1
            got = mechanics(found.name, found.properties)
            if (got.push != "PUSH_PULL" or got.block_entity or got.sticky
                    or got.unbreakable):
                self.fail(f"leaf takes {found}, whose mechanics are {got}")
            self.assertIsNone(casing.unfit(found, "course"), str(found))
            for kind in classes_of(found.name):
                entry = casing.ARRIVAL.get(kind)
                if entry is not None and all(
                        found.properties.get(key) == value
                        for key, value in entry[0].items()):
                    self.fail(f"leaf takes {found}, which {kind}.onPlace "
                              f"changes as a piston sets it down")
        self.assertGreater(taken, 0)

    def test_the_leaf_refusals_read_off_the_mechanics(self):
        for text, key in (("minecraft:obsidian", "push"),
                          ("minecraft:white_glazed_terracotta", "push"),
                          ("minecraft:slime_block", "sticky"),
                          ("minecraft:honey_block", "sticky"),
                          ("minecraft:bedrock", "unbreakable")):
            with self.subTest(block=text):
                got = mechanics(text)
                if key == "push":
                    self.assertNotEqual(got.push, "PUSH_PULL")
                else:
                    self.assertTrue(getattr(got, key))
        self.assertEqual(mechanics("minecraft:obsidian").push, "IMMOVEABLE")
        self.assertEqual(mechanics("minecraft:white_glazed_terracotta").push,
                         "PUSH")
        # A chest is refused for its block entity before any piston's row:
        # it is pushed and pulled, as the game holds it.
        self.assertEqual(mechanics("minecraft:chest").push, "PUSH_PULL")
        self.assertEqual(casing.unfit(state("minecraft:chest"), "leaf"),
                         _BLOCK_ENTITY)

    def test_the_name_tables_still_name_what_the_game_has(self):
        """``CHANGED``, ``SET_BY_NEIGHBORS`` and ``ARRIVAL`` are read off the
        bytecode by name: one the registry no longer has -- a class, a
        property, or a value an ``ARRIVAL`` entry asks of one of the
        class's blocks -- fails here by name."""
        classes = set()
        keys = set()
        for name in BLOCK_IDS:
            classes.update(classes_of(name))
            keys.update(properties_of(name))
        for kind in casing.CHANGED:
            with self.subTest(changed=kind):
                self.assertIn(kind, classes)
        for key in casing.SET_BY_NEIGHBORS:
            with self.subTest(property=key):
                self.assertIn(key, keys)
        for kind, (needs, _) in casing.ARRIVAL.items():
            with self.subTest(arrival=kind):
                self.assertIn(kind, classes)
                blocks = [name for name in BLOCK_IDS
                          if kind in classes_of(name)]
                for key, value in needs.items():
                    self.assertTrue(any(
                        value in (properties_of(name) or {}).get(key, ())
                        for name in blocks), f"{kind}: {key}={value}")

    def test_a_coral_is_worded_for_each_role(self):
        self.assertIn("{what}", casing.CHANGED["CoralBlock"])
        self.assertEqual(set(casing.SET_BY_NEIGHBORS.values()),
                         {"sides", "distance"})


class CrossTests(unittest.TestCase):
    """The second member of a casing's class a cross-run stands on."""

    def test_stones_cross_is_andesite(self):
        for role in ("line", "course"):
            with self.subTest(role=role):
                found = casing.cross_of("minecraft:stone", role)
                self.assertEqual(found, BlockState("minecraft:andesite"))
                self.assertEqual(casing_class(found),
                                 casing_class("minecraft:stone"))
                self.assertIsNone(casing.unfit(found.canonical(), role))

    def test_the_cross_is_the_first_other_fit_member(self):
        members = casing_members("minecraft:stone")
        self.assertEqual(members[0], BlockState("minecraft:andesite"))
        self.assertIn(BlockState("minecraft:stone"), members)
        self.assertEqual(casing.cross_of(BlockState("minecraft:andesite"),
                                         "line"),
                         members[1])

    def test_a_class_of_one_has_no_cross(self):
        # Glowstone, found by a sweep of single-state blocks, fits every
        # role and is the only member of its class.
        self.assertEqual(casing_members("minecraft:glowstone"),
                         (BlockState("minecraft:glowstone"),))
        for role in casing.ROLES:
            with self.subTest(role=role):
                self.assertIsNone(casing.unfit(state("minecraft:glowstone"),
                                               role))
                self.assertIsNone(casing.cross_of("minecraft:glowstone",
                                                  role))

    def test_a_class_with_no_other_fit_member_has_no_cross(self):
        # Obsidian's class is obsidian and reinforced deepslate, which no
        # piston moves.
        self.assertEqual(len(casing_members("minecraft:obsidian")), 2)
        self.assertIsNone(casing.cross_of("minecraft:obsidian", "leaf"))
        self.assertEqual(casing.cross_of("minecraft:obsidian", "course"),
                         BlockState("minecraft:reinforced_deepslate"))

    def test_a_block_with_derived_properties_has_its_cross(self):
        """A fence or a stair is kept less what a block update derives,
        and its cross is too: another block, never another spelling of its
        own. (A wall is the same rule, left out for time: its class is
        read over every wall state the game has, about 0.7 s.)"""
        for text, cross in (
                ("minecraft:oak_fence",
                 "minecraft:acacia_fence[waterlogged=false]"),
                ("minecraft:oak_stairs",
                 "minecraft:acacia_stairs[facing=north,half=bottom,"
                 "waterlogged=false]")):
            kept = casing.keep(text, "course", rule="HopperRun",
                               stands="its hoppers and chest stand on")
            with self.subTest(block=text):
                found = casing.cross_of(kept, "course")
                self.assertEqual(found, check_state(cross))
                self.assertNotEqual(found.name, kept.name)
                self.assertEqual(casing_class(found), casing_class(kept))
                self.assertIsNone(casing.unfit(found.canonical(), "course"))

    def test_a_cross_may_be_its_own_block_in_another_state(self):
        """A member is a state, and the first other one may be the same
        block: black glazed terracotta facing east crosses to itself facing
        north, its class's next state, for the two roles that take it (a
        piston only pushes it, so ``leaf`` has none)."""
        kept = check_state("minecraft:black_glazed_terracotta[facing=east]")
        cross = check_state("minecraft:black_glazed_terracotta[facing=north]")
        self.assertEqual(casing_members(kept)[:2], (kept, cross))
        for role in ("line", "course"):
            with self.subTest(role=role):
                found = casing.cross_of(kept, role)
                self.assertEqual(found, cross)
                self.assertEqual(found.name, kept.name)
                self.assertEqual(casing_class(found), casing_class(kept))
        self.assertIsNone(casing.cross_of(kept, "leaf"))

    def test_a_cross_may_be_another_block_of_its_java_class(self):
        """An empty flower pot crosses to a potted acacia sapling: another
        id, the same ``FlowerPotBlock`` and the same facts, as stone
        crosses to andesite. ``line`` refuses both (dust does not stand on
        a pot)."""
        found = casing.cross_of("minecraft:flower_pot", "course")
        self.assertEqual(found, BlockState("minecraft:potted_acacia_sapling"))
        self.assertEqual(classes_of(found.name),
                         classes_of("minecraft:flower_pot"))
        self.assertEqual(casing_class(found),
                         casing_class("minecraft:flower_pot"))
        self.assertIsNone(casing.cross_of("minecraft:flower_pot", "line"))

    def test_a_mix_has_no_cross(self):
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        for role in casing.ROLES:
            with self.subTest(role=role):
                self.assertIsNone(casing.cross_of(mix, role))

    def test_a_role_outside_the_vocabulary_is_refused(self):
        with self.assertRaises(NBTError):
            casing.cross_of("minecraft:stone", "floor")


#: The two rules' calls of ``keep``, as each constructor makes it: the
#: rule, its role and what stands on its casing.
RULES = (("LampSwitch", "line", "its line stands on"),
         ("HopperRun", "course", "its hoppers and chest stand on"))


def kept(given, role="course", *, rule="HopperRun",
         stands="its hoppers and chest stand on", argument="casing"):
    return casing.keep(given, role, rule=rule, stands=stands,
                       argument=argument)


class KeepTests(unittest.TestCase):
    """``keep``, row by row of its table, in the rules' words."""

    def assertRefused(self, kind, given, words, **how):
        with self.assertRaises(kind) as caught:
            kept(given, **how)
        self.assertEqual(str(caught.exception), words)

    def test_a_palette_is_named_at_the_call(self):
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                self.assertRefused(
                    TypeError, FROM_PALETTE,
                    f"{rule}'s casing is named at the call, not read from a "
                    f"Builder's palette: a machine has no material default, "
                    f"so pass the block's id",
                    role=role, rule=rule, stands=stands)

    def test_none_names_no_block(self):
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                self.assertRefused(
                    TypeError, None,
                    f"{rule}'s casing is None, which names no block: name "
                    f"the block {stands}, as casing='minecraft:stone'",
                    role=role, rule=rule, stands=stands)

    def test_what_is_no_block_mix_or_material_is_refused(self):
        for given in (5, ["minecraft:stone", {}], {"minecraft:stone": 1},
                      1.5):
            for rule, role, stands in RULES:
                with self.subTest(given=given, rule=rule):
                    self.assertRefused(
                        TypeError, given,
                        f"{rule}'s casing is a block -- an id, a BlockState "
                        f"or (name, properties) -- a Mix of them or a "
                        f"Material, not {given!r}",
                        role=role, rule=rule, stands=stands)

    def test_a_tuple_that_is_no_name_and_properties_is_refused(self):
        """A tuple is a block only as ``(name, properties)``: one of one or
        three, a name that is no text or properties that are no mapping is
        refused in keep's words, never the parser's unpacking (hard rule
        6), for a rule's casing and the bridge's deck alike."""
        malformed = (("minecraft:stone",), (), ("minecraft:stone", {}, 1),
                     ("minecraft:stone", "x"), ("minecraft:stone", 5),
                     (None, {}), (b"minecraft:stone", {}))
        hows = [dict(role=role, rule=rule, stands=stands)
                for rule, role, stands in RULES]
        hows.append({"role": "leaf", "rule": "RetractableBridge",
                     "stands": "its deck rests on", "argument": "deck"})
        for given in malformed:
            for how in hows:
                argument = how.get("argument", "casing")
                with self.subTest(given=given, rule=how["rule"]):
                    self.assertRefused(
                        TypeError, given,
                        f"{how['rule']}'s {argument} is a block -- an id, a "
                        f"BlockState or (name, properties) -- a Mix of them "
                        f"or a Material, not {given!r}", **how)

    def test_text_the_parser_or_the_registry_refuses(self):
        with self.assertRaises(ValueError):
            kept("minecraft:stone[")
        with self.assertRaises(IllegalBlock) as caught:
            kept("minecraft:stoen")
        self.assertIn("minecraft:stone", caught.exception.suggestions)
        with self.assertRaises(IllegalBlock):
            kept("minecraft:stone[facing=north]")

    def test_a_block_is_kept_canonical_less_what_an_update_derives(self):
        """Two spellings of one block are one casing, and a fence's sides,
        which the circuit settles, are not kept: canonical, a bare fence
        names every side false, and a fence naming its sides is no plain
        block."""
        for given in ("minecraft:stone", BlockState("minecraft:stone"),
                      ("minecraft:stone", {}), ("minecraft:stone", None)):
            with self.subTest(given=given):
                self.assertEqual(kept(given), BlockState("minecraft:stone"))
        self.assertEqual(kept("minecraft:oak_slab[type=top]", "line",
                              rule="LampSwitch", stands="its line stands on"),
                         BlockState("minecraft:oak_slab",
                                    {"type": "top", "waterlogged": "false"}))
        for given in ("minecraft:oak_fence",
                      "minecraft:oak_fence[waterlogged=false]"):
            with self.subTest(given=given):
                self.assertEqual(kept(given),
                                 BlockState("minecraft:oak_fence",
                                            {"waterlogged": "false"}))
        with self.assertRaises(NBTError) as caught:
            kept("minecraft:oak_fence[north=true]")
        self.assertTrue(str(caught.exception).endswith(
            "it names north, which the circuit derives from its neighbors"),
            str(caught.exception))

    def test_a_block_unfit_for_the_role_is_refused_in_its_words(self):
        """The refusal is ``{rule} refuses {argument}={written}: {why}``,
        ``why`` the role's own (:func:`casing.unfit`)."""
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                self.assertRefused(
                    NBTError, "minecraft:sand",
                    f"{rule} refuses casing=minecraft:sand: it falls where "
                    f"nothing holds it up",
                    role=role, rule=rule, stands=stands)
        self.assertRefused(
            NBTError, "minecraft:oak_slab",
            "LampSwitch refuses casing=minecraft:oak_slab[type=bottom,"
            "waterlogged=false]: dust does not stand on it "
            "(RedstoneWireBlock.canSurviveOn: a sturdy top, or a hopper)",
            role="line", rule="LampSwitch", stands="its line stands on")
        self.assertEqual(kept("minecraft:oak_slab"),
                         BlockState("minecraft:oak_slab",
                                    {"type": "bottom",
                                     "waterlogged": "false"}))

    def test_the_role_is_asked_of_unfit_for_the_written_state(self):
        asked = []

        def stand_in(state, role):
            asked.append((str(state), role))
            return "a stand-in reason"

        with mock.patch.object(casing, "unfit", stand_in):
            self.assertRefused(
                NBTError, "minecraft:oak_slab[type=top]",
                "HopperRun refuses casing=minecraft:oak_slab[type=top,"
                "waterlogged=false]: a stand-in reason")
        self.assertEqual(asked, [("minecraft:oak_slab[type=top,"
                                  "waterlogged=false]", "course")])

    def test_a_block_part_block_refuses_is_refused_in_its_words(self):
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                self.assertRefused(
                    NBTError, "minecraft:slime_block",
                    f"{rule} refuses casing=minecraft:slime_block: "
                    f"Part.block takes a plain block -- casing, a carrier, "
                    f"a floor, glass -- and minecraft:slime_block is not "
                    f"one: use Part.slime",
                    role=role, rule=rule, stands=stands)

    def test_a_material_is_kept_as_its_block(self):
        self.assertEqual(kept(Material("minecraft:oak_slab")),
                         BlockState("minecraft:oak_planks"))
        self.assertEqual(kept(Material("minecraft:stone_bricks")),
                         kept("minecraft:stone_bricks"))
        self.assertRefused(
            NBTError, Material("minecraft:iron_bars"),
            "LampSwitch refuses casing=minecraft:iron_bars[east=false,"
            "north=false,south=false,waterlogged=false,west=false]: dust "
            "does not stand on it (RedstoneWireBlock.canSurviveOn: a sturdy "
            "top, or a hopper)",
            role="line", rule="LampSwitch", stands="its line stands on")

    def test_the_argument_names_what_the_caller_gave(self):
        """``argument=``: a rule taking a second casing, a deck, says
        ``deck=`` in every refusal that names the argument."""
        how = {"role": "leaf", "rule": "RetractableBridge",
               "stands": "its deck rests on", "argument": "deck"}
        self.assertRefused(
            TypeError, FROM_PALETTE,
            "RetractableBridge's deck is named at the call, not read from a "
            "Builder's palette: a machine has no material default, so pass "
            "the block's id", **how)
        self.assertRefused(
            TypeError, None,
            "RetractableBridge's deck is None, which names no block: name "
            "the block its deck rests on, as deck='minecraft:stone'", **how)
        self.assertRefused(
            TypeError, 5,
            "RetractableBridge's deck is a block -- an id, a BlockState or "
            "(name, properties) -- a Mix of them or a Material, not 5",
            **how)
        self.assertRefused(
            NBTError, "minecraft:obsidian",
            "RetractableBridge refuses deck=minecraft:obsidian: a piston "
            "does not push and pull it: its push reaction is IMMOVEABLE "
            "(PushReaction)", **how)
        mix = Mix([("minecraft:stone", 1), ("minecraft:obsidian", 1)])
        self.assertRefused(
            NBTError, mix,
            f"RetractableBridge refuses deck={mix!r}: its entry "
            f"minecraft:obsidian: a piston does not push and pull it: its "
            f"push reaction is IMMOVEABLE (PushReaction)", **how)
        self.assertEqual(kept("minecraft:stone", **how),
                         BlockState("minecraft:stone"))

    def test_a_role_outside_the_vocabulary_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            kept("minecraft:stone", "floor")
        self.assertEqual(str(caught.exception),
                         "a casing's role is one of line, course, leaf, not "
                         "'floor'")


class MixTests(unittest.TestCase):
    """A Mix kept whole, every entry held as a block is, and picked per
    cell."""

    MIX = Mix([("minecraft:stone", 1), ("minecraft:cobblestone", 1),
               ("minecraft:andesite", 1)])

    #: The cells a few picks are read at: a 4 x 2 x 4 box straddling the
    #: origin.
    CELLS = tuple(itertools.product(range(-2, 2), range(60, 62),
                                    range(-2, 2)))

    def test_a_mix_of_fit_blocks_is_kept_itself(self):
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                self.assertIs(casing.keep(self.MIX, role, rule=rule,
                                          stands=stands), self.MIX)

    def test_every_entry_is_held_and_a_refusal_names_the_entry(self):
        """The unfit entry is the last, so a check of the first alone
        takes the Mix."""
        mix = Mix([("minecraft:stone", 2), ("minecraft:cobblestone", 1),
                   ("minecraft:sand", 1)])
        for rule, role, stands in RULES:
            with self.subTest(rule=rule):
                with self.assertRaises(NBTError) as caught:
                    casing.keep(mix, role, rule=rule, stands=stands)
                self.assertEqual(
                    str(caught.exception),
                    f"{rule} refuses casing={mix!r}: its entry "
                    f"minecraft:sand: it falls where nothing holds it up")
        slime = Mix([("minecraft:stone", 1), ("minecraft:slime_block", 1)])
        with self.assertRaises(NBTError) as caught:
            kept(slime)
        self.assertEqual(
            str(caught.exception),
            f"HopperRun refuses casing={slime!r}: its entry "
            f"minecraft:slime_block: Part.block takes a plain block -- "
            f"casing, a carrier, a floor, glass -- and minecraft:slime_block "
            f"is not one: use Part.slime")
        with self.assertRaises(IllegalBlock):
            kept(Mix([("minecraft:stone", 1), ("minecraft:stoen", 1)]))

    def test_at_cell_is_the_mixs_pick_at_each_cell(self):
        picked = {cell: casing.at_cell(self.MIX, cell) for cell in self.CELLS}
        for cell, found in picked.items():
            with self.subTest(cell=cell):
                self.assertEqual(found, BlockState(self.MIX.pick(*cell)))
        # A second call answers the same, cell by cell, and the picks are
        # the Mix's three blocks, not one of them everywhere.
        self.assertEqual({cell: casing.at_cell(self.MIX, cell)
                          for cell in self.CELLS}, picked)
        self.assertEqual({str(found) for found in picked.values()},
                         {"minecraft:stone", "minecraft:cobblestone",
                          "minecraft:andesite"})

    def test_at_cell_reads_a_pick_canonical_less_what_an_update_derives(self):
        mix = Mix([("minecraft:oak_fence", 1),
                   ("minecraft:oak_slab[type=top]", 1)])
        self.assertIs(kept(mix), mix)
        answers = {casing.at_cell(mix, cell) for cell in self.CELLS}
        self.assertEqual(answers, {
            BlockState("minecraft:oak_fence", {"waterlogged": "false"}),
            BlockState("minecraft:oak_slab",
                       {"type": "top", "waterlogged": "false"})})

    def test_at_cell_of_a_block_is_the_block(self):
        stone = kept("minecraft:stone")
        for cell in self.CELLS[:3]:
            self.assertIs(casing.at_cell(stone, cell), stone)

    def test_a_part_is_still_one_exact_block(self):
        with self.assertRaises(TypeError):
            Part.block((0, -1, 0), self.MIX, casing="course")
        with self.assertRaises(TypeError):
            Part.block((0, -1, 0), Material("minecraft:stone"), casing=True)


if __name__ == "__main__":
    unittest.main()
