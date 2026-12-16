"""The later track's tenth group, segment S5: the writer and ``verify``
over a cart on its track and a villager in its stall (DESIGN.md, G5).

In a 26.4 stone scene (``tests.machine_scene``), with small circuits of
S4's parts: a track of five rails between two dead-end stops, a powered
rail at each, a block of casing beyond each stop and a plain minecart
written at the home stop; and a stall, one villager on a block of casing
with the cell over it kept clear. Check 9 reads a track's cart off the
whole track, by the cell its ``Pos`` falls in and never where in the cell:
at rest in either stop -- against its end block, 0.14 short of it, or 0.39
off center -- it is left and none written, and ``MachineResult.carts``
says which stop; one mid-trip, moving, carrying a passenger, or a second
on the track, refused in pinned words; none, and it is written. A
villager in its stall is left whatever its profession, a baby too, an
empty stall filled, two villagers there refused as a stall holding one
and a zombie refused by name. ``verify`` and ``finish()`` say
each line G5 gives them; the lines not judged at every proof are pinned;
and check 4 refuses a track's cart in a world that enables the
minecart_improvements experiment. Nothing here starts the game."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.contents import profession_id  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import (TAG_COMPOUND, TAG_DOUBLE,  # noqa: E402
                              TAG_STRING, TagCompound, TagDouble, TagInt,
                              TagList, TagString)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import entity_regions  # noqa: E402
from tests import test_machine  # noqa: E402

STONE = "minecraft:stone"

#: The cart's entity id, as a stored entity names it.
CART = "minecraft:minecart"

#: Where the track is laid: its floor block under the home stop.
AT = (8, 63, 8)

#: The home stop, the cell the rule writes its cart in, and the away stop.
HOME = (8, 64, 8)
AWAY = (12, 64, 8)

#: A cart's height over its rail's cell's floor, as the game leaves one on
#: a rail (``Occupant.nbt(..., on_rail=True)``).
ON_RAIL = 64.0625

#: Where the stall is laid, and the villager's cell.
STALL_AT = (20, 63, 20)
STALL = (20, 64, 20)

#: The stops in the refusal's words.
STOPS = "(8, 64, 8) or (12, 64, 8)"


def station(n: int = 5) -> Circuit:
    """``n`` rails running east from ``(0, 0, 0)`` on a stone casing
    course, a powered rail, unpowered, at each end -- the stops -- and
    plain rails between; a block of stone beyond each stop, the end blocks;
    the cell over every rail kept clear as ``access``; and a plain minecart
    on the home stop, ``(0, 0, 0)``."""
    parts = [Part.block((a, -1, 0), STONE, casing=True)
             for a in range(-1, n + 1)]
    parts += [Part.block((-1, 0, 0), STONE), Part.block((n, 0, 0), STONE)]
    parts += [Part.rail((a, 0, 0), ("east", "west"),
                        kind="powered" if a in (0, n - 1) else "plain")
              for a in range(n)]
    parts.append(Part.cart((0, 0, 0), kind="plain"))
    return Circuit(parts, name="track",
                   volume={(a, 1, 0): "access" for a in range(n)})


def stall() -> Circuit:
    """A villager on a block of stone casing, the cell over it kept clear
    as ``access``: one stall."""
    return Circuit([Part.block((0, -1, 0), STONE, casing=True),
                    Part.villager((0, 0, 0))], name="stall",
                   volume={(0, 1, 0): "access"})


def stored(save, cell):
    """The one entity standing in ``cell``, by the floor of its ``Pos``, as
    its entity chunk stores it, the chunk kept loaded so a change made to
    it is the world's."""
    (tag,) = [entry[4] for entry
              in save.entities_in(cell, cell, keep_loaded=True).entities]
    return tag


def doubles(values) -> TagList:
    return TagList([TagDouble(value) for value in values],
                   element_type=TAG_DOUBLE)


