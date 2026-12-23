"""A painting as an occupant: :meth:`~heaton_voxel.craft.contents.Occupant.
painting`, read back, judged by the machine writer, and asked of the game.

What holds with no game: the value and its refusals, its canonical text,
its placement -- the ``Pos``, ``Rotation``, ``facing`` and ``block_pos``
the game computes, worked out here from ``Painting.calculateBoundingBox``
and ``HangingEntity.setDirection`` (javap, 26.3) rather than copied from
the code -- the corpus's 32 painting cases, the probe's template rule for
a kind that is never empty of its intent, and a painting written and read
back over a stand-in table (``StandInTests``), whose template is this
file's guess at the game's and holds only the composition. The writer's
painting check: the block behind it (:func:`mixin._unhung`), a fence
rising into it, other hanging entities, the border, the occupancy
check refusing an unsupported painting before anything is written, and
the read-back naming one whose block was taken out after
(``ReadBackTests``). A painting stored in a layout, as the case compiler
reads it (``LayoutTests``). What the game said (``GameTests``) holds once ``tools/probe_contents.py`` has
vendored the painting cases, and skips until then.

Where a test pins one of this library's own texts -- ``canonical()``,
``describe()``, a refusal's words -- its docstring says so.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from fixtures import contents_cases  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import contents, contents_facts  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import mixin, standing, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.contents import (  # noqa: E402
    ENTITY_KINDS,
    PAINTING_VARIANTS,
    Occupant,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_DOUBLE,
    TAG_FLOAT,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagFloat,
    TagIntArray,
    TagList,
    TagString,
)
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import WorldBorder  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

PAINTING = "minecraft:painting"
NEWEST = 5141
OLDER = 4903
SIDES = ("north", "south", "west", "east")
OPPOSITE = {"north": "south", "south": "north", "west": "east",
            "east": "west"}
#: ``Direction.get2DDataValue`` (javap, 26.3).
TWO_D = {"south": 0, "west": 1, "north": 2, "east": 3}
#: ``Direction.getNormal``.
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
          "east": (1, 0, 0)}
#: The eight variants one block square in 26.3's vanilla pack
#: (``data/minecraft/painting_variant/``, width and height 1), named here
#: as their paths so the test reads no list of the code's.
ONE_SQUARE = ("alban", "aztec", "aztec2", "bomb", "kebab", "meditative",
              "plant", "wasteland")
CELL = (3, 64, -5)

#: This file's guess at the game's empty painting less its placement and
#: variant, shaped as the generated table's frames are: what the stand-in
#: composes over. The game's own is ``GameTests``'.
GUESSED = ('{Air:300s,Fire:0s,Invulnerable:0b,Motion:[0.0d,0.0d,0.0d],'
           'OnGround:0b,PortalCooldown:0,fall_distance:0.0d,'
           'id:"minecraft:painting"}')


def raised(call):
    """The exception ``call`` raises, or a failure that it raised none."""
    try:
        call()
    except Exception as error:  # noqa: BLE001 - the error is what is asked
        return error
    raise AssertionError(f"{call} raised nothing")


def game_pos(cell, on: str) -> tuple:
    """``Painting.calculateBoundingBox``'s center for a painting one block
    square hung on the ``on`` side of ``cell``: ``Vec3.atCenterOf(cell)``
    moved ``-0.46875`` along the way it faces, the side opposite ``on``,
    and no further, since an odd side is offset by 0 (javap, 26.3)."""
    facing = OPPOSITE[on]
    return tuple(c + 0.5 - 0.46875 * n for c, n in zip(cell, NORMAL[facing]))


def stand_in():
    """The generated contents table with :data:`GUESSED` as the painting's
    template at :data:`NEWEST`, every other answer its own."""
    def entity_empty(kind, data_version):
        if kind == PAINTING and data_version == NEWEST:
            return parse_snbt(GUESSED)
        return contents_facts.entity_empty(kind, data_version)

    table = types.SimpleNamespace(**{
        name: getattr(contents_facts, name) for name in dir(contents_facts)
        if not name.startswith("__")})
    table.entity_empty = entity_empty
    table.ENTITY_VERSIONS = (NEWEST,)
    return table


def _load_probe():
    tools = os.path.join(_ROOT, "tools")
    sys.path.insert(0, tools)
    try:
        return importlib.import_module("probe_contents")
    finally:
        sys.path.remove(tools)


class ValueTests(unittest.TestCase):
    """The value itself, with no game."""

    def test_each_one_square_variant_is_a_painting_by_its_id_or_name(self):
        self.assertEqual(PAINTING_VARIANTS,
                         tuple(f"minecraft:{name}" for name in ONE_SQUARE))
        for name in ONE_SQUARE:
            for spelled in (name, f"minecraft:{name}"):
                painting = Occupant.painting(spelled, on="north")
                self.assertEqual(painting.kind, PAINTING)
                self.assertEqual(painting.variant, f"minecraft:{name}")
        self.assertIn(PAINTING, ENTITY_KINDS)
        self.assertEqual(stock.PAINTING, PAINTING)

    def test_it_hangs_on_a_side_of_the_compass_facing_away(self):
        for on in SIDES:
            painting = Occupant.painting("kebab", on=on)
            self.assertEqual((painting.on, painting.facing, painting.hangs),
                             (on, OPPOSITE[on], True))
            self.assertIsNone(painting.slots)
            self.assertIsNone(painting.signal())
            self.assertFalse(painting.raw)

    def test_a_variant_larger_than_a_block_or_no_variant_is_refused(self):
        """The refusal's words are this library's own, pinned in part."""
        for variant in ("wither", "minecraft:pool", "minecraft:donkey_kong",
                        "minecraft:kebab2", ""):
            error = raised(lambda variant=variant: Occupant.painting(
                variant, on="north"))
            self.assertIsInstance(error, NBTError)
            self.assertIn("one block square", str(error))
        for variant in (None, 3, b"kebab"):
            self.assertIsInstance(raised(lambda variant=variant: Occupant.painting(
                variant, on="north")), TypeError)

    def test_a_painting_on_a_floor_a_ceiling_or_no_side_is_refused(self):
        for on in ("up", "down", "North", "", None):
            error = raised(lambda on=on: Occupant.painting("kebab", on=on))
            self.assertIsInstance(error, NBTError)
            self.assertIn("north, south, west, east", str(error))

    def test_its_canonical_text_carries_the_variant_and_the_layout_its_side(self):
        """``canonical()`` and ``describe()`` are this library's own words;
        the side travels in a layout line's own ``on`` field."""
        painting = Occupant.painting("kebab", on="south")
        self.assertEqual(painting.canonical(), '{variant:"minecraft:kebab"}')
        self.assertEqual(to_snbt(painting.intent()), '{variant:"minecraft:kebab"}')
        self.assertEqual(painting.describe(),
                         "painting of minecraft:kebab hung on the block to "
                         "its south")
        self.assertEqual(repr(painting),
                         "Occupant.painting('minecraft:kebab', on='south')")

    def test_it_is_equal_hashable_copied_and_pickled_by_what_it_is(self):
        a = Occupant.painting("kebab", on="south")
        b = Occupant.painting("minecraft:kebab", on="south")
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        self.assertNotEqual(a, Occupant.painting("kebab", on="north"))
        self.assertNotEqual(a, Occupant.painting("plant", on="south"))
        self.assertNotEqual(a, Occupant.item_frame(on="south"))
        self.assertIs(copy.copy(a), a)
        self.assertIs(copy.deepcopy(a), a)
        self.assertEqual(pickle.loads(pickle.dumps(a)), a)

    def test_turned_it_keeps_its_variant(self):
        painting = Occupant.painting("aztec", on="west")
        for on in SIDES:
            turned = painting.with_on(on)
            self.assertEqual((turned.variant, turned.on), ("minecraft:aztec", on))

    def test_its_placement_is_what_the_game_computes(self):
        """``Pos`` the box's center, ``Rotation`` the 2D value times 90 and
        no pitch, ``facing`` the 2D value as a byte, ``block_pos`` its cell
        (``Painting``, ``HangingEntity.setDirection``,
        ``Direction.LEGACY_ID_CODEC_2D``; javap, 26.3)."""
        for on in SIDES:
            facing = OPPOSITE[on]
            placed = Occupant.painting("bomb", on=on).placement(
                CELL, uuid=(9, 10, 11, 12))
            self.assertEqual(sorted(placed),
                             ["Pos", "Rotation", "UUID", "block_pos", "facing"])
            pos = placed["Pos"]
            self.assertEqual((type(pos), pos.element_type), (TagList, TAG_DOUBLE))
            self.assertEqual(tuple(float(axis) for axis in pos), game_pos(CELL, on))
            rotation = placed["Rotation"]
            self.assertEqual(rotation.element_type, TAG_FLOAT)
            self.assertEqual([float(angle) for angle in rotation],
                             [TWO_D[facing] * 90.0, 0.0])
            self.assertIsInstance(placed["facing"], TagByte)
            self.assertEqual(int(placed["facing"]), TWO_D[facing])
            self.assertEqual(list(placed["block_pos"]), list(CELL))
            self.assertEqual(list(placed["UUID"]), [9, 10, 11, 12])


