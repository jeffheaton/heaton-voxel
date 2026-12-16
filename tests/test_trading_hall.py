"""TradingHall: the catalog's "villager trading hall" -- a row of one-cell
stalls, a villager walled in behind its workstation in each, the cell over
the workstation its trading window (``craft/build/machines/halls.py``).

What it lays is written out here literally, as the prototype the game ran,
``later/group10/proto/halllay.py``'s ``hall(professions, twin=)`` on stone,
transcribed loop for loop a level down (the prototype's floor stood at
``y=0``, the rule's at ``up=-1``) -- never read back from the code under
test -- so a change to it, which reruns its family in the game, fails here
by name. The prototype spawned its villagers by a step; the rule holds them
in its layout, which is the one thing laid here that the prototype did not
lay. Nothing here reads a shipped verdict: the writer's tests write at
``proof="static"``.

* ``LayoutTests`` hold the rule's cells against the prototype for librarian
  rows of 1, 2, 3 and 8, the mixed three and the twelve -- 36, 59, 82 and
  197 blocks for the rows, ``23 n + 13`` -- its workstations, block
  entities and villagers, its ports, volume and tiles, and the twin
  differing in its one workstation alone.
* ``RefusalTests`` hold each refusal: the cleric naming the group's owner
  question 4, a word that is none of the twelve, no stall and 25, a casing
  that is a job site, a bed, a magma block or no full cube, a Mix, a
  Material and no block, and a type the game lacks.
* ``StandingTests`` lay the placed hall over the stone scene and ask the
  readers: block light 14 in each stall and 10 or more along the aisle, no
  spawnable cell in either, a walk from the doorstep reaching every stand
  and no villager's floor, and nothing the game will not keep.
* ``WriterTests`` hold ``Builder.machine``: a hall of two fletchers written
  at ``proof="static"`` with what is not judged named, and a hall of two
  farmers and one of two leatherworkers refused there in the writer's
  words, naming the missing rest rule, one of two librarians in andesite
  refused for its lectern, a signal source under no declared net, nothing
  written, a librarian row and the twelve of another type refused by every
  proof (the group's owner question 5), and the twin refused there only at its moved stall's stand.
* ``ScenarioTests`` hold ``stays`` and ``night`` step for step, the cases
  and their compile through the probe: 64 cases over the six samples.
* ``WordTests``, ``ValueTests``, and ``SourceTests``: the module spells no
  entity's or profession's id.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import AIR  # noqa: E402
from heaton_voxel.craft.build.machines import halls, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND, Port  # noqa: E402
from heaton_voxel.craft.build.machines.halls import TradingHall  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Plan,
    Present,
    Scenario,
    SetTime,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.contents import (  # noqa: E402
    PROFESSIONS,
    Contents,
    Occupant,
    profession_id,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    StepSpace,
    reachable,
    spawnable,
    unsupported,
)
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

STONE = "minecraft:stone"
GLOW = "minecraft:glowstone"
ANDESITE = "minecraft:andesite"
MIXED = ("librarian", "farmer", "fletcher")
TWELVE = ("librarian", "farmer", "fletcher", "cartographer", "toolsmith",
          "mason", "shepherd", "weaponsmith", "leatherworker", "fisherman",
          "armorer", "butcher")
VILLAGER = Occupant.villager().kind
PROF = "VillagerData.profession"

#: ``proto/halllay.py``'s ``WORK``, the workstation each profession wrote,
#: facing the aisle, north.
WORK = {
    "librarian": "minecraft:lectern[facing=north,has_book=false,powered=false]",
    "farmer": "minecraft:composter[level=0]",
    "fletcher": "minecraft:fletching_table",
    "cartographer": "minecraft:cartography_table",
    "toolsmith": "minecraft:smithing_table",
    "mason": "minecraft:stonecutter[facing=north]",
    "shepherd": "minecraft:loom[facing=north]",
    "weaponsmith": "minecraft:grindstone[face=floor,facing=north]",
    "leatherworker": "minecraft:cauldron",
    "fisherman": "minecraft:barrel[facing=up,open=false]",
    "armorer": "minecraft:blast_furnace[facing=north,lit=false]",
    "butcher": "minecraft:smoker[facing=north,lit=false]",
}

#: Where the hall stands in the stone scene: its floor course on the
#: scene's ground.
AT = (8, FLOOR, 8)


def hall(professions=("librarian",), **given) -> TradingHall:
    return TradingHall(professions, **given)


def prototype(professions, twin=None) -> dict:
    """``proto/halllay.py``'s ``hall(professions, twin=, casing=stone)``,
    transcribed loop for loop, a level down: ``{cell: state text}`` of
    every block it lays, air left out."""
    n = len(professions)
    width = 2 * n + 1
    cells = {}
    for x in range(width):
        for z in range(4):
            cells[(x, -1, z)] = STONE
        for z in (1, 2, 3):
            for y in (0, 1):
                cells[(x, y, z)] = STONE
            cells[(x, 2, z)] = STONE
    for i, profession in enumerate(professions):
        x = 2 * i + 1
        for cell in ((x, 0, 2), (x, 1, 2), (x, 1, 1)):
            del cells[cell]
        if twin == i:
            cells[(x, 0, 1)] = STONE
            cells[(x, 0, 0)] = WORK[profession]
        else:
            cells[(x, 0, 1)] = WORK[profession]
        cells[(x, 1, 3)] = GLOW
    return cells


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


SAMPLES = (("librarian",), ("librarian",) * 2, ("librarian",) * 3,
           ("librarian",) * 8, MIXED, TWELVE)


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for words in SAMPLES:
            made = hall(words)
            with self.subTest(words=words):
                self.assertEqual(texts(made.circuit()), prototype(words))
                self.assertEqual(texts(made.twin()),
                                 prototype(words, twin=len(words) // 2))

    def test_23_n_and_13_blocks_in_a_box_2_n_and_1_by_4_by_4(self):
        for n, blocks in ((1, 36), (2, 59), (3, 82), (8, 197), (12, 289)):
            made = hall(("librarian",) * n).circuit().at(0, 0, 0)
            with self.subTest(n=n):
                self.assertEqual(len(made.blocks), blocks)
                self.assertEqual(23 * n + 13, blocks)
                self.assertEqual(made.box(volume=False),
                                 ((0, 0, 0), (2 * n, 3, 3)))
        self.assertEqual(len(hall(MIXED).circuit().blocks), 82)
        self.assertEqual(len(hall(TWELVE).circuit().blocks), 289)

    def test_a_villager_a_stall_unemployed_of_its_type(self):
        for kind in ("plains", "taiga"):
            made = hall(MIXED, type=kind)
            with self.subTest(kind=kind):
                self.assertEqual(made.circuit().stalls,
                                 ((1, 0, 2), (3, 0, 2), (5, 0, 2)))
                self.assertEqual(made.stalls, made.circuit().stalls)
                self.assertEqual(dict(made.circuit().occupants),
                                 dict.fromkeys(made.stalls,
                                               Occupant.villager(kind)))
                self.assertEqual(made.type, f"minecraft:{kind}")

    def test_each_workstation_by_its_own_part_and_what_it_keeps(self):
        made = hall(TWELVE).circuit()
        kinds = {part.at: part.kind for part in made.parts}
        for i, word in enumerate(TWELVE):
            cell = (2 * i + 1, 0, 1)
            with self.subTest(word=word):
                self.assertEqual(str(made.blocks[cell]), WORK[word])
                want = {"librarian": "lectern", "fisherman": "barrel",
                        "armorer": "furnace",
                        "butcher": "furnace"}.get(word, "block")
                self.assertEqual(kinds[cell], want)
        held = dict(made.block_entities)
        self.assertEqual(held, {
            (1, 0, 1): Contents.empty("minecraft:lectern"),
            (19, 0, 1): Contents.empty("minecraft:barrel"),
            (21, 0, 1): Contents.empty("minecraft:blast_furnace"),
            (23, 0, 1): Contents.empty("minecraft:smoker")})

    def test_every_casing_cell_plays_the_role_course(self):
        made = hall(("librarian",) * 2).circuit()
        roles = set(made.roles.values())
        self.assertEqual(roles, {"course"})
        casing = {cell for cell, state in made.blocks.items()
                  if state.name == STONE}
        self.assertEqual(set(made.roles), casing)

    def test_its_volume_the_aisle_the_windows_and_over_each_villager(self):
        made = hall(("librarian",) * 2).circuit()
        want = {(x, y, 0): "access" for x in range(5) for y in (0, 1)}
        for x in (1, 3):
            want[(x, 1, 1)] = "access"
            want[(x, 1, 2)] = "access"
        self.assertEqual(dict(made.volume), want)
        twin = hall(MIXED).twin()
        self.assertNotIn((3, 0, 0), twin.volume)
        self.assertEqual(len(twin.volume), len(hall(MIXED).circuit().volume)
                         - 1)

    def test_a_hand_port_a_stall_its_stand_the_aisle_floor_before_it(self):
        made = hall(MIXED).circuit()
        self.assertEqual(dict(made.ports), {
            f"stall{i}": Port(f"stall{i}", (2 * i + 1, 0, 1), "up", HAND,
                              stand=(2 * i + 1, -1, 0))
            for i in range(3)})
        self.assertEqual(hall(MIXED).stands,
                         ((1, -1, 0), (3, -1, 0), (5, -1, 0)))
        self.assertEqual(made.nets, ())
        self.assertEqual(made.strokes, ())

    def test_a_row_of_one_profession_is_tiles_and_a_mixed_hall_none(self):
        for n in (1, 2, 3, 8):
            made = hall(("fletcher",) * n).circuit()
            with self.subTest(n=n):
                self.assertEqual(made.tiles.count, n)
                self.assertEqual(made.tiles.step, (2, 0, 0))
                self.assertEqual({cell[0] for cell in made.tiles.unit},
                                 {1, 2})
                self.assertEqual(made.tiles.tail, ())
        self.assertEqual(
            hall(("librarian",) * 5).circuit().tiling_digest(),
            hall(("librarian",) * 2).circuit().tiling_digest())
        self.assertIsNone(hall(MIXED).circuit().tiles)
        self.assertIsNone(hall(TWELVE).circuit().tiles)
        self.assertIsNone(hall(("librarian",) * 3).twin().tiles)

    def test_its_twin_differs_in_its_middle_workstation_alone(self):
        for words in (MIXED, ("librarian",) * 2, TWELVE):
            rule, twin = hall(words).circuit(), hall(words).twin()
            x = 2 * (len(words) // 2) + 1
            with self.subTest(words=words):
                differ = {cell for cell in set(rule.blocks) | set(twin.blocks)
                          if rule.blocks.get(cell) != twin.blocks.get(cell)}
                self.assertEqual(differ, {(x, 0, 1), (x, 0, 0)})
                self.assertEqual(twin.blocks[(x, 0, 1)].name, STONE)
                self.assertEqual(twin.blocks[(x, 0, 0)],
                                 rule.blocks[(x, 0, 1)])
                self.assertEqual(dict(twin.occupants), dict(rule.occupants))
                self.assertEqual(twin.name,
                                 "trading hall, its middle workstation in "
                                 "the aisle")

    def test_eight_frames_and_one_layout_digest(self):
        made = hall(MIXED)
        placed = {made.turned(Frame(AT, facing, mirrored=mirrored))
                  .placed_digest() for facing, mirrored in FRAMES}
        self.assertEqual(len(placed), 8)
        self.assertEqual({made.turned(Frame(AT, facing, mirrored=mirrored))
                          .layout_digest() for facing, mirrored in FRAMES},
                         {made.circuit().layout_digest()})


class RefusalTests(unittest.TestCase):

    def refused(self, words, *args, **given):
        with self.assertRaises(NBTError) as caught:
            TradingHall(*args, **given)
        self.assertEqual(str(caught.exception), words)

    def test_the_cleric_is_refused_naming_question_4(self):
        self.refused(
            "TradingHall refuses 'cleric': no part writes a brewing stand, "
            "the cleric's workstation, and its rest rule is a table and a "
            "sweep of its own (the group's owner question 4); a stall holds "
            "one of " + ", ".join(TWELVE), ("librarian", "cleric"))

    def test_a_word_that_is_none_of_the_twelve(self):
        for word in ("none", "nitwit", "minecraft:librarian", "Librarian"):
            with self.subTest(word=word):
                self.refused(
                    f"TradingHall refuses {word!r}: a stall holds one of "
                    f"the twelve professions {', '.join(TWELVE)}, each by "
                    f"its word", (word,))

    def test_no_stall_and_more_than_24(self):
        self.refused("TradingHall lays 1 stall or more, and its professions "
                     "name none", ())
        self.assertEqual(hall(("mason",) * 24).count, 24)
        self.refused("TradingHall lays 24 stalls at most, not 25: a choice, "
                     "since nothing in a stall reads the row's length -- lay "
                     "two halls", ("mason",) * 25)

    def test_professions_that_are_no_sequence_of_words(self):
        for given in ("librarian", b"librarian", 7, ("librarian", 3)):
            with self.subTest(given=given):
                with self.assertRaises(TypeError):
                    TradingHall(given)

    def test_a_casing_that_is_a_job_site(self):
        for casing in ("minecraft:fletching_table", "minecraft:lectern",
                       "minecraft:brewing_stand",
                       "minecraft:water_cauldron[level=3]",
                       "minecraft:cartography_table"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    hall(casing=casing)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    "TradingHall refuses casing=minecraft:"), words)
                self.assertTrue(words.endswith(
                    ": it is a job site, which a villager of the hall might "
                    "take in place of its own stall's workstation"), words)

    def test_a_casing_that_is_a_bed(self):
        with self.assertRaises(NBTError) as caught:
            hall(casing="minecraft:red_bed")
        self.assertIn(": it is a bed, which a villager of the hall would "
                      "claim as its home", str(caught.exception))

    def test_a_casing_that_burns_what_stands_on_it(self):
        self.refused("TradingHall refuses casing=minecraft:magma_block: it "
                     "burns what stands on it, and each villager stands on "
                     "the hall's floor", ("fletcher",),
                     casing="minecraft:magma_block")

    def test_a_casing_that_is_no_full_cube(self):
        for casing in ("minecraft:mud", "minecraft:soul_sand"):
            with self.subTest(casing=casing):
                self.refused(
                    f"TradingHall refuses casing={casing}: it is no full "
                    f"cube, and a stall's walls, roof and floor are full "
                    f"cubes, which keep a villager in and stand one",
                    ("librarian",), casing=casing)

    def test_a_casing_that_cannot_play_course_is_refused_by_name(self):
        for casing in ("minecraft:oak_leaves", "minecraft:redstone_block",
                       "minecraft:sand", "minecraft:oak_stairs"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    hall(casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"TradingHall refuses casing={casing}"),
                    str(caught.exception))

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    hall(casing=casing)

    def test_a_type_the_game_lacks(self):
        with self.assertRaises(NBTError):
            hall(type="tundra")

    def test_glass_and_andesite_are_casings(self):
        self.assertEqual(hall(casing="minecraft:glass").casing.name,
                         "minecraft:glass")
        self.assertEqual(hall(casing=ANDESITE).casing.name, ANDESITE)
        self.assertEqual(hall().casing.name, STONE)


class StandingTests(MachineSceneCase):
    """The placed hall laid over the stone scene as a plan, nothing
    written."""

    def laid(self, words, frame=None):
        _, save = self.scene()
        made = hall(words)
        placed = made.turned(frame or Frame(AT, "south"))
        return save, made, placed, dict(placed.world_cells())

    def test_light_14_in_each_stall_and_10_or_more_along_the_aisle(self):
        for words in (("librarian",) * 3, TWELVE):
            save, made, placed, cells = self.laid(words)
            low, high = placed.box()
            field = simulate_block_light(save, low, high, overlay=cells)
            with self.subTest(n=len(words)):
                for x, y, z in made.stalls:
                    feet = field.level(*placed.world_cell((x, y, z)))
                    head = field.level(*placed.world_cell((x, y + 1, z)))
                    self.assertEqual((feet, head), (13, 14))
                (x0, _, _), (x1, _, _) = made.aisle
                levels = [field.level(*placed.world_cell((x, y, 0)))
                          for x in range(x0, x1 + 1) for y in (0, 1)]
                self.assertGreaterEqual(min(levels), 10)

    def test_no_spawnable_cell_in_a_stall_or_the_aisle(self):
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            save, made, placed, cells = self.laid(TWELVE, frame)
            low, (x1, y1, z1) = placed.box()
            found = spawnable(save, low, (x1, y1 + 1, z1), overlay=cells)
            (a0, _, _), (a1, _, _) = made.aisle
            watched = {placed.world_cell((x, y, 0))
                       for x in range(a0, a1 + 1) for y in (0, 1)}
            for x, y, z in made.stalls:
                watched |= {placed.world_cell((x, y, z)),
                            placed.world_cell((x, y + 1, z))}
            with self.subTest(frame=frame):
                self.assertEqual(
                    [s for s in found if (s.x, s.y, s.z) in watched], [])

    def test_a_walk_from_the_aisle_reaches_every_stand_and_no_villager(self):
        for words in (MIXED, TWELVE):
            save, made, placed, cells = self.laid(words)
            rest = dict.fromkeys(placed.world_entities(), AIR)
            rest.update(cells)
            (x0, y0, z0), (x1, y1, z1) = placed.box()
            walked = reachable(StepSpace(save, overlay=rest),
                               placed.world_cell(made.DOORSTEP),
                               (x0 - 2, y0, z0 - 3), (x1 + 2, y1 + 2, z1),
                               allow_jump=False)
            with self.subTest(n=len(words)):
                for stand in made.stands:
                    self.assertIn(placed.world_cell(stand), walked.reached)
                for x, y, z in made.stalls:
                    self.assertNotIn(placed.world_cell((x, y - 1, z)),
                                     walked.reached)
                self.assertEqual(walked.stranded, frozenset())

    def test_nothing_it_lays_is_unsupported(self):
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            save, _, placed, cells = self.laid(TWELVE, frame)
            low, (x1, y1, z1) = placed.box()
            with self.subTest(frame=frame):
                self.assertEqual(unsupported(save, low, (x1, y1 + 1, z1),
                                             overlay=cells), [])


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over halls no game has run."""

    def write(self, words, **given):
        directory, save = self.scene()
        made = hall(words)
        placed = made.turned(Frame(AT, "south"))
        b = Builder(save)
        return directory, save, made, placed, b, given

    def test_two_fletchers_are_written_static_with_what_is_not_judged(self):
        _, save, made, placed, b, _ = self.write(("fletcher",) * 2)
        result = b.machine(placed, proof="static", dig=True,
                           doorstep=placed.world_cell(made.DOORSTEP))
        self.assertEqual(result.proof.level, "static", str(result.proof))
        self.assertEqual(result.written + result.already, 59)
        said = "\n".join(result.unjudged)
        self.assertIn("what each villager in its stall offers: no trade is "
                      "run", said)
        self.assertIn("the villagers taking their stalls' professions", said)
        self.assertIn("a baby zombie through any gap a block high among "
                      "them, its trading windows too", said)
        for cell in made.workstations:
            self.assertEqual(str(save.get_block(*placed.world_cell(cell))),
                             "minecraft:fletching_table")
        found = save.entities_in(*placed.box(), ids="villager")
        self.assertEqual(len(found), 2)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest,
                          finished.unsupported), ([], [], []))

    def refused_static(self, word, block, named):
        directory, save, made, placed, b, _ = self.write((word,) * 2)
        save.save()
        before = self.regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=placed.world_cell(made.DOORSTEP))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        first, second = (placed.world_cell(cell)
                         for cell in made.workstations)
        why = f"no rest rule for {named} before phase 4"
        self.assertEqual(caught.exception.faults, [
            f"not judged, and the game has not run this layout: {cell} "
            f"{block}: {why}" for cell in (first, second)])
        self.assertEqual(str(caught.exception), (
            f"machine 'trading hall' would not be wired as its rule says -- "
            f"2 faults, first: not judged, and the game has not run this "
            f"layout: {first} {block}: {why}. Nothing was written"))
        self.assertEqual(made.run_only, (word,))

    def test_two_farmers_are_refused_static_naming_the_composter(self):
        self.refused_static("farmer", "minecraft:composter[level=0]",
                            "a composter")

    def test_two_leatherworkers_are_refused_static_naming_the_cauldron(self):
        self.refused_static("leatherworker", "minecraft:cauldron",
                            "a cauldron")

    def test_two_librarians_in_andesite_are_refused_static_no_net(self):
        directory, save = self.scene()
        made = hall(("librarian",) * 2, casing=ANDESITE)
        placed = made.turned(Frame(AT, "south"))
        b = Builder(save)
        save.save()
        before = self.regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=placed.world_cell(made.DOORSTEP))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        why = ("not judged, and the game has not run this layout: declared "
               "nets: none, so what reaches what is not judged")
        self.assertEqual(caught.exception.faults, [why])
        self.assertEqual(str(caught.exception), (
            f"machine 'trading hall' would not be wired as its rule says -- "
            f"{why}. Nothing was written"))
        self.assertEqual(made.run_only, ("librarian",))
        for words in (("librarian", "mason"), ("librarian",)):
            with self.subTest(words=words):
                self.assertEqual(hall(words).run_only, ("librarian",))

    def test_a_librarian_hall_of_another_type_is_written_by_no_proof(self):
        # The group's owner question 5 as built: another type at
        # proof="static" holds only for halls of the nine other
        # professions, so a librarian row and the twelve, the example's
        # default, of another type are refused there, and by the default
        # proof, which no verdict covers.
        why = ("not judged, and the game has not run this layout: declared "
               "nets: none, so what reaches what is not judged")
        for words in (("librarian",) * 2, TWELVE):
            directory, save = self.scene()
            made = hall(words, type="desert")
            placed = made.turned(Frame(AT, "south"))
            b = Builder(save)
            save.save()
            before = self.regions(directory)
            drawn = b.rng.getstate()
            with self.subTest(n=len(words)):
                for proof in ({"proof": "static"}, {}):
                    with self.assertRaises(Refused) as caught:
                        b.machine(placed, dig=True,
                                  doorstep=placed.world_cell(made.DOORSTEP),
                                  **proof)
                    if proof:
                        self.assertIn(why, caught.exception.faults)
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)
                self.assertIn("librarian", made.run_only)
                self.assertIn("the group's owner question 5",
                              made.describe())

    def test_the_twin_is_refused_static_only_at_its_moved_stalls_stand(self):
        directory, save = self.scene()
        made = hall(("fletcher",) * 3)
        placed = made.twin().turned(Frame(AT, "south"))
        b = Builder(save)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", dig=True,
                      doorstep=placed.world_cell(made.DOORSTEP))
        doorstep = placed.world_cell(made.DOORSTEP)
        stand = placed.world_cell(made.stands[made.middle])
        self.assertEqual(str(caught.exception), (
            f"machine 'trading hall, its middle workstation in the aisle' "
            f"cannot be written: a player cannot come to its controls from "
            f"the doorstep and go back -- nobody can get from the doorstep "
            f"{doorstep} to {stand}, where a player stands to work port "
            f"'stall{made.middle}'. Nothing was written"))

    def test_the_default_proof_refuses_a_hall_no_verdict_covers(self):
        _, _, made, placed, b, _ = self.write(("fletcher",) * 2)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, dig=True,
                      doorstep=placed.world_cell(made.DOORSTEP))
        self.assertTrue(str(caught.exception).startswith(
            "machine 'trading hall' has not been run in the game as it would "
            "stand here -- "), str(caught.exception))


