"""GourdFarm: the catalog's "melon, pumpkin", stems that fruit on their own
over a line of hoppers (``craft/build/machines/gourds.py``).

* ``RuleTests`` hold the rule as a value: the cells of the design's table
  (``core-set/group3/DESIGN.md`` 4.3) for both gourds at counts 1 to 4,
  each pinned by the layout digest of the scratch prototype that ran in
  the game (``proto/revise/rev.py``, ``gourd(n)``), its one shell, its
  volume, growth, port and tiles, its twin, what it refuses as it is made,
  and the scenario the game is asked, step for step.
* ``PlayTests`` hold what no run of the bench shows, with no game: the
  lamp's light at the stem and the fruit, no spawns in the claim, the
  farmland's water, the fruit's floor, the sky over the glass, the wiring's
  reach and the water check.
* ``WriterTests`` hold ``Builder.machine`` over it: written at ``run``
  under a verdict table made here (``Builder(verdicts=)``) in all eight
  frames, refused at ``proof="static"``, and written at four units at
  ``tiled`` under a tiling table made here.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_machine.py``'s ``WriterCase`` does, so a run
of the game that vendors the ``gourds`` family moves nothing here.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from typing import NamedTuple
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fixtures import block_tags  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import gourds, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.gourds import GourdFarm  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Grow,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
    site_class,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    contained,
    near_water,
    spawnable,
)
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

AIR = "minecraft:air"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
LAMP = "minecraft:glowstone"
DUST = ("minecraft:redstone_wire[east=side,north=none,power=0,south=none,"
        "west=side]")
HOPPER = "minecraft:hopper[enabled=true,facing=east]"
PISTON = "minecraft:piston[extended=false,facing=west]"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
WATER = "minecraft:water[level=0]"

#: The layout digests of the design's scratch prototype
#: (``core-set/group3/proto/revise/rev.py``, ``gourd(n, gourd)`` and
#: ``gourd(1, gourd, watching="up")``), as today's library writes its cells
#: with ``Part.water`` for the water, which the prototype wrote as a plain
#: block -- no run log records a digest. The game ran the pumpkin and the
#: melon farm at 1, 2 and 3 units, each holding in all eight frames, and
#: the pumpkin twin, failing in every copy of all eight, 2,176 copies a
#: frame, on 2026-12-01; count 4 and the melon twin are the same functions,
#: which no run made. The steward's vendoring run gives the pins it
#: writes; a change to any here is a layout the prototype did not lay.
LAYOUT_DIGESTS = {
    ("pumpkin", 1): ("900210ff261ffb7b40ab872e2c653d0d"
                     "7d86b37e26b5b9c4e83c955d9cebdb86"),
    ("pumpkin", 2): ("28358c0838ce4d30f5b53271f0c0ee63"
                     "2ae46721cf3dda44a8872dc57626f5a0"),
    ("pumpkin", 3): ("6d109463132547b4b7c64dfbb73584ca"
                     "b40d66f40b7589ffae41f3ea56857fd3"),
    ("pumpkin", 4): ("0042f690e6077c2b0c8c5b22273e179f"
                     "53d5105f3394f7c551894ea57926c5b5"),
    ("melon", 1): ("419d6db57db1ce3fe88da373ad1dbb0b"
                   "e3c823c86f39c1c7b99f3d2d1e17965d"),
    ("melon", 2): ("139404f54421b702241444061930e243"
                   "e7e5d24c84a2cf2fff156ec8157e7c81"),
    ("melon", 3): ("3140b9c13eb53dbd6d026ea0ad44a500"
                   "6e04ac706fb4e80a84019b343a78e1b3"),
    ("melon", 4): ("a96d6809d5e25ced5c937b263570e822"
                   "5b8750c199c415d99df6e034f83b504b"),
}
TWIN_DIGESTS = {
    "pumpkin": ("5ce5c0ea424ce5f9ef5370b592da5c42"
                "7f9fa8a96f6a2efcd9bd33fe4643b0e8"),
    "melon": ("1485ed188d97a4f8ea71b7103e6b6800"
              "73f1b8a6e590482edb04dda1e363f36d"),
}


def local_cells(n: int, gourd: str = "pumpkin", *, casing: str = STONE,
                wall: str = GLASS, watching: str = "down") -> dict:
    """The design's table, 4.3, as state text: ``27 n + 6`` cells."""
    observer = f"minecraft:observer[facing={watching},powered=false]"
    cells = {}
    for k in range(n):
        x = 3 * k
        for dx in range(3):
            cells[(x + dx, 0, 0)] = HOPPER
        cells.update({
            (x, 1, 0): "minecraft:farmland[moisture=7]",
            (x + 1, 1, 0): "minecraft:mud",
            (x + 2, 1, 0): casing,
            (x, 1, 1): WATER,
            (x, 0, 1): casing, (x, 1, 2): casing, (x + 1, 1, 1): casing,
            (x + 2, 1, 1): casing,
            (x, 1, -1): casing, (x + 1, 1, -1): casing,
            (x, 2, 0): f"minecraft:{gourd}_stem[age=7]",
            (x + 2, 2, 0): PISTON,
            (x, 2, -1): LAMP, (x, 2, 1): casing,
            (x + 1, 2, -1): wall, (x + 1, 2, 1): wall,
            (x + 2, 2, -1): casing, (x + 2, 2, 1): casing,
            (x, 3, 0): observer,
            (x + 1, 3, 0): casing, (x + 2, 3, 0): casing, (x, 4, 0): casing,
            (x + 1, 4, 0): DUST, (x + 2, 4, 0): DUST,
        })
    cells.update({(-1, 2, 0): casing, (-1, 1, 0): casing,
                  (-1, 1, 1): casing})
    cells.update({(3 * n, 0, 0): CHEST, (3 * n, 1, 0): wall,
                  (3 * n, 2, 0): casing})
    return cells


