"""Group 17's segment S9: ``--make-foundry``.

``--make-foundry DIR`` makes the foundry's world -- the iron farm and the
portal gold farm 3 wide at ``run``, and the portal gold farm 6 wide at
``tiled``, in air and apart, no mob in any -- and prints the ``--seeded``
command that brings the iron farm its zombie and its villagers, keeps them
two nights and two days by setting the clock, counts its iron, and walks
twelve zombified piglins off each portal's beam and counts their gold. It
asks nothing the bench had not: every option of the command is an earlier
group's.

Nothing here starts the game: the installed game is patched to the shipped
table's, every launch is refused, and a run is answered by a canned
protocol-1 result -- but for ``VendoredFoundryTests``, whose oracle is
``fixtures/machines/seeded/foundry.json``, what the game gave, red by name
wherever that file is not there.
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

from heaton_voxel.craft.build.machines import catalog, proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm  # noqa: E402
from heaton_voxel.craft.build.machines.ironfarm import IronFarm  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.test_group14_seeded import (  # noqa: E402
    _canned, _mob, _printed, _quiet_main, bm)

VILLAGER, ZOMBIE, GOLEM = stock.VILLAGER, stock.ZOMBIE, stock.IRON_GOLEM
PIGLIN = stock.ZOMBIFIED_PIGLIN
IRON, NUGGET, FLESH = stock.IRON, stock.GOLD_NUGGET, stock.ROTTEN_FLESH

#: The rule each machine of the foundry's world is, by label, and the proof
#: it is written at.
MACHINES = {"iron": (IronFarm(), "run"),
            "portal_3": (PortalGoldFarm(3), "run"),
            "portal_6": (PortalGoldFarm(6), "tiled")}
PORTALS = ("portal_3", "portal_6")
#: The run's reads, in order, each of every box.
READS = ("first", "iron_kept", "gold_fallen", "last")

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``{"scratch", "world", "made", "out", "code"}``: the foundry's world
    made once a process by ``--make-foundry`` in a scratch directory,
    ``made`` what :func:`bm.foundry_world` gave."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-foundry-")
        world = os.path.join(scratch, "world")
        given = {}
        real = bm.foundry_world

        def making(directory):
            found = real(directory)
            given.update(found)
            return found

        with mock.patch.object(bm, "foundry_world", side_effect=making):
            code, out, err = _quiet_main(["--make-foundry", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err, code=code)
    return _MADE


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _asked(line):
    """``(args, then, asked)`` of the printed command ``line``, read back by
    the bench's own readers, ``asked`` as ``seeded_faults`` takes it."""
    parser = bm._parser()
    args = parser.parse_args(shlex.split(line)[2:])
    then = bm._then(args.then, parser)
    names = bm.read_names(then)
    return args, then, dict(
        then=then, ranges=bm._holds_between(args.holds_between, names, parser),
        expects=bm._expects(args.expect, names, parser),
        entities_counted=bm._entities_counted(args.entities_in, names, parser))


