"""Group 11's segment S5: the writer over a circuit holding a charge.

``Builder.machine`` refuses a shelled circuit (``Circuit.shelled()``, the
bench's form of a rule holding a charge) by name at its check 1, whatever
the proof, and judges each ``("fall", cell)`` need -- the cell a flight
spends a charge in -- at its check 5 by rule S: in the nine columns round
the cell the 9 cells under its level are empty, air as the game loads it,
with the plan laid. Water, a ledge or a leaf is a refusal naming the first
cell that is not empty; ground 9 under passes and 8 under does not. A
machine passing S names S in ``MachineResult.unjudged``, a static rule
never run, and ``finish()`` holds the fall again over the world as it then
stands. Check 5 also reads what primes a charge with no signal, which the
TNT's rest rule never reads: fire within the reach its tick burns or
lights a cell beside a charge from, and lava within the reach its random
tick lights one from, for every cell a charge stands in at rest and in
every pose of its flights -- soul fire, which never ticks, passing.

The circuit is the test's own bomber (``tests/test_group11_parts.bomber``:
``FlyingMachine(3)``'s level slime engine carrying a charge its flight out
spends), stood on a scene of ``tests/machine_scene.py`` with a pit dug by
the test under its landing, and its verdict a table made here, so nothing
of the group's rule is assumed and nothing starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import flying, mixin, proven  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _CORRIDOR_CHECK,
    _REARMED,
    _BURN_ASPECT,
    _FALL_ASPECT,
    _FALL_CLEAR,
    _FIRE_REACH,
    _LAVA_REACH,
    _charge_cells,
    _charge_flights,
    _corridor_faults,
    _fall_faults,
    _fall_need,
    _flight_signal_faults,
    _primed_faults,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.motion import Flown  # noqa: E402
from heaton_voxel.craft.build.machines.proof import proof_subject  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import site_class  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_group11_parts import bomber  # noqa: E402

#: Where the bomber stands: the floor block under its local (0, 0, 0), on
#: the scene's top course, in the middle of the scene.
AT = (16, FLOOR, 16)

#: The bomber's frame, and the world cell its charge falls from there:
#: its fall need, which ``test_the_fall_cell`` holds.
FRAME = Frame(AT, "south")
FALL = (23, FLOOR + 1, 17)

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame(AT, facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

AIR = "minecraft:air"
STONE = "minecraft:stone"
WATER = "minecraft:water"
LEAVES = "minecraft:oak_leaves[persistent=true]"
TNT = "minecraft:tnt[unstable=false]"
FIRE = "minecraft:fire"
SOUL_FIRE = "minecraft:soul_fire"
LAVA = "minecraft:lava"

#: The bomber's charge at rest, and where it stands two cycles along its
#: flight out, at ``FRAME``.
CHARGE_AT = (20, FLOOR + 1, 17)
CHARGE_OUT_2 = (22, FLOOR + 1, 17)


def pit(save, fall=FALL, depth: int = _FALL_CLEAR) -> None:
    """Dig the nine columns round ``fall`` ``depth`` cells under its level
    -- 9 by default, the whole of rule S's reach: through the scene's
    stone, and the air under it."""
    x, y, z = fall
    save.fill((x - 1, y - depth, z - 1), (x + 1, y - 1, z + 1), AIR)


def unprimed(real):
    """``motion_check`` with the one fault it gives of a charge carried to
    its landing taken out, the rest as found: the test's bomber carries no
    fuse, so the motion model primes no charge of it and its own flight
    would refuse it there whatever its fall. Patched in only where a test
    writes the bomber, to reach what follows check 5 -- ``finish()`` among
    it -- beside :func:`unfused`, which takes out check 13's own fault of
    the same; :class:`ChargeFlightTests` writes :func:`fused`, which the
    model primes."""
    def check(*args, **given):
        found = real(*args, **given)
        return found._replace(faults=tuple(
            fault for fault in found.faults
            if f"holds {TNT}, where its rule's pose has nothing" not in fault))
    return check


#: The words check 13 refuses a charge its flight spends and the motion
#: model does not prime by (``mixin._primed_faults``).
NOT_PRIMED = "the motion model primes nothing there"


def unfused(real):
    """``_primed_faults`` with the fault it gives of a charge its flight
    spends and the motion model does not prime taken out, the rest as
    found: the test's bomber (``tests.test_group11_parts.bomber``) carries
    no fuse, so the model carries its charge on and check 13 would refuse
    it whatever its fall. Patched in where a test writes that bomber, as
    :func:`unprimed` is; :class:`ChargeFlightTests` writes :func:`fused`
    with the real check."""
    def check(*args, **given):
        return [fault for fault in real(*args, **given)
                if NOT_PRIMED not in fault]
    return check


def fused(distance: int = 3, *, twin: bool = False):
    """The test's bomber with the fuse group 11's rule lays beside its
    landing (DESIGN.md 4.3): obsidian beside the cell the charge is spent
    in, a repeater toward it, powered, on obsidian, and a block of
    redstone behind the repeater -- with ``twin`` the repeater turned
    round, its flight still spending the charge, which the model then does
    not prime."""
    base = bomber(distance)
    x = distance + 4
    toward = "south" if twin else "north"
    return remade_with(base, [
        Part.block((x, 0, 2), "minecraft:obsidian"),
        Part.repeater((x, 0, 3), toward=toward, powered=not twin),
        Part.block((x, -1, 3), "minecraft:obsidian"),
        Part.block((x, 0, 4), "minecraft:redstone_block")])


def remade_with(base, added):
    """``base`` made again with the parts ``added`` beside its own,
    declaring no tiles: the fuse stands in no copy of the flyer's slice of
    corridor, and the writer's proof here is the table made in the test,
    never a tiling."""
    from heaton_voxel.craft.build.machines.circuit import Circuit
    return Circuit(list(base.parts) + list(added), name=base.name,
                   ports=base.ports.values(), volume=base.volume,
                   flights=base.flights)


def checks_made(result) -> str:
    """The ``checks made:`` line of a result's description."""
    (line,) = [line for line in result.describe().splitlines()
               if line.startswith("checks made: ")]
    return line


