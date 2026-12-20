"""Group 11's segment S4: ``verify``'s two lines and the proof's subject
(DESIGN.md, W4).

**Delivered.** A container cart found on its track holding nothing its
rule does not load, and no more of any item than its rule loads, is at
rest whatever it holds of them: where it holds fewer, ``verify(at_rest=
True)`` says one line, ``delivered: the cart at <cell> holds <n> of the <m>
its rule loads``, after its pose's. What the sinks of the item net that
starts at the hopper under a stop of its track hold is play and is not
compared; a stranger's item in the cart, or more of one, is a complaint as
before, and so is the net's own hopper off its count. Over a small
unloader written here in a 26.4 stone scene (``tests.machine_scene``):
eight rails, a chest cart loaded at home, a hopper under the far stop into
a chest, and the items net ``cargo`` from the hopper to the chest.

**Spent.** An engine found whole at the last pose of the last flight of
its chain, where that pose is the rest less the charge its flight spends,
is at rest but for its charge: ``spent: <cell> is empty, where its rule
hangs its charge``, and ``standing.flight_poses`` reads the pose as the
last of its chain. Over a bomber's shape built here off
``FlyingMachine(3)`` (as ``tests/test_group11_parts.py`` builds it), laid
as a plan over the scene, never written: no Builder writes a charge
without its rules, which are S5's.

**The proof's subject.** ``proof.proof_subject(placed)`` gives the placed
circuit itself where no flight of it spends a charge, and its shelled form
placed by the same frame where one does; ``proof_of(..., shell=True)``
sets ``Proof.shell``, ``str(proof)`` ends ``, in an obsidian shell`` and
``refuse_proof``'s words name the shell; and the site -- hash class, seam
and shifts -- is the shelled box's. Over verdict tables made here, never
the shipped ``proven.py``. Nothing here starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import flying, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Net, SHELL_SHAFT)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    Proof, proof_of, proof_subject, refuse_proof)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, hash_class, nearest_interior)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    flight_poses)
from heaton_voxel.craft.contents import Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError, TagByte  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene, test_machine  # noqa: E402
from tests.test_group10_writer import (  # noqa: E402
    ON_RAIL, placed_cart, stored)

STONE = "minecraft:stone"
IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
COAL = "minecraft:coal"

#: What the unloader's cart is written holding: 24 items.
LOAD = (Stack(IRON, 16), Stack(GOLD, 8))

#: Where the unloader is laid, its home stop, its far stop, the hopper
#: under the far stop and the chest it feeds.
AT = (8, 63, 8)
HOME = (8, 64, 8)
FAR = (12, 64, 8)
HOPPER = (12, 63, 8)
CHEST = (12, 63, 9)

#: The DataVersion the scene's chunks and entities are stored at.
DV = machine_scene.NEWEST

#: Where the bomber's charge rests: under the lead half's outer slime.
CHARGE = (4, 0, 1)

#: The floor block the bomber is laid on, in the scene's open air.
SKY = (4, 90, 4)

GAME = proven.GAME_VERSION
WHAT = "machine 'bomber'"


def unloader(n: int = 5) -> Circuit:
    """``n`` rails running east from ``(0, 0, 0)`` on a stone casing
    course, a block of stone beyond each stop, the cell over every rail
    kept clear; a chest cart loaded with :data:`LOAD` at the home stop
    ``(0, 0, 0)``; under the far stop a hopper into a chest south of it,
    and the items net ``cargo`` from that hopper to the chest -- the net a
    cart's load is delivered into."""
    far = n - 1
    parts = [Part.block((a, -1, 0), STONE, casing=True)
             for a in range(-1, n + 1) if a != far]
    parts += [Part.block((-1, 0, 0), STONE), Part.block((n, 0, 0), STONE)]
    parts += [Part.rail((a, 0, 0), ("east", "west")) for a in range(n)]
    parts += [Part.hopper((far, -1, 0), into="south"),
              Part.chest((far, -1, 1), front="south")]
    parts.append(Part.cart((0, 0, 0), kind="chest", items=LOAD))
    return Circuit(parts, name="unloader",
                   volume={(a, 1, 0): "access" for a in range(n)},
                   nets=[Net("cargo", ((far, -1, 0),), ((far, -1, 1),),
                             kind="items")])