class StandInTests(unittest.TestCase):
    """Written and read back over :func:`stand_in`: the composition of the
    template, the placement and the variant, and what the reader compares,
    whatever the game's own template turns out to be."""

    def test_written_it_is_the_template_laid_with_its_placement_and_variant(self):
        facts = stand_in()
        for on in SIDES:
            painting = Occupant.painting("plant", on=on)
            written = painting.nbt(NEWEST, cell=CELL, uuid=(9, 10, 11, 12),
                                   facts=facts)
            expected = parse_snbt(GUESSED)
            expected.update(painting.placement(CELL, uuid=(9, 10, 11, 12)))
            expected["variant"] = TagString("minecraft:plant")
            self.assertEqual(to_snbt(written), to_snbt(expected))

    def test_read_back_it_is_the_painting_written_where_it_hangs(self):
        facts = stand_in()
        for name in ONE_SQUARE:
            for on in SIDES:
                painting = Occupant.painting(name, on=on)
                written = painting.nbt(NEWEST, cell=CELL, uuid=(1, 2, 3, 4),
                                       facts=facts)
                placed = Occupant.read(written, NEWEST, facts=facts)
                self.assertEqual((placed.occupant, placed.cell, placed.uuid),
                                 (painting, CELL, (1, 2, 3, 4)))
                self.assertFalse(placed.occupant.raw)

    def test_rotation_motion_and_a_pos_the_game_resets_are_play(self):
        """The game sets the yaw and ``Pos`` from ``facing`` and
        ``block_pos`` as it loads a painting, and a painting does not move:
        none of the three is compared."""
        facts = stand_in()
        painting = Occupant.painting("kebab", on="east")
        written = painting.nbt(NEWEST, cell=CELL, facts=facts)
        written["Rotation"] = TagList([TagFloat(12.5), TagFloat(-3.0)], TAG_FLOAT)
        written["Motion"] = TagList([TagDouble(0.25), TagDouble(0.0),
                                     TagDouble(-1.0)], TAG_DOUBLE)
        written["Pos"] = TagList([TagDouble(9.5), TagDouble(70.25),
                                  TagDouble(1.5)], TAG_DOUBLE)
        placed = Occupant.read(written, NEWEST, facts=facts)
        self.assertEqual((placed.occupant, placed.cell), (painting, CELL))

    def test_what_no_value_writes_reads_raw(self):
        facts = stand_in()
        painting = Occupant.painting("kebab", on="east")
        for key, value in (("facing", TagByte(4)), ("facing", TagByte(-1)),
                           ("variant", TagString("minecraft:pool")),
                           ("variant", TagString("minecraft:no_such")),
                           ("Invulnerable", TagByte(1))):
            written = painting.nbt(NEWEST, cell=CELL, facts=facts)
            written[key] = value
            with self.subTest(key=key, value=to_snbt(value)):
                self.assertTrue(Occupant.read(written, NEWEST,
                                              facts=facts).occupant.raw)
        far = painting.nbt(NEWEST, cell=CELL, facts=facts)
        far["Pos"] = TagList([TagDouble(40.5), TagDouble(64.5),
                              TagDouble(-4.5)], TAG_DOUBLE)
        self.assertTrue(Occupant.read(far, NEWEST, facts=facts).occupant.raw,
                        "a block_pos 16 or more from Pos is not taken")

    def test_it_is_written_only_at_a_dataversion_the_game_was_asked(self):
        """26.2 is refused: no painting was read from its game, nor any
        entity -- the words are this library's own, pinned in part."""
        painting = Occupant.painting("kebab", on="north")
        for facts in (stand_in(), None):
            error = raised(lambda facts=facts: painting.nbt(
                OLDER, cell=CELL, facts=facts))
            self.assertIsInstance(error, Refused)
            self.assertIn(f"a painting cannot be stored at DataVersion {OLDER}",
                          str(error))
        self.assertIsNone(contents.entity_version_fault(NEWEST, "a painting"))
        self.assertIsNotNone(contents.entity_version_fault(OLDER, "a painting"))


