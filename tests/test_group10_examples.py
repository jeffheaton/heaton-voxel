"""Tests for the two examples that lay the later track's group 10, a cart
that comes home and villagers that stay: ``examples/cart_station.py`` and
``examples/trading_hall.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its doorstep, its first line
and its line after the result, written out literally where it names world
cells and read from the rule's own words where it says the rest -- and that
each session, over ``tests/machine_scene.py``'s 5136 stone scene, reads the
shipped verdict table as the writer does, nothing patched. Neither holds
dust nor a piston, so a verdict of either covers every site, and every
session here stands at ``--at 8 8``.

The station (:class:`CartStationExampleTests`):

* its session is the lamp switch's, its doorstep the ground one out of the
  floor course's corner by the home end, its line after the result made by
  ``use`` of the writer's result, its default count 3, casing stone and
  name ``cart-station``; it offers no ``--proof``;
* a dry run of three units is ``run, 26.4.1`` and leaves the world's files
  byte for byte; its line names the stops, the buttons and their stands by
  world cells, the ``--y`` a second session names, the chunk border x=16
  the track crosses in the writer's words, and the rule's ``use()``;
* six units, in the scene widened east by a column of finished air chunks
  so that every chunk round its far end is there to read, are ``tiled,
  26.4``, saved, accepted and read back at rest, the cart at home; moved to
  the away stop as a trip leaves it, a second session with ``--y`` writes
  nothing and leaves the cart where it rests, every entity file byte for
  byte; one with no ``--y`` stands on the home end block and is refused,
  exit 2, nothing written;
* thirteen units and a casing that carries no signal are the rule's
  refusals, exit 2, nothing written; a casing the game has not run is the
  writer's, which this example does not pass ``proof='static'`` past.

The hall (:class:`TradingHallExampleTests`):

* its session is the lamp switch's, its doorstep the rule's, its default
  the twelve on stone with plains villagers, name ``trading-hall``; a
  hall the game has run, or a librarian row, passes no ``proof``, and any
  other hall, casing or type ``proof='static'``;
* the twelve are ``run, 26.4.1``, a librarian row of five ``tiled, 26.4.1``,
  and a hall of two fletchers ``static, 26.4.1``, its first line saying so;
* a hall of two farmers -- or any hall not the game's that holds a
  farmer, a leatherworker or a librarian, ``TradingHall.run_only`` -- is
  refused by the example before anything is laid, exit 2, nothing said
  but the refusal and nothing written, with or without ``--write``;
* a librarian row of five, written, one villager then given its job as the
  game gives it and another moved within its stall's cell, laid again with
  ``--y`` writes nothing and leaves every villager as it stands, its
  profession kept, every entity file byte for byte;
* its line names the aisle, the doorstep and the windows by world cells,
  its compass words turned with the hall, then the rule's ``describe()``,
  the baby zombie among it.

Neither example spells an entity's or a profession's id
(:class:`SourceTests`).
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import cart_station  # noqa: E402
import lamp_switch  # noqa: E402
import trading_hall  # noqa: E402

from heaton_voxel.craft import item_registry  # noqa: E402
from heaton_voxel.craft.build.machines.halls import TradingHall  # noqa: E402
from heaton_voxel.craft.build.machines.stations import (  # noqa: E402
    CartStation)
from heaton_voxel.craft.contents import (  # noqa: E402
    PROFESSIONS, Occupant, profession_id)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (TAG_DOUBLE, TagDouble, TagList,  # noqa: E402
                              TagString)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import (FLOOR, MachineSceneCase,  # noqa: E402
                                 regions)

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
GLASS = "minecraft:glass"

#: What the shipped table says of a session, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"
STATIC = "static, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: What the first line ends with for a rule holding neither dust nor a
#: piston: a verdict of it covers every site.
EVERY_SITE = ("it holds no dust and no piston, so a verdict of it covers "
              "every site")

#: The column both examples are laid at.
AT = (8, 8)

#: The scene's blocks on x and z: chunks -1 to 2 (``machine_scene.CHUNKS``).
SCENE = (-16, 47)

#: A cart's height over its rail's cell's floor, as the game leaves one on
#: a rail.
ON_RAIL = 0.0625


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


class _SessionCase:
    """What the two examples' tests share: running the example's ``main``,
    and the assertions a session's world is held to. A mixin, no test case
    itself."""

    #: The example module under test.
    example = None
    #: Its label, and so -- hyphenated -- its default name.
    LABEL = ""

    def placed(self, rule, y=FLOOR, facing="south", mirrored=False):
        return rule.turned(Frame((AT[0], y, AT[1]), facing,
                                 mirrored=mirrored))

    def main(self, *argv) -> tuple:
        """The example's ``main(argv)``: its exit status, and what it
        printed to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            try:
                code = self.example.main(list(argv))
            except SystemExit as exc:   # argparse's own refusal
                code = exc.code
        return code, said.getvalue(), err.getvalue()

    def at(self, directory, *argv) -> tuple:
        """:meth:`main` over ``directory`` at :data:`AT`."""
        return self.main(directory, "--at", *map(str, AT), *argv)

    def assertLeftAsFound(self, directory, before, worksites=False):
        """Every region file and entity file the bytes it held, and -- where
        ``worksites`` is not said -- no worksite left in the world."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        if not worksites:
            self.assertFalse(os.path.exists(os.path.join(directory,
                                                         "worksites")),
                             "no snapshot left behind")

    def assertSaved(self, directory, said, name):
        """The session's last line says it saved and accepted under
        ``name``, and the worksite's manifest is accepted."""
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

    def assertStandsAtRest(self, directory, placed):
        """Read back from disk in a fresh load, the machine stands as its
        rule says at rest: ``verify`` finds nothing, and every cell is the
        rule's."""
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def assertRefusedBeforeLaying(self, directory, words, *argv):
        """``argv`` after the world and ``--at``: exit 2, ``words`` on
        stderr, nothing said on stdout -- the rule is made before the first
        line -- and the world as it was, with or without ``--write``."""
        before = regions(directory)
        for write in ((), ("--write",)):
            with self.subTest(argv=argv, write=write):
                code, said, err = self.at(directory, *argv, *write)
                self.assertEqual((code, said), (2, ""))
                self.assertEqual(err, f"error: {words}\n")
                self.assertLeftAsFound(directory, before)

    def test_it_offers_no_proof_option(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal or, for a hall, the example's own
        choice, never an option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


class CartStationExampleTests(_SessionCase, MachineSceneCase):
    """``examples/cart_station.py``: its home end block in the column (8,
    8), from (8, 63, 7) to (5 count + 11, 65, 9), the floor course at
    y=63."""

    example = cart_station
    LABEL = "cart station"

    #: What a session of three units says first at :data:`AT`.
    FIRST = ("cart station at ((8, 63, 7), (26, 65, 9)), facing south, on "
             "minecraft:stone: hash class 0; " + EVERY_SITE)

    #: The writer's words for the one chunk border the track crosses here.
    BORDER = ("it crosses the chunk border x=16 along its track: the game's "
              "test server force-loads chunks, and an unridden cart stops "
              "where a chunk nobody is near is not ticking, so a trip across "
              "it is not judged")

    def widened(self) -> str:
        """The stone scene with a column of finished air chunks east of it,
        blocks x 48..63, so that every chunk the writer reads round a
        station of six units -- its far end at x=41 -- is there to read."""
        directory, save = self.scene()
        save.create_chunks((SCENE[1] + 1, 0, SCENE[0]),
                           (SCENE[1] + 16, 0, SCENE[1]))
        save.save()
        return directory

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of its
        arguments, its label, its doorstep, every other argument handed on,
        no ``proof`` and ``then_result`` making ``use``'s line of the placed
        station and the writer's result; the CLI's defaults make a station
        of three units on stone, and its default ``--name`` is
        ``cart-station``."""
        self.assertIs(cart_station.lay, lamp_switch.lay)
        self.assertIs(cart_station.exit_status, lamp_switch.exit_status)
        self.assertEqual(cart_station.DOORSTEP, (-1, -1, -1))
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(cart_station, "lay", recorded):
            found = cart_station.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                count=5, casing=ANDESITE, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              "--count", "5", "--casing", ANDESITE,
                              "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, CartStation)
        made = rule()
        self.assertEqual(made, CartStation(5, casing=ANDESITE))
        then = keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": "cart station", "doorstep": (-1, -1, -1), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), CartStation(3, casing=STONE))
        self.assertEqual(defaults["name"], "cart-station")
        self.assertNotIn("then", defaults)
        self.assertNotIn("proof", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), CartStation(5, casing=ANDESITE))
        cli.pop("then_result")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "cart station", "doorstep": (-1, -1, -1), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(placed, result),
                         cart_station.use(placed, made, result))

    def test_its_line_names_the_stops_buttons_and_crossings(self):
        """At (8, 8) on the scene's floor, facing south, three units: the
        line names the home and away stops, each button and the stand to
        press it from by world cells, the ``--y`` a second session names,
        each chunk border the result names in the writer's words, and then
        the rule's ``use()``."""
        rule = CartStation(3)
        placed = self.placed(rule)
        result = mock.Mock(unjudged=["something else", self.BORDER])
        line = cart_station.use(placed, rule, result)
        self.assertEqual(line, (
            "the cart rests at the home stop, (9, 64, 8), and the away stop "
            "is (25, 64, 8), 17 rails along: standing on (9, 63, 7), press "
            "the button at (8, 65, 8) to send it away, and standing on (25, "
            "63, 7), the button at (26, 65, 8) to send it home; a second "
            "session over this station names --y 63, the low corner of the "
            "box the first line printed, since its box begins at its floor "
            "course and once it stands the ground here is its home end "
            "block; " + self.BORDER + ". " + rule.use()))
        ports = placed.world_ports()
        self.assertEqual((ports["send_away"].cell, ports["send_away"].stand),
                         ((8, 65, 8), (9, 63, 7)))
        self.assertEqual((ports["send_home"].cell, ports["send_home"].stand),
                         ((26, 65, 8), (25, 63, 7)))
        self.assertEqual(placed.box()[0][1], FLOOR)
        # With no border named, nothing between the line and the rule's.
        alone = cart_station.use(placed, rule, mock.Mock(unjudged=[]))
        self.assertTrue(alone.endswith("its home end block. " + rule.use()))

    def test_its_line_in_another_frame(self):
        """Turned west and mirrored, at one unit and at twelve, the line
        names each cell it speaks of by its world cell, and the floor a
        second session names."""
        for count in (1, 12):
            rule = CartStation(count)
            placed = rule.turned(Frame((30, FLOOR, 30), "west",
                                       mirrored=True))
            with self.subTest(count=count):
                line = cart_station.use(placed, rule, mock.Mock(unjudged=[]))
                for local in (rule.HOME, rule.away, rule.HOME_BUTTON,
                              rule.away_button, rule.HOME_STAND,
                              rule.away_stand):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.assertIn(f", {rule.rails} rails along: ", line)
                self.assertIn(f"names --y {FLOOR}, the low corner", line)

    def test_a_dry_run_of_three_is_run_and_leaves_the_world(self):
        """The default station, three units: its first line, ``proof: run,
        26.4``, the cart written at home, its ``use`` line of the writer's
        result -- the chunk border x=16 among it -- the dry run's last line,
        and the world's files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("cart: written at (9, 64, 8), its stop", lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        printed = []
        found = cart_station.run(directory, *AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertIn(self.BORDER, found["result"].unjudged)
        rule = CartStation(3)
        line = cart_station.use(self.placed(rule), rule, found["result"])
        self.assertIn("; " + self.BORDER + ". ", line)
        self.assertIn(line, printed)
        self.assertIn(line, lines)

    def test_six_units_are_tiled_and_laid_again_write_nothing(self):
        """``--count 6``, a count of the tiling the game did not run, in
        the scene widened east, is written at ``tiled, 26.4.1``, saved,
        accepted and read back at rest, its cart at home. A second session
        with ``--y`` the floor it stood on writes nothing and leaves the
        cart at home, every region and entity file byte for byte; one with
        no ``--y`` stands on the home end block and is refused, exit 2,
        nothing written."""
        directory = self.widened()
        code, said, err = self.at(directory, "--count", "6", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST.replace(
            "(26, 65, 9)", "(41, 65, 9)"))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 6, did not run", said)
        self.assertIn("\ncart: written at (9, 64, 8), its stop\n", said)
        self.assertSaved(directory, said, "cart-station")
        rule = CartStation(6)
        placed = self.placed(rule)
        self.assertStandsAtRest(directory, placed)
        home = placed.world_cell(rule.HOME)
        cart = stored(MinecraftSave.load(directory), home)
        self.assertEqual(str(cart["id"]), Occupant.minecart().kind)
        before = regions(directory)
        printed = []
        found = cart_station.run(directory, *AT, count=6, y=FLOOR,
                                 write=True, name="again",
                                 out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.entities,
                          result.entities_already, result.carts),
                         (0, 0, 1, ((home, "left at its stop"),)))
        self.assertEqual(len(found["diff"]), 0)
        self.assertLeftAsFound(directory, before, worksites=True)
        # With no --y, the ground at --at is the home end block: refused.
        code, said, err = self.at(directory, "--count", "6", "--name",
                                  "third", "--write")
        self.assertEqual(code, 2)
        self.assertTrue(said.splitlines()[0].startswith(
            "cart station at ((8, 64, 7), (41, 66, 9))"), said)
        self.assertTrue(err.startswith("error: machine 'third' "), err)
        self.assertTrue(err.endswith("Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before, worksites=True)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites",
                                                     "third")))

    def test_laid_again_it_leaves_the_cart_resting_at_its_other_stop(self):
        """One unit, ``run, 26.4.1``, written; its cart then moved to the away
        stop as a trip leaves it -- against its end block, at rest, in the
        same chunk's storage as at home -- a second session with ``--y``
        writes nothing, finds the cart at its other stop and leaves it as it
        stands, every region and entity file byte for byte; and at home it
        writes none."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--count", "1", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, "cart-station")
        rule = CartStation(1)
        placed = self.placed(rule)
        home, away = (placed.world_cell(rule.HOME),
                      placed.world_cell(rule.away))
        self.assertEqual((home, away), ((9, 64, 8), (15, 64, 8)))
        self.assertEqual((home[0] >> 4, away[0] >> 4), (0, 0))
        save = MinecraftSave.load(directory)
        cart = stored(save, home)
        pos = (away[0] + 0.51, away[1] + ON_RAIL, away[2] + 0.5)
        cart["Pos"] = doubles(pos)
        cart["Motion"] = doubles((0.0, 0.0, 0.0))
        save.save()
        before = regions(directory)
        printed = []
        found = cart_station.run(directory, *AT, count=1, y=FLOOR,
                                 write=True, name="again",
                                 out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.entities,
                          result.entities_already, result.carts),
                         (0, 0, 1, ((away, "left at its other stop"),)))
        self.assertIn("\ncart: found at rest at (15, 64, 8), its other "
                      "stop, and left as it stands\n", "\n".join(printed))
        self.assertEqual(len(found["diff"]), 0)
        self.assertLeftAsFound(directory, before, worksites=True)
        back = MinecraftSave.load(directory)
        self.assertEqual([float(v) for v in stored(back, away)["Pos"]],
                         list(pos))
        self.assertEqual(back.entities_in(home, home).entities, [])

    def test_thirteen_units_are_refused_in_the_rules_words(self):
        try:
            CartStation(13)
        except Exception as exc:   # the rule's own words
            words = str(exc)
        else:
            self.fail("CartStation(13) was not refused")
        self.assertIn("12 units at most, not 13", words)
        directory, _ = self.scene()
        self.assertRefusedBeforeLaying(directory, words, "--count", "13")

    def test_a_casing_that_carries_no_signal_is_refused_in_its_words(self):
        try:
            CartStation(3, casing=GLASS)
        except Exception as exc:   # the rule's own words
            words = str(exc)
        else:
            self.fail("CartStation(casing=glass) was not refused")
        directory, _ = self.scene()
        self.assertRefusedBeforeLaying(directory, words, "--casing", GLASS)

    def test_a_casing_the_game_has_not_run_is_the_writers_refusal(self):
        """Andesite carries a signal and is no casing the game ran: the
        writer refuses it at its default proof, which this example does
        not pass past -- exit 2, nothing written."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--casing", ANDESITE,
                                  "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [self.FIRST.replace(
            STONE, ANDESITE)])
        self.assertTrue(err.startswith(
            "error: machine 'cart-station' has not been run in the game as "
            "it would stand here -- static, 26.4.1: "), err)
        self.assertTrue(err.endswith("Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)


class TradingHallExampleTests(_SessionCase, MachineSceneCase):
    """``examples/trading_hall.py``: its aisle's west end in the column (8,
    8), from (8, 63, 8) to (2 n + 8, 66, 11), the floor course at y=63."""

    example = trading_hall
    LABEL = "trading hall"

    def first(self, n: int) -> str:
        """What a session of ``n`` stalls says first at :data:`AT`, on
        stone."""
        return (f"trading hall at ((8, 63, 8), ({2 * n + 8}, 66, 11)), "
                f"facing south, on minecraft:stone: hash class 1; "
                + EVERY_SITE)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of its
        arguments, its label, the rule's doorstep, every other argument
        handed on, and ``then`` making ``use``'s line of the placed hall;
        a hall the game has run, or a librarian row of another length,
        passes no ``proof``, and any other ``proof='static'``. The CLI's
        defaults make the twelve on stone with plains villagers, and its
        default ``--name`` is ``trading-hall``."""
        self.assertIs(trading_hall.lay, lamp_switch.lay)
        self.assertIs(trading_hall.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        fletchers = ("fletcher", "fletcher")
        with mock.patch.object(trading_hall, "lay", recorded):
            found = trading_hall.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                professions=fletchers, casing=ANDESITE, type="desert",
                write=True, name="n2", dimension="minecraft:the_nether",
                out=print)
            default = self.main("a world", "--at", "3", "4")
            row = self.main("a world", "--at", "3", "4", "--professions",
                            *["librarian"] * 5)
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              "--professions", *fletchers, "--casing",
                              ANDESITE, "--type", "desert", "--write",
                              "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, row, given),
                         ((0, "", ""), (0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (_, cli_row, _, _, rows), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, TradingHall)
        made = rule()
        self.assertEqual(made, TradingHall(fletchers, casing=ANDESITE,
                                           type="desert"))
        then = keywords.pop("then")
        first = keywords.pop("out")
        self.assertEqual(keywords, {
            "label": "trading hall", "doorstep": TradingHall.DOORSTEP,
            "y": 70, "facing": "north", "mirrored": True, "write": True,
            "name": "n2", "dimension": "minecraft:the_nether",
            "proof": "static"})
        self.assertTrue(callable(first))
        self.assertEqual(cli_default(), TradingHall(TradingHall.TWELVE))
        self.assertEqual(defaults["name"], "trading-hall")
        self.assertNotIn("proof", defaults)
        self.assertNotIn("then_result", defaults)
        self.assertEqual(cli_row(), TradingHall(("librarian",) * 5))
        self.assertNotIn("proof", rows)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), made)
        self.assertEqual(cli["proof"], "static")
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), trading_hall.use(placed, made))

    def test_which_halls_are_trusted_static_or_refused(self):
        """A sample on stone with plains villagers, or a librarian row of
        any length there, is written at the writer's default proof; any
        other hall at ``proof='static'``, but one holding a farmer, a
        leatherworker or a librarian, which is refused; the rule's own
        ``run_only`` is what decides."""
        make = trading_hall.make
        for words in TradingHall.SAMPLES + (("librarian",) * 5,
                                            ("librarian",) * 24):
            with self.subTest(words=words):
                hall = make(words)
                self.assertTrue(trading_hall.trusted(hall))
                self.assertIsNone(trading_hall.refusal(hall))
        static = (make(("fletcher", "fletcher")),
                  make(("mason", "butcher", "armorer")),
                  make(("fletcher",), casing=ANDESITE),
                  make(("toolsmith",), type="desert"))
        for hall in static:
            with self.subTest(hall=hall):
                self.assertFalse(trading_hall.trusted(hall))
                self.assertIsNone(trading_hall.refusal(hall))
        refused = (make(("farmer", "farmer")),
                   make(("fletcher", "leatherworker")),
                   make(("librarian", "fletcher")),
                   make(TradingHall.MIXED, casing=ANDESITE),
                   make(("librarian",) * 2, type="desert"))
        for hall in refused:
            with self.subTest(hall=hall):
                self.assertFalse(trading_hall.trusted(hall))
                self.assertEqual(bool(hall.run_only), True)
                why = trading_hall.refusal(hall)
                self.assertIsNotNone(why)
                for word in hall.run_only:
                    self.assertIn(f"a {word}", why)
        self.assertEqual(set(TradingHall.RUN_ONLY), {"farmer",
                                                      "leatherworker"})

    def test_a_refusal_names_only_the_halls_holding_what_it_holds(self):
        """The halls a refusal names are those written with what the
        refused hall holds in them, and the kinds it holds are joined with
        commas and one ``and`` (or ``or``, naming the halls)."""
        librarian = trading_hall.refusal(trading_hall.make(
            ("librarian", "fletcher")))
        self.assertIn("it holds a librarian, which", librarian)
        self.assertIn("The halls written with a librarian in them, on "
                      "minecraft:stone with plains villagers: librarian rows "
                      "of 1, 2, 3 and 8 stalls, or of any other length at "
                      "tiled; the mixed three, librarian, farmer, fletcher; "
                      "and the twelve, one stall of each. ", librarian)
        three = trading_hall.refusal(trading_hall.make(
            TradingHall.TWELVE, casing="minecraft:glass"))
        self.assertIn("it holds a librarian, a farmer and a leatherworker, "
                      "which", three)
        self.assertIn("The halls written with a librarian, a farmer or a "
                      "leatherworker in them, on minecraft:stone with plains "
                      "villagers: librarian rows", three)

    def test_two_farmers_are_refused_before_anything_is_laid(self):
        """A hall of two farmers is none the game ran and holds a farmer's
        composter: refused by the example as the rule is made, exit 2,
        nothing said but the refusal on stderr, and nothing written, with
        or without ``--write``; the refusal names the halls that do hold
        one and says why in the rule's own words."""
        words = trading_hall.refusal(trading_hall.make(("farmer", "farmer")))
        self.assertEqual(words, (
            "trading hall of farmer, farmer on minecraft:stone with plains "
            "villagers is none the game has run, and it holds a farmer, "
            "which the writer refuses at proof='static'. The halls written "
            "with a farmer in them, on minecraft:stone with plains "
            "villagers: the mixed three, librarian, farmer, fletcher; and "
            "the twelve, one stall of each. This hall holds a farmer's composter: the "
            "static signal model has no rest rule for it, so the writer "
            "refuses it at proof='static' as not judged, and it is written "
            "only as one of the samples the game has run, the mixed three "
            "or the twelve."))
        directory, _ = self.scene()
        self.assertRefusedBeforeLaying(directory, words, "--professions",
                                       "farmer", "farmer")
        leather = trading_hall.refusal(trading_hall.make(
            ("leatherworker", "fletcher")))
        self.assertIn("The halls written with a leatherworker in them, on "
                      "minecraft:stone with plains villagers: the twelve, "
                      "one stall of each. ", leather)
        self.assertRefusedBeforeLaying(directory, leather, "--professions",
                                       "leatherworker", "fletcher")

    def test_the_twelve_are_run(self):
        """The default hall, the twelve: its first line, ``proof: run,
        26.4``, twelve villagers written, its ``use`` line, the dry run's
        last line, and the world's files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.first(12))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("entities written: 12 (0 already standing)", said)
        rule = TradingHall(TradingHall.TWELVE)
        self.assertIn(trading_hall.use(self.placed(rule), rule), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_two_fletchers_are_static_said_in_the_first_line(self):
        """A hall of two fletchers is none the game ran and holds no
        workstation the static checks refuse: the example passes
        ``proof='static'`` itself, its first line saying so, and the writer
        writes it at ``static, 26.4.1``."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--professions", "fletcher",
                                  "fletcher")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.first(2) + "; " + trading_hall.STATIC)
        self.assertIn(f"proof: {STATIC}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        # A sample says nothing of it.
        code, said, _ = self.at(directory, "--professions", "librarian")
        self.assertEqual((code, said.splitlines()[0]), (0, self.first(1)))

    def test_a_row_of_five_is_tiled_and_laid_again_leaves_its_villagers(
            self):
        """``--professions`` five librarians, a librarian row the game did
        not run, is written at ``tiled, 26.4.1``, saved, accepted and read
        back at rest, a villager in each stall. Then one villager is given
        its job as the game gives it and another stands off-center in its
        stall's cell: a second session with ``--y`` the floor it stood on
        writes nothing and leaves every villager as it stands, its
        profession and place kept, every region and entity file byte for
        byte."""
        directory, _ = self.scene()
        five = ("librarian",) * 5
        code, said, err = self.at(directory, "--professions", *five,
                                  "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.first(5))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 5, did not run", said)
        self.assertSaved(directory, said, "trading-hall")
        rule = TradingHall(five)
        placed = self.placed(rule)
        self.assertStandsAtRest(directory, placed)
        stalls = [placed.world_cell(cell) for cell in rule.stalls]
        save = MinecraftSave.load(directory)
        for cell in stalls:
            self.assertEqual(str(stored(save, cell)["id"]),
                             Occupant.villager("plains").kind)
        librarian = profession_id("librarian")
        stored(save, stalls[0])["VillagerData"]["profession"] = TagString(
            librarian)
        off = (stalls[3][0] + 0.8, float(stalls[3][1]), stalls[3][2] + 0.3)
        stored(save, stalls[3])["Pos"] = doubles(off)
        save.save()
        before = regions(directory)
        printed = []
        found = trading_hall.run(directory, *AT, y=FLOOR, professions=five,
                                 write=True, name="again",
                                 out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.entities,
                          result.entities_already),
                         (0, 0, 5))
        self.assertIn("entities written: 0 (5 already standing)\n",
                      "\n".join(printed))
        self.assertEqual(len(found["diff"]), 0)
        self.assertLeftAsFound(directory, before, worksites=True)
        back = MinecraftSave.load(directory)
        self.assertEqual(str(stored(back, stalls[0])["VillagerData"]
                             ["profession"]), librarian)
        self.assertEqual([float(v) for v in stored(back, stalls[3])["Pos"]],
                         list(off))
        # The aisle is open to the sky, so the ground at --at is still the
        # hall's floor: a session with no --y finds it there too.
        code, said, err = self.at(directory, "--professions", *five)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.first(5))
        self.assertIn("entities written: 0 (5 already standing)", said)

    def test_its_line_names_the_aisle_and_windows(self):
        """At (8, 8) facing south, a librarian row of two: the line says
        where the aisle runs, where to step in, which side the stalls stand
        on and where the windows are, by world cells, then the rule's own
        ``describe()`` on one line, the baby zombie among it."""
        rule = TradingHall(("librarian",) * 2)
        line = trading_hall.use(self.placed(rule), rule)
        self.assertEqual(line, (
            "the aisle runs east from (8, 64, 8) to (12, 64, 8), two cells "
            "high: step in from (8, 63, 7), the stalls standing south of it, and trade through the "
            "window over each workstation; the first window is at (9, 65, "
            "9) and the last at (11, 65, 9). "
            + " ".join(rule.describe().splitlines())))
        self.assertIn("A baby zombie is under a block tall and fits through "
                      "a trading window", line)
        one = TradingHall(("librarian",))
        self.assertIn("its one window is at (9, 65, 9). ",
                      trading_hall.use(self.placed(one), one))

    def test_its_compass_words_turn_in_every_frame(self):
        """In each of the eight frames the side the stalls stand on is the
        side of the aisle the first window's world cell is on, and every
        cell the line names is a world cell of the placed hall."""
        rule = TradingHall(("librarian",) * 3)
        compass = {(0, -1): "north", (0, 1): "south", (-1, 0): "west",
                   (1, 0): "east"}
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                placed = rule.turned(Frame((30, FLOOR, 30), facing,
                                           mirrored=mirrored))
                window = placed.world_cell(rule.windows[0])
                aisle = placed.world_cell((rule.windows[0][0], 1, 0))
                side = compass[(window[0] - aisle[0], window[2] - aisle[2])]
                with self.subTest(facing=facing, mirrored=mirrored):
                    line = trading_hall.use(placed, rule)
                    self.assertIn(f"the stalls standing {side} of it", line)
                    start = placed.world_cell(rule.aisle[0])
                    end = placed.world_cell((rule.aisle[1][0], 0, 0))
                    run = compass[((end[0] > start[0]) - (end[0] < start[0]),
                                   (end[2] > start[2]) - (end[2] < start[2]))]
                    self.assertIn(f"the aisle runs {run} from {start} to "
                                  f"{end}, two cells high", line)
                    self.assertNotEqual(run, side)
                    for local in (TradingHall.DOORSTEP,
                                  rule.windows[0], rule.windows[-1]):
                        self.assertIn(str(placed.world_cell(local)), line)