class WriterCase(MachineSceneCase):
    """A scene with a pit, a worksite over the whole of it, and the
    bomber's verdict at ``run`` in a table patched in for each test."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(mixin, "motion_check",
                                    unprimed(mixin.motion_check))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.unfused = mock.patch.object(mixin, "_primed_faults",
                                         unfused(mixin._primed_faults))
        self.unfused.start()
        self.addCleanup(self.unfused.stop)
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def table(self, made, frame=FRAME) -> None:
        """A pass at ``frame``'s turn and hand, over every class, pinned to
        the turned layout's own digest, as a run of the game would pin
        it: the layout the game runs, the shell of one a flight of which
        spends its charge (``proof.proof_subject``), which is what the
        writer asks the proof of, and ``made`` itself otherwise -- a twin
        that spends nothing, or a shell handed in as it is."""
        if not made.shell and any(flight.spends for flight in made.flights):
            made = made.shelled()
        turned = made.turned(Frame((0, 0, 0), frame.facing,
                                   mirrored=frame.mirrored))
        self.verdicts[made.layout_digest()] = (proven.Verdict(
            facing=frame.facing, mirrored=frame.mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
            positional=True, scenarios=("sortie",),
            scenario_digests=("0" * 64,), failed=None, rule="bomber",
            family="bombers", placed=turned.placed_digest(),
            deterministic=True, launches=2, repeats=5,
            game=proven.GAME_VERSION, data_version=proven.DATA_VERSION),)

    def site(self, dig=pit, **given):
        """``(directory, site, b)``: a fresh scene, ``dig`` run over its
        save and saved, a worksite over the whole of it, and its
        builder."""
        directory, save = self.scene()
        if dig is not None:
            dig(save, **given)
            save.save()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="bomber")
        return directory, site, site.builder()

    def write(self, b, placed, **given):
        given.setdefault("allow_destruction", True)
        return b.machine(placed, doorstep=placed.world_cell(
            flying.FlyingMachine(3).doorstep), **given)

    def refused(self, directory, site, b, placed, kind, *fragments, **given):
        """``placed`` refused as ``kind`` with every one of ``fragments``
        in its words, nothing written."""
        site.save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(kind) as caught:
            self.write(b, placed, **given)
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        self.assertNothingWritten(directory, site.save, b, before=before,
                                  drawn=drawn)
        return caught.exception


class ShellTests(WriterCase):
    """Check 1: a shelled circuit is refused by name, whatever the proof,
    before anything is read -- a verdict pinned to its very layout
    included."""

    def test_a_shelled_circuit_is_refused_by_name(self):
        shelled = bomber().shelled()
        self.assertTrue(shelled.shell)
        for proof in ("static", "run"):
            for frame in (FRAME, FRAMES[-1]):
                with self.subTest(proof=proof, frame=frame):
                    self.verdicts.clear()
                    self.table(shelled, frame)
                    directory, site, b = self.site()
                    self.refused(
                        directory, site, b, shelled.turned(frame), NBTError,
                        "machine 'bomber, shelled' is shelled: "
                        "Circuit.shelled() is the bench's form of a rule "
                        "holding a charge", "no Builder writes",
                        proof=proof)

    def test_it_is_refused_before_the_destruction_flag_is_asked(self):
        directory, site, b = self.site()
        placed = bomber().shelled().turned(FRAME)
        self.refused(directory, site, b, placed, NBTError, "is shelled",
                     allow_destruction=False)

    def test_the_rule_itself_is_no_shell(self):
        self.assertFalse(bomber().shell)
        self.assertFalse(bomber().turned(FRAME).shell)


class FallRuleTests(MachineSceneCase):
    """Rule S itself, ``_fall_faults``, over a scene: every cell of the
    nine columns and nine levels asked, the first that is not empty named,
    and what cannot be read said so."""

    def view(self, dig=pit, **given):
        directory, save = self.scene()
        if dig is not None:
            dig(save, **given)
        return save, PlanView.over(save)

    def test_the_fall_cell(self):
        self.assertEqual(bomber().turned(FRAME).world_needs(),
                         (("fall", FALL),))
        self.assertTrue(_fall_need(("fall", FALL)))
        self.assertFalse(_fall_need(("sky", FALL)))
        self.assertFalse(_fall_need("fall"))
        self.assertEqual(_FALL_CLEAR, 9)

    def test_an_open_pit_passes_and_other_needs_are_passed_over(self):
        save, view = self.view()
        self.assertEqual(_fall_faults(view, (("fall", FALL),)), [])
        self.assertEqual(_fall_faults(view, (("sky", (16, 56, 16)),)), [])

    def test_every_frame_falls_where_its_need_says(self):
        """Each frame's fall cell, its pit dug, passes; undug, the scene's
        top course names the first column of the nine."""
        for frame in FRAMES:
            with self.subTest(frame=frame):
                (need,) = bomber().turned(frame).world_needs()
                save, view = self.view(fall=need[1])
                self.assertEqual(_fall_faults(view, (need,)), [])
                save, view = self.view(dig=None)
                x, y, z = need[1]
                (fault,) = _fall_faults(view, (need,))
                self.assertIn(f"{STONE} stands at {(x - 1, y - 1, z - 1)}",
                              fault)

    def test_each_cell_of_the_nine_columns_and_nine_levels_is_asked(self):
        x, y, z = FALL
        for down in (1, 5, _FALL_CLEAR):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    cell = (x + dx, y - down, z + dz)
                    with self.subTest(cell=cell):
                        save, view = self.view()
                        save.set_block(*cell, STONE)
                        (fault,) = _fall_faults(view, (("fall", FALL),))
                        self.assertIn(f"stands at {cell}", fault)
                        self.assertIn("S is a static rule, never run", fault)

    def test_the_first_cell_downward_is_named(self):
        save, view = self.view()
        x, y, z = FALL
        save.set_block(x + 1, y - 7, z + 1, STONE)
        save.set_block(x - 1, y - 3, z, WATER)
        (fault,) = _fall_faults(view, (("fall", FALL),))
        self.assertIn(f"{WATER}[level=0] stands at {(x - 1, y - 3, z)}",
                      fault)

    def test_the_ninth_cell_under_is_asked_and_the_tenth_is_not(self):
        """By literal cells, not by the constant: stone 9 under the fall
        cell's level is refused, 10 under passes."""
        x, y, z = FALL
        save, view = self.view(depth=12)
        save.set_block(x, y - 9, z, STONE)
        (fault,) = _fall_faults(view, (("fall", FALL),))
        self.assertIn(f"stands at {(x, y - 9, z)}", fault)
        save, view = self.view(depth=12)
        save.set_block(x, y - 10, z, STONE)
        self.assertEqual(_fall_faults(view, (("fall", FALL),)), [])

    def test_past_the_ninth_cell_nothing_is_asked(self):
        save, view = self.view()
        x, y, z = FALL
        save.set_block(x, y - _FALL_CLEAR - 1, z, STONE)
        save.set_block(x + 2, y - 1, z, STONE)
        self.assertEqual(_fall_faults(view, (("fall", FALL),)), [])

    def test_cave_air_is_empty_and_the_void_is_empty(self):
        save, view = self.view()
        x, y, z = FALL
        save.set_block(x, y - 4, z, "minecraft:cave_air")
        self.assertEqual(_fall_faults(view, (("fall", FALL),)), [])
        low = (x, -60, z)
        self.assertEqual(_fall_faults(view, (("fall", low),)), [],
                         "past the world's floor the view answers void air")

    def test_a_cell_that_cannot_be_read_is_said(self):
        save, view = self.view(dig=None)
        edge = (47, 30, 20)
        (fault,) = _fall_faults(view, (("fall", edge),))
        self.assertIn("nothing could be read at (48, 29, 19)", fault)

    def test_one_fault_a_need(self):
        save, view = self.view(dig=None)
        faults = _fall_faults(view, (("fall", FALL), ("fall", (8, 64, 8))))
        self.assertEqual(len(faults), 2)


class FallWriterTests(WriterCase):
    """Check 5 over the bomber's landing: S refused over ground 8 under
    and passed at 9, refused over water, under a ledge and over a leaf,
    each naming the first cell, nothing written; passed, the machine is
    written and its result names S; and ``finish()`` holds the fall again
    over the world as it then stands."""

    def ground(self, save, under: int):
        """The pit, and a block of stone ``under`` cells under the fall
        cell, at its own column."""
        pit(save)
        x, y, z = FALL
        save.set_block(x, y - under, z, STONE)

    def test_ground_8_under_is_refused_and_9_under_is_written(self):
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        x, y, z = FALL
        directory, site, b = self.site(dig=lambda save: self.ground(save, 8))
        self.refused(directory, site, b, placed, Refused,
                     "machine 'bomber' cannot be written where it stands: a "
                     "charge it spends falls from (23, 64, 17), and "
                     f"{STONE} stands at {(x, y - 8, z)}")
        directory, site, b = self.site(
            dig=lambda save: self.ground(save, _FALL_CLEAR + 1))
        result = self.write(b, placed)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertIn("the fall", checks_made(result))
        self.assertIn(_FALL_ASPECT, result.unjudged)
        finished = b.finish()
        self.assertFalse([line for line in finished.machines
                          if "a charge it spends falls" in line],
                         finished.machines)

    def test_stone_9_under_is_refused_and_10_under_is_written(self):
        """The boundary by literal cells: stone at the ninth cell under
        the fall cell's level leaves 8 empty and is refused; at the tenth,
        9 empty, written."""
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        x, y, z = FALL
        directory, site, b = self.site(dig=lambda save: self.ground(save, 9))
        self.refused(directory, site, b, placed, Refused,
                     f"{STONE} stands at {(x, y - 9, z)}")
        directory, site, b = self.site(
            dig=lambda save: self.ground(save, 10))
        result = self.write(b, placed)
        self.assertIn(_FALL_ASPECT, result.unjudged)

    def test_water_a_ledge_and_a_leaf_are_refused(self):
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        x, y, z = FALL
        for cell, block, said in (
                ((x, y - 6, z), WATER, f"{WATER}[level=0]"),
                ((x + 1, y - 1, z + 1), STONE, STONE),
                ((x - 1, y - 2, z), LEAVES, "minecraft:oak_leaves")):
            with self.subTest(block=block, cell=cell):
                def dig(save, cell=cell, block=block):
                    pit(save)
                    save.set_block(*cell, block)
                directory, site, b = self.site(dig=dig)
                self.refused(directory, site, b, placed, Refused,
                             f"a charge it spends falls from {FALL}",
                             f"stands at {cell}", said,
                             "water, a ledge or a leaf is no fall")

    def test_no_pit_is_refused_at_the_top_course(self):
        made = bomber()
        self.table(made)
        directory, site, b = self.site(dig=None)
        x, y, z = FALL
        self.refused(directory, site, b, made.turned(FRAME), Refused,
                     f"{STONE} stands at {(x - 1, y - 1, z - 1)}")

    def test_a_flight_that_spends_nothing_needs_no_fall(self):
        """The twin, which carries its charge home, is not asked S: written
        on the scene's top course with no pit, its result naming neither
        the check nor S."""
        twin = bomber(spends=False)
        self.assertEqual(twin.needs, ())
        self.table(twin)
        directory, site, b = self.site(dig=None)
        result = self.write(b, twin.turned(FRAME))
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertNotIn("the fall", checks_made(result))
        self.assertNotIn(_FALL_ASPECT, result.unjudged)

    def test_finish_holds_the_fall_again(self):
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        directory, site, b = self.site()
        self.write(b, placed)
        x, y, z = FALL
        b.set(x, y - 4, z, STONE)
        finished = b.finish()
        said = [line for line in finished.machines
                if "a charge it spends falls from" in line]
        self.assertTrue(said, finished.machines)
        self.assertIn(f"{STONE} stands at {(x, y - 4, z)}", said[0])