class CorpusTests(unittest.TestCase):
    """The corpus asks the game every painting a value writes."""

    def test_each_variant_on_each_side_is_a_case_at_its_cell(self):
        cases = {case.name: case for case in contents_cases.ENTITY_CASES
                 if case.name.startswith("painting.")}
        self.assertEqual(sorted(cases), sorted(
            f"painting.{name}.{on}" for name in ONE_SQUARE for on in SIDES))
        uuids = {case.uuid for case in contents_cases.ENTITY_CASES
                 if not case.name.startswith("painting.")}
        for name, case in cases.items():
            _, variant, on = name.split(".")
            self.assertEqual(case.make(), Occupant.painting(variant, on=on))
            self.assertEqual(case.cell, CELL)
            self.assertNotIn(case.uuid, uuids)
            given = contents_cases.entity_given(case)
            self.assertEqual(str(given["id"]), PAINTING)
            self.assertEqual(str(given["variant"]), f"minecraft:{variant}")
            self.assertEqual(int(given["facing"]), TWO_D[OPPOSITE[on]])
            self.assertEqual(tuple(float(axis) for axis in given["Pos"]),
                             game_pos(CELL, on))
            self.assertEqual(list(given["block_pos"]), list(CELL))


class ProbeTemplateTests(unittest.TestCase):
    """The probe reads a painting's template off a case that holds its
    variant alone, less the variant, since no painting holds none."""

    @classmethod
    def setUpClass(cls):
        cls.probe = _load_probe()

    def answers(self, templates):
        """An entity sweep's answers: each case's given laid over the
        template ``templates`` names for its kind."""
        found = []
        for case in contents_cases.ENTITY_CASES:
            given = contents_cases.entity_given(case)
            laid = parse_snbt(templates[str(given["id"])])
            laid.update(given)
            text = to_snbt(laid)
            found.append({"name": case.name, "once": text, "twice": text,
                          "saved": True, "problems": [],
                          "signal": case.make().signal(), "error": None})
        return {"game": "26.4.1", "data_version": NEWEST, "protocol": 2,
                "bench": "ab" * 32, "answers": found}

    def templates(self):
        found = {kind: contents_facts._ENTITY_EMPTY.get((kind, NEWEST))
                 for kind in ENTITY_KINDS}
        found[PAINTING] = GUESSED
        return {kind: text for kind, text in found.items() if text is not None}

    def test_a_painting_with_its_variant_alone_is_an_empty_case(self):
        self.assertTrue(self.probe._empty_occupant(
            Occupant.painting("kebab", on="north")))
        self.assertFalse(self.probe._empty_occupant(
            Occupant.item_frame(contents.Stack("minecraft:stick"), on="north")))
        self.assertEqual(self.probe._template_keys(PAINTING),
                         ("Pos", "Rotation", "UUID", "block_pos", "facing",
                          "variant"))

    def test_its_template_is_its_save_less_placement_and_variant(self):
        templates = self.templates()
        if set(templates) != set(ENTITY_KINDS):
            self.skipTest("the generated table holds no empty entity of some "
                          "kind other than a painting")
        read = self.probe.entity_templates(self.answers(templates))
        self.assertEqual(read[PAINTING], to_snbt(parse_snbt(GUESSED)))

    def test_paintings_whose_saves_differ_beyond_variant_and_placement_are_refused(self):
        templates = self.templates()
        if set(templates) != set(ENTITY_KINDS):
            self.skipTest("the generated table holds no empty entity of some "
                          "kind other than a painting")
        entities = self.answers(templates)
        for answer in entities["answers"]:
            if answer["name"] == "painting.bomb.west":
                answer["once"] = answer["twice"] = answer["once"].replace(
                    "Invulnerable:0b", "Invulnerable:1b")
        faults = self.probe.entity_faults(
            types.SimpleNamespace(game="26.4.1", data_version=NEWEST), entities)
        self.assertTrue(any(fault.startswith(
            "C9: the empty cases of minecraft:painting give different "
            "templates") and "painting.bomb.west" in fault for fault in faults),
            faults)
        clean = self.probe.entity_faults(
            types.SimpleNamespace(game="26.4.1", data_version=NEWEST),
            self.answers(templates))
        self.assertFalse([fault for fault in clean if "painting" in fault],
                         clean)