class SourceTests(unittest.TestCase):
    """Neither example spells an entity's or a profession's id."""

    def test_neither_example_spells_an_entity_or_profession_id(self):
        ids = set(item_registry.ENTITY_IDS) | {
            profession_id(word) for word in PROFESSIONS}
        for example in (cart_station, trading_hall):
            with self.subTest(example=example.__name__):
                with open(example.__file__, encoding="utf-8") as handle:
                    source = handle.read()
                spelled = set(re.findall(r"minecraft:[a-z0-9_/.]+", source))
                self.assertEqual(spelled & ids, set())
                # Nor as a bare path, or an id built from the namespace and
                # a path: no string in its code (its docstrings aside) is an
                # entity's path or the namespace alone.
                paths = {i.split(":", 1)[1] for i in item_registry.ENTITY_IDS}
                found = [text for text in _code_strings(source)
                         if text in paths or text in ("minecraft",
                                                      "minecraft:")]
                self.assertEqual(found, [])


def _code_strings(source):
    """Every string constant in ``source``'s code, the pieces of its
    f-strings among them, but not its docstrings."""
    tree = ast.parse(source)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)) and node.body:
            head = node.body[0]
            if (isinstance(head, ast.Expr)
                    and isinstance(head.value, ast.Constant)):
                docs.add(id(head.value))
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docs]


if __name__ == "__main__":
    unittest.main()