def line_cells(n: int) -> list:
    """The casing cells the pulse and the dust's power pass through."""
    return sorted(cell for k in range(n)
                  for cell in ((3 * k + 1, 3, 0), (3 * k + 2, 3, 0),
                               (3 * k, 4, 0)))


def harvest(n: int, gourd: str) -> Scenario:
    """The farm's one scenario, written out again by hand from the
    design's words, step for step."""
    stem = f"minecraft:{gourd}_stem"
    attached = f"minecraft:attached_{gourd}_stem"
    chest = (3 * n, 0, 0)
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    for r in range(2):
        for k in range(n):
            x = 3 * k
            steps += [Grow((x, 1, 0), (x, 2, 0), 600,
                           until=((x, 2, 0), attached)),
                      Expect((x, 2, 0), block=attached, within=600,
                             name=f"fruited{k}_{r}"),
                      Expect((x, 2, 0), {"age": "7"}, block=stem,
                             within=640, name=f"cut{k}_{r}")]
        if gourd == "pumpkin":
            steps.append(Holds(chest, "minecraft:pumpkin", n * (r + 1),
                               within=700 + 24 * n, name=f"collected_{r}"))
        else:
            steps.append(Wait(136 + 24 * n))
        for k in range(n):
            steps += [Expect((3 * k + 1, 2, 0), block=AIR),
                      Expect((3 * k, 1, 0), {"moisture": "7"},
                             block="minecraft:farmland")]
    steps.append(Wait(40))
    steps += [Holds((across, 0, 0), None, 0) for across in range(3 * n)]
    steps.append(Lying((-2, -1, -2), (3 * n + 1, 5, 3), None, 0,
                       name="none_loose"))
    if gourd == "pumpkin":
        steps.append(Holds(chest, None, 2 * n))
    return Scenario("harvest", tuple(steps))


