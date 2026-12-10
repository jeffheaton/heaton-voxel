"""HatchEntrance: the catalog's "trapdoor and lever", a trapdoor in a floor
over a ladder shaft, opened by a lever (``craft/build/machines/hatches.py``).

* ``RuleTests`` hold the rule as a value: the cells of the design's table
  (``core-set/group2/DESIGN.md`` 4.1) for the three samples -- iron at
  widths 1 and 2, oak at width 1 -- equal to the scratch prototype's raw
  layout that ran in the game on 2026-11-30, and pinned by their layout
  digests; its twin differing in the cells that carry the lever's power
  alone; its port, net, volume and casing roles; what it refuses as it is
  made; and the scenario the game is asked, step for step.
* ``SettleTests`` hold the static signal model over its own cells: the
  settle opens every trapdoor, leaves nothing unjudged and reaches each,
  shut at rest and open with the lever thrown, at both widths -- the
  width-2 rim's dust judged, never unknown -- and the twin unreached.
* ``FrameTests`` hold its eight turns, and the ladder under every trapdoor
  sharing its facing in each.
* ``PassageTests`` hold ``HatchEntrance.passage`` over the stone scene,
  whole and broken: its open pose is the game's own ladder rule, so a
  ladder taken away or a trapdoor of another facing is a hatch nobody
  climbs.
* ``WriterTests`` hold ``Builder.machine`` over it: written at
  ``proof="static"``, set into the ground with ``dig=True``, in all eight
  frames, its net judged reached; and the twin refused as unreached.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_machine.py``'s ``WriterCase`` does, so a run
of the game that vendors the ``entrances`` family moves nothing here. What
the rule and its refusals say is this library's own text, pinned as
written; which blocks it refuses is the generated facts'.
"""

from __future__ import annotations

import copy
import itertools
import os
import pickle
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft import block_registry  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import facts  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import hatches, proven  # noqa: E402
from heaton_voxel.craft.build.machines.casing import unfit  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.hatches import HatchEntrance  # noqa: E402
from heaton_voxel.craft.build.machines.pistons import PistonDoor  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.redstone import (  # noqa: E402
    Driver,
    Trial,
    Unknown,
    reach,
    settle,
    unreached,
    worked,
)
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError, TagString  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

AIR = "minecraft:air"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
IRON = "minecraft:iron_trapdoor"
OAK = "minecraft:oak_trapdoor"
LADDER = "minecraft:ladder[facing=south,waterlogged=false]"
LEVER_OFF = "minecraft:lever[face=floor,facing=north,powered=false]"
WIRE = ("minecraft:redstone_wire[east=side,north=none,power=0,south=none,"
        "west=side]")

#: The named cells, local (across, up, out), designed facing south.
NEAR = STAND = (0, -1, 1)
FOOT = (0, -4, 0)

#: The words the writer gives what it never judges of a control, its own.
ASPECT = ("what a control powers inside the machine beyond its declared "
          "nets: not judged until phase 4 (the surroundings rule judges the "
          "world beside it)")

#: The three samples, as (width, trapdoor).
SAMPLES = ((1, IRON), (1, OAK), (2, IRON))

#: What the game ran: the layout digests of the design's scratch prototype
#: (``core-set/group2/proto/small.py``, ``hatch()``, and its glass twin),
#: whose cells :func:`raw` restates and ``RuleTests`` hold the circuits to,
#: which a development run held in all eight frames, and each twin failed
#: in every one, on 2026-11-30. A change to any is a layout the game has not
#: run.
DIGESTS = {
    (1, IRON): ("9a029a73d298b32897c723673e88f90ce731565617c5aeaa4deec273ac0d9b58",
                "49463f38b245b8457a3079a0114fad1bc1e70d0d56d6f94c62a9a0f1831ad2c3"),
    (1, OAK): ("0296d5fab307887c419e3a0a73d25cb9586ba1b7c6f5938a5526d65aee86cfd8",
               "ba631c0c2b9ba945d917e62feee64b7c98516568b615bf57aa860610b866413f"),
    (2, IRON): ("ea48996abb2e90d560b0d2fe3325795a577b0e4df850757143da4b7afe4c0c34",
                "db2a51bb9d517debf5bb40f1fdeaf098c0ab56d4d34ddac0baf310d5aa88e1b1"),
}

#: The prototype's ``toggle`` at each width (``Scenario.digest``).
TOGGLE_DIGESTS = {
    1: "43f743e88ca1ba82fbc1c5a82358d43d493b17a7ffce7008df3e51b02ee273b5",
    2: "6903be9e50494d3a8505262aca1422e67b693b3172df8a5b811f938f6ddd7ce4",
}


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


def trapdoor_text(block: str, *, facing: str = "south", open_: bool = False) -> str:
    word = "true" if open_ else "false"
    return (f"{block}[facing={facing},half=top,open={word},powered={word},"
            f"waterlogged=false]")


def columns(width: int) -> range:
    return range(1 - width, 1)