class FoundryCase(unittest.TestCase):
    """What both classes below read: the world, once a process."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        assert found["code"] == 0, found["out"]
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        cls.save = MinecraftSave.load(cls.world)
        cls.boxes = bm.foundry_boxes(cls.made)

    def cells(self, label) -> dict:
        return self.made[label]["cells"]


class FoundryWorldTests(FoundryCase):
    """``foundry_world`` and ``--make-foundry``, under the shipped table,
    which holds the iron farm's and the portal gold farms' verdicts; and the
    ``--seeded`` command printed, read back by the bench's own readers,
    planned with no game, and judged over a canned result both ways."""

    # -- the world -----------------------------------------------------------

    def test_each_is_written_at_its_proof_in_air(self):
        self.assertEqual(list(self.made), list(MACHINES))
        for label, at in bm.FOUNDRY_AT:
            with self.subTest(machine=label):
                made, (rule, level) = self.made[label], MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual((made["rule"], made["family"]), (rule, entry.family))
                self.assertEqual(made["placed"], rule.at(*at))
                proof = made["result"].proof
                self.assertEqual((proof.level, proof.staged), (level, ()))
                self.assertIn(proven.GAME_VERSION, str(proof).split(":")[0])
                cells = made["placed"].world_cells()
                for cell, state in cells.items():
                    self.assertEqual(self.save.get_block(*cell).canonical(),
                                     state.canonical(), cell)
                for cell in made["placed"].world_volume():
                    if cell not in cells:
                        self.assertIn(self.save.get_block(*cell).name, bm.AIR_BLOCKS)
        # Width 6 is no sample: it stands on the tiling alone.
        entry = next(e for e in catalog.RULES if e.rule == "PortalGoldFarm")
        self.assertIn(PortalGoldFarm(3), catalog.samples(entry))
        self.assertNotIn(PortalGoldFarm(6), catalog.samples(entry))
        self.assertIn("the iron at run, the portal_3 at run, the portal_6 at tiled; "
                      "finish() found nothing and left nothing not judged", self.out)

    def test_no_mob_is_written(self):
        for low, high in self.boxes:
            for chunk in bm._chunks(low, high):
                _, entities, unread = bm._stored_entities(self.save.dimension(None),
                                                          chunk, low, high)
                self.assertEqual((entities, unread), ([], None))

    def test_the_machines_stand_out_of_each_others_reach(self):
        plow, phigh = bm.FOUNDRY_PADDING
        for low, high in self.boxes:
            self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                for i in (0, 2)))
        # A piglin goes for an egg within 23 blocks, whosever it is.
        for label, other in (PORTALS, PORTALS[::-1]):
            egg = self.cells(other)["egg"]
            for cell in self.cells(label)["columns"]:
                self.assertGreater(abs(cell[0] - egg[0]), 23, (label, cell))
        # A golem is summoned onto a floor within 8 blocks of a villager.
        low, high = self.cells("iron")["room"]
        for label in PORTALS:
            (olow, ohigh) = self.made[label]["box"]
            self.assertTrue(ohigh[0] < low[0] - 8 or high[0] + 8 < olow[0], label)

    # -- the command ---------------------------------------------------------

    def printed(self):
        line = _printed(self.out)
        self.assertEqual(line, bm.foundry_command(self.world, self.made))
        return _asked(line)

    def test_the_iron_farm_is_stocked_and_kept_two_nights_and_two_days(self):
        args, then, _ = self.printed()
        self.assertEqual(args.vendor, "fixtures/machines/seeded/foundry.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box], self.boxes)
        placed = self.made["iron"]["placed"]
        # The zombie and three plain villagers, where the rule stocks them.
        self.assertEqual(
            {(cell, kind) for _, (cell, kind, *_) in then[:4]},
            {(placed.world_cell(cell), kind) for cell, kind, _ in IronFarm.stock()})
        self.assertEqual([value[1] for _, value in then[:4]], [ZOMBIE] + [VILLAGER] * 3)
        for verb, (_, kind, text, free_will) in then[:4]:
            self.assertEqual((verb, free_will), ("spawn", True))
            tag = parse_snbt(text)
            if kind == VILLAGER:
                # Plain: one that brought a sleep with it would summon with
                # no night kept.
                self.assertNotIn("Brain", tag)
            else:
                self.assertEqual((int(tag["NoAI"]), int(tag["PersistenceRequired"])),
                                 (1, 1))
        self.assertEqual(then[4:15], [
            ("time", 12000), ("wait", 6000), ("time", 6000), ("wait", 16000),
            ("time", 12000), ("wait", 6000), ("time", 6000), ("wait", 16000),
            ("read", "iron_kept"),
            ("discard", (VILLAGER, *self.made["iron"]["box"])),
            ("discard", (ZOMBIE, *self.made["iron"]["box"]))])
        # A sleep counts for 24,000 ticks, so each night's reaches its day's
        # end, and a night kept is the only sleep they have.
        self.assertLess(bm.FOUNDRY_NIGHT + bm.FOUNDRY_DAY, 24000)

    def test_twelve_piglins_walk_from_each_portals_far_end(self):
        args, then, _ = self.printed()
        gold = then[15:]
        self.assertEqual([verb for verb, _ in gold], ["spawn"] * 24 + ["wait", "read"])
        self.assertEqual(gold[24:], [("wait", 3000), ("read", "gold_fallen")])
        for order, label in enumerate(PORTALS):
            with self.subTest(machine=label):
                rule, placed = MACHINES[label][0], self.made[label]["placed"]
                spawned = [value for _, value in gold[12 * order:12 * (order + 1)]]
                far = [placed.world_cell((rule.width - 1 - i % 3, 27, 0))
                       for i in range(12)]
                self.assertEqual([value[0] for value in spawned], far)
                self.assertEqual(far[0], placed.world_cell(rule.far_corner))
                self.assertLessEqual(set(far), set(self.cells(label)["portal"]))
                for _, kind, text, free_will in spawned:
                    self.assertEqual((kind, free_will), (PIGLIN, True))
                    self.assertEqual(int(parse_snbt(text)["PortalCooldown"]), 300)
        # An item outlives none of it.
        self.assertGreater(args.wait, 6000)

    def test_the_command_asks_this_and_nothing_else(self):
        """Every ask of the command, whole, so that one dropped is found."""
        args, _, asked = self.printed()
        iron = self.cells("iron")
        self.assertEqual(asked["entities_counted"], [
            ("iron_kept", VILLAGER, 3, 3, *iron["room"]),
            ("iron_kept", ZOMBIE, 1, 1, *iron["post"]),
            *(("gold_fallen", PIGLIN, 0, 0, *self.made[label]["box"])
              for label in PORTALS)])
        self.assertEqual(asked["ranges"], [
            ("iron_kept", iron["chest"], IRON, 3, 400),
            *(("gold_fallen", self.cells(label)["chest"], NUGGET, 1, 12)
              for label in PORTALS)])
        wanted = []
        for label in PORTALS:
            rule, placed = MACHINES[label][0], self.made[label]["placed"]
            stood = [placed.world_cell((x, up, 0)) for x in range(rule.width)
                     for up in range(27, 48)]
            self.assertEqual(len(stood), 21 * rule.width)
            wanted += [("gold_fallen", cell, "minecraft:nether_portal[axis=x]")
                       for cell in stood]
            wanted.append(("gold_fallen", placed.world_cell(rule.EGG),
                           "minecraft:turtle_egg[eggs=1,hatch=0]"))
        self.assertEqual(sorted((name, cell, str(state))
                                for name, cell, state in asked["expects"]),
                         sorted(wanted))
        room, post = iron["room"], iron["post"]
        self.assertEqual({(x, y, z) for x in range(room[0][0], room[1][0] + 1)
                          for y in range(room[0][1], room[1][1] + 1)
                          for z in range(room[0][2], room[1][2] + 1)},
                         {self.made["iron"]["placed"].world_cell(cell)
                          for cell in IronFarm.ROOM})
        self.assertEqual(set(post), {self.made["iron"]["placed"].world_cell(cell)
                                     for cell in IronFarm.ZOMBIE_CELLS})
        # Each box's chest fills, so no sameness is asked, and no other option
        # is needed.
        for unused in ("same", "same_blocks", "holds", "holds_at", "entity_at",
                       "entity_in", "mover", "emptied", "put", "box_ends"):
            self.assertFalse(getattr(args, unused), unused)

    def test_the_dry_form_plans_the_steps_with_no_game(self):
        args, then, _ = self.printed()
        code, out, err = _quiet_main(shlex.split(_printed(self.out))[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        steps = [json.loads(text.strip()) for text in out.splitlines()
                 if text.startswith("  {")]
        self.assertEqual(steps, bm.seeded_steps(self.boxes, then=then, wait=args.wait))
        ops = [step["op"] for step in steps]
        self.assertEqual((ops.count("spawn_abs"), ops.count("set_time"),
                          ops.count("discard_abs"), ops.count("entities_abs")),
                         (28, 4, 2, len(READS) * 3))
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    # -- canned reads --------------------------------------------------------

    def judged(self, *, villagers=3, zombies=1, iron=30, golems=0, piglins=None,
               nuggets=None, states=None, last=(), discards=None):
        """What the asks find of a run where every machine worked, or as
        told: who stands in the iron farm at its read, its iron; the piglins
        alive in each portal's box and the nuggets in its chest; ``states``,
        ``{cell: state}``, what ``gold_fallen`` holds in place of the
        world's; what stands in the last read; and what each discard took."""
        _, then, asked = self.printed()
        home, chest = self.cells("iron")["room"][0], self.cells("iron")["chest"]
        post = self.cells("iron")["post"][0]

        def at(cell):
            return tuple(v + part for v, part in zip(cell, (0.5, 0.0, 0.5)))

        kept = [_mob(VILLAGER, at((home[0] + i, home[1], home[2])))
                for i in range(villagers)]
        kept += [_mob(ZOMBIE, at(post)) for _ in range(zombies)]
        kept += [_mob(GOLEM, at((home[0], home[1] + 3, home[2])))
                 for _ in range(golems)]
        held = {("iron_kept", chest): [(IRON, iron), (stock.POPPY, 4)]}
        fallen = []
        for label in PORTALS:
            cells = self.cells(label)
            count = (nuggets or {}).get(label, 6)
            held["gold_fallen", cells["chest"]] = [(FLESH, 5)] + (
                [(NUGGET, count)] if count else [])
            fallen += [_mob(PIGLIN, at(cells["columns"][0]))
                       for _ in range((piglins or {}).get(label, 0))]
        result = _canned(self.save, self.boxes, then, held=held, discards=discards,
                         mobs={"iron_kept": kept, "gold_fallen": fallen,
                               "last": list(last)})
        for cell, text in (states or {}).items():
            (index,) = [i for i, box in enumerate(self.boxes) if bm._inside(cell, *box)]
            low, high = self.boxes[index]
            shot = result["snapshots"][f"gold_fallen_{index}"]
            shot["palette"].append(text)
            wide, deep = high[0] - low[0] + 1, high[2] - low[2] + 1
            shot["cells"][((cell[1] - low[1]) * deep + cell[2] - low[2]) * wide
                          + cell[0] - low[0]] = len(shot["palette"]) - 1
        return bm.seeded_faults(result, self.save, self.boxes, **asked)

    def test_the_asks_hold_over_a_run_where_each_worked(self):
        self.assertEqual(self.judged(), [])
        # The least and the most of what is chance, and a golem on its way.
        for told in (dict(iron=3), dict(iron=400), dict(golems=1),
                     dict(nuggets={"portal_3": 1, "portal_6": 12})):
            with self.subTest(**told):
                self.assertEqual(self.judged(**told), [])

    def test_an_iron_farm_that_gave_too_little_or_lost_anybody_is_found(self):
        cells = self.cells("iron")
        for iron in (0, 2, 401):
            with self.subTest(iron=iron):
                found = self.judged(iron=iron)
                self.assertEqual(len(found), 1, found)
                self.assertIn(str(cells["chest"]), found[0])
                self.assertIn(IRON, found[0])
        for told, kind, box, asked, held in (
                (dict(villagers=2), VILLAGER, "room", 3, 2),
                (dict(villagers=4), VILLAGER, "room", 3, 4),
                (dict(zombies=0), ZOMBIE, "post", 1, 0)):
            with self.subTest(**told):
                low, high = cells[box]
                self.assertEqual(self.judged(**told), [
                    f"{low}..{high}: --entities-in asks {asked} {kind} in the read "
                    f"iron_kept, and the game's iron_kept entity read holds {held} in "
                    f"the box"])

    def test_a_piglin_left_or_a_chest_with_no_gold_is_found(self):
        for label in PORTALS:
            low, high = self.made[label]["box"]
            with self.subTest(machine=label):
                self.assertEqual(self.judged(piglins={label: 1}), [
                    f"{low}..{high}: --entities-in asks 0 {PIGLIN} in the read "
                    f"gold_fallen, and the game's gold_fallen entity read holds 1 in "
                    f"the box"])
                for count in (0, 13):
                    found = self.judged(nuggets={label: count})
                    self.assertEqual(len(found), 1, found)
                    self.assertIn(str(self.cells(label)["chest"]), found[0])

    def test_a_portal_gone_out_or_an_egg_trodden_is_found(self):
        for label in PORTALS:
            cells = self.cells(label)
            for cell, text in ((cells["portal"][0], "minecraft:air"),
                               (cells["portal"][-1], "minecraft:air"),
                               (cells["egg"], "minecraft:air"),
                               (cells["egg"], "minecraft:turtle_egg[eggs=1,hatch=1]")):
                with self.subTest(machine=label, cell=cell, text=text):
                    found = self.judged(states={cell: text})
                    self.assertEqual(len(found), 1, found)
                    self.assertTrue(found[0].startswith(f"{cell}: "), found)
                    self.assertIn("in the read gold_fallen", found[0])

    def test_what_is_left_at_the_last_read_or_never_there_to_take_is_found(self):
        x, y, z = self.cells("iron")["room"][0]
        found = self.judged(last=[_mob(VILLAGER, (x + 0.5, y, z + 0.5))])
        self.assertEqual(found, [
            f"{(x, y, z)}: the game's last entity read holds a {VILLAGER} there, "
            f"which the world does not store"])
        found = self.judged(discards=[3, 0])
        self.assertEqual(len(found), 1, found)
        self.assertIn(f"the discard of {ZOMBIE} over", found[0])