#: Where the unloading station stands in :class:`CargoTests`: the floor
#: block under its local (0, 0, 0), facing south, so its box is (8, 62,
#: 16)..(18, 65, 21), inside the scene.
STATION_AT = (8, FLOOR, 20)

#: A cart's height over its rail's cell's floor, as the game leaves one on
#: a rail.
ON_RAIL = FLOOR + 1.0625


class CargoTests(MachineSceneCase):
    """An :class:`~heaton_voxel.craft.build.machines.unload.UnloadStation`
    laid again over itself after use (S6's check of this segment): its
    cart, written holding ``SAMPLE``, home again holding nothing -- or,
    sent out empty, waiting at its far stop -- and its chest holding the
    load. Check 9 leaves both as play: the cart at rest in a stop is the
    cart whatever it holds, the chest's other contents kept as they stand
    and counted, nothing written, no block entity or entity rewritten; and
    ``finish()`` faults neither, since what a block entity or an entity
    standing already holds is not asked. Its verdict is a table made here,
    so nothing starts the game."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def used(self, *, away: bool = False):
        """``(placed, save, home, stop, chest)``: the station of one unit
        written at :data:`STATION_AT` at ``run`` on a table made here,
        saved; then, as the game leaves it after use, its cart emptied --
        at home, or at rest in its far stop where ``away`` -- and its chest
        holding the load, saved and read back."""
        from heaton_voxel.craft import Builder
        from heaton_voxel.craft.build.machines.unload import UnloadStation
        from heaton_voxel.craft.contents import Contents
        from heaton_voxel.nbt import TAG_COMPOUND, TagList
        from heaton_voxel.world import MinecraftSave
        from tests.test_group10_writer import placed_cart, stored
        from tests.machine_scene import NEWEST
        from tests.test_machine import verdict

        made = UnloadStation(1).circuit()
        frame = Frame(STATION_AT, "south")
        turned = made.turned(Frame((0, 0, 0), frame.facing))
        self.verdicts[made.layout_digest()] = (verdict(
            rule="UnloadStation", family="unloads", scenarios=("unload",),
            seams=frozenset(range(16)), placed=turned.placed_digest()),)
        placed = made.turned(frame)
        (track,) = placed.world_tracks()
        home = track.cart
        (stop,) = [cell for cell in track.stops if cell != home]
        (chest,) = [cell for cell, held
                    in placed.world_block_entities().items()
                    if held.kind == "minecraft:chest"]
        directory, save = self.scene()
        result = Builder(save).machine(placed, dig=True, walk=False)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        save.save()
        save = MinecraftSave.load(directory)
        cart = stored(save, home)
        cart["Items"] = TagList([], element_type=TAG_COMPOUND)
        if away:
            placed_cart(cart, (stop[0] + 0.5, ON_RAIL, stop[2] + 0.5))
        tile = next(entry for entry in save.dimension().chunk(
            chest[0] >> 4, chest[2] >> 4).data["block_entities"]
            if (int(entry["x"]), int(entry["y"]), int(entry["z"])) == chest)
        tile["Items"] = Contents.chest(UnloadStation.SAMPLE).nbt(
            NEWEST)["Items"]
        save.save()
        return placed, MinecraftSave.load(directory), home, stop, chest

    def held(self, save, cart_at, chest):
        """``(cart items, chest items)`` as stored, each as SNBT."""
        from heaton_voxel.snbt import to_snbt
        from tests.test_group10_writer import stored
        tile = PlanView.over(save).block_entity(chest)
        return (to_snbt(stored(save, cart_at).get("Items")),
                to_snbt(tile.get("Items")))

    def test_an_emptied_cart_at_home_and_a_filled_chest_are_play(self):
        from heaton_voxel.craft import Builder
        placed, save, home, stop, chest = self.used()
        before = self.held(save, home, chest)
        b = Builder(save)
        result = b.machine(placed, dig=True, walk=False)
        self.assertEqual((result.written, result.block_entities,
                          result.entities, result.entities_already,
                          result.kept, result.carts),
                         (0, 0, 0, 1, 1, ((home, "left at its stop"),)))
        self.assertEqual(b.blocks_set, 0)
        self.assertEqual(self.held(save, home, chest), before)
        self.assertIn(f"cart: found at rest at {home}, its stop, and left "
                      f"as it stands", result.describe().splitlines())
        # Left as they stand, and counted (W5).
        self.assertEqual(result.holding,
                         ((home, "minecraft:chest_minecart", 0),
                          (chest, "minecraft:chest", 27)))
        self.assertIn(f"holding: the minecraft:chest at {chest} holds 27 "
                      f"items",
                      result.describe().splitlines())
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest),
                         ([], []))
        self.assertEqual(self.held(save, home, chest), before)
        self.assertEqual(placed.verify(save), [])

    def test_a_fresh_write_counts_the_carts_load(self):
        """Written where nothing stood, the cart holds its rule's load,
        ``SAMPLE``'s 27, and the chest nothing."""
        from heaton_voxel.craft import Builder
        from heaton_voxel.craft.build.machines.unload import UnloadStation
        from tests.test_machine import verdict
        made = UnloadStation(1).circuit()
        frame = Frame(STATION_AT, "south")
        turned = made.turned(Frame((0, 0, 0), frame.facing))
        self.verdicts[made.layout_digest()] = (verdict(
            rule="UnloadStation", family="unloads", scenarios=("unload",),
            seams=frozenset(range(16)), placed=turned.placed_digest()),)
        placed = made.turned(frame)
        (track,) = placed.world_tracks()
        (chest,) = [cell for cell, held
                    in placed.world_block_entities().items()
                    if held.kind == "minecraft:chest"]
        directory, save = self.scene()
        result = Builder(save).machine(placed, dig=True, walk=False)
        self.assertEqual(result.holding,
                         ((track.cart, "minecraft:chest_minecart", 27),
                          (chest, "minecraft:chest", 0)))
        self.assertIn(f"holding: the minecraft:chest_minecart at "
                      f"{track.cart} holds 27 items",
                      result.describe().splitlines())

    def test_an_empty_cart_waiting_at_its_far_stop_is_play(self):
        """Sent out empty it stays out (DESIGN.md 4.1, owner question 8):
        left at its other stop, named away from rest and never a fault."""
        from heaton_voxel.craft import Builder
        placed, save, home, stop, chest = self.used(away=True)
        before = self.held(save, stop, chest)
        b = Builder(save)
        result = b.machine(placed, dig=True, walk=False)
        self.assertEqual((result.written, result.block_entities,
                          result.entities, result.entities_already,
                          result.kept, result.carts),
                         (0, 0, 0, 1, 1, ((stop, "left at its other stop"),)))
        done = b.finish()
        self.assertEqual(done.machines, [])
        self.assertEqual(done.machines_not_at_rest,
                         [f"machine 'unload station': not at rest: cart: at "
                          f"{stop}, its other stop"])
        self.assertEqual(self.held(save, stop, chest), before)