def raw(width: int, trap: str = IRON, mount: str = STONE) -> dict:
    """The prototype's raw layout, ``small.hatch(width, trap, mount)``,
    restated cell for cell as state text: what ran in the game."""
    cells = {}
    for x in columns(width):
        cells[(x, -1, 0)] = trapdoor_text(trap)
        for y in (-2, -3):
            cells[(x, y, 0)] = LADDER
            cells[(x, y, -1)] = STONE
        cells[(x, -4, 0)] = STONE
        cells[(x, -1, 1)] = STONE
    if width == 1:
        cells[(0, -1, -1)] = STONE
        cells[(1, -1, 0)] = mount
        cells[(1, 0, 0)] = LEVER_OFF
    else:
        for x in columns(width):
            cells[(x, -1, -1)] = mount
            cells[(x, 0, -1)] = WIRE
        cells[(1, -1, -1)] = STONE
        cells[(1, 0, -1)] = LEVER_OFF
    return cells


def lever_of(width: int) -> tuple:
    return (1, 0, 0) if width == 1 else (1, 0, -1)


def doors_of(width: int) -> list:
    return [(x, -1, 0) for x in columns(width)]


def mount_of(width: int) -> list:
    return [(1, -1, 0)] if width == 1 else [(x, -1, -1) for x in columns(width)]