def bomber(distance: int = 3, *, spends: bool = True) -> Circuit:
    """``FlyingMachine(distance)``'s level slime engine carrying a charge
    under its lead half's outer slime, its flight out spending it
    (``spends=False`` for the twin's, which carries it home), the cells
    the charge passes through kept as ``flight``."""
    base = flying.FlyingMachine(distance).circuit()
    volume = dict(base.volume)
    del volume[CHARGE]
    for x in range(CHARGE[0] + 1, CHARGE[0] + distance + 1):
        volume[(x, 0, 1)] = "flight"
    out, back = base.flights
    out = out._replace(carries=out.carries + (CHARGE,),
                       spends=(CHARGE,) if spends else ())
    return Circuit(list(base.parts) + [Part.tnt(CHARGE)], name="bomber",
                   ports=base.ports.values(), volume=volume,
                   flights=[out, back], tiles=base.tiles)


def with_side_net(rule: Circuit) -> Circuit:
    """``rule`` with a hopper beside its line at ``(1, -1, 2)`` into a
    chest south of it, and the items net ``side`` between them: an item
    net that does not start under a stop, whose chest is held to its count
    as every container is."""
    parts = list(rule.parts) + [Part.hopper((1, -1, 2), into="south"),
                                Part.chest((1, -1, 3), front="south")]
    return Circuit(parts, name=rule.name, volume=rule.volume,
                   nets=list(rule.nets) + [
                       Net("side", ((1, -1, 2),), ((1, -1, 3),),
                           kind="items")])


def with_hopper_cart(rule: Circuit) -> Circuit:
    """``rule`` with its cart a hopper cart holding 16 iron ingots."""
    parts = [part for part in rule.parts if part.kind != "cart"]
    parts.append(Part.cart((0, 0, 0), kind="hopper",
                           items=(Stack(IRON, 16),)))
    return Circuit(parts, name=rule.name, volume=rule.volume,
                   nets=rule.nets)


def one_way(rule: Circuit) -> Circuit:
    """``rule`` flying out alone, its charge spent and no flight home."""
    out = rule.flights[0]
    return Circuit(list(rule.parts), name="one way",
                   ports=rule.ports.values(), volume=rule.volume,
                   flights=[out], tiles=rule.tiles)


def going_on(rule: Circuit) -> Circuit:
    """``rule`` with a third flight, ``again``, out once more after its
    flight home: a chain that does not end at home."""
    out, back = rule.flights
    again = out._replace(name="again", port="recall", after="back",
                         carries=(), spends=())
    return Circuit(list(rule.parts), name="going on",
                   ports=rule.ports.values(), volume=rule.volume,
                   flights=[out, back, again], tiles=rule.tiles)


def items_tag(items):
    """The ``Items`` list a chest stores holding ``items``, at :data:`DV`."""
    return Contents.chest(items).nbt(DV)["Items"]


def tile_at(save, cell):
    """The block entity stored at ``cell``, its chunk kept loaded so a
    change made to it is the world's."""
    data = save.dimension().chunk(cell[0] >> 4, cell[2] >> 4).data
    return next(entry for entry in data["block_entities"]
                if (int(entry["x"]), int(entry["y"]), int(entry["z"]))
                == cell)


def size_of(box) -> tuple:
    low, high = box
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def verdict(facing="south", mirrored=False, **fields):
    """A pass at every hash class at one turn and hand, unless told."""
    made = dict(facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=True, scenarios=("sortie",),
                scenario_digests=("e" * 64,), failed=None, rule="bomber",
                family="bombers", placed="b" * 64, deterministic=True,
                launches=2, repeats=5, game=GAME,
                data_version=proven.DATA_VERSION)
    made.update(fields)
    return proven.Verdict(**made)