class BurnReachTests(unittest.TestCase):
    """The two reaches, held to the bytecode's offsets (javap, 26.4):
    ``FireBlock.tick`` burns its six neighbors and lights cells -1 to 1
    across and -1 to 4 up from itself; ``LavaFluid.randomTick`` lights a
    cell 1 or 2 up and as many across, a walk read here as up to 3, so a
    lava up to 4 under a charge and 4 across is within reach."""

    def test_fire_beside_and_within_its_spread(self):
        for side in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
                     (0, 0, 1), (0, 0, -1)):
            self.assertIn(side, _FIRE_REACH)
        for offset in ((0, 2, 0), (0, -5, 0), (2, -4, 1), (1, 1, 1)):
            with self.subTest(offset=offset):
                self.assertIn(offset, _FIRE_REACH)
        for offset in ((0, 0, 0), (0, 3, 0), (0, -6, 0), (2, 0, 2),
                       (3, 0, 0)):
            with self.subTest(offset=offset):
                self.assertNotIn(offset, _FIRE_REACH)

    def test_lava_beside_and_under(self):
        for offset in ((1, 0, 0), (1, 0, 1), (0, -2, 0), (0, -4, 0),
                       (3, -3, 3), (4, -3, 0)):
            with self.subTest(offset=offset):
                self.assertIn(offset, _LAVA_REACH)
        for offset in ((0, 0, 0), (0, 1, 0), (0, -5, 0), (2, 0, 0),
                       (5, -3, 0)):
            with self.subTest(offset=offset):
                self.assertNotIn(offset, _LAVA_REACH)

    def test_the_charge_cells_at_rest_and_along_its_flights(self):
        charges = _charge_cells(bomber().turned(FRAME))
        self.assertEqual(charges, {
            CHARGE_AT: "at rest",
            (21, FLOOR + 1, 17): "1 cycle along flight 'out'",
            CHARGE_OUT_2: "2 cycles along flight 'out'"})
        self.assertNotIn(FALL, charges, "a spent charge is no block")


class BurnWriterTests(WriterCase):
    """Check 5's reading of fire and lava round the bomber's charge: each
    within reach refused naming the charge, its pose and the source,
    nothing written; just out of reach, or soul fire, written, the result
    naming the check and what else primes a charge; and ``finish()`` holds
    it again over the world as it then stands."""

    def burning(self, cell, block):
        def dig(save):
            pit(save)
            save.set_block(*cell, block)
        return dig

    def test_fire_and_lava_within_reach_are_refused(self):
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        x, y, z = CHARGE_AT
        for cell, block, said, source in (
                ((x, y - 5, z), FIRE, "minecraft:fire[age=0,", "FireBlock"),
                ((x, y - 4, z), LAVA, "minecraft:lava[level=0]",
                 "LavaFluid.randomTick")):
            with self.subTest(block=block):
                directory, site, b = self.site(dig=self.burning(cell, block))
                self.refused(
                    directory, site, b, placed, Refused,
                    "machine 'bomber' cannot be written where it stands: ",
                    f"first: a charge stands at {CHARGE_AT} (at rest), and "
                    f"{said}", f"at {cell} would prime it with no signal",
                    source, "Nothing was written")

    def test_fire_reaching_only_a_pose_of_the_flight_is_refused(self):
        made = bomber()
        self.table(made)
        cell = (23, FLOOR, 19)
        directory, site, b = self.site(dig=self.burning(cell, FIRE))
        self.refused(directory, site, b, made.turned(FRAME), Refused,
                     f"a charge stands at {CHARGE_OUT_2} (2 cycles along "
                     f"flight 'out')", f"at {cell} would prime it")

    def test_out_of_reach_or_soul_fire_is_written(self):
        made = bomber()
        placed = made.turned(FRAME)
        self.table(made)
        x, y, z = CHARGE_AT
        for cell, block in (((x, y - 6, z), FIRE), ((x, y - 5, z), LAVA),
                            ((x, y - 1, z + 2), SOUL_FIRE)):
            with self.subTest(block=block, cell=cell):
                directory, site, b = self.site(dig=self.burning(cell, block))
                result = self.write(b, placed)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertIn("fire and lava", checks_made(result))
                self.assertIn(_BURN_ASPECT, result.unjudged)

    def test_the_twin_is_held_too(self):
        """The twin spends nothing and needs no fall, yet holds a charge:
        fire beside it is refused all the same."""
        twin = bomber(spends=False)
        self.table(twin)
        x, y, z = CHARGE_AT
        directory, site, b = self.site(
            dig=lambda save: save.set_block(x, y - 2, z, FIRE))
        self.refused(directory, site, b, twin.turned(FRAME), Refused,
                     f"a charge stands at {CHARGE_AT} (at rest)",
                     f"at {(x, y - 2, z)} would prime it")

    def test_finish_holds_fire_and_lava_again(self):
        made = bomber()
        self.table(made)
        directory, site, b = self.site()
        self.write(b, made.turned(FRAME))
        x, y, z = CHARGE_AT
        b.set(x, y - 5, z, FIRE)
        finished = b.finish()
        said = [line for line in finished.machines
                if "would prime it with no signal" in line]
        self.assertTrue(said, finished.machines)
        self.assertIn(f"a charge stands at {CHARGE_AT} (at rest)", said[0])


class SpentFinishTests(WriterCase):
    """``finish()``'s machine pass over a bomber home again with its charge
    gone (W4): the last pose of its chain, the rest less what its flight
    out spends. Named once, ``spent: <cell> is empty, where its rule hangs
    its charge``, in place of the engine standing out along ``back``, and
    its other cells compared with the rest, the charge's cell neither
    compared nor asked for."""

    def written(self):
        """``(b, placed)``: the bomber written at :data:`FRAME`."""
        made = bomber()
        self.table(made)
        directory, site, b = self.site()
        placed = made.turned(FRAME)
        self.write(b, placed)
        return b, placed

    def test_home_without_its_charge_it_is_named_spent(self):
        b, placed = self.written()
        b.save.set_block(*CHARGE_AT, AIR)
        finished = b.finish()
        self.assertEqual(finished.machines_not_at_rest,
                         [f"machine 'bomber': not at rest: spent: "
                          f"{CHARGE_AT} is empty, where its rule hangs its "
                          f"charge"])
        self.assertFalse([line for line in finished.machines
                          if str(CHARGE_AT) in line], finished.machines)

    def test_its_dock_levers_thrown_are_expected(self):
        """Home after a sortie, both dock levers stand on: ``finish()``
        reads play through ``standing.played``, so a thrown lever is no
        fault and no line of its own -- only the spent line -- where
        ``verify(at_rest=True)`` names each lever beside it."""
        patcher = mock.patch.object(proven, "PLAYED", PLAYED)
        patcher.start()
        self.addCleanup(patcher.stop)
        b, placed = self.written()
        b.save.set_block(*CHARGE_AT, AIR)
        levers = sorted(cell for cell, state in placed.world_cells().items()
                        if state.name == "minecraft:lever")
        self.assertEqual(len(levers), 2)
        for cell in levers:
            off = placed.world_cells()[cell]
            b.save.set_block(*cell, BlockState(off.name, {
                **off.properties, "powered": "true"}))
        finished = b.finish()
        self.assertEqual(finished.machines, [])
        self.assertEqual(finished.machines_not_at_rest,
                         [f"machine 'bomber': not at rest: spent: "
                          f"{CHARGE_AT} is empty, where its rule hangs its "
                          f"charge"])
        said = placed.verify(b.save, at_rest=True)
        for cell in levers:
            self.assertTrue([line for line in said
                             if line.startswith(f"{cell}: holds ")], said)

    def test_its_other_cells_are_still_compared(self):
        b, placed = self.written()
        b.save.set_block(*CHARGE_AT, AIR)
        # A cell of the rest gone besides the charge: no pose of its
        # flights, so compared with the rest and named.
        (lever,) = sorted(cell for cell, state
                          in placed.world_cells().items()
                          if state.name == "minecraft:lever")[:1]
        b.save.set_block(*lever, AIR)
        finished = b.finish()
        self.assertFalse(any("spent:" in line
                             for line in finished.machines_not_at_rest),
                         finished.machines_not_at_rest)
        self.assertTrue([line for line in finished.machines
                         if line.startswith(f"machine 'bomber': {lever} ")],
                        finished.machines)