def placed_cart(tag, pos, *, motion=(0.0, 0.0, 0.0), rider=False) -> None:
    """Stand the stored cart ``tag`` at ``pos`` with ``motion``, carrying a
    passenger where ``rider`` is said."""
    tag["Pos"] = doubles(pos)
    tag["Motion"] = doubles(motion)
    if rider:
        tag["Passengers"] = TagList(
            [TagCompound((("id", TagString("minecraft:pig")),
                          ("Pos", doubles(pos))))],
            element_type=TAG_COMPOUND)


def emptied(save, chunk) -> None:
    """Every entity of the entity chunk ``chunk`` taken out, in memory."""
    save.dimension().entity_chunk(*chunk).data["Entities"] = TagList(
        [], element_type=TAG_COMPOUND)


class Group10WriterCase(test_machine.WriterCase):
    """A writer test over the station and the stall."""

    def laid(self, circuit=None, at=AT):
        """``(directory, save)``: a fresh scene with ``circuit`` (the
        station, unless told) written at ``at``, saved and read back."""
        directory, save, b = self.session()
        b.machine((circuit or station()).at(*at), proof="static",
                  walk=False)
        save.save()
        return directory, MinecraftSave.load(directory)

    def moved(self, directory, save, pos, **how):
        """``save`` with its cart, standing at home, moved to ``pos`` as
        :func:`placed_cart` stands it, saved and read back."""
        placed_cart(stored(save, HOME), pos, **how)
        save.save()
        return MinecraftSave.load(directory)