class Tiling(NamedTuple):
    """An entry of ``proven.TILINGS``' shape, as ``proof.proof_of`` reads
    one: each count's pin, the placed tiling digest at each frame, and the
    unit fillings that passed. The generated table's own type is used where
    it has one."""

    counts: tuple
    placed: tuple
    fillings: tuple


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def farm(n: int = 1, gourd: str = "pumpkin", **given) -> GourdFarm:
    given.setdefault("casing", STONE)
    return GourdFarm(n, gourd=gourd, **given)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def refused(self, error, words: str, *args, **given):
        """Assert ``GourdFarm(*args, **given)`` raises ``error`` in exactly
        ``words``."""
        args = args or (1,)
        given.setdefault("gourd", "pumpkin")
        given.setdefault("casing", STONE)
        with self.assertRaises(error) as caught:
            GourdFarm(*args, **given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_it_lays_the_cells_of_its_table_for_both_gourds_at_1_to_4(self):
        for gourd in ("pumpkin", "melon"):
            for n in range(1, 5):
                with self.subTest(gourd=gourd, count=n):
                    made = farm(n, gourd).circuit()
                    self.assertIsInstance(made, Circuit)
                    self.assertSequencesEqual(
                        texts(made.blocks),
                        sorted(local_cells(n, gourd).items()))
                    self.assertEqual(len(made.blocks), 27 * n + 6)
                    self.assertEqual(made.layout_digest(),
                                     LAYOUT_DIGESTS[(gourd, n)])
                    self.assertEqual(made.name, f"{gourd} farm")

    def test_its_box_is_one_shell(self):
        """Across -1..3n, up 0..4, out -1..2, and nothing at
        ``(x..x+1, 2, +-2)`` or ``(x..x+2, 3, +-1)``: the two wall cells
        beside each fruit have no block over them, open to the sky."""
        for n in (1, 3):
            made = farm(n).circuit()
            self.assertEqual(made.bounds(), ((-1, 0, -1), (3 * n, 4, 2)))
            claimed = set(made.blocks) | set(made.volume)
            for k in range(n):
                x = 3 * k
                outside = [(x + dx, 2, out) for dx in (0, 1)
                           for out in (-2, 2)]
                outside += [(x + dx, 3, out) for dx in range(3)
                            for out in (-1, 1)]
                with self.subTest(count=n, unit=k):
                    self.assertEqual(claimed & set(outside), set())
                    for out in (-1, 1):
                        glass = (x + 1, 2, out)
                        self.assertEqual(str(made.blocks[glass]), GLASS)
                        for up in range(3, 6):
                            self.assertNotIn((x + 1, up, out), claimed)

    def test_its_volume_growth_port_and_casing_roles(self):
        for gourd in ("pumpkin", "melon"):
            n = 2
            made = farm(n, gourd).circuit()
            with self.subTest(gourd=gourd):
                self.assertEqual(dict(made.volume), {
                    (1, 2, 0): "sweep", (4, 2, 0): "sweep",
                    (6, 0, 1): "access", (6, 1, 1): "access"})
                self.assertEqual(dict(made.grows), {
                    (0, 2, 0): (f"minecraft:attached_{gourd}_stem",),
                    (1, 2, 0): (f"minecraft:{gourd}",),
                    (3, 2, 0): (f"minecraft:attached_{gourd}_stem",),
                    (4, 2, 0): (f"minecraft:{gourd}",)})
                self.assertEqual(dict(made.ports), {
                    "out": Port("out", (6, 0, 0), "south", HAND,
                                stand=(6, -1, 1))})
                self.assertEqual(len(made.nets), 0)
                self.assertEqual(made.strokes, ())
                casing = sorted(cell for cell, text
                                in local_cells(n, gourd).items()
                                if text == STONE)
                self.assertEqual(sorted(made.casing), casing)
                self.assertEqual(made.roles, {
                    cell: ("line" if cell in line_cells(n) else "course")
                    for cell in casing})

    def test_its_tiles_are_one_unit_a_step_of_three(self):
        made = farm(3).circuit()
        unit = sorted([cell for cell in local_cells(1) if 0 <= cell[0] <= 2]
                      + [(1, 2, 0)])
        tail = ((9, 0, 0), (9, 0, 1), (9, 1, 0), (9, 1, 1), (9, 2, 0))
        self.assertEqual(made.tiles, Tiles(3, (3, 0, 0), tuple(unit), tail))
        self.assertEqual(len(made.tiles.unit), 28)

    def test_one_tiling_digest_at_every_count_a_gourd(self):
        found = {gourd: {farm(n, gourd).circuit().tiling_digest()
                         for n in range(1, 5)}
                 for gourd in ("pumpkin", "melon")}
        for gourd, digests in found.items():
            with self.subTest(gourd=gourd):
                self.assertEqual(len(digests), 1)
                self.assertIsNotNone(next(iter(digests)))
        self.assertNotEqual(found["pumpkin"], found["melon"])

    def test_the_twin_watches_up_and_declares_no_tiles(self):
        for gourd in ("pumpkin", "melon"):
            for n in (1, 2):
                with self.subTest(gourd=gourd, count=n):
                    made = farm(n, gourd)
                    twin = made.twin()
                    self.assertEqual(twin.name,
                                     f"{gourd} farm, observer turned up")
                    self.assertSequencesEqual(
                        texts(twin.blocks),
                        sorted(local_cells(n, gourd, watching="up").items()))
                    differs = sorted(cell for cell in twin.blocks
                                     if twin.blocks[cell]
                                     != made.circuit().blocks[cell])
                    self.assertEqual(differs, list(made.observers))
                    self.assertIsNone(twin.tiles)
                    self.assertIsNone(twin.tiling_digest())
                    self.assertIsNone(twin.placed_tiling_digest())
                    self.assertEqual(twin.grows, made.circuit().grows)
            self.assertEqual(farm(1, gourd).twin().layout_digest(),
                             TWIN_DIGESTS[gourd])

    def test_its_named_cells_are_the_parts_they_name(self):
        made = farm(3)
        blocks = made.circuit().blocks
        self.assertEqual(made.stems, ((0, 2, 0), (3, 2, 0), (6, 2, 0)))
        self.assertEqual(made.fruits, ((1, 2, 0), (4, 2, 0), (7, 2, 0)))
        for name, cells, block in (
                ("stems", made.stems, "minecraft:pumpkin_stem"),
                ("soils", made.soils, "minecraft:farmland"),
                ("floors", made.floors, "minecraft:mud"),
                ("waters", made.waters, "minecraft:water"),
                ("lamps", made.lamps, LAMP),
                ("pistons", made.pistons, "minecraft:piston"),
                ("observers", made.observers, "minecraft:observer"),
                ("hoppers", made.hoppers, "minecraft:hopper")):
            with self.subTest(name=name):
                self.assertEqual({blocks[cell].name for cell in cells},
                                 {block})
        self.assertEqual(len(made.hoppers), 9)
        self.assertEqual(blocks[made.chest].name, "minecraft:chest")
        self.assertEqual(made.chest, (9, 0, 0))
        self.assertEqual((made.fruit, made.stem, made.attached),
                         ("minecraft:pumpkin", "minecraft:pumpkin_stem",
                          "minecraft:attached_pumpkin_stem"))
        self.assertEqual(farm(1, "melon").fruit, "minecraft:melon")

    # -- what it takes and refuses -------------------------------------------

    def test_a_casing_and_a_wall_it_carries_are_taken(self):
        for casing in ("minecraft:smooth_stone", "minecraft:stone_bricks",
                       "minecraft:oak_planks"):
            with self.subTest(casing=casing):
                made = farm(1, casing=casing).circuit()
                self.assertEqual(str(made.blocks[(0, 4, 0)]), casing)
        made = farm(1, wall="minecraft:red_stained_glass").circuit()
        for cell in ((1, 2, -1), (1, 2, 1), (3, 1, 0)):
            self.assertEqual(str(made.blocks[cell]),
                             "minecraft:red_stained_glass")
        self.assertEqual(farm(1).wall, BlockState(GLASS))

    def test_a_count_or_a_gourd_it_cannot_lay_is_refused(self):
        self.refused(NBTError, "GourdFarm lays one unit or more, not 0", 0)
        for count in (1.0, "2", True, None):
            with self.subTest(count=count):
                self.refused(TypeError, f"GourdFarm's count is a whole "
                             f"number of units, not {count!r}", count)
        self.refused(NBTError, "GourdFarm grows 'pumpkin' or 'melon', not "
                     "'minecraft:pumpkin'", gourd="minecraft:pumpkin")
        self.refused(TypeError, "GourdFarm's gourd is 'pumpkin' or 'melon', "
                     "not None", gourd=None)

    def test_a_casing_that_carries_no_signal_is_refused_by_its_row(self):
        self.refused(NBTError, (
            "GourdFarm refuses casing=minecraft:glass: it carries no "
            "signal, and the observer's pulse must pass through the block "
            "over it to the dust, and the dust's power through the block "
            "over the piston"), casing=GLASS)
        for casing in ("minecraft:mud", "minecraft:soul_sand"):
            self.refused(NBTError, (
                f"GourdFarm refuses casing={casing}: its collision shape is "
                "not a whole block, and what a fruit drops is held to the "
                "stem's side by the casing over the fruit as much as by the "
                "wall beside it: an item caught in a block leaves by the "
                "nearest side that is no whole block"), casing=casing)

    def test_a_casing_a_role_refuses_says_why(self):
        for casing in ("minecraft:sand", "minecraft:redstone_block"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    farm(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"GourdFarm refuses casing={casing}: "),
                    str(caught.exception))

    def test_a_wall_is_held_to_its_own_rows(self):
        self.refused(NBTError, (
            "GourdFarm refuses wall=minecraft:stone: it conducts, and the "
            "wall over the chest must not: the game opens no chest under a "
            "block that conducts"), wall=STONE)
        self.refused(NBTError, (
            "GourdFarm refuses wall=minecraft:tinted_glass: it stops "
            "light, and the sky reaches each stem through the wall beside "
            "its fruit: a stem fruits only at raw brightness 9 or more"),
            wall="minecraft:tinted_glass")
        self.refused(NBTError, (
            "GourdFarm refuses wall=minecraft:glass_pane[east=false,"
            "north=false,south=false,waterlogged=false,west=false]: its "
            "collision shape is not a whole block, and what a fruit drops "
            "is held to the stem's side by the wall beside the fruit: an "
            "item caught in a block leaves by the nearest side that is no "
            "whole block"), wall="minecraft:glass_pane")

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for argument in ("casing", "wall"):
            for value in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                          Material(STONE), 7):
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError):
                        farm(1, **{argument: value})

    def test_no_wall_names_the_glass_it_wants(self):
        self.refused(TypeError, (
            "GourdFarm's wall is None, which names no block: name the block "
            "that stands beside each fruit and over the chest, as "
            "wall='minecraft:glass'"), wall=None)

    def test_a_block_the_game_lacks_is_the_registrys_refusal(self):
        with self.assertRaises(IllegalBlock):
            farm(1, casing="minecraft:stonee")
        with self.assertRaises(IllegalBlock):
            farm(1, wall="minecraft:glas")

    def test_every_argument_but_the_count_is_named(self):
        with self.assertRaises(TypeError):
            GourdFarm(1, "pumpkin", STONE)
        with self.assertRaises(TypeError):
            GourdFarm(1, casing=STONE)
        with self.assertRaises(TypeError):
            GourdFarm(1, gourd="pumpkin")
        self.assertEqual(GourdFarm(count=2, gourd="melon", casing=STONE),
                         farm(2, "melon"))

    def test_equal_by_count_gourd_casing_and_wall(self):
        self.assertEqual(farm(2), farm(2, casing=BlockState(STONE)))
        self.assertEqual(hash(farm(2)), hash(farm(2, casing=(STONE, {}))))
        for other in (farm(3), farm(2, "melon"),
                      farm(2, casing="minecraft:smooth_stone"),
                      farm(2, wall="minecraft:red_stained_glass")):
            with self.subTest(other=other):
                self.assertNotEqual(farm(2), other)
        self.assertEqual(repr(farm(2, "melon")),
                         "<GourdFarm count=2 gourd='melon' "
                         "casing=minecraft:stone wall=minecraft:glass>")

    def test_immutable_and_copied_as_itself(self):
        made = farm(2)
        for name in ("count", "gourd", "casing", "wall", "_memo"):
            with self.assertRaises(AttributeError):
                setattr(made, name, None)
            with self.assertRaises(AttributeError):
                delattr(made, name)
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        made = farm(2, "melon", wall="minecraft:red_stained_glass")
        made.circuit()
        again = pickle.loads(pickle.dumps(made))
        self.assertEqual(again, made)
        self.assertEqual(again.circuit(), made.circuit())

    def test_its_circuits_are_built_once_a_value(self):
        made = farm(2)
        self.assertIs(made.circuit(), made.circuit())
        self.assertIs(made.twin(), made.twin())

    def test_a_placement_is_the_circuits(self):
        made = farm(2)
        frame = Frame((3, 70, -5), "west", mirrored=True)
        self.assertEqual(made.turned(frame), made.circuit().turned(frame))
        self.assertEqual(made.at(3, 70, -5), made.circuit().at(3, 70, -5))
        self.assertEqual(made.at(3, 70, -5).world_cell((0, -1, 0)),
                         (3, 70, -5))

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_harvest_step_for_step(self):
        for gourd in ("pumpkin", "melon"):
            for n in (1, 2, 3, 4):
                with self.subTest(gourd=gourd, count=n):
                    found, = farm(n, gourd).scenarios()
                    self.assertEqual(found.steps, harvest(n, gourd).steps)
                    self.assertEqual(found.digest(),
                                     harvest(n, gourd).digest())

    def test_a_melon_is_waited_out_and_never_counted(self):
        steps = farm(2, "melon").scenarios()[0].steps
        self.assertEqual([step for step in steps if isinstance(step, Wait)],
                         [Wait(184), Wait(184), Wait(40)])
        self.assertFalse([step for step in steps if isinstance(step, Holds)
                          and step.item is not None])
        pumpkin = farm(2).scenarios()[0].steps
        self.assertEqual(
            [(step.name, step.count, step.within) for step in pumpkin
             if isinstance(step, Holds) and step.item is not None],
            [("collected_0", 2, 748), ("collected_1", 4, 748)])
        self.assertEqual(pumpkin[-1], Holds((6, 0, 0), None, 4))

    def test_the_growth_stops_when_the_stem_has_fruited(self):
        """Each unit is grown alone, its farmland with its stem, until its
        stem's cell holds the attached stem: one fruit a step."""
        grown = [step for step in farm(3, "melon").scenarios()[0].steps
                 if isinstance(step, Grow)]
        self.assertEqual(len(grown), 6)
        for index, step in enumerate(grown):
            x = 3 * (index % 3)
            self.assertEqual((step.low, step.high, step.ticks, step.until),
                             ((x, 1, 0), (x, 2, 0), 600,
                              ((x, 2, 0), "minecraft:attached_melon_stem")))

    def test_its_cases_and_measures(self):
        for gourd in ("pumpkin", "melon"):
            for n in (1, 2, 3):
                made = farm(n, gourd)
                cases = made.cases()
                expected = [(f"gourd_farm_{gourd}_{n}", "pass")]
                if gourd == "pumpkin" and n == 1:
                    expected.append(("gourd_farm_pumpkin_1_twin", "fail"))
                with self.subTest(gourd=gourd, count=n):
                    self.assertEqual([(case[0], case[3]) for case in cases],
                                     expected)
                    self.assertEqual(cases[0][1], made.circuit())
                    for case in cases:
                        self.assertEqual(case[2], (harvest(n, gourd),))
                    self.assertEqual(made.measures(), {})
        self.assertEqual(farm(1).cases()[1][1], farm(1).twin())
        self.assertEqual(GourdFarm.UNITS, (1, 2, 3))

    def test_the_twin_first_fails_after_a_growth_the_levels_random_times(self):
        """The twin's harvest grows its stem (a ``Grow``) before
        ``cut0_0``, the first step it fails, so when it fails is the
        level's random. Its 2,720 copies a frame split into 673 to 809
        traces at the G-gourds run, and the probe keeps a bounded number
        of them for such a case (``tests/test_probe_machines.py``,
        ``ChanceGroupTests``)."""
        _, twin, scenarios, expect = farm(1).cases()[1]
        self.assertEqual(expect, "fail")
        steps = scenarios[0].steps
        names = [getattr(step, "name", None) for step in steps]
        cut = names.index("cut0_0")
        self.assertTrue(any(isinstance(step, Grow) for step in steps[:cut]))

    def test_describe_says_what_is_by_hand_and_what_it_is_honest_about(self):
        for gourd in ("pumpkin", "melon"):
            said = farm(2, gourd).describe()
            with self.subTest(gourd=gourd):
                for words in (
                        f"A {gourd} farm of 2 units",
                        "Nothing is planted by hand",
                        "Take the harvest from the chest.",
                        "A broken stem is gone until somebody replants it "
                        "by hand",
                        "is trampled to dirt",
                        "A fruit that grows over an item not yet collected",
                        "a longer row is tiled",
                        "A later earthwork takes some of it without "
                        "overwrite=: the mud is natural ground and a grown "
                        "fruit vegetation"):
                    self.assertIn(words, said)
        melon = farm(1, "melon").describe()
        self.assertIn("The count itself is not asked: a melon drops 3 to 7 "
                      "slices", melon)
        self.assertIn("no item lay within one cell of the farm at the end",
                      melon)
        self.assertIn("A melon farm of 1 unit:", melon)
        self.assertIn("exactly one pumpkin a fruit", farm(1).describe())
        self.assertNotIn("slices", farm(1).describe())

    def test_describe_names_the_chest_end_by_the_frame_or_by_no_compass(self):
        """With no frame the words name no compass side, since which side
        the chest stands at is the frame's; with one, the side the turned
        row runs to, where the chest stands, and the side opposite, where
        the unit whose piston a fruit also fires stands. Facing north the
        row runs west (the finding that asked for it)."""
        rule = farm(2)
        bare = rule.describe()
        for word in ("north", "south", "east", "west"):
            with self.subTest(frame=None, word=word):
                self.assertNotIn(word, bare)
        self.assertIn("into the chest at the end of the row the hoppers run "
                      "to.", bare)
        self.assertIn("fires its own piston and the piston of the unit "
                      "before it in the row,", bare)
        for facing, mirrored, ahead, behind in (
                ("south", False, "east", "west"),
                ("north", False, "west", "east"),
                ("south", True, "west", "east"),
                ("north", True, "east", "west"),
                ("east", False, "north", "south"),
                ("west", False, "south", "north")):
            frame = Frame((5, 64, -7), facing, mirrored=mirrored)
            said = rule.describe(frame)
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertIn(f"into the chest at the {ahead} end of the "
                              f"row.", said)
                self.assertIn(f"fires its own piston and its {behind} "
                              f"neighbor's,", said)
                # The chest stands where the words say: one step past the
                # last unit, the way the turned row runs.
                chest, first = frame.cell(*rule.chest), frame.cell(0, 0, 0)
                dx, dz = chest[0] - first[0], chest[2] - first[2]
                self.assertEqual(
                    {"east": dx > 0, "west": dx < 0, "south": dz > 0,
                     "north": dz < 0}[ahead], True)

    def test_the_docstring_says_which_part_is_standard_and_which_ours(self):
        module = " ".join(gourds.__doc__.split())
        said = " ".join(GourdFarm.__doc__.split()) + module
        self.assertIn("is the standard arrangement any player calls a "
                      "pumpkin or melon farm", module)
        self.assertIn("Ours: the push toward the stem, the hopper under the "
                      "farmland, the wiring that stops at the next unit, "
                      "the lamp", module)
        self.assertIn("**Why the observer watches the stem.**", said)