def toggle(width: int) -> Scenario:
    """The hatch's one scenario, written out again by hand, step for step,
    as the prototype ran it."""
    lever, doors = lever_of(width), doors_of(width)
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"), Use(lever),
        *(Expect(door, {"open": "true", "powered": "true"}) for door in doors),
        Wait(4), Snapshot("open"), Use(lever),
        *(Expect(door, {"open": "false", "powered": "false"})
          for door in doors),
        Wait(4), Unchanged("rest", name="restored"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def canonical(cells: dict) -> list:
    return sorted((cell, str(BlockState.parse(text).canonical()))
                  for cell, text in cells.items())


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def hatch(width: int = 1, trapdoor: str = IRON, casing=STONE) -> HatchEntrance:
    return HatchEntrance(width, trapdoor=trapdoor, casing=casing)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def refused(self, words: str, **given):
        """Assert ``HatchEntrance(**given)`` is an ``NBTError`` in exactly
        ``words``."""
        given.setdefault("trapdoor", IRON)
        given.setdefault("casing", STONE)
        with self.assertRaises(NBTError) as caught:
            HatchEntrance(**given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_each_sample_lays_its_table_and_the_prototypes_raw_layout(self):
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap).circuit()
                self.assertIsInstance(made, Circuit)
                self.assertIsNone(made.frame)
                self.assertEqual(made.name, "hatch entrance")
                self.assertEqual(len(made), 10 if width == 1 else 20)
                self.assertSequencesEqual(texts(made.blocks),
                                          canonical(raw(width, trap)))
                self.assertEqual(dict(made.block_entities), {})
                self.assertEqual(dict(made.occupants), {})
                self.assertEqual(made.strokes, ())
                self.assertEqual(made.layout_format, 1)

    def test_its_layouts_are_the_prototypes_that_ran(self):
        for (width, trap), (rule, twin) in DIGESTS.items():
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                self.assertEqual(made.circuit().layout_digest(), rule)
                self.assertEqual(made.twin().layout_digest(), twin)

    def test_the_twin_differs_in_the_cells_that_carry_the_power_alone(self):
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                rule, twin = made.circuit(), made.twin()
                self.assertEqual(twin.name, "hatch entrance, its power on glass")
                self.assertSequencesEqual(texts(twin.blocks),
                                          canonical(raw(width, trap, GLASS)))
                self.assertEqual(sorted(cell for cell in rule.blocks
                                        if rule.blocks[cell] != twin.blocks[cell]),
                                 sorted(mount_of(width)))
                self.assertEqual(made.mount, tuple(mount_of(width)))
                self.assertEqual(
                    (twin.ports, twin.nets, twin.volume, twin.casing, twin.roles),
                    (rule.ports, rule.nets, rule.volume, rule.casing, rule.roles))

    def test_its_port_net_volume_and_casing_roles(self):
        for width in (1, 2):
            with self.subTest(width=width):
                made = hatch(width).circuit()
                lever, doors = lever_of(width), doors_of(width)
                self.assertEqual(dict(made.ports), {
                    "switch": Port("switch", lever, "south", "hand", STAND)})
                self.assertEqual(made.nets, (Net(
                    "switch", (lever,), tuple(doors), None, "signal"),))
                self.assertEqual(dict(made.volume), {
                    **{(x, 0, 0): "access" for x in columns(width)},
                    **{(x, 1, 0): "access" for x in columns(width)}})
                course = [cell for x in columns(width)
                          for cell in ((x, -2, -1), (x, -3, -1), (x, -4, 0),
                                       (x, -1, 1))]
                if width == 1:
                    course.append((0, -1, -1))
                    line = [(1, -1, 0)]
                else:
                    line = mount_of(width) + [(1, -1, -1)]
                self.assertEqual(made.roles, {**dict.fromkeys(course, "course"),
                                              **dict.fromkeys(line, "line")})
                self.assertEqual(made.casing, frozenset(course + line))
                self.assertEqual(made.needs, ())
                self.assertFalse(made.destructive)

    def test_its_named_cells_are_the_parts_they_name(self):
        self.assertEqual(HatchEntrance.WIDTHS, (1, 2))
        self.assertEqual((HatchEntrance.NEAR, HatchEntrance.STAND,
                          HatchEntrance.FOOT), (NEAR, STAND, FOOT))
        for width in (1, 2):
            with self.subTest(width=width):
                made = hatch(width)
                cells = made.circuit().blocks
                self.assertEqual(made.columns, tuple(columns(width)))
                self.assertEqual(made.lever, lever_of(width))
                self.assertEqual(cells[made.lever].name, "minecraft:lever")
                self.assertEqual(made.trapdoors, tuple(doors_of(width)))
                for door in made.trapdoors:
                    self.assertEqual(cells[door].name, IRON)
                self.assertEqual(cells[NEAR], BlockState(STONE))
                self.assertEqual(cells[FOOT], BlockState(STONE))

    def test_no_dust_stands_on_a_trapdoor_and_the_lever_stands_on_casing(self):
        """The hatch meets neither gap of the settle's second reading:
        nothing stands on a trapdoor, the lever's block is casing, and
        every dust stands on casing."""
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap).circuit()
                cells = made.blocks
                for cell, state in cells.items():
                    under = (cell[0], cell[1] - 1, cell[2])
                    if state.name in ("minecraft:lever",
                                      "minecraft:redstone_wire"):
                        self.assertIn(under, made.casing, cell)
                    if under in cells:
                        self.assertNotEqual(cells[under].name, trap, cell)

    # -- what it takes and refuses -------------------------------------------

    def test_a_trapdoor_and_casing_it_carries_are_taken(self):
        made = hatch(2, ("minecraft:waxed_copper_trapdoor", {}),
                     BlockState("minecraft:stone_bricks"))
        cells = made.circuit().blocks
        for door in made.trapdoors:
            self.assertEqual(str(cells[door]), trapdoor_text(
                "minecraft:waxed_copper_trapdoor"))
        for cell in made.circuit().casing:
            self.assertEqual(cells[cell], BlockState("minecraft:stone_bricks"))
        self.assertEqual((made.trapdoor, made.casing),
                         (BlockState("minecraft:waxed_copper_trapdoor"),
                          BlockState("minecraft:stone_bricks")))
        self.assertEqual(made.case_id(), "hatch_entrance_waxed_copper_2")

    def test_a_width_other_than_one_or_two_is_refused(self):
        for width in (0, -1, True, 1.0, "1", None):
            with self.subTest(width=width):
                self.refused(f"HatchEntrance's width is a whole number of 1 or "
                             f"more, the hatch's width in blocks, not "
                             f"{width!r}", width=width)
        for width in (3, 4, 16):
            with self.subTest(width=width):
                self.refused(f"HatchEntrance is built 1 or 2 wide: a hatch "
                             f"{width} wide is a layout the game has not run",
                             width=width)

    def test_a_weathering_copper_trapdoor_is_refused_saying_why(self):
        self.refused(
            "HatchEntrance refuses trapdoor=minecraft:copper_trapdoor: "
            "Part.trapdoor's block is a trapdoor whose own class is "
            "TrapDoorBlock, and minecraft:copper_trapdoor is not one: a copper "
            "trapdoor that is not waxed has its own class, "
            "WeatheringCopperTrapDoorBlock, which is none the signal model "
            "judges, and each stage of it but the oxidized one turns into the "
            "next on a random tick: use Part.trapdoor with its waxed form, "
            "minecraft:waxed_copper_trapdoor",
            trapdoor="minecraft:copper_trapdoor")
        for stage in ("exposed", "weathered", "oxidized"):
            with self.subTest(stage=stage):
                with self.assertRaises(NBTError):
                    hatch(trapdoor=f"minecraft:{stage}_copper_trapdoor")

    def test_a_trapdoor_that_is_no_trapdoor_or_names_a_property(self):
        self.refused("HatchEntrance refuses trapdoor=minecraft:stone: "
                     "Part.trapdoor's block is a trapdoor, and minecraft:stone "
                     "is not one", trapdoor=STONE)
        self.refused("HatchEntrance refuses trapdoor=minecraft:iron_trapdoor"
                     "[facing=north]: Part.trapdoor's block "
                     "minecraft:iron_trapdoor[facing=north] names facing, which "
                     "the part sets: against= and top= say where it stands, and "
                     "a trapdoor is written shut, unpowered and dry",
                     trapdoor="minecraft:iron_trapdoor[facing=north]")

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        """Glass and a top slab pass every row of the roles and conduct
        nothing (``Facts.conductor``), which the cells carrying the lever's
        power need."""
        tail = ("it carries no signal, and the lever's power must pass through "
                "the casing beside each trapdoor: the lever's block at width 1, "
                "the rim under the dust at width 2")
        for width in (1, 2):
            with self.subTest(width=width):
                self.refused(f"HatchEntrance refuses casing=minecraft:glass: "
                             f"{tail}", width=width, casing=GLASS)
                self.refused(f"HatchEntrance refuses casing=minecraft:oak_slab"
                             f"[type=top,waterlogged=false]: {tail}",
                             width=width, casing="minecraft:oak_slab[type=top]")

    def test_a_casing_a_role_refuses_says_why(self):
        words = {
            "minecraft:air": "it is nothing to stand dust on",
            "minecraft:sand": "it falls where nothing holds it up",
            "minecraft:redstone_block": ("it gives a signal of its own, which "
                                         "would power the line"),
            "minecraft:grass_block": ("minecraft:grass_block[snowy=false]",
                                      "it changes by itself (it takes random "
                                      "ticks)"),
            "minecraft:slime_block": ("Part.block takes a plain block -- "
                                      "casing, a carrier, a floor, glass -- and "
                                      "minecraft:slime_block is not one: use "
                                      "Part.slime"),
        }
        for block, said in words.items():
            written, why = said if isinstance(said, tuple) else (block, said)
            with self.subTest(block=block):
                self.refused(f"HatchEntrance refuses casing={written}: {why}",
                             casing=block)

    def test_the_width_then_the_trapdoor_then_the_casing(self):
        self.refused("HatchEntrance is built 1 or 2 wide: a hatch 3 wide is a "
                     "layout the game has not run", width=3, trapdoor=STONE,
                     casing=GLASS)
        self.refused("HatchEntrance refuses trapdoor=minecraft:stone: "
                     "Part.trapdoor's block is a trapdoor, and minecraft:stone "
                     "is not one", trapdoor=STONE, casing=GLASS)

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        stands = {"trapdoor": "the trapdoor of the hatch",
                  "casing": "the block its lever stands on and its ladders "
                            "hang on"}
        examples = {"trapdoor": IRON, "casing": STONE}
        for argument, what in stands.items():
            cases = {
                FROM_PALETTE: (f"HatchEntrance's {argument} is named at the "
                               f"call, not read from a Builder's palette: a "
                               f"machine has no material default, so pass the "
                               f"block's id"),
                None: (f"HatchEntrance's {argument} is None, which names no "
                       f"block: name {what}, as "
                       f"{argument}={examples[argument]!r}"),
                3: (f"HatchEntrance's {argument} is a block -- an id, a "
                    f"BlockState or (name, properties) -- not 3"),
                (STONE,): (f"HatchEntrance's {argument} is a block -- an id, a "
                           f"BlockState or (name, properties) -- not "
                           f"('minecraft:stone',)"),
            }
            for value, words in cases.items():
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        hatch(**{argument: value})
                    self.assertEqual(str(caught.exception), words)
            mix = Mix([(examples[argument], 1), (OAK if argument == "trapdoor"
                                                 else "minecraft:andesite", 1)])
            for value, word in ((mix, "is a Mix"),
                                (Material("minecraft:oak_planks"),
                                 "is a Material")):
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        hatch(**{argument: value})
                    self.assertIn(word, str(caught.exception))

    def test_a_block_the_game_lacks_or_text_that_does_not_parse(self):
        for argument, value in (("trapdoor", "minecraft:irn_trapdoor"),
                                ("casing", "minecraft:stne")):
            with self.subTest(argument=argument):
                with self.assertRaises(IllegalBlock):
                    hatch(**{argument: value})
                with self.assertRaises(ValueError):
                    hatch(**{argument: value.replace("irn", "iron")
                             .replace("stne", "stone") + "["})

    def test_the_trapdoor_and_casing_are_named(self):
        with self.assertRaises(TypeError):
            HatchEntrance(1, IRON, STONE)
        with self.assertRaises(TypeError):
            HatchEntrance(1, trapdoor=IRON)
        self.assertEqual(HatchEntrance(trapdoor=IRON, casing=STONE).width, 1)

    def test_every_casing_it_takes_hangs_a_ladder_on_its_sides(self):
        """The ladders hang on the shaft's wall, which is casing, and the
        rule asks nothing of that wall's sides beyond its roles and its
        conducting: over every state the game has, each that both roles
        take and that conducts is sturdy on the four sides and on top --
        so the hatch needs no row of its own for its ladders, until a game
        adds a block that is not."""
        taken = 0
        for name in block_registry.BLOCK_IDS:
            properties = block_registry.properties_of(name) or {}
            keys = sorted(properties)
            for values in itertools.product(*(properties[key] for key in keys)):
                state = BlockState(name, dict(zip(keys, values))).canonical()
                if (unfit(state, "line") is None and unfit(state, "course") is None
                        and facts(state.name, state.properties).conductor):
                    taken += 1
                    found = facts(state.name, state.properties)
                    for side in ("north", "south", "east", "west", "up"):
                        self.assertTrue(found.holds(side), (str(state), side))
        self.assertGreater(taken, 0)

    # -- a value -------------------------------------------------------------

    def test_equal_by_width_trapdoor_and_casing_however_they_are_spelled(self):
        made = hatch()
        self.assertEqual(hatch(1, BlockState(IRON), (STONE, {})), made)
        self.assertEqual(hash(hatch()), hash(made))
        self.assertNotEqual(hatch(2), made)
        self.assertNotEqual(hatch(trapdoor=OAK), made)
        self.assertNotEqual(hatch(casing="minecraft:stone_bricks"), made)
        self.assertNotEqual(made, PistonDoor(casing=STONE, leaf=STONE))
        self.assertNotEqual(made, IRON)

    def test_its_repr_names_its_width_trapdoor_and_casing(self):
        self.assertEqual(repr(hatch(2, OAK)),
                         "<HatchEntrance width=2 trapdoor=minecraft:oak_trapdoor "
                         "casing=minecraft:stone>")

    def test_immutable_and_copied_as_itself(self):
        made = hatch()
        for name in ("width", "trapdoor", "casing", "_memo"):
            with self.assertRaises(AttributeError):
                setattr(made, name, None)
            with self.assertRaises(AttributeError):
                delattr(made, name)
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        made = hatch(2, OAK, "minecraft:stone_bricks")
        made.circuit()
        again = pickle.loads(pickle.dumps(made))
        self.assertEqual(again, made)
        self.assertEqual(again.circuit(), made.circuit())

    def test_its_circuits_are_built_once_a_value(self):
        made = hatch()
        self.assertIs(made.circuit(), made.circuit())
        self.assertIs(made.twin(), made.twin())

    def test_a_placement_is_the_circuits(self):
        made = hatch(2)
        frame = Frame(ORIGIN, "west", mirrored=True)
        self.assertEqual(made.turned(frame), made.circuit().turned(frame))
        self.assertEqual(made.at(*ORIGIN), made.circuit().at(*ORIGIN))
        # The origin is the floor block under local (0, 0, 0): column 0's
        # trapdoor.
        self.assertEqual(made.at(*ORIGIN).world_cell((0, -1, 0)), ORIGIN)

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_toggle_step_for_step(self):
        for width in (1, 2):
            with self.subTest(width=width):
                found, = hatch(width).scenarios()
                self.assertEqual(found, toggle(width))
                self.assertEqual(found.steps, toggle(width).steps)
                self.assertEqual(found.digest(), TOGGLE_DIGESTS[width])
                self.assertEqual(len(found.steps), 9 + 2 * width)

    def test_each_trapdoor_is_expected_open_in_the_tick_of_the_pull(self):
        for width in (1, 2):
            with self.subTest(width=width):
                steps = hatch(width).scenarios()[0].steps
                pulls = [i for i, step in enumerate(steps)
                         if step == Use(lever_of(width))]
                self.assertEqual(len(pulls), 2)
                for at, word in zip(pulls, ("true", "false")):
                    following = steps[at + 1:at + 1 + width]
                    self.assertEqual(following, tuple(
                        Expect(door, {"open": word, "powered": word})
                        for door in doors_of(width)))
                    self.assertEqual(steps[at + 1 + width], Wait(4))
                self.assertEqual([name for _, _, name in
                                  hatch(width).scenarios()[0].poses()], [])

    def test_the_scenario_is_one_for_every_hatch_of_a_width(self):
        self.assertIs(hatch(1, OAK, "minecraft:stone_bricks").scenarios()[0],
                      hatch().scenarios()[0])
        self.assertNotEqual(hatch(2).scenarios()[0], hatch().scenarios()[0])

    def test_its_cases_are_the_hatch_to_pass_and_the_twin_to_fail(self):
        for (width, trap), name in zip(SAMPLES, ("iron_1", "oak_1", "iron_2")):
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                cases = made.cases()
                self.assertEqual([(case[0], case[3]) for case in cases],
                                 [(f"hatch_entrance_{name}", "pass"),
                                  (f"hatch_entrance_{name}_twin", "fail")])
                self.assertEqual(cases[0][1], made.circuit())
                self.assertEqual(cases[1][1], made.twin())
                for case in cases:
                    self.assertEqual(case[2], (toggle(width),))