def _state(name, **properties) -> BlockState:
    return BlockState(name, properties or None)


#: A machine's painting hung on the north side of (20, 64, 20), facing
#: south, its block behind it (20, 64, 19).
HUNG = (20, 64, 20)
BEHIND = (20, 64, 19)
#: The block a painting hung on the south side of :data:`HUNG` hangs on.
BEHIND_FRAME = (20, 64, 21)


class UnhungTests(unittest.TestCase):
    """:func:`mixin._unhung`: the block behind a painting must be solid,
    a repeater or a comparator (``HangingEntity.isSupportingBlock``, javap
    26.3). The fault's words are this library's own, pinned."""

    def faults(self, behind):
        cells = {} if behind is None else {BEHIND: behind}
        return mixin._unhung({HUNG: Occupant.painting("kebab", on="north")},
                             PlanView.of(cells))

    def test_a_solid_block_or_a_diode_bears_it(self):
        for state in (_state("minecraft:stone"), _state("minecraft:glass"),
                      _state("minecraft:oak_fence"),
                      _state("minecraft:repeater", facing="east"),
                      _state("minecraft:comparator", facing="north")):
            with self.subTest(state=str(state)):
                self.assertEqual(self.faults(state), [])

    def test_anything_else_or_nothing_does_not(self):
        for state in (None, _state("minecraft:torch"),
                      _state("minecraft:redstone_wire")):
            with self.subTest(state=str(state)):
                found = self.faults(state)
                self.assertEqual(len(found), 1, found)
                name = "minecraft:air" if state is None else state.name
                self.assertTrue(found[0].startswith(f"{BEHIND} holds {name}"),
                                found[0])
                self.assertTrue(found[0].endswith(
                    "and the machine's painting hung in (20, 64, 20) hangs on "
                    "it: the game drops a painting whose block behind it is "
                    "not solid, a repeater or a comparator "
                    "(HangingEntity.survives)"), found[0])
        unread = mixin._unhung({HUNG: Occupant.painting("kebab", on="north")},
                               PlanView.of({}, elsewhere=None))
        self.assertEqual(unread, [
            f"{BEHIND}: nothing to read there, where the machine's painting "
            f"hung in (20, 64, 20) hangs on it: the game drops a painting "
            f"whose block behind it is not solid, a repeater or a comparator "
            f"(HangingEntity.survives)"])

    def test_a_frame_or_a_cart_is_not_its_to_judge(self):
        self.assertEqual(mixin._unhung({HUNG: Occupant.item_frame(on="north"),
                                        (0, 64, 0): Occupant.minecart()},
                                       PlanView.of({})), [])

    def test_each_side_reads_its_own_block(self):
        for on in SIDES:
            behind = tuple(h + n for h, n in zip(HUNG, NORMAL[on]))
            painting = {HUNG: Occupant.painting("kebab", on=on)}
            self.assertEqual(mixin._unhung(painting, PlanView.of(
                {behind: _state("minecraft:stone")})), [])
            self.assertEqual(len(mixin._unhung(painting, PlanView.of({}))), 1)