class PlayTests(MachineSceneCase):
    """What the bench's runs do not show, held with no game over the farm
    placed on the stone scene."""

    AT = (8, FLOOR, 8)

    def placed(self, n=2, gourd="pumpkin"):
        made = farm(n, gourd)
        return made, made.at(*self.AT)

    def test_the_lamp_gives_the_stem_14_and_the_fruit_cell_13(self):
        """Block light by the game's flood over the farm as it stands, and
        none at either with stone for each lamp: the farm grows under a
        roof by its lamps alone."""
        _, save = self.scene()
        made, placed = self.placed(2)
        cells = placed.world_cells()
        low, high = placed.box()
        stoned = {**cells, **{placed.world_cell(cell): STONE
                              for cell in made.lamps}}
        lit = simulate_block_light(save, low, high, overlay=cells)
        dark = simulate_block_light(save, low, high, overlay=stoned)
        for stem, fruit in zip(made.stems, made.fruits):
            with self.subTest(stem=stem):
                self.assertEqual((lit.level(*placed.world_cell(stem)),
                                  lit.level(*placed.world_cell(fruit))),
                                 (14, 13))
                self.assertEqual((dark.level(*placed.world_cell(stem)),
                                  dark.level(*placed.world_cell(fruit))),
                                 (0, 0))

    def test_nothing_spawns_in_its_claim_and_would_without_its_lamps(self):
        _, save = self.scene()
        made, placed = self.placed(2)
        cells = placed.world_cells()
        claim = placed.claim()
        low, high = placed.box()
        low = (low[0] - 1, low[1], low[2] - 1)
        high = (high[0] + 1, high[1] + 1, high[2] + 1)

        def inside(overlay):
            return [(cell.x, cell.y, cell.z) for cell
                    in spawnable(save, low, high, overlay=overlay)
                    if (cell.x, cell.y, cell.z) in claim]

        self.assertEqual(inside(cells), [])
        stoned = {**cells, **{placed.world_cell(cell): STONE
                              for cell in made.lamps}}
        self.assertEqual(inside(stoned), [placed.world_cell((6, 0, 1))])

    def test_each_farmland_is_near_water_with_its_stem_over_it(self):
        for n in (1, 3):
            made = farm(n)
            cells = made.circuit().blocks
            air = BlockState(AIR)

            def block_at(x, y, z, cells=cells):
                return cells.get((x, y, z), air)

            for soil, stem, water in zip(made.soils, made.stems, made.waters):
                with self.subTest(count=n, soil=soil):
                    self.assertTrue(near_water(block_at, *soil))
                    self.assertEqual(cells[soil].name, "minecraft:farmland")
                    self.assertEqual((soil[0], soil[1] + 1, soil[2]), stem)
                    self.assertEqual(str(cells[stem]),
                                     "minecraft:pumpkin_stem[age=7]")
            if n == 1:
                dry = {**cells, made.waters[0]: air}
                self.assertFalse(near_water(
                    lambda x, y, z: dry.get((x, y, z), air), *made.soils[0]))

    def test_the_fruit_grows_over_its_tag_and_never_over_farmland(self):
        tags = block_tags()
        for gourd in ("pumpkin", "melon"):
            made = farm(2, gourd)
            cells = made.circuit().blocks
            tag = tags[f"supports_{gourd}_stem_fruit"]
            for fruit, floor in zip(made.fruits, made.floors):
                with self.subTest(gourd=gourd, fruit=fruit):
                    self.assertEqual((fruit[0], fruit[1] - 1, fruit[2]),
                                     floor)
                    self.assertIn(cells[floor].name, tag)
                    self.assertNotEqual(cells[floor].name,
                                        "minecraft:farmland")
                    # the stem's one open side is its fruit's
                    stem = (fruit[0] - 1, fruit[1], fruit[2])
                    self.assertEqual(cells[stem].name,
                                     f"minecraft:{gourd}_stem")
                    for side in ((stem[0] - 1, stem[1], stem[2]),
                                 (stem[0], stem[1], stem[2] - 1),
                                 (stem[0], stem[1], stem[2] + 1)):
                        self.assertIn(side, cells)

    def test_the_wiring_reaches_a_unit_and_its_west_neighbor(self):
        """Each observer's block powered, the circuit settled: its own
        piston and its west neighbor's would extend, and no other. The
        twin's observers, powered, fire none."""
        for which in ("circuit", "twin"):
            made = farm(4)
            blocks = dict(getattr(made, which)().blocks)
            for k, observer in enumerate(made.observers):
                state = blocks[observer]
                powered = BlockState(state.name,
                                     {**state.properties, "powered": "true"})
                settled = redstone.settle(PlanView.of(blocks), list(blocks),
                                          forced={observer: powered})
                after = {**blocks, **{cell: value for cell, value
                                      in settled.states.items()
                                      if isinstance(value, BlockState)}}
                view = PlanView.of(after)
                fired = [j for j, piston in enumerate(made.pistons)
                         if redstone.quasi_powered(view, piston, "west")
                         is True]
                extending = sorted(entry.cell for entry in settled.unjudged
                                   if entry.cell in made.pistons)
                with self.subTest(circuit=which, unit=k):
                    if which == "twin":
                        self.assertEqual((fired, extending), ([], []))
                    else:
                        reach = [j for j in (k - 1, k) if j >= 0]
                        self.assertEqual(fired, reach)
                        self.assertEqual(extending,
                                         [made.pistons[j] for j in reach])

    def test_its_water_is_held_and_leaks_with_a_casing_cell_removed(self):
        _, save = self.scene()
        made, placed = self.placed(2)
        cells = placed.world_cells()
        self.assertTrue(contained(save, cells).held)
        for cell in ((0, 0, 1), (0, 1, 2), (1, 1, 1), (-1, 1, 1),
                     (3, 0, 1), (3, 1, 2), (4, 1, 1), (2, 1, 1)):
            with self.subTest(removed=cell):
                self.assertEqual(str(made.circuit().blocks[cell]), STONE)
                found = contained(save, {**cells,
                                         placed.world_cell(cell): AIR})
                self.assertFalse(found.held)


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the farm, the shipped verdict, play, class
    and tiling tables patched empty: written at ``run`` under a table made
    here, refused at ``proof="static"``, and written at ``tiled``."""

    #: Where the farm stands: the floor block under its local (0, 0, 0),
    #: on the scene's top course, at an interior site in every frame.
    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES", "TILINGS"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def verdicts(made: GourdFarm) -> tuple:
        """A pass of ``harvest`` for ``made`` at each of the eight frames,
        over every class, each pinned to its turned layout's own digest, as
        a run of the game would pin it."""
        circuit = made.circuit()
        scenario, = made.scenarios()
        found = []
        for facing, mirrored in FRAMES:
            turned = circuit.turned(Frame((0, 0, 0), facing,
                                          mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
                positional=True, scenarios=("harvest",),
                scenario_digests=(scenario.digest(),), failed=None,
                rule=f"gourd_farm_{made.gourd}_{made.count}",
                family="gourds", placed=turned.placed_digest(),
                deterministic=False, launches=2, repeats=5,
                game=proven.GAME_VERSION, data_version=proven.DATA_VERSION))
        return tuple(found)

    def table(self, *made) -> dict:
        return {each.circuit().layout_digest(): self.verdicts(each)
                for each in made}

    @staticmethod
    def doorstep(made: GourdFarm, placed) -> tuple:
        """The floor block one out from the chest's stand."""
        return placed.world_cell((3 * made.count, -1, 2))

    def test_it_is_written_at_run_in_all_eight_frames(self):
        """In each frame: written at ``run`` at the site's class, every
        cell as planned, the pistons and the nets named not judged;
        ``finish()`` finds no fault and finds it at rest, and ``verify``
        finds it as its rule lays it."""
        made = farm(2)
        table = self.table(made)
        for facing, mirrored in FRAMES:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = made.turned(frame)
                low, high = placed.box(volume=False)
                index = site_class(low, tuple(
                    top - bottom + 1 for bottom, top in zip(low, high)))
                self.assertIsNotNone(index, "an interior site")
                b = Builder(save, verdicts=table)
                result = b.machine(placed,
                                   doorstep=self.doorstep(made, placed))
                self.assertEqual(
                    (result.proof.level, result.proof.site_class,
                     result.proof.digest),
                    ("run", index, LAYOUT_DIGESTS[("pumpkin", 2)]),
                    str(result.proof))
                self.assertEqual((result.written, result.already,
                                  result.cleared, result.removed),
                                 (60, 0, 0, {}))
                self.assertEqual(result.strokes, ())
                for piston in made.pistons:
                    words = (f"the piston at {placed.world_cell(piston)} "
                             f"declares no stroke")
                    self.assertTrue(any(entry.startswith(words)
                                        for entry in result.unjudged),
                                    result.unjudged)
                self.assertIn("declared nets: none, so what reaches what is "
                              "not judged", result.unjudged)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual(
                    (finished.machines, finished.machines_not_at_rest,
                     finished.machines_checked), ([], [], 1))

    def test_both_gourds_at_every_count_the_game_ran(self):
        made = [farm(n, gourd) for gourd in ("pumpkin", "melon")
                for n in GourdFarm.UNITS]
        table = self.table(*made)
        for each in made:
            with self.subTest(farm=each):
                _, save = self.scene()
                placed = each.at(*self.AT)
                result = Builder(save, verdicts=table).machine(
                    placed, doorstep=self.doorstep(each, placed))
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(result.written, 27 * each.count + 6)

    def test_at_static_it_is_refused_and_writes_nothing(self):
        """With no game's run the observer's pulse, which no net can say,
        is not judged, and so a fault: refused at ``proof="static"``,
        nothing written."""
        directory, save = self.scene()
        made = farm(1)
        placed = made.at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static",
                      doorstep=self.doorstep(made, placed))
        self.assertEqual(caught.exception.faults, [
            "not judged, and the game has not run this layout: declared "
            "nets: none, so what reaches what is not judged"])
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_four_units_are_written_at_tiled(self):
        """Under a tiling table made here -- counts 1, 2 and 3 each passed
        in every frame -- a row of four, which no run made, is written at
        ``tiled`` in every frame."""
        tiling_type = getattr(proven, "Tiling", Tiling)
        ran = [farm(n) for n in GourdFarm.UNITS]
        four = farm(4)
        table = self.table(*ran)
        tiling = four.circuit().tiling_digest()
        placed_tilings = tuple(
            (facing, mirrored, four.circuit().turned(Frame(
                (0, 0, 0), facing, mirrored=mirrored)).placed_tiling_digest())
            for facing, mirrored in FRAMES)
        tilings = {tiling: tiling_type(
            counts=tuple((each.count, each.circuit().layout_digest())
                         for each in ran),
            placed=placed_tilings, fillings=((),))}
        with mock.patch.object(proven, "TILINGS", tilings, create=True):
            for facing, mirrored in FRAMES:
                frame = Frame(self.AT, facing, mirrored=mirrored)
                with self.subTest(frame=frame):
                    _, save = self.scene()
                    placed = four.turned(frame)
                    result = Builder(save, verdicts=table).machine(
                        placed, doorstep=self.doorstep(four, placed))
                    self.assertEqual(result.proof.level, "tiled",
                                     str(result.proof))
                    self.assertEqual(result.written, 27 * 4 + 6)


if __name__ == "__main__":
    unittest.main()