def looked_up(subject, shell, table, **arguments) -> Proof:
    """``proof_of`` as the writer asks it of ``subject``, every argument
    the subject's: its digests and the low corner and size of its cells'
    box."""
    low, high = subject.box(volume=False)
    frame = subject.frame
    return proof_of(subject.layout_digest(), facing=frame.facing,
                    mirrored=frame.mirrored, placed=subject.placed_digest(),
                    reference=low, size=size_of((low, high)),
                    world_version=proven.DATA_VERSION, verdicts=table,
                    shell=shell, **arguments)


def site_where(want_shell_interior: bool, want_plain_interior: bool,
               facing: str = "south") -> Frame:
    """The first frame, walking south along a row of origins at x 4 and y
    90 -- each step 961 along the hash, so the row crosses its seams -- at
    which the bomber's shelled box is interior or not as asked, and its
    own cells' box likewise."""
    rule = bomber()
    shelled = rule.shelled()
    for z in range(0, 4096):
        frame = Frame((4, 90, z), facing)
        plain = rule.turned(frame).box(volume=False)
        boxed = shelled.turned(frame).box(volume=False)
        if (hash_class(boxed[0], size_of(boxed)).interior
                == want_shell_interior
                and hash_class(plain[0], size_of(plain)).interior
                == want_plain_interior):
            return frame
    raise AssertionError("no such site in the row")