class FramesMetTests(unittest.TestCase):
    """A fence rising into a painting's cell meets its box as it meets a
    frame's; the words name a painting."""

    def test_a_fence_arm_toward_the_wall_under_it_meets_it(self):
        under = (20, 63, 20)
        fence = _state("minecraft:oak_fence", north="true", east="false",
                       south="false", west="false", waterlogged="false")
        found = mixin._frames_met({HUNG: Occupant.painting("kebab", on="north")},
                                  PlanView.of({under: fence}))
        self.assertEqual(len(found), 1, found)
        self.assertIn("the game drops a painting a block's collision meets",
                      found[0])
        away = _state("minecraft:oak_fence", north="false", east="false",
                      south="true", west="false", waterlogged="false")
        self.assertEqual(mixin._frames_met(
            {HUNG: Occupant.painting("kebab", on="north")},
            PlanView.of({under: away, (20, 63, 21): _state("minecraft:stone")})),
            [])


class CrowdedTests(unittest.TestCase):
    """``canCoexist(false)``: a painting counts any other painting meeting
    its box, whichever way it faces, and a hanging entity facing its way."""

    claim = {HUNG}

    def world(self, ident, anchor, facing_key, byte, pos):
        stored = TagCompound({
            "id": TagString(ident),
            "Pos": TagList([TagDouble(axis) for axis in pos], TAG_DOUBLE),
            facing_key: TagByte(byte),
            "block_pos": TagIntArray(list(anchor))})
        if ident == PAINTING:
            stored["variant"] = TagString("minecraft:pool")
        return PlanView.of({}, entities=[stored])

    def painting_at(self, anchor, faces):
        pos = tuple(a + 0.5 - 0.46875 * n for a, n in zip(anchor, NORMAL[faces]))
        return self.world(PAINTING, anchor, "facing", TWO_D[faces], pos)

    def test_a_painting_across_or_alike_meets_it_and_one_opposite_does_not(self):
        """The machine's painting faces south against the north side of
        (20, 64, 20). A pool, two blocks by one, is a variant the check
        does not size, so one of the world's facing east or west hung by
        (20, 64, 19) or (20, 64, 21), or facing south hung by
        (21, 64, 20), is refused as one that may reach over the cell --
        by the game's geometry each of those only touches it, but a
        larger variant hung there would meet it; one facing north does
        not, only touching it whatever its size. A frame of the machine's
        facing south counts none facing across."""
        mine = {HUNG: Occupant.painting("kebab", on="north")}
        frame = {HUNG: Occupant.item_frame(on="north")}
        for anchor, faces, meets in (((20, 64, 19), "east", True),
                                     ((20, 64, 21), "west", True),
                                     ((21, 64, 20), "south", True),
                                     ((20, 64, 19), "north", False),
                                     ((20, 64, 21), "north", False)):
            view = self.painting_at(anchor, faces)
            with self.subTest(anchor=anchor, faces=faces):
                found = mixin._crowded(mine, self.claim, view)
                self.assertEqual(len(found), int(meets), found)
                if meets:
                    self.assertIn("each painting for another painting meeting "
                                  "it (HangingEntity.survives)", found[0])
                if faces != "south":
                    self.assertEqual(mixin._crowded(frame, self.claim, view), [])

    def test_a_painting_one_block_square_beside_it_only_touches_it(self):
        """A painting of the world's stored as a 1x1 variant covers the
        cell it hangs by alone: facing across in (20, 64, 19) or along the
        face in (21, 64, 20), it only touches the machine's painting and
        is not refused; hung by (20, 64, 20) itself, facing across, it
        meets it at a corner, and facing its way it covers it. (The claim
        here leaves (20, 64, 20) out, so the world's painting is read
        beside the machine rather than as standing in its cells.)"""
        mine = {HUNG: Occupant.painting("kebab", on="north")}
        for anchor, faces, meets in (((20, 64, 19), "east", False),
                                     ((20, 64, 21), "west", False),
                                     ((21, 64, 20), "south", False),
                                     (HUNG, "east", True),
                                     (HUNG, "south", True)):
            with self.subTest(anchor=anchor, faces=faces):
                pos = tuple(a + 0.5 - 0.46875 * n
                            for a, n in zip(anchor, NORMAL[faces]))
                stored = TagCompound({
                    "id": TagString(PAINTING),
                    "Pos": TagList([TagDouble(axis) for axis in pos],
                                   TAG_DOUBLE),
                    "facing": TagByte(TWO_D[faces]),
                    "block_pos": TagIntArray(list(anchor)),
                    "variant": TagString("minecraft:alban")})
                found = mixin._crowded(mine, {(20, 64, 21)},
                                       PlanView.of({}, entities=[stored]))
                self.assertEqual(len(found), int(meets), found)

    def test_a_frame_facing_its_way_in_its_cell_meets_it(self):
        mine = {HUNG: Occupant.painting("kebab", on="north")}
        claim = {(20, 64, 21)}
        same = self.world("minecraft:item_frame", HUNG, "Facing", 3,
                          (20.5, 64.5, 20.03125))
        found = mixin._crowded(mine, claim, same)
        self.assertEqual(len(found), 1, found)
        self.assertIn("the item frame or the machine's painting", found[0])
        across = self.world("minecraft:item_frame", HUNG, "Facing", 5,
                            (20.03125, 64.5, 20.5))
        self.assertEqual(mixin._crowded(mine, claim, across), [])