class SettleTests(unittest.TestCase):
    """The static signal model over the hatch's own cells: what lets the
    writer judge it at ``proof="static"``."""

    @staticmethod
    def view(made: Circuit) -> PlanView:
        return PlanView.of({cell: str(state)
                            for cell, state in made.blocks.items()})

    def test_the_settle_opens_every_trapdoor_and_leaves_nothing_unjudged(self):
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                rule = made.circuit()
                view = self.view(rule)
                lever = made.lever
                found = settle(view, list(rule.blocks),
                               forced={lever: worked(view.state(lever))})
                self.assertEqual(found.unjudged, ())
                for door in made.trapdoors:
                    self.assertEqual(found.states[door], BlockState.parse(
                        trapdoor_text(trap, open_=True)))

    def test_the_rim_dust_is_judged_while_its_trapdoors_open(self):
        """At width 2 the rim's dust stands beside the trapdoors and reads
        nothing of their ``open``, so the settle that opens them judges it
        powered, never unknown."""
        made = hatch(2)
        rule = made.circuit()
        view = self.view(rule)
        found = settle(view, list(rule.blocks),
                       forced={made.lever: worked(view.state(made.lever))})
        for x in columns(2):
            dust = found.states[(x, 0, -1)]
            self.assertNotIsInstance(dust, Unknown)
            self.assertEqual(dust.name, "minecraft:redstone_wire")
            self.assertNotEqual(dust.properties["power"], "0")

    def test_reach_finds_every_trapdoor_shut_at_rest_and_open_thrown(self):
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                rule = made.circuit()
                view = self.view(rule)
                cells = list(rule.blocks)
                doors = made.trapdoors
                self.assertEqual(unreached(view, [("switch", [made.lever], doors)],
                                           cells=cells), [])
                report = reach(view, cells, [Trial(
                    "switch", (Driver(made.lever,
                                      worked(view.state(made.lever))),),
                    doors)])
                self.assertEqual(report.unjudged, ())
                self.assertEqual({(each.rest, each.active, each.reached)
                                  for each in report.reaches},
                                 {("shut", "open", True)})
                self.assertEqual(len(report.reaches), width)

    def test_the_twin_leaves_every_trapdoor_unreached(self):
        for width, trap in SAMPLES:
            with self.subTest(width=width, trapdoor=trap):
                made = hatch(width, trap)
                twin = made.twin()
                found = unreached(self.view(twin),
                                  [("switch", [made.lever], made.trapdoors)],
                                  cells=list(twin.blocks))
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [("unreached", door) for door in made.trapdoors])
                self.assertTrue(all(each.reason.endswith(
                    "stays shut, as it is at rest") for each in found))