class FoundryRefusalTests(unittest.TestCase):
    """What the foundry's world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-foundry-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.world = os.path.join(self.directory, "world")

    def refused(self) -> str:
        with self.assertRaises(NBTError) as caught:
            bm.foundry_world(self.world)
        return str(caught.exception)

    def assertNothingSaved(self):
        save = MinecraftSave.load(self.world)
        farm = IronFarm().at(*dict(bm.FOUNDRY_AT)["iron"])
        self.assertIn(save.get_block(*farm.world_cell(IronFarm.CHEST)).name,
                      bm.AIR_BLOCKS)

    def test_machines_that_overlap_are_refused_before_anything_is_written(self):
        at = dict(bm.FOUNDRY_AT)
        at["portal_6"] = at["portal_3"]
        with mock.patch.object(bm, "FOUNDRY_AT", tuple(at.items())):
            said = self.refused()
        self.assertIn("the portal_6 machine's box", said)
        self.assertIn("overlaps the portal_3 machine's", said)
        self.assertNothingSaved()

    def test_a_machine_at_another_proof_is_refused_naming_its_family(self):
        with mock.patch.dict(bm.FOUNDRY_LEVELS, {"portal_6": "run"}):
            said = self.refused()
        self.assertIn("the portal_6 machine was written at tiled", said)
        self.assertIn("only written at run: vendor its family first (python "
                      f"tools/probe_machines.py --version {proven.GAME_VERSION} "
                      f"--family portals)", said)
        self.assertNothingSaved()

    def test_what_finish_finds_is_refused(self):
        real = bm.Builder.finish
        line = "machine 'iron': not judged: something"

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(line)
            return found

        with mock.patch.object(bm.Builder, "finish", finding):
            self.assertEqual(self.refused(),
                             f"finish() found what a foundry's world must not hold: "
                             f"not judged: {line}")
        self.assertNothingSaved()

    def test_a_rule_the_catalog_lacks_is_refused(self):
        left = tuple(e for e in catalog.RULES if e.rule != "PortalGoldFarm")
        with mock.patch.object(bm.catalog, "RULES", left), \
                self.assertRaises(NBTError) as caught:
            bm.foundry_rule("portal_6")
        self.assertEqual(str(caught.exception),
                         "the catalog has no entry for PortalGoldFarm, which the "
                         "foundry's world writes as its portal_6")

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-foundry", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("the foundry's world is made in a new directory", out)
        code, _, err = _quiet_main(["--make-foundry", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-foundry makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given = _made()["made"]
        for label, (rule, _) in MACHINES.items():
            with self.subTest(machine=label):
                machine = {**given[label], "placed": rule.turned(
                    Frame(dict(bm.FOUNDRY_AT)[label], "west"))}
                with self.assertRaises(NBTError) as caught:
                    bm.foundry_steps({**given, label: machine})
                self.assertIn(f"the {label}'s steps are its rule's",
                              str(caught.exception))


class VendoredFoundryTests(FoundryCase):
    """The foundry's seeded run the game made,
    ``fixtures/machines/seeded/foundry.json``, judged again against the
    world made here and the asks of the command printed for it. A second
    vendoring writes other bytes -- each mob's UUID, and how much iron came
    -- so nothing here compares it with what one run gave."""

    def setUp(self):
        path = os.path.join(_ROOT, *bm.FOUNDRY_VENDOR.split("/"))
        if not os.path.exists(path):
            self.fail(f"{bm.FOUNDRY_VENDOR} is not there: the foundry's seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-foundry DIR, then the --seeded command it prints)")
        with open(path, encoding="utf-8") as handle:
            self.result = json.load(handle)

    def count(self, read, label, item) -> int:
        index = list(MACHINES).index(label)
        shot = self.result["snapshots"][f"{read}_{index}"]
        key = ",".join(str(v) for v in self.cells(label)["chest"])
        return sum(int(stack["count"])
                   for stack in parse_snbt(shot["block_entities"][key])["Items"]
                   if stack["id"] == item)

    def test_every_ask_of_its_command_holds(self):
        _, _, asked = _asked(_printed(self.out))
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes, **asked),
                         [])

    def test_its_reads_are_each_box_at_each_read(self):
        self.assertEqual(set(self.result["snapshots"]),
                         {f"{read}_{i}" for read in READS for i in range(3)})
        events = self.result["events"]
        ops = [event["op"] for event in events]
        self.assertEqual(ops.count("entities_abs"), len(READS) * 3)
        # The driver records that a clock was set and not to what, so the
        # hours are held on the command's side alone, by FoundryWorldTests.
        self.assertEqual((ops.count("spawn_abs"), ops.count("set_time")), (28, 4))
        self.assertEqual([event["by_type"] for event in events
                          if event["op"] == "discard_abs"],
                         [{VILLAGER: 3}, {ZOMBIE: 1}])

    def test_its_counts_are_what_the_farms_gave(self):
        for label, item in (("iron", IRON), *((name, NUGGET) for name in PORTALS)):
            with self.subTest(machine=label):
                self.assertEqual(self.count("first", label, item), 0)
        # Villagers that brought no sleep: any iron at all is a night slept.
        kept = self.count("iron_kept", "iron", IRON)
        self.assertTrue(3 <= kept <= 400, kept)
        for label in PORTALS:
            with self.subTest(machine=label):
                self.assertEqual(self.count("iron_kept", label, NUGGET), 0)
                fallen = self.count("gold_fallen", label, NUGGET)
                self.assertTrue(1 <= fallen <= 12, fallen)
                self.assertLessEqual(self.count("gold_fallen", label, FLESH), 12)
                self.assertEqual(self.count("last", label, NUGGET), fallen)


if __name__ == "__main__":
    unittest.main()