class FoundCartTests(Group10WriterCase):
    """Check 9 on a track's cart, and ``MachineResult.carts``."""

    def test_no_cart_on_its_track_is_written_at_its_stop(self):
        """With no cart on the track, the rule's is written at its home
        stop, on its rail, and the result says so -- as again once the cart
        written is taken out of the world."""
        directory, save, b = self.session()
        placed = station().at(*AT)
        result = b.machine(placed, proof="static", walk=False)
        self.assertEqual((result.carts, result.entities,
                          result.entities_already),
                         (((HOME, "written"),), 1, 0))
        self.assertIn("cart: written at (8, 64, 8), its stop",
                      result.describe().splitlines())
        self.assertEqual(float(stored(save, HOME)["Pos"][1]), ON_RAIL)
        emptied(save, (0, 0))
        result = Builder(save).machine(placed, proof="static", walk=False)
        self.assertEqual((result.carts, result.entities),
                         (((HOME, "written"),), 1))

    def test_a_cart_resting_anywhere_in_either_stop_is_left(self):
        """A cart at rest -- ``Motion`` zero, no passenger -- anywhere in
        either stop's cell is the cart: at the home stop's center and 0.39
        off it, at the away stop against its end block (half a block in,
        as the game brakes one, 12.51) and 0.14 short of it (12.37, where a
        count-12 trip ends), each left as it stands, none written, every
        entity file byte for byte as it was, and ``carts`` naming the stop
        it rests in."""
        cases = (
            ((8.5, ON_RAIL, 8.5), (HOME, "left at its stop"),
             "cart: found at rest at (8, 64, 8), its stop, and left as it "
             "stands"),
            ((8.89, ON_RAIL, 8.5), (HOME, "left at its stop"), None),
            ((8.11, ON_RAIL, 8.7), (HOME, "left at its stop"), None),
            ((12.51, ON_RAIL, 8.5), (AWAY, "left at its other stop"),
             "cart: found at rest at (12, 64, 8), its other stop, and left "
             "as it stands"),
            ((12.37, ON_RAIL, 8.5), (AWAY, "left at its other stop"), None),
            ((12.89, ON_RAIL, 8.5), (AWAY, "left at its other stop"), None),
        )
        for pos, carts, line in cases:
            with self.subTest(pos=pos):
                directory, save = self.laid()
                save = self.moved(directory, save, pos)
                before = entity_regions(directory)
                b = Builder(save)
                result = b.machine(station().at(*AT), proof="static",
                                   walk=False)
                self.assertEqual((result.carts, result.written,
                                  result.entities, result.entities_already,
                                  b.entities_added),
                                 ((carts,), 0, 0, 1, 0))
                if line is not None:
                    self.assertIn(line, result.describe().splitlines())
                save.save()
                self.assertEqual(entity_regions(directory), before)
                self.assertEqual([float(v) for v in stored(
                    save, carts[0])["Pos"]], list(pos))

    #: Check 9's words for a cart mid-trip, by how: this library's own.
    MID_TRIP = ("machine 'track' cannot be written: a minecraft:minecart "
                "stands at {where} on the machine's track, mid-trip -- "
                "{how}: its cart is left only at rest in one of its stops, "
                + STOPS + ", and nothing here removes an entity or judges a "
                "trip -- let it come to rest there, or move the machine. "
                "Nothing was written")

    def test_a_cart_mid_trip_is_refused(self):
        """A cart at rest on a rail between the stops, one moving in its
        home stop, and one in its home stop carrying a passenger: each
        refused as mid-trip, in pinned words, and nothing written."""
        cases = (
            ((10.5, ON_RAIL, 8.5), {}, "(10.5, 64.0625, 8.5)",
             "between its stops"),
            ((8.5, ON_RAIL, 8.5), {"motion": (0.04, 0.0, 0.0)},
             "(8.5, 64.0625, 8.5)", "moving"),
            ((12.37, ON_RAIL, 8.5), {"motion": (0.0, -0.04, 0.0)},
             "(12.37, 64.0625, 8.5)", "moving"),
            ((8.5, ON_RAIL, 8.5), {"rider": True}, "(8.5, 64.0625, 8.5)",
             "carrying a passenger"),
        )
        for pos, how, where, said in cases:
            with self.subTest(said=said, pos=pos):
                directory, save = self.laid()
                save = self.moved(directory, save, pos, **how)
                b = Builder(save)
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: b.machine(station().at(*AT), proof="static",
                                      walk=False),
                    self.MID_TRIP.format(where=where, how=said))
                self.assertEqual(len(refused.faults), 1)

    def test_two_carts_on_a_track_are_refused(self):
        """A second cart standing in the away stop beside the one at home:
        refused as a track holding one cart, in pinned words, and never as
        a stranger in the claim."""
        directory, save = self.laid()
        self.assertTrue(save.spawn_entity(CART, 12.5, ON_RAIL, 8.5))
        b = Builder(save)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(station().at(*AT), proof="static", walk=False),
            "machine 'track' cannot be written: 2 carts stand on the "
            "machine's track from (8, 64, 8) to (12, 64, 8), at (8.5, "
            "64.0625, 8.5), (12.5, 64.0625, 8.5): a track holds one cart, "
            "and nothing here removes an entity -- take all but one away, "
            "or move the machine. Nothing was written")
        self.assertNotIn("in the machine's claim", str(refused))

    def test_a_rail_on_no_track_is_still_refused(self):
        """Check 2 writes a track's rails and nothing else of a rail: a
        circuit holding a track and a rail no cart stands on is refused,
        naming that rail alone, in check 2's words; without its cart the
        station's every rail is so refused."""
        parts = list(station().parts) + [
            Part.block((0, -1, 2), STONE, casing=True),
            Part.rail((0, 0, 2), ("east", "west"))]
        stray = Circuit(parts, name="track",
                        volume={**{(a, 1, 0): "access" for a in range(5)}})
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(stray.at(*AT), proof="static", walk=False),
            "it holds a rail -- the minecraft:rail at (8, 64, 10) -- and "
            "rails and what a cart does on them are not judged yet but on a "
            "track, the run of rails a cart of the machine stands on")
        self.assertEqual(len(refused.faults), 1)
        bare = Circuit([part for part in station().parts
                        if part.kind != "cart"], name="track",
                       volume={(a, 1, 0): "access" for a in range(5)})
        directory, save, b = self.session()
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(bare.at(*AT), proof="static", walk=False),
            "it holds a rail -- the minecraft:powered_rail at (8, 64, 8) "
            "(and 4 more) -- and rails")