class DeliveredTests(test_machine.WriterCase):
    """A container cart that has given up part or all of its load."""

    def laid(self, rule=None):
        """``(directory, save)``: a fresh scene with ``rule``, by default
        the unloader, written at :data:`AT`, saved and read back."""
        directory, save, b = self.session()
        b.machine((rule or unloader()).at(*AT), proof="static", walk=False,
                  dig=True)
        save.save()
        return directory, MinecraftSave.load(directory)

    def changed(self, directory, save, *, cart=None, pos=None, chest=None,
                hopper=None):
        """``save`` with its cart's items, its place, the chest's or the
        hopper's items changed as given, saved and read back."""
        if cart is not None or pos is not None:
            tag = stored(save, HOME)
            if cart is not None:
                tag["Items"] = items_tag(cart)
            if pos is not None:
                placed_cart(tag, pos)
        if chest is not None:
            tile_at(save, CHEST)["Items"] = items_tag(chest)
        if hopper is not None:
            tile_at(save, HOPPER)["Items"] = items_tag(hopper)
        save.save()
        return MinecraftSave.load(directory)

    def test_as_written_it_is_at_rest_and_says_nothing(self):
        directory, save = self.laid()
        placed = unloader().at(*AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(placed.verify(save), [])

    def test_a_cart_that_gave_up_part_of_its_load_says_one_line(self):
        """At its far stop, after its pose's line, and at home alone; the
        chest it delivered into holding what it gave up, never compared;
        and nothing at all with ``at_rest=False``."""
        cases = (
            ((FAR[0] + 0.5, ON_RAIL, FAR[2] + 0.5), (Stack(GOLD, 6),),
             ["cart: at (12, 64, 8), its other stop",
              "delivered: the cart at (12, 64, 8) holds 6 of the 24 its "
              "rule loads"]),
            ((FAR[0] + 0.5, ON_RAIL, FAR[2] + 0.5), (),
             ["cart: at (12, 64, 8), its other stop",
              "delivered: the cart at (12, 64, 8) holds 0 of the 24 its "
              "rule loads"]),
            (None, (Stack(IRON, 3), Stack(GOLD, 8)),
             ["delivered: the cart at (8, 64, 8) holds 11 of the 24 its "
              "rule loads"]),
        )
        placed = unloader().at(*AT)
        for pos, left, lines in cases:
            with self.subTest(pos=pos, left=left):
                directory, save = self.laid()
                save = self.changed(directory, save, cart=left, pos=pos,
                                    chest=(Stack(IRON, 16),))
                self.assertEqual(placed.verify(save, at_rest=True), lines)
                self.assertEqual(placed.verify(save), [])

    def test_its_whole_load_in_other_slots_says_nothing(self):
        directory, save = self.laid()
        save = self.changed(directory, save,
                            cart=(Stack(GOLD, 8), Stack(IRON, 10),
                                  Stack(IRON, 6)))
        self.assertEqual(unloader().at(*AT).verify(save, at_rest=True), [])

    def test_a_strangers_item_or_more_of_one_is_a_complaint(self):
        placed = unloader().at(*AT)
        for held in ((Stack(IRON, 16), Stack(GOLD, 8), Stack(COAL, 1)),
                     (Stack(IRON, 2), Stack(COAL, 1)),
                     (Stack(IRON, 17), Stack(GOLD, 8)),
                     (Stack(IRON, 16).named("loot"),)):
            with self.subTest(held=held):
                directory, save = self.laid()
                save = self.changed(directory, save, cart=held)
                found = placed.verify(save, at_rest=True)
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(
                    "(8, 64, 8): the minecraft:chest_minecart there is a "
                    "chest minecart"), found[0])
                self.assertIn("where the rule has a chest minecart",
                              found[0])
                self.assertFalse(any(line.startswith("delivered:")
                                     for line in found))

    def test_the_nets_sinks_are_play_and_its_hopper_is_not(self):
        """The chest the net delivers into holds what it holds, the cart
        full or not; the hopper the net starts at, off its count, is a
        complaint as a sorter's filter or gate off its count is."""
        placed = unloader().at(*AT)
        directory, save = self.laid()
        save = self.changed(directory, save, chest=(Stack(COAL, 64),))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        directory, save = self.laid()
        save = self.changed(directory, save, hopper=(Stack(IRON, 1),))
        found = placed.verify(save, at_rest=True)
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith(
            "(12, 63, 8): its minecraft:hopper holds"), found[0])

    def test_only_the_net_under_a_stop_is_play(self):
        """An item net that does not start at the hopper under a stop --
        a hopper beside the line into a chest of its own -- delivers no
        cart's load: its chest off its count is a complaint, while the
        cargo chest beside it holding the same is not."""
        rule = with_side_net(unloader())
        placed = rule.at(*AT)
        directory, save = self.laid(rule)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        tile_at(save, (9, 63, 11))["Items"] = items_tag((Stack(COAL, 64),))
        save = self.changed(directory, save, chest=(Stack(COAL, 64),))
        self.assertEqual(placed.verify(save, at_rest=True), [
            "(9, 63, 11): its minecraft:chest holds 64 coal in slot 0, "
            "where the rule has empty"])

    def test_a_hopper_cart_switched_otherwise_is_a_complaint(self):
        """A hopper cart holding fewer of its load is delivered; holding
        as few with its ``Enabled`` not its rule's, it is a complaint."""
        rule = with_hopper_cart(unloader())
        placed = rule.at(*AT)
        directory, save = self.laid(rule)
        save = self.changed(directory, save, cart=(Stack(IRON, 3),))
        self.assertEqual(placed.verify(save, at_rest=True), [
            "delivered: the cart at (8, 64, 8) holds 3 of the 16 its rule "
            "loads"])
        stored(save, HOME)["Enabled"] = TagByte(0)
        save.save()
        save = MinecraftSave.load(directory)
        found = placed.verify(save, at_rest=True)
        self.assertEqual(found, [
            "(8, 64, 8): the minecraft:hopper_minecart there is a hopper "
            "minecart, holding 3 iron_ingot in slot 0, disabled, where the "
            "rule has a hopper minecart, holding 16 iron_ingot in slot 0"])

    def test_a_cart_off_its_track_is_never_delivered(self):
        """A chest cart that stands in a cell of its own, on no track, is
        held to its load as before: fewer of it is a complaint."""
        parts = [Part.block((0, -1, 0), STONE, casing=True),
                 Part.cart((0, 0, 0), kind="chest", items=LOAD)]
        lone = Circuit(parts, name="lone cart")
        directory, save, b = self.session()
        b.machine(lone.at(20, 63, 20), proof="static", walk=False)
        tag = stored(save, (20, 64, 20))
        tag["Items"] = items_tag((Stack(GOLD, 8),))
        save.save()
        save = MinecraftSave.load(directory)
        found = lone.at(20, 63, 20).verify(save, at_rest=True)
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith(
            "(20, 64, 20): the minecraft:chest_minecart there is"), found[0])