def _reads(made, label):
    found = []
    for i, ((x, y, z), word) in enumerate(zip(made.stalls,
                                              made.professions)):
        found.append(Present(
            VILLAGER, (x, y, z), (x, y + 1, z),
            {"key": f"placed:{x},{y},{z}:{VILLAGER}",
             "nbt": {PROF: profession_id(word)}},
            count=1, name=f"{label}_{i}"))
    return found


class ScenarioTests(unittest.TestCase):

    def test_stays_step_for_step(self):
        made = hall(MIXED)
        steps = [Snapshot("rest"), Wake(), Unchanged("rest"), Wait(400)]
        steps += _reads(made, "claims")
        steps += [Wait(600)] + _reads(made, "stays")
        steps += [Present(VILLAGER, (0, 0, 0), (6, 1, 0), count=0,
                          name="none_out"),
                  Unchanged("rest", name="as_written")]
        self.assertEqual(made.scenarios()[0], Scenario("stays", tuple(steps)))
        self.assertEqual(made.twin_scenarios(), (made.scenarios()[0],))
        self.assertEqual(steps[4].where["nbt"][PROF], profession_id(
            "librarian"))

    def test_night_step_for_step_under_a_turning_clock(self):
        made = hall(MIXED)
        steps = [SetTime(12000), Snapshot("rest"), Wake(), Unchanged("rest")]
        now = 0
        for mark in (400, 7000, 13000, 20000, 26000):
            steps.append(Wait(mark - now))
            now = mark
            steps += _reads(made, f"t{mark}")
        steps += [Present(VILLAGER, (0, 0, 0), (6, 1, 0), count=0,
                          name="none_out"),
                  Unchanged("rest", name="as_written")]
        night = made.scenarios()[1]
        self.assertEqual(night, Scenario("night", tuple(steps),
                                         Plan(environment="turning")))
        self.assertEqual(night.plan.environment, "turning")

    def test_only_the_mixed_three_is_asked_night(self):
        for words in SAMPLES:
            with self.subTest(words=words):
                names = [s.name for s in hall(words).scenarios()]
                self.assertEqual(names, ["stays", "night"]
                                 if words == MIXED else ["stays"])

    def test_its_cases(self):
        ids = [case_id for words in SAMPLES
               for case_id, _, _, _ in hall(words).cases()]
        self.assertEqual(ids, [
            "trading_hall_librarian_1", "trading_hall_librarian_2",
            "trading_hall_librarian_3", "trading_hall_librarian_8",
            "trading_hall_mixed", "trading_hall_mixed_twin",
            "trading_hall_twelve"])
        (_, rule, _, expect), (_, twin, scenarios, twin_expect) = (
            hall(MIXED).cases())
        self.assertEqual((rule, expect), (hall(MIXED).circuit(), "pass"))
        self.assertEqual((twin, twin_expect), (hall(MIXED).twin(), "fail"))
        self.assertEqual([s.name for s in scenarios], ["stays"])
        self.assertEqual(hall(("mason",) * 2, type="snow").cases()[0][0],
                         "trading_hall_mason_2_snow")

    def test_its_cases_compile_through_the_probe_64_of_them(self):
        total = 0
        for words in SAMPLES:
            for case_id, made, scenarios, expect in hall(words).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "halls", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    for case in compiled:
                        self.assertEqual(pm.runnable_faults(
                            case, proven.DATA_VERSION, repeats=5), [])
                    total += len(compiled)
        self.assertEqual(total, 64)