class BorderTests(unittest.TestCase):
    """The border meets a painting as it meets a frame, in a painting's
    words."""

    def test_a_painting_past_the_wall_is_named(self):
        painting = Occupant.painting("kebab", on="west")
        met = mixin._bordered({(29_999_984, 64, 0): painting}, WorldBorder())
        self.assertEqual(len(met), 1, met)
        self.assertIn("the machine's painting hung in (29999984, 64, 0)", met[0])
        self.assertIn("the game drops a painting that collision meets", met[0])
        self.assertEqual(mixin._bordered({(29_999_985, 64, 0): painting},
                                         WorldBorder()), [])


class StandingTests(unittest.TestCase):
    """A painting of the world's is read by its own 2D ``facing``."""

    def test_a_stored_painting_faces_by_its_own_byte(self):
        for faces, byte in TWO_D.items():
            tag = TagCompound({"facing": TagByte(byte), "Facing": TagByte(0)})
            self.assertEqual(standing._faces(tag, PAINTING), faces)
            self.assertEqual(standing._faces(tag), "down")
        self.assertIsNone(standing._faces(TagCompound({"facing": TagByte(4)}),
                                          PAINTING))

    def test_one_hung_as_its_rule_hangs_it_is_as_ruled(self):
        painting = Occupant.painting("kebab", on="north")
        tag = TagCompound({"facing": TagByte(TWO_D["south"]),
                           "block_pos": TagIntArray(list(HUNG))})
        being = standing._Being(PAINTING, (20.5, 64.5, 20.03125), HUNG, tag)
        self.assertTrue(standing._as_ruled(being, painting))
        tag["facing"] = TagByte(TWO_D["north"])
        self.assertFalse(standing._as_ruled(being, painting))


