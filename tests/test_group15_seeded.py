"""Group 15's segment S7: the seeded route's place of a beehive, and
``--make-grove``.

``--then place`` refuses every block that keeps a block entity, since the
driver's write makes one empty -- but for a ``minecraft:beehive`` where the
world stores one: a change of state alone keeps the block entity there, so a
place moves the hive's level as a bee coming home does. ``--make-grove DIR``
makes the grove's world -- the honey station and the tree farm, each at
``run`` at an interior hash class -- and prints the ``--seeded`` command
that fills the hive twice and counts 3 and then 6 honeycomb, and grows two
birches and reads each felled into the rack.

Nothing here starts the game: the installed game is patched to the shipped
table's, every launch is refused, and a run is answered by a canned
protocol-1 result.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.apiary import HoneyStation  # noqa: E402
from heaton_voxel.craft.build.machines.timber import TreeFarm  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.test_group14_seeded import (  # noqa: E402
    _canned, _event_faults, _mob, _parser_error, _placed, _printed, _quiet_main, bm)

HIVE = "minecraft:beehive"
FULL = "minecraft:beehive[facing=south,honey_level=5]"
EMPTY = "minecraft:beehive[facing=south,honey_level=0]"
NEST = "minecraft:bee_nest[facing=south,honey_level=5]"
LOG = "minecraft:birch_log[axis=y]"
SAPLING = "minecraft:birch_sapling[stage=0]"
AT = (1, 2, 3)


def _world(stored) -> mock.Mock:
    """A save that stores ``stored``, ``{cell: state text}``, and air
    elsewhere."""
    save = mock.Mock()
    save.get_block.side_effect = lambda x, y, z, dimension=None: BlockState.parse(
        stored.get((x, y, z), "minecraft:air"))
    return save


# --------------------------------------------------------------------------
# --then place of a beehive
# --------------------------------------------------------------------------


class PlaceHiveTests(unittest.TestCase):
    """A beehive placed over the one that stands there, and nowhere else;
    every other block that keeps a block entity still refused."""

    def test_a_hive_is_placed_where_one_stands(self):
        self.assertEqual(bm.place_step((AT, FULL), hives={AT}),
                         {"op": "place_abs", "at": [1, 2, 3], "state": FULL})

    def test_a_hive_where_none_stands_is_refused(self):
        for hives in ((), {(1, 2, 4)}):
            with self.subTest(hives=hives), self.assertRaises(NBTError) as caught:
                bm.place_step((AT, FULL), hives=hives)
            self.assertEqual(
                str(caught.exception),
                f"a seeded run's place of {FULL} at (1, 2, 3): no {HIVE} stands "
                f"there, and a place changes the state of one that does, which keeps "
                f"what it holds; one written new would be the driver's, empty")

    def test_every_other_block_that_keeps_one_is_refused_even_there(self):
        for text in ("minecraft:chest", NEST, "minecraft:hopper", "minecraft:dispenser"):
            with self.subTest(text=text), self.assertRaises(NBTError) as caught:
                bm.place_step((AT, text), hives={AT})
            self.assertIn("it keeps a block entity, which the driver's write makes "
                          "empty", str(caught.exception))
        self.assertIn("it keeps a block entity",
                      _parser_error("place", "1", "2", "3", NEST))

    def test_the_parser_reads_one_and_the_words_read_back(self):
        parser = bm._parser()
        then = bm._then([["place", "1", "2", "3", FULL]], parser)
        self.assertEqual(then, [("place", (AT, FULL))])
        line = " ".join(shlex.quote(str(word)) for word in bm._then_words(then))
        self.assertEqual(bm._then(parser.parse_args(shlex.split(line)).then, parser), then)
        self.assertIn("honey_level", _parser_error("place", "1", "2", "3",
                                                   f"{HIVE}[honey_level=6]"))

    def test_the_steps_take_the_hives_the_world_stores(self):
        box = ((0, 0, 0), (4, 4, 4))
        then = [("place", (AT, FULL)), ("wait", 70), ("place", (AT, FULL))]
        steps = bm.seeded_steps([box], then=then, wait=0, hives={AT})
        self.assertEqual([step for step in steps if step["op"] == "place_abs"],
                         [{"op": "place_abs", "at": [1, 2, 3], "state": FULL}] * 2)
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps([box], then=then, wait=0)
        self.assertIn(f"no {HIVE} stands there", str(caught.exception))
        # A place of another block over it takes it away, and what it held.
        gone = [("place", (AT, "minecraft:stone")), ("place", (AT, FULL))]
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps([box], then=gone, wait=0, hives={AT})
        self.assertIn(f"no {HIVE} stands there", str(caught.exception))

    def test_what_the_world_stores_decides_it(self):
        then = [("place", (AT, FULL)), ("wait", 70), ("place", (AT, FULL)),
                ("place", ((7, 7, 7), "minecraft:stone"))]
        self.assertEqual(bm.placed_hives(_world({AT: EMPTY}), then), ({AT}, []))
        for stored in ("minecraft:air", "minecraft:chest", NEST):
            with self.subTest(stored=stored):
                hives, faults = bm.placed_hives(_world({AT: stored}), then[:1])
                self.assertEqual(hives, set())
                self.assertEqual(len(faults), 1, faults)
                self.assertTrue(faults[0].startswith(
                    f"--then place of {FULL} at (1, 2, 3): the world stores {stored}"),
                    faults)
        unread = mock.Mock()
        unread.get_block.return_value = None
        self.assertIn("the world stores nothing that can be read there",
                      bm.placed_hives(unread, then[:1])[1][0])
        hives, faults = bm.placed_hives(
            _world({AT: EMPTY}), [("place", (AT, "minecraft:stone")),
                                  ("place", (AT, FULL))])
        self.assertEqual((hives, faults), (set(), [
            f"--then place of {FULL} at (1, 2, 3): the place of minecraft:stone before "
            f"it takes the hive there away, and what it holds with it"]))

    def test_the_place_of_a_hive_is_judged_by_what_the_game_holds_after_it(self):
        then = [("place", (AT, FULL)), ("place", (AT, FULL))]
        self.assertEqual(_event_faults([_placed(AT, FULL)] * 2, then), [])
        self.assertEqual(_event_faults([_placed(AT, FULL), _placed(AT, EMPTY)], then), [
            f"the place of {FULL} at (1, 2, 3): the game holds {EMPTY} there after it"])
        self.assertEqual(_event_faults([_placed(AT, FULL)], then), [
            f"the place of {FULL} at (1, 2, 3) left no place_abs event: the driver "
            f"wrote nothing there"])


# --------------------------------------------------------------------------
# --make-grove
# --------------------------------------------------------------------------


#: The rule each machine of the grove's world is, by label.
MACHINES = {"station": HoneyStation(), "farm": TreeFarm()}

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``{"scratch", "world", "made", "out", "code"}``: the grove's world
    made once a process by ``--make-grove`` in a scratch directory, ``made``
    what :func:`bm.grove_world` gave."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-grove-")
        world = os.path.join(scratch, "world")
        given = {}
        real = bm.grove_world

        def making(directory):
            found = real(directory)
            given.update(found)
            return found

        with mock.patch.object(bm, "grove_world", side_effect=making):
            code, out, err = _quiet_main(["--make-grove", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err, code=code)
    return _MADE


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _hold(result, boxes, names, name, states) -> None:
    """Make the canned ``result`` hold ``states``, ``{cell: state text}``,
    at the read ``name`` and every read after it."""
    for read in names[names.index(name):]:
        for index, (low, high) in enumerate(boxes):
            shot = result["snapshots"][f"{read}_{index}"]
            order = [(x, y, z) for y in range(low[1], high[1] + 1)
                     for z in range(low[2], high[2] + 1)
                     for x in range(low[0], high[0] + 1)]
            for cell, text in states.items():
                if cell in order:
                    if text not in shot["palette"]:
                        shot["palette"].append(text)
                    shot["cells"][order.index(cell)] = shot["palette"].index(text)


class GroveWorldTests(unittest.TestCase):
    """``grove_world`` and ``--make-grove``, under the shipped tables, which
    hold the apiaries' and timbers' verdicts: both machines written at
    ``run`` in air and apart at interior hash classes; and the ``--seeded``
    command printed, read back by the bench's own readers, planned with no
    game, and judged over a canned result."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        assert found["code"] == 0, found["out"]

    def printed(self):
        line = _printed(self.out)
        self.assertEqual(line, bm.grove_command(self.world, self.made,
                                                bm.grove_measures(self.made)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        then = bm._then(args.then, parser)
        names = bm.read_names(then)
        asked = dict(then=then, counts=bm._holds_at(args.holds_at, names, parser),
                     expects=bm._expects(args.expect, names, parser))
        return args, then, asked

    def test_both_are_written_at_run_in_air_and_apart(self):
        self.assertEqual(list(self.made), list(MACHINES))
        save = MinecraftSave.load(self.world)
        boxes = []
        for label, at in bm.GROVE_AT:
            with self.subTest(machine=label):
                made, rule = self.made[label], MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertIn(rule, catalog.samples(entry))
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(str(made["result"].proof).split(":")[0],
                                 f"run, {proven.GAME_VERSION}")
                for cell, state in made["placed"].world_cells().items():
                    self.assertEqual(save.get_block(*cell).canonical(),
                                     state.canonical(), cell)
                low, high = made["box"]
                plow, phigh = bm.GROVE_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertEqual(len(bm._chunks(low, high)), 1, (low, high))
                cells_low, cells_high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(cells_low, cells_high))
                self.assertTrue(made["positional"])
                self.assertIsNotNone(made["site"])
                self.assertEqual(made["site"],
                                 sc.site_class(made["placed"].corner(), size))
                self.assertEqual({bm._grove_finding(line, made)
                                  for line in made["unjudged"]},
                                 set(bm.GROVE_LEFT[label]))
                boxes.append(made["box"])
        (low, high), (other_low, other_high) = boxes
        self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                            for a in (0, 1, 2)))
        self.assertIn("finish() found nothing, and left 11 findings not judged",
                      self.out)

    def test_the_hive_is_filled_twice_and_its_comb_counted(self):
        args, then, asked = self.printed()
        cells = self.made["station"]["cells"]
        self.assertEqual(args.vendor, "fixtures/machines/seeded/grove.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box],
                         bm.grove_boxes(self.made))
        self.assertEqual(then[:6], [
            ("place", (cells["hive"], FULL)), ("wait", 70), ("read", "station_cut_1"),
            ("place", (cells["hive"], FULL)), ("wait", 70), ("read", "station_cut_2")])
        self.assertEqual([row for row in asked["counts"] if row[2] == stock.HONEYCOMB],
                         [("station_cut_1", cells["chest"], stock.HONEYCOMB, 3),
                          ("station_cut_2", cells["chest"], stock.HONEYCOMB, 6)])
        for name in ("station_cut_1", "station_cut_2"):
            self.assertIn((name, cells["hive"],
                           BlockState.parse(f"{HIVE}[honey_level=0]")), asked["expects"])

    def test_two_birches_are_grown_and_read_in_the_rack(self):
        args, then, asked = self.printed()
        cells = self.made["farm"]["cells"]
        sapling = cells["sapling"]
        grow = ("grow", (sapling, sapling, 400, (sapling, "minecraft:birch_log")))
        self.assertEqual(then[6:], [
            grow, ("wait", 440), ("read", "farm_felled_1"),
            ("place", (sapling, SAPLING)),
            grow, ("wait", 440), ("read", "farm_felled_2")])
        for tree in (1, 2):
            name = f"farm_felled_{tree}"
            held = {cell: state for read, cell, state in asked["expects"] if read == name}
            logs = {cell for cell, state in held.items()
                    if state.name == "minecraft:birch_log"}
            self.assertEqual(logs, {cell for column in cells["rack"][:tree]
                                    for cell in column[:5]})
            self.assertEqual(len(logs), 5 * tree)
            for cell in (sapling, *cells["trunk"]):
                self.assertEqual(held[cell].name, "minecraft:air")
            for cell in cells["pistons"]:
                self.assertEqual(held[cell].properties, {"extended": "false"})
            for cell in cells["rams"]:
                self.assertEqual(held[cell].name, "minecraft:crimson_stem")
        # No leaf is asked: where one hangs is the level's random.
        self.assertFalse([state for _, _, state in asked["expects"]
                          if state.name.endswith("_leaves")])
        # What a broken leaf drops lies 6,000 ticks at most, and the last read
        # would find it: the run's last wait outlasts it.
        self.assertGreater(args.wait, 6000)

    def test_the_dry_form_plans_the_steps_with_no_game(self):
        args, then, _ = self.printed()
        code, out, err = _quiet_main(shlex.split(_printed(self.out))[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        hive = self.made["station"]["cells"]["hive"]
        self.assertEqual(printed, bm.seeded_steps(bm.grove_boxes(self.made), then=then,
                                                  wait=args.wait, hives={hive}))
        ops = [step["op"] for step in printed]
        self.assertEqual((ops.count("place_abs"), ops.count("random_tick_abs")), (3, 2))
        self.assertIn(f"seeded: 2 boxes in {OVERWORLD}", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    def test_a_hive_placed_where_the_world_stores_none_is_refused_before_it_runs(self):
        words = shlex.split(_printed(self.out))[2:]
        at = words.index("place")
        chest = self.made["station"]["cells"]["chest"]
        words[at + 1:at + 4] = [str(v) for v in chest]
        code, out, err = _quiet_main(words + ["--dry-run"])
        self.assertEqual(code, 2, out + err)
        self.assertIn(f"--then place of {FULL} at {chest}: the world stores "
                      f"minecraft:chest", out)
        self.assertIn("nothing run, nothing written", out)
        self.assertNotIn('"op"', out)

    def canned(self, save, then, *, combs=(3, 6), trees=2, hive=EMPTY, mobs=(),
               places=None):
        """The result of a run where the station cut twice and the farm
        felled ``trees`` birches, or as told."""
        boxes = bm.grove_boxes(self.made)
        station, farm = self.made["station"]["cells"], self.made["farm"]["cells"]
        held = {(f"station_cut_{cut}", station["chest"]): ((stock.HONEYCOMB, count),)
                for cut, count in enumerate(combs, 1)}
        result = _canned(save, boxes, then, held=held, mobs=mobs, places=places)
        names = bm.read_names(then)
        _hold(result, boxes, names, "station_cut_1", {station["hive"]: hive})
        for tree in range(1, trees + 1):
            _hold(result, boxes, names, f"farm_felled_{tree}", {
                farm["sapling"]: "minecraft:air",
                **dict.fromkeys(farm["rack"][tree - 1][:5], LOG)})
        return result, boxes

    def test_the_asks_hold_over_a_run_where_both_worked(self):
        _, then, asked = self.printed()
        save = MinecraftSave.load(self.world)
        result, boxes = self.canned(save, then)
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [])

    def test_each_way_it_can_fail_is_found(self):
        _, then, asked = self.printed()
        save = MinecraftSave.load(self.world)
        station, farm = self.made["station"]["cells"], self.made["farm"]["cells"]
        # The hive filled and never cut: the level stands, no comb falls.
        result, boxes = self.canned(save, then, combs=(0, 0), hive=FULL)
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 4, found)
        self.assertEqual(sum(str(station["hive"]) in line for line in found), 2, found)
        self.assertEqual(sum(str(station["chest"]) in line for line in found), 2, found)
        # The game took the second place otherwise.
        result, boxes = self.canned(save, then, places=[FULL, EMPTY, SAPLING])
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [
            f"the place of {FULL} at {station['hive']}: the game holds {EMPTY} there "
            f"after it"])
        # The second birch never came: five logs short.
        result, boxes = self.canned(save, then, trees=1)
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 5, found)
        for cell in farm["rack"][1][:5]:
            self.assertTrue(any(str(cell) in line for line in found), found)
        # A dropped sapling between two reads is no finding; at the last it is.
        x, y, z = farm["sapling"]
        item = _mob("minecraft:item", (x + 0.5, y, z + 0.5))
        result, boxes = self.canned(save, then, mobs={"farm_felled_2": [item]})
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [])
        result, boxes = self.canned(save, then, mobs={"last": [item]})
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [
            f"{farm['sapling']}: the game's last entity read holds a minecraft:item "
            f"there, which the world does not store"])