class WordTests(unittest.TestCase):

    def test_describe_says_a_hall_is_a_village_and_a_baby_zombie_fits(self):
        words = hall(("librarian",) * 3).describe()
        self.assertIn("A trading hall of 3 stalls: walk the aisle and trade "
                      "through the window over each workstation", words)
        self.assertIn("A hall is a village to the game", words)
        self.assertIn("zombie siege or a raid", words)
        self.assertIn("A baby zombie is under a block tall and fits through "
                      "a trading window", words)
        self.assertIn("no golem and no children", words)
        self.assertIn("No trade is run", words)
        self.assertIn("No cleric", words)
        self.assertIn("1 stall:", hall().describe())

    def test_describe_says_why_a_farmer_or_leatherworker_is_run_only(self):
        self.assertIn("A hall holding a farmer's composter or a "
                      "leatherworker's cauldron is written only as one of "
                      "the samples the game has run, the mixed three or the "
                      "twelve: the static signal model has no rest rule for "
                      "either block; and one holding a librarian's lectern "
                      "only as a sample or a librarian row at tiled: a "
                      "lectern is a signal source, and the hall declares no "
                      "net.", hall(("fletcher",)).describe())
        self.assertIn("This hall holds a librarian's lectern: a lectern is a "
                      "signal source and the hall declares no net, so the "
                      "static check leaves what it reaches not judged and "
                      "the writer refuses it at proof='static'",
                      hall(("librarian",) * 2).describe())
        self.assertIn("So in another casing, or with villagers of another "
                      "type, this hall is written by no proof: another "
                      "casing or type is written at proof='static' only for "
                      "a hall of the nine other professions, and widening "
                      "it is the owner's (the group's owner question 5).",
                      hall(("librarian",) * 2).describe())
        self.assertNotIn("owner question 5", hall(("fletcher",)).describe())
        self.assertNotIn("composter", hall(("librarian",) * 2).describe()
                         .split("No cleric")[0].split("unless it holds")[1])
        self.assertIn("This hall holds a farmer's composter: the static "
                      "signal model has no rest rule for it, so the writer "
                      "refuses it at proof='static' as not judged",
                      hall(MIXED).describe())
        self.assertIn("This hall holds a farmer's composter and a "
                      "leatherworker's cauldron: the static signal model has "
                      "no rest rule for either block",
                      hall(TWELVE).describe())

    def test_run_only_names_the_composter_and_the_cauldron(self):
        self.assertEqual(TradingHall.RUN_ONLY, ("farmer", "leatherworker"))
        self.assertEqual(TradingHall.NO_NET, ("librarian",))
        self.assertEqual(hall(TWELVE).run_only,
                         ("librarian", "farmer", "leatherworker"))
        self.assertEqual(hall(MIXED).run_only, ("librarian", "farmer"))
        self.assertEqual(hall(("leatherworker", "farmer", "farmer"))
                         .run_only, ("leatherworker", "farmer"))
        self.assertEqual(hall(("fletcher",) * 2).run_only, ())