class OccupancyTests(MachineSceneCase):
    """The writer's check 9 refuses a painting with nothing to hang on
    before anything is written, and writes round one that has."""

    def occupancy(self, b, save, cells):
        return b._occupancy(cells, {}, {}, {}, {}, "machine 'gallery'",
                            dig=False, overwrite=False,
                            occupants={HUNG: Occupant.painting("kebab",
                                                               on="north")},
                            view=PlanView.over(save))

    def test_a_painting_over_air_is_refused_and_nothing_is_written(self):
        directory, save = self.scene()
        b = Builder(save)
        before = self.regions(directory)
        error = raised(lambda: self.occupancy(b, save, {}))
        self.assertIsInstance(error, Refused)
        self.assertEqual(error.faults, [
            f"{BEHIND} holds minecraft:air, and the machine's painting hung "
            f"in (20, 64, 20) hangs on it: the game drops a painting whose "
            f"block behind it is not solid, a repeater or a comparator "
            f"(HangingEntity.survives) -- move it, or move the machine"])
        self.assertTrue(str(error).startswith(
            "machine 'gallery' cannot be written: "), str(error))
        self.assertTrue(str(error).endswith(". Nothing was written"))
        save.save()
        self.assertEqual(self.regions(directory), before)

    def test_a_painting_on_the_machines_stone_is_written_round(self):
        directory, save = self.scene()
        b = Builder(save)
        occupied = self.occupancy(b, save, {BEHIND: _state("minecraft:stone")})
        self.assertEqual(occupied.writes, {BEHIND: _state("minecraft:stone")})
        self.assertEqual(occupied.occupants_written,
                         {HUNG: Occupant.painting("kebab", on="north")})


class ReadBackTests(MachineSceneCase):
    """The writer's read-back (``_machine_faults``, what ``finish()`` and a
    write's own check ask) holds a painting to the block behind it as check
    9 does. No part hangs a painting yet, so a frame machine is written and
    its rule's entity read as a painting hung where the frame hangs, on the
    machine's stone; the stone then taken out, the read-back names the
    painting it no longer bears. The fault's words are this library's own,
    pinned."""

    UNHUNG = (f"{BEHIND_FRAME} holds minecraft:air, and the machine's "
              f"painting hung in {HUNG} hangs on it: the game drops a "
              f"painting whose block behind it is not solid, a repeater or "
              f"a comparator (HangingEntity.survives)")

    def test_a_painting_whose_block_is_gone_is_named(self):
        directory, save = self.scene()
        b = Builder(save)
        circuit = Circuit([Part.block((0, 0, 1), "minecraft:stone"),
                           Part.frame((0, 0, 0), on="south")], name="hung")
        b.machine(circuit.at(20, 63, 20), proof="static")
        (record,) = b._machines
        painting = {HUNG: Occupant.painting("kebab", on="south")}
        with mock.patch.object(type(record.placed), "world_entities",
                               lambda self: dict(painting)):
            faults, _, _ = b._machine_faults(record, exact=False)
            self.assertNotIn(self.UNHUNG, faults)
            self.assertTrue(save.set_block(*BEHIND_FRAME, "minecraft:air"))
            faults, _, _ = b._machine_faults(record, exact=False)
        self.assertIn(self.UNHUNG, faults)