class DeliveredFinishTests(MachineSceneCase):
    """``finish()``'s machine pass over an unloading station whose chest
    has been fed in the session that wrote it: what the sinks of the item
    net under a stop hold is play (W4), so the chest is not compared, while
    the net's own hopper is, as every other block entity is. Its verdict is
    a table made here, as :class:`CargoTests`' is."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def fed(self, cell, save):
        """``cell``'s stored block entity, given the station's sample."""
        from heaton_voxel.craft.build.machines.unload import UnloadStation
        from heaton_voxel.craft.contents import Contents
        from tests.machine_scene import NEWEST
        tile = next(entry for entry in save.dimension().chunk(
            cell[0] >> 4, cell[2] >> 4).data["block_entities"]
            if (int(entry["x"]), int(entry["y"]), int(entry["z"])) == cell)
        tile["Items"] = Contents.chest(UnloadStation.SAMPLE).nbt(
            NEWEST)["Items"]

    def written(self):
        """``(b, placed, chest, hopper)``: the station of one unit written
        at :data:`STATION_AT` at ``run`` on a table made here."""
        from heaton_voxel.craft import Builder
        from heaton_voxel.craft.build.machines.standing import (
            _delivery_sinks)
        from heaton_voxel.craft.build.machines.unload import UnloadStation
        from tests.test_machine import verdict
        made = UnloadStation(1).circuit()
        frame = Frame(STATION_AT, "south")
        turned = made.turned(Frame((0, 0, 0), frame.facing))
        self.verdicts[made.layout_digest()] = (verdict(
            rule="UnloadStation", family="unloads", scenarios=("unload",),
            seams=frozenset(range(16)), placed=turned.placed_digest()),)
        placed = made.turned(frame)
        (chest,) = _delivery_sinks(placed)
        (hopper,) = [cell for cell, held
                     in placed.world_block_entities().items()
                     if held.kind == "minecraft:hopper"]
        directory, save = self.scene()
        b = Builder(save)
        b.machine(placed, dig=True, walk=False)
        return b, placed, chest, hopper

    def test_a_chest_fed_since_the_write_is_play(self):
        b, placed, chest, hopper = self.written()
        self.fed(chest, b.save)
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest),
                         ([], []))

    def test_the_nets_own_hopper_is_still_compared(self):
        b, placed, chest, hopper = self.written()
        self.fed(hopper, b.save)
        finished = b.finish()
        self.assertTrue([line for line in finished.machines
                         if line.startswith(f"machine 'unload station': "
                                            f"{hopper}: ")],
                        finished.machines)


class ProofSubjectTests(WriterCase):
    """Check 3 asks the proof of the layout the game ran
    (``proof.proof_subject``): a bomber's flight spends its charge, so its
    subject is its obsidian shell placed by the same frame, every argument
    of ``proof_of`` -- the digests, the box's low corner and size, and so
    the site's hash class -- the shell's, with ``shell=`` passed. The
    verdicts are a table made here, as a run of the game would pin them."""

    def pin(self, layout, *, classes=proven.ALL_CLASSES, seams=range(16),
            frame=FRAME) -> None:
        """A pass of ``layout`` as it is -- shelled or not -- at
        ``frame``'s turn and hand, at ``classes`` and ``seams``."""
        turned = layout.turned(Frame((0, 0, 0), frame.facing,
                                     mirrored=frame.mirrored))
        self.verdicts[layout.layout_digest()] = (proven.Verdict(
            facing=frame.facing, mirrored=frame.mirrored, outcome="pass",
            classes=frozenset(classes), seams=frozenset(seams),
            positional=True, scenarios=("sortie",),
            scenario_digests=("0" * 64,), failed=None, rule="bomber",
            family="bombers", placed=turned.placed_digest(),
            deterministic=True, launches=2, repeats=5,
            game=proven.GAME_VERSION, data_version=proven.DATA_VERSION),)

    @staticmethod
    def classes(placed) -> tuple:
        """``(own, shelled)``: the site's class by the machine's own box
        and by its shell's."""
        def of(circuit):
            low, high = circuit.box(volume=False)
            return site_class(low, tuple(b - a + 1
                                         for a, b in zip(low, high)))
        subject, shell = proof_subject(placed)
        assert shell
        return of(placed), of(subject)

    def test_a_verdict_of_the_machine_alone_is_not_its_proof(self):
        made = bomber()
        self.pin(made)
        directory, site, b = self.site()
        self.refused(directory, site, b, made.turned(FRAME), Refused,
                     "in the obsidian shell the game runs it in",
                     "in an obsidian shell", "proof='static'")

    def test_the_shells_verdict_is_its_proof_and_says_so(self):
        made = bomber()
        self.pin(made.shelled())
        directory, site, b = self.site()
        result = self.write(b, made.turned(FRAME))
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertTrue(result.proof.shell)
        self.assertTrue(str(result.proof).endswith(", in an obsidian shell"),
                        str(result.proof))

    def test_every_frame_asks_its_own_shell(self):
        made = bomber()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                self.verdicts.clear()
                self.pin(made.shelled(), frame=frame)
                placed = made.turned(frame)
                (fall,) = [cell for kind, cell in placed.world_needs()
                           if kind == "fall"]
                directory, site, b = self.site(fall=fall)
                result = self.write(b, placed)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))

    def test_the_sites_class_is_the_shelled_boxs(self):
        made = bomber()
        placed = made.turned(FRAME)
        own, shelled = self.classes(placed)
        self.assertIsNotNone(own)
        self.assertIsNotNone(shelled)
        self.assertNotEqual(own, shelled)
        # Run at the machine's own class alone: not this site.
        self.pin(made.shelled(), classes=(own,), seams=())
        directory, site, b = self.site()
        self.refused(directory, site, b, placed, Refused,
                     "in an obsidian shell")
        # Run at the shell's class alone: this site.
        self.verdicts.clear()
        self.pin(made.shelled(), classes=(shelled,), seams=())
        directory, site, b = self.site()
        result = self.write(b, placed)
        self.assertEqual(result.proof.level, "run", str(result.proof))

    def test_a_twin_that_spends_nothing_is_its_own_subject(self):
        twin = bomber(spends=False)
        placed = twin.turned(FRAME)
        self.assertEqual(proof_subject(placed), (placed, False))
        self.pin(twin)
        directory, site, b = self.site(dig=None)
        result = self.write(b, placed)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertFalse(result.proof.shell)


#: What the game changes of the bomber's blocks in play, patched in for
#: :class:`RearmTests`: a lever left on is the engine's pose still.
PLAYED = {"minecraft:lever": frozenset({"powered"}),
          "minecraft:observer": frozenset({"powered"}),
          "minecraft:redstone_lamp": frozenset({"lit"})}