class FrameTests(SequenceAssertions):

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        """Where a frame lays a local cell: its origin is the floor block
        under local ``(0, 0, 0)``."""
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        for width, trap in SAMPLES:
            made = hatch(width, trap)
            for name, circuit, cells in (
                    ("hatch", made.circuit(), raw(width, trap)),
                    ("twin", made.twin(), raw(width, trap, GLASS))):
                for frame in frames():
                    with self.subTest(width=width, trapdoor=trap, circuit=name,
                                      frame=frame):
                        expected = sorted(
                            (self.laid(frame, cell),
                             str(frame.state(BlockState.parse(text)).canonical()))
                            for cell, text in cells.items())
                        self.assertSequencesEqual(
                            texts(circuit.turned(frame).world_cells()), expected)

    def test_the_ladder_under_every_trapdoor_shares_its_facing(self):
        """The open pose's substitution is the game's ladder rule, which
        holds only where the ladder under an open trapdoor faces as it does:
        so in every frame, each trapdoor and the ladder under it face one
        way, and the ladder hangs on casing on the side opposite."""
        for width in (1, 2):
            made = hatch(width)
            for frame in frames():
                with self.subTest(width=width, frame=frame):
                    placed = made.turned(frame)
                    cells = placed.world_cells()
                    casing = {placed.world_cell(cell)
                              for cell in placed.unplaced().casing}
                    for door in made.trapdoors:
                        x, y, z = placed.world_cell(door)
                        ladder = cells[(x, y - 1, z)]
                        self.assertEqual(ladder.name, "minecraft:ladder")
                        facing = ladder.properties["facing"]
                        self.assertEqual(cells[(x, y, z)].properties["facing"],
                                         facing)
                        step = {"north": (0, 0, -1), "south": (0, 0, 1),
                                "east": (1, 0, 0), "west": (-1, 0, 0)}[facing]
                        self.assertIn((x - step[0], y - 1, z - step[2]), casing)

    def test_eight_layouts_and_one_layout_digest(self):
        """Chiral: the lever stands on one side, so its eight frames place
        eight layouts, each the rule's one layout digest."""
        for (width, trap), (digest, _) in DIGESTS.items():
            with self.subTest(width=width, trapdoor=trap):
                placed = [hatch(width, trap).turned(frame) for frame in frames()]
                self.assertEqual({made.layout_digest() for made in placed},
                                 {digest})
                self.assertEqual(len({made.placed_digest() for made in placed}),
                                 8)