class LayoutTests(unittest.TestCase):
    """A painting stored in a layout, read as the case compiler reads it
    (``scenario._read_contents``, through ``schematic_digest``): its line
    in the layout text is ``entity``, its cell, its kind, the side it
    hangs on and its canonical text, so its variant and its side each move
    the pin; and stored at 26.2 it is refused, naming the DataVersion. The
    line's words are this library's own, pinned."""

    def layout(self, painting, data_version=NEWEST):
        from heaton_voxel.schem import Schematic
        layout = Schematic.new(1, 2, 2, data_version)
        for y in range(2):
            layout.set_block(0, y, 0, BlockState("minecraft:stone"))
        layout.entities.append(painting.nbt(NEWEST, cell=(0, 1, 1)))
        return layout

    def test_its_line_is_its_side_and_its_variant(self):
        from heaton_voxel.craft.build.machines import scenario
        from heaton_voxel.craft.build.machines.layout import (
            layout_digest, layout_text)
        painting = Occupant.painting("kebab", on="north")
        layout = self.layout(painting)
        cells = scenario.layout_cells(layout)
        anchors = [((0, 1, 1), f"{PAINTING} north {painting.canonical()}")]
        self.assertEqual(scenario.schematic_digest(layout),
                         layout_digest(cells, entities=anchors))
        self.assertEqual(layout_text(cells, entities=anchors).splitlines()[-1],
                         'entity 0 1 1 minecraft:painting north '
                         '{variant:"minecraft:kebab"}')
        pinned = scenario.schematic_digest(layout)
        for other in (Occupant.painting("alban", on="north"),
                      Occupant.painting("kebab", on="south")):
            with self.subTest(other=other.describe()):
                self.assertNotEqual(
                    scenario.schematic_digest(self.layout(other)), pinned)

    def test_one_stored_at_26_2_is_refused(self):
        from heaton_voxel.craft.build.machines import scenario
        layout = self.layout(Occupant.painting("kebab", on="north"), OLDER)
        error = raised(lambda: scenario.schematic_digest(layout))
        self.assertIsInstance(error, NBTError)
        self.assertIn(f"the entity at (0, 1, 1) is a painting stored at "
                      f"DataVersion {OLDER}", str(error))


class GameTests(unittest.TestCase):
    """What the game's test server kept of each painting case, once
    ``tools/probe_contents.py`` has vendored them: each saved exactly as
    its value writes it, read back as its value, and no comparator
    reading."""

    @classmethod
    def setUpClass(cls):
        if contents_facts.entity_empty(PAINTING, NEWEST) is None:
            raise unittest.SkipTest("tools/probe_contents.py has not vendored "
                                    "the painting cases yet")
        cls.fixture = contents_cases.read_contents()

    def test_each_case_is_saved_as_its_value_writes_it(self):
        cases = {case.name: case for case in contents_cases.ENTITY_CASES
                 if case.name.startswith("painting.")}
        answers = self.fixture.entities.cases
        for name, case in sorted(cases.items()):
            with self.subTest(case=name):
                answer = answers[name]
                painting = case.make()
                self.assertEqual(answer.kind, PAINTING)
                self.assertIsNone(answer.signal)
                written = painting.nbt(NEWEST, cell=case.cell, uuid=case.uuid)
                self.assertEqual(to_snbt(written), to_snbt(parse_snbt(answer.game)))
                placed = Occupant.read(parse_snbt(answer.game), NEWEST)
                self.assertEqual((placed.occupant, placed.cell, placed.uuid),
                                 (painting, case.cell, case.uuid))


if __name__ == "__main__":
    unittest.main()