class SpentTests(machine_scene.MachineSceneCase):
    """An engine home again with its charge gone, laid as a plan over the
    scene's open air."""

    def overlay(self, placed, *gone) -> dict:
        """The placed circuit's cells as a plan, each of ``gone`` air."""
        laid = dict(placed.world_cells())
        for cell in gone:
            laid[cell] = BlockState("minecraft:air")
        return laid

    def test_home_without_its_charge_it_is_at_rest_but_for_it(self):
        directory, save = self.scene()
        for frame in (Frame(SKY), Frame(SKY, "west", mirrored=True)):
            with self.subTest(frame=frame):
                placed = bomber().turned(frame)
                charge = placed.world_cell(CHARGE)
                laid = self.overlay(placed, charge)
                self.assertEqual(
                    placed.verify(save, overlay=laid, at_rest=True),
                    [f"spent: {charge} is empty, where its rule hangs its "
                     f"charge"])
                self.assertEqual(placed.verify(save, overlay=laid), [])

    def test_flight_poses_reads_it_as_the_last_pose_of_its_chain(self):
        directory, save = self.scene()
        placed = bomber().turned(Frame(SKY))
        laid = self.overlay(placed, placed.world_cell(CHARGE))
        view = PlanView.over(save, overlay=laid)
        back = next(f for f in placed.world_flights() if f.name == "back")
        self.assertEqual(back.after, "out")
        self.assertEqual(flight_poses(placed, view), ("back", back.cycles))
        self.assertEqual(flight_poses(placed, PlanView.over(
            save, overlay=self.overlay(placed))), ("rest", 0))

    def test_whole_it_is_at_rest_and_out_it_is_not(self):
        directory, save = self.scene()
        placed = bomber().turned(Frame(SKY))
        self.assertEqual(placed.verify(save, overlay=self.overlay(placed),
                                       at_rest=True), [])
        out = next(f for f in placed.world_flights() if f.name == "out")
        pose = placed.world_flight_pose("out", out.cycles)
        laid = {cell: BlockState("minecraft:air")
                for cell in placed.world_cells()}
        laid.update(pose)
        self.assertEqual(placed.verify(save, overlay=laid, at_rest=True),
                         [f"flight 'out': not at rest -- the engine stands "
                          f"{out.cycles} blocks out along 'out'"])

    def test_its_levers_thrown_are_complaints_beside_the_spent_line(self):
        """At rest means levers off, as for every machine: home after a
        sortie with both dock levers on, each lever is its own complaint,
        in cell order with the spent line, and ``at_rest=False`` says
        nothing."""
        directory, save = self.scene()
        placed = bomber().turned(Frame(SKY))
        charge = placed.world_cell(CHARGE)
        laid = self.overlay(placed, charge)
        levers = sorted(cell for cell, state in laid.items()
                        if state.name == "minecraft:lever")
        self.assertEqual(len(levers), 2)
        lines = {}
        for cell in levers:
            off = laid[cell]
            on = BlockState(off.name, {**off.properties, "powered": "true"})
            laid[cell] = on
            lines[cell] = f"{cell}: holds {on}, where the rule has {off}"
        view = PlanView.over(save, overlay=laid)
        back = next(f for f in placed.world_flights() if f.name == "back")
        self.assertEqual(flight_poses(placed, view), ("back", back.cycles))
        said = dict(lines)
        said[charge] = (f"spent: {charge} is empty, where its rule hangs "
                        f"its charge")
        self.assertEqual(placed.verify(save, overlay=laid, at_rest=True),
                         [said[cell] for cell in sorted(said)])
        self.assertEqual(placed.verify(save, overlay=laid), [])

    def test_a_one_way_spender_at_its_far_dock_is_not_at_rest(self):
        """A chain of one flight, out alone spending its charge: at the
        last pose of its chain it is far from home, not the rest less its
        charge, so it stands out along ``out`` and is not spent."""
        directory, save = self.scene()
        placed = one_way(bomber()).turned(Frame(SKY))
        out = placed.world_flights()[0]
        laid = {cell: BlockState("minecraft:air")
                for cell in placed.world_cells()}
        laid.update(placed.world_flight_pose("out", out.cycles))
        self.assertEqual(flight_poses(placed, PlanView.over(
            save, overlay=laid)), ("out", out.cycles))
        self.assertEqual(placed.verify(save, overlay=laid, at_rest=True),
                         [f"flight 'out': not at rest -- the engine stands "
                          f"{out.cycles} blocks out along 'out'"])

    def test_part_way_home_it_is_not_spent(self):
        """One cycle into its flight home it stands out along ``back``."""
        directory, save = self.scene()
        placed = bomber().turned(Frame(SKY))
        laid = {cell: BlockState("minecraft:air")
                for cell in placed.world_cells()}
        laid.update(placed.world_flight_pose("back", 1))
        self.assertEqual(flight_poses(placed, PlanView.over(
            save, overlay=laid)), ("back", 1))
        self.assertEqual(placed.verify(save, overlay=laid, at_rest=True),
                         ["flight 'back': not at rest -- the engine stands "
                          "1 block out along 'back'"])

    def test_home_with_a_flight_still_to_come_it_is_not_spent(self):
        """Where a flight starts after the one home, the chain has not
        ended at home: the engine there without its charge is in a pose of
        that flight, not spent."""
        directory, save = self.scene()
        placed = going_on(bomber()).turned(Frame(SKY))
        back = next(f for f in placed.world_flights() if f.name == "back")
        laid = self.overlay(placed, placed.world_cell(CHARGE))
        self.assertEqual(flight_poses(placed, PlanView.over(
            save, overlay=laid)), ("back", back.cycles))
        self.assertEqual(placed.verify(save, overlay=laid, at_rest=True),
                         [f"flight 'back': not at rest -- the engine stands "
                          f"{back.cycles} blocks out along 'back'"])

    def test_a_twin_that_spends_nothing_without_its_charge_is_in_no_pose(
            self):
        directory, save = self.scene()
        placed = bomber(spends=False).turned(Frame(SKY))
        charge = placed.world_cell(CHARGE)
        found = placed.verify(save, overlay=self.overlay(placed, charge),
                              at_rest=True)
        self.assertTrue(found[0].startswith("its flights: in no pose"),
                        found)
        self.assertFalse(any(line.startswith("spent:") for line in found))

    def test_another_cell_gone_is_no_spent_engine(self):
        directory, save = self.scene()
        placed = bomber().turned(Frame(SKY))
        charge = placed.world_cell(CHARGE)
        other = next(cell for cell in sorted(placed.world_cells())
                     if cell != charge)
        found = placed.verify(save, overlay=self.overlay(placed, charge,
                                                         other),
                              at_rest=True)
        self.assertFalse(any(line.startswith("spent:") for line in found),
                         found)
        self.assertTrue(found)