class ValueTests(unittest.TestCase):

    def test_its_samples_and_twelve(self):
        self.assertEqual(TradingHall.SAMPLES, SAMPLES)
        self.assertEqual(TradingHall.PROFESSIONS, TWELVE)
        self.assertEqual(set(TWELVE) | {"none", "cleric"}, set(PROFESSIONS))
        self.assertEqual(TradingHall.MOST, 24)

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = hall(MIXED), hall(list(MIXED))
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, hall(MIXED, casing=ANDESITE))
        self.assertNotEqual(one, hall(MIXED, type="snow"))
        self.assertNotEqual(one, hall(MIXED[:2]))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.casing = STONE
        self.assertIs(one.circuit(), one.circuit())
        self.assertIs(one.twin(), one.twin())
        self.assertEqual(repr(hall(("mason",))),
                         "<TradingHall professions=('mason',) "
                         "casing=minecraft:stone type=minecraft:plains>")
        self.assertEqual(halls.__all__, ["TradingHall"])

    def test_at_and_turned_place_the_circuit(self):
        one = hall(MIXED)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))


class SourceTests(unittest.TestCase):

    def test_the_module_spells_no_entity_or_profession_id(self):
        with open(halls.__file__, encoding="utf-8") as handle:
            source = handle.read()
        spelled = set(re.findall(r"minecraft:[a-z_]+", source))
        ids = {profession_id(word) for word in PROFESSIONS} | {VILLAGER}
        self.assertEqual(spelled & ids, set())


if __name__ == "__main__":
    unittest.main()