class FoundVillagerTests(Group10WriterCase):
    """Check 9 on a villager in its stall."""

    def test_a_villager_found_in_its_stall_is_left_whatever_its_job(self):
        """A villager written unemployed, then found employed as a
        librarian: left as it stands, none written, its profession kept."""
        directory, save = self.laid(stall(), STALL_AT)
        stored(save, STALL)["VillagerData"]["profession"] = TagString(
            profession_id("librarian"))
        save.save()
        save = MinecraftSave.load(directory)
        b = Builder(save)
        result = b.machine(stall().at(*STALL_AT), proof="static")
        self.assertEqual((result.entities, result.entities_already,
                          b.entities_added, result.carts), (0, 1, 0, ()))
        save.save()
        self.assertEqual(str(stored(save, STALL)["VillagerData"]
                             ["profession"]), profession_id("librarian"))

    def test_a_villager_of_another_type_in_its_stall_is_at_rest(self):
        """A villager found in its stall is the stall's whatever it holds:
        one of another type, at another level, is left by the writer and
        is no complaint to ``verify`` in either mode -- the writer and
        ``verify`` agree that a villager in its stall is at rest."""
        directory, save = self.laid(stall(), STALL_AT)
        data = stored(save, STALL)["VillagerData"]
        data["type"] = TagString("minecraft:snow")
        data["level"] = TagInt(2)
        save.save()
        save = MinecraftSave.load(directory)
        placed = stall().at(*STALL_AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(placed.verify(save), [])
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.entities, result.entities_already,
                          b.entities_added), (0, 1, 0))
        self.assertEqual(str(stored(save, STALL)["VillagerData"]["type"]),
                         "minecraft:snow")
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_an_empty_stall_is_given_its_villager(self):
        """A stall emptied after its write is a stall holding no villager,
        and written again it is given one, unemployed."""
        directory, save = self.laid(stall(), STALL_AT)
        emptied(save, (1, 1))
        self.assertEqual(stall().at(*STALL_AT).verify(save),
                         ["stall: (20, 64, 20) holds no villager"])
        result = Builder(save).machine(stall().at(*STALL_AT), proof="static")
        self.assertEqual((result.entities, result.entities_already), (1, 0))
        self.assertEqual(str(stored(save, STALL)["VillagerData"]
                             ["profession"]), profession_id("none"))

    def test_a_zombie_in_a_stall_is_refused_by_name(self):
        """A zombie standing in the stall's cell is refused by name,
        nothing written; the same stall with nobody in it is written, its
        villager given it and what comes for it named."""
        directory, save, b = self.session()
        result = b.machine(stall().at(*STALL_AT), proof="static")
        self.assertEqual(result.entities, 1)
        self.assertIn(COMERS, result.unjudged)
        directory, save, b = self.session()
        self.assertTrue(save.spawn_entity("minecraft:zombie", 20.5, 64.0,
                                          20.5))
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(stall().at(*STALL_AT), proof="static"),
            "machine 'stall' cannot be written: a minecraft:zombie stands at "
            "(20.5, 64, 20.5), in the machine's claim, where the machine "
            "puts its villager of type minecraft:plains, unemployed: nothing "
            "here removes an entity, and what it would do to the machine is "
            "not judged -- move it, or move the machine. Nothing was "
            "written")

    def test_two_villagers_in_a_stall_are_refused_as_a_stall_holding_one(self):
        """A second villager standing in the stall beside the one written:
        refused as a stall holding one villager, in pinned words, never as
        a stranger in the claim, and nothing written; ``verify`` says the
        stall holds two in either mode."""
        directory, save = self.laid(stall(), STALL_AT)
        self.assertTrue(save.spawn_entity("minecraft:villager", 20.25, 64.0,
                                          20.75))
        placed = stall().at(*STALL_AT)
        two = ["stall: (20, 64, 20) holds 2 villagers, where the rule has "
               "one"]
        self.assertEqual(placed.verify(save), two)
        self.assertEqual(placed.verify(save, at_rest=True), two)
        b = Builder(save)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, proof="static"),
            "machine 'stall' cannot be written: 2 villagers stand in the "
            "machine's stall at (20, 64, 20), at (20.5, 64, 20.5), (20.25, "
            "64, 20.75): a stall holds one villager, and nothing here "
            "removes an entity -- take all but one away, or move the "
            "machine. Nothing was written")
        self.assertEqual(len(refused.faults), 1)
        self.assertNotIn("in the machine's claim", str(refused))

    def test_a_baby_villager_in_its_stall_is_left_by_its_id_alone(self):
        """A villager found in its stall is the stall's by its entity id
        alone: a baby (``Age`` below 0), which ``Occupant.read`` reads raw,
        is left as it stands, none written, and is no complaint to
        ``verify`` in either mode. Whether a baby, under a block tall,
        should be refused instead is the owner's question."""
        directory, save = self.laid(stall(), STALL_AT)
        stored(save, STALL)["Age"] = TagInt(-24000)
        save.save()
        save = MinecraftSave.load(directory)
        placed = stall().at(*STALL_AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(placed.verify(save), [])
        b = Builder(save)
        result = b.machine(placed, proof="static")
        self.assertEqual((result.entities, result.entities_already,
                          b.entities_added), (0, 1, 0))
        self.assertEqual(int(stored(save, STALL)["Age"]), -24000)


class VerifyTests(Group10WriterCase):
    """``Circuit.verify`` over a track and a stall."""

    def test_verify_reads_a_cart_off_its_whole_track(self):
        """At its stop, anywhere in the cell, nothing either way; at the
        other stop, at rest, one line with ``at_rest=True`` and nothing
        without; mid-trip, one line with ``at_rest=True`` and nothing
        without; and the cell holding its rail is no complaint."""
        placed = station().at(*AT)
        cases = (
            ((8.5, ON_RAIL, 8.5), {}, []),
            ((8.89, ON_RAIL, 8.5), {}, []),
            ((12.37, ON_RAIL, 8.5), {},
             ["cart: at (12, 64, 8), its other stop"]),
            ((12.51, ON_RAIL, 8.5), {},
             ["cart: at (12, 64, 8), its other stop"]),
            ((10.5, ON_RAIL, 8.5), {},
             ["cart: at (10.5, 64.0625, 8.5), mid-trip -- between its "
              "stops"]),
            ((8.5, ON_RAIL, 8.5), {"motion": (0.04, 0.0, 0.0)},
             ["cart: at (8.5, 64.0625, 8.5), mid-trip -- moving"]),
            ((8.5, ON_RAIL, 8.5), {"rider": True},
             ["cart: at (8.5, 64.0625, 8.5), mid-trip -- carrying a "
              "passenger"]),
        )
        for pos, how, lines in cases:
            with self.subTest(pos=pos, how=how):
                directory, save = self.laid()
                save = self.moved(directory, save, pos, **how)
                self.assertEqual(placed.verify(save, at_rest=True), lines)
                self.assertEqual(placed.verify(save), [])

    def test_no_cart_or_two_on_a_track_are_complaints_in_either_mode(self):
        placed = station().at(*AT)
        directory, save = self.laid()
        emptied(save, (0, 0))
        none = ["(8, 64, 8): no minecraft:minecart stands on its track from "
                "(8, 64, 8) to (12, 64, 8), where the rule runs a minecart"]
        self.assertEqual(placed.verify(save), none)
        self.assertEqual(placed.verify(save, at_rest=True), none)
        directory, save = self.laid()
        self.assertTrue(save.spawn_entity(CART, 12.5, ON_RAIL, 8.5))
        two = ["(8, 64, 8): 2 minecraft:minecart stand on its track from "
               "(8, 64, 8) to (12, 64, 8), at (8.5, 64.0625, 8.5), (12.5, "
               "64.0625, 8.5), where the rule runs one"]
        self.assertEqual(placed.verify(save), two)
        self.assertEqual(placed.verify(save, at_rest=True), two)

    def test_a_stall_holding_no_villager_is_a_complaint(self):
        placed = stall().at(*STALL_AT)
        directory, save = self.laid(stall(), STALL_AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        stored(save, STALL)["VillagerData"]["profession"] = TagString(
            profession_id("librarian"))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        emptied(save, (1, 1))
        self.assertEqual(placed.verify(save),
                         ["stall: (20, 64, 20) holds no villager"])
        self.assertEqual(placed.verify(save, at_rest=True),
                         ["stall: (20, 64, 20) holds no villager"])


class OneRailTests(Group10WriterCase):
    """A track of one rail, its one stop both ends: the words name it as
    ``its track at (a)`` and ``its stop, (a)``."""

    def test_a_one_rail_track_says_its_one_stop(self):
        one = station(1)
        directory, save = self.laid(one)
        self.assertTrue(save.spawn_entity(CART, 8.5, ON_RAIL, 8.5))
        b = Builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(one.at(*AT), proof="static", walk=False),
            "machine 'track' cannot be written: 2 carts stand on the "
            "machine's track at (8, 64, 8), at (8.5, 64.0625, 8.5), (8.5, "
            "64.0625, 8.5): a track holds one cart, and nothing here "
            "removes an entity -- take all but one away, or move the "
            "machine. Nothing was written")
        self.assertEqual(
            one.at(*AT).verify(save),
            ["(8, 64, 8): 2 minecraft:minecart stand on its track at (8, "
             "64, 8), at (8.5, 64.0625, 8.5), (8.5, 64.0625, 8.5), where the "
             "rule runs one"])
        directory, save = self.laid(one)
        save = self.moved(directory, save, (8.5, ON_RAIL, 8.5),
                          motion=(0.04, 0.0, 0.0))
        b = Builder(save)
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(one.at(*AT), proof="static", walk=False),
            "machine 'track' cannot be written: a minecraft:minecart stands "
            "at (8.5, 64.0625, 8.5) on the machine's track, mid-trip -- "
            "moving: its cart is left only at rest in its stop, (8, 64, 8), "
            "and nothing here removes an entity or judges a trip -- let it "
            "come to rest there, or move the machine. Nothing was written")
        self.assertEqual(one.at(*AT).verify(save, at_rest=True),
                         ["cart: at (8.5, 64.0625, 8.5), mid-trip -- moving"])