class SubjectTests(unittest.TestCase):
    """``proof_subject``: the circuit itself, or its shell at its frame."""

    def test_a_circuit_that_spends_nothing_is_its_own_subject(self):
        for rule in (bomber(spends=False), flying.FlyingMachine(3).circuit(),
                     unloader()):
            with self.subTest(rule=rule.name):
                placed = rule.at(*AT)
                subject, shell = proof_subject(placed)
                self.assertIs(subject, placed)
                self.assertIs(shell, False)

    def test_one_that_spends_a_charge_is_its_shell_at_the_same_frame(self):
        rule = bomber()
        for facing, mirrored in FRAMES:
            frame = Frame((20, 90, -4), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                placed = rule.turned(frame)
                subject, shell = proof_subject(placed)
                self.assertIs(shell, True)
                self.assertEqual(subject, rule.shelled().turned(frame))
                self.assertTrue(subject.shell)
                self.assertEqual(subject.frame, frame)
                self.assertEqual(subject.layout_digest(),
                                 rule.shelled().layout_digest())
                # The subject's corner and size are the shelled box's: the
                # claim, its fall cell among it, grown one cell for the
                # walls and lowered SHELL_SHAFT more.
                low, high = subject.box(volume=False)
                claim = placed.claim()
                ys = [y for _, y, _ in claim]
                self.assertEqual(low[1], min(ys) - SHELL_SHAFT - 1)
                self.assertEqual(high[1], max(ys) + 1)
                for axis in (0, 2):
                    values = [cell[axis] for cell in claim]
                    self.assertEqual((low[axis], high[axis]),
                                     (min(values) - 1, max(values) + 1))
                self.assertEqual(subject.corner(), low)
                self.assertNotEqual(subject.corner(), placed.corner())
                self.assertNotEqual(size_of((low, high)),
                                    size_of(placed.box(volume=False)))

    def test_what_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            proof_subject(bomber())
        self.assertIn("is not placed", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            proof_subject(bomber().shelled().at(*AT))
        self.assertIn("is shelled already", str(caught.exception))


class ShellProofTests(unittest.TestCase):
    """``proof_of(..., shell=True)`` over a verdict table made here."""

    def test_the_field_is_last_and_false_by_default(self):
        self.assertEqual(Proof._fields[-1], "shell")
        proof = Proof("run", GAME, "south", False, "a" * 64, 0, 0, (), None,
                      "why")
        self.assertIs(proof.shell, False)
        self.assertEqual(str(proof), f"run, {GAME}: why")
        self.assertEqual(str(proof._replace(shell=True)),
                         f"run, {GAME}: why, in an obsidian shell")

    def test_run_over_the_shell_says_so(self):
        frame = site_where(True, True)
        subject, shell = proof_subject(bomber().turned(frame))
        table = {subject.layout_digest(): (verdict(
            placed=subject.placed_digest()),)}
        found = looked_up(subject, shell, table)
        self.assertEqual((found.level, found.reason, found.shell),
                         ("run", "", True))
        site = hash_class(*[subject.corner(),
                            size_of(subject.box(volume=False))])
        self.assertEqual(found.site_class, site.index)
        self.assertTrue(str(found).endswith(", in an obsidian shell"))
        self.assertEqual(str(found), (
            f"run, {GAME}: the game ran this exact layout facing south, at "
            f"all 256 hash classes (this site's is {site.index}), and its "
            f"scenario sortie came out as the rule says, in an obsidian "
            f"shell"))
        plain = looked_up(subject, False, table)
        self.assertEqual(plain._replace(shell=True), found)
        self.assertFalse(str(plain).endswith("shell"))
        self.assertIsNone(refuse_proof(found, "run", WHAT, table))

    def test_shell_is_a_bool(self):
        frame = site_where(True, True)
        subject, _ = proof_subject(bomber().turned(frame))
        for value in (1, "yes", None):
            with self.subTest(value=value):
                with self.assertRaises(NBTError) as caught:
                    looked_up(subject, value, {})
                self.assertIn("shell= is True for a shelled layout",
                              str(caught.exception))

    def test_a_seamed_shell_names_the_shifts_over_its_own_box(self):
        """Where the machine's own cells stand at an interior site and its
        shell's box crosses a seam, the site is the shell's: seamed, and
        the shifts named those that move the shell's box."""
        frame = site_where(False, True)
        placed = bomber().turned(frame)
        subject, shell = proof_subject(placed)
        low, size = subject.corner(), size_of(subject.box(volume=False))
        shifts = nearest_interior(low, size)
        own = nearest_interior(placed.corner(),
                               size_of(placed.box(volume=False)))
        self.assertEqual(own, ((0, 0, 0),))
        self.assertTrue(shifts)
        self.assertNotEqual(shifts, own)
        table = {subject.layout_digest(): (verdict(
            placed=subject.placed_digest()),)}
        found = looked_up(subject, shell, table)
        site = hash_class(low, size)
        words = [str(shift) for shift in shifts]
        moves = (", ".join(words[:-1]) + " or " + words[-1]
                 if len(words) > 1 else words[0])
        self.assertEqual((found.level, found.reason, found.site_class),
                         ("static", "site", None))
        self.assertEqual(found.why, (
            f"this site is {site}: its footprint crosses a hash seam, where "
            f"the game did not run this layout facing south; moved by "
            f"{moves} it stands on an interior site"))
        self.assertTrue(str(found).endswith(", in an obsidian shell"))
        # Moved by the first shift it names, the shell's box is interior
        # and the verdict covers it.
        moved = Frame(tuple(a + b for a, b in zip(frame.origin, shifts[0])),
                      frame.facing)
        again, _ = proof_subject(bomber().turned(moved))
        self.assertEqual(looked_up(again, True, {again.layout_digest(): (
            verdict(placed=again.placed_digest()),)}).level, "run")

    def test_the_refusals_name_the_shell(self):
        frame = site_where(False, True)
        subject, shell = proof_subject(bomber().turned(frame))
        table = {subject.layout_digest(): (verdict(
            placed=subject.placed_digest()),)}
        found = looked_up(subject, shell, table)
        with self.assertRaises(Refused) as caught:
            refuse_proof(found, "run", WHAT, table)
        self.assertEqual(str(caught.exception), (
            f"{WHAT} has not been run in the game as it would stand here, "
            f"in the obsidian shell the game runs it in -- {found}. Run it "
            f"with tools/probe_machines.py, or pass proof='static' to build "
            f"it on the static checks alone; a layout the probe does not "
            f"know -- a session's own, or a rule in another casing -- is "
            f"run with tools/bench_machine.py --record, its verdict file "
            f"handed to Builder(verdicts=). A machine whose flight spends a "
            f"charge is run in the game only in its obsidian shell "
            f"(Circuit.shelled(), the bench's form of its rule, which no "
            f"Builder writes), so its proof is the shell's: its layout, and "
            f"its site, the low corner and size of the shell's box. Nothing "
            f"was written"))
        self.assertEqual(caught.exception.faults, [str(found)])
        failing = {subject.layout_digest(): (verdict(
            placed=subject.placed_digest(), outcome="fail",
            failed="sortie: primed"),)}
        found = looked_up(subject, shell, failing)
        with self.assertRaises(Refused) as caught:
            refuse_proof(found, "static", WHAT, failing)
        self.assertEqual(str(caught.exception), (
            f"{WHAT} failed in the game: sortie: primed. The layout, in the "
            f"obsidian shell the game runs it in (Circuit.shelled()), does "
            f"not do what its rule says, and proof= does not reach a layout "
            f"the game has failed; tools/probe_machines.py runs it again. "
            f"Nothing was written"))
        # Unshelled, the words are as they were.
        plain = found._replace(shell=False)
        with self.assertRaises(Refused) as caught:
            refuse_proof(plain, "static", WHAT, failing)
        self.assertIn(". The layout does not do what its rule says",
                      str(caught.exception))


if __name__ == "__main__":
    unittest.main()