class PassageTests(MachineSceneCase):
    """Who climbs down, by ``HatchEntrance.passage``, which reads the plan
    laid over the world: the same before the hatch is written and after."""

    #: Where the scenes' hatches stand: column 0's trapdoor in the scene's
    #: top course of stone.
    AT = (8, FLOOR, 8)

    OPEN = "with the hatch open nobody climbs from {near} down to {foot} and back"
    SHUT = "with the hatch shut a walk passes from {near} down to {foot}"

    def passage(self, made, frame=None, *, prepare=None, placed=None) -> tuple:
        """``(faults, placed)``: the hatch placed by ``frame`` (facing south
        at :data:`AT` unless told) and ``passage`` over a fresh scene,
        ``prepare(save, placed)`` having shaped it first."""
        placed = placed or made.circuit().turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return made.passage(placed, save), placed

    @staticmethod
    def words(template: str, placed) -> str:
        return template.format(near=placed.world_cell(NEAR),
                               foot=placed.world_cell(FOOT))

    def test_on_stone_it_passes_open_and_not_shut_in_every_frame(self):
        """Open, a walk climbs down to the foot and back with no jump;
        shut, not even a jump reaches the foot -- ``[]``, the same for the
        twin, whose poses are the hatch's."""
        for width, trap in SAMPLES:
            made = hatch(width, trap)
            for frame in frames(self.AT):
                with self.subTest(width=width, trapdoor=trap, frame=frame):
                    faults, _ = self.passage(made, frame)
                    self.assertEqual(faults, [])
            with self.subTest(width=width, trapdoor=trap, circuit="twin"):
                _, save = self.scene()
                twin = made.twin().turned(Frame(self.AT, "south"))
                self.assertEqual(made.passage(twin, save), [])

    def test_the_same_once_the_hatch_is_written(self):
        made = hatch(2)
        placed = made.turned(Frame(self.AT, "east", mirrored=True))
        _, save = self.scene()
        for cell in placed.world_volume():
            save.set_block(*cell, AIR)
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        self.assertEqual(made.passage(placed, save), [])

    def test_the_open_walk_takes_no_jump_and_the_shut_one_any(self):
        survey = sys.modules["heaton_voxel.craft.survey"]
        calls = []
        real = survey.reachable

        def recorded(*args, **kwargs):
            calls.append(kwargs.get("allow_jump"))
            return real(*args, **kwargs)

        with mock.patch.object(survey, "reachable", recorded):
            faults, _ = self.passage(hatch())
        self.assertEqual(faults, [])
        self.assertEqual(calls, [False, True])

    def test_both_walks_keep_to_the_shaft_and_its_near_rim(self):
        """Each walk is bounded by the hatch's columns and the near rim,
        from the foot's row up to ``HEAD_ROOM`` over the rim, and no
        further: a wider box would let the shut walk round the hatch."""
        from heaton_voxel.craft.build._common import HEAD_ROOM

        survey = sys.modules["heaton_voxel.craft.survey"]
        real = survey.reachable
        for width in (1, 2):
            made = hatch(width)
            boxes = []

            def recorded(space, start, low, high, **kwargs):
                boxes.append((tuple(low), tuple(high)))
                return real(space, start, low, high, **kwargs)

            with self.subTest(width=width), \
                    mock.patch.object(survey, "reachable", recorded):
                faults, placed = self.passage(
                    made, Frame(self.AT, "east", mirrored=True))
                self.assertEqual(faults, [])
                corners = [placed.world_cell((x, up, out))
                           for x in made.columns
                           for up in range(-4, HEAD_ROOM + 1)
                           for out in (0, 1)]
                box = (tuple(min(c[i] for c in corners) for i in range(3)),
                       tuple(max(c[i] for c in corners) for i in range(3)))
                self.assertEqual(boxes, [box, box])

    def test_the_open_walk_must_come_back_from_the_foot(self):
        """Reaching the foot is half of it: a foot the open walk reaches
        and cannot leave is the open fault, there and back being the rule."""
        survey = sys.modules["heaton_voxel.craft.survey"]
        real = survey.reachable
        placed_foot = []

        def one_way(*args, **kwargs):
            walked = real(*args, **kwargs)
            if kwargs.get("allow_jump") is False:
                self.assertIn(placed_foot[0], walked.reached)
                return survey.ReachMap(
                    walked.start, walked.box, walked.reached, walked.jumped,
                    set(walked.stranded) | {placed_foot[0]},
                    walked.allow_jump)
            return walked

        made = hatch()
        placed = made.circuit().turned(Frame(self.AT, "south"))
        placed_foot.append(placed.world_cell(FOOT))
        with mock.patch.object(survey, "reachable", one_way):
            faults, _ = self.passage(made, placed=placed)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def altered(self, made, change):
        """``passage`` over a placed hatch whose cells ``change(cells,
        placed)`` has altered: what a hatch of other cells would walk."""
        placed = made.turned(Frame(self.AT, "south"))
        real = Circuit.world_cells

        def world_cells(circuit):
            cells = dict(real(circuit))
            if circuit is placed:
                change(cells, placed)
            return cells

        _, save = self.scene()
        with mock.patch.object(Circuit, "world_cells", world_cells):
            return made.passage(placed, save), placed

    def test_a_trapdoor_with_no_ladder_under_it_is_the_first_fault(self):
        """The open pose lays the ladder under an open trapdoor only where
        the game climbs one: with the ladder under every trapdoor gone, each
        open trapdoor stays a trapdoor, which the walk does not climb
        through. At width 2 one column still climbable is a way down, and
        the walk crosses to the foot along the shaft's bottom."""
        for width in (1, 2):
            made = hatch(width)
            with self.subTest(width=width):
                def no_ladder(cells, placed):
                    for x in made.columns:
                        cells[placed.world_cell((x, -2, 0))] = BlockState(AIR)

                faults, placed = self.altered(made, no_ladder)
                self.assertEqual(faults, [self.words(self.OPEN, placed)])

        def one_gone(cells, placed):
            cells[placed.world_cell((0, -2, 0))] = BlockState(AIR)

        faults, _ = self.altered(hatch(2), one_gone)
        self.assertEqual(faults, [])

    def test_a_trapdoor_of_another_facing_is_the_first_fault(self):
        """A ladder under it of another facing is no ladder to the game's
        rule: turned on its cell, each trapdoor stays an open trapdoor, and
        the climb fails; the shut walk is as it was."""
        for width in (1, 2):
            made = hatch(width)
            for facing in ("north", "east", "west"):
                with self.subTest(width=width, facing=facing):
                    def turned(cells, placed):
                        for door in made.trapdoors:
                            cell = placed.world_cell(door)
                            state = cells[cell]
                            cells[cell] = BlockState(state.name, {
                                **state.properties, "facing": facing})

                    faults, placed = self.altered(made, turned)
                    self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_the_open_pose_follows_the_games_ladder_rule(self):
        trapdoor = BlockState.parse(trapdoor_text(IRON))
        ladder = BlockState.parse(LADDER)
        opened = BlockState.parse(trapdoor_text(IRON, open_=True))
        self.assertEqual(hatches._opened(trapdoor, ladder), ladder)
        for below in (None, BlockState(AIR), BlockState(STONE),
                      BlockState.parse("minecraft:ladder[facing=north]"),
                      BlockState.parse("minecraft:vine[south=true]")):
            with self.subTest(below=below):
                self.assertEqual(hatches._opened(trapdoor, below), opened)

    def test_nobody_standing_on_the_near_rim_is_the_first_alone(self):
        def blocked(save, placed):
            x, y, z = placed.world_cell(NEAR)
            save.set_block(x, y + 1, z, STONE)

        faults, placed = self.passage(hatch(), prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_hatch_set_into_ground_reads_its_volume_as_air(self):
        def buried(save, placed):
            for cell in placed.world_volume():
                save.set_block(*cell, STONE)

        faults, _ = self.passage(hatch(2), prepare=buried)
        self.assertEqual(faults, [])

    def test_a_box_over_a_chunk_only_partly_generated_is_refused(self):
        made = hatch()
        placed = made.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        x, _, z = placed.world_cell(NEAR)
        chunk = save.dimension().chunk(x >> 4, z >> 4)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
        with self.assertRaises(NBTError) as caught:
            made.passage(placed, save)
        self.assertEqual(
            str(caught.exception),
            f"passage walks blocks that are not there yet, which it would read "
            f"as air: chunk ({x >> 4}, {z >> 4}) is only partly generated "
            f"(minecraft:features)")

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        made = hatch()
        for given in (hatch(2).at(*self.AT), hatch(trapdoor=OAK).at(*self.AT),
                      "a hatch"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    made.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <HatchEntrance width=1 "
                    "trapdoor=minecraft:iron_trapdoor casing=minecraft:stone>"),
                    str(caught.exception))


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the hatch, the shipped verdict, play and
    class tables patched empty: written at ``proof="static"`` with its net
    judged reached, and the twin refused as unreached."""

    #: Where the hatch stands: column 0's trapdoor in the scene's top course.
    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def doorstep(placed) -> tuple:
        """The floor block one out from the near rim, which the walk to the
        lever starts from."""
        return placed.world_cell((0, -1, 2))

    def test_each_sample_is_written_at_static_dug_in_in_all_eight_frames(self):
        """Its shaft set into the scene's stone, taken by ``dig=True``, in
        each frame: written at ``static``, every cell as planned, nothing
        unjudged but what the writer never judges of a control -- so the
        net is judged reached -- and ``finish()`` finds no fault and finds
        it at rest; the walk then holds over the world written."""
        for width, trap in SAMPLES:
            made = hatch(width, trap)
            for frame in frames(self.AT):
                with self.subTest(width=width, trapdoor=trap, frame=frame):
                    _, save = self.scene()
                    placed = made.turned(frame)
                    b = Builder(save)
                    result = b.machine(placed, proof="static", dig=True,
                                       doorstep=self.doorstep(placed))
                    self.assertEqual(
                        (result.proof.level, result.proof.digest),
                        ("static", DIGESTS[(width, trap)][0]), str(result.proof))
                    # Each column's trapdoor and two ladders take the stone,
                    # and the lever (and at width 2 the dust) stands in air.
                    self.assertEqual(
                        (result.written, result.already, result.cleared,
                         result.removed),
                        (4, 6, 0, {STONE: 3}) if width == 1
                        else (9, 11, 0, {STONE: 6}))
                    self.assertEqual(result.strokes, ())
                    self.assertEqual(result.unjudged, (ASPECT,))
                    self.assertEqual(placed.verify(save, at_rest=True), [])
                    finished = b.finish()
                    self.assertEqual(
                        (finished.machines, finished.machines_not_at_rest,
                         finished.machines_checked, finished.machines_unjudged),
                        ([], [], 1, []))
                    self.assertEqual(made.passage(placed, save), [])

    def test_without_dig_the_ground_in_its_shaft_is_refused(self):
        _, save = self.scene()
        made = hatch()
        placed = made.at(*self.AT)
        b = Builder(save)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static", doorstep=self.doorstep(placed))
        self.assertIn("3 cells are taken", str(caught.exception))
        self.assertIn("pass dig=True to set it into the ground",
                      str(caught.exception))
        self.assertEqual(b.blocks_set, 0)

    def test_the_twin_is_refused_as_unreached_naming_each_trapdoor(self):
        for width, trap in SAMPLES:
            made = hatch(width, trap)
            for frame in frames(self.AT):
                with self.subTest(width=width, trapdoor=trap, frame=frame):
                    directory, save = self.scene()
                    placed = made.twin().turned(frame)
                    b = Builder(save)
                    save.save()
                    before = regions(directory)
                    drawn = b.rng.getstate()
                    with self.assertRaises(Refused) as caught:
                        b.machine(placed, proof="static", dig=True,
                                  doorstep=self.doorstep(placed))
                    lever = placed.world_cell(made.lever)
                    kind = trap.split(":")[1].replace("_", " ")
                    self.assertEqual(
                        [(fault.kind, fault.net, fault.cell, fault.reason)
                         for fault in caught.exception.faults],
                        sorted(("unreached", "switch", placed.world_cell(door),
                                f"with the lever at {lever} thrown the {kind} "
                                f"at {placed.world_cell(door)} stays shut, as "
                                f"it is at rest")
                               for door in made.trapdoors))
                    self.assertTrue(str(caught.exception).startswith(
                        "machine 'hatch entrance, its power on glass' would not "
                        "be wired as its rule says -- "), str(caught.exception))
                    self.assertNothingWritten(directory, save, b,
                                              before=before, drawn=drawn)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(hatches.__all__, ["HatchEntrance"])


if __name__ == "__main__":
    unittest.main()