class RearmTests(WriterCase):
    """Check 9 over a bomber already standing: found home again with its
    charge spent -- the last pose of its chain, the rest less the cell its
    flight out spends -- it is laid again at rest, every cell of its rule,
    its levers off and its charge hung, and ``MachineResult.flights`` says
    ``rearmed``; found in any other pose of a flight it is left as it
    stands."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(proven, "PLAYED", PLAYED)
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def lay(save, cells: dict) -> None:
        for cell, state in sorted(cells.items()):
            save.set_block(*cell, state)

    def levers(self, placed) -> list:
        return sorted(cell for cell, state in placed.world_cells().items()
                      if state.name == "minecraft:lever")

    def test_a_spent_engine_is_rearmed_with_its_levers_off(self):
        made = bomber()
        self.table(made)
        placed = made.turned(FRAME)
        levers = self.levers(placed)
        spent = {cell: state for cell, state in placed.world_cells().items()
                 if cell != CHARGE_AT}
        self.assertEqual(placed.world_flight_pose("back", 3), spent)
        for cell in levers:
            state = spent[cell]
            spent[cell] = BlockState(state.name, {**state.properties,
                                                  "powered": "true"})

        def dig(save):
            pit(save)
            self.lay(save, spent)
        directory, site, b = self.site(dig=dig)
        result = self.write(b, placed)
        self.assertEqual(result.flights, _REARMED)
        self.assertIn("flights: rearmed", result.describe())
        self.assertEqual(str(b.save.get_block(*CHARGE_AT)), TNT)
        for cell in levers:
            self.assertEqual(b.save.get_block(*cell).properties["powered"],
                             "false", cell)
        self.assertEqual(len(levers), 2, "both dock levers thrown")
        self.assertEqual(result.written, 1 + len(levers))
        self.assertEqual(placed.verify(b.save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest),
                         ([], []))

    def test_a_spent_engine_with_its_levers_off_hangs_its_charge(self):
        made = bomber()
        self.table(made)
        placed = made.turned(FRAME)
        spent = {cell: state for cell, state in placed.world_cells().items()
                 if cell != CHARGE_AT}
        directory, site, b = self.site(
            dig=lambda save: (pit(save), self.lay(save, spent)))
        result = self.write(b, placed)
        self.assertEqual(result.flights, _REARMED)
        self.assertEqual(result.written, 1)
        self.assertEqual(str(b.save.get_block(*CHARGE_AT)), TNT)

    def test_one_mid_flight_is_left_as_it_stands(self):
        made = bomber()
        self.table(made)
        placed = made.turned(FRAME)
        pose = placed.world_flight_pose("out", 1)
        directory, site, b = self.site(
            dig=lambda save: (pit(save), self.lay(save, pose)))
        result = self.write(b, placed)
        self.assertEqual(result.flights, ("out", 1))
        self.assertIn("left as it stands", result.describe())
        self.assertEqual(result.written, 0)
        for cell, state in pose.items():
            self.assertEqual(b.save.get_block(*cell), state, cell)
        self.assertNotEqual(str(b.save.get_block(*CHARGE_AT)), TNT)

    def test_one_at_rest_is_left_at_rest(self):
        made = bomber()
        self.table(made)
        placed = made.turned(FRAME)
        directory, site, b = self.site(
            dig=lambda save: (pit(save), self.lay(save,
                                                  placed.world_cells())))
        result = self.write(b, placed)
        self.assertEqual(result.flights, ("rest", 0))
        self.assertEqual(result.written, 0)


#: A cell beside the bomber's corridor at ``FRAME``: two blocks from the
#: observer its flight out carries there at its second cycle, local ``(6,
#: 1, 0)``, past the volume it keeps clear, and four or more from every
#: block it lays at rest, its fuse among them, so the surroundings rule at
#: rest (check 12) never reads it.
BESIDE_CORRIDOR = (22, FLOOR + 2, 14)


class ChargeFlightTests(WriterCase):
    """Check 13's charge half over a flight carrying one, and the writer's
    own source check over its corridor at check 5: the motion model must
    prime exactly the charge each flight spends, where it spends it, in
    its last cycle; ``motion.flight_signals`` must find nothing; and its
    finding nothing is no proof -- a signal source of the world's within
    two blocks of the engine at any pose is refused at check 5 whatever
    ``flight_signals`` says, and a flight that never starts is a fault."""

    def setUp(self):
        super().setUp()
        self.unfused.stop()

    def write(self, b, placed, **given):
        # The fuse's obsidian stands in the scene's top course.
        given.setdefault("dig", True)
        return super().write(b, placed, **given)

    def test_a_fused_bomber_is_written(self):
        made = fused()
        self.table(made)
        directory, site, b = self.site()
        result = self.write(b, made.turned(FRAME))
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertIn(_CORRIDOR_CHECK, checks_made(result))

    def test_a_fuse_the_model_does_not_prime_is_refused(self):
        for made in (bomber(), fused(twin=True)):
            with self.subTest(made=len(made.parts)):
                self.table(made)
                directory, site, b = self.site()
                self.refused(directory, site, b, made.turned(FRAME), Refused,
                             "its pistons would not move as its rule says",
                             "flight 'out' spends the charge it sets down at "
                             f"{FALL} in its last cycle, 3", NOT_PRIMED)

    def test_a_source_beside_the_corridor_is_refused_at_check_5(self):
        made = fused()
        self.table(made)

        def dig(save):
            pit(save)
            save.set_block(*BESIDE_CORRIDOR, "minecraft:redstone_block")
        directory, site, b = self.site(dig=dig)
        # The motion model's signal check is never the only one asked: with
        # it finding nothing, the writer's own check still refuses.
        with mock.patch.object(mixin._motion, "flight_signals",
                               return_value={}):
            caught = self.refused(
                directory, site, b, made.turned(FRAME), Refused,
                "cannot be written where it stands",
                f"minecraft:redstone_block at {BESIDE_CORRIDOR}, a signal "
                f"source the machine does not own",
                "2 cycles along flight 'out'",
                "the writer's own check over the corridor")
        self.assertNotIn("its pistons would not move", str(caught))

    def test_a_plain_block_beside_the_corridor_is_written(self):
        made = fused()
        self.table(made)

        def dig(save):
            pit(save)
            save.set_block(*BESIDE_CORRIDOR, STONE)
        directory, site, b = self.site(dig=dig)
        self.write(b, made.turned(FRAME))

    def test_what_flight_signals_finds_is_refused(self):
        made = fused()
        self.table(made)
        directory, site, b = self.site()
        found = {(1, 2, 3): "a signal of the world's reaches (1, 2, 3)"}
        with mock.patch.object(mixin._motion, "flight_signals",
                               return_value=found):
            self.refused(directory, site, b, made.turned(FRAME), Refused,
                         "its pistons would not move as its rule says",
                         "flight 'out': a signal of the world's reaches "
                         "(1, 2, 3)")


class ChargeFlightModelTests(unittest.TestCase):
    """The helpers of check 13's charge half and the corridor check, over
    the placed bomber alone in empty space (``PlanView.of``)."""

    def flown(self, made):
        placed = made.turned(FRAME)
        view = PlanView.of(placed.world_cells())
        return placed, view, _charge_flights(placed, view)

    def test_the_fused_bomber_primes_its_charge_at_its_last_cycle(self):
        placed, view, flown_all = self.flown(fused())
        self.assertEqual([(flight.name, flown.cycles,
                           [(cycle, cell) for cycle, _, cell in flown.primed])
                          for flight, _, flown in flown_all],
                         [("out", 3, [(3, FALL)]), ("back", 3, [])])
        self.assertEqual(_primed_faults(placed, flown_all), [])
        self.assertEqual(_flight_signal_faults(flown_all), [])
        self.assertEqual(_corridor_faults(view, placed), [])

    def test_a_twin_that_spends_nothing_primes_nothing(self):
        placed, _, flown_all = self.flown(bomber(spends=False))
        self.assertEqual(_primed_faults(placed, flown_all), [])

    def test_a_charge_primed_early_or_elsewhere_is_a_fault(self):
        placed, _, flown_all = self.flown(fused())
        (out, begin, flown), back = flown_all
        early = flown._replace(primed=((1, 1, CHARGE_OUT_2),
                                       (3, 1, FALL)))
        faults = _primed_faults(placed, [(out, begin, early), back])
        self.assertEqual(len(faults), 1, faults)
        self.assertIn(f"primes the charge it sets down at {CHARGE_OUT_2} in "
                      f"cycle 1, where its rule spends a charge only at "
                      f"{FALL} in its last cycle, 3", faults[0])
        late = back[2]._replace(primed=((2, 1, FALL),))
        faults = _primed_faults(placed, [flown_all[0],
                                         (back[0], back[1], late)])
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("its rule spends no charge", faults[0])

    def test_a_flight_cut_short_is_left_to_motion_check(self):
        placed, _, flown_all = self.flown(bomber())
        (out, begin, flown), back = flown_all
        short = flown._replace(cycles=1, torn="cycle 2, travel 1: torn")
        self.assertEqual(_primed_faults(placed, [(out, begin, short)]), [])

    def test_a_source_under_the_engines_slime_is_a_fault(self):
        # A lit torch under the slime at (18, 65, 16) powers it, and the
        # slime conducts to the sticky piston beside it at (18, 65, 17),
        # which the torch, diagonal to it, does not touch: the signal comes
        # through the engine's own block, and check 13 refuses it.
        placed = fused().turned(FRAME)
        cells = placed.world_cells()
        slime, under, piston = ((18, FLOOR + 2, 16), (18, FLOOR + 1, 16),
                                (18, FLOOR + 2, 17))
        self.assertEqual(str(cells[slime]), "minecraft:slime_block")
        self.assertNotIn(under, cells)
        self.assertIn("sticky_piston", str(cells[piston]))
        view = PlanView.of({**cells, under: BlockState.parse(
            "minecraft:redstone_torch[lit=true]")})
        faults = _flight_signal_faults(_charge_flights(placed, view))
        self.assertTrue(any(
            f"flight 'out': a piston of the engine stands at {piston}" in fault
            and "a signal of the world's reaches" in fault
            for fault in faults), faults)

    def test_a_flight_that_never_starts_is_a_fault(self):
        placed, view, flown_all = self.flown(fused())
        flight = flown_all[0][0]
        never = Flown(0, (), view, None, "")
        with mock.patch.object(mixin._motion, "flight_signals",
                               return_value={}) as asked:
            faults = _flight_signal_faults([(flight, view, never)])
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("flight 'out' never starts", faults[0])
        self.assertIn("no proof", faults[0])
        asked.assert_not_called()

    def test_the_corridor_is_read_at_every_pose_but_the_rest(self):
        placed, view, _ = self.flown(fused())
        planned = placed.world_cells()
        for cell, kind in ((BESIDE_CORRIDOR, "minecraft:redstone_block"),
                           (BESIDE_CORRIDOR, "minecraft:lever"),
                           ((23, FLOOR + 3, 17),
                            "minecraft:redstone_torch")):
            with self.subTest(cell=cell, kind=kind):
                self.assertNotIn(cell, planned)
                laid = view.with_cells({cell: BlockState.parse(kind)})
                faults = _corridor_faults(laid, placed)
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(f"at {cell}, a signal source the machine does "
                              f"not own", faults[0])
        # Its own fuse is the machine's, and a plain block is no source.
        laid = view.with_cells({BESIDE_CORRIDOR: BlockState.parse(STONE)})
        self.assertEqual(_corridor_faults(laid, placed), [])

    def test_a_cell_that_cannot_be_read_is_a_fault(self):
        placed, view, _ = self.flown(fused())
        real = view.state

        class Blind:
            def state(self, cell):
                return None if cell == BESIDE_CORRIDOR else real(cell)

            def why(self, cell):
                return "not generated"
        faults = _corridor_faults(Blind(), placed)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn(f"nothing could be read at {BESIDE_CORRIDOR}",
                      faults[0])
        self.assertIn("not generated", faults[0])


def rules_file(directory, *, data=None, raw: bytes | None = None) -> str:
    """Write the scene's ``data/minecraft/game_rules.dat`` as the game
    keeps it -- a gzipped compound holding ``data``, its rules by id -- or
    ``raw`` bytes as they are; the path written."""
    import gzip
    from heaton_voxel import nbt
    from heaton_voxel.nbt import TagCompound, TagInt
    path = os.path.join(directory, "data", "minecraft", "game_rules.dat")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if raw is None:
        root = TagCompound({"data": TagCompound(data or {}),
                            "DataVersion": TagInt(5136)})
        raw = gzip.compress(nbt.encode(root))
    with open(path, "wb") as handle:
        handle.write(raw)
    return path


#: What ``MachineResult.unjudged`` says where a save keeps no
#: ``tnt_explodes`` (check 4).
NO_RULES = ("the world's minecraft:tnt_explodes: no "
            "data/minecraft/game_rules.dat, so the game's default, on, is "
            "taken")
NO_RULE = ("the world's minecraft:tnt_explodes: data/minecraft/"
           "game_rules.dat keeps no such rule, so the game's default, on, "
           "is taken")


class GameRuleTests(WriterCase):
    """Check 4 over a circuit holding a charge: the world's
    ``minecraft:tnt_explodes``, read from ``data/minecraft/game_rules.dat``
    with the lower tier's NBT reader -- off refused, absent taken as the
    game's default and named in ``unjudged``, a file that does not read
    refused naming the cause."""

    def setUp(self):
        super().setUp()
        self.made = bomber()
        self.placed = self.made.turned(FRAME)
        self.table(self.made)

    def test_off_is_refused(self):
        from heaton_voxel.nbt import TagByte
        directory, site, b = self.site()
        rules_file(directory, data={"minecraft:tnt_explodes": TagByte(0)})
        caught = self.refused(directory, site, b, self.placed, Refused,
                              "machine 'bomber' cannot be written: the "
                              "world's minecraft:tnt_explodes is off, so "
                              "nothing primes the charge it holds")
        self.assertIn("carry the charge to its far dock and home",
                      str(caught))

    def test_on_is_written_and_names_nothing(self):
        from heaton_voxel.nbt import TagByte
        directory, site, b = self.site()
        rules_file(directory, data={"minecraft:tnt_explodes": TagByte(1),
                                    "minecraft:keep_inventory": TagByte(0)})
        result = self.write(b, self.placed)
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertFalse([entry for entry in result.unjudged
                          if "tnt_explodes" in entry], result.unjudged)

    def test_a_file_or_a_key_absent_is_the_default_named(self):
        from heaton_voxel.nbt import TagByte
        directory, site, b = self.site()
        result = self.write(b, self.placed)
        self.assertIn(NO_RULES, result.unjudged)
        self.assertIn(f"  {NO_RULES}", result.describe().splitlines())
        directory, site, b = self.site()
        rules_file(directory, data={"minecraft:keep_inventory": TagByte(0)})
        result = self.write(b, self.placed)
        self.assertIn(NO_RULE, result.unjudged)
        self.assertNotIn(NO_RULES, result.unjudged)

    def test_a_file_that_does_not_read_is_refused(self):
        from heaton_voxel.nbt import TagInt
        for raw, data, said in (
                (b"no rules here", None, "does not read"),
                (b"\x1f\x8b\x08\x00cut short", None, "does not read"),
                (None, {"minecraft:tnt_explodes": TagInt(1)}, "no byte")):
            with self.subTest(said=said, raw=raw):
                directory, site, b = self.site()
                rules_file(directory, data=data, raw=raw)
                self.refused(directory, site, b, self.placed, Refused,
                             "machine 'bomber' cannot be written: "
                             "data/minecraft/game_rules.dat", said,
                             "minecraft:tnt_explodes")

    def test_a_cut_short_payload_is_refused_not_raised(self):
        """A valid gzip of an NBT payload cut short: what the reader raises
        on short data -- struct.error, IndexError -- is refused as a file
        that does not read, never a traceback past the writer."""
        import gzip
        from heaton_voxel import nbt
        from heaton_voxel.nbt import TagByte, TagCompound, TagInt
        whole = nbt.encode(TagCompound({
            "data": TagCompound({"minecraft:tnt_explodes": TagByte(1),
                                 "minecraft:keep_inventory": TagByte(0)}),
            "DataVersion": TagInt(5136)}))
        for keep in (len(whole) - 3, len(whole) // 2, 5, 2):
            with self.subTest(keep=keep):
                directory, site, b = self.site()
                rules_file(directory, raw=gzip.compress(whole[:keep]))
                self.refused(directory, site, b, self.placed, Refused,
                             "machine 'bomber' cannot be written: "
                             "data/minecraft/game_rules.dat does not read",
                             "minecraft:tnt_explodes")

    def test_a_circuit_holding_no_charge_reads_no_rules(self):
        """FlyingMachine, which holds no charge, is written over a file
        that does not read: check 4 never opens it."""
        made = flying.FlyingMachine(3).circuit()
        self.table(made)
        directory, site, b = self.site()
        rules_file(directory, raw=b"no rules here")
        result = self.write(b, made.turned(FRAME))
        self.assertFalse([entry for entry in result.unjudged
                          if "tnt_explodes" in entry], result.unjudged)


#: Where the bomber's charge blows at ``FRAME`` over the test's pit, under
#: which the scene is air to the world's floor: :data:`mixin.FUSE_FALL`
#: under the fall cell, in each of the nine columns.
BURST = FALL[1] - mixin.FUSE_FALL


class BlastPointTests(MachineSceneCase):
    """``_burst_points`` and ``_blast_box`` over a scene: each of the nine
    columns followed down to its first block, the burst the cell over it,
    and at most :data:`mixin.FUSE_FALL` under the charge."""

    def points(self, *blocks):
        directory, save = self.scene()
        pit(save)
        for cell in blocks:
            save.set_block(*cell, STONE)
        return mixin._burst_points(PlanView.over(save), (("fall", FALL),))

    def test_over_a_deeper_drop_every_burst_is_80_under(self):
        self.assertEqual(mixin.FUSE_FALL, 80)
        points, faults = self.points()
        self.assertEqual(faults, [])
        x, y, z = FALL
        self.assertEqual(points, tuple((x + dx, BURST, z + dz)
                                       for dx in (-1, 0, 1)
                                       for dz in (-1, 0, 1)))
        self.assertEqual(mixin._blast_box(points),
                         ((x - 9, BURST - 8, z - 9), (x + 9, BURST + 8, z + 9)))

    def test_a_block_80_under_is_landed_on_and_81_under_is_not(self):
        x, y, z = FALL
        points, _ = self.points((x, y - 80, z), (x + 1, y - 81, z + 1),
                                (x - 1, y - 13, z))
        found = {(px, pz): py for px, py, pz in points}
        self.assertEqual(found[(x, z)], y - 79)
        self.assertEqual(found[(x + 1, z + 1)], BURST)
        self.assertEqual(found[(x - 1, z)], y - 12)
        self.assertEqual(mixin._blast_box(points),
                         ((x - 9, BURST - 8, z - 9),
                          (x + 9, y - 12 + 8, z + 9)))

    def test_a_charge_falls_through_water_and_the_box_spans_both(self):
        """Water from 12 under to 40 under one column: the charge falls
        through it, so that column gives the cell over the water and the
        cell 80 under, the lower after the higher, and the box spans
        both."""
        x, y, z = FALL
        directory, save = self.scene()
        pit(save)
        save.fill((x, y - 40, z), (x, y - 12, z), WATER)
        points, faults = mixin._burst_points(PlanView.over(save),
                                             (("fall", FALL),))
        self.assertEqual(faults, [])
        column = [point for point in points if point[::2] == (x, z)]
        self.assertEqual(column, [(x, y - 11, z), (x, BURST, z)])
        self.assertEqual(mixin._blast_box(points),
                         ((x - 9, BURST - 8, z - 9),
                          (x + 9, y - 11 + 8, z + 9)))

    def test_a_passable_block_over_stone_lands_on_the_stone(self):
        """A torch on stone 30 under: the charge passes the torch and lands
        on the stone, so the column gives the cell over the torch and the
        torch's own cell."""
        x, y, z = FALL
        directory, save = self.scene()
        pit(save)
        save.set_block(x, y - 30, z, STONE)
        save.set_block(x, y - 29, z, "minecraft:torch")
        points, _ = mixin._burst_points(PlanView.over(save),
                                        (("fall", FALL),))
        column = [point for point in points if point[::2] == (x, z)]
        self.assertEqual(column, [(x, y - 28, z), (x, y - 29, z)])

    def test_no_fall_no_box(self):
        self.assertEqual(mixin._burst_points(None, (("sky", FALL),)),
                         ((), []))
        self.assertIsNone(mixin._blast_box(()))

    def test_a_cell_that_cannot_be_read_is_a_fault(self):
        x, y, z = FALL
        blind = (x, y - 40, z)

        class Blind:
            def state(self, cell):
                return (None if cell == blind
                        else BlockState.parse(AIR))

            def why(self, cell):
                return "not generated"
        points, faults = mixin._burst_points(Blind(), (("fall", FALL),))
        self.assertEqual(len(points), 8)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn(f"nothing could be read at {blind}", faults[0])

    def test_the_region_files_it_leaves_are_named(self):
        box = ((500, -20, 100), (520, 10, 120))
        held = ["dimensions/minecraft/overworld/region/r.0.0.mca"]
        faults = mixin._blast_faults(
            box, site="here", region_dir="dimensions/minecraft/overworld/"
            "region", paths=held, zones=(), others=(),
            dimension="minecraft:overworld")
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("dimensions/minecraft/overworld/region/r.1.0.mca is "
                      "not in worksite 'here''s snapshot", faults[0])
        # The chunks round the box count: one 10 into its region reaches
        # the region beside.
        self.assertIn("r.0.-1.mca", mixin._blast_faults(
            ((100, -20, 10), (120, 10, 20)), site="here",
            region_dir="dimensions/minecraft/overworld/region", paths=held,
            zones=(), others=(), dimension="minecraft:overworld")[0])
        # ... and so along x: one 10 into its region reaches the region
        # west of it.
        self.assertIn("r.-1.0.mca", mixin._blast_faults(
            ((10, -20, 100), (20, 10, 120)), site="here",
            region_dir="dimensions/minecraft/overworld/region", paths=held,
            zones=(), others=(), dimension="minecraft:overworld")[0])
        self.assertEqual(mixin._blast_faults(
            ((100, -20, 100), (120, 10, 120)), site="here",
            region_dir="dimensions/minecraft/overworld/region", paths=held,
            zones=(), others=(), dimension="minecraft:overworld"), [])

    def test_other_worksites_by_dimension_and_edge(self):
        """A worksite recorded in no dimension meets the box, one in
        another dimension is passed over, and one whose box shares only an
        edge column meets it."""
        from types import SimpleNamespace
        box = ((100, -20, 100), (120, 10, 120))
        held = ["dimensions/minecraft/overworld/region/r.0.0.mca"]

        def faults(*others):
            return mixin._blast_faults(
                box, site="here",
                region_dir="dimensions/minecraft/overworld/region",
                paths=held, zones=(), others=others,
                dimension="minecraft:overworld")

        def other(name, dimension, area):
            return SimpleNamespace(name=name, dimension=dimension, box=area)
        (fault,) = faults(other("old", None, (110, 110, 130, 130)))
        self.assertIn("meets worksite 'old''s box", fault)
        self.assertEqual(faults(other("nether", "minecraft:the_nether",
                                      (110, 110, 130, 130))), [])
        self.assertEqual(len(faults(other("east", "minecraft:overworld",
                                          (120, 100, 140, 120)))), 1)
        self.assertEqual(len(faults(other("south", "minecraft:overworld",
                                          (100, 120, 120, 140)))), 1)
        self.assertEqual(faults(other("beyond", "minecraft:overworld",
                                      (121, 100, 140, 120))), [])
        self.assertEqual(faults(other("backup", None, None)), [])