class GroveRefusalTests(unittest.TestCase):
    """What the grove's world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-grove-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_farm_at_a_seamed_site_is_refused_before_anything_is_written(self):
        world = os.path.join(self.directory, "world")
        seamed = next((-488, 72, z) for z in range(512)
                      if bm._site_of(TreeFarm().at(-488, 72, z))[1] is None)
        at = tuple((label, seamed if label == "farm" else where)
                   for label, where in bm.GROVE_AT)
        with mock.patch.object(bm, "GROVE_AT", at), \
                self.assertRaises(NBTError) as caught:
            bm.grove_world(world)
        self.assertIn(f"the farm machine holds dust or a piston and stands at {seamed}, "
                      f"a seamed site", str(caught.exception))
        save = MinecraftSave.load(world)
        station = HoneyStation().at(*dict(at)["station"])
        self.assertTrue(all(save.get_block(*cell).name in bm.AIR_BLOCKS
                            for cell in station.world_cells()))

    def test_what_finish_finds_is_refused(self):
        real = bm.Builder.finish
        # The farm may leave its one cell with no rest rule, and no other.
        line = "machine 'farm': not judged: (0, 0, 0) minecraft:x: no rest rule for a x"

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(line)
            return found

        with mock.patch.object(bm.Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.grove_world(os.path.join(self.directory, "world"))
        self.assertEqual(str(caught.exception),
                         f"finish() found what a grove's world must not hold: not "
                         f"judged: {line}")

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-grove", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("the grove's world is made in a new directory", out)
        code, _, err = _quiet_main(["--make-grove", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-grove makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given = _made()["made"]
        measures = bm.grove_measures(given)
        for label in MACHINES:
            with self.subTest(machine=label):
                machine = {**given[label],
                           "placed": MACHINES[label].turned(Frame((-488, 72, 6), "west"))}
                with self.assertRaises(NBTError) as caught:
                    bm.grove_steps({**given, label: machine}, measures)
                self.assertIn(f"the {label}'s steps are its rule's",
                              str(caught.exception))

    def test_the_waits_are_the_vendored_records(self):
        given = _made()["made"]
        self.assertEqual(bm.grove_measures(given), {
            "station": {"comb_1": 30, "comb_2": 30, "comb_read": 70},
            "farm": {"grow": 400, "grown_read": 440}})
        # The latest copy decides the comb's wait.
        with mock.patch.object(bm, "_vendored_spans",
                               return_value={"comb_1": (30, 30), "comb_2": (30, 55)}):
            self.assertEqual(bm.grove_measures(given)["station"]["comb_read"], 95)
        # A run that waits otherwise than the scenario its record is of.
        with mock.patch.object(bm, "GROVE_GROWN", 441), \
                self.assertRaises(NBTError) as caught:
            bm.grove_measures(given)
        self.assertIn("gives its sapling 400 ticks and waits 440, and its seeded run "
                      "gives 400 and waits 441", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