class FinishTests(Group10WriterCase):
    """``finish()``'s machine pass over a track and a stall, each change
    made to the world in memory after the write."""

    def written(self, circuit=None, at=AT):
        directory, save, b = self.session()
        b.machine((circuit or station()).at(*at), proof="static",
                  walk=False)
        return save, b

    def test_a_cart_away_from_its_stop_is_named_never_a_fault(self):
        cases = (
            ((12.37, ON_RAIL, 8.5), {},
             "machine 'track': not at rest: cart: at (12, 64, 8), its other "
             "stop"),
            ((10.5, ON_RAIL, 8.5), {},
             "machine 'track': not at rest: cart: at (10.5, 64.0625, 8.5), "
             "mid-trip -- between its stops"),
            ((8.5, ON_RAIL, 8.5), {"motion": (0.04, 0.0, 0.0)},
             "machine 'track': not at rest: cart: at (8.5, 64.0625, 8.5), "
             "mid-trip -- moving"),
            ((8.5, ON_RAIL, 8.5), {"rider": True},
             "machine 'track': not at rest: cart: at (8.5, 64.0625, 8.5), "
             "mid-trip -- carrying a passenger"),
        )
        for pos, how, line in cases:
            with self.subTest(pos=pos, how=how):
                save, b = self.written()
                placed_cart(stored(save, HOME), pos, **how)
                done = b.finish()
                self.assertEqual((done.machines, done.machines_not_at_rest),
                                 ([], [line]))
        save, b = self.written()
        placed_cart(stored(save, HOME), (8.89, ON_RAIL, 8.5))
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))

    def test_no_cart_two_carts_or_an_empty_stall_is_a_fault(self):
        save, b = self.written()
        emptied(save, (0, 0))
        self.assertEqual(
            b.finish().machines,
            ["machine 'track': (8, 64, 8): no minecraft:minecart stands on "
             "its track from (8, 64, 8) to (12, 64, 8), where the machine "
             "runs a minecart"])
        save, b = self.written()
        self.assertTrue(save.spawn_entity(CART, 12.5, ON_RAIL, 8.5))
        self.assertEqual(
            b.finish().machines,
            ["machine 'track': (8, 64, 8): 2 minecraft:minecart stand on "
             "its track from (8, 64, 8) to (12, 64, 8), at (8.5, 64.0625, "
             "8.5), (12.5, 64.0625, 8.5), where the machine runs one"])
        save, b = self.written(stall(), STALL_AT)
        self.assertEqual(b.finish().machines, [])
        emptied(save, (1, 1))
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest),
                         (["machine 'stall': stall: (20, 64, 20) holds no "
                           "villager"], []))
        save, b = self.written(stall(), STALL_AT)
        self.assertTrue(save.spawn_entity("minecraft:villager", 20.25, 64.0,
                                          20.75))
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest),
                         (["machine 'stall': stall: (20, 64, 20) holds 2 "
                           "villagers, where the machine has one"], []))