class BlastWriterTests(WriterCase):
    """The blast box over the bomber written: said in
    ``MachineResult.blast`` and its description, bounded at 80 under the
    charge over a deeper drop; refused where it meets a second worksite's
    box or a protected zone, nothing written."""

    def setUp(self):
        super().setUp()
        self.made = bomber()
        self.placed = self.made.turned(FRAME)
        self.table(self.made)

    def test_the_box_is_bounded_at_80_under_the_charge(self):
        directory, site, b = self.site()
        result = self.write(b, self.placed)
        x, y, z = FALL
        box = ((x - 9, BURST - 8, z - 9), (x + 9, BURST + 8, z + 9))
        self.assertEqual(result.blast, box)
        self.assertIn("the blast", checks_made(result))
        self.assertIn(_FALL_ASPECT, result.unjudged)
        self.assertIn(f"blast (S, a static rule, never run): its charge "
                      f"bursts at y={BURST}, 80 under it "
                      f"at most; the box 8 round it is {box[0]}..{box[1]}",
                      result.describe().splitlines())

    def test_a_shallower_landing_raises_the_box(self):
        x, y, z = FALL

        def dig(save):
            pit(save)
            save.set_block(x + 1, y - 20, z - 1, STONE)
        directory, site, b = self.site(dig=dig)
        result = self.write(b, self.placed)
        self.assertEqual(result.blast, ((x - 9, BURST - 8, z - 9),
                                        (x + 9, y - 19 + 8, z + 9)))
        self.assertIn(f"bursts between y={BURST} and y={y - 19}, 80 under "
                      f"it at most", result.describe())

    def test_a_second_worksites_box_met_is_refused(self):
        directory, site, b = self.site()
        Worksite.open(directory, (30, 20), (40, 40), name="neighbors")
        self.refused(directory, site, b, self.placed, Refused,
                     "machine 'bomber' cannot be written where it stands: "
                     "the blast box", "meets worksite 'neighbors''s box "
                     "(30, 20, 40, 40)", "rule S")

    def test_a_second_worksite_out_of_reach_is_no_fault(self):
        directory, site, b = self.site()
        Worksite.open(directory, (40, 40), (47, 47), name="neighbors")
        result = self.write(b, self.placed)
        self.assertIsNotNone(result.blast)

    def test_a_worksite_kept_outside_the_world_is_its_own(self):
        """A worksite opened with ``directory=`` outside the world is
        listed nowhere: the files its own snapshot holds are read off it,
        so the bomber is written; and a namesake under the world's
        worksites, whose box the blast meets, is somebody else's."""
        import shutil
        import tempfile
        outside = tempfile.mkdtemp(prefix="bomber-site-")
        self.addCleanup(shutil.rmtree, outside, ignore_errors=True)
        directory, save = self.scene()
        pit(save)
        save.save()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="bomber",
                             directory=os.path.join(outside, "bomber"))
        result = self.write(site.builder(), self.placed)
        self.assertIsNotNone(result.blast)

        directory, save = self.scene()
        pit(save)
        save.save()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="bomber",
                             directory=os.path.join(outside, "again"))
        Worksite.open(directory, (30, 20), (40, 40), name="bomber")
        self.refused(directory, site, site.builder(), self.placed, Refused,
                     "meets worksite 'bomber''s box (30, 20, 40, 40)")

    def test_a_protected_zone_met_is_refused(self):
        directory, site, b = self.site()
        x, y, z = FALL
        site.protect((x, BURST - 2, z), (x + 1, BURST - 1, z + 1),
                     name="cellar")
        self.refused(directory, site, b, self.placed, Refused,
                     "the blast box", "meets protected zone 'cellar'")

    def test_a_twin_that_spends_nothing_has_no_blast(self):
        twin = bomber(spends=False)
        self.table(twin)
        directory, site, b = self.site(dig=None)
        Worksite.open(directory, (30, 20), (40, 40), name="neighbors")
        result = self.write(b, twin.turned(FRAME))
        self.assertIsNone(result.blast)
        self.assertNotIn("the blast", checks_made(result))
        self.assertFalse([line for line in result.describe().splitlines()
                          if line.startswith("blast")])


if __name__ == "__main__":
    unittest.main()