#: The lines not judged of a machine with a track and of one with a stall,
#: at every proof and never a fault: this library's own words, pinned.
LOGGED_OUT = ("a cart a player logged out riding: the game saves it with the "
              "player, not in the world's entity storage "
              "(ServerPlayer.saveParentVehicle), so the writer finds its "
              "track empty and writes a second cart -- get out of the cart "
              "before the machine is laid again")
BORDER = ("it crosses the chunk border x=16 along its track: the game's test "
          "server force-loads chunks, and an unridden cart stops where a "
          "chunk nobody is near is not ticking, so a trip across it is not "
          "judged")
OFFERS = ("what each villager in its stall offers: no trade is run, and the "
          "proof line says only whether the game has run the villagers "
          "taking their stalls' professions")
COMERS = ("what comes for its villagers -- zombies, a baby zombie through "
          "any gap a block high among them, its trading windows too, a "
          "zombie siege and a raid, which a village of claimed job sites "
          "draws: none is run")


class UnjudgedTests(Group10WriterCase):
    """What a machine with a track or a stall names as not judged."""

    def test_a_track_names_its_chunk_borders_and_a_logged_out_rider(self):
        """In one chunk, the rider alone; laid across x=16 (rails 14 to
        18), the border first, opened as ``lamp_switch.crossings`` reads a
        border, then the rider -- each named, and the write made at
        ``proof="static"``, so neither is a fault."""
        directory, save, b = self.session()
        result = b.machine(station().at(*AT), proof="static", walk=False)
        self.assertIn(LOGGED_OUT, result.unjudged)
        self.assertFalse([entry for entry in result.unjudged
                          if entry.startswith("it crosses the chunk border")])
        for line in (OFFERS, COMERS):
            self.assertNotIn(line, result.unjudged)
        directory, save, b = self.session()
        result = b.machine(station().at(14, 63, 8), proof="static",
                           walk=False)
        found = [entry for entry in result.unjudged
                 if entry in (BORDER, LOGGED_OUT)]
        self.assertEqual(found, [BORDER, LOGGED_OUT])
        self.assertEqual(result.unjudged[-2:], tuple(found))

    def test_a_stall_names_what_its_villager_offers_and_what_comes(self):
        directory, save, b = self.session()
        result = b.machine(stall().at(*STALL_AT), proof="static")
        self.assertEqual(result.unjudged[-2:], (OFFERS, COMERS))
        self.assertNotIn(LOGGED_OUT, result.unjudged)


#: Check 4's words for a cart under the minecart experiment, as
#: ``tests/test_machine.py`` pins them.
CART_RULES = test_machine.FeatureTests.CART_RULES


class CartRulesTests(Group10WriterCase):
    """Check 4, as it stands, over a track's cart."""

    def test_a_world_with_the_minecart_experiment_refuses_a_track(self):
        directory, save, b = self.session()
        save.level.root["Data"]["enabled_features"] = TagList(
            [TagString("minecraft:vanilla"),
             TagString("minecraft:minecart_improvements")],
            element_type=TAG_STRING)
        refused = self.assertRefused(
            b, directory, save,
            lambda: b.machine(station().at(*AT), proof="static", walk=False),
            f"machine 'track' cannot be written: {CART_RULES}. "
            f"Nothing was written", kind=Refused)
        self.assertEqual(refused.faults, [CART_RULES])


if __name__ == "__main__":
    unittest.main()
